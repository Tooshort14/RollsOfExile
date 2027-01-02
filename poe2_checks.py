"""More ways to get better (no GUI): questions about the player's own character that Path of Building's engine can answer, one card on the Upgrades page.

- level_sources(): one more level for the skill he casts: every place it can come from. Which lines count is tried, not guessed.
- rune_plan(): other runes for what he wears: first what closes a gap in his resistances, then what brings most.
- anoints(): every notable an amulet can be anointed with, by what matters most to him.
- jewels(): every modifier a jewel can roll, one at a time, then the best three together; half_made(): the jewel to look for when a Liquid Emotion adds the third.
- idle(): modifiers and passives that change nothing or next to nothing.
- spirit(): what takes his Spirit and what the next step switches on. sets_note(), points_note(): a skill cast from the wrong weapon set, points not spent.
- infuse(): the odds of a Vaal Infuser. The rule (PoE2 wiki, Infuser, and a player's test with 1,734 of them, both read 31 Dec 2026): a use adds 1% quality, 2% in about one of six on an
  item of level 82, then it corrupts with 5% for each point the item had above 20% before that use.
- random_parts(): what is random on a unique and what each part does for him.
- clash(): two stats that can't be on one item.
- stage_gear(), on_him(): a whole set of the guide on his character.
- mark(), compare(): his numbers over time, for the page with before and after.

ask(what, with): the engine's answer (poe2_engine). Every gain is an estimate by Path of Building's engine. A price is never worked out here: the page looks it up and shows "unknown" when
there is none."""
import random
import re

import poe2_engine as EN
import poe2_pobcraft as PC
import poe2_trade as TR
import poe2_upgrades as UG
from poe2_affixes import template

LEVEL = "to level of all"
JEWELS = ("Ruby", "Emerald", "Sapphire", "Diamond")
CAMPAIGN = 65                       # Path of Building counts all of the campaign's passive points from this level on
JEWEL_SIDES = 2                     # a rare jewel: two prefixes and two suffixes


def plural(n, one, many=""):
    return f"{n:g} {one if n == 1 else many or one + 's'}"


def and_list(words):
    words = list(words)
    return ", ".join(words[:-1]) + (" and " if words[1:] else "") + words[-1] if words else ""


# ---------------------------------------------------------------------------------------------------------------
# what the engine counts
# ---------------------------------------------------------------------------------------------------------------
def parts_note(parts):
    """"Doom Blast 45% and Dark Consequences 55%, added up": where the damage comes from when a skill deals it in more than one way."""
    total = sum(p["dps"] for p in parts or [])
    if not total:
        return ""
    each = and_list(f"{p['name']} {100 * p['dps'] / total:.0f}%" for p in sorted(parts, key=lambda p: -p["dps"]))
    return f"Damage counted: {each}" + (", added up as if all of them hit." if parts[1:] else ".")


def sets_note(sets, label, least=5):
    """A warning when a skill that may be used with more than one weapon set does much less from one of them. "": it doesn't matter."""
    got = [(s["set"], EN.damage(s["now"]), s.get("weapon")) for s in sets or []]
    best = max(got, key=lambda x: x[1], default=None)
    if best is None or not best[1]:
        return ""
    bad = [(n, 100 * (1 - d / best[1])) for n, d, _w in got if 100 * (1 - d / best[1]) >= least]
    if not bad:
        return ""
    n, less = max(bad, key=lambda x: x[1])
    return f"{label} may be used with both weapon sets, and does {less:.0f}% less from set {n}. In the game, open the skill and allow it only with weapon set {best[0]}."


def points_note(p, level):
    """Passive points he hasn't spent, in one sentence. "": none."""
    free, sets, asc = p.get("free") or 0, p.get("sets") or [], p.get("ascendancy") or 0
    some = [f"{plural(free, 'passive point')}"] if free > 0 else []
    more = [n - max(0, free) for n in sets]
    some += [f"{plural(n, 'more point')} that only count{'s' if n == 1 else ''} with weapon set {i}" for i, n in enumerate(more, 1) if n > 0 and any(p.get("used") or [])]
    if not some or free > level or level < CAMPAIGN:                   # a build without a tree isn't somebody who forgot some, and before that level he hasn't got them all yet
        return ""
    return f"You have {and_list(some)} to spend" + (f", and {plural(asc, 'ascendancy point')}" if 0 < asc < 8 else "") + f" (counted with all {p.get('campaign') or 24} points of the campaign)."


# ---------------------------------------------------------------------------------------------------------------
# Spirit
# ---------------------------------------------------------------------------------------------------------------
def gap_words(now, goals=None):
    """"35% Fire Resistance and 4 Strength": what is missing to his resistances and attributes, "" for nothing."""
    out = [UG.need_words(k, n) for k, n in gaps(now, goals).items()]
    out += [UG.need_words(k, UG._up((now.get("Req" + k) or 0) - (now.get(k) or 0))) for k, _n in UG.ATTRIBUTES if (now.get("Req" + k) or 0) - (now.get(k) or 0) > 0.5]
    return and_list(out)


