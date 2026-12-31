# tdcli

A command-line client on TDLib (`libtdjson`) for testing a Horn dev server by hand or from a script. One file
(`tdcli.py`), Python standard library only. Written for the patched TDLib 1.8.68 that dials `127.0.0.1:8443`.

## Run

    python3 tdcli.py --dir /tmp/alice --phone +6570000001 [--script FILE] [--record FILE] [--replay FILE]

It logs in on its own (code `12345`, registration with `--first`/`--last`, password with `--password`; at a terminal,
without `--code` or `--password`, it asks for the code and the password instead, see phase 5), then reads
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
| `--manual` | log in by hand: stop at every login step and drive it with `auth ...` (phase 5) |
| `--email ADDRESS` | answer a login e-mail request; the mailed code is read from `$TDCLI_OPERATOR_LOG` |
| `--bot-token TOKEN` | log in as a bot (`checkAuthenticationBotToken`) instead of a phone; also `account NAME --bot-token TOKEN` |
| `--record FILE` | append every request and event to a JSONL file |
| `--replay FILE` | after login, send the recorded requests again (see below) |
| `--raw`, `--offline`, `--test-dc`, `--verbosity N` | as before |

Exit status: 0, or 1 when an `expect` failed, a `wait`/`waitfor` timed out, or a script line had an error (undefined
variable, failed capture). The last lines say how many.

## Commands

`help` lists them, `help COMMAND` shows one, `help all` prints the full header of `tdcli.py`. A line starting with `{`
is sent as raw JSON; `call TYPE {...}` sends any TDLib request. CHAT is a chat id, `+PHONE` (imported as a contact),
a user id or `@username`.

    Info      me | contacts | chats [N] | history CHAT [N] [--from-id ID] [--offset N] [--all] | open CHAT | sessions |
              blocked | whois QUERY
    Messages  send | reply | edit | delete | forward | read | typing | draft | react | pin | unpin | mute | search | searchall
    Files     sendfile | sendphoto | sendvoice | sendvideo | sendaudio | sendanimation | sendvideonote | sendsticker |
              download
    Kinds     sendlocation (also --live) | editlive | stoplive | sendvenue | sendcontact | senddice
    People    contact add|del | block | unblock
    Groups    group new|add|kick|leave|rename | channel ... | supergroup new
    Phase 4   info | members | admins | member | permissions | describe | delchatphoto | autodelete | opencontent | archive |
              unarchive | pinchat | unpinchat | markread | folder | saved | notify | joinrequests | ban | unban | kick |
              topic | report | deletechat    Rich      album | poll (also --quiz) | vote | retract | stoppoll | voters | pollinfo
    Edit      editcaption | editmedia | editmarkup
    Chat      deletehistory | clearhistory | unpinall | pinned | markunread | mentions | readmentions
    Reactions react | unreact | reactions | availablereactions | defaultreaction
    Message   message | link | readdate | viewers | views | thread | replies | preview
    Search    search | searchall | count | calendar
    Account   setname | setbio | setusername | setphoto | photos | delphoto | privacy | topchats | chatphoto | password |
              terminate | logout | online on|off
    Phase 5   auth | qrconfirm | mailcode | ttl | deleteaccount | changephone | birthdate | emojistatus | proxy | stickers |
              recent | savedgifs
    Row 207   replied | props | author | linkinfo | bydate | position | positions | purge | sendas | pollopt | checklist |
              readreactions | delreactions | reportreaction | searchsent | instantview | searchposts | chatsearch | recentfound |
              similar | checkusername | mypublic | discussion | inactive | commongroups | protect | translatable | chatreactions |
              defaultttl | hidebar | closefriends | findphone | archivesettings | lang | appconfig | timezones | phoneinfo | option |
              registerdevice | autosave | autodownload | usernames | maintab | music | color | fileinfo | canceldownload |
              deletefile | storage | netstats | downloads | uploadfile | drafts | botinfo | botcommands | botrights | ownedbots |
              botcanwrite; new subcommands of topic, channel, contact, saved, folder, notify, pinchat, group, privacy, sessions,
              savedgifs, topchats; options `--topic` (send, reply, send*, typing, draft), `typing ACTION`, `download --offset
              --limit --async`
    Row 263   block|unblock --chat | linkpreview | sendpaid | stickerset | animatedemoji | customemoji | reactionanim | diceinfo |
              operator | answerguest | managedbot | botverify | verified | ephemeral | welcome | shareusers | sharechat |
              preparedbutton; options `--previewurl --largepreview --smallpreview --previewabove` (send, reply, edit, draft),
              `send --rkb`, `setmenu --user`, `channel invite --plain`, `topic icons`, `emojistatus themed|chat|themedchat`,
              `updates more`
    Scripts   set | vars | capture | flush | wait | waitfor | expect | echo | sleep | timeout | nowait | updates | watch | raw
    Accounts  account | accounts | as
    Bots      inline | sendinline | keyboard | press | pressurl | switchinline | start | commands | menu
              bot account: setcommands | setmenu | answercb | answerinline | editinline
    Other     probe [write] | call | mkfile | help | quit

A send waits for `updateMessageSendSucceeded` or `Failed` and prints the final id (`sent: message id 12`, or
`FAILED sent: message id 7: 400 ...`). With `--nowait` (or `nowait on`) it prints `sent: message id 7 (pending)` as before.

## Output

Replies and updates print in arrival order (one printer thread). Incoming messages: `<< [12:00:00] chat=... id=... Name: text`.
Other updates print as `~ ...` lines: `edited`, `content`, `deleted`, `interaction` (views, forwards, reactions), `read-inbox`,
`read-outbox` (read receipts), `typing`, `status` (user online or last seen), `chat-title`, `chat-photo`, `pinned`,
`draft`, `notify`, `marked-unread`, `send-ok`, `send-failed`, `user`, `member`. `updates off` silences them,
`updates only edited deleted` keeps some (names as in TDLib without `update`, any case); `updates more` adds the chat-setting lines that come with every chat; `updates` lists the types.
`watch on` prints the JSON of the watch types instead of the one-line form; `raw on` prints every update as JSON.
Service and media messages print as text: `* added: Bob`, `* title changed to 'X'`, `<Video> 5s`, `<Location> 1.0,2.0`.

## Messages (phase 2)

Options of a command come before the text (`send`, `reply`, `edit`) or anywhere after the path (files). `help COMMAND`
shows each command's usage.

* Text: `send CHAT [--md|--html] [--silent] [--protect] [--nopreview] [--cleardraft] [--entity TYPE:OFFSET:LENGTH[:ARG]]... TEXT`. `--cleardraft` sets `clear_draft` of
  `inputMessageText` (a real app clears the draft of the chat with the send; TDLib leaves it unless asked, so `send` and `reply` without the option keep a draft).
  `--md` (MarkdownV2) and `--html` go through `parseTextEntities`. `--entity` adds explicit entities: `bold italic
  underline strike spoiler code pre[:LANG] quote expandable mention hashtag cashtag url email phone botcommand
  textlink:URL mentionname:USER_ID customemoji:ID`. TDLib drops custom emoji entities of a non-Premium account.
  `--nopreview` sends without a link preview. `message CHAT MSGID` prints the entities of a text or caption.
* Files: `sendphoto|sendvideo|sendaudio|sendanimation|sendvideonote|sendsticker|sendvoice|sendfile CHAT PATH [CAPTION]`
  with `--spoiler`, `--above` (caption above the media), `--md`, `--html`, `--silent`, `--protect`, `--reply MSGID`.
  Photo sizes are read from the PNG, JPEG, GIF or WebP header, video size and duration from the MP4 `moov` box
  (`--size WxH` and `--duration S` override; TDLib reads video metadata itself). Audio takes `--title` and
  `--performer`, a sticker `--emoji`. Animations should be MP4.
* Places and others: `sendlocation CHAT LAT LON [--live SECONDS] [--heading DEG] [--proximity M]`, `editlive`,
  `stoplive`, `sendvenue CHAT LAT LON TITLE ADDRESS`, `sendcontact CHAT +PHONE FIRST [LAST]`, `senddice CHAT [EMOJI]`.
* Albums: `album CHAT PATH... [--caption TEXT | --captions 'A|B|C']`; the kind of each item follows its extension
  (photo, video, audio, document). Without a caption option the captions stay `album N`.
* Polls: `poll CHAT QUESTION OPT OPT... [--public] [--multi] [--revote] [--quiz INDEX[,INDEX] [--explanation TEXT]]
  [--period SECONDS] [--close TIME]` (TIME: unix time, `+SECONDS`, or `YYYY-MM-DDTHH:MM`; polls go into groups, not
  private chats), `vote CHAT MSGID INDEX...`, `retract` (needs `--revote`), `stoppoll`, `voters CHAT MSGID INDEX`,
  `pollinfo CHAT MSGID`.
