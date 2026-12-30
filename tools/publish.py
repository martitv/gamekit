"""gk publish <version>: puts a version online: the zip as a release and the website, both in the public repo of site/site.json.
gk unpublish <version>: takes it back; the version before it is the download again.

Publishing stops unless this checkout is a commit of `main` that `gk test` found green here, the notes are for exactly this game (`until`), and
`gk release` builds, checks and plays it. Then it looks at the page as a stranger: every file, and the zip downloaded from the link on
the page and played again. If anything of that fails, it takes the version back itself.
Nothing goes public without the director's yes for this version and this commit. Without it `gk publish` does all the rest and stops: ready, waits for the director. Their words are
written with `--yes` and landed on main. `gk unpublish` needs no yes. `--dry` lists what would go out and builds no game.
Off until site/site.json names the repo and the name commits there have.
The public repo has nothing of this one: no history, no code. Its Pages serve branch main, folder /.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import http.client
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import kit
import landing
import patch
import release
import rough

OUT_TYPES = {".html", ".css", ".jpg", ".png", ".mp4", ".ttf", ".woff2", ".txt"}
OUT_FILES = {".nojekyll", "README.md"}
BIGGEST = 50_000_000  # GitHub refuses a file over 100 MB; a zip in here is a mistake
PAGES_WAIT = 600.0  # seconds; GitHub needs one or two minutes, and its cache can hold an old page for ten
ZIP_WAIT = 300.0  # seconds; what GitHub shows or hides is so for a stranger only some seconds later
ZIP_AGAIN = 10.0
YES = "site/approvals.jsonl"
README = """# {title}

The website and the test builds of {title}. Play it: {pages}

What do you think of it, what broke? Write it in the [issues]({issues}). The game's own code is not here.
"""


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
    r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise SystemExit(f"FAIL {' '.join(cmd[:4])}: {(r.stderr or r.stdout).strip()[:600]}")
    return r.stdout.strip()


# ----------------------------------------------------------------- before

def commits_as(root: Path) -> tuple[str, str]:
    """The name and mail commits in the public repo have: never what this computer's git settings say."""
    who = patch.about_of(root)["commits_as"]
    return who["name"], who["mail"]


def not_ready(root: Path, version: str) -> list[str]:
    """Why this checkout may not go online."""
    out = ["there are changes that are not committed"] if run(["git", "status", "--porcelain"], root) else []
    run(["git", "fetch", "-q", "origin", "main"], root)
    head = run(["git", "rev-parse", "HEAD"], root)
    if subprocess.run(["git", "merge-base", "--is-ancestor", head, "origin/main"], cwd=root).returncode:
        return out + ["this is not a commit of main (git checkout --detach origin/main)"]
    try:
        trouble = landing.suite_trouble(root, head)
    except landing.No as e:
        trouble = f"the result of the suite cannot be read: {e}"
    out += [trouble] if trouble else []
    return out + notes_trouble(root, version)


