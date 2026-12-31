# Which cells are empty, by the screen (poe2_look), with made-up pictures (paint_cells.py). A page's run is played here as poe2_roller.App._each_look does it: a cell with an item may never be
# passed over. The pages themselves are in smoke_tablets.py. Run: python tests/smoke_look.py
import os, random, sys, time
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."), os.path.dirname(os.path.abspath(__file__))]
import poe2_look as LO
from paint_cells import Panel

ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1

INV, STASH, QUAD = dict(x1=100, y1=400, size=70, cols=12, rows=5), dict(x1=58, y1=206, size=69.9, cols=12, rows=12), dict(x1=41, y1=189, size=34.96, cols=24, rows=24)
def spots(area, off=(0, 0)): return {(r, c): (round(area["x1"] + c * area["size"]) + off[0], round(area["y1"] + r * area["size"]) + off[1]) for r in range(area["rows"]) for c in range(area["cols"])}
def play(area, items, then=None, off=(0, 0), screen=None, empty_hands=False, **how):
    """One pass. items: {cell: how it's drawn}, then: what changes before the second picture. Returns (copies, the look, items that nobody read)."""
    panel, where = Panel(items=dict(items), **area, **how), spots(area, off)
    def grab(box):
        raw = panel.grab(box)
        if panel.grabs == 1 and then: then(panel)
        return raw
    look, copies, found = LO.Look(where, screen or (lambda: grab)), [], set()
    def copy(cell):
        there = not empty_hands and panel.items.get(panel.at(*where[cell])) is not None
        copies.append(cell); look.read(cell, there)
        if there: found.add(cell)
    for cell in where:
        if not look.passes(cell): copy(cell)
    while True:
        cells = look.more(bool(found))
        if not cells: break
        for cell in cells: copy(cell)
    for cell in look.rest(): copy(cell)
    look.close()
    return len(copies), look, [c for c in where if panel.items.get(panel.at(*where[c])) is not None and c not in found]
cells = lambda area, n: list(spots(area))[:n]
def some(area, n, how="item", seed=1): return {c: how for c in random.Random(seed).sample(list(spots(area)), n)}

# ---------------------------------------------------------------- it saves the copies of the empty cells, and misses nothing
for area, n, most in ((INV, 9, 17), (STASH, 60, 70), (QUAD, 100, 117)):
    for items in (dict.fromkeys(cells(area, n), "item"), some(area, n), some(area, n, "grey"), some(area, n, "red"), some(area, n, "fill")):
        got, look, lost = play(area, items); check(got <= most and not lost and not look.wrong and look.words(), (n, got, lost, look.words()))
got, look, lost = play(INV, {c: how for c, how in zip(some(INV, 30), ("item", "grey", "red", "fill", "item") * 6)}); check(got <= 40 and not lost, ("all kinds beside each other", got, lost))
# a full tab: not even one picture. A nearly full one isn't slower either
shots = []
got, look, lost = play(INV, dict.fromkeys(cells(INV, 60), "item"), screen=lambda: shots.append(1)); check((got, shots, lost) == (60, [], []), "full")
got, look, lost = play(INV, {c: "item" for c in cells(INV, 60) if c != (4, 5)}); check(got == 60 and not lost, got)
# any screen: size, brightness, a glow over everything (HDR), another color of the lines (a tab's own), positions that aren't quite the middle
for size in (26, 35, 47.3, 52.5, 70, 105): got, look, lost = play(dict(INV, size=size), some(INV, 12)); check(got <= 30 and not lost, ("size", size, got, lost))
for light in ((.25, 0), (.5, 0), (2, 0), (4, 0), (.6, 30), (.4, 60), (1, -4)):
    for kind in ("item", "grey", "fill"): got, look, lost = play(INV, some(INV, 12, kind), light=light); check(got <= 30 and not lost, ("light", light, kind, got, lost))
