"""Bagian tambahan untuk keluarga Jaya dan warga kampung.

Dipakai skrip build_ibu, build_bapak, build_tiara, dan npc kakek, petani, anak SD,
ibu gendong. body.py tidak disentuh karena dipakai agent lain bersamaan; yang
kurang pas dari sana (kerudung, singlet, rok waktu duduk) dibuat ulang di sini.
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
from mathutils import Quaternion

smooth, bump, smin, smax = B.smooth, B.bump, B.smin, B.smax

# Ciri keluarga: warna mata, bentuk hidung, dan jarak bibir sama dengan Jaya.
FAMILY = dict(nose=(.028, .024, .019), iris_color="#7A4524", eye_w=.043, eye_up=.0350, eye_lo=.0305)


# ---------------------------------------------------------------- muka

def follow_face(c, p):
    """Masukkan potongan ke node `face` dan suruh ikut morph kulit terdekat.
    Kumis dan keriput yang diam waktu mulut bergerak langsung kelihatan palsu."""
    pieces = c.nodes["face"]
    skin = pieces[0].V
    total = sum(len(q.V) for q in pieces)
    front = np.nonzero(skin[:, 1] < .02)[0]
    D = np.linalg.norm(p.V[:, None] - skin[front][None], axis=2)
    near = np.argsort(D, 1)[:, :6]
    w = 1 / (np.take_along_axis(D, near, 1) + .003) ** 2
    w /= w.sum(1)[:, None]
    for k, d in c.morphs.items():
        d = np.concatenate([d, np.zeros((total - len(d), 3))])
        c.morphs[k] = np.concatenate([d, (d[front][near] * w[..., None]).sum(1)])
    pieces.append(p)
    c.n_morph = total + len(p.V)


def add_face(c, F, lash="#3A2E28", brow_travel=1.0):
    """Muka selalu detail penuh: di mesh NPC yang renggang muncul bintik di dekat
    bibir. Garis mata dipisah dari warna alis supaya alis putih tidak bikin matanya pucat."""
    d, B.DETAIL[0] = B.DETAIL[0], 1.0
    # Yang berkerudung dahinya sempit, jadi gerak alisnya dipendekkan. Tabel aslinya dibalikin lagi sesudahnya.
    old = {k: dict(v) for k, v in B.STATES.items()}
    for v in B.STATES.values():
        v.update({k: v[k] * brow_travel for k in ("b", "bin", "bout", "bmid", "bx") if k in v})
    c.add_face(F)
    B.STATES.update(old)
    B.DETAIL[0] = d
    # Cincin bibir terluar kadang menabrak pangkal hidung dan jadi bintik kecil.
    V, T = c.nodes["face"][0].V, c.nodes["face"][0].F
    x, z = np.abs(V[:, 0]), V[:, 2]
    k = smooth(.014, .024, x) * smooth(.062, .050, x) * smooth(F.mouth_z + .016, F.mouth_z + .024, z) * smooth(F.nose_z + .012, F.nose_z + .002, z) * (V[:, 1] < -.1)
    for _ in range(8):
        V = V + (B._smooth_pass(V, T, .6) - V) * k[:, None]
    c.nodes["face"][0].V = V
    c.nodes["face"][2].mat = B.cmat("hair_lash", lash, .7)


def darker(hex_, k):
    v = np.array(clay.linear(hex_)[:3]) * np.array(k)
    s = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)
    return "#" + "".join(f"{int(round(255 * x)):02X}" for x in s)


def wrinkles(c, forehead=0, crow=0, bags=True, laugh=True, r=.0019):
    """Garis umur: goresan tipis sewarna kulit tua, segaya garis bulu mata."""
    F, m = c.F, B.cmat("skin_line", darker(c._skin_hex(), (.60, .46, .42)), .8)
    lines = []
    for i in range(forehead):
        z, w = 1.395 + .026 * i, .062 - .012 * i
        lines.append(([(x * w, z + .0035 * math.cos(x * 3.1)) for x in np.linspace(-1, 1, 7)], 1.0, False))
    ex = B.EYE[0] + F.eye_w
    for i in range(crow):
        a = (i - (crow - 1) / 2) * .42 + .10
        s = np.array([ex + .014, B.EYE[2] + .000 + .011 * (i - (crow - 1) / 2)])
        lines.append(([s + np.array([math.cos(a), math.sin(a)]) * t + [0, -.10 * t * t / .02] for t in (0, .008, .016)], .85, True))
    if bags:
        lines.append(([(B.EYE[0] + x, B.EYE[2] - F.eye_lo - .0125 - .005 * math.cos((x + .004) * 45)) for x in (-.024, -.012, 0, .012, .024)], .8, True))
    if laugh:
        lines.append(([(.047, 1.190), (.058, 1.180), (.066, 1.167), (.070, 1.153)], .9, True))
    for q, k, both in lines:
        q = np.array(q, float)
        C = c.face_mesh._front(q[:, 0], q[:, 1], .0006)
        n = len(C)
        rr = r * k * (.35 + .65 * np.sin(np.linspace(0, np.pi, n)))
        for s in ((1, -1) if both else (1,)):
            p = B.tube_piece(C * [s, 1, 1], rr, m, "head", 5)
            follow_face(c, p)


def hair_strokes(c, strokes, color, k=.007, target=1500, voxel=.0044):
    """Kumis atau janggut dari helai-helai menyatu, ikut gerak mulut."""
    locks, P = [], []
    for pts, r, tip in strokes:
        pts = np.array(pts, float)
        P.append(pts)
        locks.append(B.lock(pts, r, tip, .75, n=10))
    P = np.concatenate(P)
    f = lambda Q: B.union(locks, k)(Q)
    head = c.face_mesh.f
    p = B.sdf_piece(f, P.min(0) - .035, P.max(0) + .035, B.hair_mat(color), voxel, target, "head", relax=2)
    p.C = B.ao(f, p.V, p.N, .7, (.62, .56, .52))
    follow_face(c, B.cull(p, head, .001))


def mustache(c, color="#E9E2D6", w=.060, r=.0120, z=1.178, droop=.020):
    fp, S = c.face_point, []
    for s in (1, -1):
        for dz, k, ww in ((.003, 1.0, 1.0), (-.005, .85, .82)):
            S.append(([fp(s * .002, z + dz, .003), fp(s * w * .28, z + dz - .001, .007), fp(s * w * .64, z + dz - droop * .40, .006), fp(s * w * ww, z + dz - droop, .002)], r * k, .22))
    hair_strokes(c, S, color, target=900)


def beard(c, color="#E9E2D6", thick=.019):
    """Janggut pendek membulat di dagu, naik di samping mulut sampai ketemu kumis,
    lalu menipis di sepanjang rahang. Bentuknya kulit muka yang ditebalkan: di
    pinggir tebalnya minus, jadi habisnya tenggelam pelan ke kulit, bukan tempelan."""
    head = c.face_mesh.f

    def f(P):
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        # Sisi mulut naik halus ke ujung kumis, lalu turun lagi mengikuti rahang.
        top = 1.119 + .052 * np.exp(-((x - .060) / .020) ** 2) - .040 * smooth(.070, .135, x)
        inside = smin(top - z, (-.105 - y) * .55, .035)
        inside = smin(inside, (z - .995) * .9, .03)
        jaw = 1 - .55 * smooth(.055, .125, x)
        th = -.010 + (thick * jaw + .010) * smooth(-.010, .034, inside)
        # Alur helai dibuat tipis dan memusat ke ujung dagu, seperti disisir.
        th = th + .0011 * np.cos(np.arctan2(P[:, 0], 1.20 - z) * 26) * smooth(.012, .030, inside)
        chin = B.ell((0, -.196, 1.050), (.070, .050, .046))(P)
        return smin(head(P) - th, chin, .045)
    p = B.sdf_piece(f, (-.18, -.30, .98), (.18, -.05, 1.19), B.hair_mat(color), .0046, 2600, "head", relax=4)
    p.C = B.ao(f, p.V, p.N, .7, (.62, .56, .52))
    follow_face(c, B.cull(p, head, .0012))


# ---------------------------------------------------------------- bobot

def blur_weights(p, W, n=10):
    for _ in range(n):
        W = B._smooth_pass(W, p.F, .6)
    return W / W.sum(1)[:, None]


def heal(p, n=6, below=9.0, above=-1.0):
    """Rapikan segitiga pipih yang arahnya melawan normal. Diam memang tidak
    kelihatan, tapi begitu kainnya tertekuk muncul jadi noda segitiga gelap."""
    # Tepi terbuka jangan disentuh, nanti malah menyusut dan bergerigi.
    e = np.sort(np.concatenate([p.F[:, [0, 1]], p.F[:, [1, 2]], p.F[:, [2, 0]]]), 1)
    u, cnt = np.unique(e, axis=0, return_counts=True)
    keep = np.ones(len(p.V), bool)
    keep[np.unique(u[cnt == 1])] = False
    keep &= (p.V[:, 2] < below) & (p.V[:, 2] > above)
    for _ in range(n):
        a, b, c = (p.V[p.F[:, i]] for i in range(3))
        fn = np.cross(b - a, c - a)
        L = np.linalg.norm(fn, axis=1)
        m = p.N[p.F].mean(1)
        e = np.max([((x - y) ** 2).sum(1) for x, y in ((a, b), (b, c), (c, a))], 0)
        bad = ((fn * m).sum(1) < .55 * L * np.linalg.norm(m, axis=1)) | (L < .12 * e)
        v = np.unique(p.F[bad])
        v = v[keep[v]]
        if not len(v):
            break
        p.V[v] = B._smooth_pass(p.V, p.F, .7)[v]
    return p


def seat_weights(b, amount=.48, front=.0):
    """Bobot rok yang belakangnya sedikit ikut betis. Waktu duduk betis tetap tegak,
    jadi kain di bawah paha terangkat ke dudukan, bukan menembusnya."""
    def w(P):
        W = B.skin_weights(P, b, "skirt")
        x, y, z = P.T
        s = amount * smooth(.0, .085, y) * smooth(.50, .40, z)
        for q in "LR":
            t, h = B.BI[f"thigh_{q}"], B.BI[f"shin_{q}"]
            m = W[:, t] * s
            W[:, t] -= m
            W[:, h] += m
        return W
    return w


# ---------------------------------------------------------------- kerudung

def hijab_soft(c, color="cream", front=.325, back=.340, side=.325, window=(.179, 1.238, .188), inner=None, over=None, target=10000,
               ease=.040, seed=0.0, paint=None):
    """Kerudung lebar yang benar-benar menutup pundak dan lengan atas.

    Tepi bawahnya satu lengkung elips, jadi mulus dari depan ke belakang tanpa
    gerigi. Bentuk pundaknya membungkus lengan juga, makanya waktu tangan naik
    kainnya ikut seperti lengan baju dan tidak terangkat kaku. `over` = piece baju
    di bawahnya; bagian yang ketutup dibuang supaya mustahil menembus kerudung."""
    b, cov = c.b, B._cover(c)
    ks = [(z, w * (1 + .10 * smooth(.88, .66, np.array(z))), d * (1 + .06 * smooth(.88, .66, np.array(z))), y) for z, w, d, y in b.keys(ease) if z < .94]
    ks += [(.985, .172, .150, .0), (1.03, .178, .172, -.002), (1.08, .184, .188, -.004), (1.16, .190, .194, -.006)]
    torso = B.loft(ks, 2.15)
    arm = B.both(B.arm_sdf(b, ease - .003, -.1, .85, .010))
    top = np.array([0, 0, .985])

    def rho(P):
        """0 di leher, 1 tepat di tepi kain."""
        x, y, z = P.T
        ph = np.arctan2(x, -y)
        dn = front + (back - front) * smooth(-.05, .05, y)
        r = np.sqrt((x / side) ** 2 + (np.minimum(z - top[2], 0) / dn) ** 2)
        return r * (1 + .012 * np.cos(5 * ph + 1.0 + seed))

    def outer(P):
        x, y, z = P.T
        d = smin(smax(torso(P), z - 1.15, .05), smax(arm(P), z - 1.0, .03), .085)
        r, ph = rho(P), np.arctan2(x, -y)
        # Lipatan jatuh: makin ke tepi makin dalam.
        fl = smooth(.35, 1.0, r)
        d = d + fl * (.0070 * np.cos(8 * ph + 1.4 * np.sin(2 * ph + seed) + .9 + seed) + .0032 * np.cos(13 * ph - .7))
        # Lipatan melengkung di bawah dagu, ciri kain yang lembut.
        q = np.hypot((x + .018) * .72, z - 1.105 + .10 * x)
        fr = smooth(.03, -.07, y)
        d = d + .0062 * np.sin((q - .02) * 135 + 1.2 * np.sin(x * 9)) * bump(q, .135, .062) * fr
        d = smin(d, cov(P) - .016, .055)
        # Kain di kepala ditarik ke belakang telinga.
        t = np.hypot(y + .16, z - 1.20)
        d = d + .0022 * np.sin(t * 95 + 2 * np.abs(x)) * bump(t, .24, .07) * smooth(.12, .20, np.abs(x))
        return d

    def body(P):
        o, r = outer(P), rho(P)
        d = o - .0018 * bump(r, .965, .022)      # kelim tipis di tepi
        d = smax(d, (r - 1) * .30, .010)
        return smax(d, -smax(o + .0125, (.84 - r) * .30, .012), .008)
    win = B._face_window(*window)
    # Kainnya dilebihkan sedikit ke dalam pipa tepi, supaya kulit pelipis tidak mengintip di belakangnya.
    f = lambda P: smax(body(P), -win(P) - .003, .009)
    zlo = top[2] - max(front, back) - .03
    p = B.sdf_piece(f, (-.37, -.33, zlo), (.37, .33, 1.62), B.cloth(color), .0060, target, "body", ao_strength=.5)
    p = B.cull(p, lambda P: cov(P) + .004, .0)
    if over is not None:
        for q in over:
            B.cull(q, lambda P: (rho(P) - .86) * .30, .002)
            # Sisanya dikempiskan sedikit, jadi lengan baju tidak menyembul di tepi kain.
            q.V = q.V - q.N * (.019 * smooth(1.13, .98, rho(q.V)))[:, None]
    p = heal(B.painted(p, paint), below=1.0)
    z = p.V[:, 2]
    k = (smooth(.950, 1.040, z) * (1 - smooth(.150, .215, np.abs(p.V[:, 0]))) + smooth(1.02, 1.07, z)).clip(0, 1)[:, None]
    W0, W1 = B.skin_weights(p.V, b, "body"), B.skin_weights(p.V, b, "drape")
    for n in ("neck", "head"):
        W0[:, B.BI["chest"]] += W0[:, B.BI[n]]
        W0[:, B.BI[n]] = 0
    # Kain ini berhenti sebelum siku dan pinggul. Kalau tepinya kebagian bobot
    # lengan bawah, dia sobek jadi serpihan waktu siku menekuk.
    move = [(f"{n}_{s}", f"upper_arm_{s}") for s in "LR" for n in ("forearm", "hand", "thumb_1", "thumb_2", "index_1", "index_2", "fingers_1", "fingers_2")]
    move += [(f"{n}_{s}", "spine") for s in "LR" for n in ("thigh", "shin", "foot", "toe")] + [("hips", "spine")]
    for n, to in move:
        W0[:, B.BI[to]] += W0[:, B.BI[n]]
        W0[:, B.BI[n]] = 0
    for s in "LR":
        a, sh = W0[:, B.BI[f"upper_arm_{s}"]], W0[:, B.BI[f"shoulder_{s}"]]
        W0[:, B.BI[f"shoulder_{s}"]], W0[:, B.BI[f"upper_arm_{s}"]] = sh + a * .04, a * .96
    # Sebagian bobot lengan dititipkan ke pundak dan dada, makin ke bawah makin banyak.
    # Tanpa ini ujung kerudungnya ikut lengan mentah-mentah dan jadi sudut lancip waktu menelepon.
    give = .07 * smooth(1.00, .84, z)
    for s in "LR":
        a = W0[:, B.BI[f"upper_arm_{s}"]].copy()
        W0[:, B.BI[f"upper_arm_{s}"]] -= a * give
        W0[:, B.BI[f"shoulder_{s}"]] += a * give * .6
        W0[:, B.BI["chest"]] += a * give * .4
    p.W = blur_weights(p, W0 * (1 - k) + W1 * k, 40)
    # Dinding luar dan dalam kain dibuat sebobot. Kalau tidak, lapis dalamnya bisa
    # nongol keluar jadi bercak gelap waktu tertekuk.
    near = np.concatenate([np.argpartition(((v[:, None] - p.V[None]) ** 2).sum(2), 14, 1)[:, :14] for v in np.array_split(p.V, len(p.V) // 400 + 1)])
    for _ in range(4):
        p.W = p.W[near].mean(1)
    # Baju di bawah dan sedikit di luar tepi kerudung meniru bobot kain di dekatnya,
    # jadi keduanya bergerak bareng dan lengan baju tidak menembus waktu tangan naik.
    for q in over or []:
        m = smooth(1.22, 1.0, rho(q.V)) * (q.V[:, 2] > .55) * smooth(.215, .165, np.abs(q.V[:, 0]))
        i = np.nonzero(m > 0)[0]
        if not len(i):
            continue
        D = np.concatenate([((q.V[j][:, None] - p.V[None]) ** 2).sum(2) for j in np.array_split(i, max(1, len(i) // 400 + 1))])
        n = np.argsort(D, 1)[:, :6]
        w = 1 / (np.take_along_axis(D, n, 1) + 1e-5)
        w /= w.sum(1)[:, None]
        W = B.skin_weights(q.V, b, q.weight) if q.W is None else q.W.copy()
        W[i] = W[i] * (1 - m[i, None]) + (p.W[n] * w[..., None]).sum(1) * m[i, None]
        q.W = W
    # Pipa kain di sekeliling muka: garis tepinya mulus dari jarak sedekat apa pun.
    a = np.arange(44) * 2 * np.pi / 44
    G = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    lo_, hi_ = np.full(44, .05), np.full(44, .32)
    for _ in range(32):
        m = (lo_ + hi_) / 2
        ins = win(G * m[:, None] + [0, -.2, window[1]]) < 0
        lo_, hi_ = np.where(ins, m, lo_), np.where(ins, hi_, m)
    R = G * lo_[:, None] + [0, -.38, window[1]]
    for _ in range(60):
        R[:, 1] += np.clip(outer(R), -.03, .03) * .8
    R[:, 1] += .0055
    out = [p, B.tube_piece(R[::2], .0070, B.cloth(color), "drape", 9, closed=True)]
    if inner:
        # Ciput tipis yang mengintip di dahi, bikin tepi kerudungnya kebaca.
        w = B._face_window(window[0] - .010, window[1] - .012, window[2])
        g = lambda P: smax(smax(smax(cov(P) - .008, 1.245 - P[:, 2], .02), -w(P), .008), P[:, 1] + .05, .01)
        q = B.sdf_piece(g, (-.27, -.32, 1.23), (.27, .0, 1.46), B.cloth(inner), .0056, 900, "head")
        out.append(B.cull(q, lambda P: cov(P) + .002, .0))
    return out


# ---------------------------------------------------------------- singlet dan sarung

def singlet_real(c, color="white", hem=.625, ease=.009, target=5200, hand_tris=1900, scoop=(.090, .160, .100), hole=(.213, .915, .084, .125)):
    """Singlet beneran: tali pundak sempit, leher rendah, ketiak lebar.

    Kulit dada, pundak, lengan, dan tangan satu permukaan, singletnya lapisan tipis
    di atasnya. Jadi tidak ada garis putus antara leher, pundak, dan lengan."""
    b = c.b
    collar = B.both(B.path([(.030, -b.chest_d * .80, .935), (.085, -b.chest_d * .62, .948), (.135, -.030, .952)], [.011, .0095, .009]))
    trunk = B.loft(b.keys(), 2.2)
    arm, hand = B.arm_sdf(b, 0, -.1), B.hand_sdf()

    def skin(P):
        q = P.copy()
        q[:, 0] = np.abs(q[:, 0])
        d = smin(smin(trunk(P), arm(q), .045), collar(P), .022)
        d = np.where(q[:, 0] > .33, smin(d, hand(q), .022), d)
        return d

    def edge(P):
        """Negatif = ada kain. Garis leher dan ketiak dilihat dari depan."""
        x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
        sx, df, db = scoop
        dn = df + (db - df) * smooth(-.03, .03, y)
        a = ((x / sx) ** 2.4 + (np.maximum(1.02 - z, 0) / dn) ** 2.4) ** (1 / 2.4) - 1
        hx, hz, rx, rz = hole
        h = (np.abs((x - hx) / rx) ** 2.2 + np.abs((z - hz) / np.where(z > hz, .3, rz)) ** 2.2) ** (1 / 2.2) - 1
        h = np.minimum(h, (.185 - x) / rx)      # lengan selalu di luar kain
        return smax(-a * sx, -h * rx, .010)

    def cloth_(P):
        e = edge(P)
        d = skin(P) - ease
        d = d + .0018 * B.creases(P) * smooth(.86, .74, P[:, 2]) - .0022 * bump(e, -.0075, .005)
        d = d + .014 * smooth(hem + .055, hem + .010, P[:, 2])     # menyempit masuk ke sarung
        return smax(smax(d, e, .006), hem - P[:, 2], .01)
    w = max(b.chest_w, b.hip_w) + .05
    p = B.sdf_piece(cloth_, (-w, -.19, hem - .02), (w, .19, 1.04), B.cloth(color), .0052, target, "body")
    p = B.cull(p, skin, .002)
    s = B.sdf_piece(skin, (-.51, -.19, .53), (.51, .19, 1.10), c.skin, .0042, 2 * hand_tris + 4600, "body", ao_strength=.5)
    s = B.cull(s, lambda P: np.maximum(cloth_(P) + .001, P[:, 2] - 2), .0005)
    T = s.V[s.F]
    keep = (T[:, :, 2].max(1) > .72) | (np.abs(T[:, :, 0]).max(1) > .22)
    s.F = s.F[keep]
    c.top = None
    c.add("body", s)
    return [p]


def shod_feet(c, top=.17):
    """Kaki saja, buat tokoh yang kulit lengannya sudah dibuat singlet_real."""
    leg, foot = B.leg_sdf(c.b, 0, top, .075), B.foot_sdf(c.lift)
    p = B.sdf_piece(lambda P: smin(leg(P), foot(P), .035), (.0, -.19, c.lift - .01), (.20, .13, top + .10), c.skin, .0052, 1300, "body", ao_strength=.5)
    c.add("body", p, p.mirrored())


def sarong_soft(c, color, paint, waist=.655, hem=.105, target=4500, over=True):
    """Sarung dari body.py dengan bobot duduk yang benar dan lilitan pinggang."""
    out = B.sarong(c, color, waist, hem, paint, target, over=over)
    for p in out:
        p.weight = seat_weights(c.b)
    if not over:
        return out[:1]      # gulungan pinggangnya ada di balik baju
    # Ujung kain yang diselipkan di pinggang, sedikit miring.
    q = B.snap_to(c.bottom_f, [(.030, -.2, waist + .004), (.052, -.2, waist - .012), (.066, -.2, waist - .040)], .010)
    k = B.tube_piece(q, [.012, .015, .006], out[0].mat, seg=8)
    out.append(B.recolor(k, paint, out[0].mat))
    return out


def stand_collar(c, color, h=.026):
    """Kerah koko: berdiri rapat, terbuka sedikit di depan."""
    R = B.rim(c.top.f0, *c.top.neck, n=48)
    k = [0, 5, 9, 14, 19, 24, 29, 34, 39, 43, 48]
    R = np.concatenate([R, R[:1] - [.004, 0, 0]])
    lo = R[k] * [1.03, 1.03, 1] + [0, 0, -.016]
    hi = R[k] * [.97, .97, 1] + [0, 0, h]
    return B.band_piece(hi, lo, B.cloth(color), .0062, n=44, bulge=.002)


def koko_placket(c, color, buttons, z1=.690, n=4, lift=.0008):
    f0, fr = c.top.f0, c.top.front
    z0 = B.rim(f0, *c.top.neck)[0, 2] - .006
    out = [B.strap_piece(f0, [fr(0, z) for z in np.linspace(z0, z1, 6)], .017, B.cloth(color), .0036, lift, n=30)]
    P = B.snap_to(f0, [fr(0, z) for z in np.linspace(z0 - .020, z1 + .018, n)], .004 + lift)
    return out + [B.button(p, B.cloth(buttons), .0055) for p in P]


def rolled_cuffs(c, color, t, w=.030):
    """Lengan baju digulung: gelang kain tebal di ujungnya."""
    b = c.b
    d = B.on_arm(t) - B.on_arm(t - .05)
    d /= np.linalg.norm(d)
    rad = float(np.interp(t, [0, .25, .5, .8, 1], [b.arm * .96, b.arm * 1.02, b.arm * .95, b.forearm, b.forearm * .82])) + .026
    u = np.array([d[2], 0, -d[0]])
    a = np.arange(18) * 2 * np.pi / 18
    out = []
    for k, r in ((-.012, .0105), (.004, .0100)):
        ctr = B.on_arm(t) + d * k
        p = B.tube_piece([ctr + rad * (math.cos(x) * u + math.sin(x) * np.array([0, 1, 0])) for x in a[::2]], r, B.cloth(color), "body", 8, closed=True)
        out += [p, p.mirrored()]
    return out


def rolled_hems(c, color, z, ease):
    b, leg = c.b, B.leg_sdf(c.b, ease, .5, .03, .010)
    out = []
    a = np.arange(10) * 2 * np.pi / 10
    for dz, r in ((.004, .0115), (.022, .0110)):
        x0, y0 = np.interp(z, [.075, .285], [.097, .095]), np.interp(z, [.075, .285], [.012, -.008])
        q = np.stack([x0 + .12 * np.cos(a), y0 + .12 * np.sin(a), np.full(10, z + dz)], 1)
        for _ in range(30):
            v = q - [x0, y0, z + dz]
            v /= np.linalg.norm(v, axis=1)[:, None]
            q -= v * np.clip(leg(q) - .002, -.02, .02)[:, None] * .8
        p = B.tube_piece(q, r, B.cloth(color), "legs", 8, closed=True)
        out += [p, p.mirrored()]
    return out


# ---------------------------------------------------------------- tutup kepala

def peci(c, color="#2C2A31", z=1.400, h=.172):
    """Peci: lonjong, dindingnya nyaris tegak, sedikit rebah ke belakang."""
    ax = np.array(Quaternion((1, 0, 0), math.radians(-8)).to_matrix())
    o = np.array([0, -.002, z])
    a = np.arange(40) * 2 * np.pi / 40
    # Diputar sebagai cincin, bukan dari SDF, supaya bibir bawahnya lurus bersih.
    prof = [(-.004, .226, .228), (-.010, .240, .242), (-.004, .2495, .2505), (.010, .2505, .2515), (.026, .2495, .2510), (.029, .2475, .2490), (.033, .2490, .2505),
            (h * .5, .2370, .2440), (h - .016, .2200, .2330), (h - .005, .2160, .2290), (h, .2080, .2210), (h - .004, .1500, .1650), (h - .010, .0700, .0900)]
    V = np.concatenate([np.stack([rx * np.sin(a), -ry * np.cos(a), np.full(40, q)], 1) for q, rx, ry in prof] + [[[0, 0, h - .012]]])
    F = [t for i in range(len(prof) - 1) for j in range(40) for t in ([i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40], [i * 40 + j, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j])]
    k = (len(prof) - 1) * 40
    F += [[k + j, k + (j + 1) % 40, k + 40] for j in range(40)]
    return [B.Piece(V @ ax.T + o, F, B.cloth(color), weight="head")]


def straw(apex):
    a, b_ = (np.array(clay.linear(h)[:3]) for h in ("#D9B777", "#B48A4C"))

    def fn(P, N, piece):
        q = P - apex
        r, ph = np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 0], q[:, 1])
        n = np.where(r > .2, 72, 36)
        s = np.sign(np.sin(ph * n)) * np.sign(np.sin(r * 2 * np.pi / .030))
        k = .30 + .16 * s + .5 * bump((r % .10) - .05, 0, .006)
        return a * (1 - k[:, None]) + b_ * k[:, None]
    return fn


def caping(c, apex=1.690, brim=1.372, R=.385):
    """Topi petani dari anyaman bambu."""
    tilt = np.array(Quaternion((1, 0, 0), math.radians(-7)).to_matrix())
    o = np.array([0, .004, apex])
    H, m = apex - brim, 56
    a = np.arange(m) * 2 * np.pi / m
    # Sisi atas sedikit cekung supaya tidak kayak kerucut lalu lintas.
    top = [(R * t, -H * t - .020 * math.sin(math.pi * t) + .004 * math.exp(-(t / .06) ** 2) - .012) for t in (.03, .08, .2, .35, .5, .65, .8, .92, .975)]
    lip = [(R, -H - .003), (R + .004, -H - .010), (R - .002, -H - .016), (R - .012, -H - .014)]
    under = [(x - .004, z_ - .013) for x, z_ in top[::-1][1:]]
    prof = top + lip + under
    V = np.concatenate([np.stack([q * np.sin(a), -q * np.cos(a), np.full(m, z_)], 1) for q, z_ in prof] + [[[0, 0, .002], [0, 0, -.03]]])
    F = [t for i in range(len(prof) - 1) for j in range(m) for t in ([i * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m], [i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m])]
    k = len(prof) * m
    F += [[k, j, (j + 1) % m] for j in range(m)] + [[k + 1, k - m + (j + 1) % m, k - m + j] for j in range(m)]
    p = B.painted(B.Piece(V @ tilt.T + o, F, B.cloth("#D9B777", "straw"), weight="head"), straw(o))
    # Tali dagu tipis.
    side = [(.246, -.030, 1.36), (.236, -.050, 1.24), (.196, -.075, 1.12)]
    L = B.snap_to(c.skull, side, .006)
    mid = B.snap_to(c.skull, [(.10, -.10, 1.03), (0, -.11, 1.01), (-.10, -.10, 1.03)], .006)
    full = np.concatenate([L, mid, L[::-1] * [-1, 1, 1]])
    return [p, B.tube_piece(full, .0042, B.cloth("#6B4A32"), "head", 6)]


# ---------------------------------------------------------------- rambut

def hair_balding(c, color="#8F8780", target=6000, seed=8):
    """Rambut menipis: atasnya gundul dengan beberapa helai disisir menyamping,
    samping dan belakang masih penuh."""
    rng = np.random.default_rng(seed)
    hl = [(0, 84), (22, 78), (42, 58), (56, 30), (68, 6), (76, -6), (86, 4), (102, 2), (120, -22), (145, -36), (180, -40)]
    cap = B.scalp_cap(c, hl, .010, 6)
    hf, locks = B.hairline_fn(np.array(hl, float)), []
    for az in np.arange(-174, 180, 12):
        lim = float(hf(az))
        locks.append(B.comb(c, (az * .94, min(lim + 58, 84)), (az, lim + 2), .0165 * rng.uniform(.9, 1.1), .003, .006, .4, root=.5))
    for i, e in enumerate((50, 59, 68, 76)):
        # Helai yang menyeberang ubun-ubun, tipis dan sengaja tidak rata.
        locks.append(B.comb(c, (62 + 8 * i, 40 + 6 * i), (-46 - 9 * i, 40 + 7 * i), .0088, .004, .003, .35, root=.6, n=16, mid=(8 + 6 * i, 2 * e - 36)))
    return B.hair_piece(c, cap, locks, color, .006, .0052, target)


def hair_teen(c, color=B.HAIR, tie="red", target=11500):
    """Kuncir kuda tinggi, poni menyamping, dan dua helai panjang membingkai muka.
    Ekornya sengaja naik dulu dan condong ke satu sisi supaya kebaca dari depan."""
    out = B.hair_bun(c, color, (180, 66), .020, None, int(target * .52), wisps=False, seed=6)
    root = c.scalp(180, 66, .010)
    P = np.array([root, root + [.012, .052, .060], root + [.030, .118, .062], root + [.046, .178, -.030], root + [.050, .186, -.165], root + [.040, .160, -.290], root + [.046, .172, -.370]])
    c.spring("spring_tail_1", "head", P[0], P[3])
    c.spring("spring_tail_2", "spring_tail_1", P[3], P[6])
    tail = []
    for i in range(7):
        a = i * 2 * np.pi / 7
        off = np.array([math.cos(a), .75 * math.sin(a), .3 * math.sin(a)])
        pts = [p + off * w for p, w in zip(P, (.006, .026, .042, .052, .050, .034, .010))]
        pts[-1] = pts[-1] + [0, 0, .022 * (i % 3)]
        tail.append(B.lock(pts, .035, .26, .55, n=20))
    q = B.hair_piece(c, None, tail, color, .008, .0056, int(target * .26), lo=P.min(0) - .11, hi=P.max(0) + .11)[0]

    def w(V):
        W = np.zeros((len(V), len(B.BONES)))
        h = smooth(.0, .065, np.linalg.norm(V - root, axis=1) - .02)
        t = smooth(P[3][2] + .05, P[3][2] - .07, V[:, 2])
        W[:, B.BI["head"]], W[:, B.BI["spring_tail_1"]], W[:, B.BI["spring_tail_2"]] = 1 - h, h * (1 - t), h * t
        return W
    q.weight = w
    out.append(q)
    ax = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0])
    u = np.cross(ax, [1, 0, 0])
    u /= np.linalg.norm(u)
    v, a = np.cross(ax, u), np.arange(16) * 2 * np.pi / 16
    ctr = P[0] + ax * .036
    out.append(B.tube_piece([ctr + .031 * (math.cos(t) * u + math.sin(t) * v) for t in a], .0130, B.cloth(tie), "head", 9, closed=True))
    locks = []
    for a1, e1, r in ((-52, 6, .018), (-44, 13, .019), (-35, 18, .020), (-25, 22, .020), (-14, 26, .019), (-3, 31, .017)):
        locks.append(B.comb(c, (22, 60), (a1, e1), r, .012, .015, .30, mid=((22 + a1) / 2 + (a1 - 22) * .10, 51), n=14))
    for a1, e1, r in ((35, 27, .018), (45, 19, .018), (53, 9, .017)):
        locks.append(B.comb(c, (22, 60), (a1, e1), r, .010, .014, .30, mid=((22 + a1) / 2 + 6, 49), n=14))
    for s in (1, -1):
        for a0, x, y, z1, r in ((58, .214, -.098, 1.105, .0175), (66, .228, -.066, 1.135, .0150)):
            pts = [c.scalp(s * 40, 40, .006), c.scalp(s * a0, 22, .013), c.scalp(s * (a0 + 3), 4, .014), [s * x, y, 1.205], [s * (x - .010), y - .004, z1]]
            locks.append(B.lock(pts, r, .22, .6, n=16))
    out += B.hair_piece(c, None, locks, color, .008, .0050, int(target * .22))
    return out


def ring_collar(c, color, r=.0105, lift=-.0065):
    """Kerah rib bulat yang menutup tepi lubang leher."""
    P = B.rim(c.top.f0, *c.top.neck)
    P[:, 2] += lift
    return B.tube_piece(P[::2], r, B.cloth(color), closed=True, seg=10)


def wristband(side, color, t=.955, r=.0060, rad=.040):
    ctr, u = B.on_arm(t), np.array([B.ARM[2], 0, -B.ARM[0]])
    a = np.arange(14) * 2 * np.pi / 14
    p = B.tube_piece([ctr + rad * (math.cos(x) * u + math.sin(x) * np.array([0, 1, 0])) for x in a], r, B.cloth(color), "forearm_L", 7, closed=True)
    if side == "R":
        p = p.mirrored()
        p.weight = "forearm_R"
    return p


def hair_braids(c, color=B.HAIR, tie="red", target=8500):
    """Belah tengah, dua kepang di belakang telinga. Kepangnya tulang ayun."""
    hl = [(0, 42), (22, 38), (44, 26), (60, 8), (72, -6), (84, -6), (96, 0), (110, -8), (130, -28), (180, -42)]
    cap = B.scalp_cap(c, hl, .014, 5, lambda az, el, q: -.008 * bump(q[:, 0], 0, .006) * smooth(10, 50, el))
    locks = []
    for s in (1, -1):
        for e0, a0 in ((50, 4), (66, 6), (82, 20)):
            locks.append(B.comb(c, (s * a0, e0), (s * 108, -4), .021, .006, .010, .5, mid=(s * (62 if e0 < 70 else 80), e0 * .62)))
        for a0, e0 in ((172, 80), (174, 66), (175, 52), (176, 38), (176, 24), (176, 10), (176, -4), (174, -20)):
            locks.append(B.comb(c, (s * a0, e0), (s * 114, -8), .021, .000, .004, .5))
        # Poni tipis menyamping.
        for a1, e1 in ((8, 25), (19, 24), (30, 22), (41, 17)):
            locks.append(B.comb(c, (s * 3, 56), (s * a1, e1), .0170, .008, .010, .35, mid=(s * a1 * .55, 46)))
    out = B.hair_piece(c, cap, locks, color, .008, .0056, int(target * .72))
    for s, n in ((1, "L"), (-1, "R")):
        root = c.scalp(s * 112, -10, .012)
        P = np.array([root, root + [s * .030, .004, -.030], root + [s * .040, -.004, -.090], root + [s * .036, -.014, -.160], root + [s * .030, -.020, -.215]])
        n1, n2 = f"spring_braid_{n}_1", f"spring_braid_{n}_2"
        c.spring(n1, "head", P[0], P[2])
        c.spring(n2, n1, P[2], P[4])
        # Tiga untai yang saling melewati, dihitung langsung biar polanya rapi.
        m = 40
        C, u = B.spline(P, m), np.linspace(0, 1, m)
        rad = .021 * (1 - .30 * u)
        fs = []
        for k in range(3):
            a = u * 15 + k * 2 * np.pi / 3
            off = np.stack([np.sin(a), .55 * np.sin(2 * a), 0 * a], 1) * (rad * .95)[:, None]
            fs.append(B.path(C + off, rad * .78))
        end = root + np.array([s * .028, -.022, -.225])
        tuft = B.lock([end, end + [s * .006, -.004, -.030], end + [s * .002, 0, -.062]], .021, .25, .55)
        g = B.bounded(lambda Q: smin(B.union(fs, .004)(Q), tuft(Q), .006), np.concatenate([P, [end + [0, 0, -.07]]]), .06)
        lo, hi = P.min(0) - .07, P.max(0) + .07
        lo[2] -= .08
        q = B.sdf_piece(g, lo, hi, B.hair_mat(color), .0048, int(target * .24), "head", relax=2)
        q.C = B.ao(g, q.V, q.N, .85, B.HAIR_AO)

        def w(V, n1=n1, n2=n2, z1=P[2][2], z0=P[1][2]):
            W = np.zeros((len(V), len(B.BONES)))
            h, t = smooth(z0 + .03, z0 - .035, V[:, 2]), smooth(z1 + .035, z1 - .035, V[:, 2])
            W[:, B.BI["head"]], W[:, B.BI[n1]], W[:, B.BI[n2]] = 1 - h, h * (1 - t), h * t
            return W
        q.weight = w
        out.append(q)
        a = np.arange(12) * 2 * np.pi / 12
        m2 = B.cloth(tie)
        out.append(B.tube_piece([end + [.018 * math.cos(t), .018 * math.sin(t), .002] for t in a], .0075, m2, w, 7, closed=True))
        for d in (1, -1):     # pita
            k = end + [0, -.022, .002]
            out.append(B.tube_piece([k, k + [d * .020, -.004, .014], k + [d * .040, -.002, .010], k + [d * .040, -.002, -.010], k + [d * .020, -.004, -.012], k],
                                    [.005, .008, .009, .009, .008, .005], m2, w, 7))
    return out


def hair_sides(c, color, target=3200):
    """Rambut cepak yang cuma kelihatan di bawah peci atau caping."""
    hl = [(0, 40), (22, 38), (44, 28), (60, 12), (72, -4), (80, -8), (90, 4), (104, 2), (118, -20), (140, -34), (180, -38)]
    cap = B.scalp_cap(c, hl, .010, 5)
    locks = [B.comb(c, (az, 34), (az, float(B.hairline_fn(np.array(hl, float))(az)) + 3), .0165, .002, .005, .5, root=.8) for az in np.arange(-176, 180, 11) if abs(az) > 58]
    p = B.hair_piece(c, cap, locks, color, .007, .0056, target)[0]
    keep = p.V[p.F][:, :, 2].min(1) < 1.43       # atasnya ketutup topi
    p.F = p.F[keep]
    return [B.cull(p, lambda P: np.ones(len(P)), 0)]


def hair_mop(c, color="#33261F", target=5600):
    """Potongan mangkok berantakan khas anak laki-laki: poni tebal jatuh ke dahi."""
    rng = np.random.default_rng(11)
    hl = [(0, 30), (25, 28), (44, 20), (58, 8), (70, -4), (80, -6), (92, 6), (106, 4), (120, -18), (142, -32), (180, -36)]
    cap, hf = B.scalp_cap(c, hl, .020, 6), B.hairline_fn(np.array(hl, float))
    locks = []
    for az in np.arange(-176, 180, 13):
        e = float(hf(az))
        locks.append(B.comb(c, (az * .8 + 10, 76), (az + rng.uniform(-3, 3), e + (rng.uniform(-7, -1) if abs(az) < 50 else 1)), .0275, .010, .013, .28, n=12, root=.45))
    return B.hair_piece(c, cap, locks, color, .009, .0058, target)


def hair_low_bun(c, color="#3A2B24", tie="#C98B4E", target=9600):
    """Cepol rendah di tengkuk, belah samping, dua helai membingkai muka."""
    hl = [(0, 40), (22, 37), (44, 25), (60, 8), (72, -6), (84, -6), (96, 2), (110, -6), (130, -28), (180, -42)]
    cap = B.scalp_cap(c, hl, .020, 5, lambda az, el, q: -.010 * bump(q[:, 0], .045, .007) * smooth(20, 60, el) * (q[:, 1] < .06))
    part, locks = 14, []
    for s in (1, -1):
        for e0, t in ((46, 0), (58, .3), (70, .6), (82, 1)):
            locks.append(B.comb(c, (part + s * 4, e0), (s * 166, -6 + 8 * t), .024, .004, .006, .6, mid=(s * (84 + 20 * t), 14 + 46 * t), n=16))
        for a1, x, y, z1, r in ((56, .216, -.094, 1.120, .0150),):
            pts = [c.scalp(part + s * 6, 56, .012), c.scalp(s * 38, 36, .018), c.scalp(s * a1, 14, .015), [s * x, y, 1.215], [s * (x - .006), y + .010, z1]]
            locks.append(B.lock(pts, r, .20, .7, n=18))
    root = c.scalp(180, -8, .010)
    ctr = root + [0, .046, -.006]
    locks.append(B.ell(ctr, (.066, .052, .060)))
    for i in range(4):
        a = i * np.pi / 2 + np.linspace(0, 3.6, 9)
        rr = np.linspace(.060, .012, 9)
        pts = ctr + np.stack([rr * np.cos(a), .020 + .030 * np.linspace(0, 1, 9), rr * np.sin(a) * .92], 1)
        locks.append(B.lock(pts, .0200, .5, .7, n=16))
    out = B.hair_piece(c, cap, locks, color, .010, .0056, target)
    a = np.arange(16) * 2 * np.pi / 16
    out.append(B.tube_piece([root + [.058 * math.cos(t), .010, .052 * math.sin(t) - .004] for t in a], .0085, B.cloth(tie), "head", closed=True))
    gold = B.cmat("metal_gold", "#D9A441", .35)
    return out + [B.ball_piece((s * .236, -.006, 1.165), (.015, .015, .015), gold, "head", 1) for s in (1, -1)]


# ---------------------------------------------------------------- sekolah

def tie(c, color="#A93C34", z0=.915, z1=.690):
    """Dasi pendek anak SD, nempel mengikuti baju."""
    f, fr = c.top.f0, c.top.front
    m = B.cloth(color)
    kn = fr(0, z0) + [0, -.006, 0]
    zs = np.linspace(z0 - .008, z1, 6)
    return [B.ball_piece(kn, (.034, .022, .028), m, "chest", 2),
            B.strap_piece(f, [fr(0, z) for z in zs], [.010, .014, .018, .021, .022, .009], m, .0045, .005, "body", n=26)]


def socks(c, top=.165, color="white"):
    b = c.b
    leg = B.leg_sdf(b, .0055, top, .06)
    f = lambda P: smax(smax(leg(P) - .0022 * bump(P[:, 2], top - .008, .007), P[:, 2] - top, .005), .045 - P[:, 2], .005)
    p = B.sdf_piece(f, (.0, -.10, .04), (.20, .12, top + .03), B.cloth(color), .0056, 420, "body")
    return [p, p.mirrored()]


def school_bag(c, color="#3F6E9A", trim="#E0A63A"):
    """Tas sekolah kecil. Node terpisah supaya bisa dilepas."""
    t, m, mt = c.top, B.cloth(color), B.cloth(trim)
    back = t.front(0, .74, back=True)[1]
    y = back + .050
    bag = B.union([B.rbox((0, y, .745), (.100, .050, .125), .042), B.rbox((0, y - .008, .800), (.088, .042, .085), .040)], .03)
    pk = lambda P: smax(B.rbox((0, y + .046, .700), (.072, .028, .060), .024)(P), -(bag(P) + .01), .01)
    flap = lambda P: smax(bag(P) - .006, .800 + 1.2 * np.maximum(y + .02 - P[:, 1], 0) - P[:, 2] + .02 * (np.abs(P[:, 0]) / .09) ** 2, .010)
    out = [B.sdf_piece(bag, (-.14, back - .03, .58), (.14, y + .09, .92), m, .0068, 1100, "chest"),
           B.cull(B.sdf_piece(flap, (-.14, back - .03, .74), (.14, y + .10, .93), mt, .0066, 700, "chest"), bag, .002),
           B.cull(B.sdf_piece(pk, (-.10, y, .61), (.10, y + .11, .79), mt, .0066, 500, "chest"), bag, .002)]
    out.append(B.tube_piece([(-.026, y - .014, .876), (-.022, y - .012, .900), (.022, y - .012, .900), (.026, y - .014, .876)], .007, mt, "chest", 7))
    for s in (1, -1):
        q = np.array([(s * .064, back + .010, .862), (s * .092, .050, .955), (s * .100, .0, .980), (s * .102, -.06, .945), (s * .106, -.13, .860),
                      (s * .114, -.14, .780), (s * .140, -.09, .705), (s * .160, -.0, .672), (s * .130, .09, .660), (s * .074, back + .01, .655)])
        out.append(B.strap_piece(t.torso_only, q, [.015, .018, .019, .019, .018, .014, .009, .008, .008, .009], mt, .0058, .0050, "chest", n=48))
    return out


# ---------------------------------------------------------------- handuk dan gendongan

def neck_towel(c, color="#E9DCC4", stripe="#B5574A"):
    """Handuk kecil melingkar di leher, dua ujungnya jatuh di dada."""
    f = c.top.f0
    pts = [(.066, -.2, .735), (.070, -.17, .800), (.076, -.15, .870), (.092, -.10, .940), (.100, -.02, .985), (.080, .070, .995), (0, .105, .985),
           (-.080, .070, .995), (-.100, -.02, .985), (-.094, -.10, .940), (-.082, -.15, .870), (-.078, -.17, .815), (-.076, -.2, .770)]
    p = B.strap_piece(f, pts, [.030, .029, .027, .025, .023, .024, .025, .024, .023, .025, .027, .029, .030], B.cloth(color, "towel"), .0095, .0075, "body", n=84)
    a, b_ = (np.array(clay.linear(h)[:3]) for h in (color, stripe))

    def paint(P, N, piece):
        L = np.where(P[:, 0] > 0, .735, .770)
        k = np.maximum(bump(P[:, 2] - L, .030, .006) > .5, bump(P[:, 2] - L, .050, .004) > .5) * (P[:, 1] < 0)
        return a * (1 - k[:, None]) + b_ * k[:, None]
    return [B.painted(p, paint, 512)]


def baby_sling(c, paint, base="#6B4630", skin="skin_1", cap="#EBCB8B"):
    """Bayi tidur di gendongan jarik. Semuanya satu benda kaku yang ikut `chest`."""
    t = c.top
    f = t.torso_only
    y0 = t.front(0, .74)[1]
    R = np.array(Quaternion((0, 1, 0), math.radians(24)).to_matrix())
    ctr = np.array([.022, y0 - .050, .735])
    pouch0 = B.ell(ctr, (.158, .088, .090), R)
    head = np.array([-.088, y0 - .078, .838])

    def pouch(P):
        q = (P - ctr) @ R
        d = smin(pouch0(P), f(P) + .006, .050)
        d = np.maximum(d, -(f(P) + .012))
        # Lipatan kain memanjang dari pundak ke pinggul.
        d = d + .0032 * np.sin(q[:, 2] * 105 + 1.2 * np.sin(q[:, 0] * 16)) * smooth(.12, .02, np.abs(q[:, 0]) - .03)
        d = smax(d, -(np.linalg.norm((P - head) / [1, 1, 1], axis=1) - .079), .012)
        return smax(d, pouch0(P) - .030, .02)
    mat = B.cloth(base, "jarik")
    p = B.sdf_piece(pouch, (-.21, y0 - .18, .60), (.23, .02, .92), mat, .0060, 2600, "chest")
    p = B.cull(p, lambda P: f(P) + .003, .001)
    out = [B.painted(p, paint)]
    ring = [(-.094, -.17, .850), (-.106, -.12, .930), (-.110, -.01, .990), (-.090, .09, .940), (-.020, .14, .850), (.075, .14, .765), (.155, .05, .715), (.170, -.05, .705), (.125, -.13, .715)]
    st = B.strap_piece(c.top.f0, ring, [.040, .036, .032, .036, .040, .040, .036, .034, .040], B.cloth(base, "jarik_strap"), .0080, .0075, "chest", n=76)
    out.append(B.painted(st, paint, 512))
    # Bayi: kepala bulat, topi rajut, mata terpejam.
    sk = B.cmat("skin_baby", skin, .62)
    tilt = np.array(Quaternion((0, 1, 0), math.radians(-30)).to_matrix()) @ np.array(Quaternion((1, 0, 0), math.radians(14)).to_matrix())
    at = lambda x, y, z: head + tilt @ np.array([x, y, z])
    hs = B.union([B.ell(head, (.074, .070, .071), tilt), B.ell(at(.030, -.036, -.022), (.030, .026, .024), tilt), B.ell(at(-.030, -.036, -.022), (.030, .026, .024), tilt)], .03)
    hd = lambda P: smin(hs(P), B.ell(at(0, -.070, -.010), (.0105, .009, .008), tilt)(P), .008)
    h = B.sdf_piece(hd, head - .10, head + .10, sk, .0056, 900, "chest", ao_strength=.3)
    q = (h.V - head) @ tilt
    k = np.exp(-(((np.abs(q[:, 0]) - .040) / .018) ** 2 + ((q[:, 2] + .020) / .015) ** 2)) * (q[:, 1] < 0) * .65
    h.C = h.C * (1 - k[:, None] * np.array([.02, .42, .42]))
    out.append(h)
    knit = lambda P: smax(hs(P) - .0060 - .0010 * np.sin(np.arctan2(((P - head) @ tilt)[:, 0], ((P - head) @ tilt)[:, 1]) * 22), .016 - .25 * ((P - head) @ tilt)[:, 1] - ((P - head) @ tilt)[:, 2], .007)
    out.append(B.cull(B.sdf_piece(knit, head - .11, head + .11, B.cloth(cap), .0056, 700, "chest"), hs, .002))
    out.append(B.ball_piece(at(0, .012, .084), (.028, .028, .026), B.cloth(cap), "chest", 1))
    ink = B.cmat("hair_brow", "#2A211E", .7)
    for s in (1, -1):
        e = B.snap_to(hd, [at(s * (.026 + dx), -.075, -.004 - .0055 * (1 - (dx / .013) ** 2)) for dx in (-.013, -.0065, 0, .0065, .013)], .0004)
        out.append(B.tube_piece(e, [.0010, .0017, .0019, .0017, .0010], ink, "chest", 5))
    mo = B.snap_to(hd, [at(x, -.075, -.032 - .002 * (1 - (x / .009) ** 2)) for x in (-.009, 0, .009)], .0002)
    out.append(B.tube_piece(mo, [.0010, .0018, .0010], B.cmat("skin_lip", "#B4604F", .7), "chest", 5))
    out.append(B.ball_piece(at(.056, -.056, -.058), (.036, .032, .032), sk, "chest", 2))     # kepalan
    return out


# ---------------------------------------------------------------- motif

def side_stripe(base, line, w=.0055, gap=.010):
    """Dua garis di sisi luar celana olahraga."""
    a, b_ = (np.array(clay.linear(h)[:3]) for h in (base, line))

    def fn(P, N, piece):
        ax = np.interp(P[:, 2], [.075, .285, .5], [.012, -.008, .0])
        d = np.abs(np.abs(P[:, 1] - ax) - gap) - w
        k = (1 - smooth(-.0008, .0008, d)) * (N[:, 0] * np.sign(P[:, 0]) > .35) * (np.abs(P[:, 0]) > .09)
        return a * (1 - k[:, None]) + b_ * k[:, None]
    return fn


def hem_embroidery(base, line, hem, b):
    """Bordir tipis di atas kelim gamis dan ujung lengan."""
    a, l = (np.array(clay.linear(h)[:3]) for h in (base, line))

    def fn(P, N, piece):
        ph = np.arctan2(P[:, 0], -P[:, 1])
        z = P[:, 2] - hem
        u = (ph * 26 / (2 * np.pi)) % 1 - .5
        k = np.maximum(bump(z, .020, .0022), bump(z, .052, .0022))
        k = np.maximum(k, 1 - smooth(.85, 1.1, np.hypot(np.abs(u) * 1.0 / .30, (z - .036) / .0085)))
        q = P.copy()
        q[:, 0] = np.abs(q[:, 0])
        t = (q - B.on_arm(.95)) @ B.ARM
        k = np.maximum(k, np.maximum(bump(t, -.012, .002), bump(t, -.024, .002)) * (q[:, 0] > .3))
        return a * (1 - .85 * k[:, None]) + l * .85 * k[:, None]
    return fn


# ---------------------------------------------------------------- uji

CLIPS = [("walk", .15), ("walk", .62), ("sit_idle", 1.0), ("wave", 1.2), ("phone_call", 2.0), ("talk_a", 1.5), ("squat_idle", 1.0), ("sweep", 1.0)]


def seat_dip(c):
    """Titik terendah kain di atas dudukan, satuan rangka. Dudukan 0,34."""
    B.pose_clip(c.rig, "sit_idle", 1.0)
    dg = bpy.context.evaluated_depsgraph_get()
    for n in ("outfit",):
        me = c.objects[n].evaluated_get(dg).to_mesh()
        V = np.array([v.co for v in me.vertices])
        for y in (.06, .12, .18, .24):
            s = V[np.abs(V[:, 1] - y) < .03]
            print(f"  duduk y={y:.2f} terendah z={s[:, 2].min() if len(s) else 9:.3f}")
    B.clear_pose(c.rig)


def sheet(c, folder="characters", parts=None):
    """Lembar pratinjau: turn, face, clip. Bagian `quick` cuma empat gambar cepat."""
    out = clay.GLB / folder / "preview"
    out.mkdir(parents=True, exist_ok=True)
    os.makedirs(B.SCRATCH, exist_ok=True)
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parts = parts or args or ["turn", "face", "clip"]
    tmp = lambda n: f"{B.SCRATCH}/{c.name}__{n}.jpg"
    rig, s = c.rig, c.scale
    basic = [p for p in parts if p in ("turn", "face")]
    if basic:
        B.sheet(c, basic, out)
    if "quick" in parts:
        fs = [B.shot(tmp(f"q{v}"), v, (900, 1180), s) for v in (0, 35, 90, 180)]
        fs += [B.face_shot(tmp(f"qf{v}"), s, v, (900, 940)) for v in (0, 35, 80)]
        B.set_morphs(c.objects["face"], smile=.7, mouth_A=1)
        fs.append(B.face_shot(tmp("qf_talk"), s, 20, (900, 940)))
        B.set_morphs(c.objects["face"])
        B.montage(fs, f"{B.SCRATCH}/{c.name}_quick.jpg", 4)
    if "clip" in parts:
        seat_dip(c)
        fs = []
        for n, t in CLIPS:
            B.pose_clip(rig, n, t)
            # Kursi ikut skala badan, karena clipnya juga begitu.
            seat = clay.box("tmp_seat", (.38 * s, .36 * s, .03), (0, .26 * s, .34 * s - .015), B.cloth("wood")) if n == "sit_idle" else None
            for v in (28, 100, -150):
                fs.append(B.shot(tmp(f"{n}{t}_{v}"), v, (620, 760), s, (0, 0, .78), 5.2))
            if seat:
                bpy.data.objects.remove(seat)
        B.clear_pose(rig)
        B.montage(fs, out / f"{c.name}_clips.jpg", 6)
