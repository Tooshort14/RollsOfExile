# Waystone roller: Orb of Alchemy, Exalted Orbs up to 6 modifiers, a Vaal Orb (asked for by a player, 1 Jan 2027). No Chaos Orbs any more: the owner,
# "nobody rolls maps with chaos orbs".
# The fake game is the one of smoke_waits.py, with a whole stash tab of waystones. Run: python tests/smoke_waystones.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_waits = open(os.path.join(HERE, "smoke_waits.py"), encoding="utf-8").read()
exec(_waits[:_waits.index("\nCORNER = False")]); CORNER = False

ALCH, EX, VAAL = (80, 20), (90, 20), (110, 20)
W = a.mapmods["Waystones"]
COLD_GROUND = "Area has patches of Chilled Ground"
SIX = [RES, LIFE, FIRE, COLD, "Area has patches of Shocked Ground", "Area has patches of Ignited Ground"]
key = lambda line: next(iter(W.read("Rarity: Rare\n" + line)["have"]))
check(len({key(x) for x in SIX + [COLD_GROUND]}) == 7, "seven different mods the app knows")
class Way:
    """One waystone. adds: what the orbs bring, in order. vaal: (tiers up or down, its mods afterwards) or None for no change."""
    def __init__(s, rarity="Normal", mods=(), adds=SIX, vaal=None, tier=15, extra="", head=""):
        s.rarity, s.mods, s.adds, s.vaal, s.tier, s.extra, s.head, s.corrupted = rarity, list(mods), list(adds), vaal, tier, extra, head, False
    def take(s, orb):
        if s.corrupted or s.extra:
            return False
        if orb == "Orb of Alchemy" and s.rarity in ("Normal", "Magic"):
            s.rarity, s.mods, s.adds = "Rare", s.adds[:4], s.adds[4:]
        elif orb == "Exalted Orb" and s.rarity == "Rare" and len(s.mods) < 6:
            s.mods.append(s.adds.pop(0))
        elif orb == "Chaos Orb" and s.rarity == "Rare":
            s.mods = [COLD] + s.mods[1:]
        elif orb == "Vaal Orb":
            s.corrupted = True
            up, mods = s.vaal or (0, s.mods)
            s.tier, s.mods = s.tier + up, list(mods)
        else:
            return False
        return True
    def text(s):
        return (f"Item Class: Waystones\nRarity: {s.rarity}\n{s.head}Waystone (Tier {s.tier})\n--------\nWaystone Tier: {s.tier}\n--------\nItem Level: 79\n--------\n"
                + "".join(f'{{ Prefix Modifier "X" }}\n{l}\n' for l in s.mods) + (f"--------\n{s.extra}\n" if s.extra else "") + "--------\nCorrupted\n" * s.corrupted)
class Tab(Game):
    """A stash tab: {place: waystone}. The item is the one under the mouse."""
    def __init__(s, ways, *x, **k):
        super().__init__(None, *x, **k)
        s.ways, s.by = ways, []
        s.stacks.update({ALCH: ["Orb of Alchemy", 20], EX: ["Exalted Orb", 40], VAAL: ["Vaal Orb", 20]})
    item = property(lambda s: s.ways.get(s.at) or Hole(), lambda s, x: None)
    def use(s, at):
        place, orb = s.at, s.stacks[at][0]
        if super().use(at):
            s.by.append((place, orb)); return True
    def down(s, k):
        if k == "c" and s.at not in s.stacks and s.at not in s.ways:
            s.keys.add(k); s.c_down = s.ms; return                       # an empty cell copies nothing
        super().down(k)
class Hole:
    def take(s, orb): return False
    def text(s): return ""
