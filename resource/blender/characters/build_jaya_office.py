"""Jaya versi kantor: kemeja biru pudar dimasukkan ke celana bahan, sabuk, pantofel, lanyard.

    Blender -b --factory-startup -P build_jaya_office.py [-- turn face pose clip]

Orangnya diambil langsung dari build_jaya.build(), cuma bajunya yang diganti.
Jadi kalau muka atau rambut Jaya diubah, versi kantornya ikut berubah juga.
"""
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras_cast as E
from extras_cast import B
import build_jaya
import bpy
import clay
import numpy as np

SHIRT, PANTS, LEATHER, SOLE, STRAP = "#B3C8D0", "#454958", "#7A4A30", "#40302A", "#3F7F7C"
WAIST = .602


class TuckedBuild(B.Build):
    """Kemeja yang dimasukkan: menggembung sedikit di atas sabuk, lalu menyempit ke
    dalam celana. Lebihnya itu yang bikin kebaca agak kebesaran."""
    def keys(self, e=0.0):
        g = lambda z: float(np.interp(z, [.56, .600, .635, .72, .86], [-.022, -.013, .008, .007, .002]))
        k = super().keys(e)
        z = np.array([q[0] for q in k])
        # Irisan aslinya jarang-jarang di pinggang, jadi ditambah biar lekuknya tajam.
        zs = sorted({*z, .56, .585, .600, .615, .635, .66})
        return [(q, *(float(np.interp(q, z, [r[i] for r in k])) + (g(q) if i < 3 else 0) for i in (1, 2, 3))) for q in zs]


class SeatBuild(B.Build):
    """Pantat celana yang turun landai ke paha. Hoodie biasanya menutupi bagian ini;
    begitu kemejanya dimasukkan, irisan aslinya kelihatan seperti rak."""
    def keys(self, e=0.0):
        g = lambda z: float(np.interp(z, [.40, .47, .53, .58], [.034, .020, .005, 0]))
        return [(z, w, d - g(z), y) for z, w, d, y in super().keys(e)]


def at_waist(b, mode="body"):
    """Bobot badan tanpa tarikan paha di sekitar sabuk. Ban pinggang asli diam waktu
    orangnya duduk; kalau ikut paha, kepala sabuknya terjungkit ke depan."""
    def w(P):
        W = B.skin_weights(P, b, mode)
        legs = [B.BI[f"{n}_{q}"] for n in ("thigh", "shin", "foot", "toe") for q in "LR"]
        k = B.smooth(.592, .520, P[:, 2])[:, None]
        W[:, B.BI["hips"]] += (W[:, legs] * (1 - k)).sum(1)
        W[:, legs] *= k
        return W
    return w


def pants(c):
    b = c.b
    c.b = SeatBuild(**vars(b))
    out = B.trousers(c, PANTS, waist=WAIST, hem=.046, ease=.016, flare=.002, stack=.0036)
    c.b = b

    def w(P):
        # Di selangkangan perpindahan paha kiri ke kanan dibuat lebar. Kalau
        # sempit, kainnya terpilin jadi benjolan tiap kali melangkah.
        W = at_waist(b, "legs")(P)
        i, j = B.BI["thigh_L"], B.BI["thigh_R"]
        k, tot = B.smooth(.435, .480, P[:, 2]), W[:, i] + W[:, j]
        s = B.smooth(-.085, .085, P[:, 0])
        W[:, i] = W[:, i] * (1 - k) + tot * s * k
        W[:, j] = W[:, j] * (1 - k) + tot * (1 - s) * k
        return W
    out[0].weight = w
    return out


def rigid(c, ctr):
    """Satu bobot untuk semua titik: bendanya ikut kain di ctr tanpa ikut melengkung."""
    w = at_waist(c.b)(np.array([ctr], float))
    return lambda P: np.repeat(w, len(P), 0)


def shirt(c):
    b = c.b
    c.b = TuckedBuild(**vars(b))
    out = B.shirt(c, SHIRT, sleeve=.94, ease=.022, hem=.550, collar="#BED0D7", buttons="#F3E8D2", target=6000)
    c.b = b
    return out


def cuffs(c, color):
    """Manset polos dengan satu kancing, bukan rib seperti jaket."""
    b, t = c.b, c.top.sleeve
    end = B.on_arm(t)
    d = end - B.on_arm(t - .05)
    d /= np.linalg.norm(d)
    r = b.forearm * .82 + .0165
    out = B.path([end - d * .020, end + d * .024], [r + .0035, r])
    inn = B.path([end - d * .03, end + d * .07], [r - .006, r - .007])

    def f(P):
        s = (P - end) @ d
        k = B.smax(out(P) + .0012 * B.bump(np.abs(s - .002), .017, .0022), np.maximum(s - .024, -.020 - s), .006)
        return B.smax(k, -inn(P), .004)
    p = B.sdf_piece(f, end - .08, end + .08, B.cloth(color), .0046, 560)
    u = np.array([-d[2], 0, d[0]]) * .35 + np.array([0, .94, 0])
    q = B.snap_to(out, [end + d * .004 + u * r], .002)[0]
    k = B.button(q, B.cloth("#F3E8D2"), .0048)
    return [p, k, p.mirrored(), k.mirrored()]


