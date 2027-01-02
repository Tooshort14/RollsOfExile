"""
"Is it safe?" (no GUI): what the app contacts and tells, what it never does, and whether a copy is the real download.

- SITES: every website the app can contact, why, and what it is told. tests/smoke_trust.py fails when the code has another one.
- watch(): notes every request the program makes from then on (contacted: {host: how often}), also to a site that isn't listed.
- check_exe(), check_folder(): this copy against the files of the same version on GitHub, and for an exe: does GitHub have a signed record
  that our build made it? A fake could lie about itself, so the page also says how to check it from outside: by_hand().
SECURITY.md says the same for people who don't have the app yet. tests/smoke_trust.py compares the two.
"""
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import namedtuple

import poe2_update as UP

Site = namedtuple("Site", "name hosts why sent")
SITES = (
    Site("Path of Exile", ("pathofexile.com", "poecdn.com"), "The official trade site: price checks, what the Craft planner can start from, upgrades for sale, stat names, pictures.",
         "What a price check, the Craft planner, Upgrades, the Waystone roller or the Tablets page's price list looks for (item type, base, stats, damage, defences, waystone tier, rarity, item level, the "
         "level your character has, highest price, league)."),
    Site("poe.ninja", ("poe.ninja",), "Prices of currency, omens, essences and runes.", "The name of your league."),
    Site("GitHub", ("github.com", "githubusercontent.com"), 'New versions of this app, and "Check my copy".',
         "Nothing about you. \"Check my copy\" asks for the SHA-256 number of the app's file: its fingerprint, the same for everybody with that version."),
    Site("pobb.in", ("pobb.in",), "Only when you paste a pobb.in link.", "The link you pasted."),
    Site("Discord", ("discord.com", "discordapp.com"), "Only when you typed your own webhook in Settings.",
         "Your alert: a hit, or a buyer with the item and price."),
)
BROWSER_ONLY = ("www.craftofexile.com", "honorcodes.github.io")  # opened in the player's own browser, never asked by the app

contacted = {}
_lock = threading.Lock()


def site_of(host):
    """The SITES entry a host belongs to, or None."""
    h = (host or "").lower().rstrip(".")
    return next((s for s in SITES if any(h == x or h.endswith("." + x) for x in s.hosts)), None)


class _Note(urllib.request.BaseHandler):
    """Sees each request right before it goes out, also when a site sends the app on to another address."""
    def _note(self, req):
        host = (urllib.parse.urlsplit(req.full_url).hostname or "").lower()
        with _lock:
            contacted[host] = contacted.get(host, 0) + 1
        return req
    http_request = https_request = _note


def _skip_damaged():
    """Windows has a list of who may vouch for a website. Python (up to 3.12 at least) takes the whole list at once, and one damaged certificate in it makes
    it refuse every secure connection. Then they are taken one by one, and only the damaged ones are left out, as newer Pythons do. Nothing else changes:
    a website that nobody on the list vouches for is refused, as always."""
    import ssl
    usual = getattr(ssl.SSLContext, "_load_windows_store_certs", None)
    if usual is None or hasattr(usual, "skips_damaged"):
        return

    def load(self, store, purpose):
        try:
            return usual(self, store, purpose)
        except (ssl.SSLError, ValueError):                         # (ValueError: Python 3.14 and an empty one)
            pass
        for certificate, kind, trust in ssl.enum_certificates(store):
            if kind == "x509_asn" and (trust is True or purpose.oid in trust):
                try:
                    self.load_verify_locations(cadata=certificate)
                except (ssl.SSLError, ValueError):             # damaged, or empty
                    pass
    load.skips_damaged = True
    ssl.SSLContext._load_windows_store_certs = load


