"""Items for sale that are half done (poe2_starts.py): reading a listing, what is asked, what it costs from there, and what never gets shown. The trade site is a stand-in, the prices are made up.
Usage: python tests/smoke_starts.py"""
import json, os, random, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
import poe2_affixes as AX, poe2_guide as GD, poe2_solver as SV, poe2_starts as ST, poe2_trade as TR
checks, t0 = 0, time.time()
def check(ok, what):
    global checks
    checks += 1
    if not ok:
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what); sys.exit(1)
A, PO, EX = AX.AffixData(), AX.ModPool(), AX.ModExtra(); A.learn(PO, EX); ESS = GD.load_essences()
PRICE = {"Orb of Transmutation": .05, "Greater Orb of Transmutation": 1, "Perfect Orb of Transmutation": 6, "Orb of Augmentation": .05, "Greater Orb of Augmentation": 1, "Perfect Orb of Augmentation": 8, "Regal Orb": .3,
         "Greater Regal Orb": 3, "Perfect Regal Orb": 20, "Orb of Alchemy": .5, "Exalted Orb": 1, "Greater Exalted Orb": 8, "Perfect Exalted Orb": 60, "Chaos Orb": 25, "Greater Chaos Orb": 40, "Orb of Annulment": 90, "Divine Orb": 380}
low = {k.lower(): v for k, v in PRICE.items()}
def price(name): return low.get(name.lower())                        # no essences and no omens: plain orbs, so that the sums stay quick
RATE = {"exalted": 1.0, "chaos": 25.0, "divine": 380.0}
to_price = lambda p: p["amount"] * RATE[p["currency"]] if p.get("currency") in RATE else None
def setup(cls, base, ilvl, *wants, need=None):
    pool = GD.Pool(PO.data[cls][base], ilvl, EX.desecrated_pool(cls, base), EX.names, EX.blood_pool(cls, base), PO.slots(cls, base)); ws = []
    for side, fam, tier in wants:
        ids = frozenset(m[1] for m in sorted((m for m in pool.base[side] if m[0] == fam), key=lambda m: -m[2])[:tier]); assert ids, (cls, fam)
        ws.append(GD.Want(side, fam, ids, fam, frozenset(g for m in pool.base[side] if m[1] in ids for g in m[4])))
    return GD.Goal([(need or len(ws), ws)]), pool

# ---- listings as the site sends them
def by(cls, base, side, fam, tier=1):
    """The id of a modifier by its tier (1: the best there is)."""
    return sorted((m for m in PO.data[cls][base][side] if m[0] == fam and m[3] > 0), key=lambda m: -m[2])[tier - 1]
n_ = [0]
def item(cls, base, mods, rarity="Rare", ilvl=82, cost=(1, "exalted"), who=None, **more):
    """mods: [(side, family, tier, domain)]. Two that give the same stat are one line there, with both of them in it; one with two stats stands on two lines."""
    lines = {}
    for side, fam, tier, *dom in mods:
        m, dom = by(cls, base, side, fam, tier), (dom or ["explicit"])[0]
        for text in EX.names[m[1]][1].split(" / "):
            words = ST.re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", r"\1", text)
            row = lines.setdefault((ST._plain(words), dom), {"description": words.replace("Resistance", "[Resistances|Resistance]"), "domain": dom, "mods": []})
            row["mods"].append({"name": EX.names[m[1]][0], "tier": side[0].upper() + str(tier), "level": m[2] if m[2] > 1 else None, "magnitudes": []})
    n_[0] += 1
    return {"id": f"id{n_[0]}", "item": {"rarity": rarity, "name": "" if rarity == "Magic" else "Doom Loop", "baseType": base, "typeLine": base, "ilvl": ilvl, "identified": True, "explicitMods": list(lines.values()), **more},
            "listing": {"price": {"amount": cost[0], "currency": cost[1]}, "account": {"name": who or f"seller{n_[0]}"}}}
