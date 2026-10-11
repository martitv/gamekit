---
name: style-guide
description: Record a look, sound or feel verdict as a ruling in the right style guide so no session repeats the mistake, and read the guides before any art, VFX, animation, UI or audio work. Use when a human accepts or rejects something for a reason that will apply again.
---

The style guides in `design/style/` are how taste survives between sessions and between people. `master.md` holds the overall direction; `vfx.md`, `audio.md`, `animation.md`, `ui.md` and `environment.md` hold what is specific to each craft.

## Reading

Before visual or audio work, read `master.md` and the matching sub-guide in full, rulings included. Pass them to any agent you spawn for that work instead of restating style in your own words.

## Recording a ruling

A ruling is a verdict that will matter again. "Make this fireball smaller" is a task. "Projectiles are never wider than the caster's torso" is a ruling.

1. Phrase it as a checkable rule, not a preference. Include the number if there is one.
2. Pick the narrowest guide that covers it; `master.md` only when it spans crafts.
3. Append one line under `## Rulings`, newest last:
   `- <rule> (<github login>, YYYY-MM-DD, #<issue>)`
4. If a reference shows it, attach it: `uv run tools/gk.py ref add style-<guide> <id> <file> --state accepted --caption "<what it shows>"`.
5. If the new ruling contradicts an older one, do not keep both: ask which wins, then strike the loser by rewriting the line, not by adding a third.

Conventions (palette, scale, timing ranges, file formats, naming) go under `## Conventions` and are edited in place as they firm up.

Rulings are short. The story of how the verdict was reached belongs in the issue thread.
