"""More ways to get better (poe2_checks.py): levels, runes, anoints, jewels, what does nothing, Spirit, uniques, comparing sets. The words and odds first, then everything with the real
engine and made-up characters. Usage: python tests/smoke_checks.py"""
import os, sys, threading
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
import poe2_checks as C, poe2_engine as EN, poe2_upgrades as U, poe2_pobcraft as PC, poe2_trade as TR
import made_builds as MB
checks = 0
def check(ok, what):
    global checks
    checks += 1
    if not ok: print("FAILED:", what); sys.exit(1)

# ---- words
check(C.parts_note([{"name": "Doom Blast", "dps": 450}, {"name": "Frog", "dps": 550}]) == "Damage counted: Frog 55% and Doom Blast 45%, added up as if all of them hit.", C.parts_note([{"name": "Doom Blast", "dps": 450}, {"name": "Frog", "dps": 550}]))
check(C.parts_note(None) == "" and "added up" not in C.parts_note([{"name": "Doom Blast", "dps": 450}]), "one kind of damage, or none")
two = [{"set": 1, "now": {"CombinedDPS": 1000}}, {"set": 2, "now": {"CombinedDPS": 130}}]
check(C.sets_note(two, "Spark").startswith("Spark may be used with both weapon sets, and does 87% less from set 2.") and C.sets_note(two, "Spark").endswith("weapon set 1."), C.sets_note(two, "Spark"))
check(C.sets_note([two[0], dict(two[0], set=2)], "Spark") == "" == C.sets_note([], "Spark") == C.sets_note([{"set": 1, "now": {}}, {"set": 2, "now": {}}], "Spark"), "no difference, one set only, or no number: no warning")
p = {"free": 2, "sets": [6, 2], "used": [18, 22], "ascendancy": 0, "campaign": 24}
check(C.points_note(p, 92) == "You have 2 passive points and 4 more points that only count with weapon set 1 to spend (counted with all 24 points of the campaign).", C.points_note(p, 92))
check(C.points_note(dict(p, free=0, sets=[0, 0]), 92) == "" == C.points_note(dict(p, free=113), 90) and "1 passive point " in C.points_note(dict(p, free=1, sets=[1, 1]), 92), "none left, a build without a tree, one"); check(C.points_note(p, 64) == "", "still in the campaign: he can't have them all")
have = {"total": 151, "free": 1, "on": [{"name": "A", "spirit": 90}, {"name": "B", "spirit": 60}], "off": [{"name": "D", "spirit": 31}]}
x = C.spirit(have, {"on": [{"name": "A", "spirit": 90}, {"name": "C", "spirit": 19}]})
check(x["used"] == 150 and x["next"] == [("C", 19, 18), ("D", 31, 30)] and x["short"] == 0, x)
check([l for l, _w in C.spirit_lines(x)] == ["150 of your 151 Spirit is taken: A 90, B 60.", "C takes 19: 18 more Spirit switches it on, less than that changes nothing.", "D takes 31: 30 more Spirit switches it on, less than that changes nothing."], C.spirit_lines(x))
check(C.spirit_step(x, 1, 19) == "Enough Spirit for C." and C.spirit_step(x, 1, 10) == "9 more Spirit, but C needs 9 on top of that." and C.spirit_step(x, 19, 3) == "No longer enough Spirit for C." and C.spirit_step(x, 5, 5) == "", (C.spirit_step(x, 1, 10), C.spirit_step(x, 19, 3)))
check(C.spirit(dict(have, free=-1, total=149))["short"] == 1 and C.spirit_lines(C.spirit(dict(have, free=-1, total=149)))[1] == ("1 more Spirit is needed for all of that. Until then one of them can't be on.", True), "one single point is missing")
check(C.spirit_lines(C.spirit({"total": 0, "free": 0, "on": [], "off": []})) == [], "no Spirit at all: nothing to say")
# ---- the odds of an infuser, against the numbers worked out by hand on 31 Dec 2026
chance, uses = C.infuse(25); check(0.77 < chance < 0.79 and 3.9 < uses < 4.2 and C.infuse(21) == (1.0, 1.0) and C.infuse(20) == (1.0, 0.0), (chance, uses))
import random
random.seed(1); won = used = 0
for _ in range(40000):
    q = 20
    while True:
        was, used = q, used + 1; q += 2 if random.random() < 1 / 6 else 1
        if q >= 25: won += 1; break
        if random.random() < 0.05 * (was - 20): break
