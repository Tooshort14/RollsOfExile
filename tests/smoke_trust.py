# "Is it safe?" page (both editions): the list of websites is the whole truth, every request is noted, the download check tells a
# real copy from a changed one, Safe shows 0 clicks, Full says that it clicks and shows no count. Run: python tests/smoke_trust.py [safe]
import os, sys, re, glob, hashlib, io, json, tempfile, zipfile, subprocess, urllib.error, urllib.request
SAFE_RUN = "safe" in sys.argv[1:]
if SAFE_RUN:
    os.environ["POE2ROLLER_EDITION"] = "safe"
__file__ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_chaos.py")
exec(open(__file__).read().split("a=m.App()")[0])
import poe2_trust as TU, poe2_update as UP
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ok = 0
def check(c, msg):
    global ok
    if not c:
        print("FAIL", msg); raise SystemExit(1)
    ok += 1

# ---- every web address in the program is on the page's list, or only opened in the player's browser
hosts = {}
for f in sorted(glob.glob(os.path.join(ROOT, "poe2_*.py"))):
    if f.endswith("poe2_trust.py"):
        continue
    text = open(f, encoding="utf-8").read()
    for h in re.findall(r"https?://([A-Za-z0-9.-]+\.[a-z]{2,})", text):
        hosts.setdefault(h.lower(), os.path.basename(f))
for f in sorted(glob.glob(os.path.join(ROOT, "temple", "*.mjs"))):           # the Temple page's own part: a link there opens in the browser
    for h in re.findall(r"https?://([A-Za-z0-9.-]+\.[a-z]{2,})", open(f, encoding="utf-8").read()): hosts.setdefault(h.lower(), os.path.basename(f))
check(len(hosts) >= 8 and "honorcodes.github.io" in hosts, hosts)
for h, f in hosts.items():
    check(TU.site_of(h) or h in TU.BROWSER_ONLY, (h, f, "contacts a website the page doesn't list"))
for h in ("evil.com", "notpathofexile.com", "pathofexile.com.evil.com", "xpoe.ninja", "discord.com.evil.io"):
    check(TU.site_of(h) is None, (h, "isn't one of ours"))
for h in ("www.pathofexile.com", "fr.pathofexile.com", "web.poecdn.com", "poe.ninja", "api.github.com", "release-assets.githubusercontent.com",
          "objects.githubusercontent.com", "pobb.in", "discord.com", "canary.discord.com"):
    check(TU.site_of(h), h)
check(all(s.why and s.sent for s in TU.SITES), "each says why, and what it's told")

