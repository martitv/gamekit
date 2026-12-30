"""gk release <version>: a Windows build of the game as one zip in .gk/release/, checked and played through. Puts nothing online.

Export, look into the pck, refuse what must not leave this computer (keys, .env, design, tests, recordings, uncredited assets),
zip it with credits and licences, then unpack the zip in an empty folder and have tools/release/walk.gd play it there.
Before all that it lists what is still rough (tools/rough.py), and goes on only when nothing is or somebody says why it may (`--rough-ok`).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

import gdd_hood
import kit
import rough
import textures
import trace_refs

HERE = Path(__file__).resolve().parent
VERSION = re.compile(r"\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?")
VERSION_LINE = re.compile(r'^config/version=".*"$', re.M)
# Only the game itself is in a pck. Anything else under res:// is a mistake.
ALLOWED = ("assets/", "data/", "scenes/", "scripts/", ".godot/")
# project.godot: of the empty project `look` lists it from.
ALLOWED_FILES = {"project.binary", "project.godot", "icon.svg", "icon.svg.import", "default_bus_layout.tres.remap", "default_bus_layout.tres"}
NEVER = re.compile(r"(^|/)((\.env|\.gk|design|docs|test|tests|demo)(/|\.|$)|(playtest|captures)/)|\.(mp4|mkv|webm|avi|mov|f32|jsonl|log|pem|key)$", re.I)
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.I)
SECRET_LOOK = re.compile(rb"sk-ant-[A-Za-z0-9_-]{12,}|tsk_[A-Za-z0-9_-]{16,}|sk_[0-9a-f]{40,}|gh[pousr]_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----\s+[A-Za-z0-9+/]{40}")
# Both for text in small letters. They begin with a sign, not a letter: hundreds of MB go through them.
EMAIL = re.compile(rb"@(?<=[a-z0-9._%+-]{3}@)[a-z0-9-]{3,}(\.[a-z0-9-]{2,})*\.(com|net|org|io|dev|no|me|eu|ai|gg|co|uk|de|se|dk)\b")
USER_PATH = re.compile(rb":(?<=[a-z]:)[\\/]{1,2}users[\\/]{1,2}\w|/(users|home)/[a-z]\w+/")
TEXT = {".gd", ".tscn", ".tres", ".json", ".cfg", ".txt", ".md", ".gdshader", ".gdshaderinc", ".glsl", ".godot", ".import"}
FREE = re.compile(r"^(CC0 1\.0|SIL OFL 1\.1|own work)\b")
WALK_SECONDS = 300  # the walk itself gives up before this
COPY = 10_000  # bytes: a file that is in there twice counts from this size
README = """{title} {version}

Start {program}.exe. Keep {program}.pck beside it. It needs 64-bit Windows and a graphics card with Vulkan.

