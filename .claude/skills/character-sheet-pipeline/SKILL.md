---
name: character-sheet-pipeline
description: Prepare strict-front character sheets, isolated parts and optional multiview references for 3D modeling from an approved image.
---

Input: an accepted character reference (`/reference`). Output: a reference pack for modeling. Agent-guided (prompts and visual inspection); no bundled classifier or mesh service. Mesh, texture and rig are later tasks.

Read `docs/asset-conventions.md` (file locations, ledger, tiers) and the matching `design/style/` guide first.

The supplied design is the authority. Do not ask again for an approval already given. Optional views and videos are separate scope and cost; quote cost before each paid batch.

## Steps

1. Inspect the reference. Propose the part inventory (body, paired items, accessories, hair), symmetry and pose. Get a yes.
2. Strict-front A-pose sheet: [01a](prompts/01a_apose_front.md). Check identity and pose before extracting parts. This is the source for every later step.
3. Optional: supplementary multiview sheet [01b](prompts/01b_character_sheet.md). It does not replace the front source.
4. Extract approved parts from the front source: [body](prompts/02_parts_body.md), [paired items](prompts/03_parts_paired.md), [accessories](prompts/04_parts_accessory.md), [hair](prompts/05_parts_hair.md). Same front camera and pose. No hero shots, no new equipment.
5. Inspect every image against the [08](prompts/08_3q_classifier.md) rubric. Record pass, soft fail or hard fail with reason. Retry budget is in 08; repeated failure goes to the user.
6. Only if requested: [side/back views](prompts/06_multiview.md). Only if requested and budgeted: [turntables](prompts/07_360_video.md).
7. Register each output in the section ledger with `--parent` (`gk ref add ...`).

## Deliver

An inventory: per file, prompt, provider/model, source hash, local path, review verdict. Mark which source is approved and which outputs still need a human decision.

## Provider notes

- Defaults from the prompt files: Nano Banana Pro for front and parts, GPT Image for the supplementary sheet. A user's explicit choice overrides.
- Check current endpoint ids and schemas with the provider before submitting. fal execution and job recovery: `fal-ai-generation`.
