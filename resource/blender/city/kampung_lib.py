"""Perkakas kampung: bentuk membulat dalam numpy, warna per vertex, satu mesh.

Semua koordinat di skrip kampung_* memakai sumbu glTF (x kanan, y atas, z depan)
supaya angkanya sama dengan layout. Diputar ke sumbu Blender cuma di `build`.

Warna ditaruh di vertex, bukan di puluhan material, jadi satu rumah cukup dua
atau tiga draw call dan bisa punya gradasi lembut tanpa tekstur.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import clay  # noqa: E402

TAU = math.tau
C = dict(clay.PALETTE)
C.update(leaf_light="#A8BF6A", leaf_dark="#5F8250", leaf_deep="#4C6E4B", rice="#A5BF58",
         rice_young="#B9CF6C", rice_gold="#DCCB78", dirt="#C49C70", dirt_dark="#A67F58",
         mud="#8B7355", bamboo="#C9B169", bamboo_green="#93A85A", trunk="#8C6B50",
         wood_dark="#6E4A33", wood_light="#C08F5E", straw="#D8B868", stone="#A9A296",
         stone_dark="#8C877E", tile="#D8B08A", grout="#BFA486", pink="#D98A93",
         sage="#9DB38C", haze="#A9BFC0", charcoal="#4A403C", brick="#B8694A")


def rgb(c):
    if isinstance(c, str):
        return np.array(clay.linear(C.get(c, c))[:3])
    return np.asarray(c, float)


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    t = np.asarray(t, float)
    return a + (b - a) * (t[..., None] if t.ndim else t)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def noise(x, z, scale=1.0, seed=0.0):
    """Derau halus dari tumpukan sinus, kira-kira -1..1. Selalu sama tiap jalan."""
    x, z = np.asarray(x) / scale, np.asarray(z) / scale
    return (np.sin(x * 1.7 + z * .9 + seed) + np.sin(-x * .8 + z * 1.9 + seed * 2.1)
            + .6 * np.sin(x * 3.1 - z * 2.3 + seed * .7) + .4 * np.sin(x * 4.7 + z * 5.3 + seed * 1.3)) / 3


# ---------------------------------------------------------------- material

_MATS = dict(clay=("clay_kampung", .86, 0), leaf=("leaf_kampung", .82, 0), cloth=("cloth_kampung", .95, 0),
             metal=("metal_kampung", .45, .35), ground=("ground_kampung", .95, 0),
             far=("ground_far", 1.0, 0))
_PLAIN = dict(water_sawah=dict(color="#A9C3B8", rough=.16), water_river=dict(color="#86B3AE", rough=.2),
              glow_lamp=dict(color="#FFE2A8", rough=.5, glow=1.0), glow_fire=dict(color="#F08A3C", rough=.6, glow=2.0),
              glow_window=dict(color="#E8CF98", rough=.5, glow=.8), glass_window=dict(color="#A9C6D3", rough=.15), glass_tv=dict(color="#4A5358", rough=.18))


def material(key):
    if key in _PLAIN:
        return clay.mat(key, **_PLAIN[key])
    name, rough, metal = _MATS[key]
    fresh = name not in bpy.data.materials
    m = clay.mat(name, "#FFFFFF", rough, metal)
    if fresh:
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        a = nt.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Color"
        nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Specular IOR Level"].default_value = .25
    return m


# ---------------------------------------------------------------- transform

def rot(ry=0, rx=0, rz=0):
    cy, sy, cx, sx, cz, sz = (f(a) for a in (ry, rx, rz) for f in (math.cos, math.sin))
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z


def xf(shape, at=(0, 0, 0), ry=0, rx=0, rz=0, s=1):
    V, F = shape
    return (V * np.asarray(s, float)) @ rot(ry, rx, rz).T + np.asarray(at, float), F


def merge(*shapes):
    Vs, Fs, n = [], [], 0
    for V, F in shapes:
        Vs.append(V)
        Fs += [f + n for f in F]
        n += len(V)
    return np.concatenate(Vs), Fs


# ---------------------------------------------------------------- bentuk

_cache = {}


def _from_bm(bm):
    bm.verts.index_update()
    V = np.array([v.co[:] for v in bm.verts])
    by = {}
    for f in bm.faces:
        by.setdefault(len(f.verts), []).append([v.index for v in f.verts])
    bm.free()
    return V, [np.array(f) for f in by.values()]


def rbox(w, h, d, r=.02, seg=1):
    """Kotak bertepi bulat, alas di y=0."""
    r = min(r, min(w, h, d) * .48)
    if max(w, h, d) < .3:
        seg = 1
    key = (round(w, 4), round(h, 4), round(d, 4), round(r, 4), seg)
    if key not in _cache:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            v.co.x, v.co.y, v.co.z = v.co.x * w, (v.co.y + .5) * h, v.co.z * d
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect="EDGES")
        _cache[key] = _from_bm(bm)
    return _cache[key]


def beam(a, b, w=.08, h=None, r=.015, seg=1):
    """Balok dari titik a ke b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    L = np.linalg.norm(d)
    V, F = rbox(w, L, h or w, r, seg)
    y = d / L
    ref = np.array([0, 1, 0]) if abs(y[1]) < .9 else np.array([0, 0, 1.])
    z = ref - y * ref.dot(y)
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    return V @ np.array([x, y, z]) + a, F


