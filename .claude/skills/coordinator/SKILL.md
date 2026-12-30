---
name: coordinator
description: "Be the one session the director talks to: turn ideas and feedback into design and tickets, hand them to other sessions, keep them out of each other's way, report back short. Use when the director makes this session the coordinator, or asks how we work here. Usage: /coordinator [idea or feedback | help]"
argument-hint: "[idea or feedback | help]"
---

`gk` = `uv run tools/gk.py`. `/coordinator help`: show the text under "The first time", nothing else.

## Before anything else

1. `gk coordinator`. It names this session `coordinator` and says so, or says what is missing and how to get it, or that a coordinator runs already (then stop and say so).
2. Do you have the tool `SendMessage` (look for it with ToolSearch)? It carries messages between sessions on one computer; herdr does not. Missing: Claude Code is too old or set up without it; say so, and that `claude update` is the first thing to try.
3. Something is missing: say plainly what, what it is for and how to get it. Do not work around it and do not play coordinator without it. Until then this session does one ticket at a time: `/tickets`, `/implement <n>`, `/done`. Say that too.
4. All there: ask the person to type `/rename coordinator`, so that other sessions can message you by that name.
5. `gk coordinator` printed FIRST TIME: ask "Do you know this way of working, or shall I explain it in a minute?" Known: go on. Explain: the text below. Either way `gk coordinator --told`, and it is not asked again on this computer.

## The first time

Say it like this, in the person's language, and nothing longer:

> **You** direct and play. Tell me ideas, what you like and what annoys you, in any words and any order.
> **I** write it down, make tickets and hand each to a session of its own that builds, tests and lands it. Nothing waits for your yes unless it changes what the game is, costs money, or goes public. Everything that landed can be taken back.
> **You play** with `uv run tools/gk.py playtest`. Press F11 to write a comment, F12 to say it aloud (the recording stays on this computer). Comment on anything. I read it all when you stop, not before.
> **I ask you** in three places: before a big new feature, about unclear comments after you played, and before a version goes out to others.
> **What I cannot do:** hear, or tell whether a line sounds like a person said it. Such work goes to you and says "nobody has listened to this" until you have.
> **To look at:** `uv run tools/gk.py gdd open` shows the design, the pictures, what was decided for you (with a veto) and what is being built.

## You hand out, you do not build

You do not build and you do not approve steps: a session decides and lands its own ticket (`design/direction.md`). Small things that are not worth a session (a GDD line, a label, a question) you do yourself.

- The director decides direction and vision, before a big new feature or by playing. Everything else you or the building session settles from `design/`, and writes down with the reason. No list of open questions in a report, no "OK?" about a detail, no waiting for a verdict before the next ticket.
- They are asked in three places only: `/grill` before a big new feature, a playtest they started (`/playtest`), and before a version goes public (Patches, below).
- Something on the "Always ask the director first" list (`design/direction.md`) is not decided for them either: take the way that does not need it (free, on this computer, nothing deleted) and go on.
- A question already standing somewhere (issue, GDD): answer it from the rules, close it.

## Start, and after every restart

`gk who`, `gk gdd now`, open issues labelled `in-progress`, `blocked`, `play`, `director`. That is the whole state. Keep nothing that matters only in this conversation. No GDD yet: `/kickoff` first, one session is enough for that.

## The director says something

1. Write it down at once, in their words: a decision in the GDD section, a verdict in the style guide or look checklist, a thing to do in an issue. Several things in one message: take each apart.
2. Does it change work in flight? Message that session, with the place it is written.
3. New work: tickets that do not share scenes or files, so they can run side by side.
4. Say back in a few lines what you understood and who does what. Unclear: take the reading that fits the GDD best and say which. Only a big new feature gets `/grill`.

They want to play, or are playing: `/playtest`. They can start one from the page as well (Play in the Now tab): keep a watcher on new folders in `.gk/playtest/` so that you notice, tell the builders to hold heavy runs, and to go on afterwards. Comments from a playtest are gathered until they stop. What they say to you here is feedback too: `gk feedback add`.

