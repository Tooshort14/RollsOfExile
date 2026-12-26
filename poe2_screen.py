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
        self.say, self._stats, self._names, self._pairs = say, {}, {}, None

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
        if re.fullmatch(r"1 use remaining", body):
            return self.line("1 uses remaining", raw)
        for way in known:
            for rolled, one, other in re.findall(r"(\d[\d.]*\(([\d.]+)-([\d.]+)\))", body):       # the lists have only the range: "(36-40)% less" for 37(40-36)%
                for span in (f"({one}-{other})", f"({other}-{one})"):
                    if rolled not in way and span in way:
                        way = way.replace(span, rolled, 1)
            if self._same_numbers(body, way):
                return way
        return line

    @staticmethod
    def _same_numbers(english, here):
        """No number of the item is lost, and there is none it doesn't have: the lists hold lines with a number of their own."""
        size = lambda t: sorted(abs(float(n)) for n in re.findall(r"\d+(?:\.\d+)?", t))
        more = size(here)
        for n in size(english):
            if n not in more:
                return False
            more.remove(n)
        return not more or more == [1] and bool(re.search(r"\ban?\b|per second", english, re.I)) or more == [2] and "twice" in english.lower()

    def lines(self, lines, raw=""):
        """The lines of one mod. Two that the game writes as one here ("Adds Irradiated to a Map", "4 uses remaining") come back as one."""
        out, i = [], 0
        while i < len(lines):
            one = self._joined(lines[i:i + 2])
            out.append(one or self.line(lines[i], raw))
            i += 2 if one else 1
        return out

    def _joined(self, two):
        if self._pairs is None:
            self._pairs = {there: here for here, there in self.say.words.d["stats"].items() if "\n" in there}
        text = re.sub(r"\b1 use remaining", "1 uses remaining", "\n".join(two))
        numbers = re.findall(r"\d+(?:\.\d+)?", text)
        here = self._pairs.get(re.sub(r"\d+(?:\.\d+)?", "#", text), "") if len(two) == 2 else ""
        return here.replace("#", numbers[0]) if here.count("#") == len(numbers) == 1 else ""

    def name(self, english):
        """A base, orb, omen or unique item."""
        return self.say.words.name(english) or english

    def kind(self, english):
        """An item type: "Rings"."""
        return self.say._classes.get(english) or english

    def rarity(self, english):
        return self.say._rarity.get(english) or english


# ---------------------------------------------------------------- the app's own texts: menus, buttons, help
FILES = {"한국어": "App_text_ko.json"}         # in data/: {English: the other language}. {0}: whatever stands there, {#0}: only a number; in any order
_HOLE = re.compile(r"\{(#?\d)\}")
_NUMBER = r"[~≈<>+\-–(]*\d[\d.,/()\-–]*[kKmM]?"
_CUTS = ("\n", "   ·   ", "  ·  ", "   ")       # what the app puts between texts that stand by themselves
_LISTS = (" — ", ", ")                         # between the words of a list: all of them are known, or it stays as it is


class Texts:
    """English texts in another language. A text without one stays English, whole: nothing is blank, and no number is lost (tests/smoke_korean.py).
    names: what the game calls a thing here, by its English name, or None."""

    def __init__(self, pairs=None, names=None):
        self.whole, self.holes, self.made, self.missed, self.names = {}, [], {}, None, names or (lambda english: None)
        for en, other in (pairs or {}).items():
            if not other:
                continue
            if _HOLE.search(en):
                parts = _HOLE.split(en)
                body = "".join((f"(?P<h{p[-1]}>{_NUMBER if p[0] == '#' else '.+?'})") if i % 2 else re.escape(p) for i, p in enumerate(parts))
                self.holes.append((parts[0], re.compile(body, re.S), other))
            else:
                self.whole[en] = other
        self.holes.sort(key=lambda x: -len(x[1].pattern))      # the most exact one first

    def __call__(self, text):
        if not isinstance(text, str) or not text.strip():
            return text
        if text not in self.made:
            if len(self.made) > 20000:
                self.made.clear()
            out = self._turn(text)
            self.made[text] = out if out is not None else text
            if out is None and self.missed is not None and re.search("[A-Za-z]{2}", text):
                self.missed.add(text)
        return self.made[text]

    def _turn(self, text):
        """The text in the other language, or None: not known."""
        core = text.strip()
        got = self.whole.get(core) or self.names(core)
        if not got:
            for start, rx, other in self.holes:
                m = rx.fullmatch(core) if core.startswith(start) else None
                if m:
                    got = _HOLE.sub(lambda h: self._turn(m["h" + h[1][-1]]) or m["h" + h[1][-1]], other)
                    break
        for cut in () if got else _CUTS + _LISTS:
            if cut in core:
                parts = core.split(cut)
                turned = [self._turn(p) if p.strip() else None for p in parts]
                if all(turned) if cut in _LISTS else any(turned):
                    got = cut.join(p if t is None else t for p, t in zip(parts, turned))
                    break
        return text[:len(text) - len(text.lstrip())] + got + text[len(text.rstrip()):] if got else None


