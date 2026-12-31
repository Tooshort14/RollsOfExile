"""Tablets: which ones are worth keeping, which orb each one gets next, and what the affixes ask for on the trade site. No window and no clicks: the Tablets page in poe2_roller.py shows it
and lends the run its hands. In the Safe edition there is no run: the page has the prices and the marks, and Judge.advise() says what a tablet is that the player copied. How players roll them (the owner and another player, 30 Dec 2026): Transmutation and Augmentation on every one, then look. A good one is sold blue, or gets a
Regal and maybe an Exalted Orb. A bad one gets an Orb of Alchemy, or goes to 3-to-1 at the Forgemaster's Bench. Nobody spends Chaos Orbs on tablets.

An affix is marked "Always keep" (one is enough), "Want" (it takes a number of them) or nothing (dead). The marks are {affix: ["keep" / "want" / "dead", "me" / "app"]} in the settings: what the player
marked himself is never changed by the prices."""
import json
import os
import re
from collections import Counter, namedtuple

import poe2_affixes as AX
import poe2_rounds as RO
import poe2_trade as TR

TYPES = ["Abyss Tablet", "Breach Tablet", "Delirium Tablet", "Expedition Tablet", "Irradiated Tablet", "Overseer Tablet", "Ritual Tablet", "Temple Tablet"]
FULL = 4                      # modifiers on a rare tablet, with the Atlas passives that allow them
NEW = 10                      # uses on a new tablet
Verdict = namedtuple("Verdict", "keep always wanted")
Advice = namedtuple("Advice", "kind head more tablet")        # kind: "keep", "next" (not finished), "bad", "ask" (the app can't tell), "none" (nothing to say)


class Tablet:
    """One copied cell. n: how many prefixes and suffixes, have: those the app knows. why: the reason no orb goes on it ("" when one can)."""

    def __init__(self, cell):
        self.cell, self.base, self.rarity, self.n, self.have, self.uses, self.why, self.text = cell, "", "", 0, [], None, "", ""
        self.alched = False


def _words_of(W):
    """({(side, words): the affixes that read like this}, {(side, name): those called this}) of the tablets' list, worked out once."""
    if not hasattr(W, "tablet_words"):
        words, names = {}, {}
        for f in W.fams:
            for t in f["tiers"]:
                for part in t["text"].split(" / "):
                    words.setdefault((f["kind"], TR.loose(part)), []).append(f["key"])
                names.setdefault((f["kind"], (t["name"] or "").strip().lower()), []).append(f["key"])
        W.tablet_words = words, names
    return W.tablet_words


def affix(block, W, can):
    """The affix one prefix or suffix of a tablet is, or None when that isn't sure. can: those its kind of tablet has. A roll of 1 has other words, "an additional time" for "(1-3) additional times",
    and then an Overseer Tablet's own Strongbox reads like the one every tablet has: the name in front of it tells ("of Compartments", "of the Antiquarian")."""
    words, names = _words_of(W)
    side = (block["affix"] or "").lower()
    fits = lambda keys: list(dict.fromkeys(k for k in keys if can is None or k in can))
    called = fits(names.get((side, (block["name"] or "").strip().lower()), ()))
    found = fits(k for line in block["lines"] for k in words.get((side, TR.loose(line)), ()))
    if len(found) > 1:
        found = [k for k in found if k in called]
    if not found and len(called) == 1 and (block["name"] or "").strip():
        found = called
    return found[0] if len(found) == 1 else None


def look(text, W, cell, rolls=None):
    """What is in this cell. W: the tablets' modifiers (poe2_tools.MapMods). rolls: {kind of tablet: the affixes it can have}."""
    t, info = Tablet(cell), AX.parse_item(text)
    t.text, t.rarity = text, (info["rarity"] or "").lower()
    if info["item_class"] != "Tablet":
        t.why = "not a tablet"
        return t
    head = "\n".join((text or "").split("--------")[0].splitlines())
    t.base = next((b for b in TYPES if b in head), "")
    m = re.search(r"^(\d+) uses? remaining", text, re.M)
    t.uses = int(m.group(1)) if m else None
    lines = {l.strip() for l in text.splitlines()}
    if t.rarity == "unique":
        t.why = "unique"
    elif any(l.startswith("Unidentified") for l in lines):
        t.why = "not identified"
    else:
        t.n = len(info["blocks"])
        t.have = [k for k in (affix(b, W, (rolls or {}).get(t.base)) for b in info["blocks"]) if k] if info["blocks"] else W.read(text)["have"]
        t.why = next((w for w in ("corrupted", "mirrored", "sanctified") if w.title() in lines), "")
    return t


