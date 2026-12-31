"""Craft guide: builds step-by-step crafting routes for a goal and tells you the next step for an item.

No GUI here. The Craft planner page and the live helper use it.

A *goal* is groups of wanted stats: "all of these" (must have) and "any K of these". Each wanted stat accepts
some mod ids (the tiers that count). A *policy* is one way to craft (which orb tiers, which omens, whether an
essence is used, what to do after a miss). `next_action(item)` looks at an item and says which step you are
on and what to use next: the simulator plays a policy thousands of times with it, and the live helper calls it
on the item you copied, so the guide and the helper always agree.

Rules follow docs/crafting_mechanics.md (game 1.0). Weights are the app's estimates (ModPool).
"""
import bisect
import itertools
import json
import os
import random
import re

import poe2_plus_four as P4
from poe2_affixes import eligible, CHAOS_TIERS, ORB_TIERS

HERE = os.path.dirname(os.path.abspath(__file__))
ESSENCE_FILE = "PoE2_essences.json"

TRANS_MIN = ORB_TIERS        # Transmutation, Augmentation: 0 / 44 / 70
RARE_MIN = CHAOS_TIERS       # Regal, Exalted, Chaos: 0 / 35 / 50
TIERS = ("Orb", "Greater", "Perfect")


# ---------------------------------------------------------------------------------------------------------------
# currency names (what the steps say and what prices are looked up by)
# ---------------------------------------------------------------------------------------------------------------
def a(name):
    """'a Perfect Exalted Orb', 'an Orb of Annulment'."""
    return ("an " if name[:1].lower() in "aeiou" else "a ") + name


article = a


def orb(kind, tier="Orb"):
    base = {"Transmutation": "Orb of Transmutation", "Augmentation": "Orb of Augmentation", "Regal": "Regal Orb",
            "Exalted": "Exalted Orb", "Chaos": "Chaos Orb"}[kind]
    return base if tier == "Orb" else f"{tier} {base}"


ANNUL = "Orb of Annulment"
DIVINE = "Divine Orb"
LOCK = "Hinekora's Lock"
BASE = "base"
OMEN = {"exalt_prefix": "Omen of Sinistral Exaltation", "exalt_suffix": "Omen of Dextral Exaltation",
        "exalt_two": "Omen of Greater Exaltation",
        "annul_prefix": "Omen of Sinistral Annulment", "annul_suffix": "Omen of Dextral Annulment",
        "chaos_prefix": "Omen of Sinistral Erasure", "chaos_suffix": "Omen of Dextral Erasure",
        "cryst_prefix": "Omen of Sinistral Crystallisation", "cryst_suffix": "Omen of Dextral Crystallisation",
        "regal_prefix": "Omen of Sinistral Coronation", "regal_suffix": "Omen of Dextral Coronation",
        "whittle": "Omen of Whittling",
        "nec_prefix": "Omen of Sinistral Necromancy", "nec_suffix": "Omen of Dextral Necromancy",
        "echoes": "Omen of Abyssal Echoes", "light": "Omen of Light"}
# desecration (Abyss): faction omens force a lich's mod on weapons and jewellery
FACTION_OMEN = {"Amanamu": "Omen of the Liege", "Ulaman": "Omen of the Sovereign", "Kurgal": "Omen of the Blackblooded"}
ABYSS_ESSENCE = "Essence of the Abyss"
LICH_LEVEL = 65            # lich-only options show from item level 65, on jewels at any level (poe2wiki; the levels in our data say the same, Pool.des goes by them)
# how many of the three Well of Souls options are lich (desecrated-only) mods: 1, 2 or 3 (Craft of Exile's
# emulator, poe2.js desecrationModSpawnRate, read 2026-12-19); the rest are the item's normal mods at their weights
LICH_COUNT = (0.80, 0.15, 0.05)
ARMOUR_CLASSES = {"Helmets", "Body Armours", "Gloves", "Boots", "Tower Shields", "Crest Shields", "Targes",
                  "Bucklers", "Foci", "Shields"}
JEWELLERY_CLASSES = {"Amulets", "Rings", "Belts"}
UNREVEALED = "~unrevealed"


FRACTURE = "Fracturing Orb"
# Arcane Fluxes: turn a random Fire/Cold/Lightning resistance mod into the same tier of their element (poe2db)
FLUX = {"FireResistance": "Blazing Flux", "ColdResistance": "Chilling Flux", "LightningResistance": "Crackling Flux",
        "ChaosResistance": "Void Flux"}
_ELE_RES = ("FireResistance", "ColdResistance", "LightningResistance")


def flux_sources(target):
    """The resistance families a Flux for `target` can transform."""
    return [f for f in _ELE_RES if f != target]


# poe2db.tw/us/Blazing_Flux, "Mod Equivalencies" (28 Dec 2026): the elements have eight tiers and swap one for one, chaos has six. The lowest is 1
_FLUX_CHAOS = {8: 6, 7: 5, 6: 5, 5: 4, 4: 4, 3: 3, 2: 2, 1: 1}


def flux_result(pool, mod, target):
    """The `target` resistance mod a Flux turns `mod` into (poe2db's table). An item level that can't roll it: the best one it can."""
    nr = lambda mid: int((re.search(r"\d+$", mid) or ["0"])[0])
    n = nr(mod[1])
    if target == "ChaosResistance":
        n = _FLUX_CHAOS.get(n, 0)
    to = [m for m in pool.base["suffix"] if m[0] == target and nr(m[1]) <= n]
    return max(to, key=lambda m: nr(m[1])) if n and to and any(m[1] == mod[1] for m in pool.base["suffix"]) else None
FORGE_MIN = {"Forgemark": 0, "Greater": 35, "Perfect": 50}
_FORGE = {"Jawbone": ("Crimson Iron", "Sanguine Iron", "Sovereign Iron"),
          "Rib": ("Scarlet Hide", "Incurable Hide", "Undying Hide"),
          "Collarbone": ("Vermilion Gold", "Auric Gold", "Eternal Gold"),
          "Cranium": ("Raw Bloodstone", None, None)}
# Upgrading Forgemarks (Acts 1-2, items up to item level 35): the marked mod goes up one tier at the Reforging Bench
_UPGRADE = {"Jawbone": "Sanguar Resin", "Rib": "Sanguar Thread", "Collarbone": "Sanguar Oil"}
UPGRADE_MAX_ILVL = 35


def upgrade_material(cls):
    """The Upgrading Forgemark material for this item type, or ''."""
    return _UPGRADE.get("Rib" if cls == "Belts" else bone_kind(cls), "")


def next_tier(pool, mod):
    """The pool mod one tier above `mod` (same family and side, next higher level), or None."""
    side = mod[5] if len(mod) > 5 else pool.by_id.get(mod[1], (None,))[0]
    up = sorted((m for m in pool.base.get(side, []) if m[0] == mod[0] and m[2] > mod[2]), key=lambda m: m[2])
    return up[0] if up else None


def forge_material(cls, tier):
    """The Reforging Bench material for this item type and tier (Forgemark / Greater / Perfect), or ''."""
    kind = "Rib" if cls == "Belts" else bone_kind(cls)
    mats = _FORGE.get(kind)
    if not mats:
        return ""
    return mats[("Forgemark", "Greater", "Perfect").index(tier)] or ""


PLAIN_MAX_ILVL = 64          # basic Forgemarks and Gnawed bones don't work on items above this level (poe2db's item texts)


def forge_ok(cls, tier, ilvl):
    """Can this Forgemark be used at this item level? The basic ones stop at 64, but the one for jewels has no limit."""
    return FORGE_MIN[tier] <= ilvl and (tier != "Forgemark" or ilvl <= PLAIN_MAX_ILVL or cls == "Jewels")


def bone_kind(cls):
    """Which bone desecrates this item type: Rib (armour), Collarbone (amulet, ring, belt), Cranium (jewel),
    Jawbone (weapons and quivers)."""
    if cls in JEWELLERY_CLASSES:
        return "Collarbone"
    if cls in ARMOUR_CLASSES:
        return "Rib"
    if "Jewel" in cls:
        return "Cranium"
    if cls in ("Waystones", "Tablets", "Relics", "Charms", "Life Flasks", "Mana Flasks"):
        return ""
    return "Jawbone"


def bone_name(cls, tier):
    kind = bone_kind(cls)
    return f"{tier} {kind}" if kind else ""


def lich_of(mod_id):
    """Amanamu / Kurgal / Ulaman for a lich-only mod id, else ''."""
    return next((n for n in FACTION_OMEN if n in mod_id), "")


