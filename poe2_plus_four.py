"""+3 to Level of all Melee, Spell or Minion Skills on an amulet, made +4 with quality.

Catalysts add quality of one type to a ring or amulet, and it raises the numbers of the mods of that type, rounded down: +3 with 34% is 4.02, so the amulet says +4. Jewellery stops at 20%.
Essence of the Breach takes a random mod off and adds "+20% to Maximum Quality", a fractured and crafted prefix, and then 40% is possible. The level mod is a suffix: with a prefix to
take, Omen of Sinistral Crystallisation keeps it safe.

Sources (27 Dec 2026): poe2db.tw (Essence of the Breach, Catalysts), poe2fun.com's melee amulet guide, and the trade site: every +4 amulet for sale had that fractured prefix and 34% to 40%
quality, Melee with attack, Spell with caster, Minion with minion quality. Projectile and Trap: none, their mods have no type in the game's data, so no catalyst fits.
Not confirmed in the game: that one catalyst gives 1% on a rare (34, 35, 36 and 39% are common on the site). It can't be less, so the cost here is the most it takes.

No window and no internet in here: what to do, in which order, what it costs and what can go wrong."""
import re

CATALYST = {"Melee": "Reaver Catalyst", "Spell": "Sibilant Catalyst", "Minion": "Necrotic Catalyst"}
TYPE = {"Melee": "attack", "Spell": "caster", "Minion": "minion"}                                       # as the item says it: "Quality (Attack Modifiers): +35%"
NEED = 34                                       # % quality for +3 -> +4
PER = 1                                         # % a catalyst gives on a rare
ESSENCE, SAFE = "Essence of the Breach", "Omen of Sinistral Crystallisation"
JUNK = ("Omen of Sinistral Exaltation", "Exalted Orb")
THIN = 0.1                                      # less than this part of the price left over: prices move more than that
_LEVEL = re.compile(r"\+(\d+)(?:\([^)]*\))? to Level of all (Melee|Spell|Minion|Projectile|Trap) Skills")
_QUALITY = re.compile(r"^Quality \((\w+)[^)]*\):\s*\+?(\d+)%", re.M)


def level_mod(mods):
    """(the mod, its number, its kind) of the "+3 to Level of all ... Skills" among analyzed mods, or None."""
    for m in mods:
        for line in m.get("lines") or []:
            got = _LEVEL.match(line)
            if got:
                return m, int(got.group(1)), got.group(2)
    return None


def flagged(mod, word):
    return word in (mod.get("flags") or "").lower()


def max_quality(mod):
    return any("to Maximum Quality" in l for l in mod.get("lines") or [])


def plan(info, text, price, wanted=lambda mod: False):
    """What it takes to make this amulet +4, or None when it can't be done or already is: {"kind", "steps": [{"id", "uses": {name: n}, "cost"}], "cost", "known": the part of it that has a price, "unknown": [names without a price],
    "risk": chance that a prefix worth keeping goes, "at_risk": [those mods]}. info: poe2_affixes.analyze_item(); price(name) -> Divine Orbs or None; wanted(mod): is it worth something."""
    if info.get("item_class") != "Amulets" or (info.get("rarity") or "").lower() != "rare" or any(info.get(k) for k in ("corrupted", "mirrored", "sanctified", "unidentified")):
        return None
    if re.search(r"^\s*(?:(?:Twice )?Corrupted|Mirrored|Sanctified|Unidentified)\s*$", text or "", re.M):
        return None
    mods = info.get("mods") or []
    found = level_mod(mods)
    if not found or found[1] != 3 or found[2] not in CATALYST or (found[0].get("kind") or "") != "Suffix":
        return None
    kind, steps, risk, at_risk = found[2], [], 0.0, []
    if not any(max_quality(m) for m in mods):
        if any(flagged(m, "crafted") or flagged(m, "unrevealed") for m in mods):          # one crafted stat an item, and nobody has tried it on one with an unrevealed one
            return None
        loose = [m for m in mods if m.get("kind") == "Prefix" and not flagged(m, "fractured")]
        if not loose:
            if (info.get("open") or {}).get("prefix", 0) < 1:
                return None
            steps.append({"id": "junk", "uses": {k: 1 for k in JUNK}})
        else:
            at_risk = [m for m in loose if wanted(m)]
            risk = len(at_risk) / len(loose)
        steps.append({"id": "essence", "uses": {SAFE: 1, ESSENCE: 1}})
    has = _QUALITY.search(text or "")
    have = int(has.group(2)) if has and has.group(1).lower() == TYPE[kind] else 0         # quality of another type is replaced
    steps.append({"id": "quality", "uses": {CATALYST[kind]: max(1, -(-(NEED - have) // PER))}})
    unknown = sorted({k for s in steps for k in s["uses"] if price(k) is None})
    for s in steps:
        s["cost"] = None if any(price(k) is None for k in s["uses"]) else sum(n * price(k) for k, n in s["uses"].items())
    return {"kind": kind, "steps": steps, "cost": None if unknown else sum(s["cost"] for s in steps), "known": sum(n * (price(k) or 0.0) for s in steps for k, n in s["uses"].items()), "unknown": unknown, "risk": risk, "at_risk": at_risk}


def at_the_end(kind, prefixes):
    """The lines for the Craft planner's last step: [(kind of line, text)] (poe2_guide.guide). prefixes: how many prefixes the player wants on the finished amulet."""
    out = [("how", f"How: right-click the {SAFE}, then use an {ESSENCE}: it swaps one prefix for +20% maximum quality. Then use {CATALYST[kind]}s until the amulet says +4, at {NEED}% "
                   f"quality. That's about {NEED} of them if one gives {PER}%, which isn't confirmed.")]
    if not prefixes:
        out.append(("keep", "The +3 is safe: it's a suffix, and the omen only lets a prefix go. The amulet needs a prefix it can take: any one will do."))
    else:
        went = ("At the end the essence takes one of your prefixes off every time, because your stats fill all three slots." if prefixes >= 3 else
                f"At the end the essence takes one of your prefixes off {prefixes} of {prefixes + 1} times, and always when there's no other prefix on the amulet.")
        out.append(("miss", "Do it early, as soon as the +3 is on and before your prefixes are. " + went))
    out.append(("note", "Only when the amulet really has +3, the best tier. The quality stat can't be removed, and it's the one crafted stat an item can have: no Perfect Essence or Alloy after it."))
    out.append(("note", "Compare first: +4 amulets are often for sale for little more than the catalysts cost. Appraise does that for an amulet you copy."))
    return out
