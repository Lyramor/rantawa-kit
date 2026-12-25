"""Pembangun karakter bersama Rantawa: badan, muka, rambut, pakaian, dan bobotnya.

CARA KERJANYA
Semua bentuk lunak ditulis sebagai SDF (fungsi jarak, numpy) lalu dijadikan mesh
halus, dirapikan, dan diberi normal dari gradien SDF-nya. Jadi tidak ada faset,
tidak ada sambungan kaku, dan tepi kain selalu bulat. Bobot tulang dihitung dari
posisi titik saja (`skin_weights`), jadi kulit, baju, dan celemek yang bertumpuk
di tempat yang sama selalu bergerak sama dan tidak saling tembus.
Kepala lain cerita: `face` punya topologi cincin di sekitar mata dan mulut,
karena morph butuh titik yang urut.

CONTOH LENGKAP
    import sys; from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
    import body as B

    c = B.Character("ucup", scale=1.06, build="slim", skin="skin_2")
    c.add_face(B.Face(brow_h=0.008, mouth_w=0.04))        # mesh `face` + `eyes`
    c.add("outfit", B.shirt(c, "teal", sleeve=0.42), B.shorts(c, "cream"),
          B.sandals(c, "wood"))
    c.add_skin(arm_from=0.30, leg_from=0.34, foot="shod") # kulit yang kelihatan saja
    c.add("hair", B.hair_short(c, "#2A211E"))
    c.finish("characters/ucup")                           # rig, skin, ekspor

`Build` (atau nama presetnya: slim medium stout belly soft athletic petite) isinya
setengah lebar/dalam badan dalam meter. `B.Build.preset("stout", belly=.05)`.

PAKAIAN (semua mengembalikan list Piece, langsung masuk ke c.add)
    tee hoodie shirt jacket blazer singlet dress(daster/gamis) skirt sarong
    trousers shorts apron sandals shoes  hijab_sporty hijab_draped
    Warna boleh hex atau nama palet clay. `sleeve` 0..1 = pundak ke pergelangan.
    `paint=` di semua pakaian: fungsi motif 3D -> warna, dipanggang ke tekstur.
    Motif jadi: leaf_print flower_print checks stripes batik.
    URUTAN: atasan dulu, baru celana atau rok. Bawahan otomatis diselipkan ke rongga
    c.top supaya tidak tembus, dan apron() juga membaca c.top. sandals()/shoes()
    mengatur c.lift, jadi panggil sebelum add_skin().
    Kulit seperlunya: add_skin(arm_from=sleeve - .12, leg_from=hem + .07). Sepatu
    tidak butuh kulit kaki (foot=None). Kerudung menggantikan rambut, pakai Face(ear=0).
    NPC: Character(..., detail=.5) menurunkan segitiga semua bagian sekaligus.
RAMBUT
    hair_curly hair_short hair_bun hair_bob hair_ponytail hair_thin, atau rakit
    sendiri: scalp_cap() + lock([...titik...]) lewat hair_piece().
AKSESORI
    tube_piece / ball_piece / sdf_piece(..., weight=...). `weight` boleh nama
    tulang ("head"), mode ("body", "skirt", "legs", "drape"), atau fungsi P -> bobot.
    Titik bantu: c.face_point(x, z) = titik di muka, c.scalp(az, el, lift) = titik
    di kulit kepala (derajat; az 0 = depan, 90 = kiri), c.torso_front(x, z).
    c.add("prop_x", ...) bikin node terpisah yang bisa disembunyikan runtime.
    c.spring("spring_tail_1", "head", kepala, ekor) menambah tulang ayun.
MATERIAL
    Warna dasar x COLOR_0. COLOR_0 berisi AO lembut dan rona pipi, jadi runtime
    yang mengganti material harus menyalakan vertexColors. Mesh `face` punya
    beberapa material, artinya di three.js dia jadi Group berisi beberapa mesh
    dengan morph yang sama.
UJI
    pose(rig, {...}), POSES, sheet(...) dipakai skrip build untuk lembar pratinjau.
"""
import math
import os
import subprocess
from dataclasses import dataclass, replace

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.geometry import delaunay_2d_cdt

import clay
import skeleton

BONES = list(skeleton.bone_table())
BI = {n: i for i, n in enumerate(BONES)}
BT = skeleton.bone_table()
DETAIL = [1.0]   # pengali jumlah segitiga, diatur Character(detail=...)
SCRATCH = os.environ.get("KLIP_SCRATCH", "/private/tmp/claude-501/s/189422828807/scratchpad/body")


def bh(n):
    return np.array(BT[n][1], float)


def bt(n):
    return np.array(BT[n][2], float)


# ---------------------------------------------------------------- SDF dasar

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, c, w):
    return np.exp(-((x - c) / w) ** 2)


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def union(fs, k=0.02):
    def f(P):
        d = fs[0](P)
        for g in fs[1:]:
            d = smin(d, g(P), k)
        return d
    return f