# ---- one damaged certificate in Windows' own list makes Python (up to 3.12 at least) refuse every secure connection, because it hands the whole list over at once. The app
# sets up its notes on websites before the window is there, so up to 0.23.0 it didn't even open. It has to open always, and the good certificates have to work
import base64, contextlib, http.server, ssl, threading
ONE, TWO, CUT = (base64.b64decode(c) for c in (        # made-up authorities, only their public part; the third is cut off below
    "MIIBiDCCAS+gAwIBAgIUVG9y0B1jPNXMWtSdwnui1EywNAswCgYIKoZIzj0EAwIwETEPMA0GA1UEAwwGVGVzdCAxMCAXDTI2MTIyNjA0MDQ0OFoYDzIxMjYxMjAyMDQwNDQ4WjARMQ8wDQYDVQQDDAZUZXN0IDEwWTATBgcqhkjOPQIBBggqhkjOPQMBBwNCAAQ7FRv/xciGJvaSiFlcQa/1GiTue6zg6Z/JdxvuD7wrlDvJS4iC7WL39tDROmsOrD5/73mUuV9WSfL90PfEo9yuo2MwYTAdBgNVHQ4EFgQUDnV8tN54ACWiwwmBY4CNKEnJ/BEwHwYDVR0jBBgwFoAUDnV8tN54ACWiwwmBY4CNKEnJ/BEwDwYDVR0TAQH/BAUwAwEB/zAOBgNVHQ8BAf8EBAMCAgQwCgYIKoZIzj0EAwIDRwAwRAIgBIu9Vd6KKe4eJYeQhqAyhCr0aylqW83kctesgv/FbF8CIC4q7707p0klhkz2idEHAQJpQdfRfxuoqOea2duCbgM/",
    "MIIBiTCCAS+gAwIBAgIUR4m6A+6VKVlJxG8MpDV9Eko2QJwwCgYIKoZIzj0EAwIwETEPMA0GA1UEAwwGVGVzdCAyMCAXDTI2MTIyNjA0MDQ0OFoYDzIxMjYxMjAyMDQwNDQ4WjARMQ8wDQYDVQQDDAZUZXN0IDIwWTATBgcqhkjOPQIBBggqhkjOPQMBBwNCAAQzcNEKZyHWkQU3UirPQkFtp1AfBZQ2MVdS5XPB8dw82OKGL+kvd9rWw1ODcvqPzZJvPq13EiyF4pOBx11QQ2QYo2MwYTAdBgNVHQ4EFgQUrTggmGDOfGQyta49K/Ocldyf3LYwHwYDVR0jBBgwFoAUrTggmGDOfGQyta49K/Ocldyf3LYwDwYDVR0TAQH/BAUwAwEB/zAOBgNVHQ8BAf8EBAMCAgQwCgYIKoZIzj0EAwIDSAAwRQIgd4BjXpPgM1yJsEodaqE76//OWhrpAFRaz3dTHTKiClYCIQCrXwZL20Sg2ZqcEzPT7iEY4jaIPoPOM+gnKGa/p24hiw==",
    "MIIBiTCCAS+gAwIBAgIUeEguYzzegHCL/Tti66VnGLHIW6gwCgYIKoZIzj0EAwIwETEPMA0GA1UEAwwGVGVzdCAzMCAXDTI2MTIyNjA0MDQ0OFoYDzIxMjYxMjAyMDQwNDQ4WjARMQ8wDQYDVQQDDAZUZXN0IDMwWTATBgcqhkjOPQIBBggqhkjOPQMBBwNCAARwHjBnkd6+BUX26z9lCLAqY982awFuWVedmXR6sVK24NfuEHtzGhHkmFWdqbvOpVUz377lw/uEW2l1rTcpw9Dfo2MwYTAdBgNVHQ4EFgQUlytMMSkahpf1UlBFMC42JWe9yaYwHwYDVR0jBBgwFoAUlytMMSkahpf1UlBFMC42JWe9yaYwDwYDVR0TAQH/BAUwAwEB/zAOBgNVHQ8BAf8EBAMCAgQwCgYIKoZIzj0EAwIDSAAwRQIgVNF2phK0q/3V2hcaMHsmmhR8v1LbmiEdHilk+fed7CkCIQCUtv8d1onDeCUPTFsnue2LPhxNA6qETDeJuRxZT3yNBA=="))
BAD = CUT[:200]
@contextlib.contextmanager
def windows_has(*certificates):
    """Python as on Windows, with these certificates in Windows' list."""
    for_mail = (CUT, "x509_asn", {"1.3.6.1.5.5.7.3.4"})                                                      # one that isn't for websites: never taken
    with mock.patch.object(ssl, "enum_certificates", lambda store: [(c, "x509_asn", True) for c in certificates] + [for_mail] if store == "ROOT" else [], create=True), \
            mock.patch.object(sys, "platform", "win32"):
        yield
names = lambda context: sorted(dict(x[0] for x in c["subject"])["commonName"] for c in context.get_ca_certs() if dict(x[0] for x in c["subject"]).get("commonName", "").startswith("Test "))
urllib.request._opener = None
with windows_has(ONE, BAD, b"", TWO):
    check(TU.watch() is True and urllib.request._opener is not None, "a damaged certificate: the app opens, and its requests are noted")
    context = ssl.create_default_context()
    check(names(context) == ["Test 1", "Test 2"], ("the good ones count, also behind the damaged one", names(context)))
    check(context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname, "every website is still checked")
with windows_has(BAD): check(TU.watch() is True and names(ssl.create_default_context()) == [], "only damaged ones: nothing counts as good")
with windows_has(ONE, TWO): check(TU.watch() is True and names(ssl.create_default_context()) == ["Test 1", "Test 2"], "a healthy PC, as before")
# the same outcome from a setting: some programs ask for the keys of secure connections in a file that Python may not be allowed to write
with mock.patch.dict(os.environ, {"SSLKEYLOGFILE": os.path.join(tempfile.mkdtemp(), "not there", "keys.txt")}):
    check(TU.watch() is True and "SSLKEYLOGFILE" not in os.environ, "a file for the keys that can't be written: the app goes without it")
