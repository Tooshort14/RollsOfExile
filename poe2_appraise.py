"""
Appraise (no GUI): is an item you found worth crafting on?

1. hint(): instant and offline. The built-in lists (WANTED, below) name the stats players pay for on each item type;
   an item with two top-tier (T1-T2) stats from its list and room to add more is "worth a look".
2. The market (on the player's click only): the dearest rares of the same base that have the item's wanted stats.
   extra_counts() counts which other listed stats most of them carry; finishes() turns the commonest ones that still
   fit into targets (keep your stats, add those at T2 or better).
3. verdict(): Worth crafting (it sells for more than even an unlucky craft costs, 9 in 10 cost less), A gamble (more
   than the average cost only), Not worth it, or Unknown (too few sellers, or a cost or price we don't know).

The lists are the owner's rules of thumb plus exceptions (2026-12-20): defences that match the base, life,
resistances; boots need movement speed; caster weapons want spell levels and spell damage; attack weapons want
physical damage, added damage, attack speed and crit. UPDATE THEM EVERY LEAGUE (claude/project-notes.md: "Rebuild").
Every number is an estimate.
"""
import re
from collections import Counter

from poe2_affixes import template

WANTED_REV = "1.0 Conquerors of Wraeclast (2026-12-20)"
TOP = 2                       # "top tier" = T1 or T2
MIN_LISTINGS = 5              # fewer dearest rares than this: the market can't say what sells
MIN_SHARE = 0.25              # an extra stat must be on at least a quarter of them
MIN_SELLERS = 3               # same rule as the Build crafter: fewer sellers isn't a market price

_DEF = (r"(Armour|Evasion Rating|Energy Shield|Armour and Evasion|Armour and Energy Shield|Evasion and Energy Shield|"
        r"Armour, Evasion and Energy Shield)")
LIFE = ("life", r"to maximum Life( /|$)")
RES = ("resistance", r"^\+#% to (Fire|Cold|Lightning|Chaos) Resistance$|to all Elemental Resistances$")
ARMOUR_PIECE = [("% defences", r"^#% increased " + _DEF + r"( /|$)"),
                ("flat defences", r"^\+# to (Armour|Evasion Rating|maximum Energy Shield)( /|$)"), LIFE, RES]
ATTACK = [("% physical damage", r"increased Physical Damage"),
          ("added damage", r"^Adds # to # (Physical|Fire|Cold|Lightning) Damage$"),
          ("attack speed", r"increased Attack Speed$"),
          ("crit", r"(increased Critical Hit Chance|to Critical Damage Bonus)$"),
          ("skill levels", r"to Level of all (Melee|Projectile) Skills"),
          ("elemental damage with attacks", r"increased Elemental Damage with Attacks")]
SPELL_LEVELS = ("spell skill levels", r"to Level of all (\w+ )?Spell Skills")
CAST = ("cast speed", r"increased Cast Speed$")
WANTED = {
    "Body Armours": ARMOUR_PIECE, "Helmets": ARMOUR_PIECE,
    "Gloves": ARMOUR_PIECE + [("attack speed", r"increased Attack Speed$"),
                              ("melee skill levels", r"to Level of all Melee Skills"),
                              ("added damage to attacks", r"^Adds # to # \w+ damage to Attacks$")],
    "Boots": ARMOUR_PIECE + [("movement speed", r"increased Movement Speed")],
    "Rings": [LIFE, RES, CAST, ("added damage to attacks", r"^Adds # to # \w+ damage to Attacks$"),
              ("rarity", r"increased Rarity of Items found"), ("all attributes", r"to all Attributes$")],
    "Amulets": [("skill levels", r"to Level of all \w+ Skills"), ("spirit", r"to Spirit$"),
                ("% maximum life", r"increased maximum Life$"), LIFE, RES,
                ("energy shield", r"(increased maximum Energy Shield|to maximum Energy Shield)$"),
                ("crit", r"(Critical Hit Chance|Critical Damage Bonus)$"), ("spell damage", r"increased Spell Damage$"),
                CAST],
    "Belts": [LIFE, RES, ("armour", r"^\+# to Armour$")],
    "Wands": [SPELL_LEVELS, ("spell damage", r"more Spell Damage"), ("extra damage", r"of Damage as Extra \w+ Damage"),
              CAST, ("spell crit", r"(Critical Hit Chance for Spells|Critical Spell Damage Bonus)$")],
    "Foci": [SPELL_LEVELS, ("% energy shield", r"^#% increased Energy Shield( /|$)"), CAST,
             ("spell crit", r"(Critical Hit Chance for Spells|Critical Spell Damage Bonus)$"), RES],
    "Sceptres": [("spirit", r"increased Spirit"), ("minion skill levels", r"to Level of all Minion Skills"),
                 ("allies' damage", r"^Allies in your Presence deal"), ("minion life", r"^Minions have .*maximum Life")],
    "Quivers": [("projectile skill levels", r"to Level of all Projectile Skills"),
                ("bow damage", r"Damage with Bow Skills"), ("attack speed", r"increased Attack Speed$"),
                ("attack crit", r"(Critical Hit Chance|Critical Damage Bonus) for Attack"),
                ("added damage to attacks", r"to Attacks$")],
}
WANTED["Staves"] = WANTED["Wands"]
for _c in ("Bows", "Crossbows", "Spears", "One Hand Maces", "Two Hand Maces", "Quarterstaves", "Claws", "Daggers",
           "Flails", "One Hand Axes", "Two Hand Axes", "One Hand Swords", "Two Hand Swords", "Talismans"):
    WANTED[_c] = ATTACK
