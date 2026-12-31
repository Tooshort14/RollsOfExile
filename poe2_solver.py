"""Finds the cheapest way to craft a goal by calculation: for every item you can end up with, which currency is the best next step.

The planner's own search (poe2_guide.best_routes) tries fixed recipes ("Perfect Exalted Orbs with side omens, a miss gets annulled"). A player who
is good at this doesn't follow one recipe: a cheap miss goes in the bin early, plain orbs do the first stats, and the dear omens only come out when
most stats are on. This file finds that way: it looks at every kind of item the craft can pass through, and works out for each one which step costs the
least from there to a finished item, bases thrown away on the way included (a Markov decision process, solved by policy iteration).

What it says is never shown as a price by itself. `Best` plays the result with poe2_guide.simulate, on the same rules as every other route, and
that is the cost a player sees. So a simplification in here can make a route a bit dearer than it has to be, but not make a price too low.

An item is put together from its two sides. What counts on a side: which wanted stats are on it, and of the other mods only their kind: can a
Whittling omen take it before the wanted ones ("bucket" of its level), does it block a wanted stat (same mod group), and is it a resistance a Flux
turns into a wanted one. The sums run in LuaJIT (the library the damage check uses).
"""
import itertools
import time

import poe2_guide as GD

SIDES = ("prefix", "suffix")
EASY = 0.10                         # route(): of all the ways up to this much dearer than the cheapest, take the one with the fewest things to do
WORK = 0.001                        # and a thousand things to do count as much as a Divine Orb: nobody buys 40,000 cheap bases to save a few
MANY = 100                          # about 100 bases for one item is the most that's a sensible craft (the owner, 29 Dec 2026): route() then looks for a way with fewer
FAR = 200                           # and a way that takes more than this isn't one at all. In between: 130 bases for a third of the money of 80 is the better way
EASE = 1.0                          # the easiest way may cost up to this much more than the cheapest: twice as much
FINISHED = ("done",)                # instead of the names of currencies: nothing is left to do
TRIP = 5                            # getting a white base (the trip to a seller shared by a few of them) is as much work as using this many orbs
R_START = 1e7                       # "a new base" costs this at the start of the calculation: more than any craft
KINDS = ("", "restart", "trans", "aug", "mannul", "regal", "ess", "ex", "ex2", "chaos", "annul", "light", "pess", "des", "frac", "flux", "forge")
K = {n: i for i, n in enumerate(KINDS)}
FORGES = ("Forgemark", "Greater", "Perfect")


def available():
    """Is the library there?"""
    try:
        import lupa.luajit21  # noqa: F401
        return True
    except Exception:
        return False


def _once(f):
    """f, asked once for each name: in the app every price goes through the window's thread, and there are thousands of questions."""
    known = {}

    def ask(n):
        if n not in known:
            known[n] = f(n)
        return known[n]
    return ask


class TooBig(Exception):
    """More kinds of item than can be worked out in a reasonable time."""


