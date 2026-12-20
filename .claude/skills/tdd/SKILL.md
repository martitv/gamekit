---
name: tdd
description: Red→green loop with GUT for GDScript behaviour - where tests go, the loop rules, and this repo's GUT conventions. Use when adding behaviour to a GDScript file, implementing an acceptance criterion, or writing a regression test.
---

`/implement` drives the loop. GUT assertion and lifecycle API: [REFERENCE.md](REFERENCE.md).

## Where tests go

Test at the seams the spec's Testing Decisions name: public methods, signals, observable node state. None named: propose the seam and get a yes first. Behaviour reachable only through internals is a design finding: flag it (`/architecture`), do not write an implementation-coupled test.

Test names and vocabulary match `design/ubiquitous-language.md`. Expected values come from an independent source (literal, worked example, GDD), not recomputed like the code.

## Loop rules

- One test, see it fail, minimal code to pass, repeat. No batch of tests up front.
- A test that passes at once is a regression test: say so.
- Never change a test to reach green. A wrong test is a new red.
- Refactoring happens in `/review`, not in the loop.

## Repo conventions

- Files: `game/test/unit/test_<script_snake_case>.gd` (or `test/integration/`), `extends GutTest`, functions `test_<behaviour>`.
- Explicit types (`var x: int`) and assertion messages everywhere.
- Append to existing test files; never overwrite.
- Scene target: load its `.tscn` and `add_child_autofree`. Pure script: `autofree(MyClass.new())`. Autofree every `Node` a test creates, or it shows as an orphan.
- Config: `game/.gutconfig.json` (scans `test/unit` and `test/integration`, prefix `test_`).
- Run from the repo root: `uv run tools/gk.py test` or `uv run tools/gk.py test test/unit/test_<name>.gd`. Log in `.gk/logs/test.log`. Judge by what `gk` prints, never by Godot's exit code.

## Gotchas

- After adding a `class_name` script, `.tres` or `.tscn`, run `uv run tools/gk.py import` first, or new classes fail to parse.
- GUT fails a test on any engine error during it, also from unrelated setup.
