"""Packs the Temple's planner into data/temple.zip (poe2_temple.py runs it).

    python temple/build.py                       packs temple/solver, temple/*.mjs and temple/icons again
    python temple/build.py CHECKOUT              takes a newer version first: a fresh git clone of github.com/HonorCodes/a-temple-solver
                                                 (run its own tests there before: node --test)

The planner is Temple Solver by HonorCodes, Mozilla Public License 2.0 (temple/LICENSE). Its files lie unchanged in temple/solver and stay under that
licence; so do temple/*.mjs and
temple/fast.lua, which are made from parts of it. The licence doesn't cover the game's pictures: temple/icons holds the
34 small room and medallion icons, which the reader compares with the screen (the owner's decision, 1 Jan 2027). They belong to Grinding Gear Games.

Needs Node (npx gets esbuild, which puts the files into one) and Pillow. Players need neither.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SOLVER, ICONS = os.path.join(HERE, "solver"), os.path.join(HERE, "icons")
ESBUILD = "esbuild@0.25.12"
STARTS = ("state.mjs", "visits.mjs", "capture-read.mjs", "capture-story.mjs", "capture-match.mjs", "snake-plan.mjs", "blueprint.mjs", "progress.mjs")
IMPORT = re.compile(r"""^(?:import|export)\b[^'"]*?from\s*['"]\./([\w-]+\.mjs)['"]""", re.M | re.S)


def needed(folder):
    """The planner's files without the ones that draw its web page."""
    todo, have = list(STARTS), set()
    while todo:
        name = todo.pop()
        if name not in have:
            have.add(name)
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                todo += IMPORT.findall(f.read())
    return sorted(have)


def take(checkout):
    from PIL import Image
    for d in (SOLVER, ICONS):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    names = needed(checkout)
    for n in names:
        shutil.copyfile(os.path.join(checkout, n), os.path.join(SOLVER, n))
    shutil.copyfile(os.path.join(checkout, "LICENSE"), os.path.join(HERE, "LICENSE"))
    for n in sorted(os.listdir(os.path.join(checkout, "assets"))):
        if re.match(r"(Icon|Medallion|SacrificeRoom)\w*\.webp$", n):
            Image.open(os.path.join(checkout, "assets", n)).convert("RGBA").save(os.path.join(ICONS, n[:-5] + ".png"), optimize=True)
    git = lambda *a: subprocess.run(["git", "-C", checkout, *a], capture_output=True, text=True, check=True).stdout.strip()
    with open(os.path.join(HERE, "version.json"), "w", encoding="utf-8") as f:
        json.dump({"from": "https://github.com/HonorCodes/a-temple-solver", "commit": git("rev-parse", "HEAD"), "date": git("log", "-1", "--format=%cs")}, f, indent=1)
        f.write("\n")
    print(len(names), "files of the planner,", len(os.listdir(ICONS)), "icons")


def fingerprint():
    """Of everything that goes into the packed file. tests/smoke_temple.py compares it: a changed source that wasn't packed again fails there."""
    h = hashlib.sha256()
    for d in (SOLVER, HERE, ICONS):
        for n in sorted(os.listdir(d)):
            if n.endswith((".mjs", ".lua", ".png")) or n in ("LICENSE", "libraries.txt", "version.json"):
                with open(os.path.join(d, n), "rb") as f:
                    b = f.read()
                h.update(n.encode() + b"\0" + (b if n.endswith(".png") else b.replace(b"\r\n", b"\n")) + b"\0")
    return h.hexdigest()


# what fast.lua counts: (file, how the function begins there). Their code for it stays and does the work where there is no LuaJIT.
SWAPS = (("capture-match.mjs", "export function bestMatch(s, types, x, y, sizes, rad, color) {"),
         ("capture-match.mjs", "export function imageData({ width: w, height: h, data: pixels }) {"),
         ("capture-board.mjs", "export function evenLight({ w, h, pixels }, stone) {"),
         ("capture-board.mjs", "function diagonalEdges({ w, h, g }) {"),
         ("capture-board.mjs", "function period(edges, limit) {"),
         ("capture-trays.mjs", "function cardFrame(image, dx, row, left, right) {"))


def with_fast(folder):
    """A copy of the planner's files in which the functions of fast.mjs stand in the places of the originals: bestMatch(...) asks fast.mjs, and the
    original is called slowBestMatch."""
    shutil.copytree(SOLVER, os.path.join(folder, "solver"))
    for n in os.listdir(HERE):
        if n.endswith(".mjs"):
            shutil.copyfile(os.path.join(HERE, n), os.path.join(folder, n))
    for file, head in SWAPS:
        path = os.path.join(folder, "solver", file)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        if text.count(head) != 1:
            sys.exit(f"{file} changed: look at {head[:40]} and at temple/fast.mjs again.")
        out, name = re.match(r"(export )?function (\w+)", head).groups()
        slow = "slow" + name[0].upper() + name[1:]
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"import {{ {name} as {name}Fast }} from '../fast.mjs'\n{out or ''}const {name} = (...a) => {name}Fast({slow}, ...a)\n" +
                    text.replace(head, head[len(out or ""):].replace(name, slow, 1)))


def pack():
    from PIL import Image
    folder = tempfile.mkdtemp()
    with_fast(folder)
    out = os.path.join(folder, "packed.js")
    npx = shutil.which("npx") or sys.exit("This needs Node (npx).")
    subprocess.run([npx, "--yes", ESBUILD, os.path.join(folder, "page.mjs"), "--bundle", "--format=iife", "--target=es2023", "--charset=utf8", "--legal-comments=none",
                    "--banner:js=/* Temple Solver by HonorCodes, Mozilla Public License 2.0: github.com/HonorCodes/a-temple-solver. Source: the folder temple of Rolls of Exile. */",
                    "--outfile=" + out, "--log-level=warning"], check=True)
    with open(os.path.join(HERE, "version.json"), encoding="utf-8") as f:
        about = dict(json.load(f), fingerprint=fingerprint())
    with open(out, encoding="utf-8") as f:
        code = f.read()
    shutil.rmtree(folder)
    path = os.path.join(ROOT, "data", "temple.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        put = lambda name, blob: z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), blob, zipfile.ZIP_DEFLATED, 9)
        put("about.json", json.dumps(about, indent=1))
        for name in ("LICENSE", "libraries.txt"):
            with open(os.path.join(HERE, name), "rb") as f:
                put(name, f.read().replace(b"\r\n", b"\n"))
        put("solver.js", code)
        with open(os.path.join(HERE, "fast.lua"), "rb") as f:
            put("fast.lua", f.read())
        sizes = {}
        for n in sorted(os.listdir(ICONS)):                    # as plain bytes: neither the app nor the reader has a library for pictures
            with Image.open(os.path.join(ICONS, n)) as im:
                sizes[n[:-4]] = im.size
                put("icons/" + n[:-4], im.convert("RGBA").tobytes())
        put("icons.json", json.dumps(sizes))
    print(path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        take(sys.argv[1])
    pack()
