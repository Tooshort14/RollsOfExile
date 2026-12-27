---
name: verify
description: Start the real app on Windows, use what changed like a player, and show the owner the pictures. Use after a change to a page, button, text or number on the screen, before saying it's done, and when the owner says "verify", "show me" or "try it".
---

The owner wants to see the change working in the real app. The game, real currency and his settings are never part of it.

## 1. Write the steps

Read the diff and the changed page's `_build_*` part. Rewrite `tests/verify_steps.py` for this change: one function `steps(v)`
that uses every changed control as a player would, checks that something happened, and takes a picture of each state. What `v`
can do is in `class Verify` in `tests/verify_app.py`:

```python
def steps(v):
    v.page("Settings")                     # its name in the menu
    v.click("Dry run (never click)")       # the text on the screen, or a widget: v.app.something
    v.check(v.app.vars["dry_run"].get(), "the box is on")
    v.shot("dry run on")
    v.not_tested("a real run in the game") # say every part of the change that this can't try
```

Items, prices and builds are made up (`tests/real_items.txt` has item texts, the `tests/window_*.py` files have stand-ins for the
trade site). A page only one edition has: ask `v.m.SAFE`.

## 2. Start it

`tests/verify_app.py` opens the app with an empty settings folder and no internet. The libraries that press keys and move the mouse
are stand-ins, and so is the clipboard. Always start the app through it, never `poe2_roller.py` itself.

**You're on the owner's PC** (Windows): run it for both editions, `full` and `safe`, with a folder for the pictures outside the project:

```bash
python tests/verify_app.py tests/verify_steps.py FOLDER full
```

The window opens on the second monitor. Exit code 3 means it may not open there now (the game runs, or there is no second
monitor). Leave the game alone, tell the owner the reason, and use GitHub.

**You're anywhere else:** GitHub's Windows machines do it.
1. On Linux, try the steps first: `xvfb-run -a -s "-screen 0 1600x1000x24" python tests/verify_app.py ...` (needs tkinter, pillow
   and `requirements.txt`). It finds mistakes in the steps, but it isn't Windows.
2. Commit the change with its steps. Ask the owner for a push to the branch `windows-test`: it's public, and it publishes no
   release. One yes is one push. Never main.
3. After his yes: `git push origin HEAD:windows-test`. The branch only holds tries, so when it has moved on, use
   `--force-with-lease` and say so in the question.
4. The job `verify` of the run "Windows test" has the pictures: as the artifact `verify`, and in its log, between `PICTURE name` and
   `END`, each line after a `|`: joined and base64-decoded they are a JPEG.

## 3. Look and report

Open every picture yourself: cut-off text, wrong numbers, a page that looks empty. Something is wrong: fix it and start again at 1.

Send the owner the pictures that show the change. Then say, in this order: did it work, on which Windows (his PC or GitHub's), and
**what wasn't tested**. That list is in `report.txt`: what the steps named, and what the app tried and was stopped from doing.
A click in the game, a trade search or a price from the internet always belongs on it when the change touches one.

Done when every changed control was used in each edition that has it, every picture was looked at, and the list of untested parts was
given to the owner, also when it's empty.
