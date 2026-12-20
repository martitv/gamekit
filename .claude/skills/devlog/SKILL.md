---
name: devlog
description: "Log before, during and after snapshots of a task for the GDD page. Use during /implement on visual tickets, or when someone wants the process recorded. Usage: /devlog <issue> <before|during|after> [note]"
argument-hint: "<issue number> <before|during|after> [note]"
---

`gk` = `uv run tools/gk.py`. Default on for `area:vfx|art|animation|ui|level` tickets. `/implement --no-devlog` turns it off.

| Stage | When |
| --- | --- |
| before | Start of the task |
| during | First visible result. A failed attempt to remember is also a during |
| after | End of the task |

## Steps

1. Capture from the real game. Use the same scene and camera for all stages when possible: `gk capture demo/<scene>.tscn --seconds 3`. Use a still for static things, `clip.mp4` for motion. No demo scene for before: capture the main scene, or skip the stage.
2. `gk snapshot <issue> <stage> <file> --note "<one line>" --section <slug>`. The note says what changed or what went wrong. Example: "cut the shockwave, it hid the enemy".
3. `gk media push`. Commit `design/devlog/` and `design/media.jsonl` with the task.
