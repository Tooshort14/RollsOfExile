# The question before a Chaos run that takes very many orbs (poe2_longrun): a player used 7,000 Chaos Orbs for a T1 that takes 3,590 on
# average, and had overlooked the number on the page. Nothing real is used: a stubbed window and a fake game. Run: python tests/smoke_longrun.py
import importlib.machinery, os, queue, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
__file__ = os.path.join(HERE, "smoke_chaos.py")
exec(open(__file__, encoding="utf-8").read().split('print("T1 phys:"')[0])       # the stubs, the app and the fake game
import poe2_longrun as LR
AX, RX = m.AX, m.RX
m.COST_ORBS = 400_000
count = 0


def check(cond, msg):
    global count
    if not cond:
        print("FAIL", msg)
        raise SystemExit(1)
    count += 1


SWORD = """Item Class: Two Hand Swords
Rarity: Rare
Test Edge
Greatsword
--------
Quality: +20% (augmented)
--------
Item Level: 82
--------
54% increased Physical Damage (rune)
--------
{ Prefix Modifier "Humming" (Tier: 9) — Damage, Elemental, Lightning, Attack }
Adds 5(1-6) to 110(85-112) Lightning Damage
{ Fractured Suffix Modifier "of Renown" (Tier: 2) — Attack, Speed }
15(14-16)% increased Attack Speed
--------
Fractured Item
"""
fam = a.affixes.family("Two Hand Swords", "Prefix", "LocalPhysicalDamagePercent")
T1, T12 = AX.Target(fam, ("T1",)), AX.Target(fam, ("T1", "T2"))
pool = a.pool.data["Two Hand Swords"]["Greatsword"]

# ---------------------------------------------------------------- how many of a hundred runs hit within a limit
check(LR.share(None, 100) is None and LR.share(4500, 0) == 0, "nothing known, or no orbs")
check(abs(LR.share(3590, 7000) - .858) < .002 and abs(LR.share(4500, 100) - .022) < .001 and LR.share(1, 5) == 1, LR.share(3590, 7000))
check(LR.in_hundred(.858) == "about 86 in 100" and LR.in_hundred(.002) == "fewer than 1 in 100" and LR.in_hundred(.9991) == "more than 99 in 100", "in words")

# ---------------------------------------------------------------- the odds of the item in the slot, not of the one on the page
def one(t, floor=0):                          # one mod can change, and it comes back as a prefix or a suffix: the whole pool is in the draw
    rows = [r for s in ("prefix", "suffix") for r in AX.eligible(pool[s], 82, floor) if not (s == "suffix" and "AttackSpeed" in str(r[4]))]
    return sum(r[3] for r in rows) / sum(r[3] for r in rows if r[1] in AX.target_ids(t))
res = LR.own_odds(a.pool, a.extra.names, SWORD, [T1], 1, trials=600, budget=3_000_000, seed=4)
check(abs(res["mean"] / one(T1) - 1) < .15 and res["own"], (res["mean"], one(T1)))
check(one(T1) > 4000, one(T1))                # more than the page says for a full rare
two = LR.own_odds(a.pool, a.extra.names, SWORD, [T12], 1, seed=4)
check(abs(two["mean"] / one(T12) - 1) < .3, (two["mean"], one(T12)))
per = LR.own_odds(a.pool, a.extra.names, SWORD, [T1], 1, floor=50, seed=4)
check(abs(per["mean"] / one(T1, 50) - 1) < .3, (per["mean"], one(T1, 50)))
check(LR.own_odds(a.pool, a.extra.names, SWORD.replace("Greatsword", "Nobody's Blade"), [T1], 1) is None, "a base it doesn't know: no number, and no question")

# ---------------------------------------------------------------- open places: filled first, far fewer Chaos Orbs
def full_share():                             # a full rare with a fractured suffix: three of the five mods that can go are prefixes
    rows = AX.eligible(pool["prefix"], 82, 0)
    return sum(r[3] for r in rows) / sum(r[3] for r in rows if r[1] in AX.target_ids(T1)) / .6
