# A copied item that already has a stat only an essence (or a Bloodmark) gives: the planner and its live helper have to know it. Until 0.26.1 they didn't: they took the
# +3 to Level of all Attack Skills a player had just put on for another essence's stat, and sent him to a new base (28 Dec 2026). And the essence step says what it can cost.
import os
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import re, random
import poe2_affixes as AX, poe2_guide as G
Pm, D, EX, ok = AX.ModPool(), AX.AffixData(), AX.ExtraPools() if hasattr(AX, "ExtraPools") else None, 0
a = m.App(); Pm, D, EX = a.pool, a.affixes, a.extra; ESS = G.load_essences()
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1


low = lambda stat: re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", lambda n: n[2] if n[1].startswith("-") and not n[2].startswith("-") else n[1], stat)
def copied(cls, base, blocks, ilvl=82):
    return f"Item Class: {cls}\nRarity: Rare\nVictory Bane\n{base}\n--------\nItem Level: {ilvl}\n--------\n" + "\n".join(blocks) + "\n"
def block(fam, tier, name="of the Essence", kind="Crafted "):
    return f'{{ {kind}{fam.affix} Modifier "{name}" }}\n' + "\n".join(low(x) + (" (crafted)" if kind else "") for x in fam.tiers[tier][0]["Mod"].split(" / "))

# ---- every stat that only an essence gives, on every item type, each of its strengths
seen, bad = 0, []
for cls in sorted(D.essence):
    if cls not in Pm.data: continue
    for fam in D.families(cls, essence=True):
        if not fam.essence: continue
        fits = [b for b in Pm.data[cls]]
        for i, t in enumerate(fam.tier_names()):
            base = fits[0]
            pool = G.Pool(Pm.data[cls][base], 82, EX.desecrated_pool(cls, base), EX.names, EX.blood_pool(cls, base), Pm.slots(cls, base))
            info = AX.analyze_item(copied(cls, base, [block(fam, t)]), D, Pm, EX); it = G.item_from_analysis(info, pool)
            want = G.make_essence_want([fam.tiers[x][0] for x in fam.tier_names()], fam.affix.lower(), fam.family, i + 1, fam.label(), fam.groups)
            seen += 1
            if not (len(it["mods"]) == 1 and it["mods"][0][5] == fam.affix.lower() and G.Goal([(1, [want])]).good(it["mods"][0]) and G.crafted_on(it)):
                bad.append((cls, fam.label(), t, it["mods"]))
check(seen > 100 and not bad, (seen, len(bad), bad[:5]))
print(seen, "essence-only stats known on a copied item")

# ---- his staff: the +3 is one of his stats, so there is a next step and no new base
cls, base = "Quarterstaves", "Bolting Quarterstaff"
pool = G.Pool(Pm.data[cls][base], 82, EX.desecrated_pool(cls, base), EX.names, EX.blood_pool(cls, base), Pm.slots(cls, base))
skill = next(f for f in D.families(cls, essence=True) if f.essence and f.label() == "+3 to Level of all Attack Skills")
crit = next(f for f in D.families(cls) if f.label() == "#% increased Critical Hit Chance")
def normal(fam, tier):
    tier = tier if fam.tiers.get(tier) else next(t for t in fam.tiers if fam.tiers[t]); r = fam.tiers[tier][0]; return f'{{ {fam.affix} Modifier "{r["Affix name"]}" (Tier: {tier[1:]}) }}\n{low(r["Mod"])}'