class Tables:
    """Everything the calculation needs about one goal on one base, as plain numbers."""

    def __init__(s, goal, pool, cls, price, base_price, essences, crafts=1, limit=600000, use=None, buckets=3, allowed=None, easy=0.0, start=None, most=0.0, ease=0.0):
        s.goal, s.pool, s.cls, s.essences, s.crafts, s.base, s.easy = goal, pool, cls, essences or {}, crafts, float(base_price or 0), easy
        s.most, s.ease = float(most or 0), float(ease or 0)
        s.price, s.start = _once(price), start
        s.W, s.n = list(goal.wants), len(goal.wants)
        s.use = use or {"fracture", "des", "whittle", "ess", "light", "flux", "forge", "echoes", "ancient"}
        s._ok = _once(lambda n: n is not None and s.price(n) is not None and (allowed is None or allowed(n)))
        if s.n > 10 or not s.n:
            raise TooBig(f"{s.n} stats")
        s.side = [SIDES.index(w.side) for w in s.W]
        s.cap = tuple(pool.slots[k] for k in SIDES)
        s.pol = GD.Policy(goal, pool, {}, s.essences, cls)
        s._essences()
        s.lvl = [s._level(i) for i in range(s.n)]
        s.grp = [s._groups(i) for i in range(s.n)]
        for nb in range(buckets, 0, -1):
            s._thresholds(nb - 1)
            s._classes()
            s._sides()
            if s.dense() <= limit:
                break
        else:
            raise TooBig(f"{s.dense():,} kinds of item")

    # -- the goal's stats
    def _essences(s):
        """What an essence can put on: s.magE (it makes a magic item rare) and s.rareE (it swaps a mod of a rare), as (name, want, (side, mod))."""
        s.magE, s.rareE, s.emod = [], [], {}
        for name, e in s.essences.items():
            if not s._ok(name) or "ess" not in s.use:
                continue
            for _row, eq, want in GD.essence_matches(s.goal, s.pool, s.cls, s.essences, name):
                if want is not None:
                    i = s.W.index(want)
                    (s.magE if e["on"] == "magic" else s.rareE).append((name, i, (want.side, tuple(eq[:5]))))
                    s.emod.setdefault(i, tuple(eq[:5]))
                    break
        # of several essences for one stat the cheapest does
        for li in (s.magE, s.rareE):
            best = {}
            for x in li:
                if x[1] not in best or s.price(x[0]) < s.price(best[x[1]][0]):
                    best[x[1]] = x
            li[:] = list(best.values())

    def _level(s, i):
        w, p = s.W[i], s.pool
        lv = [p.by_id[x][1][2] for x in w.ids if x in p.by_id] + [p.des_by_id[x][1][2] for x in w.ids if x in p.des_by_id]
        return min(lv) if lv else s.emod[i][2] if i in s.emod else 0

    def _groups(s, i):
        w, p = s.W[i], s.pool
        out = set(w.groups)
        for x in w.ids:
            m = p.by_id.get(x) or p.des_by_id.get(x)
            if m:
                out |= set(m[1][4])
        return out | set(s.emod[i][4] if i in s.emod else ())

    def _thresholds(s, most):
        """The mod levels that tell apart what Whittling takes first: at most this many of the wanted stats' levels. The lowest one above 50 comes first: tried on
        nine items (29 Dec 2026), that split alone found up to 25% cheaper ways, the others next to nothing."""
        lv = sorted({x for x in s.lvl if x > 1})
        s.thr = sorted(sorted(lv, key=lambda x: (x != next((y for y in lv if y > 50), lv[-1]), x))[:most])

    def bucket(s, level):
        return sum(1 for t in s.thr if level >= t)

    # -- the kinds of unwanted mods
    def kind(s, k, m):
        """(bucket, wanted stats it blocks, what each Flux makes of it) of an unwanted mod on side k."""
        gs = set(m[4])
        mask = sum(1 << i for i in range(s.n) if s.side[i] == k and s.grp[i] & gs)
        fx = ()
        if k == 1 and s.fluxes and m[0] in GD._ELE_RES:
            fx = tuple(s._fluxed(i, m) for i in s.fluxes)
        return s.bucket(m[2]), mask, fx

    def _fluxed(s, i, m):
        """What the Flux of wanted stat i makes of resistance m: 1 = the stat, 2 + its number in s.tok = a tier of it that's too low, 0 = it can't."""
        if m[0] == s.W[i].family:
            return 0
        new = GD.flux_result(s.pool, m, s.W[i].family)
        return 0 if new is None else 1 if new[1] in s.W[i].ids else 2 + s.tok[new[1]]

    def _tokens(s):
        """s.tok: a number for every unwanted resistance, the same for two that are alike in all that counts: level bucket, what they block, and what each Flux
        makes of them, and what that becomes in turn."""
        s.tok = {}
        if not s.fluxes:
            return
        res = [m for m in s.pool.base["suffix"] if m[0] in GD._ELE_RES or m[0] in GD.FLUX]
        look = {m[1]: (s.bucket(m[2]), sum(1 << i for i in range(s.n) if s.side[i] == 1 and s.grp[i] & set(m[4]))) for m in res}
        to = {m[1]: [None if m[0] == s.W[i].family or m[0] not in GD._ELE_RES else GD.flux_result(s.pool, m, s.W[i].family) for i in s.fluxes] for m in res}
        s.tok, n = {x: 0 for x in look}, 0
        while True:
            sig = {x: (look[x], tuple(-1 if y is None else -2 if y[1] in s.W[i].ids else s.tok[y[1]] for i, y in zip(s.fluxes, to[x]))) for x in look}
            num = {v: k for k, v in enumerate(sorted(set(sig.values())))}
            s.tok = {x: num[sig[x]] for x in look}
            if len(num) == n:
                return
            n = len(num)

    def _want_of(s, k, mid):
        return next((i for i in range(s.n) if s.side[i] == k and mid in s.W[i].ids), None)

    def _classes(s):
        p = s.pool
        s.fluxes = [i for i in range(s.n) if s.W[i].family in GD.FLUX and s.side[i] == 1 and s._ok(GD.FLUX[s.W[i].family])] if "flux" in s.use else []
        s._tokens()
        s.tiers = [t for t in GD.TIERS if GD.RARE_MIN[t] <= p.ilvl]
        s.mtiers = [t for t in GD.TIERS if GD.TRANS_MIN[t] <= p.ilvl]
        mins = sorted({GD.RARE_MIN[t] for t in s.tiers} | {GD.TRANS_MIN[t] for t in s.mtiers})
        s.mins = mins
        s.cls_ix, s.cls_of, s.wt, s.bk = [{}, {}], [{}, {}], [], []
        for k, sd in enumerate(SIDES):
            allm = list(p.base[sd]) + (list(p.des[sd]) if "des" in s.use else [])
            for m in allm:
                if s._want_of(k, m[1]) is None:
                    key = s.kind(k, m)
                    s.cls_of[k][m[1]] = s.cls_ix[k].setdefault(key, len(s.cls_ix[k]))
            nc = len(s.cls_ix[k])
            wt, bk = [], []
            for mn in mins:
                ms = p.table(sd, mn)[0]
                w = [0.0] * (s.n + nc)
                for m in ms:
                    i = s._want_of(k, m[1])
                    w[i if i is not None else s.n + s.cls_of[k][m[1]]] += m[3]
                # how much of each kind a plain unwanted mod shuts out with its own group (on average)
                b = {}
                src = p.base[sd]
                tot = {}
                for m in src:
                    if s._want_of(k, m[1]) is None:
                        tot[s.cls_of[k][m[1]]] = tot.get(s.cls_of[k][m[1]], 0) + m[3]
                bygroup = {}
                for m in ms:
                    for g in m[4]:
                        bygroup.setdefault(g, []).append(m)
                for m in src:
                    if s._want_of(k, m[1]) is not None:
                        continue
                    c = s.cls_of[k][m[1]]
                    seen = set()
                    for g in m[4]:
                        for x in bygroup.get(g, ()):
                            if x[1] not in seen and s._want_of(k, x[1]) is None:
                                seen.add(x[1])
                                c2 = s.cls_of[k][x[1]]
                                b[c, c2] = b.get((c, c2), 0) + m[3] / tot[c] * x[3]
                wt.append(w)
                bk.append(b)
            s.wt.append(wt)
            s.bk.append(bk)
        s.keys = [sorted(ix, key=ix.get) for ix in s.cls_ix]
        s.tok_cls = {s.tok[x]: c for x, c in s.cls_of[1].items() if x in s.tok}

    # -- what a side of the item can look like
    def _sides(s):
        s.st, s.ix, s._sub = [], [], {}
        for k in (0, 1):
            mine = [i for i in range(s.n) if s.side[i] == k]
            keys, out = s.keys[k], []
            goods = [g for r in range(min(len(mine), s.cap[k]) + 1) for g in itertools.combinations(mine, r)
                     if all(not (s.grp[a] & s.grp[b]) for a, b in itertools.combinations(g, 2))]
            for g in goods:
                gm = sum(1 << i for i in g)
                free = [c for c, key in enumerate(keys) if not key[1] & gm]
                for r in range(s.cap[k] - len(g) + 1):
                    for js in itertools.combinations_with_replacement(free, r):
                        masks = [keys[c][1] for c in js if keys[c][1]]
                        if all(not (a & b) for a, b in itertools.combinations(masks, 2)):
                            out.append((gm, js))
            s.st.append(out)
            s.ix.append({x: i for i, x in enumerate(out)})

    def dense(s):
        """How many items there are to work out (about)."""
        s.blocks()
        t = 0
        for L in range(s.nl):
            for D in range(s.nd):
                a, b = s.subs(L, D)
                t += len(a) * len(b)
        return t * (s.mc + 1)

    def mark(s, k, c=None, i=None):
        """The number (D) of a desecrated mod: an unwanted one of kind c on side k, or wanted stat i."""
        return 1 + (s.nj[0] if k else 0) + c if i is None else 1 + sum(s.nj) + i

    def subs(s, L, D):
        """The rows of both sides in the block with this fixed and this desecrated mod ({} and {}: there's none like that)."""
        req, need, dg = 1 << L - 1 if 1 <= L <= s.n else 0, [None, None], D - 1 - sum(s.nj)
        if dg >= 0:
            if L == dg + 1:
                return {}, {}
            req |= 1 << dg
        elif D:
            need[D > s.nj[0]] = D - 1 - (s.nj[0] if D > s.nj[0] else 0)
        return tuple(s.sub(k, req, s.cap[k] - (L == s.n + 1 + k), need[k]) for k in (0, 1))

    def sub(s, k, req, most, need=None):
        """{side state: its row} of the sides with these wanted stats and this kind of unwanted mod on, at most so many mods."""
        req &= sum(1 << i for i in range(s.n) if s.side[i] == k)
        memo = s.__dict__.setdefault("_sub", {})
        if (k, req, most, need) not in memo:
            rows = [x for x, (g, j) in enumerate(s.st[k]) if bin(g).count("1") + len(j) <= most and g & req == req and (need is None or need in j)]
            memo[k, req, most, need] = {x: y for y, x in enumerate(rows)}
        return memo[k, req, most, need]

    def blocks(s):
        s.mc = min(s.crafts, 2) if s.rareE else 0       # an essence for a magic item can't be used twice anyway
        s.nl = s.n + 3 if "fracture" in s.use and s._ok(GD.FRACTURE) else 1
        s.nj = (len(s.keys[0]), len(s.keys[1]))
        s.nd = 1 + sum(s.nj) + s.n if s.bones() else 1
        return s.nl * s.nd * (s.mc + 1)

    def bones(s):
        """[(bone, lich)]: the ways to desecrate that make sense for this goal."""
        if "des" not in s.use or not GD.bone_kind(s.cls):
            return []
        names = ["Gnawed"] if s.pool.ilvl <= 64 and s._ok(GD.bone_name(s.cls, "Gnawed")) else []
        if s._ok(GD.bone_name(s.cls, "Preserved")) and not (names and s.price(GD.bone_name(s.cls, "Gnawed")) <= s.price(GD.bone_name(s.cls, "Preserved"))):
            names = ["Preserved"]
        if "ancient" in s.use and s.pool.ilvl >= 40 and s._ok(GD.bone_name(s.cls, "Ancient")):
            names.append("Ancient")
        fac = {""}
        for w in GD.des_only(s.goal, s.pool):
            f = GD.lich_of(sorted(w.ids)[0])
            if f and s.pol.faction_ok and s._ok(GD.FACTION_OMEN[f]):
                fac.add(f)
        return [(b, f) for b in names for f in sorted(fac)]

    # -- which kind of item is this
    def spot(s, item):
        """(rarity, fixed mod, desecrated mod, crafted mods, prefix side, suffix side) of an item, numbered as in the calculation (LUA), or None."""
        n = s.n
        dm, crs = item.get("desmods") or (), item.get("crafted") or ()
        g, junk, L, D, c = [0, 0], [[], []], 0, 0, 0
        for m in item["mods"]:
            k = 0 if m[5] == "prefix" else 1
            i = next((i for i in range(n) if s.side[i] == k and m[1] in s.W[i].ids and not g[k] >> i & 1), None)
            if m[1] in item["locked"]:
                if L:
                    return None                     # two fixed mods
                L = n + 1 + k if i is None else i + 1
                if i is None:
                    if s.kind(k, m)[1]:             # fixed, and it blocks one of the stats (a lower tier of it, say): this item can never have it
                        return None
                    continue
            if i is not None:
                g[k] |= 1 << i
                if m[1] in dm:
                    D = s.mark(k, i=i)
                if m[1] in crs:
                    c += 1
            else:
                x = s.cls_of[k].get(m[1])
                x = s._like(k, m) if x is None else x
                junk[k].append(x)
                if m[1] in dm:
                    D = s.mark(k, x)
        a = [s.ix[k].get((g[k], tuple(sorted(junk[k]))), -1) for k in (0, 1)]
        for k in (0, 1):
            if a[k] < 0:                        # two mods that block the same stat: the second counts as a plain one
                seen, js = g[k], []
                for x in sorted(junk[k]):
                    mask = s.keys[k][x][1]
                    if mask & seen:
                        x = next((y for y, key in enumerate(s.keys[k]) if not key[1] and key[0] == s.keys[k][x][0]), next((y for y, key in enumerate(s.keys[k]) if not key[1]), x))
                    seen |= mask
                    js.append(x)
                if D and D <= sum(s.nj) and (D > s.nj[0]) == bool(k) and D - 1 - (s.nj[0] if k else 0) not in js:
                    D = s.mark(k, js[-1])
                a[k] = s.ix[k].get((g[k], tuple(sorted(js))), -1)
        if min(a) < 0 or L >= s.nl:
            return None
        return ("magic" if item["rarity"] == "magic" else "rare", L, D if D < s.nd else 0, min(c, s.mc), a[0], a[1])

    def dead(s, item):
        """Is a modifier fixed on it that blocks one of the stats (a lower tier of it, say), or did a reforge fix two or more and miss? Then this item is finished with."""
        return len(item["locked"]) > 1 or any(m[1] in item["locked"] and s._want_of(k, m[1]) is None and s.kind(k, m)[1] for m in item["mods"] for k in (0 if m[5] == "prefix" else 1,))

    def _like(s, k, m):
        """The kind an unwanted mod that isn't in the base's list (another league's, say) comes closest to."""
        key, ix = s.kind(k, m), s.cls_ix[k]
        return ix.get(key, next((c for q, c in ix.items() if q[:2] == key[:2]), next((c for q, c in ix.items() if q[1] == key[1]), 0)))

    # -- for the calculation
    def pack(s):
        n, out = s.n, {"n": s.n, "cap": list(s.cap), "nl": s.nl, "nd": s.nd, "mc": s.mc, "base": s.base, "R0": R_START, "easy": s.easy, "trip": TRIP, "most": s.most, "ease": s.ease, "least": WORK * (s.price("Divine Orb") or 0.0) if s.easy else 0.0}
        gb = [s.bucket(x) for x in s.lvl]
        out["gb"], out["nthr"] = gb, len(s.thr)
        out["eg"] = sum(1 << i for i in {x[1] for x in s.magE + s.rareE})
        out["sp"] = sum(1 << i for i in range(n) if s.side[i] == 0)
        p = s.pool
        out["dg"] = sum(1 << i for i in range(n) if any(x in p.by_id or x in p.des_by_id for x in s.W[i].ids))
        groups = {}
        gid = lambda g: groups.setdefault(g, len(groups))
        for k, sd in enumerate(SIDES):
            keys, st, ix, nc = s.keys[k], s.st[k], s.ix[k], len(s.keys[k])
            q = {"N": len(st), "nc": nc, "kinds": [j.count(c) for _g, j in st for c in range(nc)], "size": [bin(g).count("1") + len(j) for g, j in st], "good": [g for g, _j in st], "nj": [len(j) for _g, j in st],
                 "bl": [_or(keys[c][1] for c in j) for _g, j in st], "cb": [key[0] for key in keys]}
            put = lambda g, j: ix.get((g, tuple(sorted(j))), -1)
            ag, ac = [], []
            for x, (g, j) in enumerate(st):
                room = q["size"][x] < s.cap[k]
                ag += [put(g | 1 << i, j) if room and s.side[i] == k and not g >> i & 1 and not q["bl"][x] >> i & 1 else -1 for i in range(n)]
                ac += [put(g, j + (c,)) if room and not keys[c][1] & g else -1 for c in range(nc)]
            q["ag"], q["ac"] = ag, ac
            for ti, _mn in enumerate(s.mins):
                off, to, w, tot = [0], [], [], []
                wt, bk = s.wt[k][ti], s.bk[k][ti]
                for x, (g, j) in enumerate(st):
                    t0 = 0.0
                    if q["size"][x] < s.cap[k]:
                        for i in range(n):
                            y = ag[x * n + i]
                            if y >= 0 and wt[i] > 0:
                                to.append(y); w.append(wt[i]); t0 += wt[i]
                        for c in range(nc):
                            y = ac[x * nc + c]
                            v = wt[n + c] - sum(bk.get((c2, c), 0.0) for c2 in j if not keys[c2][1])
                            if y >= 0 and v > 1e-9:
                                to.append(y); w.append(v); t0 += v
                    off.append(len(to)); tot.append(t0)
                q[f"add{ti}"] = {"off": off, "to": to, "w": w, "tot": tot}
            off, kd, idx, cnt, to = [0], [], [], [], []
            for g, j in st:
                for i in range(n):
                    if g >> i & 1:
                        kd.append(0); idx.append(i); cnt.append(1); to.append(put(g & ~(1 << i), j))
                for c in sorted(set(j)):
                    r = list(j); r.remove(c)
                    kd.append(1); idx.append(c); cnt.append(j.count(c)); to.append(put(g, tuple(r)))
                off.append(len(to))
            q["rem"] = {"off": off, "kind": kd, "idx": idx, "cnt": cnt, "to": to}
            # the mods as the Well of Souls draws them
            ms = [(m, 0) for m in p.base[sd]] + [(m, 1 + list(GD.FACTION_OMEN).index(GD.lich_of(m[1])) if GD.lich_of(m[1]) else 4) for m in p.des[sd]]
            rows = []
            for m, li in ms:
                i = s._want_of(k, m[1])
                if i is None and m[1] not in s.cls_of[k]:
                    continue
                rows.append([max(m[3], 1), i if i is not None else n + s.cls_of[k][m[1]], m[2], li, [gid(g) for g in m[4]]])
            q["mods"] = rows
            q["ancient"] = [1 if m[1] in {x[1] for x in GD.eligible(p.base[sd], p.ilvl, 40)} else 0 for m, _l in ms
                            if s._want_of(k, m[1]) is not None or m[1] in s.cls_of[k]]
            out[f"side{k}"] = q
        out["ggr"] = [[gid(g) for g in sorted(s.grp[i])] for i in range(n)]
        out["met"] = s._met()
        out["ti"] = {"rare": [s.mins.index(GD.RARE_MIN[t]) for t in s.tiers], "magic": [s.mins.index(GD.TRANS_MIN[t]) for t in s.mtiers]}
        out["cost"] = s._costs()
        out["magE"], out["rareE"] = [x[1] for x in s.magE], [x[1] for x in s.rareE]
        out["flux"] = [s._flux_table(j, i) for j, i in enumerate(s.fluxes)]
        out["bones"] = [[1 if b == "Ancient" else 0, 1 + list(GD.FACTION_OMEN).index(f) if f else 0] for b, f in s.bones()]
        out["lich"] = list(GD.LICH_COUNT) if p.des["prefix"] or p.des["suffix"] else []
        out["ngroups"] = len(groups)
        out["forge"] = s._forge_table()
        if s.start:                                   # a base you buy that isn't white, or several it can be
            at = [s.spot(x) for x in s.start]
            if None in at:
                raise TooBig("an item it can't place")
            out["start"] = [[1 if x[0] == "magic" else 0, *x[1:]] for x in at]
        return out

    def _met(s):
        need = [(n, sum(1 << s.W.index(w) for w in ws)) for n, ws in s.goal.groups]
        ga, gb = [g for g, _j in s.st[0]], [g for g, _j in s.st[1]]
        memo = {}
        for a in set(ga):
            for b in set(gb):
                memo[a, b] = 1 if all(bin((a | b) & m).count("1") >= n for n, m in need) else 0
        return [memo[a, b] for a in ga for b in gb]

    def _cost(s, *names):
        t = 0.0
        for n in names:
            if n is None or not s._ok(n):
                return -1.0
            t += s.price(n)
        return t

    def _costs(s):
        O, orb, out = GD.OMEN, GD.orb, {}
        sd = ("prefix", "suffix")
        out["trans"] = [s._cost(orb("Transmutation", t)) for t in s.mtiers]
        out["aug"] = [s._cost(orb("Augmentation", t)) for t in s.mtiers]
        out["annul"] = [s._cost(GD.ANNUL)] + [s._cost(GD.ANNUL, O["annul_" + x]) for x in sd]
        out["light"] = s._cost(GD.ANNUL, O["light"]) if "light" in s.use else -1.0
        out["regal"] = [c for t in s.tiers for c in [s._cost(orb("Regal", t))] + [s._cost(orb("Regal", t), O["regal_" + x]) for x in sd]]
        out["ex"] = [c for t in s.tiers for c in [s._cost(orb("Exalted", t))] + [s._cost(orb("Exalted", t), O["exalt_" + x]) for x in sd]]
        out["ex2"] = [c for t in s.tiers for c in [s._cost(orb("Exalted", t), O["exalt_two"])] +
                      [s._cost(orb("Exalted", t), O["exalt_two"], O["exalt_" + x]) for x in sd]]
        out["chaos"] = [c for t in s.tiers for c in [s._cost(orb("Chaos", t))] + [s._cost(orb("Chaos", t), O["chaos_" + x]) for x in sd] +
                        [s._cost(orb("Chaos", t), O["whittle"]) if "whittle" in s.use else -1.0]]
        out["frac"] = s._cost(GD.FRACTURE) if s.nl > 1 else -1.0
        out["magE"] = [s._cost(x[0]) for x in s.magE]
        out["rareE"] = [c for x in s.rareE for c in (s._cost(x[0]), s._cost(x[0], O["cryst_" + x[2][0]]))]
        out["flux"] = [s._cost(GD.FLUX[s.W[i].family]) for i in s.fluxes]
        des = []
        for b, f in s.bones():
            for x in sd:
                for both in (0, 1):
                    for echo in (0, 1):
                        nm = [GD.bone_name(s.cls, b)] + ([O["nec_" + x]] if both else []) + ([GD.FACTION_OMEN[f]] if f else []) + ([O["echoes"]] if echo else [])
                        des.append(-1.0 if echo and "echoes" not in s.use else s._cost(*nm))
        out["des"] = des
        out["forge"] = [s._cost(GD.forge_material(s.cls, t)) if "forge" in s.use and GD.forge_material(s.cls, t) and GD.forge_ok(s.cls, t, s.pool.ilvl) else -1.0
                        for t in FORGES]
        return out

    def _flux_table(s, j, i):
        """Per suffix side: what the Flux for wanted stat i can change, and into what. Nothing when that resistance is on already. A wanted resistance has
        any of its accepted tiers, and they can become different things: it counts as the worst of them (_worst)."""
        keys, st, ix = s.keys[1], s.st[1], s.ix[1]
        off, kd, idx, cnt, to, new = [0], [], [], [], [], []         # new: the kind of unwanted mod it becomes, -1 the wanted stat
        for g, js in st:
            if not g >> i & 1 and not any(keys[c][1] >> i & 1 for c in js):
                rows = []
                for a in range(s.n):
                    if g >> a & 1 and s.W[a].family in GD._ELE_RES and s.W[a].family != s.W[i].family:
                        f = s._worst(a, i)
                        rows.append((0, a, 1, s._after(g & ~(1 << a), js, i, f), s.tok_cls[f - 2] if f > 1 else -1))
                for c in sorted(set(js)):
                    if keys[c][2]:
                        r = list(js); r.remove(c)
                        f = keys[c][2][j]
                        rows.append((1, c, js.count(c), s._after(g, tuple(r), i, f), s.tok_cls[f - 2] if f > 1 else -1))
                if rows and all(r[3] >= 0 for r in rows):
                    for r in rows:
                        kd.append(r[0]); idx.append(r[1]); cnt.append(r[2]); to.append(r[3]); new.append(r[4])
            off.append(len(to))
        return {"off": off, "kind": kd, "idx": idx, "cnt": cnt, "to": to, "new": new, "want": i}

    def _after(s, g, js, i, f):
        if f == 0:
            return -1
        if f == 1:
            return s.ix[1].get((g | 1 << i, js), -1)
        return s.ix[1].get((g, tuple(sorted(js + (s.tok_cls[f - 2],)))), -1)

    def _worst(s, a, i):
        """What the Flux of wanted stat i makes of wanted resistance a, whose tier isn't known: the hardest to get rid of of all it can be. Going by the easiest
        one, the calculation swapped two resistances to and fro for ever."""
        can = {s._fluxed(i, s.pool.by_id[x][1]) for x in s.W[a].ids if x in s.pool.by_id}
        if not can or 0 in can:
            return 0
        low = [f for f in can if f > 1]
        key = lambda f: (s.keys[1][s.tok_cls[f - 2]][0], -sum(x == 1 for x in s.keys[1][s.tok_cls[f - 2]][2]), f)
        return max(low, key=key) if low else 1

    def _forge_table(s):
        """Forgemarks: every unwanted mod is rerolled once and is fixed then. Chance that a side's missing stats all land, per side, tier and looks."""
        if any(n != len(ws) for n, ws in s.goal.groups):
            return []
        out = []
        for k in (0, 1):
            keys, ix = s.keys[k], s.ix[k]
            allg = sum(1 << i for i in range(s.n) if s.side[i] == k)
            for t in FORGES:
                mn = GD.FORGE_MIN[t]
                if not GD.forge_ok(s.cls, t, s.pool.ilvl) or mn not in s.mins:
                    out.append([0.0] * len(s.st[k])); continue
                wt = s.wt[k][s.mins.index(mn)]
                memo = {}

                def hit(g, js, left):
                    if g & allg == allg:
                        return 1.0
                    if not left:
                        return 0.0
                    key = (g, js, left)
                    if key not in memo:
                        bl = _or(keys[c][1] for c in js)
                        a = [(wt[i], g | 1 << i, js) for i in range(s.n) if s.side[i] == k and not g >> i & 1 and not bl >> i & 1 and wt[i] > 0]
                        a += [(wt[s.n + c], g, tuple(sorted(js + (c,)))) for c in range(len(keys)) if not keys[c][1] & g and wt[s.n + c] > 0
                              and (g, tuple(sorted(js + (c,)))) in ix]
                        tot = sum(x[0] for x in a)
                        memo[key] = sum(w * hit(g2, j2, left - 1) for w, g2, j2 in a) / tot if tot else 0.0
                    return memo[key]
                out.append([hit(g, (), len(js)) for g, js in s.st[k]])
        return out


