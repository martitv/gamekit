---
name: review-gate
description: "Gate for visual and audio tickets. Capture the real game, get a verdict from a fresh reviewer agent, repeat until PASS or 3 FAIL rounds. Use before visual or audio work lands. Usage: /review-gate <issue number>"
argument-hint: "<issue number>"
---

`gk` = `uv run tools/gk.py`. Work in `.gk/review/<n>/`. Round `<r>` captures go in `.gk/review/<n>/r<r>/`. Do not overwrite an earlier round.

## Round (max 3)

1. Commit, so that the reviewer judges what lands. Find `## Look checklist` in the ticket's GDD section. If it is missing, write 3–6 statements with `/reference` before you look at your result again.
2. Write `brief.md`: ticket Acceptance as `A1..`, look checklist as `L1..`, the sentences of the design that say what happens in this work as `D1..` (GDD section and compendium entry: "it opens and lets the cat out", not only how it looks), tier definition (`docs/tiers.md`), reference paths (`gk ref list <section>`), the guides `design/style/master.md` and the one of the craft (paths), and the accepted references those name in Direction. Copy verbatim. Add no implementation notes. The references are the ones the asset was made from (`gk trace <file>`), not only the newest.
3. Run `gk test`. Print its last line.
4. Capture the production code path at normal gameplay zoom: `gk capture demo/<scene>.tscn --seconds <s> --out .gk/review/<n>/r<r>/on`. At least one capture under `.gk/review/<n>/` is made in the real level (`real_level` in `kit.json`): an empty test hall hides what the level shows. `gk brief` and `gk land` refuse without it, unless the brief says `Not in the real level: <why>` (a menu, sound only). While `kit.json` names none, they do not ask.
5. If the feature has a toggle, add `--out .gk/review/<n>/r<r>/off -- --off`. Keep camera, seed, framing and duration the same.
6. Motion: cut 12 frames a second of the moment itself out of `clip.mp4` into `r<r>/motion/` (`ffmpeg -ss <s> -t <s> -i clip.mp4 -vf fps=12,scale=640:-1`), so the reviewer sees the poses in order.
7. Read the stills. Fix an empty, black or wrong capture before the review.
8. `gk brief <n>`: every path in the brief opens. GDD media lies only in the main checkout. `gk land` asks this too.
9. Start a new reviewer with the Agent tool, not a fork. Give it the prompt below.
10. Print `REVIEW ROUND <r>/3` and the full reviewer block in your reply.

Reviewer prompt:

> You are the art director of this game. You did not make this work and you gain nothing by passing it. Read `design/direction.md`, `.gk/review/<n>/brief.md`, the guides and reference files it names, and each image in `.gk/review/<n>/r<r>/` (`on`, `off`, `motion`). Read no other files. The checklist was written by the maker: work that ticks it and still breaks a guide or looks worse than the references is a FAIL. Look for what the director rejected before (their words are quoted in the guides). Counters and logs do not prove a visual result. Each `D` line: is it seen to happen? Then, before you compare anything: what would somebody who does not know the design say this shows, and how many of each? An answer other than what the brief means is a FAIL. Judge poses and order from `motion`; mark speed, feel and sound CANNOT JUDGE. Output only:
>
> ```
> CHECK <id>: PASS|FAIL|CANNOT JUDGE — <still file> — <what is seen>
> READS AS: <what a stranger says it shows, and how many> — MATCHES|DIFFERS
> GUIDE: <each rule of the guides it breaks, quoted> or NONE
> DIFF: <difference from the reference>   (3 lines, largest first)
> TIER: BELOW|AT|ABOVE — <what>
> BROKEN: <clipping, missing parts, unreadable, debug visuals> or NONE
> VERDICT: PASS|FAIL
> ```
>
> Write one CHECK line for each id. VERDICT is PASS only if no CHECK is FAIL, READS AS is MATCHES, and GUIDE and BROKEN are NONE.

Audio: add the `audio.wav` paths. Nothing to see: `Not in the real level: sound only` in the brief. The reviewer checks presence, length, silence and clipping (`ffmpeg volumedetect`). Sound quality is CANNOT JUDGE: no AI can hear it. It may land, but it is not judged: the ticket says "nobody has listened to this" and waits for a person (`gk land` puts `play` on it). The same for whether written lines sound natural: "no person has read this".

## Decide

- FAIL, round 1–2: fix the FAIL lines. Start the next round.
- FAIL, round 3: do not land it. Comment what does not converge and what you tried. Then the first that applies: land a smaller part that passes; try another way of making it; make it through fal.ai; label it `blocked` and take other work.
- PASS: `gh issue comment <n>` with the whole block, `VERDICT: PASS` on a line of its own. Then `/done`. `gk land` reads that comment: above T0 it refuses work one sees or hears without it, or with a commit to such work after it.

Do not edit the reference, look checklist or Acceptance to get a PASS. PASS means agent-verified, not accepted by the director.

If the director later rejects something that passed here, the gate missed it: write the verdict as a rule (`gdd` skill, "Verdicts"), so the next reviewer reads it.
