# Ideas for later

One line each, with the date.

**The owner's picks (30 Dec 2026), these win over the lines below.**
- Yes: skip empty cells on Tablets and Orb of Chance (built); the tablet price check that leaves out modifiers (built); newer texts in Korean (written, a Korean player has to read them); a practice bench; start from a blue base with two good stats or an almost finished rare
  ("fuck yes": built, Craft planner); "I already have"; "sell now or one more try?"; tablet price list in Safe (built); prices for pairs of affixes; a whole guide set as one shopping list; the whole app in Korean.
- No: loot filter by today's prices; next passive or support gem; currency price history; list of what was sold; stop Orb of Chance when buying is cheaper; more item types for Orb of Chance ("only belts and rings are needed").
- Yes, too: Ritual rewards and Well of Souls choices off the screen; a craft diary "if it can work as intended"; the panel over the game, only for when "stay on top" is off (his guess of what it's for).
- Trust (30 Dec 2026, the owner: "I want people to trust our product to the fullest extent"; "Yes have an agent build 1 to 6"): built, see project-notes ("No clean scan, no release"). Open: what only he can switch on
  (VirusTotal key, lock on main, immutable releases, private reports, the text of 0.15.0), one or two known players who read the code and say so, SignPath signing once more people know the project.
- No, too: "take this modifier off" and the fracture helper ("useless"); a spending limit for runs. Hold: Linux and Mac.

- 24 Dec 2026: Upgrades page: compare support gems and passives with the guide as well; they often cost only Gold.
- 25 Dec 2026: Korean update (the owner: "a big chunk update for Koreans"; a player with the Kakao version may send real items, log lines and a stash search test).
  First everything works with a Korean game, then the screens in Korean (all texts in one list, so other languages only need a translation). Known so far:
  items are read since 0.21.0; a player's screenshot from Kakao's version (25 Dec 2026): the popup had base, four stats, tiers and open slots of rare boots right. Kakao's log is `C:\Daum Games\Path of Exile2\logs\KakaoClient.txt`, also with a space before the 2
  (README of Lechkolion/poe2-leveling-overlay); its whispers start with "@수신" (PoE1, 2021, PoE-Overlay-Community-Fork issue 243), poe2_clientlog only knows "@From", "has been
  slain" and the other English lines. Trade site: poe.kakaogames.com (Exiled-Exchange-2 issue 972; a new website, so ask first). F6 waits for "Rarity:", in other languages 0.9 s in vain.
- 25 Dec 2026: from the PoE1 app (poe1-scout): "What's new" once after each update, with the Discord notes instead of the virus scan; a small panel over the game during a run (orbs used, pause and stop keys;
  clicks go through it); loot filters followed on the website in the filter list (`onlinefilters`); waystone odds counted from the player's own rolls (per orb, or they come out up to five times too good);
  a money limit for runs; pause on a whisper.
- 30 Dec 2026 (wild): cloud checks run the window tests too: Xvfb is there, and uv can fetch a Python with tkinter from GitHub. All 77 quick tests in the cloud; costs 1 to 2 minutes of setup and longer runs.
- 29 Dec 2026, from the guides and videos the owner sent (docs/crafting_playbook.md, 11 and 12): Liquid Emotions on jewels in the planner; "bone now, reveal last"; Whittling + Erasure; a base with two good
  stats to start from, or a half-good rare; "I have 30 Exalted, what are my chances?"; "check the price, you may be done" after a lucky hit; a weaker, cheaper sister base.
- 29 Dec 2026, the owner: "Add everything besides phone app section" from the comparison with ePOE. In this order, each with a design first: a practice bench (craft on a pretend item, undo, running
  cost); a loot filter that goes by today's prices; the best next passive point or support gem; price history and alerts for currency; a list of what was sold; Ritual rewards and Well of Souls choices
  read off the screen. Not: buying items, accounts, a phone app. Only the ideas, nothing of theirs.
- 30 Dec 2026, from seven videos the owner sent (somebody goes from nothing to a Mirror by crafting to sell; three reports outside the repo). He never makes ordinary rares: he takes what one popular build wears,
  buys or rolls one very rare modifier, fractures it, builds around it and sells the misses. To pick from: "take this modifier off", every way with its cost and chance, the cheapest first; "sell now or one
  more try?" (value now, chance, worst case); "your outs": tick the modifiers you'd accept for the last slot, see the chance that any of them lands; a fracture helper (1 in 4 or 1 in 5, average and unlucky
  tries); "is this omen worth it?"; a craft diary (spent, sold, "listed for a day, look again"); a "base with the rare modifier" finder; what the misses still sell for, taken off a route's cost.
  To check in the game first: marks put on before a Fracturing Orb and reforged after (three locked modifiers?); how many options at the Well are its own after Echoes; what a Flux does to the number.
