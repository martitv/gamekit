# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown>=3.5", "pillow>=10.1"]
# ///
"""gk - the gamekit command line. Run as: uv run tools/gk.py <command>

Everything a session needs to run Godot, capture evidence, sync GDD media and
build the GDD page, the same way on Windows, macOS and Linux.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import webbrowser
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAME = ROOT / "game"
DESIGN = ROOT / "design"
MEDIA = DESIGN / "media"
MANIFEST = DESIGN / "media.jsonl"
WORK = ROOT / ".gk"
STATES = ["candidate", "selected", "accepted", "rejected"]
STAGES = ["before", "during", "after"]

LABELS = [
    ("P0", "b60205", "Broken or blocking"), ("P1", "d93f0b", "Next up"),
    ("P2", "fbca04", "Normal"), ("P3", "c2e0c6", "Someday"),
    ("T0", "ededed", "Tier: greybox"), ("T1", "bfd4f2", "Tier: readable"),
    ("T2", "5319e7", "Tier: styled"), ("T3", "0e8a16", "Tier: polished"),
    ("area:gameplay", "1d76db", ""), ("area:vfx", "1d76db", ""), ("area:audio", "1d76db", ""),
    ("area:art", "1d76db", ""), ("area:animation", "1d76db", ""), ("area:ui", "1d76db", ""),
    ("area:level", "1d76db", ""), ("area:tooling", "1d76db", ""), ("area:design", "1d76db", ""),
    ("spec", "5319e7", "Spec for a feature, parent of tickets"),
    ("ticket", "0075ca", "Implementation ticket"),
    ("map", "006b75", "Wayfinder map"),
    ("in-progress", "f9d0c4", "Claimed, see claim comment"),
    ("blocked", "000000", "Say what blocks it in a comment"),
    ("hitl", "e4e669", "Needs a human verdict to be done"),
    ("afk", "0e8a16", "Objectively verifiable, can land unattended"),
    ("needs-playtest", "d4c5f9", "Built, waiting on a human"),
    ("feel-critical", "e99695", "May exceed its tier early"),
    ("bug", "d73a4a", ""),
]


# ----------------------------------------------------------------- helpers

def sh(cmd: list[str], cwd: Path | None = None, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=check)


def main_checkout() -> Path:
    """Root of the main worktree (where .env and the media cache live)."""
    r = sh(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"])
    if r.returncode == 0 and r.stdout.strip():
        return Path(r.stdout.strip()).parent
    return ROOT


def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    for base in (main_checkout(), ROOT):
        f = base / ".env"
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    for k, v in os.environ.items():
        if k in env or k in ("GODOT", "BLENDER", "MEDIA_REMOTE"):
            env[k] = v
    return env


def find_exe(env: dict[str, str], key: str, names: list[str], extra: list[str]) -> str | None:
    val = env.get(key)
    if val and Path(val).exists():
        return val
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    for e in extra:
        hits = sorted(glob.glob(e))
        if hits:
            return str(hits[-1])
    return None


def find_godot(env: dict[str, str]) -> str | None:
    return find_exe(env, "GODOT", ["godot", "godot4"], [
        "/Applications/Godot.app/Contents/MacOS/Godot",
        "/Applications/Godot_mono.app/Contents/MacOS/Godot"])


def find_blender(env: dict[str, str]) -> str | None:
    return find_exe(env, "BLENDER", ["blender"], [
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "C:/Program Files/Blender Foundation/*/blender.exe"])


def find_krita(env: dict[str, str]) -> str | None:
    return find_exe(env, "KRITA", ["krita"], [
        "C:/Program Files/Krita (x64)/bin/krita.exe",
        "/Applications/krita.app/Contents/MacOS/krita"])


GDAI = GAME / "addons" / "gdai-mcp-plugin-godot"

# Optional Blender MCP (github.com/ahujasid/blender-mcp, GPL-3.0). Pinned: bump all three together.
BLENDER_MCP_COMMIT = "4cae3ff6fd797c89a04a954a27f837d7dbcebc78"
BLENDER_MCP_SHA256 = "d3af9b040e480123739e98208411fe4e1f172a8b567f409fbb3b017f002616ad"
BLENDER_MCP_SERVER = "mcp-for-blender@2.6.7"


def project_name() -> str:
    m = re.search(r'^config/name="(.*)"', (GAME / "project.godot").read_text(encoding="utf-8"), re.M)
    return m.group(1) if m else "game"


def godot_user_dir() -> Path:
    """Where Godot keeps user:// for this project."""
    system = platform.system()
    if system == "Windows":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming")) / "Godot"
    elif system == "Darwin":
        base = Path.home() / "Library/Application Support/Godot"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "godot"
    return base / "app_userdata" / project_name()


def gdai_ports() -> tuple[int, int]:
    """Ports for the optional Godot MCP plugin, derived from the project name so two
    different games can have their editors open at once. (The plugin default is 3571/3572.)"""
    base = 3600 + (zlib.crc32(project_name().encode()) % 400) * 2
    return base, base + 1


def godot_env() -> dict[str, str]:
    env = dict(os.environ)
    if GDAI.exists():
        mcp, runtime = gdai_ports()
        env["GDAI_MCP_SERVER_PORT"] = str(mcp)
        env["GDAI_RUNTIME_SERVER_PORT"] = str(runtime)
    return env


def need_godot() -> str:
    g = find_godot(load_env())
    if not g:
        sys.exit("Godot not found. Set GODOT=<path to Godot 4.8 executable> in .env (see .env.example).")
    return g


ERR = re.compile(r"(SCRIPT ERROR|^ERROR|Parse Error|Failed to load|Compile Error|Cannot open file)", re.M)


