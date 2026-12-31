"""Craft it or buy it (poe2_choice): ranges, odds both ways, the two routes, the warnings about bases, the answer, and several crafts together. Pure sums, no window."""
import os
import random
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.dont_write_bytecode = True
import poe2_choice as CH
import poe2_guide as GD
import poe2_solver as SV

n = 0


def check(ok, what):
    global n
    n += 1
    if not ok:
        print("FAILED:", what); sys.exit(1)


def res(costs, based, uses=None, runs=None, unknown=()):
    r = GD.Result(None)
    r.costs, r.based, r.done, r.runs, r.spent = list(costs), list(based), len(costs), runs or len(costs), float(sum(costs))
    r.uses = {GD.BASE: sum(based), **{k: v * len(costs) for k, v in (uses or {}).items()}}
    r.cost_unknown = set(unknown)
    return r


# ---- odds both ways
check([CH.odds(p) for p in (1 / 24, 1 / 593, 0.25, 0.6, 0.99, 0, 1 / 2500, 1 / 9.5)] ==
      ["1 in 24 (4%)", "1 in 593 (0.2%)", "1 in 4 (25%)", "60%", "almost always", "rarely", "1 in 2,500 (0.04%)", "1 in 9.5 (11%)"], [CH.odds(p) for p in (1 / 24, 1 / 593, 0.25, 0.6, 0.99, 0, 1 / 2500, 1 / 9.5)])
check(CH.odds(1 / 24, True) == "about 1 in 24 (4%)" and CH.odds(1 / 24, of="bases") == "1 in 24 bases (4%)", "about, and of what")

# ---- a range: 8 in 10 crafts are between the two, the average is in there
a = res(range(1, 101), [3] * 100, {"Chaos Orb": 2, "Orb of Annulment": 0.02})
check(CH.span(a) == (11, 91) and sum(11 <= c <= 91 for c in a.costs) == 81 and a.mean_cost() == 50.5, CH.span(a))
check(CH.kinds(a) == ["Chaos Orb"] and abs(CH.orbs(a) - 2.02) < 1e-9 and CH.bases(a) == (3, 3.0, 3), "what hardly ever comes up isn't something to buy")
gave = res(range(1, 81), [1] * 80, runs=100)
check(CH.span(gave) == (11, None) and CH.bases(gave)[2] is None and CH.steps_of(gave) is None, ("crafts that gave up: no top", CH.span(gave)))
div = lambda x: f"≈ {x:.0f} div" if x >= 1 else f"≈ {x * 100:.0f} ex"
check([CH.amounts(*x, div) for x in ((2, 14), (.3, 14), (.1, .4), (5, 5))] == ["2 to 14 div", "30 ex to 14 div", "10 to 40 ex", "about 5 div"], [CH.amounts(*x, div) for x in ((2, 14), (.3, 14), (.1, .4), (5, 5))])

# ---- the bases: a warning when it can take more than about 100, and when so many aren't for sale
check(CH.base_warning(18, 40) == "" and CH.base_warning(18, 40, 600) == "", "18 bases: nothing to say")
check(CH.base_warning(75, 164) == "1 in 10 crafts needs more than 164 bases." and CH.base_warning(131, 300) == "It takes about 131 bases on average, and 1 in 10 crafts needs more than 300.", CH.base_warning(131, 300))
check(CH.base_warning(8, 40, 0) == "None are for sale now." and CH.base_warning(75, 164, 0) == "1 in 10 crafts needs more than 164 bases. None are for sale now.", ("no \"Only 0\"", CH.base_warning(8, 40, 0)))
check(CH.base_warning(18, 40, 17) == "Only 17 are for sale now." and CH.base_warning(75, 164, 1) == "1 in 10 crafts needs more than 164 bases. Only 1 is for sale now.", CH.base_warning(75, 164, 1))
import poe2_trade as TR
check(CH.base_warning(18, 40, TR.AtLeast(7)) == "The app has only seen 7 for sale so far." == CH.for_sale(TR.AtLeast(7)).join(["", "."]).capitalize().replace("the app", "The app"), CH.base_warning(18, 40, TR.AtLeast(7)))
check(CH.base_warning(18, None) and "far more" in CH.base_warning(180, None), "no top")
check(CH.most_bases(None) == CH.most_bases(5000) == CH.most_bases(0) == SV.MANY and CH.most_bases(17) == 34 and CH.most_bases(2) == 20, "fewer when hardly any are for sale")

