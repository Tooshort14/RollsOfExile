"""Items for sale that are already half done: which of them gets the player to his goal cheaper than white bases do.

The calculation (poe2_solver) knows for every kind of half-done item what it still costs to finish. So this file asks the trade site for items that have some of the wanted stats, reads their
modifiers, and adds up: what the seller asks, and what is left to craft. Before 0.32 the planner only knew white bases and magic ones with the one hardest stat, but two real crafts (30 Dec 2026,
a helmet and a body armour of the owner's) went several times cheaper from a magic one with two of the stats, and from a rare with all but one.

What keeps it honest:
- a modifier it can't place makes the whole listing unreadable: it's left out, never guessed.
- the cost shown is played (poe2_guide.simulate), like that of every other way. When a single item goes wrong it goes on with the best kind to buy again and again, or with white bases.
- an item counts only when it saves something against white bases: at least SAVES of the cost.
No window here, and no request of its own: the client (poe2_trade.TradeClient) does them."""
import itertools
import math
import re
import threading
from collections import namedtuple

import poe2_guide as GD
import poe2_solver as SV
import poe2_trade as TR

TRIPS = 12                            # the requests find() takes: two kinds of magic item and three of rare ones, a search and a look at the ten cheapest each, and two that the site can refuse
CALCS = 3                             # so many kinds get a calculation of their own, side by side (each takes about as long as the one from white bases)
AGAIN = 3                             # fewer offers that are any good than this aren't a kind to buy again and again: they are looked at one by one
KIND = 0.6                            # and of rare ones so many of those read have to be any good
SAVES = 0.10                          # it has to be this much cheaper than from white bases
SHOWN = 3
RUNS = 1000                           # so often a single one is played: 400 were up to a tenth off
SIDE = {"P": "prefix", "S": "suffix"}


# ---- reading a listing
def _plain(text):
    """The words of a line without numbers and the site's [marks|like these]."""
    return re.sub(r"[^a-z%]+", " ", re.sub(r"\[(?:[^\]|]*\|)?([^\]]*)\]", r"\1", text).lower()).strip()


def shown(text):
    """A line of a listing as the game shows it."""
    return re.sub(r"\[(?:[^\]|]*\|)?([^\]]*)\]", r"\1", text)


Line = namedtuple("Line", "text mod mark side name tier")          # mod: its id for the craft; mark: "", "fractured", "desecrated" or "crafted"; name and tier: as the site has them


class Reader:
    """Turns listings of one base into the craft's own items. pool: poe2_guide.Pool of the craft, one: the base's pool without a level (poe2_affixes.ModPool.data[class][base]), des: what the Well adds,
    names: {mod id: [name, text, ...]}"""

    def __init__(self, pool, one, des, names):
        self.pool, self.names, self.by = pool, names, {}
        for side in ("prefix", "suffix"):
            for m in list(one.get(side, [])) + [tuple(x) for x in (des or {}).get(side, [])]:
                self.by.setdefault((side, (names.get(m[1]) or [""])[0].strip().lower()), []).append(m)

    def _which(self, side, name, level, texts):
        """The one modifier of this side, name and level, or None."""
        got = {m[1]: m for m in self.by.get((side, name), ()) if m[2] == level or level <= 1 >= m[2]}
        if len(got) > 1:                               # hybrids and their like: by the words
            got = {i: m for i, m in got.items() if {_plain(x) for x in self.names[i][1].split(" / ")} == set(texts)}
        return next(iter(got.values())) if len(got) == 1 else None

    def _best(self, side, m):
        """A tier that needs a higher item level than the craft goes by: it counts as the best one there. (One that comes from nowhere else stays what it is.)"""
        same = [x for x in self.pool.base[side] if x[0] == m[0] and x[2] <= m[2]]
        return max(same, key=lambda x: x[2]) if same else tuple(m[:5])

    def read(self, item):
        """(the craft's item, [Line]) of a listing's item, or None when something on it isn't known, or nothing can be crafted on it."""
        rarity = (item.get("rarity") or "").lower()
        if rarity not in ("magic", "rare") or not item.get("identified", True) or any(item.get(k) for k in ("corrupted", "mirrored", "sanctified", "doubleCorrupted", "duplicated")):
            return None
        seen = {}
        for line in item.get("explicitMods") or []:
            if not isinstance(line, dict) or not line.get("mods"):
                return None                                                # no details: an unrevealed one, or another format
            for m in line["mods"]:
                k = (SIDE.get(str(m.get("tier") or "?")[0]), str(m.get("name") or "").strip().lower(), int(m.get("level") or 1), str(line.get("domain") or "explicit"), str(m.get("tier") or "?")[1:] or "1", str(m.get("name") or ""))
                seen.setdefault(k, []).append(line["description"])
        out, lines = GD.new_item(), []
        out["rarity"] = rarity
        for (side, name, level, domain, tier, said), texts in seen.items():
            m = self._which(side, name, level, [_plain(t) for t in texts]) if side and name else None
            if m is None or domain not in ("explicit", "fractured", "desecrated", "crafted"):
                return None
            mine = (self.pool.by_id.get(m[1]) or self.pool.des_by_id.get(m[1]) or ("", None))[1] or self._best(side, m)
            out["mods"].append(tuple(mine) + (side,))
            if domain != "explicit":
                out[{"fractured": "locked", "desecrated": "desmods", "crafted": "crafted"}[domain]].add(mine[1])
            lines += [Line(shown(t), mine[1], domain if domain != "explicit" else "", side, said, tier) for t in dict.fromkeys(texts)]
        n = {s: sum(m[5] == s for m in out["mods"]) for s in ("prefix", "suffix")}
        most = {"prefix": 1, "suffix": 1} if rarity == "magic" else self.pool.slots
        if not out["mods"] or any(n[s] > most[s] for s in n):
            return None
        return out, lines


