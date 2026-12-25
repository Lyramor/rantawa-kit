"""Potongan tambahan untuk NPC kota: topi, handuk, kacamata, kumis, rompi, rambut.

Semuanya dirakit dari body.py, jadi gaya dan bobotnya sama dengan tokoh utama.
Fungsi yang menempel di muka (kumis, tahi lalat) lewat face_piece(), supaya ikut
morph waktu orangnya senyum atau bicara.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import body as B
import bpy
import numpy as np

import clay

TEX = Path(__file__).resolve().parents[1] / "props" / "tex"
CROP = [(0, 33), (25, 31), (44, 24), (58, 10), (70, -4), (80, -8), (90, 3), (104, 2), (118, -22), (140, -36), (180, -40)]


# ---------------------------------------------------------------- muka

def face_piece(c, p):
    """Sisipkan potongan ke mesh muka lengkap dengan morph-nya. Geserannya dipinjam
    dari kulit terdekat, jadi kumis ikut naik waktu senyum dan tidak tembus."""
    nodes = c.nodes["face"]
    skin = nodes[0].V
    D = ((p.V[:, None] - skin[None]) ** 2).sum(2)
    k = np.argsort(D, 1)[:, :8]
    w = 1 / (np.take_along_axis(D, k, 1) + 2e-5)
    w /= w.sum(1)[:, None]
    for n, d in c.morphs.items():
        c.morphs[n] = np.concatenate([d, (d[k] * w[..., None]).sum(1)])
    nodes.insert(sum(1 for _ in nodes[:4 + getattr(c, "n_extra", 0)]), p)
    c.n_extra = getattr(c, "n_extra", 0) + 1
    c.n_morph += len(p.V)


def moustache(c, color="#2A211E", w=.036, thick=.0085, droop=.012, z=1.1735, gap=.002, target=520):
    """Kumis. droop = seberapa turun ujungnya; thick kecil = kumis tipis anak muda."""
    F = c.F
    pts = [(gap, z + .001), (w * .45, z), (w * .8, z - droop * .45), (w, z - droop)]
    # Tiap titik ditempel ke muka satu-satu; kalau cuma ujungnya, tengahnya tenggelam.
    P = [c.face_point(x, h, thick * .42) for x, h in B.spline(pts, 12)]
    f = B.both(B.path(P, np.interp(np.linspace(0, 1, 12), [0, .35, .75, 1], [thick * .8, thick, thick * .72, thick * .3])))
    m = B.cmat("hair_brow", color, .7) if color == F.brow_color else B.cmat("hair_stache", color, .75)
    y = min(p[1] for p in P)
    p = B.sdf_piece(f, (-w - .02, y - .03, z - droop - .03), (w + .02, y + .07, z + .03), m, .0032, target, "head", relax=2)
    face_piece(c, p)


def mole(c, x, z, r=.0046):
    p = B.ball_piece(c.face_point(x, z, -.0005), (r * 2, r * 1.2, r * 2), B.cmat("hair_mole", "#5B3626", .7), "head", 1)
    face_piece(c, p)


def stubble(c, k=.30, tint=(.55, .62, .68), top=1.165):
    """Bayangan brewok, cuma lewat COLOR_0 jadi gratis segitiga."""
    p = c.nodes["face"][0]
    x, y, z = p.V.T
    r = B.smooth(top + .012, top - .03, z - .16 * np.clip(np.abs(x) - .06, 0, .13)) * B.smooth(.02, -.07, y)
    lips = B.bump(z, 1.147, .008) * B.smooth(.045, .034, np.abs(x))
    a = (k * r * (1 - lips))[:, None]
    p.C = p.C * (1 - a * (1 - np.array(tint)))


def glasses(c, color="#3A302C", rx=.062, rz=.052, r=.0042, square=2.0, z=1.257, name="metal_glasses"):
    """Bingkai kacamata tanpa kaca: lensa bening tidak kebaca, cuma nambah draw call."""
    m = B.cmat(name, color, .4)
    out, n = [], 22
    a = np.arange(n) * 2 * np.pi / n
    y0 = c.F and -.2915

    def y_at(x):
        return y0 + .55 * max(abs(x) - .075, 0) ** 1.25
    for s in (1, -1):
        cs, sn = np.cos(a), np.sin(a)
        X = .097 + rx * np.sign(cs) * np.abs(cs) ** (2 / square)
        Z = z + rz * np.sign(sn) * np.abs(sn) ** (2 / square)
        out.append(B.tube_piece([(s * x, y_at(x), h) for x, h in zip(X, Z)], r, m, "head", 6, closed=True))
        e = .097 + rx
        W = c.F.width
        out.append(B.tube_piece([(s * e, y_at(e), z + .012), (s * (e + .028), y_at(e) + .030, z + .016), (s * .232 * W, -.115, z + .018),
                                 (s * .251 * W, -.02, z + .014), (s * .250 * W, .035, z - .004)], r * .95, m, "head", 6))
    i = .097 - rx
    out.append(B.tube_piece([(-i - .002, y_at(0), z + .006), (0, y0 - .004, z + .013), (i + .002, y_at(0), z + .006)], r, m, "head", 6))
    return out


# ---------------------------------------------------------------- rambut

def buzz(c, color="#2A211E", hairline=None, thick=.011, target=2600):
    """Rambut cepak. Tipis, jadi aman di bawah topi dan helm."""
    return B.hair_piece(c, B.scalp_cap(c, hairline or CROP, thick, 4), [], color, target=target)


def fringe(c, color, part_az=20, low=26, target=1700, r=.0215):
    """Poni menyamping plus jurai di pipi, potongan terpisah di atas rambut yang sudah
    jadi. Jurainya yang bikin siluet depan kebaca rambut panjang yang diikat."""
    L = []
    for s in (1, -1):
        L.append(B.lock([c.scalp(s * 50, 26, .010), c.scalp(s * 59, 8, .017), c.scalp(s * 64, -12, .019), c.scalp(s * 64, -30, .018), c.scalp(s * 58, -42, .014)], .0185, .30, .8, n=12))
    for a1, e1 in [(-56, 8), (-46, 16), (-36, 0), (-25, 2), (-14, 4), (-3, 6), (8, 9), (22, 10), (36, 2), (48, 14), (57, 6)]:
        e = e1 if abs(a1) > 40 else low + e1
        L.append(B.comb(c, (part_az, 66), (a1, e), r, .010, .016, .62, mid=((part_az + a1) / 2, 56)))
    return B.hair_piece(c, None, L, color, .020, .0058, target)


def hair_side(c, color="#2A211E", part=34, volume=.020, target=7000, hairline=None):
    """Belah pinggir rapi, jambulnya disisir melintang. Rambut orang kantor."""
    hl = hairline or [(0, 40), (22, 40), (40, 34), (54, 16), (68, -6), (80, -8), (90, 4), (104, 2), (120, -22), (142, -36), (180, -40)]
    hf = B.hairline_fn(hl)
    cap = B.scalp_cap(c, hl, .012, 5, lambda az, el, q: .010 * B.smooth(28, 65, el) * B.smooth(.12, .02, q[:, 0]))
    L = []
    for i, el in enumerate(np.linspace(38, 74, 7)):
        # Dari garis belah menyapu ke kanan; makin depan makin bervolume.
        v = volume * (1.25 - .09 * i)
        e1 = (-52 - i * 7, 20 + i * 1.5)
        L.append(B.comb(c, (part, el), e1, .030, v, .012 + .3 * v, .38, mid=(-6 - i * 5, el + 14)))
    for az in list(np.arange(46, 176, 14)) + list(np.arange(-172, -84, 14)):
        L.append(B.comb(c, (part if az > 0 else -120, 70), (az, float(hf(az)) + 2), .0185, .004, .007, .4, root=.5))
    return B.hair_piece(c, cap, L, color, .008, .0055, target)


def hair_curtain(c, color="#33261F", target=8000, part=6, length=0.0, seed=11, wave=.012):
    """Gondrong belah tengah yang jatuh di samping dahi. length menurunkan ujungnya."""
    rng = np.random.default_rng(seed)
    hl = [(0, 42), (18, 36), (36, 24), (54, 8), (72, -8), (92, -12), (110, -26), (140, -42), (180, -46)]
    hf = B.hairline_fn(hl)
    cap = B.scalp_cap(c, hl, .017, 6, lambda az, el, q: .010 * B.smooth(30, 70, el))
    L = []
    for az in np.linspace(-180, 169, 32):
        s = 1 if az > part else -1
        front = B.smooth(75, 25, abs(az))
        end = (az + s * 13 * front, float(hf(az)) - 7 * (1 - front) + 1 + rng.uniform(-2, 2) - length)
        L.append(B.comb(c, (part + s * 6 + .25 * az, 76), end, .0255 * rng.uniform(.95, 1.10), .012 + .016 * front, .013, .58,
                        mid=(az * .72 + rng.uniform(-4, 4), 48 + 12 * front)))
    for s in (1, -1):
        for d, r in ((0, .027), (9, .024)):
            L.append(B.comb(c, (part + s * 5, 58 + d), (s * (44 + d), 6 + d * .5), r, .024, .016, .30, mid=(s * (22 + d), 50)))
    return B.hair_piece(c, cap, L, color, .017, .0055, target)


def hair_low_bun(c, color, el=6, bun_r=.066, target=5600, hairline=None, wisps=True, tie=None):
    """Sanggul rendah di tengkuk. Alur sisirnya halus: kalau dalam, siluet depannya
    jadi bergerigi seperti roda gigi."""
    hl = hairline or [(0, 40), (22, 38), (44, 27), (60, 10), (72, -4), (82, -4), (92, 4), (106, 0), (122, -24), (145, -40), (180, -44)]
    hf = B.hairline_fn(hl)
    cap = B.scalp_cap(c, hl, .019, 6)
    c0 = c.scalp(180, el, .012)
    nrm = (c0 - B.SCALP_O) / np.linalg.norm(c0 - B.SCALP_O)
    ctr, L = c0 + nrm * bun_r * .62, []
    for az in np.linspace(-172, 172, 30):
        s, pts = c.scalp(az, float(hf(az)) + 3, .004), []
        for t in np.linspace(0, 1, 8):
            d = s + (c0 - s) * t - B.SCALP_O + np.array([0, 0, .10 * math.sin(math.pi * t) * B.smooth(100, 30, abs(az))])
            pts.append(c.scalp(math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), .008))
        L.append(B.lock(pts, .0165, .6, .6, n=10))
    R = np.array(B.Vector((0, 0, 1)).rotation_difference(B.Vector(nrm)).to_matrix())
    for i in range(4):
        pts = []
        for t in np.linspace(0, 1, 9):
            a, lat = i * np.pi / 2 + t * 3.6, -.7 + 1.9 * t
            rr = bun_r * .74 * math.cos(lat * .8)
            pts.append(ctr + R @ np.array([rr * math.cos(a), rr * math.sin(a), bun_r * .66 * math.sin(lat * .95)]))
        L.append(B.lock(pts, bun_r * .42, .5, .7, n=12))
    L.append(B.ell(ctr, (bun_r * .85,) * 3))
    if wisps:
        for s in (1, -1):
            L.append(B.lock([c.scalp(s * 56, 14, .008), c.scalp(s * 63, 0, .013), c.scalp(s * 66, -14, .012), c.scalp(s * 62, -28, .016)], .0110, .25, .8))
    out = B.hair_piece(c, cap, L, color, .009, .0054, target, hi=(.33, .40, 1.72))
    if tie:
        a = np.arange(14) * 2 * np.pi / 14
        out.append(B.tube_piece([ctr - nrm * bun_r * .45 + R @ np.array([bun_r * .86 * math.cos(t), bun_r * .86 * math.sin(t), 0]) for t in a], .0085, B.cloth(tie), "head", closed=True))
    return out


def two_block(c, color="#4A2F20", side="#2E2420", target=6200, seed=9):
    """Samping cepak, atasnya jabrik tebal. Potongan remaja."""
    top = [(0, 34), (25, 32), (44, 27), (58, 24), (75, 26), (92, 28), (118, 24), (150, 16), (180, 12)]
    return buzz(c, side, thick=.010, target=2600) + B.hair_short(c, color, seed, 1.45, target, top, part=.8, n=130)


# ---------------------------------------------------------------- topi

def cap_hat(c, color, brim=None, edge=1.352, slope=.20, badge=None, target=2300, puff=.0):
    """Topi bisbol membulat, dipakai di atas buzz()."""
    m, mb = B.cloth(color), B.cloth(brim or color)
    line = lambda P: edge - slope * P[:, 1]

    def crown(P):
        d = B.smin(c.skull(P) - .029, B.ell((0, -.05, 1.42), (.215, .20, .155 + puff))(P), .05)
        q = P - B.SCALP_O
        az = np.arctan2(q[:, 0], -q[:, 1] + .01)
        seam = np.abs(((az / (np.pi / 3)) % 1) - .5) * np.hypot(q[:, 0], q[:, 1])
        return d + .0022 * B.bump(seam, 0, .006)
    f = lambda P: B.smax(crown(P), line(P) - P[:, 2], .010)
    p = B.sdf_piece(f, (-.33, -.34, 1.24), (.33, .32, 1.66), m, .0062, target, "head")
    out = [B.cull(p, lambda P: c.skull(P) - .016, .0)]

    def visor(P):
        x, y, z = P.T
        zs = edge + slope * .235 + .006 + .10 * (y + .235) - 1.5 * x * x
        plan = (np.sqrt((x / .172) ** 2 + ((y + .185) / .205) ** 2) - 1) * .17
        return B.smax(B.smax(np.abs(z - zs) - .0062, plan, .006), y + .10, .01)
    v = B.sdf_piece(visor, (-.20, -.42, 1.29), (.20, -.08, 1.45), mb, .0058, 900, "head")
    out.append(B.cull(v, lambda P: c.skull(P) - .012, .0))
    out.append(B.ball_piece(c.scalp(0, 90, .031 + puff), (.026, .026, .014), mb, "head", 1))
    if badge:
        a = c.scalp(0, 41, .0)
        a = B.snap_to(crown, [a + [0, -.03, 0]], .001)[0]
        out.append(B.ball_piece(a, (.058, .016, .050), badge, "head", 2))
    return out


def peaked_cap(c, color="#34435E", band="#26324A", visor="#2B2A30", gold=None):
    """Topi pet satpam: pita, tajuk melebar, lidah pendek mengilap, lencana."""
    gold = gold or B.cmat("metal_gold", "#D9A441", .35)
    m, mb, mv = B.cloth(color), B.cloth(band), B.cmat("metal_visor", visor, .35)
    w = c.F.width

    def tilt(P):
        Q = P.copy()
        Q[:, 2] = P[:, 2] + .17 * P[:, 1]
        return Q
    keys = [(1.36, .254 * w, .252, -.008), (1.430, .256 * w, .254, -.008), (1.462, .285 * w, .282, -.010), (1.505, .316 * w, .312, -.012), (1.530, .312 * w, .308, -.012)]
    side = B.loft(keys, 2.1)
    dome = B.ell((0, -.012, 1.452), (.33 * w, .326, .165))
    top = lambda P: B.smax(B.smax(side(P), dome(P), .035), 1.435 - P[:, 2], .012)
    ring = B.loft([(1.30, .247 * w, .247, -.008), (1.47, .252 * w, .250, -.008)], 2.1)
    bnd = lambda P: B.smax(B.smax(ring(P), 1.378 - P[:, 2], .010), P[:, 2] - 1.452, .010)
    lo, hi = (-.36, -.36, 1.29), (.36, .34, 1.72)
    hid = lambda P: c.skull(P) - .014
    out = [B.cull(B.sdf_piece(lambda P: top(tilt(P)), lo, hi, m, .0068, 2300, "head"), hid, 0),
           B.cull(B.sdf_piece(lambda P: bnd(tilt(P)), lo, hi, mb, .0060, 1500, "head"), hid, 0)]

    def vis(P):
        x, y, z = P.T
        zs = 1.424 + .42 * (y + .235) - 1.7 * x * x
        plan = (np.sqrt((x / .165) ** 2 + ((y + .185) / .158) ** 2) - 1) * .15
        return B.smax(B.smax(np.abs(z - zs) - .0060, plan, .006), y + .12, .01)
    out.append(B.cull(B.sdf_piece(vis, (-.20, -.38, 1.28), (.20, -.08, 1.47), mv, .0056, 900, "head"), lambda P: c.skull(P) - .01, 0))
    f = lambda P: ring(tilt(P))
    cord = B.snap_to(f, [(x, -.26, 1.428 - .35 * abs(x) ** 1.6) for x in (-.15, -.10, -.05, 0, .05, .10, .15)], .004)
    out.append(B.tube_piece(cord, .0062, gold, "head", 6))
    b = B.snap_to(lambda P: side(tilt(P)), [(0, -.29, 1.525)], .002)[0]
    out += [B.ball_piece(b, (.052, .018, .056), gold, "head", 2), B.ball_piece(b + [0, -.007, 0], (.026, .014, .028), mb, "head", 1)]
    return out


# ---------------------------------------------------------------- tempelan baju

def label(name, png):
    """Material gambar dari berkas PNG yang sudah ada di pustaka properti."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    im = bpy.data.images.load(str(png))
    im.pack()
    return B.cmat(name, "#FFFFFF", .8, im)


