"""Report what is inside a model file, for import checks before it reaches Godot.

Usage: gk blender inspect -- <file.glb|.fbx|.obj>
Lines starting with "GK " are the report.
"""
import sys

import bpy

path = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
ext = path.lower().rsplit(".", 1)[-1]
if ext in ("glb", "gltf"):
    bpy.ops.import_scene.gltf(filepath=path)
elif ext == "fbx":
    bpy.ops.import_scene.fbx(filepath=path)
elif ext == "obj":
    bpy.ops.wm.obj_import(filepath=path)
else:
    print("GK unsupported file type: " + ext)
    sys.exit(0)

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
print(f"GK file: {path}")
print(f"GK meshes: {len(meshes)}  triangles: {tris}  materials: {len(bpy.data.materials)}  images: {len(bpy.data.images)}")
xs, ys, zs = [], [], []
for o in meshes:
    for corner in o.bound_box:
        w = o.matrix_world @ __import__("mathutils").Vector(corner)
        xs.append(w.x); ys.append(w.y); zs.append(w.z)
if xs:
    print(f"GK size (m): x={max(xs) - min(xs):.3f} y={max(ys) - min(ys):.3f} z(up)={max(zs) - min(zs):.3f}  lowest z={min(zs):.3f}")
for o in meshes:
    uv = len(o.data.uv_layers)
    groups = len(o.vertex_groups)
    print(f"GK   mesh {o.name}: uv layers={uv} vertex groups={groups} materials={len(o.material_slots)}")
for arm in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
    print(f"GK armature {arm.name}: bones={len(arm.data.bones)}")
for act in bpy.data.actions:
    start, end = act.frame_range
    fps = bpy.context.scene.render.fps
    print(f"GK   clip {act.name}: {(end - start) / fps:.2f}s ({int(start)}-{int(end)} @ {fps} fps)")
for img in bpy.data.images:
    if img.size[0]:
        print(f"GK   image {img.name}: {img.size[0]}x{img.size[1]}")