fam = lambda label: next(f for f in D.families(cls) if f.label() == label)
JUNK = [normal(fam("#% increased Physical Damage"), "T2"), normal(fam("Adds # to # Fire Damage"), "T3"), normal(fam("+# to Dexterity"), "T3")]
gem = G.make_essence_want([skill.tiers["T1"][0]], "suffix", skill.family, 1, skill.label(), skill.groups); cr = G.make_want(pool, "suffix", crit.family, 2, crit.label())
goal = G.Goal([(2, [cr, gem])])
read = lambda blocks: G.item_from_analysis(AX.analyze_item(copied(cls, base, blocks), D, Pm, EX), pool)
staff = read(JUNK + [block(skill, "T1")])
for o in ({"rtier": "Perfect", "omens": True, "fix": "annul"}, {"rtier": "Perfect", "omens": True, "fix": "whittle"}, {"rtier": "Orb", "omens": False, "fix": "annul"}):
    adv = G.advise(G._pol(goal, pool, cls, ESS, **o), staff)
    check(adv["step"] not in ("restart", "stuck") and adv["progress"] == [(1, 2)] and adv["action"], (o, adv))
check(staff["mods"][-1][2] == 72 and set(staff["mods"][-1][4]), ("with its level (Whittling goes by it) and its group", staff["mods"][-1]))
done = read(JUNK[:2] + [normal(crit, "T2"), block(skill, "T1")])
check(G.advise(G._pol(goal, pool, cls, ESS, rtier="Perfect", omens=True, fix="annul"), done)["step"] == "done", "both on it: done")
# the real staff, copied from the game (28 Dec 2026): the game calls such a stat "of the Essence"
REAL = """Item Class: Quarterstaves
Rarity: Rare
Victory Bane
Bolting Quarterstaff
--------
Physical Damage: 61-246 (augmented)
Elemental Damage: 48-65 (fire), 1-100 (lightning)
Critical Hit Chance: 10.00%
Attacks per Second: 1.35
--------
Requires: Level 78, 122 (augmented) Dex, 48 (augmented) Int
--------
Sockets: S S S 
--------
Item Level: 82
--------
Gain 5% of Damage as Extra Damage of all Elements (rune)
Gain 20% of Damage as Extra Damage of a random Element (rune)
-20% to all Elemental Resistances (rune)
50% increased Attack Damage against Rare or Unique Enemies (rune)
--------
{ Prefix Modifier "Amazon's" (Tier: 1) — Attack }
+519(451-550) to Accuracy Rating
{ Prefix Modifier "Tyrannical" (Tier: 2) — Damage, Physical, Attack }
164(155-169)% increased Physical Damage
{ Prefix Modifier "Scorching" (Tier: 5) — Damage, Elemental, Fire, Attack }
Adds 48(36-49) to 65(54-74) Fire Damage
{ Suffix Modifier "of the Remora" (Tier: 3) — Life, Physical, Attack }
Leeches 7.49(7-7.9)% of Physical Damage as Life
{ Suffix Modifier "of the Panther" (Tier: 4) — Attribute }
+24(21-24) to Dexterity
{ Crafted Suffix Modifier "of the Essence" (Tier: 1) — Attack }
+3 to Level of all Attack Skills
--------
"""
info = AX.analyze_item(REAL, D, Pm, EX); real = G.item_from_analysis(info, pool)
check([(r["kind"], r["tier"]) for r in info["mods"][:5]] == [("Prefix", 1), ("Prefix", 2), ("Prefix", 5), ("Suffix", 3), ("Suffix", 4)] and info["ilvl"] == 82, [(r["kind"], r["tier"]) for r in info["mods"]])
check(len(real["mods"]) == 6 and real["mods"][5][1] in gem.ids and real["crafted"] == {real["mods"][5][1]} and not any("unknown" in m_[1] for m_ in real["mods"]), real)
for o in ({"rtier": "Perfect", "omens": True, "fix": "annul"}, {"rtier": "Perfect", "omens": True, "fix": "whittle"}):
    adv = G.advise(G._pol(goal, pool, cls, ESS, **o), real); check(adv["step"] not in ("restart", "stuck") and adv["progress"] == [(1, 2)], adv)
