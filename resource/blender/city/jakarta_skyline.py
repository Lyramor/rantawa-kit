"""Latar kota: menara kaca, gedung sedang, dan gugusan atap kampung.

Menara tidak pakai tekstur. Tiap jendela satu muka datar, sebagian masuk material
glow_window supaya malam hari menyala acak tanpa kerja tambahan di runtime.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jakarta_kit import *  # noqa: F403


def rrect(w, d, r, n=3):
    """Garis tepi kotak membulat, searah jarum jam terbalik, plus normalnya."""
    out = []
    for q, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for i in range(n + 1):
            a = -math.pi / 2 + q * math.pi / 2 + i / n * math.pi / 2
            out.append((sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)))
    return out


def ellipse(w, d, n=20):
    return [(w / 2 * math.cos(2 * math.pi * i / n - math.pi / 2), d / 2 * math.sin(2 * math.pi * i / n - math.pi / 2)) for i in range(n)]


def loft(k, mat, rings, cap=True):
    """Kulit antar cincin [(poligon, z), ...]. Cincin digandakan di tepi tajam."""
    n = len(rings[0][0])
    V = [(x, y, z) for ring, z in rings for x, y in ring]
    F = []
    for r in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            F.append([r * n + i, r * n + j, (r + 1) * n + j, (r + 1) * n + i])
    k.add(mat, V, F)
    if cap:
        ring, z = rings[-1]
        k.add(mat, [(x, y, z) for x, y in ring], [list(range(n))])


def scale(poly, s):
    return [(x * s, y * s) for x, y in poly]


def slab(k, mat, poly, z0, z1, b=.35):
    loft(k, mat, [(poly, z0), (poly, z1 - b), (scale(poly, 1 - b / 12), z1)])


def panes(k, poly, z0, z1, floors, cols, glass="glass_tower", lit=.3, off=.06, fill=(.78, .62), skip=None, tilt=None):
    """Kisi jendela di sisi lurus poligon. cols = kira-kira lebar satu jendela (m)."""
    n = len(poly)
    fh = (z1 - z0) / floors
    for e in range(n):
        a, b = Vector(poly[e]), Vector(poly[(e + 1) % n])
        L = (b - a).length
        m = int(L / cols)
        if m < 1:
            continue
        t = (b - a) / L
        nx, ny = t.y * off, -t.x * off
        for f in range(floors):
            for c in range(m):
                if skip and skip(e, f, c, m):
                    continue
                u0 = (c + .5 - fill[0] / 2) * L / m
                u1 = (c + .5 + fill[0] / 2) * L / m
                za, zb = z0 + fh * (f + .5 - fill[1] / 2), z0 + fh * (f + .5 + fill[1] / 2)
                q = k.rng.random()
                mat = glass if q > lit else "glow_window" if q > lit * .4 else "glow_window_b"
                p, r = a + t * u0, a + t * u1
                k.quad(mat, [(p.x + nx, p.y + ny, za), (r.x + nx, r.y + ny, za), (r.x + nx, r.y + ny, zb), (p.x + nx, p.y + ny, zb)])


def bands(k, mat, poly, z0, z1, n, h=.5, out=1.02):
    fh = (z1 - z0) / n
    p = scale(poly, out)
    for i in range(n + 1):
        loft(k, mat, [(p, z0 + i * fh - h / 2), (p, z0 + i * fh + h / 2)])
        m = len(p)
        for z, rev in ((z0 + i * fh - h / 2, True),):
            k.add(mat, [(x, y, z) for x, y in p], [list(range(m))[::-1]])


def podium(k, w, d, h, mat="tower_sand"):
    p = rrect(w, d, 1.2)
    slab(k, mat, p, 0, h)
    panes(k, p, .8, h - .8, max(1, int(h / 4)), 3.2, "glass_dark", .5)


def roofbits(k, z, w, d, mast=0):
    k.box("tower_grey", (w * .4, d * .4, 3), (w * .05, 0, z), .3)
    k.box("tower_white", (w * .16, d * .2, 1.6), (-w * .28, d * .15, z), .2)
    k.cyl("tower_grey", w * .06, 1.8, (w * .33, -d * .22, z), 10)
    if mast:
        k.cyl("tower_white", .35, mast, (w * .1, 0, z + 3), 8)
        k.ball("glow_red", (1.1, 1.1, 1.1), (w * .1, 0, z + 3 + mast), 8)


def tower_a(k):
    """Pelat kaca lebar dengan sirip mendatar."""
    podium(k, 34, 26, 9)
    p = rrect(26, 16, 2.4)
    slab(k, "tower_blue", p, 8.5, 104)
    panes(k, p, 11, 102, 22, 2.6, lit=.28, fill=(.86, .6))
    bands(k, "tower_white", p, 11, 102, 11, .7, 1.03)
    roofbits(k, 104, 24, 14, 12)


def tower_b(k):
    """Menara bundar dengan mahkota terbuka."""
    p = ellipse(21, 21, 24)
    podium(k, 27, 27, 8, "tower_white")
    slab(k, "tower_teal", p, 7.5, 88)
    panes(k, p, 10, 86, 19, 2.4, "glass_tower_b", .3, fill=(.8, .62))
    bands(k, "tower_white", p, 10, 86, 19, .45, 1.02)
    for i in range(24):
        x, y = p[i]
        k.box("tower_white", (.5, .5, 9), (x * .93, y * .93, 87), .12, rot=(0, 0, 2 * math.pi * i / 24))
    loft(k, "tower_white", [(scale(p, .97), 95), (scale(p, .97), 96.4), (scale(p, .86), 96.4), (scale(p, .86), 95)], False)
    roofbits(k, 88, 12, 12, 16)


def tower_c(k):
    """Bertangga tiga undak, gaya lama."""
    z = 0
    for i, (w, h, f) in enumerate(((27, 34, 9), (20.5, 32, 9), (14, 28, 8))):
        p = rrect(w, w * .86, 1.3)
        slab(k, "tower_sand", p, z, z + h)
        panes(k, p, z + 1.5, z + h - 1, f, 2.7, "glass_dark", .32, fill=(.55, .62))
        for s in (-1, 1):
            for t in (-1, 1):
                k.box("tower_white", (1.4, 1.4, h + 1.5), (s * (w / 2 - .5), t * (w * .43 - .5), z), .3)
        z += h
    loft(k, "roof_green", [(rrect(12, 10.4, 1), z), (rrect(5, 4.2, .5), z + 6), (rrect(1.2, 1, .2), z + 11)])
    k.cyl("tower_white", .3, 12, (0, 0, z + 10), 8)


def tower_d(k):
    """Kembar dengan jembatan langit."""
    podium(k, 42, 22, 10, "tower_grey")
    for s, h in ((-1, 92), (1, 80)):
        with k.at(s * 11.5, 0, 0):
            p = rrect(14, 15, 3.4)
            slab(k, "tower_slate", p, 9.5, h)
            panes(k, p, 12, h - 2, int(h / 4.6), 2.5, "glass_tower_b", .3, fill=(.84, .66))
            for q in (-1, 1):
                k.box("tower_white", (.8, 15.6, h - 6), (q * 7.0, 0, 9.5), .2)
            loft(k, "tower_white", [(rrect(14.4, 15.4, 3.4), h - .5), (rrect(13, 9, 3), h + 5)])
    k.box("tower_white", (10, 5, 5), (0, 0, 52), .5, seg=2)
    panes(k, rrect(9.4, 5.1, .4), 52.6, 56.6, 1, 2, "glass_dark", .6)


def tower_e(k):
    """Meruncing dengan puncak miring."""
    a, b = rrect(23, 19, 2), rrect(16, 13, 1.6)
    H, N = 116, 20
    rings = [([(ax + (bx - ax) * t, ay + (by - ay) * t) for (ax, ay), (bx, by) in zip(a, b)], H * t) for t in (0, .5, 1)]
    loft(k, "tower_teal", rings)
    fh = H / N
    for f in range(N):
        t = (f + .5) / N
        p = [(ax + (bx - ax) * t, ay + (by - ay) * t) for (ax, ay), (bx, by) in zip(a, b)]
        panes(k, p, f * fh + .4, (f + 1) * fh - .2, 1, 2.6, "glass_tower", .27, off=.12, fill=(.86, .72))
    top = b
    V = [(x, y, H - .1) for x, y in top] + [(x, y, H + 6 + y * .75) for x, y in top]
    n = len(top)
    k.add("tower_white", V, [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [[n + i for i in range(n)]])
    for s in (-1, 1):
        k.bar("tower_white", (s * 11.6, -9.6, 0), (s * 8.1, -6.6, H + 1), .5)


def tower_f(k):
    """Sirip tegak rapat dari bawah sampai lewat atap."""
    podium(k, 28, 28, 7, "tower_rose")
    p = rrect(20, 20, 1)
    slab(k, "tower_brown", p, 6.5, 74)
    panes(k, p, 9, 72, 16, 2.5, "glass_dark", .34, fill=(.7, .74))
    for i in range(9):
        q = -9.4 + i * 2.35
        for s in (-1, 1):
            k.box("tower_sand", (.55, 1.1, 73 + 3 * (i % 2)), (q, s * 10.2, 6), .15)
            k.box("tower_sand", (1.1, .55, 73 + 3 * (i % 2)), (s * 10.2, q, 6), .15)
    roofbits(k, 74, 18, 18)


def tower_g(k):
    """Dua massa bergeser: pelat putih dan kotak kaca."""
    with k.at(-4.5, 0, 0):
        p = rrect(13, 20, 1)
        slab(k, "tower_white", p, 0, 96)
        panes(k, p, 4, 94, 20, 2.8, "glass_dark", .3, fill=(.6, .5))
    with k.at(7, 1.5, 0):
        p = rrect(12, 16, 1.4)
        slab(k, "tower_blue", p, 0, 80)
        panes(k, p, 3, 79, 18, 2.3, "glass_tower", .26, fill=(.88, .7))
    k.box("trim_orange", (2.2, 20.6, 100), (1.6, 0, 0), .4, seg=2)
    roofbits(k, 96, 10, 16, 10)


def tower_h(k):
    """Segi delapan, puncak bertingkat dan menara jarum."""
    def oct_(r):
        return [(r * math.cos(math.pi / 8 + i * math.pi / 4 - math.pi / 2), r * math.sin(math.pi / 8 + i * math.pi / 4 - math.pi / 2)) for i in range(8)]
    p = oct_(12)
    slab(k, "tower_rose", p, 0, 78)
    panes(k, p, 3, 76, 17, 2.9, "glass_dark", .34, fill=(.7, .6))
    for x, y in p:
        k.box("tower_white", (1.1, 1.1, 80), (x, y, 0), .3)
    slab(k, "tower_white", oct_(9.6), 78, 87)
    panes(k, oct_(9.6), 79, 86, 2, 2.4, "glass_tower", .6)
    slab(k, "tower_rose", oct_(6.6), 87, 95)
    loft(k, "tower_gold", [(oct_(6), 95), (oct_(4.6), 98), (oct_(2.2), 101.5), (oct_(.7), 106), (oct_(.12), 118)])


def tower_i(k):
    """Apartemen dengan balkon berselang, ada yang jadi jemuran."""
    p = rrect(24, 14, .8)
    slab(k, "tower_white", p, 0, 72)
    cols = ("wall_peach", "wall_mint", "tower_sand")
    panes(k, p, 2, 71, 18, 3.4, "glass_dark", .42, fill=(.55, .55), skip=lambda e, f, c, m: abs((Vector(p[(e + 1) % len(p)]) - Vector(p[e])).y) < 1)
    for f in range(18):
        for c in range(4):
            x = (-9.4, -4.5, 4.5, 9.4)[c]
            for s in (-1, 1):
                k.box(cols[(c + f // 3) % 3], (3.6, 1.2, 1.0), (x, s * 7.45, 1.9 + f * 3.83), .12)
                q = k.rng.random()
                m = "glass_dark" if q > .5 else "glow_window" if q > .18 else "glow_window_b"
                z, y = 2.7 + f * 3.83, s * 7.07
                k.quad(m, [(x - s * -1.45, y, z), (x - s * 1.45, y, z), (x - s * 1.45, y, z + 2.1), (x - s * -1.45, y, z + 2.1)])
                k.box("trim_cream", (.16, .1, 2.1), (x + .5, y, z), 0)
    k.box("trim_teal", (3, 14.8, 75), (0, 0, 0), .4)
    roofbits(k, 72, 20, 12)
    for x in (-8, 8):
        k.cyl("plastic_orange", 1.1, 2.4, (x, 2, 72), 10)


def tower_j(k):
    """Layar melengkung: satu sisi tegak, satu sisi busur."""
    H, N = 100, 20
    rings = []

    def ring(t):
        w = 24 * math.sqrt(max(.05, 1 - (t * .93) ** 2.6))
        q = rrect(w, 13, 1.6)
        return [(x - (24 - w) / 2, y) for x, y in q]
    for i in range(N + 1):
        rings.append((ring(i / N), H * i / N))
    loft(k, "tower_blue", rings)
    for f in range(N - 1):
        panes(k, ring((f + .5) / N), f * H / N + .5, (f + 1) * H / N - .1, 1, 2.4, "glass_tower_b", .28, off=.12, fill=(.88, .7))
    k.box("tower_white", (1.6, 14.4, H + 9), (-12.4, 0, 0), .5, seg=2)
    k.cyl("tower_white", .3, 14, (-12.4, 0, H + 8), 8)


def tower_k(k):
    """Berpuntir pelan, tiap blok lima lantai diputar sedikit."""
    podium(k, 28, 28, 7, "tower_white")
    for i in range(9):
        with k.at(0, 0, 7 + i * 10, rz=i * .16):
            p = rrect(17.5, 17.5, 2.6)
            slab(k, "tower_slate" if i % 2 else "tower_teal", p, 0, 9.3, .3)
            panes(k, p, .4, 9, 2, 2.5, "glass_tower", .3, fill=(.86, .74))
            loft(k, "tower_white", [(scale(p, 1.035), 9.2), (scale(p, 1.035), 10.0)])
            k.add("tower_white", [(x, y, 9.2) for x, y in scale(p, 1.035)], [list(range(len(p)))[::-1]])
            k.add("tower_white", [(x, y, 10.0) for x, y in scale(p, 1.035)], [list(range(len(p)))])
    roofbits(k, 97, 14, 14, 10)


def tower_monas(k):
    """Anggukan ke Jakarta: gedung ramping berpuncak lidah api emas, kisi kawung di badan."""
    podium(k, 30, 30, 8)
    loft(k, "tower_white", [(rrect(16, 16, 1.5), 7.5), (rrect(10.5, 10.5, 1.2), 34), (rrect(8.5, 8.5, 1), 96)])
    for f in range(18):
        t = f / 18
        w = 10.5 - 2 * t
        panes(k, rrect(w, w, .8), 35 + f * 3.35, 38 + f * 3.35, 1, 2.2, "glass_tower", .4, off=.1, fill=(.62, .7))
    loft(k, "tower_white", [(rrect(8.5, 8.5, 1), 95), (rrect(17, 17, 2), 101), (rrect(17, 17, 2), 104.5), (rrect(14, 14, 2), 105)])
    k.add("tower_white", [(x, y, 101) for x, y in rrect(17, 17, 2)], [list(range(16))[::-1]])
    panes(k, rrect(17, 17, 2), 101.6, 104, 1, 2.2, "glass_dark", .8, off=.1)
    # Kawung: empat kelopak per petak di kaki yang melebar.
    for s in range(4):
        with k.at(rz=s * math.pi / 2):
            for r in range(5):
                for c in range(-1, 2):
                    z = 11 + r * 4.2
                    y = -(8 - 2.75 * (z + 1 - 7.5) / 26.5) - .08
                    for q in range(4):
                        a = math.pi / 4 + q * math.pi / 2
                        cx, cz = c * 3.0 + .75 * math.cos(a), z + .75 * math.sin(a)
                        V = [(cx + u * math.cos(a) - v * math.sin(a), y - .1 - .104 * (cz - z) * -1, cz + u * math.sin(a) + v * math.cos(a)) for u, v in ((-.72, 0), (-.35, -.36), (.3, -.36), (.72, 0), (.3, .36), (-.35, .36))]
                        k.add("tower_gold", V, [list(range(6))])
    k.lathe("tower_gold", [(0, 105), (3.4, 105), (4.3, 107), (4.4, 109), (3.6, 111.5), (2.3, 114), (1.5, 116), (.7, 118.5), (0, 120)], (0, 0, 0), 14)
    k.lathe("trim_mustard", [(0, 105), (1.8, 106), (2.4, 109), (1.7, 112), (.6, 115), (0, 116.5)], (2.4, -1.8, 0), 10)
    k.lathe("trim_mustard", [(0, 105), (1.6, 106), (2.1, 108.5), (1.4, 111), (.5, 113.5), (0, 115)], (-2.2, 2.1, 0), 10)


def tower_site(k):
    """Gedung setengah jadi plus derek, Jakarta tidak pernah selesai dibangun."""
    p = rrect(20, 16, .6)
    slab(k, "tower_blue", p, 0, 36)
    panes(k, p, 2, 35, 8, 2.6, "glass_tower", .2, fill=(.86, .66))
    for f in range(8):
        z = 36 + f * 4.2
        k.box("concrete_light", (20, 16, .5), (0, 0, z), .1)
        if f < 7:
            for x in (-8.6, -2.9, 2.9, 8.6):
                for y in (-6.8, 0, 6.8):
                    k.box("concrete", (.9, .9, 3.8), (x, y, z + .4), .08)
        if f < 4:
            k.box("trim_moss", (20.3, .15, 3.4), (0, -8.1, z + .6), .03)
    k.box("concrete", (5, 5, 38), (0, 2, 36), .2)
    y = "trim_mustard"
    x0, y0, top = 12.4, 2, 96
    for s in (-1, 1):
        for t in (-1, 1):
            k.bar(y, (x0 + s * .8, y0 + t * .8, 0), (x0 + s * .8, y0 + t * .8, top), .16)
    for i in range(24):
        z = i * 4
        q = 1 if i % 2 else -1
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            k.bar(y, (x0 + a[0] * .8 * q, y0 + a[1] * .8 * q, z), (x0 + b[0] * .8 * q, y0 + b[1] * .8 * q, z + 4), .08)
    k.box(y, (2, 2, 2.4), (x0, y0, top), .2)
    for zz in (0, 1.8):
        k.bar(y, (x0 - 34 + zz * 2, y0, top + 2.6 + zz), (x0 + 12, y0, top + 2.6 + zz), .18)
    for i in range(16):
        a = x0 - 31 + i * 2.7
        k.bar(y, (a, y0, top + 2.6), (a + 1.35, y0, top + 4.4), .08)
        k.bar(y, (a + 1.35, y0, top + 4.4), (a + 2.7, y0, top + 2.6), .08)
    k.box("concrete_dark", (3, 1.8, 2.6), (x0 + 10.5, y0, top + .6), .2)
    k.bar(y, (x0, y0, top + 2), (x0, y0, top + 9), .22)
    k.bar("ink", (x0, y0, top + 9), (x0 - 26, y0, top + 4.4), .06)
    k.bar("ink", (x0, y0, top + 9), (x0 + 11, y0, top + 4.4), .06)
    k.bar("ink", (x0 - 24, y0, top + 2.6), (x0 - 24, y0, top - 26), .05)
    k.box("concrete_light", (3.4, .4, 1.4), (x0 - 24, y0, top - 27.4), .08)
    k.ball("glow_red", (1, 1, 1), (x0, y0, top + 9.2), 8)


# ---- gedung sedang ----

def mid_rows(k, w, d, floors, fh, wall, base=0, holes=3.0, seed=0, ac=.3, curtain=.5):
    p = rrect(w, d, .15, 1)
    slab(k, wall, p, base, base + floors * fh + .2, .1)
    for f in range(floors):
        for side in (-1, 1):
            n = int(w / holes)
            for c in range(n):
                x = -w / 2 + (c + .5) * w / n
                z = base + f * fh + .9
                y = side * (d / 2 + .015)
                m = "glow_window" if k.rng.random() < curtain else "glass_dark" if k.rng.random() < .7 else "glow_window_b"
                with k.at(x, y, z, rz=0 if side < 0 else math.pi):
                    k.quad(m, [(-.62, 0, 0), (.62, 0, 0), (.62, 0, 1.2), (-.62, 0, 1.2)])
                    k.box("trim_cream", (1.5, .2, .09), (0, 0, -.1), .02)
                    k.box("trim_cream", (1.5, .3, .09), (0, -.05, 1.2), .02)
                    k.bar("trim_cream", (0, -.02, 0), (0, -.02, 1.2), .03)
                    if holes and k.rng.random() < ac:
                        k.box("metal_white", (.7, .35, .5), (.2, -.18, -.7), .04)


def end_windows(k, w, d, floors, fh, n=2, z0=.9):
    """Jendela di dua sisi pendek; tanpa ini gedungnya kelihatan seperti papan."""
    for s in (-1, 1):
        with k.at(s * w / 2, 0, 0, rz=s * math.pi / 2):
            for f in range(floors):
                for c in range(n):
                    x = (c - (n - 1) / 2) * d / n
                    m = "glow_window" if k.rng.random() < .4 else "glass_dark"
                    k.box(m, (1.2, .06, 1.15), (x, -.01, z0 + f * fh), 0)
                    k.box("trim_cream", (1.45, .22, .09), (x, -.03, z0 - .1 + f * fh), .02)
                    k.box("trim_cream", (1.45, .22, .09), (x, -.03, z0 + 1.15 + f * fh), .02)
                    if (f * 3 + c) % 5 == 0:
                        k.box("metal_white", (.75, .4, .5), (x + .1, -.2, z0 - .7 + f * fh), .04)


def mid_kos(k):
    """Kos besar lima lantai dengan selasar di muka."""
    w, d = 15, 10
    slab(k, "wall_mint", rrect(w, d, .1, 1), 0, 15.5, .1)
    cols = ("trim_teal", "trim_orange", "trim_red", "trim_mustard")
    for f in range(5):
        z = f * 3.05
        k.box("concrete_light", (w + .3, 1.6, .2), (0, -d / 2 - .7, z + 2.95), .03)
        if f:
            k.box("wall_cream", (w + .2, .12, .75), (0, -d / 2 - 1.45, z + .1), .03)
        for c in range(6):
            x = -w / 2 + (c + .5) * w / 6
            k.box(cols[(c + f) % 4], (.85, .06, 1.95), (x - .55, -d / 2 - .02, z + .08), .015)
            k.box("glow_window" if (c * 3 + f) % 5 < 3 else "glass_dark", (.95, .05, 1.05), (x + .55, -d / 2 - .02, z + .95), .01)
            if (c + f * 2) % 4 == 0 and f:
                for q in range(3):
                    k.box(("cloth_red", "cloth_blue", "cloth_cream", "trim_mustard")[(c + q + f) % 4], (.4, .04, .55), (x - .6 + q * .5, -d / 2 - 1.3, z + 1.7), .015)
        for c in range(7):
            k.box("trim_cream", (.24, .24, 2.95), (-w / 2 + c * w / 6, -d / 2 - 1.38, z), .03)
    with k.at(0, d / 2, 0, rz=math.pi):
        for f in range(5):
            for c in range(6):
                k.box("glow_window_b" if (c + f) % 3 == 0 else "glass_dark", (.9, .05, .9), (-w / 2 + (c + .5) * w / 6, -.01, 1 + f * 3.05), .01)
    end_windows(k, w, d, 5, 3.05, 2)
    k.box("wall_mint", (5, 4, 2.6), (3, 1, 15.4), .05)
    k.box("concrete_light", (5.4, 4.4, .18), (3, 1, 18), .04)
    for x in (2, 4.2):
        toren(k, x, 1, 18.1, "plastic_orange" if x < 3 else "plastic_blue", 1.2, .6)
    corrugated(k, "roof_green", -6.5, -.5, (4.5, 18.4), (-3.5, 17.9))
    for x in (-6, -1):
        for y in (-3, 4):
            k.bar("metal_brown", (x, y, 15.4), (x, y, 18.2), .06)


def mid_apartment(k):
    mid_rows(k, 20, 11, 9, 3.1, "tower_rose", 0, 3.3, ac=.45, curtain=.45)
    end_windows(k, 20, 11, 9, 3.1, 3)
    for x, y in ((-9.9, -5.4), (-9.9, 5.4), (9.9, -5.4), (9.9, 5.4), (0, -5.4), (0, 5.4)):
        k.box("tower_white", (1.0, 1.0, 29.4), (x, y, 0), .15)
    k.box("concrete_light", (20.8, 11.8, .5), (0, 0, 28.0), .1)
    k.box("tower_white", (6, 5, 3.2), (0, 0, 28.4), .1)
    for x in (-7, -5, 6.4):
        toren(k, x, 1, 28.5, "plastic_blue", 1.4, .8)


def mid_office(k):
    p = rrect(18, 14, 1.4)
    slab(k, "tower_sand", p, 0, 22)
    for f in range(6):
        z = 1.2 + f * 3.4
        loft(k, "glass_tower_b" if f % 2 else "glass_tower", [(scale(p, 1.006), z + .4), (scale(p, 1.006), z + 2.3)], False)
        panes(k, p, z + .3, z + 2.4, 1, 3, "glass_dark", .55, off=.12, fill=(.8, .8))
        loft(k, "tower_white", [(scale(p, 1.03), z + 2.5), (scale(p, 1.03), z + 3.0)])
    roofbits(k, 22, 16, 12, 5)
    k.box("trim_red", (6, .4, 2), (0, -6.9, 22), .15, seg=2)


def mid_rusun(k):
    """Rusun panjang dengan jemuran di tiap jendela."""
    mid_rows(k, 26, 9, 6, 3.0, "wall_peach", 0, 2.9, ac=.15, curtain=.5)
    cl = ("cloth_red", "cloth_blue", "cloth_cream", "trim_mustard", "cloth_teal", "cloth_plum")
    for f in range(6):
        for c in range(8):
            x = -13 + (c + .5) * 26 / 8
            for s in (-1, 1):
                if (c * 2 + f + (s > 0)) % 3 == 0:
                    k.box("metal_grey", (1.8, .05, .05), (x, s * 5.1, 1.0 + f * 3.0), .01)
                    for q in range(3):
                        k.box(cl[(c + q + f) % 6], (.42, .05, .65), (x - .55 + q * .55, s * 5.12, .4 + f * 3.0), .02)
    end_windows(k, 26, 9, 6, 3.0, 2)
    for x in (-12.9, -4.3, 4.3, 12.9):
        for y in (-4.45, 4.45):
            k.box("wall_cream", (.6, .6, 18.6), (x, y, 0), .06)
    k.box("concrete_light", (26.8, 10, .35), (0, 0, 18.2), .06)
    gable_simple(k, -13.2, 13.2, -5, 5, 18.5, 2.6, "roof_tile_dark", "wall_peach")


def gable_simple(k, x0, x1, y0, y1, z, rise, mat, wall):
    c, o = (y0 + y1) / 2, .35
    dz = rise * o / ((y1 - y0) / 2)
    k.extrude(wall, [(y0, z), (y1, z), (c, z + rise - .04)], x0 + .03, x1 - .03, .01)
    k.extrude(mat, [(y0 - o, z - dz), (c, z + rise), (y1 + o, z - dz), (y1 + o, z - dz + .16), (c, z + rise + .2), (y0 - o, z - dz + .16)], x0 - .2, x1 + .2, .03)
    # Gurat baris genteng, cukup tiga garis per bidang untuk jarak menengah.
    for s in (-1, 1):
        for i in range(1, 5):
            t = i / 5
            y = c + s * ((y1 - y0) / 2 + o) * t
            zz = z + rise + .2 - (rise + dz + .04) * t
            k.box(mat, (x1 - x0 + .4, .09, .07), ((x0 + x1) / 2, y, zz - .03), .02)
    k.box(mat, (x1 - x0 + .44, .24, .16), ((x0 + x1) / 2, c, z + rise + .12), .05)


def roof_cluster(k, W=24.0, D=16.0, tall=0.0):
    """Gugusan rumah padat buat jarak menengah: atap, toren, antena, jemuran."""
    walls = ("wall_cream", "wall_mint", "wall_peach", "wall_blue", "wall_mustard", "wall_rose", "wall_white", "wall_plaster", "wall_sage")
    roofs = ("roof_tile", "roof_tile_old", "roof_tile_dark", "roof_tile", "roof_rust")
    rng = k.rng
    for row in range(2):
        x = -W / 2
        yc = -D / 4 + row * D / 2
        while x < W / 2 - 1.5:
            w = min(rng.uniform(3.6, 6.2), W / 2 - x)
            if W / 2 - x - w < 3:
                w = W / 2 - x
            d = D / 2 - rng.uniform(.1, .5)
            two = rng.random() < .45 + tall
            h = rng.uniform(5.2, 6.4) if two else rng.uniform(2.8, 3.6)
            if tall and rng.random() < .35:
                h += 2.9
            wall = rng.choice(walls)
            cx = x + w / 2
            with k.at(cx, yc, 0):
                k.box(wall, (w - .06, d, h), (0, 0, 0), .04)
                for s in (-1, 1):
                    with k.at(0, s * d / 2, 0, rz=0 if s < 0 else math.pi):
                        for f in range(int(h // 2.7)):
                            n = 2 if w > 4.4 else 1
                            for c in range(n):
                                wx = (c - (n - 1) / 2) * w / 2.1
                                k.box(rng.choice(("glow_window", "glow_window", "glass_dark", "glow_window_b")), (1.1, .05, 1.05), (wx, -.01, .95 + f * 2.8), .01)
                                k.box("trim_cream", (1.35, .16, .08), (wx, -.02, .85 + f * 2.8), .015)
                                k.box("trim_cream", (1.35, .22, .08), (wx, -.02, 2.02 + f * 2.8), .015)
                # Sisi samping cuma kelihatan dari rumah yang lebih tinggi atau di ujung gugus.
                for s in (-1, 1):
                    if h > 4.5 or cx + s * w / 2 in (-W / 2, W / 2) or abs(cx + s * w / 2) > W / 2 - .1:
                        with k.at(s * (w / 2 - .03), 0, 0, rz=s * math.pi / 2):
                            for q in (-1, 1):
                                zz = h - 1.75
                                k.box(rng.choice(("glow_window", "glass_dark")), (1.0, .05, .95), (q * d * .24, -.01, zz), .01)
                                k.box("trim_cream", (1.25, .18, .08), (q * d * .24, -.02, zz - .09), .015)
                                k.box("trim_cream", (1.25, .22, .08), (q * d * .24, -.02, zz + .95), .015)
                            k.bar("plastic_white", (0, -.05, 0), (0, -.05, h - .2), .045)
                            blotch(k, "wall_patch", d * rng.uniform(-.35, .35), -.008, rng.uniform(.4, 1.4), rng.uniform(.8, 1.8), rng.uniform(.5, 1.0))
                kind = rng.random()
                if kind < .56:
                    if w > d * .8 or rng.random() < .55:
                        gable_simple(k, -w / 2 + .1, w / 2 - .1, -d / 2, d / 2, h, d * .2, rng.choice(roofs), wall)
                    else:
                        with k.at(rz=math.pi / 2):
                            gable_simple(k, -d / 2, d / 2, -w / 2 + .3, w / 2 - .3, h, w * .26, rng.choice(roofs), wall)
                    if rng.random() < .5:
                        antenna(k, rng.uniform(-1, 1), 0, h + d * .14, 2.0, rng.uniform(0, 3))
                elif kind < .74:
                    corrugated(k, rng.choice(("roof_zinc", "roof_rust", "roof_blue", "roof_green")), -w / 2 - .1, w / 2 + .1, (d / 2 + .2, h + 1.0), (-d / 2 - .3, h + .12), .7, .05)
                    k.extrude(wall, [(-d / 2 + .05, h - .05), (d / 2 - .05, h - .05), (d / 2 - .05, h + .88)], -w / 2 + .08, w / 2 - .08, .01)
                else:
                    k.box("roof_flat", (w - .1, d, .1), (0, 0, h), .02)
                    for s in (-1, 1):
                        k.box(wall, (w - .06, .15, .75), (0, s * (d / 2 - .08), h), .03)
                        k.box(wall, (.15, d, .75), (s * (w / 2 - .11), 0, h), .03)
                    q = rng.random()
                    if q < .75:
                        toren(k, -w * .22, d * .2, h + .1, rng.choice(("plastic_orange", "plastic_blue", "plastic_orange")), 1.0, rng.choice((.3, .9)))
                    zz = h + 1.9
                    for s in (-1, 1):
                        k.bar("metal_brown", (s * w * .38, -d * .22, h), (s * w * .38, -d * .22, zz), .03)
                    k.bar("ink", (-w * .38, -d * .22, zz), (w * .38, -d * .22, zz), .012)
                    m = int(w / .8)
                    for i in range(m):
                        k.box(rng.choice(("cloth_red", "cloth_blue", "cloth_cream", "cloth_teal", "trim_mustard", "cloth_plum", "cloth_orange")), (.44, .04, rng.uniform(.45, .7)), (-w * .3 + i * w * .6 / max(1, m - 1), -d * .22, zz - .68), .018)
            x += w


def roofs_a(k):
    roof_cluster(k)


def roofs_b(k):
    roof_cluster(k)


def roofs_c(k):
    roof_cluster(k, tall=.2)


def roofs_d(k):
    roof_cluster(k, tall=.35)


def trees_far(k):
    """Rumpun pohon kota buat memecah atap, 14 x 6 m."""
    for i in range(6):
        x, y = -6 + i * 2.4 + k.rng.uniform(-.5, .5), k.rng.uniform(-2, 2)
        h = k.rng.uniform(3.4, 5.4)
        k.tube("wood_dark", [(x, y, 0), (x + .1, y, h * .6), (x + .05, y + .1, h)], .16, 7, True)
        for q in range(6):
            a = q * 1.05 + i
            r = 1.05 if q else 0
            k.ball("leaf_a" if (q + i) % 2 else "leaf_b", (2.4, 2.3, 1.9), (x + r * math.cos(a), y + r * math.sin(a), h + .3 + .45 * (q % 3)), 10)


TOWERS = ["tower_a", "tower_b", "tower_c", "tower_d", "tower_e", "tower_f", "tower_g", "tower_h", "tower_i", "tower_j", "tower_k", "tower_monas", "tower_site"]
ALL = TOWERS + ["mid_kos", "mid_apartment", "mid_office", "mid_rusun", "roofs_a", "roofs_b", "roofs_c", "roofs_d", "trees_far"]


def build(name):
    k = Kit(name, sum(ord(c) * (i + 3) for i, c in enumerate(name)))
    k.hard = .061
    globals()[name](k)
    return finish(k, check=8000)


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ALL
    for n in names:
        clay.reset()
        build(n)
