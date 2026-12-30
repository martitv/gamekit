# /// script
# requires-python = ">=3.10"
# ///
"""Tests for suite.py. Run: uv run tools/test_suite.py"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import suite


class Deal(unittest.TestCase):
    def test_every_file_is_in_one_hand_also_the_unknown_ones(self) -> None:
        files = suite.test_files() + ["test/unit/test_nobody_timed_me.gd"]
        for hands in (1, 2, 4):
            dealt = [f for hand in suite.deal(files, suite.known_times(), hands) for f in hand]
            self.assertEqual(sorted(dealt), sorted(files))

    def test_the_unit_tests_are_a_part_of_all(self) -> None:
        unit = suite.test_files(folder="test/unit")
        self.assertTrue(unit)
        self.assertLess(set(unit), set(suite.test_files()))

    def test_by_time(self) -> None:
        times = {"a": 60.0, "b": 30.0, "c": 20.0, "d": 10.0}
        self.assertEqual(suite.deal(list(times), times, 2), [["a"], ["b", "c", "d"]])


class Count(unittest.TestCase):
    def test_a_file_that_ran_never_or_twice_or_is_unknown(self) -> None:
        self.assertEqual(suite.miscounted(["a", "b"], ["a", "b"]), [])
        self.assertEqual(suite.miscounted(["a", "b", "c"], ["a", "a", "b", "x"]), ["a ran 2 times", "c ran 0 times", "x ran 1 times"])

    def test_reads_the_reports(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = Path(tmp) / "times-1.xml"
            report.write_text('<testsuites><testsuite name="test/unit/test_a.gd" time="1.5"><testcase/></testsuite></testsuites>', encoding="utf-8")
            self.assertEqual(suite.measured([report]), [("test/unit/test_a.gd", 1.5)])


class Leaks(unittest.TestCase):
    NAMED = "Leaked instance: RefCounted:92 - Reference count: 0\n"

    def test_the_log_reads_as_without_verbose(self) -> None:
        log = ("* test_a\n\x1b[0mLoading resource: res://a.tres (remapped: res://a.tres)\nCompleted load for: 'res://a.tres' at thread 1\n"
               "[Failed]: b\nERROR: c\n")
        self.assertEqual(suite.without_loads(log), "* test_a\n\x1b[0m[Failed]: b\nERROR: c\n")

    def test_a_run_is_written_without_its_loads(self) -> None:
        with tempfile.TemporaryFile("w+", encoding="utf-8") as log:
            suite.run_without_loads([sys.executable, "-c", "print('Loading resource: res://a (b)'); print('kept')"], log, 30)
            log.seek(0)
            self.assertEqual(log.read(), "kept\n")

    def test_a_run_that_hangs_ends_with_all_it_started_and_keeps_its_log(self) -> None:
        child = "import subprocess, sys, time; print('kept', flush=True); subprocess.run([sys.executable, '-c', 'import time; time.sleep(20)'])"
        with tempfile.TemporaryFile("w+", encoding="utf-8") as log:
            began = time.monotonic()
            with self.assertRaises(subprocess.TimeoutExpired):
                suite.run_without_loads([sys.executable, "-c", child], log, 2)
            if os.name == "nt":
                self.assertLess(time.monotonic() - began, 10)
            log.seek(0)
            self.assertEqual(log.read(), "kept\n")

    def test_names_what_is_left_only_when_resources_are(self) -> None:
        self.assertEqual(suite.left_at_exit(self.NAMED + "WARNING: 1 ObjectDB instance was leaked at exit\n"), [])
        wav = "Resource still in use: res://a.wav (AudioStreamWAV)"
        self.assertEqual(suite.left_at_exit(self.NAMED + "ERROR: 1 resources still in use at exit.\n" + wav + "\n"), [wav, self.NAMED.strip()])


if __name__ == "__main__":
    unittest.main()
