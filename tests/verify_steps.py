"""What tests/verify_app.py does with the app: rewritten for each change by the "verify" skill. Now: Net worth and My shop without a Divine rate say
"unknown" instead of converting, and convert as before once there is a rate. Items, sellers and rates are made up."""
import datetime

UNIQUES = {"Mageblood": [(2, "divine")] * 6, "Headhunter": [(60, "chaos")] * 5, "Lost Belt": [(60, "chaos"), (4, "divine"), (4, "divine")]}
# my listing: (name, amount, currency, hours ago) and what the others ask
SHOP = [("Doom Ring", 2, "divine", 1, [(30, "chaos"), (31, "chaos"), (32, "chaos")]), ("Fate Ring", 10, "divine", 1, [(6, "divine"), (6, "divine"), (7, "divine")]),
        ("Old Ring", 10, "divine", 40, []), ("Slow Ring", 10, "divine", 40, [(90, "chaos")] * 3), ("Good Ring", 50, "chaos", 1, [(55, "chaos")] * 4)]


def item(name):
    return {"name": name, "typeLine": "Topaz Ring", "baseType": "Topaz Ring", "rarity": "Rare", "frameType": 2, "w": 1, "h": 1,
            "explicitMods": [{"description": "+99 to maximum Life", "hash": "stat.explicit.stat_3299347043"}]}


class Site:                                                            # the trade site's answers, made up
    def patient(self, *a, **k):
        return self

    def prices(self, query, league, n=10):
        got = UNIQUES.get(query["query"].get("name"), [])
        return len(got), [{"amount": x, "currency": c} for x, c in got]


def steps(v):
    import poe2_shop as SH
    import poe2_trade as TR
    a, old_list = v.app, SH.listings
    index = TR.StatIndex({"entries": [{"id": "explicit.life", "text": "# to maximum Life", "type": "explicit"}]})
    a._market, a._league_now = lambda: (index, Site()), lambda: "Made-up league"
    now = datetime.datetime.now(datetime.timezone.utc)
    ago = lambda h: (now - datetime.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    one = lambda i, who, x, c, name, h: {"id": i, "listing": {"indexed": ago(h), "stash": {"name": "Shop", "x": 0, "y": 0}, "price": {"type": "~b/o", "amount": x, "currency": c},
                                                               "account": {"name": who}}, "item": item(name)}
    mine = [one(f"m{i}", "Me#1234", x, c, name, h) for i, (name, x, c, h, _o) in enumerate(SHOP)]
    rows = lambda: {a.sh_tree.set(i)[a.sh_tree["columns"][0]].split(",")[0]: a.sh_tree.item(i, "values") for i in a.sh_tree.get_children()}
    ask = [0]

    def listings(client, query, league, n=100, told=None):
        if n == 100:
            ask[0] = 0
            return len(mine), mine
        return len(ask[1:]), ask[1:]
    real = SH.market
    SH.listings = listings

    def market(client, row, *x, **k):
        i = int(row["id"][1:])
        ask[1:] = [one(f"o{j}", f"Other#{j}", p, c, "Other Ring", 1) for j, (p, c) in enumerate(SHOP[i][4])]
        client.entries = lambda query, league, n=20: (len(ask[1:]), ask[1:])
        return real(client, row, *x, **k)
    SH.market = market
    a.vars["shop_account"].set("Me#1234")
    [a.vars[k].set(False) for k in ("shop_alert_sold", "shop_alert_under", "shop_alert_slow")]

    # not in the menu while the site shows a seller's shop only to people who are logged in (31 Dec 2026). It has to work when it comes back
    page = next(p for p in a.tabs._pages if p["text"] == "My shop")
    v.check(page["hidden"] and not page["row"].winfo_ismapped(), "My shop isn't in the menu")
    page["hidden"] = False

    def shop():
        v.page("My shop")
        a.shop_state.markets.clear()
        a._shop_check(manual=True)
        v.wait(lambda: not a._shop_busy, 15, "the shop check ends")
        v.rest(1)
        return [a.sh_tree.item(i, "values") for i in a.sh_tree.get_children()]
    got = shop()
    find = lambda name: next(r for r in got if name in str(r[0]))
    v.check("3 ask another currency" in find("Doom Ring")[4] and not find("Doom Ring")[5], f"2 Divine against Chaos: {find('Doom Ring')[4]}")
    v.check(find("Fate Ring")[5] == "6 divine", f"Divine against Divine: {find('Fate Ring')[4]}, new price {find('Fate Ring')[5]}")
    v.check(find("Old Ring")[5] == "9 divine", "listed for long, nobody else sells one: 10% less")
    v.check(not find("Slow Ring")[5], f"listed for long, others in Chaos: {find('Slow Ring')[4]}")
    v.check(find("Good Ring")[4].startswith(a.SHOP_WORDS["ok"]), "Chaos against Chaos is compared")
    v.see("1 Divine is unknown: only listings in the same currency are compared")
    v.shot("my shop without a rate")

    def worth():
        a._nw_price_uniques()
        v.wait(lambda: a.nw_running is None, 15, "the uniques are priced")
        v.rest(1)
    if not v.m.SAFE:
        v.page("Net worth")
        a.nw_items = [{"text": f"Item Class: Belts\nRarity: Unique\n{n}\nUtility Belt\n"} for n in UNIQUES]
        worth()
        v.check(a.nw_uniques == {"Mageblood": 2.0, "Headhunter": None, "Lost Belt": None}, f"Net worth: {a.nw_uniques}")
        v.see("2 uniques without a price: their value is unknown")
        v.see("then press Price uniques again")
        v.shot("net worth without a rate")
    a._prices_in("Made-up league", {"divine orb": 1.0, "chaos orb": 0.04, "exalted orb": 0.004})      # what a real load hands over
    v.rest(1)
    if not v.m.SAFE:
        a.nw_items = [{"text": f"Item Class: Belts\nRarity: Unique\n{n}\nUtility Belt\n"} for n in UNIQUES]
        worth()
        v.check(a.nw_uniques.get("Headhunter") == 2.4, "with a rate 60 Chaos is 2.4 Divine")
        v.shot("net worth with a made-up rate")
    got = shop()
    v.check("another currency" not in str(got) and find("Doom Ring")[5], f"with a rate My shop compares: {find('Doom Ring')[4]}, new price {find('Doom Ring')[5]}")
    v.shot("my shop with a made-up rate")
    SH.listings, SH.market = old_list, real
    v.not_tested("a real shop and real listings, and Reprice in game")
