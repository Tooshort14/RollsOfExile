# Working out a build upgrade by hand: notes for the app

Started 31 Dec 2026, the owner: "take notes on how youre figuring all this out and doing all this stuff to make the app better".
The job: his curse build next to a guide's Low, Mid and High version, up to 50 Divine. Added to while it goes on. Nothing here is decided or built.
Every gain below is an estimate by the build engine for this one character.

## How it was worked out

1. Put his real character in the engine, with the campaign rewards on. Check it against the game: his gem's tooltip said +14 levels, the engine counted 14.
2. Find what the build lives from: add one stat at a time (+1 level, +100 mana, 10% crit ...) and see what moves. One level of the main curse was +16%, everything else 2 to 10%.
3. List every place that stat can come from: weapon, shield, amulet, helmet, gem, jewel, catalysts, corruption, runes. Price each one per level.
4. Put every guide item on his character, one place at a time, then the whole set.
5. Take things away: each modifier of an item, each passive. What changes nothing is a free point or a free modifier.
6. Close the gaps (resistances, Spirit) with the cheapest thing first: runes before new items.
7. Only then ask the trade site, four searches in all.

## Wrong at first, and what caught it

| What I thought | What was true | Caught by |
| --- | --- | --- |
| "+3 to Level of all Spell Skills" next to "+4 Fire" on one wand: +55% | They share a modifier group and can't be on one item | The app's own modifier list. Path of Building's data names other groups |
| "More Spell Damage with Spells that cost Life": +43% | Path of Building 0.28 gives triggered skills no cost, so it wouldn't count for these explosions. 0.27 counts it | Its list of changes. Not tried in the game |
| Rune swaps changed nothing | The engine builds rune stats from the "Rune:" names; changing the stat line does nothing | Resistances that didn't move |
| The gem needs one more level | He had it already, the character code was older | The owner |
| New boots once curses are instant | They cost 16 to 21% damage: the boots also give the second curse | Trying it with and without the second curse |
| Making the +5 amulet costs 8 to 11 Divine | About 19 on average, 9 in 10 under 29. A finished one with the right anoint was 15 | Looking up the odds after the owner asked about the anoint |
| The cheapest +5 amulet (8 Divine) is the price to compare with | It had no useful anoint: +5% damage in place of +16% | The owner |
| A good jewel has spell critical chance and critical spell damage | Neither rolls on a Sapphire in 1.0 | Path of Building's jewel list, weights 0 |
| The skill's tooltip shows the real curse delay | It says 1.5 seconds whatever is worn | The owner's screenshot |

Still open: does 100% faster Curse Activation mean no delay (the game's data stores it as a cut) or half of it (Path of Building divides)? Players say both.

## Ideas for the app, the most useful first

1. **"Where do I get one more level?"** Every source of levels for the main skill in one list, with price and gain. Today the same +16% cost 77 Divine as a jewel and 15 as a finished amulet with the right anoint. Needs to know what counts for the
   skill: a skill with Fire, Cold and Lightning tags takes levels of any of them. New trade searches: ask first.
2. **Runes for what is worn.** Three resistances were short with the new helmet. Four rune swaps for about 0.4 Divine closed all of them. "Does the whole set fit?" names runes for a guide's set; Upgrades should offer them before any new item.
3. **"What does nothing for you?"** Take out each passive and each modifier once. Four curse speed passives were worth 2.4% beside boots that remove the delay; the same points and two good jewels gave about +13% in their place.
4. **The game's own build files.** They're in Documents\My Games\Path of Exile 2\BuildPlanner. Read all versions of a guide, put each item on the player's character, and say it plainly: "the guide's Mid set does a third less damage than yours".
5. **Anoints in order, and part of every amulet search.** An amulet for sale has to be compared with its anoint: a corrupted one can't get another. All 467 were tried in the engine: best for bosses, best for everything, price of the emotions. Also warn: anoint before anything that can corrupt the amulet.
6. **Quality that reaches the next level: make or buy.** +4 becomes +5 at 25% quality. Show such steps, with the average and the unlucky cost of making it beside the price of a finished one. Vaal Infusers: every use adds 1%
   (2% in about 1 of 6 at item level 82), then corrupts with 5% for each point the item had above 20% before that use; the first one is safe (PoE2 wiki, Infuser; a player's test with 1,734 of them; both read 31 Dec 2026). To 25%: about 78% of tries, 4 infusers each.
7. **"Not counted" instead of +0.0%.** Cast speed, curse delay and movement speed show no gain because the engine doesn't count them for this skill, not because they're worthless.
8. **A skill's explosions added up.** This one deals damage in two parts. The engine shows one at a time; the sum is what matters.
9. **Weapon set check.** A skill allowed in both sets did 87% less when cast from the second one. One line of warning.
10. **Spirit sum.** What each buff reserves, what fits together, how much is missing (here one single point).
11. **Age of the character code.** Show its date and level, and ask for a new one when it's old.
12. **Jewels, stat by stat.** Every modifier a jewel can roll, tried one at a time in the engine, then one search for the best three together. Five such jewels: about +24% for about 14 Divine, more per Divine than any other step. Upgrades
    leaves jewels out today.
13. **Two wanted stats that can't share an item.** Say so when they're picked, with the reason.

## Bugs found, not fixed

- The engine remembers the hit rate of an earlier item: the second explosion was up to 9% off on some items after an item without cast speed. A fresh engine is right. Upgrades tries many items in one engine.
- The app was built against Path of Building 0.27. 0.28.0 changed the cost of triggered skills: compare both before trusting "costs Life" modifiers.

## Log

- 31 Dec 2026: plan made. Nothing bought or crafted yet. The owner chose the finished +5 amulet with Honed Blade.
