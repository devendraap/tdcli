#!/bin/bash
# Run every tests/t*.tdcli in batches, each batch on a fresh node: the server allows about 20 login codes per IP per hour
# (429 "retry after"), so one node cannot log in for the whole suite. Batches hold at most 14 logins (1 + the `account`
# lines of each script). The pty test runs once, with the first batch. Same environment as run.sh. Scripts p*.tdcli are the second
# process of a two-process script (`# second:` header) and are not run alone; every t*.tdcli is picked up by the glob below (t126 to t150 of
# sweep 4 included; t133, t145 to t147 start a partner, t149a and t149b share one profile and must stay in one batch, t132 takes 3 minutes,
# t137 5 minutes; sweep 5: t151 takes 10 minutes and keeps its own batch (`# logins: 14`), t164 the soak 13 minutes).
HERE=$(cd "$(dirname "$0")" && pwd)
LIMIT=${TDCLI_BATCH_LOGINS:-14}
batch=(); n=0; rc=0; pty=1
flush() {
  [ ${#batch[@]} -eq 0 ] && return
  FORCE_PTY=$pty "$HERE/run.sh" "${batch[@]}" || rc=1
  pty=0; batch=(); n=0
  sleep "${TDCLI_BATCH_GAP:-0}"   # TDCLI_BATCH_GAP: seconds between two batches, so that another run waiting for the lock (two sweepers share port 8443) can take it
}
for s in "$HERE"/t*.tdcli; do
  [ -n "${TDCLI_SKIP_FILE:-}" ] && grep -qx "$(basename "$s" .tdcli)" "$TDCLI_SKIP_FILE" && continue   # TDCLI_SKIP_FILE: names (no .tdcli) of scripts to leave out, one per line
  k=$(sed -n 's/^# logins: *//p' "$s" | head -1)   # "# logins: N" in a script that unrolls `repeat` blocks or restarts the node itself (t151: alone in its batch)
  [ -z "$k" ] && k=$((1 + $(grep -c '^account ' "$s")))
  [ $((n + k)) -gt "$LIMIT" ] && [ "$(basename "$s")" != t21_replay.tdcli ] && [ "$(basename "$s")" != t149b_no_db_second.tdcli ] && flush   # t21 replays the recording of t20, t149b restarts the profile of t149a: same batch
  batch+=("$s"); n=$((n + k))
done
flush
exit $rc
