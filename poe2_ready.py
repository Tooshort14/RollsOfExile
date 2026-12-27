"""
The Ready check: what stands in the way of a run, in plain words, each with what helps. No window and no keys here: App.ready_check gathers the
facts, look() turns them into lines. (A player's game ran as administrator, 26 Dec 2026: everything he could see was right, and nothing worked.)
The app can't see whether the game runs as administrator. It says so only when nothing else explains why no item can be read, and with "probably".
"""
from collections import namedtuple

Line = namedtuple("Line", "kind state title detail action")     # state: ok, warn, bad, wait (not known yet). action: "", wizard, admin, dry
READING, ELSEWHERE, STOPPED = "\0reading", "\0elsewhere", "\0stopped"             # what "read" can be besides an item's name and "" (nothing came)
FAILED = "\0failed: "                                           # ... with the error behind it
MARKS = {"ok": "✓", "warn": "!", "bad": "✗", "wait": "·"}


def can_read(f):
    """Is everything there to try and read an item?"""
    return not f["input_error"] and f["game"] is not False and not f["missing"] and f["cells"] > 0


def look(f):
    """[Line] for these facts. input_error: a library is missing. game: is it open (None: can't be told)? missing: names of positions. cells: how many
    cells were or would be tried. taken: has another program Ctrl+Alt+C? busy: the player's own keys that are in the way, in words. keys_known: was the
    game's settings file there? read: None (not tried), "Amulets (Rare)", "" or one of the words above. language: the game's, when the app has no
    words for it. admin: is this app administrator? dry: is the dry run on?"""
    out, read = [], f["read"]
    add = lambda kind, state, title, detail="", action="": out.append(Line(kind, state, title, detail, action))
    if f["input_error"]:
        add("app", "bad", "A part of the app is missing", f["input_error"])
    if f["game"] is not None:
        if f["game"]:
            add("game", "ok", "Game found")
        else:
            add("game", "bad", "Game not found", "Start Path of Exile 2 and go to your character, then check again.")
    if f["missing"]:
        add("positions", "bad", f"Positions missing: {', '.join(f['missing'])}", "The setup wizard sets them one by one.", "wizard")
    elif not f["cells"]:
        add("positions", "bad", "No cells chosen", "Mark the cells that hold your items on the page's grid.")
    else:
        add("positions", "ok", "Positions set")
    if f["busy"]:
        add("keys", "bad", "A key of yours is in the way", f"In the game, {f['busy']}. Copying an item sets it off and closes your stash. Give it another key there (Options > Input).")
    elif f["taken"]:
        add("keys", "warn", "Another program uses Ctrl+Alt+C", "This app copies items with Ctrl+C instead.")
    elif not f["keys_known"]:
        add("keys", "wait", "Your game's keys weren't checked", "The game's settings file wasn't found.")
    else:
        add("keys", "ok", "Copy keys are free")
    name = read if read and not read.startswith("\0") else ""
    if f["language"]:
        add("language", "bad", f"No word list for {f['language']}", "The app's file with your game's words is missing: download the app again. In English it works without.")
    elif name:
        add("language", "ok", "Game language supported")
    else:
        add("language", "wait", "Game language", "Checked as soon as an item is read.")
    if f["language"]:
        add("item", "ok", "Item copied")
    elif name:
        add("item", "ok", f"Item read: {name}")
    elif read == READING:
        add("item", "wait", "Reading an item...", "Nothing is clicked.")
    elif read is None:
        add("item", "wait", "No item read yet", "Solve the points above first, then check again.")
    elif read == STOPPED:
        add("item", "wait", "Stopped", "Check again to read an item.")
    elif read == ELSEWHERE:
        add("item", "bad", "The game wasn't in front", "Check again, and click into the game while it counts down.")
    elif read.startswith(FAILED):
        add("item", "bad", "Item can't be read", read[len(FAILED):])
    elif f["busy"]:
        add("item", "bad", "Item can't be read", "The key above is the likely reason.")
    elif f["admin"]:
        add("item", "bad", "Item can't be read", "Check that there's an item at the position, and that your inventory or stash is open.")
    else:
        there = "the position is right" if f["cells"] == 1 else "the cells that were tried aren't empty, the position is right"
        add("item", "bad", "Item can't be read", f"If {there} and your inventory or stash is open, your game probably runs as administrator, and this app doesn't. "
            "Windows then keeps the app's keys from the game. Starting the game without administrator helps, too.", "admin")
    if f["dry"]:
        add("dry", "warn", "Dry run is on", "Runs won't use any orbs.", "dry")
    else:
        add("dry", "ok", "Dry run is off", "Runs click and use your orbs.")
    return out


def headline(lines):
    """(words, state) for the top."""
    if any(x.title == "Reading an item..." for x in lines):
        return "Checking...", "wait"
    n = sum(x.state in ("bad", "warn") for x in lines)
    if n:
        return f"{n} thing{'s' * (n > 1)} to look at", "bad" if any(x.state == "bad" for x in lines) else "warn"
    if any(x.kind == "item" and x.state == "wait" for x in lines):
        return "Not finished", "wait"
    return "Everything checked is fine", "ok"


def as_text(lines, app, page, admin):
    """For Discord. Nothing about the player or his computer besides what is in the lines."""
    return "\n".join([f"Ready check: {app}, {page}, app as administrator: {'yes' if admin else 'no'}"]
                     + [f"{MARKS[x.state]} {x.title}" + (f" ({x.detail})" if x.detail and x.state != "ok" else "") for x in lines])
