"""A pretend Temple Console as a picture, for the tests: the board, the cards on the left and the medallions on the right, drawn with the app's own small icons.
After drawConsole() in the tests of Temple Solver (HonorCodes, Mozilla Public License 2.0)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import poe2_temple as TP
from poe2_temple_page import ICON, MEDAL

STONE = (8, 11, 13, 16, 18, 21, 23, 25, 28, 32, 36, 42, 47, 60)


def console(board, cards=(), medals=(), dx=32, lit=()):
    """(width, height, RGBA). board: {"E9": "path", "D8": "smithy"}; a Path may name its exits: "path:7"."""
    icons = TP.icons()
    dy = dx * 6 / 7
    w, h = round(dx * 37), round(dx * 20.8)
    x, y = w / 2, dx * 3.15
    px = bytearray(b"\x06\x06\x06\xff" * (w * h))

    def put(col, row, c):
        if 0 <= col < w and 0 <= row < h:
            at = (row * w + col) * 4
            px[at:at + 3] = bytes(c)

    def place(col, row):
        return x + (col - row) * dx, y + (col + row) * dy

    def diamond(cx, cy, rx, ry, paint):
        for row in range(int(cy - ry) + 1, int(cy + ry) + 1):
            for col in range(int(cx - rx) + 1, int(cx + rx) + 1):
                u, v = (col - cx) / rx, (row - cy) / ry
                d = abs(u) + abs(v)
                c = paint(d, (u + v) / 2, (v - u) / 2, col, row) if d <= 1 else None
                if c:
                    put(col, row, c)

    def icon(cx, cy, name, r):
        iw, ih, raw = icons[name]
        for row in range(int(cy - r) + 1, int(cy + r) + 1):
            for col in range(int(cx - r) + 1, int(cx + r) + 1):
                a, b = min(iw - 1, int(((col - cx) / (2 * r) + .5) * iw)), min(ih - 1, int(((row - cy) / (2 * r) + .5) * ih))
                at = (b * iw + a) * 4
                t = raw[at + 3] / 255
                put(col, row, [round(raw[at + k] * t + 20 * (1 - t)) for k in range(3)])

    def path(mask):
        def paint(d, u, v, _c, _r):
            # u runs to the southeast, v to the southwest
            arms = [(-v, abs(u), 1), (u, abs(v), 2), (v, abs(u), 4), (-u, abs(v), 8)]
            across = min((side for along, side, bit in arms if mask & bit and along > -.17), default=1)
            if d > .99:
                return None
            return (92, 82, 56) if .12 < across < .17 else (24, 21, 15) if across < .12 else (15, 17, 16) if .84 < d < .92 else (9, 9, 9)
        return paint
    for k in range(9):
        for col, row in ((k, -1), (k, 9), (-1, k), (9, k)):
            diamond(*place(col, row), dx, dy, lambda d, u, v, a, b: (STONE[(a * 5 + b * 3) % 14],) * 3 if d < .94 else None)
    tiles = {(int(k[1]) - 1) * 9 + "ABCDEFGHI".index(k[0]): v for k, v in board.items()}
    for i in range(81):
        cx, cy = place(i % 9, i // 9)
        what, _c, mask = (tiles.get(i) or "").partition(":")
        green = ("ABCDEFGHI"[i % 9] + str(i // 9 + 1)) in lit
        if what == "path":
            diamond(cx, cy, dx, dy, path(int(mask or 15)))
        elif what:
            diamond(cx, cy, dx, dy, lambda d, *_: (92, 82, 56) if .72 < d < .8 else (30, 26, 20) if d < .72 else None)
            icon(cx, cy, ICON[what], dx * .385)
        else:
            edge, ground = ((40, 46, 18), (12, 13, 8)) if green else ((15, 17, 16), (9, 9, 9))
            diamond(cx, cy, dx, dy, lambda d, *_, e=edge, g=ground: e if .84 < d < .92 else g if d < .92 else None)
    icon(x + 5 * dx, y + 3 * dy, ICON["atziri"], dx * .385)
    for n, what in enumerate(cards):
        cy = y + 8 * dy + (n * 2 + 1 - len(cards)) * 1.035 * dx
        what, _c, mask = what.partition(":")
        diamond(x - 13 * dx, cy, dx * 1.13, dx * .95, lambda d, *_: (80, 66, 40) if d > .95 else (10, 10, 9))
        if what == "path":
            diamond(x - 13 * dx, cy, dx * .9, dx * .9 * 6 / 7, path(int(mask or 15)))
        else:
            icon(x - 13 * dx, cy, ICON[what], dx * .385)
    return w, h, bytes(px)