* Edit: `editcaption CHAT MSGID [--above] [TEXT]`, `editmedia CHAT MSGID photo|video|audio|animation|document PATH
  [CAPTION]`, `editmarkup CHAT MSGID [TEXT=DATA|TEXT=url:URL|TEXT=switch:Q|TEXT=switchcur:Q|'|']...` (TDLib refuses inline keyboards for a user
  account: "Only bots can use the method"; as a bot account it works, see phase 3).
* Several ids: `delete CHAT ID ID...` and `forward FROM TO ID ID... [--copy] [--nocaption] [--silent]
  [--protect]`; `A-B` is every message of the chat between the two ids. `deletehistory CHAT [revoke]` (removes the chat
  from the list), `clearhistory CHAT [revoke]`, `unpinall`, `pinned CHAT [N]`, `markunread CHAT [off]`.
* Reactions: `unreact`, `reactions CHAT MSGID [EMOJI]` (who reacted), `availablereactions CHAT [MSGID]`,
  `defaultreaction EMOJI`. Mentions: `mentions CHAT [--all]`, `readmentions CHAT`.
* Info: `link`, `readdate`, `viewers`, `views`, `thread` and `replies` (for a channel post both go to its discussion
  group), `message CHAT MSGID [--json]`, `preview TEXT`.
* Search: `search CHAT [QUERY] [--filter F] [--from USER] [--from-id ID] [--offset N] [--limit N] [--all]`, filters
  `photo video document audio voice url pinned mention unreadmention animation videonote poll photovideo chatphoto`.
  Results are fetched page after page (`TDCLI_PAGE` sets the page size, default 100; the tests use 3) up to `--limit`
  (default 20) or `--all`; the last line says `N match(es)` and, when more exist, `(total M)`. `searchall QUERY
  [--filter F] [--date FROM TO] [--type private|group|channel] [--limit N] [--all]`, `count CHAT FILTER`,
  `calendar CHAT FILTER`, `history CHAT [N] [--from-id ID] [--offset N] [--all]` (pages until N messages).
* Every content type prints: media as `<Video> 5s caption`, service messages as `* added: Bob`, `* removed: Bob`,
  `* pinned message N`, `* title changed to 'X'`, `* upgraded to supergroup N`, `* auto-delete set to N s`, and so on.

## Bots and inline (phase 3)

A bot is a second account of the same process: BotFather makes it and tdcli logs in with the token.

    send @BotFather /newbot
    wait choose a name 15
    send @BotFather My Bot
    wait choose a username 15
    send @BotFather mytestbot
    wait Use this token 15
    capture TOKEN re \d{4,}:[A-Za-z0-9_-]{35}      # capture NAME re REGEX: first match in what this account printed
    account bot --bot-token $TOKEN
    open @mytestbot                                 # the user must know the bot before it can press, start, ask

* `inline BOT [CHAT] QUERY [--offset OFF] [--location LAT LON]` prints `inline query id=N: K result(s)` and one line per
  result, `[0] id=cat1 article "Cat one" - description`; `> NAME` or `capture Q query` keeps the query id. CHAT (@name,
  +phone or number) is the chat the query is made from. `sendinline CHAT QUERYID RESULTID [--hide-via] [--silent]
  [--reply MSGID]` sends one result; RESULTID may be `#N`, the index in the list. A bot needs `/setinline` (BotFather).
