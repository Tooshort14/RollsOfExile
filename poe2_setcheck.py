"""Does the whole set fit? The resistances, attributes and Spirit of all items of a build's stage together, against what its items and skills need (My build).
No window in here: the page asks fit() and shows what comes back.

- A guide's rare counts with the numbers the guide gives it and its base's own stats, a unique with the lowest roll of its stats as it drops today
  (data/PoE2_set_data.json, from Path of Building's data: tools/build_set_data.py), the player's own item with what he copied in the game.
- What can't be added up (a stat "per Socket filled", "15% increased Strength") is named, never guessed. What isn't known is None, never 0.
- Checked in the game on 30 Dec 2026: a character without gear plus the items' stats gave exactly the character sheet's numbers, for all four resistances."""
import json
import math
import os
import re
import xml.etree.ElementTree as ET

ELEMENTS = ("Fire", "Cold", "Lightning")
RESISTANCES = ELEMENTS + ("Chaos",)
ATTRIBUTES = ("Str", "Dex", "Int")
FIELDS = RESISTANCES + ATTRIBUTES + ("Spirit",)
LONG = {"Str": "Strength", "Dex": "Dexterity", "Int": "Intelligence"}
_SHORT = {v.lower(): k for k, v in LONG.items()}
CAP = 75                              # what counts of a resistance without anything that raises the maximum
SUPPORT = 5                           # each support gem in use takes 5 of its attribute (seen in the game: 39 Strength is room for 7, 86 Dexterity for 17)
RUNE = {"Fire": "Greater Desert Rune", "Cold": "Greater Glacial Rune", "Lightning": "Greater Storm Rune", "Chaos": "Soul Core of Tacati",
        "Str": "Greater Robust Rune", "Dex": "Greater Adept Rune", "Int": "Greater Resolve Rune"}
GIVES = {"Fire": 18, "Cold": 18, "Lightning": 18, "Chaos": 13, "Str": 12, "Dex": 12, "Int": 12}               # one of them in an armour socket
FLUX = {"Fire": "Blazing Flux", "Cold": "Chilling Flux", "Lightning": "Crackling Flux", "Chaos": "Void Flux"}
PASSIVE = 5                           # one attribute passive
MOST = 10000                          # letters of a copied item
LONGEST = 300                         # a stat line is never longer (the longest today has 149 letters): anything else is a broken or hostile text
_N = r"([+-]?)\(?(-?\d{1,6}(?:\.\d{1,4})?)(?:-(-?\d{1,6}(?:\.\d{1,4})?)\))?"
_RES = re.compile(rf"^{_N}% to (all )?(maximum )?((?:elemental|fire|cold|lightning|chaos)(?:(?:, | and )(?:fire|cold|lightning|chaos))*)? ?resistances?$", re.I)
_ATT = re.compile(rf"^{_N} to (all attributes|(?:strength|dexterity|intelligence)(?:(?:, | and )(?:strength|dexterity|intelligence))*)$", re.I)
_SPIRIT = re.compile(rf"^{_N} to spirit$", re.I)
_MORE_SPIRIT = re.compile(rf"^{_N}% (increased|reduced) spirit$", re.I)
# a line about these numbers that can't be added up. Not his own: what enemies, minions and allies have, what a hit does, what grows with an attribute
_ABOUT = re.compile(r"\b(?:resistances?|spirit|attributes?|strength|dexterity|intelligence)\b|opposite ring|reservation efficiency|legacy of (?:ruby|sapphire|topaz|amethyst|bismuth)", re.I)
_OTHERS = re.compile(r"enem|minion|allies|monster|penetrat|\bhits?\b|damage|exposure|per \d+ |per \w+$(?<!attributes per level)(?<!resistances per power charge)|^gain |^convert |^grants skill|"
                     r"uncapped|crystals|regenerate|for every|ancestral|inherent|equal to|energy shield is|possessed|summoned|reserved spirit", re.I)
