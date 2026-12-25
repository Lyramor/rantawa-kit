"""Alat bentuk tambahan khusus pustaka properti, di atas clay.py.

Idenya satu: badan besar dibuat dari `loft` atau `sculpt`, lalu detail (kaca,
lampu, stiker, belang kucing) ditempel pakai `panel` yang ikut lengkung badannya.
Jadi semuanya tetap mulus kayak mainan vinyl, tanpa urusan topologi.
"""
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "lib")]

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import clay
from clay import blob, box, mark, mat, place, tube  # noqa: F401  dipakai semua skrip props

V = Vector
TAU = math.tau
rad = math.radians


# --- material -------------------------------------------------------------
def image(name):
    p = HERE / "tex" / f"{name}.png"
    img = bpy.data.images.load(str(p), check_existing=True)
    return img


def label(name, rough=0.8, glow=0):
    """Material bergambar dari tex/<name>.png."""
    return mat(f"label_{name}", "white", rough, image=image(name), glow=glow)


def screen(name):
    """Layar menyala: gambarnya jadi emisi, warna dasarnya gelap supaya tidak pucat."""
    m = mat("screen", "#241F20", .3)
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = image(name)
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    return m


def rubber():
    return mat("rubber", "#4A4240", 0.95)


def metal(name="metal_steel", color="#B4B2AC", rough=0.38):
    return mat(name, color, rough, metal=0.55)


def dark():
    return mat("dark", "#51494A", 0.8)


# --- kurva dan garis bantu --------------------------------------------------
def catmull(pts, sub, mono=False):
    """Haluskan deretan nilai lewat semua titiknya.

    Garis singgungnya ditimbang jarak antar titik. Versi rata sempat bikin irisan
    yang rapat kelewatan lalu balik arah, dan badan angkot jadi bolong.
    """
    pts = [tuple(p) for p in pts]
    if sub <= 1 or len(pts) < 3:
        return pts
    h = [max(math.dist(a[:3], b[:3]), 1e-6) for a, b in zip(pts, pts[1:])]
    slope = [[(q - p) / d for p, q in zip(a, b)] for a, b, d in zip(pts, pts[1:], h)]
    tan = [slope[0]] + [[(m * h[i + 1] + n * h[i]) / (h[i] + h[i + 1]) for m, n in zip(slope[i], slope[i + 1])]
                        for i in range(len(h) - 1)] + [slope[-1]]
    if mono:  # atap yang rata harus tetap rata, jangan menggelembung di sebelah tikungan
        for i in range(1, len(pts) - 1):
            tan[i] = [0 if m * n <= 1e-9 else t for m, n, t in zip(slope[i - 1], slope[i], tan[i])]
    out = []
    for i, d in enumerate(h):
        for k in range(sub):
            t = k / sub
            a, b, c, e = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, 3 * t**2 - 2 * t**3, t**3 - t**2
            out.append(tuple(a * p + b * d * m + c * q + e * d * n
                             for p, q, m, n in zip(pts[i], pts[i + 1], tan[i], tan[i + 1])))
    return out + [pts[-1]]


def fillet(pts, r, n=3, closed=False):
    """Bulatkan sudut garis patah 2D."""
    pts = [V(p) for p in pts]
    out = []
    m = len(pts)
    for i, p in enumerate(pts):
        if not closed and i in (0, m - 1):
            out.append(tuple(p))
            continue
        a, b = pts[i - 1] - p, pts[(i + 1) % m] - p
        if a.length < 1e-6 or b.length < 1e-6:
            continue
        d = min(r, a.length * 0.48, b.length * 0.48)
        s, e = p + a.normalized() * d, p + b.normalized() * d
        for k in range(n + 1):
            t = k / n
            out.append(tuple(s * (1 - t) ** 2 + p * 2 * t * (1 - t) + e * t * t))
    return out


