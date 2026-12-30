# /// script
# requires-python = ">=3.10"
# ///
"""Keep a checkout on the latest design. The session hooks run it: at the start and before each message.

Prints a line when design files changed on main since this checkout last looked, and by which issue.
Merges main into a clean task folder by itself, and fast-forwards a clean main checkout. Leaves alone
a folder with changes, a merge or rebase in progress, or a merge that conflicts, and says so.
Reads only what the last fetch brought; the next fetch runs detached, so a message never waits for
the network. Standard library only. Never fails: it exits 0 and prints nothing when it has nothing to say.

Run: uv run tools/latest.py [--start]   (--start: fetch first, a few seconds at most)
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAIN = "origin/main"
FETCH_EVERY = 30  # seconds; all checkouts of the repo share one fetch
FETCH_WAIT = 5  # seconds the start hook waits for a fetch
SHOW = 4  # files named before "and N more"
QUIET = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_ASKPASS": "", "SSH_ASKPASS": ""}


def git(path: Path, *args: str) -> tuple[int, str]:
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=path, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20, env=QUIET, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    return r.returncode, r.stdout.strip()


def out(path: Path, *args: str) -> str:
    code, text = git(path, *args)
    return text if code == 0 else ""


def scratch(path: Path) -> Path:
    """The main checkout's .gk/: shared by all task folders, ignored by git."""
    common = out(path, "rev-parse", "--path-format=absolute", "--git-common-dir")
    folder = (Path(common).parent if common else path) / ".gk"
    folder.mkdir(exist_ok=True)
    return folder


def fetch_cmd() -> list[str]:
    return ["git", "fetch", "--quiet", "--no-tags", "origin", "main"]


def fetch(path: Path, wait: bool) -> None:
    """Fetch main, at most every FETCH_EVERY seconds. wait=False: detached, the hook does not wait for it."""
    stamp = scratch(path) / "fetched"
    if stamp.exists() and time.time() - stamp.stat().st_mtime < FETCH_EVERY:
        return
    stamp.touch()
    quiet = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "cwd": path, "env": QUIET}
    try:
        if wait:  # no pipes: a killed fetch must not leave run() waiting on its helpers
            subprocess.run(fetch_cmd(), timeout=FETCH_WAIT, **quiet)
        elif os.name == "nt":
            flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP  # see media_pull
            subprocess.Popen(fetch_cmd(), creationflags=flags, close_fds=True, **quiet)
        else:
            subprocess.Popen(fetch_cmd(), start_new_session=True, close_fds=True, **quiet)
    except (OSError, subprocess.TimeoutExpired):
        pass


def design_changes(path: Path, since: str, to: str) -> str:
    """'#12 (GDD.md, compendium/door.md), #13 (audio.md)' for design files changed in since..to."""
    log = out(path, "log", "--format=%x00%s", "--name-only", f"{since}..{to}", "--", "design/")
    by_issue: dict[str, list[str]] = {}
    for commit in log.split("\x00")[1:]:
        subject, *files = [line for line in commit.splitlines() if line.strip()]
        m = re.search(r"#(\d+)", subject)
        issue = f"#{m.group(1)}" if m else "no issue"
        for f in files:
            name = f.removeprefix("design/")
            if not f.endswith(".jsonl") and name not in by_issue.setdefault(issue, []):
                by_issue[issue].append(name)
    parts = []
    for issue, names in by_issue.items():
        if names:
            more = f" and {len(names) - SHOW} more" if len(names) > SHOW else ""
            parts.append(f"{issue} ({', '.join(names[:SHOW])}{more})")
    if len(parts) > SHOW:
        parts = parts[:SHOW] + [f"{len(parts) - SHOW} more issues"]
    return ", ".join(parts)


def busy(path: Path) -> str:
    """Why this folder must not be merged into now, or ''."""
    gitdir = Path(out(path, "rev-parse", "--path-format=absolute", "--git-dir") or path / ".git")
    for name, why in (("MERGE_HEAD", "a merge is in progress"), ("rebase-merge", "a rebase is in progress"),
                      ("rebase-apply", "a rebase is in progress"), ("CHERRY_PICK_HEAD", "a cherry-pick is in progress"),
                      ("REVERT_HEAD", "a revert is in progress"), ("index.lock", "git is busy here")):
        if (gitdir / name).exists():
            return why
    code, status = git(path, "--no-optional-locks", "status", "--porcelain")
    if code or status:
        return "it has uncommitted changes"
    return ""