def ell(c, r, rot=None):
    """Elipsoid. rot = matriks 3x3 lokal ke dunia."""
    c, r = np.array(c, float), np.array(r, float)

    def f(P):
        q = P - c
        if rot is not None:
            q = q @ rot
        k0 = np.linalg.norm(q / r, axis=1)
        k1 = np.linalg.norm(q / (r * r), axis=1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    return f


def rbox(c, half, r, rot=None):
    c, half = np.array(c, float), np.array(half, float) - r

    def f(P):
        q = P - c
        if rot is not None:
            q = q @ rot
        q = np.abs(q) - half
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
    return f


def path(pts, radii, squash=None):
    """Tabung mengikuti titik, jari-jari boleh berubah. squash = (sumbu, faktor)
    memipihkan penampangnya, misalnya untuk tali atau helai rambut."""
    pts = np.array(pts, float)
    radii = np.broadcast_to(np.array(radii, float), (len(pts),))

    def f(P):
        best = np.full(len(P), 1e3)
        for a, b, ra, rb in zip(pts, pts[1:], radii, radii[1:]):
            ab = b - a
            t = np.clip((P - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
            q = P - a - t[:, None] * ab
            if squash is not None:
                ax = np.array(squash[0], float)
                along = q @ ax
                dist = np.sqrt(np.maximum((q * q).sum(1) - along ** 2, 0) + (along * squash[1]) ** 2)
            else:
                dist = np.sqrt((q * q).sum(1))
            best = np.minimum(best, dist - (ra + (rb - ra) * t))
        return best
    return f


def loft(keys, n=2.2, folds=None):
    """Badan bertumpuk: keys = [(z, setengah lebar, setengah dalam, geser y)].
    folds(P, phi) boleh menambah lipatan, dalam pecahan jari-jari."""
    keys = sorted(keys)
    z = np.array([k[0] for k in keys])
    zz = np.linspace(z[0] - 0.05, z[-1] + 0.05, 400)
    step = zz[1] - zz[0]
    g = np.exp(-0.5 * (np.arange(-40, 41) * step / 0.018) ** 2)
    g /= g.sum()
    cols = [np.convolve(np.pad(np.interp(zz, z, [k[i] for k in keys]), 40, mode="edge"), g, "valid")
            for i in (1, 2, 3)]

    def f(P):
        w, d, y0 = (np.interp(P[:, 2], zz, c) for c in cols)
        y = P[:, 1] - y0
        rad = ((np.abs(P[:, 0]) / w) ** n + (np.abs(y) / d) ** n) ** (1 / n)
        if folds is not None:
            rad = rad / (1 + folds(P, np.arctan2(P[:, 0] / w, -y / d)))
        return (rad - 1) * np.minimum(w, d)
    return f


def clip(f, p, n, r=0.01):
    """Potong: buang sisi yang searah n, dengan tepi membulat r."""
    p, n = np.array(p, float), np.array(n, float)
    n = n / np.linalg.norm(n)
    return lambda P: smax(f(P), (P - p) @ n, r)


def cut(f, g, r=0.01):
    return lambda P: smax(f(P), -g(P), r)


def both(f):
    """Tulis sisi kiri saja, sisi kanan ikut."""
    def g(P):
        Q = P.copy()
        Q[:, 0] = np.abs(Q[:, 0])
        return f(Q)
    return g


def gradient(f, P, e=0.0012):
    G = np.empty_like(P)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        G[:, i] = (f(P + d) - f(P - d)) / (2 * e)
    return G


# ---------------------------------------------------------------- SDF ke mesh

class Piece:
    """Potongan mesh segitiga sebelum digabung: titik, muka, normal, tint, bobot."""

    def __init__(self, V, F, mat, N=None, C=None, weight="body", uv=None, W=None):
        self.V, self.F, self.mat = np.asarray(V, float), np.asarray(F, int), mat
        self.N = N if N is not None else vertex_normals(self.V, self.F)
        self.C = C if C is not None else np.ones((len(self.V), 3))
        self.weight, self.uv, self.W = weight, uv, W

    def mirrored(self):
        s = np.array([-1, 1, 1])
        return Piece(self.V * s, self.F[:, ::-1], self.mat, self.N * s, self.C.copy(), self.weight,
                     None if self.uv is None else self.uv[:, ::-1])


def vertex_normals(V, F):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    N = np.zeros_like(V)
    for i in range(3):
        np.add.at(N, F[:, i], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def _nets(D, lo, h):
    """Surface nets: satu titik per sel yang dilewati permukaan. Hasilnya quad rapi."""
    c = [D[i:D.shape[0] - 1 + i, j:D.shape[1] - 1 + j, k:D.shape[2] - 1 + k]
         for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    off = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    n_in = sum((x < 0).astype(np.int8) for x in c)
    act = np.argwhere((n_in > 0) & (n_in < 8))
    ix = tuple(act.T)
    vals = np.stack([x[ix] for x in c])
    acc, cnt = np.zeros((len(act), 3)), np.zeros(len(act))
    for a in range(8):
        for b in range(a + 1, 8):
            if sum(abs(p - q) for p, q in zip(off[a], off[b])) != 1:
                continue
            cr = (vals[a] < 0) != (vals[b] < 0)
            t = np.where(cr, vals[a] / np.where(cr, vals[a] - vals[b], 1), 0)
            pa, pb = np.array(off[a], float), np.array(off[b], float)
            acc += np.where(cr[:, None], pa + t[:, None] * (pb - pa), 0)
            cnt += cr
    V = lo + (act + acc / cnt[:, None]) * h
    idx = -np.ones(c[0].shape, int)
    idx[ix] = np.arange(len(act))
    quads = []
    S = D < 0
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        s0 = [slice(None)] * 3
        s1 = [slice(None)] * 3
        s0[ax], s1[ax] = slice(0, -1), slice(1, None)
        e = np.argwhere(S[tuple(s0)] != S[tuple(s1)])
        ok = (e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < D.shape[u] - 1) & (e[:, v] < D.shape[v] - 1)
        e = e[ok]
        flip = S[tuple(s0)][tuple(e.T)]

        def cell(du, dv):
            q = e.copy()
            q[:, u] -= du
            q[:, v] -= dv
            return idx[tuple(q.T)]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
        q[~flip] = q[~flip][:, ::-1]
        quads.append(q)
    return V, np.concatenate(quads)


def _tri(V, Q):
    d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1)
    d2 = np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    a = d1 <= d2
    return np.concatenate([Q[a][:, [0, 1, 2]], Q[a][:, [0, 2, 3]],
                           Q[~a][:, [0, 1, 3]], Q[~a][:, [1, 2, 3]]])


def _smooth_pass(V, F, lam=0.5):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    n = len(V)
    cnt = np.bincount(e[:, 0], minlength=n) + np.bincount(e[:, 1], minlength=n)
    out = np.empty_like(V)
    for i in range(V.shape[1]):
        out[:, i] = (np.bincount(e[:, 0], V[e[:, 1], i], n) + np.bincount(e[:, 1], V[e[:, 0], i], n))
    out /= np.maximum(cnt, 1)[:, None]
    return V + (out - V) * lam


def _snap(f, V, limit, n=2):
    for _ in range(n):
        g = gradient(f, V)
        gg = np.maximum((g * g).sum(1), 0.05)
        s = (-f(V) / gg)[:, None] * g
        L = np.linalg.norm(s, axis=1)
        V = V + s * np.minimum(1, limit / np.maximum(L, 1e-9))[:, None]
    return V


def _decimate(V, F, target):
    me = bpy.data.meshes.new("tmp")
    me.from_pydata(V.tolist(), [], F.tolist())
    ob = bpy.data.objects.new("tmp", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio, m.use_collapse_triangulate = target / len(F), True
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    ev.calc_loop_triangles()
    V2 = np.array([v.co for v in ev.vertices])
    F2 = np.array([t.vertices for t in ev.loop_triangles])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return V2, F2


def mesh_sdf(f, lo, hi, voxel=0.007, target=None, relax=3):
    """SDF ke (V, F, N). target = jumlah segitiga setelah disederhanakan."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    n = np.ceil((hi - lo) / voxel).astype(int) + 1
    n = ((n + 3) // 4) * 4 + 1
    axes = [lo[i] + np.arange(n[i]) * voxel for i in range(3)]
    # Petak kasar dulu, yang halus cuma dihitung dekat permukaan. Jauh lebih cepat.
    ca = [a[::4] for a in axes]
    G = np.stack(np.meshgrid(*ca, indexing="ij"), -1).reshape(-1, 3)
    cd = f(G).reshape([len(a) for a in ca])
    near = np.abs(cd) < voxel * 13
    for ax in range(3):
        a = np.moveaxis(near, ax, 0)
        b = a.copy()
        b[1:] |= a[:-1]
        b[:-1] |= a[1:]
        near = np.moveaxis(b, 0, ax)
    ids = [np.clip((np.arange(n[i]) + 2) // 4, 0, len(ca[i]) - 1) for i in range(3)]
    D = cd[np.ix_(*ids)].copy()
    m = near[np.ix_(*ids)]
    w = np.argwhere(m)
    P = lo + w * voxel
    vals = np.concatenate([f(p) for p in np.array_split(P, max(1, len(P) // 200000))])
    D[m] = np.where(vals == 0, 1e-9, vals)
    V, Q = _nets(D, lo, voxel)
    F = _tri(V, Q)
    for _ in range(relax):
        V = _snap(f, _smooth_pass(V, F), voxel * 0.8, 1)
    target = target and int(target * DETAIL[0])
    if target and len(F) > target:
        V, F = _decimate(V, F, target)
        V = _snap(f, V, voxel * 0.5, 2)
    g = gradient(f, V, 0.002)
    N = g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    return V, F, N


def ao(f, V, N, strength=0.4, tint=(0.62, 0.42, 0.36)):
    """Bayangan lembut di cekungan, dari jarak SDF ke depan normal."""
    a = np.ones(len(V))
    for h, w in ((0.012, 0.45), (0.035, 0.55)):
        a -= w * (1 - np.clip(f(V + N * h) / h, 0, 1))
    k = strength * (1 - a)[:, None]
    return 1 - k * (1 - np.array(tint))


def sdf_piece(f, lo, hi, mat, voxel=0.007, target=None, weight="body", ao_f=None, ao_strength=0.4, relax=3):
    """Bentuk SDF apa pun jadi Piece. ao_f = SDF lain untuk ikut menggelapkan."""
    V, F, N = mesh_sdf(f, lo, hi, voxel, target, relax)
    return Piece(V, F, mat, N, ao(ao_f or f, V, N, ao_strength), weight)


def tube_piece(pts, r, mat, weight="body", seg=8, closed=False, caps=True):
    """Tabung halus lewat titik (dihaluskan spline). r boleh list per titik."""
    pts = np.array(pts, float)
    r = np.broadcast_to(np.array(r, float), (len(pts),)).copy()
    n = max(len(pts) * (4 if DETAIL[0] >= .75 else 2), 6) if len(pts) > 2 else 2
    pts, r = spline(pts, n, closed), spline(r[:, None], n, closed)[:, 0]
    T = np.gradient(pts, axis=0)
    if closed:
        T = np.roll(pts, -1, 0) - np.roll(pts, 1, 0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    up = np.cross(T[0], [0.3, 0.2, 0.9])
    V, a = [], np.arange(seg) * 2 * np.pi / seg
    for p, t, rr in zip(pts, T, r):
        up = up - t * (up @ t)
        up /= np.linalg.norm(up)
        s = np.cross(t, up)
        V.append(p + rr * (np.cos(a)[:, None] * up + np.sin(a)[:, None] * s))
    V = np.concatenate(V)
    F, m = [], len(pts)
    for i in range(m if closed else m - 1):
        for j in range(seg):
            q = [i * seg + j, i * seg + (j + 1) % seg, ((i + 1) % m) * seg + (j + 1) % seg, ((i + 1) % m) * seg + j]
            F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    if caps and not closed:
        k = len(V)
        V = np.concatenate([V, [pts[0] - T[0] * r[0] * 0.6, pts[-1] + T[-1] * r[-1] * 0.6]])
        for j in range(seg):
            F += [[k, (j + 1) % seg, j], [k + 1, (m - 1) * seg + j, (m - 1) * seg + (j + 1) % seg]]
    return Piece(V, F, mat, weight=weight)


def ball_piece(c, size, mat, weight="head", sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=0.5)
    V = np.array([v.co for v in bm.verts]) * np.array(size) + np.array(c)
    F = [[v.index for v in fc.verts] for fc in bm.faces]
    bm.free()
    return Piece(V, F, mat, weight=weight)


def spline(p, n, closed=False):
    """Catmull-Rom lewat titik-titik p, diambil n contoh."""
    p = np.asarray(p, float)
    if len(p) == 2:
        return p[0] + np.linspace(0, 1, n)[:, None] * (p[1] - p[0])
    if closed:
        e, u = np.concatenate([p[-1:], p, p[:2]]), np.arange(n) * len(p) / n
    else:
        e, u = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]]), np.linspace(0, len(p) - 1 - 1e-9, n)
    i = u.astype(int)
    t = (u - i)[:, None]
    a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
    return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)


# ---------------------------------------------------------------- material

def cmat(name, color, rough=0.85, image=None, glow=0.0):
    """Material clay yang warnanya dikali COLOR_0."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = clay.mat(name, "#FFFFFF" if image else color, rough, glow=glow)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    mx = nt.nodes.new("ShaderNodeMix")
    mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"
    ins = [s for s in mx.inputs if s.type == "RGBA"]
    fac = next(s for s in mx.inputs if s.type == "VALUE")
    fac.default_value = 1
    if image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image
        nt.links.new(t.outputs["Color"], ins[0])
    else:
        ins[0].default_value = clay.linear(color)
    nt.links.new(vc.outputs["Color"], ins[1])
    nt.links.new(next(s for s in mx.outputs if s.type == "RGBA"), b.inputs["Base Color"])
    return m


def cloth(color, tag=None, rough=0.9):
    """Material kain. Nama ikut warnanya supaya kain sewarna jadi satu draw call."""
    if not isinstance(color, str):
        return color
    return cmat("cloth_" + (tag or color.lstrip("#").lower()), color, rough)


# ---------------------------------------------------------------- badan

@dataclass
class Build:
    """Setengah lebar (w) dan setengah dalam (d) badan, meter."""
    chest_w: float = 0.138
    chest_d: float = 0.100
    waist_w: float = 0.126
    waist_d: float = 0.098
    hip_w: float = 0.142
    hip_d: float = 0.108
    belly: float = 0.0     # perut maju
    bust: float = 0.0
    neck: float = 0.080
    arm: float = 0.047
    forearm: float = 0.041
    thigh: float = 0.074
    calf: float = 0.055

    @staticmethod
    def preset(name, **kw):
        p = dict(
            medium={},
            slim=dict(chest_w=.124, chest_d=.095, waist_w=.108, waist_d=.084, hip_w=.124, hip_d=.094,
                      neck=.070, arm=.040, forearm=.036, thigh=.064, calf=.047),
            petite=dict(chest_w=.120, chest_d=.093, waist_w=.106, waist_d=.084, hip_w=.128, hip_d=.098,
                        neck=.068, arm=.039, forearm=.035, thigh=.066, calf=.048),
            athletic=dict(chest_w=.144, chest_d=.104, waist_w=.116, waist_d=.092, hip_w=.136, hip_d=.104,
                          arm=.050, forearm=.043),
            soft=dict(chest_w=.144, chest_d=.108, waist_w=.140, waist_d=.112, hip_w=.158, hip_d=.122,
                      belly=.012, bust=.018, arm=.052, forearm=.043, thigh=.080, calf=.057),
            stout=dict(chest_w=.156, chest_d=.118, waist_w=.152, waist_d=.122, hip_w=.164, hip_d=.121,
                       belly=.020, bust=.024, neck=.088, arm=.058, forearm=.047, thigh=.084, calf=.060),
            belly=dict(chest_w=.148, chest_d=.108, waist_w=.156, waist_d=.132, hip_w=.150, hip_d=.118,
                       belly=.052, neck=.088, arm=.051, forearm=.044, thigh=.076),
        )[name]
        return replace(Build(**p), **kw)

    def keys(self, e=0.0):
        """Irisan badan untuk loft(), dilebarkan e (kelonggaran baju)."""
        s = self
        k = [(.40, s.hip_w * .84, s.hip_d * .86, .010), (.47, s.hip_w * .98, s.hip_d, .010),
             (.53, s.hip_w, s.hip_d * 1.0, .006 - s.belly * .3),
             (.62, s.waist_w * 1.04, s.waist_d + s.belly * .35, -s.belly * .75),
             (.71, s.waist_w * 1.01, s.waist_d + s.belly * .35, -s.belly * .85 - s.bust * .2),
             (.80, s.chest_w * .99, s.chest_d + s.bust * .5, -s.bust * .75 - s.belly * .3),
             (.87, s.chest_w, s.chest_d + s.bust * .2, -s.bust * .4),
             (.930, s.chest_w * .92, s.chest_d * .88, .004),
             (.975, s.neck * 1.42, s.neck * 1.18, .006), (1.015, s.neck * 1.08, s.neck * 1.0, .004),
             (1.10, s.neck, s.neck * .97, -.004)]
        # Di atas kerah kelonggarannya dibalik jadi negatif, supaya baju tidak ikut
        # membungkus leher dan lubang lehernya bersih.
        g = lambda z: e if z < .98 else (e * .5 if z < 1.02 else -.03) if e > 0 else e
        return [(z, w + g(z), d + g(z), y) for z, w, d, y in k]


S_, E_, W_ = bh("upper_arm_L"), bh("forearm_L"), bh("hand_L")
ARM = (W_ - S_) / np.linalg.norm(W_ - S_)
ARM_L = np.linalg.norm(W_ - S_)
HAND = (bt("hand_L") - W_) / np.linalg.norm(bt("hand_L") - W_)


def on_arm(t):
    """Titik di sumbu lengan; 0 pundak, 1 pergelangan."""
    te = np.linalg.norm(E_ - S_) / ARM_L
    return S_ + (E_ - S_) * t / te if t < te else E_ + (W_ - E_) * (t - te) / (1 - te)


def arm_sdf(b, e=0.0, start=-0.1, end=1.0, flare=0.0):
    """Lengan kiri dengan kelonggaran e; flare melebarkan ujungnya."""
    ts = np.linspace(max(start, 0), end, 6)
    pts = [on_arm(t) for t in ts]
    r = [np.interp(t, [0, .25, .5, .8, 1], [b.arm * .96, b.arm * 1.02, b.arm * .95, b.forearm, b.forearm * .82]) + e
         + flare * smooth(end - .45, end, t) for t in ts]
    if start < 0:
        pts, r = [np.array([0.045, 0.004, 0.962]), np.array([0.110, 0.002, 0.950])] + pts, [b.arm * .85 + e] * 2 + r
    return path(pts, r)


def hand_sdf():
    nrm = np.array([-HAND[2], 0, HAND[0]])
    R = np.stack([HAND, [0, 1, 0], nrm], 1)
    palm = rbox(W_ + HAND * .034 + [0, -.002, 0], (.031, .039, .0225), .021, R)
    wrist = path([W_ - HAND * .02, W_ + HAND * .02], [.034, .032])
    K, M, T = bh("fingers_1_L"), bt("fingers_1_L"), bt("fingers_2_L")

    def mitten(P):
        Q = P.copy()
        y = P[:, 1] - .0125
        Q[:, 1] = .012 + y - np.clip(y, -.0085, .0105)
        d = path([K - HAND * .012, M, T], [.0172, .0165, .0138])(Q)
        # Dua alur tipis biar kebaca jari, bukan sarung tangan bayi.
        far = smooth(.0, .014, (P - K) @ HAND)
        return d + .0022 * far * (bump(y, -.0075, .0032) + bump(y, .0085, .0032))
    dy = np.array([0, -.0095, 0])
    index = path([bh("index_1_L") + dy - HAND * .012, bt("index_1_L") + dy, bt("index_2_L") + dy],
                 [.0160, .0150, .0130])
    thumb = path([[.402, -.012, .636], bh("thumb_1_L"), bt("thumb_1_L"), bt("thumb_2_L")],
                 [.020, .0190, .0168, .0138])
    base = union([wrist, palm], .03)

    def f(P):
        p = base(P)
        return smin(np.minimum(smin(p, mitten(P), .012), smin(p, index(P), .010)), thumb(P), .012)
    return f


def leg_sdf(b, e=0.0, top=.50, bottom=.075, flare=0.0, k=None):
    H, K, A = bh("thigh_L"), bh("shin_L"), bh("foot_L")
    zs = [z for z in (.50, .40, .285, .20, .13, .075, .03) if bottom - .001 <= z <= top + .001]
    if zs[-1] > bottom:
        zs.append(bottom)
    pts = [[np.interp(z, [.075, .285, .5], [A[0], K[0], H[0]]), np.interp(z, [.075, .285, .5], [A[1], K[1], H[1]]), z] for z in zs]
    r = [np.interp(z, [.075, .13, .2, .285, .4, .5], [max(b.calf * .74, .040), max(b.calf * .82, .043), b.calf, b.calf * 1.04, min(b.thigh * .94, b.hip_w - .076), min(b.thigh * .85, b.hip_w - .084)]) + e
         + flare * (1 - smooth(bottom, bottom + .2, z)) for z in zs]
    return path(pts, r)


def foot_sdf(lift=0.0, b=None):
    s = lift
    parts = [ell((.097, .030, s + .032), (.034, .038, .036)),
             path([(.097, .016, s + .056), (.100, -.055, s + .036), (.101, -.100, s + .024)], [.036, .036, .030]),
             ell((.102, -.092, s + .022), (.043, .046, .027))]
    toes = [((.080, -.143, s + .017), (.0165, .026, .0165)), ((.1005, -.143, s + .0145), (.0115, .021, .0135)),
            ((.1165, -.135, s + .0135), (.0108, .020, .0128)), ((.1305, -.123, s + .0130), (.0102, .019, .0122))]
    main = union(parts, .035)
    ts = [ell(*t) for t in toes]

    def f(P):
        d = main(P)
        t = np.min([g(P) for g in ts], 0)
        return smax(smin(d, t, .012), s - P[:, 2], .010)
    return f


# ---------------------------------------------------------------- bobot

def skin_weights(P, b, mode="body"):
    """Bobot halus dari posisi. mode: body, legs (celana, tanpa telapak), skirt
    (rok ikut paha dan betis), drape (kain di kepala jatuh ke dada), nama tulang."""
    n = len(P)
    W = np.zeros((n, len(BONES)))
    if callable(mode):
        return mode(P)
    if mode in BI:
        W[:, BI[mode]] = 1
        return W
    x, y, z = P.T
    if mode == "drape":
        # Kain penutup kepala: atas dagu ikut kepala, bawahnya pelan-pelan ke dada.
        hd = smooth(.985, 1.095, z)
        nk = (1 - hd) * smooth(.93, 1.0, z) * .55
        W[:, BI["head"]], W[:, BI["neck"]] = hd, nk
        rest = 1 - hd - nk
        for s, q in (("L", x), ("R", -x)):
            sh = rest * smooth(.07, .23, q) * .92
            arm = smooth(.12, .25, q) * .72
            W[:, BI[f"shoulder_{s}"]] = sh * (1 - arm)
            W[:, BI[f"upper_arm_{s}"]] = sh * arm
        low = 1 - smooth(.68, .80, z)
        r2 = 1 - W.sum(1)
        W[:, BI["spine"]], W[:, BI["chest"]] = r2 * low, r2 * (1 - low)
        return W
    # rantai badan
    a, c = smooth(.565, .675, z), smooth(.705, .815, z)
    k, h = smooth(.945, 1.005, z), smooth(1.005, 1.065, z)
    core = dict(hips=1 - a, spine=a * (1 - c), chest=a * c * (1 - k), neck=k * (1 - h), head=k * h)
    # kaki
    if mode == "skirt":
        leg = 1 - smooth(.41, .57, z + .36 * np.clip(y, -.14, .14))
        lr = smooth(-.10, .10, x)
        shin = 1 - smooth(.20, .355, z)
        foot = toe = np.zeros(n)
    else:
        leg = 1 - smooth(.415, .565, z + .38 * np.clip(y, -.12, .12))
        lr = smooth(-.03, .03, x)
        shin = 1 - smooth(.225, .345, z)
        foot = np.maximum(1 - smooth(.055, .110, z + .2 * y), smooth(.03, .07, -y) * (z < .15))
        toe = smooth(-.022, .022, -(y + .092))
        if mode == "legs":
            foot = foot * smooth(.10, .05, z) * .5
            toe = toe * 0
    torso = 1.0
    tb = loft(b.keys(), 2.2)(P)
    for s, sg in (("L", 1.0), ("R", -1.0)):
        q = P * [sg, 1, 1]
        d_arm = path([S_, E_, W_, bt("hand_L"), bt("fingers_2_L")], [b.arm, b.arm, b.forearm, .034, .03])(q)
        d_body = np.minimum(tb, leg_sdf(b)(q))
        arm = 1 / (1 + np.exp(np.clip((d_arm - d_body) / .013, -40, 40)))
        # Di pundak perbandingan jaraknya imbang, jadi bidang ini yang menentukan
        # seberapa jauh kain ikut naik waktu tangan diangkat.
        arm = arm * smooth(-.055, .060, (q - S_) @ np.array([.86, 0, -.51]))
        el = smooth(-.048, .048, (q - E_) @ ARM)
        wr = smooth(-.026, .026, (q - W_) @ HAND)
        W[:, BI[f"upper_arm_{s}"]] = arm * (1 - el)
        W[:, BI[f"forearm_{s}"]] = arm * el * (1 - wr)
        hand = arm * el * wr
        T1, T2 = bh("thumb_1_L"), bh("thumb_2_L")
        dt = path([T1, T2, bt("thumb_2_L")], [.016, .015, .012])(q)
        dp = np.minimum(path([W_, bh("fingers_1_L"), bt("fingers_2_L")], [.026, .022, .016])(q),
                        path([bh("index_1_L"), bt("index_2_L")], [.015, .012])(q))
        td = (T2 - T1) / np.linalg.norm(T2 - T1)
        th = 1 / (1 + np.exp(np.clip((dt - dp) / .003, -40, 40))) * smooth(-.012, .012, (q - T1) @ td)
        t2 = smooth(-.010, .010, (q - T2) @ td)
        fg = smooth(-.012, .012, (q - bh("fingers_1_L")) @ HAND) * (1 - th)
        f2 = smooth(-.010, .010, (q - bh("fingers_2_L")) @ HAND)
        ix = 1 - smooth(-.0172, -.0140, q[:, 1])
        W[:, BI[f"thumb_1_{s}"]], W[:, BI[f"thumb_2_{s}"]] = hand * th * (1 - t2), hand * th * t2
        for nm, share in (("index", ix), ("fingers", 1 - ix)):
            W[:, BI[f"{nm}_1_{s}"]] = hand * fg * share * (1 - f2)
            W[:, BI[f"{nm}_2_{s}"]] = hand * fg * share * f2
        W[:, BI[f"hand_{s}"]] = hand * (1 - th) * (1 - fg)
        torso = torso - arm
        side = lr if s == "L" else 1 - lr
        W[:, BI[f"thigh_{s}"]] = leg * side * (1 - shin)
        W[:, BI[f"shin_{s}"]] = leg * side * shin * (1 - foot)
        W[:, BI[f"foot_{s}"]] = leg * side * shin * foot * (1 - toe)
        W[:, BI[f"toe_{s}"]] = leg * side * shin * foot * toe
    torso = np.clip(torso, 0, 1)
    legcols = [BI[f"{n}_{s}"] for n in ("thigh", "shin", "foot", "toe") for s in "LR"]
    W[:, legcols] *= torso[:, None]
    for nm, w in core.items():
        W[:, BI[nm]] = w * torso * (1 - leg)
    for s, q in (("L", x), ("R", -x)):
        sh = W[:, BI["chest"]] * smooth(.05, .155, q) * smooth(.80, .91, z) * .85
        W[:, BI["chest"]] -= sh
        W[:, BI[f"shoulder_{s}"]] += sh
    return W


def limit4(W):
    keep = np.argsort(W, 1)[:, -4:]
    out = np.zeros_like(W)
    r = np.arange(len(W))[:, None]
    v = W[r, keep]
    v[v < .012] = 0
    out[r, keep] = v
    s = out.sum(1)
    out[s < 1e-6, BI["hips"]] = 1
    return out / out.sum(1)[:, None]


# ---------------------------------------------------------------- muka

EYE = bh("eye_L")
HEAD_O = np.array([0, -.02, 1.27])

MORPHS = ("blink_L blink_R smile sad angry surprised brow_up brow_down brow_sad "
          "mouth_A mouth_I mouth_U mouth_E mouth_O mouth_M").split()


@dataclass
class Face:
    """Bentuk muka. Ukuran meter; pengali 1.0 = Jaya."""
    width: float = 1.0          # lebar tempurung
    jaw: float = 1.0            # lebar rahang
    chin: float = 0.0           # dagu turun/maju
    cheek: float = 1.0          # pipi
    eye_w: float = .0445        # setengah lebar bukaan mata
    eye_up: float = .0375       # bukaan atas
    eye_lo: float = .0325       # bukaan bawah
    eye_tilt: float = .004      # sudut luar naik
    lid: float = .10            # kelopak atas turun saat santai (0..1)
    iris: float = .0315
    pupil: float = .0165
    iris_color: str = "#7A4524"
    lash: float = .0030         # tebal garis bulu mata
    wing: float = 0.0           # ujung bulu mata naik, untuk perempuan
    brow_h: float = .0105       # setengah tebal alis
    brow_z: float = .0685       # tinggi alis dari pusat mata
    brow_arch: float = .010
    brow_x: tuple = (-.040, .046)   # ujung dalam dan luar dari pusat mata
    brow_tilt: float = .000     # ujung luar lebih tinggi
    brow_color: str = "#2A211E"
    nose: tuple = (.026, .021, .018)   # setengah lebar, dalam, tinggi
    nose_z: float = 1.207
    mouth_w: float = .038
    mouth_z: float = 1.147
    mouth_curve: float = .0045  # sudut bibir naik saat santai
    lip: str = "#A8604A"
    lip_h: float = .0036
    blush: float = .55
    blush_color: str = "#E8826A"
    ear: float = 1.0            # 0 = tanpa telinga (ketutup kerudung)
    creases: float = 0.0        # garis senyum halus untuk yang berumur


EYE_R = .072


def skull_sdf(F):
    """Kepala tanpa kelopak dan hidung, dipakai rambut dan kerudung."""
    w = F.width
    return union([ell((0, -.010, 1.325), (.236 * w, .230, .228)),
                  ell((0, -.044 - F.chin * .3, 1.178 - F.chin * .5), (.190 * F.jaw, .194, .152 + F.chin * .5)),
                  both(ell((.106 * F.jaw, -.150, 1.168), (.076 * F.cheek, .066, .056 * F.cheek)))], .085)


def head_sdf(F):
    sk = skull_sdf(F)
    lids = both(ell(EYE, (EYE_R + .007,) * 3))
    nx, ny, nz = F.nose
    nose = union([ell((0, -.252, F.nose_z), (nx * .82, ny * 1.5, nz)),
                  both(ell((nx * .62, -.246, F.nose_z - .004), (nx * .48, ny, nz * .72)))], .014)
    tip = ell((0, -.236, F.nose_z + .018), (nx * .45, ny, nz * 1.2))

    def f(P):
        d = smin(sk(P), lids(P), .034)
        d = smin(d, tip(P), .03)
        d = smin(d, nose(P), .014)
        if F.creases:
            X = np.abs(P[:, 0])
            line = X - np.interp(P[:, 2], [1.115, 1.15, 1.19], [.070, .064, .044])
            d = d + F.creases * .005 * bump(line, 0, .006) * smooth(1.105, 1.13, P[:, 2]) * (1 - smooth(1.175, 1.20, P[:, 2])) * (P[:, 1] < 0)
        return d
    return f


def ear_sdf(F):
    s = F.ear
    R = np.array(Quaternion((0, 0, 1), math.radians(-24)).to_matrix() @ Quaternion((1, 0, 0), math.radians(-8)).to_matrix())
    c = np.array([.232 * F.width, .012, 1.225])
    outer = ell(c, (.024 * s, .040 * s, .054 * s), R)
    bowl = ell(c + [.020 * s, -.014 * s, .004], (.017 * s, .026 * s, .036 * s), R)
    lobe = ell(c + [-.004, -.008, -.042 * s], (.017 * s, .021 * s, .020 * s), R)
    inner = ell(c + [.004, -.010 * s, -.004], (.013 * s, .012 * s, .016 * s), R)
    return lambda P: smin(smax(smin(outer(P), lobe(P), .015), -bowl(P), .012), inner(P), .008)


class FaceMesh:
    """Kulit muka + mulut + alis + garis mata, dihitung ulang penuh untuk tiap ekspresi.

    Tiap morph = bentuk(ekspresi) - bentuk(santai), jadi lekuknya selalu menempel di
    permukaan kepala, bukan digeser lurus begitu saja.
    """
    RHO = [.965, 1.02, 1.10, 1.24, 1.44, 1.70, 2.02]
    MD = [0, 1.0, 2.6, .0135, .022, .033]      # jarak cincin bibir; tiga pertama x lip_h
    NT, NM = 36, 40

    def __init__(self, F):
        self.F, self.f = F, head_sdf(F)
        self.MD = [0, F.lip_h, F.lip_h * 2.3, .0135, .022, .033]
        if DETAIL[0] < .75:
            self.NT, self.NM = 28, 32
        self.th = np.arange(self.NT) * 2 * np.pi / self.NT
        self.tm = np.arange(self.NM) * 2 * np.pi / self.NM
        rest = {}
        parts, tags = [], []
        for sg in (1, -1):
            for r in range(len(self.RHO)):
                parts.append(self._eye_ring(rest, sg, r, domain=True))
        for r in range(len(self.MD)):
            parts.append(self._front(*self._mouth_xz(rest, r, domain=True)))
        self.nring = sum(map(len, parts))
        self.scatter = self._scatter()
        dom = np.concatenate(parts + [self.scatter])
        self.dom = dom
        self.tris = self._triangulate(dom)

    # --- proyeksi
    def _front(self, x, z, lift=0.0):
        """Titik di permukaan muka dilihat lurus dari depan."""
        P = np.stack([x, np.full_like(x, -.36), z], 1)
        for _ in range(40):
            P[:, 1] += np.clip(self.f(P), -.05, .05) * .8
        P[:, 1] -= lift
        return P

    # --- mata
    def _open(self, st, sg):
        """Tinggi tepi kelopak per sudut: (x, z) relatif pusat mata, sisi kiri."""
        F, s = self.F, "L" if sg > 0 else "R"
        c, si = np.cos(self.th), np.sin(self.th)
        X = F.eye_w * np.sign(c) * np.abs(c) ** .92
        u = X / F.eye_w
        arch = np.abs(si) ** .86
        tilt = F.eye_tilt * u
        close = -.0125 + tilt * .4 - .005 * (1 - u * u)
        up0, lo0 = F.eye_up * arch + tilt, -F.eye_lo * arch + tilt
        cu = F.lid + st.get("lid", 0) + st.get("lid_in", 0) * (1 - u) / 2 + st.get("lid_out", 0) * (1 + u) / 2
        cl = st.get("low", 0) + 0 * u
        bl = st.get("blink_" + s, 0)
        # Senyum mendorong kelopak bawah jadi melengkung, bukan cuma naik.
        up = up0 + (close + .0006 * arch - up0) * np.clip(cu + (1 - cu) * bl, -.5, 1)
        lo = lo0 + (close - .0006 * arch - lo0) * np.clip(cl + (1 - cl) * bl, -.4, 1)
        return X, np.where(si >= 0, up, lo), np.where(si >= 0, up0, lo0), si

    def _eye_ring(self, st, sg, r, domain=False):
        X, Z, Z0, si = self._open(st, sg)
        rho = self.RHO[r]
        A = self.F.eye_w * (rho - 1)
        c = np.cos(self.th)
        fall = 1 if rho <= 1.05 else max(0, 1 - (rho - 1.02) / 1.0) ** 1.6
        x = X + A * c * .92
        z = Z0 * rho + (Z - Z0) * fall
        x = np.maximum(x, -EYE[0] + .008)
        if r == 0 and not domain:
            z = Z + (Z0 * rho - Z0)
            # Tepi dalam kelopak nempel di bola mata.
            y = -np.sqrt(np.maximum((EYE_R + .0012) ** 2 - x ** 2 - z ** 2, 1e-6))
            P = np.stack([x, y, z], 1) + EYE
        else:
            P = self._front(x + EYE[0], z + EYE[2])
        return P * [sg, 1, 1]

    # --- mulut
    def _outline(self, st, d, grow=1.0):
        F, c, s = self.F, np.cos(self.tm), np.sin(self.tm)
        w = F.mouth_w + st.get("mw", 0)
        rnd = 1 - .25 * st.get("round", 0)
        x = (w + d) * np.sign(c) * np.abs(c) ** rnd
        u = np.clip(np.abs(x) / (F.mouth_w + st.get("mw", 0)), 0, 1.12)
        curve = (F.mouth_curve + st.get("corner", 0)) * u ** 1.7 - st.get("corner", 0) * .35
        up, lo = st.get("mu", 0) * grow, st.get("ml", 0) * grow
        z = curve + np.where(s >= 0, up, lo) * np.sign(s) * np.abs(s) ** .8 + d * s
        return x, z + st.get("mz", 0)

    def _mouth_xz(self, st, r, domain=False):
        d = self.MD[r]
        x, z = self._outline(st, d)
        s = np.sin(self.tm)
        k = r / (len(self.MD) - 1)
        if domain:
            z = z + (.011 * (1 - k * .6)) * s
        return x, z + self.F.mouth_z

    # --- sisa kulit
    def _scatter(self):
        """Titik bebas dengan jarak minimal: rapat di muka, renggang di belakang."""
        n = 26000
        i = np.arange(n) + .5
        ph = np.arccos(1 - 2 * i / n)
        th = np.pi * (1 + 5 ** .5) * i
        D = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1)
        P = self._radial(D)
        front = smooth(.02, -.12, P[:, 1])
        space = (.027 - .0115 * front) * (1 if DETAIL[0] >= .75 else 1.35) - .0055 * bump(P[:, 0], 0, .04) * bump(P[:, 2], self.F.nose_z, .03) * front
        F = self.F
        ok = np.ones(n, bool)
        rho = np.hypot((np.abs(P[:, 0]) - EYE[0]) / F.eye_w, (P[:, 2] - EYE[2]) / (.5 * (F.eye_up + F.eye_lo)))
        ok &= ~((rho < self.RHO[-1] + .16) & (P[:, 1] < -.05))
        mr = np.hypot(P[:, 0] / (F.mouth_w + self.MD[-1] + .007), (P[:, 2] - F.mouth_z) / (self.MD[-1] + .013))
        ok &= ~((mr < 1) & (P[:, 1] < -.05))
        ok &= D[:, 1] < .985
        order = np.random.default_rng(7).permutation(n)
        cell, taken, out = .036, {}, []
        for j in order:
            if not ok[j]:
                continue
            p, s = P[j], space[j]
            key = tuple((p // cell).astype(int))
            bad = False
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for c in (-1, 0, 1):
                        for q in taken.get((key[0] + a, key[1] + b, key[2] + c), ()):
                            if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 < s * s:
                                bad = True
                                break
            if not bad:
                taken.setdefault(key, []).append(p)
                out.append(p)
        return np.array(out)

    def _radial(self, D, lift=0.0):
        t = np.full(len(D), .42)
        for _ in range(40):
            t -= np.clip(self.f(HEAD_O + D * t[:, None]), -.08, .08) * .8
        return HEAD_O + D * (t + lift)[:, None]

    def _triangulate(self, P):
        # Proyeksi stereografis dari belakang kepala mempertahankan Delaunay di bola.
        D = P - HEAD_O
        D /= np.linalg.norm(D, axis=1)[:, None]
        uv = D[:, [0, 2]] / (1.0 - D[:, 1])[:, None]
        edges, ring, start = [], [], 0
        sizes = [self.NT] * (2 * len(self.RHO)) + [self.NM] * len(self.MD)
        holes = []
        for i, m in enumerate(sizes):
            idx = [start + j for j in range(m)]
            edges += list(zip(idx, idx[1:] + idx[:1]))
            if i in (0, len(self.RHO), 2 * len(self.RHO)):
                holes.append(set(idx))
            start += m
        r = delaunay_2d_cdt([Vector(p) for p in uv], edges, [], 0, 1e-7, True)
        if len(r[0]) != len(P):
            raise RuntimeError(f"cincin muka bertabrakan: {len(P)} titik jadi {len(r[0])}")
        back = [o[0] for o in r[3]]
        F = np.array([[back[i] for i in t] for t in r[2]])
        F = F[[not any(set(t) <= h for h in holes) for t in F.tolist()]]
        n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        # Arah dinilai di bidang 2D supaya lipatan kecil di kelopak tidak ikut terbalik.
        a, b, c = uv[F[:, 0]], uv[F[:, 1]], uv[F[:, 2]]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        F[area < 0] = F[area < 0][:, ::-1]
        # tutup lubang kecil di belakang kepala
        cnt = {}
        for t in F.tolist():
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                cnt[e] = 1
        rim = [e for e in cnt if (e[1], e[0]) not in cnt and not any(e[0] in h for h in holes)]
        self.back_rim = rim
        return F

    # --- semua digabung
    def shape(self, st):
        F = self.F
        skin = []
        for sg in (1, -1):
            for r in range(len(self.RHO)):
                skin.append(self._eye_ring(st, sg, r))
        pucker = st.get("pucker", 0)
        rest_m = []
        for r in range(len(self.MD)):
            x, z = self._mouth_xz(st, r)
            x0, z0 = self._mouth_xz({}, r)
            k = max(0, 1 - r / (len(self.MD) - 1))
            fall = 1 if r <= 1 else (.9, .62, .33, .10)[r - 2]
            x, z = x0 + (x - x0) * fall, z0 + (z - z0) * fall
            P = self._front(x, z)
            # Bibir dalam masuk sedikit: ini yang bikin garis mulut kebaca waktu mingkem.
            P[:, 1] += (.0065, .0002, -.0016, 0, 0, 0)[r]
            P[:, 1] -= pucker * (1, 1, .9, .55, .2, 0)[r]
            if r <= 2:
                P[:, 1] += st.get("press", 0) * (1, .8, .1)[r]
            skin.append(P)
        S = self.scatter.copy()
        skin = np.concatenate(skin + [S, [self.scatter[np.argmax(self.scatter[:, 1])] * [0, 1, 1]]])
        self._fields(skin, st)
        return dict(skin=skin, brows=self._brows(st), lash=self._lash(st), mouth=self._mouth_parts(st))

    def _fields(self, P, st):
        """Pipi naik dan rahang turun, untuk semua titik kulit."""
        x, y, z = P.T
        fr = smooth(.03, -.06, y)
        ck, jaw = st.get("cheek", 0), st.get("jaw", 0)
        if ck:
            b = np.exp(-(((np.abs(x) - .108) / .045) ** 2 + ((z - 1.178) / .034) ** 2)) * fr
            P[:, 2] += ck * .55 * b
            P[:, 1] -= ck * .9 * b
            P[:, 0] += np.sign(x) * ck * .25 * b
        if jaw:
            b = (1 - smooth(1.085, 1.150, z)) * fr * (1 - smooth(.09, .19, np.abs(x)))
            P[:, 2] -= jaw * b

    def _brows(self, st):
        F, out = self.F, []
        n, m = 11, 8
        t = np.linspace(0, 1, n)
        for sg in (1, -1):
            x = EYE[0] + F.brow_x[0] + st.get("bx", 0) * (1 - t) ** 1.5 + (F.brow_x[1] - F.brow_x[0]) * t
            z = (EYE[2] + F.brow_z + F.brow_arch * np.sin(np.pi * np.clip(t * .92 + .04, 0, 1)) + F.brow_tilt * (2 * t - 1)
                 + st.get("bin", 0) * (1 - t) ** 1.4 + st.get("bout", 0) * t ** 1.4
                 + st.get("bmid", 0) * 4 * t * (1 - t) + st.get("b", 0))
            C = self._front(x, z)
            h = F.brow_h * (1 - .62 * t ** 1.8) * (1 - .30 * (1 - t) ** 4)
            g = gradient(self.f, C, .004)
            N = g / np.linalg.norm(g, axis=1)[:, None]
            T = np.gradient(C, axis=0)
            U = np.cross(N, T)
            U /= np.linalg.norm(U, axis=1)[:, None]
            U *= np.sign(U[:, 2:3])
            rows = []
            for i in range(n):
                a = np.arange(m) * 2 * np.pi / m
                rows.append(C[i] + h[i] * np.cos(a)[:, None] * U[i] + (.0052 * np.sin(a)[:, None] + .0012) * N[i])
            ends = [C[0] - (C[1] - C[0]) * .45 + N[0] * .0015, C[-1] + (C[-1] - C[-2]) * .6 + N[-1] * .001]
            out.append(np.concatenate(rows + [ends]) * [sg, 1, 1])
        return np.concatenate(out)

    def _brow_faces(self):
        n, m, F = 11, 8, []
        for i in range(n - 1):
            for j in range(m):
                a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
                F += [[a, c, b], [a, d, c]]
        for j in range(m):
            F += [[n * m, j, (j + 1) % m], [n * m + 1, (n - 1) * m + (j + 1) % m, (n - 1) * m + j]]
        F = np.array(F)
        return np.concatenate([F, F[:, ::-1] + n * m + 2])

    LN, LM = 15, 6

    def _lash(self, st):
        """Garis gelap di tepi kelopak atas, ikut kelopaknya."""
        F, out = self.F, []
        for sg in (1, -1):
            X, Z, _, si = self._open(st, sg)
            half = self.NT // 2
            j = np.arange(0, half + 1)
            t = np.linspace(0, half, self.LN)
            x, z = np.interp(t, j, X[j]), np.interp(t, j, Z[j])
            u = t / half                               # 0 = sudut luar
            x = x + F.wing * .9 * np.clip(1 - u / .16, 0, 1)
            z = z + F.wing * .8 * np.clip(1 - u / .16, 0, 1)
            y = -np.sqrt(np.maximum((EYE_R + .0066) ** 2 - x ** 2 - z ** 2, 1e-6))
            C = np.stack([x, y, z], 1)
            N = C / np.linalg.norm(C, axis=1)[:, None]
            T = np.gradient(C, axis=0)
            U = np.cross(T, N)
            U /= np.linalg.norm(U, axis=1)[:, None]
            r = F.lash * np.clip(np.sin(np.pi * np.clip(u * .92 + .06, 0, 1)), 0, 1) ** .55 + .0004
            a = np.arange(self.LM) * 2 * np.pi / self.LM
            rows = [EYE + C[i] + r[i] * (np.cos(a)[:, None] * U[i] + .8 * np.sin(a)[:, None] * N[i]) for i in range(self.LN)]
            out.append(np.concatenate(rows) * [sg, 1, 1])
        return np.concatenate(out)

    def _lash_faces(self):
        n, m, F = self.LN, self.LM, []
        for i in range(n - 1):
            for j in range(m):
                a, b, c, d = i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j
                F += [[a, b, c], [a, c, d]]
        F = np.array(F)
        return np.concatenate([F, F[:, ::-1] + n * m])

    def _mouth_parts(self, st):
        """Rongga, gigi atas, lidah. Waktu mingkem semuanya sembunyi di balik bibir."""
        F = self.F
        jaw = st.get("jaw", 0)
        x0, z0 = self._mouth_xz(st, 0)
        lip = self._front(x0, z0)
        lip[:, 1] += .0065 - st.get("pucker", 0) + st.get("press", 0)
        open_ = st.get("mu", 0) + st.get("ml", 0)
        cz = F.mouth_z + st.get("mz", 0) + (st.get("mu", 0) - st.get("ml", 0)) / 2
        c, s = np.cos(self.tm), np.sin(self.tm)
        w = max(F.mouth_w + st.get("mw", 0) + .004, .030)
        rows = [lip]
        for grow, dep in ((1.0, .012), (1.0, .030), (.62, .046)):
            x, z = (w * grow) * c, cz + (open_ / 2 + .011) * grow * s
            P = self._front(x, z)
            P[:, 1] = P[:, 1] * .4 + self._front(np.zeros(1), np.array([cz]))[0, 1] * .6 + dep
            rows.append(P)
        rows.append(rows[-1].mean(0)[None] + [0, .004, 0])
        cav = np.concatenate(rows)
        # gigi: satu pita bulat, bukan gigi satu-satu
        tx = np.linspace(-1, 1, 13)
        tw = F.mouth_w * .86 + st.get("tw", 0)
        X = tx * tw
        zt = F.mouth_z + .0145 + st.get("teeth", 0) + (st.get("corner", 0) * .5) * tx ** 2
        yb = self._front(np.zeros(1), np.array([F.mouth_z]))[0, 1] + .0135
        Y = yb + .016 * tx ** 2
        hh = .0085 * (1 - .35 * tx ** 6)
        a = np.arange(8) * 2 * np.pi / 8
        sq = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .6
        teeth = np.concatenate([np.stack([X[i] + 0 * a, Y[i] - .0035 * np.sin(a), zt[i] - hh[i] * .6 + hh[i] * sq], 1)
                                for i in range(13)])
        # lidah: gundukan yang ikut rahang
        uu, vv = np.meshgrid(np.linspace(0, 2 * np.pi, 16, endpoint=False), np.linspace(.12, np.pi - .12, 7))
        tz = F.mouth_z - .017 - st.get("ml", 0) * .60 + st.get("tongue", 0)
        yt = self._front(np.zeros(1), np.array([tz - .012]))[0, 1] + .009
        tongue = np.stack([.0225 * np.sin(vv) * np.cos(uu), max(yb, yt) + .014 + .014 * np.sin(vv) * np.sin(uu), tz + .0115 * np.cos(vv)], -1).reshape(-1, 3)
        return np.concatenate([cav, teeth, tongue])

    def _mouth_faces(self):
        nm, F, C = self.NM, [], []
        dark, deep, tooth, pink = (.42, .13, .12), (.20, .06, .06), (.98, .93, .84), (.80, .32, .30)
        for r in range(3):
            for j in range(nm):
                a, b, c, d = r * nm + j, r * nm + (j + 1) % nm, (r + 1) * nm + (j + 1) % nm, (r + 1) * nm + j
                F += [[a, b, c], [a, c, d]]
        for j in range(nm):
            F.append([3 * nm + j, 3 * nm + (j + 1) % nm, 4 * nm])
        C += [dark] * (2 * nm) + [deep] * (2 * nm + 1)
        o = len(C)
        for i in range(12):
            for j in range(8):
                a, b, c, d = o + i * 8 + j, o + i * 8 + (j + 1) % 8, o + (i + 1) * 8 + (j + 1) % 8, o + (i + 1) * 8 + j
                F += [[a, b, c], [a, c, d]]
        C += [tooth] * (13 * 8)
        o = len(C)
        for i in range(6):
            for j in range(16):
                a, b, c, d = o + i * 16 + j, o + i * 16 + (j + 1) % 16, o + (i + 1) * 16 + (j + 1) % 16, o + (i + 1) * 16 + j
                F += [[a, c, b], [a, d, c]]
        C += [pink] * (7 * 16)
        return np.array(F), np.array(C)

    # --- warna kulit
    def tint(self, P):
        F = self.F
        C = np.ones((len(P), 3))
        x, y, z = P.T
        fr = smooth(.0, -.10, y)
        base = np.array(clay.linear("skin_2")[:3])
        warm = np.minimum(np.array(clay.linear(F.blush_color)[:3]) / base, 1.25)
        warm = warm / warm.max()

        def mix(amount, col):
            nonlocal C
            C = C * (1 - amount[:, None]) + C * np.array(col) * amount[:, None]
        mix(F.blush * fr * np.exp(-(((np.abs(x) - .138) / .044) ** 2 + ((z - 1.180) / .034) ** 2)), warm)
        mix(.35 * F.blush * fr * np.exp(-((x / .024) ** 2 + ((z - F.nose_z) / .018) ** 2)), warm)
        # kelopak sedikit lebih gelap, dagu bawah juga
        d = np.hypot((np.abs(x) - EYE[0]) / .056, (z - EYE[2] - .006) / .052)
        mix(.30 * fr * (1 - smooth(.72, 1.25, d)), (.86, .72, .68))
        mix(.45 * (1 - smooth(1.045, 1.10, z)), (.72, .55, .48))
        return C


STATES = dict(
    blink_L=dict(blink_L=1), blink_R=dict(blink_R=1),
    smile=dict(corner=.0175, mw=.0135, cheek=.018, low=.38, b=.003, mz=-.002),
    sad=dict(corner=-.0150, mw=-.004, bin=.024, bout=-.012, bx=.004, lid_out=.34, lid_in=.02, low=.08, mz=-.003),
    angry=dict(bin=-.031, bmid=-.007, bout=.012, bx=-.013, lid_in=.50, lid_out=.06, low=.24,
               corner=-.0115, mw=-.001, cheek=.004, mz=.001),
    surprised=dict(b=.026, bmid=.004, lid=-.30, low=-.22, mw=-.013, mu=.011, ml=.017, round=.5, jaw=.010),
    brow_up=dict(b=.024, bmid=.003, lid=-.10),
    brow_down=dict(b=-.013, bin=-.012, bx=-.007, lid=.16),
    brow_sad=dict(bin=.027, bout=-.013, bx=.005, lid_out=.14),
    mouth_A=dict(mu=.010, ml=.036, mw=-.002, jaw=.017, round=.3),
    mouth_I=dict(mu=.0065, ml=.0085, mw=.0110, corner=.004, cheek=.004, tw=.004),
    mouth_U=dict(mw=-.0205, mu=.0060, ml=.0070, pucker=.0120, round=.3),
    mouth_E=dict(mu=.0080, ml=.0170, mw=.0050, corner=.002, jaw=.008),
    mouth_O=dict(mw=-.0145, mu=.0135, ml=.0230, pucker=.0060, jaw=.013, round=.5),
    mouth_M=dict(mw=-.002, press=.0040, mz=.0015, corner=-.0015, pucker=.0),
)


# ---------------------------------------------------------------- karakter

class Character:
    def __init__(self, name, scale=1.0, build="medium", skin="skin_2", detail=1.0):
        """detail: 1.0 untuk tokoh utama (di bawah 45 ribu segitiga), sekitar 0.5 untuk NPC."""
        clay.reset()
        DETAIL[0] = detail
        self.name, self.scale = name, scale
        self.b = Build.preset(build) if isinstance(build, str) else build
        self.skin = cmat("skin", skin, .62)
        self.rig = skeleton.build_skeleton(name)
        self.nodes, self.springs, self.F, self.face_mesh = {}, {}, Face(), None
        self.skull = skull_sdf(self.F)
        self.lift = 0.0

    # --- titik bantu
    def face_point(self, x, z, lift=0.0):
        return self.face_mesh._front(np.array([float(x)]), np.array([float(z)]), lift)[0]

    def scalp(self, az, el, lift=0.0):
        a, e = np.radians(az), np.radians(el)
        D = np.array([[np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]])
        t = np.array([.45])
        for _ in range(40):
            t -= np.clip(self.skull(SCALP_O + D * t[:, None]), -.08, .08) * .8
        return (SCALP_O + D * (t + lift)[:, None])[0]

    def torso_front(self, x, z, lift=0.0, back=False):
        f = loft(self.b.keys())
        P = np.array([[x, .4 if back else -.4, z]], float)
        for _ in range(60):
            P[:, 1] += (-1 if back else 1) * np.clip(f(P), -.05, .05) * .8
        P[:, 1] += lift if back else -lift
        return P[0]

    # --- isi
    def add(self, node, *pieces):
        for p in pieces:
            self.nodes.setdefault(node, []).extend(p if isinstance(p, (list, tuple)) else [p])

    def spring(self, name, parent, head, tail):
        """Tulang ayun tambahan. Panggil sebelum memakai namanya sebagai weight."""
        assert name.startswith("spring_")
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        eb = self.rig.data.edit_bones.new(name)
        eb.head, eb.tail = head, tail
        eb.parent = self.rig.data.edit_bones[parent]
        eb.align_roll(Vector((0, -1, 0)))
        bpy.ops.object.mode_set(mode="OBJECT")
        self.rig.pose.bones[name].rotation_mode = "QUATERNION"
        if name not in BI:
            BI[name] = len(BONES)
            BONES.append(name)

    def add_face(self, F=None):
        self.F = F = F or Face()
        self.skull = skull_sdf(F)
        fm = self.face_mesh = FaceMesh(F)
        rest = fm.shape({})
        T = fm.tris
        tip = len(rest["skin"]) - 1
        rest["skin"][tip] = [0, max(v[1] for v in rest["skin"][:tip]) + .001, HEAD_O[2]]
        rim = np.array([[b, a, tip] for a, b in fm.back_rim]) if fm.back_rim else np.zeros((0, 3), int)
        T = np.concatenate([T, rim])
        lips0 = 2 * len(fm.RHO) * fm.NT
        is_lip = np.zeros(len(rest["skin"]), bool)
        C = fm.tint(rest["skin"])
        base = np.array(clay.linear(self._skin_hex())[:3])
        lipc = np.minimum(np.array(clay.linear(F.lip)[:3]) / base, 1.6)
        for r, a in ((0, 1.0), (1, .95), (2, .22)):
            i = lips0 + r * fm.NM
            j = slice(i, i + fm.NM)
            C[j] = C[j] * (1 - a) + lipc * a * (.42 if r == 0 else 1)
            is_lip[j] = r < 2
        # pinggir dalam kelopak agak merah muda gelap
        for s in (0, len(fm.RHO)):
            C[s * fm.NT:(s + 1) * fm.NT] *= (.72, .50, .46)
        C = np.clip(C, 0, 1)
        brow_mat = cmat("hair_brow", F.brow_color, .7)
        mf, mc = fm._mouth_faces()
        mouth = cmat("mouth", "#FFFFFF", .45)
        parts = [(rest["skin"], T, self.skin, C), (rest["brows"], fm._brow_faces(), brow_mat, None),
                 (rest["lash"], fm._lash_faces(), brow_mat, None), (rest["mouth"], mf, mouth, mc)]
        keys = ["skin", "brows", "lash", "mouth"]
        self.nodes["face"] = [Piece(v, f, m, C=c, weight="head") for v, f, m, c in parts]
        self.morphs = {}
        for name, st in STATES.items():
            s = fm.shape(st)
            s["skin"][tip] = rest["skin"][tip]
            self.morphs[name] = np.concatenate([s[k] - rest[k] for k in keys])
        self.n_morph = len(self.morphs["smile"])
        if F.ear:
            V, Fc, N = mesh_sdf(ear_sdf(F), (.17, -.07, 1.13), (.30, .10, 1.32), .0055, 600)
            t = ao(ear_sdf(F), V, N, .7) * (1 - .25 * F.blush * np.array([0, .25, .3]))
            p = Piece(V, Fc, self.skin, N, t, "head")
            self.nodes["face"] += [p, p.mirrored()]
        self._eyes()

    def _skin_hex(self):
        ins = next(n for n in self.skin.node_tree.nodes if n.type == "MIX")
        c = next(s for s in ins.inputs if s.type == "RGBA").default_value
        return "#" + "".join(f"{round(255 * (v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)):02X}" for v in c[:3])

    def _eyes(self):
        F, n = self.F, 512
        # Tekstur mata dilukis dari depan: putih mata, iris berlapis, pupil.
        yy, xx = np.mgrid[0:n, 0:n]
        X, Z = ((xx + .5) / n - .5) * 2 * EYE_R, ((yy + .5) / n - .5) * 2 * EYE_R
        r = np.hypot(X, Z)
        lin = lambda h: np.array(clay.linear(h)[:3])
        iris = lin(F.iris_color)
        px = 2 * EYE_R / n * 1.5
        col = np.ones((n, n, 3)) * lin("#FBF4EA")
        col = col * (1 - .16 * smooth(.005, .045, Z)[..., None] * np.array([.8, 1.0, 1.0]))
        col = col * (1 - .10 * smooth(.034, .06, r)[..., None] * np.array([.6, 1, 1]))
        g = np.clip(.5 - Z / F.iris * .5, 0, 1)[..., None]
        ic = iris * (.50 + 1.05 * g ** 1.3)
        ang = np.arctan2(Z, X)
        ic = ic * (1 + .07 * np.cos(ang * 23 + 2 * np.sin(ang * 5))[..., None] * smooth(F.pupil, F.iris, r)[..., None])
        ic = ic * (1 - .62 * smooth(F.iris * .80, F.iris * .98, r)[..., None])
        a = (1 - smooth(F.iris - px, F.iris + px, r))[..., None]
        col = col * (1 - a) + ic * a
        a = (1 - smooth(F.pupil - px * 1.6, F.pupil + px * 1.6, r))[..., None]
        col = col * (1 - a) + lin("#1C1210") * a
        mat = cmat("eye", "#FFFFFF", .22, make_image("eye_tex", col))
        glint = cmat("eye_glint", "#FFFBF2", .3, glow=.9)
        pieces = []
        for sg, s in ((1, "L"), (-1, "R")):
            c = EYE * [sg, 1, 1]
            V, Fc, ns, nr = [c + [0, -EYE_R, 0]], [], 24, 7
            for i in range(1, nr + 1):
                e = np.radians(84) * i / nr
                for j in range(ns):
                    t = 2 * np.pi * j / ns
                    V.append(c + EYE_R * np.array([np.sin(e) * np.cos(t), -np.cos(e), np.sin(e) * np.sin(t)]))
            for j in range(ns):
                Fc.append([0, 1 + j, 1 + (j + 1) % ns])
            for i in range(nr - 1):
                for j in range(ns):
                    p, q = 1 + i * ns, 1 + (i + 1) * ns
                    k = (j + 1) % ns
                    Fc += [[p + j, q + j, q + k], [p + j, q + k, p + k]]
            V, Fc = np.array(V), np.array(Fc)
            uv = ((V - c)[:, [0, 2]] / (2 * EYE_R) + .5)[Fc]
            pieces.append(Piece(V, Fc, mat, (V - c) / EYE_R, weight=f"eye_{s}", uv=uv))
            # Kilau setengah ikut bola mata setengah diam, kayak pantulan jendela.
            for dx, dz, rr in ((.0115, .0135, .0085), (-.0105, -.0120, .0042)):
                m = 14
                G = [[dx, 0, dz]] + [[dx + rr * np.cos(t), 0, dz + rr * np.sin(t)] for t in np.arange(m) * 2 * np.pi / m]
                G = np.array(G)
                G[:, 1] = -np.sqrt((EYE_R + .0011) ** 2 - G[:, 0] ** 2 - G[:, 2] ** 2)
                W = np.zeros((m + 1, len(BONES)))
                W[:, BI[f"eye_{s}"]] = W[:, BI["head"]] = .5
                pieces.append(Piece(G + c, [[0, 1 + j, 1 + (j + 1) % m] for j in range(m)], glint, G / EYE_R, W=W))
        self.nodes["eyes"] = pieces

    def add_skin(self, arm_from=0.8, leg_from=None, foot=None, neck=True, chest_z=.86, voxel=.0036, hand_tris=1900):
        """Kulit yang kelihatan. arm_from: 0 pundak .. 1 pergelangan. leg_from: tinggi
        z tempat kulit kaki mulai (None = tidak ada). foot: None, "bare", "shod"."""
        b, P = self.b, []
        arm, hand = arm_sdf(b, 0, max(arm_from - .02, 0)), hand_sdf()
        f = lambda Q: smin(arm(Q), hand(Q), .022)
        # Tangan rapat, lengan lebih renggang: dua petak yang digabung dalam satu
        # permukaan bikin jahitan, jadi seluruhnya satu petak lalu disederhanakan.
        p0 = on_arm(max(arm_from - .02, 0))
        r = b.arm + .02
        tris = int(hand_tris + 1100 * (1 - arm_from))
        arm_p = sdf_piece(f, (p0[0] - r, -.10, .52), (.51, .08, p0[2] + r), self.skin, voxel, tris, "body", ao_strength=.55)
        P += [arm_p, arm_p.mirrored()]
        if neck:
            nk = clip(union([loft(b.keys()), both(arm_sdf(b, 0, -.1, .1))], .04), (0, 0, chest_z), (0, 0, -1), .02)
            nk = clip(nk, (0, 0, 1.10), (0, 0, 1), .02)
            t = getattr(self, "top", None)
            if t:
                # Kulit dada ditekan ke bawah kain kecuali di dalam bukaannya,
                # jadi garis leher selalu milik baju dan tidak bergerigi.
                raw = nk
                nk = lambda Q: smax(raw(Q), t.f0(Q) + .006 - .25 * smooth(.003, -.014, t.opening(Q)), .006)
            p = sdf_piece(nk, (-.26, -.17, chest_z - .02), (.26, .16, 1.12), self.skin, .009, 800)
            p.C = p.C * (1 - .35 * smooth(.99, 1.05, p.V[:, 2])[:, None] * np.array([.4, .6, .65]))
            P.append(p)
        if foot or leg_from:
            lift = self.lift
            fs = []
            top = leg_from or .12
            fs.append(leg_sdf(b, 0, min(top, .5), .075))
            ft = foot_sdf(lift) if foot else None
            g = (lambda Q: smin(fs[0](Q), ft(Q), .035)) if foot else fs[0]
            p = sdf_piece(g, (.0, -.19, lift - .01), (.20, .13, top + .10), self.skin, .0052,
                          1200 + int(max(top - .12, 0) * 2600), "body", ao_strength=.5)
            P += [p, p.mirrored()]
        self.add("body", P)

    # --- jadi object
    def _object(self, name, pieces):
        off, V, F, N, C, UV, W, mi, mats = 0, [], [], [], [], [], [], [], []
        for p in pieces:
            if p.mat not in mats:
                mats.append(p.mat)
            W0 = p.W if p.W is not None else skin_weights(p.V, self.b, p.weight)
            if W0.shape[1] < len(BONES):
                W0 = np.pad(W0, ((0, 0), (0, len(BONES) - W0.shape[1])))
            V.append(p.V), F.append(p.F + off), N.append(p.N), C.append(p.C), W.append(limit4(W0))
            UV.append(p.uv if p.uv is not None else np.zeros((len(p.F), 3, 2)))
            mi += [mats.index(p.mat)] * len(p.F)
            off += len(p.V)
        V, F, N, C, UV, W = map(np.concatenate, (V, F, N, C, UV, W))
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], F.tolist())
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        if any(p.uv is not None for p in pieces):
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.reshape(-1))
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        col.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1), np.ones((len(C), 1))], 1).reshape(-1))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if name == "face":
            # Muka pakai normal otomatis: normal kustom akan membeku waktu morph jalan.
            ob.shape_key_add(name="Basis", from_mix=False)
            for k, d in self.morphs.items():
                D = V.copy()
                D[:self.n_morph] += d
                sk = ob.shape_key_add(name=k, from_mix=False)
                sk.data.foreach_set("co", D.reshape(-1))
                sk.value = 0
        else:
            me.normals_split_custom_set_from_vertices(N.tolist())
        for i, bn in enumerate(BONES):
            idx = np.nonzero(W[:, i])[0]
            if len(idx):
                g = ob.vertex_groups.new(name=bn)
                for v in idx:
                    g.add([int(v)], float(W[v, i]), "REPLACE")
        ob.parent = self.rig
        ob.modifiers.new("rig", "ARMATURE").object = self.rig
        return ob

    def assemble(self):
        self.objects = {n: self._object(n, p) for n, p in self.nodes.items()}
        self.rig.scale = (self.scale,) * 3
        bpy.context.view_layer.update()
        for n, o in self.objects.items():
            print(f"  {n}: {len(o.data.polygons)} tris, {len(o.data.materials)} material")
        print(f"TOTAL {self.name}: {sum(len(o.data.polygons) for o in self.objects.values())} tris")

    def finish(self, rel):
        self.assemble()
        return export(rel, [self.rig, *self.objects.values()])


