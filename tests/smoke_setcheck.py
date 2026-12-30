# "Does the whole set fit?" on My build (poe2_setcheck.py, 30 Dec 2026): the resistances, attributes and Spirit of all pieces of a stage together, what the items and the skills
# need, uniques as they drop today, the player's own items, what a refund costs. The page itself is in window_setcheck.py, in both editions. Items and builds here are made up.
# Run: python tests/smoke_setcheck.py
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import poe2_pobcraft as PC, poe2_setcheck as SC
ok = 0


def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1


data, bases = SC.load(), PC.load_base_stats()
# ---- the data: today's version of every unique, on a base the game has
check(len(data["uniques"]) > 450 and len(data["gems"]) > 1000 and len(data["gold"]) == 100, "all of them")
check([n for n, u in data["uniques"].items() if u["b"] not in bases and u["b"] != "Timeless Jewel"] == [], "a unique whose base isn't known")
check(not [l for u in data["uniques"].values() for l in u["l"] + u.get("o", []) if "{" in l or "}" in l or not l or l.startswith(("Variant", "Version", "Selected", "Source"))], "only stats are lines")
sun = data["uniques"]["Sunsplinter"]
check(sun["b"] == "Array Buckler" and "+(1-2) to Level of all Fire Skills" in sun["l"] and not any("3 to Level" in l for l in sun["l"]), ("since 1.0 no +3 any more", sun))
check(data["uniques"]["Beetlebite"]["b"] == "Threaded Shoes", "a base that changed with a version")
check(data["gold"][88] == 4829, "seen in the game at level 89")

# ---- what a line adds: the lowest roll of a range
add = lambda *l: {k: v for k, v in SC.adds(l)[0].items() if v}
check(add("+31% to Cold Resistance", "+(20-30)% to Fire Resistance") == {"Cold": 31, "Fire": 20}, add("+(20-30)% to Fire Resistance"))
check(add("+13% to Lightning and Chaos Resistances") == {"Lightning": 13, "Chaos": 13}, "two at once")
check(add("+(7-10)% to all Elemental Resistances") == {"Fire": 7, "Cold": 7, "Lightning": 7}, "all three")
check(add("-(15-10)% to Fire Resistance", "+(-30-30)% to Cold Resistance", "-10% to all Elemental Resistances") == {"Fire": -25, "Cold": -40, "Lightning": -10}, add("-(15-10)% to Fire Resistance", "+(-30-30)% to Cold Resistance"))
check(add("+(10-20) to Strength and Dexterity", "+5 to all Attributes", "+30 to Spirit") == {"Str": 15, "Dex": 15, "Int": 5, "Spirit": 30}, "attributes")
check(add("+(1-3)% to Maximum Fire Resistance", "+1% to all Maximum Elemental Resistances", "+2% to all maximum Resistances") == {"MaxFire": 4, "MaxCold": 3, "MaxLightning": 3, "MaxChaos": 2}, "the maximum is something else")
got, left = SC.adds(["+(8-10)% to all Elemental Resistances per Socket filled", "Allies in your Presence have +(11-18)% to all Elemental Resistances", "(5-15)% increased Strength",
                     "Minions have +(17-23)% to Chaos Resistance", "+80 to maximum Mana", "25% chance to Intimidate Enemies for 4 seconds on Hit", "Enemies you Curse have -(8-5)% to Chaos Resistance"])
check(not any(got.values()) and left == ["+(8-10)% to all Elemental Resistances per Socket filled", "(5-15)% increased Strength"], ("what can't be added is named, others' resistances aren't his", got, left))

# ---- a guide's item: its base's own stats belong to it, a unique's come from the data
def item(slot, rar, name, base, *mods):
    i = PC.PobItem(slot, f"Rarity: {rar}\n{name}\n{base}\nImplicits: 0\n" + "\n".join(mods)); i.short = True          # as from a build file
    return i
