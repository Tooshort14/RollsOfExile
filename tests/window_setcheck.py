"""My build's box "Does the whole set fit?" in the real window. Started by smoke_setcheck.py on a screen of its own, in both editions.
Usage: python tests/window_setcheck.py FOLDER"""
import json, os, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "safe")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_build as BD, poe2_engine as EN, poe2_roller as m
import own_screen
from own_screen import larger_text, shot, size
DIR = sys.argv[1]
m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good:
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
G = "Metadata/Items/Gems/"
rare = lambda place, base, *mods: {"inventory_id": place, "additional_text": "\n".join([base] + [f"{i}. {t}" for i, t in enumerate(mods, 1)])}
STAGE = {"link": "https://example.com/g", "name": "Cheap - [1.0] Made Up", "inventory_slots": [
    {"inventory_id": "Offhand1", "unique_name": "Sunsplinter (any kind)"},
    rare("Helm1", "Ancestral Tiara", "+36% to Fire Resistance", "+31% to Cold Resistance", "+71 to maximum Energy Shield"),
    rare("BodyArmour1", "Vile Robe", "+31% to Cold Resistance", "+36% to Lightning Resistance", "+30 to Spirit"),
    rare("Belt1", "Heavy Belt", "+36% to Fire Resistance", "+31% to Cold Resistance", "+26% to Lightning Resistance"),
    rare("Ring1", "Prismatic Ring", "+31% to Cold Resistance", "+21% to Lightning Resistance", "+160 to maximum Life"),
    {"inventory_id": "Amulet1", "unique_name": "Fireflower"}, {"inventory_id": "Boots1", "unique_name": "No Such Boots"}],
    "skills": [{"id": G + "SkillGemArchmage", "support_skills": [{"id": G + "SupportGemLightningMastery"}]},
               {"id": G + "SkillGemDespair", "support_skills": [{"id": G + "SupportGemLifetap"}]}]}
ZIP = os.path.join(DIR, "[1.0] Guide.zip")
with zipfile.ZipFile(ZIP, "w") as z: z.writestr("Cheap - [1.0] Made Up.build", json.dumps(STAGE))
RING = """Item Class: Rings
Rarity: Rare
Pandemonium Whorl
Prismatic Ring
--------
Requires: Level 57
--------
Item Level: 78
--------
+8(7-10)% to all Elemental Resistances (implicit)
--------
+29(28-30) to Dexterity
+37(36-40)% to Lightning Resistance (desecrated)
"""
larger_text(m.tk); a = m.App(); size(a, 1300, 960); v = a.vars
def every(w): return [w] + [x for c in w.winfo_children() for x in every(c)]
def settle(): a.update(); a.update()
def says(w): return str(w.cget("text")) if w.winfo_ismapped() else ""
def clip(text): a._clip_get = lambda: text
cell = lambda row, k: says(a.sf_cells[row, k])
notes = lambda: "\n".join(says(w) for w in a.sf_notes.winfo_children())
def link(tile, text):
    got = [w for w in every(a.pb_tiles[tile]) if w.winfo_class() == "Label" and w.cget("text") == text]; check(len(got) == 1, (tile, text, len(got))); return got[0]
def press(w): w.event_generate("<Button-1>"); settle()
def type_in(k, text): a.sf_in[k].set(text); a._sf_typed(save=True); settle()
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Craft planner")); settle()
check(not a.sf_box.winfo_ismapped(), "no build, no box")
check(a._pb_load_path(ZIP), "the file"); settle(); check(a.sf_box.winfo_ismapped(), "a build has it")

# ---- nothing typed: what the set brings, and unknown for the rest
check([cell("set", k) for k in ("Fire", "Cold", "Lightning", "Chaos", "Spirit")] == ["+79%", "+131%", "+90%", "0", "+40"], [cell("set", k) for k in m.FT.FIELDS])
check(all(cell("total", k) == "?" for k in m.FT.FIELDS) and cell("miss", "Fire") == "?" and cell("miss", "Chaos") == "–", "unknown, never 0")
check([cell("need", k) for k in m.FT.FIELDS] == ["75%", "75%", "75%", "–", "5", "83", "121", "100"], [cell("need", k) for k in m.FT.FIELDS])
check("Unknown until you fill in the first row" in notes() and "It fits" not in notes() and "Not known: No Such Boots (its stats aren't known)" in notes(), notes())