def patch(f, center, w, h, mat, lift=.004, back=False, weight="chest", nx=7, nz=5, crop=(0, 0, 1, 1)):
    """Tempelan kotak yang mengikuti lengkung baju: logo, nama dada, emblem."""
    s = -1 if back else 1
    u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, nz))
    P = np.stack([center[0] + s * (u.ravel() - .5) * w, np.full(nx * nz, .3 * -s), center[2] + (v.ravel() - .5) * h], 1)
    for _ in range(60):
        P[:, 1] += s * np.clip(f(P) - lift, -.03, .03) * .8
    F, uv = [], np.stack([crop[0] + u.ravel() * (crop[2] - crop[0]), crop[1] + v.ravel() * (crop[3] - crop[1])], 1)
    for j in range(nz - 1):
        for i in range(nx - 1):
            a = j * nx + i
            F += [[a, a + 1, a + nx + 1], [a, a + nx + 1, a + nx]]
    F = np.array(F)
    return B.Piece(P, F, mat, weight=weight, uv=uv[F])


def slab(f, center, w, h, mat, th=.005, weight="chest", r=.008, target=260):
    """Lempeng kain bersudut bulat di atas baju: tutup saku, papan nama."""
    def g(P):
        d = B.smax(np.abs(P[:, 0] - center[0]) - w / 2, np.abs(P[:, 2] - center[1]) - h / 2, r)
        return B.smax(B.smax(f(P) - th, d, .004), P[:, 1], .01)
    y = B.snap_to(f, [(center[0], -.2, center[1])])[0][1]
    p = B.sdf_piece(g, (center[0] - w / 2 - .02, y - .05, center[1] - h / 2 - .02), (center[0] + w / 2 + .02, y + .05, center[1] + h / 2 + .02),
                    mat, .0045, target, weight)
    return B.cull(p, f, .002)