SCALP_O = np.array([0, 0, 1.30])


def export(rel, obs):
    """Seperti clay.export, tapi tanpa apply modifier: itu akan membuang morph."""
    p = clay.GLB / f"{rel}.glb"
    p.parent.mkdir(parents=True, exist_ok=True)
    clay._select(obs)
    bpy.ops.export_scene.gltf(filepath=str(p), use_selection=True, export_apply=False, export_yup=True,
                              export_animations=False, export_morph=True, export_morph_normal=True,
                              export_skins=True, export_influence_nb=4, export_image_format="AUTO")
    print(f"EXPORT {rel}.glb {p.stat().st_size / 1024:.0f} KB")
    return p


def make_image(name, rgb, alpha=None):
    """Array linear (h, w, 3), baris 0 = bawah, jadi gambar sRGB yang ditanam."""
    h, w, _ = rgb.shape
    im = bpy.data.images.new(name, w, h)
    s = np.clip(rgb, 0, 1)
    s = np.where(s <= .0031308, s * 12.92, 1.055 * s ** (1 / 2.4) - .055)
    im.pixels.foreach_set(np.concatenate([s, np.ones((h, w, 1))], 2).astype(np.float32).reshape(-1))
    im.pack()
    return im


# ---------------------------------------------------------------- alat pakaian