def run_godot(args: list[str], name: str, timeout: int = 600, headless: bool = True) -> tuple[Path, list[str]]:
    """Run Godot with all output in a log file. Judge by the log, never the exit code."""
    godot = need_godot()
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    log = WORK / "logs" / f"{name}.log"
    cmd = [godot, "--path", str(GAME)] + (["--headless"] if headless else []) + args
    with open(log, "w", encoding="utf-8", errors="replace") as fh:
        try:
            subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, timeout=timeout, env=godot_env())
        except subprocess.TimeoutExpired:
            fh.write(f"\nERROR: gk timeout after {timeout}s\n")
    text = log.read_text(encoding="utf-8", errors="replace")
    errors = [l.strip() for l in text.splitlines() if ERR.search(l)]
    return log, errors


def report(log: Path, errors: list[str], ok_msg: str) -> int:
    if errors:
        print(f"FAIL ({len(errors)} error lines) log: {log}")
        for e in errors[:25]:
            print("  " + e[:300])
        return 1
    print(f"{ok_msg}  log: {log}")
    return 0


def who() -> str:
    """GitHub login when available, so credits match issue assignees."""
    cache = main_checkout() / ".gk" / "who"
    if cache.exists():
        return cache.read_text(encoding="utf-8").strip()
    r = sh(["gh", "api", "user", "--jq", ".login"]) if shutil.which("gh") else None
    name = r.stdout.strip() if r and r.returncode == 0 else ""
    if name:
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(name, encoding="utf-8")
        return name
    return sh(["git", "config", "user.name"]).stdout.strip() or "unknown"


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(p: Path, key: str) -> dict[str, dict]:
    """Last line per key wins, so files can be append-only and merge=union."""
    out: dict[str, dict] = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            out[row[key]] = row
    return out


def append_jsonl(p: Path, row: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def media_cache() -> Path:
    """One media cache per machine, shared by all worktrees."""
    return main_checkout() / "design" / "media"


def into_media(src: Path, sub: str, name: str) -> str:
    """Copy a file into the media cache as <name>-<content hash>. Returns its manifest path (posix, relative to media/).

    The hash gives every file a name of its own: captures are all called clip.mp4, and they must not replace each other."""
    cache = media_cache()
    src = src.resolve()
    if cache in src.parents:
        return src.relative_to(cache).as_posix()
    if not src.exists():
        sys.exit(f"No such file: {src}")
    dest = cache / sub / f"{name}-{sha256(src)[:8]}{src.suffix.lower()}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        shutil.copy2(src, dest)
    return dest.relative_to(cache).as_posix()


def mcp_servers() -> dict:
    """Servers in the local, untracked .mcp.json."""
    f = ROOT / ".mcp.json"
    return json.loads(f.read_text(encoding="utf-8")).get("mcpServers", {}) if f.exists() else {}


def set_mcp_server(name: str, server: dict) -> None:
    f = ROOT / ".mcp.json"
    cfg = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    cfg.setdefault("mcpServers", {})[name] = server
    f.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


# ----------------------------------------------------------------- commands

def cmd_doctor(a: argparse.Namespace) -> int:
    env = load_env()
    rows: list[tuple[str, str, str, bool]] = []  # name, status, detail, required

    def add(name: str, ok: bool, detail: str, required: bool = True) -> None:
        rows.append((name, "ok" if ok else ("MISSING" if required else "-"), detail, required))

    add("git", bool(shutil.which("git")), shutil.which("git") or "install git")
    gh = shutil.which("gh")
    gh_ok = bool(gh) and sh(["gh", "auth", "status"]).returncode == 0
    add("gh (logged in)", gh_ok, "ok" if gh_ok else "install GitHub CLI, then: gh auth login")
    godot = find_godot(env)
    ver = ""
    if godot:
        ver = sh([godot, "--version"]).stdout.strip()
    add("Godot 4.8", bool(godot) and ver.startswith("4.8"), f"{ver} {godot}" if godot else "set GODOT in .env")
    add("GUT addon", (GAME / "addons/gut/plugin.cfg").exists(), "game/addons/gut")
    add("class cache", (GAME / ".godot/global_script_class_cache.cfg").exists(),
        "run: uv run tools/gk.py import", required=False)
    hooks = sh(["git", "config", "core.hooksPath"]).stdout.strip()
    add("git hooks", hooks == "tools/githooks", hooks or "run: uv run tools/gk.py setup")
    add("Godot MCP (gdai)", GDAI.exists(), f"ports {gdai_ports()[0]}/{gdai_ports()[1]}, open the editor with: gk editor"
        if GDAI.exists() else "optional, own licence each: gk gdai install <zip>", required=False)
    blender = find_blender(env)
    add("Blender", bool(blender), blender or "optional: models/animation pipelines", required=False)
    has_bmcp = "blender" in mcp_servers()
    add("Blender MCP", has_bmcp, "in .mcp.json, start Blender to connect" if has_bmcp
        else "optional: gk blender-mcp install", required=False)
    krita = find_krita(env)
    add("Krita", bool(krita), krita or "optional: gk markup (falls back to the default image editor)",
        required=False)
    add("ffmpeg", bool(shutil.which("ffmpeg")), shutil.which("ffmpeg") or "optional: clips and contact sheets",
        required=False)
    remote = env.get("MEDIA_REMOTE", "")
    add("MEDIA_REMOTE", bool(remote), remote or "optional until you share GDD media: set in .env", required=False)
    if remote.startswith("rclone:"):
        add("rclone", bool(shutil.which("rclone")), shutil.which("rclone") or "needed for rclone: remotes")
    for key, what in (("FAL_KEY", "fal.ai generation"), ("TRIPO_API_KEY", "Tripo3D meshes"),
                      ("ELEVENLABS_API_KEY", "ElevenLabs audio"), ("HIGGSFIELD", "Higgsfield CLI")):
        if key == "HIGGSFIELD":
            add("higgsfield CLI", bool(shutil.which("higgsfield")), "optional", required=False)
        else:
            add(key, bool(env.get(key)), f"optional: {what}", required=False)
    width = max(len(r[0]) for r in rows)
    for name, status, detail, _ in rows:
        print(f"{name:<{width}}  {status:<8} {detail}")
    bad = [r for r in rows if r[3] and r[1] != "ok"]
    print("\n" + ("Ready." if not bad else f"{len(bad)} required item(s) missing."))
    return 1 if bad else 0


def cmd_setup(a: argparse.Namespace) -> int:
    if not (ROOT / ".env").exists() and main_checkout() == ROOT:
        shutil.copy(ROOT / ".env.example", ROOT / ".env")
        print("Created .env from .env.example - fill in GODOT and any keys you have.")
    sh(["git", "config", "core.hooksPath", "tools/githooks"])
    sh(["git", "config", "filter.gklocal.clean", "uv run --no-project tools/githooks/strip_local.py"])
    sh(["git", "config", "filter.gklocal.required", "false"])
    print("git hooks -> tools/githooks")
    if find_godot(load_env()):
        cmd_import(a)
    return cmd_doctor(a)


def cmd_import(a: argparse.Namespace) -> int:
    log, errors = run_godot(["--import"], "import")
    cache = GAME / ".godot/global_script_class_cache.cfg"
    if not cache.exists():
        errors.append("class cache was not written")
    return report(log, errors, "import ok")


def cmd_test(a: argparse.Namespace) -> int:
    args = ["-s", "addons/gut/gut_cmdln.gd", "-gexit"]
    if a.file:
        f = a.file.replace("\\", "/")
        f = f.split("game/", 1)[-1] if "game/" in f else f
        args.append("-gtest=" + (f if f.startswith("res://") else "res://" + f))
    log, errors = run_godot(args, "test", timeout=a.timeout)
    text = log.read_text(encoding="utf-8", errors="replace")
    summary = [l for l in text.splitlines() if re.search(r"(Scripts|Tests|Passing|Failing|Asserts|Pending|Risky)\s", l)][-8:]
    failed = [l.strip() for l in text.splitlines() if "[Failed]" in l or "FAILED:" in l]
    passed = "All tests passed" in text
    for l in summary:
        print(l.strip())
    for l in failed[:30]:
        print("  " + l[:300])
    if passed and not errors:
        print(f"tests ok  log: {log}")
        return 0
    print(f"TESTS FAILED  log: {log}")
    for e in errors[:15]:
        print("  " + e[:300])
    return 1


def cmd_check(a: argparse.Namespace) -> int:
    """Parse and type check every script by loading it in a headless run."""
    log, errors = run_godot(["-s", "res://tools/check_scripts.gd"], "check", timeout=180)
    text = log.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"GK_CHECK scripts=(\d+) failed=(\d+)", text)
    if not m:
        errors.append("check script did not finish")
    elif int(m.group(2)):
        errors.append(f"{m.group(2)} script(s) failed to load")
    errors += ledger_errors()
    return report(log, errors, f"check ok ({m.group(1) if m else '?'} scripts)")


