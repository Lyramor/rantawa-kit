"""Bentuk tanah kampung sebagai fungsi, tanpa bpy.

Tanah, padi, tanaman, dan layout semua bertanya ke sini, jadi tidak ada yang
melayang atau tenggelam. Barisnya mengikuti jalan, pematang, dan sungai, supaya
tepinya mulus tanpa perlu grid rapat di mana-mana.
"""
import numpy as np

YARD = -.2
ROAD_H = -.28
CHANNEL_WATER = -.43
TERRACES = 5
WATER = [-.62 - .55 * k for k in range(TERRACES)]
BANK = -3.3
RIVER_WATER = -4.3
RIVER_HALF = 2.5
FAR_TERRACES = 6
FAR_W = 7.0
BRIDGE_X = 3.0


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def bend(x):
    """Jalan membelok ke belakang bukit di kedua ujung, biar tidak putus di udara."""
    return 26 * smooth((np.abs(x) - 45) / 110)


def road_z(x):
    x = np.asarray(x, float)
    return 14 + 1.4 * np.sin(x / 19) - bend(x)


def river_z(x):
    x = np.asarray(x, float)
    return 53 + 2.2 * np.sin(x / 13 + .6)


def edge(k, x):
    """Tepi atas petak sawah ke-k (k = TERRACES berarti ujung bawah sawah)."""
    x = np.asarray(x, float)
    wig = 0 if k == 0 else .75 * np.sin(x / 7 + k * 1.3) + .8 * np.sin(x / 11 + .4) * min(k / 2, 1)
    return road_z(x) + 4.2 + 4.7 * k + wig


def far_edge(k, x):
    x = np.asarray(x, float)
    return river_z(x) + 6.8 + FAR_W * k + .9 * np.sin(x / 10 + k * 1.1)


def side(x):
    """Lereng yang naik di kiri kanan supaya dunia tertutup."""
    return 17 * smooth((np.abs(x) - 62) / 95)


def hill(x, z):
    """Bukit di belakang desa; nol di area yang dipakai."""
    dx = np.maximum(np.abs(x) - 44, 0)
    dz = np.maximum(-26 - z, 0)
    e = np.hypot(dx * .6, dz)
    bump = np.sin(x / 17 + 1) * np.sin(z / 15) + .6 * np.sin(x / 9 + z / 12)
    return 15 * smooth(e / 85) + 2.2 * bump * smooth(e / 30)