REQUIRED = {"Boots": "movement speed"}        # without it (or room for it) the item isn't worth a look
# Stats hardly anyone pays for, whatever the tier (rule of thumb, 28 Dec 2026): on their own they're no reason to keep an item. Only what's sure belongs here, because an item that
# isn't a keeper may be thrown away. Counting just the WANTED stats would do that to minion levels on a helmet, spirit on body armour or a crossbow's additional bolts.
JUNK = re.compile(r"^#% reduced Attribute Requirements|increased Light Radius|^(Gain|Grants) # (Life|Mana) per enemy (killed|hit)", re.I)
NOUN = {"Body Armours": "body armours", "Foci": "foci", "Staves": "staves"}


def plain(text):
    """Mod text with every number and range as '#': '+(140-159) to maximum Life' -> '+# to maximum Life'."""
    t = re.sub(r"-?\d+(?:\.\d+)?\(-?[\d.]+--?[\d.]+\)", "#", text or "")       # advanced copy: 168(160-179)
    t = re.sub(r"\(-?[\d.]+--?[\d.]+\)", "#", t)
    t = re.sub(r"( \((fractured|desecrated|crafted)\)| — Unscalable Value)+(?= / |$)", "", t)     # what the game writes behind a line
    return re.sub(r"(?<![\w#])-?\d+(?:\.\d+)?", "#", t).strip()


def wanted_label(cls, text):
    """The list's name for a stat ('life', 'resistance'...) when it's on this item type's list, else None."""
    t = plain(text)
    for label, rx in WANTED.get(cls, ()):
        if re.search(rx, t):
            return label
    return None


def nobody_pays(mod):
    """True for a stat that is no reason to keep an item, even at T1 (JUNK)."""
    return bool(JUNK.search(plain(" / ".join(mod.get("lines") or []))))


def has_max_quality(mod):
    """Essence of the Breach's "+20% to Maximum Quality": fractured, but not a dead stat. It lets catalysts go to 40%, and from 34% on a +3 to Melee, Spell or Minion Skills shows as +4
    (tried on the trade site, 27 Dec 2026)."""
    return any(re.search(r"to Maximum Quality", l) for l in mod.get("lines") or [])


def boosted(mod, line):
    """The search line of a "+3 to Level of all ..." with the number the item shows: +4 when quality makes it one. Other stats keep their tier's lowest roll."""
    seen, low = (re.match(r"\+(\d+)(?=[ (]).*to Level of all ", l) for l in ((mod.get("lines") or [""])[0], line))
    return f"+{seen.group(1)}" + line[low.end(1):] if seen and low and int(seen.group(1)) > int(low.group(1)) else line


def noun(cls):
    return NOUN.get(cls, (cls or "items").lower())


def rare_room(info):
    """{"prefix": n, "suffix": n}: how many more mods an analyzed item can take as a rare."""
    slots = dict(zip(("prefix", "suffix"), info.get("slots") or (3, 3)))
    for m in info.get("mods", []):
        slots[(m.get("kind") or "Suffix").lower()] -= 1
    return {k: max(0, n) for k, n in slots.items()}