def watch():
    """From now on every request of the program is noted. Nothing about the requests changes. The window opens after this, so it never raises: False when Python
    refuses every secure connection on this PC. Then each request says why."""
    for _again in range(2):
        try:
            import ssl
            _skip_damaged()
            ssl.create_default_context()                       # Pythons before 3.12 would only find out at the first request
            urllib.request.install_opener(urllib.request.build_opener(_Note()))
            return True
        except Exception:
            # some programs (a virus scanner, a network tool) ask for the keys of secure connections in a file, and Python may not be allowed to write it
            if not os.environ.pop("SSLKEYLOGFILE", None):
                break
    return False


def site_rows():
    """[{name, why, sent, asked, unknown}]: the listed sites, then any other one that was contacted."""
    with _lock:
        now = dict(contacted)
    rows = [{"name": s.name, "why": s.why, "sent": s.sent, "unknown": False,
             "asked": sum(n for h, n in now.items() if site_of(h) is s)} for s in SITES]
    return rows + [{"name": h, "why": "Not on the list. Please report this.", "sent": "Unknown.", "asked": n, "unknown": True}
                   for h, n in sorted(now.items()) if site_of(h) is None]


TEMPLE = "one picture of the part of the screen where the game's window is, each time you press its key in the game or click \"Read the screen\". What lies over the game there is in it, too."


def facts(safe):
    """[(good, sentence)]"""
    first = ((True, "0 clicks and 0 keys pressed. This edition never clicks, types or moves your mouse: the part that could isn't in it."),
             (True, "It reads what you copied only after your own key press or click, once each time."),
             (True, f"It looks at the screen only for the Temple page: {TEMPLE} The picture is read on this PC and thrown away, never saved or sent.")) if safe else (
             (False, "This edition clicks in the game for you, on the pages you start yourself. That goes against Grinding Gear Games' rules "
                     "and can get an account banned: it's at your own risk. The Safe edition can't click at all."),
             (True, "It clicks or types only in a run you start or when you press its key, and the Stop key ends a run."),
             (True, "It looks at the screen only in a run, when you click \"Find my orbs\", and for the Temple page. In a run: at the light of the stash search in Fast mode, at which cells of your "
                   f"stash or inventory hold something, and at your Omens. For the Temple: {TEMPLE} No picture is saved or sent."))
    return list(first) + [
        (True, "It never reads the game's memory and never changes the game's files."),
        (True, "It hears your keys to know when you press one of its hotkeys, also while another window is in front. What you type in other windows isn't kept or sent."),
        (True, "It has no login. It never asks for a password, a login cookie or your email."),
        (True, "It sends nobody your settings, logs or files. They stay on this PC, unless you post a problem report yourself."),
        (True, "It reads the game's log file, for Sales and the Map tracker"
               + (", and your loot filter when you press \"Save filter...\" in the Craft planner. It asks you where to save the copy, and puts nothing into the "
                  "game's folder by itself. Yours isn't changed." if safe else
                  ". When you press \"Write filter\" in the Craft planner, it reads your loot filter and writes a new one into the game's filter folder. "
                  "Yours isn't changed.")
               + " On the Upgrades page it reads the Path of Building file you open there, again when you save it, and the builds you saved in the game's own build planner when you click \"From the game\"."
               + ("" if safe else " It also looks up your keys in the game's settings, to tell you when one gets in the way of a run.")),
        (True, "The whole code is public, so anyone can check this.")]


# ---------------------------------------------------------------------------------------------------------------
# is this the real download?
# ---------------------------------------------------------------------------------------------------------------
AGAIN = f"Delete this copy and download it again from github.com/{UP.home()}."


def doubt(platform=sys.platform, packed=None):
    """What to do when in doubt. Only the files in the main project get a virus scan (it's Windows' own)."""
    scan = " and the result of a virus scan" if UP.home(platform, packed) == UP.GITHUB_REPO else ""
    return f"A fake copy could lie here. If you doubt yours, download the app again from GitHub: every file there has a SHA-256 number next to it (its fingerprint){scan}."


SAFETY_PAGE = f"https://github.com/{UP.GITHUB_REPO}/blob/main/SECURITY.md"
WORKFLOW = ".github/workflows/build-exe.yml"                      # what builds and publishes our files, and has GitHub sign a record of it
LAST_WITHOUT_RECORD = "0.31.1"                                    # it does that since the version after this one


