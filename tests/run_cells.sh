#!/bin/bash
# tdcli test runner for TWO CELLS (sweep 6B): two horn-node processes, cell 1 (a) and cell 2 (b), each on a throw-away database of the shared dev TiDB,
# both on one throw-away global database, joined by their relay listeners, one media directory, and the forwarder lb2.py of the Horn repo on the one
# address the patched TDLib dials (127.0.0.1:8443). The control file of the forwarder is $RUN/lb.target (`a`, `b` or `any`); the tdcli command
# `cell a|b|any` writes it, so a script chooses the cell where the next accounts sign up or sign in ("# cells" scripts begin with `cell b` ...).
# The nodes run with `[cells] visiting` (HORN_NODE_CELLS_VISITING=1, flow 156: a device whose edge is not its home cell is served through the hop).
#   tests/run_cells.sh SCRIPT.tdcli ...      same header lines as run.sh ("# phone:", "# args:", "# env:", "# timeout:", "# exit:")
# Environment: as run.sh (NODE_BIN, HORN_REPO, TDCLI_LIB, PY, TDCLI_NODE_WAIT), LB2 (default $HORN_REPO/spikes/r4-r6-chat/scripts/lb2.py).
# The call logs of the two nodes are $RUN/calls.a.jsonl and $RUN/calls.b.jsonl (`calls` of tdcli counts both).
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
HORN_REPO=${HORN_REPO:-/Users/dparhate/Desktop/horn}
BIN=${NODE_BIN:-/tmp/horn-target/node/debug/horn-node}
# a node binary older than the last commit of services/ in HORN_REPO is probably stale: sweep 9 reported TC-113 against a binary of 2026-12-21
if [ -e "$BIN" ]; then
  _bt=$(stat -f %m "$BIN" 2>/dev/null || stat -c %Y "$BIN" 2>/dev/null || echo 0)
  _ct=$(git -C "$HORN_REPO" log -1 --format=%ct -- services 2>/dev/null || echo 0)
  if [ "${_ct:-0}" -gt "${_bt:-0}" ]; then
    echo "WARNING: $BIN is older than the last commit of services/ in $HORN_REPO; build the node first or set NODE_BIN (a stale node gave a false finding, TC-113)" >&2
  fi
fi
LB2=${LB2:-$HORN_REPO/spikes/r4-r6-chat/scripts/lb2.py}
PY=${PY:-python3}
PORT=8443
BASE=${R4_CELLS_BASE:-8480}
LOCK=${R4_LOCK:-/tmp/r4-flow.lock}
RUN=${TDCLI_TEST_DIR:-/tmp/tdcli-cells.$$}
waited=0
while ! mkdir "$LOCK" 2>/dev/null; do
  owner=$(cat "$LOCK/pid" 2>/dev/null || true)
  if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then rm -rf "$LOCK"; continue; fi
  if [ -z "$owner" ] && [ -d "$LOCK" ] && [ -n "$(find "$LOCK" -maxdepth 0 -mmin +1 2>/dev/null)" ]; then rm -rf "$LOCK"; continue; fi
  if [ "$waited" -ge "${R4_LOCK_WAIT:-3600}" ]; then echo "flow lock $LOCK held by pid ${owner:-?} for ${waited}s"; exit 3; fi
  sleep 1; waited=$((waited + 1))