def local_lines(path: Path, main: str) -> str:
    """A filtered file (game/project.godot) that main changes and that holds local lines git does not see."""
    for f in out(path, "diff", "--name-only", "--no-renames", f"HEAD...{main}").splitlines():
        if out(path, "check-attr", "filter", "--", f).endswith(": unspecified") or not (path / f).is_file():
            continue
        code, blob = git(path, "cat-file", "blob", f"HEAD:{f}")
        mine = (path / f).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").strip()
        if code or blob != mine:
            return f"{f} holds local lines that a merge could drop"
    return ""


def media_pull(path: Path) -> None:
    """What the post-merge hook would do, detached: GDD media may take a while to come."""
    script = path / "tools" / "githooks" / "media_sync.py"
    if not script.exists():
        return
    # Not DETACHED_PROCESS: without a console of its own, each uv and git it starts would open a window.
    flags = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    try:
        subprocess.Popen([sys.executable, str(script), "pull"], cwd=path, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **flags)
    except OSError:
        pass


def catch_up(path: Path, head: str, main: str) -> tuple[str, bool]:
    """Merge main into this folder when that is safe. Returns (what the session is told, whether it merged)."""
    if out(path, "merge-base", "HEAD", main) == main:
        return "", False
    n = out(path, "rev-list", "--count", f"HEAD..{main}")
    behind = f"{n} commit{'' if n == '1' else 's'}"
    branch = out(path, "symbolic-ref", "--short", "-q", "HEAD")
    why = busy(path)
    on_main = branch == "main"
    if not why and not on_main and not branch.startswith("task/"):
        why = "this is not a task folder (task/<n>-<slug>)" if branch else "HEAD is detached"
    if not why:
        why = local_lines(path, main)
    if on_main and not why and out(path, "merge-base", "HEAD", main) != head:
        why = "main here has commits that origin/main does not"
    if not why and not on_main:
        code, tree = git(path, "merge-tree", "--write-tree", "--name-only", "--no-messages", "HEAD", main)
        if code:
            files = tree.splitlines()[1:]
            more = f" and {len(files) - SHOW} more" if len(files) > SHOW else ""
            why = f"merging it conflicts in {', '.join(files[:SHOW])}{more}" if files else "it would not merge cleanly"
    if why:
        return f"main is {behind} ahead; not merged because {why}. Merge `{MAIN}` yourself when you can.", False
    # Hooks off: the post-merge media pull runs detached instead, so the message does not wait for it.
    hookless = ["-c", f"core.hooksPath={scratch(path) / 'no-hooks'}"]
    how = ["merge", "--ff-only", main] if on_main else ["merge", "--no-edit", "--quiet", main]
    code, _ = git(path, *hookless, *how)
    if code:  # merge-tree said it merges; if it still failed, put the folder back as it was
        if out(path, "rev-parse", "-q", "--verify", "MERGE_HEAD"):
            git(path, "merge", "--abort")
        return f"main is {behind} ahead; merging it failed, nothing changed. Merge `{MAIN}` yourself.", False
    media_pull(path)
    return f"Merged main into this folder ({behind}): files may have changed under you, read before you edit.", True


def look(path: Path) -> str:
    """What this checkout is told now. Remembers what it saw in its own .gk/."""
    main = out(path, "rev-parse", "-q", "--verify", f"{MAIN}^{{commit}}")
    head = out(path, "rev-parse", "-q", "--verify", "HEAD")
    if not main or not head:
        return ""
    seen_file = path / ".gk" / "latest-seen"
    seen = seen_file.read_text(encoding="utf-8").strip() if seen_file.exists() else ""
    if not seen or out(path, "merge-base", seen, main) != seen:
        seen = out(path, "merge-base", head, main)
    lines = []
    design = design_changes(path, seen, main) if seen and seen != main else ""
    if design:
        lines.append(f"Design changed on main since you last looked: {design}.")
    news = bool(seen) and seen != main
    told, merged = catch_up(path, head, main)
    if told and (merged or news):  # a folder left alone is told once per move of main, not every message
        lines.append(told)
    seen_file.parent.mkdir(exist_ok=True)
    seen_file.write_text(main, encoding="utf-8")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    try:
        path = Path(out(ROOT, "rev-parse", "--show-toplevel") or ROOT)
        if "--start" in argv:
            fetch(path, wait=True)
        text = look(path)
        if "--start" not in argv:
            fetch(path, wait=False)
        if text:
            print(text)
    except Exception:  # a hook must never fail a prompt
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