- 30 Dec 2026, for the Orb of Chance page (built, see project-notes): stop when buying the unique would be cheaper than the orbs so far; only stop for uniques the player picks; other item sizes (helmets, gloves, body
  armours, weapons); Omen of Chance and Omen of the Ancients.
- 30 Dec 2026: the tablets' price list in Safe, too. It only asks the trade site and clicks nothing in the game, but it lives on a page that Safe hides.
- 30 Dec 2026: empty cells cost the two new pages the most time (half a second each: 27 of 40 seconds for 9 tablets in the inventory). Look at the screen first and read only cells that hold something.
- 30 Dec 2026: the price check of one tablet leaves out a modifier it can't place on the trade site, such as "rerolled 2 additional times" (and 2 of the Overseer Tablet's own Shrines, Essences or Spirits): it should try the other wording, as the Tablets page does.
- 30 Dec 2026, for the Tablets page (built): prices of pairs of affixes. Two can be worth more together than each alone, and the price list only knows single ones.
- 30 Dec 2026, from crafting two of the owner's own items in the game with the app from start to finish (a helmet for about a third of a Divine, a body armour for about 1.2). Both began with something the
  planner doesn't look for. (1) A blue base with TWO wanted stats: it only prices one with one stat and asked for 75 white ones, while the site had 2,122 Ancestral Tiaras with two of the five from 1 Exalted, 188 good
  ones from 2 Chaos. (2) A rare with all but one stat, above all one with the wrong element: a body armour with Fire where Cold should be was 1 Divine, the cheapest finished one 6, and two Fluxes made it right.
  Both need new trade site searches: ask first. (3) When "My item" gets lost, begin again with another one like it, not with white bases. (4) A way that needs 93 of a base when 3 are for sale shouldn't come
  first. (5) An item that is one step from done still waits minutes for "Find routes": work out only what's left of it.
- 30 Dec 2026, from putting on a whole set of a guide in the game (10 items, bought and crafted, 6 Divine). Built from it: "Does the whole set fit?". To pick from: (1) stats that are "nice to have", with what
  they are worth to you: a miss doesn't lose the item then. The helper wanted 2.5 Divine for a last step that two orbs from the stash did. (2) "I already have": orbs, runes and omens from the stash count as paid.
  (3) "What can I get for 2 to 4 Divine?" for one item: which stats to keep, which to let go. (4) The whole stage as one shopping list, the pieces with fixed stats first, every next search only for what is
  still missing; a unique with a rune or corruption that closes a gap counts as better. Needs new trade site searches: ask first. (5) The guide's own text: which stats can stand in for each other ("Fire, Cold or
  Lightning, any"), quality and runes. (6) "Respec with the gold you have": which old passives go first, which of the build's come first.
- (31 Dec 2026, not decided) My shop reads the player's items from the game instead of the trade site: Safe by copying each one, Full with one click. Needs to know first whether Ctrl+C on an item in Ange's shop has its price in the text.
- 31 Dec 2026, the owner's wish: notes on how a build upgrade gets worked out by hand, with ideas and two bugs from it: claude/build-notes.md.
- 31 Dec 2026, flaw seen, not fixed: on the Craft planner the heading "STATS YOU WANT" is cut off by the Start over button on a 1,300 pixel window.

## Craft planner: the same thinking as on a whole character (owner, 31 Dec 2026: "carry this same logic to the craft planner")

Not built. The owner sees the design before anything is made. What went wrong by hand on his character is what the planner does today: it looks at one item and at the stats typed in, and at nothing else.

1. **Everything that changes, gains and losses, worst first.** With a character loaded, each route's finished item is put on in the engine: damage with casts counted, casts a second, area, Life a cast costs, resistances, Spirit, Life, mana, movement speed. Never one number alone.
2. **"Keep this."** The player marks what he won't give up (cast speed, area, a buff, the runes in his sockets). A goal or a route that loses it says so in red, before the price.
3. **"Cheaper somewhere else."** A wished stat that makes the craft dear is looked for in the other places first: another item, a rune, a catalyst, an open suffix, passives in reach. Chaos and lightning resistance were one ring for 2 Divine.
4. **The guide's order.** From the build file or the pasted guide: what's required, then the order. A goal that leaves out something required gets a line.
5. **Targets with an end**, and the fewest orbs to get there (16 catalysts do what 20 do).
6. **Net cost.** Finished one, crafted one, and what the item it replaces sells for, with the number of sellers.
7. **Half-made items.** Two right modifiers bought, the last one put on: five Sapphires with spell and triggered spell damage (8 to 20 Exalted or 3 to 5 Chaos) and one Concentrated Liquid Fear each (0.5 Divine) kept both modifiers five times out of five. The like of them is asked for at 4 to
   10 Divine. Five tries and asking prices: an idea to price, no promise.

Order: 1 and 2 first (they stop wrong advice), then 4 and 5, then 6, 3 and 7. 3 and 6 need new trade searches: ask first. The design of 1, 2, 4 and 5: claude/craft-planner-design.md.
