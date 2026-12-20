---
name: blender-game-animation
description: "Rig and animate a supplied model in Blender, then export a verified glb with clips for Godot. Use when a model needs a rig, new clips or clip revisions. Usage: /blender-game-animation <section> <model file>"
---

Input: an accepted model and motion reference (`gk ref list <section>`), the ticket clip list. `gk` = `uv run tools/gk.py`.

## Steps

1. Read the ticket tier (`docs/tiers.md`), `design/style/animation.md` and `docs/asset-conventions.md`. At T0 and T1, use tweens or stock clips. Do not rig.
2. Get from the ticket: clips, fps, loop flags, root motion, gameplay events. Write unknown values as unresolved. Do not invent them.
3. Before you edit an existing `.blend`, list its rigs, Actions, slots, constraints and export settings. Keep a source copy.
4. Rig and skin. Test joint extremes before you make the full clip set.
5. Animate against the motion reference. Keep accepted Actions. Make a revision as a new Action.
6. Bake to a separate runtime skeleton. Keep the control rig in the source file.
7. Export glb: mesh, runtime bones, clips. Do not export helper bones, muted Actions or other scenes.
8. Do the checks in [export checks](references/engine-handoff.md). Read its gotchas. Run `gk blender inspect -- <file.glb>`.
9. Put the `.blend` in `design/media/sources/<section>/`, then `gk media push`. Put the glb in `game/assets/models/` with a `CREDITS.md` line. Run `gk import`.
10. Capture it in a demo scene (`/demo`). Register the capture: `gk ref add <section> <id> <file> --parent <reference id>`.
11. Give the manifest to `game-animation-integration`.

## Output

Manifest per clip: name, frame range, fps, duration in seconds, loop flag, root motion, event times in seconds and frames. State each as a separate fact: source accepted, export verified, integrated in the game.

## Gotchas

- Do not regenerate a supplied model.
- `duration = (last_frame - first_frame) / fps`. A change of fps alone changes speed. Resample in time.
- Scene range, preview range and NLA are separate settings. Check each. Bind each Action to its slot explicitly.
- Test normal Play after save and reopen. A render does not prove a usable source file.