keys_ = os.path.join(tempfile.mkdtemp(), "keys.txt")
with mock.patch.dict(os.environ, {"SSLKEYLOGFILE": keys_}): check(TU.watch() is True and os.environ["SSLKEYLOGFILE"] == keys_, "one that can be written stays as it is")
def refuse(*a, **k): raise ssl.SSLError("[ASN1: NOT_ENOUGH_DATA] not enough data")
urllib.request._opener = None
with mock.patch.object(ssl, "_create_default_https_context", refuse), mock.patch.object(ssl, "create_default_context", refuse):
    check(TU.watch() is False and urllib.request._opener is None, "whatever else Python refuses: nothing is changed, and nothing is raised")
    check(m.App(), "and the app opens")
# real connections: to a website with a good certificate, and never to one with a stranger's, or with one for another name
d, made = tempfile.mkdtemp(), False
def openssl(*what): subprocess.run(["openssl", *what], cwd=d, check=True, capture_output=True, stdin=subprocess.DEVNULL)
try:
    for who, name in (("ours", "DNS:localhost"), ("stranger", "DNS:localhost"), ("other", "DNS:somewhere.else")):
        by = "ours" if who == "other" else who                                                               # who vouches for it
        if by == who: openssl("req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", who + ".ca.key", "-out", who + ".ca", "-days", "2", "-subj", "/CN=Authority " + who, "-addext", "keyUsage=critical,keyCertSign")
        openssl("req", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", who + ".key", "-out", who + ".csr", "-subj", "/CN=localhost")
        open(os.path.join(d, who + ".ext"), "w").write(f"subjectAltName={name}\nbasicConstraints=CA:FALSE\nauthorityKeyIdentifier=keyid\n")
        openssl("x509", "-req", "-in", who + ".csr", "-CA", by + ".ca", "-CAkey", by + ".ca.key", "-CAcreateserial", "-days", "2", "-extfile", who + ".ext", "-out", who + ".crt")
    made = True
except (OSError, subprocess.CalledProcessError) as e:
    print("note: no openssl that works here, so no real connection was tried:", e)
if made:
    class Page(http.server.BaseHTTPRequestHandler):
        def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"hello")
        def log_message(s, *a): pass
    def website(who):
        site, secure = http.server.HTTPServer(("127.0.0.1", 0), Page), ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        secure.load_cert_chain(os.path.join(d, who + ".crt"), os.path.join(d, who + ".key"))
        site.socket = secure.wrap_socket(site.socket, server_side=True); site.handle_error = lambda *a: None
        threading.Thread(target=site.serve_forever, daemon=True).start()
        return f"https://localhost:{site.server_port}/"
    der = ssl.PEM_cert_to_DER_cert(open(os.path.join(d, "ours.ca")).read())
    with mock.patch.dict(os.environ, {"no_proxy": "localhost", "NO_PROXY": "localhost"}), windows_has(ONE, BAD, der):
        check(TU.watch() is True, "...")
        check(urllib.request.urlopen(website("ours"), timeout=20).read() == b"hello", "a website with a good certificate loads")
        for who, why in (("stranger", "unable to get local issuer"), ("other", "Hostname mismatch")):
            try: urllib.request.urlopen(website(who), timeout=20); check(False, (who, "is let through"))
            except urllib.error.URLError as e: check(isinstance(e.reason, ssl.SSLCertVerificationError) and why in str(e.reason), (who, e.reason))
urllib.request._opener = None

# ---- requests are noted as they go out, also the ones a site sends on
TU.watch()
seen = TU.contacted
seen.clear()
class Fake(urllib.request.BaseHandler):
    handler_order = 100
    def https_open(self, req):
        import email.message
        r = urllib.request.addinfourl(io.BytesIO(b"{}"), email.message.Message(), req.full_url, 200); r.msg = "OK"
        return r
