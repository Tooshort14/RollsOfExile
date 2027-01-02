# Safety review of Rolls of Exile 0.33.0

- **Commits:** [v0.32.0...v0.33.0](https://github.com/Tooshort14/RollsOfExile/compare/v0.32.0...v0.33.0)
- **Reviewed commit:** `94d243745d778ce0ba5b42042dd7c2482502d459`
- **Date:** January 1, 2027
- **Who did it:** an AI agent (Claude) that didn't write the changes. It read the changes to the program since the last version before it came out (what it only searched stands at the end). This is not an independent audit by a person,
  and the changes were written with the same kind of AI, so both can miss the same thing. It says what was looked at, not that nothing bad can happen.

## What was looked for

- **What leaves your PC:** a test compares every website in the program with the list on the "Is it safe?" page and in [SECURITY.md](../SECURITY.md), and it passes. The app contacts no new website. It asks the trade site
  more than before: Upgrades mostly takes 3 to 8 requests for one place, and the new "Price them" on the Waystone roller up to 22. The app allows itself 26 in ten minutes. With a made-up trade site, and both asked seven times
  in a row, it never sent more than that. One button opens a page of Temple Solver, in your own browser.
- **Is what we say true?** "Is it safe?", SECURITY.md, the README and the list of what's new were compared with the code. The biggest change: the Safe edition now looks at the screen, for the new Temple page.
  Some sentences weren't exact or left something out. They are fixed (see below).
- **The Temple page and your screen:** the app takes a picture in one place in the code only, after you press the key with the game in front or click "Read the screen". It isn't written to a file and isn't sent. What the app
  keeps is your temple as text in `temple.json`: tiles, cards, medallions and your choices on the page.
- **Safe never presses, clicks or moves the mouse:** the test for that passes. Everything the Temple page uses from the rest of the app was listed and followed. None of it leads to a click, a key press or a mouse move.
  "Price them" and the other new parts of the Waystone roller are only in Full.
- **Words from outside** (items, names, build files, links, answers of websites) **can't become a command, a file path or a program:** the Temple page got about 4,000 damaged files of a saved temple, 1,600 layout codes
  and 370 made-up pictures. Nothing in them was run. The quick part that reads the pictures was watched at every step, and it never read or wrote outside of its own memory.
- **Updates:** that part of the app didn't change. A new version only comes from our releases, only after a click, and only with the right checksum. The tests for that pass.
- **What the download is built from:** one new library, quickjs-ng 0.18.0.2. It is fixed to one exact version, and its checksum is the one on PyPI, where it comes from. It runs the planner of the Temple page. Tried out: the planner's
  code finds no files, no network and no other programs in there. The planner is Temple Solver by HonorCodes. Its 25 files are the same as in the original project. The packed planner in the app was built again from
  the source and came out the same, except for the names of temporary folders in comments. The GitHub tools didn't change.
- **Private things:** all changes and their messages were searched for keys, mail addresses, folders with a user's name, account names and the names of players. None found. The new pictures show made-up things.

## Found and fixed

This review found these. They were fixed in commit f3d4252 (the first one also in e3056f9), and checked again after that:

- The Temple key also worked in other windows with a title that starts with the game's name, like a browser page "Path of Exile 2 - Wiki". The app would have taken a picture of that page. Now browsers, folders
  and titles with a dash after the name don't count as the game. A title that only has something behind the name does, because the Korean version may have one.
- We called it a picture of the game's window. It is a picture of that part of the screen, and what lies over the game is in it, too. The pages say so now.
- We said that the picture is thrown away, but the last one stayed in the app's memory for a while. Now its memory is given back as soon as it has been read.
- The list of what the trade site is told left out the Waystone roller, the damage and defences an item should have, the tier of waystones and the level of your character.
- "From the game" on Upgrades reads the builds you saved in the game's own build planner. Neither "Is it safe?" nor SECURITY.md said so.
- A small picture file made on purpose could fill your PC's memory when you opened it on the Temple page. Now the app looks at the size first and refuses pictures that are too large.

Other checks of this version found these:

- **The wrong orb (Full):** the Waystone roller and Transmute & Augment used any orb that lay at an orb's place. With a Vaal Orb there, a run could have corrupted a whole tab. Now they look at the orb's name before they use it.
  Fixed in commit 5e0bc94.
- **A hang:** the whole app could hang on the Temple page at some window heights, because the board and the scroll bar kept changing each other's size. Fixed in commit 7915f61. Then
  our tests on one of GitHub's Windows machines found a second loop: the page built itself again and again. Fixed in commit 9f1148d. Here both changes were only read.

Found and left as it is:

- Another program can still be taken for the game when its title is the game's name with a word behind it, like "Path of Exile 2 notes". Then the Temple key takes a picture of that window. It is read and thrown away like any
  other, and not sent. In Full, a chat button in the app could type its line there while the game isn't open.
- Custom route (Full) still only looks if something lies at an orb's place, not which orb it is. So check your positions before you start it.
- The script version's starter takes the newest quickjs-ng from PyPI, as it does with the other libraries. Only the exe files are built from fixed versions.

## What couldn't be checked

- Nothing was tried in the game or on a real Windows PC. The tests ran on Linux with stand-ins for the game, the mouse, the screen and the websites. The part that takes the picture of the screen and gives its memory back
  only works on Windows, so it was only read.
- The starter for Windows was only read. In the one for Linux the new part was tried with a stand-in for Python. The Mac one has the same lines.
- The code of quickjs-ng and the other libraries. Of quickjs-ng only the list of what it takes from Windows was looked at: nothing for the network is in it.
- Temple Solver's own 25 files were searched for ways out and tried with damaged input. They weren't read line by line.
- What is set on GitHub itself, like who may change the project.
- The costs, chances and plans: that's a check of its own. The tests themselves were only skimmed.