def go(ways, deaf=(), stacks=None, then=None, names=None, **settings):
    """One run: (label, detail, log, numbers, {place: what the cell shows}). ways: one waystone, or a list of them for a stash tab."""
    global GAME
    many = isinstance(ways, list)
    GAME = Tab({(300 + 50 * i, 400): w for i, w in enumerate(ways)} if many else {STONE_AT: ways}, deaf, then=then)
    for at, name in (names or {}).items():
        GAME.stacks[at][:] = [name, 20]
    for at, n in (stacks or {}).items():
        GAME.stacks[at][1] = n
    a.vars["wr_mode"].set("stash" if many else "single")
    a.ta_cells["stash"] = a.wr_cells["stash"] = {(0, i) for i in range(len(ways) if many else 0)}
    for k, v in settings.items():
        a.vars[k].set(v)
    while not a.q.empty():
        a.q.get_nowait()
    a._wr_launch()
    out = []
    while not a.q.empty():
        out.append(a.q.get_nowait())
    done = next(x for x in out if x[0] == "wr_done")
    check(GAME.hand is None and not GAME.keys and not GAME.lifted and not GAME.stray, ("nothing left on the mouse", done))
    check("Chaos Orb" not in GAME.used, ("never a Chaos Orb", GAME.used))
    return done[1], done[3], [x[1] for x in out if x[0] == "log"], [x[1] for x in out if x[0] == "wr_stats"][-1], {x[2]: x[3] for x in out if x[0] == "wcell" and x[3] != "work"}
for k, (x, y) in dict(wr_alch=ALCH, wr_exalt=EX, wr_vaal=VAAL).items():
    a.vars[k + "_x"].set(x); a.vars[k + "_y"].set(y)
for k, x in dict(stash_x1=300, stash_y1=400, stash_x2=300 + 50 * 11, stash_y2=400 + 50 * 11).items():
    a.vars[k].set(x)
told = []; status_ = a._set_status
a._set_status = lambda *x, **k: (told.append(x), status_(*x, **k))[1]
def picks(want=(), avoid=(), **mins):
    a.rx_sel["Waystones"] = {**{key(x): "want" for x in want}, **{key(x): "avoid" for x in avoid}}
    for k in ("rarity", "pack", "waystones"):
        a.vars[f"rx_min_{k}"].set(mins.get(k, 0))

# ---- the ticks ----
check([m.DEFAULTS[f"wr_use_{k}"] for k in ("alch", "exalt", "vaal")] == [True, True, False], "nobody corrupts a tab with a Start he knows from before: the Vaal Orb is a tick of its own")
check(not any("chaos" in k for k in m.DEFAULTS if k.startswith("wr_")) and not any("Chaos" in x for x in str(a.WR_ORBS).split()), "no Chaos Orbs on this page")
a.vars["wr_goal"].set("stats"); a.rxg["wr"].mode_changed(); picks(); a.vars["wr_mode"].set("single")
def ticks(alch=True, exalt=True, vaal=True):
    for k, on in dict(alch=alch, exalt=exalt, vaal=vaal).items():
        a.vars[f"wr_use_{k}"].set(on)
    a._wr_mode_changed()
ticks(False, False, False); check(not a._wr_ready_check() and told[-1][0] == "NO ORBS", told[-1:])
ticks(); check(a._wr_used_orbs() == ["alch", "exalt", "vaal"] and a._wr_ready_check(), ("no mods picked: it starts all the same", told[-1:]))
for keys, words in ((("vaal",), "Set the Vaal position with Pick first, or take the tick off \"Vaal Orb at the end\"."), (("exalt", "vaal"), "or take their ticks off")):
    for k in keys: a.vars[f"wr_{k}_x"].set(0); a.vars[f"wr_{k}_y"].set(0)
    check(not a._wr_ready_check() and words in told[-1][2], told[-1:])
for k, (x, y) in dict(exalt=EX, vaal=VAAL).items(): a.vars[f"wr_{k}_x"].set(x); a.vars[f"wr_{k}_y"].set(y)
a.vars["wr_goal"].set("regex"); a.rxg["wr"].set_text("")
check(a._wr_ready_check(), ("My regex without a regex is no goal either", told[-1:]))
a.rxg["wr"].set_text('"!'); check(not a._wr_ready_check(), ("a broken one is", told[-1:])); a.rxg["wr"].set_text("")
a.vars["wr_goal"].set("stats"); a.rxg["wr"].mode_changed()

