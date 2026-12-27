"""What tests/verify_app.py does with the app: rewritten for each change by the "verify" skill. Now: a price check without a Divine rate shows the prices as
listed, each currency on its own; with a rate it converts as before. The listings are made up."""
RING = "Item Class: Rings\nRarity: Rare\nDoom Loop\nTopaz Ring\n--------\nItem Level: 80\n--------\n+99 to maximum Life\n"
MADE_UP = [(60, "chaos"), (50, "chaos"), (65, "chaos"), (2, "divine"), (70, "chaos"), (3, "divine"), (90, "chaos"), (4, "divine"), (900, "exalted")]


class Site:                                                            # the trade site's answers, made up
    def prices(self, query, league, n=10):
        return 40, [{"amount": x, "currency": c} for x, c in MADE_UP]


def steps(v):
    import poe2_trade as TR
    a = v.app
    index = TR.StatIndex(TR.parse_stats({"result": [{"id": "explicit", "entries": [{"id": "explicit.life", "text": "# to maximum Life", "type": "explicit"}]}]}))
    a._market, a._league_now = lambda: (index, Site()), lambda: "Made-up league"
    price = lambda: a.mk_price.cget("text")

    def check_ring():
        v.copy_item(RING)
        v.click("Price clipboard")
        v.wait(lambda: price() not in ("—", "Pricing..."), 15, "the price check ends")
        v.rest(1)
    v.page("Prices")
    check_ring()                                                       # poe.ninja can't be reached here
    v.check(price() == "≈ 67 Chaos", f"no rate: the headline is in Chaos as listed ({price()})")
    v.see("Prices as listed: 1 Divine is unknown until prices load.")
    v.check("3 Divine  ·  3 sellers, cheapest 2" in a.mk_detail.cget("text"), "Divine listings have their own line")
    v.shot("price check without a rate")
    a._price_popup("Doom Loop", price(), a.mk_price.cget("fg"), a.mk_detail.cget("text").split("\n"), 7)      # what F7 shows at the mouse
    v.rest(1)
    v.shot("the same at the mouse", a.mk_pop)
    a.mk_pop.destroy()
    v.page("Home")
    v.rest(6)
    v.shot("home, last price check")
    a._prices_in("Made-up league", {"divine orb": 1.0, "chaos orb": 0.04, "exalted orb": 0.004})      # what a real load hands over
    v.page("Prices")
    check_ring()
    v.check(price() == "2.4 Div – 2.8 Div", f"with a rate it converts as before ({price()})")
    v.shot("price check with made-up rates")
    v.see("1 Divine = 25.0 Chaos")                                     # by itself
    v.not_tested("a price check with real listings from the trade site and poe.ninja down")
