# The planner's steps, short (a player, 28 Dec 2026: "They dont consistently tell you which stats your looking for at each step, and they insult your intelligence a lot"). Every step where
# a stat can land has the whole list of what counts, with the lowest roll; how to click is only there with "Explain the basics"; what can go wrong always is.
import json, os, re, sys, random, urllib.parse
from types import SimpleNamespace as NS
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import poe2_guide as G, poe2_trade as TR
a = m.App(); P, D, X, V, ESS, ok = a.pool, a.affixes, a.extra, a.vars, G.load_essences(), 0
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1
def pool_(cls, base, ilvl=82): return G.Pool(P.data[cls][base], ilvl, X.desecrated_pool(cls, base), X.names, X.blood_pool(cls, base), P.slots(cls, base))
def want(pool, cls, side, words, depth=2):
    f = next(f for f in D.families(cls) if f.affix.lower() == side and words in f.label()); return G.make_want(pool, side, f.family, depth, f.label())
price = lambda n: 0.01
def plan(cls, wants, need=None, ilvl=82, **o):
    base = next(b for b in P.data[cls] if P.data[cls][b]); pool = pool_(cls, base, ilvl); ws = [want(pool, cls, *w) for w in wants]
    pol = G._pol(G.Goal([(need or len(ws), ws)]), pool, cls, ESS, **o); return pol, G.simulate(pol, runs=30, seed=1, price=price), base
seen = lambda st: [(k, t) for k, t in st["lines"] if k not in G.BASICS]
WORDS = lambda st: len(" ".join([st["title"]] + [t for _k, t in seen(st)]).split())

BODY = [("prefix", "maximum Life"), ("suffix", "Fire Resistance"), ("suffix", "Cold Resistance"), ("suffix", "Lightning Resistance")]
pol, res, base = plan("Body Armours", BODY, mtier="Greater", rtier="Greater", omens=True, fix="annul"); steps = G.guide(res, base, 82); by = {s["id"]: s for s in steps}
total = sum(WORDS(s) for s in steps); check(total < 460, ("the whole plan was 1,000 words", total)); print("words now:", total)
check(not seen(by["intro"]) and by["intro"]["lines"], "what a prefix is: only with the basics")
check(not re.search(r"[Rr]ight-click|left-click|in your inventory", " ".join(t for s in steps for _k, t in seen(s))), "how to click: only with the basics")
check(all(any(k == "how" for k, _t in s["lines"]) for s in steps if s["id"] not in ("intro", "buy", "done")), "with the basics every step says how")

# ---- the whole list, each with its lowest roll that counts
rows = lambda st: [(k, t) for k, t in st["lines"] if k in ("prefix", "suffix")]
low = lambda w: G.lowest(pol.pool, w)
allw = pol.goal.wants; sfx = [w for w in allw if w.side == "suffix"]
check(re.match(r"\+36% to Fire Resistance", low(sfx[0])), low(sfx[0]))
for sid, ws in (("trans", allw), ("aug", allw), ("regal", allw), ("exalt_suffix", sfx)):
    if sid not in by: continue
    r = rows(by[sid]); check(len(r) == len(ws) and all(any(k == w.side and low(w) in t and "T2 or better" in t for k, t in r) for w in ws), (sid, r))
check("exalt_suffix" in by and "aug" in by, list(by))
check(any(k == "want" and "about 1 in" in t for k, t in by["aug"]["lines"]) and "open side" in str(by["aug"]["lines"]), by["aug"])
check("new base" in str(seen(by["aug"])), by["aug"])
an = next(s for i, s in by.items() if i.startswith("annul")); t = " ".join(x for _k, x in seen(an)); check(re.search(r"about \d+%", t) and rows(an) and "Careful" in t, ("Annulment: the odds, and what it may not take", an))
check(len([1 for k, _t in by["regal"]["lines"] if k == "option"]) <= 2 and "Greater Essence of Insulation" in str(by["regal"]) and "Greater Essence of Grounding" in str(by["regal"]) and "T3" in str(by["regal"]), by["regal"])

