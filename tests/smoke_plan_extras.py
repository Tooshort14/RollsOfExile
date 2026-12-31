# Craft planner, 28 Dec 2026: what a Flux really gives, a second crafted stat (Astrid's Creativity), "Buy it instead" for every plan, and quality, sockets and runes at the end.
import json, os, re, sys, random
from types import SimpleNamespace as NS
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import poe2_affixes as AX, poe2_guide as G, poe2_trade as TR
a = m.App(); P, D, X, V, ESS, ok = a.pool, a.affixes, a.extra, a.vars, G.load_essences(), 0
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1
def pool_(cls, base, ilvl=82): return G.Pool(P.data[cls][base], ilvl, X.desecrated_pool(cls, base), X.names, X.blood_pool(cls, base), P.slots(cls, base))
rolls = lambda mod: tuple(int(x) for x in re.findall(r"\d+", X.names[mod[1]][1].split("%")[0]))

# ---- Fluxes: poe2db.tw/us/Blazing_Flux, "Mod Equivalencies" (read 28 Dec 2026)
CHAOS = {(6, 10): (4, 7), (11, 15): (8, 11), (16, 20): (12, 15), (21, 25): (16, 19), (26, 30): (16, 19), (31, 35): (20, 23), (36, 40): (20, 23), (41, 45): (24, 27)}
n = 0
for cls in ("Rings", "Amulets", "Boots", "Belts"):
    pool = pool_(cls, next(iter(P.data[cls])))
    for fam in ("FireResistance", "ColdResistance", "LightningResistance"):
        for mod in (x for x in pool.base["suffix"] if x[0] == fam):
            n += 1; check(rolls(G.flux_result(pool, mod, "ChaosResistance")) == CHAOS[rolls(mod)], (cls, rolls(mod), rolls(G.flux_result(pool, mod, "ChaosResistance"))))
            for to in {"FireResistance", "ColdResistance", "LightningResistance"} - {fam}: check(rolls(G.flux_result(pool, mod, to)) == rolls(mod), (cls, fam, to, rolls(mod)))
check(n >= 90, n)
low = pool_("Rings", next(iter(P.data["Rings"])), 60)                      # an item level where the elements and chaos have not the same number of tiers
for mod in (x for x in low.base["suffix"] if x[0] == "FireResistance"):
    got = G.flux_result(low, mod, "ChaosResistance"); check(rolls(got) <= CHAOS[rolls(mod)] and (rolls(got) == CHAOS[rolls(mod)] or got[2] == max(x[2] for x in low.base["suffix"] if x[0] == "ChaosResistance")), (rolls(mod), rolls(got)))

# ---- Astrid's Creativity: "Can have 1 additional Crafted Modifier" (pathofexile2.th.gl, poe2dictionary.com, read 28 Dec 2026)
cls, base = "Quarterstaves", "Bolting Quarterstaff"; pool = pool_(cls, base)
eo = [f for f in D.families(cls, essence=True) if f.essence and f.affix == "Suffix"]; skill = next(f for f in eo if "Attack Skills" in f.label()); other = next(f for f in eo if f is not skill and not set(f.groups) & set(skill.groups))
want = lambda f: G.make_essence_want([f.tiers["T1"][0]], "suffix", f.family, 1, f.label(), f.groups)
line = lambda f: '{ Crafted Suffix Modifier "of the Essence" (Tier: 1) }\n' + re.sub(r"\((\d+)-\d+\)", r"\1", f.tiers["T1"][0]["Mod"])
def staff(rune, *lines): return f"Item Class: {cls}\nRarity: Rare\nMade Up\n{base}\n--------\nSockets: S\n--------\nItem Level: 82\n--------\n" + ("Can have 1 additional Crafted Modifier (rune)\n--------\n" if rune else "") + "\n".join(lines) + "\n"
read = lambda t: G.item_from_analysis(AX.analyze_item(t, D, P, X), pool)
check(G.crafted_on(read(staff(False, line(skill)))) and not G.crafted_on(read(staff(True, line(skill)))), "with the rune there is room for a second one")
check(G.crafted_on(read(staff(True, line(skill), line(other)))) and not G.crafted_on(read(staff(True))), "not for a third")
check(not G.crafted_on(G.clone(read(staff(True, line(skill))))), "the simulation's copies know it, too")
both = G.Goal([(2, [want(skill), want(other)])]); junk = '{ Suffix Modifier "of the Panther" (Tier: 4) }\n+24 to Dexterity'
pol = lambda: G._pol(both, pool, cls, ESS, rtier="Perfect", omens=True, fix="annul")
adv = G.advise(pol(), read(staff(True, line(skill), junk))); check(adv["step"] == "eo_suffix" and adv["names"], ("the second essence", adv))
check(G.advise(pol(), read(staff(False, line(skill), junk)))["step"] == "restart", "without the rune: only one")
it = read(staff(True, line(skill), junk)); act = adv["action"]; S = G.Sim(pool, random.Random(2)); check(S.apply(it, act) and len(it["crafted"]) == 2, it)
why = G.essence_only_problem(both, pool, cls, ESS); check("only one" in why and "Astrid's Creativity" in why, why)
check(G.essence_only_problem(both, pool, cls, ESS, crafts=2) is None, "two fit on an item with the rune")
three = G.Goal([(3, [want(f) for f in eo[:3]])]); check(len(eo) < 3 or "Astrid" not in (G.essence_only_problem(three, pool, cls, ESS, crafts=2) or "Astrid"), "never three")

