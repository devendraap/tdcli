#!/usr/bin/env python3
"""Item 5: interactive mode on a pseudo terminal: prompt, line editing result, tab completion, history file.
usage: pty_test.py DIR   (run by run.sh while the node is up; PHONE below must be a registerable number)"""
import os, pty, select, shutil, sys, time

here = os.path.dirname(os.path.abspath(__file__))
d = sys.argv[1]
for x in (d, d + "-2"):      # a fresh profile: a kept session would not ask for the code
    shutil.rmtree(x, ignore_errors=True)


def spawn(directory):
    pid, fd = pty.fork()    # no --code and no --password: the login asks for them at the terminal
    if pid == 0:
        os.execv(sys.executable, [sys.executable, "-I", os.path.join(here, "..", "tdcli.py"), "--dir", directory,
                                  "--phone", "+6570000151", "--prompt", "T> "])
    return pid, fd


pid, fd = spawn(d)
buf = b""


def read_until(text, secs=40):
    global buf
    end = time.time() + secs
    while text.encode() not in buf and time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.5)
        if r:
            try:
                buf += os.read(fd, 4096)
            except OSError:
                break
    ok = text.encode() in buf
    if ok:      # drop the output up to the match only: a later prompt may already be in the buffer
        buf = buf[buf.index(text.encode()) + len(text):]
    return ok


fails = 0


def check(name, ok):
    global fails
    print("%s: %s" % ("ok" if ok else "FAILED", name))
    fails += 0 if ok else 1


check("login asks for the code", read_until("Login code", 60))
os.write(fd, b"00000\n")
check("a wrong code is an error and asked again", read_until("PHONE_CODE_INVALID") and read_until("Login code"))
os.write(fd, b"12345\n")
check("login finishes", read_until("logged in as", 60))
check("custom prompt", read_until("T> "))
os.write(fd, b"echo hello pty\n")
check("command runs", read_until("hello pty"))
read_until("T> ")
os.write(fd, b"hel\t")          # tab completes the command name: help
time.sleep(1)
os.write(fd, b"\n")
check("tab completion of command names (help lists commands)", read_until("commands:"))
read_until("T> ")
os.write(fd, b"as \t\t")        # completes account names
time.sleep(1)
os.write(fd, b"\x15")           # ctrl-U clears the line
read_until("T> ")
os.write(fd, b"password set pw1 hint\n")
check("password set", read_until("has_password=True"))
read_until("T> ")
os.write(fd, b"quit\n")
exited = False
for _ in range(30):
    try:
        if os.waitpid(pid, os.WNOHANG)[0]:
            exited = True
            break
    except ChildProcessError:
        exited = True
        break
    read_until("\0", 0.5)       # keep draining the pty: the child cannot exit while its output is unread
if not exited:
    import signal
    os.kill(pid, signal.SIGKILL)
    os.waitpid(pid, 0)
check("quit ends the program", exited)
check("history file written", os.path.exists(os.path.join(d, ".tdcli_history")))
# a second login of the same number: the code, then the two-step password (asked without echo; !recover is e-mail recovery)
pid, fd = spawn(d + "-2")
buf = b""
check("second login asks for the code", read_until("Login code", 60))
os.write(fd, b"12345\n")
check("then asks for the password with its hint", read_until("Password (hint: hint)", 30))
os.write(fd, b"wrong\n")
check("a wrong password is an error and asked again", read_until("PASSWORD_HASH_INVALID") and read_until("Password"))
os.write(fd, b"pw1\n")
check("login finishes with the password", read_until("logged in as", 60))
read_until("T> ")
os.write(fd, b"quit\n")
for _ in range(30):
    try:
        if os.waitpid(pid, os.WNOHANG)[0]:
            break
    except ChildProcessError:
        break
    read_until("\0", 0.5)
sys.exit(1 if fails else 0)