def spirit(s, guide=None):
    """s, guide: the engine's answer "spirit" for him and for the guide. {"total", "free", "used", "on": [(name, Spirit)], "next": [(name, Spirit it takes, how much more he needs)] the
    cheapest first, "short": how much is missing for what he has already}"""
    on = sorted(((x["name"], x["spirit"]) for x in s.get("on") or []), key=lambda x: -x[1])
    has, seen, more = {n for n, _v in on}, set(), []
    for x in (s.get("off") or []) + ((guide or {}).get("on") or []):
        if x["name"] not in has and x["name"] not in seen:
            seen.add(x["name"])
            more.append((x["name"], x["spirit"]))
    free = round(s.get("free") or 0)
    return {"total": round(s.get("total") or 0), "free": free, "used": sum(v for _n, v in on), "on": on, "short": max(0, -free),
            "next": [(n, v, max(0, v - max(0, free))) for n, v in sorted(more, key=lambda x: x[1])]}


def spirit_lines(x):
    """The same in the player's words: [(text, whether it's something to look at)]."""
    out = []
    if x["on"]:
        out.append((f"{x['used']:g} of your {x['total']:g} Spirit is taken: " + ", ".join(f"{n} {v:g}" for n, v in x["on"]) + ".", False))
    elif x["total"]:
        out.append((f"You have {x['total']:g} Spirit, and nothing in this build takes any.", False))
    if x["short"]:
        out.append((f"{plural(x['short'], 'more', 'more')} Spirit is needed for all of that. Until then one of them can't be on.", True))
    for name, takes, more in x["next"][:4]:
        out.append((f"{name} takes {takes:g}: " + ("you have enough for it." if not more else f"{more:g} more Spirit switches it on, less than that changes nothing."), not more))
    return out


def spirit_step(x, before, after):
    """What an item's Spirit is good for. before, after: his free Spirit. "" when nothing takes or gives any."""
    a, b = round(before or 0), round(after or 0)
    if a == b or not x:
        return ""
    can = lambda free: {n for n, v, _m in x["next"] if v <= free}
    if b < 0:
        return ""                                                      # poe2_engine.warnings says that
    if b > a:
        new = [n for n, v, _m in x["next"] if n in can(b) - can(a)]
        if new:
            return f"Enough Spirit for {new[0]}" + (f" (or {' or '.join(new[1:3])})" if new[1:] else "") + "."
        left = [(v - b, n) for n, v, _m in x["next"] if v > b]
        return f"{b - a} more Spirit, but {min(left)[1]} needs {min(left)[0]:g} on top of that." if left else ""
    lost = can(a) - can(b)
    return f"No longer enough Spirit for {and_list(sorted(lost))}." if lost else ""


# ---------------------------------------------------------------------------------------------------------------
# one more level
# ---------------------------------------------------------------------------------------------------------------
def _levels(line):
    """(how many levels, "+# to level of all spell skills") of a line, or None."""
    t = template(line)
    return (TR.line_value(line) or 0, t) if LEVEL in t else None


NEEDS = re.compile(r"\b(?:if|while|when|whenever|during|after|per|for each|for every|against|recently)\b.*", re.I)


def needs_what(line):
    """What a modifier needs before it does anything, from its own words: "if you've dealt a Critical Hit Recently". "" when it doesn't say."""
    m = NEEDS.search(" ".join(line.split()))
    return m[0].rstrip(".") if m else ""


def not_counted(line, off):
    """"needs ... " for a modifier that does nothing in the engine because something is off there. off: the engine says so. "": then it's a plain modifier that brings nothing."""
    what = needs_what(line)
    return f"needs \"{what}\"" if off and what else "needs something that is off in your Path of Building file" if off else ""


def _write(t, n):
    """"+# to level of all fire spell skills" with 2: "+2 to Level of all Fire Spell Skills", the way the game writes it."""
    head, tail = t.replace("#", f"{n:g}", 1).split(LEVEL)
    return f"{head}to Level of all{re.sub(r'[a-z]+', lambda m: m[0].capitalize() if m[0] not in ('of', 'and', 'with') else m[0], tail)}"


def crafted_levels(essences, cls):
    """[(currency, "+1 to Level of all Spell Skills", the groups it is in, its whole text)] that an essence or alloy puts on this kind of item."""
    out = []
    for name, e in (essences or {}).items():
        for _side, _id, _family, _lvl, groups, text, *_ in (e.get("classes") or {}).get(cls) or []:
            m = re.search(r"\+\d+ to Level of all [A-Z][A-Za-z ]*Skills", text)
            if m:
                out.append((name, m[0], frozenset(groups), re.sub(r"(?<=[a-z])(?=\+)", ", ", text.replace("\u2014", "-"))))
    return out


