"""Test runs of all sessions share the computer: only so many at once, none without memory. Run: uv run tools/test_turns.py"""
# /// script
# requires-python = ">=3.10"
# ///
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import turns  # noqa: E402

HOLDER = """import sys, time
sys.path.insert(0, sys.argv[1])
import turns
from pathlib import Path
with turns.turn(Path(sys.argv[2]), places=1, memory=lambda: None):
    print("has it", flush=True)
    time.sleep(60)
"""


class Turns(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.shared = Path(tmp.name)
        self.said: list[str] = []
        patch = mock.patch.dict(os.environ)
        patch.start()
        self.addCleanup(patch.stop)
        os.environ.pop("CI", None)

    def turn(self, places: int = 2, memory=lambda: None):
        return turns.turn(self.shared, self.said.append, places, 0.01, memory)

    def later(self, **how) -> tuple[threading.Thread, threading.Event]:
        started = threading.Event()

        def run() -> None:
            with self.turn(**how):
                started.set()

        thread = threading.Thread(target=run)
        thread.start()
        return thread, started

    def test_one_too_many_waits_until_a_place_is_free(self) -> None:
        with self.turn():
            with self.turn():
                thread, started = self.later()
                self.assertFalse(started.wait(0.3))
            self.assertTrue(started.wait(5.0))
            thread.join()
        self.assertEqual(len(self.said), 1)

    def test_another_session_counts_and_one_that_was_killed_does_not(self) -> None:
        other = subprocess.Popen([sys.executable, "-c", HOLDER, str(Path(__file__).parent), str(self.shared)], stdout=subprocess.PIPE, text=True)
        self.addCleanup(other.stdout.close)
        self.assertEqual(other.stdout.readline().strip(), "has it")
        thread, started = self.later(places=1)
        self.assertFalse(started.wait(0.3))
        other.kill()
        other.wait()
        self.assertTrue(started.wait(5.0))
        thread.join()

    def test_who_measures_is_alone(self) -> None:
        def alone(give_up: float):
            return turns.alone(self.shared, self.said.append, 2, 0.01, lambda: None, give_up)
        with self.turn():
            with self.assertRaises(SystemExit), alone(0.05):
                self.fail("a test runs")
            with self.turn():  # it held no place while it waited
                pass
        with alone(0.05):
            self.assertIsNone(turns.lock(self.shared / "turns" / "2.lock"))
        with self.turn():
            pass

    def test_waits_for_memory(self) -> None:
        free = [turns.SPARE]
        thread, started = self.later(memory=lambda: free[0])
        self.assertFalse(started.wait(0.3))
        self.assertIn("memory", self.said[0])
        free[0] = turns.SPARE + turns.RUN_TAKES
        self.assertTrue(started.wait(5.0))
        thread.join()

    def test_with_little_memory_one_starts_after_the_other(self) -> None:
        with mock.patch.object(turns, "GROWS", 0.5):
            start = time.monotonic()
            for _ in range(2):
                with self.turn(memory=lambda: turns.PLENTY - 1.0):
                    pass
            self.assertGreater(time.monotonic() - start, 0.4)

    def test_never_gets_memory(self) -> None:
        with mock.patch.object(turns, "GIVE_UP", 0.1), self.assertRaises(SystemExit):
            with self.turn(memory=lambda: 0.5):
                self.fail("it ran")
        with self.turn(places=1):  # and its place is free again
            pass

    def test_reads_the_memory_of_this_computer(self) -> None:
        free = turns.free_memory()
        self.assertTrue(free is None or 0.0 < free < 4096.0)


if __name__ == "__main__":
    unittest.main()
