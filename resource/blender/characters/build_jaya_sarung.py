"""Jaya kerja dari kos: atasnya kemeja kantor, bawahnya sarung, kakinya nyeker.

    Blender -b --factory-startup -P build_jaya_sarung.py [-- turn face clip]

Kepala, rambut, dan kemejanya diambil dari build_jaya dan build_jaya_office, jadi
kalau di sana berubah, yang ini ikut. Lanyard sengaja nggak dipakai: dia di kamar.
"""
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_jaya
import build_jaya_office as O
import extras_cast as E
import extras_family as X
from extras_cast import B
import bpy
import clay
import numpy as np

BASE, DARK, MUSTARD, CREAM = "#8C4450", "#5E2F3E", "#D9A95A", "#EFDDBE"
WAIST, HEM = .640, .088
SPAN = .165


def plaid(step=.088):
    """Kotak sarung bikinan sendiri: pita tua lebar, lalu sepasang garis kuning dan krem
    yang nggak di tengah. Warnanya rata, cuma pita yang bersilangan yang lebih pekat."""
    n = 12
    A, D, M, C = (np.array(clay.linear(h)[:3]) for h in (BASE, DARK, MUSTARD, CREAM))
    band = lambda q, c, w: 1 - B.smooth(w - .012, w + .012, np.abs(((q - c + .5) % 1) - .5))

    def fn(P, N, piece):
        u = np.arctan2(P[:, 0], -P[:, 1]) * n / (2 * math.pi)
        v = P[:, 2] / step
        wide = (band(u, .30, .20) + band(v, .30, .20)) * .5
        col = A * (1 - wide[:, None]) + D * wide[:, None]
        for c, w, rgb in ((.62, .030, M), (.76, .022, C)):
            k = np.maximum(band(u, c, w), band(v, c, w))[:, None]
            col = col * (1 - k) + rgb * k
        return col
    return fn


def drape(b):
    """Bobot sarung. Kainnya satu tabung, jadi kiri dan kanan dicampur selebar badan
    dan nggak ada garis tengah tempat dia bisa sobek."""
    def w(P):
        x, y, z = P.T
        W = B.skin_weights(P, b, "skirt")
        cols = [B.BI[f"{n}_{q}"] for n in ("thigh", "shin", "foot", "toe") for q in "LR"]
        W[:, cols] = 0
        leg = 1 - B.smooth(.43, .565, z + .30 * np.clip(y, -.14, .14))
        # Pindahnya selebar mungkin. Kalau dipersempit, waktu melangkah kain di antara dua
        # kaki ketarik curam, normalnya salah arah, dan di mesin jadi pucat kena cahaya tepi.
        lr = B.smooth(-SPAN, SPAN, x)
        shin = 1 - B.smooth(.16, .37, z)
        # Belakang paha ikut betis sedikit, biar waktu duduk kainnya naik ke dudukan.
        shin = np.maximum(shin, .48 * B.smooth(.0, .085, y) * B.smooth(.50, .40, z))
        W *= ((1 - leg) / np.maximum(W.sum(1), 1e-9))[:, None]
        for q, k in (("L", lr), ("R", 1 - lr)):
            W[:, B.BI[f"thigh_{q}"]] = leg * k * (1 - shin)
            W[:, B.BI[f"shin_{q}"]] = leg * k * shin
        return W
    return w


def tube_grid(outer, w, mat_in, cols=84, rows=42, th=.013, up=.075):
    """Tabung kain dari kisi rapi: baris mendatar, kolom tegak. Mesh hasil SDF yang
    acak bikin garis kotaknya bergerigi begitu kainnya ketarik di lutut."""
    a = np.arange(cols + 1) * 2 * np.pi / cols + np.pi      # sambungannya di belakang
    dirs = np.stack([np.sin(a), -np.cos(a), np.zeros(cols + 1)], 1)

    def ring(z):
        lo, hi = np.zeros(cols + 1), np.full(cols + 1, .30)
        for _ in range(26):
            m = (lo + hi) / 2
            out = outer(dirs * m[:, None] + [0, 0, z]) > 0
            lo, hi = np.where(out, lo, m), np.where(out, m, hi)
        return dirs * lo[:, None] + [0, 0, z]
    zs = np.linspace(WAIST - .004, HEM + .004, rows)
    V = np.stack([ring(z) for z in zs])
    v = np.repeat(zs[:, None], cols + 1, 1)
    # Bibir bawahnya membulat lalu naik ke dalam, ditutup jauh dari pandangan.
    lip = V[-1] * [1, 1, 0]
    inner = [lip - dirs * k + [0, 0, z] for k, z in ((.0035, HEM), (.0095, HEM), (th, HEM + .005), (th + .002, HEM + .035), (th + .004, HEM + up))]

    def faces(n, m):
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
        q = (i * m + j).ravel()
        return np.concatenate([np.stack([q, q + m, q + 1], 1), np.stack([q + 1, q + m, q + m + 1], 1)])
    P = V.reshape(-1, 3)
    F = faces(rows, cols + 1)
    uv = np.stack([np.tile(np.arange(cols + 1) / cols, rows), (v.ravel() - HEM) / (WAIST - HEM)], 1)
    N = B.gradient(outer, P, .004)
    N /= np.linalg.norm(N, axis=1)[:, None]
    n = 1024
    y, x = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n, indexing="ij")
    t = x.ravel() * 2 * np.pi + np.pi
    Q = np.stack([np.sin(t), -np.cos(t), HEM + y.ravel() * (WAIST - HEM)], 1)
    img = B.make_image("cloth_sarong_tex", plaid()(Q, None, None).reshape(n, n, 3))
    out = B.Piece(P, F, B.cmat("cloth_sarong_print", "#FFFFFF", .9, img), N, B.ao(outer, P, N, .4), w, uv[F])
    R = np.stack([V[-1], *inner])
    top = np.array([[0, 0, HEM + up + .010]])
    PI = np.concatenate([R.reshape(-1, 3), top])
    FI = faces(len(R), cols + 1)
    k = (len(R) - 1) * (cols + 1)
    cap = np.array([[k + j, len(PI) - 1, k + j + 1] for j in range(cols)])
    return out, B.Piece(PI, np.concatenate([FI, cap]), mat_in, None, None, w)


