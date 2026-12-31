"""Price check: turn a copied item into a search on the official PoE2 trade site.

The trade site's own stat list (api/trade2/data/stats) maps each mod line ("+# to maximum Life") to a filter
id. It is downloaded once and cached for a week next to the config. A search opens in the browser as
https://www.pathofexile.com/trade2/search/poe2/<league>?q=<query>. Nothing is bought or listed; it only
opens a search page."""
import collections
import copy
import itertools
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import poe2_affixes as AX

STATS_URL = "https://www.pathofexile.com/api/trade2/data/stats"
SEARCH_URL = "https://www.pathofexile.com/trade2/search/poe2/{league}?q={q}"
CACHE_DAYS = 7
UA = "RollsOfExile (crafting helper; price check opens one search page)"
# The site has some stats twice: "(Local)" is the item's own (a bow's attack speed), the other one the character's (attack speed on gloves).
LOCAL_CLASSES = {"Body Armours", "Boots", "Gloves", "Helmets", "Shields", "Tower Shields", "Crest Shields", "Targes", "Bucklers", "Foci"}
WEAPON_CLASSES = {"Bows", "Claws", "Crossbows", "Daggers", "Flails", "One Hand Axes", "One Hand Maces", "One Hand Swords", "Quarterstaves", "Sceptres",
                  "Spears", "Staves", "Talismans", "Traps", "Two Hand Axes", "Two Hand Maces", "Two Hand Swords", "Wands"}
ARMOUR_OWN = re.compile(r"armour|evasion|energy shield|block chance", re.I)      # armour's own lines: not its attack speed or accuracy
TYPE_FOR_FLAG = {"fractured": "fractured", "desecrated": "desecrated", "crafted": "crafted", "rune": "rune",
                 "implicit": "implicit", "enchant": "enchant"}


OWN_MARK = {"Jewels": "jewel", "Charms": "charm", "Life Flasks": "flask", "Mana Flasks": "flask"}          # a few stats are there once more for these: "(Jewel)"
_MARK = re.compile(r"\s*\((local|global|jewel|charm|flask)\)$", re.I)


def own_lines(cls):
    """Which lines of this kind of item are its own for find_all(): "weapon", "armour" (its defences and block), "jewel", "charm", "flask" (the few the site marks) or ""
    (none: jewellery, quivers)."""
    return "weapon" if cls in WEAPON_CLASSES else "armour" if cls in LOCAL_CLASSES else OWN_MARK.get(cls, "")


def _norm(text):
    """Mod text without numbers, sign or the site's mark: the trade list writes "# to maximum Life" for "+12 to ..."."""
    return re.sub(r"[+-](?=#)", "", _MARK.sub("", AX.template(text)))