ring = SC.guide_piece(item("Ring 1", "RARE", "Prismatic Ring", "Prismatic Ring", "+31% to Cold Resistance"), data, bases)
check(ring.got["Cold"] == 38 and ring.got["Fire"] == 7 and ring.src == "guide", ring.got)
robe = SC.guide_piece(item("Body Armour", "RARE", "Vile Robe", "Vile Robe", "+30 to Spirit"), data, bases)
check(robe.need == {"Int": 121, "level": 65} and robe.got["Spirit"] == 30, (robe.need, robe.got))
check(SC.guide_piece(item("Body Armour", "RARE", "Vile Robe", "Vile Robe", "35% reduced Attribute Requirements"), data, bases).need["Int"] == 78, "121 x 0.65 = 78.65")
buck = SC.guide_piece(item("Weapon 2", "UNIQUE", "Sunsplinter (any kind)", "Sunsplinter (any kind)"), data, bases)
check(buck.name == "Sunsplinter" and buck.need == {"Dex": 83, "level": 59} and buck.got["MaxFire"] == 1 and buck.src == "unique", (buck.name, buck.need, buck.got))
check(SC.guide_piece(item("Helmet", "UNIQUE", "The Vertex (equipment)", "The Vertex (equipment)"), data, bases).name == "The Vertex", "what a guide writes behind the name")
odd = SC.guide_piece(item("Helmet", "UNIQUE", "No Such Hat", "No Such Hat"), data, bases)
check(odd.unknown and not any(odd.got.values()), "a unique nobody knows is unknown, not zero")
amu = SC.guide_piece(item("Amulet", "UNIQUE", "Fireflower", "Fireflower"), data, bases)
check(amu.got["Spirit"] == 10 and amu.need["level"] == 52, (amu.got, amu.need))
full = SC.guide_piece(item("Amulet", "UNIQUE", "Fireflower", "Solar Amulet", "+13 to Spirit"), data, bases)
check(full.got["Spirit"] == 13, "a Path of Building code has the unique's own numbers")
scep = SC.guide_piece(item("Weapon 1", "RARE", "Rattling Sceptre", "Rattling Sceptre", "50% increased Spirit"), data, bases)
check(scep.got["Spirit"] == 150, scep.got)

# ---- the player's own item, copied in the game (with or without the modifier descriptions)
MINE = """Item Class: Rings
Rarity: Rare
Doom Loop
Prismatic Ring
--------
Requires: Level 57
--------
Item Level: 78
--------
{ Implicit Modifier — Elemental, Fire, Cold, Lightning, Resistance }
+8(7-10)% to all Elemental Resistances (implicit)
--------
{ Suffix Modifier "of the Fox" (Tier: 3) — Attribute }
+29(28-30) to Dexterity
{ Desecrated Suffix Modifier "of Light" (Tier: 2) — Lightning, Resistance }
+37(36-40)% to Lightning Resistance (desecrated)
"""
p = SC.own_piece(MINE, item("Ring 1", "RARE", "Prismatic Ring", "Prismatic Ring", "+31% to Cold Resistance"))
check(p.got == dict(p.got, Fire=8, Cold=8, Lightning=45, Dex=29) and p.need == {"level": 57} and p.name == "Doom Loop" and p.src == "own", (p.got, p.need, p.name))
HAT = "Item Class: Bucklers\r\nRarity: Unique\r\nSunsplinter\r\nArray Buckler\r\n--------\r\nEvasion Rating: 300 (augmented)\r\n--------\r\nRequires: Level 59, 83 (unmet) Dex\r\n--------\r\nSockets: S\r\n--------\r\n+13% to Chaos Resistance (rune)\r\n"
p = SC.own_piece(HAT, item("Weapon 2", "UNIQUE", "Sunsplinter", "Sunsplinter"))
check(p.got["Chaos"] == 13 and p.need == {"level": 59, "Dex": 83}, (p.got, p.need))
p = SC.own_piece("Item Class: Sceptres\nRarity: Rare\nDoom Rod\nRattling Sceptre\n--------\nSpirit: 135 (augmented)\n--------\nRequires: Level 78, 122 (augmented) Dex, 48 (augmented) Int\n--------\n35% increased Spirit\n",
                 item("Weapon 1", "RARE", "x", "Rattling Sceptre"))
check(p.got["Spirit"] == 135 and p.need == {"level": 78, "Dex": 122, "Int": 48}, ("the item's own number has its increase in it", p.got, p.need))
check(SC.wrong_place("Item Class: Rings\nRarity: Rare\nA\nRuby Ring\n", "Helmet") == "a Ring doesn't go there: this place is for a Helmet", SC.wrong_place("Item Class: Rings\n", "Helmet"))
check(SC.wrong_place(MINE, "Ring 2") == "" and SC.wrong_place(HAT, "Weapon 2") == "" and SC.wrong_place("Item Class: Body Armours\n", "Body Armour") == "", "the right places")
check(SC.wrong_place("just some text", "Helmet") == "there is no item on the clipboard" and SC.wrong_place("", "Helmet") == "there is no item on the clipboard", "nothing copied")

