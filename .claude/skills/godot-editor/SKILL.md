---
name: godot-editor
description: Use the optional Godot MCP plugin (GDAI MCP) to see and drive the live editor and running game - play a scene, press inputs, take screenshots, inspect the live scene tree and node properties, read editor errors. Use when a check needs real input or live state that a scripted capture cannot give, and only if the gdai-mcp tools are connected.
---

Optional and per person. The plugin is commercial, each person needs their own licence, and its licence forbids redistribution, so it is never committed: `game/addons/gdai-mcp-plugin-godot/`, `game/override.cfg` and `.mcp.json` are gitignored, and a git filter keeps its autoload line out of `game/project.godot`. No skill or ticket may depend on it. `gk` means `uv run tools/gk.py`.

## Is it connected?

`gk doctor` shows "Godot MCP (gdai)". The tools appear as `mcp__gdai-mcp__*`. Not installed, or the editor is not open: use the `gk` route below and do not ask the person to buy anything.

Setup, once per person: `gk gdai install <path to plugin zip>`, open the editor with `gk editor`, restart Claude Code. The plugin's ports are set per project (shown by `gk doctor`), so this game's editor can be open next to another project's.

## Which tool for what

| Need | Use |
| --- | --- |
| Type check, tests | `gk check`, `gk test`. Always; they are what CI runs |
| Evidence for the review gate, devlog, OFF/ON comparison | `gk capture`. Deterministic, fixed frame step, same result on every machine |
| Does it respond correctly to actual input? Play it for a bit | MCP: `play_scene`, `simulate_input`, `get_running_scene_screenshot` |
| What is the live state right now (node tree, a property value at runtime) | MCP: `get_scene_tree`, `get_node_properties`, `search_nodes` on the running scene |
| Errors the editor shows after a change | MCP: `get_godot_errors`; without it, `gk check` and the logs in `.gk/logs/` |
| What does the editor viewport look like | MCP: `get_editor_screenshot` |
| Create or edit scenes, nodes, scripts | Edit the files. Text edits are reviewable and work in a worktree; use MCP scene tools only when hand-writing the `.tscn` would be error-prone, and read the saved file afterwards |

## Rules

- The editor is the person's workspace. Look before taking control: `get_scene_tree` and `get_open_scripts` first, do not close or replace what they have open, and stop a scene you started (`stop_running_scene`).
- The editor has one project open: the main checkout. Work in a task worktree is not what the editor shows. For worktree work, use `gk` there, or ask before pointing the editor at it.
- A scene the editor is showing can be overwritten by the editor's own save. After editing a `.tscn` on disk, expect a reload prompt on the person's side; after an MCP scene edit, re-read the file before editing it as text.
- A live screenshot is a look, not evidence: timing varies with machine load. What goes to `/review-gate` comes from `gk capture`.
- `simulate_input` drives the running game, not the editor. Use it to check a mechanic end to end, then encode what you learned as a GUT test or a self-driving demo scene so the next session does not need the plugin to see it.