# ---- many wants, any of them: none is left out
MANY = [("prefix", "maximum Life"), ("prefix", "maximum Mana"), ("suffix", "Fire Resistance"), ("suffix", "Cold Resistance"), ("suffix", "Lightning Resistance"), ("suffix", "Chaos Resistance")]
for o in (dict(mtier="Orb", rtier="Orb", omens=False, fix="chaos"), dict(mtier="Greater", rtier="Perfect", omens=True, fix="whittle"), dict(mtier="Perfect", rtier="Greater", omens=True, fix="chaos")):
    pol, res, base = plan("Rings", MANY, need=3, **o)
    for s in G.guide(res, base, 82):
        if s["id"] in ("trans", "aug", "regal", "exalt", "exalt_prefix", "exalt_suffix", "chaos", "chaos_prefix", "chaos_suffix", "whittle"):
            sd = s["id"].split("_")[1] if "_" in s["id"] else ""; ws = [w for w in pol._rollable(pol.goal.wants) if not sd or w.side == sd]
            check(len(rows(s)) == len(ws) and all(any(low(w) in t for _k, t in rows(s)) for w in ws), (o, s["id"], rows(s)))
        check(WORDS(s) < 140, (s["id"], WORDS(s), s))
        check(not re.search(r"step (None|\{)|\bNone\b", " ".join(t for _k, t in s["lines"])), s)
# ---- tier numbers only where they are the game's own: below item level 82 the best one that rolls there isn't T1
pol, res, base = plan("Rings", [("suffix", "Fire Resistance")], ilvl=60, mtier="Orb", rtier="Orb", omens=False, fix="chaos"); s = next(s for s in G.guide(res, base, 60) if s["id"] == "trans"); check(rows(s) and "T2" not in str(rows(s)) and low(pol.goal.wants[0]) in str(rows(s)), rows(s))

# ---- every step type has a text: random plans over many item types
rng, kinds = random.Random(4), set()
for i in range(60):
    cls = rng.choice([c for c in P.data if c not in ("Tablet",)]); base = rng.choice([b for b in P.data[cls] if P.data[cls][b]]); pool = pool_(cls, base); ws, fams = [], set()
    for side in ("prefix", "suffix"):
        for f in rng.sample(sorted({x[0] for x in pool.base[side]}), min(rng.choice((1, 2)), len({x[0] for x in pool.base[side]}))):
            w = G.make_want(pool, side, f, rng.choice((1, 2, 3, 99)), f)
            if w and not (fams & w.groups): ws.append(w); fams |= w.groups
    if not ws: continue
    o = dict(mtier=rng.choice(("Orb", "Greater", "Perfect")), rtier=rng.choice(("Orb", "Greater", "Perfect")), omens=rng.random() < .6, fix=rng.choice(("annul", "chaos", "whittle")))
    if rng.random() < .5 and G.bone_kind(cls): o.update(des=rng.choice(("last", "block")), bone=rng.choice(("Preserved", "Ancient")), echoes=rng.random() < .5, light=rng.random() < .5)
    if rng.random() < .3: o["fracture"] = True
    try: pol = G._pol(G.Goal([(len(ws), ws)]), pool, cls, ESS, **o)
    except Exception as e: print("policy", o, e); continue
    res = G.simulate(pol, runs=6, seed=i, price=price)
    for s in G.guide(res, base, 82):
        kinds.add(s["id"]); check(s["title"] and all(isinstance(t, str) and t.strip() for _k, t in s["lines"]), s)
        if s["id"] not in ("intro", "plus4"): check(s["id"] == "buy" or seen(s), ("a step says something", s))
        for k, x in s["lines"]:                                                 # one condition never sends you to two places in the same line
            if k == "next":
                cds = [y.split(": ")[0] for y in x.removeprefix("Then: ").split(" · ")] if " · " in x else []
                check(len(cds) == len(set(cds)), ("the same words twice", x))
        run = [k for k, _t in s["lines"]]                                       # prefixes first, then suffixes
        check(not any(x == "suffix" and y == "prefix" for x, y in zip(run, run[1:])), ("mixed", s))
        check(WORDS(s) < (200 if s["id"] == "reveal" and len({k for k, _t in s["lines"]} & {"prefix", "suffix"}) == 2 else 150), (s["id"], WORDS(s), s))          # the Well with stats on both sides; check("None" not in str(s["lines"]), s)
