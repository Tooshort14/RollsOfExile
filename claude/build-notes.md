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

| Checking damage, survivability, Spirit and resistances is enough | Four more skill levels also raised the Life a cast costs: 606 of 2,576, about 460 before (calculated). Nothing in the app shows it | The skill's tooltip in the game |
| Two new boots searches with a resistance at 35% and more are a good filter | The new body armour took 37% lightning away afterwards. The order matters: the big item first, the one that closes the gaps last | Adding up again after each purchase |
| The Vertex lifts attribute requirements of everything worn | In 1.0 the line is about the helmet itself | The text in the game |

| The wand can't give more levels: +4 is the top | One more comes from a second modifier, "+142 to 188 maximum Mana, +1 to Level of all Spell Skills" (Celestial Alloy), next to the +4. 626 such wands with 28% crit or more, from 10 Divine | Reading what's really for sale, by the stat and not by the item |
| Every further level is worth +17% | Only up to skill level 40. He is at 39. After one more, a helmet (37 Divine), amulet (75), jewel (77) or Dialla's Desire (150) with another level add nothing | A wand with two more levels was no better than one with one more |
| The engine counts what is always true in play | "Critical Hit Recently" and "Triggered a Skill Recently" were off: two of his notables showed 0 | Taking out every passive once |
| Both jewel sockets fit the tree | The second one's neighbour is a weapon set 1 passive. "Requirements not met" | The game |

Still open: does 100% faster Curse Activation mean no delay (the game's data stores it as a cut) or half of it (Path of Building divides)? Players say both.

## Ideas for the app, the most useful first

**Built on 31 Dec 2026** (branch `build-ideas`, not released, nothing tried in the game): all 23. Only partly: 14 and 15 (the planner says the finished price first, but knows no Liquid Emotions), 18 (shown when the
trade site's answer names a fee, which hasn't been seen). Where each one is: claude/ideas-plan.md. How: claude/project-notes.md, "More ways to get better".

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

From buying and crafting it in the game (31 Dec 2026):

14. **"Make or buy" before every craft.** Boots with 30% movement speed and all three missing resistances cost 5 Exalted to 3 Chaos finished; the craft planner was still working. Show the finished price first, and only then the ways to craft it.
15. **Half-made item + one sure step.** The best craft of the day: a Sapphire with two good prefixes and two useless suffixes (10 to 20 Exalted, 3,687 for sale), then one Concentrated Liquid Fear (0.5 Divine): it takes a suffix out and
    adds Critical Damage Bonus. 5 of 5 kept both prefixes. Five jewels for about 4.7 Divine; ones like them were listed at about 3 each. The planner knows neither Liquid Emotions on jewels nor "buy it half made".
16. **What an item costs you elsewhere.** Trying an item on should also show: Life or mana a cast costs, movement speed, mana on kill, which buffs still fit. All of it changed today, none of it is on the page.
17. **Fill the gap with the last item.** Put in what is planned, get the search for what's still missing: "boots: fire 34, cold 14, chaos 2 or more". Done by hand three times today. Whole set at once, with sockets: which rune goes where
    so nothing drops under 75%.
18. **Fees in gold.** The trade site shows a gold fee on every listing (17,000 to 67,000 for one armour piece). Show it beside the price, and "with your gold you can buy 3 more".
19. **The next step in Spirit.** 151 -> 169 -> 181 -> 199 each switched on one more buff; everything between is worth nothing. Say which step an item reaches.
20. **"Which modifiers of this unique are random?"** The Vertex with +3 to Curse Skills starts at 20 Divine, with 20 to 29 Spirit from its corruption as well at 23 to 26, without the curse levels at 4 Chaos. Search a unique by the part that makes its price.
21. **Unused passive points.** He has 6 points for the first weapon set and 2 for the second unspent. The character code knows; one line of notice. Casting passives could move there and free normal points for jewel sockets (not tried).
22. **Prices of today for the small things.** Chaos: 18.2 for a Divine, our list from the day before said 15.8. Concentrated Liquid Fear 0.5 Divine, ours 0.41.
23. **Before and after on one page.** This morning, now, the guide's Mid and High set side by side, with what it cost. That's the picture players want to share.

From the passive tree and the "per 10 Divine" list (31 Dec 2026):

24. **Upgrades per 10 Divine.** One list in order of price with what each step adds on top of the ones before, damage and survivability apart, and where it stops being worth it. Here: first 10 Divine +17% damage, second +8%, then under 2% for each 10.
25. **Where a stat stops counting.** Skill level 40, resistances at their maximum, Spirit steps. Say "adds nothing" before somebody pays 75 Divine for it.
26. **Weakest hit.** Largest hit survived: physical 6,200, all others 24,000 to 26,000. One line that says what kills him first.
27. **A socket that opens another.** A ring with chaos resistance frees the helmet's socket for "Enemies you Curse take 6% increased Damage" (0.1 Divine, +6%). Look for such chains, not only at one item at a time.

28. **Spirit: what a support gem adds.** Clarity II on a buff took 18 Spirit for 27 Mana a second. "Spirit" should list what each support gem adds and what taking it out frees, and name the free rewards he doesn't have yet (Uhtred's Boon, +10 Spirit).
29. **Keep this one, and why.** Nothing on the page said that the off hand can't get better (a corrupted unique with four levels, the most it can have). A line "looked at, nothing beats it" for each place saves the question.
30. **Dearer isn't better.** Of 17 wands for 10 to 21 Divine the best was 16, and the ones for 20 were worse than one for 10. Show gain per Divine and the gold fee in one list.

