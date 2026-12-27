# tests/verify_app.py, which opens the real app to try a change: can nothing it does reach the game, the real mouse, keyboard and clipboard, the internet or a
# player's settings? And does it say so when a step goes wrong? The last part needs a screen of its own (xvfb-run, or WINDOW_TESTS on Windows).
# Run: python tests/smoke_verify_app.py
import os, shutil, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]
ok = 0


def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1


# ---- the fence, in a Python of its own: it changes sockets and programs for good
FENCE = r'''
import os, socket, subprocess, sys, tempfile, urllib.request, webbrowser
import verify_app as VA
g = VA.Guard(tempfile.mkdtemp()); g.fence()
import pyautogui, pyperclip
from pynput import keyboard
assert not hasattr(pyautogui, "__file__") and not hasattr(pyperclip, "__file__") and not hasattr(keyboard, "__file__"), "a real library"
pyautogui.click(5, 5, button="left"); pyautogui.moveTo(1, 1); pyautogui.hotkey("ctrl", "v"); pyautogui.keyDown("shift"); pyautogui.keyUp("shift"); pyautogui.press("enter")
assert len(g.blocked) == 6, g.blocked
try: pyautogui.write("x"); raise SystemExit("an unknown way to press keys has to fail")
except AttributeError: pass
pyperclip.copy("mine"); assert pyperclip.paste() == "mine" == g.clip
for go in (lambda: urllib.request.urlopen("https://www.pathofexile.com", timeout=3), lambda: urllib.request.urlopen("http://127.0.0.1:9", timeout=3),
           lambda: socket.create_connection(("1.1.1.1", 443), 3), lambda: subprocess.run(["notepad.exe"]), lambda: subprocess.Popen("steam")):
    try: go(); raise SystemExit("it got out")
    except OSError as e: assert "while verifying" in str(e), e
webbrowser.open("https://example.com")
said = " ".join(g.blocked); assert all(x in said for x in ("internet (www.pathofexile.com)", "1.1.1.1", "notepad.exe", "steam", "browser")), said
assert os.path.expanduser("~") == g.folder == os.environ["APPDATA"]
print("closed")
'''
p = subprocess.run([sys.executable, "-c", FENCE], cwd=os.path.join(ROOT, "tests"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60,
                   env={k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")})
check(p.returncode == 0 and b"closed" in p.stdout, p.stdout.decode("utf-8", "replace")[-1500:])

# ---- where the window may open
import verify_app as VA
kept = VA.WIN, VA.second_monitor, os.environ.pop("WINDOW_TESTS", None), os.environ.pop("POE2ROLLER_SHOTS_AT", None)
VA.WIN, VA.second_monitor = True, lambda: (-798, -1410)
check(VA.place([]) == ((-798, -1410), ""), "a PC: on the second monitor")
at, why = VA.place([77]); check(at is None and "is running" in why, "never while the game runs")
os.environ["POE2ROLLER_SHOTS_AT"] = "9,8"; check(VA.place([])[0] == (9, 8) and VA.place([77])[0] is None, "a spot of his own, but not while the game runs"); del os.environ["POE2ROLLER_SHOTS_AT"]
VA.second_monitor = lambda: None; at, why = VA.place([]); check(at is None and "second monitor" in why, "only one monitor: it isn't ours")
os.environ["WINDOW_TESTS"] = "1"; check(VA.place([])[0] == (0, 0), "GitHub's machines"); del os.environ["WINDOW_TESTS"]
VA.WIN, VA.second_monitor = kept[:2]
for k, x in zip(("WINDOW_TESTS", "POE2ROLLER_SHOTS_AT"), kept[2:]):
    if x is not None:
        os.environ[k] = x

# ---- the real window
import own_screen
front = own_screen.before("1300x1000")
try:
    import tkinter
except ImportError:
    front = None
if front is None:
    print(f"{ok} checks passed; the window itself: NOT TESTED HERE, no screen of its own"); sys.exit(0)
D = tempfile.mkdtemp()


def tried(name, steps, edition="full"):
    path = os.path.join(D, name + ".py")
    with open(path, "w", encoding="utf-8") as f:
        f.write("def steps(v):\n" + "".join("    " + x + "\n" for x in steps))
    p = subprocess.run([*front, sys.executable, os.path.join(ROOT, "tests", "verify_app.py"), path, os.path.join(D, name), edition], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, timeout=90)
    return p.returncode, p.stdout.decode("utf-8", "replace"), os.listdir(os.path.join(D, name))


mine = os.path.join(ROOT, "poe2_roller_config.json")
before = os.path.getmtime(mine) if os.path.exists(mine) else None
code, said, files = tried("good", ['v.page("Settings")', 'was = bool(v.app.vars["dry_run"].get())', 'v.click("Dry run (never click)")',
                                   'v.check(bool(v.app.vars["dry_run"].get()) != was, "the box changed")', 'v.click("Save settings")', 'v.shot("Is it? yes")', 'v.not_tested("a real run")'])
check(code == 0 and said.startswith("WORKED") and "a real run" in said and "01_Is_it_yes.png" in files and "report.txt" in files, (code, said, files))
check((os.path.getmtime(mine) if os.path.exists(mine) else None) == before, "the player's settings weren't written")
code, said, files = tried("folders", ['import os', 'home = v.guard.folder', 'v.check(v.app.PROFILE_DIR.startswith(home), "his saved profiles are out of reach")',
                                      'v.check(all(d.startswith(home) for mod in (v.m.DK, v.m.UG) for d in mod.documents()), "and his Documents folder")',
                                      'v.m.DATA_DIR.startswith(home) or v.check(False, "data")', 'v.shot("x")'])
check(code == 0, (code, said))
code, said, files = tried("thread", ['import threading', 'got = []', 'threading.Thread(target=lambda: got.append(v.app.vars["league"].get())).start()',
                                     'v.wait(lambda: got, 5, "a thread of the app gets its answer")', 'v.shot("x")'])
check(code == 0, (code, said))
code, said, files = tried("game", ['v.page("Settings")', 'v.game_open = lambda: [77]', 'v.click("Save settings")'])
check(code == 3 and "NOT TESTED" in said and "Path of Exile 2 was started" in said and not files, ("the game was started meanwhile: the window goes away", code, said, files))
code, said, files = tried("bad", ['v.page("Settings")', 'v.click("No such button")'], "safe")
check(code == 1 and said.startswith("FAILED") and "No such button" in said and any("FAILED" in f for f in files), (code, said, files))
shutil.rmtree(D, ignore_errors=True)
print(f"{ok} checks passed")
