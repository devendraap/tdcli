# tdcli, sweep 6B additions (row 265, worker w275b)

New commands, all at the end of `tdcli.py` before `main()` (the coordinator merges them with the commands of sweeper A):

* `botapi TOKEN METHOD [JSON]`: one call of the node's Bot API listener (`$TDCLI_BOTAPI_URL`, default `http://127.0.0.1:8453`; the node needs
  `HORN_NODE_BOT_API_LISTEN`). Prints `botapi STATUS BODY` (30000 characters at most). A bot with no TDLib session sees all its updates in the Bot API queue:
  `botapi $TOKEN getUpdates {"timeout":0,"limit":100}`.
* `answerinlinegen QUERYID COUNT [--start N] [--next OFFSET] [--cache S] [--personal] [--idlen N] [--same-id]`: a bot account answers an inline query with COUNT
  generated article results (the 50 result limit, ids of 64 and 65 bytes, duplicate ids).
* `botcommandsgen COUNT [--scope S] [--lang L]`: a bot account sets COUNT generated commands (the 100 command limit).
* `eventlog CHAT [N] [--query Q] [--from EVENT_ID] [--user ID]... [--filter NAME]... [--all]`: the admin log with every option of `getChatEventLog`
  (the 13 filters, search, user list, paging by `from_event_id`).
* `cell a|b|any`: with `tests/run_cells.sh` (two cells behind one forwarder) choose the cell where the next connections go.
* Options added to old commands: `members CHAT FILTER --offset N --limit N`, `voters CHAT MSG OPTION [LIMIT] --offset N`.

`tests/run_cells.sh SCRIPT...` starts two nodes (cell 1 and cell 2, a global database, relay between them, `[cells] visiting`) and the forwarder `lb2.py` of the Horn
repo on port 8443; the header lines of a script are those of `run.sh`.

Scripts t200 to t215 (sweep 6B) are listed in `FINDINGS-6b.md`.

## Result of the sweep (w275b)

Suite: the 138 scripts of sweeps 1 to 5 pass on a fresh node built from `c98b2002` (t157, t158, t159, t161 follow the fixes TC-68, TC-67, TC-66, TC-79; t70 reads
`mute_for` 599 or 600). New: t200 rights hierarchy, t201 invite crowd, t202 forum of 52 topics, t203 100 comments, t204 channel of 500 posts, t205 privacy mode matrix, t206 inline
paging and callback edges, t207 slow mode, protected content and transfer refusals, t208 migration with history, t209 bot commands per scope and bot membership, t210 Bot API with
every update kind, t211 and t219 SIGKILL in group traffic, t212 supergroup of 216 members, t213 polls with 36 voters, t214 admin log, t215 channel rights matrix, t216 old link
after an upgrade, t217 fresh device history, t218 protected messages of a bot, t220 rights epoch race, t222 member search; `c221` and `c222` need `tests/run_cells.sh`.
t205, t206, t209, t210, t211, t218 start the node with `HORN_NODE_BOTS_MTPROTO_QTS_UPDATES=1` (a bot learns of a group it was added to, and a Bot API queue holds
poll answers and reactions, only with that switch); t210 also with `HORN_NODE_BOT_API_LISTEN`. A failed `wait` ends a script: scripts that test a failure use `expect -t N`.
