"""Which cells of the inventory or a stash tab are empty, by the screen. Nothing comes back when an empty cell is copied, and waiting for that takes about half a second: 27 of 40 seconds
for 9 tablets in the inventory (in the game, 30 Dec 2026). So a page reads its cells as always until it knows from the game itself what an empty one looks like here, and passes over the ones
that look the same. No window and no clicks: pictures in, answers out. poe2_roller.App._each_look asks it, for the Tablets and the Orb of Chance page.

What the game draws (screenshots from Windows, 3440x1440: inventory, stash and quad tabs, with and without a search): the same faint pattern in every empty cell, and thin lines
between them. Behind an item the whole cell is filled in blue (red: can't be used, green: under the mouse), also where its picture leaves room, and also when a search greys it out. In a
ninth of a cell the color of two empty ones differs by 1.3 of 255 at most, that of an empty one and a filled one by 21 at least.

A cell with an item may never count as empty: a lost tablet, or a unique nobody counts. So nothing here is a fixed color, size or place, and what isn't clear gets copied:
- it learns only from cells that were copied and gave nothing. NEED of those have to look like a cell before it is passed over, and none of the items that were read may look nearly like that.
- they have to stand in a grid: a picture in one color (black, another window) tells nothing.
- in the end some of the cells that were passed over are copied after all, first those that are the least like the others, and then a second picture has to show all of them as before (another
  tab, a moved window, items that came late).
- one mistake, and every cell that was passed over is copied, as without this file. Also when nothing at all was read in this run: then a cell can look empty because the keys don't get through.
Pictures are bytes, 4 a point: blue, green, red, nothing (poe2_fast.screen)."""

NEED = 4                      # cells that gave nothing and look like this one
FEW = 8                       # with fewer cells left than that a look gains nothing
PART, N = .8, 3               # the part of a cell that is looked at (its lines aren't), in N x N fields
MOST = 12                     # so many cells that don't look empty are asked again when they gave nothing, or none
SIDES = 3                     # of the four lines around an empty cell so many have to be there


def step(spots):
    """(how far the columns are apart, how far the rows are), or None when that isn't clear. spots: {cell: (x, y)}, a cell starts with its row and its column."""
    out = []
    for i in (1, 0):
        a, b = min(spots, key=lambda c: c[i]), max(spots, key=lambda c: c[i])
        out.append((spots[b][1 - i] - spots[a][1 - i]) / (b[i] - a[i]) if b[i] > a[i] else 0)
    wide, high = out[0] or out[1], out[1] or out[0]
    return (wide, high) if min(wide, high) >= 12 and max(wide, high) < 1.2 * min(wide, high) else None          # cells are squares: else a position is wrong


class Face:
    """What one cell looks like. fields: the mean blue, green and red of each field, peak: its brightest point, soft: how much the fields may differ in a cell that looks the same. That
    goes by the pattern in the cell, so it is less on a dark screen, and it doesn't grow with a glow over everything."""

    def __init__(self, fields, peak):
        self.fields, self.peak = fields, peak
        light = [sum(fields[i:i + 3]) / 3 for i in range(0, len(fields), 3)]
        self.rough = max(light) - min(light)
        self.soft = max(1.0, min(.6 * self.rough, .3 * sum(light) / len(light)))

    def off(self, other):
        """How far the two are apart, in the field where that is the most."""
        return max(abs(a - b) for a, b in zip(self.fields, other.fields))

    def like(self, empty, times=1):
        return self.off(empty) <= times * empty.soft and (times > 1 or self.peak <= 1.6 * empty.peak + 4)          # a small bright thing hides in the mean of its field