* `keyboard CHAT MSGID` prints the buttons with an index, `[1] row 1 callback "Alert" data=alert`; the same lines follow a
  message that arrives with a keyboard (and `  via bot NAME` follows a message sent through a bot). `press CHAT MSGID INDEX`
  presses a callback button and prints `answer: toast "..."`, `answer: alert "..."`, `answer: url ...` or `answer: (empty)`
  (waits up to 40 s; an unanswered press ends in an error after the server's 15 s hold). `pressurl` prints a url button's link
  and what TDLib makes of it (`(BotStart ...)`). `switchinline CHAT MSGID INDEX [TARGET]` prints the bot and query and puts
  `@bot query` in the draft of the target chat.
* `start BOT [PARAM]`, `commands BOT` (`/cmd - description`), `menu BOT` (menu button and command menu). TDLib caches the full
  info of a user for a while, so a second `commands` right after the bot changed its list may show the old one.
* As a bot: `send` and `edit` take `--kb 'A=data,B=url:https://x;C=switchcur:query,D=switch:query'` (buttons by comma, rows by
  semicolon); `setcommands CMD=DESC...` (a description needs 3 characters), `setmenu TEXT URL`, `answercb QUERYID [TEXT] [--alert]
  [--url URL] [--cache S]`, `answerinline QUERYID [--cache S] [--personal] [--next OFF] [--kb SPEC] ID TITLE TEXT...`, `editinline
  INLINE_ID [--kb SPEC] TEXT`, and the phase 2 `editmarkup`. The bot's updates print as `~ callback-query id=.. from=.. chat=..
  msg=.. data=..`, `~ inline-callback-query ...`, `~ inline-query id=.. query=..` and `~ chosen-inline ... inline=ID`;
  `capture Q query` and `capture I inline` keep the ids.
* A trailing ` &` runs a command in the background, which a press needs: `press $BOT $MSG 0 &`, then `as bot wait callback-query`,
  `as bot answercb $Q text`, `wait answer: toast`.

## Chats and groups (phase 4)

CHAT is a chat id, `+PHONE`, a user id or `@username`; `help COMMAND` shows the usage of each.

* `info CHAT` prints the chat and, by type, the user and `getUserFullInfo` fields (bio, common groups, blocked), the basic
  group and `getBasicGroupFullInfo` (creator, description, invite link, members) or the supergroup/channel and
  `getSupergroupFullInfo` (counts, slow mode, linked chat), then the chat's permissions. `channel info` still prints JSON.
  `members CHAT [recent|admins|banned|restricted|bots|contacts|search:Q]` and `admins CHAT` list members with their status
  (`tag='...'`, `until=...`) for basic groups too; `member CHAT USER` shows one member's rights or permissions.
* `permissions CHAT [FLAG=on|off]...` shows or sets the default permissions (`send photos videos audios documents
  videonotes voicenotes polls other links reactions info invite pin topics`, or the `can_*` names). `describe CHAT TEXT`
  (`-` clears), `delchatphoto CHAT`, `autodelete CHAT SECONDS|off`.
* Timed media: `sendphoto|sendvideo|sendvoice|sendvideonote ... --ttl SECONDS|once`. The receiver prints
  `<Photo> (view-once or timed)`; `opencontent CHAT MSGID` opens it, the timer runs and both sides see `* expired photo`.
* Chat list: `archive`, `unarchive`, `pinchat CHAT [main|archive]`, `unpinchat`, `markread CHAT|all`; folders:
  `folder new NAME [--add CHAT]... [--pin CHAT]... [--exclude CHAT]... [--icon NAME] [--groups --channels --bots --contacts
  --noncontacts --nomuted --noread --noarchived]`, `folder edit ID [--name N] [--add|--remove|--pin|--exclude CHAT]...`,
  `folder del ID`, `folder list`, `folder reorder ID...` (`> NAME` keeps a new folder's id).
* Saved Messages: `saved topics` (id, kind, pinned, last message; `> NAME` keeps the first), `saved history TOPIC [N]`,
  `saved pin TOPIC [off]`, `saved del TOPIC`.
* Notifications: `notify private|group|channel [mute=SECONDS|off] [sound=ID] [preview=on|off] [pinned=on|off]
  [mentions=on|off]`, `notify chat CHAT [same, or =default]`, `notify reset`. Without settings they print the current ones.
  A ringtone list is not served (`account.getSavedRingtones` is a Stub), so `sound=` takes a raw id.
* Invite links and join requests: `channel links CHAT [revoked]`, `channel revoke CHAT LINK`, `channel editlink CHAT LINK
  [--name N] [--limit N] [--expire SECONDS|0] [--approval on|off]`, `channel deletelink CHAT LINK` (a revoked link),
  `joinrequests CHAT [LINK]` and `joinrequests CHAT approve|decline USER|all` (basic groups, supergroups, channels).
* Members: `channel restrict CHAT USER [PERMISSION=on|off]... [--until SECONDS]` sets a real restricted status (no
  permission given: everything off; the rest stay as the chat allows). `channel promote CHAT USER [RIGHT[=on|off]]...
  [--title TAG]` grants only the rights named (`manage info post edit delete invite restrict pin promote topics
  videochats anonymous`, `all`, or `can_*`); the title is the member tag (`setChatMemberTag`, supergroups only: a channel
  answers `PEER_ID_INVALID`). `ban CHAT USER [SECONDS|forever]` (and `channel ban`) uses the server's time
  (`getOption unix_time`); `unban`, `kick CHAT USER` (removes, may join again). `channel transfer CHAT USER [--password PW]`
  (`transferChatOwnership`; the node answers `PASSWORD_TOO_FRESH_86400` for a password younger than a day).
* Forums: `channel forum CHAT on|off`, `topic new|edit|close|reopen|del|list`.
* `report CHAT [MSGID...] [OPTION...] [--text TEXT]` walks the `reportChat` option tree: no option prints the choices
  (`#0 Spam ...`), an option is a title, a prefix of one, or `#N`; one option per step; `--text` when asked.
  `deletechat CHAT [revoke]`: a private chat's history goes and the chat leaves the list; a group or channel you own is
  deleted.

## Account and login (phase 5)

* Interactive login: at a terminal (no `--script`), without `--code` the login asks `Login code (r = send again)` and asks
  again after a wrong one; without `--password` it asks for the password without echo (`!recover` asks the recovery
  e-mail for a code); a login e-mail request is answered by `--email` (code read from `$TDCLI_OPERATOR_LOG`, the
  operator log of the node) or asked for. Scripts and pipes never prompt.
* Login by hand: `tdcli.py --manual ...` or `account NAME PHONE --manual` (PHONE `-` sends no number, for QR) stops at
  every step; `as NAME auth state|phone NUM|code [CODE]|resend|email ADDR|emailcode CODE|resetemail|password PW|recover|
  recovercheck CODE|recoverwith CODE [NEW [HINT]]|register FIRST [LAST]|qr [USER_ID...]`. Each step waits for the next
  `auth: ...` state and prints `auth info: ...` (code type and the next type, e-mail pattern, QR link). `auth qr > LINK`
  keeps the link; another account confirms it with `qrconfirm LINK`. `mailcode ADDRESS [> NAME]` reads the newest code the
  stub e-mail channel wrote (needs `TDCLI_OPERATOR_LOG`; `tests/run.sh` sets it).
* Password: `password show`, `password set NEW [HINT] [--email ADDR]`, `password email set PW ADDR | code CODE | resend |
  cancel | get PW`, `password recover` (mails a code), `password recovercheck CODE`, `password reset` (the seven-day wait; the
  node knob `HORN_NODE_PASSWORD_RESET_WAIT_SECS` shortens it), `password cancelreset`. The recovery that sets a new password
  works at the login (`auth recoverwith CODE [NEW [HINT]]`).
* `ttl [DAYS]` (account self-destruct period), `deleteaccount [--password PW] [REASON]`, `changephone NEWPHONE [--code C]`
  (or `send NEWPHONE`, `check CODE`, `resend`), `birthdate [YYYY-MM-DD | MM-DD | -]`, `sessions ttl [DAYS]`,
  `sessions canaccept ID on|off`, `terminate all` (the node refuses it for sessions younger than a day unless
  `HORN_NODE_FRESH_RESET_GUARD_SECS=0`).
* Privacy: `privacy show` prints every setting; `privacy SETTING [all|contacts|nobody] [allow ID...] [deny ID...]` where an
  ID is a user id, or a negative chat id for the members of that chat (users must be known to TDLib: contacts or seen).
  Settings: status photo phone invites (alias groups) forwards findbyphone calls bio (alias about) birthdate p2p voicemessages.
* `emojistatus` (shows yours), `emojistatus default|recent`; `topchats [users|bots|groups|channels|inline|calls|forwards]`;
  `stickers [installed|masks|emoji|trending|archived|recent|favorite]`, `recent [stickers|chats]`, `savedgifs`: the node
  answers empty lists for the sticker and GIF catalogues. `proxy list|add|remove|enable|disable` is TDLib's own list
  (nothing reaches the server).

## Gap commands (row 207)

`GAPS.md` lists every TDLib 1.8.68 request the Horn server can serve and how it is covered; `FINDINGS.md` has the server findings
(TC-22 to TC-26; all five are decided now, see `FINDINGS.md`). New in this round (each has a script `tests/t70` to `t78`; `help COMMAND` has the usage):

* Forum topics: `send|reply|send*|poll --topic ID`, `topic info|history|link|pin|unpin|reorder|notify|hidegeneral|readmentions|
  readreactions|unpinall`, `typing CHAT ACTION [--topic ID]` (typing recordvideo uploadvideo recordvoice uploadvoice uploadphoto
  uploaddocument choosesticker chooselocation choosecontact playgame recordvideonote uploadvideonote emoji cancel),
  `draft CHAT [--reply ID] [--topic ID] [--md|--html] TEXT`, `drafts clear`, `channel viewastopics CHAT on|off`.
* Messages: `replied`, `props` (what you may do with a message), `author`, `linkinfo URL`, `bydate`, `position`, `positions`,
  `purge CHAT --from USER | --dates MIN MAX [--revoke]`, `sendas CHAT [SENDER]`, `searchsent`, `instantview`, `searchposts`,
  `pollopt list|add|del`, `checklist new|add|done|undone|edit|show`, poll options `--shuffle --hide-results --members-only
  --description --countries`, `readreactions`, `delreactions CHAT MSGID SENDER`, `reportreaction`, `saved tags|taglabel|search|bydate|reorder`.
* Chats: `chatsearch QUERY [--server] [--type bot|channel]`, `recentfound`, `topchats remove`, `similar`, `checkusername`, `mypublic`,
  `discussion groups|CHAT GROUP|off`, `inactive`, `commongroups`, `protect`, `translatable`, `chatreactions CHAT all|none|EMOJI...`,
  `group upgrade`, `defaultttl`, `notify exceptions|reactions`, `pinchat reorder` (run `chats` first), `hidebar`, `folder suggested|tags|count`.
* Channels: `channel sign|jointosend|joinrequest|history|antispam|gigagroup|reportspam|notspam|usernames|linkcounts|linkmembers|
  deleterevoked|newprimary|canowner|ownerafter`.
* Contacts: `contact addid|note|imported|reset|link|importlink|photo|suggestbirthday|share`, `closefriends`, `findphone`.
* Account: `archivesettings`, `privacy readdate|newchats`, `lang list|info|strings|sync|use`, `appconfig [KEY]`, `timezones`,
  `phoneinfo`, `option NAME [VALUE]`, `registerdevice`, `autosave`, `autodownload`, `sessions confirm`, `usernames`, `maintab`,
  `music list|add|rm|check`, `color`.
* Files: `fileinfo`, `canceldownload`, `deletefile`, `storage`, `netstats`, `downloads add|list|pause|resume|remove|clear`,
  `uploadfile PATH` (waits until TDLib has uploaded every byte), `download FILE_ID [--offset N] [--limit N] [--async]`,
  `savedgifs add|rm`.
* Bot accounts: `botinfo name|about|description [--lang L] [TEXT]`, `botcommands get|set|reset [--scope S] [--lang L]`,
  `botrights group|channel RIGHT...`, `ownedbots`, `botcanwrite BOT [allow]`.

Answers worth knowing: checklists are sent although TDLib's documentation says Premium only; `maintab` accepts `posts` but
TDLib refuses the other tabs for a plain account ("Invalid profile tab"); `lang` sets TDLib's three language-pack options on first
use; `channel antispam` needs a larger group; `uploadfile` cannot wait for `is_uploading_completed` (TC-23).

## Row 263 commands (features Horn gained after 2026-12-06)

Each group has a script `tests/t79` to `t89` (run against a live node; the `# node:` header of a script names the switches
the node needs). `help COMMAND` has the usage.

* Sender chats and invite links: `block --chat CHAT` and `unblock --chat CHAT` (a channel that posts in its discussion group as
  itself; `blocked` lists it as `messageSenderChat`), `channel invite CHAT --plain` (no name, limit or expiry: a NEW link each
  time, not the primary one; `--name NAME` sets a name). `block USER_ID` now uses `setMessageSenderBlockList` (the old request
  `toggleMessageSenderIsBlocked` is not in TDLib 1.8.68).
* Special sticker sets (node switch `[media] sticker_assets`): `stickerset SET_ID|NAME`, `animatedemoji EMOJI`, `customemoji ID...`,
  `reactionanim`, `topic icons`, `emojistatus default|themed|chat|themedchat`, `diceinfo CHAT MSGID` (the stickers and the value
  of a dice message).
* Link previews: `send|reply|edit|draft --previewurl URL --largepreview --smallpreview --previewabove` (with `--nopreview` as
  before), `linkpreview CHAT MSGID` (the preview and the options a text message holds).
* Paid media: `sendpaid CHANNEL STARS PATH... [--caption T] [--above]` (the node needs `messaging.paid_media_allowed`); a paid
  message prints as `<PaidMedia> 7 star(s): photo,photo caption` (`preview,preview` for a subscriber).
* Bots (a tdcli account logged in with `--bot-token`, or `account NAME --bot-token T`): `answerguest QUERYID TEXT` (a guest
  query prints as `~ guest-query id=...`; an answer names the caller: `guest bot caller user ...`), `managedbot create|token|access`,
  `botverify set|rm` and `verified USER_ID`, `ephemeral send|edit|del|drop`, `welcome CHAT list|add|edit|del|clear`,
  `send --rkb 'Text=users:ID[:MAX],Text=chat:ID[:channel];Plain'` (a reply keyboard with request buttons; no spaces in the
  texts), `shareusers CHAT:MSGID|prepared:BOT:ID BUTTON USER...`, `sharechat`, `preparedbutton save|get`, `setmenu TEXT URL
  --user USER_ID`.
* `operator METHOD PATH [JSON]`: one call of the node's operator HTTP API (`$TDCLI_OPERATOR_URL`, `$TDCLI_OPERATOR_TOKEN`; the
  node needs `HORN_NODE_HTTP_LISTEN` and `HORN_NODE_OPERATOR_TOKEN`), for the grants a bot test needs (guest bot, manager bot,
  verifier).