check(abs(won / 40000 - chance) < 0.01 and abs(used / 40000 - uses) < 0.03, ("played 40,000 times", won / 40000, used / 40000))
mean, items, most, many = C.infuse_all(25); check(abs(mean - uses / chance) < 1e-9 and 5 < mean < 5.4 and most > mean and many == 2 and C.infuse_all(20) is None, (mean, items, most, many))
check(C.merged(["+1 to Level of all Fire Spell Skills", "+1 to Level of all Cold Spell Skills"]) == "+1 to Level of all Cold or Fire Spell Skills" and C.merged(["a", "b"]) == "a or b", C.merged(["+1 to Level of all Fire Spell Skills", "+1 to Level of all Cold Spell Skills"]))
check(C._write("+# to level of all fire spell skills", 2) == "+2 to Level of all Fire Spell Skills" and C._write("+# to level of all skills", 1) == "+1 to Level of all Skills", C._write("+# to level of all fire spell skills", 2))
check(C.passive_names(["Attribute", "Bleeding Damage", "Attribute"], 2) == "Bleeding Damage and 2 attribute passives", C.passive_names(["Attribute", "Bleeding Damage", "Attribute"], 2))
# ---- before and after
day = 86400; n = {"CombinedDPS": 100.0, "TotalEHP": 50.0, "FireResistTotal": 76}
log = C.mark([], C.snapshot(n, 90, 10 * day + 5, "k")); log = C.mark(log, C.snapshot(dict(n, CombinedDPS=120), 90, 10 * day + 90, "k")); log = C.mark(log, C.snapshot(dict(n, CombinedDPS=150), 90, 10 * day + 900, "k", 3.456))
check([x["n"]["damage"] for x in log] == [100, 150] and log[-1]["spent"] == 3.46, ("the first look of a day and the last one", log))
check(C.mark(log, dict(log[-1], when=11 * day)) == log and len(C.mark(log, C.snapshot(n, 90, 11 * day, "k"))) == 3 and len(C.mark(log, C.snapshot(n, 90, 11 * day, "other"))) == 3, "nothing changed: no new one; another day; another skill")
rows = C.compare([("then", log[0]["n"]), ("now", log[1]["n"]), ("guide", {"damage": 200, "FireResistTotal": 75})])
check(rows[0] == ("Damage", ["100", "150", "200"], [None, 50.0, 100.0]) and rows[1][1] == ["50", "50", "unknown"] and ("Fire resistance", ["76%", "76%", "75%"], [None, None, None]) in rows and not any(r[0] == "Mana" for r in rows), rows)
check(C.set_note("Mid", {"damage": -33.4, "survivability": 0.2}) == "Mid: 33% less damage and the same survivability than what you wear" and "unknown" in C.set_note("Mid", {"damage": None, "survivability": 3}), C.set_note("Mid", {"damage": -33.4, "survivability": 0.2}))

import poe2_affixes as AX
P, X = AX.ModPool(), AX.ModExtra()
# ---- two stats that can't share an item
wand = P.data["Wands"]["Withered Wand"]
pair = [l for f in PC.families(P.data["Wands"]["Attuned Wand"], X.names) for l in [EN.middle(X.names[f.tiers[0][0]][1]).split("\n")[0]] if "to Level of all" in l]
got = C.clash(pair, P.data["Wands"]["Attuned Wand"], X.names); check(len(pair) > 1 and got and all(a != b for a, b in got), ("levels of all spells and of one element", pair, got))
check(C.clash(["+40 to Intelligence", pair[0]], P.data["Wands"]["Attuned Wand"], X.names) == [] == C.clash([pair[0]], wand, X.names), "these two can")

if EN.missing() == "library":
    print(f"smoke_checks: {checks} checks OK (the engine itself not run: no lupa)"); sys.exit(0)
e = EN.Engine()
def wait(f, *a, **k):
    ev, box = threading.Event(), []; f(*a, lambda r, err: (box.append((r, err)), ev.set()), **k); check(ev.wait(120), ("no answer", a[:1])); return box[0]
def ask(what, with_):
    r, err = wait(e.ask, what, with_); check(not err, (what, err)); return r
def loaded(xml, **k):
    r, err = wait(lambda x, then, **kk: e.load(x, then, {}, **kk), xml, **k); check(not err, err); return r
