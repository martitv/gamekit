"""Render game models standing in an empty grey room: the first (or last) frame for a motion reference video.

Usage: gk blender first_frame -- <out.png> <shot.json>
shot.json: {"models": [{"file": "a.glb", "at": [x,y,z], "turn": [x,y,z] degrees, "scale": 1, "cut_below": z}], "yaw": 60, "pitch": 6,
"look": [x,y,z], "wide": METRES, "size": [1920,1080]}. Models face -Y; yaw 0 sees the front, 90 the side with the face to the left.
`cut_below` leaves out what is lower than that in the model itself: a head to put on another body.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

out, shot = sys.argv[sys.argv.index("--") + 1:][:2]
out, S = os.path.abspath(out), json.load(open(shot, encoding="utf-8"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples, sc.cycles.use_denoising = 48, True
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
sc.render.resolution_x, sc.render.resolution_y = S.get("size", [1920, 1080])
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.5, 0.52, 0.56, 1), 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle = 2.8, 0.3
sc.collection.objects.link(sun)


def paint(rgb):
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*rgb, 1)
    return m


bpy.ops.mesh.primitive_plane_add(size=200)
bpy.context.object.data.materials.append(paint((0.30, 0.29, 0.28)))
for m in S["models"]:
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(m["file"]))
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    put = Matrix.Translation(m.get("at", (0, 0, 0))) @ Euler([math.radians(q) for q in m.get("turn", (0, 0, 0))]).to_matrix().to_4x4() @ Matrix.Scale(m.get("scale", 1), 4)
    for o in new:
        if o.type == "MESH" and "cut_below" in m:
            b = bmesh.new()
            b.from_mesh(o.data)
            bmesh.ops.delete(b, geom=[v for v in b.verts if (o.matrix_world @ v.co).z < m["cut_below"]], context="VERTS")
            b.to_mesh(o.data)
        if o.type == "MESH":
            pts = [o.matrix_world @ v.co for v in o.data.vertices]
            print("GK", os.path.basename(m["file"]), [round(min(p[i] for p in pts), 2) for i in range(3)], [round(max(p[i] for p in pts), 2) for i in range(3)])
    for o in new:
        if o.parent is None:
            o.matrix_world = put @ o.matrix_world
a, b = math.radians(S.get("yaw", 60)), math.radians(S.get("pitch", 6))
d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
sun.rotation_euler = (math.radians(42), math.radians(12), a - math.radians(35))
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.lens = 50
sc.collection.objects.link(cam)
sc.camera = cam
cam.location = Vector(S["look"]) + d * (S["wide"] * 50 / 36)
cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("GK saved", out)
