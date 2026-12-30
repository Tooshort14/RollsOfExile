"""Runs the tests side by side, on Windows, Mac or Linux. Nothing is clicked: the game and the window are stubbed.

    python tests/run_all.py            every test
    python tests/run_all.py --quick    leaves out the slow ones (SLOW)
"""
import glob
import importlib.util
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SLOW = ("smoke_guide.py", "smoke_transaug.py", "smoke_chaos.py", "smoke_lang.py", "smoke_search.py")      # 80% of the total time
LONG = ("smoke_upgrades.py", "smoke_myregex.py", "smoke_engine.py", "smoke_fast.py", "smoke_tools.py")      # in the quick run, too: started first, so none is left over at the end


def run(path):
    start = time.time()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    try:
        p = subprocess.run([sys.executable, path], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
        ok, out = p.returncode == 0, p.stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        ok, out = False, "took longer than 10 minutes"
    return os.path.basename(path), ok, time.time() - start, out


def not_here(out, has_tk=importlib.util.find_spec("tkinter") is not None):
    """The test needs a window and this computer has no tkinter (a Mac or a cloud machine; on Windows Python brings it). Everything else that goes wrong is a
    failure."""
    return not has_tk and "ModuleNotFoundError: No module named 'tkinter'" in out


NO_WINDOWS = "WINDOWS NOT TESTED HERE: this computer has no tkinter"     # printed by a test that checked everything else


def windows_left_out(out):
    """The test passed, but without the part that opens real windows."""
    return NO_WINDOWS in out


def main():
    quick = "--quick" in sys.argv[1:]
    tests = sorted(glob.glob(os.path.join(HERE, "smoke_*.py")) + glob.glob(os.path.join(HERE, "test_*.py")))
    slow = [t for t in tests if os.path.basename(t) in SLOW]
    tests = ([] if quick else slow) + sorted((t for t in tests if t not in slow), key=lambda t: os.path.basename(t) not in LONG)       # slow ones start first
    if not tests:
        sys.exit("No tests found")
    start = time.time()
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 2)) as pool:
        results = list(pool.map(run, tests))
    missed = [r[0] for r in results if not r[1] and not_here(r[3])]
    failed = [r for r in results if not r[1] and r[0] not in missed]
    if missed:
        print("NOT TESTED HERE, this computer has no tkinter:", ", ".join(missed))
    part = [r[0] for r in results if r[1] and windows_left_out(r[3])]
    if part:
        print("WINDOWS NOT TESTED HERE (the rest passed), this computer has no tkinter:", ", ".join(part))
    for name, _ok, secs, out in failed:
        print(f"FAIL {name} ({secs:.1f}s)")
        print("   " + "\n   ".join(out.strip().splitlines()[-8:]))
    left_out = f", {len(slow)} slow ones not run" if quick and slow else ""
    print(f"{len(results) - len(failed) - len(missed)} of {len(results)} tests passed in {time.time() - start:.0f}s{left_out}{f', {len(missed)} not tested here' if missed else ''}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
