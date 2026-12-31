# The Tablets page and the Orb of Chance page with a stubbed window and a fake game: what the pages keep and show, and whole runs with the app's own clicks, copies and Shift.
# The rules themselves are tested in smoke_rounds.py. Run: python tests/smoke_tablets.py
import json, os, queue, random, re, sys, time
from collections import Counter
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import poe2_rounds as RO, poe2_tablets as TB, poe2_chance as CH, poe2_tools as TL, poe2_affixes as AX
body = open(os.path.join(os.path.dirname(__file__), "smoke_rounds.py"), encoding="utf-8").read()
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1
W.destroy = lambda s: None
m.KY.copy_taken, m.KY.settings_file = lambda: False, lambda: ""
a = m.App()
a.clog.enabled = False
now = {"t": 0.0}                                              # the app's waits don't take real time here
real_sleep = a._sleep
def nap(ms):
    if a.stop_event.is_set(): raise m._Stopped()
    now["t"] += ms
a._sleep = nap; a._clock = lambda: now["t"]
m.FM.screen = lambda: None                                    # never the real screen of the PC this runs on
m.time.sleep, old_sleep = (lambda s: None), m.time.sleep

rng = random.Random(3)
WT = a.mapmods["Tablet"]; ROWS = {t["id"]: t for f in WT.fams for t in f["tiers"]}; POOL = a.pool
start = body.index("ONE = "); exec(body[start:body.index("class Game:")])            # Tab and White, the items of the other test

class Screen:
    """The game at the end of the mouse and the keys. items: {spot: item}, own: {spot: the spot of its item} (a belt lies in two cells), stacks: {spot: [name, n]}."""
    def __init__(s, items, stacks, own=None, miss=(), hit=lambda n: False, passives=True):
        s.items, s.stacks, s.own, s.miss, s.hit, s.passives = items, {k: list(v) for k, v in stacks.items()}, own or {}, set(miss), hit, passives
        s.at, s.keys, s.held, s.lefts, s.rights, s.lifted, s.order, s.n, s.after = (0, 0), set(), None, 0, 0, [], [], 0, {}
    def click(s, b):
        shift, spot = "shift" in s.keys, s.own.get(s.at, s.at)
        if b == "right":
            s.rights += 1; st = s.stacks.get(s.at); s.held = s.at if st and st[1] > 0 and s.held is None else None
            return
        s.lefts += 1
        s.after.get(s.lefts, lambda: None)()
        if s.lefts in s.miss: return
        it = s.items.get(spot)
        if s.held is None:
            if it and not shift: s.lifted.append(spot); del s.items[spot]
            return
        name, kind = s.stacks[s.held][0], RO.KIND.get(s.stacks[s.held][0])
        if it is None: s.held = None; return
        can = {"trans": it.rarity == "Normal", "aug": it.rarity == "Magic" and len(getattr(it, "mods", "12")) == 1, "alch": it.rarity in ("Normal", "Magic") and s.passives, "regal": it.rarity == "Magic" and s.passives,
               "exalt": it.rarity == "Rare" and len(getattr(it, "mods", "1234")) < 4, "chance": it.rarity == "Normal"}.get(kind) and (kind == "chance") == isinstance(it, White)
        if can:
            s.order.append(kind); s.stacks[s.held][1] -= 1
            if kind == "chance":
                s.n += 1
                if s.hit(s.n): it.rarity, it.name = "Unique", "Mageblood"
                else: del s.items[spot]
            elif kind == "alch": it.rarity, it.mods = "Rare", []; [it.add(x) for x in ("prefix", "prefix", "suffix", "suffix")]
            else:
                it.rarity = {"trans": "Magic", "regal": "Rare"}.get(kind, it.rarity); most = 1 if it.rarity == "Magic" else 2
                it.add(rng.choice([x for x in ("prefix", "suffix") if it.sides().count(x) < most]))
        if not shift or s.stacks[s.held][1] <= 0: s.held = None
    def down(s, k):
        s.keys.add(k)
        if k == "c" and "ctrl" in s.keys:
            st, it = s.stacks.get(s.at), s.items.get(s.own.get(s.at, s.at))
            if st and st[1] > 0: clip["t"] = f"Item Class: Stackable Currency\nRarity: Currency\n{st[0]}\n--------\nStack Size: {st[1]}/20\n"
            elif it: clip["t"] = it.text()
    def up(s, k):
        if k == "shift" and k in s.keys: s.held = None
        s.keys.discard(k)
pg.moveTo = lambda x, y, **k: setattr(GAME, "at", (x, y)); pg.click = lambda button="left": GAME.click(button)
pg.keyDown, pg.keyUp = lambda k: GAME.down(k), lambda k: GAME.up(k); pg.position = lambda: GAME.at
class Now:
    """A thread that is over at once."""
    def __init__(s, target=None, args=(), daemon=None): s.go = lambda: target(*args)
    def start(s): s.go()
    def is_alive(s): return False
def heard():
    out = []
    while not a.q.empty(): out.append(a.q.get_nowait())
    return out
def press(kind, game, **more):
    """Start on a page. Returns (its last words, everything the run told the window)."""
    global GAME
    GAME = game; clip["t"] = ""; heard(); a.stop_event.clear(); a.pause_event.clear(); a.__dict__.pop("_plain_copy", None)
    m.threading.Thread, real = Now, m.threading.Thread
    a._countdown, old = (lambda n, then, msg: then()), a._countdown
    try:
        a.start(from_hotkey=True, kind=kind)
    finally:
        m.threading.Thread, a._countdown = real, old
    msgs = heard()
    check(not game.keys and game.held is None and not game.lifted, ("no key is down, nothing is on the mouse, every item is in its place", game.keys, game.held, game.lifted))
    end = [x for x in msgs if x[0] == f"{kind}_done"]
    return (end[-1][1:] if end else None), msgs
