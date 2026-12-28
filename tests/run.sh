#!/bin/bash
# tdcli test runner: starts one horn-node on a throw-away database of the shared dev TiDB (127.0.0.1:4001), runs the
# scripts in this directory (or the ones named) against it, stops the node and drops the database.
#   tests/run.sh [SCRIPT.tdcli ...]
# Each script is run as   tdcli.py --dir DIR --phone PHONE --script SCRIPT   with header comments of the script:
#   "# phone: +65..." the phone of the main account, "# args: ..." more options (@RUN@ is the run directory),
#   "# env: NAME=VALUE ..." environment, "# node: NAME=VALUE ..." environment of the node (the node is restarted, on the
#   same database, when a script wants another one than the one running; the mailed e-mail codes are in $RUN/operator.log,
#   which scripts read with `mailcode ADDRESS` through TDCLI_OPERATOR_LOG), "# exit: N" the exit status the script must end with (default 0; a failed
#   expect or wait gives 1, so a script that tests a failure says "# exit: 1").
# A script can restart the node on the same database in the middle of the run: `ctl restart|kill9 [SECONDS_DOWN]` (see tdcli.py).
# Environment: TDCLI_CALLS_DIR (copy the node's call logs there at the end), HORN_REPO (default /Users/dparhate/Desktop/horn), NODE_BIN (default /tmp/horn-target/node/debug/horn-node),
# TDCLI_LIB (libtdjson), TDCLI_NODE_WAIT (node start-up polls of 0.25 s, default 240), PY (python3), FORCE_PTY=1 (run the pty test also when scripts are named), NO_PTY=1. The patched TDLib dials 127.0.0.1:8443 only, so the node listens there and one
# run at a time holds /tmp/r4-flow.lock (the lock the R4 flows use).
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
PY=${PY:-python3}
PORT=8443
LOCK=${R4_LOCK:-/tmp/r4-flow.lock}
RUN=${TDCLI_TEST_DIR:-/tmp/tdcli-tests.$$}
waited=0
while ! mkdir "$LOCK" 2>/dev/null; do
  owner=$(cat "$LOCK/pid" 2>/dev/null || true)
  if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then rm -rf "$LOCK"; continue; fi
  if [ -z "$owner" ] && [ -d "$LOCK" ] && [ -n "$(find "$LOCK" -maxdepth 0 -mmin +1 2>/dev/null)" ]; then rm -rf "$LOCK"; continue; fi
  if [ "$waited" -ge "${R4_LOCK_WAIT:-3600}" ]; then echo "flow lock $LOCK held by pid ${owner:-?} for ${waited}s"; exit 3; fi
  sleep 1; waited=$((waited + 1))
