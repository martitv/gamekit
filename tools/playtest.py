"""gk playtest: the director plays and comments with F11 (typed) or F12 (spoken: held, or a tap to start and
one to stop). While they play it only gathers: comments can belong together or be half a thought, so sessions get all of them at once, when the playtest has ended.

    gk playtest [scene] [--no-record] [--no-mic] [--model small.en] [-- game args]   play; returns when the game closes
    gk playtest wait                   ends when the playtest has ended (running now, or the next one), with all its comments
    gk playtest show <id>              a comment: its words, still, what the game knew, the sounds heard, a clip of the seconds before
    gk playtest close <id...> ...      what became of it and what went wrong: into the feedback log (gk playtest close -h)
    gk playtest open                   comments that are nothing yet: not in a guide, an issue or an answer
    gk playtest frames                 frame times of a playtest, with the recording on and off

Everything stays in .gk/playtest/<time>/ of the main checkout (not in git): comments.jsonl (the game), heard.jsonl
(tools/playtest_hear.py), sounds.jsonl (every sound and when), outcomes.jsonl (sessions), stills/, film.mkv (this window only),
sound.f32 (the game's own sound; sound.flac once it has ended), talk/ (the director's voice, for nobody but this computer).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import feedback

HERE = Path(__file__).resolve().parent
COMMANDS = ("wait", "show", "close", "open", "frames")
SILENT = 600.0  # seconds without a sign of life: that playtest was cut off without an end
BELOW_NORMAL = 0x00004000  # Windows priority class of the speech worker: the game comes first
FPS = 30
START = 120.0  # seconds for the game's side to come up: the first start on a computer compiles shaders
AFTER_ERROR = 10.0  # and once a script has failed while it runs: that may be what keeps it from coming up
BROKEN = re.compile(r"Parse Error|Compile Error|Failed to load script|Failed to instantiate an autoload")  # a script that is not there at all
SCRIPT_ERROR = re.compile(r"SCRIPT ERROR|" + BROKEN.pattern)


@dataclass
class Gk:
    """What gk.py lends this module, so it does not import gk."""
    root: Path  # this checkout
    base: Path  # .gk/playtest of the main checkout: sessions in worktrees read the director's playtests
    game: Path
    godot: Callable[[], str]
    on_screen: Callable[[], list[str]]
    res_path: Callable[[str], str]
    godot_env: Callable[[], dict]
    ready: Callable[[], bool] = lambda: True  # imports what Godot has not seen yet; False: that failed


# ------------------------------------------------------------------ files

def rows(path: Path) -> list[dict]:
    """Every whole line of a jsonl; a line still being written is left for later."""
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True):
        if line.endswith("\n") and line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def append(path: Path, row: dict) -> None:
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def by_id(path: Path) -> dict[str, dict]:
    return {r["id"]: r for r in rows(path) if "id" in r}


def playtests(base: Path) -> list[Path]:
    """Oldest first. A folder counts from the moment gk playtest makes it, before the game is up."""
    return sorted(p for p in base.glob("*") if p.is_dir() and re.fullmatch(r"\d{8}-\d{6}", p.name)) if base.exists() else []


def pick(base: Path, name: str | None) -> Path:
    if name:
        p = Path(name)
        p = p if p.is_absolute() else base / name
        if not p.exists():
            sys.exit(f"no playtest {p}")
        return p
    found = playtests(base)
    if not found:
        sys.exit(f"no playtest yet in {base}: gk playtest [scene]")
    return found[-1]


def silent_talks(folder: Path) -> list[str]:
    """Talks in which surely nobody spoke (playtest_hear.py): no comments. Their recordings stay in talk/."""
    return [cid for cid, r in by_id(folder / "heard.jsonl").items() if r.get("nothing") is True and not r.get("text")]


def silent_line(folder: Path) -> str:
    left_out = silent_talks(folder)
    return f"  left out, nobody spoke: {', '.join(left_out)}  (recordings in {folder / 'talk'})" if left_out else ""


def comments(folder: Path) -> list[dict]:
    """Comments with what came after them: the words heard, the outcome. Without the talks in which nobody spoke."""
    silent = silent_talks(folder)
    heard, outcomes = by_id(folder / "heard.jsonl"), by_id(folder / "outcomes.jsonl")
    out = []
    for c in rows(folder / "comments.jsonl"):
        if c.get("kind") == "talk" and c["id"] in silent:
            continue
        c = dict(c)
        if c.get("kind") == "talk":
            c["text"] = heard[c["id"]]["text"] if c["id"] in heard else None  # None: not heard yet
        c["outcome"] = outcomes.get(c["id"])
        out.append(c)
    return out


def write_end(folder: Path, **more: object) -> None:
    """Whole or not at all: a waiting session looks every second."""
    beside = folder / "ended.json.new"
    beside.write_text(json.dumps({"unix": time.time(), **more}), encoding="utf-8")
    os.replace(beside, folder / "ended.json")


def end_of(folder: Path) -> dict | None:
    """What stands in ended.json. None: not there, or not all of it yet."""
    try:
        return json.loads((folder / "ended.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def is_over(folder: Path) -> bool:
    """Ended, or cut off (the terminal closed, a crash of the computer): then nothing in it has moved for a while."""
    if end_of(folder) is not None:
        return True
    signs = [folder] + [p for n in ("game.json", "frames.csv", "comments.jsonl") if (p := folder / n).exists()]
    return time.time() - max(p.stat().st_mtime for p in signs) > SILENT


def need_over(folder: Path) -> None:
    if not is_over(folder):
        sys.exit("the director is still playing: nothing is read or acted on before the end (gk playtest wait)")


def sounds(folder: Path, start: float, end: float) -> list[str]:
    """What was heard between two moments, the last one first: file, how often, when, how loud."""
    begun: dict[int, dict] = {}
    for r in rows(folder / "sounds.jsonl"):
        if "on" in r:
            begun[r["n"]] = r
        elif r.get("n") in begun:
            begun[r["n"]]["off"] = r["off"]
    heard: dict[tuple[str, str], list[dict]] = {}
    for r in begun.values():
        if r["on"] <= end and r.get("off", end) >= start:
            heard.setdefault((r["file"], r["bus"]), []).append(r)
    out = []
    for (file, bus), some in sorted(heard.items(), key=lambda kv: -max(r["on"] for r in kv[1])):
        last = max(some, key=lambda r: r["on"])
        often = f" x{len(some)}" if len(some) > 1 else ""
        out.append(f'{file}{often}  from {last["on"]:.1f}s{"" if "off" in last else ", still playing"}  {bus} {last["db"]:g} dB  on {last["node"]}')
    return out


def line_of(c: dict, folder: Path) -> str:
    text = c["text"] or "(spoken, no words heard: see talk/)"
    knew = "  ".join(f"{k} {v}" for k, v in c.get("game", {}).items() if isinstance(v, (str, int, float, bool)) and v != "")
    return (f'{c["id"]}  {c["t"]:7.1f}s  {c["kind"]:4}  "{text}"  at {c.get("game", {}).get("position")}  {knew[:160]}'
            f'  -> gk playtest show {c["id"]} --dir {folder.name}')


# ------------------------------------------------------------------ play

def wait_for(path: Path, seconds: float, alive: Callable[[], bool] = lambda: True) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end and alive():
        if path.exists() and path.stat().st_size > 0:
            return True
        time.sleep(0.1)
    return path.exists()


def script_errors(folder: Path, kind: re.Pattern = SCRIPT_ERROR) -> list[str]:
    log = folder / "game.log"
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.exists() else []
    return [line.strip() for line in lines if kind.search(line)]


def start_trouble(folder: Path, alive: Callable[[], bool], seconds: float = START, after_error: float = AFTER_ERROR) -> list[str]:
    """Waits for the game's side of the playtest. Empty: it is up. Else why the director would play for nothing."""
    begun = time.monotonic()

    def may_come() -> bool:
        if not alive() or script_errors(folder, BROKEN):
            return False
        return time.monotonic() - begun < after_error or not script_errors(folder)

    up = wait_for(folder / "game.json", seconds, may_come)
    time.sleep(0.3)  # the rest of the error, or of game.json
    if script_errors(folder, BROKEN):
        return script_errors(folder)
    if up:
        return []
    why = "the game closed before it was up" if not alive() else "the comment keys did not come up (no game.json)"
    return [why] + script_errors(folder)