# ---- what to ask for
def _like(pool, want):
    """A modifier that gives this stat at the lowest tier that will do, as the calculation sees it."""
    known = {**pool.by_id, **pool.des_by_id}
    mods = [known[i][1] for i in want.ids if i in pool.by_id] or [known[i][1] for i in want.ids if i in known]
    return tuple(min(mods, key=lambda m: m[2])) + (want.side,) if mods else None


def _with(pool, wants, rarity):
    """An item with just these stats, or None when it can't be."""
    mods, x = [_like(pool, w) for w in wants], GD.new_item()
    if None in mods or any(set(a[4]) & set(b[4]) for a, b in itertools.combinations(mods, 2)):
        return None
    x["rarity"], x["mods"] = rarity, mods
    return x


def filters_of(want, pool, names, index, local):
    """The site's filters for a stat at the lowest roll that will do: [[one filter, or several of which any will do], ...] for each of its lines, or None: the site doesn't know it."""
    m = _like(pool, want)
    text = (names.get(m[1]) or ["", ""])[1] if m else ""
    if not text:
        return None
    asked, unknown = TR._asked([(l, "explicit") for l in TR.tier_line(text)], index, local)
    return None if unknown or not asked else [TR._filters(ids, TR._total(same)[0]) for (ids, _k), same in asked.items()]


def _query(base, groups, rarity="", level=None, most=None):
    """level: with everything else the site can look at, too: the rarity, the item level (most: and at most this one), nothing corrupted."""
    q = {"query": {"status": {"option": TR.MARKET_STATUS}, "type": base, "stats": groups}, "sort": {"price": "asc"}}
    if rarity == "magic" or level is not None:
        q["query"]["filters"] = {"type_filters": {"filters": {"rarity": {"option": rarity}}}}
    if level is not None:
        q["query"]["filters"]["misc_filters"] = {"filters": {"ilvl": {"min": level, **({"max": most} if most else {})}, **TR.CLEAN}}
    return q


