"""Craft it or buy it: what the Craft planner and the Build crafter say about a craft in the end. No screen here, only the sums and the words.

The owner's rules (29 Dec 2026): a cost is a range (8 in 10 crafts cost between the two), with the average beside it because that is what counts against a price. Two routes, the
cheapest and the easiest. About 100 bases at most, and a clear warning when it can take more. "Not worth crafting: buy it" when no way makes sense, with the reason and
the stat to accept a tier lower. What has no price is unknown, never free. Every number is an estimate."""
import math
import random

import poe2_guide as GD
import poe2_solver as SV

LOW, HIGH = 0.1, 0.9        # a range: 8 in 10 crafts are between these
WORTH = 3.0                 # crafting that costs this many times what a finished one costs isn't worth it
CLOSE = 1.15                # up to this far apart, crafting and buying cost about the same: the prices aren't more exact than that
SHOWN = 0.05                # a currency that one craft in twenty uses isn't something to buy before you start


odds = GD.odds              # "1 in 24 (4%)"


def two_digits(x):
    """An amount as exactly as an estimate deserves: 14, 5.7, 0.37, 1,900."""
    if x <= 0:
        return "0"
    d = 1 - math.floor(math.log10(x))
    text = f"{round(x, d):,.{max(0, min(d, 3))}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def kinds(res):
    """The currencies a craft takes, without those that hardly ever come up."""
    return [n for n in res.uses if n != GD.BASE and res.per_item(n) >= SHOWN]


def orbs(res):
    """How many currencies one finished item uses on average."""
    return sum(c for n, c in res.uses.items() if n != GD.BASE) / res.done if res.done else 0.0


def span(res):
    """(low, high) of what a finished item costs: 8 in 10 crafts are between. high None: some gave up, so it has no top."""
    lo, hi = res.pct_cost(LOW), res.pct_cost(HIGH)
    return lo if lo != float("inf") else None, hi if hi != float("inf") else None


def bases(res):
    """(low, average, high) of the bases for one finished item. high None: no top."""
    lo, hi = res.pct_bases(LOW), res.pct_bases(HIGH)
    return lo if lo != float("inf") else 1, res.per_item(GD.BASE), hi if hi != float("inf") else None


def far_too_many(res):
    """No way there is needs a sensible number of bases (a few hundred plays are off by up to a quarter)."""
    return res.per_item(GD.BASE) > 1.25 * SV.FAR


def for_sale(listed):
    if hasattr(listed, "only") and listed:                      # a poe2_trade.AtLeast: there can be more
        return f"the app has only seen {int(listed):,} for sale so far"
    return "none are for sale now" if not listed else f"only {listed:,} {'are' if listed != 1 else 'is'} for sale now"


def base_warning(mean, hi, listed=None):
    """What to know about the bases before you start, or "". mean, hi: how many it takes on average, and in 1 of 10 crafts more than that (None: no top).
    listed: how many are for sale now (None: unknown)."""
    out = ""
    if mean < 1:                                       # it starts from an item of your own: other bases are only for when that one is lost
        return ""
    if mean > SV.MANY:
        out = f"It takes about {mean:,.0f} bases on average, and 1 in 10 crafts needs more than {hi:,.0f}." if hi else f"It takes about {mean:,.0f} bases on average, and sometimes far more."
    elif hi is None:
        out = "Some crafts need hundreds of bases."
    elif hi > SV.MANY:
        out = f"1 in 10 crafts needs more than {hi:,.0f} bases."
    if listed is not None and listed < (hi or mean):
        few = for_sale(listed)
        out += f"{' ' if out else ''}{few[0].upper()}{few[1:]}."
    return out


def most_bases(listed=None):
    """How many bases a craft may take on average: about 100, and fewer when hardly any are for sale (new ones get listed all the time, so twice as many)."""
    return SV.MANY if not listed else min(SV.MANY, max(20, 2 * listed))


