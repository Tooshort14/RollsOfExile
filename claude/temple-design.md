# Temple page: design, approved and built on 1 Jan 2027 (the owner: "yes"). How it works now: claude/project-notes.md, search "Temple page"

Owner's words: "I want both" (rooms worth it at today's prices AND a full solver), "I want their app to be incorp with ours" (github.com/HonorCodes/a-temple-solver).

Checked on 1 Jan 2027 with commit 0736c57 of 31 Dec 2026:
- Licence MPL 2.0: their files may ship in our MIT app when they stay under MPL, with the notice and a link to their source. Files of theirs that we change stay MPL too.
  It doesn't cover the game's pictures (34 small room and medallion icons). Their look (temple.webp, atlas pictures, logo) is not needed.
- The planning files touch no browser at all. Bundled with esbuild: 215 KB. 643 of 643 of their own tests pass here.
- They run inside our app with quickjs-ng (one Windows file, 0.4 MB, no compiler needed), the same way lupa runs Path of Building: 25 turns in 4.2 s, the slowest 0.6 s. No browser, no local server.
- The screenshot reader (capture-read.mjs, capture-match, capture-board, capture-trays) touches no browser either, only capture-worker.mjs does; it compares with the game's icons.
  Tried since: the owner's own picture, read without a mistake. In quickjs alone it took 15 to 18 seconds, so what counts pixels runs in LuaJIT now: under 2.
- farmValue in engine.mjs scores a Smithy's Infuser with fixed numbers (57 and 23 with the snake, 5 and 13 without). Our live prices can go in there: that is what theirs doesn't do.

Ways considered: (1) their planning files inside our own Temple page [recommended]; (2) their whole page opened in a browser window from our app: fastest, but a second app with its own look,
and needs a local web server; (3) rewriting it in Python: weeks of work, and every update of theirs by hand.

Page: YOUR TEMPLE (board, Read my screen with one key, Undo, Start over), THIS TURN (goal, numbered cards with their tile, I placed them, Redraw), IN THE TEMPLE (what to clear),
WORTH IT TODAY (room, what it gives, live price, what upgrades it). Nothing clicks: Full and Safe are the same. Picture: temple_page_design.png (sent to the owner).