def by_hand(edition, version, platform=sys.platform, packed=None):
    """How to check the download without this app, step by step, for somebody who never used a command window."""
    packed = getattr(sys, "frozen", False) if packed is None else packed
    home, windows = UP.home(platform, packed), platform.startswith("win")
    name = UP.exe_name(edition, platform) if packed else f"RollsOfExile-{'Safe-' if edition == 'safe' else ''}{version}.zip"
    command = "Get-FileHash" if windows else "shasum -a 256" if platform == "darwin" else "sha256sum"
    steps = [f"Open github.com/{home}/releases yourself and find version {version}. The number of each file is there (sha256).",
             ("Press the Windows key, type PowerShell and press Enter." if windows else "Open the Terminal.") + " A window opens where you can type.",
             f"Type {command} and a space. Then drag the file you downloaded{f' ({name})' if name else ''} from its folder into that window and press Enter.",
             "Compare the long number it shows with the one on GitHub. Capital letters don't matter. One other letter or number, and it isn't our file."]
    if home == UP.GITHUB_REPO:                                      # the project for Linux and Mac has no records
        steps.append(f"If you have GitHub's own tool (cli.github.com): gh attestation verify {name} -R {home} also checks the signature, and that our build made the file.")
    return steps


def _url(version, name, repo=UP.GITHUB_REPO):
    return f"https://github.com/{repo}/releases/download/v{version}/{name}"


def _checksum(version, name, get, repo=UP.GITHUB_REPO):
    """The published SHA-256 of a release file. Raises when there is none."""
    with get(_url(version, name + ".sha256", repo)) as r:
        word = (r.read(300).decode("utf-8", "replace").split() or [""])[0].lower()
    if not re.fullmatch(r"[0-9a-f]{64}", word):
        raise ValueError("GitHub's answer isn't a checksum")
    return word


def _says(row, sha, repo):
    """What one entry of GitHub's list is: see _record."""
    if row.get("initiator", "user") != "user":
        return ""                                                 # GitHub's own note about a release that can't be changed any more: not about who built the file
    try:
        said = json.loads(base64.b64decode(row["bundle"]["dsseEnvelope"]["payload"]))
        flow = said["predicate"]["buildDefinition"]["externalParameters"]["workflow"]
        files = {s["digest"].get("sha256") for s in said["subject"]}
        kind, project, path = said["predicateType"], flow["repository"].lower(), flow["path"]
    except (KeyError, TypeError, ValueError, AttributeError):
        return "there"
    fits = sha in files and kind.startswith("https://slsa.dev/provenance/") and project == f"https://github.com/{repo}".lower() and path == WORKFLOW
    return "ours" if fits else "other"


