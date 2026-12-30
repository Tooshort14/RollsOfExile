# Weapons by what they do: the damage a second (as the trade site counts it), "hits hard", Appraise's searches by DPS, the stash pages' keepers, and which item types can be
# one. Stubbed tkinter, no network. The type list in a real window is at the end (window_types.py). Run: python tests/smoke_dps.py
import importlib.machinery, os, sys, json, re, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.environ.setdefault("POE2ROLLER_EDITION", "safe")
__file__ = os.path.join(HERE, "smoke_chaos.py")
exec(open(__file__, encoding="utf-8").read().split("a=m.App()")[0])
import poe2_dps as DP, poe2_affixes as AX, poe2_pobcraft as PC, poe2_appraise as AP, poe2_trade as TR, poe2_tools as TL
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL line", sys._getframe(1).f_lineno, msg); raise SystemExit(1)
    ok += 1
near = lambda x, y, by=0.6: abs(x - y) <= by

# ---------------------------------------------------------------- the numbers, against what the trade site showed for real listings (28 Dec 2026)
t = lambda text: DP.total(DP.read(text))
d = t("Physical Damage: 220-510 (augmented)\nCritical Hit Chance: 7.50%\nAttacks per Second: 1.00"); check(near(d["total"], 438) and near(d["phys"], 438), d)
d = t("Physical Damage: 49-91\nElemental Damage: 96-150 (fire), 50-84 (cold), 7-143 (lightning)\nAttacks per Second: 1.31"); check(near(d["phys"], 110.04) and near(d["ele"], 347.15) and near(d["total"], 457.19), d)
six = "Quality: +6% (augmented)\nPhysical Damage: 52-96 (augmented)\nElemental Damage: 54-85 (fire), 55-87 (cold), 4-173 (lightning)\nAttacks per Second: 1.35 (augmented)"
check(near(t(six)["total"], 422.55) and near(DP.total(DP.read(six), 0)["phys"], 99.9), (t(six), "6% quality on it already"))
check(near(t(six.replace("+6%", "+28%"))["phys"], 99.9), "more than 20%: as it is")
d = t("Physical Damage: 10-20\nCold Damage: 20-32 (cold)\nChaos Damage: 30-50 (chaos)\nAttacks per Second: 2.00"); check(near(d["ele"], 52) and near(d["chaos"], 80) and near(d["phys"], 36), d)
check(near(DP.read("Physical Damage: 1,021-1,530\nAttacks per Second: 1.00")["phys"], 1275.5), "a thousand")
check(DP.read("Critical Hit Chance: 7.50%\nAttacks per Second: 1.45") is None and DP.read("") is None and DP.read("Physical Damage: 10-20") is None, "nothing to read")
BS, P, X = PC.load_base_stats(), AX.ModPool(), AX.ModExtra()
d = DP.total(DP.build(BS["Greatsword"], ["116% increased Physical Damage", "Adds 21 to 46 Physical Damage"])); check(near(d["total"], 438), ("the same real sword from its base and its stats", d))
two = DP.build(BS["Greatsword"], ["50(40-60)% increased Physical Damage / +120(100-140) to Accuracy Rating", "Adds 10(8-12) to 20(18-22) Fire Damage (fractured)", "20% increased Attack Speed", "30% increased Physical Damage (rune)", "+30% to Fire Resistance"])
check(near(two["phys"], 135.5 * 1.8 * 1.2) and near(two["fire"], 15) and near(two["aps"], 1.2), two)
check(DP.build({}, []) is None and DP.build(BS["Ruby Ring"], []) is None, "no weapon")
check([DP.is_damage(x) for x in ("116% increased Physical Damage", "61(45-65)% increased Physical Damage / +120 to Accuracy Rating", "Adds 3 to 9 Cold Damage (fractured)", "12% increased Attack Speed",
      "+4 to Level of all Melee Skills", "20% increased Critical Hit Chance", "90% increased Elemental Damage with Attacks", "Leeches 6% of Physical Damage as Life")] == [True] * 4 + [False] * 4, "")
