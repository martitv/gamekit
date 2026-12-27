# gamekit

A template for making a Godot 4.8 3D game with friends, each driving their own Claude Code session.

It gives you a design document you can see and hear, a way to get from "I'll know it when I see it" to an agreed reference, tickets that say how polished something should be, an independent check before work is shown to a human, and a board that keeps parallel work from colliding.

## Start a game

1. Install [Claude Code](https://claude.com/claude-code). Copy `.claude/skills/gamekit/` from this repo to `~/.claude/skills/gamekit/` (once per machine).
2. Make an empty folder for the game, open Claude Code in it and run `/gamekit`.
3. Restart Claude Code when it says so, then run `/kickoff`.

`/gamekit` pulls the template into the folder, checks your machine (git, GitHub CLI, uv, Godot 4.8, optional Blender, ffmpeg, keys) and offers to install or configure whatever is missing. Then it names the game, creates the private GitHub repo, sets up labels and CI, and invites your friends. `/kickoff` is the design phase: idea, pillars, sections, style, references, first tickets.

## Join a game

1. Install [Claude Code](https://claude.com/claude-code) and git, and clone the game's repo.
2. Open Claude Code in it and run `/gamekit`.

It checks your machine the same way, offers to fix what is missing, pulls the shared media, opens the GDD and shows you the board. Run it again whenever something on your machine seems off.

## Day to day

| You want to | Run |
| --- | --- |
| See what needs you, what happened and what we are aiming for | `uv run tools/gk.py gdd open` |
| See what to work on and who is on what | `/board` |
| Design a feature | `/grill` |
| Find the look or sound of something | `/reference <section> <thing>` |
| Show Claude what you mean on an image | `uv run tools/gk.py markup <image>`: circle it in Krita, save, close |
| Turn a design into work | `/to-spec`, then `/to-tickets` |
| Pick up a ticket | `/claim <n>`, then `/implement <n>` |
| Judge something live, compare variants, tune values | `/demo` |
| Build and self-review until a fresh reviewer passes it | `/goal` with the template in `/review-gate` |
| Land it | `/done` |
| Write down a quick task | `/task "..."` |

`docs/workflow.md` explains the whole path, `docs/tiers.md` the T0-T3 fidelity tiers.

## What is in the box

- **`design/`**: GDD, sections, style guides, reference ledgers, devlog. `gk gdd open` shows it as a page: Now (what needs you), Feed, Aim, Things, Systems, Rules. `design/page/skin.css` dresses it in the look of the game.
- **`game/`**: Godot project with GUT, a demo scaffold (fly camera, variants, sliders that save) and an example.
- **`tools/gk.py`**: one cross-platform command for Godot runs, tests, type checks, captures, media sync, worktrees, labels and headless Blender.
- **`.claude/skills/`**: the workflows. Design and engineering (grill, wayfinder, to-spec, to-tickets, implement, tdd, review, diagnosing-bugs, architecture, handoff), collaboration (board, task, claim, done), GDD (kickoff, gdd, reference, style-guide, devlog), judging (demo, prototype, review-gate) and asset pipelines (image references, character sheets, fal.ai, Higgsfield, Tripo, materials, motion references, Blender animation, animation integration, VFX, audio, UI, levels, video inspection).

## Godot editor MCP (optional)

If you own the [GDAI MCP](https://gdaimcp.com) plugin, `uv run tools/gk.py gdai install <zip>` sets it up for you only: the plugin, its config and `.mcp.json` stay out of git, so teammates without it are unaffected. Open the editor with `uv run tools/gk.py editor`. It lets Claude play the game, press inputs and inspect the live scene. Nothing in the kit requires it.

## Blender MCP (optional)

`uv run tools/gk.py blender-mcp install` installs and enables the [Blender MCP](https://github.com/ahujasid/blender-mcp) addon (GPL-3.0) in your Blender and adds the server to your local `.mcp.json`. Open Blender (the server starts by itself; N panel, "MCP for Blender" tab), then restart Claude Code. Claude can then see and edit the open Blender scene.

## GDD media

Concept art, clips, sound candidates and snapshots are not stored in git. They live in `design/media/` on your machine and are shared through `MEDIA_REMOTE`: a folder that syncs by itself (for example a Google Drive for desktop folder) or an rclone remote. `design/media.jsonl` in git records what exists.

## Credits

Engineering skills adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT). Asset and review skills adapted from [Mr. Mak Workspace](https://github.com/witnesstodark/mr-mak-workspace) (MIT). Tests use [GUT](https://github.com/bitwes/Gut) (MIT). Licence texts are in `licenses/`.