check({"trans", "aug", "regal", "done", "reveal"} <= kinds, kinds); print("step types:", sorted(kinds))

# ---- reforge or swap one mod: the step says which one when, and a hit from the reforge leads to the last step
pol, res, base = plan("Body Armours", BODY, mtier="Greater", rtier="Greater", omens=False, fix="chaos", forge="Greater"); g = {s["id"]: s for s in G.guide(res, base, 82)}
if {"forge", "chaos", "exalt"} <= set(g):
    ex, fo, ch = (" ".join(t for _k, t in seen(g[k])) for k in ("exalt", "forge", "chaos")); n = lambda k: f"step {g[k]['n']}"
    check(f"all 6 modifier slots full, some unwanted: {n('forge')}" in ex and f"only the side you need is full: {n('chaos')}" in ex and "No room left" not in ex, ex)
    check(f"all stats on: {n('done')}" in fo and "new base" in fo, fo); check(f"All 6 modifier slots full: {n('forge')} instead." in ch, ch)
else: check(False, ("no such steps", sorted(g)))

# ---- the page: the switch, and a link to buy the base
check(m.DEFAULTS["g_basics"] is False and "g_basics" not in a.G_PLAN, "the basics are off at first, and Start over leaves the switch alone")
V["g_basics"].set(False); check(a._g_lines(by["aug"]) == G.short_lines(by["aug"]) and 0 < len(a._g_lines(by["aug"])) < len(by["aug"]["lines"]) and a._g_lines(by["intro"]) == [], "off: short")
check(not any(k in G.BASICS + ("note", "option") for k, _t in a._g_lines(by["aug"])) and all(G.short_lines(s) for s in steps if s["id"] not in ("intro", "buy")), "every step keeps what to do")
a._g_show_routes = lambda: None; a._g_more("aug"); check(a._g_lines(by["aug"]) == by["aug"]["lines"] and a._g_lines(by["regal"]) == G.short_lines(by["regal"]), "More: this step only")
a._g_more("aug"); check(a._g_lines(by["aug"]) == G.short_lines(by["aug"]), "Less")
V["g_basics"].set(True); check(a._g_lines(by["aug"]) == by["aug"]["lines"] and a._g_lines(by["intro"]), "on: all of it"); V["g_basics"].set(False)
opened = []; a._open_url = lambda u, ask=True: opened.append(u); V["league"].set("Test League"); a.g_routes = {"base": "Warlord Cuirass", "ilvl": 82, "cls": "Body Armours"}
buy = by["buy"]; check(buy["ilvl"] == 82, buy); a._g_buy_base(buy); q = json.loads(urllib.parse.unquote(opened[0].split("q=")[1])); f = q["query"]["filters"]
check("Test%20League" in opened[0] and q["query"]["type"] == "Warlord Cuirass" and f["type_filters"]["filters"]["rarity"]["option"] == "normal" and f["misc_filters"]["filters"]["ilvl"] == {"min": 82} and q["sort"] == {"price": "asc"}, q)
check(f["misc_filters"]["filters"]["corrupted"]["option"] == "false", q)
a.g_routes["part_q"] = {"query": {"type": "Warlord Cuirass", "x": 1}, "sort": {"price": "asc"}}; a._g_part_view = True; a._g_buy_base(buy); check(json.loads(urllib.parse.unquote(opened[1].split("q=")[1])) == a.g_routes["part_q"], "a part-done base: the magic ones with that stat"); a._g_part_view = False

# ---- the live helper: what is still missing for this use
pol, res, base = plan("Body Armours", BODY, mtier="Greater", rtier="Greater", omens=True, fix="annul"); life, fire, cold, light = pol.goal.wants
mod = lambda w: next(tuple(pol.pool.by_id[i][1]) for i in sorted(w.ids)) + (w.side,)
item = {"rarity": "rare", "mods": [mod(life), mod(fire)], "locked": set(), "corrupted": False, "desmods": set()}; adv = G.advise(pol, item)
check(adv["step"].startswith("exalt") and {w.label for w in adv["want"]} == {cold.label, light.label}, adv)
print("OK smoke_steps:", ok, "checks passed")
