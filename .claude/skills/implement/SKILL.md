---
name: implement
description: "Build one ticket to its tier and stop - tier contract, reference check, TDD, review, review gate, devlog snapshots. Use when you start work on a ticket. Usage: /implement <issue number> [--no-devlog]"
argument-hint: "<issue number> [--no-devlog]"
---

`gk` = `uv run tools/gk.py`. One ticket per context window.

## Steps

1. `gh issue view <n> --comments`. Read the parent spec (Implementation and Testing decisions), the GDD section in `design/sections/` and `design/ubiquitous-language.md`.
   - An open issue blocks it: say so and stop.
   - Not claimed: run `/claim <n>`. Work in that worktree.
2. Read `docs/tiers.md`. State in two lines what the tier label means for this work and what you leave rough. Do not build above or below the tier. Only `feel-critical` lifts the ceiling, and only for feel.
3. Ticket is `area:vfx|audio|art|animation|ui|level` and above T0: it must name an accepted reference id (`gk ref list <section>`).
   - None accepted: stop. Route to `/reference`.
   - Else read the reference files and the matching `design/style/*.md`. Pick the pipeline in the Derive step of `/reference`.
4. `hitl`: show the judgeable moment to the human early, in a demo scene with variants (`/demo`). `afk`: a missing decision is a finding to report. Do not invent it.
5. Visual ticket, no `--no-devlog`: log a **before** snapshot (`/devlog`). Other tickets: no snapshots unless asked.
6. Build. Logic: `/tdd` at the spec's seams, one red-green slice per acceptance criterion. Look and feel: a demo scene, not test code. Run `gk check` and the touched test file often. Log a **during** snapshot at the first visible result.
7. `gk import` if you added a `class_name`, `.tres` or `.tscn`. Then `gk check` and `gk test`.
8. `/review diff #<n>`. Fix the findings.

## Gate

Visual and audio tickets: `/review-gate <n>` must PASS before you tell a human it is ready. Your own reading of captures does not count. Above T0: tell the user to start the `/goal` loop from `review-gate` (auto mode for unattended work).

## Output

Log the **after** snapshot. Report: what you built, the tier, evidence paths, known flaws, `gk run demo/<scene>.tscn`. Stop. The human lands it with `/done`. You may run `/done` only on an issue a human labelled `afk`.