def rrect(w, h, r, n=4):
    return fillet([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r, n, True)


def ellipse(w, h, n=20):
    return [(w / 2 * math.cos(TAU * i / n), h / 2 * math.sin(TAU * i / n)) for i in range(n)]


# --- bentuk -----------------------------------------------------------------
def finish(name, bm, material, angle=50):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = clay._object(name, bm, material)
    if angle:
        ob.data.set_sharp_from_angle(angle=rad(angle))
    return ob


def skin_rings(bm, rings, caps=True):
    for a, b in zip(rings, rings[1:]):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if caps:  # kipas segitiga, karena boolean suka membuang ngon yang tidak rata
        for ring in (rings[0][::-1], rings[-1]):
            c = bm.verts.new(sum((v.co for v in ring), V()) / len(ring))
            for i in range(len(ring)):
                bm.faces.new((c, ring[i], ring[(i + 1) % len(ring)]))


def loft(name, secs, material, axis="Y", seg=24, sub=3, cap=0.6, angle=60):
    """Badan mulus dari irisan-irisan superelips.

    secs = [(x, y, z, setengah_lebar, setengah_tinggi, pangkat), ...] sepanjang
    `axis`. Pangkat 2 = elips, 4 ke atas = kotak bulat. Ujungnya otomatis membulat.
    """
    u, v = {"Y": ((1, 0, 0), (0, 0, 1)), "Z": ((1, 0, 0), (0, 1, 0)), "X": ((0, 1, 0), (0, 0, 1))}[axis]
    u, v = V(u), V(v)
    secs = catmull([tuple(s) if len(s) > 5 else (*s, 2.5) for s in secs], sub - 1 if sub > 2 and len(secs) > 3 else sub, True)
    seg = 2 * round(seg * 0.43)
    def ends(s, t):
        """Irisan tambahan yang mengecil, biar ujungnya tidak terpotong rata."""
        d = (V(s[:3]) - V(t[:3])).normalized() * cap * min(s[3], s[4])
        out = []
        for a in (30, 58, 80):
            k = math.cos(rad(a))
            out.append((*(V(s[:3]) + d * math.sin(rad(a))), s[3] * (1 - (1 - k) * min(1, cap / .6)) if cap < .6 else s[3] * k,
                        s[4] * (1 - (1 - k) * min(1, cap / .6)) if cap < .6 else s[4] * k, s[5]))
        return out
    if cap:
        secs = ends(secs[0], secs[1])[::-1] + secs + ends(secs[-1], secs[-2])
    bm = bmesh.new()
    rings = []
    for x, y, z, hw, hh, e in secs:
        ring = []
        for i in range(seg):
            t = TAU * (i + 0.5) / seg
            c, s = math.cos(t), math.sin(t)
            ring.append(bm.verts.new(V((x, y, z)) + u * hw * math.copysign(abs(c) ** (2 / e), c)
                                     + v * hh * math.copysign(abs(s) ** (2 / e), s)))
        rings.append(ring)
    skin_rings(bm, rings)
    return finish(name, bm, material, angle)


def limb(name, pts, radii, material, seg=10, sub=3, flat=1.0, cap=True):
    """Batang yang tebalnya berubah: dahan, ekor, kaki, leher."""
    if isinstance(radii, (int, float)):
        radii = [radii] * len(pts)
    data = catmull([(*p, r) for p, r in zip(pts, radii)], sub)
    P = [V(d[:3]) for d in data]
    R = [max(d[3], 0.001) for d in data]
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    ref = V((0, 0, 1)) if abs(T[0].z) < 0.9 else V((0, 1, 0))
    n = (ref - T[0] * ref.dot(T[0])).normalized()
    frames = []
    for t in T:  # bingkai dibawa sepanjang jalur biar pipanya tidak terpelintir
        n = (n - t * n.dot(t)).normalized()
        frames.append((n, t.cross(n)))
    rows = [(p, r, f) for p, r, f in zip(P, R, frames)]
    if cap:
        def end(p, r, f, d):
            return [(p + d * r * math.sin(rad(a)), r * math.cos(rad(a)), f) for a in (35, 68)]
        rows = end(P[0], R[0], frames[0], -T[0])[::-1] + rows + end(P[-1], R[-1], frames[-1], T[-1])
    bm = bmesh.new()
    rings = [[bm.verts.new(p + (f[0] * math.cos(TAU * i / seg) * flat + f[1] * math.sin(TAU * i / seg)) * r)
              for i in range(seg)] for p, r, f in rows]
    skin_rings(bm, rings)
    return finish(name, bm, material, 0)


def turn(name, profile, material, at=(0, 0, 0), r=0.01, seg=24, rot=(0, 0, 0), n=2, angle=50):
    """Benda putar dengan sudut profil yang otomatis dibulatkan."""
    ob = clay.lathe(name, fillet(profile, r, n), at, material, seg, rot)
    ob.data.set_sharp_from_angle(angle=rad(angle))
    return ob


def torus(name, R, r, material, at=(0, 0, 0), rot=(0, 0, 0), seg=28, tube_seg=8, arc=(0, 360), squash=1.0):
    bm = bmesh.new()
    a0, a1 = map(rad, arc)
    full = abs(a1 - a0 - TAU) < 1e-4
    steps = seg if full else max(4, int(seg * (a1 - a0) / TAU))
    rings = []
    for i in range(steps + (0 if full else 1)):
        a = a0 + (a1 - a0) * i / steps
        rings.append([bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a),
                                    r * squash * math.sin(b))) for b in (TAU * k / tube_seg for k in range(tube_seg))])
    if full:
        rings.append(rings[0])
    skin_rings(bm, rings, caps=not full)
    return place(finish(name, bm, material, 0 if full else 60), at, rot)


