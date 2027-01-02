"""What a tab of waystones is worth (no GUI): which ones to sell, and for about how much.

Players pay for the totals at the top of a waystone: Monster Effectiveness, Item Rarity, Pack Size, Waystone Drop Chance and Monster Rarity. So a tab doesn't need a question for each
waystone. The trade site is asked what the ones with at least so much of a total cost, a few times for each total, and every waystone gets the price of the best step it reaches.

Seen on the trade site on 1 Jan 2027 (Tier 15, the cheapest of each seller): any 1 Chaos; 60% Monster Effectiveness 40 Chaos, 50% 15, 40% 2; 80% Item Rarity 16; 150% Waystone Drop Chance 17,
130% 1; 40% Pack Size 6; 60% Monster Rarity 1; any Tier 16 3. The app knows none of these numbers: it asks each time.

- look(): a copied waystone as a Way, or None.
- work(): the plan. ask(need) is the site's answer to one question ({"price": Chaos Orbs or None, "n": sellers, "total": listings}); need: {"tier": 15, "effectiveness": 60}.
- Prices are what sellers ask, an estimate. With fewer than SELLERS sellers there is no price: then it says so.
"""
import re
from collections import namedtuple

# the total on the waystone (poe2_tools.HEADER_LABELS), the trade site's filter for it (its own list, 1 Jan 2027: map_magic_monsters is "Monster Effectiveness", map_rare_monsters "Monster Rarity")
AXES = (("effectiveness", "map_magic_monsters", "Monster Effectiveness"), ("rarity", "map_iir", "Item Rarity"), ("pack", "map_packsize", "Pack Size"),
        ("waystones", "map_bonus", "Waystone Drop Chance"), ("magic_rare", "map_rare_monsters", "Monster Rarity"))
NAME = {k: name for k, _f, name in AXES}
FILTER = {k: f for k, f, _name in AXES}
TIER = 15                 # the highest tier that drops. Lower ones are looked at when the tab has nothing better
STEP = 10                 # a total is asked for in steps of 10%: every tab asks the same few questions
ASKS = 11                 # questions for one tab: two requests each, and the app allows itself 26 in ten minutes
ALIKE = 2                 # of those for the best waystones themselves, when more than one of their totals is worth something
SELLERS = 3               # fewer aren't a price
WORTH = 2.0               # worth selling: at least twice what any waystone of this tier costs

Way = namedtuple("Way", "cell tier totals corrupted text")


def look(text, cell, read):
    """A copied item as a Way. read: poe2_tools.MapMods.read. None: not a waystone with a tier, a unique, or not identified."""
    if not re.search(r"^Item Class: Waystones\s*$", text or "", re.M):
        return None
    m = re.search(r"\(Tier (\d+)\)|^Waystone Tier: (\d+)", text, re.M)
    rd = read(text)
    if not m or rd["rarity"] == "unique" or rd.get("unidentified"):
        return None
    return Way(cell, int(m.group(1) or m.group(2)), {k: int(rd["totals"].get(k) or 0) for k in NAME}, rd["corrupted"], text)


def query(need, status):
    """The trade query for waystones with at least this much. need: {"tier": 15, "effectiveness": 60}. status: poe2_trade.MARKET_STATUS."""
    at_least = {"map_tier": {"min": need["tier"]}, **{FILTER[k]: {"min": v} for k, v in need.items() if k != "tier"}}
    return {"query": {"status": {"option": status}, "stats": [{"type": "and", "filters": []}],
                      "filters": {"type_filters": {"filters": {"category": {"option": "map.waystone"}}}, "map_filters": {"filters": at_least}}}, "sort": {"price": "asc"}}


def words(need):
    """"Tier 15 or higher with 60% Monster Effectiveness" """
    rest = [f"{v}% {NAME[k]}" for k, v in need.items() if k != "tier"]
    return f"Tier {need['tier']}" + " or higher" * (need["tier"] < 16) + (" with " + " and ".join(rest) if rest else "")


