---
name: higgsfield-workflow
description: "Generate images, video or 3D assets with the Higgsfield CLI or its Blender add-on - model discovery, submit, job recovery. Use when the user chooses Higgsfield. Usage: /higgsfield-workflow <section> <asset>"
---

Input: an accepted reference (`gk ref list <section>`) and the user's own Higgsfield account. `gk` = `uv run tools/gk.py`.

## Steps

1. Check the install: `higgsfield --version`. If it is missing, install the [official CLI](https://github.com/higgsfield-ai/cli). Optional: [vendor skills](https://github.com/higgsfield-ai/skills). Do not copy vendor tools into this repo.
2. Find the model: `higgsfield model list --json`, then `higgsfield model get <job-type> --json` for the input schema.
3. State the estimated credits for the batch. Wait for a yes.
4. Submit with `higgsfield generate create` (read `--help` for the current syntax). Save the job id to `.gk/jobs/higgsfield/<name>/job.json` at once.
5. Wait with `higgsfield generate get <job-id> --json` or `generate wait`.
6. Download the output to `.gk/jobs/higgsfield/<name>/`. Inspect it at full size.
7. Register: `gk ref add <section> <id> <file> --provider higgsfield --model <job-type> --job <job-id> --parent <reference id>`.
8. Meshes: continue with `tripo-generation` step "After generating" checks (`gk blender inspect`).

## Gotchas

- A display name, a fal endpoint and a Higgsfield job type are different ids.
- Model ids and flags change. Use the live catalog and `--help`, not an old default.
- A wait timeout does not permit a resubmit. Read a terminal error before a retry.
- Estimated credits and billed credits are different facts.
- Blender add-on route: check that the asset is imported and the scene is saved, not only that the job finished.
- Do not run numbered project scripts again. They can submit paid jobs.
- A generated mesh is not rigged or game-ready.