# ---- one waystone, no mods picked ----
FULL = ["Orb of Alchemy", "Exalted Orb", "Exalted Orb", "Vaal Orb"]
for rarity, mods in (("Normal", ()), ("Magic", [RES]), ("Magic", [RES, LIFE])):
    end, text, log, st, _c = go(Way(rarity, mods))
    check((end, GAME.used, st["alch"], st["exalt"], st["vaal"], st["good"]) == ("DONE", FULL, 1, 2, 1, 1), (rarity, end, text, GAME.used, st))
    check("1 Alchemy" in text and "2 Exalted" in text and "1 Vaal" in text, text)
for have, orbs in ((3, 3), (4, 2), (5, 1), (6, 0)):
    end, text, log, st, _c = go(Way("Rare", SIX[:have], SIX[have:]))
    check((end, GAME.used) == ("DONE", ["Exalted Orb"] * orbs + ["Vaal Orb"]), (have, end, text, GAME.used))
end, text, log, st, _c = go(Way(), wr_use_alch=False)
check((end, GAME.used) == ("SKIPPED", []) and "Alchemy normal and magic ones first" in text, (end, text))
# without the Vaal Orb, or without the Exalted Orbs
for alch, exalt, vaal, used in ((True, True, False, FULL[:3]), (True, False, True, FULL[:1] + FULL[3:]), (True, False, False, FULL[:1])):
    ticks(alch, exalt, vaal)
    end, text, log, st, _c = go(Way())
    check((end, GAME.used, st["good"], st["had"]) == ("DONE", used, 1, 0) and ("1 waystone corrupted" if vaal else "1 waystone ready") in text, (used, end, text, GAME.used, st))
ticks(vaal=False)
end, text, log, st, _c = go(Way("Rare", SIX))
check((end, GAME.used, st["good"], st["had"]) == ("DONE", [], 1, 1) and "Nothing was used" in text, ("it was ready before", text, st))
ticks()

# ---- these are left alone ----
for way, why in ((Way("Rare", SIX, extra="Unidentified"), "not identified"), (Way("Unique", SIX[:2], head="Odd Isle\n"), "unique")):
    end, text, log, st, _c = go(way)
    check((end, GAME.used, GAME.lefts) == ("SKIPPED", [], 0) and why in text, (why, end, text, GAME.used))
gone = Way("Rare", SIX); gone.corrupted = True
end, text, log, st, _c = go(gone)
check((end, GAME.used) == ("SKIPPED", []) and "corrupted" in text, (end, text))

# ---- a mod to avoid: nothing more is spent, and it stays uncorrupted ----
picks(avoid=[COLD_GROUND])
for adds, used in (([RES, COLD_GROUND, FIRE, COLD, LIFE], FULL[:1]), (SIX[:4] + [COLD_GROUND, LIFE], FULL[:2]), (SIX[:5] + [COLD_GROUND], FULL[:3]), (SIX, FULL)):
    end, text, log, st, _c = go(Way(adds=adds))
    check(GAME.used == used and (end == "DONE") == (used == FULL), (adds, end, text, GAME.used))
    check(used == FULL or "Chilled Ground" in text and "uncorrupted" in text and st["vaal"] == st["good"] == 0, ("says which one, and that it can still be used", text, st))
end, text, log, st, _c = go(Way("Rare", [COLD_GROUND] + SIX[:3], SIX[3:]))
check(GAME.used == [], ("it had the mod already: not one orb", text, GAME.used))
end, text, log, st, _c = go(Way("Magic", [COLD_GROUND]))
check(GAME.used == FULL, ("the Alchemy takes a magic one's mods off", text, GAME.used))

