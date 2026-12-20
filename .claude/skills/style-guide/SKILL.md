---
name: style-guide
description: "Read the style guides before visual or audio work, and add a pattern when the same look, sound or feel verdict comes up a second time. Use before art, VFX, animation, UI or audio work, and after a human verdict with a reason."
---

Guides: `design/style/master.md` (all crafts), `vfx.md`, `audio.md`, `animation.md`, `ui.md`, `environment.md`. A guide is a short guide, not a rule book. It grows from verdicts.

## Read

1. Before visual or audio work, read `master.md` and the sub-guide for the craft.
2. Give both files to any agent you start for that work. Do not restate them in your words.

## Add a verdict

1. Find where the verdict lives now:

   | Verdict | Put it in |
   | --- | --- |
   | First time | The thing's `## Look checklist` in its GDD section (`/reference`) |
   | Second time, other thing | A pattern in the narrowest guide |
   | A one-time change ("make this smaller") | The issue thread |

2. To find a repeat, search the look checklists (`design/sections/*.md`) and the rejection reasons (`design/refs/*.jsonl`).
3. Write a pattern as one line under `## Patterns`, newest last:
   `- <pattern> (<github login>, YYYY-MM-DD, #<issue>)`
4. A pattern is one checkable statement. Use a number or a reference id when possible.
5. Use `master.md` only when the pattern applies to more than one craft.
6. If a reference shows the pattern: `gk ref add style-<guide> <id> <file> --state accepted --caption "<what it shows>"`.
7. If a new pattern contradicts an old one, ask which stays. Rewrite the old line. Do not keep both.

## Direction

Max 5 lines per guide. Point at accepted references in the `style-<guide>` ledger. No adjectives without a reference.

## Gate

Keep each guide under 40 lines. When a guide gets longer, merge or delete patterns with the person.
