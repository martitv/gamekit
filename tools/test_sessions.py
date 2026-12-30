"""Who works on what, and who collides. Run: uv run tools/test_sessions.py"""
# /// script
# requires-python = ">=3.10"
# ///
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import sessions  # noqa: E402


def git(path: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=path, check=True, capture_output=True)


class SessionsTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "game"
        self.root.mkdir()
        git(self.root, "init", "-b", "main")
        (self.root / "player.gd").write_text("a")
        (self.root / ".gitignore").write_text(".gk/\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "start")
        self.main_is_here()

    def main_is_here(self) -> None:
        git(self.root, "update-ref", "refs/remotes/origin/main", "main")

    def tree(self, name: str, pane: str = "") -> Path:
        path = self.root.parent / name
        git(self.root, "worktree", "add", str(path), "-b", f"task/{name}")
        if pane:
            (path / ".gk").mkdir()
            (path / ".gk" / "session").write_text(pane)
        return path

    def agent(self, cwd: Path, **row: str) -> dict:
        return {"cwd": str(cwd), "agent_status": "idle", "terminal_title_stripped": "", "pane_id": "w1:p1", **row}

    def who(self, *agents: dict) -> str:
        text = json.dumps({"result": {"agents": list(agents)}})
        with mock.patch.object(sessions, "sessions", lambda: sessions.parse_agents(text)):
            return sessions.who(self.root)

    def test_two_sessions_on_one_file_are_named(self) -> None:
        a, b = self.tree("1-kick"), self.tree("2-dash")
        (a / "player.gd").write_text("kick")
        git(a, "commit", "-am", "kick")
        (b / "player.gd").write_text("dash, in no commit yet")
        text = self.who(self.agent(a, name="t1"), self.agent(b, name="t2", pane_id="w1:p2"))
        self.assertIn("Both change (#1-kick + #2-dash): player.gd", text)

    def test_work_that_landed_is_no_clash(self) -> None:
        a, b = self.tree("1-kick"), self.tree("2-dash")
        for path in (a, self.root):  # a squash merge: same content, other commit
            (path / "player.gd").write_text("kick")
            git(path, "commit", "-am", "kick")
        self.main_is_here()
        (b / "player.gd").write_text("dash")
        self.assertNotIn("Both change", self.who(self.agent(b, name="t2")))

    def test_ledgers_may_be_written_by_two(self) -> None:
        for path in (self.tree("1-kick"), self.tree("2-dash")):
            (path / "design" / "refs").mkdir(parents=True)
            (path / "design" / "refs" / "player.jsonl").write_text(path.name)
        self.assertNotIn("Both change", self.who(self.agent(self.root)))

    def test_a_session_in_the_main_folder_owns_the_task_folder_it_made(self) -> None:
        self.tree("1-kick", pane="w1:p7")
        text = self.who(self.agent(self.root, pane_id="w1:p7", terminal_title_stripped="Kick"))
        self.assertIn("Kick: idle, #1-kick", text)
        self.assertNotIn("without a known session", text)

    def test_other_projects_do_not_show(self) -> None:
        other = self.root.parent / "game-two"
        self.assertEqual(self.who(self.agent(other, name="stranger")), "")

    def test_silent_without_herdr(self) -> None:
        with mock.patch.object(sessions.shutil, "which", lambda _: None):
            self.assertEqual(sessions.who(self.root), "")
        self.assertEqual(sessions.parse_agents("not json"), [])

    def test_limit_comes_from_env(self) -> None:
        self.assertEqual(sessions.builder_limit({}), 3)
        self.assertEqual(sessions.builder_limit({"BUILDERS": "5"}), 5)
        for bad in ("0", "many"):
            with self.assertRaisesRegex(RuntimeError, "BUILDERS"):
                sessions.builder_limit({"BUILDERS": bad})

    def test_no_builder_over_the_limit_and_no_second_on_one_ticket(self) -> None:
        paths = [self.tree(f"{n}-x") for n in range(1, 6)]
        running = [sessions.Session(f"t{n}", "", "working", paths[n - 1], f"w1:p{n}") for n in (1, 2, 3, 4)]
        with mock.patch.object(sessions, "sessions", lambda: running), mock.patch.object(sessions, "run", wraps=sessions.run) as ran:
            with self.assertRaisesRegex(RuntimeError, "4 builders"):
                sessions.build(self.root, "5", "go", limit=4)
            with self.assertRaisesRegex(RuntimeError, "already works"):
                sessions.build(self.root, "1", "go")
            self.assertFalse([c for c in ran.call_args_list if c.args[0][0] == "herdr"])

    def test_a_builder_gets_the_effort_of_its_ticket(self) -> None:
        self.tree("1-kick")
        tab = json.dumps({"result": {"root_pane": {"pane_id": "w1:p1"}}})
        real = sessions.run
        fine = subprocess.CompletedProcess([], 0, "", "")
        for given, effort in (({}, "medium"), ({"effort": "xhigh"}, "xhigh")):
            with mock.patch.object(sessions, "sessions", lambda: []), mock.patch.object(sessions, "missing", lambda: []), \
                mock.patch.dict(os.environ, {"HERDR_WORKSPACE_ID": "w1"}), \
                    mock.patch.object(sessions, "run", lambda cmd, cwd=None: tab if cmd[0] == "herdr" else real(cmd, cwd)), \
                    mock.patch.object(sessions, "start", return_value=fine) as start:
                self.assertIn(f"at {effort} effort", sessions.build(self.root, "1", "go", **given))
            cmd = start.call_args_list[0].args[0]
            self.assertEqual(cmd[cmd.index("--effort") + 1], effort)
            self.assertNotIn("--model", cmd)

    def test_a_builder_can_get_another_model(self) -> None:
        self.tree("1-kick")
        tab = json.dumps({"result": {"root_pane": {"pane_id": "w1:p1"}}})
        real = sessions.run
        with mock.patch.object(sessions, "sessions", lambda: []), mock.patch.object(sessions, "missing", lambda: []), \
                mock.patch.dict(os.environ, {"HERDR_WORKSPACE_ID": "w1"}), \
                mock.patch.object(sessions, "run", lambda cmd, cwd=None: tab if cmd[0] == "herdr" else real(cmd, cwd)), \
                mock.patch.object(sessions, "start", return_value=subprocess.CompletedProcess([], 0, "", "")) as start:
            self.assertIn("on claude-fable-5-2", sessions.build(self.root, "1", "go", model="claude-fable-5-2"))
        cmd = start.call_args_list[0].args[0]
        self.assertEqual(cmd[cmd.index("--model") + 1], "claude-fable-5-2")

    def test_a_name_another_game_uses_is_refused_before_a_tab_opens(self) -> None:
        self.tree("1-kick")
        other = [sessions.Session(n, "", "idle", Path("C:/other-game"), f"w9:{n}") for n in ("t1", "coordinator")]
        with mock.patch.object(sessions, "sessions", lambda: other), mock.patch.object(sessions, "missing", lambda: []), \
                mock.patch.object(sessions, "open_tab") as tab, mock.patch.object(sessions, "rename") as rename, \
                mock.patch.dict(os.environ, {"HERDR_PANE_ID": "w1:p1", "HERDR_WORKSPACE_ID": "w1"}):
            for start in (lambda: sessions.build(self.root, "1", "go"), lambda: sessions.coordinate(self.root)):
                with self.assertRaisesRegex(RuntimeError, "another game has a session called"):
                    start()
        tab.assert_not_called()
        rename.assert_not_called()

    def test_waiting_ends_in_plain_words(self) -> None:
        said = json.dumps({"result": {"agent": {"agent_status": "done"}}})
        for out, err, line in ((said, "", "t1 is done"), ("", "no such agent", "no such agent")):
            with mock.patch.object(sessions, "start", return_value=subprocess.CompletedProcess([], 0, out, err)):
                self.assertEqual(sessions.wait("t1"), line)

    def test_without_herdr_it_says_what_to_do_instead(self) -> None:
        self.tree("1-kick")
        with mock.patch.object(sessions, "sessions", lambda: []), mock.patch.object(sessions, "has_program", lambda: False):
            with self.assertRaisesRegex(RuntimeError, "herdr.dev(.|\n)*type /implement 1"):
                sessions.build(self.root, "1", "go")
            with self.assertRaisesRegex(RuntimeError, "NO COORDINATOR HERE YET"):
                sessions.coordinate(self.root)

    def test_finish_keeps_work_that_is_in_no_commit(self) -> None:
        a = self.tree("1-kick")
        (a / "new.gd").write_text("x")
        for state, why in (("working", "is working"), ("idle", "in no commit")):
            with mock.patch.object(sessions, "sessions", lambda: [sessions.Session("t1", "", state, a, "w1:p1")]):
                with self.assertRaisesRegex(RuntimeError, why):
                    sessions.finish(self.root, "1")


if __name__ == "__main__":
    unittest.main()
