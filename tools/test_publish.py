"""What goes to the public repo has only the site and our public name, and an unfinished version stays here. No network. Run: uv run tools/test_publish.py"""
# /// script
# requires-python = ">=3.10"
# ///
import contextlib
import http.client
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import publish  # noqa: E402
import release  # noqa: E402

NAME, MAIL = "studio", "studio@users.noreply.example"
OURS = release.Ours({"SOME_KEY": "a-very-secret-value"}, ["C:/Users/somebody"], {"lastname": "the last name of one of us"})


def git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=Private Lastname", "-c", "user.email=private@example.com", *args], cwd=folder,
                          capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


class PublishTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.write("site/site.json", json.dumps({"repo": "a/b", "commits_as": {"name": NAME, "mail": MAIL}}).encode())

    def write(self, name: str, data: bytes = b"x") -> Path:
        file = self.tmp / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        return file

    def test_the_public_repo_gets_these_files_and_no_name_of_ours(self) -> None:
        remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
        self.write("one/index.html", b"line\r\nline")
        self.write("one/patches/0.1.0.html")
        self.assertTrue(publish.push_site(self.tmp / "one", str(remote), self.tmp / "work", "first", NAME, MAIL))
        self.assertFalse(publish.push_site(self.tmp / "one", str(remote), self.tmp / "work", "again", NAME, MAIL))
        self.write("two/index.html", b"new")
        self.assertTrue(publish.push_site(self.tmp / "two", str(remote), self.tmp / "work", "second", NAME, MAIL))
        self.assertEqual(git(remote, "ls-tree", "-r", "--name-only", "main"), "index.html")
        self.assertEqual(git(remote, "show", "main~1:index.html").encode(), b"line\nline")  # text mode reads \r\n as \n
        self.assertEqual(git(remote, "cat-file", "-s", "main~1:index.html"), "10")
        self.assertEqual(set(git(remote, "log", "--format=%an %ae %cn %ce", "main").splitlines()),
                         {f"{NAME} {MAIL} {NAME} {MAIL}"})

    def test_a_public_repo_with_another_name_in_it_is_not_pushed_to(self) -> None:
        remote = self.tmp / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
        first = self.write("first/a.txt").parent
        git(first, "init", "-q", "-b", "main")
        git(first, "add", "-A")
        git(first, "commit", "-q", "-m", "by hand")
        git(first, "push", "-q", str(remote), "main")
        self.write("out/index.html")
        with self.assertRaises(SystemExit):
            publish.push_site(self.tmp / "out", str(remote), self.tmp / "work", "x", NAME, MAIL)
        self.assertEqual(git(remote, "rev-list", "--count", "main"), "1")

    def test_it_is_off_until_somebody_sets_it_up(self) -> None:
        self.write("site/site.json", (Path(__file__).parents[1] / "site/site.json").read_bytes())
        about = json.loads((self.tmp / "site/site.json").read_text(encoding="utf-8"))
        self.write("site/site.json", json.dumps(about | {"repo": "", "commits_as": {"name": "", "mail": ""}}).encode())
        with self.assertRaisesRegex(SystemExit, "public page is off"):
            publish.main(["publish", "0.2.0"], mock.Mock(root=self.tmp), self.tmp)

    def test_what_is_not_for_the_public_is_found(self) -> None:
        self.write("out/index.html", b"fine")
        self.write("out/fonts/OFL.txt", b"made by someone@foundry.com")
        self.write("out/README.md")
        self.assertEqual(publish.outgoing_trouble(self.tmp / "out", OURS), [])
        for name, data in {"hit.wav": b"x", "game.zip": b"x", "a.html": b"a-very-secret-value", "b.html": b"by Lastname", "c.html": b"somebody@mail.com",
                           "d.jpg": b"C:/Users/somebody/x.png", "notes.md": b"x"}.items():
            file = self.write(f"out/{name}", data)
            self.assertTrue([line for line in publish.outgoing_trouble(self.tmp / "out", OURS) if line.startswith(name)], name)
            file.unlink()

    def test_notes_must_be_finished_and_for_this_game(self) -> None:
        git(self.tmp, "init", "-q")
        self.write("game/a.gd")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "game")
        until = git(self.tmp, "rev-parse", "HEAD")

        def notes(draft: bool) -> None:
            self.write("site/patches/0.2.0.json", json.dumps({"version": "0.2.0", "draft": draft, "until": until}).encode())
            git(self.tmp, "add", "-A")
            git(self.tmp, "commit", "-q", "-m", "notes")

        self.assertIn("no notes", publish.notes_trouble(self.tmp, "0.2.0")[0])
        notes(True)
        self.assertIn("draft", publish.notes_trouble(self.tmp, "0.2.0")[0])
        notes(False)
        self.assertEqual(publish.notes_trouble(self.tmp, "0.2.0"), [])
        self.write("game/test/b.gd")  # not in a build
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", "test")
        self.assertEqual(publish.notes_trouble(self.tmp, "0.2.0"), [])
        self.write("game/a.gd", b"changed")
        git(self.tmp, "commit", "-q", "-am", "later")
        self.assertIn("the game changed", publish.notes_trouble(self.tmp, "0.2.0")[0])

    def test_a_yes_is_for_one_version_and_one_commit(self) -> None:
        ledger = json.dumps({"version": "0.2.0", "commit": "abc", "words": "yes, put it out", "date": "2026-03-28"}) + "\n"
        self.assertTrue(publish.has_yes(ledger, "0.2.0", "abc"))
        self.assertFalse(publish.has_yes(ledger, "0.2.0", "abd"))
        self.assertFalse(publish.has_yes(ledger, "0.3.0", "abc"))
        self.assertFalse(publish.has_yes(ledger.replace("yes, put it out", " "), "0.2.0", "abc"))
        self.assertFalse(publish.has_yes("", "0.2.0", "abc"))

    def test_only_a_yes_that_landed_on_main_counts(self) -> None:
        remote, here = self.tmp / "remote.git", self.write("here/site/a.txt").parent.parent
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
        git(here, "init", "-q", "-b", "main")
        git(here, "remote", "add", "origin", str(remote))
        git(here, "add", "-A")
        git(here, "commit", "-q", "-m", "game")
        git(here, "push", "-q", "origin", "main")
        commit = git(here, "rev-parse", "HEAD")
        self.assertFalse(publish.yes_on_main(here, "0.2.0"))
        publish.write_yes(here, "0.2.0", commit[:7], "yes")
        self.assertFalse(publish.yes_on_main(here, "0.2.0"))
        git(here, "add", "-A")
        git(here, "commit", "-q", "-m", "yes")
        git(here, "push", "-q", "origin", "main")
        self.assertFalse(publish.yes_on_main(here, "0.2.0"))  # the commit with the yes in it is not the one it is for
        git(here, "checkout", "-q", "--detach", commit)
        self.assertTrue(publish.yes_on_main(here, "0.2.0"))
        with self.assertRaises(SystemExit):
            publish.write_yes(here, "0.2.0", commit, " ")

    def test_without_a_yes_nothing_is_sent(self) -> None:
        bundle = self.write("game-0.2.0-windows.zip")
        with mock.patch.object(publish, "releases", return_value={}), mock.patch.object(publish, "kept_build", return_value=bundle), \
                mock.patch.object(publish.rough, "show", return_value=[]), \
                mock.patch.object(publish, "make_site", return_value=self.tmp), mock.patch.object(publish, "yes_on_main", return_value=False), \
                mock.patch.object(publish, "push_site") as push, mock.patch.object(publish, "run", return_value="abcdef0123") as run:
            self.assertEqual(publish.put_online(mock.Mock(root=self.tmp), self.tmp, "a/b", "0.2.0"), 0)
            push.assert_not_called()
            self.assertFalse([c for c in run.call_args_list if c.args[0][0] == "gh"])

    def test_a_kept_build_with_rough_things_needs_its_reason_again(self) -> None:
        with mock.patch.object(publish, "releases", return_value={}), mock.patch.object(publish, "kept_build", return_value=self.write("x.zip")), \
                mock.patch.object(publish.rough, "show", return_value=[mock.Mock()]), mock.patch.object(publish, "make_site") as site:
            self.assertEqual(publish.put_online(mock.Mock(root=self.tmp), self.tmp, "a/b", "0.2.0"), 1)
            site.assert_not_called()

    def test_a_build_is_used_again_only_for_its_own_commit(self) -> None:
        git(self.tmp, "init", "-q")
        bundle = self.write(".gk/release/game-0.2.0-windows.zip")
        git(self.tmp, "commit", "-q", "--allow-empty", "-m", "a")
        self.assertIsNone(publish.kept_build(self.tmp, "0.2.0"))
        publish.note_of(bundle).write_text(json.dumps({"commit": git(self.tmp, "rev-parse", "HEAD"), "sha256": publish.sha(bundle)}))
        self.assertEqual(publish.kept_build(self.tmp, "0.2.0"), bundle)
        bundle.write_bytes(b"other")
        self.assertIsNone(publish.kept_build(self.tmp, "0.2.0"))
        bundle.write_bytes(b"x")
        git(self.tmp, "commit", "-q", "--allow-empty", "-m", "b")
        self.assertIsNone(publish.kept_build(self.tmp, "0.2.0"))

    def test_a_hidden_release_is_not_online(self) -> None:
        zip_ = [{"size": 5}]
        found = {"0.1.0": {"draft": False, "assets": zip_}, "0.2.0": {"draft": True, "assets": zip_}, "0.3.0": {"draft": False, "assets": []}}
        self.assertEqual(publish.online(found), {"0.1.0": 5})

    def test_a_version_is_hidden_only_after_the_site_without_it_could_be_made(self) -> None:
        there = {"0.1.0": {"draft": False, "assets": [{"size": 5}]}, "0.2.0": {"draft": False, "assets": [{"size": 6}]}}
        with mock.patch.object(publish, "releases", return_value=there), mock.patch.object(publish, "run") as run, \
                mock.patch.object(publish, "make_site", side_effect=SystemExit("no notes")) as made:
            with self.assertRaises(SystemExit):
                publish.take_back(mock.Mock(root=self.tmp), self.tmp, "a/b", "0.2.0")
            self.assertEqual(made.call_args.args[-1], {"0.1.0": 5})
            run.assert_not_called()

    def test_a_failed_publish_is_taken_back_also_when_the_network_was_away(self) -> None:
        there = {"0.1.0": {"draft": False, "assets": [{"size": 5}]}}
        with mock.patch.object(publish, "releases", side_effect=[SystemExit("offline"), there]), mock.patch.object(publish.time, "sleep"), \
                mock.patch.object(publish, "take_back", return_value=0) as back:
            publish.roll_back(mock.Mock(), self.tmp, "a/b", "0.1.0")
            back.assert_called_once()

    def test_an_answer_cut_off_halfway_is_tried_again(self) -> None:
        self.write("out/a.mp4", b"all")
        answers = mock.MagicMock()
        answers.return_value.__enter__.return_value.read.side_effect = [http.client.IncompleteRead(b"a"), b"all"]
        with mock.patch.object(publish.urllib.request, "urlopen", answers), mock.patch.object(publish.time, "sleep"):
            self.assertEqual(publish.wait_for_pages(self.tmp / "out", "https://x/"), [])

    def ask_as_a_stranger(self, answers: list) -> tuple[list[str], mock.Mock]:
        """`answers`: what GitHub gives for the zip, one after the other; the last one from then on."""
        bundle = self.write("game-0.2.0-windows.zip", b"zip")
        page = f'<a class="get" href="{publish.patch.zip_url(self.tmp, "a/b", "0.2.0")}">x</a>'.encode()
        with self.github(answers, page), mock.patch.object(publish.release, "walk", return_value=([], "")) as walk:
            return publish.stranger_trouble(mock.Mock(root=self.tmp), self.tmp, "a/b", "0.2.0", bundle), walk

    def take_back(self, answers: list) -> int:
        there = {"0.2.0": {"draft": False, "assets": [{"size": 6}]}}
        with self.github(answers), mock.patch.object(publish, "releases", return_value=there), mock.patch.object(publish, "run"), \
                mock.patch.object(publish, "make_site", return_value=self.tmp), mock.patch.object(publish, "push_site"):
            return publish.take_back(mock.Mock(root=self.tmp), self.tmp, "a/b", "0.2.0")

    @contextlib.contextmanager
    def github(self, answers: list, page: bytes = b""):
        """No network, and a clock that only goes on while somebody sleeps."""
        left, self.now = list(answers), 0.0

        def fetch(url: str, most: int | None = None) -> bytes | None:
            if not url.endswith(".zip"):
                return page
            answer = left.pop(0) if len(left) > 1 else left[0]
            if isinstance(answer, OSError):
                raise answer
            return answer

        def sleep(seconds: float) -> None:
            self.now += seconds

        with mock.patch.object(publish, "fetch", fetch), mock.patch.object(publish, "wait_for_pages", return_value=[]), \
                mock.patch.object(publish.time, "sleep", sleep), mock.patch.object(publish.time, "monotonic", lambda: self.now):
            yield

    def test_a_zip_that_comes_late_is_waited_for_and_played(self) -> None:
        bad, walk = self.ask_as_a_stranger([None, OSError("503"), b"zi", b"zip"])
        self.assertEqual(bad, [])
        walk.assert_called_once()

    def test_a_zip_that_never_comes_is_trouble_after_a_while(self) -> None:
        for answer, says in ((None, "not there"), (b"other", "not the one built here"), (OSError("503"), "503")):
            bad, walk = self.ask_as_a_stranger([answer])
            self.assertIn(says, bad[0])
            self.assertLessEqual(self.now, publish.ZIP_WAIT + publish.ZIP_AGAIN)
            walk.assert_not_called()

    def test_a_version_is_taken_back_when_its_zip_is_gone(self) -> None:
        self.assertEqual(self.take_back([b"z", OSError("503"), None]), 0)
        self.assertGreater(self.now, 0.0)
        self.assertEqual(self.take_back([b"z"]), 1)
        self.assertLessEqual(self.now, publish.ZIP_WAIT + publish.ZIP_AGAIN)
        self.assertEqual(self.take_back([OSError("offline")]), 1)

    def test_the_link_is_the_one_of_the_button(self) -> None:
        self.assertEqual(publish.download_link('<a href="b">x</a><a class="get" href="https://a/z.zip">y</a>'), "https://a/z.zip")
        self.assertEqual(publish.download_link('<span class="get off">no build yet</span>'), "")


if __name__ == "__main__":
    unittest.main()
