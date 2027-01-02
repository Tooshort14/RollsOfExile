# What a tab of waystones is worth (poe2_waystones.py, asked for by a player, 1 Jan 2027): a made-up market with the prices seen on the trade site that day, and no network.
# Run: python tests/smoke_wayprices.py
import json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
import poe2_tools as TL, poe2_trade as TR, poe2_waystones as WP
ok = 0
def check(c, msg):
    global ok
    if not c: print("FAIL", msg); raise SystemExit(1)
    ok += 1
W = TL.MapMods(json.load(open(os.path.join(ROOT, "data", "PoE2_mod_extra.json"), encoding="utf-8"))["maps"]["Waystones"])
def text(tier=15, kind="Rare", corrupted=False, extra="", cls="Waystones", **t):
    head = "".join(f"{WP.NAME[k]}: +{v}% (augmented)\n" for k, v in t.items() if v)
    return f"Item Class: {cls}\nRarity: {kind}\nDream Charge\nWaystone (Tier {tier})\n--------\nWaystone Tier: {tier}\n{head}--------\nItem Level: 80\n--------\n{extra}" + "--------\nCorrupted\n" * corrupted

# ---- reading one, as the game writes it
w = WP.look(text(effectiveness=62, rarity=14, pack=9, waystones=80, corrupted=True), (0, 3), W.read)
check(w and (w.cell, w.tier, w.corrupted) == ((0, 3), 15, True) and w.totals == {"effectiveness": 62, "rarity": 14, "pack": 9, "waystones": 80, "magic_rare": 0}, w)
for bad in ("", "Item Class: Bows\nRarity: Rare", text(cls="Tablet"), text(kind="Unique"), text(extra="Unidentified\n")):
    check(WP.look(bad, (0, 0), W.read) is None, bad)
check(set(WP.NAME) == set(TL.HEADER_LABELS) and all(WP.NAME[k] == v for k, v in TL.HEADER_LABELS.items()), "the totals the app reads, by the same names")

# ---- the question, the way the site takes it (tried there on 1 Jan 2027)
q = WP.query({"tier": 15, "effectiveness": 60}, TR.MARKET_STATUS)
check(q["query"]["filters"]["type_filters"]["filters"] == {"category": {"option": "map.waystone"}} and q["query"]["filters"]["map_filters"]["filters"] == {"map_tier": {"min": 15}, "map_magic_monsters": {"min": 60}}
      and q["query"]["status"]["option"] == "securable" and q["sort"] == {"price": "asc"}, q)
check(WP.words({"tier": 15, "effectiveness": 60, "pack": 20}) == "Tier 15 or higher with 60% Monster Effectiveness and 20% Pack Size" and WP.words({"tier": 16}) == "Tier 16", WP.words({"tier": 16}))

# ---- a market: {total: [(from, Chaos Orbs)]}. What a waystone asks is its best total, more with two good ones
SEEN = {"effectiveness": [(40, 2), (50, 15), (60, 40)], "rarity": [(50, 2), (60, 5), (80, 16)], "pack": [(30, 2), (40, 6)], "waystones": [(130, 1.5), (150, 17)], "magic_rare": [(80, 2)]}
MOST = {"effectiveness": 75, "rarity": 95, "pack": 50, "waystones": 165, "magic_rare": 90}
def one(k, v): return max([c for at, c in SEEN[k] if v >= at], default=1.0)
def asks(t): a = sorted((one(k, v) for k, v in t.items()), reverse=True); return a[0] + (a[1] * 2 if a[1] >= 2 else 0)
class Site:
    def __init__(s, dry=None, sellers=10): s.got, s.dry, s.sellers = [], dry, sellers
    def __call__(s, need):
        s.got.append(dict(need))
        if s.dry and len(s.got) > s.dry: raise TR.RateLimited("too many requests: try again in 9 minutes")
        need = dict(need); tier = need.pop("tier")
        if any(v > MOST[k] for k, v in need.items()) or sum(v >= 0.8 * MOST[k] for k, v in need.items()) > 1: return {"price": None, "n": 0, "total": 0}
        return {"price": max(asks({**{k: 0 for k in WP.NAME}, **need}), 3.0 if tier == 16 else 1.0), "n": s.sellers, "total": 500}
