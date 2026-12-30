# Meshes from pictures

Through fal, with a yes for paid generation (SKILL.md). Without it: Blender by script.

- `tripo3d/h3.1/multiview-to-3d` with standard texture: `image_urls` holds 2-4 pictures in the order front, left, back, right. Four views beat dearer models that got one.
- `tripo3d/h3.1/image-to-3d`: one picture, for simple things.
- `face_limit` sets the triangles, `pbr` is on unless you turn it off. No rigging, UVs or retexture: that is Blender.
- Upload each view with `fal_job.py upload`, then use the URLs.

## The picture

- Strict front view, not a hero illustration (`character-sheet.md` in the `reference` skill). Clean painted planes, ears covered, hair not in front of the neck.
- Ink lines on skin turn into scratches. An outline in the picture is baked in as black bands down the sides: leave it out of the picture. No thin hairs or whiskers: they clog into a black blob.
- Creatures: four views in one sheet, cut apart, then the four-view model. `left` is the picture where the creature faces left. Crop the tail off below the feet in the back view, or it comes out bent.
- Variants: edit the first sheet ("keep layout, pose and size"), so all bodies share one pose and one rig script.

## The mesh

- `gk blender inspect -- <file.glb>`, then `gk blender fit_model` turns, scales and thins it: feet at the origin, metres, triangle budget. Keep the download.
- Weld before rigging: Tripo splits along texture seams and the mesh tears when it bends.
- Characters: body and head as two models, joined by script. Remove the body's own neck and head completely, or it gets two chins. Look at the join from below, behind and both sides. Hair built by script on a bald head looked like a wig.
- Look at it in the game before it goes into `game/assets/models/`.
