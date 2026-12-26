"""
What the app's pages show in the words of a game in another language: stats, items and item types, word for word as the game has them (no GUI, no website).

The app thinks in English and only shows something else: nothing here goes back into a calculation, a search text or a saved setting. Whatever the
game's files have no word for stays in English, so nothing is ever blank or guessed. say: poe2_search.Native.
"""
import re

import poe2_affixes as AX

LANGUAGES = ("English", "한국어")                          # what the app itself can show; its own menus and texts are English so far
_NUM = re.compile(r"\([+-]?[\d.]+-[+-]?[\d.]+\)|\d+(?:\.\d+)?")
_SPAN = re.compile(r"\([+-]?[\d.]+-[+-]?[\d.]+\)|(?<![\d.])-?\d+(?:\.\d+)?")
_SPACE = re.compile(r"\s+")


def _bare(line):
    """A line as the game copies it, without ranges and the marks behind it, to compare two of them."""
    return _SPACE.sub("", re.sub(r"\([+-]?[\d.,]+\s*[-–]\s*[+-]?[\d.,]+\)|\((?:[a-z ]+)\)$", "", line.split(" — ")[0])).casefold()


class Shown:
    def __init__(self, say):
        self.say, self._stats, self._names = say, {}, {}

    def stat(self, ids, english):
        """A stat in a list ("+# to maximum Life"). ids: the mods it stands for, the best first."""
        key = (tuple(ids), english)
        if key not in self._stats:
            self._stats[key] = self._stat(key[0], english)
        return self._stats[key]

    def _stat(self, ids, english):
        words = next((self.say.names[i][1] for i in ids if self.say.names.get(i, ("", ""))[1]), "")
        if words.isascii():                                # none, or one that the game itself has only in English
            return english
        few = AX._RANGE_RE.sub("#", words)                 # what is always the same stays, as in "+4 to Level of all Projectile Skills"
        if few.count("#") == english.count("#"):
            return few
        return _NUM.sub("#", words) if "#" in english and len(_NUM.findall(words)) == english.count("#") else words

    def spans(self, mod, there, english):
        """A map mod's line for a list, with the numbers of the whole family. mod: the tier the list goes by, there: that tier in English, english: the same
        line with the numbers from the worst tier's lowest to the best one's highest."""
        words = " / ".join(self.say.names.get(mod, ("", ""))[1].split(" / ")[:there.count(" / ") + 1])     # behind them stand the bonuses, which have columns of their own
        was, now = _SPAN.findall(there), _SPAN.findall(english)
        left, wrong = list(range(len(was))), [words.isascii() or len(was) != len(now)]
        size = lambda x: sorted(abs(float(n)) for n in re.findall(r"\d+(?:\.\d+)?", x))

        def new(m):
            i = next((i for i in left if size(was[i]) == size(m.group(0))), None)
            if i is None:                                    # "an additional Abyss" has its 1 only here
                if not (m.group(0) == "1" and re.search(r"\ban?\b", there) or m.group(0) == "2" and "twice" in there):
                    wrong.append(True)
                return m.group(0)
            left.remove(i)
            return now[i]
        out = _SPAN.sub(new, words) if not wrong[0] else ""
        return english if any(wrong) or left else out                  # a number that can't be placed: the English line, never a wrong one

    def affix(self, name, raw=""):
        """A mod's own name ("Lethal"): the one in what the game copied (raw), or the only one there is. Several mods can share it in English and not here."""
        if not self._names:
            for i, m in self.say.extra.names.items():
                if i in self.say.names:
                    self._names.setdefault(m[0], set()).update(x for x in self.say.names[i][0].split("|") if x)
        known = self._names.get(name, set())
        there = [x for x in known if f'"{x}"' in raw]
        return there[0] if len(there) == 1 else next(iter(known)) if len(known) == 1 else name

    def line(self, line, raw=""):
        """A line of an item. raw: the text the game copied: when one of the ways to write the line is in there, that one."""
        body, fixed, _rest = line.partition(" — Unscalable Value")
        known = [x + (" " + str(self.say.words.d.get("fixed") or "").strip()) * bool(fixed) for x in self.say.game_line(body)]
        there = {_bare(x): x.strip() for x in raw.splitlines() if x.strip()} if raw else {}
        for way in known:
            if _bare(way) in there:
                return way
        return known[0] if known else line

    def lines(self, lines, raw=""):
        return [self.line(x, raw) for x in lines]

    def name(self, english):
        """A base, orb, omen or unique item."""
        return self.say.words.name(english) or english

    def kind(self, english):
        """An item type: "Rings"."""
        return self.say._classes.get(english) or english

    def rarity(self, english):
        return self.say._rarity.get(english) or english
