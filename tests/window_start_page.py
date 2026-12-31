"""The box "Start from a better item" on the Craft planner in the real window: found, nothing found, busy with the button. The routes are really calculated; what is for sale is made up
(poe2_starts has its own test). Started by smoke_start_page.py on a screen of its own. Usage: python tests/window_start_page.py FOLDER"""
import copy, json, os, sys, threading, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "safe")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
import own_screen
from own_screen import larger_text, shot, size, until
DIR = sys.argv[1]
m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good:
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
PRICES = {k: v / 250 for k, v in json.load(open(os.path.join(ROOT, "tests", "handbook_prices.json"), encoding="utf-8")).items()}
PRICES.update({"exalted orb": 1 / 250, "chaos orb": 1 / 25, "divine orb": 1.0, "sovereign iron": 0.1})
json.dump({"league": "Test", "league_manual": True, "chaos_per_div": "25", "ex_per_chaos": "10", "orb_prices": json.dumps(PRICES), "prices_when": str(time.time()), "check_updates": False, "log_watch": False},
          open(m.CONFIG_FILE, "w"))
larger_text(m.tk); a = m.App(); size(a, 1300, 1360); v = a.vars
a.tk.willdispatch()                                        # the threads may reach the window though there is no mainloop: until() does its work
def every(w): return [w] + [x for c in w.winfo_children() for x in every(c)]
def words(w): return " | ".join(str(x.cget("text")) for x in every(w) if x.winfo_class() in ("Label", "TLabel", "TButton") and x.winfo_ismapped())
def button(text, n=0): return [w for w in every(a.g_better) if w.winfo_class() == "TButton" and str(w.cget("text")) == text and w.winfo_ismapped()][n]
def settle(secs=.4): until(a, lambda: False, secs)
def whole():
    """Nothing in the box is cut off, and nothing of it sticks out of the page."""
    out, right = [x for x in own_screen.cut_off(a.g_better) if x.strip()], a.g_better.winfo_rootx() + a.g_better.winfo_width()
    return out + [str(w.cget("text")) for w in every(a.g_better) if w.winfo_class() == "TButton" and (w.winfo_width() < w.winfo_reqwidth() or w.winfo_rootx() + w.winfo_width() > right)]
def rests(what):
    wide = [n / own_screen.TEXT for n in range(round(1240 * own_screen.TEXT), min(round(1302 * own_screen.TEXT), a.winfo_screenwidth() + 1), 1 if own_screen.TEXT == 1 else 2)]
    bad = own_screen.restless(a, wide, 940); check(not bad, (what, "the page jumps up and down without end in a window this wide", bad))
    for w in (1240, 1300): size(a, w, 1360); check(not whole(), (what, w, whole()))

# ---- the trade site and what is for sale, made up
class Site:
    left = 26
    def __init__(s): s.brake = type("B", (), {"free": lambda b, now: Site.left})()
    def clock(s): return 0
    def book(s, n): pass
    def prices(s, q, lg, n=10): return 40, [{"amount": 5, "currency": "exalted"}] * 6
a._g_trade, a._trade_index, opened = Site(), object(), []
a._open_url = lambda url, ask=True: opened.append(url)
def mod(side, fam, tier=0):
    """A real modifier as the game copies it: its lines, and the text of the block."""
    m_ = sorted((x for x in a.pool.data["Boots"]["Tasalian Greaves"][side] if x[0] == fam), key=lambda x: -x[2])[tier]
    name, text = a.extra.names[m_[1]][:2]; line = "\n".join(m.TR.tier_line(text))
    return line, f'{{ {side.capitalize()} Modifier "{name}" (Tier: {tier + 1}) }}\n{line}'
def item(name, base, rarity, mods):
    return f"Item Class: Boots\nRarity: {rarity.capitalize()}\n{name}\n" + (f"{base}\n" if rarity == "rare" else "") + "--------\nItem Level: 82\n--------\n" + "\n".join(t for _l, t in mods) + "\n"
