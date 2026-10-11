---
description: Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken, throwing, failing, or slow in the game.
---

# Diagnosing Bugs

A discipline for hard bugs. Skip phases only when explicitly justified. The Godot project lives in `game/`; terminology in `design/ubiquitous-language.md`.

## Phase 1 — Build a feedback loop

**This is the skill.** Everything else is mechanical. If you have a **tight** pass/fail signal for the bug — one that goes red on _this_ bug — you will find the cause; bisection, hypothesis-testing, and instrumentation all just consume it. If you don't have one, no amount of staring at code will save you.

Spend disproportionate effort here. **Be aggressive. Be creative. Refuse to give up.**

### Ways to construct one — try in roughly this order

1. **Failing GUT test** at whatever seam reaches the bug — unit or integration, run headless (`uv run tools/gk.py test <file>`).
2. **Headless repro script** — a throwaway `.gd` run with `godot --headless -s`, that builds the minimal scene/state, drives the code path, and prints or asserts the symptom.
3. **Scene-driven capture** — a demo scene that drives the code path on a timer, recorded with `uv run tools/gk.py capture <scene>`; read the stills, contact sheet and `.gk/logs/` for the symptom. Slower; use when the bug needs the full running game.
4. **Scripted demo scenario** — pass user args after `--` to put the demo in the failing state deterministically, so every run reproduces it.
5. **Bisection harness** — bug appeared between two commits: wrap check 1–2 in a script and `git bisect run` it.
6. **Differential loop** — same input through two configs/versions (old BuildingData vs new, physics on/off), diff the printed state.
7. **HITL loop** — last resort. Give the user exact repro steps and exactly what to watch/report; their observation is the red/green signal.

### Tighten the loop

Treat the loop as a product. Once you have _a_ loop, tighten it:

- **Faster** — headless over editor, skip unrelated scene setup, narrow the test scope.
- **Sharper** — assert on the specific symptom, not "didn't crash".
- **Deterministic** — `seed()` the RNG, avoid frame/delta-dependent timing (drive `_physics_process` manually or use `simulate()` in GUT), pin wave/spawn data.

### Non-deterministic bugs

The goal is not a clean repro but a **higher reproduction rate**. Loop the trigger 100×, stress spawn counts, narrow timing windows. A 50%-flake bug is debuggable; 1% is not — keep raising the rate until it's debuggable.

### Completion criterion — a tight loop that goes red

Phase 1 is done when you can name **one command or script** you have **already run at least once** (paste invocation + output) that is:

- [ ] **Red-capable** — drives the actual bug code path and asserts the **user's exact symptom**; goes red on this bug, green once fixed.
- [ ] **Deterministic** — same verdict every run (flaky: a pinned, high repro rate).
- [ ] **Fast** — seconds, not minutes.
- [ ] **Agent-runnable** — unattended (HITL loop excepted).

If you catch yourself reading code to build a theory before this command exists, **stop — jumping straight to a hypothesis is the exact failure this skill prevents.** If you genuinely cannot build a loop, say so explicitly, list what you tried, and ask the user for a repro (save file, steps, screen recording) — do **not** proceed to hypothesise without one.

## Phase 2 — Reproduce + minimise

Run the loop; watch it go red. Confirm it produces the failure the **user** described — not a nearby different failure. Wrong bug = wrong fix.

Then shrink the repro to the **smallest scenario that still goes red**: cut nodes, spawns, config, steps **one at a time**, re-running after each cut. Done when every remaining element is load-bearing — removing any one makes it go green. The minimal repro shrinks the hypothesis space and becomes the Phase 5 regression test.

## Phase 3 — Hypothesise

Generate **3–5 ranked hypotheses** before testing any. Each must be **falsifiable**: "If <X> is the cause, then <changing Y> makes the bug disappear." If you can't state the prediction, it's a vibe — discard or sharpen.

Show the ranked list to the user before testing — they often re-rank instantly. Don't block on it if they're AFK.

## Phase 4 — Instrument

Each probe maps to a specific prediction. **Change one variable at a time.** Targeted `print` at the boundaries that distinguish hypotheses — never "log everything and grep". **Tag every debug print** with a unique prefix, e.g. `[DEBUG-a4f2]`, so cleanup is a single grep.

**Perf branch:** for performance regressions, prints are usually wrong. Establish a baseline (`Time.get_ticks_usec()` timing harness, Godot profiler), then bisect. Measure first, fix second.

## Phase 5 — Fix + regression test

Write the regression test **before the fix** — but only at a **correct seam**: one that exercises the real bug pattern as it occurs at the call site. A too-shallow seam gives false confidence. **If no correct seam exists, that itself is the finding** — note it and flag the architecture.

If one exists: minimised repro → failing GUT test → watch it fail → fix → watch it pass → re-run the Phase 1 loop against the original scenario.

## Phase 6 — Cleanup + post-mortem

Before declaring done:

- [ ] Original repro no longer reproduces (re-run the Phase 1 loop)
- [ ] Regression test passes (or absence of seam is documented)
- [ ] All `[DEBUG-...]` instrumentation removed (grep the prefix)
- [ ] Throwaway repro scripts deleted
- [ ] The winning hypothesis stated in the commit message — so the next debugger learns

**Then ask: what would have prevented this bug?** If the answer is architectural (no good test seam, tangled callers, hidden coupling), note it in the relevant GitHub issue or raise it with the user — after the fix is in, not before.
