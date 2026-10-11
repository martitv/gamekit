---
name: kickoff
description: Start a new game from the gamekit template and run its preproduction - set up the repo and machine, then build the GDD together (vision, pillars, sections, style direction, references) until the first greybox tickets exist. Use on day one of a game, or to resume preproduction. Usage: /kickoff [game idea]
argument-hint: [the game idea, in a sentence]
disable-model-invocation: true
---

Preproduction produces a GDD people can see and hear, then a short list of greybox tickets. It produces no game code beyond throwaway prototypes. Work through the stages in order; each ends with something written down. Sessions with several people: one person drives, everyone answers. `gk` means `uv run tools/gk.py`.

## 0. Repo and machine

The person should not have to do any of this by hand. Check each item and do what is missing; ask only what is listed under "Ask".

**Ask, in one message:** the game's working title (it can change), the GitHub repo name (default: the folder name) and owner (default: their own account), and whether they have a Godot MCP plugin zip (optional, see `godot-editor`). Repos are created private unless they say otherwise.

1. **Tools.** `git`, `gh` (logged in: `gh auth status`) and `uv` must exist. Missing: say exactly what to install and stop.
2. **Git.** No `.git` here, or it still points at the template's remote: `git init -b main` (remove a template `.git` first, after confirming this folder is the new game and not a clone someone is working in).
3. **Make it this game's repo.**
   - Title in `design/GDD.md` (`title:`) and `game/project.godot` (`config/name`).
   - Replace the first heading and paragraph of `README.md` with the game's name and one line; keep the rest.
   - Delete template-only files: `docs/plan.md`, `docs/spikes.md`, `bootstrap/`.
4. **Machine.** `gk setup`. If Godot is not found, look for it (`where godot` / `which godot`, common install folders); if still unknown, ask for the path and write `GODOT=` into `.env`. Then `gk doctor` until required items are ok, and `gk check` and `gk test` to prove the project runs.
5. **First commit and GitHub.** `git add -A`, commit "Start <title> from gamekit", then `gh repo create <owner>/<name> --private --source . --push`. Then `gk labels`. Check the first CI run goes green (`gh run watch`).
6. **Plugin, if they have one.** `gk gdai install <zip>`.
7. **Shared media.** Solo start: skip, media stays local. With friends: agree on a location and set `MEDIA_REMOTE` in `.env` (see `.env.example`); tell them each person sets the same.
8. **Invite.** Ask for the friends' GitHub logins and invite each (`gh api repos/{owner}/{repo}/collaborators/<login> -X PUT`). Point them at "Join a game" in the README.

Already done on a previous run: skip straight to the first unfinished stage below.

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

Commit and push the GDD, show the result with `gk gdd open`, then `/board`, and people start claiming.
