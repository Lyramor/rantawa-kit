"""Rakit kampung dari GLB hasil ekspor lalu foto dari beberapa sudut.

    Blender -b --factory-startup -P kampung_preview.py -- <keluar> <sudut|asset:nama> ... [--assets a,b]

Yang dirender berkas akhirnya, bukan adegan pembuatnya, jadi masalah ekspor ikut kelihatan.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kampung_land as L  # noqa: E402
from kampung_lib import Build, blob, clay, lathe  # noqa: E402

CITY = clay.GLB / "city"
G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
VIEWS = json.loads((CITY / "kampung_cameras.json").read_text()) if (CITY / "kampung_cameras.json").exists() else {}


def load(asset):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(CITY / f"{asset}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in o.users_collection:
            c.objects.unlink(o)
    return [(o.name, o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]


def haze_materials(k):
    """Kabut jarak per material; mirip FogExp2 di three.js dan tidak memadamkan matahari."""
    for m in bpy.data.materials:
        if not m.use_nodes or m.get("hazed"):
            continue
        m["hazed"] = 1
        nt = m.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        if not out or not out.inputs[0].links:
            continue
        src = out.inputs[0].links[0].from_socket
        cam, mul, exp, sub = (nt.nodes.new(t) for t in ("ShaderNodeCameraData", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeMath"))
        mul.operation, exp.operation, sub.operation = "MULTIPLY", "EXPONENT", "SUBTRACT"
        mul.inputs[1].default_value, sub.inputs[0].default_value = -k, 1
        em, mx = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeMixShader")
        em.inputs[0].default_value = (.80, .79, .70, 1)
        nt.links.new(cam.outputs["View Distance"], mul.inputs[0])
        nt.links.new(mul.outputs[0], exp.inputs[0])
        nt.links.new(exp.outputs[0], sub.inputs[1])
        nt.links.new(sub.outputs[0], mx.inputs[0])
        nt.links.new(src, mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs[0])


def proxy(x, y, z):
    """Orang-orangan 1,60 m tiga kepala, cuma buat ukuran."""
    b = Build("proxy")
    b.put(blob(.56, .56, .54, 3), "skin_2", (x, y + 1.33, z), mat="cloth")
    b.put(lathe([(.17, 0), (.2, .1), (.17, .5), (.23, .7), (.2, .98), (.1, 1.08)], 20), "orange", (x, y, z), mat="cloth")
    return b.build()


def setup(size):
    sc = bpy.context.scene
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle, sun.data.color = 3.4, .06, (1, .84, .64)
    sun.rotation_euler = (math.radians(50), 0, math.radians(-42))
    sc.collection.objects.link(sun)
    w = sc.world = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc, sep, ramp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    ramp.color_ramp.elements[0].color = (.86, .80, .66, 1)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = .55, (.40, .60, .74, 1)
    bg.inputs[1].default_value = .85
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_end, cam.data.sensor_fit = 900, "VERTICAL"
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = 24
    sc.eevee.shadow_pool_size = "512"
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    return cam


def shoot(cam, path, eye, target, fov=42):
    e, t = G2B @ Vector(eye), G2B @ Vector(target)
    cam.location = e
    cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle_y = math.radians(fov)
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    print("SHOT", path)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    clay.reset()
    names = args[1:]
    if names and names[0].startswith("asset:"):
        # Satu aset di lantai polos: depan-serong, samping, belakang.
        cam = setup((900, 900))
        for nm in names:
            a = nm.split(":")[1]
            parts = load(a)
            obs = []
            for n, me, mw in parts:
                o = bpy.data.objects.new(n, me)
                o.matrix_world = mw
                bpy.context.scene.collection.objects.link(o)
                obs.append(o)
            pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
            lo = Vector([min(p[i] for p in pts) for i in range(3)])
            hi = Vector([max(p[i] for p in pts) for i in range(3)])
            c, rad = (lo + hi) / 2, (hi - lo).length / 2
            obs.append(proxy(hi.x + .4, 0, 0))
            fl = clay.box("floor", (200, 200, .02), (0, 0, min(lo.z, 0) - .03), clay.mat("pv_floor", "#DCCBA8"), r=0)
            obs.append(fl)
            for tag, yaw in (("front", .5), ("side", 1.9), ("back", 3.5)):
                d = Vector((math.sin(yaw), -math.cos(yaw), .42)).normalized() * max(rad, 1) * 3.1
                e = c + d
                cam.location = e
                cam.rotation_euler = (c - e).to_track_quat("-Z", "Y").to_euler()
                cam.data.angle_y = math.radians(38)
                bpy.context.scene.render.filepath = str(out / f"{a}_{tag}.jpg")
                bpy.ops.render.render(write_still=True)
            for o in obs:
                bpy.data.objects.remove(o)
        return
    only = None
    if "--assets" in names:
        i = names.index("--assets")
        only = names[i + 1].split(",")
        names = names[:i]
    cam = setup((1080, 1920))
    lay = json.loads((CITY / "layout_kampung.json").read_text()) if (CITY / "layout_kampung.json").exists() else []
    if only:
        lay = [e for e in lay if e["asset"] in only] + [dict(asset=a, pos=[0, 0, 0], rotY=0, scale=1) for a in only
                                                        if a not in {e["asset"] for e in lay}]
    lib, total, per = {}, 0, {}
    for e in lay:
        a = e["asset"]
        if a not in lib:
            lib[a] = load(a)
        s = e.get("scale", 1)
        m = G2B @ Matrix.LocRotScale(Vector(e["pos"]), Euler((0, e["rotY"], 0)), Vector((s, s, s))) @ G2B.inverted()
        for n, me, mw in lib[a]:
            o = bpy.data.objects.new(n, me)
            o.matrix_world = m @ mw
            bpy.context.scene.collection.objects.link(o)
            n_ = len(me.loop_triangles) or sum(len(p.vertices) - 2 for p in me.polygons)
            total += n_
            per[a] = per.get(a, 0) + n_
    print("PER", sorted(per.items(), key=lambda q: -q[1])[:28])
    # Siang hari: jendela dan lampu mati, sama seperti yang dilakukan runtime.
    for m in bpy.data.materials:
        if m.name.startswith("glow_") and "fire" not in m.name:
            next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 0
    print("SCENE tris", total, "entries", len(lay))
    haze_materials(.0017)
    for n in names or VIEWS:
        v = VIEWS[n]
        for p in v.get("people", []):
            proxy(p[0], p[1] if len(p) > 2 else float(L.ground(p[0], p[1])), p[-1])
        haze_materials(.0017)
        shoot(cam, out / f"kampung_{n}.jpg", v["eye"], v["target"], v.get("fov", 42))
        for o in [o for o in bpy.data.objects if o.name.startswith("proxy")]:
            bpy.data.objects.remove(o)


main()
