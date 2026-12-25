"""Alat bersama tiga set interior: kain empuk, kertas berlukis, dinding berlubang,
pengelompokan node, dan kamera uji 9:16. Bentuk dasarnya tetap dari clay.py."""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lib"))
import clay as c  # noqa: E402

TEX = HERE / "tex"
ATLAS = json.loads((TEX / "atlas.json").read_text())
PI = math.pi

# nama: (warna, roughness, metal). Dikumpulkan di sini supaya bahan yang sama di
# tiga set tampil sama, dan jumlah materialnya tidak beranak-pinak.
MATS = {
    "wood": ("wood", .8, 0), "wood_dark": ("#6E4A32", .8, 0), "wood_light": ("#C99F70", .8, 0),
    "cream": ("cream", .75, 0), "white": ("white", .6, 0), "ink": ("ink", .7, 0), "grey": ("#A9A39B", .75, 0),
    "ceramic": ("#F7EFE2", .3, 0), "ceramic_blue": ("#8FB6C2", .3, 0), "ceramic_green": ("#9CBE9F", .35, 0),
    "plastic_red": ("#C65A45", .45, 0), "plastic_blue": ("#5D93B0", .45, 0), "plastic_teal": ("teal", .45, 0),
    "plastic_yellow": ("mustard", .45, 0), "plastic_green": ("#86AD6C", .45, 0), "plastic_pink": ("#DD9A93", .45, 0),
    "plastic_dark": ("#4B4644", .55, 0), "plastic_grey": ("#CFC7BA", .5, 0),
    "paint_mint": ("mint", .9, 0), "paint_peach": ("peach", .9, 0), "paint_cream": ("#F4E6CD", .9, 0),
    "paint_teal": ("#7FAAA0", .85, 0), "paint_blue": ("blue", .85, 0), "paint_line": ("#C98A62", .85, 0),
    "paint_cool": ("#E3E4DC", .9, 0), "paint_ceiling": ("#F6EDDC", .95, 0), "concrete": ("concrete", .95, 0),
    "metal_steel": ("#B9BAB6", .35, .55), "metal_dark": ("#5C5856", .45, .4), "metal_brass": ("#C99A4B", .4, .5),
    "cloth_moss": ("moss", 1, 0), "cloth_orange": ("#C96B3B", 1, 0), "cloth_blue": ("#7D9DB0", 1, 0),
    "cloth_cream": ("#EBD9BC", 1, 0), "cloth_mustard": ("#D9A24A", 1, 0), "cloth_plum": ("plum", 1, 0),
    "cloth_brick": ("#B8604A", 1, 0), "cloth_grey": ("#8E9391", 1, 0), "cloth_teal": ("#5F9C96", 1, 0),
    "cloth_navy": ("#46586B", 1, 0), "leaf_a": ("leaf", .8, 0), "leaf_b": ("#5F8A54", .8, 0), "leaf_c": ("#A8BE6E", .8, 0),
    "terracotta": ("roof", .85, 0), "soil": ("#5A4335", 1, 0), "cardboard": ("#C39A6B", .95, 0),
    "paper": ("white", .95, 0), "rice": ("#FBF4E4", .8, 0), "fried": ("#D08A3C", .7, 0), "fried_dark": ("#A85F2C", .7, 0),
    "sauce_red": ("#B8402C", .35, 0), "sauce_brown": ("#7A4527", .4, 0), "egg": ("#F6E8CF", .5, 0), "yolk": ("#EBAA3C", .5, 0),
    "chili": ("#C8392B", .5, 0), "coffee": ("#4B3025", .3, 0), "tea": ("#B9682F", .25, 0),
}
GLASS = {"glass_clear": ("#DDEBE8", .16), "glass_blue": ("#A9CFD6", .3), "glass_frost": ("#E6EFEA", .5)}


def M(name):
    if name in GLASS:
        color, alpha = GLASS[name]
        return c.mat(name, color, rough=.12, alpha=alpha)
    if name.startswith("glow_"):
        return c.mat(name, {"glow_cool": "#F3F6EE", "glow_flame": "#7FB4D8", "glow_red": "#E8604A"}.get(name, "#FFE3AE"), glow=2.2)
    color, rough, metal = MATS[name]
    return c.mat(name, color, rough, metal)