31. **What he won't give up.** A wand with +17% damage took 10% of his casts a second with it, and the page's two numbers didn't show it. Casts a second belong beside damage for a caster, with "keep this" for cast speed the way movement speed has it.
32. **A buff he needs.** "Turn Mana Remnants off" was no answer: it keeps him alive. Spirit needs a mark for the buffs that stay, and then the items that give the missing Spirit (a Vertex with +26 to +30 from a Vaal Orb was 25 Divine, and his own sells for about as much).
33. **A file with the campaign's rewards switched off.** His new code from Path of Building has every reward cleared and says Spirit 73 in place of 173, and resistances 10 and 15 too low. The app believes the file. It should ask: "Level 91 and no campaign rewards: count them?" With them counted, Life, mana and all resistances were exactly those of the character sheet.

34. **Two crafted modifiers cost the socket.** A wand with an alloy (+1 level) and a crafted "more Spell Damage" holds Astrid's Creativity in its only socket, and that can't be replaced: no level rune. Wrath Cry looked like +13% and was -3%. "One more level" says that alloy and rune add up: wrong for such a wand.
    Trying an item for sale has to see what is in its sockets and whether a rune fits. Seen only in the seller's tab.
35. **Sockets he has set.** "Chaos resistance on gear, not in sockets." A way to lock the runes, and then one item that carries all missing resistances: one ring for 2 Divine closed lightning and chaos together. Gloves with two sockets were 10 to 20.
36. Say when a change makes the skill's area smaller. The damage shown is for one enemy, so a passive swap that lost 40% curse area looked like a plain gain (+4.4% damage). To this player the curse area IS the clear speed: never offer it as a
    trade without the area beside the damage, and let a player mark things he won't give up (area, cast speed, a skill such as Mana Remnants).
37. **The damage of a set-off skill doesn't count his casts.** The engine gives Imminent Doom a fixed rate, so cast speed was worth nothing in every comparison: gear and jewels that cost him 12% of his casts looked like plain gains. For such a skill: hit x casts a second. 1% increased cast speed was worth 0.5% damage.
38. **Before and after, all of it, in one table.** Since the morning he had gained damage, Spirit and movement speed and lost casts, blast size, mana on kill and cheap casts. Each step named two numbers and never the sum. A page "what changed since ...": every number that moved, worst first, and the item or passive that did it.
39. **"Keep this, find it elsewhere."** Asked for chaos resistance the page offered to trade cast speed for it. Lock what he likes, then look through every source of the missing stat: gear, jewels' useless modifiers, catalysts, passives in reach. Found that way: three passives for three, +8% casts and no loss of resistances or Life.
40. A condition put in the wrong part of a build file is ignored in silence. Read it back: the same numbers with and without it mean it didn't count.
41. **The guide's own order first.** The guide says that without Windscream faster Curse Activation is required, and names it first for jewels. Our jewel search ranked by damage only and bought triggered damage and critical damage, last on that list. Read what a guide
    calls required and its order of stats, and say it when a goal or an item leaves it out.
42. **Targets with an end.** Faster Curse Activation pays up to about 99% (players; three jewels of 8% beside 70% from passives), skill levels up to 40, catalysts up to the next whole number (19% cast speed: 22% at 16% quality and at 20%, too). Say how much is still missing and stop there.
43. **The passive tree's text can be older than the game's.** Potent Incantation: 30% Spell Damage and 5% reduced Cast Speed in Path of Building 0.27, in the game 25% and "25% increased Mana Cost Efficiency while on Low Mana". The swap was +8% casts on paper and +5% in truth.
44. **What the old item is worth belongs to the cost.** The old Vertex sold for 25 Divine, the price of the new one. Three replaced jewels (about 0.9 Divine each to make) are listed at 3.6 to 5. The net price decides, not the price.

Weapon set points, tried in the game: they can't take jewel sockets or keystones; a socket or normal point needs a normal passive beside it; points of one set are free up to what the other set uses (18 and 22 used: four more for the
first set cost nothing). A refund cost 5,509 gold a point at level 91.

## Bugs found (31 Dec 2026: the memory is emptied before every item now, though the drift couldn't be made to happen again)

