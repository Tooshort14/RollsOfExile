"""
The Temple: reads the Temple Console from the screen and plans the turn (no GUI here; the page is TemplePage in poe2_roller.py).

- data/temple.zip holds Temple Solver by HonorCodes (github.com/HonorCodes/a-temple-solver, Mozilla Public License 2.0) with our own page logic around it. The source is
  the folder temple, packed by temple/build.py. It is JavaScript and runs in QuickJS (the library "quickjs-ng"), which can calculate and nothing else: no files, no network.
  What has to be quick when it reads a picture is done by LuaJIT (temple/fast.lua, the library "lupa"). Without lupa it works, too, but reading takes 15 seconds.
- Solver: the window's side. Everything happens on a thread of its own, one thing after the other; the answer comes back through a function. The answer to
  everything is the whole page as plain data (temple/page.mjs, page()): the board, the steps, the buttons. The window draws it and sends clicks back.
- The temple is kept in temple.json in the app's data folder. Nothing goes online, nothing is pressed or clicked in the game: it is the same in Full and Safe.
- worth(): the rooms that give something to sell at tier III, by what it sells for and how many runs it takes to get there.

Every number is an estimate: the planner's rules are players' measurements.
"""
import base64
import json
import os
import queue
import statistics
import struct
import sys
import threading
import time
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "data", "temple.zip")
KEPT = "temple.json"
SOURCE = "https://github.com/HonorCodes/a-temple-solver"
STACK = 32 * 1024 * 1024                      # the planner calls itself often
MOST_LINES = 1600                             # a higher picture is halved: 4K becomes 1080 lines
_BYTES = {"image": {3}, "greys": {3}, "even": {1}, "icon": {0}, "match": {1, 4}, "period": {0}}       # fast.lua: which of its arguments are bytes ...
_NUMBER = {"icon", "period"}                                                                           # ... and which answers are a number


def missing():
    """What the page needs and isn't there: "library", "file" or ""."""
    import importlib.util
    if not getattr(sys, "frozen", False) and importlib.util.find_spec("_quickjs") is None:
        return "library"
    return "" if os.path.exists(FILE) else "file"


def icons(path=FILE):
    """{name: (width, height, its RGBA bytes)} of the small room and medallion icons."""
    with zipfile.ZipFile(path) as z:
        return {n: (w, h, z.read("icons/" + n)) for n, (w, h) in json.loads(z.read("icons.json")).items()}


def about(path=FILE):
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read("about.json"))


def licence(path=FILE):
    with zipfile.ZipFile(path) as z:
        return z.read("LICENSE").decode("utf-8")


def png(w, h, rgba):
    """RGBA bytes as a PNG, for the window."""
    rows = b"".join(b"\0" + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    chunk = lambda kind, body: struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b"")


def scaled(w, h, rgba, size, dim=1.0):
    """The icon in a square of that many points, smoothed: every new point is the average of what it covers, or of what lies around it when the icon
    gets bigger. dim: less than 1 makes it see-through."""
    k = max(w, h) / size
    W, H = max(1, round(w / k)), max(1, round(h / k))
    out = bytearray(size * size * 4)
    left, top = (size - W) // 2, (size - H) // 2

    def spans(n, full):
        r = []
        for i in range(n):
            a, b = i * full / n, (i + 1) * full / n
            if b - a < 1:
                a = max(0.0, min(full - 1.0, (a + b) / 2 - .5))
                b = a + 1
            cells, at = [], int(a)
            while at < b - 1e-9 and at < full:
                cells.append((at, min(b, at + 1) - max(a, at)))
                at += 1
            r.append(cells)
        return r
    cols, lines = spans(W, w), spans(H, h)
    for y, ys in enumerate(lines):
        for x, xs in enumerate(cols):
            r = g = b = a = area = 0.0
            for j, v in ys:
                for i, u in xs:
                    at, part = (j * w + i) * 4, u * v
                    al = rgba[at + 3] * part
                    r, g, b, a, area = r + rgba[at] * al, g + rgba[at + 1] * al, b + rgba[at + 2] * al, a + al, area + part
            if a:
                at = ((y + top) * size + x + left) * 4
                out[at:at + 4] = bytes((min(255, round(r / a)), min(255, round(g / a)), min(255, round(b / a)), min(255, round(a / area * dim))))
    return bytes(out)


