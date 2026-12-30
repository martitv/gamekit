"""Every Godot process that runs tests takes a place first, of all the sessions on this computer together.

There are only so many places, and with little memory left the next one waits until others are done: a test run takes about 1 GB, and a
computer without memory kills whatever asks next, also what another session or the director runs. Standard library only.
"""
from __future__ import annotations

import ctypes
import os
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

PLACES = max(2, min(6, (os.cpu_count() or 2) // 4))
RUN_TAKES = 1.2  # GB
SPARE = 3.0  # GB that stay free for everybody else
PLENTY = SPARE + PLACES * RUN_TAKES  # GB: with this much nobody has to look twice
GROWS = 6.0  # seconds until a run has taken its memory, and the next one can look what is left
GIVE_UP = 900.0  # seconds of too little memory


def free_memory() -> float | None:
    """GB that can still be asked for: on Windows what is left of memory and page file together, or of memory alone if that is less.
    None: not known here."""
    if os.name == "nt":
        class Status(ctypes.Structure):
            _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in ("total", "free", "total_commit", "free_commit", "total_virtual", "free_virtual", "extended")]
        status = Status(size=ctypes.sizeof(Status))
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return min(status.free, status.free_commit) / 2 ** 30
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 2 ** 20
    except OSError:
        pass
    return None


def lock(file: Path):
    """The open file, or None when another process or thread has it. The system lets go of it when the holder dies."""
    fh = open(file, "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


@contextmanager
def turn(shared: Path, say: Callable[[str], None] = print, places: int = PLACES, look: float = 1.0,
         memory: Callable[[], float | None] = free_memory) -> Iterator[None]:
    """A place for one Godot process, as soon as one is free and there is memory for it."""
    folder = shared / "turns"
    folder.mkdir(parents=True, exist_ok=True)
    held = None
    waited = False
    while held is None:
        held = next(filter(None, (lock(folder / f"{i + 1}.lock") for i in range(places))), None)
        if held is None:
            if not waited:
                say(f"{places} test runs on this computer already, waiting for a place")
            waited = True
            time.sleep(look)
    try:
        _wait_for_memory(folder / "start.lock", say, look, memory)
        yield
    finally:
        held.close()


@contextmanager
def alone(shared: Path, say: Callable[[str], None] = print, places: int = PLACES, look: float = 1.0,
          memory: Callable[[], float | None] = free_memory, give_up: float = GIVE_UP) -> Iterator[None]:
    """Every place at once, for a run that measures how fast the game is: a test run beside it would make it look slow.
    Holds none while it waits, so that nobody waits for a run that has not begun."""
    folder = shared / "turns"
    folder.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    told = False
    while True:
        held = [lock(folder / f"{i + 1}.lock") for i in range(places)]
        if all(held):
            break
        for file in filter(None, held):
            file.close()
        if time.monotonic() - start > give_up:
            raise SystemExit(f"NOT RUN: tests ran on this computer for {give_up / 60:.0f} minutes. Measure when it is quiet")
        if not told:
            say("tests run on this computer, waiting until they are done: they would make the game look slow")
        told = True
        time.sleep(look)
    try:
        _wait_for_memory(folder / "start.lock", say, look, memory)
        yield
    finally:
        for file in held:
            file.close()


def _wait_for_memory(file: Path, say: Callable[[str], None], look: float, memory: Callable[[], float | None]) -> None:
    free = memory()
    if free is None or free >= PLENTY or os.environ.get("CI"):  # nobody else is on a computer of CI
        return
    start = time.monotonic()
    told = False
    while True:
        gate = lock(file)  # one after the other, or all of them see the same free memory
        if gate is not None:
            free = memory()
            if free is None or free >= SPARE + RUN_TAKES:
                later = threading.Timer(GROWS, gate.close)
                later.daemon = True
                later.start()
                return
            gate.close()
            if not told:
                say(f"only {free:.1f} GB of memory free, waiting until others are done")
            told = True
        if time.monotonic() - start > GIVE_UP:
            raise SystemExit(f"NOT RUN: too little memory for {GIVE_UP / 60:.0f} minutes. Close something, then again")
        time.sleep(look)
