"""Which Claude sessions work on this game, on what, and where they collide.

Used by `gk who`, `gk build`, `gk coordinator` and the session start hook. Standard library only,
and silent without herdr: CI and people without it run the same code.

Every call of herdr (https://herdr.dev) is in this file, in the block "herdr" below. Another program can take its place if it can do the same:
list the running sessions with their folder and state, open a tab in a folder, start Claude there, give it a prompt, say when it
stops, show what it wrote, and close it. It does not carry messages between sessions: that is Claude Code's own SendMessage.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

COORDINATOR = "coordinator"
DEFAULT_BUILDERS = 3  # BUILDERS in .env overrides it
EFFORTS = ("low", "medium", "high", "xhigh", "max")  # how long a builder thinks; which ticket gets what: the coordinator skill
DEFAULT_EFFORT = "medium"
# Both sides' lines survive a merge (.gitattributes), so two sessions may write them.
SAFE = re.compile(r"^design/(media\.jsonl|(refs|devlog)/[^/]+\.jsonl)$")


@dataclass
class Tree:
    path: Path
    branch: str
    pane: str = ""  # the session that made it, when that one sits in another folder
    files: set[str] = field(default_factory=set)

    @property
    def issue(self) -> str:
        m = re.match(r"task/(\d+)-", self.branch) or re.match(r"(\d+)-", self.path.name)
        return m.group(1) if m else ""

    @property
    def label(self) -> str:
        return f"#{self.path.name}" if self.issue else self.path.name


@dataclass
class Session:
    name: str  # herdr name, for `herdr agent`
    title: str  # session title, for SendMessage
    state: str
    cwd: Path
    pane: str

    @property
    def label(self) -> str:
        return self.name or self.title or self.pane


def run(cmd: list[str], cwd: Path | None = None) -> str | None:
    """Output, or None when the program is missing, fails or hangs."""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def git(path: Path, *args: str) -> list[str]:
    # No optional locks: another session may be working in this folder right now.
    return (run(["git", "--no-optional-locks", "-c", "core.quotepath=off", *args], path) or "").splitlines()


def changed(path: Path) -> set[str]:
    """Files this checkout changed that main does not have yet."""
    base = "".join(git(path, "merge-base", "HEAD", "origin/main"))
    if not base:
        return set()
    mine = set(git(path, "diff", "--name-only", base))
    landed = mine - set(git(path, "diff", "--name-only", "origin/main"))
    return (mine - landed) | set(git(path, "ls-files", "--others", "--exclude-standard"))


def trees(root: Path) -> list[Tree]:
    found: list[Tree] = []
    for block in "\n".join(git(root, "worktree", "list", "--porcelain")).split("\n\n"):
        row = dict(line.partition(" ")[::2] for line in block.splitlines())
        path = Path(row.get("worktree", ""))
        if not row or "prunable" in row or not path.is_dir():
            continue
        note = path / ".gk" / "session"
        found.append(Tree(path, row.get("branch", "").removeprefix("refs/heads/"),
                          note.read_text(encoding="utf-8").strip() if note.exists() else "", changed(path)))
    return found


def parse_agents(text: str) -> list[Session]:
    try:
        rows = json.loads(text)["result"]["agents"]
    except (ValueError, KeyError, TypeError):
        return []
    return [Session(r.get("name", ""), r.get("terminal_title_stripped", ""), r.get("agent_status", "unknown"),
                    Path(r.get("cwd", "")), r.get("pane_id", "")) for r in rows]


# ----------------------------------------------------------------- herdr

def has_program() -> bool:
    return bool(shutil.which("herdr"))


def here() -> tuple[str, str]:
    """(this session's own pane, the workspace it is in); empty outside herdr."""
    return os.environ.get("HERDR_PANE_ID", ""), os.environ.get("HERDR_WORKSPACE_ID", "")


def start(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def sessions() -> list[Session]:
    return parse_agents(run(["herdr", "agent", "list"]) or "") if has_program() else []


def open_tab(folder: Path, label: str) -> str:
    """The pane of a new tab in that folder. Raises RuntimeError."""
    made = run(["herdr", "tab", "create", "--workspace", here()[1], "--cwd", str(folder), "--label", label, "--no-focus"])
    if not made:
        raise RuntimeError("herdr could not open a tab")
    return json.loads(made)["result"]["root_pane"]["pane_id"]


def start_claude(name: str, pane: str, effort: str, model: str) -> None:
    # The name goes on the session as well, so SendMessage and herdr use the same one.
    r = start(["herdr", "agent", "start", name, "--kind", "claude", "--pane", pane, "--timeout", "90000",
               "--", "--name", name, "--effort", effort, *(["--model", model] if model else [])])
    if r.returncode:
        raise RuntimeError(f"tab {pane} is open, but Claude is not ready: {(r.stderr or r.stdout).strip()}")


def give(name: str, prompt: str) -> None:
    r = start(["herdr", "agent", "prompt", name, prompt])
    if r.returncode:
        raise RuntimeError(f"{name} runs, but did not get its task: {(r.stderr or r.stdout).strip()}")


def close(pane: str) -> None:
    if run(["herdr", "pane", "close", pane]) is None:
        raise RuntimeError(f"herdr could not close pane {pane}")


def rename(pane: str, name: str) -> None:
    r = start(["herdr", "agent", "rename", pane, name])
    if r.returncode:
        raise RuntimeError(f"herdr could not name this session {name}: {(r.stderr or r.stdout).strip()}")


def wait(name: str) -> str:
    """Returns when that session stops working."""
    r = start(["herdr", "agent", "wait", name])
    try:
        return f'{name} is {json.loads(r.stdout)["result"]["agent"]["agent_status"]}'
    except (ValueError, KeyError, TypeError):
        return (r.stdout or r.stderr).strip()


def read(name: str, lines: int = 60) -> str:
    """The last lines of its terminal."""
    r = start(["herdr", "agent", "read", name, "--source", "recent-unwrapped", "--lines", str(lines)])
    return (r.stdout or r.stderr).strip()


# ----------------------------------------------------------------- who works on what


def inside(path: Path, folder: Path) -> bool:
    a, b = (Path(os.path.normcase(os.path.abspath(p))) for p in (path, folder))
    return a == b or b in a.parents


def ours(all_sessions: list[Session], all_trees: list[Tree]) -> list[Session]:
    """Sessions of this game: herdr also lists those of other projects."""
    return [s for s in all_sessions if any(inside(s.cwd, t.path) for t in all_trees)]


def trees_of(s: Session, all_trees: list[Tree]) -> list[Tree]:
    """The task folders a session works in: it sits there, or it made them."""
    return [t for t in all_trees[1:] if inside(s.cwd, t.path) or (t.pane and t.pane == s.pane)]


def clashes(all_trees: list[Tree]) -> dict[tuple[str, ...], list[str]]:
    """Files that two checkouts both change, by the checkouts that do."""
    by_file: dict[str, list[str]] = {}
    for t in all_trees:
        for f in t.files:
            if not SAFE.match(f):
                by_file.setdefault(f, []).append(t.label)
    found: dict[tuple[str, ...], list[str]] = {}
    for f, who in sorted(by_file.items()):
        if len(who) > 1:
            found.setdefault(tuple(who), []).append(f)
    return found


def report(here: list[Session], all_trees: list[Tree], me: str = "") -> str:
    out: list[str] = ["Sessions on this game:"]
    taken: set[Path] = set()
    for s in sorted(here, key=lambda s: (s.name != COORDINATOR, s.label)):
        work = trees_of(s, all_trees)
        taken |= {t.path for t in work}
        what = ", ".join(f"{t.label} ({len(t.files)} files)" for t in work) or "no task folder"
        out.append(f"  {s.label}{' (you)' if s.pane == me else ''}: {s.state}, {what}. SendMessage to \"{s.title}\"")
    if not any(s.name == COORDINATOR for s in here):
        out.append("  No coordinator runs: write what others must know in the issue.")
    idle = [t for t in all_trees[1:] if t.path not in taken]
    if idle:
        out.append("Task folders without a known session: " + ", ".join(f"{t.label} ({len(t.files)} files)" for t in idle))
    for who, files in clashes(all_trees).items():
        more = f" and {len(files) - 5} more" if len(files) > 5 else ""
        out.append(f"Both change ({' + '.join(who)}): {', '.join(files[:5])}{more}")
    return "\n".join(out)


def who(root: Path) -> str:
    """Empty when herdr is not there or no session of this game runs in it."""
    all_sessions = sessions()
    if not all_sessions:
        return ""
    all_trees = trees(root)
    mine = ours(all_sessions, all_trees)
    return report(mine, all_trees, here()[0]) if mine else ""


def note_session(tree: Path) -> None:
    """Remember which session made a task folder: it often stays in the main checkout."""
    pane = here()[0]
    if pane:
        (tree / ".gk").mkdir(exist_ok=True)
        (tree / ".gk" / "session").write_text(pane, encoding="utf-8")


def builder_limit(env: dict[str, str]) -> int:
    """How many builders may run at once on this computer: BUILDERS in .env."""
    text = env.get("BUILDERS", "").strip()
    if not text:
        return DEFAULT_BUILDERS
    if not text.isdecimal() or int(text) < 1:
        raise RuntimeError(f"BUILDERS in .env must be a whole number from 1, not {text!r}")
    return int(text)


def builders(root: Path) -> list[str]:
    return [s.name for s in ours(sessions(), trees(root)) if re.fullmatch(r"t\d+", s.name)]


def not_taken(root: Path, name: str) -> None:
    """Raises RuntimeError when another game on this computer has a session of that name: herdr and SendMessage know one of each."""
    here_too = {s.pane for s in ours(sessions(), trees(root))}
    other = next((s for s in sessions() if s.name == name and s.pane not in here_too), None)
    if other:
        raise RuntimeError(f"another game has a session called {name} ({other.cwd}), and there can be one of that name on a computer: finish there first")


def build(root: Path, issue: str, prompt: str, limit: int = DEFAULT_BUILDERS, effort: str = DEFAULT_EFFORT, model: str = "") -> str:
    """Start a session in the task folder of an issue. Returns what happened; raises RuntimeError."""
    all_trees = trees(root)
    tree = next((t for t in all_trees[1:] if t.issue == issue), None)
    if not tree:
        raise RuntimeError(f"no task folder for #{issue}: run `gk worktree add {issue} <slug>` first")
    running = ours(sessions(), all_trees)
    name = f"t{issue}"
    if any(s.name == name or inside(s.cwd, tree.path) for s in running):
        raise RuntimeError(f"a session already works in {tree.path.name}: message it instead")
    builders = [s.name for s in running if re.fullmatch(r"t\d+", s.name)]
    if len(builders) >= limit:
        raise RuntimeError(f"{len(builders)} builders run already ({', '.join(builders)}), {limit} allowed (BUILDERS in .env, BUILDERS_AWAY while nobody is at the computer): wait for one to finish")
    if gone := missing():
        raise RuntimeError("\n".join([*gone, f"Without it: open a terminal in {tree.path}, start claude there and type /implement {issue}"]))
    not_taken(root, name)
    pane = open_tab(tree.path, tree.label)
    start_claude(name, pane, effort, model)
    (tree.path / ".gk").mkdir(exist_ok=True)
    (tree.path / ".gk" / "session").write_text(pane, encoding="utf-8")
    give(name, prompt)
    return f"{name} works on {tree.label} at {effort} effort{f" on {model}" if model else ""} (pane {pane}). SendMessage to \"{name}\""


def finish(root: Path, issue: str) -> str:
    """Close the session `build` started, so its folder can go. Raises RuntimeError."""
    s = next((s for s in ours(sessions(), trees(root)) if s.name == f"t{issue}"), None)
    if not s:
        return f"no session t{issue} runs"
    if s.state not in ("idle", "done"):
        raise RuntimeError(f"t{issue} is {s.state}: it has to finish first")
    left = git(s.cwd, "status", "--porcelain")
    if left:
        raise RuntimeError(f"t{issue} left {len(left)} files that are in no commit: ask it about them")
    close(s.pane)
    return f"closed t{issue}"


# ----------------------------------------------------------------- the coordinator

def missing() -> list[str]:
    """What a coordinator needs of this computer and does not find, in plain words, each with how to get it."""
    if not has_program():
        return ["herdr is not installed: the program that opens a session for each ticket and says when it stops. Get it: https://herdr.dev"]
    if not all(here()):
        return ["herdr is installed, but this session does not run in it. Start herdr in the folder of the game, start claude there, and go on in that one."]
    return []


def coordinate(root: Path) -> str:
    """Makes this session the coordinator. Raises RuntimeError with what is missing."""
    if gone := missing():
        raise RuntimeError("\n".join(["NO COORDINATOR HERE YET", *gone, "Until then one session does one ticket at a time: /tickets, /implement <n>. All else works the same."]))
    pane = here()[0]
    other = next((s for s in ours(sessions(), trees(root)) if s.name == COORDINATOR and s.pane != pane), None)
    if other:
        raise RuntimeError(f"a coordinator runs already (pane {other.pane}, {other.state}): talk to that one")
    not_taken(root, COORDINATOR)
    rename(pane, COORDINATOR)
    return "this session is the coordinator. Ask the person to type `/rename coordinator`, so that other sessions can message it by that name"


def knows(root: Path, person: str, now: bool = False) -> bool:
    """Whether this person has been told how we work here. `now`: they have. Kept in .gk of the main checkout, on this computer only."""
    file = root / ".gk" / "knows_the_flow"
    names = file.read_text(encoding="utf-8").splitlines() if file.exists() else []
    if now and person not in names:
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("\n".join([*names, person]) + "\n", encoding="utf-8")
        return True
    return person in names
