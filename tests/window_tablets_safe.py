"""The Tablets page of the Safe edition in the real window: the price list, the marks, and what the page says about a tablet the player copied. Nothing of the Full page's grids, orbs, positions and
Start is there. Also: Safe's menu in a low window. Started by smoke_tablets.py on a screen of its own, at 100% and 150%.
Usage: POE2ROLLER_EDITION=safe python tests/window_tablets_safe.py FOLDER"""
import json, os, re, sys, time
os.environ["POE2ROLLER_EDITION"] = "safe"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
import own_screen
from own_screen import TEXT, larger_text, shot, size
DIR = sys.argv[1]
m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
TB = m.TB
ok = 0
def check(good, what):
    global ok
    if not good:
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
W = m.TL.MapMods(json.load(open(os.path.join(ROOT, "data", "PoE2_mod_extra.json"), encoding="utf-8"))["maps"]["Tablet"]); now = time.time()
key = lambda words: next(f["key"] for f in W.fams if words in f["text"])
rares, omens, gold, reroll, sooner = key("number of Rare Monsters"), key("to be Omens"), key("Gold found"), key("allow rerolling"), key("reappear")
book = {"league": "Test", "affixes": {f["key"]: {"at": now, "low": 2.0 + (n * 7) % 5, "n": 9} for n, f in enumerate(W.fams)}, "plain": {b: {"at": now, "low": 2.0, "n": 10} for b in TB.TYPES}}
book["affixes"][omens]["low"] = 21.0; book["affixes"][reroll]["low"] = 12.4; book["affixes"][sooner] = {"at": now, "low": 30.0, "n": 1}; book["affixes"][rares]["low"] = 5.1
TB.save_book(os.path.join(DIR, "tablet_prices.json"), book)
json.dump({"league": "Test", "league_manual": True, "chaos_per_div": "25", "ex_per_chaos": "30", "prices_when": str(now), "tb_type": "Ritual Tablet", "check_updates": False, "log_watch": False, "voice_on": False, "tb_limit": "10"}, open(m.CONFIG_FILE, "w"))
made = m.tk.Tk.__init__
def edges(self, *a, **k):
    made(self, *a, **k)
    if sys.platform != "win32":
        self.option_add("*Label.borderWidth", 2, "widgetDefault")                  # Windows draws labels this much higher: tests/smoke_window.py
m.tk.Tk.__init__ = edges
larger_text(m.tk); a = m.App(); size(a, 1300, 940)
def every(w): return [w] + [x for c in w.winfo_children() for x in every(c)]
def settle():
    for _ in range(5): a.update(); time.sleep(.02)
def page(name): a.tabs.select(next(i for i, p in enumerate(a.tabs._pages) if p["text"] == name)); settle()
def words(): return [str(w.cget("text")) for w in every(a.tabs._cur["widget"]) if w.winfo_class() in ("Label", "TLabel", "TButton", "TRadiobutton", "TCheckbutton") and w.winfo_ismapped()]
def button(text): return next(w for w in every(a.tabs._cur["widget"]) if w.winfo_class() == "TButton" and str(w.cget("text")) == text)
def label(text): return next(w for w in every(a.tabs._cur["widget"]) if w.winfo_class() == "Label" and str(w.cget("text")) == text and w.winfo_ismapped())
def press(w): w.event_generate("<Button-1>"); settle()
def whole():
    """Nothing on the page is cut off."""
    return [x for x in own_screen.cut_off(a.tabs._cur["widget"]) if x.strip()]
def tablet(*keys, rarity="Magic", base="Ritual Tablet", uses=10, extra=""):
    rows = [W.by_key[k]["tiers"][0] for k in keys]; name = base if rarity == "Magic" else "Grim Mark\n" + base
    return (f"Item Class: Tablet\nRarity: {rarity}\n{name}\n--------\nItem Level: 80\n--------\n{{ Implicit Modifier }}\nAdds Ritual Altars to a Map\n{uses} uses remaining\n--------\n"
            + "".join(f'{{ {r["kind"].title()} Modifier "{r["name"]}" (Tier: 1) }}\n{re.sub(r"[(]([0-9]+)-[0-9]+[)]", lambda x: x.group(1) + x.group(0), r["text"])}\n' for r in rows) + extra)
def copied(text):
    """The player copies an item in the game: what the page says then."""
    a.q.put(("copied", text)); a._poll(); settle(); return a.tb_head.cget("text"), a.tb_more.cget("text"), [[str(w.cget("text")) for w in a.tb_have.grid_slaves(row=r)][::-1] for r in range(1, a.tb_have.grid_size()[1])]

