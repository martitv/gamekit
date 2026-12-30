"""Has Godot seen the project as it is on disk? A game started from the command line does not look for new files itself:
after a `git pull` a new class_name is unknown to it, and a script that uses it does not load.

Godot's import writes the time of every file it saw in .godot/editor/filesystem_cache*, and every class_name in
.godot/global_script_class_cache.cfg. Reading those is quick; an import with nothing to do takes seven seconds.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

CLASS = re.compile(r"^(?:@\w+(?:\([^)\n]*\))?[ \t]+)*class_name[ \t]+(\w+)", re.M)
SEEN = (".gd", ".tscn", ".tres", ".gdshader")  # what Godot lists without an .import file beside it


def seen(game: Path) -> dict[str, tuple[int, int]]:
    """res:// path -> the time of the file and of its .import when Godot last looked."""
    caches = sorted((game / ".godot" / "editor").glob("filesystem_cache*"), key=lambda p: p.stat().st_mtime)
    out: dict[str, tuple[int, int]] = {}
    folder = "res://"
    for line in caches[-1].read_text(encoding="utf-8", errors="replace").splitlines()[1:] if caches else []:
        if line.startswith("::"):
            folder = line[2:].rsplit("::", 1)[0]
            continue
        part = line.split("::")
        if len(part) > 4 and part[3].isdigit() and part[4].isdigit():
            out[folder + part[0]] = (int(part[3]), int(part[4]))
    return out


def classes(game: Path) -> dict[str, str]:
    """class_name -> res:// path, as the game will know them."""
    cache = game / ".godot" / "global_script_class_cache.cfg"
    text = cache.read_text(encoding="utf-8", errors="replace") if cache.exists() else ""
    return {m[1]: m[2] for m in re.finditer(r'"class": &"(\w+)".*?"path": "([^"]+)"', text, re.S)}


def reasons(game: Path) -> list[str]:
    """What is on disk and not in Godot's caches; empty: the game can start."""
    known, times = classes(game), seen(game)
    if not known or not times:
        return ["never imported"]
    out: list[str] = []
    declared: set[str] = set()
    for at, folders, files in os.walk(game):
        folders[:] = [d for d in folders if not d.startswith(".") and not (Path(at) / d / ".gdignore").exists()]
        names = set(files)
        for name in files:
            path = Path(at) / name
            res = "res://" + path.relative_to(game).as_posix()
            if name.endswith(".gd"):
                if found := CLASS.search(path.read_text(encoding="utf-8", errors="replace")):
                    declared.add(found[1])
                    if known.get(found[1]) != res:
                        out.append(f"new class {found[1]} ({res})")
                        continue
            if name + ".import" in names:
                now = (int(path.stat().st_mtime), int((path.parent / (name + ".import")).stat().st_mtime))
                if times.get(res) != now:
                    out.append(f"{'changed' if res in times else 'new'} {res}")
            elif name.endswith(SEEN) and res not in times:
                out.append(f"new {res}")
    return out + [f"class {name} is gone" for name in known if name not in declared]
