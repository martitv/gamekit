"""A commit nobody tested never counts as green, and is never merged. No network. Run: uv run tools/test_landing.py"""
# /// script
# requires-python = ">=3.10"
# ///
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import ci_scope  # noqa: E402
import gate_check  # noqa: E402
import landing  # noqa: E402
import publish  # noqa: E402

REFUSED = "The job was not started because recent account payments have failed or your spending limit needs to be increased."


def git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.com", *args], cwd=folder,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


class Repo(unittest.TestCase):
    """A remote with main, and a clone on a task branch with one commit of its own. GitHub is `self.api`."""

    @classmethod
    def setUpClass(cls) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(tmp.cleanup)
        cls.model = Path(tmp.name) / "model"  # made once, copied for each test
        cls.model.mkdir()
        cls("run").make(cls.model)

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        shutil.copytree(self.model, tmp.name, dirs_exist_ok=True)
        self.at(Path(tmp.name))
        git(self.root, "remote", "set-url", "origin", str(self.tmp / "remote.git"))
        self.head = git(self.root, "rev-parse", "HEAD")

    def at(self, folder: Path) -> None:
        self.tmp, self.shared, self.root = folder, folder / "shared", folder / "clone"

    def make(self, folder: Path) -> None:
        self.at(folder)
        git(self.tmp, "init", "-q", "--bare", "-b", "main", "remote.git")
        git(self.tmp, "clone", "-q", "remote.git", "clone")
        git(self.root, "checkout", "-q", "-b", "main")
        self.commit("game/a.gd")
        git(self.root, "push", "-q", "origin", "main")
        git(self.root, "checkout", "-q", "-b", "task/1-x")
        self.commit("game/b.gd")

    def commit(self, name: str) -> str:
        file = self.root / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(name)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", name)
        return git(self.root, "rev-parse", "HEAD")

    def main_moves(self) -> None:
        git(self.root, "checkout", "-q", "main")
        self.commit("game/c.gd")
        git(self.root, "push", "-q", "origin", "main")
        git(self.root, "checkout", "-q", "task/1-x")


class WhichCommit(Repo):
    def test_a_clean_branch_with_the_newest_main(self) -> None:
        self.assertEqual(landing.commit_to_judge(self.root), (self.head, ""))

    def test_not_with_something_uncommitted(self) -> None:
        (self.root / "new.txt").write_text("x")
        self.assertEqual(landing.commit_to_judge(self.root)[0], "")

    def test_not_when_main_moved_on(self) -> None:
        self.main_moves()
        self.assertEqual(landing.commit_to_judge(self.root)[0], "")

    def test_a_commit_of_main_without_a_branch_as_for_publishing(self) -> None:
        self.main_moves()
        git(self.root, "checkout", "-q", "--detach", "origin/main~1")
        self.assertEqual(landing.commit_to_judge(self.root)[0], git(self.root, "rev-parse", "origin/main~1"))

    def test_not_when_the_folder_changed_during_the_run(self) -> None:
        self.assertTrue(landing.unchanged(self.root, self.head))
        (self.root / "game/b.gd").write_text("other")
        self.assertFalse(landing.unchanged(self.root, self.head))
        git(self.root, "checkout", "-q", "game/b.gd")
        self.commit("game/d.gd")
        self.assertFalse(landing.unchanged(self.root, self.head))