def mark_of(marks, key):
    """"keep", "want", "dead" (also without any mark: the list shows it like that) or "open": the prices were used for the marks, and this one has none."""
    m = marks.get(key)
    return m if isinstance(m, str) else m[0] if m else "dead"


def verdict(have, marks, need):
    """Is a tablet with these affixes one to keep? One "always keep" is enough, else `need` that are wanted (an "always keep" is wanted, too)."""
    always = [k for k in have if mark_of(marks, k) == "keep"]
    wanted = [k for k in have if mark_of(marks, k) in ("keep", "want")]
    return Verdict(bool(always) or bool(wanted) and len(wanted) >= need, always, wanted)


def can_roll(W, pool, base):
    """The affixes this kind of tablet can have, prefixes first, in the order of the list."""
    ids = {r[1] for side in ("prefix", "suffix") for r in pool.data["Tablet"].get(base, {}).get(side, [])}
    return [f["key"] for f in sorted(W.fams, key=lambda f: f["kind"]) if any(t["id"] in ids for t in f["tiers"])]


def reachable(W, marks, need, need_rare):
    """(can a blue tablet be good with these marks, can a rare one with four). A blue one has one prefix and one suffix, a rare one two of each."""
    sides = Counter(W.by_key[k]["kind"] for k in marks if k in W.by_key and mark_of(marks, k) == "want")
    keep = any(mark_of(marks, k) == "keep" for k in marks)
    most = lambda each: sum(min(each, n) for n in sides.values())
    return keep or 0 < need <= most(1), keep or 0 < need_rare <= most(2)