# ---- a goal: only what reaches it gets the Vaal Orb, and it is looked at with all 6 mods ----
picks(want=[SIX[5]])
end, text, log, st, _c = go(Way())
check((end, GAME.used) == ("DONE", FULL), ("the last Exalted Orb brings it", end, text, GAME.used))
end, text, log, st, _c = go(Way(adds=SIX[:5] + [COLD_GROUND]))
check(GAME.used == FULL[:3] and st["vaal"] == 0 and "goal" in text, (end, text, GAME.used))
picks(want=[RES])
end, text, log, st, _c = go(Way())
check(GAME.used == FULL, ("the goal is there after the Alchemy: filled up all the same", GAME.used))
have = W.read("Rarity: Rare\n" + "\n".join(SIX))["totals"]["rarity"]
for least, used in ((have, FULL), (have + 1, FULL[:3])):
    picks(rarity=least)
    end, text, log, st, _c = go(Way())
    check(GAME.used == used, ("Item Rarity of at least", least, have, text, GAME.used))

# ---- after the Vaal Orb it is read again ----
picks(avoid=[COLD_GROUND])
for vaal, good, words in ((None, 1, ""), ((1, SIX[::-1]), 1, "Tier 16"), ((-1, SIX[::-1]), 1, "Tier 14"), ((0, SIX + [COLD_GROUND]), 0, "Chilled Ground")):
    end, text, log, st, _c = go(Way(vaal=vaal))
    check((end, GAME.used, st["vaal"], st["good"]) == ("DONE", FULL, 1, good) and words in text, (vaal, end, text, st))

# ---- a whole stash tab ----
picks(avoid=[COLD_GROUND])
done = Way("Rare", SIX); done.corrupted = True
ways = [Way(), Way("Magic", [LIFE], vaal=(1, SIX)), Way(adds=[COLD_GROUND] + SIX), done, Way("Rare", SIX), Way(vaal=(0, [COLD_GROUND] * 1 + SIX)), Way(vaal=(-1, SIX))]
end, text, log, st, cells = go(ways)
check(cells == {0: "hit", 1: "hit", 2: "miss", 3: "skip", 4: "hit", 5: "miss", 6: "hit"}, cells)
check((st["items"], st["good"], st["vaal"], st["alch"], st["exalt"], st["up"], st["down"], st["left"], st["spoiled"]) == (6, 4, 5, 5, 8, 1, 1, 1, 1), st)
check(end == "DONE" and "5 waystones corrupted" in text and "1 went up a tier" in text and "1 went down" in text and "1 stays uncorrupted" in text
      and "5 Alchemy, 8 Exalted, 5 Vaal" in text, text)
check(not ways[2].corrupted and sum("Skipping: corrupted" in x for x in log) == 1, log)
end, text, log, st, cells = go([Way(), Way(), Way()], wr_on_hit="Stop")
check((GAME.used, st["items"]) == (FULL, 1), ("stops after the first one", GAME.used, text)); a.vars["wr_on_hit"].set("Keep going")

ticks(vaal=False)
end, text, log, st, cells = go([Way(), Way(adds=[COLD_GROUND] + SIX), Way("Rare", SIX)])
check(cells == {0: "hit", 1: "miss", 2: "hit"} and "2 waystones ready" in text and "1 left: a mod you avoid" in text and "2 Alchemy, 2 Exalted" in text and "Vaal" not in text, (cells, text))
ticks()

# ---- another orb at an orb's place (the inventory has shifted): it is never used. Vaal Orbs where the Alchemy should be corrupted ten of ten, and the page called them "Used: 10 Alchemy"
real_go = dict(alch=ALCH, exalt=EX, vaal=VAAL)
for at, wrong in ((ALCH, "Vaal Orb"), (EX, "Chaos Orb"), (EX, "Vaal Orb"), (EX, "Perfect Exalted Orb"), (VAAL, "Exalted Orb")):
    wp = Way(); end, text, log, st, _c = go(wp, names={at: wrong}); check(GAME.stacks[at] == [wrong, 20] and end == "STOPPED" and text.startswith(f"{wrong} lies at the") and any(wrong in str(l) for l in log), (wrong, end, text, GAME.used, log[-3:]))
# ---- missed clicks, empty stacks ----
picks()
for deaf in ({1}, {2, 3}, {4}, {1, 3, 5, 7}):
    end, text, log, st, _c = go(Way(), deaf=deaf)
    check((end, GAME.used, st["vaal"]) == ("DONE", FULL, 1), ("a missed click is made again, and counts once", deaf, end, text, GAME.used))