class Land(Repo):
    """What `gk land` does for each answer of GitHub."""

    def land(self, status: str | None = "success", conclusion: str = "success", steps: bool = True, note: str = "", head: str = "", runs: bool = True,
             labels: tuple[str, ...] = ("T1",), comments: tuple[tuple[str, str], ...] = (), body: str = "", title: str = "x") -> list[str]:
        self.merged, self.labelled = False, []
        real = landing.run

        def run(cmd: list[str], cwd: Path) -> str:
            if cmd[0] != "gh":
                return real(cmd, cwd)
            if cmd[1:3] == ["pr", "merge"]:
                self.assertEqual(cmd[-2:], ["--match-head-commit", self.head])
                self.merged = True
                return ""
            if cmd[1:3] == ["pr", "view"]:
                return json.dumps({"number": 7, "state": "MERGED" if self.merged else "OPEN", "headRefOid": head or self.head, "baseRefName": "main", "title": title, "body": body})
            if cmd[1:3] == ["issue", "view"]:
                return json.dumps({"labels": [{"name": n} for n in labels], "comments": [{"createdAt": at, "body": text} for at, text in comments]})
            if cmd[1:3] == ["issue", "edit"]:
                self.labelled.append((cmd[3], cmd[-1]))
                return ""
            path = cmd[2]
            if "/status?" in path:
                return json.dumps({"statuses": [{"context": landing.SUITE, "state": status}] if status else [{"context": "other", "state": "success"}]})
            if "/runs?" in path:
                return json.dumps({"workflow_runs": [{"id": 5, "status": "completed", "conclusion": conclusion, "html_url": "url"}] if runs else []})
            if path.endswith("/jobs"):
                return json.dumps({"jobs": [{"id": 9, "conclusion": conclusion, "steps": [{}] if steps else []}]})
            if path.endswith("/annotations"):
                return json.dumps([{"message": note}])
            raise AssertionError(cmd)

        said: list[str] = []
        with mock.patch.object(landing, "run", run), mock.patch.object(landing.time, "sleep"), mock.patch.object(landing, "CI_APPEARS", -1.0):
            landing.land(self.root, self.shared, said.append)
        return said

    def assert_not_merged(self, **github) -> None:
        with self.assertRaises(landing.No):
            self.land(**github)
        self.assertFalse(self.merged)

    def test_both_green(self) -> None:
        self.assertIn("merged: #7", self.land())

    def test_not_without_the_suite_or_with_a_red_one(self) -> None:
        for status in (None, "failure", "pending"):
            self.assert_not_merged(status=status)

    def test_not_with_ci_red_stopped_skipped_or_without_a_run(self) -> None:
        for conclusion in ("failure", "cancelled", "skipped", "timed_out"):
            self.assert_not_merged(conclusion=conclusion)
        self.assert_not_merged(runs=False)

    def test_no_minutes_left(self) -> None:
        self.assertTrue([line for line in self.land(conclusion="failure", steps=False, note=REFUSED) if "no minutes" in line])
        self.assert_not_merged(conclusion="failure", steps=False, note=REFUSED, status=None)
        self.assert_not_merged(conclusion="failure", steps=False, note="The runner was lost")
        self.assert_not_merged(conclusion="failure", steps=True, note=REFUSED)

    def test_not_another_commit_than_the_one_here(self) -> None:
        self.assert_not_merged(head="0" * 40)

    def test_a_change_no_game_test_reads_needs_no_suite_but_something(self) -> None:
        git(self.root, "reset", "-q", "--hard", "origin/main")
        self.head = self.commit("design/GDD.md")
        self.assertIn("merged: #7", self.land(status=None))
        self.assert_not_merged(status=None, conclusion="failure", steps=False, note=REFUSED)

    def test_faster_needs_its_line_for_under_the_hood(self) -> None:
        self.assert_not_merged(title="The harbour loads faster")
        self.assertIn("merged: #7", self.land(title="The harbour loads faster", body="Hood: none, only for tests"))
        self.head = self.commit("design/hood.jsonl")
        self.assertIn("merged: #7", self.land(title="The harbour loads faster"))

    # --- the review gate

    LATER, EARLIER = "2099-01-01T00:00:00Z", "2001-01-01T00:00:00Z"
    PASS = "CHECK A1: CANNOT JUDGE\nVERDICT: PASS"

    def test_what_one_sees_needs_a_pass_after_the_last_change(self) -> None:
        self.head = self.commit("game/assets/models/x.png")
        self.assertIn("merged: #7", self.land(comments=((self.LATER, self.PASS),)))
        self.assertEqual(self.labelled, [])
        self.assert_not_merged()
        self.assert_not_merged(labels=())  # no tier: not known to be T0
        self.assert_not_merged(comments=((self.EARLIER, self.PASS),))
        self.assert_not_merged(comments=((self.LATER, self.PASS), ("2099-01-02T00:00:00Z", "VERDICT: FAIL")))
        self.assert_not_merged(body="No review gate was run: the director judged it. VERDICT: PASS")

    def test_a_verdict_on_a_brief_whose_paths_do_not_open_counts_for_nothing(self) -> None:
        self.head = self.commit("game/assets/models/x.png")
        (self.root / ".git/info/exclude").write_text(".gk/\nkit.json\n")
        brief = self.root / ".gk/review/1/brief.md"
        brief.parent.mkdir(parents=True)
        brief.write_text("References: design/media/refs/x.mp4")
        with self.assertRaisesRegex(landing.No, "could not open"):
            self.land(comments=((self.LATER, self.PASS),))
        (self.root / "kit.json").write_text(json.dumps({"real_level": {"name": "the harbour", "holds": ["scripts/harbour.gd"]}}), encoding="utf-8")
        brief.write_text("game/assets/models/x.png")
        with self.assertRaisesRegex(landing.No, "in the harbour"):
            self.land(comments=((self.LATER, self.PASS),))
        brief.write_text("game/assets/models/x.png\nNot in the real level: a menu")
        self.assertIn("merged: #7", self.land(comments=((self.LATER, self.PASS),)))

    def concept(self, provider: str, row: str = "`x-art`", state: str = "accepted", parent: str = "", judge: str = "ai") -> None:
        refs = [{"id": "x-art", "state": state, "kind": "image", "provider": provider, "parent": parent, "judge": judge}, {"id": "drawn", "state": "accepted", "kind": "image", "provider": "fal"}]
        for name, text in (("design/refs/a.jsonl", "\n".join(json.dumps(r) for r in refs)),
                           ("game/assets/CREDITS.md", f"| `game/assets/models/x.glb` | Made for this game (from {row}) | own work | #1 |\n")):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "--allow-empty", "-m", "credits")
        self.head = git(self.root, "rev-parse", "HEAD")

    def test_a_model_needs_concept_art_not_a_render_of_itself(self) -> None:
        passed = ((self.LATER, self.PASS),)
        self.head = self.commit("game/assets/models/x.glb")
        self.assert_not_merged(comments=passed)  # no row at all
        self.concept("own")
        self.assert_not_merged(comments=passed)
        self.assertIn("merged: #7", self.land(comments=passed, labels=("T0",)))
        self.concept("own", parent="drawn")
        self.assertIn("merged: #7", self.land(comments=passed))
        self.concept("own", judge="director")
        self.assertIn("merged: #7", self.land(comments=passed))
        self.concept("own", judge="director", state="rejected")
        self.assert_not_merged(comments=passed)
        self.concept("fal", state="rejected")
        self.assert_not_merged(comments=passed)
        self.concept("fal")
        self.assertIn("merged: #7", self.land(comments=passed))

    def test_new_clips_on_a_body_need_none_a_new_body_does(self) -> None:
        git(self.root, "checkout", "-q", "main")
        self.commit("game/assets/models/x.glb")
        self.concept("own")
        git(self.root, "push", "-q", "origin", "main")
        git(self.root, "checkout", "-q", "task/1-x")
        git(self.root, "merge", "-q", "main")
        (self.root / "game/assets/models/x.glb").write_text("clips")
        self.concept("own")
        self.assertIn("merged: #7", self.land(comments=((self.LATER, self.PASS),)))
        self.concept("own", row="`x-art`, made again")
        self.assert_not_merged(comments=((self.LATER, self.PASS),))

    def test_animation_names_its_footage(self) -> None:
        refs = [{"id": "kling", "state": "accepted", "kind": "video", "provider": "fal"}, {"id": "film", "state": "candidate", "kind": "video"},
                {"id": "mine", "state": "accepted", "kind": "video", "provider": "local"}, {"id": "flashy", "state": "rejected", "kind": "video", "provider": "fal"}]
        (self.root / "design/refs").mkdir(parents=True)
        (self.root / "design/refs/a.jsonl").write_text("\n".join(json.dumps(r) for r in refs), encoding="utf-8")
        self.head = self.commit("game/data/animation/x.tres")
        how = {"comments": ((self.LATER, self.PASS),), "labels": ("T1", "area:animation")}
        for body in ("", "from `mine`", "from `flashy`", "from kling"):
            self.assert_not_merged(body=body, **how)
        for body in ("from `kling`", "from `film`"):
            self.assertIn("merged: #7", self.land(body=body, **how))
        self.assertIn("merged: #7", self.land(comments=how["comments"]))
        self.assertIn("merged: #7", self.land(labels=("T0", "area:animation")))

    def test_t0_needs_none(self) -> None:
        self.head = self.commit("game/assets/models/x.glb")
        self.assertIn("merged: #7", self.land(labels=("T0",)))
        self.assertFalse(self.labelled)

    def test_sound_that_lands_waits_for_the_director(self) -> None:
        self.head = self.commit("game/assets/audio/sfx/x.wav")
        self.land(comments=((self.LATER, self.PASS),))
        self.assertEqual(self.labelled, [("1", "play")])

    def test_only_a_later_commit_that_shows_something_asks_for_a_new_round(self) -> None:
        self.commit("game/assets/models/x.png")
        at = git(self.root, "log", "-1", "--format=%cI")
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2098-01-01T00:00:00Z"}):
            self.head = self.commit("game/test/x.gd")
            self.assertIn("merged: #7", self.land(comments=((at, self.PASS),)))
            self.head = self.commit("game/assets/models/y.png")
        self.assert_not_merged(comments=((at, self.PASS),))


