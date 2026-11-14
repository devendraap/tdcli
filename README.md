# tdcli

A command-line client on TDLib (`libtdjson`) for testing a Horn dev server by hand or from a script. One file
(`tdcli.py`), Python standard library only. Written for the patched TDLib 1.8.68 that dials `127.0.0.1:8443`.

## Run

    python3 tdcli.py --dir /tmp/alice --phone +6570000001 [--script FILE] [--record FILE] [--replay FILE]

It logs in on its own (code `12345`, registration with `--first`/`--last`, password with `--password`), then reads
commands from `--script`, from stdin, or, at a terminal, from a prompt with line editing, history
(`DIR/.tdcli_history`) and tab completion of command names (`as` completes account names).

| Option | Meaning |
| --- | --- |
| `--dir DIR` | profile directory (TDLib database, files, `tdlib.log`); required |
| `--lib PATH` | libtdjson; default `$TDCLI_LIB`, else the K8 build |
| `--api-id N`, `--api-hash HEX` | default `$TDCLI_API_ID`, `$TDCLI_API_HASH`, else the dev values |
| `--phone`, `--code`, `--first`, `--last`, `--password` | login data of the main account |
| `--timeout S` | request timeout (default 20 s; `timeout S` changes it in a script) |
| `--nowait` | a send prints `(pending)` at once instead of waiting for the delivery result |
| `--prompt TEXT` | prompt at a terminal (default `tdcli> `) |
| `--record FILE` | append every request and event to a JSONL file |
| `--replay FILE` | after login, send the recorded requests again (see below) |
| `--raw`, `--offline`, `--test-dc`, `--verbosity N` | as before |

Exit status: 0, or 1 when an `expect` failed, a `wait`/`waitfor` timed out, or a script line had an error (undefined
variable, failed capture). The last lines say how many.

## Commands

`help` lists them, `help COMMAND` shows one, `help all` prints the full header of `tdcli.py`. A line starting with `{`
is sent as raw JSON; `call TYPE {...}` sends any TDLib request. CHAT is a chat id, `+PHONE` (imported as a contact),
a user id or `@username`.

    Info      me | contacts | chats [N] | history CHAT [N] | open CHAT | sessions | blocked | whois QUERY
    Messages  send | reply | edit | delete | forward | read | typing | draft | react | pin | unpin | mute | search | searchall
    Files     sendfile | sendphoto | sendvoice | download
    People    contact add|del | block | unblock
    Groups    group new|add|kick|leave|rename | channel ... | supergroup new
    Rich      album | poll
    Account   setname | setbio | setusername | setphoto | photos | delphoto | privacy | topchats | chatphoto | password |
              terminate | logout | online on|off
    Scripts   set | vars | capture | flush | wait | waitfor | expect | echo | sleep | timeout | nowait | updates | watch | raw
    Accounts  account | accounts | as
    Other     probe [write] | call | help | quit

A send waits for `updateMessageSendSucceeded` or `Failed` and prints the final id (`sent: message id 12`, or
`FAILED sent: message id 7: 400 ...`). With `--nowait` (or `nowait on`) it prints `sent: message id 7 (pending)` as before.

## Output

Replies and updates print in arrival order (one printer thread). Incoming messages: `<< [12:00:00] chat=... id=... Name: text`.
Other updates print as `~ ...` lines: `edited`, `content`, `deleted`, `interaction` (views, forwards, reactions), `read-inbox`,
`read-outbox` (read receipts), `typing`, `status` (user online or last seen), `chat-title`, `chat-photo`, `pinned`,
`draft`, `notify`, `marked-unread`, `send-ok`, `send-failed`, `user`, `member`. `updates off` silences them,
`updates only edited deleted` keeps some (names as in TDLib without `update`, any case); `updates` lists the types.
`watch on` prints the JSON of the watch types instead of the one-line form; `raw on` prints every update as JSON.
Service and media messages print as text: `* added: Bob`, `* title changed to 'X'`, `<Video> 5s`, `<Location> 1.0,2.0`.

## Script syntax

A script is one command per line; a line starting with `#` is a comment. Run it with `--script FILE` or pipe it to stdin.

* `set NAME VALUE` sets a variable; `$NAME` or `${NAME}` expands in every later line (also in `as $WHO ...`). `$$` is a
  dollar sign; `$5` is left alone (names start with a letter or `_`). An undefined name is an error (exit 1).
  `vars` lists them.
