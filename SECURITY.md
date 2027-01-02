# Is Rolls of Exile safe?

You run this on the PC you also do your banking on, so don't just believe us. Here is what the app does, what it never does, and how to check that.
The app has a page **Is it safe?** that says the same. A test makes sure that both name every website in the code.

## Download it only here

**https://github.com/Tooshort14/RollsOfExile/releases** is the only place where we put the app for Windows. It's free, all of it. A copy from any other site, a "cracked" or "premium" one,
or one in a file with a password isn't ours. Please don't start it. (A test version for Linux and Mac is in [a project of its own](https://github.com/Tooshort14/RollsOfExile-Linux-Mac/releases);
this page is about the one for Windows.)

## What it can do on your PC

| | Full | Safe |
| --- | --- | --- |
| Presses keys, clicks, moves the mouse | Yes, in a run you start or when you press its key | **Never.** The part that could isn't in the download |
| Looks at your screen | Only in a run, when you click **Find my orbs**, and for the Temple page. In a run: the light of the stash search in Fast mode, which cells of your stash or inventory hold something, and your Omens. For the Temple: as in the Safe edition. No picture is saved or sent | Only for the Temple page: one picture of the part of the screen where the game's window is, each time you press its key in the game or click **Read the screen**. What lies over the game there is in it, too. It is read on your PC and thrown away, never saved or sent |
| Uses the clipboard | Reads the items it copies, and puts texts on it | Reads it after your own key press or click, and puts replies and search texts on it for you to paste |

Both editions also:

- **hear your keys**, to know when you press one of the app's hotkeys, also while another window is in front. What you type in other windows isn't kept or sent.
- **read** the game's log file (for Sales and the Map tracker), your loot filter and Path of Building files when you ask for that, and the builds in the game's own build planner when you click **From the game** on Upgrades. Full also looks up your keys in the game's settings.
- **save** settings and logs in one folder: `%APPDATA%\PoE2Roller` for the exe, the app's own folder for the script version. While it runs, the exe unpacks itself into Windows' folder for
  temporary files. An update puts the new files in the old ones' place, with a small Windows script that then starts the app again. A loot filter goes where you save it; in Full, **Write filter** puts a new one into the game's filter folder.
- **start** Windows' own PowerShell to show a notification, and a second copy of themselves that does the damage check. Full can start itself again as administrator when you click that, and
  Windows asks you first.

They never read the game's memory and never change the game's files.

## Which websites it contacts

Like any website you visit, each one sees your internet address. The app's page counts how often it asked each of them. Buttons that open a website do that in your own browser.

| Website | Why | What it's told |
| --- | --- | --- |
| Path of Exile (pathofexile.com, poecdn.com) | The official trade site: price checks, what the Craft planner can start from, upgrades for sale, stat names, pictures. | What a price check, the Craft planner, Upgrades, the Waystone roller or the Tablets page's price list looks for (item type, base, stats, damage, defences, waystone tier, rarity, item level, the level your character has, highest price, league). |
| poe.ninja (poe.ninja) | Prices of currency, omens, essences and runes. | The name of your league. |
| GitHub (github.com, githubusercontent.com) | New versions of this app, and "Check my copy". | Nothing about you. "Check my copy" asks for the SHA-256 number of the app's file: its fingerprint, the same for everybody with that version. |
| pobb.in (pobb.in) | Only when you paste a pobb.in link. | The link you pasted. |
| Discord (discord.com, discordapp.com) | Only when you typed your own webhook in Settings. | Your alert: a hit, or a buyer with the item and price. |

The script version's starter also fetches the libraries the app needs from pypi.org (they lie on files.pythonhosted.org), and Python from python.org if you have none; for that it asks you first.
Both go into `%LOCALAPPDATA%\PoE2Roller`. The exe brings everything along.

## What we promise

- No ads, no miner, nothing else packed into it.
- No login. It never asks for a password, a login cookie or your email.
- We collect nothing about you. We have no server; GitHub counts how often a file is downloaded.
- It downloads prices, stat names and pictures from the websites above. A new version of itself only comes from our releases, only after you click, and only with the right checksum.

We can't promise that nothing bad can ever happen. Nobody can. That's why everything here can be checked, and the whole code is public.

## How to check your download

**1. Compare its number.** Each file on the release page has a SHA-256 number next to it, like a fingerprint. To see the number of your file:

1. Press the Windows key, type `PowerShell` and press Enter. A window opens where you can type.
2. Type `Get-FileHash` and a space. Drag the file you downloaded from its folder into that window and press Enter. (Without PowerShell: `certutil -hashfile FILE SHA256`.)
3. Compare the long number with the one on the release page. Capital letters don't matter. One other letter or number, and it isn't our file: delete it.

**2. Check where it was built.** Every version after 0.31.1 has a signed record on GitHub that says from which code and by which workflow each exe and zip was built. With
[GitHub's own tool](https://cli.github.com), in the folder of the file: `gh attestation verify RollsOfExile.exe -R Tooshort14/RollsOfExile`

**3. Ask the app.** **Is it safe?** > **Check my copy** does the first step for you and looks if GitHub has such a record (for the exe; it doesn't check the signature).
A fake app could show anything there, so when in doubt use the first two.

**What we check before a version goes out**, since the version after 0.31.1: nothing is published unless Windows Defender calls every file clean, and an AI agent that didn't write
the changes looks over them. What it found is in [docs/safety-review.md](docs/safety-review.md). That isn't an independent audit by a person.
Before that the scan didn't stop a release: 0.31.0 came out without a result because Defender wasn't running on the build machine, and 0.15.0's page said "threat found" where it hadn't scanned at all.

## When Windows or your antivirus warns you

The app has no signature that Windows knows, so Windows may say "Windows protected your PC". And programs that press keys (like Full) are sometimes flagged by a few scanners.
A warning can be a false alarm, but don't take our word for it: check your file as above, and leave your protection on. If your antivirus blocks the exe, take the zip: all of its code is there to read.

## The risk under the game's rules

Automating the game goes against Grinding Gear Games' rules and can get an account banned. Use the Full edition at your own risk.
The Safe edition is the lowest-risk way to use the app, not a promise: it reads the trade site like every price checker does, and Grinding Gear Games never confirms that any tool is allowed.

## Something is wrong?

Tell us in an [issue](https://github.com/Tooshort14/RollsOfExile/issues): what you did, what you saw, and which version you have. Only the newest version gets repairs.
Everybody can read issues, so leave out passwords, webhooks and account names. Did you find a hole that others could misuse? Then only write that you found one and in which part, not how it works,
and we'll find a way to talk about the rest.

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.