menu = [p["text"] for p in a.tabs._pages if not p["hidden"]]; check("Tablets" in menu and "Orb of Chance" not in menu, menu)
page("Tablets"); tv = a.tb_tree
rows = [tv.item(i, "values") for i in tv.get_children()]; check(len(rows) == 35 and "to be Omens" in rows[15][0] and rows[15][1:3] == ("~21 chaos", "9"), (len(rows), rows[15]))
there = words(); check(all(x in there for x in ("1. WHICH AFFIXES DO YOU WANT?", "2. WHEN IS ONE GOOD?", "3. COPY A TABLET", "Look up prices", "Mark by price", "Always keep from", "No tablet yet")), there)
check(not any(x in t for t in there for x in ("Start", "Pause", "Stop", "Find my orbs", "YOUR ORBS", "SCREEN POSITIONS", "Stash tab", "Regal", "Currency tab", "WHERE ARE THEY", "Test positions", "Ready check")), ("nothing of the run", there))
check(not any(w.winfo_class() == "Canvas" and w.bind("<B1-Motion>") for w in every(a.tabs._cur["widget"])), "no grid to draw on"); check(not whole(), whole()); shot(a, "safe_tablets_empty")
got = copied(tablet(rares, sooner)); check(got[0] == "No marks yet", got)
button("Mark by price").invoke(); settle(); check("never called bad" in a.tb_note.cget("text") and "Alchemy" not in a.tb_note.cget("text"), a.tb_note.cget("text")); check(not whole(), whole())
got = copied(tablet(rares, sooner)); check(got[0] == "Can't tell: this affix has no price yet and no mark" and got[2][1][1:] == ["No mark", "unknown", "1"], got); check(not whole(), whole()); shot(a, "safe_tablets_unsure", a.tb_have)
got = copied(tablet(gold, omens)); check(got[0] == 'Keep: an "Always keep"' and got[2][1][1:] == ["Always keep", "~21 chaos", "9"] and len(got[2]) == 2, got); check(not whole(), whole()); shot(a, "safe_tablets_keep", a.tb_have)
def click(words_, col):
    iid = next(i for i in tv.get_children() if words_ in tv.item(i, "values")[0]); tv.see(iid); settle(); x, y, w, h = tv.bbox(iid, col); tv.event_generate("<Button-1>", x=x + w // 2, y=y + h // 2); settle()
click("Rare Monsters", "want"); click("reappear", "dead"); got = copied(tablet(rares, sooner)); check(got[0] == "Bad: use it for 3 to 1" and "Orb of Alchemy" in got[1] and not whole(), (got, whole())); shot(a, "safe_tablets_bad", a.tb_have)
click("reappear", "want"); check(a.tb_head.cget("text") == 'Keep: 2 "Want"', ("the mark is changed: judged again without a second copy", a.tb_head.cget("text")))
got = copied(tablet(rares)); check(got[0] == 'One more "Want" needed' and "Augmentation" in got[1] and len(got[2]) == 1, got); shot(a, "safe_tablets_next", a.tb_have); press(label("1")); check(a.tb_head.cget("text") == 'Keep: 1 "Want"', a.tb_head.cget("text")); press(label("2"))
got = copied(tablet(rares, gold, omens, reroll, rarity="Rare", uses=3)); check(got[0].startswith("Keep") and len(got[2]) == 4 and "Only 3 uses" in got[1] and not whole(), (got, whole()))
a.clipboard_clear(); a.clipboard_append("nothing"); high = a.tb_have.winfo_height(); button("Read clipboard").invoke(); settle(); check("not a tablet" in a.tb_head.cget("text") and a.tb_have.winfo_height() < 5 < high, (a.tb_head.cget("text"), a.tb_have.winfo_height(), high))
page("Vaal"); a._helper_look(); check(not a._ears, "another page: the copy key isn't listened to"); page("Tablets"); a._helper_look(); check(a._ears, "and here it is")
for x, y in ((a.winfo_screenwidth() - 30, 500), (40, a.winfo_screenheight() - 20)):          # the inventory is at the right edge of the screen: the answer at the mouse stays on it
    a.event_generate("<Motion>", warp=True, x=x - a.winfo_rootx(), y=y - a.winfo_rooty()); settle(); check(abs(a.winfo_pointerx() - x) < 3, (a.winfo_pointerx(), x)); copied(tablet(sooner, reroll)); t = a._tag_win
    check(t.winfo_rootx() >= 0 and t.winfo_rootx() + t.winfo_width() <= a.winfo_screenwidth() and t.winfo_rooty() + t.winfo_height() <= a.winfo_screenheight(), ("off the screen", t.winfo_rootx(), t.winfo_width(), t.winfo_rooty()))
check(not own_screen.restless(a, range(1240, 1330, 3), 900), "at no width does the page jump up and down without end")
size(a, 1240, 800); check(not whole(), whole())
wide, line = a.winfo_width(), a.tabs.groups["bottom"]["frame"]; a.minsize(1, 1)
for high in {1.0: (620, 940), 1.25: (668, 775), 1.5: (760, 930)}[TEXT]:                    # every page's name in the menu, whole, also in a low window (668: a laptop with 1366 x 768)
    a.geometry(f"{wide}x{high}"); settle(); time.sleep(.2); settle(); end = a.winfo_rooty() + a.winfo_height(); check(a.winfo_height() == high, (a.winfo_height(), high))
    for p in a.tabs._pages:
        w = p["label"]; check(p["hidden"] or w.winfo_viewable() and w.winfo_height() >= w.winfo_reqheight() - 1 and w.winfo_rooty() + w.winfo_height() <= (end if m.NAV_PAGES[p["text"]] == "bottom" else line.winfo_rooty()), ("in the menu", high, p["text"], w.winfo_height(), w.winfo_reqheight()))
    if high < 800: shot(a, f"safe_menu_{high}")
check(not os.path.exists(m.ERROR_LOG) or not os.path.getsize(m.ERROR_LOG), open(m.ERROR_LOG).read() if os.path.exists(m.ERROR_LOG) else "")
print(f"OK: {ok} checks in the Safe window at {TEXT:.0%}", flush=True); os._exit(0)
