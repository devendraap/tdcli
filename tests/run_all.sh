#!/bin/bash
# Run every tests/t*.tdcli in batches, each batch on a fresh node: the server allows about 20 login codes per IP per hour
# (429 "retry after"), so one node cannot log in for the whole suite. Batches hold at most 14 logins (1 + the `account`
# lines of each script). The pty test runs once, with the first batch. Same environment as run.sh.
HERE=$(cd "$(dirname "$0")" && pwd)
LIMIT=${TDCLI_BATCH_LOGINS:-14}
batch=(); n=0; rc=0; pty=1
flush() {
  [ ${#batch[@]} -eq 0 ] && return
  FORCE_PTY=$pty "$HERE/run.sh" "${batch[@]}" || rc=1
  pty=0; batch=(); n=0
}
for s in "$HERE"/t*.tdcli; do
  k=$((1 + $(grep -c '^account ' "$s")))
  [ $((n + k)) -gt "$LIMIT" ] && [ "$(basename "$s")" != t21_replay.tdcli ] && flush   # t21 replays the recording of t20: same batch
  batch+=("$s"); n=$((n + k))
done
flush
exit $rc