def towel(c, color="cream", stripe="#5E86A0", w=.036, front=.735):
    """Handuk kecil melingkar di leher, ujungnya jatuh di dada."""
    f, m, ms = c.top.f0, B.cloth(color, "towel"), B.cloth(stripe)
    half = [(.086, -.20, front), (.090, -.18, front + .08), (.098, -.13, .900), (.108, -.06, .965), (.100, .03, .990), (.055, .09, .990)]
    L = half + [(0, .115, .985)] + [(-x, y, z + (.045 if i == 0 else .02 if i == 1 else 0)) for i, (x, y, z) in reversed(list(enumerate(half)))]
    ws = [w, w, w * .98, w * .85, w * .8, w * .85, w * .9, w * .85, w * .8, w * .85, w * .98, w, w]
    out = [B.strap_piece(f, L, ws, m, .0095, .010, "chest", n=100)]
    for s, z in ((1, front + .018), (-1, front + .063)):
        out.append(B.strap_piece(f, [(s * .087, -.2, z), (s * .088, -.2, z + .012), (s * .089, -.2, z + .024)], w * 1.02, ms, .0105, .010, "chest", n=16))
    return out


def tie(c, color="#7A3B46"):
    f, m = c.top.f0, B.cloth(color)
    top = B.rim(f, *c.top.neck)[0]
    z0 = top[2] - .012
    zs = np.linspace(z0, .585, 8)
    pts = [c.top.front(0, z) for z in zs]
    k = B.snap_to(f, [c.top.front(0, z0)], .010)[0]
    return [B.strap_piece(f, pts, [.013, .016, .020, .023, .026, .028, .027, .004], m, .0045, .0065, "body", n=40),
            B.sdf_piece(B.ell(k, (.021, .013, .018)), k - .04, k + .04, m, .0045, 260, "chest")]


