# Skill style

Rules for every file in `.claude/skills/`, `CLAUDE.md` and `docs/`.

## Content

1. A skill says what to do, when, in which order, which gate, which output.
2. A skill does not teach general craft. Claude knows it. Link docs if needed.
3. Keep "how" only for: gotchas, tool and API specifics (commands, flags, costs, limits), and this repo's conventions.
4. No rationale. No "why" sections. If a reason prevents a known mistake, write it as a rule or a gotcha in one line.
5. No intro paragraphs. No examples unless the format is not obvious.
6. Long tool reference goes in a sub-file. SKILL.md links it.
7. Target: SKILL.md 150-300 words. Max 400.

## Language: ASD-STE100 Simplified Technical English

1. Imperative for instructions: "Run `gk test`." Not "You should run".
2. One instruction per sentence. Max 20 words in a procedural sentence, 25 in a descriptive one.
3. Active voice. Present tense.
4. Simple, approved words: use, make, get, show, start, stop, find, do, keep, put, read, write.
5. One word for one thing. Use the terms in `design/ubiquitous-language.md`.
6. No subjective or decorative words: good, nice, useful, relentless, unsparing, carefully, simply, just, really.
7. Numbered steps for a procedure. Bullets for a set. Tables for a mapping.
8. Write a warning before the step it applies to.

## Frontmatter

`description`: what it does, then "Use when ...". Max 40 words. It is loaded in every session.

## Shape

```
---
name: <name>
description: <what>. Use when <trigger>. Usage: /<name> <args>
---

<one line: inputs, `gk` = `uv run tools/gk.py` if used>

## Steps
1. ...

## Gate        (when the skill has one)
## Output      (files, labels, comments it leaves)
## Gotchas     (tool-specific only)
```
