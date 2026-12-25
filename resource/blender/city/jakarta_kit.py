"""Alat pahat gedung Jakarta: ribuan potongan kecil ditumpuk ke satu mesh.

clay.py bikin satu object per bentuk. Itu enak buat properti, tapi satu rumah di
sini isinya ratusan potong, jadi di sini semua langsung masuk larik numpy dan
baru jadi satu object di akhir. Normalnya dihitung sendiri: muka lebar tetap
rata dan cuma tepinya yang membulat, sama seperti hasil weighted normal clay.

Sumbu Blender: Z ke atas, muka bangunan -Y, meter.
"""
import math
import random
import sys
from contextlib import contextmanager
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "lib"))
import clay  # noqa: E402

TEX = HERE / "tex"

# nama: (warna, kasar, logam). Nama sama = material sama di semua GLB, jadi
# runtime bisa menggabungkan draw call lintas aset kalau mau.
COLORS = {
    "wall_cream": ("#F3E3C7", .9, 0), "wall_mint": ("#BFD8C2", .9, 0), "wall_peach": ("#EFC2A0", .9, 0),
    "wall_blue": ("#A9C6D3", .9, 0), "wall_mustard": ("#E8C27A", .9, 0), "wall_rose": ("#DDA596", .9, 0),
    "wall_sage": ("#A9B98F", .9, 0), "wall_white": ("#EFE7D8", .9, 0), "wall_plaster": ("#CBBFB0", .95, 0),
    "wall_patch": ("#D9CDBB", .95, 0), "wall_grime": ("#C9B89E", .95, 0), "wall_terracotta": ("#CE8766", .9, 0),
    "trim_cream": ("#FAF0DC", .8, 0), "trim_brown": ("#7A5236", .8, 0), "trim_red": ("#B5483A", .75, 0),
    "trim_teal": ("#4E9A94", .7, 0), "trim_moss": ("#6E8052", .75, 0), "trim_blue": ("#54809B", .7, 0),
    "trim_mustard": ("#E0A63A", .75, 0), "trim_orange": ("#D9773F", .75, 0), "trim_plum": ("#6B4A63", .75, 0),
    "roof_tile": ("#C4623F", .85, 0), "roof_tile_old": ("#A85A42", .9, 0), "roof_tile_dark": ("#8F5E50", .9, 0),
    "roof_zinc": ("#A9ACA6", .6, .2), "roof_rust": ("#B07A5A", .85, 0), "roof_green": ("#6F9A84", .7, 0),
    "roof_blue": ("#6F93A8", .7, 0), "roof_flat": ("#AFA599", .95, 0),
    "concrete": ("#B9AFA3", .95, 0), "concrete_light": ("#CFC5B7", .95, 0), "concrete_dark": ("#958C83", .95, 0),
    "concrete_warm": ("#C5B49C", .95, 0),
    "asphalt": ("#6F6A6B", .95, 0), "asphalt_patch": ("#625D5F", .95, 0), "road_paint": ("#F0E6D2", .9, 0),
    "road_yellow": ("#E3B252", .9, 0), "ground": ("#A99C89", 1, 0), "grass": ("#93AA6A", 1, 0),
    "dirt": ("#BC9B76", 1, 0), "court": ("#8FAE9B", .95, 0),
    "wood": ("#9A6A42", .85, 0), "wood_dark": ("#6E4A33", .85, 0), "wood_light": ("#C39A6B", .85, 0),
    "bamboo": ("#D0AC6A", .8, 0), "ink": ("#3A302C", .8, 0), "shade": ("#5A4A42", .95, 0),
    "cloth_red": ("#C25A48", .95, 0), "cloth_cream": ("#F5E8CF", .95, 0), "cloth_orange": ("#DE8650", .95, 0),
    "cloth_teal": ("#5FA39C", .95, 0), "cloth_blue": ("#7FA3BD", .95, 0), "cloth_plum": ("#8A6580", .95, 0),
    "plastic_blue": ("#5B8FB5", .5, 0), "plastic_orange": ("#E08A4A", .5, 0), "plastic_white": ("#EDE7DB", .5, 0),
    "metal_grey": ("#9DA0A0", .5, .35), "metal_dark": ("#5C5B5E", .55, .3), "metal_white": ("#E6E1D6", .5, .1),
    "metal_teal": ("#4F8F8B", .55, .15), "metal_brown": ("#7B5646", .6, .15), "metal_green": ("#5F8468", .55, .15),
    "metal_mustard": ("#D8A24A", .55, .15), "metal_red": ("#AE4F42", .55, .15), "metal_blue": ("#5D86A3", .55, .15),
    "leaf_a": ("#7FA35B", .9, 0), "leaf_b": ("#6B9156", .9, 0),
    "tower_teal": ("#8FB5B4", .35, .1), "tower_blue": ("#9DB8C8", .35, .1), "tower_slate": ("#8496A6", .35, .1),
    "tower_sand": ("#D8C6AA", .8, 0), "tower_white": ("#E9E0D0", .8, 0), "tower_rose": ("#CDA898", .8, 0),
    "tower_grey": ("#A8A6A2", .8, 0), "tower_brown": ("#A98A74", .8, 0), "tower_gold": ("#DDB05E", .5, .2),
    "glass_dark": ("#6B8A98", .2, 0), "glass_tower": ("#6E93A6", .25, .1), "glass_tower_b": ("#86A9B0", .25, .1),
}
GLOW = {"glow_warm": "#FFD79A", "glow_string": "#FFD28A", "glow_curtain": "#F2CFA0", "glow_curtain_b": "#D9DDC4", "glow_cool": "#E8F0E2",
        "glow_window": "#F3D9A4", "glow_window_b": "#D3E0DC", "glow_red": "#E0675A"}
