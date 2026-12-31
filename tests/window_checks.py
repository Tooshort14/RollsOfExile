"""The card "More ways to get better" and what else the page says about a build, in the real window with the real engine. Started by smoke_checks.py on a screen of its own, in both
editions. Usage: python tests/window_checks.py FOLDER"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "safe")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_build as BD, poe2_trade as TR, poe2_upgrades as U, poe2_pobcraft as PC, poe2_roller as m
import made_builds as MB, own_screen
from own_screen import cut_off, larger_text, shot, size
DIR = sys.argv[1]
m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good:
        log = open(m.ERROR_LOG, encoding="utf-8").read()[-1500:] if os.path.exists(m.ERROR_LOG) else "no errors"
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, "\nLOG:", log, flush=True); os._exit(1)
    ok += 1
TREE = MB.build(MB.group(MB.WEAKNESS, MB.DOOM, MB.FROGS, main=2), MB.group(MB.SPARK_GEM), MB.group(MB.gem("Archmage", "SkillGemArchmage", "ArchmagePlayer"), on=False), level=92,
                custom=("70% reduced Skill Effect Duration", "+90 to Spirit", "+60% to all Elemental Resistances"))
TREE = TREE.replace('nodes="50459"', 'nodes="50459,13828,1140,15507,48401,61312,21280,30047,18882,29941,28268,61104,60735"', 1).replace('dexNodes=""', 'dexNodes="1140,15507,48401,61312,21280,30047,18882"', 1)
def dress(x, more):
    for slot, text in more.items(): x = U.wear(x, slot, text)
    return x
OWN = dress(TREE, {"Weapon 1": MB.item("Withered Wand", "+3 to Level of all Spell Skills", "60% increased Spell Damage", "20% increased Cast Speed", name="Old Stick"),
                   "Weapon 1 Swap": MB.item("Withered Wand", "10% increased Spell Damage", name="Spare Stick"),
                   "Amulet": MB.item("Gold Amulet", "+4 to Level of all Spell Skills", "+30 to Intelligence", "20% increased Rarity of Items found", name="Dire Charm", own=["{enchant}Allocates Staggering Wounds"]),
                   "Boots": MB.item("Rawhide Boots", "30% increased Movement Speed", "+60 to maximum Life", "Gain 20 Mana per enemy killed", name="Quick Trail", runes=("Iron Rune", "None")),
                   "Ring 1": MB.item("Ruby Ring", "+80 to maximum Life", "25% increased Damage with Bows", "30% increased Spell Damage if you've dealt a Critical Hit Recently", "+20% to Lightning Resistance", name="Odd Loop", own=["+25% to Fire Resistance"]),
                   "Helmet": "Rarity: UNIQUE\nThe Vertex\nTribal Mask\nItem Level: 80\nImplicits: 0\n120% increased Evasion and Energy Shield\n25% increased Critical Hit Chance\n+15% to Chaos Resistance"})
MID = dress(TREE, {"Weapon 1": MB.item("Withered Wand", "20% increased Spell Damage"), "Boots": MB.item("Rawhide Boots", "+80 to maximum Life", "+30% to Cold Resistance")})
B = lambda n, d: (n, json.dumps(d))
rare = lambda place, base, *mods: {"inventory_id": place, "additional_text": "\n".join([base] + [f"{i}. {t}" for i, t in enumerate(mods, 1)])}
GAME = os.path.join(DIR, "docs", "My Games", "Path of Exile 2", "BuildPlanner"); os.makedirs(GAME)
for n, d in (B("Low.build", {"link": "https://example.com/g", "name": "Low - [1.0] Curses", "inventory_slots": [rare("Ring1", "Ruby Ring", "+40 to maximum Life"), rare("Weapon1", "Withered Wand", "15% increased Spell Damage")]}),
             B("High.build", {"link": "https://example.com/g", "name": "High - [1.0] Curses", "inventory_slots": [rare("Weapon1", "Withered Wand", "+5 to Level of all Spell Skills", "100% increased Spell Damage"), {"inventory_id": "Helm1", "unique_name": "The Vertex"}, {"inventory_id": "Gloves1", "unique_name": "Nobody's Gloves"}]}),
             B("Other.build", {"link": "https://example.com/other", "name": "One - [1.0] Something Else", "inventory_slots": [rare("Ring1", "Ruby Ring", "+40 to maximum Life")]}), ("broken.build", "{")):
    open(os.path.join(GAME, n), "w", encoding="utf-8").write(d)
found = PC.game_builds([os.path.join(DIR, "docs")]); check(sorted((x["name"], x["stages"]) for x in found) == [("1.0] Curses", 2), ("1.0] Something Else", 1)] or sorted(x["stages"] for x in found) == [1, 2], found); check(PC.game_builds([DIR]) == [], "no such folder")

larger_text(m.tk); a = m.App(); size(a, 1300, 1100); v = a.vars
until = lambda done, s=120: own_screen.until(a, done, s)
every = lambda w: [w] + [x for c in w.winfo_children() for x in every(c)]
words = lambda w: "\n".join(str(x.cget("text")) for x in every(w) if x.winfo_class() in ("Label", "TLabel", "TButton", "TCheckbutton"))
v["chaos_per_div"].set("20"); v["ex_per_chaos"].set("10"); v["prices_when"].set(str(time.time())); v["prices_league"].set("Test"); v["league"].set("Test"); a._league_now = lambda: "Test"
PRICES = {"exalted orb": 0.005, "chaos orb": 0.05, "sibilant catalyst": 0.02, "vaal catalysing infuser": 0.5, "concentrated liquid fear": 0.5, "desert rune": 0.001, "liquid paranoia": 0.03}
v["orb_prices"].set(json.dumps(PRICES))
if "check_updates" in v: v["check_updates"].set(False)
a._trade_index = TR.StatIndex({"entries": [{"id": f"explicit.l{i}", "text": f"# to Level of all {x}Skills", "type": "explicit"} for i, x in enumerate(("", "Spell ", "Chaos Spell ", "Fire Spell ", "Cold Spell ", "Lightning Spell ", "Physical Spell "))]}); opened = []; a._open_url = lambda url, ask=True: opened.append(url)
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Upgrades")); a.update(); check(not a.ck_card.winfo_ismapped(), "no character: the card isn't there")
a._pb_load(BD.encode(MID), quiet=True); a.update(); check(a._up_mine(BD.encode(OWN)), a.up_onote.cget("text")); check("pasted just now" in a.up_onote.cget("text"), a.up_onote.cget("text"))
done = lambda: until(lambda: a.up_state in ("done", "failed")) and a.up_state == "done"
check(done(), (a.up_state, a.up_status.cget("text"))); check(until(lambda: "spirit" in a.ck_notes and "sets" in a.ck_notes), a.ck_notes); a.update()
# ---- what the page says by itself
hint = a.up_parts.cget("text") + a.up_hint.cget("text"); check("Doom Blast" in hint and "Dark Consequences" in hint and "added up" in hint and "less from set 2" in hint, hint)
check("Archmage takes" in a.up_spirit_note.cget("text") and "You are short of" in a.up_spirit_note.cget("text") and "click Runes" in a.up_spirit_note.cget("text"), a.up_spirit_note.cget("text"))
check(a.ck_card.winfo_ismapped() and a.ck_go.cget("text") == "Check it" and not a.ck and "Takes a few seconds" in a.ck_note.cget("text"), "nothing runs before a click"); shot(a, "page")
# ---- rewards an older code can't mention
check(a.up_reward_row.winfo_ismapped() and "Vorana's Boon\n+5% to all Elemental Resistances" in words(a.up_reward_row) and not cut_off(a.up_reward_row), words(a.up_reward_row)); was = a.up_all["now"]
box = next(x for x in every(a.up_reward_row) if x.winfo_class() == "TCheckbutton" and "Vorana" in str(x.cget("text"))); box.invoke(); until(lambda: a.up_state != "done", 5); check(done(), a.up_state)
check(a.up_all["now"]["FireResistTotal"] == was["FireResistTotal"] + 5 and json.loads(v["own_rewards"].get()) == ["Vorana's Boon"], (a.up_all["now"]["FireResistTotal"], was["FireResistTotal"])); shot(a, "rewards", a.up_reward_row)
until(lambda: "sets" in a.ck_notes)
# ---- each of the checks
def run(key):
    a._ck_pick(key); a.update()
    if key != "marks":
        a._ck_start(); check(a.ck_go.cget("state").string == "disabled" if hasattr(a.ck_go.cget("state"), "string") else str(a.ck_go.cget("state")) == "disabled", "it runs")
        check(until(lambda: not a.ck[key].get("busy")), (key, a.ck[key])); check(not a.ck[key]["error"], (key, a.ck[key]["error"]))
    a.update(); a.update(); shot(a, "check " + key, a.ck_card); cut = [x for x in cut_off(a.ck_card) if x]; check(not cut, (key, "cut off", cut)); return words(a.ck_box) + "\n" + a.ck_foot.cget("text")
t = run("levels"); check("Your gem is level 18: raise it to 20" in t and "+1 to Level of all Cold, Fire or Lightning Spell Skills, from a Vaal Orb" in t and "level of all" not in t and "Weapon 1: up to +" in t and "Not on a Withered Wand" in t, t); check("One more level: damage +" in t and "Amulet: Sibilant Catalyst: +4 becomes +5 at 25% quality" in t and "78 of 100 tries" in t and "9 in 10 get there with 2 items or fewer" in t and "unlucky" in t and "0.02" not in t.split("Sibilant")[0], t)
button = lambda name: next(b for b in every(a.ck_box) if b.winfo_class() == "TButton" and b.cget("text") == name)
button("Search").invoke(); until(lambda: opened, 10); check(len(opened) == 1 and "trade2" in opened[0], (opened, a.ck_foot.cget("text"), t))
t = run("runes"); check("price unknown" in t or "≈" in t, t); check("Boots:" in t and "in the empty socket" in t and "swaps together close part of the gap" in t and "Bonded" not in t and "≈ ≈" not in t, t)
t = run("anoints"); check("Yours, Staggering Wounds" in t and "price unknown" in t and "The best of" in t, t)
t = run("jewels"); check("The best three together" in t and "One at a time on a" in t and "Middle rolls" in t, t)
t = run("idle"); check("Ring 1: 25% increased Damage with Bows" in t and "Boots: 30% increased Movement Speed  (only movement speed)" in t and "Refunding a passive costs about 5,952 Gold at your level" in t and "THEY NEED SOMETHING THAT IS OFF" in t and 'needs "if you\'ve dealt a Critical Hit Recently"' in t and "attribute passives" in t and "+5 to Dexterity" not in t, t)
t = run("uniques"); check("The Vertex (yours, Helmet)" in t and "Only from a Vaal Orb" in t and "(20-30)% increased Critical Hit Chance" in t, t)
t = run("spirit"); check("Archmage takes" in t and "You have" in t, t)
t = run("marks"); check("Now" in t and "Your guide" in t and "Survivability" in t and "+" in t, t)
button("Copy as text").invoke(); text = a.clipboard_get(); check("Damage" in text and "Estimates by Path of Building" in text and len({len(l) for l in text.split("\n")[:3]}) == 1, text)
# ---- the game's own build files as a guide, every set on his character
m.PC.game_builds, real = (lambda docs=None: real([os.path.join(DIR, "docs")])), m.PC.game_builds; first = next(x for x in m.PC.game_builds() if x["stages"] == 2)
check(a._pb_load_path(first["path"], quiet=True) is not False and len(a.pb.stages) == 2, a.pb and [x.title for x in a.pb.stages]); a.update(); check(done(), a.up_state)
t = run("stages"); check("Low" in t and "High" in t and "Nobody's Gloves" in t and "you are past it" in t, t)
# ---- a place: planned with a copied item, the last item, two stats that can't be on one
a._up_pick("Boots"); a.update(); a._clip_get = lambda: "no item"; a._up_plan_copied("Boots", "Boots"); check("isn't an item" in a.up_plan_note.cget("text"), a.up_plan_note.cget("text"))
short = dict(a.up_rows["Boots"]["needs"]); last = next(x for x in every(a.up_box) if x.winfo_class() == "TCheckbutton"); last.invoke(); check(until(lambda: a.up_state != "done", 5) or True, ""); check(done(), a.up_state)
row = a.up_rows["Boots"]; now = a.up_all["now"]; check(v["up_last"].get() == "Boots" and row["last"] and row["needs"].get("Cold", 0) > short.get("Cold", 0) and "close the gap" in words(a.up_box), (short, row["needs"], words(a.up_box))); a.update(); shot(a, "last item", a.up_card)
check(not [x for x in cut_off(a.up_card) if x], cut_off(a.up_card))
a._clip_get = lambda: "Item Class: Rings\nRarity: Rare\nPlanned Loop\nSapphire Ring\n--------\nItem Level: 80\n--------\n+30% to Cold Resistance (implicit)\n--------\n+45% to Cold Resistance\n+40% to Lightning Resistance\n"
a._up_plan_copied("Ring 1", a.up_rows["Ring 1"]["at"]); check(until(lambda: a._own_got(), 10), a.up_plan_note.cget("text")); check(done() and a.up_rows["Boots"]["needs"].get("Cold", 0) < row["needs"]["Cold"], (a.up_rows["Boots"]["needs"], row["needs"]))
check("Look for a finished one first" in words(a.up_craft_box) or not a.up_craft_card.winfo_ismapped(), words(a.up_craft_box))
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Craft planner")); a.update(); shot(a, "planner"); check(a.g_first_btn.winfo_ismapped() and not cut_off(a.g_first_btn.master), "make or buy")
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Build")); until(lambda: a.en_slot.cget("values"), 30); a.en_slot.current(next(i for i, t in enumerate(a.en_slot.cget("values")) if str(t).startswith("Boots"))); a._en_slot_show()
check(until(lambda: "(changes movement speed)" in words(a.en_lines), 60), words(a.en_lines)); check("Damage counted:" in a.en_note.cget("text"), a.en_note.cget("text")); shot(a, "build lines", a.en_lines)
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(f"window ok ({ok})", flush=True); os._exit(0)