def level_sources(ask, worn, pool, names, level, corrupted=lambda cls, base: [], tell=lambda text: None, essences=None):
    """Every place one more level of the skill he casts can come from. worn: {place: {"base", "lines", "own", "name"}} ("slots" of the engine), pool: {class: {base: mods}}, corrupted: (class,
    base) -> the enchantments a Vaal Orb can add. essences: poe2_guide.load_essences(), alloys are in it. {"left": how many more levels count at all (None: unknown), "level", "gem", "one": (damage, survivability) for one more level, "rows": [{"kind": "item" | "corrupted" | "rune" | "quality" | "gem",
    "slot", "what", "has", "more", "damage", "survivability", "line", "cls", "price": the name to look a price up for}], "counts": the lines that count}. rows None: nothing raises it."""
    of, ilvl = {b: c for c, bs in pool.items() for b in bs}, UG.item_level(level)
    places = [s for s in UG.SLOTS if (worn.get(s) or {}).get("base") in of]
    found, known = {}, {}                                              # place -> {base: [(levels, line, side, groups)]}

    def of_base(cls, base):
        if (cls, base) not in known:
            some = known[cls, base] = []
            for fam in PC.families(pool[cls][base], names):
                for tier in UG.tiers_for(fam, ilvl)[:1]:
                    text = names[fam.tiers[tier - 1][0]][1]
                    for part in text.split(" / "):                     # one with Mana as well says it in its second line
                        got = _levels(EN.middle(part))
                        if got:
                            some.append((max(UG.rolls(part)) or got[0], got[1], fam.side, fam.groups))
        return known[cls, base]
    for slot in places:                                                # another wand can have levels that his kind of wand can't
        cls, base = of[worn[slot]["base"]], worn[slot]["base"]
        some = {b: of_base(cls, b) for b in ([base] + [b for b in pool[cls] if b != base] if slot.startswith("Weapon") else [base])}
        if any(some.values()):
            found[slot] = some
    sockets = {x["slot"]: x for x in ask("sockets", {})["items"]}
    runes = [(slot, r["name"], *got, r.get("limit")) for slot, x in sockets.items() for r in x["can"] for l in r["lines"] for got in [_levels(l)] if got and r["level"] <= level]
    enchants = [(slot, *got) for slot in places for l in corrupted(of[worn[slot]["base"]], worn[slot]["base"]) for got in [_levels(l)] if got]
    made = [(slot, name, *got, groups, text) for slot in places if not worn[slot].get("corrupted") and worn[slot].get("rarity") not in ("UNIQUE", "RELIC") for name, line, groups, text in crafted_levels(essences, of[worn[slot]["base"]]) for got in [_levels(line)] if got]
    kinds = sorted({t for _s, _n, _l, t, *_ in made} | {t for some in found.values() for x in some.values() for _n, t, *_ in x} | {t for *_x, t, _limit in runes} | {t for *_x, t in enchants} | {_levels(l)[1] for w in worn.values() for l in w.get("lines") or [] if _levels(l)})
    out = {"level": None, "gem": None, "left": None, "one": (None, None), "rows": [], "counts": []}
    if not places or not kinds:
        return out
    tell("Trying which levels count for your skill...")
    write = _write
    r = ask("plus", {"slot": places[0], "lines": [write(t, 1) for t in kinds]})
    now, start = r["now"], r.get("level")
    about = ask("level", {}) or {}
    out.update(level=start, gem=about.get("gem"), left=about.get("left"))
    if out["left"] == 0:                                               # as high as it goes: what would raise it can't be tried any more
        return out
    counts = [t for t, x in zip(kinds, r["each"]) if (x.get("level") or 0) > (start or 0)]
    if not counts:
        return out
    out["counts"] = counts
    has = lambda lines: sum(n for l in lines or [] for n, t in [_levels(l) or (0, "")] if t in counts)
    rows = []
    for slot, bases in found.items():
        top = None
        for base, some in bases.items():
            best, taken, lines = 0, set(), []
            for n, t, _side, groups in sorted((x for x in some if x[1] in counts), key=lambda x: -x[0]):
                if not taken & set(groups):                            # two that share a group can't be on one item
                    best, taken = best + n, taken | set(groups)
                    lines.append(write(t, n))
            if best and (top is None or best > top[0]):
                top = [best, lines, base, []]
            if best and best == top[0] and len(lines) == 1 == len(top[1]) and lines[0] not in top[3]:
                top[3].append(lines[0])                                # as much on another base, of another element
        mine = has(worn[slot].get("lines"))
        if top and top[0] > mine:
            rows.append({"kind": "item", "slot": slot, "what": merged(top[3]) if top[3][1:] else " and ".join(top[1]), "lines": top[3] or top[1], "either": bool(top[3][1:]), "has": mine, "more": top[0] - mine, "cls": of[worn[slot]["base"]],
                         "other": worn[slot]["base"] if top[2] != worn[slot]["base"] else ""})
    for slot, name, n, t, groups, text in made:                        # an essence or alloy: one on an item, and never beside a modifier of its own group
        lines = [l for l in worn[slot].get("lines") or [] if _levels(l)]
        mine, own = has(lines), {g for _n, l, _s, gs in of_base(of[worn[slot]["base"]], worn[slot]["base"]) for g in gs if any(_levels(x)[1] == l for x in lines)}
        more = n if not (own | ({"IncreaseSocketedGemLevel"} if lines else set())) & groups else n - mine
        if t in counts and more > 0 and not any(_levels(l) == (n, t) for l in lines):
            rows.append({"kind": "crafted", "slot": slot, "what": f"{write(t, n)}, with a {name}", "lines": [], "has": mine, "more": more, "price": name, "text": text})
    for slot in places:
        some = sorted({(n, t) for s, n, t in enchants if s == slot and t in counts}, reverse=True)
        some = [write(t, n) for n, t in some if n == some[0][0]]
        if some:
            rows.append({"kind": "corrupted", "slot": slot, "what": merged(some), "lines": some, "has": 0, "more": TR.line_value(some[0]), "cls": of[worn[slot]["base"]]})
    inside = [x for s in sockets.values() for x in s["runes"]]
    gives = {(slot, name): n for slot, name, n, t, _limit in runes if t in counts}
    for slot, name, n, t, limit in runes:                              # it takes the place of the rune that gives least: one with a level of its own is lost for it
        old = [x for x in sockets[slot]["runes"] if x != name]
        more = n - min((gives.get((slot, x), 0) for x in old), default=n)
        if t in counts and more > 0 and not (limit and inside.count(name) >= limit):
            rows.append({"kind": "rune", "slot": slot, "what": f"{name}: {write(t, n)}", "lines": [], "has": n - more, "more": more, "price": name, "free": "None" in old})
    for slot in [s for s in ("Amulet", "Ring 1", "Ring 2") if has((worn.get(s) or {}).get("lines"))]:
        q = ask("quality", {"slot": slot})
        for step in (q.get("steps") or [])[:3]:
            if not q.get("corrupted") and step["quality"] <= 30 and EN.damage(step["new"]) > EN.damage(q["now"]):
                rows.append({"kind": "quality", "slot": slot, "what": f"{step['catalyst']}: +{step['from']:g} becomes +{step['to']:g} at {step['quality']}% quality", "lines": [], "has": 0, "more": step["to"] - step["from"],
                             "quality": step["quality"], "now_quality": q.get("quality") or 0, "price": step["catalyst"]})
                break
    can = about.get("can") or 0                                         # what his character can use now: a higher gem would lie in the stash
    if out["gem"] and out["gem"] < can:
        rows.append({"kind": "gem", "slot": "", "what": f"Your gem is level {out['gem']}: raise it to {can}", "lines": [], "has": out["gem"], "more": can - out["gem"], "price": f"Uncut Skill Gem (Level {can})", "later": about.get("later")})
    steps = sorted({row["more"] for row in rows} | {1})
    tell("Working out what the levels bring...")
    got = ask("plus", {"slot": places[0], "lines": [write(counts[0], n) for n in steps]})["each"]
    gain = {n: EN.verdict(now, x["new"]) for n, x in zip(steps, got)}
    out["one"] = gain[1]
    left = out["left"]                                                 # the engine stops there by itself; the page says how many of them count
    out["rows"] = sorted((dict(row, damage=gain[row["more"]][0], survivability=gain[row["more"]][1], counts=row["more"] if left is None else min(row["more"], left)) for row in rows), key=lambda x: (-(x["more"]), x["kind"], x["slot"]))
    return out