def cull(p, f, eps=.002):
    """Buang muka yang tertanam di dalam bentuk lain: tidak kelihatan, cuma boros."""
    inside = f(p.V) < -eps
    keep = ~inside[p.F].all(1)
    F = p.F[keep]
    used = np.unique(F)
    m = -np.ones(len(p.V), int)
    m[used] = np.arange(len(used))
    p.V, p.N, p.C, p.F = p.V[used], p.N[used], p.C[used], m[F]
    if p.uv is not None:
        p.uv = p.uv[keep]
    return p


def snap_to(f, pts, lift=0.0):
    """Tempelkan titik ke permukaan SDF f, naik `lift`."""
    return _snap(lambda P: f(P) - lift, np.array(pts, float), .05, 14)


def strap_piece(f, pts, w, mat, th=.006, lift=.002, weight="body", closed=False, n=None):
    """Tali pipih yang rebah di permukaan f: tali celemek, ikat pinggang, tali tas."""
    pts = np.array(pts, float)
    n = n or max(12, len(pts) * 4)
    n = max(8, int(n * (.8 if DETAIL[0] >= .75 else .5)))
    C = snap_to(f, spline(pts, n, closed), lift)
    for _ in range(3):
        if closed:
            C = (np.roll(C, 1, 0) + 2 * C + np.roll(C, -1, 0)) / 4
        else:
            C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
    T = np.roll(C, -1, 0) - np.roll(C, 1, 0) if closed else np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = gradient(f, C, .006)
    N -= (N * T).sum(1)[:, None] * T
    N /= np.linalg.norm(N, axis=1)[:, None]
    B = np.cross(T, N)
    w = np.broadcast_to(np.array(w, float), (n,)) if np.ndim(w) == 0 else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(w)), w)
    m = 8
    a = (np.arange(m) + .5) * 2 * np.pi / m
    ca, sa = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .55, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8
    V = (C[:, None] + ca[None, :, None] * w[:, None, None] * B[:, None] + sa[None, :, None] * th * N[:, None]).reshape(-1, 3)
    return Piece(V, _tube_faces(n, m, closed), mat, weight=weight)


def _tube_faces(n, m, closed):
    F = []
    for i in range(n if closed else n - 1):
        for j in range(m):
            a, b, c, d = i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j
            F += [[a, c, b], [a, d, c]]
    if not closed:
        for j in range(1, m - 1):
            F += [[0, j, j + 1], [(n - 1) * m, (n - 1) * m + j + 1, (n - 1) * m + j]]
    return np.array(F)


def band_piece(top, bottom, mat, th=.006, weight="body", closed=False, n=40, bulge=.0):
    """Lembar kain di antara dua garis, tepinya bulat: kerah, ban pinggang, kerah jas."""
    A, B_ = spline(top, n, closed), spline(bottom, n, closed)
    T = np.roll(A + B_, -1, 0) - np.roll(A + B_, 1, 0) if closed else np.gradient(A + B_, axis=0)
    D = B_ - A
    N = np.cross(D, T)
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    prof = [(0, -.6), (0, .6), (.12, 1), (.5, 1), (.88, 1), (1, .6), (1, -.6), (.88, -1), (.5, -1), (.12, -1)]
    V = np.stack([A + D * u + N * (v * th + bulge * math.sin(math.pi * u)) for u, v in prof], 1).reshape(-1, 3)
    F = _tube_faces(n, len(prof), closed)
    p = Piece(V, F, mat, weight=weight)
    vol = (np.cross(V[F[:, 0]], V[F[:, 1]]) * V[F[:, 2]]).sum()
    if vol < 0:
        p = Piece(V, F[:, ::-1], mat, weight=weight)
    return p


def rim(f, y0, rx, ry, n=40, top=1.12):
    """Garis pertemuan lubang leher (silinder elips tegak) dengan permukaan baju."""
    a = np.arange(n) * 2 * np.pi / n
    P = np.stack([rx * np.sin(a), y0 - ry * np.cos(a), np.full(n, top)], 1)
    for _ in range(60):
        P[:, 2] -= np.clip(f(P), -.03, .03) * .7
    return P


def _neck_hole(y0, rx, ry, floor=.885):
    def g(P):
        d = (np.sqrt((P[:, 0] / rx) ** 2 + ((P[:, 1] - y0) / ry) ** 2) - 1) * min(rx, ry)
        return smax(d, floor - P[:, 2], .01)
    return g


def creases(P):
    """Lipatan kain pendek dan miring, bukan cincin mendatar yang berulang."""
    x, y, z = P.T
    a = np.sin(34 * z + 21 * x + 9 * y + 1.2 * np.sin(17 * x + 2)) * smooth(-.2, .9, np.sin(11 * x - 13 * z + 6 * y + 1.0))
    b = np.sin(37 * z - 23 * x + 11 * y + .8 + 1.1 * np.sin(15 * x)) * smooth(-.2, .9, np.sin(-12 * x - 11 * z - 7 * y + 2.6))
    return .75 * (a + b) - .3