GLASS = {"glass_clear": ("#D5E6E4", .2), "glass_louver": ("#C9DDD8", .8)}
# nama: meter per ulangan tekstur
TILED = {"paving": 1.5, "tile_white": .9, "tile_green": .9, "tile_blue": .9, "tile_motif": .7,
         "tile_check": 1.2, "tile_floor": 1.4, "brick": 1.0}


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if name in COLORS:
        c, r, m = COLORS[name]
        return clay.mat(name, c, rough=r, metal=m)
    if name in GLOW:
        return clay.mat(name, GLOW[name], rough=.6, glow=1.0)
    if name in GLASS:
        c, a = GLASS[name]
        return clay.mat(name, c, rough=.15, alpha=a)
    img = bpy.data.images.load(str(TEX / f"{name}.png"), check_existing=True)
    img.pack()
    return clay.mat(name, "white", rough=.6 if name.startswith("tile") else .85, image=img)


def _rounded_template(seg):
    """Kubus membulat: 4x4 titik per muka (seg 2) atau 24 titik (seg 1)."""
    verts, faces = [], []
    if seg == 1:
        idx = {}
        for a in range(3):
            for s in (-1, 1):
                for u in (-1, 1):
                    for v in (-1, 1):
                        p = [0, 0, 0]
                        p[a], p[(a + 1) % 3], p[(a + 2) % 3] = s, u, v
                        idx[(a, tuple(p))] = len(verts)
                        n = [0, 0, 0]
                        n[a] = s
                        verts.append((p, n))
        for a in range(3):
            b, c = (a + 1) % 3, (a + 2) % 3
            for s in (-1, 1):
                ring = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [0, 0, 0]
                    p[a], p[b], p[c] = s, u, v
                    ring.append(idx[(a, tuple(p))])
                faces.append(ring if s > 0 else ring[::-1])
                for t in (-1, 1):  # tepi antara muka a dan b
                    q = []
                    for v in (-1, 1):
                        p = [0, 0, 0]
                        p[a], p[b], p[c] = s, t, v
                        q.append(tuple(p))
                    f = [idx[(a, q[0])], idx[(b, q[0])], idx[(b, q[1])], idx[(a, q[1])]]
                    faces.append(f if s * t > 0 else f[::-1])
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    f = [idx[(a, (sx, sy, sz))] for a in range(3)]
                    faces.append(f if sx * sy * sz > 0 else f[::-1])
        return np.array([v[0] for v in verts], float), np.array([v[1] for v in verts], float), faces
    grid = [(-1, -1), (-1, 0), (1, 0), (1, 1)]  # (sisi, luar?)
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            base = len(verts)
            for su, ou in grid:
                for sv, ov in grid:
                    p, n = [0, 0, 0], [0, 0, 0]
                    p[a], p[b], p[c] = s, su, sv
                    n[a], n[b], n[c] = s, su * abs(ou), sv * abs(ov)
                    ln = math.sqrt(sum(x * x for x in n))
                    verts.append((p, [x / ln for x in n]))
            for i in range(3):
                for j in range(3):
                    q = [base + i * 4 + j, base + (i + 1) * 4 + j, base + (i + 1) * 4 + j + 1, base + i * 4 + j + 1]
                    faces.append(q if s > 0 else q[::-1])
    return np.array([v[0] for v in verts], float), np.array([v[1] for v in verts], float), faces


def _hard_template():
    V, N, F = [], [], []
    for a in range(3):
        for s in (-1, 1):
            b = len(V)
            for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p, n = [0, 0, 0], [0, 0, 0]
                p[a], p[(a + 1) % 3], p[(a + 2) % 3], n[a] = s, u, v, s
                V.append(p)
                N.append(n)
            F.append([b, b + 1, b + 2, b + 3] if s > 0 else [b + 3, b + 2, b + 1, b])
    return np.array(V, float), np.array(N, float), F


_T0 = _hard_template()
_T1, _T2 = _rounded_template(1), _rounded_template(2)