def weak(info, keep):
    """{"prefix": n, "suffix": n}: the mods that crafting may take off to make room: not one of `keep` ({(side, family)}) and not fractured."""
    out = {"prefix": 0, "suffix": 0}
    for m in info.get("mods", []):
        side = (m.get("kind") or "").lower()
        if side in out and (side, m.get("family")) not in keep and "fractured" not in (m.get("flags") or "").lower():
            out[side] += 1
    return out


def hint(info, side_of=None):
    """The instant line for an item (poe2_affixes.analyze_item output). side_of(label) -> "prefix"/"suffix"/None:
    where a required stat would go, so 'room for movement speed' can be judged. Returns {"level": "look"/"maybe"/
    "no"/"", "wanted": [(label, line, tier)], "text"}. Offline: the built-in lists only, no prices. info["dps"], info["bar"]: what an
    attack weapon does (poe2_dps.of) and from how much on that's a lot for its type."""
    cls = info.get("item_class") or ""
    if cls not in WANTED:
        return {"level": "", "wanted": [], "text": f"No built-in list for {noun(cls)} yet: Appraise still asks the "
                                                    "market."}
    rarity = (info.get("rarity") or "").lower()
    if rarity == "unique":
        return {"level": "no", "wanted": [], "text": "A unique: its stats can't be crafted."}
    for mark in ("corrupted", "mirrored", "sanctified"):
        if info.get(mark):
            return {"level": "no", "wanted": [], "text": f"{mark.capitalize()}: it can't be crafted any more."}
    if info.get("unidentified"):
        return {"level": "no", "wanted": [], "text": "Unidentified: identify it first to see its stats."}
    got = []
    for m in info.get("mods", []):
        if "desecrated" in (m.get("flags") or "").lower() and m.get("tier") is None:
            continue
        line = (m.get("lines") or [m.get("name") or ""])[0]
        label = wanted_label(cls, " / ".join(m.get("lines") or [line]))
        if label and m.get("tier") and m["tier"] <= TOP:
            got.append((label, line, m["tier"]))
    op = info.get("open") or {}
    if rarity == "rare":
        room = op.get("prefix", 0) + op.get("suffix", 0)
        room_side = {"prefix": op.get("prefix", 0), "suffix": op.get("suffix", 0)}
    else:                                       # white or magic: it can still become a rare
        room_side = rare_room(info)
        room = sum(room_side.values())
    need = REQUIRED.get(cls)
    if need and not any(lb == need for lb, _l, _t in got):
        has_any = any(wanted_label(cls, " / ".join(m.get("lines") or [])) == need for m in info.get("mods", []))
        side = side_of(need) if side_of else None
        if not has_any and not (side and room_side.get(side, 0) > 0):
            return {"level": "no", "wanted": got, "text": f"{noun(cls).capitalize()} need {need}, and there's no room "
                                                          "to add it."}
    labels = ", ".join(dict.fromkeys(lb for lb, _l, _t in got))
    d, bar = info.get("dps"), info.get("bar")          # attack weapons (poe2_dps): four T3 damage stats can hit harder than two T1
    hard = f"Hits hard: {d['total']:,.0f} DPS at 20% quality ({bar:,} or more is a lot for {'physical' if d['phys'] >= 0.75 * d['total'] else 'elemental'} {noun(cls)})" if d and bar and d["total"] >= bar else ""
    if hard and len(got) < 2:
        return {"level": "look" if room > 0 else "full", "wanted": got, "text": f"{hard}, room for {room} more." if room > 0 else f"{hard}. It's full: price it as it is."}
    more = f"room for {room} more" if room > 0 else "no room for more"
    if len(got) >= 2 and room > 0:
        return {"level": "look", "wanted": got, "text": f"Worth a look: {len(got)} top-tier stats players want on "
                                                        f"{noun(cls)} ({labels}), {more}." + (f" {hard}." if hard else "")}
    if len(got) == 1 and room > 0:
        return {"level": "maybe", "wanted": got, "text": f"Maybe: 1 top-tier stat players want on {noun(cls)} "
                                                         f"({labels}), {more}."}
    bad = len(info.get("mods", [])) - len(got) - sum("fractured" in (m.get("flags") or "").lower() and not (m.get("tier") and m["tier"] <= TOP and wanted_label(cls, " / ".join(m.get("lines") or [])))
                                                     for m in info.get("mods", []))
    if got and bad > 0:
        return {"level": "full", "wanted": got, "text": f"Good stats ({labels}). It's full, but crafting can swap out its {bad} weaker stat{'s' if bad != 1 else ''}: Appraise says if that pays." + (f" {hard}." if hard else "")}
    if got:
        return {"level": "full", "wanted": got, "text": f"Good stats ({labels}) but no room to add more: price it as "
                                                        "it is." + (f" {hard}." if hard else "")}
    return {"level": "no", "wanted": [], "text": f"Probably not worth crafting on: no top-tier stat from the list for "
                                                 f"{noun(cls)}."}


