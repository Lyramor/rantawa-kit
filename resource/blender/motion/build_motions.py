"""Bangun pustaka gerak: hitung semua clip, bake ke action, ekspor GLB + JSON.

    Blender -b --factory-startup -P resource/blender/motion/build_motions.py
"""
import json
import os
import struct
import sys

import bpy
import numpy as np
from bpy_extras import anim_utils

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "lib")]
sys.dont_write_bytecode = True

from library import ORDER, make_all  # noqa: E402
from skeleton import build_skeleton  # noqa: E402
from solver import FPS, Rig, SIDES  # noqa: E402

# MOTION_OUT buat mencoba di folder lain dulu sebelum menimpa yang dipakai runtime.
OUT = os.environ.get("MOTION_OUT") or os.path.join(ROOT, "resource", "glb", "motion")


def rest_table(obj):
    return {b.name: (b.parent.name if b.parent else None, np.array(b.matrix_local.to_3x3()),
                     np.array(b.head_local), np.array(b.tail_local)) for b in obj.data.bones}


def bake(obj, name, quats, hips, loop):
    """Tulis kurva langsung ke channelbag, jauh lebih cepat dari keyframe_insert."""
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    slot = action.slots.new(id_type="OBJECT", name="rig")
    bag = anim_utils.action_ensure_channelbag_for_slot(action, slot)

    def write(bone, path, data):
        if loop:
            closing = data[:1]
            if path == "rotation_quaternion" and np.dot(data[0], data[-1]) < 0:
                closing = -closing
            data = np.concatenate((data, closing))
        frames = np.arange(len(data), dtype=float)
        for i in range(data.shape[1]):
            fc = bag.fcurves.new(f'pose.bones["{bone}"].{path}', index=i, group_name=bone)
            fc.keyframe_points.add(len(data))
            fc.keyframe_points.foreach_set("co", np.stack((frames, data[:, i]), 1).ravel())
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
            fc.update()

    for bone, q in quats.items():
        # Mata sengaja tidak dianimasikan; arah pandang itu urusan runtime.
        if bone == "root" or bone.startswith("eye_"):
            continue
        write(bone, "rotation_quaternion", q)
    write("hips", "location", hips)
    return action, slot


def tidy(path):
    """Rapikan GLB hasil eksportir.

    Eksportir menghitung ulang kuaternion dari matriks dan kadang membalik
    tandanya di tengah clip. Track skala, translasi selain panggul, root, dan
    mata juga dibuang: isinya konstan, dan kalau ikut terbawa malah menimpa
    skala atau lirikan yang diatur runtime.
    """
    raw = open(path, "rb").read()
    size = struct.unpack("<I", raw[12:16])[0]
    doc, blob = json.loads(raw[20:20 + size]), raw[28 + size:]
    out, views, accessors, moved = bytearray(), [], [], {}

    def keep(i, fix):
        if i in moved:
            return moved[i]
        a = dict(doc["accessors"][i])
        v = doc["bufferViews"][a["bufferView"]]
        n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        d = np.frombuffer(blob, "<f4", a["count"] * n, start).reshape(-1, n).copy()
        if fix:
            sign = np.where(np.sum(d[1:] * d[:-1], 1) < 0, -1.0, 1.0)
            d[1:] *= np.cumprod(sign)[:, None]
        a.pop("byteOffset", None)
        a["bufferView"] = len(views)
        views.append({"buffer": 0, "byteOffset": len(out), "byteLength": d.nbytes})
        out.extend(d.astype("<f4").tobytes())
        accessors.append(a)
        moved[i] = len(accessors) - 1
        return moved[i]

    for skin in doc.get("skins", []):
        if "inverseBindMatrices" in skin:
            skin["inverseBindMatrices"] = keep(skin["inverseBindMatrices"], False)
    for anim in doc["animations"]:
        channels, samplers = [], []
        for ch in anim["channels"]:
            bone, kind = doc["nodes"][ch["target"]["node"]]["name"], ch["target"]["path"]
            if bone == "root" or bone.startswith("eye_") or not (kind == "rotation" or (bone == "hips" and kind == "translation")):
                continue
            s = anim["samplers"][ch["sampler"]]
            samplers.append({**s, "input": keep(s["input"], False), "output": keep(s["output"], kind == "rotation")})
            channels.append({**ch, "sampler": len(samplers) - 1})
        anim["channels"], anim["samplers"] = channels, samplers
    doc["accessors"], doc["bufferViews"], doc["buffers"] = accessors, views, [{"byteLength": len(out)}]
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text)
        f.write(struct.pack("<I4s", len(out), b"BIN\0") + bytes(out))


def main():
    only = set(sys.argv[sys.argv.index("--") + 1:]) if "--" in sys.argv else None
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    obj = build_skeleton("rig")
    rig = Rig(rest_table(obj))
    obj.animation_data_create()
    table, slots = {}, []
    for c in make_all(rig, only):
        st = rig.solve(c)
        quats, hips = rig.local_quats(st)
        slots.append(bake(obj, c.name, quats, hips, c.loop))
        info = {"dur": round(c.dur, 4), "loop": c.loop, "speed": round(c.speed, 4), "contacts": c.contacts, **c.meta}
        if "accents" in info:
            info["accents"] = [round(a * c.squeeze, 3) for a in info["accents"]]
        table[c.name] = info
        leg = max(float(st["miss_leg"][s].max()) for s in SIDES)
        arm = {s: round(float(v.max()), 3) for s, v in st.get("miss_arm", {}).items() if v.max() > 0.004}
        print(f"{c.name:13s} {c.dur:5.2f}s speed {c.speed:.3f} hipz {hips.min():.3f}..{hips.max():.3f}"
              + (f"  KAKI KURANG {leg:.3f}" if leg > 0.002 else "") + (f"  TANGAN KURANG {arm}" if arm else ""))
    obj.animation_data.action, obj.animation_data.action_slot = slots[0]
    os.makedirs(OUT, exist_ok=True)
    # Ditulis ke nama sementara lalu ditukar: agen lain bisa sedang membacanya.
    draft = os.path.join(OUT, ".motions_draft.glb")
    bpy.ops.export_scene.gltf(
        filepath=draft, export_format="GLB", export_yup=True,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True,
        export_frame_range=False, export_anim_slide_to_zero=True, export_skins=True, export_def_bones=False,
        export_optimize_animation_size=False, export_reset_pose_bones=True)
    tidy(draft)
    draft_json = os.path.join(OUT, ".motions_draft.json")
    with open(draft_json, "w") as f:
        json.dump(table, f, indent=1, ensure_ascii=False)
    os.replace(draft, os.path.join(OUT, "motions.glb"))
    os.replace(draft_json, os.path.join(OUT, "motions.json"))
    print("SELESAI", len(table), "dari", len(ORDER))


if __name__ == "__main__":
    main()