def line_search(cls, lines, index, level, needs=None, least=None, unique="", either=False, base="", corrupted=False):
    """The trade site's question for items of this class with these lines (at least so much of each), cheapest first, and with what the build needs from the place. None: the site doesn't
    have one of them. least: {line: the lowest number}. either: one of the lines is enough. base: only this one (a Sapphire). corrupted: the lines are what a Vaal Orb puts on, a stat of its own there."""
    local, some = TR.own_lines(cls), []
    for line in lines:
        kinds = ("enchant", "explicit") if corrupted else ("explicit", "enchant")
        ids = next((got for k in kinds for got in [[i for i in index.find_all(line, k, local) if i.startswith(k + ".")]] if got), [])
        if not ids:
            if either:
                continue
            return None
        v = (least or {}).get(line, TR.line_value(line))
        some.append([{"id": i, "disabled": False, **({"value": {"min": UG._least(v)}} if v else {})} for i in ids[:2]])          # some stats are there twice with the same words
    if not some:
        return None
    some = [[f for x in some for f in x]] if either else some
    one = [x[0] for x in some if len(x) == 1]
    stats = ([{"type": "and", "filters": one}] if one else []) + [{"type": "count", "value": {"min": 1}, "filters": x} for x in some if len(x) > 1]
    stats += UG._need_groups(needs or {}, index, (), local, lean=0) if needs else []
    kind = dict(UG.CATEGORY, Jewels="jewel").get(cls)
    if kind is None and not unique:
        return None
    filters = {"type_filters": {"filters": {"category": {"option": kind}, "rarity": {"option": "unique" if unique else "nonunique"}}}, "req_filters": {"filters": {"lvl": {"max": int(level)}}}}
    q = {"status": {"option": TR.MARKET_STATUS}, "filters": filters, "stats": stats}
    if base:
        q["type"] = base
    if unique:
        q["name"] = unique
        filters.pop("req_filters")
        filters["type_filters"]["filters"].pop("category")
    return {"query": q, "sort": {"price": "asc"}}


def infuse(goal, start=20, two=1 / 6):
    """(chance to reach this quality before the item is corrupted, uses for one try on average). See the top of the file."""
    if goal <= start:
        return 1.0, 0.0
    reach, uses, at = 0.0, 0.0, {start: 1.0}                           # at: quality -> chance to be there and not corrupted
    while at:
        q = min(at)
        p = at.pop(q)
        uses += p
        safe = 1 - min(1.0, 0.05 * max(0, q - 20))
        for more, chance in ((1, 1 - two), (2, two)):
            if q + more >= goal:
                reach += p * chance
            elif safe > 0:
                at[q + more] = at.get(q + more, 0.0) + p * chance * safe
    return reach, uses


def infuse_all(goal, start=20, two=1 / 6, plays=20000):
    """Until it worked, with a new item after every one that got corrupted too early: (infusers on average, items on average, infusers and items that are enough in 9 of 10 cases). Played, always
    with the same dice."""
    chance, uses = infuse(goal, start, two)
    if goal <= start or chance <= 0.001:
        return None
    dice, used, items = random.Random(7), [], []
    for _ in range(plays):
        n, k = 0, 0
        while True:
            q, k, there = start, k + 1, False
            while not there:
                was, n = q, n + 1
                q += 2 if dice.random() < two else 1
                there = q >= goal
                if not there and dice.random() < 0.05 * max(0, was - 20):
                    break
            if there:
                break
        used.append(n)
        items.append(k)
    at = int(0.9 * plays)
    return uses / chance, 1 / chance, sorted(used)[at], sorted(items)[at]


