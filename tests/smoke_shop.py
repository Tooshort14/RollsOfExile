# My shop (Ange listings) with a fake trade site and stubbed tkinter. Run: python tests/smoke_shop.py
import os, json, tempfile, datetime, time
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import poe2_shop as SH, poe2_trade as TR
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1

NOW = datetime.datetime(2026, 12, 18, 12, 0, tzinfo=datetime.timezone.utc)
def iso(hours_ago):
    return (NOW - datetime.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")

def listing(lid, acct, amount, cur, item, hours_ago=1, x=0, y=0):
    return {"id": lid, "listing": {"indexed": iso(hours_ago), "stash": {"name": "Shop", "x": x, "y": y},
                                   "price": {"type": "~b/o", "amount": amount, "currency": cur},
                                   "account": {"name": acct}}, "item": item}

# real shapes from the trade site (2026-12-17): explicitMods are dicts with markup and a stat hash
RARE = {"name": "Fate Apparatus", "typeLine": "Lead Trap", "baseType": "Lead Trap", "rarity": "Rare", "frameType": 2,
        "ilvl": 55, "w": 2, "h": 2, "explicitMods": [
            {"description": "22% increased [Physical] Damage", "hash": "stat.explicit.stat_1509134228"},
            {"description": "+16 to [Intelligence|Intelligence]", "hash": "stat.explicit.stat_328541901"},
            {"description": "Adds 1 to 25 [Lightning|Lightning] Damage", "hash": "stat.explicit.stat_3336890334"}]}
UNIQUE = {"name": "The Eternal Spark", "typeLine": "Crystal Focus", "baseType": "Crystal Focus", "rarity": "Unique",
          "frameType": 3, "w": 2, "h": 2, "explicitMods": [
              {"description": "55% increased [EnergyShield|Energy Shield]", "hash": "stat.explicit.stat_4015621042"}]}
ORB = {"typeLine": "Chaos Orb", "baseType": "Chaos Orb", "frameType": 5, "stackSize": 20, "w": 1, "h": 1}

check(SH.clean("+16 to [Intelligence|Intelligence]") == "+16 to Intelligence", "markup alias")
check(SH.clean("22% increased [Physical] Damage") == "22% increased Physical Damage", "markup plain")
r = SH.row_of(listing("a", "Me#1", 3, "divine", RARE, x=4, y=6))
check(r["title"] == "Fate Apparatus, Lead Trap" and r["rarity"] == "Rare" and (r["x"], r["y"], r["w"]) == (4, 6, 2), r)
check(r["mods"][1] == "+16 to Intelligence", r["mods"])
check(SH.row_of(listing("o", "Me#1", 1, "divine", ORB))["title"] == "20x Chaos Orb", "stack title")
check(abs(SH.hours_listed(iso(5), NOW) - 5) < 1e-6 and SH.hours_listed("bad") is None, "hours")
q = SH.compare_queries(r)
f = q[0][1]["query"]
check(f["type"] == "Lead Trap" and f["status"]["option"] == "securable", f)
check(f["stats"][0]["filters"][0] == {"id": "explicit.stat_1509134228", "disabled": False, "value": {"min": 18}},
      f["stats"][0]["filters"][0])
check(f["stats"][0]["filters"][2]["value"]["min"] == 11, "two-number mod uses the average")   # (1+25)/2*0.85
# four mods that share lines are four mods, not a clean base with three; corrupted only against corrupted
MERGED = dict(RARE, name="X", typeLine="Vile Robe", baseType="Vile Robe", corrupted=True, explicitMods=[
    {"description": "150% increased Energy Shield", "hash": "stat.explicit.stat_4015621042", "mods": [{"name": "A", "tier": "P1"}, {"name": "B", "tier": "P3"}]},
    {"description": "+200 to maximum Life", "hash": "stat.explicit.stat_3299347043", "mods": [{"name": "C", "tier": "P1"}, {"name": "B", "tier": "P3"}]},
    {"description": "+40% to Fire Resistance", "hash": "stat.explicit.stat_3372524247", "mods": [{"name": "D", "tier": "S1"}]}])
mq_ = lambda it: SH.compare_queries(SH.row_of(listing("m", "Me#1", 3, "divine", it)))[0][1]["query"]
check("empty_affix" not in json.dumps(mq_(MERGED)) and "empty_affix" in json.dumps(mq_(dict(MERGED, explicitMods=MERGED["explicitMods"][2:]))), "four mods on three lines")
mf_ = lambda it: {k: v["option"] for k, v in mq_(it)["filters"]["misc_filters"]["filters"].items() if k != "fractured_item"}
check(mf_(MERGED) == {"corrupted": "true", "mirrored": "false", "sanctified": "false"} and mf_(dict(MERGED, corrupted=False, duplicated=True)) == {"corrupted": "false", "mirrored": "true", "sanctified": "false"}, mf_(MERGED))
check([lbl for lbl, _ in q] == ["all its stats", "2 of its 3 stats", "1 of its 3 stats"], [l for l, _ in q])
u = SH.compare_queries(SH.row_of(listing("u", "Me#1", 1, "divine", UNIQUE)))
check(u[0][0] == "rolled like yours" and u[1][1]["query"]["name"] == "The Eternal Spark", u)
check(SH.compare_queries(SH.row_of(listing("o", "Me#1", 1, "divine", ORB))) == [], "currency not compared")
MAGIC = dict(RARE, name="", typeLine="Serrated Lead Trap of Mastery", rarity="Magic", frameType=1)
check(SH.compare_queries(SH.row_of(listing("g", "Me#1", 1, "exalted", MAGIC)))[0][1]["query"]["type"] == "Lead Trap",
      "magic compared on its base")

# fake trade site: search returns ids, fetch returns listings
class Fake:
    def __init__(self, pages):
        self.pages, self.calls = pages, []
    def _req(self, url, body=None, max_wait=90):
        self.calls.append((url, body))
        if body is not None:
            self.last = self.pages(body)
            return {"id": "qid", "total": len(self.last), "result": [x["id"] for x in self.last]}
        ids = url.split("/fetch/")[1].split("?")[0].split(",")
        return {"result": [x for x in self.last if x["id"] in ids]}
    def entries(self, query, league, n=20): return SH.listings(self, query, league, n)

others = [listing(f"o{i}", f"Other#{i}", p, "chaos", RARE) for i, p in enumerate((40, 45, 50, 60))]
mine = listing("m1", "Me#1234", 80, "chaos", RARE)
def pages(body):
    flt = body["query"].get("filters", {}).get("trade_filters", {}).get("filters", {})
    if "account" in flt:
        return [mine]
    return [mine] + others
fk = Fake(pages)
conv = lambda p: TR.to_chaos(p, 20.0, 10.0, {})
total, got = SH.listings(fk, SH.my_query("Me#1234"), "League", n=100)
check(total == 1 and got[0]["id"] == "m1", "my listings")
mk = SH.market(fk, SH.row_of(mine), "League", conv, "me#1234")
check(mk and mk["n"] == 4 and mk["min"] == 40 and mk["label"] == "all its stats", mk)   # own listing left out
st, why, new, cur = SH.suggest(SH.row_of(mine), 80, mk, 2)
check(st == "undercut" and new == 46 and "similar ones from" in why, (st, why, new))     # low=48.75 -> -5% = 46.3
st, why, new, cur = SH.suggest(SH.row_of(mine), 80, None, 30, stale_hours=12, drop_pct=10)
check(st == "slow" and new == 72, (st, new))
st, why, new, cur = SH.suggest(SH.row_of(mine), 80, {"n": 3, "min": 10, "low": 10}, 1)
check(new == 40, "never below half")
st, why, new, cur = SH.suggest(SH.row_of(listing("d", "Me#1", 1, "divine", RARE)), 20, None, 30)
check(st == "slow" and new is None and "can't go lower" in why, "1 divine, no rates")
units = {"chaos": 1.0, "divine": 20.0, "exalted": 0.1}
st, why, new, cur = SH.suggest(SH.row_of(listing("d", "Me#1", 1, "divine", RARE)), 20, None, 30, units=units)
check((new, cur) == (18, "chaos"), (new, cur))
st, why, new, cur = SH.suggest(SH.row_of(listing("c", "Me#1", 2, "chaos", RARE)), 2, None, 30, units=units)
check((new, cur) == (18, "exalted"), (new, cur))
check(SH.suggest(SH.row_of(mine), 80, {"n": 3, "min": 79, "low": 79}, 1)[0] == "ok", "within tolerance")
check(SH.suggest(SH.row_of(mine), 1.0, {"n": 9, "min": 0, "low": 0}, 99)[0] == "ok", "1 chaos not watched")
# one seller listing four cheap copies is one seller: no undercut on that (owner 2026-12-21)
others[:] = [listing(f"o{i}", "Other#2", p, "chaos", RARE) for i, p in enumerate((40, 45, 50, 60))]
mk1 = SH.market(fk, SH.row_of(mine), "League", conv, "me#1234")
check(mk1 and mk1["n"] == 1 and mk1["min"] == 40, mk1)
check(fk.calls[-2][1]["query"]["filters"]["trade_filters"]["filters"]["collapse"] == {"option": "true"},
      "the shop's market search asks for one listing per seller")
st, why, new, cur = SH.suggest(SH.row_of(mine), 80, mk1, 2)
check(st == "ok" and new is None and "only 1 seller" in why, (st, why, new))
st, why, new, cur = SH.suggest(SH.row_of(mine), 80, {"n": 9, "min": 40, "low": 45, "fixed": True}, 2)
check(st == "ok" and new is None and "price-fixed" in why, (st, why, new))
# no Divine rate (conv None): only listings in my item's own currency are compared, nothing is converted (owner, 27 Dec 2026)
dv = SH.row_of(listing("m9", "Me#1234", 2, "divine", RARE))
def web_of(*ps): return Fake(lambda body: [listing(f"o{i}", f"Other#{i}", p, c, RARE) for i, (p, c) in enumerate(ps)])
odd = []; fk2 = web_of((30, "chaos"), (31, "chaos"), (32, "chaos"), (1.5, "divine")); own = SH.market(fk2, dv, "League", None, "me#1234", odd=odd)
check(own["n"] == 1 and own["min"] == 1.5 and own["own"] == "divine" and len(odd) == 3, (own, odd))
check(sum(1 for _u, b in fk2.calls if b) == 1, "four sellers are enough: no more searches than with a rate")
odd = []; check(SH.market(web_of((30, "chaos"), (31, "chaos")), dv, "League", None, "me#1234", odd=odd) is None and len(odd) == 2, ("each seller counts once, however often the search is widened", odd))
own = {"n": 3, "min": 1.0, "low": 1.0, "fixed": False, "own": "divine"}
check(SH.suggest(dict(dv, amount=10), 10, dict(own, min=5, low=6.6), 1, own=True) == ("undercut", "similar ones from 6.6 divine", 6, "divine"), SH.suggest(dict(dv, amount=10), 10, dict(own, min=5, low=6.6), 1, own=True))
for amt_, mk_, h_ in ((2, None, 13), (3, dict(own, min=2, low=2), 1), (5, dict(own, min=3, low=3), 1), (4, None, 13), (1, None, 13)):       # 1.8, 1.9, 2.85, 3.6, 0.9 are meant
    got = SH.suggest(dict(dv, amount=amt_), amt_, mk_, h_, own=True); check(got[2] is None and "no whole price close enough" in got[1], ("rounded down to whole Divine it would give away half", amt_, got))
check(SH.suggest(dict(dv, amount=1), 1, None, 1, own=True)[:2] == ("ok", ""), "1 Divine isn't 1 Chaos: it is watched")
check(SH.suggest(dict(dv, amount=1, currency="chaos"), 1, None, 99, own=True)[1] == "1 Chaos or less: not watched", "1 Chaos still isn't")
check("0.5 divine" in SH.suggest(dict(dv, amount=1), 1, dict(own, n=1, low=0.5), 1, own=True)[1], "not 0.5c")
# market numbers saved before 0.17 counted listings, not sellers: they're dropped and fetched again
d0 = tempfile.mkdtemp()
json.dump({"account": "Me#1", "seen": {}, "pinged": {}, "markets": {
    "old": {"ts": 1, "mk": {"label": "x", "total": 10, "min": 40, "low": 45, "n": 10}},
    "new": {"ts": 1, "mk": {"label": "x", "total": 10, "min": 40, "low": 45, "n": 10, "fixed": False}},
    "none": {"ts": 1, "mk": None}}}, open(os.path.join(d0, "shop.json"), "w"))
s0 = SH.ShopState(d0)
check(set(s0.markets) == {"new", "none"}, ("old market numbers are dropped", s0.markets))

# memory: gone = sold, new account starts fresh, one empty answer not trusted
d = tempfile.mkdtemp()
s = SH.ShopState(d)
rows = [SH.row_of(mine), SH.row_of(listing("m2", "Me#1234", 5, "divine", UNIQUE))]
check(s.update(rows, "Me#1234") == [], "first check")
check(s.update(rows[:1], "Me#1234")[0]["id"] == "m2", "gone")
check(s.update([], "Me#1234") == [] and s.seen, "one empty answer ignored")
check(s.update([], "Me#1234")[0]["id"] == "m1", "second empty answer counts")
s.update(rows, "Me#1234"); check(s.update(rows, "Other#9") == [], "new account: nothing gone")
# another league: what is listed in the one before isn't sold (until 0.23.0 every item there was "Sold (or taken down)"). A file from before doesn't know the league
d9 = tempfile.mkdtemp(); s9 = SH.ShopState(d9); s9.update(rows, "Me#1234"); check([g["id"] for g in s9.update(rows[:1], "Me#1234", "Standard")] == ["m2"], "from a file without a league: as before")
check(s9.update([dict(rows[0], id="x1")], "Me#1234", "Hardcore") == [] and list(s9.seen) == ["x1"], ("another league", s9.seen)); s9.save(); s9 = SH.ShopState(d9)
check(s9.league == "Hardcore" and s9.update(rows, "Me#1234", "Standard") == [] and [g["id"] for g in s9.update(rows[:1], "Me#1234", "Standard")] == ["m2"], "after a restart, too")
check(s.ping_once("m1", "undercut") and not s.ping_once("m1", "undercut") and s.ping_once("m1", "slow"), "ping once")
s.markets["m1"] = {"ts": 1000}
due = s.due(rows, 5, 2000, 600)
check([r["id"] for r in due] == ["m2", "m1"], "never-checked first")
check(s.due(rows, 5, 1200, 600)[0]["id"] == "m2" and len(s.due(rows, 5, 1200, 600)) == 1, "recently checked skipped")
s.save(); check(SH.ShopState(d).account == "other#9", "saved")

# the page
a = m.App()
a.clog.enabled = False
names = [a.tabs.tab(i, "text") for i in range(a.tabs.index("end"))]
check("My shop" in names and m.NAV_PAGES["My shop"] == "trade", "page listed")
check(any(x[0] == "reprice" for x in a.HK_ACTIONS), "reprice key")
# not in the menu while the site shows a seller's shop only to people who are logged in (the owner, 31 Dec 2026). Everything stays built, with the player's settings
page_ = next(p for p in a.tabs._pages if p["text"] == "My shop"); check(m.CLOSED == ("My shop",) and page_["hidden"], "hidden")
check(not any(x[0] == "reprice" for x in a._hk_actions()), "and no key that leads nowhere"); asked_ = []; a._shop_check = lambda *x, **k: asked_.append(1); a.vars["shop_watch"].set(True); a._shop_busy, a._shop_next_ts = False, 0.0
a._shop_tick(); check(not asked_ and a.vars["shop_watch"].get(), "somebody had it on: the site isn't asked in vain, and his setting stays")
was_, m.CLOSED = m.CLOSED, (); a._shop_tick(); check(asked_ == [1] and (m.SAFE or any(x[0] == "reprice" for x in a._hk_actions())), "open again: as before"); m.CLOSED = was_; del a._shop_check; a.vars["shop_watch"].set(False)
a.shop_state = SH.ShopState(None)
a.book.cpd, a.book.epc = 20.0, 10.0
a.vars["prices_when"].set(str(time.time())); a.vars["chaos_per_div"].set("20"); a.vars["ex_per_chaos"].set("10")          # prices were loaded
a.vars["shop_alert_sold"].set(True); a.vars["shop_alert_under"].set(True); a.vars["shop_alert_slow"].set(True)
sent = []
m.AL.send = lambda *x, **k: sent.append(x)
r1, r2 = SH.row_of(mine), SH.row_of(listing("m2", "Me#1234", 5, "divine", UNIQUE, hours_ago=0.5))
a.shop_state.markets["m1"] = {"ts": 1, "mk": mk}
a._shop_show([r1, r2], [{"id": "z", "title": "Old Ring", "amount": 2, "currency": "divine"}], 2, "League", False)
byid = {r["id"]: r for r in a.shop_rows}
check(byid["m1"]["status"] == "undercut" and byid["m1"]["new"] == 46, byid["m1"])
check(len(sent) == 1 and "Sold" in sent[0][2] and "Undercut" in sent[0][2], sent)
r3 = dict(r2, id="m3", indexed=datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
a._shop_rows_from([r3]); got = a.shop_rows[0]; check(got["status"] == "unknown" and "next checks" in got["reason"], ("not compared yet: the site allows only so many questions, and that isn't OK", got["status"], got["reason"]))
a.shop_state.markets["m3"] = {"ts": 1, "mk": None}; a._shop_rows_from([r3]); got = a.shop_rows[0]
check(got["status"] == "ok" and got["reason"] == "nobody else sells one like it", ("compared, and there is nothing to compare with", got["status"], got["reason"])); a.shop_state.markets["m3"] = {"ts": 1, "mk": None, "odd": 8}; a._shop_rows_from([r3]); got = a.shop_rows[0]
check(got["status"] == "unknown" and got["reason"] == "8 others sell one, but at no price that can be read", ("listed in an orb without a rate isn't nobody", got["status"], got["reason"])); a.shop_state.markets.pop("m3")
check([SH.fmt_c(x) for x in (12.4, 1.25, 0.4, 0.0299, 0.0004)] == ["12c", "1.2c", "0.4c", "0.03c", "0.0004c"], ("1 Exalted Orb isn't 0 Chaos", [SH.fmt_c(x) for x in (12.4, 1.25, 0.4, 0.0299, 0.0004)]))
a._shop_rows_from([dict(r3, amount=1, currency="exalted")]); check(a.shop_rows[0]["status"] == "ok" and "not watched" in a.shop_rows[0]["reason"], a.shop_rows[0]["reason"]); a._shop_rows_from([r1, r2])
a._shop_show([r1, r2], [], 2, "League", False)
check(len(sent) == 1, "same problem doesn't ping twice")
# the page without a rate
import time as _t
a.vars["prices_when"].set(""); a.vars["price_times"].set("{}"); a.vars["orb_prices"].set(""); [a.vars[k].set(m.DEFAULTS[k]) for k in m.RATES]; a.book.cpd = a.book.epc = None
fresh = lambda **k: dict(r3, id="m7", rarity="Rare", **k); see = lambda entry, **k: (a.shop_state.markets.__setitem__("m7", entry), a._shop_rows_from([fresh(**k)]), a.shop_rows[0])[2]
got = see({"ts": 1, "mk": dict(mk, fixed=False)}, amount=2, currency="divine")
check(got["status"] == "unknown" and "next checks" in got["reason"] and got["new"] is None and got["mk"] is None, ("numbers in Chaos from before aren't compared with 2 Divine", got))
got = see({"ts": 1, "mk": None, "odd": 4, "own": "divine"}, amount=2, currency="divine")
check((got["status"], got["reason"], got["new"]) == ("unknown", "4 ask another currency", None), got)
got = see({"ts": 1, "mk": {"label": "x", "total": 5, "min": 3.0, "low": 3.0, "n": 1, "fixed": False, "own": "divine"}, "odd": 4, "own": "divine"}, amount=2, currency="divine")
check(got["status"] == "unknown" and "4 ask another currency" in got["reason"], ("cheapest in Divine, but four ask in something else: not OK", got))
row_ = a.sh_tree.insert.call_args_list[-1][1]["values"]; check(row_[2] == "3 Divine · 1 seller", row_)
got = see({"ts": 1, "mk": {"label": "x", "total": 5, "min": 5.0, "low": 6.6, "n": 3, "fixed": False, "own": "divine"}, "odd": 1, "own": "divine"}, amount=10, currency="divine")
check(got["status"] == "undercut" and got["new"] is None and got["reason"].endswith("; 1 asks another currency"), ("three are cheaper, but the comparison isn't complete: no new price", got))
got = see({"ts": 1, "mk": {"label": "x", "total": 5, "min": 5.0, "low": 6.6, "n": 3, "fixed": False, "own": "divine"}, "odd": 0, "own": "divine"}, amount=10, currency="divine")
check((got["status"], got["new"], got["new_cur"]) == ("undercut", 6, "divine"), got)
old_ = dict(indexed="2026-12-01T00:00:00Z")
got = see({"ts": 1, "mk": None, "odd": 4, "own": "divine"}, amount=10, currency="divine", **old_); check(got["status"] == "slow" and got["new"] is None and got["reason"].endswith(" h, 4 ask another currency"), ("listed for long: said, but no new price", got))
got = see({"ts": 1, "mk": None, "odd": 0, "own": "divine"}, amount=10, currency="divine", **old_); check(got["status"] == "slow" and got["new"] == 9, ("nobody else sells one: 10% less needs no rate", got))
got = see({"ts": 1, "mk": None, "odd": 0}, amount=10, currency="divine", **old_); check(got["status"] == "slow" and got["new"] is None and got["reason"].endswith("not compared yet"), ("not compared: no new price", got))
a.shop_state.markets.clear(); a._shop_rows_from([fresh(amount=5, currency="divine"), dict(fresh(amount=100, currency="exalted"), id="m8")])
check([c[1]["iid"] for c in a.sh_tree.insert.call_args_list[-2:]] == ["m7", "m8"], "100 Exalted doesn't stand above 5 Divine as if it were more")
a.vars["chaos_per_div"].set("25"); a.vars["price_times"].set(json.dumps({"chaos_per_div": 1})); a._shop_show([fresh(amount=2, currency="divine")], [], 1, "League", False)
note_ = a.sh_note.config.call_args_list[-1][1]["text"]; check("1 Divine is unknown" not in note_ and "Not all rates are known" in note_, ("he typed 1 Divine himself", note_)); a.vars["chaos_per_div"].set(m.DEFAULTS["chaos_per_div"]); a.vars["price_times"].set("{}")
cq_ = SH.compare_queries; SH.compare_queries = lambda r, pct=85: []; a.shop_state.markets.clear(); a._shop_rows_from([fresh(amount=10, currency="divine", **old_)]); SH.compare_queries = cq_
check(a.shop_rows[0]["new"] is None and "not compared yet" not in a.shop_rows[0]["reason"], ("a stack of orbs is never compared: no promise", a.shop_rows[0]))
# compared by an older version while there was no rate: at 11.9 Chaos for a Divine. It doesn't count once a rate loads
a.shop_state.markets["m7"] = {"ts": 1, "mk": {"label": "x", "total": 5, "min": 23.8, "low": 23.8, "n": 3, "fixed": False}}; a._shop_look()
a.vars["prices_when"].set(str(time.time())); a.vars["chaos_per_div"].set("25"); a._shop_rows_from([fresh(amount=2, currency="divine")])
check(a.shop_rows[0]["status"] == "unknown", ("three others ask 2 Divine, too: nobody undercuts", a.shop_rows[0])); a.vars["prices_when"].set(""); a.vars["chaos_per_div"].set(m.DEFAULTS["chaos_per_div"])
# an older version reads "markets" as Chaos: what was compared in another currency is saved apart
d5 = tempfile.mkdtemp(); s5 = SH.ShopState(d5); s5.account = "me#1234"
s5.markets = {"a": {"ts": 1, "mk": dict(own), "odd": 0, "own": "divine"}, "b": {"ts": 1, "mk": None, "odd": 0, "own": None}}; s5.save()
file_ = json.load(open(os.path.join(d5, "shop.json"))); check(list(file_["markets"]) == ["b"] and SH.ShopState(d5).markets == s5.markets, file_)
for bad in (None, [1]):
    json.dump(dict(file_, markets_own=bad), open(os.path.join(d5, "shop.json"), "w")); SH.ShopState(d5)                         # a damaged file doesn't stop the app
s5.save(); s5.seen = {"x": object()}
try: s5.save()
except TypeError: pass
check("b" in json.load(open(os.path.join(d5, "shop.json")))["markets"], "a save that fails halfway leaves the file as it was")
e_ = {"ts": 1, "mk": None}; a.shop_state.markets["m5"] = e_; a._shop_look(); check(a.shop_state.markets["m5"]["own"] == "?" and "own" not in e_, "a check may be saving that entry right now: it isn't changed under its hands")
# rates load while the page shows suggestions made without them: they go at once, not at the next check
got = see({"ts": 1, "mk": {"label": "x", "total": 5, "min": 5.0, "low": 6.6, "n": 3, "fixed": False, "own": "divine"}, "odd": 0, "own": "divine"}, amount=10, currency="divine"); check(got["new"] == 6, got)
a.vars["prices_when"].set(str(time.time())); a._shop_look(); check(a.shop_rows[0]["new"] is None and "next checks" in a.shop_rows[0]["reason"] and "Prices are loaded" in a.sh_note.config.call_args_list[-1][1]["text"], a.shop_rows[0]); a.vars["prices_when"].set("")
a.shop_state.markets.clear(); a._shop_show([fresh(amount=2, currency="divine")], [], 1, "League", False)
note_ = a.sh_note.config.call_args_list[-1][1]["text"]; check("1 Divine is unknown" in note_ and "Refresh prices" in note_, note_)
seen_ = []; keep_ = SH.market, SH.listings; SH.market = lambda c, r, lg, conv, acct, odd=None: seen_.append(conv); SH.listings = lambda *x, **k: (1, [mine])
a._market, a._league_now = lambda: (None, None), lambda: "League"; a.vars["shop_account"].set("Me#1234"); a._shop_busy = False; a._shop_check(manual=True)
_e = _t.time() + 10
while not seen_ and _t.time() < _e: _t.sleep(.02)
check(seen_ == [None], ("the check itself asks without a rate", seen_)); SH.market, SH.listings = keep_; _t.sleep(.1)
check((a.shop_state.markets.get("m1") or {}).get("own") == "chaos", a.shop_state.markets)
# ---- the trade site only takes small searches from an app that isn't logged in (a player, 30 Dec 2026: "Shop check failed: Query is too complex") ----
import io as _io3, random as _rnd, urllib.error
class Strict:
    """The trade site for somebody who isn't logged in: refuses what costs more than `room`, finds what a search asks for, the cheapest first."""
    def __init__(s, mine, stock, room=50): s.mine, s.stock, s.room, s.asked, s.no = mine, sorted(stock, key=lambda e: e["listing"]["price"]["amount"]), room, [], 0
    def __call__(s, req, timeout=0):
        web = type("Web", (_io3.BytesIO,), {"headers": {}})
        if req.data:
            q = json.loads(req.data); s.asked.append(q); own = q["query"].get("filters", {}).get("trade_filters", {}).get("filters", {}).get("account")
            if TR.cost(q) > s.room: s.no += 1; raise urllib.error.HTTPError(req.full_url, 400, "no", {}, _io3.BytesIO(b'{"error":{"code":2,"message":"Query is too complex. Please reduce the amount of filters used."}}'))
            s.found = s.mine if own else [e for e in s.stock if TR.fits(e["item"], q) and q["query"].get("name") in (None, e["item"].get("name"))]
            return web(json.dumps({"id": "Q", "total": len(s.found), "result": [e["id"] for e in s.found][:100]}).encode())
        s.asked.append("fetch"); ids = req.full_url.split("/fetch/")[1].split("?")[0].split(","); return web(json.dumps({"result": [e for e in s.found if e["id"] in ids]}).encode())
def strict_(mine, stock, room=50):
    s = Strict(mine, stock, room); return s, TR.TradeClient("1", opener=s, sleep=lambda x: None, clock=iter(range(0, 10 ** 7, 40)).__next__)
MODS6 = [("3299347043", "+95 to maximum Life"), ("3372524247", "+36% to [Resistances|Fire Resistance]"), ("4220027924", "+33% to [Resistances|Cold Resistance]"), ("1671376347", "+40% to [Resistances|Lightning Resistance]"),
         ("2891184298", "18% increased Cast Speed"), ("3917489142", "15% increased [ItemRarity|Rarity] of Items found")]
def ring_(lid, who, price, which=range(6), base="Gold Ring", cur="chaos", **more):
    return listing(lid, who, price, cur, dict({"name": "Doom Loop", "baseType": base, "typeLine": base, "rarity": "Rare", "ilvl": 80, "properties": [{"name": "Ring", "values": []}],
                   "explicitMods": [{"description": MODS6[i][1], "hash": "stat.explicit.stat_" + MODS6[i][0], "mods": [{"name": f"m{i}", "tier": "S1"}]} for i in which]}, **more))
six = ring_("mine6", "Me#1234", 900); big_ = SH.compare_queries(SH.row_of(six))
check(TR.cost(big_[0][1]) > TR.ROOM and TR.cost(SH.my_query("Me#1234")) <= TR.ROOM, ("a rare with six stats is a large question, his own listings are a small one", TR.cost(big_[0][1])))
ask_ = lambda one, r=six, odd=None: SH.market(one, SH.row_of(r), "League", conv, "me#1234", odd=odd)
# others sell exactly the same: found with a smaller search, and what doesn't fit isn't counted
cheap6 = [ring_(f"c{i}", f"C#{i}", 1 + i % 7, sorted(_rnd.Random(i).sample(range(6), 3))) for i in range(500)]
s6, one6 = strict_([six], [six] + cheap6 + [ring_(f"s{i}", f"S#{i}", 500 + 10 * i) for i in range(5)] + [ring_("cor", "X#1", 2, corrupted=True)]); mk6 = ask_(one6)
check(mk6 and mk6["n"] >= 3 and mk6["min"] == 500 and mk6["label"] == "all its stats" and s6.no <= 2, (mk6, s6.no))
n6 = len(s6.asked); one6.brake.known.clear(); ask_(one6); check(s6.no <= 2 and len(s6.asked) - n6 <= 6, ("the limit is known by now, and one item takes no more requests than before", len(s6.asked) - n6))
s6, one6 = strict_([six], [six] + cheap6 + [ring_(f"s{i}", f"S#{i}", 500 + 10 * i) for i in range(5)] + [ring_("cor", "X#1", 2, corrupted=True)], 100); mk6 = ask_(one6)
check(mk6["n"] == 5 and mk6["min"] == 500 and s6.no == 1 and len(s6.asked) == 3, ("the site takes 100: refused once, and then the whole answer", mk6, len(s6.asked)))
# nobody sells the same: then with one stat less, the commonest of them, and it says so
s6, one6 = strict_([six], [six] + cheap6 + [ring_(f"f{i}", f"F#{i}", 300 + i, range(1, 6)) for i in range(5)]); mk6 = ask_(one6)
check(mk6 and mk6["n"] >= 3 and mk6["min"] == 300 and mk6["label"] == "5 of its 6 stats" and s6.no <= 2 and all(TR.cost(q) <= 50 for q in s6.asked[2:] if q != "fetch"), (mk6, len(s6.asked)))
check(len(s6.asked) <= 13, ("not a flood of requests", len(s6.asked)))
# nobody sells anything like it, and it's sure: as before
s6, one6 = strict_([six], [six], 500); check(ask_(one6) is None, "nobody else sells one like it")
def says_(one, r=six):
    try: return ask_(one, r)
    except TR.TooComplex: return "unknown"
# (found by the check before 0.31.1) five fixed ones of six found nobody: others may sell five other ones of them. That isn't "nobody"
for more_ in ([], [ring_(f"r{i}", f"R#{i}", 300 + i, range(5)) for i in range(8)]):
    s6, one6 = strict_([six], [six] + more_); got = says_(one6); check(got == "unknown" or got["min"] == 300, ("nobody knows", got))
# the first twenty have one like his and more come later: no worse ones are looked at then, and one seller gives no price
three_ = ring_("mine3", "Me#1234", 900, (0, 1, 2, 4)); near_ = [ring_(f"w{i}", f"W#{i}", 1 + i, (1, 2, 4)) for i in range(19)] + [ring_("n1", "N#1", 15.5, (0, 1, 2, 4))] + [ring_(f"g{i}", f"G#{i}", 880 + i, (0, 1, 2, 4)) for i in range(25)] + [ring_(f"x{i}", f"X#{i}", 40 + i, (1, 2, 4)) for i in range(40)]
s6, one6 = strict_([three_], near_); got = says_(one6, three_); check(got == "unknown" or got["label"] == "all its stats", ("part of a list says nothing about the rest of it", got))
if got != "unknown": check(SH.suggest(SH.row_of(three_), 900, got, 1)[2] is None or got["n"] >= 3, got)
# the ten cheapest copies of a unique are all from one seller, or all his
two_st = dict(UNIQUE, properties=[], explicitMods=UNIQUE["explicitMods"] + [{"description": "+16 to Intelligence", "hash": "stat.explicit.stat_328541901"}]); poor_ = dict(two_st, explicitMods=[{"description": "20% increased Energy Shield", "hash": "stat.explicit.stat_4015621042"}])
for who_ in ("One#1", "Me#1234"):
    su, oneu = strict_([], [listing(f"c{i}", who_, 85, "chaos", two_st) for i in range(12)] + [listing(f"p{i}", f"P#{i}", 50, "chaos", poor_) for i in range(9)] + [listing(f"d{i}", f"D#{i}", 90, "chaos", two_st) for i in range(5)], room=45)
    got = says_(oneu, listing("mu", "Me#1234", 100, "chaos", two_st)); check(got == "unknown" or got["min"] == 85 and got["n"] == 1, (who_, "a badly rolled copy isn't one like his", got))
    if got != "unknown": check(got.get("part") and "only 1 seller looked at" in SH.suggest(SH.row_of(listing("mu", "Me#1234", 100, "chaos", two_st)), 100, got, 1)[1], got)
# what the smaller question left out is looked at on the item, also when the site has to check another part of the group itself (how many modifiers are open, a stat from the Well)
base3 = ring_("mineb", "Me#1234", 900, (0, 1, 4)); junk3 = [ring_(f"j{i}", f"J#{i}", 5 + i % 3, (1, 4)) for i in range(40)]
s6, one6 = strict_([base3], junk3 + [ring_(f"k{i}", f"K#{i}", 390 + i, (0, 1, 4)) for i in range(5)]); got = says_(one6, base3); check(got == "unknown" or got["min"] >= 390, ("one without the Life isn't like his", got))
# the same one may be further down than it can look: that isn't "nobody", and a cheaper, worse one isn't its price
four_ = ring_("mine4", "Me#1234", 900, (0, 1, 2, 4)); worse = [ring_(f"w{i}", f"W#{i}", 1 + i // 9, (1, 2, 4)) for i in range(400)]
s6, one6 = strict_([four_], worse + [ring_(f"q{i}", f"Q#{i}", 1 + i // 9, (0, 1, 2, 4), base="Linen Belt", properties=[{"name": "Belt", "values": []}]) for i in range(200)] + [ring_("late", "L#1", 700, (0, 1, 2, 4))])
try: got = ask_(one6, four_)
except TR.TooComplex: got = "unknown"
check(got == "unknown", ("three of its stats for 1 Chaos say nothing about one with four when nobody knows what those cost", got))
# a site that takes everything (logged in, or no limit any more): as before
s6, one6 = strict_([six], [six] + [ring_(f"s{i}", f"S#{i}", 500 + 10 * i) for i in range(5)], 500); mk6 = ask_(one6); check(mk6["n"] == 5 and len(s6.asked) == 2, (mk6, len(s6.asked)))
check(TR.cost(TR.one_per_seller(SH.compare_queries(SH.row_of(listing("u", "Me#1", 1, "divine", dict(UNIQUE, explicitMods=UNIQUE["explicitMods"] * 2))))[0][1])) == 55, "what the site said for a unique with two stats (30 Dec 2026)")
uni = dict(UNIQUE, properties=[]); su, oneu = strict_([], [listing(f"u{i}", f"U#{i}", 5 + i, "chaos", uni) for i in range(5)]); mku = SH.market(oneu, SH.row_of(listing("mu", "Me#1234", 9, "chaos", uni)), "League", conv, "me#1234"); check(mku["n"] == 5 and mku["min"] == 5, mku)

# the whole check: one listing that can't be compared doesn't stop the others
a._conv_known, keep_c = (lambda: conv), a._conv_known; plain_ = ring_("easy", "Me#1234", 80, (0,))
def whole(mine, stock, room=50):
    s_, one_ = strict_(mine, stock, room); a._market = lambda: (None, one_); a.shop_state.markets.clear(); a._shop_busy = False; a.q.queue.clear() if hasattr(a.q, "queue") else None
    a._shop_check(manual=True); end_, got_ = _t.time() + 20, []
    while _t.time() < end_:
        try: x_ = a.q.get(timeout=.1)
        except Exception: continue
        if str(x_[0]).startswith("shop_"): got_.append(x_)
        if x_[0] in ("shop_result", "shop_error"): break
    return s_, got_
s7, msgs = whole([six, plain_], cheap6 + [ring_(f"s{i}", f"S#{i}", 500 + 10 * i) for i in range(5)] + [ring_(f"e{i}", f"E#{i}", 60 + i, (0,)) for i in range(5)])
check(msgs[-1][0] == "shop_result", ("Shop check failed", msgs[-1])); check((a.shop_state.markets["mine6"]["mk"] or {}).get("min") == 500 and (a.shop_state.markets["easy"]["mk"] or {}).get("n", 0) >= 3, a.shop_state.markets)
s7, msgs = whole([six, plain_], [ring_(f"e{i}", f"E#{i}", 60 + i, (0,)) for i in range(5)], room=25)              # his own listings are all it takes
check(msgs[-1][0] == "shop_result" and all(a.shop_state.markets[k].get("hard") and a.shop_state.markets[k]["mk"] is None for k in ("mine6", "easy")), (msgs[-1][:1], a.shop_state.markets))
a._shop_rows_from([SH.row_of(x) for x in (six, plain_)]); got = {r["id"]: r for r in a.shop_rows}
check(all(r["status"] in ("unknown", "slow") and r["new"] is None and "not compared" in r["reason"] and "nobody" not in r["reason"] for r in got.values()), [(r["status"], r["reason"], r["new"]) for r in got.values()])
# another refusal of one item doesn't stop the others, either; and an older version of the app doesn't read "unknown" as "nobody"
class Odd(Strict):
    code = 400
    def __call__(s, req, timeout=0):
        if req.data and "stat_2891184298" in req.data.decode(): raise urllib.error.HTTPError(req.full_url, s.code, "no", {}, _io3.BytesIO(b'{"error":{"code":2,"message":"Unknown stat provided"}}'))
        return super().__call__(req, timeout)
keep_s, Strict = Strict, Odd; s7, msgs = whole([six, plain_], [ring_(f"e{i}", f"E#{i}", 60 + i, (0,)) for i in range(5)])
check(msgs[-1][0] == "shop_result" and a.shop_state.markets["mine6"].get("hard") and (a.shop_state.markets["easy"]["mk"] or {}).get("n", 0) >= 3, (msgs[-1], a.shop_state.markets))
Odd.code = 503; s7, msgs = whole([six, plain_], []); check(msgs[-1][0] == "shop_error" and "mine6" not in a.shop_state.markets, ("the site is down: that says nothing about the item", msgs[-1])); Strict = keep_s
# the site shows a seller's shop only to people who are logged in (a player, 31 Dec 2026, on 0.31.1; tried without a login: refused for every name, however small the search is)
class Shut(Strict):
    def __call__(s, req, timeout=0):
        if req.data and '"account"' in req.data.decode(): s.asked.append("shop"); raise urllib.error.HTTPError(req.full_url, 400, "no", {}, _io3.BytesIO(b'{"error":{"code":2,"message":"Query is too complex. Please reduce the amount of filters used.\\nLogging in will increase this limit."}}'))
        return super().__call__(req, timeout)
Strict = Shut; s8, msgs = whole([six, plain_], []); Strict = keep_s
check(msgs == [("shop_shut",)] and s8.asked == ["shop"] and not a.shop_state.markets, ("asked once, and it says what it is: neither \"too complex\" nor an empty shop", msgs, s8.asked))
a._shop_busy, opened_ = True, []; a.vars["shop_account"].set("Me#1234"); a._shop_shut(); said_ = a.sh_note.config.call_args_list[-1][1]["text"]
check(not a._shop_busy and all(x in said_ for x in ("logged in", "never logs in", "alerts")) and "too complex" not in said_ and "failed" not in said_, said_)
a._open_url = lambda u, *x: opened_.append(u); a._shop_open(); check(len(opened_) == 1 and "/trade2/search/poe2/" in opened_[0] and "Me%231234" in opened_[0], opened_)
a._market = lambda: (None, strict_([six, plain_], [])[1]); a._shop_busy = False; s9, msgs = whole([six, plain_], []); check(msgs[-1][0] == "shop_result", ("the site lets the app look again: it works again by itself", msgs[-1]))
dh = tempfile.mkdtemp(); sh_ = SH.ShopState(dh); sh_.markets = {"a": {"ts": 1, "mk": None, "odd": 0, "own": None, "hard": True}, "b": {"ts": 1, "mk": None, "odd": 0, "own": None}, "c": {"ts": 1, "mk": None, "odd": 0, "own": "divine", "hard": True}}; sh_.save()
file_ = json.load(open(os.path.join(dh, "shop.json"))); check(list(file_["markets"]) == ["b"] and not file_["markets_own"] and SH.ShopState(dh).markets == sh_.markets, file_)
a.shop_state.markets["old7"] = {"ts": 1, "mk": None, "odd": 2, "own": None}; a._shop_rows_from([dict(SH.row_of(plain_), id="old7", indexed="2026-12-01T10:00:00Z")]); got = a.shop_rows[0]
check(got["status"] == "slow" and got["new"] is None and "can't be read" in got["reason"], ("listed for long, and the others ask something nobody can read: no lower price", got["reason"], got["new"]))
a._conv_known = keep_c
# screen position of the item: middle of its cells in the calibrated stash grid
for k, v in (("stash_x1", 100), ("stash_y1", 200), ("stash_x2", 650), ("stash_y2", 750)):
    a.vars[k].set(v)
a.vars["shop_layout"].set("Normal")
check(a._shop_cell({"x": 0, "y": 0, "w": 2, "h": 2}) == (125, 225), a._shop_cell({"x": 0, "y": 0, "w": 2, "h": 2}))
check(a._shop_cell({"x": None, "y": 0}) is None, "no position")
# ---- a busy trade site: the list shows at once, the comparisons come one by one (a player: "checking your shop" for 15 minutes, 29 Dec 2026) ----
class Busy:
    """The trade site with a clock that jumps. Other pages of the app asked `before` times, one each `every` seconds."""
    def __init__(self, n, sellers, before, every):
        self.t, self.n, self.sellers, self.asked, self.brake = 1e5, n, sellers, 0, TR.Brake()
        for i in range(before)[::-1]:
            self.brake.sent(self.t - 1 - i * every)
        self.client = TR.TradeClient("x", opener=self.open, sleep=self.sleep, clock=lambda: self.t, brake=self.brake)
    def sleep(self, s): self.t += s
    def open(self, req, timeout=0):
        self.t += .4; self.asked += 1
        if "/search/" in req.full_url:
            mine = b"account" in req.data
            got = {"id": "q", "total": 9, "result": [f"{'m' if mine else 'o'}{i}" for i in range(self.n if mine else self.sellers)]}
        else:
            got = {"result": [listing(i, "Me#1234" if i[0] == "m" else i, 50, "chaos", dict(RARE, name=f"Item {i}")) for i in req.full_url.split("/fetch/")[1].split("?")[0].split(",")]}
        r = _io.BytesIO(json.dumps(got).encode()); r.headers = {}
        return r
import io as _io
def busy_check(n, sellers, before, every, folder=None, keep=None, manual=True):
    site, said, saved = Busy(n, sellers, before, every), [], []
    a.shop_state = keep or SH.ShopState(folder); a._shop_busy = False; a._market = lambda: (None, site.client); a._conv_known = lambda: (lambda p: float(p["amount"]))
    class Now(_th.Thread):
        def start(self): self.run()
    old, m.threading.Thread, oldclock, SH.clock, t0 = m.threading.Thread, Now, SH.clock, (lambda: site.t), site.t
    put, a.q.put = a.q.put, lambda msg: (said.append((site.t - t0, msg)), saved.append(len(json.load(open(folder + "/shop.json"))["markets"]) if folder and os.path.exists(folder + "/shop.json") else None))
    try: a._shop_check(manual=manual)
    finally: m.threading.Thread, SH.clock, a.q.put = old, oldclock, put
    return site, said, saved
import threading as _th
keepers = a._conv_known, a._market
d7 = tempfile.mkdtemp(); site, said, saved = busy_check(20, 1, 26, 35, d7)
kinds = [x[1][0] for x in said]; at = {k: next(t for t, x in said if x[0] == k) for k in kinds}
check(at["shop_list"] < 10, ("the list is there after seconds, not after all the comparing", at))
check(at["shop_result"] < 420, ("and the check ends after minutes, not after twenty", at))
steps = [x[1][1:] for x in said if x[1][0] == "shop_step"]; done = len(a.shop_state.markets)
check(steps and steps[0] == (1, 8) and 1 <= done < 8 and len(steps) == done, ("one line for each it compares", steps, done))
nth = [n for (t, x), n in zip(said, saved) if x[0] == "shop_step"]; check(nth == list(range(len(nth))), ("each one is saved at once", nth)); check(len(SH.ShopState(d7).markets) == done, "and still there after a restart")
# the next check goes on with the others, and never starves: at least one more each time
for _ in range(3):
    was = len(a.shop_state.markets); busy_check(20, 1, 26, 35, d7, a.shop_state); check(len(a.shop_state.markets) > was, ("the next check goes on where this one stopped", was, len(a.shop_state.markets)))
site, said, _s = busy_check(20, 5, 0, 0); check(len(a.shop_state.markets) == 8 and said[-1][0] < 90, ("with room at the trade site: all eight, as before", len(a.shop_state.markets), said[-1][0]))
check(busy_check(5, 5, 0, 0)[0].asked <= 12, "no more requests than before")
site, said, _s = busy_check(60, 5, 26, 35); reads = [x[1:] for t, x in said if x[0] == "shop_read"]; check(reads[:2] == [(10, 60), (20, 60)], ("a long list says how far it is", reads))
# what the page says meanwhile
a.shop_state = SH.ShopState(None); long_ = dict(fresh(amount=50, currency="chaos"), id="p9", indexed="2026-12-01T10:00:00Z")
a._shop_list([long_], [], 1, "League", {"p9"}); got = a.shop_rows[0]; check(got["status"] == "unknown" and got["new"] is None and got["reason"] == "gets compared now", ("no lower price before it's compared: the reprice key would type it", got["status"], got["new"]))
a._shop_show([long_], [], 1, "League", True); check(a.shop_rows[0]["status"] == "slow" and a.shop_rows[0]["new"] == 45, "the check is over: the rule for what doesn't sell, as before")
rows_ = [dict(fresh(amount=50, currency="chaos"), id=f"p{i}") for i in range(3)]; a._shop_busy = True; a.shop_state = SH.ShopState(None); told = []
AL_, m.AL.send = m.AL.send, lambda *x, **k: told.append(x[2]); [a.vars[k].set(True) for k in ("shop_alert_sold", "shop_alert_under", "shop_alert_slow")]
note = lambda: a.sh_note.config.call_args_list[-1][1]["text"]
a._shop_list(rows_, [{"id": "z", "title": "Old Ring", "amount": 2, "currency": "divine"}], 3, "League", {"p0", "p1"})
check(a._shop_busy and len(a.shop_rows) == 3 and "3 listed in League" in note(), ("the list shows while it still compares", note()))
check([r["reason"] for r in a.shop_rows] == ["gets compared now", "gets compared now", "comes at one of the next checks"], [r["reason"] for r in a.shop_rows])
check(len(told) == 1 and "Old Ring" in told[0], ("sold is told at once", told))
a._shop_step(2, 8); check("Comparing 2 of 8" in note() and "wait" in note(), note())
a.shop_state.markets["p0"] = {"ts": 1, "mk": {"label": "x", "total": 5, "min": 30.0, "low": 30.0, "n": 3, "fixed": False}, "odd": 0, "own": None}
a._shop_step(3, 8); check(next(r for r in a.shop_rows if r["id"] == "p0")["status"] == "undercut" and len(told) == 1, "a comparison shows as soon as it's there; its alert comes at the end")
a._shop_show(rows_, [], 3, "League", True); check(not a._shop_busy and "2 not compared yet" in note() and "Check now" in note(), note()); check(len(told) == 2 and "Undercut" in told[1] and "Old Ring" not in told[1], told)
check(all(r["reason"] == "comes at one of the next checks" for r in a.shop_rows if r["id"] != "p0"), "nothing is still being compared")
a._shop_show([dict(r, indexed="2026-12-01T10:00:00Z") for r in rows_], [], 3, "League", True); check("2 not compared yet" in note(), ("one that is listed for long counts, too", note()))
a.vars["shop_watch"].set(True); a._shop_show(rows_, [], 3, "League", True); check("next checks" in note() and "Check now" not in note(), note()); a.vars["shop_watch"].set(False)
m.AL.send = AL_; a._conv_known, a._market = keepers
print(f"{ok} checks passed")