class Shown(Repo):
    """What counts as work one sees or hears."""

    def write(self, name: str, text: str) -> None:
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(text, encoding="utf-8")

    def setUp(self) -> None:
        super().setUp()
        self.write("game/data/vfx/t.tres", 'path="res://assets/vfx/a.png" id="a"\nevent = &"armour_hit"\n')
        self.write("game/scripts/core/game_events.gd", 'const ARMOUR_HIT: StringName = &"armour_hit"\nconst BOUGHT: StringName = &"bought"\n')
        self.write("game/scripts/a.gd", "func a():\n\tdraw_rect(b)\n")
        self.write("game/assets/vfx/a.png", "picture " * 20)
        self.write("game/assets/vfx/a.png.import", "x")
        self.start = self.commit("game/start.txt")

    def shown(self) -> list[str]:
        self.commit("game/end.txt")
        return gate_check.shown(lambda *a: git(self.root, *a), gate_check.table_events(self.root), self.start, "HEAD")

    def test_added_and_changed(self) -> None:
        self.write("game/assets/vfx/a.png", "other")
        self.write("game/assets/audio/b.wav", "b")
        self.write("game/data/vfx/t.tres", 'event = &"armour_hit"\nsize = 2.0\n')
        self.assertEqual(self.shown(), ["game/assets/audio/b.wav", "game/assets/vfx/a.png", "game/data/vfx/t.tres"])

    def test_not_deleted(self) -> None:
        (self.root / "game/assets/vfx/a.png").unlink()
        self.write("game/data/vfx/t.tres", 'event = &"armour_hit"\n')
        self.assertEqual(self.shown(), [])

    def test_not_renamed_with_the_table_that_names_it(self) -> None:
        git(self.root, "mv", "game/assets/vfx/a.png", "game/assets/vfx/b.png")
        self.write("game/data/vfx/t.tres", 'path="res://assets/vfx/b.png" id="a"\nevent = &"armour_hit"\n')
        self.assertEqual(self.shown(), [])

    def test_a_property_taken_out_of_a_scene(self) -> None:
        self.write("game/scenes/items/x.tscn", "a = 1\nemission_enabled = true\n")
        self.start = self.commit("game/start2.txt")
        self.write("game/scenes/items/x.tscn", "a = 1\n")
        self.assertEqual(self.shown(), ["game/scenes/items/x.tscn"])
        (self.root / "game/scenes/items/x.tscn").unlink()
        self.assertEqual(self.shown(), [])

    def test_not_an_import_file_alone(self) -> None:
        self.write("game/assets/vfx/a.png.import", "y")
        self.assertEqual(self.shown(), [])

    def test_code_that_draws_or_fires_what_a_table_answers(self) -> None:
        self.write("game/scripts/b.gd", "\tdraw_line(a, b)\n")
        self.write("game/scripts/c.gd", "\tBus.emit_event(GameEvents.ARMOUR_HIT, {})\n")
        self.write("game/scripts/d.gd", "\tBus.emit_event(GameEvents.BOUGHT, {})\n\t# draw_line(a)\n")
        self.assertEqual(self.shown(), ["game/scripts/b.gd", "game/scripts/c.gd"])

    def test_not_code_that_only_moved(self) -> None:
        self.write("game/scripts/a.gd", "func a():\n\tpass\n")
        self.write("game/scripts/e.gd", "func a():\n\tdraw_rect(b)\n")
        self.assertEqual(self.shown(), [])