def encoders() -> list[str]:
    out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    return [e for e in ("h264_nvenc", "h264_amf") if e in out] + ["libx264"]  # the last on the processor, on any machine


def film_cmd(folder: Path, hwnd: int, started: float, encoder: str, fps: int = FPS) -> list[str]:
    """ffmpeg recording one window (never the desktop) into a Matroska file that can be read while it grows and
    survives being cut off. Each frame is stamped with the wall clock, counted from the start of sound.f32."""
    source = f"gfxcapture=hwnd={hwnd}:max_framerate={fps}:capture_cursor=1:display_border=0:resize_mode=scale_aspect"
    stamp = f"setpts=(RTCTIME-{int(started * 1e6)})/1000000/TB"
    if encoder == "libx264":
        chain = [source, "hwdownload", "format=bgra", stamp]
        codec = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-pix_fmt", "yuv420p"]
    else:
        chain = [source, stamp]
        codec = ["-c:v", encoder] + (["-preset", "p1", "-rc", "vbr", "-cq", "28"] if encoder == "h264_nvenc" else [])
    return ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-filter_complex", ",".join(chain),
            *codec, "-g", str(fps), "-fps_mode", "passthrough", "-f", "matroska", "-cluster_time_limit", "1000",
            str(folder / "film.mkv")]


