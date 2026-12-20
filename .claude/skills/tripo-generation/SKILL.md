---
name: tripo-generation
description: "Make a 3D mesh from an accepted concept image with the Tripo3D API, then check it before it goes into the game. Use when a model is needed and the person has a Tripo key. Usage: /tripo-generation <section> <reference id>"
---

Status: the API calls are not tested from this repo. Before the first paid job, check them against the live docs. Then add a tested helper script next to this file and remove this note.

Input: an accepted reference (`gk ref list <section>`). `gk` = `uv run tools/gk.py`. Needs `TRIPO_API_KEY` in `.env`. If it is missing, say so and stop, or use `fal-ai-generation` (`tripo3d/h3.1/image-to-3d` and other mesh models).

## Steps

1. Check the tier. T0 and T1 use primitives. Do not generate a mesh.
2. State the target: tier, triangle budget for role and camera distance, rig or no rig.
3. Characters: use the strict-front view from `character-sheet-pipeline`, not a hero illustration.
4. Read the [API reference](https://platform.tripo3d.ai/docs) for task types and parameters. State the cost.
5. Submit. Save the task id to `.gk/jobs/tripo/<id>/job.json` at once.
6. Poll that task id. Download the result to `.gk/jobs/tripo/<id>/`.

## After generating

1. Run `gk blender inspect -- <file.glb>`: triangle count, size in metres, lowest point, materials, texture sizes. Compare with the target.
2. Fix scale, origin at the feet, decimation and texture size with `materials-to-game`. Keep the original download.
3. Render or capture a preview. Register it: `gk ref add <section> <id> <image> --parent <concept id> --provider tripo --job <task id>`.
4. Copy only an accepted mesh to `game/assets/models/`, with a `CREDITS.md` line. Run `gk import`. Look at it in a demo scene at gameplay distance.
5. Rig and animation are separate work: `blender-game-animation`, then `game-animation-integration`.

## Gotchas

- Credits bought in the Tripo web app and API credits can be separate balances. Check the account.
- Do not resubmit a slow job. Poll the saved id.
- Download the result before you rely on a link.
- A finished job is not a usable asset.
