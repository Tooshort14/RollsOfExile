"""The guide's stages on the Upgrades page in the real window. Started by smoke_stages.py on a screen of its own, twice: the second time with the settings the first
one left behind. Usage: python tests/window_stages.py FOLDER [again]"""
import io, json, os, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "safe")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_build as BD, poe2_roller as m
import own_screen
from own_screen import larger_text, shot, size
DIR, AGAIN = sys.argv[1], len(sys.argv) > 2
m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good:
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
NEW = open(os.path.join(ROOT, "tests", "builds", "spark_027.xml"), encoding="utf-8").read()
code = lambda level: BD.encode(NEW.replace('level="80"', f'level="{level}"', 1))
def planner(name): return json.dumps({"link": "https://example.com/g", "name": name, "inventory_slots": [{"inventory_id": "Helm1", "additional_text": "Gladiatorial Helm\n1. +152 to maximum Life"}]})
ZIP = os.path.join(DIR, "[1.0] Guide.zip")
with zipfile.ZipFile(ZIP, "w") as z:
    for n in ("Campaign", "Early Maps"): z.writestr(f"{n} - [1.0] Guide.build", planner(f"{n} - [1.0] Guide"))

larger_text(m.tk); a = m.App(); size(a, 1300, 940); v = a.vars
def every(w): return [w] + [x for c in w.winfo_children() for x in every(c)]
card = a.up_gname.master
def settle(): a.update(); a.update()
def button(text):
    settle()
    b = [w for w in every(card) if w.winfo_class() == "TButton" and w.cget("text") == text and w.winfo_ismapped()]; check(len(b) == 1, ("one such button on the card", text, len(b))); return b[0]
def says(w): return str(w.cget("text")) if w.winfo_ismapped() else ""
def clip(text): a._clip_get = lambda: text
titles = lambda: [s.title for s in a.pb.stages]
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Upgrades")); settle()

if AGAIN:                                                          # started again: every stage is still there, and the one he looked at
    own_screen.until(a, lambda: a.pb is not None, 10); settle()
    check(titles() == ["Campaign", "Early Maps", "Endgame"] and a.up_stage_box.get() == "Endgame" and a.up_stage_box.winfo_ismapped(), (titles(), a.up_stage_box.get()))
    check(a._up_guide_xml() is not None, "the stage added from a code has its numbers")
    check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
    a._close(); print(ok, "checks passed", flush=True); os._exit(0)

# ---- nothing loaded: no stage to pick or to add to
check(not a.up_stage_box.winfo_ismapped() and not a.up_name_row.winfo_ismapped() and says(a.up_gsay) == "", "an empty card")
clip(""); button("Paste code or link").invoke(); settle(); check("clipboard is empty" in says(a.up_gsay), says(a.up_gsay))
clip(code(70)); button("Paste code or link").invoke(); settle(); check(a.pb and len(titles()) == 1 and says(a.up_gsay) == "", "the first one")

# ---- one stage: it says which, and how to get the others
check(a.up_stage_box.winfo_ismapped() and a.up_stage_box.get() == titles()[0] and "Add as another stage" in says(a.up_gnote), (a.up_stage_box.get(), says(a.up_gnote)))

# ---- a second and a third one: name it here, on this page
clip(code(85)); button("Add as another stage").invoke(); settle()
check(a.up_name_row.winfo_ismapped() and not a.pb_name_row.winfo_manager() and a.pb_name.get() == "Level 85" and "level 85" in says(a.up_gsay), (a.pb_name.get(), says(a.up_gsay)))
button("Cancel").invoke(); settle(); check(len(titles()) == 1 and not a.up_name_row.winfo_ismapped() and says(a.up_gsay) == "", "Cancel")
button("Add as another stage").invoke(); a.pb_name.set("Maps"); button("Add stage").invoke(); settle()
check(titles()[1:] == ["Maps"] and a.up_stage_box.get() == "Maps" and not a.up_name_row.winfo_ismapped() and "Added Maps" in says(a.up_gsay) and "Only one" not in says(a.up_gnote), (titles(), says(a.up_gsay)))
clip(code(97)); button("Add as another stage").invoke(); a.pb_name.set("Endgame"); button("Add stage").invoke(); settle(); check(titles()[1:] == ["Maps", "Endgame"], titles())
check("level 97" in says(a.up_gname), ("the level of the stage he looks at", says(a.up_gname))); last = a._up_guide_xml(); a.up_stage_box.set("Maps"); a.up_stage_box.event_generate("<<ComboboxSelected>>"); settle()
check(a._up_stage().title == "Maps" and a._up_guide_xml() not in (None, last) and says(a.up_gsay) == "", "the page works with the stage he picked")
shot(a, "stages")

# ---- a wrong paste loses nothing, now or after a restart; and the message stays, also while his own file is watched
extra = v["pb_extra"].get(); check(len(json.loads(extra)) == 2, extra)
own = os.path.join(DIR, "me.xml"); open(own, "w", encoding="utf-8").write(NEW); a._up_open(own); settle()
clip("hello"); button("Paste code or link").invoke(); settle(); check(titles()[1:] == ["Maps", "Endgame"] and v["pb_extra"].get() == extra, ("the added stages are still saved", v["pb_extra"].get()[:80]))
check("isn't a Path of Building" in says(a.up_gsay), says(a.up_gsay)); own_screen.until(a, lambda: False, 4); check("isn't a Path of Building" in says(a.up_gsay), "still there after a look at his file")
button("Add as another stage").invoke(); settle(); check("isn't a Path of Building" in says(a.up_gsay) and not a.up_name_row.winfo_ismapped(), says(a.up_gsay))

