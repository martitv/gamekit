---
name: devlog
description: Record before, during and after snapshots of a task so the GDD page can show how a feature came to be. Use during /implement on visual tickets, or whenever someone wants the process documented. Usage: /devlog <issue> <before|during|after> [note]
argument-hint: <issue number> <before|during|after> [note]
---

Three snapshots per task tell the story: where it started, the first time it showed up on screen, where it ended. They cost a minute and are the most fun part of the GDD page later. `gk` means `uv run tools/gk.py`.

1. **Capture** from the real game, same scene and camera for all three stages where possible:
   `gk capture demo/<scene>.tscn --seconds 3`
   A still is enough for static things; use the `clip.mp4` for anything that moves. No demo scene yet for **before**: capture the main scene, or skip the stage.

2. **Log it**, with a note a teammate would enjoy reading:
   `gk snapshot <issue> <stage> <file> --note "<one line>" --section <slug>`

   Good notes say what changed or what went wrong: "first pass: trail renders behind the ground", "cut the shockwave, it hid the enemy".

3. **Share**: `gk media push`, commit `design/devlog/` and `design/media.jsonl` with the task.

On by default for `area:vfx|art|animation|ui|level` tickets, skipped with `--no-devlog` on `/implement`. A failed attempt worth remembering is a fine **during** snapshot.
