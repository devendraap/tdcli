# Horn behaviour found by tdcli (row 265, sweep 6, part B, worker w275b, 2026-12-21)

Seen against a fresh dev node built from the Horn tree at `c98b2002` (fix round 6, gate g166) with TDLib 1.8.68. Area B: basic groups, supergroups, channels, forums, invite
links, join requests, rights, bots, big groups, polls with many voters, restarts, two cells. New scripts t200 to t220 and the two-cell script `c221_two_cells.tdcli`
(run with `tests/run_cells.sh`); new commands `botapi`, `eventlog`, `answerinlinegen`, `botcommandsgen`, `cell` (README-6b.md). Side: server, client, by design.
The TC numbers of this file start at 181 (sweeper A uses 81 to 180); the coordinator renumbers.

| Id | Side | Severity | Finding | Reproducing script | Real Telegram would | Status |
|---|---|---|---|---|---|---|