def auto_normals(V, F):
    """Normal per titik, dibobot luas kuadrat: muka besar menang, lengkung tetap halus."""
    N = np.zeros_like(V)
    for f in F:
        n = np.zeros(3)
        p = V[f]
        for i in range(1, len(f) - 1):
            n += np.cross(p[i] - p[0], p[i + 1] - p[0])
        a = np.linalg.norm(n)
        for i in f:
            N[i] += n * a
    ln = np.linalg.norm(N, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1
    return N / ln


class Kit:
    def __init__(self, name, seed=1):
        self.name, self.parts, self.M = name, {}, Matrix()
        self.rng = random.Random(seed)
        self.marks = []
        self.hard = .008  # radius di bawah ini tidak dibevel; latar jauh memakai angka lebih besar
        self.holes = []  # bukaan lantai bawah, dihindari keramik dan tambalan

    @contextmanager
    def at(self, x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
        old = self.M
        self.M = old @ Matrix.LocRotScale(Vector((x, y, z)), Euler((rx, ry, rz)), Vector((s, s, s)))
        yield self
        self.M = old

    def add(self, mat, V, F, N=None, uv=None):
        V = np.asarray(V, float)
        N = auto_normals(V, F) if N is None else np.asarray(N, float)
        M = np.array(self.M)
        R = M[:3, :3] / np.cbrt(abs(np.linalg.det(M[:3, :3])))
        self.parts.setdefault(mat, []).append((V @ M[:3, :3].T + M[:3, 3], N @ R.T, F, uv))

    # ---- bentuk dasar ----
    def box(self, mat, size, at=(0, 0, 0), r=.02, rot=None, seg=1):
        """`at` = tengah alas, sama seperti clay.box."""
        h = np.array(size, float) / 2
        r = min(r, h.min() * .95)
        # Tepi di bawah 8 mm tidak terbaca di layar, jadi hemat jadi kotak 12 segitiga.
        T, TN, F = _T2 if seg == 2 else _T1 if r > self.hard else _T0
        V = T * h if T is _T0[0] else TN * r + T * (h - r)
        V[:, 2] += h[2]
        N = TN
        if rot:
            R = np.array(Euler(rot).to_matrix())
            V, N = V @ R.T, N @ R.T
        self.add(mat, V + np.array(at, float), F, N)

    def span(self, mat, x0, x1, y0, y1, z0, z1, r=.02, seg=1):
        self.box(mat, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, z0), r, seg=seg)

    def quad(self, mat, pts, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        self.add(mat, pts, [[0, 1, 2, 3]], None, uv)

    def _bm(self, mat, bm):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        V = np.array([v.co[:] for v in bm.verts])
        F = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        self.add(mat, V, F)

    def wall(self, mat, x0, x1, z0, z1, y, t=.22, holes=(), r=.02):
        """Dinding menghadap -Y dari y sampai y+t, lubangnya sungguhan. holes=(x0,x1,z0,z1)."""
        holes = [(max(a, x0), min(b, x1), max(c, z0), min(d, z1)) for a, b, c, d in holes if a < x1 and b > x0 and c < z1 and d > z0]
        xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
        zs = sorted({z0, z1, *[max(z0, h[2]) for h in holes], *[h[3] for h in holes]})
        bm = bmesh.new()
        vs = {}

        def v(x, yy, z):
            k = (round(x, 4), round(yy, 4), round(z, 4))
            if k not in vs:
                vs[k] = bm.verts.new((x, yy, z))
            return vs[k]

        def solid(i, j):
            if not (0 <= i < len(xs) - 1 and 0 <= j < len(zs) - 1):
                return False
            cx, cz = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            return not any(h[0] < cx < h[1] and h[2] < cz < h[3] for h in holes)

        for i in range(len(xs) - 1):
            for j in range(len(zs) - 1):
                if not solid(i, j):
                    continue
                a, b, c, d = xs[i], xs[i + 1], zs[j], zs[j + 1]
                for yy in (y, y + t):
                    bm.faces.new([v(a, yy, c), v(b, yy, c), v(b, yy, d), v(a, yy, d)])
                for (di, dj, p, q) in ((-1, 0, (a, c), (a, d)), (1, 0, (b, c), (b, d)), (0, -1, (a, c), (b, c)), (0, 1, (a, d), (b, d))):
                    if not solid(i + di, j + dj):
                        bm.faces.new([v(p[0], y, p[1]), v(q[0], y, q[1]), v(q[0], y + t, q[1]), v(p[0], y + t, p[1])])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .5]
        bmesh.ops.bevel(bm, geom=sharp, offset=r, segments=1, profile=.5, affect="EDGES")
        self._bm(mat, bm)

    def extrude(self, mat, poly, x0, x1, r=.02):
        """Poligon di bidang YZ ditarik sepanjang X: segitiga atap, tangga, tuas."""
        bm = bmesh.new()
        a = [bm.verts.new((x0, y, z)) for y, z in poly]
        b = [bm.verts.new((x1, y, z)) for y, z in poly]
        bm.faces.new(a)
        bm.faces.new(b[::-1])
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            bm.faces.new([a[i], b[i], b[j], a[j]])
        if r:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            sharp = [e for e in bm.edges if e.calc_face_angle(0) > .4]
            bmesh.ops.bevel(bm, geom=sharp, offset=r, segments=1, profile=.5, affect="EDGES")
        self._bm(mat, bm)

    def lathe(self, mat, prof, at=(0, 0, 0), seg=16, rot=None):
        V, F = [], []
        for rad, z in prof:
            for i in range(seg):
                a = 2 * math.pi * i / seg
                V.append((max(rad, 1e-4) * math.cos(a), max(rad, 1e-4) * math.sin(a), z))
        for k in range(len(prof) - 1):
            for i in range(seg):
                j = (i + 1) % seg
                F.append([k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i])
        V = np.array(V)
        if rot:
            V = V @ np.array(Euler(rot).to_matrix()).T
        self.add(mat, V + np.array(at, float), F)

    def cyl(self, mat, r, h, at=(0, 0, 0), seg=12, rot=None, b=None):
        b = min(r, h / 2) * .25 if b is None else b
        self.lathe(mat, [(0, 0), (r - b, 0), (r, b), (r, h - b), (r - b, h), (0, h)], at, seg, rot)

    def ball(self, mat, size, at=(0, 0, 0), seg=10):
        n = max(4, seg // 2)
        V, F = [], []
        for k in range(n + 1):
            p = -math.pi / 2 + math.pi * k / n
            for i in range(seg):
                a = 2 * math.pi * i / seg
                c = max(math.cos(p), 1e-3)
                V.append((c * math.cos(a) * size[0] / 2, c * math.sin(a) * size[1] / 2, math.sin(p) * size[2] / 2))
        for k in range(n):
            for i in range(seg):
                j = (i + 1) % seg
                F.append([k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i])
        self.add(mat, np.array(V) + np.array(at, float), F)

    def tube(self, mat, pts, r=.015, seg=6, curve=False):
        P = [Vector(p) for p in pts]
        if curve and len(P) > 2:
            Q = []
            E = [P[0] * 2 - P[1], *P, P[-1] * 2 - P[-2]]
            for i in range(1, len(E) - 2):
                for t in (0, .25, .5, .75):
                    a, b, c, d = E[i - 1:i + 3]
                    Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            P = Q + [P[-1]]
        V, F, up = [], [], None
        for i, p in enumerate(P):
            t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if up is None:
                up = t.orthogonal().normalized()
            up = (up - t * up.dot(t)).normalized()
            side = t.cross(up)
            for k in range(seg):
                a = 2 * math.pi * k / seg
                V.append((p + (up * math.cos(a) + side * math.sin(a)) * r)[:])
        for i in range(len(P) - 1):
            for k in range(seg):
                j = (k + 1) % seg
                F.append([i * seg + k, i * seg + j, (i + 1) * seg + j, (i + 1) * seg + k])
        n = len(V) - seg
        F += [list(range(seg))[::-1], [n + k for k in range(seg)]]
        self.add(mat, V, F)

    def bar(self, mat, a, b, r=.012):
        """Batang tipis persegi tanpa tutup, 8 segitiga, buat teralis yang jumlahnya ratusan."""
        a, b = Vector(a), Vector(b)
        t = (b - a).normalized()
        u = t.cross(Vector((0, 1, 0)))
        if u.length < .1:
            u = t.cross(Vector((1, 0, 0)))
        u = u.normalized() * r
        w = t.cross(u).normalized() * r
        V = [(p + s * u + q * w)[:] for p in (a, b) for s, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        F = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        c = (a + b) / 2
        N = [((Vector(v) - c) - t * (Vector(v) - c).dot(t)).normalized()[:] for v in V]
        self.add(mat, V, F, N)

    def count(self):
        return sum(len(f) - 2 for ps in self.parts.values() for p in ps for f in p[2])

    # ---- jadi object ----
    def build(self):
        names = list(self.parts)
        V, N, F, fm, uvs = [], [], [], [], []
        off = 0
        for mi, name in enumerate(names):
            tiled = TILED.get(name)
            for v, n, faces, uv in self.parts[name]:
                V.append(v)
                N.append(n)
                for f in faces:
                    F.append([i + off for i in f])
                    fm.append(mi)
                    if uv is not None:
                        uvs += [uv[i] for i in f]
                    elif tiled:
                        # Proyeksi kotak dalam meter, jadi ubin selalu seukuran di mana pun.
                        g = np.abs(np.cross(v[f[1]] - v[f[0]], v[f[2]] - v[f[0]]))
                        ax = int(np.argmax(g))
                        a, b = [(1, 2), (0, 2), (0, 1)][ax]
                        uvs += [(v[i][a] / tiled, v[i][b] / tiled) for i in f]
                    else:
                        uvs += [(0, 0)] * len(f)
                off += len(v)
        V, N = np.vstack(V), np.vstack(N)
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(V.tolist(), [], F)
        for name in names:
            me.materials.append(material(name))
        me.polygons.foreach_set("material_index", fm)
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        lay = me.uv_layers.new(name="UVMap")
        lay.data.foreach_set("uv", np.array(uvs, np.float32).ravel())
        me.update()
        me.normals_split_custom_set_from_vertices(N.tolist())
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        for name, at, yaw in self.marks:
            clay.mark(name, at, yaw)
        return ob

    def mark(self, name, at, yaw=0.0):
        self.marks.append((name, (self.M @ Vector(at))[:], yaw))


# ==== komponen bangunan. Titik (x, z) = tengah bawah, y = permukaan dinding ====

def sign(k, tex, w, h, x, y, z, tilt=0, frame="trim_brown", rz=0, t=.05, back=False):
    """Papan bergambar menghadap -Y. z = tepi bawah."""
    with k.at(x, y, z + h / 2, rx=tilt, rz=rz):
        k.box(frame, (w + .07, t, h + .07), (0, 0, -h / 2 - .035), .015)
        e = -t / 2 - .004
        k.quad(tex, [(-w / 2, e, -h / 2), (w / 2, e, -h / 2), (w / 2, e, h / 2), (-w / 2, e, h / 2)])
        if back:
            k.quad(tex, [(w / 2, -e, -h / 2), (-w / 2, -e, -h / 2), (-w / 2, -e, h / 2), (w / 2, -e, h / 2)])


def frame(k, mat, x, z, w, h, y, t=.07, d=.08, sill=True):
    k.box(mat, (t, d, h + t), (x - w / 2, y, z - t / 2), .012)
    k.box(mat, (t, d, h + t), (x + w / 2, y, z - t / 2), .012)
    k.box(mat, (w + t, d, t), (x, y, z + h - t / 2), .012)
    k.box(mat, (w + t * (3 if sill else 1), d * (2 if sill else 1), t), (x, y - (d * .3 if sill else 0), z - t / 2), .015)


def window(k, x, z, w, h, y, kind="slide", trim="trim_cream", curtain="glow_curtain", grill=None, depth=.15, back=True):
    """Isi lubang jendela. Lubangnya sendiri dibuat lewat wall(holes=...)."""
    # Jendela tempelan (back=False) kusennya lebih tebal supaya tidak renggang dari tembok.
    frame(k, trim, x, z, w, h, y, d=.08 if back else .15)
    if back:
        k.box(curtain, (w, .03, h), (x, y + depth + .03, z), .005)
        # Lipatan gorden, biar pas siang tidak kelihatan sebagai papan polos.
        n = max(3, int(w / .16))
        for i in range(n):
            if i % 2 == 0:
                k.box(curtain, (w / n * .9, .05, h), (x - w / 2 + (i + .5) * w / n, y + depth + .01, z), .022)
    gy = y + .07
    if kind == "nako":
        n = max(3, round(h / .13))
        for i in range(n):
            k.box("glass_louver", (w - .04, .012, h / n * .95), (x, gy, z + i * h / n), .003, rot=(-.75, 0, 0))
        for s in (-1, 1):
            k.box("metal_grey", (.025, .06, h), (x + s * (w / 2 - .02), gy, z), .006)
    elif kind == "shutter":
        k.box("glass_clear", (w, .015, h), (x, gy, z), .003)
        k.box(trim, (.04, .04, h), (x, gy, z), .008)
        for s in (-1, 1):
            with k.at(x + s * (w / 2 + .03), y - .03, z, rz=-s * .3):
                sw = w / 2
                cx = s * sw / 2
                for e in (-1, 1):
                    k.box(trim, (.05, .035, h), (cx + e * (sw / 2 - .025), 0, 0), .008)
                for zz in (0, h - .06):
                    k.box(trim, (sw, .035, .06), (cx, 0, zz), .008)
                m = max(4, int(h / .11))
                for i in range(m):
                    k.box(trim, (sw - .08, .02, h / m * .8), (cx, 0, .04 + i * (h - .08) / m), .005, rot=(.5, 0, 0))
    else:
        k.box("glass_clear", (w, .015, h), (x, gy, z), .003)
        cols = max(2, round(w / .6))
        for i in range(1, cols):
            k.box(trim, (.04, .04, h), (x - w / 2 + i * w / cols, gy, z), .008)
        if kind == "casement":
            k.box(trim, (w, .035, .035), (x, gy, z + h * .68), .008)
    if grill:
        grille(k, x, z, w, h, y - .05, grill)


def grille(k, x, z, w, h, y, mat="metal_grey", motif=True):
    """Teralis jendela dengan belah ketupat di tengah, khas rumah gang."""
    n = max(3, round(w / .14))
    for i in range(n + 1):
        xx = x - w / 2 + i * w / n
        k.bar(mat, (xx, y, z), (xx, y, z + h), .008)
    for zz in (z, z + h):
        k.bar(mat, (x - w / 2 - .02, y, zz), (x + w / 2 + .02, y, zz), .012)
    if motif:
        c, d = z + h / 2, min(w, h) * .3
        p = [(x - d, y - .01, c), (x, y - .01, c + d), (x + d, y - .01, c), (x, y - .01, c - d)]
        for i in range(4):
            k.bar(mat, p[i], p[(i + 1) % 4], .01)


def door(k, x, y, z=0, w=.85, h=1.95, mat="wood", trim="trim_cream", kind="panel", vent=False):
    """Daun pintu masuk 7 cm ke dalam lubang. Gagang di 0,75 m sesuai badan 1,60."""
    frame(k, trim, x, z, w, h, y, sill=False)
    k.box(mat, (w, .05, h), (x, y + .09, z), .012)
    if kind == "panel":
        for zz, hh in ((.14, .62), (.92, h - 1.08)):
            for s in (-1, 1):
                k.box(mat, (w * .36, .035, hh), (x + s * w * .22, y + .062, z + zz), .015)
    elif kind == "plank":
        for i in range(5):
            k.box(mat, (w / 5 * .9, .03, h - .1), (x - w / 2 + (i + .5) * w / 5, y + .06, z + .05), .01)
        k.box(mat, (w * .95, .03, .1), (x, y + .045, z + .35), .01)
        k.box(mat, (w * .95, .03, .1), (x, y + .045, z + h - .45), .01)
    else:
        k.box("glass_louver", (w * .55, .02, h * .35), (x, y + .06, z + h * .5), .01)
        frame(k, mat, x, z + h * .5, w * .55, h * .35, y + .06, .04, .03, False)
    hx = x + w * .38
    k.box("metal_grey", (.045, .02, .16), (hx, y + .05, z + .68), .008)
    k.ball("metal_mustard", (.055, .055, .055), (hx, y + .025, z + .77), 8)
    if vent:
        vent_blocks(k, x, z + h + .12, w, .22, y)


def vent_blocks(k, x, z, w, h, y, mat="trim_cream"):
    """Lubang angin di atas kusen: bingkai kecil, latar gelap, sekat."""
    k.box("shade", (w, .02, h), (x, y - .005, z), .004)
    frame(k, mat, x, z, w, h, y - .01, .035, .04, False)
    n = max(3, round(w / .13))
    for i in range(1, n):
        k.box(mat, (.025, .03, h), (x - w / 2 + i * w / n, y - .015, z), .006)


def roster(k, x, z, w, h, y, mat="wall_terracotta", s=.2, gap=True):
    """Dinding roster (blok berlubang) sungguhan: kotak + silang."""
    nx, nz = max(1, round(w / s)), max(1, round(h / s))
    sx, sz = w / nx, h / nz
    for i in range(nx + 1):
        k.box(mat, (.03, .1, h), (x - w / 2 + i * sx, y, z), .006)
    for j in range(nz + 1):
        k.box(mat, (w, .1, .03), (x, y, z + j * sz - .015), .006)
    for i in range(nx):
        for j in range(nz):
            cx, cz = x - w / 2 + (i + .5) * sx, z + (j + .5) * sz
            d = min(sx, sz) * .32
            p = [(cx - d, y, cz), (cx, y, cz + d), (cx + d, y, cz), (cx, y, cz - d)]
            for q in range(4):
                k.bar(mat, p[q], p[(q + 1) % 4], .014)


def rolling_door(k, x, z, w, h, y, mat="metal_blue", open_=0.0):
    """Pintu gulung. open_ 0 tertutup, 1 tergulung penuh."""
    z0 = z + h * open_
    n = max(1, round((h * (1 - open_)) / .11))
    for i in range(n):
        k.box(mat, (w, .045, .105), (x, y + .08, z0 + i * (z + h - z0) / n), .02)
    if open_ < .98:
        k.box("metal_grey", (w * .98, .06, .06), (x, y + .07, z0), .015)
        k.box("metal_grey", (.2, .04, .03), (x, y + .03, z0 + .06), .01)
    k.box(mat, (w + .16, .3, .32), (x, y - .02, z + h - .04), .07, seg=2)
    for s in (-1, 1):
        k.box("metal_grey", (.06, .08, h), (x + s * (w / 2 + .02), y + .05, z), .012)


def ac_unit(k, x, y, z, rz=0):
    with k.at(x, y, z, rz=rz):
        k.box("metal_white", (.72, .28, .5), (0, -.2, 0), .04, seg=2)
        k.lathe("metal_dark", [(.2, 0), (.2, .02), (0, .02)], (-.1, -.335, .25), 14, (math.pi / 2, 0, 0))
        for i in range(3):
            a = i * math.pi / 3
            k.bar("metal_white", (-.1 - math.cos(a) * .19, -.36, .25 - math.sin(a) * .19), (-.1 + math.cos(a) * .19, -.36, .25 + math.sin(a) * .19), .007)
        for s in (-1, 1):
            k.bar("metal_dark", (s * .26, 0, -.02), (s * .26, -.36, -.02), .015)
            k.bar("metal_dark", (s * .26, 0, -.24), (s * .26, -.32, -.02), .012)
        k.tube("plastic_white", [(.3, -.1, .1), (.42, -.04, .12), (.44, -.03, .5), (.44, .02, .62)], .022, 6, True)


def pipe(k, pts, r=.035, mat="plastic_white", clips=True):
    k.tube(mat, pts, r, 7)
    if clips:
        for a, b in zip(pts, pts[1:]):
            if abs(a[2] - b[2]) > 1.2:
                m = [(p + q) / 2 for p, q in zip(a, b)]
                k.cyl("metal_grey", r * 1.35, .04, m, 7)


def meter_box(k, x, y, z):
    k.box("metal_white", (.26, .12, .34), (x, y - .06, z), .025, seg=2)
    k.box("glass_dark", (.15, .02, .11), (x, y - .125, z + .17), .01)
    k.box("trim_red", (.05, .02, .03), (x + .05, y - .125, z + .07), .006)
    k.tube("ink", [(x, y - .04, z + .33), (x + .02, y - .03, z + .7), (x - .06, y - .02, z + 1.2)], .012, 5, True)


def toren(k, x, y, z, color="plastic_orange", s=1.0, stand=.0):
    """Tangki air di atap."""
    with k.at(x, y, z, s=s):
        if stand:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.bar("metal_brown", (sx * .42, sy * .42, 0), (sx * .38, sy * .38, stand), .03)
                k.bar("metal_brown", (sx * .42, -.42, stand * .15), (sx * .38, .4, stand * .9), .018)
            k.box("wood_dark", (1.0, 1.0, .06), (0, 0, stand), .015)
        b = stand + .06
        p = [(0, b), (.42, b), (.46, b + .04)]
        for i in range(5):
            zz = b + .1 + i * .17
            p += [(.46, zz), (.485, zz + .03), (.485, zz + .09), (.46, zz + .12)]
        t = b + 1.0
        p += [(.45, t), (.3, t + .13), (.17, t + .17), (.17, t + .22), (.1, t + .245), (0, t + .25)]
        k.lathe(color, p if k.hard < .02 else [p[0], p[1], p[3], (.5, b + .5), (.46, t - .05), (.2, t + .15), (0, t + .25)], seg=18 if k.hard < .02 else 10)
        k.tube("plastic_white", [(.44, 0, b + .08), (.62, 0, b + .08), (.62, 0, 0)], .025, 6)


def antenna(k, x, y, z, h=1.8, rz=0):
    k.bar("metal_grey", (x, y, z), (x, y, z + h), .015)
    with k.at(x, y, z + h, rz=rz):
        k.bar("metal_grey", (-.5, 0, 0), (.5, 0, .04), .01)
        for i in range(7):
            q = -.45 + i * .15
            l = .32 - i * .025
            k.bar("metal_grey", (q, -l, .02), (q, l, .02), .006)


def railing(k, x0, x1, y, z, h=.9, mat="metal_teal", kind="bars", top="trim_brown"):
    """Pagar balkon sepanjang X."""
    k.box(top, (x1 - x0, .07, .055), ((x0 + x1) / 2, y, z + h - .055), .02)
    k.bar(mat, (x0, y, z + .1), (x1, y, z + .1), .014)
    n = max(2, round((x1 - x0) / (.13 if kind == "bars" else .26)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        k.bar(mat, (x, y, z), (x, y, z + h - .03), .018 if i % 8 == 0 else .009)
    if kind == "hoop":
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            c = (a + b) / 2
            for q in range(6):
                t0, t1 = math.pi * q / 3, math.pi * (q + 1) / 3
                R = (b - a) * .46
                k.bar(mat, (c + R * math.cos(t0), y, z + h * .55 + R * math.sin(t0)), (c + R * math.cos(t1), y, z + h * .55 + R * math.sin(t1)), .007)


def side_railing(k, y0, y1, x, z, **kw):
    with k.at(x, y0, 0, rz=math.pi / 2):
        railing(k, 0, y1 - y0, 0, z, **kw)


def fence(k, x0, x1, y, h=1.05, mat="metal_green", post="wall_cream", low=.32, gate=None):
    """Pagar halaman: tembok rendah, jeruji besi, tiang. gate=(x0,x1) jadi pintu pagar."""
    runs = [(x0, x1)] if not gate else [(x0, gate[0]), (gate[1], x1)]
    for a, b in runs:
        if b - a < .15:
            continue
        k.box(post, (b - a, .14, low), ((a + b) / 2, y, 0), .025)
        n = max(2, round((b - a) / .13))
        for i in range(n + 1):
            x = a + .05 + (b - a - .1) * i / n
            k.bar(mat, (x, y, low), (x, y, h - (.06 if i % 2 else 0)), .011)
        for zz in (low + .1, h - .15):
            k.bar(mat, (a, y, zz), (b, y, zz), .013)
        for x in (a, b):
            k.box(post, (.2, .2, h + .06), (x, y, 0), .03, seg=2)
            k.box(post, (.26, .26, .06), (x, y, h + .06), .025)
    if gate:
        a, b = gate
        with k.at(a + .12, y, 0, rz=.0):
            w = b - a - .24
            for q in (0, w):
                k.bar(mat, (q, 0, .06), (q, 0, h), .02)
            for zz in (.08, h * .45, h - .02):
                k.bar(mat, (0, 0, zz), (w, 0, zz), .016)
            n = max(3, round(w / .12))
            for i in range(1, n):
                q = w * i / n
                k.bar(mat, (q, 0, .08), (q, 0, h + .09 * math.sin(math.pi * i / n)), .01)
            k.box(mat, (w, .015, h * .36), (w / 2, .005, .09), .005)


def lamp(k, x, y, z, arm=.22):
    """Lampu dinding dengan tudung piring."""
    k.tube("metal_dark", [(x, y, z), (x, y - arm * .6, z + .08), (x, y - arm, z + .02)], .012, 5, True)
    k.lathe("metal_teal", [(.12, -.045), (.1, -.01), (.03, .03), (0, .035)], (x, y - arm, z), 12)
    k.ball("glow_warm", (.09, .09, .1), (x, y - arm, z - .045), 8)


def canopy(k, x0, x1, y, z, out=1.0, drop=.3, mat="roof_green", brace=True, wave=.16):
    """Kanopi seng bergelombang dari dinding (y) ke arah -Y."""
    corrugated(k, mat, x0, x1, (y, z), (y - out, z - drop), wave)
    if brace:
        for x in (x0 + .12, x1 - .12):
            k.bar("metal_dark", (x, y, z - .06), (x, y - out + .06, z - drop - .05), .018)
            k.bar("metal_dark", (x, y, z - .62), (x, y - out * .72, z - drop * .72 - .06), .014)
        k.bar("metal_dark", (x0 + .05, y - out + .07, z - drop - .04), (x1 - .05, y - out + .07, z - drop - .04), .016)


def corrugated(k, mat, x0, x1, a, b, wave=.16, amp=.022, t=.02):
    """Lembar bergelombang antara garis (y, z) a dan b."""
    n = max(4, round((x1 - x0) / wave)) * 4
    V, F = [], []
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ny, nz = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
    if nz < 0:
        ny, nz = -ny, -nz
    for lay in (0, -t):
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            q = amp * math.sin(i * math.pi / 2) + lay
            for p in (a, b):
                V.append((x, p[0] + ny * q, p[1] + nz * q))
    m = (n + 1) * 2
    for i in range(n):
        q = [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]
        F.append(q)
        F.append([m + j for j in q[::-1]])
    for i in range(n):
        F.append([2 * i, 2 * i + 2, m + 2 * i + 2, m + 2 * i])
        F.append([2 * i + 1, m + 2 * i + 1, m + 2 * i + 3, 2 * i + 3])
    up = np.cross(np.array(V[1]) - np.array(V[0]), np.array(V[3]) - np.array(V[0]))
    if up[2] < 0:
        F = [f[::-1] for f in F]
    # Normal atas dan bawah harus terpisah, kalau tidak bibirnya jadi gelap.
    k.add(mat, V, F)


def tile_slope(k, mat, x0, x1, top, eave, wave=.26, row=.36, taper=(0, 0)):
    """Satu bidang atap genteng: gelombang ke samping, undakan ke bawah.
    top/eave = (y, z). taper = berapa meter garis bubungan lebih pendek kiri/kanan (limasan)."""
    ty, tz = top
    ey, ez = eave
    L = math.hypot(ey - ty, ez - tz)
    rows = max(3, round(L / row))
    n = max(4, round((x1 - x0) / wave)) * 4
    d = np.array([0, ey - ty, ez - tz]) / L
    nn = np.array([0, -d[2], d[1]])
    if nn[2] < 0:
        nn = -nn
    V, F = [], []
    jit = [k.rng.uniform(-.006, .006) for _ in range(rows + 1)]
    for r in range(rows):
        for e, lift in ((0, 0), (1, .035)):
            f = (r + e * 1.06) / rows
            lx, rx = x0 + taper[0] * (1 - f), x1 - taper[1] * (1 - f)
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n
                x = min(max(x, lx), rx)
                w = .024 * [0, 1, 0, -.6][i % 4]
                p = np.array([x, ty, tz]) + d * (f * L) + nn * (w + lift + jit[r])
                V.append(p)
    m = n + 1
    flip = np.cross([1, 0, 0], d)[2] < 0
    for r in range(rows):
        A = 2 * r * m
        for i in range(n):
            if abs(V[A + i][0] - V[A + i + 1][0]) < 1e-6 and abs(V[A + m + i][0] - V[A + m + i + 1][0]) < 1e-6:
                continue
            q = [A + i, A + i + 1, A + m + i + 1, A + m + i]
            F.append(q[::-1] if flip else q)
    # Bibir depan tiap baris; titiknya digandakan supaya bayangannya tegas.
    for r in range(rows):
        A = (2 * r + 1) * m
        B = len(V)
        for i in range(n + 1):
            V.append(V[A + i])
        for i in range(n + 1):
            V.append(V[A + i] - nn * .045)
        for i in range(n):
            if abs(V[A + i][0] - V[A + i + 1][0]) < 1e-6:
                continue
            q = [B + i, B + i + 1, B + m + i + 1, B + m + i]
            F.append(q[::-1] if flip else q)
    k.add(mat, V, F)


def gable_roof(k, x0, x1, y0, y1, z, rise, mat="roof_tile", over=.3, wall="wall_cream", ridge=None, side=.15):
    """Pelana, bubungan sejajar gang. Dinding segitiganya ikut dibuat."""
    c = (y0 + y1) / 2
    half = (y1 - y0) / 2
    dz = rise * over / half
    k.extrude(wall, [(y0 + .03, z), (y1 - .03, z), (c, z + rise - .05)], x0 + .02, x1 - .02)
    k.extrude("wood_dark", [(y0 - over, z - dz - .05), (c, z + rise - .05), (y1 + over, z - dz - .05), (y1 + over, z - dz), (c, z + rise + .01), (y0 - over, z - dz)], x0 - side, x1 + side, 0)
    tile_slope(k, mat, x0 - side, x1 + side, (c, z + rise + .03), (y0 - over, z - dz + .03))
    tile_slope(k, mat, x0 - side, x1 + side, (c, z + rise + .03), (y1 + over, z - dz + .03))
    ridge_caps(k, ridge or mat, (x0 - side, c, z + rise + .06), (x1 + side, c, z + rise + .06))


def ridge_caps(k, mat, a, b):
    a, b = Vector(a), Vector(b)
    n = max(2, round((b - a).length / .42))
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1.08) / n)
        k.tube(mat, [p[:], q[:]], .085 if i % 2 else .078, 8)


def hip_roof(k, x0, x1, y0, y1, z, rise, mat="roof_tile", over=.35):
    """Limasan. Empat bidang; bidang samping memakai rangka yang diputar."""
    X0, X1, Y0, Y1 = x0 - over, x1 + over, y0 - over, y1 + over
    c, half = (Y0 + Y1) / 2, (Y1 - Y0) / 2
    inset = min(half * .85, (X1 - X0) / 2 - .3)
    k.box("wood_dark", (X1 - X0, Y1 - Y0, .06), ((X0 + X1) / 2, c, z - .06), .015)
    tile_slope(k, mat, X0, X1, (c, z + rise), (Y0, z + .02), taper=(inset, inset))
    tile_slope(k, mat, X0, X1, (c, z + rise), (Y1, z + .02), taper=(inset, inset))
    for s in (-1, 1):
        ex = X0 if s < 0 else X1
        # Putar supaya "turun ke -Y" jadi turun ke sisi kiri atau kanan.
        with k.at(ex, c, 0, rz=s * math.pi / 2):
            tile_slope(k, mat, -half, half, (inset, z + rise), (0, z + .02), taper=(half, half))
        for yy in (Y0, Y1):
            ridge_caps(k, mat, (ex - s * inset, c, z + rise + .04), (ex, yy, z + .07))
    ridge_caps(k, mat, (X0 + inset, c, z + rise + .05), (X1 - inset, c, z + rise + .05))


def patches(k, x0, x1, z0, z1, y, n=3, mat="wall_patch", brick=1):
    """Tambalan semen dan plester copot; blok gepeng nempel di muka dinding."""
    for i in range(n):
        w, h = k.rng.uniform(.3, .7), k.rng.uniform(.2, .5)
        if x1 - x0 < w or z1 - z0 < h:
            continue
        for _ in range(12):
            x, z = k.rng.uniform(x0 + w / 2, x1 - w / 2), k.rng.uniform(z0, z1 - h)
            if not any(a - w / 2 - .12 < x < b + w / 2 + .12 and c - h - .1 < z < d + .45 for a, b, c, d in k.holes):
                break
        else:
            continue
        blotch(k, "brick" if i < brick else mat, x, y - .008, z, w, h)


def blotch(k, mat, x, y, z, w, h):
    n = 14
    V = [(x, y, z + h / 2)]
    ph = k.rng.uniform(0, 6)
    for i in range(n):
        a = 2 * math.pi * i / n
        q = 1 + .16 * math.sin(3 * a + ph) + .1 * math.sin(5 * a + ph * 2)
        c, s = math.cos(a), math.sin(a)
        # Kotak membulat, bukan elips, biar mirip tambalan semen.
        m = (abs(c) ** 3 + abs(s) ** 3) ** (-1 / 3)
        V.append((x + c * m * q * w / 2, y, z + h / 2 + s * m * q * h / 2))
    k.add(mat, V, [[0, i + 1, (i + 1) % n + 1] for i in range(n)], [(0, -1, 0)] * len(V))


def pot_step(k, x, y, w, z=0, h=.12):
    k.box("concrete_light", (w, .5, h), (x, y, z), .03, seg=2)


def finish(k, rel=None, check=40000):
    ob = k.build()
    clay.export(rel or f"city/{k.name}")
    n = clay.tris([ob])
    print(f"ASSET {k.name} tris={n} mats={len(ob.data.materials)}" + ("  !! LEBIH DARI ANGGARAN" if n > check else ""))
    return ob


def daylight():
    """Pratinjau siang: matikan emisi glow_* supaya sama dengan perilaku runtime."""
    for m in bpy.data.materials:
        if m.name.startswith("glow_"):
            b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            b.inputs["Emission Strength"].default_value = 0
