# PoE2 crafting mechanics (game version 1.0, Conquerors of Wraeclast)

The rules the craft guide is built on. Each line says where it was checked. "Game text" means the item's own
description in the 1.0 client data (RePoE export in data/, or poe2db, which reads the client).
Checked 18 Dec 2026.

## Item rules
- Normal → Magic → Rare. An item never goes down in rarity, and nothing wipes it back to white:
  PoE2 has no Orb of Scouring and no Orb of Alteration (Craft of Exile notes; poe-vault). A failed magic base is
  thrown away (or annulled down and augmented again).
- Magic: at most 1 prefix + 1 suffix. Rare: at most 3 prefixes + 3 suffixes (game text on Augmentation/Exalted).
  A rare jewel: 2 + 2 (poe2wiki.net "Crafting", 22 Dec 2026). A rare tablet: 2 + 2, the 3rd and 4th mod only with the
  Atlas passives that allow them (poe2wiki.net "Precursor Tablet", exiledbench.com tablet guide, 22 Dec 2026).
- Some amulets and rings change that: "+1 Prefix Modifier allowed" and the like is an implicit of the base itself
  (game text in data/PoE2_base_stats.json): Absent, Lament, Portent, Distorted, Dusk, Gloam, Penumbra, Tenebrous and
  Twisted Amulet; Dusk, Gloam, Penumbra and Tenebrous Ring. `ModPool.slots(cls, base)` gives a base's numbers and
  `mod_slots(cls, item text)` a copied item's. NOT confirmed: whether those bases also change a magic item (the app keeps
  1 + 1).
- A jewel gets one more slot from Potent Liquid Contempt (Time-Lost jewels: Ancient Potent Liquid Contempt): its crafted
  and fractured prefix says "+1 Suffix Modifier allowed", or the other way round (poe2db "Crafted Modifiers", 22 Dec 2026).
- Item level gates tiers: a mod tier can roll only if its level is at or below the item level.
- Two mods of the same mod group can't be on one item (RePoE "groups"; the simulator already enforces this).
- Weights: the game's weights are hidden in 1.0 data. The app uses Craft of Exile's tables where it has them and
  a typical weight otherwise (see poe2_affixes.ModPool).

## Minimum modifier level (Greater and Perfect orbs)
Game text, poe2db item headers:

| Orb | Greater | Perfect |
|---|---|---|
| Transmutation | 44 | 70 |
| Augmentation | 44 | 70 |
| Regal | 35 | 50 |
| Exalted | 35 | 50 |
| Chaos | 35 | 50 |

A mod type whose best tier for this item level is below the floor still rolls at that best tier (poe2db
"Minimum Modifier Level" note; GGG forum answers). The simulator's `eligible()` does exactly this.
(The app used 55/70 for all of them until this was checked; fixed.)

## Basic currency (game text)
- Transmutation: Normal → Magic with 1 mod.
- Augmentation: Magic, adds 1 mod (only into the open side).
- Regal: Magic → Rare, keeps mods, adds 1.
- Alchemy: Normal or Magic → Rare with 4 random mods (old mods are not kept).
- Exalted: Rare, adds 1 mod (max 6).
- Chaos: Rare, removes 1 random mod and adds 1 random mod. On a rare with open slots the new mod can land on either
  open side: the app draws it like an Exalted Orb's, no source spells it out (22 Dec 2026).
- Annulment: Magic or Rare, removes 1 random mod.
- Divine: rerolls the numbers inside each mod's range. Blessed: implicits only.
- Fracturing Orb: rare with at least 4 *fracturable* mods; a random one becomes fractured (can't be removed or
  changed). Not on an item that already has a fractured mod. Desecrated mods can't be fractured (1.0 notes).
- Vaal Orb: corrupts; outcomes include no change, rerolled mods, an enchantment, a socket (poe2wiki). Nothing
  but corruption currency works afterwards.
