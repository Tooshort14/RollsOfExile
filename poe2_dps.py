"""
A weapon's damage per second (no GUI, no website): what it does now, what it does at 20% quality, whether that's a lot for its type, and what it would do with other stats.

  a second = average hit x attacks a second. All physical damage on it: (the base's + "Adds ... Physical Damage") x (1 + the "% increased Physical Damage" on it) x (1 + quality).
  Fire, cold, lightning and chaos damage: added as it stands, quality does nothing for it.

Checked on the trade site (28 Dec 2026): its dps, pdps and edps count every weapon at 20% quality (220-510 at 1.00 a second is 438 there), more only when it has more.
Critical hits aren't in it, nor what a character adds. "A lot" is this app's own line (bars), an estimate that follows the game data. Look at the prices again each league.
"""
import re

CLASSES = ("Bows", "Claws", "Crossbows", "Daggers", "Flails", "One Hand Axes", "One Hand Maces", "One Hand Swords", "Quarterstaves", "Spears", "Talismans", "Two Hand Axes",
           "Two Hand Maces", "Two Hand Swords")
FULL = 20                                         # everybody brings a weapon to 20% quality before it's sold or used
ELEMENTS = ("Fire", "Cold", "Lightning")
SHARE = 0.95                                      # "about the same": from 5% less on
FEWER = 0.85                                      # few like it for sale: from 15% less on
_N = r"(\d[\d,]*(?:\.\d+)?)"
_ROLLS = re.compile(r"\(-?[\d.]+-[\d.]+\)")
_ADDS = re.compile(rf"^Adds {_N} to {_N} (Physical|Fire|Cold|Lightning|Chaos) Damage$")
_INC, _SPEED = re.compile(rf"^{_N}% (increased|reduced) Physical Damage$"), re.compile(rf"^{_N}% (increased|reduced) Attack Speed$")
_RUNE = re.compile(r"\s*\((?:added )?rune\)\s*$", re.I)


def _num(s):
    return float(s.replace(",", ""))


def _bare(line):
    """A stat line without its rolls and without the game's mark behind it."""
    return re.sub(r"\s*\((?:fractured|desecrated|crafted|implicit|(?:added )?rune)\)\s*$", "", _ROLLS.sub("", line), flags=re.I).strip()


def _parts(line):
    """The stat lines in one line of a mod: "61% increased Physical Damage / +120 to Accuracy Rating" has two."""
    return [_bare(x) for x in re.split(r"\s+/\s+|\n", line)]


def is_damage(line):
    """True for a stat that is in the weapon's own damage per second."""
    return any(rx.match(x) for x in _parts(line) for rx in (_ADDS, _INC, _SPEED))


def read(text):
    """{"phys", "fire", "cold", "lightning", "chaos": average hit, "aps", "quality"} from a copied weapon's own lines, None when it has none."""
    out, aps = {}, None
    for raw in (text or "").replace("\r", "").split("\n"):
        head, _, rest = raw.strip().partition(":")
        rest = rest.replace("(augmented)", "")
        if head == "Attacks per Second":
            got = re.search(_N, rest)
            aps = _num(got.group(1)) if got else None
        elif head.endswith(" Damage") and head.split()[0] in ("Physical", "Chaos", *ELEMENTS):
            out[head.split()[0].lower().replace("physical", "phys")] = sum(_hits(rest))
        elif head == "Elemental Damage":
            for lo, hi, kind in re.findall(rf"{_N}-{_N}\s*\((fire|cold|lightning)\)", rest, re.I):
                out[kind.lower()] = out.get(kind.lower(), 0) + (_num(lo) + _num(hi)) / 2
    if not aps or not out:
        return None
    got = re.search(r"^Quality(?: \([^)]*\))?:\s*\+?(\d+)%", text.replace("\r", ""), re.M)
    return dict({"phys": 0.0, "fire": 0.0, "cold": 0.0, "lightning": 0.0, "chaos": 0.0}, **out, aps=aps, quality=int(got.group(1)) if got else 0)


def _hits(rest):
    return [(_num(a) + _num(b)) / 2 for a, b in re.findall(rf"{_N}-{_N}", rest)]


def total(w, quality=FULL):
    """{"phys", "ele", "chaos", "total"} a second of read()'s or build()'s weapon, at this quality or its own when that's more. quality=0: as it is now."""
    more = (1 + max(quality, w["quality"]) / 100) / (1 + w["quality"] / 100)
    out = {"phys": w["phys"] * more * w["aps"], "ele": sum(w[e.lower()] for e in ELEMENTS) * w["aps"], "chaos": w["chaos"] * w["aps"]}
    return dict(out, total=sum(out.values()))


