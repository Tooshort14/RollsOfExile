"""The box "Start from a better item" on the Craft planner in the real window (window_start_page.py), in both editions, one of them with larger text. What it does without a window is in
smoke_planner_reset.py, the sums are in smoke_choice.py. Usage: python tests/smoke_start_page.py"""
import importlib.machinery, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import own_screen
if not all(importlib.machinery.PathFinder.find_spec(n) for n in ("tkinter", "_tkinter")):
    print("WINDOWS NOT TESTED HERE: this computer has no tkinter"); sys.exit(0)             # the same words as NO_WINDOWS in run_all.py, which lists it
screen = own_screen.before("1650x1400")
if screen is None:
    print("smoke_start_page: no screen for it, nothing checked"); sys.exit(0)
for edition, text in (("safe", "1"), ("full", "1.25")):
    r = subprocess.run(screen + [sys.executable, os.path.join(ROOT, "tests", "window_start_page.py"), tempfile.mkdtemp()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=500,
                       env=dict(os.environ, POE2ROLLER_EDITION=edition, TEXT_SIZE=text))
    if r.returncode or "checks passed" not in r.stdout:
        print("FAILED:", edition, text, (r.stdout + r.stderr)[-1800:]); sys.exit(1)
    print(edition, text, r.stdout.strip().splitlines()[-1])
print("OK smoke_start_page")
