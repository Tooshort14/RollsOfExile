"""What the app does with things that come from outside: pasted codes, build files, updates, Path of Building's code, and what a release is built from.
Run: python tests/smoke_security.py"""
import base64, contextlib, glob, io, json, os, re, sys, tempfile, zipfile, zlib
from unittest import mock
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.dont_write_bytecode = True
import poe2_alerts as AL, poe2_build as BD, poe2_engine as EN, poe2_pobcraft as PC, poe2_tools as TL, poe2_update as UP
ok = 0
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1
def fails(go, *words):
    try: go()
    except Exception as e: return not words or any(w in str(e) for w in words)
    return False
read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()

# ---- a pasted code that unpacks to something huge is refused before it fills the memory
packed = lambda data: base64.urlsafe_b64encode(zlib.compress(data, 9)).decode().rstrip("=")
huge = b" " * (BD.MOST + 1)
check(fails(lambda: BD.decode(packed(b"<PathOfBuilding2>" + huge)), "too big"), "a Path of Building code")
check(fails(lambda: TL.read_code("P2R1-P-" + packed(b'{"a":1}' + huge) + "~"), "damaged", "too big"), "a share code")
build = read("tests", "builds", "spark_027.xml")
check(BD.decode(BD.encode(build)) == build and TL.read_code(TL.make_code("plan", {"a": "x" * 50000}))[1] == {"a": "x" * 50000}, "real ones are read as before")
check(fails(lambda: BD.decode(packed(build.encode())[:-40])), "a code that is cut off isn't read in part")
# XML can say that a short word stands for a long text. 8,000 pasted letters took 520 MB that way, and gigabytes were possible (bandit's finding, 30 Dec 2026). No build has such a list of words
tricky = '<!DOCTYPE a [<!ENTITY b "' + "x" * 1000 + '">]><PathOfBuilding2><Build level="1"/><Notes>&b;&b;</Notes></PathOfBuilding2>'
import poe2_setcheck as FT, poe2_upgrades as UG
folder = tempfile.mkdtemp(); own = os.path.join(folder, "own.xml")
with open(own, "w", encoding="utf-8") as f: f.write(tricky)
for name, go in (("the Build page", lambda: BD.Build(packed(tricky.encode()))), ("the text itself", lambda: BD.Build(tricky)), ("a guide", lambda: PC.PobBuild(packed(tricky.encode()))), ("the engine", lambda: EN.tree(tricky)),
                 ("the set check", lambda: FT.without_gear(tricky)), ("a file on the Upgrades page", lambda: UG.read_file(own))):
    check(fails(go, "isn't a Path of Building"), (name, "takes a list of words in XML"))
check(all("ET.fromstring(" not in open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, "poe2_*.py")) if not f.endswith("poe2_build.py")), "XML is read in one place")
check(BD.Build(build).level == BD.Build(BD.encode(build)).level > 0 and PC.PobBuild(build).level > 0, "real builds are read as before")
path = os.path.join(folder, "guide.zip")
with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z: z.writestr("a.build", b'{"name":"x"}' + huge)
check(fails(lambda: PC.load_build_file(path), "too big"), "a build file in a zip")
class Answer(io.BytesIO):
    headers = {}
check(fails(lambda: PC.fetch_code("https://pobb.in/x/raw", "1", opener=lambda *a, **k: Answer(b"e" * (BD.MOST + 9))), "too big"), "a link's answer")

# ---- an update without its checksum isn't installed
data = b"x" * 5000; dest = os.path.join(folder, "new.exe")
def served(sums):
    return mock.patch.object(UP, "_get", lambda url, timeout=12: Answer(sums if url.endswith(".sha256") else data))
import hashlib; right = hashlib.sha256(data).hexdigest()
for name, url, sums in (("none", None, b""), ("empty", "https://x/a.sha256", b""), ("not one", "https://x/a.sha256", b"<html>"), ("another", "https://x/a.sha256", b"0" * 64)):
    with served(sums): check(fails(lambda: UP.download("https://x/a", dest, url), "checksum") and not os.path.exists(dest), ("checksum:", name))
with served(right.upper().encode() + b"  a"): UP.download("https://x/a", dest, "https://x/a.sha256")
check(open(dest, "rb").read() == data, "the right one is installed")

# ---- Windows' own PowerShell, never a file of that name beside the app
with mock.patch.dict(os.environ, {"SystemRoot": "C:\\Windows"}): ps = AL.powershell()
check(ps == "C:\\Windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe", ps)
for f in glob.glob(os.path.join(ROOT, "poe2_*.py")):
    check(not re.search(r"""(run|Popen)\(\[?["'](powershell|cmd|ping|explorer)""", open(f, encoding="utf-8").read()), (f, "starts a Windows program by its bare name"))
for f in glob.glob(os.path.join(ROOT, "Start_*.bat")):
    check(not re.search(r"(?im)^\s*(powershell|cmd|ping)\b", open(f).read()) and "%SystemRoot%\\System32\\WindowsPowerShell" in open(f).read(), f)

# ---- Path of Building's code can calculate and nothing else
try: import lupa.luajit21 as lj
except ImportError: lj = None; print("note: no lupa here, the calculator's walls aren't checked")
if lj:
    lua = EN.closed(lj, lambda name: b"return 1" if name in (b"there.lua", "there.lua") else None)
    run = lambda code: lua.execute(code.encode())
    check(run("return 6 * 7") == 42 and run("return dofile('there.lua')") == 1 and run("return loadstring('return 5')()") == 5, "it still runs its own files")
    for door in ("python", "package.loadlib", "io.popen", "io.lines", "io.input", "io.output", "io.tmpfile", "io.stdout", "os.execute", "os.remove", "os.rename", "os.exit", "os.getenv('PATH')", "os.tmpname",
                 "debug.getregistry", "debug.getupvalue", "debug.setupvalue", "debug.upvaluejoin", "package.loaded.ffi", "package.preload.ffi", "newproxy", "jit.util"):
        check(run(f"return ({door}) == nil"), ("a door is open:", door))
    check(run("return (pcall(require, 'ffi'))") is False and run("return (pcall(require, 'jit.util'))") is False and run("return (pcall(require, 'os_not_there'))") is False, "no library of the PC")
    check(run("return io.open('/etc/passwd')")[0] is None and run("return io.open('there.lua', 'w')")[0] is None, "no file of the PC, nothing is written")
    check(run("return loadstring(string.dump(function() return 1 end)) == nil") and run("return load(string.dump(function() return 1 end)) == nil"), "only readable code, no ready-made machine code")
    lua.globals()[b"probe"] = lambda: 1
    check(fails(lambda: run("return probe.__globals__")) and fails(lambda: run("return probe.__class__")), "nothing of Python can be reached through a function it was given")

# ---- a release is built from exactly these parts
for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")):
    for used in re.findall(r"uses:\s*(\S+)", open(f, encoding="utf-8").read()):
        check(re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", used), (os.path.basename(f), used, "a tool that can change overnight"))
flow = read(".github", "workflows", "build-exe.yml"); lines = [l for l in flow.splitlines() if re.search(r"pip3? install", l)]
check(lines and all("--require-hashes" in l and "--no-deps" in l for l in lines), lines)
for f in ("requirements-build.txt", "requirements-first.txt"):
    parts = [x for x in re.sub(r"\\\n", " ", read("tools", f)).splitlines() if x.strip() and not x.startswith("#")]
    check(parts and all(re.fullmatch(r"[\w.-]+==[\w.]+(\s+--hash=sha256:[0-9a-f]{64})+\s*", x) for x in parts), (f, parts))
print(ok, "checks passed")