# ---- the two routes: the cheapest from any kind of base, and the easiest when it's a lot less to do and at most about twice as dear
low, easy, dear, far = res([10] * 50, [80] * 50, {"x": 200}), res([18] * 50, [5] * 50, {"x": 60}), res([40] * 50, [1] * 50, {"x": 5}), res([3] * 50, [2600] * 50, {"x": 5000})
check(CH.two({}) == [] and CH.two({"cheapest": low}) == [("cheapest", low)], "none, one")
check(CH.two({"cheapest": low, "easiest": easy}) == [("cheapest", low), ("easiest", easy)], "both")
check(CH.two({"cheapest": low, "easiest": dear}) == [("cheapest", low)], "four times as dear is no route to show")
check(CH.two({"cheapest": low, "part": easy, "lowil": far}) == [("cheapest", low), ("part", easy)], "a magic base that saves the work; 2,600 bases never win")
cheap = res([4] * 50, [60] * 50, {"x": 150})
check(CH.two({"cheapest": low, "lowil": cheap, "easiest": easy})[0] == ("lowil", cheap), "cheaper bases of a lower level are the cheapest then")
check(CH.two({"cheapest": low, "part": res([15] * 50, [2] * 50, {"x": 190}), "base_unknown": True})[0][0] == "part", "what a white base costs is unknown: the way with every price known comes first")
check(CH.two({"cheapest": low, "base_unknown": True}) == [("cheapest", low)], "and alone it's still told")
check(CH.two({"cheapest": far}) == [("cheapest", far)] and CH.far_too_many(far) and not CH.far_too_many(low), "nothing better: it's still told")
got = SV.join({"all": [dear, far], "safest": far, "same": {}}, None)
check(got["cheapest"] is dear and got["easiest"] is None and "safest" not in got, got)
low.easier = easy
got = SV.join({}, low)
check(got["cheapest"] is low and got["easiest"] is easy and got["all"] == [low, easy], "the calculated ones")
check(SV.join({"all": []}, None) == {"all": []}, "nothing at all")

# ---- the answer
say = lambda c, b, **k: CH.verdict(c, b, div, **k)
check(say(191, 38)[:2] == ("not", "Not worth crafting: buy it") and "about 5 times as much" in say(191, 38)[2], say(191, 38))
check(say(60, 38)[0] == "buy" and say(40, 38)[0] == say(36, 38)[0] == "same" and say(10, 38)[0] == "craft" and "10 div" in say(10, 38)[2], [say(x, 38) for x in (60, 40, 36, 10)])
check(say(10, None, checked=False)[0] == "ask" and say(10, None)[:2] == ("unknown", "Craft or buy: unknown"), "not looked yet, or nobody knows")
check(say(10, None, least=50)[0] == "craft" and say(60, None, least=50)[0] == "unknown", "dearer than that")
check(say(10, 38, unpriced=["Omen of Light"])[0] == "unknown" and "Omen of Light" in say(10, 38, unpriced=["Omen of Light"])[2], "a missing price never counts as free")
check(say(60, 38, unpriced=["Omen of Light"])[0] == "buy" and say(600, 38, unpriced=["Omen of Light"])[0] == "not", "dearer already without it")
check(say(3, None, too_many=2600)[:2] == ("not", "Not worth crafting") and say(3, 5, too_many=2600)[1] == "Not worth crafting: buy it" and "2,600" in say(3, 5, too_many=2600)[2], say(3, 5, too_many=2600))
check(say(None, 5)[0] == "unknown", "no way to craft it")