check(DP.filters({"phys": 438, "ele": 0, "chaos": 0, "total": 438}) == {"pdps": {"min": 416}}, "all physical")
check(DP.filters({"phys": 110, "ele": 347, "chaos": 0, "total": 457}) == {"dps": {"min": 434}, "edps": {"min": 329}} and DP.filters({"phys": 300, "ele": 60, "chaos": 40, "total": 400}, 0.5) == {"pdps": {"min": 150}}, "")
check(DP.words({"phys": 438, "ele": 0, "chaos": 0, "total": 438}) == "438 DPS, all physical" and DP.words({"phys": 110, "ele": 347, "chaos": 0, "total": 457}) == "457 DPS (110 physical, 347 elemental)", "")
bars = {c: DP.bars(P.data[c], X.names, BS) for c in DP.CLASSES}
check(all(400 <= b <= 900 for pair in bars.values() for b in pair) and bars["Two Hand Swords"][0] > 600 > bars["One Hand Swords"][0], ("two T2 stats (541 on a two hand sword) sold for 3 Chaos: the line is three", bars))
check(bars["Quarterstaves"][0] < 645 and all(bars[c][1] > bars[c][0] for c in ("Bows", "Quarterstaves", "Crossbows")), ("not set by a base without critical hits; elemental ones need more", bars))
check(DP.bars({}, X.names, BS) == (None, None) and DP.bar({"phys": 80, "ele": 20, "chaos": 0, "total": 100}, (5, 6)) == 5 and DP.bar({"phys": 70, "ele": 30, "chaos": 0, "total": 100}, (5, 6)) == 6, "which of the two counts")
check(set(DP.CLASSES) == {c for c, w in AP.WANTED.items() if w is AP.ATTACK} and all(c in TR.CATEGORY for c in DP.CLASSES), "the same weapons as in the lists")

# ---------------------------------------------------------------- the app
a = m.App(); a.clog.enabled = False; a._save_config = lambda *x, **k: None
FAMS = {}
def weapon(cls, base, picks, rarity="Rare", tail="", quality=0, sockets=""):
    """A copied weapon with these stats, [(what's in its text, tier)], and the damage lines the game would write."""
    fams = FAMS.setdefault((cls, base), PC.families(P.data[cls][base], X.names)); mods, plain = [], []
    for w, tier in picks:
        f = next(f for f in fams if re.search(w, X.names[f.tiers[0][0]][1])); n = X.names[f.tiers[tier - 1][0]]
        line = re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", lambda g: f"{g[2]}({g[1]}-{g[2]})", n[1]); plain.append(line); mods.append(f'{{ {f.side.capitalize()} Modifier "{n[0]}" (Tier: {tier}) }}\n' + line.replace(" / ", "\n"))
    b = DP.build(BS[base], plain + ([sockets] if sockets else []), quality); lo = lambda v: f"{v * 0.6:.0f}-{v * 1.4:.0f}"
    own = [f"Physical Damage: {lo(b['phys'])} (augmented)"] + ([f"Elemental Damage: " + ", ".join(f"{lo(b[e])} ({e})" for e in ("fire", "cold", "lightning") if b[e])] if any(b[e] for e in ("fire", "cold", "lightning")) else [])
    return "\n".join([f"Item Class: {cls}", f"Rarity: {rarity}"] + (["Doom Edge"] if rarity == "Rare" else []) + [base, "--------"] + ([f"Quality: +{quality}% (augmented)"] if quality else []) + own
                     + ["Critical Hit Chance: 7.50%", f"Attacks per Second: {b['aps']:.2f}", "--------", "Item Level: 82", "--------"] + ([sockets, "--------"] if sockets else []) + mods + ([tail] if tail else [])) + "\n"
