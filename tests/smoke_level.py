# The item's own level (and its base): a stat that no orb can bring to this item gets no orb. T1 physical damage needs item level 82, T2 75, T1 attack speed 37;
# on a level 75 bow Chaos spam used every orb up to the player's maximum (found 25 Dec 2026; the owner's PoE1 app has had this since its 1.4.0).
# Chaos spam, Transmute & Augment (every base by itself), the route and the Waystone roller, with the fake game of smoke_waits.py. Run: python tests/smoke_level.py
import os
HERE = os.path.dirname(os.path.abspath(__file__))
_waits = open(os.path.join(HERE, "smoke_waits.py"), encoding="utf-8").read()
__file__ = os.path.join(HERE, "smoke_waits.py")
exec(_waits[:_waits.index("# ---- Chaos spam: the game misses one click")])          # the stubs, the app as `a`, Game, Bow, Stone, run()
a.clog.enabled = False

SPEED = AX.Target(a.affixes.family("Bows", "Suffix", "LocalIncreasedAttackSpeed"), ("T1",))
PHYS2 = AX.Target(phys.family, ("T1", "T2"))
THRUD = AX.Target(next(f for f in a.affixes.families("Bows") if f.rune), ("T1",))
MERCILESS = mod("Prefix", "Merciless", 1, "175(170-179)% increased Physical Damage")
TYRANNICAL = mod("Prefix", "Tyrannical", 2, "160(155-169)% increased Physical Damage")
ACCLAIM = mod("Suffix", "of Acclaim", 1, "18(17-19)% increased Attack Speed")
levels = {t: next(int(r["Item level"]) for r in f.rows((t,))) for f in (phys.family,) for t in ("T1", "T2")}
check(levels == {"T1": 82, "T2": 75} and SPEED.family.ilvl() == "37", ("what the game's files say", levels, SPEED.family.ilvl()))


class Low(Bow):
    """A bow of this item level (None: the text doesn't say). brings: {after so many orbs: its mods}; else two mods that nobody wants."""
    def __init__(s, level, brings=None, white=False, base="Warmonger Bow"):
        super().__init__(99, white); s.level, s.brings, s.base = level, brings or {}, base
    def text(s):
        two = [mod("Prefix", "Heavy", 6, f"{75 + s.n % 15}(75-89)% increased Physical Damage"), mod("Suffix", "of Skill", 7, f"{5 + s.n % 3}(5-7)% increased Attack Speed")]
        if s.rarity != "Rare":
            two = two[1:] * (s.n > 0) + two[:1] * (s.n > 1)
        return (f"Item Class: Bows\nRarity: {s.rarity}\n" + ("Doom Song\n" if s.rarity == "Rare" else "") + f"{s.base}\n--------\n"
                + (f"Item Level: {s.level}\n--------\n" if s.level else "") + "".join(s.brings.get(s.n, two)))


def wants(*targets, need=1, page="chaos"):
    setattr(a, "targets" if page == "chaos" else "ta_targets", list(targets))
    a.vars["need" if page == "chaos" else "ta_need"].set(str(need))


said = lambda log: [x for x in log if "can't come" in x.lower()]
# ---- held against the real items of tests/real_items.txt: nothing that is on one of them may be called impossible there ----
import re
seen = 0
for t in re.split(r"\n(?====|Item Class:)", open(os.path.join(HERE, "real_items.txt"), encoding="utf-8").read()):
    t = t[max(0, t.find("Item Class:")):]; info = AX.parse_item(t); cls = info["item_class"]
    if cls in a.mapmods:
        have = a.mapmods[cls].read(t)["have"]; seen += len(have)
        check(not a._map_cant_come(cls, have, t), ("a real waystone or tablet", t[:80], [x.words for x in a._map_cant_come(cls, have, t).values()]))
    elif cls in a.affixes.classes and info["rarity"] in ("Rare", "Magic"):
        have = a._check([AX.Target(f, tiers) for f in a.affixes.families(cls) for tiers in (("T1",), ("T1", "T2"))], t)[1]; seen += len(have)
        wrong = [x.words for x in a._cant_come(have, t).values() if not x.line] if have else []       # line: its own fractured mod, which the app counts before it asks
        check(not wrong, ("a real item", t[:80], wrong))
check(seen > 100, seen)