urllib.request._opener.add_handler(Fake())
urllib.request.urlopen("https://poe.ninja/poe2/api/economy/leagues")
urllib.request.urlopen(urllib.request.Request("https://poe.ninja/x", headers={"User-Agent": "t"}), timeout=5)
urllib.request.urlopen("https://somewhere-else.com/x")
check(seen == {"poe.ninja": 2, "somewhere-else.com": 1}, seen)
rows = TU.site_rows()
by = {r["name"]: r for r in rows}
check(by["poe.ninja"]["asked"] == 2 and by["GitHub"]["asked"] == 0, by)
check([r["name"] for r in rows if r["unknown"]] == ["somewhere-else.com"], ("a site that isn't on the list stands out", rows))
TU.watch(); urllib.request.urlopen("https://poe.ninja/y") if False else None
seen.clear()

# ---- is this the real download?
class Resp(io.BytesIO):
    def __init__(s, b): super().__init__(b); s.headers = {"Content-Length": str(len(b))}
    def __enter__(s): return s
    def __exit__(s, *a): pass
def web(files):
    asked = []
    def get(url, timeout=12):
        asked.append(url)
        name = url.rsplit("/", 1)[-1]
        if name not in files:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        return Resp(files[name])
    get.asked = asked
    return get
d = tempfile.mkdtemp()
exe = os.path.join(d, "whatever name.exe"); open(exe, "wb").write(b"MZ real" * 500)
sha = hashlib.sha256(open(exe, "rb").read()).hexdigest()
g = web({"RollsOfExile.exe.sha256": f"{sha}  RollsOfExile.exe\n".encode()})
st, text = TU.check_exe(exe, "0.19.0", "full", g, platform="win32")
check(st == "real" and "0.19.0" in text, (st, text))
ASK = f"https://api.github.com/repos/Tooshort14/RollsOfExile/attestations/sha256:{sha}?predicate_type=provenance"
check(g.asked == ["https://github.com/Tooshort14/RollsOfExile/releases/download/v0.19.0/RollsOfExile.exe.sha256", ASK], g.asked)
g = web({"RollsOfExile-Safe.exe.sha256": b"0" * 64})
st, text = TU.check_exe(exe, "0.19.0", "safe", g, platform="win32")
check(st == "changed" and "github.com/Tooshort14/RollsOfExile" in text, (st, text))
check(len(g.asked) == 1 and sha not in str(g.asked), "nobody is told about a file that isn't GitHub's own")
st, text = TU.check_exe(exe, "9.9.9", "full", web({}), platform="win32")
check(st == "unknown" and "9.9.9" in text, ("a version GitHub doesn't have", st, text))
st, text = TU.check_exe(exe, "0.19.0", "full", web({"RollsOfExile.exe.sha256": b"<html>"}), platform="win32")
check(st == "unknown", ("an answer that isn't a checksum proves nothing", st, text))
def down(url, timeout=12): raise OSError("no internet")
st, text = TU.check_exe(exe, "0.19.0", "full", down, platform="win32")
check(st == "unknown" and "no internet" in text, (st, text))
# GitHub's list of signed build records. The answer's form is from its REST documentation ("List attestations"): since API version 2026-03-10, and in fact since July 2026, it names an address on
# another site instead of the record itself (the app doesn't go there); what a record says is from the code of actions/attest 4.2.2
import base64
def row(sha_=sha, repo="Tooshort14/RollsOfExile", path=".github/workflows/build-exe.yml", kind="https://slsa.dev/provenance/v1", initiator="user", inside=True, **change):
    said = {"_type": "https://in-toto.io/Statement/v1", "subject": [{"name": "RollsOfExile-Safe.exe", "digest": {"sha256": "1" * 64}}, {"name": "RollsOfExile.exe", "digest": {"sha256": sha_}}], "predicateType": kind,
            "predicate": {"buildDefinition": {"buildType": "https://actions.github.io/buildtypes/workflow/v1", "externalParameters": {"workflow": {"ref": "refs/heads/main", "repository": "https://github.com/" + repo, "path": path}}}}}
    bundle = {"mediaType": "application/vnd.dev.sigstore.bundle.v0.3+json", "verificationMaterial": {}, "dsseEnvelope": {"payload": base64.b64encode(json.dumps(said).encode()).decode(), "payloadType": "application/vnd.in-toto+json", "signatures": [{"sig": "x"}]}}
    return dict({"repository_id": 1, "bundle_url": "https://www.example.com/attestations/1.json.sn", "initiator": initiator}, **({"bundle": bundle} if inside else {}), **change)