def merged(lines):
    """"+1 to Level of all Cold, Fire or Lightning Spell Skills": several lines that only differ in one word, any of which will do."""
    got = [re.fullmatch(r"(.* of all )(\w+)( Spell Skills)", l) for l in lines]
    if len(lines) > 1 and all(got) and len({(m[1], m[3]) for m in got}) == 1:
        some = sorted(m[2] for m in got)
        return f"{got[0][1]}{', '.join(some[:-1])} or {some[-1]}{got[0][3]}"
    return " or ".join(lines)


# ---------------------------------------------------------------------------------------------------------------
# runes
# ---------------------------------------------------------------------------------------------------------------
def gaps(now, goals=None):
    """{resistance: how much is missing} up to the build's own maximum, or his goal. Chaos only when he has a goal for it."""
    goals, out = goals or {}, {}
    for k in UG.RESISTANCES:
        aim = goals.get(k)
        if aim is None and k == "Chaos":
            continue
        miss = (EN.highest(now, k) if aim is None else aim) + (0 if k == "Chaos" else goals.get("spare") or 0) - (now.get(k + "ResistTotal") or 0)
        if miss > 0.5:
            out[k] = UG._up(miss)
    return out


def rune_plan(ask, now, goals=None, weight="both", level=100, tell=lambda text: None, cost=lambda name: None):
    """Other runes for what he wears. {"items": the engine's sockets, "gaps": what is missing now, "close": [swap] that together close them, "left": what is still missing then, "after": the
    numbers with those, "best": [swap] that bring most, one at a time}. A swap: {"slot", "name": the item, "at": which socket, "old", "new", "lines", "damage", "survivability", "score",
    "bad": what gets worse}. cost(name): a rune's price or None; of two that close the same gap the cheaper one is taken."""
    items, value, swaps = ask("sockets", {})["items"], UG.valuer(now, goals, weight), []
    worn = [r for x in items for r in x["runes"] if r != "None"]
    miss = gaps(now, goals)
    for done, x in enumerate(items, 1):
        tell(f"Trying every rune in your {x['slot'].lower()}: {done} of {len(items)}...")
        sets, what = [], []
        for at, old in enumerate(x["runes"]):
            if old in x["runes"][:at]:
                continue                                               # two of the same: it doesn't matter which one goes
            for r in x["can"]:
                if r["name"] != old and r["level"] <= level and not (r.get("limit") and worn.count(r["name"]) >= r["limit"]):
                    sets.append([r["name"] if i == at else o for i, o in enumerate(x["runes"])])
                    what.append({"slot": x["slot"], "name": x["name"], "at": at, "old": old, "new": r["name"], "lines": r["lines"], "limit": r.get("limit")})
        for i in range(0, len(sets), 40):
            for w, new in zip(what[i:], ask("runes", {"slot": x["slot"], "sets": sets[i:i + 40]})["each"]):
                d, s = EN.verdict(now, new)
                gives = {k: (new.get(k + "ResistTotal") or 0) - (now.get(k + "ResistTotal") or 0) for k in UG.RESISTANCES}
                swaps.append(dict(w, damage=d, survivability=s, score=value(new) - value(now), gives=gives, bad=EN.warnings(now, new, goals)))
    # the gaps first: always the swap that takes the most out of them, one for each socket, and none that opens another gap
    close, left, taken, spare = [], dict(miss), set(), {k: (now.get(k + "ResistTotal") or 0) - EN.highest(now, k) for k in UG.RESISTANCES}
    while left:
        def closes(w):
            return sum(min(n, max(0, w["gives"][k])) for k, n in left.items()) - sum(max(0, -w["gives"][k] - max(0, spare[k])) for k in UG.RESISTANCES if k not in left and k != "Chaos")
        some = [w for w in swaps if (w["slot"], w["at"]) not in taken and closes(w) > 0 and not (w["limit"] and sum(c["new"] == w["new"] for c in close) >= w["limit"])]
        if not some:
            break
        most = max(closes(w) for w in some)
        price = lambda w: cost(w["new"]) if cost(w["new"]) is not None else 1e9
        best = min((w for w in some if closes(w) >= most - 0.5), key=lambda w: (price(w), -w["score"]))
        close.append(best)
        # the next free socket with the same rune in it is a place of its own
        taken.add((best["slot"], best["at"]))
        x = next(i for i in items if i["slot"] == best["slot"])
        for at, old in enumerate(x["runes"]):
            if at > best["at"] and old == best["old"] and (best["slot"], at) not in taken and not any(w["slot"] == best["slot"] and w["at"] == at for w in swaps):
                swaps += [dict(w, at=at) for w in swaps if w["slot"] == best["slot"] and w["at"] == best["at"]]
                break
        spare = {k: spare[k] + best["gives"][k] for k in spare}
        left = {k: n - best["gives"][k] for k, n in left.items() if n - best["gives"][k] > 0.5}
    after = None
    if close:                                                          # all of them at once, by the engine: together they can do more or less than one by one
        on = {}
        for x in items:
            runes = list(x["runes"])
            for w in close:
                if w["slot"] == x["slot"]:
                    runes[w["at"]] = w["new"]
            if runes != x["runes"]:
                on[x["slot"]] = ask("runes", {"slot": x["slot"], "sets": [runes], "raw": True})["raw"]
        after = ask("try", {"slot": close[0]["slot"], "items": [], "worn": on})["now"]
        left = gaps(after, goals)
    best, seen = [], {}
    for w in sorted(swaps, key=lambda w: -w["score"]):
        if w["score"] < UG.LEAST or len(best) >= 6:
            break
        if not w["bad"] and seen.get(w["slot"], 0) < 2 and not any(b["slot"] == w["slot"] and b["new"] == w["new"] for b in best):
            seen[w["slot"]] = seen.get(w["slot"], 0) + 1
            best.append(w)
    return {"items": items, "gaps": miss, "close": close, "left": left, "after": after, "best": best}


