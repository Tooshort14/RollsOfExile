# What players download is whole: the zips have every part of the program, the packed programs are looked into before they are released, and the updaters that are out
# there take every file. Both zips are unpacked and started here with a stand-in for the window (tools/check_build.py --start does it with a real one).
# Run: python tests/smoke_release.py
import glob, os, re, shutil, subprocess, sys, tempfile, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
sys.dont_write_bytecode = True
import check_build as CB, make_release_zip as MR, poe2_update as UP, release_text as RT, virus_scan as VS
ok = 0
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1
def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8", newline="") as f: return f.read()

# ---- what the program needs follows from the program: also what only another module imports (poe2_lang_mods), or a function
needed = CB.needs()
own = {os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "poe2_*.py"))}
check(own <= set(needed), ("modules that nothing imports: is one left over, or is an import missing?", sorted(own - set(needed))))
check(needed["poe2_lang_mods.py"] == "poe2_lang.py" and needed["data/PoE2_game_mods.json"] == "poe2_lang_mods.py" and "data/pob_engine.zip" in needed, needed)
check(all(os.path.getsize(os.path.join(ROOT, *f.split("/"))) for f in needed), "all of it is here")
pieces = {"poe2_roller.py": "import json, poe2_a as A\ndef later():\n    from poe2_b import x\n", "poe2_a.py": 'FILE = "PoE2_new_list.json"\nNOT = "some PoE2_words.json in a text"', "poe2_b.py": "import poe2_c.d\n"}
check(CB.needs(pieces.get) == {"poe2_roller.py": "the launcher", "poe2_a.py": "poe2_roller.py", "poe2_b.py": "poe2_roller.py", "poe2_c.py": "poe2_b.py", "data/PoE2_new_list.json": "poe2_a.py"}, CB.needs(pieces.get))
check(set(MR.FILES) == {f for f in needed if f.endswith(".py")} | set(CB.BESIDE), "the zips' list is made from it")

# ---- the zips, from the committed files
out = tempfile.mkdtemp()
full, _old, safe, _old = MR.main(out)
check(not CB.wrong_zip(full, False) and not CB.wrong_zip(safe, True), "both are whole")
check(CB.wrong_zip(full, True) and CB.wrong_zip(safe, False), "neither passes as the other edition")
def changed(path, to="changed.zip", **k):
    """The zip once more, with these changes: {file: None (left out) or a function}."""
    to = os.path.join(out, to)
    with zipfile.ZipFile(path) as z, zipfile.ZipFile(to, "w") as o:
        top, names = z.namelist()[0].split("/")[0], [n.split("/", 1)[1] for n in z.namelist()]
        for n in names + [n for n in k if n not in names]:
            change = k.get(n, lambda b: b)
            if change: o.writestr(f"{top}/{n}", change(z.read(f"{top}/{n}") if n in names else b""))
    return to
zips = full, safe
full, safe = (changed(path, f"light{i}.zip", **{n: lambda b: b[:9] for n in needed if n.startswith("data/")}) for i, path in enumerate(zips))          # quicker to change
check(not CB.wrong_zip(full, False) and not CB.wrong_zip(safe, True), "these, too")
for name in sorted(needed) + list(CB.BESIDE):
    said = CB.wrong_zip(changed(full, **{name: None}), False)
    check(f"{name} isn't in it" in said, (name, "is missing", said))
check("poe2_lang.py needs it" in CB.wrong_zip(changed(safe, **{"poe2_lang_mods.py": None}), True), "it says who needs it")
check("empty" in CB.wrong_zip(changed(full, **{"poe2_luck.py": lambda b: b""}), False), "an empty file")
for odd in ("poe2_part2.py", "data/words.txt", "data/sub/x.json", "tool.exe"):          # the updater leaves these out, so they'd be missing after an update
    check("updater" in CB.wrong_zip(changed(full, **{odd: lambda b: b"x = 1"}), False) and odd in CB.wrong_zip(changed(full, **{odd: lambda b: b"x = 1"}), False), odd)
UP.UPDATABLE, usual = re.compile(".*"), UP.UPDATABLE
check("poe2_part2.py" in CB.wrong_zip(changed(full, **{"poe2_part2.py": lambda b: b"x = 1"}), False), "also when only the new updater would take it: the old one does the next update")
UP.UPDATABLE = usual
for name in ("requirements.txt", "Start-RollsOfExile.ps1", "Start_RollsOfExile.command"):
    check(name in CB.wrong_zip(changed(safe, **{name: lambda b: b + b"\npyautogui\n"}), True), f"the library that clicks in Safe's {name}")