n, filled = LR.fill_first(a.pool, a.extra.names, SWORD, [T1], 1, trials=600, budget=3_000_000, seed=4)
check(n == 4 and abs(filled["mean"] / full_share() - 1) < .2 and filled["mean"] < .75 * res["mean"], (n, filled["mean"], full_share(), res["mean"]))
FULL = SWORD.replace("{ Fractured", '''{ Prefix Modifier "Cremating" (Tier: 1) }
Adds 100(95-120) to 180(160-190) Fire Damage
{ Prefix Modifier "Entombing" (Tier: 1) }
Adds 90(80-110) to 160(140-180) Cold Damage
{ Suffix Modifier "of the Leviathan" (Tier: 2) }
+30(28-30) to Strength
{ Suffix Modifier "of Infamy" (Tier: 1) }
30(28-32)% increased Critical Hit Chance
{ Fractured''')
check(LR.fill_first(a.pool, a.extra.names, FULL, [T1], 1) is None, "nothing open")

# ---------------------------------------------------------------- when it asks
check(LR.rare({"mean": 3590.0}) and not LR.rare({"mean": 900.0}) and LR.rare({"mean": None, "floor": 90000.0}) and not LR.rare(None), "over 1,000 on average")
ways = LR.ways([T1], "Orb")
check([(w.kind, w.tier) for w in ways] == [("t2", "Orb"), ("orb", "Greater"), ("orb", "Perfect")], ways)
check([t.tiers for t in ways[0].targets] == [("T1", "T2")] and ways[2].targets == [T1], ways)
check([(w.kind, w.tier) for w in LR.ways([T12], "Perfect")] == [], "nothing else to try")


def go(text, targets, need=1, **over):
    """One run on this item: (the end of it, orbs used)."""
    global GAME
    GAME = Game()
    GAME.copy = lambda: clip.__setitem__("t", "Item Class: Stackable Currency\nRarity: Currency\nChaos Orb\n--------\nStack Size: 20/20\n"
                                         if [x for x in actions if x[0] == "move"][-1:] == [("move", 10, 20)] else text + f"Note: {GAME.n}\n")
    actions.clear()
    cfg = dict(orb_x=10, orb_y=20, item_x=300, item_y=400, max_chaos=3, stall_limit=9, action_ms=1, copy_ms=1, need=need, dry_run=False, ask=True, tier="Orb")
    cfg.update(over)
    a.stop_event.clear(); a.pause_event.clear()
    a._run(cfg, targets)
    msgs = []
    while True:
        try: msgs.append(a.q.get_nowait())
        except queue.Empty: break
    return [x for x in msgs if x[0] == "done"][0], GAME.n, msgs


a.vars["chaos_per_div"].set("18"); a.vars["ex_per_chaos"].set("18"); a.vars["max_chaos"].set(3)
done, used, msgs = go(SWORD, [T1])
check(used == 0 and done[1] == 0 and done[2] == "VERY RARE", done)
check("press Start again" in done[4] and "Nothing was used" in done[4] and "estimate" in done[4] and "T1 or T2" in done[4] and "With your limit of 3" in done[4] and "fewer than 1 in 100" in done[4], done[4])
check("4 open" in done[4] and "Exalted" in done[4], ("filling it first helps", done[4]))
done, used, _ = go(SWORD, [T1])
check(used == 3 and done[2] == "STOPPED", ("the second Start goes on", done))
done, used, _ = go(SWORD, [T1])
check(used == 3, ("and it doesn't ask again for the same goal", done))
done, used, _ = go(SWORD, [T12])
check(used == 0 and done[2] == "VERY RARE", ("another goal: another question", done))
done, used, _ = go(SWORD, [T1], tier="Perfect")
check(used == 0 and done[2] == "VERY RARE" and "Perfect" in done[4], done)
done, used, _ = go(SWORD.replace("Level: 82", "Level: 83"), [T1])
check(used == 3, ("one more level is no new goal", done))
a._rare_ok.clear()
check(go(SWORD, [T1], dry_run=True)[0][2] == "DRY RUN DONE", "a dry run uses nothing: no question")
check(go(SWORD, [T1], ask=False)[1] == 3, "only a run from Chaos spam asks")
acc = AX.Target(a.affixes.family("Two Hand Swords", "Suffix", "Strength"), ("T1", "T2"))
done, used, _ = go(SWORD, [T1, acc])
check(used == 3, ("one of them comes often enough: no question", done))

