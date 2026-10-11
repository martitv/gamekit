---
name: kickoff
description: Start a new game from the gamekit template and run its preproduction - name it, set up the repo and shared media, then build the GDD together (vision, pillars, sections, style direction, references) until the first greybox tickets exist. Use on day one of a game, or to resume preproduction. Usage: /kickoff [game idea]
argument-hint: [the game idea, in a sentence]
disable-model-invocation: true
---

Preproduction produces a GDD people can see and hear, then a short list of greybox tickets. It produces no game code beyond throwaway prototypes. Work through the stages in order; each ends with something written down. Sessions with several people: one person drives, everyone answers. `gk` means `uv run tools/gk.py`.

## 0. Machine and repo (once)

1. `gk setup`, then `gk doctor`. Fix required items before going on.
2. New game: set the name in `design/GDD.md` (`title:`) and `game/project.godot` (`config/name`). Create the GitHub repo if there is none (`gh repo create`, private unless told otherwise), then `gk labels`.
3. Agree on the shared media location and put it in each person's `.env` as `MEDIA_REMOTE` (see `.env.example`). Until then media stays local, which is fine for a solo start.

## 1. The idea

`/grilling` on the idea itself, breadth first: what the player does minute to minute, why it is fun, what it is like, what it is not, how big it is allowed to get. Write the one-liner, Vision, Core loop and Not this game into `design/GDD.md`.

## 2. Pillars

Propose three to five pillars from what was said; argue until each one would actually kill a feature. Write them down. Every later decision is tested against them.

## 3. Section map

List the systems and content areas the game needs. Create one `design/sections/NN-slug.md` per item from `_template.md`, status `Idea`, with an Intent paragraph and owners. Mark the one to three **feel-critical** mechanics: the things that must feel right or nothing else matters. Keep the list short; a section nobody will touch this month is a line under Not this game.

## 4. Style direction

Before any section gets a look: `/reference style-master "overall look"` to find the game's visual direction, using existing games, films and art as link and image references first, generated concepts second. Write Direction and first Conventions in `design/style/master.md`. Do the same for audio (`style-audio`). Other sub-guides fill in as work reaches them.

## 5. Depth, feel-critical first

For each feel-critical section, then the rest of the core loop: `/grill-with-gdd` until status `In Design` or `Approved`, then `/reference` for what the player sees and hears. A quick `/prototype` settles feel questions that talking cannot.

Run `/ubiquitous-language` once the sections have settled.

## 6. Greybox plan

`/to-spec` for the core loop at **T0**, then `/to-tickets`. The first ticket is the tracer bullet: the thinnest playable path through the whole loop, in cubes and capsules.

## Exit

Preproduction is over when:

- `design/GDD.md` has a one-liner, pillars and core loop everyone agrees with
- every core-loop section is at least `In Design`, feel-critical ones `Approved`
- the master style guide has a Direction and at least one accepted reference
- each feel-critical section has an accepted reference
- T0 tickets exist for the core loop

Show the result with `gk gdd open`. Then `/board`, and people start claiming.
