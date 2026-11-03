#!/usr/bin/env python3
"""tdcli: a command-line client on libtdjson, for testing a Horn dev server. Python standard library only.

  tdcli.py --dir PROFILE_DIR --phone +6511111111 [--first Ada --last Horn] [--code 12345] [--lib PATH]
           [--script FILE] [--record FILE.jsonl] [--raw]

Logs in automatically (code, registration, 2FA password via --password), then runs commands from --script or stdin.
CHAT is a chat id, a +PHONE (imported as a contact first), a user id, or @username. Replies and updates print as
they arrive (incoming messages as `<<`). Any TDLib request works: a line starting with `{` is sent as raw JSON,
or `call TYPE {"field": ...}`.

Info          me | contacts | chats [N] | history CHAT [N] | open CHAT | sessions | blocked | whois QUERY
Messages      send CHAT TEXT | reply CHAT MSGID TEXT | edit CHAT MSGID TEXT | delete CHAT MSGID [me]
              forward FROM_CHAT TO_CHAT MSGID | read CHAT [MSGID] | typing CHAT | draft CHAT [TEXT]
              react CHAT MSGID EMOJI | pin CHAT MSGID | unpin CHAT MSGID | mute CHAT [SECONDS|off]
              search CHAT QUERY | searchall QUERY
Files         sendfile CHAT PATH [CAPTION] | sendphoto CHAT PATH [CAPTION] | sendvoice CHAT PATH [SECONDS]
              download FILE_ID
People        contact add +PHONE FIRST [LAST] | contact del USER_ID | block USER_ID | unblock USER_ID
Groups        group new TITLE USER_ID... | group add CHAT USER_ID | group kick CHAT USER_ID | group leave CHAT
              group rename CHAT TITLE | channel new TITLE [DESCRIPTION]
Account       setname FIRST [LAST] | setbio TEXT | setusername NAME | setphoto PATH
              password set NEW [HINT] | password change OLD NEW | password remove OLD | terminate SESSION_ID | logout
Presence      online on|off   (default on while tdcli is open; TDLib refreshes it at the server-set online_update_period_ms)
Testing       probe [write] | watch on|off | raw on|off | sleep SECONDS | expect TEXT | echo TEXT | quit
              (`expect` checks the last command's output; a failed expect makes the exit status 1)
"""
import argparse
import ctypes
import json
import os
import queue
import shlex
import sys
import threading
import time

DEFAULT_LIB = "/Users/dparhate/horn-work/k8/td/build/libtdjson.dylib"

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True, help="profile directory (TDLib database + files + log)")
ap.add_argument("--lib", default=DEFAULT_LIB)
ap.add_argument("--phone")
ap.add_argument("--code", default="12345")
ap.add_argument("--first", default="Test")
ap.add_argument("--last", default="User")
ap.add_argument("--password", default="")
ap.add_argument("--api-id", type=int, default=900001)
ap.add_argument("--api-hash", default="0123456789abcdef0123456789abcdef")
ap.add_argument("--test-dc", action="store_true")
ap.add_argument("--verbosity", type=int, default=1)
ap.add_argument("--raw", action="store_true", help="print every update as JSON")
ap.add_argument("--offline", action="store_true", help="do not report online status (default: online while open)")
ap.add_argument("--script", help="run commands from this file instead of stdin")
ap.add_argument("--record", help="append every request and reply to this JSONL file")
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

cid = lib.td_create_client_id()
print_lock = threading.Lock()
record_lock = threading.Lock()
record_fh = open(args.record, "a") if args.record else None
raw_mode = args.raw
watch_mode = False
online_on = not args.offline
extra_n = 0
waiters = {}       # @extra -> queue
state = {"auth": None, "me": None, "closed": False, "failed_expects": 0}
names = {}         # user_id -> display name
auth_ready = threading.Event()
captured = []      # output lines of the command being run (for `expect`)

