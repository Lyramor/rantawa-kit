"""Tambahan untuk penghuni kos: kacamata, kumis, kerutan, rambut khusus, tas, badge.

Dipisah dari lib/body.py karena berkas itu dipakai agent lain bersamaan. Semua
yang nempel di muka (kumis, kerutan) ikut morph lewat `face_rider`, jadi waktu
mulut kebuka kumisnya ikut terangkat, bukan diam di tempat.
"""
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import body as B
import bpy
import clay
import numpy as np

TEX = clay.ROOT / "resource" / "blender" / "props" / "tex"


# ---------------------------------------------------------------- muka

class CastFaceMesh(B.FaceMesh):
    """Muka yang boleh tidak simetris: alis sebelah naik, senyum miring. Watak
    paling cepat kebaca dari situ, bahkan waktu orangnya diam."""

    def _outline(self, st, d, grow=1.0):
        x, z = super()._outline(st, d, grow)
        s = np.sin(self.tm)
        # Cincin kulit di bawah bibir dijarangkan. Aslinya terlalu rapat: waktu
        # mulut menganga, bibir bawah melewati kulit di bawahnya dan melipat.
        h = self.F.lip_h
        z = z - np.interp(d, [2.3 * h, .0135, .022, .033], [0, .0105, .0150, .0140]) * np.clip(-s, 0, 1) ** .7
        return x, z + getattr(self.F, "skew", 0) * np.clip(x / self.F.mouth_w, -1.2, 1.2)

    def _scatter(self):
        P, F = super()._scatter(), self.F
        # Mulut yang tersenyum sudutnya lebih tinggi, jadi daerah kosongnya ikut
        # melengkung. Titik yang terlalu dekat cincin bikin keriput waktu tertawa.
        u = P[:, 0] / F.mouth_w
        z = P[:, 2] - F.mouth_z - F.mouth_curve * np.clip(np.abs(u), 0, 1.12) ** 1.7 - getattr(F, "skew", 0) * np.clip(u, -1.2, 1.2)
        r = np.hypot(P[:, 0] / (F.mouth_w + .046), z / np.where(z > 0, .048, .061))
        return P[~((r < 1) & (P[:, 1] < -.05))]

    def shape(self, st):
        # jaw_amt < 1 untuk yang berkerudung: dagu yang turun penuh menembus kain.
        return super().shape({**st, "jaw": st.get("jaw", 0) * getattr(self.F, "jaw_amt", 1)})

    def _brows(self, st):
        a = super()._brows(st)
        lift = getattr(self.F, "brow_lift", 0)
        if lift:
            n = len(a) // 2
            a[:n] = super()._brows({**st, "b": st.get("b", 0) + lift, "bmid": st.get("bmid", 0) + lift * .35})[:n]
        return a


_skull0, _eye0 = B.skull_sdf, B.EYE.copy()


def _skull(F):
    """Tempurung plus tulang pelipis. Tanpa ini kepala sempit kehilangan tempat buat
    matanya: dilihat dari tiga perempat, mata yang jauh nongol di luar pipi."""
    sk, t = _skull0(F), getattr(F, "temple", None)
    if not t:
        return sk
    tp = B.both(B.ell(t[0], t[1]))
    return lambda P: B.smin(sk(P), tp(P), .060)


def add_face(c, F, skew=0.0, brow_lift=0.0, lash="#2A211E", jaw_amt=1.0, eye_shift=(0, 0, 0), temple=None):
    # Geometri mata boleh geser beberapa mili, tulang eye_* tetap di tempatnya.
    B.EYE = _eye0 + np.array(eye_shift, float)
    F.temple = temple
    B.skull_sdf = _skull
    F.skew, F.brow_lift, F.jaw_amt = skew, brow_lift, jaw_amt
    B.FaceMesh = CastFaceMesh
    c.add_face(F)
    # Aslinya bulu mata ikut warna alis; alis putih jadi bikin matanya kosong.
    c.nodes["face"][2].mat = B.cmat("hair_lash", lash, .7)
    c.face_parts = 4   # kulit, alis, bulu mata, mulut: semuanya sudah punya morph


def face_rider(c, piece, sigma=.012, amount=1.0):
    """Tempelkan potongan ke mesh `face` dan turunkan gerak morph-nya dari kulit terdekat."""
    fm = c.face_mesh
    skin = c.nodes["face"][0].V
    ok = np.ones(len(skin), bool)
    lips = 2 * len(fm.RHO) * fm.NT
    for r in range(len(fm.MD)):
        # Bibir bawah nempel ke bibir atas waktu mingkem; kalau ikut dihitung,
        # kumisnya ketarik turun bersama rahang.
        ok[lips + r * fm.NM:lips + (r + 1) * fm.NM] = np.sin(fm.tm) > .05
    for s in (0, len(fm.RHO)):
        ok[s * fm.NT:(s + 1) * fm.NT] = False
    idx = np.nonzero(ok)[0]
    d2 = ((piece.V[:, None] - skin[idx][None]) ** 2).sum(-1)
    W = np.exp(-(d2 - d2.min(1)[:, None]) / (2 * sigma ** 2))
    W /= W.sum(1)[:, None]
    for k, d in c.morphs.items():
        c.morphs[k] = np.concatenate([d, amount * W @ d[:len(skin)][idx]])
    piece.weight = "head"
    c.nodes["face"].insert(c.face_parts, piece)
    c.face_parts += 1
    c.n_morph = len(c.morphs["smile"])


def crease(c, pts, r=.0022, color=None):
    """Kerutan: garis setengah tenggelam di kulit, warnanya kulit yang lebih gelap."""
    q = B.spline(np.array([(x, 0, z) for x, z in pts], float), 5)
    P = c.face_mesh._front(q[:, 0], q[:, 2], -r * .30)
    u = np.linspace(0, 1, len(P))
    p = B.tube_piece(P, r * (.25 + .75 * np.sin(np.pi * u) ** .7), B.cmat("skin_crease", color, .7), "head", 6)
    face_rider(c, p, .010)


def moustache_thin(c, color, half=.034, z=1.176, drop=.013, r=.0032):
    """Kumis tipis anak muda: dua lengkung kecil, ada celah di tengah."""
    for s in (1, -1):
        x = np.linspace(.0045, half, 5)
        u = (x - x[0]) / (x[-1] - x[0])
        P = c.face_mesh._front(s * x, z - drop * u ** 1.4, .0006)
        face_rider(c, B.tube_piece(P, r * (1 - .72 * u ** 1.5), B.cmat("hair_brow", color), "head", 6), .010)


