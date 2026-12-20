---
description: Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken, throwing, failing, or slow in the game.
---

Do the phases in order. Skip a phase only with a stated reason. Terms from `design/ubiquitous-language.md`.

## 1. Feedback loop (gate)

Build one command that goes red on this bug before you form any theory. Options in this repo, roughly in order:

1. Failing GUT test: `uv run tools/gk.py test <file>`.
2. Demo scene that drives the code path, recorded with `uv run tools/gk.py capture <scene>`; read the stills, contact sheet and `.gk/logs/`. User args after `--` put the demo in the failing state.
3. `git bisect run` over check 1 when the bug appeared between two commits.
4. Same input through two configs or versions, diff the printed state.
5. HITL: exact steps for the user and what to report. Last resort.

Make it deterministic (`seed()` the RNG, no frame-timing dependence) and fast. Flaky bug: raise the repro rate until it is debuggable.

Gate: you have already run the command (paste invocation and output), it asserts the user's exact symptom, it gives the same verdict every run, and it runs unattended. No loop possible: say what you tried and ask the user for a repro (save, steps, recording). Do not hypothesise without one.

## 2. Reproduce and minimise

Confirm it is the user's failure, not a nearby one. Cut scene, config and steps one at a time until every remaining part is needed.

## 3. Hypothesise

3-5 ranked, falsifiable hypotheses ("if X, then changing Y removes the bug"). Show them to the user before testing; do not block if they are away.

## 4. Instrument

One variable at a time. Tag every debug print with a unique prefix (`[DEBUG-a4f2]`). Performance: measure a baseline first (`Time.get_ticks_usec()`, Godot profiler), then bisect.

## 5. Fix and regression test

Regression test first, at a seam that exercises the real call pattern (`/tdd`). No such seam: record that as a finding. Then fix, see it pass, re-run the phase 1 loop.

## 6. Done when

- [ ] Phase 1 loop no longer reproduces
- [ ] Regression test passes, or the missing seam is recorded
- [ ] `[DEBUG-` prints and throwaway scripts removed
- [ ] The cause stated in the commit message
- [ ] If an architectural change would have prevented it, noted in the issue or told to the user, after the fix