class Judge:
    """Is a tablet good by the player's marks, and can the app tell at all? A run (below) asks that before every orb, and advise() says it about one tablet that the player copied and rolls by hand.
    opts: need, need_rare and rolls, as for a run."""
    raised = frozenset()                                       # nobody saw what was done to a copied tablet: a run knows it

    def __init__(self, W, marks, opts):
        self.W, self.marks, self.opts, self.rolls = W, marks, opts, opts.get("rolls")

    def good(self, t):
        """By the number for blue ones, also for a rare one that came from a Regal: this run did it, or it has three."""
        need = self.opts["need_rare"] if t.rarity == "rare" and (t.alched or t.n >= FULL and t.cell not in self.raised) else self.opts["need"]
        return verdict(t.have, self.marks, need).keep

    def unsure(self, t):
        """Why nobody can call this one bad, or "". An Alchemy wipes what is on it and three to one uses it up, so neither is for a tablet with something on it that the app can't judge: "read" a modifier
        it doesn't know, "price" one without a price and without a mark, "blue" a rare one with four that is only good by the number for blue ones (after a Regal in a run before this one, or after an Alchemy:
        nobody can see that), "kind" no mark can make this kind of tablet good."""
        if self.good(t):
            return ""
        if t.n > len(t.have):
            return "read"
        if any(mark_of(self.marks, k) == "open" for k in t.have):
            return "price"
        if t.rarity == "rare" and not t.alched and verdict(t.have, self.marks, self.opts["need"]).keep:
            return "blue"
        return "" if any(self._hope(t.base)) else "kind"

    def _hope(self, base):
        """(can a blue one of this kind be good with these marks, can one after an Alchemy)"""
        can = self.marks if self.rolls is None else self.rolls.get(base, ())
        return reachable(self.W, {k: m for k, m in self.marks.items() if k in can}, self.opts["need"], self.opts["need_rare"])

    def _second(self, t):
        """Can a second modifier make this blue one good? Also when the one that would has no price and no mark yet."""
        side = {self.W.by_key[k]["kind"] for k in t.have}
        return any(mark_of(self.marks, k) == "open" or verdict(t.have + [k], self.marks, self.opts["need"]).keep
                   for k in (self.marks if self.rolls is None else self.rolls.get(t.base, ())) if self.W.by_key[k]["kind"] not in side)

    def advise(self, text):
        """What this copied tablet is, and what comes next: an Advice. None: it isn't a tablet."""
        t = look(text, self.W, None, self.rolls)
        say = lambda kind, head, *more: Advice(kind, head, " ".join(x for x in more if x), t)
        if t.why == "not a tablet":
            return None
        if t.why == "unique":
            return say("none", "Unique", "The marks are for blue and rare tablets.")
        if t.why == "not identified":
            return say("none", "Not identified", "Doryani does that for free. Then copy it again.")
        if t.rarity != "normal" and not t.n:
            return say("ask", "Can't tell: the copy doesn't name its modifiers", "Copy it with Ctrl+Alt+C.")
        shut, blue = f"It's {t.why}: no orb goes on it." if t.why else "", t.rarity == "magic"
        few = f"Only {t.uses} use{'s' * (t.uses != 1)} left: it sells for less than a new one." if (t.uses or NEW) < NEW else ""
        got, (hope, hope_rare) = verdict(t.have, self.marks, self.opts["need"]), self._hope(t.base)
        if self.good(t):
            return say("keep", "Keep: an \"Always keep\"" if got.always else f"Keep: {len(got.wanted)} \"Want\"", shut or (
                "An Orb of Augmentation adds a second modifier, and this one stays." if blue and t.n < 2 else "Sell it like this, or add a 3rd modifier with a Regal Orb (needs an Atlas passive)." if blue else
                "Sell it like this, or add a 4th modifier with an Exalted Orb (needs both Atlas passives)." if t.n < FULL else "Sell it."), few)
        if not any(mark_of(self.marks, k) in ("keep", "want") for k in self.marks):
            return say("ask", "No marks yet", "Mark at least one affix as \"Always keep\" or \"Want\".")
        why = self.unsure(t)
        if why == "kind":
            return say("ask", "Can't tell: your marks don't fit this kind", f"With them no {t.base or 'tablet of this kind'} can be good.")
        if t.rarity == "normal":
            return say("none", f"White, and {t.why}", shut) if shut else say("next", "White: no modifiers yet", "Use an Orb of Transmutation, then copy it again." if hope else
                                                                          "With your marks it takes four modifiers: use an Orb of Alchemy (needs an Atlas passive), then copy it again.", few)
        if blue and t.n < 2 and not shut and self._second(t):
            return say("next", "One more \"Want\" needed" if len(got.wanted) == self.opts["need"] - 1 > 0 else "Not finished: 1 of 2 modifiers", "Use an Orb of Augmentation, then copy it again.", few)
        if why == "read":
            return say("ask", "Can't tell: a modifier the app doesn't know", "Look at it yourself.")
        if why == "price":
            return say("ask", "Can't tell: this affix has no price yet and no mark", "Mark it yourself, or look up prices.")
        if why == "blue":
            return say("ask", "Can't tell: enough for a blue one only", "Is it from a Regal and an Exalted Orb? Then it's good. From an Alchemy? Then it's bad.")
        need = self.opts["need"] if t.n < FULL else self.opts["need_rare"]
        return say("bad", f"Bad, and {t.why}" if shut else "Bad: use it for 3 to 1", f"Only {len(got.wanted)} of {need} \"Want\"." if got.wanted else "", shut and shut + (" 3 to 1 doesn't take it either." if t.why != "sanctified" else ""),
                   "No second modifier can make it good." if blue and t.n < 2 and not shut else "",
                   "Or use an Orb of Alchemy (needs an Atlas passive): 4 new modifiers. Then copy it again." if blue and not shut and hope_rare else "")


