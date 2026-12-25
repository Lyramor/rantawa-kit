"""Lembar kontak tiap clip dari motions.glb yang sudah jadi.

    Blender -b --factory-startup -P preview_motions.py -- [clip ...]
Baris: depan, samping, tiga perempat. Baju kiri hijau, kanan bata.
"""
import json
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import proxy  # noqa: E402
from glb_motion import MotionFile  # noqa: E402

# MOTION_OUT buat mencoba di folder lain dulu sebelum menimpa yang dipakai runtime.
OUT = os.environ.get("MOTION_OUT") or os.path.abspath(os.path.join(HERE, "..", "..", "glb", "motion"))
TALL = 1.80


def turn(deg):
    a = np.radians(deg)
    return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])


def main():
    COLS, W = 10, 0.92
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    span = None
    if args and ":" in args[-1]:
        span = [float(x) for x in args.pop().split(":")]
    mf = MotionFile(os.path.join(OUT, "motions.glb"))
    table = json.load(open(os.path.join(OUT, "motions.json")))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_cavity, sh.show_shadows = "STUDIO", "MATERIAL", True, False
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new("w")
    sh.background_type = "VIEWPORT"
    sh.background_color = (0.93, 0.91, 0.87)
    sc.view_settings.view_transform = "Standard"
    mats = {}
    for i, col in enumerate(proxy.COLORS):
        for off, c in ((0, col), (10, proxy.COLORS_R.get(i, col))):
            m = bpy.data.materials.new(f"m{i + off}")
            m.diffuse_color = (*[x ** 2.2 for x in c], 1)
            mats[i + off] = m
    slots = list(mats)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = COLS * W
    cam.rotation_euler = (np.pi / 2, 0, 0)
    views = (0, 90, -38)
    cam.location = ((COLS - 1) * W / 2, -20, TALL * len(views) / 2 - 0.10)
    cam.data.clip_end = 100
    sc.render.resolution_x, sc.render.resolution_y = 2400, int(2400 * TALL * len(views) / (COLS * W))
    for clip in args or list(mf.clips):
        time, D, P, H = mf.load(clip)
        pair = table[clip].get("pair")
        # Adegan berdua butuh kolom lebih lebar, jadi jumlahnya dikurangi.
        COLS, W = (6, 9.2 / 6) if pair else (10, 0.92)
        cam.location.x = (COLS - 1) * W / 2
        other = mf.load(pair["with"]) if pair else None
        pieces = proxy.parts(H)
        a, b = span or (0, time[-1])
        if table[clip]["loop"] and not span:
            b *= (COLS - 1) / COLS
        verts, faces, mi, base = [], [], [], 0

        def put(v, f, mat, view, col):
            nonlocal base
            v = v @ turn(views[view]).T + [col * W, 0, TALL * (len(views) - 1 - view)]
            verts.append(v)
            faces.extend(tuple(x + base for x in q) for q in f)
            mi.extend([slots.index(mat)] * len(f))
            base += len(v)

        for col, t in enumerate(np.linspace(a, b, COLS)):
            i = min(int(round(t * 30)), len(time) - 1)
            for view in range(len(views)):
                for bone, v, f, mat in pieces:
                    put(P[bone][i] + (v - H[bone]) @ D[bone][i].T, f, mat, view, col)
                for v, f in proxy.props(clip, table[clip], i, time[i], D, P, H):
                    put(v, f, proxy.PROP, view, col)
                if other:
                    _, D2, P2, _ = other
                    for bone, v, f, mat in pieces:
                        w = P2[bone][i] + (v - H[bone]) @ D2[bone][i].T
                        put(w * [-1, -1, 1] - [0, pair["distance"], 0], f, mat, view, col)
                put(*proxy.box((0, 0, -0.012), (0.6, 0.6, 0.02)), proxy.PROP, view, col)
        me = bpy.data.meshes.new(clip)
        me.from_pydata(np.concatenate(verts).tolist(), [], faces)
        for s in slots:
            me.materials.append(mats[s])
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
        ob = bpy.data.objects.new(clip, me)
        sc.collection.objects.link(ob)
        folder = os.path.join(OUT, "preview") if not span else "/private/tmp/claude-501/s/189422828807/scratchpad/motion"
        sc.render.filepath = os.path.join(folder, f"{clip}.png")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)


main()
