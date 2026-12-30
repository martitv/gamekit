"""What is still rough in the game is listed, and a release is not built over it without a reason. Run: uv run tools/test_rough.py"""
# /// script
# requires-python = ">=3.10"
# dependencies = ["markdown>=3.5", "pillow>=10.1"]
# ///
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import release  # noqa: E402
import rough  # noqa: E402

GAME = Path(__file__).resolve().parent.parent / "game"
KNOWN = {k: v for k, v in json.loads(rough.KNOWN.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def told(**row) -> str:
    return "GK_ROUGH " + json.dumps(row)


def issue(number: int, *labels: str) -> dict:
    return {"number": number, "title": "t", "labels": [{"name": label} for label in labels]}


class RoughTest(unittest.TestCase):
    def test_one_thing_in_two_places_is_one_line_with_both(self) -> None:
        log = "\n".join(["Godot 4.8", told(kind="level", scene="harbour", name="StreetLamp", shapes=1, at=[100.6, 54.9]),
                         told(kind="level", scene="harbour", name="StreetLamp", shapes=1, at=[63.6, 33]), "GK_ROUGH_DONE 2"])
        things = rough.seen(log)
        self.assertEqual([(t.key, t.places) for t in things], [("street_lamp", ["harbour 100.6,54.9", "harbour 63.6,33"])])
        self.assertIn("street lamp: plain shapes  #60  at harbour 100.6,54.9; harbour 63.6,33", rough.lines(things, {"street_lamp": {"ticket": 60}}, {60})[1])

    def test_outside_a_level_a_thing_is_named_by_its_scene(self) -> None:
        things = rough.seen("\n".join([told(kind="item", scene="brass_key", name="Ring", shapes=2), told(kind="item", scene="brass_key", name="Bow", shapes=1)]))
        self.assertEqual([(t.key, t.wrong) for t in things], [("brass_key", "plain shapes")])

    def test_what_is_meant_is_left_out_and_two_names_are_one_thing(self) -> None:
        things = [rough.Thing("fly", "level", "x"), rough.Thing("guard", "level", "x", ["a"]), rough.Thing("boxes", "body", "x", ["b"])]
        left = rough.rough(things, {"fly": {"meant": "small"}, "boxes": {"same_as": "guard"}})
        self.assertEqual([(t.key, t.places) for t in left], [("guard", ["a", "b"])])

    def test_no_ticket_and_a_closed_one_are_said(self) -> None:
        things, known = [rough.Thing("a", "item", "x"), rough.Thing("b", "item", "x")], {"b": {"ticket": 5}}
        said = rough.lines(things, known, {6})
        self.assertIn("NO TICKET", said[1])
        self.assertIn("#5 IS CLOSED", said[2])
        self.assertNotIn("CLOSED", rough.lines(things, known, None)[2])

    def test_code_that_makes_a_shape_is_found_and_a_body_for_a_shader_is_not(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for name, text in (("ball.gd", "SphereMesh.new()\nStandardMaterial3D.new()"), ("fire.gd", "BoxMesh.new()\nShaderMaterial.new()"), ("sheet.gd", "QuadMesh.new()"),
                               ("stairs.gd", "_box(stone, [])")):
                (Path(tmp) / "scripts").mkdir(exist_ok=True)
                (Path(tmp) / "scripts" / name).write_text(text)
            self.assertEqual([t.key for t in rough.in_code(Path(tmp))], ["scripts/ball.gd"])

    def test_tickets_of_the_game_that_are_not_done(self) -> None:
        said = rough.flaws([issue(1, "P1", "play"), issue(2, "P2", "play"), issue(3, "P0", "blocked"), issue(4, "P1"), issue(5, "P1", "in-progress", "area:tooling")])
        self.assertEqual([line.split()[0] for line in said], ["#1", "#3"])

    def test_every_script_and_effect_named_as_known_is_there_and_still_makes_shapes(self) -> None:
        makes = {t.key for t in rough.in_code(GAME)}
        self.assertEqual([key for key in KNOWN if "/" in key and key not in makes], [])
        for key, says in KNOWN.items():
            self.assertTrue(says.keys() <= {"is", "ticket", "same_as", "meant", "note"} and says, key)
            self.assertIn(says.get("same_as", key), KNOWN)

    def test_a_release_over_rough_things_needs_a_reason(self) -> None:
        things = [rough.Thing("a", "item", "x")]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertTrue(release.may_be_rough([], None))
            self.assertFalse(release.may_be_rough(things, None))
            self.assertFalse(release.may_be_rough(things, " "))
            self.assertTrue(release.may_be_rough(things, "only for ourselves"))
        self.assertIn("only for ourselves", out.getvalue())


if __name__ == "__main__":
    unittest.main()