def _rows():
    """Daftar (z(x), h(x)) dari utara ke selatan."""
    rows = []

    def add(z, h):
        rows.append((z, h if callable(h) else (lambda x, h=h: h + side(x) * np.ones_like(x))))

    north = [-165, -145, -125, -108, -94, -82, -72, -63, -55, -48, -42, -37, -33, -29.5, -26.5, -24, -22, -20,
             -18, -16, -14.5, -13] + list(np.arange(-12, 11.8, .58))
    for c in north:
        def zf(x, c=c):
            sway = 1.4 * np.sin(x / 19) * smooth(c / 13)
            return c + sway - bend(x) * smooth((c + 80) / 92)

        def hf(x, zf=zf, c=c):
            z = zf(x)
            lawn = .035 * np.sin(x * .9 + z * .5) * np.sin(z * .8) * smooth((c + 11) / -4)
            return YARD + hill(x, z) * (1 - .75 * smooth((c - 0) / 11)) + side(x) * smooth((c + 40) / 50) * .9 + lawn
        rows.append((zf, hf))
    for o, h in ((-1.95, -.25), (-1.0, ROAD_H - .03), (0, ROAD_H - .03), (1.0, ROAD_H - .03), (1.95, -.26),
                 (2.5, -.24), (2.68, -.27), (2.82, -.6), (3.38, -.6), (3.52, -.27), (3.75, -.24), (4.1, -.27)):
        add(lambda x, o=o: road_z(x) + o, h)
    for k in range(TERRACES):
        w = WATER[k]
        a, b = (lambda x, k=k: edge(k, x)), (lambda x, k=k: edge(k + 1, x))
        add(lambda x, a=a: a(x) + .22, w - .13)
        for t in (.33, .66):
            add(lambda x, a=a, b=b, t=t: a(x) + .22 + (b(x) - a(x) - 1.0) * t, w - .13)
        add(lambda x, b=b: b(x) - .74, w - .13)
        add(lambda x, b=b: b(x) - .6, w + .06)
        add(lambda x, b=b: b(x) - .48, w + .14)
        add(lambda x, b=b: b(x) - .2, w + .14)
        add(lambda x, b=b: b(x) - .06, w + .05)
    low = lambda x: edge(TERRACES, x)
    add(lambda x: low(x) + .15, BANK + .12)
    for t in (.33, .66):
        add(lambda x, t=t: low(x) + .15 + (river_z(x) - 4.4 - low(x) - .15) * t, BANK + .04)
    for o, d in ((4.4, BANK), (3.4, BANK - .06), (2.95, BANK - .3), (2.6, BANK - .85), (2.1, BANK - 1.35),
                 (1.0, BANK - 1.6)):
        add(lambda x, o=o: river_z(x) - o, d)
    add(river_z, BANK - 1.65)
    for o, d in ((1.0, BANK - 1.6), (2.1, BANK - 1.35), (2.6, BANK - .85), (2.95, BANK - .3), (3.4, BANK - .06),
                 (4.4, BANK), (5.1, BANK + .05)):
        add(lambda x, o=o: river_z(x) + o, d)
    for k in range(FAR_TERRACES):
        lv = BANK + .15 + 1.05 * k
        add(lambda x, k=k: far_edge(k, x) - .25, lv - (.95 if k else .1))
        add(lambda x, k=k: far_edge(k, x), lv + .1)
        add(lambda x, k=k: far_edge(k, x) + .5, lv + .14)
        add(lambda x, k=k: far_edge(k, x) + .8, lv)
        add(lambda x, k=k: far_edge(k, x) + FAR_W * .5, lv)
    top = BANK + 1.05 * FAR_TERRACES
    for o in (1, 5, 11, 18, 26, 35, 45, 57, 70, 85):
        def hz(x, o=o):
            z = far_edge(FAR_TERRACES, x) + o
            return top + 15 * smooth(o / 75) + 2.4 * smooth(o / 25) * (np.sin(x / 16 + 2) * np.sin(z / 14)
                                                                         + .5 * np.sin(x / 8 - z / 11)) + side(x) * .8
        rows.append((lambda x, o=o: far_edge(FAR_TERRACES, x) + o, hz))
    return rows


ROWS = _rows()


def columns():
    near = np.arange(-36, 36.01, .8)
    grow = [36]
    step = .9
    while grow[-1] < 172:
        step = min(step * 1.13, 9)
        grow.append(grow[-1] + step)
    out = np.array(grow[1:])
    return np.concatenate([-out[::-1], near, out])


def terrain(x):
    """Z dan H semua baris pada kolom x; bentuk (baris, kolom)."""
    x = np.asarray(x, float)
    return (np.array([z(x) * np.ones_like(x) for z, _ in ROWS]), np.array([h(x) * np.ones_like(x) for _, h in ROWS]))


