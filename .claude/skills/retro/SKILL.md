---
name: retro
description: "Retrospective on the director's feedback: count what goes wrong most often, find why, and change the rule, gate or tool behind it. Run it yourself when `gk feedback` says one is due, or when asked where things go wrong. Usage: /retro"
---

`gk` = `uv run tools/gk.py`. Goal: the director says a kind of thing less often. One cause per retrospective.

1. `gk feedback`: the counts since the last retrospective, and whether what was changed then helped. It did not: that one goes first, and its change is undone or replaced.
2. `gk feedback list --cause <the most frequent>`. Read the issues, pull requests and review rounds behind each line. The logged cause can be wrong: count again by what you find, and say so.
3. **What do they share?** One craft, one step (`WENT WRONG IN`: mostly `reference` means the choice of pictures is weak, `build` that we do not follow them), one reference that several things were made from (`gk trace`), one missing question, one file nobody reads. Fewer than three that share something: nothing to fix yet. Say that, and stop.
4. **Change one thing**, the first of these that can work:
   1. a check a machine does (a test, a tool that refuses)
   2. a step or question in the skill or gate that let it through
   3. a line in a guide

   Another line of text is the weakest: the cause `not-followed` is never fixed by one. Rewrite or delete an old line rather than adding one.
5. Try it on two of the cases: would it have caught them? If not, go back to 4.
6. `gk feedback retro --cause <c> --changed "<what is different now>" --issue <n>`, then `/done`.

Report in a few lines: what goes wrong most often with its count, why, what is different now, whether the last change helped.

A change to who decides what (`design/direction.md`) is the director's.