# ---- what the skills need: 5 of its attribute for every support gem, and the Spirit
G = "Metadata/Items/Gems/"
FILE = {"name": "Cheap - [1.0] Made Up", "inventory_slots": [{"inventory_id": "Helm1", "additional_text": "Ancestral Tiara\n1. +36% to Fire Resistance"}],
        "skills": [{"id": G + "SkillGemArchmage", "support_skills": [{"id": G + "SupportGemLightningMastery"}]}, {"id": G + "SkillGemManaRemnants", "support_skills": []},
                   {"id": G + "SkillGemDespair", "support_skills": [{"id": G + "SupportGemLifetap"}, {"id": G + "SupportGemNobodyKnows"}]}]}
b = PC.PlannerBuild([("cheap.build", json.dumps(FILE))])
s = SC.skills_need(b.stages[0].skills, data, 89)
check(s["open"] == [] and s["supports"] == {"Str": (1, 5), "Int": (1, 5)} and s["spirit"] == [("Archmage", 100), ("Mana Remnants", 30)] and s["unknown"] == ["SupportGemNobodyKnows"], s)
check(s["gem_level"] == 19 and s["gems"] == {"Int": 147}, ("(5 + 81 x 1.7) + 4 at level 19, which needs character level 84", s))
check(SC.skills_need([(G + "SkillGemBlasphemy", 18, [], 1)], data, 89)["gems"] == {"Int": 137} and SC.skills_need([(G + "SkillGemBlasphemy", None, [], None)], data, 80)["gems"] == {"Int": 137},
      ("read in the game on 30 Dec 2026: gem level 18 needs level 78 and 137 Int. A half goes up", SC.skills_need([(G + "SkillGemBlasphemy", 18, [], 1)], data, 89)))
check(SC.skills_need([], data, 89) is None and SC.skills_need(b.stages[0].skills, data, None)["gems"] == {}, "no skills in it, no level")
code = """<PathOfBuilding2><Build level="70" className="Witch"/><Skills activeSkillSet="1"><SkillSet id="1"><Skill enabled="true"><Gem enabled="true" gemId="%sSkillGemArchmage" level="10"/>
<Gem enabled="true" gemId="%sSupportGemLifetap" level="1"/></Skill><Skill enabled="false"><Gem enabled="true" gemId="%sSkillGemManaRemnants" level="1"/></Skill></SkillSet></Skills>
<Items activeItemSet="1"><Item id="1">Rarity: RARE\nX\nVile Robe\nImplicits: 0\n+20%% to Fire Resistance</Item><ItemSet id="1"><Slot name="Body Armour" itemId="1"/></ItemSet></Items></PathOfBuilding2>""" % (G, G, G)
from poe2_build import encode
s = SC.skills_need(PC.PobBuild(encode(code)).stages[0].skills, data, 70)
check(s["supports"] == {"Str": (1, 5)} and s["spirit"] == [("Archmage", 100)], ("a code's skills too, without the ones that are off", s))

# ---- what the check before the release found (30 Dec 2026)
import time
S = lambda *k, lv=89: SC.skills_need(list(k), data, lv)
one = lambda name: next(i for i, g in data["gems"].items() if g["n"] == name)
s = S((one("Archmage"), None, [one("Mysticism II")], 1))
check(s["spirit"] == [("Archmage", 130)] and s["supports"] == {k: v for k, v in s["supports"].items() if v[0] == 1}, ("a support's Spirit belongs to its skill, once", s))
gem = lambda i, lv=1, n=1: f'<Gem enabled="true" gemId="{i}" level="{lv}" count="{n}"/>'
coded = lambda *g: PC.PobBuild(encode(f'<PathOfBuilding2><Build level="70" className="Witch"/><Skills activeSkillSet="1"><SkillSet id="1"><Skill enabled="true">{"".join(g)}</Skill></SkillSet></Skills>'
                                       '<Items activeItemSet="1"><Item id="1">Rarity: RARE\nX\nVile Robe\nImplicits: 0\n+20% to Fire Resistance</Item><Item id="2">Rarity: RARE\nY\nRattling Sceptre\nLevelReq: 78\nImplicits: 0\n+9 to Spirit</Item>'
                                       '<ItemSet id="1"><Slot name="Body Armour" itemId="1"/><Slot name="Weapon 1 Swap" itemId="2"/></ItemSet></Items></PathOfBuilding2>')).stages[0]
