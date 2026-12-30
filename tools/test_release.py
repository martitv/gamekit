"""What must not leave the computer is found in a build. Run: uv run tools/test_release.py"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown>=3.5", "pillow>=10.1"]
# ///
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import release  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KEY = "abcd" * 8


class ReleaseTest(unittest.TestCase):
    def test_the_game_itself_may_ship(self) -> None:
        self.assertEqual(release.bad_paths(["scripts/debug/playtest.gdc", "data/levels/harbour.json", ".godot/imported/rat.png-1.ctex",
                                            "project.binary", "icon.svg", "scenes/levels/harbour.tscn.remap"]), [])

    def test_each_thing_that_must_stay_here_is_found(self) -> None:
        for path in (".env", "scripts/.env", ".env.local", "design/GDD.md", "assets/design/x.png", "test/unit/test_items.gdc", "demo/door_try.tscn",
                     "tools/check_scripts.gdc", "addons/gut/gut.gdc", ".gutconfig.json", "override.cfg", "assets/film.mp4", "data/sound.f32",
                     "data/playtest/frames.csv", ".gk/shots/a.png", "data/feedback.jsonl"):
            self.assertEqual(release.bad_paths([path]), [path])

    def test_names_in_what_godot_wrote_are_not_ours(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder, template = Path(tmp) / "game", Path(tmp) / "template.exe"
            (folder / "licences").mkdir(parents=True)
            template.write_bytes(b"by Smith")
            exe, licence = folder / "Harbour.exe", folder / "licences/Godot.txt"
            exe.write_bytes(b"by Smith")
            self.assertEqual(release.godots_own(folder, "Harbour", template), {exe, licence})
            exe.write_bytes(b"by Smith, changed")
            self.assertEqual(release.godots_own(folder, "Harbour", template), {licence})

    def test_a_key_is_found_and_not_said(self) -> None:
        found = release.leaks(b"\x00x" + KEY.encode() + b"\x00", release.secrets_of({"FAL_KEY": KEY, "GODOT": "C:/Tools/Godot/godot.exe"}))
        self.assertEqual(found, ["the value of FAL_KEY"])

    def test_a_key_nobody_has_in_a_file_is_found_by_its_look(self) -> None:
        self.assertTrue(release.leaks(b'const KEY = "sk-ant-' + b"a1" * 20 + b'"', {}))

    def test_a_path_of_this_computer_is_found(self) -> None:
        self.assertTrue(release.leaks(b"x C:/Users/somebody/game x", {}, ["C:/Users/somebody"]))

    def test_who_we_are_is_found_and_not_said(self) -> None:
        words = release.private_words(["Ola Kari Nordmannsen\tola.n@example.com", "studio\tx@y.no"], {"USERNAME": "olanor", "COMPUTERNAME": "OLASPC"}, {"studio"})
        self.assertNotIn("studio", words)
        for text in (b"by ola kari NORDMANNSEN.", b"\x00ola.n@example.com\x00", b"C/olanor/x", b"on OLASPC"):
            found = release.personal(text, words, is_ours=False)
            self.assertTrue(found, text)
            self.assertNotIn("nordmannsen", " ".join(found).lower())
        self.assertEqual(release.personal(b"Accepted by studio. Made by Ola", words), [])

    def test_any_address_or_path_counts_in_a_file_of_ours_only(self) -> None:
        for text in (b"mail some.body@example.com", b"D:\\Users\\kari\\x.blend", b"C:/Users/kari/x", b"/home/kari/x.png", b"/Users/kari/x"):
            self.assertEqual(len(release.personal(text, {})), 1, text)
            self.assertEqual(release.personal(text, {}, is_ours=False), [])
        self.assertEqual(release.personal(b"res://scenes/home/door.tscn user://notes/calls.jsonl @export_range", {}), [])

    def test_an_empty_key_matches_nothing(self) -> None:
        self.assertEqual(release.leaks(b"anything", release.secrets_of({"FAL_KEY": "", "TRIPO_API_KEY": "x"})), [])

    def test_an_asset_needs_a_line_that_lets_us_give_it_away(self) -> None:
        rows = release.credit_rows("| Path | Source | Licence | Issue |\n| --- | --- | --- | --- |\n"
                                   "| `game/assets/a/rat_*.glb` | us | own work | #1 |\n| `assets/a/song.ogg` | them | CC BY-NC 4.0 | #2 |\n"
                                   "| `game/assets/b/` bus, tree | us | own work | #3 |\n")
        self.assertEqual(release.uncredited(["assets/a/rat_grey.glb", "assets/a/rat_grey_skin.png", "assets/b/bus.glb"], rows), [])
        self.assertEqual(release.uncredited(["assets/a/song.ogg"], rows), ['assets/a/song.ogg: licence "CC BY-NC 4.0"'])
        for asset in ("assets/b/car.glb", "assets/a/new.png"):
            self.assertEqual(release.uncredited([asset], rows), [f"{asset}: no line in CREDITS.md"])

    def test_it_says_what_is_big_and_what_is_there_twice(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in ((f".godot/imported/a.png-{'0' * 32}.ctex", b"x" * 20_000), (f".godot/imported/b.png-{'1' * 32}.ctex", b"x" * 20_000),
                               ("data/small.res", b"y"), ("data/small_too.res", b"y"), ("data/big.res", b"z" * 30_000)):
                (Path(tmp) / name).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / name).write_bytes(data)
            said = release.weight(Path(tmp))
        self.assertTrue(said[1].endswith("data/big.res"))
        self.assertEqual([line for line in said if "TWICE" in line], ["TWICE in the build, 0.0 MB each: a.png.ctex, b.png.ctex"])

    def test_every_asset_of_the_game_has_such_a_line(self) -> None:
        files = subprocess.run(["git", "ls-files", "game/assets"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.splitlines()
        assets = release.shipped_assets([f.removeprefix("game/") for f in files if not f.endswith(".import")], ROOT / "game")
        self.assertEqual(release.uncredited(assets, release.credit_rows((ROOT / "game/assets/CREDITS.md").read_text(encoding="utf-8"))), [])

    def test_a_warning_a_player_gets_counts_and_godots_goodbye_does_not(self) -> None:
        self.assertEqual(release.log_trouble("[walk] fine\nWARNING: 19 ObjectDB instances were leaked at exit\n"), [])
        self.assertEqual(len(release.log_trouble("WARNING: no key\nSCRIPT ERROR: x\nUSER ERROR: y")), 3)

    def test_the_templates_are_those_of_this_godot(self) -> None:
        for said, folder in (("4.8.stable.official.6b1d9928d", "4.8.stable"), ("4.8.1.stable.official.x", "4.8.1.stable"), ("4.9.beta2.official.x", "4.9.beta2")):
            self.assertEqual(release.templates_of(said), folder)

    def test_the_project_has_the_line_the_version_goes_in(self) -> None:
        self.assertEqual(len(release.VERSION_LINE.findall((ROOT / "game/project.godot").read_text(encoding="utf-8"))), 1)


if __name__ == "__main__":
    unittest.main()