class Film:
    def __init__(self, folder: Path, hwnd: int, started: float) -> None:
        self.folder, self.hwnd, self.started = folder, hwnd, started
        self.proc: subprocess.Popen | None = None
        self.log = open(folder / "film.log", "a", encoding="utf-8")
        self.encoder = ""

    def start(self, part: str = "film.mkv", only: str = "") -> bool:
        for enc in [only or self.encoder] if (only or self.encoder) else encoders():
            cmd = film_cmd(self.folder, self.hwnd, self.started, enc)
            cmd[-1] = str(self.folder / part)
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=self.log, stderr=self.log)
            time.sleep(1.5)
            if self.proc.poll() is None:
                self.encoder = enc
                (self.folder / "film.json").write_text(json.dumps({"encoder": enc, "fps": FPS, "file": part}), encoding="utf-8")
                return True
        self.proc = None
        return False

    def stop(self) -> None:
        if self.proc is None:
            return
        try:
            self.proc.stdin.write(b"q")
            self.proc.stdin.flush()
        except OSError:
            pass
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        try:
            self.proc.stdin.close()  # here, and not when it is thrown away: ffmpeg may have gone first
        except OSError:
            pass
        self.proc = None


def sound_input(game: dict, start: float = 0.0, length: float | None = None) -> list[str]:
    cut = (["-ss", f"{start:.3f}"] if start > 0 else []) + (["-t", f"{length:.3f}"] if length else [])
    return ["-f", "f32le", "-ar", str(int(game["mix_rate"])), "-ac", str(game.get("channels", 2)), *cut]


def sound_file(folder: Path) -> Path | None:
    for name in ("sound.f32", "sound.flac"):
        if (folder / name).exists() and (folder / name).stat().st_size > 0:
            return folder / name
    return None


def pack_sound(folder: Path, game: dict) -> None:
    """sound.f32 is 1.4 GB an hour: lossless flac, a third of it or less, once the playtest has ended."""
    raw, flac = folder / "sound.f32", folder / "sound.flac"
    if not raw.exists() or not game:
        return
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + sound_input(game) + ["-i", str(raw), str(flac)],
                       capture_output=True)
    if r.returncode == 0 and flac.exists() and flac.stat().st_size > 0:
        raw.unlink()