class Judged(unittest.TestCase):
    """Work one sees or hears, the moment it last changed, and what was said of it on its ticket."""

    def trouble(self, files: list[str], changed: str, ticket: int, passed: str = "") -> str:
        comments = [{"createdAt": passed, "body": "VERDICT: PASS"}] if passed else [{"createdAt": "2026-03-28T23:00:00Z", "body": "No review gate: no new art"}]
        tickets = {ticket: {"labels": ["T1"], "comments": comments}} if ticket else {}
        return gate_check.trouble(files, gate_check.when(changed), tickets, [])

    def test_refused(self) -> None:
        self.assertIn("no ticket", self.trouble(["game/assets/audio/sfx/door.wav"], "2026-03-28T15:07:22+01:00", 0))
        self.assertIn("nobody", self.trouble(["game/assets/models/door.glb"], "2026-03-28T18:59:59+01:00", 7))
        self.assertIn("changed after", self.trouble(["game/assets/models/door.glb"], "2026-03-28T20:32:01+01:00", 7, "2026-03-28T19:22:38Z"))

    def test_through(self) -> None:
        self.assertEqual(self.trouble(["game/assets/models/door.glb"], "2026-03-28T20:32:01+01:00", 7, "2026-03-28T19:52:38Z"), "")


class Verdicts(Repo):
    def test_only_a_line_of_its_own(self) -> None:
        def read(body: str) -> list[bool]:
            return [ok for _, ok in gate_check.verdicts([{"createdAt": "2026-03-28T19:52:38Z", "body": body}])]
        self.assertEqual(read("```\nBROKEN: NONE\nVERDICT: PASS\n```"), [True])
        self.assertEqual(read("**VERDICT: FAIL**"), [False])
        for text in ("VERDICT: PASS|FAIL", "no `VERDICT: PASS` yet", "Review gate: 3 rounds, 3 FAIL. All look checks pass"):
            self.assertEqual(read(text), [], text)

    def test_an_edited_pass_is_none(self) -> None:
        comment = {"createdAt": "2026-03-28T19:52:38Z", "body": "VERDICT: PASS", "includesCreatedEdit": True}
        self.assertFalse(gate_check.verdicts([comment])[0][1])

    def test_which_ticket_needs_it(self) -> None:
        low, high = {"labels": ["T0"]}, {"labels": ["T1"]}
        self.assertEqual(list(gate_check.to_judge({1: high, 2: high})), [1])
        self.assertEqual(list(gate_check.to_judge({1: low, 2: high, 3: high})), [2, 3])

    def test_the_tickets_of_a_pull_request(self) -> None:
        self.assertEqual(gate_check.tickets_of("task/12-x", "Refs #12, #13 and #14\nas in #99"), [12, 13, 14])
        self.assertEqual(gate_check.tickets_of("design/harbour-boss", "A boss"), [])

    def test_the_directors_own_only_from_the_tools(self) -> None:
        def ref(**more: str) -> str:
            return json.dumps({"id": "a", "state": "accepted", "decided_at": "2026-03-28T10:00:00+01:00", **more})

        def said(**more: str) -> str:
            return json.dumps({"at": "2026-03-28T11:00:00+01:00", "cause": "good", "from": "1", **more})
        folder = self.root / "design/refs"
        folder.mkdir(parents=True)
        (folder / "a.jsonl").write_text("\n".join([ref(judge="ai"), ref(reason="#1: yes"), ref(judge="director", reason="#2: yes"), ref(judge="director", reason="#1: no", state="rejected")]))
        log = self.root / "design/feedback.jsonl"
        log.write_text("\n".join([said(), said(playtest="20261229-004131", cause="bug"), said(playtest="20261229-004131", **{"from": "2"})]))
        self.commit("design/x.md")

        def liked() -> int:
            return len(gate_check.director(lambda *a: git(self.root, *a), self.root, "origin/main", "HEAD", [1]))
        self.assertEqual(liked(), 0)
        (folder / "a.jsonl").write_text(ref(judge="director", reason="#1: yes"))
        log.write_text(said(playtest="20261229-004131"))
        self.commit("design/y.md")
        self.assertEqual(liked(), 2)


