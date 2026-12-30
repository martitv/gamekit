# gamekit

A Godot 4.8 3D game built by one or more people and several Claude Code sessions at once. `gk` means `uv run tools/gk.py` (cross-platform; never call Godot directly).

The director holds the vision and judges sound, game feel and fun. You decide, build, judge and land the rest: `design/direction.md`. Read it before you ask a person anything.

## Layout

- `design/`: the GDD. Source of truth for what the game is. `gk gdd open` shows it, `gk gdd now` prints what waits for a person, is being built and comes next.
- `game/`: the Godot project (`res://`). Demo scenes in `game/demo/`, tests in `game/test/`.
- `docs/`: `workflow.md`, `tiers.md`, `asset-conventions.md`, `godot.md` (traps), `decisions.md`.
- `kit.json`: what the tools need to know of this game, such as which level is the real one. `site/`: the public page, off until it is set up.
- `tools/`: `gk.py` and helpers. `.gk/` is local scratch (logs, captures, jobs).

## Rules that are easy to break

1. **GDD first.** Check anything new against `design/GDD.md`. Decisions go into `design/` when they are made. Use the terms in `design/ubiquitous-language.md`.
2. **Build to the ticket's tier and stop** (`docs/tiers.md`). Rough is correct at T0 and T1.
3. **No visual or audio work above T0 without an accepted reference and a `## Look checklist`** (`/reference`).
4. **Do not present work you have not looked at.** Capture it from the real game (`gk capture`) and read the images. **You cannot hear, nor tell whether a line sounds like a person:** such work says "nobody has listened to this" until a person has.
5. **Show the director everything in the GDD page**, not in an image viewer or media player: `gk ref add ... --entity <slug>`, then `gk gdd open`. Clips are cut to short local files. Each reference belongs to an entry in `design/compendium/`; make it if it does not exist.
6. **Land finished work yourself** with `/done`, do not wait for a yes. Sound, feel and fun land too and get the label `play`. Report known flaws.
7. **Generated, agent-verified, selected and accepted are four different facts**, and who said it is a fifth: `gk ref set` records AI, `--director` only the director's own words. Never overturn a director verdict yourself.
8. **Tasks are GitHub issues**, each built in its own worktree. What was tried goes in issue comments; a verdict that will matter again goes in `design/style/` or `docs/`.
9. **GDD media never goes in git.** `gk media push|pull` shares `design/media/`. What the game loads (`game/assets/`) does go in git, with a `CREDITS.md` line.
10. **Nothing that costs money without a yes.** "Paid generation" in `design/direction.md` says what is allowed. A missing key or program (fal.ai, herdr, Blender) never stops a ticket: say what it would have given and take the way without it.
11. **Keys are letters, digits, F-keys, arrows, space, enter and mouse.** Punctuation differs between keyboard layouts. One key does one thing, also in demos (`H` shows the keys everywhere).
12. **You may not be alone.** `gk who` (also printed when you start) shows the other sessions, their tickets and the files two of you change. The director mostly talks to the session named `coordinator`; what you send it and when: "Between sessions" in `docs/workflow.md`.

## Checks

`gk check` (types), `gk test` (GUT), `gk import` after adding a `class_name`, scene, resource or asset. Judge by what `gk` prints, not by exit codes. Godot windows obey `GODOT_SCREEN` in `.env` only when `gk` starts them.

## Flow

`/kickoff` once → `/coordinator` hands out → `/grill` (what the director decides) → `/reference` → `/tickets` → `/implement` with `/craft` and `/godot` → `/review-gate` → `/done`, and `/architecture` when the code needs it. All the director's feedback on the game comes in the game (`gk playtest`), is read when they stop (`/playtest`) and counted (`/retro`). Without herdr there is no coordinator: one session, one ticket at a time, the rest is the same.
