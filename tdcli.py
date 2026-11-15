#!/usr/bin/env python3
"""tdcli: a command-line client on libtdjson, for testing a Horn dev server. Python standard library only.

  tdcli.py --dir PROFILE_DIR --phone +6511111111 [--first Ada --last Horn] [--code 12345] [--lib PATH]
           [--script FILE] [--record FILE.jsonl] [--replay FILE.jsonl] [--raw] [--timeout SECONDS] [--nowait]
           [--prompt TEXT] [--api-id N] [--api-hash HEX] [--bot-token TOKEN] [--manual] [--email ADDRESS]
  Environment: TDCLI_LIB (default for --lib), TDCLI_API_ID, TDCLI_API_HASH (defaults for --api-id and --api-hash),
  TDCLI_OPERATOR_LOG (the node's operator log, where the mailed codes are read).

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
Presence      online on|off   (default on while tdcli is open; TDLib refreshes it at the server-set online_update_period_ms)
Accounts      account NAME PHONE [--first F] [--last L] [--code C] [--password P] | accounts | as NAME COMMAND...
              (several accounts in one process, each with its own directory under DIR/account-NAME; `as B send ...`)
Scripts       set NAME VALUE | vars | capture NAME [message|chat|user|file] | COMMAND ... > NAME | flush
              wait TEXT [SECONDS] | waitfor TYPE [SECONDS] | expect [-t SECONDS] [not|re] TEXT
              $NAME and ${NAME} expand in every later line ($$ is a dollar sign); a trailing ` &` runs a command in the
              background (`press ... &`, then answer as the bot)
Testing       probe [write] | watch on|off | raw on|off | updates on|off|only TYPE... | timeout [SECONDS]
              nowait on|off | sleep SECONDS | echo TEXT | help [COMMAND|all] | quit
              (`expect` checks the last command's output of the account; a failed expect makes the exit status 1)
"""
import argparse
import ctypes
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
                       "database_encryption_key": "", "use_file_database": True, "use_chat_info_database": True,
                       "use_message_database": True, "use_secret_chats": False, "api_id": args.api_id,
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
            elif t == "updateChatFolders":
                self.folders = ev.get("chat_folders", [])
            elif t == "updateSavedMessagesTopic":
                self.saved[ev["topic"]["id"]] = ev["topic"]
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
    if t == "messageForumTopicIsClosedToggled":
        return "* topic %s" % ("closed" if content.get("is_closed") else "reopened")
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
        ev["chat_id"], text_of((ev.get("draft_message") or {}).get("input_message_text", {"@type": "none"}))
        if ev.get("draft_message") else "cleared"),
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


def update_enabled(t):
    if UPDATES["mode"] == "off":
        return False
    if UPDATES["mode"] == "only":
        return norm_type(t) in UPDATES["only"]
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


def reply_to(msg_id):
    return {"@type": "inputMessageReplyToMessage", "message_id": int(msg_id)}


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
    if len(p) > 1:
        ids = [int(p[1])]
    else:  # every unread incoming message in the last page
        h = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": 0, "offset": 0, "limit": 50,
                     "only_local": False})
        ids = [m["id"] for m in h.get("messages") or [] if not m.get("is_outgoing")]
    if ids:
        check(request({"@type": "viewMessages", "chat_id": chat, "message_ids": ids, "force_read": True,
                       "source": {"@type": "messageSourceChatHistory"}}), "read %d message(s)" % len(ids))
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
    ns = {"@type": "chatNotificationSettings", "use_default_mute_for": False, "mute_for": secs,
          "use_default_sound": True, "use_default_show_preview": True, "use_default_mute_stories": True,
          "use_default_story_sound": True, "use_default_show_story_poster": True,
          "use_default_disable_pinned_message_notifications": True,
          "use_default_disable_mention_notifications": True}
    check(request({"@type": "setChatNotificationSettings", "chat_id": chat, "notification_settings": ns}),
          "muted for %d s" % secs if secs else "unmuted")


