---
name: gdd
description: "The GDD: where things are, where a verdict or a new term goes, the page the director looks at, media sharing. Use when you read, edit or show the GDD, when the director gives a verdict on look, sound or feel, or when someone asks for progress."
---

`gk` = `uv run tools/gk.py`. Specs, tickets and code follow the GDD.

## Layout

| Path | Holds |
| --- | --- |
| `design/GDD.md` | Vision, pillars, core loop, Not this game. Front matter `title:` is the game name |
| `design/direction.md` | Who decides what, what to ask first |
| `design/sections/NN-slug.md` | One system, mechanic or content area |
| `design/style/*.md` | Master style guide and sub-guides, each ends in Patterns |
| `design/ubiquitous-language.md` | Canonical terms |
| `design/compendium/<slug>.md` | One page per thing in the game (the player, each enemy, music, the look). Front matter `title`, `group` (Player, Enemies, Characters, World, Places, Items, Mechanics, Audio, Art direction), `section` (slug, optional), `order`, `target` (reference ids to aim for, optional). The page shows every reference tagged with this slug |
| `design/refs/<slug>.jsonl` | Reference ledger per section (`style-<guide>.jsonl` for a style guide). Only `gk ref` writes it. Each row names its compendium entry: `gk ref add ... --entity <slug>`, or later `gk ref tag <section> <entity> <ids...>` |
| `design/devlog/<issue>.jsonl` | Process snapshots. Only `gk snapshot` writes it |
| `design/page/skin.css` | How this game dresses the GDD page |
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
| `In Design` | Being worked out |
| `Approved` | Decided. Can be built |
| `Implemented` | The whole design is playable |

No tickets against an `Idea`. An issue links to a section with the body line `GDD section: \`<slug>\``.

## Page

`gk gdd open` builds the page and serves it on http://127.0.0.1:8765 (`tools/gdd_serve.py`, started in the background). An open page, also in a background tab, reloads itself on every build. `gk gdd open` opens a tab only when none is open, so run it freely. Every checkout has its own page: main on 8765, a worktree on the next free port, named in the browser tab. A veto or a Library entry changes the files of the folder the page belongs to; use the address the command prints. `gk worktree remove` stops the page of that worktree. `--offline` uses what GitHub said last. It is generated: do not edit it.

Each tab answers one question:

| Tab | Question | Comes from |
| --- | --- | --- |
| **Now** | What needs the director, what AI decided since they looked (with a veto), what is being built, what is next | Issue labels, sounds without a verdict, merged and open pull requests (`tools/gdd_decided.py`) |
| **Feed** | What happened, newest first | Merged pull requests, takes, verdicts, dated lines `(who, YYYY-MM-DD, #issue)`, snapshots, new issues |
| **Under the hood** | What was made faster, smaller, simpler or sturdier, and how the game stands | `design/hood.jsonl` (`gk hood add`, `gk hood measure`), `design/page/hood.json` says what is measured |
| **Aim** | What are we making | `design/GDD.md` and the target picture of `the-look` |
| **Things** | What is it, what must it look and sound like | `design/compendium/` and the references tagged with it |
| **Systems** | How does it work, how far is it | `design/sections/` and its issues |
| **Rules** | How must everything look, move, sound and be called | `design/style/`, `design/ubiquitous-language.md` |
| **Library** | What have we kept to look at: concept art, reference material, links, also for nothing in the game yet | `design/refs/library.jsonl` (`gk lib`), accepted references and outside material of every ledger |

**Library.** The director drops, pastes or links a thing in the Library tab; an agent runs `gk lib add <file-or-url> --why "<one line>" --tags a,b [--entity <slug>]` (AI unless `--director`; adding is no verdict). `gk lib tag <entity> <ids>` files entries under a thing later. An entry added in the page of a task folder is committed with the task. One added in main's page leaves main with an uncommitted `design/refs/library.jsonl`: `gk gdd now` names it, and the coordinator (or the next session in main) runs `gk lib land`, which pushes its media, commits and pushes the ledger.

`gk gdd now` prints the Now tab as text. Read it when you start or when someone asks what to do: the director sees the same list.

Nobody keeps these lists by hand. To make them right, do this:

- **Play and judge**: landed work whose sound, feel or fun the director judges. Label the issue `play`, put `` `uv run tools/gk.py playtest <scene>` `` in a comment, and for a sound say when it plays. It becomes a `gk playtest` button on the page.
- **Decide**: only what is the director's by `design/direction.md`: an issue labelled `director`.
- **For AI to settle**: bullets under `## Open questions` and pictures or clips without a verdict. Decide them, write down why, delete the bullet.
- **What the director thinks of anything in the game**: never asked on the page, there are no votes. They say it in the game (`/playtest`), and a session traces it back to the reference it came from (`gk trace`). The page only takes a veto on what AI decided, and things for the Library.
- **What we are aiming for**: `target: <reference id>, <id>` in the front matter of a compendium entry. Without it the page shows the first accepted picture.
- **A long section**: start each topic with a bold name (`**Kick.** ...`) in its own paragraph. The page folds them into a list to scan.
- **A model to turn, dress and play the clips of**, or **every spoken line with its sound**: a `` ```stage `` or `` ```spoken `` block in a compendium entry. Format in `tools/gdd_show.py`, Both read the game's own files.
- **An entry that went through many rounds**: what counts now at the top, everything older under a last `## History`, one `### ` per topic. The page folds it. References named only there (`` `boss-v2-*` `` works too) no longer wait for a verdict.
- `` `reference-id` `` in any text shows its picture on hover. `#12` links the issue.

Verdicts on references are written with `gk ref set`, `--director` only for the director's own words. A good pull request text and a caption are what the person reads in the Feed. Milestones and xp (Feed, Credits) come from files and issues.

**Code and skin.** `tools/gdd_*.py` and `tools/gdd_page/` are the same in every gamekit game: do not change them for one game, or the next version of gamekit cannot be laid over them. What belongs to one game is `design/page/skin.css`: its colours, fonts and painted UI pieces, by path in `game/assets/` (`url(game:ui/kit/frame.png)`). Without it the page has a plain dark look.

## Verdicts

The director says a thing once. The same day it is written where the next session reads it, in their words.

| Verdict | Goes in |
| --- | --- |
| By the director, true for more than this one thing | A pattern in the narrowest guide: `design/style/{vfx,audio,animation,ui,environment}.md`, or `master.md` when it holds for several crafts |
| The first time, about one thing | `## Look checklist` in its GDD section |
| The second time, on another thing (search the checklists and the reasons in `design/refs/*.jsonl`) | A pattern in the narrowest guide |
| A one-time change | The issue |

What they said also goes in the feedback log with what went wrong, for `/retro`: `gk playtest close` for a playtest, `gk feedback add` for the rest.

A veto from Now is an issue labelled `P0` with the director's words. The session that takes it writes those words by this table first, then reverts or redoes.

- Pattern: one line that can be checked, newest last, with a number or reference id when there is one: `- <pattern> (<login>, YYYY-MM-DD, #<issue>)`. Found by yourself: `(AI, YYYY-MM-DD, #<issue>)`.
- It contradicts an older line: the director's beats AI's, newer beats older. Rewrite the old line, never keep both.
- `## Direction`: 5 lines at most, pointing at accepted references (`gk ref add style-<guide> ...`). A guide over 40 lines: merge patterns that say the same, never drop one of the director's.
- New or changed word for something in the game: `design/ubiquitous-language.md`, with the words to avoid.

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
