"""The Tablets page and the Orb of Chance page in the real window, Full edition. Started by smoke_tablets.py on a screen of its own.
Usage: python tests/window_tablets.py FOLDER"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
import own_screen
from own_screen import larger_text, shot, size
DIR = sys.argv[1]
m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
TB, RO, CH = m.TB, m.RO, m.OC
ok = 0
def check(good, what):
    global ok
    if not good:
        print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
W = m.TL.MapMods(json.load(open(os.path.join(ROOT, "data", "PoE2_mod_extra.json"), encoding="utf-8"))["maps"]["Tablet"]); now = time.time()
key = lambda words: next(f["key"] for f in W.fams if words in f["text"])
book = {"league": "Test", "affixes": {f["key"]: {"at": now, "low": 2.0 + (n * 7) % 5, "n": 9} for n, f in enumerate(W.fams)}, "plain": {b: {"at": now, "low": 1.0, "n": 10} for b in TB.TYPES}}
for r in book["plain"].values(): r["low"] = 2.0
book["affixes"][key("to be Omens")]["low"] = 21.0; book["affixes"][key("allow rerolling")]["low"] = 12.4; book["affixes"][key("reappear")] = {"at": now, "low": 30.0, "n": 1}
TB.save_book(os.path.join(DIR, "tablet_prices.json"), book)
json.dump({"league": "Test", "league_manual": True, "chaos_per_div": "25", "ex_per_chaos": "30", "prices_when": str(now), "tb_type": "Ritual Tablet", "check_updates": False, "log_watch": False}, open(m.CONFIG_FILE, "w"))
larger_text(m.tk); a = m.App(); size(a, 1300, 1360)
def every(w): return [w] + [x for c in w.winfo_children() for x in every(c)]
def settle(): a.update(); time.sleep(.02); a.update()
def page(name): a.tabs.select(next(i for i, p in enumerate(a.tabs._pages) if p["text"] == name)); settle()
def label(text): return next(w for w in every(a.tabs._cur["widget"]) if w.winfo_class() == "Label" and str(w.cget("text")) == text and w.winfo_ismapped())
def press(w): w.event_generate("<Button-1>"); settle()
def whole():
    """Nothing on the page is cut off."""
    out = own_screen.cut_off(a.tabs._cur["widget"]); return [x for x in out if x.strip()]
page("Tablets"); tv = a.tb_tree
rows = [tv.item(i, "values") for i in tv.get_children()]; check(len(rows) == 35 and rows[0][0] == "PREFIXES" and rows[14][0] == "SUFFIXES", (len(rows), rows[0], rows[14]))
check("to be Omens" in rows[15][0] and rows[15][1:3] == ("~21 chaos", "9") and "allow rerolling" in rows[16][0], ("the ones that ask the most first", rows[15:18]))
check(next(r for r in rows if "reappear" in r[0])[1:3] == ("unknown", "1"), "one seller isn't a market price")
def click(words, col):
    iid = next(i for i in tv.get_children() if words in tv.item(i, "values")[0]); tv.see(iid); settle(); x, y, w, h = tv.bbox(iid, col); tv.event_generate("<Button-1>", x=x + w // 2, y=y + h // 2); settle()
click("Rare Monsters", "want"); click("to be Omens", "keep"); click("Gold found", "dead")
check({k: x[0] for k, x in a._tb_marks().items()} == {key("number of Rare Monsters"): "want", key("to be Omens"): "keep", key("Gold found"): "dead"}, a._tb_marks())
click("to be Omens", "affix"); check(len(a._tb_marks()) == 3, "a click on the words marks nothing")
press(next(w for w in every(a.tabs._cur["widget"]) if w.winfo_class() == "TButton" and str(w.cget("text")) == "Mark by price")); a.tb_use_prices(); settle(); marks = a._tb_marks(); check(marks[key("allow rerolling")] == ["keep", "app"] and marks[key("Gold found")] == ["dead", "me"], marks[key("allow rerolling")])
check("Your own 3 marks stayed" in a.tb_note.cget("text"), a.tb_note.cget("text")); shot(a, "tablets")
press(label("Breach")); check(a.vars["tb_type"].get() == "Breach Tablet" and any("Hiveblood" in tv.item(i, "values")[0] for i in tv.get_children()) and not any("Omens" in tv.item(i, "values")[0] for i in tv.get_children()), "another kind of tablet")
press(label("Ritual")); press(label("3")); check(a._num("tb_need_rare") == 3, "after an Alchemy"); press(label("2"))
check(not a.tb_orbs_row.winfo_ismapped(), "a stash tab: the orbs are in the inventory"); press(label("Inventory")); check(a.tb_orbs_row.winfo_ismapped(), "tablets in the inventory: the orbs can be in the Currency tab")
press(label("In the Currency tab")); check(not a.tbo_grid.canvas.winfo_ismapped() and any("Transmutation" == str(w.cget("text")) for w in every(a.orb_pos["tb"]) if w.winfo_class() == "TLabel"), "five positions instead of the grid"); a._orb_fill_positions("tb"); settle()
check(not whole(), whole()); shot(a, "tablets_currency"); check(m.is_set(a._num("tb_regal_x"), a._num("tb_regal_y")), "filled from the screen size"); press(label("In my inventory")); press(label("Stash tab")); check(a.tbo_grid.canvas.winfo_ismapped() and not whole(), whole())
a.vars["tb_regal"].set(False); a._tb_choice(); check(not a.vars["tb_exalt"].get(), "no Regal, no Exalted"); a.vars["tb_exalt"].set(True); a._tb_choice("exalt"); check(a.vars["tb_regal"].get(), "the Exalted brings the Regal")
a.tbo_grid.cells["inventory"] = {(4, c) for c in range(8)}; a.orb_count["tb"] = {"trans": 80, "aug": 60, "regal": 20, "alch": 60, "exalt": 5}; a._orbs_say("tb"); a.tbo_grid.draw()
for n in range(60): a.tb_grid.set_cell(n // 12, n % 12, "hit" if n % 4 == 1 else "skip" if n == 7 else "miss")
a.tb_stats = {"sell": 15, "bench": 44, "trans": 58, "aug": 60, "regal": 15, "alch": 44, "exalt": 0, "left": 0}; a._tb_finished("DONE", m.GREEN, "15 to sell (green), 44 for 3 to 1 (red)."); settle()
check(not whole(), whole()); shot(a, "tablets_done", a.orb_lbl["tb"])
page("Orb of Chance"); check(not whole(), whole())
a.cho_grid.cells["inventory"] = {(r, c) for r in (3, 4) for c in range(12)}; a.orb_count["ch"] = {"chance": 240}; a._orbs_say("ch"); a.cho_grid.draw()
a._ch_show([CH.Item([(n // 12, 2 * (n % 12)), (n // 12, 2 * (n % 12) + 1)], (0, 0), "Item Class: Belts\nRarity: Normal\nUtility Belt", "Utility Belt" if n < 200 else "Heavy Belt") for n in range(288)]); settle()
check("Mageblood" in a.ch_note.cget("text") and "Headhunter" in a.ch_note.cget("text") and "Only from a boss: Ingenuity" in a.ch_note.cget("text"), a.ch_note.cget("text")); shot(a, "chance_list")
for n in range(100):
    for k in (0, 1): a.ch_grid.set_cell(n // 12, 2 * (n % 12) + k, "hit" if n in (31, 78) else "empty")
a._ch_price_got = lambda: None
for n in (31, 78): x = CH.Item([(n // 12, 2 * (n % 12))], (0, 0), "", "Utility Belt"); x.name = "Cat O' Nine Tails"; a._ch_unique(x)
a.ch_got["Cat O' Nine Tails"]["price"] = "about 3 ex asked, 9 sellers"; a._ch_show_got(); a.ch_stats = {"used": 100, "hits": 2, "gone": 98, "left": 188}; a._ch_finished("DONE", m.GREEN, "100 orbs used: 2 unique, 98 destroyed, 188 white ones left. That's the limit you set: 100 orbs."); settle()
check(not whole(), whole()); shot(a, "chance_done")
press(label("Rings and amulets")); check(a.vars["ch_size"].get() == "small" and not a.ch_items, "another kind of item")
page("Waystone roller"); check(not any("ablet" in str(w.cget("text")) for w in every(a.tabs._cur["widget"]) if w.winfo_class() in ("Label", "TLabel", "TRadiobutton")), "no tablets there any more"); shot(a, "waystones")
for name in ("Tablets", "Orb of Chance"):                       # at no width does the page jump up and down without end
    page(name); check(not own_screen.restless(a, range(1240, 1330, 3), 900), (name, "comes to rest at every width"))
check(not os.path.exists(m.ERROR_LOG) or not os.path.getsize(m.ERROR_LOG), open(m.ERROR_LOG).read() if os.path.exists(m.ERROR_LOG) else "")
print(f"OK: {ok} checks in the window", flush=True); os._exit(0)
