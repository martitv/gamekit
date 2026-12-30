"""gk playtest without a game, a GPU, a microphone or a model. Run: uv run tools/test_playtest.py"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy>=1.26"]
# ///
import argparse
import contextlib
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import playtest  # noqa: E402
import playtest_hear  # noqa: E402
import stale  # noqa: E402


GOOD = ("--about", "rat", "--kind", "fun", "--cause", "good")


def write(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


class PlaytestTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / ".gk" / "playtest"
        self.folder = self.base / "20261228-120000"
        self.folder.mkdir(parents=True)
        (self.root / "design").mkdir()
        (self.root / "design" / "guide.md").write_text("x", encoding="utf-8")
        write(self.folder / "comments.jsonl", [
            {"id": "c1", "kind": "chat", "text": "the rat is stuck", "t": 3.0, "game": {"position": [1, 0, 2], "holds": "a lamp"}},
            {"id": "c2", "kind": "talk", "text": "", "t": 9.5, "game": {}},
        ])
        (self.folder / "game.json").write_text(json.dumps({"started": 1000.0, "mix_rate": 48000, "channels": 2}), encoding="utf-8")
        self.gk = playtest.Gk(self.root, self.base, self.root / "game", lambda: "godot", lambda: [], lambda s: s, lambda: {})

    def run_cmd(self, *argv: str) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            playtest.main(list(argv), self.gk)
        return out.getvalue()

    def test_a_half_written_line_waits(self) -> None:
        (self.folder / "heard.jsonl").write_text('{"id": "c1", "text": "a"}\n{"id": "c2", "te', encoding="utf-8")
        self.assertEqual([r["id"] for r in playtest.rows(self.folder / "heard.jsonl")], ["c1"])

    def test_a_spoken_comment_has_no_words_until_heard(self) -> None:
        self.assertIsNone(playtest.comments(self.folder)[1]["text"])
        write(self.folder / "heard.jsonl", [{"id": "c2", "text": "the roll is too short"}])
        self.assertEqual(playtest.comments(self.folder)[1]["text"], "the roll is too short")

    def test_a_talk_in_which_nobody_spoke_is_no_comment(self) -> None:
        write(self.folder / "heard.jsonl", [{"id": "c2", "text": "", "nothing": True}])
        self.assertEqual([c["id"] for c in playtest.comments(self.folder)], ["c1"])
        self.assertIn("nobody spoke: c2", playtest.silent_line(self.folder))

    def test_in_doubt_a_talk_stays_a_comment(self) -> None:
        for row in ({"text": ""}, {"text": "", "error": "microphone: gone"}, {"text": "hm", "nothing": True}):
            (self.folder / "heard.jsonl").write_text(json.dumps({"id": "c2", **row}) + "\n", encoding="utf-8")
            self.assertEqual([c["id"] for c in playtest.comments(self.folder)], ["c1", "c2"], row)
            self.assertEqual(playtest.silent_line(self.folder), "", row)

    def test_the_end_is_written_whole(self) -> None:
        playtest.write_end(self.folder, failed=["no window"])
        self.assertEqual(playtest.end_of(self.folder)["failed"], ["no window"])
        self.assertEqual([p.name for p in self.folder.glob("ended*")], ["ended.json"])

    def end(self, folder: Path | None = None) -> None:
        ((folder or self.folder) / "ended.json").write_text("{}", encoding="utf-8")

    def test_nothing_is_read_or_acted_on_while_the_director_plays(self) -> None:
        for argv in (("show", "c1"), ("close", "c1", *GOOD, "--answer", "ok")):
            with self.assertRaises(SystemExit) as stop:
                self.run_cmd(*argv)
            self.assertIn("still playing", str(stop.exception))
        self.assertNotIn("the rat is stuck", self.run_cmd("open"))
        self.end()
        self.assertIn("the rat is stuck", self.run_cmd("open"))

    def test_a_playtest_that_was_cut_off_counts_as_over(self) -> None:
        self.assertFalse(playtest.is_over(self.folder))
        long_ago = time.time() - playtest.SILENT - 10
        for p in [*self.folder.iterdir(), self.folder]:
            os.utime(p, (long_ago, long_ago))
        self.assertTrue(playtest.is_over(self.folder))

    def test_wait_ends_with_all_comments_when_the_playtest_ends(self) -> None:
        self.end()
        out: list[str] = []
        watcher = threading.Thread(target=lambda: out.append(self.run_cmd("wait")), daemon=True)
        watcher.start()
        time.sleep(0.5)
        new = self.base / "20261228-130000"
        new.mkdir()
        write(new / "comments.jsonl", [{"id": f"c{n}", "kind": "chat", "text": f"new {n}", "t": 1.0, "game": {}} for n in (1, 2)])
        time.sleep(1.5)
        self.assertTrue(watcher.is_alive(), "comments are there, but it is still being played")
        (new / "ended.json").touch()
        time.sleep(1.5)
        self.assertTrue(watcher.is_alive(), "ended.json has no text yet")
        self.end(new)
        watcher.join(5)
        self.assertFalse(watcher.is_alive())
        self.assertIn("new 1", out[0])
        self.assertIn("new 2", out[0])
        self.assertNotIn("stuck", out[0], "not the older one")

    def test_a_comment_knows_the_sounds_before_it(self) -> None:
        def on(n: int, t: float, file: str, bus: str = "SFX") -> dict:
            return {"n": n, "on": t, "file": file, "bus": bus, "db": -6.0, "node": "Rat"}
        write(self.folder / "sounds.jsonl", [
            on(1, 0.1, "music.ogg", "Music"), on(2, 1.0, "old.wav"), {"n": 2, "off": 1.5}, on(3, 8.0, "hit.wav"), {"n": 3, "off": 8.4},
            on(4, 9.0, "hit.wav"), {"n": 4, "off": 9.4}, on(5, 20.0, "later.wav"), {"n": 5, "off": 21.0}])
        heard = playtest.sounds(self.folder, 5.0, 10.0)
        self.assertEqual(len(heard), 2, heard)
        self.assertIn("hit.wav x2  from 9.0s", heard[0])
        self.assertIn("music.ogg  from 0.1s, still playing", heard[1])
        self.end()
        self.assertIn("sound hit.wav", self.run_cmd("show", "c2"))

    def test_comments_that_are_one_thing_close_together_into_the_log(self) -> None:
        self.end()
        with self.assertRaises(SystemExit):
            self.run_cmd("close", "c1", *GOOD, "--guide", "design/nothing.md")
        with self.assertRaises(SystemExit):
            self.run_cmd("close", "c1", "c2", *GOOD, "--issue", "340")  # c2 was never heard
        self.assertFalse((self.root / "design" / "feedback.jsonl").exists(), "refused: nothing written")
        write(self.folder / "heard.jsonl", [{"id": "c2", "text": "stuck again"}])
        self.run_cmd("close", "c1", "c2", "--about", "rat", "--kind", "bug", "--cause", "bug", "--caught", "tests", "--note", "no path", "--issue", "#340")
        row = playtest.rows(self.root / "design" / "feedback.jsonl")[0]
        self.assertEqual((row["words"], row["ids"], row["ref"]), (["the rat is stuck", "stuck again"], ["c1", "c2"], "340"))
        self.assertIn("every comment has an outcome", self.run_cmd("open"))
        with self.assertRaises(SystemExit):
            self.run_cmd("close", "c1", *GOOD, "--answer", "twice")

    def test_the_film_is_one_window_never_the_desktop(self) -> None:
        cmd = " ".join(playtest.film_cmd(self.folder, 4242, 1000.5, "h264_nvenc"))
        self.assertIn("gfxcapture=hwnd=4242", cmd)
        for whole_screen in ("ddagrab", "monitor_idx", "desktop", "gdigrab"):
            self.assertNotIn(whole_screen, cmd)
        self.assertIn("RTCTIME-1000500000", cmd, "stamped on the clock of the sound")
        self.assertIn("matroska", cmd, "readable while it grows, and after a crash")

    def test_frame_times_with_the_film_on_and_off(self) -> None:
        lines = [f"{t},{7000 if t < 10000 else 9000}" for t in range(0, 20000, 7)]
        (self.folder / "frames.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        write(self.folder / "bench.jsonl", [{"film": False, "unix": 1010.0}])
        (self.folder / "film.json").write_text("{}", encoding="utf-8")
        split = playtest.split_by_film(self.folder)
        self.assertEqual(split["film on"]["median_ms"], 7.0)
        self.assertEqual(split["film off"]["median_ms"], 9.0)

    def test_the_film_part_that_has_the_moment(self) -> None:
        for name in ("film.mkv", "film-1030.mkv"):
            (self.folder / name).write_bytes(b"x")
        self.assertEqual(playtest.film_part(self.folder, 12.0, 1000.0).name, "film.mkv")
        self.assertEqual(playtest.film_part(self.folder, 31.0, 1000.0).name, "film-1030.mkv")

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_a_clip_of_the_seconds_before_keeps_picture_and_sound_together(self) -> None:
        # a film that starts 1.5 s after the sound, as a real one does
        film = self.folder / "film.mkv"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=30:duration=8",
                        "-vf", "setpts=PTS+1.5/TB", "-c:v", "libx264", "-g", "30", "-f", "matroska", str(film)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=10",
                        "-ac", "2", "-f", "f32le", str(self.folder / "sound.f32")], check=True)
        c = playtest.comments(self.folder)[0]
        c["t"] = 7.0
        for packed in (False, True):  # while it records, and after the end when the sound is flac
            if packed:
                playtest.pack_sound(self.folder, json.loads((self.folder / "game.json").read_text(encoding="utf-8")))
                self.assertFalse((self.folder / "sound.f32").exists())
            clip, sheet = playtest.cut(self.folder, c, 4.0, 1.0)
            self.assertTrue(clip and clip.exists())
            probe = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,start_time,duration",
                                               "-of", "json", str(clip)], capture_output=True, text=True).stdout)["streams"]
            self.assertEqual(sorted(s["codec_type"] for s in probe), ["audio", "video"])
            for stream in probe:
                self.assertAlmostEqual(float(stream["start_time"]), 0.0, delta=0.05, msg=stream["codec_type"])
                self.assertAlmostEqual(float(stream["duration"]), 5.0, delta=0.1, msg=stream["codec_type"])
            self.assertTrue(sheet and sheet.exists())


    def play(self) -> tuple[int, str]:
        """`godot` here is Python, which does not know --path and closes at once."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = playtest.main(["play", "--no-mic", "--no-record"], self.gk)
        return code, out.getvalue()

    def test_a_game_that_does_not_come_up_stops_the_playtest_and_says_why(self) -> None:
        self.gk.godot = lambda: sys.executable
        self.gk.godot_env = lambda: dict(os.environ)
        code, said = self.play()
        self.assertEqual(code, 1)
        self.assertIn("PLAYTEST STOPPED", said)
        self.assertIn("closed before it was up", said)
        self.assertTrue(playtest.is_over(playtest.playtests(self.base)[-1]), "a waiting session is not left hanging")

    def test_no_game_starts_when_the_import_failed(self) -> None:
        self.gk.ready = lambda: False
        code, said = self.play()
        self.assertEqual(code, 1)
        self.assertIn("import failed", said)
        self.assertEqual(playtest.playtests(self.base), [self.folder], "no playtest was made")

    def test_a_script_error_at_the_start_is_trouble_at_once(self) -> None:
        (self.folder / "game.json").unlink()
        error = 'SCRIPT ERROR: Parse Error: Could not find type "PlaytestSounds" in the current scope.'
        (self.folder / "game.log").write_text(f"Godot Engine\n{error}\n   at: reload\nERROR: a missing foot\n", encoding="utf-8")
        begun = time.monotonic()
        self.assertEqual(playtest.start_trouble(self.folder, lambda: True, 30), [error])
        self.assertLess(time.monotonic() - begun, 5)

    def test_an_error_while_the_game_runs_stops_it_only_if_the_keys_stay_away(self) -> None:
        error = "SCRIPT ERROR: Invalid access to property or key 'x' on a base object of type 'Nil'."
        (self.folder / "game.log").write_text(error + "\n", encoding="utf-8")
        self.assertEqual(playtest.start_trouble(self.folder, lambda: True, 30), [])
        (self.folder / "game.json").unlink()
        self.assertIn(error, playtest.start_trouble(self.folder, lambda: True, 30, 0.2))

    def test_silence_from_the_game_is_trouble_and_game_json_is_not(self) -> None:
        self.assertEqual(playtest.start_trouble(self.folder, lambda: True, 0.2), [])
        (self.folder / "game.json").unlink()
        self.assertIn("did not come up", playtest.start_trouble(self.folder, lambda: True, 0.2)[0])


