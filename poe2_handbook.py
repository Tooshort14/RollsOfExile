"""The Guide page's text: how to use the app, sorted by what a player wants to do (the owner's wish, 29 Dec 2026). No window here.

chapters(safe) gives the chapters of an edition; the Safe one never reads about a tool it doesn't have. A step can have a `show`: (page, the button's own text).
The page's "Show me" button then opens that page and puts a gold frame around it. tests/smoke_handbook.py checks that every one of them still finds its button, and that the
planner still works out the numbers of the example, so the guide can't quietly go out of date.
Game facts come from docs/crafting_mechanics.md and docs/crafting_playbook.md.
"""
from collections import namedtuple

HOME_BUTTON = "Start with the guide"
PRICES_OF = "21 December 2026"                  # the prices the example was worked out with
KINDS = ("head", "text", "step", "bullet", "why", "tip", "careful", "word")

Chapter = namedtuple("Chapter", "id title short intro blocks")
Block = namedtuple("Block", "kind text show go")

# The example of the craft chapter, worked out by the planner (poe2_solver.route). average and unlucky: Divine Orbs. bases: how many for one finished
# pair, from and to, because luck decides a lot. Like in the app, nothing without a price is used: counted as free, one orb made this look half as expensive.
EXAMPLE = {"cls": "Boots", "base": "Tasalian Greaves", "ilvl": 82, "base_price": 20,
           "groups": [(2, [("prefix", "MovementVelocity", "Movement Speed"), ("prefix", "IncreasedLife", "Life")]),
                      (1, [("suffix", "FireResistance", "Fire"), ("suffix", "ColdResistance", "Cold"), ("suffix", "LightningResistance", "Lightning")])],
           "average": 2, "unlucky": 4, "bases": (8, 11)}


MORE = ("With many keepers there is more than one search text, and one lights up only a part of them. Does it say \"Search 1 of 2\"? Then press again for the next one before you throw anything "
        "away.")
FEWER = ("Too many keepers? Raise \"At least T1 mods\" from 1 to 2, untick the lines below it, or leave out item types you never sell.")


def _b(kind, text, show=None, go=""):
    return Block(kind, text, show, go)


def head(t): return _b("head", t)
def text(t, go=""): return _b("text", t, None, go)
def step(t, page="", button=""): return _b("step", t, (page, button) if page else None)
def bullet(t): return _b("bullet", t)
def why(t, go=""): return _b("why", t, None, go)
def tip(t, go=""): return _b("tip", t, None, go)
def careful(t): return _b("careful", t)
def word(name, t): return _b("word", f"{name}: {t}")


def chapters(safe, copy="Ctrl+Alt+C"):
    """Every chapter for this edition, in order."""
    full = not safe
    return [_start(full, copy), _sell(full, copy), _craft(full, copy), _swaps(full), _gear(copy), _maps(full, copy), _temple(full), _numbers(full), _trouble(full, copy), _basics(copy)]


def _only(yes, *blocks):
    return list(blocks) if yes else []