def belt(c, z=.572, color="ink", buckle=None, w=.0165):
    """Ikat pinggang di garis bawah kemeja, jadi kemejanya kebaca dimasukkan."""
    f = c.top.torso
    a = np.arange(28) * 2 * np.pi / 28
    ring = np.stack([np.sin(a) * .19, -np.cos(a) * .15, np.full(28, z)], 1)
    out = [B.strap_piece(f, ring, w, B.cloth(color), .0075, .001, "body", closed=True, n=64)]
    if buckle:
        out.append(slab(lambda P: f(P) - .006, (0, z), .044, .036, buckle, .006, "body", .006, 200))
    return out


def lanyard(c, color="#B5483A", card="white", low=.735):
    f = c.top.f0
    L = [(0, -.2, low), (.036, -.19, low + .06), (.072, -.16, .890), (.088, -.09, .955), (.084, .0, .985), (.050, .075, .992)]
    pts = L + [(0, .095, .985)] + [(-x, y, z) for x, y, z in L[:0:-1]] + [(-.001, -.2, low)]
    y = c.top.front(0, low - .03)[1] - .008
    out = [B.strap_piece(f, pts, .0062, B.cloth(color), .0028, .006, "chest", n=90)]
    out.append(B.sdf_piece(B.rbox((0, y, low - .035), (.027, .0045, .036), .004), (-.05, y - .03, low - .09), (.05, y + .03, low + .02), B.cloth(card), .0046, 260, "chest"))
    out.append(B.sdf_piece(B.rbox((0, y - .004, low - .028), (.013, .003, .014), .003), (-.03, y - .03, low - .06), (.03, y + .03, low), B.cloth("#5E86A0"), .0045, 90, "chest"))
    return out


