---
name: gdd
description: Work with the game design document - where things live, how sections and statuses work, how to build and open the interactive GDD page, how GDD media is shared. Use when reading, editing or presenting the GDD, or when someone asks to see progress.
---

The GDD is the source of truth for what the game is. Specs, tickets and code follow it. `gk` means `uv run tools/gk.py`.

## Layout

| Path | Holds |
| --- | --- |
| `design/GDD.md` | Vision, pillars, core loop, what the game is not. Front matter `title:` is the game's name |
| `design/sections/NN-slug.md` | One system, mechanic or content area each |
| `design/style/*.md` | Master style guide and sub-guides, each ending in Rulings |
| `design/ubiquitous-language.md` | Canonical terms |
| `design/refs/<slug>.jsonl` | Reference ledger per section (`style-<guide>.jsonl` for a style guide). Written by `gk ref`, never by hand |
| `design/devlog/<issue>.jsonl` | Process snapshots. Written by `gk snapshot` |
| `design/media/` | The media files. Gitignored, shared with `gk media` |

## Section front matter

```
title: Dash
status: Idea | In Design | Approved | Implemented
tier: T0..T3        what the game currently has, empty if nothing is built
feel_critical: true | false
owners: github-login, github-login
```

`Idea`: written down. `In Design`: being grilled. `Approved`: the people involved agree and it can be specced. `Implemented`: the whole design is playable. A spec is only written against `In Design` or `Approved`.

Issues link to a section with a line `GDD section: \`<slug>\`` in the body; the page collects them.

## The page

`gk gdd open` builds `design/.site/index.html` and opens it: sections with status and tier, reference galleries (accepted, selected, candidates, graveyard), linked issues, devlog timeline, style guides, milestones and credits. `--offline` skips the GitHub lookup. It is generated; never edit it.

Progress, milestones and xp are computed from the files and issues. To move a number, do the work: accept a reference, record a ruling, close an issue.

## Media

- `gk media pull` after pulling git, to fetch what others added.
- `gk media push` after adding references or snapshots, then commit `design/media.jsonl`.
- `gk media status` shows what is unpushed or unpulled.

Runtime assets the game loads live in `game/assets/` in git. Everything that only documents or guides the work lives in `design/media/` outside git.

## Editing rules

- One decision lives in one place. Link, do not copy.
- Write what was decided and why, not the history of the discussion.
- Images inside a section body: `![caption](../media/<path>)`.
- Do not describe a look when a reference can show it. Add the reference and say what to take from it.
