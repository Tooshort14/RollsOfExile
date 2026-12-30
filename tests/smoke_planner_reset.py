# Craft planner: "Start over", what it says when "My item" is picked and no item was read (a player got stuck there, 28 Dec 2026), and a search that is still
# running when the plan changes.
import json, os, sys
from types import SimpleNamespace as NS
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import unittest.mock as mock
a = m.App()
V, D, ok = a.vars, m.DEFAULTS, 0
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1


class Lbl:
    def __init__(s): s.text = ""
    def config(s, **k): s.text = k.get("text", s.text)
    configure = config
    def cget(s, k): return s.text if k == "text" else ""


class Row(Lbl):                                                          # the two buttons beside the message: shown or not
    up = False
    def grid(s, *x, **k): s.up = True
    def grid_remove(s, *x): s.up = False


a.g_status, a.g_start_lbl, a.g_need = Lbl(), Lbl(), Row()
F = lambda cls, side, fam: a.affixes.family(cls, side, fam)
def plan():
    a.guide_set("Bows", [(F("Bows", "Suffix", "LocalIncreasedAttackSpeed"), 1, "Must have")], "Fanatic Bow", "", 1)
BOW = "Item Class: Bows\nRarity: Rare\nMade Up\nFanatic Bow\n--------\nItem Level: 82\n--------\n"
BOOTS = "Item Class: Boots\nRarity: Rare\nMade Up\nTasalian Greaves\n--------\nItem Level: 82\n--------\n+38% to Fire Resistance\n"
V["orb_prices"].set(json.dumps({"chaos orb": 0.04, "sovereign iron": 0.1})); V["chaos_per_div"].set("25"); V["ex_per_chaos"].set("10")

# ---- "My item" without an item: what is wrong, and a button for each way out
clip = {"t": ""}
a._clip_get = lambda: clip["t"]
plan(); V["g_start"].set("item"); V["g_item_text"].set("")
a._g_find()
said = a.g_status.text
check('"My item"' in said and "no item has been read" in said and "Read it from the clipboard" in said and "White bases I buy" in said and m.copy_name() in said, said)
check(a.g_need.up, "both buttons are there")
V["orb_prices"].set("{}"); loads = []; real_load = a._g_load_prices; a._g_load_prices = lambda *x, **k: loads.append(1)
a._g_find(); check(not loads and "no item has been read" in a.g_status.text, "said at once, not after loading prices"); a._g_load_prices = real_load
V["orb_prices"].set(json.dumps({"chaos orb": 0.04, "sovereign iron": 0.1}))
V["g_item_text"].set(BOOTS); a._g_find()
check("Boots" in a.g_status.text and "Bows" in a.g_status.text and "no item has been read" not in a.g_status.text and a.g_need.up, ("another item type", a.g_status.text))
a._g_changed(); check(not a.g_need.up and a.g_status.text == "", ("choosing something else takes the message away", a.g_status.text))
a.g_status.config(text="Loaded from Upgrades"); a._g_changed(); check(a.g_status.text == "Loaded from Upgrades", "any other message stays")

# ---- the buttons: they do it and go on with Find routes
found, find = [], a._g_find
V["g_item_text"].set(""); a._g_find(); a._g_find = lambda: found.append(V["g_start"].get())
a._g_need_white(); check(found == ["white"] and not a.g_need.up, ("white bases", found))
V["g_start"].set("item"); a._g_find = find; a._g_find(); a._g_find = lambda: found.append(V["g_start"].get()); del found[:]
a._g_need_read(); check(not found and a.g_need.up and "No item on the clipboard" in a.g_status.text and m.copy_name() in a.g_status.text, ("nothing copied: it says so and the buttons stay", a.g_status.text))
clip["t"] = BOOTS; a._g_need_read(); check(not found and a.g_need.up and "Boots" in a.g_status.text, ("the wrong item type", a.g_status.text))
clip["t"] = BOW; a._g_need_read(); check(found == ["item"] and V["g_item_text"].get() == BOW and not a.g_need.up, ("read, then the search", found, a.g_status.text))
a._g_find = find

# ---- Start over
asked = []
sys.modules["tkinter"].messagebox = NS(askyesno=lambda *x, **k: (asked.append(x[1]), say["yes"])[1])
say = {"yes": False}
def fill():
    plan(); V["g_start"].set("item"); V["g_item_text"].set(BOW); V["g_ilvl"].set(75); V["g_any_need"].set(3); V["g_base_price"].set("12"); V["g_base_auto"].set("12"); V["g_part"].set(True)
    V["g_part_price"].set("40"); V["g_all_omens"].set(True); V["g_rune"].set("x"); a.g_routes = None; a.g_start_lbl.config(text="Made Up: Rare"); a.g_status.config(text="Done. Pick a route")