# ---- his own numbers
for k, t in (("Fire", "-45"), ("Cold", "\u221245%"), ("Lightning", "-45"), ("Chaos", "8"), ("Str", "19"), ("Dex", "27"), ("Int", "168"), ("Spirit", "100"), ("level", "89")): type_in(k, t)
check([cell("total", k) for k in m.FT.FIELDS] == ["34%", "86%", "45%", "8%", "19", "27", "168", "140"], [cell("total", k) for k in m.FT.FIELDS])
check([cell("miss", k) for k in m.FT.FIELDS] == ["41%", "✓", "30%", "–", "✓", "56", "✓", "✓"], [cell("miss", k) for k in m.FT.FIELDS])
check("Not yet: 41% Fire Resistance, 30% Lightning Resistance, 56 Dexterity missing." in notes() and "Dexterity 83 for Sunsplinter" in notes() and "Spirit 100 for Archmage 100" in notes(), notes())
check("Skill gems at level 19" in notes() and "147 Intelligence" in notes() and "Fire up to 76%" in notes() and "4,829 gold" in notes() and "lowest roll" in notes(), notes())
check(json.loads(json.load(open(m.CONFIG_FILE, encoding="utf-8"))["pb_bare"]) == {"Fire": -45, "Cold": -45, "Lightning": -45, "Chaos": 8, "Str": 19, "Dex": 27, "Int": 168, "Spirit": 100, "level": 89}, "kept")
type_in("Dex", "abc"); check(cell("total", "Dex") == "?" and cell("miss", "Dex") == "?", "no number: unknown"); type_in("Dex", "27")
shot(a, "setcheck_numbers", a.sf_box)

# ---- his own ring instead of the guide's
i = next(n for n, it in enumerate(a.pb.stage(v["pb_stage"].get()).items) if it.slot == "Ring 1"); hat = next(n for n, it in enumerate(a.pb.stage("").items) if it.slot == "Helmet")
was = v["g_targets"].get()
clip(RING); press(link(hat, "Read mine")); check("a Ring doesn't go there" in says(a.pb_note) and v["pb_own"].get() == "{}", says(a.pb_note))
clip(""); press(link(i, "Read mine")); check("there is no item on the clipboard" in says(a.pb_note), says(a.pb_note))
clip(RING); press(link(i, "Read mine")); check("Read Pandemonium Whorl" in says(a.pb_note) and link(i, "Yours: Pandemonium Whorl"), says(a.pb_note))
check(v["g_targets"].get() == was, "reading an item doesn't load it into the planner")
check(cell("set", "Dex") == "+29" and cell("miss", "Dex") == "27" and "1 of 7 items are your own" in says(a.sf_from), (cell("set", "Dex"), says(a.sf_from)))
shot(a, "setcheck_own_item", a.pb_box); shot(a, "setcheck_own_item_box", a.sf_box)
check(own_screen.cut_off(a.sf_box) == [] and own_screen.cut_off(a.pb_box) == [], ("cut off", own_screen.cut_off(a.sf_box), own_screen.cut_off(a.pb_box)))
press(link(i, "✕")); check(cell("set", "Dex") == "0" and link(i, "Read mine"), "forgotten")

# ---- a unique can be ticked Done too
u = next(n for n, it in enumerate(a.pb.stage("").items) if it.slot == "Amulet"); press(link(u, "☐ Done")); check(link(u, "☑ Done"), "Done"); press(link(u, "☑ Done"))
s_ = " ".join(str(w.cget("text")) for w in every(a.pb_tiles[0]) if w.winfo_class() == "Label"); check("Sunsplinter  " not in s_ and "The guide wrote: any kind." in s_, s_)
check([w for w in every(a.pb_tiles[u]) if w.winfo_class() == "Label" and w.cget("text") == "Solar Amulet"], "its base is on the tile")