def tube(name, points, radius=.02, material=None, seg=8, smooth=True, res=4):
    """Pipa seperti clay.tube, tapi lekuknya lebih hemat segitiga. Kabel dan
    gagang di interior ini ratusan ruas, versi aslinya bikin anggaran jebol."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.use_fill_caps = "3D", radius, True
    cu.bevel_resolution = 0 if radius < .0085 else max(1, seg // 4 - (radius < .012))
    cu.resolution_u = res
    sp = cu.splines.new("NURBS" if smooth and len(points) > 2 else "POLY")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    if sp.type == "NURBS":
        sp.use_endpoint_u, sp.order_u = True, 3
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        cu.materials.append(material)
    return c.to_mesh(ob)


_plain_join = c.join


def join(obs, name):
    """Join bawaan membuang UV kalau object pertamanya tidak punya UV, jadi
    semua dikasih UV kosong dulu. Tanpa ini semua gambar jadi krem polos."""
    obs = [c.to_mesh(o) for o in obs]
    for o in obs:
        if not o.data.uv_layers:
            o.data.uv_layers.new(name="UVMap")
    return _plain_join(obs, name)


_plain_box = c.box


def box(name, size, at=(0, 0, 0), material=None, r=.02, seg=2, rot=(0, 0, 0)):
    """Bevel mungil cukup satu ruas; bedanya tidak kelihatan, segitiganya separuh."""
    return _plain_box(name, size, at, material, r, 1 if r <= .009 else seg, rot)


c.tube, c.join, c.box = tube, join, box


def image(file):
    return bpy.data.images.get(file) or bpy.data.images.load(str(TEX / file))


def T(name, rough=.9, prefix="tile_"):
    """Material pola berulang. Kain diberi awalan cloth_ sesuai kontrak."""
    return c.mat(f"{prefix}{name}", "white", rough, image=image(f"tile_{name}.png"))


def P(set_, page, screen=False):
    """Material atlas kertas. Layar pakai awalan `screen_`, bukan glow_, karena
    runtime mematikan glow_ di siang hari sedangkan laptop tetap menyala."""
    name = f"{'screen' if screen else 'print'}_{set_}_{page}"
    fresh = name not in bpy.data.materials
    m = c.mat(name, "white", .55 if screen else .9, image=image(f"{set_}_atlas_{page}.png"))
    if screen and fresh:
        t = next(n for n in m.node_tree.nodes if n.type == "TEX_IMAGE")
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        m.node_tree.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = .55
    return m


# ------------------------------------------------------------------ mesh dasar
def surface(name, nu, nv, fn, material, uv=None, close_u=False):
    """Lembar grid dari fungsi fn(u, v) -> xyz, u dan v 0..1. uv(u, v) opsional."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new("UVMap") if uv else None
    cols = nu if close_u else nu + 1
    vs = [[bm.verts.new(fn(i / nu, j / nv)) for j in range(nv + 1)] for i in range(cols)]
    for i in range(nu):
        for j in range(nv):
            idx = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            f = bm.faces.new([vs[a % cols][b] for a, b in idx])
            if uv:
                for loop, (a, b) in zip(f.loops, idx):
                    loop[lay].uv = uv(a / nu, b / nv)
    return c._object(name, bm, material)


def uv_box(ob, scale=1.0, turn=False, material=None):
    """UV kotak dari posisi: 1 satuan tekstur = `scale` meter."""
    ob = c.to_mesh(ob)
    if material:
        ob.data.materials.clear()
        ob.data.materials.append(material)
    lay = ob.data.uv_layers.get("UVMap") or ob.data.uv_layers.new(name="UVMap")
    for p in ob.data.polygons:
        n = [abs(x) for x in p.normal]
        ax = n.index(max(n))
        for li in p.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            u, v = ((co.y, co.z), (co.x, co.z), (co.x, co.y))[ax]
            lay.data[li].uv = ((v, u) if turn else (u, v))
            lay.data[li].uv /= scale
    return ob


def wood_box(name, size, at=(0, 0, 0), r=.02, rot=(0, 0, 0), seg=2, tile="wood", scale=.7):
    """Kotak kayu, seratnya otomatis ikut sisi terpanjang."""
    ob = c.box(name, size, (0, 0, 0), None, r, seg)
    ob = uv_box(ob, scale, turn=False, material=T(tile, .8))
    long_ = list(size).index(max(size))
    lay = ob.data.uv_layers["UVMap"]
    for p in ob.data.polygons:
        n = [abs(x) for x in p.normal]
        ax = n.index(max(n))
        axes = [i for i in range(3) if i != ax]
        u = long_ if long_ in axes else axes[0]
        v = next(i for i in axes if i != u)
        for li in p.loop_indices:
            co = ob.data.vertices[ob.data.loops[li].vertex_index].co
            lay.data[li].uv = ((co[u] + at[0] + at[2] * .37) / scale, (co[v] + at[1] * 1.3 + at[2]) / scale)
    return c.place(ob, at, rot)


def art(set_, name, width, at, rot=(0, 0, 0), curl=0.0, screen=False, crop=None, height=None):
    """Kertas atau layar bergambar, `at` = titik tengahnya, menghadap -Y.
    `curl` mengangkat tepi bawahnya sedikit supaya kelihatan kertas beneran."""
    reg = ATLAS[set_][name]
    u0, v0, u1, v1 = reg["uv"]
    if crop:
        a, b, cc, d = crop
        u0, u1 = u0 + (u1 - u0) * a, u0 + (u1 - u0) * cc
        v0, v1 = v0 + (v1 - v0) * b, v0 + (v1 - v0) * d
    h = height or width / reg["aspect"]
    n = 6 if curl else 1

    def fn(u, v):
        lift = curl * (1 - v) ** 3 * (.6 + .4 * u)
        return ((u - .5) * width, -lift, (v - .5) * h)
    ob = surface(name, 2 if curl else 1, n, fn, P(set_, reg["page"], screen), lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v))
    return c.place(ob, at, rot)


