# The app's own texts in Korean (poe2_screen.Texts, data/App_text_ko.json): no number is lost, the code never sees the Korean, an English app stays as it was.
# The second half uses real windows: where there is no screen it says so and stops there. Run: python tests/smoke_korean.py
import json, os, re, sys, tempfile, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT); os.chdir(ROOT)
import poe2_screen as SC
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(f"FAIL {msg}")              # the second one is for GitHub, which shows only the errors
    ok += 1
KO, FILE = "한국어", os.path.join("data", SC.FILES["한국어"])
pairs = json.load(open(FILE, encoding="utf-8")); HOLE = re.compile(r"\{#?\d\}"); korean = lambda t: bool(re.search("[가-힣]", t))

# ---- the file: every number, name and key of the English text stands in the Korean one
for en, ko in pairs.items():
    check(sorted(set(HOLE.findall(en))) == sorted(set(HOLE.findall(ko))), ("a hole got lost", en, ko))
    numbers = lambda t: sorted(re.findall(r"\d+(?:\.\d+)?", re.sub(r"\bthe three\b", "3", HOLE.sub("", t))))
    extra = [n for n in numbers(ko) if n not in numbers(en)]
    check(not [n for n in numbers(en) if n not in numbers(ko)] and set(extra) <= ({"3"} if en.startswith("Press Capture") else {"1"}), ("a number got lost or changed", en, numbers(en), numbers(ko)))
    for word in re.findall(r"\b(?:Ctrl\+(?:Alt\+)?C|F\d+|Discord|GitHub|poe\.ninja|craft_\w+\.csv|problem_report\.txt|T1|T2|Grinding Gear Games)\b", en):
        check(word in ko or word == "Discord" and "디스코드" in ko, ("a name got lost", word, en, ko))
    check(ko.strip() and ko == ko.strip() and en == en.strip() and "  " not in ko.replace("  ·  ", "").replace("   ", "").replace("  ▸", "") or "  " in en, ("spaces", en, ko))
    check(korean(ko) or not re.search("[A-Za-z]{2}", ko), ("no Korean in it", en, ko))

# ---- a text goes over whole or in the pieces the app puts together; what isn't known stays English to the letter
T = SC.Texts(pairs)
check(T("Settings") == pairs["Settings"] and T("  Settings ") == f"  {pairs['Settings']} " and T("") == "" and T(None) is None, "whole texts")
check(T("Something nobody wrote down") == "Something nobody wrote down" and T("F6") == "F6" and T("12.5") == "12.5", "not known: English")
check("7" in T("Open: 1 prefix, 7 suffix.") and korean(T("Open: 1 prefix, 7 suffix.")), T("Open: 1 prefix, 7 suffix."))
check(T("Settings\nNobody knows this") == pairs["Settings"] + "\nNobody knows this", "by the line")
for text in ("Needs at least one open suffix", "Your item has no suffix", "this many saved", "Nothing in it is of use", "Add a Regal Orb to get a suffix", "none saved", "It costs 5 Chaos", "No rune"):
    check(T(text) == text, ("a short text may not swallow a sentence", text, T(text)))
check(SC.Texts({"{#0} of {1}": "{1} 중 {#0}"})("3 of many") == "many 중 3" and SC.Texts({"a": ""})("a") == "a" and SC.Texts(None)("a") == "a", "holes, an empty line in the file")
G = SC.Texts({"your {0} stack": "{0} 묶음", "life": "생명력", "resistance": "저항", "Good stats ({0}).": "좋은 옵션({0})."}, names=lambda t: {"Regal Orb": "제왕의 오브"}.get(t))
check(G("your Regal Orb stack") == "제왕의 오브 묶음" and G("Regal Orb") == "제왕의 오브", "the game's own names")
check(G("Good stats (life, resistance).") == "좋은 옵션(생명력, 저항)." and G("life, luck") == "life, luck", "a list: all of it or nothing")

# ---- a missing or damaged file, and an English app
try:
    import tkinter as tk
    from tkinter import ttk
    tk.Tk().destroy()
except Exception as e:
    print(ok, "checks passed; the rest needs a window:", e); sys.exit(0)
os.environ["HOME"] = os.environ["USERPROFILE"] = os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
import poe2_roller as m
m.CONFIG_FILE = os.path.join(os.environ["HOME"], "config.json")            # never the settings of the app in this folder
json.dump({"check_updates": False}, open(m.CONFIG_FILE, "w", encoding="utf-8"))          # else "You have the newest version" shows up after some seconds, on a slow PC in one window only
def no_net(*x, **k): raise OSError("no network in the tests")
urllib.request.urlopen = no_net
before = (tk.Misc._options, tk.Misc.cget, ttk.Combobox.get)
a = m.App(); a.vars["check_updates"].set(False); a._save_config = lambda *x, **k: None; a.clog.enabled = False
check(a.vars["app_lang"].get() == "English" and (tk.Misc._options, tk.Misc.cget, ttk.Combobox.get) == before, "English: tkinter is untouched")
folder = m.APP_DIR
with tempfile.TemporaryDirectory() as d:
    m.APP_DIR = d; check(a._texts(KO) is None, "no file: English"); os.mkdir(os.path.join(d, "data"))
    for bad in ("{", "[1, 2]", '{"a": 5}', "\xff"):
        open(os.path.join(d, FILE), "w", encoding="latin-1").write(bad); t = a._texts(KO); check(t is None or t("Settings") == "Settings", ("damaged", bad))
m.APP_DIR = folder; check(a._texts("Klingon") is None and a._texts("English") is None, "no such language")

