# No clean scan, no release: tools/virus_scan.py with made-up answers of Windows Defender (two of them are what it really said on GitHub's machine),
# and tools/release_text.py, which writes the release's text and has the last look before it is published. Run: python tests/smoke_scan.py
import contextlib, hashlib, io, json, os, re, shutil, sys, tempfile, urllib.error
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
sys.dont_write_bytecode = True
import poe2_update as UP, release_text as RT, virus_scan as VS
ok = 0
def check(good, what):
    global ok
    if not good:
        print("FAIL", what); raise SystemExit(1)
    ok += 1

# ---- what an answer means
FINE = "Scan starting...\r\nScan finished.\r\nScanning D:\\a\\RollsOfExile\\dist\\RollsOfExile.exe found no threats.\r\n"
OFF = "Scan starting...\r\nCmdTool: Failed with hr = 0x800106ba. Check C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\MpCmdRun.log for more information\r\n"
BAD = ("Scan starting...\r\nScan finished.\r\nScanning D:\\a\\RollsOfExile.exe found 1 threats.\r\n\r\n<===LIST OF DETECTED THREATS===>\r\n----- Threat information -----\r\n"
       "Threat                  : Trojan:Win32/Made.Up!ml\r\nResources               : 1 total\r\n    file                : D:\\a\\RollsOfExile.exe\r\n-----\r\n")
check(VS.verdict(0, FINE) == ("clean", ""), VS.verdict(0, FINE))
check(VS.verdict(2, BAD) == ("threat", "Trojan:Win32/Made.Up!ml"), VS.verdict(2, BAD))
kind, why = VS.verdict(2, OFF)
check(kind == "none" and "0x800106ba" in why and "wasn't running" in why, ("it couldn't scan: neither clean nor a finding (0.15.0's page says one, 0.31.0 went out without)", kind, why))
for code, text, what in ((0, "", "an empty answer"), (0, "Scan starting...\r\nScan finished.\r\n", "finished, but no word about the file"), (2, FINE, "a clean text with a code that says otherwise"), (None, "TimeoutExpired: 900 seconds", "no answer in time"),
                         (-1073741819, "", "it crashed"), (0, "Scanning D:\\a\\RollsOfExile.exe was skipped.", "it skipped the file"), (2, "Failed with hr = 0x80508023", "another error"), (0, OFF, "an error with a good code")):
    kind, why = VS.verdict(code, text)
    check(kind == "none" and why, (what, kind, why))
for code, text, what in ((0, BAD, "a finding counts whatever the code says"), (2, BAD + OFF, "also when it fails afterwards"), (2, "Scanning x found 2 threats.", "also without a name"), (0, "Threat   : Virus:DOS/Test", "or without a count")):
    kind, why = VS.verdict(code, text)
    check(kind == "threat" and why, (what, kind, why))

# ---- the tries: Defender is started, gets its newest list, and is asked again after a wait
class Machine:
    """A build machine. answers: {part of the file's name: [what Defender says at each try]}, the last one again and again."""
    def __init__(s, answers=None, update=0): s.answers, s.update, s.ran, s.waited, s.asked = answers or {}, update, [], [], {}
    def run(s, cmd, timeout=0):
        s.ran.append(cmd)
        if "-Scan" not in cmd: return (s.update, "") if "-SignatureUpdate" in cmd else (0, "")
        path = cmd[cmd.index("-File") + 1]
        check(cmd[cmd.index("-ScanType") + 1] == "3" and "-DisableRemediation" in cmd and os.path.isabs(path), ("one file, also inside zips, whatever the machine leaves out otherwise", cmd))
        name = os.path.basename(path); s.asked[name] = s.asked.get(name, 0) + 1
        said = next((v for k, v in s.answers.items() if k == name), [(0, FINE)])
        return said[min(s.asked[name], len(said)) - 1]
    def sleep(s, seconds): s.waited.append(seconds)
FOUR = list(VS.files("1.2.3"))
check(FOUR == ["RollsOfExile.exe", "RollsOfExile-Safe.exe", "RollsOfExile-1.2.3.zip", "RollsOfExile-Safe-1.2.3.zip"], FOUR)
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
def scan(**k):
    pc = Machine(**k)
    with quiet(): return (pc, *VS.scan([os.path.join("dist", n) for n in FOUR], pc.run, pc.sleep))
