# The temple (Vaal Temple, Path of Exile 2)

What the Temple page works with. Source, if nothing else is named: the rules in Temple Solver by HonorCodes (github.com/HonorCodes/a-temple-solver, commit 0736c57 of 31 Dec 2026), which are players'
measurements, read on 1 Jan 2027. The game doesn't say most of this. What was seen in the game itself is marked.

## The board
- 9 by 9 tiles, A to I and 1 to 9. The entrance is E9 (seen in the owner's own temple, 1 Jan 2027). Atziri's Chamber and the Architect have their own tiles.
- Each turn you get up to six cards: rooms, Paths, and now and then a Sacrifice Room. A card fits only beside a tile it can connect to. Paths have arms: both tiles need the arm.
- After every run some tiles are lost, about one in nine by the players' counts, fewer with the Atlas passives for it. Loose ends go first, so cards you don't need are placed at the ends to take the losses.

## Names
Each room has a name for each tier: a Garrison is a Guardhouse, then Barracks, then Hall of War. The page shows the game's names with the kind of room under it. They come from the game's data (raiddex.com, 1 Jan 2027); four of
them were checked against the owner's screenshot: Guardhouse, Prosthetic Research, Spymaster's Study, Chamber of Souls.

## Rooms you sell something from
Only at tier III. Taking it costs the room, except for the Smithy.

| Room | What makes it tier III | What you take |
| --- | --- | --- |
| Corruption Chamber (Locus of Corruption) | a Thaumaturge and a Sacrificial Chamber beside it | Architect's Orb |
| Sacrificial Chamber (Apex of Oblation) | one tier for every Sacrifice Room card | Vaal Cultivation Orb |
| Alchemy Lab (Grand Phylactory) | two Thaumaturges beside it | Core Destabiliser |
| Thaumaturge | takes the tier of the Sacrificial Chamber beside it | Crystallised Corruption |
| Smithy | a Golem Works beside it, and power from a Generator | one of four Vaal Infusers; the room stays |

Quipolatl's Medallion raises any room by one tier.

## How many runs until the room is there
Our own simulation (temple/simulate.mjs, 1 Jan 2027: 300 temples each with a third of the cards Paths, 300 to 1,000 with half): an empty temple, no medallions, six cards a run, about 11% of the tiles lost each time, every card placed as the page says. Half of them had the room by the first number, 9 in 10 by the second. The ranges come from how many cards are Paths: a third in Temple Solver's rules, about half by the wiki (poe2wiki.net, read 1 Jan 2027).

| Room | Half | 9 in 10 |
| --- | --- | --- |
| Corruption Chamber | 8 to 11 | 21 to 23 |
| Sacrificial Chamber | 6 | 16 to 19 |
| Alchemy Lab | 10 to 12 | 21 to 28 |
| Thaumaturge | 7 to 9 | 16 to 19 |
| Smithy | 9 to 12 | 18 to 25 |

The Sacrificial Chamber and the Thaumaturge assume a Sacrifice Room card every run once the Altar of Sacrifice stands. Nobody has counted how often it really comes. With one in a third of the runs (the same simulation, a third of the cards Paths):
Sacrificial Chamber 10 to 13 runs and 30 to 33, Thaumaturge 11 and 27 to 29.

They rest on the players' rules for which cards come and what is lost. Nobody has checked them against real runs. About 1 in 500 temples didn't have the room after 60 runs.