class Picture:
    """The cells on one picture. grab([left, top, right, bottom]) -> bytes, or None."""

    def __init__(self, spots, size, grab):
        self.spots, (self.wide, self.high) = spots, size
        xs, ys = [x for x, _y in spots.values()], [y for _x, y in spots.values()]
        mx, my = round(.75 * self.wide), round(.75 * self.high)
        self.box = (min(xs) - mx, min(ys) - my, max(xs) + mx, max(ys) + my)
        self.w, self.h = self.box[2] - self.box[0], self.box[3] - self.box[1]
        self.raw, self.faces = grab(self.box), {}
        if not self.raw or len(self.raw) != self.w * self.h * 4:
            raise LookupError("the screen can't be read")

    def _part(self, x1, y1, x2, y2):
        return b"".join(self.raw[(y * self.w + x1) * 4:(y * self.w + x2) * 4] for y in range(y1, y2))

    def _at(self, cell):
        return self.spots[cell][0] - self.box[0], self.spots[cell][1] - self.box[1]

    def face(self, cell):
        if cell not in self.faces:
            (x, y), fields, peak = self._at(cell), [], 0
            xs, ys = ([round(at + PART * size * (i / N - .5)) for i in range(N + 1)] for at, size in ((x, self.wide), (y, self.high)))
            for j in range(N):
                for i in range(N):
                    part = self._part(xs[i], ys[j], xs[i + 1], ys[j + 1])
                    for k in range(3):
                        color = part[k::4]
                        fields.append(sum(color) / len(color))
                        peak = max(peak, max(color))
            self.faces[cell] = Face(fields, peak)
        return self.faces[cell]

    def framed(self, cell):
        """Do the thin lines of a grid stand around this cell? Each is looked for where it can be when the position isn't quite the middle. On a screen too dark to show them the blue behind
        an item doesn't show, either."""
        (x, y), n = self._at(cell), 0
        more = max(4.0, 1.2 * self.face(cell).rough)
        for across, size, other in ((True, self.wide, self.high), (False, self.high, self.wide)):
            far, near = round(.7 * size), round(.2 * other)
            if across:
                part, row = self._part(x - far, y - near, x + far + 1, y + near), (2 * far + 1) * 4
                light = [sum(sum(part[4 * d + k::row]) for k in range(3)) / (6 * near) for d in range(2 * far + 1)]
            else:
                light = [sum(sum(part[k::4]) for k in range(3)) / (6 * near) for part in (self._part(x - near, y + d, x + near, y + d + 1) for d in range(-far, far + 1))]
            side = far - round(.3 * size)
            inside = sorted(light[side:-side])[len(light[side:-side]) // 2]
            n += (max(light[:side]) > inside + more) + (max(light[-side:]) > inside + more)
        return n >= SIDES


class Look:
    """One pass over the cells of a page. spots: {cell: (x, y)}, screen() -> grab or None, only asked for at the first empty cell: a full tab costs nothing.
    The page asks passes(cell) before each one and tells read(cell, there) what a copy said. After the last one: ask more() for cells to copy until it has none, then rest()."""

    def __init__(self, spots, screen):
        self.spots, self.screen, self.grab, self.size = spots, screen, None, step(spots) if spots else None
        self.on, self.picture, self.stage = self.size is not None, None, 0
        self.wrong = False                            # an item looked empty: nothing it said counts
        self.empty, self.items = {}, {}               # {cell: Face} of those that were copied
        self.passed, self.told = [], {}               # cells that weren't copied; {cell: is something there?} of the others
        self.checked, self.again = 0, 1

    def _take(self):
        """A picture of all the cells, with the mouse on one that is empty, so no item's box lies over the others. None: there is none."""
        try:
            self.grab = self.grab or self.screen()
            return Picture(self.spots, self.size, self.grab) if self.grab else None
        except Exception:                             # whatever it is, the cells can still be copied
            return None

    def close(self):
        if getattr(self.grab, "close", None):
            self.grab.close()

    def passes(self, cell):
        """Is this one clearly empty? Then it isn't copied, for now."""
        if not self.on or self.wrong or self.picture is None or cell in self.told or self.stage:
            return False
        face, n = self.picture.face(cell), 0
        for e in self.empty.values():
            n += face.like(e)
            if n == NEED:
                self.passed.append(cell)
                return True
        return False

    def read(self, cell, there):
        """What a copy of this cell said."""
        if there and self.told.get(cell) is False and self._looks_passed(cell) or there and cell in self.passed and self.stage < 2:
            self.wrong = True                         # there is an item, and one that looks like it was passed over: this one gave nothing at first (a late answer), or it was one of those
        self.told[cell] = there
        if not self.on:
            return
        if self.picture is None:
            if there or len(self.spots) - len(self.told) < FEW:
                return
            self.picture = self._take()
            if self.picture is None:
                self.on = False
                return
            for c in [c for c, t in self.told.items() if t]:
                self.items[c] = self.picture.face(c)
        if self.stage > 1:
            return
        face = self.picture.face(cell)
        if there:
            self.items[cell] = face
            self.empty.pop(cell, None)
        elif self.picture.framed(cell):
            self.empty[cell] = face
        news = self.empty.values() if there else [face] if cell in self.empty else []
        self.wrong = self.wrong or any(i.like(e, 3) for e in news for i in ([face] if there else self.items.values()))          # nearly the same: here the look can't tell them apart

    def _looks_passed(self, cell):
        """Was a cell that looks like this one passed over?"""
        return self.picture is not None and any(self.picture.face(cell).like(self.picture.face(c)) for c in self.passed)

    def _odd(self):
        """Cells that gave nothing but don't look empty: a game that hangs for a moment loses some answers. With many of them it's something else, a window over the tab perhaps."""
        out = [c for c, there in self.told.items() if not there and not self._looks_passed(c)]
        return out if len(out) <= MOST else []

    def _some(self):
        """Those that are copied after all: the least like the others, and as many from all over."""
        n = min(12, 3 + len(self.passed) // 40)
        by = sorted(self.passed, key=lambda c: -min(self.picture.face(c).off(e) for e in self.empty.values()))
        out, left = by[:(n + 1) // 2], [c for c in self.passed if c not in by[:(n + 1) // 2]]
        return sorted(out + [left[(2 * i + 1) * len(left) // (2 * (n // 2))] for i in range(n // 2) if left])

    def more(self, sure):
        """The next cells to copy. sure: an item was read in this run, so copying works."""
        if self.stage == 0 and self.passed:
            self.wrong, self.stage = self.wrong or not sure, 1
            if not self.wrong:
                out = self._some()
                self.checked = len(out)
                return self._odd() + out
        if self.stage == 1 and not self.wrong and self.again:
            self.again, odd = 0, self._odd()
            if odd:                                   # the game was hanging again. The mouse ends on an empty cell
                return odd + [c for c in self.passed if c in self.told][:1]
        if self.stage == 1 and not self.wrong:
            self.stage, now = 2, self._take()
            return [c for c in self.passed if c not in self.told and (now is None or not now.face(c).like(self.picture.face(c)))]
        return self.rest()

    def rest(self):
        """After a mistake: all that wasn't copied. That can also show at the very end, when an answer came late."""
        return [c for c in self.passed if c not in self.told] if self.wrong else []

    def words(self):
        """For the log."""
        if not self.passed:
            return ""
        if self.wrong:
            return "The screen didn't show for sure which cells are empty, so every cell was read."
        left = sum(c not in self.told for c in self.passed)
        return f"{left} cell{'s' * (left != 1)} looked empty and {'were' if left != 1 else 'was'}n't read ({self.checked} more like {'them' if left != 1 else 'it'} were, to be sure)." if left else ""
