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
    def __init__(s, target=None, args=(), daemon=None): s.t, s.a = target, args
    def start(s, *x): held.append(lambda: s.t(*s.a))
    def join(s): held.pop()()
def route(cost):
    r = m.GD.Result(None); r.costs, r.based, r.done, r.runs, r.spent, r.uses = [cost] * 5, [1] * 5, 5, 5, 5 * cost, {m.GD.BASE: 5}
    return r
steps = []
def best(*x, progress=None, **k):
    for i in range(3): steps.append(i); progress(i, 3)
    return {"cheapest": route(5), "part": None, "essence": []}
GD.best_routes, GD.essence_routes, GD.loosen_tip = best, lambda *x, **k: [], lambda *x, **k: ""
a._g_trade_bases = lambda *x, **k: (5.0, ""); a._g_base_few = 0; a._g_alt_base = None; a._g_show_routes = lambda: None
a.after = lambda ms, fn=None, *x: fn() if fn and ms == 0 else None
m.threading.Thread, m.low_priority_thread = Later, lambda: None
plan(); V["g_start"].set("white"); a._g_find(); held.pop()(); check(a.g_routes and a.g_status.text.startswith("Done."), ("a normal search", a.g_status.text))
plan(); a._g_find(); a._g_reset(); check("Choose stats" in a.g_status.text, a.g_status.text); del steps[:]; held.pop()()
check(a.g_routes is None and "Choose stats" in a.g_status.text and len(steps) <= 1, ("Start over during a search: its routes never show, and it stops working", steps, a.g_status.text))
check(V["g_base_price"].get() == "", "nor the base price it looked up")
plan(); a._g_find(); a.guide_set("Boots", [(F("Boots", "Suffix", "FireResistance"), 2, "Must have")], "Tasalian Greaves", "", 1); held.pop()()
check(a.g_routes is None and "Find routes" in a.g_status.text and not a.g_status.text.startswith("Done"), ("other stats during the search: not the old routes under them", a.g_status.text))

# ---- "Start from a better item": what is for sale and already has some of the stats (poe2_starts, a stand-in here). The routes never wait for it, and what it finds stays with its own plan
ST, TR, SV = m.ST, m.TR, m.SV
def solved(cost):
    r = route(cost); r.policy, r.easier = object.__new__(SV.Best), None; r.policy.next_action = lambda item: ("ex", None, ""); return r
calc = solved(5)
class Site:                                                                # the trade site as the page sees it: how many questions it still takes
    left = 26
    def __init__(s): s.brake, s.booked = NS(free=lambda now: s.left), []
    def clock(s): return 0
    def book(s, n): s.booked.append(n)
QUERY = {"query": {"type": "Fanatic Bow"}}
GHOUL = {"name": "Ghoul Song", "base": "Fanatic Bow", "rarity": "rare", "asks": "4 chaos", "price": .16, "mods": [("18% increased Attack Speed", "want"), ("+12 to Strength", "other")], "have": 1, "of": 2,
         "mean": .8, "lo": .4, "hi": 2.4, "text": BOW, "query": QUERY}
def kind(cost, label): return {"rarity": "magic", "label": label, "each": .02, "listed": 288, "few": 0, "query": dict(QUERY, label=label), "res": solved(cost), "mean": cost, "lo": cost / 2, "hi": cost * 2}
def sale(**k): return dict({"kinds": [], "starts": [GHOUL], "white": 5.0, "looked": 31, "note": ""}, **k)
asks, answer = [], [sale()]
def look(client, league, calc, goal, pool, cls, base, ilvl, index, names, to_price, price, essences=None, allowed=None, local=False, one=None, des=None, white=None, told=None, stop=None):
    if stop(): return None
    asks.append(NS(**locals())); told("Looking for a better start: 1 of 3 searches...")
    if isinstance(answer[0], Exception): raise answer[0]
    return None if stop() else answer[0]
kept = SV.route, ST.find, a._g_find
SV.route, ST.find = lambda *x, **k: calc, look
a._trade_index, a._g_trade = "the stat list", Site()
V["league"].set("Test"); V["ex_per_chaos"].set("10"); V["chaos_per_div"].set("25"); V["g_start"].set("white"); V["g_item_text"].set("")
S = lambda: (a.g_routes or {}).get("better")
def search(): del held[:]; plan(); a._g_find(); held.pop()()
search()
check(a.g_status.text.startswith("Done.") and a.g_routes["cheapest"] is calc and not asks and len(held) == 1 and S()["state"] == "busy", ("the routes are there first", a.g_status.text, S()))
held.pop()(); k = asks.pop()
check(S()["state"] == "done" and S()["got"]["starts"] == [GHOUL] and S()["league"] == "Test" and a.g_routes.get("part") is None, S())
check(k.league == "Test" and k.calc is calc and k.goal is a.g_routes["goal"] and k.pool is a.g_routes["pool"] and (k.cls, k.base, k.ilvl) == ("Bows", "Fanatic Bow", a.g_routes["ilvl"]) and k.index == "the stat list" and k.names is a.extra.names
      and k.local is True and k.client.booked == [ST.TRIPS] and k.one is a.pool.data["Bows"]["Fanatic Bow"] and k.des == a.extra.desecrated_pool("Bows", "Fanatic Bow"), vars(k))
