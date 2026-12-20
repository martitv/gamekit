# Reference flows

`gk` = `uv run tools/gk.py`. Keep all takes in the section ledger with `--parent` links.

## Sketch in

1. The person gives a sketch, photo or screenshot from another game.
2. `gk ref add <section> <id> <file> --kind sketch|inspiration --caption "<what to take, what to ignore>"`.
3. Use the file as the input image of an edit (`fal-ai-generation`). The prompt names what to keep from it and the target look from the style guide.
4. Continue at Pick.

## Paintover

Claude paints. The person only picks or marks.

Use paintover for scenes, levels and props that fill the frame. A character under about 150 px tall at the gameplay camera: make a concept batch, then paste each take into the capture at its real size (scale check, no cost) before the pick.

1. Capture the greybox at the gameplay camera: `gk capture demo/<scene>.tscn --seconds 1 --stills 1 --out .gk/paintover/<thing>`.
2. Read the still. If the framing is not the gameplay view, fix the camera and capture again.
3. Find the edit endpoint and its price (`fal-ai-generation`, for example `fal-ai/nano-banana-pro/edit`). State the cost of 3-4 edits. Get a yes.
4. Make 3-4 takes. An edit model keeps the rendering of its input, so a plain edit of a grey capture stays grey. Use a multi-image model: image 1 = capture (camera, layout, shapes), image 2 = an accepted style reference or a style take from text. Vary one dimension between takes.
   - Two takes that still look like the greybox: stop editing. Generate from text with the capture's composition described, and keep the capture as a layout check.
5. Register each take with `--parent <capture id>`. Register the capture first as `--kind sketch`.
6. The person picks one, or marks one with `gk markup`.
7. Make faithful edits of the pick until the person says "that is it". Accept.

## Plan (layouts, maps, structures)

Do not use image models.

1. Draw a top-down plan as SVG in `.gk/plans/<thing>.svg`: walls, paths, spawn points, sight lines, scale bar in metres. Or build a greybox and capture it top-down and at the gameplay camera.
2. Render the SVG to PNG if the person needs to mark it.
3. The person marks it with `gk markup`. Change the plan. Repeat.
4. Register the accepted plan as a reference.

## Markup

1. Run `gk markup <image>` in the background. It opens Krita (or Paint, or the default editor) on a copy.
2. Tell the person: draw circles, arrows or words on it, save as PNG, close the editor.
3. When it exits, read `overview.png` and each `crop-<n>.png`. Compare with `crop-<n>-clean.png`.
4. Say back what each mark means in one line each. Get a yes before you change anything.

A file the person marked elsewhere: `gk markup --diff <original> <marked>`.

Gotchas:

- Krita: save with Ctrl+S and click OK in the PNG dialog. Krita flattens layers into the PNG.
- If Krita was already open, `gk markup` waits until the file is saved, then 5 s with no new save.

## Feedback

| Person says | Do |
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

Get a yes from the person. `/review-gate` checks the build against these lines.