def moustache_thick(c, color="#EFE8DC", z=1.186, half=.074, drop=.040, r=.0165):
    """Kumis tebal: helai gemuk disisir dari bawah hidung ke samping lalu turun."""
    locks = []
    for s in (1, -1):
        for i, (dz, L, k) in enumerate(((.005, 1.0, .92), (-.007, 1.02, .86), (-.018, .90, .82), (-.028, .62, .78))):
            u = np.linspace(0, 1, 6)
            x = s * (.004 + half * L * u)
            zz = z + dz - drop * L * u ** 1.9 + .004 * np.sin(np.pi * u)
            P = c.face_mesh._front(x, zz, .0055 + .0035 * np.sin(np.pi * np.clip(u * .8 + .15, 0, 1)) - .0012 * (i % 2))
            locks.append(B.lock(P, r * k, .34, .75, n=14))
    f = lambda P: _soft(locks, P, .0028)
    y = c.face_point(0, z)[1]
    p = B.sdf_piece(f, (-half - .03, y - .06, z - drop - .05), (half + .03, y + .10, z + .035), B.hair_mat(color), .0040, 2600, "head", relax=2)
    p.C = B.ao(f, p.V, p.N, .75, (.62, .56, .54))
    p = B.cull(p, c.face_mesh.f, .002)
    face_rider(c, p, .016, .85)


def _soft(fs, P, k):
    d = fs[0](P)
    for g in fs[1:]:
        d = B.smin(d, g(P), k)
    return d


def glasses(c, color="#3E343A", rx=.0600, rz=.0565, r=.0031, cz=-.002, wrap=.16):
    """Kacamata bulat tipis. Bingkai duduk di depan titik termaju kelopak dan bulu
    mata dari SEMUA ekspresi, jadi tidak pernah memotong mata. Ikut tulang head."""
    m = B.cmat("metal_glasses", color, .45)
    ctr = B.EYE + [0, 0, cz]
    pts = []
    fm = c.face_mesh
    for st in [{}, *B.STATES.values(), {**B.STATES["surprised"], "b": .05}, {**B.STATES["angry"], "blink_L": 1}]:
        s = fm.shape(st)
        pts += [s["skin"], s["lash"], s["brows"]]
    P = np.concatenate(pts)
    P = P[P[:, 0] > 0]
    inside = ((P[:, 0] - ctr[0]) / (rx + r)) ** 2 + ((P[:, 2] - ctr[2]) / (rz + r)) ** 2 < 1
    # Hidung tidak dihitung: bingkainya memang duduk di situ.
    inside &= P[:, 0] > .040
    y0 = (P[inside][:, 1] - wrap * (P[inside][:, 0] - ctr[0])).min() - r - .0022
    plane = lambda x: y0 + wrap * (x - ctr[0])
    a = np.arange(10) * 2 * np.pi / 10
    out = []
    ring = np.stack([ctr[0] + rx * np.cos(a), plane(ctr[0] + rx * np.cos(a)), ctr[2] + rz * np.sin(a)], 1)
    p = B.tube_piece(ring, r, m, "head", 8, closed=True)
    out += [p, p.mirrored()]
    xb = ctr[0] - rx
    t = np.linspace(-1, 1, 4)
    out.append(B.tube_piece(np.stack([t * xb, plane(xb) - .004 * (1 - t ** 2), ctr[2] + .012 + .010 * (1 - t ** 2)], 1), r * 1.05, m, "head", 8))
    # Gagang: dari engsel ke telinga, didorong keluar kalau menyentuh pelipis.
    x1 = ctr[0] + rx * .97
    A = np.array([x1, plane(x1), ctr[2] + .014])
    E = np.array([.243 * c.F.width, .010, 1.262])
    q = np.stack([A + (E - A) * u for u in np.linspace(0, 1, 6)] + [E + [-.004, .022, -.016]])
    for _ in range(12):
        d = c.face_mesh.f(q)
        q[1:, 0] += np.clip(.006 - d[1:], 0, .02)
    p = B.tube_piece(q, r * .95, m, "head", 7)
    hinge = B.ball_piece(A, (.010, .008, .011), m, "head", 1)
    out += [p, p.mirrored(), hinge, hinge.mirrored()]
    # Bantalan hidung kecil supaya bingkainya kelihatan ditopang.
    for s in (1, -1):
        n0 = np.array([s * (xb + .003), plane(xb) + .001, ctr[2] - .014])
        n1 = c.face_point(s * .022, ctr[2] - .020, .001)
        out.append(B.tube_piece([n0, (n0 + n1) / 2 + [0, 0, .004], n1], [.0016, .0016, .0026], m, "head", 6))
    return out


# ---------------------------------------------------------------- rambut