RING = ("Rings", "Amethyst Ring"); LIFE, FIRE, COLD = ("prefix", "IncreasedLife"), ("suffix", "FireResistance"), ("suffix", "ColdResistance")
goal, pool = setup(*RING, 82, (*LIFE, 3), (*FIRE, 3), (*COLD, 3))
reader = lambda pl, cls, base: ST.Reader(pl, PO.data[cls][base], EX.desecrated_pool(cls, base), EX.names)
R = reader(pool, *RING)
got, lines = R.read(item(*RING, [(*LIFE, 1), (*FIRE, 2), (*COLD, 5)])["item"])
check([m[0] for m in got["mods"]] == ["IncreasedLife", "FireResistance", "ColdResistance"] and {w.family for w in goal.satisfied(got["mods"])} == {"IncreasedLife", "FireResistance"}, got)
check(got["rarity"] == "rare" and not got["locked"] and lines[1].text.endswith("% to Fire Resistance"), lines)
got, lines = R.read(item(*RING, [(*LIFE, 1, "fractured"), (*FIRE, 2, "desecrated"), (*COLD, 5, "crafted")])["item"]); ids = [m[1] for m in got["mods"]]
check((got["locked"], got["desmods"], got["crafted"]) == ({ids[0]}, {ids[1]}, {ids[2]}) and [l.mark for l in lines] == ["fractured", "desecrated", "crafted"], "what is fixed, from the Well and from an essence")
for cls, base in (RING, ("Helmets", "Ancestral Tiara"), ("Boots", "Tasalian Greaves"), ("Bows", "Gemini Bow")):          # every modifier that can roll, on its own
    pl = GD.Pool(PO.data[cls][base], 100, EX.desecrated_pool(cls, base), EX.names); rd = reader(pl, cls, base)
    for side in ("prefix", "suffix"):
        for fam in {m[0] for m in pl.base[side]}:
            for tier in range(1, 1 + sum(m[0] == fam for m in pl.base[side])):
                x = rd.read(item(cls, base, [(side, fam, tier)])["item"]); check(x and [(m[5], m[1]) for m in x[0]["mods"]] == [(side, by(cls, base, side, fam, tier)[1])], (base, side, fam, tier, x))
TIARA = ("Helmets", "Ancestral Tiara"); g5, p5 = setup(*TIARA, 80, ("prefix", "LocalEnergyShieldPercent", 3), ("prefix", "LocalEnergyShield", 3), ("suffix", "Intelligence", 3), ("suffix", "ColdResistance", 3), ("suffix", "ChaosResistance", 4))
x = reader(p5, *TIARA).read(item(*TIARA, [("prefix", "LocalEnergyShieldPercent", 3), ("prefix", "LocalIncreasedEnergyShieldAndLife", 3)])["item"])
check([m[0] for m in x[0]["mods"]] == ["LocalEnergyShieldPercent", "LocalIncreasedEnergyShieldAndLife"], ("two modifiers in one line, and one of them on two lines", x))
x = reader(p5, *TIARA).read(item(*TIARA, [("suffix", "Intelligence", 1)])["item"]); check(by(*TIARA, "suffix", "Intelligence", 1)[2] > 80 and len(g5.satisfied(x[0]["mods"])) == 1, "a tier that is better than the craft's item level can roll counts, too")
# what can't be judged is left out, never guessed
fine = [(*LIFE, 1), (*FIRE, 2)]
for k in ("corrupted", "mirrored", "sanctified"): check(R.read(item(*RING, fine, **{k: True})["item"]) is None, k)
check(R.read(item(*RING, fine, identified=False)["item"]) is None and R.read(item(*RING, [])["item"]) is None and R.read(item(*RING, fine, rarity="Unique")["item"]) is None and R.read(item(*RING, fine, rarity="Normal")["item"]) is None, "nothing to craft on")
for spoil in (lambda i: i["explicitMods"][0]["mods"][0].update(name="Unheard-of"), lambda i: i["explicitMods"][0]["mods"][0].update(level=3), lambda i: i["explicitMods"][0].update(mods=[]), lambda i: i["explicitMods"].append("Veiled"),
              lambda i: i["explicitMods"][0].update(domain="bloodforged"), lambda i: i["explicitMods"][0]["mods"][0].update(tier=None)):
    e = item(*RING, fine); spoil(e["item"]); check(R.read(e["item"]) is None, ("something on it isn't known: the whole item is left out", e["item"]["explicitMods"][0]))
check(R.read(item(*RING, [(*FIRE, 1), (*COLD, 1)], rarity="Magic")["item"]) is None, "a magic item with two suffixes can't be: something was misread")
# and back: the text for "My item" says the same as the listing
def again(cls, base, mods, pl, **k):
    e = item(cls, base, mods, **k); x, ls = reader(pl, cls, base).read(e["item"]); info = AX.analyze_item(ST.copied(e["item"], ls, cls), A, PO, EX); y = GD.item_from_analysis(info, pl)
    return x, y, ST.copied(e["item"], ls, cls)