def _start(full, copy):
    return Chapter("start", "Set it up", "Set it up", "Five minutes, once. After that you only copy items and click.", [
        head("What the app does"),
        text("It reads the text of an item you copy in the game and works with it: which tiers its stats have, what it could sell for, what crafting on it costs, and which "
             "orb to use next. It never reads the game's memory and there is no login."),
        *_only(full, text("You have the Full edition. Most pages only read. A few click in the game for you: Chaos spam, Transmute & Augment, Waystone roller, Tablets, Orb of Chance, Custom route and "
                          "Forgemaster's Bench. The chat keys type for you. The Stash scanner moves the mouse, but doesn't click."),
               careful("Clicking for you goes against GGG's rules and can get your account banned. That's your own risk. If you don't want it, take the Safe edition: it has "
                       "the tools that only read.")),
        *_only(not full, text("You have the Safe edition. It never clicks, presses keys or moves your mouse. You copy, it reads. That's the lowest-risk way to use it, but GGG never "
                              "approves third-party tools, so nobody can promise you anything.")),
        head("Your league and today's prices"),
        step("Open Prices, pick your league under RATES, and refresh the prices.", "Prices", "Refresh prices"),
        step("Open the Craft planner and load the prices there, too. Every cost you see comes from them.", "Craft planner", "Load prices"),
        why("Prices move every day. A craft that paid last week can lose money today. An orb or omen without a price shows as unknown and is never counted as free."),
        head("Read your first item"),
        step(f"In the game, point at a rare item and press {copy}. Nothing seems to happen: the item's text is now on your clipboard."),
        step("Open Item check and click Read clipboard. You see every stat with its tier. T1 is the best.", "Item check", "Read clipboard"),
        step("Quicker: point at the item in the game and press F6. The tiers show in a small window at your mouse. F7 does the same with a price." if full else
             f"Quicker: press {copy} on the item, then F6. The tiers show in a small window at your mouse. F7 does the same with a price."),
        why(f"{copy} copies the long version of the text, with the tiers and which stat is a prefix or a suffix. The app needs that to know what can still be added."),
        *(_only(full,
                head("Screen positions, only for the pages that move the mouse"),
                step("In the game, use Windowed Fullscreen, and leave the window where it is from now on."),
                step("Let the app work out all positions from your screen size.", "Settings", "Fill all positions"),
                step("Open your inventory and the Currency tab in the game and check them: dots appear over the game for five seconds.", "Settings", "Show positions"),
                step("A dot is off? Set the positions by hand. The wizard asks for one after the other, and you only point at them.", "Chaos spam", "Setup wizard"),
                step("Run the Ready check. It looks at everything a run needs, reads one item and says what to do about what's wrong. It uses nothing.", "Chaos spam", "Ready check"),
                step("Want to see a run without risking an orb? Turn on the dry run: the mouse moves and the item is read, but nothing is clicked.", "Settings", "Dry run (never click)"),
                careful("Remember how to stop before you start: press F8, or push the mouse into a corner of the screen. Both end a run at once."))
          + _only(not full,
                  head("Let it talk to you"),
                  step("The live helper can say the result out loud, so you never have to look away from the game. Try the voice.", "Settings", "Test voice"))),
        head("Get told when something happens"),
        step("In Settings, pick a sound or a notification, or paste a Discord webhook to get it on your phone. Send yourself a test.", "Settings", "Test alert"),
        text("That's all. The next chapter is the best one to start with, because it costs you nothing.", go="sell"),
    ])


def _sell(full, copy):
    tab = ([
        step("Open Stash scanner and choose what you scan: your inventory, a stash tab or a quad tab.", "Stash scanner", "Stash tab"),
        step("Press Scan and open that tab in the game while it counts down. The mouse goes over every item. Nothing is clicked.", "Stash scanner", "▶ Scan"),
        step("When it's done, copy the search text and paste it in the search box of your stash. The items worth keeping light up.", "Stash scanner", "Search text"),
        careful(MORE),
        step("Under BEST TO CRAFT ON it names the items with top stats and room for more. One click asks the trade site about the best three.", "Stash scanner", "Ask the market about the best 3"),
        tip(FEWER),
    ] if full else [
        step("Open Stash sweep and press Start.", "Stash sweep", "▶ Start"),
        step(f"In the game, go over the items of a tab and press {copy} on each one. The answer shows at your mouse every time."),
        step("Press Done and paste the search in the search box of your stash. The items worth keeping light up. Need the text again? Copy it here.", "Stash sweep", "Copy the search"),
        careful(MORE),
        step("Under BEST TO CRAFT ON it names the items with top stats and room for more. One click asks the trade site about the best three.", "Stash sweep", "Ask the market about the best 3"),
        step("Forget these items before you start on the next tab.", "Stash sweep", "New tab"),
        tip(FEWER),
    ])
    return Chapter("sell", "Sell what you have", "Sell what you have", "The best start: it costs you nothing, and most players throw good items away without knowing.", [
        head("One item: sell it, or finish it first?"),
        step(f"Point at a rare that looks good and press {copy}."),
        step("Open Appraise and click the button. It takes a moment, because it asks the trade site and works out the crafting costs.", "Appraise", "Appraise the copied item"),
        step("Read the line under WHAT TO DO:"),
        bullet("Sell it as it is: none of the ways to finish it that were checked pays more. List it."),
        bullet("Craft it, then sell it: a finished one sells for more than your item plus the craft, in 9 of 10 cases. The steps are below it. Sometimes it names the craft: \"Try a few orbs\" or \"Make it +4\"."),
        bullet("Sell it now, or gamble: crafting pays on average, but not with bad luck. If you're not sure, sell."),
        bullet("Don't spend anything on it yet: nobody knows what it's worth. Start with a high price and lower it a little every day."),
        why("The app looks at what others ask for items with the same stats. It takes the three cheapest sellers, not the single cheapest one, and counts each seller once. Fewer than three "
            "sellers isn't a market price, so then it says so."),
        head("What makes an item worth something"),
        bullet("The right stats for its slot, not many stats. Boots without movement speed are hard to sell, whatever else is on them."),
        bullet("High tiers. A T1 stat can be worth a lot more than a T2, because it's so much rarer."),
        bullet("Room for more. A crafter pays for an item with two great stats and empty slots, because there is nothing to take off first."),
        bullet("Weapons go by their damage a second (DPS). A sword with three middling stats that hits hard beats one with a pretty T1 stat that doesn't. The app shows the DPS at 20% quality, "
               "like the trade site."),
        head("A whole stash tab at once"),
        *tab,
        head("Find the right price"),
        step(f"Copy the item with {copy}, open Item check, read it, and click Price check. Your browser opens the trade site with items like yours, cheapest first.", "Item check", "Price check"),
        step("Look at the first five to ten, not only at the first. Compare the stats that matter: is theirs really as good as yours?"),
        step("Nothing comes up? Yours is rarer than you think, or the search is too strict. Lower \"Stats at least %\" and search again."),
        step("List it near the price of several sellers. Not sold after a day? Lower it a little."),
        careful("Some sellers put up items far too cheap and never answer, so that you sell yours to them for the same price. If the cheapest one or two are far below the rest, ignore them. "
                "The app can't see this for you, so always look yourself."),
        text("Somebody whispers you to buy? The Sales page lists every buyer with " + ("one-click replies." if full else "replies to copy.")),
        text("Now you have some currency, and you know what sells. That's what you need for the next chapter.", go="craft"),
    ])