def hair_spiky(c, color, seed=5, target=8600, hairline=None, height=1.0):
    """Jigrak: samping cepak, atasnya jumput gemuk yang berdiri dan condong ke depan.
    Jumputnya sengaja saling menindih; kalau renggang kelihatannya jadi gimbal."""
    rng = np.random.default_rng(seed)
    hl = np.array(sorted(hairline or [(0, 44), (20, 42), (40, 33), (56, 15), (68, -6), (79, -9), (90, 4), (104, 2), (118, -20), (140, -34), (180, -38)]), float)
    fade = lambda az, el, q: .016 * B.smooth(24, 62, el) + .0012 * np.sin(az * 1.3 + el * .5)
    cap = B.scalp_cap(c, hl, .010, 4, fade)
    locks = []
    # Baris dari belakang ke depan di bagian atas kepala.
    rows = [(.150, 5, .15), (.095, 6, .30), (.035, 7, .45), (-.025, 7, .65), (-.080, 7, .85), (-.128, 6, 1.0)]
    for y, m, fwd in rows:
        for i in range(m):
            u = (i + .5) / m * 2 - 1
            x = u * .150 * (1 - .25 * max(0, y / .15)) + rng.uniform(-.008, .008)
            d0 = np.array([x, y + rng.uniform(-.010, .010), .20])
            az, el = math.degrees(math.atan2(d0[0], -d0[1])), math.degrees(math.atan2(d0[2], math.hypot(d0[0], d0[1])))
            q = c.scalp(az, el, -.004)
            d = np.array([x * 2.6, .30 - 1.0 * fwd, 1.0]) + rng.uniform(-.13, .13, 3)
            d /= np.linalg.norm(d)
            L = (.062 + .040 * fwd) * height * (1 - .32 * u * u) * rng.uniform(.88, 1.14)
            tip = np.array([x * .25, -.022 * fwd, -.006]) + rng.uniform(-.006, .006, 3)
            locks.append(B.lock([q, q + d * L * .55, q + d * L + tip], .0345 * rng.uniform(.92, 1.08), .16, .95, n=9))
    # Baris depan tumbuh tepat dari garis rambut lalu naik, jadi jambulnya nyambung.
    for a in np.linspace(-44, 44, 8):
        e = float(B.hairline_fn(hl)(a))
        q, k = c.scalp(a, e + 7, -.002), 1 - abs(a) / 44
        d = np.array([a / 44 * .55, -.62, 1.0]) + rng.uniform(-.08, .08, 3)
        d /= np.linalg.norm(d)
        L = .060 + .036 * k ** .7
        locks.append(B.lock([q, q + d * L * .55, q + d * L + [0, -.010, .006]], .0290, .16, .95, n=9))
    return B.hair_piece(c, cap, locks, color, .012, .0052, target, hi=(.33, .33, 1.78))


def hair_bob_side(c, color, length=1.060, target=9600, seed=4, part=24):
    """Bob belah samping yang makin panjang ke depan. Poninya disapu ke satu sisi
    jadi alis dan kacamata tetap kelihatan. Tirai kiri dan kanan ikut spring."""
    rng = np.random.default_rng(seed)
    hl = [(0, 43), (30, 40), (50, 26), (66, 2), (90, -20), (120, -40), (180, -45)]
    top = B.scalp_cap(c, hl, .020, 6)
    k_ = [(length - .08, .200, .172, .028), (length + .01, .226, .196, .022), (1.13, .250, .224, .014), (1.22, .257, .242, .008), (1.32, .256, .250, .002), (1.42, .20, .20, 0)]
    curtain = B.loft(k_, 2.15)
    inner = B.loft([(z, w - .038, d - .038, y) for z, w, d, y in k_], 2.15)
    low = lambda P: length + .040 * B.smooth(-.08, .16, P[:, 1])

    def cap(P):
        x, y, z = P.T
        d = B.smax(curtain(P), z - 1.36, .05)
        d = B.smax(d, -(y + .118 + .20 * (z - 1.2)), .035)
        ph = np.arctan2(x, -y)
        d = B.smax(d, low(P) - z + .005 * np.sin(ph * 13 + 1), .016)
        d = B.smax(d, -B.smax(inner(P), z - 1.15, .02), .012)
        return B.smin(top(P), d, .03)
    locks = []
    for az in np.arange(72, 290, 10.0):
        a = az if az <= 180 else az - 360
        back = float(B.smooth(90, 170, np.array(abs(a))))
        pts = B._fall(c, a, 62, length + .012 + .040 * back + rng.uniform(.012, .018), .011, .010, .003, rng.uniform(0, 6), .026)
        locks.append(B.lock(pts, .0225, .6, .5, n=14))
    for az in np.arange(-176, 180, 14):
        if abs(az) > 64:
            locks.append(B.comb(c, (part, 80), (az, 28), .0200, .004, .011, .8))
    # Sapuan besar dari belahan ke pelipis kanan; ujungnya ngumpul di pelipis,
    # jadi tepi poninya satu lengkung bersih, bukan jari-jari.
    for e0, a1, e1, m, r in ((47, -66, -4, (-24, 41), .021), (53, -66, 4, (-24, 46), .024), (60, -66, 12, (-26, 51), .026), (68, -66, 20, (-28, 57), .026), (76, -68, 28, (-32, 63), .026)):
        locks.append(B.comb(c, (part, e0), (a1, e1), r, .010, .014, .40, mid=m))
    for e0, a1, e1, m, r in ((47, 68, -4, (50, 40), .018), (55, 68, 6, (52, 46), .021), (64, 68, 16, (54, 54), .022)):
        locks.append(B.comb(c, (part, e0), (a1, e1), r, .008, .010, .45, mid=m))
    out = B.hair_piece(c, cap, locks, color, .010, .0056, target, lo=(-.34, -.34, length - .05))
    for s, n in ((1, "L"), (-1, "R")):
        c.spring(f"spring_hair_{n}", "head", (s * .225, -.010, 1.215), (s * .215, -.010, length))
    c.spring("spring_hair_B", "head", (0, .215, 1.200), (0, .190, length + .04))

    def w(V):
        W = np.zeros((len(V), len(B.BONES)))
        t = B.smooth(1.235, 1.075, V[:, 2])
        a = np.abs(np.degrees(np.arctan2(V[:, 0], -V[:, 1])))
        back = B.smooth(105, 165, a)
        side = B.smooth(-.03, .03, V[:, 0])
        W[:, B.BI["head"]] = 1 - t
        W[:, B.BI["spring_hair_B"]] = t * back
        W[:, B.BI["spring_hair_L"]] = t * (1 - back) * side
        W[:, B.BI["spring_hair_R"]] = t * (1 - back) * (1 - side)
        return W
    out[0].weight = w
    return out


def peci(c, color="#2F2A2E", z0=1.408, z1=1.598, tilt=.10):
    """Peci beludru: elips tegak, atasnya datar dengan lipatan memanjang.
    Rambutnya pakai hair_under_peci dengan z0 dan tilt yang sama."""
    w = c.F.width
    body = B.loft([(1.34, .246 * w, .244, -.002), (1.42, .241 * w, .240, .0), (1.50, .229 * w, .228, .002), (1.62, .212 * w, .212, .004)], 2.15)

    def f(P):
        x, y, z = P.T
        lo = z0 + tilt * (-y)          # tepi depan sedikit lebih tinggi dari belakang
        hi = z1 + .25 * tilt * (-y) - .012 * B.bump(x, 0, .030) + .003 * B.bump(np.abs(x), .055, .03)
        d = B.smax(body(P), z - hi, .022)
        return B.smax(d, lo - z, .008)
    p = B.sdf_piece(f, (-.29, -.27, 1.34), (.29, .29, 1.67), B.cloth(color, None, .97), .0066, 2600, "head")
    band = lambda P: B.smax(B.smax(body(P) - .0036, z0 + tilt * -P[:, 1] - .001 - P[:, 2], .003), P[:, 2] - z0 - tilt * -P[:, 1] - .020, .006)
    q = B.cull(B.sdf_piece(band, (-.29, -.27, 1.34), (.29, .29, 1.48), B.cloth("#3B3439"), .0060, 1500, "head"), f, .001)
    q = B.cull(q, lambda P: c.skull(P) + .001, 0)
    return [B.cull(p, lambda P: c.skull(P) + .004, 0), q]


