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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import away  # noqa: E402
import cost  # noqa: E402
import feedback  # noqa: E402
import gdd_hood  # noqa: E402
import kit  # noqa: E402
import landing  # noqa: E402
import patch  # noqa: E402
import publish  # noqa: E402
import playtest  # noqa: E402
import release  # noqa: E402
import rough  # noqa: E402
import trace_refs  # noqa: E402
import brief_check  # noqa: E402
import turns  # noqa: E402
import sessions  # noqa: E402
import stale  # noqa: E402
import suite  # noqa: E402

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
    ("in-progress", "f9d0c4", "Claimed, see claim comment"),
    ("blocked", "000000", "Say what blocks it in a comment"),
    ("play", "d4c5f9", "Landed; the director judges its sound, feel or fun"),
    ("director", "e4e669", "A decision only the director makes (design/direction.md)"),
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


def checkouts() -> list[Path]:
    """The main checkout and every worktree."""
    listed = sh(["git", "worktree", "list", "--porcelain"]).stdout.splitlines()
    return [Path(line.removeprefix("worktree ")) for line in listed if line.startswith("worktree ")] or [ROOT]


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
    return kit.title(ROOT)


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


def on_screen() -> list[str]:
    """Arguments that open a Godot window on the screen this person set (GODOT_SCREEN in .env, 1 is the first).
    A session's window is silent: several at once are loud; recordings still get their sound."""
    screen = load_env().get("GODOT_SCREEN", "").strip()
    quiet = ["--audio-driver", "Dummy"] if is_silent() else []
    return quiet + (["--screen", str(int(screen) - 1)] if screen.isdigit() and int(screen) > 0 else [])


def is_silent() -> bool:
    return bool(os.environ.get("CLAUDECODE")) and not os.environ.get("GK_SOUND")


def run_godot(args: list[str], name: str, timeout: int = 600, headless: bool = True) -> tuple[Path, list[str]]:
    """Run Godot with all output in a log file. Judge by the log, never the exit code."""
    godot = need_godot()
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    log = WORK / "logs" / f"{name}.log"
    cmd = [godot, "--path", str(GAME)] + (["--headless"] if headless else on_screen()) + args
    with open(log, "w", encoding="utf-8", errors="replace") as fh:
        try:
            if "--verbose" in args:
                suite.run_without_loads(cmd, fh, timeout, godot_env())
            else:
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
    add("herdr", sessions.has_program(), "opens a session for each ticket" if sessions.has_program()
        else "needed for /coordinator: https://herdr.dev. Without it: one session, one ticket at a time", required=False)
    level = kit.load(ROOT)["real_level"]
    add("the real level", bool(level["holds"]), level["name"] if level["holds"] else "not named yet: kit.json, real_level, once the game has one", required=False)
    for key, what in (("FAL_KEY", "fal.ai: pictures, models, voices, sounds, video. Without it: found or own material"), ("ELEVENLABS_API_KEY", "ElevenLabs audio")):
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


def shrink_pictures() -> bool:
    """Has tools/textures.py put right how new pictures are stored. True: it changed something."""
    r = sh(["uv", "run", str(ROOT / "tools/textures.py")])
    said = [line for line in (r.stdout + r.stderr).splitlines() if line.strip()]
    if r.returncode:
        print("pictures not looked at:\n" + "\n".join(said[-5:]))
        return False
    changed = [line for line in said if line != "pictures ok" and not line.startswith("the same picture")]
    for line in said if len(said) < 12 else said[:10] + [f"... {len(said) - 10} more"]:
        print("  " + line)
    return bool(changed)


def cmd_import(a: argparse.Namespace) -> int:
    log, errors = run_godot(["--import"], "import")
    if not os.environ.get("CI") and shrink_pictures():  # after it: Godot writes the settings of a new file, and takes the pictures out of a glb
        log, errors = run_godot(["--import"], "import")
    if any("Unrecognized UID" in line for line in errors):  # a file is gone, and what was imported before still named it. A real fault comes again
        log, errors = run_godot(["--import"], "import")
    cache = GAME / ".godot/global_script_class_cache.cfg"
    if not cache.exists():
        errors.append("class cache was not written")
    return report(log, errors, "import ok")