def notes_trouble(root: Path, version: str) -> list[str]:
    notes = next((p for p in patch.patches(root / "site") if p["version"] == version), None)
    if not notes:
        return [f"no notes: gk patch {version}"]
    if notes["draft"]:
        return ["its notes are still a draft"]
    r = subprocess.run(["git", "diff", "--name-only", notes["until"], "HEAD", "--", "game", ":!game/test", ":!game/demo"], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        return [f"`until` {notes['until']}: no such commit here"]
    changed = r.stdout.split()
    return [f"the game changed after `until` {notes['until']}: {len(changed)} files, {changed[0]}"] if changed else []


def has_yes(ledger: str, version: str, commit: str) -> bool:
    """Whether the director said yes to this version of this commit. `ledger`: the text of YES."""
    rows = [json.loads(line) for line in ledger.splitlines() if line.strip()]
    return any(r["version"] == version and r["commit"] == commit and r["words"].strip() for r in rows)


def yes_on_main(root: Path, version: str) -> bool:
    """Read from main and not from here: this checkout stays the commit that was tested, and a yes that nobody landed is none."""
    run(["git", "fetch", "-q", "origin", "main"], root)
    if not run(["git", "ls-tree", "--name-only", "origin/main", "--", YES], root):
        return False
    return has_yes(run(["git", "show", f"origin/main:{YES}"], root), version, run(["git", "rev-parse", "HEAD"], root))


def write_yes(root: Path, version: str, commit: str, words: str) -> int:
    if not words.strip():
        raise SystemExit("the yes is in the director's own words, not empty")
    full = run(["git", "rev-parse", "--verify", f"{commit}^{{commit}}"], root)
    run(["git", "merge-base", "--is-ancestor", full, "origin/main"], root)
    row = {"version": version, "commit": full, "words": words.strip(), "date": dt.date.today().isoformat()}
    with (root / YES).open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"written in {YES}: {version} at {full[:7]}. Land it, then: git checkout --detach {full[:7]}, gk publish {version}")
    return 0


def has_sound(video: Path) -> bool:
    return bool(run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(video)]))


def outgoing_trouble(out: Path, ours: release.Ours) -> list[str]:
    """What may not go to the public repo, of the files in `out`."""
    bad = []
    for file in sorted(p for p in out.rglob("*") if p.is_file()):
        name, data = file.relative_to(out).as_posix(), file.read_bytes()
        if name not in OUT_FILES and file.suffix not in OUT_TYPES:
            bad.append(f"{name}: not a kind of file the site has")
        if len(data) > BIGGEST:
            bad.append(f"{name}: {len(data) / 1e6:.0f} MB")
        # The font licences have the addresses of those who made the fonts.
        found = release.leaks(data, ours.secrets, ours.paths) + release.personal(data, ours.words, is_ours=not name.startswith("fonts/"))
        bad += [f"{name}: {what}" for what in found]
        if file.suffix == ".mp4" and has_sound(file):
            bad.append(f"{name}: has sound (our sounds may not be given away as loose files)")
    return bad


# ----------------------------------------------------------------- the public repo

def releases(repo: str) -> dict[str, dict]:
    """Version -> its release, hidden ones too."""
    return {r["tag_name"]: r for r in json.loads(run(["gh", "api", f"repos/{repo}/releases?per_page=100"]))}


def online(found: dict[str, dict]) -> dict[str, int]:
    """Version -> size of its zip, of those a stranger can download."""
    return {v: r["assets"][0]["size"] for v, r in found.items() if not r["draft"] and r["assets"]}


def make_site(gk: release.Gk, main_root: Path, repo: str, versions: dict[str, int]) -> Path:
    """The site as it goes out, with only these versions on it, checked."""
    out = gk.root / ".gk/site-online"
    patch.build(gk.root, main_root, out, versions)
    (out / ".nojekyll").write_text("")
    (out / "README.md").write_text(README.format(title=kit.title(gk.root), pages=patch.pages_url(repo), issues=patch.issues_url(repo)), encoding="utf-8", newline="\n")
    if bad := outgoing_trouble(out, release.ours_of(gk)):
        raise SystemExit("FAIL this must not leave the computer\n  " + "\n  ".join(bad))
    return out