def res_path(scene: str) -> str:
    s = scene.replace("\\", "/")
    if s.startswith("res://"):
        return s
    return "res://" + (s.split("game/", 1)[-1] if "game/" in s else s)


def cmd_run(a: argparse.Namespace) -> int:
    """Open a scene in a live window for a human. Returns immediately."""
    godot = need_godot()
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    log = open(WORK / "logs" / "run.log", "w", encoding="utf-8")
    cmd = [godot, "--path", str(GAME)] + ([res_path(a.scene)] if a.scene else []) + (["--"] + a.args if a.args else [])
    subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=godot_env())
    print(f"launched {a.scene or 'main scene'}  log: {WORK / 'logs' / 'run.log'}")
    return 0


def cmd_capture(a: argparse.Namespace) -> int:
    """Record a scene with Godot's movie writer: PNG frames + WAV, then stills, sheet and clip."""
    stamp = dt.datetime.now().strftime("%m%d-%H%M%S")
    name = a.name or Path(a.scene).stem
    out = (Path(a.out) if a.out else WORK / "captures" / f"{name}-{stamp}").resolve()
    frames = out / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    total = max(1, int(a.seconds * a.fps))
    args = ["--write-movie", str(frames / "f.png"), "--fixed-fps", str(a.fps), "--quit-after", str(total),
            "--resolution", a.size, res_path(a.scene), "--", "--gk-capture"] + a.args
    log, errors = run_godot(args, f"capture-{name}", timeout=max(120, int(a.seconds * 20)), headless=False)
    pngs = sorted(frames.glob("f*.png"))
    if not pngs:
        errors.append("no frames written")
        return report(log, errors, "")
    stills = out / "stills"
    stills.mkdir(exist_ok=True)
    n = min(a.stills, len(pngs))
    picks = [pngs[round(i * (len(pngs) - 1) / max(1, n - 1))] for i in range(n)] if n > 1 else [pngs[-1]]
    for p in picks:
        idx = int(re.sub(r"\D", "", p.stem) or 0)
        shutil.copy(p, stills / f"t{idx / a.fps:05.2f}s.png")
    made = [f"stills: {stills} ({n})"]
    wav = frames / "f.wav"
    if shutil.which("ffmpeg"):
        cols = min(n, 3)
        rows = (n + cols - 1) // cols
        step = max(1, len(pngs) // n)
        sheet = out / "sheet.png"
        sh(["ffmpeg", "-y", "-v", "error", "-framerate", str(a.fps), "-i", str(frames / "f%08d.png"),
            "-vf", f"select='not(mod(n\\,{step}))',scale=640:-1,tile={cols}x{rows}", "-frames:v", "1", str(sheet)])
        if sheet.exists():
            made.append(f"sheet: {sheet}")
        clip = out / "clip.mp4"
        cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(a.fps), "-i", str(frames / "f%08d.png")]
        if wav.exists():
            cmd += ["-i", str(wav), "-c:a", "aac", "-shortest"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(clip)]
        sh(cmd)
        if clip.exists():
            made.append(f"clip: {clip}")
    if wav.exists():
        shutil.copy(wav, out / "audio.wav")
        made.append(f"audio: {out / 'audio.wav'}")
    if not a.keep_frames:
        shutil.rmtree(frames, ignore_errors=True)
    rev = sh(["git", "rev-parse", "--short", "HEAD"]).stdout.strip()
    dirty = bool(sh(["git", "status", "--porcelain"]).stdout.strip())
    (out / "capture.json").write_text(json.dumps({
        "scene": res_path(a.scene), "args": a.args, "seconds": a.seconds, "fps": a.fps, "size": a.size,
        "revision": rev + ("+dirty" if dirty else ""), "at": now(), "by": who()}, indent=2), encoding="utf-8")
    for m in made:
        print(m)
    return report(log, errors, "capture ok")


