"""gk brief: a review brief names only what opens, and its work was seen in the real level. Run: uv run tools/test_brief.py"""
# /// script
# requires-python = ">=3.10"
# ///
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import brief_check  # noqa: E402


class BriefTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "worktree"
        self.media = Path(tmp.name) / "main" / "design" / "media"
        for f in (self.root / "design/style/vfx.md", self.root / ".gk/review/7/r1/motion/a_01.png", self.media / "refs/combat/arc.mp4"):
            f.parent.mkdir(parents=True)
            f.write_bytes(b"x")

    def missing(self, text: str) -> list[str]:
        brief = self.root / ".gk/review/7/brief.md"
        brief.write_text(text, encoding="utf-8")
        return brief_check.missing(self.root, self.media, brief)

    def test_what_is_there_passes(self) -> None:
        whole = (self.media / "refs/combat/arc.mp4").as_posix()
        self.assertEqual(self.missing(f"- Guides: `design/style/vfx.md`, {whole}.\n- in .gk/review/7/r1/motion: a_*\n- .gk/review/7/r1/motion/a_*.png"), [])

    def test_media_named_in_the_worktree_is_refused_and_says_where_it_is(self) -> None:
        wrong = self.missing("References: design/media/refs/combat/arc.mp4 (video)")
        self.assertEqual(len(wrong), 1)
        self.assertIn((self.media / "refs/combat/arc.mp4").as_posix(), wrong[0])

    def test_a_guide_or_capture_that_is_not_there_is_refused(self) -> None:
        self.assertEqual(len(self.missing("`design/style/nope.md`, .gk/review/7/r2/on, .gk/review/7/r1/motion/b_*.png")), 3)

    def test_the_words_of_a_brief_are_no_paths(self) -> None:
        self.assertEqual(self.missing("dry and/or wet, 2/3 of it, https://example.com/design/x.png, `gk trace <file>`"), [])

    def test_the_command_refuses_too(self) -> None:
        (self.root / "kit.json").write_text(json.dumps({"real_level": {"name": "the harbour", "holds": ["scripts/harbour.gd"]}}), encoding="utf-8")
        self.missing("design/style/nope.md")
        self.assertEqual(brief_check.main(self.root, self.media, 7), 1)
        self.missing("design/style/vfx.md")
        self.assertEqual(brief_check.main(self.root, self.media, 7), 1, "no capture in the real level")
        self.missing("design/style/vfx.md\nNot in the real level: a menu")
        self.assertEqual(brief_check.main(self.root, self.media, 7), 0)
        self.assertEqual(brief_check.main(self.root, self.media, 8), 1, "no brief at all")


class RealLevelTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.brief = self.root / ".gk/review/7/brief.md"
        self.write(".gk/review/7/brief.md", "A1: it burns")
        self.write("kit.json", json.dumps({"real_level": {"name": "the harbour", "holds": ["scripts/harbour.gd"]}}))
        self.write("game/scenes/harbour.tscn", '[ext_resource type="Script" path="res://scripts/harbour.gd" id="level"]')
        self.write("game/scenes/quay.tscn", '[ext_resource type="PackedScene" path="res://scenes/harbour.tscn" id="base"]')
        self.write("game/demo/crane.tscn", '[ext_resource type="PackedScene" path="res://scenes/quay.tscn" id="level"]')
        self.write("game/demo/hall.tscn", '[ext_resource type="Script" path="res://demo/hall.gd" id="try"]')
        self.write("game/demo/hall.gd", "## By hand: res://scenes/quay.tscn\nextends Node")

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def capture(self, folder: str, scene: str) -> None:
        self.write(f".gk/review/7/{folder}/capture.json", json.dumps({"scene": f"res://{scene}"}))

    def off(self) -> str:
        return brief_check.off_level(self.root, self.brief)

    def test_only_a_grey_hall_is_refused_and_named(self) -> None:
        self.assertIn("no capture at all", self.off())
        self.capture("r1/on", "demo/hall.tscn")
        self.assertIn("nobody saw it in the harbour, only in: res://demo/hall.tscn", self.off())

    def test_one_capture_in_the_real_level_is_enough_in_whatever_folder(self) -> None:
        self.capture("r1/on", "demo/hall.tscn")
        self.capture("w3/tower", "demo/crane.tscn")
        self.assertEqual(self.off(), "")

    def test_a_level_that_a_script_loads_counts(self) -> None:
        self.write("game/demo/hall.gd", 'const LEVEL: String = "res://scenes/quay.tscn"')
        self.capture("r1/on", "demo/hall.tscn")
        self.assertEqual(self.off(), "")

    def test_what_cannot_be_read_does_not_count(self) -> None:
        self.write(".gk/review/7/r1/capture.json", "{")
        self.write(".gk/review/7/r2/capture.json", "[]")
        self.capture("r3", "demo/gone.tscn")
        self.assertTrue(self.off())

    def test_the_brief_may_say_why_not_but_with_a_reason(self) -> None:
        for text, passes in (("- Not in the real level: a menu", True), ("Not in the real level:", False), ("Not in the real level:\nA1: x", False), ("Not in the real level: <why>", False)):
            self.brief.write_text(text, encoding="utf-8")
            self.assertEqual(self.off() == "", passes, text)

    def test_a_game_that_has_named_no_real_level_is_not_held_up(self) -> None:
        self.write("kit.json", "{}")
        self.assertEqual(self.off(), "")

    def test_what_kit_json_names_is_there(self) -> None:
        root = Path(__file__).parents[1]
        for path in brief_check.kit.load(root)["real_level"]["holds"]:
            self.assertTrue((root / "game" / path).exists(), path)


if __name__ == "__main__":
    unittest.main()
