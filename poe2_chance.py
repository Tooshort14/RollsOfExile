"""Orbs of Chance over a whole tab of white items (the owner's idea, 30 Dec 2026): most turn to nothing, now and then one turns unique. Which items an orb goes on, what came out, and which
uniques a base can become. No window and no clicks: the Orb of Chance page in poe2_roller.py shows it and lends the run its hands. What the orb does is in docs/crafting_mechanics.md,
"Orb of Chance". The odds aren't published, so the page shows none: it only counts what came out."""
import json
import os
from collections import Counter

import poe2_affixes as AX
import poe2_rounds as RO

SIZES = {"belts": (("Belts",), 2), "small": (("Rings", "Amulets"), 1)}              # what the player picks: (item types, cells beside each other)
CHUNK = 30                                                    # so many orbs, then a look at what came out
SAMPLE = 8                                                    # items that are read again before the first orb: is it still the same tab?
GIVE_UP = 4                                                   # rounds in which nothing happened to an item
NEEDS_SHIFT = "This page only runs with Shift held: without it, one click that the game misses would pick an item up."


class Uniques:
    """Which uniques exist on a base, by Path of Building's list (data/PoE2_set_data.json)."""

    def __init__(self):
        with open(os.path.join(os.path.dirname(AX.pool_path()), "PoE2_set_data.json"), encoding="utf-8") as f:
            self.by = {}
            for name, u in json.load(f)["uniques"].items():
                self.by.setdefault(u.get("b"), []).append((name, u.get("s", "")))

    def on(self, base):
        """(those without a boss of their own, those that only drop from one)"""
        rows = sorted(self.by.get(base, []))
        return [n for n, s in rows if not s], [n for n, s in rows if s and s != "-"]


class Item:
    """A white item. cells: all it covers, spot: where the click goes."""

    def __init__(self, cells, spot, text, base):
        self.cells, self.spot, self.text, self.base, self.tries, self.name = cells, spot, text, base, 0, ""


