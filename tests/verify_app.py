"""Opens the real app, uses what changed and takes pictures of it, without touching the game, the real mouse and keyboard, the clipboard, the internet or anybody's
settings. The "verify" skill (.claude/skills/verify/SKILL.md) says when and how.

    python tests/verify_app.py STEPS.py FOLDER [safe|full]

STEPS.py has one function, steps(v): what a player would do, in order. v is the Verify below. FOLDER gets the pictures and report.txt.
Where the window opens: on a PC on the left of the second monitor (or at POE2ROLLER_SHOTS_AT="x,y"), never while the game runs. On GitHub's Windows machines
(WINDOW_TESTS) and under xvfb-run on Linux the whole screen is ours.
Exit code: 0 everything worked, 1 something didn't, 3 it can't be tried here (the reason is said)."""
import importlib.util, os, re, shutil, site, socket, subprocess, sys, tempfile, time, types
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN = sys.platform == "win32"


class Guard:
    """Everything through which the app could reach the game, the player's PC or the internet. Each attempt is written down in `blocked` and does nothing.
    fence() comes before the app is imported, inside() after."""

    def __init__(self, folder):
        self.folder, self.blocked, self.clip, self.answers = folder, [], "", []

    def note(self, what):
        if what not in self.blocked:
            self.blocked.append(what)

    def _nothing(self, what, gives=None):
        return lambda *a, **k: (self.note(what), gives)[1]

    def fence(self):
        # the mouse and the keyboard: the app gets a stand-in for the library that moves and presses them, and one for the library that hears the player's keys
        mouse = types.ModuleType("pyautogui")
        mouse.FAILSAFE, mouse.PAUSE, mouse.FailSafeException = True, 0, type("FailSafeException", (Exception,), {})
        mouse.position, mouse.size = lambda: (0, 0), lambda: (1920, 1080)
        for name in ("click", "moveTo", "keyDown", "keyUp", "press", "hotkey"):       # another name isn't there at all: an error, never a real click
            setattr(mouse, name, self._nothing(f"mouse or keyboard ({name})"))
        ears = types.ModuleType("pynput")
        ears.keyboard = types.ModuleType("pynput.keyboard")
        ears.keyboard.Listener = type("Listener", (), {"__init__": lambda s, *a, **k: None, "start": lambda s: None, "stop": lambda s: None, "daemon": True})
        clip = types.ModuleType("pyperclip")
        clip.copy, clip.paste = self._copy, lambda: self.clip
        sys.modules.update({"pyautogui": mouse, "pynput": ears, "pynput.keyboard": ears.keyboard, "pyperclip": clip})
        # the internet
        plain = socket.socket.connect

        def no_net(sock, address):
            if sock is not None and sock.family == getattr(socket, "AF_UNIX", None):      # Linux: the screen, on this computer
                return plain(sock, address)
            self.note(f"internet ({address[0] if isinstance(address, tuple) else address})")
            raise OSError("no internet while verifying")
        socket.socket.connect = socket.socket.connect_ex = no_net
        look = socket.getaddrinfo
        socket.getaddrinfo = lambda host, *a, **k: look(host, *a, **k) if host in (None, "localhost", "127.0.0.1") else no_net(None, (host,))
        # other programs: only the app's own damage check may start
        real = subprocess.Popen
        guard = self

        class Popen(real):
            def __init__(self, cmd, *a, **k):
                if not any(x in str(cmd) for x in ("poe2_engine", "--pob-engine", "uname")):         # uname: Python asks which system this is
                    guard.note(f"another program ({os.path.basename(str(cmd[0] if isinstance(cmd, (list, tuple)) else cmd))})")
                    raise OSError("no other programs while verifying")
                super().__init__(cmd, *a, **k)
        subprocess.Popen = Popen
        import webbrowser
        webbrowser.open = self._nothing("a page in the browser", True)
        if WIN:
            os.startfile = self._nothing("a file or folder opened in Windows")
        # the player's folders: the app sees empty ones (Python itself still finds what is installed for him)
        os.environ.setdefault("PYTHONUSERBASE", site.getuserbase())
        for name in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME"):
            os.environ[name] = self.folder

    def _copy(self, text):
        self.clip = str(text)

    def inside(self, m):
        """m: the app (poe2_roller), imported but not opened yet."""
        import tkinter.filedialog as files, tkinter.messagebox as box
        if m.INPUT_ERROR or m.pyautogui not in (None, sys.modules["pyautogui"]) or m.pyperclip is not sys.modules["pyperclip"]:
            raise RuntimeError(f"the app has the real mouse, keyboard or clipboard: nothing is opened ({m.INPUT_ERROR})")
        m.DATA_DIR, m.CONFIG_FILE, m.ERROR_LOG = self.folder, os.path.join(self.folder, "c.json"), os.path.join(self.folder, "errors.log")
        m.App.PROFILE_DIR = os.path.join(self.folder, "profiles")      # made from DATA_DIR when the app is imported: his own profiles
        m.DK.documents = m.UG.documents = lambda: [os.path.join(self.folder, "Documents")]
        m.DK.game_folders = m.DK.game_logs = m.DK.game_settings = lambda *a, **k: []
        m.LG.FOLDERS = ()                                              # the game's log: his real one stays unread
        m.game_windows, m.game_rect, m.game_at = lambda: [], lambda: None, lambda x, y: False
        m.VO.Voice._run = lambda s: None                               # says nothing aloud
        m.AL.send = self._nothing("a sound or notification")
        for name in ("askyesno", "askokcancel", "askquestion", "askretrycancel", "showinfo", "showwarning", "showerror"):
            setattr(box, name, lambda title="", text="", _n=name, **k: (self.note(f"question \"{title}\" answered with No"), "no" if _n == "askquestion" else False)[1])
        for name in ("askopenfilename", "asksaveasfilename", "askdirectory"):
            setattr(files, name, self._nothing("a window to choose a file", ""))
        tk = m.tk.Misc
        tk.clipboard_clear = lambda s, **k: self._copy("")
        tk.clipboard_append = lambda s, text, **k: self._copy(self.clip + text)
        tk.clipboard_get = lambda s, **k: self.clip


