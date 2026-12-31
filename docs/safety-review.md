# Safety review of Rolls of Exile 0.32.0

- **Commits:** [v0.31.1...v0.32.0](https://github.com/Tooshort14/RollsOfExile/compare/v0.31.1...v0.32.0)
- **Reviewed commit:** `6fa90600a9bb2aecff3c6fe861ff1b997bd7a74f`
- **Date:** December 31, 2026
- **Who did it:** an AI agent (Claude) that didn't write the changes. It read every change to the program since the last version before it came out. This is not an independent audit by a person,
  and the changes were written with the same kind of AI, so both can miss the same thing. It says what was looked at, not that nothing bad can happen.

## What was looked for

- **What leaves your PC:** a test compares every website in the code with the list on the "Is it safe?" page and in [SECURITY.md](../SECURITY.md), and it passes. No website is new. Two things are asked for the first
  time: the Craft planner looks on the trade site for half-done items by itself after "Find routes", and "Check my copy" asks GitHub for the signed record of your file. Both are on the list.
- **Is what we say true?** SECURITY.md is new. It was compared with the code, and so were the changed parts of "Is it safe?" and the README. Three sentences left something out. They are fixed (see below).
- **Safe never presses, clicks or moves the mouse:** the test for that passes. Safe has a Tablets page now, so each of its buttons was followed through the code, and so was the new box in the Craft planner. None of
  them leads to a click, a key press, a mouse move or a look at the screen. The Tablets page reads what you copied once for each time you press the copy keys, and only while it is open.
- **Words from outside** (items, names, build files, links, answers of websites) **can't become a command, a file path or a program:** item texts, links, build codes and GitHub answers made to cause harm were given to
  the new code. Nothing in them was run, and no link left the trade site. Item texts are only shown and read as text.
- **Updates:** that part of the app didn't change. A new version only comes from our releases, only after a click, and only with the right checksum. The tests for that pass.
- **What the download is built from:** the app's libraries didn't change. Each has one exact version and checksum. The GitHub tools that build and publish are fixed to one exact commit each. The job that builds
  can't publish, and the one that publishes builds nothing. A change that a stranger suggests gets no secret and can't publish anything.
- **Private things:** all changes and their messages were searched for keys, mail addresses, folders with a user's name and the names of players who don't want to be named. Nothing found. The two new pictures show
  made-up items.
- **After the first look:** two more commits (92c3529 and 35b5c36) changed only tests and our own working notes. They were read, too: nothing in the app changed, and one test now uses a stand-in for a slow
  calculation that other tests still run.
- **My shop** (47ea26b, 5b9a4d6, dcc4d8c, 6fa9060): by our own test, the trade site no longer shows a seller's shop without a login, and the app never logs in. So the page is hidden in both editions. This was
  tried with old settings: the app doesn't search for your shop any more, and the reprice key does nothing. Your settings, with the account name you typed, stay on your PC.

## Found and fixed

This review found these. They were fixed in commit 749f195 (the last one later), and checked again after that:

- We said that Full looks at the screen only for Fast mode and your Omens. In this version it also looks at your stash or inventory to skip empty cells. No picture is kept or sent, but you have to know it. Both pages say so now.
- The list of what the trade site is told left out the Craft planner, the rarity and the item level. SECURITY.md also didn't say that an update starts a small Windows script.
- Something could have been changed after this review without anybody noticing. Now the release stops when anything but this page and our notes (the folder `claude`) is different from the commit named above.
- The programs could be downloaded from the build's own page on GitHub before the virus scan was done. Now they are only kept there when a step fails, for three days, so that we can look at them.
- GitHub's automatic list of changes could have put other people's words on the release page. It's off.
- Some texts still said that My shop works, or sounded like a promise. Fixed in commit 5b9a4d6.

Found before this review and fixed in commit 76618e8: a build code made on purpose could fill your PC's memory. It was tried again here in five ways, and the app refused all of them.

Found and left as it is:

- An item text with tens of thousands of brackets would make the app hang for some seconds. Only the trade site itself could send one, not a seller.
- The check for changes after this review trusts the commit named above. Somebody who may change our project could write another one there. Nobody else can.

## What couldn't be checked

- Nothing was tried in the game, and for this review the tests ran on Linux with stand-ins for the game, the mouse and the websites. That includes how Full tells empty cells apart. We also ran the tests on one of
  GitHub's Windows machines. That isn't part of this review.
- By our notes, the new way to build and publish runs on GitHub for the first time with this version. Here the virus scan, the signed record and what "Check my copy" says about one were only read and tried with
  made-up answers.
- Whether the GitHub tools' fixed commits really are the versions written beside them. They weren't looked up.
- What is set on GitHub itself, like who may change the project.
- The code of the libraries and the GitHub tools wasn't read in this review.
- The costs and chances: that's a check of its own. The tests themselves were only skimmed.