def cmd_labels(a: argparse.Namespace) -> int:
    for name, color, desc in LABELS:
        r = sh(["gh", "label", "create", name, "--color", color, "--description", desc, "--force"])
        print(("ok   " if r.returncode == 0 else "FAIL ") + name + ("" if r.returncode == 0 else " " + r.stderr.strip()))
    return 0


def cmd_worktree(a: argparse.Namespace) -> int:
    main = main_checkout()
    base = main.parent / (main.name + ".wt")
    if a.action == "list":
        print(sh(["git", "worktree", "list"]).stdout)
        return 0
    slug = re.sub(r"[^a-z0-9-]+", "-", a.slug.lower()).strip("-")
    path = base / f"{a.issue}-{slug}"
    branch = f"task/{a.issue}-{slug}"
    if a.action == "add":
        base.mkdir(exist_ok=True)
        r = sh(["git", "worktree", "add", str(path), "-b", branch], cwd=main)
        if r.returncode:
            print(r.stderr.strip())
            return 1
        cache = main / "game" / ".godot"
        if cache.exists():
            shutil.copytree(cache, path / "game" / ".godot", dirs_exist_ok=True)
        print(f"worktree: {path}\nbranch:   {branch}")
        return 0
    sys.path.insert(0, str(Path(__file__).parent))
    import gdd_serve
    if gdd_serve.stop(path.resolve()):
        print("stopped its GDD page")
    r = sh(["git", "worktree", "remove", str(path)] + (["--force"] if a.force else []), cwd=main)
    if r.returncode:
        print(r.stderr.strip())
        return 1
    sh(["git", "worktree", "prune"], cwd=main)
    d = sh(["git", "branch", "-D" if a.force else "-d", branch], cwd=main)
    print(f"removed {path}; branch: {(d.stdout or d.stderr).strip()}")
    return 0


# ----------------------------------------------------------------- media

def remote_spec() -> tuple[str, str]:
    remote = load_env().get("MEDIA_REMOTE", "")
    if not remote:
        sys.exit("MEDIA_REMOTE is not set in .env. Use a folder path (e.g. a Google Drive desktop folder) "
                 "or rclone:<remote>:<path>.")
    if remote.startswith("rclone:"):
        if not shutil.which("rclone"):
            sys.exit("MEDIA_REMOTE uses rclone but rclone is not installed.")
        return "rclone", remote[len("rclone:"):].rstrip("/")
    return "dir", str(Path(remote).expanduser())


def remote_copy(kind: str, base: str, rel: str, local: Path, up: bool) -> bool:
    if kind == "dir":
        far = Path(base) / rel
        src, dst = (local, far) if up else (far, local)
        if not src.exists():
            return False
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True
    far = f"{base}/{rel}"
    cmd = ["rclone", "copyto", str(local), far] if up else ["rclone", "copyto", far, str(local)]
    return sh(cmd).returncode == 0


def local_media() -> dict[str, Path]:
    cache = media_cache()
    return {p.relative_to(cache).as_posix(): p for p in cache.rglob("*")
            if p.is_file() and p.name != ".gitkeep"}


def pushed_versions() -> dict[str, set[str]]:
    """Every content each media path has had in the manifest."""
    out: dict[str, set[str]] = {}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines() if MANIFEST.exists() else []:
        try:
            row = json.loads(line)
            out.setdefault(row["path"], set()).add(row["sha256"])
        except (json.JSONDecodeError, KeyError):
            continue
    return out


def ledger_errors() -> list[str]:
    """References and snapshots that share one file: all but the last show the wrong thing."""
    owners: dict[str, list[str]] = {}
    ledgers = sorted((DESIGN / "refs").glob("*.jsonl")) + sorted((DESIGN / "devlog").glob("*.jsonl"))
    for ledger in ledgers:
        for i, row in read_jsonl(ledger, "id").items():
            if row.get("file"):
                owners.setdefault(row["file"], []).append(f"{ledger.stem}/{i}")
    return [f"{f} is the file of {len(ids)} entries: {', '.join(ids)}. Register each with a file of its own (gk ref add)."
            for f, ids in sorted(owners.items()) if len(ids) > 1]


