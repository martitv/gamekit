# gamekit

A Godot 4.8 3D game built by several people, each with their own Claude Code session. `gk` means `uv run tools/gk.py` (cross-platform; never call Godot directly).

## Layout

- `design/`: the GDD. Source of truth for what the game is. `gk gdd open` shows it. `gk gdd now` prints what waits for a person, is being built and comes next.
- `game/`: the Godot project (`res://`). Demo scenes in `game/demo/`, tests in `game/test/`.
- `docs/`: `workflow.md`, `tiers.md`, `asset-conventions.md`, `godot.md` (traps), `decisions.md`.
- `tools/`: `gk.py` and helpers. `.gk/` is local scratch (logs, captures, jobs).

## Rules that are easy to break

1. **GDD first.** Design decisions go into `design/` when they are made. Specs and tickets follow the GDD. Use the terms in `design/ubiquitous-language.md`.
2. **Build to the ticket's tier and stop.** `docs/tiers.md`. Polishing past the tier is a defect unless the issue is `feel-critical`. Rough is correct at T0 and T1.
3. **No visual or audio work above T0 without an accepted reference and a `## Look checklist`.** Route to `/reference`. Claude makes the images; the person picks or marks them (`gk markup <image>`).
4. **Do not present work you have not looked at.** Capture it from the real game (`gk capture`) and read the images. Visual and audio work goes through `/review-gate` before a human is told it is ready. Above T0, run it as a `/goal` loop (template in the skill).
5. **Show the human everything in the GDD page.** Images, audio and video for review go into the reference ledger or devlog and are shown with `gk gdd open`, not in an image viewer or media player. Reference clips are cut into short local files so they play in the page. Every reference belongs to a compendium entry (`gk ref add ... --entity <slug>`, or `gk ref tag`): one page per thing in the game (hero, rat, Gamemaster, music) in `design/compendium/<slug>.md`. Make the entry if it does not exist.
6. **Finished is not approved.** Report ready with evidence and known flaws, then stop. Humans judge live (`gk run <scene>`), and land work with `/done`.
7. **Generated, agent-verified, selected and accepted are four different facts.** Say which one you mean.
8. **Tasks are GitHub issues.** Work on a claimed issue in its own worktree (`/claim`). Narrative goes in issue comments; verdicts that will matter again go in `design/style/` or `docs/`.
9. **GDD media never goes in git.** `design/media/` is shared with `gk media push|pull`. Runtime assets in `game/assets/` do go in git, with a `CREDITS.md` line.
10. **Paid generation uses the person's own keys**, small batches, cost stated first, job ids saved, no resubmitting slow jobs.
11. **Key binds use letters, digits, F-keys, arrows, space, enter and mouse.** Punctuation keys differ between keyboard layouts.

## Checks

`gk check` (types), `gk test` (GUT), `gk import` after adding a `class_name`, scene, resource or asset. Judge Godot runs by what `gk` prints, not by exit codes. Details in the `godot` skill. The live editor and running game are reachable only if the person has the optional MCP plugin (`godot-editor` skill). Blender is reachable only with the optional Blender MCP (`gk blender-mcp install`).

## Flow

`/kickoff` → `/grill` → `/reference` → `/to-spec` → `/to-tickets` → `/board` → `/claim` → `/implement` → human verdict → `/done`. See `docs/workflow.md`.