def questions(policy, base, names, index, local, room=TR.ROOM):
    """What to ask for, [{"rarity", "wants", "open": {side: open slots it needs}, "value", "level", "query", "small"}]: magic items with a prefix and a suffix of the goal or one stat alone, and rare ones with all but one
    or two of the stats and the open slots for the rest. The calculation from white bases picks: of each sort those that leave the least to do. "query" asks for everything (it's what the
    player opens, too), "small" leaves out what an item shows by itself (item level, corrupted, ...) and fits into what the site takes without a login on a bad day (poe2_trade.cost): each item is
    looked at anyway. "level": the item level that the stats it still needs can roll at, all tiers that will do: for those it has already it doesn't matter."""
    goal, pool, top = policy.goal, policy.pool, policy.sol.top
    known = {w: f for w, f in ((w, filters_of(w, pool, names, index, local)) for w in goal.wants) if f}
    need = sum(n for n, _ws in goal.groups)

    def row(ws, rarity):
        x = _with(pool, ws, rarity)
        v = policy.value(x) if x and not goal.met(x["mods"]) else None
        if v is None or v >= top:
            return None
        one = [f for w in ws for alts in known[w] if len(alts) == 1 for f in alts]
        any_ = [alts for w in ws for alts in known[w] if len(alts) > 1]                       # two stats with the same words on the site: either will do
        room_ = {}
        if rarity == "rare":
            left = [w for w in goal.wants if w not in ws]
            for side in ("prefix", "suffix"):
                n = min(goal.need_count(x["mods"], side), pool.slots[side] - sum(w.side == side for w in ws)) if left else 0
                if n > 0:
                    room_[side] = n
            one += [{"id": TR.EMPTY[k], "disabled": False, "value": {"min": n}} for k, n in room_.items()]
        groups = ([{"type": "and", "filters": one}] if one else []) + [{"type": "count", "value": {"min": 1}, "filters": alts} for alts in any_]
        small, level = _query(base, groups, rarity), GD.needed_ilvl(goal, pool, [w for w in goal.wants if w not in ws])
        return {"rarity": rarity, "wants": ws, "open": room_, "value": v, "level": level, "query": _query(base, groups, rarity, level, _most(pool)), "small": small} if TR.cost(small) <= room else None
    of = lambda side: [w for w in known if w.side == side]
    first = lambda sets, rarity, n: sorted((r for r in (row(ws, rarity) for ws in sets) if r), key=lambda r: r["value"])[:n]
    out = first(itertools.chain(itertools.product(of("prefix"), of("suffix")), ((w,) for w in known)), "magic", 2)
    if need == 3:
        return out + first(itertools.combinations(known, 2), "rare", 3)
    if need > 3:
        return out + first(itertools.combinations(known, need - 1), "rare", 2) + first(itertools.combinations(known, need - 2), "rare", 1)
    return out


# ---- the prices of real items
def _most(pool):
    """The highest item level the calculation holds for, or None: basic Forgemark materials and Gnawed bones do nothing above it."""
    return GD.PLAIN_MAX_ILVL if pool.ilvl <= GD.PLAIN_MAX_ILVL else None


def _offers(client, league, k, n, reader, to_price):
    """(how many are for sale, how many were read, [{"entry", "item", "lines", "price", "seller"}] of those that can be crafted on) for one of the questions"""
    room, most = client.room() if hasattr(client, "room") else None, _most(reader.pool)
    total, got = client.entries(k["query"] if room is None or TR.cost(k["query"]) <= room else k["small"], league, n)
    out = []
    for e in got:
        it, lst = e.get("item") or {}, e.get("listing") or {}
        cost, one = to_price(lst.get("price") or {}), reader.read(it)
        if cost is None or cost <= 0 or one is None or one[0]["rarity"] != k["rarity"] or not k["level"] <= int(it.get("ilvl") or 0) <= (most or 100):
            continue
        out.append({"entry": e, "item": one[0], "lines": one[1], "price": cost, "seller": (lst.get("account") or {}).get("name") or e.get("id")})
    return total, len(got), sorted(out, key=lambda o: o["price"])


def _each(offers, n):
    """What one of them costs when the player needs about n: the average of so many of the cheapest, at least five. Those that it hasn't read cost at least as much as the dearest it has."""
    v = [o["price"] for o in offers[:max(5, math.ceil(n))]]
    return (sum(v) + max(0.0, n - len(v)) * v[-1]) / max(n, len(v))


def _of_kind(goal, item, wants):
    """Whether it has the stats its kind is named for, and no more that counts. One with a stat more is luck: what he buys again and again doesn't have it. Another one of an "Any of" that is
    met already is nothing more."""
    return set(wants) <= set(goal.satisfied(item["mods"])) and GD.item_score(goal, item) == len(wants)


