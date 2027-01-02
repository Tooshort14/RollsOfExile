"""
The Temple page: draws what the planner says (poe2_temple.py, temple/page.mjs) and sends the player's clicks back. ui: the module poe2_roller (its colours and widgets).

Left the board, right this turn; under them what the rooms sell for today and what the temple gives. Every answer of the planner is the whole page, so the right side is built
anew each time: _blocks() makes widgets of the planner's parts (a title, a step, a row of chips ...), the same few kinds for everything.
"""
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import ttk

import poe2_temple as TP

ICON = {"access": "IconAccessChamber", "alchemy": "IconAlchemyLab", "architect": "IconArchitect", "armoury": "IconArmoury", "atziri": "IconAtziri", "commander": "IconCommander",
        "corruption": "IconCorruption", "surgeon": "IconFleshSurgeon", "garrison": "IconGarrison", "generator": "IconGenerator", "golem": "IconGolemWorks", "reward": "IconRewardCurrency",
        "extraction": "IconRewardExtract", "gems": "IconRewardGem", "augments": "IconRewardSocketable", "tablets": "IconRewardTablet", "uniques": "IconRewardUnique",
        "sacrifice": "IconSacrificialChamber", "smithy": "IconSmithy", "synth": "IconSynthflesh", "thaumaturge": "IconThaumaturge", "transcendent": "IconTranscendentBarracks",
        "vault": "IconVault", "legion": "IconViperLegionBarracks", "spymaster": "IconViperSpymaster", "sacrificial": "SacrificeRoom",
        **{b: "IconBiome" + b for b in ("Desert", "Forest", "Grass", "Mountain", "Swamp", "Water")}}
MEDAL = {"add": "MedallionBonusRoom", "extra": "MedallionExtraRewardRoom", "upgrade": "MedallionLevelUpRoom", "lock": "MedallionPreventDeletionOfRoom",
         "waystone": "MedallionRandomWaystoneModifier", "reroll": "MedallionRerollRemainingRewardRoom", "reward": "MedallionRerollRewardRoom"}
ROMAN = ("", "I", "II", "III", "IV")
MOST_POINTS = 40_000_000                     # of a picture the player opens: two 4K screens side by side have 17 million
GOALS = (("farm", "Full temple", "Fill the temple with rooms that make each other better, leave the Architect alive and clear it every run: currency, gold and gear."),
         ("money", "Currency room", "Get one room to tier III next to your road and take the currency in it. Which one: see WORTH SELLING TODAY."),
         ("smithies", "Smithies", "Collect a Vaal Infuser from every tier III and IV forge each run and sell them. The forges stay."),
         ("rush", "Atziri", "The shortest way to Atziri's vault."),
         ("custom", "Layout", "Follow a layout you built or got from another player, by its code."))
TILE, ROAD, ROOM = "#171a20", "#57492c", "#22303f"
KEYS = ("f1", "f2", "f3", "f4", "f5", "f11", "f12", "home", "end", "insert", "page_up", "page_down")


def centre(i, x, y, dx, dy):
    """The middle of a tile. x, y: of the first one (A1). dx, dy: half a tile."""
    c, r = i % 9, i // 9
    return x + (c - r) * dx, y + (c + r) * dy


def tile_at(px, py, x, y, dx, dy):
    """The tile under a point, or None."""
    a, b = (px - x) / dx, (py - y) / dy
    c, r = round((a + b) / 2), round((b - a) / 2)
    return r * 9 + c if 0 <= c < 9 and 0 <= r < 9 else None


def span(two):
    """(8, 11): "8 to 11"; (6, 6): "6"."""
    return f"{two[0]} to {two[1]}" if two[0] != two[1] else f"{two[0]}"


