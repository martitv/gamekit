---
name: review
description: "Read-only review of GDScript for bugs, smells, structure, extensibility and Godot 4 API use, optionally against an issue's acceptance criteria. Use on a file, a diff, a category or the whole codebase before a commit or PR."
argument-hint: "[res://path/to/Script.gd | diff [<ref>] | #<issue> | refactoring | structure | optimization | patterns | bestpractices | smells | extensibility]"
---

Read-only. Do not edit files. Scope: `.gd` in `game/`, not `addons/`.

| Input | Scope |
| --- | --- |
| empty or `all` | All scripts, all categories |
| path ending in `.gd` | One file, all categories |
| `diff [<ref>]` | `.gd` changed since `<ref>` (`git diff <ref>...HEAD` + working tree). No ref: uncommitted changes vs `HEAD`. Tree clean: ask for a ref |
| `#<issue>` | Diff mode plus the Spec axis: the diff against the issue's acceptance criteria |
| category | All scripts, that category only |

Inputs combine: `diff HEAD~3 #42 smells`. Categories: `refactoring` (highest priority), `structure`, `optimization`, `patterns`, `bestpractices`, `smells`, `extensibility`.

## Steps

1. List the files. Diff mode: fix the list first (`git diff <ref>...HEAD --name-only` and `git status`). Confirm the diff is not empty.
2. Read each script, its matching `.tscn`, and `game/project.godot` (autoloads, settings, input map).
3. `#<issue>`: `gh issue view <n>`. Get the acceptance criteria.
4. API use in doubt: check the Godot 4.8 docs, not memory. Known traps: `docs/godot.md`.
5. Analyze. Repo checks in addition to the categories:
   - `docs/decisions.md` and `docs/godot.md` override general advice. Skip what `gk check` enforces.
   - Typed variables and typed signals everywhere.
   - Physics movement in `_physics_process`.
   - Extensibility: for each GDD content axis the code touches (enemy types, weapons, levels), list what one more type needs. Each edited file past a new data resource and one registration point is a finding. Per-type `match`/`if` cascades and per-type tuning in systems belong in data.
   - The GDD decides against speculative generality. Build an open seam only where an `In Design`/`Approved` section promises more of that axis. Flag structures a promised feature must rewrite.

## Output

The report in [REPORT.md](REPORT.md).
