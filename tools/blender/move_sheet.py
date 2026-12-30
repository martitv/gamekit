"""Pictures of a rigged model's clip: one row per clip and camera, one column per time.

Usage: gk blender move_sheet -- <model.glb> <clip,clip...> <out.png> [--times=0,0.2 | --n=8] [--views=side,front,game,back] [--wide=METRES] [--size=PX] [--clay]
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
opt = dict((a[2:].split("=", 1) + [""])[:2] for a in args if a.startswith("--"))
path, clips, out = [a for a in args if not a.startswith("--")]
out = os.path.abspath(out)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
sc = bpy.context.scene
for m in bpy.data.materials:  # this renderer draws the active picture: the paint, not the glow
    for n in m.node_tree.nodes if m.node_tree else ():
        if n.type == "TEX_IMAGE" and any(l.to_socket.name == "Base Color" for l in n.outputs[0].links):
            m.node_tree.nodes.active = n
wide, px = float(opt.get("wide", 4)), int(opt.get("size", 330))
sc.render.engine = "BLENDER_WORKBENCH"
s = sc.display.shading
s.light, s.color_type, s.show_shadows, s.show_cavity = "STUDIO", "SINGLE" if "clay" in opt else "TEXTURE", True, True
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = px
sc.world = bpy.data.worlds.new("w")
sc.world.color = (.25, .27, .3)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=20, y_subdivisions=20, size=20)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type, cam.data.ortho_scale = "ORTHO", wide
sc.collection.objects.link(cam)
sc.camera = cam
VIEWS = {"side": (90, 4), "front": (15, 8), "game": (50, 52), "back": (150, 20)}  # yaw, pitch

def play(clip):
    """Only this clip moves; how long it is."""
    long = 0
    for owner in [o for o in bpy.data.objects if o.type == "ARMATURE"] + list(bpy.data.shape_keys):  # several skeletons and skin shapes play as one
        if not owner.animation_data:
            continue
        owner.animation_data.action = None
        for t in owner.animation_data.nla_tracks:
            t.mute = not (t.name == clip or t.name.startswith(clip + "_") or t.name.startswith(clip + "."))
            if not t.mute:
                long = max(long, t.strips[0].frame_end / 30)
                print("GK plays", owner.name, t.name)
    return long


rows = []
for clip in clips.split(","):
    long = play(clip)
    times = [float(t) for t in opt["times"].split(",")] if "times" in opt else [long * i / int(opt.get("n", 8)) for i in range(int(opt.get("n", 8)))]
    for view in opt.get("views", "side,game").split(","):
        a, b = (math.radians(q) for q in VIEWS[view])
        d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        cam.location = Vector((0, 0, wide * .42)) + d * 20
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        row = []
        for t in times:
            sc.frame_set(round(t * 30))
            sc.render.filepath = out + ".tmp.png"
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(sc.render.filepath)
            row.append(np.array(img.pixels[:], np.float32).reshape(px, px, 4))
            bpy.data.images.remove(img)
        rows.append(np.concatenate(row, 1))
    print(f"GK {clip} {long:.2f} s at {', '.join(f'{t:.2f}' for t in times)} -> {out}")
os.remove(out + ".tmp.png")
sheet = np.concatenate(rows[::-1], 0)
img = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
img.pixels[:] = sheet.ravel()
img.filepath_raw, img.file_format = out, "PNG"
img.save()