def _craft(full, copy):
    e = EXAMPLE
    return Chapter("craft", "Earn with crafting", "Earn with crafting", "This can earn the most, and lose the most. Read it once from top to bottom before you spend anything.", [
        head("The one rule"),
        text("Before you use the first orb, you need two numbers: what the finished item sells for, and what the craft costs when you're unlucky. If the first isn't clearly higher than the "
             "second, don't craft it to sell."),
        why("The average cost isn't enough. About half of all crafts, or more, are cheaper than the average, and a few cost several times as much. With 10 Divine you can't sit through "
            "three unlucky crafts of 6 Divine each, even if it would pay in the long run.", go="numbers"),
        head("Example: a pair of boots, from start to finish"),
        text("We want boots with movement speed, life and one resistance (fire, cold or lightning), each T1 or T2. You can follow all of it on the page without "
             "using a single orb."),
        step("Open the Craft planner and choose the stats: item type Boots, base Tasalian Greaves. Movement speed and life are Must have, the three resistances are Any of, and you need 1 of them. "
             "Set all five to T1 or T2.", "Craft planner", "Choose stats..."),
        step("Load today's prices.", "Craft planner", "Load prices"),
        step("Do you know what one white base costs? Type it in under \"White base price\". Leave it empty, and the app looks the price up on the trade site."),
        step("Let it search for the best ways.", "Craft planner", "Find routes"),
        text("You see what a craft costs next to what a finished one costs. There are up to two ways to craft it: the cheapest, and the easiest, which has a lot less to do and costs more. "
             "The big number on a card is a range: 8 in 10 crafts cost between the two. Below it are the average and how many bases it takes. The app looks for ways that need about 100 bases at most, "
             "and warns you when an unlucky craft needs far more."),
        text(f"When this guide was written, with the prices of {PRICES_OF} and bases for {e['base_price']} Exalted Orbs each, the cheapest way cost about {e['average']} Divine on average. In 9 in 10 cases it stayed under {e['unlucky']} Divine, "
             f"and it took {e['bases'][0]} to {e['bases'][1]} bases for one finished pair. These are estimates, and your numbers will be different."),
        step("Now click \"Check the trade site\": the app looks up what a finished pair costs. The line above the cards then says what to do. \"Not worth crafting: buy it\"? Then crafting one to sell can't pay: the buyer sees the "
             "same offer. Take other stats, or just buy it."),
        text("Below the cards, \"Start from a better item\" shows items on sale now that already have some of your stats. Often you need far fewer of those than white bases, and the whole craft costs less. "
             "When one kind is cheaper, the cards and the steps use it by themselves."),
        head("The steps, and why they are in this order"),
        bullet("Buy white bases. The item level decides which tiers can roll: 35% movement speed needs item level 82, 30% needs 65. Bases with a high level cost much more, so only buy the level you need."),
        bullet("Orb of Transmutation: the white base turns blue with one stat. Is it any one of yours? Go on. If not, take the next base."),
        bullet("Orb of Augmentation: adds the second stat. No luck? The planner says if you take a new base or remove the miss."),
        bullet("Regal Orb: the item turns yellow and gets a third stat. The planner says which ones are worth another orb and which to throw away."),
        bullet("Exalted Orbs: fill the open slots until your stats are there."),
        bullet("A miss at the end: take one unwanted modifier off and try again. The planner says with what, because it depends on today's prices."),
        why(f"Most bases fail right at the beginning, and that's how it should be. A failed blue base costs you a little. The same bad luck on a finished yellow item costs a lot. "
            f"So {e['bases'][1]} bases sounds worse than it is: most of them only ever saw one cheap orb."),
        head("Do it with the live helper"),
        step("Click \"Show steps\" on a route, then \"Start live helper\". A small window opens."),
        step("Tick Always on top in the Settings, so it stays over the game.", "Settings", "Always on top"),
        *(_only(full, step("After every orb, point at the item and press F6. The helper says which step you're on, what to use next, and how likely it is to work.")) or
          [step(f"After every orb, press {copy} on the item. The helper says out loud what happened and what comes next."),
           step(f"Not sure you have the right orb? Press {copy} on the orb or omen before you use it. It says if it's the right one."),
           step("Rolling a lot? \"Copy search text\" on a step gives you a text for your stash's search box. The item lights up when a stat you need lands, so you don't have to copy it every time.")]),
        tip("Omens: turn one on with a right-click just before the step that names it. The next matching orb uses one up. Do you have a stack of them? The rest stays on, so switch it off after the step."),
        *_only(full,
               head("Roll with Chaos Orbs"),
               text("A Chaos Orb takes one random stat off a rare and adds another. That's good when one stat is all you need and it isn't too rare. For two or more stats at once, the Craft planner "
                    "is almost always cheaper."),
               step("Open Chaos spam and pick your stats. Below them you see what it costs on average and with bad luck.", "Chaos spam", "Choose stats..."),
               step("Set \"Max Chaos Orbs\" to what you can afford to lose. The run stops there, always.", "Chaos spam", "Max Chaos Orbs"),
               step("\"Stop at\" says how many of your stats have to be on the item at once. It starts at 1: then the run stops as soon as any one of them lands.", "Chaos spam", "Stop at"),
               step("Check that it reads your item. This uses nothing.", "Chaos spam", "Test read"),
               step("Start it and click into the game. It uses an orb, reads the item, and stops when enough of your stats are on it.", "Chaos spam", "▶ Start"),
               text("Fast mode is about three times faster. It lets the stash search light up the hit, so the item has to be in your stash."),
               careful("Fast mode is easier for GGG to notice, so the ban risk is higher. Leave it off if your account matters to you."),
               text("After a hit, \"What now?\" says if you should sell the item or finish it first.")),
        head("When to stop"),
        bullet("Before you start, decide what you may lose, and write it down. A tenth of what you own is a good limit for one craft."),
        bullet("Have you spent more than the higher number of the range? Stop and look at the item. Sell it as it is, if it's worth something. The orbs you've used are gone either way, and the next one isn't more likely to hit."),
        bullet("Got something good that you didn't plan? Copy it and ask Appraise. Selling it now can beat finishing the plan."),
        careful("Don't use a Vaal Orb to \"make it better\" before you sell. It corrupts the item: nothing can be changed any more, and it can ruin the stats."),
        head("Finish and sell"),
        bullet("Low numbers on good tiers? A Divine Orb rolls all numbers again within their tiers, so good ones can get worse. Only worth it on an expensive item."),
        bullet("Quality and sockets come last, so you don't waste them on a base that fails."),
        bullet("Then price it like in chapter 2. It sells for what others ask, not for what it cost you."),
        text("Not sure what prefixes, tiers and item levels are? The last chapter explains it.", go="basics"),
    ])