def belt(c, f, z=.586, w=.0145):
    a = np.arange(30) * 2 * np.pi / 30
    ring = np.stack([np.sin(a) * .19, -np.cos(a) * .15, np.full(30, z)], 1)
    out = [B.strap_piece(f, ring, w, B.cloth("#5B3A2A"), .0052, .0022, at_waist(c.b), closed=True, n=64)]
    # Kepala sabuk: bingkai persegi tipis, sedikit di depan kulitnya.
    y = B.snap_to(f, [(0, -.2, z)], 0)[0][1]
    fr = B.rbox((0, y - .0085, z), (.0215, .0045, .0185), .005)
    hole = B.rbox((0, y - .0085, z), (.0135, .03, .0105), .003)
    g = lambda P: B.smax(fr(P), -hole(P), .002)
    out.append(B.sdf_piece(g, (-.035, y - .03, z - .03), (.035, y + .015, z + .03), B.cmat("metal_buckle", "#C9B48A", .38), .0032, 420, rigid(c, (0, y, z))))
    # Tali sabuk celana, dua di depan dan dua di samping belakang.
    for x, yy in ((.074, -.2), (.108, .16)):
        P = B.snap_to(f, [(x, yy, z + .020), (x, yy, z), (x, yy, z - .022)], .0045)
        q = B.strap_piece(f, P, .0062, B.cloth(PANTS), .0036, .0058, at_waist(c.b), n=8)
        out += [q, q.mirrored()]
    return out


def loafers(c, h=.024):
    """Pantofel: ujung agak panjang, ban di punggung kaki, sol tipis berhak."""
    c.lift = h
    m, ms = B.cloth(LEATHER), B.cloth(SOLE)
    up = B.union([B.ell((.097, .026, h + .028), (.039, .042, .042)),
                  B.path([(.097, .010, h + .054), (.099, -.045, h + .038), (.101, -.095, h + .022)], [.041, .041, .035]),
                  B.ell((.1010, -.120, h + .012), (.043, .054, .031))], .030)
    ank = B.path([(.097, .012, h + .05), (.097, .012, .3)], .034)

    def upper(P):
        d = up(P)
        # Jahitan pinggir lidah, ciri pantofel: garis U di punggung kaki.
        r = np.hypot((P[:, 0] - .1005) / .026, (P[:, 1] + .070) / .052) - 1
        d = d + .0022 * B.bump(r * .03, 0, .0026) * (P[:, 1] < -.055) * B.smooth(h + .02, h + .035, P[:, 2])
        return B.smax(B.smax(d, h * .5 - P[:, 2], .006), -B.smax(ank(P), h + .050 - P[:, 2], .01), .007)
    s0, s1 = B._sole(.0055), B._sole(-.001)

    def sole(P):
        Q = P.copy()
        Q[:, 1] = np.where(P[:, 1] < -.10, -.10 + (P[:, 1] + .10) * .90, P[:, 1])
        plate = B.smax(s0(Q), np.abs(P[:, 2] - h * .74) - h * .26, .004)
        heel = B.smax(B.smax(s1(Q), P[:, 1].copy() * -1 - .008, .006), np.abs(P[:, 2] - h * .42) - h * .42, .004)
        front = B.smax(B.smax(s1(Q), P[:, 1] + .050, .008), np.abs(P[:, 2] - h * .36) - h * .36, .006)
        return np.minimum(np.minimum(plate, heel), front)
    band = lambda P: B.smax(B.smax(up(P) - .0040, np.abs(P[:, 1] + .056 + .25 * (P[:, 2] - h - .05)) - .0135, .004), h * 1.1 - P[:, 2], .004)
    out = [B.sdf_piece(upper, (.03, -.21, .0), (.17, .12, .18), m, .0050, 1500),
           B.sdf_piece(sole, (.02, -.21, -.01), (.18, .11, h + .02), ms, .0050, 800),
           B.cull(B.sdf_piece(band, (.03, -.11, .0), (.17, .0, .13), B.cloth("#66402B"), .0046, 420), up, .001)]
    return out + [p.mirrored() for p in out]