def grid(area, cells): return {(r, c): (x, y) for r, c, x, y in a._grid_xy(area, set(cells))}
for area, (x1, y1, x2, y2) in dict(inventory=(2000, 900, 2770, 1180), stash=(300, 200, 1070, 970), quad=(300, 200, 1220, 1120)).items():
    for k, v in zip(("x1", "y1", "x2", "y2"), (x1, y1, x2, y2)): a.vars[f"{area}_{k}"].set(v)
names = [p["text"] for p in a.tabs._pages]
check("Tablets" in names and "Orb of Chance" in names and not next(p for p in a.tabs._pages if p["text"] == "Tablets")["hidden"], names)
check(all(p in m.AUTO_PAGES and p in m.NAV_ICONS for p in ("Tablets", "Orb of Chance")) and "Orb of Chance" in m.SAFE_HIDDEN and "Tablets" not in m.SAFE_HIDDEN, "pages that click. Safe has a Tablets page of its own, without that")

# ---------------------------------------------------------------- Tablets: the marks
key = lambda words: next(f["key"] for f in WT.fams if words in f["text"])
gold, rares, omens, sooner = key("Gold found"), key("number of Rare Monsters"), key("to be Omens"), key("reappear")
a.vars["tb_type"].set("Ritual Tablet"); a._tb_fill()
a.tb_mark(gold, "want"); a.tb_mark(rares, "want"); a.tb_mark(omens, "keep")
check(json.loads(a.vars["tb_marks"].get()) == {gold: ["want", "me"], rares: ["want", "me"], omens: ["keep", "me"]}, a.vars["tb_marks"].get())
check(a._tb_marks() == json.loads(a.vars["tb_marks"].get()), "kept in the settings"); a.vars["tb_marks"].set("[broken"); check(a._tb_marks() == {}, "a broken setting is none")
a.vars["tb_marks"].set(json.dumps({gold: ["want", "me"], rares: ["want", "me"], omens: ["keep", "me"], "x": 5, "gone|affix|": ["want", "me"]})); check(set(a._tb_marks()) == {gold, rares, omens}, a._tb_marks())
# Start says what is missing, before anything moves
def refused(kind, words):
    end, msgs = press(kind, Screen({}, {})); said = a.said[-1] if a.__dict__.get("said") else ""
    check(end is None and not GAME.rights and words in said, (kind, words, said))
a.said = []; old_status = a._set_status; a._set_status = lambda label, color, detail="", kind=None: a.said.append(f"{label}: {detail}")
marks = a.vars["tb_marks"].get(); a.vars["tb_mode"].set("stash"); a.vars["tb_marks"].set("{}"); refused("tb", "affix"); a.vars["tb_marks"].set(marks)
a.tbo_cells["inventory"] = set(); refused("tb", "Find my orbs")
a.cho_cells["inventory"] = set(); refused("ch", "Find my orbs")