def plate(name, outline, thick, material, r=0.008, at=(0, 0, 0), rot=(0, 0, 0), res=1):
    """Lempeng tebal dari garis luar 2D, berdiri di bidang XZ, depannya -Y."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.fill_mode = "2D", "BOTH"
    cu.extrude = max(thick / 2 - r, 0.0001)
    cu.bevel_depth, cu.bevel_resolution, cu.offset = r, res, -r
    sp = cu.splines.new("POLY")
    sp.points.add(len(outline) - 1)
    for p, co in zip(sp.points, outline):
        p.co = (*co, 0, 1)
    sp.use_cyclic_u = True
    cu.materials.append(material)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob = clay.to_mesh(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=rad(50))
    place(ob, rot=(rad(90), 0, 0))
    return place(ob, at, rot)


def bvh(obs):
    """Permukaan gabungan buat ditempeli panel."""
    obs = obs if isinstance(obs, (list, tuple)) else [obs]
    dg = bpy.context.evaluated_depsgraph_get()
    verts, faces = [], []
    for o in obs:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        k = len(verts)
        verts += [o.matrix_world @ v.co for v in me.vertices]
        faces += [[k + i for i in p.vertices] for p in me.polygons]
    return BVHTree.FromPolygons(verts, faces)


def basis(n, up=(0, 0, 1)):
    n = V(n).normalized()
    up = V(up)
    if abs(n.dot(up.normalized())) > 0.98:
        up = V((0, -1, 0)) if abs(n.y) < 0.9 else V((0, 0, 1))
    v = (up - n * n.dot(up)).normalized()
    return v.cross(n), v, n


def tree_of(on):
    return on if on is None or isinstance(on, BVHTree) else bvh(on)


def hit(tree, p, n, reach=3.0):
    loc, nor, _, _ = tree.ray_cast(p + n * reach, -n)
    if loc is None:
        loc, nor, _, _ = tree.find_nearest(p)
    return loc, (nor if nor.dot(n) > 0 else -nor)


def panel(name, on, at, n, outline, material, up=(0, 0, 1), lift=0.004, rings=3, edge=0.9, reach=3.0, sink=0.006):
    """Tempelkan bentuk 2D ke permukaan `on` (None = datar). UV-nya 0..1 penuh.

    `at` = titik tengah, `n` = arah hadap. Garis luar harus cukup cembung.
    """
    on = tree_of(on)
    u, v, n = basis(n, up)
    at = V(at)
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    if on is None:
        rings = 1
    # Sisi panjang dipecah supaya panelnya bisa ikut melengkung.
    step = max(w, h) / (7 if on is not None else 1.01)
    dense = []
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        k = max(1, int(math.dist(p, q) / step))
        dense += [(p[0] + (q[0] - p[0]) * j / k, p[1] + (q[1] - p[1]) * j / k) for j in range(k)]
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    uvs = {}

    def vert(x, y, extra):
        p = at + u * x + v * y
        q, m = hit(on, p, n, reach) if on is not None else (p, n)
        nv = bm.verts.new(q + m * (lift + extra))
        uvs[nv] = ((x - min(xs)) / w, (y - min(ys)) / h)
        return nv

    scales = [(edge * (i + 1) / rings, 0) for i in range(rings)] + [(edge + (1 - edge) * 0.7, -lift * 0.25), (1, -lift - sink)]
    prev = None
    c = vert(cx, cy, 0)
    for s, e in scales:
        ring = [vert(cx + (x - cx) * s, cy + (y - cy) * s, e) for x, y in dense]
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            bm.faces.new((c, ring[i], ring[j]) if prev is None else (prev[i], ring[i], ring[j], prev[j]))
        prev = ring
    for f in bm.faces:
        for lp in f.loops:
            lp[uvl].uv = uvs[lp.vert]
    bm.normal_update()
    # Bidangnya terbuka, jadi arah normal dipaksa menghadap `n`, bukan ditebak.
    if sum((f.normal.dot(n) * f.calc_area() for f in bm.faces)) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob = clay._object(name, bm, material)
    return ob


def sign(name, at, n, w, h, tex, r=0.01, on=None, up=(0, 0, 1), lift=0.003, **kw):
    """Label bergambar, datar atau ikut permukaan."""
    return panel(name, on, at, n, rrect(w, h, r, 2), label(tex), up, lift, **kw)


def band(name, r, z0, z1, material, at=(0, 0, 0), shift=0.5, seg=28, r1=None):
    """Label melingkar di benda putar; gambarnya mulai dari depan (-Y)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    r1 = r if r1 is None else r1
    rows = [[bm.verts.new((q * math.cos(rad(-90) + TAU * i / seg), q * math.sin(rad(-90) + TAU * i / seg), z)) for i in range(seg)] for q, z in ((r, z0), (r1, z1))]
    for i in range(seg):
        j = (i + 1) % seg
        f = bm.faces.new((rows[0][i], rows[0][j], rows[1][j], rows[1][i]))
        for lp, uv in zip(f.loops, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))):
            lp[uvl].uv = (uv[0] / seg + shift, uv[1])
    bm.normal_update()
    return place(clay._object(name, bm, material), at)