# ---- the whole window over to Korean and back: the same texts as before
def texts(w, out):
    kind = w.winfo_class()
    if kind == "Canvas": out += [(str(w), i, w.itemcget(i, "text")) for i in w.find_all() if w.type(i) == "text"]
    elif kind == "Treeview": out += [(str(w), c, w.heading(c, "text")) for c in w["columns"]]
    elif kind == "TCombobox": out += [(str(w), "shown", w.tk.call(w._w, "get")), (str(w), "list", str(w.tk.call(w._w, "cget", "-values")))]
    elif "abel" in kind or "utton" in kind: out.append((str(w), "", str(w.tk.call(w._w, "cget", "-text"))))
    for c in w.winfo_children(): texts(c, out)
    return out
def turn(lang):
    a.vars["app_lang"].set(lang); a._app_lang_changed(); a.update()
a.update(); names = [p["text"] for p in a.tabs._pages]
settings = lambda: {k: v.get() for k, v in a.vars.items() if not k.startswith("app_lang")}
was, saved = texts(a, []), settings()
turn(KO); now = texts(a, [])
check(sum(korean(t[2]) for t in now) > 200, ("in Korean now", sum(korean(t[2]) for t in now)))
check(settings() == saved, {k: (v, settings()[k]) for k, v in saved.items() if settings()[k] != v})
check([p["text"] for p in a.tabs._pages] == names, "the pages keep their names for the code")
def widgets(w):
    yield w
    for c in w.winfo_children(): yield from widgets(c)
wrong = [(str(w), w.cget("text")) for w in widgets(a) if w.winfo_class() in ("Label", "TLabel", "TButton", "Button", "TCheckbutton") and korean(w.cget("text"))]
check(len([x for x in wrong if "한국어" not in x[1]]) == 0, ("the code reads English", wrong[:5]))

for v, _c in m.App.WC_VERDICT.values():
    check(korean(m.SC.say(v)), ("a verdict of the Waystone check", v))

# ---- drop-downs: Korean to look at, English in the settings and for the code
v = tk.StringVar(a, "Hits only"); b = ttk.Combobox(a, textvariable=v, values=("Hits only", "Hits and stops", "Nobody knows"), state="readonly"); shows = lambda: b.tk.call(b._w, "get")
check(korean(shows()) and b.get() == "Hits only" == v.get() and tuple(b["values"]) == ("Hits only", "Hits and stops", "Nobody knows"), (shows(), b.get(), b["values"]))
b.current(1); check(v.get() == "Hits and stops" == b.get() and b.current() == 1 and korean(shows()), "picked from the list")
v.set("Nobody knows"); check(shows() == "Nobody knows" == b.get(), "set by the code"); b.set("Hits only"); check(v.get() == "Hits only" and korean(shows()), "set through the box")
b.config(values=("Save", "Hits only")); b.current(0); check(v.get() == "Save" and tuple(b.cget("values")) == ("Save", "Hits only"), "a new list")
b.destroy(); v.set("Hits and stops"); check(v.get() == "Hits and stops", "the box is gone, the setting works on")
c = ttk.Combobox(a, values=("Item", "ITEM", "x"), state="readonly"); c.current(1); check(c.get() == "ITEM", "two words, one in Korean: still the right one"); c.destroy()
e = tk.StringVar(a, "Save"); w = ttk.Entry(a, textvariable=e); check(w.get() == "Save", "what a player types is his"); w.destroy()
n = tk.StringVar(a, "Save"); w = ttk.Combobox(a, textvariable=n, values=("Save",)); check(w.tk.call(w._w, "get") == "Save", "a box to type in, too"); w.destroy()

turn("English"); back = texts(a, []); left = [(x, y) for x, y in zip(was, back) if x != y]
check(len(was) == len(back) and not [y for x, y in left if korean(y[2]) and not korean(x[2])], ("all English again", left[:5]))

# ---- the next start: in Korean from the first moment, the same as after the switch
turn(KO); shown = {t[2] for t in texts(a, []) if korean(t[2])}; del a._save_config; a._save_config(quiet=True); a.destroy()
errors = []; m.log_error = lambda *x: errors.append(x)
b = m.App(); b.vars["check_updates"].set(False); b._save_config = lambda *x, **k: None; b.clog.enabled = False; b.update()
again = {t[2] for t in texts(b, []) if korean(t[2])}
check(b.vars["app_lang"].get() == KO and not errors, ("starts in Korean", errors))
check(shown <= again, ("missing after a restart", sorted(shown - again)[:8]))
check(not [w for w in widgets(b) if w.winfo_class() in ("Label", "TLabel", "TButton") and korean(w.cget("text")) and "한국어" not in w.cget("text")], "the code reads English")
b.destroy()

# ---- a player whose game was found to be Korean before the app had Korean: the update asks him, once
def start(game, app, asked):
    x = json.load(open(m.CONFIG_FILE, encoding="utf-8")); x.update(game_lang=game, app_lang=app, app_lang_asked=asked); json.dump(x, open(m.CONFIG_FILE, "w", encoding="utf-8"))
    b = m.App(); b.vars["check_updates"].set(False); b._save_config = lambda *x, **k: None; b.clog.enabled = False; b.after(2500, b.quit); b.mainloop()      # it asks 1.5 seconds after the start
    return b
for game, app, asked, seen in ((KO, "English", False, True), (KO, "English", True, False), (KO, KO, True, False), ("English", "English", False, False)):
    b = start(game, app, asked); check(b.vars["game_lang"].get() == game and bool(b.lang_bar.winfo_ismapped()) == seen, ("the offer at the start", game, app, asked, "wanted:", seen))
    b.destroy()
print(ok, "checks passed")