def vest(c, color="teal", trim="red", gap=.032, grow=.011, hem=None, target=4400):
    """Rompi terbuka di atas kaus terakhir, bisbannya beda warna."""
    t = c.top
    base = t.torso_only
    hem = hem or t.hem - .004
    b = c.b
    slot = lambda P: np.maximum(np.abs(P[:, 0]) - gap * np.interp(P[:, 2], [.5, .72, .96], [.9, 1.0, 1.7]), P[:, 1] + .02)
    hole = B._neck_hole(-.012, b.neck + .034, b.neck + .038)
    sx = b.chest_w + .022

    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        d = B.smax(base(P) - grow, hem - z, .008)
        arm = np.sqrt(((x - sx - .012) / .050) ** 2 + ((z - .905) / .095) ** 2) - 1
        d = B.smax(d, -arm * .05, .006)
        d = B.smax(d, np.where(z > .84, x - sx + .02, -.1), .006)
        return B.smax(B.smax(d, -slot(P), .007), -hole(P), .008)
    m, mt = B.cloth(color), B.cloth(trim)
    p = B.sdf_piece(f, (-t.wide - .05, -t.deep - .02, hem - .02), (t.wide + .05, t.deep + .03, 1.04), m, .0060, target)
    out = [B.cull(p, base, .001)]
    for s in (1, -1):
        zs = np.linspace(.915, hem + .008, 9)
        g = lambda z: gap * float(np.interp(z, [.5, .72, .96], [.9, 1.0, 1.7])) + .006
        out.append(B.strap_piece(lambda P: base(P) - grow, [(s * g(z), -.2, z) for z in zs], .0070, mt, .0036, .0005, "body", n=30))
    return out