def asked(*rows, version="9.9.9", answer=None):
    g = web({"RollsOfExile.exe.sha256": sha.encode(), ASK.rsplit("/", 1)[1]: answer if answer is not None else json.dumps({"attestations": list(rows)}).encode()})
    got = TU.check_exe(exe, version, "full", g, platform="win32")
    check(g.asked[1:] == [ASK], ("one question, and never the other site", g.asked)); return got
st, text = asked(row())
check(st == "real" and "signed record" in text and "own build" in text and "doesn't check the signature" in text, (st, text))
for what in (row(inside=False), row(inside=False, bundle=None), row(bundle={"dsseEnvelope": {"payload": "%%%"}}, inside=False), row(bundle={"dsseEnvelope": {"payload": base64.b64encode(b'{"new": "form"}').decode()}}, inside=False)):
    st, text = asked(what)
    check(st == "real" and "signed record" in text and "only sees that" in text and "own build" not in text, ("there is one, and the app can't see what it says: it says less", st, text))
check(asked(row(inside=False), row())[1] == asked(row())[1], "one that can be read is enough")
for what in (row(sha_="2" * 64), row(repo="somebody/RollsOfExile"), row(path=".github/workflows/other.yml"), row(kind="https://example.com/made-up")):
    st, text = asked(what)
    check(st == "unknown" and "something else" in text and "/issues" in text, ("a record about something else is no proof", st, text))
for rows in ((), (row(initiator="github"),), (row(initiator="github", inside=False),)):                # GitHub writes one itself for an "immutable" release, whoever uploaded the files
    st, text = asked(*rows)
    check(st == "unknown" and "no signed record" in text and "/issues" in text and "0.31.1" in text, ("a version that should have one", st, text))
    st, text = asked(*rows, version="0.31.1")
    check(st == "real" and "no signed record" in text and "0.31.1" in text and "nothing to worry about" in text, ("made before there were any: no alarm", st, text))
g = web({"RollsOfExile.exe.sha256": sha.encode()})
check(TU.check_exe(exe, "0.30.0", "full", g, platform="win32")[0] == "real" and TU.check_exe(exe, "0.32.0", "full", g, platform="win32")[0] == "unknown", "404: there is none")
def refused(code, words="rate limit exceeded"):
    def get(url, timeout=12):
        if "attestations" in url: raise urllib.error.HTTPError(url, code, words, {}, None) if code else OSError("no internet")
        return Resp(sha.encode())
    return get
for code, word in ((403, "later"), (429, "later"), (500, "500"), (0, "no internet")):
    for version in ("0.31.1", "9.9.9"):
        st, text = TU.check_exe(exe, version, "full", refused(code), platform="win32")
        check(st == "unknown" and word in text and "matches the one on GitHub" in text and "couldn't be checked" in text and "NOT" not in text and "/issues" not in text, ("no answer: neither fine nor an alarm", code, st, text))
for junk in (b"<html>", b"[]", b"{}", b'{"attestations": 5}', b'{"attestations": ["x"]}'): check(asked(answer=junk)[0] == "unknown", ("an answer that isn't one", junk))
flow = open(os.path.join(ROOT, ".github", "workflows", "build-exe.yml"), encoding="utf-8").read()
check(os.path.exists(os.path.join(ROOT, *TU.WORKFLOW.split("/"))) and TU.WORKFLOW.endswith("/build-exe.yml") and "actions/attest@" in flow, "the workflow that makes the records")
g = web({"RollsOfExile-Safe-Linux.sha256": sha.encode()})
check(TU.check_exe(exe, "9.9.9", "safe", g, platform="linux")[0] == "real" and len(g.asked) == 1, "the files for Linux have a project of their own, without records: not asked, not said")
github = next(x for x in TU.SITES if x.name == "GitHub")
check("SHA-256" in github.sent and "Check my copy" in github.sent and "Nothing about you" in github.sent, ("the page says what GitHub is told now", github.sent))
# how to check it without the app: a fake one could show anything
for edition, name in (("full", "RollsOfExile.exe"), ("safe", "RollsOfExile-Safe.exe")):
    steps = " ".join(t for t in TU.by_hand(edition, "9.9.9", "win32", True))
    check("Get-FileHash" in steps and f"gh attestation verify {name} -R Tooshort14/RollsOfExile" in steps and "PowerShell" in steps and name in steps, steps)
    steps = " ".join(TU.by_hand(edition, "9.9.9", "win32", False)); check(name.replace(".exe", "-9.9.9.zip") in steps and ".exe" not in steps, ("the script version: its zip", steps))
