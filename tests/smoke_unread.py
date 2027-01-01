# Nothing can be read (a player, 26 Dec 2026: his game ran as administrator, Windows kept the app's keys from it, and the app only said "check the position").
# Every page says what it can be, a dry run that read nothing doesn't say that reading works, and a result that new positions made old goes away.
# Run: python tests/smoke_unread.py
import os
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1

m.KY.copy_taken, m.KY.settings_file = lambda: False, lambda: ""
a = m.App(); a.clog.enabled = False
a._sleep = lambda ms: None
a._copied = lambda *k, **kw: ""                                  # the game answers nothing
a._come_late = a._came_late = lambda k: False
class Now:                                                        # a run's thread, at once
    def __init__(s, target=None, args=(), daemon=None): s.go = lambda: target(*args)
    def start(s): s.go()
    def is_alive(s): return False
m.threading.Thread = Now
a._countdown = lambda n, then, msg: then()
said = {}
def ends(kind, *names):
    """What the page ends with: the last of these messages in the queue."""
    got = None
    while not a.q.empty():
        x = a.q.get()
        if x[0] in names: got = x
    return got[-3:] if got else None
def fams(cls): return a.affixes.families(cls)
a.targets = [m.AX.Target(fams("Bows")[0], ("T1",))]; a.ta_targets = [m.AX.Target(fams("Bows")[0], ("T1",))]
for k in ("orb", "item", "ta_trans", "ta_aug", "ta_item", "wr_item", "wr_exalt", "wr_alch"):
    for c in "xy":
        if f"{k}_{c}" in a.vars: a.vars[f"{k}_{c}"].set(300)
for c in ("x1", "y1"): a.vars[f"inventory_{c}"].set(100)
for c in ("x2", "y2"): a.vars[f"inventory_{c}"].set(700)
ADMIN = "administrator"
for admin in (False, True):
    m.app_is_admin = lambda: admin
    def told(got, page):
        check(got and got[0] in ("ERROR", "NO ITEMS") and "osition" in got[2], (page, got))
        check((ADMIN in got[2]) is not admin, (page, "names the administrator, unless the app is one itself", admin, got))
    for dry in (False, True):
        a.vars["dry_run"].set(dry)
        a._launch(); told(ends("chaos", "done"), "Chaos spam")
        for mode in ("single", "inventory"):
            a.vars["ta_mode"].set(mode); a.vars["wr_mode"].set(mode)
            if mode == "inventory":
                a._ta_cells_xy = lambda: [(0, 0, 100, 100), (0, 1, 150, 100)]; a._wr_cells_xy = a._ta_cells_xy
            a._ta_launch(); told(ends("ta", "ta_done"), ("Transmute & Augment", mode, dry))
            a._wr_launch(); told(ends("wr", "wr_done"), ("Waystone roller", mode, dry))
            a.__dict__.pop("_ta_cells_xy", 0); a.__dict__.pop("_wr_cells_xy", 0)
        for cells in ([], [(0, 0, 100, 100), (0, 1, 150, 100)]):
            cfg = dict(a._waits(), pos={"Item": (300, 300)}, dry_run=dry, need=1, max_total=5, stop_hit=True)
            a._pl_run(cfg, [], list(a.targets), cells); told(ends("pl", "pl_done"), ("a route", bool(cells), dry))
    # the Test read buttons: also in the log, or Copy log doesn't show it
    a.vars["ta_mode"].set("single"); a.vars["wr_mode"].set("single")
    for test in (a.test_read, a.ta_test_read, a.wr_test_read):
        test(); L = []
        while not a.q.empty(): L.append(a.q.get())
        st = [x for x in L if x[0] == "status"][-1]
        told(st[1:], test.__name__)
        check(any(x[0] == "log" and x[1] == "Test read: " + st[3] for x in L), ("in the log, too", test.__name__, L))
# a key of the player that is in the way is known for sure: then that, and no guess about the administrator
m.app_is_admin = lambda: False
real, m.KY.in_the_way = m.KY.in_the_way, lambda shift, text=None: [("Use Bound Skill 7", "Control")]
check("Use Bound Skill 7 is on Control" in m.cant_read() and ADMIN not in m.cant_read(), m.cant_read())
m.KY.in_the_way = real
check(ADMIN not in m.cant_read("한국어") and "한국어" in m.cant_read("한국어"), "a missing language says only that")

# ---- an old result goes away when the positions are new
seen = {}
a._set_status = lambda label, color, detail="", kind=None: seen.__setitem__(kind, (label, detail))
w = m.SetupWizard(a, "chaos")
for tool in ("chaos", "ta", "wr", "bn"):
    seen.clear()
    w.tool.set(tool); w.where.set("single"); w._start(); w._grab()
    check(seen.get(tool, ("",))[0] == "IDLE" and "position set to" in seen[tool][1], (tool, seen))
a._running = lambda: True; seen.clear(); w._start(); w._grab()
check(not seen, ("a run keeps its status", seen)); del a._running
del a._set_status
for k in ("chaos", "ta", "wr", "bn"): a._set_status("ERROR", m.RED, "old", kind=k)
a._set_status("MATCH FOUND", m.ACCENT, "Hit after 3", kind="pl")
now = {}
real = a._set_status
a._set_status = lambda label, color, detail="", kind=None: (now.__setitem__(kind, label), real(label, color, detail, kind))
a.calibrate_all()
check(now == {k: "IDLE" for k in ("chaos", "ta", "wr", "bn")}, ("only the errors go", now))
print(ok, "checks passed")