for at, name, used in ((ALCH, "Orbs of Alchemy", []), (EX, "Exalted Orbs", FULL[:1]), (VAAL, "Vaal Orbs", FULL[:3])):
    end, text, log, st, _c = go(Way(), stacks={at: 0})
    check((end, GAME.used) == ("STOPPED", used) and f"Out of {name}" in text, (name, end, text, GAME.used))

# ---- My regex: what it keeps out stops a waystone, the rest is looked at with all 6 mods ----
a.vars["wr_goal"].set("regex"); a.rxg["wr"].mode_changed(); a.rxg["wr"].set_text('"!chilled ground"')
for adds, used in (([COLD_GROUND] + SIX, FULL[:1]), (SIX, FULL)):
    end, text, log, st, _c = go(Way(adds=adds)); check(GAME.used == used, (adds, text, GAME.used))
a.rxg["wr"].set_text('"extra cold"')
for adds, used in ((SIX[:3] + SIX[4:] + [COLD_GROUND], FULL[:3]), (SIX, FULL)):
    end, text, log, st, _c = go(Way(adds=adds)); check(GAME.used == used, (adds, text, GAME.used))
a.rx_sel["Waystones"] = {key(RES): "avoid"}; a.rxg["wr"].set_text("")
end, text, log, st, _c = go(Way()); check(GAME.used == FULL, ("My regex is empty: the picked mods of the other choice don't count", text, GAME.used))
a.vars["wr_goal"].set("stats"); a.rxg["wr"].mode_changed(); picks()

# ---- dry run: nothing is clicked ----
end, text, log, st, _c = go(Way(), dry_run=True)
check((end, GAME.used, GAME.lefts, GAME.takes) == ("DRY RUN DONE", [], 0, 0), (end, text, GAME.used)); a.vars["dry_run"].set(False)

# ---- the page says what it will do ----
picks(); a._wr_mode_changed()
said = a.wr_goal_lbl.config.call_args.kwargs["text"] if hasattr(a.wr_goal_lbl.config, "call_args") else a.wr_goal_lbl.cget("text")
check("every waystone" in said.lower(), said)
a.vars["orb_prices"].set(json.dumps({"orb of alchemy": .001, "exalted orb": .004, "vaal orb": .012}))
for when, note in (("0", ", old prices"), (str(m.time.time()), "")):
    a.vars["prices_when"].set(when); a.vars["price_times"].set("{}")
    check(a._wr_cost() == f"About 5.2 Exalted for a normal or magic one (estimate{note}): 1 Alchemy, 2 Exalted and 1 Vaal.", a._wr_cost())
for alch, exalt, vaal, words in ((True, True, False, "About 2.2 Exalted for a normal or magic one (estimate): 1 Alchemy and 2 Exalted."), (False, True, True, "About 5.0 Exalted for a rare one with 4 modifiers (estimate): 2 Exalted and 1 Vaal."),
                                 (True, False, False, "About 0.2 Exalted for a normal or magic one (estimate): 1 Alchemy."), (False, False, False, "Tick at least one orb.")):
    ticks(alch, exalt, vaal); check(a._wr_cost() == words, (words, a._wr_cost()))
ticks()
a.vars["orb_prices"].set(json.dumps({"exalted orb": .004, "vaal orb": .012}))
check("price unknown" in a._wr_cost() and "About" not in a._wr_cost(), a._wr_cost())

# ---- what are they worth? Only reading, no click, no orb and no goal needed ----
WP, TR = m.WP, m.TR
class Rated(Way):
    """A waystone with totals at the top, as the game writes them."""
    def __init__(s, *x, eff=0, drop=0, **k): super().__init__(*x, **k); s.eff, s.drop = eff, drop
    def text(s): return super().text().replace(f"Waystone Tier: {s.tier}\n", f"Waystone Tier: {s.tier}\nMonster Effectiveness: +{s.eff}% (augmented)\nWaystone Drop Chance: +{s.drop}% (augmented)\n")