done
echo $$ > "$LOCK/pid"
MEDIA=$(mktemp -d /tmp/tdcli-cells-media.XXXXXX)
PID_A=""; PID_B=""; PID_LB=""
STAMP=$(date +%s)
DBA=horn_tdcli_${STAMP}_c1_$$; DBB=horn_tdcli_${STAMP}_c2_$$; DBG=horn_tdcli_${STAMP}_gl_$$
cleanup() {
  for p in $PID_LB $PID_A $PID_B; do [ -n "$p" ] && kill "$p" 2>/dev/null; done
  wait 2>/dev/null
  for d in $DBA $DBB $DBG; do HORN_NODE_TIDB_URL=mysql://root@127.0.0.1:4001/$d "$BIN" --drop-database >/dev/null 2>&1 && echo "dropped $d"; done
  if [ -n "${TDCLI_CALLS_DIR:-}" ]; then mkdir -p "$TDCLI_CALLS_DIR"; for f in "$RUN"/calls.*.jsonl; do [ -f "$f" ] && cp "$f" "$TDCLI_CALLS_DIR/$(basename "$RUN").$(basename "$f")"; done; fi
  rm -rf "$MEDIA" "$LOCK"
}
trap cleanup EXIT
for p in $PORT $((BASE + 1)) $((BASE + 2)) $((BASE + 3)) $((BASE + 4)) $((BASE + 5)) $((BASE + 6)); do
  if lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1; then echo "port $p busy (not a tdcli run)"; exit 2; fi
done
mkdir -p "$RUN"
echo "databases $DBA $DBB $DBG" | tee "$RUN/database.txt"
CA=$((BASE + 1)); CB=$((BASE + 2)); HA=$((BASE + 3)); HB=$((BASE + 4)); RA=$((BASE + 5)); RB=$((BASE + 6))
KEY=$HORN_REPO/spikes/k8-rebuilt-client/dev-keys/horn-dev-rsa-private.pem
start_cell() {   # K CELL DB CLIENT HTTP RELAY PEERCELL PEERRELAY
  mkdir -p "$RUN/search-$1"
  env HORN_NODE_CELL=$2 HORN_NODE_TIDB_URL=mysql://root@127.0.0.1:4001/$3 HORN_NODE_TIDB_EXTRA_SERVERS= \
    HORN_NODE_LISTEN=127.0.0.1:$4 HORN_NODE_HTTP_LISTEN=127.0.0.1:$5 \
    HORN_NODE_CELLS_GLOBAL_URL=mysql://root@127.0.0.1:4001/$DBG HORN_NODE_CELLS_RELAY_LISTEN=127.0.0.1:$6 HORN_NODE_CELLS_PEERS=$7=127.0.0.1:$8 \
    HORN_NODE_CELLS_VISITING=1 HORN_NODE_MESSAGING_CROSS_CELL_POLLS=${TDCLI_XPOLLS:-0} \
    HORN_NODE_RSA_KEY="$KEY" HORN_NODE_STAGING=1 HORN_NODE_FIXED_CODE=12345 HORN_NODE_NEW_LOGIN_NOTICE=0 \
    HORN_NODE_SIGNUP_PER_IP=100000 HORN_NODE_MEDIA_DIR=$MEDIA HORN_NODE_SEARCH_DIR="$RUN/search-$1" \
    HORN_NODE_MEDIA_XREGION_READ=1 HORN_NODE_CELLS_REGIONS= \
    HORN_NODE_CALL_LOG=$RUN/calls.$1.jsonl HORN_NODE_OPERATOR_LOG=$RUN/operator.$1.log \
    "$BIN" > "$RUN/node.$1.out" 2> "$RUN/node.$1.err" &
  echo $!
}
waitlisten() {   # FILE PID
  for i in $(seq 1 ${TDCLI_NODE_WAIT:-480}); do
    grep -q '"kind":"listening"' "$1" 2>/dev/null && return 0
    kill -0 "$2" 2>/dev/null || return 1
    sleep 0.25
  done
  return 1
}
PID_A=$(start_cell a 1 $DBA $CA $HA $RA 2 $RB)
waitlisten "$RUN/node.a.out" $PID_A || { echo "node a did not start"; tail -5 "$RUN/node.a.err"; exit 2; }
PID_B=$(start_cell b 2 $DBB $CB $HB $RB 1 $RA)
waitlisten "$RUN/node.b.out" $PID_B || { echo "node b did not start"; tail -5 "$RUN/node.b.err"; exit 2; }
echo any > "$RUN/lb.target"
"$PY" -I "$LB2" $PORT 127.0.0.1:$CA 127.0.0.1:$CB "$RUN/lb.target" "$RUN/lb.log" > "$RUN/lb.out" 2>&1 &
PID_LB=$!
sleep 0.7
kill -0 $PID_LB 2>/dev/null || { echo "the forwarder lb2.py did not start"; tail -3 "$RUN/lb.out"; exit 2; }
export PYTHONDONTWRITEBYTECODE=1
# the move harness (sweep 8): HORN_MOVE_BIN is the `horn-move` binary of the Horn tree; scripts then use `movecell` and `movestatus` of tdcli
if [ -n "${HORN_MOVE_BIN:-}" ]; then
  export TDCLI_MOVE_BIN=$HORN_MOVE_BIN TDCLI_MOVE_GLOBAL=mysql://root@127.0.0.1:4001/$DBG TDCLI_MOVE_CELL1=mysql://root@127.0.0.1:4001/$DBA TDCLI_MOVE_CELL2=mysql://root@127.0.0.1:4001/$DBB
