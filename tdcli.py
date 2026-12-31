#!/usr/bin/env python3
"""tdcli: a command-line client on libtdjson, for testing a Horn dev server. Python standard library only.

  tdcli.py --dir PROFILE_DIR --phone +6511111111 [--first Ada --last Horn] [--code 12345] [--lib PATH]
           [--script FILE] [--record FILE.jsonl] [--replay FILE.jsonl] [--raw] [--timeout SECONDS] [--nowait]
           [--prompt TEXT] [--api-id N] [--api-hash HEX] [--bot-token TOKEN] [--manual] [--email ADDRESS]
  Environment: TDCLI_LIB (default for --lib), TDCLI_API_ID, TDCLI_API_HASH (defaults for --api-id and --api-hash),
  TDCLI_OPERATOR_LOG (the node's operator log, where the mailed codes are read),
  TDCLI_SECRET_CHATS=1 (TDLib parameter use_secret_chats; off by default: with it off TDLib aborts on createNewSecretChat).

Logs in automatically (code, registration, 2FA password via --password), then runs commands from --script or stdin
(at a terminal: line editing, history and tab completion). CHAT is a chat id, a +PHONE (imported as a contact first),
a user id, or @username. Replies and updates print as they arrive, in arrival order (incoming messages as `<<`,
other updates as `~ ...`). Any TDLib request works: a line starting with `{` is sent as raw JSON, or `call TYPE {"field": ...}`.

Info          me | contacts | chats [N] | history CHAT [N] | open CHAT | sessions | blocked | whois QUERY
Messages      send CHAT TEXT | reply CHAT MSGID TEXT | edit CHAT MSGID TEXT | delete CHAT MSGID [me]
              forward FROM_CHAT TO_CHAT MSGID | read CHAT [MSGID] | typing CHAT | draft CHAT [TEXT]
              react CHAT MSGID EMOJI | pin CHAT MSGID | unpin CHAT MSGID | mute CHAT [SECONDS|off]
              search CHAT QUERY | searchall QUERY
              (a send waits for the final result: `sent: message id N`; --nowait or `nowait on` prints `(pending)` at once)
Files         sendfile CHAT PATH [CAPTION] | sendphoto CHAT PATH [CAPTION] | sendvoice CHAT PATH [SECONDS]
              download FILE_ID
People        contact add +PHONE FIRST [LAST] | contact del USER_ID | block USER_ID | unblock USER_ID
Groups        group new TITLE USER_ID... | group add CHAT USER_ID | group kick CHAT USER_ID | group leave CHAT
              group rename CHAT TITLE | channel new TITLE [DESCRIPTION] | supergroup new TITLE [DESCRIPTION]
Channels      channel join|joinlink|checklink|username|photo|slow|invite|links|requests|approve|decline|ban|unban|
              promote|demote|members|log|info|hidemembers|find|delete ...   (`channel` alone lists the arguments)
              (works on channels and megagroups; CHAT can be @username)
Phase 4       info CHAT | members CHAT [FILTER] | admins CHAT | permissions CHAT [FLAG=on|off]... | describe CHAT TEXT
              delchatphoto CHAT | autodelete CHAT SECONDS|off | sendphoto|sendvideo|sendvoice|sendvideonote --ttl SECONDS|once
              opencontent CHAT MSGID | archive|unarchive|pinchat|unpinchat CHAT | markread CHAT|all
              folder new|edit|del|list|reorder | saved topics|history|pin|del | notify private|group|channel|chat|reset ...
              joinrequests CHAT [approve|decline USER|all] | ban|unban|kick CHAT USER | topic new|edit|close|reopen|del|list
              report CHAT [MSGID...] [OPTION...] | deletechat CHAT | channel restrict|promote|transfer|revoke|editlink|
              deletelink|forum ...
Raw content   sendcontent CHAT JSON | editcontent CHAT MSGID JSON   (an InputMessageContent as JSON, for example a rich message)
Rich          album CHAT PATH PATH... [--caption TEXT] | poll CHAT QUESTION OPTION... [--public] [--multi] [--quiz N]
Phase 2       see `help COMMAND` for: sendvideo sendaudio sendanimation sendvideonote sendsticker sendlocation editlive
              stoplive sendvenue sendcontact senddice vote retract stoppoll voters pollinfo editcaption editmedia
              editmarkup deletehistory clearhistory unpinall pinned markunread unreact reactions availablereactions
              defaultreaction mentions readmentions link readdate viewers views thread replies message count calendar
              preview; send/reply/edit take --md --html --silent --protect --nopreview --entity
Bots          inline BOT [CHAT] QUERY | sendinline CHAT QUERYID RESULTID | keyboard CHAT MSGID | press CHAT MSGID INDEX
              pressurl CHAT MSGID INDEX | switchinline CHAT MSGID INDEX [CHAT] | start BOT [PARAM] | commands BOT | menu BOT
              send/edit take --kb 'A=data,B=url:https://x;C=switch:query' (rows by `;`)
Bot login     --bot-token TOKEN (or `account NAME --bot-token TOKEN`); then, as the bot: setcommands | setmenu | answercb |
              answerinline | editinline; bot updates print as `~ callback-query id=..`, `~ inline-query id=..`
Account       setname FIRST [LAST] | setbio TEXT | setusername NAME | setphoto PATH | photos [USER_ID] | delphoto ID
              privacy status|photo|phone|invites|forwards|findbyphone|calls|bio|birthdate [all|contacts|nobody]
              topchats | chatphoto CHAT PATH
              password set NEW [HINT] | password change OLD NEW | password remove OLD | terminate SESSION_ID | logout
Phase 5       auth ... (login by hand: --manual or `account NAME PHONE|- --manual`; resend, e-mail, QR, recovery)
              qrconfirm LINK | mailcode ADDRESS | ttl [DAYS] | deleteaccount [--password PW] [REASON] | changephone NEWPHONE
              birthdate [DATE|-] | emojistatus [default|recent] | sessions ttl|canaccept | terminate all
              password show|email|recover|recovercheck|reset|cancelreset | privacy show, privacy SETTING BASE allow|deny ID...
              proxy list|add|remove|enable|disable | stickers [KIND] | recent [stickers|chats] | savedgifs | topchats [CATEGORY]
              (at a terminal, without --code or --password, the login asks for them; --email ADDR answers a login e-mail
              request, reading the mailed code from $TDCLI_OPERATOR_LOG)
Row 207       replied props author linkinfo bydate position positions purge sendas pollopt checklist readreactions delreactions
              reportreaction searchsent instantview searchposts chatsearch recentfound similar checkusername mypublic discussion
              inactive commongroups protect translatable chatreactions defaultttl hidebar closefriends findphone archivesettings
              lang appconfig timezones phoneinfo option registerdevice autosave autodownload usernames maintab music color fileinfo
              canceldownload deletefile storage netstats downloads uploadfile drafts botinfo botcommands botrights ownedbots
              botcanwrite; send/reply/send* take --topic ID (forum topic); typing CHAT ACTION; draft --reply --topic --md;
              download --offset --limit --async; new subcommands: topic info|history|link|pin|unpin|reorder|notify|hidegeneral|
              readmentions|readreactions|unpinall, channel sign|jointosend|joinrequest|history|antispam|gigagroup|reportspam|
              notspam|usernames|linkcounts|linkmembers|deleterevoked|newprimary|viewastopics|canowner|ownerafter, contact
              addid|note|imported|reset|link|importlink|photo|suggestbirthday|share, saved tags|taglabel|search|bydate|reorder,
              folder suggested|tags|count, notify exceptions|reactions, pinchat reorder, group upgrade, privacy readdate|newchats,
              sessions confirm, savedgifs add|rm, topchats remove (see GAPS.md; `help COMMAND`)
Row 263       block|unblock --chat CHAT (a sender chat) | channel invite CHAT --plain|--name N | linkpreview sendpaid stickerset
              animatedemoji customemoji reactionanim diceinfo topic icons | send|reply|edit|draft --previewurl URL --largepreview
              --smallpreview --previewabove | operator answerguest managedbot botverify verified ephemeral welcome shareusers sharechat preparedbutton
              send --rkb (bot side and operator grants); more `~` lines: reactions, poll answers, join requests, block lists, chat settings, guest queries
Row 263b      reply|send|send* --reply SRCCHAT:MSGID [--quote TEXT [--quotepos N]] (a reply to a message of another chat, a quoted part) |
              send* and album PATH may be an http(s) URL (the node fetches it) | setphoto|chatphoto|contact photo --animation [--frame S]
              | --sticker SETID:STICKERID | --emojisticker ID [--bg RRGGBB[,RRGGBB]] | rich CHAT BLOCK... | rich edit|draft |
              richtext CHAT MSGID | answermedia QUERYID KIND ID ARG... [+ ...] (a bot's media, location, venue and contact inline results)
Presence      online on|off   (default on while tdcli is open; TDLib refreshes it at the server-set online_update_period_ms)
Accounts      account NAME PHONE [--first F] [--last L] [--code C] [--password P] [--retries N] | accounts | as NAME COMMAND...
              (several accounts in one process, each with its own directory under DIR/account-NAME; `as B send ...`)
Scripts       set NAME VALUE | vars | capture NAME [message|chat|user|file] | COMMAND ... > NAME | flush
              wait TEXT [SECONDS] | waitfor TYPE [SECONDS] | expect [-t SECONDS] [not|re] TEXT
              $NAME and ${NAME} expand in every later line ($$ is a dollar sign); a trailing ` &` runs a command in the
              background (`press ... &`, then answer as the bot)
Testing       repeat NAME FROM TO ... endrepeat (script lines only; @NAME@, @NAME:3@, @NAME+10@) | probe [write] | mkfile PATH MB | mkrandom PATH BYTES | copyfile SRC DST | mkzero PATH BYTES [KIND] | seqcheck CHAT PREFIXES COUNT | tdlog REGEX | cmpfiles A B | barrier N COUNT | share N V | await N | calls METHOD | ctl restart|kill9 [SECONDS] [--async] | ctl wait | watch on|off | raw on|off | updates on|off|more|only TYPE... | timeout [SECONDS]
              nowait on|off | sleep SECONDS | echo TEXT | help [COMMAND|all] | quit
              (`expect` checks the last command's output of the account; a failed expect makes the exit status 1)
"""
import argparse
import ctypes
import glob
import json
import os
import queue
import re
import base64
import shlex
import struct
import sys
import threading
import time

# TDCLI_NO_DB=1 starts TDLib without its databases (no message database: TDLib then loads drafts and unread marks from the server)
NO_DB = os.environ.get("TDCLI_NO_DB") == "1"

DEFAULT_LIB = os.environ.get("TDCLI_LIB", "/Users/dparhate/horn-work/k8/td/build/libtdjson.dylib")

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True, help="profile directory (TDLib database + files + log)")
ap.add_argument("--lib", default=DEFAULT_LIB, help="libtdjson path (default: $TDCLI_LIB)")
ap.add_argument("--phone")
ap.add_argument("--bot-token", help="log in as a bot (checkAuthenticationBotToken) instead of a phone number")
ap.add_argument("--code", default="12345")
ap.add_argument("--first", default="Test")
ap.add_argument("--last", default="User")
ap.add_argument("--password", default="")
ap.add_argument("--api-id", type=int, default=int(os.environ.get("TDCLI_API_ID", "900001")),
                help="default: $TDCLI_API_ID or 900001")
ap.add_argument("--api-hash", default=os.environ.get("TDCLI_API_HASH", "0123456789abcdef0123456789abcdef"),
                help="default: $TDCLI_API_HASH")
ap.add_argument("--test-dc", action="store_true")
ap.add_argument("--verbosity", type=int, default=1)
ap.add_argument("--raw", action="store_true", help="print every update as JSON")
ap.add_argument("--offline", action="store_true", help="do not report online status (default: online while open)")
ap.add_argument("--script", help="run commands from this file instead of stdin")
ap.add_argument("--record", help="append every request and reply to this JSONL file")
ap.add_argument("--replay", help="after login re-send the requests recorded in this JSONL file (not the events)")
ap.add_argument("--timeout", type=float, default=20.0, help="request timeout in seconds (default 20)")
ap.add_argument("--nowait", action="store_true",
                help="a send prints (pending) at once instead of waiting for the delivery result")
ap.add_argument("--prompt", default="tdcli> ", help="prompt at a terminal (default 'tdcli> ')")
ap.add_argument("--manual", action="store_true",
                help="log in by hand: stop at every login step and drive it with the `auth` command")
ap.add_argument("--email", help="login e-mail address, when the server asks for one (the code is read from "
                                "$TDCLI_OPERATOR_LOG, the node's operator log, when that is set)")
args = ap.parse_args()
CODE_GIVEN = any(a == "--code" or a.startswith("--code=") for a in sys.argv[1:])
PASSWORD_GIVEN = any(a == "--password" or a.startswith("--password=") for a in sys.argv[1:])

lib = ctypes.CDLL(args.lib)
lib.td_create_client_id.restype = ctypes.c_int
lib.td_receive.restype = ctypes.c_char_p
lib.td_receive.argtypes = [ctypes.c_double]
lib.td_send.argtypes = [ctypes.c_int, ctypes.c_char_p]
lib.td_execute.restype = ctypes.c_char_p
lib.td_execute.argtypes = [ctypes.c_char_p]

os.makedirs(args.dir, exist_ok=True)
for req in ({"@type": "setLogStream", "log_stream": {"@type": "logStreamFile", "path": os.path.join(args.dir, "tdlib.log"),
                                                      "max_file_size": 20000000, "redirect_stderr": False}},
            {"@type": "setLogVerbosityLevel", "new_verbosity_level": args.verbosity}):
    lib.td_execute(json.dumps(req).encode())

print_lock = threading.Lock()
record_lock = threading.Lock()
record_fh = open(args.record, "a") if args.record else None
raw_mode = args.raw
watch_mode = False
online_on = not args.offline
REQ_TIMEOUT = [args.timeout]      # the request timeout in seconds (`timeout SECONDS`)
NOWAIT = [args.nowait]            # sends do not wait for the delivery result
UPDATES = {"mode": "on", "only": set()}   # `updates on|off|only TYPE...`
VARS = {}                         # script variables (`set`, `capture`, `> NAME`)
FAILS = {"expect": 0, "wait": 0, "error": 0}
accounts = {}                     # name -> Account
clients = {}                       # client id -> Account
printq = queue.Queue()            # (account, event) for the one printer thread
tl = threading.local()            # the account a thread acts as (`as NAME`); the main account by default
MAIN = None
interactive = False

CACHED_UPDATES = ("updateReactionNotificationSettings", "updateChatWelcomeMessages")

WATCH_TYPES = {"updateMessageContent", "updateDeleteMessages", "updateChatReadInbox", "updateChatReadOutbox",
               "updateChatAction", "updateMessageSendSucceeded", "updateMessageSendFailed",
               "updateMessageEdited", "updateMessageInteractionInfo", "updateChatLastMessage",
               "updateUserStatus", "updateChatNotificationSettings", "updateChatDraftMessage"}


def cur():
    return getattr(tl, "acct", None) or MAIN


class Account:
    """One TDLib client: its own client id, directory, login, pending requests and output log."""

    def __init__(self, name, directory, phone, first, last, password, code):
        self.name, self.dir, self.phone = name, directory, phone
        self.first, self.last, self.password, self.code = first, last, password, code
        self.cid = None
        self.bot_token = None
        self.waiters = {}           # @extra -> queue
        self.extra_n = 0
        self.state = {"auth": None, "me": None, "closed": False}
        self.names = {}             # user_id -> display name
        self.auth_ready = threading.Event()
        self.cond = threading.Condition()
        self.log = []               # (kind, text): "o" output, "w" wait/capture bookkeeping, "x" expect results
        self.cursor = 0             # `wait` scans the log from here
        self.cmd_start = 0          # index in the log where the last command's output starts (`expect` window)
        self.upd = []               # (type, one-line text) of every update, for `waitfor`
        self.ucursor = 0
        self.send_results = {}      # old message id -> updateMessageSendSucceeded / Failed
        self.seen = {}              # kind -> most recent message / chat / user / file id
        self.published = []         # (kind, value) made by the running command (for `> NAME`)
        self.folders = []           # chatFolderInfo of the last updateChatFolders
        self.saved = {}             # Saved Messages topic id -> savedMessagesTopic (updateSavedMessagesTopic)
        self.cache = {}             # update type -> the last such update, for the few settings TDLib has no `get` for
        self.manual = False         # login steps are driven by `auth` commands
        self.email = None           # login e-mail address for an automatic login
        self.prompt_ok = False      # the login asks at the terminal for what --code and --password did not give
        self.auth_n = 0             # number of authorization state updates seen
        self.auth_obj = None        # the last authorization state

    # -- output
    def out(self, line, kind="o"):
        prefix = "[%s] " % self.name if self is not MAIN and len(accounts) > 1 else ""
        with print_lock:
            print(prefix + line, flush=True)
        with self.cond:
            self.log.append((kind, line))
            self.cond.notify_all()

    # -- requests
    def start(self):
        self.cid = lib.td_create_client_id()
        clients[self.cid] = self
        self.send({"@type": "getOption", "name": "version"})

    def record(self, kind, obj):
        if record_fh:
            rec = {"t": round(time.time(), 3), "kind": kind, "obj": obj}
            if self is not MAIN:
                rec["account"] = self.name
            with record_lock:
                record_fh.write(json.dumps(rec) + "\n")
                record_fh.flush()

    def send(self, obj):
        self.record("request", obj)
        lib.td_send(self.cid, json.dumps(obj).encode())

    def request(self, obj, timeout=None):
        """Send and wait for the answer; returns the answer object (or an error object)."""
        timeout = timeout or REQ_TIMEOUT[0]
        with self.cond:
            self.extra_n += 1
            key = "r%d" % self.extra_n
        q = queue.Queue()
        self.waiters[key] = q
        self.send(dict(obj, **{"@extra": key}))
        try:
            return q.get(timeout=timeout)
        except queue.Empty:
            return {"@type": "error", "code": -1, "message": "timeout waiting for " + obj.get("@type", "?")}
        finally:
            self.waiters.pop(key, None)

    def user_name(self, uid):
        if uid not in self.names:
            u = self.request({"@type": "getUser", "user_id": uid})
            self.names[uid] = ("%s %s" % (u.get("first_name", ""), u.get("last_name", ""))).strip() or str(uid) \
                if u.get("@type") == "user" else str(uid)
        return self.names[uid]

    # -- login
    def on_auth(self, st):
        t = st["@type"]
        self.state["auth"] = t
        self.out("auth: " + t)
        with self.cond:
            self.auth_obj = st
            self.auth_n += 1
            self.cond.notify_all()
        info = auth_info(st)
        if info and (self.manual or self.prompt_ok or t == "authorizationStateWaitOtherDeviceConfirmation"):
            self.out("auth info: " + info)
        if t == "authorizationStateWaitTdlibParameters":
            self.send({"@type": "setTdlibParameters", "use_test_dc": args.test_dc,
                       "database_directory": os.path.join(self.dir, "db"),
                       "files_directory": os.path.join(self.dir, "files"),
                       "database_encryption_key": "", "use_file_database": not NO_DB, "use_chat_info_database": not NO_DB,
                       "use_message_database": not NO_DB, "use_secret_chats": os.environ.get("TDCLI_SECRET_CHATS") == "1", "api_id": args.api_id,
                       "api_hash": args.api_hash, "system_language_code": "en", "device_model": "tdcli",
                       "system_version": "", "application_version": "0.2"})
        elif t == "authorizationStateWaitPhoneNumber":
            if self.bot_token:
                self.send({"@type": "checkAuthenticationBotToken", "token": self.bot_token})
            elif self.phone and self.phone != "-":
                self.send({"@type": "setAuthenticationPhoneNumber", "phone_number": self.phone})
            elif not self.manual:
                self.out("no --phone given; use: call setAuthenticationPhoneNumber {\"phone_number\": \"+...\"}")
        elif self.manual:
            pass        # the script drives the login with `auth ...`
        elif t == "authorizationStateWaitCode":
            if self.prompt_ok and not self.code_given:
                self.prompt_thread("code")
            else:
                self.send({"@type": "checkAuthenticationCode", "code": self.code})
        elif t == "authorizationStateWaitEmailAddress":
            if self.email:
                self.send({"@type": "setAuthenticationEmailAddress", "email_address": self.email})
            elif self.prompt_ok:
                self.prompt_thread("email")
            else:
                self.out("the server asks for a login e-mail address: give --email ADDRESS")
        elif t == "authorizationStateWaitEmailCode":
            if self.email and os.environ.get("TDCLI_OPERATOR_LOG"):
                threading.Thread(target=self.mail_code_login, args=(self.email,), daemon=True).start()
            elif self.prompt_ok:
                self.prompt_thread("emailcode")
            else:
                self.out("the server mailed a code: set TDCLI_OPERATOR_LOG to the node's operator log, or log in "
                         "by hand (--manual)")
        elif t == "authorizationStateWaitRegistration":
            self.send({"@type": "registerUser", "first_name": self.first, "last_name": self.last})
        elif t == "authorizationStateWaitPassword":
            if self.prompt_ok and not self.password_given:
                self.prompt_thread("password", st)
            else:
                self.send({"@type": "checkAuthenticationPassword", "password": self.password})
        elif t == "authorizationStateReady":
            self.auth_ready.set()
        elif t == "authorizationStateClosed":
            self.state["closed"] = True

    code_given = True
    password_given = True

    def mail_code_login(self, address):
        code = operator_mail_code(address, 20)
        if code is None:
            return self.out("no mailed code for %s in %s" % (address, os.environ.get("TDCLI_OPERATOR_LOG")))
        self.send({"@type": "checkAuthenticationEmailCode", "code": {"@type": "emailAddressAuthenticationCode",
                                                                       "code": code}})

    def prompt_thread(self, kind, st=None):
        threading.Thread(target=self.prompt_login, args=(kind, st), daemon=True).start()

    def prompt_login(self, kind, st):
        """Ask at the terminal for the login code, password, e-mail address or e-mail code and send it; asks again
        after an error (a wrong code leaves the state unchanged, so no update would ask again)."""
        import getpass
        try:
            while True:
                if kind == "code":
                    s = input("Login code (r = send again): ").strip()
                    r = self.request({"@type": "resendAuthenticationCode", "reason": {
                        "@type": "resendCodeReasonUserRequest"}}) if s in ("r", "resend") else \
                        self.request({"@type": "checkAuthenticationCode", "code": s})
                elif kind == "email":
                    r = self.request({"@type": "setAuthenticationEmailAddress",
                                      "email_address": input("Login e-mail address: ").strip()})
                elif kind == "emailcode":
                    s = input("E-mail code (r = mail again): ").strip()
                    r = self.request({"@type": "resendAuthenticationCode", "reason": {
                        "@type": "resendCodeReasonUserRequest"}}) if s in ("r", "resend") else \
                        self.request({"@type": "checkAuthenticationEmailCode",
                                      "code": {"@type": "emailAddressAuthenticationCode", "code": s}})
                else:
                    hint = (st or {}).get("password_hint")
                    s = getpass.getpass("Password%s%s: " % (" (hint: %s)" % hint if hint else "",
                                                           ", !recover = e-mail recovery"
                                                           if (st or {}).get("has_recovery_email_address") else ""))
                    if s == "!recover":
                        r = self.request({"@type": "requestAuthenticationPasswordRecovery"})
                        if not is_error(r):
                            self.out("recovery code sent to %s" % (st or {}).get("recovery_email_address_pattern"))
                            r = self.request({"@type": "recoverAuthenticationPassword",
                                              "recovery_code": input("Recovery code: ").strip(),
                                              "new_password": getpass.getpass("New password (empty = none): "),
                                              "new_hint": ""})
                    else:
                        r = self.request({"@type": "checkAuthenticationPassword", "password": s})
                if is_error(r):
                    self.out("error " + err_text(r))
                    continue
                return
        except (EOFError, KeyboardInterrupt):
            self.out("login prompt closed")

    # -- events (receiver thread)
    def handle(self, ev):
        self.record("event", ev)
        key = ev.get("@extra")
        if key in self.waiters:
            self.waiters[key].put(ev)
            return
        t = ev.get("@type")
        if t == "updateAuthorizationState":
            self.on_auth(ev["authorization_state"])
            return
        with self.cond:
            if t and t.startswith("update"):
                self.upd.append((t, json.dumps({k: v for k, v in ev.items() if k != "@type"})[:200]))
            if t in ("updateMessageSendSucceeded", "updateMessageSendFailed"):
                self.send_results[ev["old_message_id"]] = ev
            elif t == "updateUser":
                u = ev["user"]
                self.names[u["id"]] = ("%s %s" % (u.get("first_name", ""), u.get("last_name", ""))).strip() or str(u["id"])
            elif t == "updateChatFolders":
                self.folders = ev.get("chat_folders", [])
            elif t == "updateSavedMessagesTopic":
                self.saved[ev["topic"]["id"]] = ev["topic"]
            elif t in CACHED_UPDATES:
                self.cache[t] = ev
            self.cond.notify_all()
        printq.put((self, ev))

    def publish(self, kind, value, primary=True):
        self.seen[kind] = value
        if primary:
            self.published.append((kind, value))


# thin module-level wrappers: commands act as the current account

def out(*a):
    cur().out(" ".join(str(x) for x in a))


def request(obj, timeout=None):
    return cur().request(obj, timeout)


def send(obj):
    cur().send(obj)


def user_name(uid):
    return cur().user_name(uid)


def publish(kind, value, primary=True):
    cur().publish(kind, value, primary)


class _State:
    def __getitem__(self, k):
        return cur().state[k]

    def __setitem__(self, k, v):
        cur().state[k] = v


state = _State()


def is_error(r):
    return r.get("@type") == "error"


def err_text(r):
    return "%s %s" % (r.get("code"), r.get("message"))


def code_type_text(t):
    if not t:
        return "none"
    n = t.get("@type", "")[len("authenticationCodeType"):]
    return n + ("(%s)" % t["length"] if t.get("length") else "")


def auth_info(st):
    """One line about the details of an authorization state, or None."""
    t = st.get("@type")
    if t == "authorizationStateWaitCode":
        ci = st.get("code_info") or {}
        return "code for %s by %s, next %s, timeout %s s" % (ci.get("phone_number"), code_type_text(ci.get("type")),
                                                            code_type_text(ci.get("next_type")), ci.get("timeout"))
    if t == "authorizationStateWaitEmailCode":
        ci = st.get("code_info") or {}
        rs = st.get("email_address_reset_state") or {}
        return "e-mail code to %s, length %s, reset state %s" % (
            ci.get("email_address_pattern"), ci.get("length"), (rs.get("@type") or "none")[len("emailAddressResetState"):])
    if t == "authorizationStateWaitPassword":
        return "password hint %r, recovery e-mail %s" % (st.get("password_hint"), st.get("recovery_email_address_pattern")
                                                          if st.get("has_recovery_email_address") else "none")
    if t == "authorizationStateWaitOtherDeviceConfirmation":
        return "qr link: " + st.get("link", "")
    return None


def operator_mail_code(address, wait=10.0):
    """The newest code the node's stub e-mail channel wrote for `address` in the operator log ($TDCLI_OPERATOR_LOG)."""
    path = os.environ.get("TDCLI_OPERATOR_LOG", "")
    end = time.time() + wait
    while True:
        try:
            lines = open(path, errors="replace").read().splitlines() if path else []
        except OSError:
            lines = []
        for line in reversed(lines):
            if ("email to %s:" % address) in line:
                m = re.search(r"code (\d{5,7})", line)
                if m:
                    return m.group(1)
        if time.time() >= end:
            return None
        time.sleep(0.25)


def ftext(s):
    return {"@type": "formattedText", "text": s}


def find_file(content):
    """The id of the main file of a message content (the largest size of a photo), or None."""
    t = content.get("@type")
    try:
        if t == "messagePhoto":
            return content["photo"]["sizes"][-1]["photo"]["id"]
        key = {"messageDocument": ("document", "document"), "messageVideo": ("video", "video"),
               "messageAudio": ("audio", "audio"), "messageVoiceNote": ("voice_note", "voice"),
               "messageAnimation": ("animation", "animation"), "messageVideoNote": ("video_note", "video"),
               "messageSticker": ("sticker", "sticker")}.get(t)
        if key:
            return content[key[0]][key[1]]["id"]
    except (KeyError, IndexError, TypeError):
        pass
    return None


def _names(ids):
    return ", ".join(user_name(i) for i in ids)


def text_of(content):
    t = content.get("@type")
    cap = (content.get("caption") or {}).get("text", "") if isinstance(content.get("caption"), dict) else ""
    capx = (" " + cap) if cap else ""
    if t == "messageText":
        return content["text"]["text"]
    if t == "messagePoll":
        return "<poll> %s" % content["poll"]["question"]["text"] if isinstance(content["poll"]["question"], dict) \
            else "<poll> %s" % content["poll"]["question"]
    if t in ("messagePhoto", "messageVideo", "messageVideoNote") and content.get("is_secret"):
        return "<%s> (view-once or timed)%s" % (t[7:], capx)
    if t in ("messageDocument", "messagePhoto", "messageVoiceNote"):
        return "<%s>%s" % (t[7:], capx)
    if t == "messageVideo":
        return "<Video> %ss%s" % (content["video"].get("duration"), capx)
    if t == "messageAudio":
        a = content["audio"]
        return "<Audio> %s%s" % ((a.get("performer") + " - " if a.get("performer") else "") + (a.get("title") or
                                                                                              a.get("file_name") or ""), capx)
    if t == "messageAnimation":
        return "<Animation>%s" % capx
    if t == "messageVideoNote":
        return "<VideoNote> %ss" % content["video_note"].get("duration")
    if t == "messageSticker":
        return "<Sticker> %s" % content["sticker"].get("emoji", "")
    if t == "messageLocation":
        loc = content["location"]
        return "<Location> %s,%s" % (loc.get("latitude"), loc.get("longitude")) + \
            (" live %ss" % content["live_period"] if content.get("live_period") else "")
    if t == "messageLiveLocation":
        loc = content["location"]
        return "<Location> %s,%s live %ss" % (loc["location"].get("latitude"), loc["location"].get("longitude"),
                                              loc.get("live_period"))
    if t == "messageVenue":
        v = content["venue"]
        return "<Venue> %s, %s" % (v.get("title"), v.get("address"))
    if t == "messageContact":
        c = content["contact"]
        return "<Contact> %s %s %s" % (c.get("first_name"), c.get("last_name"), c.get("phone_number"))
    if t == "messageDice":
        return "<Dice> %s %s" % (content.get("emoji"), content.get("value"))
    if t == "messageChecklist":
        return "<Checklist> %s (%d task(s))" % (fmt_ft(content["list"]["title"]), len(content["list"].get("tasks", [])))
    if t == "messageChecklistTasksDone":
        return "* checklist tasks done: %s, not done: %s" % (content.get("marked_as_done_task_ids"),
                                                            content.get("marked_as_not_done_task_ids"))
    if t == "messageChecklistTasksAdded":
        return "* checklist tasks added: %d" % len(content.get("tasks", []))
    if t == "messagePollOptionAdded":
        return "* poll option added: %s" % fmt_ft(content.get("text"))
    if t == "messagePollOptionDeleted":
        return "* poll option deleted: %s" % fmt_ft(content.get("text"))
    # service messages
    if t == "messageChatAddMembers":
        return "* added: %s" % _names(content.get("member_user_ids", []))
    if t == "messageChatDeleteMember":
        return "* removed: %s" % user_name(content["user_id"])
    if t == "messageChatJoinByLink":
        return "* joined by invite link"
    if t == "messageChatJoinByRequest":
        return "* joined by request"
    if t == "messageChatChangeTitle":
        return "* title changed to %r" % content.get("title")
    if t == "messageChatChangePhoto":
        return "* photo changed"
    if t == "messageChatDeletePhoto":
        return "* photo deleted"
    if t == "messagePinMessage":
        return "* pinned message %s" % content.get("message_id")
    if t == "messageBasicGroupChatCreate":
        return "* group created: %r with %s" % (content.get("title"), _names(content.get("member_user_ids", [])))
    if t == "messageSupergroupChatCreate":
        return "* supergroup created: %r" % content.get("title")
    if t == "messageChatUpgradeTo":
        return "* upgraded to supergroup %s" % content.get("supergroup_id")
    if t == "messageChatUpgradeFrom":
        return "* upgraded from group %s (%r)" % (content.get("basic_group_id"), content.get("title"))
    if t == "messageChatSetMessageAutoDeleteTime":
        return "* auto-delete set to %s s" % content.get("message_auto_delete_time")
    if t == "messageChatSetTheme":
        return "* theme set to %r" % (content.get("theme_name") or content.get("theme"))
    if t == "messageProximityAlertTriggered":
        return "* proximity alert: distance %s m" % content.get("distance")
    if t == "messageChatOwnerChanged":
        return "* owner changed to %s" % user_name(content.get("new_owner_user_id"))
    if t == "messageChatOwnerLeft":
        return "* owner left"
    if t == "messageChatHasProtectedContentToggled":
        return "* protected content %s" % ("on" if content.get("new_has_protected_content") else "off")
    if t == "messageAnimatedEmoji":
        return "<AnimatedEmoji> %s" % content.get("emoji")
    if t == "messageExpiredVideoNote":
        return "* expired video note"
    if t == "messageExpiredVoiceNote":
        return "* expired voice note"
    if t == "messageExpiredPhoto":
        return "* expired photo"
    if t == "messageExpiredVideo":
        return "* expired video"
    if t == "messageContactRegistered":
        return "* contact registered"
    if t == "messageScreenshotTaken":
        return "* screenshot taken"
    if t == "messageCustomServiceAction":
        return "* %s" % content.get("text")
    if t == "messageForumTopicCreated":
        return "* topic created: %r" % content.get("name")
    if t == "messageForumTopicEdited":
        return "* topic edited: %r" % content.get("name")
    if t == "messageSuggestBirthdate":
        b = content.get("birthdate") or {}
        return "* birthdate suggested: %s%02d-%02d" % ("%04d-" % b["year"] if b.get("year") else "", b.get("month", 0),
                                                       b.get("day", 0))
    if t == "messageForumTopicIsHiddenToggled":
        return "* general topic %s" % ("hidden" if content.get("is_hidden") else "shown")
    if t == "messageForumTopicIsClosedToggled":
        return "* topic %s" % ("closed" if content.get("is_closed") else "reopened")
    if t == "messagePaidMedia":
        return paid_text(content)
    if t == "messageUsersShared":
        return "* users shared: %s (button %s)" % (",".join(str(u.get("user_id")) for u in content.get("users", [])),
                                                   content.get("button_id"))
    if t == "messageChatShared":
        return "* chat shared: %s (button %s)" % ((content.get("chat") or {}).get("chat_id"), content.get("button_id"))
    return "<%s>" % t


def user_status_text(st):
    t = st.get("@type", "")[len("userStatus"):]
    if t == "Online":
        return "online"
    if t == "Offline":
        return "offline (was online %s)" % time.strftime("%H:%M:%S", time.localtime(st.get("was_online", 0)))
    return t.lower() or "unknown"


def reactions_text(info):
    r = (info or {}).get("reactions")
    if isinstance(r, dict):
        r = r.get("reactions")
    return ",".join("%sx%s" % ((x.get("type") or {}).get("emoji", (x.get("type") or {}).get("@type", "?")),
                              x.get("total_count")) for x in r or [])


def draft_line(d):
    """The text of a draft: TDLib 1.8.68 keeps it in `content` (draftMessageContentText), older builds in `input_message_text`."""
    c = d.get("content") or d.get("input_message_text") or {}
    if c.get("@type") in ("draftMessageContentText", "inputMessageText"):
        return text_of({"@type": "messageText", "text": c["text"]})
    return "<%s>" % (c.get("@type") or "none")


def _mid(ev):
    return "chat=%s id=%s" % (ev.get("chat_id"), ev.get("message_id"))


def _fmt_action(ev):
    s = ev.get("sender_id", {})
    who = user_name(s["user_id"]) if s.get("@type") == "messageSenderUser" else "chat %s" % s.get("chat_id")
    a = ev["action"]["@type"][len("chatAction"):]
    return "typing chat=%s %s: %s" % (ev.get("chat_id"), who, a.lower() if a != "Cancel" else "stopped")


UPDATE_FORMATS = {
    "updateMessageEdited": lambda ev: "edited %s date=%s" % (_mid(ev), ev.get("edit_date")),
    "updateMessageContent": lambda ev: "content %s: %s" % (_mid(ev), text_of(ev["new_content"])),
    "updateDeleteMessages": lambda ev: "deleted chat=%s ids=%s" % (ev["chat_id"], ev["message_ids"])
    if ev.get("is_permanent") and not ev.get("from_cache") else None,
    "updateMessageInteractionInfo": lambda ev: "interaction %s views=%s forwards=%s replies=%s reactions=%s" % (
        _mid(ev), (ev.get("interaction_info") or {}).get("view_count"),
        (ev.get("interaction_info") or {}).get("forward_count"),
        ((ev.get("interaction_info") or {}).get("reply_info") or {}).get("reply_count"),
        reactions_text(ev.get("interaction_info")) or "-"),
    "updateChatReadInbox": lambda ev: "read-inbox chat=%s last_read=%s unread=%s" % (
        ev["chat_id"], ev.get("last_read_inbox_message_id"), ev.get("unread_count")),
    "updateChatReadOutbox": lambda ev: "read-outbox chat=%s last_read=%s" % (
        ev["chat_id"], ev.get("last_read_outbox_message_id")),
    "updateChatAction": _fmt_action,
    "updateUserStatus": lambda ev: "status user=%s %s" % (user_name(ev["user_id"]), user_status_text(ev["status"])),
    "updateChatTitle": lambda ev: "chat-title chat=%s %r" % (ev["chat_id"], ev.get("title")),
    "updateChatPhoto": lambda ev: "chat-photo chat=%s %s" % (ev["chat_id"], "set" if ev.get("photo") else "removed"),
    "updateMessageIsPinned": lambda ev: "pinned %s is_pinned=%s" % (_mid(ev), ev.get("is_pinned")),
    "updateChatDraftMessage": lambda ev: "draft chat=%s %s" % (
        ev["chat_id"], draft_line(ev["draft_message"]) if ev.get("draft_message") else "cleared"),
    "updateChatNotificationSettings": lambda ev: "notify chat=%s mute_for=%s" % (
        ev["chat_id"], ev["notification_settings"].get("mute_for")),
    "updateChatIsMarkedAsUnread": lambda ev: "marked-unread chat=%s %s" % (ev["chat_id"], ev.get("is_marked_as_unread")),
    "updateMessageSendSucceeded": lambda ev: "send-ok chat=%s %s -> %s" % (
        ev["message"]["chat_id"], ev.get("old_message_id"), ev["message"]["id"]),
    "updateMessageSendFailed": lambda ev: "send-failed chat=%s %s: %s %s" % (
        ev["message"]["chat_id"], ev.get("old_message_id"), (ev.get("error") or {}).get("code"),
        (ev.get("error") or {}).get("message")),
    "updateUser": lambda ev: "user %s %s%s" % (ev["user"]["id"], ("%s %s" % (ev["user"].get("first_name", ""),
                                                                              ev["user"].get("last_name", ""))).strip(),
                                               (" @" + ev["user"]["usernames"]["editable_username"])
                                               if (ev["user"].get("usernames") or {}).get("editable_username") else ""),
    "updateChatMember": lambda ev: "member chat=%s user=%s -> %s" % (
        ev["chat_id"], (ev.get("new_chat_member", {}).get("member_id") or {}).get("user_id"),
        ev.get("new_chat_member", {}).get("status", {}).get("@type", "")[len("chatMemberStatus"):]),
}


def norm_type(name):
    """`updateMessageEdited`, `MessageEdited` and `messageedited` are the same update type."""
    low = name.lower()
    return low[len("update"):] if low.startswith("update") else low


# updates that arrive with every chat that loads: printed with `updates more` or `updates only TYPE`, not by default
QUIET_UPDATES = {"updateChatAvailableReactions", "updateChatPermissions", "updateChatMessageAutoDeleteTime",
                 "updateChatHasProtectedContent", "updateChatIsTranslatable", "updateChatViewAsTopics",
                 "updateChatPendingJoinRequests", "updateChatMessageSender", "updateChatUnreadReactionCount",
                 "updateChatUnreadPollVoteCount", "updateMessageUnreadReactions", "updateMessageContainsUnreadPollVotes",
                 "updateSavedMessagesTags", "updateChatHasWelcomeMessages"}


def update_enabled(t):
    if UPDATES["mode"] == "off":
        return False
    if UPDATES["mode"] == "only":
        return norm_type(t) in UPDATES["only"]
    if t in QUIET_UPDATES and not UPDATES.get("more"):
        return False
    return True


def show_message(m, prefix="", track=False):
    a = cur()
    sender = m.get("sender_id", {})
    who = user_name(sender["user_id"]) if sender.get("@type") == "messageSenderUser" else "chat"
    stamp = time.strftime("%H:%M:%S", time.localtime(m.get("date", 0)))
    lines = ["%s[%s] chat=%s id=%s %s: %s%s" % (prefix, stamp, m["chat_id"], m["id"], who, text_of(m["content"]),
                                                "  (outgoing)" if m.get("is_outgoing") else "")]
    if m.get("via_bot_user_id"):
        lines.append("  via bot %s" % user_name(m["via_bot_user_id"]))
    if m.get("guest_bot_caller_id"):
        lines.append("  guest bot caller %s" % sender_text(m["guest_bot_caller_id"]))
    lines += markup_lines(m.get("reply_markup"))
    if not (track and m.get("is_outgoing")):   # published before the lines appear, so a `wait` then `capture` sees them
        a.publish("message", m["id"], False)
        a.publish("chat", m["chat_id"], False)
        if sender.get("@type") == "messageSenderUser":
            a.publish("user", sender["user_id"], False)
        fid = find_file(m["content"])
        if fid:
            a.publish("file", fid, False)
    for line in lines:
        a.out(line)


def print_event(acct, ev):
    """Print one update (printer thread, in arrival order)."""
    t = ev.get("@type")
    if t == "updateNewMessage":
        show_message(ev["message"], "<< ", track=True)
    elif t == "error":
        out("error %s: %s" % (ev.get("code"), ev.get("message")))
    elif t == "updateConnectionState":
        out("connection: " + ev["state"]["@type"])
    elif raw_mode:
        out("update " + json.dumps(ev))
    elif watch_mode and t in WATCH_TYPES:
        out("watch " + t + " " + json.dumps({k: v for k, v in ev.items() if k != "@type"})[:300])
    elif t in UPDATE_FORMATS and update_enabled(t):
        line = UPDATE_FORMATS[t](ev)
        if line:
            out("~ " + line)


def printer():
    while True:
        acct, ev = printq.get()
        tl.acct = acct
        try:
            print_event(acct, ev)
        except Exception as e:   # a bad update must not stop the printer
            acct.out("error printing %s: %s: %s" % (ev.get("@type"), type(e).__name__, e))


def receiver():
    while True:
        raw = lib.td_receive(1.0)
        if not raw:
            continue
        ev = json.loads(raw)
        acct = clients.get(ev.get("@client_id"))
        if acct is not None:
            acct.handle(ev)


def go_online(on):
    """Report online (or offline). While online, TDLib itself re-sends account.updateStatus every
    `online_update_period_ms`; that option is read-only and comes from the server's help.getConfig."""
    return request({"@type": "setOption", "name": "online", "value": {"@type": "optionValueBoolean", "value": on}})


def pretty(obj):
    out(json.dumps(obj, indent=1, ensure_ascii=False))


def check(r, ok_msg=None):
    """Print the error or `ok_msg`; returns True on success."""
    if is_error(r):
        out("error " + err_text(r))
        return False
    if ok_msg:
        out(ok_msg)
    return True


def resolve_chat(ref):
    """Chat id, +PHONE (imported as a contact), user id, or @username; returns a chat id or None."""
    chat = _resolve_chat(ref)
    if chat is not None:
        publish("chat", chat, False)
    return chat


def _resolve_chat(ref):
    if ref.startswith("@"):
        c = request({"@type": "searchPublicChat", "username": ref[1:]})
        if is_error(c):
            out("error " + err_text(c))
            return None
        return c["id"]
    if ref.startswith("+"):
        r = request({"@type": "importContacts", "contacts": [{"@type": "contact", "phone_number": ref,
                                                              "first_name": ref, "last_name": "", "vcard": "",
                                                              "user_id": 0}]})
        ids = r.get("user_ids", [])
        if r.get("@type") != "importedContacts" or not ids or ids[0] == 0:
            out("no registered user for " + ref + ("" if r.get("@type") == "importedContacts" else ": " + err_text(r)))
            return None
        ref = str(ids[0])
    try:
        n = int(ref)
    except ValueError:
        out("bad chat reference: " + ref)
        return None
    if n > 0:  # a user id: make sure the private chat exists
        c = request({"@type": "createPrivateChat", "user_id": n, "force": False})
        if c.get("@type") != "chat":
            out("createPrivateChat failed: " + err_text(c))
            return None
        return c["id"]
    return n


def reply_to(msg_id, quote=None, pos=0):
    """The reply target: MSGID of this chat, or SRCCHAT:MSGID of another chat (inputMessageReplyToExternalMessage, row 236);
    `quote` is a text of the target (inputTextQuote at position `pos`)."""
    spec = str(msg_id)
    q = {"@type": "inputTextQuote", "text": ftext(quote), "position": int(pos or 0)} if quote else None
    if ":" in spec:
        src, _, mid = spec.rpartition(":")
        chat = resolve_chat(src)
        if chat is None:
            raise ValueError("bad reply chat: " + src)
        r = {"@type": "inputMessageReplyToExternalMessage", "chat_id": chat, "message_id": int(mid)}
    else:
        r = {"@type": "inputMessageReplyToMessage", "message_id": int(spec)}
    if q:
        r["quote"] = q
    return r


def wait_sent(ids, timeout=None):
    """Wait for updateMessageSendSucceeded / Failed of each pending message id; returns the events (None on timeout)."""
    a = cur()
    deadline = time.time() + (timeout or REQ_TIMEOUT[0])
    with a.cond:
        while any(i not in a.send_results for i in ids):
            rem = deadline - time.time()
            if rem <= 0:
                break
            a.cond.wait(rem)
        return [a.send_results.pop(i, None) for i in ids]


def report_sent(label, pending):
    """Print the result of a send whose pending message is `pending`; returns the final message id or None."""
    mid = pending["id"]
    publish("chat", pending["chat_id"], False)
    fid = find_file(pending.get("content", {}))
    if fid:
        publish("file", fid, False)
    if NOWAIT[0]:
        out("%s: message id %s (pending)" % (label, mid))
        publish("message", mid)
        return mid
    ev = wait_sent([mid])[0]
    if ev is None:
        out("%s: message id %s (pending: no result within %s s)" % (label, mid, REQ_TIMEOUT[0]))
        publish("message", mid)
        return mid
    if ev["@type"] == "updateMessageSendFailed":
        e = ev.get("error") or {}
        out("FAILED %s: message id %s: %s %s" % (label, mid, e.get("code"), e.get("message")))
        publish("message", mid)
        return None
    final = ev["message"]["id"]
    out("%s: message id %s" % (label, final))
    publish("message", final)
    return final


def sender_of(uid):
    return {"@type": "messageSenderUser", "user_id": int(uid)}


# --- commands ---------------------------------------------------------------------------------------------------

# --- commands ---------------------------------------------------------------------------------------------------

def cmd_me(rest):
    r = request({"@type": "getMe"})
    pretty(r)
    if r.get("id"):
        publish("user", r["id"])


def cmd_contacts(rest):
    r = request({"@type": "getContacts"})
    for uid in r.get("user_ids", []):
        out("%s  %s" % (uid, user_name(uid)))
        publish("user", uid, uid == r["user_ids"][0])
    out("%d contact(s)" % len(r.get("user_ids", [])))


def cmd_contact(rest):
    p = shlex.split(rest)
    if len(p) >= 3 and p[0] == "add":
        pretty(request({"@type": "importContacts", "contacts": [{"@type": "contact", "phone_number": p[1],
                                                                 "first_name": p[2], "last_name": " ".join(p[3:]),
                                                                 "vcard": "", "user_id": 0}]}))
    elif len(p) == 2 and p[0] == "del":
        check(request({"@type": "removeContacts", "user_ids": [int(p[1])]}), "removed")
    else:
        out("usage: contact add +PHONE FIRST [LAST] | contact del USER_ID")


def cmd_chats(rest):
    request({"@type": "loadChats", "chat_list": {"@type": "chatListMain"}, "limit": 100})
    r = request({"@type": "getChats", "chat_list": {"@type": "chatListMain"}, "limit": int(rest or 20)})
    for c in r.get("chat_ids", []):
        ch = request({"@type": "getChat", "chat_id": c})
        lm = ch.get("last_message")
        out("%s  %-24s unread=%s  last: %s" % (c, ch.get("title", "?"), ch.get("unread_count"),
                                              text_of(lm["content"]) if lm else "-"))
    out("%d chat(s)" % len(r.get("chat_ids", [])))


def cmd_open(rest):
    chat = resolve_chat(rest.strip())
    if chat is not None:
        out("chat " + str(chat))
        publish("chat", chat)


def cmd_whois(rest):
    r = request({"@type": "searchContacts", "query": rest, "limit": 10})
    if check(r):
        for uid in r.get("user_ids", []):
            out("%s  %s" % (uid, user_name(uid)))
            publish("user", uid, uid == r["user_ids"][0])
        out("%d match(es)" % len(r.get("user_ids", [])))


def cmd_read(rest):
    p = rest.split()
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return
    source = {"@type": "messageSourceChatHistory"}
    if len(p) > 1:
        ids = [int(p[1])]
        m = request({"@type": "getMessage", "chat_id": chat, "message_id": ids[0]})
        # sweep 7: a message of a forum topic is read through the topic (messages.readDiscussion), not through the history of the whole chat
        # (channels.readHistory, which reads every topic up to that id)
        if m.get("@type") == "message" and (m.get("topic_id") or {}).get("@type") == "messageTopicForum":
            source = {"@type": "messageSourceForumTopicHistory"}
    else:  # every unread incoming message in the last page
        h = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": 0, "offset": 0, "limit": 50,
                     "only_local": False})
        ids = [m["id"] for m in h.get("messages") or [] if not m.get("is_outgoing")]
    if ids:
        check(request({"@type": "viewMessages", "chat_id": chat, "message_ids": ids, "force_read": True,
                       "source": source}), "read %d message(s)%s" % (len(ids), " in the topic" if source["@type"] != "messageSourceChatHistory" else ""))
    else:
        out("nothing to read")


def cmd_typing(rest):
    chat = resolve_chat(rest.strip())
    if chat is not None:
        check(request({"@type": "sendChatAction", "chat_id": chat, "action": {"@type": "chatActionTyping"}}),
              "typing sent")


def cmd_draft(rest):
    ref, _, text = rest.partition(" ")
    chat = resolve_chat(ref) if ref else None
    if chat is None:
        return
    req = {"@type": "setChatDraftMessage", "chat_id": chat}
    if text.strip():
        req["draft_message"] = {"@type": "draftMessage", "date": int(time.time()), "content": {
            "@type": "draftMessageContentText", "text": ftext(text)}}
    check(request(req), "draft set" if text.strip() else "draft cleared")


def cmd_react(rest):
    p = rest.split()
    if len(p) < 3:
        return out("usage: react CHAT MSGID EMOJI")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "addMessageReaction", "chat_id": chat, "message_id": int(p[1]),
                       "reaction_type": {"@type": "reactionTypeEmoji", "emoji": p[2]}, "is_big": False,
                       "update_recent_reactions": True}), "reacted")


def cmd_pin(rest, pin=True):
    p = rest.split()
    if len(p) < 2:
        return out("usage: %s CHAT MSGID" % ("pin" if pin else "unpin"))
    chat = resolve_chat(p[0])
    if chat is not None:
        req = {"@type": "pinChatMessage" if pin else "unpinChatMessage", "chat_id": chat, "message_id": int(p[1])}
        if pin:
            req.update({"disable_notification": True, "only_for_self": False})
        check(request(req), "pinned" if pin else "unpinned")


def cmd_mute(rest):
    p = rest.split()
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return
    secs = 0 if len(p) > 1 and p[1] == "off" else int(p[1]) if len(p) > 1 else 86400
    secs = min(secs, 2147483647)   # mute_for is an int32 (TDLib's JSON parser refuses more; TDLib treats a year or more as for ever)
    ns = {"@type": "chatNotificationSettings", "use_default_mute_for": False, "mute_for": secs,
          "use_default_sound": True, "use_default_show_preview": True, "use_default_mute_stories": True,
          "use_default_story_sound": True, "use_default_show_story_poster": True,
          "use_default_disable_pinned_message_notifications": True,
          "use_default_disable_mention_notifications": True}
    check(request({"@type": "setChatNotificationSettings", "chat_id": chat, "notification_settings": ns}),
          "muted for %d s" % secs if secs else "unmuted")


def is_url(path):
    return bool(re.match(r"https?://", str(path), re.I))


def file_input(path):
    if is_url(path):     # a media by URL (row 239): inputFileRemote, the server fetches it when the node allows it
        return {"@type": "inputFileRemote", "id": path}
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        out("no such file: " + path)
        return None
    return {"@type": "inputFileLocal", "path": path}


def cmd_download(rest):
    r = request({"@type": "downloadFile", "file_id": int(rest), "priority": 1, "offset": 0, "limit": 0,
                 "synchronous": True}, timeout=max(60, REQ_TIMEOUT[0]))
    if check(r):
        out("downloaded: %s (%s bytes)" % (r.get("local", {}).get("path"), r.get("local", {}).get("downloaded_size")))


def cmd_block(rest, block=True):
    r = request({"@type": "setMessageSenderBlockList", "sender_id": sender_of(rest),
                 "block_list": {"@type": "blockListMain"} if block else None})
    check(r, "blocked" if block else "unblocked")


def cmd_blocked(rest):
    r = request({"@type": "getBlockedMessageSenders", "block_list": {"@type": "blockListMain"}, "offset": 0,
                 "limit": 50})
    if check(r):
        for s in r.get("senders", []):
            out("%s %s" % (s.get("@type"), s.get("user_id", s.get("chat_id"))))
        out("%d blocked" % len(r.get("senders", [])))


def cmd_group(rest):
    p = shlex.split(rest)
    if not p:
        return out("usage: group new|add|kick|leave|rename ...")
    sub = p[0]
    if sub == "new" and len(p) >= 3:
        r = request({"@type": "createNewBasicGroupChat", "title": p[1], "user_ids": [int(x) for x in p[2:]]})
        if check(r):
            out("group chat %s" % r.get("chat_id", r.get("chat", {}).get("id")))
            fl = r.get("failed_to_add_members")   # sweep 7: members the server did not add (failedToAddMembers)
            fl = fl.get("failed_to_add_members") if isinstance(fl, dict) else fl
            if fl:
                out("failed to add: %s" % ", ".join(str(f.get("user_id")) for f in fl if isinstance(f, dict)))
            publish("chat", r.get("chat_id", r.get("chat", {}).get("id")))
    elif sub in ("add", "kick") and len(p) == 3:
        chat = resolve_chat(p[1])
        if chat is None:
            return
        if sub == "add":
            r = request({"@type": "addChatMember", "chat_id": chat, "user_id": int(p[2]), "forward_limit": 0})
            check(r, "added")
        else:
            r = request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[2]),
                         "status": {"@type": "chatMemberStatusLeft"}})
            check(r, "removed")
    elif sub == "leave" and len(p) == 2:
        chat = resolve_chat(p[1])
        if chat is not None:
            me = state["me"]["id"]
            check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(me),
                           "status": {"@type": "chatMemberStatusLeft"}}), "left")
    elif sub == "rename" and len(p) >= 3:
        chat = resolve_chat(p[1])
        if chat is not None:
            check(request({"@type": "setChatTitle", "chat_id": chat, "title": " ".join(p[2:])}), "renamed")
    else:
        out("usage: group new TITLE USER_ID... | add CHAT USER | kick CHAT USER | leave CHAT | rename CHAT TITLE")


def cmd_channel(rest):
    p = shlex.split(rest)
    if len(p) >= 2 and p[0] == "new":
        r = request({"@type": "createNewSupergroupChat", "title": p[1], "is_channel": True,
                     "description": " ".join(p[2:]), "is_forum": False})
        if check(r):
            out("channel chat %s" % r.get("id"))
            publish("chat", r.get("id"))
    else:
        cmd_chan(rest)


# --- channels, supergroups, albums, privacy, polls ------------------------------------------------------------------

ADMIN_RIGHTS = ("can_manage_chat", "can_change_info", "can_post_messages", "can_edit_messages", "can_delete_messages",
                "can_invite_users", "can_restrict_members", "can_pin_messages", "can_manage_topics",
                "can_promote_members", "can_manage_video_chats", "can_post_stories", "can_edit_stories",
                "can_delete_stories", "can_manage_direct_messages")


def supergroup_id(chat):
    c = request({"@type": "getChat", "chat_id": chat})
    t = c.get("type", {})
    if t.get("@type") != "chatTypeSupergroup":
        out("not a channel or supergroup")
        return None
    return t["supergroup_id"]


PHOTO_SPEC = {"--animation": 0, "--frame": 1, "--sticker": 1, "--emojisticker": 1, "--bg": 1}
PHOTO_OPTS = "[--animation [--frame SECONDS] | --sticker SETID:STICKERID | --emojisticker CUSTOM_EMOJI_ID] [--bg RRGGBB[,RRGGBB]]"


def fill_color(h):
    return int(h.lstrip("#"), 16)


def chat_photo_input(path, o):
    """The InputChatPhoto of `path` and the options of PHOTO_SPEC: a static photo (default), an animation (an MP4,
    `--animation`, the poster frame at `--frame` seconds; row 242), or a sticker or custom emoji on a background (`--bg`)."""
    if o.get("--sticker") or o.get("--emojisticker"):
        if o.get("--sticker"):
            sid, _, stid = o["--sticker"].partition(":")
            typ = {"@type": "chatPhotoStickerTypeRegularOrMask", "sticker_set_id": int(sid), "sticker_id": int(stid)}
        else:
            typ = {"@type": "chatPhotoStickerTypeCustomEmoji", "custom_emoji_id": int(o["--emojisticker"])}
        cols = [fill_color(c) for c in o.get("--bg", "FFCC00").split(",")]
        fill = {"@type": "backgroundFillSolid", "color": cols[0]} if len(cols) == 1 else \
            {"@type": "backgroundFillGradient", "top_color": cols[0], "bottom_color": cols[1], "rotation_angle": 0}
        return {"@type": "inputChatPhotoSticker", "sticker": {"@type": "chatPhotoSticker", "type": typ,
                                                              "background_fill": fill}}
    f = file_input(path) if path else None
    if f is None:
        return None
    if o.get("--animation"):
        return {"@type": "inputChatPhotoAnimation", "animation": f, "main_frame_timestamp": float(o.get("--frame", 0))}
    return {"@type": "inputChatPhotoStatic", "photo": f}


def photo_args(arg):
    """(path, options) of the words of a photo command; without an option the whole text is the path (as before)."""
    words = shlex.split(arg) if arg.strip() else []
    if not any(w in PHOTO_SPEC for w in words):
        return arg.strip(), {}
    p, o = split_opts(words, PHOTO_SPEC)
    return " ".join(p), o


def chat_args(rest, n, usage):
    """Split REST into shell words, resolve the first as a chat; returns (chat, words) or (None, None)."""
    p = shlex.split(rest)
    if len(p) < n:
        out("usage: " + usage)
        return None, None
    chat = resolve_chat(p[0])
    return (chat, p) if chat is not None else (None, None)


def cmd_supergroup(rest):
    p = shlex.split(rest)
    if len(p) >= 2 and p[0] == "new":
        r = request({"@type": "createNewSupergroupChat", "title": p[1], "is_channel": False,
                     "description": " ".join(p[2:]), "is_forum": False})
        if check(r):
            out("supergroup chat %s" % r.get("id"))
            publish("chat", r.get("id"))
    else:
        out("usage: supergroup new TITLE [DESCRIPTION]")


def cmd_chan(rest):
    """channel subcommands beyond `new` (see cmd_channel)."""
    sub = rest.split(None, 1)[0] if rest.strip() else ""
    arg = rest.strip()[len(sub):].strip()
    if sub in CHAN_EXTRA:
        return CHAN_EXTRA[sub](arg)
    if sub == "join":
        chat, p = chat_args(arg, 1, "channel join CHAT | channel join LINK")
        if chat is not None:
            check(request({"@type": "joinChat", "chat_id": chat}), "joined")
    elif sub == "joinlink" and arg:
        check(request({"@type": "joinChatByInviteLink", "invite_link": arg}), "joined (or request sent)")
    elif sub == "checklink" and arg:
        pretty(request({"@type": "checkChatInviteLink", "invite_link": arg}))
    elif sub == "username":
        chat, p = chat_args(arg, 2, "channel username CHAT NAME|-")
        sg = supergroup_id(chat) if chat else None
        if sg:
            check(request({"@type": "setSupergroupUsername", "supergroup_id": sg,
                           "username": "" if p[1] == "-" else p[1]}), "username set")
    elif sub == "photo":
        p, po = split_opts(shlex.split(arg), PHOTO_SPEC)
        if len(p) < (1 if (po.get("--sticker") or po.get("--emojisticker")) else 2):
            return out("usage: channel photo CHAT PATH " + PHOTO_OPTS)
        chat = resolve_chat(p[0])
        ph = chat_photo_input(p[1] if len(p) > 1 else None, po) if chat is not None else None
        if ph:
            check(request({"@type": "setChatPhoto", "chat_id": chat, "photo": ph}), "chat photo set")
    elif sub == "slow":
        chat, p = chat_args(arg, 2, "channel slow CHAT SECONDS")
        if chat:
            check(request({"@type": "setChatSlowModeDelay", "chat_id": chat, "slow_mode_delay": int(p[1])}),
                  "slow mode %s s" % p[1])
    elif sub == "invite":
        chat, p = chat_args(arg, 1, "channel invite CHAT [approval] [LIMIT]")
        if chat:
            name = "tdcli"
            if "--plain" in p:      # no name, limit or expiry: Horn makes a new link (row 251), not the primary one
                name, p = "", [x for x in p if x != "--plain"]
            if "--name" in p and p.index("--name") + 1 < len(p):
                i = p.index("--name")
                name, p = p[i + 1], p[:i] + p[i + 2:]
            r = request({"@type": "createChatInviteLink", "chat_id": chat, "name": name, "expiration_date": 0,
                         "member_limit": int(p[2]) if len(p) > 2 else 0,
                         "creates_join_request": len(p) > 1 and p[1] == "approval"})
            if check(r):
                out("invite link: %s" % r.get("invite_link"))
                if "--plain" in arg:
                    out("link is_primary=%s name=%r" % (bool(r.get("is_primary")), r.get("name", "")))
    elif sub == "links":
        chan_links(arg)
    elif sub == "revoke":
        chan_revoke(arg)
    elif sub == "editlink":
        chan_editlink(arg)
    elif sub == "deletelink":
        chan_deletelink(arg)
    elif sub == "forum":
        chan_forum(arg)
    elif sub == "transfer":
        cmd_transfer(arg)
    elif sub == "restrict":
        cmd_restrict(arg)
    elif sub == "requests":
        chat, p = chat_args(arg, 1, "channel requests CHAT")
        if chat:
            r = request({"@type": "getChatJoinRequests", "chat_id": chat, "invite_link": "", "query": "",
                         "offset_request": None, "limit": 50})
            if check(r):
                for q in r.get("requests", []):
                    out("request user=%s %s" % (q.get("user_id"), user_name(q["user_id"])))
                out("%d request(s)" % r.get("total_count", 0))
    elif sub in ("approve", "decline"):
        chat, p = chat_args(arg, 2, "channel approve|decline CHAT USER_ID")
        if chat:
            check(request({"@type": "processChatJoinRequest", "chat_id": chat, "user_id": int(p[1]),
                           "approve": sub == "approve"}), sub + "d")
    elif sub in ("ban", "unban"):
        chat, p = chat_args(arg, 2, "channel ban|unban CHAT USER_ID [SECONDS]")
        if chat:
            if sub == "ban":
                do_ban(chat, p[1], p[2] if len(p) > 2 else None, "ban")   # the time is the server's (unix_time)
            else:
                check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]),
                               "status": {"@type": "chatMemberStatusLeft"}}), sub)
    elif sub == "promote":
        cmd_promote(arg)
    elif sub == "demote":
        chat, p = chat_args(arg, 2, "channel demote CHAT USER_ID")
        if chat:
            check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]),
                           "status": {"@type": "chatMemberStatusMember"}}), "demoted")
    elif sub == "members":
        chat, p = chat_args(arg, 1, "channel members CHAT [recent|admins|banned|search:Q]")
        sg = supergroup_id(chat) if chat else None
        if sg:
            kind = p[1] if len(p) > 1 else "recent"
            flt = {"@type": {"admins": "supergroupMembersFilterAdministrators", "banned": "supergroupMembersFilterBanned",
                             "recent": "supergroupMembersFilterRecent"}.get(kind.split(":")[0],
                                                                           "supergroupMembersFilterSearch")}
            if flt["@type"] in ("supergroupMembersFilterSearch", "supergroupMembersFilterBanned"):
                flt["query"] = kind.partition(":")[2]
            r = request({"@type": "getSupergroupMembers", "supergroup_id": sg, "filter": flt, "offset": 0,
                         "limit": 50})
            if check(r):
                for m in r.get("members", []):
                    out("%s  %s" % (m["member_id"].get("user_id", m["member_id"].get("chat_id")),
                                    m["status"]["@type"][len("chatMemberStatus"):]))
                out("%d of %s" % (len(r.get("members", [])), r.get("total_count")))
    elif sub == "log":
        chat, p = chat_args(arg, 1, "channel log CHAT [N]")
        if chat:
            r = request({"@type": "getChatEventLog", "chat_id": chat, "query": "", "from_event_id": 0,
                         "limit": int(p[1]) if len(p) > 1 else 20, "filters": None, "user_ids": []})
            if check(r):
                for e in r.get("events", []):
                    out("%s  %s  user=%s" % (time.strftime("%H:%M:%S", time.localtime(e["date"])),
                                            e["action"]["@type"], e["member_id"].get("user_id")))
                out("%d event(s)" % len(r.get("events", [])))
    elif sub == "info":
        chat, p = chat_args(arg, 1, "channel info CHAT")
        sg = supergroup_id(chat) if chat else None
        if sg:
            r = request({"@type": "getSupergroupFullInfo", "supergroup_id": sg})
            if check(r):
                pretty({k: v for k, v in r.items() if k not in ("photo", "@extra", "@client_id") and v not in (0, False, "", "0", 0.0, None, [])})
    elif sub == "hidemembers":
        chat, p = chat_args(arg, 2, "channel hidemembers CHAT on|off")
        sg = supergroup_id(chat) if chat else None
        if sg:
            check(request({"@type": "toggleSupergroupHasHiddenMembers", "supergroup_id": sg,
                           "has_hidden_members": p[1] == "on"}), "ok")
    elif sub == "find" and arg:
        r = request({"@type": "searchPublicChats", "query": arg})
        if check(r):
            for cid in r.get("chat_ids", []):
                out("chat %s" % cid)
            if not r.get("chat_ids"):   # the dev server has no global name search (contacts.search) yet
                c = request({"@type": "searchPublicChat", "username": arg.lstrip("@")})
                out("no search results; exact @%s: %s" % (arg.lstrip("@"), "chat %s" % c["id"] if not is_error(c)
                                                          else err_text(c)))
    elif sub == "delete":
        chat, p = chat_args(arg, 1, "channel delete CHAT")
        if chat:
            check(request({"@type": "deleteChat", "chat_id": chat}), "deleted")
    else:
        out("usage: channel new TITLE [DESC] | join CHAT | joinlink LINK | checklink LINK | username CHAT NAME|- | "
            "photo CHAT PATH | slow CHAT SECS | invite CHAT [approval] [LIMIT] | links CHAT | requests CHAT | "
            "approve|decline CHAT USER | ban CHAT USER [SECS] | unban CHAT USER | restrict CHAT USER [PERM=on|off]... "
            "[--until S] | promote CHAT USER [RIGHT]... [--title T] | demote CHAT USER | transfer CHAT USER [--password PW] | "
            "members CHAT [recent|admins|banned|search:Q] | log CHAT [N] | info CHAT | hidemembers CHAT on|off | "
            "find QUERY | delete CHAT | links CHAT [revoked] | revoke CHAT LINK | editlink CHAT LINK ... | "
            "deletelink CHAT LINK | forum CHAT on|off")


def cmd_chatphoto(rest):
    cmd_chan("photo " + rest)


def cmd_photos(rest):
    uid = int(rest) if rest.strip() else state["me"]["id"]
    r = request({"@type": "getUserProfilePhotos", "user_id": uid, "offset": 0, "limit": 20})
    if check(r):
        for ph in r.get("photos", []):
            sizes = ph.get("sizes", [])
            out("photo %s  %d size(s)%s%s%s" % (ph.get("id"), len(sizes),
                                             "  file=%s" % sizes[-1]["photo"]["id"] if sizes else "",
                                             "  animation=%s main frame %ss" % (
                                                 ph["animation"]["file"]["id"], ph["animation"].get("main_frame_timestamp"))
                                             if (ph.get("animation") or {}).get("file") else "",
                                             "  sticker=%s" % ((ph["sticker"].get("type") or {}).get("@type", "")[len("chatPhotoStickerType"):])
                                             if ph.get("sticker") else ""))
        out("%s photo(s)" % r.get("total_count"))


def cmd_delphoto(rest):
    check(request({"@type": "deleteProfilePhoto", "profile_photo_id": rest.strip()}), "deleted")


PRIVACY = {"status": "ShowStatus", "photo": "ShowProfilePhoto", "phone": "ShowPhoneNumber",
           "invites": "AllowChatInvites", "forwards": "ShowLinkInForwardedMessages",
           "findbyphone": "AllowFindingByPhoneNumber", "calls": "AllowCalls", "bio": "ShowBio", "birthdate": "ShowBirthdate",
           "about": "ShowBio", "groups": "AllowChatInvites", "p2p": "AllowPeerToPeerCalls",
           "voicemessages": "AllowPrivateVoiceAndVideoNoteMessages"}
PRIVACY_ALIASES = ("about", "groups")      # same setting as bio and invites; `privacy show` lists each setting once
PRIVACY_RULES = {"all": "userPrivacySettingRuleAllowAll", "contacts": "userPrivacySettingRuleAllowContacts",
                 "nobody": "userPrivacySettingRuleRestrictAll"}
PRIVACY_USAGE = ("usage: privacy show | privacy %s [all|contacts|nobody] [allow ID...] [deny ID...]   (ID: a user id, "
                 "or a chat id (negative) for the members of a chat)" % "|".join(PRIVACY))


def privacy_rules(tokens):
    """Rules from `[all|contacts|nobody] [allow ID...] [deny ID...]`; returns a list of rule objects or None."""
    base, mode, lists = None, None, {"allow": [], "deny": []}
    for t in tokens:
        if t in PRIVACY_RULES:
            base, mode = t, None
        elif t in ("allow", "deny", "disallow"):
            mode = "allow" if t == "allow" else "deny"
        else:
            try:
                n = int(t)
            except ValueError:
                return None
            if mode is None:
                return None
            lists[mode].append(n)
    rules = []
    for mode, pre in (("deny", "Restrict"), ("allow", "Allow")):
        users = [n for n in lists[mode] if n > 0]
        chats = [n for n in lists[mode] if n < 0]
        if users:
            rules.append({"@type": "userPrivacySettingRule%sUsers" % pre, "user_ids": users})
        if chats:
            rules.append({"@type": "userPrivacySettingRule%sChatMembers" % pre, "chat_ids": chats})
    rules.append({"@type": PRIVACY_RULES[base or "nobody"]})
    return rules


def privacy_line(name):
    r = request({"@type": "getUserPrivacySettingRules", "setting": {"@type": "userPrivacySetting" + PRIVACY[name]}})
    if is_error(r):
        return out("%s: error %s" % (name, err_text(r)))

    def rule(x):
        ids = x.get("user_ids") or x.get("chat_ids")
        return x["@type"][len("userPrivacySettingRule"):] + ("[%s]" % ",".join(str(i) for i in ids) if ids else "")

    out("%s: %s" % (name, ", ".join(rule(x) for x in r.get("rules", []))
                     or "none (TDLib omits a bare restrict-all: nobody)"))


def cmd_privacy(rest):
    p = rest.split()
    if p == ["show"]:
        for name in PRIVACY:
            if name not in PRIVACY_ALIASES:
                privacy_line(name)
        return
    rules = privacy_rules(p[1:]) if p and p[0] in PRIVACY else None
    if not p or p[0] not in PRIVACY or rules is None:
        return out(PRIVACY_USAGE)
    if len(p) > 1:
        check(request({"@type": "setUserPrivacySettingRules", "setting": {"@type": "userPrivacySetting" + PRIVACY[p[0]]},
                       "rules": {"@type": "userPrivacySettingRules", "rules": rules}}),
              "%s -> %s" % (p[0], " ".join(p[1:])))
    privacy_line(p[0])


TOP_CATEGORIES = {"users": "Users", "bots": "Bots", "groups": "Groups", "channels": "Channels", "inline": "InlineBots",
                  "calls": "Calls", "forwards": "ForwardChats"}


def cmd_topchats(rest):
    cat = rest.strip() or "users"
    if cat not in TOP_CATEGORIES:
        return out("usage: topchats [%s]" % "|".join(TOP_CATEGORIES))
    r = request({"@type": "getTopChats", "category": {"@type": "topChatCategory" + TOP_CATEGORIES[cat]}, "limit": 10})
    if check(r):
        for cid in r.get("chat_ids", []):
            out("chat %s" % cid)
        out("%d top chat(s)" % len(r.get("chat_ids", [])))


def cmd_setname(rest):
    p = rest.split(None, 1)
    if not p:
        return out("usage: setname FIRST [LAST]")
    check(request({"@type": "setName", "first_name": p[0], "last_name": p[1] if len(p) > 1 else ""}), "name set")


def cmd_setbio(rest):
    check(request({"@type": "setBio", "bio": rest}), "bio set")


def cmd_setusername(rest):
    check(request({"@type": "setUsername", "username": rest.strip()}), "username set")


def cmd_setphoto(rest):
    path, o = photo_args(rest)
    ph = chat_photo_input(path or None, o) if (path or o) else (out("usage: setphoto PATH " + PHOTO_OPTS) and None)
    if ph:
        check(request({"@type": "setProfilePhoto", "photo": ph, "is_public": False}), "photo set")


def password_state_text(r):
    return "password state: has_password=%s" % r.get("has_password")


def reset_result(r):
    t = r.get("@type")
    if t == "resetPasswordResultPending":
        return "reset pending until %s (date %s)" % (date_text(r.get("pending_reset_date")), r.get("pending_reset_date"))
    if t == "resetPasswordResultDeclined":
        return "reset declined, retry at %s (date %s)" % (date_text(r.get("retry_date")), r.get("retry_date"))
    return "password reset: ok (the password is gone)"


def cmd_password(rest):
    p = shlex.split(rest)
    email = None
    if "--email" in p:      # password set NEW [HINT] --email ADDR
        i = p.index("--email")
        email, p = p[i + 1], p[:i] + p[i + 2:]
    if len(p) >= 2 and p[0] == "set":
        req = {"@type": "setPassword", "old_password": "", "new_password": p[1],
               "new_hint": p[2] if len(p) > 2 else "", "set_recovery_email_address": email is not None}
        if email is not None:
            req["new_recovery_email_address"] = email
        r = request(req)
    elif len(p) == 3 and p[0] == "change":
        r = request({"@type": "setPassword", "old_password": p[1], "new_password": p[2], "new_hint": "",
                     "set_recovery_email_address": False})
    elif len(p) == 2 and p[0] == "remove":
        r = request({"@type": "setPassword", "old_password": p[1], "new_password": "", "new_hint": "",
                     "set_recovery_email_address": False})
    elif p == ["show"]:
        r = request({"@type": "getPasswordState"})
        if check(r):
            out("has_password=%s hint=%r recovery_email=%s pending_email_code=%s login_email=%r reset_pending_date=%s" % (
                r.get("has_password"), r.get("password_hint"), r.get("has_recovery_email_address"),
                (r.get("recovery_email_address_code_info") or {}).get("email_address_pattern") or "none",
                r.get("login_email_address_pattern"), r.get("pending_reset_date")))
        return
    elif len(p) >= 2 and p[0] == "email":       # the recovery e-mail address
        sub = p[1]
        if sub == "set" and len(p) == 4:
            r = request({"@type": "setRecoveryEmailAddress", "password": p[2], "new_recovery_email_address": p[3]})
            if check(r):
                ci = r.get("recovery_email_address_code_info") or {}
                out("recovery e-mail code sent to %s (length %s)" % (ci.get("email_address_pattern"), ci.get("length")))
            return
        if sub == "code" and len(p) == 3:
            r = request({"@type": "checkRecoveryEmailAddressCode", "code": p[2]})
        elif sub == "resend" and len(p) == 2:
            r = request({"@type": "resendRecoveryEmailAddressCode"})
        elif sub == "cancel" and len(p) == 2:
            r = request({"@type": "cancelRecoveryEmailAddressVerification"})
        elif sub == "get" and len(p) == 3:
            r = request({"@type": "getRecoveryEmailAddress", "password": p[2]})
            if check(r):
                out("recovery e-mail: %s" % (r.get("recovery_email_address") or "none"))
            return
        else:
            return out("usage: password email set PASSWORD ADDRESS | code CODE | resend | cancel | get PASSWORD")
        if check(r):
            out("recovery e-mail confirmed" if sub == "code" and r.get("has_recovery_email_address") else
                "has_recovery_email_address=%s" % r.get("has_recovery_email_address"))
        return
    elif p == ["recover"]:      # ask for the recovery code by e-mail
        r = request({"@type": "requestPasswordRecovery"})
        if check(r):
            out("recovery code sent to %s (length %s)" % (r.get("email_address_pattern"), r.get("length")))
        return
    elif len(p) == 2 and p[0] == "recovercheck":
        check(request({"@type": "checkPasswordRecoveryCode", "recovery_code": p[1]}), "recovery code ok")
        return
    elif p == ["reset"]:
        r = request({"@type": "resetPassword"})
        if check(r):
            out(reset_result(r))
        return
    elif p == ["cancelreset"]:
        check(request({"@type": "cancelPasswordReset"}), "password reset cancelled")
        return
    else:
        return out("usage: password set NEW [HINT] [--email ADDR] | change OLD NEW | remove OLD | show | "
                   "email set|code|resend|cancel|get ... | recover | recovercheck CODE | "
                   "reset | cancelreset")
    check(r, password_state_text(r))


def cmd_sessions(rest):
    p = rest.split()
    if p[:1] == ["ttl"]:
        if len(p) > 1:
            if not check(request({"@type": "setInactiveSessionTtl", "inactive_session_ttl_days": int(p[1])})):
                return
        r = request({"@type": "getActiveSessions"})
        if check(r):
            out("inactive sessions end after %s day(s)" % r.get("inactive_session_ttl_days"))
        return
    if p[:1] == ["canaccept"]:
        if len(p) != 3 or p[2] not in ("on", "off"):
            return out("usage: sessions canaccept SESSION_ID on|off")
        check(request({"@type": "toggleSessionCanAcceptCalls", "session_id": p[1],
                       "can_accept_calls": p[2] == "on"}), "session %s can_accept_calls=%s" % (p[1], p[2]))
        return
    if p:
        return out("usage: sessions | sessions ttl [DAYS] | sessions canaccept SESSION_ID on|off")
    r = request({"@type": "getActiveSessions"})
    if check(r):
        for s in r.get("sessions", []):
            out("%s  %s%s  %s %s  ip=%s" % (s["id"], s.get("device_model", ""), " (current)" if s.get("is_current") else "",
                                          s.get("application_name", ""), s.get("application_version", ""),
                                          s.get("ip_address", "")))
        out("%d session(s)" % len(r.get("sessions", [])))


def cmd_terminate(rest):
    if rest.strip() == "all":
        check(request({"@type": "terminateAllOtherSessions"}), "terminated all other sessions")
        return
    check(request({"@type": "terminateSession", "session_id": rest.strip()}), "terminated")


def cmd_logout(rest):
    check(request({"@type": "logOut"}), "logged out")


def cmd_call(rest):
    typ, _, js = rest.partition(" ")
    pretty(request(dict(json.loads(js) if js.strip() else {}, **{"@type": typ})))


# --- phase 5: login and account --------------------------------------------------------------------------------------

def auth_step(req, ok_msg=None):
    """Send a login request of the current account, then wait (up to 10 s) for the next authorization state."""
    a = cur()
    n = a.auth_n
    r = request(req)
    if not check(r, ok_msg):
        return False
    end = time.time() + 10
    with a.cond:
        while a.auth_n == n and a.state["auth"] != "authorizationStateReady" and time.time() < end:
            a.cond.wait(0.2)
    if a.state["auth"] == "authorizationStateReady" and not a.state["me"]:
        a.auth_ready.set()
        a.state["me"] = request({"@type": "getMe"})
        if online_on and not a.bot_token:
            go_online(True)
        me = a.state["me"]
        out("logged in as %s (id %s, %s)" % (me.get("first_name"), me.get("id"), me.get("phone_number")))
        a.publish("user", me.get("id"), False)
        publish("user", me.get("id"))
    return True


def cmd_auth(rest):
    a = cur()
    sub, _, arg = rest.strip().partition(" ")
    arg = arg.strip()
    resend = {"@type": "resendAuthenticationCode", "reason": {"@type": "resendCodeReasonUserRequest"}}
    if sub == "state":
        out("auth: %s" % a.state["auth"])
        info = auth_info(a.auth_obj or {})
        if info:
            out("auth info: " + info)
    elif sub == "phone" and arg:
        auth_step({"@type": "setAuthenticationPhoneNumber", "phone_number": arg})
    elif sub == "code":
        auth_step({"@type": "checkAuthenticationCode", "code": arg or a.code})
    elif sub == "resend":
        auth_step(resend)
    elif sub == "email" and arg:
        auth_step({"@type": "setAuthenticationEmailAddress", "email_address": arg})
    elif sub == "emailcode" and arg:
        auth_step({"@type": "checkAuthenticationEmailCode", "code": {"@type": "emailAddressAuthenticationCode",
                                                                     "code": arg}})
    elif sub == "resetemail":
        auth_step({"@type": "resetAuthenticationEmailAddress"})
    elif sub == "password":
        auth_step({"@type": "checkAuthenticationPassword", "password": arg})
    elif sub == "recover":
        if auth_step({"@type": "requestAuthenticationPasswordRecovery"}):
            out("recovery code sent to %s" % (a.auth_obj or {}).get("recovery_email_address_pattern"))
    elif sub == "recovercheck" and arg:
        check(request({"@type": "checkAuthenticationPasswordRecoveryCode", "recovery_code": arg}), "recovery code ok")
    elif sub == "recoverwith" and arg:
        p = shlex.split(arg)
        auth_step({"@type": "recoverAuthenticationPassword", "recovery_code": p[0],
                   "new_password": p[1] if len(p) > 1 else "", "new_hint": p[2] if len(p) > 2 else ""})
    elif sub == "register":
        p = shlex.split(arg)
        auth_step({"@type": "registerUser", "first_name": p[0] if p else a.first,
                   "last_name": p[1] if len(p) > 1 else a.last})
    elif sub == "qr":
        if auth_step({"@type": "requestQrCodeAuthentication", "other_user_ids": [int(x) for x in arg.split()]}):
            link = (a.auth_obj or {}).get("link")
            if link:
                publish("link", link)
    else:
        out("usage: auth state | phone NUM | code [CODE] | resend | email ADDR | emailcode CODE | resetemail | "
            "password PW | recover | recovercheck CODE | recoverwith CODE [NEW [HINT]] | "
            "register FIRST [LAST] | qr [OTHER_USER_ID...]   (log in by hand: --manual, or `account NAME PHONE --manual`)")


def cmd_qrconfirm(rest):
    if not rest.strip():
        return out("usage: qrconfirm LINK   (the link of `auth qr` on another device; this account confirms it)")
    r = request({"@type": "confirmQrCodeAuthentication", "link": rest.strip()})
    if check(r):
        out("qr login confirmed: session %s %s" % (r.get("id"), r.get("device_model", "")))


def cmd_mailcode(rest):
    p = rest.split()
    if len(p) != 1 or not os.environ.get("TDCLI_OPERATOR_LOG"):
        return out("usage: mailcode ADDRESS   (needs TDCLI_OPERATOR_LOG, the node's operator log; `> NAME` captures it)")
    code = operator_mail_code(p[0])
    if code is None:
        FAILS["error"] += 1
        return out("no mailed code for %s" % p[0])
    out("mail code for %s: %s" % (p[0], code))
    publish("code", code)


def cmd_ttl(rest):
    if rest.strip():
        if not check(request({"@type": "setAccountTtl", "ttl": {"@type": "accountTtl", "days": int(rest)}})):
            return
    r = request({"@type": "getAccountTtl"})
    if check(r):
        out("account ttl: %s day(s)" % r.get("days"))


def cmd_deleteaccount(rest):
    p = shlex.split(rest)
    pw = ""
    if "--password" in p:
        i = p.index("--password")
        pw, p = p[i + 1], p[:i] + p[i + 2:]
    check(request({"@type": "deleteAccount", "reason": " ".join(p), "password": pw}), "account deleted")


def cmd_changephone(rest):
    p = shlex.split(rest)
    a = cur()
    code = a.code
    if "--code" in p:
        i = p.index("--code")
        code, p = p[i + 1], p[:i] + p[i + 2:]

    def sent(r):
        if check(r):
            out("code sent to %s by %s, timeout %s s" % (r.get("phone_number"), code_type_text(r.get("type")),
                                                        r.get("timeout")))
            return True

    def finish(newphone):
        if check(request({"@type": "checkPhoneNumberCode", "code": code}), "phone number changed"):
            a.state["me"] = request({"@type": "getMe"})
            out("phone number now %s" % a.state["me"].get("phone_number"))

    if p[:1] == ["check"] and len(p) == 2:
        code = p[1]
        finish(None)
    elif p[:1] == ["resend"]:
        sent(request({"@type": "resendPhoneNumberCode", "reason": {"@type": "resendCodeReasonUserRequest"}}))
    elif p[:1] == ["send"] and len(p) == 2:
        sent(request({"@type": "sendPhoneNumberCode", "phone_number": p[1], "type": {"@type": "phoneNumberCodeTypeChange"},
                      "settings": {"@type": "phoneNumberAuthenticationSettings"}}))
    elif len(p) == 1:
        if sent(request({"@type": "sendPhoneNumberCode", "phone_number": p[0],
                         "type": {"@type": "phoneNumberCodeTypeChange"},
                         "settings": {"@type": "phoneNumberAuthenticationSettings"}})):
            finish(p[0])
    else:
        out("usage: changephone NEWPHONE [--code C] | send NEWPHONE | check CODE | resend")


def cmd_birthdate(rest):
    t = rest.strip()
    if not t:
        r = request({"@type": "getUserFullInfo", "user_id": state["me"]["id"]})
        if check(r):
            b = r.get("birthdate")
            out("birthdate: %s" % ("%s%02d-%02d" % ("%04d-" % b["year"] if b.get("year") else "", b["month"], b["day"])
                                    if b else "none"))
        return
    if t == "-":
        req = {"@type": "setBirthdate"}
    else:
        m = re.fullmatch(r"(?:(\d{4})-)?(\d{1,2})-(\d{1,2})", t)
        if not m or not 1 <= int(m.group(2)) <= 12 or not 1 <= int(m.group(3)) <= 31:
            return out("usage: birthdate [YYYY-MM-DD | MM-DD | -]   (no argument shows it; - removes it)")
        req = {"@type": "setBirthdate", "birthdate": {"@type": "birthdate", "day": int(m.group(3)),
                                                      "month": int(m.group(2)), "year": int(m.group(1) or 0)}}
    check(request(req), "birthdate cleared" if t == "-" else "birthdate set")


def emoji_status_text(es):
    if not es:
        return "none"
    ty = es.get("type") or {}
    return "%s%s" % (ty.get("custom_emoji_id") or ty.get("@type"),
                     (" until %s" % date_text(es["expiration_date"])) if es.get("expiration_date") else "")


def cmd_emojistatus(rest):
    p = rest.split()
    if not p:
        me = request({"@type": "getMe"})
        if check(me):
            out("emoji status: %s" % emoji_status_text(me.get("emoji_status")))
    elif p[0] in ("default", "recent", "themed", "chat", "themedchat"):
        r = request({"@type": {"default": "getDefaultEmojiStatuses", "recent": "getRecentEmojiStatuses",
                               "themed": "getThemedEmojiStatuses", "chat": "getDefaultChatEmojiStatuses",
                               "themedchat": "getThemedChatEmojiStatuses"}[p[0]]})
        if check(r):
            ids = r.get("custom_emoji_ids") or [emoji_status_text(x) for x in r.get("emoji_statuses", [])]
            out("%s emoji statuses (%d): %s" % (p[0], len(ids), " ".join(str(i) for i in ids[:20])))
    else:
        out("usage: emojistatus | default | recent")


def cmd_proxy(rest):
    """Proxies are kept by TDLib itself (no request reaches the server): list, add, remove, enable, disable."""
    p = shlex.split(rest)
    if p[:1] == ["list"] or not p:
        r = request({"@type": "getProxies"})
        if check(r):
            for x in r.get("proxies", []):
                out("proxy %s  %s:%s  %s%s" % (x["id"], x["proxy"]["server"], x["proxy"]["port"],
                                              x["proxy"]["type"]["@type"][len("proxyType"):],
                                              "  enabled" if x.get("is_enabled") else ""))
            out("%d proxy(ies)" % len(r.get("proxies", [])))
    elif p[0] == "add" and len(p) >= 4:
        kind = p[3].lower()
        enable = "--enable" in p
        q = [x for x in p[4:] if x != "--enable"]
        typ = {"socks5": {"@type": "proxyTypeSocks5", "username": q[0] if q else "", "password": q[1] if len(q) > 1 else ""},
               "http": {"@type": "proxyTypeHttp", "username": q[0] if q else "", "password": q[1] if len(q) > 1 else "",
                        "http_only": False},
               "mtproto": {"@type": "proxyTypeMtproto", "secret": q[0] if q else ""}}.get(kind)
        if typ is None:
            return out("usage: proxy add SERVER PORT socks5|http|mtproto [USER PASS | SECRET] [--enable]")
        r = request({"@type": "addProxy", "proxy": {"@type": "proxy", "server": p[1], "port": int(p[2]), "type": typ},
                     "enable": enable, "comment": ""})
        if check(r):
            out("proxy %s added" % r.get("id"))
            publish("proxy", r.get("id"))
    elif p[0] == "remove" and len(p) == 2:
        check(request({"@type": "removeProxy", "proxy_id": int(p[1])}), "proxy removed")
    elif p[0] == "enable" and len(p) == 2:
        check(request({"@type": "enableProxy", "proxy_id": int(p[1])}), "proxy enabled")
    elif p[0] == "disable":
        check(request({"@type": "disableProxy"}), "proxy disabled")
    else:
        out("usage: proxy list | add SERVER PORT socks5|http|mtproto [USER PASS | SECRET] [--enable] | remove ID | "
            "enable ID | disable")


def sticker_text(x):
    return "sticker %s %s  set=%s" % (x.get("id"), x.get("emoji", ""), x.get("set_id"))


def set_lines(r):
    for x in r.get("sets", []):
        out("set %s  %s  (%s)  %s sticker(s)" % (x.get("id"), x.get("title"), x.get("name"), x.get("size")))
    out("%d sticker set(s)" % len(r.get("sets", [])))


def cmd_stickers(rest):
    w = rest.strip() or "installed"
    reg = {"@type": "stickerTypeRegular"}
    if w in ("installed", "masks", "emoji"):
        r = request({"@type": "getInstalledStickerSets", "sticker_type": {
            "installed": reg, "masks": {"@type": "stickerTypeMask"}, "emoji": {"@type": "stickerTypeCustomEmoji"}}[w]})
        if check(r):
            set_lines(r)
    elif w == "trending":
        r = request({"@type": "getTrendingStickerSets", "sticker_type": reg, "offset": 0, "limit": 20})
        if check(r):
            set_lines(r)
    elif w == "archived":
        r = request({"@type": "getArchivedStickerSets", "sticker_type": reg, "offset_sticker_set_id": 0, "limit": 20})
        if check(r):
            set_lines(r)
    elif w in ("recent", "favorite"):
        r = request({"@type": "getRecentStickers", "is_attached": False} if w == "recent"
                    else {"@type": "getFavoriteStickers"})
        if check(r):
            for x in r.get("stickers", []):
                out(sticker_text(x))
            out("%d %s sticker(s)" % (len(r.get("stickers", [])), w))
    else:
        out("usage: stickers [installed|masks|emoji|trending|archived|recent|favorite]")


def cmd_recent(rest):
    w = rest.strip() or "stickers"
    if w == "stickers":
        return cmd_stickers("recent")
    if w == "chats":
        r = request({"@type": "getRecentlyOpenedChats", "limit": 20})
        if check(r):
            for cid in r.get("chat_ids", []):
                out("chat %s" % cid)
            out("%d recent chat(s)" % len(r.get("chat_ids", [])))
        return
    out("usage: recent [stickers|chats]")


def cmd_savedgifs(rest):
    r = request({"@type": "getSavedAnimations"})
    if check(r):
        for x in r.get("animations", []):
            out("gif %s  %sx%s  %ss  %s" % (x["animation"]["id"], x.get("width"), x.get("height"), x.get("duration"),
                                          x.get("file_name", "")))
        out("%d saved gif(s)" % len(r.get("animations", [])))


# --- probe --------------------------------------------------------------------------------------------------------

def classify(r):
    if not is_error(r):
        return "OK"
    m = r.get("message", "")
    if "METHOD_INVALID" in m or r.get("code") == 404 and "METHOD" in m:
        return "NOT IMPLEMENTED (%s)" % err_text(r)
    if r.get("code") == -1:
        return "TIMEOUT"
    return "ERROR (%s)" % err_text(r)


def cmd_probe(rest):
    write = rest.strip() == "write"
    me = state["me"]["id"]
    results = []

    def run(name, req):
        r = request(req, timeout=25)
        results.append((name, classify(r)))
        return r

    # read-only calls
    for name, req in [
        ("getMe", {"@type": "getMe"}),
        ("getContacts", {"@type": "getContacts"}),
        ("searchContacts", {"@type": "searchContacts", "query": "a", "limit": 5}),
        ("getChats", {"@type": "getChats", "chat_list": {"@type": "chatListMain"}, "limit": 10}),
        ("getActiveSessions", {"@type": "getActiveSessions"}),
        ("getPasswordState", {"@type": "getPasswordState"}),
        ("getBlockedMessageSenders", {"@type": "getBlockedMessageSenders", "block_list": {"@type": "blockListMain"},
                                      "offset": 0, "limit": 10}),
        ("getUserFullInfo", {"@type": "getUserFullInfo", "user_id": me}),
        ("searchMessages", {"@type": "searchMessages", "chat_list": {"@type": "chatListMain"}, "query": "x",
                            "offset": "", "limit": 5, "filter": {"@type": "searchMessagesFilterEmpty"},
                            "min_date": 0, "max_date": 0}),
        ("getInstalledStickerSets", {"@type": "getInstalledStickerSets",
                                     "sticker_type": {"@type": "stickerTypeRegular"}}),
        ("getCountries", {"@type": "getCountries"}),
        ("getRecentInlineBots", {"@type": "getRecentInlineBots"}),
    ]:
        run(name, req)

    # self-contained messaging flow in Saved Messages
    chat_r = request({"@type": "createPrivateChat", "user_id": me, "force": False})
    results.append(("createPrivateChat(self)", classify(chat_r)))
    if not is_error(chat_r):
        chat = chat_r["id"]
        tag = "probe %d" % int(time.time())
        s = run("sendMessage", {"@type": "sendMessage", "chat_id": chat, "input_message_content": {
            "@type": "inputMessageText", "text": ftext(tag)}})
        time.sleep(1.5)
        h = run("getChatHistory", {"@type": "getChatHistory", "chat_id": chat, "from_message_id": 0, "offset": 0,
                                   "limit": 5, "only_local": False})
        ids = [m["id"] for m in (h.get("messages") or [])] if not is_error(h) else []
        mid = ids[0] if ids else (s.get("id") if not is_error(s) else None)
        if mid:
            run("editMessageText", {"@type": "editMessageText", "chat_id": chat, "message_id": mid,
                                    "input_message_content": {"@type": "inputMessageText", "text": ftext(tag + " edited")}})
            run("sendMessage(reply)", {"@type": "sendMessage", "chat_id": chat, "reply_to": reply_to(mid),
                                       "input_message_content": {"@type": "inputMessageText", "text": ftext("reply")}})
            run("addMessageReaction", {"@type": "addMessageReaction", "chat_id": chat, "message_id": mid,
                                       "reaction_type": {"@type": "reactionTypeEmoji", "emoji": "\U0001f44d"},
                                       "is_big": False, "update_recent_reactions": True})
            run("viewMessages", {"@type": "viewMessages", "chat_id": chat, "message_ids": [mid], "force_read": True,
                                 "source": {"@type": "messageSourceChatHistory"}})
            run("forwardMessages", {"@type": "forwardMessages", "chat_id": chat, "from_chat_id": chat,
                                    "message_ids": [mid], "send_copy": False, "remove_caption": False})
            run("pinChatMessage", {"@type": "pinChatMessage", "chat_id": chat, "message_id": mid,
                                   "disable_notification": True, "only_for_self": False})
            run("unpinChatMessage", {"@type": "unpinChatMessage", "chat_id": chat, "message_id": mid})
            run("searchChatMessages", {"@type": "searchChatMessages", "chat_id": chat, "query": "probe",
                                       "from_message_id": 0, "offset": 0, "limit": 5,
                                       "filter": {"@type": "searchMessagesFilterEmpty"}})
        run("sendChatAction", {"@type": "sendChatAction", "chat_id": chat, "action": {"@type": "chatActionTyping"}})
        run("setChatDraftMessage", {"@type": "setChatDraftMessage", "chat_id": chat, "draft_message": {
            "@type": "draftMessage", "date": int(time.time()), "content": {
                "@type": "draftMessageContentText", "text": ftext("draft")}}})
        run("setChatNotificationSettings", {"@type": "setChatNotificationSettings", "chat_id": chat,
                                            "notification_settings": {
                                                "@type": "chatNotificationSettings", "use_default_mute_for": False,
                                                "mute_for": 60, "use_default_sound": True,
                                                "use_default_show_preview": True, "use_default_mute_stories": True,
                                                "use_default_story_sound": True,
                                                "use_default_show_story_poster": True,
                                                "use_default_disable_pinned_message_notifications": True,
                                                "use_default_disable_mention_notifications": True}})
        if mid:
            run("deleteMessages", {"@type": "deleteMessages", "chat_id": chat, "message_ids": ids or [mid],
                                   "revoke": True})

    if write:  # changes the account: bio, name round trip, a group and a channel
        run("setBio", {"@type": "setBio", "bio": "tdcli probe"})
        run("setName", {"@type": "setName", "first_name": state["me"].get("first_name", "Test"),
                        "last_name": state["me"].get("last_name", "")})
        g = run("createNewBasicGroupChat", {"@type": "createNewBasicGroupChat", "title": "probe group",
                                            "user_ids": [me]})
        if not is_error(g):
            gid = g.get("chat_id", g.get("chat", {}).get("id"))
            if gid:
                run("setChatTitle", {"@type": "setChatTitle", "chat_id": gid, "title": "probe group 2"})
        run("createNewSupergroupChat(channel)", {"@type": "createNewSupergroupChat", "title": "probe channel",
                                                 "is_channel": True, "description": "", "is_forum": False})

    width = max(len(n) for n, _ in results)
    ok = sum(1 for _, c in results if c == "OK")
    out("--- probe: %d call(s), %d OK, %d not implemented, %d other" % (
        len(results), ok, sum(1 for _, c in results if c.startswith("NOT IMPL")), len(results) - ok -
        sum(1 for _, c in results if c.startswith("NOT IMPL"))))
    for n, c in results:
        out("%-*s  %s" % (width, n, c))



# --- scripting and testing commands -------------------------------------------------------------------------------

def _seconds(s, default):
    return float(s) if s else default


def cmd_wait(rest):
    p = rest.rsplit(None, 1)
    text, secs = rest.strip(), 20.0
    if len(p) == 2 and re.fullmatch(r"\d+(\.\d+)?", p[1]):
        text, secs = p[0].strip(), float(p[1])
    if not text:
        return out("usage: wait TEXT [SECONDS]")
    a = cur()
    deadline = time.time() + secs
    with a.cond:
        while True:
            for i in range(a.cursor, len(a.log)):
                kind, line = a.log[i]
                if kind == "o" and text in line:
                    a.cursor = i + 1
                    a.out("wait ok: " + line.splitlines()[0][:200], "w")
                    return
            rem = deadline - time.time()
            if rem <= 0:
                break
            a.cond.wait(rem)
    FAILS["wait"] += 1
    a.out("WAIT FAILED: %r not seen within %s s" % (text, secs), "x")
    return False if not interactive else None


def cmd_waitfor(rest):
    p = rest.split()
    if not p:
        return out("usage: waitfor TYPE [SECONDS]")
    want = norm_type(p[0])
    secs = _seconds(p[1] if len(p) > 1 else None, 20.0)
    a = cur()
    deadline = time.time() + secs
    with a.cond:
        while True:
            for i in range(a.ucursor, len(a.upd)):
                t, text = a.upd[i]
                if norm_type(t) == want:
                    a.ucursor = i + 1
                    a.out("waitfor ok: %s %s" % (t, text[:150]), "w")
                    return
            rem = deadline - time.time()
            if rem <= 0:
                break
            a.cond.wait(rem)
    FAILS["wait"] += 1
    a.out("WAIT FAILED: no %s update within %s s" % (p[0], secs), "x")
    return False if not interactive else None


def cmd_flush(rest):
    a = cur()
    with a.cond:
        a.cursor, a.ucursor = len(a.log), len(a.upd)
    a.out("flushed", "w")


def cmd_expect(rest):
    """expect [-t SECONDS] [not|re] TEXT: look in the last command's output of this account (and what printed since)."""
    a = cur()
    p = rest.split(None, 2)
    secs = 0.0
    if p and p[0] == "-t" and len(p) >= 2:
        secs = float(p[1])
        rest = rest.split(None, 2)[2] if len(p) > 2 else ""
    mode = "text"
    q = rest.split(None, 1)
    if q and q[0] in ("not", "re") and len(q) == 2:
        mode, rest = q[0], q[1]
    text = rest.strip()
    if not text:
        return out("usage: expect [-t SECONDS] [not|re] TEXT")
    rx = re.compile(text, re.M) if mode == "re" else None

    def found():
        body = "\n".join(line for kind, line in a.log[a.cmd_start:] if kind in ("o", "w"))
        return bool(rx.search(body)) if rx else text in body

    deadline = time.time() + secs
    with a.cond:
        if mode == "not":   # holds for the whole period: fails as soon as the text shows up
            while not found():
                rem = deadline - time.time()
                if rem <= 0:
                    break
                a.cond.wait(rem)
            ok = not found()
        else:
            while not found():
                rem = deadline - time.time()
                if rem <= 0:
                    break
                a.cond.wait(rem)
            ok = found()
    label = {"text": "", "not": "not ", "re": "re "}[mode]
    if ok:
        a.out("expect ok: %s%s" % (label, text), "x")
    else:
        FAILS["expect"] += 1
        a.out("EXPECT FAILED: %s%r %s in last output" % (label, text, "found" if mode == "not" else "not"), "x")


def cmd_set(rest):
    name, _, value = rest.partition(" ")
    if not re.fullmatch(r"[A-Za-z_]\w*", name):
        return out("usage: set NAME VALUE")
    VARS[name] = value.strip()
    cur().out("%s=%s" % (name, VARS[name]), "w")


def cmd_vars(rest):
    for k in sorted(VARS):
        out("%s=%s" % (k, VARS[k]))
    out("%d variable(s)" % len(VARS))


def cmd_capture(rest):
    p = rest.split()
    if len(p) >= 3 and p[1] == "re" and re.fullmatch(r"[A-Za-z_]\w*", p[0]):   # capture NAME re REGEX
        rx = re.compile(rest.split(None, 2)[2])
        for kind, line in reversed(cur().log):
            m = rx.search(line) if kind == "o" else None
            if m:
                VARS[p[0]] = m.group(1) if rx.groups else m.group(0)
                return cur().out("captured %s=%s" % (p[0], VARS[p[0]]), "w")
        FAILS["error"] += 1
        return cur().out("CAPTURE FAILED: nothing printed matches %s" % rx.pattern, "x")
    if not p or len(p) > 2 or not re.fullmatch(r"[A-Za-z_]\w*", p[0]) or (len(p) > 1 and p[1] not in
                                                                         ("message", "chat", "user", "file", "query", "inline", "guestquery", "ephemeral")):
        return out("usage: capture NAME [message|chat|user|file|query|inline] | capture NAME re REGEX")
    kind = p[1] if len(p) > 1 else "message"
    v = cur().seen.get(kind)
    if v is None:
        FAILS["error"] += 1
        return cur().out("CAPTURE FAILED: no %s id seen yet" % kind, "x")
    VARS[p[0]] = str(v)
    cur().out("captured %s=%s" % (p[0], v), "w")


def cmd_timeout(rest):
    if rest.strip():
        REQ_TIMEOUT[0] = float(rest)
    out("request timeout %s s" % REQ_TIMEOUT[0])


def cmd_nowait(rest):
    if rest.strip():
        NOWAIT[0] = rest.strip() != "off"
    out("sends %s" % ("do not wait for delivery (pending)" if NOWAIT[0] else "wait for the delivery result"))


def cmd_updates(rest):
    p = rest.split()
    if p and p[0] in ("on", "off", "more"):
        UPDATES["mode"] = "on" if p[0] == "more" else p[0]
        UPDATES["more"] = p[0] == "more"
    elif p and p[0] == "only" and len(p) > 1:
        UPDATES["mode"], UPDATES["only"] = "only", {norm_type(x) for x in p[1:]}
    elif p:
        return out("usage: updates on|off|more|only TYPE...")
    if UPDATES["mode"] == "only":
        out("updates: only %s" % ", ".join(sorted(UPDATES["only"])))
    else:
        out("updates: %s" % UPDATES["mode"])
    if not p:
        out("types: " + " ".join(sorted(norm_type(t) for t in UPDATE_FORMATS)))


# --- accounts -----------------------------------------------------------------------------------------------------

class as_account:
    def __init__(self, a):
        self.a = a

    def __enter__(self):
        self.old = getattr(tl, "acct", None)
        tl.acct = self.a

    def __exit__(self, *x):
        tl.acct = self.old


def login_wait(a):
    """Wait for the login of account `a` and print its line; returns True when ready."""
    if not a.auth_ready.wait(60):
        a.out("login did not finish within 60 s (state: %s)" % a.state["auth"])
        return False
    with as_account(a):
        a.state["me"] = request({"@type": "getMe"})
        if online_on and not a.bot_token:
            go_online(True)
    return True


def wait_manual_state(a, phone_sent):
    """Wait (up to 20 s) until a manual login reaches its first state that needs a command."""
    skip = ("authorizationStateWaitTdlibParameters", None) + (("authorizationStateWaitPhoneNumber",) if phone_sent else ())
    end = time.time() + 20
    with a.cond:
        while a.state["auth"] in skip and time.time() < end:
            a.cond.wait(0.2)


def cmd_account(rest):
    p = shlex.split(rest)
    usage = "usage: account NAME PHONE [--first F] [--last L] [--code C] [--password P] [--retries N] | account NAME --bot-token TOKEN"
    if len(p) < 2 or p[0].startswith("-") or not re.fullmatch(r"[A-Za-z0-9_-]+", p[0]):
        return out(usage)
    if p[1] == "--bot-token":
        if len(p) != 3 or p[0] in accounts:
            return out(usage if len(p) != 3 else "account %s exists" % p[0])
        a = Account(p[0], os.path.join(args.dir, "account-" + p[0]), None, p[0], "", "", args.code)
        a.bot_token = p[2]
        accounts[p[0]] = a
        a.start()
        if login_wait(a):
            me = a.state["me"]
            out("account %s: logged in as bot %s (id %s, @%s)" % (p[0], me.get("first_name"), me.get("id"),
                                                                 (me.get("usernames") or {}).get("editable_username")))
            a.publish("user", me.get("id"), False)
            publish("user", me.get("id"))
        else:
            a.send({"@type": "close"})
            del accounts[p[0]]
        return
    name, phone, opts = p[0], p[1], {"--first": name_default(p[0]), "--last": "User", "--code": args.code,
                                      "--password": "", "--email": None, "--retries": "1"}
    rest_args = p[2:]
    manual = phone == "-" or "--manual" in rest_args     # PHONE `-` is a login by QR code or by hand
    rest_args = [x for x in rest_args if x != "--manual"]
    while rest_args:
        if rest_args[0] not in opts or len(rest_args) < 2:
            return out(usage)
        opts[rest_args[0]] = rest_args[1]
        rest_args = rest_args[2:]
    if name in accounts:
        if not accounts[name].state["closed"]:
            return out("account %s exists" % name)
        del accounts[name]      # a client closed with `call close` starts again on its own profile: TDLib is signed in already, no login code is asked
    tries = max(1, int(opts["--retries"]))      # --retries N: start again (up to N times) when the client cannot connect in time (a busy node)
    for attempt in range(tries):
        a = Account(name, os.path.join(args.dir, "account-" + name), phone, opts["--first"], opts["--last"],
                    opts["--password"], opts["--code"])
        a.manual, a.email = manual, opts["--email"]
        accounts[name] = a
        a.start()
        if manual:
            wait_manual_state(a, phone != "-")
            return out("account %s: manual login, state %s (drive it with `as %s auth ...`)" % (name, a.state["auth"], name))
        if login_wait(a):
            me = a.state["me"]
            out("account %s: logged in as %s (id %s, %s)" % (name, me.get("first_name"), me.get("id"),
                                                             me.get("phone_number")))
            a.publish("user", me.get("id"), False)
            publish("user", me.get("id"))
            return
        a.send({"@type": "close"})     # a client left running after a failed login makes TDLib crash at the exit of the process
        del accounts[name]
        if attempt + 1 < tries:
            for _ in range(100):       # the closed client must be gone before the same directory is opened again
                if a.state["closed"]:
                    break
                time.sleep(0.1)
            out("account %s: login failed, try %d of %d" % (name, attempt + 2, tries))


def name_default(name):
    return name[:1].upper() + name[1:]


def cmd_accounts(rest):
    for n, a in accounts.items():
        me = a.state["me"] or {}
        out("%s  %s  id=%s  %s" % (n, a.phone, me.get("id"), a.state["auth"]))


# --- help ---------------------------------------------------------------------------------------------------------

# --- phase 2: messages -----------------------------------------------------------------------------------------------

def split_opts(tokens, spec, repeat=("--entity",)):
    """Take the options named in `spec` ({'--name': number of values}) out of `tokens`, wherever they stand.
    Returns (the other tokens, {name: True | value | [values]})."""
    rest, opts, i = [], {}, 0
    while i < len(tokens):
        t = tokens[i]
        if t in spec:
            n = spec[t]
            if n and i + n >= len(tokens):
                raise ValueError("option %s needs %d value(s)" % (t, n))
            vals = tokens[i + 1:i + 1 + n]
            v = True if n == 0 else vals[0] if n == 1 else vals
            if t in repeat:
                opts.setdefault(t, []).append(v)
            else:
                opts[t] = v
            i += 1 + n
        else:
            rest.append(t)
            i += 1
    return rest, opts


def lead_opts(text, spec, repeat=("--entity",)):
    """Options at the start of a free-text argument (`--md --silent text`); returns (opts, the text left)."""
    opts = {}
    text = text.strip()
    while text.startswith("--"):
        name, _, after = text.partition(" ")
        if name not in spec:
            break
        n = spec[name]
        after = after.lstrip()
        vals = []
        for _ in range(n):
            if after[:1] in ("'", '"') and after[:1] in after[1:]:     # a quoted value may hold spaces: --kb 'Hello world=data'
                q = after[0]
                v, _, after = after[1:].partition(q)
            else:
                v, _, after = after.partition(" ")
            if not v:
                raise ValueError("option %s needs %d value(s)" % (name, n))
            vals.append(v)
            after = after.lstrip()
        v = True if n == 0 else vals[0] if n == 1 else vals
        if name in repeat:
            opts.setdefault(name, []).append(v)
        else:
            opts[name] = v
        text = after
    return opts, text


def server_time():
    r = request({"@type": "getOption", "name": "unix_time"})
    try:
        return int(r["value"])
    except (KeyError, ValueError, TypeError):
        return int(time.time())


def parse_time(s):
    """A unix time, `+SECONDS` from the server clock, or a local `YYYY-MM-DD[THH:MM[:SS]]`."""
    s = s.strip()
    if s.startswith("+"):
        return server_time() + int(s[1:])
    if s.lstrip("-").isdigit():
        return int(s)
    for f in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d"):
        try:
            return int(time.mktime(time.strptime(s, f)))
        except ValueError:
            pass
    raise ValueError("bad time %r (unix time, +SECONDS or YYYY-MM-DDTHH:MM)" % s)


def send_options(o):
    """messageSendOptions from --silent and --protect."""
    opts = {"@type": "messageSendOptions", "disable_notification": bool(o.get("--silent")),
            "from_background": False, "protect_content": bool(o.get("--protect")),
            "update_order_of_installed_sticker_sets": False}
    if o.get("--topic"):
        opts["_topic"] = int(o["--topic"])     # moved to topic_id of the request by send_content
    if o.get("--reply") and (o.get("--quote") or ":" in str(o["--reply"])):
        opts["_reply"] = reply_to(o["--reply"], o.get("--quote"), o.get("--quotepos"))     # a quote or another chat: send_content
    return opts


ENTITY_TYPES = {"bold": "Bold", "italic": "Italic", "underline": "Underline", "strike": "Strikethrough",
                "spoiler": "Spoiler", "code": "Code", "pre": "Pre", "mention": "Mention", "hashtag": "Hashtag",
                "cashtag": "Cashtag", "botcommand": "BotCommand", "url": "Url", "email": "EmailAddress",
                "phone": "PhoneNumber", "quote": "BlockQuote", "expandable": "ExpandableBlockQuote",
                "textlink": "TextUrl", "mentionname": "MentionName", "customemoji": "CustomEmoji"}


def parse_entity(spec):
    """`TYPE:OFFSET:LENGTH[:ARG]` -> textEntity (textlink URL, mentionname USER_ID, customemoji ID, pre LANGUAGE)."""
    p = spec.split(":", 3)
    if len(p) < 3 or p[0] not in ENTITY_TYPES:
        raise ValueError("bad entity %r (TYPE:OFFSET:LENGTH[:ARG], types: %s)" % (spec, " ".join(ENTITY_TYPES)))
    t = {"@type": "textEntityType" + ENTITY_TYPES[p[0]]}
    arg = p[3] if len(p) > 3 else ""
    if p[0] == "textlink":
        t["url"] = arg
    elif p[0] == "mentionname":
        t["user_id"] = int(arg)
    elif p[0] == "customemoji":
        t["custom_emoji_id"] = arg
    elif p[0] == "pre" and arg:
        t = {"@type": "textEntityTypePreCode", "language": arg}
    return {"@type": "textEntity", "offset": int(p[1]), "length": int(p[2]), "type": t}


def build_text(text, o):
    """formattedText of `text` with --md / --html parsing and --entity additions; None after printing an error."""
    ft = ftext(text)
    if o.get("--md") or o.get("--html"):
        mode = {"@type": "textParseModeHTML"} if o.get("--html") else {"@type": "textParseModeMarkdown", "version": 2}
        r = request({"@type": "parseTextEntities", "text": text, "parse_mode": mode})
        if is_error(r):
            out("error " + err_text(r))
            return None
        ft = r
    if o.get("--entity"):
        ft = dict(ft)
        ft["entities"] = list(ft.get("entities") or []) + [parse_entity(e) for e in o["--entity"]]
    return ft


def image_size(path):
    """(width, height) from the header of a PNG, JPEG, GIF or WebP file (struct only), or None."""
    try:
        with open(path, "rb") as f:
            h = f.read(32)
            if h[:8] == b"\x89PNG\r\n\x1a\n" and h[12:16] == b"IHDR":
                return struct.unpack(">II", h[16:24])
            if h[:4] == b"GIF8":
                return struct.unpack("<HH", h[6:10])
            if h[:4] == b"RIFF" and h[8:12] == b"WEBP":
                k = h[12:16]
                if k == b"VP8 ":
                    w, hh = struct.unpack("<HH", h[26:30])
                    return w & 0x3fff, hh & 0x3fff
                if k == b"VP8L":
                    b = struct.unpack("<I", h[21:25])[0]
                    return (b & 0x3fff) + 1, ((b >> 14) & 0x3fff) + 1
                if k == b"VP8X":
                    return (int.from_bytes(h[24:27], "little") + 1, int.from_bytes(h[27:30], "little") + 1)
                return None
            if h[:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    b = f.read(1)
                    while b and b != b"\xff":
                        b = f.read(1)
                    m = f.read(1)
                    while m == b"\xff":
                        m = f.read(1)
                    if not m:
                        return None
                    m = m[0]
                    if m in (0xd8, 0x01) or 0xd0 <= m <= 0xd7:
                        continue
                    ln = struct.unpack(">H", f.read(2))[0]
                    if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc):
                        d = f.read(5)
                        hh, w = struct.unpack(">HH", d[1:5])
                        return w, hh
                    f.seek(ln - 2, 1)
    except (OSError, struct.error):
        pass
    return None


def mp4_info(path):
    """(duration in seconds, width, height) from the moov box of an MP4 or MOV file, or None."""
    try:
        with open(path, "rb") as f:
            size_of_file = os.path.getsize(path)
            found = {}

            def walk(pos, end, depth):
                while pos + 8 <= end:
                    f.seek(pos)
                    size, typ = struct.unpack(">I4s", f.read(8))
                    hdr = 8
                    if size == 1:
                        size, hdr = struct.unpack(">Q", f.read(8))[0], 16
                    elif size == 0:
                        size = end - pos
                    if size < hdr:
                        return
                    if typ in (b"moov", b"trak") and depth < 3:
                        walk(pos + hdr, pos + size, depth + 1)
                    elif typ == b"mvhd" and "dur" not in found:
                        f.seek(pos + hdr)
                        d = f.read(32)
                        if d[0] == 1:
                            ts, du = struct.unpack(">IQ", d[20:32])
                        else:
                            ts, du = struct.unpack(">II", d[12:20])
                        found["dur"] = du / ts if ts else 0
                    elif typ == b"tkhd" and "wh" not in found:
                        f.seek(pos + size - 8)
                        w, h = struct.unpack(">II", f.read(8))
                        if w and h:
                            found["wh"] = (w >> 16, h >> 16)
                    pos += size

            walk(0, size_of_file, 0)
            if "wh" in found or "dur" in found:
                w, h = found.get("wh", (0, 0))
                return int(round(found.get("dur", 0))), w, h
    except (OSError, struct.error):
        pass
    return None


def parse_size(s):
    w, _, h = s.lower().partition("x")
    return int(w), int(h)


MEDIA_SPEC = {"--ttl": 1, "--silent": 0, "--protect": 0, "--spoiler": 0, "--above": 0, "--md": 0, "--html": 0,
              "--entity": 1, "--duration": 1, "--size": 1, "--title": 1, "--performer": 1, "--emoji": 1,
              "--reply": 1, "--topic": 1, "--quote": 1, "--quotepos": 1}
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
AUDIO_EXT = (".mp3", ".m4a", ".ogg", ".oga", ".wav", ".flac", ".aac", ".opus")


def media_dims(path, o, default_w=1, default_h=1):
    """(duration, width, height) for a media file: from --duration / --size, else the file header."""
    dur, w, h = None, None, None
    if is_url(path):          # nothing to read: sizes and duration only from --size and --duration
        if o.get("--duration"):
            dur = int(o["--duration"])
        if o.get("--size"):
            w, h = parse_size(o["--size"])
        return dur or 1, w or default_w, h or default_h
    info = mp4_info(path) if path.lower().endswith(VIDEO_EXT) else None
    if info:
        dur, w, h = info
    else:
        im = image_size(path)
        if im:
            w, h = im
    if o.get("--duration"):
        dur = int(o["--duration"])
    if o.get("--size"):
        w, h = parse_size(o["--size"])
    return dur or 1, w or default_w, h or default_h


def media_content(kind, path, caption, o, extra=None):
    """The InputMessageContent of a file of `kind` (document photo voice video audio animation videonote sticker)."""
    f = file_input(path)
    if f is None:
        return None
    path = f.get("path") or f["id"]
    dur, w, h = media_dims(path, o)
    if kind == "document":
        return {"@type": "inputMessageDocument", "document": {"@type": "inputDocument", "document": f}, "caption": caption}
    if kind == "photo":
        im = None if is_url(path) else image_size(path)
        if im:
            w, h = im
        if o.get("--size"):
            w, h = parse_size(o["--size"])
        return {"@type": "inputMessagePhoto", "photo": {"@type": "inputPhoto", "photo": f, "width": w, "height": h},
                "caption": caption, "show_caption_above_media": bool(o.get("--above")),
                "has_spoiler": bool(o.get("--spoiler"))}
    if kind == "voice":
        return {"@type": "inputMessageVoiceNote", "voice_note": {
            "@type": "inputVoiceNote", "voice_note": f, "duration": int(extra) if extra else dur}, "caption": caption}
    if kind == "video":
        return {"@type": "inputMessageVideo", "video": {"@type": "inputVideo", "video": f, "duration": dur, "width": w,
                                                        "height": h, "supports_streaming": True},
                "caption": caption, "show_caption_above_media": bool(o.get("--above")),
                "has_spoiler": bool(o.get("--spoiler"))}
    if kind == "animation":
        return {"@type": "inputMessageAnimation", "animation": {"@type": "inputAnimation", "animation": f,
                                                                "duration": dur, "width": w, "height": h},
                "caption": caption, "show_caption_above_media": bool(o.get("--above")),
                "has_spoiler": bool(o.get("--spoiler"))}
    if kind == "audio":
        return {"@type": "inputMessageAudio", "audio": {"@type": "inputAudio", "audio": f, "duration": dur,
                                                        "title": o.get("--title", ""),
                                                        "performer": o.get("--performer", "")}, "caption": caption}
    if kind == "videonote":
        return {"@type": "inputMessageVideoNote", "video_note": {"@type": "inputVideoNote", "video_note": f,
                                                                 "duration": dur, "length": min(w, h) if w > 1 else 240}}
    if kind == "sticker":
        im = None if is_url(path) else image_size(path)
        if im:
            w, h = im
        return {"@type": "inputMessageSticker", "sticker": {"@type": "inputSticker", "sticker": f, "width": w,
                                                            "height": h}, "emoji": o.get("--emoji", "\U0001F600")}
    return None


def with_ttl(content, o):
    """Add `--ttl SECONDS|once` (self-destruct) to a photo, video, voice note or video note content."""
    if content and o.get("--ttl") and content["@type"] in ("inputMessagePhoto", "inputMessageVideo",
                                                           "inputMessageVoiceNote", "inputMessageVideoNote"):
        content["self_destruct_type"] = self_destruct(o["--ttl"])
    return content


def kind_of_path(path):
    p = path.lower()
    if is_url(p):
        p = p.split("#")[0].split("?")[0]
    return "photo" if p.endswith(IMAGE_EXT) else "video" if p.endswith(VIDEO_EXT) else \
        "audio" if p.endswith(AUDIO_EXT) else "document"


def send_content(chat, content, reply=None, label="sent", options=None, markup=None):
    req = {"@type": "sendMessage", "chat_id": chat, "input_message_content": content}
    if markup:
        req["reply_markup"] = markup
    if reply:
        req["reply_to"] = reply_to(reply)
    if options:
        options = dict(options)
        if options.get("_reply"):
            req["reply_to"] = options["_reply"]
        options.pop("_reply", None)
        topic = options.pop("_topic", None)
        if topic:
            req["topic_id"] = {"@type": "messageTopicForum", "forum_topic_id": topic}
        req["options"] = options
    r = request(req)
    if check(r):
        report_sent(label, r)
    return r


SEND_SPEC = {"--md": 0, "--html": 0, "--silent": 0, "--protect": 0, "--nopreview": 0, "--entity": 1, "--kb": 1,
             "--topic": 1, "--previewurl": 1, "--largepreview": 0, "--smallpreview": 0, "--previewabove": 0, "--rkb": 1,
             "--cleardraft": 0, "--reply": 1, "--quote": 1, "--quotepos": 1}


def preview_options(o):
    """linkPreviewOptions from --nopreview, --previewurl URL, --largepreview, --smallpreview, --previewabove; None if none."""
    if o.get("--nopreview"):
        return {"@type": "linkPreviewOptions", "is_disabled": True}
    if o.get("--previewurl") or o.get("--largepreview") or o.get("--smallpreview") or o.get("--previewabove"):
        return {"@type": "linkPreviewOptions", "is_disabled": False, "url": o.get("--previewurl", ""),
                "force_small_media": bool(o.get("--smallpreview")), "force_large_media": bool(o.get("--largepreview")),
                "show_above_text": bool(o.get("--previewabove"))}
    return None


def text_message(chat, text, o, reply=None, label="sent"):
    ft = build_text(text, o)
    if ft is None:
        return
    content = {"@type": "inputMessageText", "text": ft}
    if o.get("--cleardraft"):      # a real app clears the draft of the chat with the send (messages.sendMessage flag clear_draft)
        content["clear_draft"] = True
    if preview_options(o):
        content["link_preview_options"] = preview_options(o)
    send_content(chat, content, reply=reply, label=label, options=send_options(o),
                 markup=kb_markup(o["--kb"]) if o.get("--kb") else rkb_markup(o["--rkb"]) if o.get("--rkb") else None)


def cmd_send(rest):
    ref, _, text = rest.partition(" ")
    chat = resolve_chat(ref) if ref else None
    if chat is None:
        return out("usage: send CHAT [--md|--html] [--silent] [--protect] [--nopreview] [--cleardraft] "
                   "[--entity T:OFF:LEN[:ARG]] TEXT") if not ref else None
    o, text = lead_opts(text, SEND_SPEC)
    if text.strip() or o.get("--entity"):
        text_message(chat, text, o, reply=o.get("--reply"))
    else:
        out("usage: send CHAT [--md|--html] [--silent] [--protect] [--nopreview] "
            "[--entity T:OFF:LEN[:ARG]] TEXT")


def cmd_reply(rest):
    p = rest.split(None, 2)
    if len(p) < 3:
        return out("usage: reply CHAT [SRCCHAT:]MSGID [--md|--html|--silent|--protect|--nopreview] [--quote TEXT [--quotepos N]] TEXT")
    chat = resolve_chat(p[0])
    if chat is not None:
        o, text = lead_opts(p[2], SEND_SPEC)
        o["--reply"] = p[1]       # MSGID, or SRCCHAT:MSGID for a reply to a message of another chat; --quote TEXT [--quotepos N]
        text_message(chat, text, o, reply=p[1], label="replied")


def cmd_edit(rest):
    p = rest.split(None, 2)
    if len(p) < 3:
        return out("usage: edit CHAT MSGID [--md|--html|--nopreview] TEXT")
    chat = resolve_chat(p[0])
    if chat is not None:
        o, text = lead_opts(p[2], SEND_SPEC)
        ft = build_text(text, o)
        if ft is None:
            return
        content = {"@type": "inputMessageText", "text": ft}
        if preview_options(o):
            content["link_preview_options"] = preview_options(o)
        req = {"@type": "editMessageText", "chat_id": chat, "message_id": int(p[1]), "input_message_content": content}
        if o.get("--kb"):
            req["reply_markup"] = kb_markup(o["--kb"])
        r = request(req)
        check(r, "edited: message id %s" % r.get("id"))


def cmd_sendfile(rest, kind="document"):
    p = shlex.split(rest)
    name = "send" + (kind if kind != "document" else "file")
    if len(p) < 2:
        return out("usage: %s CHAT PATH%s [options]" % (name, " [SECONDS]" if kind == "voice" else " [CAPTION]"))
    p, o = split_opts(p, MEDIA_SPEC)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    seconds = None
    if kind == "voice":
        seconds = p[2] if len(p) > 2 else None
        caption = ftext("")
    else:
        caption = build_text(" ".join(p[2:]), o)
        if caption is None:
            return
    content = with_ttl(media_content(kind, p[1], caption, o, seconds), o)
    if content is None:
        return
    send_content(chat, content, reply=o.get("--reply"), label="sent " + kind, options=send_options(o))


def cmd_sendlocation(rest):
    p, o = split_opts(shlex.split(rest), {"--live": 1, "--heading": 1, "--proximity": 1, "--accuracy": 1,
                                          "--silent": 0, "--protect": 0, "--reply": 1})
    if len(p) < 3:
        return out("usage: sendlocation CHAT LATITUDE LONGITUDE [--live SECONDS] [--heading DEGREES] "
                   "[--proximity METERS] [--accuracy METERS]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    loc = {"@type": "location", "latitude": float(p[1]), "longitude": float(p[2]),
           "horizontal_accuracy": float(o.get("--accuracy", 0))}
    if o.get("--live"):
        content = {"@type": "inputMessageLiveLocation", "location": {
            "@type": "liveLocation", "location": loc, "live_period": int(o["--live"]),
            "heading": int(o.get("--heading", 0)), "proximity_alert_radius": int(o.get("--proximity", 0))}}
    else:
        content = {"@type": "inputMessageLocation", "location": loc}
    send_content(chat, content, reply=o.get("--reply"), label="sent location", options=send_options(o))


def cmd_editlive(rest):
    p, o = split_opts(shlex.split(rest), {"--heading": 1, "--proximity": 1, "--period": 1})
    if len(p) < 4:
        return out("usage: editlive CHAT MSGID LATITUDE LONGITUDE [--heading DEGREES] [--proximity METERS]")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "editMessageLiveLocation", "chat_id": chat, "message_id": int(p[1]), "location": {
            "@type": "liveLocation", "location": {"@type": "location", "latitude": float(p[2]),
                                                  "longitude": float(p[3]), "horizontal_accuracy": 0},
            "live_period": int(o.get("--period", 0)), "heading": int(o.get("--heading", 0)),
            "proximity_alert_radius": int(o.get("--proximity", 0))}})
        check(r, "live location moved: message id %s" % r.get("id"))


def cmd_stoplive(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: stoplive CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "editMessageLiveLocation", "chat_id": chat, "message_id": int(p[1])})
        check(r, "live location stopped: message id %s" % r.get("id"))


def cmd_sendvenue(rest):
    p, o = split_opts(shlex.split(rest), {"--silent": 0, "--protect": 0, "--reply": 1})
    if len(p) < 5:
        return out("usage: sendvenue CHAT LATITUDE LONGITUDE TITLE ADDRESS")
    chat = resolve_chat(p[0])
    if chat is not None:
        send_content(chat, {"@type": "inputMessageVenue", "venue": {
            "@type": "venue", "location": {"@type": "location", "latitude": float(p[1]), "longitude": float(p[2]),
                                           "horizontal_accuracy": 0},
            "title": p[3], "address": " ".join(p[4:]), "provider": "", "id": "", "type": ""}},
            reply=o.get("--reply"), label="sent venue", options=send_options(o))


def cmd_sendcontact(rest):
    p, o = split_opts(shlex.split(rest), {"--silent": 0, "--protect": 0, "--reply": 1})
    if len(p) < 3:
        return out("usage: sendcontact CHAT +PHONE FIRST [LAST]")
    chat = resolve_chat(p[0])
    if chat is not None:
        send_content(chat, {"@type": "inputMessageContact", "contact": {
            "@type": "contact", "phone_number": p[1], "first_name": p[2], "last_name": " ".join(p[3:]),
            "vcard": "", "user_id": 0}}, reply=o.get("--reply"), label="sent contact", options=send_options(o))


def cmd_senddice(rest):
    p, o = split_opts(shlex.split(rest), {"--silent": 0, "--protect": 0, "--reply": 1})
    if not p:
        return out("usage: senddice CHAT [EMOJI]   (default \U0001F3B2; also \U0001F3AF \U0001F3C0 ⚽ \U0001F3B3 \U0001F3B0)")
    chat = resolve_chat(p[0])
    if chat is not None:
        send_content(chat, {"@type": "inputMessageDice", "emoji": p[1] if len(p) > 1 else "\U0001F3B2",
                            "clear_draft": False}, reply=o.get("--reply"), label="sent dice", options=send_options(o))


def cmd_album(rest):
    p = shlex.split(rest)
    p, o = split_opts(p, {"--caption": 1, "--captions": 1, "--silent": 0, "--protect": 0,
                          "--spoiler": 0, "--above": 0, "--md": 0, "--html": 0})
    if len(p) < 3:
        return out("usage: album CHAT PATH PATH... [--caption TEXT | --captions 'A|B|C'] [--silent] [--protect] "
                   "(2 to 10 files: photo, video, audio or document by extension)")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    caps = None
    if o.get("--captions"):
        caps = o["--captions"].split("|")
    contents = []
    for i, path in enumerate(p[1:]):
        if caps is not None:
            text = caps[i] if i < len(caps) else ""
        elif o.get("--caption") is not None:
            text = o["--caption"] if i == 0 else ""
        else:
            text = "album %d" % (i + 1)
        cap = build_text(text, o)
        if cap is None:
            return
        c = media_content(kind_of_path(path), path, cap, o)
        if c is None:
            return
        contents.append(c)
    r = request({"@type": "sendMessageAlbum", "chat_id": chat, "input_message_contents": contents,
                 "options": send_options(o)})
    if check(r):
        msgs = r.get("messages", [])
        if NOWAIT[0]:
            ids = [m["id"] for m in msgs]
        else:
            evs = wait_sent([m["id"] for m in msgs])
            ids = [e["message"]["id"] if e and e["@type"] == "updateMessageSendSucceeded" else m["id"]
                   for m, e in zip(msgs, evs)]
            for m, e in zip(msgs, evs):
                if e and e["@type"] == "updateMessageSendFailed":
                    out("FAILED album message %s: %s %s" % (m["id"], (e.get("error") or {}).get("code"),
                                                           (e.get("error") or {}).get("message")))
        out("album sent: ids %s" % ids)
        if ids:
            publish("message", ids[0])


PAGE = int(os.environ.get("TDCLI_PAGE", "100"))    # results asked per page by history, search and ranges (tests use less)
POLL_SPEC = {"--public": 0, "--multi": 0, "--quiz": 1, "--explanation": 1, "--period": 1, "--close": 1,
             "--revote": 0, "--silent": 0, "--protect": 0, "--shuffle": 0, "--hide-results": 0, "--members-only": 0,
             "--description": 1, "--countries": 1, "--topic": 1}


def cmd_poll(rest):
    p, o = split_opts(shlex.split(rest), POLL_SPEC)
    if len(p) < 4:
        return out("usage: poll CHAT QUESTION OPTION OPTION... [--public] [--multi] [--quiz INDEX[,INDEX]] "
                   "[--explanation TEXT] [--period SECONDS] [--close TIME] [--revote] [--shuffle] [--hide-results] "
                   "[--members-only] [--description TEXT] [--countries CC,CC] [--topic ID]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    if o.get("--quiz") is not None:
        ptype = {"@type": "inputPollTypeQuiz", "correct_option_ids": [int(x) for x in str(o["--quiz"]).split(",")],
                 "explanation": ftext(o.get("--explanation", ""))}
    else:
        ptype = {"@type": "inputPollTypeRegular"}
    send_content(chat, {"@type": "inputMessagePoll", "question": ftext(p[1]),
                        "options": [{"@type": "inputPollOption", "text": ftext(x)} for x in p[2:]],
                        "is_anonymous": not o.get("--public"), "allows_multiple_answers": bool(o.get("--multi")),
                        "allows_revoting": bool(o.get("--revote")),
                        "description": ftext(o.get("--description", "")), "media": None,
                        "members_only": bool(o.get("--members-only")), "shuffle_options": bool(o.get("--shuffle")),
                        "hide_results_until_closes": bool(o.get("--hide-results")),
                        "country_codes": o["--countries"].split(",") if o.get("--countries") else [],
                        "type": ptype, "open_period": int(o.get("--period", 0)),
                        "close_date": parse_time(o["--close"]) if o.get("--close") else 0,
                        "is_closed": False}, label="poll", options=send_options(o))


def cmd_vote(rest, retract=False):
    p = rest.split()
    if len(p) < (2 if retract else 3):
        return out("usage: retract CHAT MSGID" if retract else "usage: vote CHAT MSGID INDEX...")
    chat = resolve_chat(p[0])
    if chat is not None:
        ids = [] if retract else [int(x) for x in p[2:]]
        check(request({"@type": "setPollAnswer", "chat_id": chat, "message_id": int(p[1]), "option_ids": ids}),
              "vote retracted" if retract else "voted: %s" % ",".join(str(i) for i in ids))


def cmd_stoppoll(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: stoppoll CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "stopPoll", "chat_id": chat, "message_id": int(p[1])}), "poll stopped")


def cmd_voters(rest):
    p = rest.split()
    voff = 0
    if "--offset" in p and p.index("--offset") + 1 < len(p):
        k = p.index("--offset")
        voff = int(p[k + 1])
        del p[k:k + 2]
    if len(p) < 3:
        return out("usage: voters CHAT MSGID OPTION_INDEX [LIMIT] [--offset N]")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getPollVoters", "chat_id": chat, "message_id": int(p[1]), "option_id": int(p[2]),
                     "offset": voff, "limit": int(p[3]) if len(p) > 3 else 50})
        if check(r):
            for v in r.get("voters", []):
                vid = v.get("voter_id", {})
                out("voter %s at %s" % (user_name(vid["user_id"]) if vid.get("@type") == "messageSenderUser"
                                         else "chat %s" % vid.get("chat_id"),
                                         time.strftime("%H:%M:%S", time.localtime(v.get("date", 0)))))
            out("%d voter(s) of option %s" % (r.get("total_count", 0), p[2]))


def get_message(chat, mid):
    r = request({"@type": "getMessage", "chat_id": chat, "message_id": int(mid)})
    return r if not is_error(r) else (out("error " + err_text(r)) or None)


def poll_text(poll):
    q = poll["question"]["text"] if isinstance(poll["question"], dict) else poll["question"]
    t = poll.get("type", {}).get("@type", "")
    kind = "quiz" if t.endswith("Quiz") else "poll"
    s = "%s %r %s, %s voter(s)%s" % (kind, q, "closed" if poll.get("is_closed") else "open",
                                      poll.get("total_voter_count"),
                                      ", anonymous" if poll.get("is_anonymous") else ", public")
    opts = ["  [%d] %s: %s%s" % (i, (o["text"]["text"] if isinstance(o["text"], dict) else o["text"]),
                               o.get("voter_count"), " (chosen)" if o.get("is_chosen") else "")
            for i, o in enumerate(poll.get("options", []))]
    if t.endswith("Quiz"):
        s += ", correct %s" % poll["type"].get("correct_option_ids")
        ex = (poll["type"].get("explanation") or {}).get("text")
        if ex:
            s += ", explanation %r" % ex
    return "\n".join([s] + opts)


def cmd_pollinfo(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: pollinfo CHAT MSGID")
    chat = resolve_chat(p[0])
    m = get_message(chat, p[1]) if chat is not None else None
    if m:
        if m["content"].get("@type") != "messagePoll":
            return out("not a poll: " + text_of(m["content"]))
        out(poll_text(m["content"]["poll"]))


def cmd_editcaption(rest):
    p = rest.split(None, 2)
    if len(p) < 2:
        return out("usage: editcaption CHAT MSGID [--md|--html|--above] [TEXT]")
    chat = resolve_chat(p[0])
    if chat is not None:
        o, text = lead_opts(p[2] if len(p) > 2 else "", dict(SEND_SPEC, **{"--above": 0}))
        ft = build_text(text, o)
        if ft is None:
            return
        r = request({"@type": "editMessageCaption", "chat_id": chat, "message_id": int(p[1]), "caption": ft,
                     "show_caption_above_media": bool(o.get("--above"))})
        check(r, "caption edited: message id %s" % r.get("id"))


def cmd_editmedia(rest):
    p, o = split_opts(shlex.split(rest), MEDIA_SPEC)
    kinds = ("document", "photo", "video", "audio", "animation")
    if len(p) < 4 or p[2] not in kinds:
        return out("usage: editmedia CHAT MSGID %s PATH [CAPTION]" % "|".join(kinds))
    chat = resolve_chat(p[0])
    if chat is None:
        return
    cap = build_text(" ".join(p[4:]), o)
    content = media_content(p[2], p[3], cap, o) if cap is not None else None
    if content:
        r = request({"@type": "editMessageMedia", "chat_id": chat, "message_id": int(p[1]),
                     "input_message_content": content})
        check(r, "media edited: message id %s" % r.get("id"))


def inline_markup(items):
    """`TEXT=DATA` (callback), `TEXT=url:URL` or `TEXT=user:USER_ID` (a profile button); a `|` between items starts a new row."""
    rows, row = [], []
    for it in items:
        if it == "|":
            rows.append(row)
            row = []
            continue
        text, _, data = it.partition("=")
        if data.startswith("url:"):
            typ = {"@type": "inlineKeyboardButtonTypeUrl", "url": data[4:]}
        elif data.startswith("user:") and data[5:].isdigit():       # a button that opens a profile (row 238 (i))
            typ = {"@type": "inlineKeyboardButtonTypeUser", "user_id": int(data[5:])}
        elif data.startswith(("switch:", "switchcur:")):
            kind, _, q = data.partition(":")
            typ = {"@type": "inlineKeyboardButtonTypeSwitchInline", "query": q, "target_chat": {
                "@type": "targetChatCurrent"} if kind == "switchcur" else {
                    "@type": "targetChatChosen", "types": {
                        "@type": "targetChatTypes", "allow_user_chats": True, "allow_bot_chats": True,
                        "allow_group_chats": True, "allow_channel_chats": True}}}
        else:
            typ = {"@type": "inlineKeyboardButtonTypeCallback", "data": base64.b64encode(data.encode()).decode()}
        row.append({"@type": "inlineKeyboardButton", "text": text, "type": typ})
    if row:
        rows.append(row)
    return {"@type": "replyMarkupInlineKeyboard", "rows": rows}


def cmd_editmarkup(rest):
    p = shlex.split(rest)
    if len(p) < 2:
        return out("usage: editmarkup CHAT MSGID [TEXT=DATA | TEXT=url:URL | '|' ...]   (no buttons clears the markup)")
    chat = resolve_chat(p[0])
    if chat is not None:
        req = {"@type": "editMessageReplyMarkup", "chat_id": chat, "message_id": int(p[1])}
        if len(p) > 2:
            req["reply_markup"] = inline_markup(p[2:])
        r = request(req)
        check(r, "markup edited: message id %s" % r.get("id"))


# multiple ids -----------------------------------------------------------------------------------------------------

def history_page(chat, from_id, offset, limit):
    r = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": from_id, "offset": offset,
                 "limit": limit, "only_local": False})
    return r


def expand_ids(chat, tokens):
    """Message ids from `ID` and `A-B` tokens (a range is every message of the chat between the two ids)."""
    ids = []
    for t in tokens:
        if "-" in t[1:]:
            a, b = (int(x) for x in t.split("-", 1))
            lo, hi = min(a, b), max(a, b)
            cursor, got = hi, set()
            while True:
                r = history_page(chat, cursor, -1 if cursor == hi else 0, PAGE)
                batch = [m["id"] for m in (r.get("messages") or [])] if not is_error(r) else []
                if not batch:
                    break
                got.update(i for i in batch if lo <= i <= hi)
                if min(batch) <= lo:
                    break
                cursor = min(batch)
            ids.extend(sorted(got))
        else:
            ids.append(int(t))
    return ids


def cmd_delete(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: delete CHAT MSGID|A-B... [me]")
    me = p[-1] == "me" and len(p) > 2
    chat = resolve_chat(p[0])
    if chat is not None:
        ids = expand_ids(chat, p[1:-1] if me else p[1:])
        if not ids:
            return out("no messages to delete")
        check(request({"@type": "deleteMessages", "chat_id": chat, "message_ids": ids, "revoke": not me}), "deleted")


def cmd_forward(rest):
    p, o = split_opts(rest.split(), {"--copy": 0, "--nocaption": 0, "--silent": 0, "--protect": 0})
    if len(p) < 3:
        return out("usage: forward FROM_CHAT TO_CHAT MSGID|A-B... [--copy] [--nocaption] [--silent] [--protect]")
    src, dst = resolve_chat(p[0]), resolve_chat(p[1])
    if src is not None and dst is not None:
        ids = expand_ids(src, p[2:])
        r = request({"@type": "forwardMessages", "chat_id": dst, "from_chat_id": src, "message_ids": ids,
                     "options": send_options(o), "send_copy": bool(o.get("--copy")),
                     "remove_caption": bool(o.get("--nocaption"))})
        if check(r):
            out("forwarded: %s" % ", ".join(str(m["id"]) for m in r.get("messages", []) if m))
            sent = [m["id"] for m in r.get("messages", []) if m]
            if sent:
                publish("message", sent[0])


def cmd_deletehistory(rest, remove=True):
    p = rest.split()
    name = "deletehistory" if remove else "clearhistory"
    if not p:
        return out("usage: %s CHAT [revoke]" % name)
    chat = resolve_chat(p[0])
    if chat is not None:
        revoke = "revoke" in p[1:]
        check(request({"@type": "deleteChatHistory", "chat_id": chat, "remove_from_chat_list": remove,
                       "revoke": revoke}),
              "history %s%s" % ("deleted" if remove else "cleared", " for everyone" if revoke else ""))


def cmd_unpinall(rest):
    chat = resolve_chat(rest.strip()) if rest.strip() else None
    if chat is None:
        return out("usage: unpinall CHAT") if not rest.strip() else None
    check(request({"@type": "unpinAllChatMessages", "chat_id": chat}), "all unpinned")


def cmd_markunread(rest):
    p = rest.split()
    if not p:
        return out("usage: markunread CHAT [off]")
    chat = resolve_chat(p[0])
    if chat is not None:
        flag = not (len(p) > 1 and p[1] == "off")
        check(request({"@type": "toggleChatIsMarkedAsUnread", "chat_id": chat, "is_marked_as_unread": flag}),
              "marked unread" if flag else "mark removed")


# reactions --------------------------------------------------------------------------------------------------------

def reaction_type(s):
    if s.lstrip("-").isdigit():
        return {"@type": "reactionTypeCustomEmoji", "custom_emoji_id": s}
    return {"@type": "reactionTypeEmoji", "emoji": s}


def reaction_name(t):
    t = t or {}
    return t.get("emoji") or ("custom:%s" % t.get("custom_emoji_id") if t.get("custom_emoji_id") else t.get("@type"))


def cmd_unreact(rest):
    p = rest.split()
    if len(p) < 3:
        return out("usage: unreact CHAT MSGID EMOJI")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "removeMessageReaction", "chat_id": chat, "message_id": int(p[1]),
                       "reaction_type": reaction_type(p[2])}), "reaction removed")


def cmd_reactions(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: reactions CHAT MSGID [EMOJI] [LIMIT]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    req = {"@type": "getMessageAddedReactions", "chat_id": chat, "message_id": int(p[1]), "offset": "", "limit": 50}
    if len(p) > 2:
        req["reaction_type"] = reaction_type(p[2])
    r = request(req)
    if check(r):
        for x in r.get("reactions", []):
            s = x.get("sender_id", {})
            out("reaction %s by %s at %s" % (reaction_name(x.get("type")),
                                              user_name(s["user_id"]) if s.get("@type") == "messageSenderUser"
                                              else "chat %s" % s.get("chat_id"),
                                              time.strftime("%H:%M:%S", time.localtime(x.get("date", 0)))))
        out("%d reaction(s)" % r.get("total_count", 0))


def cmd_availablereactions(rest):
    p = rest.split()
    if not p:
        return out("usage: availablereactions CHAT [MSGID]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    if len(p) > 1:
        r = request({"@type": "getMessageAvailableReactions", "chat_id": chat, "message_id": int(p[1]),
                     "row_size": 8})
        if check(r):
            for k in ("top_reactions", "recent_reactions", "popular_reactions"):
                out("%s: %s" % (k, " ".join(reaction_name(x.get("type")) for x in r.get(k, [])) or "-"))
            out("custom emoji allowed: %s" % r.get("allow_custom_emoji"))
    else:
        c = request({"@type": "getChat", "chat_id": chat})
        if check(c):
            a = c.get("available_reactions") or {}
            t = a.get("@type", "")[len("chatAvailableReactions"):]
            out("chat reactions: %s %s (max %s per message)" % (
                t, " ".join(reaction_name(x) for x in a.get("reactions", [])), a.get("max_reaction_count")))


def cmd_defaultreaction(rest):
    e = rest.strip()
    if not e:
        return out("usage: defaultreaction EMOJI")
    check(request({"@type": "setDefaultReactionType", "reaction_type": reaction_type(e)}),
          "default reaction set to %s" % e)


# mentions, info ----------------------------------------------------------------------------------------------------

def cmd_mentions(rest):
    p = rest.split()
    if not p:
        return out("usage: mentions CHAT [--all]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    f = "mention" if "--all" in p else "unreadmention"
    msgs, total = chat_search(chat, "", FILTERS[f], None, 0, 0, 100)
    if msgs is not None:
        for m in msgs:
            show_message(m)
        out("%d %smention(s)" % (len(msgs), "" if "--all" in p else "unread "))


def cmd_readmentions(rest):
    chat = resolve_chat(rest.strip()) if rest.strip() else None
    if chat is None:
        return out("usage: readmentions CHAT") if not rest.strip() else None
    check(request({"@type": "readAllChatMentions", "chat_id": chat}), "mentions read")


def cmd_link(rest):
    p, o = split_opts(rest.split(), {"--thread": 0, "--album": 0})
    if len(p) < 2:
        return out("usage: link CHAT MSGID [--thread] [--album]")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getMessageLink", "chat_id": chat, "message_id": int(p[1]), "media_timestamp": 0,
                     "for_album": bool(o.get("--album")), "in_message_thread": bool(o.get("--thread"))})
        if check(r):
            out("link: %s%s" % (r.get("link"), " (public)" if r.get("is_public") else " (private)"))


def cmd_readdate(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: readdate CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getMessageReadDate", "chat_id": chat, "message_id": int(p[1])})
        if check(r):
            t = r.get("@type", "")[len("messageReadDate"):]
            out("read date: %s" % (time.strftime("%H:%M:%S", time.localtime(r["read_date"])) if t == "Read"
                                    else t.lower()))


def cmd_viewers(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: viewers CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getMessageViewers", "chat_id": chat, "message_id": int(p[1])})
        if check(r):
            for v in r.get("viewers", []):
                out("viewer %s at %s" % (user_name(v["user_id"]),
                                          time.strftime("%H:%M:%S", time.localtime(v.get("view_date", 0)))))
            out("%d viewer(s)" % len(r.get("viewers", [])))


def interaction_text(info):
    info = info or {}
    return "views=%s forwards=%s replies=%s reactions=%s" % (
        info.get("view_count"), info.get("forward_count"), (info.get("reply_info") or {}).get("reply_count"),
        reactions_text(info) or "-")


def cmd_views(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: views CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    check(request({"@type": "viewMessages", "chat_id": chat, "message_ids": [int(p[1])], "force_read": False,
                   "source": {"@type": "messageSourceChatHistory"}}))
    m = get_message(chat, p[1])
    if m:
        out("message %s: %s" % (m["id"], interaction_text(m.get("interaction_info"))))


def cmd_thread(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: thread CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getMessageThread", "chat_id": chat, "message_id": int(p[1])})
        if check(r):
            ri = r.get("reply_info") or {}
            publish("chat", r.get("chat_id"), False)
            publish("message", r.get("message_thread_id"))
            out("thread: chat=%s id=%s replies=%s unread=%s last_read_inbox=%s" % (
                r.get("chat_id"), r.get("message_thread_id"), ri.get("reply_count"), r.get("unread_message_count"),
                ri.get("last_read_inbox_message_id")))
            for m in reversed(r.get("messages") or []):
                show_message(m, "  ")


def cmd_replies(rest):
    p, o = split_opts(rest.split(), {"--from-id": 1, "--offset": 1})
    if len(p) < 2:
        return out("usage: replies CHAT MSGID [N] [--from-id ID] [--offset N]")
    chat = resolve_chat(p[0])
    if chat is not None:
        mid = int(p[1])
        th = request({"@type": "getMessageThread", "chat_id": chat, "message_id": mid})
        if not is_error(th):   # a channel post: the replies live in its discussion group
            chat, mid = th.get("chat_id", chat), th.get("message_thread_id", mid)
        r = request({"@type": "getMessageThreadHistory", "chat_id": chat, "message_id": mid,
                     "from_message_id": int(o.get("--from-id", 0)), "offset": int(o.get("--offset", 0)),
                     "limit": int(p[2]) if len(p) > 2 else 20})
        if check(r):
            for m in reversed(r.get("messages") or []):
                show_message(m)
            out("%d repl(ies)" % len(r.get("messages") or []))


def cmd_message(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: message CHAT MSGID [--json]")
    chat = resolve_chat(p[0])
    m = get_message(chat, p[1]) if chat is not None else None
    if m:
        show_message(m)
        bits = []
        if m.get("edit_date"):
            bits.append("edited at %s" % time.strftime("%H:%M:%S", time.localtime(m["edit_date"])))
        if (m.get("reply_to") or {}).get("message_id"):
            bits.append("reply to %s" % m["reply_to"]["message_id"])
        if m.get("forward_info"):
            bits.append("forwarded")
        if m.get("is_pinned"):
            bits.append("pinned")
        if m.get("is_outgoing") is False and m.get("self_destruct_type"):
            bits.append("self-destruct")
        if m.get("interaction_info"):
            bits.append(interaction_text(m["interaction_info"]))
        if bits:
            out("  " + ", ".join(bits))
        ft = m["content"].get("text") if m["content"].get("@type") == "messageText" else m["content"].get("caption")
        ents = (ft or {}).get("entities") or []
        if ents:
            out("  entities: " + ", ".join("%s@%s+%s%s" % (
                e["type"]["@type"][len("textEntityType"):].lower(), e["offset"], e["length"],
                "(%s)" % (e["type"].get("url") or e["type"].get("user_id") or e["type"].get("custom_emoji_id")
                          or e["type"].get("language") or "") if any(k in e["type"] for k in (
                              "url", "user_id", "custom_emoji_id", "language")) else "") for e in ents))
        if "--json" in p:
            pretty(m)


# search and history ------------------------------------------------------------------------------------------------

FILTERS = {"photo": "Photo", "video": "Video", "document": "Document", "audio": "Audio", "voice": "VoiceNote",
           "url": "Url", "pinned": "Pinned", "mention": "Mention", "unreadmention": "UnreadMention",
           "animation": "Animation", "videonote": "VideoNote", "photovideo": "PhotoAndVideo", "poll": "Poll",
           "chatphoto": "ChatPhoto", "voiceandvideonote": "VoiceAndVideoNote", "unreadreaction": "UnreadReaction"}
for _k in list(FILTERS):
    FILTERS[_k] = {"@type": "searchMessagesFilter" + FILTERS[_k]}
FILTERS["empty"] = {"@type": "searchMessagesFilterEmpty"}


def get_filter(name):
    f = FILTERS.get(name.lower())
    if f is None:
        raise ValueError("unknown filter %r (%s)" % (name, " ".join(sorted(FILTERS))))
    return f


def resolve_user(ref):
    c = resolve_chat(ref)
    return {"@type": "messageSenderUser", "user_id": c} if c is not None and c > 0 else None


def chat_search(chat, query, filt, sender, from_id, offset, total):
    """searchChatMessages over as many pages as `total` needs; returns (messages or None after an error, total_count)."""
    msgs, count = [], 0
    while len(msgs) < total:
        req = {"@type": "searchChatMessages", "chat_id": chat, "query": query, "from_message_id": from_id,
               "offset": offset, "limit": min(PAGE, total - len(msgs)), "filter": filt}
        if sender:
            req["sender_id"] = sender
        r = request(req)
        if is_error(r):
            out("error " + err_text(r))
            return None, 0
        batch = r.get("messages") or []
        count = r.get("total_count", count)
        seen = {m["id"] for m in msgs}
        msgs += [m for m in batch if m["id"] not in seen]
        nxt = r.get("next_from_message_id")
        if not batch or not nxt:
            break
        from_id, offset = nxt, 0
    return msgs, count


SEARCH_SPEC = {"--filter": 1, "--from": 1, "--from-id": 1, "--offset": 1, "--limit": 1, "--all": 0}


def cmd_search(rest):
    try:
        toks = shlex.split(rest) if rest.strip() else []
    except ValueError:   # a lone quote or a trailing backslash in the query (sweep 7: a search for it's, or for \\): split on blanks instead
        toks = rest.split()
    ref = toks[0] if toks else ""
    chat = resolve_chat(ref) if ref else None
    if chat is None:
        return out("usage: search CHAT [QUERY] [--filter F] [--from USER] [--from-id ID] [--offset N] [--limit N] "
                   "[--all]") if not ref else None
    q, o = split_opts(toks[1:], SEARCH_SPEC)
    query = " ".join(q)
    filt = get_filter(o["--filter"]) if o.get("--filter") else FILTERS["empty"]
    sender = resolve_user(o["--from"]) if o.get("--from") else None
    if o.get("--from") and sender is None:
        return
    if not query.strip() and not o.get("--filter") and not sender:
        return out("usage: search CHAT QUERY [--filter F] [--from USER] [--from-id ID] [--offset N] [--limit N] [--all]")
    total = 100000 if o.get("--all") else int(o.get("--limit", 20))
    msgs, count = chat_search(chat, query, filt, sender, int(o.get("--from-id", 0)), int(o.get("--offset", 0)), total)
    if msgs is not None:
        for m in msgs:
            show_message(m)
        out("%d match(es)%s" % (len(msgs), " (total %d)" % count if count > len(msgs) else ""))


SEARCHALL_SPEC = {"--filter": 1, "--date": 2, "--limit": 1, "--all": 0, "--type": 1}


def cmd_searchall(rest):
    q, o = split_opts(shlex.split(rest) if rest.strip() else [], SEARCHALL_SPEC)
    query = " ".join(q)
    if not query.strip() and not o.get("--filter"):
        return out("usage: searchall QUERY [--filter F] [--date FROM TO] [--type private|group|channel] "
                   "[--limit N] [--all]")
    filt = get_filter(o["--filter"]) if o.get("--filter") else FILTERS["empty"]
    mind, maxd = (parse_time(o["--date"][0]), parse_time(o["--date"][1])) if o.get("--date") else (0, 0)
    total = 100000 if o.get("--all") else int(o.get("--limit", 20))
    msgs, offset = [], ""
    while len(msgs) < total:
        req = {"@type": "searchMessages", "chat_list": {"@type": "chatListMain"}, "query": query, "offset": offset,
               "limit": min(PAGE, total - len(msgs)), "filter": filt, "min_date": mind, "max_date": maxd}
        if o.get("--type"):
            req["chat_type_filter"] = {"@type": "searchMessagesChatTypeFilter" + o["--type"].capitalize()}
        r = request(req)
        if is_error(r):
            return out("error " + err_text(r))
        batch = r.get("messages") or []
        msgs += batch
        offset = r.get("next_offset") or ""
        if not batch or not offset:
            break
    for m in msgs:
        show_message(m)
    out("%d match(es)" % len(msgs))


def cmd_count(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: count CHAT FILTER   (%s)" % " ".join(sorted(FILTERS)))
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getChatMessageCount", "chat_id": chat, "filter": get_filter(p[1]),
                     "return_local": False})
        if check(r):
            out("count: %s" % r.get("count"))


def cmd_calendar(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: calendar CHAT FILTER [FROM_MSGID]")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getChatMessageCalendar", "chat_id": chat, "filter": get_filter(p[1]),
                     "from_message_id": int(p[2]) if len(p) > 2 else 0})
        if check(r):
            for d in r.get("days", []):
                out("%s: %s message(s), first id %s" % (time.strftime("%Y-%m-%d", time.localtime(d["message"]["date"])),
                                                         d.get("total_count"), d["message"]["id"]))
            out("%d message(s) in %d day(s)" % (r.get("total_count", 0), len(r.get("days", []))))


def cmd_history(rest):
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--from-id": 1, "--offset": 1, "--all": 0})
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return
    total = 100000 if o.get("--all") else int(p[1]) if len(p) > 1 else 20
    from_id, offset, msgs, seen = int(o.get("--from-id", 0)), int(o.get("--offset", 0)), [], set()
    while len(msgs) < total:
        r = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": from_id, "offset": offset,
                     "limit": min(PAGE, total - len(msgs)), "only_local": False})
        if not check(r):
            return
        batch = [m for m in (r.get("messages") or []) if m["id"] not in seen]
        if not batch:
            break
        seen.update(m["id"] for m in batch)
        msgs += batch
        from_id, offset = min(m["id"] for m in batch), 0
    for m in reversed(msgs):
        show_message(m)
    out("%d message(s)" % len(msgs))


def cmd_pinned(rest):
    p = rest.split()
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return out("usage: pinned CHAT [N]") if not p else None
    msgs, count = chat_search(chat, "", FILTERS["pinned"], None, 0, 0, int(p[1]) if len(p) > 1 else 100)
    if msgs is not None:
        for m in msgs:
            show_message(m)
        out("%d pinned message(s)" % len(msgs))


def cmd_preview(rest):
    o, text = lead_opts(rest, {"--md": 0, "--html": 0})
    ft = build_text(text, o) if text.strip() else None
    if ft is None:
        return out("usage: preview TEXT_WITH_URL")
    r = request({"@type": "getLinkPreview", "text": ft, "link_preview_options": {"@type": "linkPreviewOptions"}})
    if check(r):
        out("preview: %s | %s | %s" % (r.get("url"), r.get("site_name") or "-", r.get("title") or "-"))


# --- phase 3: bots and inline ------------------------------------------------------------------------------------------

def b64text(data):
    """The text of base64 callback data (hex when it is not UTF-8)."""
    try:
        raw = base64.b64decode(data or "")
    except (ValueError, TypeError):
        return str(data)
    try:
        return raw.decode()
    except UnicodeDecodeError:
        return raw.hex()


def target_chat_text(t):
    k = (t or {}).get("@type", "")
    if k == "targetChatCurrent":
        return "current chat"
    if k == "targetChatInternalLink":
        return "link %s" % (t.get("link") or {}).get("@type", "")
    kinds = [n for n in ("user", "bot", "group", "channel") if (t.get("types") or {}).get("allow_%s_chats" % n)]
    return "choose a chat" + (" (%s)" % ", ".join(kinds) if kinds else "")


def button_desc(b):
    """(kind, detail) of one button of an inline or reply keyboard."""
    t = b.get("type") or {}
    k = t.get("@type", "")
    if k.startswith("inlineKeyboardButtonType"):
        k = k[len("inlineKeyboardButtonType"):]
        if k == "Callback":
            return "callback", "data=%s" % b64text(t.get("data"))
        if k == "CallbackWithPassword":
            return "callback-password", "data=%s" % b64text(t.get("data"))
        if k == "Url":
            return "url", t.get("url", "")
        if k == "LoginUrl":
            return "login-url", "%s id=%s" % (t.get("url", ""), t.get("id"))
        if k == "SwitchInline":
            return "switch-inline", "query=%r target=%s" % (t.get("query", ""), target_chat_text(t.get("target_chat")))
        if k == "WebApp":
            return "webapp", t.get("url", "")
        if k == "CopyText":
            return "copy", t.get("text", "")
        if k == "User":
            return "user", "id=%s" % t.get("user_id")
        return k.lower(), ""
    k = k[len("keyboardButtonType"):]
    detail = ""
    if k in ("RequestUsers", "RequestChat", "RequestManagedBot"):
        detail = "id=%s%s" % (t.get("id"), (" max=%s" % t["max_quantity"]) if t.get("max_quantity") else "")
    return {"Text": "text", "RequestPhoneNumber": "request-phone", "RequestLocation": "request-location",
            "RequestUsers": "request-users", "RequestChat": "request-chat", "RequestPoll": "request-poll",
            "WebApp": "webapp", "RequestManagedBot": "request-managed-bot"}.get(k, k.lower()), detail


def markup_buttons(markup):
    """[(row number, button)] of an inline or reply keyboard in reading order."""
    return [(r, b) for r, row in enumerate((markup or {}).get("rows") or []) for b in row]


def markup_lines(markup):
    k = (markup or {}).get("@type", "")
    if k == "replyMarkupRemoveKeyboard":
        return ["  keyboard removed"]
    if k == "replyMarkupForceReply":
        return ["  force reply: %s" % (markup.get("input_field_placeholder") or "")]
    if k not in ("replyMarkupInlineKeyboard", "replyMarkupShowKeyboard"):
        return []
    lines = []
    for i, (r, b) in enumerate(markup_buttons(markup)):
        kind, detail = button_desc(b)
        lines.append('  [%d] row %d %s "%s"%s' % (i, r + 1, ("button " if k == "replyMarkupShowKeyboard" else "") + kind,
                                                 b.get("text", ""), (" " + detail) if detail else ""))
    return lines


def get_button(chat, mid, idx):
    """(message, button) of an inline keyboard button; prints the problem and returns None otherwise."""
    m = get_message(chat, mid)
    if not m:
        return None
    mk = m.get("reply_markup") or {}
    if mk.get("@type") != "replyMarkupInlineKeyboard":
        return out("message %s has no inline keyboard" % mid)
    bs = markup_buttons(mk)
    try:
        i = int(idx)
    except ValueError:
        return out("bad button index: " + idx)
    if not 0 <= i < len(bs):
        return out("no button %d (the message has %d)" % (i, len(bs)))
    return m, bs[i][1]


def cmd_keyboard(rest):
    p = rest.split()
    if len(p) != 2:
        return out("usage: keyboard CHAT MSGID")
    chat = resolve_chat(p[0])
    m = get_message(chat, p[1]) if chat is not None else None
    if m:
        lines = markup_lines(m.get("reply_markup"))
        out("\n".join(lines) if lines else "message %s has no keyboard" % p[1])


def cmd_press(rest):
    o, p = None, shlex.split(rest)
    try:
        p, o = split_opts(p, {"--password": 1})
    except ValueError as e:
        return out(str(e))
    if len(p) != 3:
        return out("usage: press CHAT MSGID INDEX [--password PW]   (a callback button; see `keyboard CHAT MSGID`)")
    chat = resolve_chat(p[0])
    got = get_button(chat, p[1], p[2]) if chat is not None else None
    if not got:
        return
    m, b = got
    kind, detail = button_desc(b)
    t = b["type"]
    if kind == "callback":
        payload = {"@type": "callbackQueryPayloadData", "data": t["data"]}
    elif kind == "callback-password":
        if not o.get("--password"):
            return out("button %s needs the 2FA password: press CHAT MSGID INDEX --password PW" % p[2])
        payload = {"@type": "callbackQueryPayloadDataWithPassword", "password": o["--password"], "data": t["data"]}
    else:
        return out("button %s is a %s button, not a callback button%s" % (p[2], kind, {
            "url": " (use pressurl)", "switch-inline": " (use switchinline)"}.get(kind, "")))
    r = request({"@type": "getCallbackQueryAnswer", "chat_id": chat, "message_id": int(p[1]), "payload": payload},
                max(REQ_TIMEOUT[0], 40))
    if not check(r):
        return
    text, url = r.get("text") or "", r.get("url") or ""
    if text:
        out('answer: %s "%s"' % ("alert" if r.get("show_alert") else "toast", text))
    if url:
        out("answer: url %s" % url)
    if not text and not url:
        out("answer: (empty)")


def link_kind(url):
    r = request({"@type": "getInternalLinkType", "link": url})
    if is_error(r):
        return ""
    k = r.get("@type", "")[len("internalLinkType"):]
    extra = " ".join("%s=%s" % (f, r[f]) for f in ("bot_username", "start_parameter", "username", "chat_username",
                                                    "message_text", "draft_text") if r.get(f))
    return " (%s%s)" % (k, (" " + extra) if extra else "")


def cmd_pressurl(rest):
    p = rest.split()
    if len(p) != 3:
        return out("usage: pressurl CHAT MSGID INDEX   (a url button: prints the link and what it is)")
    chat = resolve_chat(p[0])
    got = get_button(chat, p[1], p[2]) if chat is not None else None
    if not got:
        return
    m, b = got
    kind, detail = button_desc(b)
    t = b["type"]
    if kind == "url":
        out("url: %s%s" % (t["url"], link_kind(t["url"])))
    else:
        out("button %s is a %s button, not a url button" % (p[2], kind))


def user_username(uid):
    u = request({"@type": "getUser", "user_id": uid})
    return (u.get("usernames") or {}).get("editable_username") or ""


def cmd_switchinline(rest):
    p = rest.split()
    if len(p) not in (3, 4):
        return out("usage: switchinline CHAT MSGID INDEX [TARGET_CHAT]   (prints the query; with a target it puts "
                   "`@bot query` in that chat's draft)")
    chat = resolve_chat(p[0])
    got = get_button(chat, p[1], p[2]) if chat is not None else None
    if not got:
        return
    m, b = got
    kind, detail = button_desc(b)
    if kind != "switch-inline":
        return out("button %s is a %s button, not a switch-inline button" % (p[2], kind))
    t = b["type"]
    bot = m.get("via_bot_user_id") or (m.get("sender_id") or {}).get("user_id") or 0
    uname = user_username(bot) if bot else ""
    out("switch inline: bot %s (@%s) query %r, target: %s" % (bot, uname, t.get("query", ""),
                                                             target_chat_text(t.get("target_chat"))))
    tgt = t.get("target_chat") or {}
    target = None
    if len(p) == 4:
        target = resolve_chat(p[3])
    elif tgt.get("@type") == "targetChatCurrent":
        target = chat
    if target is not None and uname:
        text = "@%s %s" % (uname, t.get("query", ""))
        r = request({"@type": "setChatDraftMessage", "chat_id": target, "message_thread_id": 0, "draft_message": {
            "@type": "draftMessage", "input_message_text": {"@type": "inputMessageText", "text": ftext(text)}}})
        check(r, "draft in chat %s: %s" % (target, text))
        publish("user", bot, False)


def result_line(i, x):
    k = x.get("@type", "")[len("inlineQueryResult"):].lower()
    if k == "article":
        label, desc = x.get("title"), x.get("description")
    elif k == "contact":
        label, desc = (x.get("contact") or {}).get("first_name"), (x.get("contact") or {}).get("phone_number")
    elif k == "location":
        label, desc = x.get("title"), "%s,%s" % ((x.get("location") or {}).get("latitude"),
                                                  (x.get("location") or {}).get("longitude"))
    elif k == "venue":
        label, desc = (x.get("venue") or {}).get("title"), (x.get("venue") or {}).get("address")
    elif k == "game":
        label, desc = (x.get("game") or {}).get("title"), x.get("short_name")
    else:
        label, desc = x.get("title") or x.get("description") or "", ""
    return '  [%d] id=%s %s "%s"%s' % (i, x.get("id"), k, label or "", (" - " + desc) if desc else "")


LAST_RESULTS = {}      # (account name, query id) -> result ids


def cmd_inline(rest):
    try:
        p, o = split_opts(shlex.split(rest), {"--offset": 1, "--location": 2})
    except ValueError as e:
        return out(str(e))
    if not p:
        return out("usage: inline BOT [CHAT] QUERY [--offset OFFSET] [--location LAT LON]")
    bot = resolve_chat(p[0])
    if bot is None:
        return
    p = p[1:]
    chat = 0
    if len(p) >= 2 and re.fullmatch(r"@\w+|\+\d+|-?\d+", p[0]):
        chat = resolve_chat(p[0])
        if chat is None:
            return
        p = p[1:]
    loc = None
    if o.get("--location"):
        loc = {"@type": "location", "latitude": float(o["--location"][0]), "longitude": float(o["--location"][1])}
    r = request({"@type": "getInlineQueryResults", "bot_user_id": bot, "chat_id": chat, "user_location": loc,
                 "query": " ".join(p), "offset": o.get("--offset", "")}, max(REQ_TIMEOUT[0], 40))
    if not check(r):
        return
    res = r.get("results") or []
    qid = r.get("inline_query_id")
    LAST_RESULTS[(cur().name, str(qid))] = [x.get("id") for x in res]
    publish("query", qid)
    publish("user", bot, False)
    out("inline query id=%s: %d result(s)%s" % (qid, len(res), (", next offset %r" % r["next_offset"])
                                                if r.get("next_offset") else ""))
    if (r.get("button") or {}).get("text"):
        bt = r["button"]["type"]
        out("  button %r %s" % (r["button"]["text"], ("start=%r" % bt.get("parameter")) if bt.get("parameter") is not None
                               else bt.get("@type", "")))
    for i, x in enumerate(res):
        out(result_line(i, x))


def cmd_sendinline(rest):
    try:
        p, o = split_opts(shlex.split(rest), {"--hide-via": 0, "--silent": 0, "--reply": 1})
    except ValueError as e:
        return out(str(e))
    if len(p) != 3:
        return out("usage: sendinline CHAT QUERYID RESULTID [--hide-via] [--silent] [--reply MSGID]   "
                   "(RESULTID may be #N, the index printed by `inline`)")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    rid = p[2]
    if rid.startswith("#"):
        ids = LAST_RESULTS.get((cur().name, p[1]), [])
        if not rid[1:].isdigit() or int(rid[1:]) >= len(ids):
            return out("no result %s in query %s" % (rid, p[1]))
        rid = ids[int(rid[1:])]
    req = {"@type": "sendInlineQueryResultMessage", "chat_id": chat, "message_thread_id": 0, "query_id": p[1],
           "result_id": rid, "hide_via_bot": bool(o.get("--hide-via")), "options": send_options(o)}
    if o.get("--reply"):
        req["reply_to"] = reply_to(o["--reply"])
    r = request(req)
    if check(r):
        report_sent("sent", r)


def cmd_start(rest):
    p = rest.split(None, 1)
    if not p:
        return out("usage: start BOT [PARAM]")
    bot = resolve_chat(p[0])
    if bot is None:
        return
    r = request({"@type": "sendBotStartMessage", "bot_user_id": bot, "chat_id": bot,
                 "parameter": p[1] if len(p) > 1 else ""})
    if check(r):
        report_sent("started", r)


def bot_info_of(ref):
    """(user id, botInfo) of a bot; prints the problem and returns None otherwise."""
    uid = resolve_chat(ref)
    if uid is None:
        return None
    r = request({"@type": "getUserFullInfo", "user_id": uid})
    if not check(r):
        return None
    if not r.get("bot_info"):
        return out("user %s is not a bot (no bot info)" % uid)
    publish("user", uid, False)
    return uid, r["bot_info"]


def cmd_commands(rest):
    if len(rest.split()) != 1:
        return out("usage: commands BOT")
    got = bot_info_of(rest.strip())
    if got:
        cmds = got[1].get("commands") or []
        for c in cmds:
            out("/%s - %s" % (c.get("command"), c.get("description")))
        out("%d command(s)" % len(cmds))


def cmd_menu(rest):
    if len(rest.split()) != 1:
        return out("usage: menu BOT   (the menu button and the commands the menu lists)")
    got = bot_info_of(rest.strip())
    if got:
        info = got[1]
        mb = info.get("menu_button")
        url = ((mb or {}).get("url") or "").replace("menu://", "", 1)     # TDLib gives a user "menu://" + the url
        if url and url not in ("default", "commands"):
            out("menu button: %r -> %s (a mini app: tdcli does not open it)" % (mb.get("text"), url))
        else:
            out("menu button: commands")
        cmds = info.get("commands") or []
        out("menu: %s" % (", ".join("/" + c.get("command") for c in cmds) if cmds else "(no commands)"))
        if info.get("short_description"):
            out("short description: " + info["short_description"])
        if info.get("description"):
            out("description: " + info["description"])


# the bot side: what a tdcli account logged in with a bot token does

def cmd_setcommands(rest):
    p = shlex.split(rest)
    cmds = []
    for it in p:
        c, sep, d = it.partition("=")
        if not sep or not c:
            return out("usage: setcommands COMMAND=DESCRIPTION...   (a bot account; no arguments clears the list)")
        cmds.append({"@type": "botCommand", "command": c.lstrip("/"), "description": d})
    check(request({"@type": "setCommands", "scope": None, "language_code": "", "commands": cmds}),
          "commands set: %d" % len(cmds))


def cmd_setmenu(rest):
    p, o = split_opts(shlex.split(rest), {"--user": 1})
    if len(p) != 2:
        return out("usage: setmenu TEXT URL   (a bot account; sets its menu button, TDLib needs a text)")
    check(request({"@type": "setMenuButton", "user_id": int(o.get("--user", 0)), "menu_button": {
        "@type": "botMenuButton", "text": p[0], "url": p[1]}}), "menu button set")


def cmd_answercb(rest):
    try:
        p, o = split_opts(shlex.split(rest), {"--alert": 0, "--url": 1, "--cache": 1})
    except ValueError as e:
        return out(str(e))
    if not p:
        return out("usage: answercb QUERYID [TEXT] [--alert] [--url URL] [--cache SECONDS]   "
                   "(a bot account; `capture Q query` keeps the id of the last callback query)")
    check(request({"@type": "answerCallbackQuery", "callback_query_id": p[0], "text": " ".join(p[1:]),
                   "show_alert": bool(o.get("--alert")), "url": o.get("--url", ""),
                   "cache_time": int(o.get("--cache", 0))}), "answered callback query")


def cmd_answerinline(rest):
    try:
        p, o = split_opts(shlex.split(rest), {"--cache": 1, "--personal": 0, "--next": 1, "--kb": 1, "--start": 2})
    except ValueError as e:
        return out(str(e))
    if len(p) < 4 or (len(p) - 1) % 3:
        return out("usage: answerinline QUERYID [--cache S] [--personal] [--next OFFSET] [--kb SPEC] "
                   "[--start TEXT PARAM] ID TITLE TEXT [ID TITLE TEXT]...   (a bot account; article results)")
    results = []
    for i in range(1, len(p), 3):
        x = {"@type": "inputInlineQueryResultArticle", "id": p[i], "url": "", "title": p[i + 1], "description": "",
             "thumbnail_url": "", "thumbnail_width": 0, "thumbnail_height": 0,
             "input_message_content": {"@type": "inputMessageText", "text": ftext(p[i + 2])}}
        if o.get("--kb"):
            x["reply_markup"] = kb_markup(o["--kb"])
        results.append(x)
    button = None
    if o.get("--start"):
        button = {"@type": "inlineQueryResultsButton", "text": o["--start"][0],
                  "type": {"@type": "inlineQueryResultsButtonTypeStartBot", "parameter": o["--start"][1]}}
    check(request({"@type": "answerInlineQuery", "inline_query_id": p[0], "is_personal": bool(o.get("--personal")),
                   "button": button, "results": results, "cache_time": int(o.get("--cache", 0)),
                   "next_offset": o.get("--next", "")}), "answered inline query with %d result(s)" % len(results))


def cmd_editinline(rest):
    try:
        o, text = lead_opts(rest, {"--kb": 1})
    except ValueError as e:
        return out(str(e))
    iid, _, text = text.partition(" ")
    if not iid or not text.strip():
        return out("usage: editinline INLINE_MESSAGE_ID [--kb SPEC] TEXT   (a bot account; the id is printed by "
                   "`~ chosen-inline` and `~ inline-callback-query`)")
    req = {"@type": "editInlineMessageText", "inline_message_id": iid,
           "input_message_content": {"@type": "inputMessageText", "text": ftext(text)}}
    if o.get("--kb"):
        req["reply_markup"] = kb_markup(o["--kb"])
    check(request(req), "inline message edited")


def kb_markup(spec):
    """`--kb 'A=data,B=data;C=url:https://x'`: buttons by comma, rows by semicolon (TEXT=DATA, TEXT=url:URL,
    TEXT=switch:QUERY, TEXT=switchcur:QUERY)."""
    items = []
    for ri, row in enumerate(spec.split(";")):
        if ri:
            items.append("|")
        items.extend(x for x in row.split(",") if x)
    return inline_markup(items)


def _fmt_callback_query(ev):
    publish("query", ev["id"], False)
    return "callback-query id=%s from=%s chat=%s msg=%s data=%s" % (
        ev["id"], ev.get("sender_user_id"), ev.get("chat_id"), ev.get("message_id"),
        b64text((ev.get("payload") or {}).get("data")))


def _fmt_inline_callback_query(ev):
    publish("query", ev["id"], False)
    publish("inline", ev.get("inline_message_id"), False)
    return "inline-callback-query id=%s from=%s inline=%s data=%s" % (
        ev["id"], ev.get("sender_user_id"), ev.get("inline_message_id"), b64text((ev.get("payload") or {}).get("data")))


def _fmt_inline_query(ev):
    publish("query", ev["id"], False)
    return "inline-query id=%s from=%s query=%r offset=%r" % (ev["id"], ev.get("sender_user_id"), ev.get("query"),
                                                              ev.get("offset"))


def _fmt_chosen_inline(ev):
    publish("inline", ev.get("inline_message_id"), False)
    return "chosen-inline from=%s query=%r result=%s inline=%s" % (
        ev.get("sender_user_id"), ev.get("query"), ev.get("result_id"), ev.get("inline_message_id"))


UPDATE_FORMATS.update({"updateNewCallbackQuery": _fmt_callback_query,
                       "updateNewInlineCallbackQuery": _fmt_inline_callback_query,
                       "updateNewInlineQuery": _fmt_inline_query,
                       "updateNewChosenInlineResult": _fmt_chosen_inline})


HELP = {
    "me": ("me", "print your own user (getMe)"),
    "contacts": ("contacts", "list contacts"),
    "contact": ("contact add +PHONE FIRST [LAST] | contact del USER_ID", "add (import) or remove a contact"),
    "chats": ("chats [N]", "list the first N chats of the main list (default 20) with unread counts"),
    "history": ("history CHAT [N] [--from-id ID] [--offset N] [--all]",
                "print the last N messages of a chat (default 20), over as many pages as needed"),
    "open": ("open CHAT", "resolve a chat reference and print its chat id"),
    "whois": ("whois QUERY", "search contacts by name"),
    "send": ("send CHAT TEXT", "send a text; waits for the delivery result (`sent: message id N`). Options go before the "
             "text: --md --html (parseTextEntities) --silent --protect --nopreview and --entity T:OFFSET:LENGTH[:ARG] "
             "(repeatable; T is bold italic underline strike spoiler code pre quote expandable mention hashtag url email "
             "textlink(ARG url) mentionname(ARG user id) customemoji(ARG id))"),
    "reply": ("reply CHAT MSGID [options as send] TEXT", "send a text as a reply"),
    "edit": ("edit CHAT MSGID [--md|--html|--nopreview] TEXT", "edit a text message"),
    "delete": ("delete CHAT MSGID|A-B... [me]", "delete messages for everyone (or only for me); A-B is every message "
               "of the chat between the two ids"),
    "forward": ("forward FROM_CHAT TO_CHAT MSGID|A-B... [--copy] [--nocaption] [--silent] [--protect]",
                "forward messages (--copy sends copies, --nocaption drops captions)"),
    "read": ("read CHAT [MSGID]", "mark a message (default: the last 50 incoming) as read"),
    "typing": ("typing CHAT", "send the typing action"),
    "draft": ("draft CHAT [TEXT]", "set the draft of a chat (no text clears it)"),
    "react": ("react CHAT MSGID EMOJI", "add a reaction"),
    "pin": ("pin CHAT MSGID", "pin a message"),
    "unpin": ("unpin CHAT MSGID", "unpin a message"),
    "mute": ("mute CHAT [SECONDS|off]", "mute a chat (default one day) or unmute it"),
    "search": ("search CHAT [QUERY] [--filter F] [--from USER] [--from-id ID] [--offset N] [--limit N] [--all]",
               "search messages of one chat; F is photo video document audio voice url pinned mention animation "
               "videonote poll photovideo; --limit/--all page through the results"),
    "searchall": ("searchall QUERY [--filter F] [--date FROM TO] [--type private|group|channel] [--limit N] [--all]",
                  "search messages in all chats"),
    "count": ("count CHAT FILTER", "number of messages of a filter in a chat"),
    "calendar": ("calendar CHAT FILTER [FROM_MSGID]", "days with messages of a filter"),
    "sendfile": ("sendfile CHAT PATH [CAPTION] [--silent --protect --md --html --entity E]",
                 "send a document"),
    "sendvideo": ("sendvideo CHAT PATH [CAPTION] [--duration S] [--size WxH] [--spoiler] [--above] [send options]",
                  "send a video (duration and size read from an MP4 header unless given)"),
    "sendaudio": ("sendaudio CHAT PATH [CAPTION] [--title T] [--performer P] [--duration S]", "send an audio file"),
    "sendanimation": ("sendanimation CHAT PATH [CAPTION] [--duration S] [--size WxH] [--spoiler]", "send a GIF or animation"),
    "sendvideonote": ("sendvideonote CHAT PATH [--duration S] [--size WxH]", "send a round video"),
    "sendsticker": ("sendsticker CHAT PATH.webp [--emoji E]", "send a sticker from a WebP file"),
    "sendlocation": ("sendlocation CHAT LAT LON [--live SECONDS] [--heading DEG] [--proximity M] [--accuracy M]",
                     "send a location, or a live location with --live"),
    "editlive": ("editlive CHAT MSGID LAT LON [--heading DEG] [--proximity M]", "move a live location"),
    "stoplive": ("stoplive CHAT MSGID", "stop a live location"),
    "sendvenue": ("sendvenue CHAT LAT LON TITLE ADDRESS", "send a venue"),
    "sendcontact": ("sendcontact CHAT +PHONE FIRST [LAST]", "send a contact card"),
    "senddice": ("senddice CHAT [EMOJI]", "send a dice (default the die)"),
    "editcaption": ("editcaption CHAT MSGID [--md|--html|--above] [TEXT]", "edit the caption of a media message"),
    "editmedia": ("editmedia CHAT MSGID document|photo|video|audio|animation PATH [CAPTION]", "replace the media of a message"),
    "keyboard": ("keyboard CHAT MSGID", "print the buttons of a message with an index: `[0] row 1 callback \"Count\" data=count`"
                 " (the same lines follow a message that arrives or is shown with buttons)"),
    "press": ("press CHAT MSGID INDEX [--password PW]", "press a callback button (getCallbackQueryAnswer, waits up to 40 s): "
              "prints `answer: toast \"..\"`, `answer: alert \"..\"`, `answer: url ..` or `answer: (empty)`"),
    "pressurl": ("pressurl CHAT MSGID INDEX", "a url button: print the link and what TDLib makes of it"),
    "switchinline": ("switchinline CHAT MSGID INDEX [TARGET_CHAT]", "a switch-inline button: print the bot and query, and "
                     "put `@bot query` in the draft of the target chat (the current chat for a current-chat button)"),
    "inline": ("inline BOT [CHAT] QUERY [--offset OFF] [--location LAT LON]", "ask a bot for inline results "
               "(getInlineQueryResults): `inline query id=N: K result(s)` then `[i] id=RESULT kind \"title\"`; CHAT (@name, +phone, "
               "number) is the chat the query is made from; `> NAME` keeps the query id"),
    "sendinline": ("sendinline CHAT QUERYID RESULTID [--hide-via] [--silent] [--reply MSGID]", "send one inline result "
                   "(RESULTID or #INDEX of the last `inline`) into a chat; prints `sent: message id N`"),
    "start": ("start BOT [PARAM]", "start a bot (sendBotStartMessage), with an optional deep-link parameter"),
    "commands": ("commands BOT", "print the bot's command list (`/cmd - description`)"),
    "menu": ("menu BOT", "print the bot's menu button, command menu and descriptions"),
    "setcommands": ("setcommands COMMAND=DESCRIPTION...", "bot account: set the bot's command list (none clears it)"),
    "setmenu": ("setmenu TEXT URL [--user USER_ID]", "bot account: set the menu button"),
    "answercb": ("answercb QUERYID [TEXT] [--alert] [--url URL] [--cache S]", "bot account: answer a callback query "
                 "(`capture Q query` after `~ callback-query id=..`)"),
    "answerinline": ("answerinline QUERYID [--cache S] [--personal] [--next OFF] [--kb SPEC] [--start TEXT PARAM] ID TITLE TEXT...",
                     "bot account: answer an inline query with article results (one ID TITLE TEXT triple each)"),
    "editinline": ("editinline INLINE_MESSAGE_ID [--kb SPEC] TEXT", "bot account: edit a message sent through the bot's "
                   "inline results"),
    "editmarkup": ("editmarkup CHAT MSGID [TEXT=DATA | TEXT=url:URL | '|']...", "set or clear the inline keyboard of a message"),
    "deletehistory": ("deletehistory CHAT [revoke]", "delete the history and remove the chat from the list"),
    "clearhistory": ("clearhistory CHAT [revoke]", "delete the history, keep the chat"),
    "unpinall": ("unpinall CHAT", "unpin every message of a chat"),
    "pinned": ("pinned CHAT [N]", "list the pinned messages of a chat"),
    "markunread": ("markunread CHAT [off]", "mark a chat as unread (or remove the mark)"),
    "unreact": ("unreact CHAT MSGID EMOJI", "remove your reaction"),
    "reactions": ("reactions CHAT MSGID [EMOJI]", "who reacted to a message"),
    "availablereactions": ("availablereactions CHAT [MSGID]", "reactions a chat (or a message) allows"),
    "defaultreaction": ("defaultreaction EMOJI", "set your default (quick) reaction"),
    "mentions": ("mentions CHAT [--all]", "list unread mentions of you (all mentions with --all)"),
    "readmentions": ("readmentions CHAT", "mark every mention of a chat as read"),
    "link": ("link CHAT MSGID [--thread] [--album]", "the t.me link of a message (channels and supergroups)"),
    "readdate": ("readdate CHAT MSGID", "when the other user read your message"),
    "viewers": ("viewers CHAT MSGID", "who viewed a message of a small group"),
    "views": ("views CHAT MSGID", "mark a message viewed and print its views, forwards, replies and reactions"),
    "thread": ("thread CHAT MSGID", "the comment thread of a channel post or a message with replies"),
    "replies": ("replies CHAT MSGID [N] [--from-id ID] [--offset N]", "the replies in a thread"),
    "message": ("message CHAT MSGID [--json]", "show one message with its edit, reply, forward and interaction data"),
    "preview": ("preview TEXT_WITH_URL", "the link preview of a text"),
    "vote": ("vote CHAT MSGID INDEX...", "vote in a poll (option indexes from 0)"),
    "retract": ("retract CHAT MSGID", "take your vote back"),
    "stoppoll": ("stoppoll CHAT MSGID", "close a poll"),
    "voters": ("voters CHAT MSGID INDEX [LIMIT]", "who voted for an option of a public poll"),
    "pollinfo": ("pollinfo CHAT MSGID", "options and counts of a poll"),
    "sendphoto": ("sendphoto CHAT PATH [CAPTION]", "send a photo"),
    "sendvoice": ("sendvoice CHAT PATH [SECONDS]", "send a voice note"),
    "download": ("download FILE_ID", "download a file and print its path"),
    "block": ("block USER_ID", "block a user"),
    "unblock": ("unblock USER_ID", "unblock a user"),
    "blocked": ("blocked", "list blocked senders"),
    "group": ("group new TITLE USER_ID... | add CHAT USER | kick CHAT USER | leave CHAT | rename CHAT TITLE",
              "basic groups"),
    "channel": ("channel new TITLE [DESC] | join | joinlink | checklink | username | photo | slow | invite | links | "
                "requests | approve | decline | ban | unban | restrict | promote | demote | transfer | members | log | info | "
                "hidemembers | find | delete | revoke | editlink | deletelink | forum ...",
                "channels and supergroups; `channel` alone lists the arguments"),
    "supergroup": ("supergroup new TITLE [DESCRIPTION]", "create a supergroup"),
    "album": ("album CHAT PATH PATH... [--caption TEXT | --captions 'A|B|C'] [--silent] [--protect] [--spoiler]",
              "send 2 to 10 photos, videos, audio files or documents as an album (kind by extension; "
              "default captions `album N`; --caption puts one caption on the first item)"),
    "poll": ("poll CHAT QUESTION OPTION OPTION... [--public] [--multi] [--quiz INDEX[,INDEX]] [--explanation TEXT] "
             "[--period SECONDS] [--close TIME] [--revote]", "send a poll or, with --quiz, a quiz with the correct option"),
    "setname": ("setname FIRST [LAST]", "change your name"),
    "setbio": ("setbio TEXT", "change your bio"),
    "setusername": ("setusername NAME", "change your username"),
    "setphoto": ("setphoto PATH", "set your profile photo"),
    "photos": ("photos [USER_ID]", "list profile photos"),
    "delphoto": ("delphoto ID", "delete a profile photo"),
    "privacy": ("privacy status|photo|phone|invites|forwards|findbyphone|calls|bio|birthdate [all|contacts|nobody]",
                "show or set a privacy rule"),
    "topchats": ("topchats", "list the top chats"),
    "chatphoto": ("chatphoto CHAT PATH", "set the photo of a chat"),
    "password": ("password set NEW [HINT] | change OLD NEW | remove OLD", "two-step verification"),
    "sessions": ("sessions", "list active sessions"),
    "terminate": ("terminate SESSION_ID", "end a session"),
    "logout": ("logout", "log out"),
    "online": ("online on|off", "report online status"),
    "call": ("call TYPE {json}", "send any TDLib request; a line starting with { is sent as raw JSON"),
    "probe": ("probe [write]", "run a set of read (and with write: write) calls and list which the server serves"),
    "watch": ("watch on|off", "print the JSON of selected updates (replaces the one-line form for those types)"),
    "raw": ("raw on|off", "print every update as JSON"),
    "updates": ("updates on|off|more|only TYPE...", "which updates print as one line (`updates` lists the types); `more` adds the chat-setting lines that arrive with every chat (chat-reactions, chat-permissions, unread counts, ...)"),
    "timeout": ("timeout [SECONDS]", "show or set the request timeout (also --timeout)"),
    "nowait": ("nowait on|off", "sends print (pending) at once instead of waiting for the delivery result"),
    "sleep": ("sleep SECONDS", "pause"),
    "echo": ("echo TEXT", "print a line"),
    "wait": ("wait TEXT [SECONDS]", "block until a line containing TEXT is printed (default 20 s); matches lines "
             "printed since the last successful wait; a timeout fails the script (exit 1)"),
    "waitfor": ("waitfor TYPE [SECONDS]", "block until an update of that type arrives (updateNewMessage, "
                "NewMessage and newmessage are the same); a timeout fails the script"),
    "flush": ("flush", "discard what `wait` and `waitfor` have not matched yet"),
    "expect": ("expect [-t SECONDS] [not|re] TEXT", "check the last command's output (and later lines) of this "
               "account; with -t re-check until it holds; a failure makes the exit status 1"),
    "set": ("set NAME VALUE", "set a variable; $NAME or ${NAME} expands in later lines, $$ is a dollar sign"),
    "vars": ("vars", "list the variables"),
    "capture": ("capture NAME [message|chat|user|file|query|inline] | capture NAME re REGEX", "keep the most recent id of that kind (default message) "
                "of this account; `COMMAND ... > NAME` keeps the id the command produced"),
    "account": ("account NAME PHONE [--first F] [--last L] [--code C] [--password P] [--email ADDR] [--manual] | "
                "account NAME --bot-token TOKEN",
                "log in another account in this process (directory DIR/account-NAME); --manual, or PHONE `-`, stops at "
                "every login step for `as NAME auth ...`"),
    "accounts": ("accounts", "list the accounts"),
    "as": ("as NAME COMMAND...", "run one command as another account (`as B wait hello`, `as B expect ...`)"),
    "help": ("help [COMMAND|all]", "this help; `help all` prints the full header"),
    "quit": ("quit", "leave (exit status 1 if an expect or wait failed)"),
}


def cmd_help(rest):
    w = rest.strip()
    if w == "all":
        return out(__doc__)
    if not w:
        out("commands: " + " ".join(sorted(HELP)))
        return out("help COMMAND for one command, help all for the full header")
    h = HELP.get(w)
    if h:
        out("%s\n  %s" % h)
    else:
        out("no help for %r (help lists the commands)" % w)


# --- phase 4: chats and groups ---------------------------------------------------------------------------------------

def yes(s):
    return str(s).lower() in ("on", "true", "yes", "1")


def chat_of(chat):
    return request({"@type": "getChat", "chat_id": chat})


def chat_kind(chat):
    """(kind, type object) of a chat: private, basic, super (a supergroup or channel), secret, or None after an error."""
    c = chat_of(chat)
    if is_error(c):
        out("error " + err_text(c))
        return None, None
    t = c.get("type", {})
    k = {"chatTypePrivate": "private", "chatTypeBasicGroup": "basic", "chatTypeSupergroup": "super",
         "chatTypeSecret": "secret"}.get(t.get("@type"))
    return k, t


def date_text(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)) if ts else "never"


def fmt_ft(ft):
    return ft.get("text", "") if isinstance(ft, dict) else str(ft or "")


def compact(d, skip=()):
    """`key=value` pairs of the true or non-empty scalar fields of a TDLib object."""
    parts = []
    for k, v in d.items():
        if k.startswith("@") or k in skip or v in (0, False, "", "0", 0.0, None, []) or isinstance(v, (dict, list)):
            continue
        parts.append("%s=%s" % (k, v))
    return " ".join(parts)


def cmd_info(rest):
    p = shlex.split(rest)
    if not p:
        return out("usage: info CHAT")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    c = chat_of(chat)
    if not check(c):
        return
    t = c.get("type", {})
    ty = t.get("@type", "")[len("chatType"):].lower()
    out("chat %s  type=%s  title=%r" % (chat, ty, c.get("title")))
    out("unread=%s mentions=%s muted=%ss auto-delete=%ss" % (
        c.get("unread_count"), c.get("unread_mention_count"),
        (c.get("notification_settings") or {}).get("mute_for"), c.get("message_auto_delete_time", 0)))
    if t.get("@type") == "chatTypePrivate":
        uid = t["user_id"]
        u = request({"@type": "getUser", "user_id": uid})
        f = request({"@type": "getUserFullInfo", "user_id": uid})
        if check(u):
            names = [x.get("username") if isinstance(x, dict) else x for x in (u.get("usernames") or {}).get("active_usernames", [])]
            out("user %s  name=%r  username=%s  phone=%s  type=%s  contact=%s  status=%s" % (
                uid, ("%s %s" % (u.get("first_name"), u.get("last_name"))).strip(), ",".join(names) or "-",
                u.get("phone_number") or "-", u.get("type", {}).get("@type", "")[len("userType"):].lower(),
                u.get("is_contact"), user_status_text(u.get("status", {})) or "-"))
        if check(f):
            out("bio=%r  common-groups=%s  blocked=%s  can-be-called=%s  private-forwards=%s" % (
                fmt_ft(f.get("bio")), f.get("group_in_common_count", 0), bool(f.get("block_list")),
                f.get("can_be_called"), f.get("has_private_forwards")))
            if f.get("birthdate"):
                out("birthdate=%s" % compact(f["birthdate"]))
            bi = f.get("bot_info")
            if bi:
                out("bot: description=%r  commands=%s" % (bi.get("description"), len(bi.get("commands", []))))
    elif t.get("@type") == "chatTypeBasicGroup":
        g = request({"@type": "getBasicGroup", "basic_group_id": t["basic_group_id"]})
        f = request({"@type": "getBasicGroupFullInfo", "basic_group_id": t["basic_group_id"]})
        if check(g):
            out("basic group %s  members=%s  active=%s  status=%s  upgraded-to=%s" % (
                t["basic_group_id"], g.get("member_count"), g.get("is_active"),
                g.get("status", {}).get("@type", "")[len("chatMemberStatus"):], g.get("upgraded_to_supergroup_id")))
        if check(f):
            out("creator=%s %s  description=%r  invite-link=%s" % (
                f.get("creator_user_id"), user_name(f["creator_user_id"]) if f.get("creator_user_id") else "",
                f.get("description"), (f.get("invite_link") or {}).get("invite_link", "-")))
            out("members: " + ", ".join("%s(%s)" % (user_name(m["member_id"]["user_id"]) if m["member_id"].get("user_id") else
                                                    m["member_id"].get("chat_id"),
                                                    m["status"]["@type"][len("chatMemberStatus"):].lower())
                                        for m in f.get("members", [])))
    elif t.get("@type") == "chatTypeSupergroup":
        sg = t["supergroup_id"]
        g = request({"@type": "getSupergroup", "supergroup_id": sg})
        f = request({"@type": "getSupergroupFullInfo", "supergroup_id": sg})
        if check(g):
            un = [x.get("username") if isinstance(x, dict) else x for x in (g.get("usernames") or {}).get("active_usernames", [])]
            out("%s %s  username=%s  members=%s  status=%s  forum=%s  join-requests=%s" % (
                "channel" if g.get("is_channel") else "supergroup", sg, ",".join(un) or "-", g.get("member_count"),
                g.get("status", {}).get("@type", "")[len("chatMemberStatus"):], g.get("is_forum"),
                g.get("join_by_request")))
        if check(f):
            out("description=%r  administrators=%s restricted=%s banned=%s  slow-mode=%ss  linked-chat=%s  hidden-members=%s" % (
                f.get("description"), f.get("administrator_count"), f.get("restricted_count"), f.get("banned_count"),
                f.get("slow_mode_delay"), f.get("linked_chat_id"), f.get("has_hidden_members")))
            out("invite-link=%s  can-get-members=%s  can-get-statistics=%s" % (
                (f.get("invite_link") or {}).get("invite_link", "-"), f.get("can_get_members"),
                f.get("can_get_statistics")))
    if c.get("permissions") and t.get("@type") != "chatTypePrivate":
        out("permissions: " + " ".join(k[4:] for k, v in c["permissions"].items() if k.startswith("can_") and v) +
            "  (denied: " + " ".join(k[4:] for k, v in c["permissions"].items() if k.startswith("can_") and not v) + ")")


STATUS_NAME = lambda s: s["@type"][len("chatMemberStatus"):].lower()


def member_line(m):
    mid = m["member_id"]
    uid = mid.get("user_id", mid.get("chat_id"))
    st = m["status"]
    extra = "  tag=%r" % m["tag"] if m.get("tag") else ""
    if st["@type"] in ("chatMemberStatusBanned", "chatMemberStatusRestricted"):
        until = st.get("banned_until_date", st.get("restricted_until_date", 0))
        extra = "  until=%s" % (date_text(until) if until else "forever")
    return "%s  %s  %s%s" % (uid, user_name(uid) if mid.get("user_id") else "chat", STATUS_NAME(st), extra)


def list_members(chat, kind="recent", limit=200, offset=0):
    k, t = chat_kind(chat)
    if k is None:
        return
    if k == "private":
        return out("not a group, supergroup or channel")
    if k == "basic":
        f = request({"@type": "getBasicGroupFullInfo", "basic_group_id": t["basic_group_id"]})
        if not check(f):
            return
        ms = f.get("members", [])
        if kind == "admins":
            ms = [m for m in ms if m["status"]["@type"] in ("chatMemberStatusAdministrator", "chatMemberStatusCreator")]
        elif kind == "banned" or kind == "restricted":
            ms = [m for m in ms if STATUS_NAME(m["status"]) == kind]
        elif kind.startswith("search:"):
            q = kind[7:].lower()
            ms = [m for m in ms if m["member_id"].get("user_id") and q in user_name(m["member_id"]["user_id"]).lower()]
        for m in ms:
            publish("user", m["member_id"].get("user_id"), False)
            out(member_line(m))
        return out("%d member(s)" % len(ms))
    name = kind.split(":")[0]
    flt = {"@type": {"admins": "supergroupMembersFilterAdministrators", "banned": "supergroupMembersFilterBanned",
                     "restricted": "supergroupMembersFilterRestricted", "bots": "supergroupMembersFilterBots",
                     "recent": "supergroupMembersFilterRecent", "contacts": "supergroupMembersFilterContacts"}.get(
        name, "supergroupMembersFilterSearch")}
    if flt["@type"] in ("supergroupMembersFilterSearch", "supergroupMembersFilterBanned",
                        "supergroupMembersFilterRestricted", "supergroupMembersFilterContacts"):
        flt["query"] = kind.partition(":")[2]
    r = request({"@type": "getSupergroupMembers", "supergroup_id": t["supergroup_id"], "filter": flt, "offset": offset,
                 "limit": limit})
    if check(r):
        for m in r.get("members", []):
            out(member_line(m))
        out("%d of %s member(s)" % (len(r.get("members", [])), r.get("total_count")))


def cmd_members(rest):
    p, o = split_opts(shlex.split(rest), {"--offset": 1, "--limit": 1})
    if not p:
        return out("usage: members CHAT [recent|admins|banned|restricted|bots|contacts|search:QUERY] [--offset N] [--limit N]")
    chat = resolve_chat(p[0])
    if chat is not None:
        list_members(chat, p[1] if len(p) > 1 else "recent", int(o.get("--limit", 200)), int(o.get("--offset", 0)))


def cmd_member(rest):
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: member CHAT USER_ID   (the status, rights or restrictions of one member)")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    m = request({"@type": "getChatMember", "chat_id": chat, "member_id": sender_of(p[1])})
    if not check(m):
        return
    out(member_line(m))
    st = m["status"]
    if st["@type"] == "chatMemberStatusAdministrator":
        out("rights: " + " ".join(k[4:] if k.startswith("can_") else k for k, v in st.get("rights", {}).items()
                                  if v is True and k != "@type"))
        out("can-be-edited=%s tag=%r" % (st.get("can_be_edited"), m.get("tag")))
    elif st["@type"] == "chatMemberStatusRestricted":
        out("permissions: " + perms_text(st["permissions"]))
        out("is-member=%s" % st.get("is_member"))


def cmd_admins(rest):
    p = shlex.split(rest)
    if len(p) != 1:
        return out("usage: admins CHAT")
    chat = resolve_chat(p[0])
    if chat is not None:
        list_members(chat, "admins")


PERM_ALIASES = {"send": "can_send_basic_messages", "messages": "can_send_basic_messages", "text": "can_send_basic_messages",
                "audios": "can_send_audios", "documents": "can_send_documents", "photos": "can_send_photos",
                "videos": "can_send_videos", "videonotes": "can_send_video_notes", "voicenotes": "can_send_voice_notes",
                "polls": "can_send_polls", "other": "can_send_other_messages", "stickers": "can_send_other_messages",
                "links": "can_add_link_previews", "previews": "can_add_link_previews", "reactions": "can_react_to_messages",
                "info": "can_change_info", "invite": "can_invite_users", "pin": "can_pin_messages",
                "topics": "can_create_topics", "tag": "can_edit_tag"}


def perm_key(name, keys):
    n = name.lower()
    if n in keys:
        return n
    if "can_" + n in keys:
        return "can_" + n
    a = PERM_ALIASES.get(n)
    if a in keys:
        return a
    cands = [k for k in keys if k.endswith(n)]
    return cands[0] if len(cands) == 1 else None


def apply_flags(perms, flags, what="permission"):
    """Apply `name=on|off` tokens to a copy of the TDLib object `perms`; returns it, or None after an error."""
    perms = dict(perms)
    keys = [k for k in perms if k.startswith("can_")]
    for fl in flags:
        name, _, val = fl.partition("=")
        k = perm_key(name, keys)
        if k is None or (val and val not in ("on", "off", "true", "false", "yes", "no", "1", "0")):
            out("bad %s %r (names: %s; value on|off)" % (what, fl, " ".join(k[4:] for k in keys)))
            return None
        perms[k] = yes(val) if val else True
    return perms


def perms_text(perms):
    return "  ".join("%s=%s" % (k[4:], "on" if v else "off") for k, v in perms.items() if k.startswith("can_"))


def cmd_permissions(rest):
    p = shlex.split(rest)
    if not p:
        return out("usage: permissions CHAT [FLAG=on|off]...   (flags: send photos videos audios documents videonotes "
                   "voicenotes polls other links reactions info invite pin topics, or the TDLib can_* names)")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    c = chat_of(chat)
    if not check(c):
        return
    perms = c.get("permissions") or {}
    if len(p) > 1:
        new = apply_flags(perms, p[1:])
        if new is None:
            return
        if not check(request({"@type": "setChatPermissions", "chat_id": chat, "permissions": new}), "permissions set"):
            return
        perms = new
    out("permissions: " + perms_text(perms))


def cmd_describe(rest):
    ref, _, text = rest.strip().partition(" ")
    if not ref or not text.strip():
        return out("usage: describe CHAT TEXT   (TEXT `-` clears the description)")
    chat = resolve_chat(ref)
    if chat is not None:
        text = "" if text.strip() == "-" else text.strip()
        check(request({"@type": "setChatDescription", "chat_id": chat, "description": text}),
              "description set" if text else "description cleared")


def cmd_delchatphoto(rest):
    p = shlex.split(rest)
    if len(p) != 1:
        return out("usage: delchatphoto CHAT")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "setChatPhoto", "chat_id": chat, "photo": None}), "chat photo deleted")


def cmd_autodelete(rest):
    p = shlex.split(rest)
    if len(p) != 2 or not (p[1] == "off" or p[1].isdigit()):
        return out("usage: autodelete CHAT SECONDS|off   (a group takes 86400, 604800 or 2678400; a private chat 604800)")
    chat = resolve_chat(p[0])
    if chat is not None:
        secs = 0 if p[1] == "off" else int(p[1])
        check(request({"@type": "setChatMessageAutoDeleteTime", "chat_id": chat, "message_auto_delete_time": secs}),
              "auto-delete %s" % ("%d s" % secs if secs else "off"))


def cmd_opencontent(rest):
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: opencontent CHAT MSGID   (opens a view-once or timed message; its timer starts)")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "openMessageContent", "chat_id": chat, "message_id": int(p[1])}), "opened")


def self_destruct(spec):
    """`--ttl SECONDS|once` -> messageSelfDestructType."""
    if spec == "once":
        return {"@type": "messageSelfDestructTypeImmediately"}
    return {"@type": "messageSelfDestructTypeTimer", "self_destruct_time": int(spec)}


# -- chat list

def chat_list_arg(name):
    return {"@type": "chatListArchive"} if name == "archive" else {"@type": "chatListMain"}


def cmd_archive(rest, archive=True):
    p = shlex.split(rest)
    if len(p) != 1:
        return out("usage: %s CHAT" % ("archive" if archive else "unarchive"))
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "addChatToList", "chat_id": chat,
                       "chat_list": chat_list_arg("archive" if archive else "main")}),
              "archived" if archive else "unarchived")


def cmd_pinchat(rest, pin=True):
    p = shlex.split(rest)
    if not p or len(p) > 2 or (len(p) == 2 and p[1] not in ("archive", "main")):
        return out("usage: %s CHAT [main|archive]" % ("pinchat" if pin else "unpinchat"))
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "toggleChatIsPinned", "chat_list": chat_list_arg(p[1] if len(p) > 1 else "main"),
                       "chat_id": chat, "is_pinned": pin}), "chat pinned" if pin else "chat unpinned")


def cmd_markread(rest):
    p = shlex.split(rest)
    if len(p) != 1:
        return out("usage: markread CHAT|all   (reads the chat and clears its unread mark; all reads the main list)")
    if p[0] == "all":
        check(request({"@type": "readChatList", "chat_list": {"@type": "chatListMain"}}), "all chats read")
        return
    chat = resolve_chat(p[0])
    if chat is None:
        return
    c = chat_of(chat)
    if not check(c):
        return
    if c.get("is_marked_as_unread"):
        if not check(request({"@type": "toggleChatIsMarkedAsUnread", "chat_id": chat, "is_marked_as_unread": False})):
            return
    lm = c.get("last_message")
    if lm and c.get("unread_count"):
        r = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": 0, "offset": 0,
                     "limit": max(50, c["unread_count"]), "only_local": False})
        ids = [m["id"] for m in r.get("messages", []) if not m.get("is_outgoing")]
        if ids and not check(request({"@type": "viewMessages", "chat_id": chat, "message_ids": ids,
                                      "source": {"@type": "messageSourceChatHistory"}, "force_read": True})):
            return
    out("marked read")


def folder_list():
    return cur().folders


def folder_summary(f):
    r = request({"@type": "getChatFolder", "chat_folder_id": f["id"]})
    name = fmt_ft(f["name"].get("text") if isinstance(f.get("name"), dict) else f.get("name"))
    if is_error(r):
        return "%s  %r" % (f["id"], name)
    flags = [k[len("include_"):] for k in r if k.startswith("include_") and r[k]] + \
            ["no-" + k[len("exclude_"):] for k in r if k.startswith("exclude_") and r[k]]
    return "%s  %r  icon=%s  chats=%d pinned=%d excluded=%d  %s" % (
        f["id"], name, (f.get("icon") or {}).get("name", "-"),
        len(r.get("included_chat_ids", [])) + len(r.get("pinned_chat_ids", [])),
        len(r.get("pinned_chat_ids", [])), len(r.get("excluded_chat_ids", [])), " ".join(flags))


FOLDER_SPEC = {"--name": 1, "--icon": 1, "--add": 1, "--remove": 1, "--pin": 1, "--exclude": 1, "--groups": 0,
               "--channels": 0, "--bots": 0, "--contacts": 0, "--noncontacts": 0, "--nomuted": 0, "--noread": 0,
               "--noarchived": 0}
FOLDER_REPEAT = ("--add", "--remove", "--pin", "--exclude")
FOLDER_FLAGS = {"--groups": "include_groups", "--channels": "include_channels", "--bots": "include_bots",
                "--contacts": "include_contacts", "--noncontacts": "include_non_contacts",
                "--nomuted": "exclude_muted", "--noread": "exclude_read", "--noarchived": "exclude_archived"}


def folder_apply(folder, o):
    folder = dict(folder)
    for flag, key in FOLDER_FLAGS.items():
        if o.get(flag):
            folder[key] = True
    for key, opt in (("included_chat_ids", "--add"), ("pinned_chat_ids", "--pin"), ("excluded_chat_ids", "--exclude")):
        for ref in o.get(opt, []):
            c = resolve_chat(ref)
            if c is None:
                return None
            folder[key] = list(folder.get(key, [])) + [c]
    for ref in o.get("--remove", []):
        c = resolve_chat(ref)
        if c is None:
            return None
        for key in ("included_chat_ids", "pinned_chat_ids", "excluded_chat_ids"):
            folder[key] = [x for x in folder.get(key, []) if x != c]
    if o.get("--name"):
        folder["name"] = {"@type": "chatFolderName", "text": ftext(o["--name"]), "animate_custom_emoji": False}
    if o.get("--icon"):
        folder["icon"] = {"@type": "chatFolderIcon", "name": o["--icon"]}
    # a pinned chat is also an included one
    folder["included_chat_ids"] = list(dict.fromkeys(folder.get("included_chat_ids", [])))
    return folder


def cmd_folder(rest):
    usage = ("usage: folder new NAME [--add CHAT]... [--pin CHAT]... [--exclude CHAT]... [--icon NAME] [--groups] "
             "[--channels] [--bots] [--contacts] [--noncontacts] [--nomuted] [--noread] [--noarchived] | "
             "edit ID [--name N] [--add|--remove|--pin|--exclude CHAT]... [flags] | del ID | list | reorder ID...")
    try:
        p, o = split_opts(shlex.split(rest), FOLDER_SPEC, repeat=FOLDER_REPEAT)
    except ValueError as e:
        return out("error: %s" % e)
    if not p:
        return out(usage)
    sub = p[0]
    if sub == "list":
        fs = folder_list()
        for f in fs:
            out(folder_summary(f))
        out("%d folder(s)" % len(fs))
    elif sub == "new" and len(p) >= 2:
        base = {"@type": "chatFolder", "name": None, "icon": None, "color_id": -1, "is_shareable": False,
                "pinned_chat_ids": [], "included_chat_ids": [], "excluded_chat_ids": [], "exclude_muted": False,
                "exclude_read": False, "exclude_archived": False, "include_contacts": False,
                "include_non_contacts": False, "include_bots": False, "include_groups": False,
                "include_channels": False}
        o["--name"] = " ".join(p[1:])
        folder = folder_apply(base, o)
        if folder is None:
            return
        r = request({"@type": "createChatFolder", "folder": folder})
        if check(r):
            out("folder %s created" % r.get("id"))
            publish("folder", r.get("id"))
    elif sub == "edit" and len(p) == 2 and p[1].lstrip("-").isdigit():
        r = request({"@type": "getChatFolder", "chat_folder_id": int(p[1])})
        if not check(r):
            return
        r.pop("@extra", None)
        r.pop("@client_id", None)
        folder = folder_apply(r, o)
        if folder is None:
            return
        r = request({"@type": "editChatFolder", "chat_folder_id": int(p[1]), "folder": folder})
        if check(r):
            out("folder %s edited" % r.get("id"))
            publish("folder", r.get("id"))
    elif sub == "del" and len(p) == 2 and p[1].isdigit():
        check(request({"@type": "deleteChatFolder", "chat_folder_id": int(p[1]), "leave_chat_ids": []}), "folder deleted")
    elif sub == "reorder" and len(p) >= 2 and all(x.isdigit() for x in p[1:]):
        check(request({"@type": "reorderChatFolders", "chat_folder_ids": [int(x) for x in p[1:]],
                       "main_chat_list_position": 0}), "folders reordered")
    else:
        out(usage)


# -- Saved Messages topics

def saved_topic_line(t):
    ty = t["type"]["@type"]
    what = "my notes" if ty == "savedMessagesTopicTypeMyNotes" else "hidden author" \
        if ty == "savedMessagesTopicTypeAuthorHidden" else "from chat %s" % t["type"].get("chat_id")
    lm = t.get("last_message")
    return "%s  %s%s  last: %s" % (t["id"], what, "  (pinned)" if t.get("is_pinned") else "",
                                   text_of(lm["content"]) if lm else "-")


def cmd_saved(rest):
    usage = "usage: saved topics | history TOPIC [N] | pin TOPIC [off] | del TOPIC"
    p = shlex.split(rest)
    if not p:
        return out(usage)
    sub = p[0]
    if sub == "topics":
        r = request({"@type": "loadSavedMessagesTopics", "limit": 100})
        if is_error(r) and r.get("code") != 404:
            check(r)
            return
        ts = sorted(cur().saved.values(), key=lambda t: -int(t.get("order", 0) or 0))
        for t in ts:
            out(saved_topic_line(t))
            publish("topic", t["id"], t is ts[0])
        out("%d topic(s)" % len(ts))
    elif sub == "history" and len(p) in (2, 3) and p[1].lstrip("-").isdigit():
        r = request({"@type": "getSavedMessagesTopicHistory", "saved_messages_topic_id": int(p[1]), "from_message_id": 0,
                     "offset": 0, "limit": int(p[2]) if len(p) > 2 else 20})
        if check(r):
            for m in reversed(r.get("messages", [])):
                fw = m.get("forward_info") or {}
                origin = fw.get("origin", {})
                src = "  (from %s)" % (user_name(origin["sender_user_id"]) if origin.get("sender_user_id")
                                       else origin.get("sender_name") or origin.get("@type", "")[len("messageOrigin"):]) \
                    if fw else ""
                out("[%s] id=%s %s%s" % (time.strftime("%H:%M:%S", time.localtime(m["date"])), m["id"],
                                         text_of(m["content"]), src))
                publish("message", m["id"], False)
            out("%d message(s)" % len(r.get("messages", [])))
    elif sub == "pin" and len(p) in (2, 3) and p[1].lstrip("-").isdigit():
        check(request({"@type": "toggleSavedMessagesTopicIsPinned", "saved_messages_topic_id": int(p[1]),
                       "is_pinned": not (len(p) > 2 and p[2] == "off")}),
              "topic unpinned" if len(p) > 2 and p[2] == "off" else "topic pinned")
    elif sub == "del" and len(p) == 2 and p[1].lstrip("-").isdigit():
        check(request({"@type": "deleteSavedMessagesTopicHistory", "saved_messages_topic_id": int(p[1])}),
              "topic history deleted")
    else:
        out(usage)


# -- notification settings

SCOPES = {"private": "notificationSettingsScopePrivateChats", "group": "notificationSettingsScopeGroupChats",
          "channel": "notificationSettingsScopeChannelChats"}


def parse_notify(tokens, base, chat):
    """Apply `mute=S|off|default sound=ID|default preview=on|off|default pinned=on|off|default mentions=...` to `base`."""
    base = dict(base)
    for tk in tokens:
        k, _, v = tk.partition("=")
        if k not in ("mute", "sound", "preview", "pinned", "mentions") or not v:
            out("bad setting %r (mute=SECONDS|off sound=ID preview=on|off pinned=on|off mentions=on|off%s)" % (
                tk, "; each also `default` for a chat" if chat else ""))
            return None
        if v == "default" and not chat:
            out("`default` is for a chat (notify chat CHAT ...)")
            return None
        if k == "mute":
            if chat:
                base["use_default_mute_for"] = v == "default"
            if v != "default":
                base["mute_for"] = 0 if v == "off" else int(v)
        elif k == "sound":
            if chat:
                base["use_default_sound"] = v == "default"
            if v != "default":
                base["sound_id"] = int(v)
        elif k == "preview":
            if chat:
                base["use_default_show_preview"] = v == "default"
            if v != "default":
                base["show_preview"] = yes(v)
        elif k == "pinned":      # pinned=off means pinned-message notifications are off
            if chat:
                base["use_default_disable_pinned_message_notifications"] = v == "default"
            if v != "default":
                base["disable_pinned_message_notifications"] = not yes(v)
        elif k == "mentions":
            if chat:
                base["use_default_disable_mention_notifications"] = v == "default"
            if v != "default":
                base["disable_mention_notifications"] = not yes(v)
    return base


def notify_text(s, chat=False):
    def d(key, val):
        return "default" if chat and s.get("use_default_" + key) else val
    return "mute=%s sound=%s preview=%s pinned=%s mentions=%s" % (
        d("mute_for", "%ss" % s.get("mute_for")), d("sound", s.get("sound_id")),
        d("show_preview", "on" if s.get("show_preview") else "off"),
        d("disable_pinned_message_notifications", "off" if s.get("disable_pinned_message_notifications") else "on"),
        d("disable_mention_notifications", "off" if s.get("disable_mention_notifications") else "on"))


def cmd_notify(rest):
    usage = ("usage: notify private|group|channel [mute=SECONDS|off] [sound=ID] [preview=on|off] [pinned=on|off] "
             "[mentions=on|off] | notify chat CHAT [same, or =default] | notify reset")
    p = shlex.split(rest)
    if not p:
        return out(usage)
    if p[0] == "reset":
        check(request({"@type": "resetAllNotificationSettings"}), "all notification settings reset")
        return
    if p[0] in SCOPES:
        scope = {"@type": SCOPES[p[0]]}
        cur_s = request({"@type": "getScopeNotificationSettings", "scope": scope})
        if not check(cur_s):
            return
        if len(p) > 1:
            new = parse_notify(p[1:], cur_s, False)
            if new is None:
                return
            new = {k: v for k, v in new.items() if not k.startswith("@")}
            new["@type"] = "scopeNotificationSettings"
            if not check(request({"@type": "setScopeNotificationSettings", "scope": scope,
                                  "notification_settings": new})):
                return
            cur_s = request({"@type": "getScopeNotificationSettings", "scope": scope})
        out("%s: %s" % (p[0], notify_text(cur_s)))
    elif p[0] == "chat" and len(p) >= 2:
        chat = resolve_chat(p[1])
        if chat is None:
            return
        c = chat_of(chat)
        if not check(c):
            return
        s = c.get("notification_settings") or {}
        if len(p) > 2:
            new = parse_notify(p[2:], s, True)
            if new is None:
                return
            if not check(request({"@type": "setChatNotificationSettings", "chat_id": chat,
                                  "notification_settings": new})):
                return
            s = chat_of(chat).get("notification_settings") or new
        out("chat %s: %s" % (chat, notify_text(s, True)))
    else:
        out(usage)


# -- invite links and join requests

def link_rows(r):
    for l in r.get("invite_links", []):
        out("%s  joined=%s pending=%s%s%s" % (l.get("invite_link"), l.get("member_count"),
                                              l.get("pending_join_request_count"),
                                              "  revoked" if l.get("is_revoked") else "",
                                              "  name=%r" % l["name"] if l.get("name") else ""))


def chan_links(arg):
    """`channel links CHAT [revoked]`: the invite links of the account in a chat."""
    chat, p = chat_args(arg, 1, "channel links CHAT [revoked]")
    if chat:
        revoked = len(p) > 1 and p[1] == "revoked"
        r = request({"@type": "getChatInviteLinks", "chat_id": chat, "creator_user_id": state["me"]["id"],
                     "is_revoked": revoked, "offset_date": 0, "offset_invite_link": "", "limit": 50})
        if check(r):
            link_rows(r)
            if revoked:
                out("%d revoked link(s)" % len(r.get("invite_links", [])))


def chan_revoke(arg):
    chat, p = chat_args(arg, 2, "channel revoke CHAT LINK")
    if chat:
        r = request({"@type": "revokeChatInviteLink", "chat_id": chat, "invite_link": p[1]})
        if check(r, "revoked"):
            link_rows(r) if r.get("@type") == "chatInviteLinks" else None


def chan_editlink(arg):
    usage = "channel editlink CHAT LINK [--name N] [--limit N] [--expire SECONDS|0] [--approval on|off]"
    try:
        p, o = split_opts(shlex.split(arg), {"--name": 1, "--limit": 1, "--expire": 1, "--approval": 1})
    except ValueError as e:
        return out("error: %s" % e)
    if len(p) != 2:
        return out("usage: " + usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    cur_l = request({"@type": "getChatInviteLink", "chat_id": chat, "invite_link": p[1]})
    if not check(cur_l):
        return
    exp = int(cur_l.get("expiration_date", 0))
    if "--expire" in o:
        exp = 0 if o["--expire"] == "0" else server_time() + int(o["--expire"])
    r = request({"@type": "editChatInviteLink", "chat_id": chat, "invite_link": p[1],
                 "name": o.get("--name", cur_l.get("name", "")), "expiration_date": exp,
                 "member_limit": int(o["--limit"]) if "--limit" in o else cur_l.get("member_limit", 0),
                 "creates_join_request": yes(o["--approval"]) if "--approval" in o else
                 cur_l.get("creates_join_request", False)})
    if check(r):
        out("link edited: %s  limit=%s expires=%s approval=%s name=%r" % (
            r.get("invite_link"), r.get("member_limit"), date_text(r.get("expiration_date")),
            r.get("creates_join_request"), r.get("name")))


def chan_deletelink(arg):
    chat, p = chat_args(arg, 2, "channel deletelink CHAT LINK   (a revoked link)")
    if chat:
        check(request({"@type": "deleteRevokedChatInviteLink", "chat_id": chat, "invite_link": p[1]}), "link deleted")


def cmd_joinrequests(rest):
    usage = "usage: joinrequests CHAT [LINK] | joinrequests CHAT approve|decline USER_ID|all [LINK]"
    p = shlex.split(rest)
    if not p:
        return out(usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    if len(p) >= 3 and p[1] in ("approve", "decline"):
        ok = p[1] == "approve"
        if p[2] == "all":
            check(request({"@type": "processChatJoinRequests", "chat_id": chat,
                           "invite_link": p[3] if len(p) > 3 else "", "approve": ok}), p[1] + "d all")
            return
        check(request({"@type": "processChatJoinRequest", "chat_id": chat, "user_id": int(p[2]), "approve": ok}),
              p[1] + "d")
        return
    if len(p) > 2:
        return out(usage)
    r = request({"@type": "getChatJoinRequests", "chat_id": chat, "invite_link": p[1] if len(p) > 1 else "",
                 "query": "", "offset_request": None, "limit": 50})
    if check(r):
        for q in r.get("requests", []):
            out("request user=%s %s%s" % (q.get("user_id"), user_name(q["user_id"]),
                                          "  bio=%r" % q["bio"] if q.get("bio") else ""))
            publish("user", q.get("user_id"), q is r["requests"][0])
        out("%d request(s)" % r.get("total_count", 0))


# -- members: restrict, promote, ban, kick, transfer

RIGHT_ALIASES = {"info": "can_change_info", "post": "can_post_messages", "edit": "can_edit_messages",
                 "delete": "can_delete_messages", "invite": "can_invite_users", "restrict": "can_restrict_members",
                 "ban": "can_restrict_members", "pin": "can_pin_messages", "topics": "can_manage_topics",
                 "promote": "can_promote_members", "manage": "can_manage_chat", "videochats": "can_manage_video_chats",
                 "anonymous": "is_anonymous", "tags": "can_manage_tags", "stories": "can_post_stories",
                 "editstories": "can_edit_stories", "deletestories": "can_delete_stories",
                 "messages": "can_post_messages"}
ADMIN_ALL = ("can_manage_chat", "can_change_info", "can_post_messages", "can_edit_messages", "can_delete_messages",
             "can_invite_users", "can_restrict_members", "can_pin_messages", "can_promote_members")


def parse_rights(tokens):
    """Rights words (`info`, `delete=off`, `all`, or can_* names) -> (rights dict, leftover words)."""
    rights = {k: False for k in ADMIN_RIGHTS + ("can_manage_tags", "can_send_welcome_messages", "is_anonymous")}
    left = []
    for tk in tokens:
        name, _, val = tk.partition("=")
        on = yes(val) if val else True
        if name == "all":
            for k in ADMIN_ALL:
                rights[k] = on
            continue
        k = name if name in rights else "can_" + name if "can_" + name in rights else RIGHT_ALIASES.get(name)
        if k is None:
            left.append(tk)
        else:
            rights[k] = on
    rights["@type"] = "chatAdministratorRights"
    return rights, left


def cmd_promote(arg):
    usage = ("channel promote CHAT USER [RIGHT[=on|off]]... [--title TAG]   (rights: manage info post edit delete invite "
             "restrict pin promote topics videochats anonymous, `all` for the nine usual ones, or can_* names; "
             "no right = an administrator with none)")
    try:
        p, o = split_opts(shlex.split(arg), {"--title": 1})
    except ValueError as e:
        return out("error: %s" % e)
    if len(p) < 2:
        return out("usage: " + usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    rights, left = parse_rights(p[2:])
    title = o.get("--title", "")
    if left:
        if len(left) == 1 and "--title" not in o:   # the old form: a lone word after the user is the title
            title = left[0]
        else:
            return out("bad right %r (usage: %s)" % (left[0], usage))
    st = {"@type": "chatMemberStatusAdministrator", "can_be_edited": True, "rights": rights}
    if check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]), "status": st}),
             "promoted") and title:
        check(request({"@type": "setChatMemberTag", "chat_id": chat, "user_id": int(p[1]), "tag": title}),
              "tag set: %r" % title)


def cmd_restrict(arg):
    usage = ("channel restrict CHAT USER [PERMISSION=on|off]... [--until SECONDS]   (no permission: everything off; "
             "names as in `permissions`; the rest stay as the chat allows)")
    try:
        p, o = split_opts(shlex.split(arg), {"--until": 1})
    except ValueError as e:
        return out("error: %s" % e)
    if len(p) < 2:
        return out("usage: " + usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    c = chat_of(chat)
    if not check(c):
        return
    base = c.get("permissions") or {}
    if len(p) > 2:
        perms = apply_flags(base, p[2:])
        if perms is None:
            return
    else:
        perms = {k: (False if k.startswith("can_") else v) for k, v in base.items()}
    until = server_time() + int(o["--until"]) if o.get("--until") else 0
    st = {"@type": "chatMemberStatusRestricted", "is_member": True, "restricted_until_date": until, "permissions": perms}
    if check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]), "status": st}),
             "restricted" + (" until " + date_text(until) if until else "")):
        out("permissions: " + perms_text(perms))


def do_ban(chat, user, secs, msg):
    until = server_time() + int(secs) if secs and secs != "forever" else 0
    st = {"@type": "chatMemberStatusBanned", "banned_until_date": until}
    check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(user), "status": st}),
          msg + (" until " + date_text(until) if until and msg == "banned" else ""))


def cmd_ban(rest):
    p = shlex.split(rest)
    if len(p) not in (2, 3):
        return out("usage: ban CHAT USER_ID [SECONDS|forever]   (removes the user and keeps them out; the time is the server's)")
    chat = resolve_chat(p[0])
    if chat is not None:
        do_ban(chat, p[1], p[2] if len(p) > 2 else None, "banned")


def cmd_unban(rest):
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: unban CHAT USER_ID")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]),
                       "status": {"@type": "chatMemberStatusLeft"}}), "unbanned")


def cmd_kick(rest):
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: kick CHAT USER_ID   (removes the user; they may join again, unlike ban)")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]),
                       "status": {"@type": "chatMemberStatusLeft"}}), "kicked")


def cmd_transfer(arg):
    try:
        p, o = split_opts(shlex.split(arg), {"--password": 1})
    except ValueError as e:
        return out("error: %s" % e)
    if len(p) != 2:
        return out("usage: channel transfer CHAT USER_ID [--password PW]   (needs your two-step password)")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "transferChatOwnership", "chat_id": chat, "user_id": int(p[1]),
                       "password": o.get("--password", cur().password or "")}), "ownership transferred")


# -- forum topics

def cmd_topic(rest):
    usage = ("usage: topic new CHAT NAME | edit CHAT TOPIC NAME | close CHAT TOPIC | reopen CHAT TOPIC | del CHAT TOPIC | "
             "list CHAT [QUERY]   (a forum supergroup: `channel forum CHAT on`)")
    p = shlex.split(rest)
    if len(p) < 2:
        return out(usage)
    sub = p[0]
    chat = resolve_chat(p[1])
    if chat is None:
        return
    if sub == "new" and len(p) >= 3:
        r = request({"@type": "createForumTopic", "chat_id": chat, "name": " ".join(p[2:]), "is_name_implicit": False,
                     "icon": None})
        if check(r):
            out("topic %s created: %r" % (r.get("forum_topic_id"), r.get("name")))
            publish("topic", r.get("forum_topic_id"))
    elif sub == "edit" and len(p) >= 4 and p[2].isdigit():
        check(request({"@type": "editForumTopic", "chat_id": chat, "forum_topic_id": int(p[2]),
                       "name": " ".join(p[3:]), "edit_icon_custom_emoji": False, "icon_custom_emoji_id": 0}),
              "topic edited")
    elif sub in ("close", "reopen") and len(p) == 3 and p[2].isdigit():
        check(request({"@type": "toggleForumTopicIsClosed", "chat_id": chat, "forum_topic_id": int(p[2]),
                       "is_closed": sub == "close"}), "topic closed" if sub == "close" else "topic reopened")
    elif sub == "del" and len(p) == 3 and p[2].isdigit():
        check(request({"@type": "deleteForumTopic", "chat_id": chat, "forum_topic_id": int(p[2])}), "topic deleted")
    elif sub == "list" and len(p) <= 3:
        r = request({"@type": "getForumTopics", "chat_id": chat, "query": p[2] if len(p) > 2 else "", "offset_date": 0,
                     "offset_message_id": 0, "offset_forum_topic_id": 0, "limit": 100})
        if check(r):
            for t in r.get("topics", []):
                i = t["info"]
                lm = t.get("last_message")
                out("%s  %r%s%s%s  unread=%s  last: %s" % (
                    i["forum_topic_id"], i.get("name"), "  (general)" if i.get("is_general") else "",
                    "  (closed)" if i.get("is_closed") else "", "  (pinned)" if t.get("is_pinned") else "",
                    t.get("unread_count"), text_of(lm["content"]) if lm else "-"))
                publish("topic", i["forum_topic_id"], t is r["topics"][0])
            out("%d topic(s)" % len(r.get("topics", [])))
    else:
        out(usage)


def chan_forum(arg):
    chat, p = chat_args(arg, 2, "channel forum CHAT on|off")
    sg = supergroup_id(chat) if chat else None
    if sg:
        check(request({"@type": "toggleSupergroupIsForum", "supergroup_id": sg, "is_forum": yes(p[1]),
                       "has_forum_tabs": False}), "forum %s" % ("on" if yes(p[1]) else "off"))


# -- report and deletechat

def cmd_report(rest):
    usage = ("usage: report CHAT [MSGID...] [OPTION...] [--text TEXT]   (OPTION is a title, a prefix of one, or #N, the "
             "index in the list; one per step of the option tree; without options the first list is printed)")
    try:
        p, o = split_opts(shlex.split(rest), {"--text": 1})
    except ValueError as e:
        return out("error: %s" % e)
    if not p:
        return out(usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    ids = [int(x) for x in p[1:] if x.isdigit() and len(x) < 12]
    opts = [x for x in p[1:] if not (x.isdigit() and len(x) < 12)]
    option_id = ""
    for _ in range(8):
        r = request({"@type": "reportChat", "chat_id": chat, "option_id": option_id, "message_ids": ids,
                     "text": o.get("--text", "")})
        if is_error(r):
            return out("error " + err_text(r))
        t = r["@type"]
        if t == "reportChatResultOk":
            return out("reported")
        if t == "reportChatResultMessagesRequired":
            return out("report needs messages: give MSGID... after CHAT")
        if t == "reportChatResultTextRequired":
            if o.get("--text") is not None or r.get("is_optional"):
                option_id = r["option_id"]
                if o.get("--text") is None:
                    o["--text"] = ""
                    continue
            return out("report needs a text%s: --text TEXT" % (" (optional)" if r.get("is_optional") else ""))
        if t == "reportChatResultOptionRequired":
            lst = r.get("options", [])
            if not opts:
                out("report options%s:" % (": " + r["title"] if r.get("title") else ""))
                for i, op in enumerate(lst):
                    out("  #%d %s" % (i, op["text"]))
                return
            want = opts.pop(0)
            pick = None
            if want.startswith("#") and want[1:].isdigit() and int(want[1:]) < len(lst):
                pick = lst[int(want[1:])]
            else:
                low = want.lower()
                m = [op for op in lst if op["text"].lower() == low] or [op for op in lst if op["text"].lower().startswith(low)]
                pick = m[0] if len(m) >= 1 else None
            if pick is None:
                return out("no option %r among: %s" % (want, " | ".join(op["text"] for op in lst)))
            option_id = pick["id"]
            continue
        return out("unexpected answer " + t)
    out("report: too many steps")


def cmd_deletechat(rest):
    p = shlex.split(rest)
    if not p or len(p) > 2 or (len(p) == 2 and p[1] != "revoke"):
        return out("usage: deletechat CHAT [revoke]   (a private chat: its history goes and the chat leaves the list; "
                   "revoke deletes it for the other user too; a group or channel you own is deleted)")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    k, t = chat_kind(chat)
    if k is None:
        return
    if k == "private":
        check(request({"@type": "deleteChatHistory", "chat_id": chat, "remove_from_chat_list": True,
                       "revoke": len(p) > 1}), "chat deleted")
    else:
        check(request({"@type": "deleteChat", "chat_id": chat}), "chat deleted")


PHASE4_HELP = {
    "info": ("info CHAT", "the details of a private chat (user and full info), basic group or supergroup/channel "
             "(getUserFullInfo, getBasicGroupFullInfo, getSupergroupFullInfo)"),
    "members": ("members CHAT [recent|admins|banned|restricted|bots|contacts|search:QUERY]",
                "list the members of a basic group, supergroup or channel with their status"),
    "member": ("member CHAT USER_ID", "status of one member with the rights of an administrator or the permissions of a "
               "restricted member (getChatMember)"),
    "admins": ("admins CHAT", "list the administrators (and the owner) of a group or channel"),
    "permissions": ("permissions CHAT [FLAG=on|off]...", "show or set what members may do (setChatPermissions); flags: "
                    "send photos videos audios documents videonotes voicenotes polls other links reactions info invite "
                    "pin topics, or can_* names"),
    "describe": ("describe CHAT TEXT", "set the description of a group or channel (`-` clears it)"),
    "delchatphoto": ("delchatphoto CHAT", "delete the photo of a group or channel"),
    "autodelete": ("autodelete CHAT SECONDS|off", "set the auto-delete time of a chat (setChatMessageAutoDeleteTime)"),
    "opencontent": ("opencontent CHAT MSGID", "open a view-once or timed photo, video or voice message (starts its timer)"),
    "archive": ("archive CHAT", "move a chat to the archive"),
    "unarchive": ("unarchive CHAT", "move a chat out of the archive"),
    "pinchat": ("pinchat CHAT [main|archive]", "pin a chat in the chat list"),
    "unpinchat": ("unpinchat CHAT [main|archive]", "unpin a chat in the chat list"),
    "markread": ("markread CHAT|all", "read a chat and clear its unread mark (all: readChatList)"),
    "folder": ("folder new NAME [--add CHAT]... [--pin CHAT]... [--exclude CHAT]... [--icon NAME] [--groups --channels "
               "--bots --contacts --noncontacts --nomuted --noread --noarchived] | edit ID [--name N] [--add|--remove|"
               "--pin|--exclude CHAT]... | del ID | list | reorder ID...", "chat folders; `new` and `edit` keep the id "
               "for `> NAME`"),
    "saved": ("saved topics | history TOPIC [N] | pin TOPIC [off] | del TOPIC", "Saved Messages topics"),
    "notify": ("notify private|group|channel [mute=SECONDS|off] [sound=ID] [preview=on|off] [pinned=on|off] "
               "[mentions=on|off] | notify chat CHAT [same, or =default] | notify reset", "notification settings of a scope "
               "or one chat (sound and preview); reset puts everything back"),
    "joinrequests": ("joinrequests CHAT [LINK] | joinrequests CHAT approve|decline USER_ID|all", "pending join requests of a "
                     "group or channel (basic groups too)"),
    "ban": ("ban CHAT USER_ID [SECONDS|forever]", "ban a user from a group or channel (the time is the server's)"),
    "unban": ("unban CHAT USER_ID", "lift a ban"),
    "kick": ("kick CHAT USER_ID", "remove a user, who may join again"),
    "topic": ("topic new CHAT NAME | edit CHAT TOPIC NAME | close|reopen CHAT TOPIC | del CHAT TOPIC | list CHAT [QUERY]",
              "forum topics (the chat must be a forum: `channel forum CHAT on`)"),
    "report": ("report CHAT [MSGID...] [OPTION...] [--text TEXT]", "report a chat or messages: walks the option tree "
               "(reportChat); no option prints the choices"),
    "deletechat": ("deletechat CHAT [revoke]", "delete a private chat's history and drop it from the list; delete a group "
                   "or channel you own"),
}


# --- row 207: commands for the gaps listed in GAPS.md --------------------------------------------------------------------

SUBS = {}      # command -> subcommand names for tab completion (the second word)


def extend(name, table):
    """`name SUB ...`: when SUB is a key of `table`, table[SUB](text after SUB) runs; anything else goes to the old command."""
    old = COMMANDS[name]
    SUBS.setdefault(name, set()).update(table)

    def run(rest):
        sub, _, arg = rest.strip().partition(" ")
        if sub in table:
            return table[sub](arg.strip())
        return old(rest)
    COMMANDS[name] = run


def onoff(s):
    if s not in ("on", "off"):
        raise ValueError("on or off expected, got %r" % s)
    return s == "on"


def sender_ref(ref):
    """messageSender of a user (id, +phone, @name) or of a chat (a negative id)."""
    if ref.lstrip("-").isdigit():
        n = int(ref)
    else:
        n = resolve_chat(ref)
        if n is None:
            return None
    return sender_of(n) if n > 0 else {"@type": "messageSenderChat", "chat_id": n}


def user_ref(ref):
    c = resolve_chat(ref)
    if c is None:
        return None
    if c < 0:
        out("not a user: " + ref)
        return None
    return c


def print_chats(r, label="chat(s)"):
    ids = r.get("chat_ids", [])
    for i, cid in enumerate(ids):
        out("chat %s  %s" % (cid, chat_of(cid).get("title")))
        publish("chat", cid, i == 0)
    out("%d %s" % (len(ids), label))


def print_users(r, label="user(s)"):
    ids = r.get("user_ids", [])
    for i, uid in enumerate(ids):
        out("%s  %s" % (uid, user_name(uid)))
        publish("user", uid, i == 0)
    out("%d %s" % (len(ids), label))


def print_found(r):
    msgs = r.get("messages") or []
    for m in msgs:
        show_message(m)
    total = r.get("total_count", len(msgs))
    out("%d match(es)%s" % (len(msgs), " (total %d)" % total if total > len(msgs) else ""))


def cmd_replied(rest):
    chat, p = chat_args(rest, 2, "replied CHAT MSGID")
    if chat is not None:
        r = request({"@type": "getRepliedMessage", "chat_id": chat, "message_id": int(p[1])})
        if check(r):
            show_message(r)


def cmd_props(rest):
    chat, p = chat_args(rest, 2, "props CHAT MSGID")
    if chat is not None:
        r = request({"@type": "getMessageProperties", "chat_id": chat, "message_id": int(p[1])})
        if check(r):
            out("message %s: %s" % (p[1], " ".join("%s=%s" % (k, "yes" if v else "no") for k, v in r.items()
                                                   if isinstance(v, bool))))


def cmd_author(rest):
    chat, p = chat_args(rest, 2, "author CHAT MSGID")
    if chat is not None:
        r = request({"@type": "getMessageAuthor", "chat_id": chat, "message_id": int(p[1])})
        if check(r):
            out("author: %s %s" % (r.get("id"), user_name(r["id"]) if r.get("id") else ""))
            publish("user", r.get("id"))


def cmd_linkinfo(rest):
    if not rest.strip():
        return out("usage: linkinfo URL")
    r = request({"@type": "getMessageLinkInfo", "url": rest.strip()})
    if check(r):
        m = r.get("message")
        out("link: public=%s chat=%s message=%s%s" % ("yes" if r.get("is_public") else "no", r.get("chat_id"),
                                                      m["id"] if m else "none",
                                                      " for_album=yes" if r.get("for_album") else ""))
        if m:
            show_message(m)


def cmd_bydate(rest):
    chat, p = chat_args(rest, 2, "bydate CHAT TIME   (TIME: unix time, +SECONDS or YYYY-MM-DDTHH:MM)")
    if chat is not None:
        r = request({"@type": "getChatMessageByDate", "chat_id": chat, "date": parse_time(" ".join(p[1:]))})
        if check(r):
            show_message(r)


def cmd_position(rest):
    chat, p = chat_args(rest, 3, "position CHAT MSGID FILTER")
    if chat is not None:
        r = request({"@type": "getChatMessagePosition", "chat_id": chat, "topic_id": None, "filter": get_filter(p[2]),
                     "message_id": int(p[1])})
        if check(r):
            out("position of message %s among %s: %s" % (p[1], p[2], r.get("count")))


def cmd_positions(rest):
    chat, p = chat_args(rest, 2, "positions CHAT FILTER [N]")
    if chat is not None:
        r = request({"@type": "getChatSparseMessagePositions", "chat_id": chat, "filter": get_filter(p[1]),
                     "from_message_id": 0, "limit": max(50, int(p[2]) if len(p) > 2 else 50),
                     "saved_messages_topic_id": 0})
        if check(r):
            ps = r.get("positions", [])
            out("%d position(s) of %s (total %s): %s" % (len(ps), p[1], r.get("total_count"),
                                                         " ".join("%s@%s" % (x["message_id"], x["position"])
                                                                  for x in ps)))


def cmd_purge(rest):
    usage = "usage: purge CHAT --from USER | purge CHAT --dates MIN MAX [--revoke]   (supergroups | private chats, basic groups)"
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--from": 1, "--dates": 2, "--revoke": 0})
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return out(usage) if not p else None
    if o.get("--from"):
        s = sender_ref(o["--from"])
        if s is not None:
            check(request({"@type": "deleteChatMessagesBySender", "chat_id": chat, "sender_id": s}),
                  "messages of %s deleted" % o["--from"])
    elif o.get("--dates"):
        check(request({"@type": "deleteChatMessagesByDate", "chat_id": chat, "min_date": parse_time(o["--dates"][0]),
                       "max_date": parse_time(o["--dates"][1]), "revoke": bool(o.get("--revoke"))}),
              "messages between the dates deleted")
    else:
        out(usage)


def cmd_sendas(rest):
    chat, p = chat_args(rest, 1, "sendas CHAT [SENDER]   (no SENDER lists the choices; SENDER is a user id or a chat id)")
    if chat is None:
        return
    if len(p) == 1:
        r = request({"@type": "getChatAvailableMessageSenders", "chat_id": chat})
        if check(r):
            for s in r.get("senders", []):
                sd = s["sender"]
                if sd.get("@type") == "messageSenderUser":
                    out("sender user %s %s%s" % (sd["user_id"], user_name(sd["user_id"]),
                                                 " (premium)" if s.get("needs_premium") else ""))
                else:
                    out("sender chat %s %s%s" % (sd["chat_id"], chat_of(sd["chat_id"]).get("title"),
                                                 " (premium)" if s.get("needs_premium") else ""))
            out("%d sender(s)" % len(r.get("senders", [])))
    else:
        s = sender_ref(p[1])
        if s is not None:
            check(request({"@type": "setChatMessageSender", "chat_id": chat, "message_sender_id": s}),
                  "message sender set")


def cmd_pollopt(rest):
    usage = "usage: pollopt list CHAT MSGID | add CHAT MSGID TEXT | del CHAT MSGID OPTION_ID"
    p = shlex.split(rest) if rest.strip() else []
    if len(p) < 3 or p[0] not in ("list", "add", "del"):
        return out(usage)
    chat = resolve_chat(p[1])
    if chat is None:
        return
    mid = int(p[2])
    if p[0] == "list":
        m = get_message(chat, mid)
        if m and m["content"].get("@type") == "messagePoll":
            c = m["content"]
            out("poll: can_add_option=%s allows_revoting=%s" % ("yes" if c.get("can_add_option") else "no",
                                                               "yes" if c["poll"].get("allows_revoting") else "no"))
            for o in c["poll"].get("options", []):
                pr = request({"@type": "getPollOptionProperties", "chat_id": chat, "message_id": mid,
                              "poll_option_id": o["id"]})
                out("option id=%s %r votes=%s can_be_deleted=%s" % (o["id"], fmt_ft(o["text"]), o.get("voter_count"),
                                                                    "yes" if pr.get("can_be_deleted") else "no"))
        elif m:
            out("not a poll")
    elif p[0] == "add" and len(p) >= 4:
        check(request({"@type": "addPollOption", "chat_id": chat, "message_id": mid,
                       "option": {"@type": "inputPollOption", "text": ftext(" ".join(p[3:])), "media": None}}),
              "option added")
    elif p[0] == "del" and len(p) == 4:
        check(request({"@type": "deletePollOption", "chat_id": chat, "message_id": mid, "option_id": p[3]}),
              "option deleted")
    else:
        out(usage)


def checklist_tasks(texts, first=1):
    return [{"@type": "inputChecklistTask", "id": first + i, "text": ftext(t)} for i, t in enumerate(texts)]


def checklist_text(c):
    return "checklist %r: %s" % (fmt_ft(c["title"]), "; ".join(
        "[%s] %s %s" % (t["id"], "x" if t.get("completion_date") else " ", fmt_ft(t["text"])) for t in c.get("tasks", [])))


def cmd_checklist(rest):
    usage = ("usage: checklist new CHAT TITLE TASK... [--others-add] [--others-done] | add CHAT MSGID TASK... | "
             "done|undone CHAT MSGID TASKID... | edit CHAT MSGID TITLE TASK... | show CHAT MSGID   (TDLib: Premium only)")
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--others-add": 0, "--others-done": 0})
    if len(p) < 3 or p[0] not in ("new", "add", "done", "undone", "edit", "show"):
        return out(usage)
    chat = resolve_chat(p[1])
    if chat is None:
        return
    sub = p[0]
    if sub == "new":
        send_content(chat, {"@type": "inputMessageChecklist", "checklist": {
            "@type": "inputChecklist", "title": ftext(p[2]), "tasks": checklist_tasks(p[3:]),
            "others_can_add_tasks": bool(o.get("--others-add")),
            "others_can_mark_tasks_as_done": bool(o.get("--others-done"))}}, label="sent checklist")
        return
    mid = int(p[2])
    if sub == "add" and len(p) > 3:
        m = get_message(chat, mid)
        ids = [t["id"] for t in (m or {}).get("content", {}).get("list", {}).get("tasks", [])]
        check(request({"@type": "addChecklistTasks", "chat_id": chat, "message_id": mid,
                       "tasks": checklist_tasks(p[3:], max(ids or [0]) + 1)}), "tasks added")
    elif sub in ("done", "undone") and len(p) > 3:
        ids = [int(x) for x in p[3:]]
        check(request({"@type": "markChecklistTasksAsDone", "chat_id": chat, "message_id": mid,
                       "marked_as_done_task_ids": ids if sub == "done" else [],
                       "marked_as_not_done_task_ids": ids if sub == "undone" else []}),
              "tasks marked %s" % ("done" if sub == "done" else "not done"))
    elif sub == "edit" and len(p) > 4:
        r = request({"@type": "editMessageChecklist", "chat_id": chat, "message_id": mid, "reply_markup": None,
                     "checklist": {"@type": "inputChecklist", "title": ftext(p[3]), "tasks": checklist_tasks(p[4:]),
                                   "others_can_add_tasks": bool(o.get("--others-add")),
                                   "others_can_mark_tasks_as_done": bool(o.get("--others-done"))}})
        if check(r):
            out("checklist edited")
    elif sub == "show":
        m = get_message(chat, mid)
        if m and m["content"].get("@type") == "messageChecklist":
            out(checklist_text(m["content"]["list"]))
        elif m:
            out("not a checklist: " + text_of(m["content"]))
    else:
        out(usage)


def cmd_readreactions(rest):
    chat, p = chat_args(rest, 1, "readreactions CHAT")
    if chat is not None:
        check(request({"@type": "readAllChatReactions", "chat_id": chat}), "reactions read")


def cmd_delreactions(rest):
    chat, p = chat_args(rest, 3, "delreactions CHAT MSGID SENDER   (delete the reactions of one sender: admins only)")
    s = sender_ref(p[2]) if chat is not None else None
    if s is not None:
        check(request({"@type": "deleteMessageReactionsFromSender", "chat_id": chat, "message_id": int(p[1]),
                       "sender_id": s}), "reactions of %s deleted" % p[2])


def cmd_reportreaction(rest):
    chat, p = chat_args(rest, 3, "reportreaction CHAT MSGID SENDER")
    s = sender_ref(p[2]) if chat is not None else None
    if s is not None:
        check(request({"@type": "reportMessageReactions", "chat_id": chat, "message_id": int(p[1]), "sender_id": s}),
              "reactions of %s reported" % p[2])


def saved_tags(arg):
    p = shlex.split(arg)
    r = request({"@type": "getSavedMessagesTags", "saved_messages_topic_id": int(p[0]) if p else 0})
    if check(r):
        for t in r.get("tags", []):
            out("tag %s label=%r count=%s" % (reaction_name(t["tag"]), t.get("label"), t.get("count")))
        out("%d tag(s)" % len(r.get("tags", [])))


def saved_taglabel(arg):
    p = shlex.split(arg)
    if len(p) < 2:
        return out("usage: saved taglabel EMOJI LABEL   (an empty label is -)")
    check(request({"@type": "setSavedMessagesTagLabel", "tag": reaction_type(p[0]),
                   "label": "" if p[1] == "-" else " ".join(p[1:])}), "tag label set")


def saved_search(arg):
    p, o = split_opts(shlex.split(arg) if arg else [], {"--topic": 1, "--tag": 1, "--limit": 1})
    r = request({"@type": "searchSavedMessages", "saved_messages_topic_id": int(o.get("--topic", 0)),
                 "tag": reaction_type(o["--tag"]) if o.get("--tag") else None, "query": " ".join(p),
                 "from_message_id": 0, "offset": 0, "limit": int(o.get("--limit", 20))})
    if check(r):
        print_found(r)


def saved_bydate(arg):
    p = shlex.split(arg)
    if len(p) < 2:
        return out("usage: saved bydate TOPIC TIME")
    r = request({"@type": "getSavedMessagesTopicMessageByDate", "saved_messages_topic_id": int(p[0]),
                 "date": parse_time(" ".join(p[1:]))})
    if check(r):
        show_message(r)


def saved_reorder(arg):
    ids = [int(x) for x in shlex.split(arg)]
    check(request({"@type": "setPinnedSavedMessagesTopics", "saved_messages_topic_ids": ids}),
          "pinned topics set to %s" % ids)


def cmd_searchsent(rest):
    p = shlex.split(rest) if rest.strip() else []
    if not p:
        return out("usage: searchsent QUERY [N]   (your own sent documents)")
    n = int(p[-1]) if len(p) > 1 and p[-1].isdigit() else 20
    r = request({"@type": "searchOutgoingDocumentMessages", "query": " ".join(p[:-1] if len(p) > 1 and p[-1].isdigit()
                                                                              else p), "limit": n})
    if check(r):
        print_found(r)


def cmd_instantview(rest):
    if not rest.strip():
        return out("usage: instantview URL")
    r = request({"@type": "getWebPageInstantView", "url": rest.strip(), "only_local": False})
    if check(r):
        out("instant view: blocks=%d version=%s full=%s views=%s" % (len(r.get("page_blocks", [])), r.get("version"),
                                                                    "yes" if r.get("is_full") else "no", r.get("view_count")))


def cmd_searchposts(rest):
    p = shlex.split(rest) if rest.strip() else []
    if not p:
        return out("usage: searchposts QUERY [N]   (search public channel posts)")
    n = int(p[-1]) if len(p) > 1 and p[-1].isdigit() else 20
    q = " ".join(p[:-1] if len(p) > 1 and p[-1].isdigit() else p)
    lim = request({"@type": "getPublicPostSearchLimits", "query": q})
    if check(lim):
        out("post search limits: %s" % compact(lim))
    r = request({"@type": "searchPublicPosts", "query": q, "offset": "", "limit": n, "star_count": 0})
    if check(r):
        print_found(r)


def cmd_chatsearch(rest):
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--server": 0, "--type": 1, "--limit": 1})
    if not p:
        return out("usage: chatsearch QUERY [--server] [--type bot|channel] [--limit N]")
    tf = {"@type": "searchChatTypeFilter" + o["--type"].capitalize()} if o.get("--type") else None
    r = request({"@type": "searchChatsOnServer" if o.get("--server") else "searchChats", "query": " ".join(p),
                 "type_filter": tf, "limit": int(o.get("--limit", 20))})
    if check(r):
        print_chats(r, "chat(s) found")


def cmd_recentfound(rest):
    p = shlex.split(rest) if rest.strip() else []
    if p and p[0] in ("add", "rm") and len(p) == 2:
        chat = resolve_chat(p[1])
        if chat is not None:
            check(request({"@type": "addRecentlyFoundChat" if p[0] == "add" else "removeRecentlyFoundChat",
                           "chat_id": chat}), "recently found chat %s" % ("added" if p[0] == "add" else "removed"))
    elif p and p[0] == "clear":
        check(request({"@type": "clearRecentlyFoundChats"}), "recently found chats cleared")
    else:
        r = request({"@type": "searchRecentlyFoundChats", "query": " ".join(p), "type_filter": None, "limit": 20})
        if check(r):
            print_chats(r, "recently found chat(s)")


def topchats_remove(arg):
    p = shlex.split(arg)
    if len(p) != 2 or p[0] not in TOP_CATEGORIES:
        return out("usage: topchats remove CATEGORY CHAT   (CATEGORY: %s)" % " ".join(TOP_CATEGORIES))
    chat = resolve_chat(p[1])
    if chat is not None:
        check(request({"@type": "removeTopChat", "category": {"@type": "topChatCategory" + TOP_CATEGORIES[p[0]]},
                       "chat_id": chat}), "removed from top chats")


def cmd_similar(rest):
    chat, p = chat_args(rest, 1, "similar CHAT   (channels like this one)")
    if chat is None:
        return
    r = request({"@type": "getChatSimilarChats", "chat_id": chat})
    if check(r):
        print_chats(r, "similar chat(s)")
    c = request({"@type": "getChatSimilarChatCount", "chat_id": chat, "return_local": False})
    if check(c):
        out("similar chat count: %s" % c.get("count"))


def cmd_checkusername(rest):
    p = shlex.split(rest) if rest.strip() else []
    if not p:
        return out("usage: checkusername NAME [CHAT]   (CHAT: a chat you own; without it a new chat)")
    chat = resolve_chat(p[1]) if len(p) > 1 else 0
    if chat is None:
        return
    r = request({"@type": "checkChatUsername", "chat_id": chat, "username": p[0].lstrip("@")})
    if check(r):
        out("username %s: %s" % (p[0], r["@type"][len("checkChatUsernameResult"):].lower()))


def cmd_mypublic(rest):
    p = shlex.split(rest) if rest.strip() else []
    r = request({"@type": "getCreatedPublicChats", "type": {"@type": "publicChatTypeIsLocationBased" if "--location" in p
                                                            else "publicChatTypeHasUsername"}})
    if check(r):
        print_chats(r, "public chat(s)")


def cmd_discussion(rest):
    usage = "usage: discussion groups | discussion CHAT GROUP|off   (CHAT a channel you own, GROUP its discussion group)"
    p = shlex.split(rest) if rest.strip() else []
    if p == ["groups"]:
        r = request({"@type": "getSuitableDiscussionChats"})
        if check(r):
            print_chats(r, "suitable discussion group(s)")
    elif len(p) == 2:
        chat = resolve_chat(p[0])
        other = 0 if p[1] == "off" else resolve_chat(p[1])
        if chat is not None and other is not None:
            check(request({"@type": "setChatDiscussionGroup", "chat_id": chat, "discussion_chat_id": other}),
                  "discussion group %s" % ("removed" if p[1] == "off" else "set"))
    else:
        out(usage)


def cmd_inactive(rest):
    r = request({"@type": "getInactiveSupergroupChats"})
    if check(r):
        print_chats(r, "inactive chat(s)")


def cmd_commongroups(rest):
    p = shlex.split(rest) if rest.strip() else []
    uid = user_ref(p[0]) if p else None
    if uid is None:
        return out("usage: commongroups USER [N]") if not p else None
    r = request({"@type": "getGroupsInCommon", "user_id": uid, "offset_chat_id": 0, "limit": int(p[1]) if len(p) > 1 else 50})
    if check(r):
        print_chats(r, "group(s) in common")


def cmd_protect(rest):
    chat, p = chat_args(rest, 2, "protect CHAT on|off   (no forwarding or saving of the chat's messages)")
    if chat is not None:
        check(request({"@type": "toggleChatHasProtectedContent", "chat_id": chat, "has_protected_content": onoff(p[1])}),
              "protected content %s" % p[1])


def cmd_translatable(rest):
    chat, p = chat_args(rest, 2, "translatable CHAT on|off")
    if chat is not None:
        check(request({"@type": "toggleChatIsTranslatable", "chat_id": chat, "is_translatable": onoff(p[1])}),
              "translation %s" % p[1])


def cmd_chatreactions(rest):
    chat, p = chat_args(rest, 2, "chatreactions CHAT all|none|EMOJI... [--max N]")
    if chat is None:
        return
    p, o = split_opts(p, {"--max": 1})
    mx = int(o.get("--max", 1))
    if p[1] == "all":
        ar = {"@type": "chatAvailableReactionsAll", "max_reaction_count": mx}
    else:
        ar = {"@type": "chatAvailableReactionsSome", "max_reaction_count": mx,
              "reactions": [] if p[1] == "none" else [reaction_type(x) for x in p[1:]]}
    check(request({"@type": "setChatAvailableReactions", "chat_id": chat, "available_reactions": ar}),
          "available reactions set")


def group_upgrade(arg):
    chat, p = chat_args(arg, 1, "group upgrade CHAT")
    if chat is not None:
        r = request({"@type": "upgradeBasicGroupChatToSupergroupChat", "chat_id": chat})
        if check(r):
            out("upgraded: supergroup chat %s" % r.get("id"))
            publish("chat", r.get("id"))


def cmd_defaultttl(rest):
    t = rest.strip()
    if t:
        check(request({"@type": "setDefaultMessageAutoDeleteTime", "message_auto_delete_time": {
            "@type": "messageAutoDeleteTime", "time": 0 if t == "off" else int(t)}}), "default auto-delete set")
    r = request({"@type": "getDefaultMessageAutoDeleteTime"})
    if check(r):
        out("default auto-delete: %s s" % r.get("time"))


def notify_exceptions(arg):
    p = shlex.split(arg)
    if len(p) != 1 or p[0] not in SCOPES:
        return out("usage: notify exceptions private|group|channel")
    r = request({"@type": "getChatNotificationSettingsExceptions", "scope": {"@type": SCOPES[p[0]]}, "compare_sound": False})
    if check(r):
        print_chats(r, "chat(s) with their own settings")


def reaction_source(v):
    return {"@type": "reactionNotificationSource" + {"none": "None", "contacts": "Contacts", "all": "All"}[v]}


def notify_reactions(arg):
    usage = "usage: notify reactions [messages=none|contacts|all] [stories=...] [polls=...] [sound=ID] [preview=on|off]"
    a = cur()
    p = shlex.split(arg)
    if p:
        base = (a.cache.get("updateReactionNotificationSettings") or {}).get("notification_settings") or {}
        new = {"@type": "reactionNotificationSettings", "message_reaction_source": reaction_source("contacts"),
               "story_reaction_source": reaction_source("contacts"), "poll_vote_source": reaction_source("contacts"),
               "sound_id": 0, "show_preview": True}
        new.update({k: v for k, v in base.items() if not k.startswith("@")})
        for tk in p:
            k, _, v = tk.partition("=")
            if k in ("messages", "stories", "polls") and v in ("none", "contacts", "all"):
                new[{"messages": "message_reaction_source", "stories": "story_reaction_source",
                     "polls": "poll_vote_source"}[k]] = reaction_source(v)
            elif k == "sound" and v.isdigit():
                new["sound_id"] = int(v)
            elif k == "preview" and v in ("on", "off"):
                new["show_preview"] = v == "on"
            else:
                return out(usage)
        if not check(request({"@type": "setReactionNotificationSettings", "notification_settings": new})):
            return
        time.sleep(1)
    s = (a.cache.get("updateReactionNotificationSettings") or {}).get("notification_settings")
    if s:
        out("reaction notifications: messages=%s stories=%s polls=%s sound=%s preview=%s" % (
            s["message_reaction_source"]["@type"][len("reactionNotificationSource"):].lower(),
            s["story_reaction_source"]["@type"][len("reactionNotificationSource"):].lower(),
            s["poll_vote_source"]["@type"][len("reactionNotificationSource"):].lower(), s.get("sound_id"),
            "on" if s.get("show_preview") else "off"))
    else:
        out("reaction notifications: no update seen yet")


def pinchat_reorder(arg):
    p = shlex.split(arg)
    lst = "main"
    if p and p[0] in ("main", "archive"):
        lst, p = p[0], p[1:]
    ids = []
    for ref in p:
        c = resolve_chat(ref)
        if c is None:
            return
        ids.append(c)
    check(request({"@type": "setPinnedChats", "chat_list": chat_list_arg(lst), "chat_ids": ids}), "pinned chats reordered")


def cmd_hidebar(rest):
    chat, p = chat_args(rest, 1, "hidebar CHAT   (hide the spam / add-contact bar of a chat)")
    if chat is not None:
        check(request({"@type": "removeChatActionBar", "chat_id": chat}), "action bar removed")



# -- forum topics

def topic_args(arg, usage, n=2):
    chat, p = chat_args(arg, n, usage)
    return (chat, p) if chat is not None else (None, None)


def topic_info(arg):
    chat, p = topic_args(arg, "topic info CHAT TOPIC")
    if chat is None:
        return
    r = request({"@type": "getForumTopic", "chat_id": chat, "forum_topic_id": int(p[1])})
    if check(r):
        i = r["info"]
        out("topic %s %r%s%s%s%s unread=%s mentions=%s reactions=%s mute_for=%s" % (
            i["forum_topic_id"], i.get("name"), " general" if i.get("is_general") else "",
            " closed" if i.get("is_closed") else "", " hidden" if i.get("is_hidden") else "",
            " pinned" if r.get("is_pinned") else "", r.get("unread_count"), r.get("unread_mention_count"),
            r.get("unread_reaction_count"), (r.get("notification_settings") or {}).get("mute_for")))


def topic_history(arg):
    chat, p = topic_args(arg, "topic history CHAT TOPIC [N]")
    if chat is None:
        return
    r = request({"@type": "getForumTopicHistory", "chat_id": chat, "forum_topic_id": int(p[1]), "from_message_id": 0,
                 "offset": 0, "limit": int(p[2]) if len(p) > 2 else 20})
    if check(r):
        for m in reversed(r.get("messages", [])):
            show_message(m)
        out("%d message(s)" % len(r.get("messages", [])))


def topic_link(arg):
    chat, p = topic_args(arg, "topic link CHAT TOPIC")
    if chat is not None:
        r = request({"@type": "getForumTopicLink", "chat_id": chat, "forum_topic_id": int(p[1])})
        if check(r):
            out("link: %s%s" % (r.get("link"), " (public)" if r.get("is_public") else ""))


def topic_pin(arg, pin=True):
    chat, p = topic_args(arg, "topic pin|unpin CHAT TOPIC")
    if chat is not None:
        check(request({"@type": "toggleForumTopicIsPinned", "chat_id": chat, "forum_topic_id": int(p[1]),
                       "is_pinned": pin}), "topic pinned" if pin else "topic unpinned")


def topic_reorder(arg):
    chat, p = topic_args(arg, "topic reorder CHAT TOPIC...")
    if chat is not None:
        check(request({"@type": "setPinnedForumTopics", "chat_id": chat, "forum_topic_ids": [int(x) for x in p[1:]]}),
              "pinned topics set")


def topic_notify(arg):
    chat, p = topic_args(arg, "topic notify CHAT TOPIC [mute=SECONDS|off|default] [sound=ID] [preview=on|off]", 3)
    if chat is None:
        return
    r = request({"@type": "getForumTopic", "chat_id": chat, "forum_topic_id": int(p[1])})
    if not check(r):
        return
    base = r.get("notification_settings") or {}
    new = parse_notify(p[2:], base, True)
    if new is not None:
        check(request({"@type": "setForumTopicNotificationSettings", "chat_id": chat, "forum_topic_id": int(p[1]),
                       "notification_settings": new}), "topic notification settings set")


def topic_hidegeneral(arg):
    chat, p = topic_args(arg, "topic hidegeneral CHAT on|off")
    if chat is not None:
        check(request({"@type": "toggleGeneralForumTopicIsHidden", "chat_id": chat, "is_hidden": onoff(p[1])}),
              "general topic %s" % ("hidden" if p[1] == "on" else "shown"))


def topic_readall(arg, what):
    chat, p = topic_args(arg, "topic read%ss|reactions|unpinall CHAT TOPIC" % what)
    if chat is None:
        return
    t = {"mention": "readAllForumTopicMentions", "reaction": "readAllForumTopicReactions",
         "unpin": "unpinAllForumTopicMessages"}[what]
    check(request({"@type": t, "chat_id": chat, "forum_topic_id": int(p[1])}), "done")


# -- chat folders

def folder_suggested(arg):
    r = request({"@type": "getRecommendedChatFolders"})
    if check(r):
        for f in r.get("chat_folders", []):
            out("suggested %r  %s" % (fmt_ft(f["folder"].get("name", {}).get("text")
                                              if isinstance(f["folder"].get("name"), dict) else f["folder"].get("name")),
                                      f.get("description")))
        out("%d suggested folder(s)" % len(r.get("chat_folders", [])))


def folder_tags(arg):
    p = shlex.split(arg)
    if len(p) != 1:
        return out("usage: folder tags on|off")
    check(request({"@type": "toggleChatFolderTags", "are_tags_enabled": onoff(p[0])}), "folder tags %s" % p[0])


def folder_count(arg):
    p = shlex.split(arg)
    if len(p) != 1 or not p[0].isdigit():
        return out("usage: folder count ID")
    f = request({"@type": "getChatFolder", "chat_folder_id": int(p[0])})
    if check(f):
        f.pop("@extra", None)
        f.pop("@client_id", None)
        r = request({"@type": "getChatFolderChatCount", "folder": f})
        if check(r):
            out("folder %s has %s chat(s)" % (p[0], r.get("count")))


# -- supergroup and channel settings (channel SUB ...)

def sg_chat(arg, n, usage):
    chat, p = chat_args(arg, n, usage)
    sg = supergroup_id(chat) if chat is not None else None
    return (sg, p, chat) if sg else (None, None, None)


def chan_toggle(request_type, field, usage, label, extra=None):
    def run(arg):
        sg, p, chat = sg_chat(arg, 2, usage)
        if sg:
            req = {"@type": request_type, "supergroup_id": sg, field: onoff(p[1])}
            req.update(extra or {})
            check(request(req), "%s %s" % (label, p[1]))
    return run


def chan_sign(arg):
    sg, p, chat = sg_chat(arg, 2, "channel sign CHAT on|off [names]   (names: show the sender's name too)")
    if sg:
        check(request({"@type": "toggleSupergroupSignMessages", "supergroup_id": sg, "sign_messages": onoff(p[1]),
                       "show_message_sender": "names" in p[2:]}), "signatures %s" % p[1])


def chan_history(arg):
    sg, p, chat = sg_chat(arg, 2, "channel history CHAT visible|hidden   (history for new members)")
    if sg and p[1] in ("visible", "hidden"):
        check(request({"@type": "toggleSupergroupIsAllHistoryAvailable", "supergroup_id": sg,
                       "is_all_history_available": p[1] == "visible"}), "history %s for new members" % p[1])


def chan_gigagroup(arg):
    sg, p, chat = sg_chat(arg, 1, "channel gigagroup CHAT   (broadcast group: irreversible)")
    if sg:
        check(request({"@type": "toggleSupergroupIsBroadcastGroup", "supergroup_id": sg}), "converted to broadcast group")


def chan_reportspam(arg):
    sg, p, chat = sg_chat(arg, 2, "channel reportspam CHAT MSGID...")
    if sg:
        check(request({"@type": "reportSupergroupSpam", "supergroup_id": sg, "message_ids": [int(x) for x in p[1:]]}),
              "reported as spam")


def chan_notspam(arg):
    sg, p, chat = sg_chat(arg, 2, "channel notspam CHAT MSGID   (report an anti-spam false positive)")
    if sg:
        check(request({"@type": "reportSupergroupAntiSpamFalsePositive", "supergroup_id": sg, "message_id": int(p[1])}),
              "false positive reported")


def chan_usernames(arg):
    usage = "channel usernames CHAT toggle NAME on|off | reorder NAME... | off"
    sg, p, chat = sg_chat(arg, 2, usage)
    if not sg:
        return
    if p[1] == "toggle" and len(p) == 4:
        check(request({"@type": "toggleSupergroupUsernameIsActive", "supergroup_id": sg, "username": p[2],
                       "is_active": onoff(p[3])}), "username %s %s" % (p[2], p[3]))
    elif p[1] == "reorder" and len(p) > 2:
        check(request({"@type": "reorderSupergroupActiveUsernames", "supergroup_id": sg, "usernames": p[2:]}),
              "usernames reordered")
    elif p[1] == "off":
        check(request({"@type": "disableAllSupergroupUsernames", "supergroup_id": sg}), "all usernames disabled")
    else:
        out("usage: " + usage)


def chan_linkcounts(arg):
    chat, p = chat_args(arg, 1, "channel linkcounts CHAT   (invite links per administrator)")
    if chat is not None:
        r = request({"@type": "getChatInviteLinkCounts", "chat_id": chat})
        if check(r):
            for c in r.get("invite_link_counts", []):
                out("admin %s %s: %s link(s), %s revoked" % (c["user_id"], user_name(c["user_id"]),
                                                              c.get("invite_link_count"),
                                                              c.get("revoked_invite_link_count")))
            out("%d administrator(s) with links" % len(r.get("invite_link_counts", [])))


def chan_linkmembers(arg):
    chat, p = chat_args(arg, 2, "channel linkmembers CHAT LINK   (who joined through the link)")
    if chat is not None:
        r = request({"@type": "getChatInviteLinkMembers", "chat_id": chat, "invite_link": p[1],
                     "only_with_expired_subscription": False, "offset_member": None, "limit": 50})
        if check(r):
            for m in r.get("members", []):
                out("member %s %s joined=%s" % (m["user_id"], user_name(m["user_id"]), date_text(m.get("joined_chat_date"))))
            out("%d member(s) of %s" % (len(r.get("members", [])), r.get("total_count")))


def chan_deleterevoked(arg):
    chat, p = chat_args(arg, 1, "channel deleterevoked CHAT [USER]   (default: your own)")
    if chat is not None:
        check(request({"@type": "deleteAllRevokedChatInviteLinks", "chat_id": chat,
                       "creator_user_id": int(p[1]) if len(p) > 1 else state["me"]["id"]}), "revoked links deleted")


def chan_newprimary(arg):
    chat, p = chat_args(arg, 1, "channel newprimary CHAT   (revoke the primary link and make a new one)")
    if chat is not None:
        r = request({"@type": "replacePrimaryChatInviteLink", "chat_id": chat})
        if check(r):
            out("new primary link: %s" % r.get("invite_link"))


def chan_viewastopics(arg):
    chat, p = chat_args(arg, 2, "channel viewastopics CHAT on|off   (a forum as a list of topics or as one chat)")
    if chat is not None:
        check(request({"@type": "toggleChatViewAsTopics", "chat_id": chat, "view_as_topics": onoff(p[1])}),
              "view as topics %s" % p[1])


def chan_canowner(arg):
    r = request({"@type": "canTransferOwnership"})
    if check(r):
        out("can transfer ownership: %s" % r["@type"][len("canTransferOwnershipResult"):].lower())


def chan_ownerafter(arg):
    chat, p = chat_args(arg, 1, "channel ownerafter CHAT   (who becomes the owner when you leave)")
    if chat is not None:
        r = request({"@type": "getChatOwnerAfterLeaving", "chat_id": chat})
        if check(r):
            out("owner after leaving: %s %s" % (r.get("id"), user_name(r["id"])))


CHAN_EXTRA = {
    "sign": chan_sign,
    "jointosend": chan_toggle("toggleSupergroupJoinToSendMessages", "join_to_send_messages",
                              "channel jointosend CHAT on|off", "join to send"),
    "joinrequest": chan_toggle("toggleSupergroupJoinByRequest", "join_by_request", "channel joinrequest CHAT on|off",
                               "join by request", {"guard_bot_user_id": 0, "apply_to_invite_links": False}),
    "history": chan_history,
    "antispam": chan_toggle("toggleSupergroupHasAggressiveAntiSpamEnabled", "has_aggressive_anti_spam_enabled",
                            "channel antispam CHAT on|off", "aggressive anti-spam"),
    "gigagroup": chan_gigagroup, "reportspam": chan_reportspam, "notspam": chan_notspam, "usernames": chan_usernames,
    "linkcounts": chan_linkcounts, "linkmembers": chan_linkmembers, "deleterevoked": chan_deleterevoked,
    "newprimary": chan_newprimary, "viewastopics": chan_viewastopics, "canowner": chan_canowner,
    "ownerafter": chan_ownerafter,
}


# -- contacts

def contact_addid(arg):
    p, o = split_opts(shlex.split(arg) if arg else [], {"--share": 0})
    if len(p) < 2:
        return out("usage: contact addid USER_ID FIRST [LAST] [--share]   (--share also sends your phone number)")
    uid = user_ref(p[0])
    if uid is not None:
        check(request({"@type": "addContact", "user_id": uid, "contact": {
            "@type": "importedContact", "phone_number": "", "first_name": p[1], "last_name": " ".join(p[2:]),
            "note": ftext("")}, "share_phone_number": bool(o.get("--share"))}), "contact added")


def contact_note(arg):
    p = shlex.split(arg) if arg else []
    uid = user_ref(p[0]) if p else None
    if uid is None:
        return out("usage: contact note USER [TEXT]   (no text clears the note)") if not p else None
    check(request({"@type": "setUserNote", "user_id": uid, "note": ftext(" ".join(p[1:]))}),
          "note set" if len(p) > 1 else "note cleared")


def contact_imported(arg):
    r = request({"@type": "getImportedContactCount"})
    if check(r):
        out("imported contacts: %s" % r.get("count"))


def contact_reset(arg):
    check(request({"@type": "clearImportedContacts"}), "imported contacts cleared")


def contact_link(arg):
    r = request({"@type": "getUserLink"})
    if check(r):
        out("user link: %s (expires in %s s)" % (r.get("url"), r.get("expires_in")))


def contact_importlink(arg):
    t = arg.strip().rstrip("/").rsplit("/", 1)[-1]
    if not t:
        return out("usage: contact importlink TOKEN|URL")
    r = request({"@type": "searchUserByToken", "token": t})
    if check(r):
        out("user %s %s" % (r.get("id"), user_name(r["id"])))
        publish("user", r.get("id"))


def contact_photo(arg):
    spec = dict(PHOTO_SPEC)
    spec["--suggest"] = 0
    p, o = split_opts(shlex.split(arg) if arg else [], spec)
    if len(p) != (1 if (o.get("--sticker") or o.get("--emojisticker")) else 2):
        return out("usage: contact photo USER PATH [--suggest] " + PHOTO_OPTS +
                   "   (a photo only you see, or a photo suggested to the user)")
    uid, ph = user_ref(p[0]), chat_photo_input(p[1] if len(p) > 1 else None, o)
    if uid is not None and ph:
        check(request({"@type": "suggestUserProfilePhoto" if o.get("--suggest") else "setUserPersonalProfilePhoto",
                       "user_id": uid, "photo": ph}),
              "photo suggested" if o.get("--suggest") else "personal photo set")


def contact_suggestbirthday(arg):
    p = shlex.split(arg) if arg else []
    m = re.fullmatch(r"(?:(\d{4})-)?(\d{1,2})-(\d{1,2})", p[1]) if len(p) == 2 else None
    uid = user_ref(p[0]) if m else None
    if not m:
        return out("usage: contact suggestbirthday USER [YYYY-]MM-DD")
    if uid is not None:
        check(request({"@type": "suggestUserBirthdate", "user_id": uid, "birthdate": {
            "@type": "birthdate", "day": int(m.group(3)), "month": int(m.group(2)), "year": int(m.group(1) or 0)}}),
            "birthdate suggested")


def contact_share(arg):
    uid = user_ref(arg.strip()) if arg.strip() else None
    if uid is not None:
        check(request({"@type": "sharePhoneNumber", "user_id": uid}), "phone number shared")


def cmd_closefriends(rest):
    p = shlex.split(rest) if rest.strip() else []
    if p:
        ids = []
        for x in ([] if p == ["clear"] else p):
            u = user_ref(x)
            if u is None:
                return
            ids.append(u)
        if not check(request({"@type": "setCloseFriends", "user_ids": ids}), "close friends set: %d" % len(ids)):
            return
    r = request({"@type": "getCloseFriends"})
    if check(r):
        print_users(r, "close friend(s)")


def cmd_findphone(rest):
    if not rest.strip().startswith("+"):
        return out("usage: findphone +PHONE   (look the user up by phone number, without adding a contact)")
    r = request({"@type": "searchUserByPhoneNumber", "phone_number": rest.strip(), "only_local": False})
    if check(r):
        out("user %s %s" % (r.get("id"), user_name(r["id"])))
        publish("user", r.get("id"))


# -- account settings

def cmd_archivesettings(rest):
    keys = {"new_unknown": "archive_and_mute_new_chats_from_unknown_users", "keep_unmuted": "keep_unmuted_chats_archived",
            "keep_folders": "keep_chats_from_folders_archived"}
    r = request({"@type": "getArchiveChatListSettings"})
    if not check(r):
        return
    s = {k: v for k, v in r.items() if not k.startswith("@")}
    p = shlex.split(rest) if rest.strip() else []
    if p:
        for tk in p:
            k, _, v = tk.partition("=")
            if k not in keys or v not in ("on", "off"):
                return out("usage: archivesettings [new_unknown=on|off] [keep_unmuted=on|off] [keep_folders=on|off]")
            s[keys[k]] = v == "on"
        s["@type"] = "archiveChatListSettings"
        if not check(request({"@type": "setArchiveChatListSettings", "settings": s})):
            return
        r = request({"@type": "getArchiveChatListSettings"})
        if not check(r):
            return
    out("archive settings: " + " ".join("%s=%s" % (k, "on" if r.get(v) else "off") for k, v in keys.items()))


def privacy_readdate(arg):
    p = shlex.split(arg) if arg else []
    if p:
        check(request({"@type": "setReadDatePrivacySettings", "settings": {"@type": "readDatePrivacySettings",
                                                                          "show_read_date": onoff(p[0])}}))
    r = request({"@type": "getReadDatePrivacySettings"})
    if check(r):
        out("read date shown to others: %s" % ("on" if r.get("show_read_date") else "off"))


def privacy_newchats(arg):
    p = shlex.split(arg) if arg else []
    if p:
        check(request({"@type": "setNewChatPrivacySettings", "settings": {
            "@type": "newChatPrivacySettings", "allow_new_chats_from_unknown_users": onoff(p[0]),
            "incoming_paid_message_star_count": 0}}))
    r = request({"@type": "getNewChatPrivacySettings"})
    if check(r):
        out("new chats from unknown users: %s" % ("on" if r.get("allow_new_chats_from_unknown_users") else "off"))


LANG_OPTIONS = {"localization_target": "android", "language_pack_id": "en"}


def lang_setup(pack=None):
    """TDLib needs three options before it talks langpack.*; set them once per account."""
    a = cur()
    if getattr(a, "lang_ready", False) and not pack:
        return True
    opts = {"language_pack_database_path": os.path.join(a.dir, "langpack.db"), "localization_target": "android",
            "language_pack_id": pack or LANG_OPTIONS["language_pack_id"]}
    for k, v in opts.items():
        if is_error(request({"@type": "setOption", "name": k, "value": {"@type": "optionValueString", "value": v}})):
            out("cannot set option " + k)
            return False
    a.lang_ready = True
    return True


def cmd_lang(rest):
    usage = "usage: lang list | info ID | strings ID KEY... | sync ID | use ID"
    p = shlex.split(rest) if rest.strip() else []
    if not p or not lang_setup():
        return out(usage) if not p else None
    sub = p[0]
    if sub == "list":
        r = request({"@type": "getLocalizationTargetInfo", "only_local": False})
        if check(r):
            for x in r.get("language_packs", []):
                out("language %s %r (%s) strings=%s%s" % (x["id"], x.get("name"), x.get("native_name"),
                                                         x.get("total_string_count"),
                                                         " official" if x.get("is_official") else ""))
            out("%d language(s)" % len(r.get("language_packs", [])))
    elif sub == "info" and len(p) == 2:
        r = request({"@type": "getLanguagePackInfo", "language_pack_id": p[1]})
        if check(r):
            out("language %s %r (%s) strings=%s translated=%s rtl=%s" % (
                r["id"], r.get("name"), r.get("native_name"), r.get("total_string_count"),
                r.get("translated_string_count"), "yes" if r.get("is_rtl") else "no"))
    elif sub == "strings" and len(p) >= 3:
        r = request({"@type": "getLanguagePackStrings", "language_pack_id": p[1], "keys": p[2:]})
        if check(r):
            for s in r.get("strings", []):
                v = s["value"]
                out("string %s = %s" % (s["key"], v.get("value", v.get("other_value", v["@type"]))))
            out("%d string(s)" % len(r.get("strings", [])))
    elif sub == "sync" and len(p) == 2:
        check(request({"@type": "synchronizeLanguagePack", "language_pack_id": p[1]}), "language pack synchronized")
    elif sub == "use" and len(p) == 2:
        if lang_setup(p[1]):
            out("language pack %s in use" % p[1])
    else:
        out(usage)


def json_text(v, depth=0):
    t = v.get("@type")
    if t in ("jsonValueString", "jsonValueNumber", "jsonValueBoolean"):
        return str(v.get("value"))
    if t == "jsonValueNull":
        return "null"
    if t == "jsonValueArray":
        return "[" + ", ".join(json_text(x) for x in v.get("values", [])) + "]"
    if t == "jsonValueObject":
        return "{" + ", ".join("%s: %s" % (m["key"], json_text(m["value"])) for m in v.get("members", [])) + "}"
    return json.dumps(v)


def cmd_appconfig(rest):
    r = request({"@type": "getApplicationConfig"})
    if not check(r):
        return
    members = {m["key"]: m["value"] for m in r.get("members", [])} if r.get("@type") == "jsonValueObject" else {}
    key = rest.strip()
    if key:
        out("%s = %s" % (key, json_text(members[key])) if key in members else "no such key %r" % key)
    else:
        out("app config: %d key(s): %s" % (len(members), " ".join(sorted(members)[:40])))


def cmd_timezones(rest):
    r = request({"@type": "getTimeZones"})
    if check(r):
        zs = r.get("time_zones", [])
        for z in zs[:int(rest) if rest.strip().isdigit() else 10]:
            out("timezone %s %s utc%+d" % (z["id"], z.get("name"), z.get("utc_time_offset", 0) // 60))
        out("%d time zone(s)" % len(zs))


def cmd_phoneinfo(rest):
    if not rest.strip():
        return out("usage: phoneinfo PREFIX   (country of a phone number prefix, digits only)")
    r = request({"@type": "getPhoneNumberInfo", "phone_number_prefix": rest.strip().lstrip("+")})
    if check(r):
        c = r.get("country") or {}
        out("phone info: country=%s (%s) calling code=%s formatted=%s" % (c.get("name"), c.get("country_code"),
                                                                           r.get("country_calling_code"),
                                                                           r.get("formatted_phone_number")))


def cmd_option(rest):
    p = shlex.split(rest) if rest.strip() else []
    if not p:
        return out("usage: option NAME [VALUE]   (VALUE: true|false, a number, or text; no value reads it)")
    if len(p) > 1:
        v = " ".join(p[1:])
        val = {"@type": "optionValueBoolean", "value": v == "true"} if v in ("true", "false") else \
            {"@type": "optionValueInteger", "value": v} if re.fullmatch(r"-?\d+", v) else \
            {"@type": "optionValueString", "value": v}
        if not check(request({"@type": "setOption", "name": p[0], "value": val})):
            return
    r = request({"@type": "getOption", "name": p[0]})
    if check(r):
        v = r.get("value", "(empty)") if r["@type"] != "optionValueEmpty" else "(empty)"
        out("option %s = %s" % (p[0], str(v).lower() if isinstance(v, bool) else v))


def cmd_registerdevice(rest):
    p = shlex.split(rest) if rest.strip() else []
    if not p:
        return out("usage: registerdevice TOKEN   (a Firebase token; the server only stores it)")
    r = request({"@type": "registerDevice", "device_token": {"@type": "deviceTokenFirebaseCloudMessaging", "token": p[0],
                                                             "encrypt": False}, "other_user_ids": []})
    if check(r):
        out("device registered: receiver id %s" % r.get("id"))


AUTOSAVE_SCOPES = {"private": "autosaveSettingsScopePrivateChats", "group": "autosaveSettingsScopeGroupChats",
                   "channel": "autosaveSettingsScopeChannelChats"}


def cmd_autosave(rest):
    usage = "usage: autosave [show] | set private|group|channel|CHAT [photos=on|off] [videos=on|off] [maxvideo=BYTES] | clear"
    p = shlex.split(rest) if rest.strip() else ["show"]
    if p[0] == "show":
        r = request({"@type": "getAutosaveSettings"})
        if check(r):
            for k in ("private_chat_settings", "group_settings", "channel_settings"):
                s = r.get(k) or {}
                out("%s: photos=%s videos=%s max_video=%s" % (k[:-len("_settings")].replace("_chat", ""),
                                                              "on" if s.get("autosave_photos") else "off",
                                                              "on" if s.get("autosave_videos") else "off",
                                                              s.get("max_video_file_size")))
            for e in r.get("exceptions", []):
                out("exception chat %s: photos=%s videos=%s" % (e["chat_id"], "on" if e["settings"].get("autosave_photos")
                                                                else "off", "on" if e["settings"].get("autosave_videos") else "off"))
            out("%d exception(s)" % len(r.get("exceptions", [])))
    elif p[0] == "clear":
        check(request({"@type": "clearAutosaveSettingsExceptions"}), "autosave exceptions cleared")
    elif p[0] == "set" and len(p) >= 3:
        if p[1] in AUTOSAVE_SCOPES:
            scope = {"@type": AUTOSAVE_SCOPES[p[1]]}
        else:
            chat = resolve_chat(p[1])
            if chat is None:
                return
            scope = {"@type": "autosaveSettingsScopeChat", "chat_id": chat}
        s = {"@type": "scopeAutosaveSettings", "autosave_photos": False, "autosave_videos": False,
             "max_video_file_size": 10 * 1024 * 1024}
        for tk in p[2:]:
            k, _, v = tk.partition("=")
            if k == "photos" and v in ("on", "off"):
                s["autosave_photos"] = v == "on"
            elif k == "videos" and v in ("on", "off"):
                s["autosave_videos"] = v == "on"
            elif k == "maxvideo" and v.isdigit():
                s["max_video_file_size"] = int(v)
            else:
                return out(usage)
        check(request({"@type": "setAutosaveSettings", "scope": scope, "settings": s}), "autosave settings set")
    else:
        out(usage)


def cmd_autodownload(rest):
    usage = "usage: autodownload wifi|mobile|roaming on|off [maxphoto=BYTES] [maxvideo=BYTES] [maxother=BYTES]"
    p = shlex.split(rest) if rest.strip() else []
    nets = {"wifi": "networkTypeWiFi", "mobile": "networkTypeMobile", "roaming": "networkTypeMobileRoaming"}
    if len(p) < 2 or p[0] not in nets:
        return out(usage)
    s = {"@type": "autoDownloadSettings", "is_auto_download_enabled": onoff(p[1]), "max_photo_file_size": 1048576,
         "max_video_file_size": 10485760, "max_other_file_size": 10485760, "video_upload_bitrate": 0,
         "preload_large_videos": False, "preload_next_audio": False, "preload_stories": False,
         "use_less_data_for_calls": False}
    for tk in p[2:]:
        k, _, v = tk.partition("=")
        key = {"maxphoto": "max_photo_file_size", "maxvideo": "max_video_file_size",
               "maxother": "max_other_file_size"}.get(k)
        if not key or not v.isdigit():
            return out(usage)
        s[key] = int(v)
    check(request({"@type": "setAutoDownloadSettings", "settings": s, "type": {"@type": nets[p[0]]}}),
          "auto-download %s %s" % (p[0], p[1]))


def sessions_confirm(arg):
    if not arg.strip().isdigit():
        return out("usage: sessions confirm SESSION_ID   (confirm a new session that is waiting)")
    check(request({"@type": "confirmSession", "session_id": arg.strip()}), "session confirmed")


def cmd_usernames(rest):
    usage = "usage: usernames | toggle NAME on|off | reorder NAME..."
    p = shlex.split(rest) if rest.strip() else []
    if p[:1] == ["toggle"] and len(p) == 3:
        check(request({"@type": "toggleUsernameIsActive", "username": p[1], "is_active": onoff(p[2])}),
              "username %s %s" % (p[1], p[2]))
    elif p[:1] == ["reorder"] and len(p) > 1:
        check(request({"@type": "reorderActiveUsernames", "usernames": p[1:]}), "usernames reordered")
    elif not p:
        u = request({"@type": "getMe"})
        us = u.get("usernames") or {}
        out("usernames: active=%s disabled=%s editable=%s" % (us.get("active_usernames") or [],
                                                              us.get("disabled_usernames") or [],
                                                              us.get("editable_username") or "-"))
    else:
        out(usage)


PROFILE_TABS = ("posts", "gifts", "media", "files", "links", "music", "voice", "gifs")


def cmd_maintab(rest):
    t = rest.strip()
    if t:
        if t not in PROFILE_TABS:
            return out("usage: maintab [%s]" % "|".join(PROFILE_TABS))
        if not check(request({"@type": "setMainProfileTab", "main_profile_tab": {"@type": "profileTab" + t.capitalize()}})):
            return
    r = request({"@type": "getUserFullInfo", "user_id": state["me"]["id"]})
    if check(r):
        out("main profile tab: %s" % ((r.get("main_profile_tab") or {}).get("@type", "none")[len("profileTab"):].lower()
                                       or "none"))


def cmd_music(rest):
    usage = "usage: music list [USER] | add PATH [--title T] [--performer P] | rm FILE_ID | check FILE_ID"
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--title": 1, "--performer": 1})
    if not p:
        return out(usage)
    if p[0] == "list":
        uid = user_ref(p[1]) if len(p) > 1 else state["me"]["id"]
        if uid is None:
            return
        r = request({"@type": "getUserProfileAudios", "user_id": uid, "offset": 0, "limit": 50})
        if check(r):
            for a in r.get("audios", []):
                out("audio file=%s %s - %s" % ((a.get("audio") or {}).get("id"), a.get("performer"), a.get("title")))
                publish("file", (a.get("audio") or {}).get("id"), False)
            out("%d audio(s) (total %s)" % (len(r.get("audios", [])), r.get("total_count")))
    elif p[0] == "add" and len(p) == 2:
        f = file_input(p[1])
        if f:
            check(request({"@type": "addProfileAudio", "audio": {
                "@type": "inputAudio", "audio": f, "album_cover_thumbnail": None, "duration": 0,
                "title": o.get("--title", ""), "performer": o.get("--performer", "")}}), "audio added to the profile")
    elif p[0] in ("rm", "check") and len(p) == 2:
        if p[0] == "rm":
            check(request({"@type": "removeProfileAudio", "file_id": int(p[1])}), "audio removed from the profile")
        else:
            r = request({"@type": "isProfileAudio", "file_id": int(p[1])})
            if check(r):
                out("profile audio: %s" % ("yes" if r["@type"] == "ok" else r["@type"]))
    else:
        out(usage)


def cmd_color(rest):
    usage = "usage: color ID [EMOJI_ID] | color profile ID [EMOJI_ID] | color chat CHAT ID [EMOJI_ID]   (ID 0 to 6 are free)"
    p = shlex.split(rest) if rest.strip() else []
    if p and p[0] == "profile" and len(p) in (2, 3):
        check(request({"@type": "setProfileAccentColor", "profile_accent_color_id": int(p[1]),
                       "profile_background_custom_emoji_id": int(p[2]) if len(p) > 2 else 0}), "profile color set")
    elif p and p[0] == "chat" and len(p) in (3, 4):
        chat = resolve_chat(p[1])
        if chat is not None:
            check(request({"@type": "setChatAccentColor", "chat_id": chat, "accent_color_id": int(p[2]),
                           "background_custom_emoji_id": int(p[3]) if len(p) > 3 else 0}), "chat color set")
    elif p and len(p) in (1, 2) and p[0].isdigit():
        check(request({"@type": "setAccentColor", "accent_color_id": int(p[0]),
                       "background_custom_emoji_id": int(p[1]) if len(p) > 1 else 0}), "name color set")
    else:
        out(usage)



# -- files and media

def file_text(f):
    lo, rm = f.get("local") or {}, f.get("remote") or {}
    return "file %s size=%s expected=%s local=%s downloaded=%s downloading=%s completed=%s uploading=%s uploaded=%s upload_done=%s remote=%s" % (
        f.get("id"), f.get("size"), f.get("expected_size"), lo.get("path") or "-", lo.get("downloaded_size"),
        "yes" if lo.get("is_downloading_active") else "no", "yes" if lo.get("is_downloading_completed") else "no",
        "yes" if rm.get("is_uploading_active") else "no", rm.get("uploaded_size"),
        "yes" if rm.get("is_uploading_completed") else "no", "yes" if rm.get("id") else "no")


def cmd_fileinfo(rest):
    if not rest.strip().isdigit():
        return out("usage: fileinfo FILE_ID")
    r = request({"@type": "getFile", "file_id": int(rest)})
    if check(r):
        out(file_text(r))


def cmd_canceldownload(rest):
    p = rest.split()
    if not p or not p[0].isdigit():
        return out("usage: canceldownload FILE_ID [--pending]   (--pending: only if it has not started)")
    check(request({"@type": "cancelDownloadFile", "file_id": int(p[0]), "only_if_pending": "--pending" in p}),
          "download cancelled")


def cmd_deletefile(rest):
    if not rest.strip().isdigit():
        return out("usage: deletefile FILE_ID   (the local copy)")
    check(request({"@type": "deleteFile", "file_id": int(rest)}), "local file deleted")


def cmd_storage(rest):
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--ttl": 1, "--size": 1, "--count": 1})
    sub = p[0] if p else "stats"
    if sub == "fast":
        r = request({"@type": "getStorageStatisticsFast"})
        if check(r):
            out("storage: files=%s bytes (%s file(s)) database=%s log=%s" % (r.get("files_size"), r.get("file_count"),
                                                                           r.get("database_size"), r.get("log_size")))
    elif sub == "db":
        r = request({"@type": "getDatabaseStatistics"})
        if check(r):
            out("database statistics: %d line(s)" % len((r.get("statistics") or "").splitlines()))
    elif sub == "optimize":
        r = request({"@type": "optimizeStorage", "size": int(o.get("--size", -1)), "ttl": int(o.get("--ttl", -1)),
                     "count": int(o.get("--count", -1)), "immunity_delay": -1, "file_types": [], "chat_ids": [],
                     "exclude_chat_ids": [], "return_deleted_file_statistics": True, "chat_limit": 5})
        if check(r):
            out("optimized: removed %s byte(s) in %s file(s)" % (r.get("size"), r.get("count")))
    elif sub == "stats":
        r = request({"@type": "getStorageStatistics", "chat_limit": 5})
        if check(r):
            out("storage: %s byte(s) in %s file(s), %d chat(s)" % (r.get("size"), r.get("count"), len(r.get("by_chat", []))))
    else:
        out("usage: storage [stats | fast | db | optimize [--ttl S] [--size BYTES] [--count N]]")


def cmd_netstats(rest):
    if rest.strip() == "reset":
        return check(request({"@type": "resetNetworkStatistics"}), "network statistics reset") and None
    r = request({"@type": "getNetworkStatistics", "only_current": False})
    if check(r):
        sent = sum(e.get("sent_bytes", 0) for e in r.get("entries", []))
        rec = sum(e.get("received_bytes", 0) for e in r.get("entries", []))
        out("network: %d entr(ies), file bytes sent=%s received=%s since %s" % (len(r.get("entries", [])), sent, rec,
                                                                                date_text(r.get("since_date"))))


def downloads_cmd(rest):
    usage = ("usage: downloads add FILE_ID CHAT MSGID | list [--active] [--completed] [QUERY] | pause FILE_ID|all | "
             "resume FILE_ID|all | remove FILE_ID [--cache] | clear [--active] [--completed] [--cache]")
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--active": 0, "--completed": 0, "--cache": 0})
    if not p:
        return out(usage)
    sub = p[0]
    if sub == "add" and len(p) == 4:
        chat = resolve_chat(p[2])
        if chat is not None:
            r = request({"@type": "addFileToDownloads", "file_id": int(p[1]), "chat_id": chat, "message_id": int(p[3]),
                         "priority": 1})
            if check(r):
                out("added to downloads: " + file_text(r))
    elif sub == "list":
        r = request({"@type": "searchFileDownloads", "query": " ".join(p[1:]), "only_active": bool(o.get("--active")),
                     "only_completed": bool(o.get("--completed")), "offset": "", "limit": 50})
        if check(r):
            for d in r.get("files", []):
                out("download file=%s chat=%s message=%s %s" % (d["file_id"], d["message"]["chat_id"], d["message"]["id"],
                                                                  "paused" if d.get("is_paused") else
                                                                  "done" if d.get("complete_date") else "active"))
            c = r.get("total_counts") or {}
            out("%d download(s): active=%s paused=%s completed=%s" % (len(r.get("files", [])), c.get("active_count"),
                                                                       c.get("paused_count"), c.get("completed_count")))
    elif sub in ("pause", "resume") and len(p) == 2:
        if p[1] == "all":
            check(request({"@type": "toggleAllDownloadsArePaused", "are_paused": sub == "pause"}), "all downloads " + sub + "d")
        else:
            check(request({"@type": "toggleDownloadIsPaused", "file_id": int(p[1]), "is_paused": sub == "pause"}),
                  "download " + sub + "d")
    elif sub == "remove" and len(p) == 2:
        check(request({"@type": "removeFileFromDownloads", "file_id": int(p[1]), "delete_from_cache": bool(o.get("--cache"))}),
              "removed from downloads")
    elif sub == "clear":
        check(request({"@type": "removeAllFilesFromDownloads", "only_active": bool(o.get("--active")),
                       "only_completed": bool(o.get("--completed")), "delete_from_cache": bool(o.get("--cache"))}),
              "downloads cleared")
    else:
        out(usage)


UPLOAD_TYPES = {"photo": "fileTypePhoto", "video": "fileTypeVideo", "audio": "fileTypeAudio", "document": "fileTypeDocument",
                "voice": "fileTypeVoiceNote", "animation": "fileTypeAnimation", "videonote": "fileTypeVideoNote"}


def cmd_uploadfile(rest):
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--type": 1, "--cancel": 0})
    if len(p) != 1 or o.get("--type", "document") not in UPLOAD_TYPES:
        return out("usage: uploadfile PATH [--type %s] [--cancel]   (upload without sending: preliminaryUploadFile)"
                   % "|".join(UPLOAD_TYPES))
    f = file_input(p[0])
    if not f:
        return
    r = request({"@type": "preliminaryUploadFile", "file": f, "file_type": {"@type": UPLOAD_TYPES[o.get("--type", "document")]},
                 "priority": 1})
    if not check(r):
        return
    fid = r["id"]
    publish("file", fid)
    deadline = time.time() + max(30, REQ_TIMEOUT[0])
    def finished(x):    # TDLib keeps is_uploading_completed false for a file nobody has been sent yet: uploaded_size == size
        rm = x.get("remote") or {}
        return rm.get("is_uploading_completed") or (not rm.get("is_uploading_active") and x.get("size")
                                                     and rm.get("uploaded_size", 0) >= x["size"])
    while time.time() < deadline and not finished(r):
        time.sleep(0.5)
        r = request({"@type": "getFile", "file_id": fid})
        if is_error(r):
            break
    out("upload: " + file_text(r) if not is_error(r) else "upload error " + err_text(r))
    if o.get("--cancel"):
        check(request({"@type": "cancelPreliminaryUploadFile", "file_id": fid}), "upload cancelled")


def cmd_download2(rest):
    usage = "usage: download FILE_ID [--offset N] [--limit N] [--priority 1-32] [--async]"
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--offset": 1, "--limit": 1, "--priority": 1, "--async": 0})
    if len(p) != 1 or not p[0].isdigit():
        return out(usage)
    r = request({"@type": "downloadFile", "file_id": int(p[0]), "priority": int(o.get("--priority", 1)),
                 "offset": int(o.get("--offset", 0)), "limit": int(o.get("--limit", 0)),
                 "synchronous": not o.get("--async")}, timeout=max(60, REQ_TIMEOUT[0]))
    if check(r):
        lo = r.get("local", {})
        if o.get("--async"):
            out("download started: file %s (downloading=%s)" % (r.get("id"), "yes" if lo.get("is_downloading_active") else "no"))
        else:
            out("downloaded: %s (%s bytes)" % (lo.get("path"), lo.get("downloaded_size")))
            publish("path", lo.get("path"))


def savedgifs_add(arg):
    if not arg.strip().isdigit():
        return out("usage: savedgifs add FILE_ID   (an animation you have seen)")
    check(request({"@type": "addSavedAnimation", "animation": {"@type": "inputFileId", "id": int(arg)}}), "saved GIF added")


def savedgifs_rm(arg):
    if not arg.strip().isdigit():
        return out("usage: savedgifs rm FILE_ID")
    check(request({"@type": "removeSavedAnimation", "animation": {"@type": "inputFileId", "id": int(arg)}}), "saved GIF removed")


# -- sending: typing actions, drafts, forum topics

ACTIONS = {"typing": "chatActionTyping", "recordvideo": "chatActionRecordingVideo", "uploadvideo": "chatActionUploadingVideo",
           "recordvoice": "chatActionRecordingVoiceNote", "uploadvoice": "chatActionUploadingVoiceNote",
           "uploadphoto": "chatActionUploadingPhoto", "uploaddocument": "chatActionUploadingDocument",
           "choosesticker": "chatActionChoosingSticker", "chooselocation": "chatActionChoosingLocation",
           "choosecontact": "chatActionChoosingContact", "playgame": "chatActionStartPlayingGame",
           "recordvideonote": "chatActionRecordingVideoNote", "uploadvideonote": "chatActionUploadingVideoNote",
           "emoji": "chatActionWatchingAnimations", "cancel": "chatActionCancel"}
ACTIONS_WITH_PROGRESS = ("uploadvideo", "uploadvoice", "uploadphoto", "uploaddocument", "uploadvideonote")


def topic_of(o):
    return {"@type": "messageTopicForum", "forum_topic_id": int(o["--topic"])} if o.get("--topic") else None


def cmd_typing2(rest):
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--topic": 1, "--progress": 1, "--emoji": 1})
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return out("usage: typing CHAT [%s] [--topic ID] [--progress PERCENT] [--emoji E]" % "|".join(ACTIONS)) if not p else None
    name = p[1] if len(p) > 1 else "typing"
    if name not in ACTIONS:
        return out("unknown action %r (%s)" % (name, " ".join(ACTIONS)))
    act = {"@type": ACTIONS[name]}
    if name in ACTIONS_WITH_PROGRESS:
        act["progress"] = int(o.get("--progress", 50))
    if name == "emoji":
        act["emoji"] = o.get("--emoji", "\U0001F44D")
    check(request({"@type": "sendChatAction", "chat_id": chat, "topic_id": topic_of(o), "business_connection_id": "",
                   "action": act}), "%s sent" % name)


DRAFT_SPEC = {"--reply": 1, "--quote": 1, "--quotepos": 1, "--topic": 1, "--md": 0, "--html": 0, "--nopreview": 0, "--previewurl": 1, "--largepreview": 0,
              "--smallpreview": 0, "--previewabove": 0}


def cmd_draft2(rest):
    ref, _, text = rest.partition(" ")
    chat = resolve_chat(ref) if ref else None
    if chat is None:
        return out("usage: draft CHAT [--reply MSGID] [--topic ID] [--md|--html] [--nopreview] [TEXT]   (no text clears)") \
            if not ref else None
    o, text = lead_opts(text, DRAFT_SPEC)
    req = {"@type": "setChatDraftMessage", "chat_id": chat, "topic_id": topic_of(o)}
    if text.strip():
        ft = build_text(text, o)
        if ft is None:
            return
        content = {"@type": "draftMessageContentText", "text": ft}
        if preview_options(o):
            content["link_preview_options"] = preview_options(o)
        req["draft_message"] = {"@type": "draftMessage", "date": int(time.time()), "content": content,
                                "reply_to": reply_to(o["--reply"], o.get("--quote"), o.get("--quotepos")) if o.get("--reply") else None}
    check(request(req), "draft set" if text.strip() else "draft cleared")


def cmd_drafts(rest):
    if rest.strip() != "clear":
        return out("usage: drafts clear   (remove every draft; one chat: draft CHAT)")
    check(request({"@type": "clearAllDraftMessages", "exclude_secret_chats": True}), "all drafts cleared")


# -- bots: profile texts, commands, rights, ownership

def bot_arg(o):
    return int(o["--bot"]) if o.get("--bot") else state["me"]["id"]


def cmd_botinfo(rest):
    usage = "usage: botinfo name|about|description [--bot ID] [--lang CODE] [TEXT]   (a bot account; no text reads it)"
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--bot": 1, "--lang": 1})
    if not p or p[0] not in ("name", "about", "description"):
        return out(usage)
    what, lang, text = p[0], o.get("--lang", ""), " ".join(p[1:])
    setter, getter, field = {"name": ("setBotName", "getBotName", "name"),
                             "about": ("setBotInfoShortDescription", "getBotInfoShortDescription", "short_description"),
                             "description": ("setBotInfoDescription", "getBotInfoDescription", "description")}[what]
    if text:
        if not check(request({"@type": setter, "bot_user_id": bot_arg(o), "language_code": lang, field: text})):
            return
    r = request({"@type": getter, "bot_user_id": bot_arg(o), "language_code": lang})
    if check(r):
        out("bot %s%s: %r" % (what, " (%s)" % lang if lang else "", r.get("text")))


def command_scope(s):
    if s in ("default", ""):
        return {"@type": "botCommandScopeDefault"}
    m = {"private": "botCommandScopeAllPrivateChats", "group": "botCommandScopeAllGroupChats",
         "admins": "botCommandScopeAllChatAdministrators"}
    if s in m:
        return {"@type": m[s]}
    kind, _, rest = s.partition(":")
    if kind in ("chat", "chatadmins"):
        chat = resolve_chat(rest)
        return None if chat is None else {"@type": "botCommandScopeChat" if kind == "chat" else
                                          "botCommandScopeChatAdministrators", "chat_id": chat}
    if kind == "member":
        c, _, u = rest.partition(":")
        chat = resolve_chat(c)
        return None if chat is None else {"@type": "botCommandScopeChatMember", "chat_id": chat, "user_id": int(u)}
    raise ValueError("bad scope %r (default private group admins chat:CHAT chatadmins:CHAT member:CHAT:USER)" % s)


def cmd_botcommands(rest):
    usage = ("usage: botcommands get | set CMD=DESC... | reset  [--scope SCOPE] [--lang CODE]   (a bot account; SCOPE: default "
             "private group admins chat:CHAT chatadmins:CHAT member:CHAT:USER)")
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--scope": 1, "--lang": 1})
    if not p or p[0] not in ("get", "set", "reset"):
        return out(usage)
    scope = command_scope(o.get("--scope", "default"))
    if scope is None:
        return
    lang = o.get("--lang", "")
    if p[0] == "set":
        cmds = []
        for it in p[1:]:
            c, sep, d = it.partition("=")
            if not sep or not c:
                return out(usage)
            cmds.append({"@type": "botCommand", "command": c.lstrip("/"), "description": d})
        check(request({"@type": "setCommands", "scope": scope, "language_code": lang, "commands": cmds}),
              "commands set: %d" % len(cmds))
    elif p[0] == "reset":
        check(request({"@type": "deleteCommands", "scope": scope, "language_code": lang}), "commands reset")
    else:
        r = request({"@type": "getCommands", "scope": scope, "language_code": lang})
        if check(r):
            for c in r.get("commands", []):
                out("/%s - %s" % (c.get("command"), c.get("description")))
            out("%d command(s)" % len(r.get("commands", [])))


def cmd_botrights(rest):
    usage = "usage: botrights group|channel [RIGHT[=on|off]]...   (a bot account; the rights it asks for when added as admin)"
    p = shlex.split(rest) if rest.strip() else []
    if not p or p[0] not in ("group", "channel"):
        return out(usage)
    rights, left = parse_rights(p[1:])
    if left:
        return out("unknown right %r" % left[0])
    key = "default_%s_administrator_rights" % p[0]
    check(request({"@type": "setDefaultGroupAdministratorRights" if p[0] == "group"
                   else "setDefaultChannelAdministratorRights", key: rights}), "default %s rights set" % p[0])


def cmd_ownedbots(rest):
    r = request({"@type": "getOwnedBots"})
    if check(r):
        print_users(r, "bot(s) owned")


def cmd_botcanwrite(rest):
    p = shlex.split(rest) if rest.strip() else []
    uid = user_ref(p[0]) if p else None
    if uid is None:
        return out("usage: botcanwrite BOT [allow]   (may the bot write to you? `allow` lets it)") if not p else None
    if len(p) > 1 and p[1] == "allow":
        check(request({"@type": "allowBotToSendMessages", "bot_user_id": uid}), "bot allowed to write")
    else:
        r = request({"@type": "canBotSendMessages", "bot_user_id": uid})
        if check(r):
            out("bot %s can write to you" % uid)



# --- command table ------------------------------------------------------------------------------------------------

COMMANDS = {
    "me": cmd_me, "contacts": cmd_contacts, "contact": cmd_contact, "chats": cmd_chats, "history": cmd_history,
    "open": cmd_open, "whois": cmd_whois, "send": cmd_send, "reply": cmd_reply, "edit": cmd_edit,
    "delete": cmd_delete, "forward": cmd_forward, "read": cmd_read, "typing": cmd_typing, "draft": cmd_draft,
    "react": cmd_react, "pin": cmd_pin, "unpin": lambda r: cmd_pin(r, False), "mute": cmd_mute,
    "search": cmd_search, "searchall": cmd_searchall, "sendfile": cmd_sendfile,
    "sendphoto": lambda r: cmd_sendfile(r, "photo"), "sendvoice": lambda r: cmd_sendfile(r, "voice"),
    "download": cmd_download, "block": cmd_block, "unblock": lambda r: cmd_block(r, False),
    "blocked": cmd_blocked, "group": cmd_group, "channel": cmd_channel, "setname": cmd_setname,
    "setbio": cmd_setbio, "setusername": cmd_setusername, "setphoto": cmd_setphoto, "password": cmd_password,
    "sessions": cmd_sessions, "terminate": cmd_terminate, "logout": cmd_logout, "call": cmd_call,
    "probe": cmd_probe, "supergroup": cmd_supergroup, "album": cmd_album, "poll": cmd_poll,
    "chatphoto": cmd_chatphoto, "photos": cmd_photos, "delphoto": cmd_delphoto, "privacy": cmd_privacy,
    "topchats": cmd_topchats, "auth": cmd_auth, "qrconfirm": cmd_qrconfirm, "mailcode": cmd_mailcode, "ttl": cmd_ttl,
    "deleteaccount": cmd_deleteaccount, "changephone": cmd_changephone, "birthdate": cmd_birthdate,
    "emojistatus": cmd_emojistatus, "proxy": cmd_proxy, "stickers": cmd_stickers, "recent": cmd_recent,
    "savedgifs": cmd_savedgifs,
    "sendvideo": lambda r: cmd_sendfile(r, "video"), "sendaudio": lambda r: cmd_sendfile(r, "audio"),
    "sendanimation": lambda r: cmd_sendfile(r, "animation"), "sendvideonote": lambda r: cmd_sendfile(r, "videonote"),
    "sendsticker": lambda r: cmd_sendfile(r, "sticker"), "sendlocation": cmd_sendlocation, "editlive": cmd_editlive,
    "stoplive": cmd_stoplive, "sendvenue": cmd_sendvenue, "sendcontact": cmd_sendcontact, "senddice": cmd_senddice,
    "vote": cmd_vote, "retract": lambda r: cmd_vote(r, True), "stoppoll": cmd_stoppoll, "voters": cmd_voters,
    "pollinfo": cmd_pollinfo, "editcaption": cmd_editcaption, "editmedia": cmd_editmedia,
    "editmarkup": cmd_editmarkup, "deletehistory": cmd_deletehistory,
    "clearhistory": lambda r: cmd_deletehistory(r, False), "unpinall": cmd_unpinall, "pinned": cmd_pinned,
    "markunread": cmd_markunread, "unreact": cmd_unreact, "reactions": cmd_reactions,
    "availablereactions": cmd_availablereactions, "defaultreaction": cmd_defaultreaction, "mentions": cmd_mentions,
    "readmentions": cmd_readmentions, "link": cmd_link, "readdate": cmd_readdate, "viewers": cmd_viewers,
    "views": cmd_views, "thread": cmd_thread, "replies": cmd_replies, "message": cmd_message, "count": cmd_count,
    "calendar": cmd_calendar, "preview": cmd_preview,
    "keyboard": cmd_keyboard, "press": cmd_press, "pressurl": cmd_pressurl, "switchinline": cmd_switchinline,
    "inline": cmd_inline, "sendinline": cmd_sendinline, "start": cmd_start, "commands": cmd_commands, "menu": cmd_menu,
    "setcommands": cmd_setcommands, "setmenu": cmd_setmenu, "answercb": cmd_answercb, "answerinline": cmd_answerinline,
    "editinline": cmd_editinline,
    "wait": cmd_wait, "waitfor": cmd_waitfor, "flush": cmd_flush, "expect": cmd_expect, "set": cmd_set,
    "vars": cmd_vars, "capture": cmd_capture, "timeout": cmd_timeout, "nowait": cmd_nowait,
    "updates": cmd_updates, "account": cmd_account, "accounts": cmd_accounts, "help": cmd_help,
}
COMMANDS.update({
    "info": cmd_info, "members": cmd_members, "admins": cmd_admins, "member": cmd_member, "permissions": cmd_permissions,
    "describe": cmd_describe, "delchatphoto": cmd_delchatphoto, "autodelete": cmd_autodelete,
    "opencontent": cmd_opencontent, "archive": cmd_archive, "unarchive": lambda r: cmd_archive(r, False),
    "pinchat": cmd_pinchat, "unpinchat": lambda r: cmd_pinchat(r, False), "markread": cmd_markread,
    "folder": cmd_folder, "saved": cmd_saved, "notify": cmd_notify, "joinrequests": cmd_joinrequests,
    "ban": cmd_ban, "unban": cmd_unban, "kick": cmd_kick, "topic": cmd_topic, "report": cmd_report,
    "deletechat": cmd_deletechat,
})

COMMANDS.update({
    "replied": cmd_replied, "props": cmd_props, "author": cmd_author, "linkinfo": cmd_linkinfo, "bydate": cmd_bydate,
    "position": cmd_position, "positions": cmd_positions, "purge": cmd_purge, "sendas": cmd_sendas, "pollopt": cmd_pollopt,
    "checklist": cmd_checklist, "readreactions": cmd_readreactions, "delreactions": cmd_delreactions,
    "reportreaction": cmd_reportreaction, "searchsent": cmd_searchsent, "instantview": cmd_instantview,
    "searchposts": cmd_searchposts, "chatsearch": cmd_chatsearch, "recentfound": cmd_recentfound, "similar": cmd_similar,
    "checkusername": cmd_checkusername, "mypublic": cmd_mypublic, "discussion": cmd_discussion, "inactive": cmd_inactive,
    "commongroups": cmd_commongroups, "protect": cmd_protect, "translatable": cmd_translatable,
    "chatreactions": cmd_chatreactions, "defaultttl": cmd_defaultttl, "hidebar": cmd_hidebar,
    "closefriends": cmd_closefriends, "findphone": cmd_findphone, "archivesettings": cmd_archivesettings,
    "lang": cmd_lang, "appconfig": cmd_appconfig, "timezones": cmd_timezones, "phoneinfo": cmd_phoneinfo,
    "option": cmd_option, "registerdevice": cmd_registerdevice, "autosave": cmd_autosave,
    "autodownload": cmd_autodownload, "usernames": cmd_usernames, "maintab": cmd_maintab, "music": cmd_music,
    "color": cmd_color, "fileinfo": cmd_fileinfo, "canceldownload": cmd_canceldownload, "deletefile": cmd_deletefile,
    "storage": cmd_storage, "netstats": cmd_netstats, "downloads": downloads_cmd, "uploadfile": cmd_uploadfile,
    "download": cmd_download2, "typing": cmd_typing2, "draft": cmd_draft2, "drafts": cmd_drafts,
    "botinfo": cmd_botinfo, "botcommands": cmd_botcommands, "botrights": cmd_botrights, "ownedbots": cmd_ownedbots,
    "botcanwrite": cmd_botcanwrite,
})
extend("saved", {"tags": saved_tags, "taglabel": saved_taglabel, "search": saved_search, "bydate": saved_bydate,
                 "reorder": saved_reorder})
extend("topchats", {"remove": topchats_remove})
extend("group", {"upgrade": group_upgrade})
extend("notify", {"exceptions": notify_exceptions, "reactions": notify_reactions})
extend("pinchat", {"reorder": pinchat_reorder})
extend("topic", {"info": topic_info, "history": topic_history, "link": topic_link, "pin": topic_pin,
                 "unpin": lambda a: topic_pin(a, False), "reorder": topic_reorder, "notify": topic_notify,
                 "hidegeneral": topic_hidegeneral, "readmentions": lambda a: topic_readall(a, "mention"),
                 "readreactions": lambda a: topic_readall(a, "reaction"), "unpinall": lambda a: topic_readall(a, "unpin")})
extend("folder", {"suggested": folder_suggested, "tags": folder_tags, "count": folder_count})
extend("contact", {"addid": contact_addid, "note": contact_note, "imported": contact_imported, "reset": contact_reset,
                   "link": contact_link, "importlink": contact_importlink, "photo": contact_photo,
                   "suggestbirthday": contact_suggestbirthday, "share": contact_share})
extend("privacy", {"readdate": privacy_readdate, "newchats": privacy_newchats})
extend("sessions", {"confirm": sessions_confirm})
extend("savedgifs", {"add": savedgifs_add, "rm": savedgifs_rm})
SUBS["channel"] = set(CHAN_EXTRA) | {"new", "join", "joinlink", "checklink", "username", "photo", "slow", "invite", "links",
                                     "revoke", "editlink", "deletelink", "forum", "transfer", "restrict", "requests", "approve",
                                     "decline", "ban", "unban", "promote", "demote", "members", "log", "info", "hidemembers",
                                     "find", "delete"}
SUBS.update({"lang": {"list", "info", "strings", "sync", "use"}, "downloads": {"add", "list", "pause", "resume", "remove", "clear"},
             "checklist": {"new", "add", "done", "undone", "edit", "show"}, "pollopt": {"list", "add", "del"},
             "music": {"list", "add", "rm", "check"}, "storage": {"stats", "fast", "db", "optimize"},
             "botinfo": {"name", "about", "description"}, "botcommands": {"get", "set", "reset"},
             "botrights": {"group", "channel"}, "autosave": {"show", "set", "clear"}, "drafts": {"clear"},
             "discussion": {"groups"}, "recentfound": {"add", "rm", "clear"}, "color": {"profile", "chat"}})
SUBS["saved"] |= {"topics", "history", "pin", "del"}
SUBS["topic"] |= {"new", "edit", "close", "reopen", "del", "list"}
SUBS["folder"] |= {"new", "edit", "del", "list", "reorder"}
SUBS["contact"] |= {"add", "del"}
SUBS["group"] |= {"new", "add", "kick", "leave", "rename"}
SUBS["notify"] |= {"private", "group", "channel", "chat", "reset"}
SUBS["privacy"] |= {"show"}
SUBS["sessions"] |= {"ttl", "canaccept"}
HELP.update(PHASE4_HELP)
HELP.update({
    "privacy": ("privacy show | privacy SETTING [all|contacts|nobody] [allow ID...] [deny ID...]",
                "show or set a privacy setting; SETTING is status photo phone invites (alias groups) forwards findbyphone "
                "calls p2p voicemessages bio (alias about) birthdate; ID is a user id, or a negative chat id for its "
                "members; `privacy show` prints every setting"),
    "password": ("password set NEW [HINT] [--email ADDR] | change OLD NEW | remove OLD | show | email set PW ADDR|code CODE|"
                 "resend|cancel|get PW | recover | recovercheck CODE | reset | cancelreset",
                 "two-step verification: password, recovery e-mail (set and confirm), recovery by e-mailed code, and the "
                 "7-day reset (resetPassword) with its cancel"),
    "sessions": ("sessions | sessions ttl [DAYS] | sessions canaccept SESSION_ID on|off",
                 "list active sessions; read or set the days after which an inactive session ends; allow a session to "
                 "accept calls"),
    "terminate": ("terminate SESSION_ID | terminate all", "end a session, or every session but this one"),
    "topchats": ("topchats [users|bots|groups|channels|inline|calls|forwards]", "list the top chats of a category"),
    "auth": ("auth state|phone NUM|code [CODE]|resend|email ADDR|emailcode CODE|resetemail|password PW|recover|"
             "recovercheck CODE|recoverwith CODE [NEW [HINT]]|register FIRST [LAST]|qr [USER_ID...]",
             "drive a login by hand (--manual, or `account NAME PHONE --manual`; PHONE `-` is for `auth qr`). `auth qr "
             "> LINK` captures the QR link; each step waits for the next `auth: ...` state"),
    "qrconfirm": ("qrconfirm LINK", "confirm the QR login link of another device (confirmQrCodeAuthentication)"),
    "mailcode": ("mailcode ADDRESS", "read the newest code the node mailed to ADDRESS from $TDCLI_OPERATOR_LOG "
                 "(`> NAME` captures it)"),
    "ttl": ("ttl [DAYS]", "read or set the account self-destruct period"),
    "deleteaccount": ("deleteaccount [--password PW] [REASON]", "delete this account"),
    "changephone": ("changephone NEWPHONE [--code C] | send NEWPHONE | check CODE | resend",
                    "change the phone number: sends the code and checks it (default code: --code of the login)"),
    "birthdate": ("birthdate [YYYY-MM-DD | MM-DD | -]", "show, set or remove your birthdate"),
    "emojistatus": ("emojistatus | default | recent | themed | chat | themedchat", "show the emoji status, or list the default, recent, themed or chat ones "
                    "(TDLib lets only Premium accounts set one: not built)"),
    "proxy": ("proxy list | add SERVER PORT socks5|http|mtproto [USER PASS | SECRET] [--enable] | remove ID | enable ID | "
              "disable", "proxies are kept by TDLib itself; nothing reaches the server"),
    "stickers": ("stickers [installed|masks|emoji|trending|archived|recent|favorite]", "list sticker sets or stickers"),
    "recent": ("recent [stickers|chats]", "recently used stickers, or recently opened chats"),
    "savedgifs": ("savedgifs", "list the saved GIFs"),
})
NEW_HELP = {
    "replied": ("replied CHAT MSGID", "the message that a message replies to (getRepliedMessage; also a pinned or service target)"),
    "props": ("props CHAT MSGID", "what you may do with a message: can_be_edited, can_be_deleted_for_all_users, ... (getMessageProperties)"),
    "author": ("author CHAT MSGID", "the user behind a message sent on behalf of a channel or anonymous admin (getMessageAuthor)"),
    "linkinfo": ("linkinfo URL", "what a t.me message link points to (getMessageLinkInfo): public, chat, message"),
    "bydate": ("bydate CHAT TIME", "the last message no later than TIME (unix time, +SECONDS or YYYY-MM-DDTHH:MM)"),
    "position": ("position CHAT MSGID FILTER", "1-based position of a message among those the filter finds (getChatMessagePosition)"),
    "positions": ("positions CHAT FILTER [N]", "sparse positions of messages of a kind, for a media scroll bar"),
    "purge": ("purge CHAT --from USER | purge CHAT --dates MIN MAX [--revoke]", "delete all messages of a sender (supergroups) or "
              "between two dates (private chats, basic groups)"),
    "sendas": ("sendas CHAT [SENDER]", "list who you may send as in a chat, or choose (user id or negative chat id)"),
    "pollopt": ("pollopt list CHAT MSGID | add CHAT MSGID TEXT | del CHAT MSGID OPTION_ID", "option ids, add or delete a poll option"),
    "checklist": ("checklist new CHAT TITLE TASK... [--others-add] [--others-done] | add CHAT MSGID TASK... | done|undone CHAT MSGID "
                  "TASKID... | edit CHAT MSGID TITLE TASK... | show CHAT MSGID", "checklists (TDLib allows them to Premium accounts only)"),
    "readreactions": ("readreactions CHAT", "mark every unread reaction of a chat as read"),
    "delreactions": ("delreactions CHAT MSGID SENDER", "delete all reactions of one sender on a message (admins)"),
    "reportreaction": ("reportreaction CHAT MSGID SENDER", "report the reactions of a sender on a message"),
    "searchsent": ("searchsent QUERY [N]", "search the documents you sent (searchOutgoingDocumentMessages)"),
    "instantview": ("instantview URL", "the instant view of a web page, if it has one (getWebPageInstantView)"),
    "searchposts": ("searchposts QUERY [N]", "search the posts of public channels, with the free-search limits"),
    "chatsearch": ("chatsearch QUERY [--server] [--type bot|channel] [--limit N]", "search chats by name (local, or on the server)"),
    "recentfound": ("recentfound [QUERY] | add CHAT | rm CHAT | clear", "the list of recently found chats"),
    "similar": ("similar CHAT", "channels similar to a channel (getChatSimilarChats) and how many"),
    "checkusername": ("checkusername NAME [CHAT]", "may this public name be used for a new chat, or for CHAT (checkChatUsername)"),
    "mypublic": ("mypublic [--location]", "the public chats you created"),
    "discussion": ("discussion groups | discussion CHAT GROUP|off", "list the groups that can be a discussion group, link or unlink one"),
    "inactive": ("inactive", "your inactive supergroups and channels (getInactiveSupergroupChats)"),
    "commongroups": ("commongroups USER [N]", "the groups you share with a user"),
    "protect": ("protect CHAT on|off", "forbid forwarding and saving of the messages of a chat (toggleChatHasProtectedContent)"),
    "translatable": ("translatable CHAT on|off", "offer translation of the chat's messages (toggleChatIsTranslatable)"),
    "chatreactions": ("chatreactions CHAT all|none|EMOJI... [--max N]", "which reactions a group or channel allows"),
    "defaultttl": ("defaultttl [SECONDS|off]", "read or set the auto-delete time new chats get"),
    "hidebar": ("hidebar CHAT", "hide the spam / add-contact bar of a chat (removeChatActionBar)"),
    "closefriends": ("closefriends [USER... | clear]", "read or set the list of close friends"),
    "findphone": ("findphone +PHONE", "look a user up by phone number without adding a contact"),
    "archivesettings": ("archivesettings [new_unknown=on|off] [keep_unmuted=on|off] [keep_folders=on|off]",
                        "the archive settings (archive new chats from unknown users, keep unmuted or folder chats archived)"),
    "lang": ("lang list | info ID | strings ID KEY... | sync ID | use ID", "language packs: the list, one pack, some of its strings, "
             "a synchronisation, and switching the pack in use"),
    "appconfig": ("appconfig [KEY]", "the server's app config (getApplicationConfig): the number of keys, or one value"),
    "timezones": ("timezones [N]", "the time zones the server lists (getTimeZones)"),
    "phoneinfo": ("phoneinfo PREFIX", "country and format of a phone number prefix (digits)"),
    "option": ("option NAME [VALUE]", "read or set a TDLib option (getOption, setOption); VALUE true|false, a number, or text"),
    "registerdevice": ("registerdevice TOKEN", "register a push device token (a Firebase token) with the server"),
    "autosave": ("autosave [show] | set private|group|channel|CHAT [photos=on|off] [videos=on|off] [maxvideo=BYTES] | clear",
                 "auto-save settings of media to the gallery (stored on the server)"),
    "autodownload": ("autodownload wifi|mobile|roaming on|off [maxphoto=B] [maxvideo=B] [maxother=B]", "auto-download settings per network"),
    "usernames": ("usernames | toggle NAME on|off | reorder NAME...", "show your usernames, enable or disable a collectible one, reorder"),
    "maintab": ("maintab [posts|gifts|media|files|links|music|voice|gifs]", "the tab your profile opens on"),
    "music": ("music list [USER] | add PATH [--title T] [--performer P] | rm FILE_ID | check FILE_ID", "the audio list of a profile"),
    "color": ("color ID [EMOJI_ID] | color profile ID [EMOJI_ID] | color chat CHAT ID [EMOJI_ID]", "name color, profile color, or a chat's color"),
    "fileinfo": ("fileinfo FILE_ID", "what TDLib knows about a file: size, local path, download and upload state (getFile)"),
    "canceldownload": ("canceldownload FILE_ID [--pending]", "stop a download"),
    "deletefile": ("deletefile FILE_ID", "delete the local copy of a file"),
    "storage": ("storage [stats | fast | db | optimize [--ttl S] [--size BYTES] [--count N]]", "storage statistics and clean-up"),
    "netstats": ("netstats [reset]", "bytes sent and received by TDLib's file transfers"),
    "downloads": ("downloads add FILE_ID CHAT MSGID | list [--active] [--completed] [QUERY] | pause|resume FILE_ID|all | remove FILE_ID "
                  "[--cache] | clear [--active] [--completed] [--cache]", "TDLib's download manager"),
    "uploadfile": ("uploadfile PATH [--type photo|video|audio|document|voice|animation|videonote] [--cancel]",
                   "upload a file without sending it (preliminaryUploadFile) and wait for the end"),
    "download": ("download FILE_ID [--offset N] [--limit N] [--priority 1-32] [--async]", "download a file (waits unless --async)"),
    "typing": ("typing CHAT [ACTION] [--topic ID] [--progress PERCENT] [--emoji E]", "send a chat action: typing recordvideo uploadvideo "
               "recordvoice uploadvoice uploadphoto uploaddocument choosesticker chooselocation choosecontact playgame recordvideonote "
               "uploadvideonote emoji cancel (default typing)"),
    "draft": ("draft CHAT [--reply MSGID] [--topic ID] [--md|--html] [--nopreview] [TEXT]", "set a chat's draft (reply, topic and "
              "formatting options), or clear it when no text is given"),
    "drafts": ("drafts clear", "delete every draft"),
    "botinfo": ("botinfo name|about|description [--bot ID] [--lang CODE] [TEXT]", "a bot account's name, short description or "
                "description, per language; without text it reads"),
    "botcommands": ("botcommands get | set CMD=DESC... | reset [--scope SCOPE] [--lang CODE]", "a bot's commands for a scope "
                    "(default private group admins chat:CHAT chatadmins:CHAT member:CHAT:USER) and language"),
    "botrights": ("botrights group|channel [RIGHT[=on|off]]...", "the administrator rights a bot asks for when added to a group or channel"),
    "ownedbots": ("ownedbots", "the bots you own (getOwnedBots)"),
    "botcanwrite": ("botcanwrite BOT [allow]", "may the bot write to you; `allow` lets it"),
}
HELP.update(NEW_HELP)
# existing commands that gained subcommands or options
HELP["poll"] = (HELP["poll"][0] + " [--shuffle] [--hide-results] [--members-only] [--description TEXT] [--countries CC,CC] [--topic ID]",
                HELP["poll"][1] + "; --shuffle shuffles the options for each voter, --hide-results hides them until the poll closes, "
                "--members-only limits voting to members, --countries limits it to countries")
HELP["send"] = (HELP["send"][0], HELP["send"][1] + "; --topic ID sends into a forum topic (also reply and the send* media commands)")
HELP["saved"] = (HELP["saved"][0] + " | tags [TOPIC] | taglabel EMOJI LABEL | search [QUERY] [--topic T] [--tag EMOJI] [--limit N] | "
                 "bydate TOPIC TIME | reorder TOPIC...", HELP["saved"][1])
HELP["topchats"] = (HELP["topchats"][0] + " | remove CATEGORY CHAT", HELP["topchats"][1])
HELP["group"] = ("group new TITLE USER_ID... | add CHAT USER | kick CHAT USER | leave CHAT | rename CHAT TITLE | upgrade CHAT",
                 "basic groups; `upgrade` makes a supergroup of it (messages.migrateChat)")
HELP["notify"] = (HELP["notify"][0] + " | exceptions private|group|channel | reactions [messages=none|contacts|all] [stories=...] "
                  "[polls=...] [sound=ID] [preview=on|off]", HELP["notify"][1])
HELP["pinchat"] = (HELP["pinchat"][0] + " | reorder [main|archive] CHAT...", HELP["pinchat"][1])
HELP["topic"] = (HELP["topic"][0] + " | info CHAT TOPIC | history CHAT TOPIC [N] | link CHAT TOPIC | pin|unpin CHAT TOPIC | reorder CHAT "
                 "TOPIC... | notify CHAT TOPIC [mute=..] | hidegeneral CHAT on|off | readmentions|readreactions|unpinall CHAT TOPIC",
                 HELP["topic"][1])
HELP["folder"] = (HELP["folder"][0] + " | suggested | tags on|off | count ID", HELP["folder"][1])
HELP["contact"] = ("contact add +PHONE FIRST [LAST] | del USER_ID | addid USER FIRST [LAST] [--share] | note USER [TEXT] | imported | "
                   "reset | link | importlink TOKEN|URL | photo USER PATH [--suggest] | suggestbirthday USER [YYYY-]MM-DD | share USER",
                   "contacts; the new forms work by user id and for notes, personal photos and contact links")
HELP["privacy"] = (HELP["privacy"][0] + " | readdate [on|off] | newchats [on|off]", HELP["privacy"][1])
HELP["sessions"] = (HELP["sessions"][0] + " | confirm SESSION_ID", HELP["sessions"][1])
HELP["savedgifs"] = ("savedgifs | add FILE_ID | rm FILE_ID", "list, add or remove saved GIFs")
HELP["channel"] = (HELP["channel"][0] if "channel" in HELP else "channel ...",
                   "channels and supergroups; also: sign CHAT on|off [names] | jointosend CHAT on|off | joinrequest CHAT on|off | history CHAT "
                   "visible|hidden | antispam CHAT on|off | gigagroup CHAT | reportspam CHAT MSGID... | notspam CHAT MSGID | usernames CHAT "
                   "toggle NAME on|off|reorder NAME...|off | linkcounts CHAT | linkmembers CHAT LINK | deleterevoked CHAT [USER] | newprimary CHAT | "
                   "viewastopics CHAT on|off | canowner | ownerafter CHAT")
# --- row 263: features Horn gained after the row 207 round (sender chats, plain invite links, special sticker sets, link
# preview options, paid media, bot-side guests, managers, ephemeral and welcome messages, and more update lines) ---------

def rtypes_text(lst):
    """`👍,custom:123,paid` of a vector<ReactionType>."""
    out_ = []
    for x in lst or []:
        k = x.get("@type", "")
        out_.append(x.get("emoji") if k == "reactionTypeEmoji" else
                    "custom:%s" % x.get("custom_emoji_id") if k == "reactionTypeCustomEmoji" else
                    "paid" if k == "reactionTypePaid" else k)
    return ",".join(out_) or "-"


def sender_text(s):
    if not s:
        return "-"
    if s.get("@type") == "messageSenderUser":
        return "user %s" % user_name(s["user_id"])
    return "chat %s" % s.get("chat_id")


def reactions_list_text(lst):
    return ",".join("%sx%s%s" % (rtypes_text([x.get("type")]), x.get("total_count"), "*" if x.get("is_chosen") else "")
                    for x in lst or []) or "-"


def _fmt_available_reactions(a):
    k = (a or {}).get("@type", "")
    if k == "chatAvailableReactionsAll":
        return "all"
    if k == "chatAvailableReactionsSome":
        return "some " + rtypes_text(a.get("reactions"))
    return k or "-"


def _fmt_join_request(ev):
    r = ev.get("request") or {}
    return "join-request chat=%s user=%s bio=%r link=%s" % (ev.get("chat_id"), user_name(r.get("user_id")), r.get("bio"),
                                                          (ev.get("invite_link") or {}).get("invite_link") or "-")


def _fmt_poll(ev):
    p = ev.get("poll") or {}
    return "poll id=%s %s total_voters=%s closed=%s" % (p.get("id"), fmt_ft(p.get("question")), p.get("total_voter_count"),
                                                         p.get("is_closed"))


def _fmt_guest_query(ev):
    m = ev.get("message") or {}
    publish("guestquery", ev.get("id"), False)
    return "guest-query id=%s chat=%s msg=%s from=%s: %s" % (
        ev.get("id"), m.get("chat_id"), m.get("id"), sender_text(m.get("sender_id")), text_of(m["content"]) if m else "-")


UPDATE_FORMATS.update({
    "updateMessageReaction": lambda ev: "reaction %s by %s: %s -> %s" % (
        _mid(ev), sender_text(ev.get("actor_id")), rtypes_text(ev.get("old_reaction_types")),
        rtypes_text(ev.get("new_reaction_types"))),
    "updateMessageReactions": lambda ev: "reaction-counts %s: %s" % (_mid(ev), reactions_list_text(ev.get("reactions"))),
    "updatePollAnswer": lambda ev: "poll-answer poll=%s voter=%s options=%s" % (
        ev.get("poll_id"), sender_text(ev.get("voter_id")), ev.get("option_positions") or ev.get("option_ids")),
    "updateNewChatJoinRequest": _fmt_join_request,
    "updatePoll": _fmt_poll,
    "updateChatBlockList": lambda ev: "chat-block-list chat=%s %s" % (
        ev.get("chat_id"), (ev.get("block_list") or {}).get("@type", "none")[len("blockList"):].lower() or "none"),
    "updateChatAvailableReactions": lambda ev: "chat-reactions chat=%s %s" % (
        ev.get("chat_id"), _fmt_available_reactions(ev.get("available_reactions"))),
    "updateChatMessageSender": lambda ev: "chat-sender chat=%s %s" % (ev.get("chat_id"), sender_text(ev.get("message_sender_id"))),
    "updateChatPermissions": lambda ev: "chat-permissions chat=%s %s" % (
        ev.get("chat_id"), " ".join(k[4:] for k, v in sorted((ev.get("permissions") or {}).items())
                                    if k.startswith("can_") and v) or "none"),
    "updateChatMessageAutoDeleteTime": lambda ev: "chat-autodelete chat=%s %s s" % (
        ev.get("chat_id"), ev.get("message_auto_delete_time")),
    "updateChatHasProtectedContent": lambda ev: "chat-protected chat=%s %s" % (ev.get("chat_id"), ev.get("has_protected_content")),
    "updateChatIsTranslatable": lambda ev: "chat-translatable chat=%s %s" % (ev.get("chat_id"), ev.get("is_translatable")),
    "updateChatViewAsTopics": lambda ev: "chat-view-as-topics chat=%s %s" % (ev.get("chat_id"), ev.get("view_as_topics")),
    "updateChatPendingJoinRequests": lambda ev: "chat-pending-requests chat=%s %s" % (
        ev.get("chat_id"), (ev.get("pending_join_requests") or {}).get("total_count")),
    "updateChatUnreadReactionCount": lambda ev: "unread-reactions chat=%s %s" % (ev.get("chat_id"), ev.get("unread_reaction_count")),
    "updateChatUnreadPollVoteCount": lambda ev: "unread-poll-votes chat=%s %s" % (
        ev.get("chat_id"), ev.get("unread_poll_vote_count")),
    "updateMessageUnreadReactions": lambda ev: "message-unread-reactions %s: %s" % (_mid(ev), ev.get("unread_reaction_count")),
    "updateMessageContainsUnreadPollVotes": lambda ev: "message-unread-poll-votes %s: %s" % (
        _mid(ev), ev.get("unread_poll_vote_count")),
    "updateSavedMessagesTags": lambda ev: "saved-tags topic=%s %s" % (
        ev.get("saved_messages_topic_id"), ",".join("%sx%s" % (rtypes_text([t.get("tag")]), t.get("count"))
                                                    for t in (ev.get("tags") or {}).get("tags", [])) or "-"),
    "updateNewGuestQuery": _fmt_guest_query,
    "updateManagedBot": lambda ev: "managed-bot owner=%s bot=%s" % (ev.get("user_id"), ev.get("bot_user_id")),
    "updateMessageEphemeralContent": lambda ev: "ephemeral %s: %s" % (
        _mid(ev), text_of((ev.get("ephemeral_content") or {}).get("content") or {"@type": "none"})),
    "updateChatWelcomeMessages": lambda ev: "welcome-messages chat=%s %d: %s" % (
        ev.get("chat_id"), len(ev.get("messages") or []),
        " | ".join("%s=%s" % (m.get("id"), text_of(m.get("content") or {"@type": "none"})) for m in ev.get("messages") or [])),
    "updateChatHasWelcomeMessages": lambda ev: "has-welcome-messages chat=%s %s" % (
        ev.get("chat_id"), ev.get("has_welcome_messages")),
    "updatePaidMediaPurchased": lambda ev: "paid-media-purchased user=%s payload=%r" % (ev.get("user_id"), ev.get("payload")),
})


# -- block a sender chat (a channel that posts in a group), plain invite link

def cmd_block2(rest, block=True):
    """block USER_ID | block --chat CHAT   (setMessageSenderBlockList; a user, or a channel that posts as itself)."""
    p = shlex.split(rest) if rest.strip() else []
    word = "block" if block else "unblock"
    if len(p) == 2 and p[0] == "--chat":
        chat = resolve_chat(p[1])
        if chat is None:
            return
        r = request({"@type": "setMessageSenderBlockList", "sender_id": {"@type": "messageSenderChat", "chat_id": chat},
                     "block_list": {"@type": "blockListMain"} if block else None})
        return check(r, "chat %s %s" % (chat, "blocked" if block else "unblocked")) and None
    if len(p) != 1 or p[0].startswith("--"):
        return out("usage: %s USER_ID | %s --chat CHAT   (a user, or a channel that posts in a group as itself)" % (word, word))
    return cmd_block(rest, block)


# -- link preview of a message, paid media

def cmd_linkpreview(rest):
    chat, p = chat_args(rest, 2, "linkpreview CHAT MSGID   (the link preview and its options of a text message)")
    if chat is None:
        return
    m = request({"@type": "getMessage", "chat_id": chat, "message_id": int(p[1])})
    if not check(m):
        return
    c = m.get("content") or {}
    if c.get("@type") != "messageText":
        return out("not a text message: %s" % c.get("@type"))
    lp, lo = c.get("link_preview"), c.get("link_preview_options") or {}
    opts = " ".join("%s=%s" % (k, "yes" if v is True else v) for k, v in sorted(lo.items())
                    if k != "@type" and v not in (False, "", None)) or "-"
    if not lp:
        return out("link preview: none  options: %s" % opts)
    out("link preview: %s | %s | %s | type=%s large=%s show_large=%s above_text=%s  options: %s" % (
        lp.get("url"), lp.get("site_name") or "-", lp.get("title") or "-", (lp.get("type") or {}).get("@type", "")[
            len("linkPreviewType"):], bool(lp.get("has_large_media")), bool(lp.get("show_large_media")),
        bool(lp.get("show_above_text")), opts))


def cmd_sendpaid(rest):
    usage = "usage: sendpaid CHANNEL STARS PATH... [--caption TEXT] [--above] [--silent] [--protect] [--payload TEXT]"
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--caption": 1, "--above": 0, "--silent": 0,
                                                                  "--protect": 0, "--payload": 1})
    if len(p) < 3 or not p[1].isdigit():
        return out(usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    media = []
    for path in p[2:]:
        f = file_input(path)
        if f is None:
            return
        dur, w, h = media_dims(f["path"], {})
        if kind_of_path(path) == "video":
            media.append({"@type": "inputPaidMedia", "type": {"@type": "inputPaidMediaTypeVideo", "cover": None,
                                                              "start_timestamp": 0, "duration": dur,
                                                              "supports_streaming": True}, "media": f, "width": w,
                          "height": h})
        else:
            im = image_size(f["path"])
            if im:
                w, h = im
            media.append({"@type": "inputPaidMedia", "type": {"@type": "inputPaidMediaTypePhoto"}, "media": f,
                          "width": w, "height": h})
    content = {"@type": "inputMessagePaidMedia", "star_count": int(p[1]), "paid_media": media,
               "caption": ftext(o.get("--caption", "")), "show_caption_above_media": bool(o.get("--above")),
               "payload": o.get("--payload", "")}
    send_content(chat, content, label="sent paid media", options=send_options(o))


def paid_text(content):
    kinds = [(x.get("@type") or "")[len("paidMedia"):].lower() for x in content.get("media", [])]
    cap = (content.get("caption") or {}).get("text", "")
    return "<PaidMedia> %s star(s): %s%s" % (content.get("star_count"), ",".join(kinds) or "-", (" " + cap) if cap else "")


# -- special sticker sets, animated and custom emoji

def sticker_line(x):
    ft = x.get("full_type") or {}
    return "sticker %s %s set=%s %sx%s %s%s" % (
        x.get("id"), x.get("emoji", ""), x.get("set_id"), x.get("width"), x.get("height"),
        (x.get("format") or {}).get("@type", "")[len("stickerFormat"):].lower(),
        (" custom=%s" % ft["custom_emoji_id"]) if ft.get("custom_emoji_id") else "")


def cmd_stickerset(rest):
    usage = "usage: stickerset SET_ID | stickerset NAME   (a set by id or short name; ids are printed by `animatedemoji` and `topic icons`)"
    w = rest.strip()
    if not w:
        return out(usage)
    r = request({"@type": "getStickerSet", "set_id": int(w)} if w.lstrip("-").isdigit()
                else {"@type": "searchStickerSet", "name": w, "ignore_cache": True})
    if not check(r):
        return
    out("set %s  %r  (%s)  type=%s official=%s  %d sticker(s)" % (
        r.get("id"), r.get("title"), r.get("name"), (r.get("sticker_type") or {}).get("@type", "")[len("stickerType"):].lower(),
        r.get("is_official"), len(r.get("stickers", []))))
    for x in r.get("stickers", [])[:int(os.environ.get("TDCLI_STICKER_LINES", "30"))]:
        out(sticker_line(x))


def cmd_animatedemoji(rest):
    if not rest.strip():
        return out("usage: animatedemoji EMOJI   (the animated sticker of an emoji, getAnimatedEmoji)")
    r = request({"@type": "getAnimatedEmoji", "emoji": rest.strip()})
    if check(r):
        if r.get("sticker"):
            out("animated emoji %s: %s  sound=%s regular=%s" % (rest.strip(), sticker_line(r["sticker"]),
                                                               "yes" if r.get("sound") else "no", r.get("is_regular_emoji")))
        else:
            out("animated emoji %s: none  regular=%s" % (rest.strip(), r.get("is_regular_emoji")))


def stickers_reply(r, label):
    if check(r):
        st = r.get("stickers", [])
        for x in st[:int(os.environ.get("TDCLI_STICKER_LINES", "30"))]:
            out(sticker_line(x))
        out("%d %s" % (len(st), label))


def cmd_customemoji(rest):
    ids = [x for x in rest.replace(",", " ").split() if x.lstrip("-").isdigit()]
    if not ids:
        return out("usage: customemoji ID...   (getCustomEmojiStickers)")
    stickers_reply(request({"@type": "getCustomEmojiStickers", "custom_emoji_ids": [int(x) for x in ids]}), "custom emoji")


def cmd_reactionanim(rest):
    stickers_reply(request({"@type": "getCustomEmojiReactionAnimations"}), "reaction animation(s)")


def topic_icons(arg):
    stickers_reply(request({"@type": "getForumTopicDefaultIcons"}), "topic icon(s)")


def cmd_diceinfo(rest):
    chat, p = chat_args(rest, 2, "diceinfo CHAT MSGID   (the stickers of a dice message and its value)")
    if chat is None:
        return
    m = request({"@type": "getMessage", "chat_id": chat, "message_id": int(p[1])})
    if not check(m):
        return
    c = m.get("content") or {}
    if c.get("@type") != "messageDice":
        return out("not a dice message: %s" % c.get("@type"))

    def st(d):
        k = (d or {}).get("@type", "")
        if k == "diceStickersRegular":
            return "regular sticker %s" % (d.get("sticker") or {}).get("id")
        if k == "diceStickersSlotMachine":
            return "slot machine background=%s lever=%s reels=%s" % (
                (d.get("background") or {}).get("id"), (d.get("lever") or {}).get("id"),
                ",".join(str((d.get(x) or {}).get("id")) for x in ("left_reel", "center_reel", "right_reel")))
        return "none"
    out("dice %s value=%s success_frame=%s initial: %s | final: %s" % (
        c.get("emoji"), c.get("value"), c.get("success_animation_frame_number"), st(c.get("initial_state")),
        st(c.get("final_state"))))


# -- operator routes (grants for guest bots, managers, verifiers, paid unlocks) ----------------------------------------

def cmd_operator(rest):
    """operator METHOD PATH [JSON]: one call of the node's operator HTTP API ($TDCLI_OPERATOR_URL, $TDCLI_OPERATOR_TOKEN)."""
    import urllib.request
    import urllib.error
    p = rest.split(None, 2)
    base, token = os.environ.get("TDCLI_OPERATOR_URL"), os.environ.get("TDCLI_OPERATOR_TOKEN")
    if len(p) < 2 or not base or not token:
        return out("usage: operator GET|PUT|POST|DELETE /operator/v1/PATH [JSON]   (needs $TDCLI_OPERATOR_URL and "
                   "$TDCLI_OPERATOR_TOKEN; the node needs HORN_NODE_HTTP_LISTEN and HORN_NODE_OPERATOR_TOKEN)")
    body = p[2].encode() if len(p) > 2 else None
    rq = urllib.request.Request(base + p[1], data=body, method=p[0].upper())
    rq.add_header("Authorization", "Bearer " + token)
    rq.add_header("X-Operator-Name", "tdcli")
    if body:
        rq.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(rq, timeout=20) as r:
            code, text = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode("utf-8", "replace")
    except OSError as e:
        return out("error operator: %s" % e)
    out("operator %s %s" % (code, text.strip()[:600] or "-"))


# -- bot side: guest queries, managed bots, verification, ephemeral and welcome messages ------------------------------

def cmd_answerguest(rest):
    p = rest.split(None, 1)
    if len(p) < 2 or not p[0].lstrip("-").isdigit():
        return out("usage: answerguest QUERYID TEXT   (a bot account; the id is printed by `~ guest-query`)")
    res = {"@type": "inputInlineQueryResultArticle", "id": "g1", "url": "", "title": "guest", "description": "",
           "thumbnail_url": "", "thumbnail_width": 0, "thumbnail_height": 0,
           "input_message_content": {"@type": "inputMessageText", "text": ftext(p[1])}}
    r = request({"@type": "answerGuestQuery", "guest_query_id": int(p[0]), "result": res})
    if check(r, "guest query answered: inline message id %s" % (r.get("id") or r.get("inline_message_id"))
             if isinstance(r, dict) else None):
        publish("inline", r.get("id") or r.get("inline_message_id"), False)


def cmd_managedbot(rest):
    usage = ("usage: managedbot create MANAGER_BOT_ID NAME USERNAME [--link] | token BOT_ID [--revoke] | "
             "access BOT_ID [restricted on|off] [add USER_ID...]   (create: a user; token and access: the manager bot)")
    p = shlex.split(rest) if rest.strip() else []
    if len(p) < 2:
        return out(usage)
    sub = p[0]
    if sub == "create" and len(p) >= 4:
        r = request({"@type": "createBot", "manager_bot_user_id": int(p[1]), "name": p[2], "username": p[3],
                     "via_link": "--link" in p})
        if check(r):
            out("managed bot %s @%s created" % (r.get("id"), (r.get("usernames") or {}).get("editable_username")))
            publish("user", r.get("id"))
    elif sub == "token" and len(p) in (2, 3) and p[1].isdigit():
        r = request({"@type": "getManagedBotToken", "bot_user_id": int(p[1]), "revoke": "--revoke" in p})
        if check(r):
            out("managed bot token: %s" % (r.get("text") or r))
            publish("token", r.get("text"))
    elif sub == "access" and p[1].isdigit():
        cur_ = request({"@type": "getManagedBotAccessSettings", "bot_user_id": int(p[1])})
        if not check(cur_):
            return
        if len(p) == 2:
            return out("managed bot access: restricted=%s users=%s" % (bool(cur_.get("is_restricted")),
                                                                      cur_.get("added_user_ids") or []))
        restricted, users, i = bool(cur_.get("is_restricted")), list(cur_.get("added_user_ids") or []), 2
        while i < len(p):
            if p[i] == "restricted" and i + 1 < len(p) and p[i + 1] in ("on", "off"):
                restricted, i = p[i + 1] == "on", i + 2
            elif p[i] == "add":
                users += [int(x) for x in p[i + 1:]]
                break
            else:
                return out(usage)
        check(request({"@type": "setManagedBotAccessSettings", "bot_user_id": int(p[1]), "settings": {
            "@type": "botAccessSettings", "is_restricted": restricted, "added_user_ids": users}}), "access settings set")
    else:
        out(usage)


def cmd_botverify(rest):
    usage = "usage: botverify set BOT_ID TARGET [TEXT] | rm BOT_ID TARGET   (an owner of the bot; TARGET a user or chat id)"
    p = shlex.split(rest) if rest.strip() else []
    if len(p) < 3 or p[0] not in ("set", "rm") or not p[1].isdigit():
        return out(usage)
    s = sender_ref(p[2])
    if s is None:
        return
    if p[0] == "set":
        check(request({"@type": "setMessageSenderBotVerification", "bot_user_id": int(p[1]), "verified_id": s,
                       "custom_description": ftext(" ".join(p[3:]))}), "verified")
    else:
        check(request({"@type": "removeMessageSenderBotVerification", "bot_user_id": int(p[1]), "verified_id": s}),
              "verification removed")


def cmd_verified(rest):
    p = rest.split()
    if len(p) != 1 or not p[0].lstrip("-").isdigit():
        return out("usage: verified USER_ID   (the bot verification and the bot's verification parameters of a user)")
    r = request({"@type": "getUserFullInfo", "user_id": int(p[0])})
    if check(r):
        v = r.get("bot_verification")
        out("verification: %s" % (("by bot %s: %s" % (v.get("bot_user_id"), fmt_ft(v.get("custom_description")) or "-"))
                                  if v else "none"))
        vp = (r.get("bot_info") or {}).get("verification_parameters")
        if vp:
            out("verifier: organization=%r can_set_custom_description=%s" % (vp.get("organization_name"),
                                                                              vp.get("can_set_custom_description")))


def eph_content(text):
    return {"@type": "inputMessageText", "text": ftext(text)}


def cmd_ephemeral(rest):
    usage = ("usage: ephemeral send CHAT USER TEXT [--callback ID] [--replace] | edit CHAT USER EPHEMERAL_ID TEXT | "
             "del CHAT USER EPHEMERAL_ID | drop CHAT MSGID   (send, edit and del: a bot account; drop: the receiver)")
    p = shlex.split(rest) if rest.strip() else []
    if len(p) < 3:
        return out(usage)
    sub = p[0]
    chat = resolve_chat(p[1])
    if chat is None:
        return
    if sub == "send" and len(p) >= 4:
        q, o = split_opts(p[2:], {"--callback": 1, "--replace": 0, "--protect": 0})
        r = request({"@type": "sendEphemeralMessage", "chat_id": chat, "topic_id": None, "receiver_user_id": int(q[0]),
                     "callback_query_id": int(o.get("--callback", 0)), "replace_callback_query_message": bool(o.get("--replace")),
                     "reply_to": None, "protect_content": bool(o.get("--protect")), "sending_id": 0, "only_preview": False,
                     "input_message_content": eph_content(" ".join(q[1:]))})
        if check(r):
            out("ephemeral sent: message id %s ephemeral id %s" % (r.get("id"), r.get("ephemeral_message_id")))
            publish("ephemeral", r.get("ephemeral_message_id"))
    elif sub == "edit" and len(p) >= 5:
        check(request({"@type": "editEphemeralMessage", "chat_id": chat, "receiver_user_id": int(p[2]),
                       "ephemeral_message_id": int(p[3]), "input_message_content": eph_content(" ".join(p[4:]))}),
              "ephemeral edited")
    elif sub == "del" and len(p) == 4:
        check(request({"@type": "deleteEphemeralMessage", "chat_id": chat, "receiver_user_id": int(p[2]),
                       "ephemeral_message_id": int(p[3])}), "ephemeral deleted")
    elif sub == "drop" and len(p) == 3:
        check(request({"@type": "deleteMessageEphemeralContent", "chat_id": chat, "message_id": int(p[2])}),
              "ephemeral content removed")
    else:
        out(usage)


def cmd_welcome(rest):
    usage = "usage: welcome CHAT list | add TEXT | edit ID TEXT | del ID | clear   (welcome messages of a chat)"
    p = shlex.split(rest) if rest.strip() else []
    if len(p) < 2:
        return out(usage)
    chat = resolve_chat(p[0])
    if chat is None:
        return
    sub = p[1]
    if sub == "list" and len(p) == 2:
        a = cur()
        if not check(request({"@type": "loadChatWelcomeMessages", "chat_id": chat})):
            return
        time.sleep(1.0)      # TDLib answers a first load with an update and a later one from what it holds
        with a.cond:
            ev = a.cache.get("updateChatWelcomeMessages")
        if ev and ev.get("chat_id") != chat:
            ev = None
        msgs = (ev or {}).get("messages") or []
        for m in msgs:
            out("welcome %s: %s" % (m.get("id"), text_of(m.get("content") or {"@type": "none"})))
        out("%d welcome message(s)" % len(msgs))
    elif sub == "add" and len(p) >= 3:
        check(request({"@type": "addChatWelcomeMessage", "chat_id": chat, "input_message_content": eph_content(" ".join(p[2:]))}),
              "welcome message added")
    elif sub == "edit" and len(p) >= 4:
        check(request({"@type": "editChatWelcomeMessage", "chat_id": chat, "welcome_message_id": int(p[2]),
                       "input_message_content": eph_content(" ".join(p[3:]))}), "welcome message edited")
    elif sub == "del" and len(p) == 3:
        check(request({"@type": "deleteChatWelcomeMessage", "chat_id": chat, "welcome_message_id": int(p[2])}),
              "welcome message deleted")
    elif sub == "clear" and len(p) == 2:
        check(request({"@type": "deleteAllChatWelcomeMessages", "chat_id": chat}), "welcome messages cleared")
    else:
        out(usage)



COMMANDS.update({
    "block": cmd_block2, "unblock": lambda r: cmd_block2(r, False), "linkpreview": cmd_linkpreview, "sendpaid": cmd_sendpaid,
    "stickerset": cmd_stickerset, "animatedemoji": cmd_animatedemoji, "customemoji": cmd_customemoji,
    "reactionanim": cmd_reactionanim, "diceinfo": cmd_diceinfo, "operator": cmd_operator, "answerguest": cmd_answerguest,
    "managedbot": cmd_managedbot, "botverify": cmd_botverify, "verified": cmd_verified, "ephemeral": cmd_ephemeral,
    "welcome": cmd_welcome,
})
extend("topic", {"icons": topic_icons})
SUBS.update({"managedbot": {"create", "token", "access"}, "botverify": {"set", "rm"},
             "ephemeral": {"send", "edit", "del", "drop"}, "welcome": {"list", "add", "edit", "del", "clear"},
             })
HELP.update({
    "block": ("block USER_ID | block --chat CHAT", "block a user, or a channel that posts in a group as itself (a sender chat)"),
    "unblock": ("unblock USER_ID | unblock --chat CHAT", "unblock a user or a sender chat"),
    "linkpreview": ("linkpreview CHAT MSGID", "the link preview and the link preview options of a text message"),
    "sendpaid": ("sendpaid CHANNEL STARS PATH... [--caption TEXT] [--above] [--silent] [--protect] [--payload TEXT]",
                 "send paid media (photos and videos) into a channel; the receiver sees a preview until unlocked"),
    "stickerset": ("stickerset SET_ID | NAME", "a sticker set by id (getStickerSet) or short name (searchStickerSet)"),
    "animatedemoji": ("animatedemoji EMOJI", "the animated sticker of an emoji (getAnimatedEmoji)"),
    "customemoji": ("customemoji ID...", "the stickers of custom emoji ids (getCustomEmojiStickers)"),
    "reactionanim": ("reactionanim", "the animations of the custom emoji reactions (getCustomEmojiReactionAnimations)"),
    "diceinfo": ("diceinfo CHAT MSGID", "the stickers and the value of a dice message"),
    "operator": ("operator GET|PUT|POST|DELETE PATH [JSON]", "one call of the node's operator HTTP API: grants guest, manager "
                 "and verifier rights to bots, paid unlocks ($TDCLI_OPERATOR_URL, $TDCLI_OPERATOR_TOKEN)"),
    "answerguest": ("answerguest QUERYID TEXT", "answer a guest query (a bot account; see `~ guest-query`)"),
    "managedbot": ("managedbot create MANAGER_BOT_ID NAME USERNAME [--link] | token BOT_ID [--revoke] | access BOT_ID "
                   "[restricted on|off] [add USER_ID...]", "managed bots: a user creates one under a manager bot; the "
                   "manager bot reads its token and its access settings"),
    "botverify": ("botverify set BOT_ID TARGET [TEXT] | rm BOT_ID TARGET", "verify a user or chat with an owned verifier bot"),
    "verified": ("verified USER_ID", "the bot verification of a user (and a bot's verifier data)"),
    "ephemeral": ("ephemeral send CHAT USER TEXT [--callback ID] [--replace] | edit CHAT USER EID TEXT | del CHAT USER EID | "
                  "drop CHAT MSGID", "ephemeral messages a bot sends to one user of a chat; `drop` removes one you received"),
    "welcome": ("welcome CHAT list | add TEXT | edit ID TEXT | del ID | clear", "the welcome messages of a chat"),
})
HELP["topic"] = (HELP["topic"][0] + " | icons", HELP["topic"][1])
HELP["send"] = (HELP["send"][0] + "   [--previewurl URL] [--largepreview|--smallpreview] [--previewabove]",
                HELP["send"][1] + "; the preview options also work on reply, edit and draft")
HELP["channel"] = (HELP["channel"][0], HELP["channel"][1] + " | invite CHAT --plain (a new link with no name, limit or expiry) "
                   "| invite CHAT --name NAME")


# -- reply keyboards with request buttons (a bot) and sharing with a bot (a user); prepared keyboard buttons --------------

def rkb_button(spec):
    """`TEXT` | `TEXT=users:ID[:MAX]` | `TEXT=chat:ID[:channel|group]` | `TEXT=managedbot:ID[:NAME:USERNAME]` | `TEXT=phone` |
    `TEXT=location`: one keyboardButton."""
    text, _, kind = spec.partition("=")
    p = kind.split(":")
    if p[0] == "users":
        typ = {"@type": "keyboardButtonTypeRequestUsers", "id": int(p[1]), "max_quantity": int(p[2]) if len(p) > 2 else 1}
    elif p[0] == "chat":
        typ = {"@type": "keyboardButtonTypeRequestChat", "id": int(p[1]),
               "chat_is_channel": len(p) > 2 and p[2] == "channel"}
    elif p[0] == "managedbot":
        typ = {"@type": "keyboardButtonTypeRequestManagedBot", "id": int(p[1]),
               "suggested_name": p[2] if len(p) > 2 else "", "suggested_username": p[3] if len(p) > 3 else ""}
    elif p[0] == "phone":
        typ = {"@type": "keyboardButtonTypeRequestPhoneNumber"}
    elif p[0] == "location":
        typ = {"@type": "keyboardButtonTypeRequestLocation"}
    else:
        typ = {"@type": "keyboardButtonTypeText"}
    return {"@type": "keyboardButton", "text": text, "type": typ}


def rkb_markup(spec):
    """`--rkb 'A=users:1,B=chat:2;C'`: buttons by comma, rows by semicolon (see rkb_button)."""
    return {"@type": "replyMarkupShowKeyboard", "rows": [[rkb_button(b) for b in row.split(",") if b]
                                                         for row in spec.split(";")],
            "is_persistent": False, "resize_keyboard": True, "one_time": False, "is_personal": False,
            "force_reply": False, "input_field_placeholder": ""}


def button_source(ref):
    """`CHAT:MSGID` or `prepared:BOT:PREPARED_ID` -> keyboardButtonSource."""
    p = ref.split(":")
    if p[0] == "prepared" and len(p) == 3:
        return {"@type": "keyboardButtonSourceWebApp", "bot_user_id": int(p[1]), "prepared_button_id": p[2]}
    chat = resolve_chat(p[0]) if len(p) == 2 else None
    if chat is None:
        return None
    return {"@type": "keyboardButtonSourceMessage", "chat_id": chat, "message_id": int(p[1])}


def cmd_shareusers(rest):
    usage = ("usage: shareusers CHAT:MSGID|prepared:BOT:PREPARED_ID BUTTON_ID USER_ID... [--check]   (answer a request-users "
             "button; see `keyboard CHAT MSGID`)")
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--check": 0})
    if len(p) < 3 or not p[1].isdigit():
        return out(usage)
    src = button_source(p[0])
    if src is None:
        return out(usage)
    check(request({"@type": "shareUsersWithBot", "source": src, "button_id": int(p[1]),
                   "shared_user_ids": [int(x) for x in p[2:]], "only_check": bool(o.get("--check"))}),
          "checked" if o.get("--check") else "shared %d user(s)" % len(p[2:]))


def cmd_sharechat(rest):
    usage = "usage: sharechat CHAT:MSGID|prepared:BOT:PREPARED_ID BUTTON_ID SHARED_CHAT [--check]   (answer a request-chat button)"
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--check": 0})
    if len(p) != 3 or not p[1].isdigit():
        return out(usage)
    src = button_source(p[0])
    target = resolve_chat(p[2])
    if src is None or target is None:
        return
    check(request({"@type": "shareChatWithBot", "source": src, "button_id": int(p[1]), "shared_chat_id": target,
                   "only_check": bool(o.get("--check"))}), "checked" if o.get("--check") else "shared chat %s" % target)


def cmd_preparedbutton(rest):
    usage = ("usage: preparedbutton save USER_ID BUTTON_SPEC | get BOT_ID PREPARED_ID   (save: a bot; BUTTON_SPEC as for "
             "`--rkb`, for example 'Pick=users:7:2'; get: the user)")
    p = shlex.split(rest) if rest.strip() else []
    if len(p) == 3 and p[0] == "save" and p[1].isdigit():
        r = request({"@type": "savePreparedKeyboardButton", "user_id": int(p[1]), "button": rkb_button(p[2])})
        if check(r):
            out("prepared button: %s" % (r.get("text") if isinstance(r, dict) else r))
    elif len(p) == 3 and p[0] == "get" and p[1].isdigit():
        r = request({"@type": "getPreparedKeyboardButton", "bot_user_id": int(p[1]), "prepared_button_id": p[2]})
        if check(r):
            kind, detail = button_desc(r)
            out('prepared button %s "%s" %s' % (kind, r.get("text", ""), detail))
    else:
        out(usage)


def cmd_mkfile(rest):
    """mkfile PATH MEGABYTES: write a file of pseudo-random bytes (a test helper: uploads of more than 10 MB use big file parts)."""
    p = shlex.split(rest)
    if len(p) != 2 or not p[1].isdigit() or not 0 < int(p[1]) <= 2048:
        return out("usage: mkfile PATH MEGABYTES   (1 to 2048)")
    os.makedirs(os.path.dirname(os.path.abspath(p[0])), exist_ok=True)   # sweep 8: the scratch directory of a script need not exist
    with open(p[0], "wb") as fh:
        for _ in range(int(p[1])):
            fh.write(os.urandom(1024 * 1024))
    out("wrote %s: %s MB" % (p[0], p[1]))


COMMANDS["mkfile"] = cmd_mkfile


def cmd_copyfile(rest):
    """copyfile SRC DST: copy a file, making the directory of DST (a test helper: odd file names, copies for uploads)."""
    import shutil
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: copyfile SRC DST")
    if not os.path.isfile(p[0]):
        return out("no such file: %s" % p[0])
    os.makedirs(os.path.dirname(os.path.abspath(p[1])), exist_ok=True)
    shutil.copyfile(p[0], p[1])
    out("copied %s to %s" % (p[0], p[1]))


COMMANDS["copyfile"] = cmd_copyfile


def cmd_mkrandom(rest):
    """mkrandom PATH BYTES: write a file of exactly BYTES pseudo-random bytes (incompressible; a test helper for part and big-file boundaries)."""
    p = shlex.split(rest)
    if len(p) != 2 or not p[1].isdigit() or int(p[1]) > 2 ** 31:
        return out("usage: mkrandom PATH BYTES")
    n = int(p[1])
    os.makedirs(os.path.dirname(os.path.abspath(p[0])), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(p[0])), exist_ok=True)   # sweep 8: the scratch directory of a script need not exist
    with open(p[0], "wb") as fh:
        while n > 0:
            c = min(n, 1024 * 1024)
            fh.write(os.urandom(c))
            n -= c
    out("wrote %s: %s bytes" % (p[0], p[1]))


COMMANDS["mkrandom"] = cmd_mkrandom


def cmd_mkzero(rest):
    """mkzero PATH BYTES [zeros|line|csv]: write a highly compressible file (zero bytes, one repeated text line, or CSV rows)."""
    p = shlex.split(rest)
    if len(p) not in (2, 3) or not p[1].isdigit() or int(p[1]) > 2 ** 31 or (len(p) == 3 and p[2] not in ("zeros", "line", "csv")):
        return out("usage: mkzero PATH BYTES [zeros|line|csv]")
    n, kind = int(p[1]), p[2] if len(p) == 3 else "zeros"
    os.makedirs(os.path.dirname(os.path.abspath(p[0])), exist_ok=True)
    if kind == "zeros":
        unit = b"\0" * 65536
    elif kind == "line":
        unit = b"the quick brown fox jumps over the lazy dog\n" * 1000
    else:
        unit = None
    os.makedirs(os.path.dirname(os.path.abspath(p[0])), exist_ok=True)   # sweep 8: the scratch directory of a script need not exist
    with open(p[0], "wb") as fh:
        left, i = n, 0
        while left > 0:
            if unit is None:     # csv: rows with a growing number, as a real export has
                chunk = b"".join(b"%d,name%d,2026-01-01,active,100.00\n" % (j, j % 7) for j in range(i, i + 1000))
                i += 1000
            else:
                chunk = unit
            fh.write(chunk[:left])
            left -= min(left, len(chunk))
    out("wrote %s: %d bytes of %s" % (p[0], n, kind))


COMMANDS["mkzero"] = cmd_mkzero


def cmd_seqcheck(rest):
    """seqcheck CHAT PREFIX[,PREFIX...] COUNT: read the whole history and check that each sender PREFIX (texts `PREFIX NNN`, NNN from 1 to COUNT)
    has every number once and in increasing message-id order: nothing lost, nothing doubled, nothing out of order (the soak test)."""
    p = shlex.split(rest)
    if len(p) != 3 or not p[2].isdigit():
        return out("usage: seqcheck CHAT PREFIX[,PREFIX...] COUNT")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    prefixes, count = p[1].split(","), int(p[2])
    msgs, from_id, seen = [], 0, set()
    while True:
        r = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": from_id, "offset": 0, "limit": 100,
                     "only_local": False})
        if not check(r):
            return
        batch = [m for m in (r.get("messages") or []) if m["id"] not in seen]
        if not batch:
            break
        seen.update(m["id"] for m in batch)
        msgs += batch
        from_id = min(m["id"] for m in batch)
    msgs.sort(key=lambda m: m["id"])
    bad = []
    stuck = [m for m in msgs if m.get("sending_state")]   # sweep 6B: a message that is still pending or failed in this client
    for m in stuck:
        bad.append("%s message %s is still `%s` here: %r" % ("pending" if m["sending_state"].get("@type") == "messageSendingStatePending" else "failed",
                                                               m["id"], m["sending_state"].get("@type"),
                                                               ((m.get("content") or {}).get("text") or {}).get("text", "")[:40]))
    for pre in prefixes:
        nums = []
        for m in msgs:
            t = ((m.get("content") or {}).get("text") or {}).get("text", "")
            mm = re.fullmatch(re.escape(pre) + r" (\d+)", t)
            if mm:
                nums.append(int(mm.group(1)))
        want = list(range(1, count + 1))
        if nums != want:
            missing = sorted(set(want) - set(nums))
            dup = sorted({n for n in nums if nums.count(n) > 1})
            order = [n for a, n in zip(nums, nums[1:]) if n < a]
            bad.append("%s: %d found, missing %s, doubled %s, out of order after %s" % (pre, len(nums), missing[:8], dup[:8], order[:8]))
    if bad:
        for b in bad:
            out("seqcheck FAILED " + b)
    else:
        out("seqcheck OK: %d sender(s) x %d messages each, in order, none lost or doubled (%d messages in the chat)" % (
            len(prefixes), count, len(msgs)))


COMMANDS["seqcheck"] = cmd_seqcheck


def _files_in(o, acc):
    """Every TDLib `file` object (a dict with `remote` and `size`) inside a content object."""
    if isinstance(o, dict):
        if "remote" in o and "size" in o:
            acc.append("%s/%s" % (o.get("size"), (o.get("remote") or {}).get("unique_id")))
        else:
            for v in o.values():
                _files_in(v, acc)
    elif isinstance(o, list):
        for v in o:
            _files_in(v, acc)
    return acc


def _dump_line(m):
    """One normalised line for a message: what two devices of the same account must read alike (sweep 7: a live device against a fresh one)."""
    c = m.get("content") or {}
    try:
        txt = text_of(c)
    except Exception:  # pylint: disable=broad-except
        txt = "<%s>" % c.get("@type")
    ents = ",".join("%s:%s:%s" % ((e.get("type") or {}).get("@type", "?")[10:], e.get("offset"), e.get("length"))
                    for e in ((c.get("text") if isinstance(c.get("text"), dict) else None) or
                              (c.get("caption") if isinstance(c.get("caption"), dict) else None) or {}).get("entities") or [])
    cc = {k: v for k, v in c.items() if k not in ("text", "caption")}
    if isinstance(cc.get("photo"), dict) and cc["photo"].get("sizes"):   # the sender's own device keeps the sizes it made itself: compare the largest only,
        cc["photo"] = {"sizes": [cc["photo"]["sizes"][-1]]} if not m.get("is_outgoing") else {}   # and for an outgoing photo not even that
    media = ",".join(sorted(_files_in(cc, [])))
    poll = ""
    if c.get("@type") == "messagePoll":
        pl = c["poll"]
        poll = "poll:%s:%s:%s" % (pl.get("total_voter_count"), "closed" if pl.get("is_closed") else "open",
                                  ",".join("%s/%s" % (o.get("voter_count"), "1" if o.get("is_chosen") else "0") for o in pl.get("options", [])))
    ii = m.get("interaction_info") or {}
    reacts = ",".join(sorted("%s=%s%s" % ((r.get("type") or {}).get("emoji") or (r.get("type") or {}).get("@type"), r.get("total_count"),
                                          "*" if r.get("is_chosen") else "") for r in ((ii.get("reactions") or {}).get("reactions") or [])))
    rep = ii.get("reply_info") or {}
    rt = m.get("reply_to") or {}
    fw = (m.get("forward_info") or {}).get("origin") or {}
    s = m.get("sender_id") or {}
    return "|".join(str(x) for x in (
        m["id"], s.get("user_id") or s.get("chat_id"), "out" if m.get("is_outgoing") else "in", m.get("date"), txt, ents, media, poll,
        ("views=%s" % ii.get("view_count", 0) + " fw=%s" % ii.get("forward_count", 0)) if os.environ.get("TDCLI_DUMP_VIEWS") else "-",
        ("rep=%s/%s" % (rep.get("reply_count", 0), "-" if os.environ.get("TDCLI_DUMP_NOREACT") else rep.get("last_read_inbox_message_id", 0))) if rep else "rep=-",
        "react=%s" % ("-" if os.environ.get("TDCLI_DUMP_NOREACT") else reacts), "to=%s" % (rt.get("message_id") or 0), "fwd=%s" % (fw.get("@type", "-")), "pin" if m.get("is_pinned") else "-",
        "edit=%s" % (1 if m.get("edit_date") else 0), "ttl=%s" % m.get("auto_delete_time", 0),
        "album=%s" % (1 if m.get("media_album_id") not in (None, "0", 0) else 0), "topic=%s" % ((m.get("topic_id") or {}).get("forum_topic_id") or (m.get("topic_id") or {}).get("message_thread_id") or 0),
        "via=%s" % m.get("via_bot_user_id", 0), "unread_m=%s" % (1 if m.get("contains_unread_mention") else 0),
        "unread_r=%s" % ("-" if os.environ.get("TDCLI_DUMP_NOREACT") else len(m.get("unread_reactions") or []))))


def cmd_histdump(rest):
    """histdump CHAT PATH [--max N]: write the history of a chat (read page by page to its first message) to PATH, one normalised line per
    message, oldest first, and a last line with the counters of the chat; `difffiles A B` compares two such files."""
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--max": 1})
    if len(p) != 2:
        return out("usage: histdump CHAT PATH [--max N]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    limit = int(o.get("--max", 100000))
    msgs, from_id, seen = [], 0, set()
    while len(msgs) < limit:
        r = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": from_id, "offset": 0, "limit": 100, "only_local": False})
        if not check(r):
            return
        batch = [m for m in (r.get("messages") or []) if m["id"] not in seen]
        if not batch:
            break
        seen.update(m["id"] for m in batch)
        msgs += batch
        from_id = min(m["id"] for m in batch)
    msgs.sort(key=lambda m: m["id"])
    lines = [_dump_line(m) for m in msgs]
    ch = request({"@type": "getChat", "chat_id": chat})
    if check(ch):
        lines.append("chat|unread=%s|mentions=%s|reactions=%s|pinned_flag=%s" % (
            ch.get("unread_count"), ch.get("unread_mention_count"), ch.get("unread_reaction_count"), 1 if ch.get("is_pinned") else 0))
    os.makedirs(os.path.dirname(os.path.abspath(p[1])), exist_ok=True)   # sweep 8: the scratch directory of a script need not exist
    with open(p[1], "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    out("histdump: %d message(s) to %s" % (len(msgs), p[1]))


def cmd_difffiles(rest):
    """difffiles A B [--skip REGEX]: print the lines that differ between two text files (the first 12), then `files equal` or `files differ`."""
    import difflib
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--skip": 1})
    if len(p) != 2:
        return out("usage: difffiles A B [--skip REGEX]")
    rx = re.compile(o["--skip"]) if o.get("--skip") else None
    try:
        a = [l for l in open(p[0], encoding="utf-8").read().splitlines() if not (rx and rx.search(l))]
        b = [l for l in open(p[1], encoding="utf-8").read().splitlines() if not (rx and rx.search(l))]
    except OSError as e:
        return out("difffiles: %s" % e)
    d = [l for l in difflib.unified_diff(a, b, lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
    for l in d[:12]:
        out("  " + l)
    out("files equal (%d lines)" % len(a) if not d else "files differ (%d lines of difference)" % len(d))


COMMANDS["histdump"] = cmd_histdump
COMMANDS["difffiles"] = cmd_difffiles


def cmd_chatsdump(rest):
    """chatsdump PATH [main|archive] [--folder ID]: write the chat list of this device to PATH, one normalised line per chat in list order (id, type, title, unread counts,
    marked-unread flag, mute, pin, draft text, last message id and text, read marks, the positions), then `difffiles` compares two such files. Sweep 8: the chat list of
    a live device against the one of a fresh device of the same account."""
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--folder": 1})
    if not p:
        return out("usage: chatsdump PATH [main|archive] [--folder ID]")
    lst = {"@type": "chatListMain"}
    if len(p) > 1 and p[1] == "archive":
        lst = {"@type": "chatListArchive"}
    if o.get("--folder"):
        lst = {"@type": "chatListFolder", "chat_folder_id": int(o["--folder"])}
    for _ in range(20):
        r = request({"@type": "loadChats", "chat_list": lst, "limit": 100})
        if is_error(r):
            break
    r = request({"@type": "getChats", "chat_list": lst, "limit": 1000})
    if not check(r):
        return
    lines = []
    for c in r.get("chat_ids", []):
        ch = request({"@type": "getChat", "chat_id": c})
        lm = ch.get("last_message") or {}
        dr = ch.get("draft_message") or {}
        dtxt = ""
        try:
            dtxt = ((dr.get("input_message_text") or dr.get("input_message_content") or {}).get("text") or {}).get("text", "")
        except AttributeError:
            dtxt = "?"
        ns = ch.get("notification_settings") or {}
        pins = ",".join("%s:%s" % ((pp.get("list") or {}).get("@type", "?")[8:], "pin" if pp.get("is_pinned") else "-") for pp in (ch.get("positions") or []))
        try:
            ltxt = text_of(lm["content"]) if lm else "-"
        except Exception:  # pylint: disable=broad-except
            ltxt = "<%s>" % (lm.get("content") or {}).get("@type")
        lines.append("|".join(str(x) for x in (
            c, (ch.get("type") or {}).get("@type", "?")[8:], ch.get("title"), "unread=%s" % ch.get("unread_count"), "men=%s" % ch.get("unread_mention_count"),
            "rea=%s" % ch.get("unread_reaction_count"), "mark=%s" % (1 if ch.get("is_marked_as_unread") else 0), "mute=%s" % (1 if (ns.get("mute_for") or 0) > 0 else 0),
            "pos=%s" % pins, "draft=%s" % dtxt, "last=%s" % lm.get("id", 0), ltxt,
            ("in=%s" % ch.get("last_read_inbox_message_id")) if not os.environ.get("TDCLI_DUMP_NOMARKS") else "in=-",
            ("out=%s" % ch.get("last_read_outbox_message_id")) if not os.environ.get("TDCLI_DUMP_NOMARKS") else "out=-", "ttl=%s" % ch.get("message_auto_delete_time"), "nofwd=%s" % (1 if ch.get("has_protected_content") else 0),
            "send=%s" % (1 if (ch.get("permissions") or {}).get("can_send_basic_messages") else 0), "reply_markup=%s" % ch.get("reply_markup_message_id", 0))))
    os.makedirs(os.path.dirname(os.path.abspath(p[0])), exist_ok=True)   # sweep 8: the scratch directory of a script need not exist
    with open(p[0], "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    out("chatsdump: %d chat(s) to %s" % (len(lines), p[0]))


COMMANDS["chatsdump"] = cmd_chatsdump


def cmd_tdlog(rest):
    """tdlog REGEX: how many lines of the TDLib log of this run (DIR/tdlib.log, needs `--verbosity 4`) match REGEX (a test helper: it shows
    queries that TDLib sent although the node's call log has no line for them, such as the first ones on a new connection)."""
    pat = rest.strip()
    if not pat:
        return out("usage: tdlog REGEX   (the TDLib log has lines only with --verbosity 4)")
    f = os.path.join(args.dir, "tdlib.log")
    if not os.path.isfile(f):
        return out("tdlog: no %s" % f)
    rx = re.compile(pat)
    n = 0
    with open(f, errors="replace") as fh:
        for ln in fh:
            if rx.search(ln):
                n += 1
    out("tdlog %s: %d line(s)" % (pat, n))


COMMANDS["tdlog"] = cmd_tdlog
COMMANDS["repeat"] = COMMANDS["endrepeat"] = lambda rest: out("repeat NAME FROM TO ... endrepeat works in script files only")


def call_log_files():
    d = os.environ.get("TDCLI_RUN_DIR")
    return sorted(glob.glob(os.path.join(d, "calls.*.jsonl"))) if d else []


def cmd_calls(rest):
    """calls METHOD|error:PREFIX: how many MTProto calls of METHOD (or answered with an error that starts with PREFIX) (the method-table name, e.g. updates.getDifference) the node logged in this run
    (tests/run.sh sets TDCLI_RUN_DIR; the node writes calls.N.jsonl, one per start). Captures the count (`calls X > N0`)."""
    p = rest.split()
    since = None
    if len(p) == 3 and p[1] == "--since" and p[2].lstrip("-").isdigit():
        since = int(p[2])
        p = p[:1]
    if len(p) != 1:
        return out("usage: calls METHOD [--since COUNT]   (needs tests/run.sh: the node's call log)")
    files = call_log_files()
    if not files:
        return out("calls: no node call log (run through tests/run.sh)")
    n = 0
    for f in files:
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                key = p[0].split(":", 1)[1] if p[0].startswith("error:") else p[0]
                if '"%s' % key in line or key in line:
                    try:
                        j = json.loads(line)
                    except ValueError:
                        continue
                    if p[0].startswith("error:"):
                        if str(j.get("error") or "").startswith(key):   # the error name, e.g. error:FLOOD_WAIT
                            n += 1
                    elif p[0] in (j.get("method"), j.get("name")):
                        n += 1
    if since is None:
        out("%s: %d call(s)" % (p[0], n))
        publish("count", n)
    else:
        out("%s: %d call(s), %+d since %d" % (p[0], n, n - since, since))
        publish("count", n - since)


_ctl_n = [0]
_ctl_pending = []


def ctl_wait(secs=240):
    d = os.environ.get("TDCLI_RUN_DIR")
    t0 = time.time()
    while _ctl_pending:
        if os.path.exists(os.path.join(d, "ctl", "done." + _ctl_pending[0])):
            _ctl_pending.pop(0)
            continue
        if time.time() - t0 > secs:
            return False
        time.sleep(0.2)
    return True


def cmd_ctl(rest):
    """ctl restart|kill9 [SECONDS_DOWN] [--async] | ctl wait: ask tests/run.sh to stop the node (SIGTERM, or SIGKILL for kill9), leave
    it down for SECONDS_DOWN (default 0), start it again on the same database and return when it listens; with --async return at
    once (the script can act while the node is down) and `ctl wait` returns when the node listens again. Other accounts keep running."""
    p = rest.split()
    d = os.environ.get("TDCLI_RUN_DIR")
    asy = "--async" in p
    p = [x for x in p if x != "--async"]
    if p == ["wait"] and d:
        t0 = time.time()
        return out("ctl: node is up (waited %.1f s)" % (time.time() - t0) if ctl_wait() else "ctl: the node did not come back in 240 s")
    if not d or not p or p[0] not in ("restart", "kill9") or len(p) > 2 or (len(p) == 2 and not p[1].isdigit()):
        return out("usage: ctl restart|kill9 [SECONDS_DOWN] [--async] | ctl wait   (needs tests/run.sh)")
    _ctl_n[0] += 1
    rid = "%d.%d" % (os.getpid(), _ctl_n[0])
    ctl = os.path.join(d, "ctl")
    tmp = os.path.join(ctl, "tmp." + rid)
    with open(tmp, "w") as fh:
        fh.write("%s %s\n" % (p[0], p[1] if len(p) == 2 else "0"))
    os.rename(tmp, os.path.join(ctl, "req." + rid))
    _ctl_pending.append(rid)
    if asy:
        return out("ctl: node %s requested" % p[0])
    t0 = time.time()
    out("ctl: node %s, back after %.1f s" % (p[0], time.time() - t0) if ctl_wait() else "ctl: the node did not come back in 240 s")


COMMANDS.update({"calls": cmd_calls, "ctl": cmd_ctl})

def cmd_cmpfiles(rest):
    """cmpfiles PATH PATH: say whether two files have the same bytes (sha256 of both, read in 1 MB blocks)."""
    import hashlib
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: cmpfiles PATH PATH")
    hs = []
    for f in p:
        if not os.path.isfile(f):
            return out("no such file: %s" % f)
        h = hashlib.sha256()
        with open(f, "rb") as fh:
            for blk in iter(lambda: fh.read(1 << 20), b""):
                h.update(blk)
        hs.append((h.hexdigest(), os.path.getsize(f)))
    out("files equal (%d bytes)" % hs[0][1] if hs[0] == hs[1] else "files differ (%d and %d bytes)" % (hs[0][1], hs[1][1]))


COMMANDS["cmpfiles"] = cmd_cmpfiles


def run_sub(name):
    d = os.environ.get("TDCLI_RUN_DIR")
    if not d:
        return None
    path = os.path.join(d, name)
    os.makedirs(path, exist_ok=True)
    return path


_barrier_n = [0]


def cmd_barrier(rest):
    """barrier NAME COUNT [SECONDS]: wait until COUNT processes of one run (this script and its `# second:` partner) reached
    the barrier NAME, so their next commands start together (tests/run.sh)."""
    p = rest.split()
    d = run_sub("barrier")
    if len(p) < 2 or not p[1].isdigit() or not d:
        return out("usage: barrier NAME COUNT [SECONDS]   (needs tests/run.sh)")
    with open(os.path.join(d, "%s.%d" % (p[0], os.getpid())), "w"):
        pass
    t0 = time.time()
    while len(glob.glob(os.path.join(d, p[0] + ".*"))) < int(p[1]):
        if time.time() - t0 > (int(p[2]) if len(p) > 2 else 120):
            return out("barrier %s: only %d of %s arrived" % (p[0], len(glob.glob(os.path.join(d, p[0] + ".*"))), p[1]))
        time.sleep(0.02)
    out("barrier %s reached" % p[0])


def cmd_share(rest):
    """share NAME VALUE: hand a value (a chat id, a message id) to the other process of the run; `await NAME > VAR` reads it."""
    p = rest.split(None, 1)
    d = run_sub("share")
    if len(p) != 2 or not d:
        return out("usage: share NAME VALUE   (needs tests/run.sh)")
    tmp = os.path.join(d, ".%s.%d" % (p[0], os.getpid()))
    with open(tmp, "w") as fh:
        fh.write(p[1])
    os.rename(tmp, os.path.join(d, p[0]))
    out("shared %s" % p[0])


def cmd_await(rest):
    """await NAME [SECONDS]: wait for a value shared by the other process, print it and capture it (`await NAME > VAR`)."""
    p = rest.split()
    d = run_sub("share")
    if not p or not d:
        return out("usage: await NAME [SECONDS]   (needs tests/run.sh)")
    f = os.path.join(d, p[0])
    t0 = time.time()
    while not os.path.exists(f):
        if time.time() - t0 > (int(p[1]) if len(p) > 1 else 120):
            return out("await %s: nothing shared" % p[0])
        time.sleep(0.05)
    v = open(f).read().strip()
    out("%s = %s" % (p[0], v))
    publish("value", v)


COMMANDS.update({"barrier": cmd_barrier, "share": cmd_share, "await": cmd_await})
HELP.update({
    "barrier": ("barrier NAME COUNT [SECONDS]", "wait until COUNT processes of the run reached NAME (two scripts started together by tests/run.sh)"),
    "share": ("share NAME VALUE", "hand a value to the other process of the run (read with await)"),
    "await": ("await NAME [SECONDS]", "wait for a shared value, print and capture it (await NAME > VAR)"),
})
HELP["cmpfiles"] = ("cmpfiles PATH PATH", "compare two files by sha256 (a test helper for uploads and downloads)")

HELP.update({
    "calls": ("calls METHOD [--since COUNT]", "count the node's logged MTProto calls of a method (tests/run.sh only); capture with > VAR"),
    "ctl": ("ctl restart|kill9 [SECONDS_DOWN] [--async] | ctl wait", "restart the node on the same database in the middle of a script (tests/run.sh only)"),
})
COMMANDS.update({"shareusers": cmd_shareusers, "sharechat": cmd_sharechat, "preparedbutton": cmd_preparedbutton})
SUBS["preparedbutton"] = {"save", "get"}
HELP.update({
    "shareusers": ("shareusers CHAT:MSGID|prepared:BOT:PREPARED_ID BUTTON_ID USER_ID... [--check]",
                   "answer a request-users keyboard button of a bot (shareUsersWithBot); --check only tests the choice"),
    "sharechat": ("sharechat CHAT:MSGID|prepared:BOT:PREPARED_ID BUTTON_ID SHARED_CHAT [--check]",
                  "answer a request-chat keyboard button of a bot (shareChatWithBot)"),
    "tdlog": ("tdlog REGEX", "count the lines of the TDLib log (--verbosity 4) that match REGEX (test helper)"),
    "seqcheck": ("seqcheck CHAT PREFIX[,PREFIX...] COUNT", "check that texts `PREFIX NNN` (1 to COUNT) are all there, once, in order (soak test)"),
    "mkzero": ("mkzero PATH BYTES [zeros|line|csv]", "write a highly compressible file (test helper for uploads)"),
    "copyfile": ("copyfile SRC DST", "copy a file, making the directory of DST (test helper for odd file names)"),
    "repeat": ("repeat NAME FROM TO ... endrepeat", "script lines only: the lines up to `endrepeat` run for each number; @NAME@, @NAME:3@ (zero-padded), @NAME+10@"),
    "sendcontent": ("sendcontent CHAT JSON", "send an InputMessageContent given as JSON (a rich message, for example); waits for the delivery result, `> NAME` keeps the id"),
    "editcontent": ("editcontent CHAT MSGID JSON", "editMessageText with an InputMessageContent given as JSON"),
    "mkfile": ("mkfile PATH MEGABYTES", "write a file of random bytes (test helper for uploads of more than 10 MB)"),
    "preparedbutton": ("preparedbutton save USER_ID BUTTON_SPEC | get BOT_ID PREPARED_ID",
                       "a bot saves a request-users or request-chat button for a user; the user reads it back"),
})
HELP["send"] = (HELP["send"][0], HELP["send"][1] + "; --rkb 'A=users:1:2,B=chat:2;C' sends a reply keyboard (a bot): users:ID[:MAX], "
                "chat:ID[:channel], managedbot:ID, phone, location, or a plain text button")


# commands handled inline in run_line (they change module state)
INLINE = ("echo", "sleep", "raw", "watch", "online", "as", "quit", "exit")
TRANSPARENT = ("expect", "set", "capture", "flush", "vars")     # do not start a new `expect` window
NO_CAPTURE = ("echo", "set", "expect", "wait", "waitfor", "capture", "as")   # a trailing `> NAME` stays text
VAR_RE = re.compile(r"\$\$|\$\{(\w+)\}|\$([A-Za-z_]\w*)")
CAPTURE_RE = re.compile(r"\s>\s*([A-Za-z_]\w*)\s*$")


def expand_vars(line):
    """Replace $NAME and ${NAME}; returns None (after printing an error) for an undefined name."""
    bad = []

    def sub(m):
        if m.group(0) == "$$":
            return "$"
        name = m.group(1) or m.group(2)
        if name not in VARS:
            bad.append(name)
            return m.group(0)
        return VARS[name]

    new = VAR_RE.sub(sub, line)
    if bad:
        FAILS["error"] += 1
        cur().out("ERROR undefined variable $%s" % bad[0], "x")
        return None
    return new


def run_line(acct, line):
    """Run one command line as `acct`; returns False to stop the script."""
    global raw_mode, watch_mode, online_on
    word, _, rest = line.partition(" ")
    rest = rest.strip()
    if word in ("quit", "exit"):
        return False
    cap = None
    if word not in NO_CAPTURE:
        m = CAPTURE_RE.search(line)
        if m:
            cap, line = m.group(1), line[:m.start()]
            word, _, rest = line.partition(" ")
            rest = rest.strip()
    if word not in TRANSPARENT:
        acct.cmd_start = len(acct.log)
        acct.published = []
    result = None
    try:
        if line.startswith("{"):
            pretty(request(json.loads(line)))
        elif word == "echo":
            out(rest)
        elif word == "sleep":
            time.sleep(float(rest or 1))
        elif word == "raw":
            raw_mode = rest != "off"
        elif word == "watch":
            watch_mode = rest != "off"
        elif word == "online":
            online_on = rest != "off"
            check(go_online(online_on), "online (TDLib refreshes every %s ms, set by the server)" % request(
                {"@type": "getOption", "name": "online_update_period_ms"}).get("value") if online_on
                  else "offline (refresh stopped)")
        elif word in COMMANDS:
            result = COMMANDS[word](rest)
        else:
            out("unknown command (try: help)")
    except (ValueError, KeyError, IndexError, json.JSONDecodeError) as e:
        h = HELP.get(word)
        out("bad arguments: %s: %s%s" % (type(e).__name__, e, ("   (usage: %s)" % h[0]) if h else ""))
    if cap:
        if acct.published:
            VARS[cap] = str(acct.published[0][1])
            acct.out("captured %s=%s" % (cap, VARS[cap]), "w")
        else:
            FAILS["error"] += 1
            acct.out("CAPTURE FAILED: the command produced no id for > %s" % cap, "x")
    return result is not False


LOOP_RE = re.compile(r"@(\w+)(?::(\d+))?(?:\+(\d+))?@")


def script_lines(src):
    """The lines of a script, with `repeat NAME FROM TO` ... `endrepeat` blocks unrolled: in the body, `@NAME@` is the number,
    `@NAME:W@` the number padded with zeros to W digits, `@NAME+K@` and `@NAME:W+K@` the number plus K (blocks do not nest)."""
    lines = iter(src)
    for line in lines:
        w = line.split()
        if len(w) == 4 and w[0] == "repeat" and w[2].lstrip("-").isdigit() and w[3].lstrip("-").isdigit():
            body = []
            for b in lines:
                if b.strip() == "endrepeat":
                    break
                body.append(b)
            for i in range(int(w[2]), int(w[3]) + 1):
                def sub(m, i=i):
                    if m.group(1) != w[1]:
                        return m.group(0)
                    return str(i + int(m.group(3) or 0)).zfill(int(m.group(2) or 0))
                for b in body:
                    yield LOOP_RE.sub(sub, b)
        else:
            yield line


def run_background(acct, word, rest):
    tl.acct = acct
    try:
        COMMANDS[word](rest)
    except Exception as e:
        acct.out("error in background %s: %s: %s" % (word, type(e).__name__, e))


def command(line):
    """Run one script line (variables expanded, `as NAME` honoured); returns False to stop."""
    line = line.strip()
    if not line or line.startswith("#"):
        return True
    with as_account(MAIN):
        line = expand_vars(line)
        if line is None:
            return True
        acct = MAIN
        if line.split(None, 1)[0] == "as":
            parts = line.split(None, 2)
            if len(parts) < 3 or parts[1] not in accounts:
                if len(parts) >= 2 and parts[1] not in accounts:
                    out("no account %r (accounts: %s)" % (parts[1], " ".join(accounts)))
                else:
                    out("usage: as NAME COMMAND...")
                return True
            acct, line = accounts[parts[1]], parts[2]
        with as_account(acct):
            if line.endswith(" &"):    # run the command in the background (a press waits for the bot's answer)
                word, _, rest = line[:-2].rstrip().partition(" ")
                if word in COMMANDS:
                    threading.Thread(target=run_background, args=(acct, word, rest.strip()), daemon=True).start()
                    return True
            return run_line(acct, line)


# --- replay, interactive mode, main --------------------------------------------------------------------------------

REPLAY_SKIP = ("close", "logOut", "destroy")


def run_replay(path):
    """Re-send the requests of a --record file (main account, those made by commands), one after the other."""
    reqs = []
    with open(path) as fh:
        for ln in fh:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            o = r.get("obj", {})
            if r.get("kind") == "request" and "@extra" in o and "account" not in r \
                    and o.get("@type") not in REPLAY_SKIP:
                reqs.append({k: v for k, v in o.items() if k != "@extra"})
    errors = 0
    for i, o in enumerate(reqs, 1):
        r = request(o)
        bad = is_error(r)
        errors += bad
        out("replay %d/%d %s: %s" % (i, len(reqs), o["@type"], ("error " + err_text(r)) if bad else "ok"))
    out("replay done: %d request(s), %d error(s)" % (len(reqs), errors))


def setup_readline():
    try:
        import readline
    except ImportError:
        return None
    if "libedit" in (readline.__doc__ or ""):
        readline.parse_and_bind("bind ^I rl_complete")
    else:
        readline.parse_and_bind("tab: complete")
    names = sorted(set(COMMANDS) | set(INLINE) | {"help"})

    def complete(text, n):
        buf = readline.get_line_buffer()[:readline.get_begidx()]
        words = buf.split()
        if not words:
            pool = names
        elif words[0] == "as" and len(words) == 1:
            pool = list(accounts)
        elif words[0] == "as" and len(words) == 2:
            pool = names
        elif words[0] == "help" and len(words) == 1:
            pool = names + ["all"]
        elif words[0] in ("updates",):
            pool = ["on", "off", "only"] + sorted(norm_type(t) for t in UPDATE_FORMATS)
        elif len(words) == 1 and words[0] in SUBS:
            pool = sorted(SUBS[words[0]])
        elif len(words) == 2 and words[0] == "typing":
            pool = sorted(ACTIONS)
        else:
            pool = []
        m = [x for x in pool if x.startswith(text)]
        return m[n] if n < len(m) else None

    readline.set_completer(complete)
    readline.set_completer_delims(" \t\n")
    hist = os.path.join(args.dir, ".tdcli_history")
    try:
        readline.read_history_file(hist)
    except OSError:
        pass
    return lambda: readline.write_history_file(hist)


# -- sweep 6B helpers (row 265) -----------------------------------------------------------------------------------------

def cmd_botapi(rest):
    """botapi TOKEN METHOD [JSON]: one call of the node's Bot API listener ($TDCLI_BOTAPI_URL, default http://127.0.0.1:8453; the node needs
    HORN_NODE_BOT_API_LISTEN). Prints `botapi STATUS BODY` (body cut at 30000 characters)."""
    import urllib.request
    import urllib.error
    p = rest.split(None, 2)
    if len(p) < 2:
        return out("usage: botapi TOKEN METHOD [JSON]   (the Bot API listener of the node: $TDCLI_BOTAPI_URL, default http://127.0.0.1:8453)")
    base = os.environ.get("TDCLI_BOTAPI_URL", "http://127.0.0.1:8453")
    body = p[2].encode() if len(p) > 2 else None
    rq = urllib.request.Request("%s/bot%s/%s" % (base, p[0], p[1]), data=body, method="POST" if body else "GET")
    if body:
        rq.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(rq, timeout=30) as r:
            code, text = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        code, text = e.code, e.read().decode("utf-8", "replace")
    except OSError as e:
        return out("error botapi: %s" % e)
    out("botapi %s %s" % (code, text.strip()[:30000] or "-"))


COMMANDS["botapi"] = cmd_botapi


def cmd_sendcontent(rest):
    """sendcontent CHAT JSON: send the raw `input_message_content` JSON (any InputMessageContent TDLib knows, for example `inputMessageRichMessage`)
    and wait for the delivery result like `send` (`sent content: message id N`, or `FAILED sent content: message id N: 400 NAME`); `> NAME` keeps the id."""
    p = rest.split(None, 1)
    if len(p) < 2:
        return out("usage: sendcontent CHAT JSON   (JSON is an InputMessageContent, for example {\"@type\":\"inputMessageRichMessage\",...})")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    try:
        content = json.loads(p[1])
    except ValueError as e:
        return out("error bad JSON: %s" % e)
    send_content(chat, content, label="sent content")


COMMANDS["sendcontent"] = cmd_sendcontent


def cmd_editcontent(rest):
    """editcontent CHAT MSGID JSON: `editMessageText` with the raw `input_message_content` JSON (for example `inputMessageRichMessage`); prints `edited: message id N`."""
    p = rest.split(None, 2)
    if len(p) < 3 or not p[1].isdigit():
        return out("usage: editcontent CHAT MSGID JSON")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    try:
        content = json.loads(p[2])
    except ValueError as e:
        return out("error bad JSON: %s" % e)
    r = request({"@type": "editMessageText", "chat_id": chat, "message_id": int(p[1]), "input_message_content": content})
    check(r, "edited: message id %s" % r.get("id"))


COMMANDS["editcontent"] = cmd_editcontent


# -- row 263 run 2: rich messages (row 244), inline media results (rows 241 and 289)

def rich_text(t):
    return {"@type": "richTextPlain", "text": t}


def rich_block(spec):
    """One BLOCK word of `rich`: h1:TEXT h2:TEXT h3:TEXT (section heading), p:TEXT (or bare text), pre:TEXT, pre.LANG:TEXT,
    footer:TEXT, quote:TEXT[|CREDIT], list:A|B|C (bullets), olist:A|B|C (numbered), div (divider), json:{InputPageBlock}."""
    head, sep, body = spec.partition(":")
    if spec == "div":
        return {"@type": "inputPageBlockDivider"}
    if not sep:
        return {"@type": "inputPageBlockParagraph", "text": rich_text(spec)}
    if head == "json":
        return json.loads(body)
    if head in ("h1", "h2", "h3"):
        return {"@type": "inputPageBlockSectionHeading", "text": rich_text(body), "size": int(head[1])}
    if head == "p":
        return {"@type": "inputPageBlockParagraph", "text": rich_text(body)}
    if head == "pre" or head.startswith("pre."):
        return {"@type": "inputPageBlockPreformatted", "text": rich_text(body), "language": head[4:]}
    if head == "footer":
        return {"@type": "inputPageBlockFooter", "footer": rich_text(body)}
    if head == "quote":
        text, _, credit = body.partition("|")
        return {"@type": "inputPageBlockBlockQuote", "credit": rich_text(credit) if credit else None,
                "blocks": [{"@type": "inputPageBlockParagraph", "text": rich_text(text)}]}
    if head in ("list", "olist"):
        return {"@type": "inputPageBlockList", "items": [
            {"@type": "inputPageBlockListItem", "has_checkbox": False, "is_checked": False,
             "value": i + 1 if head == "olist" else 0, "type": "1" if head == "olist" else "",
             "blocks": [{"@type": "inputPageBlockParagraph", "text": rich_text(x)}]} for i, x in enumerate(body.split("|"))]}
    if head in RICH_MEDIA:     # row 287: a media block, the file uploaded with the message
        path, _, cap = body.partition("|")
        return rich_media_block(head, path, cap)
    if head in ("collage", "slideshow"):     # photos only: collage:P1|P2|P3
        return {"@type": "inputPageBlockCollage" if head == "collage" else "inputPageBlockSlideshow",
                "blocks": [rich_media_block("photo", x, "") for x in body.split("|")], "caption": None}
    raise ValueError("unknown block %r (h1 h2 h3 p pre pre.LANG footer quote list olist div photo video audio document collage slideshow json)" % head)


RICH_MEDIA = {"photo": ("inputPageBlockPhoto", "photo"), "video": ("inputPageBlockVideo", "video"),
              "audio": ("inputPageBlockAudio", "audio"), "document": ("inputPageBlockDocument", "document")}


def rich_media_block(kind, path, cap):
    """photo:PATH[|CAPTION], video:, audio:, document: (a file of this machine, uploaded by TDLib with the message; `#ID` is a file TDLib already holds)."""
    if path.startswith("#") and path[1:].isdigit():     # a file TDLib already has on the server (a file id from `richtext`): an edit can keep it
        f = {"@type": "inputFileId", "id": int(path[1:])}
        c = {"photo": {"@type": "inputPhoto", "photo": f, "width": 0, "height": 0},
             "video": {"@type": "inputVideo", "video": f, "duration": 0, "width": 0, "height": 0},
             "audio": {"@type": "inputAudio", "audio": f}, "document": {"@type": "inputDocument", "document": f}}
    else:
        c = media_content("document" if kind == "document" else kind, path, None, {})
    if c is None:
        raise ValueError("no such file: " + path)
    b = {"@type": RICH_MEDIA[kind][0], RICH_MEDIA[kind][1]: c[RICH_MEDIA[kind][1]],
         "caption": {"@type": "pageBlockCaption", "text": rich_text(cap), "credit": None} if cap else None}
    if kind in ("photo", "video"):
        b["has_spoiler"] = False
    return b


RICH_SPEC = {"--rtl": 0, "--auto": 0, "--silent": 0, "--protect": 0, "--reply": 1, "--quote": 1, "--quotepos": 1,
             "--topic": 1, "--keepdraft": 0}
RICH_USAGE = ("usage: rich CHAT [--rtl] [--auto] [--silent] [--protect] [--reply [SRCCHAT:]MSGID] BLOCK...   |   "
              "rich edit CHAT MSGID BLOCK...   |   rich draft CHAT [BLOCK...]   "
              "(BLOCK: h1:T h2:T h3:T p:T pre:T pre.LANG:T footer:T quote:T[|CREDIT] list:A|B olist:A|B div photo:PATH[|CAPTION] video: audio: document: collage:P1|P2 slideshow:P1|P2 json:{...})")


def rich_content(words, o):
    try:
        blocks = [rich_block(w) for w in words]
    except ValueError as e:
        out("error " + str(e))
        return None
    return {"@type": "inputMessageRichMessage", "clear_draft": not o.get("--keepdraft"), "message": {
        "@type": "inputRichMessage", "source": {"@type": "richMessageSourceBlocks", "blocks": blocks},
        "is_rtl": bool(o.get("--rtl")), "detect_automatic_blocks": bool(o.get("--auto"))}}


def cmd_rich(rest):
    """rich CHAT BLOCK... | rich edit CHAT MSGID BLOCK... | rich draft CHAT [BLOCK...]: a rich message (inputMessageRichMessage with
    blocks) built from BLOCK words; `sent rich: message id N` like send; edit is `edited: message id N`; draft is `draft set|cleared`."""
    try:
        words = shlex.split(rest)
        p, o = split_opts(words, RICH_SPEC)
    except ValueError as e:
        return out("error " + str(e))
    if len(p) >= 3 and p[0] == "edit" and p[2].isdigit():
        chat = resolve_chat(p[1])
        content = rich_content(p[3:], o) if chat is not None and len(p) > 3 else None
        if content is None:
            return out(RICH_USAGE) if chat is not None and len(p) <= 3 else None
        r = request({"@type": "editMessageText", "chat_id": chat, "message_id": int(p[2]), "input_message_content": content})
        check(r, "edited: message id %s" % r.get("id"))
        return
    if len(p) >= 2 and p[0] == "draft":
        chat = resolve_chat(p[1])
        if chat is None:
            return
        req = {"@type": "setChatDraftMessage", "chat_id": chat, "topic_id": topic_of(o)}
        if len(p) > 2:
            content = rich_content(p[2:], o)
            if content is None:
                return
            req["draft_message"] = {"@type": "draftMessage", "date": int(time.time()), "content": {
                "@type": "draftMessageContentInputRichMessage", "message": content["message"]},
                "reply_to": reply_to(o["--reply"], o.get("--quote"), o.get("--quotepos")) if o.get("--reply") else None}
        check(request(req), "draft set" if len(p) > 2 else "draft cleared")
        return
    if len(p) < 2:
        return out(RICH_USAGE)
    chat = resolve_chat(p[0])
    content = rich_content(p[1:], o) if chat is not None else None
    if content is not None:
        send_content(chat, content, reply=o.get("--reply"), label="sent rich", options=send_options(o))


COMMANDS["rich"] = cmd_rich


def rich_plain(o):
    """The plain text inside a block or a rich text (every richTextPlain, in order)."""
    if isinstance(o, dict):
        if o.get("@type") == "richTextPlain":
            return o.get("text", "")
        return "".join(rich_plain(v) for k, v in o.items() if k != "@type")
    if isinstance(o, list):
        return " ".join(x for x in (rich_plain(v) for v in o) if x)
    return ""


def rich_media_info(b):
    """` {photo WxH file=ID size=N remote=RID}`-style tail of a media block (row 287): the file ids to download, one `{...}` per object, nested blocks too."""
    t = b.get("@type", "")
    if t in ("pageBlockCollage", "pageBlockSlideshow"):
        return "".join(rich_media_info(x) for x in b.get("page_blocks", b.get("blocks", [])))
    if t == "pageBlockCover":
        return rich_media_info(b.get("cover") or {})
    pairs = {"pageBlockPhoto": "photo", "pageBlockVideo": "video", "pageBlockAudio": "audio", "pageBlockDocument": "document",
             "pageBlockAnimation": "animation"}
    k = pairs.get(t)
    if not k or not isinstance(b.get(k), dict):
        return ""
    o = b[k]
    if k == "photo":
        sz = [x for x in o.get("sizes", []) if isinstance(x, dict) and x.get("photo")]
        if not sz:
            return " {photo no sizes}"
        big = max(sz, key=lambda x: x.get("width", 0) * x.get("height", 0))
        f, desc = big["photo"], "photo %dx%d" % (big.get("width", 0), big.get("height", 0))
    else:
        f, desc = o.get(k) or {}, "%s %s" % (k, o.get("file_name", "")) if k == "document" else k
    return " {%s file=%s size=%s remote=%s}" % (desc, f.get("id"), f.get("size"), (f.get("remote") or {}).get("id", ""))


def cmd_richtext(rest):
    """richtext CHAT MSGID: the blocks of a rich message, one line each: `[N] BLOCKTYPE: plain text`, then `N block(s)` and rtl/full flags."""
    p = rest.split()
    if len(p) != 2 or not p[1].isdigit():
        return out("usage: richtext CHAT MSGID")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    m = request({"@type": "getMessage", "chat_id": chat, "message_id": int(p[1])})
    if not check(m):
        return
    c = m.get("content") or {}
    if c.get("@type") != "messageRichMessage":
        return out("not a rich message: %s" % c.get("@type"))
    blocks = (c.get("message") or {}).get("blocks") or []
    for i, b in enumerate(blocks):
        out("  [%d] %s: %s%s" % (i, b.get("@type", "")[len("pageBlock"):], rich_plain(b), rich_media_info(b)))
    out("%d block(s)%s%s" % (len(blocks), ", rtl" if (c["message"].get("is_rtl")) else "",
                              ", full" if c["message"].get("is_full") else ""))


COMMANDS["richtext"] = cmd_richtext


def media_result(kind, args, caption, rid_hint=None):
    """One inputInlineQueryResult* of `answermedia`: KIND ID ARG... (see HELP)."""
    cap = {"@type": "formattedText", "text": caption, "entities": []}
    rid = args[0]
    a = args[1:]
    base = {"id": rid, "thumbnail_url": "", "thumbnail_width": 0, "thumbnail_height": 0}
    if kind == "photo" and a:
        w, h = parse_size(a[1]) if len(a) > 1 else (64, 48)
        return {"@type": "inputInlineQueryResultPhoto", "id": rid, "title": caption or rid, "description": "",
                "thumbnail_url": "", "photo_url": a[0], "photo_width": w, "photo_height": h,
                "input_message_content": {"@type": "inputMessagePhoto", "caption": cap}}
    if kind == "file" and a:
        return {"@type": "inputInlineQueryResultDocument", "id": rid, "title": caption or rid, "description": "",
                "document_url": a[0], "mime_type": a[1] if len(a) > 1 else "application/octet-stream", "thumbnail_url": "",
                "thumbnail_width": 0, "thumbnail_height": 0,
                "input_message_content": {"@type": "inputMessageDocument", "caption": cap}}
    if kind == "gif" and a:
        return {"@type": "inputInlineQueryResultAnimation", "id": rid, "title": caption or rid, "thumbnail_url": "",
                "thumbnail_mime_type": "", "video_url": a[0], "video_mime_type": "video/mp4", "video_duration": 1,
                "video_width": 64, "video_height": 64,
                "input_message_content": {"@type": "inputMessageAnimation", "caption": cap}}
    if kind == "video" and a:
        return {"@type": "inputInlineQueryResultVideo", "id": rid, "title": caption or rid, "description": "",
                "thumbnail_url": "", "video_url": a[0], "mime_type": "video/mp4", "video_width": 64, "video_height": 64,
                "video_duration": 1, "input_message_content": {"@type": "inputMessageVideo", "caption": cap}}
    if kind == "audio" and a:
        return {"@type": "inputInlineQueryResultAudio", "id": rid, "title": a[1] if len(a) > 1 else (caption or rid),
                "performer": "", "audio_url": a[0], "audio_duration": 1,
                "input_message_content": {"@type": "inputMessageAudio", "caption": cap}}
    if kind == "voice" and a:
        return {"@type": "inputInlineQueryResultVoiceNote", "id": rid, "title": caption or rid, "voice_note_url": a[0],
                "voice_note_duration": 1, "input_message_content": {"@type": "inputMessageVoiceNote", "caption": cap}}
    if kind == "sticker" and a:
        return {"@type": "inputInlineQueryResultSticker", "id": rid, "thumbnail_url": "", "sticker_url": a[0],
                "sticker_width": 512, "sticker_height": 512, "input_message_content": {"@type": "inputMessageSticker"}}
    if kind in ("geo", "venue") and len(a) >= 2:
        loc = {"@type": "location", "latitude": float(a[0]), "longitude": float(a[1]), "horizontal_accuracy": 0}
        if kind == "geo":
            return dict(base, **{"@type": "inputInlineQueryResultLocation", "location": loc, "live_period": 0,
                                 "title": a[2] if len(a) > 2 else (caption or rid),
                                 "input_message_content": {"@type": "inputMessageLocation", "location": loc,
                                                           "live_period": 0, "heading": 0, "proximity_alert_radius": 0}})
        v = {"@type": "venue", "location": loc, "title": a[2] if len(a) > 2 else "", "address": a[3] if len(a) > 3 else "",
             "provider": "", "id": "", "type": ""}
        return dict(base, **{"@type": "inputInlineQueryResultVenue", "venue": v,
                             "input_message_content": {"@type": "inputMessageVenue", "venue": v}})
    if kind == "contact" and len(a) >= 2:
        ct = {"@type": "contact", "phone_number": a[0], "first_name": a[1], "last_name": a[2] if len(a) > 2 else "",
              "vcard": "", "user_id": 0}
        return dict(base, **{"@type": "inputInlineQueryResultContact", "contact": ct,
                             "input_message_content": {"@type": "inputMessageContact", "contact": ct}})
    return None


MEDIA_RESULT_USAGE = ("usage: answermedia QUERYID [--cache S] [--personal] [--next OFFSET] [--caption TEXT] RESULT [+ RESULT]...   "
                      "(a bot account; RESULT: photo ID REMOTE_FILE_ID [WxH] | file ID REMOTE_FILE_ID [MIME] | gif ID REMOTE_FILE_ID | "
                      "video ID REMOTE_FILE_ID | audio ID REMOTE_FILE_ID [TITLE] | voice ID REMOTE_FILE_ID | sticker ID REMOTE_FILE_ID | "
                      "geo ID LAT LON [TITLE] | venue ID LAT LON TITLE ADDRESS | contact ID PHONE FIRST [LAST])")


def cmd_answermedia(rest):
    """answermedia QUERYID ... RESULT [+ RESULT]...: a bot answers an inline query with media, location, venue or contact results
    (answerInlineQuery); a photo or file is named by the remote file id of an object the bot owns."""
    try:
        p, o = split_opts(shlex.split(rest), {"--cache": 1, "--personal": 0, "--next": 1, "--caption": 1})
    except ValueError as e:
        return out("error " + str(e))
    if len(p) < 3:
        return out(MEDIA_RESULT_USAGE)
    groups, cur_g = [], []
    for w in p[1:]:
        if w == "+":
            groups.append(cur_g)
            cur_g = []
        else:
            cur_g.append(w)
    groups.append(cur_g)
    results = []
    for g in groups:
        x = media_result(g[0], g[1:], o.get("--caption", ""), None) if len(g) >= 2 else None
        if x is None:
            return out(MEDIA_RESULT_USAGE)
        results.append(x)
    check(request({"@type": "answerInlineQuery", "inline_query_id": p[0], "is_personal": bool(o.get("--personal")),
                   "button": None, "results": results, "cache_time": int(o.get("--cache", 0)),
                   "next_offset": o.get("--next", "")}), "answered inline query with %d result(s)" % len(results))


COMMANDS["answermedia"] = cmd_answermedia
HELP.update({
    "rich": ("rich CHAT BLOCK... | rich edit CHAT MSGID BLOCK... | rich draft CHAT [BLOCK...]",
             "a rich message of blocks (h1: h2: h3: p: pre: pre.LANG: footer: quote: list: olist: div photo:PATH[|CAPTION] video: audio: document: collage:P1|P2 slideshow:P1|P2 json:); options --rtl --auto --silent --protect "
             "--reply [SRCCHAT:]MSGID --topic ID; `sent rich: message id N`"),
    "richtext": ("richtext CHAT MSGID", "the blocks of a rich message as plain text, one line each; a media block ends with {photo WxH file=ID size=N remote=ID} (download ID)"),
    "answermedia": ("answermedia QUERYID [--cache S] [--personal] [--next OFF] [--caption TEXT] KIND ID ARG... [+ KIND ID ARG...]",
                    "bot account: answer an inline query with photo, file, gif, video, audio, voice, sticker (remote file ids), geo, venue or contact results"),
})
HELP["reply"] = (HELP["reply"][0].replace("reply CHAT MSGID", "reply CHAT [SRCCHAT:]MSGID").replace("TEXT", "[--quote TEXT [--quotepos N]] TEXT"),
                 HELP["reply"][1] + "; SRCCHAT:MSGID replies to a message of another chat, --quote names a part of the target")
HELP["send"] = (HELP["send"][0], HELP["send"][1] + "; --reply [SRCCHAT:]MSGID [--quote TEXT [--quotepos N]]; every send* media command "
                "and album take an http(s) URL instead of PATH (the node fetches it; --size WxH for a photo)")
HELP["setphoto"] = ("setphoto PATH " + PHOTO_OPTS, "set your profile photo; --animation sends an MP4 with the poster frame at --frame seconds, "
                    "--sticker or --emojisticker a sticker on a --bg fill")
HELP["chatphoto"] = ("chatphoto CHAT PATH " + PHOTO_OPTS, "set the photo of a chat (also an animation or a sticker, as setphoto)")
HELP["photos"] = (HELP["photos"][0], HELP["photos"][1] + "; an animated photo shows `animation=FILE_ID main frame Ns`")


def cmd_answerinlinegen(rest):
    """answerinlinegen QUERYID COUNT [--start N] [--next OFFSET] [--cache S] [--personal] [--idlen N] [--same-id]: answer an inline query with COUNT generated
    article results (ids g<start>.., titles `Result k`); --idlen pads an id to N bytes, --same-id gives every result the id `dup` (a bot account)."""
    try:
        p, o = split_opts(shlex.split(rest), {"--start": 1, "--next": 1, "--cache": 1, "--personal": 0, "--idlen": 1, "--same-id": 0})
    except ValueError as e:
        return out(str(e))
    if len(p) != 2 or not p[1].isdigit():
        return out("usage: answerinlinegen QUERYID COUNT [--start N] [--next OFFSET] [--cache S] [--personal] [--idlen N] [--same-id]   (a bot account)")
    first, results = int(o.get("--start", 1)), []
    for k in range(first, first + int(p[1])):
        rid = "dup" if o.get("--same-id") else "g%d" % k
        if o.get("--idlen"):
            rid = rid.ljust(int(o["--idlen"]), "x")
        results.append({"@type": "inputInlineQueryResultArticle", "id": rid, "url": "", "title": "Result %d" % k, "description": "",
                        "thumbnail_url": "", "thumbnail_width": 0, "thumbnail_height": 0,
                        "input_message_content": {"@type": "inputMessageText", "text": ftext("text of result %d" % k)}})
    check(request({"@type": "answerInlineQuery", "inline_query_id": p[0], "is_personal": bool(o.get("--personal")), "button": None,
                   "results": results, "cache_time": int(o.get("--cache", 0)), "next_offset": o.get("--next", "")}),
          "answered inline query with %d result(s)" % len(results))


COMMANDS["answerinlinegen"] = cmd_answerinlinegen


def cmd_botcommandsgen(rest):
    """botcommandsgen COUNT [--scope S] [--lang L]: set COUNT generated commands (cmd1 to cmdN) for a scope (a bot account; the list limit of Telegram is 100)."""
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--scope": 1, "--lang": 1})
    if len(p) != 1 or not p[0].isdigit():
        return out("usage: botcommandsgen COUNT [--scope S] [--lang L]   (a bot account)")
    scope = command_scope(o.get("--scope", "default"))
    if scope is None:
        return
    cmds = [{"@type": "botCommand", "command": "cmd%d" % k, "description": "generated command %d" % k} for k in range(1, int(p[0]) + 1)]
    check(request({"@type": "setCommands", "scope": scope, "language_code": o.get("--lang", ""), "commands": cmds}), "commands set: %d" % len(cmds))


COMMANDS["botcommandsgen"] = cmd_botcommandsgen


EVENT_FILTERS = ("message_edits", "message_deletions", "message_pins", "member_joins", "member_leaves", "member_invites", "member_promotions",
                 "member_restrictions", "info_changes", "setting_changes", "invite_link_changes", "video_chat_changes", "forum_changes")


def cmd_eventlog(rest):
    """eventlog CHAT [N] [--query Q] [--from EVENT_ID] [--user ID]... [--filter NAME]... [--all]: the admin log of a channel or supergroup with the
    options of getChatEventLog (filters: %s); one line per event `id=N TIME ACTION user=ID detail`; --all pages with from_event_id until the log ends
    (N is then the page size, at most 100) and prints the total.""" % ", ".join(EVENT_FILTERS)
    try:
        p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--query": 1, "--from": 1, "--user": 1, "--filter": 1, "--all": 0}, repeat=("--user", "--filter"))
    except ValueError as e:
        return out(str(e))
    if not p:
        return out("usage: eventlog CHAT [N] [--query Q] [--from EVENT_ID] [--user ID]... [--filter NAME]... [--all]")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    flt = None
    if o.get("--filter"):
        bad = [f for f in o["--filter"] if f not in EVENT_FILTERS]
        if bad:
            return out("unknown filter %s (filters: %s)" % (bad[0], " ".join(EVENT_FILTERS)))
        flt = {"@type": "chatEventLogFilters"}
        flt.update({f: f in o["--filter"] for f in EVENT_FILTERS})
    limit = int(p[1]) if len(p) > 1 else 20
    from_id, total, seen = int(o.get("--from", 0)), 0, set()
    while True:
        r = request({"@type": "getChatEventLog", "chat_id": chat, "query": o.get("--query", ""), "from_event_id": from_id, "limit": limit,
                     "filters": flt, "user_ids": [int(u) for u in (o.get("--user") or [])]})
        if not check(r):
            return
        evs = [e for e in (r.get("events") or []) if e["id"] not in seen]
        for e in evs:
            seen.add(e["id"])
            act = {k: v for k, v in e["action"].items() if k != "@type"}
            out("id=%s %s %s user=%s %s" % (e["id"], time.strftime("%H:%M:%S", time.localtime(e["date"])), e["action"]["@type"][len("chatEventAction"):] if e["action"]["@type"].startswith("chatEventAction") else e["action"]["@type"],
                                            (e.get("member_id") or {}).get("user_id"), json.dumps(act, ensure_ascii=False)[:140] if act else ""))
        total += len(evs)
        if not o.get("--all") or not evs:
            break
        from_id = min(e["id"] for e in evs)
    out("%d event(s)" % total)
    publish("count", total)


COMMANDS["eventlog"] = cmd_eventlog


def cmd_cell(rest):
    """cell a|b|any: choose the cell (edge) where the NEXT connections of this process go (tests/run_cells.sh: the forwarder of two cells reads
    $TDCLI_RUN_DIR/lb.target at every new connection). Accounts sign up and sign in on the chosen cell, an open client keeps its connection."""
    d = os.environ.get("TDCLI_RUN_DIR")
    w = rest.strip()
    if not d or not os.path.isdir(d) or not os.path.exists(os.path.join(d, "lb.target")):
        return out("cell: no two-cell runner (tests/run_cells.sh)")
    if w not in ("a", "b", "any"):
        return out("usage: cell a|b|any")
    with open(os.path.join(d, "lb.target"), "w") as fh:
        fh.write(w + "\n")
    out("cell: new connections go to %s" % w)


COMMANDS["cell"] = cmd_cell


def cmd_movecell(rest):
    """movecell USER_ID CELL [--settle S] [--target open|closed]: move a user to another cell with the `horn-move` tool of the Horn repo (tests/run_cells.sh gives it the
    database URLs of the two cells and of the global plane: $TDCLI_MOVE_BIN, $TDCLI_MOVE_GLOBAL, $TDCLI_MOVE_CELL1, $TDCLI_MOVE_CELL2). Prints the tool's output and
    `movecell: exit N`. After a move the user's clients are signed out by the nodes (AccountMoved); `cell a|b` then sends new connections to the new cell."""
    import subprocess
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--settle": 1, "--target": 1})
    need = ("TDCLI_MOVE_BIN", "TDCLI_MOVE_GLOBAL", "TDCLI_MOVE_CELL1", "TDCLI_MOVE_CELL2")
    if len(p) != 2 or not p[0].isdigit() or p[1] not in ("1", "2"):
        return out("usage: movecell USER_ID 1|2 [--settle SECONDS] [--target open|closed]")
    if any(not os.environ.get(k) for k in need):
        return out("movecell: no move harness (tests/run_cells.sh with HORN_MOVE_BIN set)")
    cmd = [os.environ["TDCLI_MOVE_BIN"], "move", "--global", os.environ["TDCLI_MOVE_GLOBAL"], "--cell", "1=" + os.environ["TDCLI_MOVE_CELL1"],
           "--cell", "2=" + os.environ["TDCLI_MOVE_CELL2"], "--user", p[0], "--to", p[1], "--settle-secs", o.get("--settle", "2"), "--wait-nodes-secs", "60"]
    if o.get("--target"):
        cmd += ["--target-state", o["--target"]]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        return out("movecell: %s" % e)
    for l in ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-12:]:
        out("  " + l)
    out("movecell: exit %d" % r.returncode)


COMMANDS["movecell"] = cmd_movecell


def cmd_movestatus(rest):
    """movestatus USER_ID: `horn-move status` of a user (the directory rows of the global plane)."""
    import subprocess
    if not rest.strip().isdigit() or not os.environ.get("TDCLI_MOVE_BIN"):
        return out("usage: movestatus USER_ID   (needs the move harness)")
    r = subprocess.run([os.environ["TDCLI_MOVE_BIN"], "status", "--global", os.environ["TDCLI_MOVE_GLOBAL"], "--user", rest.strip()],
                       capture_output=True, text=True, timeout=60, check=False)
    for l in ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-12:]:
        out("  " + l)
    out("movestatus: exit %d" % r.returncode)


COMMANDS["movestatus"] = cmd_movestatus


def _channel_raw_id(chat):
    """The Horn channel id of a TDLib supergroup or channel chat id (-1000000000000 - id)."""
    c = int(chat)
    return -c - 1000000000000 if c < -1000000000000 else c


def _move_tool_ready():
    need = ("TDCLI_MOVE_BIN", "TDCLI_MOVE_GLOBAL", "TDCLI_MOVE_CELL1", "TDCLI_MOVE_CELL2")
    return all(os.environ.get(k) for k in need)


def cmd_movechannel(rest):
    """movechannel CHAT_ID 1|2 [--settle S] [--forward S] [--precopy] [--with-polls] [--max-rows N] [--target open|closed]: `horn-move channel-move` (docs/runbooks/move-channel.md): the
    home cell of a supergroup or channel moves with its whole box. CHAT_ID is the TDLib chat id (the tool takes the raw channel id). Prints the tool's JSON line and `movechannel: exit N`."""
    import subprocess
    p, o = split_opts(shlex.split(rest) if rest.strip() else [], {"--settle": 1, "--forward": 1, "--max-rows": 1, "--target": 1, "--precopy": 0, "--with-polls": 0})
    if len(p) != 2 or not re.fullmatch(r"-?\d+", p[0]) or p[1] not in ("1", "2"):
        return out("usage: movechannel CHAT_ID 1|2 [--settle S] [--forward S] [--precopy] [--with-polls] [--max-rows N] [--target open|closed]")
    if not _move_tool_ready():
        return out("movechannel: no move harness (tests/run_cells.sh with HORN_MOVE_BIN set)")
    cmd = [os.environ["TDCLI_MOVE_BIN"], "channel-move", "--global", os.environ["TDCLI_MOVE_GLOBAL"], "--cell", "1=" + os.environ["TDCLI_MOVE_CELL1"],
           "--cell", "2=" + os.environ["TDCLI_MOVE_CELL2"], "--channel", str(_channel_raw_id(p[0])), "--to", p[1], "--settle-secs", o.get("--settle", "3"),
           "--wait-cells-secs", "60", "--forward-secs", o.get("--forward", "600")]
    if o.get("--max-rows"):
        cmd += ["--max-rows", o["--max-rows"]]
    if o.get("--target"):
        cmd += ["--target-state", o["--target"]]
    if "--precopy" in o:
        cmd += ["--precopy"]
    if "--with-polls" in o:
        cmd += ["--with-polls"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=400, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        return out("movechannel: %s" % e)
    for l in ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-12:]:
        out("  " + l)
    out("movechannel: exit %d" % r.returncode)


def cmd_movechannelstatus(rest):
    """movechannelstatus CHAT_ID [purge|abort]: `horn-move channel-status` (or channel-purge, channel-abort) of a supergroup or channel."""
    import subprocess
    p = shlex.split(rest) if rest.strip() else []
    if not p or not re.fullmatch(r"-?\d+", p[0]) or (len(p) > 1 and p[1] not in ("purge", "abort")) or not os.environ.get("TDCLI_MOVE_BIN"):
        return out("usage: movechannelstatus CHAT_ID [purge|abort]   (needs the move harness)")
    sub = {"purge": "channel-purge", "abort": "channel-abort"}.get(p[1] if len(p) > 1 else "", "channel-status")
    cmd = [os.environ["TDCLI_MOVE_BIN"], sub, "--global", os.environ["TDCLI_MOVE_GLOBAL"], "--channel", str(_channel_raw_id(p[0]))]
    if sub != "channel-status":
        cmd += ["--cell", "1=" + os.environ["TDCLI_MOVE_CELL1"], "--cell", "2=" + os.environ["TDCLI_MOVE_CELL2"]]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
    for l in ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-12:]:
        out("  " + l)
    out("movechannelstatus: exit %d" % r.returncode)


COMMANDS["movechannel"] = cmd_movechannel
COMMANDS["movechannelstatus"] = cmd_movechannelstatus


def main():
    global MAIN, interactive
    MAIN = Account("main", args.dir, args.phone, args.first, args.last, args.password, args.code)
    accounts["main"] = MAIN
    threading.Thread(target=receiver, daemon=True).start()
    threading.Thread(target=printer, daemon=True).start()
    MAIN.bot_token = args.bot_token
    interactive = sys.stdin.isatty() and not args.script and not args.replay
    MAIN.manual, MAIN.email = args.manual or args.phone == "-", args.email
    MAIN.prompt_ok = interactive and not MAIN.bot_token and not MAIN.manual
    MAIN.code_given, MAIN.password_given = CODE_GIVEN, PASSWORD_GIVEN
    MAIN.start()
    tl.acct = MAIN
    if MAIN.manual:
        wait_manual_state(MAIN, bool(args.phone) and args.phone != "-")
        out("manual login, state %s (drive it with `auth ...`)" % MAIN.state["auth"])
    elif not MAIN.auth_ready.wait(600 if MAIN.prompt_ok else 60):
        out("login did not finish within %d s (state: %s)" % (600 if MAIN.prompt_ok else 60, MAIN.state["auth"]))
        return 1
    else:
        MAIN.state["me"] = request({"@type": "getMe"})
        if online_on and not MAIN.bot_token:
            go_online(True)
        out("logged in as %s (id %s, %s)" % (MAIN.state["me"].get("first_name"), MAIN.state["me"].get("id"),
                                             MAIN.state["me"].get("phone_number")))
        MAIN.publish("user", MAIN.state["me"].get("id"), False)
    save_history = setup_readline() if interactive else None
    try:
        if args.replay:
            run_replay(args.replay)
        if args.script or not args.replay:
            if interactive:
                while True:
                    try:
                        line = input(args.prompt)
                    except EOFError:
                        break
                    if not command(line):
                        break
            else:
                src = open(args.script) if args.script else sys.stdin
                for line in script_lines(src):
                    if not command(line):
                        break
                else:
                    time.sleep(2)   # input ended: give pending updates a moment
    except KeyboardInterrupt:
        pass
    if save_history:
        save_history()
    for a in list(accounts.values()):
        if online_on and a.state["me"] and not a.bot_token:
            with as_account(a):
                go_online(False)
        if not a.state["closed"]:      # a client closed by the script (`call close`) is gone: TDLib crashes on a second close
            a.send({"@type": "close"})
    for _ in range(50):
        if all(a.state["closed"] for a in accounts.values()):
            break
        time.sleep(0.1)
    tl.acct = MAIN
    if FAILS["expect"]:
        out("%d expect(s) failed" % FAILS["expect"])
    if FAILS["wait"]:
        out("%d wait(s) failed" % FAILS["wait"])
    if FAILS["error"]:
        out("%d script error(s)" % FAILS["error"])
    return 1 if any(FAILS.values()) else 0


sys.exit(main())
