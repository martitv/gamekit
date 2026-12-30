"""The site says nothing it should not, and a draft holds the right pull requests. Run: uv run tools/test_patch.py"""
# /// script
# requires-python = ">=3.10"
# ///
import json
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import patch  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PLACES = [["Enemies", "game/(scripts|data)/enemies/"], ["Items", "game/data/items/"], ["The rest", "game/"]]
NOTES = {"version": "0.2.0", "date": "2027-01-01", "draft": False, "title": "The harbour", "picture": "", "alt": "", "intro": "New: a harbour.",
         "groups": [{"name": "The rest", "entries": [{"icon": "", "title": "The crane", "lines": ["It lifts."]}]}]}
LOG = ("\0The giant slams (#36) (#38)\n\ngame/scripts/enemies/giant.gd\ndocs/x.md\n"
       "\0Only words (#39)\n\ndocs/workflow.md\n\0A demo (#12)\n\ngame/demo/door_try.gd\n"
       "\0Big weapons are slow (#37)\n\ngame/data/items/crowbar.tres\n\0Fix the door (#5)\n\ngame/scripts/levels/door.gd\n\0Pushed by hand\n\ngame/scripts/a.gd\n")


class PatchTest(unittest.TestCase):
    def test_a_draft_has_the_pull_requests_that_change_the_game(self) -> None:
        pulls = patch.merged(LOG)
        self.assertEqual([(p["number"], p["title"]) for p in pulls], [(38, "The giant slams"), (37, "Big weapons are slow"), (5, "Fix the door")])
        made = patch.draft("0.2.0", "a", "b", pulls, {38: "why"}, PLACES)
        self.assertTrue(made["draft"])
        self.assertEqual([(g["name"], [e["from"] for e in g["entries"]]) for g in made["groups"]],
                         [("Enemies", [[38]]), ("Items", [[37]]), ("Fixes", [[5]])])
        self.assertEqual(made["groups"][0]["entries"][0]["raw"], "why")

    def test_versions_are_ordered_as_numbers(self) -> None:
        self.assertGreater(patch.order("0.10.0"), patch.order("0.9.1"))

    def test_what_players_should_not_read_is_found(self) -> None:
        for text in ("see #38", "`giant`", "run gk site", "https://example.com", "Nordmannsen said", "a@b.no", "the Secret of it"):
            self.assertTrue(patch.told(text, ["secret"], people=["Nordmannsen"]), text)
        self.assertEqual(patch.told("It leaps. 2.4 m → 3.8 m", ["secret"]), [])
        self.assertEqual(patch.told('<a href="https://x.io/a">', [], ["https://x.io/a"]), [])

    def test_the_keys_can_come_from_the_list_the_game_shows(self) -> None:
        keys = dict(patch.keys_of('[node name="Keys"]\nkeys = "H  hide this\nSpace  jump"\n'))
        self.assertEqual(keys["Space"], "jump")
        self.assertEqual(keys["H"], "show or hide the keys")

    def test_the_page_of_this_game_builds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(patch.build(ROOT, ROOT, Path(tmp) / "site").exists())


class SiteTest(unittest.TestCase):
    """A made-up game with one version."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "game"
        for name, text in (("game/project.godot", 'config/name="Quiet Harbour"\n'), ("site/patches/0.2.0.json", json.dumps(NOTES)), ("site/style.css", "")):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        about = json.loads((ROOT / "site/site.json").read_text(encoding="utf-8")) | {"repo": "a/b", "adults": "For adults", "keys": [["Space", "jump"]], "keys_from": ""}
        (self.root / "site/site.json").write_text(json.dumps(about), encoding="utf-8")
        (self.root / "site/media").mkdir()
        for name in ("front.mp4", "front.jpg"):
            (self.root / "site/media" / name).write_bytes(b"x")

    def build(self, to: str, *args, **more) -> Path:
        return patch.build(self.root, self.root, self.tmp / to, *args, **more)

    def test_the_site_builds_and_each_file_it_names_is_there(self) -> None:
        index = self.build("site")
        pages = list(index.parent.rglob("*.html"))
        self.assertGreaterEqual(len(pages), 3)
        for page in pages:
            for link in re.findall(r'(?:src|href|poster)="([^"#]+)', page.read_text(encoding="utf-8")):
                if not link.startswith("http"):
                    self.assertTrue((page.parent / link).exists(), f"{page.name}: {link}")

    def test_what_still_waits_shows_in_a_draft_and_stops_a_finished_page(self) -> None:
        notes = json.loads(json.dumps(NOTES)) | {"draft": True}
        notes["groups"][0]["entries"][0]["waits"] = "a clip of the shot"
        with mock.patch.object(patch, "patches", return_value=[notes]):
            self.build("site", drafts=True)
            self.assertIn("a clip of the shot", (self.tmp / "site/patches/0.2.0.html").read_text(encoding="utf-8"))
            with self.assertRaises(SystemExit):
                self.build("online", {}, drafts=True)
            notes["draft"] = False
            with self.assertRaisesRegex(SystemExit, "still waits"):
                self.build("done")

    def test_online_the_button_gives_the_newest_version_a_stranger_can_download(self) -> None:
        index = self.build("with", {"0.2.0": 312_000_000})
        text = index.read_text(encoding="utf-8")
        self.assertIn('class="get" href="https://github.com/a/b/releases/download/0.2.0/quiet-harbour-0.2.0-windows.zip"', text)
        self.assertIn("312 MB", text)
        self.assertFalse((index.parent / "download").exists())
        index = self.build("without", {})
        self.assertIn("No build to download", index.read_text(encoding="utf-8"))
        self.assertFalse((index.parent / "patches/0.2.0.html").exists())
        with self.assertRaises(SystemExit):
            self.build("unknown", {"99.0.0": 1})

    def test_the_page_says_what_windows_asks_and_who_it_is_for(self) -> None:
        text = self.build("site", {}).read_text(encoding="utf-8")
        for words in ("Quiet Harbour", "Windows protected your PC", "More info", "Run anyway", "early test build", "For adults", "<dt>Space</dt>"):
            self.assertIn(words, text)

    def test_nothing_goes_online_without_its_first_clip(self) -> None:
        (self.root / "site/media/front.mp4").unlink()
        self.assertTrue(self.build("here").exists())
        with self.assertRaisesRegex(SystemExit, "front.mp4"):
            self.build("online", {})


if __name__ == "__main__":
    unittest.main()
