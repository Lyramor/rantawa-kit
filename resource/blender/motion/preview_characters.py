"""Pratinjau gerakan di karakter dan properti asli, buat cek tembus baju dan kontak.

    Blender -b --factory-startup -P preview_characters.py -- <id karakter> <folder keluar> clip[@mulai:akhir] ...
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import proxy  # noqa: E402
from glb_motion import MotionFile  # noqa: E402
from solver import to_quat  # noqa: E402

GLB = os.path.abspath(os.path.join(HERE, "..", "..", "glb"))
SOURCE = os.environ.get("MOTION_OUT") or os.path.join(GLB, "motion")
TALL, VIEWS = 1.85, (0, 90, -38)
PROPS = {"seat": "kursi_plastik", "motor": "motor_a", "table": "meja_warung", "spoon": "sendok", "phone": "hp", "glass": "gelas_teh",
         "laptop": "laptop", "box": "paket", "bowl": "mangkok_bakso"}
BED = ("lie_down", "lie_idle", "lie_side", "get_up")

# Arah tangan kanan di pose rest: sepanjang jari, muka telapak, jempol.
ALONG, PALM, THUMB = np.array([-0.65, 0, -0.76]), np.array([0.76, 0, -0.65]), np.array([0, -1.0, 0])


def basis(minus_y, z):
    """Putaran benda dari dua arah: sumbu -Y dan sumbu Z miliknya."""
    y, z = -minus_y / np.linalg.norm(minus_y), z / np.linalg.norm(z)
    return np.stack((np.cross(y, z), y, z), 1)


HELD = {
    "spoon": (0.080 * ALONG + 0.015 * PALM, basis(0.862 * THUMB - 0.507 * ALONG, -(0.862 * ALONG + 0.507 * THUMB))),
    "phone": (0.075 * ALONG + 0.030 * PALM, basis(PALM, ALONG)),
    "glass": (0.066 * ALONG + 0.045 * PALM, np.eye(3)),
}


def load(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in old]


def load_character(who):
    objs = load(os.path.join(GLB, "npc" if who.startswith("npc_") else "characters", who + ".glb"))
    rig = next(o for o in objs if o.type == "ARMATURE")
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return rig, [o for o in objs if o.type == "MESH" and not o.name.startswith("prop_") and "Icosphere" not in o.name]


def bake(character, motion, i):
    """Pasang satu frame ke rig, kembalikan salinan mesh yang sudah berubah bentuk."""
    rig, meshes = character
    _, D, P, H = motion
    for pb in rig.pose.bones:
        if pb.name not in D:
            continue
        R = np.array(pb.bone.matrix_local.to_3x3())
        Dp = D[pb.parent.name][i] if pb.parent else np.eye(3)
        pb.rotation_quaternion = Quaternion(to_quat(R.T @ Dp.T @ D[pb.name][i] @ R))
        if pb.name == "hips":
            pb.location = R.T @ (P["hips"][i] - H["hips"])
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    return [(bpy.data.meshes.new_from_object(e, depsgraph=deps), e.matrix_world.copy()) for e in (o.evaluated_get(deps) for o in meshes)]


def matrix(rot, at):
    return Matrix.Translation(at) @ Matrix(rot.tolist()).to_4x4()


def scene_props(clip, meta, i, t, motion, marks, rest):
    """Daftar (benda, matriks) yang dipakai clip ini."""
    _, D, P, H = motion
    out = []
    held = lambda key: out.append((key, matrix(D["hand_R"][i] @ HELD[key][1], P["hand_R"][i] + D["hand_R"][i] @ HELD[key][0])))
    if meta.get("seat", {}).get("height") and meta.get("root") != "sit" and clip != "ride_motor":
        out.append(("seat", Matrix.Translation((0, meta["seat"]["root_from_mark"], 0))))
    if "table_height" in meta.get("prop", {}):
        out.append(("table", Matrix.Translation((0, -0.50, 0))))
    if clip == "eat_sit":
        held("spoon")
        out.append(("bowl", Matrix.Translation((0, -0.255, 0.562 + rest["mangkok_bakso"]["rest"]["y"])) @ Matrix.Rotation(-np.pi / 2, 4, "X")))
    if clip in ("phone_look", "sit_phone", "walk_phone"):
        held("phone")
    if clip == "typing":
        out.append(("laptop", Matrix.Translation((0, -0.255, 0.562)) @ Matrix.Rotation(np.pi, 4, "Z")))
    if clip == "drink_sit":
        if meta["events"]["grab"] <= t <= meta["events"]["release"]:
            held("glass")
        else:
            x, y, z = meta["prop"]["glass_on_table"]
            out.append(("glass", Matrix.Translation((x, y, z + 0.060)) @ Matrix.Rotation(-np.pi / 2, 4, "X")))
    if clip in ("carry_box", "carry_walk"):
        c = P["chest"][i] + D["chest"][i] @ (np.array(meta.get("prop", {}).get("box_center_chest", (0, -0.30, 0.84))) - H["chest"])
        out.append(("box", matrix(D["chest"][i], c - D["chest"][i] @ np.array([0, 0, 0.11]))))
    if clip == "ride_motor":
        out.append(("motor", Matrix.Translation(-marks["mark_rider"] * (1, 1, 0))))
    return out


def main():
    who, folder, *clips = sys.argv[sys.argv.index("--") + 1:]
    mf = MotionFile(os.path.join(SOURCE, "motions.glb"))
    table = json.load(open(os.path.join(SOURCE, "motions.json")))
    rest = json.load(open(os.path.join(GLB, "props", "index.json")))
    names = [c.split("@")[0] for c in clips]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    main_one = load_character(who)
    other_one = load_character("jaya" if who == "endang" else "endang") if any("pair" in table[c] for c in names) else None
    props = {}
    for key, name in PROPS.items():
        path = os.path.join(GLB, "props", name + ".glb")
        if os.path.exists(path):
            props[key] = load(path)
    bpy.context.view_layer.update()
    marks = {o.name: np.array(o.matrix_world.translation) for v in props.values() for o in v if o.name.startswith("mark_")}
    for o in list(bpy.data.objects):
        o.hide_render = True
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.show_cavity, sh.color_type = "STUDIO", True, "TEXTURE"
    sh.background_type, sh.background_color = "VIEWPORT", (0.93, 0.91, 0.87)
    sc.world = bpy.data.worlds.new("w")
    sc.view_settings.view_transform = "Standard"
    for m in bpy.data.materials:
        n = next((x for x in (m.node_tree.nodes if m.node_tree else []) if x.type == "BSDF_PRINCIPLED"), None)
        if n:
            m.diffuse_color = n.inputs["Base Color"].default_value
    plain = bpy.data.materials.new("plain")
    plain.diffuse_color = (0.25, 0.36, 0.45, 1)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type, cam.data.clip_end = "ORTHO", 100
    cam.rotation_euler = (np.pi / 2, 0, 0)
    for clip, asked in zip(names, clips):
        meta = table[clip]
        motion = mf.load(clip)
        time = motion[0]
        pair = meta.get("pair")
        partner = mf.load(pair["with"]) if pair else None
        # Rebahan dan adegan berdua makan tempat ke samping.
        cols, w = (5, 1.75) if pair or clip in BED else (8, 1.0)
        cam.data.ortho_scale = cols * w
        cam.location = ((cols - 1) * w / 2, -20, TALL * len(VIEWS) / 2 - 0.10)
        sc.render.resolution_x, sc.render.resolution_y = 2200, int(2200 * TALL * len(VIEWS) / (cols * w))
        made = []

        def place(mesh, base, col):
            for v, deg in enumerate(VIEWS):
                o = bpy.data.objects.new("s", mesh)
                sc.collection.objects.link(o)
                o.matrix_world = Matrix.Translation((col * w, 0, TALL * (len(VIEWS) - 1 - v))) @ Matrix.Rotation(np.radians(deg), 4, "Z") @ base
                made.append(o)

        start, end = 0, time[-1] * ((cols - 1) / cols if meta["loop"] else 1)
        if "@" in asked:
            start, end = map(float, asked.split("@")[1].split(":"))
        for col, t in enumerate(np.linspace(start, end, cols)):
            i = min(int(round(t * 30)), len(time) - 1)
            for mesh, base in bake(main_one, motion, i):
                place(mesh, base, col)
            if pair:
                turn = Matrix.Translation((0, -pair["distance"], 0)) @ Matrix.Rotation(np.pi, 4, "Z")
                for mesh, base in bake(other_one, partner, i):
                    place(mesh, turn @ base, col)
            for key, base in scene_props(clip, meta, i, time[i], motion, marks, rest):
                for o in props.get(key, []):
                    if o.type == "MESH":
                        place(o.data, base @ o.matrix_world, col)
            if clip in BED:
                for v, f in proxy.props(clip, meta, i, time[i], *motion[1:]):
                    me = bpy.data.meshes.new("bed")
                    me.from_pydata(np.asarray(v).tolist(), [], [tuple(int(x) for x in q) for q in f])
                    me.materials.append(plain)
                    place(me, Matrix(), col)
        suffix = "_" + asked.split("@")[1].replace(":", "-") if "@" in asked else ""
        sc.render.filepath = os.path.join(folder, f"{who}_{clip}{suffix}.png")
        bpy.ops.render.render(write_still=True)
        for o in made:
            bpy.data.objects.remove(o)


main()