for cls, base, mods, pl, k in ((*RING, [(*LIFE, 1), (*FIRE, 2), (*COLD, 5)], pool, {}), (*RING, [(*LIFE, 2), (*FIRE, 2)], pool, {"rarity": "Magic"}), (*RING, [(*LIFE, 1, "fractured"), (*FIRE, 2, "desecrated")], pool, {}),
                               (*TIARA, [("prefix", "LocalEnergyShieldPercent", 3), ("prefix", "LocalIncreasedEnergyShieldAndLife", 3), ("suffix", "Intelligence", 2)], p5, {})):
    x, y, text = again(cls, base, mods, pl, **k); check([m[1] for m in x["mods"]] == [m[1] for m in y["mods"]] and x["rarity"] == y["rarity"] and x["locked"] == y["locked"] and x["desmods"] == y["desmods"], (text, x, y))

# ---- the questions
index = TR.StatIndex({"entries": [{"id": "explicit." + i, "type": "explicit", "text": t} for i, t in (("life", "# to maximum Life"), ("fire", "#% to Fire Resistance"), ("cold", "#% to Cold Resistance"), ("esp", "#% increased Energy Shield"),
                      ("es", "# to maximum Energy Shield"), ("int", "# to Intelligence"), ("chaos", "#% to Chaos Resistance"), ("light", "#% to Lightning Resistance"))]})
t1 = time.time(); calc = SV.route(goal, pool, "Rings", price, 5.0, ESS, runs=300); pol = calc.policy
ask = lambda policy, base, idx=index, **k: ST.questions(policy, base, EX.names, idx, None, **k)
qs = ask(pol, RING[1]); fams = [(q["rarity"], sorted(w.family for w in q["wants"])) for q in qs]
check(len(qs) == 5 and [f[0] for f in fams] == ["magic"] * 2 + ["rare"] * 3 and ("magic", ["FireResistance", "IncreasedLife"]) in fams and ("rare", ["ColdResistance", "FireResistance"]) in fams, fams)
check(all(TR.cost(q["small"]) <= TR.ROOM and TR.cost(q["query"]) <= TR.ROOMS[0] for q in qs) and 2 * len(qs) + 2 <= ST.TRIPS, [(TR.cost(q["small"]), TR.cost(q["query"])) for q in qs])
full = dict(ask(pol, RING[1])[-1]); full["query"]["query"]["filters"]["misc_filters"]["filters"]["ilvl"]["min"] = full["level"] = 40; fl = full["query"]["query"]["filters"]
check(fl["type_filters"]["filters"] == {"rarity": {"option": "rare"}} and fl["misc_filters"]["filters"] == {"ilvl": {"min": 40}, **TR.CLEAN} and "filters" not in full["small"]["query"] and full["small"]["query"]["stats"] == full["query"]["query"]["stats"], "all that the site can look at, and the same without what an item shows by itself")
low_g, low_p = setup(*RING, 60, (*LIFE, 3), (*FIRE, 3), (*COLD, 3)); lp = SV.route(low_g, low_p, "Rings", price, 5.0, ESS, runs=100).policy
check(all(q["query"]["query"]["filters"]["misc_filters"]["filters"]["ilvl"] == {"min": q["level"], "max": 64} for q in ask(lp, RING[1])), "worked out for level 60: basic Forgemark materials do nothing on items above 64")
lv = lambda *ws: max(P_[2] for w in ws for P_ in [pool.by_id[i][1] for i in w.ids]); need1 = {tuple(sorted(w.family for w in q["wants"])): q["level"] for q in ask(pol, RING[1])}
check(need1 == {tuple(sorted(w.family for w in q["wants"])): lv(*[w for w in goal.wants if w not in q["wants"]]) for q in ask(pol, RING[1])} and len(set(need1.values())) > 1, ("only what it still needs has to be able to roll", need1))
class One:
    def __init__(s, room): s.r, s.q = room, []
    def room(s): return s.r
    def entries(s, q, league, n): s.q.append(q); return 3, [item(*RING, [(*FIRE, 3), (*COLD, 3)], ilvl=l) for l in (39, 40, 64, 65)]
