# /// script
# requires-python = ">=3.10"
# ///
"""Which test files run, and in which Godot process, by how long each one takes.

tools/suite_times.json: seconds per test file, written by `gk test --save-times`. It only steers the balance: a file that is
not in it still runs. Bring it up to date when the slowest process takes much longer than the others.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TextIO

GAME = Path(__file__).resolve().parent.parent / "game"
TIMES = Path(__file__).resolve().parent / "suite_times.json"
UNKNOWN = 10.0  # seconds for a file nobody has timed: more than most take


def test_files(game: Path = GAME, folder: str = "test") -> list[str]:
    return sorted(f.relative_to(game).as_posix() for f in (game / folder).rglob("test_*.gd"))


def known_times() -> dict[str, float]:
    return json.loads(TIMES.read_text(encoding="utf-8")) if TIMES.exists() else {}


def deal(files: list[str], times: dict[str, float], hands: int) -> list[list[str]]:
    """The slowest file first, each to the hand with the least to do. The same input always gives the same hands."""
    out: list[list[str]] = [[] for _ in range(hands)]
    load = [0.0] * hands
    for f in sorted(files, key=lambda f: (-times.get(f, UNKNOWN), f)):
        i = min(range(hands), key=lambda i: (load[i], len(out[i])))
        out[i].append(f)
        load[i] += times.get(f, UNKNOWN)
    return out


def measured(reports: list[Path]) -> list[tuple[str, float]]:
    """(test file, seconds) for every file in GUT's JUnit reports."""
    return [(suite.get("name", ""), float(suite.get("time", 0)))
            for report in reports for suite in ET.parse(report).getroot().iter("testsuite")]


def miscounted(files: list[str], ran: list[str]) -> list[str]:
    return [f"{f} ran {ran.count(f)} times" for f in sorted({*files, *ran}) if ran.count(f) != 1 or f not in files]


def save(new: dict[str, float]) -> None:
    """Files that did not run now keep their old time; files that are gone go."""
    times = {f: s for f, s in {**known_times(), **new}.items() if (GAME / f).exists()}
    TIMES.write_text(json.dumps({f: round(times[f], 1) for f in sorted(times)}, indent=0) + "\n", encoding="utf-8", newline="\n")


def without_loads(log: str) -> str:
    """A --verbose log without its two lines for each file Godot loads: a hundred thousand in a run."""
    return re.sub(r"(Loading resource: |Completed load for: ).*\n", "", log)


def run_without_loads(cmd: list[str], log: TextIO, timeout: float, env: dict[str, str] | None = None) -> None:
    """Runs a --verbose Godot, only what without_loads leaves is written. Through a pipe: with all those lines in a file on Windows
    the tests took twice as long. Raises subprocess.TimeoutExpired."""
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, encoding="utf-8", errors="replace")
    reader = threading.Thread(target=lambda: log.writelines(map(without_loads, process.stdout)), daemon=True)
    reader.start()
    try:
        process.wait(timeout)
    except subprocess.TimeoutExpired:
        if os.name == "nt":  # Godot's console program starts the real one, which would hold the pipe
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
        process.kill()
        raise
    finally:
        reader.join(30)


def left_at_exit(log: str) -> list[str]:
    """What a --verbose log names as left over, when resources were still in use at exit: those first. Objects alone are no error: a file that was
    read ahead on a thread and never fetched leaves one."""
    if "still in use at exit" not in log:
        return []
    return re.findall(r"^Resource still in use: .*", log, re.M) + re.findall(r"^Leaked instance: .*", log, re.M)