def two(R):
    """The routes to show: [(key, res)], the cheapest first and then the easiest, when that is another one. R: what the planner found, with "cheapest", "easiest", and the ways
    that start from another base: "part" (magic or rare ones that already have some of the stats) and "lowil" (white ones of a lower item level), each of which can have an easiest way too."""
    ways = [(k, R[k]) for k in ("cheapest", "part", "lowil") if R.get(k)]
    if not ways:
        return []
    ok = [w for w in ways if not far_too_many(w[1])] or ways
    # one whose cost isn't known in full costs more than it says: it isn't the cheapest as long as there is one that is
    ok = [w for w in ok if not w[1].cost_unknown - {GD.BASE} and not (R.get("base_unknown") and w[0] == "cheapest")] or ok
    best = min(ok, key=lambda w: w[1].mean_cost())
    more = [("easiest", R["easiest"])] if R.get("easiest") else []
    more += [w for w in ok if w is not best]
    more = [w for w in more if w[1].mean_cost() <= 1.1 * (1 + SV.EASE) * best[1].mean_cost() and SV.effort(w[1]) <= 0.7 * SV.effort(best[1])]
    return [best] + ([min(more, key=lambda w: (SV.effort(w[1]), w[1].mean_cost()))] if more else [])


def better(R, got):
    """What poe2_starts.find gave, held against what stands on the page: (the kinds of items to buy that beat every way from white bases, the single items that do, what the cheapest of
    those ways costs). R: as for two(). A kind takes the place of "part", so that one doesn't count here."""
    kinds, ref = [k for k in got["kinds"] if two(dict(R, part=k["res"]))[0][0] == "part"], two(dict(R, part=None))[0][1].mean_cost()
    return kinds, [s for s in got["starts"] if s["mean"] is None or s["mean"] < ref], ref


def easier_tier(goal, pool):
    """The stat that gains the most from accepting one more tier: (want, tiers accepted now, times as likely then), or None."""
    best = None
    for w in goal.wants:
        lad = sorted([m for m in pool.base.get(w.side, []) if m[0] == w.family], key=lambda m: -m[2])
        depth = sum(1 for m in lad if m[1] in w.ids)
        if not depth or depth >= len(lad) or depth != len(w.ids):
            continue
        now = pool.chance(w.side, GD.RARE_MIN["Greater"], w.ids)
        then = pool.chance(w.side, GD.RARE_MIN["Greater"], GD.make_want(pool, w.side, w.family, depth + 1, w.label).ids)
        if now > 0 and then / now >= 1.2 and (best is None or then / now > best[2]):
            best = (w, depth, then / now)
    return best


def lost(res):
    """How often the player's own item goes wrong on the way, 0 to 1: given up, or it goes on with a white base."""
    return (res.runs - res.done + sum(b > 0 for b in res.based)) / res.runs if res.runs else 0.0