check("sha256sum" in " ".join(TU.by_hand("safe", "9.9.9", "linux", True)) and "gh attestation" not in " ".join(TU.by_hand("safe", "9.9.9", "linux", True)) and "shasum -a 256" in " ".join(TU.by_hand("safe", "9.9.9", "darwin", True)), "the other systems have no Get-FileHash, and no records")
# the script version: each file against the release's zip
folder = os.path.join(d, "RollsOfExile"); os.makedirs(os.path.join(folder, "data"))
files = {"poe2_roller.py": b"a = 1\r\n" * 300, "poe2_tools.py": b"b = 2\n", "data/x.json": b"{}", "README.md": b"hello"}
z = io.BytesIO()
with zipfile.ZipFile(z, "w") as zz:
    for n, b in files.items():
        zz.writestr("RollsOfExile/" + n, b)
zb = z.getvalue()
zsha = hashlib.sha256(zb).hexdigest().encode()
def put(**change):
    for n, b in files.items():
        open(os.path.join(folder, n), "wb").write(change.get(n.split(".")[0].split("/")[-1], b))
rel = {"RollsOfExile-0.19.0.zip": zb, "RollsOfExile-0.19.0.zip.sha256": zsha}
put(); st, text = TU.check_folder(folder, "0.19.0", "full", web(rel))
check(st == "real" and "4 files" in text, (st, text))
put(poe2_roller=b"a = 1\n" * 300); st, text = TU.check_folder(folder, "0.19.0", "full", web(rel))
check(st == "real", ("only the line ends differ", st, text))
put(poe2_tools=b"b = 3\n"); st, text = TU.check_folder(folder, "0.19.0", "full", web(rel))
check(st == "changed" and "poe2_tools.py" in text and "poe2_roller.py" not in text, (st, text))
put(); os.remove(os.path.join(folder, "poe2_tools.py")); st, text = TU.check_folder(folder, "0.19.0", "full", web(rel))
check(st == "changed" and "poe2_tools.py" in text, ("a missing file", st, text))
put(); open(os.path.join(folder, "poe2_extra.py"), "wb").write(b"import os\n"); st, text = TU.check_folder(folder, "0.19.0", "full", web(rel))
check(st == "changed" and "poe2_extra.py" in text, ("a program file the release doesn't have", st, text))
os.remove(os.path.join(folder, "poe2_extra.py")); open(os.path.join(folder, "poe2_roller_config.json"), "w").write("{}")
check(TU.check_folder(folder, "0.19.0", "full", web(rel))[0] == "real", "the player's own settings don't count")
rel["RollsOfExile-0.19.0.zip.sha256"] = b"1" * 64
check(TU.check_folder(folder, "0.19.0", "full", web(rel))[0] == "unknown", "a zip that doesn't fit its checksum proves nothing")
check(TU.check_folder(folder, "9.9.9", "full", web({}))[0] == "unknown", "no such version")

# ---- the words
facts = TU.facts(SAFE_RUN)
text = " ".join(t for _good, t in facts)
if SAFE_RUN:
    check("0 clicks" in text and "0 keys" in text and all(g for g, _t in facts), facts)
    check('"Save filter..."' in text and "asks you where to save" in text and "nothing into the game's folder" in text and "Write filter" not in text, ("the loot filter: only where the player says", text))
else:
    check('"Write filter"' in text and "into the game's filter folder" in text and "Save filter" not in text, ("the loot filter goes into the game's folder", text))
    check("clicks" in facts[0][1] and facts[0][0] is False and "own risk" in facts[0][1], ("Full says it first", facts[0]))
    check(not re.search(r"\b\d[\d,]* (clicks|keys)", text), ("Full shows no count", text))
