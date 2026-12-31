# One kind of orb at a time over many items, with the orb held (poe2_rounds), and the rules of the two pages that use it: Tablets (poe2_tablets) and Orb of
# Chance (poe2_chance). The fake game does what the real one does (docs/crafting_mechanics.md, "Using an orb with the mouse"): with Shift down the orb stays on
# the mouse until its stack is empty, a Shift+click without an orb does nothing, a click without Shift and without an orb picks the item up.
# Run: python tests/smoke_rounds.py
import json, os, random, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import poe2_rounds as RO, poe2_tablets as TB, poe2_chance as CH, poe2_tools as TL, poe2_affixes as AX

ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W = TL.MapMods(json.load(open(os.path.join(ROOT, "data", "PoE2_mod_extra.json"), encoding="utf-8"))["maps"]["Tablet"])
POOL = AX.ModPool()
rng = random.Random(3)
ROWS = {t["id"]: t for f in W.fams for t in f["tiers"]}
ONE = {"times": "time", "Sentries": "Sentry", "Strongboxes": "Strongbox", "Relics": "Relic", "Monsters": "Monster", "Spirits": "Spirit", "Essences": "Essence", "Shrines": "Shrine"}
def rolled(text, n=None):
    """n: the roll of the first number, else its lowest. A roll of 1 stands there in the singular, without its range: "an additional time", "a buried Strongbox" (the trade site's words)."""
    m = re.search(r"\(1-\d\) (additional |Additional |buried |unearthed |)([A-Z]?\w+)( Monsters| Spirits| Relics| Sentries)?", text)
    if m and n in (None, 1):
        last = m.group(3).strip() if m.group(3) else m.group(2); before = m.group(1) + (m.group(2) + " " if m.group(3) else "")
        return text.replace(m.group(0), ("an " if before[:1].lower() in "au" and before else "a ") + before + ONE.get(last, last))
    return re.sub(r"\((\d+)-(\d+)\)", lambda m: f"{n or m.group(1)}({m.group(0)[1:-1]})", text, count=0 if n is None else 1)
class Tab:
    """A tablet of the fake game."""
    def __init__(s, base="Ritual Tablet", rarity="Normal", mods=(), uses=10, extra=""): s.base, s.rarity, s.mods, s.uses, s.extra = base, rarity, list(mods), uses, extra
    def add(s, side):
        have = {ROWS[m]["family"] for m in s.mods}
        s.mods.append(rng.choice([r[1] for r in POOL.data["Tablet"][s.base][side] if ROWS[r[1]]["family"] not in have]))
    def sides(s): return [ROWS[m]["kind"] for m in s.mods]
    def text(s):
        mods = [ROWS[m] for m in s.mods]
        name = {"Normal": s.base, "Rare": "Grim Mark\n" + s.base}.get(s.rarity) or " ".join([m["name"] for m in mods if m["kind"] == "prefix"] + [s.base] + [m["name"] for m in mods if m["kind"] == "suffix"])
        return (f"Item Class: Tablet\nRarity: {s.rarity}\n{name}\n--------\nItem Level: 80\n--------\n{{ Implicit Modifier }}\nAdds Ritual Altars to a Map\n{s.uses} use{'s' * (s.uses != 1)} remaining\n--------\n"
                + "".join(f'{{ {m["kind"].title()} Modifier "{m["name"]}" (Tier: 1) }}\n{rolled(m["text"])}\n' for m in mods) + (s.extra and s.extra + "\n") + "--------\nCan be used in a personal Map Device to add modifiers to a Map.\n")
class White:
    """Something an Orb of Chance is used on."""
    def __init__(s, base="Utility Belt", cls="Belts", rarity="Normal", name=""): s.base, s.cls, s.rarity, s.name = base, cls, rarity, name
    def text(s): return f"Item Class: {s.cls}\nRarity: {s.rarity}\n" + (s.name + "\n" if s.name else "") + s.base + "\n--------\nItem Level: 82\n"

class Game:
    """items: {spot: item}, stacks: {spot: [name, how many]}. miss: numbers of left-clicks the game doesn't hear. passives: rare tablets are possible. fourth: and a 4th modifier."""
    def __init__(s, items, stacks, miss=(), passives=True, fourth=True, hit=lambda n: False, shift=True):
        s.items, s.stacks, s.miss, s.passives, s.fourth, s.hit, s.shift = dict(items), {k: list(v) for k, v in stacks.items()}, set(miss), passives, fourth, hit, shift
        s.held = None; s.down = False; s.lefts = s.rights = s.chanced = 0; s.lifted = []; s.order = []; s.copies = 0
    def stack(s, spot):
        n = s.stacks.get(spot)
        return (n[1], n[0]) if n and n[1] > 0 else (0, "")
    def can(s, kind, it):
        if isinstance(it, Tab):
            return {"trans": it.rarity == "Normal", "aug": it.rarity == "Magic" and len(it.mods) == 1, "alch": it.rarity in ("Normal", "Magic") and s.passives,
                    "regal": it.rarity == "Magic" and s.passives, "exalt": it.rarity == "Rare" and len(it.mods) < 3 + s.fourth}.get(kind, False)
        return kind == "chance" and it.rarity == "Normal"
    def apply(s, kind, spot):
        it = s.items[spot]
        if kind == "chance":
            s.chanced += 1
            if s.hit(s.chanced): it.rarity, it.name = "Unique", "Mageblood"
            else: del s.items[spot]
        elif kind == "alch": it.rarity, it.mods = "Rare", []; [it.add(x) for x in ("prefix", "prefix", "suffix", "suffix")]
        else:
            it.rarity = {"trans": "Magic", "regal": "Rare"}.get(kind, it.rarity)
            most = 1 if it.rarity == "Magic" else 2
            it.add(rng.choice([x for x in ("prefix", "suffix") if it.sides().count(x) < most]))

class Hands:
    """What the app lends a run. The game answers at once."""
    def __init__(s, game, hold=True): s.g, s.hold, s.said, s.pauses, s.moved, s.slow = game, hold, [], [], [], 0
    def paused(s):
        if s.pauses and s.g.lefts >= s.pauses[0][0]:
            s.drop(); s.pauses.pop(0)[1](); return True
        return False
    def each(s, cells, spot): return iter(list(cells))
    def copy(s, spot, sure=False):
        s.g.copies += 1; it = s.g.items.get(spot)
        return it.text() if it else ""
    def stack(s, spot, sure=False): return s.g.stack(spot)
    def holding(s): return s.hold and s.g.down
    def grab(s, at, spot):
        s.g.rights += 1; n, name = s.g.stack(at)
        s.g.held = (at, RO.KIND.get(name)) if n else None
        s.g.down = s.hold
    def use(s, spot):
        g = s.g; g.lefts += 1
        if g.lefts in g.miss: return
        if not g.held:
            if not g.down and spot in g.items: g.lifted.append(spot); del g.items[spot]
            return
        at, kind = g.held
        if spot not in g.items: g.held = None; return
        if g.can(kind, g.items[spot]):
            g.order.append(kind); g.apply(kind, spot); g.stacks[at][1] -= 1
            if not g.down or g.stacks[at][1] <= 0: g.held = None
        elif not g.down: g.held = None
    def after(s, spot, before):
        now = s.copy(spot); return now, now != before
    def drop(s, missed=False): s.g.held, s.g.down = None, False
    def slower(s): s.slow += 1
    def touch(s, spot): s.moved.append(spot)