def seam(name, on, at, n, pts, material, r=0.004, up=(0, 0, 1), closed=False, step=0.05, seg=4):
    """Garis sambungan (pintu, jahitan, senyum) yang menempel di permukaan."""
    on = tree_of(on)
    u, v, n = basis(n, up)
    line = []
    src = list(pts) + ([pts[0]] if closed else [])
    for a, b in zip(src, src[1:]):
        k = max(1, int(math.dist(a, b) / step))
        line += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
    line.append(src[-1])
    P = [hit(on, V(at) + u * x + v * y, n)[0] for x, y in line]
    return limb(name, P, r, material, seg, sub=1)


def sculpt(name, obs, material, voxel=0.02, smooth=6, tris=3000, factor=0.6):
    """Lebur beberapa bentuk jadi satu badan mulus, kayak clay diusap."""
    ob = clay.join(obs, name)
    m = ob.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", voxel
    s = ob.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = factor, smooth
    ob = clay.to_mesh(ob)
    n = clay.tris([ob])
    if n > tris:
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = tris / n
        ob = clay.to_mesh(ob)
    ob.data.materials.clear()
    ob.data.materials.append(material)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    for p in ob.data.polygons:
        p.use_smooth = True
    a = ob.data.attributes.get("sharp_edge")
    if a:
        ob.data.attributes.remove(a)
    return ob


def cut(ob, cutter):
    """Lubangi `ob`. Dinding lubang memakai material si pemotong."""
    m = ob.modifiers.new("cut", "BOOLEAN")
    m.object, m.operation, m.solver = cutter, "DIFFERENCE", "EXACT"
    m.material_mode = "TRANSFER"
    ob = clay.to_mesh(ob)
    bpy.data.objects.remove(cutter)
    ob.data.set_sharp_from_angle(angle=rad(42))
    return ob