check(say(3, 300, too_many=295)[:2] == ("unknown", "Crafting is cheaper, but it takes hundreds of bases") and "about 300 div" in say(3, 300, too_many=295)[2], say(3, 300, too_many=295))
check("about 90 div" in say(90, 60, too_many=295)[2] and "about 60 div" in say(90, 60, too_many=295)[2], "both prices, so he can see for himself")
got = say(10, 38, rough="The price of the bases is from only 1 seller.")
check(got[0] == "unknown" and "look at the bases" in got[1] and "1 seller" in got[2] and say(191, 38, rough="x")[0] == "not", ("one seller is no plain yes", got))
check(CH.base_warning(0, None) == "" == CH.base_warning(0.3, None, 2), "his own item: no word about hundreds of bases")
own = res([1.0] * 90, [0] * 60 + [2] * 30, runs=100)
check(abs(CH.lost(own) - .4) < 1e-9 and CH.lost(res([1] * 10, [0] * 10)) == 0, ("his own item: how often it gets lost", CH.lost(own)))
check([CH.two_digits(x) for x in (14.2, 5.71, 10.4, .996, .05, .02, .37, 1912, 0)] == ["14", "5.7", "10", "1", "0.05", "0.02", "0.37", "1,900", "0"], [CH.two_digits(x) for x in (14.2, 5.71, 10.4, .996, .05, .02, .37, 1912, 0)])

# ---- several crafts together: they don't all go badly at once
rng = random.Random(4)
many = [res([rng.expovariate(1 / 10) for _ in range(4000)], [1] * 4000) for _ in range(6)]
lo, hi = CH.together([CH.steps_of(r) for r in many], fixed=5.0)
real = sorted(5 + sum(rng.expovariate(1 / 10) for _ in range(6)) for _ in range(20000))
check(abs(lo / real[2000] - 1) < .06 and abs(hi / real[18000] - 1) < .06, (lo, real[2000], hi, real[18000]))
check(hi < 5 + sum(CH.span(r)[1] for r in many) * .75 and lo > 5 + sum(CH.span(r)[0] for r in many), "a smaller range than all the ends added up")
check(CH.together([], 7) == (7, 7) and CH.together([[1, 1]], 2) == (3, 3), "only bought items")
q = CH.rough_steps(10.0)
check(len(q) == 20 and q == sorted(q) and abs(sum(q) / 20 - 10) < 1e-9 and CH.together([q], 0)[1] > 20, (q, "the usual shape"))
k = CH.kept(a)
check(k["craft"] == 50.5 and k["low"] == 11 and k["bad"] == 91 and k["most"] == 3 and len(k["q"]) == 20 and abs(sum(k["q"]) / 20 - 50.5) < .1, k)
# ---- items for sale to begin with (poe2_starts): held against the ways from white bases that stand on the page
white, low = res([2.0] * 10, [5] * 10), res([1.0] * 10, [5] * 10)
kind = lambda cost, based=3: {"label": str(cost), "res": res([cost] * 10, [based] * 10), "mean": cost}
def sale(kinds=(), *means): return {"kinds": list(kinds), "starts": [{"name": str(x), "mean": x} for x in means]}
k1, k2, k3 = kind(.8), kind(1.5), kind(.5, 900)
got = CH.better({"cheapest": white}, sale([k1, k2], .6, 2.5)); check(got[0] == [k1, k2] and [s["name"] for s in got[1]] == ["0.6"] and got[2] == 2.0, got)
got = CH.better({"cheapest": white, "lowil": low}, sale([k1, k2], .6, 1.4)); check(got[0] == [k1] and [s["name"] for s in got[1]] == ["0.6"] and got[2] == 1.0, ("white ones of a lower item level are cheaper than some of them", got))
got = CH.better({"cheapest": white, "part": k1["res"]}, sale([k1, k2])); check(got[0] == [k1, k2] and got[2] == 2.0, ("the kind that is shown already isn't held against itself", got))
check(CH.better({"cheapest": white}, sale([k3]))[0] == [], "900 of them for one item is no better start")
check([s["mean"] for s in CH.better({"cheapest": white}, sale([], None))[1]] == [None], "what it comes to is unknown: it isn't thrown away, and isn't called cheaper either")
print(f"smoke_choice: {n} checks OK")
