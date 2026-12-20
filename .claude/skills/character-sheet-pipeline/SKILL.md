---
name: character-sheet-pipeline
description: "Make a strict-front A-pose sheet, isolated strict-front parts and optional side, back and turntable views from an accepted character image, as a reference pack for 3D modeling. Use before a character mesh job. Usage: /character-sheet-pipeline <section> <reference id>"
---

Input: an accepted character reference (`gk ref list <section>`). Output: a reference pack for modeling. Mesh, texture and rig are later work. `gk` = `uv run tools/gk.py`.

Review is by Claude's image inspection against the rubric in [08](prompts/08_3q_classifier.md). There is no classifier service. State the cost before each paid batch. Run jobs with `fal-ai-generation`.

## Steps

1. Inspect the reference. Propose the part inventory (body, paired items, accessories, hair), symmetry and pose. Get a yes. This is the parts gate.
2. Make the strict-front A-pose sheet: [01a](prompts/01a_apose_front.md). Check identity and pose. Every later step uses this sheet.
3. Optional: supplementary three-view sheet for the user: [01b](prompts/01b_character_sheet.md). It does not replace 01a.
4. Extract the accepted parts from 01a: [body](prompts/02_parts_body.md), [paired items](prompts/03_parts_paired.md), [accessories](prompts/04_parts_accessory.md), [hair](prompts/05_parts_hair.md). Same front camera and pose.
5. Check each image against the [08](prompts/08_3q_classifier.md) rubric. Record pass, soft_fail or hard_fail with a reason. Follow the retry budget in 08.
6. Only if the user asks: [side and back views](prompts/06_multiview.md). Only if the user asks and accepts the cost: [turntables](prompts/07_360_video.md).
7. Register each output: `gk ref add <section> <id> <file> --parent <reference id> --provider fal --model <endpoint> --job <request id>`.

## Output

Inventory per file: prompt, provider and model, source hash, path, verdict. Mark the accepted source and the outputs that need a human decision.

## Gotchas

- The supplied design is the authority. Do not ask again for an approval already given.
- No hero shots and no new equipment in part extracts.
- Default models: Nano Banana Pro for the sheet and parts, GPT Image for the 01b sheet. The user's choice overrides.
- Check endpoint ids and schemas before you submit.
