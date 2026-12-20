---
name: reference
description: Get from an idea to an accepted visual, motion or audio reference in the GDD - explore labelled candidates, pick one, make faithful edits until it is right, record every take and why losers lost. Use before any visual or audio implementation, and whenever someone struggles to describe a look in words. Usage: /reference <section> <thing>
argument-hint: <GDD section slug> <what needs a reference>
---

Nobody can describe a look precisely in words, and an implementation built from words gets iterated forever. This loop turns "I'll know it when I see it" into a file everyone can point at. The accepted reference becomes the authority that implementation and review are checked against. `gk` means `uv run tools/gk.py`.

Paid generation: say what a batch will cost before submitting, and never resubmit a job that is merely slow (see `fal-ai-generation`).

## 1. Brief

Read the GDD section, `design/style/master.md` and the matching sub-guide, and the section's existing ledger (`gk ref list <section>`), including rejected takes and their reasons. Write a three-line brief: what it is, what the player must read from it at gameplay distance, what it must not look like. Confirm it.

Existing material counts. A screenshot or clip from another game, a photo or a sketch is a reference too: `gk ref add <section> <id> <file-or-url> --caption "what to take from this"`.

## 2. Explore

Generate a small batch that varies one design dimension on purpose (silhouette, palette, proportion, motion style), following `image-reference-workflow` (stills), `motion-reference-workflow` (movement) or `game-audio-workflow` (sound). Three to four candidates, not twelve.

Register each one as it lands, with stable ids like `fireball-a`, `fireball-b`:

`gk ref add <section> <id> <file> --caption "..." --provider fal --model <endpoint> --prompt "<prompt>" --job <request id>`

## 3. Pick

Show the candidates side by side: `gk gdd open`, section page. Ask which is closest and what is wrong with it. Do not ask for a description of the ideal.

- Chosen: `gk ref set <section> <id> selected`
- Others: `gk ref set <section> <id> rejected --reason "<concrete evidence>"`. "Too busy to read at gameplay zoom" is a reason. "Didn't like it" is not; ask once more.
- None close: change the dimension you vary, not just the seed. Two empty rounds means the brief is wrong; go back to step 1.

## 4. Faithful edits

Edit the selected take; never regenerate it from text. The accepted image is the input, the prompt names what stays and the one thing that changes: "keep B exactly; change only the trail colour to cyan". Each edit gets a new id and `--parent <previous id>`. Reject superseded edits with the reason.

## 5. Accept

When the human says that is it: `gk ref set <section> <id> accepted`. Then:

- Add a line under the section's "Look, sound and feel" saying what to take from this reference and what to ignore in it.
- If the verdict generalises ("glow never fully whites out"), record it with `/style-guide`.
- `gk media push` and commit the ledger and `design/media.jsonl`.

## 6. Derive

An accepted concept is not an asset. Read `docs/asset-conventions.md` (file locations, ledger, tiers, Godot checks), then pick the next step. Each skill's presence does not mean its MCP, CLI, account or editor is connected; check first.

| Need | Skill |
| --- | --- |
| Explore silhouettes or edit an accepted image | `image-reference-workflow` |
| Front sheet, parts and modeling references | `character-sheet-pipeline` |
| Images, meshes, material maps or video through fal.ai | `fal-ai-generation` |
| Existing Higgsfield account | `higgsfield-workflow` |
| Mesh through Tripo3D | `tripo-generation` |
| Validate and deliver a PBR material | `materials-to-game` |
| Motion timing | `motion-reference-workflow` or `video-watch` |
| Rig, skin, animate and export in Blender | `blender-game-animation` |
| Clips and locomotion transitions in Godot | `game-animation-integration` |
| Event-driven VFX | `game-vfx-workflow` |
| HUD or menu | `game-ui-workflow` |
| Playable level | `game-level-design` |
| Game sounds | `game-audio-workflow` |
| Verify in the actual game | `review-gate` |

Register each derived thing (sheet, mesh preview) in the same ledger with `--parent`. Accept concept and mesh separately; for a mesh check topology, scale, materials, rig, root motion and engine import as they apply.

Concept accepted, asset verified in engine, and result accepted by a human are three different facts. Keep them apart in everything you report.