read = lambda text: AX.analyze_item(text, a.affixes, a.pool, a.extra)
PP, FP, HY, SP, CC, FI, CO, LI = r"^\S+% increased Physical Damage$", r"^Adds .* Physical Damage$", r"increased Physical Damage / ", r"increased Attack Speed", r"increased Critical Hit Chance", r"^Adds .* Fire Damage$", r"^Adds .* Cold Damage$", r"^Adds .* Lightning Damage$"
G = ("Two Hand Swords", "Greatsword")
hint = lambda text: a._ap_hint(read(text), text)
four = weapon(*G, [(PP, 3), (FP, 3), (HY, 3), (SP, 3)]); h = hint(four)
check(h["hard"] and h["level"] == "look" and "Hits hard: " in h["text"] and "two hand swords" in h["text"] and "room for 2 more" in h["text"] and h["wanted"] == [], ("a player's sword: four T3 damage stats", h))
low = weapon(*G, [(PP, 7), (SP, 4)]); h = hint(low); check(not h["hard"] and h["level"] == "no" and h["dps"]["total"] > 100, h)
top = hint(weapon(*G, [(PP, 1), (FP, 1), (SP, 1)])); check(top["level"] == "look" and top["text"].startswith("Worth a look: 3 top-tier") and "Hits hard" in top["text"], top)
full = hint(weapon(*G, [(PP, 3), (FP, 3), (HY, 3), (SP, 3), (CC, 6), (r"Critical Damage Bonus", 5)])); check(full["level"] == "full" and "price it as it is" in full["text"] and full["hard"], full)
elem = hint(weapon("Bows", "Fanatic Bow", [(FI, 1), (CO, 1), (LI, 1)])); check(elem["hard"] and "is a lot for elemental bows" in elem["text"], elem)
check(not hint(weapon("Bows", "Fanatic Bow", [(FI, 3), (CO, 3), (LI, 3)]))["hard"] and not hint(weapon(*G, [(PP, 4), (FP, 4)]))["hard"], "nothing that sells for a Chaos or two")
check(hint(weapon(*G, [(PP, 1), (FP, 1)], tail="Corrupted"))["level"] == "no", "corrupted: nothing to craft")
q20 = hint(weapon(*G, [(PP, 3), (FP, 3), (HY, 3), (SP, 3)], quality=20)); check(near(q20["dps"]["total"], hint(four)["dps"]["total"], 6), "quality counts once")
bare = "\n".join(l for l in four.splitlines() if not re.match(r"(Physical Damage|Attacks per|Critical)", l)); check(near(hint(bare)["dps"]["total"], hint(four)["dps"]["total"], 6), "without the damage lines: from its base and stats")
wand = "Item Class: Wands\nRarity: Rare\nDoom Song\nWithered Wand\n--------\nItem Level: 82\n--------\n"; check(a._dps(read(wand), wand) == (None, None), "a wand is no attack weapon")
unique = "Item Class: Two Hand Swords\nRarity: Unique\nShiversting\nBastard Sword\n--------\nPhysical Damage: 22-40 (augmented)\nAttacks per Second: 1.25\n--------\nItem Level: 81\n"; check(a._dps(read(unique), unique)[0] is None, "a unique sells by its name")
said = []
a.chk_sum = type("L", (), {"config": lambda s, **k: said.append(k.get("text", "")), "cget": lambda s, k: ""})(); a.check_text(four); check(any(" DPS, all physical, at 20% quality." in x for x in said), said)