def way(i, tier=15, **t): return WP.Way((i // 12, i % 12), tier, {**{k: 0 for k in WP.NAME}, **t}, False, "")
def price(ways, site=None, **k):
    site = site or Site(); said = []; out = WP.work(ways, site, lambda n, what: said.append((n, what)), **k)
    check(len(site.got) == out["asked"] <= WP.ASKS and [n for n, _w in said] == list(range(1, out["asked"] + 1)), ("no more questions than it may", out["asked"], said))
    check(len({json.dumps(g, sort_keys=True) for g in site.got}) == len(site.got), ("never the same one twice", site.got))
    return out, {r["way"].cell: r for r in out["rows"]}, site

out, by, site = price([way(0, effectiveness=62, rarity=14), way(1, rarity=30, waystones=90), way(2, waystones=155), way(3), way(4, effectiveness=53)])
check([r["way"].cell[1] for r in out["rows"]][:3] == [0, 2, 4] and (by[0, 0]["price"], by[0, 2]["price"], by[0, 4]["price"]) == (40, 17, 15), ("the dearest first", [(r["way"].cell, r["price"]) for r in out["rows"]]))
check(by[0, 0]["why"] == "62% Monster Effectiveness" and by[0, 0]["n"] == 10 and [by[0, i]["worth"] for i in range(5)] == [True, False, True, False, True] and by[0, 1]["price"] == by[0, 3]["price"] == 1, by[0, 0])
# two good totals: one question about waystones like it
out, by, site = price([way(0, effectiveness=52, pack=41), way(1)])
check(by[0, 0]["price"] == 15 + 2 * 6 and by[0, 0]["why"] == "50% Monster Effectiveness + 40% Pack Size" and {"tier": 15, "effectiveness": 50, "pack": 40} in site.got, (by[0, 0], site.got))
out, by, site = price([way(0, effectiveness=71, rarity=88), way(1)]); check(by[0, 0]["few"] and by[0, 0]["price"] == 40, ("nobody sells one like it: at least what one of them brings", by[0, 0]))
# more than anybody sells
out, by, site = price([way(0, waystones=172), way(1, waystones=100), way(2)])
check(by[0, 0]["few"] and by[0, 0]["worth"] and by[0, 0]["price"] == 17 and not by[0, 1]["few"] and by[0, 1]["price"] == 1, ("the next step below has a price", by[0, 0], site.got))
# Tier 16, and lower ones
out, by, site = price([way(0, 16), way(1, 16, effectiveness=60), way(2), way(3, 12), way(4, 14, effectiveness=70)])
check(by[0, 0]["price"] == 3 and by[0, 0]["why"] == "Tier 16" and by[0, 1]["price"] == 40 and out["lower"] == 2 and (0, 3) not in by and out["floor16"]["price"] == 3, (by, out["lower"]))
out, by, site = price([way(0, 12, effectiveness=60), way(1, 9)]); check(out["tier"] == 12 and site.got[0] == {"tier": 12} and out["lower"] == 1, ("nothing better in the tab: the best tier there is", site.got))
# one seller is no price
out, by, site = price([way(0, effectiveness=62), way(1)], Site(sellers=2)); check(all(r["price"] is None for r in out["rows"]), ("two sellers: unknown, never 0", out["rows"]))
check(not any(r["worth"] or r["open"] for r in out["rows"]), ("no price for any of the tier: nothing can be called worth selling", out["rows"]))
# a total that nobody sells, and the step below costs what any does: its price is unknown, and the list says for which total
class Cheap(Site):
    def __call__(s, need):
        a = super().__call__(need); return a if a["price"] is None or need.get("tier") == 16 else dict(a, price=1.0)
out, by, site = price([way(0, effectiveness=80), way(1, effectiveness=30), way(2)], Cheap())
check(by[0, 0]["rare"] and not by[0, 0]["worth"] and by[0, 0]["price"] is None and by[0, 0]["why"] == "80% Monster Effectiveness" and not by[0, 1]["rare"] and by[0, 1]["price"] == 1, ("unknown isn't 1 Chaos and isn't worth selling", by[0, 0]))
# steps there was no question left for: not "like any other"
class Slope(Site):
    def __call__(s, need):
        s.got.append(dict(need)); need = dict(need); tier = need.pop("tier"); return {"price": 1 + sum(v / 10 for v in need.values()), "n": 9, "total": 90}
ways = [way(i, effectiveness=10 * (i % 8), rarity=10 * (i // 8 % 9), pack=10 * (i // 24 % 5), waystones=10 * (i % 15), magic_rare=10 * (i % 7)) for i in range(140)]
out, by, site = price(ways, Slope()); left = [r for r in out["rows"] if r["open"]]
true = lambda w_: 1 + max(w_.totals.values()) / 10
check(left and not any(r["worth"] for r in left) and all(r["open"] or r["worth"] or true(r["way"]) < 2 * WP.WORTH + 1 for r in out["rows"]), ("what it didn't ask about is counted apart", len(left), [(r["way"].totals, true(r["way"])) for r in out["rows"] if not r["open"] and not r["worth"]][:3]))
check(all(r["worth"] == (r["price"] is not None and r["price"] >= 2) for r in out["rows"]), "worth selling only with a price")
# the site is busy: what it knew before counts; busy from the start: that's said
out, by, site = price([way(0, effectiveness=62), way(1, rarity=85), way(2)], Site(dry=3)); check(isinstance(out["cut"], TR.RateLimited) and by[0, 0]["price"] == 40, (out["cut"], by[0, 0]))
try: WP.work([way(0, effectiveness=62)], Site(dry=1)); check(False, "no error")
except TR.RateLimited: ok += 1
check(price([way(0), way(1)])[0]["asked"] == 1, "white ones: one question, there is no total to ask for")

# ---- 300 random ones: few questions, never more than the market asks, and the dearest ones are found
for seed in range(40):
    rnd = random.Random(seed); ways = [way(i, rnd.choice((15, 15, 15, 16)), effectiveness=rnd.choice((0, 15, 28, 42, 47, 55, 63)), rarity=rnd.randint(0, 85), pack=rnd.randint(0, 42), waystones=rnd.randint(40, 155), magic_rare=rnd.randint(0, 70)) for i in range(300)]
    true = lambda w_: max(asks(w_.totals), 3.0 if w_.tier == 16 else 1.0)
    out, by, site = price(ways); got = out["rows"]
    check(all(r["price"] <= true(r["way"]) + 1e-9 for r in got), ("never more than they ask", seed, [(r["price"], true(r["way"]), r["way"]) for r in got if r["price"] > true(r["way"])][:2]))
    dear = [w_ for w_ in ways if max(one(k, v) for k, v in w_.totals.items()) >= 15]; top = {r["way"].cell for r in got if r["worth"] and r["price"] >= 10}
    check(len([1 for w_ in dear if w_.cell in top]) >= 0.97 * len(dear), ("the ones that are worth the most are on the list", seed, len(dear), len(top), site.got))
print(f"smoke_wayprices: {ok} checks OK")
