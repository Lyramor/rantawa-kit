"""Pustaka bentuk dan material bersama, supaya semua aset Rantawa satu gaya.

Sumbu Blender: Z ke atas, depan -Y, satuan meter. Semua fungsi bentuk
mengembalikan object yang transform-nya sudah menempel di mesh.
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
GLB = ROOT / "resource" / "glb"

PALETTE = dict(
    cream="#F3E3C7", mint="#BFD8C2", peach="#EFC2A0", blue="#A9C6D3",
    roof="#C4623F", concrete="#B9AFA3", asphalt="#6F6A6B", wood="#9A6A42",
    leaf="#7FA35B", ink="#3A302C", white="#FAF3E8", mustard="#E0A63A",
    orange="#D9773F", red="#B5483A", teal="#4E9A94", moss="#6E8052",
    plum="#6B4A63", metal="#9DA0A0",
    skin_1="#E3AC7E", skin_2="#CF9163", skin_3="#B97A4E", skin_4="#99603B",
)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def linear(hex_):
    """Hex sRGB ke RGBA linear. Principled minta linear; kalau lupa, pucat."""
    h = PALETTE.get(hex_, hex_).lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c], 1)


def mat(name, color, rough=0.85, metal=0.0, glow=0.0, alpha=1.0, image=None):
    """Material Principled, dipakai ulang kalau namanya sama."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = linear(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if glow:
        b.inputs["Emission Color"].default_value = linear(color)
        b.inputs["Emission Strength"].default_value = glow
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = image
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return m


def _object(name, bm, material, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        me.materials.append(material)
    return ob


def box(name, size, at=(0, 0, 0), material=None, r=0.02, seg=2, rot=(0, 0, 0)):
    """Kotak bertepi bulat. `at` = titik tengah ALASNYA, biar gampang ditaruh."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], (v.co.z + 0.5) * size[2]))
    r = min(r, min(size) * 0.49)
    if r > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=0.5, affect="EDGES")
    ob = _object(name, bm, material)
    # Muka besar tetap rata, cuma tepinya yang halus.
    ob.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
    return place(ob, at, rot)


def lathe(name, profile, at=(0, 0, 0), material=None, seg=24, rot=(0, 0, 0)):
    """Benda putar dari profil [(radius, z), ...], dari bawah ke atas."""
    bm = bmesh.new()
    rings = []
    for rad, z in profile:
        if rad < 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((rad * math.cos(a), rad * math.sin(a), z))
                          for a in (2 * math.pi * i / seg for i in range(seg))])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            quad = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            uniq = list(dict.fromkeys(quad))
            if len(uniq) > 2:
                bm.faces.new(uniq)
    for ring in (rings[0], rings[-1]):
        if len(ring) > 1:
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return place(_object(name, bm, material), at, rot)


def tube(name, points, radius=0.02, material=None, seg=8, smooth=True):
    """Pipa mengikuti titik: kabel, gagang, pagar, dahan."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = max(1, seg // 4)
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if smooth and len(points) > 2 else "POLY")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    if sp.type == "NURBS":
        sp.use_endpoint_u = True
        sp.order_u = 3
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        cu.materials.append(material)
    return to_mesh(ob)


def blob(name, size, at=(0, 0, 0), material=None, sub=3, rot=(0, 0, 0)):
    """Elipsoid halus; `size` = diameter tiap sumbu, `at` = titik tengah."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=0.5)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    return place(_object(name, bm, material), at, rot)


def place(ob, at=(0, 0, 0), rot=(0, 0, 0)):
    ob.location, ob.rotation_euler = at, rot
    return apply(ob)


def _select(obs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def apply(ob):
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.matrix_world.identity()
    return ob


def to_mesh(ob):
    """Bakar modifier atau kurva jadi mesh biasa."""
    _select([ob])
    bpy.ops.object.convert(target="MESH")
    return bpy.context.view_layer.objects.active


def join(obs, name):
    """Gabung jadi satu object; tiap material jadi satu primitive di glTF."""
    obs = [to_mesh(o) for o in obs]
    _select(obs)
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob


def mark(name, at, yaw=0.0):
    """Titik interaksi. yaw 0 = menghadap depan (-Y)."""
    e = bpy.data.objects.new(f"mark_{name}", None)
    e.location, e.rotation_euler = at, (0, 0, yaw)
    e.empty_display_size = 0.2
    bpy.context.scene.collection.objects.link(e)
    return e


def tris(obs=None):
    dg = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in obs or bpy.context.scene.objects:
        if o.type == "MESH":
            me = o.evaluated_get(dg).to_mesh()
            total += sum(len(p.vertices) - 2 for p in me.polygons)
    return total


def export(rel, obs=None):
    """Ekspor ke resource/glb/<rel>.glb. Pratinjau (lampu, kamera) tidak ikut."""
    path = GLB / f"{rel}.glb"
    path.parent.mkdir(parents=True, exist_ok=True)
    _select(obs or [o for o in bpy.context.scene.objects if not o.get("preview")])
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_apply=True,
                              export_yup=True, export_animations=False, export_image_format="AUTO")
    print(f"EXPORT {rel}.glb {path.stat().st_size / 1024:.0f} KB, {tris()} tris")
    return path


def preview(path, eye, target, size=(1080, 1080), lens=50, samples=32, floor=True):
    """Render EEVEE dengan cahaya hangat baku, buat menilai bentuk."""
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.get("preview")]:
        bpy.data.objects.remove(o)

    def tag(o):
        o["preview"] = True
        sc.collection.objects.link(o)
        return o

    sun = tag(bpy.data.objects.new("pv_sun", bpy.data.lights.new("pv_sun", "SUN")))
    sun.data.energy, sun.data.angle, sun.data.color = 3.2, 0.12, (1, 0.86, 0.68)
    sun.rotation_euler = (math.radians(52), 0, math.radians(-38))
    cam = tag(bpy.data.objects.new("pv_cam", bpy.data.cameras.new("pv_cam")))
    cam.location, cam.data.lens = eye, lens
    cam.data.clip_end = 1000
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    if floor:
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60)
        f = _object("pv_floor", bm, mat("pv_floor", "#E4D3B8"))
        f.location.z = -0.002
        f["preview"] = True
    w = sc.world or bpy.data.worlds.new("pv")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.72, 0.78, 0.86, 1)
    bg.inputs[1].default_value = 0.75
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = samples
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