def ico(sub):
    key = ("ico", sub)
    if key not in _cache:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
        _cache[key] = _from_bm(bm)
    return _cache[key]


def blob(sx, sy, sz, sub=0):
    V, F = ico(sub or (3 if max(sx, sy, sz) > .3 else 2))
    return V * np.array([sx, sy, sz]) / 2, F


def lathe(profile, seg=16):
    # Benda kecil tidak butuh lingkaran rapat.
    big = max(p[0] for p in profile)
    seg = min(seg, 10 if big < .08 else 14 if big < .2 else seg)
    a = np.arange(seg) * TAU / seg
    V, F, prev = [], [], None
    n = 0
    for rad, y in profile:
        if rad < 1e-5:
            V.append([[0, y, 0]])
            cur = np.full(seg, n)
            n += 1
        else:
            V.append(np.stack([rad * np.cos(a), np.full(seg, y), -rad * np.sin(a)], 1))
            cur = n + np.arange(seg)
            n += seg
        if prev is not None:
            q = np.stack([prev, np.roll(prev, -1), np.roll(cur, -1), cur], 1)
            if prev[0] == prev[1]:
                q = q[:, [0, 2, 3]]
            elif cur[0] == cur[1]:
                q = q[:, [0, 1, 2]]
            F.append(q)
        prev = cur
    for ring, end in ((0, 0), (-1, 1)):
        rad, y = profile[ring]
        if rad > 1e-5:
            V.append([[0, y, 0]])
            base = 0 if end == 0 else n - seg
            # Tutup atas dan bawah: vertex pusat baru di ujung daftar.
            c = sum(len(v) for v in V) - 1
            i = base + np.arange(seg) if end == 0 else last + np.arange(seg)
            j = np.roll(i, -1)
            F.append(np.stack([j, i, np.full(seg, c)], 1) if end == 0 else np.stack([i, j, np.full(seg, c)], 1))
        if end == 0:
            last = sum(1 if p[0] < 1e-5 else seg for p in profile[:-1])
    return np.concatenate([np.asarray(v, float) for v in V]), F


def curve(pts, n):
    """Catmull-Rom lewat semua titik."""
    P = np.asarray(pts, float)
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, len(P) - 3 - 1e-9, n)
    i = t.astype(int)
    u = (t - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def tube(pts, rad, seg=6, n=None, flat=1.0):
    """Pipa meruncing; `rad` angka atau daftar yang diregangkan sepanjang pipa."""
    P = curve(pts, n) if n else np.asarray(pts, float)
    m = len(P)
    R = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, np.size(rad)), np.atleast_1d(rad)) if np.size(rad) > 1 \
        else np.full(m, float(np.atleast_1d(rad)[0]))
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    ref = np.array([1., 0, 0]) if abs(T[0][0]) < .8 else np.array([0, 0, 1.])
    a = np.arange(seg) * TAU / seg
    V = []
    for i in range(m):
        u = ref - T[i] * ref.dot(T[i])
        u /= np.linalg.norm(u)
        ref = u
        w = np.cross(T[i], u)
        V.append(P[i] + R[i] * (np.cos(a)[:, None] * u + flat * np.sin(a)[:, None] * w))
    V = np.concatenate(V + [P[:1], P[-1:]])
    F = []
    k = np.arange(seg)
    j = np.roll(k, -1)
    for i in range(m - 1):
        F.append(np.stack([k + i * seg, j + i * seg, j + (i + 1) * seg, k + (i + 1) * seg], 1))
    F.append(np.stack([j, k, np.full(seg, m * seg)], 1))
    e = (m - 1) * seg
    F.append(np.stack([k + e, j + e, np.full(seg, m * seg + 1)], 1))
    return V, [np.concatenate(F[:m - 1]), np.concatenate(F[m - 1:])]


