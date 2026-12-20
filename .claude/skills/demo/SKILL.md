---
name: demo
description: "Build or open a demo scene - a live window where a human judges look and feel, picks variants and tunes sliders that save to the project. Use for sign-off on visuals, motion or feel, or when tuning by description fails."
---

`gk` = `uv run tools/gk.py`. A human judges in a running window, not from screenshots. Captures are for your own checks and the review gate.

## Controls (`game/demo/gk_demo.gd`, `GkDemo`)

| Control | Does |
| --- | --- |
| Hold right mouse + W A S D, Q/E, Shift | Fly camera |
| 1-9 | Switch variant |
| F1 | Show or hide panel |
| F2 | Feature on/off |
| F5 | Save tweaks |

## Steps

1. Copy `game/demo/demo_example.gd` and `.tscn` to `demo_<feature>.gd/.tscn`. Edit `setup()`.
2. Use the production scene and scripts. Do not reimplement the feature in the demo.
3. "Which one" questions: `add_variant("name", func() -> void: ...)`. 2–4 variants, named after the difference.
4. Values to nudge: `add_tweak("label", target, "property", min, max)`. Bind tweaks to a `Resource` saved as `.tres`, so F5 writes project data. Tweaks on other objects save to `game/demo/tweaks/<scene>.json` and load on the next run.
5. Connect `feature_toggled` so the review gate can capture OFF and ON.
6. Put the camera at normal gameplay distance. A second camera position is a variant.
7. A triggered event (attack, impact) loops on a timer. No key press needed.
8. Add a smoke test in `game/test/unit/` that the scene instantiates.

## Output

1. `gk run demo/demo_<feature>.tscn`. Tell the human the variants and the sliders that matter. Wait.
2. After they save, read the changed `.tres` or tweak JSON. Commit it.

Own checks: `gk capture demo/demo_<feature>.tscn -- --variant=<name>`. Add `--off` for the OFF pass.

Commit demo scenes and keep them. Delete scratch scenes before `/done`.