# ---------------------------------------------------------------------------------------------------------------
# anoints
# ---------------------------------------------------------------------------------------------------------------
def anoints(ask, goals=None, weight="both", tell=lambda text: None, step=60):
    """{"now", "mine": his own one or None, "each": [{"name", "lines", "emotions", "damage", "survivability", "score"}] the best first, against his amulet without any, "of": how many were
    tried, "corrupted", "none": he wears no amulet}"""
    out, at, first = [], 1, None
    while True:
        r = ask("anoints", {"from": at, "n": step})
        if r.get("none"):
            return {"none": True, "each": [], "mine": None, "of": 0, "corrupted": False}
        first = first or r
        out += r["each"]
        at += step
        tell(f"Trying every anoint: {min(at - 1, r['of'])} of {r['of']}...")
        if at > r["of"] or not r["each"]:
            break
    base, value, rows = first["without"], UG.valuer(first["without"], goals, weight), []
    for x in out:
        if x.get("new"):
            d, s = EN.verdict(base, x["new"])
            rows.append({"name": x["name"], "lines": x["lines"], "emotions": x["emotions"], "damage": d, "survivability": s, "score": value(x["new"]) - value(base), "mine": bool(x.get("mine"))})
    rows.sort(key=lambda x: -x["score"])
    mine = next((x for x in rows if x["mine"]), None)
    if mine is None and first.get("has"):                              # one that can't be made any more, or one that a Vaal Orb put there
        d, v = EN.verdict(base, first["now"])
        mine = {"name": re.sub(r"^Allocates ", "", first["has"]), "lines": [], "emotions": [], "damage": d, "survivability": v, "score": value(first["now"]) - value(base), "mine": True}
    return {"now": first["now"], "none": False, "each": rows, "mine": mine, "of": first["of"], "corrupted": bool(first.get("corrupted")), "has": first.get("has") or ""}


def emotion_name(short, known):
    """"Paranoia" -> "Liquid Paranoia": the currency with that name among the known ones (never the Ancient ones, those are for Time-Lost Jewels)."""
    return next((n for n in known if n.split(" ")[-1] == short and not n.startswith("Ancient")), f"Liquid {short}")


# ---------------------------------------------------------------------------------------------------------------
# jewels
# ---------------------------------------------------------------------------------------------------------------
def jewels(ask, slot, pool, names, goals=None, weight="both", tell=lambda text: None):
    """Every modifier a jewel can roll, tried one at a time in this socket. pool: {jewel: mods}. {"empty": the numbers with a bare jewel, "each": [{"base", "stats": [{"side", "name", "text",
    "line", "low", "group", "damage", "survivability", "score"}] the best first, "three": the best three together (at most two of a side), "damage", "survivability": those three}]} with the
    best jewel first."""
    out, empty = [], None
    bases = [b for b in JEWELS if b in pool]
    for i, base in enumerate(bases, 1):
        tell(f"Trying every modifier of a {base}: {i} of {len(bases)}...")
        stats = UG.stats_for(pool[base], names, 82, 1)
        r = ask("rolls", {"slot": slot, "base": base, "with": [], "lines": [s.lines for s in stats]})
        if not r["now"]:
            continue
        empty = empty or r["now"]
        value = UG.valuer(r["now"], goals, weight)
        rows = []
        for s, new in zip(stats, r["each"]):
            if new:
                d, v = EN.verdict(r["now"], new)
                rows.append({"side": s.side, "name": s.name, "text": s.text, "line": s.lines, "low": s.low, "group": sorted(s.fam.groups), "damage": d, "survivability": v, "score": value(new) - value(r["now"])})
        rows.sort(key=lambda x: -x["score"])
        three = pick_three(rows)
        one = {"base": base, "stats": [x for x in rows if x["score"] >= UG.LEAST / 4], "three": three, "damage": None, "survivability": None, "score": 0.0}
        if three:
            all_ = ask("rolls", {"slot": slot, "base": base, "with": [l for x in three for l in x["line"].split("\n")], "lines": []})["now"]
            if all_:
                one["damage"], one["survivability"] = EN.verdict(r["now"], all_)
                one["score"] = value(all_) - value(r["now"])
        out.append(one)
    return {"empty": empty, "each": sorted(out, key=lambda x: -x["score"])}


def pick_three(rows, most=3):
    """The best ones that fit on one jewel: never two of one group, no more than two of a side."""
    out, sides, groups = [], {}, set()
    for x in rows:
        if x["score"] < UG.LEAST / 4 or len(out) == most:
            break
        if sides.get(x["side"], 0) < JEWEL_SIDES and not groups & set(x["group"]):
            out.append(x)
            sides[x["side"]] = sides.get(x["side"], 0) + 1
            groups |= set(x["group"])
    return out