class Failed(Exception):
    pass


class GameStarted(Exception):
    pass


class Verify:
    """What a steps file can do. Texts are the ones on the screen; a widget itself (v.app.something) works as well."""

    def __init__(self, app, m, guard, folder, at, game_open=lambda: []):
        self.game_open = game_open
        self.app, self.m, self.guard, self.folder, self.at, self.shots, self.did, self.untested = app, m, guard, folder, at, [], [], []

    def wait(self, done=lambda: False, seconds=20, what="what the step waits for"):
        """Lets the app work until done() is true."""
        end = time.time() + seconds
        while time.time() < end:
            self.rest(0.05)
            if done():
                return
        raise Failed(f"{what}: didn't happen in {seconds} s")

    def rest(self, seconds=0.4):
        if self.game_open():
            raise GameStarted
        self.app.after(round(seconds * 1000), self.app.quit)            # the real main loop: a thread of the app that asks the window something needs it
        self.app.mainloop()

    def page(self, name):
        """Opens a page by its name in the menu."""
        tabs = self.app.tabs
        i = next((i for i, p in enumerate(tabs._pages) if p["text"] == name and not p.get("hidden")), None)
        if i is None:
            raise Failed(f"there is no page \"{name}\" in this edition")
        self.did.append(f"opened {name}")
        tabs.select(i)
        self.rest()

    def _all(self, w):
        return [w] + [x for c in w.winfo_children() for x in self._all(c)]

    def _text(self, w):
        try:
            return str(w.cget("text"))
        except self.m.tk.TclError:
            return ""

    def find(self, text, nth=0):
        """The widget that shows this text: exactly it if there is one, else one that contains it. nth: which of several."""
        if not isinstance(text, str):
            return text
        seen = [w for w in self._all(self.app) if w.winfo_ismapped()]
        got = [w for w in seen if self._text(w) == text] or [w for w in seen if text in self._text(w)]
        if len(got) <= nth:
            raise Failed(f"\"{text}\" isn't on the screen")
        return got[nth]

    def show(self, w):
        """Scrolls the page until the widget is in sight."""
        w, p = self.find(w), None
        p = w
        while p is not None and not (hasattr(p, "canvas") and hasattr(p, "box")):
            p = p.master
        if p is not None:
            self.app.update_idletasks()
            top, high = w.winfo_rooty() - p.box.winfo_rooty(), max(1, p.box.winfo_height())
            if not p.canvas.winfo_rooty() <= w.winfo_rooty() <= p.canvas.winfo_rooty() + p.canvas.winfo_height() - w.winfo_height():
                p.canvas.yview_moveto(max(0, top - 80) / high)
                self.rest(0.2)
        return w

    def click(self, text, nth=0):
        """Presses a button, box or line inside the window. The real mouse doesn't move."""
        w = self.show(self.find(text, nth))
        name = self._text(w)[:60] or str(w)
        try:
            off = "disabled" in str(w.cget("state")) or (hasattr(w, "instate") and w.instate(["disabled"]))
        except self.m.tk.TclError:
            off = False
        if off:
            raise Failed(f"\"{name}\" is greyed out")
        self.did.append(f"pressed \"{name}\"")
        x, y = w.winfo_width() // 2, w.winfo_height() // 2
        if w.winfo_class() in ("TCheckbutton", "Checkbutton", "TRadiobutton", "Radiobutton"):
            x = 8
        for ev in ("<Enter>", "<Motion>", "<ButtonPress-1>", "<ButtonRelease-1>"):
            if w.winfo_exists():
                w.event_generate(ev, x=x, y=y)
        self.rest()

    def type(self, w, text):
        """Writes in a box (a widget), in place of what is there."""
        w = self.show(w)
        self.did.append(f"wrote \"{text[:40]}\"")
        if w.winfo_class() == "Text":
            w.delete("1.0", "end"); w.insert("1.0", text)
            w.event_generate("<KeyRelease>")
        else:
            w.delete(0, "end"); w.insert(0, text)
            w.event_generate("<KeyRelease>")
        self.rest()

    def set(self, name, value):
        """Changes a setting of the app by its name (app.vars), as a made-up starting point."""
        if name not in self.app.vars:
            raise Failed(f"the app has no setting {name}")
        self.app.vars[name].set(value)
        self.rest(0.1)

    def copy_item(self, text):
        """Puts a made-up item in the app's own clipboard. The PC's clipboard stays as it is."""
        self.guard.clip = text

    def see(self, text):
        """This text has to be on the screen."""
        self.find(text)
        self.did.append(f"saw \"{text[:60]}\"")

    def check(self, true, what):
        if not true:
            raise Failed(what)
        self.did.append(what)

    def not_tested(self, what):
        """Something that changed and can't be tried without the game, the internet or real currency."""
        self.untested.append(what)

    def shot(self, name, w=None):
        """A picture of the app, or of another window of it (w)."""
        w = w or self.app
        w.attributes("-topmost", True); w.lift(); self.rest(0.5)
        box = w.winfo_rootx(), w.winfo_rooty(), w.winfo_rootx() + w.winfo_width(), w.winfo_rooty() + w.winfo_height()
        path = os.path.join(self.folder, f"{len(self.shots) + 1:02d}_{re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_")}.png")
        self.m.save_screen(box, path)
        if not os.path.exists(path):
            raise Failed(f"the picture {name} couldn't be taken")
        self.shots.append(path)


