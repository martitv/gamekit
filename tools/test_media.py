"""GDD media never overwrites another file. Run: uv run tools/test_media.py"""
import argparse
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gk  # noqa: E402

FIELDS = ("caption", "prompt", "provider", "model", "parent", "job", "entity")


class MediaTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.cache, self.far = self.root / "design" / "media", self.root / "far"
        self.cache.mkdir(parents=True)
        self.far.mkdir()
        fakes = {"ROOT": self.root, "DESIGN": self.root / "design", "MANIFEST": self.root / "design" / "media.jsonl",
                 "media_cache": lambda: self.cache, "remote_spec": lambda: ("dir", str(self.far)), "who": lambda: "test"}
        for name, fake in fakes.items():
            self.addCleanup(setattr, gk, name, getattr(gk, name))
            setattr(gk, name, fake)

    def run_quiet(self, command, **args) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = command(argparse.Namespace(**args))
        return code, out.getvalue()

    def media(self, action: str) -> tuple[int, str]:
        return self.run_quiet(gk.cmd_media, action=action)

    def capture(self, folder: str, content: str) -> str:
        p = self.root / folder / "clip.mp4"
        p.parent.mkdir(exist_ok=True)
        p.write_text(content)
        return str(p)

    def add(self, ref_id: str, source: str) -> None:
        self.run_quiet(gk.cmd_ref, action="add", section="boss", id=ref_id, source=source, state="candidate",
                       kind="auto", director=False, **dict.fromkeys(FIELDS))

    def file_of(self, ref_id: str) -> Path:
        return self.cache / gk.read_jsonl(gk.DESIGN / "refs" / "boss.jsonl", "id")[ref_id]["file"]

    def write(self, base: Path, rel: str, content: str) -> Path:
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return p

    def test_two_captures_with_one_name_both_survive(self) -> None:
        self.add("one", self.capture("a", "first"))
        self.add("two", self.capture("b", "second"))
        self.assertEqual(self.file_of("one").read_text(), "first")
        self.assertEqual(self.file_of("two").read_text(), "second")
        self.assertEqual(gk.ledger_errors(), [])

    def test_a_refused_id_copies_nothing(self) -> None:
        self.add("one", self.capture("a", "first"))
        before = gk.local_media()
        with self.assertRaises(SystemExit):
            self.add("one", self.capture("b", "second"))
        self.assertEqual(gk.local_media(), before)
        self.assertEqual(self.file_of("one").read_text(), "first")

    def test_two_snapshots_in_one_second_both_survive(self) -> None:
        for folder in ("a", "b"):
            self.run_quiet(gk.cmd_snapshot, file=self.capture(folder, folder), issue="1", stage="after", note="", section="")
        self.assertEqual(sorted(p.read_text() for p in gk.local_media().values()), ["a", "b"])

    def test_check_finds_entries_that_share_a_file(self) -> None:
        for ref_id in ("one", "two"):
            gk.append_jsonl(gk.DESIGN / "refs" / "boss.jsonl", {"id": ref_id, "file": "refs/boss/clip.mp4"})
        self.assertEqual(len(gk.ledger_errors()), 1)
        self.assertIn("boss/one, boss/two", gk.ledger_errors()[0])

    def test_pull_keeps_a_file_that_was_never_pushed(self) -> None:
        mine = self.write(self.cache, "refs/boss/clip.mp4", "shared")
        self.media("push")
        mine.write_text("mine")
        code, out = self.media("pull")
        self.assertEqual((code, mine.read_text()), (0, "mine"))
        self.assertIn("kept 1", out.splitlines()[-1])

    def test_pull_updates_an_old_version_and_gets_missing_files(self) -> None:
        model = self.write(self.cache, "sources/boss.glb", "v1")
        other = self.write(self.cache, "refs/boss/a.png", "a")
        self.media("push")
        model.write_text("v2")
        self.media("push")
        model.write_text("v1")
        other.unlink()
        self.media("pull")
        self.assertEqual((model.read_text(), other.read_text()), ("v2", "a"))

    def test_push_never_replaces_a_shared_reference(self) -> None:
        mine = self.write(self.cache, "refs/boss/clip.mp4", "shared")
        self.media("push")
        mine.write_text("mine")
        self.assertEqual(self.media("push")[0], 1)
        self.assertEqual((self.far / "refs/boss/clip.mp4").read_text(), "shared")

    def test_push_does_not_bring_back_an_old_version(self) -> None:
        model = self.write(self.cache, "sources/boss.glb", "v1")
        self.media("push")
        model.write_text("v2")
        self.media("push")
        model.write_text("v1")
        self.media("push")
        self.assertEqual((self.far / "sources/boss.glb").read_text(), "v2")


class LedgerTest(unittest.TestCase):
    def test_no_two_entries_share_a_file(self) -> None:
        """Also in `gk check`, which CI skips for a change of only design/."""
        self.assertEqual(gk.ledger_errors(), [])


class GutSummaryTest(unittest.TestCase):
    def test_a_failure_names_its_test(self) -> None:
        log = ("\x1b[31m    [Failed]:  \x1b[0mearlier in the log\n= Run Summary\n==\nres://test/a/test_x.gd\n\x1b[0m- test_y\n"
               "\x1b[31m    [Failed]:  \x1b[0mUnexpected Errors:\n    [1] <engine-0>Parameter is null.\n          at line 77\n\nTotals\n------\n")
        self.assertEqual(gk.failures(log), ["res://test/a/test_x.gd test_y: Unexpected Errors:", "    [1] <engine-0>Parameter is null.", "    at line 77"])
        self.assertEqual(gk.failures("x\n  [Failed]: no summary, it crashed\n"), ["[Failed]: no summary, it crashed"])


if __name__ == "__main__":
    unittest.main()
