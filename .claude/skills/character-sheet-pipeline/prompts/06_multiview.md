# 06 Side and back views per part

- **Model:** Nano Banana Pro (same as 01a and 02–05).
- **Resolution:** 2K.
- **Reference:** the 01a sheet and the part's front extract. Attach both.
- **Rule:** strict orthographic. Side = exactly 90° profile. Back = exactly 180°. No 3/4. Character parts keep the A-pose.

## Gate

Before any render, state the render count and cost, then propose:

> **Default set:** torso, legs, arms, head and hair, side and back views.
>
> - "default": accept the default set
> - "add: [parts]": also do these accessories
> - "remove: [parts]": skip these
> - "skip all": no side or back views
> - "side only": side views only

Wait for the user's answer.

## Prompts

### Body part — side view (90° profile)
```
Reference the attached strict-front A-pose character sheet and the front-facing {PART_NAME} extract. Render the same {PART_NAME} in STRICT PROFILE view — the body / part rotated exactly 90 degrees so the camera now sees the character's LEFT side (showing the right side of the part from the camera's perspective). Strict orthographic, NO 3/4, NO tilt, NO perspective. A-pose held — arms still angled 45°, legs still shoulder-width. White background (#FFFFFF), neutral flat lighting at 2K. Same character, same proportions, same materials as the sheet. Clean cuts at the same anatomical landmarks as the front extract.
```

### Body part — back view (180°)
```
Reference the attached strict-front A-pose character sheet and the front-facing {PART_NAME} extract. Render the same {PART_NAME} in STRICT BACK view — the character rotated exactly 180 degrees so the camera now sees the back of the part dead-on. Strict orthographic, NO 3/4, NO tilt, NO perspective. A-pose held — arms still angled 45° (now seen from behind), legs still shoulder-width. White background, neutral flat lighting at 2K. Same character, same proportions, same materials. Clean cuts at the same landmarks as the front extract.
```

### Head — side view
```
Reference the attached strict-front A-pose character sheet and the front-facing head extract. Render the same head in STRICT PROFILE view — rotated exactly 90 degrees, camera sees the character's left ear, nose pointing to the camera-right edge of frame. NO 3/4. Strict orthographic. Neutral expression, mouth closed, eye open. White background, neutral flat lighting at 2K. Same face, hair, accessories.
```

### Head — back view
```
Reference the attached strict-front A-pose character sheet and the front-facing head extract. Render the back of the same head — exactly 180 degrees rotated, camera sees the back of the skull dead-on. NO 3/4. Show the hair from behind in full, any tied details (ponytail, braid, hair accessories on the back). White background, neutral flat lighting at 2K.
```

### Hair — side and back (high-value for long/styled hair)
```
Reference the attached strict-front A-pose character sheet and the front-facing hair extract. Render the same hair from {ANGLE — "the left side, 90° profile" / "directly behind, 180°"}, isolated on a white background. Strict orthographic. Soft alpha edges. Show the full back silhouette where braids, ties, or accessories sit. Neutral flat lighting at 2K. No head, no body — hair only.
```

### Accessory (only if user-approved) — side view
```
Reference the attached strict-front A-pose character sheet and the front-facing {ACCESSORY_NAME} extract. Render the same {ACCESSORY_NAME} from STRICT PROFILE — exactly 90° rotation, camera sees the side. NO 3/4. Strict orthographic. White background, neutral flat lighting at 2K. Same materials, same wear.
```

### Accessory — back view
```
Reference the attached strict-front A-pose character sheet and the front-facing {ACCESSORY_NAME} extract. Render the same {ACCESSORY_NAME} from STRICT BACK — exactly 180° rotation, camera sees the back face dead-on. NO 3/4. White background, neutral flat lighting at 2K.
```

## Negatives
```
no three-quarter view, no 3/4 angle, no 45° angle, no rotated showcase, no perspective distortion, no foreshortening, no different pose, no broken A-pose, no different materials, no different color, no environment, no background, no shadow, no dramatic lighting, no presentable hero angle
```

## Checklist per render

- [ ] Side = exact 90° profile. Back = exact 180°, not back 3/4.
- [ ] A-pose kept (character parts).
- [ ] Same proportions and materials as the front extract.
- [ ] White background, flat light, 2K.
- [ ] 08 side or back rubric verdict recorded.

On a 3/4 result: retry with stronger STRICT PROFILE or STRICT BACK text.
