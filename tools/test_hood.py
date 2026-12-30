"""The tab "Under the hood" says only what was measured, and `gk land` asks for its line. Run: uv run tools/test_hood.py"""
# /// script
# requires-python = ">=3.10"
# ///
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gdd_hood as hood  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CFG = {"runs": [["demo/x.tscn", "--of=street"]], "assets": "game/assets", "code": "game/scripts",
       "tiles": [{"key": "street_ms", "label": "A picture", "unit": "ms", "says": "One picture."}, {"key": "never", "label": "Nobody measured this"}]}


def at(day: int, **row) -> dict:
    return {"at": f"2026-03-{day:02}T12:00:00+00:00", **row}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root, self.work = Path(tmp.name), Path(tmp.name) / ".gk"
        for name, text in {"design/page/hood.json": json.dumps(CFG), "game/assets/a.png": "x" * 2_000_000, "game/scripts/deep/long.gd": "a\nb\nc\n",
                           "game/scripts/short.gd": "a\n", "game/scripts/note.txt": "no code\n"}.items():
            file = self.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8", newline="\n")
        for args in (["init", "-q", "-b", "task/12-x"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)
        self.played: list[list[str]] = []

    def gk(self, *argv: str, logs: tuple[str, ...] = ()) -> tuple[int, str]:
        left = list(logs)

        def play(scene: list[str]) -> str:
            self.played.append(scene)
            return left.pop(0)

        with contextlib.redirect_stdout(io.StringIO()) as out:
            return hood.main(list(argv), self.root, self.work, play), out.getvalue()


class Add(Base):
    def test_a_line_belongs_to_the_ticket_of_the_branch(self) -> None:
        self.gk("add", "It starts sooner", "--kind", "speed", "--was", "17.6 s", "--now", "6.0 s")
        row = hood.rows(self.root)[0]
        self.assertEqual((row["issue"], row["text"], row["was"], row["now"]), (12, "It starts sooner", "17.6 s", "6.0 s"))

    def test_a_number_before_needs_one_after(self) -> None:
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.gk("add", "It starts sooner", "--kind", "speed", "--was", "17.6 s")
        self.assertEqual(hood.rows(self.root), [])


class Measure(Base):
    LOG = "Godot\n[hood] with Card, 2560x1440\n[hood] street_ms {}\n[hood] street_ms {}\r\n"

    def test_files_and_the_middle_of_two_rounds(self) -> None:
        code, _ = self.gk("measure", logs=(self.LOG.format(4, 5),))
        files, game = hood.rows(self.root)
        self.assertEqual(code, 0)
        self.assertEqual(files["values"], {"assets_mb": 2.0, "assets_files": 1, "code_lines": 4, "code_files": 2})
        self.assertEqual(files["longest"], [["long.gd", 3], ["short.gd", 1]])
        self.assertEqual((game["with"], game["values"]), ("Card, 2560x1440", {"street_ms": 4.5}))
        self.assertEqual(self.played, [["demo/x.tscn", "--of=street"]])

    def test_two_rounds_far_apart_are_told(self) -> None:
        self.assertIn("differ a lot in street_ms", self.gk("measure", logs=(self.LOG.format(4, 9),))[1])

    def test_a_scene_that_says_nothing_writes_nothing(self) -> None:
        self.assertEqual(self.gk("measure", logs=("ERROR: broken",))[0], 1)
        self.assertEqual(hood.rows(self.root), [])

    def test_what_tests_and_release_found_is_taken_once(self) -> None:
        hood.keep(self.work, "test", {"suite_s": 300})
        hood.keep(self.work, "release", {"download_mb": 150})
        for _ in range(2):
            self.gk("measure", "--no-game")
        by = [row["from"] for row in hood.rows(self.root)]
        self.assertEqual((by.count("gk test"), by.count("gk release"), self.played), (1, 1, []))


class Asked(unittest.TestCase):
    def test_a_title_about_it_needs_a_line(self) -> None:
        for title in ("Architecture: one place knows who is alive here (#54)", "The harbour starts in 6 s instead of 17 s (#26)",
                      "Half the download: no picture twice, painted ones as WebP (#45)", "Fire and blasts cost less (#20)"):
            self.assertTrue(hood.missing(title, "", ["game/a.gd"]), title)
            self.assertFalse(hood.missing(title, "", ["game/a.gd", hood.LEDGER]), title)

    def test_others_are_left_alone(self) -> None:
        for title in ("The lighthouse: slow fog, longer nights (#55)", "Three sheds: the cat sleeps in the red one (#59)"):
            self.assertFalse(hood.missing(title, "", []), title)

    def test_or_the_reason_for_none(self) -> None:
        self.assertFalse(hood.missing("A faster dodge", "Closes #1\r\nHood: none, it is how one moves\r\n", []))
        self.assertTrue(hood.missing("A faster dodge", "Hood: none,", []))


class Page(unittest.TestCase):
    def test_only_the_same_card_is_on_the_line(self) -> None:
        found = [at(1, values={"street_ms": 90}, **{"with": "old"}), at(3, values={"street_ms": 4}, **{"with": "new"}), at(2, values={"street_ms": 5}, **{"with": "new"})]
        self.assertEqual([n for _, n in hood.points(found, "street_ms")], [5, 4])

    def test_one_measurement_has_no_line(self) -> None:
        page = hood.page([at(3, values={"street_ms": 4})], CFG, [])
        self.assertNotIn("<svg", page)
        self.assertIn("First measured 3 Mar", page)
        self.assertNotIn("Nobody measured this", page)

    def test_newest_first_with_its_numbers_and_its_pull_request(self) -> None:
        pulls = [{"number": 7, "url": "https://x/7", "body": "Closes #5", "mergedAt": "2026-03-04T00:00:00Z"},
                 {"number": 6, "url": "https://x/6", "body": "Refs #5", "mergedAt": "2026-03-01T00:00:00Z"}]
        page = hood.page([at(1, pr=6, kind="code", text="<Old>"), at(3, issue=5, kind="speed", text="New", was="8 s", now="2 s")], CFG, pulls)
        self.assertLess(page.index("New"), page.index("&lt;Old&gt;"))
        self.assertIn('<a href="https://x/7" target="_blank">#7</a>', page)
        self.assertIn("width:25.0%", page)

    def test_no_bars_for_what_is_not_one_number(self) -> None:
        self.assertNotIn("<i", hood.pair({"was": "33 to 51 ms", "now": "12 to 13 ms"}))
        self.assertNotIn("<i", hood.pair({"was": "2.5 min", "now": "40 s"}))

    def test_empty(self) -> None:
        self.assertIn("Nothing yet", hood.page([], {}, []))


class Ours(unittest.TestCase):
    """The ledger in this checkout."""

    def test_every_row_can_be_shown(self) -> None:
        found = hood.rows(ROOT)
        for row in found:
            hood.when(row["at"])
            if row.get("text"):
                self.assertIn(row["kind"], hood.KINDS)
                self.assertTrue(row.get("pr") or row.get("issue"), row)
            else:
                self.assertTrue(row["values"] and row["from"], row)
        self.assertIn("Under the hood", hood.page(found, hood.config(ROOT), []))


if __name__ == "__main__":
    unittest.main()