class Top:
    """Atasan dasar. f = bentuk luar padat dengan rongga cuma di dekat bukaan.

    Dalamnya sengaja padat: kulit di balik kain tidak perlu ada, jadi tidak ada
    yang bisa menembus waktu badan menekuk.
    """

    def __init__(self, c, ease=.016, hem=.50, sleeve=.42, sleeve_ease=.014, flare=.006, th=.011, neck=None,
                 keys=None, folds=None, drape=.0022, hem_cavity=.05, blend=.05, hem_curve=0.0):
        b = self.b = c.b
        self.c, self.hem, self.sleeve = c, hem, sleeve
        ks = keys or b.keys(ease)
        torso = loft(ks, 2.25, folds)
        inner = loft([(z, w - th, d - th, y) for z, w, d, y in ks], 2.25, folds)
        self.torso = torso
        self.torso_only = lambda P: smin(torso(P), both(path([(.06, 0, .945), (.13, 0, .925)], [b.arm * .8 + ease] * 2))(P), .05)
        y0, rx, ry = neck or (-.004, b.neck + .022, b.neck + .022)
        # Lubang leher tidak boleh lebih dalam dari badannya: badan kurus akan
        # kehilangan punggung baju, dan garis lehernya jatuh sampai ke lantai.
        bk, fr = min(y0 + ry, b.chest_d * .88 + ease - .026), min(ry - y0, b.chest_d * .92 + ease - .019)
        nk = self.neck = ((bk - fr) / 2, min(rx, b.chest_w * .80), (bk + fr) / 2)

        def body(P):
            d = torso(P)
            if drape:
                # Kerut lembut di pinggang dan bawah ketiak supaya kainnya tidak kaku.
                d = d + drape * creases(P) * smooth(.92, .80, P[:, 2])
            return d
        hole = _neck_hole(*nk)
        self.opening = _neck_hole(*nk, .6)
        parts_cut = []
        if sleeve:
            arm = arm_sdf(b, sleeve_ease, -.1, sleeve + .05, flare)
            arm_in = arm_sdf(b, sleeve_ease - th, max(sleeve - .14, .05), sleeve + .15, flare)
            end = on_arm(sleeve)
            wav = 1.0 if sleeve > .7 else .45

            def sl(P):
                d = arm(P)
                if drape:
                    t = (P - S_) @ ARM / ARM_L
                    env = bump(t, .56, .12) * .8 + bump(t, sleeve - .06, .08) * .8 + bump(t, .20, .08) * .4
                    side = np.arctan2(P[:, 1], (P - S_) @ np.array([ARM[2], 0, -ARM[0]]))
                    d = d + drape * wav * env * np.sin(t * 40 + 2.6 * np.sin(side + .6)) * (.35 + .65 * np.sin(side * .5 + 1.9) ** 2)
                return smax(d, (P - end) @ ARM, .009)
            self.sl = sl
            f0 = lambda P: smin(body(P), both(sl)(P), blend)
            parts_cut.append(both(clip(arm_in, on_arm(sleeve - .11), -ARM, .01)))
        else:
            f0 = body
        self.f0 = f0
        hz = lambda P: hem + hem_curve * np.cos(2 * np.arctan2(P[:, 0], -P[:, 1]))
        g = lambda P: smax(f0(P), hz(P) - P[:, 2], .010)
        cav = lambda P: smax(inner(P), P[:, 2] - hem - hem_cavity, .012)

        def f(P):
            d = smax(g(P), -cav(P), .007)
            for q in parts_cut:
                d = smax(d, -q(P), .006)
            return smax(d, -hole(P), .009)
        self.f, self.th, self.low = f, th, hem
        self.wide = max(k[1] for k in ks if k[0] >= hem - .06) + .03
        self.deep = max(k[2] + abs(k[3]) for k in ks if k[0] >= hem - .06) + .03

    def piece(self, mat, voxel=.0062, target=6000, weight="body", paint=None, f=None):
        end = on_arm(self.sleeve)[0] + .10 if self.sleeve else .25
        lo_z = min(self.hem, on_arm(self.sleeve)[2] if self.sleeve else 1) - .05
        p = sdf_piece(f or self.f, (-max(end, self.wide), -self.deep, lo_z), (max(end, self.wide), self.deep, 1.08),
                      mat, voxel, target, weight)
        return painted(p, paint)

    def collar_ring(self, mat, r=.0085, lift=-.003):
        P = rim(self.f0, *self.neck)
        P[:, 2] += lift
        return tube_piece(P[::2], r, mat, closed=True, seg=10)

    def cuff(self, mat, w=.026, grow=.002, r_out=None):
        """Manset rib di ujung lengan."""
        b, t = self.b, self.sleeve
        end = on_arm(t)
        d = (on_arm(t) - on_arm(t - .05))
        d /= np.linalg.norm(d)
        rad = r_out or b.forearm * .82 + .012
        g = path([end - d * .012, end + d * w], [rad + grow, rad])
        inn = path([end - d * .02, end + d * (w + .05)], [rad - .008, rad - .009])

        def f(P):
            a = np.arctan2(P[:, 1] - end[1], (P - end) @ np.array([d[2], 0, -d[0]]))
            k = smax(g(P) + .0008 * np.cos(a * 26), (P - end - d * w) @ d, .007)
            return smax(smax(k, -(P - end + d * .012) @ d, .007), -inn(P), .005)
        lo, hi = end - .08, end + .08
        p = sdf_piece(f, lo, hi, mat, .0048, 520)
        return [p, p.mirrored()]

    def hem_band(self, mat, h=.040, tight=.004, target=1000):
        """Ban rib di bawah hoodie atau jaket."""
        z0 = self.hem
        self.low = z0 - h
        b = loft([(z, w - tight, d - tight, y) for z, w, d, y in self.b.keys(self._ease())], 2.25)
        inn = loft([(z, w - tight - .009, d - tight - .009, y) for z, w, d, y in self.b.keys(self._ease())], 2.25)

        def f(P):
            a = np.arctan2(P[:, 0], -P[:, 1])
            d = b(P) + .0006 * np.cos(a * 64)
            d = smax(smax(d, z0 - h - P[:, 2], .010), P[:, 2] - z0 - .014, .008)
            return smax(d, -smax(inn(P), P[:, 2] - z0 + .004, .008), .006)
        return sdf_piece(f, (-self.wide, -self.deep, z0 - h - .02), (self.wide, self.deep, z0 + .04), mat, .0062, target)

    def _ease(self):
        return self.wide - .03 - max(k[1] for k in self.b.keys() if k[0] >= self.hem - .06)


def button(p, mat, r=.0065, weight="body"):
    return ball_piece(np.array(p) + [0, -.001, 0], (r * 2, r * 1.1, r * 2), mat, weight, 1)


# ---------------------------------------------------------------- pakaian jadi

def tee(c, color="cream", ease=.016, hem=.49, sleeve=.42, trim=None, paint=None, loose=0.0, target=5000, tag=None):
    """Kaus. loose melebarkan badan dan lengan (meter)."""
    t = Top(c, ease + loose, hem, sleeve, .013 + loose * .7, .008 + loose * .5)
    c.top = t
    return [t.piece(cloth(color, tag), target=target, paint=paint), t.collar_ring(cloth(trim or color))]


def singlet(c, color="white", hem=.49, trim=None, target=4500, paint=None):
    """Kaus singlet: tanpa lengan, leher lebar. Butuh add_skin(arm_from=0)."""
    b = c.b
    t = Top(c, .010, hem, .15, .010, 0, neck=(-.004, b.neck + .026, b.neck + .032), drape=.002)
    hole = both(path([on_arm(.02) + [.10, 0, .02], on_arm(.02) + [.018, 0, .0], on_arm(.10) + [-.004, 0, -.01]], [b.arm + .020, b.arm + .014, b.arm + .008]))
    f1 = t.f
    f = lambda P: smax(f1(P), -hole(P), .008)
    t.f, neck_open = f, t.opening
    t.opening = lambda P: np.minimum(neck_open(P), hole(P))
    c.top = t
    return [t.piece(cloth(color), target=target, paint=paint), t.collar_ring(cloth(trim or color), .006)]


def hoodie(c, color="moss", trim=None, ease=.036, hem=.50, sleeve=.93, strings="cream", pocket=True, target=6400):
    """Hoodie kebesaran: tudung rebah di punggung, saku kanguru, manset dan ban rib."""
    b = c.b
    trim = trim or color
    m, mt = cloth(color), cloth(trim)
    t = Top(c, ease, hem, sleeve, .021, .006, neck=(-.012, b.neck + .026, b.neck + .030), drape=.0036, th=.010, blend=.065)
    f0 = t.f
    if pocket:
        def f(P):
            x, z = np.abs(P[:, 0]), P[:, 2]
            slope = x - .098 + np.clip(z - .600, 0, .1) * .55
            d2 = smax(smax(slope, z - .672, .012), .528 - z, .012)
            lift = .0085 * (1 - smooth(-.0045, .0045, d2)) * (P[:, 1] < 0)
            return f0(P) - lift
        t.f = f
    c.top = t
    out = [t.piece(m, .0056, target)]
    out += t.cuff(mt, .030, .003)
    out.append(t.hem_band(mt))
    # Tudung: gulungan tebal melingkari leher, menggantung jadi kantong di belakang.
    q = lambda s: [(s * .020, -.122, .944), (s * .078, -.102, .978), (s * .118, -.036, 1.010), (s * .114, .048, 1.020),
                   (s * .072, .114, 1.006), (0, .138, .994)]
    roll = both(path(spline(q(1), 14), np.interp(np.linspace(0, 1, 14), [0, .25, .6, 1], [.021, .029, .037, .043])))
    bag = ell((0, .132, .915), (.114, .054, .102), np.array(Quaternion((1, 0, 0), math.radians(8)).to_matrix()))
    mouth = ell((0, .072, 1.040), (.086, .064, .064))
    throat = _neck_hole(-.012, b.neck + .022, b.neck + .026, .90)

    def hood(P):
        d = smin(roll(P), bag(P), .05)
        fold = .0035 * np.sin(np.hypot(P[:, 0] * .8, P[:, 2] - 1.02) * 105) * smooth(.06, .12, P[:, 1])
        return smax(smax(d + fold, -mouth(P), .025), -throat(P), .015)
    h = sdf_piece(hood, (-.18, -.17, .77), (.18, .23, 1.08), m, .0062, 2600, ao_f=lambda P: np.minimum(hood(P), t.f(P)))
    out.append(cull(h, t.f, .004))
    if strings:
        ms = cloth(strings)
        for s in (1, -1):
            p = snap_to(t.f, [(s * .034, -.14, .925), (s * .038, -.15, .885), (s * .036, -.16, .840), (s * .040, -.16, .800)], .004)
            out.append(tube_piece(p, .0042, ms, seg=6))
            out.append(ball_piece(p[-1], (.012, .012, .019), ms, "chest", 1))
    return out


def _collar(t, mat, spread=.030, height=.030, w=.044, lift=.006, tip=.020):
    """Kerah kemeja: berdiri di leher lalu rebah keluar, ujungnya lancip bulat."""
    R = rim(t.f0, *t.neck, n=48)
    out = []
    for s in (1, -1):
        idx = [0, 3, 7, 11, 15, 19, 24]
        top = R[idx].copy()
        top[:, 0] = np.abs(top[:, 0])
        top[:, 2] += [.002, .006, .012, .018, .022, .025, .026]
        ctr = np.array([0, t.neck[0], 0])
        dirs = top - ctr
        dirs[:, 2] = 0
        dirs /= np.linalg.norm(dirs, axis=1)[:, None]
        # Tepi bawah dihitung dari garis leher asli, bukan dari kerah yang sudah
        # berdiri, supaya kerah belakang benar-benar menutup sambungannya.
        bot = np.stack([top[:, 0], top[:, 1], R[idx][:, 2] - .022], 1) + dirs * w * .8
        bot[0] += [spread * .55, -.002, 0]
        bot[1] += [spread * .3, -tip, 0]
        bot = snap_to(t.f0, bot, lift)
        top[0, 0] = .004
        p = band_piece(top * [s, 1, 1], bot * [s, 1, 1], mat, .0042, n=26, bulge=.006)
        out.append(p)
    return out


def shirt(c, color="teal", sleeve=.45, ease=.018, hem=.475, collar=None, buttons="cream", paint=None, open_=0.0,
          placket=True, target=5500, tag=None):
    """Kemeja: kerah, belahan kancing. open_ > 0 membuka kerah lebih rendah."""
    b = c.b
    t = Top(c, ease, hem, sleeve, .017, .010, neck=(-.010 - open_ * .5, b.neck + .018, b.neck + .022 + open_), drape=.0026, hem_curve=.012)
    c.top = t
    m = cloth(color, tag)
    out = [t.piece(m, target=target, paint=paint)]
    mc = cloth(collar) if collar else out[0].mat
    cp = _collar(t, mc)
    if mc is out[0].mat and paint:
        cp = [recolor(p, paint, mc) for p in cp]
    out += cp
    if placket:
        zs = np.linspace(rim(t.f0, *t.neck)[0, 2] - .012, hem + .022, 7)
        line = [t.front(0, z) for z in zs]
        s = strap_piece(t.f0, line, .013, mc, .0032, .0005, n=24)
        out.append(recolor(s, paint, mc) if mc is out[0].mat and paint else s)
        mb = cloth(buttons)
        P = snap_to(t.f0, [t.front(0, z) for z in np.linspace(zs[0] - .014, hem + .055, 5)], .005)
        out += [button(p, mb, .0055) for p in P]
    return out


def _front(self, x, z, back=False):
    P = np.array([[x, .30 if back else -.30, z]], float)
    for _ in range(60):
        P[:, 1] += (-1 if back else 1) * np.clip(self.f0(P), -.03, .03) * .8
    return P[0]


Top.front = _front


def jacket(c, color="orange", inner="cream", sleeve=.93, ease=.026, hem=.49, gap=.030, trim=None, zipper="metal",
           collar="stand", rib=True, paint=None, target=7000, panels=None):
    """Jaket terbuka di depan dengan kaus di dalamnya. gap = setengah lebar bukaan
    di dada; gap=0 berarti diritsleting penuh. collar: stand, lapel (blazer), none.
    panels = [(warna, f2d(x,z))] untuk blok warna di dada."""
    b = c.b
    t = Top(c, ease, hem, sleeve, .020, .006, neck=(-.012, b.neck + .020, b.neck + .026), drape=.0032, th=.010, blend=.06)
    c.top = t
    m, mt = cloth(color), cloth(trim or color)
    outer = t.f
    base = t.f0
    out = []
    if gap:
        def slot(P):
            x, z = np.abs(P[:, 0]), P[:, 2]
            w = gap * (np.interp(z, [.46, .60, .80, .96], [1.25, .75, 1.0, 1.75]) if collar == "lapel"
                       else np.interp(z, [.46, .7, .96], [1.15, .95, 1.25]))
            return np.maximum(x - w, P[:, 1] + .01)
        f = lambda P: smax(outer(P), -smax(slot(P), -(base(P) + .018), .004), .008)
        t.f = f
        inner_f = lambda P: smax(smax(base(P) + .013, np.abs(P[:, 0]) - gap * 1.9 - .012, .01), P[:, 1] + .02, .01)
        hole = _neck_hole(-.012, b.neck + .014, b.neck + .018)
        g = lambda P: smax(smax(inner_f(P), hem - .012 - P[:, 2], .01), -hole(P), .008)
        out.append(sdf_piece(g, (-.12, -t.deep, hem - .04), (.12, .0, 1.06), cloth(inner), .0062, 1500))
        out.append(tube_piece(rim(lambda P: base(P) + .015, -.010, b.neck + .010, b.neck + .014)[::2], .0055, cloth(inner), closed=True))
    out.insert(0, t.piece(m, .0058, target, paint=paint))
    if rib:
        out += t.cuff(mt, .024, .003)
    if zipper:
        zs = np.linspace(.935, hem + .012, 8)
        for s in ((1, -1) if gap else (0,)):
            xs = [s * gap * float(np.interp(z, [.46, .7, .96], [1.15, .95, 1.25])) + s * .004 for z in zs]
            out.append(strap_piece(base, [t.front(x, z) for x, z in zip(xs, zs)], .0055, cmat("metal_zip", clay.PALETTE["metal"], .45), .003, .0005, n=24))
    R = rim(base, *t.neck, n=48)
    if collar == "stand":
        k = [3, 7, 11, 15, 19, 24, 29, 33, 37, 41, 45] if gap else [1, 5, 9, 14, 19, 24, 29, 34, 39, 43, 47]
        lo = R[k] + [0, 0, -.010]
        hi = R[k] * [1.02, 1.0, 1] + [0, .002, .034]
        out.append(band_piece(hi, lo, mt, .007, n=44, bulge=.004))
    if collar == "lapel":
        for s in (1, -1):
            q = np.array([(0, .085, 1.006), (.050, .068, 1.006), (.088, .012, .994), (.078, -.055, .966), (.055, -.105, .905), (.026, -.14, .800), (.020, -.15, .705)])
            o = np.array([(0, .125, .972), (.075, .100, .965), (.128, .012, .950), (.128, -.070, .925), (.112, -.115, .880), (.070, -.14, .800), (.026, -.15, .690)])
            A = snap_to(base, q[2:], .007)
            A = np.concatenate([q[:2], A])
            Bt = snap_to(base, o, .008)
            out.append(band_piece(A * [s, 1, 1], Bt * [s, 1, 1], mt, .0045, n=34, bulge=.004))
    for col, f2 in panels or []:
        g = lambda P, f2=f2: smax(smax(base(P) - .0068, f2(np.abs(P[:, 0]), P[:, 2], P[:, 1]), .006), -(base(P) + .010), .004)
        if gap:
            g0 = g
            g = lambda P: smax(g0(P), -(slot(P) - .012), .004)
        p = sdf_piece(g, (-t.wide - .05, -t.deep, hem), (t.wide + .05, t.deep, 1.02), cloth(col), .0052, 2800)
        out.append(cull(p, outer, .004))
    if rib:
        out.append(t.hem_band(mt, .030))
    return out


def blazer(c, color="plum", inner="white", **kw):
    """Blazer berkerah jas, kancing satu, tanpa rib."""
    kw = dict(collar="lapel", rib=False, zipper=None, gap=.036, hem=.455, ease=.022) | kw
    out = jacket(c, color, inner, **kw)
    t = c.top
    P = snap_to(t.f0, [t.front(.052, .655), t.front(.052, .60)], .003)
    return out + [button(p, cloth("ink"), .0075) for p in P]


def skirt_depth(d0, y0, flare, t):
    """Mekarnya rok ke depan saja, belakangnya merapat ke paha. Kalau belakang ikut
    mekar, kain itu jatuh di bawah dudukan kursi waktu paha terangkat 90 derajat."""
    front = d0 - y0 - .040 * smooth(0, .35, np.array(t)) + flare * .85 * t ** 1.6
    back = d0 + y0 - .034 * smooth(0, .35, np.array(t)) + flare * .30 * t ** 1.5
    return float((front + back) / 2), float((back - front) / 2)


def dress(c, color="red", hem=.20, sleeve=.36, ease=.020, flare=.085, waist=.012, trim=None, paint=None, pleat=.022,
          n_pleat=9, neck=None, collar=True, target=6600, tag=None):
    """Daster (sleeve .36, hem .20) atau gamis (sleeve .95, hem .06, flare .10)."""
    b = c.b
    ks = [(z, w + waist * smooth(.90, .72, np.array(z)), d + waist * smooth(.90, .72, np.array(z)), y) for z, w, d, y in b.keys(ease) if z >= .53]
    w0, d0, y0 = ks[0][1], ks[0][2], ks[0][3]
    for z in (.44, .36, .28, hem, hem - .06):
        if z <= .45 and (z in (hem, hem - .06) or z > hem + .03):
            t = (.53 - z) / (.53 - hem)
            ks.append((z, w0 + flare * t ** .9, *skirt_depth(d0, y0, flare, t)))

    def folds(P, ph):
        a = pleat * smooth(.62, max(hem, .15), P[:, 2])
        return a * np.cos(n_pleat * ph + .7 * np.sin(2 * ph) + .8) + a * .35 * np.cos((2 * n_pleat - 3) * ph)
    t = Top(c, ease, hem, sleeve, .016, .016 if sleeve < .6 else .008, keys=sorted(ks), folds=folds, neck=neck or (-.008, b.neck + .022, b.neck + .028),
            hem_cavity=.050, drape=.0022, th=.015)
    c.top = t
    out = [t.piece(cloth(color, tag), .0066, target, weight="skirt", paint=paint)]
    if collar:
        out.append(t.collar_ring(cloth(trim or color), .008))
    return out


