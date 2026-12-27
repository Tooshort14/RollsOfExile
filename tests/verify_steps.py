"""What tests/verify_app.py does with the app: rewritten for each change by the "verify" skill. These are the ones for no change in particular: every page once."""


def steps(v):
    for page in [p["text"] for p in v.app.tabs._pages if not p.get("hidden")]:
        v.page(page)
        v.shot(page)
    v.not_tested("clicking in the game, prices and trade searches")
