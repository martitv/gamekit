# /// script
# requires-python = ">=3.10"
# ///
"""Can this change break a game test? Prints `game=true|false` (and appends it to $GITHUB_OUTPUT).

false only for a pull request that touches nothing a game test reads: CI then skips Godot, and `gk land` asks for no whole suite.
Anything unknown (another event, a list git cannot give, an empty list, a new folder) runs everything.
Run: uv run tools/ci_scope.py
"""
from __future__ import annotations

import os
import subprocess
import sys

NOT_THE_GAME = ("design/", "docs/", "site/", "licenses/", ".claude/", "tools/", "CLAUDE.md", "README.md")
RUNS_THE_TESTS = ("tools/gk.py", "tools/suite.py", "tools/ci_scope.py")  # these decide what runs


def needs_game(files: list[str] | None) -> bool:
    return not files or any(f in RUNS_THE_TESTS or not f.startswith(NOT_THE_GAME) for f in files)


def changed_files() -> list[str] | None:
    """Files of this pull request: CI checks out its merge commit, whose first parent is the base."""
    if os.environ.get("GITHUB_EVENT_NAME") != "pull_request":
        return None
    try:
        if subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD^2"], capture_output=True).returncode:
            return None
        r = subprocess.run(["git", "diff", "--name-only", "--no-renames", "HEAD^1", "HEAD"], capture_output=True, text=True, encoding="utf-8")
    except OSError:
        return None
    return r.stdout.splitlines() if r.returncode == 0 else None


def main() -> int:
    files = changed_files()
    line = f"game={'true' if needs_game(files) else 'false'}"
    print(f"{line} ({'files unknown' if files is None else f'{len(files)} files changed'})")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
