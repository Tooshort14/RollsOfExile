"""The question before a Chaos run that takes very many orbs: how many on average for the very item in the slot, how likely
a hit is within the player's own limit, and what else would do (T2 as well, or a better Chaos Orb). No window in here.

Why: a player used 7,000 Chaos Orbs overnight for a T1 that takes about 3,590 on average. The page had said so, but a number
beside the stats is easy to overlook (1 Jan 2027). Every number is an estimate: the game doesn't show its odds."""
import collections
import re

import poe2_affixes as AX
import poe2_regex as RX

ASK = 1000                     # orbs on average from which the app asks first
BUDGET = 1_200_000             # simulated orbs behind the question (about three seconds for a goal this rare, a moment for the others)

Way = collections.namedtuple("Way", "kind tier targets label")           # kind: "t2" (other targets) or "orb" (another Chaos Orb)


def mean_of(res):
    """The average of AX.summarize's result, or what it is at least when hits were too few. None: nothing known."""
    return (res.get("mean") or res.get("floor")) if res else None


def rare(res):
    """Does this goal take so many orbs that the app asks first?"""
    return (mean_of(res) or 0) > ASK


def share(mean, orbs):
    """The chance of a hit within so many orbs (each is as likely as the last one), 0 to 1, or None."""
    if not mean:
        return None
    return 1 - (1 - 1 / max(1.0, mean)) ** max(0, orbs)


def in_hundred(p):
    """0.858 -> 'about 86 in 100'."""
    n = round(100 * p)
    return "fewer than 1 in 100" if n < 1 else "more than 99 in 100" if n > 99 else f"about {n} in 100"


def _on(pool, names, text, targets):
    """(the mods its base can have, the copied item as poe2_regex reads it, its level), or None when the app doesn't know the base."""
    cls = targets[0].family.cls
    base = AX.find_base(text, AX.parse_item(text), pool) if cls in pool.data else ""
    mods = pool.with_rune(cls, base, pool.rune_named(AX.rune_kind_of(text))) if base else None
    if not mods:
        return None
    level = re.search(r"^Item Level: (\d+)", text, re.M)
    return mods, RX.recognize(RX.Search("x"), RX.Known(mods, names), names, cls, base, item=text), int(level.group(1)) if level else 82


def own_odds(pool, names, text, targets, need, floor=0, trials=300, budget=BUDGET, seed=None, stop=None):
    """AX.summarize's result for Chaos Orbs on this very item, from the mods it has now: its base, its level and its fractured
    mods. pool: AX.ModPool, names: AX.ModExtra.names. None when the app doesn't know the base."""
    on = _on(pool, names, text, targets)
    if not on or not on[1].mods:
        return None
    mods, item, level = on
    start = [(side, mod.id if mod else f"own{i}", mod.groups if mod else (), frac) for i, (side, mod, frac, _l) in enumerate(item.mods)]
    return AX.summarize(AX.simulate(mods, targets, need, level, "None", trials=trials, max_rolls=budget, seed=seed, min_level=floor,
                                    budget=budget, room=item.slots, stop=stop, start=start))


def fill_first(pool, names, text, targets, need, floor=0, trials=300, budget=BUDGET, seed=None, stop=None):
    """(open places, AX.summarize's result for the same item once they are filled), or None when it is full. With open places on both
    sides a Chaos Orb adds a prefix or a suffix, whichever comes; on a full item it only gives back the side it took from. What the
    Exalted Orbs bring isn't known, so this is a random full rare with a fractured mod on the same side."""
    on = _on(pool, names, text, targets)
    if not on or not on[1].mods:
        return None
    mods, item, level = on
    left, fixed = sum(item.slots) - len(item.mods), [side for side, _m, frac, _l in item.mods if frac]
    if left < 1 or len(fixed) > 1:
        return None
    return left, AX.summarize(AX.simulate(mods, targets, need, level, fixed[0].title() if fixed else "None", trials=trials, max_rolls=budget,
                                          seed=seed, min_level=floor, budget=budget, room=item.slots, stop=stop))


def ways(targets, tier):
    """What else would do for these stats with this kind of Chaos Orb: [Way]."""
    out, tiers = [], list(AX.CHAOS_TIERS)
    wider = [AX.Target(t.family, ("T1", "T2")) if t.tiers == ("T1",) and t.family.rows(("T2",)) else t for t in targets]
    if any(w is not t for w, t in zip(wider, targets)):
        out.append(Way("t2", tier, wider, "T1 or T2"))
    for better in tiers[tiers.index(tier) + 1 if tier in tiers else 1:]:
        out.append(Way("orb", better, list(targets), f"{better} Chaos Orbs"))
    return out