def leaf(name, base, direction, length, width, material, droop=0.4, up=(0, 0, 1), segs=5, fold=0.25, roll=0.0, tip=1.0):
    """Daun tebal-kesan: dua sisi yang sedikit melipat di tulang daun, melengkung ke bawah."""
    d = V(direction).normalized()
    up = V(up)
    side = d.cross(up)
    side = side.normalized() if side.length > 1e-3 else V((1, 0, 0))
    side = Matrix.Rotation(roll, 3, d) @ side
    nor = side.cross(d).normalized()
    bm = bmesh.new()
    rows, p, dirn = [], V(base), d.copy()
    for i in range(segs + 1):
        t = i / segs
        w = width / 2 * math.sin(math.pi * min(1, (t * 0.92 + 0.06)) ** (0.8 * tip)) if 0 < i < segs else 0
        lift = nor * w * fold
        if w:
            rows.append((bm.verts.new(p - side * w + lift), bm.verts.new(p), bm.verts.new(p + side * w + lift)))
        else:
            c = bm.verts.new(p)
            rows.append((c, c, c))
        dirn = (dirn - V((0, 0, 1)) * droop / segs).normalized()
        nor = side.cross(dirn).normalized()
        p = p + dirn * length / segs
    for a, b in zip(rows, rows[1:]):
        for k in (0, 1):
            q = list(dict.fromkeys((a[k], a[k + 1], b[k + 1], b[k])))
            if len(q) > 2:
                bm.faces.new(q)
    return clay._object(name, bm, material)


def bend(ob, fn):
    """Ubah tiap vertex lewat fn(co) -> co."""
    for v in ob.data.vertices:
        v.co = fn(v.co.copy())
    ob.data.update()
    return ob


# --- susunan node -------------------------------------------------------------
def slim(obs, limit):
    """Pangkas cuma bagian yang padat. Kotak dan label dibiarkan utuh supaya tidak penyok."""
    obs = [clay.to_mesh(o) for o in obs]
    n = {o.name: clay.tris([o]) for o in obs}
    dense = [o for o in obs if n[o.name] > 150 and not o.data.materials[0].name.startswith("label")]
    fixed = sum(n.values()) - sum(n[o.name] for o in dense)
    # Badan utama paling kelihatan, jadi jatah segitiganya 1,8 kali bagian lain.
    w = {o.name: 1.8 if o.name.startswith("shell") else 1.0 for o in dense}
    ratio = (limit - fixed) / max(1, sum(n[o.name] * w[o.name] for o in dense))
    print(f"SLIM tetap {fixed}, rasio {ratio:.2f}")
    if ratio >= 1:
        return obs
    out = [o for o in obs if o not in dense]
    for o in dense:
        o.modifiers.new("d", "DECIMATE").ratio = min(1, max(ratio, .2) * w[o.name])
        out.append(clay.to_mesh(o))
    return out


def node(obs, name, origin=(0, 0, 0), parent=None, limit=None):
    """Gabung jadi satu node dengan poros di `origin`, supaya bisa diputar runtime."""
    if limit:
        obs = slim(obs, limit)
    if "--parts" in sys.argv:
        big = {}
        for o in obs if isinstance(obs, list) else [obs]:
            k = o.name.split(".")[0]
            big[k] = big.get(k, 0) + clay.tris([o])
        print("PARTS", name, sorted(big.items(), key=lambda t: -t[1])[:16])
    ob = clay.join(obs if isinstance(obs, list) else [obs], name)
    # Kalau object pertama tidak punya UV, join bikin layernya tapi tidak aktif,
    # dan ekspor glTF diam-diam membuang UV-nya. Label jadi polos.
    if ob.data.uv_layers:
        ob.data.uv_layers.active = ob.data.uv_layers[0]
        ob.data.uv_layers[0].active_render = True
    ob.data.transform(Matrix.Translation(-V(origin)))
    ob.location = origin
    if parent:
        attach(ob, parent)
    return ob


