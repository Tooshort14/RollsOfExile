# PoE2 Roller: project notes (feature history, moved from the old CLAUDE.md on 2026-12-19)

A new Path of Exile 2 crafting helper. It keeps the look of the PoE1 PoE Roller
(github.com/Tooshort14/PoERoller) but is being built from scratch, because PoE2 crafting is very different.

**Before doing anything else, read `claude/roller-handoff.md`, then `claude/ui-style.md`.**
The handoff explains how the PoE1 Roller worked, the lessons learned and the policy decisions.
The style guide is the look to keep: colours, fonts, buttons, layout and wording.

## Where this project stands

- `poe2_roller.py` (v0.10.0, local only; v0.9.0 is the latest release) has these tabs (Chaos spam, Transmute &
  Augment, Craft planner, Search regex, Waystone roller, Stash scanner, Item check, Settings):
  - **Chaos spam**: right-clicks the Chaos Orb stack, left-clicks the item, copies it with Ctrl+Alt+C and repeats
    until 1-3 chosen stats (T1, or T1 or T2) are on the item, or a limit is hit. F9 start, F10 pause, F8 stop,
    mouse to a screen corner aborts. Stops on: match, max orbs, the item not changing (stall limit), wrong item
    type, non-rare item, no item text, no Chaos Orb under the orb spot (read before any click). Dry run moves the mouse without clicking. The waits are the player's (Settings).
    "Regex: choose stats..." opens `StatPicker`: item types in a collapsible side menu (open by default), the
    T1/T2 list with odds per Chaos Orb, up to 10 chosen stats (MAX_TARGETS), and a ROLL COST panel (simulated average, median,
    90% Chaos Orbs; Divine and Exalted cost from poe.ninja prices or typed ones). The main tab shows the estimate.
    The Chaos picker has a Chaos Orb tier (Orb/Greater/Perfect = added mod level 0/35/50) for odds and price.
    The Chaos picker's Fractured box takes "unknown prefix/suffix" or the exact mod: it fills one slot of its
    kind, blocks its mod group, and a target it blocks is reported as impossible.
  - **Transmute & Augment**: normal bases -> one Transmutation, then one Augmentation only when it can still
    complete the target (magic = 1 prefix + 1 suffix; PoE2 has no Alteration, so a base is crafted once).
    Bases: one item, inventory (12x5), stash tab (12x12) or quad tab (24x24), with a cell grid to pick cells.
    Stash and quad modes have 4 Transmutation + 4 Augmentation stacks (blank = unused); when an orb does not
    apply, the next stack is tried on the same base, and the run stops only when all are empty
    (top-left/bottom-right cell centres picked once). Orb tiers Orb/Greater/Perfect = min mod level 0/44/70 (Transmute, Augment) and 0/35/50 (Regal, Exalted, Chaos),
    a mod type's top tier never excluded. Stop on hit or keep going (hits marked green). Exact odds per base
    (`transaug_odds`), cost from poe.ninja orb prices. Empty cells are read once, quickly.
  - **Craft planner**: a route of steps (Transmutation, Augmentation, Regal, Exalted, Chaos, Annulment, Essence,
    Desecrate) with orb tier, omen (Sinistral/Dextral Exaltation, Greater Exaltation, Erasure, Annulment,
    Crystallisation, Necromancy) and repeat (once / until a stat lands / until done, max N). Monte Carlo
    (`poe2_tools.Planner`) on the Chaos spam tab's stats, base and item level: chance per try, uses per step,
    cost per try and per finished item from poe.ninja prices (Currency, Ritual = omens, Essences, Abyss) or
    typed essence/bone prices. Presets. Nothing is clicked.
  - **Search regex**: stash search text. Waystones/Tablets: the mod table with each type's bonuses
    (waystones, rarity, pack size, magic/rare, effectiveness), click to want -> avoid -> off, sort by a bonus,
    want any/all, minimum header totals (Item Rarity, Pack Size, Waystone Drop Chance). Gear: item type, click a
    stat for T1 or T2 / T1 only -> number-range regex on the shortest unique text. Character count vs a settable
    limit (default 250). Snippets are at least 4 letters, never across a number, and avoid common tooltip lines.
  - **Waystone roller**: Alchemy, Exalted Orbs up to 6 mods, and a Vaal Orb as ticked (no Chaos Orbs since 1 Jan 2027). Goal = the Search regex tab's choices for Waystones, mostly the ones to avoid. One item / inventory /
    stash / quad (own cell grid, shared corner positions), four stacks of each orb in stash modes. Skips corrupted, unique, unidentified, wrong item types.
    Header label names ("Item Rarity: +X%" etc.) are inferred: confirm with a real Ctrl+Alt+C waystone copy.
  - **Item check**: F6 copies the hovered item (no click) and shows each mod's tier (T# of N on that base),
    prefix/suffix, fractured/desecrated, open slots; optional popup at the mouse. "Read clipboard" too.
  - **Settings**: always on top, click/copy waits, start countdown, dry run, risk notice.
- `poe2_tools.py`: no-GUI logic for the regex builder (`num_ge`, `unique_snippet`, `stat_regex`, `MapMods`),
  waystone reading and goals, and the craft planner. `data/PoE2_mod_extra.json` (`tools/build_mod_extra.py`):
  mod names, desecrated pools per base, waystone (130) and tablet (86) mods with bonuses; checked against the
  owner's poe2db list (105 of 106 identical).
- `poe2_affixes.py`: loads `data/PoE2_T1_T2_affixes.csv` and matches copied item text. With Advanced Mod
  Descriptions on, a mod matches by its affix name (e.g. "Merciless" = T1 % increased Physical Damage on bows);
  the few names shared by two families on one item type also need the mod text to match. Without the headers it
  falls back to the mod text and the value ranges. Not yet tested against real PoE2 copy text: check the
  header format (`{ Prefix Modifier "Name" (Tier: N) ... }`) the first time it runs live.
- All PoE1 features and game data were removed. Do not port or rebuild PoE1 crafting features
  (map rolling and the rest are useless in PoE2); design each PoE2 feature fresh from the PoE2 wiki or game. The PoE1 code was removed from this repo's
  history (2026-12-06); it is in the PoE1 repo if a generic piece is worth rebuilding (Pick/Find, clipboard item reader,
  regex matching, hotkeys, updater).
- Data folder `%APPDATA%\PoE2Roller` (exe) or next to the script; config `poe2_roller_config.json`;
  launcher data in `%LOCALAPPDATA%\PoE2Roller`; exe `PoE2Roller.exe`.
- `data/PoE2_T1_T2_affixes.csv`: T1 and T2 of every rollable PoE2 mod, from the game data (1.0.0.2.8).
- `data/PoE2_mod_pool.json`: per item type, every released base by name (1,774; [DNT] placeholders and
  unique-only bases left out) with a group (armour type, spell element, Runeforged, Golden, jewel type), drop
  level and its own mod pool (prefix/suffix with item level and mod groups). Built by `tools/build_mod_pool.py`
  from the RePoE PoE2 export. Some item types have bases with different pools (Wands/Staves by spell element,
  Crossbows vs Cannons, Waystones, Tablets, Relics), so the pool always comes from the chosen base. PoE2's game
  files only say whether a mod can roll (weight 1/0); real weights are hidden.