def tuck(c, f):
    """Selipkan bawahan ke dalam rongga atasan terakhir (c.top), di atas tepi
    bawahnya saja. Ini yang mencegah pinggang celana menyembul keluar baju."""
    t = getattr(c, "top", None)
    if t is None:
        return f

    def g(P):
        z = P[:, 2]
        gap = t.th + .0065 - .09 * smooth(t.low + .016, t.low - .040, z)
        return smax(f(P), t.torso(P) + gap, .008)
    return g


def skirt(c, color="plum", waist=.63, hem=.22, ease=.014, flare=.060, pleat=.020, n_pleat=9, paint=None, target=4500, tag=None):
    """Rok dari pinggang."""
    b = c.b
    ks = [k for k in b.keys(ease) if k[0] >= .53]
    _, w0, d0, y0 = ks[0]
    for z in (.44, .36, .28, hem, hem - .06):
        if z in (hem, hem - .06) or z > hem + .03:
            t = (.53 - z) / (.53 - hem)
            ks.append((z, w0 + flare * t, *skirt_depth(d0, y0, flare, t)))
    fold = lambda P, ph: pleat * smooth(.62, hem, P[:, 2]) * np.cos(n_pleat * ph + .7 * np.sin(2 * ph))
    o, i = loft(ks, 2.25, fold), loft([(z, w - .015, d - .015, y) for z, w, d, y in ks], 2.25, fold)

    def f(P):
        z = P[:, 2]
        d = smax(smax(o(P), hem - z, .010), z - waist, .012)
        return smax(d, -smax(i(P), z - hem - .05, .01), .007)
    R = max(k[1] for k in ks) + .03
    c.bottom_f = o
    return [painted(sdf_piece(tuck(c, f), (-R, -R, hem - .02), (R, R, waist + .02), cloth(color, tag), .0066, target, "skirt"), paint)]


def sarong(c, color="blue", waist=.66, hem=.11, paint=None, target=4500, tag=None, over=True):
    """Sarung: hampir lurus, ada lipatan besar di depan dan gulungan di pinggang."""
    b = c.b
    # over: sarung dililit di luar kaus. over=False: kausnya yang menutupi sarung.
    e = max(k[1] for k in b.keys()) if over and getattr(c, "top", None) else 0
    e = c.top._ease() + .010 if e else .014
    ks = [k for k in b.keys(e) if k[0] >= .53]
    _, w0, d0, y0 = ks[0]
    ks += [(z, w0 + .010, d0 + .012, y0) for z in (.40, .25, hem - .06)]
    o, i = loft(ks, 2.4), loft([(z, w - .014, d - .014, y) for z, w, d, y in ks], 2.4)

    def outer(P):
        # Satu lipatan tumpang di depan, itu yang bikin kebaca sarung, bukan rok.
        x, z, fr = P[:, 0], P[:, 2], P[:, 1] < .0
        step = .013 * smooth(.030, .044, x + .10 * (z - .4)) * (1 - smooth(.075, .16, x)) * fr
        return o(P) - step + .0022 * np.sin(z * 60 + x * 18) * smooth(.5, .62, z)

    def f(P):
        z = P[:, 2]
        d = smax(smax(outer(P), hem - z, .010), z - waist, .012)
        return smax(d, -smax(i(P), z - hem - .05, .01), .007)
    R = .26
    p = sdf_piece(f if over else tuck(c, f), (-R, -R, hem - .02), (R, R, waist + .02), cloth(color, tag), .0064, target, "skirt")
    a = np.arange(24) * 2 * np.pi / 24
    ring = snap_to(o, np.stack([np.sin(a) * .2, -np.cos(a) * .16, np.full(24, waist - .006)], 1), .002)
    r = tube_piece(ring[::2], .014, p.mat, closed=True, seg=10)
    c.bottom_f = o
    if paint:
        p = painted(p, paint)
        r = recolor(r, paint, p.mat)
    return [p, r]


def trousers(c, color="cream", waist=.60, hem=.055, ease=.012, flare=.007, stack=.0032, target=3800, paint=None,
             pocket_line=True, voxel=.0062, tag=None):
    """Celana panjang. Selangkangan tinggi dan pipa lurus, supaya tidak kayak popok."""
    b = c.b
    ks = b.keys(ease)
    pel = loft(ks, 2.25)
    hem0 = max(hem, .075)
    leg = leg_sdf(b, ease, .50, .03, flare)
    inn = leg_sdf(b, ease - .008, max(hem + .055, .1), .03, flare)

    def f(P):
        z = P[:, 2]
        q = P.copy()
        q[:, 0] = np.abs(q[:, 0])
        d1 = leg(q)
        r = P.copy()
        r[:, 0] = -q[:, 0]
        d = smin(d1, leg(r), .022)
        d = smin(d, smax(pel(P), .465 - z, .045), .035)
        ph = np.arctan2(q[:, 0] - .096, -q[:, 1])
        wr = stack * (bump(z, hem + .055, .045) + .45 * bump(z, .285, .06) + .30 * bump(z, .455, .03))
        d = d + wr * np.sin(z * 105 + 2.2 * np.sin(ph + .5)) * (.4 + .6 * np.sin(ph * .5 + 1.2) ** 2)
        d = smax(smax(d, hem - z, .008), z - waist, .012)
        d = smax(d, -smax(inn(q), z - hem - .055, .01), .006)
        if pocket_line:
            ln = q[:, 0] - (b.hip_w * .62 + ease) - (.56 - z) * .55
            d = d + .003 * bump(ln, 0, .0045) * smooth(.485, .50, z) * (P[:, 1] < 0)
        return d
    R = max(b.hip_w, .10 + b.thigh) + ease + .03
    c.bottom_f = lambda P: smin(both(leg)(P), pel(P), .05)
    return [painted(sdf_piece(tuck(c, f), (-R, -R + .02, hem - .02), (R, R, waist + .02), cloth(color, tag), voxel, target, "legs"), paint)]


def shorts(c, color="cream", waist=.60, hem=.27, ease=.018, flare=.012, target=2800, **kw):
    """Celana pendek. Pasang add_skin(leg_from=hem + .06)."""
    return trousers(c, color, waist, hem, ease, flare, stack=.0015, target=target, **kw)


def apron(c, color="mustard", top=.885, hem=.315, bib=.080, half=.150, trim=None, pocket=True, target=2600):
    """Celemek di atas baju terakhir. Panggil setelah tee/dress; ikut bentuk bajunya."""
    base = c.top.torso
    ph_r = .165

    def region(P):
        x = np.abs(np.arctan2(P[:, 0], -P[:, 1] + .02)) * ph_r
        z = P[:, 2]
        a = smax(x - bib - .10 * np.clip(.80 - z, 0, .15), z - top, .035)
        w = half * (1 - .10 * smooth(.45, hem, z))
        lo = smax(smax(x - w, z - .665, .05), hem - z, .070)
        return smin(a if False else smax(a, .55 - z, .02), lo, .045)

    def f(P):
        return smax(base(P) - .0085, region(P), .0055)
    m, mt = cloth(color), cloth(trim or color)
    R = c.top.wide + .03
    p = sdf_piece(f, (-R, -c.top.deep - .04, hem - .02), (R, .06, top + .02), m, .0056, target * 2, "skirt")
    out = [cull(p, base, .001)]
    if pocket:
        def pk(P):
            z, x = P[:, 2], P[:, 0]
            d2 = smax(np.abs(x) - .072, np.abs(z - .490) - .040, .026)
            return smax(smax(base(P) - .0135, d2, .005), P[:, 1], .01)
        q = sdf_piece(pk, (-.10, -c.top.deep - .04, .43), (.10, -.05, .55), m, .0048, 700, "skirt")
        q = cull(q, lambda P: base(P) - .0085, .003)
        out += [q, strap_piece(lambda P: base(P) - .0135, [c.top.front(x, .521) for x in (-.066, -.03, 0, .03, .066)], .0052, mt, .0028, .0, "skirt", n=16)]
    f0 = c.top.f0
    # Tali leher naik dari sudut dada, lewat pundak, ketemu di tengkuk.
    ptsL = [(bib - .012, -.20, top - .016), (bib - .004, -.13, .925), (bib + .004, -.05, .965), (bib, .03, .975), (bib * .72, .09, .955), (.0, .12, .940)]
    path_ = ptsL + [(-x, y, z) for x, y, z in ptsL[-2::-1]]
    out.append(strap_piece(f0, path_, .0100, mt, .0040, .0035, n=60))
    # Tali pinggang ke belakang, plus simpul pita.
    zb = .640
    a = np.radians(np.linspace(50, 310, 22))
    ring = np.stack([np.sin(a) * .25, -np.cos(a) * .22, np.full(22, zb)], 1)
    out.append(strap_piece(base, ring, .0105, mt, .0045, .0035, "skirt", n=64))
    k = snap_to(base, [(0, .22, zb)], .012)[0]
    knot = [ball_piece(k, (.026, .020, .026), mt, "spine")]
    for s in (1, -1):
        knot.append(tube_piece([k, k + [s * .030, .010, .020], k + [s * .058, .006, .012], k + [s * .054, .004, -.012], k + [s * .026, .006, -.010], k],
                               [.006, .008, .009, .009, .007, .005], mt, "spine", 8))
        tail = snap_to(base, [k + [s * .008, 0, -.012], k + [s * .022, 0, -.060], k + [s * .030, 0, -.115]], .006)
        knot.append(strap_piece(base, tail, .009, mt, .0035, .006, "skirt", n=14))
    return out + knot


# ---------------------------------------------------------------- alas kaki

def _sole(grow=0.0):
    L = [(.097, .034, .036), (.0985, -.03, .035), (.102, -.095, .0475), (.101, -.128, .0430)]

    def f(P):
        Q = P.copy()
        Q[:, 2] = 0
        return path([(x, y, 0) for x, y, _ in L], [r + grow for *_, r in L])(Q)
    return f


def sandals(c, color="wood", sole="ink", style="slide", h=.022):
    """Sandal. style: slide (satu ban lebar), strap (dua ban), thong (jepit).
    Set c.lift = h dulu kalau dipanggil sebelum add_skin; fungsi ini juga mengesetnya."""
    c.lift = h
    m, ms = cloth(color), cloth(sole)
    out2 = _sole(.004)
    ft = foot_sdf(h)
    s = sdf_piece(lambda P: smax(out2(P), np.abs(P[:, 2] - h / 2) - h / 2, .008), (.03, -.20, -.01), (.17, .10, h + .02), ms, .005, 420)
    out = [s]
    foot = lambda P: smax(ft(P) - .0065, .004 - P[:, 2], .004)
    if style == "thong":
        for s1 in (1, -1):
            pts = [(.093, -.125, h + .020), (.097 + s1 * .022, -.080, h + .05), (.099 + s1 * .044, -.030, h + .012)]
            q = snap_to(ft, pts, .004)
            q[-1][2] = h + .001
            out.append(tube_piece(q, [.0060, .0075, .0062], m, seg=8))
    else:
        bands = [(-.080, .032)] if style == "slide" else [(-.098, .017), (-.038, .016)]
        for y0, hw in bands:
            g = lambda P, y0=y0, hw=hw: smax(foot(P), np.abs(P[:, 1] - y0 + .35 * (P[:, 2] - h - .03)) - hw, .007)
            out.append(cull(sdf_piece(g, (.03, -.17, .0), (.17, .03, .12), m, .0046, 480), ft, .003))
    return out + [p.mirrored() for p in out]


def shoes(c, color="white", sole="cream", lace="cream", h=.026, high=0.0):
    """Sepatu kets membulat. Kulit kaki tidak perlu dibuat (foot=None)."""
    c.lift = h
    m, ms, ml = cloth(color), cloth(sole), cloth(lace)
    out2 = _sole(.007)
    so = lambda P: smax(out2(P) + .003 * smooth(0, h, P[:, 2]), np.abs(P[:, 2] - h / 2 - .002) - h / 2 - .002, .010)
    up = union([ell((.097, .026, h + .030), (.040, .042, .044)),
                path([(.097, .010, h + .058 + high), (.099, -.045, h + .044), (.101, -.095, h + .026)], [.043, .043, .038]),
                ell((.1015, -.112, h + .018), (.047, .050, .036))], .03)
    ank = path([(.097, .012, h + .06), (.097, .012, .3)], .036)
    upper = lambda P: smax(smax(up(P), h * .5 - P[:, 2], .006), -smax(ank(P), h + .055 - P[:, 2], .01), .008)
    cap = lambda P: smax(up(P) - .0028, P[:, 1] + .125 - .25 * (P[:, 2] - h), .008)
    p = [sdf_piece(upper, (.03, -.20, .0), (.17, .12, .20 + high), m, .0052, 1300),
         sdf_piece(so, (.02, -.20, -.01), (.18, .11, h + .02), ms, .0052, 800),
         cull(sdf_piece(lambda P: smax(cap(P), h * .6 - P[:, 2], .004), (.03, -.20, .0), (.17, -.08, .10), ms, .005, 500), up, .001)]
    for y in (-.040, -.060, -.080):
        q = snap_to(up, [(.100 - .022, y + .004, h + .09), (.100, y, h + .09), (.100 + .022, y + .004, h + .09)], .0025)
        p.append(tube_piece(q, .0040, ml, seg=6))
    return p + [q.mirrored() for q in p]


# ---------------------------------------------------------------- kerudung

def _face_window(half_w, z0, half_h, n=2.5):
    def g(P):
        zz = P[:, 2] - z0
        hh = np.where(zz > 0, half_h, half_h * 1.02)
        d = ((np.abs(P[:, 0]) / half_w) ** n + (np.abs(zz) / hh) ** n) ** (1 / n)
        return smax((d - 1) * min(half_w, half_h), P[:, 1] + .03, .02)
    return g


def _cover(c):
    """Tempurung plus tonjolan mata, supaya tepi kerudung tidak ketembus kelopak."""
    lids = both(ell(EYE, (EYE_R + .004,) * 3))
    return lambda P: smin(c.skull(P), lids(P), .06)


def _hijab(c, color, body, window, lo, hi, weight, target, paint, tag, piping):
    f = lambda P: smax(body(P), -window(P), .010)
    p = sdf_piece(f, lo, hi, cloth(color, tag), .0062, target, weight)
    # Dinding dalam di sekitar muka ada di balik kulit, tidak perlu disimpan.
    p = cull(p, lambda P: _cover(c)(P) + .004, .0)
    out = [painted(p, paint)]
    if piping:
        a = np.arange(36) * 2 * np.pi / 36
        g = np.stack([np.sin(a), np.zeros(36), np.cos(a)], 1)
        R = np.array([.10, .10])
        P = np.zeros((36, 3))
        for i, d in enumerate(g):
            lo_, hi_ = .05, .30
            for _ in range(30):
                r = (lo_ + hi_) / 2
                q = np.array([[d[0] * r, -.2, 1.225 + d[2] * r]])
                lo_, hi_ = (r, hi_) if window(q)[0] < 0 else (lo_, r)
            P[i] = [d[0] * lo_, -.36, 1.225 + d[2] * lo_]
        for _ in range(50):
            P[:, 1] += np.clip(body(P), -.03, .03) * .8
        P[:, 1] += .004
        out.append(tube_piece(P[::2], .0062, cloth(piping), weight, closed=True, seg=8))
    return out


def hijab_sporty(c, color="#6E6A6A", trim=None, window=(.152, 1.222, .158), target=6000, paint=None, tag=None):
    """Kerudung olahraga: pas di kepala, masuk ke kerah jaket. Pakai Face(ear=0)."""
    b, sk = c.b, _cover(c)
    neck = path([(0, .0, 1.12), (0, .0, 1.03), (0, .0, .945)], [b.neck + .062, b.neck + .034, b.neck + .030])

    def body(P):
        x, y, z = P.T
        d = smin(sk(P) - .013, neck(P), .085)
        # Jahitan tengah dan kerutan kecil di tengkuk.
        d = d + .0025 * bump(np.abs(x) - .085 - .05 * (z - 1.3), 0, .006) * smooth(1.18, 1.3, z)
        d = d + .0028 * np.sin(z * 120 + 2 * np.abs(x) * 12) * bump(z, 1.045, .05) * smooth(-.02, .08, y)
        return smax(d, .945 - z, .01)
    return _hijab(c, color, body, _face_window(*window), (-.30, -.31, .92), (.30, .29, 1.62), "drape", target, paint, tag, trim)


def hijab_draped(c, color="cream", front=.690, back=.735, side=.770, window=(.152, 1.220, .160), under=None, target=8500, paint=None,
                 tag=None, width=.0):
    """Kerudung yang jatuh lembut menutup dada dan pundak, dengan lipatan nyata.
    front/back/side = tinggi tepi bawah. under = warna ciput yang mengintip."""
    b, sk = c.b, _cover(c)
    e = .034 + width
    w0, d0 = b.chest_w + e, b.chest_d + e
    ks = [(.58, w0 + .112, d0 + .052 + b.bust, -.012 - b.bust * .4), (.74, w0 + .112, d0 + .040 + b.bust, -.014 - b.bust * .5),
          (.84, w0 + .110, d0 + .028 + b.bust * .5, -.012 - b.bust * .3), (.92, w0 + .100, d0 + .024, -.006), (.975, w0 + .066, d0 + .026, -.002),
          (1.02, .198, .164, -.002), (1.08, .172, .178, -.008), (1.16, .185, .190, -.008)]

    def folds(P, ph):
        a = smooth(1.02, .80, P[:, 2])
        return a * (.030 * np.cos(7 * ph + 3.2 * (P[:, 2] - .8) * 4 + .6) + .016 * np.cos(11 * ph - 1.1))
    shawl, shawl_in = loft(ks, 2.1, folds), loft([(z, w - .010, d - .010, y) for z, w, d, y in ks], 2.1, folds)
    # Gulungan kain yang menyilang di bawah dagu ke pundak kanan.
    roll = path(spline([(.175, -.105, 1.17), (.135, -.165, 1.075), (.03, -.175, 1.015), (-.09, -.145, .985), (-.165, -.065, .965), (-.165, .03, .955)], 14),
                np.interp(np.linspace(0, 1, 14), [0, .3, .7, 1], [.014, .026, .026, .012]))
    roll2 = path(spline([(-.18, -.09, 1.16), (-.13, -.160, 1.06), (-.02, -.165, .975), (.09, -.150, .925), (.17, -.08, .90)], 14),
                 np.interp(np.linspace(0, 1, 14), [0, .3, .7, 1], [.012, .020, .022, .008]))

    def hemline(P):
        ph = np.arctan2(P[:, 0], -P[:, 1])
        c1 = np.cos(ph)
        return side + (front - side) * np.clip(c1, 0, 1) ** 1.6 + (back - side) * np.clip(-c1, 0, 1) ** 1.6

    def body(P):
        z = P[:, 2]
        d = smin(sk(P) - .017, smax(shawl(P), z - 1.17, .06), .06)
        d = smin(smin(d, roll(P), .040), roll2(P), .040)
        d = d + .0026 * np.sin(np.hypot(P[:, 0], z - 1.55) * 60) * bump(z, 1.36, .10) * smooth(.12, .2, np.abs(P[:, 0]))
        h = hemline(P)
        d = smax(d, h - z, .010)
        return smax(d, -smax(shawl_in(P), z - h - .055, .012), .007)
    out = _hijab(c, color, body, _face_window(*window), (-.33, -.32, min(front, back) - .04), (.33, .32, 1.62), "drape", target, paint, tag, None)
    if under:
        w = window
        f = lambda P: smax(smax(sk(P) - .007, 1.30 - P[:, 2], .01), -_face_window(w[0] - .010, w[1] - .012, w[2])(P), .006)
        p = sdf_piece(f, (-.27, -.30, 1.28), (.27, .05, 1.50), cloth(under), .006, 1400, "head")
        g = lambda P: smax(f(P), P[:, 1] + .06, .01)
        p = sdf_piece(g, (-.27, -.30, 1.28), (.27, .0, 1.50), cloth(under), .006, 900, "head")
        out.append(cull(p, lambda P: sk(P) + .002, .0))
    return out