* Update lines: reactions of a bot's session (`~ reaction ...`, `~ reaction-counts`), `~ poll-answer`, `~ join-request`, `~ poll`,
  `~ chat-block-list`, `~ guest-query`, `~ managed-bot`, `~ ephemeral`, `~ welcome-messages`. The chat-setting lines that arrive
  with every chat (`chat-reactions`, `chat-permissions`, `chat-autodelete`, `chat-protected`, `chat-translatable`,
  `chat-view-as-topics`, `chat-pending-requests`, `chat-sender`, unread counts, `saved-tags`) print after `updates more` (or
  `updates only TYPE`), not by default. The draft line now shows the draft text (TDLib 1.8.68 keeps it in `content`).
* `tests/run.sh` header `# serve: PORT` serves `tests/data/web` on 127.0.0.1:PORT while a script runs (web pages for link previews).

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

## Row 265 sweep 5 (2026-12-20)

A full sweep of the suite and of every command (239 commands, 138 scripts and 4 partner scripts) against a fresh node built from the tree after
fix round 5 (TC-57 to TC-62 and TC-65 FIXED, TC-64 by design: `t127`, `t132`, `t140`, `t141`, `t145`, `t148`, `t150` and `p145` follow);
`FINDINGS.md` has the table (TC-66 to TC-80: 6 server findings open, 5 by design, 4 client bugs fixed). New scripts: `t151` a channel, a supergroup and a forum with 105 members, a bot with 100 users, 30 votes at
one instant, 10 folders (the limit), a chat list of 300 and a mass forward to 100 chats; `t152` a basic group filled to 200 members and the error name
past it; `t153` unicode and entity edges (RTL, zero-width, ZWJ emoji, surrogate pairs, texts of 1 and 4096 characters, 100 and 101 entities, overlapping and
invalid entities); `t154` media edges (0 and 1 byte, wrong extension, huge dimensions, animated WebP, truncated MP4, a 100 MB document, odd file names);
`t155` pagination edges with raw requests; `t156` privacy rules that act at once and a blocked user doing everything; `t157` every chat permission and every
administrator right; `t158` account edges (usernames, phone change, two-step passwords, sessions, deletion twice); `t159` compressible uploads (TC-66);
`t160` search after a burst; `t161` BotFather with every command and wrong input, bot buttons and refused payments; `t162` channel features (slow mode,
signatures, discussion, join requests, invite links, forum topics, admin log); `t163` forwards of every kind with the forward privacy, replies across chats,
pins, edits and deletes of other people's messages; `t164` the soak (5 users, 1000 messages in 10 minutes, SIGKILL and SIGTERM of the node, 7 devices
check every message once and in order); `t165` the confirmation of a phone number (`account.confirmPhone`); `t166` coverage probe; `t167` time edges.
New helper commands: `repeat NAME FROM TO` ... `endrepeat` in script files (the accounts of `t151` and `t152` are unrolled with it; in the body `@NAME@`,
`@NAME:3@` and `@NAME+10@`), `copyfile`, `mkzero`, `seqcheck`. `run_all.sh` reads `# logins: N` from a script that unrolls accounts itself. Client bugs
fixed: `info` of a channel with a username crashed (TDLib 1.8.68 lists active usernames as strings), `sendcontact` needed a last name although the
usage says it is optional, a client left running after a failed login or closed twice made libtdjson crash at the exit, a quoted `--kb '...'` kept its quote marks.

The sign-up limit: `run.sh` sets `HORN_NODE_SIGNUP_PER_IP=1000` (the setting `run_r4_r6.sh` uses; 100000 there for flows with many accounts). It lifts the
counter of sign-ups only. The other limits of one IP stay and no setting moves them: 20 login codes per hour (`auth.sendCode`, in memory: a node restart clears it),
30 handshakes per minute and 20 new connections per 10 s (a new client needs several), and per-IP read classes (FLOOD_WAIT_1 on the start-up reads of 20 clients at once).
So the big scripts log in 15 accounts, close them (`call close`), restart the node (`ctl restart`) and go on; after a restart with 15 clients still connected a new
client waited up to 5 minutes (TC-75); so `t151` closes the first 15 voters before the last restart and starts them again on their saved profiles (`account NAME PHONE` of a closed name signs in without a code).

## Row 265 sweep 4 (2026-12-19)

A full sweep of the suite and of every command (233 commands, 121 scripts and 4 partner scripts) against a fresh node built from the tree
after fix round 4 (TC-49, TC-50 FIXED, TC-52 by design: `t115`, `t122` follow); `FINDINGS.md` has the table (TC-56 to TC-65). New scripts
t126 to t150 test what the first three sweeps did not: the three observations of fix round 4 (t126 reactions made while offline, t127
`getChatPinnedMessage` of a group, t128 a storm of 15 clients that reconnect at once), a restart of the node in the middle of a script (t129),
a history of 300 messages (t130), 100 chats (t131), files of 50 MB, 300 MB and 1 GB (t132), two processes that act at the same instant
(t133, t145 to t147), a poll with ten answers and 16 voters (t134), the error each refusal gives (t135), a forum with 12 topics and a 10-item
album (t136), privacy rule combinations (t137, t148), a bot with 15 users (t138), special stickers and animations (t139), the global search (t140),
flood waits (t141), edits and deletes across two devices (t142), file references that expire (t143, reaches `getExtendedMedia`,
`unregisterDevice`, `getSavedMusicByID`), a channel with 20 members (t144), a profile without a message database (t149a, t149b, reach
`getDialogUnreadMarks`), who sees the counts of a poll (t150).

* `ctl restart|kill9 [SECONDS_DOWN] [--async]` and `ctl wait` stop the node (SIGTERM or SIGKILL), leave it down and start it again on the same
  database in the middle of a script; `tests/run.sh` does it (the script and the node run side by side).
* `calls METHOD [--since COUNT]` counts the node's logged calls of a method; `calls error:PREFIX` counts the calls answered with an error that
  starts with PREFIX (for example `error:FLOOD_WAIT`).
* `# second: FILE PHONE` in the header of a script starts a second tdcli process (`tests/p*.tdcli`) beside it; `barrier NAME COUNT`, `share NAME VALUE`
  and `await NAME` synchronise the two so that two users really act at the same instant. `# timeout: SECONDS` sets the time a script may run.
* `cmpfiles A B` compares two files by sha256; `download` captures the path (`download ID > PATH`); `mkfile` takes up to 2048 MB.
* `repeat NAME FROM TO` ... `endrepeat` unrolls the lines between them in a script file (`@NAME@`, `@NAME:3@` zero-padded, `@NAME+10@`; no nesting); `copyfile SRC DST`, `mkzero PATH BYTES [zeros|line|csv]` (a file that compresses well), `mkrandom PATH BYTES` (exactly BYTES incompressible bytes: part and big-file boundaries),
  `seqcheck CHAT PREFIX,PREFIX COUNT` (texts `PREFIX NNN` all there, once, in order) and `tdlog REGEX` (lines of the TDLib log, `--verbosity 4`) are test helpers; `account NAME PHONE --retries N` tries a login again when the node is busy;
  `# logins: N` in a script header tells `run_all.sh` how many logins the script makes when it unrolls them itself.
* One node allows about 20 logins per IP per hour and 20 new connections per 10 s per IP (TC-63, TC-75): a script with more than 18 accounts fails to log
  in unless it closes its clients and restarts the node (`t151`, `t152`); `run_all.sh` batches the scripts by the number of logins.

## Row 265 sweep 3 (2026-12-19)

