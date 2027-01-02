# The Guide page (poe2_handbook, 29 Dec 2026): every chapter in both editions, the search, and that each "Show me" still finds its real button.
# The second part uses a real window: without a screen it says so and stops. Run: python tests/smoke_handbook.py
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
ok = 0


def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg)
        raise SystemExit(1)
    ok += 1


edition = sys.argv[1] if len(sys.argv) > 1 else ""
if not edition:
    import poe2_handbook as HB
    ORDER = ["start", "sell", "craft", "swaps", "gear", "maps", "temple", "numbers", "trouble", "basics"]
    AUTO = ("Chaos spam", "Transmute & Augment", "Waystone roller", "Stash scanner", "Custom route", "Net worth", "Fast mode", "F8", "F9", "Start (")
    for safe in (False, True):
        book = HB.chapters(safe)
        check([c.id for c in book] == ORDER, [c.id for c in book])
        words = {}
        for c in book:
            check(c.title and c.intro and c.blocks, c.id)
            for b in c.blocks:
                check(b.kind in HB.KINDS and b.text.strip(), (c.id, b))
                check("{" not in b.text and "}" not in b.text, ("a placeholder was left in", b.text))
                check("—" not in b.text and "  " not in b.text, ("plain writing", b.text))
                check(not b.show or b.kind == "step", ("Show me belongs to a step", b))
                check(not b.go or b.go in ORDER, ("a link to a chapter that isn't there", b.go))
            words[c.id] = " ".join(b.text for b in c.blocks)
            check(words[c.id].count(" ") > 150, (c.id, "in depth", words[c.id].count(" ")))
        text = " ".join(words.values())
        if safe:
            for name in AUTO:
                check(name not in text, ("the Safe edition doesn't have it", name))
            check("Stash sweep" in text and "out loud" in text, "its own tools")
            check("Roll tablets by hand" in words["maps"] and "Tablets page is open" in words["maps"] and "let the app find them" not in words["maps"], "tablets: the prices and the marks, no run")
        else:
            check("Stash sweep" not in text and all(x in text for x in ("Chaos spam", "Stash scanner", "ban")), "the Full tools, with the risk")
        check("estimate" in text and "9 in 10" in words["numbers"] and "Unknown" in words["numbers"], "how to read the numbers")
        check(not re.search(r"\b(steady|safe|sure|guaranteed|easy) (profit|money|divines?)\b|\bget rich\b", text, re.I), "no promises")
        check(HB.PRICES_OF in words["craft"] and "estimate" in words["craft"], "prices with their date")
        steps = [b for c in book for b in c.blocks if b.kind == "step"]
        check(sum(bool(b.show) for b in steps) >= 25, sum(bool(b.show) for b in steps))
        # the search
        hits = HB.search(book, "sellers")
        check(hits and hits[0][0].id == "sell", [(c.id, t) for c, t, _i in hits])
        check(HB.search(book, "  ") == [] and HB.search(book, "qqqq") == [], "nothing to find")
        check(HB.search(book, "MOVEMENT speed")[0][0].id in ("craft", "basics"), "big and small letters, and every word")
        check(all(0 <= i < len(c.blocks) for c, _t, i in HB.search(book, "item")), "each hit knows its place")

    # the example is worked out by the planner itself: its numbers can't go stale
    import poe2_affixes as AX
    import poe2_guide as G
    EX = HB.EXAMPLE
    pool = G.Pool(AX.ModPool().data[EX["cls"]][EX["base"]], EX["ilvl"])
    goal = G.Goal([(k, [G.make_want(pool, side, fam, 2, label) for side, fam, label in ws]) for k, ws in EX["groups"]])
    PRICES = json.load(open(os.path.join(HERE, "handbook_prices.json")))        # poe.ninja's, in Exalted Orbs, on the day the chapter names
    price = lambda name: PRICES.get(name.lower())
    import poe2_solver as SV
    r = SV.route(goal, pool, EX["cls"], price, EX["base_price"], G.load_essences(), runs=600)          # as the planner does it
    if r is None:
        check(not SV.available(), "the example can be crafted"); print("the example's numbers weren't checked: no lupa here")
        class r:                                                       # what the chapter says
            cost_unknown, per_base = (), 2 / sum(EX["bases"])
            mean_cost, pct_cost = staticmethod(lambda: EX["average"] * price("Divine Orb")), staticmethod(lambda: EX["unlucky"] * price("Divine Orb"))
    near = lambda got, said, by: abs(got - said) <= by * said
    check(not r.cost_unknown, ("nothing without a price counts as free", r.cost_unknown))
    check(near(r.mean_cost() / price("Divine Orb"), EX["average"], .2), ("average", r.mean_cost() / price("Divine Orb"), EX["average"]))
    check(near(r.pct_cost() / price("Divine Orb"), EX["unlucky"], .3), ("9 in 10", r.pct_cost() / price("Divine Orb"), EX["unlucky"]))
    check(EX["bases"][0] * .8 <= 1 / r.per_base <= EX["bases"][1] * 1.2, ("bases", 1 / r.per_base, EX["bases"]))
    craft = next(c for c in HB.chapters(False) if c.id == "craft")
    said = " ".join(b.text for b in craft.blocks)
    check(all(x in said for x in (f"about {EX['average']} Divine on average", f"under {EX['unlucky']} Divine", f"{EX['bases'][0]} to {EX['bases'][1]} bases")), "the chapter says the same numbers")
    lines = {x.split(",")[3] + x.split(",")[4] + x.split(",")[7]: x for x in open(os.path.join(HERE, "..", "data", "PoE2_T1_T2_affixes.csv"), encoding="utf-8-sig") if x.startswith("Armour,Boots,All,")}
    check(",82," in lines["PrefixT1MovementVelocity"] and "35%" in lines["PrefixT1MovementVelocity"] and ",65," in lines["PrefixT2MovementVelocity"], "35% needs item level 82, 30% needs 65")

    check("Blank = 0" not in open(os.path.join(HERE, "..", "poe2_roller.py"), encoding="utf-8").read(), "an empty base price is looked up, it isn't free: the page says so, too")
    parts = [subprocess.run([sys.executable, os.path.abspath(__file__), e], env=dict(os.environ, POE2ROLLER_EDITION=e, PYTHONUTF8="1"), capture_output=True, text=True, encoding="utf-8")
             for e in ("full", "safe")]
    for p in parts:
        out = (p.stdout + p.stderr).strip()
        check(p.returncode == 0, out[-1500:])
        print(out.splitlines()[-1] if out else "")
    print(f"{ok} checks passed")
    sys.exit(0)