def hair_under_peci(c, color, z0=1.408, tilt=.10, target=4200, seed=8):
    """Rambut cepak beruban yang tersisa di bawah peci. Dipotong tepat di balik
    tepi peci, jadi tidak ada helai yang menembus kainnya."""
    rng = np.random.default_rng(seed)
    hl = np.array([(0, 62), (44, 50), (58, 26), (69, -3), (78, -11), (90, 3), (104, 2), (118, -20), (140, -33), (180, -37)], float)
    cap = B.scalp_cap(c, hl, .010, 4)
    locks = []
    for s in (1, -1):
        for az in np.arange(66, 181, 9.5):
            lim = float(B.hairline_fn(hl)(az))
            locks.append(B.comb(c, (s * (az - 5), 34), (s * (az + 5), lim + 3), .0155 * rng.uniform(.92, 1.08), .002, .003, .55, root=.8))
    f = lambda P: B.smax(_soft([cap, *locks], P, .007), P[:, 2] - z0 + tilt * P[:, 1] - .012, .004)
    p = B.sdf_piece(f, (-.30, -.30, 1.02), (.30, .30, 1.50), B.hair_mat(color), .0054, target, "head", relax=2)
    p.C = B.ao(f, p.V, p.N, .8, (.50, .46, .45))
    return [B.cull(p, lambda P: c.skull(P) + .002, 0)]


# ---------------------------------------------------------------- pakaian

def lap_weights(b, share=.30):
    """Bobot badan yang bagian depannya cuma sedikit ikut paha. Kalau ikut penuh,
    waktu duduk keliman depannya terlipat masuk ke perut dan sobek bergerigi."""
    def w(P):
        W = B.skin_weights(P, b, "body")
        legs = [B.BI[f"{n}_{q}"] for n in ("thigh", "shin", "foot", "toe") for q in "LR"]
        k = (share + (1 - share) * B.smooth(-.02, .07, P[:, 1]))[:, None]
        W[:, B.BI["hips"]] += (W[:, legs] * (1 - k)).sum(1)
        W[:, legs] *= k
        return W
    return w


def crew_tee(c, color="white", gap=.036, hem=.505):
    """Kaus di balik blazer dengan leher bulat yang nempel di pangkal leher.

    Kelimannya berhenti di atas lipatan paha dan cuma sedikit ikut paha. Dulu
    ujungnya setinggi keliman blazer dan ikut dua paha sekaligus, jadi waktu duduk
    dia ketarik jadi lidah putih di antara kaki.

    Lubang leher bawaan terlalu rendah buat dada kurus: kerahnya jadi melayang."""
    t, b = c.top, c.b
    ry = b.neck * .98 + .010
    hole = B._neck_hole(.0, b.neck + .012, ry, .90)
    s = lambda P: t.f0(P) + .0105
    f = lambda P: B.smax(B.smax(B.smax(B.smax(s(P), np.abs(P[:, 0]) - gap * 2.1 - .10 * B.smooth(.86, .97, P[:, 2]), .01), P[:, 1] - .03, .01),
                                hem - P[:, 2], .008), -hole(P), .006)
    m = B.cloth(color)
    ring = B.rim(s, .0, b.neck + .012, ry)
    ring[:, 2] -= .005

    return [B.sdf_piece(f, (-.20, -t.deep, hem - .03), (.20, .05, 1.06), m, .0058, 2000, lap_weights(b)),
            B.tube_piece(ring[::4], .0085, m, closed=True)]


def flat_nape(c, amount=.030):
    """Belakang kepala dikempiskan untuk yang berkerudung. Kepala bawaan bulat penuh
    ke belakang; ditambah kain jadinya kayak helm."""
    c.nape = lambda P: amount * B.smooth(.0, .17, P[:, 1])
    V = c.nodes["face"][0].V
    V[:, 1] -= c.nape(V) * 1.12