# ---------------------------------------------------------------- Appraise: held against every weapon of the type that hits as hard
TEXTS = ["#% increased Physical Damage", "Adds # to # Physical Damage", "#% increased Attack Speed", "#% increased Critical Hit Chance", "+#% to Critical Damage Bonus", "+# to Accuracy Rating", "+# to Level of all Melee Skills"]
index = TR.StatIndex({"entries": [{"id": f"explicit.s{i}", "text": x.replace("+#", "#") + ("" if i > 4 else " (Local)" if i in (0, 1, 2, 5) else ""), "type": "explicit"} for i, x in enumerate(TEXTS)]})
job = a._ap_plan(read(four), four)[1]; check(job and job["wpn"] and len(job["keep"]) == 4, ("every damage stat of a hard hitter stays on it", job and job["keep"]))
job["index"] = index; names = a.extra.names; own, _b, dead = a._ap_own(job); mine = [own(f, x) for f, x in job["keep"]]
q, skipped = a._ap_query(job, mine, rarity="rare"); f = q["query"]["filters"]; now = a._dps(read(four), four)[0]["total"]
check(not skipped and "type" not in q["query"] and f["type_filters"]["filters"]["category"] == {"option": "weapon.twosword"} and f["type_filters"]["filters"]["rarity"] == {"option": "rare"}, q)
check(f["equipment_filters"]["filters"] == {"pdps": {"min": int(now * 0.95)}} and q["query"]["stats"][0]["filters"] == [], ("by its DPS, not by its damage stats", now, q))
check(a._ap_query(job, mine, share=DP.FEWER)[0]["query"]["filters"]["equipment_filters"]["filters"]["pdps"]["min"] == int(now * 0.85), "few for sale: 15% less will do")
crit = PC.tier_lines(next(f for f in job["fams"] if re.search(CC, names[f.tiers[0][0]][1])), 2, 82, names, "low")
q = a._ap_query(job, mine, add=crit)[0]; check([x["id"] for x in q["query"]["stats"][0]["filters"]] == ["explicit.s3"] and near(q["query"]["filters"]["equipment_filters"]["filters"]["pdps"]["min"], now * 0.95, 8), ("crit isn't in the DPS: a stat of its own", q))
one = weapon(*G, [(PP, 1), (SP, 6)]); j1 = a._ap_plan(read(one), one)[1]; j1["index"] = index
flat = PC.tier_lines(next(f for f in j1["fams"] if re.search(FP, names[f.tiers[0][0]][1])), 2, 82, names, "low"); more = a._ap_query(j1, [], add=flat)[0]["query"]["filters"]["equipment_filters"]["filters"]["pdps"]["min"]
check(more > a._ap_query(j1, [])[0]["query"]["filters"]["equipment_filters"]["filters"]["pdps"]["min"] and near(more, DP.total(DP.build(BS["Greatsword"], [next(l for x in read(one)["mods"] for l in x["lines"] if "Physical" in l)] + flat))["phys"] * 0.95, 2),
      ("with one more damage stat: what the good stats do together, without the weak one that goes", more))
frac = weapon(*G, [(PP, 1), (FP, 1)]).replace("(Tier: 1) }", "(Tier: 1) — Damage (fractured) }", 1); check("wpn" in job and a._ap_kind(job) == f"for two hand swords with {int(now * 0.95)} physical DPS or more on any base", a._ap_kind(job))
helm = "Item Class: Helmets\nRarity: Rare\nDoom Crown\nChampion Helm\n--------\nItem Level: 82\n--------\n" + '{ Prefix Modifier "Virile" (Tier: 1) }\n+130(120-139) to maximum Life\n'
if read(helm)["base"] in a.pool.data["Helmets"]:
    hj = a._ap_plan(read(helm), helm)[1]; check(hj is None or hj["wpn"] is None, "armour as before")

# one whole appraisal, on a made-up market: what it asks, and what it says
asked, shown = [], []
class Market:
    def __init__(s, *x, **k): pass
    def patient(s, **k): return s
    def book(s, n): pass
    def items(s, q, lg, n=20): asked.append(q); return 30, [({"amount": 9, "currency": "divine"}, f"d{i}", ["20% increased Critical Hit Chance", "116% increased Physical Damage"]) for i in range(8)]
    def listings(s, q, lg, n=20, **_k): asked.append(q); return 12, [({"amount": 2, "currency": "divine"}, f"s{i}") for i in range(6)]
class Now:
    def __init__(s, target=None, args=(), daemon=None): s.f, s.a = target, args
    def start(s): s.f(*s.a)
m.TR.TradeClient, m.threading.Thread, m.AX.fetch_leagues, a.after = Market, Now, lambda: [], lambda ms, f=None, *x: f(*x) if f else None
m.TR.load_stats = lambda path, fetch=True: {"entries": [{"id": e[0]["id"], "text": e[0]["text"], "type": "explicit"} for e in index.by.values()]} if isinstance(next(iter(index.by.values())), list) else index
m.GD.best_routes = lambda *x, **k: {}
a.vars["orb_prices"].set(json.dumps({"exalted orb": 0.004, "chaos orb": 0.02})); a.vars["chaos_per_div"].set("50"); a.vars["ex_per_chaos"].set("5")
a._g_trade = Market(); a._ap_start(four); out = a.ap_last
check(out and out["as_is"] and out["as_is"]["low"] == 2 and out.get("on_base") is None and "failed" not in out["error"], (out or {}).get("error"))
check(asked and all("equipment_filters" in q["query"]["filters"] and "type" not in q["query"] for q in asked), "every question goes by DPS")