def _swaps(full):
    return Chapter("swaps", "Three into one", "Three into one", "Some things are worth more after a swap at the bench. Small wins when it works, and it doesn't need a craft.", [
        head("How it works"),
        text("The Forgemaster's Bench in the game takes three of the same thing and gives you one new one: three runes of one kind become the next better rune, three waystones become one a tier "
             "higher. Sometimes the one that comes out is worth more than the three that go in. Then you buy three, swap, and sell one."),
        step("Open Prices and look at the list 3-TO-1 THAT PAYS TODAY. The best gain is on top.", "Prices", "3-TO-1 THAT PAYS TODAY"),
        step("Is it empty? Refresh the prices first.", "Prices", "Refresh prices"),
        head("Read the list the right way"),
        bullet("Look at the note at the end of a row first. \"Little traded\" or \"best one hardly sells\" means the profit is only on paper, because nobody buys it."),
        bullet("\"3 of 8 lose\" means the result is random, and that many of the possible results are worth less than what you put in. The gain is then the average of all of them, as if each were equally likely. "
               "Nobody knows if they are, so be careful with these."),
        bullet("The gold for the Currency Exchange isn't counted. Many small orders cost a lot of gold, so take swaps with a clear gain."),
        bullet("Prices move, and you move them, too. Selling fifty of something pushes the price down."),
        head("Do it"),
        step("Start small: buy the parts for three swaps, not for thirty. Buy them on the Currency Exchange at Ange."),
        *(_only(full,
                step("Open the bench in the game, go to the Forgemaster's Bench page, mark the cells with your items and read them. Nothing is clicked yet.", "Forgemaster's Bench", "Read items"),
                step("You see every three and what comes out. Click a row to leave it out, then press Start.", "Forgemaster's Bench", "▶ Start"),
                careful("This page clicks for you, so the ban risk counts here, too. For three swaps you're just as quick by hand.")) or
          [step("Open the Forgemaster's Bench in the game, put the three in and reforge them.")]),
        step("Sell the results, and see if you really got the price from the list. If yes, do more. If not, take the next row."),
        why("The list compares prices, but a price is only what somebody asks. The first three swaps are a cheap test, before you put real currency into it."),
        head("Clean up your stash with it"),
        text("It also works without buying anything. Three rings, amulets or jewels of the same base and the same rarity become a new one with new stats. The new one gets the lowest item level of the three, and "
             "everything on the old ones is lost, so check them first.", go="sell"),
        careful("Corrupted and unidentified items don't go in, and anything socketed is lost."),
    ])


