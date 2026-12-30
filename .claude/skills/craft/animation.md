# Animation

Attacks, techniques, creature moves and acting start from footage (`motion.md` in the `reference` skill); the pull request names its id in backticks. Lay your clip beside it frame by frame.

Write down per clip what the ticket and GDD say: fps, loop, root motion, event times in seconds and frames. Unknown stays unknown.

## In Blender

- Do not regenerate a supplied model. Before you edit an existing `.blend`: list its rigs, Actions, slots, constraints and export settings, and keep a copy. A revision is a new Action.
- Test the joints at their extremes before you make the full clip set.
- Bake to a separate runtime skeleton. The glb holds mesh, runtime bones and clips: no helper bones, muted Actions or other scenes. Then the checks in [animation-export.md](animation-export.md).
- `.blend` in `design/media/sources/<section>/`, glb in `game/assets/models/`.
- `duration = (last_frame - first_frame) / fps`. Changing fps alone changes speed: resample in time.
- Scene range, preview range and NLA are separate settings: check each. Bind each Action to its slot explicitly.

## In the game

- Decide which system owns translation and which owns yaw, and write it in the issue. Controller rotation plus turn yaw in the clip is a double turn.
- Events fire from contact markers on the gameplay clock (method tracks or signals), not from a timer. Blends and seeks can skip or repeat a method track: test that each fires once, and not at all when the action is cancelled.
- A turn that ends on the wrong foot is not fixed by a longer crossfade. Pick the nearest gait phase in body-local space (two feet for a biped, all support paws for a quadruped), then go on normally.
- Bake pose tables at import, cache bones, allocate nothing per frame.
- A correct blend weight does not prove a continuous pose: look at the frames in between.
- Movement speed, attack rhythm and navigation do not change as a side effect. Keep material and team bindings and UIDs.
- Demo at normal speed with the game camera: turns left, right, small, large, reversed; a turn interrupted into Walk and Run; stop; turn into attack; attack cancelled; repeated commands; death; disable and enable; pause.