# ---------------------------------------------------------------- rambut

HAIR = "#3A2B24"
HAIR_AO = (.36, .30, .30)


def hair_mat(color=HAIR):
    return cmat("hair_" + clay.PALETTE.get(color, color).lstrip("#").lower(), color, .78)


def bounded(f, pts, pad):
    """Helai rambut cuma dihitung di sekitarnya sendiri, jauhnya cukup perkiraan."""
    lo, hi = np.min(pts, 0) - pad, np.max(pts, 0) + pad

    def g(P):
        q = np.maximum(np.maximum(lo - P, P - hi), 0)
        d = np.sqrt((q * q).sum(1)) + .02
        m = d <= .0205
        if m.any():
            d[m] = f(P[m])
        return d
    return g


def lock(pts, r, tip=.25, root=.7, strands=1, twist=1.0, n=10, squash=None):
    """Satu helai besar. strands > 1 memecahnya jadi beberapa helai yang berpilin."""
    n = max(n, len(pts) * 2)
    C = spline(pts, n)
    u = np.linspace(0, 1, n)
    R = r * np.minimum(root + (1 - root) * smooth(0, .35, u), 1 - (1 - tip) * smooth(.45, 1, u) ** 1.2)
    if strands == 1:
        return bounded(path(C, R, squash), C, r + .035)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    A = np.cross(T, [.2, .3, .93])
    A /= np.linalg.norm(A, axis=1)[:, None]
    B_ = np.cross(T, A)
    fs = []
    for s in range(strands):
        a = 2 * np.pi * s / strands + twist * u * 2.2
        fs.append(path(C + (np.cos(a)[:, None] * A + np.sin(a)[:, None] * B_) * (R * .52)[:, None], R * .62, squash))
    return bounded(lambda P: union(fs, r * .22)(P), C, r * 1.3 + .035)


def hairline_fn(hairline):
    """Garis rambut halus: titik-titik (az, el) dihaluskan supaya tidak bersudut."""
    hl = np.array(sorted(map(tuple, hairline)), float)
    a = np.linspace(-60, 240, 601)
    m = np.where(a < 0, -a, np.where(a > 180, 360 - a, a))
    g = np.exp(-.5 * (np.arange(-40, 41) * .5 / 5.5) ** 2)
    v = np.convolve(np.pad(np.interp(m, hl[:, 0], hl[:, 1]), 40, mode="edge"), g / g.sum(), "valid")
    return lambda az: np.interp(np.abs(az), a, v)


def scalp_cap(c, hairline, thick=.016, soft=5.0, extra=None):
    """Lapisan rambut dasar. hairline = [(az, el)] derajat, az 0 depan .. 180 belakang."""
    hf = hairline_fn(hairline)

    def f(P):
        q = P - SCALP_O
        az = np.degrees(np.arctan2(np.abs(q[:, 0]), -q[:, 1]))
        el = np.degrees(np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1])))
        s = smooth(-soft, soft, el - hf(az))
        t = thick if extra is None else thick + extra(az, el, q)
        return c.skull(P) - (t + .014) * s + .014
    return f


def hair_piece(c, cap, locks, color=HAIR, k=.012, voxel=.0056, target=10000, lo=(-.33, -.34, 1.02), hi=(.33, .33, 1.72), weight="head"):
    """Gabung cap + helai jadi satu massa rambut halus."""
    def f(P):
        d = cap(P) if cap else np.full(len(P), .1)
        for g in locks:
            d = smin(d, g(P), k)
        return d
    p = sdf_piece(f, lo, hi, hair_mat(color), voxel, target, weight, relax=2)
    p.C = ao(f, p.V, p.N, .85, HAIR_AO)
    return [cull(p, lambda P: c.skull(P) + .002, .0)]


HAIRLINE = [(0, 35), (25, 33), (44, 24), (58, 10), (70, -8), (80, -10), (90, 3), (104, 2), (118, -22), (140, -38), (180, -42)]


def hair_curly(c, color=HAIR, size=1.0, seed=3, n=84, volume=.022, target=9000, hairline=None):
    """Ikal lembut agak berantakan: jambul-jambul gemuk yang ujungnya melingkar.

    Arah tumbuhnya menjauh dari ubun-ubun, jadi depannya jatuh ke dahi seperti poni."""
    rng = np.random.default_rng(seed)
    hl = np.array(sorted(map(tuple, hairline or HAIRLINE)), float)
    hf = hairline_fn(hl)
    cap = scalp_cap(c, hl, volume, 6, lambda az, el, q: .014 * smooth(25, 75, el))
    crown = c.scalp(180, 72)
    locks = []
    for j in range(n):
        zz = 1 - 2 * (j + .5) / n
        el, az = math.degrees(math.asin(zz)), math.degrees((j * math.pi * (1 + 5 ** .5)) % (2 * math.pi)) - 180
        if el < float(hf(az)) + 5:
            continue
        up = float(smooth(15, 65, np.array(el)))
        q = c.scalp(az + rng.uniform(-4, 4), el + rng.uniform(-3, 3))
        r = (.0275 + .0060 * up) * size * rng.uniform(.88, 1.14)
        L = (.104 + .030 * up) * size * rng.uniform(.85, 1.15)
        s = 1 if rng.random() < .5 else -1
        top = (volume + .014 * up) + rng.uniform(-.002, .006)
        flow = q - crown + np.array([0, -.03 * up, -.02])
        pts, m = [], 8
        for i in range(m):
            t = i / (m - 1)
            nrm = gradient(c.skull, q[None], .004)[0]
            nrm /= np.linalg.norm(nrm)
            f = flow - nrm * (flow @ nrm)
            f /= np.linalg.norm(f) + 1e-9
            side = np.cross(nrm, f)
            # Mulai agak menyerong, lalu makin ke ujung makin melingkar.
            a = s * (-.75 + 1.1 * t + 2.5 * t ** 2.4)
            pts.append(q + nrm * (top - c.skull(q[None])[0] + .012 * math.sin(math.pi * min(t * 1.2, 1))))
            q = q + (f * math.cos(a) + side * math.sin(a)) * L / (m - 1)
        # Ikal depan boleh jatuh ke dahi, tapi tidak boleh menutup alis: alis yang
        # terangkat harus tetap kelihatan.
        P = np.array(pts)
        if P[-1][1] < -.08 and abs(P[-1][0]) < .17:
            short = max(0, 1.392 + r * .55 - P[:, 2].min())
            P[:, 2] += short * np.linspace(.35, 1, m)
            for i in range(m):
                P[i] += nrm * max(0, volume + .008 - c.skull(P[i][None])[0])
        locks.append(lock(P, r, .42, .75, n=12))
    return hair_piece(c, cap, locks, color, .008, .0054, target)


def comb(c, start, end, r, sag=0.0, lift=.012, tip=.35, strands=1, mid=None, **kw):
    """Helai yang rebah di kepala dari (az, el) ke (az, el)."""
    a, b_ = np.array(start, float), np.array(end, float)
    pts = []
    for t in np.linspace(0, 1, 6):
        q = a + (b_ - a) * t
        if mid is not None:
            q = (1 - t) ** 2 * a + 2 * t * (1 - t) * np.array(mid, float) + t * t * b_
        pts.append(c.scalp(q[0], q[1], lift + sag * math.sin(math.pi * t)))
    return lock(pts, r, tip, strands=strands, **kw)


def hair_bun(c, color=HAIR, bun=(180, 66), bun_r=.066, tie="red", target=7800, hairline=None, wisps=True, seed=5):
    """Rambut disisir ke belakang jadi sanggul kecil di atas."""
    rng = np.random.default_rng(seed)
    hl = np.array(sorted(hairline or [(0, 40), (22, 38), (44, 27), (60, 10), (72, -4), (82, -4), (92, 4), (106, 0), (122, -24), (145, -40), (180, -44)]), float)
    cap = scalp_cap(c, hl, .013, 5)
    c0 = c.scalp(bun[0], bun[1], .010)
    nrm = (c0 - SCALP_O) / np.linalg.norm(c0 - SCALP_O)
    ctr = c0 + nrm * bun_r * .70
    locks = []
    m = 34
    for i in range(m):
        az = -180 + 360 * (i + .5) / m
        el = float(hairline_fn(hl)(az)) + 2.5
        s, e = c.scalp(az, el, .004), c0
        pts = []
        # Jalan geodesik di kulit kepala, sedikit melengkung biar kelihatan disisir.
        side = np.cross(nrm, s - SCALP_O)
        side /= max(np.linalg.norm(side), 1e-6)
        for t in np.linspace(0, 1, 8):
            q = s + (e - s) * t + side * .012 * math.sin(math.pi * t) * (1 if az > 0 else -1)
            d = q - SCALP_O
            a_ = math.degrees(math.atan2(d[0], -d[1]))
            l_ = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
            pts.append(c.scalp(a_, l_, .0045 + .010 * math.sin(math.pi * t)))
        locks.append(lock(pts, .0185 * rng.uniform(.9, 1.12), .55, .45, n=12))
    R = np.array(Vector((0, 0, 1)).rotation_difference(Vector(nrm)).to_matrix())
    for i in range(5):
        # Sanggul = beberapa untai melilit, bukan bola licin.
        ph = i * 2 * np.pi / 5
        pts = []
        for t in np.linspace(0, 1, 9):
            a = ph + t * 3.4
            lat = -.75 + 1.95 * t
            rr = bun_r * .74 * math.cos(lat * .8)
            pts.append(ctr + R @ np.array([rr * math.cos(a), rr * math.sin(a), bun_r * .74 * math.sin(lat * .95)]))
        locks.append(lock(pts, bun_r * .40, .45, .7, n=14))
    core = ell(ctr, (bun_r * .85,) * 3)
    locks.append(core)
    if wisps:
        for s in (1, -1):
            locks.append(lock([c.scalp(s * 58, 14, .006), c.scalp(s * 64, 0, .010), c.scalp(s * 66, -12, .008), c.scalp(s * 63, -22, .010)], .0085, .2, .8))
    out = hair_piece(c, cap, locks, color, .007, .0052, target, hi=(.33, .33, 1.80))
    if tie:
        a = np.arange(16) * 2 * np.pi / 16
        ring = [ctr - nrm * bun_r * .62 + R @ np.array([bun_r * .74 * math.cos(t), bun_r * .74 * math.sin(t), 0]) for t in a]
        out.append(tube_piece(ring, .0095, cloth(tie), "head", closed=True))
    return out


def hair_short(c, color=HAIR, seed=2, spike=1.0, target=7500, hairline=None, part=0.0, n=150):
    """Pendek jigrak halus: jumput rebah menjauhi ubun-ubun, ujungnya saja yang naik.
    spike mengatur seberapa berdiri ujungnya, part menyerongkan arah sisir."""
    rng = np.random.default_rng(seed)
    hl = np.array(sorted(map(tuple, hairline or HAIRLINE)), float)
    hf = hairline_fn(hl)
    cap = scalp_cap(c, hl, .014, 5, lambda az, el, q: .010 * smooth(20, 70, el))
    crown = c.scalp(180, 66)
    locks = []
    for j in range(n):
        zz = 1 - 2 * (j + .5) / n
        el, az = math.degrees(math.asin(zz)), math.degrees((j * math.pi * (1 + 5 ** .5)) % (2 * math.pi)) - 180
        if el < float(hf(az)) + 7:
            continue
        up = float(smooth(18, 62, np.array(el)))
        q = c.scalp(az, el)
        flow = q - crown + np.array([part * .1, -.10 * up, .0]) + rng.uniform(-.035, .035, 3)
        L = (.052 + .026 * up) * rng.uniform(.85, 1.2)
        rise = (.006 + .030 * up * spike) * rng.uniform(.7, 1.25)
        pts, m = [], 5
        for i in range(m):
            t = i / (m - 1)
            nrm = gradient(c.skull, q[None], .004)[0]
            nrm /= np.linalg.norm(nrm)
            f = flow - nrm * (flow @ nrm)
            f /= np.linalg.norm(f) + 1e-9
            pts.append(q + nrm * (.010 + .008 * up - c.skull(q[None])[0] + rise * t ** 1.7))
            q = q + f * L / (m - 1)
        locks.append(lock(pts, (.0200 + .004 * up) * rng.uniform(.9, 1.12), .30, .8, n=8))
    return hair_piece(c, cap, locks, color, .009, .0054, target)


def _fall(c, az, el0, z1, lift0, lift1, wave=0.0, ph=0.0, inward=0.0):
    """Titik helai yang mulai di kulit kepala lalu jatuh sampai tinggi z1."""
    pts = [c.scalp(az, e, lift0) for e in np.linspace(el0, 4, 5)]
    a = math.radians(az)
    d = np.array([math.sin(a), -math.cos(a), 0])
    p0 = pts[-1]
    for t in np.linspace(.25, 1, 5):
        p = p0 + [0, 0, (z1 - p0[2]) * t] + d * (lift1 * t - inward * t ** 3) + np.cross([0, 0, 1], d) * wave * math.sin(t * 4 + ph)
        pts.append(p)
    return pts


def hair_bob(c, color=HAIR, length=1.045, seed=4, fringe=True, part_az=18, target=8500):
    """Bob sebahu: massa halus dengan ujung melengkung ke dalam dan poni menyamping."""
    rng = np.random.default_rng(seed)
    hl = [(0, 40), (30, 36), (50, 22), (66, 0), (90, -20), (120, -40), (180, -45)]
    top = scalp_cap(c, hl, .020, 6)
    k_ = [(length - .06, .196, .180, .030), (length + .01, .218, .200, .024), (1.12, .244, .226, .016), (1.22, .256, .243, .008), (1.32, .258, .250, .002), (1.42, .20, .20, 0)]
    curtain, inner = loft(k_, 2.15), loft([(z, w - .040, d - .040, y) for z, w, d, y in k_], 2.15)

    def cap(P):
        # Tirai penuh dulu, helai cuma jadi alur di atasnya. Kalau dari helai
        # saja, ujungnya kelihatan seperti mi.
        x, y, z = P.T
        d = smax(curtain(P), z - 1.36, .05)
        d = smax(d, -(y + .075 + .25 * (z - 1.2)), .02)
        ph = np.arctan2(x, -y)
        d = smax(d, length - z + .006 * np.sin(ph * 14) + .004 * np.sin(ph * 23 + 1), .014)
        d = smax(d, -smax(inner(P), z - 1.13, .02), .012)
        return smin(top(P), d, .03)
    locks = []
    for az in np.arange(64, 298, 9.0):
        a = az if az <= 180 else az - 360
        pts = _fall(c, a, 62, length + .012 + rng.uniform(-.004, .006), .014, .012, .003, rng.uniform(0, 6), .026)
        locks.append(lock(pts, .0215, .6, .5, n=14))
    for az in np.arange(-176, 180, 13):
        locks.append(comb(c, (part_az, 80), (az, 26), .0195, .004, .011, .8))
    if fringe:
        for a1, e1 in [(-58, 8), (-49, 15), (-40, 20), (-30, 24), (-20, 26), (-10, 28), (0, 30), (10, 33), (26, 33), (38, 26), (49, 17), (58, 7)]:
            locks.append(comb(c, (part_az, 68), (a1, e1), .0215, .010, .013, .50, mid=((part_az + a1) / 2 + (a1 - part_az) * .15, 55)))
    return hair_piece(c, cap, locks, color, .010, .0058, target, lo=(-.34, -.34, length - .05))


def hair_ponytail(c, color=HAIR, seed=6, tie="mustard", length=.36, target=10000, spring=True):
    """Kuncir kuda tinggi. Ekornya ikut dua tulang spring_tail_1/2 (anak `head`)."""
    out = hair_bun(c, color, (180, 48), .020, None, int(target * .7), wisps=True, seed=seed)
    root = c.scalp(180, 48, .012)
    P = [root, root + [0, .058, .030], root + [0, .118, .002], root + [0, .150, -.020 - length * .42], root + [0, .138, -.020 - length * .78], root + [0, .150, -.020 - length]]
    if spring and "spring_tail_1" not in BI:
        c.spring("spring_tail_1", "head", root, P[3])
        c.spring("spring_tail_2", "spring_tail_1", P[3], P[5])
    locks = []
    for i in range(6):
        a = i * 2 * np.pi / 6
        off = np.array([math.cos(a), .75 * math.sin(a), 0])
        pts = [p + off * w for p, w in zip(P, (.006, .032, .047, .048, .034, .008))]
        pts[-1] = pts[-1] + [0, 0, .02 * (i % 3)]
        locks.append(lock(pts, .035, .30, .55, n=16))
    p = hair_piece(c, None, locks, color, .008, .0056, int(target * .3), lo=(-.13, .08, root[2] - length - .10), hi=(.13, .54, root[2] + .10))[0]
    if spring:
        m1, m2 = P[3][2], P[2][2]

        def w(V):
            W = np.zeros((len(V), len(BONES)))
            h = smooth(.0, .06, V[:, 1] - root[1])
            t = smooth(m1 + .05, m1 - .05, V[:, 2])
            W[:, BI["head"]], W[:, BI["spring_tail_1"]], W[:, BI["spring_tail_2"]] = 1 - h, h * (1 - t), h * t
            return W
        p.weight = w
    out.append(p)
    if tie:
        a = np.arange(14) * 2 * np.pi / 14
        q = root + [0, .026, .012]
        out.append(tube_piece([q + [.026 * math.cos(t), -.008 * math.sin(t), .026 * math.sin(t)] for t in a], .0105, cloth(tie), "head", closed=True))
    return out


def hair_thin(c, color="#8E8780", seed=8, target=6500, hairline=None):
    """Rambut tipis beruban: garis rambut mundur, disisir rapi ke samping."""
    rng = np.random.default_rng(seed)
    hl = np.array(sorted(hairline or [(0, 58), (22, 52), (42, 40), (60, 14), (74, -4), (86, 5), (102, 2), (120, -22), (145, -38), (180, -42)]), float)
    cap = scalp_cap(c, hl, .009, 5)
    locks = []
    for az in np.arange(-172, 180, 13):
        lim = float(hairline_fn(hl)(az))
        top = 72 if abs(az) > 50 else 80
        locks.append(comb(c, (az * .9 + 14, top), (az, lim + 2), .0165 * rng.uniform(.9, 1.1), .003, .006, .4, root=.5))
    return hair_piece(c, cap, locks, color, .007, .0054, target)


# ---------------------------------------------------------------- motif kain