def _gear(copy):
    return Chapter("gear", "Improve your character", "Improve your character", "The best use of your currency is often your own gear: more damage and safer maps mean more loot.", [
        head("Load your character"),
        text("You need Path of Building 2, a free program that many players use to plan builds. The app doesn't log in anywhere: it reads the file Path of Building saves."),
        step("In Path of Building 2, go to Import/Export Build, authorize it once, pick your character, and import both: Passive Tree and Jewels, and Items and Skills. Save it with Ctrl+S."),
        step("Open Upgrades and pick that file.", "Upgrades", "Open my file"),
        step("Do you follow a build guide? Load it, too: copy its Path of Building code or pobb.in link and click here.", "Upgrades", "Paste code or link"),
        text("Two bars show how far your character is from the guide. Without a guide you still see what helps you most."),
        head("What to buy next"),
        step("Look at the skill it counts for. A file from the game often names a small one as your main skill. When another one does far more damage, the app counts for that one and says so. You can pick another one.", "Upgrades", "Skill"),
        step("Say what matters more to you: damage, survivability, or both.", "Upgrades", "Both"),
        step("The list WHAT TO UPGRADE NEXT starts with the piece that brings the most. Click it to see which stats to look for."),
        step("Let it try real items: it asks the trade site and puts each one on your build.", "Upgrades", "Find it on trade"),
        why("An item can have more damage on it and still make you weaker, because you lose the resistance or the Strength for a gem. Every item is calculated on your whole build, and the app says "
            "when you'd have to change something else for it."),
        step("Want more than the usual limits, for example 82% fire resistance? Set your own goals.", "Upgrades", "Set your own goals"),
        head("With a fixed budget"),
        step("Type what you want to spend and make a plan. It says what to buy, in which order.", "Upgrades", "Make a plan"),
        text("The plan tries real items together on your build. Many small upgrades often bring more than one expensive item."),
        head("Is this drop better than mine?"),
        step(f"Copy the item with {copy} and open Item check. With a build loaded, VS YOUR BUILD shows what you'd gain or lose.", "Item check", "VS YOUR BUILD"),
        step("The Build page shows it the other way round: what each line on your own gear is worth to you.", "Build", "Paste & load"),
        tip("Import and save your character again after you change gear. The page notices by itself."),
        careful("Path of Building doesn't know every effect. If a number looks too good, check it in the game before you spend a lot."),
    ])