def load_stats(cache_path, fetch=True, now=None):
    """The trade stat list as {"entries": [{"id", "text", "type"}...]}: from the cache if under a week old,
    else downloaded (and cached). Raises on no cache and no download."""
    now = now or time.time()
    cached = None
    try:
        with open(cache_path, "r", encoding="utf-8") as f:
            cached = json.load(f)
        if now - cached.get("fetched", 0) < CACHE_DAYS * 86400 or not fetch:
            return cached
    except Exception:
        pass
    if not fetch:
        raise ValueError("No trade stat list yet.")
    try:
        req = urllib.request.Request(STATS_URL, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = json.loads(r.read().decode("utf-8"))
        data = parse_stats(raw)
        data["fetched"] = now
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return data
    except Exception:
        if cached:
            return cached                     # old list beats none
        raise


def parse_stats(raw):
    """The trade API answer ({"result": [{"id": "explicit", "entries": [...]}]}) as a flat entry list."""
    out = []
    for group in raw.get("result", []):
        for e in group.get("entries", []):
            if e.get("id") and e.get("text"):
                out.append({"id": e["id"], "text": e["text"], "type": e.get("type") or group.get("id", "")})
    return {"entries": out}


def loose(text):
    """The words of a line without its numbers, "an", plural endings and which way it goes: the trade site writes "an additional Shrine" for "(1-2) additional Shrines"."""
    text = re.sub(r"\(gold piles\)|\s*[—–-]\s*unscalable value$", "", text.lower().strip())
    text = re.sub(r"\([-+\d.]+-[-+\d.]+\)|#|\d+", " ", text)
    text = re.sub(r"\b(reduced|increased)\b", "more", re.sub(r"\b(slower|faster)\b", "faster", text))
    words = [re.sub(r"(x|ss|ch|sh)es$", r"\1", re.sub(r"ies$", "y", w)) for w in re.findall(r"[a-z]+", text) if w not in ("a", "an")]
    return tuple(re.sub(r"(?<=[a-z]{3})s$", "", w) for w in words)


OVERSEER = ("of compartments", "of worship", "of crystals", "of wisps")        # an Overseer Tablet's own Strongboxes, Shrines, Essences and Spirits, by the name in front of them


class StatIndex:
    def __init__(self, data):
        self.by = {}                              # (type, template) -> [entries]
        for e in data.get("entries", []):
            self.by.setdefault((e["type"], _norm(e["text"])), []).append(e)
        self.overseer = {e["id"] for e in data.get("entries", []) if "Powerful Map Boss" in e["text"]}          # how the site knows them: "Areas with Powerful Map Bosses contain ..."
        self._more_than_one()

    def _more_than_one(self):
        """A tablet's "Map contains an additional Strongbox" and "... # additional Strongboxes" are two stats on the site, and which one a tablet has doesn't show in its words: the one in the singular is
        the Overseer Tablet's own (17.8 Chaos on 30 Dec 2026, the other 0.1). So both of them stand for both, and a search takes either, or the right one when the item says which it is (whose)."""
        one, more = _norm("Map contains an additional "), _norm("Map contains # additional ")
        for (kind, t), entries in list(self.by.items()):
            if t.startswith(one):
                other = next((o for o in (more + t[len(one):] + end for end in ("es", "s", "")) if (kind, o) in self.by), None)
                if other:
                    both = entries + [e for e in self.by[(kind, other)] if e["id"] not in {x["id"] for x in entries}]
                    self.by[(kind, t)] = self.by[(kind, other)] = both

    def whose(self, ids, own):
        """Of these ids those of the Overseer Tablet's own modifier (own), or those every tablet can have. All of them when that leaves none."""
        return [i for i in ids if (i in self.overseer) == bool(own)] or list(ids)

    def find_all(self, line, kind="explicit", local=False):
        """Every filter id that can stand for one mod line ([] if none). local: what own_lines() says, or True: prefer
        a "(Local)" stat. The live list has some texts twice with no "(Local)" mark (e.g. local and global
        "#% increased Critical Hit Chance"); then all of them come back and the search takes any one."""
        t = _norm(line)
        cands = [(c["id"], (_MARK.search(c["text"]) or ["", ""])[1].lower()) for c in self.by.get((kind, t)) or self.by.get(("explicit", t)) or ()]
        own = local if local in OWN_MARK.values() else "local" if local and (local != "armour" or ARMOUR_OWN.search(line)) else None
        return ([i for i, mark in cands if mark == own] or [i for i, mark in cands if mark in ("", "global")]
                or [i for i, mark in cands if mark != "local"] or [i for i, _mark in cands])

    def other_words(self, line, kind="explicit", local=False):
        """(ids, sign) for a line the site only has in other words: "15% reduced ..." is -15 of "#% increased ..." there (sign -1; its own items say so,
        25 Dec 2026), "Loads 2 additional bolts" stands under "Loads an additional bolt". ([], 1): it doesn't have it."""
        less = self.find_all(re.sub(r"\breduced\b", "increased", line, count=1), kind, local) if re.search(r"\breduced\b", line) else []
        one = re.sub(r"\bUses\b", "Use", re.sub(r"\b\d+ additional (\w+)s\b", r"an additional \1", line))
        return (less, -1) if less else (self.find_all(one, kind, local) if one != line else [], 1)

    def loosely(self, line):
        """(ids, sign) for a modifier of a tablet by its words alone (loose): the site writes "Rare Chest" for "2 additional Rare Chests", "Gold found in Map (Gold Piles)", and "20% reduced" as -20 of "#% increased"."""
        if not hasattr(self, "_loose"):
            self._loose = {}
            for (kind, _t), entries in self.by.items():
                for e in entries if kind == "explicit" else ():
                    self._loose.setdefault(loose(e["text"]), []).append(e)
        got = self._loose.get(loose(line), [])
        less = lambda text: bool(re.search(r"\b(reduced|slower|less)\b", text, re.I))
        return list(dict.fromkeys(e["id"] for e in got)), -1 if got and less(line) and not less(got[0]["text"]) else 1

    def find(self, line, kind="explicit", local=False):
        """The first filter id for one mod line, or None."""
        ids = self.find_all(line, kind, local)
        return ids[0] if ids else None


_ROLLS = re.compile(r"\(-?[\d.]+-[\d.]+\)")       # what it could have rolled: 175(170-179)%


def line_value(line):
    """The rolled number of a line: '175(170-179)% ...' -> 175; 'Adds 10(8-12) to 20(18-22) ...' -> 15 (the trade
    site compares the average for two-number lines). None if the line has no number."""
    t = _ROLLS.sub("", line)
    nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", t)]
    if not nums:
        return None
    return sum(nums[:2]) / len(nums[:2]) if len(nums) >= 2 and " to " in t else nums[0]


def _asked(lines, index, local, named=None, turned=None):
    """({(ids, kind): the lines that are this stat there}, the ones the site doesn't know) for [(line, kind)]. A stat on two mods is one line there, with the sum, and that is what it compares;
    a fractured, desecrated or crafted one is a line of its own (771 real listings, 25 Dec 2026). named: {line: the names in front of its modifiers, in their order} of a tablet. turned: gets the ids
    of stats the site counts the other way round."""
    asked, unknown, turned = {}, [], set() if turned is None else turned
    for line, kind in lines:
        kind = "fractured" if "(fractured)" in line.lower() else kind
        ids = tuple(index.find_all(line, kind, local))
        if not ids and named and line in named:              # a tablet's modifier that the site has in other words
            other, sign = index.loosely(line)
            ids = tuple(other)
            if sign < 0:
                turned.add(ids)
        if named and named.get(line):
            ids = tuple(index.whose(ids, named[line].pop(0) in OVERSEER))
        if ids:
            asked.setdefault((ids, kind), []).append(line)
        else:
            unknown.append(line)
    return asked, unknown


def _total(lines):
    """(what these lines of one stat give together, the decimals they show), never more than the item has. The game counts some stats per minute and shows them per second, rounded: "0.52" is 31
    a minute, 0.5167 (its tiers of 0.3-0.35, 0.37-0.42, 0.43-0.48 and 0.5-0.55 are 18-21, 22-25, 26-29 and 30-33). So a number with decimals counts as half of its last digit less."""
    total, most = 0, 0
    for line in lines:
        shown = _ROLLS.sub("", line)
        digits = 2 if re.search(r"\d\.\d\d|\b0\.\d", shown) else 1 if re.search(r"\d\.\d|per second", shown, re.I) else 0
        total, most = total + (line_value(line) or 0) - (0.5 / 10 ** digits if digits else 0), max(most, digits)
    return total, most


def _filters(ids, v, digits=2):
    """One stat as filters, one for each of its ids: at least v, rounded down to so many decimals. Nothing or less: it only has to be there."""
    least = math.floor(v * 10 ** digits + 1e-6) / 10 ** digits
    return [{"id": sid, "disabled": False, **({"value": {"min": int(least) if least == int(least) else least}} if v > 0 else {})} for sid in ids]


def build_query(text, index, pct=90, category_weapon=False, own_base=False):
    """(query dict, used lines, skipped lines) for the copied item text. Each stat becomes an "and" filter with
    min = pct% of what the item's mods give of it together (rounded down, a stat with decimals to its decimals; nothing
    or less: no minimum). used: one line for each stat. category_weapon: it's a weapon, also when its kind isn't in WEAPON_CLASSES yet.
    own_base: only this base. Otherwise a rare or magic item is held against all of its kind (by_kind)."""
    info = AX.parse_item(text)
    local = own_lines(info.get("item_class")) or ("weapon" if category_weapon else "")
    filters, either, used, lines = [], [], [], []
    unique = (info.get("rarity") or "").lower() == "unique"
    if info.get("advanced") and info.get("blocks"):
        for b in info["blocks"]:
            flag = next((TYPE_FOR_FLAG[f] for f in str(b.get("flags", "")).lower().split() if f in TYPE_FOR_FLAG),
                        "explicit")
            lines += [(l, flag) for l in b["lines"]]
    elif info.get("other"):                       # uniques (and implicits) with Advanced Mod Descriptions on
        for b in info["other"]:
            kind = "implicit" if b["affix"].lower() == "implicit" else "explicit"
            lines += [(re.sub(r"\s*[—–-]\s*Unscalable Value$", "", l), kind) for l in b["lines"]]
    else:                                         # copied without details: the mark behind a line says what it is
        bare = lambda l: re.sub(r"\s*\((?:" + "|".join(TYPE_FOR_FLAG) + r")\)\s*$", "", l, flags=re.I)
        for l in _mod_lines(info, lambda l: index.find_all(bare(l), "explicit", local)):
            flag = (re.search(r"\(([a-z]+)\)\s*$", l.lower()) or ["", ""])[1]
            if flag not in ("implicit", "rune", "enchant"):      # the base's own line and what's in the sockets aren't mods; enchantments come below
                lines.append((bare(l), TYPE_FOR_FLAG.get(flag, "explicit")))
    have = {l for l, _k in lines}
    for raw in (text or "").replace("\r", "").split("\n"):        # enchantments (Vaal corruption and others)
        s = raw.strip()
        if re.search(r"\(enchant\)\s*$", s, re.I):
            s = re.sub(r"\s*\(enchant\)\s*$", "", s, flags=re.I)
            if s not in have:
                lines.append((s, "enchant"))
    named, turned = {}, set()
    for b in info.get("blocks") or [] if info.get("item_class") == "Tablet" else []:
        for l in b["lines"]:
            named.setdefault(l, []).append((b["name"] or "").strip().lower())
    asked, skipped = _asked(lines, index, local, named, turned)
    for (ids, kind), same in asked.items():
        v, digits = _total(same)
        ranges, pct_ = re.findall(r"\((-?[\d.]+)-[\d.]+\)", same[0]), pct
        if kind == "fractured" and len(same) == len(ranges) == 1 and 0 < float(ranges[0]) <= v and not digits:
            v, pct_ = float(ranges[0]), 100               # a fractured stat stays in its own tier: +49(47-50) at 90% would be 44, a tier lower and worth a lot less
        share = 100 if not digits and v < 10 else pct_        # "+3 to Level of all Spell Skills": 2 would be the tier below
        group = _filters(ids, v * share / 100, digits if share < 100 else 2)
        if ids in turned:                                     # "20% reduced" is -20 of "#% increased" there: at most that
            group = [dict(f, value={"max": -f["value"]["min"]}) if "value" in f else f for f in group]
        if len(group) == 1:
            filters += group
        else:                                     # same text, several ids: any one of them (trade "count" group)
            either.append({"type": "count", "value": {"min": 1}, "filters": group})
        used.append(same[0])
    q = {"query": {"status": {"option": "online"}, "stats": [{"type": "and", "filters": filters}] + either},
         "sort": {"price": "asc"}}
    base = _base_type(info, text)
    if base:
        q["query"]["type"] = base
    if unique and info.get("name"):
        q["query"]["name"] = info["name"]           # the unique itself, by name
    elif (info.get("rarity") or "").lower() in ("rare", "magic"):
        if base and not own_base:
            q = by_kind(q, info.get("item_class"), base)
        n = sum("fractured" in str(b.get("flags") or "").lower() for b in info.get("blocks") or []) or sum(k == "fractured" for _l, k in lines)
        q = fractures(q, n, bool(info.get("blocks")) or n == 1)           # copied without details a mod with two lines looks like two
        marks = {l.strip() for l in (text or "").splitlines()}
        own = {"corrupted": bool(marks & {"Corrupted", "Twice Corrupted"}), "mirrored": "Mirrored" in marks, "sanctified": "Sanctified" in marks}
        q["query"].setdefault("filters", {}).setdefault("misc_filters", {"filters": {}})["filters"].update({k: {"option": str(v).lower()} for k, v in own.items()})       # corrupted with corrupted
        q = quality_at_most(q, info.get("item_class"), own_quality(text))
        if info.get("blocks") and (info.get("rarity") or "").lower() == "rare" and not own_base:
            q = a_base(q, info.get("item_class"), len(info["blocks"]))
    return q, used, skipped


_bases = {}                                       # {item type: the names of its bases}, read once


def bases():
    """{item type: [the names of its bases]}"""
    if not _bases:
        with open(AX.pool_path(), encoding="utf-8") as f:
            _bases.update({cls: [b[0] for b in rows] for cls, rows in json.load(f)["bases"].items()})
    return _bases


def _base_type(info, text):
    """The item's base, or None when it isn't known. A rare or unique has it on a line of its own, any other one in its name: "Virile Ruby Ring of the Yeti", "Superior Ruby Ring"."""
    lines = [l.strip() for l in (AX.plain_copy(text) or "").splitlines() if l.strip()]                   # (without the sentence above the name of an item your character can't use)
    rarity, name = (info.get("rarity") or "").lower(), lines[2].removeprefix("Superior ") if len(lines) > 2 else ""
    if rarity in ("rare", "unique") and len(lines) > 3 and not lines[3].startswith("--"):
        return lines[3]
    mods = [b["name"] for b in info["blocks"]]
    if rarity == "normal" or "Unidentified" in lines or mods and all(m in name for m in mods):          # copied with details the game says which words are its mods': what is left is the base,
        for m in mods:                                                                                  # also one that is newer than our data
            name = name.removeprefix(m + " ").removesuffix(" " + m)
        return name or None
    base = max((b for b in bases().get(info.get("item_class"), ()) if b in name), key=len, default="")
    return base if " " in base or base and name.split(base)[0].count(" ") < 2 else None                 # "Ring" is one, too: not in "Virile Unheard-of Ring"


def _mod_lines(info, known=lambda l: False):
    """Without advanced headers: lines after the last section that look like mods: they have a number, or the trade site's list has them (known)."""
    out = []
    for l in info.get("lines", []):
        if ":" in l or l.startswith("{") or not re.search(r"\d", l) and not known(l):
            continue
        out.append(l)
    return out


def search_url(query, league):
    return SEARCH_URL.format(league=urllib.parse.quote(league or "Standard"),
                             q=urllib.parse.quote(json.dumps(query, separators=(",", ":"))))


# the trade site's names of the item types
CATEGORY = {"Rings": "accessory.ring", "Amulets": "accessory.amulet", "Belts": "accessory.belt", "Helmets": "armour.helmet", "Body Armours": "armour.chest",
            "Gloves": "armour.gloves", "Boots": "armour.boots", "Quivers": "armour.quiver", "Foci": "armour.focus", "Bucklers": "armour.buckler",
            "Tower Shields": "armour.towershield", "Crest Shields": "armour.crestshield", "Targes": "armour.targe", "Bows": "weapon.bow",
            "Crossbows": "weapon.crossbow", "Traps": "weapon.trap", "Talismans": "weapon.talisman", "Quarterstaves": "weapon.warstaff",
            "Staves": "weapon.staff", "Two Hand Swords": "weapon.twosword", "Two Hand Axes": "weapon.twoaxe", "Two Hand Maces": "weapon.twomace",
            "One Hand Swords": "weapon.onesword", "Spears": "weapon.spear", "Flails": "weapon.flail", "One Hand Axes": "weapon.oneaxe",
            "One Hand Maces": "weapon.onemace", "Sceptres": "weapon.sceptre", "Wands": "weapon.wand", "Daggers": "weapon.dagger", "Claws": "weapon.claw"}
JEWELLERY = ("Rings", "Amulets", "Belts")
_defs = {}                                       # {base: its own {"ar", "ev", "es"}}, read once


def defences(base):
    """{"ar"/"ev"/"es": what the base itself has}, {} for one without any or an unknown one."""
    if not _defs:
        try:
            with open(os.path.join(os.path.dirname(AX.pool_path()), "PoE2_base_stats.json"), encoding="utf-8") as f:
                _defs.update({name: {k: v for k, v in (b.get("def") or {}).items() if k in ("ar", "ev", "es") and v} for name, b in json.load(f).items()})
        except (OSError, ValueError):
            pass
    return _defs.get(base) or {}


FRACTURES, EMPTY = "pseudo.pseudo_number_of_fractured_mods", {"prefix": "pseudo.pseudo_number_of_empty_prefix_mods", "suffix": "pseudo.pseudo_number_of_empty_suffix_mods"}


def fractures(query, n, sure=True):
    """The same search for items with n fractured mods and no more: a fracture is what costs the most, and a second one on a dead stat ruins it (the owner, 27 Dec 2026: Spirit and Trap
    Skills from 10 Exalted Orbs, with the Spirit fractured from 15 Divine). sure=False: at least one. For none the site needs its own switch: "# Fractured Modifiers" with at most 0 finds
    nothing at all (tried on the site, 27 Dec 2026)."""
    q = json.loads(json.dumps(query))
    if n:
        group = q["query"]["stats"][0]
        group["filters"] = [f for f in group["filters"] if f["id"] != FRACTURES]          # another number asked before doesn't stay
        q["query"].get("filters", {}).get("misc_filters", {}).get("filters", {}).pop("fractured_item", None)
        group["filters"].append({"id": FRACTURES, "disabled": False, "value": {"min": n, "max": n} if sure else {"min": 1}})
    else:
        q["query"].setdefault("filters", {}).setdefault("misc_filters", {"filters": {}})["filters"]["fractured_item"] = {"option": "false"}
    return q


def with_fracture(query, held):
    """The search for the finished item, for one that also has a certain mod fractured (held: the search for that one alone)."""
    q = json.loads(json.dumps(query))
    q["query"]["stats"] = json.loads(json.dumps(held["query"]["stats"])) + [g for g in q["query"]["stats"] if g["filters"]]
    q["query"]["filters"]["misc_filters"]["filters"].pop("fractured_item", None)
    return q


EMPTY_ANY = "pseudo.pseudo_number_of_empty_affix_mods"
_QUALITY = re.compile(r"^Quality(?: \([^)]*\))?:\s*\+?(\d+)%", re.M)


def own_quality(text):
    """The quality in % on a copied item, 0 without."""
    own = _QUALITY.search(text or "")
    return int(own.group(1)) if own else 0


def quality_at_most(query, cls, own):
    """The same search without items that have more quality than this one. On amulets, rings and belts quality raises the numbers of the mods: a T2 roll with 20% looks like a T1 and is
    worth a lot less (the owner, 27 Dec 2026). Armour and weapons: the site counts their defences and damage at full quality anyway.
    One with quality is held against all of them: the site's "at most 20" finds only those that have some (tried on the site, 27 Dec 2026: 36 amulets, 1,206 more without quality)."""
    if cls not in JEWELLERY:
        return query
    q = json.loads(json.dumps(query))
    kind = q["query"].setdefault("filters", {}).setdefault("type_filters", {"filters": {}})["filters"]
    if int(own) > 0:
        kind.pop("quality", None)
    else:
        kind["quality"] = {"max": 0}
    return q


def a_base(query, cls, mods):
    """The same search for a base to craft on: a rare with three mods or fewer is one, because there's nothing to take off first, and that costs more than a full item with the same stats
    (the owner, 27 Dec 2026). Not for jewels and the like, which hold fewer mods."""
    if cls not in CATEGORY or not 0 < mods <= 3:
        return query
    q = json.loads(json.dumps(query))
    q["query"]["stats"][0]["filters"].append({"id": EMPTY_ANY, "disabled": False, "value": {"min": 6 - mods}})
    return q


def with_room(query, room):
    """The same search for items with at least as many open slots: {"prefix": n, "suffix": n}."""
    q = json.loads(json.dumps(query))
    q["query"]["stats"][0]["filters"] += [{"id": EMPTY[k], "disabled": False, "value": {"min": n}} for k, n in room.items() if n > 0]
    return q


def by_kind(query, cls, base):
    """The same search for everything of the item's kind instead of for its one base (the owner, 27 Dec 2026): an amulet is any amulet, an energy shield body armour is
    every body armour with energy shield (at least 1) and no armour or evasion (at most 0). Not for weapons: what they do comes from the base. Nor for a base without
    defences or one we don't know: those keep their name."""
    have = defences(base)
    if "type" not in query["query"] or cls not in CATEGORY or not (cls in JEWELLERY or cls == "Quivers" or cls in LOCAL_CLASSES and have):
        return query
    q = json.loads(json.dumps(query))
    q["query"].pop("type")
    filters = q["query"].setdefault("filters", {})
    filters.setdefault("type_filters", {"filters": {}})["filters"]["category"] = {"option": CATEGORY[cls]}
    if cls in LOCAL_CLASSES:
        filters["equipment_filters"] = {"filters": {k: {"min": 1} if k in have else {"max": 0} for k in ("ar", "ev", "es")}}
    return q


def by_dps(query, cls, filters):
    """The same search for every weapon of the type that does as much damage a second, whatever its base (filters: poe2_dps.filters). The site counts them all at 20% quality
    (28 Dec 2026). It has "dps", "pdps" (physical) and "edps" (elemental), beside the defences."""
    q = json.loads(json.dumps(query))
    q["query"].pop("type", None)
    f = q["query"].setdefault("filters", {})
    f.setdefault("type_filters", {"filters": {}})["filters"]["category"] = {"option": CATEGORY[cls]}
    f.setdefault("equipment_filters", {"filters": {}})["filters"].update(filters)
    return q


def looked_for(cls, base):
    """What by_kind() has a search look for, in words."""
    return base if "type" in by_kind({"query": {"type": base}}, cls, base)["query"] else f"{base} or another base of its kind"


# ---------------------------------------------------------------------------------------------------------------
# market prices (Craft planner: is crafting worth it?)
# ---------------------------------------------------------------------------------------------------------------
TRADE_API = "https://www.pathofexile.com/api/trade2"
TRADE_UA = "RollsOfExile/{ver} (+https://github.com/Tooshort14/RollsOfExile)"
# trade currency ids -> lowercase poe.ninja names (prices in Divine Orbs in the app's orb_prices)
TRADE_CURRENCY = {"regal": "regal orb", "alch": "orb of alchemy", "annul": "orb of annulment", "vaal": "vaal orb",
                  "aug": "orb of augmentation", "transmute": "orb of transmutation", "mirror": "mirror of kalandra",
                  "chance": "orb of chance", "gcp": "gemcutter's prism", "artificers": "artificer's orb"}


class RateLimited(Exception):
    pass


class TooComplex(Exception):
    """The site won't take a search with so many parts from somebody who isn't logged in. floor: what the thing costs at least (the site's price), when smaller searches showed that much."""
    floor = None


def tier_line(mod_text):
    """A tier's text at its lowest roll: '(170-179)% increased ...' -> '170% increased ...'; hybrid mods
    ('a / b') -> two lines."""
    return [re.sub(r"\((-?[\d.]+)-(-?[\d.]+)\)", r"\1", part).strip() for part in mod_text.split(" / ")]


def finished_item_text(cls, base, ilvl, lines):
    """Item text for a made-up rare with these mod lines, so build_query can turn it into a trade search."""
    return (f"Item Class: {cls}\nRarity: Rare\nMarket Check\n{base}\n--------\nItem Level: {ilvl}\n--------\n"
            + "\n".join(lines) + "\n")


# How large "any 3 of these" may get, groups and filters together. Without a login the site refuses what is too complex for it, and nobody knows where that begins: 9 filters in two groups
# beside 8 of its other ones went through (25 Dec 2026). SMALLER: with the search's own filters fewer parts than that one had. From the first refusal on the app stays there (_pl_market)
MOST, SMALLER = 20, 14
WORK = 5000               # any_of() looks at so many (ways to have enough) x (sums there can be on the lines); above that it leaves out a stat, which keeps as many ways as the long way round
_ones = getattr(int, "bit_count", None) or (lambda n: bin(n).count("1"))                # (Python 3.9 has no bit_count)


def _sums(stats):
    """What some stats give together: {line: number}."""
    out = {}
    for s in stats:
        for line, v in s.items():
            out[line] = out.get(line, 0) + v
    return {line: max(0, v) for line, v in out.items()}                 # less than nothing: it only has to be there


def holds(groups, item):
    """Whether the groups of any_of() find an item with these numbers: {line: number}."""
    return all(sum(line in item and (v <= 0 or item[line] >= v) for line, v in filters) >= least for least, filters in groups)


def _over(a, b):
    return all(x >= y for x, y in zip(a, b))


def _misses(good, top):
    """The largest items, up to top, that aren't over any of the good ones: whatever isn't as good is one of these or less."""
    near = {top}
    for g in good:
        hit = {m for m in near if _over(m, g)}
        new = {m[:i] + (x - 1,) + m[i + 1:] for m in hit for i, x in enumerate(g) if x}
        near -= hit
        near |= {m for m in new if not any(_over(o, m) for o in near) and not any(o != m and _over(o, m) for o in new)}
    return sorted(near)


def any_of(stats, need, most=MOST):
    """How to ask the site for an item as good as one with any `need` of these stats ([{line: number}]): [(at least so many, [(line, number)])], groups that all have to hold.
    As good: on every line its number reaches what some `need` of the stats give together. One group can't say that when a line belongs to two stats or a stat has two lines: 155% increased
    Physical Damage would count for that stat and for the one with 65% and accuracy. So it takes several groups: each lets every way to have `need` stats through (`good`), and together they
    stop every item that just misses all of them (`near`). No group has a stat twice (nobody knows whether the site would count it twice). Is that larger than `most`, it gives up ways, those
    that stand for the fewest choices first: then an item as good can be missed, but one that isn't is never found."""
    if need == len(stats):                        # all of them: one group
        return [(len(_sums(stats)), list(_sums(stats).items()))]
    plain = _sums(s for s in stats if len(s) == 1 and sum(min(s) in o for o in stats) == 1)              # one line, and nobody else's: only how many of these it has matters
    rest = [s for s in stats if not s.keys() <= plain.keys()]
    ways = [(need - n, _sums(some)) for n in range(max(0, need - len(plain)), min(need, len(rest)) + 1) for some in itertools.combinations(rest, n)]
    lines = sorted({l for _n, way in ways for l in way})
    steps = [sorted({way[l] for _n, way in ways if l in way}) for l in lines]
    # an item from here on: how many of the plain ones it has, then the step it reaches on each line
    good = {(n, *(step.index(way[l]) + 1 if l in way else 0 for l, step in zip(lines, steps))) for n, way in ways}
    good = sorted(g for g in good if not any(g != o and _over(g, o) for o in good))
    if len(good) * math.prod(len(step) + 1 for step in steps) > WORK:    # ten stats that nearly all share lines: without the one that has the most
        out = max(rest, key=len)
        return any_of([s for s in stats if s is not out], need, most)
    items = good + _misses(good, (len(plain), *map(len, steps)))
    # a set of items from here on: a number with a bit for each, those of the good ones first
    everyone, fine = (1 << len(items)) - 1, (1 << len(good)) - 1
    bad = everyone ^ fine
    who = lambda i, least: sum(1 << k for k, x in enumerate(items) if x[i] >= least)
    # every group there can be: (who has one of its filters, who has two ..., the filters on lines, the size, the plain stats in it). Of those it has all, or all but k, once for each choice
    made = []
    for k in range(len(plain) + 1):
        picks = list(itertools.combinations(plain.items(), len(plain) - k))
        size = sum(1 + sum(len(l) for l, _v in pick) for pick in picks)
        if k in (0, len(plain)) or size + len(picks) <= most:            # all or none of them, always: with those one way at least can be asked for, however small `most` is
            made.append(([who(0, k + n) for n in range(1, len(plain) - k + 1)], (), size, picks))
    for i, (line, step) in enumerate(zip(lines, steps), 1):
        filters = [((line, v), who(i, n)) for n, v in enumerate(step, 1)]
        made += [([a | b & has for a, b in zip(met + [0], [everyone] + met)], more + (f,), size + len(line) * len(picks), picks)
                 for met, more, size, picks in made if size + len(line) * len(picks) <= max(most, 1 + len(line)) for f, has in filters]
    groups = {}                                   # the smallest one of those that stop the same items
    for met, more, size, picks in made:
        for least, has in enumerate(met, 1):
            stops = everyone & ~has
            if stops & bad and size < groups.get(stops, (math.inf,))[0]:
                groups[stops] = size, least, more, picks
    groups = dict(sorted(groups.items(), key=lambda g: g[1][0]))         # the small ones first

    def cover(free):
        """(how many of the near ones none of these [(what it stops, size)] stops, the size, which): enough of them to stop all others, one after the other. The one that stops the most, or the
        most for its size: now this, now that comes out smaller."""
        can, found = 0, []
        for stops, _size in free:
            can |= stops
        for by_size in (0, 1):
            left, got, total = can & bad, [], 0
            while left:
                top = 0
                for stops, size in free:
                    n = _ones(stops & left) / size ** by_size
                    if n > top:
                        top, one = n, (stops, size)
                left, got, total = left & ~one[0], got + [one[0]], total + one[1]
            found.append((total, got))
        return (_ones(bad & ~can), *min(found))
    lost = 0                                      # the ways it gives up
    while True:
        costs = collections.defaultdict(list)     # {the ways that a group would cost on top: such groups}
        for stops, (size, *_what) in groups.items():
            costs[stops & fine & ~lost].append((stops, size))
        left, (missing, size, got) = [k for k in range(len(good)) if not lost >> k & 1], cover(costs[0])
        if len(left) == 1 or not missing and size <= most:
            return [(least, list(pick) + list(more)) for stops in got for _size, least, more, picks in [groups[stops]] for pick in picks]
        choices = [math.comb(len(plain), good[k][0]) for k in left]
        lost |= 1 << min((cover(costs[0] + costs[1 << k])[:2], k) for k, n in zip(left, choices) if n == min(choices))[1]


def finished_query(cls, base, ilvl, target_lines, need, index, local, most=None, own_base=False):
    """(query, used lines, what it leaves out) for the finished item: the base, and the chosen stats at the lowest accepted tier's lowest roll, what they give together on each line.
    need < number of stats: as good as with any `need` of them (any_of). Left out: lines the site doesn't know, and ways that were too much for one search. The query is None when the site
    knows fewer than `need` of the stats: without one of them it would find worse items, so nobody can say what a finished one costs."""
    kind = own_lines(cls) or ("weapon" if local else "")
    q, used, skipped = build_query(finished_item_text(cls, base, ilvl, [l for g in target_lines for l in g]), index, 100, local, own_base)
    stats = [_asked([(l, "explicit") for l in g], index, kind) for g in target_lines]
    stats = [{ids: _total(same)[0] for (ids, _kind), same in s.items()} for s, unknown in stats if s and not unknown]          # (with half of it unknown it would find anything with the other half)
    if len(stats) < need:
        return None, used, skipped
    if need < len(target_lines):
        groups, ways = any_of(stats, need, most or MOST), list(itertools.combinations(stats, need))
        q["query"]["stats"] = [{"type": "count", "value": {"min": least}, "filters": [f for ids, v in filters for f in _filters(ids, v)]} for least, filters in groups]
        lost = sum(not holds(groups, _sums(way)) for way in ways)
        if lost:
            skipped.insert(0, f"{lost} of the {len(ways)} ways to have {need} of these stats (too much for one search), so there may be a cheaper one")
    q["query"].setdefault("filters", {}).setdefault("type_filters", {"filters": {}})["filters"]["rarity"] = {"option": "nonunique"}
    q["query"]["filters"].setdefault("misc_filters", {"filters": {}})["filters"].update(CLEAN)
    q["query"]["status"] = {"option": MARKET_STATUS}
    return q, used, skipped


def plan_query(cls, base, ilvl, must, some, need, index, local):
    """(query, why there is none, what it leaves out) for an item with all of the `must` stats and any `need` of the `some`, each a list of its lines."""
    parts, left = [], []
    if must:
        q, _used, skipped = finished_query(cls, base, ilvl, must, len(must), index, local)
        if q is None or skipped:
            return None, f"the trade site can't search for {(skipped or ['one of these stats'])[0]}", []
        parts.append(q)
    if some and need > 0:
        q, _used, left = finished_query(cls, base, ilvl, some, min(need, len(some)), index, local)
        if q is None:
            return None, f"the trade site can't search for {(left or ['one of these stats'])[0]}", []
        parts.append(q)
    if not parts:
        return None, "no stats chosen", []
    ids = [{f["id"] for g in q["query"]["stats"] for f in g["filters"]} for q in parts]
    if len(ids) == 2 and ids[0] & ids[1]:            # the site adds up both, so asked for one by one it would find worse items
        return None, "two of these stats are one line on the trade site", []
    parts[0]["query"]["stats"] = [g for q in parts for g in q["query"]["stats"] if g["filters"]]
    return parts[0], "", left


# market checks count instant-buyout listings: almost everything for sale sits in an offline merchant tab, so
# "online" finds next to nothing (live check 2026-12-18: 0 white Biostatic Rings online)
MARKET_STATUS = "securable"
MIN_SELLERS = 3           # fewer different sellers than this: a price is shown as rough, never as a market price


def one_per_seller(query):
    """A copy of a trade query with the site's "collapse listings by account" switch on, so each seller shows once
    (their cheapest copy, as searches sort by price). Exiled Exchange 2 uses the same switch. The app still keeps
    one price per seller itself (TradeClient.prices), so a seller with ten copies is one price either way."""
    q = json.loads(json.dumps(query))
    tf = q.setdefault("query", {}).setdefault("filters", {}).setdefault("trade_filters", {})
    tf.setdefault("filters", {})["collapse"] = {"option": "true"}
    return q


_COMMON = re.compile(r"chaos|exalted|divine")


def looks_price_fixed(prices, full=8):
    """Exiled Exchange 2's check: the cheapest listings fill the page, but few are priced in Chaos, Exalted or
    Divine (or under 30 Augmentation, Regal or Transmutation Orbs). Sellers who list in odd currencies they won't
    really trade at can make an item look cheap (price fixing). False for a short page."""
    if len(prices) < full:
        return False
    common = 0
    for p in prices:
        cur = str((p or {}).get("currency") or "").lower()
        try:
            amt = float((p or {}).get("amount") or 0)
        except (TypeError, ValueError):
            amt = 0
        if _COMMON.search(cur) or (cur in ("aug", "regal", "transmute") and amt < 30):
            common += 1
    return common * 3 < len(prices)


# ---- small searches. Without a login the site takes no search above a size, and it changes that size: on 25 Dec 2026 far larger ones went through, on the 29th nothing above 50 (not even a white
# base with all of CLEAN), on the 30th 100 and not 105. So a refused one is asked again at the sizes in ROOMS, the largest first. It says what each one costs ("complexity" in its answer): 10, 5 for a base name, and 5 each for having filters or stats at all, every group of them, every filter in it, and a group's own number
ROOMS, PAGES, AGAIN = (100, 50), 2, 3600          # the sizes; how many times ten items it looks through for the right ones; seconds until it tries the whole question again
ROOM = ROOMS[-1]                                  # what it took even on the worst day
SMALL = "the trade site only takes small searches from an app that isn't logged in"
_OFTEN = ("3299347043", "3372524247", "4220027924", "1671376347", "4080418644", "3261801346", "328541901", "1050105434", "803737631")       # life, resistances, attributes, mana, accuracy: much is listed with these


class AtLeast(int):
    """How many are listed, when it only knows of so many: "7+". only: the one base it looked at, or \"\"."""
    only = ""

    def __format__(self, spec):
        return int.__format__(self, spec) + "+"


def _groups(query):
    q = query.get("query") or {} if isinstance(query, dict) else {}
    q = q if isinstance(q, dict) else {}
    return q, {k: g for k, g in (q.get("filters") or {}).items() if g.get("filters")}, [g for g in q.get("stats") or [] if g.get("filters")]


def cost(query):
    """What the site says a search costs (measured 29 Dec 2026, 22 searches; a unique's name on the 30th). A weighted sum costs far more: nobody knows how much."""
    q, filters, stats = _groups(query)
    return (10 + 5 * bool(q.get("type")) + 5 * bool(q.get("name")) + 5 * bool(filters) + sum(5 + 5 * len(g["filters"]) for g in filters.values())
            + 5 * bool(stats) + sum(5 + 5 * len(g["filters"]) + 5 * bool(g.get("value")) + 1000 * (g.get("type") not in ("and", "count", "not")) for g in stats))


def _number(text):
    nums = [float(x.replace(",", "")) for x in re.findall(r"-?\d[\d,]*(?:\.\d+)?", text)]
    return sum(nums) / len(nums) if nums else 1.0


def _has(item, name):
    """An item's own number for Armour, Evasion Rating, Energy Shield or Quality."""
    for p in item.get("properties") or []:
        if mod_line({"description": p.get("name") or ""})[0].startswith(name):
            return _number(" ".join(str(v[0]) for v in p.get("values") or [] if v) or "0")
    return 0.0


_FLAGS = {"corrupted": ("corrupted",), "mirrored": ("mirrored", "duplicated"), "sanctified": ("sanctified",), "fractured_item": ("fractured", "fracturedMods")}
_ARMOUR = {"ar": "Armour", "ev": "Evasion", "es": "Energy Shield"}


def _fits_one(item, group, key, want):
    """Whether an item is what one filter asks for. None: only the site can say."""
    between = lambda v: want.get("min", v) <= v <= want.get("max", v)
    if group == "misc_filters" and key in _FLAGS and want.get("option") in ("true", "false"):
        return any(bool(item.get(k)) for k in _FLAGS[key]) == (want["option"] == "true")
    if group == "misc_filters" and key == "ilvl":
        return between(item.get("ilvl") or 0)
    if group == "type_filters" and key == "rarity":
        r = str(item.get("rarity") or "").lower()
        return r != "unique" if want.get("option") == "nonunique" else r == want.get("option") if want.get("option") in ("normal", "magic", "rare", "unique") else None
    if group == "type_filters" and key == "category":
        base = item.get("baseType") or ""
        kinds = {CATEGORY[c] for c, names in bases().items() if c in CATEGORY and base in names}
        if not kinds:                                          # a base that a patch brought: its first line says "Ring"
            word = mod_line({"description": (item.get("properties") or [{}])[0].get("name") or ""})[0]
            kinds = {at for c, at in CATEGORY.items() if word and word in (c, c[:-1])}
        return want.get("option") in kinds if kinds and want.get("option") in CATEGORY.values() else None
    if group == "type_filters" and key == "quality":
        return between(_has(item, "Quality"))
    if group == "equipment_filters" and key in _ARMOUR and set(want) <= {"min", "max"} and want.get("min", 1) <= 1 and want.get("max", 0) == 0:       # only whether it has any: the site counts it at 20% quality
        return between(_has(item, _ARMOUR[key])) if "max" in want else _has(item, _ARMOUR[key]) > 0
    if group == "trade_filters" and key == "collapse":
        return True                                            # one of each seller: done with what comes back
    return None


def _own_stat(sid):
    return str(sid).split(".")[0] in ("explicit", "fractured")


def _amounts(item):
    """{stat id: number} of an item's own lines, each as the site's list calls it: two lines with the same words count together."""
    out = {}
    for l in [l for k in ("explicitMods", "fracturedMods", "craftedMods", "desecratedMods") for l in item.get(k) or [] if isinstance(l, dict)]:
        _stat, domain, sid = (str(l.get("hash") or "").split(".") + ["", "", ""])[:3]
        for name in {"explicit." + sid} | ({"fractured." + sid} if domain == "fractured" else set()):
            v = line_value(mod_line(l)[0].replace(",", ""))              # as the searches read a line: "Every 4 seconds, Recover 4 Life for every ..." is a 4
            out[name] = out.get(name, 0.0) + (1.0 if v is None else v)
    return out


def fits(item, query):
    """Whether an item from the site's answer is what the whole question asks for, as far as an item shows it."""
    q, filters, stats = _groups(query)
    if q.get("type") and q["type"] not in (item.get("baseType"), item.get("typeLine")):
        return False
    if any(_fits_one(item, g, k, w) is False for g, one in filters.items() for k, w in one["filters"].items()):
        return False
    has = _amounts(item)
    for g in stats:
        ok = [f["id"] in has and (f.get("value") or {}).get("min", -1e9) <= has[f["id"]] <= (f.get("value") or {}).get("max", 1e9) for f in g["filters"] if _own_stat(f["id"])]
        n, more, value = sum(ok), len(g["filters"]) - len(ok), g.get("value") or {}                  # more: stats of another kind, which only the site can look at
        if g["type"] == "and" and n < len(ok) or g["type"] == "not" and n or g["type"] == "count" and not (value.get("min", 0) <= n + more and n <= value.get("max", n)):
            return False
    return True


def _common(f):
    """How early a stat goes when a question has to get smaller: what much is listed with goes first."""
    k = f["id"].split("_")[-1]
    return _OFTEN.index(k) if k in _OFTEN else len(_OFTEN)


def rarest(filters):
    """These stats, what the fewest are listed with first."""
    return sorted(filters, key=_common, reverse=True)


def slims(query, room, base=None):
    """[(kind, a smaller question that costs no more than room)], in the order to ask them. They find everything that the whole one finds and more, and fits() tells which is which: only what
    an item shows is left out. "any": all the stats on any kind of item, "base": all of them on this base alone (that one misses the other bases, and of jewellery any
    base does: nine Sapphire Rings asked 246 ex when the cheapest ring of 1,305 with the same stats was 52, 29 Dec 2026), "some": the kind of item with fewer stats."""
    can = lambda q, g, k: _fits_one({"baseType": "Gold Ring", "rarity": "Rare"}, g, k, _groups(q)[1][g]["filters"][k]) is not None
    white = (_groups(query)[1].get("type_filters", {}).get("filters", {}).get("rarity") or {}).get("option") not in (None, "nonunique")
    order = [("trade_filters", "collapse"), ("misc_filters", "sanctified"), ("misc_filters", "mirrored"), ("misc_filters", "fractured_item"), ("equipment_filters", "ar"), ("equipment_filters", "ev"),
             ("equipment_filters", "es"), ("misc_filters", "corrupted"), ("type_filters", "quality")] + ([("misc_filters", "ilvl")] if white else [("type_filters", "rarity"), ("misc_filters", "ilvl")])

    def drop(q, *one):
        for g, k in one:
            if k in (_groups(q)[1].get(g) or {"filters": {}})["filters"] and can(q, g, k):
                q["query"]["filters"][g]["filters"].pop(k)
                if not q["query"]["filters"][g]["filters"]:
                    q["query"]["filters"].pop(g)
                if not q["query"]["filters"]:
                    q["query"].pop("filters")                  # an empty list costs 5, too (30 Dec 2026)
                if cost(q) <= room:
                    return True
        return cost(q) <= room

    def fewer(q):
        """Then the stats that much is listed with. One of them stays."""
        stats = q["query"].get("stats") or []
        for g in [g for g in stats if g.get("type") != "and" and all(_own_stat(f["id"]) for f in g.get("filters") or [])]:
            if cost(q) > room and sum(len(x.get("filters") or []) for x in stats if x is not g and x.get("type") == "and"):
                stats.remove(g)
        flat = [(g, f) for g in stats if g.get("type") == "and" for f in g["filters"] if _own_stat(f["id"])]
        for g, f in sorted(flat, key=lambda gf: _common(gf[1]))[:-1]:
            if cost(q) > room:
                g["filters"].remove(f)
        q["query"]["stats"] = [g for g in stats if g.get("filters")]
        return cost(q) <= room
    out, copy_ = [], lambda: json.loads(json.dumps(query))
    if not _groups(query)[0]:
        return out
    whole, q = copy_(), copy_()
    if drop(whole, *order):                                    # every stat is in it, for every item of its kind
        return [("some", whole)]
    if sum(len(g["filters"]) for g in _groups(q)[2] if g.get("type") == "and") >= 4 and not q["query"].get("type"):          # so many stats together are rare on anything: all of them, on any kind of item
        if drop(q, *order, ("type_filters", "category")):
            out.append(("any", q))
    q = copy_()
    kind = ((_groups(q)[1].get("type_filters") or {"filters": {}})["filters"].get("category") or {}).get("option") or ""
    if base and kind and not kind.startswith("accessory.") and kind != "armour.quiver" and not q["query"].get("type") and "category" in (_groups(q)[1].get("type_filters") or {"filters": {}})["filters"]:
        q["query"]["type"] = base
        q["query"]["filters"]["type_filters"]["filters"].pop("category")
        if drop(q, *order):
            out.append(("base", q))
    q = copy_()
    if drop(q, *order) or fewer(q):
        out.append(("some", q))
    return out


CLEAN = {"corrupted": {"option": "false"}, "mirrored": {"option": "false"}, "sanctified": {"option": "false"}}        # nothing can be crafted on a corrupted item, and it sells for less than one like it


def base_query(base, ilvl, most=None):
    """Trade query for a plain (normal) base of at least this item level. most: and at most this one."""
    return {"query": {"status": {"option": MARKET_STATUS}, "type": base,
                      "filters": {"type_filters": {"filters": {"rarity": {"option": "normal"}}},
                                  "misc_filters": {"filters": {"ilvl": {"min": int(ilvl), **({"max": int(most)} if most else {})}, **CLEAN}}}},
            "sort": {"price": "asc"}}


def to_chaos(price, cpd, epc, orb_prices):
    """A listing's price in Chaos Orbs, or None for a currency we have no rate for. cpd: Chaos per Divine,
    epc: Exalted per Chaos, orb_prices: {lowercase name: Divine}."""
    try:
        amount, cur = float(price["amount"]), str(price["currency"]).lower()
    except (KeyError, TypeError, ValueError):
        return None
    if cur == "chaos":
        return amount
    if cur == "divine" and cpd:
        return amount * cpd
    if cur == "exalted" and epc:
        return amount / epc
    name = TRADE_CURRENCY.get(cur)
    if name and orb_prices.get(name) and cpd:
        return amount * float(orb_prices[name]) * cpd
    return None


def price_summary(values):
    """{n, min, low (average of the 5 cheapest), median} of chaos prices, or None."""
    v = sorted(x for x in values if x is not None and x >= 0)
    if not v:
        return None
    return {"n": len(v), "min": round(v[0], 4), "low": round(sum(v[:5]) / len(v[:5]), 4), "median": round(v[len(v) // 2], 4)}       # 1 Exalted Orb is 0.03 Chaos


_MARKUP = re.compile(r"\[([^\]|]*)\|?([^\]]*)\]")


def mod_line(mod):
    """(plain text, affix name or None) of one listed mod: a string, or the PoE2 site's dict whose description has
    '[Armour|Armour]' links (the text after the bar is what the game shows)."""
    if isinstance(mod, dict):
        text = _MARKUP.sub(lambda m: m.group(2) or m.group(1), mod.get("description") or "")
        names = [x.get("name") for x in mod.get("mods") or [] if isinstance(x, dict) and x.get("name")]
        return text, (names[0] if names else None)
    return str(mod or ""), None


def seller_summary(rows):
    """{n, sellers, min, low} from [(price in one currency or None, seller)]: each seller's cheapest copy only, so
    one seller with ten copies is one price; low = the average of the 5 cheapest sellers. None when nothing has a
    price."""
    best = {}
    for v, who in rows:
        if v is None or v < 0:
            continue
        if who not in best or v < best[who]:
            best[who] = v
    if not best:
        return None
    v = sorted(best.values())
    return {"n": sum(1 for x, _w in rows if x is not None and x >= 0), "sellers": len(v), "min": v[0],
            "low": sum(v[:5]) / len(v[:5])}


# The trade site has a second limit that its counters (X-Rate-Limit-*) don't show: more than 30 requests of any kind in 10 minutes, and every request is answered
# with 429 and "Retry-After: 600". Worked out on 25 Dec 2026 from 228 requests with four lockouts, while the counters were at half of their limits: with windows
# of 600 s, counted Cloudflare's way (this window, and of the one before the share that is still in reach), all four were above 30 and everything else at 30 or
# less. No other length fits. The app stays below it: the rest is for the player's own browser, which counts, too.
WINDOW, LIMIT, AT_MOST = 600, 30, 26


def how_long(secs):
    secs = round(secs)
    return f"{secs} s" if secs < 90 else f"{secs // 60} min {secs % 60} s"


class Brake:
    """What the app has asked the trade site for. The site counts per internet address, so all pages share one."""
    def __init__(self):
        self.last, self.until, self.at, self.pause, self.lock, self.known = 0.0, {}, [], 0.0, threading.RLock(), {}
        self.room, self.since = None, 0.0        # what a search may cost for somebody who isn't logged in (None: it hasn't refused one), and since when it knows

    def full(self, now):
        """What the site would count with one more request at this time. Its windows can start any time, and of the one before it counts the share that
        is still in reach (Cloudflare's way), so this is the worst of all of them."""
        near = [t for t in self.at if now - t < 2 * WINDOW]
        return 1 + max(sum(t >= start for t in near) + sum(start - WINDOW <= t < start for t in near) * (1 - (now - start) / WINDOW)
                       for start in [now] + [t if now - t < WINDOW else t + WINDOW for t in near])

    def wait(self, now, most=AT_MOST):
        """Seconds until there is room for one more."""
        early, late = 0.0, 0.0 if self.full(now) <= most else 2.0 * WINDOW
        while late - early > 0.5:                                   # it only gets less while nothing is asked
            half = (early + late) / 2
            early, late = (early, half) if self.full(now + half) <= most else (half, late)
        return late

    def free(self, now):
        """How many it can ask for right away."""
        return max(0, int(AT_MOST + 1 - self.full(now) + 1e-6))

    def sent(self, now):
        self.last, self.at = now, [t for t in self.at if now - t < 2 * WINDOW] + [now]

    def opened(self, now):
        """A search was opened in the player's browser: that page asks twice, from the same address."""
        self.at = [t for t in self.at if now - t < 2 * WINDOW] + [now, now]

    def risky(self, now):
        """Whether one more page in the browser could lock him out."""
        return self.full(now) + 1 > LIMIT

    def times(self, now, wall):
        """When it asked, by the clock on the wall: for the settings, because the site doesn't forget when the app is started again."""
        return [round(wall - (now - t), 1) for t in self.at if now - t < 2 * WINDOW]

    def recall(self, times, now, wall):
        old = [now - (wall - t) for t in times if isinstance(t, (int, float)) and 0 <= wall - t < 2 * WINDOW] if isinstance(times, list) else []
        self.at = sorted(old + self.at)

    def hold(self, kind, until):
        self.until[kind] = max(self.until.get(kind, 0), until)


BRAKE = Brake()


def _too_many(secs):
    return RateLimited("too many requests: try again in " + (f"{int(-(-secs // 60))} minutes" if secs > 90 else "a minute"))


class TradeClient:
    """The trade site's API, gently: one request at a time, at least `gap` seconds apart, so many in ten minutes (Brake), and
    it follows the site's rate-limit headers (X-Rate-Limit-*, Retry-After). RateLimited: 429, or the site or the brake wants it to wait for long
    (the brake: longer than `patience`)."""
    def __init__(self, version, gap=1.5, opener=None, sleep=None, clock=None, brake=None, patience=90):
        self.ua = TRADE_UA.format(ver=version)
        self.gap = gap
        self.opener = opener or urllib.request.urlopen
        self.sleep = sleep or time.sleep
        self.clock = clock or time.monotonic
        self.brake = brake or (Brake() if opener else BRAKE)
        self.patience, self.stop, self.most = patience, None, AT_MOST

    def patient(self, stop=None, room=0):
        """The same one for a long list: it rather waits for minutes than gives up, until stop() says so. room: how many requests it leaves for others, so
        that one price can still be checked while it runs."""
        other = copy.copy(self)
        other.patience, other.stop, other.most = 2 * WINDOW, stop, AT_MOST - room
        return other

    def book(self, n):
        """For a check that needs up to n answers to say anything: RateLimited at once when there isn't room for all of them within `patience`."""
        w = self.brake.wait(self.clock(), self.most - n + 1)
        if w > self.patience:
            raise _too_many(w)

    def _known(self, what, query, league, ask):
        """An answer about prices. The same question within ten minutes isn't asked again, whichever page asks: requests are scarce."""
        key, now, known = json.dumps([what, league, query], sort_keys=True), self.clock(), self.brake.known
        if key not in known or now - known[key][0] > WINDOW:
            answer = ask()
            for old in [k for k, (t, _a) in list(known.items()) if now - t > WINDOW]:
                known.pop(old, None)
            known[key] = (self.clock(), answer)
        return known[key][1]

    def _limits(self, headers, kind):
        """Wait before the next request of this kind if any window is nearly used up: searches and fetches are counted apart."""
        for rule_h, state_h in (("X-Rate-Limit-Ip", "X-Rate-Limit-Ip-State"),
                                ("X-Rate-Limit-Account", "X-Rate-Limit-Account-State")):
            rules, states = headers.get(rule_h), headers.get(state_h)
            if not rules or not states:
                continue
            for rule, state in zip(rules.split(","), states.split(",")):
                try:
                    hits_max, period, _ = (int(x) for x in rule.split(":"))
                    hits, _, banned = (int(x) for x in state.split(":"))
                except ValueError:
                    continue
                if banned:
                    self.brake.hold(kind, self.clock() + banned)
                elif hits >= hits_max - 1:
                    self.brake.hold(kind, self.clock() + period)

    def _req(self, url, body=None):
        b, kind = self.brake, "fetch" if "/fetch/" in url else "search"
        while True:
            with b.lock:                         # one request at a time. Nobody holds it while he waits: a price check of one item is told at once
                now = self.clock()
                own, site = b.wait(now, self.most), max(b.until.get(kind, 0), b.until.get("all", 0)) - now
                if own > self.patience or site > 90:
                    raise _too_many(max(own, site))
                wait = max(own, site, b.last + self.gap - now)
                if wait <= 0:
                    return self._send(url, body, kind)
            b.pause, over = now + wait, False    # a page can say how long
            while self.stop and not over and self.clock() < now + wait - 1:
                self.sleep(1)
                over = self.stop()
            if not over:
                self.sleep(max(0, now + wait - self.clock()))
            b.pause = 0.0
            if over:
                raise RateLimited("stopped")

    def room(self):
        """What a search may cost right now, or None. After an hour it finds out again: the site changes it."""
        b = self.brake
        if b.room is not None and self.clock() - b.since > AGAIN:
            b.room = None
        return b.room

    def _refused(self, query):
        self.brake.room, self.brake.since = next((r for r in ROOMS if r < cost(query)), cost(query) - 5), self.clock()

    def _ask(self, query, league):
        """The site's answer to one search. One that is too large for it isn't sent again."""
        if self.room() is not None and cost(query) > self.room():
            raise TooComplex("Query is too complex.")
        try:
            return self._req(f"{TRADE_API}/search/poe2/{urllib.parse.quote(league)}", query)
        except TooComplex:
            self._refused(query)
            raise

    def _get(self, res, ids):
        got = self._req(f"{TRADE_API}/fetch/{','.join(ids)}?query={res.get('id', '')}&realm=poe2") if ids else {}
        return [it for it in got.get("result") or [] if it]

    def _find(self, query, league, n, enough=5, base=None):
        """(total listings, the site's own answer for the first n). When the site finds the question too large it gets a smaller one, and only what fits the whole one counts: the total is then
        an AtLeast unless every one of them was looked at. enough: it stops looking at so many. base: this one alone is a smaller question than all of its kind (AtLeast.only says
        that it came to that). TooComplex: no smaller one says anything."""
        try:
            res = self._ask(query, league)
            ids = (res.get("result") or [])[:n]
            return res.get("total", len(ids)), [it for i in range(0, len(ids), 10) for it in self._get(res, ids[i:i + 10])]
        except TooComplex:
            pass
        best, floor, only, no, asked = [], None, "", 0, []
        while len(asked) < 3 and no < 3:
            small = [x for x in slims(query, self.room() or ROOMS[0], base) if x[1] not in asked]          # None: the hour is over just now
            if not small:
                break
            kind, q = small[0]
            try:
                res = self._ask(q, league)
            except TooComplex:                                 # it takes even less
                no += 1
                continue
            asked.append(q)
            ids, out, seen, last = res.get("result") or [], [], 0, None
            if kind == "any" and res.get("total", len(ids)) > 10 * PAGES and len(small) > 1:
                continue                                       # that many aren't rare: the next question is about the right kind of item
            for i in range(0, min(len(ids), 10 * PAGES), 10):
                got = self._get(res, ids[i:i + 10])
                seen += len(ids[i:i + 10])
                out += [it for it in got if fits(it.get("item") or {}, query)]
                last = next((l["price"] for l in ((it.get("listing") or {}) for it in reversed(got)) if l.get("price")), last)
                if len(out) >= min(n, enough):
                    break
            total = res.get("total", len(ids))
            plain = lambda x: (_groups(x)[0].get("type"), [g for g in _groups(x)[2]], {k: {a: b for a, b in g["filters"].items() if a not in ("collapse", "mirrored", "sanctified")} for k, g in _groups(x)[1].items() if k != "trade_filters"})
            if seen >= total and kind != "base":
                return len(out), out[:n]
            if plain(q) == plain(query):                       # what it left out hardly ever makes a difference
                return total, out[:n]
            if len(out) > len(best):
                best, only, many = out, base if kind == "base" else "", max(len(out), total) if len(out) == seen else len(out)
            if len(out) >= 3:
                break
            floor = floor if kind == "base" else floor or last
        if best:
            total = AtLeast(many)
            total.only = only
            return total, best[:n]
        e = TooComplex("Query is too complex.")
        e.floor = floor
        raise e

    def _send(self, url, body, kind):
        b = self.brake
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method="POST" if body is not None else "GET",
                                     headers={"User-Agent": self.ua, "Content-Type": "application/json",
                                              "Accept": "application/json"})
        b.sent(self.clock())
        try:
            with self.opener(req, timeout=20) as r:
                self._limits(r.headers, kind)
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            self._limits(e.headers or {}, kind)
            if e.code == 429:
                try:
                    secs = int((e.headers or {}).get("Retry-After", 60))
                except ValueError:
                    secs = 60
                b.hold("all", self.clock() + secs)
                raise _too_many(secs)
            if e.code == 400 and b"too complex" in (e.read() or b"").lower():
                raise TooComplex("Query is too complex.") from None
            raise

    def listings(self, query, league, n=10, base=None):
        """(total listings, [(price dict or None, seller account)] of the cheapest n sellers, each one's cheapest copy): a market price needs to
        know how many sellers it comes from."""
        return self._known(["listings", n], query, league, lambda: self._listings(query, league, n, base))

    def _listings(self, query, league, n, base=None):
        total, got = self._find(one_per_seller(query), league, n, base=base)
        return total, [(l.get("price"), (l.get("account") or {}).get("name") or "?") for l in (it.get("listing") or {} for it in got)]

    def items(self, query, league, n=20):
        """(total listings, [(price dict or None, seller, [(stat line, affix name or None)])] of the first n):
        Appraise reads which stats the listed items carry (explicit, fractured and essence lines). The PoE2 site
        sends each line as {"description": "+43 to maximum [Life|Life]", "mods": [{"name": "Fecund", ...}]}."""
        return self._known(["items", n], query, league, lambda: self._items(query, league, n))

    def _items(self, query, league, n):
        total, got = self._find(query, league, n, enough=n)
        out = []
        for it in got:
            lst, item = it.get("listing") or {}, it.get("item") or {}
            lines = [mod_line(l) for k in ("explicitMods", "fracturedMods", "craftedMods")
                     for l in item.get(k) or []]
            out.append((lst.get("price"), (lst.get("account") or {}).get("name") or "?", lines))
        return total, out

    def search(self, query, league):
        """(total listings, the ids of the first 50: the site gives no more, the search's own id for fetch)"""
        res = self._ask(query, league)
        ids = res.get("result") or []
        return res.get("total", len(ids)), ids, res.get("id", "")

    def fetch(self, ids, search):
        """The site's own answer for up to ten listings of a search."""
        got = self._req(f"{TRADE_API}/fetch/{','.join(ids[:10])}?query={search}&realm=poe2")
        return [it for it in got.get("result") or [] if it]

    def entries(self, query, league, n=20):
        """(total listings, the site's own answer for the first n): the Upgrades page puts whole items on the player's build."""
        return self._find(query, league, n, enough=n)

    def prices(self, query, league, n=10):
        """(total listings, [price dicts]): the cheapest copy of each of the first n sellers, so a summary of them
        counts sellers, not listings (one seller with ten copies isn't a market price). The search asks the site for
        one listing per seller, and repeats of a seller are dropped here too. A listing with no account name counts
        as its own seller."""
        return self._known(["prices", n], query, league, lambda: self._prices(query, league, n))

    def _prices(self, query, league, n):
        total, got = self._find(one_per_seller(query), league, n)
        out, seen = [], set()
        for it in got:
            lst = it.get("listing") or {}
            who = (lst.get("account") or {}).get("name")
            if who:
                if who in seen:
                    continue
                seen.add(who)
            p = lst.get("price")
            if p:
                out.append(p)
        return total, out
