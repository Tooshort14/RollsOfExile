# The Ready check: what stands in the way of a run, with a button that helps (a player's game ran as administrator, 26 Dec 2026). It never clicks.
# Run: python tests/smoke_ready.py
import os
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import poe2_ready as RD
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1

# ---- the logic
GOOD = dict(input_error="", game=True, missing=[], cells=1, taken=False, busy="", keys_known=True, read="Amulets (Rare)", language="", admin=False, dry=False)
def look(**kw): return RD.look({**GOOD, **kw})
def row(rows, kind): return next((r for r in rows if r.kind == kind), None)
r = look()
check([x.state for x in r] == ["ok"] * 6 and RD.headline(r) == ("Everything checked is fine", "ok"), [(x.kind, x.state) for x in r])
r = look(read="")
it = row(r, "item")
check(it.state == "bad" and "administrator" in it.detail and "position is right" in it.detail and it.action == "admin", it)
check(row(r, "language").state == "wait" and RD.headline(r) == ("1 thing to look at", "bad"), RD.headline(r))
it = row(look(read="", cells=3), "item"); check("empty" in it.detail and it.action == "admin", ("several cells: they can be empty", it))
it = row(look(read="", admin=True), "item"); check("administrator" not in it.detail and it.action == "", ("the app is one already", it))
r = look(read="", busy="Use Bound Skill 7 is on Control")
check("administrator" not in row(r, "item").detail and row(r, "item").action == "" and row(r, "keys").state == "bad" and "Use Bound Skill 7 is on Control" in row(r, "keys").detail, ("the known reason first", r))
check(row(look(taken=True), "keys").state == "warn", "another program has Ctrl+Alt+C: Ctrl+C is used")
check(row(look(keys_known=False), "keys").state == "wait", "no settings file: it doesn't say that the keys are free")
r = look(game=False, read=None)
check(row(r, "game").state == "bad" and row(r, "item").state == "wait" and RD.can_read({**GOOD, "game": False}) is False, "no game: nothing to read")
check(row(look(game=None), "game") is None, "where that can't be told: no line")
r = look(missing=["Chaos Orb", "Item"], read=None)
check(row(r, "positions").action == "wizard" and "Chaos Orb, Item" in row(r, "positions").title and not RD.can_read({**GOOD, "missing": ["Item"]}), r)
check(row(look(cells=0, read=None), "positions").state == "bad" and not RD.can_read({**GOOD, "cells": 0}), "no cells chosen")
r = look(read="", language="Thai")
check(row(r, "language").state == "bad" and "Thai" in row(r, "language").title and row(r, "item").state == "ok", ("copied, but no words for it", r))
check(row(look(read=RD.READING), "item").state == "wait" and RD.headline(look(read=RD.READING))[0] == "Checking...", "while it reads")
check(row(look(read=RD.ELSEWHERE), "item").state == "bad" and row(look(read=RD.ELSEWHERE), "item").action == "", "another window was in front")
r = look(dry=True)
check(row(r, "dry").state == "warn" and row(r, "dry").action == "dry" and RD.headline(r) == ("1 thing to look at", "warn"), r)
check("use your orbs" in row(look(), "dry").detail, "without a dry run it says that orbs are used")
r = look(input_error="No module named pynput")
check(r[0].kind == "app" and r[0].state == "bad" and not RD.can_read({**GOOD, "input_error": "x"}), r)
t = RD.as_text(look(read="", dry=True), "Rolls of Exile 9.9 (Full)", "Chaos spam", False)
check("Item can't be read" in t and "administrator: no" in t and "Chaos spam" in t and t.count("\n") == 6 and "`" not in t, t)

# ---- in the app
m.KY.copy_taken, m.KY.settings_file = lambda: False, lambda: "x"
m.KY.in_the_way = lambda shift, text=None: []
m.VO.game_there = lambda: True
a = m.App(); a.clog.enabled = False
a._sleep = lambda ms: None
class Now:
    def __init__(s, target=None, args=(), daemon=None): s.go = lambda: target(*args)
    def start(s): s.go()
    def is_alive(s): return False
m.threading.Thread = Now
a._countdown = lambda n, then, msg: then()
clicks = []
for f in ("click", "mouseDown", "mouseUp", "rightClick"): setattr(m.pyautogui, f, lambda *k, **kw: clicks.append(k))
ITEM = "Item Class: Amulets\nRarity: Rare\nGale Choker\nGold Amulet\n--------\nItem Level: 83\n--------\n+45 to maximum Life"
asked = []
def answers(*texts):
    left = list(texts); asked.clear()
    a._copy_at = lambda x, y, cfg, **k: (asked.append((x, y)), left.pop(0) if left else "")[1]
