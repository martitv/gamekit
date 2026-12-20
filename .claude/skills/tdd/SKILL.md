---
name: tdd
description: "Red-green loop with GUT for GDScript behaviour - test location, loop rules, repo GUT conventions. Use when you add behaviour to a GDScript file, implement an acceptance criterion, or write a regression test."
---

`gk` = `uv run tools/gk.py`. `/implement` runs this loop. GUT docs and gotchas: [REFERENCE.md](REFERENCE.md).

## Where tests go

- Test at the seams in the spec's Testing decisions: public methods, signals, observable node state.
- No seam named: propose one and get a yes first.
- Behaviour reachable only through internals is a design finding. Flag it (`/architecture`). Do not write a test coupled to the implementation.
- Test names and terms match `design/ubiquitous-language.md`.
- Expected values come from an independent source: literal, worked example, GDD. Do not compute them the way the code does.

## Loop

1. Write one test. See it fail.
2. Write the minimum code to pass.
3. Repeat. Do not write a batch of tests first.

- A test that passes at once is a regression test. Say so.
- Never change a test to get green. A wrong test is a new red.
- Refactor in `/review`, not in the loop.

## Conventions

- Files: `game/test/unit/test_<script_snake_case>.gd` or `game/test/integration/`. `extends GutTest`. Functions `test_<behaviour>`.
- Explicit types (`var x: int`) and an assert message on each assert.
- Add to existing test files. Never overwrite them.
- Scene target: load its `.tscn`, then `add_child_autofree`. Pure script: `autofree(MyClass.new())`. Autofree each `Node` a test makes, or it shows as an orphan.
- Run from the repo root: `gk test` or `gk test test/unit/test_<name>.gd`. Judge by what `gk` prints. Not by Godot's exit code.

## Gotchas

- After you add a `class_name` script, `.tres` or `.tscn`, run `gk import` first. Else new classes fail to parse.
- GUT fails a test on any engine error during it, also from unrelated setup.
