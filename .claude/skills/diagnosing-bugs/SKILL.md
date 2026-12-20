---
name: diagnosing-bugs
description: "Diagnosis loop for hard bugs and performance regressions. Use when the user says \"diagnose\" or \"debug this\", or reports something broken, throwing, failing or slow in the game."
---

`gk` = `uv run tools/gk.py`. Do the phases in order. Skip a phase only with a stated reason. Terms from `design/ubiquitous-language.md`.

## Steps

1. **Feedback loop.** Before any theory, make one command that goes red on this bug. Options, in order:
   1. A failing GUT test: `gk test <file>`.
   2. A demo scene on the code path, `gk capture <scene>`. Read stills, contact sheet, `.gk/logs/`. Args after `--` set the failing state.
   3. `git bisect run` over option 1, when the bug started between two commits.
   4. Same input through two configs or versions. Diff the printed state.
   5. Last option, HITL: exact steps for the user and what to report.

   Make it fast and deterministic (`seed()` the RNG, no frame-timing dependency). Flaky bug: raise the repro rate until it is debuggable.
2. **Minimise.** Confirm it is the user's failure, not a nearby one. Remove scene, config and steps one at a time until each part left is necessary.
3. **Hypothesise.** Write 3–5 ranked, falsifiable hypotheses ("if X, then changing Y removes the bug"). Show them to the user before you test. Do not wait if the user is away.
4. **Instrument.** Change one variable at a time. Tag each debug print with a unique prefix (`[DEBUG-a4f2]`). Performance: measure a baseline first (`Time.get_ticks_usec()`, Godot profiler), then bisect.
5. **Fix.** Regression test first, at a seam with the real call pattern (`/tdd`). No such seam: record a finding. Fix, see it pass, run the phase 1 loop again.

## Gate

Phase 1 passes when: you ran the command (paste invocation and output), it asserts the user's exact symptom, it gives the same verdict each run, it runs unattended. No loop possible: say what you tried and ask for a repro (save, steps, recording). No hypothesis without one.

## Done when

- [ ] The phase 1 loop does not reproduce
- [ ] The regression test passes, or the missing seam is recorded
- [ ] `[DEBUG-` prints and throwaway scripts are removed
- [ ] The commit message states the cause
- [ ] After the fix: an architecture change that prevents this class of bug is noted in the issue or told to the user