def _maps(full, copy):
    marks = [step("Open Tablets and mark the affixes. \"Always keep\" is for one that sells alone, \"Want\" for one that needs a second good one beside it.", "Tablets", "1. WHICH AFFIXES DO YOU WANT?"),
             step("Not sure which ones sell? Let the app look up what they ask for. It runs in the background while you play.", "Tablets", "Look up prices")]
    return Chapter("maps", "Faster maps", "Faster maps", "Every craft needs currency first, and most of it comes from maps.", [
        head("Never run a bad waystone again"),
        step("Open Search regex, choose Waystones, and click the mods that kill you or slow you down. One click means want, a second one means avoid.", "Search regex", "Waystones"),
        step("Copy the search and paste it in the search box of your stash. The good waystones light up.", "Search regex", "Copy"),
        step("Save it under a name, so you only do this once.", "Search regex", "Save"),
        why("Which mods are bad depends on your build. Extra lightning damage kills one character and hardly bothers another. So the app doesn't decide for you, it only remembers."),
        step("Not sure about one waystone? " + ("Point at it and press F6." if full else f"Copy it with {copy} and press F6.") + " The WAYSTONE CHECK says run it, reroll it, or don't run it.", "Item check", "WAYSTONE CHECK"),
        *_only(full,
               head("Make a whole tab ready"),
               step("Open Waystone roller and tick the orbs you want to use: an Orb of Alchemy, Exalted Orbs up to 6 modifiers, and a Vaal Orb at the end if you like.", "Waystone roller", "Exalted Orbs up to 6 modifiers"),
               step("It uses the mods you just picked. A waystone with one you avoid gets no more orbs. Below Tier 15 it can still go into the 3 to 1.", "Waystone roller", "Choose mods..."),
               step("Test it on the first one, then start.", "Waystone roller", "Test read"),
               step("Which ones to sell? This asks the trade site about ten questions for the whole tab and lists the ones that bring at least twice what any other does, with their price and where they are.", "Waystone roller", "Price them"),
               careful("This page clicks in the game for you: ban risk."),
               head("Roll your tablets"),
               *marks,
               step("Put your orbs in your inventory, let the app find them, then start.", "Tablets", "Find my orbs"),
               bullet("Green ones are to sell, red ones for three into one. Look at the blue ones yourself: the app can't tell, or they aren't finished."),
               careful("This page clicks in the game for you: ban risk.")),
        *_only(not full,
               head("Roll tablets by hand"),
               *marks,
               step("Then let the prices make the marks. You can change every one of them.", "Tablets", "Mark by price"),
               step("In the game, use an Orb of Transmutation and an Orb of Augmentation on each tablet."),
               step(f"Press {copy} on it. As long as the Tablets page is open, the answer shows at your mouse: keep it, one more needed, or use it for three into one.", "Tablets", "3. COPY A TABLET"),
               why("The prices are what the cheapest sellers ask for a new tablet with that affix, not what it sold for. An affix without a price is unknown, so the app doesn't call a tablet with it bad.")),
        head("Find out how fast you are"),
        step("Open Map tracker. It reads the game's own log and times every map by itself.", "Map tracker", "NOW"),
        step("Nothing shows up? Tell the app where the game's log is.", "Sales", "Browse..."),
        bullet("Look at the average time and the deaths over ten maps, not over one."),
        bullet("Change one thing at a time, for example the tier or a mod, and compare the next ten."),
        bullet("Many deaths or long maps? Try a tier lower for ten maps and compare. It can bring more, and then you know instead of guessing."),
        *_only(full, step("Net worth adds up the currency and uniques in the tabs you've scanned. Rares don't count, because nobody knows their price. Save a snapshot now and then to see if it grows.", "Net worth", "Save snapshot")),
        head("Save time in town"),
        *(_only(full, step("Put your hideout, invites and thank-yous on keys. One key press sends one chat command.", "Hotkeys", "Go to your hideout")) or
          [text("Leave the Sales page open while you map. It lists who whispered you for what, so you can answer between two maps.")]),
        step("Before you pick up a rare, look at its item type. The loot filter on the Craft planner makes the base you craft on stand out in big text.", "Craft planner", "LOOT FILTER"),
    ])


def _temple(full):
    return Chapter("temple", "Your temple", "Your temple", "Which card goes on which tile, so that the good rooms stay and the bad ones get lost. Without counting by yourself.", [
        head("Show it your temple"),
        step("In the game, open the Temple Console, with your cards showing. Nothing may lie over it, and the mouse should be beside the board.", "Temple", "YOUR TEMPLE"),
        step("Press the key. F3 is set at first, you can choose another one. The app takes one picture of the screen where the game's window is, reads the board, your cards and your medallions, and throws the picture away.", "Temple", "Read the screen"),
        text("It never clicks in the game. You place the cards yourself, in the order of the numbers."),
        bullet("Something it can't read? It asks you what it is, instead of guessing."),
        bullet("Not on Windows, or the key doesn't work? Save a screenshot as PNG and open it with \"Open a picture\"."),
        head("Every turn"),
        step("Place the cards in the order of the list. The tile's name is on the right, and the board shows the same numbers.", "Temple", "THIS TURN"),
        why("Some tiles are lost after every run, and the loose ends go first. So the app builds the good rooms beside the road and puts the cards you don't need at the ends, to take the losses."),
        step("Run the rooms under \"Worth running\". The others can wait.", "Temple", "THIS TURN"),
        step("After the run, press the key again with your next cards. The app sees what you've lost and plans the next turn.", "Temple", "Read the screen"),
        tip("\"After the run\" shows what can get lost, and \"What may come\" how the temple could look later."),
        head("What do you want from it?"),
        bullet("Full temple: many rooms that make each other better, for a full clear every time. Good if you run it a lot."),
        bullet("Currency room: one room at tier III, then you take its orb and the room is gone. Good if you want to sell something soon."),
        bullet("Smithies, Atziri, or a layout of your own."),
        step("See what the rooms are worth today. The orbs have live prices, and beside each one stands how many runs it takes until the room is there.", "Temple", "WORTH SELLING TODAY"),
        careful("How many runs it takes is an estimate from hundreds of simulated temples for each room, all starting empty. A price nobody knows is shown as unknown. And an orb for a lot of money isn't worth it if it takes you twenty runs."),
        text("The planning is done by Temple Solver, a free program by HonorCodes, which comes with this app. Its rules are what players have measured, because the game doesn't tell."),
    ])


