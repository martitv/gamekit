---
title: Direction
---

# Who decides what

The director holds the vision and judges what only a person at the game can: how it sounds, how it feels, whether it is fun, whether what people say sounds like people. AI does the rest and lands it. Anything landed can be reverted, so nothing waits for a yes.

The director is: **(name or GitHub login; several people: who has the last word on what)**

| | Decides | How |
| --- | --- | --- |
| Vision, pillars, rules of the world | Director | A change is proposed as an issue labelled `director`. Nothing is built on it before the answer |
| The look of a craft or the whole game | Director agrees the direction: concept art and a few style rules | After that AI picks, judges and lands every single thing |
| Sound, game feel, fun, how written lines sound | Director, by playing: all of it is said in the game (`gk playtest`), nothing on the GDD page | AI builds it, checks what can be measured, lands its best take, labels the issue `play` and says "nobody has listened to this" |
| Design details: numbers, layouts, items, UI | AI, inside the rules | Written in the GDD section with `(AI, YYYY-MM-DD, #issue)` and the reason |
| Code, tests, structure, tools, merging | AI | Green tests (`gk land`) and the gates |

The director is asked before a big new feature starts (`/grill`) and speaks up while playing. In between nobody asks for input: AI decides from what is written here and in the GDD.

## What AI cannot judge

It cannot hear, and it cannot tell whether a line is what a person would say. It can measure a sound (present, length, clipping) and check a text against the rules; that is not a verdict. Such work may land, but it says so until a person has heard or read it, and it is never called good, finished or accepted before that.

## What to follow

- Vision, pillars, rules of the world, Not this game: `GDD.md`
- The look and sound: `style/master.md`, then the guide of the craft
- What a thing must look like: its accepted references and `## Look checklist`

A director verdict beats a style rule, a style rule beats a reference, a reference beats AI taste.
If two of them contradict each other, the newest director verdict wins and the older line is rewritten.

## Always ask the director first

- Anything that costs money, beyond what "Paid generation" below allows: a service, a subscription, a purchase.
- Sending the director's voice, recordings or personal data to an outside service.
- Deleting work that is in no commit, or work of another session.
- A change to the vision, a pillar or a rule of the world.
- Putting a version of the game online for others. Each version, before it is public.

This list is no reason to stop: take the way that needs none of it.

## Paid generation

**(Not decided yet. Until it is, nothing paid is made. `/kickoff` asks: may AI use fal.ai for pictures, models, voices, sounds and video; ask for each batch or not; how much on one ticket before it stops and asks.)**

- What always holds: look up the price first, 3-4 candidates at a time, no second submit of a slow job, the cost written on the ticket. `gk cost` adds it all up. It gets dearer without getting better: stop, say what you have and what more would cost.
- Models above T0 start with a drawing that is not a render of our own model, whatever the way after it. `gk land` refuses one without.
- Not covered by any yes: imitating a real person's voice, a model whose page does not allow commercial use.

## Versions

A release with something new to try is the next minor: 0.1, 0.2, 0.3. A patch number (0.2.1) only mends what is broken in a release that is out. 1.0 is the director's call.

## The vision gets clear by playing

The director often knows what is right only after seeing it in the game. So get a rough version into the real game early, rather than asking questions about something nobody has seen. When two directions are both reasonable, build the one that fits the rules best and say what the other one was.

## Every verdict becomes a rule

A verdict or veto from the director is written down the same day, with their words, where the next session will read it (`gdd` skill, "Verdicts"). The director says a thing once.
A veto means: revert or redo it, write down why, look for the same mistake elsewhere.