two_ = coded(gem(one("Archmage"), 10), gem(one("Mysticism II")), gem(one("Lifetap")))
s = SC.skills_need(two_.skills, data, 70)
check(s["spirit"] == [("Archmage", 130)] and len(two_.skills) == 1 and sum(n for n, _p in s["supports"].values()) == 2, ("two supports in a code are still supports", two_.skills, s))
s = SC.skills_need(coded(gem(one("Skeletal Sniper"), 18, 8)).skills, data, 89)
check(s["spirit"] == [("8 x Skeletal Sniper", 240)] and not s["open"], ("30 for each of them", s))
s = S((one("Skeletal Sniper"), None, [], None))
check(s["spirit"] == [("Skeletal Sniper", 30)] and SC.skills_need(coded(gem(one("Skeletal Sniper"), 5, 2)).skills, data, 89)["spirit"] == [("2 x Skeletal Sniper", 74)] and s["open"] == ["Skeletal Sniper"], ("a build file doesn't say how many: at least one", s))
check(S((one("Blasphemy"), None, [], None))["open"] == ["Blasphemy"] and S((one("Companion: {0}"), None, [], 1))["open"], "some skills take Spirit by what is in them: never nothing")
check(S((one("Archmage"), None, [one("Heightened Curse"), one("Find Weakness")], None))["spirit"] == [("Archmage", 168)], ("100 x 1.4 x 1.2", S((one("Archmage"), None, [one("Heightened Curse"), one("Find Weakness")], None))["spirit"]))
check([i.name for i in two_.swap] == ["Y"] and len(two_.items) == 1, "a code's second weapon set is there for what it needs")
p = SC.guide_piece(two_.swap[0], data, bases); check(not p.worn and p.need["level"] == 78, ("and its LevelReq", p.need))
U = lambda name, slot="Helmet": SC.guide_piece(item(slot, "UNIQUE", name, name), data, bases)
P = lambda slot, *m, base="Vile Robe", name="Guide": SC.guide_piece(item(slot, "RARE", name, base, *m), data, bases)
rich = dict(Fire=75, Cold=75, Lightning=75, Chaos=0, Str=300, Dex=300, Int=300, Spirit=200)
arch = S((one("Archmage"), None, [], None))
r = SC.fit([U("Veil of the Night")], rich, arch, {}, 89)
check(r["total"]["Fire"] is None and r["miss"]["Fire"] is None and not r["fits"] and any("no Elemental Resistances" in l for l in r["odd"]) and r["total"]["Spirit"] == 200, (r["total"], r["odd"]))
r = SC.fit([U("Kaom's Heart", "Body Armour")], rich, arch, {}, 89)
check(r["total"]["Spirit"] is None and not r["fits"], ("You have no Spirit", r["total"], r["odd"]))
r = SC.fit([U("The Vertex"), P("Body Armour")], dict(rich, Int=20), None, {}, 89)
check(r["miss"]["Int"] is None and any("no Attribute Requirements" in l for l in r["odd"]), ("nothing to buy for a need that isn't there", r["miss"], r["odd"]))
check(SC.fit([U("Solus Ipse"), P("Body Armour")], rich, arch, {}, 89)["miss"]["Int"] is None, "its 25% more isn't worked out: unknown")
check(SC.fit([U("Kalandra's Touch", "Ring 1")], dict(rich, Fire=0), arch, {}, 89)["miss"]["Fire"] is None, "it copies the other ring")
r = SC.fit([P("Body Armour", "(5-15)% increased Strength")], rich, arch, {}, 89); check(r["fits"], ("only more of it can't hurt", r["odd"]))
check(SC.touches("Legacy of Ruby") == (set(SC.RESISTANCES), False) and SC.adds(["1% increased Spirit Reservation Efficiency of Buff Skills per 100 Maximum Life"])[1], "what a Mageblood can bring, and less Spirit in use")
for off in ("Ice Crystals have (-3-3)% reduced maximum Life per 5% Cold Resistance you have", "Regenerate 2 Life per second for every 10 Intelligence", "Enemies you Curse have -(8-5)% to Chaos Resistance", "Critical Hits ignore Enemy Monster Elemental Resistances", "Damage Penetrates 10% Elemental Resistances", "1% increased Attack Speed per 20 Dexterity",
            "Minions have +(17-23)% to Chaos Resistance", "Allies in your Presence have +(11-18)% to all Elemental Resistances", "Lightning Resistance does not affect Lightning damage taken"):
    check(SC.adds([off])[1] == [], (off, "says nothing about his own numbers"))