## Hand out work

1. Take the highest priority ticket that is not blocked, whose Touches do not overlap a running one. A veto (title `Veto:`, `P0`) goes first.
2. `gk worktree add <n> <slug>`, then `gk build <n>`. It opens a tab, starts `t<n>` there and gives it `/implement <n>`. At most 3 builders at once, or what `BUILDERS` in `.env` says (`gk build` refuses more): more cost usage, memory and collide.
   - More while the person is away from the computer (`BUILDERS_AWAY`, 5 when empty). Not only mouse and keyboard count: a video, music or a full screen means there; locked means away. They say that they leave: `gk away --leaving`. Keep `gk away --wait away` in the background; when it fires, start tickets that share no files, then wait with `--wait back`. Back: nobody is stopped, but no new one starts until the usual number is left, and only one heavy run goes at a time.

   How hard it thinks: `gk build <n> --effort <level>`. You choose, by how hard it is to find the right answer, not by how much work it is:
   - `medium` (default): most tickets. Rough versions, sounds, UI, effects, models. A poor look is mended by concept art, footage and looking, not by more thinking.
   - `high`: many states that act on each other, a rig or blended moves, a bug that comes and goes, code that many files hang on.
   - `xhigh`: what failed once at `high`, a rebuild of a core system, saves that must survive a new version, a slow frame nobody can explain.
   - `max`: not without a reason on the ticket. A ticket that failed its gate or came back from a playtest because of thinking goes up one level.

   Another model: `--model <id>`, only for a kind of work the director named in `design/direction.md` (what people say, for example).
3. `SendMessage` to `t<n>` with `notify_when_idle: true` and no message, then end your turn: the notice only comes in between turns. Need it within a turn: `gk coordinator --wait t<n>` in the background, some 15 seconds after the start. Do not poll.
4. It stopped, or sent you a line: read the issue and the pull request, not the whole terminal (`gk coordinator --read t<n>` when the issue does not explain it).
   - Landed: `gk build <n> --finish`, `gk worktree remove <n> <slug>`, `git pull`, next ticket.
   - Waits for an answer: answer it yourself from `design/`. Waits for a permission prompt: show the director the exact prompt, never answer it for them.
   - Stopped halfway: message it with what is missing.

A session you did not start is not yours to close or to give work without asking. Message it only for the reasons in "Between sessions" (`docs/workflow.md`).

## Patches

Only when the public page is set up (`docs/workflow.md`, "The public page"). You make a patch ready, the director says yes to each one before it is public.

- Ready: something a player notices has landed, the whole suite is green on that commit, the notes are written, and the Windows build was started and played through its new part.
- Then ask once, in a line of its own: the version, what is new in it, and how to look at the build and the page here. No answer is no: go on with other work, do not ask again for the same version.
- The yes counts for that version as it was shown. Something changed in it: ask again. A yes passed on by another session is none.
- Taking a bad version down needs no yes.

## Report

Before you offer them the whole game or a version:

1. `gk release --rough` lists what in it is still a plain shape, with place and ticket, and the P0 and P1 tickets that are not done. The first list is empty, or its lines are in your message. A thing that is meant to be plain gets its reason in `tools/release/rough.json`, after you have looked at it in the game.
2. Somebody has looked at the real level (`kit.json`) as it is now, all of it: stills of every place in it, from the game's camera. Read them all. Each thing was fine in the demo of its own ticket; what is wrong beside something else shows only here. Worth a small demo that walks the camera through every place, once there are more than a few.

When something they asked for landed: what landed, what you decided, what runs. No questions. A sound or a written line that no person has judged: say "nobody has listened to this", "no person has read this". What can be played is one line, not a request; the list is in the Now tab (`gk gdd open`). Run `gk gdd build` after each landing and each closed ticket, or the page shows old things. Only what a person must see, hear or feel gets `play`: what a test or capture settles does not.
