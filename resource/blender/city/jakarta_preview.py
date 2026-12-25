"""Rakit layout.json dalam satu adegan Blender dan render bidikan tegak 9:16.

    Blender -b --factory-startup -P jakarta_preview.py -- [folder|-] [kamera ...] [--night] [--figure]

Aset yang belum ada diganti kotak abu. Satu mesh dipakai bersama semua salinannya,
jadi ratusan gedung tetap muat di memori.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jakarta_kit import *  # noqa: F403

CITY = clay.GLB / "city"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
night = "--night" in argv
figure = "--figure" in argv
argv = [a for a in argv if not a.startswith("--")]
out = Path(argv[0]) if argv and argv[0] != "-" else CITY / "preview"
out.mkdir(parents=True, exist_ok=True)
cams = json.loads((CITY / "jakarta_cameras.json").read_text())
want = argv[1:] or list(cams)

clay.reset()
items = json.loads((CITY / "layout.json").read_text())
to_blender = Matrix.Rotation(math.pi / 2, 4, "X")
protos, total, missing = {}, 0, set()


def load(asset):
    for d in ("city", "props", "sets"):
        f = clay.GLB / d / f"{asset}.glb"
        if f.exists():
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(f))
            bpy.context.view_layer.update()
            new = [o for o in bpy.data.objects if o not in before]
            meshes = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
            for o in new:
                bpy.data.objects.remove(o)
            bpy.context.view_layer.update()
            return meshes
    missing.add(asset)
    ob = clay.box(asset, (.5, .5, .8), material=clay.mat("missing", "#888888"))
    me = ob.data
    bpy.data.objects.remove(ob)
    return [(me, Matrix())]


for e in items:
    a = e["asset"]
    if a not in protos:
        protos[a] = load(a)
    x, y, z = e["pos"]
    s = e["scale"] if isinstance(e["scale"], list) else [e["scale"]] * 3
    M = Matrix.LocRotScale(Vector((x, -z, y)), Euler((0, 0, e["rotY"])), Vector((s[0], s[2], s[1])))
    for me, mw in protos[a]:
        o = bpy.data.objects.new(a, me)
        o.matrix_world = M @ mw
        bpy.context.scene.collection.objects.link(o)
        total += sum(len(p.vertices) - 2 for p in me.polygons) if "tris" not in me else 0
print("BENDA", len(items), "aset", len(protos), "hilang", sorted(missing))
uniq = {a: sum(len(p.vertices) - 2 for me, _ in ms for p in me.polygons) for a, ms in protos.items()}
print("SEGITIGA unik", sum(uniq.values()), "tersebar", sum(uniq[e["asset"]] for e in items))

# Orang-orangan 1,60 m buat mengecek skala.
fig = clay.mat("figure", "#6E8052")
skin = clay.mat("figure_skin", "#CF9163")
for x, y, z in ((-3.0, 1.05, 0), (-13, -.3, 0), (3.2, .3, 0), (-1.8, 10.2, 8.6), (-4.4, 1.98, 3.0), (-40.8, -2, 0), (34, 1.5, 0)) if figure else ():
    clay.blob("body", (.5, .42, .85), (x, y, z + .62), fig)
    clay.blob("head", (.52, .5, .54), (x, y, z + 1.32), skin)

for m in bpy.data.materials:
    if m.name.startswith("glow_") and m.node_tree:
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Emission Strength"].default_value = 1.6 if night else 0

cams["_south"] = {"eye": [-11, 1.6, -1.2], "target": [-6, 2.0, 3], "lens": 22}
cams["_branch"] = {"eye": [-10.0, 1.5, .8], "target": [-10.1, 1.5, -8], "lens": 24}
for name in want:
    c = cams[name]
    try:  # oklusi ruang, supaya sudut dan kolong terbaca
        e = bpy.context.scene.eevee
        e.use_raytracing = True
        e.ray_tracing_options.trace_max_roughness = 0
        e.fast_gi_method = "AMBIENT_OCCLUSION_ONLY"
        e.fast_gi_distance = 1.2
    except (AttributeError, TypeError) as err:
        print("AO tidak tersedia:", err)
    conv = lambda p: (p[0], -p[2], p[1])  # noqa: E731
    path = out / f"jakarta_{name}{'_night' if night else ''}.jpg"
    clay.preview(path, conv(c["eye"]), conv(c["target"]), size=(1080, 1920), lens=c["lens"], samples=32, floor=False)
    sc = bpy.context.scene
    sun = bpy.data.objects["pv_sun"].data
    # Kabut tipis dari jarak, supaya menara jauh mundur seperti di runtime.
    if night:
        sun.energy, sun.color = .35, (.55, .65, 1)
        bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
        bg.inputs[0].default_value = (.06, .08, .16, 1)
        bg.inputs[1].default_value = .8
        bpy.ops.render.render(write_still=True)
