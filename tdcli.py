#!/usr/bin/env python3
"""tdcli: a command-line client on libtdjson, for testing a Horn dev server. Python standard library only.

  tdcli.py --dir PROFILE_DIR --phone +6511111111 [--first Ada --last Horn] [--code 12345] [--lib PATH]
           [--script FILE] [--record FILE.jsonl] [--replay FILE.jsonl] [--raw] [--timeout SECONDS] [--nowait]
           [--prompt TEXT] [--api-id N] [--api-hash HEX]
  Environment: TDCLI_LIB (default for --lib), TDCLI_API_ID, TDCLI_API_HASH (defaults for --api-id and --api-hash).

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
Rich          album CHAT PATH PATH... | poll CHAT QUESTION OPTION... [--public] [--multi]
Account       setname FIRST [LAST] | setbio TEXT | setusername NAME | setphoto PATH | photos [USER_ID] | delphoto ID
              privacy status|photo|phone|invites|forwards|findbyphone|calls|bio|birthdate [all|contacts|nobody]
              topchats | chatphoto CHAT PATH
              password set NEW [HINT] | password change OLD NEW | password remove OLD | terminate SESSION_ID | logout
Presence      online on|off   (default on while tdcli is open; TDLib refreshes it at the server-set online_update_period_ms)
Accounts      account NAME PHONE [--first F] [--last L] [--code C] [--password P] | accounts | as NAME COMMAND...
              (several accounts in one process, each with its own directory under DIR/account-NAME; `as B send ...`)
Scripts       set NAME VALUE | vars | capture NAME [message|chat|user|file] | COMMAND ... > NAME | flush
              wait TEXT [SECONDS] | waitfor TYPE [SECONDS] | expect [-t SECONDS] [not|re] TEXT
              $NAME and ${NAME} expand in every later line ($$ is a dollar sign)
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
import shlex
import sys
import threading
import time

DEFAULT_LIB = os.environ.get("TDCLI_LIB", "/Users/dparhate/horn-work/k8/td/build/libtdjson.dylib")

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True, help="profile directory (TDLib database + files + log)")
ap.add_argument("--lib", default=DEFAULT_LIB, help="libtdjson path (default: $TDCLI_LIB)")
ap.add_argument("--phone")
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
args = ap.parse_args()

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
        if t == "authorizationStateWaitTdlibParameters":
            self.send({"@type": "setTdlibParameters", "use_test_dc": args.test_dc,
                       "database_directory": os.path.join(self.dir, "db"),
                       "files_directory": os.path.join(self.dir, "files"),
                       "database_encryption_key": "", "use_file_database": True, "use_chat_info_database": True,
                       "use_message_database": True, "use_secret_chats": False, "api_id": args.api_id,
                       "api_hash": args.api_hash, "system_language_code": "en", "device_model": "tdcli",
                       "system_version": "", "application_version": "0.2"})
        elif t == "authorizationStateWaitPhoneNumber":
            if self.phone:
                self.send({"@type": "setAuthenticationPhoneNumber", "phone_number": self.phone})
            else:
                self.out("no --phone given; use: call setAuthenticationPhoneNumber {\"phone_number\": \"+...\"}")
        elif t == "authorizationStateWaitCode":
            self.send({"@type": "checkAuthenticationCode", "code": self.code})
        elif t == "authorizationStateWaitRegistration":
            self.send({"@type": "registerUser", "first_name": self.first, "last_name": self.last})
        elif t == "authorizationStateWaitPassword":
            self.send({"@type": "checkAuthenticationPassword", "password": self.password})
        elif t == "authorizationStateReady":
            self.auth_ready.set()
        elif t == "authorizationStateClosed":
            self.state["closed"] = True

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
    a.out("%s[%s] chat=%s id=%s %s: %s%s" % (prefix, stamp, m["chat_id"], m["id"], who, text_of(m["content"]),
                                              "  (outgoing)" if m.get("is_outgoing") else ""))
    if not (track and m.get("is_outgoing")):
        a.publish("message", m["id"], False)
        a.publish("chat", m["chat_id"], False)
        if sender.get("@type") == "messageSenderUser":
            a.publish("user", sender["user_id"], False)
        fid = find_file(m["content"])
        if fid:
            a.publish("file", fid, False)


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


def send_content(chat, content, reply=None, label="sent"):
    req = {"@type": "sendMessage", "chat_id": chat, "input_message_content": content}
    if reply:
        req["reply_to"] = reply_to(reply)
    r = request(req)
    if check(r):
        report_sent(label, r)
    return r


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


def cmd_history(rest):
    p = shlex.split(rest)
    chat = resolve_chat(p[0]) if p else None
    if chat is None:
        return
    r = request({"@type": "getChatHistory", "chat_id": chat, "from_message_id": 0, "offset": 0,
                 "limit": int(p[1]) if len(p) > 1 else 20, "only_local": False})
    if check(r):
        for m in reversed(r.get("messages") or []):
            show_message(m)
        out("%d message(s)" % len(r.get("messages") or []))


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


def cmd_send(rest):
    ref, _, text = rest.partition(" ")
    chat = resolve_chat(ref) if ref else None
    if chat is not None and text.strip():
        send_content(chat, {"@type": "inputMessageText", "text": ftext(text)})
    elif chat is not None or not ref:
        out("usage: send CHAT TEXT")


def cmd_reply(rest):
    p = rest.split(None, 2)
    if len(p) < 3:
        return out("usage: reply CHAT MSGID TEXT")
    chat = resolve_chat(p[0])
    if chat is not None:
        send_content(chat, {"@type": "inputMessageText", "text": ftext(p[2])}, reply=p[1], label="replied")


def cmd_edit(rest):
    p = rest.split(None, 2)
    if len(p) < 3:
        return out("usage: edit CHAT MSGID TEXT")
    chat = resolve_chat(p[0])
    if chat is not None:
        r = request({"@type": "editMessageText", "chat_id": chat, "message_id": int(p[1]),
                     "input_message_content": {"@type": "inputMessageText", "text": ftext(p[2])}})
        check(r, "edited: message id %s" % r.get("id"))


def cmd_delete(rest):
    p = rest.split()
    if len(p) < 2:
        return out("usage: delete CHAT MSGID [me]")
    chat = resolve_chat(p[0])
    if chat is not None:
        check(request({"@type": "deleteMessages", "chat_id": chat, "message_ids": [int(p[1])],
                       "revoke": not (len(p) > 2 and p[2] == "me")}), "deleted")


def cmd_forward(rest):
    p = rest.split()
    if len(p) < 3:
        return out("usage: forward FROM_CHAT TO_CHAT MSGID")
    src, dst = resolve_chat(p[0]), resolve_chat(p[1])
    if src is not None and dst is not None:
        r = request({"@type": "forwardMessages", "chat_id": dst, "from_chat_id": src, "message_ids": [int(p[2])],
                     "send_copy": False, "remove_caption": False})
        if check(r):
            out("forwarded: %s" % ", ".join(str(m["id"]) for m in r.get("messages", []) if m))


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


def cmd_search(rest):
    ref, _, q = rest.partition(" ")
    chat = resolve_chat(ref) if ref else None
    if chat is None or not q.strip():
        return out("usage: search CHAT QUERY") if chat is not None or not ref else None
    r = request({"@type": "searchChatMessages", "chat_id": chat, "query": q, "from_message_id": 0, "offset": 0,
                 "limit": 20, "filter": {"@type": "searchMessagesFilterEmpty"}})
    if check(r):
        for m in r.get("messages") or []:
            show_message(m)
        out("%d match(es)" % len(r.get("messages") or []))


def cmd_searchall(rest):
    r = request({"@type": "searchMessages", "chat_list": {"@type": "chatListMain"}, "query": rest, "offset": "",
                 "limit": 20, "filter": {"@type": "searchMessagesFilterEmpty"}, "min_date": 0, "max_date": 0})
    if check(r):
        for m in r.get("messages") or []:
            show_message(m)
        out("%d match(es)" % len(r.get("messages") or []))


def file_input(path):
    path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(path):
        out("no such file: " + path)
        return None
    return {"@type": "inputFileLocal", "path": path}


def cmd_sendfile(rest, kind="document"):
    p = shlex.split(rest)
    if len(p) < 2:
        return out("usage: send%s CHAT PATH%s" % (kind if kind != "document" else "file",
                                                  " [SECONDS]" if kind == "voice" else " [CAPTION]"))
    chat = resolve_chat(p[0])
    f = file_input(p[1]) if chat is not None else None
    if f is None:
        return
    caption = ftext(" ".join(p[2:]) if kind != "voice" else "")
    if kind == "document":
        content = {"@type": "inputMessageDocument", "document": {"@type": "inputDocument", "document": f},
                   "caption": caption}
    elif kind == "photo":
        content = {"@type": "inputMessagePhoto", "photo": {"@type": "inputPhoto", "photo": f, "width": 1,
                                                           "height": 1}, "caption": caption}
    else:
        content = {"@type": "inputMessageVoiceNote", "voice_note": {
            "@type": "inputVoiceNote", "voice_note": f, "duration": int(p[2]) if len(p) > 2 else 1},
            "caption": caption}
    send_content(chat, content, label="sent " + kind)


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
        chat, p = chat_args(arg, 1, "channel links CHAT")
        if chat:
            r = request({"@type": "getChatInviteLinks", "chat_id": chat, "creator_user_id": state["me"]["id"],
                         "is_revoked": False, "offset_date": 0, "offset_invite_link": "", "limit": 50})
            if check(r):
                for l in r.get("invite_links", []):
                    out("%s  joined=%s pending=%s" % (l.get("invite_link"), l.get("member_count"),
                                                      l.get("pending_join_request_count")))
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
    elif sub in ("ban", "unban", "restrict"):
        chat, p = chat_args(arg, 2, "channel ban|unban CHAT USER_ID [SECONDS]")
        if chat:
            st = {"@type": "chatMemberStatusBanned", "banned_until_date": int(time.time()) + int(p[2])
                  if len(p) > 2 else 0} if sub == "ban" else {"@type": "chatMemberStatusLeft"}
            check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]),
                           "status": st}), sub)
    elif sub in ("promote", "demote"):
        chat, p = chat_args(arg, 2, "channel promote CHAT USER_ID [TITLE] | demote CHAT USER_ID")
        if chat:
            if sub == "promote":
                rights = dict.fromkeys(ADMIN_RIGHTS, True)
                rights.update({"@type": "chatAdministratorRights", "is_anonymous": False})
                rights.update(can_manage_topics=False, can_manage_video_chats=False, can_post_stories=False,
                              can_edit_stories=False, can_delete_stories=False, can_manage_direct_messages=False)
                st = {"@type": "chatMemberStatusAdministrator", "custom_title": p[2] if len(p) > 2 else "",
                      "can_be_edited": True, "rights": rights}
            else:
                st = {"@type": "chatMemberStatusMember"}
            check(request({"@type": "setChatMemberStatus", "chat_id": chat, "member_id": sender_of(p[1]),
                           "status": st}), sub + "d")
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
            "approve|decline CHAT USER | ban CHAT USER [SECS] | unban CHAT USER | promote CHAT USER [TITLE] | "
            "demote CHAT USER | members CHAT [recent|admins|banned|search:Q] | log CHAT [N] | info CHAT | "
            "hidemembers CHAT on|off | find QUERY | delete CHAT")


def cmd_album(rest):
    p = shlex.split(rest)
    if len(p) < 3:
        return out("usage: album CHAT PATH PATH... (2 to 10 photos or documents; photo if the extension is an image)")
    chat = resolve_chat(p[0])
    if chat is None:
        return
    contents = []
    for i, path in enumerate(p[1:]):
        f = file_input(path)
        if f is None:
            return
        cap = ftext("album %d" % (i + 1))
        if path.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            contents.append({"@type": "inputMessagePhoto", "photo": {"@type": "inputPhoto", "photo": f, "width": 1,
                                                                    "height": 1}, "caption": cap})
        else:
            contents.append({"@type": "inputMessageDocument", "document": {"@type": "inputDocument", "document": f},
                             "caption": cap})
    r = request({"@type": "sendMessageAlbum", "chat_id": chat, "input_message_contents": contents})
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


def cmd_poll(rest):
    p = shlex.split(rest)
    if len(p) < 4:
        return out("usage: poll CHAT QUESTION OPTION OPTION... [--public] [--multi]")
    flags = [x for x in p if x in ("--public", "--multi")]
    p = [x for x in p if x not in flags]
    chat = resolve_chat(p[0])
    if chat is not None:
        send_content(chat, {"@type": "inputMessagePoll", "question": ftext(p[1]),
                            "options": [{"@type": "inputPollOption", "text": ftext(o)} for o in p[2:]],
                            "is_anonymous": "--public" not in flags, "allows_multiple_answers": "--multi" in flags,
                            "type": {"@type": "inputPollTypeRegular"}, "open_period": 0, "close_date": 0,
                            "is_closed": False}, label="poll")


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
           "findbyphone": "AllowFindingByPhoneNumber", "calls": "AllowCalls", "bio": "ShowBio", "birthdate": "ShowBirthdate"}
PRIVACY_RULES = {"all": "userPrivacySettingRuleAllowAll", "contacts": "userPrivacySettingRuleAllowContacts",
                 "nobody": "userPrivacySettingRuleRestrictAll"}


def cmd_privacy(rest):
    p = rest.split()
    if not p or p[0] not in PRIVACY or (len(p) > 1 and p[1] not in PRIVACY_RULES):
        return out("usage: privacy %s [all|contacts|nobody]" % "|".join(PRIVACY))
    setting = {"@type": "userPrivacySetting" + PRIVACY[p[0]]}
    if len(p) > 1:
        check(request({"@type": "setUserPrivacySettingRules", "setting": setting,
                       "rules": {"@type": "userPrivacySettingRules", "rules": [{"@type": PRIVACY_RULES[p[1]]}]}}),
              "%s -> %s" % (p[0], p[1]))
    r = request({"@type": "getUserPrivacySettingRules", "setting": setting})
    if check(r):
        out("%s: %s" % (p[0], ", ".join(x["@type"][len("userPrivacySettingRule"):] for x in r.get("rules", []))
                         or "none (TDLib omits a bare restrict-all: nobody)"))


def cmd_topchats(rest):
    r = request({"@type": "getTopChats", "category": {"@type": "topChatCategoryUsers"}, "limit": 10})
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


def cmd_password(rest):
    p = shlex.split(rest)
    if len(p) >= 2 and p[0] == "set":
        r = request({"@type": "setPassword", "old_password": "", "new_password": p[1],
                     "new_hint": p[2] if len(p) > 2 else "", "set_recovery_email_address": False})
    elif len(p) == 3 and p[0] == "change":
        r = request({"@type": "setPassword", "old_password": p[1], "new_password": p[2], "new_hint": "",
                     "set_recovery_email_address": False})
    elif len(p) == 2 and p[0] == "remove":
        r = request({"@type": "setPassword", "old_password": p[1], "new_password": "", "new_hint": "",
                     "set_recovery_email_address": False})
    else:
        return out("usage: password set NEW [HINT] | change OLD NEW | remove OLD")
    check(r, "password state: has_password=%s" % r.get("has_password"))


def cmd_sessions(rest):
    r = request({"@type": "getActiveSessions"})
    if check(r):
        for s in r.get("sessions", []):
            out("%s  %s%s  %s %s  ip=%s" % (s["id"], s.get("device_model", ""), " (current)" if s.get("is_current") else "",
                                          s.get("application_name", ""), s.get("application_version", ""),
                                          s.get("ip_address", "")))
        out("%d session(s)" % len(r.get("sessions", [])))


def cmd_terminate(rest):
    check(request({"@type": "terminateSession", "session_id": rest.strip()}), "terminated")


def cmd_logout(rest):
    check(request({"@type": "logOut"}), "logged out")


def cmd_call(rest):
    typ, _, js = rest.partition(" ")
    pretty(request(dict(json.loads(js) if js.strip() else {}, **{"@type": typ})))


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
    if not p or len(p) > 2 or not re.fullmatch(r"[A-Za-z_]\w*", p[0]) or (len(p) > 1 and p[1] not in
                                                                         ("message", "chat", "user", "file")):
        return out("usage: capture NAME [message|chat|user|file]")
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
        if online_on:
            go_online(True)
    return True


def cmd_account(rest):
    p = shlex.split(rest)
    usage = "usage: account NAME PHONE [--first F] [--last L] [--code C] [--password P]"
    if len(p) < 2 or p[0].startswith("-") or not re.fullmatch(r"[A-Za-z0-9_-]+", p[0]):
        return out(usage)
    name, phone, opts = p[0], p[1], {"--first": name_default(p[0]), "--last": "User", "--code": args.code,
                                      "--password": ""}
    rest_args = p[2:]
    while rest_args:
        if rest_args[0] not in opts or len(rest_args) < 2:
            return out(usage)
        opts[rest_args[0]] = rest_args[1]
        rest_args = rest_args[2:]
    if name in accounts:
        return out("account %s exists" % name)
    a = Account(name, os.path.join(args.dir, "account-" + name), phone, opts["--first"], opts["--last"],
                opts["--password"], opts["--code"])
    accounts[name] = a
    a.start()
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

HELP = {
    "me": ("me", "print your own user (getMe)"),
    "contacts": ("contacts", "list contacts"),
    "contact": ("contact add +PHONE FIRST [LAST] | contact del USER_ID", "add (import) or remove a contact"),
    "chats": ("chats [N]", "list the first N chats of the main list (default 20) with unread counts"),
    "history": ("history CHAT [N]", "print the last N messages of a chat (default 20)"),
    "open": ("open CHAT", "resolve a chat reference and print its chat id"),
    "whois": ("whois QUERY", "search contacts by name"),
    "send": ("send CHAT TEXT", "send a text; waits for the delivery result (`sent: message id N`)"),
    "reply": ("reply CHAT MSGID TEXT", "send a text as a reply"),
    "edit": ("edit CHAT MSGID TEXT", "edit a text message"),
    "delete": ("delete CHAT MSGID [me]", "delete a message for everyone (or only for me)"),
    "forward": ("forward FROM_CHAT TO_CHAT MSGID", "forward one message"),
    "read": ("read CHAT [MSGID]", "mark a message (default: the last 50 incoming) as read"),
    "typing": ("typing CHAT", "send the typing action"),
    "draft": ("draft CHAT [TEXT]", "set the draft of a chat (no text clears it)"),
    "react": ("react CHAT MSGID EMOJI", "add a reaction"),
    "pin": ("pin CHAT MSGID", "pin a message"),
    "unpin": ("unpin CHAT MSGID", "unpin a message"),
    "mute": ("mute CHAT [SECONDS|off]", "mute a chat (default one day) or unmute it"),
    "search": ("search CHAT QUERY", "search messages of one chat"),
    "searchall": ("searchall QUERY", "search messages in all chats"),
    "sendfile": ("sendfile CHAT PATH [CAPTION]", "send a document"),
    "sendphoto": ("sendphoto CHAT PATH [CAPTION]", "send a photo"),
    "sendvoice": ("sendvoice CHAT PATH [SECONDS]", "send a voice note"),
    "download": ("download FILE_ID", "download a file and print its path"),
    "block": ("block USER_ID", "block a user"),
    "unblock": ("unblock USER_ID", "unblock a user"),
    "blocked": ("blocked", "list blocked senders"),
    "group": ("group new TITLE USER_ID... | add CHAT USER | kick CHAT USER | leave CHAT | rename CHAT TITLE",
              "basic groups"),
    "channel": ("channel new TITLE [DESC] | join | joinlink | checklink | username | photo | slow | invite | links | "
                "requests | approve | decline | ban | unban | promote | demote | members | log | info | hidemembers | "
                "find | delete ...", "channels and supergroups; `channel` alone lists the arguments"),
    "supergroup": ("supergroup new TITLE [DESCRIPTION]", "create a supergroup"),
    "album": ("album CHAT PATH PATH...", "send 2 to 10 photos or documents as an album"),
    "poll": ("poll CHAT QUESTION OPTION OPTION... [--public] [--multi]", "send a poll"),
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
    "capture": ("capture NAME [message|chat|user|file]", "keep the most recent id of that kind (default message) "
                "of this account; `COMMAND ... > NAME` keeps the id the command produced"),
    "account": ("account NAME PHONE [--first F] [--last L] [--code C] [--password P]",
                "log in another account in this process (directory DIR/account-NAME)"),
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
    "topchats": cmd_topchats,
    "wait": cmd_wait, "waitfor": cmd_waitfor, "flush": cmd_flush, "expect": cmd_expect, "set": cmd_set,
    "vars": cmd_vars, "capture": cmd_capture, "timeout": cmd_timeout, "nowait": cmd_nowait,
    "updates": cmd_updates, "account": cmd_account, "accounts": cmd_accounts, "help": cmd_help,
}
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
    MAIN.start()
    tl.acct = MAIN
    if not MAIN.auth_ready.wait(60):
        out("login did not finish within 60 s (state: %s)" % MAIN.state["auth"])
        return 1
    MAIN.state["me"] = request({"@type": "getMe"})
    if online_on:
        go_online(True)
    out("logged in as %s (id %s, %s)" % (MAIN.state["me"].get("first_name"), MAIN.state["me"].get("id"),
                                         MAIN.state["me"].get("phone_number")))
    MAIN.publish("user", MAIN.state["me"].get("id"), False)
    interactive = sys.stdin.isatty() and not args.script and not args.replay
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
        if online_on and a.state["me"]:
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
