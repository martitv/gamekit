---
name: godot
description: "Run, test, check and capture the Godot project, and this repo's code, scene and test conventions. Use before you run Godot, write GDScript or tests, edit scenes, or hunt a bug."
---

Godot 4.8 project in `game/` (`res://`). Everything runs through `gk` = `uv run tools/gk.py`, never Godot directly: `gk` writes `.gk/logs/<name>.log` and prints the verdict. Godot's exit code means nothing.

| Command | Use |
| --- | --- |
| `gk doctor`, `gk setup` | What is installed; once per clone |
| `gk import` | Fresh checkout; after a new `class_name`, `.tres`, `.tscn` or asset |
| `gk check` | Parse and type check all scripts |
| `gk test` | Everything, with types and tool tests; counts for the merge when all is committed. While you work: one file, `gk test test/unit/test_<name>.gd`; fails now and then: `--times 20` |
| `gk land` | Merges this branch's pull request when `gk test` and CI are green. `gk minutes`: CI minutes used |
| `gk run [scene]` | A window for yourself: silent, no comment keys, returns at once |
| `gk playtest [scene] [-- args]` | The only way the director plays: sound, F11 and F12. Opened for them by a session: in the background, it lasts until they stop. Give it to them written out, `uv run tools/gk.py playtest demo/x.tscn`: `gk` is no command on their machine |
| `gk capture <scene> [--seconds 3] [-- args]` | `stills/`, `sheet.png`, `clip.mp4`, `audio.wav` in `.gk/captures/`. A window shows: headless renders nothing |
| `gk release <version>` | Windows build as a checked zip in `.gk/release/`, some minutes. Stops at anything private in it. Starts it from the zip in a window and plays it with `tools/release/walk.gd`, which each game writes for its own first level. Puts nothing online. Refuses while something in it is still a plain shape (`rough` in `kit.json` says where to look), unless `--rough-ok "<why>"`; `gk release --rough` only prints that list |
| `gk editor` | Godot editor on this checkout, for a person |
| `gk blender inspect -- <file>` | Triangles, size, materials, rig, clips of a model |

- Before you write GDScript, scenes or tests: [CONVENTIONS.md](CONVENTIONS.md). Before you trust an odd result: `docs/godot.md`, and add the trap when you find a new one.
- A command hangs: read the log. A script that does not parse can stall a headless run until the timeout.
- A bug: get it red first, with a test or with `gk capture <scene> -- <args that set the state>`, and keep the test. Seed the random numbers.
- `mcp__gdai-mcp__*` tools exist only for a person with the plugin. They drive the editor and running game of the **main checkout**, which is that person's workspace: look what is open, stop what you started. Real input and live state only; evidence comes from `gk capture`.