class Published(Repo):
    def setUp(self) -> None:
        super().setUp()
        notes = mock.patch.object(publish, "notes_trouble", return_value=[])  # tested in test_publish
        notes.start()
        self.addCleanup(notes.stop)

    def trouble(self, status: str | None) -> list[str]:
        git(self.root, "checkout", "-q", "--detach", "origin/main")
        found = {"statuses": [{"context": landing.SUITE, "state": status}] if status else []}
        with mock.patch.object(landing, "api", return_value=found):
            return publish.not_ready(self.root, "0.2.0")

    def test_only_what_the_suite_found_green(self) -> None:
        self.assertEqual(self.trouble("success"), [])
        self.assertTrue(self.trouble("failure"))
        self.assertTrue(self.trouble(None))

    def test_not_when_github_does_not_answer(self) -> None:
        git(self.root, "checkout", "-q", "--detach", "origin/main")
        with mock.patch.object(landing, "api", side_effect=landing.No("offline")):
            self.assertTrue(publish.not_ready(self.root, "0.2.0"))


class Result(unittest.TestCase):
    def test_kept_until_github_takes_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            shared = Path(tmp)
            landing.keep(shared, "abc", False, "3 of 4 tests")
            with mock.patch.object(landing, "api", side_effect=landing.No("no such commit")):
                self.assertFalse(landing.send(shared, shared, "abc"))
            with mock.patch.object(landing, "api") as api:
                self.assertTrue(landing.send(shared, shared, "abc"))
                self.assertIn("state=failure", api.call_args.args)
                self.assertFalse(landing.send(shared, shared, "abc"))