def _or(it):
    r = 0
    for x in it:
        r |= x
    return r


LUA = r"""
local ffi = require "ffi"
local bit = require "bit"
local band, bor, bnot, lshift, rshift = bit.band, bit.bor, bit.bnot, bit.lshift, bit.rshift
local huge, floor, abs = math.huge, math.floor, math.abs
jit.opt.start("maxtrace=20000", "maxrecord=20000", "maxmcode=65536", "maxside=1000", "loopunroll=30", "hotexit=5")
local function DA(t) local n = #t; local a = ffi.new("double[?]", n + 1); for i = 1, n do a[i-1] = t[i] end; return a end
local function IA(t) local n = #t; local a = ffi.new("int32_t[?]", n + 1); for i = 1, n do a[i-1] = t[i] end; return a end
local function CA(t) local n = #t; local a = ffi.new("double[?]", n + 1); for i = 1, n do a[i-1] = t[i] < 0 and huge or t[i] end; return a end
local function pop(x) local c = 0; while x ~= 0 do x = band(x, x - 1); c = c + 1 end; return c end
local function has(g, i) return band(rshift(g, i), 1) == 1 end

return function(Q, tick)
  local n, nl, nd, mc = Q.n, Q.nl, Q.nd, Q.mc
  local S = {}
  local NT = 0
  while Q.side0["add" .. NT] do NT = NT + 1 end
  for k = 0, 1 do
    local q = Q["side" .. k]
    local r = {N = q.N, nc = q.nc, size = IA(q.size), good = IA(q.good), nj = IA(q.nj), bl = IA(q.bl), cb = IA(q.cb), kn = IA(q.kinds), ag = IA(q.ag), ac = IA(q.ac), add = {}}
    for t = 0, NT - 1 do local a = q["add" .. t]; r.add[t] = {off = IA(a.off), to = IA(a.to), w = DA(a.w), tot = DA(a.tot)} end
    local m = q.rem
    r.rem = {off = IA(m.off), kind = IA(m.kind), idx = IA(m.idx), cnt = IA(m.cnt), to = IA(m.to)}
    S[k] = r
  end
  local P, U = S[0], S[1]
  local NP, NS = P.N, U.N
  local met = ffi.new("uint8_t[?]", NP * NS); for i = 1, NP * NS do met[i-1] = Q.met[i] end
  local gb = IA(Q.gb)
  local EG, DG, SP = Q.eg, Q.dg, Q.sp            -- wanted stats an essence gives, ones the Well can offer, the prefixes among all of them
  local nr, nm = #Q.ti.rare, #Q.ti.magic
  local TR, TM = IA(Q.ti.rare), IA(Q.ti.magic)
  local C = {}
  for _, k in ipairs{"trans", "aug", "annul", "regal", "ex", "ex2", "chaos", "magE", "rareE", "flux", "des", "forge"} do C[k] = CA(Q.cost[k]) end
  C.light = Q.cost.light < 0 and huge or Q.cost.light
  C.frac = Q.cost.frac < 0 and huge or Q.cost.frac
  local nME, nRE, nF = #Q.magE, #Q.rareE, #Q.flux
  local ME, RE = IA(Q.magE), IA(Q.rareE)
  local FX, FG = {}, {}
  for j = 1, nF do local a = Q.flux[j]; FX[j-1] = {off = IA(a.off), kind = IA(a.kind), idx = IA(a.idx), cnt = IA(a.cnt), to = IA(a.to), new = IA(a.new), want = a.want} end
  for i = 1, #Q.forge do FG[i-1] = DA(Q.forge[i]) end
  local base, fee = Q.base, 0                       -- fee: the price of the work that is in every C (charge)

  -- The items, in blocks. L: the fixed mod (0 none, 1..n that wanted stat, n+1 an unwanted prefix, n+2 an unwanted suffix). D: the desecrated mod
  -- (0 none, DJ[k] + c an unwanted one of kind c on side k, DW + i wanted stat i). Which one it is has to be known: a calculation that isn't sure "tries
  -- again" for free. C: how many essence (crafted) mods are on. A fixed unwanted mod isn't among the mods of its side any more: that side just holds one
  -- less. Magic items are the last block.
  local DJ = {[0] = 1, [1] = 1 + P.nc}
  local DW = 1 + P.nc + U.nc
  local nb = nl * nd * (mc + 1)
  local blk, TOT = {}, 0
  local function key(L, D, c) return (L * nd + D) * (mc + 1) + c end
  local function rows(T, req, most, need)
    local m, x = ffi.new("int32_t[?]", T.N), 0
    for i = 0, T.N - 1 do if T.size[i] <= most and band(T.good[i], req) == req and (need < 0 or T.kn[i * T.nc + need] > 0) then m[i] = x; x = x + 1 else m[i] = -1 end end
    return m, x
  end
  for L = 0, nl - 1 do for D = 0, nd - 1 do for c = 0, mc do
    local b = key(L, D, c)
    local req, ok = 0, true
    if L >= 1 and L <= n then req = lshift(1, L - 1) end
    local np, ns = -1, -1
    if D >= DW then ok = L ~= D - DW + 1; req = bor(req, lshift(1, D - DW)) elseif D >= DJ[1] then ns = D - DJ[1] elseif D > 0 then np = D - 1 end
    local B = {b = b, L = L, D = D, C = c, cp = Q.cap[1] - (L == n + 1 and 1 or 0), cs = Q.cap[2] - (L == n + 2 and 1 or 0), off = TOT, on = ok}
    if ok then
      B.pm, B.np = rows(P, band(req, SP), B.cp, np)
      B.sm, B.ns = rows(U, band(req, bnot(SP)), B.cs, ns)
      TOT = TOT + B.np * B.ns
    end
    blk[b] = B
  end end end
  local MB = {b = nb, L = 0, D = 0, C = 0, cp = 1, cs = 1, off = TOT, on = true, magic = true}
  MB.pm, MB.np = rows(P, 0, 1, -1); MB.sm, MB.ns = rows(U, 0, 1, -1)
  blk[nb] = MB; TOT = TOT + MB.np * MB.ns
  local valid, fin = ffi.new("uint8_t[?]", TOT), ffi.new("uint8_t[?]", TOT)
  local fb, fp, fs = ffi.new("int32_t[?]", TOT), ffi.new("int32_t[?]", TOT), ffi.new("int32_t[?]", TOT)
  local nst = 0
  for b = 0, nb do local B = blk[b]; if B.on then
    for p = 0, NP - 1 do if B.pm[p] >= 0 then for s = 0, NS - 1 do if B.sm[s] >= 0 then
      local f = B.off + B.pm[p] * B.ns + B.sm[s]
      local ok = B.C == 0 or pop(band(bor(P.good[p], U.good[s]), EG)) >= B.C
      fb[f], fp[f], fs[f] = b, p, s
      if ok then valid[f] = 1; nst = nst + 1; fin[f] = met[p * NS + s] end
    end end end end
  end end
  local function at(b, p, s)
    local B = blk[b]
    if not B.on then return -1 end
    local x, y = B.pm[p], B.sm[s]
    if x < 0 or y < 0 then return -1 end
    local f = B.off + x * B.ns + y
    return valid[f] == 1 and f or -1
  end
  local function fit(L, D, c, p, s)
    -- the item with these marks; without the crafted mark when none of its stats can have it
    for c2 = c, 0, -1 do local f = at(key(L, D, c2), p, s); if f >= 0 then return f end end
    return -1
  end

  -- the Well of Souls' offers, per side and what's blocked, as sets of what can be picked: every way the three options can come, with its exact chance.
  -- (Drawn 4,000 times instead, a stat that comes once in a hundred was off by a sixth, and the sums chose the ways where it was too good: up to 20% too cheap.)
  local nB = #Q.bones
  local offers = {[0] = {}, [1] = {}}
  local hid = {[0] = {}, [1] = {}}
  local function offered(k, blocked, ancient, fac)
    local q = Q["side" .. k]
    -- mods that count for the same and shut out the same are one entry. wN, wL, wF: its weight among the normal mods, the lich ones, and those of the omen's lich
    local ents, at_, anyL, anyF = {}, {}, false, false
    for i = 1, #q.mods do local m = q.mods[i]
      local free = true
      for _, g in ipairs(m[5]) do if blocked[g] then free = false end end
      local norm = m[4] == 0
      if free and (norm and (not ancient or q.ancient[i] == 1) or not norm and #Q.lich > 0) then
        local gs = {}
        for _, g in ipairs(m[5]) do gs[#gs+1] = g end
        table.sort(gs)
        local key = m[2] .. ":" .. table.concat(gs, ",") .. (norm and "" or ":l")
        local e = at_[key]
        if not e then e = {c = m[2] + 1, g = gs, n = 0.0, l = 0.0, f = 0.0}; at_[key] = e; ents[#ents+1] = e end
        if norm then e.n = e.n + m[1] else e.l = e.l + m[1]; anyL = true; if fac > 0 and m[4] == fac then e.f = e.f + m[1]; anyF = true end end
      end
    end
    local E = #ents
    if not anyF then for i = 1, E do ents[i].f = ents[i].l end end
    local W, code = {}, {}                        -- W[1] normal, W[2] lich, W[3] the omen's lich
    for t = 1, 3 do W[t] = ffi.new("double[?]", E + 1) end
    for i = 1, E do W[1][i], W[2][i], W[3][i], code[i] = ents[i].n, ents[i].l, ents[i].f, ents[i].c end
    local conf = {}
    for a = 1, E do conf[a] = ffi.new("uint8_t[?]", E + 1)
      for b = 1, E do for _, x in ipairs(ents[a].g) do for _, y in ipairs(ents[b].g) do if x == y then conf[a][b] = 1 end end end end
      conf[a][a] = 1
    end
    local hist, by = {}, ffi.new("double[?]", 256)
    local function put3(a, b, c, pr)              -- the codes as a set, in order; 0: none
      if a > b then a, b = b, a end; if b > c then b, c = c, b end; if a > b then a, b = b, a end
      if a == b then a = 0 end; if b == c then b = a; a = 0 end
      if a > b then a, b = b, a end
      local key = a * 65536 + b * 256 + c
      if key > 0 then hist[key] = (hist[key] or 0) + pr end
    end
    -- what is drawn next: lich ones first (from the omen's lich the very first), then normal ones, and lich ones again when no normal one is left
    local function draw(n1, c1, n2, c2, done, nlich, pr)
      if done == 3 then put3(c1, c2, 0, pr) return end
      local x1, x2 = n1 > 0 and conf[n1] or nil, n2 > 0 and conf[n2] or nil
      local function open(w) local t = 0.0; for i = 1, E do if w[i] > 0 and not (x1 and x1[i] == 1) and not (x2 and x2[i] == 1) then t = t + w[i] end end; return t end
      local w = done == 0 and nlich > 0 and W[3] or done < nlich and W[2] or W[1]
      local tot = open(w)
      if tot == 0 and w ~= W[1] then w = W[1]; tot = open(w) end
      if tot == 0 then w = W[2]; tot = open(w) end
      if tot == 0 then put3(c1, c2, 0, pr) return end
      if done == 2 then
        for c = 0, 255 do by[c] = 0 end
        for i = 1, E do if w[i] > 0 and not (x1 and x1[i] == 1) and not (x2 and x2[i] == 1) then by[code[i]] = by[code[i]] + w[i] end end
        for c = 1, 255 do if by[c] > 0 then put3(c1, c2, c, pr * by[c] / tot) end end
        return
      end
      for i = 1, E do if w[i] > 0 and not (x1 and x1[i] == 1) then
        if done == 0 then draw(i, code[i], 0, 0, 1, nlich, pr * w[i] / tot) else draw(n1, c1, i, code[i], 2, nlich, pr * w[i] / tot) end
      end end
    end
    if E > 0 then
      if anyL then for i = 1, #Q.lich do draw(0, 0, 0, 0, 0, i, Q.lich[i]) end else draw(0, 0, 0, 0, 0, 0, 1.0) end
    end
    local names = {}
    for x in pairs(hist) do names[#names+1] = x end
    table.sort(names)                             -- the same order every time: the same answer every time
    local off, codes, pr = {0}, {}, {}
    for _, x in ipairs(names) do
      for _, c in ipairs({floor(x / 65536), floor(x / 256) % 256, x % 256}) do if c > 0 then codes[#codes+1] = c - 1 end end
      off[#off+1] = #codes; pr[#pr+1] = hist[x]
    end
    return {n = #pr, off = IA(off), code = IA(codes), p = DA(pr)}
  end
  if nB > 0 then
    for k = 0, 1 do
      local T, ids, cnt = S[k], {}, 0
      hid[k] = ffi.new("int32_t[?]", T.N)
      for x = 0, T.N - 1 do
        local kk = T.good[x] * 4096 + T.bl[x]
        if not ids[kk] then
          ids[kk] = cnt; cnt = cnt + 1
          local blocked = {}
          for i = 0, n - 1 do if has(bor(T.good[x], T.bl[x]), i) then for _, g in ipairs(Q.ggr[i+1]) do blocked[g] = true end end end
          offers[k][ids[kk]] = {}
          for b = 1, nB do offers[k][ids[kk]][b-1] = offered(k, blocked, Q.bones[b][1] == 1, Q.bones[b][2]) end
        end
        hid[k][x] = ids[kk]
      end
    end
  end

  local V = ffi.new("double[?]", TOT)
  local u, q = ffi.new("double[?]", TOT), ffi.new("double[?]", TOT)
  local act = ffi.new("int32_t[?]", TOT)
  local XP, XS, AA = {}, {}, {}
  for i = 0, nr - 1 do local t = TR[i]; XP[t] = ffi.new("double[?]", TOT); XS[t] = ffi.new("double[?]", TOT); AA[t] = ffi.new("double[?]", TOT) end
  local R = Q.R0

  local RESTART = 1 * 4096
  local function code(kind, a, b) return kind * 4096 + a * 16 + (b or 0) end

  -- what one more mod is worth, for every item and orb tier: XP / XS the sum over what a prefix / suffix can be, AA the average of both
  local function sums(B)
    local o, ns, pm, sm, cp, cs = B.off, B.ns, B.pm, B.sm, B.cp, B.cs
    for i = 0, nr - 1 do
      local t = TR[i]
      local ap, as = P.add[t], U.add[t]
      local xp, xs, aa = XP[t], XS[t], AA[t]
      for p = 0, NP - 1 do if pm[p] >= 0 then
        local a0, a1 = ap.off[p], ap.off[p+1] - 1
        local openP, op = P.size[p] < cp, o + pm[p] * ns
        for s = 0, NS - 1 do local y0 = sm[s]; if y0 >= 0 then
          local f = op + y0
          if valid[f] == 1 then
            local x, y, w = 0.0, 0.0, 0.0
            if openP then for e = a0, a1 do x = x + ap.w[e] * V[o + pm[ap.to[e]] * ns + y0] end; w = ap.tot[p] end
            if U.size[s] < cs then for e = as.off[s], as.off[s+1] - 1 do y = y + as.w[e] * V[op + sm[as.to[e]]] end; w = w + as.tot[s] end
            xp[f], xs[f] = x, y
            aa[f] = w > 0 and (x + y) / w or V[f]
          end
        end end
      end end
    end
  end

  -- one mod goes: tT/tP = the items it can leave and their chances
  local tT, tP, tn = ffi.new("int32_t[?]", 8192), ffi.new("double[?]", 8192), 0
  local function put(f, p) tT[tn] = f; tP[tn] = p; tn = tn + 1 end
  local function gone(B, p, s, how)
    -- how: 0 any mod, 1 a prefix, 2 a suffix, 3 the lowest one (Whittling). false when it can't be used
    tn = 0
    local L, D, c = B.L, B.D, B.C
    local g = bor(P.good[p], U.good[s])
    local free = band(g, bnot((L >= 1 and L <= n) and lshift(1, L - 1) or 0))
    local low = -1
    if how == 3 then
      low = 99
      for e = P.rem.off[p], P.rem.off[p+1] - 1 do if P.rem.kind[e] == 1 and P.cb[P.rem.idx[e]] < low then low = P.cb[P.rem.idx[e]] end end
      for e = U.rem.off[s], U.rem.off[s+1] - 1 do if U.rem.kind[e] == 1 and U.cb[U.rem.idx[e]] < low then low = U.cb[U.rem.idx[e]] end end
      if low == 99 then return false end
      for i = 0, n - 1 do if has(free, i) and gb[i] <= low then return false end end
    end
    local tot = 0
    for k = 0, 1 do if how == 0 or how == 3 or how == k + 1 then
      local T, x = S[k], k == 0 and p or s
      for e = T.rem.off[x], T.rem.off[x+1] - 1 do
        if T.rem.kind[e] == 1 then if low < 0 or T.cb[T.rem.idx[e]] == low then tot = tot + T.rem.cnt[e] end
        elseif low < 0 and T.rem.idx[e] ~= L - 1 then tot = tot + 1 end
      end
    end end
    if tot == 0 then return false end
    local nce = c > 0 and pop(band(g, EG)) or 1
    for k = 0, 1 do if how == 0 or how == 3 or how == k + 1 then
      local T, x = S[k], k == 0 and p or s
      for e = T.rem.off[x], T.rem.off[x+1] - 1 do
        local i, y = T.rem.idx[e], T.rem.to[e]
        local p1, s1 = k == 0 and y or p, k == 0 and s or y
        if T.rem.kind[e] == 1 then
          if low < 0 or T.cb[i] == low then
            local pr = T.rem.cnt[e] / tot
            if D == DJ[k] + i then
              local pd = 1 / T.rem.cnt[e]
              put(fit(L, 0, c, p1, s1), pr * pd)
              if pd < 1 then put(fit(L, D, c, p1, s1), pr * (1 - pd)) end
            else put(fit(L, D, c, p1, s1), pr) end
          end
        elseif low < 0 and i ~= L - 1 then
          local pr, D2 = 1 / tot, D == DW + i and 0 or D
          local pc = (c > 0 and has(EG, i)) and c / nce or 0
          if pc > 0 then put(fit(L, D2, c - 1, p1, s1), pr * pc) end
          if pc < 1 then put(fit(L, D2, c, p1, s1), pr * (1 - pc)) end
        end
      end
    end end
    return true
  end

  local function fluxes(B, p, s, F)
    -- an Arcane Flux: one of the resistances it can change. A desecrated or crafted one stays that
    tn = 0
    local w, L, D, c = 0, B.L, B.D, B.C
    for e = F.off[s], F.off[s+1] - 1 do if not (F.kind[e] == 0 and F.idx[e] == L - 1) then w = w + F.cnt[e] end end
    if w == 0 then return false end
    local g = bor(P.good[p], U.good[s])
    local nce = c > 0 and pop(band(g, EG)) or 1
    for e = F.off[s], F.off[s+1] - 1 do if not (F.kind[e] == 0 and F.idx[e] == L - 1) then
      local y, pr, a = F.to[e], F.cnt[e] / w, F.idx[e]
      if B.magic then put(at(nb, p, y), pr)
      else
        local hit = F.new[e] < 0
        local D1 = hit and DW + F.want or DJ[1] + F.new[e]       -- what the desecrated mod is when it's the one that changed
        if F.kind[e] == 1 then
          local pd = D == DJ[1] + a and 1 / F.cnt[e] or 0
          if pd > 0 then put(fit(L, D1, c, p, y), pr * pd) end
          if pd < 1 then put(fit(L, D, c, p, y), pr * (1 - pd)) end
        else
          local D2 = D == DW + a and D1 or D
          local pc = (c > 0 and has(EG, a)) and c / nce or 0
          if pc > 0 then put(hit and has(EG, F.want) and fit(L, D2, c, p, y) or -1, pr * pc) end     -- a crafted mod that is unwanted now: no essence any more
          if pc < 1 then put(fit(L, D2, c, p, y), pr * (1 - pc)) end
        end
      end
    end end
    return true
  end

  local function pickbest(B, k, p, s, h, e)
    -- the best of one set of offers: value and item
    local T, x = S[k], k == 0 and p or s
    local bv, bf = huge, -1
    for j = h.off[e], h.off[e+1] - 1 do
      local c = h.code[j]
      local y, D2
      if c < n then y = T.ag[x * n + c]; D2 = DW + c else y = T.ac[x * T.nc + c - n]; D2 = DJ[k] + c - n end
      if y >= 0 then
        local f = fit(B.L, D2, B.C, k == 0 and y or p, k == 0 and s or y)
        if f >= 0 and V[f] < bv then bv, bf = V[f], f end
      end
    end
    return bv, bf
  end
  local function well(B, k, p, s, v)
    local h = offers[k][hid[k][k == 0 and p or s]][v]
    local x = 0.0
    for e = 0, h.n - 1 do local bv = pickbest(B, k, p, s, h, e); if bv == huge then bv = R end; x = x + h.p[e] * bv end
    return x, h
  end
  local function well2(B, k, p, s, v, once, h)
    local x = 0.0
    for e = 0, h.n - 1 do local bv = pickbest(B, k, p, s, h, e); if bv > once then bv = once end; x = x + h.p[e] * bv end
    return x
  end

  local function fracs(B, p, s)
    -- the Fracturing Orb: one random mod (not the desecrated one) is fixed
    tn = 0
    local nall = P.size[p] + U.size[s] - (B.D ~= 0 and 1 or 0)
    if B.L ~= 0 or nall < 4 then return false end
    local g = bor(P.good[p], U.good[s])
    for i = 0, n - 1 do if has(g, i) and B.D ~= DW + i then put(fit(i + 1, B.D, B.C, p, s), 1 / nall) end end
    for k = 0, 1 do
      local T, x = S[k], k == 0 and p or s
      for e = T.rem.off[x], T.rem.off[x+1] - 1 do if T.rem.kind[e] == 1 then
        local w = T.rem.cnt[e] - (B.D == DJ[k] + T.rem.idx[e] and 1 or 0)
        if w > 0 then
          local y = T.rem.to[e]
          -- a fixed mod that blocks a wanted stat: that item is dead
          local dead = band(T.bl[x], bnot(T.bl[y])) ~= 0
          put(dead and -1 or fit(n + 1 + k, B.D, B.C, k == 0 and y or p, k == 0 and s or y), w / nall)
        end
      end end
    end
    return true
  end

  local function val() local x = 0.0; for i = 0, tn - 1 do local f = tT[i]; x = x + tP[i] * (f < 0 and R or V[f]) end; return x end
  local onP = {}                                 -- is this wanted stat a prefix
  for i = 0, n - 1 do onP[i] = has(SP, i) end
  local function essence(B, p, s, k, om)
    -- a Perfect Essence: a mod goes (om: from its own side; a full side is always its own), its stat comes
    local i = RE[k]
    local mine = onP[i]
    local full
    if mine then full = P.size[p] >= B.cp else full = U.size[s] >= B.cs end
    if om == 1 and full then return false end
    if not gone(B, p, s, (om == 1 or full) and (mine and 1 or 2) or 0) then return false end
    for z = 0, tn - 1 do
      local f1 = tT[z]
      if f1 >= 0 then
        local B1, p1, s1 = blk[fb[f1]], fp[f1], fs[f1]
        local y = mine and P.ag[p1 * n + i] or not mine and U.ag[s1 * n + i]
        if y >= 0 then tT[z] = fit(B1.L, B1.D, B1.C + 1, mine and y or p1, mine and s1 or y) end
      end
    end
    return true
  end

  local function light(B, p, s)
    -- the Omen of Light: the desecrated mod goes. Also a wanted one: it can be in the way of a stat that only the Well of Souls gives
    local w = B.D >= DW
    local k = w and (onP[B.D - DW] and 0 or 1) or not w and (B.D >= DJ[1] and 1 or 0)
    local T, x, kind, idx = S[k], k == 0 and p or s, w and 0 or 1, B.D - (w and DW or DJ[k])
    tn = 0
    for e = T.rem.off[x], T.rem.off[x+1] - 1 do if T.rem.kind[e] == kind and T.rem.idx[e] == idx then
      put(fit(B.L, 0, B.C, k == 0 and T.rem.to[e] or p, k == 0 and s or T.rem.to[e]), 1)
    end end
  end

  -- the best step for one item: its value, the step
  local function best(B, p, s, f)
    local bv, ba = R, RESTART
    local function try(v, a) if v < bv - 1e-9 * abs(bv) then bv, ba = v, a end end
    local sp, ss = P.size[p], U.size[s]
    if B.magic then
      local z = sp + ss
      if z == 1 then
        for t = 0, nm - 1 do
          local T, tt = (sp == 0) and P or U, TM[t]
          local a = T.add[tt]; local x = sp == 0 and p or s
          if a.tot[x] > 0 and C.aug[t] < bv then
            local v = 0.0
            for e = a.off[x], a.off[x+1] - 1 do v = v + a.w[e] * V[at(nb, sp == 0 and a.to[e] or p, sp == 0 and s or a.to[e])] end
            try(C.aug[t] + v / a.tot[x], code(3, t))
          end
        end
      end
      if z > 0 and C.annul[0] < bv then
        local v = 0.0
        if sp > 0 then v = v + V[at(nb, P.rem.to[P.rem.off[p]], s)] end
        if ss > 0 then v = v + V[at(nb, p, U.rem.to[U.rem.off[s]])] end
        try(C.annul[0] + v / z, code(4, 0))
      end
      local r = at(0, p, s)
      for t = 0, nr - 1 do
        local tt = TR[t]
        if C.regal[t*3] < bv then try(C.regal[t*3] + AA[tt][r], code(5, t, 0)) end
        if C.regal[t*3+1] < bv and P.add[tt].tot[p] > 0 then try(C.regal[t*3+1] + XP[tt][r] / P.add[tt].tot[p], code(5, t, 1)) end
        if C.regal[t*3+2] < bv and U.add[tt].tot[s] > 0 then try(C.regal[t*3+2] + XS[tt][r] / U.add[tt].tot[s], code(5, t, 2)) end
      end
      for k = 0, nME - 1 do if C.magE[k] < bv then
        local i = ME[k]
        local y = onP[i] and P.ag[p * n + i] or not onP[i] and U.ag[s * n + i]
        if y >= 0 then try(C.magE[k] + V[fit(0, 0, 1 <= mc and 1 or 0, onP[i] and y or p, onP[i] and s or y)], code(6, k)) end
      end end
      for j = 0, nF - 1 do if C.flux[j] < bv and fluxes(B, p, s, FX[j]) then try(C.flux[j] + val(), code(15, j)) end end
      return bv, ba
    end
    local oP, oS = sp < B.cp, ss < B.cs
    local o, ns, pm, sm = B.off, B.ns, B.pm, B.sm
    for t = 0, nr - 1 do
      local tt = TR[t]
      local wp, ws = oP and P.add[tt].tot[p] or 0, oS and U.add[tt].tot[s] or 0
      if wp + ws > 0 then
        try(C.ex[t*3] + AA[tt][f], code(7, t, 0))
        if wp > 0 and ws > 0 then
          try(C.ex[t*3+1] + XP[tt][f] / wp, code(7, t, 1))
          try(C.ex[t*3+2] + XS[tt][f] / ws, code(7, t, 2))
        end
        -- two at once
        if C.ex2[t*3] < bv and (B.cp - sp) + (B.cs - ss) >= 2 then
          local v = 0.0
          local ap, as = P.add[tt], U.add[tt]
          local op = o + pm[p] * ns
          if wp > 0 then for e = ap.off[p], ap.off[p+1] - 1 do local f1 = o + pm[ap.to[e]] * ns + sm[s]; v = v + ap.w[e] * (fin[f1] == 1 and 0 or AA[tt][f1]) end end
          if ws > 0 then for e = as.off[s], as.off[s+1] - 1 do local f1 = op + sm[as.to[e]]; v = v + as.w[e] * (fin[f1] == 1 and 0 or AA[tt][f1]) end end
          try(C.ex2[t*3] + v / (wp + ws), code(8, t, 0))
          if wp > 0 and ws > 0 then
            if B.cp - sp >= 2 then
              v = 0.0
              for e = ap.off[p], ap.off[p+1] - 1 do local y = ap.to[e]; local f1 = o + pm[y] * ns + sm[s]
                v = v + ap.w[e] * (fin[f1] == 1 and 0 or ap.tot[y] > 0 and XP[tt][f1] / ap.tot[y] or V[f1]) end
              try(C.ex2[t*3+1] + v / wp, code(8, t, 1))
            end
            if B.cs - ss >= 2 then
              v = 0.0
              for e = as.off[s], as.off[s+1] - 1 do local y = as.to[e]; local f1 = op + sm[y]
                v = v + as.w[e] * (fin[f1] == 1 and 0 or as.tot[y] > 0 and XS[tt][f1] / as.tot[y] or V[f1]) end
              try(C.ex2[t*3+2] + v / ws, code(8, t, 2))
            end
          end
        end
      end
    end
    local junk = P.nj[p] + U.nj[s]
    if junk > 0 then
      for how = 0, 3 do
        if (how == 0 or how == 3 or (how == 1 and P.nj[p] > 0) or (how == 2 and U.nj[s] > 0)) and (C.chaos[how] < bv or how < 3 and C.annul[how] < bv) and gone(B, p, s, how) then
          if how < 3 and C.annul[how] < bv then try(C.annul[how] + val(), code(10, 0, how)) end
          for t = 0, nr - 1 do
            local c = C.chaos[t*4+how]
            if c < bv then
              local a, v = AA[TR[t]], 0.0
              for i = 0, tn - 1 do local g = tT[i]; v = v + tP[i] * (g < 0 and R or a[g]) end
              try(c + v, code(9, t, how))
            end
          end
        end
      end
    end
    if B.D > 0 and C.light < bv then light(B, p, s); if tn > 0 then try(C.light + val(), code(11, 0)) end end
    if B.C < mc then
      local g, bl = bor(P.good[p], U.good[s]), bor(P.bl[p], U.bl[s])
      for k = 0, nRE - 1 do if not has(bor(g, bl), RE[k]) then
        for om = 0, 1 do if C.rareE[k*2+om] < bv and essence(B, p, s, k, om) then try(C.rareE[k*2+om] + val(), code(12, k, om)) end end
      end end
    end
    if nB > 0 and B.D == 0 then
      for k = 0, 1 do if (k == 0 and oP) or (k == 1 and oS) then
        local both = (oP and oS) and 1 or 0
        for v = 0, nB - 1 do
          local c0 = C.des[((v * 2 + k) * 2 + both) * 2]
          if c0 < bv then
            local x, h = well(B, k, p, s, v)
            try(c0 + x, code(13, v, k * 2))
            local c1 = C.des[((v * 2 + k) * 2 + both) * 2 + 1]
            if c1 < bv then try(c1 + well2(B, k, p, s, v, x, h), code(13, v, k * 2 + 1)) end
          end
        end
      end end
    end
    if nB > 0 and B.D == 0 and oP and oS then                      -- without a Necromancy omen
      for v = 0, nB - 1 do
        local c0, c1 = C.des[v * 8], C.des[v * 8 + 1]
        if c0 < bv then
          local x0, h0 = well(B, 0, p, s, v)
          local x1, h1 = well(B, 1, p, s, v)
          try(c0 + (x0 + x1) / 2, code(13, v, 4))
          if c1 < bv then try(c1 + (well2(B, 0, p, s, v, x0, h0) + well2(B, 1, p, s, v, x1, h1)) / 2, code(13, v, 5)) end
        end
      end
    end
    if C.frac < bv and fracs(B, p, s) then try(C.frac + val(), code(14, 0)) end
    for j = 0, nF - 1 do if C.flux[j] < bv and fluxes(B, p, s, FX[j]) then try(C.flux[j] + val(), code(15, j)) end end
    if B.L == 0 and junk > 0 and sp == B.cp and ss == B.cs then
      for t = 0, 2 do if C.forge[t] < bv and FG[t] then
        local pr = FG[t][p] * FG[3 + t][s]
        if pr > 0 then try((C.forge[t] - fee) * junk + fee + (1 - pr) * R, code(16, t)) end          -- a material for each line
      end end
    end
    return bv, ba
  end

  -- the items one step can lead to
  local function merge()
    local acc, order, m = {}, {}, 0
    for i = 0, tn - 1 do local g = tT[i]; if not acc[g] then acc[g] = 0; m = m + 1; order[m] = g end; acc[g] = acc[g] + tP[i] end
    tn = 0
    for i = 1, m do put(order[i], acc[order[i]]) end
  end
  local function adds(tt, B, p, s, wP, wS, scale)
    local ap, as = P.add[tt], U.add[tt]
    local w = (wP and ap.tot[p] or 0) + (wS and as.tot[s] or 0)
    if w == 0 then put(at(B.b, p, s), scale) return end
    if wP then for e = ap.off[p], ap.off[p+1] - 1 do put(at(B.b, ap.to[e], s), scale * ap.w[e] / w) end end
    if wS then for e = as.off[s], as.off[s+1] - 1 do put(at(B.b, p, as.to[e]), scale * as.w[e] / w) end end
  end
  local T1, P1 = {}, {}
  local function expand(f, a)
    local B, p, s = blk[fb[f]], fp[f], fs[f]
    local kind = floor(a / 4096); local x = floor((a - kind * 4096) / 16); local y = a % 16
    tn = 0
    if kind == 3 then adds(TM[x], B, p, s, P.size[p] == 0, U.size[s] == 0, 1); return C.aug[x]
    elseif kind == 4 then
      local z = P.size[p] + U.size[s]
      if P.size[p] > 0 then put(at(nb, P.rem.to[P.rem.off[p]], s), 1 / z) end
      if U.size[s] > 0 then put(at(nb, p, U.rem.to[U.rem.off[s]]), 1 / z) end
      return C.annul[0]
    elseif kind == 5 then adds(TR[x], blk[0], p, s, y ~= 2, y ~= 1, 1); return C.regal[x*3+y]
    elseif kind == 6 then
      local i = ME[x]; local yy = onP[i] and P.ag[p * n + i] or not onP[i] and U.ag[s * n + i]
      put(fit(0, 0, 1 <= mc and 1 or 0, onP[i] and yy or p, onP[i] and s or yy), 1); return C.magE[x]
    elseif kind == 7 then adds(TR[x], B, p, s, y ~= 2 and P.size[p] < B.cp, y ~= 1 and U.size[s] < B.cs, 1); return C.ex[x*3+y]
    elseif kind == 8 or kind == 9 then
      if kind == 8 then adds(TR[x], B, p, s, y ~= 2 and P.size[p] < B.cp, y ~= 1 and U.size[s] < B.cs, 1) else gone(B, p, s, y) end
      merge()
      local m = tn
      for i = 0, m - 1 do T1[i], P1[i] = tT[i], tP[i] end
      tn = 0
      for i = 0, m - 1 do local g = T1[i]
        if g < 0 then put(-1, P1[i])
        elseif kind == 9 or fin[g] == 0 then
          local B1, p1, s1 = blk[fb[g]], fp[g], fs[g]
          adds(TR[x], B1, p1, s1, (kind == 9 or y ~= 2) and P.size[p1] < B1.cp, (kind == 9 or y ~= 1) and U.size[s1] < B1.cs, P1[i])
        end
      end
      merge()
      return kind == 8 and C.ex2[x*3+y] or C.chaos[x*4+y]
    elseif kind == 10 then gone(B, p, s, y); return C.annul[y]
    elseif kind == 11 then light(B, p, s); return C.light
    elseif kind == 12 then essence(B, p, s, x, y); return C.rareE[x*2+y]
    elseif kind == 13 then
      local side, echo = floor(y / 2), y % 2                        -- side 2: both have room and no omen says which: one as likely as the other
      local both = side < 2 and (P.size[p] < B.cp and U.size[s] < B.cs) and 1 or 0
      for k = side == 2 and 0 or side, side == 2 and 1 or side do
        local w = side == 2 and .5 or 1
        local once, h = well(B, k, p, s, x)
        local re = 0
        for e = 0, h.n - 1 do
          local bv, bf = pickbest(B, k, p, s, h, e)
          if echo == 1 and bv > once then re = re + h.p[e] else put(bf, w * h.p[e]) end
        end
        if re > 0 then for e = 0, h.n - 1 do local _bv, bf = pickbest(B, k, p, s, h, e); put(bf, w * re * h.p[e]) end end
      end
      merge()
      return C.des[((x * 2 + side % 2) * 2 + both) * 2 + echo]
    elseif kind == 14 then fracs(B, p, s); return C.frac
    elseif kind == 15 then fluxes(B, p, s, FX[x]); return C.flux[x]
    elseif kind == 16 then put(-1, 1 - FG[x][p] * FG[3 + x][s]); return (C.forge[x] - fee) * (P.nj[p] + U.nj[s]) + fee
    end
    error("step " .. a)
  end

  local function sweep(update, all)
    for b = 0, nb - 1 do if blk[b].on then sums(blk[b]) end end
    local changed = 0
    for b = nb, 0, -1 do local B = blk[b]; if B.on then
      for f = B.off, B.off + B.np * B.ns - 1 do
        if valid[f] == 1 and fin[f] == 0 and (all or act[f] ~= RESTART) then
          local v, a = best(B, fp[f], fs[f], f)
          if a ~= act[f] then changed = changed + 1; act[f] = a end
          u[f] = v
        end
      end
    end end
    if update then for f = 0, TOT - 1 do if valid[f] == 1 and fin[f] == 0 then V[f] = u[f] end end end
    return changed
  end

  -- what the chosen steps cost: u = until done or thrown away, q = the chance of being thrown away
  local id = ffi.new("int32_t[?]", TOT)
  local uo = ffi.new("double[?]", TOT)
  local un = ffi.new("double[?]", TOT)        -- like uo, in things to do instead of money
  local cap, worst = 1000000, 0               -- worst: how far off the sums still are when there was no more time (0: right)
  local col, val2 = ffi.new("int32_t[?]", cap), ffi.new("double[?]", cap)
  local function evaluate(count)
    local K = 0
    local list = {}
    for f = 0, TOT - 1 do
      id[f] = -1
      if valid[f] == 1 and fin[f] == 0 and act[f] ~= RESTART then id[f] = K; list[K] = f; K = K + 1 end
    end
    local ptr = ffi.new("int32_t[?]", K + 1)
    local c, r, dg = ffi.new("double[?]", K + 1), ffi.new("double[?]", K + 1), ffi.new("double[?]", K + 1)
    local nz = 0
    for k = 0, K - 1 do
      local f = list[k]
      local cost = expand(f, act[f])
      local diag, rr = 1.0, 0.0
      if nz + tn > cap then
        local cap2 = cap * 2
        local a1, a2 = ffi.new("int32_t[?]", cap2), ffi.new("double[?]", cap2)
        ffi.copy(a1, col, nz * 4); ffi.copy(a2, val2, nz * 8)
        col, val2, cap = a1, a2, cap2
      end
      local n0 = nz
      for i = 0, tn - 1 do
        local g, w = tT[i], tP[i]
        if g < 0 then rr = rr + w
        elseif fin[g] == 0 then
          local j = id[g]
          if j < 0 then rr = rr + w elseif j == k then diag = diag - w else col[nz] = j; val2[nz] = w; nz = nz + 1 end
        end
      end
      if diag < 1e-12 then diag = 1e-12 end
      dg[k] = 1 / diag
      for i = n0, nz - 1 do val2[i] = val2[i] / diag end
      c[k], r[k] = cost / diag, rr / diag
      ptr[k + 1] = nz
    end
    local function mul(x, y)          -- y = x - P x
      for k = 0, K - 1 do local t = x[k]; for e = ptr[k], ptr[k+1] - 1 do t = t - val2[e] * x[col[e]] end; y[k] = t end
    end
    local function vec() return ffi.new("double[?]", K + 1) end
    local function dot(a, b) local t = 0.0; for i = 0, K - 1 do t = t + a[i] * b[i] end; return t end
    local tmp, wk = vec(), {}
    for i = 1, 7 do wk[i] = vec() end
    local function solve(rhs, x, scale)
      -- right when no step's sum is off by more than a ten-thousandth of what the step costs (scale: the same in the unit of x)
      local function off()
        mul(x, tmp)
        local d = 0
        for k = 0, K - 1 do local z = abs(rhs[k] - tmp[k]) / (c[k] * scale); if z > d or z ~= z then d = z end end
        return d
      end
      local function plain(rounds)
        for it = 1, rounds do
          for k = 0, K - 1 do local t = rhs[k]; for e = ptr[k], ptr[k+1] - 1 do t = t + val2[e] * x[col[e]] end; x[k] = t end
        end
      end
      local keep = wk[7]
      local d = off()
      for go = 1, 12 do
        if d < 1e-4 then return end
        plain(4)
        d = off()
        ffi.copy(keep, x, K * 8)
        -- BiCGSTAB, in units of what each step costs
        local rs, r0, pp, vv, ss, tt = wk[1], wk[2], wk[3], wk[4], wk[5], wk[6]
        mul(x, vv)
        for i = 0, K - 1 do rs[i] = rhs[i] - vv[i]; r0[i] = rs[i] / (c[i] * c[i]); pp[i] = 0; vv[i] = 0 end
        local rho, al, om = 1.0, 1.0, 1.0
        for it = 1, 150 do
          local rho1 = dot(r0, rs)
          if rho1 == 0 or rho1 ~= rho1 then break end
          local be = rho1 / rho * al / om
          for i = 0, K - 1 do pp[i] = rs[i] + be * (pp[i] - om * vv[i]) end
          mul(pp, vv)
          al = rho1 / dot(r0, vv)
          for i = 0, K - 1 do ss[i] = rs[i] - al * vv[i] end
          mul(ss, tt)
          local t1, t2 = 0.0, 0.0
          for i = 0, K - 1 do local z = 1 / (c[i] * c[i]); t1 = t1 + tt[i] * ss[i] * z; t2 = t2 + tt[i] * tt[i] * z end
          if t2 == 0 then for i = 0, K - 1 do x[i] = x[i] + al * pp[i] end break end
          om = t1 / t2
          for i = 0, K - 1 do x[i] = x[i] + al * pp[i] + om * ss[i]; rs[i] = ss[i] - om * tt[i] end
          rho = rho1
          if it % 10 == 0 then
            local z = 0; for i = 0, K - 1 do local y = abs(rs[i]) / (c[i] * scale); if y > z or y ~= y then z = y end end
            if z < 3e-5 or z ~= z then break end
          end
        end
        local d2 = off()
        if d2 ~= d2 or d2 > d then ffi.copy(x, keep, K * 8); plain(go < 6 and 200 or 2000); d = off() else d = d2 end
      end
      worst = math.max(worst, d)
    end
    local xu, xq = vec(), vec()
    for k = 0, K - 1 do local f = list[k]; xu[k] = uo[f]; xq[k] = q[f] end
    solve(c, xu, 1); solve(r, xq, 1 / R)
    if count then
      local xn = vec()                         -- dg: a step that can leave the item as it was counts every time it's done
      for k = 0, K - 1 do xn[k] = un[list[k]] end
      solve(dg, xn, 1)
      for f = 0, TOT - 1 do un[f] = id[f] >= 0 and xn[id[f]] or 0 end
    end
    for f = 0, TOT - 1 do if valid[f] == 1 then
      if fin[f] == 1 then uo[f], q[f] = 0, 0
      elseif id[f] < 0 then uo[f], q[f] = 0, 1
      else uo[f], q[f] = xu[id[f]], xq[id[f]] end
    end end
    return K
  end

  for f = 0, TOT - 1 do if valid[f] == 0 then V[f] = 1e18 elseif fin[f] == 0 then V[f] = R; act[f] = RESTART end end
  local pe, se = 0, 0                          -- the empty sides
  for p = 0, NP - 1 do if P.size[p] == 0 then pe = p end end
  for s = 0, NS - 1 do if U.size[s] == 0 then se = s end end
  local tr = 0
  local function start()
    -- the first orb on a white base: what a finished item costs with the best tier
    local bv, bn, bb = huge, 0, huge
    if Q.start then                            -- the base isn't white: from these items, one as likely as the other
      local x, y, z, w = 0.0, 0.0, 0.0, 1 / #Q.start
      for i = 1, #Q.start do
        local a = Q.start[i]
        local f = a[1] == 1 and at(nb, a[5], a[6]) or a[1] == 0 and fit(a[2], a[3], a[4], a[5], a[6])
        if f < 0 then f = fit(a[2], 0, a[4], a[5], a[6]) end
        if f < 0 then y = y + w else x = x + w * uo[f]; y = y + w * q[f]; z = z + w * un[f] end
      end
      return y < 1 - 1e-13 and (base + x) / (1 - y) or huge, (Q.trip + z) / (1 - y), 1 / (1 - y)
    end
    for t = 0, nm - 1 do if C.trans[t] < huge then
      tn = 0
      adds(TM[t], MB, pe, se, true, true, 1)
      local x, y, z = C.trans[t], 0.0, 1.0
      for i = 0, tn - 1 do x = x + tP[i] * uo[tT[i]]; y = y + tP[i] * q[tT[i]]; z = z + tP[i] * un[tT[i]] end
      if y < 1 - 1e-13 then local v = (base + x) / (1 - y); if v < bv then bv, bn, bb, tr = v, (Q.trip + z) / (1 - y), 1 / (1 - y), t end end
    end end
    return bv, bn, bb
  end
  -- a price for the work: what every thing to do costs on top of its orbs (fee), a base counts for Q.trip of them. toll: what a base costs on top of that (see Q.most)
  local C0, base0, len = {}, base, {}
  for k, t in pairs(C) do C0[k] = type(t) == "number" and t or {} end
  for k, t in pairs(Q.cost) do if type(t) == "table" then len[k] = #t; for i = 0, #t - 1 do C0[k][i] = C[k][i] end end end
  local toll = 0
  local function charge(x)
    fee, base = x, base0 + x * Q.trip + toll
    for k, t in pairs(C0) do if type(t) == "number" then C[k] = t < huge and t + x or t else for i = 0, len[k] - 1 do C[k][i] = t[i] < huge and t[i] + x or t[i] end end end
  end
  charge(Q.least)
  local rounds = 0
  for it = 1, 4 do sweep(true, true); rounds = rounds + 1; if tick then tick(it) end end
  local K, offBy = 0, 0
  local function values() for f = 0, TOT - 1 do if valid[f] == 1 and fin[f] == 0 then V[f] = uo[f] + q[f] * R end end end
  local function improve(exact)
    local lastR, all = R, true
    for it = 1, 80 do
      -- most items that go in the bin keep going there: they are only looked at again now and then, and once more at the end
      sweep(false, all); rounds = rounds + 1
      worst = 0; K = evaluate()
      offBy = worst
      local R1 = start()
      if R1 < R then R = R1 end
      values()
      if tick then tick(rounds, R) end
      local moved = R < Q.R0 and abs(lastR - R) / R or 1
      if moved < exact and all then break end
      all = R == Q.R0 or it < 2 or moved < exact or (moved < 0.05 and not all)
      lastR = R
    end
  end
  improve(2e-4)
  -- Many ways cost nearly the same, and some of them need a tenth of the bases and orbs. So the price of the work goes up as far as it can while the money
  -- (with the work at its lowest price) stays within Q.easy of the cheapest way.
  local money, todo, low, wide = R, 0, R, 0
  if Q.easy > 0 and R < Q.R0 then
    evaluate(true); local r0, N0, B0 = start()
    todo, low, wide = N0, r0 - fee * N0, B0
    money = low
    local keepA, keepV, keepT, keepR, keepF = ffi.new("int32_t[?]", TOT), ffi.new("double[?]", TOT), tr, R, fee
    ffi.copy(keepA, act, TOT * 4); ffi.copy(keepV, V, TOT * 8)
    local share = 1.0
    for go = 1, Q.most > 0 and B0 > 3 * Q.most and 0 or 3 do                 -- far too many bases: that comes next, and changes all of it anyway
      charge(Q.least + share * low / N0)
      evaluate(false); R = start(); values()
      improve(2e-3)
      evaluate(true)
      local r1, n1 = start()
      local m = r1 - fee * n1
      if m + Q.least * n1 <= (low + Q.least * N0) * (1 + Q.easy) and n1 < todo then           -- money and work together
        money, todo, keepT, keepR, keepF = m, n1, tr, R, fee
        ffi.copy(keepA, act, TOT * 4); ffi.copy(keepV, V, TOT * 8)
        if share < 1 then break end
        share = share * 4
      elseif share > 1 then break
      else share = share / 4 end
    end
    ffi.copy(act, keepA, TOT * 4); ffi.copy(V, keepV, TOT * 8)
    tr, R = keepT, keepR
    charge(keepF)
  end
  -- Hundreds of bases for one item is a way nobody goes. So a base gets dearer until about Q.most are needed. Somewhat more is fine when it saves a lot of money: twice
  -- as many have to be four times as cheap. If it can't be done at all, the way with the fewest bases stays.
  local bases = 0
  if R < Q.R0 then
    evaluate(true); local r0, n0, b0 = start(); bases = b0
    if Q.most > 0 and b0 > Q.most then
      local fee0 = fee
      local keepA, keepV, keepT, keepR, keepO = ffi.new("int32_t[?]", TOT), ffi.new("double[?]", TOT), tr, R, 0
      ffi.copy(keepA, act, TOT * 4); ffi.copy(keepV, V, TOT * 8)
      local x, got, xl, bl, xh, bh = math.max(money, R) / Q.most, b0
      local far = Q.most * 2
      local function score(m, b) return b <= far and m * math.max(1, b / Q.most) ^ 2 or huge end
      for go = 1, 7 do
        toll = x; charge(fee0)
        evaluate(false); R = start(); values()
        improve(1e-2)
        evaluate(true)
        local r1, n1, b1 = start()
        local m = r1 - fee * n1 - toll * b1
        local ok, a, b = b1 <= Q.most, score(m, b1), score(money, got)
        if a < b or a == huge and b == huge and b1 < got * 0.99 then
          money, todo, bases, got, keepT, keepR, keepO = m, n1, b1, b1, tr, R, toll
          ffi.copy(keepA, act, TOT * 4); ffi.copy(keepV, V, TOT * 8)
        elseif b1 > far and go > 3 then break end                                              -- dearer bases, and it still takes as many
        if ok then xh, bh = x, b1 else xl, bl = x, b1 end
        if ok and b1 >= Q.most * 0.7 or xl and xh and xh < xl * 1.25 then break end
        -- what a base would have to cost: from the last two tries, or as if twice as dear means about half as many
        local slope = xl and xh and math.log(bl / bh) / math.log(xh / xl) or 0.9
        x = x * (b1 / (Q.most * 0.92)) ^ (1 / math.max(slope, 0.2))
        if xl and x < xl * 1.05 then x = xl * 1.05 end
        if xh and x > xh / 1.05 then x = xh / 1.05 end
      end
      ffi.copy(act, keepA, TOT * 4); ffi.copy(V, keepV, TOT * 8)
      tr, R = keepT, keepR
      toll = keepO; charge(fee0)
    end
  end
  -- And the easiest way: the one with the least to do that costs at most 1 + Q.ease times as much. Only when that is a lot less to do.
  local more = {}
  if Q.ease > 0 and R < Q.R0 then
    local A1, V1, T1, R1, fee1 = ffi.string(act, TOT * 4), ffi.string(V, TOT * 8), tr, R, fee
    local share, best1 = 1.0, todo * 0.7
    for go = 1, 4 do
      charge(fee1 + share * money / todo)
      evaluate(false); R = start(); values()
      improve(1e-2)
      evaluate(true)
      local r1, n1, b1 = start()
      local m = r1 - fee * n1 - toll * b1
      if m > money * (1 + Q.ease) then break end
      if n1 < best1 then
        best1 = n1
        more = {m, tr, ffi.string(act, TOT * 4), ffi.string(V, TOT * 8), R, n1, b1}
      end
      share = share * 4
    end
    ffi.copy(act, A1, TOT * 4); ffi.copy(V, V1, TOT * 8)
    tr, R = T1, R1
  end
  local offs, nss = {}, {}
  for b = 0, nb do offs[b + 1] = blk[b].on and blk[b].off or -1; nss[b + 1] = blk[b].on and blk[b].ns or 0 end
  return money, nst, K, rounds, tr, offBy, table.concat(offs, ","), table.concat(nss, ","), ffi.string(act, TOT * 4), ffi.string(V, TOT * 8), ffi.string(valid, TOT), R, low, todo, bases, wide, unpack(more)
end
"""


