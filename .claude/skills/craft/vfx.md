# Effects

GPUParticles3D and shaders in `game/assets/vfx/`. Generated images are textures at most, never the effect.

Decide for each layer: what triggers it (read the code for the event before you promise one), local or world space, when it begins, holds and ends, who frees it on death, cancel, despawn and scene change.

| Case | Expected |
| --- | --- |
| Windup cancelled | No projectile, no hit burst |
| Release, target moves | The visual follows the gameplay projectile, which owns its travel |
| Hit confirmed | One impact at the real contact point |
| Continuous status refreshes | The effect updates, no second copy |
| Owner dies or despawns | Emission stops, resources finish or are freed |
| Teleport or pool reuse | Trails reset; old particles do not bridge to the new place |
| Surface emitter moves | New site, new lifetime; old smoke stays |

- A glow on a hand follows a socket. A released trail stays in world space.
- Surface effects use real anchors or sampled points: a bounding box is not a surface.
- Take away only your own change to a material. Team tint and hit flash stay.
- Shared materials, limited pools. No change to damage or balance in effect work.
- Capture OFF and ON with the same action and camera (`gk capture ... -- --off`), on bright and dark ground and with a crowd. Cost: how to measure is in `docs/godot.md`.