class Run:
    """read() lists the white items, work() uses the orbs on them. cells: {(row, column): spot}. tell(kind, ...): "cell" cell state, "log" text, "stats" {}, "step" what it is doing,
    "unique" Item, "roll" orb before after."""

    def __init__(self, hands, cells, stacks, size, limit, tell):
        self.hands, self.cells, (self.kinds, self.wide), self.limit, self.tell = hands, cells, SIZES[size], limit, tell
        self.sweeper, self.uniques = RO.Sweeper(hands, stacks), []
        self.stats = {"used": 0, "hits": 0, "gone": 0, "left": 0}

    def _mark(self, cells, state):
        for c in cells:
            if c in self.cells:
                self.tell("cell", c, state)

    # ---- what is there
    def _read(self, cells, found, why, sure=False):
        """Adds the items in these cells to found {first cell: Item or None}. Returns the rows in which a second look brought something else."""
        covered, seen, odd = {}, {}, set()
        for cell in cells if sure else self.hands.each(cells, self.cells.get):
            self.hands.paused()
            if cell in covered and cell not in seen:
                continue
            self._mark([cell], "work")
            text = self.hands.copy(self.cells[cell], sure)
            if cell in seen and seen[cell] != text:
                odd.add(cell[0])
            seen[cell] = text
            info = AX.parse_item(text) if text else None
            all_ = [(cell[0], cell[1] + k) for k in range(self.wide if info and info["item_class"] in self.kinds else 1)]
            covered.update(dict.fromkeys(all_[1:]))
            reason = "" if not info else self._reason(info, text)
            found[cell] = Item(all_, self.cells[cell], text, self._base(info)) if info and not reason else None
            why[cell] = reason
            self._mark(all_, "empty" if not info else "skip" if reason else "sel")
        return odd

    def _reason(self, info, text):
        if info["item_class"] not in self.kinds:
            return info["item_class"] or "something else"
        if (info["rarity"] or "").lower() != "normal":
            return (info["rarity"] or "").lower() or "not white"
        lines = {l.strip() for l in text.splitlines()}
        return next((w for w in ("corrupted", "mirrored", "sanctified") if w.title() in lines), "")

    @staticmethod
    def _base(info):
        return info["name"][len("Superior "):] if info["name"].startswith("Superior ") else info["name"]

    def read(self):
        """The white items of the kind the player picked, row by row. Nothing is used."""
        self.tell("step", "Reading the items")
        found, why, order = {}, {}, sorted(self.cells)
        for row in self._read(order, found, why):             # the game was late in this row, and a belt may have been taken for its other half
            for c in [c for c in found if c[0] == row]:
                del found[c], why[c]
            self._read([c for c in order if c[0] == row], found, why, True)
        left = Counter(w for w in why.values() if w)
        if left:
            self.tell("log", "Left alone: " + ", ".join(f"{n} {w}" for w, n in left.most_common()) + ".")
        items = [found[c] for c in sorted(found) if found[c]]
        self.stats["left"] = len(items)
        self.tell("stats", dict(self.stats))
        return items

    def _same(self, items):
        """Is it still the tab that was read? A few of them are looked at again."""
        step = max(1, len(items) // SAMPLE)
        some = items[::step][:SAMPLE]
        return sum(self.hands.copy(x.spot, True) == x.text for x in some) * 2 > len(some)

    # ---- the orbs
    def work(self, items):
        """(label, what to say)"""
        todo, end, check = list(items), "", True
        while todo and self.stats["used"] < self.limit:
            if check and not self._same(todo):
                return "OTHER ITEMS", "The items in the tab aren't the ones that were read. Open the right tab, or press Read items again." + self._sum()
            part, check = todo[:min(CHUNK, self.limit - self.stats["used"])], False
            self.tell("step", f"Using orbs: {self.stats['used']} so far")
            done, end = self.sweeper.sweep("chance", [(x, x.spot) for x in part], lambda x, text: text == x.text, lambda x: self._mark(x.cells, "work"))
            over = self._came_out(done)
            self.sweeper.unread = 0
            RO.missed(self.hands, len(done), len(done) - len(over))
            for x in part:
                x.tries += end != "paused"
            todo = [x for x in todo if x not in over and x.tries < GIVE_UP]
            self.stats["left"] = len(items) - self.stats["used"]
            self.tell("stats", dict(self.stats))
            if end == "paused":
                check = True
            elif end:
                break
        said = self._sum().strip()
        if end == "out":
            said += " Out of Orbs of Chance."
        elif end == "refused":
            said += " The game took no Orb of Chance on these items: this base may have no unique, or the item level is too low for it."
        elif todo:
            said += f" That's the limit you set: {self.limit} orbs."
        return "DONE", said.strip()

    def _sum(self):
        s = self.stats
        return "" if not s["used"] and not s["left"] else f" {s['used']} orb{'s' * (s['used'] != 1)} used: {s['hits']} unique, {s['gone']} destroyed, {s['left']} white one{'s' * (s['left'] != 1)} left."

    def _came_out(self, done):
        """Reads the items that got a click. Returns those the orb was used on."""
        at, now = {x.cells[0]: x for x in done}, {}
        for cell in self.hands.each(list(at), lambda c: at[c].spot):
            now[cell] = self.hands.copy(at[cell].spot)
        over = []
        for cell, x in at.items():
            text = now.get(cell, "")
            info = AX.parse_item(text) if text else None
            if text == x.text:
                self._mark(x.cells, "sel")                    # the game missed the click
                continue
            over.append(x)
            self.stats["used"] += 1
            if info and (info["rarity"] or "").lower() == "unique":
                x.name, x.text = info["name"], text
                self.uniques.append(x)
                self.stats["hits"] += 1
                self._mark(x.cells, "hit")
                self.tell("unique", x)
            else:
                self.stats["gone"] += 1
                self._mark(x.cells, "empty")
        return over

    def rehearse(self, items):
        """A dry run: the mouse goes over the first stack and the first items. No clicks."""
        for spot in self.sweeper.stacks.get("chance", [])[:1] + [x.spot for x in items[:3]]:
            self.hands.touch(spot)
        return "DRY RUN DONE", f"{len(items)} white item{'s' * (len(items) != 1)} found. Nothing was clicked."