# ---- Chaos spam: not one orb when the goal is out of reach, and the text says which level it needs ----
a.vars["keep_orb"].set(False); a.vars["max_chaos"].set(9)
a._rare_goal = lambda *x: None                                         # the question before a very long run has a test of its own: smoke_longrun.py
for level, targets, need in ((75, [phys], 1), (81, [phys], 1), (74, [PHYS2], 1), (75, [phys, SPEED], 2), (30, [phys, SPEED], 1)):
    wants(*targets, need=need)
    end, text, log, used = run(a._launch, Game(Low(level)))
    check((end, used, GAME.used, GAME.lefts, GAME.takes) == ("LEVEL TOO LOW", None, [], 0, 0), ("stops before the first orb", level, need, end, text, GAME.used))
    check(f"level {level}" in text and str(75 if level == 74 else 82) in text and "increased Physical Damage" in text and "Nothing was used" in text, ("which level it needs", text))
    check(("allow T2" in text) == (level != 74), ("where T2 could come, it says so", level, text))
for level, targets, brings, orbs, base in ((82, [phys], {4: [MERCILESS]}, 4, "Warmonger Bow"), (75, [PHYS2], {3: [TYRANNICAL]}, 3, "Warmonger Bow"), (75, [phys, SPEED], {5: [ACCLAIM]}, 5, "Warmonger Bow"),
                                           (None, [phys], {}, 9, "Warmonger Bow"), (75, [phys], {}, 9, "A Bow of the Next League")):
    wants(*targets)
    end, text, log, used = run(a._launch, Game(Low(level, brings, base=base)))
    check((end, used, len(GAME.used)) == ("MATCH FOUND" if brings else "STOPPED", orbs, orbs), ("it can come, or the app can't tell: the run goes on", level, base, end, text, used))
    check(len(said(log)) == (len(targets) > 1) and all("82" in x and "Physical Damage" in x and "Attack Speed" not in x for x in said(log)), ("the log names the one that can't come, once", level, log))
wants(phys, THRUD)
end, text, log, used = run(a._launch, Game(Low(75)))
check(end == "LEVEL TOO LOW" and not GAME.used and THRUD.family.rune in text, ("a stat that only rolls with a rune in the item", end, text))
wants(THRUD)
end, text, log, used = run(a._launch, Game(Low(82)))
check(end == "CAN'T ROLL" and not GAME.used and THRUD.family.rune in text and "Nothing was used" in text, (end, text))
# a wanted stat that is on the item, though no orb can bring it there (another way of crafting did): the run goes on as long as it's there, and not one orb longer
slow_ = [mod("Suffix", "of Skill", 7, f"{n}(5-7)% increased Attack Speed") for n in (5, 6, 7)]
wants(phys, SPEED, need=2)
end, text, log, used = run(a._launch, Game(Low(75, {0: [MERCILESS, slow_[0]], 1: [MERCILESS, slow_[1]], 2: [MERCILESS, ACCLAIM]})))
check((end, used, len(GAME.used)) == ("MATCH FOUND", 2, 2), ("the other one can still come", end, text, used))
end, text, log, used = run(a._launch, Game(Low(75, {n: [MERCILESS, slow_[n]] for n in range(3)})))
check((end, used, len(GAME.used)) == ("LEVEL TOO LOW", 3, 3) and "82" in text and "Nothing more was used" in text, ("the third orb took it off, and it can't come back", end, text, used))
a.vars["max_chaos"].set(100); wants(phys)
# another bow lies there after a pause, and its level is too low: not one orb on that one
def swapped(level, n=2):
    """After n orbs the player pauses the run, puts another bow there and presses Resume."""
    did = []
    def f():
        if len(GAME.used) >= n and not did:
            did.append(GAME.ms); a.pause_event.set()
        elif did and did[-1] and GAME.ms - did[-1] > 3000:
            GAME.item = Low(level); did.append(0); a.pause_event.clear()
    return [(k * 200, f) for k in range(1, 200)]
for how, label in (("stats", "LEVEL TOO LOW"), ("regex", "CHECK THE REGEX")):
    a.vars["chaos_goal"].set(how); a.rxg["chaos"].mode_changed(); a.rxg["chaos"].set_text('"17[0-9]% increased phys"')
    end, text, log, used = run(a._launch, Game(Low(82), events=swapped(75)))
    check((end, used, GAME.item.level, GAME.item.n) == (label, 2, 75, 0) and "75" in text and "Nothing more was used" in text, ("the item that lies there now", how, end, text, used))
a.vars["chaos_goal"].set("stats"); a.rxg["chaos"].mode_changed()

# ---- Transmute & Augment looks at every base by itself ----
for level, targets, need in ((75, [phys], 1), (81, [phys], 1), (75, [phys, SPEED], 2), (74, [PHYS2], 1)):
    wants(*targets, need=need, page="ta")
    end, text, log, st = run(a._ta_launch, Game(Low(level, white=True)), ta_mode="single")
    check((end, st["trans"], st["augs"], GAME.used, GAME.takes) == ("LEVEL TOO LOW", 0, 0, [], 0) and f"level {level}" in text and "Nothing was used" in text, ("one base", level, need, end, text, GAME.used))
