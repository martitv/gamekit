---
name: demo
description: Build or open a demo scene - the live window where a human judges look and feel, picks between variants and tunes values with sliders that save back to the project. Use for any sign-off on visuals, motion or feel, and whenever tuning by description is going in circles.
---

A human judges the game in a running window, never from screenshots. Screenshots and clips are for the session's own checks and for the review gate. `gk` means `uv run tools/gk.py`.

## The scaffold

`game/demo/gk_demo.gd` (`GkDemo`) gives every demo the same controls:

| Control | Does |
| --- | --- |
| Hold right mouse + W A S D, Q/E, Shift | Fly camera |
| 1-9 | Switch variant |
| F1 | Show or hide the panel |
| F2 | Feature on/off |
| F5 | Save tweaks |

Keys are letters, digits and F-keys only; punctuation differs between keyboard layouts.

## Making one

Copy `game/demo/demo_example.gd` and `.tscn` to `demo_<feature>.gd/.tscn` and edit `setup()`:

- **Use the production scene and scripts.** The demo isolates the feature; it does not reimplement it. A look approved in a demo that runs different code is approved for nothing.
- **Variants** for anything where the question is "which one": `add_variant("name", func() -> void: ...)`. Two to four, named after what differs. This is how a human answers a look question without having to describe anything.
- **Tweaks** for every value someone might want to nudge: `add_tweak("label", target, "property", min, max)`. Put tunables in a `Resource` saved as `.tres` and bind tweaks to it, so Save writes real project data. Tweaks on other objects are saved to `game/demo/tweaks/<scene>.json` and re-applied on the next run.
- **Feature toggle**: connect `feature_toggled` so the review gate can capture OFF and ON.
- Frame the camera at normal gameplay distance. Add a second camera position only as a variant.
- Anything that needs a trigger (an attack, an impact) loops by itself on a timer, so a capture and a person both see it without pressing anything.

Add a smoke test in `game/test/unit/` that the scene instantiates.

## Showing it

`gk run demo/demo_<feature>.tscn` opens it live. Tell the human which variants exist and which sliders matter, then wait. When they have tuned and saved, read the changed `.tres` or tweak JSON to see what they chose, and commit it.

Captures for your own checks: `gk capture demo/demo_<feature>.tscn -- --variant=<name>` (add `--off` for the OFF pass).

Demo scenes are kept and committed; they are the project's showroom. Scratch scenes for a one-off experiment are deleted before `/done`.