def family_of_text(text, fams, name=None, names=None):
    """The Fam (poe2_pobcraft) a listed mod line belongs to, or None. With the affix name the site sends ("Fecund")
    and the game's names ({mod id: [affix name, text]}), a hybrid line goes to the hybrid stat, not the plain one."""
    t = template(text)
    hits = [f for f in fams if t in f.temps]
    if name and names and len(hits) > 1:
        named = [f for f in hits if any((names.get(mid) or [""])[0] == name for mid, _l, _w, _p in f.tiers)]
        if named:
            return named[0]
    return hits[0] if hits else None


def extra_counts(listings, fams, cls, keep, names=None):
    """[(Fam, count)] most common first: stats from the list that the dearest listings carry, besides the ones the
    item already has (`keep`: set of (side, family)). listings: [[mod line, or (line, affix name)]]. Each listing
    counts a stat once."""
    c = Counter()
    for mods in listings:
        seen = set()
        for entry in mods:
            line, name = entry if isinstance(entry, tuple) else (entry, None)
            f = family_of_text(line, fams, name, names)
            if f is None or (f.side, f.family) in keep or (f.side, f.family) in seen or wanted_label(cls, line) is None:
                continue
            seen.add((f.side, f.family))
            c[(f.side, f.family)] += 1
    by = {(f.side, f.family): f for f in fams}
    return [(by[k], n) for k, n in c.most_common()]


def finishes(counts, n_listings, room, groups_taken=()):
    """Up to two targets: [[Fam to add]], best first. The commonest extras on at least MIN_SHARE of the listings
    that fit the open slots (room: {"prefix": n, "suffix": n}) and don't share a mod group with what's kept."""
    ok = [f for f, n in counts if n >= max(1, MIN_SHARE * n_listings)]
    taken = set(groups_taken)
    pick, left = [], dict(room)
    for f in ok:
        if left.get(f.side, 0) <= 0 or (f.groups & taken):
            continue
        pick.append(f)
        left[f.side] -= 1
        taken |= f.groups
        if len(pick) == 2:
            break
    out = []
    if pick:
        out.append(pick)
    if len(pick) == 2:
        out.append(pick[:1])
    return out


def plans(counts, n_listings, room, groups_taken=(), most=5):
    """What to ask the prices of, for the page that says what to do with an item: [[Fam to add]], at most `most`. The three commonest extras alone, the two
    commonest together, then the next one alone. The same rules as finishes()."""
    ok, taken = [f for f, n in counts if n >= max(1, MIN_SHARE * n_listings)], set(groups_taken)
    ok = [f for f in ok if room.get(f.side, 0) > 0 and not f.groups & taken]
    if not ok:
        return []
    first, left = ok[0], dict(room)
    left[first.side] -= 1
    both = next((f for f in ok[1:] if left[f.side] > 0 and not f.groups & first.groups), None)
    alone = [[f] for f in ok]
    return (alone[:3] + ([[first, both]] if both else []) + alone[3:])[:most]


def any_plan(fins, value=None):
    """(stats, price, sellers) or None: "the first good one that lands, then sell". Far cheaper than waiting for one certain stat. From what was asked already: the
    stats that sell for more than the item does now, on the side that has more of them (each orb adds to one side). The price is the lowest of theirs, so it's what the
    worst of them brings."""
    good = [f for f in fins if len(f["add"]) == 1 and f["sell"] is not None and f["sellers"] >= MIN_SELLERS and f["sell"] > (value or 0)]
    sides = [[f for f in good if f["add"][0].side == s] for s in ("prefix", "suffix")]
    pick = max(sides, key=lambda fs: (len(fs), min((f["sell"] for f in fs), default=0)))
    if len(pick) < 2:
        return None
    low = min(pick, key=lambda f: f["sell"])
    return [f["add"][0] for f in pick], low["sell"], low["sellers"]