wants(phys, SPEED, page="ta")
end, text, log, st = run(a._ta_launch, Game(Low(75, white=True)))
check((end, GAME.used) == ("MISS", ["Orb of Transmutation"]) and len(said(log)) == 1 and "82" in said(log)[0], ("only physical damage could still come, but not at this level: no Augmentation for that", end, text, GAME.used, log))
end, text, log, st = run(a._ta_launch, Game(Low(82, white=True)))
check(GAME.used == ["Orb of Transmutation", "Orb of Augmentation"] and not said(log), ("at level 82 it can", end, text, GAME.used, log))
# two stats on one base without Augmentation: every base got a Transmutation for nothing
told_ = []; status_ = a._set_status; a._set_status = lambda *x, **k: (told_.append(x), status_(*x, **k))[1]
for need, aug, ready in ((2, False, False), (2, True, True), (1, False, True)):
    wants(phys, SPEED, need=need, page="ta"); a.vars["ta_use_aug"].set(aug); del told_[:]
    check(a._ta_ready_check() is ready and (ready or told_[-1][0] == "NO AUGMENTATION"), (need, aug, told_))
a.vars["ta_use_aug"].set(True); a._set_status = status_


class Bases(Game):
    """Cells with a white base each: their levels."""
    def __init__(s, *levels):
        super().__init__(Low(82, white=True)); s.cells = {(x, y): Low(n, white=True) for (_r, _c, x, y), n in zip(a._ta_cells_xy(), levels)}
    def here(s): s.item = s.cells.get(s.at, s.item)
    def click(s, b): s.here(); s.places.clear(); super().click(b)
    def down(s, k): s.here(); super().down(k)


wants(phys, page="ta"); a.vars["ta_mode"].set("stash"); a.vars["ta_on_hit"].set("Keep going")
for k, v in dict(stash_x1=300, stash_y1=400, stash_x2=1100, stash_y2=1200).items(): a.vars[k].set(v)
for have, crafted in (((82, 75, 82, 75, 60), 2), ((75, 75, 60), 0)):
    a.ta_cells["stash"] = {(0, i) for i in range(len(have))}
    marks, real_put = {}, a.q.put
    a.q.put = lambda x, *y, **z: (marks.__setitem__(x[2], x[3]) if x[0] == "cell" else None, real_put(x, *y, **z))[1]
    end, text, log, st = run(a._ta_launch, Bases(*have)); del a.q.put
    check((st["bases"], st["trans"], st["augs"], len(GAME.used)) == (crafted, crafted, crafted, 2 * crafted) and all(b.level >= 82 for b in GAME.cells.values() if b.n), ("only the bases that can get it", have, end, text, st, GAME.used))
    check([marks[i] for i in range(len(have))] == ["miss" if n >= 82 else "skip" for n in have], ("the others are marked as skipped", marks))
    why = [x for x in log if x.startswith("Skipping")]
    check(len(why) == 2 and all("82" in x for x in why) and "75" in why[0] and "60" in why[1], ("the reason, once for each level", log))
    check(f"{len(have) - crafted} " in text and "level" in text and (end == "DONE" if crafted else end == "LEVEL TOO LOW" and "Nothing was used" in text), ("and at the end", end, text))
# My regex: until now only the first base was looked at. One that is too low is left out like that, and it isn't what the player is asked about
a.vars["ta_goal"].set("regex"); a.rxg["ta"].mode_changed(); a.rxg["ta"].set_text('"17.% increased phys"')
for have, crafted in (((82, 75, 82), 2), ((75, 82, 60, 82), 2), ((75, 60), 0)):
    a.ta_cells["stash"] = {(0, i) for i in range(len(have))}
    end, text, log, st = run(a._ta_launch, Bases(*have))
    check((st["bases"], st["trans"]) == (crafted, crafted) and all(b.level >= 82 for b in GAME.cells.values() if b.n), ("My regex, base by base", have, end, text, st))
    check(end == ("DONE" if crafted else "LEVEL TOO LOW") and any("75" in x for x in log if x.startswith("Skipping")), (end, text, log))
a.vars["ta_mode"].set("single")
for start in (1, 2):                                                             # one base: as before, asked first, and a second Start rolls anyway
    end, text, log, st = run(a._ta_launch, Game(Low(75, white=True)))
    check((end, len(GAME.used)) == (("CHECK THE REGEX", 0), ("MISS", 1))[start - 1], ("the second Start counts", start, end, text, GAME.used))
