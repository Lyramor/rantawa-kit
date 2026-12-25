"""Properti kampung: pagar, jemuran, kandang, jerami, orang-orangan sawah, sumur,
jembatan, tiang listrik, ayam."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kampung_land as L  # noqa: E402
from kampung_lib import grid, mark, save  # noqa: E402
from kampung_parts import (Build, beam, blob, clay, clump, curve, face_up, hip_roof, lathe, leaf, leaf_ramp, mix,  # noqa: E402
                           rbox, rgb, rot, smooth, sub, tube, xf)

PI = math.pi
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def fence():
    """Satu ruas pagar bambu 2 m, pusat di tengah."""
    b = Build("fence")
    for y in (.28, .66):
        b.add(tube([(-1.0, y, .04), (1.0, y, .04)], .03, 7), "wood_light")
    for i in range(9):
        h = .92 + .05 * math.sin(i * 2.3)
        x = -.89 + i * .2225
        b.put(lathe([(.045, -.12), (.046, h - .05), (.03, h), (0, h + .015)], 8), mix("bamboo", "#E2CF98", .3 + .3 * math.sin(i * 1.9)), (x, 0, 0), rz=.03 * math.sin(i * 4))
    for x in (-.98, .98):
        b.put(lathe([(.06, -.15), (.062, .98), (.045, 1.04), (0, 1.05)], 9), "wood", (x, 0, .02))
    return b


def cloth_panel(b, x0, x1, y, drop, color, stripe=None, seed=0, z=0.0):
    """Kain tersampir di tali: dua lapis dengan lipatan lembut."""
    nx, ny = 13, 9
    u, v = np.linspace(0, 1, nx), np.linspace(0, 1, ny)
    U, W = np.meshgrid(u, v)
    fold = .035 * np.sin(U * 9 + seed) * (.25 + W) + .02 * np.sin(U * 17 + seed * 2) * W
    for s in (1, -1):
        d = drop * (1 if s > 0 else .8)
        Z = np.stack([x0 + (x1 - x0) * U, y - d * W + .012 * np.cos(U * 6 + seed) * W, z + s * (.02 + .03 * np.sqrt(W)) + fold], -1)
        c = np.repeat(rgb(color)[None], nx * ny, 0)
        if stripe:
            m = (np.sin(W * 24) > .35) | (np.sin(U * 20) > .75)
            c = np.where(m.reshape(-1, 1), rgb(stripe), c)
        V, F = grid(Z)
        F = F if s < 0 else [F[0][:, ::-1]]
        b.add((V, F), c, "cloth", closed=False)
        # Sisi dalamnya juga diberi muka supaya tidak bolong dari belakang.
        b.add((V - [0, 0, s * .008], [F[0][:, ::-1]]), c, "cloth", closed=False)


def shirt(b, x, y, color, trim, s=1.0, seed=0):
    t = sub()
    t.put(rbox(.46, .56, .09, .04, 2), color, (0, -.6, 0), mat="cloth")
    for q in (-1, 1):
        t.add(beam((q * .2, -.1, 0), (q * .38, -.34, 0), .17, .085, .035, 2), color, "cloth")
        t.put(blob(.05, .07, .05, 2), "wood", (q * .17, .01, 0))
    t.put(rbox(.2, .04, .1, .015), trim, (0, -.06, 0), mat="cloth")
    t.put(rbox(.465, .04, .095, .015), trim, (0, -.6, 0), mat="cloth")
    b.absorb(t, (x, y, 0), .06 * math.sin(seed), s)


def clothesline():
    b = Build("clothesline")
    for x in (-1.9, 1.9):
        b.add(tube([(x, -.15, 0), (x, 1.72, 0)], .05, 8), "bamboo")
        b.add(tube([(x, 1.62, -.3), (x, 1.62, .3)], .035, 8), "bamboo")
    b.add(tube([(-1.9, 1.62, 0), (0, 1.56, 0), (1.9, 1.62, 0)], .011, 5, 10), "cream")
    b.add(tube([(-1.9, 1.62, -.26), (0, 1.58, -.26), (1.9, 1.62, -.26)], .011, 5, 10), "cream")
    cloth_panel(b, -1.72, -.85, 1.59, .95, "blue", "#6F8FA6", 1)
    shirt(b, -.45, 1.575, "cream", "teal", 1, 1)
    shirt(b, .22, 1.57, "moss", "cream", .9, 2)
    cloth_panel(b, .62, 1.0, 1.57, .52, "mustard", None, 3)
    cloth_panel(b, 1.1, 1.75, 1.6, .85, "pink", "cream", 5)
    return b


def chicken_shape(body="#C97B45", tail="#5A4038"):
    b = sub()
    b.put(blob(.2, .19, .28), body, (0, .19, 0), rx=-.15)
    b.add(tube([(0, .22, .07), (0, .31, .12), (0, .36, .125)], [.07, .05, .045], 9, 6), mix(body, "cream", .25))
    b.put(blob(.095, .095, .1), mix(body, "cream", .25), (0, .375, .13))
    b.put(lathe([(.02, 0), (.0, .045)], 6), "mustard", (0, .37, .175), rx=PI / 2)
    for i, y in enumerate((.415, .43, .42)):
        b.put(blob(.02, .05, .04, 2), "red", (0, y, .155 - i * .025))
    b.put(blob(.02, .04, .025, 2), "red", (0, .325, .17))
    for s in (-1, 1):
        b.put(blob(.016, .018, .016, 2), "ink", (s * .042, .385, .15))
        b.put(blob(.05, .12, .19), mix(body, "wood_dark", .25), (s * .092, .2, -.01), rx=-.2)
        b.add(tube([(s * .045, .11, .0), (s * .045, .0, .01)], .01, 5), "mustard")
        for q in (-.5, 0, .5):
            b.add(tube([(s * .045, .008, .01), (s * .045 + .035 * math.sin(q), .006, .01 + .045 * math.cos(q))], .008, 4), "mustard")
    for i in range(5):
        V, F = leaf(.17, .06, .8, 3, .02, oval=True, lift=.9 - .1 * i)
        b.add(xf((V, F), (0, .23, -.1), PI + (i - 2) * .22), tail, "leaf")
    return b


def chickens():
    a = Build("hen").absorb(chicken_shape())
    c = Build("rooster").absorb(chicken_shape("#B5563A", "#3F5A55"), s=1.2)
    return a, c


def coop():
    """Kandang ayam panggung kecil dari papan dan bilah bambu."""
    b = Build("coop")
    for x in (-.65, .65):
        for z in (-.42, .42):
            b.box(.08, 1.3, .08, (x, -.1, z), "wood", r=.015)
    b.box(1.45, .05, .98, (0, .42, 0), "wood_light", r=.015)
    b.box(1.3, .7, .03, (0, .46, -.42), "wood_light", r=.01)
    for x in (-.65, .65):
        for i in range(5):
            b.box(.025, .7, .13, (x, .46, -.32 + i * .16), "wood_light", r=.01)
    for i in range(9):
        if i not in (5, 6):
            b.add(tube([(-.6 + i * .15, .46, .42), (-.6 + i * .15, 1.17, .42)], .018, 6), "bamboo")
    b.box(1.36, .06, .06, (0, 1.14, .42), "wood", r=.015)
    r = sub()
    from kampung_parts import gable_roof
    gable_roof(r, -.95, .95, -.75, .75, 1.17, .5, tw=.32, th=.32)
    b.absorb(r)
    b.add(beam((.23, .44, .45), (.23, -.1, 1.15), .28, .025, .008), "wood")
    for i in range(5):
        b.box(.28, .02, .025, (.23, .36 - i * .1, .56 + i * .13), "wood_dark", r=.006, rx=.65)
    for i in range(14):
        b.put(blob(.14, .06, .1, 2), "straw", (-.45 + .07 * i, .49, .1 * math.sin(i * 3)))
    b.absorb(chicken_shape("#E0C9A0", "#A9805A"), (-.25, .5, .05), .7)
    b.put(lathe([(.1, 0), (.15, .05), (.14, .06), (0, .03)], 14), "roof", (-.75, -.02, .95))
    return b


def haystack():
    b = Build("haystack")
    V, F = lathe([(.0, 0), (.95, 0), (1.12, .22), (1.1, .6), (.92, 1.05), (.62, 1.45), (.28, 1.78), (.08, 1.95), (0, 1.97)], 30)
    a = np.arctan2(V[:, 2], V[:, 0])
    k = 1 + .045 * np.sin(a * 9 + V[:, 1] * 4) + .03 * np.sin(a * 17 + 2)
    V = V * np.stack([k, np.ones(len(V)), k], 1)
    b.add((V, F), mix("#B8904E", "straw", smooth(V[:, 1] / .9)) * (1 + .09 * np.sin(a * 23))[:, None])
    rng = np.random.default_rng(2)
    for i in range(130):
        t, y = rng.uniform(0, 6.28), rng.uniform(.05, 1.7)
        r = np.interp(y, [0, .22, .6, 1.05, 1.45, 1.78], [1.0, 1.12, 1.1, .92, .62, .28])
        V, F = leaf(rng.uniform(.25, .5), .05, .5, 2, .03, base=.7)
        b.add(xf(xf((V, F), rx=rng.uniform(.7, 1.2)), (r * .98 * math.cos(t), y + .1, r * .98 * math.sin(t)), PI / 2 - t), mix("straw", "#EBD493", rng.random()))
    b.add(tube([(0, 1.7, 0), (.02, 2.35, 0)], .04, 7), "wood")
    return b


def scarecrow():
    b = Build("scarecrow")
    b.add(tube([(0, -.3, 0), (0, 1.75, 0)], .04, 8), "wood")
    b.add(tube([(-.78, 1.18, 0), (.78, 1.22, 0)], .032, 8), "wood")
    b.put(lathe([(.2, .62), (.27, .66), (.25, .95), (.21, 1.22), (.1, 1.33), (0, 1.33)], 18), "#B5483A", mat="cloth")
    for i in range(9):
        a = i * .698
        b.put(rbox(.13, .2, .03, .012), ["#B5483A", "#A03F33"][i % 2], (.225 * math.sin(a), .5, .225 * math.cos(a)), a, mat="cloth")
    for s in (-1, 1):
        b.add(tube([(s * .14, 1.2, 0), (s * .64, 1.19, 0)], [.13, .1, .12], 12, 6), "#B5483A", "cloth")
        for i in range(8):
            a = i * .785
            b.add(beam((s * .62, 1.19 + .05 * math.sin(a), .05 * math.cos(a)), (s * .82, 1.16 + .1 * math.sin(a), .1 * math.cos(a)), .025, None, .008), "straw")
    b.box(.13, .14, .02, (-.1, .84, .235), "mustard", r=.008, rz=.1, rx=-.08, mat="cloth")
    b.put(blob(.36, .38, .35), "#E6CD9C", (0, 1.52, 0), mat="cloth")
    b.add(tube([(-.13, 1.36, .05), (0, 1.35, .13), (.13, 1.36, .05)], .03, 6, 7), "mustard", "cloth")
    for s in (-1, 1):
        for r in (-1, 1):
            b.add(beam((s * .075 - .025, 1.56 - .025 * r, .163), (s * .075 + .025, 1.56 + .025 * r, .163), .013, None, .004), "ink")
    b.add(tube([(-.075, 1.47, .16), (0, 1.445, .172), (.075, 1.47, .16)], .009, 5, 9), "ink")
    b.put(lathe([(.42, 0), (.4, .025), (.2, .15), (.03, .27), (0, .275)], 26), "straw", (0, 1.62, 0), rz=.07)
    return b


def well():
    """Sumur timba dengan tiang kerekan."""
    b = Build("well")
    b.put(lathe([(1.1, -.3), (1.12, .0), (1.08, .04), (0, .05)], 28), "concrete")
    b.put(lathe([(.62, .0), (.64, .05), (.64, .66), (.68, .7), (.68, .78), (.5, .78), (.48, .7), (.48, .1), (0, .1)], 28), "stone", grad=.15)
    rng = np.random.default_rng(1)
    for r in range(4):
        for i in range(12):
            a = (i + .5 * (r % 2)) * PI / 6
            b.put(rbox(.29, .135, .06, .028, 2), mix("stone_dark", "#C2B8A6", rng.random()), (.625 * math.sin(a), .06 + r * .155, .625 * math.cos(a)), a)
    b.put(lathe([(.47, .3), (0, .3)], 20), "white", mat="water_sawah")
    for x in (-.78, .78):
        b.box(.11, 1.95, .11, (x, 0, 0), "wood", r=.02, seg=2)
    b.add(beam((-.95, 1.9, 0), (.95, 1.9, 0), .11, .11, .02), "wood")
    b.put(lathe([(.12, -.03), (.12, -.02), (.09, 0), (.12, .02), (.12, .03), (0, .03)], 16), "metal", (0, 1.72, 0), rz=PI / 2, mat="metal")
    b.add(tube([(0, 1.83, .12), (0, 1.72, .12), (.0, .95, .16)], .012, 5, 7), "straw")
    b.add(tube([(0, 1.83, -.12), (0, 1.72, -.12), (-.15, 1.0, -.5), (-.35, .8, -.55)], .012, 5, 9), "straw")
    k = sub()
    k.put(lathe([(.1, 0), (.14, .22), (.15, .23), (.13, .23), (.1, .06), (0, .06)], 16), "teal")
    k.add(tube([(-.14, .22, 0), (0, .38, 0), (.14, .22, 0)], .01, 5, 9), "metal", "metal")
    b.absorb(k, (0, .8, .59), .2)
    b.absorb(k, (.85, .04, .75), .8, 1.15)
    b.put(lathe([(.24, 0), (.33, .16), (.34, .17), (.31, .16), (.2, .03), (0, .03)], 20), "red", (-.9, .04, .8))
    return b


def bridge():
    """Jembatan: pangkal beton, gelagar kayu, lantai papan, pagar bambu.
    y = 0 di permukaan papan, memanjang di Z, 7,8 m."""
    b = Build("bridge")
    n = 32
    for i in range(n):
        z = -3.9 + 7.8 * (i + .5) / n
        b.box(1.86 + .05 * math.sin(i * 3.7), .065, 7.8 / n - .018, (.02 * math.sin(i * 2.1), -.065, z), mix("wood_light", "wood", .35 + .35 * math.sin(i * 2.9)), r=.014)
    for x in (-.62, .62):
        b.add(beam((x, -.17, -3.95), (x, -.17, 3.95), .18, .2, .03), "wood")
    for z in (-3.35, 3.35):
        b.box(2.3, 1.5, 1.1, (0, -1.75, z), "concrete", r=.08, seg=2, grad=.2)
    for z in (-1.1, 1.1):
        for x in (-.62, .62):
            b.put(lathe([(.22, -2.3), (.19, -1.9), (.15, -.3), (0, -.3)], 14), "concrete", (x, 0, z), grad=.3)
        b.box(1.75, .2, .32, (0, -.42, z), "concrete", r=.04, seg=2)
    for x in (-.93, .93):
        for i in range(6):
            z = -3.6 + i * 1.44
            b.put(lathe([(.05, -.3), (.05, .88), (.035, .92), (0, .925)], 9), "bamboo", (x, 0, z))
        for y in (.46, .8):
            zz = np.linspace(-3.8, 3.8, 12)
            b.add(tube([(x * 1.02, y + .012 * math.sin(q * 2), q) for q in zz], .036, 8), "#D3BC78")
            for i in range(6):
                b.add(tube([(x * 1.0, y - .035, -3.6 + i * 1.44), (x * 1.0, y + .035, -3.6 + i * 1.44)], .058, 8), "wood_light")
    mark("lean", .55, 0, .3, PI / 2)
    return b


def pole():
    b = Build("pole")
    b.put(lathe([(.13, -.3), (.12, .4), (.085, 6.0), (0, 6.05)], 10), "wood", grad=.15)
    b.add(beam((0, 5.62, -.62), (0, 5.62, .62), .09, .09, .015), "wood_dark")
    for x in (-.52, 0, .52):
        b.put(lathe([(.035, 0), (.05, .03), (.03, .06), (.045, .09), (0, .13)], 10), "cream", (0, 5.7 if x else 6.02, x))
    # Lampu jalan melengkung ke arah jalan (-Z).
    b.add(tube([(0, 4.5, 0), (0, 4.85, -.35), (0, 4.8, -.95)], .028, 7, 9), "metal", "metal")
    b.put(lathe([(.17, 0), (.15, .04), (.05, .12), (0, .13)], 16), "teal", (0, 4.7, -.98))
    b.put(blob(.15, .12, .15), "cream", (0, 4.7, -.98), mat="glow_lamp")
    return b


def powerline():
    b = Build("powerline")
    y = lambda x, z: float(L.bare(x, z))
    for (x0, z0), (x1, z1) in zip(L.POLES, L.POLES[1:]):
        for o in (-.52, .52):
            t = np.linspace(0, 1, 15)
            # Pangkalnya digeser menyilang karena palang tiang tegak lurus kabel.
            P = np.stack([x0 + (x1 - x0) * t, (y(x0, z0) + 5.83) * (1 - t) + (y(x1, z1) + 5.83) * t - 2.6 * t * (1 - t),
                          z0 + (z1 - z0) * t + o], 1)
            b.add(tube(P, .016, 4), "ink")
    return b


clay.reset()
JOBS = dict(fence=fence, clothesline=clothesline, coop=coop, haystack=haystack, scarecrow=scarecrow, well=well, bridge=bridge,
            pole=pole, powerline=powerline)
for n, fn in JOBS.items():
    if not ONLY or n in ONLY:
        q = fn()
        print(n, q.tris())
        save(n, q)
if not ONLY or "chicken" in ONLY:
    for n, q in zip(("hen", "rooster"), chickens()):
        print(n, q.tris())
        save(n, q)