class Run(Judge):
    """The whole tab, one kind of orb after the other. cells: {cell: spot}, opts: regal, exalt, alch (what the player wants done), need, need_rare (how many "want" on a blue tablet, and on one
    with four), rolls: {kind of tablet: the affixes it can have}. tell(kind, ...): "cell" cell state, "log" text, "stats" {}, "roll" orb before after, "unread" n, "step" what it is doing."""
    GROUPS = (("trans", "aug"), ("regal", "exalt"), ("alch",))
    DOING = {"trans": "Transmutation", "aug": "Augmentation", "regal": "Regal", "exalt": "Exalted", "alch": "Alchemy"}

    def __init__(self, hands, W, cells, stacks, marks, opts, tell):
        self.hands, self.W, self.cells, self.marks, self.opts, self.tell = hands, W, cells, marks, opts, tell
        self.sweeper = RO.Sweeper(hands, stacks)
        self.things, self.alched, self.no = {}, set(), {}          # no: {kind: "out" / "refused"}
        self.rolls, self.raised, self.lost = opts.get("rolls"), set(), set()          # raised: cells whose good tablet got a Regal or an Exalted Orb here, lost: those that couldn't be read any more
        self.seen, self.twice = {}, set()                          # {cell: its text at the last look}, the cells that said the same twice
        self.stats = dict({k: 0 for k in RO.TABLET}, items=0, sell=0, bench=0, left=0)

    # ---- what is there
    def scan(self, cells, count=False):
        """Reads these cells. count: the orbs of a round were just used on them."""
        before = {c: self.things.get(c) for c in cells}
        for cell in self.hands.each(list(cells), self.cells.get):
            self.hands.paused()
            self.tell("cell", cell, "work")
            text = self.hands.copy(self.cells[cell]) or (self.hands.copy(self.cells[cell], True) if before[cell] else "")         # no orb takes a tablet away: a cell that had one is read again
            t = look(text, self.W, cell, self.rolls) if text else None
            (self.lost.add if before[cell] and not text else self.lost.discard)(cell)
            (self.twice.add if text and self.seen.get(cell) == text else self.twice.discard)(cell)
            self.seen[cell] = text
            if t:
                t.alched = cell in self.alched and t.rarity == "rare"
                self.things[cell] = t
            else:
                self.things.pop(cell, None)
            self.tell("cell", cell, "empty" if not t else "skip" if t.why else "sel")
        if count:
            for cell in cells:
                self._count(before[cell], self.things.get(cell))
            self.tell("stats", dict(self.stats))

    def _count(self, old, new):
        """Which orbs did it, by what is on the tablet now."""
        if not old or not new or old.why or new.why:
            return
        used, more = Counter(), new.n - old.n
        if old.rarity == "normal" and new.rarity == "magic":
            used["trans"], used["aug"] = 1, int(new.n > 1)
        elif old.rarity == new.rarity == "magic":
            used["aug"] = max(0, more)
        elif new.rarity == "rare" and new.alched:
            used["alch"] = int(old.rarity != "rare")
        elif old.rarity == "magic" and new.rarity == "rare":
            used["regal"], used["exalt"] = 1, max(0, more - 1)
        elif old.rarity == new.rarity == "rare":
            used["exalt"] = max(0, more)
        for k, n in used.items():
            self.stats[k] += n
        kinds = [k for k, n in used.items() if n]
        if sum(used.values()) == 1:
            self.tell("roll", RO.ORBS[kinds[0]], old.text, new.text)
        elif kinds:
            self.tell("unread", sum(used.values()))

    def wants(self, t, kind):
        """Is this the next orb for it?"""
        if t.why or kind in self.no:
            return False
        done = t.n >= 2 or "aug" in self.no                        # both blue ones are on it, or there is no way to the second
        if kind == "trans":
            return t.rarity == "normal"
        if kind == "aug":
            return t.rarity == "magic" and t.n == 1
        if kind == "regal":
            return self.opts["regal"] and t.rarity == "magic" and done and self.good(t)
        if kind == "exalt":
            return self.opts["exalt"] and t.rarity == "rare" and t.n < FULL and not t.alched and self.good(t)
        return self.opts["alch"] and t.rarity == "magic" and t.n >= 2 and not self.good(t) and not self.unsure(t) and self._hope(t.base)[1]

    # ---- the rounds
    def _believe(self, t, kind):
        """The click went out. It counts as done until the tablet is read again. What came is only known then."""
        t.rarity = {"trans": "magic", "regal": "rare", "alch": "rare"}.get(kind, t.rarity)
        t.n = FULL if kind == "alch" else t.n + 1
        if kind == "alch":
            t.alched = True
            self.alched.add(t.cell)
        elif kind in ("regal", "exalt"):                       # only good ones get these
            self.raised.add(t.cell)
        self.tell("cell", t.cell, "work")

    def _group(self, kinds):
        """These kinds after each other, then a look at every tablet that got one, until none is missing. "paused": the player had his hands on it."""
        stale = 0
        while stale < 2:
            touched, state, tried = {}, {c: (t.rarity, t.n) for c, t in self.things.items()}, False
            if "alch" in kinds:                                    # it wipes a tablet, so each one is read twice before it gets one
                for _ in range(3):
                    self.scan([c for c, t in sorted(self.things.items()) if self.wants(t, "alch") and c not in self.twice])
            for kind in kinds:
                jobs = [(t, self.cells[t.cell]) for t in self.things.values() if self.wants(t, kind) and (kind != "alch" or t.cell in self.twice)]
                jobs.sort(key=lambda j: j[0].cell)
                if not jobs:
                    continue
                tried = True
                self.tell("step", f"{self.DOING[kind]}: {len(jobs)} tablet{'s' * (len(jobs) != 1)}")
                old = {t.cell: self._copy(t) for t, _s in jobs}
                done, end = self.sweeper.sweep(kind, jobs, lambda t, text, kind=kind: self.wants(self._seen(text, t), kind), lambda t, kind=kind: self._believe(t, kind))
                for t in done:
                    touched.setdefault(t.cell, old[t.cell])
                if end == "paused":
                    self._again(touched)
                    self.scan([c for c in self.cells if c not in touched])
                    return "paused"
                if end:
                    self.no[kind] = end
            if not tried:
                return ""
            self._again(touched)
            now = {c: (t.rarity, t.n) for c, t in self.things.items()}
            same = sum(now.get(c) == state.get(c) for c in touched)
            RO.missed(self.hands, len(touched), same)
            stale = 0 if same < len(touched) else stale + 1
        return ""

    def _copy(self, t):
        """The tablet as it is now, before the round believes something else."""
        old = Tablet(t.cell)
        old.__dict__.update(t.__dict__)
        return old

    def _seen(self, text, t):
        now = look(text, self.W, t.cell, self.rolls)
        now.alched = t.alched and now.rarity == "rare"
        return now

    def _again(self, touched):
        for cell, old in touched.items():
            self.things[cell] = old
        self.scan(list(touched), True)
        self.sweeper.unread = 0

    def work(self):
        """(label, what to say)"""
        self.tell("step", "Reading your tablets")
        self.scan(self.cells)
        self._left_alone()
        if not self._mine():
            return "NO TABLETS", "There is no tablet in the chosen cells that an orb can go on."
        self.stats["items"] = len(self._mine())
        i = 0
        while i < len(self.GROUPS):
            i = 0 if self._group(self.GROUPS[i]) == "paused" else i + 1
        return "DONE", self._end()

    def _mine(self):
        return [t for t in self.things.values() if not t.why]

    def _left_alone(self):
        why = Counter(t.why for t in self.things.values() if t.why)
        if why:
            self.tell("log", "Left alone: " + ", ".join(f"{n} {w}" for w, n in why.most_common()) + ".")
        old = sum((t.uses or NEW) < NEW for t in self._mine())
        if old:
            self.tell("log", f"{old} tablet{'s have' if old != 1 else ' has'} fewer than {NEW} uses left. They are rolled like the others, but sell for less.")

    def sort(self):
        """{"sell" / "bench" / "left" / "ask": the tablets}. left: it isn't rolled to the end, because an orb is missing. ask: the player has to look at it himself (unsure)."""
        out = {"sell": [], "bench": [], "left": [], "ask": []}
        for t in self._mine():
            out["sell" if t.rarity != "normal" and self.good(t) else "left" if t.rarity == "normal" or t.rarity == "magic" and t.n < 2 else "ask" if self.unsure(t) else "bench"].append(t)
        return out

    def _end(self):
        got = self.sort()
        for where, state in (("sell", "hit"), ("bench", "miss"), ("left", "sel"), ("ask", "sel")):
            for t in got[where]:
                self.tell("cell", t.cell, state)
        self.stats.update(sell=len(got["sell"]), bench=len(got["bench"]), left=len(got["left"]) + len(got["ask"]))
        self.stats["items"] = sum(len(x) for x in got.values())
        self.tell("stats", dict(self.stats))
        said = [f"{len(got['sell'])} to sell (green), {len(got['bench'])} for 3 to 1 (red)."]
        if got["left"]:
            said.append(f"{len(got['left'])} not finished.")
        why = Counter(self.unsure(t) for t in got["ask"])
        for k, words in (("price", "with an affix that has no price yet and no mark: mark it yourself, or look up prices"), ("read", "with a modifier the app can't tell for sure"),
                         ("blue", "with four modifiers and only enough for a blue one: the app can't see if they came from a Regal or an Alchemy"), ("kind", "of a kind that no mark is for")):
            if why[k]:
                said.append(f"{why[k]} {words}.")
        if got["ask"]:
            said.append(f"Look at {'them' if len(got['ask']) != 1 else 'it'} yourself (blue on the grid).")
        dull = sum(t.rarity == "magic" and not self._hope(t.base)[1] for t in got["bench"]) if self.opts["alch"] else 0
        if dull:
            said.append(f"No Alchemy for {dull}: with your marks not even four modifiers would be enough.")
        if self.lost:
            said.append(f"{len(self.lost)} couldn't be read any more: look at {'them' if len(self.lost) != 1 else 'it'}, too.")
        hidden = sum(t.why == "not identified" for t in self.things.values())
        if hidden:
            said.append(f"{hidden} not identified: Doryani does that for free.")
        out = [RO.MANY[k] for k, why in self.no.items() if why == "out"]
        if out:
            said.append("Out of " + " and ".join(out) + ".")
        shut = [k for k, why in self.no.items() if why == "refused"]
        if "regal" in shut or "alch" in shut:
            said.append("The game took " + " and ".join(f"no {RO.ORBS[k]}" for k in ("regal", "alch") if k in shut) + " on them. It says \"You must unlock an Atlas Passive Skill to use this item on a Tablet\" when "
                        "your Atlas tree has neither Reverse Transcription nor Partial Translation. No orb was lost.")
        elif "exalt" in shut:
            said.append("The game took no Exalted Orb on them: a 4th modifier needs both Atlas passives, Reverse Transcription and Partial Translation.")
        elif shut:
            said.append(f"The game took no {RO.ORBS[shut[0]]} on them. It may miss the clicks: try larger waits in Settings.")
        return " ".join(said)

    def rehearse(self):
        """A dry run: what is there, and the mouse goes over the orbs and the first tablets. No clicks."""
        self.tell("step", "Reading your tablets")
        self.scan(self.cells)
        self._left_alone()
        mine = self._mine()
        if not mine:
            return "NO TABLETS", "There is no tablet in the chosen cells that an orb can go on."
        blue = [t for t in mine if t.rarity == "magic" and t.n >= 2]
        good = [t for t in mine if t.rarity == "rare" and self.good(t)] + [t for t in blue if self.good(t)]
        bad = [t for t in mine if (t.rarity == "rare" or t in blue) and not self.good(t) and not self.unsure(t)]
        ask = [t for t in mine if (t.rarity == "rare" or t in blue) and self.unsure(t)]
        for spot in [s for kind in RO.TABLET for s in self.sweeper.stacks.get(kind, [])[:1]] + [self.cells[t.cell] for t in sorted(mine, key=lambda t: t.cell)[:3]]:
            self.hands.touch(spot)
        self.stats.update(items=len(mine), sell=len(good), bench=len(bad), left=len(ask))
        self.tell("stats", dict(self.stats))
        for t in good + bad:
            self.tell("cell", t.cell, "hit" if t in good else "miss")
        return "DRY RUN DONE", (f"{sum(t.rarity == 'normal' for t in mine)} white, {sum(t.rarity == 'magic' and t.n < 2 for t in mine)} with one modifier, {len(good)} good, {len(bad)} bad"
                                + (f", {len(ask)} to look at yourself" if ask else "") + ". Nothing was clicked.")