WATCH_TYPES = {"updateMessageContent", "updateDeleteMessages", "updateChatReadInbox", "updateChatReadOutbox",
               "updateUserChatAction", "updateMessageSendSucceeded", "updateMessageSendFailed",
               "updateMessageEdited", "updateMessageInteractionInfo", "updateChatLastMessage",
               "updateUserStatus", "updateChatNotificationSettings", "updateChatDraftMessage"}


def out(*a):
    line = " ".join(str(x) for x in a)
    with print_lock:
        print(line, flush=True)
        captured.append(line)


def record(kind, obj):
    if record_fh:
        with record_lock:
            record_fh.write(json.dumps({"t": round(time.time(), 3), "kind": kind, "obj": obj}) + "\n")
            record_fh.flush()


def send(obj):
    record("request", obj)
    lib.td_send(cid, json.dumps(obj).encode())


def request(obj, timeout=20):
    """Send and wait for the answer; returns the answer object (or an error object)."""
    global extra_n
    extra_n += 1
    key = "r%d" % extra_n
    q = queue.Queue()
    waiters[key] = q
    send(dict(obj, **{"@extra": key}))
    try:
        return q.get(timeout=timeout)
    except queue.Empty:
        return {"@type": "error", "code": -1, "message": "timeout waiting for " + obj.get("@type", "?")}
    finally:
        waiters.pop(key, None)


def is_error(r):
    return r.get("@type") == "error"


def err_text(r):
    return "%s %s" % (r.get("code"), r.get("message"))


def ftext(s):
    return {"@type": "formattedText", "text": s}


def text_of(content):
    t = content.get("@type")
    if t == "messageText":
        return content["text"]["text"]
    if t in ("messageDocument", "messagePhoto", "messageVoiceNote"):
        cap = content.get("caption", {}).get("text", "")
        return "<%s>%s" % (t[7:], (" " + cap) if cap else "")
    return "<%s>" % t


def user_name(uid):
    if uid not in names:
        u = request({"@type": "getUser", "user_id": uid})
        names[uid] = ("%s %s" % (u.get("first_name", ""), u.get("last_name", ""))).strip() or str(uid) \
            if u.get("@type") == "user" else str(uid)
    return names[uid]


def show_message(m, prefix=""):
    sender = m.get("sender_id", {})
    who = user_name(sender["user_id"]) if sender.get("@type") == "messageSenderUser" else "chat"
    stamp = time.strftime("%H:%M:%S", time.localtime(m.get("date", 0)))
    out("%s[%s] chat=%s id=%s %s: %s%s" % (prefix, stamp, m["chat_id"], m["id"], who, text_of(m["content"]),
                                           "  (outgoing)" if m.get("is_outgoing") else ""))


def on_auth(st):
    t = st["@type"]
    state["auth"] = t
    out("auth: " + t)
    if t == "authorizationStateWaitTdlibParameters":
        send({"@type": "setTdlibParameters", "use_test_dc": args.test_dc,
              "database_directory": os.path.join(args.dir, "db"), "files_directory": os.path.join(args.dir, "files"),
              "database_encryption_key": "", "use_file_database": True, "use_chat_info_database": True,
              "use_message_database": True, "use_secret_chats": False, "api_id": args.api_id,
              "api_hash": args.api_hash, "system_language_code": "en", "device_model": "tdcli",
              "system_version": "", "application_version": "0.2"})
    elif t == "authorizationStateWaitPhoneNumber":
        if args.phone:
            send({"@type": "setAuthenticationPhoneNumber", "phone_number": args.phone})
        else:
            out("no --phone given; use: call setAuthenticationPhoneNumber {\"phone_number\": \"+...\"}")
    elif t == "authorizationStateWaitCode":
        send({"@type": "checkAuthenticationCode", "code": args.code})
    elif t == "authorizationStateWaitRegistration":
        send({"@type": "registerUser", "first_name": args.first, "last_name": args.last})
    elif t == "authorizationStateWaitPassword":
        send({"@type": "checkAuthenticationPassword", "password": args.password})
    elif t == "authorizationStateReady":
        auth_ready.set()
    elif t == "authorizationStateClosed":
        state["closed"] = True