def half_made(jewel, emotions):
    """The cheap way to a jewel's best three: one with two good modifiers of one side and any two of the other, then the Liquid Emotion that adds a third. It has to take one out for that, and
    with both sides full only one of its own side can go. (Seen in the game on 31 Dec 2026: five of five kept both prefixes.) {"look": the two to look for, "side", "emotion", "adds",
    "score"} or None. emotions: the engine's "emotions"."""
    best = None
    rank = {template(x["text"].split(" / ")[0]): x for x in jewel["stats"]}
    for e in emotions:
        gets = rank.get(template(EN.middle(e["line"]).split("\n")[0])) or rank.get(template(e["line"].split("\n")[0]))
        if e["base"] != jewel["base"] or gets is None or gets["score"] < UG.LEAST / 2:
            continue
        other = [x for x in jewel["stats"] if x["side"] != e["side"]]
        pair = pick_three(other, JEWEL_SIDES)
        if len(pair) < JEWEL_SIDES:
            continue
        score = gets["score"] + sum(x["score"] for x in pair)
        if best is None or score > best["score"]:
            best = {"look": pair, "side": e["side"], "emotion": e["name"], "adds": gets, "score": score}
    return best


# ---------------------------------------------------------------------------------------------------------------
# what does nothing
# ---------------------------------------------------------------------------------------------------------------
def passive_names(names, plain, first_plain=False):
    """"Staggering Wounds, Bleeding Damage and 5 attribute passives": a group of passives that hang on one. plain: how many of them only give an attribute."""
    some = [n for n in dict.fromkeys(names) if n not in ("Attribute", "Strength", "Dexterity", "Intelligence")]
    more = len(some) - 4
    return and_list(some[:4] + ([f"{more} more"] if more > 0 else []) + ([plural(plain, "attribute passive")] if plain else []))


def unseen(p):
    """A passive that moves no number at all, though Path of Building reads it: faster curses, for one. That isn't "does nothing"."""
    return not p["moves"] and not p["odd"] and abs(p["damage"] or 0) < 0.05 and abs(p["survivability"] or 0) < 0.05


def idle(ask, slots, now, weight="both", goals=None, tell=lambda text: None, small=0.5):
    """What he could give away. {"mods": [{"slot", "name", "line", "why": "extra" | "needs" (something that is off in the build) | "other" | "none", "moves": [names], "needs"}] modifiers that change neither damage nor survivability,
    "passives": [{"name", "with", "points", "damage", "survivability", "odd": Path of Building can't read a line of it, "moves"}] groups of passives whose loss costs less than `small` percent a
    point, the least first, none of them twice, "other": (the weapon set that isn't in use, how many passives only count with it): those aren't judged, and neither is what they hang on}"""
    out = {"mods": [], "passives": [], "waiting": [], "other": (0, 0)}
    for i, slot in enumerate(slots, 1):
        tell(f"Taking out one modifier after the other: {slot}, {i} of {len(slots)}...")
        r = ask("lines", {"slot": slot})
        for l in r.get("lines") or []:
            d, s = EN.verdict(l["new"], r["now"])
            if l["extra"] or abs(d or 0) < 0.05 and abs(s or 0) < 0.05:
                moves, line = EN.elsewhere(l["new"], r["now"]), " ".join(l["line"].split())
                needs = "" if l["extra"] or moves else not_counted(line, l.get("off"))
                out["mods"].append({"slot": slot, "name": r["name"], "line": line, "why": "extra" if l["extra"] else "other" if moves else "needs" if needs else "none", "moves": moves, "needs": needs})
    tell("Taking out one passive after the other...")
    r = ask("passives", {})
    value = UG.valuer(r["now"], goals, weight)
    if r.get("others"):
        out["other"] = (1 if r.get("set") == 2 else 2, int(r["others"]))
    rows = []
    for p in r["each"]:
        if p.get("other") or p.get("ascendancy") or p["type"] == "Socket" or p["attribute"] and p["points"] == 1:
            continue
        loss = value(r["now"]) - value(p["new"])
        if p.get("off"):                                               # part of it is switched off there: what it brings is unknown, never "nothing"
            if 100 * loss / p["points"] < small:
                out["waiting"].append({"title": passive_names([p["name"]] + p["with"], p.get("plain") or 0, p["attribute"]), "points": p["points"], "lines": list(dict.fromkeys(p["off"])), "ids": p["ids"]})
            continue
        if 100 * loss / p["points"] < small and not EN.warnings(r["now"], p["new"], goals):
            d, s = EN.verdict(r["now"], p["new"])
            rows.append({"name": p["name"], "title": passive_names([p["name"]] + p["with"], p.get("plain") or 0, p["attribute"]), "all": list(dict.fromkeys(p.get("all") or p["lines"])), "with": p["with"], "points": p["points"], "damage": d, "survivability": s, "odd": bool(p.get("odd")), "moves": EN.elsewhere(r["now"], p["new"]),
                         "loss": loss, "ids": p["ids"], "set": p.get("set") or 0, "lines": p["lines"]})
    taken = set()
    for p in sorted(rows, key=lambda p: (round(100 * p["loss"] / p["points"], 2), -p["points"])):
        if not taken & set(p["ids"]):
            taken |= set(p["ids"])
            out["passives"].append(p)
    seen, few = set(), []
    for p in sorted(out["waiting"], key=lambda p: p["points"]):        # the smallest group that has the line
        if set(p["lines"]) - seen:
            few.append(p)
            seen |= set(p["lines"])
    out["waiting"] = few
    return out