check("poe2_edition" in CB.wrong_zip(changed(safe, **{"poe2_edition.py": lambda b: read("poe2_edition.py").encode()}), True), "a Safe zip that can be switched back")

# the program starts from them, in both editions
STAND_IN = """import os, sys, tempfile
__file__ = os.path.join(sys.argv[1], "tests", "smoke_chaos.py")
exec(open(sys.argv[2], encoding="utf-8").read().split("a=m.App()")[0])
assert os.path.dirname(os.path.abspath(m.__file__)) == os.path.abspath(sys.argv[1]), m.__file__
a = m.App()
print("started:", m.APP_NAME, m.APP_VERSION)"""
env = {k: v for k, v in os.environ.items() if k != "POE2ROLLER_EDITION"}
os.environ["POE2ROLLER_EDITION"] = "safe"                     # the switch for tests: a zip is still judged by what is in it
check(not CB.wrong_zip(full, False) and CB.wrong_zip(full, True) and not CB.wrong_zip(safe, True), "the edition of a zip is its own")
for path, name in zip(zips, ("Rolls of Exile", "Rolls of Exile Safe")):
    to = tempfile.mkdtemp()
    with zipfile.ZipFile(path) as z: z.extractall(to)
    app = os.path.join(to, os.listdir(to)[0]); os.makedirs(os.path.join(app, "tests"))
    r = subprocess.run([sys.executable, "-B", "-c", STAND_IN, app, os.path.join(ROOT, "tests", "smoke_chaos.py")], cwd=to, env=env, capture_output=True, text=True)
    check(r.returncode == 0 and f"started: {name} " in r.stdout, (name, r.stdout[-300:], r.stderr[-900:]))
    shutil.rmtree(to)

# ... and the start with a real window (--start) says why a program closes by itself
with zipfile.ZipFile(os.path.join(out, "broken.zip"), "w") as z: z.writestr("RollsOfExile/poe2_roller.py", "import poe2_gone\n")
said = CB.start(os.path.join(out, "broken.zip"))
check("closes by itself" in said and "poe2_gone" in said, said)

# ---- the packed programs: what a build has, and what stops it. PyInstaller only warns (PoE1, 25 Dec 2026: no tkinter, so no window at all)
inside = {f[:-3] if f.endswith(".py") else f for f in needed} | {"tkinter", "tkinter.ttk", "tkinter.filedialog", "pyperclip", "ssl", "pynput", "pynput.keyboard._win32", "pynput.mouse._win32",
                                                               "lupa", "lupa/luajit21.cp312-win_amd64.pyd", "quickjs", "_quickjs.pyd"} | {f"part{i}" for i in range(100)}
SAFE, FULL = (compile(text, "poe2_edition.py", "exec") for text in (MR.SAFE_EDITION, read("poe2_edition.py")))
wrong = lambda names, edition, safe_: CB.wrong_exe(names, edition, safe_, windows=True)
check(wrong(inside, SAFE, True) == "" == wrong(inside | {"pyautogui"}, FULL, False), ("a good build passes", wrong(inside, SAFE, True), wrong(inside | {"pyautogui"}, FULL, False)))
check(wrong({n.replace("/", "\\") for n in inside}, SAFE, True) == "", "Windows writes the files' names its own way")
for part in sorted(inside - {"lupa", "quickjs"} - {f"part{i}" for i in range(100)}):
    check(part.split("/")[-1].split(".")[0] in wrong(inside - {part}, SAFE, True) or part == "poe2_roller", (part, "is missing", wrong(inside - {part}, SAFE, True)))