def cmd_media(a: argparse.Namespace) -> int:
    manifest = read_jsonl(MANIFEST, "path")
    versions = pushed_versions()
    local = local_media()
    if a.action == "status":
        new = [r for r in local if r not in manifest]
        missing = [r for r in manifest if r not in local]
        changed = [r for r, p in local.items() if r in manifest and manifest[r]["sha256"] != sha256(p)]
        size = sum(p.stat().st_size for p in local.values()) / 1e6
        print(f"cache: {media_cache()}  files: {len(local)}  {size:.1f} MB")
        print(f"manifest entries: {len(manifest)}")
        for title, rows in (("not pushed", new), ("changed locally", changed), ("not pulled", missing)):
            print(f"{title}: {len(rows)}")
            for r in rows[:20]:
                print("  " + r)
        return 0
    kind, base = remote_spec()
    if a.action == "push":
        done = refused = 0
        for rel, p in sorted(local.items()):
            digest = sha256(p)
            if rel in manifest and manifest[rel]["sha256"] == digest:
                continue
            if digest in versions.get(rel, ()):
                continue  # an older version than the shared one: pull updates it
            if rel in manifest and rel.startswith(("refs/", "devlog/")):
                refused += 1
                print(f"NOT PUSHED {rel}: another file has this name. Register yours under a new id (gk ref add).")
                continue
            if not remote_copy(kind, base, rel, p, up=True):
                print(f"FAIL {rel}")
                continue
            append_jsonl(MANIFEST, {"path": rel, "sha256": digest, "size": p.stat().st_size, "by": who(), "at": now()})
            done += 1
        print(f"pushed {done} file(s)" + (f", {refused} NOT pushed (name taken)" if refused else "") + ". Commit design/media.jsonl.")
        return 1 if refused else 0
    done = failed = kept = 0
    for rel, row in sorted(manifest.items()):
        p = media_cache() / rel
        if p.exists():
            digest = sha256(p)
            if digest == row["sha256"]:
                continue
            if digest not in versions[rel]:
                kept += 1
                print(f"KEPT {rel}: your file differs from the shared one and was never pushed.")
                continue
        if remote_copy(kind, base, rel, p, up=False):
            done += 1
        else:
            failed += 1
            print(f"FAIL {rel}")
    print(f"pulled {done} file(s)" + (f", kept {kept} local file(s) that differ" if kept else "")
          + (f", {failed} failed" if failed else ""))
    return 1 if failed else 0


def cmd_ref(a: argparse.Namespace) -> int:
    ledger = DESIGN / "refs" / f"{a.section}.jsonl"
    rows = read_jsonl(ledger, "id")
    if a.action == "list":
        for r in rows.values():
            print(f"{r['id']:<24} {r['state']:<10} {r.get('kind', ''):<6} {r.get('file') or r.get('url', '')}"
                  + (f"  -- {r['reason']}" if r.get("reason") else ""))
        return 0
    if a.action == "set":
        if a.id not in rows:
            sys.exit(f"No reference '{a.id}' in {ledger.name}. Known: {', '.join(rows) or 'none'}")
        if a.state == "rejected" and not a.reason:
            sys.exit("A rejection needs --reason with concrete evidence (what is wrong in the take).")
        row = dict(rows[a.id], state=a.state, decided_by=who(), decided_at=now())
        if a.reason:
            row["reason"] = a.reason
        append_jsonl(ledger, row)
        print(f"{a.id} -> {a.state}")
        return 0
    if a.action == "tag":
        missing = [i for i in a.ids if i not in rows]
        if missing:
            sys.exit(f"No reference {', '.join(missing)} in {ledger.name}.")
        for i in a.ids:
            append_jsonl(ledger, dict(rows[i], entity=a.entity))
        print(f"{len(a.ids)} reference(s) -> compendium entry '{a.entity}'")
        return 0
    # add
    if a.id in rows:
        sys.exit(f"Reference id '{a.id}' already exists. Ids are stable; pick a new one (e.g. {a.id}-v2).")
    row: dict = {"id": a.id, "state": a.state, "kind": a.kind, "by": who(), "at": now()}
    if a.source.startswith(("http://", "https://")):
        row["url"] = a.source
        row["kind"] = a.kind if a.kind != "auto" else "link"
    else:
        src = Path(a.source)
        rel = into_media(src, f"refs/{a.section}", a.id)
        row["file"] = rel
        if a.kind == "auto":
            ext = src.suffix.lower()
            row["kind"] = ("image" if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif") else
                           "video" if ext in (".mp4", ".webm", ".mov") else
                           "audio" if ext in (".wav", ".ogg", ".mp3") else "file")
    for k in ("caption", "prompt", "provider", "model", "parent", "job", "entity"):
        if getattr(a, k):
            row[k] = getattr(a, k)
    append_jsonl(ledger, row)
    print(f"added {a.id} ({row['kind']}, {a.state}) to {ledger.relative_to(ROOT).as_posix()}")
    return 0


def cmd_snapshot(a: argparse.Namespace) -> int:
    src = Path(a.file)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    rel = into_media(src, f"devlog/{a.issue}", f"{a.stage}-{stamp}")
    append_jsonl(DESIGN / "devlog" / f"{a.issue}.jsonl", {
        "id": f"{a.stage}-{stamp}", "issue": a.issue, "stage": a.stage, "file": rel, "note": a.note,
        "section": a.section or "", "by": who(), "at": now()})
    print(f"devlog #{a.issue} {a.stage}: {rel}")
    return 0


