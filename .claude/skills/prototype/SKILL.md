---
name: prototype
description: "Answer one design or feel question with the smallest runnable thing - a demo scene with variants for feel, a throwaway script for logic. Use when talk cannot settle a decision, before specs exist for it."
---

`gk` = `uv run tools/gk.py`.

| Question | Build |
| --- | --- |
| Does this mechanic feel right? Which one is better? | Demo scene (`/demo`), candidates as variants, tunables as tweaks |
| Does this rule or system work? | Headless script or GUT test that plays it and prints the numbers |
| Does this look work in engine? | Demo scene at gameplay distance, compared to the reference with `gk capture` |

## Steps

1. Write the question in one line and the result that means yes or no. If you cannot, stop: it is not a prototype.
2. Build it at T0: cubes, capsules, flat colours.
3. Hard-code, skip menus, fake data as needed. Do not fake the thing under judgment.
4. `gk run demo/<scene>.tscn`. Ask the human the question. Their answer is the result.

## Output

- The answer in its home: GDD section (design decision), look checklist or style guide pattern (look verdict), issue thread (other).
- Keep tuned values saved from the tweak panel.
- Keep a feel demo that stays useful as a demo scene. Delete the rest. Build the real version through `/to-spec` and `/implement`. Do not grow the prototype.
