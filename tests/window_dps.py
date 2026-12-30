"""Appraise with a hard hitting sword in the real window, on a made-up market: every sentence fits, also with larger text and in a small window, and the page comes to rest.
Started by smoke_dps.py. Usage: python tests/window_dps.py FOLDER"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "safe")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
from own_screen import larger_text, shot, size, until, restless
DIR = sys.argv[1]; m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good: print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
TEXTS = ["#% increased Physical Damage", "Adds # to # Physical Damage", "#% increased Attack Speed", "#% increased Critical Hit Chance", "#% to Critical Damage Bonus", "# to Accuracy Rating", "# to Level of all Melee Skills"]
m.TR.load_stats = lambda path, fetch=True: {"entries": [{"id": f"explicit.s{i}", "text": x + ("" if i > 4 else " (Local)" if i in (0, 1, 2, 5) else ""), "type": "explicit"} for i, x in enumerate(TEXTS)]}
m.AX.fetch_leagues = lambda: []
class Market:
    def __init__(s, *x, **k): pass
    def patient(s, **k): return s
    def book(s, n): pass
    def items(s, q, lg, n=20): return 40, [({"amount": 120, "currency": "divine"}, f"i{i}", ["36% increased Critical Hit Chance", "+38% to Critical Damage Bonus", "+4 to Level of all Melee Skills"]) for i in range(20)]
    def listings(s, q, lg, n=20, **_k):
        more = sum(1 for g in q["query"]["stats"] for x in g["filters"] if x["id"].startswith("explicit"))
        return 114, [({"amount": x * (1 + more), "currency": "divine"}, f"s{i}") for i, x in enumerate((35, 40, 45, 45, 50, 60))]
SWORD = """Item Class: Two Hand Swords
Rarity: Rare
Doom Edge
Greatsword
--------
Physical Damage: 416-971 (augmented)
Critical Hit Chance: 7.50%
Attacks per Second: 1.00 (augmented)
--------
Item Level: 82
--------
{ Prefix Modifier "Cruel" (Tier: 3) }
154(135-154)% increased Physical Damage
{ Prefix Modifier "Razor-sharp" (Tier: 3) }
Adds 32(21-32) to 54(36-54) Physical Damage
{ Prefix Modifier "Conqueror's" (Tier: 3) }
64(55-64)% increased Physical Damage
+149(124-149) to Accuracy Rating
{ Suffix Modifier "of Fame" (Tier: 3) }
22(20-22)% increased Attack Speed
"""
larger_text(m.tk); a = m.App(); size(a, 1300, 1000); a._save_config = lambda *x, **k: None
a.vars["orb_prices"].set(json.dumps({"exalted orb": 0.004, "chaos orb": 0.02, "divine orb": 1})); a.vars["chaos_per_div"].set("50"); a.vars["ex_per_chaos"].set("5")
a._ap_craft = lambda job, fin, price, value: fin.update(cost=91.9, bad=223.0, p=1.0)            # the sums take minutes and have tests of their own
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Appraise")); a.update()
class Now:                                       # the work runs at once: another thread can't reach a window that has no mainloop
    def __init__(s, target=None, args=(), daemon=None, **k): s.f, s.a = target, args
    def start(s): s.f(*s.a)
kept, m.threading.Thread, m.low_priority_thread = m.threading.Thread, Now, lambda: None
a._g_trade = Market(); a._ap_start(SWORD); m.threading.Thread = kept; check(until(a, lambda: not a.ap_busy and a.ap_last, 60), a.ap_status.cget("text"))
until(a, lambda: False, 1); out = a.ap_last
check(out["as_is"] and out["as_is"]["low"] == 40 and out["finishes"], (out["error"], out["as_is"]))
check("Hits hard" in a.ap_hint.cget("text") and "room for 2 more" in a.ap_hint.cget("text"), a.ap_hint.cget("text"))
page = a.ap_btn.master.master
def inside():
    """The texts of the page that need more room than they get, or end outside the box they are in."""
    out_ = []
    def look(w):
        for c in w.winfo_children():
            if c.winfo_class() == "Label" and c.winfo_ismapped() and c.cget("text"):
                needs = int(str(c.cget("wraplength")) or 0) if c.cget("width") == 1 else c.winfo_reqwidth()          # width 1: it wraps at the room it gets
                if needs > c.winfo_width() + 1 or c.winfo_x() + c.winfo_width() > w.winfo_width() + 1:
                    out_.append((c.cget("text")[:80], needs, c.winfo_width()))
            look(c)
    look(page); return out_
shot(a, "appraise")
for wide in (1300, 1100, 1000):
    size(a, wide, 1000); until(a, lambda: False, 0.5); check(not inside(), (wide, inside()))
check(not restless(a, range(1050, 1090, 3), 1000), "the page never comes to rest")
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
