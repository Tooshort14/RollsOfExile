"""The Temple: Temple Solver inside the app (data/temple.zip), its screen reader with LuaJIT against the original, a turn from one picture to the next, the goal "a currency
room", what the rooms are worth, and the temple that is kept. The consoles are pretend ones (temple_scene.py). Run: python tests/smoke_temple.py"""
import json, os, subprocess, sys, tempfile, threading, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests")); sys.path.insert(0, os.path.join(ROOT, "temple")); sys.dont_write_bytecode = True
import poe2_temple as T
checks = 0
def check(good, what=""):
    global checks
    if not good: raise AssertionError(what)
    checks += 1

# ---- the packed file is what lies in the folder temple
import build as B
about = T.about()
check(about["fingerprint"] == B.fingerprint(), "temple/ changed and wasn't packed again: python temple/build.py")
check(about["from"] == T.SOURCE and len(about["commit"]) == 40 and "Mozilla Public License Version 2.0" in T.licence()[:60], about)
check(B.needed(B.SOLVER) == sorted(os.listdir(B.SOLVER)), "a file of the planner too many or too few")
import zipfile; libs = zipfile.ZipFile(T.FILE).read("libraries.txt").decode("utf-8"); check(all(x in libs for x in ("Ganesh Viswanathan", "Fabrice Bellard", "Stefan Behnel", "Mike Pall")) and libs.count("Permission is hereby granted") >= 4, "the licenses of the libraries come along")
ic = T.icons(); check(len(ic) == 39 and all(len(raw) == w * h * 4 for w, h, raw in ic.values()), len(ic))
small = T.scaled(*ic["IconSmithy"], 24); check(len(small) == 24 * 24 * 4 and max(small[3::4]) > 200 and T.png(24, 24, small)[:4] == b"\x89PNG", "an icon for the window")
check(T.rgba(bytes((1, 2, 3, 0, 9, 8, 7, 0))) == bytes((3, 2, 1, 255, 7, 8, 9, 255)), "blue and red change places")

# ---- what the rooms are worth: nothing known is unknown, never 0
P = {"architect's orb": 2.0, "vaal cultivation orb": 2.0, "crystallised corruption": .5, "vaal armourer's infuser": .2, "vaal catalysing infuser": 2.5}
rows = T.worth(lambda n: P.get(n.lower())); by = {r["id"]: r for r in rows}
check([r["id"] for r in rows[:2]] == sorted(("corruption", "sacrifice"), key=lambda i: T.RUNS[i][0][1]) and T.best(rows) == rows[0]["id"], [(r["id"], r["each"]) for r in rows])
check(by["alchemy"]["low"] is None and by["alchemy"]["each"] is None and by["smithy"]["each"] is None and by["smithy"]["middle"] is None and (by["smithy"]["low"], by["smithy"]["high"]) == (.2, 2.5), by)
none = T.worth(lambda n: None); check(T.best(none) == "" and len(none) == 5 and all(r["low"] is None and r["high"] is None for r in none), none)
check(all(a[0] <= a[1] < b[0] <= b[1] for a, b in T.RUNS.values()) and set(T.RUNS) == {r[0] for r in T.ROOMS}, "the unlucky number is the larger one")

if T.missing():
    print(f"smoke_temple: {checks} checks OK (the planner not run: no {T.missing()})"); sys.exit(0)
from temple_scene import console
threading.stack_size(T.STACK)
def on_thread(f):
    out = []
    def run():
        try: out.append(f())
        except BaseException as e: out.append(e)
    t = threading.Thread(target=run); t.start(); t.join()
    if isinstance(out[0], BaseException): raise out[0]
    return out[0]