def finish(folder: Path, game: dict) -> Path | None:
    """film.mkv and the sound into one playtest.mp4 to watch afterwards. The parts stay."""
    film, sound = folder / "film.mkv", sound_file(folder)
    if not film.exists() or film.stat().st_size == 0:
        return None
    out = folder / "playtest.mp4"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-copyts", "-i", str(film)]  # the film starts later than the sound
    if sound is not None:
        cmd += (sound_input(game) if sound.suffix == ".f32" else []) + ["-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-c:v", "copy", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return out if r.returncode == 0 and out.exists() else None


def cmd_play(gk: Gk, a: argparse.Namespace, game_args: list[str]) -> int:
    if not gk.ready():
        print("no playtest: the import failed, see above")
        return 1
    folder = gk.base / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    logs = open(folder / "tools.log", "a", encoding="utf-8")
    hear = None
    if not a.no_mic:
        cmd = ["uv", "run", "--quiet", str(HERE / "playtest_hear.py"), str(folder), "--model", a.model]
        cmd += ["--fake-mic", str(Path(a.fake_mic).resolve())] if a.fake_mic else []
        print("starting the talk key (the first time it installs faster-whisper, a minute or two)")
        hear = subprocess.Popen(cmd, stdout=logs, stderr=logs, creationflags=BELOW_NORMAL if os.name == "nt" else 0)
        if not wait_for(folder / "hear.json", 180, lambda: hear.poll() is None):
            print(f"talk key off: the speech worker did not start (see {folder / 'tools.log'})")
    args = [gk.godot(), "--path", str(gk.game)] + gk.on_screen() + (["--disable-vsync"] if a.vsync_off else [])
    args += ([gk.res_path(a.scene)] if a.scene else []) + ["--", f"--gk-playtest={folder.as_posix()}"] + game_args
    args += [f"--gk-playtest-seconds={a.seconds:g}"] if a.seconds else []
    godot = subprocess.Popen(args, stdout=open(folder / "game.log", "w", encoding="utf-8"), stderr=subprocess.STDOUT, env=gk.godot_env())
    film = None
    trouble = start_trouble(folder, lambda: godot.poll() is None)
    if trouble:
        stop_broken(folder, godot, hear, trouble)
        return 1
    print(f"playtest {folder}\n  F11 write a comment, F12 talk (hold it, or tap to start and to stop). Nothing acts on it before you stop.")
    if errors := script_errors(folder):
        print(f"  a script error at the start, the comments work: {errors[0]}")
    game = json.loads((folder / "game.json").read_text(encoding="utf-8"))
    if not a.no_record and game.get("hwnd"):
        film = Film(folder, int(game["hwnd"]), float(game["started"]))
        if not film.start(only=a.encoder or ""):
            print(f"no film: ffmpeg could not record the window (see {folder / 'film.log'})")
            film = None
        else:
            print(f"  recording this window only ({film.encoder})")
    bench_on = True
    restarts = 0
    next_switch = time.monotonic() + a.bench if a.bench else None
    while godot.poll() is None:
        time.sleep(0.2)
        if film is not None and next_switch and time.monotonic() >= next_switch:
            bench_on = not bench_on
            append(folder / "bench.jsonl", {"film": bench_on, "unix": time.time()})
            if bench_on:
                film.start(f"film-{int(time.time())}.mkv")
            else:
                film.stop()
            next_switch = time.monotonic() + a.bench
        elif film is not None and bench_on and film.proc is not None and film.proc.poll() is not None:
            time.sleep(1.0)  # the window closing ends the film first
            if godot.poll() is None and restarts < 3:
                restarts += 1
                print("  the film stopped; starting it again")  # what it has so far stays readable
                film.start(f"film-{int(time.time())}.mkv")
    if film is not None:
        film.stop()
    if hear is not None:
        hear_quit(folder)
        try:
            hear.wait(timeout=120)  # what was said last is still being heard
        except subprocess.TimeoutExpired:
            hear.kill()
    write_end(folder)
    game = json.loads((folder / "game.json").read_text(encoding="utf-8")) if (folder / "game.json").exists() else {}
    whole = finish(folder, game) if game and not a.bench else None
    pack_sound(folder, game)
    all_comments = comments(folder)
    print(f"playtest ended: {len(all_comments)} comment(s), {sum(1 for c in all_comments if not c['outcome'])} with no outcome yet")
    if line := silent_line(folder):
        print(line)
    if whole:
        print(f"  film: {whole}")
    print(f"  {frames_line(folder)}")
    if errors := script_errors(folder):
        print(f"  {len(errors)} script error(s) while playing, the first: {errors[0]}  (see {folder / 'game.log'})")
    return 0


def stop_broken(folder: Path, godot: subprocess.Popen, hear: subprocess.Popen | None, trouble: list[str]) -> None:
    if godot.poll() is None:
        godot.kill()
    godot.wait()
    if hear is not None:
        hear_quit(folder)
        try:
            hear.wait(timeout=10)
        except subprocess.TimeoutExpired:
            hear.kill()
    write_end(folder, failed=trouble)
    print("PLAYTEST STOPPED: comments would not have worked.")
    for line in trouble[:10]:
        print(f"  {line}")
    print(f"  log: {folder / 'game.log'}")


def hear_quit(folder: Path) -> None:
    import socket
    try:
        port = json.loads((folder / "hear.json").read_text(encoding="utf-8"))["port"]
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(b"quit", ("127.0.0.1", port))
    except (OSError, ValueError, KeyError):
        pass


# ------------------------------------------------------------------ frames

def frame_times(folder: Path) -> list[tuple[int, int]]:
    out = []
    path = folder / "frames.csv"
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        t, _, us = line.partition(",")
        if t.isdigit() and us.isdigit():
            out.append((int(t), int(us)))
    return out[30:]  # the first frames load the scene


def stats(us: list[int]) -> dict:
    if not us:
        return {}
    s = sorted(us)
    at = lambda q: s[min(len(s) - 1, int(q * len(s)))] / 1000.0
    med = statistics.median(s) / 1000.0
    return {"frames": len(s), "median_ms": round(med, 2), "p95_ms": round(at(0.95), 2), "p99_ms": round(at(0.99), 2),
            "max_ms": round(s[-1] / 1000.0, 2), "over_1_5x": sum(1 for x in s if x / 1000.0 > med * 1.5)}


def split_by_film(folder: Path) -> dict[str, dict]:
    """Frame times while the film ran and while it did not (gk playtest --bench switches it every few seconds)."""
    started = json.loads((folder / "game.json").read_text(encoding="utf-8")).get("started", 0) if (folder / "game.json").exists() else 0
    switches = [(r["unix"] - started) * 1000.0 for r in rows(folder / "bench.jsonl")]
    states = [bool(r["film"]) for r in rows(folder / "bench.jsonl")]
    on, off = [], []
    for t, us in frame_times(folder):
        state = (folder / "film.json").exists()
        for at, s in zip(switches, states):
            if t >= at:
                state = s
        # a second either side of a switch is ffmpeg starting or stopping, not recording
        if any(abs(t - at) < 1000 for at in switches):
            continue
        (on if state else off).append(us)
    return {"film on": stats(on), "film off": stats(off)}


def frames_line(folder: Path) -> str:
    parts = [f"{k}: median {v['median_ms']} ms, 95th {v['p95_ms']}, 99th {v['p99_ms']}, {v['over_1_5x']}/{v['frames']} over 1.5x"
             for k, v in split_by_film(folder).items() if v]
    return "frames " + ("; ".join(parts) if parts else "not measured")


def cmd_frames(gk: Gk, a: argparse.Namespace) -> int:
    folder = pick(gk.base, a.dir)
    print(json.dumps(split_by_film(folder), indent=2))
    return 0


# ------------------------------------------------------------------ wait, show, close

def cmd_wait(gk: Gk, a: argparse.Namespace) -> int:
    """For a background watcher. Older playtests with comments left are `gk playtest open`."""
    old = {p.name for p in playtests(gk.base) if is_over(p)}
    while not (new := [p for p in playtests(gk.base) if p.name not in old]) or not is_over(new[-1]):
        time.sleep(1.0)
    folder = new[-1]
    if failed := (end_of(folder) or {}).get("failed"):
        print(f"playtest {folder.name} did not start, the director waits: {failed[0]}  (see {folder / 'game.log'})")
        return 1
    said = comments(folder)
    print(f"playtest {folder.name} ended, {len(said)} comment(s):")
    for c in said:
        print(line_of(c, folder))
    if line := silent_line(folder):
        print(line)
    return 0


def comment_of(folder: Path, cid: str) -> dict:
    for c in comments(folder):
        if c["id"] == cid:
            return c
    if cid in silent_talks(folder):
        sys.exit(f"{cid} is no comment, nobody spoke: {folder / 'talk' / (cid + '.wav')}")
    sys.exit(f"no comment {cid} in {folder}")


def film_part(folder: Path, t: float, started: float) -> Path | None:
    """The film file that has moment t: film.mkv, or film-<unix>.mkv when the recording was started again."""
    parts = [(0.0, folder / "film.mkv")] if (folder / "film.mkv").exists() else []
    for p in folder.glob("film-*.mkv"):
        stamp = p.stem.split("-", 1)[1]
        if stamp.isdigit():
            parts.append((int(stamp) - started, p))
    before = [p for at, p in sorted(parts) if at <= t]
    return before[-1] if before else (min(parts)[1] if parts else None)


def cut(folder: Path, c: dict, before: float, after: float) -> tuple[Path | None, Path | None]:
    """The seconds before a comment, with sound, as clips/<id>.mp4, and six frames of it as clips/<id>-sheet.png.
    Works while the playtest still records: Matroska can be read up to the present."""
    game = json.loads((folder / "game.json").read_text(encoding="utf-8"))
    film = film_part(folder, c["t"], float(game.get("started", 0)))
    if film is None:
        return None, None
    out = folder / "clips"
    out.mkdir(exist_ok=True)
    start, end = max(0.0, c["t"] - before), c["t"] + after
    clip = out / f"{c['id']}.mp4"
    # -copyts keeps the film's own clock (seconds since the sound began), so both are cut at the same moments
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-copyts",
           "-seek_timestamp", "1", "-ss", f"{max(0.0, start - 2):.3f}", "-i", str(film)]
    graph = f"[0:v]trim=start={start:.3f}:end={end:.3f},setpts=PTS-{start:.3f}/TB[v]"
    sound = sound_file(folder)
    if sound is not None:
        # the sound is cut in a call of its own: -copyts shortens an -ss cut of raw input
        wav = out / f"{c['id']}.wav"
        cut_args = sound_input(game, start, end - start) if sound.suffix == ".f32" else ["-ss", f"{start:.3f}", "-t", f"{end - start:.3f}"]
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + cut_args + ["-i", str(sound), str(wav)], capture_output=True)
        cmd += ["-i", str(wav)]
        graph += ";[1:a]asetpts=PTS-STARTPTS[a]"
    cmd += ["-filter_complex", graph, "-map", "[v]"] + (["-map", "[a]", "-c:a", "aac"] if "[a]" in graph else [])
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", str(clip)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not clip.exists():
        print(f"clip failed: {r.stderr.strip()[-300:]}")
        return None, None
    sheet = out / f"{c['id']}-sheet.png"
    length = end - start
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip), "-vf",
                    f"fps={6 / max(length, 0.5):.4f},scale=480:-1,tile=3x2", "-frames:v", "1", str(sheet)], capture_output=True)
    return clip, sheet if sheet.exists() else None