speed, life, fire = mod("prefix", "MovementVelocity"), mod("prefix", "IncreasedLife"), mod("suffix", "FireResistance")
cold, stren, armour = mod("suffix", "ColdResistance", 3), mod("suffix", "Strength", 4), mod("prefix", "LocalArmourAndStunThreshold", 2)
# the way from white bases is worked out once for all of it: it takes a while
worked, route = {}, m.SV.route
def once(goal, pool, cls, price, base=0.0, *x, **k):
    key = json.dumps([k.get("own") and sorted(i[1] for i in k["own"]["mods"]), base])
    if k.get("start") or key not in worked: worked[key] = route(goal, pool, cls, price, base, *x, **k)
    return worked[key]
m.SV.route = once
ask, blue = ({"query": {"status": {"option": "securable"}, "type": "Tasalian Greaves", "term": n}} for n in ("rare", "blue"))
kinds = lambda want, other: [(l, "want") for l, _t in want] + [(l, "other") for l, _t in other]
DONE = item("Victory Spur", "Tasalian Greaves", "rare", [speed, life, fire])
def single(name, rarity, asks, price, mods, have, mean, lo, hi, text): return dict(name=name, base="Tasalian Greaves", rarity=rarity, asks=asks, price=price, mods=mods, have=have, of=3, mean=mean, lo=lo, hi=hi, text=text, query=ask)
TAKEN = item("Ghoul Road", "Tasalian Greaves", "rare", [speed, armour, fire, cold, stren])
def singles(m_):
    return [single("Ghoul Road", "rare", "4 chaos", .16, kinds([speed, fire], [armour, cold, stren]), 2, .7 * m_, .3 * m_, 2 * m_, TAKEN),
            single("Agony Stride", "rare", "30 exalted", .12, [("+15% to Chaos Resistance", "fixed")] + kinds([life, fire], [cold]), 2, .85 * m_, .2 * m_, None, item("Agony Stride", "Tasalian Greaves", "rare", [life, cold, fire])),
            single("Victory Spur", "rare", "100 exalted", .4, kinds([speed, life, fire], []), 3, .4, .4, .4, DONE),               # finished already: nothing to craft on it
            single("Dread Trail", "rare", "1 mirror-shard", None, kinds([life], [cold]), 1, None, None, None, item("Dread Trail", "Tasalian Greaves", "rare", [life, cold]))]
what, go, gone, again = ["all"], threading.Event(), [], []
def find(client, league, calc, goal, pool, cls, base, ilvl, index, names, to_price, price, essences=None, allowed=None, local=False, one=None, des=None, white=None, told=None, stop=None):
    out = {"kinds": [], "starts": [], "white": calc.mean_cost(), "looked": 47, "note": ""}
    told("Looking for a better start: 2 of 4 searches...")
    while not go.wait(.05):
        if stop(): gone.append(1); return None
    if isinstance(what[0], Exception): raise what[0]
    if what[0] == "nothing": return out
    if not again:
        start = [m.GD.item_from_analysis(m.AX.analyze_item(item("Hellion's Tasalian Greaves of the Magma", "", "magic", mods), a.affixes, a.pool, a.extra), pool) for mods in ([speed, fire],)]
        again.append(m.SV.route(goal, pool, cls, price, .048, essences, allowed=allowed, start=start))
        dear = copy.copy(again[0]); dear.costs = [c + .9 for c in dear.costs]; dear.spent += .9 * dear.done; dear.start = dear.again = [dict(x, rarity="rare") for x in dear.start]; again.append(dear)
    label = {w.family: w.label for w in goal.wants}
    for r, rarity, words, each, listed, few in ((again[0], "magic", ("MovementVelocity", "FireResistance"), .048, 288, 0), (again[1], "rare", ("MovementVelocity",), .008, 12, 2)):
        lo, hi = m.CH.span(r); out["kinds"].append({"rarity": rarity, "label": " and ".join(label[w] for w in words), "each": each, "listed": listed, "few": few, "query": blue, "res": r, "mean": r.mean_cost(), "lo": lo, "hi": hi, "items": r.start})
    if what[0] == "singles": out["kinds"] = []
    return dict(out, starts=singles(again[0].mean_cost()))
