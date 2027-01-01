# Craft planner: "On your character" (design, 1 Jan 2027, waits for the owner's OK)

Nothing of this is built. Why: claude/ideas.md, "Craft planner: the same thinking as on a whole character". The planner answers "what does this item cost?". It should first answer "should you want this item?"

## What the player sees

After Find routes, above the price cards, one new card: **ON YOUR CHARACTER**. It compares the planned item with the one he wears there.

1. **One sentence first.** "You'd lose cast speed, and you marked that as Keep." Or: "Nothing you keep gets worse."
2. **What gets worse, then what gets better.** Each row: name, before, after. Damage with casts counted, casts a second, area, Life and mana a cast costs, Life, mana, Spirit, resistances over and under the maximum, movement speed. Rows that don't change are left out.
3. **Keep** (small labels to click): what he won't give up. The same list as Keep it and the own goals on Upgrades, so he marks it once. A route that loses one is red, above its price, with two buttons: "Add it to my stats" and "That's fine".
4. **More than you need.** "+44% to Fire Resistance: +29% is enough, the rest is over your maximum of 77%." A button takes the lower tier and looks for the routes again. The same for attributes, Spirit, a skill level that stops counting.
5. **In your guide, not in your stats.** What the guide's item in this place has and the goal leaves out, with a button for each. A build code has no order and doesn't say what is required: the card doesn't claim to know it.

No character loaded: one line and a button to Upgrades. Everything else on the page works as before.

## What counts

- The planned item counts with the lowest roll of each tier he asks for. Modifiers he didn't ask for count as nothing. Both stand under the card.
- His own item's runes, quality and anoint go on the new one, the way Upgrades does it.
- Two rings: compared with the one that is worth less to him, and the card names it.
- Skills set off by others (Imminent Doom): Path of Building's damage leaves out how often he casts. Damage is then hit x casts, and the card says so.
- What Path of Building can't read: "not counted", never 0.
- The answer of an older character: its age stands beside it.

## Parts

- `poe2_checks.py`: `planned(goal, pool, base)` makes the item's text, `card(now, with_, keep, goals)` the rows and the sentence, `too_much(ask, goal, pool)` the lower tier that does the same. No window in there, so it can be tested alone.
- `poe2_engine.py`: curse delay, area and casts go along with every answer. `poe2_roller.py`: the card, one question to the engine after Find routes, on the process Upgrades uses.
- Tests first: an item with more life and no cast speed has to come out red; 44% and 29% fire have to come out the same; no character, no card; Safe has all of it (nothing clicks).

## Later, each needs the owner's yes for new trade searches

Net cost (what the replaced item sells for), "cheaper in another place", half-made items to finish.

## Decided so far by nobody (my suggestion)

- Red doesn't hide the price cards: he can still craft it.
- Keep starts empty apart from what is marked on Upgrades. The card suggests what his worn item has and the goal doesn't.
