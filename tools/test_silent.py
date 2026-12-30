"""Windows a session opens make no sound; the director's do. Run: uv run tools/test_silent.py"""
# /// script
# requires-python = ">=3.10"
# ///

import os
import unittest
from unittest import mock

import gk


class Silent(unittest.TestCase):
    def window(self, **env: str) -> list[str]:
        with mock.patch.dict(os.environ, env):
            for key in ("CLAUDECODE", "GK_SOUND"):
                if key not in env:
                    os.environ.pop(key, None)
            return gk.on_screen()

    def test_a_session_is_silent(self) -> None:
        self.assertIn("Dummy", self.window(CLAUDECODE="1"))

    def test_a_person_hears_it(self) -> None:
        self.assertNotIn("Dummy", self.window())

    def test_a_session_can_turn_it_on(self) -> None:
        self.assertNotIn("Dummy", self.window(CLAUDECODE="1", GK_SOUND="1"))


class RunIsAPlaytest(unittest.TestCase):
    def asked(self, *argv: str, **env: str) -> list[str]:
        with mock.patch.dict(os.environ, env), mock.patch.object(gk.shutil, "which", return_value="ffmpeg"):
            if "CLAUDECODE" not in env:
                os.environ.pop("CLAUDECODE", None)
            return gk.for_a_person(list(argv))

    def test_a_person_gets_the_comment_keys(self) -> None:
        self.assertEqual(self.asked("run", "demo/a.tscn", "--", "--move=x"), ["playtest", "demo/a.tscn", "--", "--move=x"])

    def test_so_does_the_director_when_a_session_opens_it(self) -> None:
        self.assertEqual(self.asked("run", "demo/a.tscn", "--sound", CLAUDECODE="1"), ["playtest", "demo/a.tscn"])

    def test_a_session_by_itself_does_not(self) -> None:
        self.assertEqual(self.asked("run", "demo/a.tscn", CLAUDECODE="1"), ["run", "demo/a.tscn"])

    def test_nor_does_who_measures_on_another_card(self) -> None:
        self.assertEqual(self.asked("run", "--gpu", "1", "demo/a.tscn"), ["run", "--gpu", "1", "demo/a.tscn"])


if __name__ == "__main__":
    unittest.main()