# ---------------------------------------------------------------- what the affixes ask for on the trade site
USES = "pseudo.pseudo_number_of_uses_remaining"               # "# uses remaining (Tablets)": without it the cheapest ones are tablets with one use left
CLEAR = 2                                                     # "want": at least this many times the price of a plain one
DAY = 86400
OLD = 3 * DAY                                                 # prices older than that mark nothing any more


def site_ids(fam, index):
    """The trade site's ids for an affix, or []. More than one: it lists the same words twice, and the search takes either. Except for the Overseer Tablet's own Shrines, Strongboxes, Essences and
    Spirits (poe2_trade.OVERSEER): they don't get mixed up with those every tablet can have."""
    line = fam["tiers"][0]["text"].split(" / ")[0]
    ids = list(dict.fromkeys((index.find_all(line) or index.other_words(line)[0]) + index.loosely(line)[0]))
    return index.whose(ids, fam["key"].split("|")[1].startswith("MapBossAdditional"))


def price_query(index, fam=None, base=""):
    """The search for tablets with this affix, or for any of this kind: full ones only, the cheapest first. None: the site doesn't know the affix."""
    ids = site_ids(fam, index) if fam else []
    if fam and not ids:
        return None
    full, own = {"id": USES, "value": {"min": NEW}}, [{"id": i} for i in ids]
    stats = [{"type": "and", "filters": [full] + (own if len(own) == 1 else [])}] + ([{"type": "count", "value": {"min": 1}, "filters": own}] if len(own) > 1 else [])
    q = {"query": {"status": {"option": TR.MARKET_STATUS}, "stats": stats}, "sort": {"price": "asc"}}
    if base:
        q["query"]["type"] = base
    return q


