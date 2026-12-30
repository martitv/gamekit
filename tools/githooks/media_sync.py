"""Git hook helper: sync GDD media with MEDIA_REMOTE. Never blocks git.

pre-commit: push new or changed media, then stage design/media.jsonl so the manifest rides along.
post-merge / post-checkout: pull media listed in the manifest that is missing or old locally.
Does nothing when MEDIA_REMOTE is unset in .env.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def remote_set() -> bool:
    env = ROOT / ".env"
    if not env.exists():
        return False
    for line in env.read_text(encoding="utf-8").splitlines():
        if line.startswith("MEDIA_REMOTE=") and line.split("=", 1)[1].strip():
            return True
    return False


def gk(*args: str) -> int:
    r = subprocess.run(["uv", "run", "tools/gk.py", *args], cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    if out:
        print("media: " + out[-1])
    return r.returncode


if not remote_set():
    sys.exit(0)
action = sys.argv[1] if len(sys.argv) > 1 else ""
try:
    if action == "push":
        if gk("media", "push") == 0:
            subprocess.run(["git", "add", "design/media.jsonl"], cwd=ROOT)
    elif action == "pull":
        gk("media", "pull")
except Exception as e:  # a hook must never break git
    print(f"media sync skipped: {e}")
sys.exit(0)
