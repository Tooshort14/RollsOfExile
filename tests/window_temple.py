"""The Temple page in the real window: every step's page, every text fits, also with larger text and in a small window. Started by smoke_temple.py in both editions.
Usage: python tests/window_temple.py FOLDER"""
import faulthandler, json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("POE2ROLLER_EDITION", "full")
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.dont_write_bytecode = True
import urllib.request
def no_net(*a, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
import poe2_roller as m
import own_screen
from own_screen import larger_text, shot, size, until, restless, cut_off
from temple_scene import console
DIR = sys.argv[1]; m.DATA_DIR = DIR; m.CONFIG_FILE = os.path.join(DIR, "c.json"); m.ERROR_LOG = os.path.join(DIR, "errors.log")
ok = 0
def check(good, what):
    global ok
    if not good: print(f"FAILED at line {sys._getframe(1).f_lineno}:", what, flush=True); os._exit(1)
    ok += 1
m.AX.fetch_leagues = lambda: []
larger_text(m.tk); a = m.App(); size(a, 1300, 1000); a._save_config = lambda *x, **k: None
a.tabs.select(next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == "Temple")); a.update()
t = a.temple
def shown(w, out=None):
    out = [] if out is None else out
    for c in w.winfo_children():
        if c.winfo_ismapped():
            try: out.append(str(c.cget("text")))
            except m.tk.TclError: pass
            shown(c, out)
    return out
words = lambda: " ".join(shown(t.turn) + shown(t.heard))
def fits(what):
    check(t.page_now is not None and not t.busy, (what, "no answer")); until(a, lambda: not t.redraw, 2)
    for box in (t.turn, t.heard, t.goals, t.views, t.worth_box, t.worth_lbl.master):
        until(a, lambda: not cut_off(box), 5); check(not cut_off(box), (what, cut_off(box)))
def do(what, name=None):
    t.do(what); until(a, lambda: not t.busy, 30); a.update(); fits(what)
    if name: shot(a, name)
# heights, too: the scroll bar takes width from the board, a narrower board is lower, and where the page just fitted the bar came and went without end (the app hung). So every height is tried at which
# the page fits with the bar and not without it. In a hang there the test ends itself
page = t.board
while not isinstance(page, m.ScrollFrame): page = page.master
def rests(what, widths, most=60):
    top = a.winfo_screenheight()
    for wide in widths:
        broad = min(round(wide * own_screen.TEXT), a.winfo_screenwidth()); tall = []
        for high in (700, top):                                                   # with the bar, and without it
            a.geometry(f"{broad}x{high}"); until(a, lambda: False, .6); tall.append(page.inner.winfo_reqheight() + a.winfo_height() - page.canvas.winfo_height())
        print(what, broad, tall, flush=True)
        for high in range(min(tall) - 6, min(top, max(tall) + 7, min(tall) + most)):
            faulthandler.dump_traceback_later(20, exit=True)
            a.geometry(f"{broad}x{high}"); end, last, was = time.time() + 1.5, time.time(), None
            while time.time() < end and time.time() - last < .06:
                a.update(); now = (page._bar_on, t.board.winfo_height())
                if now != was: was, last = now, time.time()
            check(time.time() < end, f"{what}: never comes to rest at {broad} x {high}")
        # the page built again (a click, prices): for a moment it is shorter, so the bar goes and comes back, and the width changes twice. Once, every such change built the page again: an endless loop
        built, real = [0], t._again
        def again(): built[0] += 1; real()
        t._again = again
        for high in range(min(top, max(tall)) - 72, min(top, max(tall) + 12), 6):
            faulthandler.dump_traceback_later(20, exit=True)
            a.geometry(f"{broad}x{high}"); a.update(); again(); built[0] = 0; end = time.time() + .4
            while time.time() < end and built[0] < 4: a.tk.dooneevent(2) or time.sleep(.002)
            check(built[0] < 3, f"{what}: builds itself again and again at {broad} x {high}")
        t._again = real
    faulthandler.cancel_dump_traceback_later(); size(a, 1300, 1000)
until(a, lambda: t.page_now and not t.busy, 30); check("Show the app your temple" in words() and "Press F3" in words() and "unknown" in " ".join(shown(t.worth_box)) and "0.0" not in " ".join(shown(t.worth_box)), words())
fits("start"); shot(a, "temple_start")
rests("start", (1600, 1400, 1353))
a.book.put("Test", {"architect's orb": 2.1, "vaal cultivation orb": 1.4, "core destabiliser": 1.0, "crystallised corruption": .42, "vaal armourer's infuser": .14, "vaal blacksmith's infuser": 1.1, "vaal arcanist's infuser": .008,
                    "vaal catalysing infuser": 2.2}, 15.8, 21.7, {})