for line in ((30, 90, 60), (90, 30, 30), (20, 60, 140), (60, 60, 60)): got, look, lost = play(STASH, some(STASH, 30), line=line); check(got <= 45 and not lost, ("lines", line, got))
for off in ((3, 0), (0, -4), (5, 5), (-9, 6), (20, 20), (33, 0)): got, look, lost = play(INV, some(INV, 20), off=off); check(not lost, ("positions a little off", off, got, lost))
one = {c: s for c, s in spots(INV).items() if c[1] == 0}; check(LO.step(one) == (70, 70) and LO.step({(0, 0): (5, 5)}) is None and LO.step({(0, 0): (0, 0), (0, 1): (70, 0), (1, 0): (0, 20)}) is None, "one column, one cell, no squares")

# ---------------------------------------------------------------- when the look can't tell, every cell is read as before
every = lambda got, look, lost: got >= 60 and not lost
items = some(INV, 12)
for flat in ((0, 0, 0), (255, 255, 255), (40, 90, 20), (6, 6, 6)): check(every(*play(INV, items, flat=flat)), ("all one color", flat))
def broken(box): raise OSError("no")
for screen in (lambda: None, lambda: (lambda box: None), lambda: (lambda box: b"123"), lambda: broken, lambda: broken(0)): check(every(*play(INV, items, screen=screen)), "no picture")
check(every(*play(INV, items, light=(.02, 0))) and every(*play(INV, items, light=(0, 9))), "too dark to see the lines")
check(every(*play(INV, items, line=(6, 6, 6))), "no lines: not a grid of cells")
check(every(*play(INV, {})) and every(*play(INV, items, empty_hands=True)[:2], []), "nothing could be read at all: maybe the copy keys don't get through")
# items that look empty. All of them, or the first ones: the first one that is read gives it away
check(every(*play(INV, dict.fromkeys(items, "none"))), "all items look empty")
for c in cells(INV, 4): got, look, lost = play(INV, {**dict.fromkeys(cells(INV, 60)[12:20], "item"), c: "none"}); check(got == 60 and not lost and look.wrong, ("one of the first cells", c, got, lost))
# one that is nearly like an empty cell: the least alike are copied after all, and then all of them
for seed in range(20):
    where = random.Random(seed).choice(cells(INV, 60)[20:]); got, look, lost = play(INV, {**dict.fromkeys(cells(INV, 9), "item"), where: "faint"})
    check(got == 60 and not lost and look.wrong and "every cell was read" in look.words(), ("nearly empty", where, got, lost, look.words()))
# exactly like one: found when it is among those that are copied after all, or when one is read first. (In the game none was seen: every item has its cell filled.)
got, look, lost = play(INV, dict.fromkeys(cells(INV, 9), "item")); again = [c for c in look.passed if c in look.told]; check(3 <= len(again) <= 6 and got == 9 + 4 + len(again), (got, again))
for c in again: got, look, lost = play(INV, {**dict.fromkeys(cells(INV, 9), "item"), c: "none"}); check(got == 60 and not lost and look.wrong, ("a wrong guess", c, got, lost))
# a small bright thing without the blue behind it isn't an empty cell
for size in (70, 105):
    area = dict(INV, size=size); got, look, lost = play(area, {**dict.fromkeys(cells(area, 9), "item"), (3, 7): "tiny", (4, 1): "tiny"}); face = LO.Picture(spots(area), (size, size), Panel(**area, items={(3, 7): "tiny"}).grab).face
    check(not lost and not face((3, 7)).like(face((3, 6))) and face((3, 5)).like(face((3, 6))), ("tiny", size, got, lost))
# an item's box over some cells: at the first picture, at the second one, at both
box = (300, 340, 760, 560, "tip")
for first in (False, True):
    for last in (False, True):
        def tip(p, last=last): p.over = [box] if last else []
        for seed in range(6): got, look, lost = play(INV, some(INV, 14, seed=seed), over=[box] if first else [], then=tip); check(not lost, ("a box over some cells", first, last, got, lost))