class _Plan:
    def __init__(self, ways, ask, tell):
        self.ask_, self.tell, self.asked, self.memo = ask, tell, 0, {}
        self.tier = min(TIER, max(w.tier for w in ways))
        self.ways = [w for w in ways if w.tier >= self.tier]
        self.known = {k: {} for k in NAME}                       # {total: {step: the answer}}

    def ask(self, **need):
        need = dict({"tier": self.tier}, **need)
        key = tuple(sorted(need.items()))
        if key not in self.memo:                                 # two waystones that are alike: one question
            self.tell(self.asked + 1, words(need))
            self.asked += 1
            self.memo[key] = self.ask_(need)
        return self.memo[key]

    def steps(self, k):
        """The steps his waystones reach, the highest first, and how many reach each."""
        out = {}
        for w in self.ways:
            for v in range(STEP, w.totals[k] // STEP * STEP + 1, STEP):
                out[v] = out.get(v, 0) + 1
        return dict(sorted(out.items(), reverse=True))

    def best(self, way):
        """(price, its answer, the total that brings it, the step) of the best step this one reaches, or None."""
        found = [(a["price"], a, k, v) for k, known in self.known.items() for v, a in known.items() if v <= way.totals[k] and sold(a)]
        return max(found, key=lambda x: x[0], default=None)


def sold(answer):
    return answer["price"] is not None and answer["n"] >= SELLERS


def work(ways, ask, tell=lambda n, what: None, most=ASKS):
    """What a tab is worth: {"rows": [{"way", "price" (Chaos Orbs, None: unknown), "n" (sellers), "why" (the total that brings it), "step", "few" (nobody sells one with that much), "worth",
    "rare" (few, and what is known of it costs no more than any other: its price is unknown), "open" (there was no question left for a step it reaches: it can be worth more)}], the dearest first, "floor": the answer for any of this tier, "floor16", "tier", "lower": how many are of a lower tier, "asked"}. Errors of ask() go through when nothing is
    known yet, else the tab is priced with what it got ("cut": the error)."""
    p, cut = _Plan(ways, ask, tell), None
    floor = p.ask()
    base, high = floor["price"] if sold(floor) else None, None
    try:
        if p.tier < 16 and any(w.tier >= 16 for w in p.ways):
            high = p.ask(tier=16)
        steps = {k: p.steps(k) for k in NAME}
        for k in sorted((k for k in NAME if steps[k]), key=lambda k: list(NAME).index(k)):         # the best one of the tab, for each total
            v = next(iter(steps[k]))
            p.known[k][v] = p.ask(**{k: v})
        while p.asked < most - ALIKE:
            todo = []                                            # one step lower, where the most waystones are for the most money
            for k, known in p.known.items():
                if not known:
                    continue
                low = min(known)
                nxt = next((v for v in steps[k] if v < low), None)
                if nxt is None or sold(known[low]) and base is not None and known[low]["price"] < WORTH * base:
                    continue
                price = known[low]["price"] if sold(known[low]) else max([a["price"] for a in known.values() if sold(a)] + [(base or 1) * 10])
                todo.append((price * (steps[k][nxt] - 0.5 * steps[k][low]), k, nxt))
            if not todo:
                break
            _w, k, v = max(todo)
            p.known[k][v] = p.ask(**{k: v})
        rows = _rows(p, base, high)
        for row in [r for r in rows if r["worth"]]:              # more than one good total: what do others ask for one like it?
            good = {k: w // 5 * 5 for k, w in row["way"].totals.items() if any(sold(a) and v <= w and a["price"] >= WORTH * (base or 0) for v, a in p.known[k].items())}
            if p.asked >= most:
                break
            if len(good) < 2:
                continue
            a = p.ask(**good)
            if sold(a) and a["price"] > row["price"]:
                row.update(price=a["price"], n=a["n"], why=" + ".join(f"{v}% {NAME[k]}" for k, v in good.items()), few=False)
            elif not sold(a):
                row["few"] = True
    except Exception as e:
        cut = e
        rows = _rows(p, base, high)
        if not any(p.known.values()) and high is None:
            raise
    rows.sort(key=lambda r: (not r["worth"], r["price"] is None, -(r["price"] or 0), r["way"].cell))
    return {"rows": rows, "floor": floor, "floor16": high, "tier": p.tier, "lower": len(ways) - len(p.ways), "asked": p.asked, "cut": cut}


def _unasked(known, total, base):
    """Is there a step this total reaches that could be worth more than any other, and nobody asked? The steps are asked from the top down, until one costs no more than any other."""
    step = total // STEP * STEP
    return step >= STEP and (not known or step < min(known) and not (sold(known[min(known)]) and known[min(known)]["price"] < WORTH * base))


def _rows(p, base, high):
    out = []
    for w in p.ways:
        got = p.best(w)
        price, n, why, step = (got[0], got[1]["n"], f"{w.totals[got[2]]}% {NAME[got[2]]}", got[3]) if got else (None, 0, "", 0)
        if high and sold(high) and w.tier >= 16 and high["price"] >= (price or 0):
            price, n, why, step = high["price"], high["n"], "Tier 16", 0
        if base is not None and base >= (price or 0):
            price, n, why, step = base, None, "", 0              # like any other
        beyond = [k for k, known in p.known.items() for v, a in known.items() if v <= w.totals[k] and not sold(a)]       # nobody, or hardly anybody, sells one with that much
        worth = price is not None and base is not None and price >= WORTH * base                            # without a price for any of this tier there is nothing to compare with
        if beyond and not worth:
            price, n, why, step = None, 0, f"{w.totals[beyond[0]]}% {NAME[beyond[0]]}", 0
        out.append({"way": w, "price": price, "n": n, "why": why, "step": step, "few": bool(beyond), "worth": worth, "rare": bool(beyond) and not worth,
                    "open": base is not None and not worth and not beyond and any(_unasked(p.known[k], w.totals[k], base) for k in NAME)})
    return out