# unknown is never "It fits"
check(not SC.fit([P("Body Armour")], rich, None, {}, 89)["fits"] and SC.fit([P("Body Armour")], rich, None, {}, 89)["nothing"], "no skills in the build: nothing is missing, but it isn't sure")
check(not SC.fit([P("Body Armour")], rich, dict(arch, unknown=["SupportGemX"]), {}, 89)["fits"] and not SC.fit([P("Body Armour")], rich, S((one("Blasphemy"), None, [], None)), {}, 89)["fits"], "unknown gems, open Spirit")
check(not SC.fit([P("Body Armour")], rich, arch, {}, None)["fits"], "his level isn't known")
p = P("Helmet", "+30% to Fire Resistance", base="Any Helmet"); r = SC.fit([p], rich, arch, {}, 89)
check(p.got["Fire"] == 30 and not r["fits"] and r["lost"] == ["Guide"], ("a base nobody knows: its stats count, what it needs isn't known", r["lost"]))
# his own Spirit goal is what stays free (Upgrades: "Free Spirit")
check(SC.fit([P("Body Armour")], rich, arch, {"Spirit": 30}, 89)["need"]["Spirit"] == 130 and SC.fit([P("Body Armour")], rich, None, {"Spirit": 30}, 89)["need"]["Spirit"] == 30, "100 in use and 30 free")
# a Flux only where it works
base_ = dict(rich, Fire=50, Cold=120)
flux = lambda *pp, b=base_: [t for t in SC.help_lines(SC.fit(list(pp), b, arch, {}, 89), list(pp)) if "Flux" in t]
tag = lambda *m: SC.guide_piece(PC.PobItem("Gloves", "Rarity: RARE\nGuide\nGrim Gloves\nImplicits: 0\n" + "\n".join(m)), data, bases)
check(flux(P("Gloves", "+36% to Cold Resistance", base="Grim Gloves")), "36 for 25: also after the new roll")
check(not flux(P("Gloves", "+28% to Cold Resistance", base="Grim Gloves")), "28 can become 26... or 24 on another tier: too close to 25")
check(not flux(tag("{rune}+36% to Cold Resistance")) and not flux(tag("{fractured}+36% to Cold Resistance")) and not flux(tag("+36% to Cold Resistance", "Corrupted")), "not a rune's, a fractured one or a corrupted item")
own = lambda t: SC.own_piece("Item Class: Gloves\nRarity: Rare\nMine\nGrim Gloves\n--------\nRequires: Level 65, 80 Int\n--------\n" + t, item("Gloves", "RARE", "x", "Grim Gloves"))
check(flux(own("{ Suffix Modifier \"of X\" (Tier: 2) — Cold }\n+36(36-40)% to Cold Resistance")) and not flux(own("{ Fractured Suffix Modifier \"of X\" (Tier: 2) — Cold }\n+36(36-40)% to Cold Resistance"))
      and not flux(own("{ Implicit Modifier }\n+36(36-40)% to Cold Resistance")) and not flux(own("+36% to Cold Resistance (rune)")) and not flux(own("+36% to Cold Resistance\n--------\nCorrupted")), "his own item, the same")