def cmd_show(gk: Gk, a: argparse.Namespace) -> int:
    folder = pick(gk.base, a.dir)
    need_over(folder)
    c = comment_of(folder, a.id)
    print(line_of(c, folder))
    if c.get("still"):
        print(f"still: {folder / c['still']}")
    print("game: " + json.dumps(c.get("game", {}), ensure_ascii=False))
    for e in c.get("events", []):
        print(f"  event {e['t']:.1f}s {e['event']} {json.dumps(e.get('payload', {}), ensure_ascii=False)[:160]}")
    for heard in sounds(folder, c["t"] - a.seconds, c["t"] + 1.0):
        print(f"  sound {heard}")
    if c["outcome"]:
        print(f"outcome: {c['outcome']['kind']} {c['outcome'].get('ref', '')}")
    if c["kind"] == "talk" and (folder / "talk" / f"{c['id']}.wav").exists():
        print(f"voice: {folder / 'talk' / (c['id'] + '.wav')}")
    clip, sheet = cut(folder, c, a.seconds, 1.0)
    if clip:
        print(f"clip: {clip}  ({a.seconds:g} s before, 1 s after)")
    if sheet:
        print(f"sheet: {sheet}")
    return 0


def cmd_close(gk: Gk, a: argparse.Namespace) -> int:
    folder = pick(gk.base, a.dir)
    need_over(folder)
    said = [comment_of(folder, cid) for cid in dict.fromkeys(a.ids)]
    if done := [c["id"] for c in said if c["outcome"]]:
        sys.exit(f"closed already: {', '.join(done)}")
    if mute := [c["id"] for c in said if not c["text"]]:
        if not a.words:
            sys.exit(f"no words were heard in {', '.join(mute)}: listen with the director, then --words")
    row = feedback.described(a, gk.root)
    feedback.append(gk.root, {"playtest": folder.name, "ids": [c["id"] for c in said],
                              "words": [a.words] if a.words else [c["text"] for c in said], **row})
    for c in said:
        append(folder / "outcomes.jsonl", {"id": c["id"], "kind": row["became"], "ref": row["ref"], "unix": round(time.time(), 3)})
    print(f"{', '.join(c['id'] for c in said)}: {row['became']} {row['ref']}  (design/feedback.jsonl: commit it with your work)")
    return 0


