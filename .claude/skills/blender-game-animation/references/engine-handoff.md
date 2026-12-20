# Export checks

## Reimport

1. Copy the full delivery to a new folder. Use relative texture paths and one texture set.
2. Reimport into a clean scene.
3. Check bone count, skin, textures, clip durations and sampled poses. Compare in one coordinate space, with a stated tolerance.
4. Check each clip on the real model: first frame, contacts, loop seam.
5. Check a permanent mesh edit across every affected Action, not one pose.

## Gotchas

- Do not let a handler change the scene range or pose while the user poses.
- Look at contact on the deformed sole geometry, not on the bones.
- Motion from a single camera is inferred, not measured mocap.
- Normalize and prune weights on the runtime copy. Do not change accepted source skinning to pass an export test. Respect the engine influence limit.
- A vertex-index comparison fails after a valid export (UV and normal seam duplicates). Compare sampled poses.
- A valid rest mesh does not prove a valid animation. Look at deformed surfaces between keys.
- Separate model and clip files must share one bind basis. A clip from a posed rig imports with no error and drives the model wrong. If the exporter needs bind geometry, put the same skinned bind mesh in each clip file. Use one runtime model.
- Do not calculate sample count from a rounded duration. Record frame range, fps and sample count.
- Keep navigation heading, clip yaw and model-forward correction separate. One rotation applied twice gives a false turn.
- A turn exit must match the last evaluated pose and contact phase, also for a turn interrupted midway. Do not assume every Walk can start at frame zero.
- Pose view for the user: use real rig controls. Keep it separate from accepted Actions. Restore normal playback when you leave it.
