---
name: playtest
description: "The director plays and comments, typed or spoken, on anything: sound, feel, fun, look, bugs. It is only gathered while they play. When they stop, a session reads all of it together, asks about what is unclear, acts and logs what went wrong. Use when the director wants to playtest, is playing now, or has just played. Usage: /playtest [scene]"
argument-hint: "[scene]"
---

`gk` = `uv run tools/gk.py`. All the director's feedback on the game comes this way, sound and music too, not through the GDD page. Recordings and voice stay on this computer, in `.gk/playtest/<time>/` of the main checkout. Only words go in git.

## While they play

The director runs `gk playtest [scene]` themselves, from the main checkout. In the game:

- **F11**: a line to type in. The world stands still while they type. Enter saves, Esc drops it.
- **F12** held, or a tap to start and the next one to stop: the microphone is open only while the game says `MIC OPEN`. A talk in which nobody spoke is no comment (`left out` in the list, the recording stays in `talk/`); in doubt it is one. The words are written down on this computer. The first run downloads the speech model once. `--model base.en` is faster, `medium.en` hears better.
- The same with the mouse: the buttons **Write** and **Talk** in the top right corner. A click starts the talk, the next one ends it; the button shows whether the microphone is open.
- The film is of the game window only, with the game's own sound. `--no-record` turns it off, `--no-mic` the talk key.

`PLAYTEST STOPPED` in their terminal, or `did not start` from `wait`: the game's side was broken, nothing was lost. Fix the error it prints at once, they are waiting.

Run `gk playtest wait` in the background and end your turn: it ends when they stop, with all comments. Until then do nothing with the comments: no fix, no issue, no rule, no message. A later one can change what an earlier one meant. The tools refuse too.

## When they stop

1. **Read all of it first.** `gk playtest show <id>` for every comment: the words, what the game knew, the sounds heard with their files, a still, a clip with sound of the 10 seconds before (`--seconds`) and a sheet of six frames. Read the still and the sheet. An older playtest with comments left: `gk playtest open`.
2. **Group.** Comments about the same thing are one thing. Two that contradict: the later one counts, unless it is about something else. Look for the one cause behind several.
3. **Ask once.** Everything that is incomplete or can mean two things, in one message, each with what you saw and your best guess. Nothing unclear: say in a few lines what you understood, and go on.
4. **Trace** everything they dislike about how a thing looks, moves or sounds, before you change it: `gk trace <asset file>` (or a reference id, or the thing). It prints what the asset was made from, first link first, who judged each and why.
   - Open the pictures of the chain side by side with the still from the playtest, in order. The first one that has the fault is where it went wrong. No link has it: the asset (`build`) or how the game shows it (`game`) has.
   - Fix it there, not at the end. A bad reference: `gk ref set <ledger> <id> rejected --director --reason "<their words>"`, a new one through `/reference`, then what was made from it again. `gk trace` lists what else came from it: look whether that has the same fault, and say so.
   - The reference is right by itself but the wrong thing to have asked for: the guide or Look checklist is the fault (`direction`).
   - No reference in the asset's `CREDITS.md` line: find it, and add its id there.
5. **Act.** A verdict on look, sound or feel goes in its guide or Look checklist (`gdd` skill, "Verdicts"). Work and bugs become issues (`/tickets`), with the scene, the moment and the sound file in them. What the issue labelled `play` asked is answered: close it, or say in it what is left.
6. **Log.** `gk playtest close <id...> --about <thing> --kind <k> --cause <c> --caught <step> --note "<why>"` with `--guide <file>`, `--issue <n>` or `--answer "<text>"`. For a look, motion or sound also `--step <first wrong link> --source <id or file>`. Several ids that are one thing go in one call. It writes `design/feedback.jsonl`: commit it with the guides, in a pull request of its own.
7. Take off the list what they have now seen: each open issue labelled `play` whose scene or place they played after it landed. Something was said: close it with where that goes on. Nothing was said: close it as played without a complaint, in those words, not as liked. Then `gk gdd build`: the page does not follow by itself.
8. `gk playtest open` is empty. Report in one short list what became of each thing. `gk feedback` says whether a retrospective is due: then `/retro`.

## The cause

The log is only worth something when it is honest. Look up how the thing came to be before you choose: its issue, pull request, review rounds, the guide of that day.

- `good`, `idea`: nothing went wrong. Log praise too: it says what to keep.
- `not-asked`, `not-written`, `not-followed`: the director's word did not reach the work.
- `not-checked`: nobody looked or listened in the real game. `misjudged`: somebody did, and passed it.
- `vision`: it became clear by playing. `tuning`: only playing could show it. Not a way out: a rule or gate that could have caught it means another cause.
- `bug`: it does not do what the design says.
- `--caught`: the first step that should have stopped it. `play` only if none could.

What the director says outside a playtest (in a chat, a veto) goes in the same log: `gk feedback add "<words>" ...`.

## Gotchas

- "That sound" is nearly always the last ones in the list of `show`. Find who plays it: `grep -rn <file> game/data game/scripts`. `cues.tres::r_w_spark` is the id `r_w_spark` in that table: a random pick of the files listed there. A music track or loop says `still playing`.
- The words heard can be wrong. The clip has only the game's sound; the voice is `talk/<id>.wav`. Not sure: ask. Then `--words "<what they said>"`.
- `gk playtest frames` shows frame times. `gk playtest --bench 6 --vsync-off` measures what the film costs.
- Test the tools with `--fake-mic <wav>` and `-- --gk-playtest-drive` (made-up key presses). Never open the director's microphone yourself.