def hijab_sport_drape(c, color, over, window=(.170, 1.236, .172), front=.176, back=.088, side=.208, target=9000):
    """Kerudung olahraga yang tetap kebaca kain: cara jatuhnya meniru
    B.hijab_draped (gulungan di bawah dagu, bukaan lembut tanpa pipa), tapi
    ujungnya pendek supaya jaket dan tali tas tetap kelihatan.

    `over` = potongan jaket di bawahnya, yang ketutup dibuang."""
    b, cov0 = c.b, B._cover(c)
    cov = lambda P: cov0(P + np.stack([0 * P[:, 0], c.nape(P), 0 * P[:, 0]], 1))
    e = .043
    ks = [(z, w + .004, d, y) for z, w, d, y in b.keys(e) if z < .94]
    ks += [(.985, .158, .142, .0), (1.03, .162, .152, .002), (1.08, .180, .168, .002), (1.16, .190, .182, .0)]
    torso = B.loft(ks, 2.15)
    arm = B.both(B.arm_sdf(b, e - .010, -.1, .6))
    roll = B.path(B.spline([(.172, -.085, 1.150), (.135, -.140, 1.066), (.035, -.168, 1.010), (-.075, -.142, .975), (-.128, -.075, .955)], 14),
                  np.interp(np.linspace(0, 1, 14), [0, .3, .7, 1], [.010, .024, .026, .010]))
    roll2 = B.path(B.spline([(-.176, -.070, 1.140), (-.135, -.135, 1.056), (-.050, -.158, .985), (.040, -.150, .935), (.110, -.095, .915)], 14),
                   np.interp(np.linspace(0, 1, 14), [0, .3, .7, 1], [.010, .020, .021, .006]))

    def rho(P):
        """0 di leher, 1 tepat di tepi kain. Ujung depannya agak miring ke kiri."""
        x, y, z = P.T
        dn = front + (back - front) * B.smooth(-.05, .06, y)
        x = x - .016 * B.smooth(.0, -.08, y)
        x = x * B.smooth(1.075, .990, z)     # kepala tidak ikut kepotong
        return ((np.abs(x) / side) ** 2.2 + (np.maximum(.985 - z, 0) / dn) ** 2.2) ** (1 / 2.2)

    def pleats(P, shade=False):
        """Lipatan memancar dari tengkuk ke pipi dan pelipis: kain yang ditarik ke
        belakang lalu dikumpulkan di situ. shade=True: seberapa dalam lekuknya, 0..1."""
        x, y, z = P.T
        sd = B.smooth(.090, .175, np.abs(x))
        R = np.hypot(y - .15, z - 1.03)
        th = np.arctan2(z - 1.03, .15 - y)
        a = (.5 + .5 * np.cos(12 * th + .9 * np.sign(x) + 6 * R)) ** 1.5
        ka = sd * B.smooth(.05, .15, R) * B.smooth(1.46, 1.34, z) * B.smooth(-.20, -.13, y)
        bb = (.5 + .5 * np.cos(11 * np.arctan2(x, z - .98) + .8)) ** 1.5
        kb = B.smooth(.05, .15, y) * (1 - sd) * B.smooth(1.42, 1.18, z)
        return ka * (1 - a) + kb * (1 - bb) if shade else .0130 * ka * a + .0120 * kb * bb

    def outer(P):
        x, y, z = P.T
        r, ph = rho(P), np.arctan2(x, -y)
        d = B.smin(B.smax(torso(P), z - 1.13, .05), B.smax(arm(P), z - .99, .03), .07)
        d = d + B.smooth(.35, 1.0, r) * .0062 * np.cos(9 * ph + 1.3 * np.sin(2 * ph) + .7)
        # Kain di bawah dagu dilonggarkan supaya mulut boleh terbuka lebar.
        chin = B.smooth(.02, -.08, y) * B.smooth(1.15, 1.07, z)
        h = cov(P + np.stack([0 * x, .010 * chin, .017 * chin], 1)) - .0135
        h = h - pleats(P)
        # Puncak lembut di atas dahi dengan satu lipatan yang mundur ke ubun-ubun.
        f = B.smooth(-.05, -.15, y)
        h = h - f * (.013 * B.bump(x, 0, .075) * B.smooth(1.36, 1.41, z) + .006 * B.bump(z + .10 * np.abs(x), 1.425, .022)) + f * .004 * B.bump(z + .16 * np.abs(x), 1.462, .016)
        d = B.smin(d, h, .055)
        d = B.smin(B.smin(d, roll(P), .038), roll2(P), .034)
        # Kerut mengumpul di tengkuk.
        return d + .0040 * np.sin(z * 118 + 1.4 * np.cos(ph * 2)) * B.bump(z, 1.035, .045) * B.smooth(.0, .09, y)

    def body(P):
        o, r = outer(P), rho(P)
        d = B.smax(o - .0016 * B.bump(r, .955, .025), (r - 1) * .13, .008)
        return B.smax(d, -B.smax(o + .011, (.80 - r) * .13, .010), .006)
    w0 = B._face_window(*window, n=2.7)

    def win(P):
        # Menyempit ke dagu mengikuti muka, dan sedikit memuncak di tengah dahi.
        Q = P.copy()
        Q[:, 0] = P[:, 0] * (1 + .24 * B.smooth(1.24, 1.08, P[:, 2]))
        Q[:, 2] = P[:, 2] - .008 * B.bump(P[:, 0], 0, .07) * B.smooth(1.3, 1.38, P[:, 2])
        return w0(Q)
    f = lambda P: B.smax(body(P), -win(P), .012)
    p = B.sdf_piece(f, (-.33, -.33, .985 - front - .03), (.33, .29, 1.64), B.cloth(color), .0058, target, "body", ao_strength=.55)
    p.C = p.C * (1 - pleats(p.V, True)[:, None] ** 2 * np.array([.20, .24, .22]))
    p = B.cull(p, lambda P: cov(P) + .004, .0)
    for i, q in enumerate(over):
        q = over[i] = B.cull(q, lambda P: np.maximum((rho(P) - .84) * .13, .80 - P[:, 2]), .002)
        q.V = q.V - q.N * (.010 * B.smooth(1.07, .95, rho(q.V)) * (q.V[:, 2] > .8))[:, None]
    z, ax = p.V[:, 2], np.abs(p.V[:, 0])
    k = np.maximum(B.smooth(.955, 1.040, z) * (1 - B.smooth(.085, .150, ax)), B.smooth(1.005, 1.06, z))[:, None]
    W0 = B.skin_weights(p.V, b, "body")
    # Kain di bawah dagu ikut kepala lebih penuh. Kalau setengah ikut leher,
    # dagunya keluar menembus kain waktu kepala mendongak.
    W1 = B.skin_weights(p.V + [0, 0, .050], b, "drape")
    for n in ("neck", "head"):
        W0[:, B.BI["chest"]] += W0[:, B.BI[n]]
        W0[:, B.BI[n]] = 0
    W = W0 * (1 - k) + W1 * k
    for _ in range(14):
        W = B._smooth_pass(W, p.F, .6)
    p.W = W / W.sum(1)[:, None]
    n = 40
    a = np.arange(n) * 2 * np.pi / n
    G = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    lo, hi = np.full(n, .05), np.full(n, .30)
    for _ in range(30):
        m = (lo + hi) / 2
        ins = win(G * m[:, None] + [0, -.2, 1.225]) < .0045
        lo, hi = np.where(ins, m, lo), np.where(ins, hi, m)
    ring = G * lo[:, None] + [0, -.38, 1.225]
    for _ in range(60):
        ring[:, 1] += np.clip(outer(ring), -.03, .03) * .8
    ring[:, 1] += .0040
    hem = B.tube_piece(ring[::2], .0056, B.cloth(color), lambda P: B.skin_weights(P + [0, 0, .050], b, "drape"), 7, closed=True)
    c.shawl = lambda P: B.smax(outer(P), (rho(P) - 1) * .13, .008)
    return [p, hem]


