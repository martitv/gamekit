---
name: grill
description: "Question the director about a design or plan in rounds until you share one understanding; decisions land in the GDD. Only for what is theirs to decide. Usage: /grill [--no-gdd] <topic>"
argument-hint: "[--no-gdd] <topic>"
---

Read the sections the topic touches, `design/GDD.md` and `design/ubiquitous-language.md` first. No section yet: make one from `design/sections/_template.md`, status `Idea`. `--no-gdd` (tooling, workflow) writes nothing.

Ask only what `design/direction.md` gives the director: vision, pillars, rules of the world, the look of a craft, how something should feel. Everything else you decide and write down with the reason. Never answer one of theirs for them.

## Rounds

1. Ask every question whose prerequisites are settled, numbered, each with your recommended answer. Plain text, not AskUserQuestion: they answer in any order, over several messages.
2. After each message: one line per answer on how you read it, and the open numbers ("Still open: 3, 5"). Do not act yet. Say when an answer makes another question moot.
3. All answered or parked: write the decisions into the section and glossary, then ask what they opened up.

The vision often gets clear only in the game. When talk does not settle a question, build the rough version (`/implement`, demo variants) instead of asking again.

While you ask: name conflicts with a pillar, with the glossary and between GDD and code. Ask what it looks, sounds and feels like; "like X in game Y" becomes `gk ref add <section> <id> <url> --kind inspiration --caption "<what to take>"`. Only mechanics the game needs to live get `feel_critical: true`.

Done when nothing of theirs is open and they confirm. Then `/tickets`.
