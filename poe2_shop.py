"""Your Merchant's Tab (Ange) listings, read from the trade site: what's been undercut, what isn't selling, what's
gone (probably sold), and a suggested new price. Only reads the trade site; nothing in the game is touched here."""
import datetime
import json
import os
import re
import time
import urllib.error
import urllib.parse

import poe2_trade as TR

ENOUGH = 3                    # different sellers needed before a market price counts (TR.MIN_SELLERS)
LONG = 120                    # seconds: a check that has to wait for the trade site starts no new comparison after that, the next check goes on
clock = time.monotonic
COMPARE = "securable"         # compare with instant-buyout listings (what buyers can actually buy right away)


# ---------------------------------------------------------------------------------------------------------------
# trade site
# ---------------------------------------------------------------------------------------------------------------
def my_query(account):
    """Every listing of one account (Name#1234), offline merchant listings included, newest first."""
    return {"query": {"status": {"option": "any"},
                      "filters": {"trade_filters": {"filters": {"account": {"input": account.strip()}}}}},
            "sort": {"indexed": "desc"}}


def listings(client, query, league, n=100, told=None):
    """(total, raw fetch results) for a trade query: one search, then fetches of 10 ids each. told(read so far, of how many): after each fetch but the last."""
    lg = urllib.parse.quote(league)
    res = client._req(f"{TR.TRADE_API}/search/poe2/{lg}", query)
    ids = (res.get("result") or [])[:n]
    out = []
    for i in range(0, len(ids), 10):
        got = client._req(f"{TR.TRADE_API}/fetch/{','.join(ids[i:i + 10])}?query={res.get('id', '')}&realm=poe2")
        out += [r for r in (got.get("result") or []) if r]
        if told and i + 10 < len(ids):
            told(i + 10, len(ids))
    return res.get("total", len(ids)), out


def clean(desc):
    """'+16 to [Intelligence|Intelligence]' -> '+16 to Intelligence'; '[Physical] Damage' -> 'Physical Damage'."""
    return re.sub(r"\[([^\]|]*)\|?([^\]]*)\]", lambda m: m.group(2) or m.group(1), desc or "").strip()


def _mod_text(m):
    return clean(m.get("description") if isinstance(m, dict) else m)


RARITY = {0: "Normal", 1: "Magic", 2: "Rare", 3: "Unique"}


def row_of(r):
    """A fetched listing as a flat row."""
    it, ls = r.get("item") or {}, r.get("listing") or {}
    price, st = ls.get("price") or {}, ls.get("stash") or {}
    rar = it.get("rarity") or RARITY.get(it.get("frameType"), "")
    name = it.get("name") or ""
    base = it.get("baseType") or it.get("typeLine") or ""
    title = f"{name}, {base}" if name else (it.get("typeLine") or base)
    if it.get("stackSize") and it.get("stackSize") > 1:
        title = f"{it['stackSize']}x {title}"
    return {"id": r.get("id") or it.get("id"), "title": title, "name": name, "base": base, "rarity": rar,
            "ilvl": it.get("ilvl"), "amount": price.get("amount"), "currency": price.get("currency") or "",
            "indexed": ls.get("indexed") or "", "tab": st.get("name") or "", "x": st.get("x"), "y": st.get("y"),
            "w": it.get("w") or 1, "h": it.get("h") or 1, "stack": it.get("stackSize"),
            "mods": [_mod_text(m) for m in (it.get("explicitMods") or [])], "item": it}


