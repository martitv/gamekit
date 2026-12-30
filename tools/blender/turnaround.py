"""Render model files side by side from the same angles in the same light, to compare them.

Usage: gk blender turnaround -- <out.png> <a.glb> [<b.glb> ...] [--clay] [--head] [--tall]
One row per model: side, front, back, three-quarter front, three-quarter back, game camera. `--clay`: shape only. `--head`: close-ups of the front end. `--tall`: upright models, fitted by their biggest side.
Models are turned to the same length and put on the ground; `file.glb@90` turns one 90 degrees first.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
clay = "--clay" in args
head = "--head" in args
tall = "--tall" in args
args = [a for a in args if not a.startswith("--")]
out, files = os.path.abspath(args[0]), args[1:]
W, H = (620, 520) if head else (520, 520) if tall else (620, 400)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 24
sc.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    sc.cycles.device = "GPU"
except Exception:
    pass
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.5, 0.52, 0.56, 1)
bg.inputs[1].default_value = 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 2.6, 0.3
sun.rotation_euler = (math.radians(42), math.radians(18), math.radians(-35))
sc.collection.objects.link(sun)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
sc.collection.objects.link(cam)
sc.camera = cam
bpy.ops.mesh.primitive_plane_add(size=40)
floor = bpy.data.materials.new("floor")
floor.use_nodes = True
next(n for n in floor.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.33, 0.32, 0.31, 1)
bpy.context.object.data.materials.append(floor)
grey = bpy.data.materials.new("clay")
grey.use_nodes = True
next(n for n in grey.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (0.55, 0.52, 0.5, 1)
VIEWS = [(90, 3), (0, 8), (180, 14), (40, 18), (140, 24), (45, 40)]
if head:
    VIEWS = [(90, 0), (0, 0), (35, 12), (-40, 25)]
rows = []
for f in files:
    f, _, turn = f.partition("@")
    before = set(bpy.data.objects)
    (bpy.ops.import_scene.fbx if f.endswith('.fbx') else bpy.ops.import_scene.gltf)(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH" and o.data.materials]  # not the importer's bone shape
    for o in new:
        if o.type == "ARMATURE":
            o.data.pose_position = "REST"
    root = bpy.data.objects.new("root", None)
    sc.collection.objects.link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    root.rotation_euler.z = math.radians(float(turn or 0))
    bpy.context.view_layer.update()
    pts = np.array([o.matrix_world @ v.co for o in meshes for v in o.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    k = 2.25 / ((hi - lo).max() if tall else hi[1] - lo[1])
    root.scale = (k, k, k)
    root.location = (-(lo[0] + hi[0]) / 2 * k, -(lo[1] + hi[1]) / 2 * k, -lo[2] * k)
    print("GK", os.path.basename(f), "tris", sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons), "size", (hi - lo).round(2))
    if clay:
        for o in meshes:
            o.data.materials.clear()
            o.data.materials.append(grey)
    row = []
    for yaw, pitch in VIEWS:
        a, b = math.radians(yaw), math.radians(pitch)
        d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        target = Vector((0, -0.92, 0.42)) if head else Vector((0, 0, 1.1 if tall else 0.3))
        cam.data.ortho_scale = 0.75 if head else (2.6 if tall else 2.45 if yaw not in (0, 180) else 1.5)
        cam.location = target + d * 8
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = out + ".tmp.png"
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(sc.render.filepath)
        row.append(np.array(img.pixels[:], np.float32).reshape(H, W, 4))
        bpy.data.images.remove(img)
    half = 2 if head else 3
    rows.append(np.concatenate([np.concatenate(row[i:i + half], 1) for i in range(0, len(row), half)][::-1], 0))
    for o in new:
        bpy.data.objects.remove(o)
os.remove(out + ".tmp.png")
sheet = np.concatenate(rows[::-1], 0)
img = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
img.pixels[:] = sheet.ravel()
img.filepath_raw, img.file_format = out, "PNG"
img.save()