def clump(size, lumps=9, sub=4, seed=0, flat_bottom=.35, lump_r=.5):
    """Gumpalan daun gembul: gabungan bola kecil dilihat dari pusat.

    Karena bentuknya satu kulit tertutup, tidak ada muka tersembunyi di dalam
    dan lekuk antargumpalan bisa digelapkan langsung lewat vertex.
    Mengembalikan (shape, terang 0..1).
    """
    rng = np.random.default_rng(seed)
    D, F = ico(sub)
    i = np.arange(lumps) + .5
    ph = np.arccos(1 - 1.75 * i / lumps)
    th = i * 2.39996 + rng.uniform(0, 6)
    c = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1)
    c *= rng.uniform(.48, .66, lumps)[:, None]
    r = lump_r * rng.uniform(.82, 1.16, lumps)
    dc = D @ c.T
    disc = r ** 2 - (c ** 2).sum(1) + dc ** 2
    t = np.where(disc > 0, dc + np.sqrt(np.maximum(disc, 0)), .45)
    k = 16
    R = np.log(np.exp(k * t).sum(1)) / k
    V = D * R[:, None]
    lit = np.clip((R - R.min()) / (np.ptp(R) + 1e-6), 0, 1)
    V[:, 1] = np.where(V[:, 1] < 0, V[:, 1] * flat_bottom / .5, V[:, 1])
    up = np.clip(V[:, 1] / (V[:, 1].max() + 1e-6), -.4, 1)
    V = V / np.abs(V).max(0) * np.asarray(size, float) / 2
    return (V, F), np.clip(.45 * lit + .55 * (up * .75 + .3), 0, 1)


def leaf_ramp(t, dark="leaf_deep", mid="leaf", light="leaf_light"):
    t = np.asarray(t, float)
    return np.where(t[:, None] < .5, mix(dark, mid, np.clip(t * 2, 0, 1)), mix(mid, light, np.clip(t * 2 - 1, 0, 1)))


def leaf(length, width, droop=.3, segs=5, thick=.03, fold=.12, oval=False, base=.12, lift=0.0):
    """Daun tebal tertutup, tumbuh ke +Z lalu melengkung turun."""
    t = np.linspace(0, 1, segs + 1)
    w = width / 2 * (np.sin(np.pi * np.clip(t * .93 + .07, 0, 1) ** .8) ** .8 * (1 - base) + base * (1 - t))
    if oval:
        # Ujung tumpul membulat: kelopak, daun pisang, daun perdu.
        w = width / 2 * np.maximum(np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) ** .8, base * (1 - t))
    w[-1] = 0.002
    a = lift - droop * t * 1.5
    dz, dy = np.cos(a), np.sin(a)
    z = np.concatenate([[0], np.cumsum((dz[1:] + dz[:-1]) / 2)]) * length / segs
    y = np.concatenate([[0], np.cumsum((dy[1:] + dy[:-1]) / 2)]) * length / segs
    V = []
    for i in range(segs + 1):
        th = thick * (1 - t[i] * .8)
        V += [[-w[i], y[i] + fold * w[i], z[i]], [0, y[i] + th / 2, z[i]], [w[i], y[i] + fold * w[i], z[i]],
              [0, y[i] - th / 2, z[i]]]
    F = []
    for i in range(segs):
        for k in range(4):
            j = (k + 1) % 4
            F.append([i * 4 + k, i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + k])
    F.append([3, 2, 1, 0])
    return np.array(V), [np.array(F)]


