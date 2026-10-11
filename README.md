# gamekit

A template for making a Godot 4.7 3D game with friends, each driving their own Claude Code session.

It gives you a design document you can see and hear, a way to get from "I'll know it when I see it" to an agreed reference, tickets that say how polished something should be, an independent check before work is shown to a human, and a board that keeps parallel work from colliding.

## Start a game

1. Install once: [Godot 4.7](https://godotengine.org/download), [uv](https://docs.astral.sh/uv/), [GitHub CLI](https://cli.github.com/) (`gh auth login`), [Claude Code](https://claude.com/claude-code). Optional: Blender, ffmpeg, rclone.
2. Install the starter skill once: copy `bootstrap/gamekit/` from this repo to `~/.claude/skills/gamekit/`.
3. Make an empty folder for the game, open Claude Code in it and run `/gamekit`.

That pulls the template into the folder and runs kickoff, which names the game, creates the private GitHub repo, sets up your machine, creates the labels, invites your friends and then starts on the design with you.

Already inside a copy of the template (for example from GitHub's **Use this template**)? Run `/kickoff` directly.

## Join a game

Install the tools from step 1, clone the game's repo, then in it:

```
uv run tools/gk.py setup
```

Put the path to your Godot executable in `.env` as `GODOT=` if setup did not find it, add any API keys you have, and set `MEDIA_REMOTE` to what your team agreed on. Then:

```
uv run tools/gk.py media pull
uv run tools/gk.py gdd open
```

and ask Claude for `/board`.

## Day to day

| You want to | Run |
| --- | --- |
| See the design, references and progress | `uv run tools/gk.py gdd open` |
| See what to work on and who is on what | `/board` |
| Design a feature | `/grill-with-gdd` |
| Find the look or sound of something | `/reference <section> <thing>` |
| Turn a design into work | `/to-spec`, then `/to-tickets` |
| Pick up a ticket | `/claim <n>`, then `/implement <n>` |
| Judge something live, compare variants, tune values | `/demo` |
| Land it | `/done` |
| Write down a quick task | `/task "..."` |

`docs/workflow.md` explains the whole path, `docs/tiers.md` the T0-T3 fidelity tiers.

## What is in the box

- **`design/`**: GDD, sections, style guides, reference ledgers, devlog. Rendered by `gk gdd open` with galleries, progress, milestones and credits.
- **`game/`**: Godot project with GUT, a demo scaffold (fly camera, variants, sliders that save) and an example.
- **`tools/gk.py`**: one cross-platform command for Godot runs, tests, type checks, captures, media sync, worktrees, labels and headless Blender.
- **`.claude/skills/`**: the workflows. Design and engineering (grilling, wayfinder, to-spec, to-tickets, implement, tdd, review, diagnosing-bugs, improve-codebase-architecture, handoff), collaboration (board, task, claim, done), GDD (kickoff, gdd, reference, style-guide, devlog), judging (demo, prototype, review-gate, gameplay-visual-review) and asset pipelines (routing, image references, character sheets, fal.ai, Higgsfield, Tripo, materials, motion references, Blender animation, animation integration, VFX, audio, UI, levels, video inspection).

## Godot editor MCP (optional)

If you own the [GDAI MCP](https://gdaimcp.com) plugin, `uv run tools/gk.py gdai install <zip>` sets it up for you only: the plugin, its config and `.mcp.json` stay out of git, so teammates without it are unaffected. Open the editor with `uv run tools/gk.py editor`. It lets Claude play the game, press inputs and inspect the live scene. Nothing in the kit requires it.

## GDD media

Concept art, clips, sound candidates and snapshots are not stored in git. They live in `design/media/` on your machine and are shared through `MEDIA_REMOTE`: a folder that syncs by itself (for example a Google Drive for desktop folder) or an rclone remote. `design/media.jsonl` in git records what exists.

## Credits

Engineering skills adapted from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT). Asset and review skills adapted from [Mr. Mak Workspace](https://github.com/witnesstodark/mr-mak-workspace) (MIT). Tests use [GUT](https://github.com/bitwes/Gut) (MIT). Licence texts are in `licenses/`.