A full sweep of the suite and of every command (227 commands, 95 scripts) against a fresh node built from the tree after fix
rounds 1 to 3; `FINDINGS.md` has the table (TC-49 to TC-55). The old scripts follow the fixes (TC-31, TC-36 to TC-40, TC-42 are
FIXED: t79, t91, t94, t100, t102, t106 to t109, t66). New scripts: t110 to t114 reach the Native methods that no script had called
(the list of what is still never called, with the TDLib request of each, is `docs/review/tdcli-coverage.md` of the Horn tree: 324 of
378 Native methods were called, the other 54 are unreachable by TDLib, refused by TDLib itself or edge wrappers); t115 a client
that goes offline and returns (TC-49), t116 three users sending at once and 100-message bulk calls, t117 the server's own right
checks reached with stale client rights, t118 invite links with limits and expiry, t119 and t124 and t125 live settings, a second
device and profile changes seen by push, t120 and t121 every command with garbage arguments and with ids that name nothing, t122 voice
notes (TC-50), t123 themes and backgrounds (Refused, I-5).

* `mkfile PATH MEGABYTES` writes a file of random bytes (a helper for uploads of more than 10 MB, big file parts).
* `TDCLI_NO_DB=1` starts TDLib without its databases.
* A command with a wrong argument prints its usage after the Python error (`bad arguments: ... (usage: ...)`).
* `tests/run.sh` keeps one node call log per start (`$RUN/calls.N.jsonl`; `TDCLI_CALLS_DIR=DIR` copies them at the end) and fails a script
  that prints a Python traceback; `run_all.sh` keeps t20 and t21 in one batch.
* `tests/data/sticker.webp` is a real 64x64 WebP now (it was a 33-byte stub).

## Row 265 sweep 2 (2026-12-18)

A full sweep of the suite and of every command (226 commands, 79 scripts) against a fresh node; `FINDINGS.md` has the table
(TC-36 to TC-48). Scripts `tests/t90` to `t109` are new: text edges (t90), media kinds with the animation attribute (t91), groups,
supergroups, channels and forums (t92), account, second device and privacy (t93), BotFather and bots (t94), rare paths through
`call` (t95), secret chats (t96), scheduled messages, calls and Stars (t97), polls, searches and chat management (t98), a burst
and two devices (t99), a bot as administrator (t100), poll results (t101) and close (t102), auto-delete expiry (t103), comments,
mentions and forwards (t104 to t106), mention counters (t105, t107 to t109). The scripts that show an open server finding assert
today's behaviour and say so in a comment (`# TC-NN (open, server)`); when the fix lands the assertion changes.

* `TDCLI_SECRET_CHATS=1` starts TDLib with `use_secret_chats` (default off; with it off `call createNewSecretChat` aborts TDLib).
* `mute CHAT SECONDS` cuts the time at 2147483647 (an int32).
* Test data: `tests/data/silent.mp4` and `audio.mp4` (real MP4 files of the Horn flow 196: without and with an AAC track) and
  `dot.gif` (a valid 1x1 GIF). The old `clip.mp4` has no `hdlr` box, so Horn cannot tell that it has no sound and keeps it a video.
* By design, so not defects (evidence in `FINDINGS.md`): a reply to an id TDLib does not hold is dropped by TDLib (TC-46); TDLib
  reads `remote.is_uploading_completed` as false for any preliminary upload (TC-23); another member sees a changed list of
  available reactions only while the chat is open (TC-25); `getChatAvailableMessageSenders` is empty for a plain supergroup
  (TC-26); a bot learns the id of an ephemeral message from `updateMessageSendSucceeded` (`raw on`, TC-32); a welcome list can be
  overwritten by an older answer when `clear` follows `add` at once (TC-35); BotFather serves the commands of I-3 P-1 only (TC-44);
  unserved features answer `METHOD_INVALID`, `SCHEDULE_DATE_INVALID`, or, for Stars, nothing (TC-45).

## Record and replay

`--record FILE` writes `{"t", "kind": "request"|"event", "obj", "account"?}` lines. `--replay FILE` logs in, sends the
requests that commands made (those with an `@extra`: not the login steps) one after another, waiting for each answer, and
prints `replay N/M TYPE: ok|error CODE MESSAGE` and `replay done: ...`. Only the main account is replayed. Ids in the
requests are those of the recorded run, so replay against the same server state (or accept errors for ids that no
longer exist). Without `--script` tdcli ends after the replay; with one it runs the script next.

## Tests

`tests/run_all.sh` runs every script in batches (the server allows about 20 login codes per IP per hour, so a node
serves at most 14 logins; each batch gets a fresh node). `tests/run.sh [SCRIPT...]` (`TDCLI_NODE_WAIT=N` waits N x 0.25 s for a slow node to listen) starts a horn-node on a throw-away database of the shared dev TiDB (127.0.0.1:4001; it
never starts or stops the TiDB), runs `tests/t*.tdcli` (or the named scripts) and an interactive-mode test on a
pseudo terminal, stops the node and drops the database. The patched TDLib dials only `127.0.0.1:8443`, so the runner
takes the same lock directory as the R4 flows (`/tmp/r4-flow.lock`) and refuses to start when the port is busy.
Environment: `NODE_BIN` (default `/tmp/horn-target/node/debug/horn-node`), `HORN_REPO`, `TDCLI_LIB`, `PY`,
`TDCLI_TEST_TIMEOUT` (seconds per script, default 240), `NO_PTY=1`. Script headers: `# phone:`, `# args:` (`@RUN@` is the
run directory), `# env:`, `# node:` (environment of the node: it is restarted, on the same database, when a script wants
another one; the e-mail codes land in `$RUN/operator.log`), `# serve: PORT` (serve `tests/data/web` on 127.0.0.1:PORT while the script runs), `# exit:` (the exit status the script must end with). Use a different phone in each script:
the server limits login codes per phone number.

## Not built: not supported by Horn

Nothing of phase 1 is blocked: login, `sendMessage`, edits, deletes, reactions, reads, typing and the updates are served.

Phase 2:

* Scheduled send (`--schedule TIME`), listing and sending scheduled messages: `messages.sendMessage`, `sendMedia`,
  `sendMultiMedia` and `forwardMessages` with `schedule_date` answer `SCHEDULE_DATE_INVALID` for every date (the Horn
  source says "Not built"); `messages.sendScheduledMessages` and `deleteScheduledMessages` are Refused and
  `messages.getScheduledHistory` is a Stub.
* Custom emoji as a working feature: the `customemoji` entity is sent, but TDLib removes it for an account without
  Premium (`messages.getCustomEmojiDocuments` is a Stub), so it has no effect.
* Voice waveform (optional in the task): not built.

Phase 3:

* Login-url buttons (`pressurl` on a login button, `getLoginUrlInfo`): `messages.requestUrlAuth` is a Stub and
  `messages.acceptUrlAuth` is Refused; the node also refuses a bot's message with such a button (`BUTTON_TYPE_INVALID` on
  `messages.sendMessage`), so no command was built.
* Opening a bot menu button or any web app (mini apps are out of scope): `messages.requestWebView` and
  `messages.requestSimpleWebView` are Refused. `menu` only prints the button.
* Game buttons and payment (buy) buttons: games and payments are not served.

Phase 4:

* Channel and group statistics (`channel stats`, `getChatStatistics`): `stats.getBroadcastStats` and
  `stats.getMegagroupStats` are Stubs; the full info says `can_get_statistics=false` and TDLib answers "Chat
  statistics are not available", so no command was built.
* Boosts (`getChatBoostStatus`, `getChatBoosts`, apply a boost): `premium.getBoostsStatus`, `getBoostsList`,
  `getMyBoosts`, `applyBoost` are Refused.
* Sending into a forum topic and topic pins: built in row 207 (`--topic`, `topic pin`).
* Administrator custom titles: the TDLib build has no `custom_title` any more; the tag is set with `setChatMemberTag`.

Phase 5:

* Setting or clearing the emoji status (`setEmojiStatus`): TDLib answers "The method is available only to Telegram
  Premium users" before anything reaches the server (`account.updateEmojiStatus` is Native, but Premium is out of scope).
  Themed emoji statuses (`getThemedEmojiStatuses`): they need `messages.getEmojiStatusGroups`, which is not served, so
  TDLib never answers.
* Finishing the password recovery from a signed-in session (`recoverPassword`): `auth.recoverPassword` answers
  `INPUT_METHOD_INVALID` for an authorized key. The recovery works at the login (`auth recoverwith`); the code request
  and check (`password recover`, `recovercheck`) work in a session.
* `resetPassword` and `cancelPasswordReset` at the password prompt of a login: `account.resetPassword` needs an authorized
  key (401); they work in a session as `password reset` and `password cancelreset`.
