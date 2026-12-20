---
name: gdd
description: "GDD layout, section front matter and statuses, the GDD page, and media sharing. Use when you read, edit or show the GDD, or when someone asks to see progress."
---

`gk` = `uv run tools/gk.py`. Specs, tickets and code follow the GDD.

## Layout

| Path | Holds |
| --- | --- |
| `design/GDD.md` | Vision, pillars, core loop, Not this game. Front matter `title:` is the game name |
| `design/sections/NN-slug.md` | One system, mechanic or content area |
| `design/style/*.md` | Master style guide and sub-guides, each ends in Patterns |
| `design/ubiquitous-language.md` | Canonical terms |
| `design/refs/<slug>.jsonl` | Reference ledger per section (`style-<guide>.jsonl` for a style guide). Only `gk ref` writes it |
| `design/devlog/<issue>.jsonl` | Process snapshots. Only `gk snapshot` writes it |
| `design/media/` | Media files. Gitignored, shared with `gk media` |

## Section front matter

```
title: Dash
status: Idea | In Design | Approved | Implemented
tier: T0..T3        what the game has now; empty if nothing is built
feel_critical: true | false
owners: github-login, github-login
```

| Status | Means |
| --- | --- |
| `Idea` | Written down |
| `In Design` | Being grilled |
| `Approved` | The people involved agree. Can be specced |
| `Implemented` | The whole design is playable |

Write specs only against `In Design` or `Approved`. An issue links to a section with the body line `GDD section: \`<slug>\``.

## Page

`gk gdd open` builds and opens `design/.site/index.html`. `--offline` skips GitHub. It is generated: do not edit it. Progress, milestones and xp come from files and issues. To change a number, do the work: accept a reference, record a pattern, close an issue.

## Media

- `gk media pull` after `git pull`.
- `gk media push` after you add references or snapshots. Then commit `design/media.jsonl`.
- `gk media status` shows unpushed and unpulled files.

Runtime assets go in `game/assets/`, in git. Material that only guides the work goes in `design/media/`.

## Edit rules

- Keep one decision in one place. Link, do not copy.
- Write the decision and its reason. Do not write the discussion history.
- Image in a section: `![caption](../media/<path>)`.
- Show a look with a reference. Say what to take from it.
