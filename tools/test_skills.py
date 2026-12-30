"""No text points at a skill or a file of a skill that is not there. Run: uv run tools/test_skills.py"""
# /// script
# requires-python = ">=3.10"
# ///
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".claude" / "skills"
HAVE = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
# Commands of Claude Code itself.
OTHERS = {"code-review", "rename", "clear"}
# Skills gamekit once had: named in backticks without a slash, they are a dead pointer too.
GONE = {
    "blender-game-animation", "board", "character-sheet-pipeline", "claim", "devlog", "diagnosing-bugs",
    "game-animation-integration", "game-audio-workflow", "game-level-design", "game-ui-workflow", "game-vfx-workflow",
    "godot-editor", "handoff", "higgsfield-workflow", "image-reference-workflow", "materials-to-game",
    "motion-reference-workflow", "prototype", "style-guide", "task", "tdd", "to-spec", "to-tickets",
    "tripo-generation", "ubiquitous-language", "wayfinder",
}
# Also ordinary words: only with a slash do they mean the skill.
WORDS = {"board", "claim", "prototype", "task"}
SLASH = re.compile(r"(?<![\w./:<>~*)\]}-])/([a-z][a-z-]+)(?![\w/.*:-]|\s*>)")
TICKED = re.compile(r"`([a-z][a-z-]+)`")
LINK = re.compile(r"\]\(([^)#:<\s]+)\)")


def dead_names(text: str) -> set[str]:
    slash = {n for n in SLASH.findall(text) if n in GONE or n not in HAVE | OTHERS}
    return slash | {n for n in TICKED.findall(text) if n in GONE - HAVE - WORDS}


def texts() -> list[Path]:
    names = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [ROOT / n for n in names.splitlines() if (ROOT / n).is_file() and not n.startswith(("game/addons/", "kit-dev/"))]


class SkillsTest(unittest.TestCase):
    maxDiff = None

    def test_it_sees_a_dead_name(self) -> None:
        self.assertEqual(dead_names("Run `/claim <n>`, then /implement. See `tdd`."), {"claim", "tdd"})
        self.assertEqual(dead_names("`game/demo/x.gd`, and/or, res://demo/a, `/implement 3`, `gk ref`, </div>"), set())

    def test_every_named_skill_exists(self) -> None:
        dead = {str(p.relative_to(ROOT)): sorted(d) for p in texts() if (d := dead_names(p.read_text(encoding="utf-8")))}
        self.assertEqual(dead, {})

    def test_every_link_and_script_in_a_skill_exists(self) -> None:
        dead = []
        for p in SKILLS.rglob("*.md"):
            text = p.read_text(encoding="utf-8")
            dead += [f"{p.relative_to(SKILLS)}: {t}" for t in LINK.findall(text) if not (p.parent / t).exists()]
            dead += [f"{p.relative_to(SKILLS)}: {t}" for t in re.findall(r"\.claude/skills/[\w./-]+\.\w+", text) if not (ROOT / t).exists()]
        self.assertEqual(dead, [])


if __name__ == "__main__":
    unittest.main()
