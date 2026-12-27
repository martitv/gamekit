---
name: review-gate
description: "Gate for visual and audio tickets. Capture the real game, get a verdict from a fresh reviewer agent, repeat until PASS or 3 FAIL rounds. Use before you report visual or audio work as ready. Usage: /review-gate <issue number>"
argument-hint: "<issue number>"
---

`gk` = `uv run tools/gk.py`. Work in `.gk/review/<n>/`. Round `<r>` captures go in `.gk/review/<n>/r<r>/`. Do not overwrite an earlier round.

## Round (max 3)

1. Find `## Look checklist` in the ticket's GDD section. If it is missing, stop. Tell the user to add 3–6 statements with `/reference`.
2. Write `brief.md`: ticket Acceptance as `A1..`, look checklist as `L1..`, tier definition (`docs/tiers.md`), reference paths (`gk ref list <section>`), `design/style/*.md` patterns. Copy verbatim. Add no implementation notes.
3. Run `gk test`. Print its last line.
4. Capture the production code path at normal gameplay zoom: `gk capture demo/<scene>.tscn --seconds <s> --out .gk/review/<n>/r<r>/on`.
5. If the feature has a toggle, add `--out .gk/review/<n>/r<r>/off -- --off`. Keep camera, seed, framing and duration the same.
6. Read the stills. Fix an empty, black or wrong capture before the review.
7. Start a new reviewer with the Agent tool, not a fork. Give it the prompt below.
8. Print `REVIEW ROUND <r>/3` and the full reviewer block in your reply.

Reviewer prompt:

> Review game work that you did not make. Read `.gk/review/<n>/brief.md`, its reference files, and each image in `.gk/review/<n>/r<r>/on/` and `.gk/review/<n>/r<r>/off/`. Read no other files. Counters and logs do not prove a visual result. Stills do not prove timing: mark timing CANNOT JUDGE. Output only:
>
> ```
> CHECK <id>: PASS|FAIL|CANNOT JUDGE — <still file> — <what is seen>
> DIFF: <difference from the reference>   (3 lines, largest first)
> TIER: BELOW|AT|ABOVE — <what>
> BROKEN: <clipping, missing parts, unreadable, debug visuals> or NONE
> VERDICT: PASS|FAIL
> ```
>
> Write one CHECK line for each id. VERDICT is PASS only if no CHECK is FAIL and BROKEN is NONE.

Audio: add the `audio.wav` paths. The reviewer checks presence, length, silence and clipping (`ffmpeg volumedetect`). Sound quality is CANNOT JUDGE.

## Decide

- FAIL, round 1–2: fix the FAIL lines. Start the next round.
- FAIL, round 3: stop. Report the CHECK lines that do not converge.
- PASS: `gh issue comment <n>` with the block and the `gk run <scene>` line to judge it live (the GDD page makes a button of it). `gh issue edit <n> --add-label needs-playtest`. Stop.

Do not edit the reference, look checklist or Acceptance. PASS means agent-verified, not human-accepted.

## Loop with /goal

The user runs this in auto mode:

```
/goal Issue #<n>: the latest REVIEW ROUND printed VERDICT: PASS from a fresh reviewer agent, every CHECK line is PASS or CANNOT JUDGE, and `gk test` printed tests ok. Do not edit the accepted reference, the look checklist or the acceptance criteria. Or: 3 FAIL rounds printed, then report what does not converge. Stop after 25 turns.
```

The evaluator reads only the transcript. Print each result in your reply.