def art_disc(set_, name, radius, at, rot=(0, 0, 0)):
    """Gambar bulat (muka jam), supaya sudut kertasnya tidak nongol dari bingkai."""
    reg = ATLAS[set_][name]
    u0, v0, u1, v1 = reg["uv"]

    def fn(u, v):
        a = -u * 2 * PI
        return (radius * v * math.cos(a), 0, radius * v * math.sin(a))

    def uv(u, v):
        x, _, z = fn(u, v)
        return ((u0 + u1) / 2 + x / radius * (u1 - u0) / 2, (v0 + v1) / 2 + z / radius * (v1 - v0) / 2)
    return c.place(weld(surface(name, 28, 1, fn, P(set_, reg["page"]), uv), .0002), at, rot)


def label(set_, name, radius, z, height, at=(0, 0, 0), arc=PI, seg=14, yaw=0, rot=None):
    """Label melingkar di badan botol atau kaleng, tengahnya menghadap -Y."""
    reg = ATLAS[set_][name]
    u0, v0, u1, v1 = reg["uv"]

    def fn(u, v):
        a = -PI / 2 + (u - .5) * arc + yaw
        return (math.cos(a) * radius, math.sin(a) * radius, z + v * height)
    ob = surface(name, seg, 1, fn, P(set_, reg["page"]), lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v))
    return c.place(ob, at, rot or (0, 0, 0))


def fuse(obs, name, voxel=.012, smooth=6, target=None, material=None):
    """Lebur beberapa bentuk jadi satu gumpalan mulus, seperti clay yang dipijat."""
    ob = c.join(obs, name)
    mod = ob.modifiers.new("r", "REMESH")
    mod.mode, mod.voxel_size, mod.use_smooth_shade = "VOXEL", voxel, True
    mod = ob.modifiers.new("s", "SMOOTH")
    mod.factor, mod.iterations = .5, smooth
    ob = c.to_mesh(ob)
    if target:
        reduce_to(ob, target)
        ob = c.to_mesh(ob)
    if material:
        ob.data.materials.clear()
        ob.data.materials.append(material)
        for p in ob.data.polygons:
            p.material_index = 0
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def reduce_to(ob, target):
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n > target:
        ob.modifiers.new("d", "DECIMATE").ratio = target / n
    return ob


def warp(ob, fn):
    for v in ob.data.vertices:
        v.co = fn(v.co.copy())
    ob.data.update()
    return ob


def wob(co, scale, amp, seed=0):
    """Tonjolan acak halus yang selalu sama tiap skrip dijalankan."""
    return noise.noise(Vector(co) * scale + Vector((seed * 7.3, seed * 3.1, seed))) * amp


# ------------------------------------------------------------------ kain empuk
def pillow(name, size, material, at=(0, 0, 0), rot=(0, 0, 0), seed=1, n=22, uv_scale=.45):
    """Bantal: tengah gembung, sisi agak masuk, sudut lancip, kerut di pinggir."""
    w, d, h = size

    def side(sgn):
        def fn(u, v):
            a, b = u * 2 - 1, v * 2 - 1
            # Titik grid dirapatkan ke tepi supaya lengkungnya halus.
            a, b = math.sin(a * PI / 2), math.sin(b * PI / 2)
            puff = max(0, (1 - a ** 4) * (1 - b ** 4)) ** .42
            x = a * w / 2 * (1 - .07 * (1 - b * b))
            y = b * d / 2 * (1 - .09 * (1 - a * a))
            edge = 1 - puff
            wr = math.sin((a * 9 + b * 5) + 3 * noise.noise(Vector((a * 2, b * 2, seed)))) * .05 * puff * (.25 + edge)
            wr += noise.noise(Vector((a * 1.5, b * 1.5, seed + sgn * 5))) * .12 * puff
            return (x, y, sgn * h / 2 * puff * (1 + wr) + (0 if sgn > 0 else h * .06 * puff))
        return fn
    uv = (lambda u, v: (u * w / uv_scale, v * d / uv_scale))
    a = surface(name, n, n, side(1), material, uv)
    b = surface(name, n, n, side(-1), material, uv)
    b.data.flip_normals()
    ob = c.join([a, b], name)
    weld(ob, .0008)
    return c.place(ob, at, rot)


def weld(ob, dist=.0005):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=dist)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def bolster(name, length, radius, stripes, at=(0, 0, 0), rot=(0, 0, 0), sag=.03):
    """Guling sepanjang X: ujungnya dikerut lalu diikat, badannya sedikit melengkung."""
    nu, nv = 40, 22

    def fn(u, v):
        t = u * 2 - 1
        t = math.copysign(1 - (1 - abs(t)) ** 1.5, t)
        a = v * 2 * PI
        end = max(0, (abs(t) - .8) / .2)
        r = radius * math.sqrt(max(0, 1 - end ** 2.6)) + .012 * (end > .999)
        pucker = math.sin(a * 12) * .055 * end * (1 - end * .5)
        roll = noise.noise(Vector((t * 3, math.cos(a) * .8, math.sin(a) * .8))) * .07
        r *= 1 + pucker + roll
        x = t * length / 2 * (1 - .035 * end ** 6)
        return (x, r * math.cos(a), r * math.sin(a) * .93 - sag * t * t)
    ob = surface(name, nu, nv, lambda u, v: fn(u, v), stripes[0])
    weld(ob, .0005)
    for m in stripes[1:]:
        ob.data.materials.append(m)
    # Garis kain dibikin dari muka mesh, jadi tepinya selalu bersih.
    for p in ob.data.polygons:
        x = abs(p.center.x) / (length / 2)
        p.material_index = 1 if x > .9 else (2 if .74 < x < .79 else 0)
    return c.place(ob, at, rot)