def gdd_server() -> tuple[int, int]:
    """Port of this folder's GDD server and how many pages it has open. Starts it, or replaces one that runs old code."""
    import gdd_serve

    is_main = main_checkout().resolve() == ROOT
    if is_main and gdd_serve.is_old(gdd_serve.PORT):
        print(f"Port {gdd_serve.PORT} has a GDD server from before each folder had its own. "
              "It may show another folder: stop that gdd_serve.py, then rerun.")
    found = gdd_serve.find()
    if found and not found[1].get("stale"):
        return found[0], found[1].get("tabs", 0)
    if found:  # it stops after the ping; the new one takes its port, so an open page finds it again
        port = found[0]
        for _ in range(30):
            if gdd_serve.is_free(port):
                break
            time.sleep(0.1)
        else:
            sys.exit(f"The old GDD server on port {port} did not stop. Rerun in a moment.")
    else:
        port = gdd_serve.free_port(is_main)
    flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
    # Not started in ROOT: Windows cannot remove a worktree that a process has as its folder.
    subprocess.Popen([sys.executable, str(Path(__file__).resolve().parent / "gdd_serve.py"), str(port)], cwd=main_checkout(),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                     creationflags=flags, start_new_session=os.name != "nt")
    deadline = time.time() + 5  # a page left open reconnects by itself within a few seconds
    up = False
    while time.time() < deadline:
        state = gdd_serve.ping(port)
        up = up or gdd_serve.serves(state, ROOT)
        if up and state and state.get("tabs", 0) > 0:
            return port, state["tabs"]
        time.sleep(0.2)
    if not up:
        sys.exit(f"The GDD server did not start on port {port}. See why: uv run tools/gk.py gdd serve")
    return port, 0


def cmd_gdd(a: argparse.Namespace) -> int:
    sys.path.insert(0, str(Path(__file__).parent))
    import gdd_site
    import gdd_serve
    if a.action == "now":
        import gdd_now
        print(gdd_now.as_text(gdd_now.gather(gdd_site.load(ROOT, use_gh=not a.offline))))
        return 0
    if a.action == "serve":
        gdd_site.build(ROOT, media_cache(), use_gh=not a.offline)
        found = gdd_serve.find()
        if found and not found[1].get("stale"):
            print(f"already served at http://127.0.0.1:{found[0]}/")
            return 0
        port = gdd_serve.free_port(main_checkout().resolve() == ROOT)
        print(f"GDD page with voting at http://127.0.0.1:{port}/ (Ctrl+C stops)")
        gdd_serve.main(port)
        return 0
    out = gdd_site.build(ROOT, media_cache(), use_gh=not a.offline)
    print(f"built {out}")
    if a.action == "open":
        port, tabs = gdd_server()
        url = f"http://127.0.0.1:{port}/"
        if main_checkout().resolve() != ROOT:
            print(f"this is the page of the worktree {ROOT.name}: it shows and votes on this folder's files")
        if tabs > 0:
            print(f"refreshed the open page at {url}")
            return 0
        webbrowser.open(url)
        print(f"opened {url} (vote on takes in the page; votes go to the reference ledgers)")
    return 0


def cmd_editor(a: argparse.Namespace) -> int:
    """Open the Godot editor on this checkout, with the MCP plugin's ports set when it is installed."""
    godot = need_godot()
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    log = open(WORK / "logs" / "editor.log", "w", encoding="utf-8")
    subprocess.Popen([godot, "--path", str(GAME), "--editor"], stdout=log, stderr=subprocess.STDOUT, env=godot_env())
    note = f"  MCP port {gdai_ports()[0]}" if GDAI.exists() else ""
    print(f"editor launched{note}  log: {WORK / 'logs' / 'editor.log'}")
    return 0


def cmd_gdai(a: argparse.Namespace) -> int:
    """Install the optional, separately licensed GDAI MCP plugin for this person only."""
    if a.action == "install":
        src = Path(a.zip)
        if not src.exists():
            sys.exit(f"No such file: {src}")
        with zipfile.ZipFile(src) as z:
            names = [n for n in z.namelist() if "addons/gdai-mcp-plugin-godot/" in n and not n.endswith("/")]
            if not names:
                sys.exit("That zip does not contain addons/gdai-mcp-plugin-godot/.")
            if GDAI.exists():
                shutil.rmtree(GDAI)
            for n in names:
                rel = n.split("addons/gdai-mcp-plugin-godot/", 1)[1]
                dest = GDAI / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(n))
    if not GDAI.exists():
        sys.exit("Plugin not installed. Run: gk gdai install <path to gdai-mcp-plugin-godot zip>")
    (GAME / "override.cfg").write_text(
        '[editor_plugins]\n\nenabled=PackedStringArray("res://addons/gut/plugin.cfg", '
        '"res://addons/gdai-mcp-plugin-godot/plugin.cfg")\n', encoding="utf-8")
    mcp_port, runtime_port = gdai_ports()
    user_dir = godot_user_dir()
    user_dir.mkdir(parents=True, exist_ok=True)
    conf_file = user_dir / "gdai_mcp_project_config.json"
    conf = json.loads(conf_file.read_text(encoding="utf-8")) if conf_file.exists() else {}
    conf.update({"GDAI_MCP_SERVER_PORT": str(mcp_port), "GDAI_RUNTIME_SERVER_PORT": str(runtime_port)})
    conf_file.write_text(json.dumps(conf, indent=2), encoding="utf-8")
    set_mcp_server("gdai-mcp", {
        "command": "uv", "args": ["run", (GDAI / "gdai_mcp_server.py").as_posix()],
        "env": {"GDAI_MCP_SERVER_PORT": str(gdai_ports()[0])}})
    print(f"plugin: {GDAI}")
    print("enabled through game/override.cfg, MCP server in .mcp.json (both local, not in git)")
    print(f"ports: {gdai_ports()[0]} (editor), {gdai_ports()[1]} (running game)")
    print("Open the editor with `gk editor`, then restart Claude Code so it picks up .mcp.json.")
    return 0