* `capture NAME [message|chat|user|file]` keeps the most recent id of that kind seen by the current account: the
  message id of its last send (the final id), of the last incoming message or `history` line, the chat id of the last
  resolved chat, the user id of the sender or of `me`, the file id of the last media message (use it with `download`).
  `COMMAND ... > NAME` keeps the id the command produced (the sent message id for sends and `album`, the chat for
  `open`, `group new`, `channel new`, `supergroup new`, the user for `me`, `contacts`, `whois`, `account`). A trailing
  ` > NAME` is taken as a capture on every command except `echo`, `set`, `expect`, `wait`, `waitfor`, `capture`, `as`.
* `wait TEXT [SECONDS]` (default 20) blocks until a line containing TEXT is printed for the account (incoming messages,
  updates and command output). It scans lines printed since the previous successful `wait` (so a line that came
  before the `wait` still counts, and one line satisfies one wait). `flush` drops what has not been matched.
  A timeout prints `WAIT FAILED` and ends the script with exit status 1 (at a terminal it only reports).
* `waitfor TYPE [SECONDS]` the same for an update type (`updateNewMessage`, `NewMessage`, `newmessage`).
* `expect TEXT` checks the output of the last command of the account (plus lines printed since). Forms:
  `expect not TEXT`, `expect re REGEX` (Python `re`, searched over the lines joined by newlines, so `(?s)a.*b` spans
  lines), and `expect -t SECONDS [not|re] TEXT`, which re-checks until it holds or the time is up (`not` must hold for
  the whole period). A failure prints `EXPECT FAILED`, goes on, and gives exit status 1. Note: `expect not found` now
  means "the text `found` is absent"; write `expect re ^not found` for the old meaning.
* `account NAME PHONE [--first F] [--last L] [--code C] [--password P]` logs in a second (third ...) account in the
  same process (directory `DIR/account-NAME`). `as NAME COMMAND...` runs one command as that account, including `wait`,
  `waitfor`, `expect`, `capture`; each account has its own output log, `wait` cursor and `expect` window. Once there is
  more than one account, lines of the other accounts carry a `[NAME] ` prefix. The first account is `main`.

Example (two accounts):

    account B +6570000112 --first Bob
    as B me > BID
    send $BID hello bob > M1
    expect sent: message id
    as B wait hello bob 10
    as B capture BCHAT chat
    as B capture BMSG message
    as B reply $BCHAT $BMSG hello alice
    wait hello alice 10
    edit $BID $M1 hello again
    as B waitfor updateMessageContent 10
    as B expect -t 5 re ~ content .*hello again

## Record and replay

`--record FILE` writes `{"t", "kind": "request"|"event", "obj", "account"?}` lines. `--replay FILE` logs in, sends the
requests that commands made (those with an `@extra`: not the login steps) one after another, waiting for each answer, and
prints `replay N/M TYPE: ok|error CODE MESSAGE` and `replay done: ...`. Only the main account is replayed. Ids in the
requests are those of the recorded run, so replay against the same server state (or accept errors for ids that no
longer exist). Without `--script` tdcli ends after the replay; with one it runs the script next.

## Tests

`tests/run.sh [SCRIPT...]` starts a horn-node on a throw-away database of the shared dev TiDB (127.0.0.1:4001; it
never starts or stops the TiDB), runs `tests/t*.tdcli` (or the named scripts) and an interactive-mode test on a
pseudo terminal, stops the node and drops the database. The patched TDLib dials only `127.0.0.1:8443`, so the runner
takes the same lock directory as the R4 flows (`/tmp/r4-flow.lock`) and refuses to start when the port is busy.
Environment: `NODE_BIN` (default `/tmp/horn-target/node/debug/horn-node`), `HORN_REPO`, `TDCLI_LIB`, `PY`,
`TDCLI_TEST_TIMEOUT` (seconds per script, default 240), `NO_PTY=1`. Script headers: `# phone:`, `# args:` (`@RUN@` is the
run directory), `# env:`, `# exit:` (the exit status the script must end with). Use a different phone in each script:
the server limits login codes per phone number.

## Not built: not supported by Horn

Nothing of phase 1 is blocked: login, `sendMessage`, edits, deletes, reactions, reads, typing and the updates are served.
Later phases list their blocked commands here.
