"""Make a downloaded model game-sized: turn, scale, feet on the ground, fewer triangles, smaller texture.

Usage: gk blender fit_model -- <in.glb|fbx> <out.glb> (--length | --height) METRES [--turn DEG] [--tris N] [--tex PX]
Length runs along Y in Blender (Z in Godot); the front ends up at -Y. Never overwrites the input.
"""
import argparse
import math
import sys

import bpy
import numpy as np

p = argparse.ArgumentParser()
p.add_argument("src")
p.add_argument("out")
p.add_argument("--length", type=float)
p.add_argument("--height", type=float)
p.add_argument("--turn", type=float, default=0)
p.add_argument("--tris", type=int, default=0)
p.add_argument("--tex", type=int, default=2048)
a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
if not (a.length or a.height):
    p.error("--length or --height")
if a.src == a.out:
    sys.exit("GK out must differ from in")
bpy.ops.wm.read_factory_settings(use_empty=True)
(bpy.ops.import_scene.fbx if a.src.lower().endswith(".fbx") else bpy.ops.import_scene.gltf)(filepath=a.src)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in bpy.data.objects:
    o.select_set(o in meshes)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
if len(meshes) > 1:
    bpy.ops.object.join()
o = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply()
o.rotation_mode = "XYZ"
o.rotation_euler.z = math.radians(a.turn)
bpy.ops.object.transform_apply()
v = np.array([x.co for x in o.data.vertices])
lo, hi = v.min(0), v.max(0)
k = a.height / (hi[2] - lo[2]) if a.height else a.length / (hi[1] - lo[1])
v = (v - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * k
o.data.vertices.foreach_set("co", v.ravel())
o.data.update()
count = lambda: sum(len(f.vertices) - 2 for f in o.data.polygons)
before = count()
if a.tris and before > a.tris:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-5)  # split along texture seams: would tear
    bpy.ops.object.mode_set(mode="OBJECT")
    o.data.shade_smooth()
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = a.tris / count()
    bpy.ops.object.modifier_apply(modifier="d")
for img in bpy.data.images:
    if img.size[0] > a.tex:
        img.scale(a.tex, a.tex)
        img.pack()
for x in list(bpy.data.objects):
    if x is not o:
        bpy.data.objects.remove(x)
bpy.ops.export_scene.gltf(filepath=a.out, use_selection=True)
print("GK", a.out, "tris", before, "->", count(), "size", [round(d, 2) for d in o.dimensions])
