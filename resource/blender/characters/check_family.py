"""Impor ulang GLB keluarga dan warga kampung: cek tulang, morph, bobot, anggaran, lalu lineup.

    Blender -b --factory-startup -P check_family.py
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import bpy
import clay
import numpy as np

# id: (folder, skala, batas segitiga)
CAST = dict(bapak=("characters", .98, 45000), ibu=("characters", .92, 45000), jaya=("characters", 1.0, 45000), tiara=("characters", .90, 45000),
            npc_kakek=("npc", .90, 25000), npc_petani=("npc", .99, 25000), npc_ibu_gendong=("npc", .95, 25000),
            npc_anak_sd_a=("npc", .72, 25000), npc_anak_sd_b=("npc", .70, 25000))


def load(name):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(clay.GLB / CAST[name][0] / f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in old]
    rig = next(o for o in new if o.type == "ARMATURE")
    return rig, [o for o in new if o.type == "MESH" and o.parent == rig]


def check(name, rig, meshes):
    _, scale, limit = CAST[name]
    bad = []
    missing = [b for b in B.BT if b not in rig.data.bones]
    extra = [b.name for b in rig.data.bones if b.name not in B.BT and not b.name.startswith("spring_")]
    off = max((np.linalg.norm(np.array(rig.data.bones[b].head_local) - B.BT[b][1]) for b in B.BT if b in rig.data.bones), default=9)
    face = next(o for o in meshes if o.name.split(".")[0] == "face")
    keys = [k.name for k in face.data.shape_keys.key_blocks[1:]] if face.data.shape_keys else []
    tris = sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons)
    nw = max(sum(g.weight > 1e-4 for g in v.groups) for o in meshes for v in o.data.vertices)
    sw = min(sum(g.weight for g in v.groups) for o in meshes for v in o.data.vertices)
    nan = any(not np.isfinite(np.array(v.co)).all() for o in meshes for v in o.data.vertices)
    img = max([max(n.image.size) for o in meshes for m in o.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE"] or [0])
    low = min((o.matrix_world @ v.co).z for o in meshes for v in o.data.vertices)
    for ok, msg in ((not missing, f"tulang hilang {missing}"), (not extra, f"tulang asing {extra}"), (off < .002, f"tulang geser {off:.4f}"),
                    (set(keys) == set(B.MORPHS), f"morph {set(B.MORPHS) ^ set(keys)}"), (tris <= limit, f"segitiga {tris}"), (nw <= 4, f"bobot {nw}"),
                    (sw > .98, f"jumlah bobot {sw:.3f}"), (not nan, "NaN"), (img <= 1024, f"tekstur {img}"), (abs(rig.scale[0] - scale) < .001, f"skala {rig.scale[0]}"), (abs(low) < .006, f"telapak {low:.4f}")):
        if not ok:
            bad.append(msg)
    spring = [b.name for b in rig.data.bones if b.name.startswith("spring_")]
    print(f"CEK {name}: {tris} tris, {len(rig.data.bones)} tulang, {len(keys)} morph, telapak {low:.4f}, ayun {spring} -> {'LOLOS' if not bad else bad}")


def lineup(order, out, smile=.35, gap=.86, clip=("idle", 1.0)):
    clay.reset()
    x, xs = 0, []
    for n in order:
        rig, meshes = load(n)
        check(n, rig, meshes)
        B.pose_clip(rig, *clip)
        B.set_morphs(next(o for o in meshes if o.name.split(".")[0] == "face"), smile=smile)
        rig.location.x = x
        xs.append(x)
        x += gap
    mid = (xs[0] + xs[-1]) / 2
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
    n = len(order)
    clay.preview(str(out), (mid + .5, -7.4, 1.35), (mid, 0, .82), (520 * n, 1150), 26 * 8.2 / (n * gap), 32)


lineup(["bapak", "ibu", "jaya", "tiara"], clay.GLB / "characters" / "preview" / "lineup_family.jpg")
lineup(["npc_kakek", "npc_petani", "npc_ibu_gendong", "npc_anak_sd_a", "npc_anak_sd_b"], clay.GLB / "npc" / "preview" / "lineup_kampung.jpg")
