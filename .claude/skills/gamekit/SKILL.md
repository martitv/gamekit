---
name: gamekit
description: "Get a person and their machine ready to work on a gamekit game - start a new game in an empty folder, or onboard someone who just cloned an existing game. Checks every tool, path, key and setting, and offers to fix whatever is missing. Use when someone says set me up, init this folder with gamekit, is everything in place, or runs into a missing-tool error."
argument-hint: "[the game idea, when starting a new game]"
---

One entry point for "make this work on my machine". Check everything, report it as a short list, and offer to fix each gap. Never install software, create a repo or write keys without a yes. `gk` means `uv run tools/gk.py`.

**Say these two before anything else,** in a line each, because the way of working rests on them:

- **[herdr](https://herdr.dev)** (or something like it) opens a session for each ticket, says whether it works or waits, and closes it.
- **Messages between sessions** come from Claude Code itself (its `SendMessage` tool), for sessions on one computer. Do you have it? Look with ToolSearch.

With both: one session coordinates, others build side by side (`/coordinator`). Without: everything else works the same, one session and one ticket at a time (`/implement <n>`). Nobody has to install herdr to start.

## 1. Which situation is this?

| Folder | Mode |
| --- | --- |
| Empty, or only editor/OS droppings | **Start**: new game from the template (step 2, then 3 and 4) |
| Has `tools/gk.py`, and `git remote get-url origin` is a game's own repo | **Join**: this person cloned a game (step 3, then 5) |
| Has `tools/gk.py`, no git or no remote of its own | **Start**, template already here (step 3, then 4) |
| Has `tools/gk.py` from an older gamekit, and the person wants the new one | **Update**: README of gamekit, "Update an older game" |
| Anything else | Stop and ask whether this is really the game's folder. Never overwrite existing files |

## 2. Start: pull the template

Needs `git` and `gh`; if either is missing do step 3 first. Then:

```
gh repo clone martitv/gamekit .gamekit-tmp -- --depth 1
```

Move everything from `.gamekit-tmp/` into the folder **except its `.git` and `kit-dev/`** (notes from building the kit), delete `.gamekit-tmp/`. The game starts with no history and no link to the template. Clone refused: the person has no access to the template repo; say so and stop.

## 3. Check the machine

Check in this order, because later checks need earlier tools. Collect all results, then show one list: ok, missing (required), missing (optional), each with what it is for.

1. **Required tools**, checked directly: `git --version`, `gh --version` and `gh auth status`, `uv --version`.
2. **Everything else**: `gk setup` (creates `.env`, installs the git hooks and filter, runs the first import when Godot is known), then `gk doctor`. Its table covers Godot 4.8, the test addon, hooks, Blender, ffmpeg, the media remote, rclone, herdr, API keys and the optional editor plugin.
3. **Prove it runs**: `gk check` and `gk test`. Both must pass before this skill calls the machine ready.

Then offer to fix, one yes per group:

- **Missing tools.** Propose the install command for their OS and run it on a yes. Confirm the package id first (`winget search <name>` / `brew info <name>`), since ids change.

  | Tool | Windows (winget) | macOS (Homebrew) |
  | --- | --- | --- |
  | git | `Git.Git` | `git` |
  | GitHub CLI | `GitHub.cli` | `gh` |
  | uv | `astral-sh.uv` | `uv` |
  | Godot 4.8 | `GodotEngine.GodotEngine` | `--cask godot` |
  | Blender (optional) | `BlenderFoundation.Blender` | `--cask blender` |
  | ffmpeg (optional) | `Gyan.FFmpeg` | `ffmpeg` |
  | rclone (optional) | `Rclone.Rclone` | `rclone` |
  | Krita (optional, `gk markup`) | `KDE.Krita` | `--cask krita` |
  | herdr (optional, `/coordinator`) | see https://herdr.dev | see https://herdr.dev |

  A freshly installed tool is often not on PATH until a new terminal is opened; say so rather than reporting it missing again. `gh auth login` is interactive: ask the person to run it themselves (`! gh auth login`).
- **Godot not found or wrong version.** Look for it (`where godot` / `which godot`, Downloads, Desktop, Program Files, `/Applications`). Found: write `GODOT=<path>` into `.env`. Not found: offer the install above, or ask for the path. The project needs 4.8; a different minor version is a required-item failure, not a warning.
- **API keys** (`FAL_KEY`, `ELEVENLABS_API_KEY`). All optional; what they make costs the person's own money, and nothing is made with them before `design/direction.md` says it may. Say what each unlocks and ask whether they have one. Have them paste it into `.env` themselves; do not ask for a key in chat and never print one.
- **Editor plugin** (optional, own licence per person): if they have the GDAI MCP zip, `gk gdai install <zip>`. Do not suggest buying it.
- **Blender MCP** (optional, needs Blender): `gk blender-mcp install`. Then the person opens Blender (N panel, "MCP for Blender" tab, Start MCP Server if it does not start) and restarts Claude Code.

Optional items they decline are fine. Say what will not work without each and move on.

## 4. Start: make it this game's repo

**Ask, in one message:** working title (it can change), GitHub repo name (default: folder name) and owner (default: their account), and friends' GitHub logins if they want to invite now. Private unless they say otherwise.

1. `git init -b main` if there is no repo.
2. Title in `design/GDD.md` (`title:`) and `game/project.godot` (`config/name`). Replace `README.md` with the game's name, one line about it, and gamekit's sections "What you need", "Join a game", "Day to day" and "Credits". Delete `kit-dev/` if it came along.
3. `gk import`, `gk check`, `gk test` again after the rename.
4. `git add -A`, commit "Start <title> from gamekit", `gh repo create <owner>/<name> --private --source . --push`, then `gk labels`. Watch the first CI run go green (`gh run watch`).
5. Invite friends: `gh api repos/{owner}/{repo}/collaborators/<login> -X PUT` each. Tell them: clone the repo, open Claude Code in it, run `/gamekit`.
6. Shared media: with friends, agree on a location and set `MEDIA_REMOTE` in `.env` (see `.env.example`); everyone sets the same. Solo: skip, media stays local.

Finish: "Restart Claude Code in this folder so the project's skills load, then run `/kickoff` to start designing the game."

## 5. Join: get current

1. `MEDIA_REMOTE`: ask what the team uses if `.env` has none, then `gk media pull`.
2. `gk gdd open` so they see the game's design, references and progress.
3. `gk gdd now` shows what is free to pick up.

Finish with what they will use most: `/coordinator` (talk, and let others build) or `/implement <n>` (build one ticket yourself), `uv run tools/gk.py playtest`, `uv run tools/gk.py gdd open`, and that `/gamekit` can be run again any time something on the machine seems off.

## Running it again

Any later run is just step 3 plus, for a joiner, step 5.1: re-check, report, offer fixes. Use it after a tool update, on a new machine, or when a command fails with something missing.