for room_, which in ((None, "query"), (100, "query"), (50, "small")):
    o_ = One(room_); x_ = ST._offers(o_, "x", full, 10, ST.Reader(low_p, PO.data[RING[0]][RING[1]], EX.desecrated_pool(*RING), EX.names), to_price); check(o_.q == [full[which]] and [o["entry"]["item"]["ilvl"] for o in x_[2]] == [40, 64], ("the large question while the site takes it, and the item levels the cost was worked out for", room_, [o["entry"]["item"]["ilvl"] for o in x_[2]]))
two = next(q for q in qs if q["rarity"] == "rare" and all(w.side == "suffix" for w in q["wants"])); f = {x["id"]: x["value"]["min"] for x in two["query"]["query"]["stats"][0]["filters"]}
worst = lambda fam: int(ST.re.search(r"\((\d+)-", EX.names[by(*RING, "suffix", fam, 3)[1]][1])[1])
check(two["open"] == {"prefix": 1} and f == {"explicit.fire": worst("FireResistance"), "explicit.cold": worst("ColdResistance"), TR.EMPTY["prefix"]: 1}, ("the lowest roll of the lowest tier that will do, and the open prefix for the Life", two["open"], f))
check(two["query"]["query"]["type"] == RING[1] and two["query"]["query"]["status"] == {"option": TR.MARKET_STATUS}, two["query"])
none = TR.StatIndex({"entries": [{"id": "explicit.life", "type": "explicit", "text": "# to maximum Life"}, {"id": "explicit.fire", "type": "explicit", "text": "#% to Fire Resistance"}]})
check(all("ColdResistance" not in [w.family for w in q["wants"]] for q in ask(pol, RING[1], none)) and ask(pol, RING[1], TR.StatIndex({"entries": []})) == [], "a stat the site doesn't know isn't asked for")
check(all(TR.cost(q["small"]) <= 45 for q in ask(pol, RING[1], room=45)), "nor more than the site takes")

# ---- the whole thing, on a made-up market
class Site:
    """answers: what each question gets, by (rarity, families) -> (total, [listing]) or an error"""
    def __init__(s, answers, policy, base): s.answers, s.asked, s.of = answers, [], {json.dumps(q["query"]["query"]["stats"]) + q["rarity"]: (q["rarity"], tuple(sorted(w.family for w in q["wants"]))) for q in ask(policy, base)}
    def entries(s, q, league, n=20):
        k = s.of[json.dumps(q["query"]["stats"]) + q["query"]["filters"]["type_filters"]["filters"]["rarity"]["option"]]; s.asked.append(k); a = s.answers.get(k, (0, []))
        if isinstance(a, Exception): raise a
        return a[0], sorted(a[1], key=lambda e: to_price(e["listing"]["price"]) or 0)[:n]
def find(answers, white=5.0, c=None, **k):
    s = Site(answers, (c or calc).policy, RING[1])
    return ST.find(s, "Test", c or calc, goal, pool, "Rings", RING[1], 82, index, EX.names, to_price, price, ESS, one=PO.data["Rings"][RING[1]], des=EX.desecrated_pool("Rings", RING[1]), white=white, **k), s
RES = ("rare", ("ColdResistance", "FireResistance")); BLUE = ("magic", ("FireResistance", "IncreasedLife")); JUNK = ("prefix", "IncreasedAccuracy")
res = lambda c, **k: item(*RING, [(*FIRE, 3), (*COLD, 3), (*JUNK, 4)], cost=(c, "exalted"), **k); blue = lambda c, **k: item(*RING, [(*LIFE, 3), (*FIRE, 3)], rarity="Magic", cost=(c, "exalted"), **k)
r, s = find({})
check(r["kinds"] == r["starts"] == [] and r["looked"] == 0 and not r["note"] and abs(r["white"] - calc.mean_cost()) < 1e-9 and len(s.asked) == 5, "nothing for sale")
r, s = find({RES: (3000, [res(c) for c in (1, 1, 1, 2, 2, 2, 3, 3, 4, 5)])}); k = r["kinds"][0]
check(k["rarity"] == "rare" and k["listed"] == 3000 and k["few"] == 0 and k["mean"] < .9 * calc.mean_cost() and k["lo"] <= k["mean"] <= k["hi"] and k["label"].startswith("+") and "Fire" in k["label"] and " and " in k["label"] and "#" not in k["label"], (k["mean"], calc.mean_cost(), k["label"]))
need = k["needs"]; paid = [1, 1, 1, 2, 2, 2, 3, 3, 4, 5]; m_ = max(5, ST.math.ceil(need)); check(abs(k["each"] - (sum(paid[:m_]) + max(0, need - 10) * 5) / max(len(paid[:m_]), need)) < .36 and r["looked"] == 10, ("what one costs: the average of as many as it takes", k["each"], need))
# the cost shown is what a player really spends: played again with other luck, item by item
rng_costs = []
for seed in range(40, 44):
    x = GD.simulate(k["res"].policy, runs=300, seed=seed, price=price, base_price=k["each"], max_actions=100000, max_bases=10 ** 6, record=False, start=k["items"], start_repeat=True); rng_costs.append(x.mean_cost())
