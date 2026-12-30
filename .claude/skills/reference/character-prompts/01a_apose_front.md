# 01a Strict-front A-pose sheet

- **Model:** Nano Banana 3. Fallback: Nano Banana Pro. Do not use GPT-Image-2/2.5 here.
- **Resolution:** 2K (2048×2048 or nearest 1:1).
- **Aspect:** 1:1.
- **Reference:** the user's character image.

## Prompt

```
A clean character reference sheet of {CHARACTER_DESCRIPTION}, full body visible from head to toe, standing in a relaxed A-pose. STRICT FRONT VIEW — the character faces the camera directly, dead-on, NO three-quarter angle, NO rotation, NO tilt of the body. Both shoulders fully visible at equal width. Both feet equally visible at equal angle. Eyes look directly at the camera. Camera at eye-level, perfectly orthographic-style framing, zero perspective distortion. Arms angled ~45° down-and-out from the torso (A-pose), palms facing the camera, fingers relaxed. Legs shoulder-width apart, weight evenly distributed on both feet, toes pointing forward at the camera. Pure white background (#FFFFFF), no shadow on the ground, no ground plane visible. Neutral diffuse studio lighting — soft and even, no rim light, no key light from the side, no cinematic mood lighting, no colored gels. Match the character's identity, proportions, color palette, and accessories EXACTLY from the reference image. Preserve face identity. Sharp focus on the entire silhouette from head to toe. Reference-grade clarity for 3D modeling at 2K resolution.
```

`{CHARACTER_DESCRIPTION}`: gender presentation (if clear), apparent age, art style, key wardrobe, key accessories, colour palette.

## Negatives

```
no three-quarter view, no 3/4 angle, no body rotation, no body twist, no contrapposto, no hero pose, no dynamic pose, no action shot, no looking away from camera, no closed eyes, no head tilt, no shoulder tilt, no asymmetric stance, no foreshortening, no perspective distortion, no environment, no background props, no shadow on the ground, no rim lighting, no cinematic mood lighting, no motion blur, no depth of field, no cropped limbs, no missing parts, no duplicate limbs
```

## Checklist

- [ ] Strict front: equal shoulder width, equal foot angle, head to camera.
- [ ] Full body, head to toe, nothing cut off.
- [ ] A-pose: arms at ~45°, not T-pose, not at the sides.
- [ ] Palms to camera. Toes forward.
- [ ] White background, no shadow gradient, no floor, no added props.
- [ ] Same face, outfit and accessories as the source.
- [ ] Sharp at 2K.

On a 3/4 result: retry with stronger STRICT FRONT text, or use Nano Banana Pro. After 3 failed attempts, stop and tell the user. Do not deliver a 3/4 sheet.
