"""No clean scan, no release: Windows Defender on the build machine looks at every file that players download, and build-exe.yml goes on only when it calls all of them clean.

    python tools/virus_scan.py dist 1.2.3          the files of a release; writes dist/scan.md for the release's text
    python tools/virus_scan.py --try FILE ...      only says what comes out (windows-test.yml)

Why it isn't a line in the workflow: Defender can be off for a moment on GitHub's machines ("Failed with hr = 0x800106ba"). That ends with the same code as a finding, so 0.15.0's page
says "threat found" where nothing was scanned, and 0.31.0 went out unscanned. So the answer's words count, and an answer that isn't clear is asked for again.
VirusTotal is asked, too, when there is a VT_API_KEY. It informs: a few of its engines often flag unsigned programs that press keys, so its number never stops a release."""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

WAITS = (0, 30, 60, 120, 240)                              # seconds before each try. All of them in vain: about 8 minutes
VT = "https://www.virustotal.com/api/v3"
NOTE = ("_Rolls of Exile was called PoE2 Roller. The PoE2Roller-named files are identical copies (same SHA-256) so older versions can still update themselves; new downloads: take the "
        "RollsOfExile files._")


def files(version):
    """The four files of a release that are scanned."""
    return ("RollsOfExile.exe", "RollsOfExile-Safe.exe", f"RollsOfExile-{version}.zip", f"RollsOfExile-Safe-{version}.zip")


def twin(name):
    """The same file under the app's old name."""
    return name.replace("RollsOfExile", "PoE2Roller", 1)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------------------------------------------------------------- Windows Defender
def verdict(code, text):
    """What an answer of MpCmdRun means: ("clean", ""), ("threat", its name) or ("none", why there is no result). Only a clear "clean" is one."""
    names = list(dict.fromkeys(re.findall(r"(?m)^[ \t]*Threat[ \t]*:[ \t]*(\S.*?)\s*$", text)))
    if names or any(int(n) for n in re.findall(r"found (\d+) threat", text)):
        return "threat", ", ".join(names) or "it gave no name"
    failed = re.search(r"hr = (0x[0-9a-fA-F]+)", text)
    if failed:
        off = failed.group(1).lower() == "0x800106ba"
        return "none", ("Defender wasn't running" if off else "Defender had an error") + f" ({failed.group(1)})"
    if code == 0 and "found no threats" in text:
        return "clean", ""
    return "none", f"no clear answer (code {code}): {' '.join(text.split())[-160:] or 'it said nothing'}"


def run(cmd, timeout=900):
    """(exit code or None, everything it said)"""
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"{type(e).__name__}: {e}"
    return r.returncode, (r.stdout + b"\n" + r.stderr).decode("utf-8", "replace").replace("\0", "")


def scanners():
    """Where Defender's command is: Windows' own place, and the newest one that came with an update."""
    number = lambda path: [int(n) for n in re.findall(r"\d+", os.path.basename(os.path.dirname(path)))]
    newer = glob.glob(os.path.join(os.environ.get("ProgramData", "C:\\ProgramData"), "Microsoft", "Windows Defender", "Platform", "*", "MpCmdRun.exe"))
    return [os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Windows Defender", "MpCmdRun.exe")] + sorted(newer, key=number)[-1:]


def scan(paths, run=run, sleep=time.sleep):
    """({file name: verdict}, was the newest list of known viruses there). Each try starts Defender's service and gets the newest list. A finding stays one; only what has no result yet is asked again."""
    out, fresh, tools = {}, False, scanners()
    sc = os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "System32", "sc.exe")
    for n, wait in enumerate(WAITS):
        sleep(wait)
        tool = tools[n % len(tools)]                       # one place doesn't answer: the next try takes the other
        steps = [[sc, "start", "WinDefend"], [tool, "-SignatureUpdate"]]
        if n:
            steps.insert(1, [tool, "-WdEnable"])
        for step in steps:
            code, said = run(step)
            print(f"[try {n + 1}] {os.path.basename(step[0])} {' '.join(step[1:])}: code {code}. {' '.join(said.split())[-300:]}", flush=True)
        fresh = fresh or code == 0
        for path in paths:
            name = os.path.basename(path)
            if out.get(name, ("none",))[0] == "none":
                # -DisableRemediation: it only looks. It also looks into zips, and at folders that the machine leaves out otherwise (GitHub's leaves out C: and D:)
                code, said = run([tool, "-Scan", "-ScanType", "3", "-File", os.path.abspath(path), "-DisableRemediation"])
                out[name] = verdict(code, said)
                print(f"[try {n + 1}] {name}: {' '.join(out[name]).strip()}\n{said.strip()}", flush=True)
        if all(kind != "none" for kind, _why in out.values()):
            break
    return out, fresh


# ---------------------------------------------------------------- VirusTotal
def ask(url, key, body=None, kind=None):
    head = {"x-apikey": key, "Accept": "application/json"}
    if kind:
        head["Content-Type"] = kind
    with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=head), timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))