w, h, px = console({"E9": "path", "E8": "path", "E7": "path", "E6": "path", "E5": "path", "G4": "architect", "F9": "surgeon", "D8": "garrison", "D7": "commander"}, ("smithy", "golem", "spymaster", "synth", "alchemy", "vault"))
t.taken = None; t._ask("see", w, h, px); until(a, lambda: not t.busy, 60); a.update()
check("Read 9 tiles and 6 cards" in words() and "Place in this order" in words(), words()[:400]); fits("read"); shot(a, "temple_turn")
check("Architect's Orb: 2.1 Div" in shown(t.worth_box) and "Green brings the most" in t.worth_lbl.cget("text"), shown(t.worth_box))
x, y, dx, dy = t.board.geo; import poe2_temple_page as TG
check(all(TG.tile_at(*TG.centre(i, x, y, dx, dy), x, y, dx, dy) == i for i in range(81)) and TG.tile_at(0, 0, x, y, dx, dy) is None, "the tile under the mouse")
t.board._hover(67); check(t.under.cget("text").startswith("E8 · Path"), t.under.cget("text"))
do("money", "temple_currency"); check(t.page_now["goal"] == "money" and "Goal:" in words(), words()[:300])
for what, name in (("view:current", None), ("view:after", None), ("view:goal", "temple_ahead"), ("view:plan", None), ("goal:rush", None), ("goal:smithies", None), ("goal:custom", None), ("close", None), ("goal:farm", None), ("inspect:66", "temple_tile"),
                   ("close", None), ("options", None), ("close", None), ("back", "temple_cards"), ("medals", None), ("med:add", None), ("added:golem", None), ("waystones", None), ("close", None), ("edit", "temple_edit"), ("brush:smithy", None), ("erase", None),
                   ("lock", None), ("solve", None), ("confirm", "temple_after")): do(what, name)
t.open_folds = {"More about this turn"}; do("undo"); check(until(a, lambda: "What it changes (estimate)" in words(), 5), words()[-700:]); shot(a, "temple_more", t.turn)
for wide in (1300, 1100, 1000):
    size(a, wide, 1000); until(a, lambda: False, .5); fits(wide)
check(not restless(a, range(1050, 1090, 3), 1000), "the page never comes to rest")
# the key: heard only with the game in front, kept away from keys that do something already
m.game_front = lambda: None; K = type("K", (), {"name": "f3"}); a._on_key(K); check(a.q.empty() or all(x[0] != "temple" for x in list(a.q.queue)), "the game isn't in front")
taken = []; t._take = taken.append; m.game_front = lambda: (0, 0, 1920, 1080); a._on_key(K); until(a, lambda: taken, 5); check(taken == [(0, 0, 1920, 1080)], taken)
a.vars["temple_key"].set("F6"); t.key_changed(); check(a.temple_key == "" and "no key is set" in t.key_note.cget("text"), a.temple_key); a.vars["temple_key"].set("Off"); t.key_changed(); check(a.temple_key == "" and not t.key_note.winfo_ismapped(), "off")
del t._take; t._take(None); check(until(a, lambda: "couldn't be read" in words(), 5), words()[-200:])
shut = []; bits = bytes(b"".join(bytes((px[i + 2], px[i + 1], px[i], 0)) for i in range(0, len(px), 4))); t.raw = lambda box: bits; t.raw.close = lambda: shut.append(1); t._take((5, 7, 5 + w, 7 + h)); until(a, lambda: not t.busy, 60); check(t.page_now["taken"] == (5, 7, 5 + w, 7 + h), "where the picture was taken")
check(shut == [1], "the memory the picture was in is given back at once")
# a game in exclusive full screen gives a black picture: that is said, not "open the console"
t.raw = lambda box: b"\x00\x00\x00\xff" * 64000; t._take((0, 0, 320, 200)); check(until(a, lambda: "Windowed Fullscreen" in words(), 5) and not t.busy, words()[-300:])
t._ask("page"); until(a, lambda: not t.busy, 10); a.update(); check("Windowed Fullscreen" in words(), "the first press opens the page, and drawing it kept nothing of what was said"); do("undo"); check("Windowed Fullscreen" not in words(), "until the next step")
# the key shows this page, whatever was open; the second click of a double click takes nothing away
index = lambda name: next(i for i in range(a.tabs.index("end")) if a.tabs.tab(i, "text") == name)
a.tabs.select(index("Home")); a.update(); m.game_front = lambda: None; t.key_pressed(); a.update(); check(a.tabs.tab(a.tabs.select(), "text") == "Temple", a.tabs.tab(a.tabs.select(), "text"))
did = []; real_ask, t._ask = t._ask, lambda *x: did.append(x); t.busy = False; t.drawn = time.monotonic(); t._tap("remove:0"); check(not did, "right after it was drawn"); t.drawn -= 1; t._tap("remove:0"); check(did == [("act", "remove:0")], did)
t.busy = True; t._tap("remove:1"); t.act("undo"); check(len(did) == 1, "while it calculates"); t.busy = False; t._ask = real_ask
# a picture made to fill the memory: refused before it is opened. And what isn't a PNG
import struct, zlib
big = os.path.join(DIR, "big.png"); chunk = lambda kind, body: struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
open(big, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 20000, 20000, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"")) + chunk(b"IEND", b""))
t.read_file(big); check(until(a, lambda: "too large" in words(), 5) and not t.busy, words()[-200:])
open(big, "w").write("no picture"); t.read_file(big); check(until(a, lambda: "doesn't open as a picture" in words(), 5) and not t.busy, words()[-200:])
t._say_heard({"note": "-"}); t.read_file(os.path.join(DIR, "nowhere.png")); check(until(a, lambda: "doesn't open as a picture" in words(), 5) and not t.busy, words()[-200:])
check(not os.path.exists(m.ERROR_LOG), open(m.ERROR_LOG).read()[-900:] if os.path.exists(m.ERROR_LOG) else "")
a._close(); print(ok, "checks passed", flush=True); os._exit(0)
