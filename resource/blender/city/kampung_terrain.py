"""Tanah, air, jalan, padi, hutan, dan latar gunung kampung."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kampung_land as L  # noqa: E402
from kampung_crowns import bamboo_lod, crown, palm_lod, tree_lobes, trunk  # noqa: E402
from kampung_lib import (C, Build, clay, grid, ico, lathe, mark, mix, noise, rgb, ribbon, save,  # noqa: E402
                         smooth, xf)

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
want = lambda n: not ONLY or n in ONLY
FH = L.FIELD_HALF

# Halaman tanah yang gundul karena sering diinjak: (x, z, rx, rz)
DIRT = [(0, 8.2, 5.2, 4.4), (-15.5, 8, 4, 4.5), (18.5, 8, 3.6, 4.6), (31.5, 8.5, 3.8, 4.2), (-29.5, 9.3, 4.6, 3.4),
        (11.3, 11.2, 3.2, 2.2), (-8.4, 11.2, 2.8, 2.0), (6.9, -1.5, 1.7, 3.4), (-7, -3, 1.7, 2.6), (1, -8.4, 5, 1.6),
        (12, -10.5, 3, 3), (-20, -9.5, 3, 3)]


def grass(x, z):
    t = .5 + .35 * noise(x, z, 5.5, 1) + .2 * noise(x, z, 1.9, 4)
    return mix(mix("#7F9F58", "leaf_light", np.clip(t, 0, 1) * .8), "#C9BE79", np.clip(noise(x, z, 9, 7) - .35, 0, 1) * .6)


def haze(col, d, k=230.0):
    """Warna memudar ke kabut sesuai jarak, lapisan bukit jadi terbaca."""
    return mix(col, "haze", np.clip(1 - np.exp(-np.maximum(d - 60, 0) / k), 0, .8))


def ground_mesh():
    x = L.columns()
    Z, H = L.terrain(x)
    X = np.repeat(x[None], len(Z), 0)
    col = grass(X, Z)
    dirt = np.zeros_like(X)
    for cx, cz, rx, rz in DIRT:
        d = np.hypot((X - cx) / rx, (Z - cz) / rz) + .16 * noise(X, Z, 1.1, cx)
        dirt = np.maximum(dirt, smooth((1.08 - d) / .2))
    # Jalan tanah kecil di belakang rumah, menyambung ke rumah baris kedua.
    lane = np.abs(Z + 9.6 + .8 * np.sin(X / 6)) + .25 * noise(X, Z, 1.4, 2)
    dirt = np.maximum(dirt, smooth((1.1 - lane) / .35) * (np.abs(X) < 38))
    col = mix(col, mix("dirt", "#D3B083", .5 + .5 * noise(X, Z, 1.6, 9)), dirt * .92)
    inside = np.abs(X) < FH
    n0 = L.N_NORTH
    ch = slice(n0 + 7, n0 + 9)
    col[ch] = rgb("stone_dark")
    f0 = n0 + 12
    for k in range(L.TERRACES):
        s = slice(f0 + 8 * k, f0 + 8 * k + 4)
        col[s] = np.where(inside[s][..., None], rgb("mud"), col[s])
        rim = slice(f0 + 8 * k + 5, f0 + 8 * k + 7)
        col[rim] = mix(col[rim], "leaf_light", .35)
        face = slice(f0 + 8 * k + 7, f0 + 8 * k + 8)
        col[face] = mix(col[face], "leaf_dark", .45)
    r0 = f0 + 8 * L.TERRACES + 3
    for i, t in zip(range(r0 + 1, r0 + 10), (.35, .75, 1, 1, 1, 1, 1, .75, .35)):
        # Di hulu dan hilir palungnya sudah kering di balik bukit, warnai rumput lagi.
        col[i] = mix(col[i], "#C2AE86", t * smooth((92 - np.abs(X[i])) / 14))
    # Lantai hutan gelap supaya celah antarpohon terbaca semak, bukan rumput kosong.
    far_z = np.array([L.far_edge(L.FAR_TERRACES, x)]) + 2
    wood = smooth(np.maximum.reduce([(np.abs(X) - 46) / 5 * ((Z < 9) | (np.abs(X) > 64)), (-31 - Z) / 4, (Z - far_z) / 4]))
    col = mix(col, "#5C7F52", wood * .75)
    d = np.hypot(X, Z - 10)
    col = haze(col * (1 - .18 * smooth((d - 45) / 40))[..., None], d)
    b = Build("ground")
    b.add(grid(np.stack([X, H, Z], -1)), col.reshape(-1, 3), "ground", closed=False)
    b.parts[0] = up_facing(b.parts[0])
    print("ground tris", b.tris())
    marks()
    save("terrain", b, sharp=0)


def up_facing(part):
    V, F, c, m, n = part
    f = F[0]
    nr = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]])
    return (V, [f[:, ::-1]], c, m, n) if np.median(nr[:, 1]) < 0 else part


def flat(b, Z, col, mat):
    b.add(grid(Z), np.asarray(col).reshape(-1, 3) if np.ndim(col) > 1 else col, mat, closed=False)
    b.parts[-1] = up_facing(b.parts[-1])


def marks():
    for name, x, z, yaw in SPOTS:
        mark(name, x, float(L.ground(x, z)), z, yaw)


SPOTS = [("yard", 0, 8.5, 0), ("road_left", -9, 13.2, np.pi / 2), ("road_right", 10, 14.6, -np.pi / 2),
         ("path_start", -5, 17.2, 0), ("path_mid", float(L.path_x(30)), 30, 0), ("path_low", float(L.path_x(42)), 42, 0),
         ("bridge", L.BRIDGE_X, L.BRIDGE_Z, 0), ("path_far", float(L.path_x(66)), 66, np.pi)]


def water():
    b = Build("water_sawah")
    x = np.linspace(-FH, FH, 156)
    for k in range(L.TERRACES):
        a, e = L.edge(k, x) + .02, L.edge(k + 1, x) - .6
        flat(b, np.stack([np.stack([x, np.full_like(x, L.WATER[k]), a + (e - a) * t], -1) for t in (0, .5, 1)]),
             "white", "water_sawah")
    xc = np.linspace(-90, 90, 121)
    flat(b, np.stack([np.stack([xc, np.full_like(xc, L.CHANNEL_WATER), L.road_z(xc) + o], -1) for o in (2.7, 3.5)]),
         "white", "water_sawah")
    r = Build("water_river")
    xr = np.linspace(-105, 105, 161)
    flat(r, np.stack([np.stack([xr, np.full_like(xr, L.RIVER_WATER) + .02 * np.sin(xr * 1.3 + o), L.river_z(xr) + o], -1)
                      for o in (-2.8, -1, 1, 2.8)]), "white", "water_river")
    save("water", b, r, sharp=0)


def line(x0, x1, step, z):
    x = np.arange(x0, x1 + .01, step)
    return x, z(x)


def roads():
    b = Build("roads")
    x = np.concatenate([np.arange(-150, -40, 3), np.arange(-40, 40.1, 1), np.arange(43, 151, 3)]).astype(float)
    z = L.road_z(x)
    P = np.stack([x, L.bare(x, z) + .03, z], 1)
    sec = [(-1.98, -.02), (-1.72, .02), (-1.5, .03), (-1.42, .065), (-1.3, .078), (0, .095), (1.3, .078), (1.42, .065),
           (1.5, .03), (1.72, .02), (1.98, -.02)]
    cs = ["#A9A565", "dirt", "dirt", "asphalt", "asphalt", "#7A7473", "asphalt", "asphalt", "dirt", "dirt", "#A9A565"]
    col = np.stack([mix(np.repeat(rgb(c)[None], len(x), 0), "dirt", np.clip(.12 + .25 * noise(x, z + i, 3, i), 0, .4))
                    for i, c in enumerate(cs)], 1)
    flat(b, ribbon(P, sec)[0].reshape(len(x), -1, 3), haze(col, np.abs(x)[:, None] * np.ones(11)), "ground")
    # Jalan setapak: roti panjang yang sisinya turun jauh, menutup beda tinggi teras.
    sec = [(-1.75, -1.1), (-1.15, -.24), (-.9, -.03), (-.62, .0), (0, .025), (.62, 0), (.9, -.03), (1.15, -.24), (1.75, -1.1)]
    cs = ["leaf_dark", "leaf", "#A9B266", "dirt", "#D8B78B", "dirt", "#A9B266", "leaf", "leaf_dark"]
    for zs, hs in (L.NEAR_PATH, L.FAR_PATH):
        zz = np.arange(zs[0], zs[-1] + .01, .5)
        px = L.path_x(zz)
        P = np.stack([px, np.interp(zz, zs, hs), zz], 1)
        S = np.repeat(np.array(sec)[None], len(P), 0)
        S[:, 1:-1, 0] += .07 * np.stack([noise(zz, zz * .3, .7, i) for i in range(1, 8)], 1)
        col = np.stack([mix(np.repeat(rgb(c)[None], len(P), 0), "dirt_dark" if 2 < i < 6 else "leaf_light",
                            np.clip(.2 + .3 * noise(zz, zz, 1.7, i), 0, .5)) for i, c in enumerate(cs)], 1)
        flat(b, ribbon(P, S)[0].reshape(len(P), -1, 3), haze(col, zz[:, None] * np.ones(9)), "ground")
    # Pelat kecil menyeberangi saluran.
    for cx in (-5, 11.5, -29, 31):
        zc = float(L.road_z(cx)) + 3.1
        if cx != -5:
            b.box(1.5, .1, 1.5, (cx, L.CHANNEL_WATER + .16, zc), "concrete", r=.03, seg=2, mat="ground")
    # Pematang melintang dan penutup di ujung kiri kanan.
    sec = [(-.62, -.42), (-.34, .04), (-.18, .13), (.18, .13), (.34, .04), (.62, -.42)]
    cs = ["leaf_dark", "leaf", "leaf_light", "leaf_light", "leaf", "leaf_dark"]
    for k, xs in enumerate(L.BUNDS):
        for bx in [*xs, -FH, FH]:
            z = np.linspace(float(L.edge(k, bx)) + .05, float(L.edge(k + 1, bx)) - .45, 9)
            xb = bx + .18 * np.sin(z * 1.3 + bx)
            P = np.stack([xb, np.full(9, L.WATER[k]), z], 1)
            flat(b, ribbon(P, sec)[0].reshape(9, -1, 3), np.stack([grass(xb, z) * .5 + rgb(c) * .5 for c in cs], 1), "ground")
    # Gundukan tempat saung berdiri.
    sx, sz = L.SAUNG
    g = float(L.WATER[1])
    V, F = lathe([(2.95, g - .5), (2.55, g - .02), (2.3, g + .15), (1.6, g + .2), (0, g + .22)], 28)
    V = V + np.array([sx, 0, sz])
    b.add((V, F), mix(grass(V[:, 0], V[:, 2]), "dirt", smooth((1.9 - np.hypot(V[:, 0] - sx, V[:, 2] - sz)) / .6) * .7), "ground")
    print("roads tris", b.tris())
    save("roads", b, sharp=0)


# ------------------------------------------------------------ padi

def tufts(P, S, col, blades, segs, rng, height=.5, spread=.2, width=.05):
    """Rumpun daun runcing tiga sisi, dibuat sekaligus untuk ribuan titik.
    Normalnya ditarik ke atas supaya hamparannya lembut, bukan gerigi hitam."""
    n = len(P)
    a = rng.uniform(0, 6.28, (n, 1)) + np.arange(blades) * 2.39996
    lean = spread * rng.uniform(.5, 1.25, (n, blades))
    h = height * rng.uniform(.75, 1.1, (n, blades))
    dirv = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], -1)
    levels = [(0, .1, .75), (.62, .5, 1.0), (1, 1.15, 0)] if segs == 2 else [(0, .1, 1), (1, 1, 0)]
    Vs, Cs, Ns = [], [], []
    for lv, out, wd in levels:
        c = dirv * (lean * out)[..., None]
        c[..., 1] = h * lv
        ks = range(3) if wd else [0]
        for k in ks:
            t = a + k * 2.0944
            off = np.stack([np.cos(t), np.zeros_like(t), np.sin(t)], -1) * width * wd
            Vs.append(P[:, None] + (c + off) * S[:, None, None])
            Cs.append(col[:, None] * np.ones((1, blades, 1)) * ((.62 if segs == 2 else .85) + .48 * lv * (1 if segs == 2 else .5)))
            nn = off / width * .55 + dirv * .25 + np.array([0, 1, 0])
            Ns.append(nn / np.linalg.norm(nn, axis=-1)[..., None])
    m = len(Vs)
    V, col, N = (np.stack(q, 2).reshape(-1, 3) for q in (Vs, Cs, Ns))
    base = np.arange(n * blades)[:, None] * m
    tri = []
    if segs == 2:
        for k in range(3):
            j = (k + 1) % 3
            tri += [[k, 3 + k, 3 + j], [k, 3 + j, j], [3 + k, 6, 3 + j]]
    else:
        for k in range(3):
            tri.append([k, 3, (k + 1) % 3])
    F = np.concatenate([base + np.array(t)[None] for t in tri])
    return (V, [F]), col, N


def plot_of(k, x):
    return np.searchsorted(np.array(L.BUNDS[k]), x)


STYLES = ["rice", "rice_young", "rice", "rice_gold", "rice", "sprout", "rice_young", "rice_gold", "rice"]


def rice():
    rng = np.random.default_rng(4)
    out = {"near": Build("rice_near"), "left": Build("rice_left"), "right": Build("rice_right")}
    for k in range(L.TERRACES):
        for zone, x0, x1, sp in (("near", -32, 32, .58), ("left", -FH + .6, -32, 1.0), ("right", 32, FH - .6, 1.0)):
            # Teras bawah lebih jauh dari rumah: rumpunnya lebih jarang tapi lebih lebar.
            wide = 1.0 if zone != "near" or k < 2 else 1.2
            sp *= wide
            pts = []
            for i, x in enumerate(np.arange(x0 + .2, x1 - .1, sp)):
                a, e = float(L.edge(k, x)) + .42, float(L.edge(k + 1, x)) - .98
                m = int((e - a) / sp)
                z = a + (np.arange(m + 1) + (.5 if i % 2 else 0) * .6) * (e - a) / (m + .3)
                pts.append(np.stack([np.full(m + 1, x), z], 1))
            p = np.concatenate(pts) + rng.uniform(-.06, .06, (sum(map(len, pts)), 2))
            keep = ~L.on_path(p[:, 0], p[:, 1], 1.75)
            for bx in L.BUNDS[k]:
                keep &= np.abs(p[:, 0] - bx - .18 * np.sin(p[:, 1] * 1.3 + bx)) > .58
            keep &= np.hypot(p[:, 0] - L.SAUNG[0], p[:, 1] - L.SAUNG[1]) > 2.85
            p = p[keep]
            st = np.array([STYLES[(q * 5 + k * 3) % len(STYLES)] for q in plot_of(k, p[:, 0])])
            for s in set(st):
                q = p[st == s]
                if s == "sprout":
                    # Baru tanam: jarang dan pendek, airnya kelihatan memantulkan langit.
                    q = q[rng.random(len(q)) < .55]
                P = np.stack([q[:, 0], np.full(len(q), L.WATER[k] - .06), q[:, 1]], 1)
                c = mix(rgb("rice_young" if s == "sprout" else s)[None].repeat(len(q), 0), "leaf",
                        np.clip(.22 + .4 * noise(q[:, 0], q[:, 1], 2.2, 3), 0, .55))
                hgt = dict(sprout=.27, rice_young=.42, rice=.5, rice_gold=.56)[s]
                far = zone != "near" or k > 0
                shp, col, N = tufts(P, rng.uniform(.88, 1.15, len(q)) * (1.75 if zone != "near" else 1 + (wide - 1) * .7), c,
                                    6 if far else (4 if s == "sprout" else 5), 1 if far else 2, rng, hgt, .24, .056 if far else .044)
                out[zone].add(shp, col, "leaf", normal=N)
    # Teras seberang sungai cukup karpet bergelombang: di layar tingginya cuma beberapa piksel.
    carpet = Build("rice_far")
    x = np.linspace(-64, 64, 118)
    for k in range(L.FAR_TERRACES):
        lv = L.BANK + .15 + 1.05 * k
        a, e = L.far_edge(k, x) + 1.1, L.far_edge(k + 1, x) - .7
        T = [0, .02, .2, .4, .6, .8, .98, 1]
        Z = np.stack([a + (e - a) * t for t in T])
        X = np.repeat(x[None], len(T), 0)
        plot = np.floor((X + 70 + 5 * np.sin(k * 2.1)) / 11.5).astype(int)
        gap = np.abs(((X + 70 + 5 * np.sin(k * 2.1)) / 11.5) % 1 - .5) > .455
        H = lv + .34 + .1 * noise(X, Z, .8, k)
        H[[0, -1]] = lv - .15
        H = np.where(gap | (np.abs(X - L.path_x(Z)) < 1.6) | (np.abs(X) > 62.5), lv - .15, H)
        tone = np.stack([rgb(STYLES[(q * 5 + k * 4) % 9].replace("sprout", "rice_young")) for q in plot.ravel()]).reshape(*X.shape, 3)
        c = mix(tone, "leaf", np.clip(.3 + .3 * noise(X, Z, 1.5, 5), 0, .6))
        flat(carpet, np.stack([X, H, Z], -1), haze(c, Z), "far")
    for b in (*out.values(), carpet):
        print(b.name, b.tris())
    save("rice", *out.values(), carpet, sharp=0)


# ------------------------------------------------------------ hutan dan latar

# Titik kamera yang mewakili area main: dari setinggi mata sampai sudut tinggi.
EYES = [(0, 1.5, 4), (-28, 1.6, 13), (28, 1.6, 14), (0, 2.4, 9), (-4, .8, 24), (2, -.8, 47), (-2, .3, 34), (3, 1, 66), (-15, 15, -15),
        (16, 9, 46), (20, 16, 0), (-22, 9, 40), (0, 20, 20), (-30, 6, -12), (32, 6, -12)]


def cull_hidden(builds):
    """Buang muka hutan yang tertutup pohon atau bukit dari semua titik kamera.
    Tetangga muka yang terlihat ikut disimpan supaya geser kamera sedikit tidak
    membuka lubang."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, T, own, n = [], [], [], 0
    for b in builds:
        for i, (v, F, *_rest) in enumerate(b.parts):
            for f in F:
                for k in range(1, f.shape[1] - 1):
                    T.append(f[:, [0, k, k + 1]] + n)
            V.append(v)
            n += len(v)
    trees = np.concatenate(T)
    x = L.columns()
    Z, H = L.terrain(x)
    tv, tf = grid(np.stack([np.repeat(x[None], len(Z), 0), H, Z], -1))
    P = np.concatenate(V + [tv])
    tf = tf[0] + n
    allf = np.concatenate([trees, tf[:, [0, 1, 2]], tf[:, [0, 2, 3]]])
    bvh = BVHTree.FromPolygons(P.tolist(), allf.tolist())
    mid = P[trees].mean(1)
    seen = np.zeros(len(trees), bool)
    for e in EYES:
        o = Vector(e)
        for i in np.flatnonzero(~seen):
            c = Vector(mid[i])
            hit = bvh.ray_cast(o, c - o)
            seen[i] = hit[2] == i or (hit[3] is not None and hit[3] > (c - o).length - .15)
    vert = np.zeros(n, bool)
    vert[trees[seen].ravel()] = True
    n = 0
    for b in builds:
        out = []
        for v, F, *rest in b.parts:
            F = [f[vert[f + n].sum(1) >= 2] for f in F]
            n += len(v)
            used = np.unique(np.concatenate([f.ravel() for f in F])) if F else np.array([], int)
            if not len(used):
                continue
            back = np.full(len(v), -1)
            back[used] = np.arange(len(used))
            c, m, N = rest
            if N is None:
                # Batang: normal cukup arah mendatar dari porosnya.
                N = v - v.mean(0)
                N[:, 1] = 0
                N /= np.linalg.norm(N, axis=1)[:, None] + 1e-6
            out.append((v[used], [back[f] for f in F if len(f)], c[used], m, N[used]))
        b.parts = out


