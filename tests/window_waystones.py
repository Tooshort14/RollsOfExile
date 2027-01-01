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
worth = a.wr_worth_lbl.master
check("Price them" in shown(worth) and "About" not in " ".join(shown(worth)) and "10 questions" in a.wr_worth_lbl.cget("text") and not a.wr_worth_box.winfo_ismapped(), shown(worth))
W = m.WP; rows = [W.Way((i // 12, i % 12), 15 + (i % 9 == 0), {**{k: 0 for k in W.NAME}, "effectiveness": 66 - 2 * i, "waystones": 90 + i}, True, "") for i in range(40)]
ask = lambda need: {"price": {60: 40.0, 50: 15.0, 40: 2.0}.get(need.get("effectiveness", 0) // 10 * 10, 3.0 if need["tier"] == 16 else 1.0), "n": 10, "total": 900}
a._wr_priced(dict(W.work(rows, ask), league="Test", other="", when="13:52"), "")
until(a, lambda: a.wr_worth_box.winfo_ismapped(), 5); tv = a.wr_worth_tree; kids = tv.get_children()
check(a.wr_worth_box.winfo_ismapped() and tv.item(kids[0], "values")[0] == "row 1, column 1" and "of 40 are worth selling" in a.wr_worth_lbl.cget("text") and "Ones like it" in shown(worth), (a.wr_worth_lbl.cget("text"), shown(worth)))
tv.selection_set(kids[0]); until(a, lambda: a.wr_grid.state.get((0, 0)) == "work", 3); check(a.wr_grid.state[(0, 0)] == "work", "the chosen one lights up on the grid")
tv.selection_set(kids[1]); until(a, lambda: a.wr_grid.state.get((0, 0)) == "sell", 3); check(a.wr_grid.state[(0, 0)] == "sell", "and goes back")
a._wr_worth_copy(); check(a.clipboard_get().startswith("Cell\tThey ask\tSellers") and len(a.clipboard_get().split("\n")) == len(kids) + 1, a.clipboard_get()[:200])
shot(a, "waystones_worth")
for wide in (1300, 1100, 1000):
    size(a, wide, 1000); until(a, lambda: False, 0.5)
    for card in (box, a.wr_goal_lbl.master, worth):
        until(a, lambda: not cut_off(card), 5); check(not cut_off(card), (wide, cut_off(card)))
check(not restless(a, range(1050, 1090, 3), 1000), "the page never comes to rest")
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
