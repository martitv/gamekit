"""Does every path in the brief of a review gate open, and was the work seen in the real level? `gk brief <n>` says so before the reviewer gets it,
`gk land` once more.

A reviewer cannot look at what is not there, and not every one says so: GDD media lies only in the main checkout, not in a worktree. And what looks
right in an empty test scene can look wrong where the player meets it. kit.json names the real level once (`real_level`: what people call it, and
the scripts or scenes that make it, under game/). While `holds` is empty nobody has named one, and only the paths are checked.
Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import kit

PATH = re.compile(r"(?<![\w./:-])(?:[A-Za-z]:/|design/|docs/|game/|tools/|\.gk/)[^\s`\"'<>|()\[\],;]+")

LOADS = re.compile(r"res://([^\"'\s]+\.(?:tscn|gd))")
NOT_THERE = re.compile(r"Not in the real level:[^\S\n]*(?!<why>)[^\W_]")


def paths(text: str) -> list[str]:
    """Each path a brief names, once, in its order."""
    return list(dict.fromkeys(p.rstrip(".:") for p in PATH.findall(text.replace("\\", "/"))))


def opens(root: Path, path: str) -> bool:
    if "*" not in path:
        return (root / path).exists()  # an absolute one stays as it is
    fixed = Path(path[:path.index("*")]).parent
    return any((root / fixed).glob(path[len(fixed.as_posix()) + 1:]))


def missing(root: Path, media: Path, brief: Path) -> list[str]:
    """One line for each path that does not open. Of GDD media: where it is instead."""
    out = []
    for path in paths(brief.read_text(encoding="utf-8")):
        if opens(root, path):
            continue
        shared = media / path.removeprefix("design/media/")
        there = path.startswith("design/media/") and shared.exists()
        out.append(f"{path}: not here" + (f", write {shared.as_posix()}" if there else ""))
    return out


def holds_level(game: Path, scene: str, level: list[str]) -> bool:
    """Is the scene, or anything that it or its scripts load, one of `level`? Comments do not count."""
    todo = [scene.removeprefix("res://")]
    seen = set(todo)
    while todo:
        at = todo.pop()
        if at in level:
            return True
        file = game / at
        if not file.is_file():
            continue
        code = "\n".join(line for line in file.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))
        new = set(LOADS.findall(code)) - seen
        seen |= new
        todo += new
    return False


def captured(folder: Path) -> list[str]:
    """The scenes that were captured there, each once. What cannot be read shows nothing."""
    out = set()
    for file in folder.rglob("capture.json"):
        try:
            out.add(str(json.loads(file.read_text(encoding="utf-8"))["scene"]))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return sorted(out)


def off_level(root: Path, brief: Path) -> str:
    """"" when a capture beside the brief was made in the real level, or the brief says why none was, or this game has named none yet."""
    level = kit.load(root)["real_level"]
    if not level["holds"] or NOT_THERE.search(brief.read_text(encoding="utf-8")):
        return ""
    scenes = captured(brief.parent)
    if any(holds_level(root / "game", s, level["holds"]) for s in scenes):
        return ""
    return (f"nobody saw it in {level['name']}, only in: {', '.join(scenes) or 'no capture at all'}. Capture it in a scene that holds one, "
            "or write in the brief `Not in the real level: <why>` (a menu, sound only)")


def brief_of(root: Path, number: int) -> Path:
    return root / ".gk" / "review" / str(number) / "brief.md"


def main(root: Path, media: Path, number: int) -> int:
    brief = brief_of(root, number)
    if not brief.exists():
        print(f"FAIL  no brief: {brief}", file=sys.stderr)
        return 1
    wrong = missing(root, media, brief)
    if off := off_level(root, brief):
        wrong.append(off)
    for line in wrong:
        print(f"FAIL  {line}", file=sys.stderr)
    if not wrong:
        print(f"brief ok: {len(paths(brief.read_text(encoding='utf-8')))} paths open, "
              + ("seen in the real level or says why not" if kit.load(root)["real_level"]["holds"] else "kit.json names no real level yet, so that was not checked"))
    return 1 if wrong else 0