slots = lambda: {s: x["item"] for s, x in ask("slots", {})["slots"].items() if x.get("item")}
# ---- what else a stat moves
HIM = U.wear(U.wear(MB.CURSE, "Amulet", MB.item("Gold Amulet", "+4 to Level of all Spell Skills", "+30 to Intelligence", "20% increased Rarity of Items found", own=["{enchant}Allocates Sturdy Mind"])), "Ring 1", MB.item("Ruby Ring", "+40 to maximum Life", "Gain 20 Mana per enemy killed", "25% increased Damage with Bows", own=["+25% to Fire Resistance"]))
HIM = U.wear(HIM, "Boots", MB.item("Rawhide Boots", "30% increased Movement Speed", "+60 to maximum Life", runes=("Desert Rune", "None")))
r = loaded(HIM); now = r["now"]; l = {" ".join(x["line"].split()): EN.elsewhere(x["new"], now) for s in ("Ring 1", "Boots", "Amulet") for x in ask("lines", {"slot": s})["lines"]}
check(l["30% increased Movement Speed"] == ["movement speed"] and l["Gain 20 Mana per enemy killed"] == ["Mana on kill"] and l["25% increased Damage with Bows"] == [] and l["20% increased Rarity of Items found"] == ["rarity of items found"] and "Life" in l["+60 to maximum Life"], l)
import poe2_why as WY
def why(slot, text): return WY.answer(ask, {"slot": slot, "text": text, "dress": False, "goals": {}})
w = why("Ring 1", MB.item("Ruby Ring", "+40 to maximum Life", "25% increased Damage with Bows", "10% increased Cast Speed", "Gain 45 Mana per enemy killed", own=["+25% to Fire Resistance"])); check(w["other"].get("Gain 20 → 45 Mana per enemy killed") == ["Mana on kill"], w["other"])
w = why("Boots", MB.item("Rawhide Boots", "20% increased Movement Speed", "+60 to maximum Life", "30% increased Damage with Bows")); check(w["other"]["30% increased Damage with Bows"] == [] and w["other"]["30% → 20% increased Movement Speed"] == ["movement speed"], w["other"])
check(EN.notes({"LifeCost": 460, "Life": 2576}, {"LifeCost": 606, "Life": 2576}) == ["A cast would cost about 606 of your 2,576 Life, 460 before."] and EN.notes({"LifeCost": 600, "Life": 2576}, {"LifeCost": 606, "Life": 2576}) == [] and "about 99 mana" in EN.notes({"ManaCost": 80, "Mana": 100}, {"ManaCost": 99, "Mana": 90})[0] and "only 90" in EN.notes({"ManaCost": 80, "Mana": 100}, {"ManaCost": 99, "Mana": 90})[0], "a dearer cast")
check(("Mana a cast costs", 20, 30, "") in EN.rows({"ManaCost": 20}, {"ManaCost": 30}), "and in the list of what changes")
# ---- rewards of the campaign that an older code can't mention: "5 too low"
OLD = open(os.path.join(ROOT, "tests", "builds", "spark_026.xml"), encoding="utf-8").read(); r = loaded(OLD); names = [x["name"] for x in r["asks"]]
check(len(names) == 3 and "Vorana's Boon" in names and [x["lines"] for x in r["asks"] if x["name"] == "Vorana's Boon"] == [["+5% to all Elemental Resistances"]], r["asks"])
r2 = loaded(OLD, rewards=["Vorana's Boon"]); check([r2["now"][k + "ResistTotal"] - r["now"][k + "ResistTotal"] for k in ("Fire", "Cold", "Lightning", "Chaos")] == [5, 5, 5, 0] and r2["own"] == r["now"], "ticked: 5% more of all three; the code is still compared without it")
import poe2_build as BD
r, err = wait(lambda x, then: e.load(x, then, BD.Build(x).stats, rewards=["Vorana's Boon"]), MB.SPARK); check(not err and not r.get("asks") and r["now"]["FireResistTotal"] == BD.Build(MB.SPARK).stats["FireResist"], "a code from 0.27 says what he has: nothing is added")
# ---- weapon sets, points, Spirit
BOTH = U.wear(U.wear(MB.build(MB.group(MB.SPARK_GEM)), "Weapon 1", MB.item("Withered Wand", "120% increased Spell Damage")), "Weapon 1 Swap", MB.item("Withered Wand", "10% increased Spell Damage"))
loaded(BOTH); before = ask("slots", {})["now"]; r = ask("sets", {})["sets"]; check([x["set"] for x in r] == [1, 2] and "less from set 2" in C.sets_note(r, "Spark"), [(x["set"], EN.damage(x["now"])) for x in r])
check(ask("slots", {})["now"] == before, "afterwards everything is as it was"); loaded(BOTH.replace('set2="true"', 'set2="false"').replace('set3="true"', 'set3="false"')); check(ask("sets", {})["sets"] == [], "only for one set: nothing to say")
loaded(U.wear(MB.build(MB.group(MB.SPARK_GEM)), "Weapon 1", MB.item("Withered Wand", "120% increased Spell Damage"))); check([x["set"] for x in ask("sets", {})["sets"]] == [1], "nothing is worn in the other set: nobody casts from it")
r = ask("points", {}); check(r["free"] == 113 and r["used"] == [0, 0], r)
AURA = MB.gem("Archmage", "SkillGemArchmage", "ArchmagePlayer"); SP = ("+100 to Spirit",)
loaded(MB.build(MB.group(MB.SPARK_GEM), MB.group(AURA), custom=SP)); on = ask("spirit", {}); check(len(on["on"]) == 1 and on["on"][0]["spirit"] > 0 and on["off"] == [] and on["free"] == on["total"] - on["on"][0]["spirit"], on)
loaded(MB.build(MB.group(MB.SPARK_GEM), MB.group(AURA, on=False), custom=SP)); before = ask("slots", {})["now"]; off = ask("spirit", {}); check(off["on"] == [] and off["off"] == on["on"] and off["free"] == off["total"] >= 100 and ask("slots", {})["now"] == before, ("switched off: what it would take", off))
# ---- one more level
r = loaded(HIM); S = slots(); L = C.level_sources(ask, S, P.data, X.names, 90, lambda c, b: ["+1 to Level of all Skills"] if c == "Amulets" else [])
check("+# to level of all spell skills" in L["counts"] and "+# to level of all minion skills" not in L["counts"] and "+# to level of all attack skills" not in L["counts"] and L["one"][0] > 5, (L["counts"], L["one"]))
kinds = {(x["kind"], x["slot"]) for x in L["rows"]}; check({("corrupted", "Amulet"), ("quality", "Amulet"), ("gem", "")} <= kinds, kinds)
q = next(x for x in L["rows"] if x["kind"] == "quality"); check(q["quality"] == 25 and q["price"] == "Sibilant Catalyst" and q["more"] == 1 and abs(q["damage"] - L["one"][0]) < 1e-6, q)
check(all(x["damage"] > 0 for x in L["rows"]) and [x["more"] for x in L["rows"]] == sorted((x["more"] for x in L["rows"]), reverse=True), [(x["what"], x["more"], x["damage"]) for x in L["rows"]])
none = C.level_sources(ask, {}, P.data, X.names, 90); check(none["rows"] == [], "nothing worn")
# a skill has a table of levels: what's above it adds nothing, and the page says how many still count (the owner's own build stopped at 40)
top = lambda n: loaded(HIM.replace("70% reduced Skill Effect Duration", f"70% reduced Skill Effect Duration\n+{n} to Level of all Spell Skills"))
top(0); start = ask("level", {}); check(start["left"] == 40 - start["level"] and start["gem"] == 18, start)
top(start["left"] - 1); near = ask("level", {}); check(near["left"] == 1, near); r = ask("plus", {"slot": "Ring 1", "lines": ["+1 to Level of all Spell Skills", "+2 to Level of all Spell Skills"]}); one_, two_ = (EN.damage(x["new"]) for x in r["each"])
check(one_ > EN.damage(r["now"]) * 1.05 and abs(two_ - one_) < 1e-6 * one_, ("the last level counts, a second one on top adds nothing", EN.damage(r["now"]), one_, two_))
L = C.level_sources(ask, slots(), P.data, X.names, 90); check(L["left"] == 1 and L["rows"] and all(x["counts"] == 1 for x in L["rows"]) and all(abs(x["damage"] - L["one"][0]) < 1e-6 for x in L["rows"]), [(x["what"], x["more"], x["counts"], x["damage"]) for x in L["rows"]])
top(start["left"]); L = C.level_sources(ask, slots(), P.data, X.names, 90); check(L["left"] == 0 and L["rows"] == [], ("as high as it goes", L["left"], L["rows"]))
# a wand: a modifier of its own, one from an alloy, one from a Vaal Orb and one from a rune add up
import poe2_guide as G
ESS = G.load_essences(); al = [x for x in C.crafted_levels(ESS, "Wands") if x[0] == "Celestial Alloy"]; check(al and al[0][1] == "+1 to Level of all Spell Skills" and "maximum Mana, +1" in al[0][3], al)
r = loaded(U.wear(HIM, "Weapon 1", MB.item("Attuned Wand", "+4 to Level of all Fire Spell Skills"))); L = C.level_sources(ask, slots(), P.data, X.names, 90, lambda c, b: ["+1 to Level of all Cold Spell Skills"] if c == "Wands" else [], essences=ESS)
got = {x["kind"]: x for x in L["rows"] if x["slot"] == "Weapon 1"}; check({"crafted", "corrupted"} <= set(got) and got["crafted"]["price"] == "Celestial Alloy" and got["crafted"]["more"] == 1 and not any("Sorcery" in str(x.get("price")) for x in L["rows"]), {k: v["what"] for k, v in got.items()})
# nothing can be crafted onto a corrupted or a unique one
for odd in (MB.item("Attuned Wand", "+4 to Level of all Fire Spell Skills") + "\nCorrupted", MB.item("Attuned Wand", "+4 to Level of all Fire Spell Skills").replace("RARE", "UNIQUE")):
    loaded(U.wear(HIM, "Weapon 1", odd)); S = slots(); L = C.level_sources(ask, S, P.data, X.names, 90, essences=ESS); check(S["Weapon 1"]["corrupted"] == ("Corrupted" in odd) and L["rows"] and not any(x["kind"] == "crafted" and x["slot"] == "Weapon 1" for x in L["rows"]), (S["Weapon 1"], [(x["kind"], x["what"]) for x in L["rows"]]))