# ---- the last step: quality, sockets and runes, only where they go
price = lambda x: 0.01
def last(cls, base):
    pl = pool_(cls, base); f = pl.base["prefix"][0]; w = G.make_want(pl, "prefix", f[0], 99, "a stat")
    res = G.simulate(G._pol(G.Goal([(1, [w])]), pl, cls, ESS, rtier="Orb", omens=False, fix="annul"), runs=8, seed=1, price=price); return " ".join(t for _k, t in next(s for s in G.guide(res, base, 82) if s["id"] == "done")["lines"])
for cls_, orb, no in (("Quarterstaves", "Blacksmith's Whetstone", "Armourer's Scrap"), ("Body Armours", "Armourer's Scrap", "Whetstone"), ("Foci", "Armourer's Scrap", "Etcher"), ("Wands", "Arcanist's Etcher", "Whetstone"), ("Staves", "Arcanist's Etcher", "Whetstone"), ("Sceptres", "Arcanist's Etcher", "Whetstone")):
    t = last(cls_, next(iter(P.data[cls_]))); check(orb in t and no not in t and "Artificer's Orb" in t and "keep" in t.lower() and t.index(orb) < t.index("Sanctification"), (cls_, t))
for cls_ in ("Rings", "Jewels", "Quivers"): t = last(cls_, next(iter(P.data[cls_]))); check("Artificer" not in t and "Whetstone" not in t, (cls_, t))

# ---- Buy it instead
def entry(text, *kinds): return [{"id": f"{k}.{abs(hash(text)) % 10 ** 8}", "text": text, "type": k} for k in kinds]
F = lambda c, side, words: next(f for f in D.families(c, essence=True) if f.affix == side and words in f.label())
speed, phys, crit = F("Bows", "Suffix", "increased Attack Speed"), F("Bows", "Prefix", "increased Physical Damage"), F("Bows", "Suffix", "increased Critical Hit Chance")
STATS = {"entries": entry("#% increased Attack Speed (Local)", "explicit") + entry("#% increased Physical Damage (Local)", "explicit") + entry("#% increased Critical Hit Chance (Local)", "explicit")}
sid = {e["text"]: e["id"] for e in STATS["entries"]}
m.TR.load_stats = lambda *x, **k: STATS; m.AX.fetch_leagues = lambda *x: ["L"]; m.AX.pick_league = lambda *x: "L"
class Now:
    def __init__(s, target=None, args=(), daemon=None): s.t = target
    def start(s): s.t()
m.threading.Thread = Now; a.after = lambda ms, fn=None, *x: fn() if fn and ms == 0 else None
class Site:
    def __init__(s): s.asked, s.rows, s.err = [], [({"amount": x, "currency": "divine"}, f"s{i}") for i, x in enumerate((3, 4, 5))], None
    def listings(s, q, lg, *x, **k):
        s.asked.append(q)
        if s.err: raise s.err
        return len(s.rows), s.rows
    def patient(s, *x, **k): return s