def import_if_stale() -> bool:
    """Before a person plays: the game does not find new classes and assets itself. False: the import failed."""
    why = stale.reasons(GAME)
    if not why:
        return True
    print(f"importing first, Godot has not seen {len(why)} change(s): {', '.join(why[:3])}{' ...' if len(why) > 3 else ''}", flush=True)
    return cmd_import(argparse.Namespace()) == 0


def failures(log: str) -> list[str]:
    """The failing tests of a GUT log with their file and what was wrong, from its summary; without one (it crashed), every line that failed."""
    plain = re.sub(r"\x1b\[[0-9;]*m", "", log)
    if "= Run Summary" not in plain:
        return [line.strip() for line in plain.splitlines() if "[Failed]" in line or "FAILED:" in line]
    out: list[str] = []
    file, test, on = "", "", False
    for line in plain.split("= Run Summary", 1)[1].split("\nTotals", 1)[0].splitlines():
        if line.startswith("res://"):
            file = line.strip()
        elif line.startswith("- "):
            test, on = line[2:].strip(), False
        elif "[Failed]" in line:
            on = True
            out.append(f"{file} {test}: {line.split('[Failed]:', 1)[-1].strip()}")
        elif on and re.match(r"\s+(\[\d+\]|at line)", line):
            out.append("    " + line.strip())
        elif line.strip():
            on = False
    return out


def cmd_test(a: argparse.Namespace) -> int:
    """One file, the unit tests, the tool tests, or everything with the types. Everything is written on the commit."""
    if a.tools:
        return tool_tests()
    if a.file or a.unit:
        return run_tests(a)[0]
    shared = main_checkout() / ".gk"
    commit, why = ("", "") if os.environ.get("CI") else landing.commit_to_judge(ROOT)
    if why:
        print(f"this run will not count for a merge: {why}", flush=True)
    code, summary = run_tests(a)
    with ThreadPoolExecutor(2) as pool:
        types, tools = pool.submit(cmd_check, a), pool.submit(tool_tests)
    for name, more in (("types", types.result()), ("tool tests", tools.result())):
        code = code or more
        summary += f", {name} {'red' if more else 'ok'}"
    if commit and not landing.unchanged(ROOT, commit):
        print("this run does not count for a merge: files changed while it ran")
    elif commit:
        landing.keep(shared, commit, code == 0, summary)
        sent = landing.send(ROOT, shared, commit)
        print(f"written on commit {commit[:7]}" if sent else f"kept for commit {commit[:7]}, `gk land` writes it on GitHub after the push")
    return code