def _span(costs, plus=0.0):
    v = sorted(costs)
    return v[int(.1 * len(v))] + plus, v[min(len(v) - 1, int(.9 * len(v)))] + plus


def _play(policy, price, each, item=None, then=None, runs=RUNS):
    """A poe2_guide.Result of crafts by this policy. item: one to begin with. then: the items it goes on with (each costs `each`), None: white bases."""
    return GD.simulate(policy, runs=runs, seed=11, price=price, base_price=each, max_actions=100000, max_bases=10 ** 6, work=600000, record=False, start=item or then, start_repeat=item is None and bool(then),
                       then_white=item is not None and not then, then=then if item is not None else None)


def copied(item, lines, cls):
    """A listing's item the way the game copies it (Ctrl+Alt+C), for "My item"."""
    out = []
    for (side, name, tier, mark), some in itertools.groupby(sorted(lines, key=lambda l: l.side), key=lambda l: (l.side, l.name, l.tier, l.mark)):
        out += [f'{{ {mark.title() + " " if mark else ""}{side.title()} Modifier "{name}" (Tier: {tier}) }}'] + [l.text + (f" ({mark})" if mark else "") for l in some]
    title = [x for x in (shown(item.get("name") or ""), shown(item.get("baseType") or item.get("typeLine") or "")) if x]
    return "\n".join([f"Item Class: {cls}", f"Rarity: {(item.get('rarity') or 'Rare').title()}"] + title + ["--------", f"Item Level: {item.get('ilvl')}", "--------"] + out) + "\n"