class Heard:
    """What a run tells the page."""
    def __init__(s): s.cells, s.logs, s.stats, s.rolls = {}, [], {}, []
    def __call__(s, kind, *what):
        if kind == "cell": s.cells[what[0]] = what[1]
        elif kind == "log": s.logs.append(what[0])
        elif kind == "stats": s.stats.update(what[0])
        elif kind == "roll": s.rolls.append(what)

# ---------------------------------------------------------------- reading a tablet
gold = next(f["key"] for f in W.fams if "Gold found" in f["text"]); rares = next(f["key"] for f in W.fams if "number of Rare Monsters" in f["text"])
omens = next(f["key"] for f in W.fams if "to be Omens" in f["text"]); reroll = next(f["key"] for f in W.fams if "allow rerolling" in f["text"]); sooner = next(f["key"] for f in W.fams if "reappear" in f["text"])
ID = lambda key: W.by_key[key]["tiers"][0]["id"]
blue = lambda *keys, **k: Tab(rarity="Magic", mods=[ID(x) for x in keys], **k)
rare = lambda *keys, **k: Tab(rarity="Rare", mods=[ID(x) for x in keys], **k)
t = TB.look(blue(gold, omens).text(), W, (1, 2))
check((t.cell, t.base, t.rarity, t.n, sorted(t.have), t.uses, t.why) == ((1, 2), "Ritual Tablet", "magic", 2, sorted([gold, omens]), 10, ""), vars(t))
t = TB.look(Tab().text(), W, (0, 0)); check((t.base, t.rarity, t.n, t.have, t.why) == ("Ritual Tablet", "normal", 0, [], ""), vars(t))
real = open(os.path.join(ROOT, "tests", "real_items.txt"), encoding="utf-8").read().split("=====\n")
for text, base, n, why in ((next(x for x in real if "Challenger's Irradiated Tablet of the Cartographer" in x), "Irradiated Tablet", 2, ""), (next(x for x in real if "Overseer Tablet" in x), "Overseer Tablet", 0, "not identified"),
                           (next(x for x in real if "Delirium Tablet" in x), "Delirium Tablet", 0, "unique"), (White().text(), "", 0, "not a tablet"), (blue(gold, omens, extra="--------\nCorrupted").text(), "Ritual Tablet", 2, "corrupted")):
    t = TB.look(text, W, (0, 0)); check((t.base, t.n, t.why) == (base, n, why), (t.base, t.n, t.why, why))
check(TB.TYPES == sorted(POOL.data["Tablet"]) and len(TB.TYPES) == 8, TB.TYPES)
check(len(TB.can_roll(W, POOL, "Ritual Tablet")) == 33 and omens in TB.can_roll(W, POOL, "Ritual Tablet") and omens not in TB.can_roll(W, POOL, "Breach Tablet"), "the affixes of a kind of tablet")

# every affix is found on every kind of tablet that has it, also with a roll of 1, whose words are others ("an additional time" for "(1-3) additional times"), and the Overseer Tablet's own Strongboxes and
# Shrines aren't taken for those every tablet can have: at 1 only the name in front of them tells them apart
ROLLS = {b: set(TB.can_roll(W, POOL, b)) for b in TB.TYPES}
for base, keys in ROLLS.items():
    for k in keys:
        for n in (None, 1, 2, 3):
            tab = Tab(base, "Magic", [ID(k)]); text = tab.text().replace(rolled(ROWS[ID(k)]["text"]), rolled(ROWS[ID(k)]["text"], n)); t = TB.look(text, W, (0, 0), ROLLS)
            check(t.have == [k] and t.n == 1, (base, k, n, t.have, text))
check("an additional time" in Tab("Ritual Tablet", "Magic", [ID(reroll)]).text(), Tab("Ritual Tablet", "Magic", [ID(reroll)]).text())
t = TB.look(blue(gold, omens).text().replace("Omens", "Somethings").replace("of Obsession", "of Nothing").replace(ROWS[ID(omens)]["name"], "of Nothing"), W, (0, 0), ROLLS); check((t.n, t.have) == (2, [gold]), ("one it doesn't know", t.n, t.have))

# ---------------------------------------------------------------- the marks: one "always keep" is enough, else enough "want" (the owner's friend, 30 Dec 2026)
marks = {omens: "keep", gold: "want", rares: "want"}
for keys, need, keep in (((gold, rares), 2, True), ((gold, sooner), 2, False), ((gold, sooner), 1, True), ((omens, sooner), 2, True), ((omens,), 2, True), ((sooner, reroll), 1, False), ((gold, rares, sooner, reroll), 3, False), ((), 1, False)):
    v = TB.verdict(keys, marks, need); check(v.keep is keep, (keys, need, v))
check(TB.verdict((omens, gold), marks, 2).always == [omens] and TB.verdict((gold, rares), marks, 2).wanted == [gold, rares], "and why")
check(not TB.verdict((gold, rares), {}, 1).keep, "nothing is marked: nothing is kept")

for marks_, need, need4, can in (({gold: "want", rares: "want"}, 2, 2, (False, True)), ({gold: "want", sooner: "want"}, 2, 2, (True, True)), ({gold: "want"}, 1, 1, (True, True)), ({gold: "want"}, 2, 2, (False, False)), ({omens: ["keep", "me"]}, 2, 4, (True, True)),
                                 ({}, 1, 1, (False, False)), ({gold: "dead"}, 1, 1, (False, False)), ({gold: "want", rares: "want", sooner: "want"}, 2, 4, (True, False))):
    check(TB.reachable(W, marks_, need, need4) == can, (marks_, need, need4, TB.reachable(W, marks_, need, need4)))

# ---------------------------------------------------------------- one tablet the player copied and rolls by hand (the Tablets page in Safe): the same rules as a run
def advice(tab, marks_=marks, need=2, need_rare=2):
    return TB.Judge(W, marks_, dict(need=need, need_rare=need_rare, rolls=ROLLS)).advise(tab if isinstance(tab, str) else tab.text())
def told(tab, kind, head, *more, **k):
    got = advice(tab, **k); check(got.kind == kind and got.head == head and all(x in got.more for x in more), (got.kind, got.head, got.more, "wanted", kind, head, more)); return got