def stand_collar(c, color, rx=.134, ry=.140, h=.040, panel=.0068, gap=2):
    """Kerah berdiri di luar kerudung, duduk di kain bahu, terbuka sedikit di depan."""
    R = B.rim(strap_base(c, panel), .004, rx, ry, n=40)
    k = np.linspace(gap, 40 - gap, 13).round().astype(int)
    lo, hi = R[k] - [0, 0, .008], R[k] * [.99, .99, 1]
    hi[:, 2] += h * (.72 + .28 * (1 - np.cos(k * 2 * np.pi / 40)) / 2)
    return [B.band_piece(hi, lo, B.cloth(color), .0068, "chest", n=36, bulge=.004)]


def batik_ceplok(base="#5E3A26", petal="#DDC497", blue="#3D5F7C", spacing=.056, seed=3):
    """Batik ceplok: medali empat kelopak yang ditempel satu-satu mengikuti kain.
    Motif kotak dari pustaka ketarik panjang di pundak, yang ini tidak."""
    lin = lambda h: np.array(clay.linear(h)[:3])
    ell = lambda u, v, L, w: np.where(np.abs(u) > L, .01, np.abs(v) - w * np.clip(1 - (u / L) ** 2, 0, 1) ** .7)

    def fn(P, N, piece):
        col = np.ones((len(P), 3)) * lin(base)

        def put(m, d, hex_, a=1.0):
            k = (B._aa(d, .0007) * a)[:, None]
            col[m] = col[m] * (1 - k) + lin(hex_) * k

        def frame(c0, n):
            t = np.cross([0, 0, 1.0], n) if abs(n[2]) < .95 else np.cross(n, [0, 1.0, 0])
            t /= np.linalg.norm(t)
            q = P - c0
            m = np.nonzero(((q * q).sum(1) < .036 ** 2) & (N @ n > .2))[0]
            return m, q[m] @ t, q[m] @ np.cross(n, t)
        main = B._decals(piece, spacing, seed)
        for i, (c0, n, *_r) in enumerate(main):
            m, u, v = frame(c0, n)
            put(m, (np.abs(u) ** 1.5 + np.abs(v) ** 1.5) ** (1 / 1.5) - .0262, blue)
            for a in (.25, .75, 1.25, 1.75):
                ca, sa = math.cos(a * math.pi), math.sin(a * math.pi)
                U, V = u * ca + v * sa - .0135, -u * sa + v * ca
                put(m, ell(U, V, .0125, .0064), petal)
                put(m, ell(U, V, .0075, .0016), base)
            put(m, np.hypot(u, v) - .0034, petal)
        ctr = np.array([d[0] for d in main])
        for c0, n, *_r in B._decals(piece, .0215, seed + 9):
            if np.linalg.norm(ctr - c0, axis=1).min() < .0300:
                continue
            m, u, v = frame(c0, n)
            put(m, np.hypot(u, v) - .0040, petal)
            put(m, np.hypot(u, v) - .0018, blue)
        return col
    return fn


# ---------------------------------------------------------------- tempelan dan tas

def kilatku_mat():
    n = "cloth_kilatku_print"
    if n in bpy.data.materials:
        return bpy.data.materials[n]
    im = bpy.data.images.load(str(TEX / "kilatku.png"))
    im.pack()
    return B.cmat(n, "#FFFFFF", .88, im)


def decal(f, ctr, right, up, w, h, weight="chest", lift=.0016, n=9, squircle=.0):
    """Gambar KILATKU yang rebah mengikuti lengkung permukaan f."""
    ctr, right, up = (np.array(v, float) for v in (ctr, right, up))
    g = np.linspace(-1, 1, n)
    U, V = np.meshgrid(g, g)
    X = U * np.sqrt(1 - squircle * V ** 2)
    Y = V * np.sqrt(1 - squircle * U ** 2)
    P = ctr + X.reshape(-1, 1) * right * w / 2 + Y.reshape(-1, 1) * up * h / 2
    P = B.snap_to(f, P, lift)
    F, uv = [], []
    T = np.stack([U, V], -1).reshape(-1, 2) * .5 + .5
    out = np.cross(right, up)
    for i in range(n - 1):
        for j in range(n - 1):
            a, b, c_, d = i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j
            for t in ((a, b, c_), (a, c_, d)):
                F.append(t)
                uv.append([T[k] for k in t])
    N = B.gradient(f, P, .004)
    N /= np.linalg.norm(N, axis=1)[:, None]
    assert (N @ out).mean() > 0, "decal terbalik"
    return B.Piece(P, np.array(F), kilatku_mat(), N, np.ones((len(P), 3)), weight, np.array(uv))


def strap_base(c, extra=0.0):
    """Permukaan buat tali pundak: baju utuh termasuk pundaknya. Kalau cuma badan
    (torso_only) talinya tenggelam di kain pundak."""
    sh = getattr(c, "shawl", None)
    if sh:      # ada ujung kerudung: talinya lewat di atas kain itu
        return lambda P: B.smin(c.top.f0(P) - extra, sh(P) - .002, .022)
    return lambda P: c.top.f0(P) - extra


def badge(c, ctr, size=.056, back="cream"):
    """Logo di dada: tambalan krem, di atasnya gambar."""
    f, h = c.top.f0, size / 2 + .005
    ctr = (ctr[0], c.top.front(ctr[0], ctr[2])[1] - .004, ctr[2])      # mulai dekat kain, kalau tidak gambarnya geser
    sq = lambda P: B.smax(((np.abs(P[:, 0] - ctr[0]) ** 4 + np.abs(P[:, 2] - ctr[2]) ** 4) ** .25 - h), P[:, 1], .002)
    g = lambda P: B.smax(f(P) - .0032, sq(P), .003)
    q = B.cull(B.sdf_piece(g, (ctr[0] - .05, -.25, ctr[2] - .05), (ctr[0] + .05, .0, ctr[2] + .05), B.cloth(back), .0042, 420, "body"), f, .001)
    return [q, decal(lambda P: f(P) - .0032, ctr, (1, 0, 0), (0, 0, 1), size, size, squircle=.22, weight="body")]


