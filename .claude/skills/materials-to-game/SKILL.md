---
name: materials-to-game
description: "Make or apply PBR material maps, or bake a textured high-poly mesh onto a game mesh, with channel, UV and export checks. Use for material generation, retexture and high-to-low optimization. Usage: /materials-to-game <section> <asset>"
---

Input: the asset, its tier and role, `design/style/master.md`. `gk` = `uv run tools/gk.py`.

## Steps

1. Decide the operation: generate material maps, retexture a mesh, or bake high to low. If only the material changes, keep the geometry.
2. Material maps: use `fal-ai/patina/material` through `fal-ai-generation`. Read its schema first. Test the material on the target surface in a demo scene, not only as a tile.
3. Retexture: read the input schema of the chosen service for geometry and UV inputs.
4. High to low:
   1. Keep the textured high-poly source in `design/media/sources/<section>/`.
   2. Set the triangle budget from role, silhouette and camera distance.
   3. Decimate or retopologize into a separate low-poly mesh. Check thin parts, hard edges and silhouette.
   4. Unwrap. Check texel density, seams, overlap and padding.
   5. Bake. Check cage or ray distance, transforms and selected-to-active direction.
   6. Export glb with its maps.
5. Reimport from another folder. Check material links, scale, silhouette and texture size. Run `gk blender inspect -- <file.glb>`.
6. Put the result in `game/assets/models/` and `game/assets/textures/` with a `CREDITS.md` line. Run `gk import`. Look at it in a demo scene at gameplay distance.

## Gotchas

- `fal-ai/patina/material` is text to maps (`prompt`, `maps`, `image_size`, `tiling_mode`, `output_format`). `fal-ai/patina` processes an image. They are different endpoints.
- Base colour is sRGB. Normal, roughness, metallic and AO are linear.
- Normal maps are OpenGL style (Y+). Flip green for DirectX sources.
- glTF packs roughness in G and metallic in B. Godot ORM packs AO in R, roughness in G, metallic in B.
- Textures are power-of-two.
- A smaller file does not prove a usable asset. Compare the silhouette at gameplay distance.