# ---- the build file: every stage at once, but no numbers; a stage from a code beside them has them
a._pb_ask_file = lambda: ""; button("Load build file").invoke(); settle(); check(len(titles()) == 3, "nothing picked, nothing changed")
bad = os.path.join(DIR, "bad.zip"); open(bad, "w").write("x"); a._pb_ask_file = lambda: bad; button("Load build file").invoke(); settle(); check("Couldn't read bad.zip" in says(a.up_gsay) and len(titles()) == 3, says(a.up_gsay))
a._pb_ask_file = lambda: ZIP; button("Load build file").invoke(); settle()
check(titles() == ["Campaign", "Early Maps"] and says(a.up_gsay) == "" and "no numbers" in says(a.up_gnote) and "Add as another stage" in says(a.up_gnote), (titles(), says(a.up_gnote)))
clip(code(97)); button("Add as another stage").invoke(); a.pb_name.set("Endgame"); button("Add stage").invoke(); settle()
check(titles() == ["Campaign", "Early Maps", "Endgame"] and a._up_guide_xml() is not None and "no numbers" not in says(a.up_gnote), (titles(), says(a.up_gnote)))

check("is it the right one" not in says(a.up_onote), ("a build file has no class: its name isn't one", says(a.up_onote)))
other = BD.encode(NEW.replace("Ranger", "Witch")); clip(other); button("Add as another stage").invoke(); a.pb_name.set("Other"); button("Add stage").invoke(); settle()
check("Your guide is a Witch, you are a Ranger" in says(a.up_onote), says(a.up_onote))
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Craft planner")); settle(); a._pb_remove_stage(); check(titles()[2:] == ["Endgame"], titles()); a._pb_stage("Endgame")

# ---- the Craft planner has the same stages, and its own row for the name
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Craft planner")); settle()
a._pb_add(); settle(); check(a.pb_name_row.winfo_manager() and not a.up_name_row.winfo_manager(), "asked where he clicked"); a._pb_add_cancel(); check(not a.pb_name_row.winfo_manager(), "")
for t in (m.PB_HELP, a.UP_GUIDE_HOW): check("Load build file" in t and "Add as another stage" in t and "Paste item below" not in t, ("every button it names is on both pages", t))

# ---- the routes are drawn again (a click on a card, a price that comes in): what he looks at stays where it is
import poe2_guide as G
a.pool.data; cls, base = "Rings", "Sapphire Ring"; gp = G.Pool(a.pool.data[cls][base], 82, a.extra.desecrated_pool(cls, base), a.extra.names, a.extra.blood_pool(cls, base), a.pool.slots(cls, base))
w1 = G.make_want(gp, "prefix", "IncreasedLife", 5, "+# to maximum Life"); res = G.simulate(G._pol(G.Goal([(1, [w1])]), gp, cls, G.load_essences(), mtier="Greater"), runs=8, seed=1, price=lambda n: 0.01)
a.g_routes = {"cheapest": res, "safest": res, "simplest": res, "same": {"safest": True, "simplest": True}, "base": base, "ilvl": 82, "cls": cls}; a._g_show_routes(); own_screen.until(a, lambda: False, 0.5)
page = a.g_cards
while not hasattr(page, "canvas"): page = page.master
for part in (0.45, 0.6, 0.8):
    page.canvas.yview_moveto(part); own_screen.until(a, lambda: False, 0.2); was = a.g_cards.winfo_rooty(); check(page.canvas.canvasy(0) > 100, "scrolled down")
    a._g_show_routes(); own_screen.until(a, lambda: False, 0.5); check(abs(a.g_cards.winfo_rooty() - was) <= 2, ("the page jumped", part, was, a.g_cards.winfo_rooty()))
    a.pb_price_lbl.config(text="one\ntwo\nthree\nfour"); a._g_show_routes(); own_screen.until(a, lambda: False, 0.5); check(abs(a.g_cards.winfo_rooty() - was) <= 2, ("also when something above it grows", part, was, a.g_cards.winfo_rooty())); a.pb_price_lbl.config(text="")
    own_screen.until(a, lambda: False, 0.2)

# ---- nothing is cut off, in the narrowest window, too
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Upgrades"))
for wide in (1300, 1000, 100):
    size(a, wide, 940); clip(code(97)); a._pb_add("up"); settle(); shot(a, f"stages_name_{wide}")
    for w in every(card):
        if w.winfo_ismapped() and w.winfo_class() in ("TButton", "TCombobox", "TEntry"): check(w.winfo_rootx() + w.winfo_width() <= card.winfo_rootx() + card.winfo_width() and w.winfo_width() >= (w.winfo_reqwidth() - 1 if w.winfo_class() == "TButton" else 100), ("cut off", wide, w.winfo_class(), w.winfo_width(), w.winfo_reqwidth()))
a._pb_add_cancel(); a._save_config(quiet=True)
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
