"""The calculated way to craft a goal (poe2_solver.py): against sums done by hand, against the simulator (what a player would really spend), against the
fixed recipes, its written steps, and items to begin with. Without the library "lupa" only the way back to the recipes is checked.
Usage: python tests/smoke_solver.py"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
import poe2_affixes as AX
import poe2_appraise as AP
import poe2_guide as GD
import poe2_solver as SV
checks, t0 = 0, time.time()
def check(ok, what):
    global checks
    checks += 1
    if not ok:
        print("FAILED:", what); sys.exit(1)
A, PO, EX = AX.AffixData(), AX.ModPool(), AX.ModExtra()
A.learn(PO, EX)
ESS = GD.load_essences()
# prices in Exalted Orbs, made up but in the usual order: a check must not need today's market
PRICE = {"Orb of Transmutation": .05, "Greater Orb of Transmutation": 1, "Perfect Orb of Transmutation": 6, "Orb of Augmentation": .05, "Greater Orb of Augmentation": 1, "Perfect Orb of Augmentation": 8,
         "Regal Orb": .3, "Greater Regal Orb": 3, "Perfect Regal Orb": 20, "Orb of Alchemy": .5, "Exalted Orb": 1, "Greater Exalted Orb": 8, "Perfect Exalted Orb": 60, "Chaos Orb": 25, "Greater Chaos Orb": 40,
         "Perfect Chaos Orb": 150, "Orb of Annulment": 90, "Divine Orb": 380, "Fracturing Orb": 300, "Preserved Rib": 30, "Preserved Collarbone": 30, "Preserved Jawbone": 20, "Ancient Rib": 300, "Ancient Collarbone": 400,
         "Ancient Jawbone": 200, "Omen of Whittling": 900, "Omen of Light": 1500, "Omen of Abyssal Echoes": 250, "Omen of Sinistral Exaltation": 40, "Omen of Dextral Exaltation": 60, "Omen of Sinistral Annulment": 200,
         "Omen of Dextral Annulment": 250, "Omen of Sinistral Necromancy": 60, "Omen of Dextral Necromancy": 80, "Omen of Greater Exaltation": 30}
low = {k.lower(): v for k, v in PRICE.items()}
def price(name): return low.get(name.lower(), 3.0 if "essence" in name.lower() and "perfect" not in name.lower() else 200.0 if "essence" in name.lower() else None)
def setup(cls, base, ilvl, *wants):
    """wants: (side, family, the worst tier that will do)."""
    pool = GD.Pool(PO.data[cls][base], ilvl, EX.desecrated_pool(cls, base), EX.names, EX.blood_pool(cls, base), PO.slots(cls, base))
    ws = []
    for side, fam, tier in wants:
        ids = frozenset(m[1] for m in sorted((m for m in pool.base[side] + pool.des[side] if m[0] == fam), key=lambda m: -m[2])[:tier])
        assert ids, (cls, fam)
        ws.append(GD.Want(side, fam, ids, fam, frozenset(g for m in pool.base[side] + pool.des[side] if m[1] in ids for g in m[4])))
    return GD.Goal([(len(ws), ws)]), pool, cls

# ---- no library, too big, impossible: None, and the planner's recipes go on alone
g, P, c = setup("Belts", "Heavy Belt", 71, ("prefix", "IncreasedLife", 3), ("suffix", "FireResistance", 3))
was, SV.available = SV.available, lambda: False
check(SV.route(g, P, c, price, 5.0, ESS) is None, "no library: no answer, never a wrong one")
SV.available = was
check(SV.join({"cheapest": "x", "all": []}, None) == {"cheapest": "x", "all": []}, "nothing calculated: the recipes as they are")
if not SV.available():
    print(f"smoke_solver: {checks} checks OK (nothing calculated: no lupa)"); sys.exit(0)
check(SV.route(g, P, c, price, 5.0, ESS, limit=1) is None, "too many kinds of item: no answer")

gw, Pw, cw = setup("Wands", "Attuned Wand", 82, ("prefix", "GlobalIncreaseSpellSkillGemLevelWeapon", 3), ("prefix", "GlobalIncreaseColdSpellSkillGemLevelWeapon", 3))
t1 = time.time()
check(not SV.fits(gw, Pw) and SV.route(gw, Pw, cw, price, 5.0, ESS) is None and time.time() - t1 < 1, "two stats of one mod group can't be on one wand: no way, and it says so at once")
check(SV.fits(g, P), "a belt with Life and a resistance can be")

# ---- against a sum done by hand: one stat, only the plainest two orbs
for cls, base, side, fam, tier in (("Rings", "Amethyst Ring", "suffix", "FireResistance", 2), ("Belts", "Heavy Belt", "prefix", "IncreasedLife", 1), ("Amulets", "Gold Amulet", "suffix", "GlobalIncreaseSpellSkillGemLevel", 1)):
    g, P, c = setup(cls, base, 82, (side, fam, tier))
    only = {"orb of transmutation": .5, "orb of augmentation": 2.0}
    other = "suffix" if side == "prefix" else "prefix"
    w = {k: P.table(k, 0)[2] for k in SV.SIDES}; x = sum(m[3] for m in P.base[side] if m[1] in g.all_ids)
    p, q, on_other = x / sum(w.values()), x / w[side], w[other] / sum(w.values())           # the Transmutation hits; the Augmentation hits when the first mod is on the other side
    for b in (0.5, 50.0):
        with_aug = (b + .5 + on_other * 2.0) / (p + on_other * q)
        without = (b + .5) / p
        r = SV.route(g, P, c, lambda n: only.get(n.lower()), b, {}, runs=3000, easy=0, most=0)
        check(abs(r.policy.sol.R / min(with_aug, without) - 1) < 1e-6, (fam, b, "by hand", with_aug, without, "calculated", r.policy.sol.R))
        check(abs(r.mean_cost() / min(with_aug, without) - 1) < .08, (fam, b, "played", r.mean_cost(), min(with_aug, without)))

# ---- against the simulator, with every way of crafting on its own and all together: what the calculation says is what a player spends
BELT = ("Belts", "Heavy Belt", 71, ("prefix", "IncreasedLife", 3), ("suffix", "FireResistance", 3), ("suffix", "ColdResistance", 3), ("suffix", "LightningResistance", 4))
GLOVE = ("Gloves", "Grim Gloves", 71, ("prefix", "LocalEnergyShieldPercent", 3), ("prefix", "IncreasedMana", 4), ("suffix", "ChaosResistance", 4))
WAYS = {"plain orbs": {"none"}, "essences": {"ess"}, "the Well of Souls": {"des", "ancient"}, "with Echoes and Light": {"des", "ancient", "echoes", "light"}, "Whittling": {"whittle"}, "a fractured stat": {"fracture"}, "Flux": {"flux"}, "everything": None}
says = {}
for name, spec in (("gloves", GLOVE), ("belt", BELT)):
    g, P, c = setup(*spec)
    for way, use in WAYS.items():
        r = SV.route(g, P, c, price, 5.0, ESS, use=use, runs=400, work=300000, easy=0, most=0)
        check(r is not None and r.done >= 100, (name, way, r and r.done))
        R = r.policy.sol.R; says[name, way] = R
        spread = math.sqrt(sum((x - r.mean_cost()) ** 2 for x in r.costs) / (r.done - 1) / r.done)
        check(abs(r.mean_cost() - R) < 4 * spread + .04 * R, (name, way, "calculated", R, "played", r.mean_cost(), "+-", spread))
        check(r.policy.lost == 0 and r.done == r.runs, (name, way, "always knows a next step, never goes round in circles", r.policy.lost, r.done, r.runs))
        print(f"    {name}, {way}: {R:,.0f} calculated, {r.mean_cost():,.0f} +-{spread:,.0f} played, {r.done} items ({time.time() - t0:.0f}s)", flush=True)
        check(r.pct_cost(.9) >= r.pct_cost(.5) and r.per_item(GD.BASE) >= 1, (name, way, "bad run, bases"))
    check(says[name, "everything"] <= 1.002 * min(v for (n, w_), v in says.items() if n == name), (name, "more ways can't make it dearer", says))
    # ---- of the ways that cost up to a tenth more it takes the one with the least to do
    few = SV.route(g, P, c, price, 5.0, ESS, runs=400, work=300000, most=0)
    sol, least = few.policy.sol, r.policy.sol
    work = lambda x: sum(x.uses.values()) / x.done + (SV.TRIP - 1) * x.per_item(GD.BASE)              # a base counts for several orbs
    check(.998 * least.R < sol.low < 1.1 * least.R and sol.R <= (1 + SV.EASY) * (sol.low + SV.WORK * price("Divine Orb") * work(r)) * 1.05, (name, "at most a tenth dearer, the work counted in", sol.R, sol.low, least.R))
    check(work(few) <= 1.05 * work(r) and abs(sol.todo / work(few) - 1) < .25, (name, "less to do", work(few), work(r), sol.todo))
    print(f"    {name}, less to do: {few.mean_cost():,.0f} and {few.per_item(GD.BASE):,.0f} bases instead of {r.mean_cost():,.0f} and {r.per_item(GD.BASE):,.0f}", flush=True)
    # ---- never dearer than the planner's own recipes
    old = GD.best_routes(g, P, c, price=price, base_price=5.0, essences=ESS, allowed=lambda n: price(n) is not None, **({} if name == "gloves" else {"screen_runs": 10, "final_runs": 30}))
    new = few
    check(new.mean_cost() <= 1.15 * old["cheapest"].mean_cost(), (name, "calculated", new.mean_cost(), "recipes", old["cheapest"].mean_cost()))
    both = SV.join(old, new)
    ok_ = [x for x in [new] + old["all"] if x.per_item(GD.BASE) <= 1.25 * SV.FAR]
    check(both["cheapest"].mean_cost() == min(x.mean_cost() for x in ok_), "the cheapest of both, without those that take hundreds of bases")
    check(both["easiest"] is None or both["easiest"].mean_cost() <= 2.2 * both["cheapest"].mean_cost() and SV.effort(both["easiest"]) <= .7 * SV.effort(both["cheapest"]), "the easiest: a lot less to do, and not far dearer")
    # ---- the written steps: buy, magic, rare, done; every currency that was used is named somewhere
    steps = GD.guide(new, spec[1], spec[2])
    ids = [s["id"] for s in steps]; words = " ".join(t for s in steps for _k, t in s["lines"]) + " ".join(s["title"] for s in steps) + " ".join(n for s in steps for n in s["uses"])
    check(ids[0] == "intro" and "buy" in ids and "done" in ids and len(ids) == len(set(ids)) and [s["n"] for s in steps[1:]] == list(range(1, len(steps))), ids)
    check(GD.summary(new) and AP.plain_steps(steps), "in short")
    odd = [t for s in steps for _k, t in s["lines"] + [("", s["title"])] if any(x in f" {t} ".lower() for x in (" line ", " lines ", " line:", "the bin", " bin ", "still missing", "room for", "with room", " dear "))]
    check(not odd, (name, "words that nobody but the app uses", odd[:4]))
    sums = {}
    for s_ in steps:
        for x_, v_ in s_["uses"].items(): sums[x_] = sums.get(x_, 0) + v_
    check(all(abs(sums.get(x_, 0) - new.per_item(x_)) < 1e-6 for x_ in new.uses), (name, "the steps add up to the shopping list, every Forgemark stone counted", {x_: (sums.get(x_), new.per_item(x_)) for x_ in new.uses}))
    missing = [n for n in new.uses if n != GD.BASE and new.per_item(n) >= .05 and n not in words]
    check(not missing, (name, "used but not in the steps", missing))
    print(f"  {name}: {new.mean_cost():,.0f} Exalted calculated, {old['cheapest'].mean_cost():,.0f} with the best recipe ({time.time() - t0:.0f}s)")

# ---- a stat that seldom comes, from the Well of Souls: its chances are worked out, not drawn a few thousand times. Drawn, one that comes once in a hundred was off by a sixth, and
# the sums took the ways where it was too good: a hammer looked 20% too cheap (30 Dec 2026)
g, P, c = setup("Two Hand Maces", "Massive Greathammer", 82, ("prefix", "LocalPhysicalDamagePercent", 1), ("suffix", "GlobalIncreaseMeleeSkillGemLevelWeapon", 1))
r = SV.route(g, P, c, price, 5.0, ESS, use={"des", "ancient", "echoes", "light"}, runs=600, work=6000000, easy=0, most=0)
spread = math.sqrt(sum((x - r.mean_cost()) ** 2 for x in r.costs) / (r.done - 1) / r.done)
check(r.done == 600 and any("Jawbone" in n for n in r.uses) and abs(r.mean_cost() / r.policy.sol.R - 1) < 3 * spread / r.policy.sol.R + .01, ("a rare stat from the Well", r.policy.sol.R, "played", r.mean_cost(), spread, r.done, list(r.uses)))
print(f"    hammer from the Well: {r.policy.sol.R:,.0f} calculated, {r.mean_cost():,.0f} +-{spread:,.0f} played ({time.time() - t0:.0f}s)", flush=True)

# ---- the easiest way comes from the same sums: a lot less to do, at most twice as dear, and what it says is what a player spends
g, P, c = setup(*BELT)
duo = SV.route(g, P, c, price, 5.0, ESS, ease=SV.EASE, runs=600, work=600000)
check(duo.easier is not None, "a belt has an easier way")
for w_, x in (("cheapest", duo), ("easiest", duo.easier)):
    spread = math.sqrt(sum((v - x.mean_cost()) ** 2 for v in x.costs) / (x.done - 1) / x.done)
    check(abs(x.mean_cost() - x.policy.sol.R) < 4 * spread + .04 * x.policy.sol.R and x.policy.lost == 0, (w_, "calculated", x.policy.sol.R, "played", x.mean_cost(), spread, x.policy.lost))
check(duo.mean_cost() < duo.easier.mean_cost() < 2.3 * duo.mean_cost() and SV.effort(duo.easier) < .8 * SV.effort(duo), ("less to do for more", duo.mean_cost(), duo.easier.mean_cost(), SV.effort(duo), SV.effort(duo.easier)))
print(f"    belt: {duo.mean_cost():,.0f} Exalted with {SV.effort(duo):,.0f} to do, or {duo.easier.mean_cost():,.0f} with {SV.effort(duo.easier):,.0f} ({time.time() - t0:.0f}s)", flush=True)

# ---- a base that costs next to nothing: nobody buys thousands of them to save a little
g, P, c = setup("Amulets", "Azure Amulet", 75, ("prefix", "IncreasedMana", 2), ("suffix", "GlobalIncreaseSpellSkillGemLevel", 1), ("suffix", "FireResistance", 3))
many, few = (SV.route(g, P, c, price, .1, ESS, easy=e, most=m, runs=300, work=600000) for e, m in ((0, 0), (SV.EASY, SV.MANY)))
whole = lambda x: x.mean_cost() + SV.WORK * price("Divine Orb") * work(x)              # money and work together
check(few.per_item(GD.BASE) < .5 * many.per_item(GD.BASE) and whole(few) < 1.05 * whole(many) and many.mean_cost() < few.mean_cost(), ("fewer bases for a little more", many.per_item(GD.BASE), few.per_item(GD.BASE), many.mean_cost(), few.mean_cost(), whole(many), whole(few)))
print(f"    amulet: {few.mean_cost():,.0f} and {few.per_item(GD.BASE):,.0f} bases instead of {many.mean_cost():,.0f} and {many.per_item(GD.BASE):,.0f} ({time.time() - t0:.0f}s)", flush=True)

# ---- about 100 bases at most for one item (the owner, 29 Dec 2026): it costs more then, and the sums still hold. A limit nobody can keep: the way with the fewest
check(few.per_item(GD.BASE) <= 1.25 * SV.FAR and few.policy.sol.bases <= SV.FAR and few.mean_cost() < 8 * many.mean_cost(), ("somewhat more than 100 when that is a lot cheaper", few.per_item(GD.BASE), few.policy.sol.bases, few.mean_cost()))
tight = SV.route(g, P, c, price, .1, ESS, most=40, runs=600, work=600000)
sol = tight.policy.sol
check(sol.bases <= 80 and abs(tight.per_item(GD.BASE) / sol.bases - 1) < .2 and tight.mean_cost() > few.mean_cost(),
      ("about 40 at most", sol.bases, tight.per_item(GD.BASE), sol.R, tight.mean_cost(), few.mean_cost()))
check(sol.wide > 40 and len(tight.based) == tight.done and tight.pct_bases(.1) <= tight.per_item(GD.BASE) <= tight.pct_bases(.9) and abs(sum(tight.based) / tight.done - tight.per_item(GD.BASE)) < 1e-9,
      ("what it would take without the limit, and the luck", sol.wide, tight.pct_bases(.1), tight.pct_bases(.9)))
one = SV.route(g, P, c, price, .1, ESS, most=1, runs=30, work=300000)
check(one is not None and one.policy.sol.bases <= 2 and one.policy.sol.R >= tight.policy.sol.R * .98, ("one base, and never throw it away: that has its price", one and one.policy.sol.bases, one and one.policy.sol.R, sol.R, sol.bases))
print(f"    amulet with 40 bases at most: {tight.mean_cost():,.0f} and {tight.per_item(GD.BASE):,.0f} bases; with one: {one.policy.sol.bases:,.0f} ({time.time() - t0:.0f}s)", flush=True)

# ---- a fractured modifier that is a lower tier of a stat you want: that item can never have it. The live helper went on throwing bones at it (29 Dec 2026)
low_, high = sorted((m for m in P.base["prefix"] if m[0] == "IncreasedMana"), key=lambda m: m[2])[-4], next(w for w in g.wants if w.side == "prefix")
check(low_[1] not in high.ids, "the lower tier isn't one of those you want")
dead = dict(GD.new_item(), rarity="rare", mods=[tuple(low_) + ("prefix",)], locked={low_[1]})
check(few.policy.look(dead) == -1 and few.policy.next_action(dead)[0] == "restart" and few.policy.look(dict(dead, locked=set())) >= 0, ("throw it away", few.policy.next_action(dead)))
check(few.policy.lost == 0 and few.policy.t.dead(dead) and not few.policy.t.dead(dict(dead, locked=set())), "that is known, not a gap in the sums")

# ---- two resistances with different tiers wanted, one of them desecrated: a Flux swapped them to and fro for ever (29 Dec 2026)
g, P, c = setup("Helmets", "Ancestral Tiara", 82, ("suffix", "FireResistance", 4), ("suffix", "LightningResistance", 2), ("suffix", "ColdAndChaosDamageResistance", 1))
flux = dict(low); low.update({"blazing flux": 2, "chilling flux": 2, "crackling flux": 2, "void flux": 60, "preserved rib": 5, "omen of light": 6000})
r = SV.route(g, P, c, price, 1.0, ESS, runs=300, work=600000)
check(r and r.done == r.runs and max(r.costs) < 25 * r.mean_cost() and r.policy.lost == 0 and any("Flux" in n for n in r.uses), ("Fluxes, and never round in circles", r and (r.done, r.runs, max(r.costs), r.mean_cost(), r.policy.lost, list(r.uses))))
spread = math.sqrt(sum((x - r.mean_cost()) ** 2 for x in r.costs) / (r.done - 1) / r.done)
check(abs(r.mean_cost() - r.policy.sol.R) < 4 * spread + .06 * r.policy.sol.R, ("calculated", r.policy.sol.R, "played", r.mean_cost(), spread))
# with two resistances on it a Flux takes either: when it was the wrong one, the other Flux is right, not an Orb of Annulment
low.update({"blazing flux": 18, "chilling flux": 18, "crackling flux": 18})
g, P, c = setup("Belts", "Heavy Belt", 82, ("prefix", "IncreasedLife", 3), ("suffix", "FireResistance", 3), ("suffix", "ColdResistance", 3))
b = SV.route(g, P, c, price, 20.0, ESS, runs=700, work=600000)
spread = math.sqrt(sum((x - b.mean_cost()) ** 2 for x in b.costs) / (b.done - 1) / b.done)
check(abs(b.mean_cost() - b.policy.sol.R) < 3 * spread + .03 * b.policy.sol.R and sum(b.per_item(n) for n in GD.FLUX.values()) > .3, ("a belt with Fluxes", b.policy.sol.R, b.mean_cost(), spread, {n: b.per_item(n) for n in b.uses}))
low.clear(); low.update(flux)
print(f"    helmet with Fluxes: {r.policy.sol.R:,.0f} calculated, {r.mean_cost():,.0f} played ({time.time() - t0:.0f}s)", flush=True)

# ---- the game's own limits: basic Forgemarks (not the one for jewels) and Gnawed bones stop at item level 64
low.update({"scarlet hide": 1, "incurable hide": 80, "undying hide": 1100, "raw bloodstone": 1})
for lvl, ok_ in ((64, True), (65, False), (82, False)):
    g, P, c = setup("Belts", "Heavy Belt", lvl, ("prefix", "IncreasedLife", 5), ("suffix", "FireResistance", 5))
    t = SV.Tables(g, P, c, price, 100.0, ESS)
    check((t._costs()["forge"][0] > 0) == ok_ == GD.forge_ok(c, "Forgemark", lvl), ("a basic Forgemark at item level", lvl))
    full = dict(GD.new_item(), rarity="rare", mods=[tuple(m) + (sd,) for sd in SV.SIDES for m in {x[0]: x for x in P.base[sd]}.values()][:3])
    check(GD.Sim(P).apply(GD.clone(full), {"use": "Reforge", "tier": "Forgemark", "marks": [full["mods"][0][1]]}) == ok_, ("the simulator refuses it, too", lvl))
    check(GD.Sim(P).apply(GD.clone(full), {"use": "Desecrate", "bone": "Gnawed", "side": "suffix"}) == ok_, ("and a Gnawed bone", lvl))
check(GD.forge_ok("Jewels", "Forgemark", 82) and not GD.forge_ok("Belts", "Greater", 30), "jewels have no limit; the better ones need a level")
low.clear(); low.update(flux)

# ---- the next step for an item in the hand, and an item to begin with
g, P, c = setup(*BELT)
new = SV.route(g, P, c, price, 5.0, ESS, runs=800, work=600000)
pol = new.policy
def mod(w): return tuple(max((P.by_id[i][1] for i in w.ids), key=lambda m: m[2])) + (w.side,)
full = dict(GD.new_item(), rarity="rare", mods=[mod(w) for w in g.wants])
check(pol.next_action(full)[0] == "done" and GD.advise(pol, full)["step"] == "done", "all on it: done")
white = GD.advise(pol, GD.new_item())
check(white["action"] and "Transmutation" in " ".join(white["names"]) and white["title"] and white["stage"] in [s["id"] for s in GD.guide(new, "Heavy Belt", 71)], white)
near = dict(GD.new_item(), rarity="rare", mods=[mod(w) for w in g.wants[:3]])
check(pol.value(near) < pol.value(GD.new_item()), "three of four stats on: closer than a white base")
some = GD.as_made(near, P, 12)
mine = SV.route(g, P, c, price, 5.0, ESS, own=near, runs=800)
again = SV.route(g, P, c, price, 5.0, ESS, start=some, runs=800)
check(mine.mean_cost() < new.mean_cost() and mine.per_item(GD.BASE) < new.per_item(GD.BASE), ("your own item to begin with", mine.mean_cost(), new.mean_cost()))
check(again.mean_cost() <= mine.mean_cost() * 1.15, ("buying another one like it for the price of a white base is at least as good", again.mean_cost(), mine.mean_cost()))

# ---- the Omen of Abyssal Echoes: the helper says which of the first three to keep, and to reroll the rest
low["omen of abyssal echoes"], low["preserved rib"], low["ancient rib"] = 5, 20, 40
ge, Pe, ce = setup("Helmets", "Ancestral Tiara", 82, ("suffix", "FireResistance", 4), ("suffix", "ColdAndChaosDamageResistance", 1))
e = SV.route(ge, Pe, ce, price, 300.0, ESS, runs=60)
import random
sim, it, bone = GD.Sim(Pe, random.Random(2)), GD.new_item(), None
for _ in range(4000):
    step, act, _why = e.policy.next_action(it)
    if act and act["use"] == "Reveal" and act["echoes"]:
        bone = it; break
    if act is None or not sim.apply(it, act):
        it = GD.new_item()
check(bone is not None, "the Echoes are worth it here")
say = e.policy.words(act, bone)
check("Omen of Abyssal Echoes active" in say and "first three" in say and "eroll" in say and "the new three" in say and "Chaos" in say, say)
again = e.policy._again(e.policy._before(bone), GD.unrevealed(bone)[5], bone["bone"])
opts = GD.reveal_options(Pe, e.policy._before(bone), GD.unrevealed(bone)[5], *bone["bone"], random.Random(3))
took = e.policy.choose_reveal(opts, bone, False)
check((took is None) == (min(e.policy.value(dict(e.policy._before(bone), mods=e.policy._before(bone)["mods"] + [m], desmods={m[1]})) for m in opts) > again), "the played craft rerolls by the same rule")
low.clear(); low.update(flux)
# after a bone the game's own text says "Veiled" and "Desecrated Prefix", never "unrevealed" (copied in the game, 30 Dec 2026): the helper said to use the bone again
HEAD = "Item Class: Helmets\r\nRarity: Rare\r\nTest Halo\r\nAncestral Tiara\r\n--------\r\nItem Level: 80\r\n--------\r\n"
FIRE = '{ Crafted Suffix Modifier "of the Volcano" (Tier: 3) \u2014 Elemental, Fire, Resistance }\n+31(31-35)% to Fire Resistance\r\n'
for side in ("Prefix", "Suffix"):
    read = AX.analyze_item(HEAD + FIRE + '{ %s Modifier "Veiled" }\nDesecrated %s\r\n' % (side, side), A, PO, EX)
    veiled = GD.item_from_analysis(read, Pe)
    check(GD.unrevealed(veiled) is not None and GD.unrevealed(veiled)[5] == side.lower() and GD.has_desecrated(veiled) and veiled["crafted"], ("an unrevealed modifier is read", side, read["mods"]))
    check(e.policy.next_action(veiled)[0] == "reveal" and "Well of Souls" in e.policy.words(e.policy.next_action(veiled)[1], veiled), ("the next step is to reveal it", e.policy.next_action(veiled)))
shown = AX.analyze_item(HEAD + '{ Desecrated Prefix Modifier "Pulsing" (Tier: 3) \u2014 Energy Shield }\n+44(42-47) to maximum Energy Shield\r\n', A, PO, EX)
check(GD.unrevealed(GD.item_from_analysis(shown, Pe)) is None and GD.has_desecrated(GD.item_from_analysis(shown, Pe)), "a revealed one isn't unrevealed")

# ---- a way with Gnawed bones only works up to item level 64: the step and the search say so
low["gnawed collarbone"] = 1
gg, Pg, cg = setup("Rings", "Amethyst Ring", 60, ("prefix", "IncreasedLife", 3), ("suffix", "FireResistance", 3), ("suffix", "ColdResistance", 3))
r60 = SV.route(gg, Pg, cg, price, 20.0, ESS, runs=60, use={"des", "ess"})
buy = next(s for s in GD.guide(r60, "Amethyst Ring", 60) if s["id"] == "buy")
check(r60.uses.get("Gnawed Collarbone") and " to 64" in buy["title"] and buy["ilvl_max"] == 64 and any("Gnawed Collarbone" in t for _k, t in buy["lines"]), buy)
import poe2_trade as TR
check(TR.base_query("X", 60, 64)["query"]["filters"]["misc_filters"]["filters"]["ilvl"] == {"min": 60, "max": 64} and TR.base_query("X", 60)["query"]["filters"]["misc_filters"]["filters"]["ilvl"] == {"min": 60}, "the trade search, too")
check(all(what.strip() and not what.rstrip().endswith(":") for x in (new, r60, mine) for what, _how, _odds in AP.plain_steps(GD.guide(x, "Heavy Belt", 71))), "no step without words")
pol_, log_, st_ = r60.policy, r60.policy.log, "a stage"                      # one that is never worth another orb: said once, not six times in other words
pol_.log = {("in", st_): 90, ("bin", st_): 90, ("sit", st_, 1, ()): 50, ("sit", st_, 2, ()): 40}; got = pol_._rare_lines(st_, r60); pol_.log = log_
check([k for k, _t in got] == ["when", "miss"] and "Throw all of these away" in got[1][1], got)
# ---- the game's words: modifier, prefix, suffix, open (the owner, 29 Dec 2026: "with an unwanted line", "with room only for a prefix" are confusing)
told = pol_._told
check(told((1, 1, 0, 1, 0, False)) == "You still need a prefix and a suffix, but only a prefix is open" and told((1, 0, 0, 1, 0, False)) == "You still need a prefix, and one is open"
      and told((0, 2, 0, 0, 0, False)) == "You still need 2 suffixes, but no suffix is open" and told((1, 1, 0, 0, 0, True)) == "You still need a prefix and a suffix, but no prefix or suffix is open, and a modifier on it blocks one of your stats"
      and told((2, 1, 0, 2, 1, False)) == "You still need 2 prefixes and a suffix, and all of them are open" and told((2, 1, 0, 1, 1, False)) == "You still need 2 prefixes and a suffix, but only a prefix and a suffix are open"
      and told((0, 0, 1, 0, 0, False)) == "You still need one more of the 'Any of' stats" and told((1, 1, 0, 1, 1, False)) == "You still need a prefix and a suffix, and both are open", [told(x) for x in ((1, 1, 0, 1, 0, False), (2, 1, 0, 2, 1, False))])
check(pol_._use(()) == "throw it away" and pol_._use(("Greater Exalted Orb",)) == "use a Greater Exalted Orb" and pol_._use(("Exalted Orb", "Omen of Dextral Exaltation")) == "use an Exalted Orb with the Omen of Dextral Exaltation active"
      and pol_._use((GD.forge_material(pol_.cls, "Greater"),)).startswith("mark every unwanted modifier with "), pol_._use(("Exalted Orb", "Omen of Dextral Exaltation")))
low.clear(); low.update(flux)

# ---- progress can stop it
class Stop(Exception): pass
def stop(k, n): raise Stop
try:
    SV.route(g, P, c, price, 5.0, ESS, progress=stop); check(False, "stops")
except Stop:
    check(True, "stops")
# "throw it away" only when it's always that (found by a number check, 30 Dec 2026): one in twenty was worth 27 Exalted Orbs to finish instead of 61 for a new one
pol_ = new.policy; gone_, flux_ = (), ("Blazing Flux",)
check(pol_._mostly({gone_: 100}) == "throw it away" and pol_._mostly({gone_: 95, flux_: 5}) == "usually throw it away (the live helper says when not)" == pol_._mostly({gone_: 70, flux_: 30}) and pol_._mostly({flux_: 95, gone_: 5}) == pol_._use(flux_), [pol_._mostly({gone_: 95, flux_: 5}), pol_._mostly({flux_: 95, gone_: 5})])
# a goal that only the Well of Souls gives: no blue item can have it, and the steps are still written
gw_, Pw_, cw_ = setup("Rings", "Amethyst Ring", 82, ("prefix", "AttackDamageOnLowLife", 1)); rw_ = SV.route(gw_, Pw_, cw_, price, 5.0, ESS, runs=60)
if rw_ is not None:
    st_ = GD.guide(rw_, "Amethyst Ring", 82); check(st_ and all(t.strip() for s_ in st_ for _k, t in s_["lines"] + s_.get("short", [])), "steps for a stat that only the Well gives")
check(rw_ is not None, "there is a way to it")
# a blue item with everything on it is finished: the steps must not say "throw it away" (found while translating, 30 Dec 2026)
for wants in ((("prefix", "IncreasedLife", 3), ("suffix", "FireResistance", 3)), (("prefix", "IncreasedLife", 3),)):
    gd, Pd, cd = setup("Belts", "Heavy Belt", 71, *wants); rd = SV.route(gd, Pd, cd, price, 5.0, ESS, runs=60)
    for st in GD.guide(rd, "Heavy Belt", 71):
        if st["id"] == "magic":
            for kind_ in ("lines", "short"):
                said = [t for _k, t in st[kind_]]; what = "Two of your stats: " if len(wants) == 2 else "ne of your stats: " if kind_ == "short" else "IncreasedLife"
                line_ = next((t for t in said if what in t), "")
                check("finished" in line_ and "throw it away" not in line_, (len(wants), kind_, said))
print(f"smoke_solver: {checks} checks OK ({time.time() - t0:.0f}s)")
