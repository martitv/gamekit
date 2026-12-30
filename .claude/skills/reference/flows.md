# Reference flows

`gk` = `uv run tools/gk.py`. Keep all takes in the section ledger with `--parent` links.

## Paintover

"Whoever picks" is said at the top of SKILL.md. When that is you, use the self-review instead of asking.

Use paintover for scenes, levels and props that fill the frame. A character under about 150 px tall at the gameplay camera: make a concept batch, then paste each take into the capture at its real size (scale check, no cost) before the pick.

1. Capture the greybox at the gameplay camera: `gk capture demo/<scene>.tscn --seconds 1 --stills 1 --out .gk/paintover/<thing>`.
2. Read the still. If the framing is not the gameplay view, fix the camera and capture again.
3. Find the edit endpoint and its price (`images.md` in the `fal-ai-generation` skill). It is paid (`fal-ai-generation`: needs a key and a yes): 3-4 edits, the cost on the ticket.
4. Make 3-4 takes. An edit model keeps the rendering of its input, so a plain edit of a grey capture stays grey. Use a multi-image model: image 1 = capture (camera, layout, shapes), image 2 = an accepted style reference or a style take from text. Vary one dimension between takes.
   - Two takes that still look like the greybox: stop editing. Generate from text with the capture's composition described, and keep the capture as a layout check.
5. Register each take with `--parent <capture id>`. Register the capture first as `--kind sketch`.
6. Whoever picks takes one. Faithful edits of it until it is right. Accept.

## Plan (layouts, maps, structures)

Do not use image models.

1. Draw a top-down plan as SVG in `.gk/plans/<thing>.svg`: walls, paths, spawn points, sight lines, scale bar in metres. Or build a greybox and capture it top-down and at the gameplay camera.
2. Register it as a reference. The director can mark a PNG of it (`gk markup`).

## Markup

1. Run `gk markup <image>` in the background. It opens Krita (or Paint, or the default editor) on a copy.
2. Tell the director: draw circles, arrows or words on it, save as PNG, close the editor.
3. When it exits, read `overview.png` and each `crop-<n>.png`. Compare with `crop-<n>-clean.png`.
4. Say back what each mark means in one line each. Then change it.

A file marked elsewhere: `gk markup --diff <original> <marked>`.

Gotchas:

- Krita: save with Ctrl+S and click OK in the PNG dialog. Krita flattens layers into the PNG.
- If Krita was already open, `gk markup` waits until the file is saved, then 5 s with no new save.

## Feedback

| The director says | Do |
| --- | --- |
| "Not quite", no reason | Offer `gk markup` on the take, or 2 A/B variants that differ in one thing |
| A reason | Record it as the rejection reason. Edit the take for that one thing |
| "Somewhere between A and B" | Make 1 edit of the closer take toward the other. Name the one dimension |

## Look checklist

At Accept, write this under the section's `## Look checklist`:

- 3-6 statements. Each one is true or false in a still at gameplay zoom.
- Take them from what made the pick win and from the rejection reasons.
- Use numbers and the reference id when possible: "Trail is cyan, not white, as in `fireball-b-v2`."
- No timing statements. Timing goes in the ticket Acceptance.

`/review-gate` checks the build against these lines.