def _record(sha, repo, get):
    """What GitHub has in its list of signed build records for this file in our project: "ours" (it names this file, this project and its build), "there" (there is one, but the answer only
    has an address of it on another site, where the app doesn't go), "other" (it is about something else) or "" (none). Nobody checks the signature here. Raises without an answer."""
    try:
        with get(f"https://api.github.com/repos/{repo}/attestations/sha256:{sha}?predicate_type=provenance") as r:
            rows = json.loads(r.read(8_000_000).decode("utf-8"))["attestations"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return ""
        raise
    found = {_says(row, sha, repo) for row in rows}
    return next((x for x in ("ours", "there", "other") if x in found), "")


def _with_record(name, version, sha, repo, get):
    """The answer for a file that matches its release: is there a signed record, too?"""
    try:
        record = _record(sha, repo, get)
    except Exception as e:
        why = "GitHub answers only so many questions an hour. Try again later." if isinstance(e, urllib.error.HTTPError) and e.code in (403, 429) else f"{e}"
        return "unknown", f"This copy matches the one on GitHub ({name}, version {version}). Whether GitHub also has a signed record of it couldn't be checked: {why}"
    real = f"This is the real {name}, version {version}: it matches the one on GitHub exactly."
    if record == "ours":
        return "real", f"{real} GitHub also has a signed record that our own build made it. The app doesn't check the signature: the last step below does."
    if record == "there":
        return "real", f"{real} GitHub also has a signed record of where it was built. The app only sees that there is one, it doesn't check it: the last step below does."
    if record == "" and not UP.is_newer(version, LAST_WITHOUT_RECORD):
        return "real", f"{real} There's no signed record of where it was built, and that's nothing to worry about: up to {LAST_WITHOUT_RECORD} no version has one."
    odd = "its signed record on GitHub is about something else" if record else f"GitHub has no signed record of it, and every version after {LAST_WITHOUT_RECORD} should have one"
    return "unknown", f"This is the same {name} as on the release page of version {version}. But {odd}. Better wait with it, and tell us: github.com/{repo}/issues"


def _why(e, version):
    if isinstance(e, urllib.error.HTTPError) and e.code == 404:
        return f"GitHub has no version {version} to compare with."
    return f"Couldn't check it: {e}"


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def check_exe(path, version, edition="full", get=None, platform=sys.platform):
    """("real" | "changed" | "unknown", sentence) for the single-file version."""
    name = UP.exe_name(edition, platform)
    if platform == "darwin" or not name:              # an app on a Mac is a folder: there is no one checksum for it
        return "unknown", f"The app can't check itself on this system. The checksums are on github.com/{UP.home(platform, True)}, under Releases."
    try:
        want = _checksum(version, name, get or UP._get, UP.home(platform, True))
        mine = file_sha(path)
    except Exception as e:
        return "unknown", _why(e, version)
    if mine == want:
        repo = UP.home(platform, True)
        if repo == UP.GITHUB_REPO:
            return _with_record(name, version, mine, repo, get or UP._get)
        return "real", f"This is the real {name}, version {version}: it matches the one on GitHub exactly."
    return "changed", f"This is NOT the {name} from GitHub. {AGAIN}"


def check_folder(folder, version, edition="full", get=None):
    """The same for the script version: every program file against the release's zip. Line ends don't count, and neither do the
    player's settings and logs."""
    get = get or UP._get
    name = f"RollsOfExile-{'Safe-' if edition == 'safe' else ''}{version}.zip"
    same = lambda b: b.replace(b"\r\n", b"\n")
    tmp = os.path.join(tempfile.mkdtemp(), "release.zip")
    try:
        want = _checksum(version, name, get)
        with get(_url(version, name)) as r, open(tmp, "wb") as f:
            f.write(r.read())
        if file_sha(tmp) != want:
            raise ValueError("the download was damaged on the way")
        members, other = UP.zip_files(tmp), []
        with zipfile.ZipFile(tmp) as z:
            for rel, member in sorted(members.items()):
                here = os.path.join(folder, *rel.split("/"))
                try:
                    with open(here, "rb") as f:
                        if same(f.read()) != same(z.read(member)):
                            other.append(rel)
                except OSError:
                    other.append(rel + " (missing)")
        other += [n for n in sorted(os.listdir(folder)) if n.lower().endswith((".py", ".pyw", ".exe", ".dll")) and n not in members]
    except Exception as e:
        return "unknown", _why(e, version)
    finally:
        try:
            os.remove(tmp)
            os.rmdir(os.path.dirname(tmp))
        except OSError:
            pass
    if not other:
        return "real", f"This is the real Rolls of Exile {version}: all {len(members)} files match the ones on GitHub."
    show = ", ".join(other[:4]) + (f" and {len(other) - 4} more" if len(other) > 4 else "")
    return "changed", (f"{len(other)} {'file isn' if len(other) == 1 else 'files aren'}'t the same as in version {version} on GitHub: {show}. "
                       f"If you didn't change {'it' if len(other) == 1 else 'them'} yourself: {AGAIN[0].lower() + AGAIN[1:]}")