def push_site(out: Path, remote: str, work: Path, message: str, name: str, mail: str) -> bool:
    """One commit with exactly the files of `out` on top of what is in the public repo. False: it has them already."""
    if work.exists():
        shutil.rmtree(work, onerror=lambda f, p, _: (os.chmod(p, 0o700), f(p)))  # git's own files are read-only on Windows
    run(["git", "clone", "-q", "-c", "core.autocrlf=false", remote, str(work)])
    if not run(["git", "branch", "-r"], work):
        run(["git", "symbolic-ref", "HEAD", "refs/heads/main"], work)
    for old in work.iterdir():
        if old.name != ".git":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(out, work, dirs_exist_ok=True)
    run(["git", "add", "-A"], work)
    if not run(["git", "status", "--porcelain"], work):
        return False
    who = {f"GIT_{role}_{what}": value for role in ("AUTHOR", "COMMITTER") for what, value in (("NAME", name), ("EMAIL", mail))}
    run(["git", "commit", "-q", "-m", message], work, dict(os.environ) | who)
    names = set(run(["git", "log", "--format=%an <%ae>%n%cn <%ce>"], work).splitlines())
    if names != {f"{name} <{mail}>"}:
        raise SystemExit(f"FAIL a commit for the public repo has another name than {name}; nothing was pushed")
    run(["git", "push", "-q", "origin", "HEAD:main"], work)
    return True


# ----------------------------------------------------------------- as a stranger