def cushion(name, size, material, at=(0, 0, 0), r=.05, lumps=.006, tuft=None, uv=None, seg=4, cuts=12):
    """Kotak busa: tepi bulat, permukaan agak bergelombang. tuft=(jarak, dalam)."""
    ob = c.box(name, size, (0, 0, 0), material, r, seg)
    ob.modifiers.clear()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for axis in range(2):
        n = max(2, int(cuts * size[axis] / max(size)))
        for i in range(1, n):
            q = -size[axis] / 2 + r + (size[axis] - 2 * r) * i / n
            no = Vector([1 if k == axis else 0 for k in range(3)])
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=no * q, plane_no=no)
    bm.to_mesh(ob.data)
    bm.free()

    def fn(co):
        top = max(0, min(1, co.z / size[2]))
        dz = wob(co, 5, lumps, 2) * top
        if tuft:
            step, deep = tuft
            dz -= deep * top * (.5 + .5 * math.cos(co.x / step * 2 * PI)) ** 5 * (.5 + .5 * math.cos(co.y / step * 2 * PI)) ** 5
        side = 1 + .012 * math.sin(top * PI)
        return Vector((co.x * side, co.y * side, co.z + dz))
    warp(ob, fn)
    for p in ob.data.polygons:
        p.use_smooth = True
    if uv:
        ob = uv_box(ob, uv)
    return c.place(ob, at)


def drop_cloth(name, w, d, res, start, colliders, material, frames=55, thick=.012, target=None, pins=None, uv=None, stiff=6, mass=.3):
    """Kain dijatuhkan sungguhan pakai simulasi, terus dibekukan jadi mesh.
    start(u, v) -> posisi awal; pins(u, v) -> True kalau titiknya digantung."""
    ob = surface(name, int(res * w / max(w, d)), int(res * d / max(w, d)), start, material, uv or (lambda u, v: (u * w / .5, v * d / .5)))
    tmp = []
    for col in colliders:
        dup = col.copy()
        dup.data = col.data.copy()
        bpy.context.scene.collection.objects.link(dup)
        dup = c.to_mesh(dup)
        dup.modifiers.new("col", "COLLISION")
        dup.collision.thickness_outer = .012
        dup.collision.cloth_friction = 25
        tmp.append(dup)
    mod = ob.modifiers.new("cloth", "CLOTH")
    s = mod.settings
    s.quality, s.mass = 6, mass
    s.tension_stiffness = s.compression_stiffness = 18
    s.shear_stiffness, s.bending_stiffness = 8, stiff
    s.air_damping = 2
    mod.collision_settings.use_self_collision = True
    mod.collision_settings.self_distance_min = .012
    mod.collision_settings.distance_min = .008
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    if pins:
        vg = ob.vertex_groups.new(name="pin")
        nu, nv = int(res * w / max(w, d)), int(res * d / max(w, d))
        ids = [i * (nv + 1) + j for i in range(nu + 1) for j in range(nv + 1) if pins(i / nu, j / nv)]
        vg.add(ids, 1, "REPLACE")
        s.vertex_group_mass = "pin"
    sc = bpy.context.scene
    for f in range(1, frames + 1):
        sc.frame_set(f)
    ob = c.to_mesh(ob)
    sc.frame_set(1)
    for t in tmp:
        bpy.data.objects.remove(t)
    ob.vertex_groups.clear()
    m = ob.modifiers.new("s", "SMOOTH")
    m.factor, m.iterations = .5, 3
    m = ob.modifiers.new("t", "SOLIDIFY")
    m.thickness, m.offset = thick, 1
    m = ob.modifiers.new("b", "SMOOTH")
    m.factor, m.iterations = .4, 1
    ob = c.to_mesh(ob)
    if target:
        ob = c.to_mesh(reduce_to(ob, target))
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def curtain(name, width, height, material, at, folds=7, depth=.03, tie=None, seed=0, nv=22, uv_scale=.35):
    """Tirai menggantung. tie=(tinggi, lebar_ikat, arah) menariknya ke satu sisi."""
    nu = folds * 8

    def fn(u, v):
        drop = 1 - v
        amp = depth * (.55 + .45 * drop + .25 * noise.noise(Vector((u * 3, drop * 2, seed))))
        x = (u - .5) * width
        if tie:
            tz, tw, side = tie
            k = math.exp(-((v * height - tz) / (height * .3)) ** 2)
            if v * height < tz:
                k = max(k, .62)
            x = x * (1 - k) + (side * (width / 2 - tw / 2) + (u - .5) * tw) * k
        y = amp * math.sin(u * folds * 2 * PI + .6 * math.sin(drop * 2.5 + seed))
        return (x, y, v * height + .006 * math.sin(u * folds * 2 * PI))
    ob = surface(name, nu, nv, fn, material, lambda u, v: (u * width * 1.5 / uv_scale, v * height / uv_scale))
    # Tidak ditebalkan: materialnya dua sisi, dan tirai paling boros segitiga.
    return c.place(ob, at)