def painted(p, paint, size=1024):
    """Panggang motif 3D ke tekstur. paint(P, N, piece) -> warna linear (n, 3).
    Karena dihitung dari posisi 3D, motifnya tidak putus di sambungan UV."""
    if paint is None:
        return p
    me = bpy.data.meshes.new("uv")
    me.from_pydata(p.V.tolist(), [], p.F.tolist())
    ob = bpy.data.objects.new("uv", me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    clay._select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.006, area_weight=.3)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.empty(len(p.F) * 6)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    order = np.empty(len(p.F) * 3, int)
    me.loops.foreach_get("vertex_index", order)
    order = order.reshape(-1, 3)
    bpy.data.objects.remove(ob)
    pos, nor, mask = np.zeros((size, size, 3)), np.zeros((size, size, 3)), np.zeros((size, size), bool)
    px = uv * size - .5
    for t, f in zip(px, order):
        lo, hi = np.floor(t.min(0) - 1).astype(int), np.ceil(t.max(0) + 1).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, size - 1)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
        if abs(d) < 1e-9 or not xs.size:
            continue
        w1 = ((xs - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (ys - t[0, 1])) / d
        w2 = ((t[1, 0] - t[0, 0]) * (ys - t[0, 1]) - (xs - t[0, 0]) * (t[1, 1] - t[0, 1])) / d
        w0 = 1 - w1 - w2
        e = 1.5 / max(math.sqrt(abs(d)), 1)
        m = (w0 >= -e) & (w1 >= -e) & (w2 >= -e)
        core = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        m &= core | ~mask[ys, xs]
        W = np.stack([w0[m], w1[m], w2[m]], 1)
        pos[ys[m], xs[m]] = W @ p.V[f]
        nor[ys[m], xs[m]] = W @ p.N[f]
        mask[ys[m], xs[m]] = True
    col = np.zeros((size, size, 3))
    n = nor[mask]
    col[mask] = paint(pos[mask], n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], p)
    # Lebarkan warna keluar pulau UV supaya mipmap tidak menarik warna hitam.
    for _ in range(6):
        acc, cnt = np.zeros_like(col), np.zeros((size, size))
        for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
            m = np.roll(mask, s, ax)
            acc += np.roll(col, s, ax) * m[..., None]
            cnt += m
        new = ~mask & (cnt > 0)
        col[new] = acc[new] / cnt[new][:, None]
        mask |= new
    col[~mask] = col[mask].mean(0)
    p.uv, p.F = uv, order
    p.mat = cmat(p.mat.name + "_print", "#FFFFFF", .9, make_image(p.mat.name + "_tex", col))
    p.img = True
    return p


def recolor(p, paint, mat):
    """Potongan kecil (kerah, saku) yang mau ikut bermotif: teksturnya sendiri, 256 px."""
    q = Piece(p.V, p.F, cmat("tmp_mat", "#FFFFFF"), p.N, p.C, p.weight)
    q.mat = mat
    base = mat.name.replace("_print", "")
    i = 1
    while f"{base}_trim{i}_print" in bpy.data.materials:
        i += 1
    q.mat = cmat(f"{base}_trim{i}", "#FFFFFF")
    return painted(q, paint, 256)


def _decals(p, spacing, seed):
    rng = np.random.default_rng(seed)
    out = []
    for i in rng.permutation(len(p.V)):
        if abs(p.N[i][2]) > .65 and p.V[i][2] < .85:
            continue   # tepi bawah kain, motifnya bakal gepeng
        if all(np.linalg.norm(p.V[i] - p.V[j]) > spacing for j in out):
            out.append(i)
    res = []
    for i in out:
        n = p.N[i]
        t = np.cross(n, rng.normal(size=3))
        t /= np.linalg.norm(t)
        res.append((p.V[i], n, t, np.cross(n, t), rng.uniform(.8, 1.2), int(rng.integers(0, 99))))
    return res


def _aa(d, w=.0009):
    return 1 - smooth(-w, w, d)


def _print(base, spacing, seed, draw, reach):
    b = np.array(clay.linear(base)[:3])

    def fn(P, N, piece):
        col = np.ones((len(P), 3)) * b
        for c0, n, t, s, k, r in _decals(piece, spacing, seed):
            q = P - c0
            m = np.nonzero(((q * q).sum(1) < reach ** 2) & (N @ n > .2))[0]
            for a, rgb in draw(q[m] @ t / k, q[m] @ s / k, r):
                col[m] = col[m] * (1 - a[:, None]) + np.array(clay.linear(rgb)[:3]) * a[:, None]
        return col
    return fn


def leaf_print(base="red", leaf="#E7B98A", leaf2="#8E9A5B", spacing=.074, seed=1, size=1.35):
    """Setangkai daun kecil: tiga daun dengan tulang daun."""
    def draw(u, v, r):
        u, v = u / size, v / size
        out = [(_aa(np.maximum(np.abs(v - 6 * u * u) - .0011, np.abs(u) - .017)), leaf2)]
        for k, (x, a, L) in enumerate(((.010, 0.0, .017), (-.004, 1.05, .0135), (-.006, -1.05, .0135))):
            c_, s_ = math.cos(a), math.sin(a)
            U, V_ = (u - x) * c_ + v * s_, -(u - x) * s_ + v * c_
            U = U - L * .75
            d = np.abs(V_) - .46 * L * np.clip(1 - (U / L) ** 2, 0, 1) ** .8
            d = np.where(np.abs(U) > L, .01, d)
            out.append((_aa(d), leaf if (k + r) % 3 else leaf2))
            out.append((_aa(np.maximum(np.abs(V_) - .0006, np.abs(U) - L * .8), .0005) * .6, base))
        return out
    return _print(base, spacing, seed, draw, .036 * size * 1.25)


def flower_print(base="teal", petal="cream", core="mustard", leaf="leaf", spacing=.085, seed=1, size=1.0, petals=5):
    """Kembang besar untuk kemeja pantai atau gamis."""
    def draw(u, v, r):
        u, v = u / size, v / size
        R, a = np.hypot(u, v), np.arctan2(v, u)
        out = []
        for s in (.7, 3.3):
            c_, s_ = math.cos(s), math.sin(s)
            U, V_ = u * c_ + v * s_ - .026, -u * s_ + v * c_
            out.append((_aa(np.where(np.abs(U) > .014, .01, np.abs(V_) - .0065 * np.clip(1 - (U / .014) ** 2, 0, 1))), leaf))
        out.append((_aa(R - .021 * (.62 + .38 * np.abs(np.cos(a * petals / 2)) ** .7)), petal))
        out.append((_aa(R - .0058), core))
        return out
    return _print(base, spacing, seed, draw, .046 * size * 1.25)


def _wrap(P, R=.16):
    """Koordinat kain: keliling badan dan tinggi."""
    u, v = np.arctan2(P[:, 0], -P[:, 1]) * R, P[:, 2].copy()
    # Lengan punya arah kain sendiri, seperti potongan baju sungguhan.
    q = P.copy()
    q[:, 0] = np.abs(q[:, 0])
    m = ((q - S_) @ np.array([.86, 0, -.51]) > .012) & (q[:, 2] > .55) & (q[:, 0] > .19)
    a = (q[m] - S_) @ np.array([-ARM[2], 0, ARM[0]])
    u[m] = np.arctan2(q[m][:, 1], a) * R * .42
    v[m] = -((q[m] - S_) @ ARM)
    return u, v


def checks(base="blue", line="#3F5E78", light="cream", step=.056, R=.16):
    """Kotak-kotak sarung. Jumlah kotak dibulatkan supaya nyambung di belakang."""
    n = max(4, round(2 * math.pi * R / step))

    def fn(P, N, piece):
        u, z = _wrap(P, 1.0)
        u = u * n / (2 * math.pi)
        v = z / step
        A, B_, C = (np.array(clay.linear(h)[:3]) for h in (base, line, light))
        tri = lambda q: np.abs((q % 1) - .5)
        a = np.clip((1 - smooth(.14, .17, tri(u))), 0, 1) * .5 + np.clip((1 - smooth(.14, .17, tri(v))), 0, 1) * .5
        col = A * (1 - a[:, None] * .75) + B_ * a[:, None] * .75
        l = np.maximum(1 - smooth(.012, .026, np.abs(tri(u) - .30)), 1 - smooth(.012, .026, np.abs(tri(v) - .30))) * .75
        return col * (1 - l[:, None]) + C * l[:, None]
    return fn


def stripes(base="white", line="blue", step=.034, frac=.4, axis="z", R=.16):
    n = max(4, round(2 * math.pi * R / step))

    def fn(P, N, piece):
        u, z = _wrap(P, 1.0)
        q = z / step if axis == "z" else u * n / (2 * math.pi)
        a = (1 - smooth(frac / 2 - .03, frac / 2 + .03, np.abs((q % 1) - .5)))[:, None]
        return np.array(clay.linear(base)[:3]) * (1 - a) + np.array(clay.linear(line)[:3]) * a
    return fn


def batik(base="#5B3A28", line="#D9B98A", accent="#3E5A73", step=.060, R=.16):
    """Kawung sederhana: empat kelopak per petak dengan titik tengah, selang-seling biru."""
    n = 2 * max(2, round(math.pi * R / step))

    def fn(P, N, piece):
        u, z = _wrap(P, 1.0)
        u, v = u * n / (2 * math.pi), z / step
        iu, iv = np.floor(u), np.floor(v)
        x, y = (u % 1) - .5, (v % 1) - .5
        A, L, C = (np.array(clay.linear(h)[:3]) for h in (base, line, accent))
        col = np.where((((iu + iv) % 2) < .5)[:, None], A, C)
        for s in (1, -1):
            a, b = (x + s * y) / math.sqrt(2), (x - s * y) / math.sqrt(2)
            d = np.hypot((np.abs(a) - .33) / .27, b / .135) - 1
            m = 1 - smooth(-.10, .10, d)
            inner = 1 - smooth(-.10, .10, np.hypot((np.abs(a) - .33) / .15, b / .045) - 1)
            col = col * (1 - m[:, None]) + L * m[:, None]
            col = col * (1 - inner[:, None]) + A * inner[:, None]
        r = np.hypot(x, y)
        m = (1 - smooth(.045, .075, r))[:, None]
        return col * (1 - m) + L * m
    return fn


# ---------------------------------------------------------------- uji gerak

def aim(rig, bone, direction, roll_ref=None):
    """Putar tulang supaya mengarah ke `direction` (ruang armature), lewat jalan terpendek."""
    pb = rig.pose.bones[bone]
    bpy.context.view_layer.update()
    cur = (pb.tail - pb.head).normalized()
    q = cur.rotation_difference(Vector(direction).normalized())
    m = pb.matrix.to_quaternion()
    rest = pb.bone.matrix_local.to_quaternion()
    par = pb.parent.matrix.to_quaternion() @ pb.parent.bone.matrix_local.to_quaternion().inverted() if pb.parent else Quaternion()
    pb.rotation_quaternion = (par @ rest).inverted() @ (q @ m)
    bpy.context.view_layer.update()


def turn(rig, bone, axis, deg):
    """Putar tulang mengelilingi sumbu armature (x/y/z) dari posisi sekarang."""
    pb = rig.pose.bones[bone]
    bpy.context.view_layer.update()
    v = dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))[axis]
    m = pb.matrix.to_quaternion()
    local = m.inverted() @ Quaternion(v, math.radians(deg)) @ m
    pb.rotation_quaternion = pb.rotation_quaternion @ local
    bpy.context.view_layer.update()


def clear_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()


def _arms_down(rig):
    for s, k in (("L", 1), ("R", -1)):
        aim(rig, f"upper_arm_{s}", (k * .34, .05, -1))
        aim(rig, f"forearm_{s}", (k * .22, -.22, -1))
        aim(rig, f"hand_{s}", (k * .10, -.25, -1))


def _fist(rig, s, deg=70):
    for n in ("index_1", "index_2", "fingers_1", "fingers_2"):
        rig.pose.bones[f"{n}_{s}"].rotation_quaternion = Quaternion((1, 0, 0), math.radians(deg))
    bpy.context.view_layer.update()


def _sit(rig):
    rig.pose.bones["hips"].location = (0, -.17, 0)
    _arms_down(rig)
    for s, k in (("L", 1), ("R", -1)):
        aim(rig, f"thigh_{s}", (k * .10, -1, .02))
        aim(rig, f"shin_{s}", (k * .02, .02, -1))
        aim(rig, f"foot_{s}", (k * .03, -.92, -.40))
        aim(rig, f"forearm_{s}", (k * -.10, -1, -.15))


def _walk(rig):
    _arms_down(rig)
    aim(rig, "thigh_L", (0.02, -.62, -1))
    aim(rig, "shin_L", (0.02, -.25, -1))
    aim(rig, "foot_L", (0.02, -.95, .10))
    aim(rig, "thigh_R", (-.02, .42, -1))
    aim(rig, "shin_R", (-.02, 1.15, -1))
    aim(rig, "foot_R", (-.02, -.35, -1))
    aim(rig, "upper_arm_L", (.30, .62, -1))
    aim(rig, "upper_arm_R", (-.30, -.62, -1))
    aim(rig, "forearm_L", (.15, .20, -1))
    aim(rig, "forearm_R", (.05, -1, -.45))


def _raise(rig):
    _arms_down(rig)
    turn(rig, "shoulder_L", "y", -18)
    aim(rig, "upper_arm_L", (.62, -.10, 1))
    aim(rig, "forearm_L", (.10, -.12, 1))
    aim(rig, "hand_L", (.10, -.10, 1))
    aim(rig, "upper_arm_R", (-1, -.05, .05))
    aim(rig, "forearm_R", (-.35, -1, .1))
    _fist(rig, "R")


def _face_hand(rig):
    _arms_down(rig)
    aim(rig, "upper_arm_L", (.60, -.62, -.40))
    aim(rig, "forearm_L", (-.10, -.42, 1))
    aim(rig, "hand_L", (-.35, .10, 1))
    aim(rig, "upper_arm_R", (-.72, .20, -.75))
    aim(rig, "forearm_R", (.95, -.62, -.10))
    turn(rig, "head", "y", 9)
    turn(rig, "head", "z", -12)


def _crouch(rig):
    """Lutut 100 derajat lebih, siku 120: batas wajar paling ekstrem."""
    rig.pose.bones["hips"].location = (0, -.22, .0)
    turn(rig, "spine", "x", -14)
    turn(rig, "chest", "x", -14)
    for s, k in (("L", 1), ("R", -1)):
        aim(rig, f"thigh_{s}", (k * .28, -1, .25))
        aim(rig, f"shin_{s}", (k * .05, .55, -1))
        aim(rig, f"foot_{s}", (k * .05, -.9, -.4))
        aim(rig, f"upper_arm_{s}", (k * .42, -.25, -1))
        aim(rig, f"forearm_{s}", (k * -.10, -.62, .95))
    turn(rig, "head", "x", 22)
    _fist(rig, "R")


def _twist(rig):
    _arms_down(rig)
    turn(rig, "spine", "z", 22)
    turn(rig, "chest", "z", 22)
    turn(rig, "neck", "z", 15)
    turn(rig, "head", "z", 25)
    turn(rig, "head", "x", 14)


POSES = dict(relaxed=_arms_down, sit=_sit, walk=_walk, raise_=_raise, face_hand=_face_hand, crouch=_crouch, twist=_twist)


_MOTION = []


def pose_clip(rig, clip, t):
    """Pasang pose dari motions.glb pada detik t. Uji paling jujur: ini yang dipakai runtime."""
    import sys
    if not _MOTION:
        d = str(clay.ROOT / "resource" / "blender" / "motion")
        sys.path.append(d)
        sys.dont_write_bytecode = True
        from glb_motion import MotionFile
        from solver import to_quat
        _MOTION.extend([MotionFile(str(clay.GLB / "motion" / "motions.glb")), to_quat])
    mf, to_quat = _MOTION
    time, D, P, H = mf.load(clip)
    i = min(int(round(t * 30)), len(time) - 1)
    clear_pose(rig)
    for pb in rig.pose.bones:
        if pb.name not in D:
            continue
        M = np.array(pb.bone.matrix_local.to_3x3())
        Dp = D[pb.parent.name][i] if pb.parent else np.eye(3)
        pb.rotation_quaternion = Quaternion(to_quat(M.T @ Dp.T @ D[pb.name][i] @ M))
        if pb.name == "hips":
            pb.location = M.T @ (P["hips"][i] - H["hips"])
    bpy.context.view_layer.update()


CLIPS = [("walk", .15), ("walk", .62), ("run", .1), ("run", .42), ("sit_idle", 1.0), ("squat_idle", 1.0), ("ride_motor", 1.0), ("idle_hips", 1.7), ("laugh", 1.4)]


# ---------------------------------------------------------------- pratinjau

def shot(path_, view="front", size=(760, 1000), scale=1.0, target=(0, 0, .80), dist=5.0, lens=85, samples=16):
    """Satu gambar. view: front, quarter, side, back, atau sudut derajat (0 = depan, 90 = kiri)."""
    a = dict(front=0, quarter=35, side=90, back=180).get(view, view)
    a = math.radians(a)
    t = np.array(target) * scale
    eye = t + np.array([math.sin(a) * dist, -math.cos(a) * dist, dist * .10])
    clay.preview(path_, tuple(eye), tuple(t), size, lens, samples)
    sun = bpy.data.objects["pv_sun"]
    del sun
    return str(path_)


def face_shot(path_, scale=1.0, view=0, size=(520, 540), samples=16):
    return shot(path_, view, size, scale, (0, -.05, 1.27), 2.4, 118, samples)


def set_morphs(face, **kw):
    for k in face.data.shape_keys.key_blocks[1:]:
        k.value = kw.get(k.name, 0)


def montage(files, out, cols, label=True):
    cmd = ["/opt/homebrew/bin/magick", "montage", "-font", "/System/Library/Fonts/Supplemental/Arial.ttf"]
    for f in files:
        name = os.path.splitext(os.path.basename(f))[0].split("__")[-1]
        cmd += (["-label", name] if label else []) + [f]
    subprocess.run(cmd + ["-tile", f"{cols}x", "-geometry", "+4+4", "-pointsize", "22", "-quality", "90", str(out)], check=True)


EMOTIONS = dict(
    laugh=dict(smile=1, mouth_A=.75, blink_L=.55, blink_R=.55), furious=dict(angry=1, mouth_E=.8),
    crying=dict(sad=1, brow_sad=.4, mouth_E=.4), tired=dict(blink_L=.42, blink_R=.42, sad=.35),
    shocked=dict(surprised=1, mouth_A=.6), smirk=dict(smile=.6, brow_down=.6, blink_R=.3),
    talk_smile=dict(smile=.7, mouth_E=.6))


def sheet(c, parts=("turn", "face", "pose", "clip"), out=None):
    """Lembar pratinjau lengkap ke resource/glb/characters/preview/."""
    out = out or clay.GLB / "characters" / "preview"
    out.mkdir(parents=True, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = lambda n: f"{SCRATCH}/{c.name}__{n}.jpg"
    rig, s = c.rig, c.scale
    if "turn" in parts:
        fs = [shot(tmp(v), v, scale=s) for v in ("front", "quarter", "side", "back")]
        montage(fs, out / f"{c.name}_turnaround.jpg", 4)
    if "face" in parts:
        face, fs = c.objects["face"], []
        for n, m in {"rest": {}, **{k: {k: 1} for k in MORPHS}, **EMOTIONS}.items():
            set_morphs(face, **m)
            fs.append(face_shot(tmp(n), s, 12))
        set_morphs(face)
        montage(fs, out / f"{c.name}_face.jpg", 6)
    if "clip" in parts:
        fs = []
        for n, t in CLIPS:
            pose_clip(rig, n, t)
            h = dict(sit_idle=.34, ride_motor=.62).get(n)
            seat = clay.box("tmp_seat", (.38, .36, .03), (0, .26 if n == "sit_idle" else 0.0, h - .03), cloth("wood")) if h else None
            for v in (28, 100, -150):
                fs.append(shot(tmp(f"{n}{t}_{v}"), v, (620, 760), s, (0, 0, .78), 5.2))
            if seat:
                bpy.data.objects.remove(seat)
        clear_pose(rig)
        montage(fs, out / f"{c.name}_clips.jpg", 9)
    if "pose" in parts:
        fs = []
        for n, fn in POSES.items():
            clear_pose(rig)
            fn(rig)
            for v in (25, 120):
                fs.append(shot(tmp(f"{n}{v}"), v, (700, 860), s, (0, 0, .82), 5.4))
        clear_pose(rig)
        montage(fs, out / f"{c.name}_poses.jpg", 4)