# My regex: the same question
card = a.rxg["chaos"]
a.vars["chaos_goal"].set("regex"); card.mode_changed(); card.set_text('"(170|17[1-9])\\\\(.*ed physical damage"'.replace("\\\\", "\\"))
done, used, _ = go(SWORD, [card.goal()])
check(used == 0 and done[2] == "VERY RARE" and "press Start again" in done[4], done)
check(go(SWORD, [card.goal()])[1] == 3, "and the second Start")
a.vars["chaos_goal"].set("stats"); card.mode_changed()

# ---------------------------------------------------------------- the card on the page
said = lambda w: next((x[1]["text"] for x in reversed(w.config.call_args_list) if "text" in x[1]), "")
a.targets = [T1]; a.vars["item_class"].set("Two Hand Swords"); a.vars["est_variant"].set("Greatsword"); a.vars["est_chaos_tier"].set("Orb")
a._est_weighted, a._est_frac = True, None
a.vars["max_chaos"].set(7000)
a._show_estimate(dict(mean=3590.0, median=2490, p90=7910, floor=None, hits=600, capped=0, trials=600, p_first=None, runs=[], cut=[], own=False))
check(a.rare_on and "7,000" in said(a.rare_lbl) and "about 86 in 100" in said(a.rare_lbl) and "389 Divine" in said(a.rare_lbl), said(a.rare_lbl))
a.vars["max_chaos"].set(100); a._rare_text()
check("about 3 in 100" in said(a.rare_lbl), said(a.rare_lbl))
a._rare_way(LR.ways([T1], "Orb")[0])
check(a.targets[0].tiers == ("T1", "T2"), "T2 as well")
a._rare_way(LR.ways([T1], "Orb")[2])
check(a.vars["est_chaos_tier"].get() == "Perfect", "Perfect Chaos Orbs")
a._show_estimate(dict(mean=300.0, median=200, p90=690, floor=None, hits=600, capped=0, trials=600, p_first=None, runs=[], cut=[], own=False))
check(not a.rare_on, "not for a goal that comes soon enough")
src = open(os.path.join(HERE, "..", "poe2_roller.py"), encoding="utf-8").read()
check('cfg["ask"] = True' in src.split("    def _launch(self):")[1].split("\n    def ")[0], "Start on Chaos spam asks")

# ---------------------------------------------------------------- the card in the real window
sys.path.insert(0, HERE)
import own_screen
screen = own_screen.before("1300x1000")
if not all(importlib.machinery.PathFinder.find_spec(n) for n in ("tkinter", "_tkinter")):     # the real one, not the stand-in above
    print("WINDOWS NOT TESTED HERE: this computer has no tkinter")      # the same words as NO_WINDOWS in run_all.py, which lists it
elif screen is not None:
    for edition, size in (("full", "1"), ("full", "1.5")):               # Safe doesn't have the page
        r = subprocess.run(screen + [sys.executable, os.path.join(HERE, "window_longrun.py"), tempfile.mkdtemp()], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=300, env=dict(os.environ, POE2ROLLER_EDITION=edition, TEXT_SIZE=size))
        check(not r.returncode and "checks passed" in r.stdout, (edition, size, (r.stdout + r.stderr)[-1500:]))
print(f"smoke_longrun: {count} checks OK")