# ---------------------------------------------------------------------------------------------------------------
# uniques, and stats that can't be on one item
# ---------------------------------------------------------------------------------------------------------------
def random_parts(ask, name, slot, now, base="", corrupted=()):
    """What is random on a unique. corrupted: the enchantments a Vaal Orb can add. {"rows": [{"line": with its range, "kind": "roll" | "corrupted", "damage", "survivability": from the lowest to
    the highest roll, or with that enchantment, "high"}], "low": the numbers with the lowest rolls, "raw"} or None: Path of Building doesn't know it."""
    r = ask("unique", {"name": name, "slot": slot, "base": base, "add": [EN.middle(l) for l in corrupted]})
    if r.get("unknown"):
        return None
    rows = []
    for x in r.get("random") or []:
        d, s = EN.verdict(r["low"], x["new"])
        rows.append({"line": x["line"], "kind": "roll", "damage": d, "survivability": s, "high": x["high"], "moves": EN.elsewhere(r["low"], x["new"])})
    for line, new in zip(corrupted, r.get("corruptions") or []):
        d, s = EN.verdict(r["low"], new)
        rows.append({"line": line, "kind": "corrupted", "damage": d, "survivability": s, "high": EN.middle(line), "moves": EN.elsewhere(r["low"], new)})
    size = lambda x: abs(x["damage"] or 0) + abs(x["survivability"] or 0)
    return {"rows": sorted(rows, key=lambda x: (x["kind"] == "corrupted", -size(x))), "low": r.get("low"), "raw": r["raw"], "versions": r.get("variants") or []}


def clash(lines, one, names):
    """[(a, b)]: two of these lines that never come on one item of this kind, because they are in one modifier group. one: the base's mods (the pool)."""
    fams = [(l, f) for l in lines for f in PC.families(one, names) if template(l) in f.temps]
    out = []
    for i, (a, f) in enumerate(fams):
        for b, g in fams[i + 1:]:
            if a != b and f is not g and set(f.groups) & set(g.groups) and (a, b) not in out:
                out.append((a, b))
    return out


# ---------------------------------------------------------------------------------------------------------------
# whole sets, and before and after
# ---------------------------------------------------------------------------------------------------------------
def stage_gear(ask, items):
    """{place: Path of Building's text} of a guide's stage. items: poe2_pobcraft.PobItem. A build file only has a unique's name: Path of Building's own unique then, with its lowest rolls.
    And the ones nobody knows: ({...}, [names])."""
    out, odd = {}, []
    for it in items:
        if it.slot not in UG.SLOTS:
            continue
        text = it.raw
        if it.rarity == "unique" and getattr(it, "short", False):
            r = ask("unique", {"name": it.name})
            text = None if r.get("unknown") else r["raw"]
        if text:
            out[it.slot] = text
        else:
            odd.append(it.name)
    return out, odd


def on_him(ask, gear, now, goals=None):
    """A whole set on his character instead of what he wears. {"damage", "survivability", "now", "bad": what would be missing}"""
    slot = next(iter(gear), "Boots")
    new = ask("try", {"slot": slot, "items": [], "worn": gear})["now"]
    d, s = EN.verdict(now, new)
    return {"damage": d, "survivability": s, "now": new, "bad": EN.warnings(now, new, goals)}


def set_note(title, r):
    """"Mid: a third less damage than yours, survivability +12%"."""
    d, s = r["damage"], r["survivability"]
    say = lambda p, what: f"{what} unknown" if p is None else f"the same {what}" if abs(p) < 0.5 else f"{abs(p):.0f}% {'more' if p > 0 else 'less'} {what}"
    return f"{title}: {say(d, 'damage')} and {say(s, 'survivability')} than what you wear"


SHOWN = (("damage", "Damage"), ("TotalEHP", "Survivability"), ("Life", "Life"), ("EnergyShield", "Energy shield"), ("Mana", "Mana"), ("Spirit", "Spirit"), ("FireResistTotal", "Fire resistance"),
         ("ColdResistTotal", "Cold resistance"), ("LightningResistTotal", "Lightning resistance"), ("ChaosResistTotal", "Chaos resistance"), ("LifeCost", "Life a cast costs"), ("ManaCost", "Mana a cast costs"))


def snapshot(now, level, when, key, spent=None):
    """His numbers for the comparison, small enough for the settings."""
    got = {k: round(EN.damage(now) if k == "damage" else now.get(k) or 0, 1) for k, _n in SHOWN}
    return {"when": int(when), "level": level, "key": key, "n": got, **({"spent": round(spent, 2)} if spent else {})}


def mark(log, snap, day=lambda t: int(t // 86400), most=40):
    """The log with this look at his numbers: the first of a day stays, the last one of it follows it. Another skill or guide has a log of its own (key)."""
    mine, rest = [x for x in log if isinstance(x, dict) and x.get("key") == snap["key"]], [x for x in log if isinstance(x, dict) and x.get("key") != snap["key"]]
    if mine and mine[-1]["n"] == snap["n"]:
        return rest + mine
    if len(mine) > 1 and day(mine[-1]["when"]) == day(snap["when"]) == day(mine[-2]["when"]) and not mine[-1].get("kept"):
        mine = mine[:-1]
    return (rest + mine + [snap])[-most:]


def compare(columns):
    """columns: [(title, numbers as in snapshot()["n"])] -> [(name, [text for each column], [percent against the first column or None])], without rows that are 0 everywhere."""
    out = []
    for k, name in SHOWN:
        got = [c.get(k) for _t, c in columns]
        if not any(got):
            continue
        unit = "%" if k.endswith("ResistTotal") else ""
        text = ["unknown" if v is None else f"{v / 1000:,.0f}k" if v >= 100_000 else f"{v:,.0f}{unit}" for v in got]
        first = got[0]
        out.append((name, text, [None if unit or v is None or not first or i == 0 else EN.change(v, first) for i, v in enumerate(got)]))
    return out