check(abs(sum(rng_costs) / 4 - k["mean"]) < .12 * k["mean"], (rng_costs, k["mean"]))
check(k["res"].uses[GD.BASE] >= k["res"].done, "every one of them is paid for")
# what must never count
mix = [res(1, corrupted=True), res(1, ilvl=20), item(*RING, [(*FIRE, 3), (*COLD, 3)], cost=(1, "mirror")), res(0), res(7), res(5)]; need_ = GD.needed_ilvl(goal, pool)
total, n, ok = ST._offers(Site({RES: (3000, mix)}, pol, RING[1]), "Test", two, 10, R, to_price)
check((total, n) == (3000, 6) and [o["price"] for o in ok] == [5, 7] and need_ > 20, ("corrupted, a too low item level, a currency without a rate, for nothing: left out", need_, [o["price"] for o in ok]))
r, s = find({RES: (3000, [res(500 + i) for i in range(10)])}); check(r["kinds"] == [] and r["starts"] == [], "dearer than white bases: not shown")
r, s = find({RES: (1, [res(1)])}); check(r["kinds"] == [], "a single one isn't something to buy again and again")
r, s = find({RES: (900, [res(1 + i / 10, who="one man") for i in range(10)])}); check(r["kinds"] and r["kinds"][0]["few"] == 1, "one seller isn't a market price: that's said")
# (found by the number check of 30 Dec 2026) more needed than were read: the others cost at least what the dearest of those asks
offer_ = lambda *ps: [{"price": p} for p in ps]
check(ST._each(offer_(1, 2, 3, 4, 5, 6), 2) == 3 and ST._each(offer_(1, 1, 1, 1, 1, 1, 1, 1, 1, 9), 20) == (9 + 11 * 9) / 20 and ST._each(offer_(2, 4), 1) == 3, ST._each(offer_(1, 1, 1, 1, 1, 1, 1, 1, 1, 9), 20))
# one that has a stat more than the rest of its kind is luck, not what you get each time: it's a single one
g4, p4 = setup(*RING, 82, (*LIFE, 3), (*FIRE, 3), (*COLD, 3), ("suffix", "LightningResistance", 3)); c4 = SV.route(g4, p4, "Rings", price, 5.0, ESS, runs=150); s4 = {}
class Site4:
    def __init__(s, rows): s.rows = rows
    def entries(s, q, league, n=20): return (900, s.rows) if q["query"]["filters"]["type_filters"]["filters"]["rarity"]["option"] == "rare" and len(q["query"]["stats"][0]["filters"]) == 4 else (0, [])
plain4 = [item(*RING, [(*FIRE, 3), (*COLD, 3), (*JUNK, 4)], cost=(1 + i / 10, "exalted")) for i in range(9)]
for rows in (plain4, plain4[:8] + [item(*RING, [(*FIRE, 1), (*COLD, 1), ("suffix", "LightningResistance", 1)], cost=(1, "exalted"))]):
    r = ST.find(Site4(rows), "T", c4, g4, p4, "Rings", RING[1], 82, index, EX.names, to_price, price, ESS, one=PO.data["Rings"][RING[1]], des=EX.desecrated_pool("Rings", RING[1]), white=5.0)
    s4[len(s4)] = [(len(k["wants"]), max(len(g4.satisfied(i["mods"])) for i in k["items"])) for k in r["kinds"]]