both = flux(P("Gloves", "+36% to Cold Resistance", base="Grim Gloves"), b=dict(rich, Fire=50, Lightning=50, Cold=150)); check(len(both) == 1, ("one modifier can't become two", both))
check(not any("Greater" in t for t in SC.help_lines(SC.fit([P("Body Armour")], dict(rich, Fire=60), arch, {}, 25), [])), "Greater Runes need level 30")
# codes: a magic item's name isn't its base, a ring's catalyst, a base that comes in three kinds
m = SC.guide_piece(PC.PobItem("Weapon 1", "Rarity: MAGIC\nBrilliant Rattling Sceptre of the Fox\nImplicits: 0\n30% increased Spirit"), data, bases); check(m.got["Spirit"] == 130, m.got)
check(SC.guide_piece(PC.PobItem("Ring 1", "Rarity: RARE\nG\nRuby Ring\nImplicits: 0\n+30% to Fire Resistance"), data, bases).got["Fire"] == 30, "a code says its implicits: none is none")
check(PC.PlannerBuild([("x.build", json.dumps(FILE))]).stages[0].items[0].short, "a build file doesn't")
c = SC.guide_piece(PC.PobItem("Ring 1", "Rarity: RARE\nG\nRuby Ring\nCatalyst: Xoph's\nCatalystQuality: 20\nImplicits: 0\n+30% to Fire Resistance"), data, bases); check(any("catalyst" in n for n in c.notes), c.notes)
k = P("Ring 1", base="Two-Stone Ring"); check(k.got["Fire"] == 0 and k.notes, ("fire and cold, or one of two other pairs", k.got, k.notes))
check(data["uniques"]["Atziri's Disdain"]["l"][0] == "+(60-100) to maximum Mana" and "Crafted: true" not in data["uniques"]["The Unborn Lich"]["l"], "as they drop today")
check(SC.wrong_place("Item Class: Stackable Currency\nRarity: Currency\nExalted Orb\n", "Weapon 1") and not SC.wrong_place("Item Class: Wands\n", "Weapon 1"), "an orb isn't a weapon")
# the second look at it
two_f = [P("Gloves", "+36% to Cold Resistance", base="Grim Gloves"), P("Boots", "+36% to Cold Resistance", base="Sekhema Sandals")]
check(len(flux(*two_f, b=dict(rich, Fire=55, Lightning=55, Cold=43))) == 1 and len(flux(*two_f, b=dict(rich, Fire=55, Lightning=55, Cold=80))) == 2, "40 to spare is enough for one Flux, 77 for two")
war = lambda n: SC.skills_need(coded(gem(one("Skeletal Warrior"), 18, n)).skills, data, 89)["spirit"]
check([sum(x for _n, x in war(n)) for n in (1, 2, 3, 5)] == [0, 0, 20, 60], ("the first two are free", war(3), war(5)))
s = S((one("Skeletal Warrior"), None, [], None)); check(s["spirit"] == [] and s["open"] == ["Skeletal Warrior"], s)
r = SC.fit([P("Ring 1", "+30% to Fire Resistance", base="Two-Stone Ring")], dict(rich, Fire=20, Str=0), arch, {}, 89); check(r["miss"]["Fire"] is None, "its base can be the fire that is missing")
r = SC.fit([c], dict(rich, Fire=20, Cold=20), arch, {}, 89); check(r["miss"]["Fire"] is None and r["miss"]["Cold"] == 55, "its catalyst can be what is missing")
check(SC.touches("Strength can satisfy other Attribute Requirements of Melee Weapons and Melee Skills")[0] == set(SC.ATTRIBUTES), "any attribute")
check(SC.adds(["(15-25)% increased Reservation Efficiency of Minion Skills"])[1] and SC.touches("(15-25)% increased Reservation Efficiency of Minion Skills") == ({"Spirit"}, False), "less Spirit in use")
r = SC.fit([P("Body Armour")], rich, S((one("Blasphemy"), None, [], None)), {}, 89); check(r["need"]["Spirit"] == 0 and r["miss"]["Spirit"] is None, "it needs some: not a dash")
# a text made to hurt: quick, and never a crash
t0 = time.time()
for bad in ("+" + "1" * 200000, "1" * 200000 + "% to fire resistance", "+(" * 90000, "+5% to " + "fire and " * 40000 + "cold resistance", "+(1-" * 60000):
    SC.adds([bad]); SC.guide_piece(item("Helmet", "RARE", bad, bad, bad), data, bases); SC.own_piece("Item Class: Helmets\nRarity: Rare\nA\nB\nRequires: " + bad + "\n" + bad, item("Helmet", "RARE", "a", "b"))
check(PC.PobItem("Helmet", "Rarity: RARE\nA\nVile Robe\nImplicits: 0\n+" + "1" * 400000 + "\n+5 to Spirit").mods == [("+5 to Spirit", set())], "a build's items never have such a line")
check(time.time() - t0 < 3, ("long lines take no time", time.time() - t0))
check(SC.adds(["+" + "9" * 280 + " to Spirit"])[0].get("Spirit", 0) == 0 and "isn't an item" in SC.wrong_place("Item Class: Rings\n" + "x" * 20000, "Ring 1"), "nor do silly numbers count")
pob = lambda skills="", more="": encode(f'<PathOfBuilding2><Build level="70" className="Witch"/>{skills}<Items activeItemSet="1"><Item id="1">Rarity: RARE\nX\nVile Robe\nImplicits: 0\n+20% to Fire Resistance</Item>'
                                       f'<ItemSet id="1"><Slot name="Body Armour" itemId="1"/></ItemSet></Items>{more}</PathOfBuilding2>')
sup, act = gem(one("Lifetap")), gem(one("Archmage"))
in_set = lambda x: f'<Skills activeSkillSet="1"><SkillSet id="1">{x}</SkillSet></Skills>'
for what_, code_ in (("20,000 supports beside 20,000 skills", pob(in_set(f'<Skill enabled="true">{sup * 20000}{act * 20000}</Skill>'))), ("40,000 skills", pob(in_set(f'<Skill enabled="true">{act}</Skill>' * 40000))),
                     ("one jewel in 6,000 sockets", pob("", '<Tree activeSpec="1"><Spec title="x"><Sockets>' + '<Socket itemId="1"/>' * 6000 + "</Sockets></Spec></Tree>"))):
    t1 = time.time(); st_ = PC.PobBuild(code_).stages[0]; pieces_ = [SC.guide_piece(i, data, bases) for i in st_.items]; SC.fit(pieces_, rich, SC.skills_need(st_.skills, data, 89), {}, 89)
    check(time.time() - t1 < 2 and len(st_.skills) <= PC.SKILLS and len(st_.items) <= 100, (what_, time.time() - t1, len(st_.skills), len(st_.items)))