* Choosing a data centre: TDLib has no request for it (only `--test-dc`), and `help.getProxyData` (promoted proxies) is not
  in the method table. Proxies themselves are kept by TDLib and never reach the server.
* `sessions canaccept` for secret chats: secret chats are out of scope.

Row 263 (2026-12-17):

* Cross-chat replies (row 236), photos and documents by URL (row 239), inline results other than text (row 241), animated profile and
  chat photos (row 242), a bot's hash 0 (row 243), the rich message (row 244) and the animation attribute (row 249): Horn built them
  after this run; the commands are in "Row 263 run 2" below.
* Blocking the sender of a reply from the replies thread (`blockMessageSenderFromReplies`): `contacts.blockFromReplies` is Refused.
* Replying to a callback query with an ephemeral message (`replyToCallbackQueryWithEphemeralMessage`), ephemeral media and user
  commands: row 248 keeps them out; `ephemeral send|edit|del` covers the text messages that are served.
* Buying paid media and every payment (`getPaymentForm`, `sendPaymentForm`), sticker packs of one's own (`createNewStickerSet`),
  choosing an emoji status, premium and TON gift sticker sets (`STICKERSET_INVALID`), voice and video calls (row 259 is a plan),
  scheduled messages, translations, statistics and boosts (unchanged from the lists above).
* Cells, moves, the visiting login, the QR hop and polls across cells need no command: a client sees the same requests
  (`poll`, `vote`, `auth qr`, `qrconfirm` work as before); only the node setup differs.

## Row 265 sweep 6A (area A: messages, media, files, polls, search, privacy, account)

