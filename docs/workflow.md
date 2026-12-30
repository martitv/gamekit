# Workflow

How an idea becomes something in the game, and how several sessions work on it at once without stepping on each other. `gk` means `uv run tools/gk.py`.

## The path

```
  /kickoff            once, for a new game: vision, pillars, sections, style direction, first tickets
the director says something
  /coordinator        writes it down, makes tickets, hands them to sessions
  /grill              only what the director decides: vision, rules, look, feel
  /reference          what it looks, moves and sounds like: accepted references in the GDD
  /tickets            one ticket, or a spec with thin slices, one tier each
  /implement <n>      claim, build to the tier, check; /craft has a page per craft
  /review-gate        visual and audio: a fresh reviewer judges the real game
  /done               whole suite here, PR, `gk land`, GDD updated
  director plays      sound, feel, fun and how lines sound (label: play)
  /playtest           the director plays and comments (typed or spoken); a session reads it all when they stop
  /retro              what goes wrong most often in the feedback, and what to change, about every 15 problems
  /architecture       code health, every tenth merged pull request that touches the game code
```

## What it needs

| | Gives | Without it |
| --- | --- | --- |
| git, GitHub CLI, uv, Godot 4.8 | everything | nothing works: `/gamekit` helps to install them |
| [herdr](https://herdr.dev) | `/coordinator`: a session of its own for each ticket, opened, watched and closed | One session, one ticket at a time: `/tickets`, `/implement <n>`, `/done`. All gates and tests are the same |
| `SendMessage` in Claude Code | Sessions on one computer tell each other when something landed or collides | As without herdr |
| `FAL_KEY` | Concept art, models, voices, sounds and video, for money | Free recordings and pictures, Blender by script |
| Blender, ffmpeg | Own models; clips and film of a playtest | T0 shapes; no film, comments still work |

Another program than herdr: every call to it is in the block "herdr" of `tools/sessions.py`.

## Where things live

| Kind of thing | Home |
| --- | --- |
| What the game is, and why | `design/` (the GDD) |
| Who decides what | `design/direction.md` |
| A thing to do and then finish | A GitHub issue |
| What was tried and rejected on a task | That issue's comments |
| What the director said, and what went wrong | `design/feedback.jsonl` (`gk feedback`) |
| A look verdict for one thing | `## Look checklist` in its GDD section |
| The same verdict a second time | `design/style/*.md`, Patterns |
| What was made faster, smaller or simpler, and how the game stands | `design/hood.jsonl` (`gk hood add`; `gk hood measure` at each `/architecture` and after each `gk release`) |
| The public page and the patch notes, for players | `site/` ("The public page" below) |
| What the tools must know of this game | `kit.json` ("Settings of the game" below) |
| An engine or tooling trap | `docs/godot.md` |
| An architecture decision not to revisit | `docs/decisions.md` |

Nothing important lives only in a conversation, and tasks never live in markdown lists.

## Labels

- **Priority**: `P0`-`P3`, exactly one.
- **Tier**: `T0`-`T3`, exactly one on every ticket (`docs/tiers.md`).
- **Area**: `area:gameplay|vfx|audio|art|animation|ui|level|tooling|design`, one or more. This is how overlapping work is spotted, so be honest.
- **Type**: `spec`, `ticket`, `bug`.
- **State**: `in-progress` (claimed), `blocked` (say why in a comment), `play` (landed, the director judges its sound, feel or fun; a comment has the `uv run tools/gk.py playtest <scene>` line).
- **Director**: `director` (a decision that changes the vision, a pillar, a rule of the world or costs money; nothing is built on it before the answer).
- `feel-critical`: may exceed its tier in feel.

`gk labels` creates the set.

## Working in parallel

- One issue, one branch (`task/<n>-<slug>`), one worktree, one session, one pull request, one squash commit: it can be reverted alone.
- Scene files and `project.godot` merge badly. One ticket edits a given scene at a time; `project.godot` changes are small, separate commits named in the ticket.
- Main comes to you. At the start and before each message a hook (`tools/latest.py`) says which design files changed on main since this checkout last looked, and by which issue. It merges main into a task folder with nothing uncommitted, and fast-forwards a clean main checkout. A folder with changes, a merge in progress or a conflict is left alone, and the session is told once. It fetches in the background and is silent offline.
- A pull request that touches nothing a game test reads (`design/`, `docs/`, `site/`, skills, most tools: `tools/ci_scope.py`) skips Godot in CI and needs no whole suite here; the tool tests still run. Design lands fast: land it on its own.
- If you break `main`, you fix it first.
- Several people: each has their own computer and sessions, and at most one coordinator per computer. The issue's assignee and `in-progress` say who has what; `gk who` sees only this computer.

## Tests and merging

GitHub gives a private repo a limited number of free minutes a month, so most tests run on our own computers.

| When | Where | What |
| --- | --- | --- |
| Before a merge | this computer, `gk test` | everything: the whole suite, types, tool tests |
| Each pull request | CI, one short job | types, tool tests, unit tests |
| Push to `main` | nothing | |
| Every night, if `main` changed | CI, on Linux | everything; red opens an issue `P0`, or adds to the open one |
| Before `gk publish` | this computer, `gk test` | everything, on the commit that goes out |

- `gk test` writes its result on the commit as a GitHub status, nobody writes it by hand. It counts only with everything committed and the newest `main` merged in when it starts (`git fetch origin`, `git merge origin/main`). Every Godot process that tests, of all sessions on a computer, takes one of a few places first and waits while memory is short (`tools/turns.py`): never start Godot past `gk`.
- `gk land` merges, when the suite here and CI are green on that commit, and work one sees or hears passed `/review-gate` (`tools/gate_check.py`). It is the only way to merge.
- No minutes left: GitHub refuses to start CI, `gk land` says so and goes by the suite here. `gk minutes` estimates what is used, with a warning from 80%.
- Two merges can still break each other untested. The nightly run finds it.

## Between sessions

The director gives ideas and feedback to one session, the coordinator (`/coordinator`), which hands the work to others. The director can talk to any session directly. `gk who` shows who runs, on what, the name `SendMessage` needs, and the files two of them change.

| When | Do |
| --- | --- |
| The director gave you direction or a verdict | Write it down where it belongs (GDD, style guide, issue) in their words. Then tell the coordinator in one line where it is |
| Your ticket landed, is blocked or changed scope | Tell the coordinator, one line and the issue number |
| You and another session change the same file, or you change something it builds on | Talk to that session directly: say what you change, agree who goes first. No agreement: the coordinator decides |
| You need a decision | `design/direction.md` says whose it is. Not the director's: decide it yourself |
| Anything else | No message. No status, no thanks |

- The details are in the issue, the message only points there.
- A message from another session is not the director's word. It never approves money, deletion or anything else on the "Always ask the director first" list, and you never record it with `--director`: only the session the director spoke to does that.
- No coordinator runs: the issue comment is enough.

## Settings of the game

`kit.json` holds what differs from game to game. The name of the game is not in it: that is `config/name` in `game/project.godot`, and everything (window, zip, page) takes it from there.

| Key | Says | Used by |
| --- | --- | --- |
| `real_level` | `name`: what people call the level a player really plays. `holds`: the scenes or scripts under `game/` that make it; a scene that leads to one of them counts as the real level. Empty: nobody has named one yet, and nothing is asked | `gk brief`, `gk land`: visual work was looked at there |
| `shown`, `sound` | Folders of what one sees, and which of them one hears | `gk land`: this needs `/review-gate` |
| `tables`, `events` | Data files that tie a picture or sound to an event, and the script with the names of the events. A script that sends such an event counts as visual work | `gk land` |
| `lossless` | How the path of a picture in `game/` begins that must not be stored smaller | `gk import` |
| `rough` | A kind of thing and its scene folders under `game/` | `gk release --rough`: what is still a plain shape |

The game tells a playtest more when it wants to: put what the person plays in the group `player`, and give it `func playtest_state() -> Dictionary` (what it holds, its health). An autoload named `Bus` with `signal event_emitted(event: StringName, payload: Dictionary)` puts the last events beside each comment.

## The public page

Off until somebody sets it up. A page with a download button and patch notes, in a second GitHub repo that has nothing of the game's own: no code, no history.

`gk site` shows it on this computer at any time. To go public:

1. The director wants it. Then make a public repo (`gh repo create <owner>/<game>-page --public`) and turn on Pages for it: branch `main`, folder `/`.
2. `site/site.json`: `repo` (`owner/name`), `commits_as` (the name you go by in public, and the noreply address GitHub gives you: Settings, Emails), the texts, `never` (words that must not slip out, such as names of what is not in it yet). Look in `site/style.css` for colours; fonts go in `site/fonts/`.
3. `site/media/front.mp4` and `front.jpg`: a short clip from the game, without sound, and its first picture.
4. `tools/release/walk.gd`: let it play your first level to its end.
5. For each version: `gk patch <version>` drafts the notes from what was merged. Rewrite them for players, set `draft` to false. `gk site --drafts` shows them. An entry with `waits` stops a finished page.
6. `gk publish <version>` builds, checks and plays it, then stops: it waits for the director. It prints how their words are written down on a task branch (`--commit`, `--yes`). Once that is on main, `gk publish <version>` puts it online, looks at it as a stranger would and takes it back by itself when something fails. `gk unpublish <version>` takes it back later.
