"""What differs from game to game, in one place: kit.json, and the name in game/project.godot. Everything else in tools/ is the same for every game.
Standard library only.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

DEFAULTS = {
    "real_level": {"name": "the real level", "holds": []},
    "shown": ["game/assets/"],
    "sound": ["game/assets/audio/"],
    "tables": [],
    "events": "",
    "lossless": [],
    "rough": {},
}


def load(root: Path) -> dict:
    """kit.json over the defaults. A file that is there and broken is an error, not a default."""
    file = root / "kit.json"
    mine = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    return {**DEFAULTS, **{k: v for k, v in mine.items() if not k.startswith("_")}}


def title(root: Path) -> str:
    file = root / "game" / "project.godot"
    m = re.search(r'^config/name="(.*)"', file.read_text(encoding="utf-8"), re.M) if file.exists() else None
    return m[1] if m else "game"


def slug(root: Path) -> str:
    """The name for files and links: `My Game` -> `my-game`."""
    return re.sub(r"[^a-z0-9]+", "-", title(root).lower()).strip("-") or "game"


def program(root: Path) -> str:
    """The name of the program a player starts, without its ending: `My Game` -> `MyGame`."""
    return re.sub(r"[^A-Za-z0-9]+", "", title(root)) or "Game"
