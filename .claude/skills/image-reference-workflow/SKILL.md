---
name: image-reference-workflow
description: "Make image concepts, or faithful edits of an accepted reference image, with an explicit model choice and full-size review. Use for concept art, model sheets and edits of a reference. Usage: /image-reference-workflow <section>"
---

Input: the section, `design/style/master.md`, the craft style guide and the ledger (`gk ref list <section>`). `gk` = `uv run tools/gk.py`.

## Steps

1. Decide the mode from the request. Exploration: vary the design. Edit: keep an accepted image and change one named feature.
2. Use the provider and model the user chose. Else use `fal-ai-generation` model discovery. For another provider, read its live schema.
3. Exploration: name the dimension each candidate varies (silhouette, construction, proportion or palette). Make 3–4 candidates with stable ids.
4. Edit: write what stays and the exact change. Use the accepted image as input. For a two-image merge, state the role of each image.
5. Set the camera for the deliverable. A model sheet needs neutral light and readable parts. For part extraction, use `character-sheet-pipeline`.
6. Review each output at full size: identity, framing, missing parts, additions, the requested change.
7. Register each take: `gk ref add <section> <id> <file> --prompt "<prompt>" --provider <p> --model <m> --job <id> --parent <source id>`. Reject with a reason: `gk ref set <section> <id> rejected --reason "<what is wrong>"`.

A paintover of an in-game capture is a valid edit source. `/reference` owns that flow.

## Output

Ledger entries with prompt, provider, model, job id and parent. Downloads in `.gk/jobs/<provider>/<name>/`.

## Gotchas

- Do not rebuild an accepted image from text. Use it as the input.
- Do not add style adjectives to an edit prompt. They redesign the asset.
- A revision is a new id: `<id>-v2 --parent <id>`. Keep the chosen take.
- Record the seed when the endpoint returns one.
