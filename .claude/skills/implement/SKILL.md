---
name: implement
description: "Claim one ticket and build it to its tier in its own worktree, then land it. Also for a demo scene with variants and sliders. Usage: /implement <issue number>"
argument-hint: "<issue number>"
---

`gk` = `uv run tools/gk.py`. One ticket per session.

## Claim

1. `gh issue view <n> --comments`, its spec, its GDD section. Blocked or labelled `director`: take another one. Acceptance or tier missing: write it yourself from the section and say so in the claim comment.
2. `gk who`. Somebody has it, or changes the same scenes: take another one, or agree with that session who goes first.
3. `gk worktree add <n> <slug>` unless you already sit in its folder. Work only there. An agent you spawn gets that path; `isolation: "worktree"` would give it a throwaway branch.
4. `gh issue edit <n> --add-assignee @me --add-label in-progress`, comment `Claimed. branch: task/<n>-<slug>`.

## Build

- `docs/tiers.md`: the tier is floor and ceiling. Only `feel-critical` goes past it, and only in feel.
- Visual or audio above T0: an accepted reference first (`/reference`), then the page of the craft (`/craft`) and `design/style/`.
- Logic: tests with it, conventions in the `godot` skill. Test at public methods, signals and state others can see. Expected values come from the GDD, not from the code.
- Look and feel: a demo scene, [demo.md](demo.md). A question of feel or fun: 2-3 variants, your best one as the default, and go on. The director answers after it landed (`play`).
- One more enemy, item or level should need a data file and one place to register it. A `match` on types in a system is a defect.
- `docs/decisions.md` and `docs/godot.md` beat general advice.
- What you tried and rejected goes in the issue while you work.
- Visual ticket: `gk snapshot <n> before|during|after <file> --note "<what changed or went wrong>" --section <slug>`, same scene and camera each time. The director follows the work in the Feed.

## Before it lands

`gk import` if you added a `class_name`, `.tres`, `.tscn` or asset. `gk check`, `gk test`. `/code-review` on the branch; fix what is real. Visual and audio: `/review-gate <n>`. Then `/done`. No coordinator runs: you hand yourself the next ticket only when the person asks for it.
