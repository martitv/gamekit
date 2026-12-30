"""More builders while nobody sits at the computer. Run: uv run tools/test_away.py"""
# /// script
# requires-python = ">=3.10"
# ///
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import away  # noqa: E402
from away import Signs  # noqa: E402

LONG = away.AWAY_AFTER + 1.0


class AwayTest(unittest.TestCase):
    def is_away(self, *signs: object) -> bool:
        return away.verdict(Signs(*signs))[0]  # type: ignore[arg-type]

    def test_a_long_time_without_hands_and_nothing_on(self) -> None:
        self.assertTrue(self.is_away(LONG))
        self.assertFalse(self.is_away(60.0))

    def test_who_watches_a_video_is_there(self) -> None:
        self.assertFalse(self.is_away(LONG * 9, 5, True))
        for filled in away.FILLED:
            self.assertFalse(self.is_away(LONG, filled, False))

    def test_what_cannot_be_told_counts_as_there(self) -> None:
        self.assertFalse(self.is_away(LONG, 5, None))
        self.assertFalse(self.is_away(LONG, 0, False))
        self.assertFalse(self.is_away(None))
        with self.assertRaises(RuntimeError):
            away.wait(True, lambda: Signs(None))

    def test_locked_is_away_at_once_also_with_music(self) -> None:
        self.assertTrue(self.is_away(5.0, away.LOCKED, True))

    def test_who_says_so_is_away_with_music_on_until_the_mouse_moves(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            note = Path(folder) / "leaving"
            self.assertFalse(away.said_so(note, 500.0, 1000.0))
            note.write_text("1000")
            self.assertTrue(away.said_so(note, 300.0, 1310.0))  # last used at 1010: the last window closed
            self.assertFalse(away.said_so(note, 1.0, 9000.0))  # back
        self.assertTrue(self.is_away(300.0, 5, True, True))
        self.assertFalse(self.is_away(30.0, 5, True, True))

    def test_more_builders_only_while_away(self) -> None:
        self.assertEqual(away.limit(3, {}, 3, False, 20.0), 3)
        self.assertEqual(away.limit(3, {}, 3, True, 20.0), 5)
        self.assertEqual(away.limit(3, {"BUILDERS_AWAY": "4"}, 3, True, 20.0), 4)
        self.assertEqual(away.limit(6, {}, 2, True, 20.0), 6)
        with self.assertRaisesRegex(RuntimeError, "BUILDERS_AWAY"):
            away.limit(3, {"BUILDERS_AWAY": "many"}, 3, False, 20.0)

    def test_not_without_memory(self) -> None:
        self.assertEqual(away.limit(3, {}, 3, True, 4.0), 3)
        self.assertEqual(away.limit(3, {}, 3, True, None), 3)

    def test_waits_until_they_come_back(self) -> None:
        seen = iter([LONG, LONG, 1.0])
        slept: list[float] = []
        away.wait(False, lambda: Signs(next(seen)), slept.append)
        self.assertEqual(len(slept), 2)

    def test_this_computer(self) -> None:
        idle = away.idle_seconds()
        if sys.platform == "win32":
            assert idle is not None
            self.assertGreaterEqual(idle, 0.0)
            self.assertGreater(away.free_gb() or 0.0, 0.0)
        else:
            self.assertIsNone(idle)


if __name__ == "__main__":
    unittest.main()
