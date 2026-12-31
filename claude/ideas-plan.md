# The 23 ideas: how they get built

Started 31 Dec 2026. The ideas and their numbers: claude/build-notes.md. Everything is an estimate by Path of Building's engine for the player's own character and is labelled as one.
A price the app doesn't have is "unknown". Nothing here asks the trade site by itself: a button opens it in the browser with the filters filled in.

## Where a player finds it

No new page. Upgrades gets one card, MORE WAYS TO GET BETTER, with small labels side by side (one is open at a time) and nothing runs before a click:
One more level | Runes | Anoint | Jewels | Does nothing | Spirit | Before and after. The rest goes into the cards that are there.
Logic without a screen: `poe2_checks.py` (questions to the engine, order, words). The engine's own part: new questions in `poe2_engine.LUA`.

## Order and groups

**A. Honest numbers (they change what's on the page today)**
- Bug "remembers an earlier item": the calculator's memory is emptied before every item. Test: many made-up items in one engine against a fresh one, both ways round.
- 8 Explosions added up: a skill group with more than one skill that deals damage counts as the sum, the way Path of Building adds up (an ignite counts once). The page names the parts. Not known: whether both hit every time.
- "5 too low": campaign rewards the code doesn't mention. An older code says nothing of Vorana's Boon (+5% to all Elemental Resistances), Uhtred's Boon and Medved's Boon. Three boxes to tick, only when the code has no rewards of its own.
- 7 "Not counted": three answers in place of +0.0%: Path of Building can't read it / it moves another number (which one) / no number moves.
- 16 Side effects: what a cast costs (Life, mana), Spirit left, mana and Life on kill, beside the numbers that change.
- 9 Weapon set check: the skill in each set it may be used in; a warning from 5% less on.
- 10, 19 Spirit: what each buff takes, what is free, the next step that switches on another one. Buffs that are switched off in the build and those of the guide count as "next".
- 21 Unspent passive points, counted as if all campaign points were earned (it says so).
- 11 Age of the code: when it was pasted or saved, its level; a hint from two days on, or when the game's log names a higher level for the same class.

**B. Finding upgrades**
- 1 One more level: every line "+# to Level of ..." that counts for the skill, tried in the engine, with the place it comes from. Price: only what a search of today found, else unknown and a button.
- 2 Runes for what's worn: first what closes a gap in the resistances, then what brings most. The rune that's there is lost: said.
- 3 Does nothing: each worn modifier and each passive (with what hangs on it) taken out once.
- 5 Anoints: every notable an amulet can get, by what matters most, with the price of the emotions when known. Corrupted amulets can't get one.
- 12 Jewels: every modifier a jewel can roll, one at a time, for the jewel in one socket; then a search for the best three.
- 6 Quality to the next level: from which quality on the engine sees one more level, and the odds of Vaal Infusers.
- 17 Fill the gap: "this is the last item: close every gap" for a place, and "plan with my copied item" for the others.
- 20 What is random on a unique: its rolls and the corruptions it can have, each tried from lowest to highest.
- 13 Two stats that can't share an item: said where they're picked.

**C. Crafting and buying**
- 14 Make or buy: the finished price stands above the craft, with one sentence that compares. Not looked for yet: a button does it, as "Find it on trade" today.
- 15 Half-made jewel + one emotion: which prefixes to look for, which emotion adds the third stat.
- 18 Gold fee: shown when the trade site's answer has it.
- 22 Prices: older than an hour are fetched again before a craft or a check uses them; the age stands beside them.

**D. Guides and comparison**
- 4 The game's own build files: "From the game" lists them, every version of a guide becomes a stage, and each stage goes on the player's character as a whole.
- 23 Before and after: numbers of the day's first look, now, and the guide's stages side by side, with what was spent on "I got it" items.

## Decided on the way

(added while building)

## Suggested lines for players

(added while building)
