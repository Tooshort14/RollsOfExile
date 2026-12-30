"""Build data/PoE2_set_data.json for "Does the whole set fit?" (poe2_setcheck.py): every unique's lines as they are today, what each gem needs
(attributes, Spirit) and what refunding a passive costs at each level. Read from Path of Building's data in data/pob_engine.zip (MIT licence), so run it
after tools/build_engine.py and tools/build_base_stats.py.

    python tools/build_set_data.py"""
import json
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAG = re.compile(r"\{([a-z]+)(?::([^}]*))?\}", re.I)
NUM = re.compile(r"\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)|(?<![\w.(-])-?\d+(?:\.\d+)?")
OLD = re.compile(r"^\d+\.\d|\bPre \d")
HEAD = re.compile(r"^(Version|Variant|League|Source|Selected|Has Alt|Allow Duplicate|Base Type Id|Implicits|Limited to|Radius|Requires|LevelReq|Sockets|Item Level|"
                  r"Upgrade|Unreleased|Rarity|Quality|Corrupted|Mirrored|Catalyst|Crafted)\b")


def merged(rows):
    """One line for lines that say the same with other numbers: their lowest and highest."""
    spans = []
    for t in rows:
        spans.append([(float(m.group(1) or m.group(0)), float(m.group(2) or m.group(0))) for m in NUM.finditer(t)])
    ends = [(min(s[i][0] for s in spans), max(s[i][1] for s in spans)) for i in range(len(spans[0]))]
    it = iter(ends)

    def put(_m):
        a, b = next(it)
        return f"{a:g}" if a == b else f"({a:g}-{b:g})"
    return NUM.sub(put, rows[0])


def unique(block, bases):
    """(name, {"b": base, "l": lines, "o": lines only some of them have, "r": level, "s": the boss it drops from, "-" for none}) of one unique, as it drops today."""
    lines = [l.strip() for l in block.strip().split("\n") if l.strip()]
    if len(lines) < 3:
        return None
    versions = [l.split(":", 1)[1].strip() for l in lines if l.startswith("Version:")]
    variants = [l.split(":", 1)[1].strip() for l in lines if l.startswith("Variant:")]
    now = len(versions)                                                       # the last one is today's
    good = {i for i, v in enumerate(variants, 1) if not OLD.search(v)}
    out, some, choice, level, base = [], [], {}, None, ""
    seen = {}                                                                # group -> the variants that exist today
    rows = []
    for at, l in enumerate(lines[1:]):
        m = re.match(r"(?:Requires Level|LevelReq:)\s*(\d+)", l)
        if m:
            level = int(m.group(1))
        if HEAD.match(l) and not l.startswith("{"):
            continue
        ver = var = None
        group = ""
        while True:
            m = TAG.match(l)
            if not m:
                break
            k, v = m.group(1).lower(), m.group(2) or ""
            if k == "version":
                ver = {int(x) for x in v.split(",") if x.isdigit()}
            elif k == "variant":
                var = {int(x) for x in v.split(",") if x.isdigit()}
            elif k == "group":
                group = v
            l = l[m.end():]
        if ver is not None and now not in ver or not l.strip():
            continue
        if var is not None:
            var &= good
            if not var:
                continue
            seen.setdefault(group, set()).update(var)
        if l.strip() in bases or not at:                                     # its base: the second line, or one for each version of it
            base = l.strip()
            continue
        rows.append((l.strip(), var, group))
    for l, var, group in rows:
        if var is None or var >= seen[group]:
            out.append(l)
            continue
        key = (group, NUM.sub("#", l))
        if key not in choice:
            choice[key] = (len(out), [], set())
            out.append(None)
        choice[key][1].append(l)
        choice[key][2].update(var)
    for (group, _t), (at, same, var) in choice.items():
        if var >= seen[group]:
            out[at] = merged(same)
        else:
            some.append(merged(same))
    got = {"b": base, "l": [l for l in out if l]}
    if some:
        got["o"] = some
    if level:
        got["r"] = level
    m = re.search(r"^Source: (?:Drops from unique\{([^}]*)\}|(No longer obtainable))", block, re.M)
    if m:                                                                    # only from this boss, or not any more: for the Orb of Chance page
        got["s"] = m.group(1) or "-"
    return lines[0], got


