---
name: review
description: Analyze GDScript files for quality, best practices, code smells, extensibility, and Godot 4 documentation compliance. Use when reviewing a file, a diff, a category of issues, or the entire codebase before a commit or PR — or to check a slice against its issue's acceptance criteria.
argument-hint: [res://path/to/Script.gd | diff [<ref>] | #<issue> | refactoring | structure | optimization | patterns | bestpractices | smells | extensibility]
---

Read-only review of GDScript in `game/`. Do not edit files.

## Scope

| Input | Scope |
|-------|-------|
| *(empty)* or `all` | All `.gd` scripts, all categories |
| Path ending in `.gd` | One file, all categories |
| `diff [<ref>]` | `.gd` files changed since `<ref>` (`git diff <ref>...HEAD` + working tree). No ref: uncommitted changes vs `HEAD`; tree clean: ask for a ref. |
| `#<issue>` | Diff mode plus the **Spec axis**: the diff against the issue's acceptance criteria |
| Category keyword | All scripts, that category only |

Inputs combine: `diff HEAD~3 #42 smells`.

Categories: `refactoring` (highest priority), `structure`, `optimization`, `patterns`, `bestpractices`, `smells` (Fowler; judgement calls), `extensibility`.

## 1. Gather

1. List in-scope `.gd` files under `game/`, skip `addons/`. Diff mode: pin the file list first (`git diff <ref>...HEAD --name-only` plus `git status`); confirm the diff is not empty.
2. Read each script, its `.tscn` if one matches, and `game/project.godot` (autoloads, settings, input map).
3. `#<issue>`: `gh issue view <n>`, extract the acceptance criteria.
4. API usage in doubt: check the Godot 4.8 docs, not memory. Known traps: `docs/godot.md`.

## 2. Analyze

Repo-specific checks in addition to the usual categories:

- Conventions in `docs/decisions.md` and `docs/godot.md` override general advice. Skip what `gk check` already enforces.
- Typed variables and typed signals everywhere.
- Physics-affecting movement in `_physics_process`.
- **Extensibility:** for each content axis in the GDD (enemy types, weapons, levels...) the code touches, ask what one more type would need. Every file to edit besides a new data resource and one registration point is a finding. Type `match`/`if` cascades and per-type tuning inside systems belong in the data.
- **GDD is the arbiter** against speculative generality: build the open seam only where a GDD section (`In Design`/`Approved`) promises more of that axis. Flag structures a promised feature would force to be rewritten.

## 3. Report

```
# Code Review Report
**Scope:** <what was reviewed>
**Findings:** X critical, Y warnings, Z info

## CRITICAL
### [C1] <title>
**File:** `res://path/file.gd` lines XX-YY   **Category:** <category>
<1-5 line snippet>
**Issue:** ...   **Suggestion:** <concrete fix>

## WARNING   ([W1] ...)
## INFO      ([I1] ...)

## Spec (only with #<issue>)
- [ ] <criterion> - met / partial / missing (evidence: file:line)
- Scope creep: <behaviour the issue did not ask for, or "none">

## Summary
<overall health, top priorities>
```

- CRITICAL: bugs, broken contracts, data-corruption risk. WARNING: smells, pattern violations, refactors. INFO: minor style.
- Keep the Spec axis separate from code-quality findings; do not rerank across them.
- Omit empty sections. Number sequentially.
