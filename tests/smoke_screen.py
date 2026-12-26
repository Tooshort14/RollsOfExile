# The pages in the words of a Korean game (poe2_screen): what is shown is what the game wrote, and nothing behind it changes. Run: python tests/smoke_screen.py
import os
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__, encoding="utf-8").read().split("a=m.App()")[0])
import json, re
import poe2_affixes as AX, poe2_screen as SC
ROOT = os.path.dirname(os.path.dirname(__file__)); KO = "한국어"
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1
real = [AX.plain_copy(t) for t in open(os.path.join(ROOT, "tests", "real_korean.txt"), encoding="utf-8").read().strip("\n").split("\n=====\n")]
a = m.App(); a.clog.enabled = False; a._save_config = lambda **k: None; a.lang_bar = mock.MagicMock()
SC.hook = SC.redraw = lambda *x: None                      # the app's own texts need real windows: smoke_korean.py
own = lambda on: a.vars["app_lang"].set(KO if on else "English")
labels = []
def shown(go):
    """Every text that a page puts on the window."""
    labels.clear()
    with mock.patch.object(m.tk, "Label", lambda *x, **k: labels.append(str(k.get("text", ""))) or mock.MagicMock()): go()
    return list(labels)

# ---- English stays as it was, also in a Korean game, until the player chooses
item = a._tr(real[0]); a.vars["game_lang"].set(KO); own(False)
before = shown(lambda: a.check_text(item))
check(a._shown() is None and any("increased" in t for t in before) and not any(re.search("[가-힣]", t) for t in before), before)
fams = [f for cls in a.pool.data for f in a.affixes.families(cls)]
check(all(a.fam_text(f) == f.label() for f in fams) and a.thing("Rings", kind=True) == "Rings", "English: the names are the same as before")

# ---- his own items: every line is one that stands in what the game copied, as it stands there
own(True); lines = names = 0
for raw in real:
    text = a._tr(raw); there = {x.strip() for x in raw.splitlines()}
    res = AX.analyze_item(text, a.affixes, a.pool, a.extra)
    for mod in res["mods"] + res.get("other", []):
        for line in a.item_lines(mod["lines"], text):
            lines += 1; bare = SC._bare(line); check(bare in {SC._bare(x) for x in there} and re.search("[가-힣]", line), (raw[:40], line))
    for mod in res["mods"]:
        if mod["name"]: names += 1; check(f'"{a._shown().affix(mod["name"], raw)}"' in raw, ("the mod's own name", mod["name"], a._shown().affix(mod["name"], raw)))
    a.chk_title = mock.MagicMock(); a.chk_sub = mock.MagicMock(); got = shown(lambda: a.check_text(text)); head = a.chk_title.config.call_args.kwargs["text"]
    check(re.search("[가-힣]", head) and not re.search("Ring|Amulet|Waystone|Tablet|Rare|Unique|Sapphire", head), head)
    check(sum(bool(re.search("[가-힣]", t)) for t in got) >= len(res["mods"]), got)
    check(all(not re.search("[가-힣]", t) for t in a.chk_lines), ("what is copied for a friend or a report stays English", a.chk_lines))
a._home_hero = lambda: None
# 2026-12-26: a tablet with 1 use left was shown with 10: the lists have the whole line, with a number of their own
for n in ("1 use", "4 uses", "10 uses"):
    got = " ".join(a.item_lines(["Adds Irradiated to a Map", n + " remaining"])); check(re.findall(r"\d+", got) == [n.split()[0]] and not re.search("[a-z]{3}", got), got)
raw = "{ 고정 속성 부여 }\n지도에 방사능 노출 추가, 잔여 사용 횟수 4회"
got = " ".join(a._shown().lines(["Adds Irradiated to a Map", "4 uses remaining"], raw)); check("4회" in got and "10" not in got, got)
def numbers(t): return sorted(float(x) for x in re.findall(r"\d+(?:\.\d+)?", t))
odd = english_too = 0
for raw in open(os.path.join(ROOT, "tests", "real_items.txt"), encoding="utf-8").read().strip("\n").split("\n=====\n"):
    res = AX.analyze_item(AX.plain_copy(raw), a.affixes, a.pool, a.extra)
    for mod in res["mods"] + res.get("other", []):
        here = " ".join(a.item_lines(mod["lines"])); en = " ".join(mod["lines"]); more = numbers(here)
        for x in numbers(en): check(x in more, ("a number got lost", en, here)); more.remove(x)
        check(more in ([], [1.0], [2.0]) and (not more or re.search(r"\ban?\b|twice|per second", en, re.I)), ("a number that the item doesn't have", en, here))
        odd += 1; english_too += not re.search("[가-힣]", here)
