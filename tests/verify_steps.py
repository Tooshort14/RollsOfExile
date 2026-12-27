"""What tests/verify_app.py does with the app: rewritten for each change by the "verify" skill. Now: 1 Divine is "unknown" on Home and Prices until prices load."""


def steps(v):
    a = v.app
    home = lambda: [a.home_hero.itemcget(i, "text") for i in a.home_hero.find_all() if a.home_hero.type(i) == "text"]
    v.page("Home")
    v.check("unknown" in home() and not any("397" in t for t in home()), "Home: 1 Divine is unknown")
    v.shot("home, nothing loaded")
    v.page("Prices")
    v.see("1 Divine = unknown until prices load")
    v.shot("prices, nothing loaded")
    v.click("Refresh prices")                                          # no internet here: it stays unknown
    v.rest(2)
    v.see("1 Divine = unknown until prices load")
    v.shot("prices, refresh without internet")
    v.page("Home")
    a._prices_in("Made-up league", {"divine orb": 1.0, "chaos orb": 0.04, "exalted orb": 0.004})      # what a real load hands over
    v.wait(lambda: "250 Ex" in home(), 8, "Home shows the loaded rate by itself")
    v.shot("home, made-up prices loaded")
    v.page("Prices")
    a._mk_fill()
    v.see("1 Divine = 25.0 Chaos  ·  1 Chaos = 10.0 Exalted")
    v.shot("prices, made-up prices loaded")
    v.not_tested("loading today's real prices from poe.ninja")
