"""The KEEPERS card's item types in the real window: choose, tick, a whole group, close and open again. Started by smoke_dps.py. Usage: python tests/window_types.py FOLDER"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "safe")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
from own_screen import larger_text, shot, size
DIR = sys.argv[1]; m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good: print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
larger_text(m.tk); a = m.App(); size(a, 1300, 940); v = a.vars
def settle(): a.update(); a.update()
def every(w): return [w] + [x for c in w.winfo_children() for x in every(c)]
page = "Stash sweep" if m.SAFE else "Stash scanner"
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == page)); settle()
row, box = a.sc_type_row, a.sc_type_box
def pick(label): box.set(label); box.event_generate("<<ComboboxSelected>>"); settle()
boxes = lambda: {str(w.cget("text")): w for w in every(row) if w.winfo_class() == "TCheckbutton" and w.winfo_ismapped()}
button = lambda text: next(w for w in every(row) if w.winfo_class() == "TButton" and w.cget("text") == text and w.winfo_ismapped())
item = lambda cls: {"text": "x", "res": {"item_class": cls, "rarity": "Rare", "mods": [{"tier": 1, "tiers": 5, "lines": ["a"]}], "base": ""}, "keep": True, "cls": cls, "t1": 1, "t2": 0, "name": cls, "dps": None}
check(box.get() == "Every type" and not row.winfo_ismapped() and v["sc_types_mode"].get() == "all", "at first every type counts")
a.sc_rows = [item("Rings"), item("Bows")]; a._sc_refill()
kept = lambda: [r["cls"] for r in a.sc_rows if r["keep"]]
pick("Only these"); check(len(boxes()) == len(a.affixes.classes) and "Until then every type counts" in a.sc_type_said.cget("text") and kept() == ["Rings", "Bows"], (len(boxes()), a.sc_type_said.cget("text")))
boxes()["Rings"].invoke(); settle(); check(json.loads(v["sc_types"].get()) == ["Rings"] and kept() == ["Rings"] and a.sc_type_said.cget("text") == "Only Rings.", (kept(), a.sc_type_said.cget("text")))
shot(a, "types")
for w in every(row):
    if w.winfo_ismapped() and w.winfo_class() in ("TCheckbutton", "TButton"): check(w.winfo_width() >= w.winfo_reqwidth() - 1 and w.winfo_rootx() + w.winfo_width() <= row.winfo_rootx() + row.winfo_width() + 1, ("cut off", w.cget("text"), w.winfo_width(), w.winfo_reqwidth()))
pick("All but these"); check(kept() == ["Bows"] and a.sc_type_said.cget("text") == "All but Rings.", kept())
head = next(w for w in every(row) if w.winfo_class() == "Label" and str(w.cget("text")).startswith("Weapons")); head.event_generate("<Button-1>"); settle()
check("Bows" in json.loads(v["sc_types"].get()) and "Wands" in json.loads(v["sc_types"].get()) and kept() == [], v["sc_types"].get()); head.event_generate("<Button-1>"); settle(); check(json.loads(v["sc_types"].get()) == ["Rings"], "all on: all off again")
button("Done").invoke(); settle(); check(not boxes() and row.winfo_ismapped() and "All but Rings" in a.sc_type_said.cget("text"), "closed: only the choice"); button("Change").invoke(); settle(); check(boxes()["Rings"].instate(["selected"]), "still ticked")
good = dict(item("Rings"), level="look", why="Worth a look", wants=[1, 1], room=2, wanted=True, name="Doom Loop"); a.sc_rows = [good]; pick("Only these"); a._sc_best_fill(); settle()
shown = lambda: [w.cget("text") for w in every(a.sc_best_box) if w.winfo_class() == "Label"]
check(any("Doom Loop" in x for x in shown()), ("ticked: offered to craft on", shown())); pick("All but these"); check(not shown() and str(a.sc_ask_btn.cget("state")) == "disabled", ("a blocked type isn't offered to craft on, and the market isn't asked for it", shown()))
pick("Only these"); check(any("Doom Loop" in x for x in shown()), "wanted again: back"); a.sc_rows = [item("Rings"), item("Bows")]
pick("Every type"); check(not row.winfo_ismapped() and kept() == ["Rings", "Bows"] and json.loads(v["sc_types"].get()) == ["Rings"], "the list isn't lost"); shot(a, "types_all")
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