Who made what is in CREDITS.txt, the licences are in the folder licences.
"""


@dataclass
class Gk:
    root: Path
    game: Path
    env: dict[str, str]
    need_godot: Callable[[], str]
    on_screen: Callable[[], list[str]]
    run_godot: Callable[..., tuple[Path, list[str]]]
    import_if_stale: Callable[[], bool]
    shared: Path  # .gk of the main checkout


@dataclass
class Ours:
    """What of ours must not be in a file that leaves this computer."""
    secrets: dict[str, str]
    paths: list[str]
    words: dict[str, str]


# ----------------------------------------------------------------- checks

def bad_paths(paths: Iterable[str]) -> list[str]:
    """What must not be in the build, of the files in it."""
    return [p for p in paths if NEVER.search(p) or not (p.startswith(ALLOWED) or p in ALLOWED_FILES)]


def secrets_of(*envs: dict[str, str]) -> dict[str, str]:
    """Variable -> its value, of all that look like a key. Short ones would match by chance."""
    return {k: v for env in envs for k, v in env.items() if SECRET_NAME.search(k) and len(v) >= 12 and not Path(v).exists()}


def leaks(data: bytes, secrets: dict[str, str], private: Iterable[str] = ()) -> list[str]:
    """What of ours is in these bytes. Says the name of a key, never the key."""
    out = [f"the value of {name}" for name, value in secrets.items() if value.encode() in data]
    out += [f"a path of this computer ({p})" for p in private if p.encode() in data]
    return out + (["something that looks like a key"] if SECRET_LOOK.search(data) else [])


def public_names(root: Path) -> set[str]:
    """The names we go by in public (site/site.json, `commits_as`); no other name of ours goes out."""
    file = root / "site/site.json"
    return {str(json.loads(file.read_text(encoding="utf-8")).get("commits_as", {}).get("name", "")).lower()} if file.exists() else set()


def private_words(authors: Iterable[str], env: dict[str, str], public: Iterable[str] = ()) -> dict[str, str]:
    """Who we are and what our computers are called -> what it is. `authors`: "name<tab>e-mail", as git has them. Never written in the repo."""
    out: dict[str, str] = {}
    for author in authors:
        name, _, mail = author.partition("\t")
        out |= {name: "the name of one of us", name.split(" ")[-1]: "the last name of one of us", mail: "the e-mail address of one of us"}
    out |= {env.get("USERNAME") or env.get("USER") or "": "the login name of this computer", env.get("COMPUTERNAME", ""): "the name of this computer"}
    return {word.lower(): what for word, what in out.items() if len(word) >= 5 and word.lower() not in public}  # a short one matches by chance


def personal(data: bytes, words: dict[str, str], is_ours: bool = True) -> list[str]:
    """What in these bytes says who or where we are. Says what it is, not the words. Not `is_ours`: a file where others put their own addresses."""
    low = data.lower()
    out = [what for word, what in words.items() if word.encode() in low]
    if is_ours:
        out += ["an e-mail address"] * bool(EMAIL.search(low)) + ["a path of somebody's computer"] * bool(USER_PATH.search(low))
    return out


def credit_rows(text: str) -> list[list[str]]:
    rows = [[c.strip() for c in line.strip().strip("|").split(" | ")] for line in text.splitlines() if line.startswith("|")]
    return [r for r in rows if len(r) > 3 and r[0] != "Path" and not r[0].startswith("---")]


def _names(cell: str, asset: str) -> int:
    """As trace_refs.fits, but a row for some files of a folder does not count for the others in it."""
    how = trace_refs.fits(cell, asset)
    return 0 if any(how == len(trace_refs.tidy(f)) for f in re.findall(r"`([^`]+/)`", cell)) else how


def uncredited(assets: list[str], rows: list[list[str]]) -> list[str]:
    """Assets without a CREDITS.md line, or with one that does not let us give them away. Textures Godot took out of a glb go with it."""
    out, of_glb = [], []
    for asset in sorted(assets, key=lambda a: not a.endswith(".glb")):
        found = [(how, row) for row in rows if (how := _names(row[0], asset))]
        if not found:
            if not (asset.endswith((".png", ".jpg")) and asset.startswith(tuple(g + "_" for g in of_glb))):
                out.append(f"{asset}: no line in CREDITS.md")
            continue
        best = max(how for how, _ in found)
        out += [f"{asset}: licence \"{row[2]}\"" for how, row in found if how == best and not FREE.match(row[2])]
        if asset.endswith(".glb"):
            of_glb.append(asset[:-4])
    return out


def shipped_assets(paths: Iterable[str], game: Path) -> list[str]:
    """The files of assets/ behind what is in the pck: `x.png.import` and `x.tres.remap` stand for x."""
    out = {re.sub(r"\.(import|remap)$", "", p) for p in paths if p.startswith("assets/")}
    return sorted(p for p in out if (game / p).exists() and not p.endswith((".uid", ".md")))


def log_trouble(log: str) -> list[str]:
    """Lines of a played log a player should not have; what Godot says of its own objects while it quits is not one."""
    return [line for line in log.splitlines() if re.match(r"\s*(SCRIPT |USER )?(ERROR|WARNING)", line) and "leaked at exit" not in line]


# ----------------------------------------------------------------- build

def weight(readable: Path) -> list[str]:
    """What the download is made of: the ten biggest files in the pck, and what is in it more than once."""
    def name(file: Path) -> str:
        return re.sub(r"-[0-9a-f]{32}(?=\.\w+$)", "", file.relative_to(readable).as_posix().removeprefix(".godot/imported/"))
    files = [p for p in readable.rglob("*") if p.is_file()]
    big = sorted(files, key=lambda p: p.stat().st_size, reverse=True)[:10]
    out = [f"the biggest of {sum(p.stat().st_size for p in files) / 1e6:.0f} MB:"] + [f"  {p.stat().st_size / 1e6:5.1f} MB  {name(p)}" for p in big]
    return out + [f"TWICE in the build, {some[0].stat().st_size / 1e6:.1f} MB each: {', '.join(map(name, some))}" for some in textures.copies(files, COPY)]


def credits_text(title: str, rows: list[list[str]]) -> str:
    return f"{title}: who made what\n\n" + "\n".join(f"{r[0]}\n    {r[1]}\n    Licence: {r[2]}\n" for r in rows).replace("`", "")


def templates_of(godot: str) -> str:
    """The folder of its export templates: 4.8.1.stable.official.6b1d9928d -> 4.8.1.stable."""
    m = re.match(r"\d+(\.\d+)+\.[a-z]+\d*", godot)
    return m[0] if m else godot


def export(gk: Gk, version: str, exe: Path) -> tuple[Path, list[str]]:
    """The version is in project.godot only while Godot exports; so is not a plugin of this person (strip_local)."""
    project = gk.game / "project.godot"
    before = project.read_bytes()
    clean = subprocess.run([sys.executable, str(HERE / "githooks/strip_local.py")], input=before, capture_output=True, check=True).stdout.decode()
    stamped, count = VERSION_LINE.subn(f'config/version="{version}"', clean)
    if count != 1:
        sys.exit("game/project.godot has no config/version line")
    try:
        project.write_bytes(stamped.encode())
        return gk.run_godot(["--export-release", "Windows", str(exe)], "release-export")
    finally:
        project.write_bytes(before)


def look(gk: Gk, pck: Path, licence: Path, readable: Path) -> list[str]:
    """What is in the pck, listed by Godot in an empty project, which also writes each file to `readable`, not compressed."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "project.godot").write_text("config_version=5\n")
        listed = Path(tmp) / "list.txt"
        r = subprocess.run([gk.need_godot(), "--headless", "--path", tmp, "-s", str(HERE / "release/look_in_pack.gd"), "--", str(pck), str(listed), str(licence), str(readable)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        paths = listed.read_text(encoding="utf-8").split("\n")[:-1] if listed.exists() else []
        if not paths or not licence.exists() or "ERROR: cannot unpack" in r.stderr:
            sys.exit(f"FAIL could not look into {pck}\n{r.stdout}{r.stderr}")
        return paths


def ours_of(gk: Gk) -> Ours:
    home = str(Path.home())
    authors = subprocess.run(["git", "log", "--all", "--format=%an%x09%ae"], cwd=gk.root, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return Ours(secrets_of(gk.env, dict(os.environ)), [home, home.replace("\\", "/")], private_words(set(authors.splitlines()), dict(os.environ), public_names(gk.root)))


def godots_own(folder: Path, program: str, template: Path) -> set[Path]:
    """What Godot wrote, not we: its licences, and the exe when it is its release template byte for byte. Those are full of other people's names,
    and one of us may be called the same."""
    exe = folder / f"{program}.exe"
    return {folder / "licences/Godot.txt"} | ({exe} if exe.exists() and exe.read_bytes() == template.read_bytes() else set())


def problems(gk: Gk, folder: Path, readable: Path, paths: list[str], rows: list[list[str]], theirs: Iterable[Path] = ()) -> list[str]:
    ours = ours_of(gk)
    secrets, private, words = ours.secrets, ours.paths, ours.words
    out = [f"in the pck: {p}" for p in bad_paths(paths)]
    for file in sorted(p for p in folder.rglob("*") if p.is_file()):
        data = file.read_bytes()
        out += [f"{file.name}: {what}" for what in leaks(data, secrets, private) + personal(data, {} if file in theirs else words, is_ours=file.name in ("README.txt", "CREDITS.txt"))]
    if len(paths) != sum(p.is_file() for p in readable.rglob("*")):
        out.append("not every file in the pck could be read")
    for file in sorted(p for p in readable.rglob("*") if p.is_file()):
        data = file.read_bytes()
        out += [f"in the pck, {file.relative_to(readable).as_posix()}: {what}" for what in leaks(data, secrets, private) + personal(data, words)]
    # And what it was made from: Godot scrambles the names in a script.
    for top in ("assets", "data", "scenes", "scripts"):
        for file in (gk.game / top).rglob("*"):
            if file.suffix in TEXT and file.is_file():
                data = file.read_bytes()
                out += [f"game/{file.relative_to(gk.game).as_posix()}: {what}" for what in leaks(data, secrets, private) + personal(data, words)]
    return out + uncredited(shipped_assets(paths, gk.game), rows)


def walk(gk: Gk, bundle: Path, shots: Path) -> tuple[list[str], str]:
    """Unpacks the zip in an empty folder and has tools/release/walk.gd play it there, as somebody with no save."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        with zipfile.ZipFile(bundle) as z:
            z.extractall(Path(tmp) / "game")
        exe = next((Path(tmp) / "game").rglob(f"{kit.program(gk.root)}.exe"))
        # An override.cfg beside the exe is Godot's own way in: the build is played as it is.
        (exe.parent / "override.cfg").write_text(f'[autoload]\n\nWalk="*{(HERE / "release/walk.gd").as_posix()}"\n', encoding="utf-8")
        env = {k: v for k, v in os.environ.items() if not SECRET_NAME.search(k)} | {"APPDATA": str(Path(tmp) / "appdata")}
        try:
            r = subprocess.run([str(exe), *gk.on_screen()], cwd=exe.parent, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=WALK_SECONDS)
            log = r.stdout + r.stderr
        except subprocess.TimeoutExpired as e:
            said = [part.decode("utf-8", "replace") if isinstance(part, bytes) else part or "" for part in (e.stdout, e.stderr)]
            log = "".join(said) + "\nERROR: it did not end\n"
        shots.mkdir(parents=True, exist_ok=True)
        for shot in exe.parent.glob("shot_*.png"):
            shutil.copy2(shot, shots / shot.name)
    (gk.root / ".gk/logs/release-walk.log").write_text(log, encoding="utf-8")
    bad = log_trouble(log)
    bad += [line.split("FAIL", 1)[1].strip() for line in log.splitlines() if line.startswith("[walk] FAIL")]
    if "[walk] ended" not in log:
        bad.append("the walk did not get to its end")
    return bad, log


def fail(what: str, lines: list[str]) -> int:
    print(f"FAIL {what} ({len(lines)})")
    for line in lines[:40]:
        print("  " + line[:300])
    return 1


def may_be_rough(things: list[rough.Thing], why: str | None) -> bool:
    """Whether a build may be made with these still rough. Says it when not, and what was said for it."""
    if not things:
        return True
    if not (why or "").strip():
        print(f"FAIL {len(things)} things in it are still rough. Mend them, or say why it may go out like this: --rough-ok \"<why>\"")
        return False
    print(f"rough, and let through: {why}")
    return True


def main(version: str, gk: Gk, rough_ok: str | None = None) -> int:
    if not VERSION.fullmatch(version):
        sys.exit(f"{version}: a version looks like 0.1.0 or 0.1.0-test")
    began = time.monotonic()
    godot = subprocess.run([gk.need_godot(), "--version"], capture_output=True, text=True).stdout.strip()
    templates = Path(os.environ.get("APPDATA", "")) / "Godot/export_templates" / templates_of(godot)
    if not (templates / "windows_release_x86_64.exe").exists():
        sys.exit(f"Export templates missing: {templates}\nIn the editor (gk editor): Editor > Manage Export Templates > Download. 1.3 GB, once per Godot version.")
    if not gk.import_if_stale():
        return 1
    if not may_be_rough(rough.show(gk, gk.shared), rough_ok):
        return 1
    dirty = subprocess.run(["git", "status", "--short", "--", "game"], cwd=gk.root, capture_output=True, text=True).stdout.strip()
    if dirty:
        print("note: game/ has changes that are not committed; they are in this build")

    out = gk.root / ".gk/release"
    title, program = kit.title(gk.root), kit.program(gk.root)
    name = f"{kit.slug(gk.root)}-{version}-windows"
    folder, bundle = out / name, out / f"{name}.zip"
    shutil.rmtree(folder, ignore_errors=True)
    bundle.unlink(missing_ok=True)
    (folder / "licences").mkdir(parents=True)
    log, errors = export(gk, version, folder / f"{program}.exe")
    if errors or not (folder / f"{program}.pck").exists():
        return fail(f"export, log: {log}", errors or [f"no {program}.pck"])

    rows = credit_rows((gk.game / "assets/CREDITS.md").read_text(encoding="utf-8"))
    readable = out / f"{name}-readable"
    shutil.rmtree(readable, ignore_errors=True)
    paths = look(gk, folder / f"{program}.pck", folder / "licences/Godot.txt", readable)
    for text in sorted((gk.game / "assets").rglob("*-OFL.txt")):
        shutil.copy2(text, folder / "licences" / text.name)
    (folder / "CREDITS.txt").write_text(credits_text(title, rows), encoding="utf-8")
    (folder / "README.txt").write_text(README.format(title=title, program=program, version=version), encoding="utf-8")
    bad = problems(gk, folder, readable, paths, rows, godots_own(folder, program, templates / "windows_release_x86_64.exe"))
    made_of = weight(readable)
    shutil.rmtree(readable)
    if bad:
        return fail("this must not leave the computer", bad)

    half = bundle.with_suffix(".part")  # a zip with its real name has passed
    with zipfile.ZipFile(half, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for file in sorted(p for p in folder.rglob("*") if p.is_file()):
            z.write(file, f"{program}/{file.relative_to(folder).as_posix()}")
    with zipfile.ZipFile(half) as z:
        inside = {n.removeprefix(f"{program}/") for n in z.namelist()}
    print(f"built in {time.monotonic() - began:.0f} s, {len(paths)} files in the pck; now it is played, in a window", flush=True)
    shots = out / f"{name}-walk"
    shutil.rmtree(shots, ignore_errors=True)
    bad, played = walk(gk, half, shots)
    if stray := {n for n in inside if NEVER.search(n)}:
        bad += [f"in the zip: {n}" for n in stray]
    if bad:
        half.unlink()
        return fail(f"the build does not play, log: {gk.root / '.gk/logs/release-walk.log'}, pictures: {shots}", bad)
    half.replace(bundle)
    shutil.rmtree(folder)
    first, memory = re.search(r"first frame at (\d+) ms", played), re.search(r"most texture memory: (\d+) MB", played)
    gdd_hood.keep(gk.root / ".gk", "release", {"download_mb": round(bundle.stat().st_size / 1e6)}
                  | ({"start_s": round(int(first[1]) / 1000, 1)} if first else {}) | ({"texture_mb": int(memory[1])} if memory else {}))
    print("\n".join(made_of))
    print(f"release ok  {bundle}  {bundle.stat().st_size / 1e6:.0f} MB, starts in {int(first[1]) / 1000 if first else 0:.1f} s, {memory[1] if memory else '?'} MB of textures at most, pictures of the walk: {shots}")
    return 0
