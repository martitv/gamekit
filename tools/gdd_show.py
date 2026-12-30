"""Two blocks a page of the GDD can hold, made from the game's own files so that they never go stale:

```stage            a model one can turn, dress and play the clips of. JSON, paths in game/assets/:
{"body": "x.glb",                             the model
 "sheet": "x.png",                            paint of the models put on it (glb files without a picture)
 "worn": {"Saw": ["saw.glb", "hand.R"]},      name -> [model made where it sits at rest, bone, node in it that turns]
 "instead": {"Saw": "Wrench"},                the first hides the second
 "looks": [["Stage 1", ["Wrench"], 1.0, "idle-loop"]],          name, what is worn, size, clip
 "moves": [["Saw arm", "Saw", [["saw_up", 0.65], ["spin-loop", 2.6]], "whirl"]]}    name, what it needs, clips and seconds, turns about
or, for models side by side, each with its own clips if it has any: {"cast": [["The suit", "x.glb", 0.0], ...]}   name, model, place on the row in metres (null: only by itself); "media/..." is a file in design/media/
```spoken <file.gd>  every line of a `const ALL` of spoken lines, with its take. `# Heading`, then `key | when it is said`.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

E = html.escape
BLOCK = re.compile(r"^```(stage|spoken)[ \t]*([^\n]*)\n(.*?)^```[ \t]*$", re.M | re.S)


def bring(root: Path, out_dir: Path, path: str) -> str:
    """Copies game/assets/<path> beside the page. Returns its address."""
    if path.startswith("media/"):  # a candidate, not in the game yet
        return "../" + path
    src, to = root / "game" / "assets" / path, out_dir / "game" / path
    if not src.exists():
        print(f"GDD page: no game/assets/{path}")
        return ""
    if not to.exists() or to.stat().st_mtime_ns != src.stat().st_mtime_ns:
        to.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, to)
    return f"game/{path}?v={src.stat().st_mtime_ns // 10**9}"


def stage(root: Path, out_dir: Path, text: str) -> str:
    show = json.loads(text)
    for one in show.get("cast", []):
        one[1] = bring(root, out_dir, one[1])
    if "body" in show:
        show["body"] = bring(root, out_dir, show["body"])
    if show.get("sheet"):
        show["sheet"] = bring(root, out_dir, show["sheet"])
    for part in show.get("worn", {}).values():
        part[0] = bring(root, out_dir, part[0])
    return f'<div class="stage" data-show="{E(json.dumps(show))}"><canvas></canvas><div class="stage-ui"></div><p class="meta">Drag to turn, scroll to get closer.</p></div>'


def spoken(root: Path, out_dir: Path, source: str, text: str) -> str:
    code = (root / source.strip()).read_text(encoding="utf-8")
    folder = re.search(r'const FOLDER: String = "res://assets/([^"]+)"', code)[1]
    body = code.split("const ALL", 1)[1].split("]}", 1)[0] + "]"
    lines = {key: [json.loads(s) for s in re.findall(r'"(?:[^"\\]|\\.)*"', said)] for key, said in re.findall(r'&"(\w+)": \[(.*?)\](?:,\n|$)', body, re.S)}
    out, rows, seen = "", "", set()

    def flush() -> str:
        return f'<table class="spoken">{rows}</table>' if rows else ""

    def row(key: str, when: str) -> str:
        seen.add(key)
        takes = ""
        for i, line in enumerate(lines[key]):
            src = bring(root, out_dir, f"{folder}{key}_{i + 1}.wav")
            takes += f'<div><button class="say" data-src="{E(src)}" aria-label="Play">&#9654;</button><span>{E(line)}</span></div>'
        return f'<tr><td>{E(when)}</td><td>{takes}</td></tr>'

    for entry in filter(None, (x.strip() for x in text.splitlines())):
        if entry.startswith("# "):
            out += flush() + f"<h4>{E(entry[2:])}</h4>"
            rows = ""
            continue
        key, _, when = (x.strip() for x in entry.partition("|"))
        if key in lines:
            rows += row(key, when)
        else:
            print(f"GDD page: no line {key} in {source}")
    out += flush()
    if left := [k for k in lines if k not in seen]:
        rows = "".join(row(k, k.replace("_", " ")) for k in left)
        out += "<h4>Other</h4>" + flush()
    return out


def cut(text: str, root: Path, out_dir: Path) -> tuple[str, list[str]]:
    """The text with a mark for each block, and what comes in its place once the text is a page."""
    made: list[str] = []

    def take(m: re.Match) -> str:
        made.append(stage(root, out_dir, m[3]) if m[1] == "stage" else spoken(root, out_dir, m[2], m[3]))
        return f"\nSHOWHERE{len(made) - 1}X\n"

    return BLOCK.sub(take, text), made


def paste(page: str, made: list[str]) -> str:
    return re.sub(r"<p>SHOWHERE(\d+)X</p>", lambda m: made[int(m[1])], page)