def flats(c, color="#4A3640", sole="ink", h=.016):
    """Sepatu datar perempuan. Punggung kakinya kelihatan, jadi add_skin(foot="shod")."""
    c.lift = h
    m, ms = B.cloth(color), B.cloth(sole)
    ft = B.foot_sdf(h)
    so = B._sole(.004)
    s = B.sdf_piece(lambda P: B.smax(so(P), np.abs(P[:, 2] - h / 2) - h / 2, .007), (.03, -.20, -.01), (.17, .10, h + .02), ms, .005, 420)
    toe = B.ell((.1015, -.112, h + .016), (.047, .050, .030))
    shell = lambda P: B.smin(ft(P) - .007, toe(P), .012)
    opening = B.ell((.0985, -.022, h + .068), (.034, .066, .046))
    g = lambda P: B.smax(B.smax(B.smax(shell(P), h * .4 - P[:, 2], .005), P[:, 2] - h - .052, .006), -opening(P), .006)
    out = [s, B.cull(B.sdf_piece(g, (.03, -.20, .0), (.17, .10, .14), m, .0046, 1100), ft, .003)]
    return out + [p.mirrored() for p in out]


def socks(c, color="cream", top=.155):
    """Kaus kaki tebal, dipakai dengan sandal selop."""
    h, m = c.lift, B.cloth(color)
    ft = B.foot_sdf(h)
    leg = B.leg_sdf(c.b, .006, min(top + .1, .5), .075)
    toe = B.ell((.103, -.112, h + .020), (.043, .046, .026))
    f = lambda P: B.smax(B.smin(B.smin(leg(P), ft(P) - .004, .035), toe(P), .02) + .0009 * np.cos(P[:, 2] * 330) * B.smooth(top - .05, top - .03, P[:, 2]), P[:, 2] - top, .008)
    p = B.sdf_piece(f, (.02, -.19, h - .01), (.18, .12, top + .02), m, .0052, 1700)
    return [p, p.mirrored()]