def file_input(path):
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
    r = request({"@type": "toggleMessageSenderIsBlocked", "sender_id": sender_of(rest), "is_blocked": block})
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
        chat, p = chat_args(arg, 2, "channel photo CHAT PATH")
        f = file_input(p[1]) if chat else None
        if f:
            check(request({"@type": "setChatPhoto", "chat_id": chat,
                           "photo": {"@type": "inputChatPhotoStatic", "photo": f}}), "chat photo set")
    elif sub == "slow":
        chat, p = chat_args(arg, 2, "channel slow CHAT SECONDS")
        if chat:
            check(request({"@type": "setChatSlowModeDelay", "chat_id": chat, "slow_mode_delay": int(p[1])}),
                  "slow mode %s s" % p[1])
    elif sub == "invite":
        chat, p = chat_args(arg, 1, "channel invite CHAT [approval] [LIMIT]")
        if chat:
            r = request({"@type": "createChatInviteLink", "chat_id": chat, "name": "tdcli", "expiration_date": 0,
                         "member_limit": int(p[2]) if len(p) > 2 else 0,
                         "creates_join_request": len(p) > 1 and p[1] == "approval"})
            if check(r):
                out("invite link: %s" % r.get("invite_link"))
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
            out("photo %s  %d size(s)%s" % (ph.get("id"), len(sizes),
                                           "  file=%s" % sizes[-1]["photo"]["id"] if sizes else ""))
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
    f = file_input(rest.strip())
    if f:
        check(request({"@type": "setProfilePhoto", "photo": {"@type": "inputChatPhotoStatic", "photo": f},
                       "is_public": False}), "photo set")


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
    elif p[0] in ("default", "recent"):
        r = request({"@type": {"default": "getDefaultEmojiStatuses", "recent": "getRecentEmojiStatuses"}[p[0]]})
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
                                                                         ("message", "chat", "user", "file", "query", "inline")):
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
    if p and p[0] in ("on", "off"):
        UPDATES["mode"] = p[0]
    elif p and p[0] == "only" and len(p) > 1:
        UPDATES["mode"], UPDATES["only"] = "only", {norm_type(x) for x in p[1:]}
    elif p:
        return out("usage: updates on|off|only TYPE...")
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
    usage = "usage: account NAME PHONE [--first F] [--last L] [--code C] [--password P] | account NAME --bot-token TOKEN"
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
            del accounts[p[0]]
        return
    name, phone, opts = p[0], p[1], {"--first": name_default(p[0]), "--last": "User", "--code": args.code,
                                      "--password": "", "--email": None}
    rest_args = p[2:]
    manual = phone == "-" or "--manual" in rest_args     # PHONE `-` is a login by QR code or by hand
    rest_args = [x for x in rest_args if x != "--manual"]
    while rest_args:
        if rest_args[0] not in opts or len(rest_args) < 2:
            return out(usage)
        opts[rest_args[0]] = rest_args[1]
        rest_args = rest_args[2:]
    if name in accounts:
        return out("account %s exists" % name)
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
    else:
        del accounts[name]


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
              "--reply": 1}
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
AUDIO_EXT = (".mp3", ".m4a", ".ogg", ".oga", ".wav", ".flac", ".aac", ".opus")


def media_dims(path, o, default_w=1, default_h=1):
    """(duration, width, height) for a media file: from --duration / --size, else the file header."""
    dur, w, h = None, None, None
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
    path = f["path"]
    dur, w, h = media_dims(path, o)
    if kind == "document":
        return {"@type": "inputMessageDocument", "document": {"@type": "inputDocument", "document": f}, "caption": caption}
    if kind == "photo":
        im = image_size(path)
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
        im = image_size(path)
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
    return "photo" if p.endswith(IMAGE_EXT) else "video" if p.endswith(VIDEO_EXT) else \
        "audio" if p.endswith(AUDIO_EXT) else "document"


def send_content(chat, content, reply=None, label="sent", options=None, markup=None):
    req = {"@type": "sendMessage", "chat_id": chat, "input_message_content": content}
    if markup:
        req["reply_markup"] = markup
    if reply:
        req["reply_to"] = reply_to(reply)
    if options:
        req["options"] = options
    r = request(req)
    if check(r):
        report_sent(label, r)
    return r


SEND_SPEC = {"--md": 0, "--html": 0, "--silent": 0, "--protect": 0, "--nopreview": 0, "--entity": 1, "--kb": 1}


def text_message(chat, text, o, reply=None, label="sent"):
    ft = build_text(text, o)
    if ft is None:
        return
    content = {"@type": "inputMessageText", "text": ft}
    if o.get("--nopreview"):
        content["link_preview_options"] = {"@type": "linkPreviewOptions", "is_disabled": True}
    send_content(chat, content, reply=reply, label=label, options=send_options(o),
                 markup=kb_markup(o["--kb"]) if o.get("--kb") else None)


def cmd_send(rest):
    ref, _, text = rest.partition(" ")
    chat = resolve_chat(ref) if ref else None
    if chat is None:
        return out("usage: send CHAT [--md|--html] [--silent] [--protect] [--nopreview] "
                   "[--entity T:OFF:LEN[:ARG]] TEXT") if not ref else None
    o, text = lead_opts(text, SEND_SPEC)
    if text.strip() or o.get("--entity"):
        text_message(chat, text, o)
    else:
        out("usage: send CHAT [--md|--html] [--silent] [--protect] [--nopreview] "
            "[--entity T:OFF:LEN[:ARG]] TEXT")