class Solved:
    """The calculation's answer for one goal: .R what a finished item costs by it (Exalted); .V is that from every item on, with the price of the work in it."""

    def __init__(s, tables, tick=None):
        import array
        import lupa.luajit21 as lj
        s.t = tables
        t0 = time.time()
        lua = lj.LuaRuntime(encoding=None, unpack_returned_tuples=True, register_eval=False, register_builtins=False)
        fn = lua.execute(LUA.encode())

        def table(v):
            if isinstance(v, str):
                return v.encode()
            if isinstance(v, dict):
                return lua.table_from({k.encode(): table(x) for k, x in v.items()})
            if isinstance(v, (list, tuple)):
                return lua.table_from([table(x) if isinstance(x, (list, tuple, dict, str)) else x for x in v])
            return v
        got = fn(table(tables.pack()), tick)
        s.R, s.states, s.active, s.rounds, s.trans, s.off = got[:6]
        s.offs, s.nss = ([int(x) for x in got[i].split(b",")] for i in (6, 7))
        s.act, s.V, s.valid = array.array("i"), array.array("d"), got[10]
        # a new base in the unit of V; what the cheapest way costs; things to do for one item (with easy); bases for one item, and for the cheapest way
        s.top, s.low, s.todo, s.bases, s.wide = got[11:16]
        s.easier = None                           # the easiest way as another Solved: more money, a lot less to do
        if len(got) > 16:
            x = s.easier = object.__new__(Solved)
            x.__dict__.update(s.__dict__, easier=None, act=array.array("i"), V=array.array("d"))
            x.R, x.trans, a, v, x.top, x.todo, x.bases = got[16:]
            x.act.frombytes(a)
            x.V.frombytes(v)
        s.act.frombytes(got[8])
        s.V.frombytes(got[9])
        s.seconds = time.time() - t0
        if s.easier:
            s.easier.seconds = s.seconds
        del lua


