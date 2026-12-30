"""Did somebody other than its maker look at it? `gk land` asks this before it merges.

- Work one sees or hears: `shown()` says what counts. Deleting, moving and renaming do not, nor do `.import` files.
- Above T0 it needs `VERDICT: PASS` of `/review-gate` in a comment on the ticket, later than the last commit that changed such a thing.
  The newest verdict counts: a FAIL after a PASS refuses.
- Instead of it only the director's own verdict, written down by the tools: `gk ref set ... accepted --director --reason "#<ticket>: <words>"`
  in this pull request, or a comment of a playtest with `--cause good --from <ticket>`. Never a sentence in the pull request: that is how the gate was skipped.

- A model above T0 comes from concept art: its CREDITS.md row names a reference, and
  what that was made from begins with a drawn picture, not with a render of our own model.

- A ticket labelled `area:animation` above T0 names the moving picture it was made from in its pull request: real footage or a generated clip,
  not a capture of our own animation.

Not seen from here: a change to a number or a line of code that uses nothing new to show itself, and the layout of a level.
Standard library only.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from collections import Counter
from collections.abc import Callable, Iterable
from pathlib import Path

import kit
import trace_refs

Git = Callable[..., str]  # git(*args) -> what it prints

KIT = kit.load(Path(__file__).resolve().parent.parent)
SHOWN = tuple(KIT["shown"])  # folders and files whose change one sees or hears
SHADERS = (".gdshader", ".gdshaderinc", ".glsl")
NOTHING = (".import", ".uid", ".md", ".txt", ".gitkeep")
TEXT = (".tscn", ".tres", ".json", ".svg", ".gd", *SHADERS)  # judged by their lines, everything else as a whole
SOUND = tuple(KIT["sound"])
TABLES = tuple(KIT["tables"])  # rows that answer an event with an effect or a sound
EVENTS = KIT["events"]  # the script with the names of the events: `const JUMPED: StringName = &"jumped"`
# Code that shows something: draws, builds a surface or a mesh, takes an asset, or fires an event the tables answer with an effect or sound.
MAKES = re.compile(r"\bdraw_\w+\(|\w*(?:Material3D|ShaderMaterial|StyleBox\w*|Mesh|Particles\w*)\.new\(|res://assets/")
EMITS = re.compile(r"emit_event\(\s*GameEvents\.(\w+)")
VERDICT = re.compile(r"^[\s>*`]*VERDICT:[\s*]*(PASS|FAIL)[\s*`.]*$", re.MULTILINE)  # not the `PASS|FAIL` of the prompt
TICKETS = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?):?\s+(#\d+(?:(?:\s*,\s*|\s+and\s+)#\d+)*)", re.IGNORECASE)


def when(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


# ----------------------------------------------------------------- what changed

def table_events(root: Path) -> set[str]:
    """The constants of GameEvents that a row of the vfx or audio tables answers."""
    named = {name for folder in TABLES for file in sorted((root / folder).glob("*.tres"))
             for name in re.findall(r'^event = &"(\w+)"', file.read_text(encoding="utf-8"), re.MULTILINE)}
    script = root / EVENTS
    text = script.read_text(encoding="utf-8") if script.is_file() else ""
    return {const for const, name in re.findall(r'^const (\w+)\s*(?::\s*StringName\s*|:)?=\s*&"(\w+)"', text, re.MULTILINE) if name in named}


def is_shown(path: str) -> bool:
    return not path.endswith(NOTHING) and path.startswith("game/") and (path.startswith(SHOWN) or path.endswith(SHADERS))


def is_code(path: str) -> bool:
    return path.endswith(".gd") and path.startswith("game/scripts/") and not path.startswith("game/scripts/debug/")


def lines_of(patch: str) -> dict[str, tuple[list[str], list[str]]]:
    """New path -> (lines added, lines removed), from `git diff -U0`."""
    out: dict[str, tuple[list[str], list[str]]] = {}
    old = path = ""
    inside = False
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            inside, old, path = False, "", ""
        elif line.startswith("@@"):
            inside = True
        elif not inside and line.startswith("--- "):
            old = line[4:].removeprefix("a/").rstrip("\t")
        elif not inside and line.startswith("+++ "):
            path = line[4:].removeprefix("b/").rstrip("\t")
            path = old if path == "/dev/null" else path
            out[path] = ([], [])
        elif inside and line[:1] in ("+", "-"):
            out[path][line[0] == "-"].append(line[1:])
    return out


def shown(git: Git, events: set[str], *what: str) -> list[str]:
    """The files in this change (`git diff` arguments) that add or change something one sees or hears."""
    status = git("diff", "--name-status", "-z", "-M", *what).split("\0")
    whole: list[str] = []
    text: list[str] = []
    moved: dict[str, str] = {}
    at = 0
    while at < len(status) and status[at]:
        kind = status[at]
        both = kind[0] in "RC"
        path = status[at + (2 if both else 1)]
        if both:
            moved[status[at + 1].removeprefix("game/")] = path.removeprefix("game/")
        at += 3 if both else 2
        if kind[0] == "D":
            continue
        if path.endswith(TEXT):
            text.append(path)
        elif kind != "R100" and is_shown(path):
            whole.append(path)
    if not any(is_shown(p) or is_code(p) for p in text):
        return whole
    changed = lines_of(git("diff", "-U0", "-M", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", *what))

    def plain(line: str, renamed: bool = False) -> str:
        line = re.sub(r' (?:uid="[^"]*"|load_steps=\d+)', "", line).strip()
        for old, new in moved.items() if renamed else ():
            line = line.replace(f"res://{old}", f"res://{new}")
        return line

    gone_code = Counter(plain(line, True) for path, (_, gone) in changed.items() if is_code(path) for line in gone)
    for path in text:
        added, removed = changed.get(path, ([], []))
        if is_shown(path):
            # Lines that only moved, or that name a file that moved, change nothing. A row taken out of a table deletes; a property
            # taken out of a scene or material puts it back to its default, and that shows.
            new = Counter(filter(None, map(plain, added)))
            old = Counter(line for line in (plain(line, True) for line in removed) if line and not line.startswith("[ext_resource"))
            if new - old or (old - new and not path.startswith(TABLES)):
                whole.append(path)
        elif is_code(path):
            new = []
            for line in map(plain, added):  # code that moves to another script shows nothing new
                if gone_code[line] > 0:
                    gone_code[line] -= 1
                elif not line.startswith("#"):
                    new.append(line)
            if any(MAKES.search(line) or any(e in events for e in EMITS.findall(line)) for line in new):
                whole.append(path)
    return sorted(whole)


def last_change(git: Git, events: set[str], base: str, head: str) -> dt.datetime | None:
    """When the newest commit of the branch itself that changed something shown was made. What a merge brought from main was judged there."""
    for row in git("log", "--no-merges", "--format=%H %cI", f"{base}..{head}").splitlines():
        commit, at = row.split()
        if shown(git, events, f"{commit}^", commit):
            return when(at)
    return None


# ----------------------------------------------------------------- where a model came from

def is_concept(row: dict) -> bool:
    """A picture an image model or a person drew. A render of our own model is none: judged against it, the work is compared with itself."""
    provider = str(row.get("provider") or "").lower()
    return (row.get("kind") == "image" and provider.startswith("fal")) or (row.get("kind") == "sketch" and provider != "own")


def models_without_concept(git: Git, root: Path, *what: str) -> list[str]:
    """New models, and changed ones whose CREDITS.md row changed too, that no concept art stands behind. What the director accepted counts too."""
    status = git("diff", "--name-status", "--no-renames", "-z", *what, "--", "game/assets/models").split("\0")
    files = [(kind, path) for kind, path in zip(status[::2], status[1::2]) if path.endswith(".glb") and kind[0] in "AM"]
    if not files:
        return []
    patch = git("diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", *what, "--", trace_refs.CREDITS)
    added = [line for new, _ in lines_of(patch).values() for line in new]
    refs = trace_refs.ledgers(root)
    out = []
    for kind, path in files:
        credits = trace_refs.credit_lines(root, path)
        if kind[0] == "M" and not any(row["what"] in line and not row["what"].startswith("clip") for row in credits for line in added):
            continue  # new clips or a repair on a body that was judged before
        ids = [rid for row in credits for rid in trace_refs.named(refs, row["source"])]
        if not any(refs[rid]["state"] != "rejected" and (refs[rid].get("judge") == "director" or any(map(is_concept, trace_refs.chain(refs, rid)))) for rid in ids):
            out.append(path)
    return out


OURS = ("own", "local", "blender", "game", "engine")


def needs_motion(root: Path, tickets: dict[int, dict], body: str) -> int:
    """The first animation ticket above T0 whose pull request names no footage in backticks, or 0."""
    refs = trace_refs.ledgers(root)
    if any(refs[rid].get("kind") in ("video", "motion") and refs[rid]["state"] != "rejected"
           and str(refs[rid].get("provider") or "").lower() not in OURS for rid in trace_refs.named(refs, body)):
        return 0
    return next((n for n in above_t0(tickets) if "area:animation" in tickets[n]["labels"]), 0)


# ----------------------------------------------------------------- who judged it

def tickets_of(branch: str, body: str) -> list[int]:
    own = re.match(r"task/(\d+)-", branch)
    found = [int(own[1])] if own else []
    found += [int(n) for some in TICKETS.findall(body) for n in re.findall(r"\d+", some)]
    return list(dict.fromkeys(found))


def rows(text: str) -> list[dict]:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def played(playtest: str) -> dt.datetime:
    """When it began, from its name (20261229-004131, this computer's time). Not when a session closed the comment: the work can change between."""
    return dt.datetime.strptime(playtest, "%Y%m%d-%H%M%S").astimezone()


def director(git: Git, root: Path, base: str, head: str, numbers: Iterable[int]) -> list[dt.datetime]:
    """When the director liked this work, by what the tools wrote down."""
    about = {str(n) for n in numbers}
    added = lines_of(git("diff", "-U0", "--no-color", "--no-ext-diff", "--src-prefix=a/", "--dst-prefix=b/", f"{base}...{head}", "--", "design/refs"))
    refs = [r for new, _ in added.values() for r in rows("\n".join(new))]
    out = [when(r["decided_at"]) for r in refs if r.get("judge") == "director" and r.get("decided_at") and r["state"] == "accepted"
           and about & set(re.findall(r"#(\d+)", r.get("reason") or ""))]
    log = root / "design/feedback.jsonl"
    out += [played(r["playtest"]) for r in rows(log.read_text(encoding="utf-8") if log.exists() else "")
            if r.get("playtest") and r.get("cause") == "good" and r.get("from") in about]
    return out


def verdicts(comments: list[dict]) -> list[tuple[dt.datetime, bool]]:
    """(when, passed) of each comment with a verdict of the gate. The last one in a comment is its verdict.
    A PASS in an edited comment is none: GitHub does not say what stood there, or when it changed."""
    return [(when(c["createdAt"]), found[-1] == "PASS" and not c.get("includesCreatedEdit")) for c in comments if (found := VERDICT.findall(c["body"]))]


def above_t0(tickets: dict[int, dict]) -> list[int]:
    """A ticket without a tier counts as above."""
    return [n for n, t in tickets.items() if "T0" not in t["labels"]]


def to_judge(tickets: dict[int, dict]) -> dict[int, dict]:
    """The ticket the branch is for (the first), or when that is T0, each other one above it."""
    above = above_t0(tickets)
    return {n: tickets[n] for n in (above[:1] if above and above[0] == next(iter(tickets)) else above)}


def trouble(files: list[str], changed: dt.datetime | None, tickets: dict[int, dict], own: list[dt.datetime]) -> str:
    """"" when it may land. `tickets`: number -> {"labels": [name], "comments": [{"createdAt", "body"}]}."""
    if not files:
        return ""
    some = ", ".join(files[:3]) + (f" and {len(files) - 3} more" if len(files) > 3 else "")
    if not tickets:
        return f"it changes what one sees or hears ({some}) and names no ticket: Refs #<n> in the pull request"
    if not above_t0(tickets):
        return ""
    for n, ticket in to_judge(tickets).items():
        judged = sorted([(at, True) for at in own] + verdicts(ticket["comments"]))
        if not judged:
            return f"nobody but its maker looked at it: {some}. /review-gate, and its block with `VERDICT: PASS` as a comment on #{n}"
        if not judged[-1][1]:
            return f"the last verdict on #{n} is a FAIL, or a PASS in a comment that was edited: write a new comment for a new round"
        if changed and judged[-1][0] < changed:
            return f"it changed after the last verdict on #{n} ({some}). Commit, then one more round of /review-gate"
    return ""