def headphones(c, color="#D9773F", pad="ink"):
    """Headphone nongkrong di leher."""
    f, m, mp = c.top.f0, B.cmat("metal_headphone", color, .5), B.cloth(pad)
    band = [(.112, -.070, .990), (.128, -.010, 1.008), (.106, .070, 1.014), (.0, .122, 1.012), (-.106, .070, 1.014), (-.128, -.010, 1.008), (-.112, -.070, .990)]
    out = [B.tube_piece(band, .0095, m, "chest", 8)]
    for s in (1, -1):
        q = B.snap_to(f, [(s * .092, -.13, .925)], .012)[0]
        n = B.gradient(f, q[None], .006)[0]
        n /= np.linalg.norm(n)
        t = np.cross(n, [0, 0, 1.0])
        t /= np.linalg.norm(t)
        R = np.stack([t, np.cross(n, t), n], 1)
        out.append(B.sdf_piece(B.ell(q, (.037, .044, .014), R), q - .07, q + .07, mp, .0055, 330, "chest"))
        out.append(B.sdf_piece(B.ell(q + n * .012, (.032, .039, .016), R), q - .07, q + .07, m, .0055, 360, "chest"))
        out.append(B.tube_piece([q + n * .012 + [0, 0, .030], (s * .114, -.095, .972), band[0] if s > 0 else band[-1]], .0085, m, "chest", 8))
    return out


def sling_bag(c, color="#3F6B73", trim="ink"):
    """Tas selempang kecil di dada, talinya serong ke punggung."""
    t = c.top
    f, m, mt = t.torso_only, B.cloth(color), B.cloth(trim)
    y = t.front(.02, .74)[1]
    R = np.array(B.Quaternion((0, 1, 0), math.radians(-24)).to_matrix())
    o = np.array([.015, y - .024, .735])
    bag = B.rbox(o, (.078, .034, .046), .026, R)
    pk = lambda P: B.smax(B.rbox(o + [0, -.030, -.008], (.058, .018, .028), .015, R)(P), -(bag(P) + .008), .006)
    a = np.array([(.10, .72), (.15, .69)])
    loop = [(-.07, -.2, .795), (-.100, -.12, .905), (-.112, -.02, .972), (-.085, .07, .930), (-.02, .14, .840), (.07, .15, .750), (.145, .07, .690), (.150, -.03, .680), (.085, -.2, .700)]
    out = [B.sdf_piece(bag, o - .13, o + .13, m, .0062, 900, "chest"), B.cull(B.sdf_piece(pk, o - .12, o + .12, mt, .0056, 420, "chest"), bag, .002),
           B.strap_piece(f, loop, .0130, mt, .0050, .0065, "chest", n=80)]
    return out


def inner_tee(c, color, gap, grow=.0075):
    """Kaus dalam yang mengintip dari jaket terbuka. Bawaan jacket() lubang lehernya
    terlalu dalam buat dada tipis dan menyisakan celah kulit. Yang ini langsung
    ditebalkan dari badannya, jadi kulit dada pasti ketutup sampai pangkal leher."""
    t = c.top
    skin = B.loft(c.b.keys())

    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        d = B.smax(skin(P) - grow, z - .984 - .30 * y, .006)
        side = x - gap * 1.9 - .030 - .8 * np.clip(z - .87, 0, .2)
        d = B.smax(B.smax(d, side, .01), y - .01 - 1.5 * np.clip(z - .90, 0, .1), .01)
        return B.smax(d, t.hem - .012 - z, .01)
    return [B.sdf_piece(f, (-.20, -t.deep, t.hem - .04), (.20, .16, 1.04), B.cloth(color), .0062, 1700)]


def pencil_skirt(c, color, waist=.64, hem=.225, ease=.013, target=3000):
    """Rok span. Depannya sengaja cukup longgar buat lutut, belakangnya ikut paha."""
    b = c.b
    ks = [k for k in b.keys(ease) if k[0] >= .53]
    _, w0, d0, y0 = ks[0]
    ks += [(.42, w0 + .010, d0 - .002, y0 + .002), (.32, w0 + .018, d0 - .008, y0 + .001), (hem - .06, w0 + .016, d0 - .012, y0)]
    o, i = B.loft(ks, 2.7), B.loft([(z, w - .013, d - .013, y) for z, w, d, y in ks], 2.7)

    def f(P):
        z = P[:, 2]
        d = B.smax(B.smax(o(P), hem - z, .010), z - waist, .012)
        return B.smax(d, -B.smax(i(P), z - hem - .06, .01), .007)
    R = b.hip_w + .05
    c.bottom_f = o
    return [B.sdf_piece(B.tuck(c, f), (-R, -R, hem - .02), (R, R, waist + .02), B.cloth(color), .0064, target, "skirt")]


