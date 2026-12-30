# Models and materials

- Concept art first (`/reference`), whatever the way after it: Blender by script or by its tools, or a generated mesh and a cleanup in Blender. Render the model beside its concept, from the game's angle, after each larger step, not only at the gate. The CREDITS.md row names the reference id in backticks; `gk land` follows it back to the drawing.
- Own work comes from Blender scripts in `tools/blender/`, run with `gk blender <script> -- <args>`. Look there before you write one.
- `gk blender inspect -- <file.glb>`: triangles, size in metres, materials, texture sizes. `gk blender turnaround`: several files from the same angles.
- Keep the high-poly source in `design/media/sources/<section>/`. Triangle budget from role, silhouette and camera distance; compare the silhouette at gameplay distance.
- Only the material changes: keep the geometry. Test a material on its surface in the game, not as a tile.
- Reimport the delivered glb from another folder: that shows broken texture links.
- A bought or generated mesh: `mesh.md` in the `fal-ai-generation` skill.

## Small things (30 to 90 pixels on the screen)

What does not read never reads by finer detail, only by another shape.

- First paste the reference, shrunk to its size in the game, into a capture. If the drawing does not read there, no model of it will: change the shape.
- Below about 40 pixels the place, a name or an outline tell what a thing is, not the model. Ask that it is seen, can be used, and does not look dropped.
- Few, large parts, 1.3 to 1.6 times life size. One word or sign does more than all texture.
- The front to the camera, turned some 35 degrees, or board and shingle rows become stripes. Standing beats lying: a thing on its side loses its outline.
- Two alike side by side are eyes. Look for faces, steering wheels and pan handles that nobody meant.
- Lines finer than two pixels vanish: draw gaps dark, wear in patches a hand wide.
- An outline fills small holes and covers small parts. Glass: show only its far wall and what is in it.
- A picture for a bag slot is drawn for that slot: few large parts, thick ink. A detailed drawing or a render turns to noise there.
- Generated models lose dials, pages and slots at this size: lay bold plates over them.

## Traps

- Base colour is sRGB. Normal, roughness, metallic and AO are linear. Normal maps are OpenGL style (Y+): flip green for DirectX sources.
- glTF packs roughness in G and metallic in B. Godot ORM packs AO in R, roughness in G, metallic in B.
- `trimesh` exports without normals: `uv run tools/glb_normals.py <file.glb>`.