def cmd_blender(a: argparse.Namespace) -> int:
    blender = find_blender(load_env())
    if not blender:
        sys.exit("Blender not found. Set BLENDER=<path> in .env.")
    script = ROOT / "tools" / "blender" / f"{a.script}.py"
    if not script.exists():
        sys.exit(f"No such script: {script}. Available: "
                 + ", ".join(p.stem for p in (ROOT / 'tools' / 'blender').glob('*.py')))
    r = subprocess.run([blender, "--background", "--factory-startup", "--python", str(script), "--"] + a.args,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [l for l in r.stdout.splitlines() if l.startswith("GK ")]
    print("\n".join(l[3:] for l in lines) if lines else (r.stdout[-2000:] + r.stderr[-2000:]))
    return 0 if lines else 1


def open_editor(path: Path, editor: str) -> None:
    """Open `path` in an image editor and return when the person is done with it."""
    env = load_env()
    krita = find_krita(env) if editor in ("krita", "auto") else None
    if editor == "krita" and not krita:
        sys.exit("Krita not found. Install it, or set KRITA=<path> in .env, or use --editor default.")
    system = platform.system()
    if krita:
        cmd = [krita, "--nosplash", str(path)]
    elif system == "Windows" and editor in ("paint", "auto"):
        cmd = ["mspaint", str(path)]
    elif system == "Windows":
        cmd = ["cmd", "/c", "start", "", str(path)]
    elif system == "Darwin":
        cmd = ["open", "-W", str(path)]
    else:
        cmd = ["xdg-open", str(path)]
    before = path.stat().st_mtime
    start = dt.datetime.now()
    slow = " Krita can take 30 s to open the first time." if "krita" in Path(cmd[0]).stem.lower() else ""
    print(f"opened {path} in {Path(cmd[0]).stem}.{slow} Draw on it, save (same file, PNG), close the editor.",
          flush=True)
    subprocess.run(cmd)
    if (dt.datetime.now() - start).total_seconds() > 5 or path.stat().st_mtime != before:
        return
    # The editor returned at once (handed over to a running instance, or does not block).
    if sys.stdin.isatty():
        try:
            input("Press Enter when the file is saved...")
            return
        except EOFError:  # no console (Claude Code's shell): watch the file instead
            pass
    print("waiting for the file to be saved...", flush=True)
    import time
    while path.stat().st_mtime == before:
        time.sleep(1)
    last = path.stat().st_mtime
    while True:  # wait until saves stop for 5 s
        time.sleep(5)
        if path.stat().st_mtime == last:
            return
        last = path.stat().st_mtime


def cmd_markup(a: argparse.Namespace) -> int:
    """Let a person draw on an image, then crop out what they marked."""
    sys.path.insert(0, str(Path(__file__).parent))
    import markup
    from PIL import Image
    if a.diff:
        if not a.marked:
            sys.exit("markup --diff needs <original> <marked>")
        original, marked = Path(a.image), Path(a.marked)
        for f in (original, marked):
            if not f.exists():
                sys.exit(f"No such file: {f}")
        out = marked.resolve().parent / f"{marked.stem}-markup"
    else:
        src = Path(a.image)
        if not src.exists():
            sys.exit(f"No such file: {src}")
        stamp = dt.datetime.now().strftime("%m%d-%H%M%S")
        out = WORK / "markup" / f"{src.stem}-{stamp}"
        out.mkdir(parents=True, exist_ok=True)
        original, marked = out / "original.png", out / "marked.png"
        Image.open(src).convert("RGB").save(original)
        shutil.copy(original, marked)
        open_editor(marked, a.editor)
    regions = markup.diff(original, marked, out)
    if not regions:
        print(f"no marks found ({marked} matches {original})")
        return 1
    print(f"overview: {out / 'overview.png'}")
    for r in regions:
        x, y, w, h = r["box"]
        print(f"mark {r['n']}: x={x} y={y} w={w} h={h}  {r['crop']}  (clean: {r['clean'].name})")
    return 0


def cmd_blender_mcp(a: argparse.Namespace) -> int:
    """Install and enable the optional Blender MCP addon in this person's Blender, and add the server."""
    blender = find_blender(load_env())
    if not blender:
        sys.exit("Blender not found. Set BLENDER=<path> in .env.")
    import urllib.request
    url = f"https://raw.githubusercontent.com/ahujasid/blender-mcp/{BLENDER_MCP_COMMIT}/addon.py"
    dest = WORK / "blender-mcp" / "blender_mcp.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=60) as r:
        data = r.read()
    if hashlib.sha256(data).hexdigest() != BLENDER_MCP_SHA256:
        sys.exit(f"addon.py at {BLENDER_MCP_COMMIT[:8]} does not match the pinned hash. Not installed.")
    dest.write_bytes(data)
    expr = ("import bpy, addon_utils\n"
            f"bpy.ops.preferences.addon_install(filepath={str(dest)!r}, overwrite=True)\n"
            "bpy.ops.preferences.addon_enable(module='blender_mcp')\n"
            "bpy.ops.wm.save_userpref()\n"
            "print('GK enabled' if addon_utils.check('blender_mcp')[1] else 'GK not enabled')\n")
    r = subprocess.run([blender, "--background", "--python-expr", expr],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "GK enabled" not in r.stdout:
        print(r.stdout[-2000:] + r.stderr[-2000:])
        sys.exit("Blender did not enable the addon (output above).")
    set_mcp_server("blender", {"command": "uvx", "args": [BLENDER_MCP_SERVER],
                               "env": {"DISABLE_TELEMETRY": "true"}})
    print(f"addon: blender_mcp ({BLENDER_MCP_COMMIT[:8]}) installed and enabled in {blender}")
    print(f"MCP server: blender (uvx {BLENDER_MCP_SERVER}) in .mcp.json (local, not in git)")
    print("Open Blender: the server starts by itself (N panel > MCP for Blender > Start MCP Server if not).")
    print("Then restart Claude Code so it picks up .mcp.json.")
    return 0


# ----------------------------------------------------------------- cli

def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="gk", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="check tools, paths and keys").set_defaults(fn=cmd_doctor)
    sub.add_parser("setup", help="first-time setup on this machine").set_defaults(fn=cmd_setup)
    sub.add_parser("import", help="Godot import pass (needed in a fresh checkout or worktree)").set_defaults(fn=cmd_import)
    s = sub.add_parser("test", help="run the GUT suite, or one test file")
    s.add_argument("file", nargs="?")
    s.add_argument("--timeout", type=int, default=300)
    s.set_defaults(fn=cmd_test)
    sub.add_parser("check", help="parse and type check all GDScript").set_defaults(fn=cmd_check)
    s = sub.add_parser("run", help="open a scene in a live window (for humans)")
    s.add_argument("scene", nargs="?")
    s.add_argument("args", nargs="*", help="user args passed to the scene, after --")
    s.set_defaults(fn=cmd_run)
    s = sub.add_parser("capture", help="record a scene: stills, contact sheet, clip, audio")
    s.add_argument("scene")
    s.add_argument("--seconds", type=float, default=3.0)
    s.add_argument("--fps", type=int, default=30)
    s.add_argument("--stills", type=int, default=6)
    s.add_argument("--size", default="1280x720")
    s.add_argument("--name")
    s.add_argument("--out")
    s.add_argument("--keep-frames", action="store_true")
    s.add_argument("args", nargs="*", help="user args passed to the scene, after --")
    s.set_defaults(fn=cmd_capture)
    sub.add_parser("labels", help="create the gamekit label set on GitHub").set_defaults(fn=cmd_labels)
    s = sub.add_parser("worktree", help="task worktrees on a short path")
    s.add_argument("action", choices=["add", "remove", "list"])
    s.add_argument("issue", nargs="?")
    s.add_argument("slug", nargs="?")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_worktree)
    s = sub.add_parser("media", help="sync GDD media with the shared remote")
    s.add_argument("action", choices=["status", "push", "pull"])
    s.set_defaults(fn=cmd_media)
    s = sub.add_parser("ref", help="reference ledger for a GDD section")
    rs = s.add_subparsers(dest="action", required=True)
    r = rs.add_parser("add")
    r.add_argument("section")
    r.add_argument("id")
    r.add_argument("source", help="file path or URL")
    r.add_argument("--state", choices=STATES, default="candidate")
    r.add_argument("--kind", default="auto")
    for k in ("caption", "prompt", "provider", "model", "parent", "job"):
        r.add_argument("--" + k)
    r.add_argument("--entity", help="compendium entry slug (design/compendium/<slug>.md) this reference belongs to")
    r = rs.add_parser("tag", help="file references under a compendium entry")
    r.add_argument("section")
    r.add_argument("entity")
    r.add_argument("ids", nargs="+")
    r = rs.add_parser("set")
    r.add_argument("section")
    r.add_argument("id")
    r.add_argument("state", choices=STATES)
    r.add_argument("--reason")
    r = rs.add_parser("list")
    r.add_argument("section")
    s.set_defaults(fn=cmd_ref)
    s = sub.add_parser("snapshot", help="add a before/during/after capture to an issue's devlog")
    s.add_argument("issue")
    s.add_argument("stage", choices=STAGES)
    s.add_argument("file")
    s.add_argument("--note", required=True)
    s.add_argument("--section")
    s.set_defaults(fn=cmd_snapshot)
    s = sub.add_parser("gdd", help="build (and open) the interactive GDD page")
    s.add_argument("action", choices=["build", "open", "serve", "now"], help="now: what waits for a person, is being built and comes next, as text")
    s.add_argument("--offline", action="store_true", help="skip GitHub issue lookup")
    s.set_defaults(fn=cmd_gdd)
    sub.add_parser("editor", help="open the Godot editor on this checkout").set_defaults(fn=cmd_editor)
    s = sub.add_parser("gdai", help="optional Godot MCP plugin (own licence per person)")
    s.add_argument("action", choices=["install", "configure"])
    s.add_argument("zip", nargs="?")
    s.set_defaults(fn=cmd_gdai)
    s = sub.add_parser("blender", help="run a headless Blender script from tools/blender")
    s.add_argument("script")
    s.add_argument("args", nargs="*")
    s.set_defaults(fn=cmd_blender)
    s = sub.add_parser("blender-mcp", help="optional Blender MCP: install and enable the addon, add the server")
    s.add_argument("action", choices=["install"])
    s.set_defaults(fn=cmd_blender_mcp)
    s = sub.add_parser("markup", help="draw on an image in Krita/Paint, then crop out the marks")
    s.add_argument("image", help="image to mark up; with --diff: the original")
    s.add_argument("marked", nargs="?", help="with --diff: the marked copy")
    s.add_argument("--diff", action="store_true", help="diff a copy marked elsewhere against the original")
    s.add_argument("--editor", choices=["auto", "krita", "paint", "default"], default="auto")
    s.set_defaults(fn=cmd_markup)

    argv = sys.argv[1:]
    extra: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1:]
    a = p.parse_args(argv)
    if hasattr(a, "args"):
        a.args = list(a.args) + extra
    if a.cmd == "gdai" and a.action == "install" and not a.zip:
        p.error("gdai install needs the path to the plugin zip")
    if a.cmd == "worktree" and a.action != "list" and not (a.issue and a.slug):
        p.error("worktree add/remove needs <issue> <slug>")
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
