"""
Market brain for Rolls of Exile: what is a copied item worth?

- Exchange items (currency, omens, essences, runes...): poe.ninja, instantly (poe2_prices.PriceBook).
- Uniques: the trade site, by name: the floor price of any copy, and the price of copies that roll at least
  as well as yours (how much your rolls are worth).
- Rares and magic items: a fair-value range from similar listings. All of the item's stats at 85% of their
  rolls first; when too few such items are listed, one stat at a time may be missing (a trade "count" group),
  so the answer always says how close the compared items are.

Every function takes the trade client and converter, so tests run without the network. Converter None: there is no
rate to convert with. Then nothing is added up across currencies: "listed" has the prices as the sellers wrote them.
"""
import copy

import poe2_affixes as AX
import poe2_trade as TR

ENOUGH = 4            # sellers needed before an estimate is trusted (TradeClient.prices gives one price per seller)

MAIN = ("chaos", "divine", "exalted")        # what people really trade in: a listing for a Transmutation Orb says little


def _chaos_values(prices, conv):
    return [conv(p) for p in prices]


def by_currency(prices):
    """The listed prices as they are, each currency on its own: [{"currency", "n", "min", "low", "median"}], the one
    with the most sellers first, but anything else after Chaos, Divine and Exalted. low: the average of its 5 cheapest."""
    groups = {}
    for p in prices:
        try:
            amount, cur = float(p["amount"]), str(p["currency"] or "").lower()
        except (KeyError, TypeError, ValueError):
            continue
        if cur:
            groups.setdefault(cur, []).append(amount)
    out = [dict(s, currency=c) for c, s in ((c, TR.price_summary(v)) for c, v in groups.items()) if s]
    return sorted(out, key=lambda g: (g["currency"] not in MAIN, -g["n"]))


def _one_currency(prices, listed):
    """The amounts, cheapest first, when all are in one currency. Else none: they can't be compared."""
    if len(listed) != 1:
        return []
    return sorted(v for v in _chaos_values((p for p in prices if (p or {}).get("currency")), lambda p: TR.to_chaos(dict(p, currency="chaos"), 0, 0, {}))
                  if v is not None and v >= 0)


def _stats_of(query):
    """All stat filters of a built query: the 'and' group's filters plus each count group as one."""
    groups = query["query"]["stats"]
    singles = list(groups[0]["filters"]) if groups else []
    others = groups[1:] if len(groups) > 1 else []
    return singles, others


def relaxed(query, need):
    """The query with its stats turned into one count group: any `need` of them must match. A fractured stat always has to be there: it is what costs the most (the owner, 27 Dec 2026)."""
    q = copy.deepcopy(query)
    singles, others = _stats_of(q)
    frac = [f for f in singles if f["id"].startswith("fractured.")]
    counts = [f for f in singles if f["id"].startswith("pseudo.pseudo_number_of_")]          # how many fractures, how many open slots: no stats of the item, they always hold
    twice = [g for g in others if all(f["id"].startswith("fractured.") for f in g.get("filters") or [{"id": ""}])]        # one the site lists twice (Spirit): any one of the two, but one it has to be
    others = [g for g in others if g not in twice]
    singles, need = [f for f in singles if f not in frac and f not in counts], max(0, need - len(frac) - len(twice))
    frac += counts
    filters = [dict(f) for f in singles]
    for g in others:                       # a stat the site has twice with the same words: an item has one of the two, so it counts once
        filters += [dict(f) for f in g.get("filters") or []]
    q["query"]["stats"] = ([{"type": "and", "filters": frac}] if frac else []) + twice + ([{"type": "count", "value": {"min": need}, "filters": filters}] if need or not (frac or twice) else [])
    return q


def estimate_rare(text, index, client, league, conv, pct=85):
    """Fair value of a rare/magic item. Returns {"need", "of", "total", "summary", "used", "skipped",
    "query", "confidence", "fixed"} or {"error": ...}. summary["n"] counts sellers. confidence: good / fair / rough,
    or few (under TR.MIN_SELLERS sellers: not a market price yet). fixed: the cheapest look price-fixed.
    conv None: no summary, but "listed" (by_currency)."""
    q, used, skipped = TR.build_query(text, index, pct)
    n = len(used)
    if not n:
        return {"error": "none of its stats are on the trade site", "skipped": skipped}
    tries = [(n, q)] + [(k, relaxed(q, k)) for k in range(n - 1, max(0, n - 3), -1) if k >= 1]
    best = None
    for k, qq in tries:
        total, prices = client.prices(qq, league)
        listed = by_currency(prices) if conv is None else None
        vals = _chaos_values(prices, conv) if conv else _one_currency(prices, listed)
        summ = TR.price_summary(vals) if conv else None
        sellers = sum(g["n"] for g in listed) if conv is None else summ["n"] if summ else 0
        best = {"need": k, "of": n, "total": total, "summary": summ, "used": used, "skipped": skipped,
                "query": qq, "values": sorted(v for v in vals if v is not None), "fixed": TR.looks_price_fixed(prices)}
        if conv is None:
            best["listed"] = listed
        if sellers >= ENOUGH:
            break
    miss = best["of"] - best["need"]
    many = sellers >= ENOUGH
    best["confidence"] = ("good" if not miss and many else "fair" if miss <= 1 and many else "rough")
    if 0 < (max((g["n"] for g in listed), default=0) if conv is None else sellers) < TR.MIN_SELLERS:
        best["confidence"] = "few"
    return best