m.ST.find = find
fam = lambda side, name: a.affixes.family("Boots", side, name)
def plan(): a.guide_set("Boots", [(fam("Prefix", "MovementVelocity"), 1, "Must have"), (fam("Prefix", "IncreasedLife"), 1, "Must have"), (fam("Suffix", "FireResistance"), 1, "Must have")], "Tasalian Greaves", "", 1)
state = lambda: ((a.g_routes or {}).get("better") or {}).get("state")
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Craft planner")); settle()
check(not a.g_better.winfo_ismapped(), "no routes, no box")

# ---- the routes are there, the box still looks
plan(); a._g_find(); check(until(a, lambda: a.g_routes is not None, 200), a.g_status.cget("text")); settle()
check(a.g_status.cget("text").startswith("Done.") and a.g_steps.winfo_height() > 300 and state() == "busy" and "Looking for a better start: 2 of 4 searches..." in words(a.g_better), (a.g_status.cget("text"), state(), words(a.g_better)))
check(a.g_cards.winfo_rooty() < a.g_better.winfo_rooty() < a.g_steps.winfo_rooty(), "right under the cards, over the steps"); shot(a, "start_looking", a.g_cards)

# ---- found: the way from the best kind takes the place of the one from white bases
page = a.g_cards
while not hasattr(page, "canvas"): page = page.master
def read_steps():
    """Scrolls into the steps: where they are now."""
    size(a, 1300, 700); page.canvas.yview_moveto((a.g_steps.winfo_rooty() - page.box.winfo_rooty() + 25) / page.box.winfo_height()); settle(); check(a.g_steps.winfo_rooty() < page.canvas.winfo_rooty(), "scrolled into the steps"); return a.g_steps.winfo_rooty()
white = a.g_routes["cheapest"].mean_cost(); go.set(); check(until(a, lambda: state() == "done", 200), (state(), words(a.g_better))); settle(); said, R, cards = words(a.g_better), a.g_routes, words(a.g_cards)
check(R["part"] is again[0] and a._g_picked() is again[0] and "Starts from a magic base that already has " + R["part_label"] in cards and "(≈ 12 ex each)" in cards, cards)
check("Buy magic Tasalian Greaves bases" in words(a.g_steps) and "magic bases" in words(a.g_steps), words(a.g_steps)[:300])
for t in (m.App.G_BETTER, "BUY THESE INSTEAD OF WHITE BASES", "Blue Tasalian Greaves | 288 for sale", "with " + R["part_label"], "About 12 ex each, and you need about ", "instead of " + a._g_money(white), "% less)", "usually ", "Showing the steps", "Show the steps", "Rare Tasalian Greaves | 12 for sale",
          "The price is from only 2 sellers: rough.", "SINGLE ITEMS THAT ARE BETTER STILL", "Ghoul Road | Rare Tasalian Greaves | has 2 of your 3 stats", "The seller asks 4 chaos, then about ", " to craft.", "or far more", "Dread Trail",
          "The seller asks 1 mirror-shard.", "unknown", "Looked at 47 items at ", "can be sold before"): check(t in said, (t, said))
check(said.count("instead of") == 5 and "fixed" not in said and "None" not in said and "nan" not in said, ("no word about how much less when it isn't known", said))
green = [str(w.cget("text")) for w in every(a.g_better) if w.winfo_class() == "Label" and str(w.cget("fg")) == m.GREEN]; check(any(speed[0] in g and fire[0] in g and cold[0] not in g for g in green), ("the wanted ones are green", green))
check(a.g_steps.winfo_rooty() >= a.g_better.winfo_rooty() + a.g_better.winfo_height(), "it covers nothing"); check(not whole(), whole()); shot(a, "start_found", a.g_cards)
button("Open on the trade site").invoke(); button("Open on the trade site", 2).invoke(); check(opened == [m.TR.search_url(q, "Test") for q in (blue, ask)], opened)
spur = said[said.index("Victory Spur"):said.index("Dread Trail")]
check("has all of your stats" in spur and "Finished already: the seller asks 100 exalted." in spur and "≈ 100 ex" in spur and "instead of" in spur and "to craft" not in spur and "usually" not in spur and "steps" not in spur and "Open on the trade site" in spur, spur)
rests("found"); size(a, 1300, 1360); settle()

