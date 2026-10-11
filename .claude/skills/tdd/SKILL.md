---
name: tdd
description: Test-driven development reference for GUT — what a good test is, where tests go (seams), the anti-patterns, and the rules of the red→green loop. Use when adding behavior to a GDScript file, implementing an acceptance criterion, or writing a regression test.
---

# TDD (GUT)

TDD is the red → green loop; `/implement` drives it, this skill is the reference that makes the loop produce tests worth keeping. Consult every section on every cycle — before writing the test, not after. Full GUT assertion and lifecycle API: [REFERENCE.md](REFERENCE.md).

## What a good test is

Tests verify behavior through public interfaces, not implementation details. The code can change entirely; the tests shouldn't. A good test reads like a specification — "morale cannot go below zero" says exactly what capability exists — and its name and vocabulary match `design/ubiquitous-language.md`.

## Seams — where tests go

A **seam** is the public boundary you test at: exported/public methods, signals, observable node state. Tests live at seams, never against internals.

**Test only at pre-agreed seams.** The spec's Testing Decisions name them; when they don't, propose the seam and get a yes before writing the test. If a behavior has no clean seam — only reachable through private helpers or by poking internal state — **that is a design finding**: flag it rather than writing an implementation-coupled test.

## Anti-patterns — reject a drafted test that matches any of these

- **Implementation-coupled** — asserts private variables, internal call order, or verifies through a side channel instead of the seam. Tell: a refactor breaks it while behavior is unchanged.
- **Tautological** — the assertion recomputes the expected value the way the code does (`assert_eq(target.total(), a + b)`), so it passes by construction. Expected values come from an independent source: a known-good literal, a worked example, the GDD.
- **Horizontal slicing** — many tests written up front before any implementation, verifying imagined shape rather than behavior. Work vertically: one test → one implementation → repeat, each test a tracer bullet responding to what the last cycle taught.

## Rules of the loop

- **Red before green.** Write the failing test first, run it, see it fail. Then only enough code to pass — no gold-plating, no anticipating future tests. A test that passes immediately is a regression test: say so and move on.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Never modify the test to get to green.** If the test was wrong, that's a new red.
- **Refactoring is not part of the loop.** It belongs to the review stage (`/review`, run by `/implement` before committing), not the red→green cycle.
- **Explicit types everywhere** — `var x: int`, never bare `var x`. Assertion messages always.
- **Append to existing test files — never overwrite.**

## GUT mechanics

- Test files: `res://test/unit/test_<script_snake_case>.gd`, `extends GutTest`, functions `test_<behavior>`.
- Target has a matching `.tscn` → load it and `add_child_autofree`; pure logic script → `autofree(MyClass.new())`. Any `Node`-derived helper a test creates must be autofreed or it shows as an orphan.
- Config: `game/.gutconfig.json` (scans `test/unit` + `test/integration`, prefix `test_`). Create it if missing.
- Run from the repo root. Output goes to `.gk/logs/test.log`; judge by what `gk` prints, never by Godot's exit code:

  ```bash
  uv run tools/gk.py test                              # full suite
  uv run tools/gk.py test test/unit/test_<name>.gd     # one file
  ```
- **Class-cache gotcha:** after adding any new `class_name` script, `.tres`, or `.tscn`, run `uv run tools/gk.py import` first or every new class fails to parse.
- GUT fails a test on **any** engine error emitted during it, even from unrelated setup.