def ask(client, league, index, W, what, conv):
    """One line of the price list: {"low": Chaos Orbs or None, "n": sellers}. what: ("affix", key) or ("plain", kind of tablet). conv: a listing's price in Chaos, or None without rates.
    low is the average of the five cheapest sellers. fixed: the cheapest are priced in something odd. none: not on the trade site."""
    kind, key = what
    q = price_query(index, W.by_key[key]) if kind == "affix" else price_query(index, base=key)
    if q is None:
        return {"low": None, "n": 0, "none": True}
    _total, prices = client.prices(q, league)
    out = {"low": None, "n": len(prices)}
    if TR.looks_price_fixed(prices):
        out["fixed"] = True
    elif conv:
        s = TR.price_summary([conv(p) for p in prices])
        if s:
            out.update(low=round(s["low"], 3), n=s["n"])
    return out


def suggest(low, sellers, plain, limit, fixed=False):
    """"keep", "want", "dead", or None when the prices don't say. low and plain in Chaos Orbs: the cheapest tablets with this affix, and the cheapest of that kind with anything on them. The cheapest
    ones with an affix mostly have nothing else worth having, so their price is what this one is worth alone. An affix that asks no more than any tablet is never worth keeping, whatever limit
    is set: on 30 Dec 2026 a bad Ritual Tablet asked 2 Chaos, one with "increased chance to be Omens" 5."""
    if low is None or fixed or (sellers or 0) < TR.MIN_SELLERS or plain is None:
        return None
    if low < CLEAR * plain or low <= plain:
        return "dead"
    return "keep" if low >= limit else "want"


