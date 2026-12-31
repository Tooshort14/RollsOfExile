# A made-up picture of an inventory or a stash tab for the tests: what the real one shows is told at the top of poe2_look.py. Every empty cell has the same faint pattern and thin
# lines around it, behind an item the cell is filled in blue. No picture of the game is in here.
import math


class Panel:
    """x1, y1: the middle of the first cell, size: from one cell to the next, items: {(row, column): how it's drawn}: "item", "fill" (a part of a big item without its picture), "grey" (a search
    greys it out), "red" (can't be used), "tiny" (no fill, a few bright points), "faint" (nearly like an empty cell), "none" (just like one). light: (times, plus) of every color. over: [(left, top, right,
    bottom, how)] that lies over it: "tip" (an item's box: nearly black, see-through, with letters) or a color. flat: the whole picture in one color. shift: (x, y) the window moved."""
    LINE = (20, 45, 50)

    def __init__(s, x1, y1, size, cols, rows, items=None, light=(1, 0), line=None, over=(), flat=None, shift=(0, 0)):
        s.x1, s.y1, s.size, s.cols, s.rows, s.items = x1, y1, size, cols, rows, items if items is not None else {}
        s.light, s.line, s.over, s.flat, s.shift, s.grabs, s.tiles = light, line or s.LINE, list(over), flat, shift, 0, {}

    def _tile(s, how):
        """The rows of one cell, a little wider than needed."""
        if how not in s.tiles:
            n, rows = math.ceil(s.size) + 1, []
            for y in range(n):
                row = bytearray()
                for x in range(n):
                    u, v = (x + .5) / s.size - .5, (y + .5) / s.size - .5
                    edge = x < max(1, s.size / 35) or y < max(1, s.size / 35)
                    g = 5.5 + 3 * math.cos(9 * math.hypot(abs(u) - .15, abs(v) - .15)) * math.cos(3 * u) * math.cos(3 * v)
                    p = s.line if edge else (g, g, g)
                    if how in ("item", "fill", "grey", "red") and not edge:
                        p = (g * .4, g * .4, g * .4 + 26) if how == "red" else (g * .4 + 26, g * .4, g * .4)
                    if how in ("item", "grey", "red") and math.hypot(u, v) < .33:
                        c = 90 + 60 * math.sin(20 * u) * math.cos(17 * v)
                        p = (c * .4, c * .4, c * .4) if how == "grey" else (c, .8 * c, 1.3 * c)
                    if how == "faint" and not edge:
                        p = (g + .9, g + .9, g + .9)
                    if how == "tiny" and y == n // 2 and x - n // 2 in (8, 9):
                        p = (190, 200, 210)
                    row += bytes((round(p[0]), round(p[1]), round(p[2]), 0))
                rows.append(bytes(row))
            s.tiles[how] = rows
        return s.tiles[how]

    def at(s, x, y):
        """The cell of the panel under this point of the screen, or None."""
        c, r = math.floor((x - s.shift[0] - s.x1) / s.size + .5), math.floor((y - s.shift[1] - s.y1) / s.size + .5)
        return (r, c) if 0 <= r < s.rows and 0 <= c < s.cols else None

    def grab(s, box):
        s.grabs += 1
        left, top, right, bottom = box
        w, h = right - left, bottom - top
        if s.flat is not None:
            return bytes((*s.flat, 0)) * (w * h)
        edge = lambda first, i: round(first - s.size / 2 + i * s.size)
        xs, ys = [edge(s.x1 + s.shift[0], c) for c in range(s.cols + 1)], [edge(s.y1 + s.shift[1], r) for r in range(s.rows + 1)]
        blank, out = bytes((12, 14, 16, 0)), []
        for y in range(top, bottom):
            r = next((i for i in range(s.rows) if ys[i] <= y < ys[i + 1]), None)
            if r is None:
                out.append(blank * w)
                continue
            line = blank * max(0, xs[0] - left) + b"".join(s._tile(s.items.get((r, c)) or "none")[y - ys[r]][:(xs[c + 1] - xs[c]) * 4] for c in range(s.cols)) + blank * max(0, right - xs[-1])
            out.append(line[max(0, left - xs[0]) * 4:][:w * 4])
        raw = b"".join(out)
        if s.light != (1, 0):
            raw = raw.translate(bytes(min(255, max(0, round(i * s.light[0] + s.light[1]))) for i in range(256)))
        for l, t, r, b, how in s.over:
            raw = s._over(bytearray(raw), w, max(l, left) - left, max(t, top) - top, min(r, right) - left, min(b, bottom) - top, how)
        return bytes(raw)

    @staticmethod
    def _over(raw, w, l, t, r, b, how):
        dark = bytes(round(i * .15) for i in range(256))
        for y in range(t, b):
            a, z = (y * w + l) * 4, (y * w + r) * 4
            if z > a:
                part = raw[a:z].translate(dark) if how == "tip" else bytes((*how, 0)) * (r - l)
                if how == "tip" and y % 24 in (8, 9, 10, 11, 12):                  # letters in the middle of the box
                    n = (r - l) // 4
                    part = part[:n * 4] + b"\xdc\x82\x82\0\0\0\0\0" * (n // 2) * 2 + part[(n + n // 2 * 4) * 4:]
                    part = (part + b"\0" * (z - a))[:z - a]
                raw[a:z] = part
        return raw