fi
export HORN_NODE_OPERATOR_LOG=$RUN/operator.a.log TDCLI_OPERATOR_LOG=$RUN/operator.a.log
SCRIPTS=("$@")
for i in "${!SCRIPTS[@]}"; do SCRIPTS[$i]=$(cd "$(dirname "${SCRIPTS[$i]}")" && pwd)/$(basename "${SCRIPTS[$i]}"); done
cd "$HERE/.." || exit 2
rc_all=0
for S in "${SCRIPTS[@]}"; do
  N=$(basename "$S" .tdcli)
  PHONE=$(sed -n 's/^# phone: *//p' "$S" | head -1)
  XARGS=$(sed -n 's/^# args: *//p' "$S" | head -1 | sed "s#@RUN@#$RUN#g")
  XENV=$(sed -n 's/^# env: *//p' "$S" | head -1)
  WANT=$(sed -n 's/^# exit: *//p' "$S" | head -1); WANT=${WANT:-0}
  TMO=$(sed -n 's/^# timeout: *//p' "$S" | head -1)
  CELL=$(sed -n 's/^# cell: *//p' "$S" | head -1)   # "# cell: a|b|any": where the main account connects (default any)
  echo "${CELL:-any}" > "$RUN/lb.target"
  rm -rf "$RUN/$N"; t0=$(date +%s)
  # shellcheck disable=SC2086
  env TDCLI_RUN_DIR="$RUN" $XENV "$PY" -I "$HERE/../tdcli.py" --dir "$RUN/$N" --phone "${PHONE:-+6570000001}" --script "$S" $XARGS > "$RUN/$N.out" 2>&1 &
  CLI=$!
  ( sleep "${TMO:-${TDCLI_TEST_TIMEOUT:-240}}"; kill "$CLI" 2>/dev/null ) &
  WD=$!
  wait $CLI; rc=$?
  pkill -P $WD 2>/dev/null; kill $WD 2>/dev/null; wait $WD 2>/dev/null
  t1=$(date +%s)
  grep -E "^(expect ok|EXPECT FAILED|WAIT FAILED|wait ok|waitfor ok|ERROR|CAPTURE FAILED)|expect\(s\) failed|wait\(s\) failed|script error" "$RUN/$N.out" | sed "s/^/  /"
  if [ "$rc" -eq "$WANT" ]; then echo "$N: ok (exit $rc as wanted) in $((t1 - t0)) s"; else echo "$N: FAILED exit $rc, wanted $WANT, in $((t1 - t0)) s"; rc_all=1; fi
  if [ "$WANT" -eq 0 ] && grep -q "^Traceback" "$RUN/$N.out"; then echo "$N: FAILED, a Python traceback is in the output"; rc_all=1; fi
done
echo "outputs in $RUN"
exit $rc_all
