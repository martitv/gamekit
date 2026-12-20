---
name: grill
description: Grill the user about a plan or design until shared understanding, one round of questions at a time. Default mode lands decisions in the GDD and glossary; the front door for feature work, run before /to-spec. `--no-gdd` is stateless (tooling, workflow, one-off decisions). Use when the user wants to stress-test a plan or design, or says "grill me".
argument-hint: "[--no-gdd] <topic>"
---

Map the plan as a **design tree**: each decision branches into the decisions that depend on it.

## Modes

- **Default (GDD):** decisions land in `design/` as they are made.
- **`--no-gdd`:** no glossary or GDD edits. For tooling, workflow and one-off decisions.

Too big for one session: stop and suggest `/wayfinder`.

## Rounds

The **frontier** is every decision whose prerequisites are settled. A question that depends on another open question waits for a later round.

1. Ask the whole frontier at once: numbered questions, each with your recommended answer. Plain text, never the AskUserQuestion tool.
2. Collect until the round closes. The user may answer in any order, across messages. After each message reply only with a one-line interpretation per answer and the open numbers ("Still open: 3, 5"). No follow-ups, no acting on answers yet.
3. An answer may moot or reshape an open question: say so and drop or restate it. A parked question counts as closed.
4. When every question is answered, mooted or parked, process the answers, recompute the frontier, ask the next round.

## Rules

- **Facts vs decisions.** Facts in the code, GDD or glossary are yours to find; never ask them. Decisions are the user's; never answer one for them, even when another skill runs this one.
- Done when the frontier is empty and the user confirms shared understanding. Do not enact the plan before that.

## GDD mode

Before the first question: read `design/GDD.md`, `design/ubiquitous-language.md` and the sections the topic touches. No section yet: create it from `design/sections/_template.md` with status `Idea`. Use canonical terms.

During the session:

- Call out decisions that fight a pillar in `design/GDD.md`.
- Question terms used differently from the glossary; propose precise terms and confirm them.
- Test boundaries with concrete play moments.
- Surface contradictions between GDD and code.
- Ask what it looks, sounds and feels like, and for an example. "Like X in game Y" becomes `uv run tools/gk.py ref add <section> <id> <url> --caption "..."`. Note where a `/reference` pass is needed.
- Ask whether it is feel-critical. Only mechanics the game dies without get `feel_critical: true`.
- Update the glossary and section file when each decision resolves. Advance the section `status` when it earns it.

When done: `/to-spec` in the same context, or `/reference` first if the feature is visual and has no accepted reference.