def load_essences(path=None):
    path = path or os.path.join(HERE, "data", ESSENCE_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("essences", {})
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------------------------------------------------------
# goal
# ---------------------------------------------------------------------------------------------------------------
class Want:
    """One wanted stat: its side, family, the mod ids that count and a label."""

    def __init__(self, side, family, ids, label="", groups=()):
        self.side = side
        self.family = family
        self.ids = frozenset(ids)
        self.label = label or family
        self.groups = frozenset(groups)

    def to_json(self):
        return {"side": self.side, "family": self.family, "ids": sorted(self.ids), "label": self.label,
                "groups": sorted(self.groups)}

    @classmethod
    def from_json(cls, d):
        return cls(d["side"], d["family"], d["ids"], d.get("label", ""), d.get("groups", ()))


class Goal:
    """groups: [(need, [Want, ...])]. need = len(wants) means all of them."""

    def __init__(self, groups):
        self.groups = [(max(1, min(int(n), len(ws))), list(ws)) for n, ws in groups if ws]
        self.wants = [w for _n, ws in self.groups for w in ws]
        self.all_ids = frozenset().union(*[w.ids for w in self.wants]) if self.wants else frozenset()

    def to_json(self):
        return [{"need": n, "wants": [w.to_json() for w in ws]} for n, ws in self.groups]

    @classmethod
    def from_json(cls, data):
        return cls([(g["need"], [Want.from_json(w) for w in g["wants"]]) for g in data])

    def satisfied(self, mods):
        """The wants met by these mods. Remembers the last answer: a decision asks it many times for one item."""
        key = tuple(m[1] for m in mods)
        if key == getattr(self, "_sat_key", None):
            return self._sat
        ids = set(key)
        got = {w for w in self.wants if w.ids & ids}
        self._sat_key, self._sat = key, got
        return got

    def progress(self, mods):
        got = self.satisfied(mods)
        return [(sum(1 for w in ws if w in got), n) for n, ws in self.groups]

    def met(self, mods):
        return all(h >= n for h, n in self.progress(mods))

    def good(self, mod):
        return mod[1] in self.all_ids

    def missing(self, mods, side=None, ignore=()):
        """Wants still worth adding: their group isn't complete, they aren't met, and nothing on the item blocks
        their mod group (mods in `ignore`, ones that can be removed, don't count as blocking)."""
        got = self.satisfied(mods)
        groups_on = set()
        skip = {m[1] for m in ignore}
        for m in mods:
            if m[1] not in skip:
                groups_on |= set(m[4])
        out = []
        for n, ws in self.groups:
            if sum(1 for w in ws if w in got) >= n:
                continue
            for w in ws:
                if w in got or (side and w.side != side):
                    continue
                if w.groups and (w.groups & groups_on):
                    continue
                out.append(w)
        return out

    def need_count(self, mods, side):
        """How many more wanted stats this side has to take (at least), given what the other side can take."""
        got = self.satisfied(mods)
        total = 0
        for n, ws in self.groups:
            have = sum(1 for w in ws if w in got)
            left = n - have
            if left <= 0:
                continue
            this = [w for w in ws if w not in got and w.side == side]
            other = [w for w in ws if w not in got and w.side != side]
            total += max(0, min(len(this), left - len(other)))
        return total

    def can_finish(self, mods, cap=3):
        """Could the goal still be reached without removing a good mod? (slots per side)"""
        for side in ("prefix", "suffix"):
            free = cap - sum(1 for m in mods if m[5] == side and self.good(m))
            if self.need_count(mods, side) > free:
                return False
        return True


def essence_equivalent(pool, row):
    """The base-pool mod an essence row amounts to: the same mod if the pool has it, else the pool mod of the same
    side, mod group and level (Greater Essence of Enhancement's '(68-79)% increased Armour, Evasion and Energy
    Shield' on an Energy Shield base = T4 '% increased Energy Shield'). None if nothing matches."""
    side, mid, fam, lvl, groups = row[:5]
    if mid in pool.by_id and pool.by_id[mid][0] == side:
        return pool.by_id[mid][1]
    gs = set(groups)
    same = [m for m in pool.base.get(side, []) if m[2] == lvl and gs & set(m[4])]
    return same[0] if len(same) == 1 else None


_STOP = {"Local", "Increased", "Percent", "And", "Base", "Maximum", "Added", "Reduced", "Global", "No", "Hybrid",
         "Influence", "Rate", "Of", "To", "Damage", "Additional", "Plus", "Total"}


def family_words(family):
    """'LocalIncreasedEnergyShieldAndLife' -> {'EnergyShield', 'Life'}: what kind of stat a mod family is."""
    words = re.findall(r"[A-Z][a-z]+|[0-9]+", family.split(":")[-1])
    out, i = set(), 0
    while i < len(words):
        w = words[i]
        if w == "Energy" and i + 1 < len(words) and words[i + 1] == "Shield":
            out.add("EnergyShield")
            i += 2
            continue
        w = {"Resist": "Resistance", "Resistances": "Resistance", "Velocity": "Speed"}.get(w, w)
        if w not in _STOP and not w.isdigit():
            out.add(w)
        i += 1
    return out


def similar(fam_a, fam_b):
    """Same kind of stat (shares a meaningful word: Energy Shield, Life, Fire Resistance...)."""
    a, b = family_words(fam_a), family_words(fam_b)
    shared = a & b
    if shared == {"Resistance"}:          # fire and cold resistance are not the same stat
        return a == b
    return bool(shared)


def similar_essences(goal, pool, cls, essences, on="magic"):
    """Essences that add a stat you didn't pick but of the same kind as one you did (% Energy Shield for a flat
    Energy Shield goal): [(essence, row, base-pool mod or None, want it resembles)]."""
    out = []
    for name, e in (essences or {}).items():
        if e["on"] != on:
            continue
        for row, eq, want in essence_matches(goal, pool, cls, essences, name):
            if want is not None:
                continue
            fam = eq[0] if eq else row[2]
            if any(w.family == fam for w in goal.wants):
                continue                  # the same stat at a lower tier: that's near_essences
            like = next((w for w in goal.wants if w.side == row[0] and similar(fam, w.family)), None)
            if like is not None:
                out.append((name, row, eq, like))
    best = {}
    for name, row, eq, like in sorted(out, key=lambda x: -x[1][3]):
        best.setdefault((like, row[2]), (name, row, eq, like))
    return list(best.values())


def essence_matches(goal, pool, cls, essences, name):
    """[(row, pool mod, want or None)] for an essence on this item type: what it adds (as a base-pool mod) and the
    wanted stat it fills (None when it adds a tier lower than the one you asked for, or a stat you didn't pick)."""
    out = []
    for row in (essences or {}).get(name, {}).get("classes", {}).get(cls, []):
        if len(row) > 7:
            continue                    # "one of 3": not guaranteed
        eq = essence_equivalent(pool, row)
        want = None
        if eq is not None:
            want = next((w for w in goal.wants if w.side == row[0] and eq[1] in w.ids), None)
        if want is None:
            # a stat only essences give (not in the base's pool): it counts as its own mod
            w2 = next((w for w in goal.wants if w.side == row[0] and row[1] in w.ids), None)
            if w2 is not None:
                want, eq = w2, (row[2], row[1], row[3], 0, tuple(row[4]))
        out.append((row, eq, want))
    return out


def essence_only(goal, pool):
    """The wanted stats no orb can roll on this base (only an essence gives them)."""
    bl = getattr(pool, "blood_by_id", {})
    return [w for w in goal.wants if not any(i in pool.by_id or i in pool.des_by_id or i in bl for i in w.ids)]


def blood_only(goal, pool):
    """The wanted Bloodforged stats (only a Bloodmark at the Reforging Bench gives them)."""
    bl = getattr(pool, "blood_by_id", {})
    return [w for w in goal.wants if w.ids and all(i in bl for i in w.ids)]


def make_blood_want(pool, family, label=""):
    """A wanted Bloodforged suffix (one tier)."""
    ids = [m[1] for m in pool.blood if m[0] == family]
    groups = set()
    for m in pool.blood:
        if m[0] == family:
            groups |= set(m[4])
    return Want("suffix", family, ids, label or family, groups) if ids else None


# Bloodvial per faction tag of the Bloodforged mods (estimate from the item types each vial names)
BLOODVIAL = {"conquerors_karui_mod": "Bloodvial of Komaki", "conquerors_ezomyte_mod": "Bloodvial of Eldra",
             "conquerors_maraketh_mod": "Bloodvial of Rithva", "conquerors_vampire_mod": "Bloodvial of Sevira"}


def blood_vial(pool, want):
    """(faction tag, vial name, chance) for the Bloodvial with the best odds of giving this stat on this base."""
    best = None
    for mid in want.ids:
        for f in pool.blood_fac.get(mid, []):
            n = sum(1 for m in pool.blood if f in pool.blood_fac.get(m[1], []))
            c = sum(1 for i in want.ids if f in pool.blood_fac.get(i, [])) / n if n else 0
            if f in BLOODVIAL and (best is None or c > best[2]):
                best = (f, BLOODVIAL[f], c)
    return best


def des_only(goal, pool):
    """The wanted stats only the Well of Souls offers (lich mods)."""
    return [w for w in goal.wants if not any(i in pool.by_id for i in w.ids) and any(i in pool.des_by_id for i in w.ids)]


def make_des_want(pool, side, family, label=""):
    """A wanted stat that only the Well of Souls offers (one tier)."""
    ids = [m[1] for m in pool.des.get(side, []) if m[0] == family]
    groups = set()
    for m in pool.des.get(side, []):
        if m[0] == family:
            groups |= set(m[4])
    return Want(side, family, ids, label or family, groups) if ids else None


def essence_sources(goal, pool, cls, essences, want):
    """(magic essences, rare essences) that give this wanted stat, best tier first."""
    mag, rare = [], []
    for name, e in (essences or {}).items():
        for row, eq, w in essence_matches(goal, pool, cls, essences, name):
            if w is want:
                (mag if e["on"] == "magic" else rare).append((-row[3], name))
                break
    return [n for _l, n in sorted(mag)], [n for _l, n in sorted(rare)]


def essence_only_problem(goal, pool, cls, essences, crafts=1):
    """Why no route can make this goal, when its essence-only stats can't all be had (else None): a stat no
    essence gives on this item type, or more than one that needs the essence that turns a magic item rare (only
    one of those fits on an item)."""
    eo = essence_only(goal, pool)
    if len(eo) > crafts:
        if len(eo) == 2:
            return (f"{eo[0].label} and {eo[1].label} both come only from essences, and an item takes only one essence (crafted) modifier. Pick one of them. "
                    f"With the rune Astrid's Creativity in a socket it takes two: copy such an item and choose \"My item\".")
        return (f"{', '.join(w.label for w in eo[:-1])} and {eo[-1].label} all come only from essences, and an item takes only "
                f"{'one' if crafts < 2 else crafts} of those. Pick fewer of them.")
    magic_only = []
    for w in eo:
        mag, rare = essence_sources(goal, pool, cls, essences, w)
        if not mag and not rare:
            return f"No essence gives {w.label} on this item type."
        if not rare:
            magic_only.append(w)
    if len(magic_only) > 1:
        return (f"{magic_only[0].label} and {magic_only[1].label} both need the essence that turns a magic item "
                f"rare, and only one of those can be used on an item. Pick one of them.")
    return None


def essence_row_on_base(pool_one, side, level, groups):
    """Does the base already roll this essence mod as one of its own tiers (same side, level and mod group)?
    Then it isn't an essence-only stat there."""
    gs = set(groups)
    return any(m[2] == level and gs & set(m[4]) for m in (pool_one or {}).get(side, []))


def make_essence_want(rows, side, family, depth, label="", groups=()):
    """A wanted stat that only essences give. rows: its tiers best first, as dicts with "Mod ID"."""
    ids = [r["Mod ID"] for r in rows[:max(1, int(depth))]]
    return Want(side, family, ids, label or family, groups) if ids else None


def make_want(pool, side, family, depth, label=""):
    """A wanted stat from the base's pool: the `depth` best tiers this item level allows (99 = any tier)."""
    lad = sorted([m for m in pool.base.get(side, []) if m[0] == family], key=lambda m: -m[2])
    ids = [m[1] for m in lad[:max(1, int(depth))]]
    groups = set()
    for m in lad:
        groups |= set(m[4])
    return Want(side, family, ids, label or family, groups) if ids else None


# ---------------------------------------------------------------------------------------------------------------
# the item and the currency rules
# ---------------------------------------------------------------------------------------------------------------
class Pool:
    """One base's mods with fast weighted draws. Entries are pool tuples (family, id, level, weight, groups). slots:
    (prefixes, suffixes) a rare of this base can hold (ModPool.slots)."""

    def __init__(self, pool_one, ilvl, des_one=None, texts=None, blood=None, slots=(3, 3)):
        self.ilvl = ilvl
        self.slots = dict(zip(("prefix", "suffix"), slots))
        self.base = {k: [m for m in pool_one.get(k, []) if m[2] <= ilvl and m[3] > 0] for k in ("prefix", "suffix")}
        self._cache = {}
        self.by_id = {m[1]: (k, m) for k in ("prefix", "suffix") for m in self.base[k]}
        # mods only the Well of Souls offers (Amanamu / Kurgal / Ulaman...), same tuple shape
        self.des = {k: [tuple(m) for m in (des_one or {}).get(k, []) if m[2] <= ilvl] for k in ("prefix", "suffix")}
        self.des_by_id = {m[1]: (k, m) for k in ("prefix", "suffix") for m in self.des[k]}
        self.texts = texts or {}          # mod id -> text, for the written steps
        # Bloodforged suffixes a Bloodmark can become (level 65): (family, id, level, weight, groups); factions
        rows = [r for r in (blood or []) if r[2] <= ilvl]
        self.blood = [tuple(r[:4]) + (tuple(r[4]),) for r in rows]
        self.blood_by_id = {m[1]: m for m in self.blood}
        self.blood_fac = {r[1]: list(r[5]) if len(r) > 5 else [] for r in rows}

    def text(self, mod):
        """Readable text of a pool mod (its game text when known, else its family)."""
        t = self.texts.get(mod[1])
        if isinstance(t, (list, tuple)):
            t = (t[1] if len(t) > 1 else t[0]) if t else ""          # [name, text, types]
        return (t or re.sub(r"(?<=[a-z])(?=[A-Z])", " ", mod[0])).replace("—", "-")

    def table(self, side, min_level):
        key = (side, min_level)
        t = self._cache.get(key)
        if t is None:
            ms = eligible(self.base[side], self.ilvl, min_level) if min_level else self.base[side]
            cum, tot = [], 0
            for m in ms:
                tot += m[3]
                cum.append(tot)
            t = self._cache[key] = (ms, cum, tot)
        return t

    def chance(self, side, min_level, ids, blocked=frozenset()):
        """Chance that one draw on this side gives one of `ids` (mods whose group is on the item can't come)."""
        ms, _cum, _tot = self.table(side, min_level)
        ok = [m for m in ms if not (set(m[4]) & blocked)]
        tot = sum(m[3] for m in ok)
        return sum(m[3] for m in ok if m[1] in ids) / tot if tot else 0.0


def new_item():
    return {"rarity": "normal", "mods": [], "locked": set(), "corrupted": False, "desmods": set(), "crafted": set()}


def crafted_on(item):
    """The item has all the essence (crafted) mods it can hold, so no other essence can be used. That is one (poe2db keyword "Crafted Modifiers"), or two
    with Astrid's Creativity in a socket ("crafts", from the copied text)."""
    cr = item.get("crafted") or ()
    return sum(1 for m in item["mods"] if m[1] in cr) >= item.get("crafts", 1)


def has_desecrated(item):
    """A desecrated mod (revealed or not) is on the item: it can't be desecrated again."""
    dm = item.get("desmods") or ()
    return any(m[1] in dm for m in item["mods"])


def unrevealed(item):
    return next((m for m in item["mods"] if m[1] == UNREVEALED), None)


def groups_on(item):
    g = set()
    for m in item["mods"]:
        g |= set(m[4])
    return g


def reveal_options(pool, item, side, bone="Preserved", faction="", rng=None):
    """Three Well of Souls options for an unrevealed mod on `side`, as Craft of Exile's emulator models them: on
    item level 65+ one, two or three of them (80% / 15% / 5%) are lich-only mods (equally likely each), the rest
    normal mods of that side at their usual weights; never two of one mod group or a group already on the item;
    an Ancient bone leaves out normal mods below level 40; a faction omen makes the first lich option that lich's."""
    rng = rng or random
    blocked = set()
    for m in item["mods"]:
        if m[1] != UNREVEALED:
            blocked |= set(m[4])
    min_level = 40 if bone == "Ancient" else 0
    normal = [m for m in (eligible(pool.base[side], pool.ilvl, min_level) if min_level else pool.base[side])
              if not (set(m[4]) & blocked)]
    lich = [m for m in pool.des.get(side, []) if not (set(m[4]) & blocked)]
    lich_f = [m for m in lich if lich_of(m[1]) == faction] if faction else lich
    out, used = [], set()

    def pick(cands):
        cands = [m for m in cands if not (set(m[4]) & used) and m not in out]
        if not cands:
            return None
        m = rng.choices(cands, weights=[max(c[3], 1) for c in cands])[0]
        out.append(m)
        used.update(m[4])
        return m

    if lich:
        r, n_lich = rng.random(), len(LICH_COUNT)
        for i, share in enumerate(LICH_COUNT):
            if r < share:
                n_lich = i + 1
                break
            r -= share
        if pick(lich_f or lich) is not None:
            for _ in range(n_lich - 1):
                if pick(lich) is None:
                    break
    while len(out) < 3:
        if pick(normal) is None and pick(lich) is None:
            break
    return [tuple(m) + (side,) for m in out]


def holds(item, pool):
    """{"prefix": n, "suffix": n}: what this item can hold. "slots" is on a copied item with a mod that changes it."""
    return {"prefix": 1, "suffix": 1} if item["rarity"] != "rare" else item.get("slots") or pool.slots


def open_sides(item, pool):
    """The sides with room for a mod."""
    cap = holds(item, pool)
    return [k for k in ("prefix", "suffix") if sum(1 for m in item["mods"] if m[5] == k) < cap[k]]


class Sim:
    """Applies currency to an item (random outcomes from the pool's weights)."""

    def __init__(self, pool, rng=None):
        self.pool = pool
        self.rng = rng or random.Random()

    def draw(self, item, sides, min_level):
        """One random mod for an open side (weighted across both sides), never a blocked group."""
        blocked = groups_on(item)
        for k in ("desmods", "crafted"):           # what was desecrated or crafted and is gone: the same mod rolled again is an ordinary one
            if item.get(k):
                item[k] = item[k] & {m[1] for m in item["mods"]}
        tabs = [(s, self.pool.table(s, min_level)) for s in sides]
        total = sum(t[2] for _s, t in tabs)
        if total <= 0:
            return False
        for _try in range(60):
            r = self.rng.random() * total
            for s, (ms, cum, tot) in tabs:
                if r < tot:
                    m = ms[bisect.bisect_right(cum, r)]
                    if set(m[4]) & blocked:
                        break
                    item["mods"].append(tuple(m) + (s,))
                    return True
                r -= tot
        # crowded: pick exactly among the allowed ones
        cands = [(m, s) for s, (ms, _c, _t) in tabs for m in ms if not (set(m[4]) & blocked)]
        if not cands:
            return False
        m, s = self.rng.choices(cands, weights=[c[0][3] for c in cands])[0]
        item["mods"].append(tuple(m) + (s,))
        return True

    def remove(self, item, side=None, low=False):
        free = [i for i, m in enumerate(item["mods"]) if m[1] not in item["locked"] and (not side or m[5] == side)]
        if not free:
            return None
        if low:
            lo = min(item["mods"][i][2] for i in free)
            free = [i for i in free if item["mods"][i][2] == lo]
        return item["mods"].pop(self.rng.choice(free))

    def apply(self, item, act):
        """One action. act: {"use": kind, "tier", "side", "two", "essence": (side, mod tuple), "low"}.
        Returns True if the game would accept it."""
        k = act["use"]
        r = item["rarity"]
        side = act.get("side")
        if item.get("corrupted"):
            return False
        # currency with a Minimum Modifier Level can't be used on items below that item level (poe2db keyword)
        mn = (TRANS_MIN.get(act.get("tier", "Orb"), 0) if k in ("Transmutation", "Augmentation") else
              RARE_MIN.get(act.get("tier", "Orb"), 0) if k in ("Regal", "Exalted", "Chaos") else
              FORGE_MIN.get(act.get("tier", "Forgemark"), 0) if k == "Reforge" else
              40 if k == "Desecrate" and act.get("bone") == "Ancient" else 0)
        if mn > self.pool.ilvl:
            return False
        if self.pool.ilvl > PLAIN_MAX_ILVL and (k == "Desecrate" and act.get("bone") == "Gnawed" or
                                                k == "Reforge" and act.get("tier", "Forgemark") == "Forgemark" and sum(self.pool.slots.values()) > 4):       # 4: a jewel
            return False
        if k == "Transmutation":
            if r != "normal":
                return False
            item["rarity"] = "magic"
            self.draw(item, ["prefix", "suffix"], TRANS_MIN[act.get("tier", "Orb")])
            return True
        if k == "Augmentation":
            if r != "magic" or len(item["mods"]) >= 2:
                return False
            return self.draw(item, open_sides(item, self.pool), TRANS_MIN[act.get("tier", "Orb")])
        if k == "Regal":
            if r != "magic":
                return False
            item["rarity"] = "rare"
            sides = [side] if side else open_sides(item, self.pool)
            self.draw(item, sides, RARE_MIN[act.get("tier", "Orb")])
            return True
        if k == "Exalted":
            if r != "rare":
                return False
            n = 2 if act.get("two") else 1
            ok = False
            for _ in range(n):
                sides = [s for s in open_sides(item, self.pool) if not side or s == side]
                if not sides:
                    break
                ok = self.draw(item, sides, RARE_MIN[act.get("tier", "Orb")]) or ok
            return ok
        if k == "Chaos":
            if r != "rare" or not item["mods"]:
                return False
            if self.remove(item, side, low=act.get("low")) is None:
                return False
            self.draw(item, open_sides(item, self.pool), RARE_MIN[act.get("tier", "Orb")])
            return True
        if k == "Annulment" and act.get("light"):     # Omen of Light: only a desecrated mod goes
            dm = item.get("desmods") or set()
            idx = [i for i, m in enumerate(item["mods"]) if m[1] in dm and m[1] not in item["locked"]]
            if r not in ("magic", "rare") or not idx:
                return False
            item["mods"].pop(self.rng.choice(idx))
            return True
        if k == "Annulment":
            if r not in ("magic", "rare") or not item["mods"]:
                return False
            return self.remove(item, side) is not None
        if k == "Desecrate":         # a bone: an unrevealed desecrated mod (a side omen picks the side)
            if r != "rare" or has_desecrated(item):
                return False
            mark = next((m for m in item["mods"] if m[0] == "AbyssTargetMod"), None)
            if mark is not None:     # the bone replaces Mark of the Abyssal Lord first
                item["mods"].remove(mark)
                e_side = mark[5]
            else:
                opened = open_sides(item, self.pool)
                sides = [x for x in opened if not side or x == side]
                if not sides:
                    return False     # full: we never let a bone eat a random mod
                e_side = self.rng.choice(sides)
            item["mods"].append(("Unrevealed", UNREVEALED, 0, 0, (), e_side))
            item.setdefault("desmods", set()).add(UNREVEALED)
            bone = act.get("bone", "Preserved")
            # Mark of the Abyssal Lord gives "an Unrevealed Desecrated modifier of a higher tier" (poe2db; the owner saw
            # higher tiers offered): modelled as an Ancient bone's level 40 floor (estimate)
            if mark is not None and bone != "Ancient":
                bone = "Ancient"
            item["bone"] = (bone, act.get("faction", ""))
            return True
        if k == "Reveal":            # the Well of Souls: pick one of three (Echoes: one reroll)
            u = unrevealed(item)
            if u is None:
                return False
            bone, faction = item.get("bone", ("Preserved", ""))
            opts = reveal_options(self.pool, item, u[5], bone, faction, self.rng)
            choose = act.get("choose") or (lambda o, it, last: 0 if o else None)
            i = choose(opts, item, not act.get("echoes"))
            if i is None and act.get("echoes"):
                opts = reveal_options(self.pool, item, u[5], bone, faction, self.rng)
                i = choose(opts, item, True)
            if not opts:
                return False
            m = opts[i if i is not None else 0]
            item["mods"].remove(u)
            item["mods"].append(m)
            item.setdefault("desmods", set()).add(m[1])
            item.get("desmods").discard(UNREVEALED)
            return True
        if k == "AbyssEssence":      # Essence of the Abyss: a random mod (omen: that side) becomes the Mark
            if r != "rare" or crafted_on(item):
                return False
            rem_side = side
            if self.remove(item, rem_side) is None:
                return False
            room = open_sides(item, self.pool)
            if not room:
                return False
            m_side = self.rng.choice(room)
            item["mods"].append(("AbyssTargetMod", "AbyssMark", 0, 0, ("AbyssMark",), m_side))
            item.setdefault("crafted", set()).add("AbyssMark")
            return True
        if k == "Essence":          # lesser / normal / greater: magic -> rare with the essence's mod
            e_side, m = act["essence"]
            if r != "magic" or (set(m[4]) & groups_on(item)) or crafted_on(item):
                return False
            item["rarity"] = "rare"
            item["mods"].append(tuple(m[:5]) + (e_side,))
            item.setdefault("crafted", set()).add(m[1])
            return True
        if k == "PerfectEssence":   # rare: remove one (that side if it is full, or the omen's side), add the mod
            e_side, m = act["essence"]
            if r != "rare" or (set(m[4]) & groups_on(item)) or crafted_on(item):
                return False
            full = e_side not in open_sides(item, self.pool)
            rem_side = side or (e_side if full else None)
            if self.remove(item, rem_side) is None and full:
                return False
            if e_side not in open_sides(item, self.pool):
                return True             # removed the other side: no room (counted as a wasted try)
            item["mods"].append(tuple(m[:5]) + (e_side,))
            item.setdefault("crafted", set()).add(m[1])
            return True
        if k == "Reforge":           # Forgemarks on every junk line, then the Reforging Bench
            if r != "rare" or item["locked"]:
                return False         # a fractured item can't be marked again
            marks = [m for m in item["mods"] if m[1] in act["marks"]]
            if not marks:
                return False
            for m in marks:
                item["mods"].remove(m)
            mn = FORGE_MIN[act.get("tier", "Forgemark")]
            for m in marks:          # each mark becomes a random mod in a free slot (its side first), fractured
                opened = open_sides(item, self.pool)
                sides = [m[5]] if m[5] in opened else opened
                n0 = len(item["mods"])
                self.draw(item, sides, mn)
                if len(item["mods"]) > n0:
                    item["locked"].add(item["mods"][-1][1])
            return True
        if k == "Bloodmark":         # Bloodvial on a suffix: at the bench it becomes a random Bloodforged mod
            if r != "rare" or item["locked"]:
                return False
            m = next((x for x in item["mods"] if x[1] == act["mark"] and x[5] == "suffix"), None)
            if m is None:
                return False
            item["mods"].remove(m)
            blocked = groups_on(item)
            cands = [b for b in self.pool.blood if act["faction"] in self.pool.blood_fac.get(b[1], [])
                     and not (set(b[4]) & blocked)]
            if not cands:
                item["mods"].append(m)
                return False
            b = self.rng.choice(cands)
            item["mods"].append(tuple(b[:5]) + ("suffix",))
            item["locked"].add(b[1])
            return True
        if k == "Flux":              # Arcane Flux: a random resistance of the other elements becomes the target's
            if r not in ("magic", "rare"):
                return False
            tgt = act["target"]
            cands = [m for m in item["mods"] if m[0] in flux_sources(tgt) and m[1] not in item["locked"]]
            if not cands or any(m[0] == tgt for m in item["mods"]):
                return False
            m = self.rng.choice(cands)
            new = flux_result(self.pool, m, tgt)
            if new is None:
                return False
            item["mods"][item["mods"].index(m)] = tuple(new[:5]) + (m[5],)
            for k in ("desmods", "crafted"):       # a desecrated or crafted mod stays one (not tried in the game: the careful guess)
                if m[1] in (item.get(k) or ()):
                    item[k] = (item[k] - {m[1]}) | {new[1]}
            return True
        if k == "Upgrade":           # Upgrading Forgemarks: each marked mod goes up one tier, then it's fractured
            if r not in ("magic", "rare") or item["locked"] or self.pool.ilvl > UPGRADE_MAX_ILVL:
                return False
            marks = [m for m in item["mods"] if m[1] in act["marks"]]
            done = False
            for m in marks:
                up = next_tier(self.pool, m)
                if up is None:
                    continue
                i = item["mods"].index(m)
                item["mods"][i] = tuple(up[:5]) + (m[5],)
                item["locked"].add(up[1])
                done = True
            return done
        if k == "Fracture":          # Fracturing Orb: one random fracturable mod is locked (4 needed, none locked)
            dm = item.get("desmods") or set()
            frac = [m for m in item["mods"] if m[1] not in dm and m[1] not in (UNREVEALED, "AbyssMark")]
            if r != "rare" or item["locked"] or len(frac) < 4:
                return False
            item["locked"].add(self.rng.choice(frac)[1])
            return True
        if k == "Divine":
            return r in ("magic", "rare")
        return False


# ---------------------------------------------------------------------------------------------------------------
# policies: how to craft
# ---------------------------------------------------------------------------------------------------------------
STEP_ORDER = ("buy", "trans", "aug", "magic_annul", "essence", "regal", "room_suffix", "room_prefix", "room",
              "eo_suffix", "eo_prefix", "exalt_suffix", "annul_suffix",
              "exalt_prefix", "annul_prefix", "exalt", "abyss_suffix", "abyss_prefix", "des_suffix", "des_prefix",
              "des", "reveal", "light", "blood", "flux", "fracture", "forge", "upgrade", "annul", "whittle", "pess_prefix", "pess_suffix",
              "chaos_prefix", "chaos_suffix", "chaos", "lock", "done")


class Policy:
    """One way to craft. opts:
      mtier   Transmutation/Augmentation tier          (Orb, Greater, Perfect)
      rtier   Regal/Exalted/Chaos tier                 (Orb, Greater, Perfect)
      omens   use side omens (Sinistral/Dextral Exaltation and Annulment, Greater Exaltation)
      fix     after a bad mod on a rare: "annul" (Annulment), "chaos" (Chaos Orb + Erasure omen) or "whittle"
              (Chaos Orb + Omen of Whittling: removes the lowest-level mod, used when that one is unwanted)
      seed    what the magic item must have before it goes rare: "any" wanted stat, or "hard": the hardest
              must-have stat (a miss there only costs a new base, not an annul loop on the rare)
      magic   after a bad Augmentation: "annul" (annul and try again) or "new" (start a new base)
      essence name of a lesser/normal/greater essence used to make the item rare (or "")
      perfect name of a perfect essence/alloy used to put a wanted mod over a bad one (or "")
      lock    Hinekora's Lock before the last Exalted Orb (bad preview: a Divine Orb instead)
    """

    def __init__(self, goal, pool, opts, essences=None, cls=""):
        self.goal = goal
        self.pool = pool
        self.o = dict(mtier="Orb", rtier="Orb", omens=False, fix="annul", magic="new", essence="", perfect="",
                      lock=False, seed="any", des="", bone="Preserved", echoes=False, light=False, abyss=False,
                      forge="", fracture=False, upgrade=False, bfirst=False, flux=False)
        self.o.update(opts or {})
        # currency with a Minimum Modifier Level can't be used below that item level: use the best tier allowed
        for key, mins in (("mtier", TRANS_MIN), ("rtier", RARE_MIN)):
            while self.o[key] != "Orb" and mins[self.o[key]] > pool.ilvl:
                self.o[key] = TIERS[TIERS.index(self.o[key]) - 1]
        if self.o.get("bone") == "Ancient" and pool.ilvl < 40:
            self.o["bone"] = "Preserved"
        if self.o.get("forge") in ("Greater", "Perfect") and FORGE_MIN[self.o["forge"]] > pool.ilvl:
            self.o["forge"] = "Greater" if pool.ilvl >= FORGE_MIN["Greater"] else "Forgemark"
        self.cls = cls
        self.essences = essences or {}
        # desecration: stats only the Well of Souls offers need it; the bone's tier must fit the item level
        self.dw = set(des_only(goal, pool))
        self.bw = blood_only(goal, pool)          # Bloodforged stats: a Bloodmark (one per item)
        self.vial = blood_vial(pool, self.bw[0]) if self.bw else None
        self.bone_kind = bone_kind(cls)
        if self.dw and not self.o["des"]:
            self.o["des"] = "last"
        if not self.bone_kind:
            self.o["des"] = ""
        if self.o["bone"] == "Gnawed" and pool.ilvl > 64:
            self.o["bone"] = "Preserved"
        self.faction_ok = self.bone_kind in ("Jawbone", "Collarbone")
        # stats only an essence gives: a rare-item essence each (Perfect, alloy, special), used when that side has
        # a mod to spare; one that only a magic-item essence gives makes that the essence of the route
        self.eo = set(essence_only(goal, pool))
        self.eo_pess = {}
        for w in self.eo:
            mag, rare = essence_sources(goal, pool, cls, self.essences, w)
            if rare:
                m = self._essence_mod(essences, rare[0], w)
                if m:
                    self.eo_pess[w] = m + (rare[0],)
            elif mag and not self._essence_mod(essences, self.o["essence"], w):
                self.o["essence"] = mag[0]
        self.ess = self._essence_mod(essences, self.o["essence"])
        self.pess = self._essence_mod(essences, self.o["perfect"])
        self.bonus = self._bonus_mod(essences, self.o.get("bonus", ""))
        self.hard = self._hardest()

    def _bonus_mod(self, essences, name):
        """(side, mod tuple, None, text) for an essence that adds a similar stat you didn't pick."""
        if not name or not essences or name not in essences:
            return None
        for nm, row, eq, like in similar_essences(self.goal, self.pool, self.cls, essences):
            if nm == name:
                m = tuple(eq[:5]) if eq else (row[2], row[1], row[3], 0, tuple(row[4]))
                return row[0], m, None, row[5]
        return None

    def bonus_room(self, mods):
        """Is there a slot on the bonus essence's side that your own stats don't need?"""
        if not self.bonus:
            return False
        side = self.bonus[0]
        goods = sum(1 for m in mods if m[5] == side and self.goal.good(m))
        return goods + self.goal.need_count(mods, side) + 1 <= self.pool.slots[side]

    def _hardest(self):
        """The must-have stat least likely to land with this route's Exalted Orbs (None if every group is "any")."""
        # only stats the Exalted Orbs can roll (a Well of Souls or essence-only stat never lands from them)
        must = [w for n, ws in self.goal.groups if n == len(ws) for w in ws
                if w not in self.eo and any(i in self.pool.by_id for i in w.ids)]
        if not must:
            return None
        mn = RARE_MIN[self.o["rtier"]]
        return min(must, key=lambda w: self.pool.chance(w.side, mn, w.ids))

    def _essence_mod(self, essences, name, only=None):
        """(side, pool tuple, want) for an essence whose mod is one of the goal's stats on this item type. The mod is
        the base-pool mod it amounts to, so the goal counts it like that tier. only: that wanted stat."""
        if not name or not essences or name not in essences:
            return None
        for row, eq, want in essence_matches(self.goal, self.pool, self.cls, essences, name):
            if want is not None and (only is None or want is only):
                return row[0], tuple(eq[:5]), want, row[5]
        return None

    def _rollable(self, ws):
        """The wanted stats an orb can roll (not the essence-only or Well-of-Souls-only ones)."""
        return [w for w in ws if w not in self.eo and w not in self.dw and w not in self.bw]

    # -- desecration
    def reveal_ids(self, side):
        """Mod ids the Well of Souls can offer on this side with this route's bone."""
        mn = 40 if self.o["bone"] == "Ancient" else 0
        ms = eligible(self.pool.base[side], self.pool.ilvl, mn) if mn else self.pool.base[side]
        return {m[1] for m in ms} | {m[1] for m in self.pool.des.get(side, [])}

    def _des_act(self, item, side, want=None):
        """The bone for `side` (side omen when the other side is open too; faction omen for a lich stat)."""
        act = {"use": "Desecrate", "bone": self.o["bone"], "side": side}
        others = [x for x in open_sides(item, self.pool) if x != side]
        if others:
            act["nec"] = True
        if want is not None and want in self.dw and self.faction_ok:
            f = lich_of(sorted(want.ids)[0])
            if f:
                act["faction"] = f
        return f"des_{side}", act

    def choose_reveal(self, opts, item, last):
        """Which Well of Souls option to take: a stat you still need (best level first); none and an Echoes reroll
        left: None (reroll); else the blocker: the option whose mod group shuts out the most unwanted weight from
        the next Exalted Orb on that side (ties: the lowest level, so Whittling would take it first)."""
        mods = [m for m in item["mods"] if m[1] != UNREVEALED]
        need = {i for w in self.goal.missing(mods) for i in w.ids}
        good = [i for i, m in enumerate(opts) if m[1] in need]
        if good:
            return max(good, key=lambda i: opts[i][2])
        if not last:
            return None
        if not opts:
            return None
        side = opts[0][5]
        ms, _c, _t = self.pool.table(side, RARE_MIN[self.o["rtier"]])
        wanted = self.goal.all_ids

        def blocked_weight(m):
            gs = set(m[4])
            return sum(x[3] for x in ms if set(x[4]) & gs and x[1] not in wanted)
        return max(range(len(opts)), key=lambda i: (blocked_weight(opts[i]), -opts[i][2]))

    # -- names
    def label(self):
        bits = []
        t = {"Orb": "", "Greater": "Greater ", "Perfect": "Perfect "}
        bits.append(f"{t[self.o['mtier']]}Transmute/Augment".strip())
        if self.o["essence"]:
            bits.append(self.o["essence"])
        bits.append(f"{t[self.o['rtier']]}Exalted".strip())
        if self.o["omens"]:
            bits.append("side omens")
        if self.o["perfect"]:
            bits.append(self.o["perfect"])
        bits += [pe[4] for pe in self.eo_pess.values() if pe[4] not in bits]
        if self.o["des"]:
            d = f"{self.o['bone']} {self.bone_kind}" + (" as a blocker" if self.o["des"] == "block" else "")
            if self.o["echoes"]:
                d += " + Echoes"
            if self.o["light"]:
                d += " + Light"
            if self.o["abyss"]:
                d += " + Abyss Mark"
            bits.append(d)
        if self.o["fracture"]:
            bits.append("Fracturing Orb")
        if self.o["forge"]:
            bits.append(f"{forge_material(self.cls, self.o['forge'])} (Forgemarks)")
        if self.o["upgrade"]:
            bits.append(f"{upgrade_material(self.cls)} (Upgrading Forgemarks)")
        if self.o["lock"]:
            bits.append("Hinekora's Lock")
        return ", ".join(bits)

    def key(self):
        return tuple(sorted(self.o.items()))

    # -- the decision
    def next_action(self, item):
        """(step id, action dict, why) for this item. Step ids are STEP_ORDER entries; "done" = the goal is met;
        "restart" = start a new base; "stuck" = this item can't get there with this route."""
        g = self.goal
        mods = item["mods"]
        r = item["rarity"]
        if g.met(mods):
            return "done", None, "goal met"
        if item.get("corrupted"):
            return "stuck", None, "corrupted"
        good = [m for m in mods if g.good(m)]
        bad = [m for m in mods if not g.good(m) and m[1] not in item["locked"]]
        if r == "normal":
            return "trans", {"use": "Transmutation", "tier": self.o["mtier"]}, "make it magic"
        ess_only = bool(self.ess and self.ess[2] in self.eo and self.ess[2] in g.missing(mods)
                        and not (set(self.ess[1][4]) & groups_on(item)))
        if r == "magic":
            # Bloodmark first: any cheap rare takes the 1-in-N gamble before money goes into the rest
            if self.bw and self.o["bfirst"] and not any(m[1] in self.pool.blood_by_id for m in mods):
                return "regal", {"use": "Regal", "tier": "Orb"}, "make it rare for the Bloodmark"
            if not good and ess_only and (self.o["seed"] == "any" or not self._rollable(g.missing(mods))):
                # nothing you want yet, but the essence gives a stat nothing else can: make it rare with it and fix
                # the rest on the rare (the "hard" seed starts a new base instead while orb stats are missing)
                return "essence", {"use": "Essence", "essence": self.ess[:2], "name": self.o["essence"]}, \
                    "make it rare with the stat only this essence gives"
            if not good and not self._rollable(g.missing(mods)):
                # every stat left comes from an essence used on the rare: any magic item will do
                return "regal", {"use": "Regal", "tier": self.o["rtier"]}, "make it rare"
            if not good:
                return "restart", None, "no stat you want"
            if self.o["seed"] == "hard" and self.hard and not (self.hard.ids & {m[1] for m in mods}):
                hs = self.hard.side
                if len(mods) >= 2 or any(m[5] == hs for m in mods):
                    return "restart", None, f"needs {self.hard.label} first"
            if bad:
                if self.o["magic"] == "annul":
                    return "magic_annul", {"use": "Annulment"}, "remove the bad mod"
                if ess_only:
                    return "essence", {"use": "Essence", "essence": self.ess[:2], "name": self.o["essence"]}, \
                        "make it rare with the stat only this essence gives"
                return "restart", None, "bad modifier on the magic item"
            # one good mod, other side open: Augment if that side has a stat we want and the essence won't fill it
            sides = open_sides(item, self.pool)
            want_side = [s for s in sides if self._rollable(g.missing(mods, s))]
            if self.ess and self.ess[0] in sides and self.ess[2] in g.missing(mods, self.ess[0]):
                want_side = [s for s in want_side if s != self.ess[0]]
            if want_side and len(mods) < 2:
                return "aug", {"use": "Augmentation", "tier": self.o["mtier"]}, "fill the other side"
            if self.ess and self.ess[2] in g.missing(mods) and not (set(self.ess[1][4]) & groups_on(item)):
                return "essence", {"use": "Essence", "essence": self.ess[:2], "name": self.o["essence"]}, "make it rare"
            if self.bonus and not (set(self.bonus[1][4]) & groups_on(item)) and self.bonus_room(mods):
                return "essence", {"use": "Essence", "essence": self.bonus[:2], "name": self.o["bonus"]}, \
                    "make it rare with a guaranteed extra"
            return "regal", {"use": "Regal", "tier": self.o["rtier"]}, "make it rare"
        # rare
        need = {s: g.need_count(mods, s) for s in ("prefix", "suffix")}
        # D. desecration
        if unrevealed(item) is not None:
            return "reveal", {"use": "Reveal", "echoes": self.o["echoes"], "choose": self.choose_reveal}, \
                "reveal it at the Well of Souls"
        # B. a Bloodforged stat: Bloodmark a junk suffix early, while the item is cheap (a miss can't be undone)
        if self.bw:
            dmb = item.get("desmods") or set()
            on = [m for m in mods if m[1] in self.pool.blood_by_id]
            if on and not any(g.good(m) for m in on):
                return "restart", None, "the Bloodforged modifier missed"
            if not on:
                if len(self.bw) > 1 or not self.vial:
                    return "stuck", None, "only one Bloodmark fits on an item"
                if item["locked"]:
                    return "restart", None, "a fractured item can't take a Bloodmark"
                junk = [m for m in mods if m[5] == "suffix" and not g.good(m) and m[1] != UNREVEALED
                        and m[1] not in dmb]
                if junk:
                    return "blood", {"use": "Bloodmark", "mark": junk[0][1], "faction": self.vial[0],
                                     "vial": self.vial[1]}, "Bloodmark an unwanted suffix and reforge"
                if "suffix" in open_sides(item, self.pool):
                    act = {"use": "Exalted", "tier": "Orb"}
                    if self.o["omens"]:
                        act["side"] = "suffix"
                    return ("exalt_suffix" if self.o["omens"] else "exalt"), act, \
                        "add a suffix for the Bloodmark to replace"
                return "stuck", None, "no suffix left for the Bloodmark"
        opened = open_sides(item, self.pool)
        des_on = has_desecrated(item)
        dm = item.get("desmods") or set()
        if self.o["des"]:
            missing = g.missing(mods)
            # a stat only the Well offers: desecrate its side as soon as there's room (a junk pick: Light, retry)
            for w in [x for x in self.dw if x in missing]:
                if not des_on and w.side in opened:
                    step, act = self._des_act(item, w.side, w)
                    return step, act, f"only the Well of Souls offers {w.label}"
                if des_on and self.o["light"] and any(m[1] in dm and not g.good(m) for m in mods):
                    return "light", {"use": "Annulment", "light": True}, "take the desecrated modifier off, try again"
            left = [w for w in self._rollable(missing)]
            if not des_on and left:
                tot = sum(need.values())
                for w in left:
                    s = w.side
                    if s not in opened or not (w.ids & self.reveal_ids(s)):
                        continue
                    room = holds(item, self.pool)[s] - sum(1 for m in mods if m[5] == s)
                    # last stat: the Well picks it from three; blocker: a junk pick shuts a heavy group out
                    if tot == 1 or (self.o["des"] == "block" and room >= 2 and need[s] >= 1):
                        step, act = self._des_act(item, s)
                        return step, act, ("the last stat: pick it at the Well of Souls" if tot == 1 else
                                           "desecrate: take the stat if offered, else a blocker")
            # a junk desecrated mod holds a slot a stat needs: Light takes only that one off
            if des_on and self.o["light"] and left:
                for s in ("prefix", "suffix"):
                    if need[s] and s not in opened and any(m[1] in dm and not g.good(m) and m[5] == s for m in mods):
                        return "light", {"use": "Annulment", "light": True}, "take the desecrated modifier off, try again"
            # the last stat's side is full of others: Essence of the Abyss puts the Mark there for the bone
            if self.o["abyss"] and not des_on and sum(need.values()) == 1 and not crafted_on(item):
                for w in missing:
                    s = w.side
                    other = "suffix" if s == "prefix" else "prefix"
                    if s not in opened and other not in opened and (w.ids & self.reveal_ids(s)) \
                            and any(m[5] == s and not g.good(m) and m[1] not in item["locked"] for m in mods) \
                            and not any(m[0] == "AbyssTargetMod" for m in mods):
                        return f"abyss_{s}", {"use": "AbyssEssence", "side": s}, \
                            "swap a modifier for the Abyss Mark, then the bone replaces it"
            mark = next((m for m in mods if m[0] == "AbyssTargetMod"), None)
            if mark is not None and not des_on:
                step, act = self._des_act(item, mark[5])
                act.pop("side", None)
                return "des", act, "the bone replaces the Abyss Mark"
        # 0. a stat only a rare-item essence gives: put it over an unwanted mod on its side (the side omen makes
        # the essence take a mod of that side only)
        eo_wait = []
        if crafted_on(item) and any(w in g.missing(mods) for w in self.eo_pess):
            return "restart", None, "an item takes only one essence modifier, and another one is on"
        for w, pe in self.eo_pess.items():
            if w not in g.missing(mods) or set(pe[1][4]) & groups_on(item):
                continue
            s = w.side
            bad_s = [m for m in bad if m[5] == s]
            if bad_s and (self.o["omens"] or not good):
                act = {"use": "PerfectEssence", "essence": pe[:2], "name": pe[4]}
                if self.o["omens"]:
                    act["side"] = s
                return f"eo_{s}", act, "replace an unwanted modifier with the stat only this essence gives"
            eo_wait.append(w)
        miss = {s: self._rollable(g.missing(mods, s)) for s in ("prefix", "suffix")}
        # F. Fracturing Orb: lock a wanted mod once 4 regular mods are on and most of them are wanted
        if self.o["fracture"] and not item["locked"]:
            dm = item.get("desmods") or set()
            frac = [m for m in mods if m[1] not in dm and m[1] not in (UNREVEALED, "AbyssMark")]
            if len(frac) >= 4 and sum(1 for m in frac if g.good(m)) * 2 >= len(frac) and not g.met(mods):
                return "fracture", {"use": "Fracture"}, "lock a wanted modifier in place"
        # U. Upgrading Forgemarks (item level 35 or less): every wanted stat is on and some are one tier short
        if self.o["upgrade"] and not item["locked"] and upgrade_material(self.cls) and \
                self.pool.ilvl <= UPGRADE_MAX_ILVL:
            short = []
            for m in mods:
                if g.good(m) or m[1] == UNREVEALED:
                    continue
                up = next_tier(self.pool, m)
                if up is not None and any(up[1] in w.ids and w.side == m[5] for w in g.wants):
                    short.append(m)
            if short:
                trial = [m for m in mods if m not in short] + [tuple(next_tier(self.pool, m)[:5]) + (m[5],)
                                                               for m in short]
                if g.met(trial):
                    return "upgrade", {"use": "Upgrade", "marks": [m[1] for m in short]}, \
                        "upgrade the stats that are one tier short"
        # X. Arcane Flux: a resistance you want is missing and the only other-element resistances on the item are junk
        if self.o["flux"]:
            for w in g.missing(mods, "suffix"):
                if w.family not in FLUX or any(m[0] == w.family for m in mods):
                    continue
                src = [m for m in mods if m[0] in flux_sources(w.family) and m[1] not in item["locked"]]
                # the Flux picks one of these at random: at least one must be junk. If one you want is there too,
                # it may be picked (then that stat is missing, and the next Flux for it gets it back from the junk)
                if src and any(not g.good(m) for m in src) and \
                        all((flux_result(self.pool, m, w.family) or (None, None))[1] in w.ids for m in src):
                    return "flux", {"use": "Flux", "target": w.family}, \
                        f"turn the unwanted resistance into {w.label}"
        # R. Forgemarks: a full item with junk and nothing fractured yet: mark every junk line, reforge once
        # (only when every missing stat can come from the normal pool: a Well of Souls, essence-only or Bloodforged
        # stat needs a slot the fractured junk would hold for good)
        if self.o["forge"] and not item["locked"] and len(mods) >= sum(holds(item, self.pool).values()) and \
                not any(w in self.dw or w in self.eo or w in self.bw for w in g.missing(mods)):
            junk = [m for m in mods if not g.good(m) and m[1] != UNREVEALED]
            if junk and forge_material(self.cls, self.o["forge"]):
                return "forge", {"use": "Reforge", "tier": self.o["forge"], "marks": [m[1] for m in junk]}, \
                    "mark the unwanted modifiers and reforge them"
        # wanted stats that only an unwanted mod blocks (same mod group, e.g. a too-low tier of it)
        could = {s: self._rollable(g.missing(mods, s, ignore=bad)) + [w for w in g.missing(mods, s, ignore=bad)
                                                                        if w in self.dw or w in self.eo_pess]
                 for s in ("prefix", "suffix")}
        blockers = []
        for s in ("prefix", "suffix"):
            for w in could[s]:
                if w in miss[s]:
                    continue
                blockers += [m for m in bad if set(m[4]) & w.groups]
        opened = open_sides(item, self.pool)
        # 1. a side that needs stats and has room: Exalted Orb
        cand = [s for s in ("prefix", "suffix") if miss[s] and s in opened]
        if cand:
            s = max(cand, key=lambda x: (need[x], len(miss[x])))
            act = {"use": "Exalted", "tier": self.o["rtier"]}
            if self.o["omens"]:
                act["side"] = s
                room = holds(item, self.pool)[s] - sum(1 for m in mods if m[5] == s)
                if need[s] >= 2 and room >= 2:
                    act["two"] = True
                    return f"exalt_{s}", act, f"two {s}es"
                last = sum(need.values()) <= 1
                if self.o["lock"] and last:
                    act["lock"] = True
                    return "lock", act, "last stat: preview it"
                return f"exalt_{s}", act, f"add a {s}"
            if self.o["lock"] and sum(need.values()) <= 1:
                act["lock"] = True
                return "lock", act, "last stat: preview it"
            return "exalt", act, "add a mod"
        # 1b. an essence-only stat waits for an unwanted mod on its side to replace: add one there
        for w in eo_wait:
            s = w.side
            if s in opened:
                act = {"use": "Exalted", "tier": "Orb"}
                if self.o["omens"]:
                    act["side"] = s
                return (f"room_{s}" if self.o["omens"] else "room"), act, f"add a {s} for the essence to replace"
            bad_s = [m for m in bad if m[5] == s]
            if bad_s:
                pe = self.eo_pess[w]
                return f"eo_{s}", {"use": "PerfectEssence", "essence": pe[:2], "name": pe[4]}, \
                    "replace a modifier with the stat only this essence gives"
        # 2. a side that needs stats is full, or a wanted stat is blocked: a bad mod has to go
        full = [s for s in ("prefix", "suffix") if could[s] and s not in opened]
        for b in blockers:
            if b[5] not in full:
                full.append(b[5])
        for s in sorted(full, key=lambda x: -need[x]):
            bad_s = [m for m in bad if m[5] == s]
            if not bad_s:
                continue
            if self.pess and self.pess[0] == s and self.pess[2] in could[s] and not crafted_on(item) \
                    and not (set(self.pess[1][4]) & groups_on(item)):
                act = {"use": "PerfectEssence", "essence": self.pess[:2], "name": self.o["perfect"]}
                if self.o["omens"] and s in opened:              # a full side is always the one it takes from: no omen needed
                    act["side"] = s
                return f"pess_{s}", act, "replace a bad modifier with a wanted one"
            if self.o["fix"] == "whittle":
                free = [m for m in mods if m[1] not in item["locked"]]
                lo = min(m[2] for m in free) if free else 0
                if free and all(not g.good(m) for m in free if m[2] == lo):
                    return "whittle", {"use": "Chaos", "tier": self.o["rtier"], "low": True}, "swap the lowest mod"
            if self.o["fix"] == "chaos":
                act = {"use": "Chaos", "tier": self.o["rtier"]}
                if self.o["omens"]:
                    act["side"] = s
                    return f"chaos_{s}", act, f"swap a {s}"
                return "chaos", act, "swap a random mod"
            act = {"use": "Annulment"}
            if self.o["omens"]:
                act["side"] = s
                return f"annul_{s}", act, f"remove a {s}"
            return "annul", act, "remove a mod"
        # 3. nothing fits: the goal needs a slot a good mod holds, or groups block it
        return "stuck", None, "nothing is open for what's missing"

    # -- what one action uses
    def cost_names(self, act):
        k = act["use"]
        out = []
        if k in ("Transmutation", "Augmentation", "Regal", "Exalted", "Chaos"):
            out.append(orb(k, act.get("tier", "Orb")))
        elif k == "Annulment":
            out.append(ANNUL)
            if act.get("light"):
                out.append(OMEN["light"])
        elif k in ("Essence", "PerfectEssence"):
            out.append(act["name"])
        elif k == "Desecrate":
            out.append(bone_name(self.cls, act.get("bone", "Preserved")))
            if act.get("side") and act.get("nec"):
                out.append(OMEN["nec_" + act["side"]])
            if act.get("faction"):
                out.append(FACTION_OMEN[act["faction"]])
            return out
        elif k == "Reveal":
            return [OMEN["echoes"]] if act.get("echoes") else []
        elif k == "Reforge":
            # one material per marked line (the item texts say "a modifier"; two guides price it per mark, 29 Dec 2026)
            return [forge_material(self.cls, act.get("tier", "Forgemark"))] * max(1, len(act.get("marks") or ()))
        elif k == "Upgrade":
            return [upgrade_material(self.cls)] * max(1, len(act.get("marks") or ()))
        elif k == "Bloodmark":
            return [act["vial"]]
        elif k == "Flux":
            return [FLUX[act["target"]]]
        elif k == "Fracture":
            return [FRACTURE]
        elif k == "AbyssEssence":
            out.append(ABYSS_ESSENCE)
            if act.get("side"):
                out.append(OMEN["cryst_" + act["side"]])
            return out
        side = act.get("side")
        if side:
            pre = {"Exalted": "exalt", "Annulment": "annul", "Chaos": "chaos", "PerfectEssence": "cryst",
                   "Regal": "regal"}.get(k)
            if pre:
                out.append(OMEN[f"{pre}_{side}"])
        if act.get("two"):
            out.append(OMEN["exalt_two"])
        if act.get("low"):
            out.append(OMEN["whittle"])
        return out


# ---------------------------------------------------------------------------------------------------------------
# simulation
# ---------------------------------------------------------------------------------------------------------------
class Result:
    def __init__(self, policy):
        self.policy = policy
        self.runs = 0
        self.done = 0
        self.costs = []            # cost of each finished item (everything spent on it, bases included)
        self.based = []            # and how many bases it took
        self.spent = 0.0           # everything spent in all runs, failed ones too
        self.uses = {}             # currency name -> total uses
        self.steps = {}            # step id -> [uses, forward moves]
        self.trans = {}            # (step, next step) -> count
        self.rm = {}               # removal step -> [unwanted mods it could hit, mods it could hit] (summed)
        self.cost_unknown = set()
        self.start = None          # the player's own item (or several), None: white bases

    @property
    def p(self):
        return self.done / self.runs if self.runs else 0.0

    @property
    def per_base(self):
        """Chance that a base you start ends as the finished item."""
        b = self.uses.get(BASE, 0) or self.runs
        return self.done / b if b else 0.0

    def mean_cost(self):
        """Average cost per finished item: everything spent (failed tries too) / items finished."""
        return self.spent / self.done if self.done else float("inf")

    def pct_cost(self, q=0.9):
        """Cost of a bad run: q of all runs cost less. Runs that gave up count as endless, so a route that often
        fails has no bad-run figure (inf)."""
        if not self.costs:
            return float("inf")
        s = sorted(self.costs) + [float("inf")] * max(0, self.runs - self.done)
        return s[min(len(s) - 1, int(q * len(s)))]

    def pct_bases(self, q=0.9):
        """q of all finished items took at most this many bases (inf like pct_cost)."""
        s = sorted(self.based) + [float("inf")] * max(0, self.runs - self.done)
        return s[min(len(s) - 1, int(q * len(s)))] if self.based else float("inf")

    def per_item(self, name):
        return self.uses.get(name, 0) / self.done if self.done else 0.0

    def hit_rate(self, step):
        u, f = self.steps.get(step, (0, 0))
        return f / u if u else 0.0

    def kinds(self):
        return {n for n, c in self.uses.items() if c and n != BASE}


def _rank(step):
    return STEP_ORDER.index(step) if step in STEP_ORDER else len(STEP_ORDER)


def as_made(item, pool, n, seed=5):
    """n copies of an item as a craft leaves it: none, one, two ... random unwanted mods next to its own, in turn, up to a full item. What
    crafting on it costs has to count them. A few hundred: with a dozen the answer moved by a tenth. (Tried on a cap with three stats: 18 Divine
    Orbs of extra work this way, 17 from the items its own craft really made, 14 from a clean one, 23 from full ones.)"""
    out, sim = [], Sim(pool, random.Random(seed))
    free = max(0, sum(pool.slots.values()) - len(item["mods"]))
    for i in range(n):
        x = clone(item)
        for _ in range(i % (free + 1)):
            if not sim.draw(x, open_sides(x, pool), 0):
                break
        out.append(x)
    return out


def simulate(policy, runs=400, seed=1, price=None, base_price=0.0, start=None, max_actions=250, max_bases=400,
             record=True, budget=None, start_repeat=False, work=None, prune=None, then_white=False, then=None):
    """Craft `runs` finished items the way a player would: a base that goes wrong (stuck, or more than
    max_actions uses) is put aside and a new one started, and everything spent counts toward the item that finally
    makes it. A run fails only after max_bases bases. price(name) -> cost in exalted orbs or None.
    start: an item to begin from (your own item: no new bases, a dead end fails the run), or a list of them: each new one is the next.
    budget: give a run up once it has spent this much (the search uses it to skip hopeless routes fast).
    start_repeat: `start` is a base you buy (a part-done magic base at base_price): a dead end means buying
    another one, not failing. then_white: a dead end means going on with a white base (at base_price). then: it means going on with one
    of these items (at base_price each).
    work: stop after about this many currency uses in total (a very hard goal then reports fewer runs).
    prune: (runs, cost): after that many runs, stop if the average cost per finished item is already over cost
    (the search uses it to drop a route that is clearly too dear without playing all its runs)."""
    rng = random.Random(seed)
    sim = Sim(policy.pool, rng)
    res = Result(policy)
    price = price or (lambda n: None)
    pc = {}
    uses = res.uses

    def cost(name):
        if name not in pc:
            v = base_price if name == BASE else price(name)
            if name.startswith("Bloodvial"):
                res.cost_unknown.add(BLOOD_UNKNOWN)
            if v is None:
                res.cost_unknown.add(name)
                v = 0.0
            pc[name] = v
        return pc[name]

    goal = policy.goal
    res.start = start
    total = 0
    starts = itertools.cycle(start if isinstance(start, list) else [start])
    next_ones = itertools.cycle(then) if then else starts
    for _ in range(runs):
        # the work cap: enough runs to judge a route, or a route this hard isn't worth more time (it used to wait
        # for 30 runs, and a 6-stat goal could spend millions of uses getting there)
        if work and total > work and (res.runs >= 30 or res.done < 3):
            break
        if prune and res.runs >= prune[0] and res.spent > prune[1] * max(1, res.done):
            break
        res.runs += 1
        spent = 0.0
        bases = 0
        item = clone(next(starts)) if start else None
        if start and start_repeat:
            bases = 1
            spent += cost(BASE)
            uses[BASE] = uses.get(BASE, 0) + 1
        if item is None:
            item = new_item()
            bases = 1
            spent += cost(BASE)
            uses[BASE] = uses.get(BASE, 0) + 1
        acts = 0
        ok = False
        nxt = None
        while True:
            step, act, _why = nxt or policy.next_action(item)
            nxt = None
            if step == "done":
                ok = True
                break
            if budget is not None and spent > budget:
                break
            if work and total > 2 * work:
                break                   # one run alone has used twice the whole cap: give it up
            if step in ("stuck", "restart") or acts >= max_actions:
                if (start and not start_repeat and not then_white and not then) or bases >= max_bases:
                    break
                item = clone(next(next_ones)) if start and not then_white else new_item()
                bases += 1
                acts = 0
                spent += cost(BASE)
                uses[BASE] = uses.get(BASE, 0) + 1
                continue
            acts += 1
            total += 1
            names = policy.cost_names(act)
            before = item_score(goal, item)
            if act.get("lock"):
                # Hinekora's Lock: preview the Exalted Orb; keep it if it lands a wanted stat, else a Divine Orb
                # uses up the preview and the item stays as it was
                spent += cost(LOCK)
                uses[LOCK] = uses.get(LOCK, 0) + 1
                trial = clone(item)
                sim.apply(trial, act)
                if item_score(goal, trial) > before:
                    item = trial
                    for nme in names:
                        spent += cost(nme)
                        uses[nme] = uses.get(nme, 0) + 1
                else:
                    spent += cost(DIVINE)
                    uses[DIVINE] = uses.get(DIVINE, 0) + 1
            else:
                if record and act["use"] in ("Annulment", "Chaos", "PerfectEssence", "AbyssEssence"):
                    cand = _removable(item, act, sim.pool)
                    if cand:
                        rm = res.rm.setdefault(step, [0, 0])
                        rm[0] += sum(1 for m in cand if not goal.good(m))
                        rm[1] += len(cand)
                if not sim.apply(item, act):
                    acts = max_actions          # the game refuses: this base is done for
                    continue
                for nme in names:
                    spent += cost(nme)
                    uses[nme] = uses.get(nme, 0) + 1
            if record:
                st = res.steps.setdefault(step, [0, 0])
                st[0] += 1
                if act["use"] in ("Fracture", "Reforge", "Upgrade", "Bloodmark"):
                    # a hit = a wanted mod got locked (fracture) / the reforge locked one of your stats
                    if any(goal.good(m) and m[1] in item["locked"] for m in item["mods"]):
                        st[1] += 1
                elif item_score(goal, item) > before:
                    st[1] += 1
                nxt = policy.next_action(item)
                res.trans[(step, nxt[0])] = res.trans.get((step, nxt[0]), 0) + 1
        res.spent += spent
        if ok:
            res.done += 1
            res.costs.append(spent)
            res.based.append(bases)
    return res


def _removable(item, act, pool=None):
    """The mods a removing currency could take (side omen, Whittling, Omen of Light, fractured mods). pool: a Perfect Essence without
    an omen takes from its own side when that is full."""
    free = [m for m in item["mods"] if m[1] not in item["locked"]]
    if pool is not None and act["use"] == "PerfectEssence" and not act.get("side") and act["essence"][0] not in open_sides(item, pool):
        act = dict(act, side=act["essence"][0])
    if act.get("light"):
        dm = item.get("desmods") or ()
        return [m for m in free if m[1] in dm]
    if act.get("side"):
        free = [m for m in free if m[5] == act["side"]]
    if act.get("low") and free:
        lo = min(m[2] for m in free)
        free = [m for m in free if m[2] == lo]
    return free


def clone(item):
    out = {"rarity": item["rarity"], "mods": list(item["mods"]), "locked": set(item.get("locked", ())),
           "corrupted": item.get("corrupted", False), "desmods": set(item.get("desmods", ())),
           "crafted": set(item.get("crafted", ()))}
    for k in ("bone", "slots", "crafts"):
        if k in item:
            out[k] = item[k]
    return out


def item_score(goal, item):
    """Progress as one number: wanted stats on the item (counting each group up to its need)."""
    return sum(min(h, n) for h, n in goal.progress(item["mods"]))


# ---------------------------------------------------------------------------------------------------------------
# finding routes
# ---------------------------------------------------------------------------------------------------------------
def essence_options(goal, cls, essences, pool=None):
    """Essences whose guaranteed mod is a wanted stat on this item type: (normal ones, perfect ones/alloys)."""
    norm, perf = [], []
    for name, e in (essences or {}).items():
        hits = [eq for row, eq, want in essence_matches(goal, pool, cls, essences, name) if want is not None]
        if hits:
            (norm if e["on"] == "magic" else perf).append((-max(m[2] for m in hits), name))
    # best tier first, so the search tries the strongest essences for each stat
    return [n for _l, n in sorted(norm)], [n for _l, n in sorted(perf)]


def near_essences(goal, pool, cls, essences):
    """Lesser/normal/greater essences that add one of your stats, but below the tier you asked for:
    [(essence, text it adds, want, its tier on this base)], best tier first."""
    out = []
    covered = set()
    for name, e in (essences or {}).items():
        if e["on"] == "magic":
            covered |= {w for _r, _eq, w in essence_matches(goal, pool, cls, essences, name) if w is not None}
    for name, e in (essences or {}).items():
        if e["on"] != "magic":
            continue
        for row, eq, want in essence_matches(goal, pool, cls, essences, name):
            if want is not None or eq is None:
                continue
            for w in goal.wants:
                if w.side == row[0] and w.family == eq[0] and w not in covered:
                    lad = sorted([m for m in pool.base[w.side] if m[0] == w.family], key=lambda m: -m[2])
                    tier = next((i + 1 for i, m in enumerate(lad) if m[1] == eq[1]), None)
                    if tier:
                        out.append((name, row[5], w, tier))
    best = {}
    for name, text, w, tier in sorted(out, key=lambda x: x[3]):
        best.setdefault(w, (name, text, w, tier))
    return list(best.values())


def needed_ilvl(goal, pool, wants=None):
    """The lowest item level at which every accepted tier of every wanted stat can still roll (and the Well of
    Souls still offers lich mods). A base at this level has the same or better odds than at pool.ilvl (fewer
    high-level junk mods), so pricing it there never makes a route look cheaper than it is. Stats this function
    can't place (essence-only) keep pool.ilvl. wants: only these stats, for an item that has the others already."""
    need = 1
    for w in goal.wants if wants is None else wants:
        lv = [pool.by_id[i][1][2] for i in w.ids if i in pool.by_id]
        dv = [pool.des_by_id[i][1][2] for i in w.ids if i in pool.des_by_id]
        if dv:
            need = max(need, *dv)
        if lv:
            need = max(need, *lv)
        if lv and w.family in FLUX:                                    # a Flux makes it from another resistance, whose highest tier can need a higher level
            need = max(need, *(m[2] for m in pool.base[w.side] if m[0] in FLUX))
        if not lv and not dv:
            return pool.ilvl
    return min(pool.ilvl, need)


def lowest_ilvl(goal, pool):
    """The lowest item level where every wanted stat still has at least one accepted tier (its top tiers may be
    out of reach there). Below needed_ilvl this changes the odds: see ilvl_odds."""
    need = 1
    for w in goal.wants:
        lv = [pool.by_id[i][1][2] for i in w.ids if i in pool.by_id]
        dv = [pool.des_by_id[i][1][2] for i in w.ids if i in pool.des_by_id]
        if dv:
            need = max(need, min(dv))
        if lv:
            need = max(need, min(lv))
        if not lv and not dv:
            return pool.ilvl
    return min(pool.ilvl, need)


def ilvl_odds(goal, pool, ilvl):
    """[(want label, how many times rarer per Perfect Exalted Orb at `ilvl` than at pool.ilvl)] for the stats
    that lose tiers there (1.0 or less are left out)."""
    low = Pool({k: list(pool.base[k]) for k in ("prefix", "suffix")}, ilvl, slots=tuple(pool.slots.values()))
    out = []
    for w in goal.wants:
        if not any(i in pool.by_id for i in w.ids):
            continue
        p1 = pool.chance(w.side, RARE_MIN["Perfect"], w.ids)
        p2 = low.chance(w.side, RARE_MIN["Perfect"], w.ids)
        if p1 > 0 and (p2 <= 0 or p1 / p2 > 1.05):
            out.append((w.label, p1 / p2 if p2 > 0 else float("inf")))
    return out


def loosen_tip(goal, pool, cost_div, min_div=10.0):
    """A money saver for a costly goal: accepting one more tier of the rarest stat, and how much likelier that
    makes it. None when the craft is cheap or no stat gets much likelier."""
    if cost_div < min_div:
        return None
    for w, p in hardest_stats(goal, pool, 3):
        lad = sorted([m for m in pool.base.get(w.side, []) if m[0] == w.family], key=lambda m: -m[2])
        depth = sum(1 for m in lad if m[1] in w.ids)
        if depth >= len(lad) or depth != len(w.ids):
            continue
        wider = make_want(pool, w.side, w.family, depth + 1, w.label)
        p2 = pool.chance(w.side, RARE_MIN["Perfect"], wider.ids)
        if p > 0 and p2 / p >= 1.5:
            tiers = "T1 only" if depth == 1 else f"T1 to T{depth}"
            return (f"Money saver: {w.label} is the rarest stat ({tiers}: {one_in(p)} per Perfect Exalted Orb). "
                    f"Accepting T{depth + 1} too makes it about {p2 / p:.1f}x as likely.")
    return None


def hardest_stats(goal, pool, n=3):
    """The rarest stats of a goal: [(want, chance per Perfect Exalted Orb on its side)], rarest first."""
    out = []
    for w in goal.wants:
        if not any(i in pool.by_id for i in w.ids):
            continue
        out.append((w, pool.chance(w.side, RARE_MIN["Perfect"], w.ids)))
    return sorted(out, key=lambda x: x[1])[:n]


def _pol(goal, pool, cls, essences, **o):
    return Policy(goal, pool, o, essences, cls)


def _different(ranked, most, result=lambda x: x):
    """The first `most` that aren't the same route: with a choice that never comes up (the orbs for a magic item, when you start from a rare) two
    settings use exactly the same currencies in the same runs. Without this the places went to copies, and cheaper routes were never tried."""
    out, had = [], set()
    for x in ranked:
        r = result(x)
        same = (r.runs, r.done, round(r.spent, 9), tuple(sorted(r.uses.items())))
        if same not in had:
            had.add(same)
            out.append(x)
            if len(out) == most:
                break
    return out


def best_routes(goal, pool, cls, price=None, base_price=0.0, essences=None, omens_ok=True, lock_ok=True,
                start=None, screen_runs=40, final_runs=500, seed=7, progress=None, allowed=None,
                start_repeat=False, worth=None):
    """The cheapest, safest (lowest cost in a bad run: 9 in 10 cost less) and simplest (fewest kinds of currency)
    routes. Two rounds: orb tiers first, then the other choices on the two best tier pairs.
    allowed(name) -> False drops routes that would use that currency (an omen with no market price, say).
    worth: what the finished item sells for. Routes far above that aren't played to the end, and when the first round finds nothing within 15 times of it, its
    best one is the answer ("far": True): the later rounds made one at most 5 times cheaper (27 Dec 2026), so its cost is only "far too much".
    Returns {"cheapest", "safest", "simplest": Result or None, "all": [Result]}."""
    norm, perf = essence_options(goal, cls, essences, pool)
    seen = {}
    best = [4 * worth if worth else float("inf")]

    def run(pol, n):
        k = pol.key()
        if k in seen and seen[k].runs >= n:
            return seen[k]
        cap = 12 * best[0] if best[0] < float("inf") else None
        # a route already 3x dearer than the best after 12 runs can't win any card: stop it there
        pr = (12, 3 * best[0]) if cap else None
        r = simulate(pol, runs=n, seed=seed, price=price, base_price=base_price, start=start, budget=cap,
                     max_actions=250, max_bases=60, start_repeat=start_repeat, work=40000, prune=pr)
        if allowed and any(c and not allowed(nm) for nm, c in r.uses.items() if nm != BASE):
            r.done = 0
        seen[k] = r
        if r.done >= max(3, n // 10):
            best[0] = min(best[0], r.mean_cost())
        return r

    omen_set = (False, True) if omens_ok else (False,)
    round1 = [dict(mtier=mt, rtier=rt, omens=om, seed=sd) for mt in TIERS for rt in TIERS for om in omen_set
              for sd in ("any", "hard")]
    fixes = ("annul", "chaos", "whittle") if omens_ok else ("annul",)
    # progress: a final check (500 runs) weighs about as much as 8 screens (40 runs, most stopped early)
    FW = 8
    tot = [len(round1) + 3 * len(fixes) * 2 * (1 + min(2, len(norm))) * (1 + min(2, len(perf))) * 2 + 24 + 10 * FW]
    done = [0]

    def tick(w=1):
        done[0] += w
        if progress:
            progress(min(done[0], tot[0] - 1), tot[0])

    r1 = []
    for o in round1:
        r1.append((run(_pol(goal, pool, cls, essences, **o), screen_runs), o))
        tick()
    r1 = [x for x in r1 if x[0].done]
    if not r1:
        # a hard goal: the quick screen gives a base up too early. Try the strong routes with room to work.
        deep = []
        for o in (dict(mtier="Perfect", rtier="Perfect", omens=True, fix="chaos"),
                  dict(mtier="Perfect", rtier="Perfect", omens=True, fix="annul", seed="hard"),
                  dict(mtier="Perfect", rtier="Perfect", omens=True, fix="whittle"),
                  dict(mtier="Greater", rtier="Perfect", omens=True, fix="chaos", magic="annul"),
                  dict(mtier="Perfect", rtier="Perfect", omens=True, fix="chaos", des="last"),
                  dict(mtier="Perfect", rtier="Perfect", omens=False, fix="chaos")):
            if not omens_ok:
                o["omens"] = False
            pol = _pol(goal, pool, cls, essences, **o)
            r = simulate(pol, runs=12, seed=seed, price=price, base_price=base_price, start=start, max_actions=900,
                         max_bases=60, start_repeat=start_repeat, work=120000)
            if allowed and any(c and not allowed(nm) for nm, c in r.uses.items() if nm != BASE):
                r.done = 0
            tick()
            if r.done:
                seen[pol.key()] = r
                deep.append((r, o))
        if not deep:
            return {"cheapest": None, "safest": None, "simplest": None, "all": [], "hard": hardest_stats(goal, pool)}
        r1 = sorted(deep, key=lambda x: x[0].mean_cost())
    r1.sort(key=lambda x: x[0].mean_cost())
    if worth and r1[0][0].mean_cost() > 15 * worth:
        top = r1[0][0]
        return {"cheapest": top, "safest": top, "simplest": top, "all": [top], "far": True}
    tops = [o for _r, o in _different(r1, 3, lambda x: x[0])]
    for o in tops:
        for fx in fixes:
            for mg in ("new", "annul"):
                for es in [""] + norm[:2]:
                    for pe in [""] + perf[:2]:
                        for lk in ((False, True) if (lock_ok and o["omens"]) else (False,)):
                            o2 = dict(o)
                            o2.update(fix=fx, magic=mg, essence=es, perfect=pe, lock=lk)
                            run(_pol(goal, pool, cls, essences, **o2), screen_runs)
                            tick()
    # round 3: desecration (last-slot pick, blocker, bone tier, Echoes, Light, Abyss Mark) on the best routes so far
    pol0 = _pol(goal, pool, cls, essences)
    if pol0.bone_kind and any(w.ids & pol0.reveal_ids(w.side) for w in goal.wants):
        # Ancient bone + Abyssal Echoes is the common player finisher: min level 40 options, one reroll
        variants = [dict(des="last"), dict(des="last", bone="Ancient"), dict(des="last", echoes=True),
                    dict(des="last", bone="Ancient", echoes=True),
                    dict(des="block"), dict(des="block", light=True), dict(des="last", light=True),
                    dict(des="last", abyss=True)]
        if pool.ilvl <= 64:
            variants.append(dict(des="last", bone="Gnawed"))
    else:
        variants = []
    if blood_only(goal, pool):
        variants += [dict(bfirst=True), dict(bfirst=True, omens=True, rtier="Perfect")]
    # round 3 also tries the Fracturing Orb and Forgemarks (the league's Reforging Bench)
    variants += [dict(fracture=True)]
    if forge_material(cls, "Perfect"):
        variants += [dict(forge="Perfect"), dict(forge="Greater")]
        if any(v.get("des") for v in variants):
            # desecrate, then a Perfect Forgemark on what's left (seen in player crafts, 2026-12)
            variants.append(dict(des="last", bone="Ancient", echoes=True, forge="Perfect"))
    if forge_ok(cls, "Forgemark", pool.ilvl) and forge_material(cls, "Forgemark"):
        variants.append(dict(forge="Forgemark"))
    if pool.ilvl <= UPGRADE_MAX_ILVL and upgrade_material(cls):
        variants.append(dict(upgrade=True))
    if any(w.family in FLUX for w in goal.wants):
        variants.append(dict(flux=True))
    tot[0] = done[0] + 3 * len(variants) + 10 * FW      # now the rest is known
    if variants:
        top = _different(sorted([r for r in seen.values() if r.done], key=Result.mean_cost), 3)
        for r in top:
            for v in variants:
                o = dict(r.policy.o)
                o.update(v)
                run(_pol(goal, pool, cls, essences, **o), screen_runs)
                tick()
    pool_r = [r for r in seen.values() if r.done and r.runs >= min(screen_runs, 20)]
    pool_r = pool_r or [r for r in seen.values() if r.done]
    # "simplest" is only ever shown within 2.5x of the cheapest: don't spend final runs on dearer ones
    lo = min((r.mean_cost() for r in pool_r), default=float("inf"))
    simple_r = [r for r in pool_r if r.mean_cost() <= 3 * lo]
    shortlist = (_different(sorted(pool_r, key=Result.mean_cost), 4) + _different(sorted(pool_r, key=Result.pct_cost), 3) +
                 _different(sorted(simple_r, key=lambda r: (len(r.kinds()), r.mean_cost())), 3))
    finals = {}
    tot[0] = done[0] + FW * len({r.policy.key() for r in shortlist})
    for r in shortlist:
        k = r.policy.key()
        if k not in finals:
            finals[k] = simulate(r.policy, runs=final_runs, seed=seed + 1, price=price, base_price=base_price,
                                 start=start, max_actions=900 if r.policy.o["rtier"] == "Perfect" else 250,
                                 max_bases=400, start_repeat=start_repeat, work=250000)
            tick(FW)
    if allowed:              # a final run can use something the short screen never needed: no price, no route
        for r in finals.values():
            if any(c and not allowed(nm) for nm, c in r.uses.items() if nm != BASE):
                r.done = 0
    allr = [r for r in finals.values() if r.done]
    if not allr:
        return {"cheapest": None, "safest": None, "simplest": None, "all": []}
    by_sig = {}
    for r in sorted(allr, key=Result.mean_cost):
        by_sig.setdefault(signature(r), r)
    allr = list(by_sig.values())
    good = [r for r in allr if r.done >= max(5, final_runs // 20)] or allr
    cheapest = min(good, key=Result.mean_cost)
    safest = min(good, key=lambda r: (r.pct_cost(), r.mean_cost()))
    simple_pool = [r for r in good if r.mean_cost() <= 2.5 * cheapest.mean_cost()] or good
    simplest = min(simple_pool, key=lambda r: (len(r.kinds()), r.mean_cost()))
    # the same route can win twice: then it carries both names and the card shows once
    same = {"safest": safest is cheapest, "simplest": simplest is cheapest or simplest is safest}
    if progress:
        progress(tot[0], tot[0])
    return {"cheapest": cheapest, "safest": safest, "simplest": simplest, "same": same,
            "all": sorted(allr, key=Result.mean_cost)}


def fill_up(pool, start, hits, value, price, runs=4000, seed=7, full=None):
    """The cheap try: Exalted Orbs into the open slots of a rare, one after the other, until a good stat lands or it's full. Nothing gets repaired, so what the item has can't be lost,
    and one without a hit still sells for `full` (what full ones go for; None: as much as now, `value`). hits: [(mod ids that are good enough, what it sells for with one of them)]. price(name) -> cost of one use or None.
    The kind of orb that brings the most: {"tier", "side" (its omen, "" = none), "orb", "omen", "p" (chance of a hit), "sell" (average of the hits), "cost" (average), "most" (every slot
    filled), "slots", "gain" (what's left over on average, against selling it as it is)}, or None (no room, not a rare, no orb with a price)."""
    room = sum(holds(start, pool)[s] - sum(1 for m in start["mods"] if m[5] == s) for s in open_sides(start, pool))
    if start["rarity"] != "rare" or not room or not hits:
        return None
    by_id = {}
    for ids, sell in hits:
        for i in ids:
            by_id[i] = max(sell, by_id.get(i, 0.0))
    best = None
    for tier in TIERS:
        orb = "Exalted Orb" if tier == "Orb" else f"{tier} Exalted Orb"
        if price(orb) is None or RARE_MIN[tier] > pool.ilvl:
            continue
        for side in ("", "prefix", "suffix"):
            omen = {"prefix": "Omen of Sinistral Exaltation", "suffix": "Omen of Dextral Exaltation"}.get(side, "")
            if omen and (price(omen) is None or side not in open_sides(start, pool)):
                continue
            each, sim = price(orb) + (price(omen) if omen else 0.0), Sim(pool, random.Random(seed))
            slots = room if not side else holds(start, pool)[side] - sum(1 for m in start["mods"] if m[5] == side)
            got, used, sold = 0, 0, 0.0
            for _ in range(runs):
                item = clone(start)
                for _slot in range(slots):
                    used += 1
                    if not sim.apply(item, {"use": "Exalted", "tier": tier, "side": side or None}):
                        break
                    new = by_id.get(item["mods"][-1][1])
                    if new:
                        got, sold = got + 1, sold + new
                        break
            p, sell, cost = got / runs, sold / got if got else 0.0, used / runs * each
            gain = p * sell + (1 - p) * (value if full is None else min(value, full)) - value - cost
            if best is None or gain > best["gain"]:
                best = {"tier": tier, "side": side, "orb": orb, "omen": omen, "p": p, "sell": sell, "cost": cost, "most": slots * each, "slots": slots, "gain": gain}
    return best


def recheck(routes, goal, pool, cls, price=None, base_price=0.0, essences=None, start=None, start_repeat=False,
            allowed=None, n=4, runs=300, seed=9):
    """The cheapest of the best routes `best_routes` already found, played again from another start (a part-done
    magic base) or on another pool (cheaper lower item level bases). Much faster than a new search: the same
    routes win there, only the start or the odds change. Returns a Result or None."""
    pols, keys = [], set()
    cands = [routes.get(k) for k in ("cheapest", "safest", "simplest")] + list(routes.get("all") or [])
    for r in cands:
        if r is None:
            continue
        k = r.policy.key()
        if k in keys:
            continue
        keys.add(k)
        pols.append(Policy(goal, pool, dict(r.policy.o), essences, cls))
        if len(pols) >= n:
            break
    best = None
    for pol in pols:
        r = simulate(pol, runs=runs, seed=seed, price=price, base_price=base_price, start=start,
                     start_repeat=start_repeat, max_actions=900 if pol.o["rtier"] == "Perfect" else 250,
                     max_bases=400, work=150000,
                     budget=12 * best.mean_cost() if best else None)
        if allowed and any(c and not allowed(nm) for nm, c in r.uses.items() if nm != BASE):
            continue
        if r.done >= max(5, runs // 20) and (best is None or r.mean_cost() < best.mean_cost()):
            best = r
    return best


# ---------------------------------------------------------------------------------------------------------------
# the written guide
# ---------------------------------------------------------------------------------------------------------------
def percent(p):
    """0.0417 -> "4%", 0.0017 -> "0.2%"."""
    x = 100 * p
    return f"{x:.0f}%" if x >= 1.95 else f"{x:.1f}%" if x >= 0.095 else f"{x:.2f}%" if x >= 0.0095 else "under 0.01%"


def odds(p, about=False, of=""):
    """A chance both ways (the owner's wish, 29 Dec 2026): "1 in 24 (4%)". about: "about 1 in 24 (4%)". of="bases": "1 in 24 bases (4%)"."""
    if not p or p <= 0:
        return "rarely"
    if p >= 0.95:
        return "almost always"
    n = 1 / p
    if n < 1.9:
        return percent(p)
    n = f"{n:.1f}".replace(".0", "") if n < 9.95 else f"{n:,.0f}"
    return f"{'about ' if about else ''}1 in {n}{' ' + of if of else ''} ({percent(p)})"


def one_in(p):
    return odds(p, True)


def _act_text(policy, step):
    """The instruction for a step: what to activate and use."""
    o = policy.o
    rt, mt = o["rtier"], o["mtier"]
    if step == "trans":
        return f"Use {a(orb('Transmutation', mt))} on each base"
    if step == "aug":
        return f"Use {a(orb('Augmentation', mt))} to fill the other side"
    if step == "magic_annul":
        return f"After a miss: use {a(ANNUL)}"
    if step == "essence":
        e = policy.ess or policy.bonus
        what = e[3].replace("—", "-") if e else "its stat"
        name = o["essence"] if policy.ess else o.get("bonus", "")
        return f"Use {a(name)}: it makes the item rare and gives {what}"
    if step == "regal":
        return f"Use {a(orb('Regal', rt))}"
    if step in ("exalt_prefix", "exalt_suffix"):
        sd = step.split("_")[1]
        return f"Activate {OMEN['exalt_' + sd]}, then use {a(orb('Exalted', rt))}"
    if step == "exalt":
        return f"Use {a(orb('Exalted', rt))}"
    if step in ("annul_prefix", "annul_suffix"):
        sd = step.split("_")[1]
        return f"After a miss: activate {OMEN['annul_' + sd]}, then use {a(ANNUL)}"
    if step == "annul":
        return f"After a miss: use {a(ANNUL)}"
    if step == "whittle":
        return f"After a miss: activate {OMEN['whittle']}, then use {a(orb('Chaos', rt))}"
    if step in ("chaos_prefix", "chaos_suffix"):
        sd = step.split("_")[1]
        lead = f"activate {OMEN['chaos_' + sd]}, then " if o["omens"] else ""
        return f"After a miss: {lead}use {a(orb('Chaos', rt))}"
    if step == "chaos":
        return f"After a miss: use {a(orb('Chaos', rt))}"
    if step in ("pess_prefix", "pess_suffix"):
        sd = step.split("_")[1]
        lead = f"activate {OMEN['cryst_' + sd]}, then " if o["omens"] else ""
        return f"After a miss: {lead}use {a(o['perfect'])}"
    if step == "lock":
        return f"Last stat: use {LOCK} on the item, then hover {a(orb('Exalted', rt))} over it to see the result"
    if step in ("room_prefix", "room_suffix"):
        sd = step.split("_")[1]
        return f"Activate {OMEN['exalt_' + sd]}, then use {a(orb('Exalted'))} to add a {sd}"
    if step == "room":
        return f"Use {a(orb('Exalted'))} to add a mod"
    if step in ("des", "des_prefix", "des_suffix"):
        sd = step.split("_")[1] if "_" in step else ""
        other = {"prefix": "suffix", "suffix": "prefix"}.get(sd, "")
        omens = ([f"{OMEN['nec_' + sd]} (only while a {other} is still open)"] if sd else [])
        lichs = {lich_of(sorted(w.ids)[0]) for w in policy.dw} if policy.faction_ok else set()
        omens += [FACTION_OMEN[f] for f in sorted(lichs) if f]
        bone = bone_name(policy.cls, o["bone"])
        lead = f"Activate {' and '.join(omens)}, then use" if omens else "Use"
        return f"{lead} {a(bone)}"
    if step == "reveal":
        return "Reveal it at the Well of Souls" + (f" with {OMEN['echoes']} active" if o["echoes"] else "")
    if step == "light":
        return f"After a miss: activate {OMEN['light']}, then use {a(ANNUL)}"
    if step == "fracture":
        return f"Use {a(FRACTURE)}"
    if step == "forge":
        return (f"Mark every unwanted modifier, each with its own {forge_material(policy.cls, o['forge'])}, then reforge at the Reforging "
                f"Bench")
    if step == "upgrade":
        return (f"Mark each stat that's one tier short with {upgrade_material(policy.cls)}, then reforge at the "
                f"Reforging Bench")
    if step == "blood":
        return (f"Put a Bloodmark on an unwanted suffix with {policy.vial[1] if policy.vial else 'a Bloodvial'}, then "
                f"reforge at the Reforging Bench")
    if step == "flux":
        return "Use an Arcane Flux to turn an unwanted resistance into the one you want"
    if step in ("abyss_prefix", "abyss_suffix"):
        sd = step.split("_")[1]
        return f"Activate {OMEN['cryst_' + sd]}, then use {a(ABYSS_ESSENCE)}"
    if step in ("eo_prefix", "eo_suffix"):
        sd = step.split("_")[1]
        names = " or ".join(dict.fromkeys(pe[4] for w, pe in policy.eo_pess.items() if w.side == sd)) or "the essence"
        lead = f"Activate {OMEN['cryst_' + sd]}, then use" if o["omens"] else "Use"
        return f"{lead} {a(names)}"
    return step


def summary(res):
    """One line about a route, from the steps it really uses."""
    if hasattr(res.policy, "in_short"):       # the calculated way (poe2_solver): every item has its own next step
        return res.policy.in_short(res)
    o = res.policy.o
    used = {s for s, v in res.steps.items() if v[0]}
    t = {"Orb": "", "Greater": "Greater ", "Perfect": "Perfect "}
    bits = [f"{t[o['mtier']]}Transmute" + (" + Augment" if "aug" in used else "")]
    if "essence" in used:
        bits.append(o["essence"] or o.get("bonus") or "an essence")
    elif "regal" in used:
        bits.append(f"{t[o['rtier']]}Regal")
    ex = [s for s in used if s.startswith("exalt") or s == "lock"]
    if ex:
        bits.append(f"{t[o['rtier']]}Exalted Orbs" + (" with side omens" if any("_" in s for s in ex) else ""))
    fixes = []
    if used & {"annul", "annul_prefix", "annul_suffix", "magic_annul"}:
        fixes.append("Annulment")
    if "whittle" in used:
        fixes.append("Whittling")
    if used & {"chaos_prefix", "chaos_suffix", "chaos"}:
        fixes.append("Chaos")
    if used & {"pess_prefix", "pess_suffix"}:
        fixes.append(o["perfect"])
    if "lock" in used:
        fixes.append("Hinekora's Lock")
    eo = [pe[4] for pe in res.policy.eo_pess.values()]
    if eo:
        bits.append(" and ".join(dict.fromkeys(eo)))
    if any(s.startswith("des") for s in used):
        d = f"{o['bone']} {res.policy.bone_kind} at the Well of Souls"
        if o["des"] == "block":
            d += " (blocker)"
        bits.append(d + (" with Echoes" if o["echoes"] else ""))
    if "light" in used:
        fixes.append("Omen of Light")
    if used & {"abyss_prefix", "abyss_suffix"}:
        bits.append("Essence of the Abyss")
    if "fracture" in used:
        bits.append("Fracturing Orb")
    if "forge" in used:
        bits.append(f"{forge_material(res.policy.cls, o['forge'])} at the Reforging Bench")
    if "flux" in used:
        bits.append("Arcane Flux")
    if "blood" in used and res.policy.vial:
        bits.append(f"{res.policy.vial[1]} (Bloodmark) at the Reforging Bench")
    if "upgrade" in used:
        bits.append(f"{upgrade_material(res.policy.cls)} (Upgrading Forgemarks) at the Reforging Bench")
    line = ", ".join(bits)
    if fixes:
        line += ". Misses: " + ", ".join(fixes)
    return line + "."


def signature(res):
    """Routes that play the same in practice have the same steps and currency."""
    return tuple(sorted(n for n in res.uses if res.uses[n] / max(1, res.done) > 0.02))


BLOOD_UNKNOWN = "the real odds of a Bloodvial"          # in Result.cost_unknown: the cost is then the least it takes
BLOOD_ODDS = "Nobody knows the odds of a Bloodvial. The app counts every stat in it as equally likely, but a player got the one he wanted only 7 times in 288 tries. It can cost far more."
BASICS = ("how", "basics")          # the lines of a step that explain how to click and what the words mean


def short_lines(st):
    """What to use and what to keep, in as few lines as it takes: the rest of a step only shows with its "More" (the owner: less text, 29 Dec 2026)."""
    if "short" in st:
        return st["short"]
    out = [x for x in st["lines"] if x[0] not in BASICS + ("note", "option")]
    return out or [x for x in st["lines"] if x[0] not in BASICS][:1]


def plain(label):
    """'+#% to Fire Resistance' -> 'Fire Resistance', '#% increased Armour' -> 'increased Armour'."""
    out = []
    for x in (label or "").split(" / "):
        x = re.sub(r"^Adds # to # ", "added ", x.strip())
        out.append(re.sub(r"^[+-]?[#\d.]+%? (to (?=\S))?", "", x).strip() or x)
    return " / ".join(out)


def lowest(pool, w):
    """The lowest roll of a wanted stat that still counts, the way the game writes it: '+36% to Fire Resistance'."""
    ms = [m for m in (pool.by_id.get(i, pool.des_by_id.get(i, (None, None)))[1] for i in w.ids) if m]
    if not ms:
        return plain(w.label)
    t = pool.text(min(ms, key=lambda m: m[2]))
    return re.sub(r"\((-?[\d.]+)\s*[-–]\s*(-?[\d.]+)\)", r"\1", t).replace("\n", " / ")


def asks(pool, w):
    """One line for a list of what counts: the lowest roll, and its tier where the app's number is the one the game shows (all tiers roll there)."""
    lad = [m for m in pool.base.get(w.side, []) if m[0] == w.family]
    n = sum(1 for m in lad if m[1] in w.ids)
    t = lowest(pool, w)
    if not n or len(lad) < 2:
        return t
    if n >= len(lad):
        return f"{t}  ·  any tier"
    return t + (" or more" if pool.ilvl < 82 else "  ·  T1" if n == 1 else f"  ·  T{n} or better")


def short_act(policy, step):
    """The title of a step for somebody who knows the orbs: 'Omen of Dextral Exaltation + Greater Exalted Orb' (_act_text says it in a sentence)."""
    o = policy.o
    t = _act_text(policy, step)
    if step in ("trans", "aug", "magic_annul", "regal", "exalt", "annul", "chaos", "whittle", "fracture") or step.startswith(("exalt_", "annul_", "chaos_", "pess_", "abyss_", "eo_", "des", "light", "room")):
        t = re.sub(r" on each base$| to fill the other side$| to add an? \w+$", "", t)
        miss = t.startswith("After a miss: ")
        t = re.sub(r"^After a miss: ", "", t)
        t = re.sub(r"\s*\(only while.*?\)", "", t)
        t = re.sub(r"^[Aa]ctivate (.*?), then use (?:an? )?(.*)$", lambda m: m[1].replace(" and ", " + ") + " + " + m[2], t)
        t = re.sub(r"^[Uu]se (?:an? )?", "", t)
        return ("After a miss: " if miss else "") + t
    if step == "essence":
        return o["essence"] if policy.ess else o.get("bonus") or t
    if step == "flux":
        return "Arcane Flux on an unwanted resistance"
    return t


def guide(res, base_name, ilvl, start_label=None):
    """The written steps for a route: [{"n", "id", "title", "lines": [(kind, text)], "uses": {name: n}}].
    kind: "want" (what this step is for) and one "prefix"/"suffix" line for each stat that counts, "keep" (green), "miss" (orange), "when" and "next" (when to use it, where to
    go then), "option" (blue: another way, e.g. an essence), "note" (grey), and for somebody new to crafting "how" and "basics" (BASICS)."""
    pol = res.policy
    if pol is not None and getattr(pol, "pool", None) is not None:
        ilvl = min(ilvl, pol.pool.ilvl)       # a route worked out on lower item level bases
    if hasattr(pol, "written"):               # the calculated way (poe2_solver)
        return pol.written(res, base_name, ilvl, start_label)
    full = sum(pol.pool.slots.values())       # the lines a rare of this base holds
    used = sorted((s for s in res.steps if res.steps[s][0]), key=_rank)
    steps = [{"id": "intro", "title": "Read this first", "lines": intro_lines(pol, base_name), "uses": {}}]
    if res.uses.get(BASE):
        need = needed_ilvl(pol.goal, pol.pool) if pol else ilvl
        low = [("note", f"Item level {need} is enough for the tiers you accept, and often far cheaper than {ilvl}.")] if need < ilvl else []
        if start_label:
            title = f"Buy magic {base_name} bases that already have {start_label} (item level {ilvl} or higher)"
            low = [("note", "With nothing else on it that you'd have to remove. The steps below start from it."),
                   ("basics", "Someone else already rolled that stat, so you skip that step.")]
        else:
            title = f"Buy white {base_name} bases, item level {min(need, ilvl)} or higher"
            low = low + [("basics", "White is normal rarity. A failed base can't be wiped in PoE2: put it aside.")]
        steps.append({"id": "buy", "title": title, "lines": low, "ilvl": min(need, ilvl),
                      "uses": {BASE: res.per_item(BASE)}})
    ids_main = [s for s in used if not s.startswith(("magic_annul", "annul", "chaos", "pess_", "whittle", "light"))]
    fixes = [s for s in used if s not in ids_main]
    num = {"buy": 1} if res.uses.get(BASE) else {}
    for s in ids_main:
        num[s] = len(num) + 1
    for s in fixes:
        num[s] = len(num) + 1
    num["done"] = len(num) + 1

    def go(target):
        return f"step {num[target]}" if target in num else "the next step"

    def nexts(step):
        out = {}
        tot = 0
        for (a, b), c in res.trans.items():
            if a == step:
                out[b] = out.get(b, 0) + c
                tot += c
        return out, tot

    def then_line(step, skip=()):
        """Where to go after this step: 'Then: slot open: step 5 · side full of junk: step 6'. skip: steps the text above it already named."""
        nx, tot = nexts(step)
        if step == "forge":                                                     # one try only, and it seldom lands: say where a hit leads even if the planner's runs had none
            nx.setdefault("done", 0)
        parts, seen = [], set()
        for b, c in sorted(nx.items(), key=lambda kv: (kv[0] != "done", -kv[1])):
            where = ("again" if b == step else "new base" if b in ("stuck", "restart") else f"step {num[b]}" if b in num else None)
            if not tot or (c / tot < 0.01 and b != "done") or where is None or b in skip or where in seen:
                continue
            seen.add(where)
            said = cond(b, step)
            same = next((p for p in parts if p[0] == said), None)
            if same:                                                            # the same words never lead to two places: "full of junk: step 8 or 9"
                same[1].append(where)
            else:
                parts.append((said, [where]))
        if not parts:
            return None
        to = lambda ws: ws[0] + "".join(" or " + w.replace("step ", "") for w in ws[1:])
        return "Then: " + (to(parts[0][1]) if len(parts) == 1 else " · ".join(f"{cd}: {to(ws)}" for cd, ws in parts)) + "."

    def cond(b, step):
        """What is true on the item when the craft goes on with step b after `step`, in a few words."""
        side = b.rsplit("_", 1)[-1] if b.endswith(("_prefix", "_suffix")) else ""
        if b == "done":
            return "all stats on"
        if b == step:
            return ("not yet" if step.startswith(("chaos", "whittle")) else (f"a {side} missing, and one is open" if side else "one missing, and it's open") if step.startswith(("exalt", "room")) else
                    "an unwanted modifier still in the way" if step.startswith(("annul", "pess")) else "still missing")
        if b in ("stuck", "restart"):
            return "it can't get there any more"
        if b.startswith("des"):
            return f"{' or '.join(plain(w.label) for w in pol.dw) or 'the last stat'} missing, and it's open"
        for start, words in (("exalt", f"a {side} missing, and one is open" if side else "one missing, and it's open"), ("room", "one more is open"), ("lock", "only one missing"),
                             ("whittle", "full, and the lowest-level modifier is unwanted"),
                             (("annul", "chaos", "pess"), f"{side}es full, with an unwanted one" if side else "only the side you need is full" if "forge" in num else "full, with unwanted modifiers"),
                             ("reveal", "the bone is on"), ("light", "an unwanted modifier from the Well in the way"), ("eo_", "the essence's stat missing"), ("abyss", "the last stat's side full"),
                             (("aug", "regal", "essence"), "ready"), ("forge", f"all {full} modifier slots full, some unwanted"), ("fracture", "4 or more modifiers, half of them yours"), ("flux", "a resistance of the wrong element"),
                             ("blood", "an unwanted suffix on"), ("upgrade", "all on, some one tier short")):
            if b.startswith(start):
                return words
        return "otherwise"

    def listed(ws, head, to=None):
        """The whole list of what counts: a heading, then one line for each stat. to: {label: where it leads}."""
        return [("want", head)] + [(w.side, asks(pol.pool, w) + (f"  →  {to[w.label]}" if to and w.label in to else "")) for w in sorted(ws, key=lambda w: w.side)]

    def odds_of(s, keep):
        """Two lines at most for a step that takes a stat off: how often it's junk, and what else can go."""
        rm = res.rm.get(s)
        out = []
        if rm and rm[1]:
            out.append(("note", f"Takes an unwanted modifier about {round(100 * rm[0] / rm[1])}% of the time (on the items the planner crafted)."))
        if keep and not (rm and rm[1] and rm[0] >= 0.99 * rm[1]):
            out.append(("miss", "Careful: it picks at random, so it can take a stat you want, too:"))
            out += [(w.side, asks(pol.pool, w)) for w in keep]
        return out

    for s in ids_main + fixes:
        hit = res.hit_rate(s)
        lines, skip = [], ()
        nx, tot = nexts(s)
        fwd = [b for b in nx if _rank(b) > _rank(s) and b not in fixes]
        sd = s.split("_")[1] if "_" in s and s != "magic_annul" else ""
        rolls = [w for w in pol._rollable(pol.goal.wants) if (not sd or w.side == sd) and w.label != start_label]
        slot = f"a {sd}" if sd else "a slot"
        side = f"{sd}es" if sd else "the item is"
        if s == "trans" and not pol._rollable(pol.goal.wants):
            lines.append(("keep", "Any result is fine: your stats come from an essence later."))
        elif s == "trans":
            br = {t: lb for t, lb in trans_branches(pol).items() if t in num}
            to = {lb: go(t) for t, lbs in br.items() for lb in lbs}
            lines += listed([w for w in rolls if w.label in to] or rolls, f"Want any one of these, {one_in(hit)}:", to if len(br) > 1 else None)
            if pol.o.get("seed") == "hard" and pol.hard:
                lines.append(("note", f"As a {pol.hard.side} only {plain(pol.hard.label)} counts: the hardest stat comes first."))
            lines.append(("miss", "Miss: next base."))
        elif s == "aug":
            ws = [w for w in rolls if not (pol.ess and w is pol.ess[2])]
            both = len({w.side for w in ws}) > 1
            lines += listed(ws, f"Want one of these on {'the' if both else 'its'} open side, {one_in(hit)}:")
            lines.append(("miss", f"Miss: {go('magic_annul')}." if pol.o["magic"] == "annul" else "Miss: new base."))
        elif s == "magic_annul":
            lines.append(("miss", f"1 in 2: takes the unwanted modifier ({go('aug')} again) or your good stat (new base)."))
        elif s == "essence" and pol.ess:
            lines += listed([pol.ess[2]], "For sure:")
            lines.append(("note", "An item takes one essence stat: no other essence after this."))
            lines.append(("basics", "Unless a socketed rune (Astrid's Creativity) allows two."))
        elif s == "essence" and pol.bonus:
            like = next((w for _n, _r, _e, w in similar_essences(pol.goal, pol.pool, pol.cls, pol.essences)
                         if _n == pol.o.get("bonus")), None)
            lines.append(("keep", f"A sure extra {pol.bonus[0]}, close to your {plain(like.label) if like else 'stats'}. A Regal Orb would add a random one."))
        elif s == "regal":
            lines += listed(rolls, "Hope for one of these, but keep it either way:") if rolls else [("note", "Any result is fine.")]
            near = near_essences(pol.goal, pol.pool, pol.cls, pol.essences)
            if near:
                lines.append(("option", "Or for sure at a lower tier (accept that tier in your stats to plan with it): "
                              + ", ".join(f"{plain(w.label)} T{tier}: {name}" for name, _t, w, tier in near) + "."))
            like = []
            for name, row, _eq, _w in similar_essences(pol.goal, pol.pool, pol.cls, pol.essences):
                pb = Policy(pol.goal, pol.pool, {"bonus": name}, pol.essences, pol.cls)
                room = pb.bonus is not None and pb.bonus_room([])
                like.append(f"{name} ({row[5].replace('—', '-')}" + ("" if room else f"; takes a {row[0]} your stats need") + ")")
            if like:
                lines.append(("option", "Or a sure extra that is close, but not one of your picks: " + ", ".join(like) + "."))
            counting, _pf = essence_options(pol.goal, pol.cls, pol.essences, pol.pool)
            if counting:
                w0 = next(w for _r, _e, w in essence_matches(pol.goal, pol.pool, pol.cls, pol.essences, counting[0])
                          if w is not None)
                lines.append(("option", f"Or {plain(w0.label)} for sure: {counting[0]} (the 'With an essence' route)."))
            elif pol.eo_pess or pol.dw:
                later = [f"{plain(w.label)} ({pe[4]})" for w, pe in pol.eo_pess.items()]
                later += [f"{plain(w.label)} (Well of Souls)" for w in pol.dw]
                lines.append(("note", f"Comes later, no orb gives it: {', '.join(later)}."))
            else:
                lines.append(("basics", "A Regal Orb adds a random modifier: nothing can promise one of your stats here except an essence."))
        elif s.startswith("exalt"):
            lines += listed(rolls, f"Want any one of these, {one_in(hit)}:")
            fx = [b for b in nx if b in fixes or b == "forge"]
            lines.append(("miss", f"Miss: again while {slot} is open." + (f" Nothing open any more: {go(fx[0])}." if len(fx) == 1 else "")))
            skip = (s, *fx) if len(fx) == 1 else (s,)                           # more than one way on: the last line says which one when
            if sd:
                lines += [("option", txt) for txt in perfect_options(pol, sd)]
            if pol.bw:
                lines.append(("note", "It also gives the Bloodmark a suffix to replace."))
        elif s == "lock":
            lines += listed(rolls, f"Look for one of these, {one_in(hit)}:")
            lines.append(("keep", "In the preview? Use that Exalted Orb: done."))
            lines.append(("miss", f"Not in it? Use a {DIVINE} instead (it uses up the preview, the item stays the same) and lock it again."))
            skip = tuple(nx)
        elif s.startswith("des"):
            ws = [w for w in pol.goal.wants if (not sd or w.side == sd) and (w in pol.dw or w.ids & pol.reveal_ids(w.side))]
            lines += listed(pol.dw or ws, "Only the Well of Souls gives this:" if pol.dw else "At the Well, hope for:" if pol.o["des"] == "block" else "For your last stat, so leave its slot open:")
            if pol.o["des"] == "block" and not pol.dw:
                lines.append(("note", "Not offered? Then take a blocker (next step)."))
            if sd:
                other = "suffix" if sd == "prefix" else "prefix"
                lines.append(("note", f"The Necromancy omen makes it a {sd}. No {other} open? Then skip the omen."))
            lines.append(("miss", f"Careful: never on an item with {full} modifiers, the bone would take a random one off."))
        elif s == "reveal":
            des_sides = {x.split("_")[1] for x in used if x.startswith("des_")}
            if "des" in used:
                des_sides |= {"prefix", "suffix"}
            for sd in ("prefix", "suffix"):
                ws = [w for w in pol.goal.wants if w.side == sd and (w.ids & pol.reveal_ids(sd))] if sd in des_sides else []
                if not ws:
                    continue
                _p, blk = reveal_odds(pol, sd, set().union(*[w.ids for w in ws]))
                lines.append(("want", f"Take one of these {sd}es if you still need it (how often it's offered, estimates" + (", with the reroll):" if pol.o["echoes"] else "):")))
                for w in ws:
                    lines.append((sd, f"{asks(pol.pool, w)}  ·  about {max(1, round(reveal_odds(pol, sd, set(w.ids), runs=300)[0] * 100))}%"))
                dead = any(w.side == sd for w in pol.dw) and not pol.o["light"]
                if blk is not None and not dead:
                    lines.append(("miss", f"Not offered? Take {pol.pool.text(blk)}: the next Exalted Orb can't roll that kind then." + (" Omen of Light takes it off later." if pol.o["light"] else "")))
            if pol.o["echoes"]:
                lines.append(("note", "Nothing you want? Press Reroll once: three new options, the first three are gone."))
            if pol.dw and not pol.o["light"]:
                lines.append(("miss", f"No {' or '.join(plain(w.label) for w in pol.dw)}? This item can't get it any more: keep it as it is, new base."))
            lines.append(("basics", "The game doesn't publish the Well of Souls rules. Known: on item level 65 or higher at least one option is a Well-only modifier when the item type has one for that side."))
        elif s == "fracture":
            lines.append(("when", "When: 4 or more modifiers (the desecrated one doesn't count), at least half of them yours."))
            lines += listed(pol.goal.wants, f"Locks one modifier at random, for good. Want, {one_in(hit) if hit else 'often'}:")
            lines.append(("miss", "An unwanted one locked: that slot is lost for good. Think twice on an expensive base."))
        elif s == "forge":
            mn = FORGE_MIN[pol.o["forge"]]
            lines.append(("when", f"When: the item is full ({full} modifiers), some are unwanted, nothing is fractured."))
            lines += listed(rolls, "Every unwanted modifier becomes a new random one" + (f" of level {mn} or higher" if mn else "") + ". Want:")
            lines.append(("miss", "Careful: every new modifier is locked for good, unwanted ones too. An item can be reforged only once."))
        elif s == "flux":
            lines.append(("when", "When: a resistance you want is missing, and one of another element is unwanted."))
            for w in pol.goal.wants:
                if w.family in FLUX:
                    lines.append((w.side, f"{asks(pol.pool, w)}  →  {FLUX[w.family]}"))
            lines.append(("miss", "Careful: it takes one of the other elements at random. Was it one you want? Then use that element's Flux next."))
        elif s == "blood":
            v = pol.vial
            lines.append(("when", "When: rare, with an unwanted suffix, nothing fractured yet. Do it early."))
            if v and pol.bw:
                lines += listed(pol.bw[:1], f"The unwanted suffix becomes a random one from {v[1]}'s list, locked for good. Want, {one_in(v[2])}:")
                lines.append(("miss", BLOOD_ODDS))
            lines.append(("miss", "Another one: it can't be removed, so new base."))
            skip = tuple(b for b in nx if b in ("restart", "stuck"))
        elif s == "upgrade":
            lines.append(("when", "When: all your stats are on, but some are one tier short (item level 35 or lower)."))
            lines.append(("keep", "Each marked stat goes up one tier and is locked for good. Nothing else changes."))
        elif s == "light":
            lines.append(("when", "When: an unwanted modifier from the Well of Souls takes a slot you need."))
            lines.append(("keep", "Takes off only the desecrated modifier, so you can desecrate again."))
        elif s.startswith("abyss_"):
            lines.append(("note", f"Swaps a random {sd} for Mark of the Abyssal Lord. The next bone replaces the Mark."))
            lines += odds_of(s, [w for w in pol.goal.wants if w.side == sd])
        elif s.startswith("eo_"):
            for w, pe in pol.eo_pess.items():
                if w.side == sd:
                    lines.append(("want", f"For sure, from {pe[4]}, in place of a random {sd if pol.o['omens'] else 'modifier'}:"))
                    lines.append((sd, pe[3].replace("—", "-")))
            keep = [w for w in pol.goal.wants if w not in pol.eo_pess and (w.side == sd or not pol.o["omens"])]
            lines.append(("when", f"When: an unwanted {sd} is on it. The more unwanted {sd}es, the safer." if pol.o["omens"] else "When: as few of your stats are on it as possible."))
            lines += odds_of(s, keep)
        elif s.startswith("room"):
            eo = ", ".join(plain(w.label) for w in pol.eo_pess if not sd or w.side == sd)
            lines.append(("when", f"When: the essence for {eo} has nothing to replace. Any {sd or 'modifier'} will do."))
        elif s == "whittle" or s.startswith(("pess", "annul", "chaos")):
            lines.append(("when", f"When: {'nothing is open' if not sd else f'no {sd} is open'}, a stat you want is missing" +
                          (", and the lowest-level modifier is unwanted (Alt shows the levels)." if s == "whittle" else " and an unwanted modifier is in the way.") +
                          (f" All {full} modifier slots full: {go('forge')} instead." if "forge" in num and "fracture" not in num and not (pol.dw or pol.eo or pol.bw) else "")))
            keep = [w for w in pol.goal.wants if not sd or w.side == sd]
            if s == "whittle":
                lines += listed(rolls, f"Swaps the lowest-level modifier, never another one. Want, {one_in(hit)} per orb:")
            elif s.startswith("pess") and pol.pess:
                lines += listed([pol.pess[2]], f"For sure, in place of a random {sd or 'modifier'}:")
                lines += odds_of(s, [w for w in keep if w is not pol.pess[2]])
            elif s.startswith("chaos"):
                lines += listed(rolls, f"Swaps a random {sd or 'modifier'} for a new one. Want, {one_in(hit)} per orb:")
                rm = res.rm.get(s)
                if rm and rm[1]:
                    lines.append(("note", f"Takes an unwanted modifier about {round(100 * rm[0] / rm[1])}% of the time (on the items the planner crafted)."))
                if not (rm and rm[1] and rm[0] >= 0.99 * rm[1]):
                    lines.append(("miss", "Careful: it picks at random, so it can take one of these off, too."))
            else:
                lines += odds_of(s, keep)
        hw = howto(pol, s)
        if hw:
            lines.insert(0, ("how", "How: " + hw))
        if s not in ("trans", "aug", "magic_annul"):
            tl = then_line(s, skip)
            if tl:
                lines.append(("next", tl))
        uses = {}
        st_uses = res.steps.get(s, [0, 0])[0] / res.done if res.done else 0
        names = pol.cost_names(_sample_act(pol, s))
        for nme in names:
            uses[nme] = res.per_item(nme) if s == "forge" else st_uses          # a Forgemark for each marked line
        if s == "lock":
            uses[LOCK] = res.per_item(LOCK)
            uses[DIVINE] = res.per_item(DIVINE)
        steps.append({"id": s, "title": short_act(pol, s), "lines": lines, "uses": uses})
    return numbered(steps + last_steps(res, used))


def last_steps(res, used):
    """The steps after the craft: what to do with the finished item."""
    pol, steps = res.policy, []
    done_lines = [("keep", "All your stats are on it." if all(n >= len(ws) for n, ws in pol.goal.groups) else
                   "It has the stats you asked for (of an 'Any of' group: as many as you set).")]
    done_lines.append(("note", f"Low numbers? A {DIVINE} rerolls them. No Vaal Orb: it corrupts the item and ends all crafting."))
    if pol.cls in ("Rings", "Amulets"):
        done_lines.append(("note", "Catalysts (Breach) add quality that boosts one kind of stat: use the kind that matches yours."))
    raised = plus4_kind(pol)
    if raised and any((it.get("crafted") for it in (res.start if isinstance(res.start, list) else [res.start]) if it)):       # a crafted stat is on it: the quality one (then it can be +4 already) or another
        raised = ""
    if raised and any(s in CRAFTED for s in used):
        done_lines.append(("note", f"The +3 to {raised} Skills can't become +4 on this route: that takes an {P4.ESSENCE}, and an item takes only one essence stat. A route without essences and Alloys "
                                   "leaves room for it."))
        raised = ""
    finish = quality_orb(pol.cls)
    if finish:
        done_lines.append(("note", f"Keeping it? {finish}s to 20% quality, an Artificer's Orb for a socket, then runes or Soul Cores. Do these last: on a base that fails they're lost."))
    done_lines.append(("note", "Very last, optional: Omen of Sanctification + a Divine Orb multiplies every number by a random 78% to 122% and locks the item for good."))
    steps.append({"id": "done", "title": "Done", "lines": done_lines, "uses": {}})
    if raised:                             # after "done": the other steps point to that one by its number
        steps.append({"id": "plus4", "title": f"Optional: make the +3 to {raised} Skills a +4", "uses": {P4.SAFE: 1, P4.ESSENCE: 1, P4.CATALYST[raised]: P4.NEED // P4.PER}, "lines": P4.at_the_end(raised, sum(min(n, sum(w.side == "prefix" for w in ws)) for n, ws in pol.goal.groups))})
    return steps


def numbered(steps):
    k = 0
    for st in steps:
        if st["id"] == "intro":
            st["n"] = "i"
            continue
        k += 1
        st["n"] = k
    return steps


def quality_orb(cls):
    """What raises the quality of this item type, or "" (jewellery has its catalysts, quivers and jewels nothing)."""
    if cls in ("Wands", "Staves", "Sceptres"):
        return "Arcanist's Etcher"
    if cls in ARMOUR_CLASSES:
        return "Armourer's Scrap"
    return "Blacksmith's Whetstone" if bone_kind(cls) == "Jawbone" and cls not in ("Quivers", "Tablet", "Traps") else ""


CRAFTED = ("essence", "pess_prefix", "pess_suffix", "abyss_prefix", "abyss_suffix")          # the steps that put a crafted stat on the item


def plus4_kind(pol):
    """"Melee", "Spell" or "Minion" when the goal has a level mod that can come as +3 here and that quality makes +4 (poe2_plus_four), else ""."""
    if pol.cls != "Amulets":
        return ""
    for w in pol.goal.wants:
        for i in w.ids:
            got = i in pol.pool.by_id and P4.level_mod([{"lines": [pol.pool.text(pol.pool.by_id[i][1])]}])
            if got and got[1] == 3 and got[2] in P4.CATALYST:
                return got[2]
    return ""


def howto(pol, step):
    """How to physically do a step in the game, for someone who never crafted."""
    o = pol.o
    mt, rt = o["mtier"], o["rtier"]
    omen = "First right-click the omen in your inventory once so it lights up (it's now active and the next matching " \
           "currency uses it up). "
    if step == "trans":
        return (f"Put the white bases in your inventory. Right-click the {orb('Transmutation', mt)}, then left-click a base: "
                "it turns blue (magic) with one random modifier. Check it, then do the next base.")
    if step == "aug":
        return f"Right-click the {orb('Augmentation', mt)}, then left-click the blue item: it gets a second modifier."
    if step == "magic_annul":
        return "Right-click the Orb of Annulment, then left-click the item: one random modifier disappears."
    if step == "essence":
        return "Right-click the essence, then left-click the blue item: it turns yellow (rare) with the essence's modifier."
    if step == "regal":
        return f"Right-click the {orb('Regal', rt)}, then left-click the blue item: it turns yellow (rare) and gains a third modifier."
    if step.startswith(("exalt", "room")) or step == "lock":
        lead = omen if "_" in step or o["omens"] else ""
        ex = orb("Exalted", "Orb" if step.startswith("room") else rt)
        return lead + f"Right-click the {ex}, then left-click the item: it gains one new random modifier."
    if step.startswith("annul"):
        lead = omen if "_" in step else ""
        return lead + "Right-click the Orb of Annulment, then left-click the item: one random modifier is removed."
    if step.startswith("chaos") or step == "whittle":
        lead = omen if ("_" in step or step == "whittle") else ""
        return lead + (f"Right-click the {orb('Chaos', rt)}, then left-click the item: one modifier is removed and a "
                       f"new random modifier is added in one go.")
    if step.startswith(("pess", "eo_", "abyss")):
        lead = omen if (o["omens"] or step.startswith("abyss")) else ""
        return lead + ("Right-click the essence, then left-click the item: one modifier is removed and the essence's "
                       "modifier is added.")
    if step.startswith("des"):
        return (omen + "Right-click the bone, then left-click the item. The new modifier shows as green symbols: it does "
                "nothing until you reveal it.")
    if step == "reveal":
        txt = ("Open the world map and click the Well of Souls button (you unlock the Well in Act 2: Mastodon "
               "Badlands, Lightless Passage). Put the item in the Well's window, press Reveal, click the modifier you "
               "want, then Confirm.")
        if o["echoes"]:
            txt += " Activate the Omen of Abyssal Echoes in your inventory BEFORE pressing Reveal: a Reroll button lets " \
                   "you swap all three options once."
        return txt
    if step == "light":
        return omen + "Right-click the Orb of Annulment, then left-click the item: only the desecrated modifier goes."
    if step == "fracture":
        return ("Right-click the Fracturing Orb, then left-click the item: one random modifier gets locked (it says "
                "Fractured) and no currency can remove it after that.")
    if step == "forge":
        mat = forge_material(pol.cls, o["forge"])
        return (f"Right-click the {mat}, then left-click the item and select an unwanted modifier: it gets a Forgemark. Every unwanted modifier "
                f"takes its own {mat}. Then open the Reforging Bench next to Varric, put the item in and press "
                f"Reforge.")
    if step == "flux":
        return ("Right-click the Flux (Blazing = fire, Chilling = cold, Crackling = lightning, Void = chaos), then "
                "left-click the item.")
    if step == "blood":
        v = pol.vial[1] if pol.vial else "Bloodvial"
        return (f"Right-click the {v}, then left-click the item and select the unwanted suffix (it gets a Bloodmark). "
                f"Then put the item in the Reforging Bench and press Reforge.")
    if step == "upgrade":
        mat = upgrade_material(pol.cls)
        return (f"Right-click the {mat}, then left-click a stat that's one tier short (it gets an Upgrading "
                f"Forgemark). Every stat you mark takes its own {mat}. Then put the item in the Reforging Bench and "
                f"press Reforge.")
    return ""


def intro_lines(pol, base_name):
    """The 'read this first' card: what the words in the guide mean and how to look at an item."""
    sides = []
    for side in ("prefix", "suffix"):
        ws = [w.label for w in pol.goal.wants if w.side == side]
        if ws:
            sides.append(f"{side}es: {', '.join(ws)}")
    npre, nsuf = pol.pool.slots["prefix"], pol.pool.slots["suffix"]
    out = [
        ("keep", f"Your goal on the {base_name}: " + "; ".join(sides) + "."),
        ("note", f"A yellow (rare) {'item' if npre == nsuf == 3 else base_name} holds up to {npre + nsuf} modifiers: "
                 f"{npre} prefix{'es' if npre != 1 else ''} and {nsuf} suffix{'es' if nsuf != 1 else ''}. Each of your "
                 "stats is always one or the other, so a full side can't take more modifiers of that kind."),
        ("note", "To see which modifier is a prefix or suffix and its tier: hold Alt while hovering the item (or copy it "
                 "with Ctrl+Alt+C). Tier 1 (T1) is the best roll."),
        ("note", "'Unwanted' in this guide = any modifier that isn't one of your stats."),
        ("note", "Omens: right-click an omen in your inventory once to turn it on (it lights up). The next matching "
                 "currency uses it up. Turn them on just before the step that names them."),
        ("note", "Not sure where you are? Press 'Start live helper', then Ctrl+Alt+C on your item in the game: it "
                 "tells you which step you're on and what to use."),
    ]
    return [("basics", t) for _k, t in out]


def reveal_odds(pol, side, want_ids, runs=600, seed=5):
    """Estimate: the chance one Well of Souls reveal on `side` offers one of these mods (Echoes: two looks), and
    the blocker this route would take most often when none is offered."""
    rng = random.Random(seed)
    item = new_item()
    item["rarity"] = "rare"
    faction = ""
    if pol.faction_ok:
        fs = {lich_of(i) for i in want_ids} - {""}
        faction = sorted(fs)[0] if len(fs) == 1 else ""
    hits, blockers = 0, {}
    for _ in range(runs):
        opts = reveal_options(pol.pool, item, side, pol.o["bone"], faction, rng)
        if any(m[1] in want_ids for m in opts):
            hits += 1
        elif opts:
            i = pol.choose_reveal(opts, item, True)
            if i is not None:
                blockers[opts[i][1]] = blockers.get(opts[i][1], 0) + 1
    p = hits / runs
    if pol.o["echoes"]:
        p = 1 - (1 - p) ** 2
    blk = max(blockers, key=blockers.get) if blockers else None
    mod = pol.pool.by_id.get(blk, pol.pool.des_by_id.get(blk, (None, None)))[1] if blk else None
    return p, mod


def perfect_options(pol, side):
    """Blue option lines for a rare step on one side: Perfect essences and alloys whose guaranteed mod is one of
    your stats (any tier) or the same kind, used with the Crystallisation omen for that side."""
    out = []
    used = pol.o.get("perfect")
    eo_names = {pe[4] for pe in pol.eo_pess.values()}
    for name, e in (pol.essences or {}).items():
        if e["on"] != "rare" or name == used or name in eo_names:
            continue
        for row, eq, want in essence_matches(pol.goal, pol.pool, pol.cls, pol.essences, name):
            if row[0] != side:
                continue
            fam = eq[0] if eq else row[2]
            mine = want or next((w for w in pol.goal.wants if w.side == side and w.family == fam), None)
            like = None if mine else next((w for w in pol.goal.wants if w.side == side and similar(fam, w.family)), None)
            if not (mine or like):
                continue
            what = row[5].replace("—", "-").replace("\n", " / ")
            if want is None and mine:
                lad = sorted([m for m in pol.pool.base[side] if m[0] == mine.family], key=lambda m: -m[2])
                tier = next((i + 1 for i, m in enumerate(lad) if eq and m[1] == eq[1]), None)
                what += f", only T{tier}" if tier else ""
            elif want is None:
                what += f", close to your {plain(like.label)}"
            out.append(f"{name} ({what})")
            break
    if not out:
        return []
    return [f"Or for sure, with {OMEN['cryst_' + side]}: {', or '.join(out[:3])}. It takes a random {side} off, so it can be one you want."]


def essence_routes(goal, pool, cls, price=None, base_price=0.0, essences=None, omens_ok=True, allowed=None,
                   start=None, runs=250, progress=None, budget=None, tiers_from=None):
    """Plans that turn the item rare with an essence instead of a Regal Orb: one for each essence that adds one
    of your stats (at your tier, or at its own lower tier, which that plan then accepts) or a similar stat as a
    guaranteed extra. Returns [{"name", "kind": "counts"|"lower"|"bonus", "note", "res", "goal"}], cheapest
    first."""
    if start is not None:
        return []
    for w in essence_only(goal, pool):
        if not essence_sources(goal, pool, cls, essences, w)[1]:
            return []           # the route's magic-item essence is fixed: it gives a stat nothing else does
    jobs = []
    norm, _perf = essence_options(goal, cls, essences, pool)
    for name in norm[:3]:
        w = next(w for _r, _e, w in essence_matches(goal, pool, cls, essences, name) if w is not None)
        jobs.append((name, "counts", goal, {"essence": name}, f"{name} guarantees your {w.label}."))
    for name, text, w, tier in near_essences(goal, pool, cls, essences)[:3]:
        relaxed = make_want(pool, w.side, w.family, tier, w.label)
        g2 = Goal([(n, [relaxed if x is w else x for x in ws]) for n, ws in goal.groups])
        jobs.append((name, "lower", g2, {"essence": name},
                     f"{name} guarantees {text.replace('—', '-')} (T{tier}): this plan accepts T{tier} for "
                     f"{w.label}."))
    for name, row, eq, like in similar_essences(goal, pool, cls, essences)[:2]:
        jobs.append((name, "bonus", goal, {"bonus": name},
                     f"{name} gives {row[5].replace('—', '-')} as a guaranteed extra (the same kind as your "
                     f"{like.label}, not one of your picks)."))
    out = []
    grid = [dict(mtier=mt, rtier=rt, omens=om) for mt in TIERS for rt in ("Greater", "Perfect")
            for om in ((False, True) if omens_ok else (False,))]
    if tiers_from:
        # only the orb tiers and omen choice that won the main search (the essence swaps the Regal, nothing else)
        seen_ = []
        for o in tiers_from:
            g_ = dict(mtier=o.get("mtier"), rtier=o.get("rtier"), omens=bool(o.get("omens")) and omens_ok)
            if g_["rtier"] in ("Greater", "Perfect") and g_ not in seen_:
                seen_.append(g_)
        grid = seen_ or grid
    total = len(jobs) * (len(grid) + 1)
    k = 0
    for name, kind, g2, extra, note in jobs:
        best = None
        for o in grid:
            pol = Policy(g2, pool, dict(o, **extra), essences, cls)
            if kind == "bonus" and pol.bonus is None:
                break
            r = simulate(pol, runs=30, seed=11, price=price, base_price=base_price, max_actions=250,
                         max_bases=60, work=30000, budget=budget,
                         prune=(10, budget / 4) if budget else None)
            k += 1
            if progress:
                progress(k, total)
            if allowed and any(c and not allowed(nm) for nm, c in r.uses.items() if nm != BASE):
                continue
            if r.done and "essence" in r.steps and (best is None or r.mean_cost() < best.mean_cost()):
                best = r
        if best is None:
            continue
        fin = simulate(best.policy, runs=runs, seed=12, price=price, base_price=base_price, max_actions=250,
                       max_bases=400, work=200000)
        k += 1
        if progress:
            progress(k, total)
        if fin.done and "essence" in fin.steps and (not budget or fin.mean_cost() <= budget):
            out.append({"name": name, "kind": kind, "note": note, "res": fin, "goal": g2})
    return sorted(out, key=lambda x: x["res"].mean_cost())


def trans_branches(pol):
    """{next step: [labels]}: where a fresh magic item with one wanted stat (its best tier) goes next."""
    out = {}
    for w in pol.goal.wants:
        ms = [pol.pool.by_id[i][1] for i in w.ids if i in pol.pool.by_id]
        if not ms:
            continue
        m = max(ms, key=lambda x: x[2])
        item = {"rarity": "magic", "mods": [tuple(m) + (w.side,)], "locked": set(), "corrupted": False}
        nxt = pol.next_action(item)[0]
        if nxt not in ("restart", "stuck"):
            out.setdefault(nxt, []).append(w.label)
    return out


def _sample_act(pol, step):
    o = pol.o
    if step == "trans":
        return {"use": "Transmutation", "tier": o["mtier"]}
    if step == "aug":
        return {"use": "Augmentation", "tier": o["mtier"]}
    if step in ("magic_annul", "annul"):
        return {"use": "Annulment"}
    if step == "essence":
        return {"use": "Essence", "name": o["essence"], "essence": None}
    if step == "regal":
        return {"use": "Regal", "tier": o["rtier"]}
    if step.startswith("exalt") or step == "lock":
        a = {"use": "Exalted", "tier": o["rtier"]}
        if "_" in step:
            a["side"] = step.split("_")[1]
        return a
    if step.startswith("annul_"):
        return {"use": "Annulment", "side": step.split("_")[1]}
    if step == "whittle":
        return {"use": "Chaos", "tier": o["rtier"], "low": True}
    if step.startswith("chaos"):
        a = {"use": "Chaos", "tier": o["rtier"]}
        if "_" in step:
            a["side"] = step.split("_")[1]
        return a
    if step.startswith("pess_"):
        a = {"use": "PerfectEssence", "name": o["perfect"], "essence": None}
        if o["omens"]:
            a["side"] = step.split("_")[1]
        return a
    if step in ("des", "des_prefix", "des_suffix"):
        a = {"use": "Desecrate", "bone": o["bone"]}
        if "_" in step:
            a["side"] = step.split("_")[1]
            a["nec"] = True
        lichs = {lich_of(sorted(w.ids)[0]) for w in pol.dw} if pol.faction_ok else set()
        lichs.discard("")
        if lichs:
            a["faction"] = sorted(lichs)[0]
        return a
    if step == "reveal":
        return {"use": "Reveal", "echoes": o["echoes"]}
    if step == "light":
        return {"use": "Annulment", "light": True}
    if step == "fracture":
        return {"use": "Fracture"}
    if step == "forge":
        return {"use": "Reforge", "tier": o["forge"], "marks": [1]}
    if step == "upgrade":
        return {"use": "Upgrade", "marks": [1]}
    if step == "blood":
        return {"use": "Bloodmark", "mark": 1, "faction": "", "vial": pol.vial[1] if pol.vial else "Bloodvial"}
    if step == "flux":
        fam = next((w.family for w in pol.goal.wants if w.family in FLUX), "FireResistance")
        return {"use": "Flux", "target": fam}
    if step.startswith("abyss_"):
        return {"use": "AbyssEssence", "side": step.split("_")[1]}
    if step.startswith("room"):
        a = {"use": "Exalted", "tier": "Orb"}
        if "_" in step:
            a["side"] = step.split("_")[1]
        return a
    if step.startswith("eo_"):
        sd = step.split("_")[1]
        name = next((pe[4] for w, pe in pol.eo_pess.items() if w.side == sd), "")
        a = {"use": "PerfectEssence", "name": name, "essence": None}
        if o["omens"]:
            a["side"] = sd
        return a
    return {"use": step}


def shopping_list(res, extra=0.0):
    """[(name, average count per finished item)], most used first. extra: fraction to add (0.3 = 30% spare)."""
    out = [(n, res.per_item(n) * (1 + extra)) for n in res.uses if res.uses[n]]
    return sorted(out, key=lambda x: (x[0] != BASE, -x[1]))


# ---------------------------------------------------------------------------------------------------------------
# the live helper
# ---------------------------------------------------------------------------------------------------------------
def item_from_analysis(info, pool):
    """The engine's item from poe2_affixes.analyze_item(): mods it knows become pool tuples; unknown ones count
    as unwanted mods of their side. Fractured mods can't be removed."""
    rar = (info.get("rarity") or "").lower()
    item = {"rarity": rar if rar in ("normal", "magic", "rare") else "rare", "mods": [], "locked": set(),
            "corrupted": False, "desmods": set(), "crafted": set()}
    slots = dict(zip(("prefix", "suffix"), info.get("slots") or tuple(pool.slots.values())))
    if slots != pool.slots:           # a jewel with Potent Liquid Contempt's mod (fractured, so it stays)
        item["slots"] = slots
    if info.get("crafts", 1) > 1:
        item["crafts"] = info["crafts"]
    for i, row in enumerate(info.get("mods", [])):
        side = (row.get("kind") or "").lower()
        if side not in ("prefix", "suffix"):
            continue
        mid = row.get("mid")
        flags = (row.get("flags") or "").lower()
        if "unrevealed" in flags:
            t = ("Unrevealed", UNREVEALED, 0, 0, (), side)
        elif row.get("special"):         # an essence's or a Bloodmark's stat
            t = tuple(row["special"]) + (side,)
        elif mid and mid in pool.by_id:
            m = pool.by_id[mid][1]
            t = tuple(m) + (side,)
        elif mid and mid in pool.des_by_id:
            t = tuple(pool.des_by_id[mid][1]) + (side,)
        else:
            t = (row.get("family") or f"unknown{i}", mid or f"unknown{i}", 0, 0, (), side)
        item["mods"].append(t)
        if "desecrated" in flags or "unrevealed" in flags:
            item["desmods"].add(t[1])
        if "fractured" in flags:
            item["locked"].add(t[1])
        if "crafted" in flags or any("to Maximum Quality" in l for l in row.get("lines") or []):        # Essence of the Breach: fractured and crafted, but the copied text only says fractured
            item["crafted"].add(t[1])
    return item


def advise(policy, item):
    """What the live helper shows: {"step", "action", "why", "names", "chance", "progress"}.
    chance = the chance the next use lands a wanted stat (adds) or removes an unwanted mod (removals)."""
    step, act, why = policy.next_action(item)
    out = {"step": step, "action": act, "why": why, "names": list(dict.fromkeys(policy.cost_names(act))) if act else [],
           "title": policy.words(act, item) if act and hasattr(policy, "words") else "", "stage": policy.stage(item) if hasattr(policy, "stage") else "",
           "progress": policy.goal.progress(item["mods"]), "chance": None, "want": [], "risk": [], "note": ""}          # risk: stats you want that this use can take off
    if not act:
        return out
    k = act["use"]
    g = policy.goal
    if k in ("Transmutation", "Augmentation", "Regal", "Exalted", "Chaos"):          # want: the stats still missing that this use can land
        room = {act["side"]} if act.get("side") else {"prefix", "suffix"} if k in ("Chaos", "Regal") else set(open_sides(item, policy.pool))
        out["want"] = sorted((w for w in policy._rollable(g.missing(item["mods"])) if w.side in room), key=lambda w: w.side)
    if k in ("Annulment", "Chaos", "PerfectEssence"):
        free = _removable(item, act, policy.pool)
        if free:
            out["chance"] = sum(1 for m in free if not g.good(m)) / len(free)
            out["risk"] = [w.label for w in g.wants if any(m[5] == w.side and m[1] in w.ids for m in free)]
    else:
        sim_runs = 400
        rng = random.Random(3)
        sim = Sim(policy.pool, rng)
        before = item_score(g, item)
        hits = 0
        for _ in range(sim_runs):
            t = clone(item)
            sim.apply(t, act)
            if k == "Desecrate":                       # the bone alone shows nothing: what the Well of Souls then offers counts
                shown = policy.next_action(t)[1]
                if shown and shown["use"] == "Reveal":
                    sim.apply(t, shown)
            if item_score(g, t) > before:
                hits += 1
        out["chance"] = hits / sim_runs
        if not hits and k == "Exalted" and act.get("side") and not out["want"]:
            other = "prefix" if act["side"] == "suffix" else "suffix"
            out["note"] = f"This one can't land a stat you want. It fills the {act['side']}es on purpose, so that the next orb has to change a {other}."
    return out