class Minutes(unittest.TestCase):
    def test_each_job_by_the_started_minute(self) -> None:
        def job(end: str, steps: int = 1) -> dict:
            return {"started_at": "2026-03-28T21:00:00Z", "completed_at": f"2026-03-28T21:{end}Z", "steps": [{}] * steps}
        self.assertEqual(landing.billed([job("00:08"), job("02:01"), job("03:00"), job("09:00", 0)]), 1 + 3 + 3)

    def test_a_finished_run_is_asked_for_once(self) -> None:
        asked: list[str] = []

        def api(_root: Path, path: str) -> dict:
            asked.append(path)
            if "created=2026-03-01" in path:
                return {"workflow_runs": [{"id": 1, "run_attempt": 1, "status": "completed"}, {"id": 2, "run_attempt": 1, "status": "in_progress"}]}
            if "created=" in path:
                return {"workflow_runs": []}
            return {"jobs": [{"started_at": "2026-03-01T10:00:00Z", "completed_at": "2026-03-01T10:01:30Z", "steps": [{}]}]}

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(landing, "api", api):
            for _ in range(2):
                self.assertEqual(landing.minutes(Path(tmp), Path(tmp), dt.date(2026, 3, 2)), 4)
        self.assertEqual([len([p for p in asked if f"runs/{i}/" in p]) for i in (1, 2)], [1, 2])

    def test_warns_at_80_percent(self) -> None:
        self.assertEqual(["WARNING" in landing.minutes_line(n) for n in (1599, 1600, 2100)], [False, True, True])


class Scope(unittest.TestCase):
    def test_what_a_game_test_reads(self) -> None:
        for files in (["design/GDD.md", "docs/godot.md"], ["site/site.json", "tools/patch.py"], [".claude/skills/done/SKILL.md", "CLAUDE.md"]):
            self.assertFalse(ci_scope.needs_game(files), files)
        for files in (None, [], ["game/a.gd"], ["design/GDD.md", "game/a.gd"], ["tools/gk.py"], [".github/workflows/ci.yml"], ["something_new.txt"]):
            self.assertTrue(ci_scope.needs_game(files), files)

    def test_anything_but_a_pull_request_runs_everything(self) -> None:
        for event in ("push", "schedule", ""):
            with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": event}):
                self.assertIsNone(ci_scope.changed_files())


if __name__ == "__main__":
    unittest.main()
