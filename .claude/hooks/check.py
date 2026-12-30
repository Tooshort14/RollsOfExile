"""Claude Code runs this by itself (see .claude/settings.json). It never changes the app.

After an edit:         a Python file must still parse and a JSON file must still load.
When Claude finishes:  if the app, tests or data changed in this session (or since a failed run), run the quick tests. A failure goes
                       back to Claude to be fixed. After the third failed try he has to stop and tell the owner what is
                       wrong. Tests that take too long count as failed.
Exit code 2 = show the message to Claude; 0 = fine.
"""
import ast
import glob
import hashlib
import json
import os
import signal
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEEN = os.path.join(ROOT, ".claude", ".last_check")       # fingerprint of the code that last passed (not in git)
COUNT = os.path.join(ROOT, ".claude", ".check_tries")     # how often it failed in this turn (not in git)
TRIES = 3
LIMIT = int(os.environ.get("CHECK_LIMIT") or 540)        # seconds; less than the hook's own timeout in settings.json, which ends it silently


def fingerprint():
    h = hashlib.sha256()
    for pattern in ("*.py", "tests/*.py", "data/*"):
        for path in sorted(glob.glob(os.path.join(ROOT, pattern))):
            if os.path.isfile(path):
                h.update(os.path.basename(path).encode())
                with open(path, "rb") as f:
                    h.update(f.read())
    return h.hexdigest()


def remember(value):
    with open(SEEN, "w", encoding="ascii") as f:
        f.write(value)


def complain(text):
    sys.stderr.buffer.write((text + "\n").encode("utf-8"))
    sys.exit(2)


def after_edit(path):
    if not path or not os.path.isfile(path):
        return
    try:
        if path.endswith(".py"):
            with open(path, "rb") as f:
                ast.parse(f.read(), path)
        elif path.endswith(".json"):
            with open(path, encoding="utf-8") as f:
                json.load(f)
    except (SyntaxError, ValueError) as e:
        complain(f"{os.path.basename(path)} is broken after this edit: {e}")


def tries(session):
    try:
        with open(COUNT, encoding="utf-8") as f:
            kept = json.load(f)
        return kept["n"] if kept["session"] == session else 0
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def set_tries(session, n):
    with open(COUNT, "w", encoding="utf-8") as f:
        json.dump({"session": session, "n": n}, f)


def quick_tests():
    """(passed, what they said). With everything they started ended when it takes too long."""
    own = {} if os.name == "nt" else {"start_new_session": True}
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, "tests", "run_all.py"), "--quick"], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **own)
    try:
        out = p.communicate(timeout=LIMIT)[0]
        return p.returncode == 0, out.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        return False, f"They took longer than {LIMIT} seconds and were stopped, so nothing is known."


def when_finished(session, again):
    """again: Claude is only still at work because this check sent him back."""
    n = tries(session) if again else 0
    if n >= TRIES:                                        # he was told to stop, and has said what is wrong
        print(json.dumps({"systemMessage": f"The quick tests still fail after {TRIES} tries. The app isn't fine right now."}))
        return
    now = fingerprint()
    last = open(SEEN, encoding="ascii").read() if os.path.exists(SEEN) else ""
    if now == last:
        return set_tries(session, 0)
    passed, said = quick_tests()
    if passed:
        remember(now)
        return set_tries(session, 0)
    set_tries(session, n + 1)
    todo = ("Fix the cause, never the test to get it green. If a red test is expected right now (test written first), tell the owner so."
            if n + 1 < TRIES else
            "Stop fixing now. Tell the owner in plain words what fails, what you tried, what you think the cause is, and ask how to go on. "
            "Don't call the work done.")
    complain(f"The quick tests fail (try {n + 1} of {TRIES}):\n{said[-3000:]}\n{todo}")


def main():
    event = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    name = event.get("hook_event_name")
    if name == "SessionStart":                            # only this session's edits count: code fetched since was tested where it was made
        remember(fingerprint())
    elif name == "PostToolUse":
        after_edit((event.get("tool_input") or {}).get("file_path"))
    elif name == "Stop":
        when_finished(event.get("session_id"), event.get("stop_hook_active"))


if __name__ == "__main__":
    main()