def quick_price(rows):
    """What it would sell for soon: the average of the three cheapest sellers. [(price, seller)] -> {"low", "sellers"} or None. The five cheapest say too much when few are for sale:
    one with the stats of the owner's amulet and life was listed for 10 Chaos and for 3, 8, 11 and 15 Divine (27 Dec 2026)."""
    best = {}
    for v, who in rows:
        if v is not None and v >= 0:
            best[who] = min(v, best.get(who, v))
    v = sorted(best.values())
    return {"low": sum(v[:3]) / len(v[:3]), "sellers": len(v)} if v else None


def fill_hits(fins, value):
    """The stats worth stopping for when the open slots are filled: [(Fam, price)] of those asked alone that sell for more than the item does now."""
    return [(f["add"][0], f["sell"]) for f in fins if len(f["add"]) == 1 and not f.get("any") and f["sell"] is not None and f["sellers"] >= MIN_SELLERS and f["sell"] > value]


MARGIN = 0.25                 # a clean base full of junk has to be allowed to lose this much before the cheap try is advised: nobody knows how much it loses


def fill_floor(r, value):
    """What one without a hit still has to sell for, so that filling the open slots pays on average (r: poe2_guide.fill_up)."""
    return (value + r["cost"] - r["p"] * r["sell"]) / (1 - r["p"]) if r["p"] < 1 else 0.0


def fill_verdict(r, value, money=str):
    """The verdict for poe2_guide.fill_up(). A clean base sells for more than a full one, because there's nothing to take off first (the owner, 27 Dec 2026), and junk in the open slots
    ends that. So it's only advised when it still pays with a loss of MARGIN."""
    if r["gain"] <= 0:
        return "no", "the orbs cost more than it brings on average"
    need = fill_floor(r, value)
    if need > value * (1 - MARGIN):
        return "unknown", f"it only pays if a full one without luck still sells for {money(need)}, and clean ones usually sell better than full ones"
    return ("worth" if r["p"] >= 0.9 else "gamble"), "without a hit you lose the orbs and a clean base, but not what's on it"


MORE = 0.3              # from this many more items like yours on, Appraise says that they are in the cost


def more_like_it(fin, money=str):
    """What the cost of a way counts besides orbs: buying another item like yours when yours goes wrong. "" when that hardly happens."""
    n = fin.get("again") or 0
    if n < MORE:
        return ""
    many = "about one more" if n < 1.5 else f"about {n:.0f} more"
    return (f"The cost counts {many} like yours at {money(fin['value'])}{' each' if n >= 1.5 else ''}: when one goes wrong, you buy another." +
            (f" With only yours, the chance is about {odds(fin['alone'])}." if fin.get("alone") is not None else ""))


def odds(p):
    """A chance in words: "1 in 14 (7%)", and above a quarter "40%", because 1 in 2.5 isn't 1 in 2."""
    if p <= .001:
        return "less than 1 in 100"                       # none of a few hundred plays worked: how much less is unknown
    return f"{p:.0%}" if p > .25 else f"1 in {max(1, round(1 / max(p, .001)))} ({100 * p:.{0 if p >= .0195 else 1}f}%)"


def ask_first(v, brings, own, why):
    """No way is advised that brings less than your item may already sell for. v: the verdict; brings: what's left after the crafting; own: the price of a closer match (one as clean
    as yours, or one on its own base), None when there is none. A real one, 27 Dec 2026: full ones for 12 Exalted, the only clean one for 16 Divine."""
    return ("unknown", why) if own is not None and v[0] in ("worth", "gamble") and (brings is None or brings <= own) else v


def scopes(tiers, fractured):
    """Where to look for items like this one, the closest first; the next one only when too few are for sale. {}: with your stats at their tier, a fractured one fractured, too, on every
    base of its kind (poe2_trade.by_kind). "loose": T2 is enough. "only": i: with this one of your stats alone (the fractured one first: it's what costs the
    most). "plain": fractured or not. What the last two find is worth less than yours."""
    alone = [{"only": i} for i in range(len(tiers))] if len(tiers) > 1 else []
    return [{}] + ([{"loose": True}] if 1 in tiers else []) + [a for a in alone if fractured[a["only"]]] + ([{"plain": True}] if any(fractured) else []) + \
        [a for a in alone if not fractured[a["only"]]]


