---
name: review-gate
description: Independent check of visual or audio work before a human sees it - capture evidence from the real game, then have a fresh-context reviewer judge it against the ticket, tier and accepted reference. Use before saying work is ready. Usage: /review-gate <issue number>
argument-hint: <issue number>
---

The session that built something is the worst judge of it: it knows what it meant to make. This gate puts the result in front of a reviewer that only sees what a player would see. `gk` means `uv run tools/gk.py`.

## 1. Build the evidence pack

In `.gk/review/<n>/` (gitignored):

- `brief.md`: the ticket Goal and Acceptance verbatim, the tier with its definition from `docs/tiers.md`, the accepted reference ids with their local file paths under `design/media/`, and the rulings from the matching `design/style/*.md`. No implementation notes, no account of what you tried.
- Captures from the production code path, following `gameplay-visual-review`:
  `gk capture demo/<scene>.tscn --seconds <s> --out .gk/review/<n>/on`
  and, where the feature can be toggled, the same command with `--out .gk/review/<n>/off -- --off`. Same scene, camera and duration for both. Normal gameplay zoom first; a close-up is extra evidence, not a replacement.

Look at the stills yourself first. If the capture is empty, black or shows the wrong thing, fix that before spending a review on it.

## 2. Fresh-context review

Spawn one agent with the Agent tool (not a fork: it must not inherit this conversation). Give it only paths. Prompt:

> You are reviewing game work you did not make. Read `.gk/review/<n>/brief.md`, every reference file it lists, then every image under `.gk/review/<n>/on/` (and `off/` if present) with the Read tool. Do not read source code or any other file. Assume the build runs; judge only what is visible.
> Report: (1) each acceptance criterion: PASS, FAIL or CANNOT JUDGE, citing the still and where in it; (2) the three largest differences from the reference; (3) tier check: anything below the stated tier, and anything polished beyond it; (4) anything that looks broken (clipping, missing parts, unreadable at this zoom, leftover debug visuals); (5) verdict: PASS or FAIL, one line.
> Be specific and unsparing. "Looks good" is not a finding.

Audio: include the `audio.wav` paths and ask only for what can be checked from files (present, length, silence, clipping via ffmpeg `volumedetect`). Whether it sounds right is CANNOT JUDGE.

## 3. Act on it

- **FAIL**: fix, recapture, review again with a new agent. After three failed rounds stop and tell the human exactly what will not converge.
- **PASS**: post the verdict as an issue comment (`gh issue comment <n>`), including every CANNOT JUDGE item. Add the `needs-playtest` label.

A pass means agent-verified. It never means accepted. Feel, timing and sound quality are the human's call, in a live demo scene (`gk run`), not from screenshots.
