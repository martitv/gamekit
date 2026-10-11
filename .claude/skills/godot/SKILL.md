---
name: godot
description: How to run, test, check and capture the Godot project in this repo, and the conventions its code and scenes follow. Use before running Godot in any way, before writing GDScript or editing scenes, and when a Godot run behaves strangely.
---

The Godot 4.7 project is in `game/` (`res://` is `game/`). Everything goes through `gk` = `uv run tools/gk.py`, which works the same on Windows, macOS and Linux.

## Commands

| Command | Use |
| --- | --- |
| `gk doctor` | What is installed and configured on this machine |
| `gk import` | Import pass. Needed in a fresh checkout or worktree, and after adding a `class_name`, `.tres`, `.tscn` or asset |
| `gk check` | Parse and type check every script |
| `gk test [file]` | GUT suite, or one test file |
| `gk run [scene]` | Open the game or a scene in a live window, for a human. Returns at once |
| `gk capture <scene> [--seconds 3] [-- args]` | Record a scene: `stills/`, `sheet.png`, `clip.mp4`, `audio.wav` under `.gk/captures/` |
| `gk editor` | Open the Godot editor on this checkout, for a human |
| `gk blender inspect -- <file>` | Triangle count, size, materials, rig and clips of a model file |

## Rules for running Godot

- **Never start Godot directly from a shell tool.** Its output floods the terminal. `gk` sends output to `.gk/logs/<name>.log` and prints a verdict.
- **Judge by what `gk` prints, which comes from the log.** Godot's exit code is unreliable in headless runs.
- A script that fails to parse can stall a headless run until the timeout. If a command hangs, read the log.
- Headless renders nothing. Captures run windowed; a window will flash up, which is expected.
- Read the stills with the Read tool. `sheet.png` shows the whole capture in one image.
- Live interaction with the editor or a running game (pressing inputs, inspecting live nodes) is the optional `godot-editor` skill. Never assume it is available.
- New trap found: one line in `docs/godot.md`.

## Code conventions

- Typed GDScript everywhere. An untyped declaration is an error in this project (`var x: int`, `func f() -> void`).
- A component owns one concern and talks to others through signals. No reaching into siblings.
- State machines: `enum State`, one `_transition(to)` function, enter and exit handlers.
- Tunables live in `Resource` scripts saved as `.tres`, not in constants buried in scene scripts. That is what lets the demo tweak panel save them.
- Terms in code match `design/ubiquitous-language.md`.
- Tests: GUT, `game/test/unit/test_<thing>.gd`, through public interfaces (`/tdd`).

## Scene conventions

- Small scenes, composed. One scene per thing a person might edit alone.
- One ticket edits a given `.tscn` at a time; list scenes under Touches in the ticket. Text merges of scene files are fragile.
- Open the editor with `gk editor`, and run `gk setup` once per clone: it installs the git filter that keeps per-person editor state out of `project.godot`.
- `project.godot` changes (autoloads, input map, layers) are announced in the ticket and kept to one small commit.
- Input actions are bound to letters, digits, F-keys, arrows, space, enter and mouse. No punctuation keys.
- Runtime assets go in `game/assets/<kind>/`, with source and licence noted in `game/assets/CREDITS.md`. Files over 15 MB are blocked by the pre-commit hook.

## Tiers in the engine

`docs/tiers.md` defines T0-T3. In practice: T0 uses primitive meshes and flat `StandardMaterial3D` colours, no particles, no audio beyond a placeholder blip. Reaching for a shader or a particle system on a T0 or T1 ticket means stop and reread the ticket.