check(k.price("Chaos Orb") == .04 and k.price("Orb of Nobody") is None and k.allowed("Chaos Orb") and not k.allowed("Orb of Nobody") and k.essences is a._g_essences() and abs(k.white - 5 / 250) < 1e-9, ("the prices the routes were worked out with", k.white))
check([k.to_price(p) for p in ({"amount": 4, "currency": "chaos"}, {"amount": 2, "currency": "divine"}, {"amount": 5, "currency": "exalted"}, {"amount": 1, "currency": "mirror-shard"}, None, {})] == [.16, 2, .02, None, None, None], "in Divine Orbs, as everything here; a price it can't read is unknown")

# a kind of item to buy again and again: the planner's way from magic bases starts from the best one
two = [kind(1.5, "Life and Speed"), kind(3.0, "Speed")]; answer[0] = sale(kinds=two); a.vars["g_route"].set("cheapest"); search(); R = a.g_routes; held.pop()()
check(R["part"] is two[0]["res"] and (R["part_label"], R["part_div"], R["part_q"], R["part_n"]) == ("Life and Speed", .02, two[0]["query"], (288, 0)) and a._g_picked() is R["part"] and R["cheapest"] is calc, R.get("part_label"))
check(not held and len(asks) == 1, "it looks once"); a._g_better_steps(two[1]); check(R["part"] is two[1]["res"] and a._g_picked() is R["part"] and R["part_label"] == "Speed" and R["part_q"] == two[1]["query"], "the steps of another kind, on a click")
two[1]["rarity"], two[1]["few"] = "rare", 2; a._g_better_kind(R, two[1]); check("rare bases" in a._g_rough(R, "part", R["part"]) and "magic" not in a._g_rough(R, "part", R["part"]), a._g_rough(R, "part", R["part"]))
easy = solved(6); easy.uses = {m.GD.BASE: 5}; calc.easier = None; calc.uses = {m.GD.BASE: 5, "Chaos Orb": 500}
def picked_easy(cost):
    """He looks at the easiest way when the better start comes in: which route is shown then, and is it his?"""
    answer[0] = sale(kinds=[dict(kind(cost, "Speed"), res=dict_uses(solved(cost)))]); search(); a.g_routes["easiest"] = easy; V["g_route"].set("easiest"); check(a._g_picked() is easy, "he picked it"); held.pop()(); return a._g_picked()
def dict_uses(r): r.uses = {m.GD.BASE: 5, "Chaos Orb": 500}; return r
check(picked_easy(4.0) is easy and V["g_route"].get() == "easiest", "the route he picked stays"); got = picked_easy(.5); check(got is a.g_routes["part"] and V["g_route"].get() == "cheapest", "unless it costs so much more that it isn't shown any more")
calc.uses = {m.GD.BASE: 5}; V["g_route"].set("cheapest"); asks.clear()
answer[0] = sale(kinds=[kind(7.0, "Speed")]); search(); held.pop()(); check(a.g_routes.get("part") is None and S()["state"] == "done", "dearer than from white bases: the routes stay as they are"); answer[0] = sale(); asks.clear()

# few questions left: it waits for a click. Busy: it says so, and the button stays
Site.left = ST.TRIPS - 1; search(); check(not held and not asks and S()["state"] == "ask" and "trade site" in S()["say"], ("it doesn't use up the last ones by itself", S()))
a._g_better_look(a.g_routes, True); check(S()["state"] == "busy" and len(held) == 1, "a click does"); answer[0] = TR.RateLimited("too many requests: try again in 4 minutes"); held.pop()()
check(S()["state"] == "ask" and "try again in 4 minutes" in S()["say"] and a.g_routes["cheapest"] is calc, S())
answer[0] = NotImplementedError("x"); a._g_better_look(a.g_routes, True); held.pop()(); check(S()["state"] == "ask" and "NotImplementedError" in S()["say"] and a.g_status.text.startswith("Done."), ("anything else that goes wrong: the routes stay", S()))
answer[0] = TR.TooComplex("x"); a._g_better_look(a.g_routes, True); held.pop()(); check(TR.SMALL[1:] in S()["say"], S())
answer[0] = sale(); Site.left = ST.TRIPS; search(); check(len(held) == 1 and S()["state"] == "busy", "just enough"); asks.clear()

