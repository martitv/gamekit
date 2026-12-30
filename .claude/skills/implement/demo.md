# Demo scene

`gk` = `uv run tools/gk.py`. A live window to compare variants and turn sliders. The director judges feel there, not from screenshots.

## Controls (`game/demo/gk_demo.gd`, `GkDemo`)

| Control | Does |
| --- | --- |
| Hold right mouse + W A S D, Q/E, Shift | Fly camera |
| 1-9 | Switch variant |
| F1 | Show or hide panel |
| F2 | Feature on/off |
| F5 | Save tweaks |
| F3 | Back to the game's view |
| H | The keys |

Nothing covers the picture: keys are in the list that H opens, before the game's own. `GkDemo` puts its variants there, a demo adds its keys in `keys()`. A demo that is not a `GkDemo`: `var _words: DemoWords = DemoWords.of(self, KEYS)` in `_ready`. What it is, what it does and what to press stands small at the top edge, and goes while H is open: `_words.how = "DOOR. E opens it. It falls shut by itself"` (`how()` in a `GkDemo`). One line; not shown with `--auto`. Somebody who never saw it knows within 5 seconds what to press and what is special. What one must see while one plays (which way is on, the number to judge): `_words.line`, one short line, never keys. No letter that the game uses itself (`game/project.godot`, `[input]`). `test_demo_words.gd` fails on a demo that makes a `Label` of its own.

## Steps

1. Copy `game/demo/demo_example.gd` and `.tscn` to `demo_<feature>.gd/.tscn`. Edit `setup()`.
2. Use the production scene and scripts. Do not reimplement the feature in the demo.
3. What is not judged holds still: enemies do nothing unless the demo is about them (a key lets them act). Put things where the effect shows.
4. "Which one" questions: `add_variant("name", func() -> void: ...)`. 2–4 variants, named after the difference.
5. Values to nudge: `add_tweak("label", target, "property", min, max)`. Bind tweaks to a `Resource` saved as `.tres`, so F5 writes project data. Tweaks on other objects save to `game/demo/tweaks/<scene>.json` and load on the next run.
6. Connect `feature_toggled` so the review gate can capture OFF and ON.
7. Put the camera at normal gameplay distance. A second camera position is a variant.
8. A triggered event (attack, impact) loops on a timer. No key press needed.
9. Add a smoke test in `game/test/unit/` that the scene instantiates.

## Output

1. Make your best variant the default and land it. Name the scene, the variants and the sliders that matter in the `play` comment (`/done`). Do not wait.
2. When the director is here: `uv run tools/gk.py playtest demo/demo_<feature>.tscn`. After they save, read the changed `.tres` or tweak JSON. Commit it.

Own checks: `gk capture demo/demo_<feature>.tscn -- --variant=<name>`. Add `--off` for the OFF pass.

Keep demo scenes. Delete scratch scenes before `/done`.