def fetch(url: str, most: int | None = None) -> bytes | None:
    """Without any login, the first `most` bytes or all. None: it is not there. OSError: no telling."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            return r.read(most)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    except http.client.HTTPException as e:  # cut off halfway
        raise OSError(f"{type(e).__name__}: {e}") from e


def wait_for_pages(out: Path, base: str) -> list[str]:
    """Waits until each file of `out` is served as it is here. What still is not, after a while."""
    left = [p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.name not in OUT_FILES]
    until = time.monotonic() + PAGES_WAIT

    def differs(name: str) -> bool:
        try:
            return fetch(base + name) != (out / name).read_bytes()
        except OSError:
            return True

    with ThreadPoolExecutor(8) as pool:
        while left:
            left = [name for name, wrong in zip(left, pool.map(differs, left)) if wrong]
            if not left or time.monotonic() > until:
                break
            time.sleep(10)
    return [f"not online as it is here: {name}" for name in left]


def download_link(index: str) -> str:
    m = re.search(r'<a class="get" href="([^"]+)"', index)
    return m[1] if m else ""


def wait_for_zip(trouble: Callable[[], str]) -> str:
    """Asks until there is no trouble. What it still is, after a while."""
    until = time.monotonic() + ZIP_WAIT
    while True:
        try:
            wrong = trouble()
        except OSError as e:
            wrong = f"no telling about the zip: {e}"
        if not wrong or time.monotonic() >= until:
            return wrong
        print(f"not yet: {wrong}", flush=True)
        time.sleep(ZIP_AGAIN)


def zip_trouble(link: str, bundle: Path, got: Path) -> str:
    """Downloads it to `got`, which must be the same as `bundle`."""
    data = fetch(link)
    if data is None:
        return f"the zip is not there: {link}"
    got.write_bytes(data)
    return "" if sha(got) == sha(bundle) else f"the zip online is not the one built here: {len(data)} bytes"


def still_there(link: str) -> str:
    return "" if fetch(link, 1) is None else f"the zip can still be downloaded: {link}"


def stranger_trouble(gk: release.Gk, out: Path, repo: str, version: str, bundle: Path) -> list[str]:
    """Opens the page, downloads what its button gives and plays it."""
    base = patch.pages_url(repo)
    if bad := wait_for_pages(out, base):
        return bad
    link = download_link((fetch(base + "index.html") or b"").decode("utf-8"))
    if link != patch.zip_url(gk.root, repo, version):
        return [f"the button of the page gives {link or 'nothing'}"]
    with tempfile.TemporaryDirectory() as tmp:
        got = Path(tmp) / bundle.name
        print(f"downloading {link}", flush=True)
        if wrong := wait_for_zip(lambda: zip_trouble(link, bundle, got)):
            return [wrong]
        print("the same as built here; now it is played, in a window", flush=True)
        return release.walk(gk, got, gk.root / ".gk/release" / f"{bundle.stem}-online-walk")[0]


# ----------------------------------------------------------------- commands

def take_back(gk: release.Gk, main_root: Path, repo: str, version: str) -> int:
    """The site without it is made first: if that fails, page and download still belong together. Then the download goes, then the page."""
    left = {v: size for v, size in online(releases(repo)).items() if v != version}
    out = make_site(gk, main_root, repo, left)
    run(["gh", "release", "edit", version, "-R", repo, "--draft=true"])
    push_site(out, f"https://github.com/{repo}.git", gk.root / ".gk/public", f"Take back {version}", *commits_as(gk.root))
    bad = wait_for_pages(out, patch.pages_url(repo))
    if wrong := wait_for_zip(lambda: still_there(patch.zip_url(gk.root, repo, version))):
        bad.append(wrong)
    if bad:
        return release.fail(f"{version} is not wholly gone", bad)
    print(f"taken back: {version}. Download now: {max(left, key=patch.order) if left else 'none'}")
    return 0


def roll_back(gk: release.Gk, main_root: Path, repo: str, version: str) -> None:
    """After a publish that failed, perhaps because the network did: tries for some minutes, and says so when it could not."""
    for wait in (0, 15, 60, 120):
        time.sleep(wait)
        try:
            if version not in online(releases(repo)) or take_back(gk, main_root, repo, version) == 0:
                return
        except (Exception, SystemExit) as e:
            print(f"not taken back yet: {e}", flush=True)
    print(f"FAIL {version} MAY STILL BE ONLINE. Look at {patch.pages_url(repo)} and run: gk unpublish {version}")


def sha(file: Path) -> str:
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(f.read()).hexdigest()


def note_of(bundle: Path) -> Path:
    return bundle.with_suffix(".ready.json")


def kept_build(root: Path, version: str) -> Path | None:
    """The zip that passed for this very commit: what the director said yes to is what goes out."""
    bundle = patch.find_bundle(version, [root])
    if not bundle or not note_of(bundle).exists():
        return None
    note = json.loads(note_of(bundle).read_text(encoding="utf-8"))
    return bundle if note == {"commit": run(["git", "rev-parse", "HEAD"], root), "sha256": sha(bundle)} else None


def put_online(gk: release.Gk, main_root: Path, repo: str, version: str, rough_ok: str | None = None) -> int:
    found, title = releases(repo), kit.title(gk.root)
    if version in online(found):
        raise SystemExit(f"{version} is online already. A new build is a new version, or first: gk unpublish {version}")
    bundle = kept_build(gk.root, version)
    if bundle:
        print(f"the build that was checked before, of this same commit: {bundle}")
        if not release.may_be_rough(rough.show(gk, gk.shared), rough_ok):  # what was said for it then may have been: only for ourselves
            return 1
    else:
        if release.main(version, gk, rough_ok):
            return 1
        bundle = patch.find_bundle(version, [gk.root])
        assert bundle
        note_of(bundle).write_text(json.dumps({"commit": run(["git", "rev-parse", "HEAD"], gk.root), "sha256": sha(bundle)}), encoding="utf-8")
    out = make_site(gk, main_root, repo, online(found) | {version: bundle.stat().st_size})
    if not yes_on_main(gk.root, version):
        commit = run(["git", "rev-parse", "HEAD"], gk.root)[:7]
        print(f"ready, waits for the director: {version} at {commit}. Nothing was sent.\n  build: {bundle}\n  page: {out / 'index.html'}\n"
              f"Only after their yes, on a task branch: gk publish {version} --commit {commit} --yes \"<their words>\"")
        return 0
    remote, work = f"https://github.com/{repo}.git", gk.root / ".gk/public"
    if not json.loads(run(["gh", "api", f"repos/{repo}/branches"])):  # GitHub makes no release in an empty repo
        push_site(make_site(gk, main_root, repo, online(found)), remote, work, "Website", *commits_as(gk.root))
    out = make_site(gk, main_root, repo, online(found) | {version: bundle.stat().st_size})
    try:
        if version in found:
            run(["gh", "release", "upload", version, str(bundle), "-R", repo, "--clobber"])
        else:
            run(["gh", "release", "create", version, str(bundle), "-R", repo, "--draft", "--prerelease", "--title", f"{title} {version}, early test build",
                 "--notes", f"What changed: {patch.pages_url(repo)}patches/{version}.html"])
        run(["gh", "release", "edit", version, "-R", repo, "--draft=false"])
        push_site(out, remote, work, f"{title} {version}", *commits_as(gk.root))
        bad = stranger_trouble(gk, out, repo, version, bundle)
    except (Exception, SystemExit, KeyboardInterrupt) as e:
        bad = [f"{type(e).__name__}: {e}"]
    if bad:
        release.fail(f"{version} is not right online; taking it back", bad)
        roll_back(gk, main_root, repo, version)
        return 1
    print(f"online: {version}  {patch.pages_url(repo)}  (downloaded from there and played)")
    return 0


def main(argv: list[str], gk: release.Gk, main_root: Path) -> int:
    p = argparse.ArgumentParser(prog="gk", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("publish", help="build and check a version; online only with the director's yes")
    s.add_argument("version", help="like 0.2.0")
    s.add_argument("--yes", metavar="WORDS", help="write down the director's yes, in their own words; only the session they said it to does this")
    s.add_argument("--commit", help="with --yes: the commit they said it about")
    s.add_argument("--rough-ok", metavar="WHY", help="as gk release: build although something in it is still rough")
    s.add_argument("--dry", action="store_true", help="say what is in the way and list what would go out; sends nothing")
    s = sub.add_parser("unpublish", help="take a version back")
    s.add_argument("version")
    a = p.parse_args(argv)
    if not patch.VERSION.fullmatch(a.version):
        raise SystemExit(f"{a.version}: a version looks like 0.1.0")
    repo = patch.about_of(gk.root)["repo"]
    if not repo or not all(commits_as(gk.root)):
        raise SystemExit("The public page is off. site/site.json: `repo` (a public GitHub repo with nothing of this one) and `commits_as` (the name and mail its commits "
                         "show; GitHub gives everybody a noreply address). How: docs/workflow.md, 'The public page'")

    if a.cmd == "unpublish":
        if a.version not in online(releases(repo)):
            raise SystemExit(f"{a.version} is not online")
        run(["git", "fetch", "-q", "origin", "main"], gk.root)
        if run(["git", "status", "--porcelain", "--", "site"], gk.root) or run(["git", "diff", "--name-only", "origin/main", "--", "site"], gk.root):
            raise SystemExit("site/ here is not the one of main: git checkout --detach origin/main")
        return take_back(gk, main_root, repo, a.version)
    if a.yes is not None or a.commit:
        if a.yes is None or not a.commit:
            raise SystemExit("--yes and --commit go together")
        return write_yes(gk.root, a.version, a.commit, a.yes)
    bad = not_ready(gk.root, a.version)
    if a.dry:
        for line in bad:
            print(f"in the way: {line}")
        bundle = patch.find_bundle(a.version, [gk.root, main_root])
        there = subprocess.run(["gh", "api", f"repos/{repo}"], capture_output=True).returncode == 0
        versions = online(releases(repo)) if there else {}
        if not there:
            print(f"in the way: no public repo {repo}")
        try:
            out = make_site(gk, main_root, repo, versions | {a.version: bundle.stat().st_size if bundle else 0})
        except SystemExit as e:
            print(f"in the way: {e}")
            return 1
        for file in sorted(f for f in out.rglob("*") if f.is_file()):
            print(f"{file.stat().st_size:>9}  {file.relative_to(out).as_posix()}")
        print(f"the director's yes for this commit: {'there' if yes_on_main(gk.root, a.version) else 'not yet'}")
        print(f"dry: this and the zip would go to {repo}; nothing was sent")
        return 0
    if bad:
        return release.fail("not published", bad)
    return put_online(gk, main_root, repo, a.version, a.rough_ok)
