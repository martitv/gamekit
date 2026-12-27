# Workflow

How an idea becomes something in the game, and how several people work on it at once without stepping on each other. `gk` means `uv run tools/gk.py`.

## The path

```
idea
  /kickoff            new game: vision, pillars, sections, style direction
  /grill              one feature: decisions land in design/sections/ and the glossary
  /reference          what it looks, moves and sounds like: accepted references in the GDD
  /to-spec            spec issue (label: spec), with seams and target tier
  /to-tickets         vertical slices (label: ticket), one tier each, with blocking edges
  /board              what is free, what is in flight
  /claim <n>          branch + worktree + assignee
  /implement <n>      build to the tier; /tdd, /demo, /review, /review-gate, /devlog
  human looks at it live (gk run ...)
  /done               PR, CI green, squash merge, issue closed, GDD updated
```

Too big to hold in one session: `/wayfinder` charts it as a map of decision tickets first.
A question talking cannot settle: `/prototype`.
A look nobody can put in words: `/reference` makes the images, the person picks or marks them (`gk markup <image>`). Paintover of a greybox capture and top-down plans are in `/reference`.
A verdict that comes up a second time: `/style-guide`.

## Where things live

| Kind of thing | Home |
| --- | --- |
| What the game is, and why | `design/` (the GDD) |
| A thing to do and then finish | A GitHub issue |
| What was tried and rejected on a task | That issue's comments |
| A look verdict for one thing | `## Look checklist` in its GDD section |
| The same verdict a second time | `design/style/*.md`, Patterns |
| An engine or tooling trap | `docs/godot.md` |
| An architecture decision not to revisit | `docs/decisions.md` |

Nothing important lives only in a conversation, and tasks never live in markdown lists.

## Labels

- **Priority**: `P0`-`P3`, exactly one.
- **Tier**: `T0`-`T3`, exactly one on every ticket (`docs/tiers.md`).
- **Area**: `area:gameplay|vfx|audio|art|animation|ui|level|tooling|design`, one or more. This is how overlapping work is spotted, so be honest.
- **Type**: `spec`, `ticket`, `map`, `bug`.
- **State**: `in-progress` (claimed), `blocked` (say why in a comment), `needs-playtest` (built and review-gated, waiting on a human; a comment has the `gk run <scene>` line).
- **Mode**: `hitl` (a human verdict is part of done) or `afk` (objectively verifiable; a session may land it unattended). Only a human applies `afk`.
- `feel-critical`: may exceed its tier in feel.

`gk labels` creates the set.

## Working in parallel

- One issue, one branch (`task/<n>-<slug>`), one worktree, one person. `/claim` sets all of it up and assigns the issue, so the board shows who is on what.
- Before claiming, `/claim` checks other in-progress issues for a shared `area:` label or overlapping Touches and asks. Overlap is allowed when the surface is partitioned first: who owns which scenes and files.
- Scene files and `project.godot` merge badly. One ticket edits a given scene at a time; `project.godot` changes are small, separate commits announced in the ticket.
- Pull often: `git pull` in the main checkout and `git merge origin/main` in a long-lived task branch, then `gk media pull`.
- Landing is self-service: `/done` opens a PR, waits for CI, squash-merges. Nobody is required to review. If you break `main`, you fix it first.

## Working together in one session

For grilling, kickoff and reference picking, one person drives a single Claude Code session on a shared screen and everyone answers. The session writes decisions to the GDD as they are made; afterwards everyone pulls. Parallel building then happens in each person's own session and worktree.

## Humans and agents

- A session finishing work is not approval. It reports ready and stops.
- Visual and audio work passes `/review-gate` before a human is asked to look. Above T0, run it as a `/goal` loop (template in the skill): build, fresh reviewer checks the look checklist, verdict, max 3 rounds.
- Humans judge in a live window (`gk run`), with variants and sliders, not from screenshots.
- `/done` is typed by a human, except on issues a human labelled `afk`.
