"""One kind of orb at a time over many items: every item gets its Transmutation, then every item its Augmentation, and so on (the owner, 30 Dec 2026: "I do not want it to be swapping
back and forth between orbs"). The orb stays on the mouse with Shift, so a stack takes one right-click. No window and no clicks of its own: the hands (poe2_roller._OrbHands) do
them, so Stop, Pause and the Safe edition's block count here, too. Used by the Tablets page (poe2_tablets) and the Orb of Chance page (poe2_chance).

What keeps it safe while it doesn't wait for every single roll:
- the first item after every right-click is read before and after its orb. Nothing new there: the orb isn't on the mouse, or the game takes none on this item.
- with Shift down a click without an orb does nothing (tried in the game, 23 Dec 2026), so a click that goes wrong never picks an item up.
- the caller reads all the items again afterwards and gives those that missed theirs another round."""

ORBS = {"trans": "Orb of Transmutation", "aug": "Orb of Augmentation", "regal": "Regal Orb", "exalt": "Exalted Orb", "alch": "Orb of Alchemy", "chance": "Orb of Chance"}
KIND = {name: kind for kind, name in ORBS.items()}             # by the whole name: a Perfect Exalted Orb is never taken for an Exalted Orb
MANY = {"trans": "Orbs of Transmutation", "aug": "Orbs of Augmentation", "regal": "Regal Orbs", "exalt": "Exalted Orbs", "alch": "Orbs of Alchemy", "chance": "Orbs of Chance"}
TABLET = ("trans", "aug", "regal", "exalt", "alch")
TRIES, REFUSALS = 2, 3                                        # tries for one item, and after so many items in a row that take no orb it stops trying


def kind_of(hands, spot, sure=False):
    """(kind, how many) of the orbs in this spot, or None: nothing there, or something else."""
    n, name = hands.stack(spot, sure)
    return (KIND[name], n) if n and name in KIND else None


def find(hands, cells, kinds):
    """{cell: (kind, how many)} of the stacks this page uses. cells: {cell: spot}."""
    found = {}
    for cell in hands.each(list(cells), cells.get):
        hands.paused()
        got = kind_of(hands, cells[cell])
        found.pop(cell, None)                                 # a second look counts
        if got and got[0] in kinds:
            found[cell] = got
    return found


def sort_stacks(spots, hands):
    """{kind: its spots, in this order}"""
    out = {}
    for spot in spots:
        got = kind_of(hands, spot, True)
        if got:
            out.setdefault(got[0], []).append(spot)
    return out


def missed(hands, clicks, unchanged):
    """After a round was read: with more than one click in five without an effect the game doesn't keep up, so the next rounds go slower."""
    if clicks and unchanged * 5 > clicks:
        hands.slower()


class Sweeper:
    """stacks: {kind: [spot, ...]}"""

    def __init__(self, hands, stacks):
        self.hands, self.stacks, self.spent, self.worked, self.unread = hands, stacks, set(), set(), 0          # worked: kinds the game took at least once, unread: clicks since the caller looked at the items

    def _stack(self, kind):
        """(spot, how many) of the next stack that has some, or (None, 0). One that was used up is looked at again only when there is no other: a click the game missed leaves its orb."""
        spots = self.stacks.get(kind, [])
        for spot in [s for s in spots if s not in self.spent] + [s for s in spots if s in self.spent]:
            got = kind_of(self.hands, spot, spot not in self.spent)
            if got and got[0] == kind:
                self.spent.discard(spot)
                return spot, got[1]
            self.spent.add(spot)
        return None, 0

    def sweep(self, kind, jobs, fits, on=lambda thing: None):
        """One orb of this kind on every item. jobs: [(thing, spot)], fits(thing, text): is that still what the orb is for? Returns (the things to read again, how it ended): "",
        "out" (no orbs left), "refused" (the game takes none on these items) or "paused" (then anything may have changed)."""
        hands, done, i, left, tries, bad, at = self.hands, [], 0, 0, 0, 0, None
        try:
            while i < len(jobs):
                thing, spot = jobs[i]
                if hands.paused():
                    self.spent.clear()
                    return done, "paused"
                first, before = left <= 0 or not hands.holding(), ""
                if first:
                    hands.drop()
                    if left <= 0:
                        at, left = self._stack(kind)
                        if not left:
                            return done, "out"
                    before = hands.copy(spot, True)
                    if not before or not fits(thing, before):
                        done.append(thing)                    # not what it was, or its last orb came late: no click, but the caller reads it again
                        i += 1
                        continue
                    hands.grab(at, spot)
                self.unread += 1
                hands.use(spot)
                left -= 1
                if left <= 0:
                    self.spent.add(at)
                if first and not hands.after(spot, before)[1]:
                    hands.drop(True)
                    left, tries = 0, tries + 1
                    self.spent.discard(at)
                    if tries < TRIES:
                        if kind in self.worked:               # else it may be the game that takes none of these here (a tablet without the Atlas passive): waiting longer changes nothing
                            hands.slower()
                        continue
                    bad, tries, i = bad + 1, 0, i + 1
                    if bad >= REFUSALS:
                        return done, "refused"
                    continue
                if first:
                    if tries and kind not in self.worked:
                        hands.slower()                        # the second try worked: the first click was missed
                    bad = tries = 0
                    self.worked.add(kind)
                done.append(thing)
                on(thing)
                i += 1
            return done, "refused" if bad and not done and kind not in self.worked else ""
        finally:
            hands.drop()
