"""Kerangka bersama untuk semua karakter dan NPC Rantawa.

Posisi tulangnya dikunci di sini karena satu pustaka gerak dipakai semua orang.
Kalau satu tulang digeser untuk satu karakter, seluruh animasinya ikut meleset.
"""
import bpy
from mathutils import Vector

HEIGHT = 1.60

# nama: (induk, pangkal, ujung). Sisi kiri saja; kanan dicerminkan.
_CENTER = {
    "root": (None, (0, 0, 0), (0, -0.15, 0)),
    "hips": ("root", (0, 0, 0.52), (0, 0, 0.62)),
    "spine": ("hips", (0, 0, 0.62), (0, 0, 0.76)),
    "chest": ("spine", (0, 0, 0.76), (0, 0, 0.97)),
    "neck": ("chest", (0, 0, 0.97), (0, 0, 1.04)),
    "head": ("neck", (0, 0, 1.04), (0, 0, 1.56)),
}
_LEFT = {
    "eye": ("head", (0.095, -0.20, 1.26), (0.095, -0.25, 1.26)),
    "shoulder": ("chest", (0.045, 0, 0.92), (0.165, 0, 0.93)),
    "upper_arm": ("shoulder", (0.165, 0, 0.93), (0.287, 0.012, 0.784)),
    "forearm": ("upper_arm", (0.287, 0.012, 0.784), (0.403, 0, 0.646)),
    "hand": ("forearm", (0.403, 0, 0.646), (0.442, 0, 0.600)),
    "thumb_1": ("hand", (0.405, -0.030, 0.622), (0.412, -0.055, 0.596)),
    "thumb_2": ("thumb_1", (0.412, -0.055, 0.596), (0.420, -0.068, 0.570)),
    "index_1": ("hand", (0.442, -0.022, 0.600), (0.462, -0.024, 0.574)),
    "index_2": ("index_1", (0.462, -0.024, 0.574), (0.480, -0.025, 0.550)),
    "fingers_1": ("hand", (0.442, 0.012, 0.600), (0.462, 0.012, 0.574)),
    "fingers_2": ("fingers_1", (0.462, 0.012, 0.574), (0.480, 0.012, 0.550)),
    "thigh": ("hips", (0.090, 0, 0.50), (0.095, -0.008, 0.285)),
    "shin": ("thigh", (0.095, -0.008, 0.285), (0.097, 0.012, 0.075)),
    "foot": ("shin", (0.097, 0.012, 0.075), (0.100, -0.085, 0.030)),
    "toe": ("foot", (0.100, -0.085, 0.030), (0.100, -0.150, 0.028)),
}


def bone_table():
    """Semua tulang lengkap kiri-kanan: {nama: (induk, pangkal, ujung)}."""
    table = dict(_CENTER)
    for side, sx in (("L", 1), ("R", -1)):
        for name, (parent, a, b) in _LEFT.items():
            p = parent if parent in _CENTER else f"{parent}_{side}"
            table[f"{name}_{side}"] = (p, (a[0] * sx, *a[1:]), (b[0] * sx, *b[1:]))
    return table


def build_skeleton(name="rig", collection=None):
    """Bikin object armature di posisi istirahat, sudah ter-link ke scene."""
    data = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, data)
    (collection or bpy.context.scene.collection).objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, (parent, a, b) in bone_table().items():
        eb = data.edit_bones.new(bone)
        eb.head, eb.tail = a, b
        if parent:
            eb.parent = data.edit_bones[parent]
        # Sumbu Z lokal diarahkan ke depan (-Y) supaya sumbu X lokal jadi engsel:
        # siku, lutut, dan jari menekuk cukup lewat rotasi X. Tulang yang memang
        # menghadap depan pakai arah atas sebagai patokan.
        d = (Vector(b) - Vector(a)).normalized()
        front = Vector((0, -1, 0))
        eb.align_roll(front if abs(d.dot(front)) < 0.7 else Vector((0, 0, 1)))
        eb.use_deform = bone != "root"
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return obj
