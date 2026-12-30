"""gk feedback: everything the director said about the game, with what went wrong, so a retrospective can count it.

    gk feedback                        what goes wrong most often since the last retrospective, and whether one is due
    gk feedback list [--cause <c>] [--all]     the lines behind the numbers
    gk feedback add "<words>" --about <thing> --kind <k> --cause <c> --caught <where> --note "<why>" (--guide|--issue|--answer)
                                       what was said outside a playtest: in a chat, or as a veto
    gk feedback retro --cause <c> --changed "<what is different now>" [--issue <n>]     a retrospective is done

One line each in design/feedback.jsonl (in git). `gk playtest close` writes the comments of a playtest there.
Only words: recordings and the voice stay in .gk/playtest/.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from collections import Counter
from pathlib import Path

KINDS = ("sound", "music", "look", "motion", "feel", "fun", "design", "ui", "bug", "tools")
CAUSES = {
    "good": "nothing: the director likes it",
    "idea": "nothing: a new wish",
    "vision": "the vision was not clear yet, or it changed",
    "not-asked": "it was the director's to decide, and nobody asked",
    "not-written": "the director had said it before, but it was not where the next session reads",
    "not-followed": "it was written, and the session did not follow it",
    "not-checked": "nobody looked at or listened to this in the real game",
    "misjudged": "it was checked and called good enough",
    "bug": "it does not do what the design says",
    "tuning": "only playing it could show it",
}
NOT_WRONG = ("good", "idea")
CAUGHT = ("grill", "reference", "tickets", "implement", "tests", "review-gate", "done", "play")
MADE = ("look", "motion", "sound", "music")  # made from something: gk trace
STEPS = {
    "direction": "the style guide or look checklist asked for the wrong thing, or not for this",
    "reference": "the first picture or recording was the wrong one",
    "derived": "an edit, model sheet or take lost what was good in its parent",
    "build": "the reference is right; the mesh, paint, rig, animation or mix is not like it",
    "game": "the asset is right; size, light, timing, loudness or place in the game is not",
}
DUE = 15  # problems since the last retrospective


def log_of(root: Path) -> Path:
    return root / "design" / "feedback.jsonl"


def rows(root: Path) -> list[dict]:
    path = log_of(root)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def append(root: Path, row: dict) -> None:
    with open(log_of(root), "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), **row}, ensure_ascii=False) + "\n")


def split(all_rows: list[dict]) -> tuple[list[dict], list[dict], dict | None]:
    """Feedback since the last retrospective, feedback before it, and that retrospective. By time: a merge can mix the lines."""
    said = [r for r in all_rows if "retro" not in r]
    retros = sorted((r for r in all_rows if "retro" in r), key=lambda r: dt.datetime.fromisoformat(r["at"]))
    if not retros:
        return said, [], None
    since = dt.datetime.fromisoformat(retros[-1]["at"])
    return ([r for r in said if dt.datetime.fromisoformat(r["at"]) > since],
            [r for r in said if dt.datetime.fromisoformat(r["at"]) <= since], retros[-1])


def problems(some: list[dict]) -> list[dict]:
    return [r for r in some if r["cause"] not in NOT_WRONG]


def share(some: list[dict], cause: str) -> str:
    wrong = problems(some)
    n = sum(1 for r in wrong if r["cause"] == cause)
    return f"{n} of {len(wrong)}" + (f" ({round(100 * n / len(wrong))}%)" if wrong else "")


def due(root: Path) -> str:
    """One line when a retrospective is due, else empty."""
    n = len(problems(split(rows(root))[0]))
    return f"{n} problems in the feedback since the last retrospective: run /retro" if n >= DUE else ""


def report(root: Path) -> str:
    new, old, last = split(rows(root))
    wrong = problems(new)
    out = [f"{len(new)} comments since {'the last retrospective, ' + last['at'][:10] if last else 'the start'}: {len(wrong)} problems, "
           f"{sum(1 for r in new if r['cause'] == 'good')} good, {sum(1 for r in new if r['cause'] == 'idea')} ideas"]
    if last:
        out.append(f'last time: {last["retro"]} was {share(old, last["retro"])} of all before it, now {share(new, last["retro"])}. Changed then: {last["changed"]}')
    for title, key in (("WHAT WENT WRONG", "cause"), ("ABOUT", "kind"), ("WENT WRONG IN (what was made from something)", "step"), ("SHOULD HAVE BEEN CAUGHT AT", "caught"), ("THING", "about")):
        found = Counter(r[key] for r in wrong if r.get(key)).most_common(6)
        if found:
            out += [title] + [f"  {n:3}  {name}" + (f": {CAUSES[name]}" if key == "cause" else f": {STEPS[name]}" if key == "step" else "") for name, n in found]
    out.append(due(root) or f"next retrospective after {DUE} problems ({DUE - len(wrong)} to go)")
    return "\n".join(out)


def arguments(s: argparse.ArgumentParser) -> None:
    """What is written down about a comment, the same for a playtest and for something said elsewhere."""
    s.add_argument("--about", required=True, help="the thing in the game: a compendium slug (hero, door, music) or a short name")
    s.add_argument("--kind", required=True, choices=KINDS)
    s.add_argument("--cause", required=True, choices=list(CAUSES), help="; ".join(f"{k}: {v}" for k, v in CAUSES.items()))
    s.add_argument("--caught", choices=CAUGHT, help="the step that should have caught it before the director did (play: none could)")
    s.add_argument("--note", help="one line: why it went wrong")
    s.add_argument("--from", dest="made_by", help="the issue or pull request that made it, when known")
    s.add_argument("--step", choices=list(STEPS), help="look, motion, sound, music: the first link that was wrong. " + "; ".join(f"{k}: {v}" for k, v in STEPS.items()))
    s.add_argument("--source", help="that link: a reference id, a guide or an asset file")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--guide", help="the file the verdict went into")
    g.add_argument("--issue", help="the issue it became")
    g.add_argument("--answer", help="all it needed was this answer")


def described(a: argparse.Namespace, root: Path) -> dict:
    """The fields of `arguments`, checked."""
    if a.cause not in NOT_WRONG and not (a.caught and a.note):
        sys.exit(f"--cause {a.cause} is something that went wrong: --caught <step> and --note \"<why>\" are what a retrospective reads")
    if a.cause not in NOT_WRONG and a.kind in MADE and not (a.step and a.source):
        sys.exit(f"--kind {a.kind} was made from something: gk trace <file>, then --step <first wrong link> and --source <its id or file>")
    if a.guide:
        if not (root / a.guide).is_file():
            sys.exit(f"no file {a.guide}: write the verdict in its guide first")
        kind, ref = "guide", Path(a.guide).as_posix()
    elif a.issue:
        kind, ref = "issue", a.issue.lstrip("#")
        if not ref.isdigit():
            sys.exit("--issue takes an issue number")
    else:
        kind, ref = "answer", a.answer
    row = {"about": a.about, "kind": a.kind, "cause": a.cause, "caught": a.caught, "note": a.note, "step": a.step, "source": a.source,
           "from": (a.made_by or "").lstrip("#"), "became": kind, "ref": ref}
    return {k: v for k, v in row.items() if v}


def main(argv: list[str], root: Path) -> int:
    p = argparse.ArgumentParser(prog="gk feedback", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("list")
    s.add_argument("--cause", choices=list(CAUSES))
    s.add_argument("--all", action="store_true", help="also from before the last retrospective")
    s = sub.add_parser("add")
    s.add_argument("words", help="the director's own words")
    arguments(s)
    s = sub.add_parser("retro")
    s.add_argument("--cause", required=True, choices=[c for c in CAUSES if c not in NOT_WRONG], help="the one this retrospective went after")
    s.add_argument("--changed", required=True, help="the rule, gate or tool that is different now")
    s.add_argument("--issue")
    a = p.parse_args(argv)
    if a.cmd == "add":
        append(root, {"words": [a.words], **described(a, root)})
        print(f"written to {log_of(root)}: commit it with your work")
    elif a.cmd == "retro":
        append(root, {"retro": a.cause, "changed": a.changed, **({"issue": a.issue.lstrip("#")} if a.issue else {})})
        print("written: the next `gk feedback` says whether it helped")
    elif a.cmd == "list":
        for r in (split(rows(root))[0] if not a.all else [r for r in rows(root) if "retro" not in r]):
            if not a.cause or r["cause"] == a.cause:
                print(f'{r["at"][:10]}  {r["cause"]:12} {r["kind"]:7} {r["about"]}: "{" / ".join(r["words"])}"'
                      f'{"  why: " + r["note"] if r.get("note") else ""}{"  wrong in: " + r["step"] + " " + r["source"] if r.get("step") else ""}  caught: {r.get("caught", "-")}  -> {r["became"]} {r["ref"]}'
                      f'{"  from #" + r["from"] if r.get("from") else ""}')
    else:
        print(report(root))
    return 0