# ---- all of it
def find(client, league, calc, goal, pool, cls, base, ilvl, index, names, to_price, price, essences=None, allowed=None, local=False, one=None, des=None, white=None, told=None, stop=None):
    """What to begin with instead of white bases. calc: the calculated way from white ones (its policy is a poe2_solver.Best). to_price: a listing's price in the unit of price(), None: no rate for it.
    white: what a white base costs. told(words): what it is doing. stop(): nobody waits any more (it then returns None).
    {"kinds": items to buy again and again, "starts": single ones that are better still, "white", "looked", "asked": how many questions, "note"}. Raises what the client raises when not one question was answered."""
    told, stop = told or (lambda words: None), stop or (lambda: False)
    pol, from_white = calc.policy, calc.mean_cost()
    out = {"kinds": [], "starts": [], "white": from_white, "looked": 0, "asked": 0, "note": ""}
    if not isinstance(pol, SV.Best):
        return out
    local = TR.own_lines(cls) or ("weapon" if local else "")
    reader, asked = Reader(pool, one or {}, des, names), 0
    plan, singles = questions(pol, base, names, index, local), []
    found = []
    try:
        for i, k in enumerate(plan):
            if stop():
                return None
            told(f"Looking for a better start: {i + 1} of {len(plan)}...")
            total, n, offers = _offers(client, league, k, 10, reader, to_price)
            asked, out["looked"] = asked + 1, out["looked"] + n
            out["asked"] = asked
            singles += [dict(o, query=k["query"]) for o in offers]
            # what's left out: too much on them that's in the way, and those that are finished already (they are looked at one by one below)
            use = [o for o in offers if (lambda v: v is not None and 0 < v < pol.sol.top)(pol.value(o["item"]))]
            kind = [o for o in use if _of_kind(goal, o["item"], k["wants"])]
            if len(kind) >= AGAIN and len(use) >= (KIND if k["rarity"] == "rare" else 0) * n:
                found.append(dict(k, label=" and ".join(GD.lowest(pool, w) for w in k["wants"]), listed=total if len(use) == n else type(total)(total * len(use) // n), offers=kind))
    except (TR.RateLimited, TR.TooComplex, OSError) as e:
        if not asked:
            raise
        out["note"] = f"Not everything was looked at: {e}."
    # which of them are worth a calculation: played by the steps for white bases it's never better than what the calculation then finds
    for k in found:
        k["items"], k["each"] = [o["item"] for o in k["offers"][:5]], _each(k["offers"], 5)
        k["guess"] = _play(pol, price, k["each"], then=k["items"], runs=200).mean_cost()
    told("Working out the way from there...")
    best = [k for k in _calculated(sorted(found, key=lambda k: k["guess"])[:CALCS], goal, pool, cls, price, essences, allowed, stop) if k["mean"] <= (1 - SAVES) * from_white and k["listed"] >= k["needs"]]
    if stop():
        return None
    out["kinds"] = sorted(best, key=lambda k: k["mean"])
    # single ones, held against the best kind
    top = out["kinds"][0] if out["kinds"] else None
    lead, mean, each, then = (top["res"].policy, top["mean"], top["each"], top["items"]) if top else (pol, from_white, white, None)
    told("Looking at the single items...")
    out["starts"] = _singles(singles, lead, mean, each, then, goal, price, cls, stop)
    return None if stop() else out


def _calculated(found, goal, pool, cls, price, essences, allowed, stop):
    """These kinds, each with the cheapest way from it: "res", "mean", "lo", "hi", "needs", "few". Those without one are left out."""
    def one(k):
        try:
            r = SV.route(goal, pool, cls, price, k["each"], essences, allowed=allowed, start=k["items"], progress=lambda *_a: stop() and _stopped())
            if r is None:
                return
            real = _each(k["offers"], r.per_item(GD.BASE))
            if real > 1.05 * k["each"]:                                    # it takes more than the five cheapest
                k["each"], r = real, _play(r.policy, price, real, then=k["items"], runs=r.runs)
            sellers, (lo, hi) = len({o["seller"] for o in k["offers"]}), _span(r.costs)
            k.update(res=r, mean=r.mean_cost(), lo=lo, hi=hi, needs=r.per_item(GD.BASE), few=sellers if sellers < TR.MIN_SELLERS else 0)
        except Exception as e:
            k["error"] = e
    others = [threading.Thread(target=one, args=(k,), daemon=True) for k in found[1:]]
    for t in others:
        t.start()
    for k in found[:1]:
        one(k)
    for t in others:
        t.join()
    wrong = [k["error"] for k in found if "error" in k]
    if wrong and not stop():
        raise wrong[0]
    return [k for k in found if "res" in k]


def _stopped():
    raise RuntimeError("stopped")


def _singles(offers, policy, mean, each, then, goal, price, cls, stop):
    """The single items that beat `mean`, the best first."""
    rows, seen = [], set()
    for o in offers:
        if o["entry"].get("id") in seen:                                   # two searches can find the same one
            continue
        seen.add(o["entry"].get("id"))
        v = policy.value(o["item"])
        if v is not None and o["price"] + v < policy.sol.top and o["price"] < mean:
            rows.append((o["price"] + v, o))
    out = []
    for _v, o in sorted(rows, key=lambda x: x[0])[:5]:
        if stop():
            return []
        r = _play(policy, price, each or 0.0, item=o["item"], then=then)
        if not r.done or each is None and r.uses.get(GD.BASE):                 # it needs white bases when it goes wrong, and nobody knows what those cost
            continue
        total = r.mean_cost() + o["price"]
        if total > (1 - SAVES) * mean:
            continue
        it, got = o["entry"]["item"], goal.satisfied(o["item"]["mods"])
        good = {m[1] for m in o["item"]["mods"] if any(m[1] in w.ids and m[5] == w.side for w in got)}
        p, (lo, hi) = o["entry"]["listing"]["price"], _span(r.costs, o["price"])
        out.append({"name": shown(it.get("name") or it.get("typeLine") or ""), "base": it.get("baseType") or "", "rarity": (it.get("rarity") or "").lower(), "asks": f"{p['amount']:g} {p['currency']}", "price": o["price"],
                    "mods": [(l.text, "want" if l.mod in good else "fixed" if l.mark == "fractured" else "other") for l in o["lines"]], "have": len(got), "of": sum(n for n, _ws in goal.groups), "mean": total, "lo": lo, "hi": hi,
                    "text": copied(it, o["lines"], cls), "query": o["query"]})
    return sorted(out, key=lambda x: x["mean"])[:SHOWN]