got = told(blue(gold, sooner), "bad", "Bad: use it for 3 to 1", "Only 1 of 2 \"Want\"", "Orb of Alchemy (needs an Atlas passive): 4 new"); check(got.tablet.have == [gold, sooner], got.tablet.have)
told(blue(gold, omens), "keep", "Keep: an \"Always keep\"", "Regal Orb"); told(blue(gold, sooner), "keep", "Keep: 1 \"Want\"", need=1)
told(blue(omens), "keep", "Keep: an \"Always keep\"", "Orb of Augmentation")
told(blue(gold), "next", "One more \"Want\" needed", "Orb of Augmentation", marks_={gold: "want", sooner: "want"})
told(blue(gold), "next", "One more \"Want\" needed", "Orb of Augmentation")                                      # no second Want on the other side, but an Always keep
told(blue(sooner), "bad", "Bad: use it for 3 to 1", "No second modifier", "Orb of Alchemy", marks_={gold: "want", rares: "want"})          # nothing an Augmentation can bring makes it good
told(blue(sooner), "next", "Not finished: 1 of 2 modifiers", "Orb of Augmentation", need=1)
told(blue(sooner), "next", "Not finished: 1 of 2 modifiers", marks_={rares: "want", omens: "want", gold: "open"}); told(Tab(), "next", "White: no modifiers yet", "Orb of Transmutation")
told(Tab(), "next", "White: no modifiers yet", "Orb of Alchemy", marks_={gold: "want", rares: "want"})                          # two on the same side: only four modifiers can be good
told(blue(gold, sooner), "ask", "Can't tell: this affix has no price yet and no mark", "Mark it", marks_={gold: ["want", "me"], sooner: ["open", "app"], omens: ["keep", "app"]})
told(rare(gold, rares, sooner, reroll), "ask", "Can't tell: enough for a blue one only", "Regal", "Alchemy", need_rare=3); told(rare(gold, rares, sooner), "keep", "Keep: 2 \"Want\"", "Exalted Orb", need_rare=3)
told(rare(gold, rares, sooner, omens), "keep", "Keep: an \"Always keep\"", "Sell it"); told(rare(gold, sooner, reroll), "bad", "Bad: use it for 3 to 1")
check("Alchemy" not in advice(rare(gold, sooner, reroll)).more and "Alchemy" not in advice(blue(gold, sooner), {gold: "want", rares: "want", sooner: "dead"}, need_rare=3).more, "no Alchemy on a rare one, and none that can't help")
told(blue(gold, sooner), "ask", "No marks yet", "Mark", marks_={}); told(Tab(), "ask", "No marks yet", marks_={gold: ["dead", "me"]})
for t_ in (blue(gold, sooner), blue(gold), Tab()): told(t_, "ask", "Can't tell: your marks don't fit this kind", "Ritual Tablet", marks_={gold: "want"})
odd = blue(gold, omens).text().replace("Omens", "Somethings").replace(ROWS[ID(omens)]["name"], "of Nothing"); told(odd, "ask", "Can't tell: a modifier the app doesn't know")
told(Tab(rarity="Magic", extra="--------\nUnidentified"), "none", "Not identified", "Doryani"); told(next(x for x in real if "Delirium Tablet" in x), "none", "Unique")
told(blue(gold, omens, extra="--------\nCorrupted"), "keep", "Keep: an \"Always keep\"", "corrupted: no orb"); got = told(blue(gold, sooner, extra="--------\nCorrupted"), "bad", "Bad, and corrupted", "3 to 1"); check("Alchemy" not in got.more, got.more)
got = told(blue(gold, extra="--------\nCorrupted"), "bad", "Bad, and corrupted"); check("Augmentation" not in got.more, got.more); told(Tab(extra="--------\nCorrupted"), "none", "White, and corrupted", "no orb")
told(blue(gold, omens, uses=4), "keep", "Keep: an \"Always keep\"", "Only 4 uses left"); check("uses left" not in advice(blue(gold, omens)).more, "a new one has all of its uses")
check(advice(White()) is None and advice("") is None and advice("some text") is None, "not a tablet")
bare = re.sub(r"\{.*\}\n", "", blue(gold, omens).text()); told(bare, "ask", "Can't tell: the copy doesn't name its modifiers", "Ctrl+Alt+C")
# ... and a run says the same about each of them
for n in range(400):
    rng.seed(n); tab = Tab(rng.choice(TB.TYPES), rng.choice(("Magic", "Rare"))); [tab.add(x) for x in (("prefix", "suffix") if tab.rarity == "Magic" else ("prefix", "suffix", "suffix", "prefix")[:rng.choice((3, 4))])]
    ms = {k: rng.choice(("keep", "want", "want", "dead", "dead", "dead", "open")) for k in W.by_key if rng.random() < rng.choice((.2, .9))}; need, need_rare = rng.randint(1, 2), rng.randint(1, 4)
    run = TB.Run(Hands(Game({}, {})), W, {}, {}, ms, dict(regal=True, exalt=True, alch=True, need=need, need_rare=need_rare, rolls=ROLLS), Heard()); run.things = {0: TB.look(tab.text(), W, 0, ROLLS)}
    where = next(k for k, ts in run.sort().items() if ts); got = advice(tab, ms, need, need_rare)
    check({"sell": "keep", "bench": "bad", "ask": "ask"}[where] == got.kind and ("Orb of Alchemy" in got.more) == run.wants(run.things[0], "alch"), (where, got, ms))