def build(base, lines, quality=FULL):
    """A weapon like read()'s from its base (data/PoE2_base_stats.json) and the stat lines on it. None for a base without damage of its own."""
    low, high, _crit, ms = base.get("wpn") or (0, 0, 0, 0)
    if not high or not ms:
        return None
    w, whole, own = {"phys": 0.0, "fire": 0.0, "cold": 0.0, "lightning": 0.0, "chaos": 0.0}, (low + high) / 2, 1.0
    for k, v in (base.get("el") or {}).items():                    # 30: that much % of it, [28, 64]: on top, or both
        lo, hi, share = (list(v) + [0])[:3] if isinstance(v, list) else (0, 0, v)
        if k.lower() in w:
            w[k.lower()] += (lo + hi) / 2 + whole * share / 100
        own -= share / 100
    w["phys"], inc, speed = whole * max(0.0, own), 0.0, 0.0
    for x in (p for l in lines for p in _parts(l)):
        a, i, s = _ADDS.match(x), _INC.match(x), _SPEED.match(x)
        if a:
            w[a.group(3).lower().replace("physical", "phys")] += (_num(a.group(1)) + _num(a.group(2))) / 2
        elif i or s:
            n = _num((i or s).group(1)) * (1 if (i or s).group(2) == "increased" else -1)
            inc, speed = inc + (n if i else 0), speed + (n if s else 0)
    w["phys"] *= max(0.0, 1 + inc / 100) * (1 + quality / 100)
    return dict(w, aps=1000 / ms * (1 + speed / 100), quality=quality)


def runes(text):
    """The damage lines that come from what's in its sockets."""
    return [l.strip() for l in (text or "").replace("\r", "").split("\n") if _RUNE.search(l) and is_damage(l)]


def of(info, text, stats):
    """What a copied weapon does at 20% quality (total()), or None: not an attack weapon, a unique, or one that can't be read. info: poe2_affixes.analyze_item, stats: the base stats."""
    if info.get("item_class") not in CLASSES or (info.get("rarity") or "").lower() not in ("normal", "magic", "rare"):
        return None
    w = read(text)
    if w is None:
        w = build(stats.get(info.get("base")) or {}, [l for m in info.get("mods", []) for l in m.get("lines") or []] + runes(text), 0)
    return total(w) if w else None


PHYSICAL = 0.75                                   # from this share on it's a physical weapon: nobody pays for the little rest


def is_physical(d):
    return d["phys"] >= PHYSICAL * d["total"]


def bars(pools, names, stats, ilvl=82):
    """(physical, elemental): from how much on a weapon hits hard for its type. Physical: what the best base does with three T2 damage stats at their lowest roll ("% increased", the one with
    Accuracy, "Adds ..."). Elemental: with fire, cold and lightning damage at T1. The cheapest at that line on the trade site (28 Dec 2026), physical: 4 Divine for
    two hand swords, 2 for one hand swords, but 10 Chaos for quarterstaves; with two T2 stats it was 3 Chaos for two hand swords. Elemental: 15 Divine for quarterstaves, 12 for bows; at the
    physical line it was 1 Chaos and 1 Divine, so theirs is the harder line. Asking prices, and only these types were tried.
    Left out: Runeforged and Runemastered bases (they'd raise it by up to half, and hardly anybody has one) and those that can't land critical hits, which hit harder for it.
    pools: {base: its mod pool} of this type. None for one that nothing is known about."""
    import poe2_pobcraft as PC
    best = [0.0, 0.0]
    wanted = ((2, (r"^\S+% increased Physical Damage$", r"increased Physical Damage / ", r"^Adds .* Physical Damage$")), (1, tuple(rf"^Adds .* {e} Damage$" for e in ELEMENTS)))
    for name, one in pools.items():
        base = stats.get(name) or {}
        if name.startswith(("Runeforged", "Runemastered")) or not all((base.get("wpn") or [0, 0, 0])[1:3]):
            continue
        fams = PC.families(one, names)
        for i, (tier, stat_rxs) in enumerate(wanted):
            lines = []
            for rx in stat_rxs:
                fam = next((f for f in fams if re.search(rx, names[f.tiers[0][0]][1])), None)
                lines += PC.tier_lines(fam, tier, ilvl, names, "low") if fam else []
            w = build(base, lines) if lines else None
            best[i] = max(best[i], total(w)["total"] if w else 0.0)
    return tuple(round(b) or None for b in best)


def bar(d, pair):
    """The one of bars() that counts for this weapon (total())."""
    return pair[0] if is_physical(d) else pair[1]


def filters(d, share=SHARE):
    """The trade site's own filters for a weapon that does about as much: physical alone when three quarters or more of it are (nobody pays for the little rest), else the elemental part and
    all of it together. Rounded down."""
    least = lambda v: {"min": max(1, int(v * share))}
    if is_physical(d):
        return {"pdps": least(d["phys"])}
    out = {"dps": least(d["total"])}
    if d["ele"] >= 0.25 * d["total"]:
        out["edps"] = least(d["ele"])
    return out


def least(d, share=SHARE):
    """What filters() asks for, in words: "434 physical DPS or more"."""
    f = filters(d, share)
    return f"{f['pdps']['min']:,} physical DPS or more" if "pdps" in f else f"{f['dps']['min']:,} DPS or more"


def words(d):
    """"612 DPS (500 physical, 112 elemental)" """
    parts = [f"{d[k]:,.0f} {w}" for k, w in (("phys", "physical"), ("ele", "elemental"), ("chaos", "chaos")) if d[k] >= 1]
    return f"{d['total']:,.0f} DPS" + (f" ({', '.join(parts)})" if len(parts) > 1 else f", all {parts[0].split()[-1]}" if parts else "")