check("can't see" in wrong({"poe2_roller"}, SAFE, True), "a file it can't look into isn't released")
for extra in CB.CLICKS: check(extra in wrong(inside | {extra}, SAFE, True) and "Safe" in wrong(inside | {extra}, SAFE, True), f"nor a Safe edition with {extra} in it")
check("pyautogui" in wrong(inside, FULL, False), "nor a Full one that can't click")
check("poe2_edition" in wrong(inside, FULL, True) and "poe2_edition" in wrong(inside | {"pyautogui"}, SAFE, False) and "poe2_edition" in wrong(inside, None, True), "nor one that says it's the other edition")
r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_build.py"), changed(full, **{"poe2_luck.py": None}), zips[0]], capture_output=True, text=True)
check(r.returncode == 1 and "changed.zip: NOT RELEASED" in r.stdout and f"{os.path.basename(zips[0])}: complete" in r.stdout, ("one bad file stops all of them", r.stdout, r.stderr))
r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_build.py"), os.path.join(out, "gone.exe")], capture_output=True, text=True)
check(r.returncode == 1 and "can't be checked" in r.stdout, ("a file that isn't there", r.stdout))
check(subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_build.py")], capture_output=True).returncode == 1, "no file at all")

# ---- every way to build uses it, before anything is published
flow = read(".github", "workflows", "build-exe.yml").replace("\r\n", "\n")        # Windows gets it with its own line ends
steps = re.split(r"\n      - ", flow)
at = lambda word: [i for i, s in enumerate(steps) if word in s]
look, = at("tools/check_build.py")
check(all(f"dist/{f}" in steps[look] for f in ("RollsOfExile.exe", "RollsOfExile-Safe.exe", "RollsOfExile-${{ steps.ver.outputs.v }}.zip", "RollsOfExile-Safe-${{ steps.ver.outputs.v }}.zip")) and "--start" in steps[look],
      ("all four downloads are looked at", steps[look]))
check(max(at("pyinstaller --noconfirm")) < look < at("action-gh-release")[0] and "continue-on-error" not in steps[look] and "steps.ver.outputs.new == 'true'" in steps[look], "after they are built, before they are published, and a bad one stops it")
check(re.search(r"^python tools\\check_build\.py dist\\RollsOfExile\.exe dist\\RollsOfExile-Safe\.exe \|\| goto :fail", read("build_exe.bat"), re.M), "a build by hand")
check("tools/check_build.py --start" in read(".github", "workflows", "windows-test.yml"), "and the try-out on GitHub's Windows machine")
# what players read before they click Update ("What's new" in the app, the release's page): the notes of this very version, on top of the virus scan
version = re.search(r'^APP_VERSION = "([\d.]+)"', read("poe2_roller.py"), re.M).group(1); notes = read("docs", "whats-new.md").replace("\r\n", "\n")
check(notes.startswith(f"### New in {version}\n") and len(notes) < 3000, ("docs/whats-new.md is about this version, and short", version, notes[:40], len(notes)))
first = read("claude", "discord-first-post.txt").replace("\r\n", "\n")
check(first.startswith("(This post will remain updated)\n") and len(first) < 2000 and all(x in first for x in ("# :green_circle: SAFE\n", "# :red_circle: FULL\n", "ban risk")) and "http" not in first, ("the first post of the Discord thread: its first line, both editions, the ban risk, no links (the main post has them), Discord's limit", len(first)))
# build, try, checksum, scan, text, then a second job: a last look, the proof of origin, and only then the release. Every step stops the ones after it
order = [at(word)[0] for word in ("tools/release_text.py review", "tests/smoke_*.py", "tools/make_release_zip.py", "pyinstaller --noconfirm", "tools/check_build.py", "tools/try_engine.py", "Get-FileHash", "tools/virus_scan.py dist",
                                  "tools/release_text.py write dist", "name: release\n", "actions/download-artifact@", "tools/release_text.py ready dist", "actions/attest@", "there.txt", "softprops/action-gh-release@")]
check(order == sorted(order) and len(set(order)) == len(order), ("the order of the release", order))
check("continue-on-error" not in flow and not re.search(r"\|\| true|exit 0", flow), "no step may fail quietly: nothing gets around the scan")
made, public = flow[:flow.index("\n  publish:")], flow[flow.index("\n  publish:"):]
check(re.search(r"^permissions:\n  contents: read\n\n", made, re.M) and "write" not in re.sub(r"#.*", "", "".join(re.findall(r"(?m)^ *(?:permissions|contents|id-token|attestations|actions|packages):.*$", made))), "the job that builds may only read")
check(re.search(r"\n    permissions:\n      contents: write[^\n]*\n      id-token: write[^\n]*\n      attestations: write[^\n]*\n    \w", public), "the one that publishes may do these three things, and nothing else")
check(flow.count("actions/checkout@") == flow.count("persist-credentials: false") == 2, "the key to the project isn't left lying in the folder")
check("needs: build\n" in public and "needs.build.outputs.new == 'true'" in public and "github.ref == 'refs/heads/main'" in public and not re.search(r"pip install|pyinstaller|python3? (?!tools/release_text\.py)", public), "it builds nothing, runs none of the libraries, and only for main")
v = "${{ needs.build.outputs.v }}"
mains = [f"dist/{n}" for n in VS.files(v)]
listed = lambda step, word: [x.strip() for x in steps[at(step)[0]].split(word + ": |\n")[1].split("\n\n")[0].splitlines()]
check(listed("softprops/action-gh-release@", "files") and sorted(listed("softprops/action-gh-release@", "files")) == sorted(x + end for f in mains for x in (f, "dist/" + VS.twin(f[5:])) for end in ("", ".sha256")),
      ("published: the four scanned files, their copies and the checksums, and nothing else", listed("softprops/action-gh-release@", "files")))
check(listed("actions/attest@", "subject-path") == mains, ("a record for each (a copy has the same SHA-256, so it is the copy's record, too)", listed("actions/attest@", "subject-path")))
last = steps[at("softprops/action-gh-release@")[0]]
check("body_path: dist/release.md" in last and "fail_on_unmatched_files: true" in last and "draft:" not in last, "with its text, and not with a file missing")
if os.name != "nt":                                                # two small programs in it, run here with a stand-in for git and gh
    import textwrap
    def runs(word, name, stand_in, **env):
        """(exit code, what the step said, what the stand-in was asked, what it hands on)"""
        d = tempfile.mkdtemp(); step = textwrap.dedent(steps[at(word)[0]].split("run: |\n")[1])
        with open(os.path.join(d, name), "w") as f: f.write('#!/bin/bash\necho "$@" >> asked\n' + stand_in)
        os.chmod(os.path.join(d, name), 0o755); shutil.copy(os.path.join(ROOT, "poe2_roller.py"), d)
        r = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", step], cwd=d, capture_output=True, text=True, env=dict(os.environ, PATH=d + ":" + os.environ["PATH"], GITHUB_OUTPUT=os.path.join(d, "out"), GITHUB_REPOSITORY="a/b", **env))
        said = [open(os.path.join(d, f)).read() if os.path.exists(os.path.join(d, f)) else "" for f in ("asked", "out")]
        shutil.rmtree(d); return r.returncode, r.stdout + r.stderr, *said
    for code, new_ in ((0, "false"), (2, "true")):                  # git says 2 when there is no such version
        code_, _said, _asked, handed = runs("git ls-remote", "git", f"exit {code}")
        check(code_ == 0 and f"new={new_}\n" in handed and f"v={version}\n" in handed, (code, handed))
    code_, said, _asked, handed = runs("git ls-remote", "git", "exit 128")
    check(code_ and "new=" not in handed, ("GitHub doesn't answer: that isn't a new version. It would be built and put over the one that is out", code_, handed))
    there = lambda *rows: "case \"$*\" in *DELETE*) ;; *) printf '" + "".join("\\t".join(r) + "\\n" for r in rows) + "';; esac"
    for rows, good, gone in (((), True, []), ((("7", "true", "github-actions[bot]"), ("8", "true", "github-actions[bot]")), True, ["7", "8"]), ((("7", "true", "the owner"),), False, []), ((("7", "false", "github-actions[bot]"),), False, [])):
        code_, said, asked, _ = runs("there.txt", "gh", there(*rows), TAG="v1.2.3", GH_TOKEN="x")
        check((code_ == 0) == good and re.findall(r"DELETE repos/a/b/releases/(\d+)", asked) == gone and (good or "v1.2.3" in said), ("only a draft that this workflow made is taken away; what is published stays as it is", rows, code_, said, asked))
    check(runs("there.txt", "gh", "exit 1", TAG="v1.2.3", GH_TOKEN="x")[0], "no answer: nothing is published")
check(all(re.search(r"@[0-9a-f]{40}\s+# v\d", l) for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")) for l in open(f, encoding="utf-8").read().splitlines() if re.search(r"uses: ", l)), "every tool says which version it is")
check("tools/virus_scan.py --try dist/" in read(".github", "workflows", "windows-test.yml"), "the scan can be tried on GitHub's machine without a release")
# and the review is about these very files: what changed after it wasn't looked at
repo = tempfile.mkdtemp(); git = lambda *x: subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.fsmonitor=false", "-c", "maintenance.auto=false", "-c", "core.autocrlf=false", *x], capture_output=True, text=True, check=True).stdout.strip()
def put(path, text):
    os.makedirs(os.path.dirname(os.path.join(repo, path)) or repo, exist_ok=True)
    with open(os.path.join(repo, path), "w") as f: f.write(text)
    git("add", "-A"); git("commit", "-q", "-m", path); return git("rev-parse", "HEAD")
git("init", "-q"); seen = put("app.py", "1"); said = lambda sha: f"- **Reviewed commit:** `{sha}`\n"
check(RT.unseen(said(seen), repo) == "", "nothing changed"); put("docs/safety-review.md", "x"); put("claude/project-notes.md", "x"); check(RT.unseen(said(seen), repo) == "", "the review itself and our notes may come after it")
put("tools/x.py", "x"); check("tools/x.py" in RT.unseen(said(seen), repo), RT.unseen(said(seen), repo)); put("docs/whats-new.md", "x"); check("docs/whats-new.md" in RT.unseen(said(seen), repo), "what players read, too")
check(RT.unseen(said("0" * 40), repo) and RT.unseen("no commit", repo) and RT.unseen(said(seen[:8]), repo), "a commit that nobody knows, or none, or a short one")
git("checkout", "-q", "-b", "other", seen); aside = put("y.py", "1"); git("checkout", "-q", "-"); check(RT.unseen(said(aside), repo), "a commit that isn't in this version")
shutil.rmtree(repo, ignore_errors=True)                                 # git's files are read-only, and Windows doesn't delete those
first_, second_ = made.index("actions/checkout@"), made.index("actions/setup-python@"); check("fetch-depth: 0" in made[first_:second_], "the build has the history to look at")
kept = steps[at("name: RollsOfExile-exe")[0]]; check("if: failure() &&" in kept and "retention-days: 3" in kept and at("name: RollsOfExile-exe")[0] > at("tools/virus_scan.py dist")[0], "programs that no scan has called clean are only kept when something is wrong, and not for long")
check("generate_release_notes" not in flow, "nobody else's words get on the release page")
check(all(open(f, encoding="utf-8").read().count("actions/checkout@") == open(f, encoding="utf-8").read().count("persist-credentials: false") for f in [os.path.join(ROOT, ".github", "workflows", "tests.yml")]), "the test of a stranger's change finds no key")
# a second look at each version, before it goes out
review = read("docs", "safety-review.md").replace("\r\n", "\n"); problem = RT.review_problem(version, review)
check(not problem or tuple(map(int, version.split("."))) <= (0, 31, 1) and RT.GAP in review, ("docs/safety-review.md is about this version (the safety-checker writes it before a release)", problem))
shutil.rmtree(out)
# the script version starts with Python 3.9, too (the launchers take it): the tests run on 3.12, which reads more. An f-string with its own quotes inside is the newest trap (1 Jan 2027, found a minute before a release)
import ast, io, tokenize
def older(text, name):
    """What Python 3.9 can't read in it: [line]."""
    ast.parse(text, name, feature_version=(3, 9)); inside, out = [], []
    kind = lambda word: re.sub(r"^[A-Za-z]*", "", word)[:3] if re.sub(r"^[A-Za-z]*", "", word)[:3] in ('"""', "\'\'\'") else re.sub(r"^[A-Za-z]*", "", word)[:1]
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        what = tokenize.tok_name[t.type]
        if what in ("STRING", "FSTRING_START") and any(kind(t.string)[0] == q[0] and len(q) <= len(kind(t.string)) for q in inside) or what == "STRING" and inside and "\\" in t.string: out.append(t.start[0])
        if what == "FSTRING_START": inside.append(kind(t.string))
        if what == "FSTRING_END": inside.pop()
    return out
if sys.version_info >= (3, 12):
    check(older("a = f\"{x['b']} {'c'}\"\n", "x") == [] and older('a = f"{"b" if x else 1}"\n', "x") == [1], "the check itself")
for f in sorted(glob.glob(os.path.join(ROOT, "poe2_*.py"))):
    with open(f, encoding="utf-8") as fh: found = older(fh.read(), f)
    check(not found, (os.path.basename(f), "an older Python can't read these lines", found))
print(ok, "checks passed")