pc, out, fresh = scan()
check([out[n] for n in FOUR] == [("clean", "")] * 4 and fresh and pc.waited == [0] and all(n == 1 for n in pc.asked.values()), ("all clean at the first try", out, pc.waited))
kinds = [next((x for x in ("start", "-SignatureUpdate", "-Scan") if x in c), "") for c in pc.ran]
check(kinds.index("start") < kinds.index("-SignatureUpdate") < kinds.index("-Scan") and "WinDefend" in pc.ran[kinds.index("start")], ("its service first, then the newest list, then the scan", pc.ran[:4]))
pc, out, fresh = scan(answers={n: [(2, OFF), (0, FINE)] for n in FOUR})
check(all(out[n][0] == "clean" for n in FOUR) and len(pc.waited) == 2 and pc.waited[1] >= 20, ("off first, clean at the second try, after a wait", out, pc.waited))
check(sum("WinDefend" in c for c in pc.ran) == 2, "it is started at each try")
pc, out, _ = scan(answers={FOUR[2]: [(0, ""), (2, OFF), (0, FINE)]})
check(all(v[0] == "clean" for v in out.values()) and pc.asked == {FOUR[0]: 1, FOUR[1]: 1, FOUR[2]: 3, FOUR[3]: 1}, ("only what has no result is scanned again", pc.asked))
pc, out, _ = scan(answers={FOUR[1]: [(2, BAD), (0, FINE)], FOUR[3]: [(2, OFF), (0, FINE)]})
check(out[FOUR[1]][0] == "threat" and pc.asked[FOUR[1]] == 1, ("a finding stays one: it isn't asked again until it says clean", out, pc.asked))
pc, out, _ = scan(answers={FOUR[0]: [(2, OFF)]})
check(out[FOUR[0]][0] == "none" and len(pc.waited) == len(VS.WAITS) >= 4 and 300 <= sum(VS.WAITS) <= 1200, ("it gives up after some minutes", out, pc.waited))
pc, out, fresh = scan(update=2)
check(not fresh and all(v[0] == "clean" for v in out.values()), "the newest list can't be loaded: scanned with the one that is there, and that is said")

# ---- a release: only four clean files whose copies are the same come out with a text
def folder(version="1.2.3"):
    d = tempfile.mkdtemp()
    for i, n in enumerate(VS.files(version)):
        data = b"MZ made up %d" % i * 50
        for name in (n, VS.twin(n)):
            with open(os.path.join(d, name), "wb") as f: f.write(data)
            with open(os.path.join(d, name + ".sha256"), "w", newline="") as f: f.write(f"{hashlib.sha256(data).hexdigest()}  {name}\r\n")          # Windows ends its lines so
    return d
def release(d, key="", ask=None, **k):
    """(did it pass, what it said, scan.md or None)"""
    pc, said = Machine(**k), io.StringIO()
    with open(os.path.join(d, "scan.md"), "w") as f: f.write("an old one")
    with contextlib.redirect_stdout(said): good = VS.release(d, "1.2.3", key, pc.run, pc.sleep, ask or no_web)
    path = os.path.join(d, "scan.md")
    return good, said.getvalue(), open(path, encoding="utf-8").read() if os.path.exists(path) else None