class StaleTest(unittest.TestCase):
    """The caches Godot writes at an import, against the files a `git pull` brings after it."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.game = Path(tmp.name)
        (self.game / ".godot" / "editor").mkdir(parents=True)
        (self.game / "scripts").mkdir()
        (self.game / "scripts" / "rat.gd").write_text("class_name Rat\nextends Node\n", encoding="utf-8")
        for name in ("squeak.wav", "squeak.wav.import"):
            (self.game / name).write_text("x", encoding="utf-8")
            os.utime(self.game / name, (1000, 1000))
        (self.game / ".godot" / "global_script_class_cache.cfg").write_text(
            'list=[{\n"base": &"Node",\n"class": &"Rat",\n"icon": "",\n"path": "res://scripts/rat.gd"\n}]\n', encoding="utf-8")
        (self.game / ".godot" / "editor" / "filesystem_cache10").write_text(
            "hash\n::res://::1000\nsqueak.wav::AudioStreamWAV::1::1000::1000::1::::<><>\n"
            "::res://scripts/::1000\nrat.gd::GDScript::2::1000::0::1::::<>Node<>\n", encoding="utf-8")

    def test_nothing_new_needs_no_import(self) -> None:
        self.assertEqual(stale.reasons(self.game), [])

    def test_an_edited_script_needs_no_import(self) -> None:
        (self.game / "scripts" / "rat.gd").write_text("class_name Rat\nextends Node\nvar tail: int\n", encoding="utf-8")
        self.assertEqual(stale.reasons(self.game), [])

    def test_a_new_class_name_is_stale(self) -> None:
        (self.game / "scripts" / "sounds.gd").write_text("@tool class_name PlaytestSounds extends RefCounted\n", encoding="utf-8")
        self.assertEqual(stale.reasons(self.game), ["new class PlaytestSounds (res://scripts/sounds.gd)"])

    def test_a_moved_or_removed_class_is_stale(self) -> None:
        (self.game / "scripts" / "rat.gd").rename(self.game / "rat.gd")
        self.assertEqual(stale.reasons(self.game), ["new class Rat (res://rat.gd)"])
        (self.game / "rat.gd").unlink()
        self.assertEqual(stale.reasons(self.game), ["class Rat is gone"])

    def test_a_changed_asset_and_a_new_scene_are_stale(self) -> None:
        os.utime(self.game / "squeak.wav", (2000, 2000))
        (self.game / "den.tscn").write_text("x", encoding="utf-8")
        self.assertEqual(sorted(stale.reasons(self.game)), ["changed res://squeak.wav", "new res://den.tscn"])

    def test_a_checkout_that_was_never_imported_is_stale(self) -> None:
        shutil.rmtree(self.game / ".godot")
        self.assertEqual(stale.reasons(self.game), ["never imported"])


class HearTest(unittest.TestCase):
    def test_glossary_words_come_back_whole(self) -> None:
        terms = ["Harbourmaster", "Long jump", "Locker", "Checkpoint"]
        self.assertEqual(playtest_hear.fix_terms("The Harbour Master is at the check-point", terms), "The Harbourmaster is at the Checkpoint")
        self.assertEqual(playtest_hear.fix_terms("my long jump missed the harbourmaster", terms), "my long jump missed the harbourmaster")

    def test_glossary_terms_are_the_first_column(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "u.md"
            p.write_text("| Term | Definition |\n| --- | --- |\n| Harbour | x |\n| Main hand | y |\n", encoding="utf-8")
            self.assertEqual(playtest_hear.glossary_terms(p), ["Harbour", "Main hand"])

    def test_only_a_sure_silence_is_nothing(self) -> None:
        import numpy as np

        class Ears:
            model_name = "stub"

            def __init__(self, words: str, silent: bool) -> None:
                self.words, self.silent = words, silent

            def text(self, samples) -> str:
                if self.words == "broken":
                    raise RuntimeError("no memory")
                return self.words

            def is_silent(self, samples) -> bool:
                return self.silent

        def row(count: int, open_for: float, ears) -> dict:
            return playtest_hear.heard_row("c1", np.zeros(count, dtype=np.float32), open_for, ears)

        self.assertTrue(row(32000, 2.0, Ears("", True)).get("nothing"), "no words, no voice")
        self.assertTrue(row(0, 0.1, Ears("", True)).get("nothing"), "over before the microphone gave anything")
        self.assertNotIn("nothing", row(32000, 2.0, Ears("", False)), "perhaps a voice")
        self.assertNotIn("nothing", row(32000, 2.0, Ears("hello", True)), "words")
        self.assertNotIn("nothing", row(32000, 2.0, None), "nobody listened")
        self.assertIn("error", row(0, 5.0, Ears("", True)), "a broken microphone is not silence")
        self.assertNotIn("nothing", row(0, 5.0, Ears("", True)))
        broken = row(32000, 2.0, Ears("broken", True))
        self.assertIn("no memory", broken["error"])
        self.assertNotIn("nothing", broken)

    def test_the_microphone_is_open_only_between_on_and_off(self) -> None:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            folder = Path(tmp)
            voice = folder / "voice.wav"
            with wave.open(str(voice), "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
                w.writeframes(b"\x10\x00" * 16000 * 5)
            server = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            server.bind(("127.0.0.1", 0))
            mic = playtest_hear.FakeMic(voice)
            serving = threading.Thread(target=playtest_hear.serve, args=(folder, mic, None, server))
            serving.start()
            game = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            game.settimeout(5)
            port = server.getsockname()[1]
            self.assertIsNone(mic.stream, "closed before the key")
            game.sendto(b"on c1", ("127.0.0.1", port))
            self.assertEqual(game.recv(64), b"open c1")
            self.assertIsNotNone(mic.stream, "open while held")
            time.sleep(0.6)
            game.sendto(b"off c1", ("127.0.0.1", port))
            self.assertEqual(game.recv(64), b"closed c1")
            self.assertIsNone(mic.stream, "closed when let go")
            game.sendto(b"on c2", ("127.0.0.1", port))
            self.assertEqual(game.recv(64), b"open c2")
            self.assertEqual(game.recv(64), b"closed c2", "the game went quiet: closed by itself")
            self.assertIsNone(mic.stream)
            game.sendto(b"on c2", ("127.0.0.1", port))  # it was on its way already
            time.sleep(0.3)
            self.assertIsNone(mic.stream, "a closed talk is not recorded over")
            game.sendto(b"quit", ("127.0.0.1", port))
            serving.join(10)
            heard = [json.loads(l) for l in (folder / "heard.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([h["id"] for h in heard], ["c1", "c2"])
            self.assertAlmostEqual(heard[0]["seconds"], 0.6, delta=0.3)
            self.assertTrue((folder / "talk" / "c1.wav").exists())
            game.close()
            server.close()


if __name__ == "__main__":
    unittest.main()
