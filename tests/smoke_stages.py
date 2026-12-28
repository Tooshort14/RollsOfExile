"""A guide with several stages on the Upgrades page: add one, load a build file, pick one, and a wrong paste loses nothing. The page itself is in window_stages.py, in
both editions, the second time with what the first one saved. Usage: python tests/smoke_stages.py"""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import own_screen
screen = own_screen.before("1300x1000")
if screen is None:
    print("smoke_stages: no screen for it, nothing checked"); sys.exit(0)
folder = tempfile.mkdtemp()
for edition, more in (("safe", []), ("full", ["again"])):
    r = subprocess.run(screen + [sys.executable, os.path.join(ROOT, "tests", "window_stages.py"), folder] + more, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                       env=dict(os.environ, POE2ROLLER_EDITION=edition))
    if r.returncode or "checks passed" not in r.stdout:
        print("FAILED:", edition, (r.stdout + r.stderr)[-1800:]); sys.exit(1)
    print(edition, r.stdout.strip().splitlines()[-1])
print("OK smoke_stages")
