# Fidelity tiers

Each ticket has one tier label. The tier is a floor and a ceiling.

| Tier | Name | Looks and sounds like | Done when |
| --- | --- | --- | --- |
| **T0** | Greybox | Primitive meshes, flat colours, default UI, max one placeholder blip | The behaviour works and can be played or demoed |
| **T1** | Readable | Placeholder, but a player can tell what each thing is and what happened: distinct shapes and colours, feedback on each action, basic sounds on key events | A new player understands it without explanation |
| **T2** | Styled | Real assets that match the accepted references and style guides. Animation, VFX and audio present and in style | It matches its reference at gameplay distance |
| **T3** | Polished | Secondary motion, transitions, edge cases, mix, performance | Nothing about it distracts |

## Rules

1. One tier per ticket. T1 to T2 is a new ticket.
2. Do not exceed the tier. A shader on a T0 ticket is a defect. If a thing is trivially better one tier up, say so in the report. Do not build it.
3. Exception: a section with `feel_critical: true` (issue label `feel-critical`) can go past its tier early in feel only: timing, response, camera, input. Not in art.
4. Polish in passes. The full core loop reaches T0, then T1, before non-feel-critical work goes to T2.
5. Above T0, visual and audio work needs an accepted reference (`/reference`). AI may accept one that follows the agreed direction (`design/direction.md`).
6. Judge a tier at gameplay distance, with the game camera, at normal speed.

## Per craft

| | T0 | T1 | T2 | T3 |
| --- | --- | --- | --- | --- |
| Models | Box, capsule, sphere | Blocked-out shapes with readable silhouette | Generated or authored mesh, textured, in budget | LODs, material polish |
| Animation | None, or a tween | Stock clips, snaps allowed | Clips that match the motion reference, blended | Transitions, secondary motion, foot contact |
| VFX | None | A flash, a colour change, a simple particle burst | Layered effect that matches the reference | Timing polish, performance pass |
| Audio | None or one blip | One placeholder sound per key event | Chosen takes per event, on the correct buses | Variation, mix, ducking |
| UI | Default controls, debug labels | Laid out, legible, correct information | Themed to the UI style guide | Transitions, controller support, edge cases |
| Levels | Flat plane and boxes | Blocked layout at true scale, traversable | Dressed with real assets | Lighting, set dressing, optimisation |
