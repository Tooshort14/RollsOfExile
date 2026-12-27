"""What tests/verify_app.py does with the app: rewritten for each change by the "verify" skill. These are the ones for no change in particular: every page once."""


def steps(v):
    for page in [p["text"] for p in v.app.tabs._pages if not p.get("hidden")]:
        v.page(page)
        v.shot(page)
    if not v.m.SAFE:                       # and one box, to see that a press does something
        was = bool(v.app.vars["dry_run"].get())
        v.click("Dry run (never click)")
        v.check(bool(v.app.vars["dry_run"].get()) != was, "the Dry run box changed")
        v.shot("dry run changed")
    v.not_tested("clicking in the game, prices and trade searches")