- Vaal Orb on a waystone: no change, a tier up or down (1 to 16; Tier 16 comes from nothing else), all its mods turned into prefixes or into
  suffixes, or mods added beyond 6 (Maxroll's 1.0 page "Corruption Outcomes", dated 16 Dec 2026, read 1 Jan 2027). Nobody gives the chances.
- Orb of Alchemy works on a magic item too: "Upgrades a Normal or Magic item to a Rare item with 4 random modifiers. Current modifiers are not
  retained." (poe2db, 1 Jan 2027). The Waystone roller skipped magic ones up to 0.32.0. Nobody rolls waystones with Chaos Orbs (owner, 1 Jan 2027).
- Hinekora's Lock: the item foresees the result of the next currency used on it; hovering a currency shows the
  result without using it. Any change to the item ends the foresight. So one Lock can preview several different
  currencies, and you use the one whose preview you like (or a harmless one to move on).

### Using an orb with the mouse (tried in the game, 1.0.0c, 23 Dec 2026)
- Right-click picks an orb up for use, left-click on an item uses it. With Shift down it stays on the cursor and every
  left-click uses one, until the stack is empty or Shift goes up: then it is dropped.
- A right-click on any item takes an orb off the cursor, also 0.02 s after the right-click on its stack, and does nothing without
  one (tried on a sceptre, a ring and a waystone in the inventory). A second right-click on the stack puts the orb back, too
  (0.28 to 0.76 s after the first), and so does a left-click on an empty cell.
- Shift down and up takes an orb off the cursor without a click, also when Shift wasn't down at the right-click and 0.01 s after
  it. A Shift "up" without a "down" before it does nothing.
- Shift+left-click on an item with nothing on the cursor does nothing. Without Shift the click picks the item up.
- A stack's number changes when the server answers, in the same moment as the item, not at the click (Chaos Orbs, five filmed, PoE2 1.0.1, 28 Dec 2026).
- An orb on the cursor still counts in its stack, and the stack can be copied meanwhile. After a missed click the number is
  the same as before.
- Ctrl+C copies the same advanced text as Ctrl+Alt+C, also while Shift is down (tried in the game, 1.0.1, 24 Dec 2026).
- Ctrl+Alt+C copies the item under the mouse also while Shift is down and an orb is on the cursor. A new roll was in the copied
  text 0.4 s after the click.
- A skill on Shift: one press of 0.1 s closes the stash and the inventory at once (Bone Cage, in the hideout). Players say the
  character walks away from the stash (pathofexile.com/forum/view-thread/3963293). An inventory that was open before the stash stays open.
- Which keys do that when an item is copied (Ctrl down, Alt down, C; 1.0.1, 23 Dec 2026, Bone Cage or the dodge on the key):
  - **Shift held:** a skill or the dodge on Shift, or on "Shift + Control" (the game takes our Ctrl for it). Not on Shift + Alt.
  - **No Shift:** the dodge on Control. Not on Alt.
  - C copies when the mouse is on an item, whatever is on it: Character Screen or a skill on C or Shift + C did nothing.
  - Empty skill slots do nothing. "Character Screen" on Shift + Control didn't stop the copying.
- The game keeps one extra key per setting, Shift before Control before Alt: press Ctrl+Shift+C there and it notes "Shift + C", press
  Shift+Ctrl and it notes "Shift + Control". A key that is taken goes to the new setting, the old one gets its default back or
  "Not Set". File: Documents\My Games\Path of Exile 2\poe2_production_Config.ini, written at once by Save, lists [ACTION_KEYS] (walking
  with the mouse) and [WASD_ACTION_KEYS], `user_input_mode=wasd` in [GENERAL]. A key is "17 1": Windows number, then 1 Shift, 2 Control.
- Holding Shift and copying works in 1.0.1 as in 1.0.0c: 18 of 18, with either Shift key, with and without Alt, Shift first or last.
- Windows shows another mouse pointer while an orb or an item is on the cursor (GetCursorInfo): it changes 6 to 17 ms after the
  right-click, and back when the cursor is free again.
- F8, the app's Stop key, is also the game's own screenshot key ("Screenshot saved"). For at least 0.5 s after it the game misses a
  key that goes down and up; mouse clicks still count.

### Orb of Chance (game text and poe2wiki.net "Orb of Chance", read 30 Dec 2026)
- In the game (30 Dec 2026, the owner's character): 30 orbs on 30 white Utility Belts, item level 59 to 80, gave 3 Cat O' Nine Tails and destroyed 27. A destroyed item leaves an empty cell, a unique stays where it was.
  The orb stays on the mouse with Shift, also from a stack in the inventory to items in a stash tab. 30 uses are far too few to say anything about the odds.
- "Unpredictably either upgrades a Normal item to Unique rarity or destroys it." Stacks to 10. The odds aren't published.
- Only on a white item whose base has a unique, and only a unique whose drop level the item level reaches. Rarer uniques come less often. A guide site says that uniques from a boss can't come.
- Omen of Chance: the next one doesn't destroy the item. Omen of the Ancients: a random unique of the same item class, whatever the item level.
- Which uniques a base has: Path of Building's list (`data/PoE2_set_data.json`, "b" the base, "s" the boss it drops from).

### Tablets (poe2wiki.net "Precursor Tablet", exiledbench.com and exitlag.com tablet guides, read 30 Dec 2026; the steps from the owner and another player)
- A blue one has 1 prefix and 1 suffix, a rare one 2 and 2. Every kind can have the same 13 prefixes and 11 suffixes; of its own it has more suffixes: Expedition 13, Abyss, Delirium and Ritual 9, Overseer 8,
  Breach and Temple 7, Irradiated none. 86 different ones. All of them need item level 1 only. Compared one by one with poe2db's eight pages on 30 Dec 2026: the same modifiers, the same numbers. No roll weights are known.
- The Overseer Tablet can have two Strongbox modifiers: "an additional Strongbox" like every tablet, and its own "(1-2) additional Strongboxes". The same with Shrines, and its own Essences and Azmeri Spirits.
  The trade site knows its own ones as "Areas with Powerful Map Bosses contain ...".
- How players roll them: Transmutation, Augmentation, look. Good: sell it blue, or Regal (+1), then Exalted (+1). Bad: Alchemy (4 new modifiers) or 3 to 1. Nobody uses Chaos Orbs on them.
- Rare tablets and the 3rd and 4th modifier need the Atlas passives Reverse Transcription and Partial Translation (each: "Your Tablets may be upgraded to Rare and have +1 Maximum Modifier", poe2wiki.net "Tablet",
  read 30 Dec 2026). With one of them a Regal works and an Exalted Orb then doesn't. With neither, the game takes no Regal and no Alchemy: "Failed to apply item: You must unlock an Atlas Passive Skill to use this item
  on a Tablet." The orb isn't used up (in the game, 30 Dec 2026). Not tried in the game: what an Alchemy gives with only one of the two.
- A roll of 1 is written in the singular and without its range: "Favours can be rerolled an additional time" for "(1-3) additional times" (the game's stat files, 30 Dec 2026). `TB.affix` reads both.
- A new tablet has 10 uses. The trade site has a filter for it, "# uses remaining (Tablets)": without it the cheapest ones have one use left.

## Omens (game text: "your next ... will ...")
| Currency | Omen | Effect |
|---|---|---|
| Exalted | Sinistral / Dextral Exaltation | adds only a prefix / only a suffix |
| Exalted | Greater Exaltation | adds two mods (both get the orb's minimum level) |
| Exalted | Homogenising Exaltation | adds a mod sharing a tag with a mod already on the item |
| Exalted | Catalysing Exaltation | uses up all Catalyst quality to raise the chance of that mod type |
| Regal | Sinistral / Dextral Coronation | adds only a prefix / suffix |
| Regal | Homogenising Coronation | same-tag mod |
| Alchemy | Sinistral / Dextral Alchemy | maximum number of prefixes / suffixes |
| Chaos | Sinistral / Dextral Erasure | removes only a prefix / suffix |
| Chaos | Whittling | removes the lowest-level mod |
| Annulment | Sinistral / Dextral Annulment | removes only a prefix / suffix |
| Annulment | Greater Annulment | removes two mods |
| Annulment | Light | removes only desecrated mods |
| Perfect/Corrupted Essence, Alloy | Sinistral / Dextral Crystallisation | removes only a prefix / suffix |
| Desecration | Sinistral / Dextral Necromancy | adds only a prefix / suffix |
| Desecration (reveal) | Abyssal Echoes | reroll the three offered mods once |
| Desecration (weapon/jewellery) | Sovereign / Liege / Blackblooded | guarantees an Ulaman / Amanamu / Kurgal mod |
| Desecration | Putrefaction | replaces every mod with up to 6 unrevealed ones and corrupts |
| Divine | the Blessed / Sanctification | implicits only / sanctify a rare (no more crafting after) |
| Vaal | Corruption | always a change (no longer obtainable since 0.5, poe2wiki) |

How an omen is switched on (tried in the game, 23 Dec 2026, Omen of Sinistral Exaltation and of Resurgence): a right-click on it
in the inventory switches it on, a second one off again. An omen that is on has a red border, orange at the top; it shows 70 to
100 ms after the click. The copied text is the same either way. Several can be on at once. **When one of a stack was used, the rest
of the stack stays on**, and the next orb of that kind uses the next one. Two omens that can't both work on an orb usually stop it
from being used (poe2wiki "Omen").

Which omens can be got: sources disagree (Coronation, Alchemy and Greater Annulment omens stopped dropping in
0.3 per game8; some 1.0 lists show them from Ritual again; Homogenising was Standard-only in 0.5). The
four Chaotic waystone omens are gone in 1.0 (GGG notes). **Rule used by the guide: an omen is offered only when it
has a live market price**, with a setting to allow all.

## Essences (poe2db per-class tables, data/PoE2_essences.json)
- Lesser / normal / Greater: Magic → Rare, adding a guaranteed mod: a fixed tier of a normal mod for that item
  class (e.g. Lesser ≈ T9, normal ≈ T6, Greater ≈ T4 of added fire damage on martial weapons; mobalytics).
- Perfect (and the specials Hysteria, Delirium, Horror, Insanity, Abyss, Breach): on a Rare, remove a random
  mod and add the guaranteed mod (often an essence-only mod). If the essence's side is full, the removed mod
  comes from that side. It can't be used when the item already has a mod of the same group. Crystallisation omens
  pick the removed side.
- Essence of the Abyss adds "Mark of the Abyssal Lord"; a bone later replaces the Mark first, with a desecrated
  mod "of a higher tier" (poe2wiki). The old trick "a hidden desecrated mod makes a fracture 1 in 3" is over: since 1.0 a
  Fracturing Orb needs four mods that can be fractured, and hidden or desecrated ones don't count.
- Essence of the Breach (1.0): +20% maximum quality as a fractured mod (rings/amulets).
- Essence of the Sanguar (staves, wands) and Bloodbound Essence (martial weapons), new in 1.0.1: they work like the specials and add a
  Corrupted Blood suffix, mod level 63 (game files; the item then needs level 50, poe2db, 23 Dec 2026). NOT confirmed: whether they
  work on an item below item level 63.
- Forgemaster's Bench (renamed from Reforging Bench in 1.0): 3 of the same essence → 1 of the next tier;
  3 Greater → 1 Perfect (poe2wiki Recipe).

## Alloys (Runes of Aldur, still in 1.0; poe2db tables)
Work like a Perfect Essence: remove a random mod, add a guaranteed (often two-line) crafted mod. Crystallisation
omens apply. 13 alloys (Runic, Adaptive, Protective, Expansive, Swift, Cyclonic, Prismatic, Mystic, Sovereign,
Celestial, Transcendent, The Runebinder's, The Runefather's). 1.0: Celestial on martial weapons gives crit chance
instead of attack speed (dadsofexile summary of the notes) — poe2db may lag.

## Desecration (Abyss)
- Bones: Jawbone = weapon or quiver, Rib = armour, Collarbone = amulet/ring/belt, Preserved Cranium = jewel,
  Vertebrae = waystone. Gnawed: item level ≤ 64. Preserved: any item level. Ancient: minimum mod level 40
  (game text).
- A bone adds one unrevealed desecrated mod to a Rare. If the item has 6 mods, a random mod is removed first and
  the new one takes that side (mobalytics quoting the game; conquestcapped). With only one side open it goes there.
- Reveal at the Well of Souls: pick 1 of 3 offered mods from the item's desecrated pool (domain "desecrated"
  in mods.json, including Amanamu / Kurgal / Ulaman mods).
- Until it's revealed the copied text says `{ Prefix Modifier "Veiled" }` and `Desecrated Prefix`, not "unrevealed" (copied in the game, 30 Dec 2026; the suffix one by the same pattern, not seen yet).
- The way there: click any Waypoint, the Well of Souls is one of the round buttons on the right side of the map. The "Well" in a hideout is another one (30 Dec 2026).
- An item with a desecrated mod (revealed or not) can't be desecrated again (poe2wiki), except Unstable
  Desecration with a Preserved Cranium on jewels.
- Desecrated mods can't be fractured (1.0).

## Fluxes (1.0)
Blazing / Chilling / Crackling / Void Flux: turn one random elemental resistance mod into fire / cold /
lightning / chaos resistance; can't make two of the same type (1.0 notes).
- What becomes what (poe2db.tw Blazing Flux, "Mod Equivalencies", read 28 Dec 2026): the three elements swap tier for tier. Chaos has six tiers for their eight:
  6-10 -> 4-7, 11-15 -> 8-11, 16-20 -> 12-15, 21-25 and 26-30 -> 16-19, 31-35 and 36-40 -> 20-23, 41-45 -> 24-27. It can also take the Well's "Fire and Chaos" resistances (not in the planner).
- A desecrated or essence resistance that a Flux changes: the app counts it as still desecrated or crafted, the careful guess (29 Dec 2026, not tried in the game).
- The number is rolled anew inside the same tier (three Fluxes used in the game, 30 Dec 2026): +27% Lightning T4 became +30% Cold T4, +36% Lightning T2 became +39% Cold T2, +37% Fire T2 became
  +37% Lightning T2. It takes any of the item's other elemental resistances, the wanted one too: with Fire and Lightning on, a Chilling Flux took the Lightning both times. A fractured Chaos stayed.
- Weapon DPS (28 Dec 2026, read off real listings on the trade site): it counts every weapon at 20% quality, more only when it has more. Quality multiplies all physical damage on the weapon at the end
  (220-510 at 1.00 a second is 438); fire, cold, lightning and chaos damage don't change with it.
- Quality (28 Dec 2026): since 1.0 only the item level decides how much one orb gives, not the rarity, so it comes last. Whetstone: martial weapons; Etcher: wands, staves, sceptres; Scrap: armour.
- Astrid's Creativity, a rune: "Can have 1 additional Crafted Modifier" (pathofexile2.th.gl, read 28 Dec 2026). The app reads that line on a copied item. Its real copied text wasn't seen yet.
- Trade site: a normal ("explicit") filter also finds a stat from an essence (+3 to Level of all Attack Skills: 9,939 as explicit, 9,940 as crafted; tried on the site, 28 Dec 2026).

## Catalysts
Quality of one type on a ring or amulet (another type replaces it). The quality boosts matching mods, and an
Omen of Catalysing Exaltation spends it on the next Exalted Orb to raise the chance of that mod type. How much that
raises the chance isn't published; the guide treats it as unknown and doesn't count on it.
- Quality works on skill levels too, rounded down: +3 at 20% stays +3 (3.6), at 34% or more it's +4 (4.02). Jewellery stops at 20%, so it takes Essence
  of the Breach (+20% maximum quality, a fractured crafted prefix, takes a random mod off) and catalysts of the matching type: Reaver for Melee
  (attack), Sibilant for Spells (caster). Sources: poe2db.tw Essence of the Breach and Catalysts, poe2fun.com melee amulet guide, read 27 Dec 2026.
  Tried on the trade site, 27 Dec 2026: every +4 amulet for sale has that fractured prefix (5,464 Melee from 12 Divine, 8,335 Spell from 5, 4,399 Minion
  from 40 Chaos), with 34% to 40% quality; the site counts them as +4. Minion takes the Necrotic Catalyst. Projectile and Trap: none, those mods have no
  type in the game's data, so no catalyst fits. The +3 is a suffix: with a prefix on the amulet, Omen of Sinistral Crystallisation keeps it safe.
  One catalyst gives 1% quality on a rare ring (seen in the game with three Neural Catalysts, 31 Dec 2026). A catalyst of another type
  starts again at 1% and the old quality is gone. Values are cut to whole numbers: 19% cast speed shows 20% at 6% and 22% at 16%
  (16 Skittering Catalysts on a worn ring, 31 Dec 2026; they gave 17% in all, so one of them gave 2%). Catalysts work on a ring you wear.

## League: Reforging (Conquerors of Wraeclast, 1.0)
Forgemark a mod → the Reforging Bench turns it into a random *fractured* mod from the normal pool (Greater
Forgemark min level 35, Perfect 50). Not on an item that already has a fractured mod. Bloodmark: one exclusive
suffix. Upgrading Forgemark: one tier up (item level ≤ 35). Materials by slot (gamertagmythras summary of the notes).

## Removed / not in PoE2 1.0
Recombinator (removed in 0.5), Orb of Scouring, Orb of Alteration, the Chaotic waystone omens.

## Forgemaster's Bench: 3-to-1 (poe2wiki.net "Forgemaster's Bench", read 22 Dec 2026)
The old Reforging Bench, renamed in 1.0 (the new Reforging Bench is the league's Forgemark bench).
- Three items of the same base type and rarity are destroyed for one new item: same rarity and base, the *lowest* item
  level of the three; mods, sockets and quality are new and anything socketed is lost. Uniques: three of the same one.
- Refused: unidentified, corrupted, mirrored, normal equipment, anything wider than 2 cells.
- Waystones: 3 of one tier (any rarity) make one a tier higher, up to 15. Tablets: 3 of one type, magic or better, make
  one new one with the uses added up (10 at most).
- Upgrades: Lesser -> regular -> Greater for runes and essences of one type; liquid emotions one tier up. Random result:
  3 Greater or Perfect Essences, regular Soul Cores, Catalysts or Wombgifts of one type.
- Mixed recipes: Lapis + Jade + Amber Amulet = Pearlescent Amulet; Ruby + Emerald + Sapphire = Diamond (Time-Lost ones
  too).
- Tried in the game, 1.0.0c, 22 Dec 2026:
  - Ctrl+click puts an item, or a whole stack, in the next empty slot (left to right) and takes it out again. The new item
    lands in the slot on top about a second after Reforge; Ctrl+click moves it to the first free inventory cell (down the
    first column, then the next).
  - The slots take anything: unidentified items and items that don't match. The Reforge button is lit only when it can work,
    a click on the dark one does nothing.
  - Three magic Tier 1 waystones made one *unidentified* magic Tier 2 one. So what the bench makes from magic or rare items
    can't go in again before it's identified.
  - A stack of three or more in one slot is enough: 3 of 4 Greater Essences of the Body went, a Greater Essence of
    Electricity came out, the fourth stayed in its slot.
  - Three magic Ultimate Life Flasks light the button. Three Tier 15 waystones don't.
  - The Essence and Rune stash tabs have an Upgrade button of their own ("click on this button and then click Runes to
    upgrade them to the next tier").
- Tried with the app's own page, 1.0.0c, 22 and 23 Dec 2026:
  - An item in one of the slots and the new item copy like one in the inventory, with the same text.
  - Stacks join: Ctrl+click fills up a stack of the same kind in the slots first, and what is over a full stack goes to the
    next empty slot (20 + 4 Chaos Orbs: one slot with 20, one with 4). The amounts of all slots count together: 2 runes in
    one slot and 1 in the next light the button.
  - A new rune that goes back to the inventory joins a stack of its kind there.
  - The lowest item level counts: rare Amethyst Rings of 27, 44 and 80 made one of item level 27, unidentified.
  - Wombgifts are single items with an item level ("Rarity: Currency", no stack size). Signet ones of 79, 80 and 80 made a
    Banded one of item level 79: another type, the lowest level.
  - With only the inventory open Ctrl+click does nothing. With the stash open it puts items there.
  - Three single items take five clicks, about 4 seconds. The new item can be read about a second after Reforge.
  - "1 use remaining" (one) and "Unidentified (Tier 3)" are in the game's texts too.
  - Doryani (Ziggurat, hideout) identifies everything in the inventory for free: "Identify Items".

## The stash search box
What a pasted search does in the game. `poe2_regex.py` (My regex) and `poe2_tools.stat_regex` are built on this.
Checked 22 Dec 2026.
- Since 0.5.0 (29 May 2026) it searches the *advanced* item text: roll ranges and the `{ Prefix Modifier "Name"
  (Tier: 1) — Damage }` lines count, and copying an item always gives that text. Up to 250 characters
  (0.5.0 patch notes: "Searching by an item's text will now match the advanced description format").
  Players met it in the game: a range's digits matched (poe2.re issues 185 and 189), and `fi.+res` matched a header
  line's tags (issue 201).
- Tried in the stash search box, game 1.0.0c, 22 Dec 2026 (a ring, a unique helmet, gloves and waystones; the box searches
  the open stash tab, not the inventory):
  - Every line counts in **both forms**: "+18(16-20)% to Fire Resistance" (`20\)% to fire`) and the short one without the
    range (`18% to fire`). "— Unscalable Value" is there too, and the line without it.
  - Mod names, tags and `{ Suffix Modifier` are found, a header is one line: `^. suffix`, `sortilege.+caster`, `speed .$`.
  - A line ends right after a number that a mod changed: "Item Rarity: +14% (augmented)" ends at `14%$`, and a vest that
    says "Requires: Level 33, 40 (augmented) Dex" is found by `level 33, 40$` but not by `dex`. "(rune)" is in the text.
  - A part never runs over two lines: `hit chance.+monsters` finds nothing on a waystone with those two lines.
  - `ilvl:80` or `"ilvl: 80"` is a shortcut for exactly that item level: `ilvl:8`, `"ilvl:8\d"` and `"ilvl"` find
    nothing, and `"!ilvl:80"` keeps nothing out. `"level: 80"` works as text.
  - `tier: 2` as a whole part is a shortcut too, but it finds no tier 2 mod, and `tier:15` no tier 15 waystone.
    `"tier: 2\)"` finds the mod, `"tier 15"` the waystone.
  - A rune's stat isn't added to a mod's: 18% from a rune and 18% from a mod aren't found by `36%`.
  - The item's own lines count too, not only its mods: `"energy shield: 62"` found a helmet with that energy shield, and
    `"!58 int"` left out the one that says "Requires: Level 40, 58 Int". So `"!phys"` can never match a weapon that has a
    Physical Damage line, and `"crit"` matches every weapon by its Critical Hit Chance line, with or without a crit mod.
    Also found: "Grants Skill: Level 18 Arctic Cyclone", "Grants Skill: Shrapnel Trap", "Requires: Level 20",
    "Elemental Damage: 3-7 (fire), 2-37 (lightning)", "Monster Level: 79", "Revives Available: 5" and "Unidentified".
  - The help text at the bottom isn't searched: `passive skill tree` finds no jewel, `map device` no waystone and
    `place this item on` no relic.
  - Ranges are searched as the item writes them, also the ones that run backwards: `\(7-6\)` found a relic with
    "6(7-6)% reduced Merchant Prices".
- **The light follows the item** (tried in the game, 1.0.1, 23 Dec 2026, a rare ring and 4 Chaos Orbs): with a search in the box, an
  item that starts or stops matching lights up or goes grey as soon as the roll shows, without typing again, also while the mouse is on
  it, in a normal tab and in the crafting slot of the Currency tab. The search stays on when you change tabs, and orbs that don't
  match look grey too, but still work. "Rarity: Rare" is searched as well: `rarity` alone finds every item.
  - Measured there on 24 Dec 2026: a match draws a line one pixel thin around the item's cell (224, 175, 115), also on currency. **Items in the
    inventory never light up or go grey.** The line changes in the same frame as the item's text, 55 to 121 ms after the click. While an orb is in
    hand the cell's edge pulses, match or not. The names of the mods are searched, apostrophes too ("Overseer's"). There is no setting for
    it: the options have no "Advanced Mod Descriptions" (the owner's UI tab, 1.0.1, 24 Dec 2026); the names are never drawn on
    an item, not even with Alt (that shows prefix or suffix, ranges and tiers): they are only in the text that is searched and copied.
- Parts split at spaces outside quotes must all match; `|` means or, also between quoted parts; `!` in front of a part
  means must not match. Capitals don't matter. Each line is matched by itself: `^` and `$` are its ends
  (poewiki.net "Guide:Regex", poe.re issues 539 and 559).
- NOT confirmed: whether the same stat on two mods is searched added up. `poe2_regex` accepts both. Whether the box sees
  "121 (unmet) Str" when your character is too weak for the item, as a copy writes it (Exiled Exchange 2 #1053).

### The item's own lines and the tags above a mod
- How a copy writes the item's own lines (Exiled Exchange 2 bug reports #436, #856, #1053 on GitHub, read 22 Dec 2026):
  "Physical Damage: 113-377 (augmented)", "Lightning Damage: 4-111 (lightning)" (from a mod: it has no "(augmented)"),
  "Critical Hit Chance: 7.59%", "Attacks per Second: 1.76", "Reload Time: 0.80", "Block chance: 20%", "Armour: 176",
  "Evasion Rating: 583", "Energy Shield: 61", "Requires: Level 77, 116 Str, 116 Dex". The bases' own numbers are in
  data/PoE2_base_stats.json (`ModPool.own_lines`). A weapon with elemental or chaos damage of its own has a hidden implicit
  for it in the game files ("local_weapon_implicit_hidden_...").
- From 50 real items (tests/real_items.txt, the owner's, 22 Dec 2026, game 1.0.0c; tests/smoke_real_items.py holds the app
  against them, letter for letter):
  - Every belt has "Has 1(1-2) Charm Slot" ("Slots" from 2 on), under its own line "{ Implicit Modifier — Charm }". The
    game files don't say which belt can have how many.
  - Wands, staves, sceptres, some traps and some amulets say "Grants Skill: Level 18 Skeletal Warrior Minion". The skill
    comes with the base (`skills_granted` in base_items.json), the level with the item. Every trap has "Grants Skill:
    Shrapnel Trap" too. Four sceptres are called Shrine Sceptre, each with another skill.
  - Fire, cold and lightning damage share one line as soon as there are two: "Elemental Damage: 3-7 (fire), 2-37
    (lightning)". With one it is "Cold Damage: 20-32 (cold)".
  - Bases without a requirement of their own (rings, amulets, belts, flasks, charms) still say "Requires: Level 56" when a
    mod needs a level. Jewels, relics, waystones and tablets never do.
  - Some ranges run backwards: "52(55-51)% reduced Duration of Bleeding on You", "31(35-30)% reduced Flask Charges". Others
    don't ("(36-40)% reduced Ignite Duration on you"). It is the order in mods.json.
  - A waystone's mods all say "(Tier: 1)": its tier decides which version of a mod it can get. What they add ("25% more
    Waystones found") is only in the totals at the top, not below the mod.
  - An item your character can't use has the line "You cannot use this item. Its stats will be ignored" above its name, with
    a separator after it. Exiled Exchange 2 takes it out as well (renderer/src/parser/Parser.ts, CANNOT_USE_ITEM).
- **One name can be several tiers or several stats** (mods.json, game 1.0.0c; found through a player's gloves, 23 Dec 2026):
  - A rune's stats have one name for all their tiers: "of the Hunt" (Kolr's Hunt) is +1 to Level of all Projectile Skills
    (Tier: 2, on the player's gloves) and +2 (Tier: 1). 42 stats on boots, gloves and helmets, with two or three tiers each.
    The "(Tier: N)" tells them apart, or the numbers.
    The game counts a rune's stat together with the normal tiers of the same stat: the owner's log has "of the Hunt" as Tier 4 and
    Tier 6 on gloves (30 Dec 2026). T1 and T2 of all 42 stats still come out as Tier 1 and 2 by the item levels in the game data (checked 1 Jan 2027).
  - "Medved's" is 16 different prefixes (Medved's Tending, body armour; 6 on most bases). A Well of Souls mod has the name of
    its lord ("Ulaman's", "of Ulaman"), a Bloodmark suffix is "of Blood". On belts "Fecund" is T1 Life and T3 flask charges.
  - The Well of Souls has versions of some stats with other numbers than the orbs' tiers: (25-35)% chance for Spell Skills to
    fire 2 additional Projectiles on a staff (orbs: 20% at most), +1 to Trap Limit (orbs: +2 at most). Two real items
    with such mods ("of Ulaman", "of Kurgal") say "(Tier: 1)".
  - "Leech Life (15-25)% faster" and "... slower" (Katla's Gloom, gloves) have one type and one item level in the game files.
    They are two stats, not two tiers. NOT confirmed: which tier numbers the game shows for them.
  - A rare can have two fractured mods: those gloves have two fractured suffixes.
- **Mod tags** ("— Damage, Physical, Attack"): they are the mod's `implicit_tags` of the game files, in that order, without
  "defences", "resource", "bleed" and the ones that sum up others ("physical_damage", "cold_resistance",
  "caster_speed"). Seen on real items: a wand (22 Dec 2026: "Elemental, Fire, Caster, Gem", "Elemental, Fire, Ailment",
  "Attribute"), and copies in Exiled Exchange 2 #929, #977, #1053 and #856 from 2026 ("Life, Armour, Evasion", "Evasion",
  "Armour, Elemental", "Damage, Minion"). In 2025 the game wrote "Defences" instead of "Armour, Evasion" (#426, #747).
  The 50 real items had 88 more: all as expected, "Energy Shield" and "Charm" among them. "Flask" is never shown.
  Never seen on an item: "Block", "Curse", "Aura", "Poison", and whether "% increased Elemental Damage with Attacks" shows
  "Attack". `poe2_regex` treats those as unknown.

## Patch 1.0.1 (23 Dec 2026; GGG's notes as copied by maxroll.gg, checked against the game files)
- Rings: the four lowest of the six tiers of increased Fire, Cold, Lightning and Chaos Damage have higher values (the lowest is
  12-14%, was 8-12%; 29-34% and 35-40% stay), and every tier rolls "roughly 50% more often". Amulets: increased Spell Damage is
  higher in all six tiers (14-18% up to 42-48%). A Divine Orb gives an older item the new values.
- Rings and amulets: cast speed rolls 25% more often, life regeneration 20% less often. The app multiplies Craft of Exile's estimated
  weights by these numbers (tools/patch_weights.py).
- New bases: Enriched Crimson Amulet (regenerate 1.5-3% of maximum Life per second) and Enriched Bloodstone Amulet (5-7% increased
  maximum Life), both level 65 (poe2db).
- The Bloodvial of Eldra has mods for shields, bucklers and foci. Two Puppet Master mods can roll on sceptres;
  Craft of Exile has no weight for them, so they count as a typical sceptre suffix.
- The omens of the Blackblooded, Sovereign and Liege did nothing on swords, traps and daggers before this patch. They work now.
- Sceptres marked with Komaki's Bloodmark couldn't be reforged before this patch. They can now.
- "Reduced effect of tablet explicit modifiers" rounds up now.
- The Currency tab has new art behind the slots. The slots didn't move: every position in poe2_calib.py was laid over a picture of the
  owner's tab from before and after the patch.

## Resistances above 75%, and attributes from passives (checked 24 Dec 2026)
- 75% counts unless something raises the maximum, and never more than 90% (Path of Building 2 0.27.0: Data.lua, MaxResistCap; -200% is the floor).
- What raises it (the same version's data, and the app's mod data for item level 82): shields of all kinds (+1 to 3% to one maximum, or +1 to 2% to all three
  elemental ones), jewels (+1%), Soul Core of Puhuarte in gloves (+2% fire), passives such as Unnatural Resilience, Molten Carapace and Crystalline Resistance. Smith of
  Kitava's Forged in Flame gives cold and lightning what the maximum of fire gets, and Coal Stoker half of the fire resistance itself (tree 1.0); Acolyte of Chayula has
  +10% to maximum chaos resistance.
- Trade site: a highest price without a currency counts in Exalted Orbs, whatever the seller asks for (Path of Building 2 0.27.0, TradeQueryGenerator.lua: "Exalted Orb
  Equivalent" is the choice that names none).
- An attribute passive gives +5 to Strength, Dexterity or Intelligence and can be changed later for Gold (maxroll.gg, 11 Dec 2026: at half the usual price).

## What a whole set needs (30 Dec 2026, a full set put on a level 89 character in the game)
- The character without gear plus every item's stats gives exactly the character sheet's resistances, attributes and Spirit: checked piece by piece, all four resistances. Without gear he had -45% to
  the three elements and 8% chaos; what that is depends on the campaign's rewards and the passives.
- Support gems: each one in use takes 5 of its attribute, all skills together. 39 Strength has room for 7, 86 Dexterity for 17, 191 Intelligence for 38 (the gem window's own numbers).
- A skill gem's attribute requirement: Path of Building's formula, (5 + (character level the gem level needs - 3) x 1.7) x (share / 100) ^ 0.9 + 4 (CalcTools.lua, 0.27.0), a half goes up. Seen in
  the game: gem level 18 needs level 78 and 137 Intelligence.
- Refunding a passive costs Gold by character level: 2,904 at 80, 4,829 at 89, 5,081 at 90, 10,129 at 100 (Path of Building's Misc.lua; 4,829 seen in the game). In the ascendancy five times as much. A
  refunded attribute passive takes its 5 away from the requirements, too.
- Buying from another player costs Gold as well: 8,000 to 31,000 for each item at this level. On the currency exchange it goes by what you want: 120 for an Exalted Orb, 450 for an essence, 500 for a soul
  core, 540 for a bone, 1,000 for an omen.
- In an armour socket: Greater Desert, Glacial or Storm Rune +18% (Perfect 22%), Greater Robust, Adept or Resolve Rune +12 (Perfect 15), Soul Core of Tacati +13% to Chaos Resistance (read in the game and in
  Path of Building's ModRunes.lua).
- Sunsplinter since 1.0: +2 to the level of Fire, Cold or Lightning Skills and +1 to the two others, never 3 any more (Path of Building's data). Older guides still write 1, 2 and 3.

## Sources
poe2db.tw (item headers and essence/alloy tables), poe2wiki.net (Essence, Desecrated modifier, Mark of the
Abyssal Lord, Hinekora's Lock, Recipe), mobalytics.gg (essences, abyss crafting, SSF crafting, omen crafting),
conquestcapped.com (desecration, omens list 1.0), gamertagmythras.com and dadsofexile.com (1.0 crafting changes),
game8.co (omen availability), Craft of Exile (weights; Scouring/Alteration removal).

## Genesis Tree stats (29 Dec 2026; PoE2 wiki "The Genesis Tree", poe2db Rings and Belts)

- Rings, amulets and belts made at the Genesis Tree can have caster and minion stats that no orb adds, for example "increased Mana Cost Efficiency of Spells" (rings and amulets, T1 23-26%).
- NOT known: whether a Chaos Orb can bring such a stat back on an item that was made there.

## Seen in the game, 1.0 (31 Dec 2026)

- Runes, soul cores and idols can be replaced in a corrupted item too. The game asks first, and the old one is destroyed (done on a corrupted unique helmet and on corrupted boots).
- Concentrated Liquid Fear on a rare Sapphire with two prefixes and two suffixes: takes a suffix out and adds 12 to 16% Critical Damage Bonus. Five of five kept both prefixes. A fractured modifier stays.
- Preserved Cranium on a Sapphire: three choices, two tries, no Faster Curse Activation among them (too few to say more).
- The Currency Exchange wants both amounts clicked before it takes an order.
- Astrid's Creativity is socket-bound: once it's in a socket, no other rune can take its place (Path of Building 0.27's data; iggm.com and howtovideogame.com, read 31 Dec 2026; older guides that swap it out are out of date). A wand with two crafted modifiers that was made since then has no room for a level rune.
- Vorana's Boon (a Logbook reward, +5% to all Elemental Resistances) isn't in a character code from before Path of Building 0.27. With it ticked, all four resistances and their maximums came out as on the character sheet.
- Archmage's extra cost seems not to be doubled by Eldritch Battery's "Mana Costs are Doubled": 603 Life a cast in the game, 704 in Path of Building 0.27, which doubles it (one character, one look).