def hours_listed(indexed, now=None):
    try:
        t = datetime.datetime.strptime(indexed, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None
    now = now or datetime.datetime.now(datetime.timezone.utc)
    return max(0.0, (now - t).total_seconds() / 3600)


def _stat_filters(item, pct):
    """One 'and' filter per explicit (and fractured/desecrated) mod: the item's own stat id, min = pct% of it."""
    out = []
    for key in ("fracturedMods", "explicitMods", "desecratedMods"):
        for m in item.get(key) or []:
            if not isinstance(m, dict) or not m.get("hash"):
                continue
            sid = m["hash"][5:] if m["hash"].startswith("stat.") else m["hash"]
            f = {"id": sid, "disabled": False}
            v = TR.line_value(_mod_text(m))
            if v is not None and v > 0:
                f["value"] = {"min": int(v * pct / 100) if v >= 1 else round(v * pct / 100, 2)}
            out.append(f)
    return out


def mod_count(item):
    """How many mods it has. The site adds up what several mods give on one line and names them all there; a mod with two lines is named on both."""
    lines = [m for key in ("fracturedMods", "explicitMods", "desecratedMods") for m in item.get(key) or [] if isinstance(m, dict)]
    named = [[(x.get("name"), str(x.get("tier") or "")) for x in m.get("mods") or [] if isinstance(x, dict) and x.get("name")] for m in lines]
    return max(len(set().union(*named)) if named and all(named) else len(lines), 0)


def compare_all(state, todo, ask, step):
    """Compares these listings, one after the other: ask(row) gives what state.markets keeps of it, step(k, n) says before each one where it is. Each is saved at once: one
    can take minutes when the trade site makes the app wait. True when it ended early (the site asked for a break, or LONG is over): the next check starts with the others."""
    start = clock()
    for k, r in enumerate(todo):
        if k and clock() - start >= LONG:
            return True
        step(k + 1, len(todo))
        try:
            state.markets[r["id"]] = ask(r)
        except TR.RateLimited:
            return True
        state.save()
    return False


def compare_queries(row, pct=85):
    """[(label, query)] to find listings like this one, best match first. [] = not compared (currency etc.)."""
    it, rar = row["item"], (row["rarity"] or "").lower()
    base = {"status": {"option": COMPARE}}
    if rar == "unique" and row["name"]:
        plain = dict(base, name=row["name"], type=row["base"], stats=[{"type": "and", "filters": []}])
        stats = _stat_filters(it, pct)
        out = []
        if stats:
            out.append(("rolled like yours", {"query": dict(plain, stats=[{"type": "and", "filters": stats}]),
                                              "sort": {"price": "asc"}}))
        out.append(("any copy", {"query": plain, "sort": {"price": "asc"}}))
        return out
    if rar in ("rare", "magic"):
        stats = _stat_filters(it, pct)
        if not stats:
            return []
        q = dict(base, stats=[{"type": "and", "filters": stats}])
        if row["base"]:
            q["type"] = row["base"]                # the trade site gives magic items' base too
        cls = next((c for c, names in TR.bases().items() if row["base"] in names), "")
        frac = [f for f in stats if f["id"].startswith("fractured.")]          # always has to be there: it's what costs the most
        own = next((int(v) for p in it.get("properties") or [] if str(p.get("name") or "").startswith("Quality") for v in re.findall(r"\d+", str(p.get("values") or ""))[:1]), 0)
        whole = TR.quality_at_most(TR.fractures(TR.by_kind({"query": q}, cls, row["base"]), len(frac)), cls, own)
        if rar == "rare":
            whole = TR.a_base(whole, cls, mod_count(it))
        marks = {"corrupted": it.get("corrupted"), "mirrored": it.get("mirrored") or it.get("duplicated"), "sanctified": it.get("sanctified")}
        whole["query"].setdefault("filters", {}).setdefault("misc_filters", {"filters": {}})["filters"].update({k: {"option": "true" if v else "false"} for k, v in marks.items()})
        q = whole["query"]
        rest, frac = [f for f in stats if f not in frac], frac + [f for f in q["stats"][0]["filters"] if f not in stats]
        must = len([f for f in stats if f not in rest])
        out = [("all its stats", {"query": q, "sort": {"price": "asc"}})]
        for k in range(len(stats) - 1, max(0, len(stats) - 3), -1):
            if k >= 1 and k >= must:
                qq = dict(q, stats=([{"type": "and", "filters": frac}] if frac else []) + ([{"type": "count", "value": {"min": k - must}, "filters": rest}] if k > must else []))
                out.append((f"{k} of its {len(stats)} stats", {"query": qq, "sort": {"price": "asc"}}))
        return out
    return []


def own_amount(price, currency):
    """The amount of a price in this currency, or None for one in another."""
    try:
        return float(price["amount"]) if currency and str(price["currency"]).lower() == currency else None
    except (KeyError, TypeError, ValueError):
        return None


def _like_it(client, query, league, n=10):
    """(total, what the site has of the first n). When it finds "any 5 of these 6" too large, 5 fixed ones are a smaller question: all but the commonest. That finds some of the same listings, never others: the total is then a TR.AtLeast."""
    try:
        return client.entries(query, league, n)
    except TR.TooComplex:
        groups = query["query"].get("stats") or []
        if not any(g.get("type") == "count" for g in groups):
            raise
    fixed = []
    for g in groups:
        if g.get("type") == "count":
            fixed += TR.rarest(g["filters"])[:int(g["value"]["min"])]
        else:
            fixed += g["filters"]
    total, got = client.entries(dict(query, query=dict(query["query"], stats=[{"type": "and", "filters": fixed}])), league, n)
    return TR.AtLeast(total), got


def market(client, row, league, conv, account="", pct=85, odd=None):
    """Cheapest similar items from other sellers: {"label", "total", "min", "low", "n", "fixed"} in Chaos, or None (odd, a list, then has the
    prices nobody can read: others sell one, in a currency without a rate).
    n counts sellers: one price each (their cheapest copy), so one seller with ten copies is one price. fixed: the
    cheapest look price-fixed (TR.looks_price_fixed). Tries the closest match first and widens until there are
    ENOUGH sellers.
    conv None: there is no rate to convert with. Then only listings in the row's own currency are compared, min and low are in that currency, "own" names
    it, and odd has the others.
    TR.TooComplex: the site takes no search from an app without a login that would tell. Nothing is known then, which isn't the same as nobody selling one. And a worse one is only
    looked at when it's sure that there are too few like his: what those cost isn't his price."""
    mine = str(row.get("currency") or "").lower()
    me = (account or "").strip().lower()
    best = None
    for label, q in compare_queries(row, pct):
        try:
            total, got = _like_it(client, TR.one_per_seller(q), league)
        except (TR.TooComplex, urllib.error.HTTPError) as e:
            if getattr(e, "code", 400) != 400:                                     # the site has trouble of its own
                raise
            if best is None:                                                       # this question it refuses: a stat it doesn't know, for one
                raise TR.TooComplex("Query is too complex.") from None
            break
        vals, raw, seen = [], [], set()
        if odd is not None:
            odd.clear()                          # a wider search finds the same sellers again
        for r in got:
            ls = r.get("listing") or {}
            who = ((ls.get("account") or {}).get("name") or "").lower()
            if (me and who == me) or (who and who in seen):
                continue
            seen.add(who)
            raw.append(ls.get("price") or {})
            v = conv(ls.get("price") or {}) if conv else own_amount(ls.get("price"), mine)
            if v is not None:
                vals.append(v)
            elif odd is not None:
                odd.append(ls.get("price"))
        summ = TR.price_summary(vals)
        if summ:
            best = {"label": label, "total": total, "min": summ["min"], "low": summ["low"], "n": summ["n"],
                    "fixed": TR.looks_price_fixed(raw)}
            if conv is None:
                best["own"] = mine
        if (summ["n"] if summ else 0) >= ENOUGH or conv is None and len(raw) >= ENOUGH:
            break
        if isinstance(total, TR.AtLeast) or total > len(got):                  # there are more that it hasn't seen
            if best and best["label"] == label:
                best["part"] = True
            if best is None and not raw:
                raise TR.TooComplex("Query is too complex.")
            break
    return best


# ---------------------------------------------------------------------------------------------------------------
# what to do with each listing
# ---------------------------------------------------------------------------------------------------------------
def nice_amount(a):
    a = float(a)
    return str(int(a)) if a == int(a) else f"{a:g}"


CHEAPER = {"divine": ("chaos", "exalted"), "chaos": ("exalted",)}


def suggest(row, my_chaos, mk, hours, stale_hours=12, drop_pct=10, under_pct=5, tolerance=3, units=None, own=False):
    """(status, reason, new amount or None, its currency). status: ok / undercut / slow / unknown.
    The new price is a whole number, never below half the current one. When that can't be done in the listing's
    currency (1 Divine), it moves to a cheaper one (Chaos, then Exalted) using units = {currency: Chaos each}.
    Listings worth 1 Chaos or less aren't watched. own: there is no rate, my_chaos and mk are in the listing's own currency (market's conv None)."""
    amt, cur = row.get("amount"), row.get("currency") or ""
    if amt is None or not my_chaos:
        return "unknown", "no price on it", None, cur
    amt = float(amt)
    say = (lambda v: f"{v:.3g} {cur}" if v < 100 else f"{v:,.0f} {cur}") if own else fmt_c
    if my_chaos <= 1 and (not own or cur.lower() == "chaos"):
        return "ok", "1 Chaos or less: not watched", None, cur
    target, note = None, ""
    if mk and mk.get("n"):
        ref = mk["min"] if (row["rarity"] or "").lower() == "unique" else mk["low"]
        if ref < my_chaos * (1 - tolerance / 100):
            n = mk["n"]
            if n < ENOUGH:              # one seller isn't a market price: no price drop on that
                note = f"similar ones from {say(ref)}, but only {n} seller{'' if n == 1 else 's'}{' looked at' if mk.get('part') else ''}: not a market price"
            elif mk.get("fixed"):
                note = f"similar ones from {say(ref)}, but the cheapest look price-fixed: check the trade site"
            else:
                target = ref * (1 - under_pct / 100)
                status, reason = "undercut", f"similar ones from {say(ref)}"
    if target is None and hours is not None and hours >= stale_hours:
        target = my_chaos * (1 - drop_pct / 100)
        status, reason = "slow", f"listed {int(hours)} h, not sold"
    if target is None:
        return "ok", note, None, cur
    target = max(target, my_chaos * 0.5)
    # whole numbers, rounded down; another currency only when the listing's own can't get within 10%
    each_own = my_chaos / amt
    options = [(int(amt * target / my_chaos), cur, each_own)]
    for c2 in CHEAPER.get(cur, ()):
        each = (units or {}).get(c2)
        if each:
            options.append((int(target / each), c2, each))
    n0 = options[0][0]
    if n0 >= 1 and n0 * each_own < my_chaos * 0.999 and n0 * each_own >= target * 0.9:
        return status, reason, n0, cur              # close enough in the listing's own currency: keep it
    if own:                                         # no rate to say it in a cheaper currency, and rounded down it would give too much away
        return status, reason + " (no whole price close enough)", None, cur
    best = None
    for n, c2, each in options:
        if n >= 1 and n * each < my_chaos * 0.999 and (best is None or n * each > best[0] * best[2] * 1.001):
            best = (n, c2, each)
    if best:
        return status, reason, best[0], best[1]
    return status, reason + " (can't go lower)", None, cur


def fmt_c(chaos):
    return f"{chaos:,.0f}c" if chaos >= 10 else f"{chaos:.1f}c" if chaos >= 1 else f"{chaos:.2g}c"          # 1 Exalted Orb: 0.03c, not 0


# ---------------------------------------------------------------------------------------------------------------
# memory between checks (what was listed last time, what we already pinged about)
# ---------------------------------------------------------------------------------------------------------------
class ShopState:
    def __init__(self, folder):
        self.path = os.path.join(folder, "shop.json") if folder else None
        self.seen, self.markets, self.pinged, self.account, self.league, self.empty = {}, {}, {}, "", "", 0
        if self.path and os.path.exists(self.path):
            try:
                d = json.load(open(self.path, encoding="utf-8"))
                self.seen, self.markets, self.pinged = d.get("seen", {}), {**d.get("markets", {}), **d.get("markets_own", {}), **d.get("markets_hard", {})}, d.get("pinged", {})
                # numbers saved before 0.17 counted listings, not sellers (no "fixed" key): check those again
                self.markets = {k: v for k, v in self.markets.items()
                                if not isinstance(v, dict) or v.get("mk") is None or "fixed" in v["mk"]}
                self.account, self.league = d.get("account", ""), d.get("league", "")
            except (OSError, ValueError, TypeError, AttributeError):
                pass

    def save(self):
        if not self.path:
            return
        # compared in the listing's own currency (market's conv None): apart, because an older version of the app would read the numbers as Chaos
        # and what the site takes no question about: it would read "nobody sells one"
        hard = {k: v for k, v in self.markets.items() if isinstance(v, dict) and v.get("hard")}
        own = {k: v for k, v in self.markets.items() if isinstance(v, dict) and v.get("own") and k not in hard}
        text = json.dumps({"account": self.account, "league": self.league, "seen": self.seen, "markets": {k: v for k, v in self.markets.items() if k not in own and k not in hard},
                           "markets_own": own, "markets_hard": hard, "pinged": self.pinged})                # first all of it, then the file
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                f.write(text)
        except OSError:
            pass

    def update(self, rows, account="", league=""):
        """Remember this check's listings; returns the ones listed last time that are gone now. A new account or another league
        starts fresh, and one empty answer in a row is not trusted (a glitch would look like everything sold)."""
        acct = (account or "").strip().lower()
        if acct != self.account or league and self.league and league != self.league:
            self.account, self.seen, self.markets, self.pinged, self.empty = acct, {}, {}, {}, 0
        self.league = league or self.league
        if not rows and self.seen and self.empty < 1:
            self.empty += 1
            return []
        self.empty = 0
        now = {r["id"]: {"title": r["title"], "amount": r["amount"], "currency": r["currency"]} for r in rows}
        gone = [dict(v, id=k) for k, v in self.seen.items() if k not in now]
        self.seen = now
        for k in list(self.markets):
            if k not in now:
                self.markets.pop(k, None)
        for k in list(self.pinged):
            if k not in now:
                self.pinged.pop(k, None)
        return gone

    def due(self, rows, n, now_ts, every_s):
        """Up to n listings whose market price is oldest (never checked first)."""
        def age(r):
            m = self.markets.get(r["id"])
            return -1e18 if not m else m.get("ts", 0)
        cands = [r for r in rows if compare_queries(r) and now_ts - (self.markets.get(r["id"]) or {}).get("ts", 0)
                 >= every_s]
        return sorted(cands, key=age)[:n]

    def ping_once(self, lid, status):
        """True the first time a listing gets this status (so each problem pings once)."""
        if self.pinged.get(lid) == status:
            return False
        self.pinged[lid] = status
        return True
