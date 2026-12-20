---
name: implement
description: Implement one ticket end to end, to its declared fidelity tier and no further - tier contract, reference check, TDD, review gate, optional process snapshots. Use when picking up a ticket. Usage: /implement <issue number> [--no-devlog]
argument-hint: <issue number> [--no-devlog]
---

Work one ticket to "ready for a human". One ticket per context window. `gk` below means `uv run tools/gk.py`.

1. **Read the ticket.** `gh issue view <n> --comments`. Follow its Parent to the spec (Implementation and Testing Decisions), read its GDD section in `design/sections/` and `design/ubiquitous-language.md`. If an open issue blocks it, say so and stop. If it is not claimed, run `/claim <n>` first and work in that worktree.

2. **State the tier contract.** Read `docs/tiers.md`. Say in two lines what the ticket's tier (`T0`-`T3` label) means for this work, and what you will deliberately leave ugly. Building past the tier is a defect, same as building under it. Only a `feel-critical` label lifts the ceiling, and only for the mechanic's feel.

3. **Visual or audio work needs a reference.** If the ticket is `area:vfx|audio|art|animation|ui|level` and above T0, it must name an accepted reference id (`gk ref list <section>`). None accepted: stop and route to `/reference`. Otherwise read the reference files and the matching `design/style/*.md`, then pick the pipeline from `/reference` step 6 (Derive).

4. **HITL?** With the `hitl` label, get the judgeable moment in front of the human early: a demo scene with variants (`/demo`). With `afk`, everything needed is in the ticket and spec; a missing decision is a finding to report, not something to invent.

5. **Before snapshot.** Visual tickets, unless `--no-devlog`: capture the current state and log it (`/devlog`). Non-visual tickets skip snapshots unless asked.

6. **Build.** Logic goes through `/tdd` at the spec's seams, one red-green slice per acceptance criterion. Look and feel go into a demo scene, never into throwaway test code. Run `gk check` and the touched test file as you go. Log a **during** snapshot at the first visible result.

7. **Verify.** `gk import` if you added a `class_name`, `.tres` or `.tscn`, then `gk check` and `gk test`. Run `/review diff #<n>` and fix what it finds.

8. **Review gate.** Visual and audio tickets go through `/review-gate <n>` and must pass before a human hears "ready". You judging your own captures does not count. Above T0, tell the user to start the loop with the `/goal` template in `review-gate` (auto mode for unattended work).

9. **After snapshot**, then report: what was built, the tier, evidence paths, known flaws, and the one command that opens it live (`gk run demo/<scene>.tscn`). Then stop. Landing is `/done`, run by the human. An issue the human labelled `afk` may be landed by you with `/done`.