def main():
    z = zipfile.ZipFile(os.path.join(ROOT, "data", "pob_engine.zip"))
    read = lambda n: z.read(n).decode("utf-8")
    with open(os.path.join(ROOT, "data", "PoE2_base_stats.json"), encoding="utf-8") as f:
        bases = json.load(f)
    uniques = {}
    for n in sorted(z.namelist()):
        if n.startswith("Data/Uniques/") and "/Special/" not in n:
            for b in re.findall(r"\[\[(.*?)\]\]", read(n), re.S):
                got = unique(b, bases)
                if got:
                    uniques[got[0]] = got[1]
    spirit, mult, level, each, varies, free = {}, {}, {}, set(), set(), {}
    for n in z.namelist():
        if n.startswith("Data/Skills/"):
            for k, body in re.findall(r'\nskills\["([^"]+)"\] = \{(.*?)\n\}', read(n), re.S):
                rows = re.findall(r"\n\t\t\[(\d+)\] = \{([^\n]*)\}", body.split("statSets")[0])
                kinds = set(re.findall(r"SkillType\.(\w+)\] = true", body.split("levels = {")[0]))
                each |= {k} if "MultipleReservation" in kinds else set()             # its Spirit is for each minion
                m = re.search(r'"first_X_minions_have_0_base_spirit_reservation", (\d+)', body)
                if m:
                    free[k] = int(m.group(1))
                varies |= {k} if "IsBlasphemy" in kinds else set()                  # ... or goes by the curses in it
                got = [(int(i), re.search(r"spiritReservationFlat = (\d+)", r)) for i, r in rows]
                if any(m for _i, m in got):
                    spirit[k] = [int(m.group(1)) if m else 0 for _i, m in got][:20]
                level[k] = [int((re.search(r"levelRequirement = (\d+)", r) or [0, 0])[1]) for _i, r in rows][:20]
                m = re.search(r"reservationMultiplier = (-?\d+)", rows[0][1]) if rows else None
                if m:
                    mult[k] = int(m.group(1))
    gems = {}
    for key, body in re.findall(r'\n\t\["([^"]+)"\] = \{(.*?)\n\t\}', read("Data/Gems.lua"), re.S):
        get = lambda k: (re.search(r"\b%s = \"?([^\",\n]*)" % k, body) or [0, ""])[1]
        effect = get("grantedEffectId")
        g = {"n": get("name"), "a": [int(get(k) or 0) for k in ("reqStr", "reqDex", "reqInt")]}
        if "\t\t\tsupport = true" in body:
            g["s"] = 1
        if effect in spirit and any(spirit[effect]):
            sp = spirit[effect]
            g["sp"] = sp[0] if len(set(sp)) == 1 else sp
        if effect in each:
            g["each"] = 1
        if effect in free:
            g["free"] = free[effect]
        if effect in varies or g["n"].startswith(("Companion:", "Spectre:")):        # by the beast or monster in it
            g["open"] = 1
        if effect in mult:
            g["m"] = mult[effect]
        if not g.get("s") and level.get(effect):
            g["lv"] = level[effect]
        gems[get("gameId") or key] = g
    gold = [int(x) for x in re.search(r"goldRespecPrices = \{([^}]*)\}", read("Data/Misc.lua")).group(1).replace(" ", "").split(",") if x]
    lv = {}
    for g in gems.values():                                                  # nearly all gems share one ladder: kept once
        if "lv" in g:
            lv.setdefault(tuple(g["lv"]), []).append(g)
    common = max(lv, key=lambda k: len(lv[k]))
    for g in lv[common]:
        del g["lv"]
    given = {m.group(1): int(m.group(2)) for m in re.finditer(r'name = "([^"]+)",(?:(?!name = ).)*?\n\tspirit = (\d+)', read("Data/Bases/sceptre.lua"), re.S)}
    out = {"spirit": given, "version": json.loads(z.read("engine.json"))["version"], "gold": gold, "levels": list(common), "uniques": uniques, "gems": gems}
    path = os.path.join(ROOT, "data", "PoE2_set_data.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        f.write("\n")
    print(path, os.path.getsize(path), "bytes:", len(uniques), "uniques,", len(gems), "gems,", len(given), "bases with Spirit,", len(gold), "levels")


if __name__ == "__main__":
    main()