- Roll weights (v0.8.0, owner's decision 2026-12-06): `data/PoE2_mod_weights.json` holds Craft of Exile's PoE2
  community estimates, imported by `tools/build_coe_weights.py` from their public `poec_data.json` (matched to
  game mods by affix, mod groups, level and value ranges: 7,852 of 8,012 estimated tiers). `ModPool` applies
  them per base (mods they miss get their type's median). Claws, daggers, flails, one/two-hand axes and
  swords come from the Craft of Exile beta (beta.craftofexile.com, data 0.5.5.5, keyed by game mod id; packed
  file merged with COE_BETA_EXTRA=path). Tablets and waystones have no estimates: equal tiers + warnings.
  Since 2026-12-14 the owner wants the weights in releases: the file is tracked in git, so the exe and the
  script zip built by the workflow include it. Without it the app falls back to equal tiers automatically.
- **1.0 data (game 1.0.0.2.8, RePoE export of 2026-12-12 20:05 UTC; 1.0.0.2.4 kept in /home/claude/data/poe2_1.0.0.2.4)**: CSV, pools and extra data are rebuilt
  from the 1.0 game files (`/home/claude/data/poe2_1.0/data`; the 0.5.5.10 files stay in `/home/claude/data/poe2`).
  Rebuild: `python tools/rebuild_data.py` (2026-12-21; fetches the game files itself, all builders in order). The
  /home/claude/... folders named in these notes were in an old Claude workspace and may be gone. Weights:
  `--weights poec_data.json`, with COE_BETA_EXTRA=path for the packed beta file.
  Every league also: update Appraise's built-in stat lists (`WANTED` and `WANTED_REV` in poe2_appraise.py; the owner asked for this
  each league, 2026-12-20). tests/smoke_appraise.py checks every listed stat can still roll on its item type.
  `build_tiers.py` (moved into the repo from work/tiers.py) adds the Category column and now keeps Traps; the
  Coin class (league material, unnamed mods) is skipped. New item classes: Tower Shields, Crest Shields, Targes,
  Traps. Weights now come from Craft of Exile's 1.0.0 file (main site, updated 2026-12-13), fetched 2026-12-14 through the browser pane on the owner's PC (the workspace can't reach craftofexile.com): only the parts the builder reads (bases, prefix/suffix modifiers, tiers) were packed, checksummed and saved as /home/claude/coe/coe10_compact.json and rebuilt into /home/claude/coe/poec_data_1.0.json (the 0.5.5.5 file stays as /home/claude/coe/poec_data.json). Rebuild with poec_data_1.0.json in the command above. Result: weights for shared mods are unchanged, 147 mods new in 1.0 now have estimates (was 9), rollable-mod coverage 95.3% (was 92.1%), fewer loose matches (ambiguous 1,775 vs 2,390). Still median: the new bleed/poison duration body armour suffixes, three-attribute (Armour/Evasion/ES) bases, cannon grenade mods. Tower/Crest/Targe use CoE's Str, Str/Int, Str/Dex shields; Traps, Charms, Flasks, Relics, Waystones, Tablets have no estimates. The game files still list the Stout
  Crossbow as released (patch-notes sites say it's no longer obtainable).
  Code: saved settings/stats survive renames: `CLASS_RENAMES` (Shields -> Tower/Crest/Targes) and
  `FAMILY_RENAMES` (weapon crit, caster spell damage, caster element prefixes) in `AffixData.family`, and
  prefix<->suffix moves; config item-type keys are migrated on load. A tier name the data doesn't know counts by
  the game's `(Tier: N)` plus an exact match of the stat's lines (`target_hit` known/ambiguous). Prices follow
  poe.ninja's current league unless the user picked one (`pick_league`, `league_manual`).
  Test: `tests/smoke_patch10.py`.
- **v0.9.0 (2026-12-14, owner asked for ideas 1-10)**:
  - Roll verification: `_read_result` copies after every orb until the text differs from before and two copies
    agree (up to Settings "Wait for a roll to show", `verify_ms` 1500); unchanged = not applied. Used by Chaos
    spam, Transmute & Augment and the Waystone roller; after F10 pause the item is re-read before the next click.
    `_copy_at` writes a unique marker and stops if the clipboard can't be written. Test: `tests/smoke_verify.py`
    (late copies, identical roll, hit on the last orb, stuck clipboard; fails on the 0.8.1 code).
  - Price check (Item check tab): `poe2_trade.py` downloads the trade site's stat list (api/trade2/data/stats,
    cached a week as `trade_stats.json` in the data folder), matches each mod line (local stats for weapons/
    armour), and opens trade2/search/poe2/<league>?q=<query> (with the item's base, `_base_type`; each stat >= `trade_pct`%).
    Checked live 2026-12-14 against the real list (api/trade2/data/stats, leagues "Conquerors of Wraeclast",
    "HC ...", Standard, Hardcore): texts have no "+" sign (matching ignores a leading sign); only some local stats
    say "(Local)"; some texts appear twice with no mark (local/global "#% increased Critical Hit Chance" =
    2375316951/587431675, "# to Spirit"...), so `find_all` returns every id and `build_query` puts them in a
    trade "count" group (min 1). The query was POSTed to api/trade2/search and accepted (200). Not checkable: the
    ?q= page itself (Cloudflare blocks the browser pane on trade pages). Test: `tests/smoke_trade.py` (real entries).
  - Craft planner: "Sells for" price -> worth it / not worth it per finished item; Reforge (Forgemark / Greater
    35+ / Perfect 50+: every non-target mod becomes a random fractured mod of the same kind; one material per
    mark) and Upgrade (Forgemark) (one target stat up a tier, fractured); both refuse items with a fractured
    mod; fractured mods are safe from Chaos/Annul/Whittling (`Planner.locked`). Materials per item type in
    `TL.FORGE_MATERIALS` (typed prices). New presets incl. three league routes. Assumption: a mark is replaced
    by the same affix kind.
  - Share codes: `TL.make_code`/`read_code` ("P2R1-P-..." plan, "P2R1-S-..." search, zlib+base64, ends in ~).
    Buttons on the Craft planner and Search regex tabs. Test: `tests/smoke_share.py`.
  - Setup wizard (`SetupWizard`, button on the Chaos spam positions card): Chaos / Trans&Aug / Waystone, one
    position per page with a 3 s capture. Test: `tests/smoke_wizard.py`.
  - Mac (untested on a Mac): `COPY_KEYS` Cmd+Option+C, Application Support data folder for a frozen app,
    `Start_PoE2Roller.command` (python.org Python, venv in ~/Library/Application Support/PoE2Roller), updater
    restarts through it; zip keeps its run bit. README_FIRST has the macOS permission steps.
  - Languages: not done. The RePoE export's stat_translations have empty text for every language (English too),
    and it has no client strings, translated class/base/mod names. Needs another source or real copied items.
  - Exe: README/README_FIRST lead with PoE2Roller.exe; the manual workflow now runs the smoke tests and also
    attaches the script zip. `make_release_zip.py` includes poe2_trade.py and the .command.
- **Run route (Craft planner, 2026-12-14, owner's idea 3)**: "RUN IN GAME" card. Positions per name from
  `TL.run_slots(steps)` ("Item", each orb with its tier, "Essence (step N)", each omen), stored as JSON in
  `pl_pos`. `_pl_run` walks the route on one item: before each use `TL.can_use(step, TL.item_state(text))`
  (same rules as `Planner.apply`: rarity, open slots, omen side, fractured mods can't be removed, corrupted)
  -> skip without a click; repeat Once / Until a stat lands / Until done (max N); `pl_max_total` cap. Omens:
  the omen stack is copied first (stop if it isn't there: an empty stack would let the orb go through without
  it), then switched on (see "Omens in Run in game"). After each use `_read_result`; unchanged = out of currency or
  wrong position -> stop. Desecrate/Reforge/Upgrade (`TL.RUN_BY_HAND`)
  set the pause and ask the user to do the step, Resume (F10) re-reads the item. Dry run: one look per step,
  no clicks.
- **Stash scanner tab (2026-12-14, owner's idea 5)**: inventory / stash / quad, shared corner positions, own
  `CellGrid` (sc_cells). `_sc_run` hovers and copies each chosen cell (quick copy, never clicks), skips a cell
  whose text equals the cell left or above (`TL.same_item`: big items read once), `AX.analyze_item` ->
  `TL.scan_row` (T1/T2 counts, open slots, best mods; keeper = rare/magic, item type filter `sc_cls`, at least
  `sc_min_t1` T1 mods). Results Treeview (sort by column, keepers only, Copy list tab-separated, Price check,
  double-click = Item check).
  Test for both: `tests/smoke_route.py` (fake game: routes, skips, omen order, empty omen stack, out of
  currency, by-hand pause, dry run, cap, scanner dedupe/keepers/no clicks).
- **v0.10.0 (2026-12-16, owner picked ideas 1,3-9; local, not pushed)**:
  - Game 1.0.0.5 (RePoE export 2026-12-17 06:33 UTC): rollable item mods identical to 1.0.0.2.8 (1,590, no
    changes); only the Upgrading Forgemark materials were renamed: `TL.FORGE_MATERIALS` 4th entries are now
    Sanguar Resin / Thread / Oil. The data files were not rebuilt (nothing in them changed).
  - Game 1.0.1 (export 1.0.1.1.2, 2026-12-24 01:30 UTC; in 0.20.0): all data rebuilt. New: 22 ring and amulet value ranges, two amulets,
    two essences (rows from poe2db in `PoE2_essences_raw.json`), Eldra's mods on shields and foci, two mods and two Bloodmark stats on
    sceptres, runeforged daggers, swords and a crossbow, lich tags on dagger, sword and trap mods. `tools/patch_weights.py` puts GGG's
    announced drop-rate changes on Craft of Exile's weights, once per patch. The source names a new version (version.txt) before its
    files exist (exported-version.txt): `rebuild_data.py` stops until both agree. A Bloodmark stat that shares its name with another
    stat of its item type is called "blood:..." (block chance on shields; the planner would have made the Well of Souls' one).
    Compared with poe2db's 1.0.1 pages for ten item types: no difference in rollable mods. Not tried in the game: the new items.
  - Report a problem (Settings): `TL.problem_report` (version, PC, settings minus `REPORT_SECRET_KEYS`/webhooks,
    last 150 log lines, last item) -> clipboard + `problem_report.txt` + `TL.issue_url` new-issue link.
  - Run route on a grid: `pl_where` single/inventory/stash/quad, `CellGrid` `pl_cells`, shared corner positions,
    `pl_stop_hit`. `_pl_one` crafts one item and returns hit/end/empty/wrong/fatal; `_pl_run(cells)` loops:
    empty or other item types are skipped, fatal (out of currency/omen, limit, a different item) stops the
    whole run. No "Item" position on a grid (`_pl_slots`).
  - Craft log (`poe2_craftlog.py`): `_read_result` (wrapper around `_read_result_raw`) logs every orb read-back
    with `self._use_ctx` = (tool, currency) set by each tool just before its click -> `craft_rolls.csv`
    (mods after, mods added). Runs (`_clog_start` at launch, `clog.end_run` in the done handlers) ->
    `craft_runs.csv` with the estimate (Chaos spam `_est_mean`, route `_pl_last_mean` = uses per finished
    item). Settings card: real uses per hit vs estimate, Copy summary, Export mod counts
    (`craft_mod_counts.csv`, for weights), Open folder, Clear. Setting `craft_log`. Dry runs are not logged.
  - Alerts (`poe2_alerts.py`): `event_of` hit/end/None (never on "Stopped by you" or dry runs), `alert_when`
    Hits only / Hits and stops, `alert_sound` (winsound / afplay), `alert_toast` (PowerShell WinRT toast with
    PowerShell's registered app id / osascript), `alert_discord` webhook (Discord URLs only). Test alert button.
  - F7 (`HOTKEYS["price"]`): `check_hovered(price=True)` -> Item check + `price_check()`.
  - Stash scanner: name column; "Search text" (`TL.keeper_search`: keepers' item names, best first, within
    `rx_limit`); "Price check keepers" (`price_check(texts)`: one trade search per keeper, up to 10,
    `PRICE_GAP_S` 2 s apart).
  - Check market (Craft planner): `TR.TradeClient` (api/trade2 search + fetch, User-Agent
    "PoE2Roller/<ver> (+github)", min gap 1.5 s, follows X-Rate-Limit-Ip/-State, 429 -> `RateLimited`),
    `TR.base_query` (normal base, ilvl min), `TR.finished_query` (made-up rare with each target at its lowest
    accepted tier's lowest roll via `tier_line`; need < stats -> `any_of`, see "What the trade site compares"), `TR.to_chaos` (chaos /
    divine via chaos_per_div / exalted via ex_per_chaos / other orbs via orb_prices), `price_summary` (average of
    the 5 cheapest). Fills Base price and Sells for and simulates again. Request formats checked live in the
    browser pane 2026-12-16 (search 5/10 s, fetch 12/4 s limits); whether Python's own requests pass the
    site's Cloudflare check is only known from a live run on the PC.
  - Tests: `tests/smoke_v010.py` (30), `tests/smoke_route.py` now 30 (grid runs, craft log rows; the fake game
    writes realistic normal/magic/rare name lines).
- Both stat pickers have a searchable Base dropdown (`BaseMenu`: search box, collapsible groups open by default)
  at the top; only stats whose mods are in that base's pool are listed, and chosen stats that can't roll there
  are dropped.
- Prices: poe.ninja `/poe2/api/economy/leagues` and `/exchange/current/overview?league=..&type=Currency`
  (primary currency is Divine; `primaryValue` per currency id). core.items names only chaos/divine/exalted;
  other lines are known by id (`perfect-chaos-orb`, `transmute`, `aug`...): see `ninja_name`. Fetched only on the button.
- Updater (`poe2_update.py`, v0.7.0+): on start (Settings: "Check for updates", on by default) and with
  "Check for updates now", it reads `api.github.com/repos/Tooshort14/PoE2Roller/releases/latest`. A newer tag
  shows a bar with Update / What's new / Later. Script version: downloads the release's `PoE2Roller-<ver>.zip`
  (checks `<zip>.sha256` if attached), backs up the files it replaces to `backup_v<old>/`, writes only app files
  (`poe2_*.py`, `data/*.json|csv`, launcher, readmes; never the config), and restarts through the launcher.
  Exe version: downloads `PoE2Roller.exe` and swaps it like PoE1. 404/no release = quiet.
  The helper that swaps the exe, and the launcher, are started from their own folder by their bare names (`_start_bat`): "cmd /c" and a batch file
  can't take every path. Up to 0.23.0 the app closed after an update and never came back from a folder with ( ) & in its path, the exe also not with
  umlauts, Korean letters or % (found by the PoE1 scout, repaired 25 Dec 2026). The updater of the OLD version does the update: such a player has to
  download the first repaired version by hand. `tests/window_update.py` tries it with Windows' real cmd and PowerShell.
  Any restart of a packed copy needs `UP.fresh_env()`: with the closing copy's own surroundings the new one uses the folder that the old one deletes, and
  crashes ("Load" of a profile did that in the Windows exe up to 0.23.0).
  Release steps: bump APP_VERSION, commit, push: the workflow builds and publishes v<ver> by itself (see
  Standing rules). The repo must be public.

## Standing rules

- After every change to the app: close the running PoE2 Roller, copy the changed files to the owner's PC
  (`Desktop\poestuff\PoE2Roller`), and start it again with `Start_PoE2Roller.bat`. Don't wait to be asked.

- GitHub: github.com/Tooshort14/PoE2Roller (public, created 2026-12-06; v0.7.0 released by the owner).
  The owner decides every push: on 2026-12-14 they had v0.9.0 published and then one more push (10:58,
  "only push and update this single time"). Commit locally only; push or release ONLY when the owner says so
  for that change. The build workflow runs on each push to main: always the smoke tests; when APP_VERSION
  has no release tag yet it also builds the exe + script zip (with weights) and publishes v<APP_VERSION>,
  which the in-app updater offers to everyone. So an approved release = bump APP_VERSION, commit, push.
  Push with `git -c push.negotiate=true push origin main`; check runs with `env -u GH_TOKEN gh api ...`
  (REST only).
- Players can set every delay themselves (owner, 2026-12-23). Keep the plain at-your-own-risk notice.
- Any feature that clicks in the game needs an emergency stop hotkey (PoE1 used F9/F10).
- New screens follow `claude/ui-style.md`: use `_tab`, `_card`, `tipped`, `InfoIcon`, the button styles.
- Smoke-test with stubbed tkinter before any live testing.

- Owner keeps Chrome open on the other monitor. Before any screenshot of the PC, check Chrome is in the granted apps (view-only) so it is not hidden; never click, type in or close it.

## Overnight build, 2026-12-17 (v0.11 work, NOT pushed; owner approves each push)
Owner asleep; asked for features 1,2,3,4,5,7,8,9,10,11,12,13,14,16,17,18,19,20,21,22,23,24,26 + virus scan + a tidy UI
("organized, color coded, space, not a vomit of text"); check every new window for cut-off/ill-fitting text.
- Done: sidebar `SideNav` (stands in for ttk.Notebook; sections in NAV_SECTIONS/NAV_PAGES), `_head()` page headers,
  section-coloured card titles (`Title.<sec>.TLabel`), two-column Settings, `--shots DIR` layout check mode
  (run_shots), release virus scan (tools/virus_scan.py since 30 Dec 2026; VirusTotal needs repo secret VT_API_KEY).
- PC test rig: C:\Users\Bmo\Desktop\poestuff\claude_test\ — dev\ (dev copy + owner's config copy), watch.bat
  (minimized watcher; drop go_shots.txt -> screenshots in shots\, go_app.txt -> start dev app, stop.txt -> quit).
  Owner's real install (poestuff\PoE2Roller) untouched until the end. Dry run on for any in-game test.
- New features go in new modules (poe2_prices, poe2_clientlog, poe2_market, poe2_calib, poe2_automation...) and
  new sidebar pages; keep text short, details in InfoIcon/Tooltip.
- Progress 2026-12-17 15:48 (owner paused the list): done 1,2,3,4,5,7,8,9,12,16,17,18,19,20,21,22,23 (+ virus scan,
  layout). Code-only so far for 19-23 (Craft queue, Stash tools): not yet tried in the game. Left: 24 (more route
  steps), 26 (quick sell), 10, 11, 13, 14, live tests. NEW owner request (later): the app "looks like a basic
  Python app" -> a real visual overhaul. Owner is playing League: don't take over the PC until they say so.
- 2026-12-17 ~16:50: every listed item is coded and smoke-tested (tests/smoke_v011.py 69, smoke_market 18,
  smoke_clientlog 22). New since 15:48: Fracturing step + preset, Quick sell, Profiles, Loot filter (poe2_filter),
  Build page (poe2_build, PoB2 import + gear comparison on Item check), Game languages (poe2_lang: trade-site word
  lists; mods/rarity/ilvl by stat id; item types and bases taught once by the user because the language lists are
  sorted differently). Live-checked on the PC: layout at 1300x940 and 1240x800, calibration, currency tab map,
  F7 price popup (unique). Not live-tested: Craft queue, Stash tools (owner's inventory is empty), Sales/Map tracker
  in real use, languages in a non-English client. Still open: the visual overhaul (task: "looks like a basic
  Python app"). APP_VERSION 0.11.0: released 2026-12-17 on the owner's go (19:15). 0.12.0 (My shop + error-message fix) released 2026-12-17 21:58 on the owner's go.
  0.13.0 (Vaal, craft odds window, Safe edition) released 2026-12-18 on the owner's go.
  0.13.1 (layout fixes, ranges low to high, Omen of Corruption removed) released 2026-12-18 14:28 on the owner's go.
  0.15.0 (crafting companion: What can still roll, Waystone check, luck card, GGG notice, removals) released 2026-12-20 on the owner's go.
  0.17.0 (Build crafter: tier floors, stats box, craft vs buy, save-up; Appraise; chaos spam copy-key and empty-stack
  fixes; trade prices count sellers; error log) pushed 2026-12-21 on the owner's go.
  0.17.1 (up to 10 stats in Chaos spam and Transmute & Augment, Add all shown, Stop at respects mod groups) pushed
  2026-12-22 on the owner's go.
  0.18.0 (My regex on the three rollers; costs, item rules and old prices put right; nothing cut off with display scaling)
  pushed 2026-12-22 on the owner's go, after the runs with real orbs.
  0.19.0 (Forgemaster's Bench; orb held with Shift; own click delays; T1 of rune stats, missed clicks, omens in Run in game,
  late server answers, counts) pushed 2026-12-23 on the owner's go, after the runs with real orbs and omens.
  0.20.1 (non-Latin keyboards; keys on Shift or Shift + Ctrl; clearer messages) pushed 2026-12-23 on the owner's go, after runs with 10
  Chaos Orbs.
  0.23.0 (Upgrades page with the arrow and Keep it; right price questions for speed, accuracy and items copied without details; full cells that
  looked empty) pushed 2026-12-25 on the owner's go, after tries in real windows on GitHub's Windows machine.
  Its first build stopped in the window tests (the build machine's small screen), so it was built by hand (workflow_dispatch) from the branch windows-test: main plus one
  commit that only changes the test setup. That commit goes to main with the next push.
  0.14.0 (step-by-step Craft planner: desecration, Forgemarks, Bloodmarks, Arcane Flux, upgrades, live base prices,
  faster Find routes) released 2026-12-19 on the owner's go.
- 2026-12-17 evening, after v0.11.0 (not pushed): **My shop** page (Trade & Maps, `poe2_shop.py`, test
  `tests/smoke_shop.py` 37). Owner asked for Ange price help; the unattended timed price drop was refused by the
  owner's choice ("leave out the bad thing"): never add it. Reads the trade site only: `my_query(account)` (status
  "any": offline merchant listings show; "online" returns none), fetch gives explicitMods as dicts
  (description with [tag|text] markup, hash "stat.explicit.stat_N"), listing.stash x/y 0-based, indexed time.
  Compares with "securable" (instant buyout) listings from others, own account left out; undercut / not selling
  (stale hours) / gone = sold alerts via AL.send once each (ShopState in shop.json; one empty answer ignored).
  Suggested price: whole number in the same currency, never below half, under 1 Chaos not watched. Reprice key
  (HK action "reprice", one key = one item, owner confirms in game): Ctrl+click item (stash/quad calibration grid)
  + Ctrl+A, Ctrl+V the price. NOT live-tested in game (Ange's panel position and the price box focus are
  assumptions). Live-tested against a public shop on the trade site: works, ~3 s per comparison.

## Two editions (owner's decision, 2026-12-18; local until the owner says push)
- `poe2_edition.py`: EDITION "full" (env POE2ROLLER_EDITION=safe only for tests) or "safe" (the Safe builds
  write a one-line file). `SAFE` in poe2_roller.py: pyautogui is never imported, `AUTO_PAGES` (Chaos spam,
  Transmute & Augment, Waystone roller, Craft queue, Stash scanner, Stash tools) are built but hidden
  (SideNav `hidden`), `_no_input()` guards every run/test/wizard/reprice/quick-sell entry, the low-level input
  functions raise RuntimeError, hotkeys only do Item check / Price check / Craft odds and read the clipboard
  (`_clipboard_item`: the player copies with Ctrl+Alt+C; owner chose "the app never presses a key at all"),
  Sales replies and My shop prices go on the clipboard (`_chat_copy`, `_shop_copy_price`), the planner hides
  its RUN IN GAME card, Settings hides clicking, calibration, craft log and run alerts.
- `tools/check_build.py` stops a build when a part is missing in one of the four downloads (25 Dec 2026; the idea is PoE1's 52eb1f7): it follows the imports from
  poe2_roller.py and the data files the code names, so nothing has to be listed any more, also in `make_release_zip.py`. It also refuses a file that the
  updaters out there (0.21.0 to 0.23.0) wouldn't take, and the other edition's parts; `--start` starts the app from a zip. Why: the zip after 0.23.0 lacked
  poe2_lang_mods.py, which only poe2_lang imports, and wouldn't have started; the old test only looked at what poe2_roller.py itself imports.
- The loot filter in Safe (owner, 25 Dec 2026, as in PoE1 cebcd70): "Save filter..." asks where to save the copy and never suggests the game's folder;
  nothing goes there unless the player picks it. Full writes it there itself, as always. Why: GGG is against programs that touch the game's files, and it
  isn't clear whether a loot filter counts. "Is it safe?", the readmes and the note in Settings say so.
- Any NEW feature that clicks, types or moves the mouse must be guarded the same way and added to
  tests/smoke_safe.py (it plants a recording pyautogui and fails on any input in Safe).
- Releases: PoE2Roller.exe + PoE2Roller-<v>.zip (full), PoE2Roller-Safe.exe (built with --exclude-module
  pyautogui...) + PoE2Roller-Safe-<v>.zip (`make_release_zip.safe_file`: edition file, requirements and launchers
  without pyautogui). The updater takes only its own edition's files (`UP.ASSETS`). Same data folder and config.
- Discord posts (owner): the top with both editions and all links stay as they are, only the patch notes change, under 2,000
  characters. Credit every player whose idea or report is in the version, as @name (23 Dec 2026). So far: silverion (Appraise,
  My regex, Forgemaster's Bench), Tromboli (stuck Alt video, up to 10 stats), Hoody (T1 of rune stats, orb held with Shift),
  Criket4sv (Russian keyboard, 0.20.1).
- PC test windows: the owner works on the MAIN monitor. Test/screenshot windows must open on the LEFT side of the
  second monitor (above the main one: work area x -828..4292, y -1440..0). claude_test\mon.py prints the spot
  (-798,-1410); run_shots.bat sets POE2ROLLER_SHOTS_AT from it (run_shots and the shot scripts use R.SHOTS_AT) and
  starts its console minimized. Never open test windows at +40+40.

## Craft planner rebuilt as a step-by-step guide (2026-12-18, v0.14 work, local until the owner says push)
- `poe2_guide.py` (no GUI): Goal = groups (must have / any K) of Want (side, family, accepted mod ids = the N best
  tiers the item level allows, `make_want`). `Policy.next_action(item)` decides the next step from the item
  (orb tiers, side omens, fix annul/chaos/whittle, magic miss = new base or annul, essence, perfect essence/alloy,
  Hinekora's Lock, seed "hard" = the hardest must-have stat on the magic base first). `simulate` plays it like a
  player (bad bases put aside, cost counts everything; work caps), `best_routes` = cheapest / safest (90% cost,
  give-ups count as endless) / simplest (fewest currency kinds); `same` flags when one route wins twice.
  `guide()` writes the steps (hit/miss branches, step 2 says where each stat goes), `advise()` = live helper.
- Data: `data/PoE2_essences.json` (`tools/build_essences.py`, poe2db tables in `data/PoE2_essences_raw.json` + RePoE
  mods.json). Mechanics reference with sources: `docs/crafting_mechanics.md`.
- App: page "Craft planner" (`_build_guide_tab`, `_g_*`), the old planner is "Custom route" (Run in game kept).
  StatPicker mode "guide" (up to 10 stats, Must have / Any of, depth T1/T1-T2/T1-T3/any). Paste item (copied item or
  stat lines -> goal), Paste stats + number-proof search in the picker (`AffixData.families_from_text`).
  `GuideHelper` window polls the clipboard (Safe-edition friendly). Omens only used when poe.ninja prices them
  (setting g_all_omens). `_refit_page`: ScrollFrame doesn't resize when a page grows after build; call it.
- Fixed with it: Greater/Perfect minimum modifier levels (Transmute/Augment 44/70, Regal/Exalted/Chaos 35/50).
- Tests: `tests/smoke_guide.py` (75). PC check script: claude_test\guide_shot.py + guide.bat.

## Planner: desecration, Forgemarks, live base prices (2026-12-18 night, local until the owner says push)
- Desecration model, Forgemarks (Reforge step), Fracturing Orb, essence-only stats: see docs/crafting_playbook.md
  section 4 and poe2_guide.py docstrings. Policy._hardest ignores stats Exalts can't roll (a Well of Souls stat was
  picked as "hardest": KeyError in the base lookup and restart loops with seed "hard").
- Live base prices (`App._g_trade_bases`): trade queries use status "securable" (instant buyout; "online" finds
  almost nothing because merchant tabs are offline). Lookups: white at the chosen item level, white at
  `GD.needed_ilvl` (same odds, cheaper wins), white at `GD.lowest_ilvl` (worse odds; if under half the price a full
  route is worked out on those bases = card L, `R["lowil"]`). Magic and rare bases that have some of the stats: see "Start from a better item". The value
  the lookup fills in is kept in setting g_base_auto so it is refreshed, never treated as typed.
  `_g_best_key` = cheapest of A/D/L (essence card excluded: it may accept a lower tier); picked first, marked.
- Careful with the trade site: more than 30 requests in 10 minutes lock the address out (see "The trade site's hidden limit").
  Find routes asks at most 3 questions (6 requests) and "Start from a better item" 5 (10, 12 when the site refuses the large ones), and no price twice within ten minutes. The white base's price only counts when every question it depends on was
  answered: 500 ex at item level 82 says nothing when the level that is enough wasn't asked (it was used as the price until 25 Dec 2026).
- Picker: base menu picks on press; the stat table now needs press+release on the same row (was a click-through).
  `_keeps` keeps Well/essence stats on a base change. Tooltips don't show when something covers their widget.
- PC restart script (claude_test\restart_live.ps1) posts WM_CLOSE to every visible app window, dialogs first, then
  "PoE2 Roller*" (CloseMainWindow hit the open picker and the app had to be forced).

## Craft for profit (2026-12-19, local until the owner says push)
- Page "Craft for profit" (Market, `_build_cfp_tab`, `_cfp_*`), engine `poe2_profit.py`, starter list
  `data/PoE2_profit_ideas.json` (43 crafts, checked against the data), test `tests/smoke_profit.py`.
- Pricing rule: instant-buyout rares with every crafted stat at its lowest accepted tier's floor; one price per seller;
  average of the 3 cheapest sellers; 4+ sellers = solid, else one stat dropped = rough, else thin (hidden unless asked).
  A stat the trade site can't search = not priced. Jewellery and caster weapons are priced across every base of the
  type (category ids from api/trade2/data/filters, checked 2026-12-19); the craft uses the cheapest listed white base.
- Up to 4 crafts per click (about 3 searches each). Build links: pobb.in, poe2db, pastebin (poe.ninja refused).
- Live run 2026-12-19 (owner's prices): MS+life+fire boots, life+fire+cold ring, +spell levels wand all priced from
  20 sellers and all big losses (rings sell ~5 Ex, cost ~69 Div): three exact T1/T2 stats cost far more to craft than
  the market pays. The starter list needs crafts that pay; not found yet.
- Roll weight calibration (2026-12-19): Craft of Exile's estimates made top tiers 10-20x rarer than low ones on
  weapon/caster stats (bow 2xT1 cost ~13,000 Div vs 113 Div market). `data/PoE2_tier_calibration.json` + `AX.flatten_tiers`
  raise the ratio between a family's tiers to a power (default 0.35, measured families their own), keeping each family's
  total weight. Measured from counts of listed rares at item level 82+ (searches only), with boots movement speed and
  gloves attack speed (even weights) as the listing-bias control. After: bow ~104 Div vs 113 market. Common rares
  (rings, boots, wands) still cost far more to craft than they sell for: drops flood those markets.
- Trade site limits seen 2026-12-19 (X-Rate-Limit-Ip): search 5/10s, 15/60s, 30/300s, 600/6h; penalties 60s, 300s,
  1800s, 3600s. Fetch: 12/4s, 16/12s, 50/300s, 1000/6h. There is a tighter one that no header shows: the next heading.

### The trade site's hidden limit (worked out 25 Dec 2026 on the owner's PC)
More than 30 requests in 10 minutes, searches and fetches together, counted per internet address (his browser counts, too): then every request gets 429 with only
"Retry-After: 600", so ten minutes of nothing, in his browser as well. The X-Rate-Limit counters are at half of their limits then.
- How it was worked out: 228 requests of one night with their times and four lockouts. Counted Cloudflare's way (the requests of this window, plus those of the window
  before times the share of it that is still in reach) with windows of 600 s, all four lockouts are above 30 (the lowest 30.9) and everything else is at 30.03 or less.
  Windows of 300 to 900 s were tried: nothing else fits. The windows began at about minute x9:03 that night; it can be another minute for another address.
- How fast they come doesn't matter for this one: 14 item requests in a row within 20 seconds went through (05:44), 21 requests in 30 seconds, too (03:40).
- The first theory of that night, "30 in 5 minutes" with a brake of 26 in 300 s, held for an hour (32 in 6 minutes, 49 in 12) and then failed: 26 requests, 8 minutes of
  nothing, 12 more: locked out. So don't trust a limit because nothing happened for an hour: count all requests against all lockouts.
- `poe2_trade.Brake`: at most 26 in 600 s, counted for the worst moment a window could begin. One for the whole app (`BRAKE`), whatever client a page makes. 26 at once,
  a break of about ten minutes, then one every 23 s: 50 requests take 19 minutes, 100 take 40. tests/smoke_trade.py lets players use it for 48 made-up hours against a
  site that counts like that; with the first numbers they get locked out.
- `TradeClient.patience` 90 s: a price check of one item says "try again in 8 minutes". `patient(stop, room)`: a long list waits until stop() says so and leaves `room`
  requests for a price check in between (Net worth and Build crafter 6). The sidebar shows "Trade site: waits 4 min 10 s" on every page. `book(n)`: a check that needs n
  answers to say anything (Appraise 9) is refused at the start instead of half way.
- `_open_url`: a search opened in his browser counts as two (`Brake.opened`), and he is asked before one that could lock him out (`risky`). By hotkey (F7 with "also open the
  trade site") it stays closed and the note says why.
- `trade_at` in the settings: the times of the last 20 minutes, because the site doesn't forget when the app is started again.
- Requests are the scarce thing: `prices`, `listings` and `items` remember their answers for ten minutes (`Brake.known`, for all pages); searches for something to buy
  (`entries`, `search`) are always asked. A price takes 2 requests, Net worth 2 for each unique (it was 4), Appraise 9, My shop 1 for each ten listings plus 2 for each comparison.
- **The trade site refuses every search for a seller without a login** (31 Dec 2026, a player on 0.31.1: "Shop check failed: Query is too complex"; tried in the owner's Chrome with `credentials: "omit"`). With the
  `account` filter it's a 400 "Query is too complex ... Logging in will increase this limit", with or without sort and status, for a made-up and a real name, with and without the #number. The same search went through
  logged in, and searches without a seller went through at a cost of 45 and 95 at the same minute. It worked without a login on 17 Dec. So My shop can't read a shop. The owner had it hidden the same day (0.32.0):
  `CLOSED` in poe2_roller.py keeps it out of the menu, the hotkeys and the timer, built and with the settings. When it comes back: take it out of `CLOSED`, and bring back its part of the guide, README, README_FIRST,
  SECURITY.md and `poe2_trust.SITES` (all in the commit that hid it). `_shop_shut` then says what's wrong and offers the browser. Idea: read the shop from the game (Ctrl+C has the price as "Note: ~b/o" elsewhere; not seen for Ange yet). The app never takes a login or a session cookie. 0.31.1 only fixed the comparing after that. Lesson: try the first request on the real site, too.
  Seen there: searches are limited to 5 in 10 seconds, 15 a minute, 30 in 5 minutes (then 30 minutes shut out) and 300 in 6 hours.
- My shop and the size limit (a player, 30 Dec 2026: "Shop check failed: Query is too complex"; 0.31.1): it asked past `_find`, so one rare stopped the whole check. Now `SH.market` asks through
  `entries` like every page. "Any 5 of these 6" can't be made smaller, so then it asks for 5 fixed ones (`TR.rarest`: all but the commonest). When nobody knows what one like his costs, a worse one's
  price isn't used, and no lower price is suggested ("hard" in shop.json). Seeing only a part of what fits is no reason to look at worse ones
  (the check before the release: 450 suggested for a 900 one). `fits` looks at a group's own stats also when the site has to judge another one in it; until 0.31.0 it let everything through then. Tried on the site without a login: six stats (105) refused, up to 100 taken (it was 50 on the 29th: the site changes it, so `ROOMS` are tried from the top); a unique's name and an empty filter list cost 5 each.
- What wasn't asked is unknown (number check of 25 Dec 2026): not 0 sellers, not "nobody sells it", not OK, not "Not worth it". tests/smoke_limits.py and the tests of each page.
- The same for what was asked but can't be read: listed only in a currency without a rate is "no price that can be read", never "nobody" (Appraise, My shop, Net worth, Prices, the
  Craft planner's white bases, Custom route).
- Appraise: when one way to finish an item doesn't pay and the other is unknown, the item is unknown (`finish_order`: unknown before "Not worth it").
- Craft planner: `_g_base_div(R, res)` is what one base of a route costs, the price the route was worked out with (white, part-done magic, or the lower item level). The steps, the
  shopping card and the live helper's luck card take it from there, never from the box: the box could still show the last base's price. A step with something unpriced: "at least".
- Net worth: nothing priced is "unknown" and isn't saved as a snapshot; uniques from one or two sellers are "rough"; another league: the uniques' prices are forgotten.
- The scanner's "best three" need up to 27 questions: the last one waits (`patient()`), it isn't refused.

### What the trade site compares, and how the app asks (25 Dec 2026)
- One number for each stat of an item: the sum of its mods. 33% and 81% increased Energy Shield are one line there with 114%. A fractured, desecrated or crafted mod is a line of its own, with an id of its own
  kind (771 saved real listings). Written as the game copies them, 752 of those find themselves with the app's search at 100, 90, 85 and 50%, by the number that is shown.
- The game rounds what it counts per minute: flask charges of 0.37 are 22 a minute, 0.3667 (their tiers are exactly 18-21, 22-25, 26-29 and 30-33 a minute). `_total` counts half of the last digit less, so no
  search asks for more than the item has. For whole numbers "90%" rounds down, so +3 to Level of all Melee Skills asks for +2 (84 of the 771 have such a line): an open question for the owner.
- "Any 2 of these 3 stats" (Check market, `any_of`): as good is an item whose numbers reach what some two of them give together. One count group can't say it when stats share a line or have two: 155% increased
  Physical Damage counted for itself and for the mod with 65% and accuracy, and the finished item looked cheaper than it is. Now several groups that all have to hold: each lets every way to have enough through,
  and together they stop every item that just misses them all. Of the one-line stats a group has all, or all but k (then once for each choice); with all or none, two kinds of one stat together couldn't be
  asked for in 1 of 60 random choices.
- That gets large when many stats share lines. From `MOST` (20 groups and filters) on it gives up ways, and the page says how many: a good item can be missed, a worse one is never found. It has all ways in about
  95% of random choices of 3 or 4 stats that like to share lines, 62% with 5 or 6, 40% with more; for 3 to 6 stats what it keeps is within 1% of the best possible (compared with an exact solver). Knowing
  which stats fit on one item together would bring 1 to 2% more: left out. The whole call takes 0.09 s at worst (65,000 random choices; it was 2.6 s in a first version).
- The first refusal ("too complex") sets the limit to `SMALLER` until the app is closed, and the next click asks the simpler question. No question is asked by itself.
- A stat the site doesn't have never makes the question easier: `finished_query` gives no query then, and the price is unknown. 89 of the 1,344 stats a player can choose have no line in the site's list; 47 of them
  are there in other words (`StatIndex.other_words`: "35% reduced Attribute Requirements" in 27 item types, "Loads 2 additional bolts"). Keep it on the Upgrades page uses those, Check market and the price check don't.
- A magic item's base (`_base_type`): copied with details it's what is left of the name without its mods' names, else the longest known base in it. The sentence above the name of an item his character can't use
  took the base away from rares, too.
- Not known, a few searches on the owner's PC would tell: where the limit without a login lies (9 filters in two groups beside 8 of its other ones is the largest with an answer), whether one group may have the same
  stat twice (Exiled Exchange 2 does that for Mageblood, with 1, 2 and 3 as minimum; these searches would be a quarter smaller), and whether the site compares the shown number or the exact one.

### Roll weight calibration, second pass (2026-12-20)
12 more stats measured (4 paced rounds, 52 searches, no limit hit). Method changed: compare each top tier with the next
one down, allowing 2x listing bias per step (gloves control). The first pass compared top with bottom tiers, but worthless
low rolls are rarely listed, which made every stat look far flatter than it is. Most stats measured at 1 or steeper, so the
default went back to 1 (Craft of Exile as-is); 5 stats measured flatter keep their own value. Effect: 2-stat top-tier crafts
cost far more again (bow 2xT1 ~3,400 Div vs 113 market). No starter craft beats its market; the loss is real (drops flood it).

### Craft for profit: removed (2026-12-20, owner's decision C)
With corrected odds no common craft beat its market (drops flood it), so the page, poe2_profit.py, the starter list and
TradeClient.listings came out; the app is back to v0.14.0 apart from the roll weight calibration (kept, tests in
tests/smoke_calibration.py). The idea is in git history (commits 781b1bc..2612af2) if it's ever wanted again.

## Crafting companion (2026-12-20, owner approved items 1-11; local, not pushed)
Owner's direction: the best crafting companion (the niche no other tool owns: reading your item live). Research:
1.0 has its own Market price check (Shift+Alt+click), Exiled Exchange 2 / Sidekick own overlays, 3+ websites plan crafts,
GGG's developer docs: one clipboard/screen read per manual key press, one game action per macro, the trade2 API is not a
supported endpoint, public tools must show "This product isn't affiliated with or endorsed by Grinding Gear Games in any way."
- GGG_NOTICE on Home, Settings and both readmes. SAFE_NOTE says lowest risk, not a promise.
- GuideHelper: no clipboard polling. F6 (item check key) feeds the open helper (Full: copies + reads; Safe: reads what the
  player copied); "Read my item" button = one read per click.
- Removed: Profit finder, Craft queue, Stash tools (+ poe2_automation.py), Quick sell, the two-command Thanks & kick (Thanks
  is one whisper). Their DEFAULTS keys stay so saved settings are untouched. Loot filter card moved to the Craft planner.
- Loot filter (`poe2_filter`, 25 Dec 2026, from PoE1 e52c404 and 1090acf): Windows is asked where Documents is (`DK.documents`: another drive, OneDrive, a
  name in another language), like the key check and the Upgrades page do. The player's filter goes into the copy byte for byte; only UTF-16 becomes UTF-8. A
  file of the copy's name that the app didn't make is never written over (both editions). Tests: tests/smoke_filter.py.
- Safe hides Net worth (needs the Stash scanner) and Custom route (SAFE_HIDDEN). Craft odds window aims at the Craft
  planner's stats (App.odds_targets) when Chaos spam stats are for another item type.
- What can still roll (Item check, OV.still_roll): open slots, each add-currency with hit chance toward the planner's stats
  and cost per hit, best next orb, what one Exalted/Augment/Regal/Transmute can put on per side.
- Waystone check (Item check + F6 popup, TL.waystone_check): Search regex choices (want / no-go / minimums) -> run it /
  reroll it / don't run it (corrupted + no-go) / run it as it is (corrupted, only short).
- Craft luck card (poe2_luck.py, LuckCard, LuckSession): Chaos spam hits (geometric share from the estimate) and the live
  helper's finished crafts (share of simulated crafts that cost more). Copy for Discord.
- Home: crafting-first tiles, stat strip = best next orb, last waystone, maps, last price check.
- Tests: tests/smoke_companion.py (93). Screenshots checked on the PC (claude_test\companion_shot.bat, both editions): found
  and fixed an F6-popup crash on a waystone with a no-go mod (loop variable shadowed the popup position). Not tried in the game.
- Follow-up (same day): best next orb also weighs omens (Sinistral/Dextral/Greater Exaltation, Erasure, Whittling) and
  essences (magic: Lesser/normal/Greater; rare: Perfect, Alloys, specials, with Crystallisation omens), only those
  poe.ninja prices, best first (OV.essence_options). Essences that can't finish the stats are hidden. Waystones and
  tablets no longer show the Advanced Mod Descriptions / no tier data hints. Readmes list every page.
  Divines-per-hour tracker: dropped (owner, 2026-12-20): without stash API access (GGG takes no new apps) every
  essence/rune/omen type would need typing or a key press per stack.

## Rename to Rolls of Exile (owner's decision, 2026-12-20)
- Name "Rolls of Exile", tagline "Your crafting buddy for PoE2." Home shows "Formerly PoE2 Roller" for a few releases.
  New icon: gold die with a blue orb (tools/make_icon.py -> RollsOfExile.ico, data/RollsOfExile.png, _64.png).
- Renamed what players see: window title, exe (RollsOfExile.exe / -Safe.exe), zips (RollsOfExile-<v>.zip, top folder
  RollsOfExile/), launchers (Start_RollsOfExile.bat/.command, Start-RollsOfExile.ps1), filter copy
  "<name> + RollsOfExile.filter", alerts name, user agents, issue links, readmes.
- Kept: the hidden folders (%APPDATA%\PoE2Roller, %LOCALAPPDATA%\PoE2Roller, poe2_roller_config.json), so nobody's
  settings move. Module names poe2_*.py stay (players don't see them).
- Bridge: every release also ships byte-identical copies under the old names (PoE2Roller.exe, PoE2Roller-<v>.zip, Safe
  too), because the updater in 0.15.0 and older only looks for those. Drop them only when the owner says so.
  The new updater: GITHUB_REPO RollsOfExile, then OLD_REPO PoE2Roller on 404; new asset names first, old ones second;
  Safe never takes full files; restart prefers Start_RollsOfExile.bat, then Start_PoE2Roller.bat.
- An install updated by the 0.15.0 updater keeps its old launcher and gets no icon PNGs (its UPDATABLE doesn't match
  them) until the next update. Exe users keep their file name (swap replaces the running exe; shortcuts keep working).
- Repo rename: the owner does it in GitHub Settings. GitHub redirects the old API and web URLs; never recreate PoE2Roller.
- Tests: tests/smoke_rename.py.

## Build crafter (2026-12-20, local until the owner says push)
- Design agreed with the owner (mockups: "Build crafter mockup.png", "Stats box filling in.png"): a "My build" card on
  the Craft planner. Pieces: A = load build, stage tabs, tiles, fill planner (done); B = game-style stats box (empty
  until something is picked; real defences from base + flat + %; essence lines light blue; views Lowest rolls / Best
  rolls / Ranges / The build's item) and a "T# or better" drop-down per stat (no ceiling); C = craft vs buy per item
  (one trade search on click), Save-up box per stage (Div + Ex, bad run, cheapest mix, currency counts, unpriced =
  unknown), Done ticks, warnings (corrupted implicit can't be guaranteed; above max roll = Sanctify gamble;
  impossible combos), "same base in a later stage" note. Upgrade paths between stages come after C.
- `poe2_pobcraft.py`: `PobBuild` (stages = PoB item sets with titles, slots in reading order, no flasks/charms; jewels
  from the tree with the same title, else the active tree), `PobItem` (PoB raw text: {range:} rolls become numbers,
  {rune}/{crafted}/{fractured}/{desecrated}/{corrupted} flags, Prefix:/Suffix: mod ids of PoB-crafted items),
  `match_item` (mod ids when PoB saved them; else the fewest stat families of the base's pool, Desecration pool
  included when a line is desecrated, that explain every line with values they can roll; a hybrid only when it can
  reach the values), `Fam.tier_of` (T1 = best, above-max flag up to x1.25), `auto_ilvl` (lowest level that rolls
  every floor tier), `Fam.depth_at` (floor -> the planner's depth at an item level). pobb.in: `build_link`,
  `fetch_code` (https://pobb.in/<id>/raw, on the click only; poe.ninja refused).
- App: `_build_pb_card` (row 1 of the planner), `_pb_paste/_pb_load/_pb_restore/_pb_forget/_pb_stage/_pb_show/
  _pb_tile/_pb_pick`. Planner targets from a build carry "floor"; `guide_chosen` turns it into the depth at the current
  item level (`_g_floor_depth`). Saved: build_code (shared with the Build page, kept in step), pb_stage.
- Tried with two real PoB2 exports (owner, 2026-12-20: Acolyte of Chayula bow build, Smith of Kitava mace build; both
  one item set "Default"). PoB keeps rolled numbers in the text and its rolls in <ModRange> children; rune lines are
  "{enchant}{rune}" implicits; essence mods are "{crafted}"; "Twice Corrupted" exists. Fixes from them: two lines with
  one pattern (prefix + suffix "increased Rarity") go one family each; a line two stats add up (ES% + hybrid ES/life)
  takes off the other's tier share; socketed runes that add mods (Kolr's Hunt: Marksman) use the rune's pool;
  {crafted} leftovers become the essence's stat; magic/normal names find their base inside ("Exceptional Ornate
  Plate"). Every rare in both builds matched; leftovers were 2 special lines.
- Guide sites export one stage per code (Mobalytics: each Build Variant / Equipment stage; its "Set 1 / Set 2" are
  weapon sets): "Add as another stage" reads another code or pobb.in link, asks a name (suggests the set's own title,
  else "Level <n>"), adds its stages as tabs (`PobBuild.add`); saved in pb_extra [{title, code}]; added stages have
  "Remove this stage"; Paste = a new build (pb_extra cleared). A PoB with several item sets still loads them all.
- Item level is never below the base's drop level (`auto_ilvl(..., base_level)`).
- Load build file (2026-12-20): Mobalytics' "Download Build File" is a .zip with one game Build Planner file (.build,
  JSON) per stage ("ACT 1"... "ENDGAME (LOW LIFE)"); the game keeps .build files in Documents/My Games/Path of Exile
  2/BuildPlanner. Rares: base + numbered stat lines (typed by the guide author, so older-patch wording can be "not
  plannable"); uniques by name; level_interval = worn from level. `PC.load_build_file` (zip, or a .build plus its
  folder's files with the same "link"), `PlannerBuild`, `planner_item`; app `_pb_load_file/_pb_load_path/_pb_reload`,
  saved pb_file. BUILD_FILE_HELP on an (i). Values under a stat's lowest tier count as its lowest tier.
  Mobalytics is never read by the app (their terms); the player downloads the file. Pohx zip: 72 of 73 lines matched.
- Tests: tests/smoke_pobcraft.py, tests/smoke_buildbc.py (B and C).
- B and C built 2026-12-20 (owner away; calls made alone, listed in the report): floors per stat ("T# or better"
  drop-down with the tier's lowest roll; `_g_set_floor` re-picks the item level, never below the base, clears routes;
  saved per build item in pb_floors). Stats box (`_g_show_box`, `PC.stats_box`): above the item settings so the stats
  list keeps its width at 1300 px; defences = (base + flat) x (1 + %), 0% quality, rounded; requirements are the
  base's; base data data/PoE2_base_stats.json (tools/build_base_stats.py, RePoE base_items + mods). Price this stage
  (`_pb_price_stage`): per rare one white-base search, one finished-item search at the floor tiers' lowest rolls
  (TradeClient.listings returns sellers; `TR.seller_summary` = each seller's cheapest copy, average of the 5 cheapest
  sellers) and GD.best_routes (cheapest). A stat the trade site can't search makes buy unknown (never a search for any
  item of the base). Under 3 sellers = unknown (`PC.MIN_SELLERS`). Saved in pb_prices with a signature of base, item
  level and floors: other floors hide the old price. Find routes on a build item stores its best route there too.
  Save-up (`PC.save_up`): cheapest mix, bad run = sum of each crafted item's 9-in-10 cost (an upper bound), craft all,
  buy all, currencies of the crafted items; unknown items listed, never 0. Done ticks in pb_done. Warnings
  (`PC.warnings`, `PC.corrupted_implicit`, `PC.later_stage_note`) on the tile (hover) and in the pick message.
  Route search on the PC for the 6-stat test helmet: about 3.5 minutes; a stage of rares can take several minutes.

## Appraise (2026-12-20, local until the owner says push)
- Asked for by silverion on Discord: "is this item worth crafting on?" for players who don't know which stats sell.
  Agreed with the owner (mockup "Appraise mockup.png"): its own page (Items) + an Appraise button in the F6 popup and on
  Item check. Built-in lists (`poe2_appraise.WANTED`: the owner's rule "defences + life or resistances; weapons high
  damage" plus exceptions: defences that match the base, top 2 tiers, boots need movement speed, caster weapons want
  spell levels, jewellery life/res/levels) give an instant hint; the click asks the trade site (`TradeClient.items`:
  the 20 dearest rares of the base with the item's list stats, sorted by price high to low; which other list stats at
  least a quarter of them have = the targets, max 2 finishes) and the planner (start = your item; a dead end buys
  another item like yours at its market price; if that can't be priced its value stays unknown, never 0).
- Verdict (owner's pick): Worth crafting = sells above the 9-in-10 cost; A gamble = above the average only; Not worth
  it; Unknown = under 3 sellers, under 5 listings to learn from, or an unpriced part. 3 to 5 trade searches per click.
- Code: poe2_appraise.py (lists, hint, extra_counts, finishes, verdict), app `_build_appraise_tab/_ap_*`, tests
  tests/smoke_appraise.py. Later: appraise a whole stash tab (claude/ideas.md).
- Tried in the game 2026-12-21 (Steam PoE2, hideout, F6 popup): rare Kamasan Tiara with 0 open slots -> "Good stats
  ... no room" + "Price it" -> one search, "Use it or sell it as it is" about 41 ex, 20 sellers. Unidentified sceptre
  and wand -> "Unidentified: identify it first", no button. Launch PoE2 only through Steam
  (claude_test/start_poe2_steam.bat): the standalone client isn't installed and starts a 140 GB download.

## Orb clicks: copy keys and empty stacks (2026-12-21, found in the game)

- Stuck Alt (a player's video, Tromboli): Ctrl+Alt+C sent with no gap left PoE2 thinking Alt was still down: a pinned
  Inspect box, then the orb click became an Alt-click, the orb wasn't used and the next click picked the item up.
  Fix: `send_copy` (keys down, a 0.05 s hold, keys up last first) and `release_modifiers` before every orb click.
  In the game: F6 x6 and F7 leave no pinned box; a real chaos spam used 3 Chaos Orbs, the item stayed put.
- Empty orb stack (reproduced in the game): a right-click on an empty cell does nothing and the left-click after it
  picks the item up. A wrong currency on the orb spot (an Orb of Transmutation) is refused and nothing is lifted.
  Fix: `_orb_ready` copies the orb stack (no click) before the first use and when its counted-down size hits 0, and
  raises `_NoOrb` before any click. Chaos spam: "NO CHAOS ORB" (empty or another currency, English text only for the
  name) or "OUT OF ORBS after N"; Transmute & Augment and the waystone roller go to the next stack; the craft
  planner stops before the omen goes on. After a pause the stacks are read again. Copied currency looks like
  "Item Class: Stackable Currency / Rarity: Currency / Chaos Orb / -------- / Stack Size: 2/20".
- Also fixed: the craft log wrote the orb as "Perfect Chao" (rstrip of "s"); it now gets the stack's own name. A dry
  run counted 5 Chaos Orbs used; it now shows 0.
- Tried in the game after the fix (sceptre, owner's Chaos Orbs): orb spot on an Orb of Transmutation -> NO CHAOS ORB,
  nothing clicked; on an empty cell -> NO CHAOS ORB, nothing clicked; on the last 2 Chaos Orbs, max 5 -> both used,
  then OUT OF ORBS, the sceptre stayed put. Transmute & Augment, the waystone roller and the planner: stub-tested only.


## Trade prices count sellers (2026-12-21, owner's pick)

- `TradeClient.prices` asks the site for one listing per seller (`TR.one_per_seller`: trade_filters collapse, the
  switch Exiled Exchange 2 uses; the PoE2 site accepts it) and drops repeats of an account itself, so every
  `price_summary` n counts sellers. Used by F7 / Prices (rares, uniques), Craft planner base prices, the planner
  market check; My shop's `SH.market` does the same. Appraise and the Build crafter already used `seller_summary`.
- Under `TR.MIN_SELLERS` (3): still shown, in orange, "Only N sellers ...: not a market price yet" (rares get
  confidence "few"); My shop suggests no price drop from it; planner base prices say "rough".
- Price fixing (`TR.looks_price_fixed`, Exiled Exchange 2's check): 8+ cheapest sellers and under a third priced in
  Chaos / Exalted / Divine (or under 30 Augmentation / Regal / Transmutation) -> "⚠ ... look price-fixed" line in F7,
  the planner market check and My shop (no price drop then). Live check 2026-12-21: the 20 cheapest rare Rattling
  Sceptres were 1 Regal / 3 Aug / 3 Transmute from 20 sellers (normal junk, no warning).
- Tried in the game 2026-12-21: F7 on the rare sceptre -> "11 Ex – 12 Ex · From 7 sellers with 5 of its 5 stats
  (close matches) · Cheapest 1.2 Ex · 7 listed in all", nothing cut off. Not seen live yet: the orange
  1-2 seller line, the price-fixing warning, My shop and the planner market check (stub-tested).
- Numbers check (numbers-checker review, 2026-12-21) found and fixed: uniques also check the "rolled like yours"
  page for price fixing; My shop drops market numbers saved before 0.17 (they counted listings); the planner
  market check fills Base price / Sells for only from 3+ sellers and no price fixing (a held-back Sells for is
  cleared, a base price is kept and named); lower item level whites need 3+ sellers; the magic base from 1-2
  sellers is noted rough; no Exalted rate -> base prices unknown, not 0; "rough: few sellers" wording; unpriced
  currencies say so; a stopped dry run says nothing was used; My shop's Similar column shows sellers.

## Up to 10 stats in Chaos spam and Transmute & Augment (2026-12-22, a player's report)

- A player (Tromboli) with a fractured Spirit amulet wanted "roll until any of the five +3 skill stats"; both pages
  took 3 stats. Now MAX_TARGETS (10), as in the planner. "Add all shown" in the stats window adds what a search shows.
- "Stop at" goes up to what one item can hold (`max_need`): 3 prefixes + 3 suffixes on a rare, 1 + 1 on a magic item,
  never two of one mod group. The five +3 skills share IncreaseSocketedGemLevel, so Stop at stays 1 (2 would use orbs
  forever).

## Roll by my own regex (2026-12-22, silverion's idea; owner's design; local until the owner says push)

- Chaos spam, Transmute & Augment and the Waystone roller have a "Pick stats / My regex" switch (`RegexGoal` in
  poe2_roller.py, one per page in `self.rxg`). The run checks the item after each orb the way the game's search box
  would and stops on a match. `poe2_regex.py` holds the logic without a window: `Search` (split, compile, match),
  `recognize` (which stats each part means on a base, and their odds) and `Goal` (what a run asks).
- Owner's choices: all three rollers; the app works out the stats, odds and cost from the regex by itself; a part it
  doesn't know makes the cost "At least ≈ N"; one shared list with the Search regex page's saved searches (entries
  with mode "Own").
- The cost is unknown, never a guess, when an unknown part sits in an either/or (also inside brackets), or when the item
  already has every part the app knows. An unknown "!" part makes it "At least". Two mods that only match added up aren't
  counted (the tooltip says so).
- The game finds more than mod lines, so the odds go by all of it: the tags above a mod ("fi.+res" matches "Elemental,
  Fire, Resistance"; third entry of "names" in PoE2_mod_extra.json, built by tools/shown_tags.py), the item's own lines
  ("Physical Damage: 45-75", "Requires: Level 79, 163 Dex": `ModPool.own_lines`) and the base's implicits
  (`ModPool.implicits`). Mods change the numbers of an own line, never take it away, so `Own.forms` tries a line with many
  numbers: a part that matches all of them is always there ("Always there: ...", a "!" part can never match), a part
  that matches some has no odds. A tag nobody has seen on an item yet is a doubt, said under the list.
- An own line can be a tuple, one of several: a belt's 1 to 3 Charm Slots, the skill of a Shrine Sceptre, or ("", line)
  for a line only some items have. A tested item says itself which one it is (`Own.others`: "only some of these items have
  it, and this one doesn't"). The box ends a line at a number that a mod changed, so "!dex" can match a bow, but only
  together with "reduced Attribute Requirements": `Row.implied` adds that mod to the goal, its odds and the card.
- What the box leaves out, the app leaves out (`_searched`): the help text at the bottom of an item.
- tests/smoke_real_items.py holds all of this against 50 real copies (tests/real_items.txt). After a patch: copy some items
  again, add them there, and see what differs.
- "Odds for" starts on Auto: the item types that can have all the recognized stats. One type gives the odds straight
  away, several ask to pick one. Test on item sets the type, base, item level and slots from the item.
- With an item read, the cost starts from that item: its own mods, its open slots and all its fractured mods. Without one
  it starts from a random full rare. Chaos Orb kind and item level have their own boxes on the card.
- A Chaos Orb swaps one mod for another, so an item never gets more mods than it has: a goal that needs more is impossible
  (`Recognized._swaps`; picked stats: "TOO FEW MODS" when a run starts). A fractured essence, desecrated or Bloodforged mod
  keeps out its group (`other_groups`); a fractured mod nobody knows makes the cost "At least".
- A run refuses to start on an item that can't match ("CAN'T MATCH": rarity, type, item level, a fractured mod) and
  asks once when the app only doubts it ("CHECK THE REGEX", press Start again to roll anyway). An item that matches
  already uses nothing.
- The regex is matched on the game's own text. Runs still need the game in English (see "A keyboard without Latin letters").
- Python's own matcher can take years on some regexes (`(a+)+`, `.*.*.*.*.*`), and nothing stops it, not even the stop
  key. `_repeats` spots those and `_Steady` matches them another way: slower on a normal one, never long. Checked against
  Python's matcher on 40,000 random regexes: 0 different.
- The luck card and the craft log go by the item the run read, not by the type chosen on the card (`_run_rx`,
  `_rx_item`); until that item's odds are worked out they show no average.
- On the Search regex page a saved own regex can be shown, copied and saved under a second name. Copy share code copies
  the regex itself.
- Waystones and tablets show the recognized mods but no odds: nobody knows their weights.
- Tests: tests/smoke_regex.py (logic) and tests/smoke_regex_runs.py (cards, runs, saved list).
- Tried in the game 2026-12-22 (Steam PoE2 1.0.0c, hideout, every click blocked, no orb used): Test on item, a run on an
  item that matches already, a dry run on a rare sceptre with the owner's Chaos Orbs (the cost switched to the kind of the
  stack), and the search box itself: docs/crafting_mechanics.md, "The stash search box". That brought the ilvl: and tier:
  shortcuts and "(augmented)". A real run on a rare wand (`"cast speed|crit"`): 8 Chaos Orbs, stopped by itself on the hit;
  the card said about 7, 9 in 10 within 15. On a rare sceptre `minion` used nothing (every one says "Skeletal Warrior
  Minion") and `"minions have|level of all minion"` stopped after 7 Chaos Orbs on +1 to Level of all Minion Skills (the card
  said about 11). Test on item with two real waystones: right.
  Transmute & Augment on three normal life flasks (bought from Sebastian Carroway in the hideout): 3 Transmutation and 2
  Greater Augmentation Orbs, one hit; it left out the flask whose first mod made the goal impossible. Waystone roller on a
  normal T15: 1 Alchemy and 10 Chaos without a match (it didn't stop at +29% when 30% was asked), then a second regex that
  matched after 5 Chaos. Not tried: tablets, a stash tab full of bases, magic waystones.
- "Test on item", "Test read" and "Test positions" without a position now say to pick one; the mouse went to the screen's
  corner and pyautogui's own error showed.

### Bugs found on the way (all in released versions up to 0.17.1, fixed)

- **Rare goals looked up to half price.** The simulation stopped a try at 30,000 orbs and counted it as a hit (T1
  physical + T1 attack speed on a bow showed about 22,000 Chaos; it's about 49,000, or 56,000 with a fractured
  prefix). `summarize` now divides all orbs by the hits, and shows "More than N" under 10 hits. `about` rounds to the
  digits that many hits are good for.
- **Search regex, gear stats:** "Adds # to # Damage" never matched at all (a literal "#"), some decimals matched too low,
  and nothing said when a search finds another stat too (now "Also finds ...", `also_finds`) or high rolls of a lower tier
  (47 searches; "High T3 rolls are found too"). Three tablet searches also
  hit other mods' names. The searches are 14% shorter now. The other gear searches did work: tried in the game with 0.17.1's
  own search text (the box also reads the short form of a line, without its roll range). The test tries every gear search
  on rolled items (1.5 million tries): 0 missed, 0 too low.
- **Jewels, tablets and 13 amulet/ring bases** were taken for items with 3 + 3 slots on every page: Chaos spam, Craft
  planner, Custom route, Craft odds window, Item check ("Open: 1 prefix, 1 suffix" and What can still roll on a full
  jewel), Stash scanner, Appraise, live helper, build import. The planner's cost for a jewel with three wanted stats was
  about half of what it should be (same route: 110 against 210). The Waystone roller with "Exalt to fill open slots"
  stopped on a full tablet with "Out of Exalted Orbs". Now everything asks `ModPool.slots` (a base) or `mod_slots` (a copied
  item's own lines); the planner refuses more stats than the base holds. Tests: tests/smoke_slots.py.
- **An essence mod on a copied item** wasn't seen as its one crafted mod, so the live helper and a plan started from that
  item could send a player for a second essence (`item_from_analysis`).
- **Chaos spam, wrong cost on the screen:** the stats window handed over the cost of the goal before it; a slow
  calculation could overwrite a newer one (`_est_seq`); a goal the fractured mod makes impossible showed as "More than
  810,000", and so did a tier the item level is too low for and a stat the base can't have (`cant_happen`); the luck card
  and cost could go by another kind of Chaos Orb than the stack that was used (the run reads it now); the luck card could say
  "luckier than 100%"; closing the stats window with the X after changing the item level, fractured mod or orb kept the old
  cost (`StatPicker.close`).
- **What the cost was for wasn't said**: picked stats counted on a fractured prefix by default (14-17% off for a normal
  rare). The page names the item level and the fractured mod now, and a new install starts with nothing fractured.
- **Old prices:** a cost in Divine used the prices saved last, however old, and said nothing: 7 Chaos Orbs showed as 0.4
  Divine from 19 Chaos per Divine while the game's exchange gave 27. The costs take the newest prices the app has
  (`_sync_prices`: also what the Prices page and price checks fetched) and say "prices 3 days old" or "old prices"
  (`_price_note`, by the oldest price in a cost). A rate the player typed in has its own time (setting `price_times`) and
  stays until he presses Get live prices; so has an orb the last fetch didn't have. Prices saved by an older version have
  no time: only prices of the last day replace them.
- **A decimal comma:** "27,5" Chaos per Divine was read as 275, so every cost was ten times too low (`AX.number`).
- **Custom route:** a step without a price counted as free, so a route could be "Worth it" or "Cheapest" because of what
  was missing. It says "at least" now, can't tell a profit, and ranks complete routes first.
- **Two rune stats of one mod group** (Thrud's Might: fire and elemental modifier magnitudes) could both be asked for with
  Stop at 2: the run used orbs forever.
- **A fractured stat that is also picked** showed "Can't roll on this base" at Stop at 1. It counts as one of the stats now
  and the page says so (`picked_fracture`). The settings don't know its tier, so the page says "if it is T1 or T2"; a run
  reads the item and refuses one whose fractured mod keeps the picked tier out (`_shut_out`).
- **An empty "Chaos per Divine" box** made typed prices (essences, bones, the base) free on the Custom route; "0,125" was read
  as 125; a typed "40,5" was ignored.
- **The luck card** went by a fixed chance per orb, which is wrong for an item that has a part of the goal already
  ("luckier than 99%" was 73%). It counts the simulated runs now (`poe2_luck.run_share`), and for picked stats gives no
  verdict on an item that had some of them.
- **Items your character can't use:** the game puts "You cannot use this item. Its stats will be ignored" where the name
  belongs, and the app took that for the name. A price check on such a unique looked for a unique called that way and found
  no price; Net worth and the popups showed it as the name. `AX.plain_copy` takes the line out, in any language.
- **Craft planner:** a white base nobody lists counted as free, and the rest was shown as the whole cost ("≈ 2.5 div" with 106
  bases to buy). It says "At least" now, also for a currency without a price, on the cards, the bad run, the shopping list
  and in the comparison with buying (`_g_cost`). tests/smoke_rates.py.
- **Transmute & Augment** kept showing the old cost when the kind of orb was changed (`rx_refresh`), and shows the 9 in 10
  number too now.
- Saved gear searches from before the fix are made again from their choices when used (`rx_saved_text`); the saved
  data itself isn't changed.
- **Six pages were cut off at the bottom without a scroll bar** at the size the app opens in, until the window was resized
  (Transmute & Augment, Craft planner, Custom route, Waystone roller, Stash scanner, Settings; seen on the PC). Cards get
  their real height only once they are shown, and `ScrollFrame` had fixed the page's height by then. It now lets the
  content set the height (tests/smoke_scroll.py, with a real window; the other tests can't see layout).
- **Display scaling (Windows shows text at 125% or 150%, usual on laptops) and small screens:** the stats window opened at
  1440 x 780 pixels whatever the scaling: the search box, the odds and the list's scroll bar were cut off, and the main
  button said "Use the". `ui_scale(win)` tells how much larger text is; windows, list columns, row heights and the menu
  multiply their pixels by it (nothing changes at 100%). `fit_columns` keeps a list's columns inside it: Tk never narrows a
  column by itself. tests/smoke_window.py checks it in a real window at 100, 125 and 150% and on a 1366 wide screen.
  Seen in pictures made here with a font of the same letter widths; not tried on a PC with scaling on.

The numbers were checked by a separate reviewer with its own simulator, several times, and everything it found is fixed and
in the list above (its last list also had: mods the item has now that no orb brings back, `only_now`; a hybrid alloy mod
blocks its own group only; with no base chosen every kind of base is tried; 21 names that several bases share, "var" in
PoE2_base_stats.json). One gap is left on purpose: Pick stats on Chaos spam knows one fractured mod, My regex knows all.

### Looking at a page without the owner's PC

- The workspace can draw the real window: `apt-get install python3-tk xvfb imagemagick`, then run a small script under
  `xvfb-run` that makes `App()`, picks a tab and saves the screen with ImageMagick's `import`. Wait with
  `app.after(ms, app.quit); app.mainloop()`, not `update()` in a loop: background results only arrive in `mainloop`.
  Point `m.CONFIG_FILE` at a temp file first. The fonts are stand-ins, so check cut-off text on the PC too.

## Forgemaster's Bench (2026-12-22/23, silverion's idea; in 0.19.0)

- silverion asked for a 3-to-1 looper on Discord. Owner's choices: a list first, nothing happens until Start; items that
  match the player's own search never go in; everything that takes one inventory cell; and a switch, off by default,
  that identifies new items with a scroll, keeps what matches and feeds the rest back in until no three are left.
- `poe2_bench.py` has no window and no clicks: `look` (one copied item), `plan` (the threes, and why the rest stays) and
  `Run` (one step at a time, each checked by reading the game before the next click; anything unexpected raises `Stop`).
  `_BenchHands` in poe2_roller.py lends it the app's own copy, click and stop. Page: `_build_bn_tab`, settings `bn_*`.
- Only recipes the app knows go in. Left out on purpose: mixed ones (Pearlescent Amulet, Diamond), flasks and anything
  bigger than a cell. Uniques start without a tick. The rules: docs/crafting_mechanics.md, "Forgemaster's Bench: 3-to-1".
- How the threes are made: tablets share out their uses (10 at most on the new one), normal waystones go first, everything
  else high item level with high, because the lowest of the three counts.
- With the switch on the run finds a new item in the first free cell (down the columns). Cells the player didn't mark are
  looked at once, so nothing of his is taken for a new item. With 25 of them that takes 8 seconds, once per run.
- Positions come from the screen size (`poe2_calib.bench`): the window sits in the middle of what the inventory leaves
  free. Measured at 3440x1440 only; other sizes are worked out.
- Tests: tests/smoke_bench.py (rules, real item texts) and tests/smoke_bench_runs.py (the page and a fake bench with lag,
  missed clicks, a closed window and a dark button).
- Tried in the game, 22/23 Dec 2026 (Steam PoE2 1.0.0c, hideout, 3440x1440): three Tier 3 waystones (5 clicks), runes split
  over three cells (3 + 2 + 5: three swaps, one back), three Wombgifts, three rare rings with the switch on (identified, kept
  by the search), a rune chain with the switch on (3 Lesser, 1 regular joins 2 more, 1 Greater), the bench closed (stops,
  nothing moved), a dry run. The first version had two things wrong: stacks join in the slots, and Wombgifts have item
  levels. Not tried in the game: tablets, essences and liquid emotions with the page itself, Stop halfway, other screen sizes.
- Found on the way (in released versions too): with the mouse in a screen corner pyautogui raises before anything it does,
  also before letting go of a key, so Ctrl or Alt stayed down in Windows after that emergency stop. `let_go` fixes it for
  every key the app holds.

## One name, several tiers or stats (2026-12-23, Hoody's report; in 0.19.0)

- A player picked T1 Projectile Skills (+2) on gloves with Kolr's Hunt; the run stopped at +1 and called it a match. Cause:
  `target_hit` judged the tier by the affix name, and rune stats have one name for all tiers. In every version with rune
  stats, up to 0.18.0. `analyze_item` had it too: Item check, the live helper, the odds window, Appraise and the Stash
  scanner took such a mod for T1.
- Now: with a name several stats share the item's lines tell which one it is (`AffixData.named`, filled with every tier, rune,
  Well of Souls and Bloodmark mod by `learn`); with a name several tiers share the game's "(Tier: N)" tells, or without it the
  rolled numbers (`Family.one_name`). A name only one stat has still counts by itself, whatever the lines say.
- The same mistake elsewhere, fixed with it: Medved's 16 prefixes (one shared line was enough), T1 Life on belts ("Fecund" is
  T3 flask charges too), every Well of Souls or Bloodmark pick in the Craft planner (any mod of that lord counted), text
  without mod headers (only the first line of a two-line stat was read), and what a fractured Medved's prefix keeps out
  (`poe2_regex._mod`: a run could start on an item that can never match, or refuse one that can; found by the numbers review).
- The Well of Souls' own version of a stat counts for a pick when its numbers reach the lowest allowed tier. It can be better
  than the orbs' T1, so the tier number doesn't decide there.
- "Leech Life faster" and "... slower" are two stats in the list now (tools/build_rune_mods.py splits mods of one type and one
  item level). Before, "faster" could only be had as T2 of "slower"; a saved "T1 or T2" of it loads as both
  (`FAMILY_SPLITS`).
- `template` reads "(-8--6)%" as "-#%", as on an item, and drops "— Unscalable Value".
- Tests: tests/smoke_names.py puts every mod of the game on an item of its own (6,800) and holds it against every pick with the
  same name or a line in common, then runs Chaos spam, Transmute & Augment and a planner route on the player's gloves. They
  are in tests/real_items.txt too, where the tier read from every real item is compared with the game's.
- Seen, not changed: for one stat on an item with empty slots the Craft planner fills those first. Every added mod lowers the
  chance that a Chaos Orb swaps the right one: on the player's gloves (one mod to swap) its route costs about 4 times plain
  Chaos Orbs. Owner's decision.
- Not tried in the game (no such gloves here).

## Keep the orb in hand (Shift) on Chaos spam (2026-12-23, Hoody's wish; in 0.19.0)

- Switch "Keep the orb in hand (hold Shift)" (`keep_orb`, off), also for My regex on that page. One right-click, then Shift stays
  down (`_hold_orb`) and every left-click uses an orb. The item is read after every orb as before, so a run never goes past a hit.
- Shift goes up (`_drop_orb`) at the end of every run, when it is paused, before the stack is read, after an orb that changed
  nothing (the next try starts with a fresh right-click) and when the app closes. `let_go` works in a screen corner too.
- It is pressed again right before every click: had the player tapped Shift, the orb is gone and a plain click would pick the
  item up. With Shift down that click does nothing.
- What the game does is in docs/crafting_mechanics.md. With a skill or the dodge on Shift or Shift + Ctrl the switch can't work: it
  closes the stash. **Until 0.20.0** the app always said "SKILL ON SHIFT" then. A player (23 Dec 2026) got that with nothing
  but the two defaults on Shift; resetting his keys fixed it, and he can't say which key it was. Made to happen on the owner's PC with a
  skill on Shift + Control and with the dodge on Shift.
- **Now** (`poe2_keys.py`, only reads the game's settings file): `in_the_way(True)` before the run. A key in the way: the run
  right-clicks every orb instead and logs "In the game, Dodge/Sprint is on Shift...". The player's switch stays on. An empty skill slot on
  Shift can't be told from a full one: that player gets the slower way and the reason, too.
- When the file doesn't tell: the item is copied once after Shift first goes down. Nothing comes: `_without_shift` lets go of Shift and
  copies again. There it is: the run goes on with a right-click for every orb. Not there: "SHIFT IN THE WAY", nothing used.
- An item that can't be read at all (`cant_read`): the message names a skill or the dodge on Ctrl, the first key of every copy.
- Tried in the game, 1.0.1, 9 Chaos Orbs (claude_test\ingame_s2.py): all of these ways, and the copy key swallowed while Shift is down.
  Not tried: a PC where the copy fails with the stash still open (only that test), a player who walks with the mouse, a Mac.
- Tried in the game with 13 Chaos Orbs (claude_test\ingame_shift.py and ingame_keep.py): 0.87 s per orb with a right-click each
  time, 0.70 s with Shift held (about 0.99 and 0.82 s with the app's own waits). With the finished switch: F10 and F8 while
  Shift is down, and Shift tapped 0.03 s before a click. The item stayed in place and Shift was up afterwards.
- Tests: tests/smoke_shift.py, tests/smoke_keys.py. Not there for the other pages (Transmute & Augment, waystones, Custom route), not
  tried on a Mac.

## A keyboard without Latin letters, a game that isn't in English (2026-12-23, Criket4sv's log)

- **Bug in every version up to 0.20.0:** 22 runs, 22 times "Could not read the item", and "the program just presses Alt". pyautogui asks
  Windows once, at the start, which key prints "c" (`VkKeyScanA`). With a Russian, Greek or Hebrew keyboard switched on at that moment the
  answer is -1, and it pressed Alt, Ctrl and Shift instead of C. Ctrl+V, Ctrl+A and Ctrl+F of My shop and Stash tools, too. He started the
  app with the English keyboard on: it worked.
- Now `KY.fill_keys` gives those letters their own key number right after pyautogui is loaded (Windows only). The game goes by that number.
- Tried in the game with a Russian keyboard loaded for the test (claude_test\ingame_s2.py, step "russian"), also switched on in the game
  itself: the copy and a run with 1 Chaos Orb work. Without the fix nothing is copied.
- Found on the way: a run in a game that isn't in English always ended with "Check the Item position", since `_copy_at` looks for "Rarity:".
  My regex, too. Now the message names the language and says to choose English on the login
  screen (`LN.item_language`, `cant_read`). The rollers still need English: a stat the word lists don't know would be rolled over.
  The words come from Exiled Exchange 2's language files (MIT); not tried with a game in another language.

## Omens in Run in game (2026-12-23; in 0.19.0)

- **Bug in every version up to 0.18.0:** when a step with an omen repeats, every second orb went without its omen. The rest of a stack
  stays on after one was used, and the right-click before the next orb switched it off. The page counted the omens all the same.
  Nobody reported it: found when the numbers check led to a first test of omens in the game.
- `_omen_look` reads the screen around the omen (`screen_part`, Windows' own GDI, no Pillow) and `TL.omen_on` looks for the red border.
  `_omen_switch` clicks only when the omen isn't as it should be, and looks whether it worked. `_omens_only` runs before every orb: this
  omen on, the route's others off. After the orb the stack is read: none gone = the run stops and says so.
- Where the screen can't be read (Mac, an odd color setting) the app goes by its own clicks and reads the stacks of all the route's omens
  after every orb: a wrong start is found after one orb, and the run stops. 1,400 random runs were compared with what the fake game used.
- Known: Stop in the middle of an orb can leave the count one off. Omens that aren't in the route can't be checked (the log says so).
- Off again: at the end of a run, when it's paused, and before a step done by hand. Not with the mouse in a screen corner, with the item
  hanging on the mouse, or under another window: then the text says that the omen is still on.
- Tried in the game with a magic ring (claude_test\ingame_omens.py): Regal; Stop between omen and orb; the omen on before the start; then
  Exalted + Sinistral twice and Exalted without. 3 Exalted, 2 omens, both on prefixes, the last orb without one, as the page said.
  Not tried: Whittling, essences, a stash tab of bases, other screen sizes, a Mac.
- Tests: tests/smoke_omens.py, with real pictures of the border (tests/omen_borders.png).

## Missed clicks and the player's own waits (2026-12-23, owner's wish; in 0.19.0)

- Late answers: a roll that came 2.9 s or more after the click was taken for a missed click, and a hit could be rolled over. After a
  miss the item is read once more right before the next orb: safe up to about 4.5 s, 3.7 s with Shift held, and the run waits twice as
  long for a roll once that happened. "Wait for a roll to show" is a lower limit: 1500 ms are about 3 s, since copying takes time too.
- Not counted: an orb when the item was picked up (the game missed the right-click on the stack), dry runs, items that were finished before
  the first orb (craft log). The craft log keeps "Stop at" apart, and the luck card goes by the stats the run was for.
- A full tablet still stops the run with "Exalt to fill open slots" on, as before. Going on with Chaos Orbs would be nicer: owner's call.

- **Bug in every version up to 0.18.0:** when the game missed one left-click, the orb stayed on the mouse. The retry's right-click put
  it back and the left-click after it picked the item up: "No item under the Item position any more". Shown in the game with the
  app's own steps (claude_test\ingame_miss.py). Transmute & Augment and waystones went on to the next stack and did the same.
- Now `_drop_orb` takes the orb off the mouse after a missed click and at the end of every run: a right-click on the item
  (`_item_at`), twice, since the game can miss one of them and it does nothing without an orb. `_in_hand` says whether one can be
  there: True after the right-click on the orb, "maybe" after the left-click until the item shows a new roll, False when nothing is at
  the item's place any more (then no more clicks there). If a run ended between the two clicks, its message says how to put the orb
  back. At the end of a run nothing is clicked when another window lies over the item (`game_at`, Windows only).
- Not with a short press of Shift, as first built this morning: the owner put a skill on Shift, and one press closed his stash. Shift
  is only pressed with the switch above, and with the mouse in a screen corner (emergency stop: no more clicks there).
- An item that looks the same isn't always a missed click: a Chaos Orb can bring the same roll again. `_same_roll` reads the stack:
  one less = used. So "Chaos used", the luck card, the craft log's uses and the player's maximum go by orbs really used.
- After a miss the same stack is tried again: Chaos spam up to the stall limit, Transmute & Augment and waystones 3 times
  (`_Stuck`). A planner route stops at once, as before: its orbs are dear, and an omen may be on.
- Settings > Clicking and reading (`WAITS`, read by `_waits()` for every run and look): wait before each click 30 ms, after each click
  120 to 360 ms, copy keys held 50 ms, item text 150 ms, new roll 1500 ms, and a button for the normal ones. A run starts with 120;
  after a miss `_slower` goes halfway to the second number, then all the way. `_waits_note` logs which wait worked. Settings from
  before get a second number of three times the first. The wait is never picked at random: Claude declined that part, because it
  can't fix a missed click and only makes the clicks look human to the game.
- Stop (F8) no longer reaches the game while a run is on (`_key_filter`, Windows only): the game saves a screenshot on F8 and
  misses keys meanwhile, so the orb stayed on the mouse. Without a run F8 is the game's as usual.
- Tried in the game, about 7 Chaos Orbs (claude_test\ingame_waits.py, ingame_drop.py, ingame_stop.py): two missed clicks in a row of
  runs, F8 between the two clicks, F8 with Shift down. The item stayed in place, the count was right, nothing stayed on the mouse.
- The same on the other two pages, 09:40 with the owner there (claude_test\ingame_two.py): a white ring on Transmute & Augment and two
  waystones in the inventory grid, the first click with each orb on each item missed. 1 Transmutation, 1 Augmentation (the last one of
  its stack) and 2 Chaos Orbs used, as the pages said. Nothing moved, nothing stayed on the mouse. A miss costs about 4 seconds.
- With a skill on Shift (Bone Cage), 10:25 (claude_test\ingame_cancel.py found the way, ingame_fix.py tried it): a missed click on
  Chaos spam and on a waystone, Stop right after the right-click on the orb, and the switch. 2 Chaos Orbs, as the pages said.
  Not tried in the game: a PC that really is slow, the corner, a Mac.
- Found on the way: the text under LIVE STATUS was cut off on small screens with larger Windows text. It follows its card now.
- Found on the way, there since 0.10.0: the craft log's line for a Transmute & Augment run with picked stats had the item type,
  stats and stop number of Chaos spam. `_clog_start` takes the page's own now.
- Tests run on Windows for a release, where `game_at` and `screen_part` look at the real screen: a fake game has to replace both.
- Test scripts for the PC: `app.clog.enabled = False` doesn't keep them out of the owner's craft log, every start switches it on again.
  Use `app.vars["craft_log"].set(False)`. The runs in his log up to 23 Dec 09:40 are such tests (real orbs, real rolls).
- Seen, not changed: stopped in the middle of an orb, Transmute & Augment and waystones leave that orb out of their count. Transmute &
  Augment runs that older versions logged keep the wrong stats.
- Tests: tests/smoke_waits.py. 17,000 random runs with missed and late clicks, same rolls, stops, small stacks and a skill on Shift
  were compared with what the fake game used (not in the repo).

## Safe's own helper, and "Is it safe?" (2026-12-23, owner picked 1, 2, 3 for Safe and 5 for both; in 0.20.0)

- Why: a player lost 50+ Divine to a wrong omen click and a step in the wrong order (Reddit 1u7y0od, search preview); hard-to-read text and
  sore hands are common complaints; GGG's own docs are wary of downloaded tools. Left out on purpose: blocking the click after a hit (a
  forum answer, thread 4019179, says that gets you banned; from a player, not GGG).
- `poe2_voice.py` (no GUI): `item_words` (what changed since the last copy, what comes next), `orb_words` (is the copied orb or omen the
  one for this step), `light_text` (stash search by the mods' own names: `"r .(virile|of magma). \("`), `Voice` (Windows' SAPI through
  ctypes, `say` on a Mac: newest sentence cuts off the last).
- Hearing the key: `_key_filter` -> `_hear_copy` -> `_read_copy`. Only in Safe, on Windows, with the live helper open, PoE2 in front, and
  only the player's own key (a press sent by another program is ignored). It waits for Windows' clipboard counter and reads once:
  nothing copied, nothing read. That is GGG's rule: one read per manual key press. F6 still works; right after a copy it doesn't talk twice.
- An omen's copied text is the same on or off, so the app can only ask "Is your omen on?".
- Another item than the last one (many bases side by side) is seen by what no single orb can do (`another_item`), and starts fresh.
- `poe2_trust.py`: SITES is the whole list of websites; `watch()` notes every request through urllib's opener, and a site that isn't on the
  list shows up red. tests/smoke_trust.py fails when the code has a new address. **A new website goes into SITES** (and needs the owner's
  yes). Full says that it clicks and shows no count (owner's pick). "Check my copy": the exe by its .sha256, the script
  version file by file against the release's zip.
- **The signed record in "Check my copy"** (30 Dec 2026, local): an exe that fits its release is also looked up in GitHub's list of signed build records (`TU._record`, api.github.com/repos/.../attestations/sha256:...?predicate_type=provenance,
  no login, 60 questions an hour). `LAST_WITHOUT_RECORD` = 0.31.1: up to there none is no alarm, after it that's odd and orange. No answer is "couldn't be checked", never fine. The app doesn't check the signature and says so.
  Since July 2026 the answer has `bundle: null` and only an address on another site: the app doesn't go there, so it mostly sees *that* there is a record, not what it says. The filter `provenance` and `initiator: user` matter:
  with immutable releases GitHub writes a record of its own for every release, whoever uploaded the files. The answer's form is from the documentation; no real one was seen, there was none yet.
- **SECURITY.md** (30 Dec 2026, local): the same for people without the app. Its table of websites is `SITES` word for word, and tests/smoke_trust.py also pins what the page says about the screen, the keys and updates.
  GitHub's private reporting is off, so it points to issues. **When the owner switches it on:** in "Something is wrong?" replace the sentences about a hole by the link github.com/Tooshort14/RollsOfExile/security/advisories/new, and
  take the check for "report a vulnerability" out of tests/smoke_trust.py.
- `watch()` runs before the window is there, so it must never raise. One damaged certificate in Windows' own list makes Python (3.12 and older) refuse
  every secure connection: up to 0.23.0 the app didn't open then. `_skip_damaged` takes them one by one and leaves the damaged ones out; the check of
  every website stays on (25 Dec 2026, from PoE1 e52c404, which only opened again). The same for SSLKEYLOGFILE with a place Python can't write.
- Tried on the owner's PC, 23 Dec 2026 (claude_test\\ears_pc.py, game 1.0.1): the voice starts in 6 ms (169 ms the first time), Ctrl+Alt+C
  on a ring and on orbs is heard, read once and answered in about 0.1 s, nothing under the mouse reads nothing; the stash light follows
  the rolls. The test pressed the keys itself with the "sent by a program" check off. Not tried: a real finger on the keys, the
  finished "Copy search text" text in the game (each part of it is: names, bracketed choices, `\(`, see docs/crafting_mechanics.md), other
  languages, a Mac.
- Tests: tests/smoke_ears.py (every stat of every item type against every other mod), tests/smoke_trust.py (both editions).
- Known, not changed: the luck card doesn't count the price of Hinekora's Lock.

## Pictures of the app, and two layout flaws they showed (2026-12-23)

- `SCREENSHOTS.md` with `docs/screenshots/` (13 Safe, 6 Full; safe_better and safe_tablets of 0.32.0, the others of 0.31.0, 30 Dec 2026; two of them on the README too; 1300 wide, example items and prices): the address to give players. Taken without
  a PC from the real app with a simulated game; nothing in them is the owner's.
- Stash scanner: the list's scroll bar lay over "Open in Item check" and "Price check" (both in row 3). Home: the banner's lines lay over each
  other when Windows shows text at 125% or more. Both fixed after 0.20.1, tested in tests/smoke_window.py. Not released yet.

## Linux and Mac, Safe edition only (2026-12-23, owner: "I don't want steam deck. Just do Linux and Mac."; local until the owner says push)

- **What differs is in `poe2_desktop.py`** (folders, clipboard, keys held, window in front, wheel, fonts, signs, certificates) and `poe2_ears.py`
  (hears the player's own Ctrl+Alt+C). Windows keeps its old code. Voice: `_LinuxSpeech` in poe2_voice (spd-say, then espeak-ng). Alerts:
  `linux_sound`, `linux_note` in poe2_alerts. There is no Full version for them: the updater never offers another edition's file.
- **Clipboard on Linux** without xclip (most computers don't have it): own reader and writer over the screen's connection (python-xlib, which
  pynput needs anyway). XFixes counts each new owner, so the same item copied again counts too. Reading only after a press.
- **Ears** look at C, Ctrl and Alt 50 times a second, only with the live helper open. The count is taken *before* the press: the game can be
  quicker than the look. C is found by what the keyboard types; without a Latin C the key in its place (54).
- **Which window**: Steam's class `steam_app_2694490`, or the exact title (a browser's "Path of Exile 2 trade" doesn't count).
- **Folders**: Steam's libraries from libraryfolders.vdf (other drives), Flatpak and Snap; the game's settings under compatdata/2694490.
- **Fonts**: Selawik (Microsoft's free font, as wide as Segoe UI) and DejaVu in `fonts/`, by a font list of the app's own. Our names have to come before
  the include of the system's list, or its rules win. No colour emoji (older Tk crashes). Four signs aren't in them: `DK.sign`.
- **Packed file**: `tools/build_safe.py` (Linux: one file; Mac: an app in a zip). The build puts LD_LIBRARY_PATH back for programs it starts and looks
  for the web certificates where other systems keep them (without that nothing online would load on Fedora or a Mac).
- **Tests**: `tests/smoke_desktop.py`; with Xvfb and python-xlib also on a real screen with a stand-in for the game. Seen here: the packed Linux
  file starts in 1.2 s, finds the log, shows a buyer, hears a copy, says the wrong orb, updates its own running file, 150% text.
- **NOT tried**: the real game on Linux (Wine/Proton), Wayland, a real Mac (all Mac code is written blind: where the log is, which keys copy an item,
  whether the key question works without a permission), how it sounds. The helper can be hidden behind a full-screen game: the voice still helps.
- **Entirely separate from Windows** (owner, 23 Dec 2026: "no way a windows user can accidentally download the Linux or Mac versions"): the downloads
  get a GitHub project of their own, `UP.OTHER_REPO` (Tooshort14/RollsOfExile-Linux-Mac; the owner has to create it). Never a Linux or Mac file, not
  even a test one, in a release of the main project. `UP.home()` says where a copy looks; build-exe.yml runs only in the main project.
- `.github/workflows/linux-mac-test.yml` runs only for the branch linux-mac-test: builds both, tries them on GitHub's machines and puts pictures and
  test output in `test-results` on that branch. No download. Text for testers: `docs/linux-mac-release.md`.
- **Out for testers since 23 Dec 2026, 23:20 PST:** 0.20.1.1, Linux only, in the project for Linux and Mac (github.com/Tooshort14/RollsOfExile-Linux-Mac). How it's
  filled: `tools/export_linux_mac.py VERSION FOLDER` into a clone of it, commit, push to main; its own recipe builds, starts and publishes the files. The
  first one was exported without the Mac line in the recipe and with "The Mac file isn't here yet" on the page.
- **On hold (owner, 24 Dec 2026: "drop all linux and mac testing for now").** No more test runs, no asking for testers, until he says so. 0.20.1.1 for
  Linux stays where it is. What was left to do, for later:
- **Mac: not built yet.** GitHub had no free Mac (capacity, that evening): a job gives up after 15 minutes and shows as cancelled. Look at
  `test-results/results-mac15` on the branch linux-mac-test first (picture, mac_probe answers), then export the next version with both.

## Damage and survivability check (24 Dec 2026, owner: "I want to add that to ours someway"; local until the owner says push)

- What an item, or one line on it, does to the player's own build: Path of Building 2's engine itself (MIT, v0.27.0), not our own maths. It is packed as
  `data/pob_engine.zip` (tools/build_engine.py NEW_FOLDER OLD_FOLDER) and runs in LuaJIT (`lupa.luajit21`) in a process of its own: `poe2_engine.serve`
  answers JSON lines, `Engine` starts and stops it (5 minutes without a question). About 3 s to start, 15 ms an item, 400 MB while it runs.
- 0.27 moved the campaign's rewards from Config to the tree, so older codes lose them: `carry_over` adds them back, and the numbers saved in the code
  itself say which way is right. Checked with three players' builds: 0.26 gave all 345 saved numbers exactly.
- Screens: Build page ("What a new item does to your build", "Your gear, line by line" with "What to look for"), Item check and the F6 popup.
- lupa is optional: the launchers install it once, never blocking the start. An updater up to 0.20.1 leaves `data/*.zip` out, so the Build page has
  "Get the missing file" (`_en_fetch`). `tools/try_engine.py PROGRAM` asks a packed program. It also checks that the program ends by itself and takes its folder with it
  (24 Dec 2026): a packed app unpacks 42 MB into the temporary files at every start and only removes them when it isn't killed, so `Engine._stop` closes its
  input and gives it 15 s (`PATIENCE`). When the window closes first, the engine ends quietly (`Gone`): an error nobody caught shows a window in a packed app.
- Tests: tests/smoke_engine.py (more checks with lupa; a real window under Xvfb), tests/window_engine.py, tests/builds/.
- **Not tried:** a packed Windows exe, a Mac.

## 3-to-1 that pays, stash sweep, best to craft on, upgrade paths (24 Dec 2026, owner: "Do it all except hinekora lock"; local)

- **Prices page, "3-to-1 that pays today"**: `BN.pays(prices, volumes)`. A recipe without both prices is left out. A random result counts as the plain
  average of all that have a price (at least 3; the game doesn't say the chances) and shows how many of them lose. "little traded": under 5 Divine
  on poe.ninja (`volumePrimaryValue`, when the site sends it; not seen with real data yet). "best one hardly sells" (`Pay.thin`): the average beats
  the three only because of results that hardly sell; the card says so when the site didn't send how much is traded.
- **Stash sweep** (Safe's page in place of the Stash scanner): `_build_sw_tab`, `_sw_read`. It hears the same key as the live helper, one read per press; F6
  works too. The answer is a tag at the mouse and "Keeper." out loud. `TL.keeper_searches` splits the search when it's longer than the box holds.
- **Best to craft on** (both editions): Appraise's instant lists pick (`TL.craft_picks`); the button appraises the best 3 one after the other (up to 5
  searches each, only on a click; stops when the site is busy). The line shows the best finish (`AP.finish_order`, on the Appraise page, too), or why it isn't known.
- **What your own item is worth** counts in the verdict (you could sell it instead) and is shown apart: "Your item as it is", "Crafting on top of it", "Your
  item and the crafting". `AP.verdict(own=True)` words it that way.
- **Upgrade paths**: `PC.upgrade_map` (same base, rare, not corrupted, at least half its stats stay; one item becomes one other; latest stage first),
  `PC.upgrade_cost` (the item itself is paid in its own stage; when it goes wrong another one is needed). "Starting here" shows the total without the
  earlier items.
  - The start is 240 earlier items, each stat at its lowest planned tier, with none to every other slot full of random mods (`GD.as_made`). On a cap
    with three stats the extra work came to 18 Divine Orbs that way, 17 from the items its craft really made, 14 from a clean one, 23 from full ones.
  - Another one costs `_pb_worth`: from nothing, even when the earlier item was itself only kept or crafted on. Unknown stays unknown.
  - The earlier item is planned, priced and named at the item level the latest one needs (`_pb_targets`, "later").
  - A planner search is stored as the build item's price only when it began from a white base (`R["own"]`) with exactly that item's stats and level
    (`_pb_planned`, `R["plan"]`). With a later item in the chain the planner never offers bases below its level, however cheap.
  - `PC.COUNTING` is part of every saved price: change it when prices are worked out another way, and old ones are asked for again.
- **Route search** (older problem, found in this review): from a rare, routes that differ only in their magic-item orbs are the same route, and three
  copies took the three places of round 1. `GD._different` leaves copies out: an example at 40 Divine Orbs a base went from 87 to 60.
- Tests: smoke_bench, smoke_sweep, smoke_upgrade. **Not tried in the game.**

## The game in other languages (24 Dec 2026; local)

- **Bug up to 0.20.1:** with "Game language" set, a run would have rolled over a hit: the old lists couldn't read a number with its range ("+130(120-139)"),
  and that is what Ctrl+Alt+C copies. Without the setting it stopped with "choose English".
- Now nothing has to be set and no website is asked: `data/PoE2_game_words.json` (1.6 MB, from Exiled Exchange 2's files, MIT; `tools/build_lang.py FOLDER`, do
  it again after a patch that adds stats or items) has every stat line, item name and label for all nine other languages. `poe2_lang.Words.read` gives the item in
  English and the lines it doesn't know; `AX.english_names` finds each mod's English name by the ranges on its lines.
- A run for picked stats stops at an unknown line (`App._known`): it could be the stat. My regex goes by the game's own words, so it works anyway.
- **Mods by their name and all their lines** (`poe2_lang_mods`, `data/PoE2_game_mods.json`, since 0.24.0): every mod that can roll, with the same number in every language, from the game's own files
  (`tools/build_lang_mods.py`). The word lists are for the rest. 92 to 156 names per language that the lists lacked or had wrong are in it, too. Some languages have one name for two bases (8 in Korean): the
  item type is read, the base is asked once.
- **Search texts in the game's language** (`poe2_search`, since 0.24.0): `Native` makes them for gear, waystones, tablets, Vaal and Safe's live helper. The shortest piece of the line wins that nothing else on such an
  item has: no other stat, no desecrated, essence, Vaal or base line, no mod's name, no word behind it ("— Life, Attack"). If there is none, the page says what else lights up. No `$`: the game can write something
  behind a line. English has its own in poe2_tools and is what it was, letter by letter.
- **The language is known before an item was copied** when the log's last place has Korean, Russian, Japanese or Thai letters (`LG.last_scene`).
- **0.24.1:** two flask stats of two lines ("... Recovered / Removes 15% ...") found every tier, not only the wanted one, in all other languages but Spanish; 91 Vaal texts (none in Korean) also lit up for a mod's name or
  a word behind it. A roll was only ever compared with its own line before: smoke_search.py compares every tier with what the English text finds now.
- **My regex** (0.24.1): his own text is in his game's language, and `poe2_regex` knows the game in English. `Native.asked(search, item)` gives a search that can be asked about English lines: each part looks at what
  the game writes there (`Asked`; the item's own lines word for word, the rest from the lists). So stats, tiers, odds and cost are those of the English twin, and an Augmentation is only used when it can still
  help. Up to 0.24.0 a Korean text was "not recognized" (a second Start), while an English text in a Korean game looked right and would have used every orb without a hit. The bench's "never reforge" box says so, too.
  The words behind a mod's name: 15 per language from Exiled Exchange 2's files, three more in Korean from a player's items; "Damage", "Elemental", "Resistance" and four more aren't known elsewhere.
- **Still English only:** Fast mode with picked stats (`FM`: it goes the normal way and says so; with My regex it works), the app's own screens (claude/korean-update.md), a finished trade in the log.
- Tests: smoke_lang (are items read right, 28 real ones and every gear stat in each language), smoke_lang_mods, smoke_search (is each text exact), smoke_myregex (is his own text understood), smoke_languages (every page
  that takes or hands out something). In a real game: five Korean items of a player and his stash search "생명력|저항". Not tried in one: the app's own search texts, a run, any other language.
- **What a player could tell us:** a copied flask and a charm (their own lines, "Currently has 75 Charges", aren't in any list, so a search text for charges could light up every flask), how many letters fit in the search box, the window's title, the names of the .ini files in Documents\My Games\Path of Exile 2, whether /hideout works, whether BaseType names in his filter
  are English, the last log lines after a buy whisper, a finished trade, a death and a level-up, and whether his items are on both trade sites (poe.kakaogames.com would be a new website: ask first).

## Larger Windows text (24 Dec 2026; local)

- Texts wrapped at a width meant for 100%. `grown(n)` widens them with the letters, but only as far as the window grew (`grow_with`): on a small screen wider
  texts pushed the boxes beside them out of sight. Checked at 100, 125 and 150% on three screen sizes (tests/smoke_window.py; on Linux with the app's fonts).

## Fast mode for Chaos spam (24 Dec 2026, owner's idea "can the app spam the chaos super fast?"; "Once this is working and implemented please push")

- **How:** `poe2_fast.py` (no GUI) and `_fast_ready`, `_fast_box`, `_fast_orbs`, `_fast_true`, `_type_search` in the app. The app types a search for the picked
  stats (by the mods' own names, `stat_search`; My regex goes in as it is), holds the orb with Shift, clicks, and looks at two parts of the screen: the gold line
  around the item (does it match?) and the item's box (is the new roll there?). It copies the item only when the line lights up, every 25 orbs
  (`FM.EVERY`), and when anything isn't clear.
- **It finds everything by itself:** a search for nonsense, one for the item's own name (else for a mod it has now): what changed is the line. Mouse on and off the item: what changed is
  its box; parts that move by themselves are left out. No setting, any resolution. Not found: the log says why and the run goes on the normal way.
- **Measured in the game** (owner's PC, 3440 x 1440, 58 Chaos Orbs): 0.13 s an orb with the real app (5 in 0.65 s) against 1.05 s with a right-click each time and
  the app's own waits. The new roll shows 55 to 121 ms after the click. In 20 checked orbs line and copy agreed 20 times. A run stopped by itself on "+3 to Level
  of all Minion Skills" after 7 orbs (0.93 s; my measuring script, same method). Small cell in a normal tab, 2 x 3 cell and the Currency tab's slot: line and
  box found. An item in the inventory: refused, nothing used.
- **Traps found there:** while an orb is in hand the edge of an item pulses (red 83 to 153 of 255; the light is 200 and more), so the limit has to be close to
  the light. With the orb in hand the item's box is in another place, and the equipped item's box shows beside it. A new roll makes the box vanish for one frame.
- **Never a click before the new roll is on the screen:** then an orb could go on an item that hit. After 1.5 s without one the normal reading takes over.
- A search can light up for items that aren't done (two stats of three): those are read and go on. The other way round must not happen: tests/smoke_fast.py
  checks every stat and tier of every item type against the search engine.
- **Skill slot on Shift:** the game's file tells the key, not whether the slot is empty. New switch "My skill slot on Shift is empty" (`shift_empty`), shown only
  to players who have one there. The owner took Bone Cage off his Shift slot for this.
- Craft log: orbs that weren't read count as used (`clog.unread`), but not as rolls: only the hits are read, and the odds seen would come out too good.
- Off by default, with "Higher ban risk" under it. Full only, Windows only.
- **Speed slider** (0.22.0, owner's idea, 24 Dec 2026: "whoever wants to run at whatever speed"; a hunch, no player's report): `fast_speed` 1 to 6 orbs a second at
  most, 7 = no limit; starts at 3 for everyone. `_pace` waits before every click that uses an orb, also when Fast mode gives up and the run goes on the normal way,
  and after a wait it looks at the item again. A fixed gap, no random parts. The owner didn't want the app to slow down by itself when the game lags ("just the
  slider"), nor a slider for the normal mode. Where the game's "performing too many actions too fast" starts isn't known.
- **The finished app in the game** (0.22.0, 24 Dec 2026, owner's PC, 47 Chaos Orbs): speed 3 stopped on a hit after 4; no limit, 28 orbs: .099 to .15 s apart, the
  item read after 25, no kick, stopped at the limit of 28; speed 6, 12 orbs: .183 to .184 s apart (the look at the item takes two pictures); no limit with My
  regex: the second orb, a fast one, lit the item up and the run stopped. The stack had exactly 47 less.
- **How long a run takes** (owner, 30 Dec 2026: "279 orbs in about 50 seconds but it took 94 seconds"; 0.30.0). His runs of 27 to 30 Dec (65 to 279 orbs, slider at 4, 6 and no limit) all fit 4 s + .32 s an
  orb: about 3 a second, whatever the slider said. .13 s was right for five orbs in a row, but a server answers later at times, the item is read every 25 orbs (1 s, not .5), an unclear roll costs .6 s and
  the start 3 s. Now `FM.seconds` adds those up; `FM.learn` keeps what the last run of 40 orbs or more showed (`fast_seen`: a tenth of the waiting times each, and what came on top), also right for another
  number or speed (tests/smoke_fast.py: within 12%). A run with a pause, or one that fell back to the normal way, teaches nothing. The slider says "up to 6 a second"; "6 times faster" became 3 everywhere. Which part
  is the server and which the missed frame without a box (it waits .25 s more then) isn't known: the log line at the end of a run tells the middle and the slowest tenth.
- Not tried in the game: runs of hundreds of orbs, other resolutions, HDR, full screen without borders off, a slow server.
- **Ctrl+Alt+C can be taken** (found in that test): Claude's desktop app had it as a system-wide shortcut, so the game never got it and no item could be read. Ctrl+C
  gives the same text, also with Shift down. `KY.copy_taken` asks Windows (RegisterHotKey, nothing is pressed); `_plain` then copies with Ctrl+C and says so once;
  when Windows doesn't know (a program with a keyboard hook), the second try of a copy uses the other keys and it's remembered. Safe: the helper hears Ctrl+C too
  when the other one is taken. A scan of many cells: see "Full cells that look empty" below.

## Full cells that look empty (25 Dec 2026, a player's report; in 0.23.0)
The Forgemaster's Bench found no items in a full inventory. What it was on his PC isn't known (asked for on Discord); three causes were found in the code and fixed for every
run over many cells (Bench, Stash scanner, Waystone roller, Transmute & Augment):
- **Nothing brought the game to the front.** Reading never clicks, so a player who pressed the button and then only waited had the app in front, and the copy keys went there.
  `_game_first` does it now before every run and every "test read" (Windows; a minimised game is restored, a maximised one stays; a folder window with the game's name isn't it).
- **One short try for each cell.** When something had Ctrl+Alt+C for itself without Windows knowing, or the game was slow, all of them looked empty. Now the first ten empty
  cells (`DOUBT`) of a run that hasn't read anything yet get a longer look with the other keys. Then it checks which of the two it was: Ctrl+C from then on, or a longer wait
  for every cell (`cfg["late"]`, also in the swapping run after it).
- **The text only said "look empty".** Now also: the game in front, a skill of his on Ctrl, a language without word list, and in the log a game started as administrator.
Tests: smoke_bench_runs, smoke_route, and tests/window_bench.py with a real mouse, keys and clipboard on GitHub's Windows machine, where a second program plays the game.
Not tried in the game.

**A late answer on the wrong cell** (found by the check of that change with a game that hiccups; fixed after 0.23.0): a game that hangs answers a copy seconds later, and by then the mouse is on
another cell. So the text of one item stood in another's place, and the Waystone roller could roll over a finished waystone. Reading twice isn't enough: the second answer can be the late one of the cell before.
- `_Looks` (one for a run, `cfg["looks"]`) remembers every question that is still open: the cell, when, what came. A text counts at once when nothing older is open. Otherwise `_ask_sure` waits until
  two seconds after the last question of any kind (`LATEST`) and looks once more, long. Only then is an orb used or a cell written down.
- `_each`: cells that only looked empty while the game was hanging are read again at the end of a list, up to three times.
- Windows counts how often the clipboard changed (`clip_changes`): a hint for "more than one answer came", nothing depends on it.
- tests/smoke_late.py has the game for it (steady, one hang, one late answer, rest, jitter). 3,000 random runs, before and after: lists 1,710 missing, 255 in the wrong place, 1 with another item's text ->
  47, 4 and 1 of about 36,000 cells; roller 1 finished waystone rolled over and 40 clicks on empty cells -> 0 and 0. Without a hang 24 cells take 11.8 s instead of 9.4. Not tried in the real game.

**The popup in the game** (25 Dec 2026, a player's waystones): it showed the first line of each mod only, cut at 60 letters, "?" for tiers the app has no list of, and it could hang over the edge of the
screen. Now every line in full, the game's own tier (`AX.tier_of`, Item check too), and `DK.beside` puts it beside the mouse on the same screen, again when the build's part comes in.

## Five repairs of the runs, first made in the PoE1 app (25 Dec 2026; after 0.23.0)
Tests play each of them with the stand-in games. Not tried in the real game.
- **An item level that is too low** (tests/smoke_level.py). T1 physical damage on a bow needs item level 82, and on a level 75 bow Chaos spam and Transmute & Augment used every orb. `_cant_come`
  says for each picked stat why no orb can bring it to this item: its level, its base, a rune that isn't in it, a fractured mod. Too few left for the goal: the run ends before the first orb (`_picks_refused`,
  `_out_of_reach`). Enough left: it goes on, and the log names the ones that can't come. A level or base the app can't read counts as "could come". Transmute & Augment looks at every base by itself, a route
  counts what its essences bring (`_route_refused`), and tablets know which kind gets which mod (`_map_cant_come`; 62 of the 86 mods roll on one kind only).
  A wanted stat that is on the item, though no orb can bring it back (`_fleeting`): the run goes on as long as it's there, without Fast mode.
- **A server that is slow for a moment.** An answer more than 3.6 to 4.5 s late was taken for a missed click, and the next orb landed on the new roll. Now the item is looked at until 6 s after the click
  (`_still_coming`, `LATE`), by the clock: counted in looks it was shorter with Ctrl+C, and a hit was lost on a PC where another program has Ctrl+Alt+C. Only when the stack doesn't show exactly one orb less, though:
  its number changes together with the item, not at the click (filmed in the game, see the 0.28.1 entry at the end). A click that really was missed costs 2 s more than before.
  Fast mode went off for the rest of the run after four late answers or four same rolls; now only when four of them come with fewer than five good orbs in between (`_fast_true`). When light and text don't
  agree the item is read once more: the server can have answered right after the first time.
- **Fast mode rolled over hits** (tests/smoke_fast.py; the pictures of the real cell and the real text still fit). (1) In a full tab the first search was a mod's name: the items beside it have it, too, and
  several lit cells were taken for one. Now the item's own name, and the smallest closed line around it (`frame_around`, from the PoE1 app; one side may be missing: PoE1 draws none on the left in a tab's
  first column, not looked up in PoE2). (2) A few changed points counted as a new roll: a name in Discord's voice overlay lit up, and the next orb landed on the real roll (18 of 60 hits at 6 orbs a second).
  `next_roll` asks for the box to vanish for a moment, or for a clearly other text; after a little change alone the run reads the item and the stack (`_fast_late`). A PoE2 Chaos Orb can change just a number (11.3 to 23.3 life
  a second: 1% of the text, tests/fast_text.z), so the size alone can't tell. (3) What Alt shows can stay in the box after a copy: `steady` waits until it is as it was before. (4) The app's own window over the
  box, which counts the orbs, is left out (`own_windows`). (5) After a pause the searches are typed again: the player may have used the box.
- **Alt+Tab in the middle of a run:** the app went on clicking and pressing keys in the other program. `_in_game` asks right before every click, key and copy; with another program in front the run ends, lets go
  of Shift and says why (label STOPPED). It ends and doesn't pause: a pause between the two clicks of an orb would have to check item, stack and hand again (the PoE1 app does that). The app's own window doesn't
  count, or its Pause and Stop buttons would end the run, and neither does a game whose window has another name. Windows' answers (`VO.game_there`, `own_in_front`) weren't tried on a real Windows.
- **Chat keys and the stash search key** gave the clipboard back after 0.2 s: a game that hung for 0.4 s pasted the player's own text and sent it as a chat message. Now after 5 s (`_lend`, `_give_back`), only if
  the line is still there. A key pressed while another window is in front types nothing (`_other_window`); a browser's "Path of Exile 2 ..." tab no longer counts as the game (`VO.is_game`).
- **The stash search box** is empty again after a run with Fast mode (`_search_back`), and as soon as Fast mode goes off. After Stop, in the corner or with the stash closed nothing is typed: the text says "Ctrl+F".

## Words from other players (24 Dec 2026, 0.21.1)
Whispers, seller names and item titles come from strangers. They are data, never part of a program: `poe2_alerts.ps_text` hands them to PowerShell as base64
(it also ends a text at curly quotes, so doubling ' wasn't enough: 0.10.0 to 0.21.0), `mac_note` gives them to osascript as arguments, and Discord messages go
out with `allowed_mentions` empty. `tests/smoke_v010.py` checks it, with the real PowerShell when it runs on Windows (the release build does).

## Upgrades page (24-25 Dec 2026, owner's idea; in 0.23.0)

Owner: load the guide's PoB and the player's own character, say what to upgrade and which stats to go for, never lose a stat the build has to have (his
example: a ring's 6 Strength), use the same information for trade searches, and let the player price the craft of the suggested item.

His answers (one card at a time):
1. Goal: the best next step for the player's own character, with the guide as the end goal. Not a copy of the guide's item.
2. Own gear: the build file Path of Building 2 saves after an import (the app reads it and notices a new save); a pasted code works too. GGG takes no new apps, so
   ours can't log in, and Path of Building's own import must not be started by us (its issue #2928).
3. Needed stats: found by the app, always asked for in suggestions and searches; a clearly better item without them is shown below with the fix. The player can
   lock more stats or take some off.
4. Trade: only on a click. About 20 fitting items are tried on the build and ranked. This is his OK for these searches (he was told "about 3 requests"; it's 3 to 9).
5. On top: a budget plan (second update; built on the branch `budget-plan`, he hasn't seen it yet) and the progress to the guide. Gems and passives: idea list.
6. After seeing the design: "an option that a person would be able to need over resistances", like 90% in PoE1: the boxes behind "Set your own goals".

How it works: `poe2_upgrades.py` is the logic, `_up_*` in poe2_roller.py the page, `poe2_engine.py` answers slots, bases, rolls, try, switch, raise, gear, look, parts and without.
- Two builds. `own_split`: the player's character is `own_code` (from `own_file`, read again whenever it is saved, or pasted); the guide stays `build_code` (My build on
  the planner). The Build page, Item check and F6 then go by his character. `own_got`: what he put on with "I got it" ([place, text]), put on after the engine has settled
  the campaign's rewards, forgotten when the file is saved again.
- "Same fight as the guide": his build gets the guide's settings (a fresh import has none), his own campaign rewards stay.
- Order: his build, the names of his skills, the guide once (`Engine.look`, for the skill he picked), the places, and every skill's damage for the list last (4 s of the
  first 22; now 13 s here for the Titan example, 4 s after a change).
- What an item has to bring = the numbers with a bare base against what the build needs (Str/Dex/Int against Req..., the resistances' total against the build's own maximum
  and that maximum as it is now, Spirit, movement speed on boots, his goals). Short already: only what the old item gave. A stat that kind of item can't have (`cant`):
  from attribute passives if there are some to spare (`fix`), otherwise the place goes to the end of the list in orange.
- What the item's own line has to say for that (`counting`, `on_item`): a point on an item can count twice (Kalandra's Touch copies the other ring: all three real builds
  tried here wear one), more with increased attributes, and on a Smith of Kitava fire resistance counts half for cold and lightning (Coal Stoker) and its maximum in full
  (Forged in Flame). The engine says how much, then one line after the other goes on a bare item and only what is still missing takes another one.
- The lines for it (`cover`): each at the lowest tier whose every roll is enough; a line he keeps at the tier it has; one line for all elements (attributes, maximums) when
  they don't all fit, with the rest on top (`_ways`). A line that is kept and needed goes on once (`brings`).
- A new amulet gets the old one's anointed passive (that costs him extra, the page says so), never what a Vaal Orb put on the old one: Path of Building copies both.
- What to go for: a good rare, not a perfect one (GOOD_TIER 3, GOOD_MODS 5, middle rolls). A goal he hasn't reached counts like 25% more damage or survivability (GOAL).
  The base: the guide's if he can wear it, else the best one by the engine for weapons and plain jewellery (never for wands, staves, sceptres: their base gives a skill).
- Trade without a login: the site refuses every weighted sum ("Query is too complex. ... Logging in will increase this limit."), even with one stat (path-of-assistant,
  pull request 43, measured 22 Dec 2026; the same in poe2brain's source; Exiled Exchange 2's help page says totals count a lot, too). So `search()` asks for so many
  of the best stats (a "count" group) and the needs; the engine decides which item is best. The weighted sum (`best_first()`) is the link "Open the whole list": in
  the browser, logged in.
- `offers()`, 3 requests for most places (one search, twice ten items): four of the good stats first, five when there are more than 300 of those, three, two, one when
  there are under ten. From the real site, 25 Dec 2026, nine places of the Titan example, up to 5 Divine: 13 to 107 items with four, 0 with five every time, and of the
  hundred items tried, the best twelve of each place always had four, never three (it used to fill up with those: 5 to 7 requests). More than 20: the ten cheapest
  and the ten dearest it got: the best body armour, boots and second ring were among the dear ones, "most for its price" among the cheap ones.
- Fewer than 20 with all needs: one more search without the needs that attribute passives can give (2 requests).
- Places wait in line (`up_line`); a change of the build or a wish drops the line. Nothing fits: the best three with what each would cost him.
- "not all counted": lines of an item, its base's included, that Path of Building can't calculate, and the ones he would lose ("Breaks 249 Armour on Hit"). Charm slots and a
  skill that the old item grants are taken away without a number showing it, too (`taken` in the engine): "You'd lose: 1 of your 2 charm slots." under the item.
- The sentence above the items has to be true for every way a search can end: "that fit" because the search asks for his needs, "of the 109" only from the first search, the ones
  from the search without an attribute apart, "The trade site got busy on the way" when a request was refused (`offers`' "cut"), and "doesn't know its base yet" when there are
  items the engine can't read.
- Craft price: all five stats at a good tier on one item cost 1,000 Divine and more in the planner and take it 2 to 3 minutes. So: everything it has to keep and any 1, 2 ...
  of the stats to go for, starting with the fewest that bring 40% of the gain (`easiest`), on the highest item level he can use (cheaper than the lowest one that fits:
  the ring 7.7 instead of 27 Divine).

- Prices: a click on Find it on trade or Price the craft fetches poe.ninja's when the saved ones are more than an hour old (`_up_prices`, like a price check). It doesn't
  answer: the saved ones, with their age beside the result, or the league they are from (`prices_league`, on every page with costs); none at all: no search and no price.

The budget plan (25 Dec 2026): so many Divine Orbs, what to buy with them and in which order. Card BUDGET PLAN (`_up_buy*`), logic at the end of poe2_upgrades.py.
His money can be in Divine, Chaos or Exalted Orbs (owner, 25 Dec 2026): a drop-down beside "I have" and one beside "Up to" (`up_money_in`, `up_budget_in`; `UG.per_divine`, `amount`,
`asking`). Each belongs to its own number: with one for both, picking Chaos at the plan turned "up to 5 Divine" into 5 Chaos. Inside everything stays in Divine; the rates are those of the search.
What is on the page stays in the orb it was asked for in (`plan["money"]`, `out["money"]`): another orb in the box is for the next plan. Keep it looks again for the old money (`_up_same_money`).
The rates change between two searches: what was found before gets its price again at the new ones (`UG.priced`), and a plan starts from the one before (`start`), so it is never worse for the same
money. (Before that, 10 Divine gave a worse plan than 240 Chaos: the site had handed out other items.)
- `jobs()`: the question for every place of the list, the guide's unique where that one is better than a good rare. `stock()`: one question and ten items for each place, the
  five cheapest and five from all over the rest of the 50 the site shows. 18 to 20 requests for nine places. Not more, because each "Open" afterwards takes two of the 30.
- Two maces ask the same question: asked once (`question()` ignores the order of the stats: the second best stat of the one can be the third best of the other).
- With a lot of money the cheap end is no use: from a tenth of what each place gets when all get the same (`least`), only from 100 Exalted Orbs up; fewer than five: again
  without it, then with fewer good stats.
- How that was chosen: seven ways to choose ten items, tried on the real lists of nine places of one character (about 650 items from pennies to 90 Divine; four markets drawn from them for
  each budget). Against the best of the seven each time: this one 99.5% for 10 Divine, 96% for 30, 99% for 100. The others are close, but each has a weak spot: the ten cheapest
  92% for 100 Divine, ten from all over the list 96% for 10, no lowest price 95% for 30 and 100. Trying every item (about 80 questions) would bring nothing more for 10 Divine
  and about 8% more for 30 and 100.
- A second look at dearer items (ten more from 5, 10, 25 or 50% of the money up, for four or eight places) brought 0 to 2% for 8 to 16 more questions: left out.
- `shopping()`: always the move that brings the most for its price, also a better item in a place that has one; every place is looked at again with the others on
  (one more fire resistance ring doesn't help when the first was enough). Then `another()`: the best sum of all places as if they didn't change each other, taken when the
  engine agrees. Against the best possible choice in 160 made-up markets: 98.5% at worst, 99.95% on average. Then the order to buy in: what brings the most for its price first,
  never one that breaks the build until the next is there, if there is such an order.
- Every line counts the ones above it. "I got it" puts the item on, and the plan stays with "yours now". Another change of the build: "Something changed since".
- `up_stock`: what the site said is good for ten minutes, for another budget only when the question is the same.
- Checked: the character with all nine items loaded as a file of its own gives the same 46 numbers as the plan. On the owner's PC with the real site (first version, 26
  questions): 10 Divine, 58 seconds, nine items for 9.4 Divine, damage +106%, survivability +136%. With the version of now and the same market here: 18 questions, +102% and
  +143% for 10 Divine; 2 Divine: 62% of the guide's damage instead of 39%; 100 Divine: 114%.
- What the check of 25 Dec 2026 found, all fixed: a two-handed weapon with something still in the other hand (`wear` in the engine empties it, `clash()` never puts both on the
  list); a belt with fewer charm slots took his active charms off for good (`wear` puts his own ones back before every other set of items); an item for exactly his money; what
  can't be counted (no known price, a base Path of Building doesn't know) shown as "tried" and "nothing worth the money"; a place that got an item from the other ring's
  question and was also called "nobody sells one"; an older price from "Find it on trade" instead of the fresh one; "(now 43%)" of before he bought anything; the plan gone when
  the league's name changes while the prices are fetched; equally fast boots left out because the new body armour is 1% slower; an item that brings nothing any more beside a
  later one (`drop()`); "too complex" called "busy".
- Why a place isn't on the list (`told["rest"]`): nobody sells one, none better, better ones but no money left, or not to be counted.
- Not fixed: the site counts "up to 10 Divine" with its own exchange rate, so one for exactly that can be missing when its rate is higher than poe.ninja's. The other way round, one that costs more at the
  page's own rates was offered (also because the site is asked for whole orbs, rounded up): "Find it on trade" leaves those out now, the plan always did.
- The arrow in the plan counts with the items above it on (`on` in `_why_ask`), Keep it makes a new plan with that line (`up_buy_next`); the places asked for within ten minutes
  aren't asked again.
- Not tried on his PC: the version with 18 questions and everything after it.

The arrow: which stats do it (25 Dec 2026, owner's idea: "a drop down arrow opening that shows what stats are being changed to better help users understand what stats being changed
got the increase or decrease"). His choices: every stat with what it brings and his numbers before and after; in all four places (items for sale, What to upgrade next, Build page and
Item check, one line with the three biggest in the small window in the game); Keep it beside what goes; the design as drawn, all arrows closed at first.
- `poe2_why.py` decides what to ask and makes the list, the engine answers `parts` (both items line by line, the numbers now and with the new one) and `without` (the numbers without
  some lines, or with others). A new stat = the new item minus the same without it. A changed one = minus the same with the old amount. One that goes = his own item without it, against today.
  The base = minus the new item's stats on the old base. Each on its own, so they don't add up exactly: the page says so. Under 0.05% is "–", a line the engine can't count "not
  counted". Two lines of one stat (the base's own and a mod) are one. A resistance that is full anyway says "(you have enough)".
- The same texts and dressing (his runes, quality, anointed passive) as the numbers in the row, so the total is the same: tested for every place. Passives that are switched for an item
  (`fix`) are a line of their own (`with_passives`).
- About 0.3 s an item, asked when the arrow is opened, remembered until another build is loaded (`why_got`); what is open stays open when the page is worked out again (`why_open`).
- Keep it = the line is kept (as with a click on the line of his item), then the place is looked for again with it (`up_after`): 3 to 5 questions to the trade site, the click is his OK.
  Only beside what goes or gets less, on a line of his own item, not when a unique is shown. What was found before stays on the page meanwhile (`was`), and so do the places
  (`up_was`): everything used to vanish for five seconds with every click on a line.
- Found on the way: a two-handed weapon he "got" was counted together with what was still in the other hand (+25% instead of +4% in the test's example). Path of Building leaves the other
  hand out while an item is only tried, not in a build that has both; now the engine empties it (`gone_with`), and every page says what has to go.
- Found on the way, too: a place looked for again while its old search was still ending got lost.
- The check of the numbers (another recalculation: Path of Building's own line objects moved by hand, about 3,000 made-up and 1,900 real items) found, all fixed: a rune's or soul
  core's line came back from the rune's name when it was taken off (so `without` moves the lines themselves now and never reads the item again); a sceptre emptied the other hand
  (Path of Building's table of one-handed weapons has none: while a sceptre is only tried it even drops the shield itself, so the engine adds one to `weaponTypeInfo`); Keep it on
  armour and weapons asked the site for the character's stat instead of the item's own "(Local)" one (`_need_groups`); a line kept and let go at once was still looked for; "Open in
  Craft planner" with the stats from before; "(you have enough)" against his own goals; lines of a unique's other versions. Afterwards: 1,204 made-up items with runes and 705
  real ones without a wrong number.
- Older ones it came across, fixed, too: a skill of the second weapon set couldn't be picked with a guide loaded (its list of skills is empty after a second load until it is looked
  at); a two-handed weapon in the second set; a bow's quiver counted with a one-handed weapon (`tried` takes out what has to go, `gone_with` asks Path of Building's window rule).

Texts that were cut off (25 Dec 2026, seen in a picture just before the release): the notes and marks of an item for sale had a fixed width, and a price like "100 ex (≈ 0.5 div)"
leaves less than that. `ItemCell` goes by the column's real width. tests/window_upgrades.py now looks for cut-off texts itself (`cut`), in a window 1300 and 1240 wide.

**Windows without the owner's PC** (25 Dec 2026, his wish): push to the branch `windows-test` and GitHub's own Windows machines open the Build and
Upgrades pages in real windows with Windows text at 100, 125 and 150% and run every test (.github/workflows/windows-test.yml). Pictures are "artifacts" of the run, `gh api` gets them.
The same pictures are in the job's log as text (base64), for a workspace that can't reach the download. Nothing is published. In the tests real windows open on Windows only
where WINDOW_TESTS is set (tests/own_screen.py). The release build doesn't open them: its screen is 1024 x 768, and the first build of 0.23.0 stopped at that. So before a release:
push to `windows-test` and wait until every job is green. It can't reach the game or the trade site; tests/window_bench.py has a stand-in for the game's window.
Trap: Tk drops a click on a widget that was only just made, without a word (`own_screen.click` waits until it's on the screen).
GitHub mails the owner about every failed run, because the pushes go out under his account (9 on 25 Dec 2026). So a failed try on `windows-test` ends as "cancelled" (job `quiet`): look inside the run
for the failed job. Release builds still mail. Not seen working yet: look after the first failed try.
**A page that jumped up and down without end** (found there on 25 Dec 2026, before the release): with Windows text at 125% and the window's own size the Upgrades page never came to rest
when only a guide was loaded. A text that wrapped at its own width needed one pixel more, asked for it, got the odd pixel of the two columns, fitted on one line, asked for less, lost it
again, and so on. `wraps_in(label)` is the way to do it: such a label asks for no room of its own (width=1). `own_screen.restless` tries 160 widths one by one in tests/window_upgrades.py,
because the width at which it happens depends on the letters. The other pages wrap with `_fit_wrap`, which stops at the second flip.
Found with it on the first day: the letter for the little arrow is tiny on Windows (`triangle` draws it), and with text at 125% the menu's last page was cut off (`SideNav` measures now).
First trial of 0.32.0 (31 Dec 2026, 58b3382): five tests failed, each because of the test itself. Traps on Windows: files come with \r\n (compare after `.replace("\r\n", "\n")`), Tk 8.6.15 calls the arrows
"Spinbox.uparrow", and the limits of 400 and 200 seconds count from before the slow craft calculation (15 s each time). Defender called both zips clean, and the updater test passed in every folder. A failed run does
end as "cancelled" (seen). Before a push: `git clone -c core.autocrlf=true -c core.eol=crlf . FOLDER` and the text tests there show the first trap without Windows.
Second trial (f9c03a5): everything green but two. Tk's own letters on Windows don't grow with `tk scaling` (`own_screen.grow` does it now), and "Every test" ran into the 30 minutes
of its job. The third (0ab808c) showed why, because `run_all.py` names each test now: nothing hung, `smoke_fast` and `smoke_buildbc` just take more than 10 minutes there when four run side by side. The limit is
25 minutes for a test and 60 for the job now. The fourth (fe3b8ba): `smoke_handbook` looked at a page before it was drawn, so it waits now. The fifth (36627c5) was green, and the same commit went out as 0.32.0 at 06:31 on 31 Dec 2026, on the owner's go: 51 minutes to build, scan and try, half a minute to sign and publish.
The signed records are there for all four files, and the app's own check reads them (asked through `gh api`). Not tried: `gh attestation verify`, which can't reach its keys from the workspace. Release builds run the same tests one after the other: **don't release before "Every test" is green there.**

Which builds gain from more than 75% (24 Dec 2026, from the data of Path of Building 0.27.0 and the app's mod data): Smith of Kitava (Forged in Flame: modifiers to maximum fire
resistance also count for cold and lightning) and Acolyte of Chayula (+10% to maximum chaos resistance); anybody with a shield, jewels or the passives in
docs/crafting_mechanics.md. Some to spare on top: Skin of the Loyal (more armour, evasion and energy shield for uncapped resistances), curses and waystones that lower them.

Found and fixed on the way:
- `poe2_engine.warnings` asked for FireResistMax, which Path of Building doesn't give, so it always counted from 75%. Missing<...>Resist is the right number.
- A skill of the second weapon set: 0.27 has sets 1 to 3 (`weaponSet`, places "Weapon 1 Swap" and "Weapon 1 Set 3"), the app looked for the old name. 0.22.0 says "no change"
  for every weapon then.
- The number check of 25 Dec 2026 (twice) found, before anybody had the page: a line both needed and kept counted twice; "none as good for sale" although only the 20
  cheapest were tried; a white base without a price counted as free in the unlucky cost; old prices, those of another league and the rates the app comes with used without a
  word; the maximum above 75% that a shield gives not kept; 42 to 45% of a resistance, or three resistances on one ring, called impossible. All fixed and in the tests.
  Afterwards 1,000 random places (Smith, Kalandra's Touch, increased attributes): what the page asks for was always enough and never a point too much.
- The one after that: a stat he needs or keeps wasn't looked for any more, though more of it still helps ("he keeps 40 life": rings with 119 came last). Now it counts as a good one
  when its good tier is above what every item there has to have. "As good for sale" looks at every ring that a few passives would make fit, not only the best two.
- A third one the same night found: only two of three losses shown; "As good for sale: from" the dear end of a list (now "the cheapest of the 20 tried"); a cut run that read
  like a whole one; "Fix: switch passives" beside a kept line that was missing, too; a unique he can't wear yet; his own runes counting for a line he keeps.
- A campaign reward of two lines lost the second one (`carry_over`; XML readers turn a line break in an attribute into a space: `tree()`).

Tried on the owner's PC on 25 Dec 2026 (Windows 11, Python 3.14, a copy of its own): the launcher fetches lupa by itself, nine places in 6 s with the same numbers as here, 126
real items read (armour, speed, crit and damage equal the site's own numbers on every one), the file dialog, a new save noticed within seconds, the "Open" link finds the
item at its seller, the craft with real white bases (ring 26 s, belt 130 s: it shows how far it is). Not tried: a character really imported from the game (needs his login),
the "Open the whole list" link (needs a login on the trade site), 125% and 150% on Windows.

## Bugs that the PoE1 app had repaired (25 Dec 2026, the poe1-scout's first look; for the update after 0.23.0)

The list of all 15 is in claude/poe1-watch.md. What is worth knowing about the lead's part of them:

- **Map tracker** (poe2_clientlog.py): the last map of an evening was never written (`close()` does it when the app closes), and the clock ran on when the game was closed in a map
  (4 minutes became 544). The log says neither, so the thread that reads it looks for the game's window (`game_open`) and sends `{"type": "gone", "at": last seen}`; the same when the PC
  slept for more than 5 minutes. Areas inside a map belong to it, by their level (at least the map's) and not by a list; hubs pause it (`is_safe`). Two lines with the same seed in maps.csv
  are one map (`history`), the file stays as it is. The names of 81 maps aren't their code: `_NAMES`, from world_areas.json; six of those were wrong in the owner's real log (Ghetto is Ghetto,
  Overlook is Vaal City), so what the game writes in the [SCENE] line counts first, and maps.csv keeps it (`name`). The Realmgate was counted
  as a map. Missions of the Conquerors league are battles on the Atlas and aren't maps. Not seen in the game yet: the level of an area inside a map in the log.
- "Follow the game's log" switched off only said so: the thread read on (found while testing). `_log_thread` is the one reader now; another one there, or none, and it ends.
- **A mod with one tier is no T1** (`TL.scan_row`): the game writes "Tier: 1" on every mod of a jewel, a tablet and a waystone.
- **Luck card**: a share is two numbers, (needed more, needed fewer). Those who needed exactly as many are neither. The card stands over the app's own window, one at a time.
- **The menu** (`SideNav.AIR`): Windows draws an edge of 2 points around every label (Tk 8.6), other systems 1, so a low window that fitted here cut off the last four pages there (1366 x 768
  at 125%). Labels have bd=0 now, and in the tightest step the sections have no title. tests/smoke_window.py draws with Windows' edges (AS_ON_WINDOWS); with real Windows letters:
  `DK.use_fonts` first. It found two more: the stat window's search and rune rows beside a long item type, and a status text wider than its card (`_fit_wrap` stops at the narrower one).
- **Copy keys**: `copy_name()` for a text that is written when it's needed; texts that are always there keep `COPY_NAME`, and `_name_copy_keys` puts the right keys in when a page comes up, a
  Tooltip when it opens. tests/smoke_copykeys.py goes over every page of both editions.

## The number check before 0.24.0 (25 Dec 2026)

Its five findings, all in tests now:

- **Another league from the list** (Prices page, the stat window): the name changed at once and the prices of the league before stood under it. `_league_to` fetches first (`PriceBook.fetch`), then name and
  prices change together (`put`); no answer: he stays where he is. `PriceBook.turn` drops an answer that was asked for before the switch. What was worked out goes (`_other_league`); searches and plans keep the
  league they were asked in; the shop no longer reports the other league's items as sold.
- **Budget plan**: after "Bought it" the box holds what is left (`_up_left`), and the plan after "Keep it" goes by that.
- **My build's tiers** (`match_item`): one made-up rare in five showed a wrong tier as if it was sure. Now: lines that share no mod are worked out apart (`_apart`), `_sets` lists every set of mods and tiers that
  gives exactly these numbers with its chance (weights and the ways its rolls add up), `_likeliest` takes the best one that fits on the item, and what isn't sure to 90% is said on the tile (`Match.other`,
  `open_tiers`). A tier without that note is right in 999 of 1000 made-up rares. Lines that nothing gives exactly (an older patch, typed by hand, sanctified) go the old way (`_nearest`).
- **Map tracker**: average and maps per hour go by the maps that are over, from the start of the first to the start of the one in progress, without the time the game was closed. "-" until one is over. The
  language comes from the places, too: hideouts end with "Hideout" in English (every one in the owner's log), a map's name is compared with `nice_area`; `words` counts for and against, an item or a level-up decides.
- A drop-down named a number that never rolls: "(16-20)% chance to fire 2 additional Projectiles" is "16+".
- **Second look at the league switch**: what was asked for in the league before and came in after the switch still counted (price check, Find routes, Check market, Appraise, the scanner, Load prices), and the numbers in
  "Base price" and "Sells for" stayed. `_same_league()` gives a function that says whether he is still there; a late answer is dropped and said (`AGAIN`). An empty base price is "the base" among the missing prices, not 0.
- **Trade searches** (195,000 made-up items: "any N of M" finds nothing worse): bases and finished items are asked for uncorrupted (`TR.CLEAN`, taken by the real site); whole numbers under 10 are searched as they are ("+3 to Level of
  all Spell Skills" was asked for as 2, the tier below); a two-line stat of which the site knows one line counts as unknown; a Time-Lost jewel is asked for with its own numbers (1-2% Accuracy, not 6-9%).
  Known and left: three crossbow stats whose words change with the tier ("an additional bolt" / "2 additional bolts") can be missed, 61 of 114,351 made-up items.

**Tests on the owner's PC**: work/pc24/t24run.py runs them there hidden and with low priority (32 cores: all in 2 minutes, 15 here), started once by hand; a new `t24run_go.json` starts the next round. It found
what Linux can't: Fast mode rolling over a hit when another program has Ctrl+Alt+C (his PC has that), Python 3.14 and an empty certificate, and seven tests that asked the real PC for the player's keys, the
window in front or Ctrl+Alt+C. Tests of runs set `KY.copy_taken`, `KY.settings_file` and `VO.game_in_front` themselves now.

**In the real game** (25 Dec 2026, 22:47 to 23:20, a Dueling Wand of item level 79 and his Chaos Orbs, Ctrl+Alt+C taken by another program): dry run, LEVEL TOO LOW, Fast mode in the Currency tab and in the first column of a
normal tab (219 orbs in 11 runs, every run used exactly what it said; 6 hits in the 189 orbs for stats that come with 2.7%), starting again with an old search in the box, F8 in Fast mode, a window that comes to the front in a normal run and in Fast mode
(stops before the next click, Shift is up, nothing reaches the other window), the hideout key (the clipboard is back after 5 s; with another window in front nothing is typed), the Stash scanner on a whole tab (144 cells in 72 s), the
Waystone roller on five waystones, the bench's list, Check market and the budget plan with the real trade site. Not tried there: a real three-to-one at the bench, Transmute & Augment, the Alchemy and Exalted step.
It found one bug that every test had missed: **the game ends its lines with \r\n**, and `MapMods.read` looked for `^Corrupted$`, so no corrupted waystone was known as one and a run stopped there (since the first version of the page).
`AX.is_corrupted` answers that for every page now. All tests were run once with a fake game that ends its lines like the real one: nothing else trips over it (three tests compare whole texts themselves).

**What's new** (`docs/whats-new.md`, since 0.24.0): goes on top of the release's text, so the app shows it under "What's new" before the player updates. Its first line has to be `### New in <APP_VERSION>`, or it is left out
(tests/smoke_release.py checks that). Until 0.23.0 that window only showed the virus scan. Write it anew for every release, for players, without names.

**Released** 26 Dec 2026, 00:05 (the owner's yes from 22:43): the build took 17 minutes, 13 of them the tests. The published files were tried on the owner's PC (SHA-256 right, both exes start).
His own copy went from 0.23.0 to 0.24.0 with the steps of 0.23.0's own updater: 58 files, the new window came up after 3 s, three new settings, none of the other 256 changed.

**Korean pages, step 1** (26 Dec 2026, the owner's yes to claude/korean-update.md: a Korean speaker reads every page before it goes out, updates don't wait for Korean, only Korean for now):
- `poe2_screen.Shown` turns stats, item names and types into the game's own words, only where they are shown: Item check, its popup, What can still roll, the stats window, the picked stats, Search regex.
  Nobody translated anything. Behind the pages all stays English: picks, search texts, saved settings, "Copy summary".
- `app_lang` (Settings > WINDOW > App language). A bar asks once when the game is Korean: 1.5 seconds after the start, or when an item or the log shows it. It never switches by itself.
- A line it can't place a number in stays English: 2 waystone and 2 tablet mods. `Shown.line` never shows a number the item doesn't have (a tablet with 1 use left came out with 10, found before any release).
- Not tried in a real Korean game. The five real items in tests/real_korean.txt come out word for word.
- The player says he uses every page and would try crafting once it's Korean.

**Korean pages, step 2** (26 Dec 2026, released in 0.25.0): menu, Home, Item check and its popup, Search regex, Settings, the setup helper, the update bar.
- `data/App_text_ko.json`: {English: Korean}, 535 texts. **Read by a Korean player on 26 Dec 2026**: 178 of 521 improved, all taken over; about 15 adapted because the
  table didn't show him where a text stands (the waystone verdicts) or because it was too long there. Take his words for later pages: 제작 플래너, 검색 정규식, 시세 평가, 경로석 리롤, 보관함 일괄 검색,
  거래소, 인챈트, 테스트 실행, 목표 달성, 내 정규식, 시세 불러오기, 선택/설정/표시 rather than 고르다/정하다/보여 주다. `{0}` takes anything, `{#0}` only a number: use that in short texts, or "{0} suffix" swallows sentences of other pages.
- `poe2_screen.hook` turns the text on its way into tkinter (Misc._options, table headings, window titles, drop-downs). The code never sees Korean: `cget("text")`, `box.get()` and every setting stay English.
  An English app doesn't get the hook at all. Rows of a table don't pass it: `SC.say(text)` there.
- A drop-down has a variable of its own for what it shows (`_seen`); two words that would look the same in Korean stay English in it.
- **To add a page:** put its texts in the file, run tests/smoke_korean.py (no number, key or name lost), look at 100, 125 and 150%. Names of orbs, bases and item types come from the game's words by themselves.
- Terms: the game's own first (접두어, 경로석, 서판, 훼손된; a mod's tier is 티어, the player's choice, and only a waystone's own tier 등급, as in the game); the Forgemaster's Bench is 제련 장인의 작업대 since 1.0 (poe2db.tw/kr, 26 Dec 2026); 쿼드 보관함, 정규식, 옵션, 시세 as Korean sites and players write.
- Still English: the other pages (steps 3 to 5), the voice in Safe, "What's new", the problem report, names like My regex and Load prices on pages that aren't done.
- Not tried in a real Korean game or on Windows.
- Found on the way, in English too: at 150% in a window of 1400 the stat names of Search regex had 24 pixels. `_rx_columns` hides number columns, the last one first, until the name has room (hovering shows the numbers).

**Nothing can be read** (26 Dec 2026, a player; 0.26.0): his Test read gave "Could not read the item" with the right positions and the game in front. His game ran as administrator: Windows
keeps the keys of a normal program from it (the mouse still moves). Running this app as administrator, too, solved it. `cant_read` says so now on every page, unless the app is one itself (`app_is_admin`) or a key
of his is known to be in the way. A run over many cells that read nothing ends with NO ITEMS (`_read_nothing`): a dry run said "Positions and reading work". Test read writes its error in the log, too. New
positions from the wizard or Fill all positions clear an old error. The administrator game itself can't be tried here: only that the text shows up.

**Ready check** (27 Dec 2026, the owner's idea after that player; 0.26.0): a button on the four rolling pages, and "Find out why" beside an ERROR, NO ITEMS or NO POSITIONS there. `poe2_ready.py`
turns facts into lines (no window, no keys), `App.ready_check` / `_ready_facts` gather them, `ReadyCheck` is the window. It reads up to three of the page's items like Test read; it never clicks.
- The app can't see whether the game runs as administrator, and doesn't open the game's process to find out. It names it only when nothing else explains it, with "probably".
- "Restart as administrator" saves, and Windows asks the player. When he says no, the app stays open. It isn't kept: the next normal start is a normal one.
- Not in Safe (no positions, no keys there). Not tried on Windows yet: `run_as_admin` and the window over the game.

**The base list closes on a click elsewhere** (27 Dec 2026, the owner; 0.26.0): `BaseMenu._left` after FocusOut. Drop-downs should all do that; windows that hold work (wizard, Ready check, luck card) stay open.

**Bigger arrows on number boxes** (27 Dec 2026, the owner; 0.26.0): the `TSpinbox` layout in `_build_style`. They were 10 pixels at every text size. Each box is about 34 pixels wider; no page lost anything at 100% and 150%, both editions. `smoke_window` checks the size.

**Appraise counts fractured and desecrated stats** (27 Dec 2026, the owner's fractured Spirit + Trap Skills amulet; 0.26.0): `AP.plain` takes off what the game writes behind a line. Before, such a stat was left out of the hint, the searches and the plan. Still open: the price search asks for the normal stat, never the fractured one, and fewer than 5 listings ends in Unknown.

**What to do with a good item** (27 Dec 2026, the owner: "if i land something really good then idk what to even do with it"; 0.26.0, never asked the real trade site): Appraise
gives one answer on top ("Craft it, then sell it", "Sell it now, or gamble", "Sell it as it is", "Don't spend anything on it yet"), the ways to finish the item under it, a click shows the steps.
- `_ap_deep` (the page) beside `_ap_work` (the scanner's best three, still 9 requests each). `AP.scopes`: fewer than 5 for sale -> T2 -> the fractured stat alone -> not fractured -> another one alone (then `AP.rough`: never
  "worth it" and never "not worth it", because yours has more). `AP.plans`: 3 stats alone, the 2 commonest together, a 4th. Worst case 6 searches to find some + 1 + 5; it stops when `brake.free` is under 2.
- `AP.any_plan`, "any one of these": the first good stat that lands, sold at the lowest of their prices. Needs no extra search. Far cheaper than one certain stat (example prices: 1.6 instead of 4.5 div).
- `GD.best_routes(worth=)`: the selling price. Hopeless routes stop early (181 s -> 9 s on one resistance), the good ones come out the same. Without it nothing changed.
- Weak stats count as room (`AP.weak`), because after Chaos Orbs an item is mostly full.
- **What now?** on Chaos spam after a hit opens Appraise with that item. No orb prices yet: Appraise gets them itself.

**Like for like on the trade site** (27 Dec 2026, the owner's rules, each tried on the site in his Chrome; 0.26.0). In every price search: price check, Appraise, scanner, My shop, Check market, Build crafter.
- **Fractured** stats only against fractured ones, in their own tier, and exactly as many fractures ("# Fractured Modifiers", `TR.fractures`). Spirit + Trap Skills: from 10 Exalted Orbs plain, from 15 Divine with the Spirit fractured; the app had said 342 ex.
  "At most 0" of a "# ... Modifiers" line finds NOTHING: for none use the switch "Fractured: No" (`fractured_item`). A loosened search never drops the fractured stat (`MK.relaxed`), also when the site lists it twice (Spirit has two ids).
- **Any base of its kind** (`TR.by_kind`): amulets, rings, belts, quivers by category; armour by category plus its defences (has: at least 1, hasn't: at most 0). Weapons, bases without defences and unknown bases keep their name. A base to BUY keeps its name (`own_base`).
- **Clean bases**: a rare with three mods or fewer is held against ones with as many open slots ("# Empty ... Modifiers"): nothing to annul. Appraise does it on both sides (`with_room`), shows full ones apart, and says when weak stats or missing listings make the price rough. (Full ones asked MORE that day, 20 against 15 Divine: asking prices.)
- **Quality** (`quality_at_most`): jewellery without quality only against others without, because it raises the numbers. One with quality against all: the site's "at most 20" finds only those that have some. "Quality at most 0" works. Armour and weapons: the site counts them at full quality.
- Corrupted against corrupted; never mirrored or sanctified ones for a craft (`TR.CLEAN`).
- Appraise prices = the three cheapest sellers (`AP.quick_price`). `GD.fill_up`: the cheap try, Exalted Orbs into the open slots, nothing repaired, sold either way.
- One or two as clean as yours for sale is no market price, but it's named with its price (`out["clean"]`), the link shows it, and no way is advised that brings less (`AP.ask_first`). The same when the item's own
  base sells for more. Real case, 27 Dec 2026: Spirit + Trap Skills not fractured, full ones 12 Exalted, on its own base 184 Exalted, the only clean one 16 Divine; the page advised to fill it with orbs.
- **Check of all changed numbers before 0.26.0** (27 Dec 2026), fixed with tests: Appraise took the rates from before the prices it had just loaded (11.9 Chaos on a new install); mirrored and sanctified items got crafting
  advice; a fracture on a dead stat wasn't counted (`dead`); a refused search said "nobody sells one"; green profit beside "Unknown"; "1 in 2" for 40% (`AP.odds`); its own quality on jewellery (`TR.own_quality`).
  My shop counts mods, not lines (`mod_count`), and compares rares and magic items corrupted with corrupted, like the other pages.
- **T1 stats nobody pays for don't make a keeper (28 Dec 2026, the owner's yes; 0.28.1):** `AP.JUNK` / `nobody_pays`: reduced attribute requirements, light radius hybrids, life or mana per kill, life per hit.
  They don't count for "At least T1 mods" nor in the T1 and T2 columns, but still show under Best mods. A list of what's worthless, on purpose: counting only `WANTED` would drop minion levels on helmets, spirit on body
  armour, additional bolts and more, and what isn't a keeper may be thrown away. Rule of thumb, no market check behind it; thorns, leech, mana and attributes go on counting. Tests: smoke_sweep.
- **Weapons by DPS, and item types on the stash pages (28 Dec 2026, a player's good swords were called "not worth it", the owner's yes to all three; 0.28.0):**
  `poe2_dps.py` reads a weapon's DPS as the trade site counts it (20% quality). It shows on Item check, its popup, Appraise and as a column on the stash pages, and "Hits hard" makes a weapon worth a look whatever its tiers.
  The line for that (`DP.bars`): three T2 physical damage stats on the best normal base, or fire + cold + lightning at T1. Two T2 stats was the first idea: 541 on a two hand sword, 3 Chaos on the site. Cheapest
  asking prices at the line on 28 Dec: two hand swords 4 Divine, one hand 2, quarterstaves 10 Chaos (physical) and 15 Divine (elemental), elemental bows 12. The other types weren't tried. Look again each league.
  Appraise asks for a hard hitter's type with 95% of its DPS on any base (`TR.by_dps`), 85% when there are few; what isn't in the DPS (crit, skill levels) stays a stat of its own. The item types (`TL.type_wanted`): every type,
  only these, all but these; blocked ones stay in the list and are never keepers; an old `sc_cls` becomes a list of one. Tests: smoke_dps, window_types, window_dps. Texts on Appraise wrap at the room they get (150% text cut them off; `wraps_in`, `most`). Costing one way to finish takes 45 to 60 s, as in 0.27.2. Tried on the owner's PC (28 Dec, a test copy in poestuff\claude_test, Safe): two real two hand swords read right (332 and 158 DPS, tooltip and base + stats agree), the F6 popup in the game, Appraise on the real
  trade site with a made-up 832 DPS sword (10 sellers of fuller ones at about 33 Divine, one clean one at 59; 4 to 5 minutes, nearly all of it the crafting costs), the stash sweep and blocking a type. Found there and fixed: "Best to craft on" still offered blocked types
  (`row["wanted"]`, seen working there afterwards, also after a restart). The sweep ignores Ctrl+Alt+C sent by a program, on purpose. Not tried: a real strong weapon, the Full version's scanner on his PC. Korean texts are missing.
- **A guide's stages on Upgrades (28 Dec 2026, a player couldn't find how, the owner's yes; 0.27.2):** the card has the stage list, "Add as another stage" and "Load build file" itself;
  same code as My build (`_pb_add("up")`, `_pb_place` says which page's line and name form answer, `_pb_name_form`). What a click did stands in its own line (`up_gsay`): the watcher of his own
  file redraws `up_gnote` every 3 s and wiped errors. Fixed with it: a wrong paste forgot the added stages (`_pb_load` cleared `pb_extra` before it could read the code); a build file's name was
  taken for a class ("is it the right one?"); the heading showed the first stage's level (`Stage.level`, `.cls` from `add`). A build file still has gear only, no numbers.
  Tests: smoke_stages (window_stages.py). Tried on the owner's PC (28 Dec, a test copy in poestuff\claude_test, Safe) with the two real .build files of a Mobalytics guide, a stage from a code beside them, a wrong paste and a restart. Korean texts are missing.
- **Found on that PC run and fixed (28 Dec 2026; 0.27.2):** "Buy it instead" for a build's item works for about a minute (it does the craft again): now the button says so (`_g_buy_word`, `_pb_now`).
  Drawing the routes again made the page jump 400 pixels: `_hold_page`. Finding routes again put a new "Checked" time on an old buy price: `t_buy`. A base's own line showed "[Resistances|Cold Resistance]":
  `load_base_stats` cleans it. "Buy bases on the trade site" opened the right search in his Chrome: white, item level 65+, cheapest first, 5,085 matches.
- **Short craft steps (28 Dec 2026, a player found them wordy and uneven, the owner's yes; 0.27.1):** a step says want / use / miss, one stat per line with the lowest roll that
  counts, on every step where a stat can land (`listed`, `asks`, prefixes first). Titles are the currency only (`short_act`; `_act_text` stays for sentences). Line kinds "how" and "basics"
  (`BASICS`: click instructions, general background, the "Read this first" card) show only with "Explain the basics" (`g_basics`, off, not touched by Start over). Warnings are never one of those
  kinds. A "Then" line never uses the same words for two steps; reforge = all lines full, one swap = only the needed side full. Odds, costs and routes are as before.
  "Buy bases on the trade site" on step 1 opens the search (`_g_buy_base`: base, item level, normal, not corrupted, cheapest first; for a part-done route the magic ones with that stat): a link only,
  the app makes no request. The live helper lists the missing stats this use can land (`advise()["want"]`). Test: smoke_steps. Not tried: in the game, Korean texts.
- **From a crafting video (28 Dec 2026, the owner's yes to all four; 0.27.0):** Void Flux's tiers from poe2db's table (`flux_result`; it was too low for 5 of 8); two essences on an item with
  Astrid's Creativity ("crafts" on the item, `crafted_on`); "Buy it instead" for every plan (`_g_buy_check`, `TR.plan_query`: one search on a click, kept until the plan changes or the app closes; items with a
  fractured stat are left out, the owner's rule of 27 Dec); quality, sockets and runes in the last step (`quality_orb`). `tests/smoke_plan_extras.py`. Tried on the site in the owner's Chrome: 38 staves with
  three of a player's stats, none with all six. Korean words still to do.
- **Essence-only and Bloodforged stats on a copied item (28 Dec 2026, 0.26.2):** `AX.special_mod` finds them by their words (their names aren't in the pools) and puts them in the row's `special`;
  `GD.item_from_analysis` uses it. Before, all 256 were unknown: the helper sent a player to a new base right after his Perfect Essence. The essence step names the stats it can take, and the
  helper's "Chance" line for Chaos and Perfect Essence says "removes a mod you don't want" (that is what `GD.advise` works out). `tests/smoke_own_essence.py`. Seen on a real copy: the game
  calls such a stat "of the Essence" (header "Crafted Suffix Modifier").
- **Start over and "My item" (28 Dec 2026, after a player got stuck; 0.26.2):** "Start over" (`_g_reset`) sets back `G_PLAN` only: not the build, orb prices, "omens
  without a price" or the live helper. It asks when there is something to lose. "My item" without a fitting item: `_g_need_say` shows what is wrong with two buttons
  (read it / white bases) that go on with Find routes. A search is stopped by raising in `prog` when `_g_seq` moved on. Routes carry what they were asked for (`_g_asked`): when the plan
  changed during the search they are not shown (0.26.1 and before put the old routes under the new stats). `tests/smoke_planner_reset.py`. Korean words still to do.
- **Make it +4** (`poe2_plus_four.py`, owner approved the sketch 27 Dec 2026; 0.26.1): a way of its own in Appraise (`plus4()` in `_ap_deep`, it stays when the market has nothing else to say) and the
  step after "Done" in the Craft planner (`GD.plus4_kind`). The sale price is asked for what surely stays on it: +4, the quality prefix, no good prefix the essence could take. Facts and sources: docs/crafting_mechanics.md,
  "Catalysts". Open: one catalyst = 1% on a rare isn't confirmed in the game (34 is the most it takes). Not tried in the game.
- Under the headline of Appraise stands "A suggestion, not a promise" (the owner, 27 Dec 2026, after 0.26.0: nobody has crafted and sold an item by its advice yet). In the README too.
- Custom route on a fractured base (`TR.with_fracture`): the finished item always has that fracture; "any 2 of 3" is asked of the other stats only. Before, it also found items without it.
- 3,100 random items through Appraise with a made-up market (27 Dec 2026): no crash, no advice below the item's own price.
- The site's own lists: api/trade2/data/stats (36 pseudo lines) and data/filters. Weapon damage (`dps`, `pdps`, `edps`) is used since the DPS searches (above).

**Security check** (26 Dec 2026, the owner asked; fixes in 0.24.2, all in tests/smoke_security.py):
- `BD.unpack` stops at 40 MB (388 KB of text took 770 MB before); a zip with build files and pobb.in's answer have the same limit.
- `UP.download` installs nothing without a checksum of 64 digits. It protects against damage, not against somebody with the owner's GitHub account: he has two-step login on, a lock on main is still open.
- `AL.powershell()` and the .bat launchers name Windows' own PowerShell with its whole path.
- `EN.closed` runs Path of Building's code without files, programs, ffi, Python or ready-made bytecode (`WALLS`). The numbers of both test builds are the same to the last digit. After a new engine: a missing
  function there shows as "attempt to call a nil value".
- The release is built from `tools/requirements-first.txt` and `tools/requirements-build.txt` (exact versions with SHA-256), and GitHub's tools are named by commit. **To take a new version:** change it there by hand.
  The script version's launcher still takes the newest pyautogui, pyperclip, pynput and lupa on a player's PC. The Linux and Mac builds do, too (on hold).

**Releases that anyone can check** (30 Dec 2026, the owner's yes to six things; local, the workflow never ran on GitHub yet):
- *The review is about one commit* (30 Dec 2026, found by the safety check itself): `release_text.unseen` names every file that changed after **Reviewed commit** in docs/safety-review.md, and the build stops.
- *No clean scan, no release* (`tools/virus_scan.py`, tests/smoke_scan.py with made-up answers): 0x800106ba means that Defender's service was off on GitHub's machine, for a moment (0.31.0 and 0.15.0; the same machine image scanned
  0.30.0 fine). It ends with the same code 2 as a finding. Five tries in about 8 minutes, each starts the service and gets the newest list; a finding stays one. Then the job fails and says what to do. No switch gets around it.
  VirusTotal only informs. `--try` is a step of windows-test: **look at it there before the first release.**
- *Proof of origin*: build-exe.yml has two jobs. `build` may only read and leaves no key in the folder; `publish` runs on Linux, builds nothing, looks once more (`release_text.py ready`), signs with actions/attest and publishes. Four records are
  enough: the PoE2Roller-named copies have the same SHA-256, and a record is about that. Only main publishes. action-gh-release 2.6.2 makes a draft, uploads and publishes last (read in its code), as immutable releases need it. It keeps the
  text of a draft that a broken try left, with the old SHA-256 numbers, so that draft is deleted first. GitHub not answering used to count as "new version": now it stops the job.
- *CodeQL* (codeql.yml, python and the workflows): GitHub's own "default setup" has to stay off. *bandit* over the app and tools: 14 of medium. Four are one real mistake: XML can have a list of words of its own (DOCTYPE), and
  8,000 pasted letters of a build took 520 MB; gigabytes were possible. `BD.xml_tree` refuses it, and is the one place that reads XML. The other ten are false alarms: seven times "urlopen could open file:" (the addresses are ours, or
  from GitHub's, the trade site's or VirusTotal's answer, or checked like the webhook), three times "755" for a program that has to start.
- *A second look, published* (`docs/safety-review.md`): the safety-checker writes it for each version, the build refuses to start without it, the release's text links to it (`tools/release_text.py`). It is the empty form until the next version.

**Open after 0.24.0** (small things seen while testing, none of them decided):
- A run stops at Alt+Tab. Pausing and going on would be nicer; going on in the middle of an orb is the hard part.
- In 0.24.1: "Fill all positions" knows the Orb of Alchemy, Annulment, Chance and Fracturing too, and the Perfect column is
  measured. It read the owner's whole Currency tab in the game (0.35 s a slot, no click); the names of the empty slots come from the faint picture of their orb.
  Five entries went out (Omen of the Sovereign, Verisium, Breach Splinter, Sanguar): they only lay in the free slots at the bottom on the day it was first
  measured, and it put them over a player's own pick. Not tried with a real Orb of Alchemy, he has none.
- Two stacks side by side with exactly the same text count as one item in the Stash scanner (it takes them for one big item). Real items never have the same text.
- Custom route starts with "Base price 0": visible, but 0 is not what a base costs. Empty would say "unknown".
- The Stash scanner needs half a second for each cell, also for the empty ones.
- In 0.24.1: "What's new" shows headings, bold words and dots instead of GitHub's ###, ** and - (`UP.notes_lines`). Players see it from the update after that one on: the
  window belongs to the version they have.

**Verify skill and the 3-tries check** (27 Dec 2026, the owner asked):
- `tests/verify_app.py` opens the real app behind a fence (`Guard`): stand-ins for pyautogui, pynput and pyperclip, no internet, no other programs, an empty settings folder, no game log. `tests/verify_steps.py` is rewritten per change.
  Owner: on his PC first (second monitor, never while the game runs), else GitHub's Windows (job `verify` in windows-test.yml, branch windows-test, a yes for each push).
- It can't try: clicks in the game, trade searches, live prices, the player's hotkeys. Clicking with a stand-in for the game is `tests/window_bench.py` (GitHub only).
- `.claude/hooks/check.py` sends a failure back 3 times (it was once), then Claude has to stop and say what's wrong. Too slow (540 s) counts as failed; before, the hook was cut off at 300 s and that passed silently.
- `.claude/hooks/check.py` counts only the session's own edits (30 Dec 2026): each session start notes the code as it is, so a cloud check that changes nothing runs no tests. Before, code fetched since the last green run set them off, and a 2-processor cloud machine needs about 9 minutes for the quick tests.
- `run_all.py` lists tests that need tkinter as "NOT TESTED HERE" where a computer has none (the cloud), never as passed. smoke_dps checks its numbers there and leaves out its windows: listed as "WINDOWS NOT TESTED HERE". smoke_desktop's font check skips poe2_clientlog.py (its Chinese signs are patterns for the game's log, never drawn).
- Tests: smoke_hook, smoke_verify_app.

**1 Divine is "unknown" until prices load** (27 Dec 2026, the owner chose it over "marked as old"):
- `_rates_shown` leaves out a rate that is only the number the app came with (11.9 and 33.4). Home and the rate line on Prices use it; the two tables there use `_rates_book`. Home draws its boxes again by itself when a rate changes.
- A price check (Prices, F7, "Last price check" on Home) without a rate shows prices as listed, each currency on its own line, nothing converted (the owner, the same day). `MK.by_currency` groups them; Chaos, Divine and Exalted come before other orbs, so junk listings never make the headline.
- `_conv_now`: a search asks for the converter after the window took over the rates just loaded. Before, the first check could count a Divine as 11.9 Chaos and show it at 25. Price checks and Net worth use it.
- Costs elsewhere still go by the numbers the app came with and say "old prices".
- Net worth without a rate: a unique counts only when everyone asks for it in Divine, else it is unknown and not in the total. "Price uniques" asks again for those once there is a rate (`nw_norate`).
- My shop without a rate (`conv` None): only listings in the item's own currency are compared, and there is a new price only when that comparison is complete and a whole number comes within 10% of the target. An entry in `markets` says in which currency it was compared (`own`, None = converted to Chaos); one that doesn't fit is compared again at a later check, never more searches than before. Those with `own` are saved apart (`markets_own` in shop.json): an older app would read them as Chaos.
- A rate counts as known only when both are (Divine and Exalted): with just one typed, these pages act as without a rate.
- Tests: smoke_rates, smoke_market, smoke_shop, smoke_limits. Not tried with real prices from poe.ninja or real listings.
- **Fast mode: shared names and long pauses (28-29 Dec 2026, a player's report; 0.28.1).**
  - *Three times slower on some items:* the stash search looked for the wanted mod by its name. All 13 suffixes that Katla's Gloom adds are named "of Decay", so a fractured one kept the item lit and every roll was
    read. Names are shared on 22 of 38 item types. Now `FM.own_line` searches for the stat's own words, with its range when other stats have the same words, both ways round (the game writes "reduced" ranges
    backwards: 52(55-51)%). `_run` says it once in the log when the item is lit four times without being a hit.
  - *Pauses of 6 to 10 s, "pressing Alt again and again":* a new roll that changes less than 4% of the item's box, when the one frame without a box wasn't seen, looks like no roll. The app then looked at the item
    until 6 s after the click. The normal way was slow there, too: its 1.5 s don't count the .3 s that each copy takes, and they double after one late answer.
  - *Measured in the game (PoE2 1.0.1, 3440x1440):* five orbs filmed, a picture each 33 ms. The stack's number is the old one until the answer comes (55 to 90 ms after the click) and changes in the same picture as the
    item, or one before. So `_landed`: exactly the orbs left that there should be = the roll is on the item, and one look at it is enough. If the item reads the same as before, that only counts after the player's wait
    (`verify_ms`, by the clock): somebody who takes one orb out of the stack at that moment would make it look used.
  - 21 real orbs with it: 115 a minute, the start counted in, no pause. Before: 15 orbs at 64 a minute, one pause of 5.7 s. No unsure roll came up in the 21, so a test copy treated three more real
    rolls as unsure: .63 s each instead of 5.7.
  - A roll that the stack confirms at once ("alike") counts against Fast mode only when fewer than two good ones came before it.
  - *The released 0.28.1 in the game (29 Dec 2026, a weak Claymore):* 337 Chaos. Fast mode 309 of them, at 4 a second and with no limit, My regex and picked stats: 11 real unsure rolls, .62 to .63 s each, no
    pause; the longest run 172 orbs in 62 s, stopped by itself when the stack was empty. The normal way 20 orbs in 20 s, orb kept in hand 8 in 7 s, every read .69 s or less. 4 hits, all stopped at once.
  - *Does the light tell the truth?* Two runs without a hit (32 orbs, about 1 in 500) looked wrong and weren't: 96 searches with "|" on the real item and 8 rolls read after every orb, light and text agreed 104 of 104 times.
- **My regex: the item after a run (29 Dec 2026, found in that test; not released yet).** The card kept the item a run started with, so a new search could say "The item itself matches this already" about stats that were gone.
  A new search now goes by the last item read, when it has the same base (`RegexGoal._item_now`). The run itself was always right: it reads the item first. Test: smoke_regex_runs.
- **Guide page (29 Dec 2026, the owner's decisions: in the app, in depth, sorted by goal, for people who know the game, basics last; not released yet).** Text: `poe2_handbook.py`, one list of blocks per
  chapter and edition. A step's `show` = (page, the button's own text); `App._hb_show` opens the page, finds the widget by that text and frames it for a few seconds. It never clicks, so Safe has it, too.
  - `tests/smoke_handbook.py` opens every chapter in both editions and presses every Show me: rename a button and it fails. The boots example is worked out again by the planner with `tests/handbook_prices.json` (21 Dec 2026).
  - Cards that need a character or an item first aren't there yet: then a line says so (`_hb_later`).
  - No `update_idletasks` while the window is being built: the menu measured itself too early and the last two pages were cut off at 1300 x 940.
  - English only so far. Menu name and the line on Home are in Korean.
- **Exiled Exchange 2 and F9 (found on the owner's PC, 28 Dec 2026):** its default F9 types /exit into the chat, and ours starts a run. With both programs open, F9 logs the player out. Nothing built yet.

**My shop, slow checks** (29 Dec 2026, a player: "checking your shop" for 15 minutes; 0.29.1, not released). A check asks up to 59 times. With the ten-minute window nearly full each request waits about
40 s, less than `patience`, so it never gave up: 20 minutes for 20 listings, and the list, there after seconds, showed only at the end. Now `shop_list` shows it at once, `SH.compare_all` compares one after the
other, saves each, and starts no new one after `LONG` (120 s; the one it's at is finished, or listings with few sellers would never get done). Alerts: sold at once, the rest at the end. Tested with a clock that
jumps (`Busy` in tests/smoke_shop.py), not on the real trade site.

**Stats from the Genesis Tree** (29 Dec 2026, a player: "missing for rings"; 0.29.1, not released). `AX.GENESIS` / `AX.genesis`: the stat picker and the gear list of Search regex say "Genesis Tree only" when a
search names one, under "NOT FROM ORBS"; such a line can't be picked. An ordinary stat of that item type never shows there. Two (Remnants, Damage taken from Mana on amulets) can come from the Well of Souls, too.
Rebuild: the wiki's table on The_Genesis_Tree; "ring 0" / "belt 0" in its tags means never there.

**Calculated way** (29 Dec 2026, the owner: "INSANELY expensive ... 20k divine listings"; `poe2_solver.py`, 0.30.0, released 30 Dec 2026). Guide builds with six good stats per item came out at 15,000 to 45,000 Divine. The
recipes of `poe2_guide.best_routes` were the cause, not the odds: a recipe goes on with every base, puts the dear omens on a half-empty item and never says "this one goes in the bin".
- *How:* `Tables` turns a goal into numbers: every kind of item the craft can pass through (which wanted stats are on, what kinds of unwanted mods, the fixed, the desecrated and the crafted mod). `LUA` (LuaJIT from
  lupa, already in the exe for the damage check) finds the cheapest next step for each of them by policy iteration, new bases included. `Best` plays it as a normal route.
- *The price shown is never the calculated one:* `route()` plays it with `poe2_guide.simulate`, like every other route. What the calculation simplifies (a wanted stat counts as its lowest accepted tier, unwanted
  mods only by level bucket, group and what a Flux makes of them) can only pick a step that's a bit worse, not make a price too low. The two agree: see the study below.
- *The work counts:* with bases for nothing the cheapest way throws tens of thousands away. `WORK`: 1,000 things to do count as a Divine Orb, `TRIP`: a base as 5 of them, `EASY`: up to a tenth dearer for less to
  do. The price shown is orbs and bases only. The first step says so.
- *Where:* the build's prices (`_craft_cost`, with `near` = every stat one tier lower from 3 Divine on), Craft planner, Appraise,
  the upgrade path, the live helper (`stage`, `words`, `offers`: which of the Well's three to take). No library, more than 600,000 kinds of item or a stat it can't do: the recipes, as before.
- *Found on the way:* basic Forgemarks were used above item level 64; one Forgemark was counted for all lines; the recipes paid for a Crystallisation omen that does nothing on a full side; a Flux swapped two
  resistances to and fro for ever (a wanted one counts as the worst thing its tiers can become, `_worst`, and `_instead` breaks what is left); jewels get the Well's stats at any item level.
- *Build files:* the ones from the game's planner don't mark where a stat is from. One line can be the Well's or an essence's (`PC.unmarked`), "+4 to skills" on an amulet is a +3 with quality, "=== ... ===" lines
  are notes.
- *Checked with:* the gear of 13 builds (the owner's four, seven new ones and one extra), 156 different rares, each calculated and played 300 times; asking prices of finished ones and white bases on the trade site
  (his browser, 29 Dec). Tests: smoke_solver (sums by hand, every way of crafting alone, loops, limits), smoke_pobcraft, smoke_buildbc. Not tried in the game: a whole craft by these steps.

**Craft it or buy it** (29-30 Dec 2026, ten questions answered by the owner; `poe2_choice.py`, 0.30.0, released 30 Dec 2026). His answers: a cost is a range; odds both ways, "1 in 24 (4%)"; buying and crafting side by
side; two routes, the cheapest and the easiest; short steps, the rest on a click; about 100 bases at most with a clear warning ("Why would we tell people that they need 2679 bases"); "Not worth crafting: buy
it" with the reason and the stat to accept a tier lower; unknown and why.
- *Range:* `span`, 10% to 90% of the played crafts. The average stays on the card: that is what counts against a price. A stage of a build: `together` draws from every item's 20 steps (`kept`: "low", "bad",
  "most", "q" in the saved prices), so it isn't the sum of all the bad ends.
- *Answer:* `verdict`. Three times the price of a finished one = not worth it (`WORTH`), within 15% = the same. The steps are hidden then, "Show steps" brings them back.
- *Bases:* `MANY` 100, `FAR` 200. In `LUA` a base gets dearer until about 100 are needed (Q.most); somewhat more is fine when it saves a lot (twice as many has to be four times as cheap). Fewer when hardly
  any are for sale (`most_bases`). Of 132 items from guides, 86 took more than 100 before.
- *Easiest:* the same calculation with a higher price for the work, up to twice the money (Q.ease, `Result.easier`), only shown when it's 30% less to do (`effort`). The fixed recipes only run where the
  calculation can't: where both could, they cost 10 to 100 times as much.
- *Words:* the game's own (modifier, prefix, suffix, open), never "line", "bin", "room" or "junk" (the owner: "If the game calls it that why did you change it"). tests/smoke_solver.py looks for them.
- *Found on the way:* a fractured lower tier of a wanted stat made an item hopeless, but the live helper went on throwing bones at it (`Tables.dead`). The Well's three options were drawn 4,000 times, so a stat
  that comes once in a hundred was off by a sixth and the sums picked where it was too good: a hammer looked 20% too cheap; now `offered` works them out exactly. An essence card at 1,264 Divine beside 2.5.

**Two real crafts with the app** (30 Dec 2026, the owner's own helmet and body armour, every step from the live helper): the steps, the odds it named and its costs fitted what happened. Found and fixed:
the game writes an unrevealed modifier as "Veiled" / "Desecrated Prefix" and the app only knew the word "unrevealed" (`_VEILED_RE`; the old test had made the text up), so the helper asked for a second bone.
Reading the clipboard failed once while another program had it (`_clip_get` tries for a tenth of a second). "Done." and the old item's name stayed after another item was chosen (`_g_item_note`).
What the planner should learn from it: claude/ideas.md, 30 Dec.

**Does the whole set fit?** (30 Dec 2026, `poe2_setcheck.py`, 0.30.0, released 30 Dec 2026; the owner: "make better changes to the app to understand someone's full build sheet"). A box under the items of My build: all
pieces of the stage added up against what the items, the support gems (5 each) and the skills' Spirit need. What came out of the owner's own set: the guide's items alone leave Fire 20% and Lightning 9% short,
and 16 Strength and 56 Dexterity, which the build file doesn't say anywhere.
- *Without gear:* he types it (`pb_bare`), or "From my character" lets Path of Building's engine work it out from his own file with everything taken off (`without_gear`). An empty box is unknown, never 0.
- *Own items:* "Read mine" on a tile keeps the copied text (`pb_own`, by the same key as Done). It counts instead of the guide's item.
- *Uniques:* `data/PoE2_set_data.json` (tools/build_set_data.py, from Path of Building's data; part of a patch day, after build_engine and build_base_stats). Today's version of each, the lowest roll. Lines that
  only some of them have are named, not counted. A guide's text behind the name ("(level: 2 cold)") is shown on the tile.
- *Second weapon set:* needs its attributes, its stats don't count.
- *Not in it:* "15% increased Strength" and everything "per ..." (named as not counted); jewels a build file doesn't have; charms and flasks.
- *Checked in the game* (30 Dec): his ten worn items read in with "Read mine" gave 100/96/99/81% resistances, 39/86/191 and 150 Spirit, the character sheet's own numbers. A gem's requirement fits at gem level 18
  (137 Intelligence); it was 136 until the rounding was fixed.
- *"It fits" is only green when nothing is open:* his level is typed, every gem and base is known, no skill takes an unsaid amount of Spirit (minions without a number, Blasphemy, companions, spectres) and
  no line overrides the sum ("You have no Spirit", "Equipment has no Attribute Requirements"). `touches` says which numbers such a line is about: they show "?" and the line is named.
- *Found by the two checks before the release* (30 Dec): Spirit was counted once for eight minions, a second support gem in a code counted as a skill, Flux advice for runes, implicits, fractured and corrupted
  items, and an own Spirit goal that means "free". Compared with Path of Building's engine since: 17 skill setups and 15 sets, the same apart from support gems that don't fit the skill they are on. Its 1.0
  bases differ on 26 body armours by 2 to 8 points; poe2db says what ours say (Conqueror Plate 116).
- *Long lines:* a build code with a line of 400,000 letters froze the app, at every start again (the released versions, too, with only digits). `PobItem` leaves out lines over 500 letters.
- *Fixed on the way:* "Choose stats..." wrote "T1 or T2" over a tier picked on the page (`floor_of`). Tests: smoke_setcheck with window_setcheck, smoke_guide.

**Tablets and Orb of Chance** (30 Dec 2026, 0.31.0, released that day; `poe2_rounds.py`, `poe2_tablets.py`, `poe2_chance.py`, pages `_build_tb_tab`, `_build_ch_tab`; the design went back and forth with the owner that day).
- *One kind of orb at a time* (the owner: "transmute all first, then augment all next then regal all next then exalt all next. Using the hold shift method", "I do not want it to be swapping back and forth"): `RO.Sweeper`
  right-clicks a stack once, holds Shift (`_OrbHands.grab`) and clicks item after item without reading each one. The first item after every right-click is read before and after its orb. Then all items that got one are
  read again, and those that missed theirs get another round. An Alchemy wipes a tablet, so a bad one is read twice before it gets one.
- *The game refuses an orb* (no Atlas passive): two tries on each of three tablets, then that orb is left out and the end says why. Out of an orb: the others go on. A tablet with one modifier never gets an Alchemy.
- *Marks:* Always keep / Want / Dead for each affix (`tb_marks`, "me" or "app"). Another player: mostly 2 of 2 is a keep, and some affixes sell alone. `verdict`: one Always keep, or so many Want: one number for
  blue ones (also a rare one with three: it came from a Regal), one for after an Alchemy.
- *What sells:* `TB.ask`, 86 affixes + 8 plain kinds, once a day at most, kept in `tablet_prices.json` after every answer. Two requests each; 6 of the 26 in ten minutes stay for others, so about 105 minutes for all, 25 to 40 for everything one kind can have. Only full
  tablets (10 uses). `suggest`: Dead below twice what any tablet of its kind asks, else Want, and Always keep from the player's price on (Chaos, 2 at first). Looked at on the site on 30 Dec 2026 in the owner's browser: any
  Ritual Tablet with 10 uses from 2 Chaos (over 100,000 listed), one with "increased chance to be Omens" from 5 (46,880), all of them rare with nothing else worth having. The cheapest with an affix mostly have a dead second one, so that price is the affix alone. Pairs aren't seen.
- *Orbs:* the inventory's own grid, "Find my orbs" ticks them (only the plain ones: never a Greater or Perfect one). Tablets in the inventory can take theirs from the Currency tab.
- *Orb of Chance:* the first Start reads the tab, the second uses the orbs (the list is good for ten minutes, and eight items are looked at again first). Belts take two cells: a belt found at a cell covers the next one.
  Runs only with Shift: without it, a right-click the game misses would pick an item up, and an empty cell is normal here, so nobody would notice.
- *Tablets are off the Waystone roller* (nobody spends Chaos Orbs on them). `_wr_run` could still do them.
- *In Safe* (30 Dec 2026, the owner's pick): the same list and marks (`_tb_list_card`, `_tb_good_card`), nothing of the run. A tablet the player copies while the page is open (`_tb_read`; heard like the live helper's copies,
  `_helper_look`) is judged by the run's own rules: `TB.Judge.advise`, and `TB.Run` is a Judge, too. A blue one with one modifier: "use an Orb of Augmentation" only when a second one can make it good (a run always augments). Not tried in the game.
- *In the game* (30 Dec 2026, his character, 3440x1440): Orb of Chance on 30 belts in a stash tab, orbs in the inventory: "Find my orbs" 30 s for 60 cells, reading the tab 55 s for 144, then all 30 orbs with the reading
  afterwards 30 s, no click missed at `ORB_GAP` 0.2. Tablets in the inventory, orbs in the Currency tab ("Fill from screen size" was right): 9 and 10 white ones, 38 Transmutations and Augmentations, none missed, about
  0.3 s each. Reading empty cells is what takes time (half a second each). Regal and Alchemy were refused for want of the Atlas passive: noticed, said, no orb lost. Seen again there with the new words, and without "The game missed a click". **Not tried:** a Regal, Alchemy or Exalted Orb that the
  game takes, tablets in a stash tab with the orbs in the inventory, a quad tab, Pause and Stop in the middle.
- *The price list with the real trade site* found four mistakes: (1) "an additional Strongbox" is there twice, and the app asked for the Overseer Tablet's own one: 17.8 Chaos instead of 0.1 (`site_ids`, "Areas with Powerful
  Map Bosses"). (2) Any Ritual Tablet: 2 Chaos, while those with one of its own affixes asked 1. The site doesn't sort 100,000 results, so a kind asks no more than the cheapest of its own affixes (`_any_of_kind`). (3) The
  affixes only the kind on the page has come first now: ten answers in the first half minute. (4) "Always keep from" starts at 2 Chaos, not 10: most tablets ask 0.1 to 0.2. A price check of one tablet had (1), too (in the
  released versions): `StatIndex._more_than_one` lets it take either.
- *What sold on 30 Dec 2026* (asked, the five cheapest of ten sellers): Ritual "allow rerolling Favours additional times" 131 Chaos, Temple "additional Crystal from Vaal Beacons" 10, Abyss "chance to lead to an Abyssal Depths" 8,
  Ritual "to be Omens" 5, "1 additional random Modifier" 2.2. All 13 prefixes under 0.2.
- *The check before the release* found a tablet that would have been lost: a roll of 1 has other words ("an additional time"), so a Ritual Tablet with the 131 Chaos reroll looked like one with a single affix and got an Alchemy.
  Since then `affix` reads modifier by modifier (words, else the name in front, only what that kind can have), and **what the app can't judge gets no Alchemy and isn't counted for 3 to 1** (`Run.unsure`, "ask" in `sort`, blue on the
  grid): a modifier it can't read, one that is "open" (Mark by price ran, and this one has no price), a kind no mark can make good. Without Mark by price an affix without a mark is Dead, as the list shows it. Also: a good
  blue tablet keeps its number after Regal and Exalted Orb (`raised`), a cell that had a tablet is read again before it counts as empty, prices older than three days mark nothing, and after Stop the page says how many clicks
  nobody looked at (`Sweeper.unread`), and "?" for what is only counted at the end. A rare one with four that reaches only the number for blue ones is "blue" in `unsure`: at the next Start nobody can see if a Regal or an Alchemy
  made it. An Alchemy that can't make a good one with these marks isn't used (`_hope`). The price check of an Overseer Tablet tells its own Strongboxes, Shrines, Essences and Spirits by the name in front (`TR.OVERSEER`).
- *Empty cells* (30 Dec 2026, after 0.31.0; `poe2_look.py`, `App._each_look`, used by `_OrbHands.each`): the app reads as always until four cells gave nothing and look the same on one picture of the grid, then passes
  over the ones that look like them. At the end it copies some of those after all (3 to 12, the least alike first), and a second picture has to show all of them unchanged. One item among them, or no item read at all: everything is
  copied, and the look is off for the rest of the run. A cell that gave nothing but doesn't look empty is copied again, up to twice: in the simulated game that hangs, 0 of 7,500 tablets were missed instead of 28, and 0 of
  1,789 uniques instead of 7. A full tab takes no picture. Reading in the simulated game: 9 tablets in 60 cells 26 → 8 s, 60 in 144 53 → 22 s, 100 rings in a quad tab 229 → 36 s.
  Tried on 312 real screenshots of the inventory (about 70 different ones) and 13 of stash tabs (3440x1440, most of them small JPGs), and on five of them darker, brighter and washed out: no item was passed over. Behind every item the game fills the cell
  in blue (red: can't be used), also when a search greys it out. **Not known:** one item drawn exactly like an empty cell is only found when it is among the copied ones; none was seen. **Not tried in the game:** the look itself,
  HDR, other resolutions, a quad tab in full size. The log says how many cells weren't read.
  The other pages that read cells (`_sc_run`, `_wr_run`, `_ta_run`, `_bn_read_run`, `_pl_cells`) still use `_each`. Those that copy with `quick=True` need `_each_look` instead, and a test each. `_pl_cells` reads its first item
  with three tries: that one has to become quick first.
- Tests: smoke_rounds (the rules, with a game that misses clicks), smoke_tablets (the pages and whole runs, also with made-up pictures and a slow game), smoke_look (which cells are empty; the pictures: paint_cells), window_tablets.

**The trade site without a login** (measured 29 Dec 2026): it refuses a search that costs more than 50: "Query is too complex ... Logging in will increase this limit". Four days earlier far larger ones went through.
What a search costs: 10, +5 for the base's name, +5 if there are filters and 5 for each group and each filter, +5 if there are stats and 5 for each group and each stat, +5 for a group with a value (`TR.cost`,
checked against his logged-in browser: 120/95/90/110/65). `TR.slims` makes smaller questions and the app checks the listings itself (`_find`), at most two pages. A ring or amulet is never priced by one base:
246 ex on Sapphire Rings, 52 on any ring. The Upgrades page needs larger ones: it says so and opens the search in the browser. The same in the released 0.29.1.

**Start from a better item** (30 Dec 2026, the owner's first pick of 26 ideas; `poe2_starts.py`, tests/smoke_starts.py, smoke_start_page.py, window_start_page.py; box under the cards on the Craft planner).
- What it's from: his helmet and body armour of that day went several times cheaper from a blue one with two of the stats and from a rare with all but one. The planner only knew white bases and blue ones
  with the one hardest stat (that question is gone).
- **Kinds beat single items.** One better item saves only 10 to 17%, because after it goes wrong the player is back at white bases. A kind that is for sale again and again saves half and more. Measured on real
  listings, average cost in Exalted Orbs: Ancestral Tiara with five stats: white 388, blue with the hardest stat 247 (the app until 0.31), blue with Energy Shield and Intelligence 128 (288 for sale, 3 each, about 4
  needed instead of 36), rare with three stats and two open suffixes 137. Amethyst Ring with three stats: white 111, rare with Fire and Cold Resistance and an open prefix 52, one single blue one for 3: 4 in all. Tasalian Greaves with Movement Speed, Life, Fire and Cold Resistance: white 479, rare with
  three of them and an open prefix 31 (340 for sale, 3 each, about 3 needed), blue with Movement Speed and Fire Resistance 60.
- How: `questions` takes the calculation's own value of each half-done item (2 blue, 3 rare questions), `Reader` reads a listing's modifiers (one it can't place: the listing is left out), `find` calculates the way from
  the three kinds that look best (three side by side: with two it once picked the wrong ones) and holds single ones against the best kind. Every cost is played. A kind needs 3 offers that are any good, as many for
  sale as the craft needs, and has to save 10%. The best kind becomes `R["part"]`, so cards, steps and live helper need nothing new.
- It looks by itself after "Find routes" when 12 requests are free, else there is a button.
- Found by the number check before the release, all fixed with a test: without a price for white bases a single item looked cheaper than it is (white ones counted as free); one lucky listing with a stat more made
  its whole kind look cheap; more needed than the ten read (the rest now costs what the dearest of them asks); a price from the league before; 400 plays were up to a tenth off (1,000 now).
- Two rules from trying it on the page: only the stats that are still missing need an item level (else most offers were thrown away), and every item of a kind is checked for the very stats the kind is named for (the site
  adds up two weak modifiers).
- `needed_ilvl`: a wanted resistance counts with the highest tier of all four, because a Flux makes one from another (Chaos Resistance alone said 81, a Void Flux needs 82: 19,000 Exalted Orbs instead of the 3,333 shown
  in the worst case, an older flaw). Another one of an "Any of" that is met already doesn't throw a listing out of its kind.
- Not tried: buying one and crafting it in the game with the app's steps.

**More ways to get better** (31 Dec 2026, the owner: "get an agent working on implementing the 23 ideas for the app"; branch `build-ideas`, claude/build-notes.md has the ideas, claude/ideas-plan.md what was decided; not
released). `poe2_checks.py` is the logic (no screen), `_ck_*` in poe2_roller.py the card on Upgrades, the engine answers points, sets, spirit, passives, anoints, plus, level, quality, sockets, runes, jewels, emotions and
unique. Tests: smoke_checks (real engine, made-up characters from tests/made_builds.py), window_checks (both editions, text at 100 and 150%).
- *Explosions added up:* a skill group with more than one skill that deals damage counts as Path of Building's own FullDPS of just that group (`added`, "AllDPS"), so an ignite counts once. Every other group's tick for Full
  DPS is taken out (never saved). `up_log` has a key of its own for such a build ("|sum"). Costs: places 2.3 → 4.0 s for a build with two explosions, no difference for the others (made-up characters with ten items).
- *An item gives what a fresh engine gives:* the calculator's memory is emptied before every item (`fresh`). **The drift of up to 9% was never seen again here,** so its
  cause isn't known and this is a precaution: about 1,300 made-up items before the change and 429 after it (rings to weapons of eight kinds, both weapon sets, both ways round) gave the same as with the build loaded anew;
  14 of them were held against an engine that had just been started. The test stays (smoke_engine).
- *What a cast costs* comes from the skill he casts himself (the curse), not from the explosion: `source`, with the cached numbers themselves. Their Env is used again for the next skill and lies.
- *Runic Ward (checked 31 Dec 2026 on a real character):* Path of Building 0.27 lets a hit take only 1 Ward for each damage type when part of the Life loss is prevented (`reducePoolsByDamage`: the damage is cut to what Life can take
  before Ward gets its turn). 30 Ward looked like +165% survivability. `ward_once()` in the engine corrects it for those builds; for the others Path of Building's own count is right. 0.32.0 and older still show it on items for sale with Ward.
  Look again with a new version of Path of Building.
- *One more level, runes:* a rune that is in the item already isn't offered, and one that would replace a rune with a level counts only for what it adds.
- *"Elemental resistances 5 too low":* a code from before 0.27 gets the campaign's rewards from the list of 0.26 (`carry_over`), and that list doesn't have the three from the Logbooks: Vorana's Boon (+5% to all Elemental
  Resistances), Uhtred's Boon (+10 Spirit), Medved's Boon (5% Life and Mana). The first one is exactly what was missing. The page asks with three boxes, only when the code says nothing (`asks`, `own_rewards`).
- *Three answers in place of "+0.0%":* it moves another number (`EN.elsewhere`), it needs something that is off in the build (`waits` looks at the modifier's own conditions, `CK.not_counted`), or no number moves.
- *One more level:* which lines count is tried with +1. The skill's own table of levels says how many still count (`left`): above it nothing is added. Alloys and essences come from the essence data, one on an item.
- *Vaal Infusers* (`infuse`): the rule of the wiki gives 78.2% and 4.07 uses to 25%, what the notes say. *Catalysts:* a copied item doesn't say which catalyst its lines go with, so Path of Building's modifiers are asked.
- *Last item* (`up_last`, goals "close"): `needs` asks for all that is missing instead of what the old item gave. *Plan with my copied item* uses `own_got`, as "I got it" does.
- *Before and after* (`up_marks`): the first and the last look of a day, 40 at most, for each skill. What was bought with "I got it" is in `own_paid`.
- *Planner:* "What does a finished one cost?" beside Find routes is the search the Buy it card had. Prices older than an hour are fetched from poe.ninja before a craft is worked out, once in ten minutes.
- **Not tried in the game or with the real trade site:** all of it. Not known: the name of the gold fee in the site's answer (`gold_fee` takes "fee" when it's there, else shows nothing); the game's own BuildPlanner folder on a
  real PC; whether both explosions always hit.

**The question before a very long Chaos run** (1 Jan 2027, a player used 7,000 Chaos Orbs overnight for T1 Physical Damage on a greatsword without a hit; the owner: "Yeah we need a warning"; not released).
`poe2_longrun.py` (no window), `App._rare_goal` (before the first orb), `_rare_show` / `_rare_text` / `_rare_way` (the orange lines under the cost), tests/smoke_longrun.py and window_longrun.py.

- **What was wrong:** nothing in the app missed a hit. With his settings (the page on another base, a fractured prefix) the released 0.32.0 stopped on the T1 in a fake game. The page said 3,590 on average, 9 in 10 within 7,910,
  so 1 in 7 runs of 7,000 end without one. His own sword (a fractured suffix, one other modifier) takes about 4,500: with open places on both sides the whole pool is in the draw.
- **Asks from 1,000 orbs on average**, by the item in the slot and not by the page (`LR.own_odds`: the item's mods, base, level, fractured mods, rune). The run ends with VERY RARE before its first orb; the next Start goes on, as with
  CHECK THE REGEX, so it works with the hotkey in the game. Once for each goal, base and kind of orb until the app closes (`_rare_ok`). My regex asks, too. Not a dry run, not the Craft planner's or the Custom route's Chaos steps.
- **No "fill the item first" tip** (built and taken out the same day). Four Exalted Orbs would bring this sword from 1 in 4,500 to 1 in 2,700, but the owner: "They are spamming for one modifier because they want to continue a craft
  after". Open places are there on purpose: after the hit only the fractured mod and the wanted one are on the item.
- **Time:** a goal of 100 orbs takes .1 s, one of 4,500 about three seconds (1.2 million simulated orbs, about 6% off either way).
- **Not tried in the game.** Full only: Safe doesn't show the page.

**Waystone roller without Chaos Orbs** (1 Jan 2027, a player asked for Alchemy, Exalted, Vaal on a whole tab; the owner: "Hell no don't waste chaos on maps", "Remove chaos orb", "I promise you nobody rolls maps with chaos orbs";
not released). `App._wr_run` (`orbs_on`, `kept_out`), `_wr_end`, `_wr_cost`, ticks `WR_TICKS` (`wr_use_alch`, `wr_use_exalt`, `wr_use_vaal`), tests/smoke_waystones.py and window_waystones.py.

- **For each waystone, as ticked:** an Orb of Alchemy on a normal or magic one, Exalted Orbs up to 6, looked at after each, then a Vaal Orb. One with a mod to avoid gets nothing more the moment it has it: a corrupted one can't go
  into the 3 to 1. Wanted mods, minimums and My regex are looked at when it is full. No goal at all: every one gets its orbs, and Start doesn't ask for a goal.
- **The Vaal tick is off from the start:** the page used to roll with Chaos Orbs, and nobody should corrupt a whole tab with a Start he knows from before. Exalted is on for a new player; who has the app keeps what he had ticked.
- **After the Vaal Orb** it is read again: the log says the new tier, or the mod to avoid it has now. The end counts tiers up and down, spoiled ones, and the ones left alone.
- **Magic waystones** got skipped with "Regal it first". An Orb of Alchemy takes them. **Unique and unidentified ones** are skipped; before, three missed orbs ended the run there.
- **Gone with the Chaos Orbs:** Chaos per item, Chaos in total, the Chaos positions, and the old way for tablets (they have their page since 0.31.0).
- **The Stash scanner isn't needed for it:** the page goes through a stash tab or quad tab itself. The waystone stash tab of the game isn't a grid the app knows.
- **Not tried in the game.** Not known: whether a waystone's text after a Vaal Orb has anything the reader doesn't know (more than 6 mods, all of them prefixes).
- Open: the WAYSTONE CHECK on Item check still says "Reroll it" for one with a no-go mod. With nobody rolling them, "3 to 1" would be the better word.

**Upgrades finds weapons the way the owner's wands were found** (1 Jan 2027, a player: "finding pretty poor ones, much lower phys damage than mine", "too complex" with every line kept, and with 100 Divine to spend a list of
bows for 1 Divine, 1 Divine and 2 Chaos; the owner: "remember what you did to find my wands for my build and this is where it gets implemented"; not released). `UG.as_hard`, `strongest`, `hunt`, `to_keep`, `hard_words`, and `beyond`
for all other items.

- **What was wrong:** the site shows 50 of what it finds, the cheapest first, and the app looked no further: for a bow, of 14,000. Armour had to have 60% of the worn piece's defences, a weapon nothing. Every kept line went into the question.
  And "Open the whole list" put single stats in order (a weighted sum), which is wrong for a weapon: "% increased" and added damage multiply.
- **Now, for a weapon that hits:** the question is only its damage a second (at least what his does, without runes, at 20% quality, as the site counts) and the price. Three times: the strongest he can pay for (20 items), the strongest for
  half of that (10), the cheapest (10). The engine tries all 40. Seven requests. On the site on 1 Jan 2027, bows with 300 physical DPS and more for up to 6 Divine: 14,038, the strongest 499 for 6 Divine, 485 for 3, the cheapest 302 for 3 Exalted.
- **Order:** `"sort": {"pdps": "desc"}` (or `dps`) works without a login. Complexity 65 by the site's own count, 100 is what it takes.
- **Kept lines:** physical and elemental damage lines are kept by the damage a second. Of the others as many go into the question as the site takes (all, two, none); what is left out is looked at on the items (`_broken`), so "too complex" doesn't end it.
- **Which kind of damage:** physical DPS when three quarters of his are, else all of it and the elemental part. Only when damage on the weapon is among the stats that help him: not for casters, uniques, or a weapon of another type.
  Those go the old way, and so does the budget plan (with the least damage in its questions).
- **All other items:** when there are more than the 50 it shows, also the dearest he can pay for and the dearest for half of it, ten of each (`more`, "from the cheapest to the dearest").
- **Tried on the site by hand in the browser, without a login.** The app's own run was tested with a made-up market of 14,000 bows, not with the real site and not in the game.

**What a tab of waystones is worth** (1 Jan 2027, a player: "im supposed to price check 300 waystones huh"; the owner said yes, with the new trade site searches; not released).
`poe2_waystones.py` (no window), the card WHAT ARE THEY WORTH? on the Waystone roller (`_wr_worth`, `_wr_price`, `_wr_priced`), tests/smoke_wayprices.py, and the card in smoke_waystones.py and window_waystones.py.

- **Ten questions, not 300:** players pay for the five totals at the top. The site is asked what ones with at least so much of a total cost (`map_filters`: map_magic_monsters is Monster Effectiveness, map_rare_monsters Monster
  Rarity, map_iir, map_packsize, map_bonus), in steps of 10%, from the tab's best one down, where the most waystones are for the most money. Each waystone gets the price of the best step it reaches. 11 at most (`ASKS`), two requests each:
  that's most of the 26 the app allows itself in ten minutes. Two of them are for waystones with two good totals.
- **The price:** the five cheapest sellers on average (`TradeClient.prices`, one listing for each seller). Fewer than 3 sellers: no price. "Worth selling" from twice what any waystone of that tier costs.
- **Seen on the site on 1 Jan 2027**, Tier 15 or higher, the cheapest: any 1 Chaos, Tier 16 3, Monster Effectiveness 60% 40 (3,300 for sale), 50% 15 (21,000), 40% 1 to 2; Item Rarity 80% 15 (840); Waystone Drop Chance 150% 17, 130% 1;
  Pack Size 40% 6; Monster Rarity 60% 1. The app has none of these numbers in it. It works without a login, and with "one listing for each seller".
- **Reading:** after a run with orbs the texts are known (`wr_texts`) and are used once. Else the button reads the chosen cells first: `start(kind="wr", look=True)`, no click, no orb, no goal needed.
- **The app doesn't list anything.** The player asked for that, too ("price check and post them"): at Ange a listing sells at once, so a wrong price costs the waystone.
- **Not tried in the game.** Full only: Safe doesn't show the page. An idea for Safe: price the waystones he copies himself.

**Which skill counts** (1 Jan 2027, a player with 50 Divine and "really bad bows" every time, in spite of the new weapon search; not released). `EN.best_skill`, `Engine._picked` / `_all`, `App._en_which`, tests/smoke_engine.py, window_upgrades.py.

- **What was wrong:** his file's main skill was Blazing Vortex (301 damage a second), granted by a unique bow in his second weapon set. He plays Ice Shot (35,050). An import from the game makes the first skill on the list the main one.
  So the page looked for bows for the wrong skill, and for the wrong bow: weapon set 2.
- **Now:** nobody picked a skill and another one has more than 3 times the damage (`FAR`): that one counts, and the page says so in orange with both numbers. His own pick always wins, and so does the guide's skill when he has it
  (but not when that is the small one). Hits aren't compared with damage a second. Nothing is written to `build_skill`.
- **The main one isn't there** (switched off, unknown to Path of Building, only a support gem): another one counts in any case, and the page says so. A weapon's own basic attack without support gems ("Bow Shot", `basic`)
  only counts when nothing else has damage. A file without any skill: a message (`UP_NO_SKILL`), until then the page waited for ever.
- **Costs nothing:** it needs every skill's damage (3.6 s for 11 skills), and the list on the page needs the same: worked out once for a build (`every`).
- **On his build, on the real site (by hand, in the browser):** his bow does 257 physical DPS. With Ice Shot and up to 50 Divine the search finds +63% for 40 Divine, +64% for 44, and +50% for 5. Bows with "+2 to Level of all Attack
  Skills" beat ones with 50 more DPS: the engine sees it, the question doesn't ask for it. Asking for it, or sorting by all DPS instead of physical, brought 4 points more at most: left as it is.

**Temple page** (1 Jan 2027, the owner: "I want both", "I want their app to be incorp with ours", "yes" to the design with the small room pictures; not released). Facts of the mechanic: docs/temple.md.
`poe2_temple.py` (no window: `Planner`, `Solver`, `worth`), `poe2_temple_page.py` (`Board`, `TemplePage`), `temple/` (the source, MPL 2.0), `data/temple.zip` (packed by `python temple/build.py`), tests/smoke_temple.py,
temple_scene.py (a pretend console) and window_temple.py.

- **Temple Solver by HonorCodes** (github.com/HonorCodes/a-temple-solver, commit 0736c57) does the planning and the reading. Its 25 files in `temple/solver` are unchanged. Ours are page.mjs (the page's logic, from its app.mjs and
  capture.mjs), money.mjs (the goal "currency room"), reader.mjs, fast.mjs and fast.lua, names.mjs, simulate.mjs. All of them stay under the MPL. The name and the license are on the page, in the README and in the zip.
  A new version of it: `python temple/build.py take CHECKOUT`, then pack (needs npx esbuild@0.25.12 and Pillow), then the tests. `about.json` has a fingerprint: smoke_temple says when somebody forgot to pack.
- **QuickJS** (PyPI quickjs-ng, MIT) runs it on a thread of its own with a stack of 32 MB. It can calculate and nothing else: no files, no network. After 10 minutes without a question the memory is free again.
- **LuaJIT for the pixels:** in QuickJS alone reading a picture took 15 to 18 s. bestMatch, imageData, evenLight, diagonalEdges, period and cardFrame are in fast.lua now: .75 s on average, the same answer bit for bit (40 pictures, and a
  check in smoke_temple). Without lupa it still works, slowly. A picture with more than 1,600 lines is halved.
- **The picture:** `FM.screen()` of the game's window, when the key (`temple_key`, F3) is pressed with the game in front or "Read the screen" is clicked. Nothing is saved or sent. `_take` is the only place that does it, and smoke_trust checks that.
  "Is it safe?" and SECURITY.md used to say that Safe never looks at the screen: both say now what it does.
- **Keys:** the chat keys win, a clash is shown under the box. On Linux and Mac there is no picture of the screen: "Open a picture" takes a PNG.
- **Kept** in `temple.json` in the data folder, after every click that changes something. Only looking writes nothing.
- **Currency room** (our addition): `bestTarget` makes a small layout around what already stands, `planMoney` lets Temple Solver follow it, `moneyStep` puts Quipolatl's Medallion on the room. `RUNS` in poe2_temple.py are from
  simulate.mjs with 300 games a room.
- **Worth selling today:** the prices every other page uses, no new website. Each row: what it gives, how many runs (half of the temples, 9 in 10). "Best" is the price per run. A Smithy gives one of four, so it has a range and is never called the best.
- **The hang found by the screen check:** the board's height comes from its width. Where the page just fitted, the scroll bar took width, the board got lower, the bar went, the board grew, without end, and the
  app stood still. So the board stays as it is when it gets only a little more room. window_temple.py tries every height at which the bar comes. Anything else with a height made from its width needs the same.
- **And its twin, found on GitHub's Windows machine:** while the page is built again it is shorter for a moment, so the bar goes and comes back; each step changed the width and had the page built again, without end
  (1353 x 1080 there, 48 heights in a row here). `_resized` now builds only for less room, or for clearly more.
- **The game's window** is what `VO.is_game` says, everywhere: `game_windows()`, and `game_front()` for the key. A title that only starts with the name ("Path of Exile 2 - Wiki") isn't it.
- **While it asks about a spot**, the board shows the tiles it has read from that picture (`readCells` in page.mjs).
- **Ten helpers (1 Jan 2027, the owner: "at least 10 agents, if it can help")** found in two hours what the three usual checks had not: a roller that used any orb lying at an orb's place (also 0.32.0), undo gone after ten
  quiet minutes, a tooltip over the first picture read as empty tiles, advice against the goal. Worth doing before a release: one piece each (update from the last version, the whole run with every setting, a whole page played
  for a thousand turns, mutations of the code to test the tests, every text against the code, facts on the web, Windows calls under Wine, the release build). On this machine: one heavy process at a time (a lock).
- **Later** (found in the checks of 0.33.0, small): at 150% text in the smallest window "Open a picture" and "What may come" are cut off; the "What's new" window has no scroll bar; no row of the weapon results says its DPS;
  pynput's license (LGPL) belongs into temple/libraries.txt; "or try Perfect Chaos Orbs first" doesn't say what it costs; a mostly physical weapon still hides stronger elemental ones; the launchers try a library that
  failed to download again only after 7 days; Fast mode never gives its picture's memory back (`grab.close`); Custom route doesn't look which orb lies there; "My regex" with "!corrupted" and a Vaal Orb calls every waystone
  spoiled; the trade site's maintenance page shows "Expecting value"; mirrored items get essence advice; money.mjs wants both Paths open where the newer one is enough (Temple Solver's README); temple_scene.py draws bends
  as crossings; no Korean for the new texts.
- **Not tried in the game.** One real screenshot of the owner's console (1920x1080) was read without a mistake. Not known: other resolutions and HDR on a real screen, the game in another language (it reads pictures, not words, so it should work).
- Idea, asked and not answered: the numbers on the game's own board, as an overlay that only shows.