New scripts `t168` to `t193` (nothing numbered `t194` and above from this sweep; B's are `t200` and up): edit chains and replies to gone messages (t168), search by every
filter in pages of 3 (t169), poll kinds (t170), voice and video notes on three devices (t171), reaction limits (t172), dice values (t173), Saved Messages with many topics
(t174), file sizes at the part edges (t175) and the 2000 MiB limit (t176, 10 minutes), 500 contacts (t177), a folder of 100 chats (t178), the effect of a terminated
session (t179), an account deleted with things pending (t180), privacy keys read by fresh viewers (t181, t190), notifications and counters (t182), 30 drafts (t183),
sticker lists (t184), the profile (t185), the two-step cycle with the recovery e-mail (t186), the same value set twice (t187), unread counters (t188), the limits of
the app config against the server (t189), a blocked user in groups (t191), album operations (t192), contacts without a database (t193). Lessons for script writers:
`open +PHONE` makes a contact of that user (the privacy rules of `contacts` then match him; let the viewer make the group with A instead); a send in `nowait` mode
captures the local id, not the server id (use blocking sends when the id is used later); `forward A B 1-9999999` needs real ids (a range is read from the newest id
down); the node limits 3 code requests per number and network a day (a fourth login of one number in a test is `PHONE_NUMBER_FLOOD`). The lock file of `run.sh` is
polled every second and `run_all.sh` waits `TDCLI_BATCH_GAP` seconds between two batches, so that two sweepers sharing port 8443 alternate.

## Sweep 6 (merged, 2026-12-21)

Two sweepers ran at the same time: area A (messages, media, polls, search, privacy, account; TC-81 to TC-88, scripts t168 to t193) and
area B (groups, channels, forums, bots, big groups, soak, restarts, two cells; TC-131 to TC-143 in `FINDINGS-6b.md`, scripts t200 to t222 and
the two-cell scripts c221 and c222, new commands `botapi`, `eventlog`, `answerinlinegen`, `botcommandsgen`, `cell`; `README-6b.md`,
`tests/run_cells.sh` starts two cells). Counts after the merge: 244 commands, 186 scripts (`tests/t*.tdcli`), 2 two-cell scripts
(`tests/c*.tdcli`, not part of `run_all.sh`) and 4 partner scripts. Four scripts changed by both sweepers (t157, t158, t159, t161) keep sweeper A's text.

## Sweep 7 (2026-12-22, one worker, both areas)

New scripts `t223` to `t240` (live device against fresh device in a private chat and in groups, search text specials, contacts of numbers not yet registered, an offline backlog of 1,500 updates,
clearing history in every variant, transfers cut by a SIGKILL, links and usernames, hidden history, forum counters, edits of media, search of people by name, a bot's keyboards in a channel, sends while the
node is down, reactions read by a fresh device, reads of a hidden history, the unread count of a forum, sends after two kills) and the two-cell script `c223` (media, profile and group across cells).
New commands: `histdump CHAT PATH [--max N]` writes one normalised line per message of a chat and the chat's counters (`TDCLI_DUMP_NOREACT=1` leaves the reactions, the comment read mark out;
`TDCLI_DUMP_VIEWS=1` adds views and forwards); `difffiles A B [--skip REGEX]` prints the lines that differ. `read CHAT MSGID` of a message in a forum topic reads through the topic
(`messages.readDiscussion`; TDLib needs `topic list` first); `search` takes a query with a lone quote or a trailing backslash. `FINDINGS.md` has the table (TC-89 to TC-110); t228 and t240 are
informational (TC-106: TDLib's reconnect back-off after two kills 5 s apart).

## Sweep 8 (row 265, worker w281a, 2026-12-23)

New scripts: `t241` (what the deletion of an account does to groups, channels and chats), `t242` (a bot sends and changes over the Bot API, read back through MTProto), `t243` (about 130
requests of stubbed or refused features: stories, boosts, business, Stars, calls, statistics, folders' invite links, scheduled messages), `t244` (chat list of a live device against a fresh one),
`t245` (TC-134 holds), `t246` to `t250` (unread reactions, text mentions on a fresh device), and the two-cell scripts `c224` (profile, counters, deletion across cells) and `c225` (the move of a
user to another cell). New commands: `chatsdump PATH [main|archive] [--folder ID]` (one line per chat of the list, `TDCLI_DUMP_NOMARKS=1` leaves the read marks out), `movecell USER_ID 1|2
[--settle S] [--target open|closed]` and `movestatus USER_ID` (they run `horn-move`; `HORN_MOVE_BIN=/path/horn-move tests/run_cells.sh ...` gives them the database URLs of the two cells and the
global plane). `histdump`, `chatsdump`, `mkfile`, `mkrandom` and `mkzero` make the directory of their file (TC-120). Script updates: t135 (13 options, TDLib refuses itself), c222 (the lines that
expected the TC-137 bug are gone, `not Chat not found` is asserted), c223 (a contact shows its saved name). `docs/review/tdcli-findings-9.md` of the Horn repo has the table TC-111 to TC-120.

## Sweep 9 (row 265, worker w283a, 2026-12-24)

New scripts: `t251` (the deletion of the owner of a Bot API bot: DL-6, the bot goes with him), `t253` (unread count and chat list of a member added, joined by link, approved: TC-121), `t257`
and `t258` (a member added to a broadcast channel: unread 11), `t264` (TC-122: two dialogs with the same top date and id loop `getDialogs`), the two-cell scripts `c226` (visiting login, QR hop,
terminate across cells; run with `HORN_NODE_FRESH_RESET_GUARD_SECS=0`), `c227` (hidden history, polls, reactions, forum topics with members of both cells; `TDCLI_XPOLLS=1`, and
`HORN_NODE_CELLS_FORWARD_SEARCH=1` for the search of a foreign channel) and `c228` (the move of a user who owns channels, then `horn-move channel-move` of a supergroup and a channel).
New commands: `movechannel CHAT_ID 1|2 [--settle S] [--forward S] [--precopy] [--with-polls] [--max-rows N] [--target S]` and `movechannelstatus CHAT_ID [purge|abort]` (they run `horn-move`
like `movecell`; CHAT_ID is the TDLib chat id). `t151` also switches the two toggles of a supergroup of 106 members; `t116` waits for the group before C sends. Two chats made in the same
second with a message each can make `chats` empty (TC-122): scripts that list a user's chats space their chats two seconds apart. `repeat` does not nest.
`docs/review/tdcli-findings-9b.md` of the Horn repo has the table TC-121 to TC-126.

RENAMED 2026-12-29 (owner): the ids TC-181 to TC-193 of sweep 6 part B are now TC-131 to TC-143 (same order, minus 50). Every reference in the docs, queue rows, decision rows, code comments and tdcli scripts was rewritten; the old id is shown as "renamed from" on each finding. Not rewritten: the migration comment `horn-botapi/migrations/0007_chat_joined.sql` (a changed comment changes the migration checksum) and `docs/review/fix-round-7b-scripts.diff` (a patch file); file names `tdcli-w277b-tc185.tdcli` and `t245_tc184_owner_fresh_history.tdcli`. Full table: `docs/review/tdcli-finding-renames.md`.

## Sweep 10 (row 265, worker w286a, 2026-12-28)

No new command. New script `c229_cross_cell_forwarded_admin_calls` (a member of cell 2 and an admin of cell 1 run the same 27-step block of admin calls on two supergroups and a channel of cell 1: the 31 calls that fix round 10 part C forwards to the home
cell; run with `TDCLI_XPOLLS=1 HORN_NODE_FRESH_RESET_GUARD_SECS=0 HORN_NODE_CELLS_FORWARD_SEARCH=1 tests/run_cells.sh`). Script and runner fixes: `t237` (TC-127), `t264` (TC-128), `run.sh` and `run_cells.sh` kill the watchdog's `sleep` (TC-129),
`c229` album caption and capture (TC-130). `FINDINGS.md` has the table TC-127 to TC-130 (all client, FIXED). The sweep found no open server bug of medium or higher severity. Counts: 229 scripts (220 single node, 9 two-cell), 244 commands.

Status of the findings, 2026-12-31 (row 291): `FINDINGS.md` and `FINDINGS-6b.md` follow the Horn decision rows (TC-1 to TC-143: FIXED or CLIENT FIXED where a fix is on main, BY DESIGN, ACCEPTED, SKIPPED; no id is open as a server bug). The two-cell scripts are `tests/c221` to `tests/c229` (run `tests/run_cells.sh tests/cNNN_*.tdcli`; not part of `run_all.sh`).

## Row 291 (2026-12-31, worker w323a)

Statuses of `FINDINGS.md` and `FINDINGS-6b.md` brought up to the Horn decision rows; sweep 10 section added (TC-127 to TC-130). `t163` follows row 236 (the reply to a message of another chat is sent; a wrong quote offset gives `QUOTE_TEXT_INVALID`; TDLib drops an unreadable target itself, TC-146). `c229` has the calls of row 281 parts 1, 1b and 2 (forwards, the callback answer of a bot of cell 1, an inline result of a bot of cell 2, typing, the action bar, a spam report, the owner transfer). `c227` waits for the `FAILED sent` line (TC-145). `t163`, `t234`, `t238`, `t242`, `c227` and `c229` were run against a node built from Horn main and passed. New findings: TC-144 (server: an album of a member of cell 2 into a supergroup of cell 1 fails with `FILE_ID_INVALID`), TC-145, TC-146. The ids now run TC-1 to TC-146.

## Row 293 (2026-12-31, worker w327a): TDLib flows of rows 236, 239, 241, 242, 243, 244, 284, 285, 286, 289

Two new commands: `sendcontent CHAT JSON` (sends any `InputMessageContent` given as JSON, for example a rich message or a media by URL, waits for the delivery result like `send`:
`sent content: message id N` or `FAILED sent content: message id N: 400 NAME`; `> NAME` keeps the id) and `editcontent CHAT MSGID JSON` (`editMessageText` with a raw content).
New scripts, each run 3 of 3 on a node built from Horn main (`--features replay-srp,s3`, own database, `tests/run.sh`); the node environment of a script is its `# node:` line:

* `t300` cross-chat reply (row 236) into a basic group, a supergroup, a forum topic and a channel, the target a channel post, the sender's own copy against the reader's, an edit keeps the header.
* `t301` / `t306` bot hash 0 (rows 243 and 286), switch ON (default) and `HORN_NODE_BOTS_ZERO_ACCESS_HASH=0`: a bot logged in by token with an empty database reads and writes to a user who wrote to it, not to a stranger; a block takes it away.
* `t302` rich message input (row 244; `inputMessageRichMessage` with blocks) in a private chat, Saved Messages, a basic group, a supergroup, a channel, a draft on a second device, a forward (keeps the rich body since Horn row 288; it was plain text before), the refusals, the 500-block limit.
  `t303` is the EDIT of a rich message; it failed 3 of 3 before Horn row 295 (TC-147, FIXED, RMI-13) and passes 3 of 3 now.
* `t304` / `t305` animated profile and chat photos (rows 242 and 285), `HORN_NODE_MEDIA_PROFILE_VIDEO=1` and the default (OFF). The videos `tests/data/anim_square.mp4`, `anim_wide.mp4` and `anim_long.mp4` were made with the crates the Horn video probe
  uses (OpenH264 encoder and the `mp4` writer; test `video_fixture` of horn-media), because no encoder is installed here; `clip.mp4` is no H.264 and is the "not H.264" refusal.
* `t307` inline media results (rows 241 and 289) answered by a bot over MTProto with the remote file ids of objects it owns: photo, file, gif, video, audio, voice, sticker, geo, venue, contact; a received photo and another bot's photo are `FILE_ID_INVALID`.
* `t308` (rows 284 and 289) a bot sends photo, document, animation, video, audio, voice and sticker BY URL over the Bot API (the runner serves `tests/data/web` on 127.0.0.1:8901), the fetch refusals, then answers an inline query over the
  Bot API with the eight cached `*_file_id` results; `t309` (row 239) media by URL over MTProto (`inputFileRemote`, user and bot). Node: `HORN_NODE_BOT_API_LISTEN=127.0.0.1:8453 HORN_NODE_BOT_API_LOCAL_PROFILE=1 HORN_NODE_MEDIA_REMOTE_URL=1`.

Not run: `inputChatPhotoSticker` (needs a sticker set), the refusals of rows 236 (TC-146) and 241 that TDLib never sends, `rich_message_posting` and the rich HTML or Markdown sources (bots only, Horn refuses them).

## Row 263 run 2 (2026-12-31, worker w330a): the commands for rows 236 to 244, 249 and 281

Branch `row263b` of this repo (from `main` 7ecaad1). Existing outputs are unchanged. What a TDLib client can reach of those rows and the commands for it:

| Row | Feature | Command |
| --- | --- | --- |
| 236 | reply to a message of ANOTHER chat, with a quote | `reply CHAT SRCCHAT:MSGID TEXT`, `send CHAT --reply SRCCHAT:MSGID TEXT`, the same `--reply` on every `send*` media command and `rich`, `draft CHAT --reply SRCCHAT:MSGID`; `--quote TEXT [--quotepos N]` names the quoted part (also in the same chat: `reply CHAT MSGID --quote TEXT --quotepos N`) |
| 239 | media by URL (`inputFileRemote`) | every `send*` media command (`sendphoto`, `sendfile`, `sendvideo`, `sendanimation`, `sendaudio`, `sendvoice`, `sendsticker`), `album` and `editmedia` take an http(s) URL in place of PATH; a photo wants `--size WxH`, a video `--duration S --size WxH` (nothing local to read). The node needs `[media] remote_url` (env `HORN_NODE_MEDIA_REMOTE_URL=1`) |
| 241, 289 | a bot answers an inline query with media, location, venue, contact | `answermedia QUERYID [--caption TEXT] KIND ID ARG... [+ KIND ID ARG...]` (bot account; KIND photo, file, gif, video, audio, voice, sticker by remote file id of an object the bot owns, geo, venue, contact); the user's `inline` and `sendinline` already listed and sent them |
| 242, 285 | animated profile, chat and personal photos, sticker photos | `setphoto PATH --animation [--frame SECONDS]`, `chatphoto CHAT PATH --animation`, `channel photo CHAT PATH --animation`, `contact photo USER PATH --animation`; `--sticker SETID:STICKERID` or `--emojisticker CUSTOM_EMOJI_ID` with `--bg RRGGBB[,RRGGBB]` in place of PATH; `photos` shows `animation=FILE_ID main frame Ns` and `sticker=TYPE`. The node needs `[media] profile_video` (`HORN_NODE_MEDIA_PROFILE_VIDEO=1`) |
| 244 | rich message | `rich CHAT BLOCK...`, `rich edit CHAT MSGID BLOCK...`, `rich draft CHAT [BLOCK...]`, `richtext CHAT MSGID` (the blocks as plain text; a media block ends with `{photo WxH file=ID size=N remote=ID}`); BLOCK is `h1:T h2:T h3:T p:T pre:T pre.LANG:T footer:T quote:T[|CREDIT] list:A|B olist:A|B div photo:PATH[|CAPTION] video:PATH document:PATH audio:PATH collage:P1|P2 slideshow:P1|P2 json:{InputPageBlock}` (a bare word is a paragraph); options `--rtl --auto --silent --protect --reply --topic --keepdraft`. `sendcontent` and `editcontent` (row 293) stay for any other content |
| 238 (i) | inline button that opens a profile | `--kb 'Text=user:USER_ID'` (also `editmarkup`); `keyboard` already printed `user` buttons |
| 249 | silent MP4 and GIF sent as animation | no new command: `sendanimation` of a silent MP4 or a GIF arrives as an animation, `sendvideo` as a video (script t316) |
| 237, 238 (a to h), 240, 243, 281 | no new command | `poll --members-only --countries` and `setmenu --user` exist already; row 243 and 281 need no client command (a bot login by token and the two-cell scripts of `c229`); row 238 (a) to (h) have no TDLib request (see below) |

New scripts, each run on a node built from the Horn tree of this run (`--features replay-srp,s3`), own database, `tests/run.sh`:

* `t310` the reply options: `reply`, `send --reply`, `sendphoto --reply`, `draft --reply`, a quote in another chat and in the same chat, a wrong quote (`QUOTE_TEXT_INVALID`).
* `t311` media by URL: photo, file, video, animation, audio, an album, `editmedia`, the refusals (`MEDIA_INVALID` for a page as a photo, `WEBPAGE_CURL_FAILED`), a non-http URL is read as a path. Node `HORN_NODE_MEDIA_REMOTE_URL=1`, serves `tests/data/web` on 8901.
* `t312` animated profile photos by the commands: user, group, supergroup, channel, personal photo, the refusals, a sticker photo (a set sticker on a gradient, a custom emoji), `--suggest` (METHOD_INVALID). Node `HORN_NODE_MEDIA_PROFILE_VIDEO=1`.
* `t313` rich messages by the commands: nine block kinds, Saved Messages, a reply, a draft read by a second device, the refusals, a text edit that makes the message plain.
* `t314` `rich edit`: the edit that `t303` does with `editcontent`; failed before Horn row 295 (TC-147, FIXED) and passes 3 of 3 now.
* `t315` `answermedia`: photo, file, geo, venue and contact results answered, listed, sent and received; a received photo is `FILE_ID_INVALID`; the `user:` button.
* `t316` the animation guess: `sendanimation` of a silent MP4 and of a GIF are animations, `sendvideo` of the same MP4 and of an MP4 with audio are videos, on a second device too; the saved GIF list.

Seen on the way (Horn behaviour, nothing changed there): a document by URL is sniffed by the node, so the 210-byte `song.mp3` sent with `sendaudio URL` arrives as a document, and a silent MP4 sent by URL as a video, not an animation (the guess of row 249 is for uploads);
a profile button naming the bot itself is `BUTTON_USER_INVALID` (a user the bot knows works; the access-hash check is the open part of row 238 (i)); `suggestUserProfilePhoto` is `METHOD_INVALID` (row 242 did not build it).

Not built, with the reason:

* Voice and video note drafts (row 240): TDLib 1.8.68 keeps them local and never sends `saveDraft` for them; the row is closed as not applicable.
* Rich messages from HTML or Markdown sources, thinking, map and embed blocks (rows 244 and 241, refused by the server with `INPUT_CONSTRUCTOR_INVALID` or `MEDIA_INVALID`); `getRichMessage` is an empty stub. `rich` builds text blocks and, since row 340, media blocks; `rich json:` sends any block, to meet the refusal.
* The refusals of row 236 (`REPLY_MESSAGE_ID_INVALID`, `CHAT_FORWARDS_RESTRICTED`): TDLib drops a reply to a target the sender cannot read itself (TC-146), so the client never reaches them; the Rust tests hold them.
* Game, invoice and rich-message inline results, `thumb` and `content` web documents of an inline result (row 241): refused by the node (`RESULT_TYPE_INVALID`).
* Row 238 (e), (g), (h), (j): no "contact joined" notice exists; TDLib 1.8.68 has no request that unpins a Saved Messages topic or sends `video_timestamp` or `with_my_score`; the attached-stickers list is a Stub.
* Row 237: a poll media or an answer media (refused `MEDIA_INVALID`; TDLib 1.8.68 has no field for them) and voting limited by country (checked by TDLib itself; the node has no country source).

## Row 294b (2026-12-31, worker w334a): TDLib check of the fixes of Horn rows 294 and 295

Node built from the Horn tree `557e9f36` (`--features replay-srp,s3`, own target dir). `t303`, `t314`, `t302`, `t313`, `t300`: 3 of 3 runs, all ok (`t303` and `t314` were the two that failed). `c229` (`tests/run_cells.sh` with `TDCLI_XPOLLS=1 HORN_NODE_FRESH_RESET_GUARD_SECS=0 HORN_NODE_CELLS_FORWARD_SEARCH=1`): 3 of 3 ok, "C: album" prints no `FAILED album message` and B of cell 1 receives both photos of C of cell 2 (TC-144 FIXED). `t30`, `t32` (single-cell media and albums) and `c223` (media across cells): 1 run, ok. Findings now run TC-1 to TC-147: TC-144 and TC-147 FIXED, TC-145 client fixed, TC-146 by design (TDLib). No script was changed except the header comments of `t303`, `t314` and `c229`.

## Row 340 (2026-12-31, worker w340a): TDLib flows of Horn rows 287 (media in a rich message) and 288 (a forward keeps the rich body)

Branch `row287b` of this repo (from `main` 61b4867, not pushed). Node built from the Horn tree `80f43bca` (`--features replay-srp,s3`, own target dir), `tests/run.sh` and `tests/run_cells.sh`.

Commands: `rich` takes media blocks, `photo:PATH[|CAPTION]`, `video:PATH`, `audio:PATH`, `document:PATH[|CAPTION]` (TDLib uploads the file with the message, `inputPageBlockPhoto` and the others), `collage:P1|P2|P3` and `slideshow:P1|P2` (photos), and `PATH` written `#ID` names a file TDLib already holds (the `file=ID` of `richtext`), which is how an edit keeps or moves an object; `richtext` prints `{photo WxH file=ID size=N remote=RID}` after a media block, so a script can `download` it. A forward is `forward` (a copy, `--copy`, is `[null]` in TDLib 1.8.68: TC-149; `t323` copies with a bot).

* `t317` photo and document blocks with captions in a private chat: B reads the blocks, downloads both (the document equals the file, the photo is TDLib's re-encoded upload and equals A's own download), A's and B's `remote` ids differ; a photo alone; Saved Messages; a collage. 3 of 3.
* `t318` the limit (50 uses of one photo pass, 51 are `MESSAGE_TOO_LONG`), the rights of a supergroup (`CHAT_SEND_PHOTOS_FORBIDDEN`, `CHAT_SEND_DOCS_FORBIDDEN` reach the server because the sends are queued while the client is offline), a draft with a photo (`MEDIA_INVALID`). 3 of 3.
* `t319` edits: keep, drop one of two, swap for another message's photo, drop all, bring a photo into a text rich message, a new local file, a text edit makes the message plain, a dropped photo named again (`FILE_REFERENCE_0_EXPIRED`, last). 3 of 3.
* `t320` forwards of a rich message with a photo and a document (private chat with header, plain rich message, Saved Messages, basic group, supergroup, channel; the TDLib copy is `[null]`; the automatic forward of a channel post into its discussion group; late devices read the supergroup and discussion copies from the server). 0 of 3 before Horn RMI-24 (TC-148: a push to a member of a supergroup or channel carried `photoEmpty`); 3 of 3 after it (row 348b).
* `t321` the same message sent into a basic group, a supergroup and a channel, read by a member as pushed, by a second device, and by a device that signs in afterwards; an edit. 0 of 3 before Horn RMI-24 (TC-148 only); 3 of 3 after it (row 348b).
* `t322` file references that live 5 s (`# node: HORN_NODE_FILEREF_TTL_SECS=5`): downloads after 9 s reload the source message in a private chat and a basic group and succeed. The supergroup and channel parts pass for a late device and fail for a pushed copy before RMI-24 (TC-148); 3 of 3 after it.
* `c230` (`tests/run_cells.sh`) two cells: a rich photo and document A to C across the cells, the edit (keep the photo, drop the document), a forward shipped to the other cell, the other direction, a supergroup joined from the other cell (read; the download is TC-150). 3 of 3.
* `c231` (`tests/run_cells.sh`) two cells, a supergroup of cell 1 joined by a member of cell 2: the member's live (pushed) copy of a rich photo has the photo and its file (RMI-24); the reproduction of TC-150 for an ordinary photo on three devices of the member (the expects record `400 File download has failed`; the call logs show `upload.getFile` `FILE_ID_INVALID`).
* `t323` a bot copies a rich message (`copyMessage`, node `HORN_NODE_BOT_API_LISTEN=127.0.0.1:8453`): body, photo and document kept, no forward header.
* `t302` changed: the forward section expects the body (`messageRichMessage`, `forward_info`). `t303`, `t313`, `t314` unchanged, 3 of 3 with the others.

Not reached: `rich_message_posting` itself (the switch is the owner's), a rich message from HTML or Markdown (bots only), the video and audio blocks against the document attributes (RMI-23 question 3), and a copy by TDLib.

