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