def forest():
    """Lereng: tajuk kecil beragam, batang di baris depan, kelapa dan bambu memecah garis langit."""
    rng = np.random.default_rng(11)
    b = {k: Build(f"forest_{k}") for k in ("front", "back")}
    tones = ["#7C9F58", "#6A9058", "#93AC5C", "#5F8A5E", "#A9B062", "#86A866", "#B4AE68", "#73985F"]
    pts, count = [], dict(tree=0, palm=0, bamboo=0)
    for i in range(16000):
        x, z = rng.uniform(-140, 140), rng.uniform(-120, 168)
        out = max(abs(x) - 47, -31 - z, z - (float(L.far_edge(L.FAR_TERRACES, x)) + 2))
        if out < 0 or (abs(x) < 66 and 9 < z < 100):
            continue
        if abs(z - float(L.road_z(x))) < 4.6 or (abs(z - float(L.river_z(x))) < 5 and abs(x) < 84):
            continue
        if (abs(x - float(L.path_x(z))) < 3 and 60 < z < 115):
            continue
        d = float(np.hypot(x, z - 10))
        # Rapat di depan, makin jauh makin jarang karena yang tampak cuma puncaknya.
        w = rng.uniform(3.6, 6.6) * (1 + min(out, 90) / 95)
        if any((x - a) ** 2 + (z - c) ** 2 < (.435 * (w + q)) ** 2 for a, c, q in pts):
            continue
        pts.append((x, z, w))
        y = float(L.bare(x, z))
        front = out < 16
        fade = lambda c, d=d: haze(c, np.full(len(c), d))
        o = b["front" if front else "back"]
        seen = np.array([-x, 0, 10 - z]) / d
        kind = rng.random()
        if kind < .085:
            palm_lod(o, (x, y, z), rng.uniform(7, 10.5), i, 8, 3, 2.9, fade=fade, bend=rng.uniform(.4, 1.6), tr=.2)
            count["palm"] += 1
            continue
        if kind < .12 and front:
            bamboo_lod(o, (x, y, z), rng.uniform(6.5, 9), i, fade)
            count["bamboo"] += 1
            continue
        tall = rng.uniform(.72, 1.0) if rng.random() < .72 else rng.uniform(1.1, 1.5)
        w *= .86 if tall > 1 else 1
        h = w * tall
        stem = rng.uniform(.9, 1.9) if front else -.14 * h
        if front:
            trunk(o, (x, y, z), stem + h * .35, .17 + w * .015, fade=fade)
        tone = mix(tones[int(rng.integers(8))], tones[int(rng.integers(8))], rng.random() * .6)
        crown(o, (x, y + stem, z), tree_lobes(rng, w, h, 6 if front else 4 if out < 60 else 3), tone, seen, fade=fade)
        count["tree"] += 1
    cull_hidden(list(b.values()))
    print("forest", count, {k: v.tris() for k, v in b.items()})
    save("forest", *b.values(), sharp=0)


