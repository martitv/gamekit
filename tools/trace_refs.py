"""gk trace: where a thing in the game came from, to find the step where it went wrong.

    gk trace <asset file>      game/assets/..., res://assets/..., or just the file name
    gk trace <reference id>
    gk trace <entity>          a compendium slug: hero, door, first-boss

The director judges in the game. What is disliked there was made from something: an accepted picture, that one from another,
a recording, a prompt. This prints the chain, first link first, with who judged each and why. Nothing is kept for it:
it reads game/assets/CREDITS.md, the reference ledgers, the compendium, the Look checklists and git.
An asset is tied to its references by their ids in its CREDITS.md line.
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Callable

CREDITS = "game/assets/CREDITS.md"


def ledgers(root: Path) -> dict[str, dict]:
    """Every reference, the last line of an id wins. Key: its id; the same id in two ledgers: ledger/id."""
    out: dict[str, dict] = {}
    for path in sorted((root / "design" / "refs").glob("*.jsonl")):
        found: dict[str, dict] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                found[row["id"]] = dict(row, _ledger=path.stem)
        for rid, row in found.items():
            out[rid if rid not in out else f"{path.stem}/{rid}"] = row
    return out


def chain(refs: dict[str, dict], rid: str) -> list[dict]:
    """The reference and all it was made from, the first one first."""
    out: list[dict] = []
    seen: set[str] = set()
    while rid in refs and rid not in seen:
        seen.add(rid)
        out.append(refs[rid])
        rid = refs[rid].get("parent", "")
    return out[::-1]


def made_from(refs: dict[str, dict], rid: str) -> list[dict]:
    """Everything made from it, however many steps on."""
    out: list[dict] = []
    todo, seen = [rid], {rid}
    while todo:
        now = todo.pop()
        for key, row in refs.items():
            if row.get("parent") == now and key not in seen:
                seen.add(key)
                todo.append(key)
                out.append(row)
    return out


def tidy(path: str) -> str:
    """game/assets/x, assets/x, res://assets/x and Windows slashes are one file."""
    path = path.replace("\\", "/").removeprefix("res://")
    return path[path.index("assets/"):] if "assets/" in path else path


def fits(cell: str, asset: str) -> int:
    """How closely the first cell of a CREDITS.md row names the file: 0 not at all, higher is closer.
    A name without a folder is in the folder of the one before it: `models/boss/calm*`, `angry*`."""
    asset, folder, best = tidy(asset), "", 0
    for pattern in re.findall(r"`([^`]+)`", cell):
        pattern = tidy(pattern)
        if "/" in pattern:
            folder = pattern[:pattern.rindex("/") + 1]
        else:
            pattern = folder + pattern
        if "assets/" not in pattern:
            continue
        if pattern.endswith("/"):  # `models/town/` bus, sedan: the files are named in plain words after it
            if asset.startswith(pattern):
                best = max(best, 1000 if about(cell, Path(asset).stem) else len(pattern))
        elif any(fnmatch.fnmatchcase(asset, p) for p in braces(pattern)):
            best = max(best, 1000 if "*" not in pattern else len(pattern.replace("*", "")))
    return best


def braces(pattern: str) -> list[str]:
    """mud_{a,b}.png is two names."""
    m = re.search(r"\{([^{}]*)\}", pattern)
    return [p for one in m[1].split(",") for p in braces(pattern[:m.start()] + one + pattern[m.end():])] if m else [pattern]


def credit_lines(root: Path, asset: str) -> list[dict]:
    """The CREDITS.md rows that name the file most closely: `boss/angry*` beats `boss/*`."""
    found = []
    path = root / CREDITS
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if line.startswith("|") and len(cells) > 3 and (how := fits(cells[0], asset)):
            found.append((how, {"what": cells[0], "source": cells[1], "issue": cells[-1]}))
    best = max((how for how, _ in found), default=0)
    return [row for how, row in found if how == best]


def named(refs: dict[str, dict], text: str) -> list[str]:
    """Reference ids a text names in backticks; `rat-v2-*` names several."""
    out: list[str] = []
    for word in re.findall(r"`([\w*./-]+)`", text):
        out += [rid for rid in refs if (fnmatch.fnmatch(rid, word) if "*" in word else rid == word)]
    return list(dict.fromkeys(out))


def git_log(root: Path, path: str) -> list[str]:
    r = subprocess.run(["git", "log", "--follow", "--format=%h %as %s", "--", path], cwd=root, capture_output=True, text=True, encoding="utf-8")
    lines = [line for line in r.stdout.splitlines() if line]
    return lines if len(lines) < 6 else [*lines[:4], f"... {len(lines) - 5} more", lines[-1]]  # the newest, and the one that brought it


def about(text: str, name: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text))


def pages(root: Path, asset: str) -> list[str]:
    """Compendium entries an asset can belong to: by a word of its path, else by a page that names the file."""
    all_pages = sorted((root / "design" / "compendium").glob("*.md"))
    words = set(re.split(r"[/_.]", asset))
    return ([p.stem for p in all_pages if p.stem in words]
            or [p.stem for p in all_pages if any(about(p.read_text(encoding="utf-8"), n) for n in (Path(asset).name, Path(asset).stem))])


def checklist(root: Path, entity: str) -> str:
    """The section whose Look checklist this thing is held to."""
    page = root / "design" / "compendium" / f"{entity}.md"
    m = re.search(r"^section:\s*(\S+)", page.read_text(encoding="utf-8"), re.M) if page.exists() else None
    if not m:
        return ""
    for p in (root / "design" / "sections").glob(f"*{m[1]}.md"):
        line = next((n for n, text in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if text.startswith("## Look checklist")), 0)
        return f"{p.relative_to(root).as_posix()}" + (f":{line}" if line else "  (it has no Look checklist)")
    return ""


