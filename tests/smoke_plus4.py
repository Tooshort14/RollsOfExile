"""+3 skill levels made +4 with quality (poe2_plus4): what to do, what it costs, when it can't be done. And the same on the Craft planner."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import poe2_plus4 as P4
ok = 0


def check(cond, what):
    global ok
    if not cond: raise SystemExit(f"FAIL {what}")
    ok += 1


PRICES = {"Reaver Catalyst": .3, "Sibilant Catalyst": .15, "Necrotic Catalyst": .03, P4.ESSENCE: .14, P4.SAFE: .17, "Omen of Sinistral Exaltation": .05, "Exalted Orb": .003}
mod = lambda kind, line, flags="": {"kind": kind, "lines": [line], "flags": flags}
LV = lambda k="Melee", n=3, flags="": mod("Suffix", f"+{n} to Level of all {k} Skills", flags)
LIFE, SPIRIT, MANA = mod("Prefix", "+120 to maximum Life"), mod("Prefix", "+50 to Spirit"), mod("Prefix", "+20 to maximum Mana")


def amulet(*mods, cls="Amulets", rarity="Rare", **k):
    n = sum(m["kind"] == "Prefix" for m in mods)
    return dict({"item_class": cls, "rarity": rarity, "mods": list(mods), "open": {"prefix": 3 - n, "suffix": 2}}, **k)


def plan(info, text="", prices=PRICES, wanted=lambda m: m in (LIFE, SPIRIT)): return P4.plan(info, text, prices.get, wanted)
ids = lambda p: [s["id"] for s in p["steps"]]
near = lambda a, b: abs(a - b) < 1e-9

p = plan(amulet(LV())); check(ids(p) == ["junk", "essence", "quality"] and p["kind"] == "Melee" and p["risk"] == 0, ("no prefix yet: one to throw away first", p))
check(near(p["cost"], .053 + .31 + 34 * .3) and p["steps"][2]["uses"] == {"Reaver Catalyst": 34} and p["unknown"] == [], p)
p = plan(amulet(LV(), MANA)); check(ids(p) == ["essence", "quality"] and p["risk"] == 0, ("a weak prefix goes", p))
p = plan(amulet(LV(), MANA, LIFE)); check(p["risk"] == .5 and p["at_risk"] == [LIFE], ("one of two prefixes is worth keeping", p))
p = plan(amulet(LV(), LIFE, SPIRIT, MANA)); check(abs(p["risk"] - 2 / 3) < 1e-9, p)
check(plan(amulet(LV("Spell")))["steps"][-1]["uses"] == {"Sibilant Catalyst": 34} and plan(amulet(LV("Minion")))["steps"][-1]["uses"] == {"Necrotic Catalyst": 34}, "each kind its catalyst")
frac = dict(SPIRIT, flags="fractured"); p = plan(amulet(LV(), frac)); check(ids(p) == ["junk", "essence", "quality"] and p["risk"] == 0, ("a fractured prefix can't go, so it needs another", p))
check(plan(amulet(LV(), frac, dict(LIFE, flags="fractured"), dict(MANA, flags="fractured"))) is None, "three fractured prefixes: no room")
MAXQ = mod("Prefix", "+20% to Maximum Quality (fractured)", "fractured")
p = plan(amulet(LV(), MAXQ), "Quality (Attack Modifiers): +20% (augmented)\n"); check(ids(p) == ["quality"] and p["steps"][0]["uses"] == {"Reaver Catalyst": 14}, ("the essence is on it, and 20% too", p))
check(plan(amulet(LV(), MAXQ), "Quality (Caster Modifiers): +20% (augmented)\n")["steps"][0]["uses"] == {"Reaver Catalyst": 34}, "quality of another type is replaced")
for why, info, text in (("already +4", amulet(LV(n=4), MAXQ), ""), ("+2 becomes 2.8", amulet(LV(n=2)), ""), ("no catalyst fits", amulet(LV("Trap")), ""), ("nor here", amulet(LV("Projectile")), ""), ("a ring", amulet(LV(), cls="Rings"), ""),
                        ("magic", amulet(LV(), rarity="Magic"), ""), ("corrupted", amulet(LV()), "--------\nCorrupted\n"), ("mirrored", amulet(LV(), mirrored=True), ""), ("nothing to raise", amulet(LIFE), ""),
                        ("one crafted stat an item", amulet(LV(), dict(LIFE, flags="crafted")), "")):
    check(plan(info, text) is None, (why, plan(info, text)))
some = dict(PRICES); some.pop("Reaver Catalyst"); p = plan(amulet(LV()), prices=some); check(p["cost"] is None and p["unknown"] == ["Reaver Catalyst"], ("a missing price is unknown, never free", p))
# the planner's words
said = lambda k, pre: " ".join(t for _k, t in P4.at_the_end(k, pre))
check("Reaver Catalyst" in said("Melee", []) and "+3 is safe" in said("Melee", []) and "isn't confirmed" in said("Melee", []), said("Melee", []))
check("2 of 3 times" in said("Spell", ["a", "b"]) and "Do it early" in said("Spell", ["a", "b"]) and "every time" in said("Spell", ["a", "b", "c"]), said("Spell", ["a", "b", "c"]))
# and the real planner, on a real amulet: the step stands behind "Done" (other steps point to that one by its number), only for +3 of a kind a catalyst raises, and never in Appraise's steps (it has its own)
import poe2_affixes as AX, poe2_guide as G, poe2_appraise as AP
pool_, extra = AX.ModPool(), AX.ModExtra()
one = pool_.data["Amulets"]["Crimson Amulet"]


def steps_for(*words, tiers=1, ilvl=82):
    pl, wants = G.Pool(one, ilvl, {}, extra.names, {}, (3, 3)), []
    for w in words:
        side, fam, mids = next((k[0], k[1], mids) for k, mids in AX.ladders(one).items() if (extra.names.get(mids[0]) or ["", ""])[1].endswith(w) and "/" not in extra.names[mids[0]][1])
        wants.append(G.Want(side, fam, mids[:tiers], w))
    pol = G.Policy(G.Goal([(len(wants), wants)]), pl, {}, None, "Amulets"); r = G.simulate(pol, runs=6, seed=2, price=lambda n: .01, base_price=.01)
    return G.guide(r, "Crimson Amulet", ilvl)


lm = next(m for m in one["prefix"] if (extra.names.get(m[1]) or ["", ""])[1] == "+(10-19) to maximum Life")
check(G.Pool(one, 82, {}, extra.names, {}, (3, 3)).text(lm) == "+(10-19) to maximum Life", ("a mod's words, not its type", G.Pool(one, 82, {}, extra.names, {}, (3, 3)).text(lm)))
st_ = steps_for("to Level of all Melee Skills"); four_ = [s for s in st_ if s["id"] == "plus4"]
check(len(four_) == 1 and st_[-2]["id"] == "done" and st_[-1]["id"] == "plus4" and "+4" in four_[0]["title"] and "Reaver" in str(four_[0]["lines"]) and "+3 is safe" in str(four_[0]["lines"]) and [s["n"] for s in st_[1:]] == list(range(1, len(st_))), st_[-2:])
check("Do it early" in str([s for s in steps_for("to Level of all Spell Skills", "to maximum Life") if s["id"] == "plus4"][0]["lines"]), "with a prefix he wants")
check(not [s for s in steps_for("to Level of all Trap Skills") if s["id"] == "plus4"] and not [s for s in steps_for("to maximum Life") if s["id"] == "plus4"], "no catalyst for Trap; nothing to raise")
check(not [s for s in steps_for("to Level of all Melee Skills", ilvl=60) if s["id"] == "plus4"], "+3 can't roll on this item level")
check(not any("+4" in w for w, _h, _o in AP.plain_steps(st_)), "Appraise has its own steps for it")
print(ok, "checks passed")