done
echo $$ > "$LOCK/pid"
MEDIA=$(mktemp -d /tmp/tdcli-media.XXXXXX)
SRV=""
cleanup() {
  [ -n "$SRV" ] && kill "$SRV" 2>/dev/null && wait "$SRV" 2>/dev/null
  [ -n "${DB:-}" ] && HORN_NODE_TIDB_URL=mysql://root@127.0.0.1:4001/$DB "$BIN" --drop-database >/dev/null 2>&1 && echo "dropped $DB"
  if [ -n "${TDCLI_CALLS_DIR:-}" ]; then mkdir -p "$TDCLI_CALLS_DIR"; for f in "$RUN"/calls.*.jsonl; do [ -f "$f" ] && cp "$f" "$TDCLI_CALLS_DIR/$(basename "$RUN").$(basename "$f")"; done; fi   # keep the call logs (coverage: docs/review/tdcli-coverage.md)
  rm -rf "$MEDIA" "$LOCK"
}
trap cleanup EXIT
if lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then echo "port $PORT busy (not a tdcli run)"; exit 2; fi
mkdir -p "$RUN"
DB=horn_tdcli_$(date +%s)_$$
echo "$DB" > "$RUN/database.txt"; echo "database $DB"
export HORN_NODE_TIDB_URL=mysql://root@127.0.0.1:4001/$DB HORN_NODE_TIDB_EXTRA_SERVERS=
export HORN_NODE_RSA_KEY=$HORN_REPO/spikes/k8-rebuilt-client/dev-keys/horn-dev-rsa-private.pem HORN_NODE_STAGING=1
export HORN_NODE_FIXED_CODE=12345 HORN_NODE_LISTEN=127.0.0.1:$PORT HORN_NODE_NEW_LOGIN_NOTICE=0 HORN_NODE_MEDIA_DIR=$MEDIA
export HORN_NODE_SIGNUP_PER_IP=1000
export HORN_NODE_OPERATOR_LOG=$RUN/operator.log TDCLI_OPERATOR_LOG=$RUN/operator.log   # the stub e-mail channel writes codes here
NODE_ENV=""
NODE_N=0
start_node() {   # $1: extra node environment (NAME=VALUE ...) of the scripts about to run
  [ -n "$SRV" ] && { kill "$SRV" 2>/dev/null; wait "$SRV" 2>/dev/null; SRV=""; }
  NODE_ENV=$1
  # shellcheck disable=SC2086
  NODE_N=$((NODE_N + 1))   # one call log per node start: $RUN/calls.N.jsonl (method, tier, service of every MTProto call)
  env HORN_NODE_CALL_LOG=$RUN/calls.$NODE_N.jsonl $NODE_ENV "$BIN" > "$RUN/node.out" 2>> "$RUN/node.err" &
  SRV=$!
  for i in $(seq 1 ${TDCLI_NODE_WAIT:-240}); do   # 0.25 s each: 60 s, more on a loaded machine
    grep -q '"kind":"listening"' "$RUN/node.out" 2>/dev/null && break
    kill -0 $SRV 2>/dev/null || { echo "node did not start"; tail -5 "$RUN/node.err"; exit 2; }
    sleep 0.25
  done
  grep -q '"kind":"listening"' "$RUN/node.out" || { echo "node did not listen"; exit 2; }
}
start_node ""
export PYTHONDONTWRITEBYTECODE=1
SCRIPTS=("$@"); [ ${#SCRIPTS[@]} -eq 0 ] && SCRIPTS=("$HERE"/t*.tdcli)
for i in "${!SCRIPTS[@]}"; do SCRIPTS[$i]=$(cd "$(dirname "${SCRIPTS[$i]}")" && pwd)/$(basename "${SCRIPTS[$i]}"); done
cd "$HERE/.." || exit 2
rc_all=0
for S in "${SCRIPTS[@]}"; do
  N=$(basename "$S" .tdcli)
  PHONE=$(sed -n 's/^# phone: *//p' "$S" | head -1)
  XARGS=$(sed -n 's/^# args: *//p' "$S" | head -1 | sed "s#@RUN@#$RUN#g")
  XENV=$(sed -n 's/^# env: *//p' "$S" | head -1)
  XNODE=$(sed -n 's/^# node: *//p' "$S" | head -1)   # node environment the script needs (restarts the node when it changes)
  [ "$XNODE" != "$NODE_ENV" ] && { echo "node restart: ${XNODE:-default environment}"; start_node "$XNODE"; }
  WANT=$(sed -n 's/^# exit: *//p' "$S" | head -1); WANT=${WANT:-0}
  XSERVE=$(sed -n 's/^# serve: *//p' "$S" | head -1)   # "PORT": serve tests/data/web on 127.0.0.1:PORT while the script runs
  WEB=""
  if [ -n "$XSERVE" ]; then
    "$PY" -I -m http.server "$XSERVE" --bind 127.0.0.1 --directory "$HERE/data/web" > "$RUN/$N.web.log" 2>&1 &
    WEB=$!
  fi
  rm -rf "$RUN/$N"   # a fresh TDLib profile for every script
  t0=$(date +%s)
  # shellcheck disable=SC2086
  rm -rf "$RUN/ctl" "$RUN/barrier" "$RUN/share"; mkdir -p "$RUN/ctl" "$RUN/barrier" "$RUN/share"
  # "# second: FILE PHONE": a second tdcli process runs FILE (tests/p*.tdcli) beside the script, so two clients act really at the
  # same time (`barrier`, `share`, `await` of tdcli.py); its result counts: exit 0 and no failed expect or wait
  SECOND=$(sed -n 's/^# second: *//p' "$S" | head -1); SEC=""
  if [ -n "$SECOND" ]; then
    read -r SFILE SPHONE <<< "$SECOND"
    rm -rf "$RUN/$N.second"
    env TDCLI_RUN_DIR="$RUN" "$PY" -I "$HERE/../tdcli.py" --dir "$RUN/$N.second" --phone "$SPHONE" --script "$HERE/$SFILE" > "$RUN/$N.second.out" 2>&1 &
    SEC=$!
  fi
  env TDCLI_RUN_DIR="$RUN" $XENV "$PY" -I "$HERE/../tdcli.py" --dir "$RUN/$N" --phone "${PHONE:-+6570000001}" --script "$S" $XARGS > "$RUN/$N.out" 2>&1 &
  CLI=$!
  TMO=$(sed -n 's/^# timeout: *//p' "$S" | head -1)   # seconds this script may run (default 240)
  ( sleep "${TMO:-${TDCLI_TEST_TIMEOUT:-240}}"; kill "$CLI" 2>/dev/null ) &
  WD=$!
  # the script can ask for a node restart on the same database (`ctl restart|kill9 [SECONDS_DOWN]`): the request file is
  # $RUN/ctl/req.ID with "MODE DELAY"; the node is stopped (SIGTERM or SIGKILL), left down DELAY seconds, started again, then
  # $RUN/ctl/done.ID is written
  while kill -0 "$CLI" 2>/dev/null; do
    for req in "$RUN"/ctl/req.*; do
      [ -f "$req" ] || continue
      rid=$(basename "$req"); rid=${rid#req.}; read -r mode delay < "$req"; rm -f "$req"
      sig=TERM; [ "$mode" = kill9 ] && sig=KILL
      echo "  node $mode (down ${delay:-0} s)"
      kill -$sig "$SRV" 2>/dev/null; wait "$SRV" 2>/dev/null; SRV=""
      sleep "${delay:-0}"
      start_node "$NODE_ENV"
      : > "$RUN/ctl/done.$rid"
    done
    sleep 0.2
  done
  wait $CLI; rc=$?
  if [ -n "$SEC" ]; then
    wait $SEC; src=$?
    grep -E "^(EXPECT FAILED|WAIT FAILED|ERROR)|expect\(s\) failed|wait\(s\) failed|script error" "$RUN/$N.second.out" | sed "s/^/  second: /"
    if [ "$src" -ne 0 ] || grep -q "^Traceback" "$RUN/$N.second.out"; then echo "$N: the second process FAILED (exit $src)"; rc=1; fi
  fi
  pkill -P $WD 2>/dev/null; kill $WD 2>/dev/null; wait $WD 2>/dev/null
  [ -n "$WEB" ] && { kill "$WEB" 2>/dev/null; wait "$WEB" 2>/dev/null; }
  t1=$(date +%s)
  grep -E "^(expect ok|EXPECT FAILED|WAIT FAILED|wait ok|waitfor ok|ERROR|CAPTURE FAILED)|expect\(s\) failed|wait\(s\) failed|script error" "$RUN/$N.out" | sed "s/^/  /"
  if [ "$rc" -eq "$WANT" ]; then echo "$N: ok (exit $rc as wanted) in $((t1 - t0)) s"; else echo "$N: FAILED exit $rc, wanted $WANT, in $((t1 - t0)) s"; rc_all=1; fi
  if [ "$WANT" -eq 0 ] && grep -q "^Traceback" "$RUN/$N.out"; then echo "$N: FAILED, a Python traceback is in the output"; rc_all=1; fi   # a client crash is never wanted
done
if [ "${NO_PTY:-0}" != 1 ] && { [ $# -eq 0 ] || [ "${FORCE_PTY:-0}" = 1 ]; }; then
  "$PY" -I "$HERE/pty_test.py" "$RUN/pty" 2>&1 | sed "s/^/  pty: /"; [ "${PIPESTATUS[0]}" -ne 0 ] && rc_all=1
fi
echo "outputs in $RUN"
exit $rc_all