def id_art():
    """Gambar kartu, dibuat ulang tiap jalan. Polos: merek dan garis kosong saja."""
    p = Path(B.SCRATCH)
    p.mkdir(parents=True, exist_ok=True)
    out = p / "id_nusa.png"
    font = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"
    subprocess.run(["/opt/homebrew/bin/magick", "-size", "384x512", "xc:#F1E6CF", "-fill", "#3F8F88", "-draw", "rectangle 0,0 384,150",
                    "-fill", "#F1E6CF", "-draw", "roundrectangle 168,40 216,64 12,12", "-font", font, "-gravity", "north",
                    "-fill", "#2F6F6C", "-pointsize", "80", "-annotate", "+0+182", "NUSA", "-annotate", "+0+262", "KARYA", "-pointsize", "66", "-annotate", "+0+348", "DIGITAL",
                    "-fill", "#E0A63A", "-draw", "roundrectangle 92,446 292,462 8,8", str(out)], check=True)
    im = bpy.data.images.load(str(out))
    im.pack()
    return B.cmat("cloth_id_card", "#FFFFFF", .6, im)


def lanyard(c, low=.784):
    """Tali rebah di kemeja dan lewat di bawah kerah. Talinya berbobot badan seperti
    kemejanya; kartunya memakai satu bobot yang sama untuk semua titik, jadi tetap
    kaku tapi tidak pernah tertinggal di dalam perut waktu badannya membungkuk."""
    f = c.top.f0
    L = [(.004, -.2, low), (.030, -.19, low + .045), (.066, -.16, .880), (.090, -.09, .950), (.088, .0, .982), (.052, .072, .992)]
    pts = L + [(0, .090, .988)] + [(-x, y, z) for x, y, z in L[::-1]]
    out = [B.strap_piece(f, pts, .0066, B.cloth(STRAP), .0024, .0034, "body", n=84)]
    w, h, th = .036, .047, .0034
    ctr = np.array([0, 0, low - .012 - h])
    zs = np.linspace(ctr[2] - h, low, 9)
    ys = np.array([c.top.front(x, z)[1] for z in zs for x in (-w, 0, w)])
    ctr[1] = ys.min() - .0075 - th      # di depan kancing dan lekuk kemeja mana pun
    W = rigid(c, (0, ctr[1] + .02, ctr[2]))
    card = B.rbox(ctr, (w, th, h), .0032)
    lo, hi = ctr - [w + .02, .02, h + .02], ctr + [w + .02, .02, h + .02]
    out.append(B.sdf_piece(card, lo, hi, B.cloth("#F1E6CF"), .0044, 300, W))
    n, m = 7, 9
    U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, m))
    P = np.stack([ctr[0] + U.ravel() * (w - .0024), np.full(U.size, ctr[1] - th - .0007), ctr[2] + V.ravel() * (h - .0024)], 1)
    uv = np.stack([U.ravel(), V.ravel()], 1) * .5 + .5
    F = [t for i in range(m - 1) for j in range(n - 1) for a in [i * n + j] for t in ((a, a + 1, a + n + 1), (a, a + n + 1, a + n))]
    out.append(B.Piece(P, np.array(F), id_art(), np.tile([0, -1.0, 0], (len(P), 1)), np.ones((len(P), 3)), W, uv[np.array(F)]))
    # Penjepit dari ujung tali ke lubang kartu.
    top = np.array([0, c.top.front(0, low)[1] - .006, low + .002])
    out.append(B.tube_piece([top, [0, ctr[1] - .001, low - .006], ctr + [0, -.001, h - .004]], [.0052, .0046, .0040], B.cmat("metal_clip", "#B9B2A4", .4), W, 8))
    return out


def build():
    c = build_jaya.build()
    c.name = c.rig.name = "jaya_office"
    for n in ("outfit", "body", "prop_backpack"):
        del c.nodes[n]
    del c.top
    # Celana dulu: selama c.top belum ada, pinggangnya tidak dikempiskan masuk ke baju.
    trousers = pants(c)
    waist = B.loft(c.b.keys(.016), 2.25)
    s = shirt(c)
    for p in s:
        p.weight = at_waist(c.b)
    s[0] = B.cull(s[0], lambda P: np.maximum(waist(P), P[:, 2] - WAIST + .010), .004)
    c.add("outfit", s, cuffs(c, SHIRT), trousers, belt(c, waist), loafers(c), lanyard(c))
    c.add_skin(arm_from=.80)
    return c


CLIPS = [("idle", 1.0, None), ("walk", .15, None), ("walk", .62, None), ("sit_idle", 1.0, .34), ("typing", 1.0, .34), ("typing", 3.0, .34), ("sit_talk", 2.0, .34),
         ("bow_salim", 1.6, None), ("phone_look", 2.0, None)]


if __name__ == "__main__":
    E.run(build(), CLIPS)