# a gem only goes as high as his character can use it
def gem_(level, gem): loaded(U.wear(MB.build(MB.group(MB.gem("Spark", "SkillGemSpark", "SparkPlayer", gem)), level=level), "Weapon 1", MB.item("Withered Wand", "+1 to Level of all Spell Skills"))); return [(x["what"], x["more"], x["price"], x["later"]) for x in C.level_sources(ask, slots(), P.data, X.names, level)["rows"] if x["kind"] == "gem"]
check(gem_(90, 18) == [("Your gem is level 18: raise it to 20", 2, "Uncut Skill Gem (Level 20)", None)], gem_(90, 18))
got = gem_(20, 1); can = ask("level", {})["can"]; check(1 < can < 10 and got == [(f"Your gem is level 1: raise it to {can}", can - 1, f"Uncut Skill Gem (Level {can})", got[0][3])] and got[0][3][0] == can + 1 and 20 < got[0][3][1] < 40 and gem_(20, can) == [], (can, got))
# a rune with a level that is in the item already isn't a level to get, and another one in its place only counts for what it adds
RUNE = "Hedgewitch Assandra's Rune of Wisdom"; wand_ = lambda *r: loaded(U.wear(HIM, "Weapon 1", MB.item("Attuned Wand", "+4 to Level of all Fire Spell Skills", *(["{enchant}{rune}+1 to Level of all Spell Skills"] if RUNE in r else []), runes=r)))
some = lambda: [x for x in C.level_sources(ask, slots(), P.data, X.names, 90, essences=ESS)["rows"] if x["kind"] == "rune" and x["slot"] == "Weapon 1"]
wand_("None"); free = some(); check(any(RUNE in x["what"] and x["more"] == 1 for x in free), free)
wand_(RUNE); check(some() == [], ("it is in there: nothing to get", [(x["what"], x["more"]) for x in some()]))
wand_("Iron Rune"); check(any(RUNE in x["what"] and x["more"] == 1 for x in some()), "in place of another rune")
# ---- a modifier that needs something which is off in the build isn't "nothing"
cond = U.wear(HIM, "Ring 1", MB.item("Ruby Ring", "30% increased Spell Damage if you've dealt a Critical Hit Recently", "25% increased Damage with Bows", "10% increased Spell Damage per Power Charge")); r = loaded(cond)
m = {x["line"]: (x["why"], x["needs"]) for x in C.idle(ask, ["Ring 1"], r["now"])["mods"]}
check(m["30% increased Spell Damage if you've dealt a Critical Hit Recently"] == ("needs", 'needs "if you\'ve dealt a Critical Hit Recently"') and m["25% increased Damage with Bows"] == ("none", ""), m)
check(m.get("10% increased Spell Damage per Power Charge", ("needs", 'needs "per Power Charge"')) == ("needs", 'needs "per Power Charge"'), m)
w = why("Ring 1", MB.item("Ruby Ring", "40% increased Spell Damage if you've dealt a Critical Hit Recently")); check(any("Critical Hit Recently" in x for x in w["needs"]) and not any("Critical Hit Recently" in x for x in w["other"]), (w["needs"], w["other"]))
on_ = loaded(cond.replace("</ConfigSet>", '<Input name="conditionCritRecently" boolean="true"/></ConfigSet>', 1)); check(EN.damage(on_["now"]) > EN.damage(r["now"]) and not any("Critical" in x["line"] for x in C.idle(ask, ["Ring 1"], on_["now"])["mods"]), "ticked in Path of Building: it counts")
r = loaded(HIM); now = r["now"]
# ---- runes
R = C.rune_plan(ask, now, {}, "both", 90); check(set(R["gaps"]) == {"Fire", "Cold", "Lightning"} and [x["slot"] for x in R["items"]] == ["Boots"], (R["gaps"], len(R["items"])))
check(R["close"] and all(w["slot"] == "Boots" for w in R["close"]) and len({w["at"] for w in R["close"]}) == len(R["close"]) and sum(R["after"][k + "ResistTotal"] - now[k + "ResistTotal"] for k in R["gaps"]) > 10 and R["left"], [(w["at"], w["old"], w["new"]) for w in R["close"]])
near = MB.CURSE.replace("70% reduced Skill Effect Duration", "70% reduced Skill Effect Duration\n+200% to all Elemental Resistances\n-19% to Cold Resistance"); near = U.wear(near, "Boots", MB.item("Rawhide Boots", "+60 to maximum Life", runes=("Iron Rune", "None"))); r = loaded(near)
short = {k: round(r["now"][k + "ResistTotal"]) for k in ("Fire", "Cold", "Lightning")}; goals = {"Cold": min(75, 75), "spare": 0}; check(min(short.values()) > 75, ("full everywhere", short)); R = C.rune_plan(ask, r["now"], {}, "both", 90); check(R["gaps"] == {} and R["close"] == [] and R["after"] is None and len(R["best"]) <= 6, "nothing is missing: only what brings most")
check(all(b["score"] >= U.LEAST and not b["bad"] for b in R["best"]), "none that breaks something")
# Path of Building 0.27 lets a hit take only about 5 Runic Ward when part of the Life loss is prevented: 30 Ward were worth ten hits, +165% survivability for one rune (the owner's own build, 31 Dec 2026)
WARD = lambda n, *more: U.wear(MB.build(MB.group(MB.SPARK_GEM), custom=(f"+{n} to maximum Runic Ward", *more)), "Boots", MB.item("Rawhide Boots", "+60 to maximum Life"))
LESS = "20% of Life Loss from Hits is prevented, then that much Life is lost over 4 seconds instead"
for more in ((), (LESS,)):
    a_, b_, c_ = (loaded(WARD(n, *more))["now"] for n in (0, 30, 300)); ehp = [x["TotalEHP"] for x in (a_, b_, c_)]; pool = a_["Life"] + a_["EnergyShield"]
    check(ehp[0] < ehp[1] < ehp[0] * (1 + 60 / pool) and ehp[1] < ehp[2] < ehp[0] * (1 + 600 / pool) and b_["PhysicalMaximumHitTaken"] >= a_["PhysicalMaximumHitTaken"], ("Ward is taken once, not hit after hit", more, [round(x) for x in ehp], pool))