for bad in ("T" * 400000, "a\n" * 5000, " " * 300000 + "x", "{" * 300000, "Early maps {2}"):
    t1 = time.time(); a_ = bad.replace("\n", "&#10;")
    b_ = PC.PobBuild(encode(f'<PathOfBuilding2><Build level="70" className="{a_}"/><Skills activeSkillSet="1"><SkillSet id="1" title="{a_}"><Skill>{act}</Skill></SkillSet></Skills><Items activeItemSet="1"><Item id="1">Rarity: RARE\nX\n'
                             f'Vile Robe\nImplicits: 0\n+20% to Fire Resistance</Item><ItemSet id="1" title="{a_}"><Slot name="Body Armour" itemId="1"/></ItemSet></Items><Tree activeSpec="1"><Spec title="{a_}"><Sockets><Socket itemId="1"/>'
                             '</Sockets></Spec></Tree></PathOfBuilding2>'))
    f_ = PC.PlannerBuild([("x.build", json.dumps(dict(FILE, name=bad)))], bad)
    names_ = [b_.cls, f_.cls, b_.stages[0].title, f_.stages[0].title]
    check(time.time() - t1 < 1 and all(len(n) <= 80 and "\n" not in n for n in names_) and len(b_.stages[0].skills) == 1 and len(b_.stages[0].items) == 2, (bad[:12], time.time() - t1, [n[:20] for n in names_]))
check(b_.stages[0].title == "Early maps", b_.stages[0].title)
t1 = time.time(); check(len(PC.PobItem("Helmet", "Rarity: RARE\nA\nVile Robe\nImplicits: 0\n" + ("+5 to Spirit " + "x" * 400 + "\n") * 5000).mods) <= PC.LINES and time.time() - t1 < 1, "thousands of lines on one item")
many_ = PC.PlannerBuild([("x.build", json.dumps(dict(FILE, skills=[{"id": G + "SkillGemArchmage", "support_skills": [{"id": G + "SupportGemLifetap"}] * 5000}] + [{"id": G + "SkillGemArchmage"}] * 5000)))]).stages[0]
check(len(many_.skills) <= PC.SKILLS and len(many_.skills[0][2]) <= PC.GEMS, "a build file, too")
odd_ = PC.PlannerBuild([("x.build", json.dumps(dict(FILE, skills=[{"id": 5}, {"id": ["a"]}, {"id": G + "SkillGemArchmage", "support_skills": [{"id": 7}, "x", None]}, 3])))]).stages[0]
check([k[0] for k in odd_.skills] == [G + "SkillGemArchmage"] and odd_.skills[0][2] == [], ("only names are gems", odd_.skills))

# ---- altogether
stage = [item("Helmet", "RARE", "Ancestral Tiara", "Ancestral Tiara", "+36% to Fire Resistance", "+31% to Cold Resistance"), item("Weapon 2", "UNIQUE", "Sunsplinter", "Sunsplinter"),
         item("Belt", "RARE", "Heavy Belt", "Heavy Belt", "+84% to Cold Resistance", "+36% to Fire Resistance", "+120% to Lightning Resistance"),
         item("Weapon 1 Swap", "RARE", "Rattling Sceptre", "Rattling Sceptre", "+50% to Fire Resistance")]
