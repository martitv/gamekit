---
name: grill
description: "Question the user about a plan or design in rounds until you share one understanding. Default writes decisions to the GDD and glossary; --no-gdd writes nothing. Use before /to-spec, or on \"grill me\". Usage: /grill [--no-gdd] <topic>"
argument-hint: "[--no-gdd] <topic>"
---

Map the plan as a design tree: each decision branches into its dependent decisions.

| Mode | Writes |
| --- | --- |
| default | Decisions to `design/` when made |
| `--no-gdd` | Nothing. For tooling, workflow and one-off decisions |

Too big for one session: stop and suggest `/wayfinder`.

## GDD mode: before round 1

Read `design/GDD.md`, `design/ubiquitous-language.md` and the sections the topic touches. No section: make one from `design/sections/_template.md`, status `Idea`.

## Rounds

The frontier is each decision whose prerequisites are settled.

1. Ask the full frontier as numbered questions, each with your recommended answer. Plain text, not the AskUserQuestion tool.
2. Collect answers in any order, across messages. After each message, reply only with a one-line reading per answer and the open numbers ("Still open: 3, 5"). Do not act yet.
3. An answer can make an open question moot or change it. Say so; drop or restate it. A parked question is closed.
4. All questions answered, moot or parked: process the answers, find the new frontier, ask the next round.

## Rules

- Find facts in the code, GDD and glossary yourself. Do not ask them.
- Decisions belong to the user. Never answer one for them, also when another skill runs this one.
- Do not start the plan before the gate.

GDD mode also:

- Name decisions that conflict with a pillar.
- Question terms that differ from the glossary. Propose and confirm exact terms.
- Test boundaries with concrete play moments.
- Name contradictions between GDD and code.
- Ask what it looks, sounds and feels like, with an example. "Like X in game Y" becomes `uv run tools/gk.py ref add <section> <id> <url> --caption "..."`. Note where `/reference` is needed.
- Ask if it is feel-critical. Only mechanics the game needs to live get `feel_critical: true`.
- Update glossary and section file as each decision closes. Advance section `status` when it qualifies.

## Gate

The frontier is empty and the user confirms shared understanding.

## Output

Next: `/to-spec` in the same context. If the feature is visual with no accepted reference, `/reference` first.
