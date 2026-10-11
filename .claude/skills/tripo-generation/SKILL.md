---
name: tripo-generation
description: Generate a 3D mesh from an accepted concept image or text through the Tripo3D API, then verify it before it goes near the game. Use when a model is needed and the person has a Tripo key or credits.
---

Status: process only. The API calls below have not been exercised from this repo yet; check them against the live documentation before the first paid job, then add a tested helper script next to this file and remove this note.

Needs `TRIPO_API_KEY` in `.env`. Without it, say so and stop, or route to `fal-ai-generation`, which also hosts mesh models. Credits bought in the Tripo web app and API credits may be separate balances; check the account before assuming.

## Before generating

- The input is an **accepted** reference from the section's ledger (`uv run tools/gk.py ref list <section>`). For characters, a strict front view from `character-sheet-pipeline` gives far better meshes than a hero illustration.
- State the target: tier, triangle budget for its role and camera distance, whether it needs a rig.
- T0 and T1 work does not need a generated mesh. Use primitives.

## Job discipline

Same rules as `fal-ai-generation`: read the current API reference (https://platform.tripo3d.ai/docs) for the exact task types and parameters, save the task id to a receipt file the moment it is returned, poll that id, never resubmit a job that is only slow, download the result before relying on a link. Receipts and downloads go under `.gk/jobs/tripo/<id>/`.

## After generating

A finished job is not a usable asset.

1. `uv run tools/gk.py blender inspect -- <file.glb>`: triangle count, real-world size, lowest point, materials, texture sizes. Compare with the target.
2. Fix in Blender what the target requires (scale, origin at the feet, decimation, texture size) following `materials-to-game`. Keep the original download untouched.
3. Register the preview in the ledger: render or capture it, then `gk ref add <section> <id> <image> --parent <concept id> --provider tripo --job <task id>`.
4. Only an approved mesh is copied to `game/assets/models/`, with a line in `game/assets/CREDITS.md`. Then `gk import` and view it in a demo scene at gameplay distance.
5. Rigging and animation are separate work: `blender-game-animation`, then `game-animation-integration`.