class Board(tk.Canvas):
    """The temple: 81 tiles on their corner, like the console in the game. said(words): what is under the mouse."""

    def __init__(self, page, parent):
        super().__init__(parent, bg=page.ui.CARD, highlightthickness=0, width=10, height=10, cursor="hand2")
        self.page, self.ui, self.cells, self.geo, self.over = page, page.ui, [], None, None
        self.bind("<Configure>", lambda e: self.after_idle(self.draw))
        self.bind("<Button-1>", lambda e: self._click(e, "cell:"))
        self.bind("<Button-3>", lambda e: self._click(e, "clearTile:"))
        self.bind("<Motion>", self._move)
        self.bind("<Leave>", lambda e: self._hover(None))

    def show(self, cells):
        self.cells = cells
        self.draw()

    def draw(self):
        w = self.winfo_width()
        if w < 60 or not self.cells:
            return
        s = self.ui.ui_scale(self)
        dx = min((w - 24 * s) / 18, 44 * s)
        if self.geo and 0 < dx - self.geo[2] < 1.5 * s and self.geo[2] >= 2:
            dx = self.geo[2]                    # a little more room: it stays as it is. It would be higher, the page's scroll bar would come, take the room away and go again, without end
        dy = dx * 6 / 7
        x, y = w / 2, 1.9 * dy + 4
        self.geo = (x, y, dx, dy)
        high = round(y + 17.2 * dy)
        if abs(int(float(self.cget("height"))) - high) > 1:
            self.configure(height=high)
        self.delete("all")
        small, tag = ("Segoe UI", max(6, round(dx / s / 4.4))), ("Segoe UI Semibold", max(6, round(dx / s / 4)))
        for k in range(9):
            if k not in (4, 5):
                cx, cy = centre(k, *self.geo)
                self.create_text(cx + dx * .8, cy - dy * .75, text="ABCDEFGHI"[k], fill=self.ui.MUTED, font=small)
            cx, cy = centre(k * 9, *self.geo)
            self.create_text(cx - dx * .8, cy - dy * .75, text=str(k + 1), fill=self.ui.MUTED, font=small)
        cx, cy = centre(4, *self.geo)
        self._tile(cx + dx, cy - dy, "#2b2013", self.ui.ACCENT)
        self._icon(cx + dx, cy - dy, "atziri")
        cx, cy = centre(76, *self.geo)
        self.create_oval(cx - dx * 1.45, cy + dy * .55, cx - dx * .55, cy + dy * 1.45, outline=self.ui.GREEN, width=round(2 * s))
        self.create_text(cx - dx * 1.6, cy + dy * 1.45, text="Entrance", fill=self.ui.GREEN, font=small, anchor="e")
        for top in (False, True):                                 # the marked ones last, so that their frames are whole
            for i, c in enumerate(self.cells):
                if top == bool(c.get("n") or c.get("lit") or c.get("lost") or c.get("asked") or c.get("up")):
                    self._cell(i, c, small, tag, s)

    def _tile(self, cx, cy, fill, edge, width=1, dash=None):
        _x, _y, dx, dy = self.geo
        g = 1.5
        self.create_polygon(cx, cy - dy + g, cx + dx - g, cy, cx, cy + dy - g, cx - dx + g, cy, fill=fill, outline=edge, width=width, **({"dash": dash} if dash else {}))

    def _icon(self, cx, cy, name, dim=1.0):
        img = self.page.icon(name, round(self.geo[2] * 1.02), dim)
        if img:
            self.create_image(round(cx), round(cy), image=img)

    def _road(self, cx, cy, mask, colour):
        _x, _y, dx, dy = self.geo
        w = dx * .15
        for bit, (sx, sy) in ((1, (1, -1)), (2, (1, 1)), (4, (-1, 1)), (8, (-1, -1))):
            if mask & bit:
                ex, ey = cx + sx * dx * .49, cy + sy * dy * .49
                px, py = sx * w, -sy * w * 6 / 7
                self.create_polygon(cx - px, cy - py, ex - px, ey - py, ex + px, ey + py, cx + px, cy + py, fill=colour, outline="")
        self.create_polygon(cx, cy - w * 1.15, cx + w * 1.35, cy, cx, cy + w * 1.15, cx - w * 1.35, cy, fill=colour, outline="")

    def _cell(self, i, c, small, tag, s):
        ui, (cx, cy), (_x, _y, dx, dy) = self.ui, centre(i, *self.geo), self.geo
        room, fill, edge, width, dash = c.get("id"), TILE, ui.BORDER, 1, None
        if room and room != "path":
            fill, edge = ROOM, "#3d5a80"
        if room == "architect":
            fill, edge = "#3a1f22", "#8a4244"
        if c.get("route"):
            edge, width, dash = "#4fb3a5", round(2 * s), None if room else (4, 3)
        if c.get("gap"):
            edge, width = ui.ORANGE, round(2 * s)
        if c.get("lost"):
            fill, edge, width = "#2a1719", ui.RED, round(2 * s)
        if c.get("up"):
            edge, width = ui.BLUE, round(2 * s)
        if c.get("n"):
            fill, edge, width = "#1f3a2b" if room != "path" else "#2c3420", ui.GREEN, round(2 * s)
        if c.get("lit") or c.get("asked"):
            fill, edge, width = "#26331a", ui.ACCENT, round(2 * s)
        self._tile(cx, cy, fill, edge, width, dash)
        if room == "path":
            self._road(cx, cy, c["mask"], "#7a6138" if c.get("n") else "#4a4030" if c.get("rebuilt") else ROAD)
        elif room:
            self._icon(cx, cy - (dy * .1 if c.get("t") else 0), room)
        elif c.get("lost") and c.get("was"):
            self._icon(cx, cy, c["was"]["id"], .35) if c["was"]["id"] != "path" else self._road(cx, cy, c["was"]["mask"], "#3a2a2c")
            self.create_text(cx, cy, text="✕", fill=ui.RED, font=tag)
        elif c.get("next"):
            self._icon(cx, cy, c["next"]["id"], .28) if c["next"]["id"] != "path" else self._road(cx, cy, 15, "#23262b")
        if c.get("t"):
            self.create_text(cx, cy + dy * .68, text=ROMAN[c["t"]], fill=ui.ACCENT, font=small)
        for key, sign, colour in (("locked", "●", ui.BLUE), ("up", "▲", ui.BLUE), ("lit", "✓", ui.ACCENT), ("asked", "?", ui.ACCENT), ("along", "★", "#4fb3a5")):
            if c.get(key):
                self.create_text(cx + dx * .42, cy - dy * .1, text=sign, fill=colour, font=tag)
        if c.get("n"):
            r, top = dx * .27, cy - dy * .62
            self.create_oval(cx - r, top - r, cx + r, top + r, fill=ui.GREEN, outline="")
            self.create_text(cx, top, text=str(c["n"]), fill="#0c1a10", font=tag)

    def _at(self, e):
        return tile_at(e.x, e.y, *self.geo) if self.geo else None

    def _click(self, e, act):
        i = self._at(e)
        if i is not None:
            self.page.act(act + str(i))

    def _move(self, e):
        i = self._at(e)
        if i != self.over:
            self._hover(i)

    def _hover(self, i):
        self.over = i
        self.delete("over")
        if i is None or not self.cells:
            return self.page.said("")
        cx, cy = centre(i, *self.geo)
        _x, _y, dx, dy = self.geo
        self.create_polygon(cx, cy - dy + 2, cx + dx - 2, cy, cx, cy + dy - 2, cx - dx + 2, cy, fill="", outline=self.ui.TEXT, tags="over")
        c = self.cells[i]
        at = "ABCDEFGHI"[i % 9] + str(i // 9 + 1)
        words = c.get("name") or (f"{c['was']['name']} goes" if c.get("was") else f"{c['next']['name']} comes here" if c.get("next") else "Empty")
        for key, more in (("n", f"step {c.get('n')}"), ("up", "upgrade it"), ("gap", "not connected"), ("locked", "protected"), ("rebuilt", "rebuilt: takes no new Paths")):
            if c.get(key):
                words += " · " + more
        self.page.said(f"{at} · {words}")


class TemplePage:
    """app: the window. Everything that isn't there on this PC (the library, Windows' screen) is said in words and the rest works."""

    def __init__(self, app, ui, folder):
        self.app, self.ui, self.pics, self.raw, self.page_now, self.open_folds = app, ui, {}, None, None, set()
        self.solver, self.busy, self.wide, self.redraw, self.taken, self.drawn, self.told = TP.Solver(folder), False, 0, None, None, 0.0, None
        root = app._tab("Temple")
        root.columnconfigure(0, weight=11, uniform="t")
        root.columnconfigure(1, weight=9, uniform="t")
        head = tk.Frame(root, bg=ui.BG)
        head.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        app._head(head, "Temple", "Reads the Temple Console from your screen and says which card goes where.")
        left, right = tk.Frame(root, bg=ui.BG), tk.Frame(root, bg=ui.BG)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        right.grid(row=1, column=1, sticky="nsew")
        self._left(left)
        self._right(right)

    # ---- the cards ----
    def _left(self, box):
        ui = self.ui
        outer, f = self.app._card(box, "YOUR TEMPLE")
        outer.pack(fill="x", pady=(0, 12))
        f.columnconfigure(0, weight=1)
        bar = tk.Frame(f, bg=ui.CARD)
        bar.grid(row=1, column=0, sticky="ew")
        self.read_btn = ttk.Button(bar, text="Read the screen", style="Accent.TButton", command=self.read_now)
        self.read_btn.pack(side="left")
        ui.Tooltip(self.read_btn, "Reads the Temple Console from the game's window, also when this app is in front. The console has to be open and nothing may lie over it.")
        self.undo_btn = ttk.Button(bar, text="Undo", command=lambda: self.act("undo"))
        self.undo_btn.pack(side="left", padx=(8, 0))
        self.more_btn = ttk.Button(bar, text="Options", command=lambda: self.act("options"))
        self.more_btn.pack(side="left", padx=(8, 0))
        ui.Tooltip(self.more_btn, "The Temple tree, the Snake, and starting over.")
        row = tk.Frame(f, bg=ui.CARD)
        row.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        ttk.Label(row, text="Key in the game").pack(side="left")
        self.key_box = ttk.Combobox(row, textvariable=self.app.vars["temple_key"], values=["Off"] + [ui.hk_show(k) for k in KEYS], state="readonly", width=max(len(ui.hk_show(k)) for k in KEYS))
        self.key_box.pack(side="left", padx=(8, 0))
        self.key_box.bind("<<ComboboxSelected>>", lambda e: self.key_changed())
        ui.InfoIcon(row, "Press it in the game with the Temple Console open. The app takes one picture of the screen where the game's window is and reads your board, cards and medallions from it. "
                         "It presses nothing and clicks nothing.").pack(side="left", padx=(6, 0))
        self.file_btn = ttk.Button(row, text="Open a picture …", style="Small.TButton", command=self.open_picture)
        self.file_btn.pack(side="right")
        ui.Tooltip(self.file_btn, "A screenshot of the console, saved as PNG.")
        self.key_note = tk.Label(f, text="", bg=ui.CARD, fg=ui.ORANGE, font=("Segoe UI", 9), anchor="w", justify="left")
        self.views = tk.Frame(f, bg=ui.CARD)
        self.views.grid(row=4, column=0, sticky="w", pady=(10, 0))
        self.board = Board(self, f)
        self.board.grid(row=5, column=0, sticky="ew", pady=(6, 0))
        self.under = tk.Label(f, text="", bg=ui.CARD, fg=ui.TEXT, font=("Segoe UI", 9), anchor="w")
        self.under.grid(row=6, column=0, sticky="ew")
        self.gap_lbl = tk.Label(f, text="", bg=ui.CARD, fg=ui.ORANGE, font=("Segoe UI", 9), anchor="w", justify="left")
        ui.wraps_in(self.gap_lbl)
        outer, f = self.app._card(box, "WHAT YOUR TEMPLE GIVES")
        outer.pack(fill="x")
        f.columnconfigure(0, weight=1)
        self.status = tk.Label(f, text="", bg=ui.CARD, fg=ui.TEXT, font=("Segoe UI Semibold", 10), anchor="w")
        self.status.grid(row=1, column=0, sticky="ew")
        self.mods = tk.Label(f, text="", bg=ui.CARD, fg=ui.MUTED, font=("Segoe UI", 9), anchor="w", justify="left")
        self.mods.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        ui.wraps_in(self.mods)
        note = tk.Label(box, text="The planning is Temple Solver by HonorCodes (Mozilla Public License 2.0). Its rules are players' measurements, so every plan is an estimate.",
                        bg=ui.BG, fg=ui.MUTED, font=("Segoe UI", 8), anchor="w", justify="left", cursor="hand2")
        note.pack(fill="x", pady=(10, 0))
        ui.wraps_in(note)
        note.bind("<Button-1>", lambda e: webbrowser.open(TP.SOURCE))
        ui.Tooltip(note, "Opens Temple Solver's page on GitHub, with its source. The app's own copy and the licence are in the folder temple of this app's source.")

    def _right(self, box):
        ui = self.ui
        outer, f = self.app._card(box, "GOAL")
        outer.pack(fill="x", pady=(0, 12))
        f.columnconfigure(0, weight=1)
        self.goals = tk.Frame(f, bg=ui.CARD)
        self.goals.grid(row=1, column=0, sticky="ew")
        outer, f = self.app._card(box, "THIS TURN")
        outer.pack(fill="x", pady=(0, 12))
        f.columnconfigure(0, weight=1)
        self.heard = tk.Frame(f, bg=ui.CARD)
        self.heard.grid(row=1, column=0, sticky="ew")
        self.turn = tk.Frame(f, bg=ui.CARD)
        self.turn.grid(row=2, column=0, sticky="ew")
        f.bind("<Configure>", self._resized, add="+")
        outer, f = self.app._card(box, "WORTH SELLING TODAY")
        outer.pack(fill="x")
        f.columnconfigure(0, weight=1)
        self.worth_box = tk.Frame(f, bg=ui.CARD)
        self.worth_box.grid(row=1, column=0, sticky="ew")
        self.worth_lbl = tk.Label(f, text="", bg=ui.CARD, fg=ui.MUTED, font=("Segoe UI", 9), anchor="w", justify="left")
        self.worth_lbl.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        ui.wraps_in(self.worth_lbl)
        self.worth_btn = ttk.Button(f, text="Load prices", style="Small.TButton", command=self.load_prices)
        self.worth_btn.grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _resized(self, e):
        """Another width: the texts are broken anew. Not for a little more room: while the page is built it is shorter for a moment, the scroll bar goes and comes back, and each of its steps would
        build the page again, without end."""
        if e.width < self.wide - 6 or e.width > self.wide + 24 * self.ui.ui_scale(self.app):
            self.wide = e.width
            if self.redraw:
                self.app.after_cancel(self.redraw)
            self.redraw = self.app.after(80, self._again)

    def _again(self):
        self.redraw = None
        if self.page_now:
            self.show(self.page_now)

    # ---- the planner ----
    def opened(self):
        """The player came to this page."""
        self.show_worth()
        need = TP.missing()
        if need:
            return self._trouble("This page needs one more library (quickjs-ng). Close the app and start it with " + self.ui.DK.words()["start"] + ": it gets it by itself. If that doesn't help, it needs the internet and Python 3.10 or newer." if need == "library"
                                 else "A file of this page is missing (data/temple.zip). Install the app again.")
        if self.page_now is None and not self.busy:
            self._ask("page")

    def _ask(self, what, *args):
        self.busy = True
        self.told = self.told if what == "page" else None

        def then(page, error):
            self.app.q.put(("engine", lambda: self._answer(page, error)))
        self.solver.ask(what, *args, then=then)

    def act(self, what):
        if self.page_now is not None and not self.busy:              # the second click of a double click is meant for what was there before
            self._ask("act", what)

    def _answer(self, page, error):
        self.busy = False
        if error:
            self.ui.log_text("Temple", error)
            return self._trouble("That didn't work, and your temple is as it was saved last. Try again. The error is in errors.log.", self.page_now is not None)
        if "scale" in page:
            page["taken"] = self.taken
        self.show(page)

    def _trouble(self, words, keep=False):
        if not keep:
            self._clear(self.turn)
        self._say_heard({"note": words, "tone": "bad"})

    def close(self):
        self.solver.close()

    # ---- the picture ----
    def key_changed(self, first=False):
        """Another key was chosen: not one that does something else already."""
        key = self.app.vars["temple_key"].get().lower()
        others = {self.app.vars[f"hk_{a}"].get().lower() for a, *_r in self.app._hk_actions()} | set(self.ui.HOTKEYS.values())
        clash = key != "off" and key in others
        self.app.temple_key = "" if key == "off" or clash else key
        self.key_note.config(text=f"{self.ui.hk_show(key)} does something else already (see the Hotkeys page), so no key is set. Pick another one." if clash else "")
        self.key_note.grid(row=3, column=0, sticky="w", pady=(4, 0)) if clash else self.key_note.grid_remove()
        if not first:
            self.app._save_config(quiet=True)
            self._again()

    def key_name(self):
        return self.ui.hk_show(self.app.temple_key) if self.app.temple_key else ""

    def key_pressed(self):
        """The player pressed the key in the game: one picture, now. The app shows this page then, whatever was open."""
        self._take(self.ui.game_front())
        tabs = self.app.tabs
        tabs.select(next(i for i in range(tabs.index("end")) if tabs.tab(i, "text") == "Temple"))

    def read_now(self):
        box = None
        try:
            found = self.ui.game_windows() if self.ui.IS_WIN else []
            box = self.ui.window_rect(found[0]) if found else None
        except Exception:
            pass
        if box is None:
            return self._say_heard({"note": "The game's window wasn't found." if self.ui.IS_WIN else "Only Windows lets this app read the screen. Take a screenshot as PNG and use \"Open a picture\".", "tone": "bad"})
        self._take(box)

    def _take(self, box):
        if TP.missing():
            return self.opened()                     # it says what is missing
        if self.busy:
            return
        if box and self.raw is None:
            self.raw = self.ui.FM.screen() or False
        bits = self.raw(box) if box and self.raw else None
        if self.raw and hasattr(self.raw, "close"):
            self.raw.close()                         # the memory the picture was in: nothing of it stays
        if not bits:
            return self._no_picture("The game's window couldn't be read.")
        if max(max(bits[k::4 * 997], default=0) for k in range(3)) < 8:                # about 2,000 points of it, all colours
            return self._no_picture("The picture is black: Windows gives no picture of a game in exclusive full screen. Set the game to Windowed Fullscreen in its options and press the key again.")
        self.taken = box
        self._say_heard({"note": "Reading your temple …"})
        self._ask("screen", box[2] - box[0], box[3] - box[1], bits)

    def _no_picture(self, why):
        """Said until the next question: the key opens this page, and drawing it for the first time would take the words away again."""
        self.told = {"note": why, "tone": "bad"}
        self._say_heard(self.told)

    def open_picture(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(parent=self.app, title="A screenshot of the Temple Console", filetypes=[("PNG", "*.png")])
        if path:
            self.read_file(path)

    def read_file(self, path):
        if TP.missing():
            return self.opened()
        try:
            with open(path, "rb") as f:
                head = f.read(24)
            if not head.startswith(b"\x89PNG\r\n\x1a\n") or len(head) < 24:
                raise ValueError("no PNG")
            if int.from_bytes(head[16:20], "big") * int.from_bytes(head[20:24], "big") > MOST_POINTS:            # before it is opened: a small file can hold a picture that fills the memory
                return self._say_heard({"note": "That picture is too large. Take a screenshot of the game's window only.", "tone": "bad"})
            img = tk.PhotoImage(master=self.app, file=path)
            w, h = img.width(), img.height()
            pixels = ppm(self.app.tk.call(img.name, "data", "-format", "ppm"), w, h)
        except Exception:
            return self._say_heard({"note": "That file doesn't open as a picture. Save the screenshot as PNG.", "tone": "bad"})
        self.taken = None
        self._say_heard({"note": "Reading your temple …"})
        self._ask("see", w, h, pixels)

    # ---- drawing ----
    def icon(self, name, size, dim=1.0):
        """A room's or a medallion's small picture as an image, or None."""
        key = (name, size, dim)
        if key not in self.pics:
            try:
                if not hasattr(self, "_raw_icons"):
                    self._raw_icons = TP.icons()
                file = MEDAL[name.split(":")[0]] if name.split(":")[0] in MEDAL and name not in ICON else ICON[name]
                self.pics[key] = tk.PhotoImage(master=self.app, data=TP.png(size, size, TP.scaled(*self._raw_icons[file], size, dim)))
            except Exception:
                self.pics[key] = None
        return self.pics[key]

    def said(self, words):
        self.under.config(text=words)

    @staticmethod
    def _clear(box):
        for w in box.winfo_children():
            w.destroy()

    def _say_heard(self, heard):
        ui = self.ui
        self._clear(self.heard)
        if not heard:
            self.heard.config(height=1)
            return
        box = tk.Frame(self.heard, bg="#171a20", highlightthickness=1, highlightbackground=ui.BORDER)
        box.pack(fill="x", pady=(0, 10))
        if heard.get("undo"):
            ttk.Button(box, text="Undo", style="Small.TButton", command=lambda: self.act("undo")).pack(side="right", padx=8, pady=6)
        lbl = tk.Label(box, text=heard["note"], bg="#171a20", fg=ui.ORANGE if heard.get("tone") == "bad" else ui.TEXT, font=("Segoe UI", 9), anchor="w", justify="left")
        lbl.pack(side="left", fill="x", expand=True, padx=8, pady=6)
        ui.wraps_in(lbl, least=80)

    def show(self, page):
        ui, self.page_now = self.ui, page
        self.undo_btn.config(state="normal" if page["undo"] else "disabled")
        self.board.show(page["board"])
        (self.gap_lbl.config(text=page["gaps"]), self.gap_lbl.grid(row=7, column=0, sticky="ew", pady=(4, 0))) if page["gaps"] else self.gap_lbl.grid_remove()
        self._clear(self.views)
        if page["views"]:
            self._choice(self.views, [{"text": words, "act": "view:" + v, "on": v == page["view"]} for v, words in page["views"]]).pack(anchor="w")
        else:
            tk.Frame(self.views, bg=ui.CARD, width=1, height=1).pack()
        self.status.config(text=page["status"])
        self.mods.config(text="   ".join(f"{k} {v}" for k, v in page["bonuses"]) or "Connect a room to see what it gives.")
        self._clear(self.goals)
        here = [{"text": words, "act": ("goal:" + g) if g != "money" else "money", "on": g == page["goal"], "tip": tip} for g, words, tip in GOALS]
        self._flow(self.goals, here, self._pill)
        heard = page.get("heard")
        if page.get("unsaved"):
            heard = {"note": page["unsaved"], "tone": "bad"}
        elif page.get("notice"):
            heard = {"note": page["notice"], "tone": "bad"}
        self._say_heard(self.told or heard)
        self._clear(self.turn)
        self._blocks(self.turn, page["blocks"])
        self.show_worth()
        self.drawn = time.monotonic()

    def do(self, act):
        if act == "money":
            rows = self.worth_rows()
            act = "goal:money=" + (TP.best(rows) or rows[0]["id"])
        self.act(act)

    # every kind of part the planner names
    def _blocks(self, box, blocks):
        for b in blocks:
            w = getattr(self, "_b_" + b["k"])(box, b)
            if w is not None:
                w.pack(fill="x", anchor="w")

    def _text(self, box, words, fg=None, font=("Segoe UI", 10), tip="", pady=(0, 4), bg=None):
        ui = self.ui
        lbl = tk.Label(box, text=words.replace("{key}", self.key_name() or "the key you choose on the left"), bg=bg or ui.CARD, fg=fg or ui.TEXT, font=font, anchor="w", justify="left",
                       wraplength=max(120, self._room(box)))
        if tip:
            ui.Tooltip(lbl, tip)
            lbl.config(cursor="question_arrow")
        lbl.pack(fill="x", anchor="w", pady=pady)

    def _room(self, box):
        return (self.wide or 420) - 34            # the card's edge on both sides, and a label's own

    def _b_title(self, box, b):
        self._text(box, b["text"], font=("Segoe UI Semibold", 14), pady=(0, 6))

    def _b_head(self, box, b):
        self._text(box, b["text"] + ("  ⓘ" if b["tip"] else ""), fg=self.ui.ACCENT, font=("Segoe UI Semibold", 10), tip=b["tip"], pady=(8, 4))

    def _b_text(self, box, b):
        ui = self.ui
        fg = {"quiet": ui.MUTED, "warn": ui.ORANGE, "bad": ui.RED, "good": ui.GREEN}.get(b["tone"], ui.TEXT)
        self._text(box, b["text"] + ("  ⓘ" if b["tip"] else ""), fg=fg, font=("Segoe UI Semibold", 10) if b["tone"] in ("strong", "good", "bad") else ("Segoe UI", 9 if b["tone"] == "quiet" else 10), tip=b["tip"])

    def _b_rows(self, box, b):
        ui, f = self.ui, tk.Frame(box, bg=self.ui.CARD)
        f.columnconfigure(0, weight=1)
        for r, x in enumerate(b["items"]):
            lbl = tk.Label(f, text=x["left"], bg=ui.CARD, fg=ui.TEXT, font=("Segoe UI", 9), anchor="w", justify="left")
            lbl.grid(row=r, column=0, sticky="ew")
            right = tk.Label(f, text=x["right"], bg=ui.CARD, fg={"good": ui.GREEN, "bad": ui.RED}.get(x.get("tone"), ui.MUTED), font=("Segoe UI", 9), anchor="e", justify="right")
            right.grid(row=r, column=1, sticky="e", padx=(8, 0))
            size = self._measure(("Segoe UI", 9), x["right"])
            most = max(120, min(size + 6, round(self._room(box) * .55)))
            right.config(wraplength=most)
            ui.wraps_in(lbl, least=80)
        return f

    def _pressed(self, w, act):
        """A part that can be clicked, with everything in it."""
        todo = [w]
        while todo:
            x = todo.pop()
            x.bind("<Button-1>", lambda e: self._tap(act))
            x.config(cursor="hand2")
            todo += x.winfo_children()

    def _tap(self, act):
        """A click on one of them. Not right after the page was drawn: that is the second click of a double click, and another card lies there now."""
        if time.monotonic() - self.drawn > .25:
            self.do(act)

    def _picture(self, box, item, size, bg):
        """The small picture of a card or a medallion, or None."""
        ui = self.ui
        size = round(size * ui.ui_scale(box))
        if (item.get("card") or {}).get("id") == "path":
            cv = tk.Canvas(box, width=size, height=size, bg=bg, highlightthickness=0)
            draw_path(cv, size, item["card"].get("mask", 15), ROAD)
            return cv
        img = self.icon(item["medal"] if item.get("medal") else item["card"]["id"], size) if item.get("medal") or item.get("card") else None
        return tk.Label(box, image=img, bg=bg, bd=0) if img else None

    def _b_step(self, box, b):
        ui, quiet = self.ui, b.get("tone") == "quiet"
        f = tk.Frame(box, bg="#1f232b")
        f.columnconfigure(2, weight=1)
        if b.get("n"):
            d = round(22 * ui.ui_scale(box))
            cv = tk.Canvas(f, width=d, height=d, bg="#1f232b", highlightthickness=0)
            cv.create_oval(1, 1, d - 1, d - 1, fill=ui.GREEN, outline="")
            cv.create_text(d / 2, d / 2, text=str(b["n"]), fill="#0c1a10", font=("Segoe UI Semibold", 9))
            cv.grid(row=0, column=0, rowspan=2, padx=(7, 0), pady=5)
        pic = self._picture(f, b, 24, "#1f232b")
        if pic is not None:
            pic.grid(row=0, column=1, rowspan=2, padx=(7, 0), pady=3)
        room = self._room(box) - round((75 + (35 if b.get("at") else 0)) * ui.ui_scale(box))
        tk.Label(f, text=b["text"], bg="#1f232b", fg=ui.RED if b.get("tone") == "bad" else ui.MUTED if quiet else ui.TEXT, font=("Segoe UI Semibold", 10), anchor="w", justify="left",
                 wraplength=max(110, room)).grid(row=0, column=2, rowspan=1 if b.get("sub") else 2, sticky="ew", padx=8, pady=(4, 0) if b.get("sub") else 5)
        if b.get("sub"):
            tk.Label(f, text=b["sub"], bg="#1f232b", fg=ui.MUTED, font=("Segoe UI", 8), anchor="w", justify="left", wraplength=max(110, room)).grid(row=1, column=2, sticky="ew", padx=8, pady=(0, 4))
        if b.get("at"):
            tk.Label(f, text=b["at"], bg="#1f232b", fg=ui.ACCENT, font=("Segoe UI Semibold", 11)).grid(row=0, column=3, rowspan=2, padx=(0, 10))
        f.pack(fill="x", pady=(0, 3))
        if b.get("act"):
            self._pressed(f, b["act"])

    def _measure(self, font, words):
        key = ("font", font)
        if key not in self.pics:
            from tkinter import font as tkfont
            self.pics[key] = tkfont.Font(root=self.app, font=font)
        return self.pics[key].measure(words)

    def _flow(self, box, items, make, gap=5):
        """Widgets in rows, as many in one as fit."""
        row, used, room = None, 0, self._room(box)
        for x in items:
            if row is None:
                row, used = tk.Frame(box, bg=self.ui.CARD), 0
                row.pack(anchor="w", pady=(0, gap))
            w = make(row, x)
            need = w.winfo_reqwidth() + gap
            if used and used + need > room:
                w.destroy()
                row, used = tk.Frame(box, bg=self.ui.CARD), 0
                row.pack(anchor="w", pady=(0, gap))
                w = make(row, x)
            w.pack(side="left", padx=(0, gap))
            used += need

    def _pill(self, box, x):
        ui, on = self.ui, x.get("on")
        lbl = tk.Label(box, text=x["text"], bg="#3a2f1b" if on else ui.FIELD, fg=ui.ACCENT if on else ui.TEXT, font=("Segoe UI", 9), padx=9, pady=4, highlightthickness=1,
                       highlightbackground=ui.ACCENT if on else ui.BORDER, cursor="hand2")
        lbl.bind("<Button-1>", lambda e: self.do(x["act"]))
        if x.get("tip"):
            ui.Tooltip(lbl, x["tip"])
        return lbl

    def _choice(self, box, items):
        f = tk.Frame(box, bg=self.ui.CARD)
        for x in items:
            self._pill(f, x).pack(side="left", padx=(0, 4))
        return f

    def _b_choice(self, box, b):
        f = tk.Frame(box, bg=self.ui.CARD)
        if b["text"]:
            tk.Label(f, text=b["text"], bg=self.ui.CARD, fg=self.ui.MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(0, 8))
        self._choice(f, b["items"]).pack(side="left")
        f.pack(anchor="w", pady=(2, 6))

    def _chip(self, box, x):
        ui, on = self.ui, x.get("on")
        bg = "#3a2f1b" if on else ui.FIELD
        f = tk.Frame(box, bg=bg, highlightthickness=1, highlightbackground=ui.ACCENT if on else ui.BORDER)
        pic = self._picture(f, x, 18, bg)
        if pic is not None:
            pic.pack(side="left", padx=(5, 0), pady=2)
        room = max(110, self._room(box) - round(50 * ui.ui_scale(box)))
        lbl = tk.Label(f, text=x["text"] + ("  ✕" if x.get("x") else ""), bg=bg, fg=ui.TEXT, font=("Segoe UI", 9), padx=6, pady=2, justify="left")
        if self._measure(("Segoe UI", 9), x["text"]) > room:
            lbl.config(wraplength=room)
        lbl.pack(side="left")
        if x.get("act"):
            self._pressed(f, x["act"])
        if x.get("tip"):
            for w in (f, lbl) + ((pic,) if pic is not None else ()):
                ui.Tooltip(w, x["tip"])
        f.update_idletasks()
        return f

    def _b_chips(self, box, b):
        f = tk.Frame(box, bg=self.ui.CARD)
        self._flow(f, b["items"], self._chip)
        return f

    def _b_cards(self, box, b):
        ui, f = self.ui, tk.Frame(box, bg=self.ui.CARD)
        many = max(2, min(4, self._room(box) // round(150 * ui.ui_scale(box))))
        for k in range(many):
            f.columnconfigure(k, weight=1, uniform="c")
        each = self._room(box) // many - round(40 * ui.ui_scale(box))
        for n, x in enumerate(b["items"]):
            on = bool(x.get("count"))
            bg = "#3a2f1b" if on else ui.FIELD
            c = tk.Frame(f, bg=bg, highlightthickness=1, highlightbackground=ui.ACCENT if on else ui.BORDER)
            c.grid(row=n // many, column=n % many, sticky="nsew", padx=(0, 4), pady=(0, 4))
            c.columnconfigure(1, weight=1)
            pic = self._picture(c, x if x.get("medal") else {"card": {"id": x["id"]}}, 22, bg)
            if pic is not None:
                pic.grid(row=0, column=0, rowspan=2, padx=(5, 0), pady=3)
            words = x["text"] + (f"  ×{x['count']}" if on and x["act"].startswith(("offer", "special")) else "")
            tk.Label(c, text=words, bg=bg, fg=ui.TEXT, font=("Segoe UI", 9), anchor="w", justify="left", wraplength=max(60, each)).grid(row=0, column=1, sticky="ew", padx=5, pady=(2, 0 if x.get("sub") else 2))
            if x.get("sub"):
                tk.Label(c, text=x["sub"], bg=bg, fg=ui.MUTED, font=("Segoe UI", 8), anchor="w", justify="left", wraplength=max(60, each)).grid(row=1, column=1, sticky="ew", padx=5, pady=(0, 2))
            self._pressed(c, x["act"])
            if x.get("tip"):
                for w in [c] + c.winfo_children():
                    ui.Tooltip(w, x["tip"])
        f.pack(fill="x", pady=(2, 6))

    def _b_paths(self, box, b):
        ui, size = self.ui, round(40 * self.ui.ui_scale(box))

        def one(row, x):
            cv = tk.Canvas(row, width=size, height=size, bg="#3a2f1b" if x["on"] else ui.FIELD, highlightthickness=1, highlightbackground=ui.ACCENT if x["on"] else ui.BORDER, cursor="hand2")
            draw_path(cv, size, x["mask"], "#9a7c48")
            cv.bind("<Button-1>", lambda e: self.do(x["act"]))
            ui.Tooltip(cv, x["tip"])
            return cv
        f = tk.Frame(box, bg=ui.CARD)
        self._flow(f, b["items"], one)
        return f

    def _b_buttons(self, box, b):
        ui = self.ui

        def one(row, x):
            btn = ttk.Button(row, text=x["text"], style={"main": "Start.TButton", "small": "Small.TButton", "on": "Accent.TButton"}.get(x["style"], "TButton"), command=lambda: self.do(x["act"]))
            if x["off"]:
                btn.config(state="disabled")
            btn.update_idletasks()
            return btn
        f = tk.Frame(box, bg=ui.CARD)
        self._flow(f, b["items"], one, 8)
        f.pack(fill="x", pady=(8, 0))

    def _b_switch(self, box, b):
        ui, var = self.ui, tk.BooleanVar(master=self.app, value=b["on"])
        f = tk.Frame(box, bg=ui.CARD)
        cb = ttk.Checkbutton(f, variable=var, command=lambda: self.do(b["act"]))
        cb.var = var
        cb.pack(side="left", anchor="n")
        lbl = tk.Label(f, text=b["text"] + ("  ⓘ" if b.get("tip") else ""), bg=ui.CARD, fg=ui.TEXT, font=("Segoe UI", 10), anchor="w", justify="left", wraplength=max(120, self._room(box) - 40), cursor="hand2")
        lbl.pack(side="left", padx=(4, 0))
        lbl.bind("<Button-1>", lambda e: self.do(b["act"]))
        if b.get("tip"):
            ui.Tooltip(lbl, b["tip"])
        f.pack(fill="x", pady=3)

    def _b_number(self, box, b):
        ui, f = self.ui, tk.Frame(box, bg=self.ui.CARD)
        f.columnconfigure(0, weight=1)
        tk.Label(f, text=b["text"], bg=ui.CARD, fg=ui.TEXT, font=("Segoe UI", 10), anchor="w").grid(row=0, column=0, sticky="w")
        for col, sign, step in ((1, "−", -1), (3, "+", 1)):
            new = b["value"] + step
            btn = ttk.Button(f, text=sign, width=3, command=lambda n=new: self.do(f"{b['act']}:{n}"))
            btn.grid(row=0, column=col)
            if not b["least"] <= new <= b["most"]:
                btn.config(state="disabled")
        tk.Label(f, text=str(b["value"]), bg=ui.CARD, fg=ui.TEXT, font=("Segoe UI Semibold", 11), width=4).grid(row=0, column=2)
        f.pack(fill="x", pady=2)

    def _b_input(self, box, b):
        f, var = tk.Frame(box, bg=self.ui.CARD), tk.StringVar(master=self.app, value=b["value"])
        f.columnconfigure(0, weight=1)
        en = ttk.Entry(f, textvariable=var)
        en.var = var
        en.grid(row=0, column=0, sticky="ew")
        go = lambda e=None: self._ask("act", ["code", var.get()])
        en.bind("<Return>", go)
        ttk.Button(f, text=b["text"], style="Accent.TButton", command=go).grid(row=0, column=1, padx=(8, 0))
        f.pack(fill="x", pady=4)

    def _b_link(self, box, b):
        lbl = tk.Label(box, text=b["text"] + "  ↗", bg=self.ui.CARD, fg=self.ui.BLUE, font=("Segoe UI", 10), anchor="w", cursor="hand2")
        lbl.bind("<Button-1>", lambda e: webbrowser.open(b["url"]))
        lbl.pack(anchor="w", pady=4)

    def _b_fold(self, box, b):
        if not b["items"]:
            return
        ui, f, inner, on = self.ui, tk.Frame(box, bg=self.ui.CARD), None, b["text"] in self.open_folds
        lbl = tk.Label(f, text=("▾ " if on else "▸ ") + b["text"], bg=ui.CARD, fg=ui.ACCENT, font=("Segoe UI", 10), anchor="w", cursor="hand2")
        lbl.pack(anchor="w", pady=(8, 2))

        def turn(e=None):
            self.open_folds ^= {b["text"]}
            self._again()
        lbl.bind("<Button-1>", turn)
        if on:
            inner = tk.Frame(f, bg=ui.CARD)
            inner.pack(fill="x")
            self._blocks(inner, b["items"])
        return f

    # ---- what the rooms sell for ----
    def price(self, name):
        v = self.app.book.lookup(name)
        return v if v is not None else self.app._g_price(name)

    def price_words(self, div):
        return "unknown" if div is None else self.ui.PR.fmt_div(div, *self.app._rates())

    def worth_rows(self):
        return TP.worth(self.price)

    def show_worth(self):
        ui, rows, say = self.ui, self.worth_rows(), self.price_words
        self._clear(self.worth_box)
        top = TP.best(rows)
        room = self._room(self.worth_box)
        going = (self.page_now or {}).get("money")
        for r in rows:
            f = tk.Frame(self.worth_box, bg="#1f232b")
            f.pack(fill="x", pady=(0, 3))
            f.columnconfigure(1, weight=1)
            pic = self._picture(f, {"card": {"id": r["id"]}}, 26, "#1f232b")
            if pic is not None:
                pic.grid(row=0, column=0, rowspan=2, padx=(8, 0), pady=4)
            one = len(r["prices"]) == 1
            name = r["prices"][0][0] if one else "A Vaal Infuser every run"
            price = say(r["low"]) if one else (f"{say(r['low'])} to {say(r['high'])}" + (f", {r['gaps']} unknown" if r["gaps"] else "") if r["low"] is not None else say(None))
            w = max(110, room - round(150 * ui.ui_scale(self.worth_box)))
            tk.Label(f, text=f"{name}: {price}", bg="#1f232b", fg=ui.GREEN if r["id"] == top else ui.TEXT, font=("Segoe UI Semibold", 10), anchor="w", justify="left", wraplength=w).grid(
                row=0, column=1, sticky="ew", padx=8, pady=(4, 0))
            how = f"{r['room']} · from an empty temple, half have it by run {span(r['runs'])}, 9 in 10 by run {span(r['unlucky'])}" + (" · which one is luck, the room stays" if r["stays"] else "") + \
                (" · with a Sacrifice Room card every run, longer with fewer" if r["id"] in TP.ALTAR else "")
            tk.Label(f, text=how, bg="#1f232b", fg=ui.MUTED, font=("Segoe UI", 8), anchor="w", justify="left", wraplength=w).grid(row=1, column=1, sticky="ew", padx=8, pady=(0, 4))
            btn = ttk.Button(f, text="Your goal" if going == r["id"] else "Go for it", style="Small.TButton", command=lambda i=r["id"]: self.act("goal:money=" + i))
            btn.grid(row=0, column=2, rowspan=2, padx=(0, 8))
            if going == r["id"]:
                btn.config(state="disabled")
            if not one:
                ui.Tooltip(btn, "\n".join(f"{n}: {say(p)}" for n, p in r["prices"]))
        known = any(r["low"] is not None for r in rows)
        age = self.app.book.age_text() if self.app.book.when else ""
        self.worth_lbl.config(text=("Green brings the most for each run, of the rooms with one orb and a known price. The forge isn't compared. " if top else "") + ("Prices from poe.ninja" + (f", {age}. " if age else ". ") if known else "No prices yet. ") +
                              "All of it is an estimate: the runs come from our own simulation without medallions, and the range from not knowing how many cards are Paths. Using or taking what stands in a room costs you the room, only the forge stays.")
        self.worth_btn.config(text="New prices" if known else "Load prices")

    def load_prices(self):
        self.worth_btn.config(state="disabled", text="Loading …")

        def work():
            bad = ""
            try:
                self.app.book.refresh(self.app._league_now(), force=True)
            except Exception as e:
                bad = f"The prices couldn't be loaded: {e}"

            def done():
                self.worth_btn.config(state="normal")
                self.show_worth()
                if bad:
                    self.worth_lbl.config(text=bad)
            self.app.q.put(("engine", done))
        threading.Thread(target=work, daemon=True).start()


def ppm(data, w, h):
    """A PPM (RGB) as Tk writes it, as RGBA bytes."""
    data = data if isinstance(data, bytes) else data.encode("latin-1")
    rgb = data[-w * h * 3:]
    if not data.startswith(b"P6") or len(rgb) != w * h * 3:
        raise ValueError("no picture")
    out = bytearray(b"\xff" * (w * h * 4))
    out[0::4], out[1::4], out[2::4] = rgb[0::3], rgb[1::3], rgb[2::3]
    return bytes(out)


def draw_path(cv, size, mask, colour):
    """A Path card's roads on a small canvas."""
    c, dx, dy = size / 2, size * .46, size * .46 * 6 / 7
    w = size * .13
    cv.create_polygon(c, c - dy, c + dx, c, c, c + dy, c - dx, c, fill="#171a20", outline="#2e333d")
    for bit, (sx, sy) in ((1, (1, -1)), (2, (1, 1)), (4, (-1, 1)), (8, (-1, -1))):
        if mask & bit:
            ex, ey, px, py = c + sx * dx * .5, c + sy * dy * .5, sx * w * .7, -sy * w * .6
            cv.create_polygon(c - px, c - py, ex - px, ey - py, ex + px, ey + py, c + px, c + py, fill=colour, outline="")
    cv.create_polygon(c, c - w * .8, c + w, c, c, c + w * .8, c - w, c, fill=colour, outline="")