def cmd_reply(rest):
    p = rest.split(None, 2)
    if len(p) < 3:
        return out("usage: reply CHAT MSGID [--md|--html|--silent|--protect|--nopreview] TEXT")
    chat = resolve_chat(p[0])
    if chat is not None:
        o, text = lead_opts(p[2], SEND_SPEC)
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
        if o.get("--nopreview"):
            content["link_preview_options"] = {"@type": "linkPreviewOptions", "is_disabled": True}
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
    if len(p) < 4:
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
             "--revote": 0, "--silent": 0, "--protect": 0}


def cmd_poll(rest):
    p, o = split_opts(shlex.split(rest), POLL_SPEC)
    if len(p) < 4:
        return out("usage: poll CHAT QUESTION OPTION OPTION... [--public] [--multi] [--quiz INDEX[,INDEX]] "
                   "[--explanation TEXT] [--period SECONDS] [--close TIME] [--revote]")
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
    if len(p) < 3:
        return out("usage: voters CHAT MSGID OPTION_INDEX [LIMIT]")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "getPollVoters", "chat_id": chat, "message_id": int(p[1]), "option_id": int(p[2]),
                     "offset": 0, "limit": int(p[3]) if len(p) > 3 else 50})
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
    """`TEXT=DATA` (callback) or `TEXT=url:URL`; a `|` between items starts a new row."""
    rows, row = [], []
    for it in items:
        if it == "|":
            rows.append(row)
            row = []
            continue
        text, _, data = it.partition("=")
        if data.startswith("url:"):
            typ = {"@type": "inlineKeyboardButtonTypeUrl", "url": data[4:]}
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
    toks = shlex.split(rest) if rest.strip() else []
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
    return {"Text": "text", "RequestPhoneNumber": "request-phone", "RequestLocation": "request-location",
            "RequestUsers": "request-users", "RequestChat": "request-chat", "RequestPoll": "request-poll",
            "WebApp": "webapp"}.get(k, k.lower()), ""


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
    p = shlex.split(rest)
    if len(p) != 2:
        return out("usage: setmenu TEXT URL   (a bot account; sets its menu button, TDLib needs a text)")
    check(request({"@type": "setMenuButton", "user_id": 0, "menu_button": {"@type": "botMenuButton", "text": p[0],
                                                                         "url": p[1]}}), "menu button set")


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
    "setmenu": ("setmenu TEXT URL", "bot account: set the menu button"),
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
    "updates": ("updates on|off|only TYPE...", "which updates print as one line (`updates` lists the types)"),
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
            names = [x.get("username") for x in (u.get("usernames") or {}).get("active_usernames", [])]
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
            un = [x.get("username") for x in (g.get("usernames") or {}).get("active_usernames", [])]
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


def list_members(chat, kind="recent", limit=200):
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
    r = request({"@type": "getSupergroupMembers", "supergroup_id": t["supergroup_id"], "filter": flt, "offset": 0,
                 "limit": limit})
    if check(r):
        for m in r.get("members", []):
            out(member_line(m))
        out("%d of %s member(s)" % (len(r.get("members", [])), r.get("total_count")))


def cmd_members(rest):
    p = shlex.split(rest)
    if not p:
        return out("usage: members CHAT [recent|admins|banned|restricted|bots|contacts|search:QUERY]")
    chat = resolve_chat(p[0])
    if chat is not None:
        list_members(chat, p[1] if len(p) > 1 else "recent")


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
    "emojistatus": ("emojistatus | default | recent", "show the emoji status, or list the default or recent ones "
                    "(TDLib lets only Premium accounts set one: not built)"),
    "proxy": ("proxy list | add SERVER PORT socks5|http|mtproto [USER PASS | SECRET] [--enable] | remove ID | enable ID | "
              "disable", "proxies are kept by TDLib itself; nothing reaches the server"),
    "stickers": ("stickers [installed|masks|emoji|trending|archived|recent|favorite]", "list sticker sets or stickers"),
    "recent": ("recent [stickers|chats]", "recently used stickers, or recently opened chats"),
    "savedgifs": ("savedgifs", "list the saved GIFs"),
})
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
        out("bad arguments: %s: %s" % (type(e).__name__, e))
    if cap:
        if acct.published:
            VARS[cap] = str(acct.published[0][1])
            acct.out("captured %s=%s" % (cap, VARS[cap]), "w")
        else:
            FAILS["error"] += 1
            acct.out("CAPTURE FAILED: the command produced no id for > %s" % cap, "x")
    return result is not False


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
                for line in src:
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
