# VFX implementation

## Contract per layer

Write for each layer: stable id, trigger owner, recipient, local or world space, begin, hold and end conditions, scale basis, visibility rule, resource owner, cleanup (death, cancel, despawn, scene unload). Write unknown tuning values as unknown.

## Cases to test

| Case | Expected result |
| --- | --- |
| Windup cancelled | No projectile, no hit burst |
| Release, target moves | Visual travel follows the gameplay projectile |
| Hit confirmed | One impact at the real contact point |
| Continuous status refreshes | Existing effect updates, no duplicate stack |
| Owner dies or despawns | Emission stops; owned resources finish or release |
| Teleport or pool reuse | Old trail and particles do not bridge to the new position |
| Surface emitter changes site | New site starts a new lifetime; old smoke stays in place |

## Review set

Bright and dark ground, the intended lighting, moving targets, selected units, a crowd.

## Gotchas

- Use shared materials and bounded pools.
- Keep licences only for assets that ship.
