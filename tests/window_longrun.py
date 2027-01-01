"""The lines about a very rare goal on Chaos spam, in the real window: every text fits, also with larger text and in a small window, the limit changes them, and
the other ways work. Started by smoke_longrun.py. Usage: python tests/window_longrun.py FOLDER"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "full")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
from own_screen import larger_text, shot, size, until, restless, cut_off
DIR = sys.argv[1]; m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good: print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
m.AX.fetch_leagues = lambda: []
larger_text(m.tk); a = m.App(); size(a, 1300, 1000); a._save_config = lambda *x, **k: None
a.vars["orb_prices"].set(json.dumps({"greater chaos orb": 0.1, "perfect chaos orb": 0.3})); a.vars["chaos_per_div"].set("18"); a.vars["ex_per_chaos"].set("18")
def cost(mean): return lambda *x, **k: dict(rolls=[int(mean)] * 600, capped=0, cut=[], p_first=None, easy=False, own=False)
class Now:                                       # the work runs at once: another thread can't reach a window that has no mainloop
    def __init__(s, target=None, args=(), daemon=None, **k): s.f, s.a = target, args
    def start(s): s.f(*s.a)
m.threading.Thread = Now
page = next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Chaos spam")
a.tabs.select(page); a.update()
a.vars["est_chaos_tier"].set("Orb"); a.vars["max_chaos"].set(7000)
m.AX.simulate = cost(3590)
fam = a.affixes.family("Two Hand Swords", "Prefix", "LocalPhysicalDamagePercent")
a.set_targets("Two Hand Swords", [m.AX.Target(fam, ("T1",))], "Greatsword")
until(a, lambda: a.rare_box.winfo_ismapped(), 5)
text = lambda: a.rare_lbl.cget("text")
check(a.rare_box.winfo_ismapped() and "7,000 Chaos Orbs" in text() and "about 86 in 100" in text() and "Divine" in text(), text())
check([b.cget("text") for b in a._rare_btns] == ["T1 or T2", "Greater Chaos Orbs", "Perfect Chaos Orbs"], [b.cget("text") for b in a._rare_btns])
shot(a, "longrun")
for wide in (1300, 1100, 1000):
    size(a, wide, 1000); until(a, lambda: False, 0.5); check(not cut_off(a.rare_box), (wide, cut_off(a.rare_box)))
check(not restless(a, range(1050, 1090, 3), 1000), "the page never comes to rest")
size(a, 1300, 1000)
a.vars["max_chaos"].set(100); a.update(); check("limit of 100 Chaos Orbs" in text() and "about 3 in 100" in text(), text())
a._rare_btns[2].invoke(); until(a, lambda: False, 0.5)
check(a.vars["est_chaos_tier"].get() == "Perfect" and "100 Perfect Chaos Orbs" in text() and [b.cget("text") for b in a._rare_btns] == ["T1 or T2"], text())
m.AX.simulate = cost(300)
a._rare_btns[0].invoke(); until(a, lambda: not a.rare_box.winfo_ismapped(), 3)
check(a.targets[0].tiers == ("T1", "T2") and not a.rare_box.winfo_ismapped(), (a.targets[0].tiers, text()))
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