def on_surface(ob, pts, lift=.004):
    """Tempelkan titik (x, z) ke permukaan depan benda: jahitan, ritsleting."""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    tree = BVHTree.FromBMesh(bm)
    bm.free()
    out = []
    for x, z in pts:
        hit = tree.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))[0]
        if hit:
            out.append((x, hit.y - lift, z))
    return out


def poly_slab(name, pts, thick, material=None):
    """Bentuk pipih dari garis luar di bidang XZ."""
    bm = bmesh.new()
    a = [bm.verts.new((x, -thick / 2, z)) for x, z in pts]
    b = [bm.verts.new((x, thick / 2, z)) for x, z in pts]
    n = len(pts)
    f1, f2 = bm.faces.new(a), bm.faces.new(b[::-1])
    for i in range(n):
        bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    bmesh.ops.triangulate(bm, faces=[f1, f2])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return c._object(name, bm, material)


SHIRT = [(-.05, 0), (-.17, -.035), (-.29, -.20), (-.215, -.265), (-.165, -.20), (-.175, -.56), (.175, -.56), (.165, -.20), (.215, -.265), (.29, -.20), (.17, -.035), (.05, 0), (.0, -.035)]
LONG = [(-.06, 0), (-.17, -.04), (-.235, -.20), (-.255, -.50), (-.185, -.51), (-.165, -.24), (-.18, -.60), (.18, -.60), (.165, -.24), (.185, -.51), (.255, -.50), (.235, -.20), (.17, -.04), (.06, 0)]
PANTS = [(-.15, 0), (-.17, -.30), (-.16, -.72), (-.03, -.72), (0, -.24), (.03, -.72), (.16, -.72), (.17, -.30), (.15, 0)]


def garment(name, outline, material, at=(0, 0, 0), yaw=0, thick=.05, seed=1, hood=False, tilt=0, squeeze=1.0, target=1500, folds=26, trim=None, buttons=False):
    """Baju tergantung: garis luar dipijat jadi tebal dan mulus, lalu dilipat-lipat
    makin dalam ke arah bawah seperti kain yang ditarik beratnya sendiri."""
    parts = [poly_slab(name, [(x * squeeze, z) for x, z in outline], thick)]
    if hood:
        parts.append(c.blob("hood", (.24, .12, .20), (0, -.035, -.045), None, 3))
        parts.append(c.box("pouch", (.20, .05, .13), (0, -.03, -.50), None, .02))
    ob = fuse(parts, name, .011, 5)
    low = min(z for _, z in outline)

    def fn(co):
        k = min(1, max(0, co.z / low)) ** .8
        w = math.sin(co.x * folds + 3 * noise.noise(Vector((co.x * 4, co.z * 3, seed))) + seed)
        co.y += -.016 * k * w - .012 * k + wob(co, 6, .014, seed)
        co.x *= 1 - .10 * k * (.5 + .5 * math.sin(co.z * 9 + seed))
        return co
    warp(ob, fn)
    ob = c.to_mesh(reduce_to(ob, target))
    ob.data.materials.clear()
    ob.data.materials.append(material)
    # Semua digeser ke depan supaya sisi belakangnya tidak menembus dinding.
    back = max(v.co.y for v in ob.data.vertices)
    warp(ob, lambda co: Vector((co.x, co.y - back, co.z)))
    if trim:
        # Kerah dan jahitan ditempel ke permukaannya, biar terbaca sebagai baju.
        top = max(z for _, z in outline)
        lines = [[(math.cos(a) * .062 * squeeze, top - .022 - .05 * math.sin(a)) for a in (PI * k / 10 for k in range(11))],
                 [(x * squeeze, low + .035) for x in (-.15, -.10, -.05, 0, .05, .10, .15)]]
        if buttons:
            lines.append([(0, z / 100) for z in range(-9, int(low * 100) + 2, -4)])
        for k, pts in enumerate(lines):
            pts = on_surface(ob, pts, .001)
            if len(pts) > 2:
                c.join([ob, c.tube("seam", pts, (.011, .005, .006)[k], M(trim), 6, res=2)], name)
                ob = bpy.context.view_layer.objects.active
        if buttons:
            for x, y, z in on_surface(ob, [(0, -.13 - k * .09) for k in range(4)], .003):
                ob = c.join([ob, c.blob("button", (.016, .008, .016), (x, y, z), M("cream"), 1)], name)
    return c.place(ob, at, (0, tilt, yaw))


def hanger(at, yaw=0, material=None):
    m = material or M("plastic_blue")
    a = c.tube("hanger", [(0, 0, .10), (.03, 0, .13), (.0, 0, .155), (-.025, 0, .13)], .005, m, 6)
    b = c.tube("hanger", [(0, 0, .10), (0, 0, .055), (-.17, 0, -.035), (.17, 0, -.035), (0, 0, .055)], .006, m, 6, smooth=False)
    return [c.place(o, at, (0, 0, yaw)) for o in (a, b)]