class Shop:
    """The trade site, with the prices of 1 Jan 2027."""
    def __init__(s): s.got, s.waits = [], False
    def patient(s, stop=None): s.waits = True; return s
    def prices(s, q, league, n):
        f = q["query"]["filters"]["map_filters"]["filters"]; s.got.append((league, {k: v["min"] for k, v in f.items()}))
        least = lambda k: f.get(k, {}).get("min", 0)
        c = 40 if least("map_magic_monsters") >= 60 else 15 if least("map_magic_monsters") >= 50 else 3 if least("map_tier") > 15 else 1
        return 500, [{"amount": c, "currency": "chaos"}] * 9 + [{"amount": 1, "currency": "some-odd-coin"}]
a.vars["chaos_per_div"].set("18"); a.vars["ex_per_chaos"].set("25")
shop = Shop(); a._market = lambda: (None, shop); a._up_prices = lambda wanted: ("Test league", 18.0, 25.0, {}, ("",), "")
list_ = []; a.wr_worth_tree.insert = lambda *x, **k: list_.append(k["values"]); a.wr_worth_tree.get_children = lambda *x: []
line = []; a.wr_worth_lbl.config = lambda **k: line.append(k["text"])
def answers():
    """What the window does with the run's messages."""
    while not a.q.empty():
        x = a.q.get_nowait()
        if x[0] == "engine": x[1]()
def price(ways, **k):
    """The button, over a tab: (the list, the line in the card)."""
    global GAME
    GAME = Tab({(300 + 50 * i, 400): w for i, w in enumerate(ways)})
    a.vars["wr_mode"].set("stash"); a.wr_cells["stash"] = {(0, i) for i in range(len(ways))}; list_.clear(); line.clear(); shop.got.clear()
    real, a._countdown = a._countdown, lambda n, then, msg: then()
    first, a._game_first = a._game_first, lambda: None
    try:
        a._wr_worth()
        for _ in range(6): a._poll()
    finally: a._countdown, a._game_first = real, first
    return list(list_), line[-1]
