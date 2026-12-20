---
name: godot-editor
description: "Drive the live Godot editor and running game with the optional GDAI MCP plugin - play scenes, send input, screenshots, live scene tree, editor errors. Use when a check needs real input or live state and gdai-mcp tools are connected."
---

`gk` = `uv run tools/gk.py`. Optional, per person. No skill or ticket may depend on it.

## Is it connected?

- `gk doctor` shows "Godot MCP (gdai)" and the per-project ports. Tools are `mcp__gdai-mcp__*`.
- Not installed or editor not open: use `gk`. Do not ask the person to buy the plugin.
- Setup, once per person: `gk gdai install <path to plugin zip>`, `gk editor`, restart Claude Code.
- Never commit it. `game/addons/gdai-mcp-plugin-godot/`, `game/override.cfg` and `.mcp.json` are gitignored. A git filter keeps its autoload out of `game/project.godot`.

## Which tool

| Need | Use |
| --- | --- |
| Type check, tests | `gk check`, `gk test`. Always; CI runs them |
| Evidence for review gate, devlog, OFF/ON | `gk capture`. Deterministic, fixed frame step |
| Response to real input | MCP: `play_scene`, `simulate_input`, `get_running_scene_screenshot` |
| Live state (node tree, runtime property) | MCP: `get_scene_tree`, `get_node_properties`, `search_nodes` |
| Editor errors after a change | MCP: `get_godot_errors`. Without it: `gk check`, `.gk/logs/` |
| Editor viewport | MCP: `get_editor_screenshot` |
| Make or edit scenes, nodes, scripts | Edit the files. Use MCP scene tools only when a hand-written `.tscn` is error-prone. Read the saved file after |

## Rules

- The editor is the person's workspace. Run `get_scene_tree` and `get_open_scripts` before you take control. Do not close or replace what they have open. Stop scenes you start (`stop_running_scene`).
- The editor shows the main checkout, not a task worktree. In a worktree use `gk`, or ask before you point the editor at it.
- The editor can overwrite a `.tscn` it shows when it saves. After a disk edit, expect a reload prompt for the person. After an MCP scene edit, read the file again before a text edit.
- A live screenshot is not evidence: timing changes with machine load. `/review-gate` evidence comes from `gk capture`.
- `simulate_input` drives the running game, not the editor. After a check, write what you found as a GUT test or a self-driving demo scene.