def tool_tests() -> int:
    """Every tools/test_*.py in a process of its own."""
    files = sorted((ROOT / "tools").glob("test_*.py"))
    with ThreadPoolExecutor(max(4, min(8, (os.cpu_count() or 4) // 2))) as pool:
        done = list(pool.map(lambda f: sh(["uv", "run", str(f)]), files))
    red = [(f, r) for f, r in zip(files, done) if r.returncode]
    for f, r in red:
        print(f"FAIL {f.name}\n{(r.stdout + r.stderr)[-3000:]}")
    print(f"tool tests: {len(files) - len(red)} of {len(files)} files ok")
    return 1 if red or not files else 0


def run_tests(a: argparse.Namespace) -> tuple[int, str]:
    """(exit code, the result in a line)."""
    if a.file:
        f = a.file.replace("\\", "/")
        f = f.split("game/", 1)[-1] if "game/" in f else f
        shards = [[f if f.startswith("res://") else "res://" + f]] * a.times
    else:
        files = suite.test_files(folder="test/unit" if a.unit else "test")
        count = max(2, min(4, (os.cpu_count() or 2) // 2))
        shards = [["res://" + f for f in hand] for hand in suite.deal(files, suite.known_times(), count) if hand]
    reports = [WORK / "logs" / f"times-{i + 1}.xml" for i in range(len(shards))]
    for old in (WORK / "logs").glob("times-*.xml"):
        old.unlink()

    def run(i: int) -> tuple[Path, list[str]]:
        # The empty -gconfig keeps .gutconfig.json from adding every test directory.
        # --fixed-fps: the game clock runs as fast as the computer can, one 60th of a second per frame, instead of in real time.
        # --verbose: names what is still in use at exit. That is red now and then, and cannot be asked for afterwards.
        args = ["--verbose", "--fixed-fps", "60", "-s", "addons/gut/gut_cmdln.gd", "-gexit", "-gconfig=",
                "-gpre_run_script=res://test/support/gut_hook.gd",
                "-gpost_run_script=res://test/support/gut_last.gd", f"-gjunit_xml_file={reports[i].as_posix()}",
                "-gtest=" + ",".join(shards[i])]
        with turns.turn(main_checkout() / ".gk", lambda line: print(line, flush=True)):
            return run_godot(args, "test" if len(shards) == 1 else f"test-{i + 1}", timeout=a.timeout)

    with ThreadPoolExecutor(min(len(shards), 4)) as pool:
        runs = list(pool.map(run, range(len(shards))))
    totals: dict[str, int] = {}
    failed: list[str] = []
    errors: list[str] = []
    left: list[str] = []
    passed = True
    for log, found_errors in runs:
        text = log.read_text(encoding="utf-8", errors="replace")
        for name, n in re.findall(r"^(Scripts|Tests|Passing Tests|Failing Tests|Asserts|Risky/Pending)\s+(\d+)", text, re.M):
            totals[name] = totals.get(name, 0) + int(n)
        failed += failures(text)
        errors += found_errors
        left += suite.left_at_exit(text)
        passed = passed and "All tests passed" in text
    scripts = sum(len(shard) for shard in shards)
    if totals.get("Scripts", 0) != scripts:
        errors.append(f"{totals.get('Scripts', 0)} of {scripts} test files ran")
    for name, n in totals.items():
        print(f"{name:<16}{n}")
    spent = [suite.measured([r]) if r.exists() else [] for r in reports]
    if not a.file:
        print(f"{'Seconds':<16}{', '.join(f'{sum(s for _, s in files):.0f}' for files in spent)} (each process)")
        errors += suite.miscounted(files, [f for spent_by in spent for f, _ in spent_by])
        slowest = sorted((row for rows in spent for row in rows), key=lambda row: -row[1])[:5]
        print(f"{'Slowest':<16}{', '.join(f'{Path(f).stem} {s:.0f}' for f, s in slowest)}")
    summary = f"{totals.get('Passing Tests', 0)} of {totals.get('Tests', 0)} tests, {totals.get('Scripts', 0)} of {scripts} files"
    for l in failed[:30]:
        print("  " + l[:300])
    logs = ", ".join(str(log) for log, _ in runs)
    if a.times > 1:
        green = [not e and "All tests passed" in log.read_text(encoding="utf-8", errors="replace") for log, e in runs]
        print(f"{sum(green)} of {len(green)} runs green")
    if passed and not errors:
        if a.save_times:
            suite.save({f: s for files in spent for f, s in files})
        if not a.file and not a.unit:
            gdd_hood.keep(WORK, "test", {"suite_s": round(sum(s for by in spent for _, s in by)), "tests": totals.get("Tests", 0)})
        print(f"tests ok  log: {logs}")
        return 0, summary
    print(f"TESTS FAILED  log: {logs}")
    for e in errors[:15]:
        print("  " + e[:300])
    for one in left[:30]:
        print("    " + one[:300])
    return 1, summary


def cmd_land(a: argparse.Namespace) -> int:
    shared = main_checkout() / ".gk"
    try:
        landing.land(ROOT, shared, lambda line: print(line, flush=True))
        code = 0
    except landing.No as e:
        print(f"NOT MERGED: {e}")
        code = 1
    cmd_minutes(a)
    return code


def cmd_minutes(a: argparse.Namespace) -> int:
    try:
        print(landing.minutes_line(landing.minutes(ROOT, main_checkout() / ".gk")))
        return 0
    except landing.No as e:
        print(f"CI minutes: not known, {e}")
        return 1


def cmd_check(a: argparse.Namespace) -> int:
    """Parse and type check every script by loading it in a headless run."""
    with turns.turn(main_checkout() / ".gk", lambda line: print(line, flush=True)):
        log, errors = run_godot(["-s", "res://tools/check_scripts.gd"], "check", timeout=180)
    text = log.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"GK_CHECK scripts=(\d+) failed=(\d+)", text)
    if not m:
        errors.append("check script did not finish")
    elif int(m.group(2)):
        errors.append(f"{m.group(2)} script(s) failed to load")
    errors += ledger_errors()
    return report(log, errors, f"check ok ({m.group(1) if m else '?'} scripts)")


def release_gk() -> release.Gk:
    return release.Gk(ROOT, GAME, load_env(), need_godot, on_screen, run_godot, import_if_stale, main_checkout() / ".gk")


def cmd_release(a: argparse.Namespace) -> int:
    if a.rough:
        if not import_if_stale():
            return 1
        rough.show(release_gk(), main_checkout() / ".gk")
        return 0
    return release.main(a.version, release_gk(), a.rough_ok)


def res_path(scene: str) -> str:
    s = scene.replace("\\", "/")
    if s.startswith("res://"):
        return s
    return "res://" + (s.split("game/", 1)[-1] if "game/" in s else s)


def for_a_person(argv: list[str]) -> list[str]:
    """`gk run` with somebody at the keys is a playtest: sound, F11 and F12, and what they say is kept."""
    before = argv[:argv.index("--")] if "--" in argv else argv
    if argv[:1] != ["run"] or "-h" in before or "--help" in before or any(x.split("=")[0] == "--gpu" for x in before) or (os.environ.get("CLAUDECODE") and "--sound" not in before):
        return argv
    keep = [x for x in before[1:] if x != "--sound"]
    return ["playtest"] + ([] if shutil.which("ffmpeg") else ["--no-record"]) + keep + argv[len(before):]


def cmd_run(a: argparse.Namespace) -> int:
    """A silent window of a session's own. Returns immediately. Whoever plays gets a playtest instead (for_a_person)."""
    godot = need_godot()
    if not import_if_stale():
        return 1
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    log = open(WORK / "logs" / "run.log", "w", encoding="utf-8")
    cmd = [godot, "--path", str(GAME)] + on_screen() + (["--gpu-index", str(a.gpu)] if a.gpu is not None else []) + ([res_path(a.scene)] if a.scene else []) + (["--"] + a.args if a.args else [])
    subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=godot_env())
    print(f"launched {a.scene or 'main scene'} without sound or comment keys (for the director: gk playtest)  log: {WORK / 'logs' / 'run.log'}")
    return 0


def play_and_read(scene: list[str]) -> str:
    """The log of a scene that measures something and closes by itself, in a window, while no tests run."""
    with turns.alone(main_checkout() / ".gk", lambda line: print(line, flush=True)):
        log, errors = run_godot([res_path(scene[0]), "--", *scene[1:]], "hood", timeout=180, headless=False)
    if errors:
        print(f"it says {len(errors)} errors, log: {log}\n  " + "\n  ".join(e[:300] for e in errors[:5]))
    return log.read_text(encoding="utf-8", errors="replace")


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
        sh(["git", "fetch", "-q", "origin", "main"], cwd=main)
        ahead = sh(["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"], cwd=main).returncode  # commits there that nobody pushed: keep them
        r = sh(["git", "worktree", "add", "--no-track", str(path), "-b", branch, "HEAD" if ahead else "origin/main"], cwd=main)
        if r.returncode:
            print(r.stderr.strip())
            return 1
        cache = main / "game" / ".godot"
        if cache.exists():
            shutil.copytree(cache, path / "game" / ".godot", dirs_exist_ok=True)
        sessions.note_session(path)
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


def cmd_who(a: argparse.Namespace) -> int:
    text = sessions.who(main_checkout())
    if text or not a.quiet:
        print(text or "No session of this game runs in herdr.")
    return 0


def cmd_coordinator(a: argparse.Namespace) -> int:
    main = main_checkout()
    if a.wait or a.read:
        if not sessions.has_program():
            print("\n".join(sessions.missing()))
            return 1
        print(sessions.wait(a.wait) if a.wait else sessions.read(a.read))
        return 0
    if a.told:
        sessions.knows(main, who(), now=True)
        print("noted, it is not asked again on this computer")
        return 0
    try:
        print(sessions.coordinate(main))
        code = 0
    except RuntimeError as e:
        print(e)
        code = 1
    if not sessions.knows(main, who()):
        print("FIRST TIME for this person: ask whether they know this way of working or want it explained (coordinator skill, 'The first time')")
    return code


def cmd_away(a: argparse.Namespace) -> int:
    note = main_checkout() / ".gk" / "leaving"
    try:
        if a.leaving:
            away.leaving(note)
        if a.wait:
            away.wait(a.wait == "away", lambda: away.look(note))
        print(away.report(away.look(note)))
    except RuntimeError as e:
        print(e)
        return 1
    return 0


def cmd_build(a: argparse.Namespace) -> int:
    try:
        if a.finish:
            print(sessions.finish(main_checkout(), a.issue))
        else:
            env = load_env()
            running = sessions.builders(main_checkout())
            limit = away.limit(sessions.builder_limit(env), env, len(running), away.verdict(away.look(main_checkout() / ".gk" / "leaving"))[0], away.free_gb())
            print(sessions.build(main_checkout(), a.issue, a.prompt or f"/implement {a.issue}", limit, a.effort, a.model))
    except RuntimeError as e:
        print(e)
        return 1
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


def judge_of(row: dict) -> str:
    """Who gave the verdict on a take: `director`, `ai`, or nobody yet.

    Rows from an older gamekit do not say. They count as the director's, except the agent's own checks."""
    if row.get("state") == "candidate":
        return ""
    return row.get("judge") or ("ai" if str(row.get("reason", "")).startswith("Agent check") else "director")


def cmd_ref(a: argparse.Namespace) -> int:
    ledger = DESIGN / "refs" / f"{a.section}.jsonl"
    rows = read_jsonl(ledger, "id")
    if a.action == "list":
        for r in rows.values():
            print(f"{r['id']:<24} {r['state']:<10} {r.get('kind', ''):<6} {r.get('file') or r.get('url', '')}"
                  + (f"  [{judge_of(r)}]" if judge_of(r) else "") + (f"  -- {r['reason']}" if r.get("reason") else ""))
        return 0
    if a.action == "tag":
        missing = [i for i in a.ids if i not in rows]
        if missing:
            sys.exit(f"No reference {', '.join(missing)} in {ledger.name}.")
        for i in a.ids:
            append_jsonl(ledger, dict(rows[i], entity=a.entity))
        print(f"{len(a.ids)} reference(s) -> compendium entry '{a.entity}'")
        return 0
    if a.action == "set":
        if a.id not in rows:
            sys.exit(f"No reference '{a.id}' in {ledger.name}. Known: {', '.join(rows) or 'none'}")
        if a.state == "rejected" and not a.reason:
            sys.exit("A rejection needs --reason with concrete evidence (what is wrong in the take).")
        if judge_of(rows[a.id]) == "director" and not a.director:
            sys.exit(f"The director already judged '{a.id}' ({rows[a.id]['state']}). Only the director changes that: "
                     "add --director when these are their words, or make a new take.")
        row = dict(rows[a.id], state=a.state, decided_by=who(), decided_at=now(), judge="director" if a.director else "ai")
        row.pop("reason", None)  # the old reason belongs to the old verdict
        if a.reason:
            row["reason"] = a.reason
        append_jsonl(ledger, row)
        print(f"{a.id} -> {a.state}")
        return 0
    # add
    if a.id in rows:
        sys.exit(f"Reference id '{a.id}' already exists. Ids are stable; pick a new one (e.g. {a.id}-v2).")
    row: dict = {"id": a.id, "state": a.state, "kind": a.kind, "by": who(), "at": now()}
    if a.state != "candidate":
        row["judge"] = "director" if a.director else "ai"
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
        import gdd_library
        if left := gdd_library.unlanded(ROOT):
            print("LIBRARY NOT COMMITTED (added in the page)\n" + "\n".join(left))
        if due := feedback.due(ROOT):
            print("RETROSPECTIVE\n  " + due)
        return 0
    if a.action == "serve":
        gdd_site.build(ROOT, media_cache(), use_gh=not a.offline)
        found = gdd_serve.find()
        if found and not found[1].get("stale"):
            print(f"already served at http://127.0.0.1:{found[0]}/")
            return 0
        port = gdd_serve.free_port(main_checkout().resolve() == ROOT)
        print(f"GDD page at http://127.0.0.1:{port}/ (Ctrl+C stops)")
        gdd_serve.main(port)
        return 0
    out = gdd_site.build(ROOT, media_cache(), use_gh=not a.offline)
    print(f"built {out}")
    if a.action == "open":
        port, tabs = gdd_server()
        url = f"http://127.0.0.1:{port}/"
        if main_checkout().resolve() != ROOT:
            print(f"this is the page of the worktree {ROOT.name}: it shows this folder's files")
        if tabs > 0:
            print(f"refreshed the open page at {url}")
            return 0
        webbrowser.open(url)
        print(f"opened {url}")
    return 0


def cmd_editor(a: argparse.Namespace) -> int:
    """Open the Godot editor on this checkout, with the MCP plugin's ports set when it is installed."""
    godot = need_godot()
    (WORK / "logs").mkdir(parents=True, exist_ok=True)
    log = open(WORK / "logs" / "editor.log", "w", encoding="utf-8")
    subprocess.Popen([godot, "--path", str(GAME), "--editor"] + on_screen(), stdout=log, stderr=subprocess.STDOUT, env=godot_env())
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
    broke = r.stderr.find("Traceback") if "Traceback" in r.stderr else -1
    if lines and broke >= 0:  # it got part of the way
        print("SCRIPT FAILED\n" + r.stderr[broke:][-2000:])
        return 1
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
    s = sub.add_parser("test", help="everything with types and tool tests, written on the commit; or one test file")
    s.add_argument("file", nargs="?")
    s.add_argument("--timeout", type=int, default=300)
    s.add_argument("--times", type=int, default=1, help="with a file: so many times, a few side by side, to find what fails now and then")
    s.add_argument("--unit", action="store_true", help="only test/unit, no scene is played: what CI runs for a pull request")
    s.add_argument("--tools", action="store_true", help="only the tests of the tools (tools/test_*.py)")
    s.add_argument("--save-times", action="store_true", help="write how long each file took to tools/suite_times.json, which balances the next runs")
    s.set_defaults(fn=cmd_test)
    sub.add_parser("land", help="merge the pull request of this branch, when the suite here and CI are green").set_defaults(fn=cmd_land)
    sub.add_parser("minutes", help="GitHub minutes CI used this month, estimated from its runs").set_defaults(fn=cmd_minutes)
    sub.add_parser("check", help="parse and type check all GDScript").set_defaults(fn=cmd_check)
    s = sub.add_parser("run", help="open a scene in a live window (for humans)")
    s.add_argument("scene", nargs="?")
    s.add_argument("args", nargs="*", help="user args passed to the scene, after --")
    s.add_argument("--sound", action="store_true", help="for the director: the same as gk playtest, with sound, F11 and F12")
    s.add_argument("--gpu", type=int, help="which graphics card, 0 is the first: one built into the processor stands in for a weak computer")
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
    s = sub.add_parser("release", help="a checked Windows build as a zip in .gk/release/; puts nothing online")
    s.add_argument("version", nargs="?", help="like 0.1.0")
    s.add_argument("--rough", action="store_true", help="only list what in the game is still a plain shape or has no picture, with place and ticket; builds nothing")
    s.add_argument("--rough-ok", metavar="WHY", help="build although that list is not empty, and why that is all right")
    s.set_defaults(fn=cmd_release)
    sub.add_parser("labels", help="create the gamekit label set on GitHub").set_defaults(fn=cmd_labels)
    s = sub.add_parser("worktree", help="task worktrees on a short path")
    s.add_argument("action", choices=["add", "remove", "list"])
    s.add_argument("issue", nargs="?")
    s.add_argument("slug", nargs="?")
    s.add_argument("--force", action="store_true")
    s.set_defaults(fn=cmd_worktree)
    s = sub.add_parser("who", help="which sessions work on this game, on what, and which files two of them change")
    s.add_argument("--quiet", action="store_true", help="print nothing when no session runs (for the start hook)")
    s.set_defaults(fn=cmd_who)
    s = sub.add_parser("coordinator", help="make this session the one that hands out the work; says what is missing for it")
    s.add_argument("--wait", metavar="NAME", help="return when that session stops")
    s.add_argument("--read", metavar="NAME", help="the last lines of its terminal")
    s.add_argument("--told", action="store_true", help="this person knows how we work here: do not ask again")
    s.set_defaults(fn=cmd_coordinator)
    s = sub.add_parser("away", help="is the person away from this computer? Then more builders may run")
    s.add_argument("--wait", choices=["away", "back"], help="return only when that is so")
    s.add_argument("--leaving", action="store_true", help="they said that they leave: holds until mouse or keyboard is used again, also with music on")
    s.set_defaults(fn=cmd_away)
    s = sub.add_parser("build", help="start a session in herdr on the task folder of an issue")
    s.add_argument("issue")
    s.add_argument("--prompt", help="what it is told; default: /implement <issue>")
    s.add_argument("--effort", choices=sessions.EFFORTS, default=sessions.DEFAULT_EFFORT, help="how long it thinks: medium for most, high or xhigh for hard ones")
    s.add_argument("--model", default="", help="another model than usual, as `claude --model` takes it; only when the director asked for it")
    s.add_argument("--finish", action="store_true", help="close the session it started, once that landed its work")
    s.set_defaults(fn=cmd_build)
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
    r.add_argument("--director", action="store_true", help="the state is the director's own verdict")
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
    r.add_argument("--director", action="store_true", help="these are the director's own words, not an AI verdict")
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
    s.add_argument("action", choices=["build", "open", "serve", "now"], help="now: what waits for the director, is being built and comes next, as text")
    s.add_argument("--offline", action="store_true", help="skip GitHub issue lookup")
    s.set_defaults(fn=cmd_gdd)
    import gdd_library
    gdd_library.cli(sub)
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

    s = sub.add_parser("playtest", help="play and comment; a session gets it all afterwards: gk playtest -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("feedback", help="what the director said and what went wrong, counted: gk feedback -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("patch", help="draft a version's patch notes from the merged pull requests: gk patch -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("site", help="build the website in .gk/site and open it; puts nothing online: gk site -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("publish", help="build and check a version; with the director's yes also upload it, download it again and play it: gk publish -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("unpublish", help="take a version back: gk unpublish <version>", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("hood", help="what was made faster, smaller and simpler, and how the game stands: gk hood -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("brief", help="does every path in the brief of a review gate open")
    s.add_argument("issue", type=int)
    s.set_defaults(fn=lambda a: brief_check.main(ROOT, media_cache(), a.issue))

    s = sub.add_parser("trace", help="where an asset, a reference or a thing came from: gk trace -h", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    s = sub.add_parser("cost", help="what pictures, voices, sounds, 3D models and video cost, from the receipts: per week, model and ticket", add_help=False)
    s.add_argument("rest", nargs=argparse.REMAINDER)

    argv = sys.argv[1:]
    if argv[:1] == ["cost"]:
        return cost.main(argv[1:], checkouts())
    if argv[:1] == ["trace"]:
        return trace_refs.main(argv[1:], ROOT, media_cache(), judge_of)
    if argv[:1] in (["patch"], ["site"]):
        return patch.main(argv, ROOT, main_checkout())
    if argv[:1] in (["publish"], ["unpublish"]):
        return publish.main(argv, release_gk(), main_checkout())
    if argv[:1] == ["feedback"]:
        return feedback.main(argv[1:], ROOT)
    if argv[:1] == ["hood"]:
        if argv[1:2] == ["measure"] and "--no-game" not in argv and not import_if_stale():
            return 1
        return gdd_hood.main(argv[1:], ROOT, WORK, play_and_read)
    argv = for_a_person(argv)
    if argv[:1] == ["playtest"]:
        if "--gk-playtest-drive" not in argv:
            os.environ["GK_SOUND"] = "1"  # the director plays it, also when a session starts it
        return playtest.main(argv[1:], playtest.Gk(ROOT, Path(os.environ.get("GK_PLAYTEST_BASE") or main_checkout() / ".gk" / "playtest"), GAME, need_godot, on_screen, res_path, godot_env, import_if_stale))
    extra: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, extra = argv[:i], argv[i + 1:]
    a = p.parse_args(argv)
    if hasattr(a, "args"):
        a.args = list(a.args) + extra
    if a.cmd == "release" and bool(a.version) == a.rough:
        p.error("release needs a version, or --rough")
    if a.cmd == "gdai" and a.action == "install" and not a.zip:
        p.error("gdai install needs the path to the plugin zip")
    if a.cmd == "worktree" and a.action != "list" and not (a.issue and a.slug):
        p.error("worktree add/remove needs <issue> <slug>")
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