# ---- the real page
try:
    import tkinter as tk
    probe = tk.Tk()
    wide = probe.winfo_screenwidth()
    probe.destroy()
except Exception as e:
    print("skipped, no window here:", e)
    sys.exit(0)
import urllib.request


def no_net(*a, **k):
    raise OSError("no network in the tests")


urllib.request.urlopen = no_net
import webbrowser
webbrowser.open = lambda *a, **k: True
import poe2_roller as m
import poe2_handbook as HB
m.App._save_config = lambda self, quiet=False: None
a = m.App()
a.clog.enabled = False


def wait(ms=60):
    a.after(ms, a.quit)
    a.mainloop()


def till(done, seconds=10):
    """Gives the page time to be drawn: beside other tests 80 ms weren't always enough on GitHub's Windows machine (31 Dec 2026). What is still wrong after that is wrong."""
    end = time.time() + seconds
    while not done() and time.time() < end:
        wait(40)


def page():
    return a.tabs.tab(a.tabs.select(), "text")


def texts(w):
    out = []
    for c in w.winfo_children():
        try:
            out.append(str(c.cget("text")))
        except tk.TclError:
            pass
        out += texts(c)
    return out


def press(w, text):
    for c in w.winfo_children():
        if isinstance(c, (tk.Button, m.ttk.Button)) and str(c.cget("text")) == text and c.winfo_ismapped():
            c.invoke()
            return True
        if press(c, text):
            return True
    return False


def frame(target):
    """The gold frame's place around a widget: the smallest box that holds its four edges."""
    e = a._hb_edges
    x0, y0 = min(w.winfo_rootx() for w in e), min(w.winfo_rooty() for w in e)
    x1, y1 = max(w.winfo_rootx() + w.winfo_width() for w in e), max(w.winfo_rooty() + w.winfo_height() for w in e)
    return x0 <= target.winfo_rootx() and y0 <= target.winfo_rooty() and x1 >= target.winfo_rootx() + target.winfo_width() and y1 >= target.winfo_rooty() + target.winfo_height()