def rgba(bgra):
    """A picture of the screen the way the reader wants it. Windows gives blue first, and nothing in the fourth byte."""
    out = bytearray(bgra)
    out[0::4], out[2::4], out[3::4] = bgra[2::4], bgra[0::4], b"\xff" * (len(bgra) // 4)
    return bytes(out)


class Planner:
    """The planner itself. Everything from one thread."""

    def __init__(self, path=FILE, fast=True):
        import quickjs
        with zipfile.ZipFile(path) as z:
            code, lua, sizes = z.read("solver.js").decode("utf-8"), z.read("fast.lua"), json.loads(z.read("icons.json"))
            pictures = {n: [w, h, base64.b64encode(z.read("icons/" + n)).decode()] for n, (w, h) in sizes.items()}
        self.lua = self._lua(lua) if fast else None
        self.js = quickjs.Context()
        self.js.set_max_stack_size(STACK // 4)
        self.js.set_memory_limit(1024 * 1024 * 1024)
        if self.lua:
            self.js.add_callable("native", self._native)
        self.js.eval(code)
        self.js.set("given", json.dumps(pictures))
        self.js.eval("globalThis.learnt = null; temple.learn(JSON.parse(given)).then((n) => { learnt = n }, (e) => { learnt = String(e) }); given = null")
        while self.js.execute_pending_job():
            pass
        if self.js.eval("learnt") != len(pictures):
            raise RuntimeError(f"the icons: {self.js.eval('learnt')}")

    @staticmethod
    def _lua(code):
        """fast.lua's functions, or None where there is no LuaJIT that compiles: interpreted it would be slower than the JavaScript."""
        try:
            import lupa.luajit21 as lj
            lua = lj.LuaRuntime(encoding=None, register_eval=False, register_builtins=False)
            return lua.execute(code) if lua.eval(b"(jit.status())") else None
        except Exception:
            return None

    def _native(self, name, given):
        args, which = json.loads(given), _BYTES.get(name, ())
        out = self.lua(name.encode(), *(base64.b64decode(v) if i in which else v for i, v in enumerate(args)))
        return repr(out) if name in _NUMBER else base64.b64encode(out or b"").decode()

    def _call(self, name, *args):
        """One of temple's functions. Texts go over as variables: a long one in the code itself would be read twice."""
        for i, a in enumerate(args):
            self.js.set(f"arg{i}", a)
        try:
            return self.js.eval(f"temple.{name}({', '.join(f'arg{i}' for i in range(len(args)))})")
        finally:
            for i in range(len(args)):
                self.js.set(f"arg{i}", None)

    def load(self, saved=""):
        return json.loads(self._call("load", saved or ""))

    def act(self, what):
        """what: "offer:garrison" or a list of its parts, when one of them may hold a colon."""
        return json.loads(self._call("act", *(what.split(":") if isinstance(what, str) else [str(x) for x in what])))

    def page(self):
        return json.loads(self._call("page"))

    def _picture(self, w, h, pixels):
        if h > MOST_LINES and self.lua:
            pixels, w, h = self.lua(b"half", w, h, pixels), w // 2, h // 2
        return w, h, base64.b64encode(pixels).decode()

    def see(self, w, h, pixels):
        """The page after a picture of the screen (RGBA). "scale": how many points of the screen one point of the picture was."""
        W, H, text = self._picture(w, h, pixels)
        try:
            return dict(json.loads(self._call("see", W, H, text)), scale=w / W)
        finally:
            if self.lua:
                self.lua(b"forget")

    def screen(self, w, h, bits):
        """see() for what Windows gives: blue first."""
        return self.see(w, h, rgba(bits))

    def scan(self, w, h, pixels):
        """Only what the reader sees, for the tests."""
        out = json.loads(self._call("scan", *self._picture(w, h, pixels)))
        if self.lua:
            self.lua(b"forget")
        return out


class Solver:
    """The window's side: then(page, error) comes on the planner's own thread, so the window passes it on to itself. The temple is saved after every change."""

    def __init__(self, folder, planner=Planner):
        self.path, self.make = os.path.join(folder, KEPT), planner
        self.q, self.thread, self.lock, self.saved = queue.Queue(), None, threading.Lock(), None

    def ask(self, what, *args, then):
        """what: "page", "act" or "see", with what Planner's function of that name takes."""
        self.q.put((what, args, then))
        with self.lock:
            if self.thread is None or not self.thread.is_alive():
                old = threading.stack_size(STACK)
                try:
                    self.thread = threading.Thread(target=self._run, daemon=True)
                    self.thread.start()
                finally:
                    threading.stack_size(old)

    def close(self):
        self.q.put(None)

    def _kept(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return f.read()
        except (FileNotFoundError, UnicodeDecodeError):
            return ""                                       # another error goes on: a file that is only locked for a moment isn't an empty temple, and the next click would save that over it

    def _keep(self, text):
        if text == self.saved:
            return ""
        try:
            with open(self.path + ".new", "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(self.path + ".new", self.path)
            self.saved = text
            return ""
        except OSError as e:
            return f"Your temple couldn't be saved: {e}"

    def _run(self):
        planner = None
        while True:
            job = self.q.get()                              # it stays for as long as the app is open: a run takes longer than any pause, and the steps to undo and an open question would be gone (it is 10 MB)
            if job is None:
                return
            what, args, then = job
            try:
                if planner is None:
                    planner = self.make()
                    self.saved = self._kept()
                    first = planner.load(self.saved)
                    page = first if what == "page" else None
                else:
                    page = None
                page = page or getattr(planner, what)(*args)
                text = page.pop("save")
                page["unsaved"] = "" if what == "page" else self._keep(text)                       # only looking at it writes nothing
                then(page, "")
            except Exception as e:
                planner = None                              # whatever state it was in: the next question starts from what was saved
                then(None, f"{type(e).__name__}: {e}"[:600])
            job = args = then = page = None                 # nothing holds on to the picture while it waits


# ---------------------------------------------------------------- what the rooms give
# What stands in a room at tier III and sells on the Currency Exchange (game data by raiddex.com and poexile.com, read 1 Jan 2027). runs: how many runs it took in our
# own simulation from an empty temple (temple/simulate.mjs: 6 cards, a run takes a tenth of the tiles; each number from a third of the cards being Paths, as Temple Solver has it, to half, as the wiki says): half of the temples had it by the first
# number, 9 in 10 by the second. Without medallions. ALTAR: these two grow with Sacrifice Room cards, and the simulation gives one every run once the Altar stands. How often they really come, nobody has
# counted. With one in a third of the runs it takes 10 to 13 runs (9 in 10: 30 to 33) for the Apex and 11 (27 to 29) for the Cathedral, so the page names the condition.
ROOMS = (("corruption", "Locus of Corruption", ("Architect's Orb",), False), ("sacrifice", "Apex of Oblation", ("Vaal Cultivation Orb",), False),
         ("alchemy", "Grand Phylactory", ("Core Destabiliser",), False), ("thaumaturge", "Thaumaturge's Cathedral", ("Crystallised Corruption",), False),
         ("smithy", "Golden Forge", ("Vaal Armourer's Infuser", "Vaal Blacksmith's Infuser", "Vaal Arcanist's Infuser", "Vaal Catalysing Infuser"), True))
ALTAR = ("sacrifice", "thaumaturge")
RUNS = {"corruption": ((8, 11), (21, 23)), "sacrifice": ((6, 6), (16, 19)), "alchemy": ((10, 12), (21, 26)), "thaumaturge": ((7, 10), (16, 22)), "smithy": ((9, 12), (18, 25))}


def worth(price_of):
    """[{id, room, gives, prices [(name, Divine Orbs or None)], low, high, runs, unlucky, each, stays}], the best first. price_of(name): Divine Orbs or None.
    each: Divine Orbs per run to get there, for a room that gives one known thing; None where the price is unknown or luck decides which one comes."""
    out = []
    for rid, room, names, stays in ROOMS:
        prices = [(n, price_of(n)) for n in names]
        known = [p for _n, p in prices if p is not None]
        half, most = RUNS[rid]                              # the larger number of each counts for the order: nobody knows which is right
        out.append({"id": rid, "room": room, "prices": prices, "stays": stays, "runs": half, "unlucky": most, "low": min(known) if known else None, "high": max(known) if known else None,
                    "gaps": len(names) - len(known), "middle": statistics.median(known) if len(known) == len(names) else None, "each": known[0] / half[1] if len(names) == 1 and known else None})
    return sorted(out, key=lambda r: (r["each"] is None, -(r["each"] or 0), -(r["high"] or 0)))


def best(rows):
    """The currency room that brings most per run at today's prices, or "" when no price is known."""
    return rows[0]["id"] if rows and rows[0]["each"] is not None else ""