# ------------------------------------------------------------------ node
class group:
    """Semua bentuk yang dibuat di dalam blok ini jadi satu node.

    Bikin bentuknya di sekitar (0,0,0) menghadap -Y, nanti nodenya ditaruh di
    `at`. Titik putar node jadi masuk akal, jadi kursi atau laptop bisa digeser."""

    def __init__(self, name, at=(0, 0, 0), yaw=0, parent=None):
        self.name, self.at, self.yaw, self.parent = name, at, yaw, parent

    def __enter__(self):
        self.before = set(bpy.context.scene.objects)
        return self

    def __exit__(self, et, ev, tb):
        if et:
            return False
        new = [o for o in bpy.context.scene.objects if o not in self.before and o.type == "MESH" and not o.get("node")]
        ob = c.join(new, self.name)
        ob["node"] = True
        ob.location, ob.rotation_euler = self.at, (0, 0, self.yaw)
        ob.parent = self.parent
        self.ob = ob
        return False


def node(name):
    return bpy.data.objects[name]


def clone(src, name, at, yaw=0, parent=None):
    """Salinan yang berbagi mesh, jadi berkas GLB tidak membengkak."""
    ob = bpy.data.objects.new(name, src.data)
    bpy.context.scene.collection.objects.link(ob)
    ob["node"] = True
    ob.location, ob.rotation_euler, ob.parent = at, (0, 0, yaw), parent
    return ob