wait(300)
names = [p["text"] for p in a.tabs._pages if not p["hidden"]]
check(names[:2] == ["Home", "Guide"], names)
low = [p["text"] for p in a.tabs._pages if not p["hidden"] and (p["label"].winfo_height() < p["label"].winfo_reqheight() or not p["label"].winfo_viewable())]
check(a.tabs._tight is not None and not low, ("the menu fits the window from the start", a.tabs._tight, low))
check(press(a.tabs._pages[0]["widget"], HB.HOME_BUTTON) and page() == "Guide", "Home opens it")
wait(200)
book = HB.chapters(m.SAFE)
root = a.tabs._pages[1]["widget"]
for c in book:
    a._hb_open(c.id)
    wait(80)
    shown = " ".join(texts(root))
    check(c.title in shown and all(b.text in shown for b in c.blocks), ("the whole chapter is there", c.id))
    check(not root._bar_on or root.canvas.yview()[0] == 0, "a new chapter starts at the top")
    whole = lambda lb: lb.winfo_rootx() + lb.winfo_width() <= root.winfo_rootx() + root.winfo_width() and lb.winfo_reqwidth() <= lb.winfo_width() + 2
    till(lambda: all(map(whole, a._hb_texts)))
    for lb in a._hb_texts:
        check(whole(lb), ("cut off", c.id, lb.cget("text")[:60]))
a.dead = []
for w in ("pyautogui", "mouse", "keyboard"):
    if getattr(m, w, None) is not None:
        setattr(m, w, type("No", (), {"__getattr__": lambda s, k: a.dead.append(k) or (lambda *x, **y: None)})())
seen = set()
LATER = {("Upgrades", "Find it on trade"), ("Upgrades", "Make a plan"), ("Item check", "VS YOUR BUILD"), ("Item check", "WAYSTONE CHECK")}  # cards that need a character or an item first
for c in book:
    for b in c.blocks:
        if not b.show or b.show in seen:
            continue
        seen.add(b.show)
        a._hb_open(c.id)
        w = a._hb_show(*b.show)
        wait(250)
        till(lambda: w is not None and page() == b.show[0] and a._hb_back.winfo_ismapped() and (b.show in LATER or w.winfo_viewable()))
        check(w is not None and page() == b.show[0], ("Show me finds its button", c.id, b.show, page()))
        check(a._hb_back.winfo_ismapped(), "a way back")
        if b.show in LATER:
            check(not w.winfo_viewable() and a._hb_later.winfo_ismapped() and not a._hb_edges, ("not there yet: it says so", b.show))
            continue
        check(w.winfo_viewable() and not a._hb_later.winfo_ismapped(), ("it can be seen", b.show))
        box = a.tabs._cur["widget"].canvas
        check(box.winfo_rooty() <= w.winfo_rooty() and w.winfo_rooty() + w.winfo_height() <= box.winfo_rooty() + box.winfo_height(), ("scrolled into view", b.show))
        check(frame(w), ("the gold frame is around it", b.show))
check(LATER <= seen, LATER - seen)
check(not a.dead, ("it never clicks or moves the mouse", a.dead))
a._hb_back.invoke()
wait(100)
check(page() == "Guide" and not a._hb_edges and not a._hb_back.winfo_ismapped(), "back to where you were, and the frame is gone")
check(a._hb_show("Prices", "No such button") is None and page() == "Prices" and not a._hb_edges, "a button that isn't there: the page opens, nothing is framed")
a._hb_open("start")
a.hb_find.set("sellers")
wait(400)
shown = " ".join(texts(root))
check("Sell what you have" in shown and HB.chapters(m.SAFE)[0].blocks[0].text not in shown, "the search shows where it says so")
a.hb_find.set("")
wait(400)
check(HB.chapters(m.SAFE)[0].blocks[0].text in " ".join(texts(root)), "no search: the chapter again")
check(press(a.tabs._pages[0]["widget"], "Hide this") is False, "Home isn't in front")
a.tabs.select(0)
wait(100)
check(press(a.tabs._pages[0]["widget"], "Hide this") and not a.vars["hb_home"].get(), "who knows it can hide the line on Home")
wait(100)
check(not a.hb_home_row.winfo_ismapped(), "and it's gone")
a.destroy()
print(f"{edition}: {ok} checks passed, {len(seen)} Show me buttons")
