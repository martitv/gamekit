# 01b Supplementary three-view sheet

- **Model:** GPT-Image-2.5 (fal id `openai/gpt-image-2.5/flare/*`). Fallbacks: GPT-Image-2, then Seedream V5 Lite. Nano Banana Pro does not hold identity across panels.
- **Aspect:** 16:9.
- **Reference:** the user's image and the 01a sheet. Attach both.

Use: a visual aid for the user at the parts gate, and a pose reference for 06. Do not use it as input to part extraction.

## Prompt

```
A clean orthographic character sheet of {CHARACTER_DESCRIPTION}, 16:9 landscape composition, white background (#FFFFFF) throughout. Show the character in THREE views, each in A-pose, laid out left-to-right across the sheet:

1. FRONT view (left third) — character faces the camera dead-on, strict front, A-pose, full body head to toe. Identical to the attached strict-front sheet.

2. SIDE view (middle third) — character in profile, 90 degrees rotated to the right (camera sees the character's left side), still in A-pose, full body head to toe, feet on the same ground line as the front view.

3. BACK view (right third) — character faces directly away from the camera, dead-back, A-pose, full body head to toe, feet on the same ground line as front and side.

To the right of the figure (or above/below if space requires), lay out the character's separable accessories as ISOLATED objects on the same white background: {ACCESSORY_LIST — e.g. "the wizard hat, the curved katana, the leather satchel"}. Each accessory drawn cleanly at a natural angle, large enough to read all detail. Label each accessory with its name in small caption text below the object.

Neutral diffuse flat lighting throughout, no shadow on the ground, no cinematic mood. Character identity, proportions, color palette, and accessories match the reference image EXACTLY across all three projections. Sharp focus, reference-grade clarity. Same character in all three views — verifiably the same proportions and face.
```

- `{CHARACTER_DESCRIPTION}`: same as 01a.
- `{ACCESSORY_LIST}`: every separable accessory from the inventory. No accessories: remove the accessory paragraph.

## Negatives

```
no inconsistent character across views, no different face between views, no different proportions, no different outfit, no different colors, no overlapping views, no cropping of any view, no environment, no background props, no shadow gradient on ground, no dramatic lighting, no rim light, no cinematic mood, no perspective camera, no foreshortening, no missing accessories, no merged accessories, no labels missing
```

## Checklist

- [ ] Three views, separate.
- [ ] Front dead-on, side dead profile, back dead-back.
- [ ] Same face, proportions, outfit and colours in all views.
- [ ] A-pose in all views.
- [ ] Accessories separate and labelled.
- [ ] White background, no shadow, no environment, no crop.

On failure (overlap, different faces): retry. After 2 retries, use Seedream V5 Lite. If it still fails, stop and tell the user.