def verdict(craft, buy, money, unpriced=(), least=None, too_many=None, checked=True, rough=""):
    """(kind, headline, why): what to do. craft, buy: averages in Divine Orbs, None when unknown. unpriced: what the craft uses that has no price (then craft is the least it takes).
    rough: why the craft's cost is shaky (the bases come from one seller, or hardly any are for sale): then it's never a plain yes.
    too_many: bases the way with the fewest needs, when that's far too many. least: a finished one costs more than this. money: writes an amount."""
    about = lambda x: money(x).replace("≈ ", "about ")
    if too_many:
        why = f"Even the way with the fewest bases takes about {too_many:,.0f} for one item."
        if craft is not None and buy is not None and craft * WORTH < buy and not unpriced:
            return "unknown", "Crafting is cheaper, but it takes hundreds of bases", f"{about(craft).capitalize()} on average against {about(buy)}, and about {too_many:,.0f} bases for one item."
        if craft is not None and buy is not None:
            why += f" Crafting costs {'at least ' if unpriced else ''}{about(craft)} on average, a finished one {about(buy)}."
        return ("not", "Not worth crafting: buy it", why) if buy is not None else ("not", "Not worth crafting", why)
    if craft is None:
        return "unknown", "No way to craft it found", ""
    if buy is None:
        if not checked:
            return "ask", "Look what a finished one costs before you craft", "One click on Check the trade site. It only reads the site."
        if least and craft < least and not unpriced:
            return "craft", "Crafting is cheaper", f"{about(craft).capitalize()} on average. A finished one costs more than {about(least)}."
        return "unknown", "Craft or buy: unknown", "What a finished one costs isn't known."
    x = craft / buy if buy else float("inf")
    times = f"{x:,.0f} times" if x >= 9.5 else f"{x:.1f} times".replace(".0 ", " ")
    if unpriced:
        if x >= 1:
            return ("not", "Not worth crafting: buy it", f"Crafting costs at least {times} as much.") if x >= WORTH else ("buy", "Buying is cheaper", f"Crafting costs at least {about(craft)} on average.")
        return "unknown", "Craft or buy: unknown", f"Unknown: {', '.join(unpriced)}. Crafting costs at least {about(craft)}."
    if x >= WORTH:
        return "not", "Not worth crafting: buy it", f"Crafting costs about {times} as much on average: {about(craft)}, and a finished one {about(buy)}."
    if x > CLOSE:
        return "buy", "Buying is cheaper", f"A finished one costs {about(buy)}, crafting {about(craft)} on average."
    if x >= 1 / CLOSE:
        return "same", "Crafting and buying cost about the same", f"Crafting {about(craft)} on average, a finished one {about(buy)}."
    if rough:
        return "unknown", "Crafting looks cheaper, but look at the bases first", f"{about(craft).capitalize()} on average, and a finished one costs {about(buy)}. {rough}"
    return "craft", "Crafting is cheaper", f"{about(craft).capitalize()} on average, and a finished one costs {about(buy)}."


def steps_of(res, n=20):
    """The costs of the played crafts in n groups from the luckiest to the unluckiest, the average of each: enough to add several crafts up (together). None: some gave up."""
    if not res.costs or res.done < res.runs:
        return None
    s = sorted(res.costs)
    parts = [s[len(s) * i // n:len(s) * (i + 1) // n] for i in range(n)]
    return [sum(p) / len(p) for p in parts if p]


def rough_steps(mean, n=20):
    """steps_of for a craft whose plays weren't kept (a price saved by an older version): the usual shape of "try until it works"."""
    x = [-math.log(1 - (i + 0.5) / n) for i in range(n)]
    return [mean * v * n / sum(x) for v in x]


def kept(res):
    """What is saved of a route for a build's item: the average, the two ends of the range, the bases it can take and the steps to add several crafts up."""
    (lo, hi), (_b, _m, most) = span(res), bases(res)
    q = steps_of(res)
    return {"craft": res.mean_cost(), "low": lo, "bad": hi, "most": most, "q": q and [float(f"{x:.4g}") for x in q]}


def together(crafts, fixed=0.0, plays=4000, seed=1):
    """(low, high) of several crafts together: 8 in 10 times the total is between. They don't all go badly at once, so it's a smaller range than the sum of theirs.
    crafts: their steps_of. fixed: what is added to every total (bought items)."""
    if not crafts:
        return fixed, fixed
    rng = random.Random(seed)
    out = sorted(fixed + sum(rng.choice(q) for q in crafts) for _ in range(plays))
    return out[int(LOW * plays)], out[int(HIGH * plays)]


def amounts(lo, hi, money):
    """"2.1 to 14 div": a range as one text. money: writes one amount ("≈ 14.0 div")."""
    a, b = (money(x).replace("≈ ", "") for x in (lo, hi))
    if a == b:
        return "about " + b
    n, unit = a.rsplit(" ", 1) if " " in a else (a, "")
    return f"{n} to {b}" if b.endswith(" " + unit) else f"{a} to {b}"