# another essence's stat is still another one: only one fits
other = next(f for f in D.families(cls, essence=True) if f.essence and f.affix == "Suffix" and f.family != skill.family)
adv = G.advise(G._pol(goal, pool, cls, ESS, rtier="Perfect", omens=True, fix="annul"), read(JUNK + [block(other, other.tier_names()[0])]))
check(adv["step"] == "restart" and "only one essence" in adv["why"], ("a stat from another essence", other.label(), adv))
# a normal mod with an essence's words is still the normal one
plain = AX.analyze_item(copied(cls, base, [normal(crit, "T2")]), D, Pm, EX)["mods"][0]
check(plain["mid"] in cr.ids and plain["tier"] == 2, plain)

# ---- a Bloodforged stat
n = 0
for c in sorted(getattr(D, "blood", {})):
    if c not in Pm.data: continue
    b = next((b for b in Pm.data[c] if EX.blood_pool(c, b)), None)
    if not b: continue
    pl = G.Pool(Pm.data[c][b], 82, EX.desecrated_pool(c, b), EX.names, EX.blood_pool(c, b), Pm.slots(c, b)); ids = set(pl.blood_by_id)
    for f in D.families(c, essence=True):
        if f.bloodforged and f.tiers["T1"][0]["Mod ID"] in ids:
            it = G.item_from_analysis(AX.analyze_item(copied(c, b, [block(f, "T1", f.tiers["T1"][0]["Affix name"], "")]), D, Pm, EX), pl)
            check(it["mods"][0][1] == f.tiers["T1"][0]["Mod ID"], ("Bloodforged", c, f.label(), it["mods"])); n += 1
check(n > 10, n)

# ---- the essence step says that it can take a stat you want
def words(**o):
    res = G.simulate(G._pol(goal, pool, cls, ESS, **o), runs=60, seed=1, price=lambda x: 0.01, start=read([normal(crit, "T2")]), start_repeat=False)
    st = next(s for s in G.guide(res, base, 82) if s["id"].startswith("eo_")); return " ".join(str(x) for x in st["lines"])
t = words(rtier="Perfect", omens=True, fix="annul")
check("at random" in t and "increased Critical Hit Chance" in t and "can take" in t and re.search(r"an unwanted modifier about \d+% of the time", t), t)
t = words(rtier="Perfect", omens=False, fix="annul"); check("can take" in t and "increased Critical Hit Chance" in t, t)
only = G.Goal([(1, [gem])]); res = G.simulate(G._pol(only, pool, cls, ESS, rtier="Perfect", omens=True, fix="annul"), runs=20, seed=1, price=lambda x: 0.01)
st = [s for s in G.guide(res, base, 82) if s["id"].startswith("eo_")]; check(st and "can take" not in str(st[0]["lines"]), "nothing else you want on that side: no warning")
# ---- the live helper: the chance is about what this use can really take, and what else it can take is named
pol_ = lambda **o: G._pol(goal, pool, cls, ESS, **o)
two = read([normal(crit, "T2"), normal(fam("+# to Dexterity"), "T2")]); adv = G.advise(pol_(rtier="Perfect", omens=True, fix="annul"), two)
check(adv["step"] == "eo_suffix" and adv["chance"] == 0.5 and adv["risk"] == ["#% increased Critical Hit Chance"], ("his staff before the essence", adv))
full = read(JUNK + [normal(fam("#% increased Attack Speed"), "T1"), block(skill, "T1")]); full["mods"][0] = full["mods"][0][:2] + (9,) + full["mods"][0][3:]        # a junk line of a low level
adv = G.advise(pol_(rtier="Perfect", omens=True, fix="whittle"), full)
check(adv["step"] == "whittle" and adv["chance"] == 1.0 and adv["risk"] == [], ("a full side", adv))
adv = G.advise(pol_(rtier="Perfect", omens=True, fix="annul"), full); check(adv["step"].startswith("annul") and adv["risk"] == (["+3 to Level of all Attack Skills"] if adv["action"].get("side") == "suffix" else []), adv)
check(G.advise(pol_(rtier="Perfect", omens=True, fix="annul"), read([normal(crit, "T2")]))["risk"] == [], "nothing is taken: no risk")
print("OK smoke_own_essence:", ok, "checks passed")