# ---- anoints, jewels
loaded(HIM); A = C.anoints(ask, {}, "damage", step=400); check(A["of"] > 400 and len(A["each"]) > 400 and A["mine"]["name"] == "Sturdy Mind" and A["each"][0]["score"] >= A["each"][1]["score"] and A["each"][0]["damage"] > 1 and len(A["each"][0]["emotions"]) == 3, (A["of"], A["mine"], A["each"][0]))
check(C.emotion_name("Fear", ["Ancient Concentrated Liquid Fear", "Concentrated Liquid Fear"]) == "Concentrated Liquid Fear" and C.emotion_name("Paranoia", []) == "Liquid Paranoia", "the currency's whole name")
loaded(MB.CURSE); check(C.anoints(ask)["none"], "no amulet"); check(ask("jewels", {})["sockets"] == [], "no jewel socket")
TREE = MB.CURSE.replace('nodes="50459"', 'nodes="50459,13828,1140,15507,48401,61312,21280,30047,18882,29941,28268,61104,60735"', 1).replace('dexNodes=""', 'dexNodes="1140,15507,48401,61312,21280,30047,18882"', 1)
r = loaded(TREE); now = r["now"]; J = ask("jewels", {})["sockets"]; check(len(J) == 1 and "name" not in J[0], J)
E_ = ask("emotions", {})["each"]; check(any(x["name"] == "Concentrated Liquid Fear" and x["base"] == "Sapphire" and x["side"] == "suffix" and "Critical Damage" in x["line"] for x in E_) and not any("Ancient" in x["name"] for x in E_), E_[:3])
G = C.jewels(ask, J[0]["slot"], P.data["Jewels"], X.names, {}, "damage"); top = G["each"][0]
check(len(G["each"]) == 4 and top["score"] >= G["each"][1]["score"] and top["damage"] > 3 and 2 <= len(top["three"]) <= 3 and max(sum(x["side"] == s for x in top["three"]) for s in ("prefix", "suffix")) <= 2, [(x["base"], x["damage"], [y["text"] for y in x["three"]]) for x in G["each"]])
H = [h for h in (C.half_made(x, E_) for x in G["each"]) if h]; check(H and all(len(h["look"]) == 2 and {x["side"] for x in h["look"]} != {h["side"]} and h["adds"]["side"] == h["side"] for h in H), H and [(h["emotion"], h["adds"]["text"], [x["text"] for x in h["look"]]) for h in H])
fits = lambda q, lines: all(any(i["id"] == s["id"] for i in q["query"]["stats"][0]["filters"]) for s in lines)
# ---- what does nothing: modifiers and passives
WITH = U.wear(TREE, "Ring 1", MB.item("Ruby Ring", "+40 to maximum Life", "Gain 20 Mana per enemy killed", "25% increased Damage with Bows", "Something nobody knows about", own=["+25% to Fire Resistance"])); r = loaded(WITH)
I = C.idle(ask, ["Ring 1"], r["now"]); m = {x["line"]: (x["why"], x["moves"]) for x in I["mods"]}
check(m == {"Gain 20 Mana per enemy killed": ("other", ["Mana on kill"]), "25% increased Damage with Bows": ("none", []), "Something nobody knows about": ("extra", [])}, m)
check(I["passives"] and all(100 * x["loss"] / x["points"] < 0.5 for x in I["passives"]) and any("Bleeding" in x["name"] or "Bleeding" in " ".join(x["with"]) or "Staggering" in x["name"] for x in I["passives"]), [(x["name"], x["points"], x["damage"], x["with"]) for x in I["passives"]])
ids = [i for x in I["passives"] for i in x["ids"]]; check(len(ids) == len(set(ids)), "no passive twice")
# passives of the other weapon set don't count now: that's no "needs something that is off in your file", and what they hang on can't be judged
import re
spec = re.search(r"<Spec [^>]*>", WITH)[0]; HALF = WITH.replace(spec, spec + '<WeaponSet2 nodes="18882,29941,28268,61104,60735"/>', 1); r = loaded(HALF); two_ = {18882, 29941, 28268, 61104, 60735}
I2 = C.idle(ask, ["Ring 1"], r["now"]); check(I2["other"] == (2, 5) and I["other"] == (0, 0) and not any(two_ & set(x["ids"]) for x in I2["passives"] + I2["waiting"]), (I2["other"], [(x["title"], x["ids"]) for x in I2["passives"] + I2["waiting"]]))
# a passive no number of the engine moves for: faster curses are something, so the page can't call it nothing
check(C.unseen({"moves": [], "damage": 0.0, "survivability": 0.0, "odd": False}) and not C.unseen({"moves": ["Mana"], "damage": 0.0, "survivability": 0.0, "odd": False}) and not C.unseen({"moves": [], "damage": -0.4, "survivability": 0.0, "odd": False}) and not C.unseen({"moves": [], "damage": 0.0, "survivability": 0.0, "odd": True}), "no number moves")
# ---- a unique's random parts; a whole set of a guide
loaded(HIM); now = ask("slots", {})["now"]; V = C.random_parts(ask, "The Vertex", "Helmet", now, corrupted=["+(20-30) to Spirit", "+1 to Level of all Minion Skills"])
check([x["kind"] for x in V["rows"]] == ["roll"] * 3 + ["corrupted"] * 2 and any("(20-30)% increased Critical Hit Chance" in x["line"] and x["damage"] > 0 for x in V["rows"]) and next(x for x in V["rows"] if "Spirit" in x["line"])["moves"], [(x["line"], x["damage"], x["moves"]) for x in V["rows"]])
check(C.random_parts(ask, "Nobody's Hat", "Helmet", now) is None, "one Path of Building doesn't know")
B = PC.PlannerBuild([("Mid.build", ('{"name": "Mid", "inventory_slots": [{"inventory_id": "Helm1", "unique_name": "The Vertex"}, {"inventory_id": "Ring1", "additional_text": "Ruby Ring\\n1. +80 to maximum Life\\n2. +20% to Fire Resistance"}, {"inventory_id": "Gloves1", "unique_name": "Nobody\u0027s Gloves"}]}').encode())])
gear, odd = C.stage_gear(ask, B.stages[0].items); check(set(gear) == {"Helmet", "Ring 1"} and odd == ["Nobody's Gloves"] and "Tribal Mask" in gear["Helmet"], (sorted(gear), odd))
H = C.on_him(ask, gear, now); check(H["damage"] is not None and H["now"]["ChaosResistTotal"] > now["ChaosResistTotal"] and ask("slots", {})["now"] == now, "the set on, and off again")
# ---- the trade site's question for a line
IX = TR.StatIndex({"entries": [{"id": "explicit.spells", "text": "# to Level of all Spell Skills", "type": "explicit"}, {"id": "explicit.crit", "text": "#% increased Critical Damage Bonus", "type": "explicit"}]})
q = C.line_search("Amulets", ["+5 to Level of all Spell Skills"], IX, 90, {"Str": 10}); check(q["query"]["stats"][0]["filters"] == [{"id": "explicit.spells", "disabled": False, "value": {"min": 5}}] and q["query"]["filters"]["type_filters"]["filters"]["category"]["option"] == "accessory.amulet" and any(f["id"] == "pseudo.pseudo_total_strength" for g in q["query"]["stats"] for f in g["filters"]), q)
check(C.line_search("Amulets", ["+5 to Level of all Frogs"], IX, 90) is None and C.line_search("Helmets", ["+1 to Level of all Spell Skills"], IX, 90, unique="The Vertex")["query"]["name"] == "The Vertex", "a stat the site doesn't have; a unique")
IX = TR.StatIndex({"entries": [{"id": f"{k}.sp", "text": "# to Spirit", "type": k} for k in ("explicit", "enchant")] + [{"id": "explicit.crit", "text": "#% increased Critical Damage Bonus", "type": "explicit"}]})
ids = lambda q: [f["id"] for g in q["query"]["stats"] for f in g["filters"]]
check(ids(C.line_search("Helmets", ["+25 to Spirit"], IX, 90, unique="The Vertex", corrupted=True)) == ["enchant.sp"] and ids(C.line_search("Helmets", ["+25 to Spirit"], IX, 90)) == ["explicit.sp"], "what a Vaal Orb puts on is a stat of its own on the site")
q = C.line_search("Jewels", ["15% increased Critical Damage Bonus"], IX, 90, base="Sapphire")["query"]; check(q["type"] == "Sapphire" and q["filters"]["type_filters"]["filters"]["category"]["option"] == "jewel", q)
q = C.line_search("Helmets", ["+25 to Spirit", "+1 to Nothing"], IX, 90, either=True); check(ids(q) == ["explicit.sp"] and C.line_search("Helmets", ["+1 to Nothing"], IX, 90, either=True) is None, "one of them is enough")
short = {"FireResist": 41, "MissingFireResist": 34, "FireResistTotal": 41, "ReqStr": 20, "Str": 16}; check(C.gap_words(short) == "34% Fire Resistance and 4 Strength" and C.gap_words({"FireResist": 75, "FireResistTotal": 90}) == "", C.gap_words(short))
# the gold fee of a listing, when the site's answer has one
L = lambda **k: U.listing({"item": {"name": "", "typeLine": "Ruby Ring", "baseType": "Ruby Ring"}, "listing": {"price": {"amount": 1, "currency": "divine"}, **k}}, lambda p: 1.0)
check(L(fee=17000)["fee"] == 17000 and L()["fee"] == 0 and L(fee="x")["fee"] == 0, "a fee only when it's there")
# the last item closes every gap; another one only gives what the old one gave
now_, bare_ = {"FireResist": 60, "MissingFireResist": 15, "FireResistTotal": 60, "Str": 10, "ReqStr": 30}, {"FireResist": 50, "MissingFireResist": 25, "FireResistTotal": 50, "Str": 5, "ReqStr": 30}
check(U.needs(now_, bare_) == {"Str": 5, "Fire": 10} and U.needs(now_, bare_, {"close": True}) == {"Str": 25, "Fire": 25}, (U.needs(now_, bare_), U.needs(now_, bare_, {"close": True})))
check("close the gap" in U.why("Fire", 25, now_, bare_, {"close": True}) and "come back" in U.why("Fire", 10, now_, bare_), U.why("Fire", 25, now_, bare_, {"close": True}))
e.close()

# ---- the card in the real window, in both editions, the second time with Windows' largest usual text (Linux with Xvfb, GitHub's Windows machine)
import subprocess, tempfile, own_screen
screen = own_screen.before("1300x1100"); left = "no screen for it" if screen is None else ""
for edition, text in (("safe", "1"), ("full", "1.5")) if not left else ():
    r = subprocess.run(screen + [sys.executable, os.path.join(ROOT, "tests", "window_checks.py"), tempfile.mkdtemp()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
                       env=dict(os.environ, POE2ROLLER_EDITION=edition, TEXT_SIZE=text))
    check(r.returncode == 0, ("the window", edition, text, (r.stdout + r.stderr)[-2500:])); left = left or ("" if "window ok" in r.stdout else r.stdout.strip())
print(f"smoke_checks: {checks} checks OK" + (f" (without the window: {left})" if left else ""))