check(a.item_lines(["Players have 37(40-36)% less Recovery Rate of Life and Energy Shield"])[0].count("37(40-36)%") == 1, "the item's own roll, not only the range")
check(odd > 200 and english_too <= 3, (odd, english_too))
check(lines == 31 and names > 15, (lines, names))
jewel = a._tr(real[4]); got = shown(lambda: a.check_text(jewel))
check(not [t for t in got if "increased" in t or "Adds" in t] and not any("Lethal" in t for t in got), ("what can still roll", got))
pops = shown(lambda: a._check_popup(AX.analyze_item(item, a.affixes, a.pool, a.extra)))
check(sum(bool(re.search("[가-힣]", t)) for t in pops) >= 5, ("the popup", pops))

# ---- the lists: every stat of every item type, none blank, none like another, as many numbers as the English one has
english = set()
for cls in a.pool.data:
    for side in ("Prefix", "Suffix"):
        mine = [(a.fam_text(f), f) for f in a.affixes.families(cls, essence=True) if f.affix == side]
        for t, f in mine:
            check(t.strip() and t.count("#") == f.label().count("#"), (cls, f.label(), t))
            if not re.search("[가-힣]", t): check(t == f.label(), t); english.add(t)
        rolls = [a.fam_text(f) for f in a.affixes.families(cls) if f.affix == side]
        check(len(set(rolls)) == len({f.label() for f in a.affixes.families(cls) if f.affix == side}), (cls, side, "two stats look the same"))
    check(re.search("[가-힣]", a.thing(cls, kind=True)), cls)
check(len(english) <= 3, ("the game itself has these only in English", english))
for table in ("Waystones", "Tablet"):
    for f in a.mapmods[table].fams:
        if a.map_text(f) == f["text"]: english.add(f["text"]); continue
        # the whole range from the worst tier to the best one, like the English list: a run and a player go by it
        t = a.map_text(f); spans = lambda x: sorted(re.findall(r"\([^)]*\d-[^)]*\)", x))
        check(re.search("[가-힣]", t) and spans(t) == spans(f["text"]) and t.count(" / ") == f["text"].count(" / "), (f["text"], t))
check(len(english) <= 7, ("these stay English: their numbers can't be matched for certain", english))
O = a._shown(); f = a.mapmods["Waystones"].by_key[next(k for k, f in a.mapmods["Waystones"].by_key.items() if "more Monster Life" in f["text"])]
check(O.spans(f["tiers"][0]["id"], f["tiers"][0]["text"] + " (1-2)", f["text"]) == f["text"], "a number that can't be placed: the English line")
check(a.thing("Something that isn't there") == "Something that isn't there" and a.thing("") == "" and a.item_lines(["no such line 5"]) == ["no such line 5"], "no word for it: English, never blank")

# ---- nothing behind it changes: picks, search text and the reading of the item
picked = []
for on in (False, True):
    own(on); a.vars["rx_gear_class"].set("Rings"); a.rx_gear.clear()
    f = a.affixes.families("Rings")[0]; a.rx_gear["Rings"] = {f"{f.affix}|{f.family}": "T1 or T2"}
    picked.append((json.dumps(a.rx_gear), json.dumps(AX.analyze_item(item, a.affixes, a.pool, a.extra), default=str, sort_keys=True)))
check(picked[0] == picked[1], "the same either way")

# ---- the question comes once, only in a Korean game, and never changes anything by itself
def offered(game, app="English", asked=False):
    a.lang_bar.pack.reset_mock(); a.vars["game_lang"].set(game); a.vars["app_lang"].set(app); a.vars["app_lang_asked"].set(asked); a._lang_offer()
    return a.lang_bar.pack.called, a.vars["app_lang"].get()
check(offered(KO) == (True, "English") and offered("English") == (False, "English") and offered("Deutsch") == (False, "English") and offered(KO, asked=True) == (False, "English")
      and offered(KO, KO) == (False, KO), "when it asks")
for answer in (KO, "English"):
    offered(KO); a._lang_answer(answer)
    check(a.vars["app_lang"].get() == answer and a.vars["app_lang_asked"].get() is True, answer)
a.vars["app_lang"].set("Klingon"); check(a._shown() is None, "a settings file with a language that isn't there")
a.vars["app_lang"].set(KO); a.__dict__["_shows"] = {}; a._native = lambda lang="": None
check(a.fam_text(fams[0]) == fams[0].label(), "the file with the words is missing: English")
print(ok, "checks passed")
