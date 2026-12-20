---
name: game-animation-integration
description: "Connect accepted clips to Godot movement and combat - AnimationTree, turn compensation, gait phase, event timing, interruptions. Use after blender-game-animation, or to fix runtime animation transitions. Usage: /game-animation-integration <issue>"
---

Input: the glb and clip manifest from `blender-game-animation`. `gk` = `uv run tools/gk.py`.

## Steps

1. Read the ticket Acceptance, tier and `design/style/animation.md`.
2. Read the existing AnimationPlayer, AnimationTree and movement code before you replace anything.
3. Check the import against the manifest: axes, scale, bone paths, clips, loop flags, events.
4. Decide which system owns translation and which owns yaw. Write it in the issue.
5. Connect the clips. Fire events from contact markers on the gameplay clock (method tracks or signals). Do not use a timer.
6. Write GUT tests for the logic: each event fires once, a cancelled action fires no event. Run `gk test`.
7. Make a demo scene (`/demo`) that plays the cases below at normal speed with the game camera.
8. Run `/review-gate`.

Cases:

- Left, right, small, large and reversed turns.
- Turn interrupted into Walk and Run.
- Stop and arrival.
- Turn into attack. Attack cancelled. Repeated commands.
- Death. Disable and enable. Pause.

## Output

Issue comment: bone and clip map, owner of translation and yaw, cases tested, missing clips.

## Gotchas

- Controller rotation plus authored turn yaw gives a double turn.
- A partial turn exit that swaps the planted foot: a longer crossfade does not fix it. Select the nearest gait phase in body-local space, without world position and controller yaw. Then advance normally.
- Calculate sample spacing from the real sample count and duration.
- Use the real anatomy for phase matching: two feet for a biped, all support paws for a quadruped.
- Bake pose tables at import. Cache bones. Do no allocation or search per frame.
- A correct blend weight does not prove a continuous pose. Look at intermediate frames.
- Check that each method track fires once through the AnimationTree. Blends and seeks can skip or repeat it.
- Do not change movement speed, attack cadence or navigation response as a side effect.
- Keep material and team bindings, scene UIDs and resource UIDs.
