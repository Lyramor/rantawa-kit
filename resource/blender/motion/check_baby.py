"""Ukur jarak tangan ke jarik dan bayi di mesh asli npc_ibu_gendong.

    Blender -b --factory-startup -P check_baby.py
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from glb_motion import MotionFile  # noqa: E402
from solver import to_quat  # noqa: E402

GLB = os.path.abspath(os.path.join(HERE, "..", "..", "glb"))
SOURCE = os.environ.get("MOTION_OUT") or os.path.join(GLB, "motion")
PARTS = {"kain": ("cloth_jarik_print",), "bayi": ("skin_baby", "cloth_ebcb8b"), "baju": ("cloth_d08a72",)}
# Lengan atas dan pangkal lengan memang menempel ke baju, jadi baju cuma dibandingkan dengan tangan.
LIMBS = {"tangan": ("hand", "fingers", "index", "thumb"), "lengan": ("forearm",)}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(GLB, "npc", "npc_ibu_gendong.glb"))
rig = next(o for o in bpy.data.objects if o.type == "ARMATURE")
body, outfit = bpy.data.objects["body"], bpy.data.objects["outfit"]
names = [m.name for m in outfit.data.materials]
unit = rig.matrix_world.to_scale().x


def pose(motion, i):
    _, D, P, H = motion
    for pb in rig.pose.bones:
        if pb.name not in D:
            continue
        pb.rotation_mode = "QUATERNION"
        R = np.array(pb.bone.matrix_local.to_3x3())
        up = D[pb.parent.name][i] if pb.parent else np.eye(3)
        pb.rotation_quaternion = Quaternion(to_quat(R.T @ up.T @ D[pb.name][i] @ R))
        if pb.name == "hips":
            pb.location = R.T @ (P["hips"][i] - H["hips"])
    bpy.context.view_layer.update()


def world(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    v = [e.matrix_world @ x.co for x in me.vertices]
    f = [(tuple(p.vertices), p.material_index) for p in me.polygons]
    e.to_mesh_clear()
    return v, f


groups = {g.index: g.name for g in body.vertex_groups}
owner = [groups[max(v.groups, key=lambda g: g.weight).group] if v.groups else "" for v in body.data.vertices]
mf = MotionFile(os.path.join(SOURCE, "motions.glb"))
ok = True
for clip in ("baby_hold_idle", "baby_hold_walk"):
    motion = mf.load(clip)
    out = {}
    for i in range(0, len(motion[0]), 2):
        pose(motion, i)
        v, f = world(outfit)
        skin, _ = world(body)
        for part, mats in PARTS.items():
            tree = BVHTree.FromPolygons(v, [q for q, m in f if names[m].split(".")[0] in mats])
            for limb, bones in LIMBS.items():
                if part == "baju" and limb == "lengan":
                    continue
                for s in "LR":
                    worst = 9.0
                    for p, b in zip(skin, owner):
                        if not (b.endswith("_" + s) and b.startswith(bones)):
                            continue
                        near, normal, _, d = tree.find_nearest(p, 0.12)
                        if near is not None:
                            # Kainnya terbuka di sisi badan; hitung masuk hanya kalau tepat di balik permukaan.
                            side = (p - near).normalized().dot(normal)
                            worst = min(worst, (-d if side < -0.7 else d) / unit)
                    out.setdefault((part, limb, s), []).append(worst * 100)
    print(clip, "(cm; minus = masuk)")
    for (part, limb, s), x in out.items():
        x = np.array(x)
        if x.min() < 8:
            print(f"  {part:5s} {limb:7s} {s}: terdekat {x.min():5.1f}  terjauh {x.max():5.1f}")
        limit = -0.2 if part == "bayi" else -0.8
        ok &= bool(x.min() > limit)
print("LULUS gendong" if ok else "GAGAL gendong")