def wall(p0, direction, length, height, thick, outward, holes=(), bands=None, outer="concrete", trim=.09):
    """Dinding rata berlubang. p0 = sudut dalam di lantai. holes = (u0, z0, u1, z1).
    bands = [(tinggi_atas, material)] untuk cat dua warna di sisi dalam."""
    bands = bands or [(height, "paint_cream")]
    us = sorted({0, length, *[h[0] for h in holes], *[h[2] for h in holes]})
    zs = sorted({0, height, *[b[0] for b in bands], *[h[1] for h in holes], *[h[3] for h in holes]})
    names = [b[1] for b in bands] + [outer]
    mats = [n if not isinstance(n, str) else M(n) for n in names]
    d, o = Vector((*direction, 0)), Vector((*outward, 0))
    bm = bmesh.new()
    cache = {}

    def vert(u, z, k):
        key = (round(u, 4), round(z, 4), k)
        if key not in cache:
            cache[key] = bm.verts.new(Vector(p0) + d * u + o * (thick * k) + Vector((0, 0, z)))
        return cache[key]

    def solid(i, j):
        if not (0 <= i < len(us) - 1 and 0 <= j < len(zs) - 1):
            return False
        cu, cz = (us[i] + us[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
        return not any(h[0] < cu < h[2] and h[1] < cz < h[3] for h in holes)

    def quad(a, mi):
        f = bm.faces.new(a)
        f.material_index = mi
    for i in range(len(us) - 1):
        for j in range(len(zs) - 1):
            if not solid(i, j):
                continue
            a, b, z0, z1 = us[i], us[i + 1], zs[j], zs[j + 1]
            band = next(k for k, bb in enumerate(bands) if (z0 + z1) / 2 < bb[0])
            quad([vert(a, z0, 0), vert(b, z0, 0), vert(b, z1, 0), vert(a, z1, 0)], band)
            quad([vert(a, z0, 1), vert(a, z1, 1), vert(b, z1, 1), vert(b, z0, 1)], len(bands))
            for di, dj, e in ((-1, 0, ((a, z0), (a, z1))), (1, 0, ((b, z1), (b, z0))), (0, -1, ((b, z0), (a, z0))), (0, 1, ((a, z1), (b, z1)))):
                if not solid(i + di, j + dj):
                    (u_, z_), (u2, z2) = e
                    quad([vert(u_, z_, 0), vert(u2, z2, 0), vert(u2, z2, 1), vert(u_, z_, 1)], band if 0 < j or dj <= 0 else band)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = c._object("wall_part", bm, None, smooth=False)
    for m in mats:
        ob.data.materials.append(m)
    if trim:
        # Plint cuma di bagian yang tidak kena lubang pintu.
        cuts = sorted([(h[0], h[2]) for h in holes if h[1] <= 0]) + [(length, length)]
        u = 0
        for a, b in cuts:
            if a - u > .03:
                mid = Vector(p0) + d * ((u + a) / 2) - o * .009
                size = (a - u, .022, trim) if abs(d.x) > .5 else (.022, a - u, trim)
                c.box("trim", size, mid, M("wood_light" if trim > .07 else "ceramic"), .008, 2)
            u = b
    return ob


def tiled(ob, tile, scale, material_from=None):
    """Tempel UV kotak ke object bertekstur tanpa mengganti material lain."""
    return uv_box(ob, scale, material=T(tile) if tile else None)


# ------------------------------------------------------------------ barang umum
def mug(material="ceramic", r=.036, h=.075, fill="coffee", at=(0, 0, 0), yaw=0):
    c.lathe("mug", [(0, 0), (r * .8, 0), (r, .008), (r * 1.02, h * .6), (r, h), (r * .86, h), (r * .84, h * .82)], at, M(material), 18)
    if fill:
        c.lathe("drink", [(0, h * .80), (r * .85, h * .80)], at, M(fill), 14)
    pts = [(r * .9, 0, h * .8), (r * 1.7, 0, h * .78), (r * 1.7, 0, h * .3), (r * .9, 0, h * .25)]
    c.place(c.tube("ear", pts, .007, M(material), 6), at, (0, 0, yaw))


def bottle(material, r=.03, h=.2, at=(0, 0, 0), cap="plastic_red", lab=None, neck=.4, rot=(0, 0, 0)):
    c.lathe("bottle", [(0, 0), (r * .85, 0), (r, .01), (r, h * .58), (r * .9, h * .68), (r * neck, h * .82), (r * neck, h * .9)], at, M(material), 16, rot)
    c.lathe("cap", [(r * neck * 1.15, h * .88), (r * neck * 1.2, h * .97), (r * neck, h), (0, h)], at, M(cap), 12, rot)
    if lab:
        label(lab[0], lab[1], r * 1.015, h * .16, h * .36, at, PI * 1.3, 12, rot=rot)


def leaf(length, width, material, at, yaw, lift=1.0, droop=1.2, n=6):
    """Daun melengkung: naik dulu lalu jatuh di ujungnya."""
    def fn(u, v):
        t = u
        w = width * math.sin(PI * min(1, t * .92 + .08)) ** .8 * (v - .5)
        a = lift - droop * t
        x = length * (t * math.cos(lift * (1 - t)) * .9)
        z = length * (math.sin(lift) * t - droop * .42 * t * t)
        return (x, w, z + abs(v - .5) * width * .28 * (1 - t * .4))
    ob = surface("leaf", n, 4, fn, M(material))
    return c.place(ob, at, (0, 0, yaw))


def plant(at, h=.22, r=.05, pot="terracotta", leaves=9, seed=0, kind="wide", mats=("leaf_a", "leaf_b", "leaf_c")):
    c.lathe("pot", [(0, 0), (r * .72, 0), (r * .8, .008), (r, r * 1.4), (r * 1.12, r * 1.42), (r * 1.12, r * 1.75), (r * .95, r * 1.75), (r * .92, r * 1.5)], at, M(pot), 18)
    c.lathe("soil", [(0, r * 1.6), (r * .93, r * 1.55)], at, M("soil"), 14)
    top = (at[0], at[1], at[2] + r * 1.5)
    for i in range(leaves):
        ring = i / leaves
        yaw = i * 2.4 + seed
        ln = h * (.75 + .5 * abs(math.sin(i * 1.7 + seed)))
        if kind == "spike":
            leaf(ln * 1.1, r * .55, mats[i % 2], top, yaw, 1.45 - .35 * ring, .5)
        else:
            leaf(ln, ln * .42, mats[i % len(mats)], top, yaw, 1.35 - .7 * ring, 1.0 + .5 * ring)


def sandals(at, yaw, base="plastic_blue", strap="plastic_yellow", spread=.10, skew=.35):
    """Sandal jepit, ditinggal agak serong seperti habis dilepas buru-buru."""
    made = []
    for s in (-1, 1):
        parts = [c.blob("sole", (.10, .13, .026), (0, -.055, .013), None, 3), c.blob("sole", (.085, .13, .026), (0, .06, .013), None, 3), c.box("sole", (.07, .10, .024), (0, 0, .001), None, .01)]
        sole = fuse(parts, "sole", .008, 4, 260, M(base))
        for sx in (-1, 1):
            st = c.tube("strap", [(0, -.075, .022), (sx * .026, -.03, .052), (sx * .043, .02, .02)], .007, M(strap), 6)
            sole = c.join([sole, st], "sandal")
        made.append(c.place(sole, (s * spread / 2, s * .03, 0), (0, 0, s * skew * .5)))
    # Dua belah barusan masih di titik nol; geser bareng ke tempatnya.
    for o in made:
        c.place(o, at, (0, 0, yaw))


def stool(at=(0, 0, 0), material="plastic_red", h=.34):
    """Bangku plastik bakso: kaki melebar, dudukan bolong di tengah."""
    m = M(material)
    c.box("seat", (.30, .30, .035), (at[0], at[1], at[2] + h - .035), m, .016, 3)
    c.box("skirt", (.285, .285, .04), (at[0], at[1], at[2] + h - .07), m, .012, 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pts = [(at[0] + sx * .115, at[1] + sy * .115, at[2] + h - .05), (at[0] + sx * .145, at[1] + sy * .145, at[2] + .018)]
            c.tube("leg", pts, .022, m, 8)
        c.box("bar", (.02, .25, .03), (at[0] + sx * .128, at[1], at[2] + .14), m, .008, 1)
    c.lathe("dimple", [(0, h + .001), (.03, h + .001), (.036, h + .004), (.042, h + .001)], at, m, 14)


def cable(points, r=.005, material="ink"):
    return c.tube("cable", points, r, M(material), 5)


# ------------------------------------------------------------------ uji kamera
def person(at, yaw=0, pose="stand", color="cloth_moss"):
    """Boneka ukur 1,60 m. Bukan aset, cuma biar skala dan lega ruangnya kelihatan."""
    skin = c.mat("pv_skin", "skin_2")
    hair, top, leg = c.mat("pv_hair", "ink"), M(color), c.mat("pv_leg", "#D8C29B")
    base = 0 if pose == "stand" else -.42
    parts = [c.blob("p", (.50, .46, .50), (0, 0, 1.30 + base), skin, 3), c.blob("p", (.54, .50, .36), (0, .035, 1.42 + base), hair, 3),
             c.blob("p", (.40, .30, .56), (0, 0, .78 + base), top, 3)]
    for s in (-1, 1):
        parts.append(c.blob("p", (.05, .03, .07), (s * .10, -.225, 1.28 + base), hair, 2))
        if pose == "stand":
            parts.append(c.tube("p", [(s * .10, 0, .52), (s * .10, 0, .05)], .075, leg, 12))
            parts.append(c.tube("p", [(s * .17, 0, .92), (s * .29, .01, .78), (s * .33, -.04, .60)], .055, top, 10))
            parts.append(c.blob("p", (.13, .22, .09), (s * .10, -.04, .045), hair, 2))
        else:
            parts.append(c.tube("p", [(s * .10, .02, .075), (s * .11, -.27, .085)], .075, leg, 12))
            low = -.27 if pose == "sit" else -.5
            parts.append(c.tube("p", [(s * .11, -.27, .085), (s * .11, -.29, low)], .068, leg, 12))
            parts.append(c.tube("p", [(s * .17, 0, .92 + base), (s * .27, -.08, .76 + base), (s * .16, -.30, .70 + base)], .052, top, 10))
    ob = c.join(parts, "pv_person")
    rot = Matrix.Rotation(yaw, 4, "Z")
    if pose == "lie":
        # Direbahkan: punggung ke kasur, kaki ke arah hadap tanda.
        rot = rot @ Matrix.Rotation(-PI / 2, 4, "X") @ Matrix.Translation((0, 0, -.52))
    ob.data.transform(Matrix.Translation(at) @ rot)
    ob["preview"], ob["node"] = True, True
    ob["pv_keep"] = True
    return ob


# --big untuk hasil akhir 1080 x 1920, tanpa itu ukuran kerja yang cepat.
SIZE = (1080, 1920) if "--big" in sys.argv else (720, 1280)


def shoot(path, eye, target, hide=(), lens=26, size=SIZE, sun=(48, 0, -25), sun_power=3.0, fill=(), amb=.55, sun_color=(1, .84, .64), sky=(.70, .78, .88), samples=32, clip=.03):
    """Render uji dengan cahaya mirip runtime: matahari, langit, dan lampu ruangan."""
    sc = bpy.context.scene
    for o in [o for o in sc.objects if o.get("preview") and not o.get("pv_keep")]:
        bpy.data.objects.remove(o)

    def tag(o):
        o["preview"] = True
        sc.collection.objects.link(o)
        return o
    s = tag(bpy.data.objects.new("pv_sun", bpy.data.lights.new("pv_sun", "SUN")))
    s.data.energy, s.data.angle, s.data.color = sun_power, .04, sun_color
    s.rotation_euler = [math.radians(a) for a in sun]
    for at, power, color, sz in fill:
        L = bpy.data.lights.new("pv_fill", "AREA")
        L.energy, L.color, L.size = power, color, sz
        o = tag(bpy.data.objects.new("pv_fill", L))
        o.location = at
    cam = tag(bpy.data.objects.new("pv_cam", bpy.data.cameras.new("pv_cam")))
    cam.location, cam.data.lens, cam.data.clip_start = eye, lens, clip
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    w = sc.world or bpy.data.worlds.new("pv")
    sc.world = w
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (*sky, 1), amb
    sc.render.engine = "BLENDER_EEVEE"
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_raytracing = True
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(path)
    hidden = [o for o in sc.objects if any(o.name == h or (o.parent and o.parent.name == h) for h in hide)]
    for o in hidden:
        o.hide_render = True
    bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False


def finish(rel, budget):
    """Ekspor, lalu cetak rincian node supaya gampang dicek."""
    for p in [o for o in bpy.context.scene.objects if o.get("preview")]:
        bpy.data.objects.remove(p)
    for o in bpy.context.scene.objects:
        assert "." not in o.name, o.name
        assert o.type != "MESH" or o.get("node"), f"bentuk tanpa grup: {o.name}"
        for k in list(o.keys()):
            if k != "node":
                del o[k]
    for o in sorted(bpy.context.scene.objects, key=lambda o: -c.tris([o])):
        print(f"NODE {o.name:24s} {c.tris([o]):6d}  mat {len(o.data.materials) if o.type == 'MESH' else 0}")
    total = c.tris()
    print("TOTAL", total, "ANGGARAN", budget)
    c.export(rel)


def shots_wanted():
    """Argumen setelah `--`: nama shot, atau kosong untuk semua, atau `none`."""
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