def rough(v, missing):
    """A verdict from items that lack some of your stats (missing: their names): yours sells for more than they do, nobody knows how much more."""
    if not missing or v[0] == "unknown":
        return v
    what = f"judged by items without your {' and '.join(missing)}, so yours may sell for more"
    return ("gamble", f"{v[1]} ({what})") if v[0] in ("worth", "gamble") else ("unknown", what)


def advice(fins, value):
    """The one thing to do, for somebody who doesn't know the game: "craft" (a way to finish it pays even with bad luck), "gamble" (one pays on average),
    "sell" (it has a market price and no way is known to beat it) or "ask" (nobody knows what it's worth: don't spend anything on it yet)."""
    got = {f["verdict"][0] for f in fins}
    return "craft" if "worth" in got else "gamble" if "gamble" in got else "sell" if value is not None else "ask"


def plain_steps(steps):
    """[(what to do, how, the chance or "")] from the planner's written steps (poe2_guide.guide), for an item you already have: without the base to buy
    and without the lines that send you to another step by its number."""
    out = []
    for st in steps:
        if st["id"] in ("intro", "buy", "done", "plus4"):
            continue
        if "plain" in st:                              # the calculated way: what it mostly does with an item this far along
            out.append((*st["plain"], ""))
            continue
        how = next((t for k, t in st["lines"] if k == "how"), "").removeprefix("How: ")
        odds = next((m.group(0) for _k, t in st["lines"] for m in [re.search(r"about 1 in [\d,.]+(?: \([^)]*%\))?|about \d+%", t)] if m), "")
        out.append((st["title"], how, odds.rstrip(".,")))
    return out


def verdict(cost, bad, sell, sellers, unknown=(), own=False, listed=False):
    """("worth"/"gamble"/"no"/"unknown", reason). cost and bad: one finished item's average and unlucky (9 in 10 cost
    less) cost, in Divine Orbs; bad None = too swingy to bound. sell: what the finished item sells for (average of the
    cheapest sellers); sellers: how many. unknown: what has no price. own: the costs include what your item sells for now (instead of crafting
    you could sell it). listed: finished ones are for sale, also when none has a price that can be read. Never guesses: a missing number is unknown."""
    if sell is None or sellers < MIN_SELLERS:
        return "unknown", (f"only {sellers} seller{'s' if sellers != 1 else ''} of a finished one: not a market price"
                           if sell is not None else "the finished ones for sale have no price that can be read" if listed else "nobody sells a finished one")
    if cost is None or cost == float("inf"):
        return "unknown", "no way to finish it was found"
    if unknown:
        if sell <= cost:
            return "no", f"it sells for less than the priced part of the craft ({', '.join(unknown)} has no price)"
        return "unknown", f"{', '.join(unknown)} has no price"
    if bad is not None and sell > bad:
        return "worth", f"it sells for more than {'your item plus even an unlucky craft' if own else 'even an unlucky craft costs'}"
    if sell > cost and own:
        return "gamble", "it sells for more than your item plus an average craft, but " + (
            "not an unlucky one" if bad is not None else "some crafts cost far more")
    if sell > cost:
        return "gamble", ("it sells for more than the average cost, but an unlucky craft costs more" if bad is not None
                          else "it sells for more than the average cost, but some crafts cost far more")
    return "no", "you'd get more by selling it as it is" if own else "an average craft costs more than it sells for"


def finish_order(f):
    """Sort key, the one to show first: worth it before a gamble before unknown before not worth it (when one way doesn't pay, the unknown one still can),
    then by what is left over."""
    return ("worth", "gamble", "unknown", "no").index(f["verdict"][0]), (f.get("cost") or 0) - (f.get("sell") or 0)


def safest(f):
    """Sort key for the Appraise page: like finish_order, but of the gambles the one that loses the least with bad luck comes first."""
    order, left = finish_order(f)
    if f.get("fill"):
        return order, f["fill"]["most"] if f["verdict"][0] == "gamble" else -f["fill"]["gain"]
    return order, (f["bad"] - f["sell"] if f.get("bad") is not None else float("inf")) if f["verdict"][0] == "gamble" and f.get("sell") is not None else left


VERDICT_TEXT = {"worth": "Worth crafting", "gamble": "A gamble", "no": "Not worth it", "unknown": "Unknown"}