def virustotal(paths, key, ask=ask, sleep=time.sleep):
    """{file name: what the release's text says about it}. Whatever goes wrong here is only said."""
    def patient(*a):
        for _again in range(5):
            try:
                return ask(*a)
            except urllib.error.HTTPError as e:            # a free key may ask four times a minute
                if e.code != 429:
                    raise
                sleep(60)
        return ask(*a)
    out, waiting = {}, {}
    for path in paths:
        name = os.path.basename(path)
        try:
            with open(path, "rb") as f:
                data = f.read()
            edge = hashlib.sha256(data).hexdigest()
            body = (f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode() + data + f"\r\n--{edge}--\r\n".encode()
            to = VT + "/files" if len(data) < 32_000_000 else patient(VT + "/files/upload_url", key)["data"]       # larger ones have an address of their own
            waiting[name] = patient(to, key, body, "multipart/form-data; boundary=" + edge)["data"]["id"], f"(https://www.virustotal.com/gui/file/{edge})"
            out[name] = f"VirusTotal: isn't finished yet {waiting[name][1]}"
        except Exception as e:
            print(f"VirusTotal, {name}: {type(e).__name__}: {e}", flush=True)
            out[name] = "VirusTotal: no answer"
    for _again in range(15):                               # about a quarter of an hour, then the text says that it isn't finished
        for name, (number, link) in list(waiting.items()):
            sleep(16)
            try:
                found = patient(f"{VT}/analyses/{number}", key)["data"]["attributes"]
                if found["status"] == "completed":
                    s = found["stats"]
                    bad = int(s.get("malicious", 0)) + int(s.get("suspicious", 0))
                    out[name] = f"VirusTotal: {bad} of {bad + int(s.get('undetected', 0)) + int(s.get('harmless', 0))} engines flag it {link}"
                    del waiting[name]
            except Exception as e:
                print(f"VirusTotal, {name}: {type(e).__name__}: {e}", flush=True)
    return out


# ---------------------------------------------------------------- a release
def stop(why, what_now):
    print(f"NOT RELEASED: {why}\n{what_now}\nNothing was published.")
    print(f"::error title=Not released::{why} {what_now}".replace("\n", " "), flush=True)        # GitHub shows it on top of the run's page
    return False


def release(folder, version, key="", run=run, sleep=time.sleep, ask=ask):
    """True when every file that players download is clean. Then folder/scan.md is there."""
    text = os.path.join(folder, "scan.md")
    if os.path.exists(text):
        os.remove(text)
    paths = [os.path.join(folder, n) for n in files(version)]
    for path in paths:
        name, old = os.path.basename(path), os.path.join(folder, twin(os.path.basename(path)))
        if not os.path.exists(path) or not os.path.exists(old):
            return stop(f"{name} or its copy {twin(name)} isn't there.", "The steps before this one have to make both.")
        if sha(path) != sha(old):
            return stop(f"{twin(name)} isn't an exact copy of {name}, so nobody would have scanned it.", "Run the whole job again (Re-run all jobs).")
    out, fresh = scan(paths, run, sleep)
    found = [f"{n} ({why})" for n, (kind, why) in out.items() if kind == "threat"]
    if found:
        return stop(f"Windows Defender found something in {', '.join(found)}.",
                    "Look at the finding first: what is it, and since which change? Running the job again doesn't answer that. A false alarm is reported to Microsoft at "
                    "https://www.microsoft.com/wdsi/filesubmission, and the release waits until Defender calls the files clean.")
    open_ = [f"{n}: {why}" for n, (kind, why) in out.items() if kind != "clean"]
    if open_:
        return stop(f"Windows Defender gave no result after {len(WAITS)} tries. {'; '.join(open_)}.",
                    "That's the build machine, not the app. Run the job again: open this run on GitHub, then Re-run jobs > Re-run all jobs.")
    more = virustotal(paths, key, ask, sleep) if key else {}
    lines = ["### Virus scan", ""] + [f"- `{n}` · SHA-256 `{sha(p)}` · Windows Defender: clean" + (f" · {more[n]}" if n in more else "") for n, p in zip(files(version), paths)] + [""]
    if not fresh:
        lines += ["The newest list of known viruses couldn't be loaded, so Defender used the older one of the build machine.", ""]
    lines += ["A version only goes out when Windows Defender calls all of its files clean. "
              + ("VirusTotal asks many other scanners. A few of them often flag unsigned programs that press keys (like this one), so that number informs you and doesn't stop a release. " if more else
                 "Other scanners sometimes flag unsigned programs that press keys (like this one). ") + "The code is open in this repository.", "", NOTE, ""]
    with open(text, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("\n".join(lines), flush=True)
    return True


def main(args):
    if args[:1] == ["--try"] and args[1:]:
        out, fresh = scan(args[1:])
        print(f"{out}\nthe newest list was {'there' if fresh else 'NOT there'}")
        return 0 if all(kind == "clean" for kind, _why in out.values()) else 1
    if len(args) != 2:
        print("Which folder, and which version?")
        return 1
    return 0 if release(*args, os.environ.get("VT_API_KEY", "").strip()) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