def courier_bag(c, panel=.0068):
    """Tas boks KILATKU. Ikut `chest` sebagai satu benda kaku, boleh dilepas."""
    t, O, C, D = c.top, B.cloth("orange"), B.cloth("cream"), B.cloth("#4A4042")
    back = t.front(0, .74, back=True)[1]
    half = np.array([.152, .098, .150])
    ctr = np.array([0, back + half[1] + .004, .742])
    box = B.rbox(ctr, half, .030)
    zl = ctr[2] + half[2] - .062
    lid = lambda P: B.smax(box(P) - .0055, zl - P[:, 2], .007)
    seam = lambda P: box(P) + .0026 * B.bump(np.abs(P[:, 0]), half[0] - .020, .0035) * (P[:, 1] > ctr[1])
    lo, hi = ctr - half - .02, ctr + half + .02
    out = [B.cull(B.sdf_piece(seam, lo, hi, O, .0072, 1500, "chest"), lid, .002),
           B.sdf_piece(lid, (lo[0], lo[1], zl - .02), hi, C, .0066, 1300, "chest")]
    strip = lambda P: B.smax(box(P) - .0030, np.abs(P[:, 2] - ctr[2] + half[2] - .034) - .010, .003)
    out.append(B.cull(B.sdf_piece(strip, (lo[0], lo[1], lo[2]), (hi[0], hi[1], lo[2] + .09), B.cmat("cloth_reflective", "#E9E3CF", .35), .0062, 1000, "chest"), box, .001))
    y1 = ctr[1] + half[1]
    out.append(decal(box, (0, y1, ctr[2] - .010), (-1, 0, 0), (0, 0, 1), .155, .155, lift=.0022))
    k = .038 if getattr(c, "shawl", None) else 0      # menjauh dari leher yang tertutup kain
    for s in (1, -1):
        out.append(decal(box, (s * half[0], ctr[1], ctr[2] - .010), (0, s, 0), (0, 0, 1), .120, .120, lift=.0022))
        # Tali pundak rebah di jaket, masuk ke badan tas di atas dan di bawah.
        q = [(s * .072, back + .012, .868), (s * (.118 + k), .055, .960 - k * .5), (s * (.126 + k), .0, .985 - k * .5), (s * (.122 + k), -.06, .950 - k * .5), (s * (.116 + k * .4), -.13, .860),
             (s * .118, -.14, .770), (s * .150, -.09, .690), (s * .175, -.0, .655), (s * .140, .09, .640), (s * .080, back + .01, .632)]
        out.append(B.strap_piece(strap_base(c, panel), q, [.017, .021, .022, .022, .020, .016, .010, .009, .009, .010], D, .0062, .0040, "body", n=54))
    h = ctr[2] + half[2] + .004
    out.append(B.tube_piece([(-.045, ctr[1], h - .006), (-.040, ctr[1], h + .020), (0, ctr[1], h + .027), (.040, ctr[1], h + .020), (.045, ctr[1], h - .006)], .0078, D, "chest"))
    return out


def sling_bag(c, color="mustard", strap="#4A4042"):
    """Tas pinggang diselempangkan di dada, gaya anak Jakarta. Kalau dipasang di
    pinggang dia tertusuk paha setiap kali duduk atau jongkok."""
    t, m, ms = c.top, B.cloth(color), B.cloth(strap)
    fr = t.front(-.012, .765)
    a = math.radians(30)      # miring searah talinya
    R = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    ctr = fr + [0, -.026, 0]
    bag = B.rbox(ctr, (.082, .034, .045), .030, R)
    X, Z = R[:, 0], R[:, 2]
    f = lambda P: bag(P) + .0030 * B.bump((P - ctr) @ Z, .017, .0035) * (P[:, 1] < ctr[1])
    pocket_c = ctr + [0, -.028, 0] - Z * .012
    pocket = B.rbox(pocket_c, (.056, .016, .023), .014, R)
    out = [B.sdf_piece(f, ctr - .11, ctr + .11, m, .0056, 1200, "chest"),
           B.cull(B.sdf_piece(pocket, pocket_c - .075, pocket_c + .075, B.cloth("#C4862B"), .0046, 600, "chest"), bag, .001)]
    z = [ctr + X * x + Z * .017 + [0, -.05, 0] for x in np.linspace(-.060, .060, 7)]
    out.append(B.tube_piece(B.snap_to(bag, z, .0004), .0026, B.cloth("cream"), "chest", 6))
    pull = B.snap_to(bag, [ctr + X * .050 + Z * .013 + [0, -.05, 0]], .003)[0]
    out.append(B.ball_piece(pull - Z * .006, (.007, .006, .017), B.cloth("cream"), "chest", 1))
    q = [ctr + X * .070 + [0, .012, 0], (.080, -.10, .885), (.118, -.045, .960), (.126, .012, .980), (.112, .070, .945), (.040, .13, .860),
         (-.045, .13, .745), (-.110, .07, .690), (-.140, -.0, .672), (-.115, -.075, .690), ctr - X * .070 + [0, .012, 0]]
    out.append(B.strap_piece(strap_base(c), q, .0125, ms, .0048, .0048, "body", n=62))
    return out


class HemBuild(B.Build):
    """Badan yang bagian bawah bajunya melebar, supaya kemeja jatuh di luar celana."""
    def keys(self, e=0.0):
        g = lambda z: .022 * B.smooth(.80, .52, np.array(z))
        return [(z, w + float(g(z)) * 1.25, d + float(g(z)), y) for z, w, d, y in super().keys(e)]


def loose_hem(c, make):
    b = c.b
    c.b = HemBuild(**vars(b))
    out = make()
    c.b = b
    return out