a.after = lambda *x: None
for k in ("alch", "exalt", "vaal"): a.vars[f"wr_{k}_x"].set(0)                     # no orb is needed for it
gone = Rated("Rare", SIX, eff=63); gone.corrupted = True
tab = [Rated("Rare", SIX, eff=52, drop=90), Rated("Normal"), gone, Rated("Rare", SIX, drop=70, tier=16), Rated("Unique", SIX[:2], head="Odd Isle\n", eff=90), Rated("Rare", SIX, drop=80)]
got, said = price(tab)
check([x[:3] for x in got] == [("row 1, column 3", "2.2 div", 9), ("row 1, column 1", "15 chaos", 9), ("row 1, column 4", "3 chaos", 9)], (got, said))
check(got[0][3] == "63% Monster Effectiveness" and got[2][3] == "Tier 16" and "3 of 5 are worth selling" in said and "The other 2 aren't worth selling: any Tier 15 brings about 1 chaos" in said and "Estimates" in said, (got, said))
check(not GAME.used and not GAME.lefts and not GAME.rights and not GAME.takes, ("it only reads", GAME.used, GAME.lefts))
check(all(l == "Test league" for l, _f in shop.got) and len(shop.got) <= WP.ASKS and {"map_tier": 15, "map_magic_monsters": 60} in [f for _l, f in shop.got], shop.got)
check(a.wr_grid.state.get((0, 2)) == "sell" and a.wr_grid.state.get((0, 5)) != "sell", a.wr_grid.state)
check(shop.waits, "when the site's requests are used up, it waits and goes on by itself")
check(a._wr_look is False and a.wr_texts is None, "the next Start uses orbs again, and the next Price them reads again")
got, said = price([Rated("Rare", SIX, drop=60)]); check(got == [] and "This one doesn't bring twice what any Tier 15 does. Sellers ask about 1 chaos for any Tier 15" in said, said)
got, said = price([Way("Rare", SIX, extra="Unidentified")]); check("no waystone to price" in said and not shop.got, said)
def tired(*x): raise TR.RateLimited("too many requests: try again in 9 minutes")
shop.prices, real_ = tired, shop.prices; got, said = price(tab); check("The trade site is busy" in said and got == [], said); shop.prices = real_
# after a run with orbs the waystones are known: they can be priced without reading them again
for k, (x, y) in dict(alch=ALCH, exalt=EX, vaal=VAAL).items(): a.vars[f"wr_{k}_x"].set(x)
picks(); made = [Rated(eff=61), Rated("Rare", SIX, drop=40)]
GAME = Tab({(300, 400): made[0], (350, 400): made[1]}); a.wr_cells["stash"] = {(0, 0), (0, 1)}; a._wr_look = False; a._wr_launch(); [a._poll() for _ in range(6)]
check(set(a.wr_texts["texts"]) == {(0, 0), (0, 1)} and all("Corrupted" in t for t in a.wr_texts["texts"].values()) and "can be priced right away" in line[-1], ("as they are after the Vaal Orb", a.wr_texts, line[-1:]))
looks = GAME.c_down; list_.clear(); a._wr_worth(); [a._poll() for _ in range(6)]
check([x[:2] for x in list_] == [("row 1, column 1", "2.2 div")] and GAME.c_down == looks, ("not read a second time", list_))
a.wr_worth_tree.selection = lambda: ("0",); opened = []; a._open_url = opened.append; a._wr_worth_open()
check("map_magic_monsters" in opened[0] and "60" in opened[0] and "Test%20league" in opened[0], opened)
# what is unknown is said, and never called worth selling
def says(ways, ask): list_.clear(); line.clear(); a._wr_priced(dict(WP.work([WP.Way((0, i), 15, {**{k: 0 for k in WP.NAME}, **w}, False, "") for i, w in enumerate(ways)], ask), league="L", other="", when="12:00"), ""); return list(list_), line[-1]
got, said = says([{"effectiveness": 62}, {}], lambda need: {"price": 1.0, "n": 2, "total": 2}); check(got and got[0][1] == "unknown" and "none is marked as worth selling" in said and "are worth selling" not in said, (got, said))
got, said = says([{"effectiveness": 82}, {}, {}], lambda need: {"price": None, "n": 0, "total": 0} if need.get("effectiveness", 0) > 70 else {"price": 1.0, "n": 9, "total": 90})
check([x[1:4] for x in got] == [("unknown", "hardly any", "82% Monster Effectiveness")] and "None of these 3 is surely worth selling" in said and "1 has a total that hardly anybody sells" in said and "2 aren't worth selling: any Tier 15 brings about 1 chaos" in said, (got, said))
steep = lambda need: {"price": 1 + sum(v / 10 for k, v in need.items() if k != "tier"), "n": 9, "total": 90}
got, said = says([{k: 10 * ((i * n) % 9) for n, k in enumerate(WP.NAME, 1)} for i in range(60)], steep); check("can be worth more: there were no questions left for them" in said or "no question left for it" in said, said)

# ---- the card in the real window ----
import importlib.machinery, subprocess, sys, tempfile
m.time.sleep, m.threading.Thread = real_nap, real_thread
sys.path.insert(0, HERE)
import own_screen
screen = own_screen.before("1300x1000")
if not all(importlib.machinery.PathFinder.find_spec(n) for n in ("tkinter", "_tkinter")):     # the real one, not the stand-in above
    print("WINDOWS NOT TESTED HERE: this computer has no tkinter")      # the same words as NO_WINDOWS in run_all.py, which lists it
elif screen is not None:
    for size in ("1", "1.5"):                                           # Safe doesn't have the page
        r = subprocess.run(screen + [sys.executable, os.path.join(HERE, "window_waystones.py"), tempfile.mkdtemp()], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300, env=dict(os.environ, POE2ROLLER_EDITION="full", TEXT_SIZE=size))
        check(not r.returncode and "checks passed" in r.stdout, (size, (r.stdout + r.stderr)[-1500:]))
print(f"smoke_waystones: {ok} checks OK")