def attach(ob, parent):
    """Jadikan anak tanpa menggeser posisinya di dunia.

    Putaran lokalnya dilebur ke mesh, jadi rotasi node selalu mulai dari nol dan
    runtime boleh langsung menulis rotation.x atau rotation.y.
    """
    bpy.context.view_layer.update()
    m = parent.matrix_world.inverted() @ ob.matrix_world
    ob.parent = parent
    ob.matrix_parent_inverse.identity()
    if ob.type == "MESH":
        ob.data.transform(m.to_3x3().to_4x4())
        ob.matrix_basis = Matrix.Translation(m.translation)
    else:
        ob.matrix_basis = m
    bpy.context.view_layer.update()


def empty(name, at=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.location, e.rotation_euler, e.empty_display_size = at, rot, 0.1
    bpy.context.scene.collection.objects.link(e)
    bpy.context.view_layer.update()
    return e


def wheel(name, at, R, width, hub, spokes=5, parent=None, rim=0.64, disc=False, seg=24):
    """Roda gembul berporos X. Jari-jarinya sengaja kelihatan supaya putarannya terbaca."""
    r = width / 2
    tyre = turn("tyre", [(R * rim, -r * .9), (R * 0.93, -r), (R, -r * .55), (R, r * .55), (R * 0.93, r), (R * rim, r * .9)],
                rubber(), r=r * 0.5, seg=seg, n=1)
    # lathe menutup ujung profil; ban harus bolong supaya velgnya kelihatan.
    bm = bmesh.new()
    bm.from_mesh(tyre.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context="FACES")
    bm.to_mesh(tyre.data)
    bm.free()
    parts = [tyre]
    if disc:
        parts.append(turn("disc", [(0, -r * .35), (R * rim * .9, -r * .35), (R * rim, -r * .92), (R * rim * 1.06, -r * .9), (R * rim * 1.06, r * .9),
                                   (R * rim, r * .92), (R * rim * .9, r * .35), (0, r * .35)], hub, r=0.008, seg=seg, n=1))
        cap = metal()
        for s in (1, -1):
            parts.append(blob("cap", (R * .42, R * .42, r * .5), (0, 0, s * r * .38), cap, 1))
            for i in range(spokes):
                a = TAU * i / spokes
                parts.append(blob("nut", (R * .1, R * .1, r * .3), (R * .4 * math.cos(a), R * .4 * math.sin(a), s * r * .38), dark(), 1))
    else:
        parts.append(torus("rim", R * rim * .97, r * .55, hub, seg=seg, tube_seg=5))
        parts.append(turn("hub", [(0, -r * .95), (R * .2, -r * .95), (R * .2, r * .95), (0, r * .95)], hub, r=.01, seg=12))
        for i in range(spokes):
            a = TAU * i / spokes
            o = box("spoke", (R * rim * .8, max(R * .13, .018), r * .6), (R * rim * .55, 0, -r * .3), hub, .008, 1)
            parts.append(place(o, rot=(0, 0, a)))
    ob = clay.join(parts, name)
    ob.data.transform(Matrix.Rotation(rad(90), 4, "Y"))
    ob.location = at
    bpy.context.view_layer.update()
    if parent:
        attach(ob, parent)
    return ob


def budget(limit):
    """Kalau masih lewat anggaran, node tanpa label dirapikan rata sampai pas."""
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    total = clay.tris(obs)
    if total <= limit:
        return
    print(f"BUDGET {total} -> {limit}")
    for o in obs:
        d = o.modifiers.new("d", "DECIMATE")
        d.ratio = limit / total
        w = o.matrix_basis.copy()
        clay.to_mesh(o)
        o.matrix_basis = w


def run(props):
    """Bikin semua, atau cuma id yang disebut setelah `--`."""
    args = [a for a in sys.argv[sys.argv.index("--") + 1:] if a[0] != "-"] if "--" in sys.argv else []
    if args and not set(args) & set(props):
        return
    for pid, fn in props.items():
        if args and pid not in args:
            continue
        clay.reset()
        random.seed(pid)
        fn()
        budget(9900)
        # Tulis ke nama sementara dulu, baru ditukar, karena bisa ada render yang sedang membaca.
        tmp = clay.export(f"props/_tmp_{pid}")
        tmp.replace(tmp.with_name(f"{pid}.glb"))