def no_web(*a, **k): raise AssertionError("no website is asked")
d = folder()
good, said, text = release(d)
check(good is True and text.startswith("### Virus scan\n"), (good, said[-300:], text))
sha = lambda n: hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()
for n in FOUR: check(f"- `{n}` · SHA-256 `{sha(n)}` · Windows Defender: clean\n" in text, ("the same form as every release before", n, text))
check("VirusTotal" not in text and "PoE2Roller" in text and "same SHA-256" in text, ("no key: not a word about VirusTotal", text))
good, said, text = release(d, answers={FOUR[1]: [(2, BAD)]})
check(good is False and text is None and "NOT RELEASED" in said and FOUR[1] in said and "Trojan:Win32/Made.Up!ml" in said and "look at the finding" in said.lower(), ("a finding: nothing goes out, no text either, and what to do", said[-600:]))
good, said, text = release(d, answers={FOUR[0]: [(2, OFF)]})
check(good is False and text is None and "NOT RELEASED" in said and "0x800106ba" in said and "Re-run" in said, ("no result: nothing goes out, and what to do", said[-600:]))
good, said, text = release(d, update=2)
check(good and "newest" in text and "older" in text, ("an older list is said in the text", text))
with open(os.path.join(d, VS.twin(FOUR[0])), "ab") as f: f.write(b"!")
good, said, text = release(d)
check(good is False and text is None and VS.twin(FOUR[0]) in said and "copy" in said, ("a file under the old name that isn't the same one: nobody scanned it", said[-400:]))
d = folder(); os.remove(os.path.join(d, FOUR[2]))
good, said, text = release(d)
check(good is False and text is None and FOUR[2] in said, ("a file that isn't there", said[-400:]))
os.environ["VT_API_KEY"] = ""
r = VS.main([]); check(r == 1, "no folder, no pass")
src = open(os.path.join(ROOT, "tools", "virus_scan.py"), encoding="utf-8").read()
check(not re.search(r"(?i)skip|--force|--no-|SCAN_OPTIONAL|allow", src.split('"""', 2)[2]), "no switch that lets a release out without a scan")
check(set(re.findall(r"environ[^\n]*?[\"'](\w+)[\"']", src)) <= {"VT_API_KEY", "ProgramFiles", "ProgramData", "SystemRoot"}, "nor a setting of the machine")

# ---- VirusTotal, only with a key: it informs, and never stops a release
d = folder()
class Web:
    """VirusTotal: takes a file, then answers "queued" a few times. busy: how often it says "too many questions" first."""
    def __init__(s, bad=2, busy=0, never=False, down=False): s.bad, s.busy, s.never, s.down, s.got, s.polls = bad, busy, never, down, [], 0
    def __call__(s, url, key, body=None, kind=None):
        check(key == "k3y" and url.startswith("https://www.virustotal.com/api/v3/"), url)
        if s.down: raise urllib.error.URLError("no way there")
        if s.busy: s.busy -= 1; raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
        if body is not None:
            s.got.append(body); return {"data": {"id": f"id{len(s.got)}"}}
        s.polls += 1
        if s.never or s.polls <= 4: return {"data": {"attributes": {"status": "queued"}}}
        return {"data": {"attributes": {"status": "completed", "stats": {"malicious": s.bad, "suspicious": 0, "undetected": 70 - s.bad, "harmless": 0, "timeout": 3}}}}
web = Web()
good, said, text = release(d, "k3y", web)
check(good and all(f"`{sha(n)}` · Windows Defender: clean · VirusTotal: 2 of 70 engines flag it (https://www.virustotal.com/gui/file/{sha(n)})\n" in text for n in FOUR), (good, text))
check(len(web.got) == 4 and all(open(os.path.join(d, n), "rb").read() in b for n, b in zip(FOUR, web.got)), "each file is sent once")
check("doesn't stop a release" in text and "few" in text, ("what the number means", text))
check("k3y" not in said + text, "the key is never shown")
good, said, text = release(d, "k3y", Web(bad=40))
check(good and "40 of 70" in text, "it informs, also when many do")
good, said, text = release(d, "k3y", Web(busy=3))
check(good and text.count("2 of 70") == 4, ("too many questions: it waits and asks again", text))
for web, word in ((Web(never=True), "isn't finished"), (Web(down=True), "no answer")):
    good, said, text = release(d, "k3y", web)
    check(good and text.count(f"VirusTotal: {word}") == 4 and text.count("Windows Defender: clean") == 4, (word, text))
# what the app shows before an update: the words without GitHub's marks, and no address in brackets
lines = ["".join(p for p, _b in pieces) for _k, pieces in UP.notes_lines(text)]
check(lines[0] == "Virus scan" and any(l.startswith("RollsOfExile.exe · SHA-256 ") and "`" not in l and "](" not in l for l in lines), lines)