def bare(x, z):
    """Tinggi tanah saja, tanpa jalan dan jembatan."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    Z, H = terrain(x.ravel())
    out = [np.interp(q, Z[:, i], H[:, i]) for i, q in enumerate(z.ravel())]
    return np.array(out).reshape(x.shape)


# ------------------------------------------------------------ jalan setapak

def path_x(z):
    z = np.asarray(z, float)
    a = -5 + (BRIDGE_X + 5) * smooth((z - 19) / 27) + .7 * np.sin((z - 15) / 5) * smooth((47 - z) / 8) * smooth((z - 15) / 5)
    return np.where(z < 53, a, BRIDGE_X - 12 * smooth((z - 60) / 45) + .8 * np.sin((z - 60) / 8) * smooth((z - 60) / 8))


BRIDGE_Z = float(river_z(BRIDGE_X))
DECK = BANK + .42


def _path_heights(z0, z1, a, b):
    """Jalur naik di atas petak tertinggi di sekitarnya, lalu dihaluskan."""
    z = np.arange(z0, z1 + .01, .25)
    g = bare(path_x(z), z)
    n = 14
    pad = np.pad(g, n, mode="edge")
    m = np.array([pad[i:i + 2 * n + 1].max() for i in range(len(z))])
    kern = np.hanning(33)
    m = np.convolve(np.pad(m, 16, mode="edge"), kern / kern.sum(), "valid") + .1
    if a is not None:
        m = a + (m - a) * smooth((z - z0) / 3)
    if b is not None:
        m = b + (m - b) * smooth((z1 - z) / 3)
    return z, m


NEAR_PATH = _path_heights(14.9, BRIDGE_Z - 3.6, ROAD_H + .03, DECK)
FAR_PATH = _path_heights(BRIDGE_Z + 3.6, 112, DECK, None)


def ground(x, z):
    """Tinggi pijakan: tanah, jalan aspal, jalan setapak, atau dek jembatan."""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
    g = bare(x, z)
    r = np.abs(z - road_z(x))
    g = np.where(r < 1.5, bare(x, road_z(x)) + .1, g)
    d = np.abs(x - path_x(z))
    for zs, hs in (NEAR_PATH, FAR_PATH):
        g = np.where((d < .85) & (z >= zs[0]) & (z <= zs[-1]), np.interp(z, zs, hs), g)
    return np.where((np.abs(x - BRIDGE_X) < .9) & (np.abs(z - BRIDGE_Z) < 3.6), DECK, g)


def on_path(x, z, pad=1.3):
    return (np.abs(x - path_x(z)) < pad) & (np.asarray(z) > 15)


# Pematang pemisah antarpetak, per teras.
BUNDS = [[-41, -26, -13.5, 5.5, 17, 29, 42], [-47, -33, -19, 13, 25.5, 38], [-39, -27, -11, 6.8, 19.5, 34, 46],
         [-44, -30, -16, 14.5, 27, 40], [-36, -22, -9.5, 9, 21.5, 33, 47]]

N_NORTH = 22 + len(np.arange(-12, 11.8, .58))

# Bangunan: aset, x, z, putaran, lebar, dalam. Dipakai layout, dan supaya rumput
# tidak tumbuh di dalam rumah.
PLOTS = [
    ("kampung_house_jaya", 0, 0, 0, 10, 11.4), ("kampung_house_a", -16, -1, .04, 10, 9.4),
    ("kampung_house_b", 18.5, -1.2, -.05, 9.6, 10), ("kampung_house_c", 31.5, .5, -.1, 8, 10),
    ("kampung_musala", -30, 2, .03, 8.4, 9.6), ("kampung_warung", 11.2, 8.4, -.03, 4.8, 4.2),
    ("kampung_pos_ronda", -9.6, 10.6, 0, 3.2, 3), ("kampung_house_d_far", 11, -17, .06, 9.6, 9),
    ("kampung_house_a_far", -21, -18, -.12, 10, 9.4), ("kampung_house_c_far", -5.5, -19.5, .1, 8, 10),
    ("kampung_house_b_far", 27, -18, -.1, 9.6, 10), ("kampung_house_d_far", -43, -2, .25, 9.6, 9),
    ("kampung_house_a_far", 44, 1, -.25, 10, 9.4),
]


def in_plot(x, z, pad=0.0):
    x, z = np.asarray(x, float), np.asarray(z, float)
    out = np.zeros(np.broadcast(x, z).shape, bool)
    for _, px, pz, _, w, d in PLOTS:
        out |= (np.abs(x - px) < w / 2 + pad) & (np.abs(z - pz) < d / 2 + pad)
    return out


SAUNG = (9.2, 27.6)
FIELD_HALF = 58

POLES = [(x, float(road_z(x)) + 2.2) for x in (-74, -52, -30, -8.4, 13.6, 35, 57, 78)]