def drain():
    while not a.q.empty():
        x = a.q.get()
        if x[0] == "ready": a._ready_got(*x[1:])
def rows(): return {r.kind: r for r in a.ready.rows}
for k in ("orb_x", "orb_y", "item_x", "item_y"): a.vars[k].set(0)
a.targets = []                                                    # the check is about the setup, not about the goal
answers(ITEM); a.ready_check("chaos"); drain()
check(rows()["positions"].state == "bad" and not asked, ("no positions: the mouse stays where it is", rows()))
for k in ("orb_x", "orb_y", "item_x", "item_y"): a.vars[k].set(300)
m.app_is_admin = lambda: False
answers(ITEM); a.ready_check("chaos"); drain()
check(rows()["item"].state == "ok" and "Amulets" in rows()["item"].title and asked == [(300, 300)], (rows(), asked))
answers(""); a.ready.check(); drain()
check(rows()["item"].action == "admin", "Check again: now it can't be read")
def boom(*k, **kw): raise m._Elsewhere()
a._copy_at = boom; a.ready.check(); drain()
check("in front" in rows()["item"].title, rows()["item"])
def stop(*k, **kw): raise m._Stopped()
a._copy_at = stop; a.ready.check(); drain()
check(rows()["item"].state == "wait", "stopped with the stop key")
def odd(*k, **kw): raise ValueError("odd")
a._copy_at = odd; a.ready.check(); drain()
check(rows()["item"].state == "bad" and "odd" in rows()["item"].detail, rows()["item"])
a.vars["dry_run"].set(True); answers(ITEM); a.ready.check(); drain(); check("dry" in rows() and rows()["dry"].state == "warn", "dry run")
a.ready.act("dry"); check(a.vars["dry_run"].get() is False and rows()["dry"].state == "ok" and len(asked) == 1, "Turn off, without reading again")
# F8 while it counts down
a._ready_read, real = lambda kind, cells: None, a._ready_read
a.ready.check(); check(a.ready.busy, "it waits"); a._countdown_job = "x"; a._cancel_countdown(); check(not a.ready.busy and rows()["item"].state == "wait", "stopped in the countdown"); a._ready_read = real
# cells: the first ones can be empty
a._ta_cells_xy = lambda: [(0, i, 100 + i, 100) for i in range(9)]; a.vars["ta_mode"].set("inventory")
for c in ("x1", "y1"): a.vars[f"inventory_{c}"].set(100)
for c in ("x2", "y2"): a.vars[f"inventory_{c}"].set(700)
for k in ("ta_trans_x", "ta_trans_y", "ta_aug_x", "ta_aug_y"): a.vars[k].set(300)
answers("", "", ITEM); a.ready_check("ta"); drain()
check(rows()["item"].state == "ok" and len(asked) == 3, (rows()["item"], asked))
answers(); a.ready.check(); drain(); check(len(asked) == 3 and "empty" in rows()["item"].detail, "three cells, not all of them")
for kind in ("wr", "bn"):
    a.ready_check(kind); drain(); check("positions" in rows() and a.ready.kind == kind, kind)
a._running = lambda: True; answers(ITEM); was = a.ready; a.ready_check("chaos"); drain(); check(not asked, "not during a run"); del a._running
check(not clicks, ("it never clicks", clicks))
# offered after an error, on the four pages, and gone with the next status
for kind in ("chaos", "ta", "wr", "bn"):
    b = a._view(kind)["why_btn"]; shown = []
    b.grid = lambda *k, **kw: shown.append(True); b.grid_remove = lambda *k, **kw: shown.append(False)
    for label, color, there in (("ERROR", m.RED, True), ("NO ITEMS", m.RED, True), ("NO POSITIONS", m.RED, True), ("ABORTED", m.RED, False), ("MATCH FOUND", m.ACCENT, False), ("NO STATS", m.RED, False)):
        a._set_status(label, color, "x", kind=kind); check(shown[-1] is there, (kind, label, shown))
# start again as administrator: Windows asks the player; when he says no, the app stays
ran, closed = [], []
a._close = lambda: closed.append(1)
m.run_as_admin = lambda file, args, folder: ran.append((file, args)) or False
a.ready_check("chaos"); drain(); a.ready.act("admin")
check(len(ran) == 1 and not closed, "he said no")
m.run_as_admin = lambda file, args, folder: ran.append((file, args)) or True
a._running = lambda: True; a.ready.act("admin"); check(len(ran) == 1, "never during a run"); del a._running
a.ready.act("admin"); check(len(ran) == 2 and closed == [1] and ran[-1][1].endswith('poe2_roller.py"'), (ran, closed))
print(ok, "checks passed")
