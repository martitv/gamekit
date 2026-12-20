---
name: godot
description: "Run, test, check and capture the Godot project, and the code and scene conventions of this repo. Use before you run Godot, write GDScript or edit scenes, and when a Godot run behaves strangely."
---

Godot 4.8 project in `game/` (`res://`). Run all through `gk` = `uv run tools/gk.py` (Windows, macOS, Linux).

## Commands

| Command | Use |
| --- | --- |
| `gk doctor` | What is installed and configured |
| `gk setup` | Once per clone. Installs the git filter that keeps per-person editor state out of `project.godot` |
| `gk import` | Fresh checkout or worktree; after a new `class_name`, `.tres`, `.tscn` or asset |
| `gk check` | Parse and type check all scripts |
| `gk test [file]` | GUT suite or one file |
| `gk run [scene]` | Live window for a human. Returns at once |
| `gk capture <scene> [--seconds 3] [-- args]` | `stills/`, `sheet.png`, `clip.mp4`, `audio.wav` in `.gk/captures/` |
| `gk editor` | Godot editor on this checkout, for a human |
| `gk blender inspect -- <file>` | Triangles, size, materials, rig, clips of a model |

## Rules

- Never start Godot from a shell tool. `gk` writes output to `.gk/logs/<name>.log` and prints a verdict.
- Judge by what `gk` prints. Godot's exit code is not reliable headless.
- A script that fails to parse can stall a headless run until timeout. If a command hangs, read the log.
- Headless renders nothing. Captures run windowed; a window shows. This is expected.
- Read stills with the Read tool. `sheet.png` shows the full capture in one image.
- Live editor or running game: optional `godot-editor` skill. Do not assume it is available.
- New trap: add one line to `docs/godot.md`.

## Conventions

Code and scene rules: [CONVENTIONS.md](CONVENTIONS.md). Read before you write GDScript or edit a scene.

## Tiers

`docs/tiers.md`. T0: primitive meshes, flat `StandardMaterial3D` colours, no particles, max one placeholder blip. A shader or particle system on a T0 or T1 ticket: stop and read the ticket again.