def wall(w, h, th, holes=(), cuts=(.25, .9)):
    """Dinding di bidang XY (pusat x=0, alas y=0), tebal di Z, berlubang untuk
    pintu dan jendela. Holes: (x0, x1, y0, y1)."""
    xs = sorted({-w / 2, w / 2, *[v for q in holes for v in q[:2]]})
    ys = sorted({0, h, *[c for c in cuts if c < h], *[v for q in holes for v in q[2:]]})
    nx, ny = len(xs), len(ys)
    V = np.array([[x, y, z] for z in (th / 2, -th / 2) for y in ys for x in xs])

    def solid(i, j):
        if not (0 <= i < nx - 1 and 0 <= j < ny - 1):
            return False
        cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
        return not any(q[0] < cx < q[1] and q[2] < cy < q[3] for q in holes)

    vid = lambda i, j, s: s * nx * ny + j * nx + i
    F = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if not solid(i, j):
                continue
            F.append([vid(i, j, 0), vid(i + 1, j, 0), vid(i + 1, j + 1, 0), vid(i, j + 1, 0)])
            F.append([vid(i + 1, j, 1), vid(i, j, 1), vid(i, j + 1, 1), vid(i + 1, j + 1, 1)])
            for di, dj, a, b in ((-1, 0, (i, j + 1), (i, j)), (1, 0, (i + 1, j), (i + 1, j + 1)),
                                 (0, -1, (i, j), (i + 1, j)), (0, 1, (i + 1, j + 1), (i, j + 1))):
                if not solid(i + di, j + dj):
                    F.append([vid(*a, 0), vid(*a, 1), vid(*b, 1), vid(*b, 0)])
    return V, [np.array(F)]


def grid(Z):
    """Muka grid dari larik titik (R, K, 3)."""
    R, K = Z.shape[:2]
    i = np.arange((R - 1) * K).reshape(R - 1, K)[:, :-1].ravel()
    return Z.reshape(-1, 3), [np.stack([i, i + 1, i + K + 1, i + K], 1)]


def ribbon(P, section):
    """Pita sepanjang jalur P (n,3); section = [(geser samping, geser atas), ...]."""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    S = np.stack([-T[:, 2], np.zeros(len(P)), T[:, 0]], 1)
    S /= np.linalg.norm(S, axis=1)[:, None]
    sec = np.asarray(section, float)
    if sec.ndim == 2:
        sec = np.repeat(sec[None], len(P), 0)
    V = P[:, None] + S[:, None] * sec[..., :1] + np.array([0, 1, 0]) * sec[..., 1:2]
    return grid(V)


