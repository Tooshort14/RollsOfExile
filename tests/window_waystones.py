"""The Waystone roller in the real window: only the ticked orbs get a position, every text fits, also with larger text and in a small window.
Started by smoke_waystones.py. Usage: python tests/window_waystones.py FOLDER"""
import json, os, sys, time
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
a.vars["orb_prices"].set(json.dumps({"orb of alchemy": .001, "exalted orb": .004, "vaal orb": .012})); a.vars["prices_when"].set(str(time.time()))
page = next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Waystone roller")
a.tabs.select(page); a.update()
def shown(w, out=None):
    out = [] if out is None else out
    for c in w.winfo_children():
        if c.winfo_ismapped():
            try: out.append(str(c.cget("text")))
            except m.tk.TclError: pass
            shown(c, out)
    return out
box = a.wr_cost_box.master
where = lambda: " ".join(shown(a.wr_pos_frame))
until(a, lambda: a.wr_cost_box.winfo_ismapped(), 5)
check("Alchemy 1" in where() and "Exalted 1" in where() and "Vaal" not in where() and "Chaos" not in where() + " ".join(shown(box)), where())
check("About 2.2 Exalted" in a.wr_cost_lbl.cget("text") and "every waystone" in a.wr_goal_lbl.cget("text"), (a.wr_cost_lbl.cget("text"), a.wr_goal_lbl.cget("text")))
a.vars["wr_use_vaal"].set(True); a._wr_mode_changed(); until(a, lambda: "Vaal 1" in where(), 5)
check("Vaal 1" in where() and "About 5.2 Exalted" in a.wr_cost_lbl.cget("text") and "3 to 1" in a.wr_cost_lbl.cget("text"), (where(), a.wr_cost_lbl.cget("text")))
shot(a, "waystones"); shot(a, "waystones_orbs", at=box)
for wide in (1300, 1100, 1000):
    size(a, wide, 1000); until(a, lambda: False, 0.5)
    for card in (box, a.wr_goal_lbl.master):
        until(a, lambda: not cut_off(card), 5); check(not cut_off(card), (wide, cut_off(card)))
check(not restless(a, range(1050, 1090, 3), 1000), "the page never comes to rest")
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