check(all(has <= n for v in s4.values() for n, has in v), ("the items of a kind have the stats it's named for, not more", s4))
# the site adds up what two weak modifiers give, and then it's no better than a stat that is missing: each item has to have the very stats
weak = [item(*RING, [(*FIRE, 3), (*LIFE, 3), (*JUNK, 4)], cost=(1 + i / 10, "exalted")) for i in range(9)]
r, s = find({RES: (3000, weak)}); check(all(w in goal.satisfied(i["mods"]) for k in r["kinds"] for i in k["items"] for w in k["wants"]) and not r["kinds"], [k["label"] for k in r["kinds"]])
# any one of two will do, and it has the other one: that's as good (found by the number check: such listings were thrown out, and the kind looked too dear or was gone)
ws_ = {w.family: w for w in g4.wants}; any_ = GD.Goal([(1, [ws_["IncreasedLife"]]), (1, [ws_["FireResistance"]]), (1, [ws_["ColdResistance"], ws_["LightningResistance"]])])
from types import SimpleNamespace as NS
have = lambda *fams: {"mods": [m for m in ST.Reader(p4, PO.data["Rings"][RING[1]], EX.desecrated_pool("Rings", RING[1]), EX.names).read(item(*RING, [("suffix" if f != "IncreasedLife" else "prefix", f, 1) for f in fams])["item"])[0]["mods"]]}
fc = [ws_["FireResistance"], ws_["ColdResistance"]]
check(ST._of_kind(any_, have("FireResistance", "ColdResistance"), fc) and ST._of_kind(any_, have("FireResistance", "ColdResistance", "LightningResistance"), fc) and not ST._of_kind(any_, have("FireResistance", "LightningResistance"), fc)
      and not ST._of_kind(any_, have("IncreasedLife", "FireResistance", "ColdResistance"), fc) and not ST._of_kind(g4, have("FireResistance", "ColdResistance", "LightningResistance"), fc), "its own stats, and nothing more that counts")
# nobody knows what a white base costs: a single item that needs some when it goes wrong has no cost, and isn't free
r, s = find({RES: (1, [item(*RING, [(*FIRE, 1), (*COLD, 1), (*JUNK, 4)], cost=(2, "exalted"))])}, white=None); check(r["starts"] == [], ("white bases without a price aren't free", r["starts"]))
r, s = find({RES: (1, [item(*RING, [(*LIFE, 1), (*FIRE, 1), (*COLD, 1)], cost=(300, "exalted"))])}, white=None); check(len(r["starts"]) == 1, "a finished one needs none")
# a blue one isn't of the rare kind
o_ = One(50); o_.entries = lambda q, league, n: (2, [item(*RING, [(*LIFE, 3), (*FIRE, 3)], rarity="Magic"), res(1)]); check([o["item"]["rarity"] for o in ST._offers(o_, "x", two, 10, R, to_price)[2]] == ["rare"], "only the rarity it asked for")
# one stat: nothing is half done, so nothing is asked, and the page can say so
g1, p1 = setup(*RING, 82, (*LIFE, 3)); c1 = SV.route(g1, p1, "Rings", price, 5.0, ESS, runs=100)
r = ST.find(One(None), "T", c1, g1, p1, "Rings", RING[1], 82, index, EX.names, to_price, price, ESS, one=PO.data["Rings"][RING[1]], des=EX.desecrated_pool("Rings", RING[1]), white=5.0); check(r["asked"] == 0 and r["looked"] == 0, r)
r, s = find({}); check(r["asked"] == 5, r["asked"])
# a single item that is nearly there
best = item(*RING, [(*FIRE, 1), (*COLD, 1), (*JUNK, 4)], cost=(2, "exalted")); r, s = find({RES: (1, [best])}); check(len(r["starts"]) == 1, "a single one that saves a lot is shown")
for x in r["starts"]:
    check(x["have"] == 2 and x["of"] == 3 and x["asks"] == "2 exalted" and x["price"] == 2 and x["mean"] >= 2 and [m[1] for m in x["mods"]] == ["want", "want", "other"] and "Doom Loop" in x["text"], x)
    check(x["mean"] <= .9 * calc.mean_cost() and x["lo"] >= 2, x)