_LESS = re.compile(r"\bno (?!attribute requirements)|\bis zero|^-|\breduced (?:strength|dexterity|intelligence|attributes|spirit)\b|gems have \d+% increased|equipment has \d+% increased", re.I)
_REQ_PCT = re.compile(rf"^{_N}% (increased|reduced) (attribute|strength|dexterity|intelligence) requirements?$", re.I)
_REQ_ADD = re.compile(rf"^{_N} (strength|dexterity|intelligence) requirement$", re.I)
_REQ = re.compile(rf"^{_N}(?:% (?:increased|reduced) (?:attribute|strength|dexterity|intelligence) requirements?| (?:strength|dexterity|intelligence) requirement)$|^has no (?:attribute requirements|spirit)$", re.I)
_TAIL = re.compile(r"(?:\s*\((?:implicit|rune|enchant|fractured|crafted|desecrated|augmented|mutated)\))+\s*$", re.I)
_ROLLS = re.compile(r"(?<=\d)\(-?\d+(?:\.\d+)?-?-?\d*(?:\.\d+)?\)")                  # "+27(24-29)%": the game's own range behind the number
# what a copied item calls itself -> the places of a build it can go to
PLACES = {"Helmets": "Helmet", "Body Armours": "Body Armour", "Gloves": "Gloves", "Boots": "Boots", "Belts": "Belt", "Amulets": "Amulet", "Rings": "Ring", "Jewels": "Jewel",
          "Life Flasks": "Flask", "Mana Flasks": "Flask", "Charms": "Charm"}