at = lambda name: (int(name[1]) - 1) * 9 + "ABCDEFGHI".index(name[0])
tile = lambda i: "ABCDEFGHI"[i % 9] + str(i // 9 + 1)
texts = lambda page: " | ".join(str(b.get("text", "")) + " " + str(b.get("sub", "")) + " " + " ".join(f"{x.get('text', '')} {x.get('left', '')} {x.get('right', '')}" for x in b.get("items", [])) for b in page["blocks"])
def acts(page):
    out = []
    def each(blocks):
        for b in blocks:
            out.append(b.get("act", "")); out.extend(x.get("act", "") for x in b.get("items", []) if "k" not in x); each([x for x in b.get("items", []) if "k" in x])
    each(page["blocks"]); return [a for a in out if a]
steps = lambda page: {c["n"]: (tile(i), c["id"]) for i, c in enumerate(page["board"]) if c.get("n")}
ROAD = {"E9": "path", "E8": "path", "E7": "path", "E6": "path", "G4": "architect", "F9": "surgeon", "D8": "garrison"}

def planner():
    p = T.Planner()
    # it can calculate and nothing else
    walls = p.js.eval("JSON.stringify(['fetch', 'XMLHttpRequest', 'require', 'process', 'std', 'os', 'WebSocket', 'localStorage', 'document'].filter((n) => typeof globalThis[n] !== 'undefined'))")
    check(walls == "[]", walls)
    start = p.load("")
    check(start["phase"] == "setup" and "{key}" in texts(start) and not start["undo"] and sum("id" in c for c in start["board"]) == 1, texts(start))
    names = json.loads(p.js.eval("JSON.stringify(temple.names())"))
    check(len(names) > 50 and all(n and "undefined" not in n for n in names.values()) and names["garrison 1"] == "Guardhouse" and names["synth 1"] == "Prosthetic Research" and names["corruption 3"] == "Locus of Corruption", names)

    # ---- the reader: with LuaJIT exactly what the original says
    w, h, px = console(ROAD, ("smithy", "golem", "commander", "spymaster", "synth", "vault"))
    fast = p.scan(w, h, px)
    check({tile(int(k)): v["id"] for k, v in fast["board"].items() if v} == ROAD and [c["id"] for c in fast["hand"]["items"]] == ["smithy", "golem", "commander", "spymaster", "synth", "vault"] and not fast["uncertain"], fast)
    if p.lua:
        slow = T.Planner(fast=False); t = time.time(); same = slow.scan(w, h, px)
        check(slow.lua is None and same == fast, "fast.lua reads something else than the original")
        big = bytearray()                                             # the same console on a 4K screen is halved, and comes out the same
        for y in range(h):
            line = b"".join(px[(y * w + x) * 4:(y * w + x) * 4 + 4] * 3 for x in range(w)); big += line * 3
        huge = p.scan(w * 3, h * 3, bytes(big)); check(h * 3 > T.MOST_LINES and huge["height"] == h * 3 // 2 and {k: v and v["id"] for k, v in huge["board"].items()} == {k: v and v["id"] for k, v in fast["board"].items()}, "4K")
    nothing = p.see(640, 400, b"\x20\x20\x20\xff" * (640 * 400))
    check(nothing["phase"] == "setup" and nothing["heard"]["tone"] == "bad", nothing["heard"])

    # something over the board on the first picture: a covered tile isn't an empty one (a card was told to go on a taken tile)
    over = bytearray(px); bar = lambda y, x0, x1, c: over.__setitem__(slice((y * w + x0) * 4, (y * w + x1) * 4), bytes((*c, 255)) * (x1 - x0))
    for y in range(h * 45 // 100, h * 66 // 100):                                  # like the game's tooltip: nearly black, with an edge and lines of text
        bar(y, w * 30 // 100, w * 52 // 100, (70, 66, 58)); k = y - h * 45 // 100; bar(y, w * 30 // 100 + 1, w * 52 // 100 - 1, (150, 145, 130) if 20 < k < 80 and k % 19 < 4 else (8, 8, 9))
    p.load(""); tip = p.see(w, h, bytes(over)); check(tip["phase"] == "setup" and tip["heard"] and "lies over the board" in tip["heard"]["note"] and tip["heard"]["tone"] == "bad", (tip["heard"], tip["blocks"][:2])); p.load("")

    # ---- one turn, from picture to picture
    page = p.see(w, h, px)
    check(page["phase"] == "review" and page["heard"]["note"].startswith("Read 7 tiles and 6 cards") and page["heard"]["undo"] and page["scale"] == 1.0 and page["geometry"]["dx"] > 30, page["heard"])
    todo = steps(page); check(len(todo) >= 4 and page["view"] == "plan" and "Place in this order" in texts(page) and "confirm" in acts(page) and len(page["moves"]) == len(todo), (todo, texts(page)))
    check(all("act" not in b or b["act"].split(":")[0] for b in page["blocks"]), "an empty click")
    for v in ("current", "after", "goal", "plan"):
        page = p.act("view:" + v); check(page["view"] == v and page["blocks"][0]["k"] == "title", v)
    mid = p.see(w, h, px); check(mid["heard"]["note"].startswith("Nothing new") and steps(mid) == todo, mid["heard"])
    done = p.act("confirm"); check(done["phase"] == "run" and "Press the key with your next cards" in texts(done), texts(done)); check(done["heard"] is None, "what the last picture said is gone with the next step")
    now = {tile(i): c["id"] + (f":{c['mask']}" if c["id"] == "path" else "") for i, c in enumerate(done["board"]) if "id" in c}
    gone = next(a for a, room in todo.values() if room not in ("path", "vault")); after = {k: v for k, v in now.items() if k != gone}
    w2, h2, px2 = console({k: v for k, v in after.items()}, ("garrison", "armoury", "generator", "alchemy", "thaumaturge", "corruption"))
    second = p.see(w2, h2, px2)
    if second["blocks"][0]["text"].startswith("What is at"): second = p.act("seenSame")
    check(second["turn"] == 2 and second["phase"] == "review" and "Turn 1 done" in second["heard"]["note"] and "1 tile lost" in second["heard"]["note"], second["heard"])
    back = p.act("undo"); check(back["phase"] == "run", back["phase"]); check(p.act("redo")["turn"] == 2)

    # ---- a card it can't read is asked for
    p.load(""); w3, h3, px3 = console(ROAD, ("smithy", "golem", "path:7", "spymaster", "synth", "vault"))
    asks = p.see(w3, h3, px3); check(asks["blocks"][0]["text"] == "What is at card 3?" and "seen:path" in acts(asks), texts(asks))
    check({tile(i): c["id"] for i, c in enumerate(asks["board"]) if "id" in c} == ROAD and asks["status"] == "2 rooms read so far" and not asks["views"], "the tiles it has read, while it asks")
    asks = p.act("seen:path"); check("seenPath:7" in acts(asks), acts(asks)); told = p.act("seenPath:7")
    check(told["phase"] == "review" and "6 cards" in told["heard"]["note"], told["heard"])

    # ---- the Architect is down: first the button, then the key on his console. That picture is this visit, not the next turn (once the turn counted twice, and after Atziri his console couldn't be read at all)
    road = lambda first: {f"E{n}": "path" for n in range(first, 10)}; both = {**road(1), "D5": "access", "F4": "path", "G4": "architect", "D8": "garrison", "F8": "smithy", "D7": "alchemy", "F7": "spymaster"}
    for way, before in (({**road(4), "F4": "path", "G4": "architect"}, ()), (both, ("goal:rush", "defeated"))):
        p.load("") if not before else (p.load(""), p.act(before[0])); p.see(*console(way, ("smithy", "golem", "garrison", "armoury", "generator", "vault"))); ran = p.act("confirm")
        for a in before[1:]: p.act(a)
        his = p.act("trigger:console"); check(ran["turn"] == 2 and his["phase"] == "console", (ran["turn"], his["phase"], his["notice"])); there = {tile(i): c["id"] for i, c in enumerate(his["board"]) if "id" in c}
        gifts = p.see(*console(there, ("gems", "tablets", "augments"), lit=("A1", "B1", "I1"))); check("isn" not in gifts["heard"]["note"] and json.loads(gifts["save"])["state"]["run"], ("this visit is forgotten", gifts["heard"]))
        p.act("solveEvent"); left = p.act("applyEvent"); check(left["phase"] == "run" and left["turn"] == 2, ("the turn counts twice", left["phase"], left["turn"]))

    # ---- by hand, without any picture
    p.load(""); p.act("byHand"); p.act("brush:garrison"); by_hand = p.act(f"cell:{at('D9')}"); check(by_hand["board"][at("D9")]["id"] == "garrison" and by_hand["brush"] == {"id": "garrison"}, "a room by hand")
    p.act("brush:garrison"); p.act(f"cell:{at('E8')}"); p.act("choose:path"); check(p.act("oriented:15")["board"][at("E8")] .get("mask") == 15, "a Path by hand")
    check("id" not in p.act(f"clearTile:{at('D9')}")["board"][at("D9")], "right-click clears"); check(p.act(f"clearTile:{at('E9')}")["board"][at("E9")]["id"] == "path", "the entrance stays")
    page = p.act("lock"); check(page["phase"] == "plan" and "offer:garrison" in acts(page), acts(page)[:5])
    for c in ("offer:garrison", "offer:garrison", "offer:armoury"): page = p.act(c)
    check("Cards: 3" in texts(page) and "Guardhouse ×2" in texts(page), texts(page)); check("Cards: 2" in texts(p.act("remove:2")))
    page = p.act("solve"); check(page["phase"] == "review" and steps(page), "planned")
    for what in ("options", "medals", "waystones", "layout", "askReset"): check(p.act(what)["blocks"][0]["k"] == "title" and "close" in acts(p.page()) , what)
    page = p.act("waystone:active:3"); check(any(b["k"] == "number" and b["value"] == 3 for b in page["blocks"]), "a number"); p.act("close")
    bad = p.act(["code", "TS1nonsense"]); check("incomplete" in bad["notice"] or "isn" in bad["notice"], bad["notice"])

    # ---- every click that is offered does something and never breaks the page
    for goal in ("farm", "smithies", "rush", "money=alchemy", "money=smithy"):
        p.load(""); p.see(w, h, px); page = p.act("goal:" + goal); check(page["goal"] == goal.split("=")[0], (goal, page["goal"]))
        kept = page["save"]
        for a in sorted(set(acts(page))):
            got = p.act(a); check(len(got["board"]) == 81 and got["blocks"] and got["blocks"][0]["k"] == "title", (goal, a)); p.load(kept)
    for junk in ("nothing", "cell:80", "toggleReward:3", "restoreTile:5", "keepMed:0", "defeated", "saveRun", "seenTier:smithy:2", "spare:9"):
        p.load(kept)
        try: p.act(junk)
        except Exception as e: check(junk in ("restoreTile:5", "toggleReward:3", "defeated", "seenTier:smithy:2"), (junk, e))

    # ---- a currency room
    full = {"E9": "path", "E8": "path", "E7": "path", "D8": "corruption", "D9": "thaumaturge", "G4": "architect"}
    w4, h4, px4 = console(full, ("sacrifice", "garrison", "smithy", "golem", "vault", "armoury")); p.load(""); p.see(w4, h4, px4)
    page = p.act("goal:money=corruption"); put = [x for x in steps(page).values() if x[1] == "sacrifice"]
    check(page["money"] == "corruption" and put and put[0][0] in ("C8", "D7"), ("the Altar goes next to it", steps(page)))
    check(page["board"][at("D8")]["t"] == 3 and "is ready after these steps" in texts(page), texts(page)[:300]); check("Corruption Altar" not in texts(page), "the room it is all about isn't one to leave alone")
    kept = json.loads(page["save"]); kept["state"]["inventory"] = ["upgrade", "waystone"]; kept["state"]["board"][at("D8")]["t"] = 2; kept["state"]["hand"] = [c for c in kept["state"]["hand"] if c["id"] != "sacrifice"]
    there = json.loads(json.dumps(kept)); there["state"]["board"][at("D8")]["t"] = 3; there["state"]["inventory"] = []; page = p.load(json.dumps(there)); check("is ready. Take" in texts(page), ("it is ready already", texts(page)[:300]))
    page = p.load(json.dumps(kept)); up = [i for i, c in enumerate(page["board"]) if c.get("up")]
    check(up == [at("D8")] and page["board"][at("D8")]["t"] == 3, ("Quipolatl's Medallion goes on the currency room", up, texts(page)[:400]))
    for room in ("sacrifice", "alchemy", "thaumaturge"):
        page = p.act("goal:money=" + room); check(page["money"] == room and page["layout"].startswith("TS1") and "Goal:" in texts(page), (room, page["layout"]))
    page = p.act("goal:farm"); check(page["money"] == "" and page["layout"] == "" and page["goal"] == "farm", "its own layout goes with it")

    # ---- nothing on a tile that is taken, and only the medallions he has, each of them once
    p.load(""); kept = json.loads(p.see(w4, h4, px4)["save"]); was = kept["state"]["board"]
    for goal in ("farm", "money=corruption"):
        for bag in ([], ["upgrade", "lock", "waystone"]):
            kept["state"]["inventory"] = bag; p.load(json.dumps(kept)); page = p.act("goal:" + goal); up = sum("up" in c for c in page["board"])
            check(steps(page) and not any(was[at(t)] for t, _room in steps(page).values()), ("a card on a tile that is taken", goal, bag, steps(page)))
            end = json.loads(p.act("confirm")["save"])["state"]; locks = sum(bool(c and c.get("locked")) for c in end["board"]); used = [bag.count(x) - end["inventory"].count(x) for x in ("upgrade", "lock")]
            check(used == [up, locks], ("medallions used, and gone from the bag", goal, bag, up, locks, end["inventory"]))
    return p
on_thread(planner)

# ---- the window's side: kept in a file, one thing after the other, and after an error it goes on from what was saved
folder = tempfile.mkdtemp(); got = []; ready = threading.Event()
def ask(s, what, *a):
    ready.clear(); s.ask(what, *a, then=lambda page, error: (got.append((page, error)), ready.set())); check(ready.wait(60), what); return got.pop()
s = T.Solver(folder); page, error = ask(s, "page"); check(not error and page["phase"] == "setup" and "save" not in page and page["unsaved"] == "" and not os.listdir(folder), ("only looking writes nothing", error, os.listdir(folder)))
page, _e = ask(s, "act", "load:demo"); check(page["phase"] == "review" and os.path.exists(os.path.join(folder, T.KEPT)) and not os.path.exists(os.path.join(folder, T.KEPT + ".new")), "saved")
page, error = ask(s, "no_such_question"); check(page is None and error, "an error comes back"); again, error = ask(s, "page"); check(not error and again["phase"] == "review" and steps(again), "and the next question works")
other, _e = ask(T.Solver(folder), "page"); check(steps(other) == steps(again), "the next start goes on where it was")
ask(s, "act", "goal:rush"); other, _e = ask(T.Solver(folder), "page"); check(again["goal"] != "rush" == other["goal"], ("every change is saved, not only the first one", again["goal"], other["goal"]))
with open(os.path.join(folder, T.KEPT), "w") as f: f.write("{broken")
page, error = ask(T.Solver(folder), "page"); check(not error and page["phase"] == "setup" and page["heard"]["tone"] == "bad", page and page["heard"])
held = b"\x20\x20\x20\x00" * 1200; before = sys.getrefcount(held); s3 = T.Solver(tempfile.mkdtemp()); ask(s3, "screen", 40, 30, held); got.clear(); end = time.time() + 5
while sys.getrefcount(held) > before and time.time() < end: time.sleep(.05)
check(sys.getrefcount(held) == before, "nothing holds on to a picture after its answer")
real_ = T.Solver._kept; T.Solver._kept = lambda self: (_ for _ in ()).throw(PermissionError("locked")); page, error = ask(T.Solver(folder), "act", "load:demo"); T.Solver._kept = real_
check(page is None and "locked" in error and open(os.path.join(folder, T.KEPT)).read() == "{broken", "a file that is locked for a moment isn't an empty temple: nothing is saved over it")
import inspect; check("timeout" not in inspect.getsource(T.Solver._run), "it stays while the app is open: after ten quiet minutes the steps to undo and an open question were gone")
import poe2_engine; tried = poe2_engine._temple(); check(len(tried.get("steps") or []) > 2 and tried["fast"], ("what tools/try_engine.py asks a packed program before a release", tried))
lost = T.Solver(os.path.join(folder, "nowhere")); page, error = ask(lost, "act", "load:demo"); check(not error and "couldn't be saved" in page["unsaved"], "a folder that can't be written")

from own_screen import before
for edition in ("full", "safe"):
    for much, wide in (("1", "1650x1400"), ("1.5", "2100x1500")):
        start = before(wide)
        if start is None: continue
        r = subprocess.run([*start, sys.executable, os.path.join(ROOT, "tests", "window_temple.py"), tempfile.mkdtemp()], capture_output=True, text=True, env=dict(os.environ, POE2ROLLER_EDITION=edition, TEXT_SIZE=much))
        check(r.returncode == 0, f"{edition} {much}: " + (r.stdout + r.stderr)[-1500:])
print(f"smoke_temple: {checks} checks OK")