# ---- the first row from his own character
b = next(w for w in every(a.sf_box) if w.winfo_class() == "TButton"); b.invoke(); settle(); check("Give the Upgrades page your own character first" in says(a.sf_from), says(a.sf_from))
if not EN.missing():
    v["own_split"].set(True); v["own_code"].set(BD.encode(open(os.path.join(ROOT, "tests", "builds", "spark_027.xml"), encoding="utf-8").read())); a._bd_load(v["own_code"].get(), quiet=True); settle()
    b.invoke(); check("working it out" in says(a.sf_from), says(a.sf_from))
    check(own_screen.until(a, lambda: "From your own character" in says(a.sf_from) or "couldn't" in says(a.sf_from), 120), says(a.sf_from)); settle()
    check("From your own character" in says(a.sf_from) and a.sf_in["level"].get() == "80" and a.sf_in["Int"].get() not in ("", "168") and cell("total", "Int") != "?", (says(a.sf_from), {k: x.get() for k, x in a.sf_in.items()}))
    print("without gear:", {k: x.get() for k, x in a.sf_in.items()}, flush=True)
# ---- damaged settings and a code made to hurt: the page says so, and the build can still be forgotten
import time
for k, bad in (("pb_own", '{"x": 5, "y": ["a"]}'), ("pb_bare", '{"Fire": "a", "Cold": true, "level": [1], "Str": 1e999}'), ("pb_own", "[]"), ("pb_bare", "{")):
    v[k].set(bad); a._pb_show(); settle(); check(a.sf_box.winfo_ismapped() and cell("need", "Fire") == "75%", (k, bad))
long_ = '<PathOfBuilding2><Build level="70" className="Witch"/><Items activeItemSet="1"><Item id="1">Rarity: RARE\nX\nVile Robe\nImplicits: 0\n+' + "1" * 400000 + '</Item><ItemSet id="1"><Slot name="Body Armour" itemId="1"/></ItemSet></Items></PathOfBuilding2>'
t0 = time.time(); a._pb_load(BD.encode(long_), quiet=True); check(time.time() - t0 < 10, ("a line of 400,000 characters", time.time() - t0))
G_ = '<Gem enabled="true" gemId="Metadata/Items/Gems/SkillGemArchmage" level="1"/>'
many = long_.replace("1" * 400000, "5 to Spirit").replace("<Items", f'<Skills activeSkillSet="1"><SkillSet id="1">{f"<Skill>{G_}</Skill>" * 40000}</SkillSet></Skills><Items').replace("</PathOfBuilding2>", '<Tree activeSpec="1"><Spec><Sockets>' + '<Socket itemId="1"/>' * 600 + "</Sockets></Spec></Tree></PathOfBuilding2>")
t0 = time.time(); a._pb_load(BD.encode(many), quiet=True); settle(); check(time.time() - t0 < 25 and a.sf_box.winfo_ismapped(), ("40,000 skills and a jewel 600 times", time.time() - t0))
for big in ("T" * 400000, "a&#10;" * 5000, " " * 300000 + "x"):
    t0 = time.time(); a._pb_load(BD.encode(long_.replace("1" * 400000, "5 to Spirit").replace('<ItemSet id="1">', f'<ItemSet id="1" title="{big}">').replace('className="Witch"', f'className="{big}"')), quiet=True); settle()
    check(time.time() - t0 < 10 and len(a.pb_head.cget("text")) < 100 and len(a.pb.stages[0].title) <= 80, ("a title made to hurt", time.time() - t0))
own_ = {a._pb_key(i): "Item Class: Body Armours\nRarity: Rare\nX\ud800\nVile Robe" for i in a.pb.stage("").items[:1]}; v["pb_own"].set(json.dumps(own_)); a._pb_show(); settle(); check(len(a.pb_tiles) == len(a.pb.stage("").items), "a broken letter in a saved item"); v["pb_own"].set("{}")
real, m.FT.fit = m.FT.fit, lambda *k: 1 / 0
a._pb_show(); m.FT.fit = real; check("couldn't be added up" in str(a.sf_from.cget("text")) and a.pb_tiles, ("an error in the sum never takes the page with it", a.sf_from.cget("text")))
if os.path.exists(m.ERROR_LOG): os.remove(m.ERROR_LOG)
a._pb_forget(); settle(); check(not a.sf_box.winfo_ismapped(), "no build any more")
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