def shorts_seat(c, color, waist=.60, hem=.285, ease=.020, flare=.010, crotch=.385, target=3600):
    """Celana pendek dengan selangkangan dan pantat beneran. Versi pustaka
    selangkangannya setinggi keliman baju, jadi di badan kurus pipanya kelihatan
    seperti dua tabung lepas."""
    b = c.b
    k = b.keys(ease)
    wide = .092 + max(b.thigh * .85, .050) + ease * .8
    ks = [(.38, wide * .93, b.hip_d + ease - .022, .002), (.44, wide, b.hip_d + ease - .008, .004), (.50, wide * .97, b.hip_d + ease - .002, .006)] + [q for q in k if q[0] > .52]
    pel, leg = B.loft(ks, 2.3), B.leg_sdf(b, ease, .50, .03, flare)
    inn = B.leg_sdf(b, ease - .009, hem + .05, .03, flare)

    def f(P):
        z = P[:, 2]
        q = P * [1, 1, 1]
        q[:, 0] = np.abs(q[:, 0])
        # Bagian bawah panggul melengkung naik di tengah: itu selangkangannya.
        seat = B.smax(pel(P), crotch - .35 * np.minimum(q[:, 0], .09) - z, .035)
        d = B.smin(leg(q), seat, .030)
        # Jahitan tengah dan lipatan pendek dari selangkangan ke paha.
        d = d + .0022 * B.bump(P[:, 0], 0, .004) * B.smooth(crotch - .01, crotch + .02, z)
        ln = (z - crotch - .010) - .42 * (q[:, 0] - .02)
        d = d + .0034 * B.bump(ln, 0, .007) * B.smooth(.115, .03, q[:, 0]) * B.smooth(.02, -.05, P[:, 1])
        d = B.smax(B.smax(d - .0016 * B.bump(z, hem + .010, .006), hem - z, .007), z - waist, .012)
        return B.smax(d, -B.smax(inn(q), z - hem - .045, .01), .006)
    c.bottom_f = lambda P: B.smin(B.both(leg)(P), pel(P), .05)
    R = wide + .04
    return [B.sdf_piece(B.tuck(c, f), (-R, -R, hem - .02), (R, R, waist + .02), B.cloth(color), .0058, target, "legs")]


def cargo_pockets(c, mat, z=.335, h=.052):
    """Saku samping celana kargo, rebah di paha luar, ikut bobot celana."""
    f0 = c.bottom_f
    out = []
    for zc, hh, y, e in ((z, h, .034, .0095), (z + h - .012, .015, .037, .0140)):
        reg = lambda P, zc=zc, hh=hh, y=y: B.smax(B.smax(np.abs(P[:, 1] + .002) - y, np.abs(P[:, 2] - zc) - hh, .012), .115 - P[:, 0], .01)
        g = lambda P, e=e, reg=reg: B.smax(f0(P) - e, reg(P), .006)
        p = B.cull(B.sdf_piece(g, (.09, -.09, zc - .08), (.24, .09, zc + .08), mat, .0050, 400, "legs"), f0, .001)
        out += [p, p.mirrored()]
    return out


def watch(c, side=-1, t=.955, strap="#5A3A28", rad=.0400):
    """Jam tangan. Piringnya di punggung tangan, sisi luar lengan."""
    ctr, u, v = B.on_arm(t), np.array([-B.ARM[2], 0, B.ARM[0]]), np.array([0, 1.0, 0])
    a = np.arange(18) * 2 * np.pi / 18
    f = B.arm_sdf(c.b)
    ring = B.snap_to(f, [ctr + rad * (math.cos(x) * u + math.sin(x) * v) for x in a], .003)
    p = [B.strap_piece(f, ring, .0085, B.cloth(strap), .0032, .0020, "forearm_L", closed=True, n=26)]
    o = B.snap_to(f, [ctr + .06 * u], .006)[0]
    p.append(B.sdf_piece(B.clip(B.clip(B.path([o - u * .02, o + u * .02], .0165), o + u * .0045, u, .003), o - u * .006, -u, .003),
                         o - .03, o + .03, B.cmat("metal_gold", "#D9A441", .35), .0034, 260, "forearm_L"))
    p.append(B.sdf_piece(B.clip(B.clip(B.path([o - u * .02, o + u * .02], .0125), o + u * .0060, u, .002), o, -u, .002),
                         o - .03, o + .03, B.cloth("cream"), .0032, 160, "forearm_L"))
    if side < 0:
        p = [q.mirrored() for q in p]
        for q in p:
            q.weight = "forearm_R"
    return p


# ---------------------------------------------------------------- jalan

CLIPS = [("walk", .15), ("walk", .62), ("sit_idle", 1.0), ("idle_hips", 1.7), ("talk_big", .9), ("talk_big", 2.2),
         ("laugh", 1.4), ("phone_call", 2.0), ("ride_motor", 1.0)]


def clip_sheet(c, clips, out, views=(0, 90, 35), cols=9):
    """Lembar clip dengan sudut depan, samping, tiga perempat. clips: (nama, detik, tinggi dudukan atau None)."""
    fs = []
    for n, t, h in clips:
        B.pose_clip(c.rig, n, t)
        seat = clay.box("tmp_seat", (.38, .36, .03), (0, .20, h - .03), B.cloth("wood")) if h else None
        for v in views:
            f = f"{B.SCRATCH}/{c.name}__s_{n}{t}_{v}.jpg"
            os.makedirs(B.SCRATCH, exist_ok=True)
            fs.append(B.shot(f, v, (620, 760), c.scale, (0, 0, .62), 4.4))
        if seat:
            bpy.data.objects.remove(seat)
    B.clear_pose(c.rig)
    B.montage(fs, out, cols)


def run(c, seated=None):
    """Ekspor dan lembar pratinjau. CAST_DRAFT=folder: cuma gambar percobaan di situ.
    seated: daftar clip_sheet pengganti lembar clip bawaan."""
    B.CLIPS[:] = CLIPS
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["turn", "face", "pose", "clip"]
    own = bool(seated) and "clip" in args
    if own:
        args = [a for a in args if a != "clip"]
    draft = os.environ.get("CAST_DRAFT")
    if draft:
        c.assemble()
        if "look" in args:
            for v in (0, 40, 90):
                B.face_shot(f"{draft}/{c.name}__l{v}.jpg", c.scale, v, (1000, 1040))
            B.shot(f"{draft}/{c.name}__full.jpg", "quarter", (1000, 1040), c.scale, (0, 0, .80), 5.6)
            B.montage([f"{draft}/{c.name}__{n}.jpg" for n in ("l0", "l40", "l90", "full")], f"{draft}/{c.name}_look.jpg", 2)
        out = Path(draft)
    else:
        # Lewat nama sementara: runtime tidak boleh kebagian berkas yang baru setengah jadi.
        os.replace(c.finish(f"characters/{c.name}_tmp"), clay.GLB / "characters" / f"{c.name}.glb")
        out = clay.GLB / "characters" / "preview"
    B.sheet(c, args, out)
    if own:
        clip_sheet(c, seated, out / f"{c.name}_clips.jpg")
