"""gk trace, and that assets keep naming what they were made from. Run: uv run tools/test_trace.py"""
# /// script
# requires-python = ">=3.10"
# ///
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import trace_refs  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UNLINKED = 0  # rows of a game that began before this check. Lower it when you link one; never raise it


def judge(row: dict) -> str:
    return row.get("judge", "")


class TraceTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for d in ("game/assets/models/enemies", "design/refs", "design/compendium", "design/sections"):
            (self.root / d).mkdir(parents=True)
        for f in ("rat_a.glb", "rat_b.glb", "tick.glb", "lost.glb", "two_poster.glb"):
            (self.root / "game/assets/models/enemies" / f).write_bytes(b"x")
        (self.root / trace_refs.CREDITS).write_text(
            "| Path | Source | Licence | Issue |\n| --- | --- | --- | --- |\n"
            "| `game/assets/models/enemies/rat_*.glb` | Ours, `tools/rat.py` (from `rat-sheet`) | own | #68 |\n"
            "| `game/assets/models/enemies/two_*.glb` | Ours (from `rat-sheet`, `rat-poster`) | own | #70 |\n"
            "| `assets/models/enemies/tick.glb` | Ours | own | #99 |\n", encoding="utf-8")
        rows = [
            {"id": "first", "state": "accepted", "judge": "director", "kind": "image", "at": "2026-01-01", "file": "refs/x/first.png"},
            {"id": "concept", "state": "rejected", "judge": "director", "reason": "too cute", "parent": "first", "kind": "image", "entity": "rat"},
            {"id": "rat-sheet", "state": "accepted", "judge": "ai", "parent": "concept", "kind": "image", "entity": "rat", "prompt": "a rat"},
            {"id": "rat-poster", "state": "accepted", "parent": "concept", "kind": "image", "entity": "rat"},
        ]
        (self.root / "design/refs/enemies.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        (self.root / "design/compendium/rat.md").write_text("---\ntitle: Rat\nsection: enemies\n---\n", encoding="utf-8")
        (self.root / "design/compendium/tick.md").write_text("---\ntitle: Tick\n---\n", encoding="utf-8")
        (self.root / "design/sections/05-enemies.md").write_text("a\n\n## Look checklist\n- x\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)

    def trace(self, what: str) -> str:
        return "\n".join(trace_refs.trace(self.root, self.root / "media", judge, what))

    def test_an_asset_leads_back_to_the_first_picture(self) -> None:
        for name in ("rat_a.glb", "game/assets/models/enemies/rat_a.glb", "res://assets/models/enemies/rat_a.glb"):
            out = self.trace(name)
            self.assertIn("#68", out)
            steps = re.findall(r"^\d\. (\S+)", out, re.M)
            self.assertEqual(steps, ["first", "concept", "rat-sheet"], name)
        self.assertIn("reason: too cute", out)
        self.assertIn("made from one that was rejected", out)
        self.assertIn("[accepted by ai]", out)
        self.assertIn("first.png", out)

    def test_the_closest_row_counts(self) -> None:
        cell = "`game/assets/models/boss/calm*`, `angry*`"
        self.assertGreater(trace_refs.fits(cell, "assets/models/boss/angry.glb"), trace_refs.fits("`game/assets/models/boss/*`", "assets/models/boss/angry.glb"))
        self.assertEqual(trace_refs.fits(cell, "assets/models/rat/angry.glb"), 0)
        harbour = "`game/assets/models/harbour/` crane, boat"
        self.assertGreater(trace_refs.fits(harbour, "assets/models/harbour/boat.glb"), trace_refs.fits(harbour, "assets/models/harbour/tree.glb"))
        self.assertTrue(trace_refs.fits("`assets/ui/{a,b}.png`", "assets/ui/b.png"))

    def test_a_thing_shows_its_accepted_chains_and_checklist(self) -> None:
        out = self.trace("rat")
        self.assertIn("design/sections/05-enemies.md:3", out)
        self.assertIn("CHAIN to rat-sheet", out)
        self.assertIn("CHAIN to rat-poster", out)
        self.assertIn("(above)", out, "what they share is printed once")

    def test_a_reference_says_what_else_came_from_it(self) -> None:
        self.assertIn("also made from it, and in use: ", out := self.trace("concept"))
        self.assertIn("rat-poster", out)
        self.assertIn("rat-sheet", out)

    def test_a_row_for_several_files_gives_the_one_of_this_file(self) -> None:
        out = self.trace("two_poster.glb")
        self.assertIn("CHAIN to rat-poster", out)
        self.assertNotIn("CHAIN to rat-sheet", out)
        self.assertIn("for its other files: rat-sheet", out)

    def test_a_missing_link_is_said(self) -> None:
        out = self.trace("tick.glb")
        self.assertIn("names no reference id", out)
        self.assertIn("gk trace tick", out)
        self.assertIn("no line in", self.trace("lost.glb"))
        with self.assertRaises(SystemExit):
            self.trace("nothing.glb")

    def test_a_circle_of_parents_ends(self) -> None:
        refs = {"a": {"id": "a", "parent": "b"}, "b": {"id": "b", "parent": "a"}}
        self.assertEqual([r["id"] for r in trace_refs.chain(refs, "a")], ["b", "a"])
        self.assertEqual([r["id"] for r in trace_refs.made_from(refs, "a")], ["b"])


class RealAssetsTest(unittest.TestCase):
    def test_new_generated_assets_name_their_reference(self) -> None:
        refs = trace_refs.ledgers(ROOT)
        open_rows = []
        for line in (ROOT / trace_refs.CREDITS).read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
            if len(cells) > 3 and re.search(r"concept|nano-banana|tripo|model sheet|paintover|elevenlabs", cells[1], re.I) and not trace_refs.named(refs, cells[1]):
                open_rows.append(cells[0][:100])
        self.assertLessEqual(len(open_rows), UNLINKED, "a new CREDITS.md line has no reference id, like (from `rat-variants`):\n" + "\n".join(open_rows))
        self.assertGreaterEqual(len(open_rows), UNLINKED, f"well done: set UNLINKED to {len(open_rows)}")

    def test_a_from_names_a_reference_that_exists(self) -> None:
        refs = trace_refs.ledgers(ROOT)
        for ids in re.findall(r"\(from ((?:`[^`]+`(?:, )?)+)\)", (ROOT / trace_refs.CREDITS).read_text(encoding="utf-8")):
            for rid in re.findall(r"`([^`]+)`", ids):
                self.assertTrue(trace_refs.named(refs, f"`{rid}`"), f"no reference {rid}")


if __name__ == "__main__":
    unittest.main()