def sarong(c):
    """Kain hampir lurus, satu lipatan tumpang di depan, digulung di pinggang."""
    b = c.b
    e = .030
    ks = [k for k in b.keys(e) if k[0] >= .60]
    w0, d0 = b.hip_w + e, b.hip_d + e
    # Depannya merapat ke paha, soalnya di klip duduk tangannya nempel di situ.
    ks += [(.53, w0, d0, .004), (.45, w0 + .002, .128, .006), (.40, w0 + .004, .119, .006),
           (.25, w0 + .010, .117, .005), (HEM - .06, w0 + .016, .126, .004)]
    o = B.loft(ks, 2.35)

    def outer(P):
        x, y, z = P.T
        front = B.smooth(.02, -.04, y)
        edge = .046 + .06 * (z - .4)
        # Tepi lipatan tumpang: naik tajam di satu sisi, landai di sisi satunya.
        step = .011 * B.smooth(edge - .010, edge + .002, x) * (1 - B.smooth(edge + .03, .165, x)) * front
        ph = np.arctan2(x, -y)
        soft = .0035 * B.smooth(.56, .20, z) * np.cos(7 * ph + .9 * np.sin(2 * ph) + .5)
        # Kerut kecil yang nyebar dari gulungan pinggang.
        gather = .0022 * B.smooth(.50, .61, z) * np.cos(22 * ph + 2 * np.sin(3 * ph))
        return o(P) - step - soft - gather
    paint, w = plaid(), drape(b)
    tube, lining = tube_grid(outer, w, B.cloth("#5A2C38", "sarong_in"))
    out = [tube, lining]
    a = np.arange(18) * 2 * np.pi / 18
    for z, r in ((WAIST - .002, .0135), (WAIST - .022, .0120)):
        ring = B.snap_to(o, np.stack([np.sin(a) * .2, -np.cos(a) * .16, np.full(18, z)], 1), .0035)
        ring[:, 2] += .003 * np.sin(2 * a + z * 90)
        out.append(B.recolor(B.tube_piece(ring, r, tube.mat, w, 9, closed=True), paint, tube.mat))
    # Ujung kain yang diselipin, melipat ke luar di atas gulungan.
    q = B.snap_to(outer, [(.036, -.2, WAIST + .006), (.056, -.2, WAIST - .014), (.066, -.2, WAIST - .046), (.070, -.2, WAIST - .070)], .012)
    out.append(B.recolor(B.tube_piece(q, [.012, .016, .013, .005], tube.mat, w, 9), paint, tube.mat))
    c.bottom_f = o
    return out


def build():
    c = build_jaya.build()
    c.name = c.rig.name = "jaya_sarung"
    for n in ("outfit", "body", "prop_backpack"):
        del c.nodes[n]
    s = O.shirt(c)
    for p in s:
        p.weight = O.at_waist(c.b)
    wrap = sarong(c)
    inside = lambda P: np.maximum(c.bottom_f(P), P[:, 2] - WAIST + .012)
    c.add("outfit", [B.cull(p, inside, .010) for p in s], O.cuffs(c, O.SHIRT), wrap)
    c.lift = 0.0
    c.add_skin(arm_from=.80, leg_from=.20, foot="bare")
    return c


CLIPS = [("idle", 1.0, None), ("walk", .15, None), ("walk", .62, None), ("sit_idle", 1.0, .34), ("typing", 1.0, .34), ("sit_floor", 1.0, None),
         ("lie_idle", 1.0, None), ("lie_side", 1.0, None), ("squat_idle", 1.0, None), ("carry_box", 1.0, None), ("carry_walk", .3, None), ("sit_down", .9, .34)]


if __name__ == "__main__":
    E.run(build(), CLIPS)