KEYS = ("g_class", "g_base", "g_rune", "g_ilvl", "g_targets", "g_any_need", "g_start", "g_item_text", "g_part", "g_part_price", "g_base_price", "g_base_auto")
fill(); before = {k: V[k].get() for k in V}
a._g_reset(); check(len(asked) == 1 and {k: V[k].get() for k in V} == before, "it asks, and No changes nothing")
check("stats" in asked[0] and "build" in asked[0], asked[0])
saves = []; save = a._save_config; a._save_config = lambda **k: saves.append(1)
say["yes"] = True; prices = V["orb_prices"].get(); a.pb_sel = 2; a._g_reset()
check(all(V[k].get() == D[k] for k in KEYS), [(k, V[k].get()) for k in KEYS if V[k].get() != D[k]])
changed = {k for k in before if V[k].get() != before[k]}
check(changed <= set(KEYS), ("nothing else is touched", changed - set(KEYS)))
check(V["g_all_omens"].get() is True and V["orb_prices"].get() == prices and saves, "his own choices and the prices stay, and it is saved")
check(a.g_routes is None and a.pb_sel is None and a.g_start_lbl.text == "" and not a.guide_chosen(), "no routes, no build item, no old note")
check("Choose stats" in a.g_status.text and "Done" not in a.g_status.text and not a.g_need.up, a.g_status.text)
a._save_config = save; n = len(asked); a._g_reset(); check(len(asked) == n, "nothing to lose: it doesn't ask")

# ---- a search that is still running
GD, held = m.GD, []
class Later:
    def __init__(s, target=None, args=(), daemon=None): s.t = target
    def start(s): held.append(s.t)
def route(cost):
    r = m.GD.Result(None); r.costs, r.based, r.done, r.runs, r.spent, r.uses = [cost] * 5, [1] * 5, 5, 5, 5 * cost, {m.GD.BASE: 5}
    return r
steps = []
def best(*x, progress=None, **k):
    for i in range(3): steps.append(i); progress(i, 3)
    return {"cheapest": route(5), "part": None, "essence": []}
GD.best_routes, GD.essence_routes, GD.loosen_tip = best, lambda *x, **k: [], lambda *x, **k: ""
a._g_trade_bases = lambda *x, **k: (5.0, None, ""); a._g_base_few = 0; a._g_alt_base = None; a._g_show_routes = lambda: None
a.after = lambda ms, fn=None, *x: fn() if fn and ms == 0 else None
m.threading.Thread, m.low_priority_thread = Later, lambda: None
plan(); V["g_start"].set("white"); a._g_find(); held.pop()(); check(a.g_routes and a.g_status.text.startswith("Done."), ("a normal search", a.g_status.text))
plan(); a._g_find(); a._g_reset(); check("Choose stats" in a.g_status.text, a.g_status.text); del steps[:]; held.pop()()
check(a.g_routes is None and "Choose stats" in a.g_status.text and len(steps) <= 1, ("Start over during a search: its routes never show, and it stops working", steps, a.g_status.text))
check(V["g_base_price"].get() == "", "nor the base price it looked up")
plan(); a._g_find(); a.guide_set("Boots", [(F("Boots", "Suffix", "FireResistance"), 2, "Must have")], "Tasalian Greaves", "", 1); held.pop()()
check(a.g_routes is None and "Find routes" in a.g_status.text and not a.g_status.text.startswith("Done"), ("other stats during the search: not the old routes under them", a.g_status.text))

# ---- after a search something else is chosen: the old "Done" goes, and the line under "My item" says whose item it is (seen in the game, 30 Dec 2026)
plan(); a._g_find(); held.pop()(); check(a.g_status.text.startswith("Done."), a.g_status.text)
clip["t"] = BOW; a._g_read_item(); check("Made Up" in a.g_start_lbl.text and a.g_status.text == "Now click Find routes.", ("another item read", a.g_start_lbl.text, a.g_status.text))
a.guide_set("Boots", [(F("Boots", "Suffix", "FireResistance"), 2, "Must have")], "Tasalian Greaves", "", 1); a._g_changed()
check("Bows" in a.g_start_lbl.text and "Boots" in a.g_start_lbl.text and "Made Up" not in a.g_start_lbl.text, ("a plan for another item type", a.g_start_lbl.text))
plan(); a._g_changed(); check("Made Up" in a.g_start_lbl.text, ("back to the first one", a.g_start_lbl.text))

# ---- the clipboard is busy for a moment (another program reads it, too): it tries again
del a._clip_get
tries = []
def busy():
    tries.append(1)
    if len(tries) < 3: raise RuntimeError("busy")
    return BOW
a.clipboard_get = busy
check(a._clip_get() == BOW and len(tries) == 3, ("a busy clipboard", tries))
def never(): tries.append(1); raise RuntimeError("no text there")
del tries[:]; a.clipboard_get = never; t0 = m.time.time()
check(a._clip_get() == "" and len(tries) <= 6 and m.time.time() - t0 < 0.5, ("no text on it: it says so soon", tries))
print("OK smoke_planner_reset:", ok, "checks passed")