def _number(x):
    """x, or None when it is no number anybody could mean (a damaged file: NaN, or one with hundreds of digits)."""
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x < 1e12 else None


def fresh(book, now):
    """The price list without what is older than three days."""
    return dict(book, **{part: {k: r for k, r in book[part].items() if now - (_number(r.get("at")) or 0) < OLD} for part in ("affixes", "plain")})


def _known(r):
    """The price in a line of the price list, or None when it says nothing: too few sellers, or fixed prices."""
    return _number(r.get("low")) if not r.get("fixed") and (_number(r.get("n")) or 0) >= TR.MIN_SELLERS else None


def _any_of_kind(book, rolls):
    """{kind of tablet: what any of them asks}. A tablet with an affix only this kind has is one of them, too, so the kind asks no more than that: the site doesn't sort the 100,000 a search for the
    kind finds (30 Dec 2026: any Ritual Tablet 2 Chaos, those with four of its own affixes 1)."""
    out = {}
    for b, r in book["plain"].items():
        own = [_known(book["affixes"].get(k, {})) for k in rolls.get(b, ()) if sum(k in x for x in rolls.values()) == 1]
        if _known(r) is not None:
            out[b] = min([_known(r)] + [p for p in own if p is not None])
    return out


def suggestions(book, W, pool, limit):
    """{affix: mark} for those whose prices say something."""
    rolls, out = {b: set(can_roll(W, pool, b)) for b in TYPES}, {}
    price = _any_of_kind(book, rolls)
    for key, r in book["affixes"].items():
        base = min((price[b] for b in TYPES if key in rolls[b] and price.get(b) is not None), default=None)
        mark = suggest(_number(r.get("low")), _number(r.get("n")), base, limit, bool(r.get("fixed")))
        if mark and key in W.by_key:
            out[key] = mark
    return out


