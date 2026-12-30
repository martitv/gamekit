"""Is the person away from this computer? Then more builders may run.

Away is: locked or screen saver; or for 20 minutes no mouse or keyboard, and no video or music plays, and nothing fills the
screen: they could be watching a film. What cannot be told counts as there.
Reads only since when, whether, and never what: no title, no key, nothing is stored. Windows only.
Used by `gk away` and `gk build`. Standard library only.
"""
from __future__ import annotations

import ctypes
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

AWAY_AFTER = 20 * 60  # seconds without mouse or keyboard
SAID_SO_AFTER = 2 * 60  # the same when they said that they leave: music may play on
BUILDERS_AWAY = 5  # BUILDERS_AWAY in .env overrides it
ROOM_FOR_ONE_MORE = 8.0  # GB free before a builder over the usual number starts
LOOK_EVERY = 10.0  # seconds, while waiting
LOCKED, FILLED = 1, (2, 3, 4)  # SHQueryUserNotificationState: locked or screen saver; full screen, a game, a presentation

PLAYS = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$kind = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
$as = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
$task = $as.MakeGenericMethod($kind).Invoke($null, @($kind::RequestAsync()))
if (-not $task.Wait(5000)) { exit 1 }
$playing = @($task.Result.GetSessions() | Where-Object { $_.GetPlaybackInfo().PlaybackStatus.ToString() -eq 'Playing' })
if ($playing.Count) { 'plays' } else { 'quiet' }
"""


@dataclass
class Signs:
    idle: float | None  # seconds since mouse or keyboard was used
    screen: int = 5  # SHQueryUserNotificationState
    plays: bool | None = False  # a video or music, in any program that tells Windows
    said_so: bool = False  # `gk away --leaving`


def idle_seconds() -> float | None:
    """None: this computer does not tell."""
    if sys.platform != "win32":
        return None

    class LastInput(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint), ("tick", ctypes.c_uint)]

    last = LastInput(ctypes.sizeof(LastInput), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(last)):
        return None
    return ((ctypes.windll.kernel32.GetTickCount() - last.tick) & 0xFFFFFFFF) / 1000.0  # the counter starts over every 49 days


def screen_state() -> int:
    if sys.platform != "win32":
        return 0
    state = ctypes.c_int(0)
    return state.value if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0 else 0


def media_plays() -> bool | None:
    shell = shutil.which("powershell")
    if not shell:
        return None
    try:
        r = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", PLAYS], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return {"plays": True, "quiet": False}.get(r.stdout.strip())


def free_gb() -> float | None:
    if sys.platform != "win32":
        return None

    class Memory(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint), ("load", ctypes.c_uint)] + [(name, ctypes.c_ulonglong) for name in (
            "total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended")]

    memory = Memory(ctypes.sizeof(Memory))
    return memory.free / 1024 ** 3 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)) else None


def leaving(note: Path) -> None:
    """They said that they leave. It holds until mouse or keyboard is used again."""
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(str(time.time()), encoding="utf-8")


def said_so(note: Path, idle: float | None, now: float) -> bool:
    try:
        at = float(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return idle is not None and now - idle <= at + SAID_SO_AFTER  # not used since, but for closing things on the way out


def look(note: Path) -> Signs:
    idle = idle_seconds()
    signs = Signs(idle, screen_state(), None, said_so(note, idle, time.time()))
    if idle is not None and idle >= AWAY_AFTER and not signs.said_so:
        signs.plays = media_plays()  # starts a program: only when the rest says away
    return signs


def verdict(s: Signs) -> tuple[bool, str]:
    if s.idle is None:
        return False, "this computer does not tell"
    since = f"mouse and keyboard last used {s.idle / 60:.0f} min ago" if s.idle >= 60 else f"mouse and keyboard last used {s.idle:.0f} s ago"
    if s.screen == LOCKED:
        return True, "the computer is locked"
    if s.said_so:
        return s.idle >= SAID_SO_AFTER, f"said so, {since}"
    if s.idle < AWAY_AFTER:
        return False, since
    if s.screen in FILLED:
        return False, f"{since}, but something fills the screen"
    if s.screen == 0 or s.plays is None:
        return False, f"{since}, but whether a video plays cannot be told"
    if s.plays:
        return False, f"{since}, but a video or music plays"
    return True, since


def limit(usual: int, env: dict[str, str], running: int, away: bool, free: float | None) -> int:
    """How many builders may run now: more while the person is away and there is memory for one more."""
    text = env.get("BUILDERS_AWAY", "").strip()
    if text and (not text.isdecimal() or int(text) < 1):
        raise RuntimeError(f"BUILDERS_AWAY in .env must be a whole number from 1, not {text!r}")
    if not away or (running >= usual and (free is None or free < ROOM_FOR_ONE_MORE)):
        return usual
    return max(usual, int(text) if text else BUILDERS_AWAY)


def report(s: Signs) -> str:
    away, why = verdict(s)
    return f"{'away' if away else 'there'}: {why}"


def wait(until_away: bool, see: Callable[[], Signs], sleep: Callable[[float], None] = time.sleep) -> None:
    """Returns when the person has gone (or come back)."""
    while True:
        signs = see()
        if signs.idle is None:
            raise RuntimeError("this computer does not tell")
        if verdict(signs)[0] == until_away:
            return
        sleep(LOOK_EVERY)