def cover():
    """Rumput liar, bunga kecil, dan kerikil di seluruh area main."""
    rng = np.random.default_rng(21)
    b, pb = Build("cover_grass"), Build("cover_pebbles")
    x, z = rng.uniform(-29, 29, 12500), rng.uniform(-13, 60, 12500)
    d = np.min([np.hypot((x - cx) / rx, (z - cz) / rz) + .16 * noise(x, z, 1.1, cx) for cx, cz, rx, rz in DIRT], 0)
    lane = np.abs(z + 9.6 + .8 * np.sin(x / 6))
    ez = z - L.road_z(x)
    f0, f1 = L.edge(0, x) - .3, L.edge(L.TERRACES, x)
    rz = np.abs(z - L.river_z(x))
    bad = L.in_plot(x, z, .15) | (d < 1.02) | (lane < 1.25) | (np.abs(ez) < 1.75) | ((ez > 2.55) & (ez < 3.7)) \
        | ((z > f0) & (z < f1 + .3)) | (rz < 3.1) | L.on_path(x, z, .95) | (z > L.far_edge(0, x) - .6)
    # Lebih rapat di pinggir jalan, tanah, dan sungai; di tengah halaman jarang.
    w = np.maximum.reduce([smooth((1.5 - d) / .4), smooth((3.2 - np.abs(ez)) / 1.2), smooth((4.6 - rz) / 1.2),
                           .75 * smooth((noise(x, z, 3.2, 3) - .1) / .4), np.full_like(x, .1),
                           smooth((1.9 - np.abs(x - L.path_x(z))) / .6) * (z > 15) * (z < 60)])
    k = ~bad & (rng.random(len(x)) < w * .36 * np.where((np.abs(x) > 18) | (z < -6), .45, 1))
    x, z = x[k], z[k]
    y = L.bare(x, z)
    side = L.on_path(x, z, 1.75)
    y = np.where(side, np.maximum(y, L.ground(L.path_x(z), z) - .1 - 1.1 * (np.abs(x - L.path_x(z)) - .95)), y)
    c = mix(grass(x, z), "leaf_dark", rng.uniform(0, .5, len(x)))
    shp, col, N = tufts(np.stack([x, y - .03, z], 1), rng.uniform(.6, 1.35, len(x)), c, 4, 2, rng, .26, .17, .036)
    b.add(shp, col, "leaf", normal=N)
    V0, F0 = ico(2)
    pick = rng.random(len(x)) < .1
    for i in np.flatnonzero(pick):
        tone = ["#F2D98A", "#F3E9DA", "#E3A3A8", "#C9A7D0"][int(noise(x[i], z[i], 6, 5) * 2 + 2) % 4]
        for q in range(3):
            o = rng.uniform(-.16, .16, 2)
            b.add((V0 * [.034, .026, .034] + [x[i] + o[0], y[i] + rng.uniform(.17, .27), z[i] + o[1]], F0), tone, "leaf")
    x, z = rng.uniform(-37, 37, 9000), rng.uniform(-14, 48, 9000)
    d = np.abs(np.min([np.hypot((x - cx) / rx, (z - cz) / rz) + .16 * noise(x, z, 1.1, cx) for cx, cz, rx, rz in DIRT], 0) - 1)
    ez = np.abs(np.abs(z - L.road_z(x)) - 1.7)
    pd = np.abs(np.abs(x - L.path_x(z)) - .72)
    k = ((d < .09) & (z < 11.8) | (ez < .16) | ((pd < .12) & (z > 16) & (z < 47))) & ~L.in_plot(x, z, .1)
    x, z = x[k][:900], z[k][:900]
    y = L.ground(x, z)
    V0, F0 = ico(1)
    for i in range(len(x)):
        s = rng.uniform(.022, .058)
        pb.add((V0 * [s * 1.25, s * .7, s] + [x[i], y[i] + s * .1 - .012, z[i]], F0), mix("stone", "#CDB591", rng.random()), "ground")
    print("cover", len(shp[0]) // 28, b.tris(), pb.tris())
    save("cover", b, pb, sharp=0)


def backdrop():
    a = np.linspace(0, 2 * np.pi, 241)
    r = np.array([138, 152, 165, 178, 190, 202, 214, 228, 244, 258, 272, 286, 300, 320, 345])
    A, R = np.meshgrid(a, r)
    n = lambda k, s: np.sin(A * k + s)
    first = 17 + 7 * n(5, 1) + 5 * n(9, 2.2) + 2.5 * n(17, .7)
    second = 31 + 11 * n(4, 3) + 6 * n(7, .4) + 4 * n(15, 1.9)
    H = -14 + (first + 14) * smooth((R - 138) / 50) * (1 - .45 * smooth((R - 196) / 26)) \
        + (second - first * .55) * smooth((R - 222) / 60) * (1 - .5 * smooth((R - 292) / 45))
    H += 1.6 * np.sin(A * 46 + R * .13) * np.sin(R * .21 + A * 19) * smooth((R - 150) / 30)
    X, Z = R * np.sin(A), 5 + R * np.cos(A)
    base = mix("#7FA070", "#8FB2AA", smooth((R - 185) / 70))
    base = base * (.9 + .12 * np.sin(A * 46 + R * .13) * np.sin(R * .21 + A * 19))[..., None]
    b = Build("hills_far")
    flat(b, np.stack([X, H, Z], -1), haze(base, R, 260), "far")
    # Gunung: kerucut lembut dengan punggung-punggung, sedikit ke kanan dari poros rumah.
    seg, rings = 96, 22
    t = np.linspace(0, 1, rings)
    th = np.linspace(0, 2 * np.pi, seg + 1)
    T, TH = np.meshgrid(t, th, indexing="ij")
    ridge = .5 + .5 * np.cos(TH * 9 + 1.5 * np.sin(TH * 3) + 1.2 * T)
    rad = 11 + 128 * T ** 1.05 * (1 + .1 * np.sin(TH * 3 + 1))
    hh = 86 * (1 - T) ** 1.55 + 3 * np.sin(TH * 2) * (1 - T) - 3.5 * (1 - ridge) * np.sin(np.pi * T ** .8) - 4
    b2 = Build("mountain")
    c = mix("#7E9FA6", "#97B39C", smooth((T - .35) / .5)) * (.88 + .16 * ridge)[..., None]
    flat(b2, np.stack([34 + rad * np.sin(TH), hh, 330 + rad * np.cos(TH)], -1), mix(c, "haze", .28), "far")
    V = b2.parts[0][0]
    top = V[:seg + 1].mean(0)
    # Kawahnya ditutup cekungan kecil.
    ring = V[:seg + 1]
    cap = np.concatenate([ring, [top - np.array([0, 5, 0])]])
    b2.add((cap, [np.stack([np.arange(seg), np.arange(seg) + 1, np.full(seg, seg + 1)], 1)]), mix("#7E9FA6", "haze", .3), "far", closed=False)
    b2.parts[-1] = up_facing(b2.parts[-1])
    print("backdrop", b.tris() + b2.tris())
    b.weld = b2.weld = True
    save("backdrop", b, b2, sharp=0)


clay.reset()
for name, fn in dict(terrain=ground_mesh, water=water, roads=roads, rice=rice, forest=forest, cover=cover, backdrop=backdrop).items():
    if want(name):
        fn()
