"""The text of a release, and the last look before it is published (build-exe.yml).

    python tools/release_text.py review 1.2.3          is docs/safety-review.md about this version, and about these files? Without it nothing is built or published
    python tools/release_text.py write dist 1.2.3      dist/release.md: what's new, the virus scan (dist/scan.md), and where to read on
    python tools/release_text.py ready dist 1.2.3      is every file there, unchanged since the scan, and called clean?

The app shows this text before a player updates (poe2_update.notes_lines): short, and addresses are written out, because it doesn't know links."""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import poe2_update as UP
import virus_scan as VS

TITLE = "# Safety review of Rolls of Exile "
GAP = "[fill in"                                           # what is still open in the form
PARTS = ("## What was looked for", "## Found and fixed", "## What couldn't be checked")
WORDS = ("**Commits:**", "**Reviewed commit:**", "**Date:**", "**Who did it:**", "AI agent", "not an independent audit by a person")


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def page(version, file):
    return f"https://github.com/{UP.GITHUB_REPO}/blob/v{version}/{file}"


def review_problem(version, text=None):
    """What keeps docs/safety-review.md from being the review of this version, or ""."""
    text = (read("docs", "safety-review.md") if text is None else text).replace("\r\n", "\n")
    if not text.startswith(TITLE + version + "\n"):
        return f"docs/safety-review.md isn't about {version}: it starts with {text.split(chr(10))[0]!r}. The safety-checker has to look at this version first."
    if GAP in text:
        return "docs/safety-review.md isn't finished: " + "; ".join(re.findall(re.escape(GAP) + r"[^\]]*\]?", text)[:3])
    if "empty form" in text:
        return "docs/safety-review.md still says on top that it is the empty form"
    missing = [p for p in PARTS + WORDS if p not in text]
    return f"docs/safety-review.md lacks {missing}" if missing else ""


def unseen(text, folder=ROOT):
    """What the review hasn't seen, or "": it names the commit it was made on, and after that only the review itself and our notes (claude/) may change."""
    sha = re.search(r"^- \*\*Reviewed commit:\*\* `([0-9a-f]{40})`$", text.replace("\r\n", "\n"), re.M)
    if not sha:
        return "docs/safety-review.md doesn't name the commit it is about (**Reviewed commit:** and all 40 characters)"
    git = lambda *x: subprocess.run(["git", "-C", folder, *x], capture_output=True, text=True)
    if git("merge-base", "--is-ancestor", sha[1], "HEAD").returncode:
        return f"the reviewed commit {sha[1]} isn't part of this version"
    changed = git("diff", "--name-only", "--no-renames", sha[1], "HEAD")
    if changed.returncode:
        return "git can't say what changed since the review"
    rest = [f for f in changed.stdout.splitlines() if f != "docs/safety-review.md" and not f.startswith("claude/")]
    return f"changed after the review, so nobody has looked at it: {', '.join(rest[:9])}" if rest else ""


def compose(version, scan, new):
    """The release's text. new: docs/whats-new.md; when it is about another version it is left out."""
    new, scan = new.replace("\r\n", "\n").strip(), scan.replace("\r\n", "\n").strip()
    if not new.startswith(f"### New in {version}\n"):
        print("docs/whats-new.md is about another version, so it's left out")
        new = ""
    return "\n\n".join([new] * bool(new) + [
        scan,
        f"Each exe and zip has a signed record of where it was built. How to check your download: {page(version, 'SECURITY.md')}",
        f"An AI agent that didn't write the changes looked over this version. What it found: {page(version, 'docs/safety-review.md')}"]) + "\n"


def not_ready(folder, version):
    """What keeps these files from being published, or ""."""
    try:
        with open(os.path.join(folder, "release.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return "release.md isn't there"
    for name in VS.files(version):
        for file in (name, VS.twin(name)):
            path = os.path.join(folder, file)
            if not os.path.exists(path) or not os.path.exists(path + ".sha256"):
                return f"{file} or its checksum isn't there"
            with open(path + ".sha256", encoding="ascii", errors="replace") as f:
                if f.read().split() != [VS.sha(path), file]:
                    return f"{file} doesn't fit its checksum"
            if f"- `{name}` · SHA-256 `{VS.sha(path)}` · Windows Defender: clean" not in text:
                return f"the virus scan doesn't call this very {file} clean"
    return "" if page(version, "docs/safety-review.md") in text else "the text has no link to docs/safety-review.md"


def main(args):
    what, *more = args or [""]
    if what == "review" and len(more) == 1:
        problem = review_problem(more[0]) or unseen(read("docs", "safety-review.md"))
    elif what == "write" and len(more) == 2:
        with open(os.path.join(more[0], "scan.md"), encoding="utf-8") as f:
            text = compose(more[1], f.read(), read("docs", "whats-new.md"))
        with open(os.path.join(more[0], "release.md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        problem = ""
    elif what == "ready" and len(more) == 2:
        problem = not_ready(*more)
    else:
        problem = "review VERSION, write FOLDER VERSION or ready FOLDER VERSION?"
    print(f"NOT RELEASED: {problem}\n::error title=Not released::{problem}" if problem else "Fine.")
    return 1 if problem else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
