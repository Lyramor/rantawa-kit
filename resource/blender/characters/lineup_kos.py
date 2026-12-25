"""Foto bersama penghuni Kos Bu Endang dari GLB jadinya, sekalian pemeriksaan isi GLB.

    Blender -b --factory-startup -P lineup_kos.py
"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import body as B
import bpy
import clay

# id, clip, detik, arah badan, ekspresi. Posenya sengaja beda supaya wataknya kebaca.
CAST = [("somad", "idle_hips", 1.7, 14, dict(smile=.25)), ("endang", "idle", 2.0, 8, dict(smile=.5)),
        ("jaya", "idle", 1.0, 3, dict(smile=.6)), ("ucup", "talk_big", .9, -2, dict(smile=.8, mouth_A=.5)),
        ("nadia", "idle", 3.0, -8, {}), ("wulan", "wave", 1.2, -14, dict(smile=.7))]
STEP = .98


def load(name):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(clay.GLB / "characters" / f"{name}.glb"))
    return [o for o in bpy.data.objects if o not in old]


def tint(m):
    """Importer tidak menyambung COLOR_0 ke warna dasar, padahal AO dan rona pipi di situ."""
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None or any(n.type in ("VERTEX_COLOR", "ATTRIBUTE") for n in nt.nodes):
        return
    s = b.inputs["Base Color"]
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    ins = [i for i in mx.inputs if i.type == "RGBA"]
    next(i for i in mx.inputs if i.type == "VALUE").default_value = 1
    if s.links:
        nt.links.new(s.links[0].from_socket, ins[0])
    else:
        ins[0].default_value = s.default_value
    vc = nt.nodes.new("ShaderNodeVertexColor")
    nt.links.new(vc.outputs["Color"], ins[1])
    nt.links.new(next(o for o in mx.outputs if o.type == "RGBA"), s)


def check(name, objs):
    rig = next(o for o in objs if o.type == "ARMATURE")
    mesh = [o for o in objs if o.type == "MESH" and o.find_armature()]
    tris = sum(len(p.vertices) - 2 for o in mesh for p in o.data.polygons)
    bones = {b.name for b in rig.data.bones}
    extra = {b for b in bones - set(B.BT) if not b.startswith("spring_")}
    off = max((rig.data.bones[n].head_local - B.Vector(B.BT[n][1])).length for n in B.BT)
    keys = {k.name for o in mesh if o.data.shape_keys for k in o.data.shape_keys.key_blocks} - {"Basis"}
    infl = max(sum(g.weight > 1e-4 for g in v.groups) for o in mesh for v in o.data.vertices)
    img = max([max(i.size) for i in bpy.data.images if i.size[0]] or [0])
    bad = []
    bad += ["segitiga"] * (tris > 45000) + ["tulang hilang"] * bool(set(B.BT) - bones) + [f"tulang asing {extra}"] * bool(extra)
    bad += ["tulang bergeser"] * (off > 1e-4) + ["morph beda"] * (keys != set(B.MORPHS)) + ["bobot > 4"] * (infl > 4) + ["tekstur > 1024"] * (img > 1024)
    print(f"CHECK {name}: {tris} tris, skala {rig.scale[0]:.2f}, {len(bones)} tulang, spring {sorted(b for b in bones if b.startswith('spring_'))}, "
          f"{len(keys)} morph, geser {off:.6f}, bobot {infl}, node {sorted(o.name for o in mesh)} ->", "OK" if not bad else bad)
    return rig


def main():
    clay.reset()
    for i, (name, clip, t, yaw, mood) in enumerate(CAST):
        objs = load(name)
        rig = check(name, objs)
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
        B.pose_clip(rig, clip, t)
        rig.rotation_mode = "XYZ"
        rig.rotation_euler = (0, 0, math.radians(yaw))
        rig.location.x = (i - (len(CAST) - 1) / 2) * STEP
        for o in objs:
            if o.type == "MESH" and not o.find_armature():
                o.hide_render = True      # penanda tulang bawaan importer
            if o.type == "MESH" and o.data.shape_keys:
                B.set_morphs(o, **mood)
            o.name = f"{name}_{o.name}"
    for m in bpy.data.materials:
        if m.node_tree:
            tint(m)
    out = clay.GLB / "characters" / "preview" / "lineup_kos.jpg"
    clay.preview(str(out), (0, -13.5, 1.75), (0, 0, .82), (2800, 1100), 85, 48)


main()