def cmd_open(gk: Gk, a: argparse.Namespace) -> int:
    left = 0
    for folder in ([pick(gk.base, a.dir)] if a.dir else playtests(gk.base)):
        if not is_over(folder):
            print(f"{folder.name}  is still being played: gk playtest wait")
            continue
        for c in comments(folder):
            if not c["outcome"]:
                if left == 0:
                    print("comments with no outcome yet (gk playtest show <id>, then close):")
                left += 1
                print(f"{folder.name}  {line_of(c, folder)}")
    if left == 0:
        print("every comment has an outcome")
    return 0


# ------------------------------------------------------------------ cli

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="gk playtest", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("play")
    s.add_argument("scene", nargs="?")
    s.add_argument("--no-record", action="store_true", help="no film (comments, stills and sound still work)")
    s.add_argument("--no-mic", action="store_true", help="no talk key")
    s.add_argument("--fake-mic", help="a wav file stands in for the microphone (tests)")
    s.add_argument("--model", default="small.en", help="faster-whisper model: tiny.en, base.en, small.en, medium.en")
    s.add_argument("--bench", type=float, default=0, help="switch the film on and off every N seconds, for `gk playtest frames`")
    s.add_argument("--encoder", help=argparse.SUPPRESS)  # tests: h264_nvenc, h264_amf or libx264
    s.add_argument("--seconds", type=float, default=0, help="the game quits by itself after this long (tests)")
    s.add_argument("--vsync-off", action="store_true", help="with --bench: frame times show the cost, not the screen's rate")
    for name in COMMANDS:
        s = sub.add_parser(name)
        s.add_argument("--dir", help="a playtest folder name; default: the newest")
        if name == "show":
            s.add_argument("id")
            s.add_argument("--seconds", type=float, default=10.0)
        if name == "close":
            s.add_argument("ids", nargs="+", help="comments that are one thing are closed together")
            s.add_argument("--words", help="the director's words when the talk key heard them wrong or they made them clear afterwards")
            feedback.arguments(s)
    return p


def main(argv: list[str], gk: Gk) -> int:
    game_args: list[str] = []
    if "--" in argv:
        i = argv.index("--")
        argv, game_args = argv[:i], argv[i + 1:]
    if not argv or argv[0] not in COMMANDS + ("play", "-h", "--help"):
        argv = ["play"] + argv
    a = parser().parse_args(argv)
    if a.cmd == "play":
        if not a.no_record and not shutil.which("ffmpeg"):
            sys.exit("ffmpeg not found: install it, or gk playtest --no-record")
        return cmd_play(gk, a, game_args)
    return {"wait": cmd_wait, "show": cmd_show, "close": cmd_close,
            "open": cmd_open, "frames": cmd_frames}[a.cmd](gk, a)
