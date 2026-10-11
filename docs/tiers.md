# Fidelity tiers

Every ticket carries one tier label. It says how finished the result should be, and it is a ceiling as much as a floor. The point is to find out whether something is fun before spending time making it pretty, and to raise quality in deliberate passes instead of by accident.

| Tier | Name | Looks and sounds like | Done when |
| --- | --- | --- | --- |
| **T0** | Greybox | Primitive meshes, flat colours, default UI, at most a placeholder blip | The behaviour works and can be played or demoed |
| **T1** | Readable | Still placeholder, but a player can tell what everything is and what just happened: distinct shapes and colours, clear feedback on every action, basic sounds on key events | A new player understands it without explanation |
| **T2** | Styled | Real assets matching the accepted references and style guides. Animation, VFX and audio present and in style | It matches its reference at gameplay distance |
| **T3** | Polished | Secondary motion, transitions, edge cases, mix, performance | Nothing about it distracts |

## Rules

1. **One tier per ticket.** Going from T1 to T2 is a new ticket.
2. **Do not exceed the tier.** A shader on a T0 ticket is a defect: it took time nobody agreed to spend and it hides whether the mechanic works. If something would be trivially better one tier up, say so in the report and leave it.
3. **Feel-critical is the exception.** A section marked `feel_critical: true` (issues labelled `feel-critical`) may be pushed past its tier early, in the dimension that makes it feel right: timing, response, camera, input. That is not a licence to polish its art.
4. **Polish in passes.** The whole core loop reaches T0, then T1, before anything that is not feel-critical goes to T2.
5. **Above T0, visual and audio work needs an accepted reference.** No reference, no ticket (`/reference`).
6. **A tier is judged at gameplay distance,** with the game camera, at normal speed.

## Per craft

| | T0 | T1 | T2 | T3 |
| --- | --- | --- | --- | --- |
| Models | Box, capsule, sphere | Blocked-out shapes with readable silhouette | Generated or authored mesh, textured, in budget | LODs, material polish |
| Animation | None, or a tween | Stock clips, snaps allowed | Clips matching the motion reference, blended | Transitions, secondary motion, foot contact |
| VFX | None | A flash, a colour change, a simple particle burst | Layered effect matching the reference | Timing polish, performance pass |
| Audio | None or one blip | One placeholder sound per key event | Chosen takes per event, on the right buses | Variation, mix, ducking |
| UI | Default controls, debug labels | Laid out, legible, right information | Themed to the UI style guide | Transitions, controller support, edge cases |
| Levels | Flat plane and boxes | Blocked layout at true scale, traversable | Dressed with real assets | Lighting, set dressing, optimisation |