def roof(eL, eR, rR, rL, tw=.4, th=.42, bump=.045, lip=.05):
    """Satu bidang genteng. Baris melangkah, kolom bergelombang, tepi dijepit ke
    garis jurai supaya bidang trapesium dan segitiga pakai fungsi yang sama."""
    eL, eR, rR, rL = (np.asarray(p, float) for p in (eL, eR, rR, rL))
    W = np.linalg.norm(eR - eL)
    mid = ((rL + rR) - (eL + eR)) / 2
    ux = (eR - eL) / W
    up = mid - ux * mid.dot(ux)
    S = np.linalg.norm(up)
    uy = up / S
    nrm = np.cross(ux, uy)
    if nrm[1] < 0:
        nrm = -nrm
    cols, rows = max(2, round(W / tw)), max(2, round(S / th))
    us = np.linspace(0, W, cols * 4 + 1)
    l1, r1 = (rL - eL).dot(ux), (rR - eL).dot(ux)
    vs, off = [], []
    for k in range(rows):
        vs += [k / rows, (k + 1) / rows - 1e-3]
        off += [lip, 0]
    Z, shade = [], []
    for v, o in zip(vs, off):
        lo, hi = l1 * v, W + (r1 - W) * v
        u = np.clip(us, lo, hi)
        wave = np.abs(np.cos(np.pi * u / (W / cols))) ** .8
        Z.append(eL + ux * u[:, None] + uy * (S * v) + nrm * (o + bump * wave)[:, None])
        shade.append(.62 + .3 * wave + (.12 if o else -.04))
    shape = grid(np.array(Z))
    shade = np.concatenate(shade)
    # Warna beda tipis per genteng, biar atapnya tidak seperti lembaran plastik.
    c = np.arange(len(us)) // 4
    tone = np.concatenate([np.sin(c * 12.9 + (i // 2) * 78.2) for i in range(len(vs))])
    under = np.array([eL, eR, rR, rL]) - nrm * .06
    return shape, shade + tone * .07, (under, [np.array([[3, 2, 1, 0]])])


# ---------------------------------------------------------------- perakit

class Build:
    """Kumpulkan bentuk, lalu jadikan satu object."""

    def __init__(self, name):
        self.name, self.parts, self.weld = name, [], False

    def add(self, shape, color="cream", mat="clay", grad=0, closed=True, normal=None):
        """grad > 0 menggelapkan bagian bawah sebesar itu, tiruan AO yang murah."""
        V, F = shape
        V = np.asarray(V, float)
        F = [np.asarray(f) for f in F if len(f)]
        if closed:
            vol = 0
            for f in F:
                for k in range(1, f.shape[1] - 1):
                    vol += np.einsum("ij,ij->i", V[f[:, 0]], np.cross(V[f[:, k]], V[f[:, k + 1]])).sum()
            if vol < 0:
                F = [f[:, ::-1] for f in F]
        col = rgb(color)
        col = np.repeat(col[None], len(V), 0) if col.ndim == 1 else col.copy()
        if grad:
            y = V[:, 1]
            col = col * (1 - grad * (1 - smooth((y - y.min()) / (np.ptp(y) + 1e-6))))[:, None]
        self.parts.append((V, F, col, mat, normal))
        return self

    def put(self, shape, color="cream", at=(0, 0, 0), ry=0, rx=0, rz=0, s=1, **kw):
        return self.add(xf(shape, at, ry, rx, rz, s), color, **kw)

    def box(self, w, h, d, at=(0, 0, 0), color="cream", r=.02, seg=1, ry=0, rx=0, rz=0, **kw):
        return self.put(rbox(w, h, d, r, seg), color, at, ry, rx, rz, **kw)

    def absorb(self, other, at=(0, 0, 0), ry=0, s=1):
        """Tempel rakitan lain (jendela, pot, kursi) dengan posisi dan putaran."""
        M = rot(ry)
        for V, F, c, m, n in other.parts:
            self.parts.append(((V * s) @ M.T + np.asarray(at, float), F, c, m, None if n is None else n @ M.T))
        return self

    def tris(self):
        return sum(len(f) * (f.shape[1] - 2) for p in self.parts for f in p[1])

    def build(self, sharp=55, weighted=True):
        mats, V, C4, idx, start, midx, n, ls = [], [], [], [], [], [], 0, 0
        for v, F, c, m, _ in self.parts:
            if m not in mats:
                mats.append(m)
            V.append(v)
            C4.append(np.clip(c, 0, 1))
            for f in F:
                idx.append((f + n).ravel())
                start.append(ls + np.arange(len(f)) * f.shape[1])
                midx.append(np.full(len(f), mats.index(m)))
                ls += f.size
            n += len(v)
        V, C4 = np.concatenate(V), np.concatenate(C4)
        idx, start, midx = np.concatenate(idx), np.concatenate(start), np.concatenate(midx)
        me = bpy.data.meshes.new(self.name)
        me.vertices.add(n)
        me.vertices.foreach_set("co", np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1).ravel().astype("f4"))
        me.loops.add(len(idx))
        me.loops.foreach_set("vertex_index", idx.astype("i4"))
        me.polygons.add(len(start))
        me.polygons.foreach_set("loop_start", start.astype("i4"))
        me.polygons.foreach_set("material_index", midx.astype("i4"))
        me.polygons.foreach_set("use_smooth", np.ones(len(start), bool))
        for m in mats:
            me.materials.append(material(m))
        me.update(calc_edges=True)
        if any(m not in _PLAIN for m in mats):
            a = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", np.concatenate([C4, np.ones((n, 1))], 1).ravel().astype("f4"))
            me.color_attributes.active_color = a
        me.validate()
        if self.weld:
            # Cincin 360 derajat: sambungan awal-akhirnya dilas supaya tidak ada garis.
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
            bm.to_mesh(me)
            bm.free()
        if any(p[4] is not None for p in self.parts):
            N = np.empty(n * 3, "f4")
            me.vertices.foreach_get("normal", N)
            N = N.reshape(-1, 3)
            i = 0
            for p in self.parts:
                if p[4] is not None:
                    q = np.asarray(p[4])
                    N[i:i + len(p[0])] = np.stack([q[:, 0], -q[:, 2], q[:, 1]], 1)
                i += len(p[0])
            me.normals_split_custom_set_from_vertices(N)
        elif sharp:
            me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if weighted and sharp and not any(p[4] is not None for p in self.parts):
            ob.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
        return ob


def mark(name, x, y, z, yaw=0.0):
    """yaw glTF di sumbu Y; 0 = menghadap +Z."""
    return clay.mark(name, (x, -z, y), yaw)


def save(name, *builds, sharp=55):
    """Ekspor kampung_<name>.glb lalu bersihkan adegan untuk aset berikutnya."""
    for b in builds:
        b.build(sharp=sharp)
    bpy.context.view_layer.update()
    clay.export(f"city/kampung_{name}")
    for o in list(bpy.context.scene.objects):
        bpy.data.objects.remove(o)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    bpy.context.view_layer.update()