def flip_flops(c, color="#B5483A", sole="cream", h=.020):
    """Sandal jepit. Talinya pita pipih tebal di atas punggung kaki, bukan pipa tipis
    yang gampang tenggelam waktu segitiganya dikurangi."""
    out = B.sandals(c, color, sole, "slide", h)
    half = len(out) // 2
    ft, m = B.foot_sdf(h), B.cloth(color)
    P = [out[0]]
    for e in ((.056, -.022), (.142, -.022)):
        L = [(.0905, -.128, h + .040), (.094 + (e[0] - .099) * .35, -.100, h + .07), (.097 + (e[0] - .099) * .75, -.060, h + .07), (e[0], e[1], h + .022)]
        P.append(B.strap_piece(ft, L, [.0070, .0085, .0095, .0095], m, .0055, .0035, "body", n=30))
    return P + [p.mirrored() for p in P]


def waist_bag(c, color="#4A3F3A", z=.560):
    """Tas pinggang tempat uang kembalian."""
    f = c.top.torso
    a = np.arange(28) * 2 * np.pi / 28
    ring = np.stack([np.sin(a) * .20, -np.cos(a) * .17, z + .012 * np.cos(a)], 1)
    m = B.cloth(color)
    y = B.snap_to(f, [(.03, -.2, z)])[0][1]
    bag = B.rbox((.03, y - .016, z), (.072, .030, .042), .024)
    zip_ = B.snap_to(bag, [(x, y - .06, z + .020) for x in (-.022, .005, .03, .055, .082)], .001)
    return [B.strap_piece(f, ring, .0120, m, .0050, .005, "body", closed=True, n=64), B.sdf_piece(bag, (-.08, y - .08, z - .07), (.14, y + .05, z + .07), m, .0062, 700, "hips"),
            B.tube_piece(zip_, .0034, B.cmat("metal_zip", "#9DA0A0", .45), "hips", 6)]


def epaulettes(c, color="#26324A", stud=None):
    out = []
    f = c.top.f0
    for s in (1, -1):
        out.append(B.strap_piece(f, [(s * .100, 0, 1.0), (s * .130, 0, .99), (s * .165, 0, .98), (s * .190, 0, .96)], [.019, .020, .021, .020], B.cloth(color), .0040, .003, "body", n=22))
        if stud:
            out.append(B.ball_piece(B.snap_to(f, [(s * .112, 0, 1.0)], .007)[0], (.012, .012, .010), stud, "chest", 1))
    return out


def whistle_cord(c, color="mustard"):
    """Tali peluit melingkar di bahu kiri sampai saku."""
    f, m = c.top.f0, B.cloth(color)
    a = B.snap_to(f, [(.128, .02, .98), (.125, -.06, .955), (.118, -.13, .890), (.095, -.15, .835), (.068, -.16, .822)], .005)
    b = B.snap_to(f, [(.128, .02, .98), (.142, -.07, .935), (.130, -.13, .860), (.098, -.15, .812), (.068, -.16, .822)], .005)
    return [B.tube_piece(a, .0044, m, "body", 6), B.tube_piece(b, .0044, m, "body", 6)]


def helmet_prop(c, name="helm_ojol"):
    """Helm GASIN dari pustaka properti, jadi node prop_helmet yang ikut tulang kepala.
    Origin helm = tengah kepala, dinaikkan sedikit supaya pas di tempurung."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(clay.GLB / "props" / f"{name}.glb"))
    new = [o for o in bpy.data.objects if o not in before]
    for o in [o for o in new if o.type == "MESH"]:
        me = o.data
        me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        V = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3] + np.array([0, -.004, 1.292])
        uv = np.array([d.uv for d in me.uv_layers.active.data]) if me.uv_layers.active else np.zeros((len(me.loops), 2))
        T = np.array([t.vertices for t in me.loop_triangles])
        L = np.array([t.loops for t in me.loop_triangles])
        mi = np.array([t.material_index for t in me.loop_triangles])
        N = np.zeros_like(V)
        for lp, n in zip(me.loops, me.corner_normals):
            N[lp.vertex_index] += np.array(n.vector) @ M[:3, :3].T
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        for k, m in enumerate(me.materials):
            F = T[mi == k]
            if not len(F):
                continue
            used, inv = np.unique(F, return_inverse=True)
            c.add("prop_helmet", B.Piece(V[used], inv.reshape(-1, 3), m, N[used], weight="head", uv=uv[L[mi == k]]))
    for o in new:
        bpy.data.objects.remove(o)