a.vars["ta_goal"].set("stats"); a.rxg["ta"].mode_changed()
wants(phys, page="ta"); a.vars["ta_mode"].set("single"); a.vars["ta_on_hit"].set(m.DEFAULTS["ta_on_hit"])

# ---- a route: only when nothing in it can bring the stat. An essence brings its own, and what is done by hand can bring anything ----
chaos = {"kind": "Chaos", "tier": "Orb", "omen": "None", "repeat": "Until a stat lands", "max": 9}
exalt = {"kind": "Exalted", "tier": "Orb", "omen": "None", "repeat": "Once"}
essence = {"kind": "Essence", "tier": "Perfect (on a rare)", "essence": 0, "omen": "None", "repeat": "Once"}
def route(steps, item, targets=(phys,), need=1, cells=None):
    global GAME
    GAME = Game(item); a.q.queue.clear(); a.stop_event.clear(); a.pause_event.clear()
    a._pl_run(dict(a._waits(), max_total=5, need=need, dry_run=False, stop_hit=True, pos={"Item": SPOT, "Chaos Orb": CHAOS, "Exalted Orb": (90, 20), "Essence (step 2)": (95, 20)}), steps, list(targets), cells)
    out = list(a.q.queue); a.q.queue.clear()
    return next(x for x in out if x[0] == "pl_done")[1:4:2] + ([x[1] for x in out if x[0] == "log"],)
for steps in ([chaos], [exalt, chaos], [chaos, exalt]):
    end, text, log = route(steps, Low(75))
    check(end == "LEVEL TOO LOW" and not GAME.used and not GAME.takes and "level 75" in text and "82" in text and "Nothing was used" in text, ("nothing in this route can bring it", steps, end, text, GAME.used))
end, text, log = route([chaos], Low(75), cells=[(0, 0, *SPOT)])
check(end == "DONE" and not GAME.used and any("skipped" in x and "82" in x for x in log), ("on a grid the base is skipped", end, text, log))
for steps, item, targets in (([chaos], Low(82), (phys,)), ([chaos, essence], Low(75), (phys,)), ([chaos, {"kind": "Desecrate", "repeat": "Once"}], Low(75), (phys,)), ([chaos], Low(75), (phys, SPEED)), ([chaos], Low(None), (phys,))):
    a._wait_if_paused = lambda: False                                             # the step by hand
    end, text, log = route(steps, item, targets); del a._wait_if_paused
    check(end == "STOPPED" and len(GAME.used) == 5, ("this one can go on", steps, item.level, end, text, GAME.used))
    check(len(said(log)) == (len(targets) > 1), ("and says which of them can't come", log))

# ---- the Waystone roller: Abyssal mods come from the Well of Souls, not from an orb ----
def goal(*keys, both=False, avoid=()):
    a.vars["wr_goal"].set("stats"); a.rxg["wr"].mode_changed(); a.vars["rx_any"].set("All" if both else "Any")
    a.rx_sel.clear(); a.rx_sel["Waystones"] = {**{k: "want" for k in keys}, **{k: "avoid" for k in avoid}}
fams = a.mapmods["Waystones"].fams
abyss = next(f["key"] for f in fams if f["desecrated"])
cold = next(f["key"] for f in fams if "as Extra Cold" in f["text"])
chilled = next(f["key"] for f in fams if "Chilled Ground" in f["text"])
for keys, both, stop in (((abyss,), False, True), ((cold, abyss), True, True), ((cold, abyss), False, False)):
    goal(*keys, both=both)
    end, text, log, st = run(a._wr_launch, Game(Stone()))
    check((not GAME.used and not GAME.takes and end == "SKIPPED" and "Can't come" in text and "Well of Souls" in text and "Nothing was used" in text) if stop else len(GAME.used) == 3 and end == "DONE",
          ("no orb for a mod that none can bring", keys, both, end, text, GAME.used))
    if not stop: check(len(said(log)) == 1, ("the other one can come: the log says which can't", log))
# one that has it already gets its orbs: nothing takes it off
class Abyss(Stone):
    def text(s): return super().text().replace(LIFE, a.mapmods["Waystones"].by_key[abyss]["text"].replace(" / ", "\n"))
goal(abyss)
end, text, log, st = run(a._wr_launch, Game(Abyss())); check((end, len(GAME.used)) == ("DONE", 3), ("the mod is on it", end, text, GAME.used))
goal(avoid=(chilled,))
end, text, log, st = run(a._wr_launch, Game(Stone())); check((end, len(GAME.used)) == ("DONE", 3), ("only mods to avoid: always within reach", end, text))
print(ok, "checks passed")