NONE = Texts()
_now = [NONE]
_KINDS = ("Label", "Button", "Checkbutton", "Radiobutton", "Menubutton", "Labelframe", "TLabel", "TButton", "TCheckbutton", "TRadiobutton", "TLabelframe", "TMenubutton")


def use(texts):
    _now[0] = texts or NONE


def say(english):
    """A text for a place that hook doesn't reach (the rows of a table), or to measure it."""
    return _now[0](english)


def hook(tk, ttk):
    """From here on every text a window shows goes through the chosen Texts, and the app's code still reads and saves the English one: each widget keeps its
    own in _said {what: (shown, English)}. Widgets, message boxes and drawn texts of tkinter come through Misc._options; headings of tables, titles of
    windows and drop-downs have a way of their own."""
    if getattr(tk.Misc, "_shown_by_us", False):
        return
    options, cget, heading, title = tk.Misc._options, tk.Misc.cget, ttk.Treeview.heading, tk.Wm.wm_title

    def turned(self, cnf, kw=None):
        both = dict(tk._cnfmerge((cnf, kw)) if kw else tk._cnfmerge(cnf) or {})
        drawn = getattr(self, "widgetName", "") == "canvas"
        for k in ("text", "message", "detail"):
            if isinstance(both.get(k), str):
                both[k] = _say(self, k, both[k], not drawn)
        if isinstance(both.get("title"), str) and "message" in both:
            both["title"] = _now[0](both["title"])
        return options(self, both)

    def answer(self, key):
        got = cget(self, key)
        return _meant(self, key, got) if key == "text" else got

    def head(self, column, option=None, **kw):
        if isinstance(kw.get("text"), str):
            kw["text"] = _say(self, "#" + str(column), kw["text"])
        got = heading(self, column, option, **kw)
        return _meant(self, "#" + str(column), got) if option == "text" and not kw else got

    def named(self, string=None):
        return title(self, string if string is None else _say(self, "title", string))
    tk.Misc._options, tk.Misc.cget, tk.Misc.__getitem__, tk.Misc._shown_by_us = turned, answer, answer, True
    ttk.Treeview.heading, tk.Wm.wm_title, tk.Wm.title = head, named, named
    _hook_canvas(tk.Canvas)
    _hook_boxes(tk, ttk.Combobox)


def _hook_canvas(Canvas):
    """Which English text each drawn one stands for (_drawn), for redraw."""
    create, change = Canvas.create_text, Canvas.itemconfigure

    def create_text(self, *where, **kw):
        i, drawn = create(self, *where, **kw), self.__dict__.setdefault("_drawn", {})
        if len(drawn) > 500:
            here = set(self.find_all())
            self._drawn = drawn = {k: t for k, t in drawn.items() if k in here}
        drawn[i] = kw.get("text", "")
        return i

    def itemconfigure(self, item, cnf=None, **kw):
        if "text" in kw:
            self.__dict__.setdefault("_drawn", {}).update({i: kw["text"] for i in self.find_withtag(item)})
        return change(self, item, cnf, **kw)
    Canvas.create_text, Canvas.itemconfigure, Canvas.itemconfig = create_text, itemconfigure, itemconfigure


def _say(w, what, english, keep=True):
    shown = _now[0](english)
    if keep:
        w.__dict__.setdefault("_said", {})[what] = (shown, english)
    return shown