check("memory" in text and "password" in text, text)
check("hotkeys" in text and "other windows isn't kept or sent" in text and ("looks at the screen only for the Temple page: one picture of the part of the screen where the game's window is, each time you press its key" if SAFE_RUN else "looks at the screen only in a run") in text and "never saved or sent" in text or not SAFE_RUN and "No picture is saved or sent" in text, ("it says that it hears keys, and what it sees of the screen", text))
code = open(os.path.join(ROOT, "poe2_roller.py"), encoding="utf-8").read()
def where(word):
    """The functions of the app that use this."""
    found, now = set(), ""
    for l in code.splitlines():
        now = re.match(r" {0,4}def (\w+)", l).group(1) if re.match(r" {0,4}def \w+", l) else now
        if word in l and not l.lstrip().startswith("def "): found.add(now)
    return found
check(where("screen_part(") == {"_omen_look"} and where("FM.screen") == {"_fast_ready", "_each_look"} and code.replace("def save_screen(", "").index("save_screen(") > code.index("def run_shots("), ("only a run looks at the screen, and only the check of the layout saves a picture", where("screen_part("), where("FM.screen")))
temple = open(os.path.join(ROOT, "poe2_temple_page.py"), encoding="utf-8").read(); take = temple[temple.index("    def _take("):temple.index("    def open_picture(")]
check(temple.count("FM.screen") == take.count("FM.screen") == 1 and temple.count("self.raw(") == take.count("self.raw(") == 1 and temple.count("self._take(") == 2 and "open(" not in take, "the Temple page takes its picture in one place, for the key and the button, and doesn't save it")
import poe2_temple; check(not any(w in open(poe2_temple.__file__, encoding="utf-8").read() for w in ("FM.", "screen_part", "ImageGrab", "BitBlt", "urllib", "socket")), "the planner only gets the picture: it takes none and sends nothing")
src = open(poe2_temple.__file__, encoding="utf-8").read(); check(src.count('"w"') == 1 and not re.search(r'"[wax]b"|write_bytes', src + temple), "and writes one file, as text: the temple itself, never the picture")
# what clicks, types or moves the mouse: only the library that Safe never loads, only in poe2_roller.py, and every function that does it stops in Safe before it gets there
PRESS = re.compile(r"pyautogui\.(click|moveTo|press|hotkey|keyDown|keyUp|mouse|drag|scroll|write|typewrite|\w+Click)")
for f in sorted(glob.glob(os.path.join(ROOT, "poe2_*.py"))):
    src = open(f, encoding="utf-8").read(); check(not re.search("mouse_event|keybd_event|SendInput|SetCursorPos|Controller\\(", src) and (f.endswith("poe2_roller.py") or "pyautogui." not in src), (f, "presses or clicks in a way of its own"))
free = {re.match(r" *def (\w+)", p).group(1) for p in re.split(r"(?m)^(?= {0,4}def )", code)[1:] for at in [PRESS.search(p)] if at and not re.search(r"\bSAFE\b|_no_input\(", p[:at.start()])}
check(free == {"let_go", "_fast_box", "hover"}, ("these three are only called after such a stop. Any other one needs _no_input() or SAFE first", free))
watch = " ".join(t for _g, t in TU.facts(False))
check("stash or inventory" in watch and "Find my orbs" in watch and "stash or inventory" in open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SECURITY.md"), encoding="utf-8").read(), ("and it says that a run looks which cells hold something", watch))
check(all("Craft planner" in x and "item level" in x and "rarity" in x for x in (TU.SITES[0].why + TU.SITES[0].sent,)), "what the planner asks the trade site by itself")
check(where("UP.download(") == {"do_update", "_en_fetch"} and code.count("self.do_update") == code.count("command=self.do_update") == 3 and code.count("self._en_fetch") == code.count("command=self._en_fetch") == 1,
      "a new version, or a missing file, is only loaded after a click on its button")
check("fetch_latest_release()" not in code and re.findall(r"fetch_latest_release\(([^)]*)\)", code) == ["edition=EDITION"] * 2, "and only from our own project")

# ---- SECURITY.md says the same as the page, for people who don't have the app yet
page = open(os.path.join(ROOT, "SECURITY.md"), encoding="utf-8").read(); flat = " ".join(page.split())
rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in page.split("| Website |")[1].splitlines() if l.startswith("|")][1:]
check(rows == [[f"{s.name} ({', '.join(s.hosts)})", s.why, s.sent] for s in TU.SITES], ("the websites, word for word as on the page", rows))
starter = "".join(open(os.path.join(ROOT, f), encoding="utf-8").read() for f in ("Start-RollsOfExile.ps1", "Start_RollsOfExile.bat"))
for h in set(re.findall(r"https?://(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})", starter)): check(h in flat, (h, "the starter of the script version goes there"))
check(set(re.findall(r"https://github\.com/([\w-]+/[\w-]+)", page)) == {UP.GITHUB_REPO, UP.OTHER_REPO} and f"https://github.com/{UP.GITHUB_REPO}/releases" in page, "one place to download, and it is ours")
for word in ("Get-FileHash", "certutil -hashfile", f"gh attestation verify RollsOfExile.exe -R {UP.GITHUB_REPO}", "at your own risk", "Presses keys, clicks, moves the mouse", "**Never.**", "clipboard", "Looks at your screen", "%APPDATA%\\PoE2Roller", TU.LAST_WITHOUT_RECORD, "docs/safety-review.md"):
    check(word.lower() in flat.lower(), ("SECURITY.md lacks", word))
