---
name: motion-reference-workflow
description: "Make and select a motion reference video for a character action, or transfer accepted motion to a human performer for later mocap. Use when an animation ticket needs a motion reference. Usage: /motion-reference-workflow <section> <action>"
---

Input: the accepted character reference (`gk ref list <section>`). `gk` = `uv run tools/gk.py`.

## Steps

1. Ask the purpose: a character reference for hand animation, or human footage for later mocap. Keep the user's choice.
2. Write the shot: start pose, action, contact, recovery, duration, camera. Keep the camera fixed so limbs and contacts show.
3. Make or confirm the first-frame still before the video job.
4. Generate with `fal-ai-generation` or `higgsfield-workflow`. State the cost first. Use a small batch.
5. Inspect each take with `video-watch`. Check contact, support changes, readability, impossible joints, interpenetration, camera motion and the loop seam.
6. Register each take: `gk ref add <section> <id> <file> --provider <p> --model <m> --job <id> --caption "<problems seen>"`. Reject with a reason.
7. Write event times in seconds and frames in the section or the issue.
8. Give the selected take to `blender-game-animation`.

## Appearance transfer

1. Use the accepted video as the motion source and the accepted image as the appearance source.
2. Keep camera and timing. Do not make the action again from text.
3. Check each limb and contact against the source.
4. Creature to human: write which limb maps to each contact. Reject a take that changes the action.

## Gotchas

- Generated footage is not mocap data. Mocap extraction is separate work.
- Keep the original when you trim a shorter gameplay variant.
- Do not replace an accepted take only because a new take looks cleaner.
- A finished job does not prove identity or a clean loop. Look at the frames.