def _numbers(full):
    return Chapter("numbers", "Read the numbers", "Read the numbers", "Every number in the app is an estimate. This chapter says how good they are, so you know when to trust them.", [
        head("The range and the average"),
        text("A craft costs \"2 to 14 div\"? If ten players do it, eight of them pay something between the two. One pays less, and one pays more, and there's no limit to how much. The average is what one finished "
             "item costs if you make a lot of them. Compare that one with the price of a finished item."),
        bullet("Is the higher number far above the average? Then the craft depends on luck. Do it only if you can pay the higher number several times."),
        bullet("\"Or far more\" means that nobody can say what an unlucky craft costs. That's a lottery ticket."),
        bullet("\"1 in 100\" doesn't mean that it works within 100 tries. After 100 tries, more than a third still have nothing. For 9 in 10 you need about 230."),
        why("Every orb starts from zero. The game doesn't remember that you've missed fifty times."),
        head("Where the chances come from"),
        text("GGG doesn't publish how likely each stat is. The app uses the estimates of the community site Craft of Exile. They are good, but not exact."),
        careful("For some items there are no estimates, for example jewels, daggers, one hand swords, traps and flasks. Then every tier counts as equally likely, and that makes the top tiers look much too easy. "
                "Real costs can be 10 to 50 times higher. The app says so on the page, so look for that line."),
        *_only(full, step("The craft log compares what your own runs cost with the estimate. More than 1.0x means that you paid more.", "Settings", "Log every roll")),
        head("Where the prices come from"),
        bullet("Currency, omens, essences and runes: poe.ninja, for your league."),
        bullet("Rares and uniques: the official trade site. That's what sellers ask, not what somebody paid."),
        bullet("Look at the number of sellers. Under three it's marked as rough. Ten sellers close together are a good guide."),
        bullet("Unknown means nobody knows. It never counts as zero or as profit. Look for yourself, or leave it."),
        head("Why it sometimes waits"),
        text("The trade site answers only 30 questions in ten minutes, and your browser counts, too. The app stays below that and waits by itself. Without it, the site would lock you out for a while."),
        head("How much to risk"),
        bullet("Never put everything into one craft. If an unlucky craft costs a tenth of your currency, you can take ten of them in a row before you're broke. If it costs half, it's two."),
        bullet("Compare every profit with maps. An hour of clicking for half a Divine isn't worth it if you make one in that time."),
        bullet("Don't chase a loss. The next craft has to pay on its own."),
    ])


def _trouble(full, copy):
    return Chapter("trouble", "When something fails", "When something fails", "The usual problems, and what fixes them. Most take a minute.", [
        head("There's no Update button"),
        text("It only shows when there's a newer version, a few seconds after the app starts. The version you have stands at the top left, under the name."),
        step("Close the app and open it again, or ask right now.", "Settings", "Check for updates now"),
        head("It can't read my item"),
        bullet(f"Use {copy}, with the mouse on the item, and wait a moment before you press the next key."),
        bullet("Does the game run as administrator? Then Windows keeps other programs from it. Start the app as administrator, too, or the game without."),
        bullet("Another program can use the same keys. Close it for a test."),
        bullet("Any language of the game works. After you've changed it, copy one item and read it on Item check."),
        *_only(full,
               head("A run doesn't start, or misses clicks"),
               step("Start with the Ready check. It names the problem and has a button that helps.", "Chaos spam", "Ready check"),
               bullet("The game has to be in Windowed Fullscreen, in the same place as when you set the positions. The Currency tab has to be open."),
               step("Positions off? Fill them in again. This also replaces the ones you've set by hand.", "Settings", "Fill all positions"),
               step("Your PC or connection is slow? Make the waits longer. This button brings back the normal ones.", "Settings", "Normal waits"),
               bullet("A skill or the dodge on Shift closes your stash when the app holds Shift. It tells you which key it is. Put that skill on another key, or turn off \"Keep the orb in hand\"."),
               careful("Do you use Exiled Exchange 2? There, F9 leaves the game to the character selection, unless you've changed it. In this app F9 starts a run. Change the key in Exiled Exchange 2, or use "
                       "the Start button.")),
        head("Prices are missing or look wrong"),
        bullet("Is it the right league? It stands next to the rates on the Prices page."),
        step("Refresh them. Old prices are the usual reason.", "Prices", "Refresh prices"),
        bullet("Right after a league starts there are hardly any prices. Then a lot is unknown, and that's correct."),
        head("Windows or my antivirus warns me"),
        text("The app has no paid signature, so Windows says it doesn't know it. You can check for yourself that your copy is the real one."),
        step("This compares your copy with the files on GitHub.", "Is it safe?", "Check my copy"),
        head("Nothing helps"),
        step("Copy a report and send it. It holds the version, your settings and the log, but no passwords or names. Say what you did and what happened, and add the item if there is one.",
             "Settings", "Report a problem"),
    ])