# ---- the release's text: what's new, the scan, and where to read on
new, scan_ = "### New in 1.2.3\r\n\r\n**A page**\r\n- One thing\r\n", text
d = folder(); good, said, scan_ = release(d)
whole = RT.compose("1.2.3", scan_, new)
check(whole.startswith("### New in 1.2.3\n\n**A page**\n- One thing\n\n### Virus scan\n\n- `RollsOfExile.exe` · SHA-256 `") and "\r" not in whole, whole[:200])
for file in ("SECURITY.md", "docs/safety-review.md"): check(f" https://github.com/{UP.GITHUB_REPO}/blob/v1.2.3/{file}\n" in whole, ("a link to it, at this version", file, whole[-700:]))
check(len(whole) - len(scan_) - len(new) < 420 and "](" not in whole, ("short: players read it in the app before an update, which shows links as they are", whole[-500:]))
check("AI" in whole, "it says who looked")
check(RT.compose("1.2.4", scan_, new).startswith("### Virus scan"), "news of another version are left out, and that stops nothing")

# ---- the last look, right before it is published
def ready(change=None, text=whole):
    d = folder()
    with open(os.path.join(d, "release.md"), "w", encoding="utf-8", newline="\n") as f: f.write(text)
    if change: change(d)
    return RT.not_ready(d, "1.2.3")
check(ready() == "", ready())
def gone(name): return lambda d: os.remove(os.path.join(d, name))
def more(name): return lambda d: open(os.path.join(d, name), "ab").write(b"x")
for n in FOUR:
    for name in (n, VS.twin(n), n + ".sha256", VS.twin(n) + ".sha256"):
        check(name.replace(".sha256", "") in ready(gone(name)), ("missing:", name, ready(gone(name))))
    for name in (n, VS.twin(n)): check(name in ready(more(name)), ("changed after the scan:", name, ready(more(name))))
def swapped(d):                                                 # another file with a checksum that fits: only the scan's own number tells
    for name in (FOUR[0], VS.twin(FOUR[0])):
        with open(os.path.join(d, name), "wb") as f: f.write(b"MZ another one")
        with open(os.path.join(d, name + ".sha256"), "w") as f: f.write(f"{hashlib.sha256(b'MZ another one').hexdigest()}  {name}\n")
check(FOUR[0] in ready(swapped) and "scan" in ready(swapped), ("a file that nobody scanned", ready(swapped)))
check(FOUR[2] in ready(text=whole.replace(f"{sha(FOUR[2])}` · Windows Defender: clean", f"{sha(FOUR[2])}` · Windows Defender: could not scan")), "a text that doesn't call it clean")
check("safety-review" in ready(text=whole.replace("docs/safety-review.md", "")), "a text without the review")
check(ready(gone("release.md")), "no text")

# ---- the second look: a review counts for one version, and only when all of it is written
form = open(os.path.join(ROOT, "claude", "safety-review-form.md"), encoding="utf-8").read()             # the empty one, to start each review from
check(RT.review_problem("0.32.0", form) and "form" in form.split("\n## ")[0], "the empty form is no review, and says so")
done = re.sub(re.escape(RT.GAP) + r"[^\]]*\]", "words", form.replace("# Safety review of Rolls of Exile " + re.search(re.escape(RT.GAP) + r"[^\]]*\]", form).group(0), "# Safety review of Rolls of Exile 0.32.0"))
check("empty form" in RT.review_problem("0.32.0", done), "filled in, but it still says that it is the empty form")
done = re.sub(r"\n\*\*This is the empty form.*?\n\n", "\n", done, flags=re.S)
check(RT.review_problem("0.32.0", done) == "" == RT.review_problem("0.32.0", done.replace("\n", "\r\n")), RT.review_problem("0.32.0", done))
check("0.32.1" in RT.review_problem("0.32.1", done) and RT.review_problem("0.32", done), "it is about one version")
for part in RT.PARTS + ("**Commits:**", "**Date:**", "**Who did it:**", "AI agent", "not an independent audit by a person"):
    check(part in done and part in RT.review_problem("0.32.0", done.replace(part, "")), ("without it, it isn't one:", part))
check(RT.review_problem("0.32.0", ""), "nothing at all")
with quiet():
    check(RT.main(["review", "9.9.9"]) == 1 == RT.main(["ready", d, "1.2.3"]) == RT.main([]) == RT.main(["ready", d]), "each of them ends the build")
    check(RT.main(["write", d, "1.2.3"]) == 0 == RT.main(["ready", d, "1.2.3"]), "and a good release goes through")
print(ok, "checks passed")
