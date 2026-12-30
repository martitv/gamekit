"""Sessions hear of design changes and get main merged in. Run: uv run tools/test_latest.py"""
# /// script
# requires-python = ">=3.10"
# ///
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import ci_scope  # noqa: E402
import latest  # noqa: E402


def git(path: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=path, check=True, capture_output=True, text=True).stdout.strip()


def commit(path: Path, name: str, text: str, subject: str) -> None:
    (path / name).parent.mkdir(parents=True, exist_ok=True)
    (path / name).write_text(text)
    git(path, "add", name)
    git(path, "commit", "-qm", subject)


class LatestTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name).resolve()
        self.hub = base / "hub.git"  # stands in for GitHub
        git(base, "init", "-q", "--bare", "-b", "main", str(self.hub))
        self.other = self.clone(base / "other")  # another person, landing work on main
        commit(self.other, ".gitignore", ".gk/\n", "start")
        commit(self.other, "design/GDD.md", "rats", "start design")
        commit(self.other, "game/player.gd", "a", "player")
        git(self.other, "push", "-q", "origin", "main")
        self.main = self.clone(base / "game")
        self.task = base / "game.wt" / "7-kick"
        git(self.main, "worktree", "add", "-q", "-b", "task/7-kick", str(self.task), "origin/main")
        self.assertEqual(latest.look(self.task), "")  # first look: up to date, nothing to say

    def clone(self, path: Path) -> Path:
        git(path.parent, "clone", "-q", str(self.hub), str(path))
        git(path, "config", "user.name", "t")
        git(path, "config", "user.email", "t@example.invalid")
        git(path, "config", "core.hooksPath", str(path / "no-hooks"))
        return path

    def land(self, name: str, text: str, subject: str) -> None:
        commit(self.other, name, text, subject)
        git(self.other, "push", "-q", "origin", "main")
        git(self.main, "fetch", "-q", "origin")

    def state(self) -> tuple[str, str]:
        return git(self.task, "rev-parse", "HEAD"), git(self.task, "status", "--porcelain")

    def test_behind_is_told_once_and_merged(self) -> None:
        commit(self.task, "game/kick.gd", "kick", "kick")
        self.land("design/GDD.md", "rats bite", "Rats bite (#12) (#13)")
        self.land("design/media.jsonl", "{}", "a ledger line (#14)")
        text = latest.look(self.task)
        self.assertIn("since you last looked: #12 (GDD.md)", text)
        self.assertNotIn("#14", text)
        self.assertIn("Merged main into this folder (2 commits)", text)
        self.assertEqual((self.task / "design" / "GDD.md").read_text(), "rats bite")
        self.assertEqual(git(self.task, "rev-list", "--count", "HEAD..origin/main"), "0")
        self.assertEqual(latest.look(self.task), "")

    def test_up_to_date_prints_nothing(self) -> None:
        self.land("game/player.gd", "b", "code only (#20)")
        self.assertNotIn("Design", latest.look(self.task))  # merged, but no design news
        self.assertEqual(latest.look(self.task), "")

    def test_uncommitted_changes_are_left_alone(self) -> None:
        for name in ("game/player.gd", "new.gd"):  # a changed file, and an untracked one
            with self.subTest(name):
                (self.task / name).write_text("mine")
                before = self.state()
                self.land("design/GDD.md", f"rats {name}", f"Rats {name} (#30)")
                text = latest.look(self.task)
                self.assertIn("#30 (GDD.md)", text)
                self.assertIn("not merged because it has uncommitted changes", text)
                self.assertEqual(self.state(), before)
                self.assertEqual(latest.look(self.task), "")  # told once, not every message
                git(self.task, "checkout", "--", ".")
                (self.task / "new.gd").unlink(missing_ok=True)

    def test_conflict_leaves_the_folder_as_it_was(self) -> None:
        commit(self.task, "game/player.gd", "kick", "kick")
        self.land("game/player.gd", "dash", "dash (#40)")
        before = self.state()
        text = latest.look(self.task)
        self.assertIn("not merged because merging it conflicts in game/player.gd", text)
        self.assertEqual(self.state(), before)
        self.assertFalse(Path(git(self.task, "rev-parse", "--path-format=absolute", "--git-dir"), "MERGE_HEAD").exists())

    def test_a_merge_in_progress_is_left_alone(self) -> None:
        commit(self.task, "game/player.gd", "kick", "kick")
        self.land("game/player.gd", "dash", "dash (#41)")
        subprocess.run(["git", "merge", "origin/main"], cwd=self.task, capture_output=True)
        self.land("design/GDD.md", "more", "more (#42)")
        self.assertIn("a merge is in progress", latest.look(self.task))

    def test_only_task_folders_are_merged(self) -> None:
        git(self.task, "checkout", "-q", "-b", "experiment")
        self.land("design/GDD.md", "x", "x (#43)")
        self.assertIn("not a task folder", latest.look(self.task))
        self.assertEqual(git(self.task, "rev-list", "--count", "HEAD..origin/main"), "1")

    def test_local_lines_in_a_filtered_file_are_kept(self) -> None:
        self.land(".gitattributes", "game/project.godot filter=gklocal\n", "attrs")
        self.land("game/project.godot", "[app]\n", "project")
        strip = Path(__file__).parent / "githooks" / "strip_local.py"
        git(self.main, "config", "filter.gklocal.clean", f'"{Path(sys.executable).as_posix()}" "{strip.as_posix()}"')
        latest.look(self.task)  # merged both
        (self.task / "game" / "project.godot").write_text("[app]\nGDAIMCPRuntime=mine\n")
        self.land("game/project.godot", "[app]\nname=x\n", "rename (#44)")
        # git status may call the file changed (its size differs), or not: either way it is not merged
        self.assertIn("holds local lines", latest.local_lines(self.task, "origin/main"))
        self.assertIn("not merged", latest.look(self.task))
        self.assertIn("GDAIMCPRuntime", (self.task / "game" / "project.godot").read_text())

    def test_main_checkout_fast_forwards_but_keeps_local_commits(self) -> None:
        self.assertEqual(latest.look(self.main), "")
        self.land("design/GDD.md", "x", "x (#50)")
        self.assertIn("Merged main", latest.look(self.main))
        self.assertEqual(git(self.main, "rev-parse", "HEAD"), git(self.main, "rev-parse", "origin/main"))
        commit(self.main, "game/local.gd", "mine", "local")
        self.land("design/GDD.md", "y", "y (#51)")
        mine = git(self.main, "rev-parse", "HEAD")
        self.assertIn("commits that origin/main does not", latest.look(self.main))
        self.assertEqual(git(self.main, "rev-parse", "HEAD"), mine)

    def test_offline_is_silent_and_fast(self) -> None:
        git(self.task, "remote", "set-url", "origin", str(self.task.parent / "gone.git"))
        (latest.scratch(self.task) / "fetched").unlink(missing_ok=True)
        start = time.monotonic()
        latest.fetch(self.task, wait=True)
        self.assertLess(time.monotonic() - start, latest.FETCH_WAIT + 1)
        self.assertEqual(latest.look(self.task), "")

    def test_the_hook_never_fails(self) -> None:
        with mock.patch.object(latest, "look", side_effect=RuntimeError("boom")), mock.patch.object(latest, "fetch"):
            self.assertEqual(latest.main([]), 0)


class CiScopeTest(unittest.TestCase):
    def test_files_of_a_pull_request_come_from_its_merge_commit(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name)
        git(repo, "init", "-q", "-b", "main")
        git(repo, "config", "user.name", "t")
        git(repo, "config", "user.email", "t@example.invalid")
        commit(repo, "game/player.gd", "a", "start")
        git(repo, "checkout", "-q", "-b", "pr")
        commit(repo, "docs/workflow.md", "a", "docs")
        git(repo, "checkout", "-q", "main")
        commit(repo, "game/player.gd", "b", "main moved on: not part of the pull request")
        git(repo, "merge", "-q", "--no-ff", "-m", "merge", "pr")  # what actions/checkout gives a pull request
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(repo)
        with mock.patch.dict(os.environ, {"GITHUB_EVENT_NAME": "pull_request"}):
            self.assertEqual(ci_scope.changed_files(), ["docs/workflow.md"])
            git(repo, "reset", "-q", "--hard", "HEAD^1")  # no merge commit: unknown, so everything runs
            self.assertIsNone(ci_scope.changed_files())


if __name__ == "__main__":
    unittest.main()