def load(path=None):
    """{"uniques": {name: {"b": base, "l": lines, "o": lines only some have, "r": level}}, "gems": {id: ...}, "gold": [...], "spirit": {base: n}}, {} without the file."""
    from poe2_pobcraft import base_stats_path
    try:
        with open(path or os.path.join(os.path.dirname(base_stats_path()), "PoE2_set_data.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _low(m):
    """The lowest number a line can have: "+(20-30)" 20, "-(15-10)" -15, "+31" 31."""
    a, b = float(m.group(2)), float(m.group(3) if m.group(3) is not None else m.group(2))
    return min(-a, -b) if m.group(1) == "-" else min(a, b)


def adds(lines):
    """({"Fire": 31, "MaxFire": 1, "Str": 5, ...}, [lines about these that can't be added up]) of an item's lines. "+Spirit%" is the item's own increase."""
    got, left = {}, []

    def put(k, v):
        got[k] = got.get(k, 0) + v
    for line in lines:
        if len(line) > LONGEST:
            continue
        t = _TAIL.sub("", line.strip())
        m = _RES.match(t)
        if m and (m.group(4) or m.group(6)):
            words = re.split(r", | and ", (m.group(6) or "").lower())
            kinds = RESISTANCES if not words[0] else ELEMENTS if "elemental" in words else [w.title() for w in words]
            top = "Max" if m.group(5) or re.search(r"\bmaximum\b", t, re.I) else ""
            for k in kinds:
                put(top + k, _low(m))
            continue
        m = _ATT.match(t)
        if m:
            for k in ATTRIBUTES if "all" in m.group(4).lower() else [_SHORT[w] for w in re.split(r", | and ", m.group(4).lower())]:
                put(k, _low(m))
            continue
        m = _SPIRIT.match(t)
        if m:
            put("Spirit", _low(m))
            continue
        if _ABOUT.search(t) and not _REQ.match(t) and ("reservation" in t.lower() or not _OTHERS.search(re.sub(r"(per socket filled|per equipped item.*|per socketed grand spectrum|per power charge|per level)$", "", t, flags=re.I))):
            left.append(t)
    return got, left


def touches(line):
    """({fields a line that can't be added up is about}, True when it can only make things worse for him)."""
    low = line.lower()
    if "block chance" in low:                                                    # only what counts at most
        return set(), False
    out = set(FIELDS) if "opposite ring" in low else set(RESISTANCES) if "legacy of" in low else set()
    if "resistance" in low:
        kinds = {k for k in RESISTANCES if k.lower() in low.split(" per ")[0]}
        out |= kinds or (set(ELEMENTS) if "elemental" in low else set(RESISTANCES))
    out |= {"Spirit"} if "spirit" in low or "reservation" in low else set()
    named = {k for k in ATTRIBUTES if LONG[k].lower() in low} if "attribute requirement" not in low else set()
    out |= named or (set(ATTRIBUTES) if "attribute" in low else set())
    return out, bool(_LESS.search(line))


class Piece:
    """One item of the set. src: "guide", "unique" (its stats from the data) or "own". unknown: why nothing is known about it."""

    def __init__(self, item, name, src):
        self.slot, self.label, self.name, self.src = item.slot, item.label, name, src
        self.got, self.need, self.left, self.some, self.lines, self.unknown = dict.fromkeys(FIELDS, 0), {}, [], [], [], ""
        self.notes, self.flux, self.may = [], [], set()                         # what isn't counted, in words; lines a Flux could change; fields it could have more of

    def add(self, lines, spirit=0):
        """spirit: what its base has (a sceptre): the item's own increase counts for that and for its flat Spirit."""
        got, left = adds(lines)
        if any(l.strip().lower() == "has no spirit" for l in lines):
            spirit = 0
        more = 0
        for l in list(left):
            m = _MORE_SPIRIT.match(_TAIL.sub("", l))
            if m and spirit:
                more += _low(m) * (-1 if m.group(4).lower() == "reduced" else 1)
                left.remove(l)
        got["Spirit"] = int((got.get("Spirit", 0) + spirit) * (1 + more / 100) + 1e-6)
        for k, v in got.items():
            self.got[k] = self.got.get(k, 0) + v
        self.left += left
        self.lines = [l for l in lines if len(l) <= LONGEST]
        return self

    @property
    def worn(self):
        """The second weapon set isn't worn at the same time: it needs its attributes, but its stats don't count."""
        return not self.slot.endswith("Swap")


def find_unique(name, data):
    """(its name in the game, its entry) for what a guide wrote: "The Vertex (equipment)", "Sunsplinter (level: 2 cold)". None when nobody knows it."""
    all_, low = data.get("uniques", {}), name[:120].lower().strip()
    hits = [n for n in all_ if low == n.lower() or low.startswith(n.lower()) and not low[len(n)].isalnum()] or \
           [n for n in all_ if len(n) > 5 and re.search(rf"\b{re.escape(n.lower())}\b", low)]
    best = max(hits, key=len, default=None)
    return (best, all_[best]) if best else None


def _requirements(base, lines, level=None):
    """{"Dex": 83, "level": 59} of an item on this base with these lines (its own changes of the requirements)."""
    lv, *atts = list((base or {}).get("req") or [0, 0, 0, 0])
    pct, plus = dict.fromkeys(ATTRIBUTES, 0), dict.fromkeys(ATTRIBUTES, 0)
    for line in lines:
        if len(line) > LONGEST:
            continue
        t = _TAIL.sub("", line.strip())
        m = _REQ_PCT.match(t)
        if m:
            v = -_low(m) if m.group(4).lower() == "reduced" else float(m.group(3) or m.group(2))                                  # the worst of its range
            for k in ATTRIBUTES if m.group(5).lower() == "attribute" else (_SHORT[m.group(5).lower()],):
                pct[k] += v
        m = _REQ_ADD.match(t)
        if m:
            plus[_SHORT[m.group(4).lower()]] += _low(m)
        if t.lower() == "has no attribute requirements":
            atts = [0, 0, 0]
    out = {k: int((v + plus[k]) * (1 + pct[k] / 100) + 1e-6) for k, v in zip(ATTRIBUTES, atts)}
    out["level"] = max(lv or 0, level or 0)
    return {k: v for k, v in out.items() if v > 0}


def guide_piece(item, data, bases):
    """What an item of the guide (poe2_pobcraft.PobItem) brings and needs."""
    lines = [t for t, _f in item.implicits + item.mods]
    spirit = data.get("spirit", {})
    if item.rarity == "unique" and not lines:
        hit = find_unique(item.name, data)
        p = Piece(item, hit[0] if hit else item.name, "unique")
        if not hit:
            p.unknown = "its stats aren't known"
            return p
        u = hit[1]
        p.need = _requirements(bases.get(u["b"]), u["l"], u.get("r"))
        p.some = adds(u.get("o", []))[1] + [l for l in u.get("o", []) if any(adds([l])[0].values())]
        return p.add(u["l"], spirit.get(u["b"], 0))
    p = Piece(item, (item.name or item.base)[:80], "guide")
    name = item.base if item.base in bases else max((b for b in bases if len(b) > 4 and re.search(rf"\b{re.escape(b)}\b", item.base[:120])), key=len, default="")     # a magic item: "Brilliant Rattling Sceptre of ..."
    base = bases.get(name)
    if base is None:
        p.unknown = "its base isn't known, so what it needs isn't either" if lines else "its stats aren't known"
        return p.add(lines)
    if item.short and item.rarity != "unique" and base.get("imp"):
        if base.get("imv"):
            p.notes.append(f"{name} comes in several kinds and the guide doesn't say which: its base stat isn't counted")
            p.may |= set(ELEMENTS) if any("Resistance" in l for l in base["imp"]) else {k for k, v in adds(base["imp"])[0].items() if v and k in FIELDS}
        else:
            lines = list(base["imp"]) + lines                                                   # a build file leaves out what every one of them has
    m = re.search(r"^LevelReq: (\d{1,3})\s*$", item.raw, re.M)
    p.need = _requirements(base, lines, int(m.group(1)) if m else None)
    if re.search(r"^CatalystQuality: [1-9]", item.raw, re.M):
        p.notes.append("what its catalyst adds isn't counted")
        p.may |= {k for k, v in adds(lines)[0].items() if v > 0 and k in FIELDS}
    if item.rarity == "rare" and not item.corrupted and not item.sanctified:
        p.flux = [t for t, f in item.mods if not f & {"rune", "enchant", "implicit", "fractured", "corrupted"}]
    return p.add(lines, spirit.get(name, 0))


def own_piece(text, item):
    """The player's own item, as he copied it in the game, in the place of the guide's."""
    lines = [_ROLLS.sub("", l.strip()) for l in (text or "")[:MOST].replace("\r", "").split("\n") if len(l) <= LONGEST]
    rar = next((i for i, l in enumerate(lines) if l.startswith("Rarity:")), -1)
    p = Piece(item, (lines[rar + 1] if 0 <= rar < len(lines) - 1 else item.name)[:80], "own")
    own = next((int(m.group(1)) for m in (re.match(r"Spirit: (\d{1,5})", l) for l in lines) if m), None)
    p.add([l for l in lines[rar + 2:] if l and not l.startswith(("{", "(", "---"))])
    if own is not None:                                                                # a sceptre says its Spirit itself, with everything on it
        p.got["Spirit"] = own
        p.left = [l for l in p.left if not _MORE_SPIRIT.match(l)]
    req = next((l for l in lines if l.startswith("Requires:")), "")
    m = re.search(r"Level (\d{1,3})", req)
    if m:
        p.need["level"] = int(m.group(1))
    for n, k in re.findall(r"\b(\d{1,4}) ?(?:\([a-z ]{1,20}\) ?){0,2}(Str|Dex|Int)", req):
        p.need[k] = int(n)
    if "Rarity: Rare" in lines and not {"Corrupted", "Twice Corrupted", "Mirrored", "Sanctified"} & set(lines):
        head = ""
        for l in lines[rar + 2:]:
            if l.startswith("{") or l.startswith("---"):
                head = l
            elif l and not re.search(r"Implicit|Fractured|Enchant|Rune", head) and not re.search(r"\((?:implicit|rune|enchant|fractured)\)", l):
                p.flux.append(l)
    return p


WEAPONS = ("Bows", "Claws", "Crossbows", "Daggers", "Flails", "One Hand Axes", "One Hand Maces", "One Hand Swords", "Quarterstaves", "Sceptres", "Spears", "Staves", "Talismans", "Traps",
           "Two Hand Axes", "Two Hand Maces", "Two Hand Swords", "Wands", "Warstaves", "Fishing Rods", "Bucklers", "Shields", "Foci", "Quivers")


def wrong_place(text, slot):
    """Why a copied item can't be the one for this place ("" when it can)."""
    if len(text or "") > MOST:
        return "that isn't an item, it's far too long"
    m = re.search(r"^Item Class: ([^\r\n]{1,40})\r?$", text or "", re.M)
    if not m:
        return "there is no item on the clipboard"
    if m.group(1).strip() not in PLACES and m.group(1).strip() not in WEAPONS:
        return f"{m.group(1).strip()} can't be worn"
    cls, want = m.group(1).strip(), re.sub(r" (?:[123]|1 Swap|2 Swap)$", "", slot)
    is_ = PLACES.get(cls, "Weapon")
    if is_ == want:
        return ""
    one = is_ if cls in PLACES else cls[:-1] if cls.endswith("s") else cls
    a = lambda w: ("an " if w[:1] in "AEIOU" else "a ") + w
    return f"{a(one)} doesn't go there: this place is for {'an off hand' if slot == 'Weapon 2' else a(want)}"


def without_gear(xml):
    """The character of a Path of Building code with every item and jewel taken off: its passives, level, skills and campaign rewards stay."""
    from poe2_build import xml_tree
    root = xml_tree(xml)
    for part, tag in (("Items", "Slot"), ("Items", "SocketIdURL"), ("Tree", "Socket")):
        for e in (root.find(part).iter(tag) if root.find(part) is not None else ()):
            e.set("itemId", "0")
    return ET.tostring(root, encoding="unicode")


# ---------------------------------------------------------------------------------------------------------------
# what the skills need
# ---------------------------------------------------------------------------------------------------------------
def _gem(id_, gems):
    return gems.get(id_) or gems.get(id_.replace("/Gem/", "/Gems/")) or gems.get(id_.replace("/Gems/", "/Gem/"))


def skills_need(skills, data, level):
    """What a stage's skills ([(gem, its level or None, [support gems], how many or None)]) take: {"supports": {"Str": (how many, points)}, "spirit": [(skill, Spirit)], "open": [skills that
    take Spirit, or more of it, that nobody can say from the build], "gems": {"Int": points at the highest gem level he can use}, "gem_level": that level, "unknown": [gems without data]}.
    None when the build doesn't say its skills. The formulas are Path of Building's; a gem's own requirement is the game's at gem level 18 (137 Intelligence, 30 Dec 2026)."""
    gems = data.get("gems", {})
    if not skills or not gems:
        return None
    count, spirit, need, unknown, open_, at = {}, [], {}, [], [], None
    for id_, own, supports, many in skills:
        g, helps = _gem(id_, gems), []
        for s in supports:
            sg = _gem(s, gems)
            if sg is None:
                unknown.append(s.rsplit("/", 1)[-1][:60])
                continue
            helps.append(sg)
            for k, v in zip(ATTRIBUTES, sg["a"]):
                if v:
                    count[k] = count.get(k, 0) + 1
        if g is None:
            unknown.append(id_.rsplit("/", 1)[-1][:60])
            continue
        name, lv = g["n"].split(":")[0], None
        if level or own:
            lv = max([i for i, l in enumerate(g.get("lv") or data.get("levels") or [], 1) if l <= (level or 100)], default=None)
            if lv and own:
                lv = min(lv, own)
        sp = g.get("sp") or 0
        sp = (sp if isinstance(sp, int) else sp[min(lv or len(sp), len(sp)) - 1]) + sum(sg["sp"] for sg in helps if isinstance(sg.get("sp"), int))
        times = math.prod(1 + sg.get("m", 0) / 100 for sg in helps)
        sp = math.floor(sp * times + 0.5)
        if g.get("open") or g.get("each") and many is None:
            open_.append(name)
        n = many if g.get("each") and many else 1
        paid = max(0, n - g.get("free", 0))                                       # the first two Skeletal Warriors take none
        if sp * paid and not g.get("open"):
            spirit.append((f"{n} x {name}" if n > 1 else name, sp * paid))
        if lv and level:
            at = max(at or 0, lv)
            wants = (g.get("lv") or data["levels"])[lv - 1]
            for k, v in zip(ATTRIBUTES, g["a"]):
                n = math.floor((5 + (wants - 3) * 1.7) * (v / 100) ** 0.9 + 0.5) + 4 if v else 0                     # a half goes up (round() would take the even one)
                if n >= 8:
                    need[k] = max(need.get(k, 0), n)
    return {"supports": {k: (n, n * SUPPORT) for k, n in count.items()}, "spirit": spirit, "open": open_, "gems": need, "gem_level": at, "unknown": unknown}


# ---------------------------------------------------------------------------------------------------------------
# altogether
# ---------------------------------------------------------------------------------------------------------------
def _by(k, pieces, skills):
    """[(how much, who needs it)] of one attribute, the most first."""
    out = [(p.need[k], p.name) for p in pieces if p.need.get(k)]
    if skills and k in skills["supports"]:
        n, points = skills["supports"][k]
        out.append((points, f"{n} support gem{'s' if n != 1 else ''} ({SUPPORT} each)"))
    return sorted(out, key=lambda x: -x[0])


def fit(pieces, bare, skills, goals, level):
    """Everything together. bare: the character without gear ({"Fire": -45, ...}, a field he hasn't typed is missing), goals: his own from Upgrades (its Spirit is what stays free). level: his
    own, None when he hasn't said. For each of FIELDS "set", "total", "need", "miss" and "by" (who needs it). A total that can't be known is None, never 0: he hasn't typed his own number, or
    a line that can't be added up changes the answer ("odd"). "nothing": nothing is missing; "fits": and nothing is open either; "unknown": fields he has to fill in."""
    worn = [p for p in pieces if p.worn]
    r = {"set": {k: sum(p.got[k] for p in worn) for k in FIELDS}, "total": {}, "need": {}, "miss": {}, "by": {}, "level": (0, ""), "char": level, "skills": skills, "odd": []}
    r["max"] = {k: sum(p.got.get("Max" + k, 0) for p in worn) for k in RESISTANCES}
    spare, worse, better = goals.get("spare") or 0, set(), set()
    for p in worn:
        better |= p.may
        for line in p.left + p.some:
            fields, less = touches(line)
            (worse if less else better).update(fields)
            r["odd"].append(f"{p.name}{', only some of them' if line in p.some else ''}: {line}")
    spirit = (skills or {}).get("open")
    for k in FIELDS:
        have = bare.get(k)
        r["total"][k] = None if have is None or k in worse else have + r["set"][k]
        if k in ELEMENTS:
            need, by = goals.get(k, CAP) + spare, [(goals.get(k, CAP) + spare, "your own goal" if k in goals or spare else "what counts at most")]
        elif k == "Chaos":
            need, by = goals.get(k), [(goals[k], "your own goal")] if goals.get(k) is not None else []
        elif k == "Spirit":
            by = [(n, f"{s} {n}") for s, n in (skills["spirit"] if skills else [])] + ([(goals[k], f"{goals[k]} free, your own goal")] if goals.get(k) else [])
            need = sum(n for n, _w in by) or (0 if spirit else None)
            by = [(need, " + ".join(w for _n, w in by))] if need else []
        else:
            by = _by(k, pieces, skills) + ([(goals[k], "your own goal")] if goals.get(k) else [])
            by.sort(key=lambda x: -x[0])
            need = by[0][0] if by else None
        r["need"][k], r["by"][k] = need, by
        r["miss"][k] = None if need is None or r["total"][k] is None else max(0, need - r["total"][k])
        if r["miss"][k] and k in better:                                          # that line can close the gap: how much is missing isn't known
            r["miss"][k] = None
    r["level"] = max([(p.need.get("level", 0), p.name) for p in pieces], default=(0, ""), key=lambda x: x[0])
    r["unknown"] = [k for k in FIELDS if r["need"][k] is not None and bare.get(k) is None]
    r["lost"] = [p.name for p in pieces if p.unknown]
    r["nothing"] = not any(r["miss"].values()) and not (level and r["level"][0] > level)
    if spirit and r["miss"]["Spirit"] == 0:                                        # enough for what is known, but there is more
        r["miss"]["Spirit"] = None
    open_ = any(r["need"][k] is not None and r["miss"][k] is None for k in FIELDS)
    r["fits"] = bool(r["nothing"] and not open_ and not r["lost"] and level and skills and not skills["unknown"] and not spirit)
    return r


def highest(r):
    """{"Fire": 77}: what counts at most of each resistance that this set raises above 75%, never more than 90%."""
    return {k: min(90, CAP + int(v)) for k, v in r["max"].items() if v}


_WORD = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def _times(n, per):
    k = -int(-n // per)
    return _WORD.get(k, str(k))


def _plural(name):
    """"Greater Desert Runes", "Soul Cores of Tacati"."""
    return name.replace("Soul Core", "Soul Cores") if name.startswith("Soul Core") else name + "s"


def what(k, n):
    """"13% Fire Resistance", "13 Dexterity"."""
    return f"{n:.0f}% {k} Resistance" if k in RESISTANCES else f"{n:.0f} {LONG.get(k, k)}"


def _swap(k, r, pieces, used):
    """(piece, line) whose one elemental modifier a Flux can turn into k for sure: the only element among a rare's own modifiers, no k on it yet, the set has enough of it without, and it's still
    enough after the new roll (a tier is 5 wide)."""
    for p in pieces:
        single = [(m.group(1), l) for l in p.flux for m in [re.match(r"^\+\d{1,3}% to (Fire|Cold|Lightning|Chaos) Resistance$", _TAIL.sub("", l))] if m]
        others = [l for l in p.flux if re.search(r"resistances", l, re.I)]
        if not p.worn or id(p) in used or others or len([1 for e, _l in single if e in ELEMENTS]) != 1 or any(e == k for e, _l in single):
            continue
        e, l = next((e, l) for e, l in single if e in ELEMENTS)
        n = adds([l])[0][e]
        if r["total"][e] is not None and r["total"][e] - r["need"][e] - used.get(e, 0) >= n and n - 4 >= r["miss"][k]:
            used[id(p)], used[e] = True, used.get(e, 0) + n                     # what one Flux takes is gone for the next
            return p, _TAIL.sub("", l)
    return None


def help_lines(r, pieces):
    """What brings the missing numbers, one line for each."""
    out, used = [], {}
    short = [k for k in ELEMENTS if r["miss"][k]]
    over = {k: r["total"][k] - r["need"][k] for k in ELEMENTS if r["total"][k] is not None and r["total"][k] > r["need"][k]}
    if short and sum(over.values()) >= sum(r["miss"][k] for k in short):
        out.append(f"The elements together are enough: {' and '.join(f'{k} has {v:.0f}%' for k, v in over.items())} more than needed. "
                   f"On an item you still have to get, take {' or '.join(short)} instead of {' or '.join(over)}.")
    for k in FIELDS:
        n = r["miss"][k]
        if not n:
            continue
        ways = []
        hit = _swap(k, r, pieces, used) if k in ELEMENTS else None
        if hit:
            ways.append(f"a {FLUX[k]} on {hit[0].name}: its {hit[1]} is more than the set needs (the number rolls again inside its tier)")
        if k in RUNE and (r["char"] or 100) >= 30:                                # Greater Runes need level 30
            per = "%" if k in RESISTANCES else ""
            many = n > GIVES[k]
            ways.append(f"{_times(n, GIVES[k])} {_plural(RUNE[k]) if many else RUNE[k]} in {'free armour sockets' if many else 'a free armour socket'} ({GIVES[k]}{per}{' each' if many else ''})")
        if k in ATTRIBUTES:
            ways.append(f"{_times(n, PASSIVE)} attribute passive{'s' if n > PASSIVE else ''} ({PASSIVE}{' each' if n > PASSIVE else ''})")
        if k == "Spirit":
            ways.append("a modifier with Spirit on the amulet or body armour, or one skill less that reserves it")
        if ways:
            out.append(f"For {what(k, n)}: " + ", or ".join(ways) + ".")
    return out


def refund(level, data):
    """The gold for refunding one passive at this level, or None. An ascendancy passive costs five times as much, changing an attribute passive half."""
    gold = data.get("gold") or []
    return gold[level - 1] if level and 1 <= level <= len(gold) else None
