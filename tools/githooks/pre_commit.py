"""pre-commit: block .env, GDD media and files over the size budget."""
import subprocess
import sys
from pathlib import Path

LIMIT_MB = 15  # per file; runtime assets only. Raise deliberately, not by accident.

out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=AM"],
                     capture_output=True, text=True).stdout.splitlines()
problems = []
for name in out:
    p = Path(name)
    if p.name == ".env":
        problems.append(f"{name}: never commit .env")
    elif name == "game/project.godot" and "GDAIMCPRuntime" in subprocess.run(
            ["git", "show", ":game/project.godot"], capture_output=True, text=True).stdout:
        problems.append(f"{name}: contains the local MCP plugin autoload; run `uv run tools/gk.py setup`, then `git add` it again")
    elif name.startswith("design/media/") and p.name != ".gitkeep":
        problems.append(f"{name}: GDD media is shared with `gk media push`, not git")
    elif p.exists() and p.stat().st_size > LIMIT_MB * 1e6:
        problems.append(f"{name}: {p.stat().st_size / 1e6:.0f} MB is over the {LIMIT_MB} MB budget")
if problems:
    print("commit blocked:\n  " + "\n  ".join(problems))
    sys.exit(1)