# ---- the steps of the other kind; the live helper that is open keeps its own way
class Helper:
    def winfo_exists(s): return True
    def set_route(s, res): raise AssertionError("nobody asked for that")
a.g_helper = Helper(); button("Show the steps").invoke(); settle(); check(R["part"] is again[1] and a._g_picked() is again[1] and words(a.g_better).count("Showing the steps") == 1 and "Starts from a rare base" in words(a.g_cards) and "only 2 sellers" in words(a.g_cards) and state() == "done", words(a.g_cards)); a.g_helper = None
check("Buy rare Tasalian Greaves bases that already have" in words(a.g_steps) and "Rare base that has the stat" in words(a.g_steps) and "agic base" not in words(a.g_steps), ("rare ones, not magic ones", words(a.g_steps)[:400]))
button("Show the steps").invoke(); settle(); check(R["part"] is again[0] and "(≈ 12 ex each)" in words(a.g_cards), "and back")

# ---- "not worth crafting: buy it" hides the steps, not the box
a.__dict__.setdefault("_g_bought", {})[a._g_buy_plan()[0]] = {"t": time.time(), "buy": .04, "sellers": 9, "listed": 40}; a._g_anyway = False; a._g_show_routes(); settle()
check("Not worth crafting" in words(a.g_cards) and a.g_steps.winfo_height() < 5 and "Ghoul Road" in words(a.g_better) and "Showing the steps" not in words(a.g_better), words(a.g_cards)[:200]); shot(a, "start_buy_it", a.g_cards)
check(not whole(), whole()); button("Show the steps").invoke(); settle(); check(a.g_steps.winfo_height() > 300 and "Showing the steps" in words(a.g_better), "shown when he asks for them"); a._g_bought.clear(); a._g_show_routes(); settle()

# ---- "I have it: show the steps"
size(a, 1300, 940); settle(); button("I have it: show the steps").invoke(); check(v["g_start"].get() == "item" and v["g_item_text"].get() == TAKEN and "Ghoul Road: Rare, 5 mods" in str(a.g_start_lbl.cget("text")), a.g_start_lbl.cget("text"))
check(until(a, lambda: a.g_routes is not None, 200), a.g_status.cget("text")); settle()
check(a.g_routes["own"] and not a.g_better.winfo_ismapped() and "What you pay for the item (4 chaos) isn't in these costs." in a.g_status.cget("text") and "unknown" not in a.g_status.cget("text") and a.g_steps.winfo_height() > 100, a.g_status.cget("text")); shot(a, "start_taken")
# its cost in the box was worked out with: when it goes wrong, on with the best kind. The same here, in every word
now_, best_ = words(a.g_cards) + words(a.g_steps), again[0]
check(a.g_routes["then"] and "When your item goes wrong: on with a magic base that already has " + R["part_label"] in now_ and "Buy magic Tasalian Greaves bases that already have" in now_ and "hite base" not in now_, now_[:900])
check(a.g_routes["cheapest"].mean_cost() < 1.25 * best_.mean_cost() and a._g_base_div(a.g_routes, a.g_routes["cheapest"]) == .048, ("no more than with the best kind from the start", a.g_routes["cheapest"].mean_cost(), best_.mean_cost()))
top = page.canvas.winfo_rooty(); check(top <= a.g_status.winfo_rooty() and a.g_cards.winfo_rooty() + 200 < top + page.canvas.winfo_height(), ("what it says and the new routes are where he looks", a.g_status.winfo_rooty(), a.g_cards.winfo_rooty()))
import tkinter.messagebox; tkinter.messagebox.askyesno = lambda *x, **k: True; size(a, 1300, 1360)
a._g_reset(); settle(); check(v["g_start"].get() == "white" and not v["g_item_text"].get() and not a.g_better.winfo_ismapped() and a.g_start_lbl.cget("text") == "", "Start over")