# Start over, other stats, another league, a new search: what the old one finds never shows, and it stops asking
for what, act in (("Start over", a._g_reset), ("other stats", lambda: a.guide_set("Boots", [(F("Boots", "Suffix", "FireResistance"), 2, "Must have")], "Tasalian Greaves", "", 1)), ("another league", lambda: a._other_league())):
    answer[0] = sale(kinds=[kind(1.0, "Speed")]); search(); R = a.g_routes; ran = held.pop(); act(); ran()
    check(not asks and a.g_routes is None and "got" not in R["better"] and not R.get("part"), (what, "before it asked", R["better"], asks))
    search(); R = a.g_routes; ran = held.pop()
    ST.find = lambda *x, told=None, **k: look(*x, told=lambda words: (told(words), act()), **k); ran(); ST.find = look
    check(len(asks) == 1 and a.g_routes is None and "got" not in R["better"] and not R.get("part"), (what, "while it asks", R["better"])); asks.clear()
answer[0] = sale(); search(); old, ran = a.g_routes, held.pop(); a._g_find(); ran(); check(a.g_routes is old and S()["state"] == "ask" and not asks, ("a new search: the old one leaves the trade site to it", S(), asks))
held.pop()(); check(a.g_routes is not old and S()["state"] == "busy", "and the new one looks for itself"); held.pop()(); check(S()["state"] == "done", S()); asks.clear()
search(); V["g_ilvl"].set(70); held.pop()(); check(S()["state"] == "ask" and "got" not in S(), ("an item level typed meanwhile", S())); V["g_ilvl"].set(82); asks.clear()

# nothing to compare with: no box, or no search
SV.route = kept[0]; search(); check(S() is None and not held, ("routes that weren't calculated", S())); SV.route = lambda *x, **k: calc
V["ex_per_chaos"].set(""); V["g_base_price"].set("5"); search(); check(S()["state"] == "none" and "rate" in S()["say"] and not held, ("no rate: every price is unknown", S())); V["ex_per_chaos"].set("10"); V["g_base_price"].set("")
V["g_part"].set(True); V["g_part_price"].set("20"); search(); check(a.g_routes["part"] and abs(a.g_routes["part_div"] - .08) < 1e-9 and S() is None and not held, ("a magic base at his own price: that one counts", S())); V["g_part"].set(False); V["g_part_price"].set("")
clip["t"] = BOW; a._clip_get = lambda: clip["t"]; plan(); a._g_read_item(); del held[:]; a._g_find(); held.pop()(); check(a.g_routes["own"] and S() is None and not held, ("his own item is a start already", S())); check("isn't in" not in a.g_status.text, a.g_status.text)

# "I have it": the item is "My item" and the routes go on from there. What it cost isn't in them, and it says so
V["g_start"].set("white"); V["g_item_text"].set(""); search(); held.pop()(); saves = []; save = a._save_config; a._save_config = lambda **k: saves.append(V["g_item_text"].get())
a._g_better_take(GHOUL); check(V["g_start"].get() == "item" and V["g_item_text"].get() == BOW and saves == [BOW] and "Made Up" in a.g_start_lbl.text and a.g_routes is None and len(held) == 1, ("as with My item", V["g_start"].get(), saves, a.g_start_lbl.text))
held.pop()(); check(a.g_routes["own"] and S() is None and "4 chaos" in a.g_status.text and "isn't in" in a.g_status.text, a.g_status.text); a._save_config = save
check(a.g_routes["base_unknown"] is False and abs(a.g_routes["base_div"] - 5 / 250) < 1e-9 and "unknown" not in a.g_status.text, ("what a white base costs was looked up a minute ago", a.g_routes["base_unknown"], a.g_status.text))
V["g_ilvl"].set(60); a._g_find(); held.pop()(); check(a.g_routes["base_unknown"] and "4 chaos" not in a.g_status.text, "for another item level it says nothing"); V["g_ilvl"].set(82)
a._g_reset(); check(V["g_start"].get() == "white" and V["g_item_text"].get() == "" and a.g_start_lbl.text == "" and a.g_routes is None, "Start over: nothing of it is left")
search(); check(a.g_routes["own"] is False and "4 chaos" not in a.g_status.text, a.g_status.text); held.pop()()
was = a.g_routes; a._g_better_take(dict(GHOUL, text="")); check(a.g_routes is was and V["g_start"].get() == "white" and "My item" in S()["oops"] and m.copy_name() in S()["oops"], ("one that can't be read changes nothing", S()))
a._g_better_take(dict(GHOUL, text=BOOTS)); check(a.g_routes is was and V["g_item_text"].get() == "" and S()["oops"], "nor one for another item type")
# another league: what the item was held against is from the old one
V["g_start"].set("white"); V["g_item_text"].set(""); search(); held.pop()(); a._save_config = lambda **k: None; a._g_better_take(GHOUL); check(a._g_paid, "taken"); del held[:]; a._other_league(); check(a._g_paid is None, "another league"); a._save_config = save; plan(); V["g_start"].set("white"); V["g_item_text"].set("")
SV.route, ST.find = kept[:2]; del a._g_trade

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