def link(row: dict, judge: Callable[[dict], str], media: Path, bad_parent: bool = False) -> list[str]:
    by = judge(row)
    out = [f'{row["id"]}  [{row["state"]}{" by " + by if by else ", nobody judged it"}{", " + row["decided_at"][:10] if row.get("decided_at") else ""}]'
           f'  {row.get("kind", "")}, made {row.get("at", "")[:10]}{" with " + row["model"] if row.get("model") else ""}  ({row["_ledger"]})']
    if bad_parent:
        out.append("  ! made from one that was rejected")
    for key in ("caption", "reason", "prompt"):
        if row.get(key):
            text = " ".join(str(row[key]).split())
            out.append(f"  {key}: {text[:400]}{' ...' if len(text) > 400 else ''}")
    if row.get("file") or row.get("url"):
        out.append(f'  look: {row.get("url") or media / row["file"]}')
    return out


def show(root: Path, media: Path, judge: Callable[[dict], str], rids: list[str]) -> list[str]:
    """The chains of some references; what two of them share is printed once."""
    refs, done, out = ledgers(root), set(), []
    for rid in rids:
        steps = chain(refs, rid)
        out.append(f"\nCHAIN to {rid} ({len(steps)} step{'s' * (len(steps) != 1)}, first one first)")
        for i, row in enumerate(steps):
            if row["id"] in done:
                out.append(f"{i + 1}. {row['id']}  (above)")
                continue
            done.add(row["id"])
            lines = link(row, judge, media, i > 0 and steps[i - 1]["state"] == "rejected" and row["state"] != "rejected")
            out += [f"{i + 1}. {lines[0]}"] + ["   " + text for text in lines[1:]]
        if len(steps) == 1 and refs[rid].get("kind") not in ("inspiration", "sketch"):
            out.append("   its ledger line names no parent: its prompt or caption is all there is")
        if kids := [r for r in made_from(refs, rid) if r["state"] in ("accepted", "selected")]:
            out.append(f"   also made from it, and in use: {', '.join(r['id'] for r in kids)}")
    return out


def trace(root: Path, media: Path, judge: Callable[[dict], str], what: str) -> list[str]:
    refs = ledgers(root)
    if what in refs:
        entity = refs[what].get("entity", "")
        return [f"REFERENCE {what}" + (f"  thing: {entity}  checklist: {checklist(root, entity) or 'none'}" if entity else "")] + show(root, media, judge, [what])
    if (root / "design" / "compendium" / f"{what}.md").exists():
        mine = [k for k, r in refs.items() if r.get("entity") == what]
        used = sorted((k for k in mine if refs[k]["state"] == "accepted"), key=lambda k: refs[k].get("decided_at") or refs[k].get("at", ""), reverse=True)
        # an accepted one that another accepted one was made from is in that one's chain already
        ends = [k for k in used if not any(refs[k]["id"] in [r["id"] for r in chain(refs, other)[:-1]] for other in used if other != k)]
        lost = sum(1 for k in mine if refs[k]["state"] == "rejected")
        return [f"THING {what}: design/compendium/{what}.md  checklist: {checklist(root, what) or 'none'}",
                f"{len(used)} accepted, {lost} rejected references (gk ref list <ledger> has the reasons)"] + show(root, media, judge, ends)
    asset = tidy(what)
    files = [root / "game" / asset] if (root / "game" / asset).is_file() else sorted(
        p for p in (root / "game" / "assets").rglob(Path(asset).name) if p.is_file()) if "." in Path(asset).name else []
    if not files:
        sys.exit(f"'{what}' is no asset file, reference id or compendium entry. Files of a sound in a cue table: open the .tres, the id is after ::")
    if len(files) > 1:
        sys.exit("which one? " + ", ".join(p.relative_to(root / "game").as_posix() for p in files))
    asset = files[0].relative_to(root / "game").as_posix()
    out = [f"ASSET game/{asset}"]
    credits = credit_lines(root, asset)
    for c in credits:
        out += [f"  made: {c['source']}", f"  issue: {c['issue']}"]
    if not credits:
        out.append(f"  ! no line in {CREDITS}")
    out += ["  landed:"] + [f"    {line}" for line in git_log(root, f"game/{asset}")]
    rids = list(dict.fromkeys(rid for c in credits for rid in named(refs, c["source"])))
    if rids:
        # a row for several files: the references that share most words with this one (old_bus_a, old-bus-a)
        words = set(re.split(r"[_.-]", Path(asset).stem))
        alike = {rid: len(words & set(rid.split("-"))) for rid in rids}
        closest = [rid for rid in rids if alike[rid] == max(alike.values())]
        if len(closest) < len(rids):
            out.append(f"  that line also names, for its other files: {', '.join(rid for rid in rids if rid not in closest)}")
        return out + show(root, media, judge, closest)
    things = pages(root, asset)
    out.append(f"  ! its {CREDITS} line names no reference id. Find the one it was made from (issue, script, "
               + (f"gk trace {' / '.join(things)}" if things else "gk trace <thing>") + "), and add it to that line")
    return out


def main(argv: list[str], root: Path, media: Path, judge: Callable[[dict], str]) -> int:
    p = argparse.ArgumentParser(prog="gk trace", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what")
    print("\n".join(trace(root, media, judge, p.parse_args(argv).what)))
    return 0