# ---------------------------------------------------------------- the stash pages: hard hitters, and the item types that count
rule = lambda **k: dict({"min_t1": 1, "types": ("all", set()), "craft": False, "dps": True}, **k)
judge = lambda text, **k: a._sc_judge(read(text), text, rule(**k))
row = judge(four); check(row["keep"] and row["hard"] and row["dps"] == round(now) and row["t1"] == 0, row)
check(not judge(four, dps=False)["keep"] and not judge(low)["keep"] and judge(four, dps=False, craft=True)["keep"], "each of the two switches on its own")
check(judge(weapon(*G, [(PP, 1), (FP, 1), (SP, 1)], tail="Corrupted"))["keep"], "a corrupted one can still be sold")
for mode, types, want in (("only", {"Rings"}, False), ("only", {"Two Hand Swords", "Rings"}, True), ("only", set(), True), ("not", {"Two Hand Swords"}, False), ("not", {"Rings"}, True), ("not", set(), True), ("all", {"Rings"}, True)):
    check(judge(four, types=(mode, types))["keep"] is want, (mode, types))
check(judge(four, types=("not", {"Two Hand Swords"}))["cls"] == "Two Hand Swords", "still read and listed")
check(TL.types_said("only", {"Rings"}) == "Only Rings" and TL.types_said("not", {"Rings", "Belts"}) == "All but Belts and Rings" and TL.types_said("only", {"Rings", "Belts", "Bows", "Boots", "Wands"}) == "Only Belts, Boots, Bows and 2 more", TL.types_said("not", {"Rings", "Belts"}))
check(TL.types_said("all", {"Rings"}) == TL.types_said("only", set()) == "Every type", "")
groups = TL.type_groups(a.affixes.classes); check(sorted(c for _g, cs in groups for c in cs) == sorted(a.affixes.classes) and [g for g, _c in groups] == ["Jewellery", "Armour", "Weapons", "Other"], groups)
check(any(k == "dps" for k, _t, _w in a.SC_COLS), "a column in the results")

# settings from before: one type becomes a list of one
folder = tempfile.mkdtemp(); keep_ = m.CONFIG_FILE
def loads(saved):
    m.CONFIG_FILE = os.path.join(folder, "c.json"); json.dump(saved, open(m.CONFIG_FILE, "w")); a._load_config(); return a._sc_types()
check(loads({"sc_cls": "Rings"}) == ("only", {"Rings"}) and loads({"sc_cls": "Any"}) == ("all", set()) and loads({}) == ("all", set()), "from 0.27")
check(loads({"sc_cls": "Rings", "sc_types_mode": "not", "sc_types": "[\"Bows\"]"}) == ("not", {"Bows"}), "the new choice wins"); check(loads({"sc_types_mode": "only", "sc_types": "nonsense"}) == ("only", set()), "a broken list")
if "Shields" in AX.CLASS_RENAMES: check(loads({"sc_cls": "Shields"})[1] == set(AX.CLASS_RENAMES["Shields"]), "a type the game has split: all of its parts")
m.CONFIG_FILE = keep_

# ---------------------------------------------------------------- the list to tick, and Appraise's texts, in the real window
sys.path.insert(0, HERE)
import own_screen
screen = own_screen.before("1300x1000")
if not all(importlib.machinery.PathFinder.find_spec(n) for n in ("tkinter", "_tkinter")):     # the real one, not the stand-in above. A cloud machine or some Macs: the numbers count, the windows aren't checked
    print("WINDOWS NOT TESTED HERE: this computer has no tkinter")      # the same words as NO_WINDOWS in run_all.py, which lists it
elif screen is not None:
    for file, edition, text in (("window_types.py", "safe", "1"), ("window_types.py", "full", "1"), ("window_dps.py", "safe", "1"), ("window_dps.py", "safe", "1.5")):
        r = subprocess.run(screen + [sys.executable, os.path.join(HERE, file), tempfile.mkdtemp()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, env=dict(os.environ, POE2ROLLER_EDITION=edition, TEXT_SIZE=text))
        check(not r.returncode and "checks passed" in r.stdout, (file, edition, text, (r.stdout + r.stderr)[-1500:]))
print("OK smoke_dps", ok)
