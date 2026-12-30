"""The feedback log and its retrospective. Run: uv run tools/test_feedback.py"""
# /// script
# requires-python = ">=3.10"
# ///
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import feedback  # noqa: E402

WRONG = ("--about", "rat", "--kind", "sound", "--cause", "not-followed", "--caught", "review-gate", "--note", "the guide says wet, this is dry",
         "--step", "build", "--source", "assets/audio/x.wav")


class FeedbackTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "design").mkdir()

    def run_cmd(self, *argv: str) -> str:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            feedback.main(list(argv), self.root)
        return out.getvalue()

    def test_a_problem_needs_its_why_and_where(self) -> None:
        with self.assertRaises(SystemExit):
            self.run_cmd("add", "too dry", "--about", "rat", "--kind", "sound", "--cause", "misjudged", "--issue", "4")
        with self.assertRaises(SystemExit) as stop:  # a sound was made from something: which link was wrong?
            self.run_cmd("add", "too dry", *WRONG[:10], "--issue", "4")
        self.assertIn("gk trace", str(stop.exception))
        self.run_cmd("add", "love it", "--about", "rat", "--kind", "sound", "--cause", "good", "--answer", "kept")
        self.assertEqual(feedback.rows(self.root)[0]["words"], ["love it"])

    def test_counts_and_the_retrospective(self) -> None:
        self.assertIn("0 comments", self.run_cmd())
        for n in range(feedback.DUE):
            self.assertEqual(feedback.due(self.root), "")
            self.run_cmd("add", f"dry {n}", *WRONG, "--issue", "#7", "--from", "#3")
        self.run_cmd("add", "nice", "--about", "rat", "--kind", "fun", "--cause", "good", "--answer", "kept")
        out = self.run_cmd()
        self.assertIn("16 comments", out)
        self.assertIn("15  not-followed", out)
        self.assertIn("15  review-gate", out)
        self.assertIn("15  build", out)
        self.assertIn("/retro", out)
        rows = feedback.rows(self.root)
        for r in rows:
            r["at"] = "2026-03-01T10:00:00+01:00"
        # the retrospective's line can come before older ones after a merge: time decides, also across time zones
        lines = [{"at": "2026-03-02T10:00:00+01:00", "retro": "not-followed", "changed": "a test"}, *rows,
                 dict(rows[0], at="2026-03-02T09:30:00+00:00", cause="bug")]
        feedback.log_of(self.root).write_text("".join(json.dumps(r) + "\n" for r in lines), encoding="utf-8")
        out = self.run_cmd()
        self.assertIn("1 comments since the last retrospective, 2026-03-02", out)
        self.assertIn("not-followed was 15 of 15 (100%) of all before it, now 0 of 1 (0%)", out)
        self.assertEqual(len(self.run_cmd("list").splitlines()), 1)
        self.assertEqual(len(self.run_cmd("list", "--all", "--cause", "not-followed").splitlines()), 15)


if __name__ == "__main__":
    unittest.main()