def use_suggestions(marks, suggested, every=()):
    """The marks with the suggestions in them. What the player marked himself stays. every: all affixes. One without a price that says something is "open", not dead: a rare affix has few sellers."""
    out = {k: list(m) for k, m in marks.items() if m[1] == "me"}
    for key in dict.fromkeys(list(every) + list(suggested)):
        if key not in out:
            out[key] = [suggested.get(key, "open"), "app"]
    return out


def to_ask(book, W, pool, league, now, base):
    """[("plain", kind of tablet) or ("affix", key)] without an answer from the last 24 hours: what only the kind on the page has (about ten answers fit into the first half minute), what every kind can
    have, the prefixes last (on 30 Dec 2026 all 13 asked less than any tablet), and then the other kinds."""
    old = book if book.get("league") == league else {}
    fresh = lambda part, key: now - (_number((old.get(part, {}).get(key) or {}).get("at")) or -DAY) < DAY
    rolls, out = {b: can_roll(W, pool, b) for b in [base] * (base in TYPES) + [b for b in TYPES if b != base]}, []
    shared = set.intersection(*map(set, rolls.values()))
    every = sorted((k for k in next(iter(rolls.values())) if k in shared), key=lambda k: W.by_key[k]["kind"], reverse=True)
    for b, keys in rolls.items():
        out += [("plain", b)] + [("affix", k) for k in keys if k not in shared] + [("affix", k) for k in every]
    return [(w, k) for w, k in dict.fromkeys(out) if not fresh("plain" if w == "plain" else "affixes", k)]


def load_book(path):
    """{"league", "affixes": {key: line of the price list}, "plain": {kind of tablet: line}}"""
    empty = {"league": "", "affixes": {}, "plain": {}}
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return {"league": str(d.get("league") or ""), **{part: {k: dict(r, low=_number(r.get("low")), n=_number(r.get("n")) or 0, at=_number(r.get("at")) or 0)
                                                               for k, r in (d.get(part) if isinstance(d.get(part), dict) else {}).items() if isinstance(r, dict)} for part in ("affixes", "plain")}}
    except (OSError, ValueError, AttributeError, RecursionError):
        return empty


def save_book(path, book):
    tmp = path + ".new"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(book, f)
    os.replace(tmp, path)
