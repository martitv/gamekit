---
name: prototype
description: Answer one design or feel question with the smallest runnable thing - a demo scene with variants and sliders for feel, a throwaway script for logic. Use when a decision cannot be settled by talking, before specs and tickets exist for it.
---

A prototype exists to answer a question. State the question first, in one line, and what result would mean yes or no. If you cannot, it is not a prototype, it is unplanned implementation.

| Question | Build |
| --- | --- |
| Does this mechanic feel right? Which of these is better? | A demo scene (`/demo`) with the candidates as variants and the tunables as tweaks |
| Does this rule or system work out? | A headless script or a GUT test that plays it through and prints the numbers |
| Will this look work in engine? | A demo scene at gameplay distance, compared against the reference with `gk capture` |

Rules:

- **T0 visuals.** Cubes, capsules, flat colours. A prototype that looks good hides whether it plays well.
- **Shortcuts are fine, lies are not.** Hard-code, skip menus, fake data. Do not fake the thing being judged.
- **Put it in front of the human live** (`uv run tools/gk.py run demo/<scene>.tscn`) and ask the stated question. Their answer is the result.
- **Write the answer down** where it belongs: the GDD section for a design decision, a style guide ruling for a look verdict, the issue thread for the rest. Tuned values that were saved from the tweak panel are kept.
- **Then delete or absorb.** A feel demo that will keep being useful stays as a demo scene. Everything else is deleted; the real version is built through `/to-spec` and `/implement`, not by growing the prototype.
