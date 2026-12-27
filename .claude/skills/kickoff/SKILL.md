---
name: kickoff
description: "Run preproduction for a new game - build the GDD (vision, pillars, sections, style direction, references) until the first greybox tickets exist. Use on day one of a game or to resume preproduction. Usage: /kickoff [game idea]"
argument-hint: "[the game idea, in a sentence]"
disable-model-invocation: true
---

`gk` = `uv run tools/gk.py`. Make no game code except throwaway prototypes. Each stage ends with something written. With several people: one person drives, all answer.

## Steps

0. Run `gk doctor`. A required item is missing, the folder is not a git repo, or it has no own GitHub remote: do `.claude/skills/gamekit/SKILL.md` first. Read `design/GDD.md` and `design/sections/`. Start at the first stage not done.
1. **Idea.** `/grill` the idea, breadth first: minute-to-minute play, the fun, what it is like, what it is not, maximum size. Write one-liner, Vision, Core loop and Not this game in `design/GDD.md`.
2. **Pillars.** Propose 3–5 pillars. Keep only pillars that can kill a feature. Write them down. Test later decisions against them.
3. **Section map.** List the systems and content areas. Make one `design/sections/NN-slug.md` per item from `_template.md`: status `Idea`, Intent paragraph, owners. Mark 1–3 feel-critical mechanics. A section nobody touches this month is a line under Not this game. Make one `design/compendium/<slug>.md` for the player and each first enemy.
4. **Style direction.** `/reference style-master "overall look"`. Use existing games, films and art first, generated concepts second. Write Direction and first Conventions in `design/style/master.md`. Tag the references with `gk ref tag style-master the-look <ids>`: the accepted one becomes the picture on the Aim tab of the GDD page. Do the same for audio (`style-audio`). Other sub-guides start when work reaches them.
5. **Depth.** Feel-critical sections first, then the rest of the core loop: `/grill` to `In Design` or `Approved`, then `/reference`. Use `/prototype` for feel questions that talk cannot settle. Then run `/ubiquitous-language`.
6. **Greybox plan.** `/to-spec` for the core loop at T0, then `/to-tickets`. Ticket 1 is the tracer bullet: the thinnest playable path through the loop, in cubes and capsules.

## Gate

Preproduction ends when:

- `design/GDD.md` has an agreed one-liner, pillars and core loop
- each core-loop section is `In Design` or higher; feel-critical ones are `Approved`
- `design/style/master.md` has a Direction and one or more accepted references
- each feel-critical section has an accepted reference
- T0 tickets exist for the core loop

## Output

Commit and push the GDD. Run `gk gdd open`, then `/board`.