def _meant(w, what, shown):
    """The English of what a widget shows; the text itself when it was written past us."""
    was = w.__dict__.get("_said", {}).get(what)
    return was[1] if was and was[0] == str(shown) else shown


def _hook_boxes(tk, Box):
    """A drop-down to pick from shows the other language; its variable, which is a saved setting, keeps the English word. Tk's box gets a variable of its own
    for that (_seen), and both follow each other. A box that a player types in is left alone."""
    init, configure, get, put, cget = Box.__init__, Box.configure, Box.get, Box.set, Box.cget

    class Quiet(tk.StringVar):
        def __del__(self):                                       # it's the app's variable: it stays when we let go of it
            pass

    def both(self):
        """[(English, shown)]: two words that would look the same stay English."""
        shown = [_now[0](x) for x in self._list]
        return [(x, s if shown.count(s) == 1 else x) for x, s in zip(self._list, shown)]

    def show(self):
        """The list and the picked word again, in the language of now."""
        pairs = both(self)
        self.tk.call(self._w, "configure", "-values", tuple(s for _, s in pairs))
        self._seen.set(dict(pairs).get(self._real.get(), self._real.get()))

    def take_over(self):
        if "_seen" in self.__dict__ or str(self.tk.call(self._w, "cget", "-state")) != "readonly":
            return
        name = str(self.tk.call(self._w, "cget", "-textvariable")); now = get(self)
        self._list = [str(x) for x in self.tk.splitlist(self.tk.call(self._w, "cget", "-values"))]
        self._real = Quiet(self, name=name) if name else tk.StringVar(self, now)
        self._seen = tk.StringVar(self)
        show(self)
        self.tk.call(self._w, "configure", "-textvariable", str(self._seen))

        def picked(*_):
            english = {s: x for x, s in both(self)}.get(self._seen.get(), self._seen.get())
            if english != self._real.get():
                self._real.set(english)

        def told(*_):
            shown = dict(both(self)).get(self._real.get(), self._real.get())
            if shown != self._seen.get():
                self._seen.set(shown)
        self._seen.trace_add("write", picked)
        trace = self._real.trace_add("write", told)
        self.bind("<Destroy>", lambda e: self._real.trace_remove("write", trace), add="+")

    def __init__(self, master=None, **kw):
        init(self, master, **kw)
        take_over(self)

    def config(self, cnf=None, **kw):
        kw = {**(cnf if isinstance(cnf, dict) else {}), **kw}
        if "_seen" not in self.__dict__ or "values" not in kw:
            got = configure(self, cnf if isinstance(cnf, str) else kw or None)
            take_over(self)
            return got
        self._list = [str(x) for x in kw.pop("values")]
        if kw:
            configure(self, kw)
        show(self)
    Box.__init__, Box.configure, Box.config = __init__, config, config
    Box.__setitem__ = lambda self, k, v: self.configure({k: v})
    Box.get = lambda self: self._real.get() if "_seen" in self.__dict__ else get(self)
    Box.set = lambda self, v: self._real.set(v) if "_seen" in self.__dict__ else put(self, v)
    Box.cget = Box.__getitem__ = lambda self, k: tuple(self._list) if k == "values" and "_seen" in self.__dict__ else cget(self, k)
    Box._show, Box._take_over = show, take_over


def redraw(w):
    """Everything in a window that is on the screen, in the language chosen now."""
    kind = w.winfo_class()
    if kind == "Canvas":
        for i in w.find_all():
            if w.type(i) == "text":
                w.itemconfigure(i, text=w.__dict__.get("_drawn", {}).get(i, w.itemcget(i, "text")))
    elif kind == "Treeview":
        for c in w["columns"]:
            w.heading(c, text=w.heading(c, "text"))
    elif kind == "TCombobox":
        w._show() if "_seen" in w.__dict__ else w._take_over()
    elif kind == "Toplevel" and "title" in w.__dict__.get("_said", {}):
        w.title(w._said["title"][1])
    elif kind in _KINDS and ("abelframe" in kind or not str(w.tk.call(w._w, "cget", "-textvariable"))):
        text = str(w.tk.call(w._w, "cget", "-text"))
        if text:
            w.configure(text=_meant(w, "text", text))
    for child in w.winfo_children():
        redraw(child)
