#!/usr/bin/env python3
"""Item 5: interactive mode on a pseudo terminal: prompt, line editing result, tab completion, history file.
usage: pty_test.py DIR   (run by run.sh while the node is up; PHONE below must be a registerable number)"""
import os, pty, select, sys, time

here = os.path.dirname(os.path.abspath(__file__))
d = sys.argv[1]
pid, fd = pty.fork()
if pid == 0:
    os.execv(sys.executable, [sys.executable, "-I", os.path.join(here, "..", "tdcli.py"), "--dir", d, "--phone",
                              "+6570000151", "--prompt", "T> "])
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
    buf = b"" if ok else buf
    return ok


fails = 0


def check(name, ok):
    global fails
    print("%s: %s" % ("ok" if ok else "FAILED", name))
    fails += 0 if ok else 1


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
sys.exit(1 if fails else 0)