# ---- Start over while it looks: it stops, and nothing comes back
go.clear(); plan(); a._g_find(); check(until(a, lambda: state() == "busy", 200), state()); settle(); del gone[:]; a._g_reset(); check(until(a, lambda: gone, 10), "it stops asking"); settle(); check(not a.g_better.winfo_ismapped() and a.g_routes is None, "gone")

# ---- only single items, then nothing cheaper: one line
what[0] = "singles"; plan(); a._g_find(); check(until(a, lambda: state() == "busy", 200), state()); settle(); was, high = read_steps(), a.g_better.winfo_height(); go.set(); check(until(a, lambda: state() == "done", 200), state()); settle()
check(abs(a.g_steps.winfo_rooty() - was) <= 2 and a.g_better.winfo_height() > high + 200, ("he reads the steps: they stay where they are while the box above them grows", was, a.g_steps.winfo_rooty(), high, a.g_better.winfo_height())); size(a, 1300, 1360); settle(); check("BUY THESE" not in words(a.g_better) and "SINGLE ITEMS | Ghoul Road" in words(a.g_better) and not a.g_routes.get("part"), words(a.g_better))
what[0] = "nothing"; a._g_find(); check(until(a, lambda: state() == "done" and not a.g_routes["better"]["got"]["starts"], 200), state()); settle()
check("Nothing for sale now beats white bases. Looked at 47 items at " in words(a.g_better) and not [w for w in every(a.g_better) if w.winfo_class() == "TButton"], words(a.g_better)); shot(a, "start_nothing", a.g_cards); rests("nothing"); size(a, 1300, 1360)
a.g_routes["base_unknown"] = True; a._g_better_draw(); settle(); check("beats white bases" not in words(a.g_better) and "Nobody knows what a white Tasalian Greaves costs now, so there is nothing to hold single items against. Looked at 47 items at " in words(a.g_better), ("without a price nothing is cheaper or dearer", words(a.g_better)))
a.g_routes["base_unknown"] = False; a.g_routes["better"]["got"]["asked"] = 0; a._g_better_draw(); settle(); check("Not looked: for these stats there's no half-done item to search for." in words(a.g_better) and "No item with some" not in words(a.g_better), words(a.g_better)); a.g_routes["better"]["got"].pop("asked"); a._g_better_draw(); settle()
a.g_routes["better"]["got"].update(looked=0); a._g_show_routes(); settle(); check("No item with some of your stats is for sale now." in words(a.g_better) and "Looked" not in words(a.g_better), words(a.g_better))
a.g_routes["better"]["got"].update(looked=1, note="Not everything was looked at: too many requests: try again in 4 minutes."); a._g_show_routes(); settle()
check("try again in 4 minutes. Looked at 1 item at" in words(a.g_better) and "Nothing for sale" not in words(a.g_better) and button("Look for one"), words(a.g_better))

# ---- the trade site takes only a few more questions: a button
Site.left = 3; a._g_find(); check(until(a, lambda: state() == "ask", 200), state()); settle(); check(f"Not looked yet: it asks the trade site up to {m.ST.TRIPS} times" in words(a.g_better) and button("Look for one"), words(a.g_better)); shot(a, "start_button", a.g_cards)
rests("the button"); size(a, 1300, 1360); what[0] = m.TR.RateLimited("too many requests: try again in 4 minutes"); button("Look for one").invoke(); check(until(a, lambda: state() == "ask", 10), state()); settle()
check("Trade site busy (too many requests: try again in 4 minutes)." in words(a.g_better) and "STEPS" in words(a.g_steps), words(a.g_better)); shot(a, "start_busy", a.g_cards)
what[0] = "all"; button("Look for one").invoke(); check(until(a, lambda: state() == "done", 10) and (settle() or "Ghoul Road" in words(a.g_better)) and a.g_routes["part"] is again[0], words(a.g_better))
check(not os.path.exists(m.ERROR_LOG) or not os.path.getsize(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
