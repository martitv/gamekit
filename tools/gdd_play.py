"""The play buttons of the GDD page: they start `gk playtest` in this folder. Only that, and only a scene the game has.

One at a time. What it prints goes to `.gk/logs/play-button.log`.
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import playtest

COMMAND = re.compile(r"uv run tools/gk\.py playtest(?: ((?:[a-z0-9_]+/)*[a-z0-9_]+\.tscn))?(?: --((?: --[a-z0-9][a-z0-9_-]*(?:=[A-Za-z0-9_.,-]+)?)+))?")
_running: subprocess.Popen | None = None


def words(command: str, root: Path) -> list[str] | None:
    """What to run, or None for anything that is not a playtest of a scene in game/. The game's own playtest options are not the page's to set."""
    m = COMMAND.fullmatch(command)
    if not m or (m[1] and not (root / "game" / m[1]).is_file()) or "--gk-" in (m[2] or ""):
        return None
    return ["uv", "run", "tools/gk.py", "playtest", *([m[1]] if m[1] else []), *(["--", *m[2].split()] if m[2] else [])]


def base(root: Path) -> Path:
    from gk import main_checkout
    return Path(os.environ.get("GK_PLAYTEST_BASE") or main_checkout() / ".gk" / "playtest")


def is_playing(root: Path) -> bool:
    """Also one that was started in a terminal."""
    found = playtest.playtests(base(root))
    return bool(found) and not playtest.is_over(found[-1])


def log_of(root: Path) -> Path:
    return root / ".gk" / "logs" / "play-button.log"


def start(root: Path, command: object) -> tuple[int, dict]:
    global _running
    cmd = words(command, root) if isinstance(command, str) else None
    if cmd is None:
        return 400, {"ok": False, "msg": "not a playtest this game has: copy the command and look"}
    if (_running and _running.poll() is None) or is_playing(root):
        return 409, {"ok": False, "msg": "A playtest runs already. Close that game first."}
    log_of(root).parent.mkdir(parents=True, exist_ok=True)
    with open(log_of(root), "w", encoding="utf-8") as log:
        try:
            _running = subprocess.Popen(cmd, cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError as e:
            return 500, {"ok": False, "msg": f"did not start: {e}"}
    return 200, {"ok": True, "msg": "Starting. The game opens in a few seconds."}


def state(root: Path) -> dict:
    """For the page, while it waits: starting, playing, over or failed."""
    if _running is None or _running.poll() is None:
        return {"ok": True, "state": "playing" if is_playing(root) else "starting" if _running else "over"}
    if _running.returncode == 0:
        return {"ok": True, "state": "over"}
    lines = [t for t in log_of(root).read_text(encoding="utf-8", errors="replace").splitlines() if t.strip()]
    return {"ok": False, "state": "failed", "msg": f"It did not start: {lines[-1] if lines else 'no word why'}"}
