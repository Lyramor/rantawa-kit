"""Periksa GLB NPC kota apa adanya: impor ulang, hitung, lalu potret.

    Blender -b --factory-startup -P check_npc_city.py [-- check ride tints lineup]

Semua gambar di sini dari GLB hasil ekspor, bukan dari scene pembuatnya, jadi yang
kelihatan sama dengan yang nanti dimuat runtime.
"""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("KLIP_SCRATCH", "/private/tmp/claude-501/s/189422828807/scratchpad/npc/body")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import body as B
import bpy
import numpy as np
from build_npc_city import CAST, OUT, PREVIEW
from mathutils import Vector

import clay


def load(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in old]
    for o in [o for o in new if o.name.startswith("Icosphere")]:
        new.remove(o)
        bpy.data.objects.remove(o)
    rig = next((o for o in new if o.type == "ARMATURE"), None)
    if rig:
        for pb in rig.pose.bones:
            pb.rotation_mode = "QUATERNION"
    return rig, new


def check():
    index, ok = json.loads((OUT / "index.json").read_text()), True
    for id_, e in CAST.items():
        clay.reset()
        rig, obs = load(OUT / f"{id_}.glb")
        meshes = [o for o in obs if o.type == "MESH"]
        tris = sum(len(o.data.polygons) for o in meshes)
        bones = {b.name for b in rig.data.bones}
        extra = bones - set(B.BT)
        face = next(o for o in meshes if o.name.startswith("face") and o.data.shape_keys)
        keys = face.data.shape_keys.key_blocks
        base = np.array([v.co for v in keys[0].data])
        dead = [m for m in B.MORPHS if m not in keys or np.abs(np.array([v.co for v in keys[m].data]) - base).max() < .001]
        rest = max(max((Vector(B.BT[b][1]) - rig.data.bones[b].head_local).length for b in B.BT if b in bones), 0)
        infl = max(sum(g.weight > 1e-4 for g in v.groups) for o in meshes for v in o.data.vertices)
        loose = sum(abs(sum(g.weight for g in v.groups) - 1) > .02 for o in meshes for v in o.data.vertices)
        mats = {m.name for o in meshes for m in o.data.materials}
        miss = {k for t in e["tints"] for k in t} - mats
        lo = min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
        hi = max((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
        good = tris <= 25000 and not (set(B.BT) - bones) and all(x.startswith("spring_") for x in extra) and not dead and infl <= 4 and not loose and not miss \
            and rest < .002 and abs(rig.scale.x - e["scale"]) < 1e-4 and index[id_]["tris"] == tris and abs(lo) < .012
        ok &= good
        print(f"CHECK {'OK ' if good else 'BAD'} {id_}: {tris} tris, {len(bones)} bones {sorted(extra)}, morph mati {dead}, infl {infl}, loose {loose}, rest {rest:.4f}, "
              f"scale {rig.scale.x:.2f}, z {lo:.3f}..{hi:.2f}, draws {sum(len(o.data.materials) for o in meshes)}, tint hilang {miss}, {(OUT / f'{id_}.glb').stat().st_size // 1024} KB")
    print("CHECK SEMUA", "OK" if ok else "ADA YANG GAGAL")


def ride():
    clay.reset()
    rig, obs = load(OUT / "npc_ojol.glb")
    _, motor = load(clay.GLB / "props" / "motor_ojol.glb")
    bpy.context.view_layer.update()
    mark = next(o for o in motor if o.name.startswith("mark_rider")).matrix_world.translation.copy()
    for o in motor:
        if o.parent is None:
            o.location -= Vector((mark.x, mark.y, 0))
    fs = []
    for t in (1.0, 2.0, 3.5):
        B.pose_clip(rig, "ride_motor", t)
        for v in (30, 90, -145):
            fs.append(B.shot(f"{B.SCRATCH}/ojol__ride{t}_{v}.jpg", v, (760, 820), 1, (0, 0, .92), 6.2))
    B.montage(fs, PREVIEW / "npc_ojol_ride_motor.jpg", 3)


def tint(obs, t):
    """Tiru runtime: warna dasar diganti, COLOR_0 dan tekstur tetap mengalikan."""
    for m in {m for o in obs if o.type == "MESH" for m in o.data.materials if m}:
        if m.name.split(".")[0] not in t:
            continue
        rgba = clay.linear(t[m.name.split(".")[0]])
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        link = b.inputs["Base Color"].links[0]
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        next(s for s in mix.inputs if s.type == "VALUE").default_value = 1
        ins = [s for s in mix.inputs if s.type == "RGBA"]
        if any(n.type == "TEX_IMAGE" for n in nt.nodes):
            nt.links.new(link.from_socket, ins[0])
        else:
            vc = nt.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = next(o for o in obs if o.type == "MESH" and m.name in [x.name for x in o.data.materials]).data.color_attributes[0].name
            nt.links.new(vc.outputs["Color"], ins[0])
        ins[1].default_value = rgba
        nt.links.new(next(s for s in mix.outputs if s.type == "RGBA"), b.inputs["Base Color"])


def crowd(items, path, size, gap=.78, row=None, rows=1, clip=None, lens=70, zoom=1.0):
    clay.reset()
    per = max(-(-len(items) // rows), 12)
    for i, (p, t, (cl, at)) in enumerate(items):
        rig, obs = load(p)
        if t:
            tint(obs, t)
        for m in {m for o in obs if o.type == "MESH" for m in o.data.materials if m}:
            m.name = f"{m.name.split('.')[0]}.{i}"
        B.pose_clip(rig, cl, at)
        r, k = divmod(i, per)
        rig.location = ((k - (per - 1) / 2) * gap, r * 1.5, 0)
        rig.rotation_mode = "XYZ"
        rig.rotation_euler = (0, 0, np.radians(-1.6 * (k - (per - 1) / 2)))
    w = per * gap
    d = w * lens / 36 * 1.06 / zoom
    clay.preview(path, (0, -d, 1.0 + rows * .55), (0, (rows - 1) * .7, .80), size, lens, 32)


IDLE = dict(npc_bakso=("talk_a", 1.84), npc_bapak=("idle", 1.3), npc_ibu_belanja=("idle_hips", 1.7), npc_ojol=("idle", 3.0), npc_kantor_pria=("phone_look", 4.0),
            npc_kantor_wanita=("idle", 5.0), npc_mahasiswa=("idle_tired", 2.7), npc_mahasiswi=("wave", 1.1), npc_satpam=("idle", 1.0), npc_kasir=("talk_b", 3.0),
            npc_remaja=("idle_tired", 5.0), npc_nenek=("listen", 3.1))


def tints():
    items = [(OUT / f"{i}.glb", t, ("idle", 1.3)) for i, e in CAST.items() for t in [None, *e["tints"]]]
    for n in range(4):
        crowd(items[n * 12:(n + 1) * 12], PREVIEW / f"tints_city_{n + 1}.jpg", (3000, 760), .76)


def lineup():
    items = [(clay.GLB / "characters" / "jaya.glb", None, ("idle", 1.3))] + [(OUT / f"{i}.glb", None, IDLE[i]) for i in CAST]
    crowd(items, PREVIEW / "lineup_city.jpg", (3000, 760), .76)


if __name__ == "__main__":
    for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["check", "ride", "tints", "lineup"]):
        globals()[a]()