# one that asks as much as it saves isn't, and one that is finished already is the best start of all
dear_ = dict(best, listing={"price": {"amount": 390, "currency": "exalted"}, "account": {"name": "a"}}); r, s = find({RES: (1, [dear_])}); check(r["starts"] == [], "asks as much as it saves")
done_ = item(*RING, [(*LIFE, 1), (*FIRE, 1), (*COLD, 1)], cost=(300, "exalted")); r, s = find({RES: (1, [done_])}); check([(x["have"], x["mean"], x["lo"], x["hi"]) for x in r["starts"]] == [(3, 300, 300, 300)], ("finished: costs what it asks", r["starts"]))
r, s = find({RES: (2, [res(1), res(1)])}); check(r["kinds"] == [], "two of them aren't, either")
r, s = find({BLUE: (3000, [blue(1), blue(1)] + [blue(1, corrupted=True)] * 8)}); check(r["kinds"] == [], "3,000 for sale, but only two of those read are any good")
cheap_ = dict(done_, listing={"price": {"amount": .5, "currency": "exalted"}, "account": {"name": "b"}})
r, s = find({RES: (3000, [cheap_] + [res(1 + i / 10) for i in range(9)])}); check(len(r["kinds"]) == 1 and not any(goal.met(i["mods"]) for i in r["kinds"][0]["items"]), "a finished one among them doesn't make the others look cheap")
# a single one that goes wrong goes on with the best kind, and that is in its cost
r, s = find({RES: (3000, [res(20 + i / 10) for i in range(9)])}); k = r["kinds"][0]; e = item(*RING, [(*FIRE, 1), (*COLD, 1)], cost=(2, "exalted")); it_, ls_ = R.read(e["item"])
on = ST._play(k["res"].policy, price, k["each"], item=it_, then=k["items"]).mean_cost()
one_ = ST._singles([{"entry": e, "item": it_, "lines": ls_, "price": 2, "seller": "a", "query": {}}], k["res"].policy, 10 ** 6, k["each"], k["items"], goal, price, "Rings", lambda: False)
check(len(one_) == 1 and one_[0]["mean"] == on + 2 and on < 1000, (on, one_))
# the same item found by two searches is shown once
r, s = find({RES: (1, [best]), ("rare", ("ColdResistance", "IncreasedLife")): (1, [best])}); check(len(r["starts"]) == 1, r["starts"])
# the site is busy: at once, or in the middle
busy = TR.RateLimited("wait 90 seconds")
try: find({q: busy for q in Site({}, pol, RING[1]).of.values()}); check(False, "busy from the first question on")
except TR.RateLimited: check(True, "")
order = list(Site({}, pol, RING[1]).of.values()); r, s = find({order[0]: (0, []), order[1]: busy}); check(r["kinds"] == [] and "wait 90 seconds" in r["note"] and len(s.asked) == 2, ("what was found so far counts, and it says so", r["note"]))
# nobody waits any more
r, s = find({RES: (3000, [res(1) for _i in range(10)])}, stop=lambda: True); check(r is None and not s.asked, "stopped before the first question")
n = [0]
def later(): n[0] += 1; return n[0] > 6
r, s = find({RES: (3000, [res(1) for _i in range(10)])}, stop=later); check(r is None, "stopped in the middle of a calculation")
# not a calculated route: nothing to go by
check(ST.find(None, "Test", GD.Result(GD.Policy(goal, pool, {}, ESS, "Rings")), goal, pool, "Rings", RING[1], 82, index, EX.names, to_price, price)["kinds"] == [], "a fixed recipe")

# ---- the simulator: an item to begin with, and others to go on with
class Never:                                                         # throws the first item away and is done with the second kind
    policy = None
    def __init__(s, g): s.goal, s.pool, s.n = g, pool, 0
    def next_action(s, it): return ("done", None, "") if goal.met(it["mods"]) else ("restart", None, "")
    def cost_names(s, act): return []
full, half = GD.new_item(), GD.new_item(); full["rarity"] = half["rarity"] = "rare"
full["mods"] = [tuple(by(*RING, *w, 1)[:5]) + (w[0],) for w in (LIFE, FIRE, COLD)]; half["mods"] = full["mods"][:1]
r = GD.simulate(Never(goal), runs=10, price=price, base_price=7.0, start=half, then=[full], record=False); check(r.done == 10 and r.spent == 70 and r.uses[GD.BASE] == 10, ("the first is his own, the second costs 7", r.spent, r.uses))
r = GD.simulate(Never(goal), runs=10, price=price, base_price=7.0, start=full, then=[full], record=False); check(r.done == 10 and r.spent == 0, "his own was enough")
print(f"smoke_starts: {checks} checks OK, {time.time() - t0:.0f} s")