# ---------------------------------------------------------------- a whole tab
XY = lambda n: {(i // 12, i % 12): (100 + 10 * (i % 12), 500 + 10 * (i // 12)) for i in range(n)}
ORBS = lambda **k: {(1000 + i, 9): [RO.ORBS[kind], n] for i, (kind, n) in enumerate((kind, n) for kind, ns in k.items() for n in (ns if isinstance(ns, (list, tuple)) else [ns]))}
def play(tabs, stacks=None, hold=True, pauses=(), marks=marks, opts=None, dry=False, **game):
    cells = XY(len(tabs)); g = Game({cells[c]: t for c, t in zip(cells, tabs) if t}, stacks or ORBS(trans=[40, 40], aug=[30, 30, 30], regal=[20, 20], exalt=[20, 20], alch=[20, 20, 20, 20]), **game)
    h, heard = Hands(g, hold), Heard(); h.pauses = list(pauses)
    o = dict(dict(regal=True, exalt=True, alch=True, need=1, need_rare=1), **(opts or {}))
    run = TB.Run(h, W, cells, RO.sort_stacks(list(g.stacks), h), marks, o, heard)
    out = run.rehearse() if dry else run.work()
    check(not g.held and not g.down and not g.lifted, ("nothing on the mouse, Shift is up, every tablet is in its place", out, g.lifted))
    return out, g, h, heard, run
out, g, h, heard, run = play([Tab() for _ in range(40)])
check(out[0] == "DONE" and "".join(k[0] for k in g.order) == "t" * 40 + "a" * 40 + "r" * g.order.count("regal") + "e" * g.order.count("exalt") + "a" * g.order.count("alch"), ("all of one kind, then all of the next (the owner, 30 Dec 2026)", out, g.order))
good = [t for t in g.items.values() if t.rarity == "Rare"]; check(len(good) == 40 and all(len(t.mods) == 4 for t in good), "every tablet is rare with four")
check(g.rights <= 2 + 2 + 3 + 6, ("one right-click for a stack, not one for every tablet", g.rights))
st = run.stats; check((st["trans"], st["aug"], st["regal"], st["exalt"], st["alch"]) == tuple(g.order.count(k) for k in ("trans", "aug", "regal", "exalt", "alch")) and st["regal"] + st["alch"] == 40, (st, len(g.order)))
truth = {c: any(marks.get(k) for k in TB.look(g.items[s].text(), W, c).have) for c, s in XY(40).items()}
check({c for c, s in heard.cells.items() if s == "hit"} == {c for c, v in truth.items() if v} and st["sell"] == sum(truth.values()) and st["bench"] == 40 - st["sell"], "green: to sell, red: for the bench")
check(all(heard.cells[c] == "miss" for c, v in truth.items() if not v), heard.cells)
# each one starts at the step it is on, and what is no use stays as it is
tabs = [blue(gold, omens), blue(gold), Tab(), rare(gold, omens, sooner), rare(gold, omens, sooner, rares), None, Tab(extra="--------\nCorrupted"), White(), blue(sooner, reroll) if False else blue(gold, sooner)]
out, g, h, heard, run = play(tabs, opts=dict(need=2, need_rare=2)); cells = XY(9)
check(g.items[cells[(0, 0)]].rarity == "Rare" and set(g.items[cells[(0, 0)]].mods) >= {ID(gold), ID(omens)} and len(g.items[cells[(0, 0)]].mods) == 4, "a good blue one keeps its two")
check(len(g.items[cells[(0, 3)]].mods) == 4 and set(g.items[cells[(0, 3)]].mods) >= {ID(gold), ID(omens), ID(sooner)}, "a good rare one with three gets the fourth")
check(g.items[cells[(0, 4)]].mods == [ID(x) for x in (gold, omens, sooner, rares)], "a full one is left alone")
check(g.items[cells[(0, 6)]].rarity == "Normal" and g.items[cells[(0, 7)]].rarity == "Normal" and heard.cells[(0, 6)] == heard.cells[(0, 7)] == "skip" and heard.cells[(0, 5)] == "empty", heard.cells)
check(ID(gold) not in g.items[cells[(0, 8)]].mods or len(g.items[cells[(0, 8)]].mods) == 4, "1 of 2 isn't enough here: Alchemy")
check(any("corrupted" in x for x in heard.logs) and any("not a tablet" in x for x in heard.logs), heard.logs)
unknown = Tab(rarity="Magic", extra="--------\nUnidentified"); out, g, h, heard, run = play([unknown, Tab(uses=3), Tab()]); check("1 not identified" in out[1] and unknown.rarity == "Magic" and not unknown.mods and any("1 tablet has fewer than 10 uses" in x for x in heard.logs), (out, heard.logs))
# the choices: no Regal, no Exalted, no Alchemy
two = lambda: [blue(gold, rares), blue(gold, sooner)]
for opts, orders, ends in ((dict(regal=False), ["alch"], ("Magic", "Rare")), (dict(exalt=False), ["regal", "alch"], ("Rare", "Rare")), (dict(alch=False), ["regal", "exalt"], ("Rare", "Magic")),
                           (dict(regal=False, alch=False), [], ("Magic", "Magic"))):
    out, g, h, heard, run = play(two(), opts=dict(dict(need=2, need_rare=2), **opts))
    check((g.order, tuple(t.rarity for t in g.items.values())) == (orders, ends), (opts, g.order)); check(heard.cells[(0, 0)] == "hit" and (opts.get("alch", True) or heard.cells[(0, 1)] == "miss"), heard.cells)
# a rare one with three modifiers came from a Regal: the number for blue ones counts
out, g, h, heard, run = play([rare(gold, rares, sooner)], opts=dict(need=2, need_rare=4, exalt=False)); check(heard.cells == {(0, 0): "hit"}, heard.cells)
out, g, h, heard, run = play([rare(gold, rares, sooner, reroll)], opts=dict(need=2, need_rare=3)); check(heard.cells == {(0, 0): "sel"} and not g.order, ("four, and enough only for a blue one: the player looks himself", heard.cells))
# clicks the game misses: those tablets get theirs in another round, and never one of the wrong kind
for seed in range(60):
    rng.seed(seed); tabs = [Tab() for _ in range(30)]; miss = {rng.randint(1, 90) for _ in range(rng.randint(1, 14))}
    out, g, h, heard, run = play(tabs, miss=miss)
    check(out[0] == "DONE" and all(t.rarity == "Rare" and len(t.mods) == 4 for t in g.items.values()), (seed, out, miss, [(t.rarity, len(t.mods)) for t in g.items.values()]))
    check((run.stats["trans"], run.stats["aug"], run.stats["regal"], run.stats["exalt"], run.stats["alch"]) == tuple(g.order.count(k) for k in ("trans", "aug", "regal", "exalt", "alch")), (seed, run.stats))
# many missed clicks: the app slows down
out, g, h, heard, run = play([Tab() for _ in range(30)], miss=set(range(4, 30, 2))); check(h.slow and all(len(t.mods) == 4 for t in g.items.values()), ("slower", h.slow))
out, g, h, heard, run = play([Tab() for _ in range(30)], miss={9}); check(not h.slow, "one missed click is no reason")
out, g, h, heard, run = play([Tab() for _ in range(6)], miss={1}); check(h.slow == 1 and all(len(t.mods) == 4 for t in g.items.values()), ("the very first click missed: the second try shows that it wasn't the game's no", h.slow))
# never an Alchemy on one that is good, also when the first look at it brought another tablet's text (a game that hangs answers late)
class Late(Hands):
    """The first look at a good tablet shows the bad one beside it."""
    def __init__(s, *a): super().__init__(*a); s.lied = set()
    def copy(s, spot, sure=False):
        text = super().copy(spot, sure)
        if text and spot not in s.lied and spot[0] % 20 == 10: s.lied.add(spot); return blue(gold, sooner).text() if s.wrong else text
        return text
    wrong = True
real_hands, Hands = Hands, Late
out, g, h, heard, run = play([blue(sooner, gold) if i % 2 else blue(gold, rares) for i in range(12)], opts=dict(need=2, need_rare=2)); check(all(set(g.items[XY(12)[(0, i)]].mods) >= {ID(gold), ID(rares)} for i in range(0, 12, 2)) and g.order.count("alch") == 6, [x.mods for x in g.items.values()])
Hands = real_hands
class Watch(Game):
    def apply(s, kind, spot):
        if kind == "alch":
            t = TB.look(s.items[spot].text(), W, 0); check(not TB.verdict(t.have, marks, 1).keep and t.n == 2, ("Alchemy only on a bad one", t.have))
        super().apply(kind, spot)
real_game, Game = Game, Watch
for seed in range(40):
    rng.seed(seed); play([rng.choice((Tab, lambda: blue(gold), lambda: blue(gold, sooner), lambda: blue(sooner), lambda: None))() for _ in range(24)], miss={rng.randint(1, 60) for _ in range(rng.randint(0, 8))}, hold=seed % 3 > 0)
Game = real_game
# what the app can't judge gets no Alchemy and isn't for three to one: a modifier it can't read, one without a price, a kind that no mark is for (found by the check before 0.31.0: a reroll that rolled 1, worth 131 Chaos, got an
# Alchemy, because the game writes "an additional time" then)
some = {reroll: ["keep", "app"], gold: ["dead", "app"], rares: ["dead", "app"], sooner: ["open", "app"], omens: ["dead", "app"]}; judge = dict(marks=some, opts=dict(regal=False, rolls=ROLLS, need=2, need_rare=2))
out, g, h, heard, run = play([blue(gold, reroll)], **judge); check(not g.order and run.stats["sell"] == 1 and out[1].startswith("1 to sell"), (out, g.order))
out, g, h, heard, run = play([blue(gold, sooner), blue(gold, omens)], **judge); check(g.order == ["alch"] and len(g.items[XY(2)[(0, 0)]].mods) == 2 and run.stats["left"] >= 1 and "no price yet" in out[1] and heard.cells[(0, 0)] == "sel", (out, g.order))
class Odd(Tab):
    def text(s): return super().text().replace("Gold found", "Something New found").replace(ROWS[ID(gold)]["name"], "Unheard-of")
odd = Odd(rarity="Magic", mods=[ID(gold), ID(omens)]); out, g, h, heard, run = play([odd], **judge); check(not g.order and "can't tell for sure" in out[1] and run.stats["bench"] == 0, (out, g.order))
out, g, h, heard, run = play([Tab("Expedition Tablet") for _ in range(5)], **judge); check(g.order.count("alch") == 0 and g.order.count("aug") == 5 and "no mark is for" in out[1] and run.stats["bench"] == 0, (out, g.order))
out, g, h, heard, run = play([blue(gold, sooner), blue(gold, omens)], dry=True, **judge); check("1 bad, 1 to look at yourself" in out[1], out)
# marked by hand without any prices: what has no mark is Dead, as the list shows it
out, g, h, heard, run = play([blue(gold, sooner)], marks={omens: ["keep", "me"]}, opts=dict(regal=False, rolls=ROLLS)); check(g.order == ["alch"], (out, g.order))
# one good affix is enough for a blue tablet, two for one after an Alchemy: a good blue one stays good after its Regal and its Exalted Orb
out, g, h, heard, run = play([blue(gold, omens) for _ in range(10)], marks={gold: ["want", "me"]}, opts=dict(need=1, need_rare=2, rolls=ROLLS))
check(g.order.count("exalt") == 10 and (run.stats["sell"], run.stats["bench"]) == (10, 0), (out, run.stats))
# (second check before 0.31.0) the same tab once more: nobody can see any more where a rare one with four came from, so it isn't called bad. One with three gets its Exalted Orb and stays good
again = dict(marks={gold: ["want", "me"]}, opts=dict(need=1, need_rare=2, rolls=ROLLS))
out2, g2, h2, heard2, run2 = play([rare(*[k for k in t]) for t in ((gold, omens, sooner, rares),) * 5], **again); check((run2.stats["bench"], run2.stats["left"]) == (0, 5) and "came from a Regal or an Alchemy" in out2[1] and not g2.order, (out2, run2.stats))
out2, g2, h2, heard2, run2 = play([rare(gold, omens, sooner) for _ in range(5)], **again); check((g2.order, run2.stats["sell"], run2.stats["bench"]) == (["exalt"] * 5, 5, 0), (out2, run2.stats, g2.order))
# an Alchemy that can't make a good one isn't used: one "Want" is never two
out2, g2, h2, heard2, run2 = play([blue(omens, sooner) if W.by_key[omens]["kind"] != W.by_key[sooner]["kind"] else blue(rares, omens) for _ in range(10)], **again)
check(not g2.order and run2.stats["bench"] == 10 and "No Alchemy" in out2[1], (out2, g2.order))
out2, g2, h2, heard2, run2 = play([blue(rares, omens) for _ in range(10)], marks={gold: ["want", "me"], sooner: ["want", "me"]}, opts=again["opts"]); check(g2.order == ["alch"] * 10 and "No Alchemy" not in out2[1], (out2, g2.order))
# the game's own ending of a modifier that never changes doesn't hide it
class Fixed(Tab):
    def text(s): return re.sub(r"(?m)^(.*(?:Gold|Omens).*)$", "\\1 \u2014 Unscalable Value", super().text())
for b in ("Ritual Tablet",): check(set(TB.look(Fixed(b, "Magic", [ID(gold), ID(omens)]).text(), W, (0, 0), ROLLS).have) == {gold, omens}, Fixed(b, "Magic", [ID(gold), ID(omens)]).text())
check(all(TB.affix({"affix": W.by_key[k]["kind"], "name": "", "lines": [rolled(W.by_key[k]["tiers"][0]["text"].split(" / ")[0], 1) + " \u2014 Unscalable Value"]}, W, ROLLS["Temple Tablet"]) == k for k in ROLLS["Temple Tablet"]), "without a name, too")
# a tablet is never gone: a cell that looks empty after an orb is read again, and one that stays unreadable is told
class Blink(Hands):
    bad = 0
    def copy(s, spot, sure=False): return "" if s.g.lefts and s.bad == (2 if sure else 1) or s.g.lefts and s.bad == 2 else super().copy(spot, sure)
real_hands, Hands, Blink.bad = Hands, Blink, 1
out, g, h, heard, run = play([Tab() for _ in range(3)], opts=dict(rolls=ROLLS)); check(sum(run.stats[k] for k in ("sell", "bench", "left")) == 3 and not run.lost, (out, run.stats))
Hands = real_hands
# without the Atlas passives the game takes no Regal: that is said once, nothing is lost, and the rest goes on
out, g, h, heard, run = play([blue(gold, rares) for _ in range(12)] + [Tab() for _ in range(6)], passives=False)
check("regal" not in g.order and "Atlas" in out[1] and all(t.rarity == "Magic" for t in g.items.values()) and run.stats["sell"] >= 12, (out, g.order))
# in the game on 30 Dec 2026: Regal and Alchemy both refused ("You must unlock an Atlas Passive Skill to use this item on a Tablet."). Both are named, and it isn't taken for missed clicks: the waits stay as they are
check(not h.slow and "no Regal Orb and no Orb of Alchemy" in out[1] and "You must unlock an Atlas Passive Skill to use this item on a Tablet" in out[1], (h.slow, out))
check(g.lefts < 60, ("it doesn't try them all", g.lefts))
out, g, h, heard, run = play([blue(gold, rares) for _ in range(12)], fourth=False); check(g.order.count("regal") == 12 and "exalt" not in g.order and "Atlas" in out[1] and run.stats["sell"] == 12, out)
# out of an orb: what the other orbs can do is still done, and a tablet with one modifier never gets an Alchemy for that
out, g, h, heard, run = play([Tab() for _ in range(20)], ORBS(trans=40, aug=5, regal=20, exalt=20, alch=20))
check(g.order.count("aug") == 5 and "Orbs of Augmentation" in out[1] and run.stats["left"] == sum(len(t.mods) == 1 and not any(marks.get(k) for k in TB.look(t.text(), W, 0).have) for t in g.items.values()), (out, run.stats))
check(all(len(t.mods) == 1 or t.rarity == "Rare" for t in g.items.values()) and g.order.count("alch") <= 5 and sum(len(t.mods) == 1 for t in g.items.values()) >= 5, ("unfinished ones stay blue with one modifier", g.order))
# an orb whose roll shows late: it looks as if the game took none. The tablet is read again, and the orb counts
class Slow(Hands):
    late = {1, 3}
    def after(s, spot, before): s.n = getattr(s, "n", 0) + 1; now, new = super().after(spot, before); return (before, False) if s.n in s.late else (now, new)
real_hands, Hands = Hands, Slow
out, g, h, heard, run = play([Tab() for _ in range(6)]); check(all(len(t.mods) == 4 for t in g.items.values()) and run.stats["trans"] == g.order.count("trans") == 6 and run.stats["left"] == 0, (out, run.stats, g.order))
out, g, h, heard, run = play([Tab()]); check(run.stats["trans"] == 1 and len(next(iter(g.items.values())).mods) == 4, (out, run.stats))
Hands = real_hands
out, g, h, heard, run = play([Tab() for _ in range(4)], ORBS(aug=5)); check(not g.order and run.stats["left"] == 4 and "Orbs of Transmutation" in out[1], out)
# a better orb is never used in place of the plain one
stacks = {(1000, 9): ["Perfect Orb of Transmutation", 5], (1001, 9): ["Greater Exalted Orb", 3], (1002, 9): ["Orb of Transmutation", 40]}
out, g, h, heard, run = play([Tab() for _ in range(3)], stacks); check(g.stacks[(1000, 9)][1] == 5 and g.stacks[(1001, 9)][1] == 3 and g.order == ["trans"] * 3, g.stacks)
# Pause in the middle: the orb is let go, and what the player changed meanwhile is read before the next orb
def swap(): g_ = play.g; s = XY(20)[(0, 3)]; g_.items[s] = blue(omens, rares)
class Remember(Game):
    def __init__(s, *a, **k): super().__init__(*a, **k); play.g = s
Game = Remember
out, g, h, heard, run = play([Tab() for _ in range(20)], pauses=[(5, swap), (33, lambda: None)]); check(out[0] == "DONE" and all(len(t.mods) == 4 for t in g.items.values()) and {ID(omens), ID(rares)} <= set(g.items[XY(20)[(0, 3)]].mods), "his own tablet kept its two")
Game = real_game
# without Shift (a skill is on that key): a right-click for every orb, each one looked at, still one kind after the other
out, g, h, heard, run = play([Tab() for _ in range(15)], hold=False); check(g.rights == len(g.order) and "".join(k[0] for k in g.order).startswith("t" * 15 + "a" * 15) and all(len(t.mods) == 4 for t in g.items.values()), (g.rights, len(g.order)))
# a dry run clicks nothing and says what there is
out, g, h, heard, run = play([Tab(), blue(gold), blue(gold, rares), blue(sooner, gold), None], dry=True, opts=dict(need=2)); check(not g.lefts and not g.rights and out[0] == "DRY RUN DONE" and h.moved, out)
check(all(x in out[1] for x in ("1 white", "1 with one modifier", "1 good", "1 bad")), out)
out, *_ = play([None, None]); check(out[0] == "NO TABLETS", out)

# ---------------------------------------------------------------- what the prices say
S = lambda **k: TB.suggest(**dict(dict(low=5, sellers=8, plain=2, limit=10, fixed=False), **k))
check([S(low=25), S(low=10), S(low=5), S(low=4), S(low=3.9), S(low=2)] == ["keep", "keep", "want", "want", "dead", "dead"], "above the player's price, clearly above any tablet, about the same")
check(S(low=2, limit=1) == S(low=3, limit=1) == "dead" and S(low=4, limit=1) == "keep", "a limit below what any tablet asks (2 Chaos, 30 Dec 2026) doesn't make every affix one to keep")
check(S(sellers=2) is None and S(low=None) is None and S(fixed=True) is None and S(plain=None) is None and S(low=25, plain=None) is None, "unknown stays unknown")
now = 1_000_000.0
book = {"league": "X", "affixes": {omens: {"at": now, "low": 40, "n": 9}, gold: {"at": now, "low": 1, "n": 9}, rares: {"at": now, "low": 50, "n": 1}, reroll: {"at": now, "low": 9, "n": 6}}, "plain": {b: {"at": now, "low": 1.5, "n": 10} for b in TB.TYPES}}
got = TB.suggestions(book, W, POOL, 20); check(got[omens] == "keep" and got[gold] == "dead" and got[reroll] == "want" and rares not in got and sooner not in got, got)
# a search for any Ritual Tablet finds over 100,000 and the site doesn't sort them all: 2 Chaos on 30 Dec 2026, while those with an affix only they have asked 1. A tablet with an affix is one of its kind, so its kind asks no more
low_ = dict(book, affixes=dict(book["affixes"], **{sooner: {"at": now, "low": 0.5, "n": 9}, reroll: {"at": now, "low": 1.2, "n": 6}}), plain={"Ritual Tablet": {"at": now, "low": 2.0, "n": 10}})
check(TB.suggestions(low_, W, POOL, 20).get(reroll) == "want" and TB.suggestions(low_, W, POOL, 20)[sooner] == "dead", TB.suggestions(low_, W, POOL, 20)); low_["affixes"][sooner]["n"] = 1
check(TB.suggestions(low_, W, POOL, 20).get(reroll) == "dead", "one seller says nothing about the kind, either"); low_["plain"] = {}
check(reroll not in TB.suggestions(low_, W, POOL, 20), "without a price for the kind there is no mark")
mine = {gold: ["want", "me"], omens: ["dead", "me"], reroll: ["keep", "app"], rares: ["want", "app"]}
new = TB.use_suggestions(mine, got, [gold, omens, reroll, rares, sooner]); check(new == {gold: ["want", "me"], omens: ["dead", "me"], reroll: ["want", "app"], rares: ["open", "app"], sooner: ["open", "app"]}, ("his own marks stay as they are, and no price is no mark, not Dead", new))
check(TB.mark_of(new, sooner) == "open" and TB.mark_of(new, "x") == "dead" and not TB.verdict((sooner, rares), new, 1).keep, "open is neither good nor bad")
aged = json.loads(json.dumps(book)); aged["affixes"][gold]["at"] = now - 4 * 86400; check(set(TB.fresh(aged, now)["affixes"]) == set(book["affixes"]) - {gold} and not TB.fresh(aged, now + 9 * 86400)["plain"], "prices older than three days mark nothing")
todo = TB.to_ask(book, W, POOL, "X", now + 3600, "Ritual Tablet"); check(omens not in [k for _w, k in todo] and ("affix", sooner) in todo and ("plain", "Ritual Tablet") not in todo and len(todo) == 82, len(todo))
check(len(TB.to_ask(book, W, POOL, "X", now + 90000, "Ritual Tablet")) == 94 == len(TB.to_ask(book, W, POOL, "Y", now + 3600, "Ritual Tablet")) == len(TB.to_ask({}, W, POOL, "X", now, "Ritual Tablet")), "asked again after a day, and in another league")
# first what only the kind on the page has, then what every tablet can have (suffixes before prefixes), so that after 34 answers its list is whole; then the other kinds
first = TB.to_ask({}, W, POOL, "X", now, "Ritual Tablet"); mine_ = set(TB.can_roll(W, POOL, "Ritual Tablet")); shared = set.intersection(*(set(TB.can_roll(W, POOL, b)) for b in TB.TYPES)); own_ = mine_ - shared; n_ = len(own_)
check(first[0] == ("plain", "Ritual Tablet") and {k for _w, k in first[1:1 + n_]} == own_ and omens in own_ and (n_, len(shared)) == (9, 24), ("its own first", n_, len(shared)))
check({k for _w, k in first[1 + n_:34]} == shared and [k.split("|")[0] for _w, k in first[1 + n_:34]] == ["suffix"] * 11 + ["prefix"] * 13 and first[34][0] == "plain", ("then what every kind has", first[34]))
check(TB.load_book("no such file") == {"league": "", "affixes": {}, "plain": {}}, "no file yet")
import tempfile
p = os.path.join(tempfile.mkdtemp(), "t.json"); TB.save_book(p, book); check(TB.load_book(p) == json.loads(json.dumps(book)), "kept"); open(p, "w").write("[1"); check(TB.load_book(p)["affixes"] == {}, "a broken file is no file")
for junk in ('{"affixes": 3}', '{"league": 5, "affixes": {"x": 1, "y": {"at": "soon", "low": "a lot", "n": null}}, "plain": []}', "null"):
    open(p, "w").write(junk); b_ = TB.load_book(p); TB.suggestions(b_, W, POOL, 20); TB.to_ask(b_, W, POOL, "X", now, "Ritual Tablet"); check(isinstance(b_["affixes"], dict), junk)
# the searches: only full tablets, cheapest first, one price a seller; every modifier has one on the trade site, also where its words differ
import poe2_trade as TR
SITE = [("explicit.gold", "#% increased Gold found in Map (Gold Piles)"), ("explicit.omen", "Ritual Favours in Map have #% increased chance to be Omens"), ("explicit.again", "Ritual Altars in Map allow rerolling Favours an additional time"),
        ("explicit.cost", "Rerolling Favours at Ritual Altars in Map costs #% increased Tribute"), ("explicit.shrine1", "Map contains an additional Shrine"), ("explicit.shrine2", "Map contains an additional Shrine"), ("explicit.fast", "Delirium Fog in Map dissipates #% faster"),
        ("explicit.never", "Delirium Fog in your Maps never dissipates"), ("explicit.sentry", "Expeditions contain 1 Additional Verisium Sentry in Map"), ("explicit.box", "Map contains # additional Strongboxes"), ("explicit.buried", "Expeditions contain 1 buried Strongbox in Map"), ("pseudo.pseudo_number_of_uses_remaining", "# uses remaining (Tablets)")]
IDX = TR.StatIndex({"entries": [{"id": i, "text": t, "type": i.split(".")[0]} for i, t in SITE]})
key = lambda words: next(f["key"] for f in W.fams if words in f["text"])
for words, ids in (("Gold found", ["explicit.gold"]), ("to be Omens", ["explicit.omen"]), ("allow rerolling", ["explicit.again"]), ("Rerolling Favours at Ritual Altars in Map costs", ["explicit.cost"]), ("(1-2) additional Shrines", ["explicit.shrine1", "explicit.shrine2"]),
                   ("dissipates (20-30)% slower", ["explicit.fast"]), ("Verisium Sentries", ["explicit.sentry"]), ("buried Strongboxes", ["explicit.buried"]), ("reappear", [])):
    check(sorted(TB.site_ids(W.by_key[key(words)], IDX)) == sorted(ids), (words, TB.site_ids(W.by_key[key(words)], IDX)))
# the site has "an additional Strongbox" twice: the one every tablet can have, and the Overseer Tablet's own (its other words there: "Areas with Powerful Map Bosses contain ..."). On 30 Dec 2026 the
# first was looked up with the second's search: 17.8 Chaos
REAL = [("explicit.stat_3240183538", "Area contains an additional Strongbox"), ("explicit.stat_3240183538", "Map contains # additional Strongboxes"), ("explicit.stat_3040603554", "Areas with Powerful Map Bosses contain an additional Strongbox"),
        ("explicit.stat_3040603554", "Map contains an additional Strongbox"), ("explicit.stat_1468737867", "Area contains an additional Shrine"), ("explicit.stat_1468737867", "Map contains an additional Shrine"),
        ("explicit.stat_3042527515", "Areas with Map Powerful Map Bosses contain an additional Shrine"), ("explicit.stat_3042527515", "Map contains an additional Shrine"), ("explicit.stat_358129101", "Area contains # additional Azmeri Spirit"),
        ("explicit.stat_358129101", "Map contains # additional Azmeri Spirit"), ("explicit.stat_775597083", "Areas with Powerful Map Bosses contain an additional Azmeri Spirit"), ("explicit.stat_775597083", "Map contains an additional Azmeri Spirit"),
        ("explicit.stat_395808938", "Area contains an additional Essence"), ("explicit.stat_395808938", "Map contains an additional Essence"), ("explicit.stat_2162684861", "Areas with Powerful Map Bosses contain an additional Essence"),
        ("explicit.stat_2162684861", "Map contains an additional Essence"), ("explicit.stat_1070816711", "Map contains an additional Abyss"), ("explicit.stat_3490187949", "Map contains # additional Abysses")]
R_ = TR.StatIndex({"entries": [{"id": i, "text": t, "type": "explicit"} for i, t in REAL]}); fam_ = lambda name: next(f for f in W.fams if f["key"].split("|")[1] == name)
for name, ids in dict(MapAdditionalStrongbox="3240183538", MapBossAdditionalStrongbox="3040603554", MapAdditionalShrine="1468737867", MapBossAdditionalShrine="3042527515", MapAdditionalAzmeriWisp="358129101", MapBossAdditionalSpirit="775597083",
                      MapAdditionalEssence="395808938", MapBossAdditionalEssence="2162684861", AbyssAdditionalChance="1070816711 3490187949").items():
    check(sorted(TB.site_ids(fam_(name), R_)) == sorted("explicit.stat_" + i for i in ids.split()), (name, TB.site_ids(fam_(name), R_)))
q = TB.price_query(IDX, W.by_key[omens]); check('"explicit.omen"' in json.dumps(q) and TB.USES in json.dumps(q) and q["sort"] == {"price": "asc"} and "type" not in q["query"] and TR.cost(q) <= TR.ROOM, (q, TR.cost(q)))
check([f for g_ in q["query"]["stats"] for f in g_["filters"] if f["id"] == TB.USES][0]["value"] == {"min": 10}, "10 uses left: a tablet with one use says nothing about the price")
q = TB.price_query(IDX, W.by_key[key("(1-2) additional Shrines")]); check([g_["type"] for g_ in q["query"]["stats"]] == ["and", "count"] and TR.cost(q) <= TR.ROOM, (q, TR.cost(q)))
one = lambda q: TR.one_per_seller(q); check(TR.cost(one(TB.price_query(IDX, W.by_key[omens]))) <= TR.ROOM and [k for k, x in TR.slims(one(q), TR.ROOM) if TR.cost(x) <= TR.ROOM and TB.USES in json.dumps(x)], "small enough for the trade site without a login, also for one with two ids")
q = TB.price_query(IDX, base="Ritual Tablet"); check(q["query"]["type"] == "Ritual Tablet" and TR.cost(q) <= TR.ROOM, q); check(TB.price_query(IDX, W.by_key[sooner]) is None, "not on the site: no search")
class Client:
    """The trade client: what a search finds. n: how many were asked."""
    def __init__(s, answer): s.answer, s.n = answer, 0
    def prices(s, q, league): s.n += 1; return s.answer(q)
ex = lambda *v: (len(v), [{"amount": x, "currency": "exalted"} for x in v])
conv = lambda p: p["amount"] / 30 if p["currency"] == "exalted" else None
r = TB.ask(Client(lambda q: ex(10, 20, 30, 40, 50, 900)), "X", IDX, W, ("affix", omens), conv); check(r["low"] == 1 and r["n"] == 6 and not r.get("fixed"), r)
r = TB.ask(Client(lambda q: ex()), "X", IDX, W, ("affix", omens), conv); check(r["low"] is None and r["n"] == 0, r)
r = TB.ask(Client(lambda q: ex()), "X", IDX, W, ("affix", sooner), conv); check(r["low"] is None and r["none"], ("the site doesn't know it", r))
r = TB.ask(Client(lambda q: (9, [{"amount": 1, "currency": "wisdom"}] * 9)), "X", IDX, W, ("affix", omens), conv); check(r["low"] is None and r["fixed"], ("priced in something odd", r))
r = TB.ask(Client(lambda q: ex(10, 20)), "X", IDX, W, ("affix", omens), None); check(r["low"] is None, "no rates: unknown, not a guess")

# ---------------------------------------------------------------- Orb of Chance
U = CH.Uniques()
check("Mageblood" in U.on("Utility Belt")[0] and "Headhunter" in U.on("Heavy Belt")[0] and "Waistgate" in U.on("Heavy Belt")[0], U.on("Heavy Belt"))
check("Ingenuity" in U.on("Utility Belt")[1] and "Ingenuity" not in U.on("Utility Belt")[0], ("only from its boss", U.on("Utility Belt"))); check(U.on("Nonsense") == ([], []), "a base without one")
class Wide(Hands):
    """Both cells of a belt show the same belt."""
    def __init__(s, game, own, hold=True): super().__init__(game, hold); s.own = own
    def at(s, spot): return s.own.get(spot, spot)
    def copy(s, spot, sure=False): return super().copy(s.at(spot), sure)
    def use(s, spot): super().use(s.at(spot))
def chance(row, size="belts", stacks=None, limit=999, hold=True, pauses=(), things=None, dry=False, spoil=None, **game):
    wide = 2 if size == "belts" else 1
    items, own, cells, c = {}, {}, {}, 0
    for it in row:
        w = wide if it else 1
        if c % 24 + w > 24: cells[(c // 24, 23)] = (330, 500 + 10 * (c // 24)); c += 1                 # a belt doesn't fit there
        for k in range(w):
            cells[(c // 24, c % 24)] = spot = (100 + 10 * (c % 24), 500 + 10 * (c // 24)); own[spot] = (100 + 10 * ((c - k) % 24), 500 + 10 * (c // 24)); c += 1
        if it: items[own[spot]] = it
    g = Game(items, stacks or ORBS(chance=[10] * 30), **game); h, heard = Wide(g, own, hold), Heard(); h.pauses = list(pauses)
    run = CH.Run(h, cells, RO.sort_stacks(list(g.stacks), h), size, limit, heard)
    found = run.read()
    if spoil: spoil(g)
    out = (run.rehearse if dry else run.work)(found) if found else ("NOTHING", "")
    check(not g.held and not g.down and not g.lifted, ("nothing on the mouse and Shift is up", out, g.lifted))
    return out, g, h, heard, run, found
out, g, h, heard, run, found = chance([White() for _ in range(60)], hit=lambda n: n in (7, 33))
check(len(found) == 60 and g.chanced == 60 and out[0] == "DONE" and (run.stats["used"], run.stats["hits"], run.stats["gone"]) == (60, 2, 58), (out, run.stats))
check([u.name for u in run.uniques] == ["Mageblood"] * 2 and sorted(heard.cells.values()).count("hit") == 4 and g.rights == 6, ("both cells of a unique are green, one right-click for each stack", g.rights))
check(g.copies < 60 + 60 + 60 + 40, ("a belt is read once, not once for each of its cells", g.copies))
row = [None, White(), None, None, White(), White(), None, White()]; out, g, h, heard, run, found = chance(row); check(len(found) == 4 == g.chanced, "belts that don't start in an even column")
# only white ones of the kind he picked
row = [White(), White(rarity="Magic"), White("Heavy Belt"), White(rarity="Unique", name="Mageblood"), White("Gold Ring", "Rings"), White(rarity="Rare", name="Doom Loop")]
out, g, h, heard, run, found = chance(row, size="belts"); check(g.chanced == 2 and len(g.items) == 4, (g.items, heard.logs)); check(any("magic" in x for x in heard.logs) and any("Rings" in x for x in heard.logs), heard.logs)
out, g, h, heard, run, found = chance([White("Gold Ring", "Rings"), White("Stellar Amulet", "Amulets"), White("Ruby", "Jewels"), None], size="small"); check(g.chanced == 2 and list(g.items.values())[0].cls == "Jewels", "rings and amulets")
row = [White(cls="Tablet"), White("Time-Lost", "Relics")]; check(not chance(row)[-1], "nothing for it here")
# the limit counts orbs that were used; the rest stays white
out, g, h, heard, run, found = chance([White() for _ in range(50)], limit=37); check(g.chanced == 37 and len(g.items) == 13 and "37" in out[1], out)
out, g, h, heard, run, found = chance([White() for _ in range(50)], limit=5, miss={2, 3}); check(g.chanced == 5, ("missed clicks don't count", g.chanced))
for seed in range(50):
    r_ = random.Random(seed); miss = {r_.randint(1, 60) for _ in range(r_.randint(0, 12))}; lim = r_.randint(1, 50)
    out, g, h, heard, run, found = chance([White() if r_.random() < .8 else None for _ in range(45)], limit=lim, miss=miss, hit=lambda n: n % 9 == 4, stacks=ORBS(chance=[r_.randint(1, 10) for _ in range(12)]))
    check(g.chanced == run.stats["used"] <= lim and run.stats["hits"] == len(run.uniques) == sum(x.rarity == "Unique" for x in g.items.values()), (seed, run.stats, g.chanced))
    check(g.chanced == min(lim, len(found), sum(s_[1] for s_ in ORBS(chance=[]).values()) or 10 ** 9) or "Out of" in out[1], (seed, out, g.chanced, lim, len(found)))
out, g, h, heard, run, found = chance([White() for _ in range(50)], stacks=ORBS(chance=[10, 4])); check(g.chanced == 14 and "Out of Orbs of Chance" in out[1], out)
# a hanging game: a belt's left half looked empty at first, so its right half was taken for a belt of its own
class Again(Wide):
    def each(s, cells, spot): yield from cells; yield from [c for c in cells if spot(c) in s.blind_at]
    def copy(s, spot, sure=False):
        if not sure and spot in s.blind_at and spot not in s.once: s.once.add(spot); return ""
        return super().copy(spot, sure)
    blind_at, once = {(120, 500)}, set()
real_wide, Wide = Wide, Again
out, g, h, heard, run, found = chance([White() for _ in range(12)]); check(len(found) == 12 == g.chanced and [x.cells[0][1] for x in found] == list(range(0, 24, 2)), [x.cells for x in found])
Wide = real_wide
# another tab was opened after the list was read: nothing is used
def other(g):
    for s in list(g.items): g.items[s] = White("Heavy Belt")
out, g, h, heard, run, found = chance([White() for _ in range(30)], spoil=other); check(g.chanced == 0 and out[0] == "OTHER ITEMS", out)
def one(g): g.items[sorted(g.items)[0]] = White(rarity="Rare", name="Doom Loop")
out, g, h, heard, run, found = chance([White() for _ in range(30)], spoil=one); check(sum(x.rarity == "Rare" for x in g.items.values()) == 1, "and one he swapped is left alone")
# Shift can't be held: this page doesn't run, because a missed right-click would pick the item up
check(CH.NEEDS_SHIFT and "Shift" in CH.NEEDS_SHIFT, "it says why")
out, g, h, heard, run, found = chance([White() for _ in range(9)], dry=True); check(not g.lefts and not g.rights and out[0] == "DRY RUN DONE" and h.moved, out)
out, g, h, heard, run, found = chance([White() for _ in range(24)], pauses=[(9, lambda: None)]); check(g.chanced == 24, out)

# ---------------------------------------------------------------- finding the orbs in the inventory
g = Game({(5, 5): Tab()}, {(1, 1): ["Orb of Chance", 10], (2, 1): ["Regal Orb", 3], (3, 1): ["Perfect Exalted Orb", 2], (4, 1): ["Orb of Augmentation", 0]}); h = Hands(g)
found = RO.find(h, {(0, 0): (1, 1), (0, 1): (2, 1), (0, 2): (3, 1), (0, 3): (4, 1), (1, 0): (5, 5), (1, 1): (9, 9)}, RO.TABLET); check(found == {(0, 1): ("regal", 3)}, found)
check(RO.find(h, {(0, 0): (1, 1), (0, 1): (2, 1)}, ("chance",)) == {(0, 0): ("chance", 10)}, "each page looks for its own")
print(f"OK: {ok} checks")
