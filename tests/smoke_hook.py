# The check that runs when Claude finishes (.claude/hooks/check.py), in a made-up project whose "quick tests" pass, fail or hang on command: a failure goes back
# at most three times, then Claude has to stop and say what is wrong. And run_all.py: a machine without tkinter says "not tested here", never "passed".
# Run: python tests/smoke_hook.py
import importlib.util, json, os, shutil, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ok = 0


def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1


if not os.path.exists(os.path.join(ROOT, ".claude", "hooks", "check.py")):
    print("skipped: this copy of the app has no .claude folder"); sys.exit(0)
P = tempfile.mkdtemp()
os.makedirs(os.path.join(P, ".claude", "hooks")); os.makedirs(os.path.join(P, "tests"))
HOOK = shutil.copy(os.path.join(ROOT, ".claude", "hooks", "check.py"), os.path.join(P, ".claude", "hooks"))
put = lambda name, text: open(os.path.join(P, name), "w", encoding="utf-8").write(text)
put("tests/run_all.py", "import os, sys, time\nhow = open('how').read()\nopen('runs', 'a').write('x')\ntime.sleep(30 if how == 'hang' else 0)\n"
                        "print('FAIL smoke_x.py: 1 is not 2' if how == 'bad' else 'fine')\nsys.exit(how == 'bad')\n")
runs = lambda: len(open(os.path.join(P, "runs")).read()) if os.path.exists(os.path.join(P, "runs")) else 0


def stop(again, session="s1", **env):
    p = subprocess.run([sys.executable, HOOK], input=json.dumps({"hook_event_name": "Stop", "stop_hook_active": again, "session_id": session}).encode(), cwd=P,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=dict(os.environ, **env))
    return p.returncode, p.stderr.decode("utf-8", "replace"), p.stdout.decode("utf-8", "replace")


put("app.py", "a = 1\n"); put("how", "good")
check(stop(False)[0] == 0 and runs() == 1, "green: Claude may finish")
check(stop(False)[0] == 0 and runs() == 1, "nothing changed since: not run again")

put("app.py", "a = 2\n"); put("how", "bad")
code, said, _ = stop(False)
check(code == 2 and "1 is not 2" in said and "1 of 3" in said, ("first failure goes back", said))
code, said, _ = stop(True)
check(code == 2 and "2 of 3" in said, ("second failure goes back too", said))
code, said, _ = stop(True)
check(code == 2 and "3 of 3" in said and "Stop fixing" in said and "1 is not 2" in said, ("third: stop and tell the owner", said))
n = runs()
code, said, out = stop(True)
check(code == 0 and runs() == n and "still fail" in json.loads(out)["systemMessage"], ("then he may finish, and the owner sees it", out))
check(stop(False)[0] == 2 and "1 of 3" in stop(False)[1], "the next turn starts at one, and red code isn't forgotten")

put("how", "good")
check(stop(True)[0] == 0 and stop(False)[0] == 0, "repaired")
put("app.py", "a = 3\n"); put("how", "bad")
check("1 of 3" in stop(True, "s2")[1], "the tries of another session or an earlier failure don't count")

# a new session counts only its own edits: code fetched from GitHub since the last green run was tested there (owner, 30 Dec 2026)
put("app.py", "a = 5\n"); put("how", "bad"); n = runs()
subprocess.run([sys.executable, HOOK], input=json.dumps({"hook_event_name": "SessionStart"}).encode(), cwd=P, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
check(stop(False, "s3")[0] == 0 and runs() == n, "a session that changed nothing doesn't run the tests")
put("app.py", "a = 6\n")
check(stop(False, "s3")[0] == 2 and runs() == n + 1, "its own edit does")

put("app.py", "a = 4\n"); put("how", "hang"); t = time.time()
code, said, _ = stop(False, CHECK_LIMIT="1")
check(code == 2 and "took longer" in said and time.time() - t < 15, ("cut off counts as a failure, not as passed", code, said))

# the settings give the check more time than it takes for itself
with open(os.path.join(ROOT, ".claude", "settings.json"), encoding="utf-8") as f:
    given = json.load(f)["hooks"]["Stop"][0]["hooks"][0]["timeout"]
spec = importlib.util.spec_from_file_location("check_hook", HOOK); hook = importlib.util.module_from_spec(spec); spec.loader.exec_module(hook)
check(hook.LIMIT + 30 <= given, (hook.LIMIT, given))

# a machine without tkinter
spec = importlib.util.spec_from_file_location("run_all", os.path.join(ROOT, "tests", "run_all.py")); ra = importlib.util.module_from_spec(spec); spec.loader.exec_module(ra)
gone, other = "Traceback\nModuleNotFoundError: No module named 'tkinter'", "FAIL 1 is not 2"
check(ra.not_here(gone, has_tk=False) and not ra.not_here(gone, has_tk=True) and not ra.not_here(other, has_tk=False), "only a missing tkinter is excused, and only where it is missing")
# a test that checked its numbers but had to leave its windows out passes, and the runner names it
check(ra.windows_left_out("OK smoke_dps 40\n" + ra.NO_WINDOWS) and not ra.windows_left_out("OK smoke_dps 40"), "windows left out are named")
check(ra.NO_WINDOWS in open(os.path.join(ROOT, "tests", "smoke_dps.py"), encoding="utf-8").read(), "smoke_dps says it in the same words")
shutil.rmtree(P, ignore_errors=True)
print(f"{ok} checks passed")