def second_monitor():
    """A spot on the left of a monitor that isn't the main one, or None."""
    import ctypes
    from ctypes import wintypes as T
    found = []

    class Info(ctypes.Structure):
        _fields_ = [("size", T.DWORD), ("all", T.RECT), ("work", T.RECT), ("flags", T.DWORD)]
    u = ctypes.WinDLL("user32")
    kind = ctypes.WINFUNCTYPE(T.BOOL, T.HMONITOR, T.HDC, ctypes.POINTER(T.RECT), T.LPARAM)
    u.GetMonitorInfoW.argtypes = [T.HMONITOR, ctypes.POINTER(Info)]
    u.EnumDisplayMonitors.argtypes = [T.HDC, ctypes.POINTER(T.RECT), kind, T.LPARAM]

    def each(mon, _dc, _rect, _x):
        i = Info(); i.size = ctypes.sizeof(Info)
        if u.GetMonitorInfoW(mon, ctypes.byref(i)) and not i.flags & 1:
            found.append((i.work.left + 30, i.work.top + 30))
        return True
    u.EnumDisplayMonitors(None, None, kind(each), 0)
    return found[0] if found else None


def place(windows):
    """(where the window goes, why it can't go anywhere). windows: the game's windows that are open."""
    if not WIN or os.environ.get("WINDOW_TESTS"):
        return (0, 0), ""
    if windows:
        return None, "Path of Exile 2 is running. The window would take the keyboard away from it. Close the game, or let GitHub's Windows do it."
    try:
        x, y = (int(v) for v in os.environ.get("POE2ROLLER_SHOTS_AT", "").split(","))
        return (x, y), ""
    except ValueError:
        at = second_monitor()
        return at, "" if at else "There is no second monitor, and the main one is the owner's."


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    steps, folder, edition = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), (sys.argv[3:] or ["full"])[0]
    os.makedirs(folder, exist_ok=True)
    os.environ["POE2ROLLER_EDITION"] = edition
    sys.path[:0] = [ROOT]
    sys.dont_write_bytecode = True
    guard = Guard(tempfile.mkdtemp(prefix="roe_verify_"))
    guard.fence()
    import poe2_roller as m
    at, why = place(m.game_windows() if WIN else [])
    if at is None:
        print("NOT TESTED:", why); return 3
    look = m.game_windows if WIN and not os.environ.get("WINDOW_TESTS") else lambda: []       # the real one, before the app gets a stand-in
    guard.inside(m)
    with open(m.CONFIG_FILE, "w", encoding="utf-8") as f:
        f.write('{"check_updates": false}')
    made = m.tk.Tk.__init__

    def hidden(self, *a, **k):                                          # not on the main monitor for a moment first
        made(self, *a, **k)
        self.withdraw()
    m.tk.Tk.__init__ = hidden
    app = m.App()
    app.geometry(f"{min(1300, app.winfo_screenwidth())}x{min(940, app.winfo_screenheight())}+{at[0]}+{at[1]}")
    app.deiconify()
    v, wrong = Verify(app, m, guard, folder, at, look), ""
    try:
        v.rest(1.5)
        spec = importlib.util.spec_from_file_location("verify_steps_now", steps)
        plan = importlib.util.module_from_spec(spec); spec.loader.exec_module(plan)
        plan.steps(v)
        v.rest(0.5)
    except GameStarted:
        app.withdraw()
        print("NOT TESTED to the end: Path of Exile 2 was started, so the window went away."); return 3
    except Exception as e:
        wrong = str(e) if isinstance(e, Failed) else f"{type(e).__name__}: {e} (in the steps or the app)"
        try:
            v.shot("FAILED")
        except Exception:
            pass
    if os.path.exists(m.ERROR_LOG):
        with open(m.ERROR_LOG, encoding="utf-8") as f:
            wrong += "\nThe app wrote an error:\n" + f.read()[-2000:]
    if not wrong and not v.shots:
        wrong = "no picture was taken"
    lines = [f"{'FAILED' if wrong else 'WORKED'}: {m.APP_NAME} {m.APP_VERSION} on {sys.platform}", *([wrong] if wrong else []), "", "Done:", *(f"  {x}" for x in v.did),
             "", "NOT TESTED (needs the game, the internet or real currency):", *([f"  {x}" for x in v.untested] or ["  nothing named by the steps"]),
             "", "The app tried this and was stopped:", *([f"  {x}" for x in guard.blocked] or ["  nothing"]), "", "Pictures:", *(f"  {p}" for p in v.shots)]
    with open(os.path.join(folder, "report.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8")); sys.stdout.flush()
    return 1 if wrong else 0


if __name__ == "__main__":
    code = main()
    shutil.rmtree(os.environ["HOME"], ignore_errors=True) if os.path.basename(os.environ.get("HOME", "")).startswith("roe_verify_") else None
    sys.stdout.flush()
    os._exit(code)                                                      # the app's threads don't keep it open
