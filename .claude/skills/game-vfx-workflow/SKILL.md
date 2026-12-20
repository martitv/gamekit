---
name: game-vfx-workflow
description: "Make game effects from an accepted reference to a Godot particle and shader effect with real event triggers, lifecycle and an OFF/ON capture review. Use for combat, status, environment or object effects. Usage: /game-vfx-workflow <issue>"
---

Input: the ticket, its tier, the accepted reference and `design/style/vfx.md`. `gk` = `uv run tools/gk.py`.

## Steps

1. Read the animation events and gameplay code for the trigger before you promise one.
2. Describe the effect in layers: purpose, shape, colour, attachment, timing, intensity. Mark each as one-shot or continuous.
3. If the user needs a direction, make a concept or a code-drawn study. Label each as concept or study. Register it with `gk ref add`.
4. Write the contract for each layer: see [implementation](references/implementation.md).
5. Build with GPUParticles3D and shaders in `game/assets/vfx/`. Use generated images only as textures.
6. Test each case in the implementation table. Use GUT for lifecycle. Run `gk test`.
7. Capture OFF and ON at gameplay zoom with the same action and camera (`gk capture ... -- --off`).
8. Measure cost on the target: active emitters, particles, transparent overlap, frame time.
9. Run `/review-gate`.

## Output

Issue comment: contract per layer, cases tested, measured cost, captures. Label evidence as generated concept, code-drawn study or engine capture.

## Gotchas

- Do not make a new batch only to turn a chosen direction into a handoff.
- A vendor preview is not a licence.
- A projectile owns its travel. Confirmed contact owns the impact.
- A cancelled windup plays no hit effect.
- A hand glow follows a socket. A released trail stays in world space.
- Reset trails on teleport and on pool reuse. A moved emitter must not drag old particles.
- Use checked anchors or surface sampling for surface effects. A bounding box is not a surface contact.
- Restore only this effect's material contribution. Keep team tint and hit flash.
- Do not change damage, buffs or balance in VFX work.
- An event counter proves wiring, not look or cost.