got, look, lost = play(INV, dict.fromkeys(some(INV, 14), "fill"), over=[box]); check(not lost, "also over the blue of a big item alone")
got, look, lost = play(INV, items, over=[(300, 340, 760, 560, (30, 24, 18))]); check(not lost, "a window over some cells")
# before the second picture: the window moved, another tab, items that came late, somebody took the light away
def moved(p): p.shift = (20, 33)
def other(p): p.items.clear(); p.items.update(some(INV, 25, seed=9))
def dark(p): p.flat = (0, 0, 0)
for change in (moved, other):
    for seed in range(8):
        got, look, lost = play(INV, some(INV, 12, seed=seed), then=change); seen = {c for c in look.told}
        check(not [c for c in lost if c not in seen] and got > 25, ("what was passed over is read", change.__name__, got, lost))
got, look, lost = play(INV, items, then=dark); check(got == 60 and not lost, ("no second picture", got))
got, look, lost = play(INV, {(0, 0): "item"}, then=lambda p: p.items.update(some(INV, 20, seed=4))); check(not [c for c in lost if c not in look.told], "items that weren't on the screen yet")
# an answer that comes late: a cell gave nothing at first, and there is an item. Then nothing the look said counts
look = LO.Look(spots(INV), lambda: Panel(**INV, items=dict.fromkeys(cells(INV, 2), "item")).grab)
for c in cells(INV, 60):
    if not look.passes(c): look.read(c, c in cells(INV, 2))
for c in look.more(True): look.read(c, False)
check(look.more(True) == [] and not look.rest() and len(look.passed) > 40, look.passed); look.read((0, 5), True); check(look.wrong and len(look.rest()) > 40, "late")
# the other way round: a game that hangs loses answers. What gave nothing but doesn't look empty is copied again, also twice, and the look stays right
def lazy(lost, times, items=dict.fromkeys(cells(INV, 9), "item"), **how):
    """These cells give nothing the first `times` times they are copied. (copies, the look, items found)"""
    look, n, found = LO.Look(spots(INV), lambda: Panel(**INV, items=dict(items), **how).grab), [], set()
    def copy(c):
        n.append(c); there = c in items and not (c in lost and n.count(c) <= times); look.read(c, there); found.update({c} if there else ())
    for c in cells(INV, 60):
        if not look.passes(c): copy(c)
    while True:
        more = look.more(True)
        if not more: return n, look, found
        for c in more: copy(c)
for lost in ([(0, 1)], [(0, 0)], [(0, 3), (0, 4), (0, 5), (0, 6)]):
    for times in (1, 2): n, look, found = lazy(lost, times); check(len(found) == 9 and not look.wrong and len(look.passed) > 40 and len(n) <= 28, ("asked again", lost, times, len(found), len(n)))
n, look, found = lazy([], 0, over=[(300, 340, 1000, 760, (30, 24, 18))]); check(len(n) <= 60 + 12 and len(found) == 9, ("many that look odd: a window lies there, and nothing is asked again", len(n)))
# the page didn't copy a cell (the second half of a belt): that says nothing
look = LO.Look(spots(INV), lambda: None); check(not look.passes((0, 0)) and not look.told and look.more(True) == [] and look.words() == "", "nothing said")
check(LO.Look({}, lambda: None).more(True) == [] and LO.Look({(0, 0): (5, 5)}, lambda: None).size is None, "no cells, one cell")
# it is quick: the thinking for a whole quad tab
panel = Panel(**QUAD, items=some(QUAD, 100)); raw = {}
def kept(box): raw[box] = raw.get(box) or panel.grab(box); return raw[box]
kept(LO.Picture(spots(QUAD), LO.step(spots(QUAD)), lambda b: kept(b)).box); start = time.perf_counter(); play(QUAD, panel.items, screen=lambda: kept); check(time.perf_counter() - start < 3, time.perf_counter() - start)
print("OK:", ok, "checks")