class Best(GD.Policy):
    """Plays a Solved as a route: poe2_guide.simulate, the written steps and the live helper use it like any other."""

    def __init__(p, solved):
        t = solved.t
        GD.Policy.__init__(p, t.goal, t.pool, {}, t.essences, t.cls)
        p.sol, p.t, p.lost, p.log, p.noting = solved, t, 0, None, False
        p.bones = t.bones()

    def label(p):
        return "Item by item (calculated)"

    def key(p):
        return ("solved", id(p.sol))

    def look(p, item):
        """The number of this item in the calculation, or -1."""
        t, s = p.t, p.sol
        at = t.spot(item)
        if at is None:
            return -1
        rarity, L, D, c, a0, a1 = at
        if rarity == "magic":
            return p._at(len(s.offs) - 1, t.sub(0, 0, 1), t.sub(1, 0, 1), a0, a1)
        for d2 in (D, 0) if D else (0,):
            for c2 in range(c, -1, -1):
                f = p._at((L * t.nd + d2) * (t.mc + 1) + c2, *t.subs(L, d2), a0, a1)
                if f >= 0:
                    return f
        return -1

    def _at(p, b, rp, rs, a0, a1):
        s = p.sol
        if s.offs[b] < 0 or a0 not in rp or a1 not in rs:
            return -1
        f = s.offs[b] + rp[a0] * s.nss[b] + rs[a1]
        return f if s.valid[f] else -1

    def value(p, item):
        """What it still costs from here by the calculation (Exalted), or None."""
        if p.goal.met(item["mods"]):
            return 0.0
        f = p.look(item)
        return p.sol.V[f] if f >= 0 else None

    def next_action(p, item):
        got = p._next(item)
        if p.noting:
            p._note(item, got)
        return got

    def _next(p, item):
        if p.goal.met(item["mods"]):
            return "done", None, "goal met"
        if item.get("corrupted"):
            return "stuck", None, "corrupted"
        t = p.t
        if item["rarity"] == "normal":
            return "trans", {"use": "Transmutation", "tier": t.mtiers[p.sol.trans]}, "make it magic"
        if GD.unrevealed(item) is not None:
            return "reveal", {"use": "Reveal", "echoes": p._echoes(item), "choose": p.choose_reveal}, "reveal it at the Well of Souls"
        f = p.look(item)
        if f < 0:
            p.lost += not t.dead(item)
            return "restart", None, "not worth going on"
        step = p.decode(p.sol.act[f], item)
        if step[0] == "flux":
            # the calculation knows of a wanted resistance only that its tier is good enough. Where the real one makes a Flux do nothing but undo the one before:
            # something else. (With two resistances it can change, going back is only one of the two things that can happen. Then it's right to try again.)
            sig, seen = lambda x: tuple(sorted(m[1] for m in x["mods"])), p.__dict__.setdefault("_fluxed", set())
            if all(sig(x) in seen for x in p._after_flux(item, step[1]["target"])):
                step = p._instead(item)
            else:
                seen.add(sig(item))
        elif p.__dict__.get("_fluxed"):
            p._fluxed.clear()
        if step[1] and step[1]["use"] in ("Essence", "PerfectEssence") and GD.crafted_on(item):
            return "restart", None, "an item takes only one essence mod, and one is on"
        return step

    def decode(p, a, item):
        t = p.t
        kind, x, y = KINDS[a // 4096], a % 4096 // 16, a % 16
        side = lambda k: {} if k not in (1, 2) else {"side": SIDES[k - 1]}
        if kind == "restart":
            return "restart", None, "cheaper to start over"
        if kind == "aug":
            return "aug", {"use": "Augmentation", "tier": t.mtiers[x]}, "fill the other side"
        if kind == "mannul":
            return "magic_annul", {"use": "Annulment"}, "remove a mod"
        if kind == "regal":
            return "regal", dict({"use": "Regal", "tier": t.tiers[x]}, **side(y)), "make it rare"
        if kind == "ess":
            nm, _i, (sd, m) = t.magE[x]
            return "essence", {"use": "Essence", "essence": (sd, m), "name": nm}, "make it rare with a stat you want"
        if kind in ("ex", "ex2"):
            act = dict({"use": "Exalted", "tier": t.tiers[x]}, **side(y))
            if kind == "ex2":
                act["two"] = True
            return "exalt" + (f"_{act['side']}" if y else ""), act, "add two mods" if kind == "ex2" else "add a mod"
        if kind == "chaos":
            if y == 3:
                return "whittle", {"use": "Chaos", "tier": t.tiers[x], "low": True}, "swap the lowest mod"
            return "chaos" + (f"_{SIDES[y - 1]}" if y else ""), dict({"use": "Chaos", "tier": t.tiers[x]}, **side(y)), "swap a mod"
        if kind == "annul":
            return "annul" + (f"_{SIDES[y - 1]}" if y else ""), dict({"use": "Annulment"}, **side(y)), "remove a mod"
        if kind == "light":
            return "light", {"use": "Annulment", "light": True}, "take the desecrated mod off"
        if kind == "pess":
            nm, _i, (sd, m) = t.rareE[x]
            return f"pess_{sd}", dict({"use": "PerfectEssence", "essence": (sd, m), "name": nm}, **({"side": sd} if y else {})), "swap a mod for a stat you want"
        if kind == "des":
            bone, fac = p.bones[x]
            if y >= 4:
                return "des", dict({"use": "Desecrate", "bone": bone}, **({"faction": fac} if fac else {})), "desecrate, either side will do"
            sd = SIDES[y // 2]
            act = {"use": "Desecrate", "bone": bone, "side": sd}
            if len(GD.open_sides(item, t.pool)) == 2:
                act["nec"] = True
            if fac:
                act["faction"] = fac
            return f"des_{sd}", act, "desecrate"
        if kind == "frac":
            return "fracture", {"use": "Fracture"}, "lock a mod in place"
        if kind == "flux":
            return "flux", {"use": "Flux", "target": t.W[t.fluxes[x]].family}, "turn a resistance into the one you want"
        if kind == "forge":
            return "forge", {"use": "Reforge", "tier": FORGES[x], "marks": [m[1] for m in item["mods"] if not p.goal.good(m)]}, "mark the unwanted mods and reforge them"
        raise ValueError(a)

    def _after_flux(p, item, target):
        """The items a Flux can make of this one."""
        out = []
        for j, m in enumerate(item["mods"]):
            new = GD.flux_result(p.pool, m, target) if m[0] in GD.flux_sources(target) and m[1] not in item["locked"] else None
            if new is not None:
                x = GD.clone(item)
                x["mods"][j] = tuple(new[:5]) + (m[5],)
                out.append(x)
        return out

    def _instead(p, item):
        """The best of the simple steps, by the values of what they leave: a new base, an Orb of Annulment, the Omen of Light."""
        best = (p.sol.top, ("restart", None, "cheaper to start over"))
        for step, act in (("annul", {"use": "Annulment"}), ("light", {"use": "Annulment", "light": True})):
            cost = [p.t.price(n) if p.t._ok(n) else None for n in p.cost_names(act)]
            gone = [m for m in GD._removable(item, act, p.pool)]
            if None in cost or not gone:
                continue
            vs = []
            for m in gone:
                x = GD.clone(item)
                x["mods"].remove(m)
                v = p.value(x)
                vs.append(p.sol.top if v is None else min(v, p.sol.top))
            best = min(best, (sum(cost) + sum(vs) / len(vs), (step, act, "remove a mod")), key=lambda b: b[0])
        return best[1]

    def _before(p, item):
        """This item as it was before the bone."""
        x = GD.clone(item)
        x["mods"] = [m for m in item["mods"] if m[1] != GD.UNREVEALED]
        x["desmods"] = set()
        return x

    def _echoes(p, item):
        """Is the Omen of Abyssal Echoes worth having on for this reveal?"""
        f = p.look(p._before(item))
        a = p.sol.act[f] if f >= 0 else 0
        return KINDS[a // 4096] == "des" and a % 2 == 1

    def choose_reveal(p, opts, item, last):
        if not opts:
            return None
        cost = []
        for m in opts:
            x = GD.clone(item)
            x["mods"] = [y for y in item["mods"] if y[1] != GD.UNREVEALED] + [m]
            x["desmods"] = {m[1]}
            v = p.value(x)
            cost.append(v if v is not None else float("inf"))
        i = min(range(len(opts)), key=lambda j: cost[j])
        if not last:
            u = GD.unrevealed(item)
            if cost[i] > p._again(p._before(item), u[5], item.get("bone", ("Preserved", ""))):
                return None
        return i

    def _again(p, item, side, bone):
        """What a second set of offers is worth on average."""
        import random
        key = (p.look(item), side, bone)
        memo = p.__dict__.setdefault("_memo", {})
        if key not in memo:
            rng, t = random.Random(5), 0.0
            for _ in range(200):
                o = GD.reveal_options(p.pool, item, side, bone[0], bone[1], rng)
                vs = []
                for m in o:
                    x = GD.clone(item)
                    x["mods"].append(m)
                    x["desmods"] = {m[1]}
                    v = p.value(x)
                    vs.append(v if v is not None else p.sol.top)
                t += min(vs, default=p.sol.top)
            memo[key] = t / 200
        return memo[key]


    # -- in words
    def stage(p, item):
        """The written step an item is at: "buy", "magic", "r0" ... "r5" (a rare with that many of the wanted stats), "done"."""
        if p.goal.met(item["mods"]):
            return "done"
        if item["rarity"] != "rare":
            return "magic" if item["rarity"] == "magic" else "trans"
        return f"r{GD.item_score(p.goal, item)}"

    def _note(p, item, got):
        """Counts what is done where (route() keeps it for the written steps)."""
        step, act, _why = got
        st = p.stage(item)
        if item is not p.__dict__.get("_now"):             # another item: a new base, or another one like yours
            p._now, p._been = item, set()
        if st not in p._been:
            p._been.add(st)
            p.log["in", st] = p.log.get(("in", st), 0) + 1
        names = tuple(dict.fromkeys(p.cost_names(act))) if act else ()
        if step == "restart":
            p.log["bin", st] = p.log.get(("bin", st), 0) + 1
        elif act:
            key = ("use", st, names, act["use"])
            p.log[key] = p.log.get(key, 0) + 1
            for n in p.cost_names(act):                    # a reforge takes a material for every modifier it marks
                p.log["cost", st, n] = p.log.get(("cost", st, n), 0) + 1
        if st[0] == "r" and (step == "restart" or act and act["use"] != "Reveal"):
            key = ("sit", st, p.situation(item), names)
            p.log[key] = p.log.get(key, 0) + 1

    def situation(p, item):
        """What decides the next step of a rare, roughly: (prefixes still missing, suffixes, stats that can be either, how many of the prefixes and suffixes have room,
        is one of them blocked by a line of its own kind)."""
        got, on = p.goal.satisfied(item["mods"]), GD.groups_on(item)
        need, either, blocked = {sd: 0 for sd in SIDES}, 0, False
        for n, ws in p.goal.groups:
            left, more = [w for w in ws if w not in got], n - sum(w in got for w in ws)
            if more <= 0:
                continue
            blocked = blocked or sum(1 for w in left if not (w.groups & on)) < more
            sides = {w.side for w in left}
            if more == len(left):
                for w in left:
                    need[w.side] += 1
            elif len(sides) == 1:
                need[sides.pop()] += more
            else:
                either += more
        cap = GD.holds(item, p.pool)
        room = [min(need[sd], max(0, cap[sd] - sum(m[5] == sd for m in item["mods"]))) for sd in SIDES]
        return (*need.values(), either, *room, blocked)

    @staticmethod
    def _told(sit):
        """A situation in the game's words: what's still needed, and whether there is an open prefix or suffix for it."""
        np, ns, either, rp, rs, blocked = sit
        some = lambda k, what: f"a {what}" if k == 1 else f"{k} {what}es"
        both = lambda x: " and ".join([", ".join(x[:-1]), x[-1]] if len(x) > 1 else x)
        miss = [some(k, w) for k, w in ((np, "prefix"), (ns, "suffix")) if k] + ([f"{'one' if either == 1 else either} more of the 'Any of' stats"] if either else [])
        out = "You still need " + both(miss)
        if np + ns:
            room, all_, kinds = [some(k, w) for k, w in ((rp, "prefix"), (rs, "suffix")) if k], (rp, rs) == (np, ns), [w for k, w in ((np, "prefix"), (ns, "suffix")) if k]
            out += (", and " + ("one is open" if np + ns == 1 else "both are open" if np + ns == 2 else "all of them are open") if all_ else
                    f", but no {' or '.join(kinds)} is open" if not room else f", but only {both(room)} {'is' if rp + rs == 1 else 'are'} open")
        return out + (", and a modifier on it blocks one of your stats" if blocked else "")

    def _use(p, names):
        """What to do with these currencies, as a sentence without its first capital. (): the item isn't worth another orb. FINISHED: it has everything."""
        if names == FINISHED:
            return "it's finished"
        if not names:
            return "throw it away"
        omens, orbs = [n for n in names if n.startswith("Omen")], [n for n in dict.fromkeys(names) if not n.startswith("Omen")]
        if orbs and orbs[0] in [GD.forge_material(p.cls, x) for x in FORGES]:
            out = f"mark every unwanted modifier with {GD.a(orbs[0])} (one for each) and reforge the item"
        else:
            out = "use " + " and ".join(GD.a(n) for n in orbs)
        return out + (f" with the {' and the '.join(omens)} active" if omens else "")

    def words(p, act, item=None):
        """What to do, in a sentence: the live helper says it for the item in your hands."""
        names = p.cost_names(act)
        omens = [n for n in names if n.startswith("Omen")]
        orbs = [n for n in names if not n.startswith("Omen")]
        lead = f"Activate {' and '.join(omens)}, then use " if omens else "Use "
        if act["use"] == "Reveal":
            tell = "Reveal it at the Well of Souls" + (f" with {GD.OMEN['echoes']} active" if act.get("echoes") else "")
            return tell + (". " + p.offers(item) if item is not None and GD.unrevealed(item) is not None else "")
        if act["use"] == "Reforge":
            return f"Mark every unwanted modifier, each with its own {orbs[0]}, then reforge at the Reforging Bench"
        what = lead + GD.a(orbs[0])
        if act["use"] in ("Essence", "PerfectEssence"):
            w = next((w for w in p.goal.wants if act["essence"][1][1] in w.ids), None)
            return what + (f": it gives {GD.plain(w.label)}" if w else "")
        return what

    def offers(p, item):
        """Which of the Well's three options to take, the best one first, and when the Omen of Abyssal Echoes shows three others."""
        u = GD.unrevealed(item)
        x = p._before(item)
        rows = []
        for m in list(p.pool.base[u[5]]) + list(p.pool.des[u[5]]):
            if set(m[4]) & GD.groups_on(x):
                continue
            y = GD.clone(x)
            y["mods"].append(tuple(m[:5]) + (u[5],))
            y["desmods"] = {m[1]}
            v = p.value(y)
            if v is not None:
                w = next((w for w in p.goal.wants if m[1] in w.ids and w.side == u[5]), None)
                rows.append((v, w, m))
        want = {}
        for v, w, _m in rows:
            if w is not None:
                want[w] = min(v, want.get(w, v))
        first = ""
        if p._echoes(item):                              # what's worth keeping of the first three: the rest is rerolled
            again = p._again(x, u[5], item.get("bone", ("Preserved", "")))
            keep = [w for w in sorted(want, key=want.get) if want[w] <= again]
            first = ("Of the first three options take " + ", or else ".join(GD.asks(p.pool, w) for w in keep) + ". If none of them is there, reroll once. Of the new three: " if keep else
                     "Reroll the first three options. Of the new three: ")
        out = ("take" if first else "Take") + " the first of these that is offered: " + ", ".join(GD.asks(p.pool, w) for w in sorted(want, key=want.get)) + "." if want else ""
        out = first + (out or "take what is best." if first else out)
        junk = [(v, m) for v, w, m in rows if w is None]
        if junk:
            by = lambda j: j[0]
            lo, hi = min(junk, key=by)[0], max(junk, key=by)[0]
            if hi > lo * 1.02:
                bad = [m for v, m in junk if v > lo * 1.02]
                fams = {m[0] for m in bad}
                own = [GD.plain(w.label) for w in p.goal.wants if w.side == u[5] and any(set(m[4]) & p.t.grp[p.t.W.index(w)] for m in bad)]
                best = min(junk, key=by)[1]
                out += f" If none of them is there: take {p.pool.text(best)}" + (f", but not a lower tier of {' or '.join(own)}" if own and len(fams) < 6 else "") + "."
            else:
                out += " If none of them is there, it doesn't matter which one you take."
        return out.strip()

    def in_short(p, res):
        """The route in a few words for its card."""
        n = sum(k for k, _w in p.goal.groups)
        dear = [(k[1], x) for k in (p.log or {}) if k[0] == "use" and k[1][0] == "r" for x in k[2] if (p.t.price(x) or 0) >= 0.03 * res.mean_cost() and p.log[k] >= 0.05 * max(1, res.done)]
        first = min((s for s, _x in dear), default="")
        names = sorted({x for s, x in dear}, key=lambda x: -(p.t.price(x) or 0))[:3]
        out = "Works out the cheapest next step for every item. Cheap orbs first, and a base that starts badly gets thrown away."
        if first and int(first[1:]) > 0:
            out += f" The expensive currency ({', '.join(names)}) only comes in once an item has {first[1:]} of your {n} stats."
        return out + " The live helper names each step."

    def written(p, res, base_name, ilvl, start_label=None):
        """The steps in words, by how far the item is. Same form as poe2_guide.guide. start_label: what the magic or rare bases that it starts with already have."""
        log, goal, done = p.log or {}, p.goal, max(1, res.done)
        n = sum(k for k, _w in goal.groups)
        steps = [{"id": "intro", "title": "Read this first", "lines": GD.intro_lines(p, base_name) + ([("basics", f"The cost counts orbs and bases. To choose the way, the app counts your time, too: "
                  f"{1 / WORK:,.0f} orbs used as much as a Divine Orb, and getting a base as much as {TRIP} orbs.")] if p.t.easy else []), "uses": {}}]
        mean, many = res.per_item(GD.BASE), res.pct_bases(.9)
        need_ = f"You need about {mean:,.0f} for one finished item" + (f", and up to {many:,.0f} when you're unlucky." if many != float("inf") and many > mean + 1 else ".")
        need = min(GD.needed_ilvl(goal, p.pool), ilvl)
        low = [x for x in res.uses if res.uses[x] and p.pool.ilvl <= GD.PLAIN_MAX_ILVL and (x.startswith("Gnawed ") or x == GD.forge_material(p.cls, "Forgemark") and p.cls != "Jewels")]
        top = GD.PLAIN_MAX_ILVL if low else None                  # they don't work on items above that level
        level = f"{need} to {top}" if top else f"{need} or higher"
        if start_label and res.uses.get(GD.BASE):
            again = getattr(res, "again", None) or res.start
            first = (again[0] if isinstance(again, list) else again) or {}
            kind, has = first.get("rarity", "magic"), goal.satisfied(first.get("mods", ()))
            need = min(GD.needed_ilvl(goal, p.pool, [w for w in goal.wants if w not in has]), ilvl)               # what it has already needs no item level any more
            level = f"{need} to {top}" if top else f"{need} or higher"
            steps.append({"id": "buy", "title": f"Buy {kind} {base_name} bases that already have {start_label}, item level {level}", "ilvl": need, "ilvl_max": top, "uses": {GD.BASE: res.per_item(GD.BASE)},
                          "short": [("note", need_)], "lines": [("note", f"{need_} Those that go wrong get thrown away."),
                                    ("basics", f"{'Rare is yellow' if kind == 'rare' else 'Magic is blue'}. A failed base can't be wiped in PoE2: put it aside.")]})
        elif res.uses.get(GD.BASE):
            steps.append({"id": "buy", "title": f"Buy white {base_name} bases, item level {level}", "ilvl": need, "ilvl_max": top, "uses": {GD.BASE: res.per_item(GD.BASE)},
                          "short": [("note", need_)], "lines": [("note", f"{need_} Most get thrown away after one or two cheap orbs."),
                                    ("basics", "White is normal rarity. A failed base can't be wiped in PoE2: put it aside. The cost counts every base at what the cheapest sellers ask: many of them can cost more.")] +
                                   ([("note", f"Not above item level {top}: {' and '.join(low)} can't be used there. The cost counts the cheapest bases of any level, so look what these cost.")] if top else [])})
        used = [k for k in log if k[0] == "use"]
        spent = lambda st: {x: log["cost", st, x] / done for x in dict.fromkeys(x for k in used if k[1] == st for x in k[2])}
        if any(k[1] == "trans" for k in used):
            steps.append({"id": "trans", "title": GD.orb("Transmutation", p.t.mtiers[p.sol.trans]) + " on each base", "uses": spent("trans"),
                          "lines": [("want", "These are your stats:")] + [(w.side, GD.asks(p.pool, w)) for w in goal.wants]})
        if log.get(("in", "magic")):
            steps.append({"id": "magic", "title": "The magic (blue) item: keep it or throw it away", "uses": spent("magic"), "lines": p._magic_lines(), "short": p._magic_short()})
        for k in range(0, n):
            st = f"r{k}"
            if not log.get(("in", st)):
                continue
            top = sorted(((sum(log[x] for x in used if x[1] == st and x[2] == names), names) for names in {x[2] for x in used if x[1] == st and x[3] != "Reveal"}), reverse=True)
            mostly = ", then ".join(" + ".join(names) for c, names in top[:2] if c >= 0.2 * sum(x[0] for x in top))
            steps.append({"id": st, "title": f"Rare with {k if k else 'none'} of your {n} stats", "uses": spent(st), "lines": p._rare_lines(st, res), "short": p._rare_short(st, n - k),
                          "plain": (f"With {k} of the {n} stats on it, mostly: {mostly}", "What's best depends on the item: the Craft planner's live helper names the step for yours.") if mostly else
                          (f"With {k} of the {n} stats on it: put it aside", "Starting over with another one is cheaper from there.")})
        return GD.numbered(steps + GD.last_steps(res, ["essence"] if any(k[3] in ("Essence", "PerfectEssence") for k in used) else []))

    def _mostly(p, d):
        """{the currencies of a step: how often} as words: the one thing it is, or the two it can be. An omen for prefixes and the same one for suffixes are one thing to do."""
        sides, ways = lambda n: n.replace("Sinistral", "*").replace("Dextral", "*"), {}
        for names, c in d.items():
            w = ways.setdefault(tuple(sides(n) for n in names), {})
            w[names] = w.get(names, 0) + c
        said = {}
        for key, w in ways.items():
            names = max(w, key=w.get)
            text = p._use(names)
            if len(w) > 1:
                for n in names:
                    if sides(n) != n:
                        kind = n.replace("Omen of ", "").replace("Sinistral ", "").replace("Dextral ", "")
                        text = text.replace(n, f"Omen of Sinistral {kind} (for a prefix) or Dextral {kind} (for a suffix)")
            said[text] = said.get(text, 0) + sum(w.values())
        top, each = sorted(said.items(), key=lambda x: -x[1]), sum(said.values())
        if top[0][0] == "throw it away" and len(top) > 1 and top[0][1] >= 0.6 * each:              # what's worth keeping is worth a word, however seldom it is
            return "usually throw it away (the live helper says when not)"
        if top[0][1] >= 0.9 * each:
            return top[0][0]
        if top[0][1] >= 0.6 * each or len(top) == 1:
            return f"usually {top[0][0]}"
        two = top[1][0]
        return f"{top[0][0]} or {two.removeprefix('use ') if top[0][0].startswith('use ') else two} (the live helper says which)"

    def _magic_short(p):
        """What to do with a blue item, in a few lines: by how many of your stats are on it."""
        ways = p._magic_ways()
        count = lambda xs: {x: xs.count(x) for x in xs}
        lines = []
        one, more = [p._mostly(count(x)) if x else None for x in ([a for a, _b in ways["one"].values()], [a if b is None else b for a, b in ways["one"].values()])]
        if one is None:                                       # a goal that only the Well of Souls gives: no blue item has a stat of it
            pass
        elif one == more:
            lines.append(("next", f"One of your stats: {one}."))
        else:
            lines += [("next", f"Only one of your stats: {one}."), ("next", f"One of your stats and an unwanted modifier: {more}.")]
        if ways["two"]:
            lines.append(("keep", f"Two of your stats: {p._mostly({k: len(v) for k, v in ways['two'].items()})}."))
        none = p._mostly(count(list(ways["none"].values()))) if ways["none"] else "throw it away"
        end = "throw it away" if ways["bad"] else "the live helper says if it's worth another orb"
        lines.append(("miss", f"None of your stats: {none}." if none == end else f"Only an unwanted modifier: {none}. Two of them: {end}."))
        return lines

    def _rare_short(p, st, missing):
        """What to do with a rare this far along, in a line or two: is there an open prefix or suffix for what it still needs?"""
        ok, no = {}, {}
        for k, c in p.log.items():
            if k[0] == "sit" and k[1] == st:
                np, ns, _either, rp, rs, blocked = k[2]
                d = ok if (rp, rs) == (np, ns) and not blocked else no
                d[k[3]] = d.get(k[3], 0) + c
        if not ok and not no:
            return [("miss", "Throw it away.")]
        up = lambda x: x[:1].upper() + x[1:]
        a, b = (p._mostly(d) if d else "" for d in (ok, no))
        if not a or not b or a.removeprefix("usually ") == b.removeprefix("usually "):
            both = max((x for x in (a, b) if x), key=len)                # "usually" when one of the two says so
            lines = [("miss" if both == "throw it away" else "next", up(both) + ".")]
        else:
            open_ = "the prefix or suffix it still needs is open" if missing == 1 else "every prefix and suffix it still needs is open"
            lines = [("miss" if a == "throw it away" else "next", f"If {open_}: {a}."), ("miss" if b == "throw it away" else "next", f"If not: {b}.")]
        if any(k[0] == "use" and k[1] == st and k[3] == "Reveal" and p.log[k] >= 0.1 * p.log.get(("in", st), 1) for k in p.log):
            lines.append(("next", "After a bone: reveal the desecrated modifier at the Well of Souls."))
        return lines

    def _magic_ways(p):
        """What the calculation does with a blue item: {"one": {stat: (alone, with an unwanted modifier beside it)}, "two": {what to do: [pairs of stats]},
        "none": {side: what to do with one unwanted modifier}, "bad": are two unwanted ones thrown away?}"""
        if "_ways" in p.__dict__:
            return p._ways
        t = p.t
        base = lambda mods: dict(GD.new_item(), rarity="magic", mods=mods)
        best = {w: max((p.pool.by_id[i][1] for i in w.ids if i in p.pool.by_id), key=lambda m: m[2], default=None) for w in t.W}
        junk = {sd: next((m for m in sorted(p.pool.base[sd], key=lambda m: -m[3]) if t._want_of(k, m[1]) is None and not t.kind(k, m)[1]), None) for k, sd in enumerate(SIDES)}
        mod = lambda m, sd: tuple(m) + (sd,)

        def ask(mods):
            step, act, _w = p._next(base(mods))
            return FINISHED if step == "done" else tuple(p.cost_names(act)) if act else ()
        one, two = {}, {}
        for w, m in best.items():
            if m is not None:
                o = SIDES[1 - SIDES.index(w.side)]
                one[w] = ask([mod(m, w.side)]), ask([mod(m, w.side), mod(junk[o], o)]) if junk[o] else None
        for a, b in itertools.combinations(one, 2):
            if a.side != b.side:
                two.setdefault(ask([mod(best[a], a.side), mod(best[b], b.side)]), []).append((a, b))
        p._ways = {"one": one, "two": two, "none": {sd: ask([mod(junk[sd], sd)]) for sd in SIDES if junk[sd]},
                   "bad": all(junk.values()) and ask([mod(junk[sd], sd) for sd in SIDES]) == ()}
        return p._ways

    def _magic_lines(p):
        """What to do with a blue item, for every way it can look: exactly what the calculation says."""
        ways, lines, by = p._magic_ways(), [], {}
        for w, (a, b) in ways["one"].items():
            by.setdefault((p._use(a), "" if b is None else p._use(b)), []).append(GD.plain(w.label))
        for (alone, other), ws in sorted(by.items(), key=lambda kv: kv[0][0] == "throw it away"):
            who, that = " or ".join(ws), "One of those" if len(ws) > 1 else "That"
            if alone == other or not other:
                lines.append(("next", f"{who}{', alone or with an unwanted modifier' if other else ''}: {alone}."))
            else:
                lines.append(("next", f"Only {who}: {alone}. {that} plus an unwanted modifier: {other}."))
        both = {p._use(k): v for k, v in ways["two"].items()}
        if both:
            top = sorted(both, key=lambda x: -len(both[x]))
            pairs = lambda x: f"{GD.plain(both[x][0][0].label)} and {GD.plain(both[x][0][1].label)}" + (" (and some other pairs: the live helper says which)" if len(both[x]) > 1 else "")
            lines.append(("keep", f"Two of your stats: {top[0]}." + "".join(f" If they are {pairs(x)}: {x} instead." for x in top[1:3])))
        none = {sd: p._use(x) for sd, x in ways["none"].items()}
        if none:
            if len(set(none.values())) == 1:
                lines.append(("miss", f"Only one modifier, and it isn't one of yours: {next(iter(none.values()))}."))
            else:
                lines += [("miss", f"Only an unwanted {sd}: {x}.") for sd, x in none.items()]
        lines.append(("miss", "Two modifiers, neither of them yours: throw it away." if ways["bad"] else "Two modifiers, neither of them yours: the live helper says if it's worth another orb."))
        return lines

    def _rare_lines(p, st, res):
        """What the calculation does with rares this far along: the situations that come up most, and the step for each."""
        log, lines = p.log, []
        came, binned = log.get(("in", st), 0), log.get(("bin", st), 0)
        lines.append(("when", f"You get about {came / max(1, res.done):,.1f} of these for every finished item." if came >= res.done / 10 else "You rarely get one like this."))
        if came and binned / came >= 0.005:
            lines.append(("miss", f"{'Most' if binned / came > 0.8 else 'About ' + str(max(1, round(100 * binned / came))) + '%'} of them get thrown away: their modifiers are in the way of your other stats, or a new base is cheaper."))
        by, bins = {}, len(lines)
        for k, c in log.items():
            if k[0] == "sit" and k[1] == st:
                d = by.setdefault(k[2], {})
                d[k[3]] = d.get(k[3], 0) + c
        if by and binned and not any(names for d in by.values() for names in d):               # none of them is worth another orb
            lines[-1] = ("miss", "Throw all of these away: their modifiers are in the way of your other stats, or a new base is cheaper.")
            return lines
        tot = sum(sum(d.values()) for d in by.values())
        for sit, d in sorted(by.items(), key=lambda kv: -sum(kv[1].values()))[:6]:
            each = sum(d.values())
            if each < 0.04 * tot and len(by) > 1:
                break
            top = sorted(d.items(), key=lambda x: -x[1])
            said = [p._use(names) for names, _c in top]
            if top[0][1] >= 0.75 * each:
                lines.append(("next" if top[0][0] else "miss", f"{p._told(sit)}: {said[0]}."))
            elif len(top) > 1 and top[1][1] >= 0.25 * each:
                lines.append(("next", f"{p._told(sit)}: {said[0]}, or {said[1]} (the live helper says which)."))
            else:
                lines.append(("next", f"{p._told(sit)}: usually {said[0]} (the live helper says when not)."))
        lines[bins:] = sorted(lines[bins:], key=lambda x: x[0] == "miss")          # what to do first, then what goes in the bin
        if any(k[0] == "use" and k[1] == st and k[3] == "Reveal" for k in log):
            lines.append(("note", "After a bone: reveal the desecrated modifier at the Well of Souls. The live helper says which option to take."))
        return lines


def fits(goal, pool):
    """Can one item have it at all? Two stats of one mod group can't be on it together, and a side holds only so many."""
    known = {**pool.by_id, **pool.des_by_id}
    mods = {w: [known[i][1] for i in w.ids if i in known] for w in goal.wants}
    clash = lambda a, b: a.side == b.side and mods[a] and mods[b] and all(set(x[4]) & set(y[4]) for x in mods[a] for y in mods[b])
    for pick in itertools.product(*[itertools.combinations(ws, n) for n, ws in goal.groups]):
        got = [w for ws in pick for w in ws]
        if all(sum(w.side == sd for w in got) <= pool.slots[sd] for sd in SIDES) and not any(clash(a, b) for a, b in itertools.combinations(got, 2)):
            return True
    return False


def route(goal, pool, cls, price, base_price=0.0, essences=None, crafts=1, allowed=None, progress=None, runs=None, work=900000, seed=3, start=None, own=None, easy=EASY, most=MANY, ease=0.0, **kw):
    """The calculated way played out: a poe2_guide.Result (its policy is a Best), or None: the library is missing, the goal is too big, or nothing can make it.
    base_price None: nobody knows what a white base costs. It then counts as nothing in the cost (the caller says so), but the way is chosen as if one cost a few
    Exalted Orbs: with free bases it would throw thousands away. progress(done, of) may raise to stop. start: a base that isn't white (an item, or several
    that it can be): base_price is what one of those costs, and a craft that goes wrong takes another one. own: the player's item to begin with; when that goes
    wrong it goes on with white bases, or with start. ease: also look for the easiest way that costs at most this much more (1.0: twice as much). It's the answer's .easier, or None."""
    if own and own.get("slots", pool.slots) != pool.slots:
        return None
    if not available() or not fits(goal, pool):
        return None
    try:
        t = Tables(goal, pool, cls, price, base_price if base_price is not None else 5 * (price("Exalted Orb") or 0.003), essences, crafts=crafts, allowed=allowed, easy=easy, most=most, ease=ease,
                   start=[start] if isinstance(start, dict) else start, **kw)
        s = Solved(t, (lambda k, *_r: progress(min(k, 60), 100)) if progress else None)
    except TooBig:
        return None
    if s.R >= R_START * 0.99:
        return None
    def play(s):
        pol = Best(s)
        if own and pol.look(own) < 0 and not goal.met(own["mods"]):
            return None
        pol.log, pol.noting = {}, True
        # a craft with little to do is played more often: 250 plays leave the average 6% to and fro, 1,000 half of that
        res = GD.simulate(pol, runs=runs or int(min(1000, max(250, 300000 / max(1.0, s.todo)))), seed=seed, price=price, base_price=base_price or 0.0, max_actions=100000, max_bases=10 ** 7, work=work, record=False,
                          start=own or start, start_repeat=bool(start) and not own, then_white=bool(own) and not start, then=([start] if isinstance(start, dict) else start) if own and start else None)
        res.again = start
        pol.noting = False                            # the live helper asks it, too: that isn't part of the craft
        for k, c in pol.log.items():                  # for the card: how many different things there are to do
            if k[0] == "use":
                res.steps[k[1]] = [res.steps.get(k[1], [0, 0])[0] + c, 0]
        return res if res.done else None
    res = play(s)
    if res is not None:
        res.easier = play(s.easier) if s.easier else None
    if progress:
        progress(100, 100)
    return res


def effort(res):
    """How much there is to do for one finished item: the orbs, and every base as much as TRIP of them."""
    return (sum(res.uses.values()) + (TRIP - 1) * res.uses.get(GD.BASE, 0)) / res.done


def join(R, res):
    """What poe2_guide.best_routes found with the calculated way in it (res: None leaves out only what takes far too many bases): "cheapest", and "easiest", the one with the
    least to do that costs at most EASE more than that. None: the cheapest is the easiest, too (nothing that costs so little has a third less to do)."""
    out = dict(R)
    ways = [r for r in ([res, getattr(res, "easier", None)] if res is not None else []) + (R.get("all") or []) if r is not None and r.done]
    few = [r for r in ways if r.per_item(GD.BASE) <= 1.25 * FAR]            # 1.25: what a few hundred plays are off by
    every = sorted(few or ways, key=GD.Result.mean_cost)
    if not every:
        return out
    low = every[0]
    easy = min((r for r in every if r.mean_cost() <= 1.1 * (1 + EASE) * low.mean_cost()), key=lambda r: (effort(r), r.mean_cost()))
    out.update(cheapest=low, easiest=easy if easy is not low and effort(easy) <= 0.7 * effort(low) else None, all=every)
    for k in ("safest", "simplest", "same"):
        out.pop(k, None)
    if res is not None:
        out.pop("hard", None)
        out.pop("far", None)
    return out