site = a._g_trade = Site(); a.pb = a.pb_sel = None; shows = []; a._g_show_routes = lambda: shows.append(1)
V["orb_prices"].set(json.dumps({"chaos orb": 0.04, "sovereign iron": 0.1})); V["chaos_per_div"].set("25"); V["ex_per_chaos"].set("10"); V["league"].set("L"); V["g_start"].set("white"); V["g_ilvl"].set(82)
def made(cost):
    r = G.Result(None); r.costs, r.based, r.done, r.runs, r.spent, r.uses = [cost] * 5, [1] * 5, 5, 5, 5 * cost, {G.BASE: 5}
    return r
a.g_routes = {"cheapest": made(12.0)}
def plan(*rows, need=1): a.guide_set("Bows", list(rows), "Warmonger Bow" if "Warmonger Bow" in P.data["Bows"] else next(iter(P.data["Bows"])), "", need); a.g_routes = {"cheapest": made(12.0)}
plan((speed, 2, "Must have"), (phys, 2, "Must have"))
check(not site.asked, "choosing stats asks nobody"); big, facts, text, cheaper = a._g_buy_info(None); check(big == "not checked" and not cheaper and not site.asked, (big, text))
a._g_buy_check(); check(len(site.asked) == 1, "one click, one question")
filt = lambda q: {f["id"]: f["value"]["min"] for g in q["query"]["stats"] for f in g["filters"]}
q = site.asked[0]; lowest = lambda f, t: float(re.search(r"\(?(\d+)", f.tiers[t][0]["Mod"]).group(1))
check(filt(q) == {sid["#% increased Attack Speed (Local)"]: lowest(speed, "T2"), sid["#% increased Physical Damage (Local)"]: lowest(phys, "T2")}, (filt(q), "both stats at the lowest roll he takes"))
check(q["query"]["filters"]["misc_filters"]["filters"]["corrupted"] == {"option": "false"}, q)
big, facts, text, cheaper = a._g_buy_info(None); check("4.0 div" in big and cheaper and ("Sellers", "3") in facts and shows, (big, facts, text))
check("cheapest sellers ask" in text, text)
site.rows = site.rows[:1]; a._g_buy_check(); big, facts, text, cheaper = a._g_buy_info(None); check(big == "unknown" and not cheaper and "1 seller" in text, ("one seller isn't a market price", big, text))
site.rows = []; a._g_buy_check(); big, _f, text, cheaper = a._g_buy_info(None); check(big == "unknown" and not cheaper and "nobody" in text, (big, text))
site.err = TR.RateLimited("in 5 min"); a._g_buy_check(); big, _f, text, cheaper = a._g_buy_info(None); check(big == "unknown" and "busy" in text and not cheaper, (big, text))
site.err = TR.TooComplex("x"); a._g_buy_check(); big, facts, text, cheaper = a._g_buy_info(None)                    # not logged in, and no smaller search says anything
check(big == "unknown" and not cheaper and TR.SMALL in text and "Open the trade search shows them" in text and "costs more than" not in text, (big, text))
site.err.floor = {"amount": 3, "currency": "divine"}; a._g_buy_check(); big, facts, text, cheaper = a._g_buy_info(None); check(big == "unknown" and "costs more than about 3.0 div" in text and "none of the 20 cheapest" in text and not cheaper, (big, text))
site.err = None; keep__, site.listings = site.listings, lambda *x, **k: (TR.AtLeast(4), [({"amount": x_, "currency": "divine"}, f"s{x_}") for x_ in (30, 40, 50, 60)]); a._g_buy_check(); big, facts, _t, _c = a._g_buy_info(None)
check("45.0 div" in big and ("Listed", "4+") in facts, (big, facts)); site.listings = keep__
site.err = ValueError("x"); a._g_buy_check(); check(a._g_buy_info(None)[0] == "unknown", "any other trouble: unknown"); site.err = None
site.rows = [({"amount": x, "currency": "divine"}, f"s{i}") for i, x in enumerate((30, 40, 50))]; a._g_buy_check(); big, _f, _t, cheaper = a._g_buy_info(None); check("40.0 div" in big and not cheaper, (big, cheaper))
V["league"].set("Other"); check(a._g_buy_info(None)[0] == "not checked", "another league: its price isn't this one's"); V["league"].set("L")
plan((speed, 1, "Must have"), (phys, 2, "Must have")); check(a._g_buy_info(None)[0] == "not checked", "other tiers: another item")
# must have one, and one of two more
del site.asked[:]; plan((speed, 2, "Must have"), (phys, 2, "Any of"), (crit, 2, "Any of")); a._g_buy_check(); g = site.asked[0]["query"]["stats"]
check(len(site.asked) == 1 and any(x["type"] == "and" and [f["id"] for f in x["filters"]] == [sid["#% increased Attack Speed (Local)"]] for x in g) and any(x["type"] == "count" and x["value"] == {"min": 1} and len(x["filters"]) == 2 for x in g), g)
# a must-have the site doesn't know: without it the price would be of a worse item
STATS["entries"] = STATS["entries"][1:]; del site.asked[:]; a._g_buy_check(); big, _f, text, _c = a._g_buy_info(None); check(not site.asked and big == "unknown" and "can't search" in text, (big, text))
# no Exalted or Chaos rate: a price in them is unknown, never 0
STATS["entries"][:0] = entry("#% increased Attack Speed (Local)", "explicit"); plan((speed, 2, "Must have")); V["chaos_per_div"].set("0"); site.rows = [({"amount": 5, "currency": "chaos"}, f"s{i}") for i in range(4)]; a._g_buy_check(); check(a._g_buy_info(None)[0] == "unknown", a._g_buy_info(None))
check(TR.looked_for("Bows", "Fanatic Bow") == "Fanatic Bow" and "another base" in TR.looked_for("Rings", next(iter(P.data["Rings"]))), "a ring is any ring, a bow only its own base: the card says so")
# ---- make or buy: what a finished one costs stands beside Find routes, before the ways to craft it (31 Dec 2026)
told = lambda w: w.config.call_args.kwargs.get("text", "")
V["chaos_per_div"].set("20"); V["ex_per_chaos"].set("10"); a.__dict__["_g_bought"] = {}; a._g_first_say(); check("often cheaper" in told(a.g_first), told(a.g_first))
site.rows = [({"amount": 2, "currency": "divine"}, f"s{i}") for i in range(4)]; a._g_buy_check(); a._g_first_say(); check("A finished one costs about 2" in told(a.g_first) and "4 sellers" in told(a.g_first), told(a.g_first))
# two stats that are never on one item: said before a minute of work, not as a route nobody can follow
wand = next(b for b in P.data["Wands"] if len([f for f in D.families("Wands", essence=False) if "to Level of all" in f.label()]) > 1)
lv = [f for f in D.families("Wands") if "to Level of all" in f.label()][:2]; V["g_class"].set("Wands"); V["g_base"].set("Attuned Wand"); V["g_start"].set("white")
rows = [{"affix": f.affix, "family": f.family, "depth": 9, "group": "Must have"} for f in lv]; V["g_targets"].set(json.dumps(rows)); a._g_changed() if hasattr(a, "_g_changed") else None
load, found = a._g_load_prices, []; V["orb_prices"].set(json.dumps({"chaos orb": 0.05, "divine orb": 1, "exalted orb": 0.005, "sovereign iron": 0.1})); import time as T_; V["prices_when"].set(str(T_.time()))
said = lambda: told(a.g_status); a._g_find(); check("never on one item" in said() and "same group of modifiers" in said(), (said(), [f.label() for f in lv]))
rows[1]["group"] = rows[0]["group"] = "Any of"; V["g_targets"].set(json.dumps(rows))
# prices from an hour ago or more are fetched again before a craft is worked out, once; no answer: it goes on with the ones there are
a._g_load_prices = lambda then=None: found.append(then); V["prices_when"].set(str(T_.time() - 7200)); a.g_status.config(text=""); a._g_find(); check(len(found) == 1 and "never on one item" not in said(), (len(found), said()))
work = a._g_start_item; a._g_essences_ = None; a._g_load_prices = lambda then=None: found.append("again"); m.threading.Thread, real = (lambda **k: NS(start=lambda: None)), m.threading.Thread; found[0]("no answer"); m.threading.Thread = real
check(found[1:] == [] and "Working out routes" in said(), (found, said())); a._g_load_prices = load
print("OK smoke_plan_extras:", ok, "checks passed")
