# Appraise (2026-12-20): is a found item worth crafting on? The built-in lists' instant hint, the market reading
# (which extra stats the dearest listings carry), the targets, the verdict, and the app page. Stubbed tkinter, no
# network (trade client and route search replaced). Run: python tests/smoke_appraise.py
import os, sys, json, inspect
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
__file__ = os.path.join(ROOT, "tests", "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import poe2_appraise as AP
import poe2_pobcraft as PC
import poe2_affixes as AX
ok = 0


def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1


def item(cls, base, rarity, mods, ilvl=82, extra=""):
    lines = [f"Item Class: {cls}", f"Rarity: {rarity}"]
    lines += ([f"Test Name", base] if rarity == "Rare" else [base])
    lines += ["--------", f"Item Level: {ilvl}", "--------"] + mods + ([extra] if extra else [])
    return "\n".join(lines) + "\n"


# ---- the lists: every item type named exists in the game data, every rule matches a stat that can roll there
pool = AX.ModPool() if hasattr(AX, "ModPool") else None
a = m.App()
a.clog.enabled = False
a._save_config = lambda *x, **k: None
for cls, rules in AP.WANTED.items():
    check(cls in a.pool.data, f"{cls} is an item type in the game data")
    texts = set()
    for base in a.pool.data[cls]:
        for f in PC.families(a.pool.data[cls][base], a.extra.names):
            texts.add(a.extra.names[f.tiers[0][0]][1])
    for label, rx in rules:
        check(any(__import__("re").search(rx, AP.plain(t)) for t in texts), f"{cls}: '{label}' can roll there")
check(AP.wanted_label("Boots", "35% increased Movement Speed") == "movement speed", "boots: movement speed")
check(AP.plain("+44(41-45)% to Fire Resistance") == "+#% to Fire Resistance", AP.plain("+44(41-45)% to Fire Resistance"))
check(AP.wanted_label("Wands", "+3 to Level of all Spell Skills") == "spell skill levels", "wands: spell levels")
check(AP.wanted_label("Wands", "Adds 26 to 44 Physical Damage") is None, "a wand doesn't want physical damage")
check(AP.wanted_label("Helmets", "15% increased Energy Shield Recharge Rate") is None, "recharge isn't % defences")
check(AP.wanted_label("Helmets", "(39-42)% increased Armour and Evasion / +(42-49) to maximum Life") == "% defences",
      "hybrid defence + life counts")

# what the game writes behind a line isn't part of the stat (the owner's amulet, 27 Dec 2026: its fractured Spirit wasn't counted)
check(AP.plain("+49(47-50) to Spirit (fractured)") == "+# to Spirit", AP.plain("+49(47-50) to Spirit (fractured)"))
check(AP.wanted_label("Amulets", "+49(47-50) to Spirit (fractured)") == "spirit", "a fractured stat counts")
check(AP.wanted_label("Amulets", "+150(140-159) to maximum Life (desecrated)") == "life", "a desecrated one, too")
# ---- the instant hint (real copied-item text through analyze_item)
_f = {f.family: f for f in PC.families(a.pool.data["Helmets"]["Gladiatorial Helm"], a.extra.names)}
N_LIFE = a.extra.names[_f["IncreasedLife"].tiers[0][0]][0]
N_FIRE = a.extra.names[_f["FireResistance"].tiers[0][0]][0]
helm = item("Helmets", "Gladiatorial Helm", "Magic", [f"{{ Prefix Modifier \"{N_LIFE}\" (Tier: 1) — Life }}",
                                                      "+168(160-179) to maximum Life",
                                                      f"{{ Suffix Modifier \"{N_FIRE}\" (Tier: 1) — Fire, Resistance }}",
                                                      "+44(41-45)% to Fire Resistance"])
info = AX.analyze_item(helm, a.affixes, a.pool, a.extra)
check(info["item_class"] == "Helmets" and len(info["mods"]) == 2 and all(r["tier"] == 1 for r in info["mods"]),
      info["mods"])
h = AP.hint(info)
check(h["level"] == "look" and "room for 4 more" in h["text"] and "life" in h["text"] and "resistance" in h["text"],
      h)
one = dict(info, mods=info["mods"][:1])
check(AP.hint(one)["level"] == "maybe", AP.hint(one))
low = dict(info, mods=[dict(r, tier=5) for r in info["mods"]])
check(AP.hint(low)["level"] == "no" and "Probably not" in AP.hint(low)["text"], AP.hint(low))
check(AP.hint(dict(info, corrupted=True))["level"] == "no", "corrupted")
check(AP.hint(dict(info, unidentified=True))["text"].startswith("Unidentified"), "unidentified")
full = dict(info, rarity="Rare", open={"prefix": 0, "suffix": 0, "cap": 3})
check(AP.hint(full)["level"] == "full" and "price it as it is" in AP.hint(full)["text"], AP.hint(full))
check(AP.hint(dict(info, rarity="Unique"))["level"] == "no", "unique")
check(AP.hint({"item_class": "Jewels", "mods": []})["level"] == "", "no list for jewels: says so")
boots_full = {"item_class": "Boots", "rarity": "Rare", "open": {"prefix": 0, "suffix": 1},
              "mods": [{"kind": "Prefix", "lines": ["+150 to maximum Life"], "tier": 1},
                       {"kind": "Suffix", "lines": ["+44% to Fire Resistance"], "tier": 1}]}
check(AP.hint(boots_full, side_of=lambda lb: "prefix")["level"] == "no" and "movement speed" in
      AP.hint(boots_full, side_of=lambda lb: "prefix")["text"], "boots with no room for movement speed")
check(AP.hint(dict(boots_full, open={"prefix": 1, "suffix": 1}), side_of=lambda lb: "prefix")["level"] == "look",
      "boots with room for movement speed")

# ---- the market reading and the targets
one_b = a.pool.data["Helmets"]["Gladiatorial Helm"]
fams = PC.families(one_b, a.extra.names)
by = {f.family: f for f in fams}
keep = {("prefix", "IncreasedLife"), ("suffix", "FireResistance")}
L = [["+150 to maximum Life", "+44% to Fire Resistance", "90% increased Armour and Evasion", "+40% to Cold Resistance"],
     ["+150 to maximum Life", "+44% to Fire Resistance", "85% increased Armour and Evasion", "+20% to Chaos Resistance"],
     ["+150 to maximum Life", "+44% to Fire Resistance", "88% increased Armour and Evasion", "+38% to Cold Resistance"],
     ["+150 to maximum Life", "+44% to Fire Resistance", "17% increased Rarity of Items found"],
     ["+150 to maximum Life", "+44% to Fire Resistance", "+40% to Cold Resistance", "+40% to Cold Resistance"]]
cnt = AP.extra_counts(L, fams, "Helmets", keep)
check([(f.family, n) for f, n in cnt][:2] == [("LocalArmourAndEvasion", 3), ("ColdResistance", 3)] or
      [(f.family, n) for f, n in cnt][:2] == [("ColdResistance", 3), ("LocalArmourAndEvasion", 3)], cnt)
check(not any(f.family == "ItemFoundRarityIncreasePrefix" for f, n in cnt), "rarity isn't on the helmet list")
check(not any((f.side, f.family) in keep for f, n in cnt), "the item's own stats aren't extras")
# the PoE2 trade site's real shape (seen 2026-12-20): dict lines with [link|text] markup and the affix name
import poe2_trade as TR
check(TR.mod_line({"description": "40% increased [Armour|Armour] and [Evasion|Evasion]", "mods": [{"name": "Predator's",
                   "tier": "P1"}]}) == ("40% increased Armour and Evasion", "Predator's"), "dict line")
check(TR.mod_line({"description": "18% increased [ItemRarity|Rarity of Items] found"})[0] ==
      "18% increased Rarity of Items found", "link text after the bar")
check(TR.mod_line({"description": "+50 to all [Attributes]"})[0] == "+50 to all Attributes", "link with no bar")
check(TR.mod_line("+43 to maximum Life") == ("+43 to maximum Life", None), "plain text still works")
hyb = by["LocalIncreasedArmourAndEvasionAndLife"]
hname = a.extra.names[hyb.tiers[0][0]][0]
c2 = AP.extra_counts([[("40% increased Armour and Evasion", hname), ("+43 to maximum Life", hname)]] * 3, fams,
                     "Helmets", keep, a.extra.names)
check([(f.family, n) for f, n in c2] == [("LocalIncreasedArmourAndEvasionAndLife", 3)], ("a hybrid stays a hybrid", c2))
fin = AP.finishes(cnt, len(L), {"prefix": 2, "suffix": 2})
check(len(fin) == 2 and len(fin[0]) == 2 and len(fin[1]) == 1, fin)
check(AP.finishes(cnt, len(L), {"prefix": 0, "suffix": 0}) == [], "no room: no targets")
check(AP.finishes(cnt, 40, {"prefix": 2, "suffix": 2}) == [], "3 of 40 isn't a pattern")
check(AP.finishes(cnt, len(L), {"prefix": 2, "suffix": 2}, groups_taken=by["ColdResistance"].groups)[0][0].family ==
      "LocalArmourAndEvasion" and len(AP.finishes(cnt, len(L), {"prefix": 2, "suffix": 2},
                                                   groups_taken=by["ColdResistance"].groups)[0]) == 1, "mod groups")

# ---- the verdict (the owner's rule: beats the unlucky cost = worth; the average only = a gamble)
check(AP.verdict(1.0, 2.0, 3.0, 5)[0] == "worth", "sells above the unlucky cost")
check(AP.verdict(1.0, 4.0, 3.0, 5)[0] == "gamble", "above the average only")
# your own item is worth 10 and crafting on it costs 2: a finished one for 11 is less than you'd have
check(AP.verdict(12.0, 14.0, 11.0, 5, own=True) == ("no", "you'd get more by selling it as it is"), AP.verdict(12.0, 14.0, 11.0, 5, own=True))
check("your item plus even an unlucky craft" in AP.verdict(12.0, 14.0, 15.0, 5, own=True)[1] and "your item plus an average craft" in AP.verdict(12.0, 14.0, 13.0, 5, own=True)[1], "says what is in it")
check(AP.verdict(1.0, None, 3.0, 5)[0] == "gamble", "too swingy to bound: at best a gamble")
check(AP.verdict(4.0, 8.0, 3.0, 5)[0] == "no", "below the average")
check(AP.verdict(1.0, 2.0, 3.0, 2)[0] == "unknown", "2 sellers isn't a market price")
check(AP.verdict(1.0, 2.0, None, 0)[0] == "unknown", "nobody sells one")
check(AP.verdict(None, None, 3.0, 5)[0] == "unknown", "no route")
check("nobody sells" in AP.verdict(1.0, 2.0, None, 0)[1] and AP.verdict(1.0, 2.0, None, 0, listed=True) == ("unknown", "the finished ones for sale have no price that can be read"), "listed in a currency without a rate isn't nobody")
check([AP.finish_order({"verdict": (k, ""), "cost": 1, "sell": 1})[0] for k in ("worth", "gamble", "unknown", "no")] == [0, 1, 2, 3], "one way doesn't pay and the other is unknown: the item is unknown, not \"Not worth it\"")
check(AP.verdict(1.0, 2.0, 3.0, 5, unknown=["Omen of Light"])[0] == "unknown", "an unpriced part")
check(AP.verdict(5.0, 9.0, 3.0, 5, unknown=["Omen of Light"])[0] == "no", "below even the priced part: not worth it")

# ---- what to do with it (27 Dec 2026, the owner: "if i land something really good then idk what to even do with it")
R22 = {"prefix": 2, "suffix": 2}
pl_ = AP.plans(cnt, len(L), R22)
check([len(p) for p in pl_][:3] == [1, 1, 2] and pl_[2] == [pl_[0][0], pl_[1][0]], ("each alone, then both", pl_))
P1, P2, S1 = (by[k] for k in ("LocalArmourAndEvasion", "LocalIncreasedArmourAndEvasionAndLife", "ColdResistance"))
F_ = lambda f, sell, n=5: {"add": [f], "sell": sell, "sellers": n}
check(AP.any_plan([F_(P1, 6.0, 8), F_(P2, 5.0, 4), F_(S1, 9.0)], 2.0) == ([P1, P2], 5.0, 4), "the first good one that lands: the side with more of them, at the lowest price")
check(AP.any_plan([F_(P1, 6.0), F_(P2, 1.5)], 2.0) is None and AP.any_plan([F_(P1, 6.0), F_(P2, 5.0, 2)], 2.0) is None and AP.any_plan([F_(P1, 6.0), F_(P2, None, 0)], None) is None, "one that sells for less than yours does now, or has no market price, doesn't count")
check(AP.plans(cnt, 40, R22) == [] and AP.plans(cnt, len(L), {"prefix": 0, "suffix": 0}) == [], "no pattern or no room: nothing to add")
check(all(len(AP.plans(cnt, len(L), R22, most=n)) <= n for n in (1, 2, 3)), "never more than there is room to ask")
check([len(p) for p in AP.plans(cnt, len(L), {"prefix": 1, "suffix": 0})] == [1], "one prefix free: one stat")
# where to look when few like it are for sale
check(AP.scopes([1, 1], [False, True]) == [{}, {"loose": True}, {"only": 1}, {"plain": True}, {"only": 0}], ("T2, then the fractured one alone, then both but not fractured, then the other one", AP.scopes([1, 1], [False, True])))
check(AP.scopes([1], [False]) == [{}, {"loose": True}] and AP.scopes([2, 2], [False, False]) == [{}, {"only": 0}, {"only": 1}], "one stat: nothing to leave out; T2 already")
check(AP.quick_price([(8.0, "a"), (.4, "b"), (3.0, "c"), (11.0, "d"), (2.0, "b"), (None, "e")]) == {"low": (.4 + 3 + 8) / 3, "sellers": 4} and AP.quick_price([(None, "a")]) is None, "the three cheapest sellers, one price each")
FL_ = lambda p, sell, gain=1.0: {"gain": gain, "p": p, "sell": sell, "cost": .06}
check(abs(AP.fill_floor(FL_(.111, 35.3), 15.0) - 12.53) < .01, AP.fill_floor(FL_(.111, 35.3), 15.0))
check([AP.fill_verdict(FL_(*x), 15.0)[0] for x in ((.111, 35.3), (.3, 35.3), (.95, 35.3), (.5, 9.0, -.1))] == ["unknown", "gamble", "worth", "no"], "the owner's amulet, 1 in 9: only if a junk-filled one still brings 12.5 of its 15 Divine, so it's not advised")
check("clean ones usually sell better" in AP.fill_verdict(FL_(.111, 35.3), 15.0)[1], "and it says why")
# judged by items that have only one of its stats: nothing is sure, and "no" isn't either
check(AP.rough(("worth", "x"), ["to Spirit"])[0] == "gamble" and AP.rough(("no", "x"), ["to Spirit"])[0] == "unknown" and "to Spirit" in AP.rough(("no", "x"), ["to Spirit"])[1], "rough")
check(AP.rough(("worth", "x"), []) == ("worth", "x"), "nothing left out: as it is")
# the answer for somebody who doesn't know the game: one thing to do
W, G, N, U = ({"verdict": (k, "")} for k in ("worth", "gamble", "no", "unknown"))
check([AP.advice(f, v) for f, v in (([W, N], 2.0), ([G, N], 2.0), ([G], None), ([N, N], 2.0), ([U], 2.0), ([U], None), ([], 2.0), ([], None), ([N], None))] ==
      ["craft", "gamble", "gamble", "sell", "sell", "ask", "sell", "ask", "ask"], "one answer each")
g_ = lambda cost, bad, sell: {"verdict": ("gamble", ""), "cost": cost, "bad": bad, "sell": sell}
check(sorted([g_(4.3, 7.2, 6.0), g_(3.2, 4.6, 4.6), g_(3.0, None, 9.0)], key=AP.safest)[0]["bad"] == 4.6, "of the gambles the one that can lose the least comes first")
# the steps, from the planner's own: only what to do from here (no base to buy, no "go to step 3")
raw_ = [{"id": "intro", "title": "Read this first", "lines": [("note", "x")], "uses": {}}, {"id": "buy", "title": "Buy white bases", "lines": [], "uses": {}},
        {"id": "exalt_prefix", "title": "Activate Omen of Sinistral Exaltation, then use a Greater Exalted Orb", "uses": {},
         "lines": [("how", "How: First right-click the omen."), ("keep", "Hit (about 1 in 17 (6%)): one of +# to Spirit, +# to maximum Life lands."), ("miss", "Miss: go to step 3."), ("note", "Next: step 4")]},
        {"id": "done", "title": "Done.", "lines": [], "uses": {}}]
st_ = AP.plain_steps(raw_)
check(st_ == [("Activate Omen of Sinistral Exaltation, then use a Greater Exalted Orb", "First right-click the omen.", "about 1 in 17 (6%)")], st_)
print(ok, "module checks passed")

# ======================================================================== the app: page, popup button, the work
import threading as _th
check("Appraise" in m.NAV_PAGES and m.NAV_PAGES["Appraise"] == "items" and "Appraise" in m.NAV_ICONS, "sidebar page")
check(isinstance(m.GD.Result.p, property) and "r.p," in inspect.getsource(m.App._ap_work), "GD.Result.p is a property")
check("_ap_start" in inspect.getsource(m.App._check_popup) and "_ap_hint" in inspect.getsource(m.App._check_popup),
      "the F6 popup has the hint and the Appraise button")
check("_ap_start" in inspect.getsource(m.App._build_check_tab), "Item check has an Appraise button")
h = a._ap_hint(info, helm)
check(h["level"] == "look", h)
check(a._ap_hint(info, helm + "Corrupted\n")["level"] == "no", "a corrupted copy: no")
check(a._ap_hint(info, helm + "Unidentified\n")["text"].startswith("Unidentified"), "an unidentified copy")
src_pop = inspect.getsource(m.App._check_popup)
check('hint["level"] in ("look", "maybe", "full", "")' in src_pop, "no Appraise button when there's nothing to build on")


class SyncThread:
    def __init__(self, target=None, args=(), daemon=None, **k): self.t, self.a = target, args
    def start(self): self.t(*self.a)


class FakeRes:
    def __init__(self, cost, bad, p=0.6):
        self.c, self.b, self.pp, self.cost_unknown = cost, bad, p, set()
        self.uses = {"Exalted Orb": 30}
        self.steps = {}
    def mean_cost(self): return self.c
    def pct_cost(self, q=0.9): return self.b
    @property
    def p(self): return self.pp                       # a property on GD.Result too
    def per_item(self, n): return self.uses.get(n, 0) / 3
    def kinds(self): return set(self.uses)


calls, queries = [], []
real_guide = m.GD.guide
m.GD.guide = lambda res, base, ilvl, **k: raw_
orig = (m.GD.best_routes, m.TR.TradeClient, m.TR.load_stats, m.threading.Thread, m.AX.fetch_leagues)
m.GD.best_routes = lambda goal, pool, cls, **k: (calls.append(k) or {"cheapest": FakeRes(1.0, 2.0)})
DEAR = [["+150 to maximum Life", "+44% to Fire Resistance", "90% increased Armour and Evasion",
         "+40% to Cold Resistance"]] * 12 + [["+150 to maximum Life", "+44% to Fire Resistance"]] * 8
STATE = {"as_is": 5, "sell": 4.0, "n": 20}


class FakeClient:
    def __init__(self, *x, **k): pass
    def patient(self, stop=None, room=0): c = FakeClient(); c.waits = True; return c
    def book(self, n):
        booked.append(n)
        if n > STATE.get("room", 99) and not getattr(self, "waits", False): raise TR.RateLimited("too many requests: try again in 8 minutes")
    def items(self, q, lg, n=20):
        queries.append(("items", q))
        return 30, [({"amount": 9, "currency": "divine"}, f"d{i}", [TR.mod_line({"description": l}) for l in DEAR[i]])
                    for i in range(STATE["n"])]
    def listings(self, q, lg, n=20):
        queries.append(("listings", q))
        if len([1 for k, _q in queries if k == "listings"]) > STATE.get("answers", 99): raise TR.RateLimited("too many requests: try again in 8 minutes")
        rar = q["query"]["filters"]["type_filters"]["filters"]["rarity"]["option"]
        if rar == "magic":
            return STATE["as_is"], [({"amount": 50, "currency": "exalted"}, f"m{i}") for i in range(STATE["as_is"])]
        both = len(q["query"]["stats"][0]["filters"]) == 4                                          # the finish with two more stats
        return 12, [({"amount": STATE["both"] if both and "both" in STATE else STATE["sell"], "currency": STATE.get("coin", "divine")}, f"s{i}") for i in range(STATE.get("few", 6) if both else 6)]


booked = []
TEXTS = ["# to maximum Life", "#% to Fire Resistance", "#% increased Armour and Evasion", "#% to Cold Resistance",
         "#% to Lightning Resistance", "#% to Chaos Resistance", "# to Armour", "# to Evasion Rating"]
m.TR.TradeClient = FakeClient
m.TR.load_stats = lambda path, fetch=True: {"entries": [{"id": f"explicit.s{i}", "text": t, "type": "explicit"}
                                                        for i, t in enumerate(TEXTS)]}
m.threading.Thread = SyncThread
m.AX.fetch_leagues = lambda: []
a.after = lambda ms, f=None, *x: f(*x) if f else None
a.vars["orb_prices"].set(json.dumps({"exalted orb": 0.004, "chaos orb": 0.02}))
a.vars["chaos_per_div"].set("50"); a.vars["ex_per_chaos"].set("5")
a._ap_start(helm)
out = a.ap_last
check(out and not out["error"] and [(len(f["add"]), bool(f.get("any"))) for f in out["finishes"]].count((1, False)) == 2 and len(out["finishes"]) == 3, (out or {}).get("error"))
check([f.family for f, n in out["counts"]][:2] in (["LocalArmourAndEvasion", "ColdResistance"],
                                                    ["ColdResistance", "LocalArmourAndEvasion"]), out["counts"])
fin = next(f for f in out["finishes"] if len(f["add"]) == 2)
check(fin["sell"] == 4.0 and fin["sellers"] == 6, fin)
check(fin["verdict"][0] == "worth", ("sells 4 > bad run 2", fin["verdict"]))
check(abs(out["as_is"]["low"] - 0.2) < 1e-9 and out["as_is"]["sellers"] == 5, out["as_is"])
check(calls[0]["start_repeat"] is True and abs(calls[0]["base_price"] - 0.2) < 1e-9 and calls[0]["start"] is not None,
      ("a dead end buys another item like yours at its market price", calls[0]))
kinds = [k for k, q in queries]
check(kinds.count("items") == 1 and kinds.count("listings") == 5, ("1 reading + as-is, on every base of its kind and on its own + 3 finishes", kinds))
dear = next(q for k, q in queries if k == "items")
check(dear["sort"] == {"price": "desc"} and dear["query"]["filters"]["type_filters"]["filters"]["category"] == {"option": "armour.helmet"} and "type" not in dear["query"] and
      dear["query"]["filters"]["type_filters"]["filters"]["rarity"]["option"] == "rare", dear)
check(len(dear["query"]["stats"][0]["filters"]) == 2, "the reading searches your 2 stats")
# the first finish isn't worth it and the second one is: the big answer is the second one
costs = [FakeRes(9.0, 12.0), FakeRes(1.0, 2.0), FakeRes(9.0, 12.0)]; was = m.GD.best_routes
m.GD.best_routes = lambda *x, **k: {"cheapest": costs.pop(0)}
a._ap_start(helm); m.GD.best_routes = was
check([f["verdict"][0] for f in a.ap_last["finishes"]] == ["worth", "no", "no"], [f["verdict"] for f in a.ap_last["finishes"]])
# items like yours can't be priced: their value stays unknown, never 0
calls.clear(); queries.clear()
STATE["as_is"] = 1
a._ap_start(helm)
fin = a.ap_last["finishes"][0]
check(calls[0].get("start_repeat") in (None, False) and fin["unknown"] == ["your item"] and
      fin["verdict"][0] == "unknown", (calls[0], fin["verdict"]))
STATE["sell"] = 0.5
a._ap_start(helm)
check(a.ap_last["finishes"][0]["verdict"][0] == "no", ("sells below even the currency: not worth it",
                                                       a.ap_last["finishes"][0]["verdict"]))
STATE.update(as_is=5, sell=4.0, n=3)
a._ap_start(helm)
check(a.ap_last["error"].startswith("Unknown: only 3 items like yours") and not a.ap_last["finishes"], a.ap_last["error"])
STATE["n"] = 20
# a full rare: priced as it is, no market reading and no planner
full_txt = helm.replace("Rarity: Magic", "Rarity: Rare").replace("Gladiatorial Helm\n", "Doom Crown\nGladiatorial Helm\n")
fi = AX.analyze_item(full_txt, a.affixes, a.pool, a.extra)
calls.clear(); queries.clear()
orig_job = m.App._ap_job
m.App._ap_job = lambda self, info, text: dict(orig_job(self, info, text), room={"prefix": 0, "suffix": 0})
a._ap_start(full_txt)
m.App._ap_job = orig_job
check(not calls and [k for k, q in queries] == ["listings"] and a.ap_last["as_is"] and
      "nothing to add" in a.ap_last["error"], (calls, [k for k, q in queries], a.ap_last["error"]))
# ...but not when the site can't search for one of its stats: what one without it costs isn't its price
fire_, TEXTS[1] = TEXTS[1], "# to something else"; queries.clear(); m.App._ap_job = lambda self, info, text: dict(orig_job(self, info, text), room={"prefix": 0, "suffix": 0})
a._ap_start(full_txt); m.App._ap_job = orig_job; TEXTS[1] = fire_
check(not queries and not a.ap_last["as_is"] and "can't search for" in a.ap_last["error"] and "Fire Resistance" in a.ap_last["error"], (len(queries), a.ap_last["as_is"], a.ap_last["error"]))
# the trade site allows 30 questions in ten minutes: without room for all of an appraisal nothing is asked, and what wasn't asked is never "nobody sells it" or "not worth it"
texts, plain = [], m.tk.Label
m.tk.Label = lambda *x, **k: (texts.append(str(k.get("text"))), plain(*x, **k))[1]
def appraise(**state): was = dict(STATE); STATE.update(state); queries.clear(); booked.clear(); texts.clear(); a._ap_start(helm); STATE.clear(); STATE.update(was); return a.ap_last, " | ".join(texts)
out, said = appraise(room=5); check(booked == [9] and not queries and "busy" in out["error"] and "Sell it as it is: unknown (not asked)" in said and "nobody" not in said, (booked, len(queries), out["error"], said))
out, said = appraise(as_is=0); check("unknown (nobody sells one like it)" in said, said)
out, said = appraise(answers=3, sell=4.0); check(len(out["finishes"]) == 1 and out["finishes"][0]["verdict"][0] == "worth" and "Not every way to finish it was checked" in said and "busy" in said, said)
out, said = appraise(answers=3, sell=0.5); check(out["finishes"][0]["verdict"][0] == "no" and "Not every way to finish it was checked" in said and "pays more" in said, (out["finishes"][0]["verdict"], said))
out, said = appraise(sell=0.5, both=60, few=2); check([f["verdict"][0] for f in out["finishes"]] == ["unknown", "no", "no"] and "Sell it as it is" in said, ([f["verdict"] for f in out["finishes"]], said))
line = a._sc_market({"market": out})[0]; check(line.startswith("Unknown: only 2 sellers"), ("the scanner says so, too", line))
# sells for no more than yours does now: no crafting is worked out for it, and it says so
calls.clear(); out, said = appraise(sell=0.1); check(not calls and all(f["verdict"] == ("no", "it sells for no more than yours does now") for f in out["finishes"]) and "HOW TO DO IT" not in said, (len(calls), [f["verdict"] for f in out["finishes"]]))
out, said = appraise(coin="some-new-orb"); check("have no price that can be read" in said and "nobody sells" not in said, ("six for sale in an orb without a rate", said))
turn_ = a.__dict__.get("_league_turn", 0); before_ = a.ap_last; real_book = FakeClient.book if hasattr(FakeClient, "book") else None
job0_ = a._ap_plan(AX.analyze_item(helm, a.affixes, a.pool, a.extra), helm)[1]; same_ = a._same_league(); a._league_turn = turn_ + 1; a.ap_busy = True; a._ap_work(job0_, dict(a._g_prices()), None, None, same_)
check(a.ap_last is before_ and not a.ap_busy and "another league" in a.ap_status.config.call_args_list[-1][1]["text"], ("he went to another league meanwhile: nothing of the one before is shown", a.ap_status.config.call_args_list[-1]))
done_ = []; STATE["room"] = 5; job_ = a._ap_plan(AX.analyze_item(helm, a.affixes, a.pool, a.extra), helm)[1]; queries.clear(); a._ap_work(job_, dict(a._g_prices()), done_.append, lambda t: None); STATE.pop("room")
check(len(done_) == 1 and not done_[0]["error"] and len(done_[0]["finishes"]) == 2, ("three in a row need 27 questions and 26 fit in ten minutes: the scanner's third one waits, it isn't refused", done_[0]["error"]))
out, said = appraise(answers=2); check(not out["finishes"] and "Sell it as it is: ≈" in said, said); m.tk.Label = plain
# a list stat at a low tier isn't built on; no prices loaded: nothing is asked
weak = helm.replace("(Tier: 1)", "(Tier: 6)")
queries.clear()
a.vars["orb_prices"].set("{}")
loads, load_ = [], a._g_load_prices
a._g_load_prices = lambda then=None: (loads.append(1), then("no answer"))
a._ap_start(helm)
check(loads == [1] and not queries and not a.ap_busy and "no answer" in a.ap_status.config.call_args_list[-1][1]["text"], "no prices yet: it gets them itself, and says so when that fails")
a._g_load_prices = lambda then=None: (a.vars["orb_prices"].set(json.dumps({"exalted orb": 0.004})), then(""))
a._ap_start(helm); check(queries and a.ap_last["finishes"], "with the prices there it goes on by itself")
a._g_load_prices = load_
a.vars["orb_prices"].set(json.dumps({"exalted orb": 0.004}))
# open in the Craft planner: your item, its stats and the finish
a._ap_start(helm)
a._ap_to_planner(a.ap_last, next(i for i, f in enumerate(a.ap_last["finishes"]) if len(f["add"]) == 2))
rows = json.loads(a.vars["g_targets"].get())
check(a.vars["g_start"].get() == "item" and a.vars["g_item_text"].get() == helm and len(rows) == 4 and
      a.vars["g_base"].get() == "Gladiatorial Helm" and {r["family"] for r in rows} >=
      {"IncreasedLife", "FireResistance"}, rows)
check([r["floor"] for r in rows] == [1, 1, 2, 2], "your stats at their tier, the extras T2 or better")
a._ap_start("")
check("No item on the clipboard" in a.ap_status.config.call_args_list[-1][1]["text"], "empty clipboard")

# ---- the owner's amulet (27 Dec 2026): fractured Spirit and +3 Trap Skills, and hardly anybody sells one like it
B_ = "Bloodstone Amulet"
af_ = PC.families(a.pool.data["Amulets"][B_], a.extra.names); nm_ = lambda f: a.extra.names[f.tiers[0][0]]
SP_, TR_ = (next(f for f in af_ if w in nm_(f)[1]) for w in ("to Spirit", "Trap Skills"))
amulet = item("Amulets", B_, "Rare", [f"{{ Fractured Prefix Modifier \"{nm_(SP_)[0]}\" (Tier: 1) }}", "+49(47-50) to Spirit (fractured)",
                                      f"{{ Suffix Modifier \"{nm_(TR_)[0]}\" (Tier: 1) — Gem }}", "+3 to Level of all Trap Skills", "--------", "Fractured Item"])
AT = ["# to Spirit", "# to Level of all Trap Skills", "# to maximum Life", "# to maximum Energy Shield", "#% to all Elemental Resistances", "#% increased maximum Energy Shield"]
m.TR.load_stats = lambda path, fetch=True: {"entries": [{"id": f"{k}.a{i}", "text": t, "type": k} for k in ("explicit", "fractured") for i, t in enumerate(AT)]}
asked = lambda q: {f["id"].split(".")[1] for g in q["query"]["stats"] for f in g["filters"] if not f["id"].startswith("pseudo")}
import urllib.parse; m.urllib_unquote = urllib.parse.unquote
SELL = {"a2": 9.0, "a3": 7.0, "a4": 6.0}                                   # with life, energy shield, resistances


class Market:
    """few(q): how many there are of it"""
    def __init__(self, few): self.few, self.log, self.left = few, [], 99
    def book(self, n): pass
    @property
    def brake(self): return self
    def clock(self): return 0
    def free(self, now): return self.left
    def items(self, q, lg, n=20):
        self.log.append(q); k = self.few(q)
        mods = ["+49 to Spirit", "+3 to Level of all Trap Skills", "+150 to maximum Life", "+80 to maximum Energy Shield", "+20% to all Elemental Resistances"]
        return k, [({"amount": 9, "currency": "divine"}, f"d{i}", [TR.mod_line({"description": l}) for l in mods]) for i in range(min(k, 20))]
    def listings(self, q, lg, n=10):
        self.log.append(q); self.left -= 2
        k, more = self.few(q), asked(q) - {"a0", "a1"}
        price_ = max([SELL.get(x, 1.0) for x in more], default=2.0) + (3 if len(more) > 1 else 0)
        return k, [({"amount": price_, "currency": "divine"}, f"s{i}") for i in range(min(k, 6))]


def amu(few, left=99):
    a._g_trade = Market(few); a._g_trade.left = left; texts.clear(); m.tk.Label = lambda *x, **k: (texts.append(str(k.get("text"))), plain(*x, **k))[1]
    a._ap_start(amulet); m.tk.Label = plain
    return a.ap_last, " | ".join(texts), a._g_trade.log


FRONE, EMPT = m.TR.FRACTURES, set(m.TR.EMPTY.values())
stat_ids = lambda q: [f["id"] for g in q["query"]["stats"] for f in g["filters"]]
num_ = lambda q, sid: next((f["value"] for g in q["query"]["stats"] for f in g["filters"] if f["id"] == sid), None)
out, said, log = amu(lambda q: 20)
check(not out["error"] and out["scope"] == {} and len(out["job"]["keep"]) == 2, (out["error"], out["scope"]))
for q in log:                                                  # the owner: a fractured stat only counts as a fractured one, one fracture and no more, any amulet, no quality
    check(stat_ids(q)[:2] == ["fractured.a0", "explicit.a1"] and num_(q, FRONE) == {"min": 1, "max": 1} and q["query"]["filters"]["type_filters"]["filters"]["quality"] == {"max": 0} and
          ("type" in q["query"] or q["query"]["filters"]["type_filters"]["filters"]["category"] == {"option": "accessory.amulet"}) and q["query"]["filters"]["misc_filters"]["filters"]["mirrored"] == {"option": "false"}, q)
check(not EMPT & set(stat_ids(log[0])) and num_(log[1], m.TR.EMPTY["prefix"]) == num_(log[1], m.TR.EMPTY["suffix"]) == {"min": 2} and out["open"] and [("type" in q["query"]) for q in log[:4]] == [False, False, False, True],
      ("the good ones, then ones as clean as this one, then full ones, then its own base", [stat_ids(q) for q in log[:4]]))
check("as many open slots as yours" in said and "On its own base (Bloodstone Amulet):" in said and json.dumps(log[1]["query"]["stats"][0]["filters"][2]["id"])[1:-1] in m.urllib_unquote(out["as_is_url"]), ("the link shows the same search", out["as_is_url"]))
one_ = next(f for f in out["finishes"] if f.get("any")); fill_ = next(f for f in out["finishes"] if f.get("fill"))
check({f.family for f in one_["add"]} == {f.family for f in af_ if nm_(f)[1].split(" ", 1)[-1] in ("to maximum Life", "to maximum Energy Shield") and "/" not in nm_(f)[1]} and one_["sell"] == 7.0,
      ("any one of life and energy shield, at the price of the lower one", [f.family for f in one_["add"]], one_["sell"]))
check("Any one of: maximum Life, maximum Energy Shield" in said and "Fill the open slots and see what lands" in said, said)
check({f.family for f, _s in fill_["hits"]} >= {f.family for f in one_["add"]} and 0 < fill_["fill"]["p"] < 1 and fill_["fill"]["slots"] in (2, 4) and fill_["verdict"][0] in ("gamble", "worth"), fill_["fill"])
a._ap_steps(out, out["finishes"].index(fill_))
# hardly any fractured one is finished: a normal one says the least it brings
out, said, log = amu(lambda q: 0 if "fractured.a0" in stat_ids(q) and asked(q) & set(SELL) else 20)
check(any("fractured.a0" not in stat_ids(q) for q in log) and all(f["verdict"][0] not in ("worth", "no") for f in out["finishes"]) and "without your fractured Spirit" in said, ([f["verdict"] for f in out["finishes"]], said))
# hardly any with both: fractured Spirit alone, and it says that yours should bring more
out, said, log = amu(lambda q: 20 if not {"a0", "a1"} <= asked(q) else 1)
check(out["scope"] == {"only": 0} and out["missing"] == ["Level of all Trap Skills"] and "without your Level of all Trap Skills" in said and not any(f["verdict"][0] in ("worth", "no") for f in out["finishes"]), (out["scope"], out["missing"], said))
# only full ones for sale: said, because a clean one brings more
out, said, log = amu(lambda q: 1 if EMPT & set(stat_ids(q)) else 20); check(not out.get("open") and "With less to take off, yours should bring more" in said, said)
# one clean one for sale, at a high price (a real one, 27 Dec 2026: 16 Divine, full ones 12 Exalted): it's named, and nothing that ends the open slots for less is advised


class OneClean(Market):
    dear = 40
    def listings(self, q, lg, n=10):
        k, rows = super().listings(q, lg, n)
        return (1, [({"amount": self.dear, "currency": "divine"}, "c0")]) if EMPT & set(stat_ids(q)) else (k, rows)


market_ = Market; Market = OneClean; out, said, log = amu(lambda q: 20)
check(out["clean"] == {"low": 40.0, "sellers": 1} and not out["open"] and out["as_is"]["low"] == 2.0, (out.get("clean"), out["as_is"]))
check({f["verdict"][0] for f in out["finishes"]} <= {"unknown", "no"} and "Sell it as it is" in said and "Try a few orbs" not in said, [f["verdict"] for f in out["finishes"]])
check("Only 1 with as many open slots as yours is for sale, for " in said and "start near that price" in said and any(x in m.urllib_unquote(out["as_is_url"]) for x in EMPT), said)
OneClean.dear = 3; out, said, log = amu(lambda q: 20)
check({f["verdict"][0] for f in out["finishes"]} & {"worth", "gamble"}, ("a clean one for little changes nothing", [f["verdict"] for f in out["finishes"]])); Market = market_


class DearBase(Market):
    def listings(self, q, lg, n=10):
        k, rows = super().listings(q, lg, n)
        return k, [(dict(p, amount=40), w) for p, w in rows] if "type" in q["query"] else rows


Market = DearBase; out, said, log = amu(lambda q: 20); Market = market_
check(out["on_base"]["low"] == 40 and {f["verdict"][0] for f in out["finishes"]} <= {"unknown", "no"} and "On its own base it sells for more" in said, ("its own base sells for far more than any other", [f["verdict"] for f in out["finishes"]], said))
check(AP.ask_first(("worth", "x"), 5.0, 6.0, "why")[0] == "unknown" and AP.ask_first(("worth", "x"), 7.0, 6.0, "why") == ("worth", "x") and AP.ask_first(("no", "x"), 5.0, 6.0, "why") == ("no", "x") and AP.ask_first(("gamble", "x"), 5.0, None, "why") == ("gamble", "x"), "ask_first")
out, said, log = amu(lambda q: 1)
check(not out["finishes"] and "Don't spend anything on it yet" in said and "Put it up at a high price" in said and "too few to learn" in said, (len(log), said))
# after Chaos Orbs an item is usually full: the weak stats count as room, because crafting can swap them out
def full_of(n):
    """the amulet with n weak suffixes and prefixes"""
    weak_ = [f for f in af_ if f not in (SP_, TR_) and "/" not in nm_(f)[1] and len(f.tiers) > 4][:40]
    pre, suf = ([f for f in weak_ if f.side == k and f.family not in ("IncreasedLife", "IncreasedEnergyShield")] for k in ("prefix", "suffix"))
    out_ = []
    for f in (pre[0], pre[1], suf[0], suf[1])[:n]:
        nm5, tx5 = a.extra.names[f.tiers[4][0]][:2]
        out_ += [f"{{ {f.side.capitalize()} Modifier \"{nm5}\" (Tier: 5) }}", re_.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", r"\1", tx5)]
    return amulet.replace("--------\nFractured Item", "\n".join(out_) + "\n--------\nFractured Item")


import re as re_
amulet6 = full_of(4); i6 = AX.analyze_item(amulet6, a.affixes, a.pool, a.extra)
check(len(i6["mods"]) == 6 and sum(AP.rare_room(i6).values()) == 0 and AP.weak(i6, {(SP_.side, SP_.family), (TR_.side, TR_.family)}) == {"prefix": 2, "suffix": 2}, (len(i6["mods"]), AP.rare_room(i6)))
check("swap out its 4 weaker stats" in AP.hint(i6)["text"], AP.hint(i6))
save_ = amulet; amulet = amulet6; out, said, log = amu(lambda q: 20); amulet = save_
check(not out["error"] and len(out["finishes"]) >= 5 and "Craft it, then sell it" in said, (out["error"], said))
# right under the headline, every time: it's advice, not a promise (the owner, 27 Dec 2026). The part about losing it only where something is spent
check("Craft it, then sell it | A suggestion, not a promise: " in said and "Only spend what you can afford to lose." in said, said)
none_ = amu(lambda q: 0)[1]; check("A suggestion, not a promise: " in none_ and "afford to lose" not in none_, none_)
check("Yours has 4 weak stats that a crafter has to take off first" in said, said)
# the button after a hit: on an item it can appraise, never on a waystone or after a stop
v_ = a.views["chaos"]; seen_ = lambda: v_["now_btn"].method_calls[-1][0]
a._set_item(amulet, kind="chaos"); a._set_status("MATCH FOUND", m.ACCENT, "", kind="chaos"); check(seen_() == "grid", seen_())
a._set_status("STOPPED", m.ACCENT, "", kind="chaos"); check(seen_() == "grid_remove", "a stop")
a._set_item("Item Class: Waystones\nRarity: Rare\nX\nWaystone (Tier 15)\n", kind="chaos"); a._set_status("MATCH FOUND", m.ACCENT, "", kind="chaos"); check(seen_() == "grid_remove", "a waystone")
# the trade site has room for one more price only: it stops there and says so
out, said, log = amu(lambda q: 20, left=6)
check(len(out["finishes"]) < 5 and "Not every way to finish it was checked" in said and "no room for more questions" in said, said)
# to the planner: any one of them, not all
i_ = next(i for i, f in enumerate(amu(lambda q: 20)[0]["finishes"]) if f.get("any")); a.vars["g_any_need"].set(3); a._ap_to_planner(a.ap_last, i_)
rows = json.loads(a.vars["g_targets"].get()); check([r["group"] for r in rows] == ["Must have"] * 2 + ["Any of"] * 2 and int(a.vars["g_any_need"].get()) == 1, rows)
# --- found by the check before 0.26.0 ---
misc_ = lambda q: q["query"]["filters"]["misc_filters"]["filters"]
qual_ = lambda q: q["query"]["filters"]["type_filters"]["filters"].get("quality")
# the first Appraise after the install loads the prices itself: it goes by the rates that came with them, not by the ones from before
real_load, before_ = a._g_load_prices, {k: a.vars[k].get() for k in ("orb_prices", "chaos_per_div", "ex_per_chaos")}
a.vars["orb_prices"].set("{}"); a.vars["chaos_per_div"].set("11.9"); a.vars["ex_per_chaos"].set("33.4")


def load_(then=None): a.vars["orb_prices"].set(before_["orb_prices"] or json.dumps({"exalted orb": .004})); a.vars["chaos_per_div"].set("50"); a.vars["ex_per_chaos"].set("5"); then("")


a._g_load_prices = load_; out, said, log = amu(lambda q: 20); a._g_load_prices = real_load
check((out["job"]["cpd"], out["job"]["epc"]) == (50.0, 5.0), ("the rates that were just loaded", out["job"]["cpd"], out["job"]["epc"]))
for k, v in before_.items(): a.vars[k].set(v)
# mirrored and sanctified ones can't be crafted either
save_ = amulet
for mark_ in ("Mirrored", "Sanctified", "Corrupted"):
    a._g_trade = Market(lambda q: 20); a.ap_last = None; a._ap_start(save_ + "\n--------\n" + mark_ + "\n")
    check(not a._g_trade.log and a.ap_last is None and "can't be crafted" in str([c for c in a.ap_hint.method_calls][-1]), (mark_, len(a._g_trade.log)))
# a second fracture on a stat nobody wants counts, too, and it's said
sf_ = next(f for f in af_ if f.side == "suffix" and nm_(f)[1].endswith("to Strength")); nm5, tx5 = a.extra.names[sf_.tiers[-1][0]][:2]
amulet = save_.replace("--------\nFractured Item", f"{{ Fractured Suffix Modifier \"{nm5}\" (Tier: {len(sf_.tiers)}) }}\n" + re_.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", r"\1", tx5) + "\n--------\nFractured Item")
out, said, log = amu(lambda q: 20)
check(out["dead"] == 1 and all(num_(q, FRONE) == {"min": 2, "max": 2} for q in log if "fractured.a0" in stat_ids(q)) and "nobody looks for" in said, (out.get("dead"), [num_(q, FRONE) for q in log], said))
# with quality on it: held against those with and without, never only against those with (36 instead of 1,206 on the site, 27 Dec 2026)
amulet = save_.replace("--------\n", "--------\nQuality (Defence Modifiers): +20% (augmented)\n--------\n", 1); out, said, log = amu(lambda q: 20)
check(log and all(qual_(q) is None for q in log), [qual_(q) for q in log]); amulet = save_


# a search the site refuses says nothing about the market
class Refuses(Market):
    def items(self, *x, **k): raise m.TR.TooComplex()
    def listings(self, *x, **k): raise m.TR.TooComplex()


Market = Refuses; out, said, log = amu(lambda q: 20); Market = market_
check("nobody sells" not in said and m.TR.SMALL in said and "These prices are of items" not in said and not out["finishes"], said)
# no profit in green beside "Unknown"
Market = OneClean; OneClean.dear = 8; out, said, log = amu(lambda q: 20); Market = market_
gains_ = re_.findall(r"\| (\+[\d.]+ (?:div|ex))\b", said); good_ = [f for f in out["finishes"] if f["verdict"][0] in ("worth", "gamble")]
check(len(gains_) == len(good_) < len(out["finishes"]) and all(f["sell"] > 8 for f in good_), (gains_, [(f["sell"], f["verdict"]) for f in out["finishes"]]))
check(AP.odds(0) == AP.odds(.001) == "less than 1 in 100", "none of 300 plays worked: that isn't 1 in 1000 (0.0%)")
check([AP.odds(p) for p in (.07, .2, .3, .4, .67, 1)] == ["1 in 14 (7%)", "1 in 5 (20%)", "30%", "40%", "67%", "100%"], [AP.odds(p) for p in (.07, .2, .3, .4, .67, 1)])
# Essence of the Breach and catalysts: +3 at 34% quality or more is +4 (every +4 amulet on the site had the fractured "+20% to Maximum Quality", 27 Dec 2026). Held against +4 ones, and
# that fracture isn't one "nobody looks for"
known_, load_before = None, m.TR.load_stats
m.TR.load_stats = lambda *x, **k: (lambda d: {"entries": d["entries"] + [{"id": f"{k_}.q20", "text": "#% to Maximum Quality", "type": k_} for k_ in ("explicit", "fractured")]})(load_before(*x, **k))
MAXQ = '{ Fractured Prefix Modifier "Breachlord\'s" (Tier: 1) — Quality }\n+20% to Maximum Quality (fractured)\n'
plus4 = save_.replace("+3 to Level", "+4 to Level").replace("--------\n", "--------\nQuality (Caster Modifiers): +35% (augmented)\n--------\n", 1).replace("--------\nFractured Item", MAXQ + "--------\nFractured Item")
amulet = plus4; out, said, log = amu(lambda q: 20)
check(log and all(num_(q, "explicit.a1") == {"min": 4} for q in log), ("+4 against +4", [num_(q, "explicit.a1") for q in log]))
check(all("fractured.q20" in stat_ids(q) and num_(q, FRONE) == {"min": 2, "max": 2} and qual_(q) is None for q in log), [stat_ids(q) for q in log][:2])
check(out["dead"] == 0 and "nobody looks for" not in said and "maximum quality, too" in said, (out["dead"], said))
amulet = plus4.replace("+4 to Level", "+3 to Level").replace("+35%", "+20%"); out, said, log = amu(lambda q: 20)
check(all(num_(q, "explicit.a1") == {"min": 3} and "fractured.q20" in stat_ids(q) for q in log), "not boosted that far yet: +3, but it can become +4")
amulet = save_; out, said, log = amu(lambda q: 20); check(all("fractured.q20" not in stat_ids(q) and num_(q, "explicit.a1") == {"min": 3} for q in log) and "maximum quality, too" not in said, "an ordinary one is asked for as before")
m.TR.load_stats = load_before
# --- "Make it +4" (poe2_plus_four): on a +3 Spell amulet it comes with its cost, its price and its steps ---
P4 = m.P4; m.TR.load_stats = lambda *x, **k: (lambda d: {"entries": d["entries"] + [{"id": f"{k_}.q20", "text": "#% to Maximum Quality", "type": k_} for k_ in ("explicit", "fractured")]
                                              + [{"id": f"{k_}.sp", "text": "# to Level of all Spell Skills", "type": k_} for k_ in ("explicit", "fractured")]})(load_before(*x, **k))
before4 = a.vars["orb_prices"].get(); a.vars["orb_prices"].set(json.dumps(dict(json.loads(before4 or "{}"), **{"sibilant catalyst": .1, "essence of the breach": .14, "omen of sinistral crystallisation": .17,
                                                                                                        "omen of sinistral exaltation": .05, "exalted orb": .003})))
fourth = next(f for f in af_ if nm_(f)[1].endswith("to Level of all Spell Skills"))
spell3 = re_.sub(r'\{ Suffix Modifier "[^"]*" \(Tier: 1\)[^}]*\}\n\+3 to Level of all Trap Skills', f'{{ Suffix Modifier "{nm_(fourth)[0]}" (Tier: 1) }}\n+3 to Level of all Spell Skills', save_)
check("Spell Skills" in spell3, spell3)


class Four(Market):
    """a +4 one brings `dear`, everything else what it did"""
    dear, few4 = 12, 6
    def listings(self, q, lg, n=10):
        k, rows = super().listings(q, lg, n)
        return (self.few4, [({"amount": self.dear, "currency": "divine"}, f"f{i}") for i in range(self.few4)]) if num_(q, "explicit.sp") == {"min": 4} else (k, rows)


sells_ = dict(SELL); SELL.clear()                                    # nothing else pays here
Market = Four; amulet = spell3; out, said, log = amu(lambda q: 20)
way = next((f for f in out["finishes"] if f.get("plus4")), None)
check(way and way["verdict"][0] == "worth" and abs(way["cost"] - (way["value"] + .053 + .31 + 3.4)) < 1e-6 and way["sell"] == 12 and way["sellers"] == 6, way)
q4 = next(q for q in log if num_(q, "explicit.sp") == {"min": 4})
check("fractured.a0" in stat_ids(q4) and "fractured.q20" in stat_ids(q4) and num_(q4, FRONE) == {"min": 2, "max": 2} and "quality" not in q4["query"]["filters"]["type_filters"]["filters"], q4)
check("Make it +4 to Level of all Spell Skills" in said and "Make it +4, then sell it" in said and "Sibilant Catalyst" in said and "Omen of Sinistral Crystallisation" in said and "isn't confirmed" in said, said)
Four.dear = 4; out, said, log = amu(lambda q: 20); way = next(f for f in out["finishes"] if f.get("plus4")); check(way["verdict"][0] == "no" and "Make it +4, then" not in said, ("costs more than it brings", way["verdict"]))
Four.dear = 5; out, said, log = amu(lambda q: 20); way = next(f for f in out["finishes"] if f.get("plus4")); check(way["verdict"][0] == "gamble" and "little is left over" in way["verdict"][1], way["verdict"])
Four.dear, Four.few4 = 12, 1; out, said, log = amu(lambda q: 20); way = next(f for f in out["finishes"] if f.get("plus4")); check(way["verdict"][0] == "unknown", way["verdict"]); Four.few4 = 6
# its own price came from amulets without its best stat: yours may sell for more, so it's no sure thing
out, said, log = amu(lambda q: 20 if num_(q, "explicit.sp") is None else 0); way = next(f for f in out["finishes"] if f.get("plus4"))
check(out["missing"] and way["verdict"][0] != "worth" and "without your" in way["verdict"][1] and "Sell it now, or make it +4" in said, (out["missing"], way["verdict"], said))


class FourClean(Four):
    """few like it, and the only clean one is dear"""
    def listings(self, q, lg, n=10):
        k, rows = super().listings(q, lg, n)
        return (1, [({"amount": 16, "currency": "divine"}, "c0")]) if EMPT & set(stat_ids(q)) else (k, rows)
    def items(self, q, lg, n=20): return 3, super().items(q, lg, n)[1][:3]


Market = FourClean; out, said, log = amu(lambda q: 4); way = next(f for f in out["finishes"] if f.get("plus4")); Market = Four
check(out["clean"] and out["error"] and way["verdict"][0] == "unknown" and "clean one" in way["verdict"][1], ("a clean one asks more than +4 brings, also when the rest isn't asked", out["clean"], out["error"], way["verdict"]))
# no room for the question: said, not left out
out, said, log = amu(lambda q: 20, left=9); check(any(f.get("plus4") for f in out["finishes"]) or "making it +4 wasn't checked" in said, said)
out, said, log = amu(lambda q: 20, left=3); check(not any(f.get("plus4") for f in out["finishes"]) and "making it +4 wasn't checked" in said, said)
check(any(n_ == "Sibilant Catalyst" for n_, _k in way["uses"]), "old catalyst prices are said like those of the orbs")
# nothing else to learn from the market: this way is there all the same
out, said, log = amu(lambda q: 1 if "explicit.sp" in stat_ids(q) else 0); check(any(f.get("plus4") for f in out["finishes"]) and "Make it +4 to Level" in said, (out["error"], said))
# none on a Trap amulet: no catalyst fits
amulet = save_; out, said, log = amu(lambda q: 20); check(not any(f.get("plus4") for f in out["finishes"]) and "Make it +4" not in said, said)
# a missing catalyst price: unknown, never cheap
a.vars["orb_prices"].set(json.dumps({k: v for k, v in json.loads(a.vars["orb_prices"].get()).items() if k != "sibilant catalyst"})); amulet = spell3; out, said, log = amu(lambda q: 20)
way = next(f for f in out["finishes"] if f.get("plus4")); check(way["verdict"][0] == "unknown" and way["cost"] is None and "Sibilant Catalyst" in way["verdict"][1], way)
Four.dear = .9; out, said, log = amu(lambda q: 20); way = next(f for f in out["finishes"] if f.get("plus4")); check(way["verdict"][0] == "no", ("less than it sells for now: no, whatever the catalysts cost", way["verdict"])); Four.dear = 12
# the Stash scanner asks the same questions: +4 against +4, its fractures, its quality
amulet = spell3.replace("+3 to Level", "+4 to Level").replace("--------\n", "--------\nQuality (Caster Modifiers): +35% (augmented)\n--------\n", 1).replace("--------\nFractured Item", MAXQ + "--------\nFractured Item")
info_ = AX.analyze_item(amulet, a.affixes, a.pool, a.extra); a._g_trade = sc_ = Market(lambda q: 20); sc_.patient = lambda *x, **k: sc_; got_ = []
a._ap_work(a._ap_plan(info_, amulet)[1], json.loads(a.vars["orb_prices"].get()), show=got_.append)
check(sc_.log and all(num_(q, "explicit.sp") == {"min": 4} and "fractured.q20" in stat_ids(q) and num_(q, FRONE) == {"min": 2, "max": 2} and qual_(q) is None for q in sc_.log), [(num_(q, "explicit.sp"), num_(q, FRONE), qual_(q)) for q in sc_.log])
SELL.update(sells_); Market, amulet, m.TR.load_stats = market_, save_, load_before; a.vars["orb_prices"].set(before4)
a.__dict__.pop("_g_trade", None); m.GD.guide = real_guide
(m.GD.best_routes, m.TR.TradeClient, m.TR.load_stats, m.threading.Thread, m.AX.fetch_leagues) = orig
# a real route on it, with the real planner and its real steps (orb prices made up)
info_ = AX.analyze_item(amulet, a.affixes, a.pool, a.extra); job_ = a._ap_plan(info_, amulet)[1]
life_, es_ = (next(f for f in af_ if nm_(f)[1].endswith(") " + w)) for w in ("to maximum Life", "to maximum Energy Shield"))
p_ = lambda n: {"Exalted Orb": .03, "Greater Exalted Orb": .05, "Perfect Exalted Orb": .4, "Chaos Orb": .08, "Greater Chaos Orb": .1, "Perfect Chaos Orb": .5, "Orb of Annulment": .3}.get(n, .15 if n.startswith("Omen") else None)
two_ = [dict(add=ad, sell=7.0, sellers=6, unknown=[], **k) for ad, k in (([life_], {}), ([life_, es_], {"any": True}))]
for f in two_: a._ap_craft(job_, f, p_, 2.0)
check(2 < two_[1]["cost"] < two_[0]["cost"] and two_[1]["bad"] < two_[0]["bad"], ("any one of two is cheaper than one of them", [(f["cost"], f["bad"]) for f in two_]))
# the cost counts more items like his: the page says how many, at what price, and what the chance is with only his
check(all(f["again"] == max(0, f["route"].per_item(m.GD.BASE) - 1) and (f.get("alone") is None) == (f["again"] < AP.MORE) for f in two_), [(f["again"], f.get("alone")) for f in two_])
check(AP.more_like_it({"again": 4.2, "value": 1.0, "alone": .19}, lambda x: f"{x:g} div") == "The cost counts about 4 more like yours at 1 div each: when one goes wrong, you buy another. With only yours, the chance is about 1 in 5 (19%).", AP.more_like_it({"again": 4.2, "value": 1.0, "alone": .19}, str))
check(AP.more_like_it({"again": .1, "value": 1.0}) == "" == AP.more_like_it({}) and "about one more like yours at 1 div:" in AP.more_like_it({"again": .8, "value": 1.0, "alone": .5}, lambda x: f"{x:g} div"), "hardly ever, one, many")
steps_ = AP.plain_steps(m.GD.guide(two_[1]["route"], B_, 82)); check(steps_ and all(w and h and "step " not in w and "white" not in w for w, h, _o in steps_), steps_)
print(ok, "checks passed")
