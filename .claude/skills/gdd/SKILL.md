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
| `design/compendium/<slug>.md` | One page per thing in the game (hero, each enemy, Gamemaster, music, the look). Front matter `title`, `group` (Player, Enemies, Characters, World, Places, Items, Mechanics, Audio, Art direction), `section` (slug, optional), `order`, `target` (reference ids to aim for, optional). The page shows every reference tagged with this slug |
| `design/refs/<slug>.jsonl` | Reference ledger per section (`style-<guide>.jsonl` for a style guide). Only `gk ref` writes it. Each row names its compendium entry: `gk ref add ... --entity <slug>`, or later `gk ref tag <section> <entity> <ids...>` |
| `design/devlog/<issue>.jsonl` | Process snapshots. Only `gk snapshot` writes it |
| `design/page/skin.css` | How this game dresses the GDD page. Optional |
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

`gk gdd open` builds the page and serves it on http://127.0.0.1:8765 (`tools/gdd_serve.py`, started in the background). An open page, also in a background tab, reloads itself on every build. `gk gdd open` opens a tab only when none is open, so run it freely. Every checkout has its own page: main on 8765, a worktree on the next free port, named in the browser tab. Votes land in the ledgers of the folder the page belongs to; use the address the command prints. `gk worktree remove` stops the page of that worktree. `--offline` uses what GitHub said last. It is generated: do not edit it.

Each tab answers one question:

| Tab | Question | Comes from |
| --- | --- | --- |
| **Now** | What needs the person, what is being built, what is next | Issue labels, takes without a verdict, `## Open questions` of the sections, open pull requests |
| **Feed** | What happened, newest first | Merged pull requests, takes, verdicts, dated lines `(who, YYYY-MM-DD, #issue)`, snapshots, new issues |
| **Aim** | What are we making | `design/GDD.md` and the target picture of `the-look` |
| **Things** | What is it, what must it look and sound like | `design/compendium/` and the references tagged with it |
| **Systems** | How does it work, how far is it | `design/sections/` and its issues |
| **Rules** | How must everything look, move, sound and be called | `design/style/`, `design/ubiquitous-language.md` |

`gk gdd now` prints the Now tab as text. Read it when you start or when someone asks what to do: the person sees the same list.

Nobody keeps these lists by hand. To make them right, do this:

- **Play and judge**: label the issue `needs-playtest` and put `` `gk run <scene>` `` in a comment. It becomes the button on the page.
- **Decide**: a decision big enough for a session is an issue labelled `wayfinder:grilling`. A small one is a bullet under `## Open questions`. Delete the bullet when it is answered.
- **Pick a take**: give each take a verdict or a reason. One without a verdict stops waiting when a later take of the same kind is accepted.
- **What we are aiming for**: `target: <reference id>, <id>` in the front matter of a compendium entry. Without it the page shows the first accepted picture.
- **A long section**: start each topic with a bold name (`**Kick.** ...`) in its own paragraph. The page folds them into a list to scan.
- `` `reference-id` `` in any text shows its picture on hover. `#12` links the issue.

The person votes on takes in the page (Like = `selected`, Accept, Reject, with a short why); votes go through `gk ref set` into the ledgers, so read them with `gk ref list <ledger>` before asking. A good pull request text and a caption are what the person reads in the Feed. Milestones and xp (Feed, Credits) come from files and issues.

**Code and skin.** `tools/gdd_*.py` and `tools/gdd_page/` are the same in every gamekit game: a better structure goes back into gamekit too. What belongs to one game is `design/page/skin.css`: its colours, fonts and painted UI pieces, by path in `game/assets/` (`url(game:ui/kit/frame.png)`). Without it the page has a plain dark look.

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