pieces = [SC.guide_piece(i, data, bases) for i in stage]
r = SC.fit(pieces, {"Fire": -10, "Cold": -10, "Lightning": -10}, SC.skills_need(b.stages[0].skills, data, 89), {}, 89)
check(r["set"]["Fire"] == 72 and r["total"]["Fire"] == 62 and r["need"]["Fire"] == 75 and r["miss"]["Fire"] == 13, ("the swap weapon isn't worn at the same time", r["set"], r["total"]))
check(r["total"]["Dex"] is None and r["miss"]["Dex"] is None and r["need"]["Dex"] == 83, "without his own numbers it's unknown, never 0")
check(r["miss"]["Lightning"] == 0 and r["need"]["Chaos"] is None and r["miss"]["Chaos"] is None, "Chaos has no number it has to be")
check(r["need"]["Spirit"] == 130 and r["need"]["Int"] == pieces[0].need["Int"] and not r["fits"] and set(r["unknown"]) == {"Str", "Dex", "Int", "Spirit"}, (r["unknown"], r["need"]))
check(r["level"] == (80, "Ancestral Tiara"), r["level"])
all_ = {"Fire": 13, "Cold": 0, "Lightning": 0, "Chaos": 0, "Str": 300, "Dex": 300, "Int": 300, "Spirit": 130}
r = SC.fit(pieces, all_, SC.skills_need(b.stages[0].skills, data, 89), {}, 89)
check(r["nothing"] and not r["fits"] and not r["unknown"], "nothing missing, but one gem of it isn't known")
r = SC.fit(pieces, all_, SC.skills_need(b.stages[0].skills[:2], data, 89), {}, 89)
check(r["fits"], (r["miss"], r["odd"]))
r = SC.fit(pieces, dict(all_, Fire=-10), None, {"Fire": 80, "spare": 5, "Spirit": 40, "Chaos": 30}, 89)
check(r["need"]["Fire"] == 85 and r["need"]["Chaos"] == 30 and r["need"]["Spirit"] == 40, ("his own goals from Upgrades count", r["need"]))

check(r["max"]["Fire"] == 1 and SC.highest(r) == {"Fire": 76, "Cold": 76, "Lightning": 76}, ("what counts at most with this set: the buckler's lowest roll is 1% each", SC.highest(r)))

# ---- what helps
two = pieces + [SC.guide_piece(item("Gloves", "RARE", "Grim Gloves", "Grim Gloves", "+30% to Cold Resistance", "+80 to maximum Mana"), data, bases)]
r = SC.fit(two, dict(all_, Fire=-10, Str=300, Dex=70), None, {}, 89)
tips = SC.help_lines(r, two)
check(any("Blazing Flux" in t and "+30% to Cold Resistance" in t and "Grim Gloves" in t for t in tips), ("70 more Cold than it needs, and this one is the only element on the gloves", tips))
check(not any("Ancestral Tiara" in t for t in tips), "the Tiara has Fire already: a Flux can't make a second one")
tips = SC.help_lines(SC.fit(pieces, dict(all_, Fire=-10, Dex=70), None, {}, 89), pieces)
check(not any("Ancestral Tiara" in t or "Belt" in t for t in tips), ("no item where it is sure", tips))
check("For 13% Fire Resistance: one Greater Desert Rune in a free armour socket (18%)." in tips, tips)
check(any("Greater Adept Rune" in t and "12" in t and "For 13 Dexterity" in t and "two Greater Adept Runes in free armour sockets (12 each)" in t and "three attribute passives" in t for t in tips), ("13 short: two of 12, or three passives of 5", tips))
check(tips[0].startswith("The elements together are enough: Cold has 40% and Lightning has 45% more than needed.") and "take Fire instead of Cold or Lightning." in tips[0], ("other elements, not more of them", tips))
r = SC.fit(pieces, dict(all_, Fire=-90), None, {}, 89)
check(r["miss"]["Fire"] == 93 and not any("together" in t for t in SC.help_lines(r, pieces)), "85 to spare isn't enough for 93")
check(SC.help_lines(SC.fit(pieces, all_, None, {}, 89), pieces) == [], "nothing missing, nothing to say")
check(SC.refund(89, data) == 4829 and SC.refund(None, data) is None and SC.refund(101, data) is None, "what one passive costs")
check(SC.load("/nowhere.json") == {} and SC.guide_piece(stage[1], {}, bases).unknown, "an older updater left the file out: unknown, no crash")
bare_ = SC.without_gear(open(os.path.join(ROOT, "tests", "builds", "spark_027.xml"), encoding="utf-8").read())
again = PC.PobBuild(encode(bare_))
check(not again.stages and again.level == 80 and "<Tree" in bare_ and "SparkPlayer" in bare_, "the character with everything taken off, the passives and skills stay")
print(ok, "checks of the module passed")

# ---- the page in a real window, in both editions
sys.path.insert(0, os.path.join(ROOT, "tests"))
import own_screen
screen = own_screen.before("1300x1000")
if screen is None:
    print("no screen for the page: not checked")
else:
    for edition in ("safe", "full"):
        run = subprocess.run(screen + [sys.executable, os.path.join(ROOT, "tests", "window_setcheck.py"), tempfile.mkdtemp()] + sys.argv[1:], capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=400, env=dict(os.environ, POE2ROLLER_EDITION=edition))
        if run.returncode or "checks passed" not in run.stdout:
            print("FAILED:", edition, (run.stdout + run.stderr)[-2500:]); sys.exit(1)
        print(edition, run.stdout.strip().splitlines()[-1])
print("OK smoke_setcheck")