check("report a vulnerability" not in flat.lower(), "GitHub's button for private reports is switched off: don't point to it")
for f in ("README.md", "SECURITY.md"):
    said = " ".join(open(os.path.join(ROOT, f), encoding="utf-8").read().split())
    check("can and get an account banned" in said or "can get an account banned" in said, (f, "the risk, in the same words"))
    check("isn't affiliated with or endorsed by Grinding Gear Games" in said, f)
    check(not re.search(r"(?i)(turn|switch) (it |your antivirus )?off|disable|100 ?%|completely safe|guarantee", said), (f, "promises too much, or tells people to switch protection off"))
readme = " ".join(open(os.path.join(ROOT, "README.md"), encoding="utf-8").read().split())
check("SECURITY.md" in readme and "Every release page shows a virus scan" not in readme, "the README links to it, and claims no scan for every release (0.31.0 had none)")

# ---- the page
a = m.App()
check("Tablets page's price list" in TU.SITES[0].sent and not next(p for p in a.tabs._pages if p["text"] == "Tablets")["hidden"], "both editions have the page that asks the trade site what tablets cost, and it's named here")
a.clog.enabled = False
pages = {p["text"]: p for p in a.tabs._pages}
check("Is it safe?" in pages and not pages["Is it safe?"]["hidden"], sorted(pages))
class SyncThread:
    def __init__(s, target=None, args=(), daemon=None): s.t, s.a = target, args
    def start(s): s.t(*s.a)
m.threading.Thread = SyncThread
note = {}
a.tu_note = type("L", (), {"config": lambda s, **k: note.update(k)})()
with mock.patch.object(TU, "check_folder", lambda *x: ("changed", "2 files differ")):
    a._tu_check(); a._poll()
check(note.get("text") == "2 files differ" and note.get("fg") == m.RED, note)
with mock.patch.object(TU, "check_folder", lambda *x: ("real", "This is the real one")):
    a._tu_check(); a._poll()
check(note.get("fg") == m.GREEN, note)
page_text = open(os.path.join(ROOT, "poe2_roller.py"), encoding="utf-8").read().split("def _build_trust_tab")[1].split("\n    def ")[0]
check("TU.by_hand(EDITION, APP_VERSION)" in page_text and "TU.SAFETY_PAGE" in page_text, "the page has the way to check it from outside, and a link to SECURITY.md")
got = {}
a._clip_put = lambda t: got.__setitem__("t", t)
a._tu_copy()
check("poe.ninja" in got["t"] and m.APP_VERSION in got["t"] and m.GGG_NOTICE in got["t"], got["t"])
check(("0 clicks" in got["t"]) == SAFE_RUN, got["t"][:200])
check(a.vars["alert_discord"].get() == "" or a.vars["alert_discord"].get() not in got["t"], "no webhook in the copy")
print(ok, "checks passed", "(Safe)" if SAFE_RUN else "(Full)")
if not SAFE_RUN:                                                 # and once more as the Safe edition
    raise SystemExit(subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "smoke_trust.py"), "safe"]).returncode)