def _basics(copy):
    return Chapter("basics", "New to crafting?", "New to crafting?", "The few rules everything else is built on. Know them already? Then you can skip this.", [
        head("How an item is built"),
        text("White items have no extra stats. Blue ones have up to two: one prefix and one suffix. Yellow ones have up to six: three prefixes and three suffixes (jewels: two and two). Every stat is always one or the "
             "other. Life and movement speed are prefixes, resistances and attributes are suffixes."),
        why("This decides everything. If all three prefixes are taken, you can't add life any more, even with three free suffixes. You'd have to take a prefix off first."),
        step(f"See it on your own item: copy it with {copy} and read it. Below the stats it says how many of each are still open.", "Item check", "MODS"),
        head("Tiers and item level"),
        text("Every stat comes in tiers. T1 is the best, for example 140 to 159 life on boots, and T2 is 120 to 139. The better the tier, the higher the item level it needs. Item check shows an item's level."),
        bullet("35% movement speed (T1) needs item level 82. On an item with level 70 it can never land, however many orbs you use. 30% (T2) needs 65."),
        bullet("For a craft, look at the stat that needs the highest level. That's the level your base has to have."),
        bullet("A white item stays white forever until you use an orb, and an item never goes back to white. A failed base is a failed base."),
        head("The orbs"),
        word("Orb of Transmutation", "white to blue, adds one stat."),
        word("Orb of Augmentation", "adds the second stat to a blue item."),
        word("Regal Orb", "blue to yellow, keeps the stats and adds one."),
        word("Orb of Alchemy", "makes a white or blue item yellow with four random stats. The old ones are gone."),
        word("Exalted Orb", "adds one stat to a yellow item with a free slot."),
        word("Chaos Orb", "takes one random stat off a yellow item and adds another."),
        word("Orb of Annulment", "takes one random stat off."),
        word("Divine Orb", "rolls all numbers again, within their tiers. They can get better or worse."),
        word("Vaal Orb", "corrupts the item: a random result, and after that no orb works on it any more."),
        text("Many orbs also come as Greater and Perfect. Those only add stats of a certain level or higher, so you get fewer bad tiers. They cost more, and the planner works out if it pays."),
        head("The bigger tools"),
        word("Essence", "makes a blue item yellow with one stat you know beforehand. Perfect ones swap a random stat of a yellow item for a certain one."),
        word("Omen", "changes what your next orb does, for example that an Exalted Orb only adds a prefix. Turn it on with a right-click."),
        word("Desecrate", "a bone from the Abyss adds a hidden stat. At the Well of Souls you choose one of three."),
        word("Fracturing Orb", "locks one random stat of an item with at least four, so that nothing can remove it any more."),
        text("You don't need to know by heart when to use which one. The Craft planner tries thousands of crafts and says which way is cheapest today.", go="craft"),
        head("Words you'll meet"),
        word("Base", "the kind of item without its stats, for example Sapphire Ring."),
        word("Junk", "any stat on the item that isn't one of yours."),
        word("Open slot", "a free place for a prefix or a suffix."),
        word("Unlucky", "9 in 10 crafts cost less than that. It's the higher number of a range."),
        word("DPS", "damage a second. What weapons are sold by."),
        word("Undercut", "somebody sells the same thing for less than you."),
        word("Regex", "a search text for the game's search box that can look for several things at once."),
    ])


def _words(s):
    return s.casefold().split()


def search(book, asked):
    """[(chapter, the heading it stands under, the block's place)] for every block that has all the words asked for, the chapters with the most hits first."""
    want = _words(asked)
    if not want:
        return []
    found = {}
    for n, c in enumerate(book):
        under = c.title
        for i, b in enumerate(c.blocks):
            if b.kind == "head":
                under = b.text
            here = (b.text + " " + under + " " + " ".join(b.show or ())).casefold()
            if all(w in here for w in want):
                found.setdefault(n, []).append((c, under, i))
    return [hit for n in sorted(found, key=lambda n: -len(found[n])) for hit in found[n]]