def receiver():
    while not state["closed"]:
        raw = lib.td_receive(1.0)
        if not raw:
            continue
        ev = json.loads(raw)
        record("event", ev)
        key = ev.get("@extra")
        if key in waiters:
            waiters[key].put(ev)
            continue
        t = ev.get("@type")
        if t == "updateAuthorizationState":
            on_auth(ev["authorization_state"])
        elif t == "updateNewMessage":
            threading.Thread(target=show_message, args=(ev["message"], "<< "), daemon=True).start()
        elif t == "error":
            out("error %s: %s" % (ev.get("code"), ev.get("message")))
        elif t == "updateConnectionState":
            out("connection: " + ev["state"]["@type"])
        elif raw_mode:
            out("update " + json.dumps(ev))
        elif watch_mode and t in WATCH_TYPES:
            out("watch " + t + " " + json.dumps({k: v for k, v in ev.items() if k != "@type"})[:300])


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


def send_content(chat, content, reply=None, label="sent"):
    req = {"@type": "sendMessage", "chat_id": chat, "input_message_content": content}
    if reply:
        req["reply_to"] = reply_to(reply)
    r = request(req)
    if check(r):
        out("%s: message id %s (pending)" % (label, r["id"]))
    return r


def sender_of(uid):
    return {"@type": "messageSenderUser", "user_id": int(uid)}


# --- commands ---------------------------------------------------------------------------------------------------

def cmd_me(rest):
    pretty(request({"@type": "getMe"}))


def cmd_contacts(rest):
    r = request({"@type": "getContacts"})
    for uid in r.get("user_ids", []):
        out("%s  %s" % (uid, user_name(uid)))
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


def cmd_whois(rest):
    r = request({"@type": "searchContacts", "query": rest, "limit": 10})
    if check(r):
        for uid in r.get("user_ids", []):
            out("%s  %s" % (uid, user_name(uid)))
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
                 "synchronous": True}, timeout=60)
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
    else:
        out("usage: channel new TITLE [DESCRIPTION]")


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


def cmd_expect(rest):
    text = rest.strip()
    body = "\n".join(captured_prev)
    if text in body:
        out("expect ok: " + text)
    else:
        state["failed_expects"] += 1
        out("EXPECT FAILED: %r not in last output" % text)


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
    "probe": cmd_probe,
}
captured_prev = []


def command(line):
    """Run one command line; returns False to stop."""
    global raw_mode, watch_mode, captured_prev, online_on
    line = line.strip()
    if not line or line.startswith("#"):
        return True
    word, _, rest = line.partition(" ")
    rest = rest.strip()
    if word in ("quit", "exit"):
        return False
    if word == "expect":
        cmd_expect(rest)
        return True
    del captured[:]
    try:
        if line.startswith("{"):
            pretty(request(json.loads(line)))
        elif word == "help":
            out(__doc__)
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
            COMMANDS[word](rest)
        else:
            out("unknown command (try: help)")
    except (ValueError, KeyError, IndexError, json.JSONDecodeError) as e:
        out("bad arguments: %s: %s" % (type(e).__name__, e))
    captured_prev = list(captured)
    return True


def main():
    threading.Thread(target=receiver, daemon=True).start()
    send({"@type": "getOption", "name": "version"})
    if not auth_ready.wait(60):
        out("login did not finish within 60 s (state: %s)" % state["auth"])
        return 1
    state["me"] = request({"@type": "getMe"})
    if online_on:
        go_online(True)
    out("logged in as %s (id %s, %s)" % (state["me"].get("first_name"), state["me"].get("id"),
                                         state["me"].get("phone_number")))
    src = open(args.script) if args.script else sys.stdin
    try:
        for line in src:
            if not command(line):
                break
        else:
            time.sleep(2)   # input ended: give pending updates a moment
    except KeyboardInterrupt:
        pass
    if online_on:
        go_online(False)
    send({"@type": "close"})
    for _ in range(50):
        if state["closed"]:
            break
        time.sleep(0.1)
    if state["failed_expects"]:
        out("%d expect(s) failed" % state["failed_expects"])
        return 1
    return 0


sys.exit(main())