def unique_value(text, index, client, league, conv, pct=90, like=True):
    """A unique's price: floor (any copy) and like yours (its stats at pct% of your rolls). like=False: only the floor, for half the requests.
    conv None: no floor and like, but "floor_listed" and "like_listed" (by_currency)."""
    info = AX.parse_item(text)
    q, used, skipped = TR.build_query(text, index, pct)
    plain = copy.deepcopy(q)
    plain["query"]["stats"] = [{"type": "and", "filters": []}]
    t1, p1 = client.prices(plain, league)
    l1 = by_currency(p1) if conv is None else None
    v1 = _chaos_values(p1, conv) if conv else _one_currency(p1, l1)
    floor = TR.price_summary(v1) if conv else None
    out = {"name": info.get("name", ""), "floor": floor, "floor_total": t1, "like": None, "like_total": 0,
           "used": used, "query": q, "plain": plain, "values": sorted(v for v in v1 if v is not None),
           "fixed": TR.looks_price_fixed(p1)}
    if conv is None:
        out["floor_listed"], out["like_listed"] = l1, []
    if used and like:
        t2, p2 = client.prices(q, league)
        l2 = by_currency(p2) if conv is None else None
        v2 = _chaos_values(p2, conv) if conv else _one_currency(p2, l2)
        out["like"], out["like_total"] = TR.price_summary(v2) if conv else None, t2
        if conv is None:
            out["like_listed"] = l2
        if out["like"] or l2:
            out["values"] = sorted(v for v in v2 if v is not None)
        out["fixed"] = out["fixed"] or TR.looks_price_fixed(p2)      # the headline comes from this page
    others = info.get("other") or []
    rq = [AX.roll_quality(b["lines"]) for b in others]
    rq = [r for r in rq if r is not None]
    out["roll"] = sum(rq) / len(rq) if rq else None
    return out


def price_any(text, index, client, league, conv, book=None):
    """Price whatever was copied. Returns a dict with "kind": exchange / unique / rare / none."""
    if book is not None:
        p = book.price_text(text)
        if p:
            nm, each, n, tot = p
            return {"kind": "exchange", "name": nm, "each_div": each, "stack": n, "total_div": tot}
    info = AX.parse_item(text)
    rar = (info.get("rarity") or "").lower()
    if rar == "unique":
        out = unique_value(text, index, client, league, conv)
        out["kind"] = "unique"
        return out
    if rar in ("rare", "magic"):
        out = estimate_rare(text, index, client, league, conv)
        out["kind"] = "rare"
        return out
    return {"kind": "none", "name": info.get("name") or "", "rarity": rar}


# ---- profit finder ----
def profit_rows(candidates, simulate, price_base, price_finished):
    """Rank crafts by profit. candidates: [{"label", ...}]; simulate(c) -> {"cost": chaos per finished item}
    or None; price_base(c) / price_finished(c) -> chaos or None. Returns rows sorted by profit, best first."""
    rows = []
    for c in candidates:
        try:
            sim = simulate(c)
            if not sim:
                continue
            base, sell = price_base(c), price_finished(c)
        except TR.RateLimited:
            raise
        except Exception as e:
            rows.append({"label": c.get("label", "?"), "error": str(e)})
            continue
        if sell is None or sim.get("cost") is None:
            continue
        cost = sim["cost"] + (base or 0) * sim.get("bases", 1)
        rows.append({"label": c.get("label", "?"), "cost": round(cost, 1), "sell": round(sell, 1),
                     "profit": round(sell - cost, 1), "margin": (sell - cost) / cost if cost else None,
                     "cand": c})
    rows.sort(key=lambda r: -(r.get("profit") if r.get("profit") is not None else -1e18))
    return rows