- The engine remembers the hit rate of an earlier item: the second explosion was up to 9% off on some items after an item without cast speed. A fresh engine is right. Upgrades tries many items in one engine.
- The app was built against Path of Building 0.27. 0.28.0 changed the cost of triggered skills: compare both before trusting "costs Life" modifiers.

## How the game's windows behave (for anything that reads or clicks them)

- Currency Exchange: Ange has it in every hideout, the seller's too. Suggested amounts are grey and fill in again while you type. "You must lock in both amounts by clicking on them before you can place an order." The list has a search field; its
  tabs shift by one when "Popular" appears. "Owned" counts everything in the stash at once, the quickest way to read what somebody has.
- Merchant: Ctrl+click buys, paid from stash and bag together. After a purchase another item can move into the spot, so never click twice.
- Runes can be swapped in corrupted items: "Replace Bear Idol with Soul Core of Tacati?". The old one is gone.
- Jewels: right click takes one out of the tree for free, the inventory opens beside the tree. Socket positions on the screen follow from Path of Building's tree data (two of two found within a pixel or two).
- Enter opens the chat with the last whisper filled in. Nothing automatic may ever press Enter outside a field it opened itself.
- After "Travel to Hideout" the browser keeps the keyboard although the game is on top.

## How well the engine matched the character sheet

| | Engine | Game |
| --- | --- | --- |
| Life | 2,576 | 2,576 |
| Mana | 2,826 | 2,816 |
| Spirit | 173 | 173 |
| Fire, cold, lightning before the limit | 76, 77, 75 | 81, 82, 80 |
| Chaos before the limit | 83 | 83 |

The elemental resistances were 5 too low in the engine: Vorana's Boon (+5% to all Elemental Resistances), a Logbook reward an older code can't mention. With it ticked on Upgrades the engine says fire 77 (81), cold 79 (82), lightning 78 (80), chaos 75 (83): the same as the character sheet, maximums included (31 Dec 2026).

The Life a cast costs: 704 in the engine, 603 in the game. The engine doubles the extra cost of Archmage with Eldritch Battery's "Mana Costs are Doubled" (504 without Archmage, 200 for it); the game's number fits when that part isn't doubled (504 + 100). So the page says "about".

## Log

- 31 Dec 2026: plan made. Nothing bought or crafted yet. The owner chose the finished +5 amulet with Honed Blade.
- 31 Dec 2026, afternoon: done in the game, the owner away. New: The Vertex on, boots, body armour with 59 Spirit, three jewels, a soul core and a rune. All resistances at 75 or more, Spirit 173. Cost 20 Divine, 54 Exalted, 15 Chaos and
  157,117 gold, with The Vertex and the amulet he had bought himself not counted. Engine: 1,543k with Elemental Weakness alone, 795k this morning (with both curses 937k); survivability +4.5%. The guide's Mid set on his character: 622k, High: 1,032k.
  Not tried in a map. Open: two more jewel sockets (five passives), another Vertex with 29 Spirit (25 Divine), cheaper casts (Idol of Eeshta 0.2 Divine, Tecrod's Gaze 33 Divine).
- 31 Dec 2026, 14:20: six passives refunded (33,054 gold), Ruin and one jewel socket taken, the curse passives moved to weapon set 1. Engine with both conditions on: 853k this morning, 1,646k after the gear, 1,907k now.

Added on 1 Jan 2027, from looking for the next buy:

45. **(built for weapons, 1 Jan 2027: `UG.hunt`) Every listing tried, not the ones with the nicest stat.** About 45 wands went through the engine. The best one cost 15 Divine, and wands at 48 to 50 did less: the one modifier that looked best (one more level) took the place of three others. Try what's for sale as a whole, sort by what it brings for the price, and say what the next one like it costs.
46. **A socket that is one point away can be shut.** It hangs on points of a weapon set, and sockets and keystones need normal ones beside them. Say so, with the number of refunds and the gold. Path of Building doesn't.
47. **Look into the player's own shop first.** An item he sells can be the best one for a new place: it costs nothing.
48. **How old is the link?** A build link made after an import can still be yesterday's character. Compare it with the last one: the same is worth a line.

Added on 1 Jan 2027, from a player who used 7,000 Chaos Orbs on a sword without a hit:

49. **(built, 1 Jan 2027) Long odds need a limit before the run, not a number beside it.** The page said 3,590 on average and 9 in 10 within 7,910, and he was surprised all the same. Ask once when the average is over about 1,000 orbs: stop after how many, or take T2 as well
    (three times as likely here), or Perfect Chaos Orbs (three times).
50. **(built, 1 Jan 2027) The estimate should be for the item in the slot.** His page was set to another base with a fractured prefix; the sword has a fractured suffix and one other modifier. Here that is 1 in 4,500, not 3,590.