# ---------------------------------------------------------------- Find my orbs
def orbs(**k):
    """{cell: [name, n]} in the inventory, from the bottom left on."""
    rows = [(kind, n) for kind, ns in k.items() for n in (ns if isinstance(ns, (list, tuple)) else [ns])]
    return {(4 - i // 12, i % 12): [RO.ORBS[kind], n] for i, (kind, n) in enumerate(rows)}
def stacks(cells):
    at = grid("inventory", cells); return {at[c]: v for c, v in cells.items()}
mine = orbs(trans=[40, 12], aug=30, regal=20, exalt=5, alch=[20, 20], chance=[10, 10, 3]); game = Screen({}, stacks(mine))
def find(kind, game):
    global GAME
    GAME = game; heard(); m.threading.Thread, real = Now, m.threading.Thread; a._countdown, old = (lambda n, then, msg: then()), a._countdown
    try: a.find_orbs(kind)
    finally: m.threading.Thread, a._countdown = real, old
    for x in heard():
        if x[0] == "orbs_found": a._orbs_found(*x[1:])
        if x[0].endswith("_done"): find.said = x
find("tb", game); check(a.tbo_cells["inventory"] == {c for c, (n, _k) in mine.items() if RO.KIND[n] != "chance"} and not GAME.lefts and not GAME.rights, a.tbo_cells["inventory"])
check(all(x in a._orb_words("tb") for x in ("52 Orbs of Transmutation", "20 Regal Orbs", "40 Orbs of Alchemy")), a._orb_words("tb"))
find("ch", game); check(a.cho_cells["inventory"] == {c for c, (n, _k) in mine.items() if RO.KIND[n] == "chance"} and "23 Orbs of Chance" in a._orb_words("ch"), (a.cho_cells["inventory"], a._orb_words("ch")))

# ---------------------------------------------------------------- a run over a stash tab
a.vars["tb_regal"].set(True); a.vars["tb_exalt"].set(True); a.vars["tb_alch"].set("alch"); a.vars["tb_need"].set(1); a.vars["tb_need_rare"].set(1); a.vars["dry_run"].set(False)
mine = orbs(trans=[40, 40], aug=[30, 30], regal=[20, 20], exalt=[20, 20], alch=[20, 20, 20])
a.tbo_cells["inventory"] = set(mine); a.tb_cells["stash"] = {(r, c) for r in range(4) for c in range(12)}
def tab(n, make=Tab): return {spot: make() for spot in list(grid("stash", a.tb_cells["stash"]).values())[:n]}
game = Screen(tab(40), stacks(mine)); end, msgs = press("tb", game)
check(end[0] == "DONE" and all(t.rarity == "Rare" and len(t.mods) == 4 for t in game.items.values()), (end, game.order))
check("".join(k[0] for k in game.order[:80]) == "t" * 40 + "a" * 40 and game.rights <= 14, ("one kind after the other, one right-click for a stack", game.rights))
st = [x for x in msgs if x[0] == "tb_stats"][-1][1]; check(st["sell"] + st["bench"] == 40 and st["trans"] == 40, st)
check({x[1:4] for x in msgs if x[0] == "wcell_tb" and x[3] == "hit"} and any(x[0] == "tb_step" and "Augmentation: 40" in x[1] for x in msgs), "the grid and the status line follow")
game = Screen(tab(30), stacks(mine), miss={3, 4, 9, 31, 50, 77}); end, msgs = press("tb", game); check(all(len(t.mods) == 4 for t in game.items.values()), "missed clicks come again")
# Stop: Shift goes up, the orb is gone from the mouse, nothing more is used
game = Screen(tab(40), stacks(mine)); game.after = {25: a.stop_event.set}; end, msgs = press("tb", game); check(end[0] == "STOPPED" and "by you" in end[2] and len(game.order) <= 25, (end, len(game.order)))
# (found by the check before 0.31.0) the orbs nobody looked at any more are said, and the numbers on the page are "at least"
st = [x for x in msgs if x[0] == "tb_stats"][-1][1]; check(st["unread"] >= 1 and f"up to {st['unread']} more that nobody looked at" in end[2] and st["trans"] + st["unread"] >= len(game.order), (end, st, len(game.order)))
class Label:
    def config(s, **k): s.text = k.get("text")
def shown(kind, st):
    """What the four numbers at the top of a page say."""
    view, kept = a._view(kind), a.__dict__.get(f"{kind}_stats"); labels, real = [Label() for _ in range(4)], view["stats"]; view["stats"] = labels; setattr(a, f"{kind}_stats", st)
    try: getattr(a, f"_{kind}_update_stats")()
    finally: view["stats"] = real; setattr(a, f"{kind}_stats", kept)
    return [l.text for l in labels]
used = sum(st[k] for k in RO.TABLET); check(shown("tb", st)[2:] == [f"{used}+", "?"] and shown("tb", dict(st, unread=0, early=False))[2:] == [str(used), str(st["left"])], (shown("tb", st), st))
check(shown("tb", dict(st, unread=0, early=True)) == ["?", "?", str(used), "?"] and st["early"], ("how many are good is counted at the end: not known after Stop", shown("tb", dict(st, unread=0, early=True))))
check(shown("ch", dict(used=20, hits=1, gone=19, left=70, unread=10)) == ["20+", "1+", "19+", "?"] and shown("ch", dict(used=30, hits=1, gone=29, left=70, unread=0)) == ["30", "1", "29", "70"], "Orb of Chance too")
# a modifier without a price: that tablet gets no Alchemy, and the end says so
kept = a.vars["tb_marks"].get(); a.vars["tb_marks"].set(json.dumps({gold: ["want", "app"], rares: ["open", "app"]})); a.vars["tb_need"].set(2); a.vars["tb_regal"].set(False)
def pair(*keys): return Tab("Ritual Tablet", "Magic", [next(i for i, t in ROWS.items() if t in WT.by_key[k]["tiers"]) for k in keys])
at = list(grid("stash", a.tb_cells["stash"]).values()); game = Screen({at[0]: pair(rares, sooner), at[1]: pair(gold, omens)}, stacks(mine)); end, msgs = press("tb", game)
check(game.order == ["alch"] and game.items[at[0]].rarity == "Magic" and "no price yet" in end[2], (end, game.order))
a.vars["tb_marks"].set(kept); a.vars["tb_need"].set(1); a.vars["tb_regal"].set(True)
# a skill on Shift (the game's settings say so): a right-click for every orb, and the log says which key
m.KY.in_the_way, way = (lambda shift, text=None: [("Dodge/Sprint", "Shift")] if shift else []), m.KY.in_the_way
game = Screen(tab(12), stacks(mine)); end, msgs = press("tb", game); check(end[0] == "DONE" and game.rights >= len(game.order) and any("Dodge/Sprint is on Shift" in x for x in a.log_lines), (end, game.rights, len(game.order)))
a.vars["ch_mode"].set("stash"); a.ch_cells["stash"] = {(0, c) for c in range(12)}; a.cho_cells["inventory"] = {(4, 0)}
refused("ch", "Shift"); m.KY.in_the_way = way
# the orbs in the Currency tab, the tablets in the inventory
a.vars["tb_mode"].set("inventory"); a.vars["tb_orbs"].set("currency"); a.tb_cells["inventory"] = {(r, c) for r in range(5) for c in range(12)}
at = {k: (50 + 40 * i, 300) for i, k in enumerate(RO.TABLET)}
for k, (x, y) in at.items(): a.vars[f"tb_{k}_x"].set(x); a.vars[f"tb_{k}_y"].set(y)
game = Screen({s: Tab() for s in list(grid("inventory", a.tb_cells["inventory"]).values())[:20]}, {s: [RO.ORBS[k], 500] for k, s in at.items()}); end, msgs = press("tb", game)
check(end[0] == "DONE" and game.rights <= 6 and all(len(t.mods) == 4 for t in game.items.values()), (end, game.rights))
a.vars["tb_mode"].set("stash"); check(a._tb_orbs_in() == "inventory", "tablets in a stash tab: the Currency tab isn't open then")
a.vars["tb_orbs"].set("inventory")
a.vars["dry_run"].set(True); game = Screen(tab(9), stacks(mine)); end, msgs = press("tb", game); check(end[0] == "DRY RUN DONE" and not game.lefts and not game.rights, end); a.vars["dry_run"].set(False)
game = Screen({}, stacks(mine)); end, msgs = press("tb", game); check(end[0] in ("NO TABLETS", "NO ITEMS") and not game.rights, end)

# ---------------------------------------------------------------- Orb of Chance: read first, then Start again
mine = orbs(chance=[10] * 12); a.cho_cells["inventory"] = set(mine); a.vars["ch_mode"].set("quad"); a.vars["ch_size"].set("belts"); a.vars["ch_max"].set(100)
a.ch_cells["quad"] = {(r, c) for r in range(24) for c in range(24)}
def full(n, make=White):
    at = grid("quad", a.ch_cells["quad"]); items, own = {}, {}
    for i in range(n):
        r, c = i // 12, 2 * (i % 12); items[at[(r, c)]] = make(); own[at[(r, c + 1)]] = at[(r, c)]
    return items, own
a._ch_price_got = lambda: None                              # no trade site in this part
def show(msgs):
    """The page takes over what the run said."""
    for x in msgs:
        if x[0] == "ch_list": a._ch_show(*x[1:])
        if x[0] == "ch_unique": a._ch_unique(x[1])
        if x[0] == "ch_stats": a.ch_stats.update(x[1])
        if x[0] == "ch_done": a._ch_finished(*x[1:])
        if x[0] == "orbs_there": a._orbs_there(*x[1:])
items, own = full(110); game = Screen(items, stacks(mine), own, hit=lambda n: n in (20, 77)); end, msgs = press("ch", game); show(msgs)
check(not game.lefts and not game.rights and len(a.ch_items) == 110 and "Mageblood" in a._ch_becomes() and "Ingenuity" in a._ch_becomes(), ("the first Start only reads", end, a._ch_becomes()))
check(any("110" in x and "LIST READY" in x for x in a.said), a.said[-3:])
end, msgs = press("ch", game); show(msgs)
check(game.n == 100 and end[0] == "DONE" and "limit" in end[2] and a.ch_stats["hits"] == 2 and len(game.items) == 12, (end, game.n, len(game.items)))
check(a._orb_words("ch") == "20 Orbs of Chance" and a.cho_cells["inventory"] == set(mine), ("what is left of the orbs, and the ticks stay for the next ones", a._orb_words("ch")))
check(game.rights <= 14 and len(a.ch_got) == 1 and a.ch_got["Mageblood"]["n"] == 2 and not a.ch_items, (game.rights, a.ch_got, "a list is good for one run"))
# the list is old, or the page was changed: read again
items, own = full(20); game = Screen(items, stacks(mine), own); end, msgs = press("ch", game); show(msgs); check(len(a.ch_items) == 20, "read")
a.ch_read_at -= 1000; end, msgs = press("ch", game); show(msgs); check(not game.lefts and len(a.ch_items) == 20, "an old list isn't used: it reads again first")
a.vars["ch_size"].set("small"); a._ch_changed(); check(not a.ch_items, "another kind of item: no list any more"); a.vars["ch_size"].set("belts")
end, msgs = press("ch", game); show(msgs); game.after = {7: a.stop_event.set}; end, msgs = press("ch", game); show(msgs); check(end[0] == "STOPPED" and game.n <= 7, (end, game.n))
a._orbs_there("tb", {"trans": 40, "aug": 12, "regal": 3}); a._orbs_used("tb", {"trans": 9, "aug": 12, "regal": 2, "sell": 5}, "DONE"); check(a._orb_words("tb") == "31 Orbs of Transmutation  ·  1 Regal Orb", a._orb_words("tb"))
check(not a._orb_words("ch"), ("stopped in the middle: how many are left isn't known", a._orb_words("ch")))
a.vars["dry_run"].set(True); a._ch_changed(); end, msgs = press("ch", game); show(msgs); end, msgs = press("ch", game); check(end[0] == "DRY RUN DONE" and game.n <= 7 and not game.rights > 3, end); a.vars["dry_run"].set(False)
items, own = full(3, lambda: White(rarity="Rare", name="Doom Loop")); a._ch_changed(); end, msgs = press("ch", Screen(items, stacks(mine), own)); show(msgs); check(not a.ch_items and any("NOTHING FOR IT" in x for x in a.said[-3:]), a.said[-3:])
check(a._orb_grid("ch").selected("inventory") is a.cho_cells["inventory"], "the orbs' own grid")

# ---------------------------------------------------------------- empty cells: the look at the screen first (poe2_look). The rules are in smoke_look.py, here the pages use it
from paint_cells import Panel
class Drawn(Panel):
    """The tab as the fake game has it at this moment. odd: {spot: how it's drawn} of items that don't look like one."""
    def __init__(s, area, odd=None, **k):
        g = {c: tuple(p) for c, p in grid(area, {(r, c) for r in range(m.TA_GRIDS[area][1]) for c in range(m.TA_GRIDS[area][0])}).items()}; cols, rows = m.TA_GRIDS[area]
        super().__init__(*g[(0, 0)], (g[(0, cols - 1)][0] - g[(0, 0)][0]) / (cols - 1), cols, rows, **k); s.spots, s.odd = g, odd or {}
    def grab(s, box):
        s.items.clear(); now["t"] += 17
        s.items.update({c: s.odd.get(p, "item") for c, p in s.spots.items() if GAME.items.get(GAME.own.get(p, p)) or GAME.stacks.get(p, [0, 0])[1] > 0}); return super().grab(box)
def looks(panel):
    """Runs from here on see this tab. None: they see nothing, as before poe2_look."""
    m.FM.screen = lambda: panel and panel.grab
def timed(kind, area, make, odd=None, blind=False):
    """(seconds as the app counts them, copies, the panel, what press gave) of a run. make() -> the game."""
    global copies
    game, panel, copies, start = make(), Drawn(area, odd), 0, now["t"]; looks(None if blind else panel)
    end, msgs = press(kind, game); looks(None); return (now["t"] - start) / 1000, copies, panel, end, msgs, game
copies, send = 0, m.send_copy
def counted(*x, **k):
    global copies
    copies += 1; send(*x, **k)
m.send_copy = counted; about = lambda msgs, words: [x[1] for x in msgs if x[0] == "log" and words in x[1]]
# 9 tablets among 60 cells of the inventory, in the game 27 of 40 seconds for the empty ones (30 Dec 2026)
a.vars["tb_mode"].set("inventory"); a.vars["tb_orbs"].set("currency"); a.tb_cells["inventory"] = {(r, c) for r in range(5) for c in range(12)}; bag = list(grid("inventory", a.tb_cells["inventory"]).values())
currency = {(50 + 40 * i, 300): [RO.ORBS[k], 500] for i, k in enumerate(RO.TABLET)}
def nine(at=tuple(range(9))): return lambda: (rng.seed(4), Screen({bag[i]: Tab() for i in at}, currency))[1]
for at in (range(9), (0, 5, 13, 22, 30, 31, 44, 58, 59), range(51, 60), [12 * (i // 2) + 6 + i % 2 for i in range(9)]):
    before, n0, _p, _e, _m, _g = timed("tb", "inventory", nine(at), blind=True); after, n1, panel, end, msgs, game = timed("tb", "inventory", nine(at))
    check(end[0] == "DONE" and len(game.items) == 9 and all(len(t.mods) == 4 for t in game.items.values()) and panel.grabs == 2 and n1 < n0 - 35 and after < before - 14, ("quicker, and every tablet is done", list(at), before, after, n0, n1, end))
    check(len(about(msgs, "looked empty")) == 1 and [x for x in msgs if x[0] == "wcell_tb"] and {x[1:3] for x in msgs if x[0] == "wcell_tb" and x[3] == "empty"} == {(i // 12, i % 12) for i in range(60) if i not in at}, "the page shows them as empty, the log says it once")
full_bag = lambda: (rng.seed(4), Screen({s: Tab() for s in bag}, currency))[1]
before, n0, *_r = timed("tb", "inventory", full_bag, blind=True); after, n1, panel, end, msgs, game = timed("tb", "inventory", full_bag); check(abs(before - after) < .5 and n0 == n1 and not panel.grabs, ("a full one: not even a picture", before, after, panel.grabs))
# a tablet that looks empty: the first one that is found so, and the look is off for the whole run
for hidden in (bag[3], bag[20]):
    odd = {bag[i]: "none" for i in range(9)} if hidden == bag[3] else {hidden: "faint"}; at = range(9) if hidden == bag[3] else (0, 1, 2, 3, 20, 30, 40, 50)
    _t, n, panel, end, msgs, game = timed("tb", "inventory", nine(at), odd); check(end[0] == "DONE" and all(len(t.mods) == 4 for t in game.items.values()) and n > 60, ("none is missed", end, n, [len(t.mods) for t in game.items.values()]))
    check(panel.grabs <= 2 and (len(about(msgs, "every cell was read")) == 1 or hidden == bag[3]), ("off for this run", panel.grabs, about(msgs, "cell")))
# Pause while it reads: tablets he puts into cells that were passed over already are found
def put(): GAME.items.update({bag[i]: Tab() for i in (25, 38, 59)})
game = nine()(); panel = Drawn("inventory"); looks(panel); shown = panel.grab; panel.grab = lambda box: (shown(box), put() if panel.grabs == 1 else None)[0]; end, msgs = press("tb", game); looks(None)
check(end[0] == "DONE" and len(game.items) == 12 and all(len(t.mods) == 4 for t in game.items.values()), ("tablets that came after the first picture", end, len(game.items)))
# Orb of Chance: belts in a stash tab, then the orbs. Read afterwards: those that are gone aren't copied one by one, and every unique is counted
mine = orbs(chance=[10] * 12); a.cho_cells["inventory"] = set(mine); a.vars["ch_mode"].set("stash"); a.vars["ch_size"].set("belts"); a.vars["ch_max"].set(100); a.ch_cells["stash"] = {(r, c) for r in range(12) for c in range(12)}
def belts(hits):
    at = grid("stash", a.ch_cells["stash"]); here = [(i // 6, 2 * (i % 6)) for i in range(30)]
    return Screen({at[c]: White() for c in here}, stacks(mine), {at[(r, c + 1)]: at[(r, c)] for r, c in here}, hit=lambda n: n in hits)
for hits in ((), (1,), (30,), (7, 8, 19), range(1, 31, 2), range(1, 31)):
    spent = {}
    for blind in (True, False):
        a._ch_changed(); game = belts(hits); looks(None if blind else Drawn("stash")); copies, start = 0, now["t"]; end, msgs = press("ch", game); show(msgs); check(len(a.ch_items) == 30, ("all belts", hits, blind, len(a.ch_items)))
        end, msgs = press("ch", game); show(msgs); looks(None); spent[blind] = (now["t"] - start) / 1000
        check(end[0] == "DONE" and game.n == 30 and (a.ch_stats["hits"], a.ch_stats["gone"]) == (len(hits), 30 - len(hits)) and len(game.items) == len(hits), ("every unique is counted", hits, blind, end, a.ch_stats))
    check(spent[False] < spent[True] - (28 if len(hits) < 9 else 20), ("quicker", hits, spent))
# rings in a quad tab, and the search for the orbs
a.vars["ch_mode"].set("quad"); a.vars["ch_size"].set("small"); room = list(grid("quad", a.ch_cells["quad"]).values()); ring = lambda n: (lambda: Screen({s: White("Gold Ring", "Rings") for s in rng.sample(room, n)}, stacks(mine)))
rng.seed(8); a._ch_changed(); after, n1, panel, end, msgs, game = timed("ch", "quad", ring(100)); show(msgs); check(len(a.ch_items) == 100 and n1 < 260 and after < 80, ("100 rings among 576 cells", len(a.ch_items), n1, after))
game = Screen({}, stacks(orbs(chance=[10] * 9))); looks(Drawn("inventory")); copies = 0; find("ch", game); looks(None); check(len(a.cho_cells["inventory"]) == 9 and copies < 32 and "90 Orbs of Chance" in a._orb_words("ch"), ("Find my orbs", copies, a._orb_words("ch")))
# a game that hangs now and then answers late, and some answers get lost: without the look a few items are missed then (28 of 7,500 in 700 runs, 7 of 1,789 uniques). With it none is: a cell that
# gave nothing but doesn't look empty is asked again
class Hangs(Screen):
    """Answers come late in some moments: hangs [(from, to)] in ms from the start."""
    def __init__(s, *x, hangs=(), **k): super().__init__(*x, **k); s.hangs, s.zero, s.due = hangs, now["t"], []
    def down(s, k):
        old, clip["t"] = clip["t"], ""; super().down(k); said, clip["t"] = clip["t"], old
        if said: t = now["t"] - s.zero; s.due.append((now["t"] + max([z - t for a_, z in s.hangs if a_ <= t < z], default=0), said))
def late_nap(ms):
    nap(ms)
    for x in [x for x in getattr(GAME, "due", ()) if x[0] <= now["t"]]: GAME.due.remove(x); clip["t"] = x[1]
def slow_game(items, own=None):
    """The hands of a run in a game that hangs."""
    global GAME
    looks(Drawn("inventory")); GAME = Hangs(items, {}, own=own, hangs=hang); clip["t"] = ""; heard(); a.stop_event.clear(); cfg = dict(a._waits(), page="tb", held=True, gap=.2, looks=m._Looks()); return m._OrbHands(a, cfg)
a._sleep, cells, quiet = late_nap, {(i // 12, i % 12): bag[i] for i in range(60)}, lambda *x: None; Gold = lambda *x: White("Gold Ring", "Rings", *x)
for seed in list(range(20)) + [95, 134, 148, 171, 223, 279, 322]:
    rng.seed(seed); at, belts_at, uni = (rng.sample(x, rng.choice(n)) for x, n in ((sorted(cells), (3, 9, 20)), ([c for c in cells if c[1] % 2 == 0], (3, 9, 15)), (sorted(cells), (1, 3, 10))))
    hang = [(t, t + rng.randint(200, 1500)) for t in sorted(rng.randint(0, 20000) for _ in range(rng.choice((1, 2, 4))))]
    run = TB.Run(slow_game({cells[c]: Tab() for c in at}), WT, cells, {}, {}, dict(need=1, need_rare=1), quiet); run.scan(cells); check(set(run.things) == set(at), ("every tablet", seed, set(at) ^ set(run.things)))
    got = CH.Run(slow_game({cells[c]: White() for c in belts_at}, {cells[(r, c + 1)]: cells[(r, c)] for r, c in belts_at}), cells, {}, "belts", 100, quiet).read(); check(sorted(x.cells[0] for x in got) == sorted(belts_at), ("every belt once", seed))
    hands = slow_game({cells[c]: Gold("Unique", "Ventor's Gamble") for c in uni}); hands.cfg["looks"].read = True; run = CH.Run(hands, cells, {}, "small", 100, quiet)
    run._came_out([CH.Item([c], cells[c], Gold().text(), "Gold Ring") for c in cells]); check((run.stats["hits"], run.stats["gone"]) == (len(uni), 60 - len(uni)), ("every unique", seed, run.stats))
a._sleep = nap; looks(None); m.send_copy = send
a.vars["ch_size"].set("belts"); a.cho_cells["inventory"] = set(mine)

# ---------------------------------------------------------------- what can go wrong in the middle
class NoShift(Screen):
    """A PC where nothing is copied while Shift is down (a player's, 23 Dec 2026)."""
    def down(s, k):
        if k == "c" and "shift" in s.keys: return
        super().down(k)
a._set_status = lambda label, color, detail="", kind=None: a.said.append(f"{label}: {detail}")
tbs = orbs(trans=40, aug=30, regal=20, exalt=20, alch=20); a.tbo_cells["inventory"] = set(tbs); a.vars["tb_mode"].set("stash")
game = NoShift(tab(8), stacks(tbs)); end, msgs = press("tb", game); check(end[0] == "DONE" and all(len(t.mods) == 4 for t in game.items.values()) and game.rights >= len(game.order), ("a right-click for every orb instead", end, game.rights))
items, own = full(20); game = NoShift(items, stacks(mine), own); a._ch_changed(); end, msgs = press("ch", game); show(msgs); end, msgs = press("ch", game); show(msgs)
check(game.n == 0 and len(game.items) == 20 and "Shift" in end[2] and "No orb was used" in end[2], ("nothing is used without Shift", end, game.n))
class Closed(Screen):
    """The stash closes when Shift goes down: a skill on that key the settings file didn't tell of."""
    shut = False
    def down(s, k):
        s.shut |= k == "shift"
        if s.shut and k == "c": return
        super().down(k)
game = Closed(tab(8), stacks(tbs)); end, msgs = press("tb", game); check(end[0] == "SHIFT IN THE WAY" and not game.order, end)
game = Screen(tab(20), stacks(tbs)); front = a._other_window; a._other_window = lambda: game.lefts >= 9; end, msgs = press("tb", game)
a._other_window = front; check(end[0] == "STOPPED" and "Another window" in end[2] and game.lefts == 9, ("no click into another program", end, game.lefts))
check("If an orb hangs on your mouse now" in end[2], ("Shift went up in front of the other program: the orb may still be on the mouse", end))
# Pause: the orb is let go, and Resume goes on where the tablets are
game = Screen(tab(30), stacks(tbs)); seen = []
def wait(s):
    if a.pause_event.is_set() and s == 0.05: seen.append((set(GAME.keys), GAME.held)); a.pause_event.clear()
m.time.sleep = wait; game.after = {11: a.pause_event.set, 45: a.pause_event.set}; end, msgs = press("tb", game); m.time.sleep = lambda s: None
check(end[0] == "DONE" and len(seen) == 2 and all(k == set() and h is None for k, h in seen) and all(t.rarity in ("Magic", "Rare") for t in game.items.values()), (end, seen))
# the player taps Shift: the orb is gone from the mouse, and no click after it picks a tablet up (press looks at that)
game = Screen(tab(30), stacks(tbs)); game.after = {n: (lambda: GAME.up("shift")) for n in (6, 40, 71)}; end, msgs = press("tb", game); check(end[0] == "DONE" and game.order.count("trans") == 30, (end, game.order.count("trans")))
# a run stopped in the middle goes on at the next Start, with every tablet at the step it is on
game = Screen(tab(20), stacks(tbs)); game.after = {30: a.stop_event.set}; press("tb", game); before = len(game.order); game.after = {}; end, msgs = press("tb", game)
check(end[0] == "DONE" and all(len(t.mods) == 4 for t in game.items.values()) and game.order.count("trans") == 20, (before, game.order))
# the uniques' prices: one search for each name, and a missing or thin one is unknown
a.__dict__.pop("_ch_price_got"); asked = []
def worth(text, index, client, league, conv, like=True): asked.append(text); return {"floor": {"n": 9, "low": 2.0} if "Mageblood" in text else {"n": 1, "low": 90.0}}
m.MK.unique_value, real_worth = worth, m.MK.unique_value; a._market = lambda: (None, type("C", (), {"patient": lambda s, stop=None, room=0: s})()); a._conv_now = lambda: (lambda p: 1)
a.vars["chaos_per_div"].set("25"); a.vars["ex_per_chaos"].set("30"); a.vars["prices_when"].set(str(time.time())); a.vars["league"].set("Test"); a.vars["league_manual"].set(True)
a.ch_got = {}
for name in ("Mageblood", "Mageblood", "Waistgate"): x = CH.Item([(0, 0)], (0, 0), f"Rarity: Unique\n{name}", "Heavy Belt"); x.name = name; a._ch_unique(x)
m.threading.Thread, real = Now, m.threading.Thread; a._ch_price_got(); m.threading.Thread = real
for x in heard():
    if x[0] == "engine": x[1]()
check(len(asked) == 2 and a.ch_got["Mageblood"] == {"n": 2, "text": "Rarity: Unique\nMageblood", "price": "about 2 chaos asked, 9 sellers"} and a.ch_got["Waistgate"]["price"] == "price unknown", a.ch_got); m.MK.unique_value = real_worth
a.vars["orb_prices"].set(json.dumps({"orb of transmutation": 0.0001, "regal orb": 0.001})); check(a._orbs_cost({"trans": 100, "regal": 10, "exalt": 5, "alch": 0}) == "100 Transmutation, 10 Regal, 5 Exalted: about 20 ex (estimate)", a._orbs_cost({"trans": 100, "regal": 10, "exalt": 5, "alch": 0}))
check("price unknown" in a._orbs_cost({"alch": 3}) and a._orbs_cost({"alch": 0}) == "", "no price: unknown, not free")

# the Ready check knows both pages
a.vars["tb_mode"].set("stash"); check(a._ready_spots("tb")[0] == [] and len(a._ready_spots("tb")[1]) == 3 and a._ready_spots("ch")[0] == [], (a._ready_spots("tb"), a._ready_spots("ch")))
kept, a.cho_cells["inventory"] = a.cho_cells["inventory"], set(); check("Find my orbs" in a._ready_spots("ch")[0], a._ready_spots("ch")); a.cho_cells["inventory"] = kept
check(set(m.ReadyCheck.PAGES) >= {"tb", "ch"} and a._ready_facts("tb")[0]["cells"] == 3, "and has a window for them")

# ---------------------------------------------------------------- settings
a._set_status = old_status; a.vars["ch_max"].set(77); a.tbo_cells["inventory"] = {(4, 1)}; a._save_config(quiet=True); saved = json.load(open(m.CONFIG_FILE))
check(saved["ch_max"] == 77 and saved["tbo_cells_inventory"] == [[4, 1]] and "ch_cells_quad" in saved and saved["tb_type"] == "Ritual Tablet", "kept")
b = m.App(); check(b.tbo_cells["inventory"] == {(4, 1)} and b.cho_cells["inventory"] == a.cho_cells["inventory"] and b._tb_marks() == a._tb_marks() and b._num("ch_max") == 77, "and back at the next start")
json.dump(dict(saved, wr_table="Tablet"), open(m.CONFIG_FILE, "w")); b = m.App(); check(b.vars["wr_table"].get() == "Waystones", "the Waystone roller only rolls waystones now")
# files somebody damaged don't keep the window shut: settings nobody knows, prices that are no numbers
json.dump(dict(saved, tb_mode="nowhere", ch_mode="", wr_mode="x", ta_mode=5, tb_type="Old Tablet", tb_alch="?", tb_orbs="?", ch_size="?"), open(m.CONFIG_FILE, "w"))
open(a._tb_book_path(), "w").write('{"league": "Test", "affixes": {"' + omens + '": {"low": NaN, "n": 9, "at": -Infinity}, "' + gold + '": {"low": 1' + "0" * 400 + ', "n": 9, "at": 5}, "x": 3}, "plain": {"Ritual Tablet": {"low": "a", "n": null}}}')
b = m.App(); check([b.vars[k].get() for k in ("tb_mode", "ch_mode", "wr_mode", "ta_mode", "tb_type", "tb_alch", "tb_orbs", "ch_size")] == [m.DEFAULTS[k] for k in ("tb_mode", "ch_mode", "wr_mode", "ta_mode", "tb_type", "tb_alch", "tb_orbs", "ch_size")], "settings nobody knows")
check(b.tb_book["affixes"][omens]["low"] is None and b.tb_book["affixes"][gold]["low"] is None and b.tb_book["plain"]["Ritual Tablet"]["n"] == 0, b.tb_book); os.remove(a._tb_book_path())
for text in ("[]", "{", "[" * 100000): open(a._tb_book_path(), "w").write(text); check(TB.load_book(a._tb_book_path())["affixes"] == {}, text[:5])
os.remove(a._tb_book_path())

# ---------------------------------------------------------------- the prices, with a made-up trade site
SITE = [(f"explicit.{i}", t["text"].split(" / ")[0]) for i, t in enumerate(ROWS.values())] + [(TB.USES, "# uses remaining (Tablets)")]
IDX = m.TR.StatIndex({"entries": [{"id": i, "text": re.sub(r"\([-\d]+\)|\d+", "#", t), "type": i.split(".")[0]} for i, t in SITE]})
class Trade:
    def __init__(s, stop=None): s.asked, s.stop = [], stop
    def patient(s, stop=None, room=0): s.wanted, s.room = stop, room; return s
    def prices(s, q, league):
        s.asked.append(q)
        if s.stop and len(s.asked) == s.stop: a._tb_price_stop()
        text = json.dumps(q); omen = next(i for i, t in SITE if "to be Omens" in t); v = 40 if f'"{omen}"' in text else 2
        return 9, [{"amount": v + i / 10, "currency": "exalted"} for i in range(9)]
a.vars["chaos_per_div"].set("25"); a.vars["ex_per_chaos"].set("30"); a.vars["prices_when"].set(str(time.time())); a.vars["league"].set("Test"); a.vars["league_manual"].set(True)
def price(trade):
    a._market = lambda: (IDX, trade); a.book.refresh = lambda lg: None; a._conv_now = lambda: a._conv()
    m.threading.Thread, real = Now, m.threading.Thread
    try: a.tb_prices()
    finally: m.threading.Thread = real
    for x in heard():
        if x[0] == "engine": x[1]()
t = Trade(stop=5); price(t); check(len(t.asked) == 5 and t.room >= 6 and a.tb_pricing is None and len(a.tb_book["affixes"]) + len(a.tb_book["plain"]) in (4, 5), (len(t.asked), a.tb_book))
check(json.load(open(a._tb_book_path()))["league"] == "Test", "kept after every answer")
t = Trade(); price(t); check(len(t.asked) in (89, 90), ("goes on where it stopped", len(t.asked))); n = len(t.asked); price(t); check(len(t.asked) == n, "asked once a day at most")
check(a.tb_book["affixes"][omens]["low"] == 1.34 and a.tb_book["affixes"][omens]["n"] == 9, a.tb_book["affixes"][omens])
a.vars["tb_marks"].set(json.dumps({gold: ["want", "me"], omens: ["dead", "app"]})); a.vars["tb_limit"].set(1); a.tb_use_prices()
check(a._tb_marks()[omens] == ["keep", "app"] and a._tb_marks()[gold] == ["want", "me"] and set(a._tb_marks()) == set(WT.by_key), a._tb_marks())
for typed, limit in (("0.5", 0.5), ("1,5", 1.5), ("", 2.0), ("nan", 2.0), ("-3", 2.0), ("0", 2.0), ("4", 4.0)): a.vars["tb_limit"].set(typed); check(a._tb_limit() == limit, (typed, a._tb_limit()))
a.vars["tb_limit"].set("1.5"); a.tb_use_prices(); check(a._tb_marks()[omens][0] != "keep", "1.34 Chaos is under 1.5")
kept_at = a.tb_book["affixes"][omens]["at"]; a.tb_book["affixes"][omens]["at"] = time.time() - 5.2 * 86400; check(a._tb_price_of(omens) == ("~1.3 chaos (5 d)", "9"), a._tb_price_of(omens)); a.tb_book["affixes"][omens]["at"] = kept_at
line = a.tb_book["affixes"].pop(omens); a._tb_say = lambda words, *k: a.said.append(words); a.tb_use_prices(); check(a._tb_marks()[omens] == ["open", "app"] and "1 without a price yet" in a.said[-1] and "Alchemy" in a.said[-1], (a._tb_marks()[omens], a.said[-1]))
a.tb_book["affixes"][omens] = line; kept = a.vars["tb_marks"].get(); old = {part: {k: dict(r, at=time.time() - 4 * 86400) for k, r in a.tb_book[part].items()} for part in ("affixes", "plain")}
real_book, a.tb_book = a.tb_book, dict(a.tb_book, **old); a.tb_use_prices(); check("last three days" in a.said[-1] and a.vars["tb_marks"].get() == kept, ("prices from four days ago mark nothing", a.said[-1])); a.tb_book = real_book; a.__dict__.pop("_tb_say")
a.vars["league"].set("Other"); check(a._tb_price_of(omens) == ("", ""), ("prices of another league aren't shown", a._tb_price_of(omens))); a.vars["league"].set("Test")
check(a._tb_price_of(omens)[0] == "~1.3 chaos" and a._tb_price_of(omens)[1] == "9", a._tb_price_of(omens))
a.tb_book["affixes"][omens].update(n=1); check(a._tb_price_of(omens) == ("unknown", "1"), "one seller isn't a market price")
m.time.sleep = old_sleep

# ---------------------------------------------------------------- both pages in a real window, and the Safe edition's
import subprocess, tempfile
TESTS = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, TESTS)
import own_screen
screen = own_screen.before("1400x1400")
try:
    real_tk = subprocess.run([sys.executable, "-c", "import tkinter"], capture_output=True).returncode == 0
except OSError:
    real_tk = False
if screen is None or not real_tk:
    print("no screen here for the window")
else:
    for test, text in (("window_tablets.py", "1"), ("window_tablets_safe.py", "1"), ("window_tablets_safe.py", "1.5")):          # Safe's page also where Windows shows text larger
        env = dict({k: v for k, v in os.environ.items() if k != "POE2ROLLER_EDITION"}, TEXT_SIZE=text)
        r = subprocess.run(screen + [sys.executable, os.path.join(TESTS, test), tempfile.mkdtemp()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400, env=env)
        check(r.returncode == 0 and "OK:" in r.stdout, r.stdout[-1500:] + r.stderr[-1500:]); print(r.stdout.strip())
print(f"OK: {ok} checks")
