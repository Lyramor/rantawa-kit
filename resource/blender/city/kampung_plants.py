"""Tanaman kampung: kelapa, pisang, bambu, pohon rindang, perdu, batu."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kampung_crowns import crown, palm_lod, plump_leaf  # noqa: E402
from kampung_lib import (Build, blob, clay, clump, curve, ico, lathe, leaf, leaf_ramp, mix, rgb, rot, save,  # noqa: E402
                         smooth, tube, xf)

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def aim(shape, p, z, up=(0, 1, 0), s=1):
    """Arahkan sumbu +Z bentuk ke vektor z."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    y = np.asarray(up, float) - z * z.dot(up)
    y /= np.linalg.norm(y) + 1e-9
    V, F = shape
    return (V * s) @ np.array([np.cross(y, z), y, z]) + np.asarray(p, float), F


def bush(b, size, at, seed, lumps=9, sub=4, tone=None, amt=.35, trim=True, flat=.35):
    (V, F), lit = clump(size, lumps, sub, seed, flat_bottom=flat)
    c = leaf_ramp(lit)
    if tone:
        c = mix(c, tone, amt)
    b.add((V + np.asarray(at, float), F), c, "leaf")
    return V + np.asarray(at, float)


def sprigs(b, size, at, n, seed, length=.16, width=.1, tone="leaf_light", turn=0.0):
    """Daun gembul rebah di permukaan gumpalan, seperti sisik. Kalau tegak malah
    kelihatan seperti duri."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        ph, th = math.acos(1 - 1.15 * (i + .5) / n), i * 2.39996 + turn
        d = np.array([math.cos(th) * math.sin(ph), math.cos(ph), math.sin(th) * math.sin(ph)])
        p = np.asarray(at) + d * np.asarray(size) * .45
        t = np.array([d[0], -.25, d[2]]) + rng.uniform(-.6, .6, 3)
        t -= d * t.dot(d)
        t /= np.linalg.norm(t) + 1e-6
        L = length * rng.uniform(.85, 1.25)
        V, F, N = plump_leaf(L, width * rng.uniform(.9, 1.15))
        zz = t + d * .42
        c = mix(mix("leaf", tone, rng.uniform(.2, 1)), "leaf_dark", .45 * (1 - V[:, 2] / L))
        b.add(aim((V, F), p - t * L * .45, zz, d), c, "leaf", closed=False, normal=aim((N, F), (0, 0, 0), zz, d)[0])


def frond(b, p, yaw, elev, L, seed, droop=1.45, pairs=7):
    t = np.linspace(0, 1, 8)
    a = elev - droop * t ** 1.25
    step = L / 7
    hz = np.concatenate([[0], np.cumsum(np.cos(a[:-1]) * step)])
    y = np.concatenate([[0], np.cumsum(np.sin(a[:-1]) * step)])
    dirh = np.array([math.sin(yaw), 0, math.cos(yaw)])
    side = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    P = np.asarray(p) + hz[:, None] * dirh + y[:, None] * np.array([0, 1, 0])
    b.add(tube(P, [.06, .045, .02], 3), "#A3A95C", "leaf")
    for i in range(pairs):
        u = .14 + .84 * i / (pairs - 1)
        q = np.array([np.interp(u, t, P[:, k]) for k in range(3)])
        tan = np.cos(np.interp(u, t, a)) * dirh + np.array([0, np.sin(np.interp(u, t, a)), 0])
        ln = L * .34 * (math.sin(math.pi * min(1, u * .82 + .16)) ** .7)
        for s in (-1, 1):
            d = side * s * (1 - .45 * u) + tan * (.42 + .5 * u) + np.array([0, -.16, 0])
            c = mix("leaf_dark", "leaf_light", .35 + .4 * u + .12 * math.sin(i * 7 + seed))
            b.add(aim(leaf(ln, .27, .75, 2, .045, base=.45), q, d), c, "leaf")
    q = P[-1]
    b.add(aim(leaf(L * .16, .13, .4, 2, .03, base=.4), q, P[-1] - P[-2]), "leaf_light", "leaf")


def palm(name, h, bend, n, seed):
    b = Build(name)
    pts = [(0, -.15, 0), (bend * .12, h * .3, 0), (bend * .45, h * .66, 0), (bend, h, 0)]
    P = curve(pts, 26)
    # Ruas batang: jari-jari berdenyut pelan, bukan cincin tajam.
    R = np.interp(np.linspace(0, 1, 26), [0, .08, .3, 1], [.36, .26, .2, .155]) * (1 + .055 * np.array([(-1) ** i for i in range(26)]))
    V, F = tube(P, R, 8)
    c = np.repeat(np.array([mix("trunk", "#B59A78", .3 + .4 * (i % 2)) for i in range(26)]), 8, 0)
    b.add((V, F), np.concatenate([c, c[:2]]))
    top = P[-1]
    b.put(blob(.42, .5, .42), "#9C8F55", top + [0, .02, 0], mat="leaf")
    for i in range(n):
        ring = i % 3
        frond(b, top + [0, .12, 0], i * 2.39996 + seed, [.95, .5, .08][ring], [2.1, 2.45, 2.2][ring], i + seed, [1.5, 1.45, 1.35][ring])
    for i in range(5):
        a = i * 1.256 + .4
        b.put(blob(.3, .35, .3, 2), ["#B7A24D", "leaf", "#A9A04E"][i % 3], top + [math.cos(a) * .24, -.18 - .05 * (i % 2), math.sin(a) * .24], mat="leaf")
    print(name, b.tris())
    save(name[8:], b, sharp=0)


def palm_far():
    """Kelapa untuk baris belakang dan seberang sungai."""
    b = Build("palm_far")
    palm_lod(b, (0, 0, 0), 6.6, 3, 12, 6, 2.5, "leaf", bend=1.0, tr=.16)
    print("palm_far", b.tris())
    save("palm_far", b, sharp=0)


def banana():
    b = Build("banana")
    rng = np.random.default_rng(3)
    for sx, sz, h, n, sd in ((0, 0, 2.0, 8, 0), (.62, -.35, 1.45, 7, 2), (-.5, -.5, 1.05, 6, 4), (.15, .55, .6, 5, 5)):
        b.add(tube([(sx, -.1, sz), (sx + .02, h * .5, sz), (sx + .06, h, sz)], [.15 * (h / 2) ** .4, .115 * (h / 2) ** .3, .07], 10, 7),
              mix("#A9B36A", "#8E8A58", .3), "leaf", grad=.25)
        for i in range(n):
            a = i * 2.39996 + sd
            up = 1.15 - .8 * i / n
            L = (1.0 + .5 * h / 2) * rng.uniform(.85, 1.1)
            lf = leaf(L * 1.1, .66, 1.2 - .5 * up, 6, .045, .2, base=.1, oval=True)
            V, F = lf
            # Tepi daun sobek sedikit, ciri pisang yang paling kebaca.
            k = np.arange(len(V)) // 4
            V = V * np.stack([1 - .2 * (k % 3 == 2), np.ones(len(V)), np.ones(len(V))], 1)
            d = np.array([math.sin(a) * math.cos(up), math.sin(up), math.cos(a) * math.cos(up)])
            tone = mix("leaf", "leaf_light", rng.uniform(.1, .9))
            col = np.repeat(tone[None], len(V), 0)
            col[1::4] = mix(tone, "#DCE0A0", .4)
            b.add(aim((V, F), (sx + .06 + d[0] * .05, h - .08, sz + d[2] * .05), d), col, "leaf")
    # Tandan pisang.
    for i in range(14):
        a, y = i * 1.05, 1.72 - .07 * (i // 5)
        b.put(blob(.065, .19, .065, 2), "#C9C25A", (.17 + math.cos(a) * .1, y - .04 * (i % 2), .16 + math.sin(a) * .1), rx=.4 * math.sin(a), rz=-.4 * math.cos(a), mat="leaf")
    b.put(blob(.11, .22, .11), "plum", (.17, 1.28, .16), mat="leaf")
    b.add(tube([(.06, 1.95, 0), (.15, 1.98, .12), (.17, 1.7, .16), (.17, 1.35, .16)], .02, 5, 8), "leaf", "leaf")
    print("banana", b.tris())
    save("banana", b, sharp=0)


def bamboo():
    b = Build("bamboo")
    rng = np.random.default_rng(8)
    for i in range(11):
        a, r = i * 2.39996, .21 * math.sqrt(i) + .05
        x, z = r * math.cos(a), r * math.sin(a)
        h = rng.uniform(4.6, 7.0) * (1 - .25 * r)
        out = np.array([math.cos(a), 0, math.sin(a)]) * (1.0 + rng.uniform(0, .9))
        P = curve([(x, -.1, z), (x + out[0] * .1, h * .4, z + out[2] * .1), (x + out[0] * .45, h * .78, z + out[2] * .45),
                   (x + out[0] * 1.15, h, z + out[2] * 1.15)], 13)
        R = np.linspace(.082, .024, 13) * np.where(np.arange(13) % 2, 1.16, .94)
        V, F = tube(P, R, 6)
        tone = mix("bamboo_green", "bamboo", rng.random())
        c = np.repeat(np.array([mix(tone, "#EAD9A0" if j % 2 else tone, .45) for j in range(13)]), 6, 0)
        b.add((V, F), np.concatenate([c, c[:2]]), "leaf")
        for j, u in enumerate((.68, .97)):
            q = P[int(u * 12)]
            s = rng.uniform(.75, 1.15) * (1.05 - .3 * u)
            sh, lit = clump((2.1 * s, 1.25 * s, 1.7 * s), 10, 3 if j else 2, i * 7 + j, .4, .4)
            b.put(sh, mix(leaf_ramp(lit), "#B4C56C", .3), q + rng.uniform(-.25, .25, 3), ry=a, mat="leaf")
            for m in range(4):
                an = rng.uniform(0, 6.28)
                d = np.array([math.cos(an), rng.uniform(-.7, .1), math.sin(an)])
                b.add(aim(leaf(.6, .13, .5, 2, .03), q + d * .68 * s, d), mix("leaf", "#C4D07C", rng.random()), "leaf")
    print("bamboo", b.tris())
    save("bamboo", b, sharp=0)


def shade_tree():
    b = Build("tree_shade")
    b.add(tube([(0, -.2, 0), (.05, .7, .02), (-.05, 1.7, 0), (.1, 2.7, .05)], [.62, .4, .34, .36], 14, 12), "trunk", grad=.3)
    for i in range(7):
        a = i * .9 + .3
        b.add(tube([(.12 * math.cos(a), .75, .12 * math.sin(a)), (.5 * math.cos(a), .18, .5 * math.sin(a)),
                    (1.0 * math.cos(a), -.08, 1.0 * math.sin(a))], [.16, .15, .04], 7, 7), mix("trunk", "wood_dark", .15))
    tips = [(2.1, 4.3, .5), (-1.9, 4.2, .9), (.4, 4.5, -2.0), (-.6, 4.4, 2.1), (.1, 5.4, 0), (1.5, 4.6, -1.5), (-1.7, 4.6, -1.2), (1.5, 4.4, 1.9)]
    for i, t in enumerate(tips):
        t = np.array(t)
        b.add(tube([(.08, 2.3, .04), (t[0] * .4, 3.1, t[2] * .4), t], [.2, .13, .05], 7, 8), "trunk")
        sz = (3.3, 2.3, 3.2) if i != 4 else (3.8, 2.6, 3.8)
        bush(b, sz, t + [t[0] * .28, .35, t[2] * .28], i + 40, 14, 4 if i == 4 else 3, ["#8FB05F", "leaf_dark", None][i % 3], .3, flat=.3)
        sprigs(b, sz, t + [t[0] * .28, .35, t[2] * .28], 16, i, .46, .34)
    print("shade", b.tris())
    save("tree_shade", b, sharp=0)


def fruit_tree():
    b = Build("tree_mango")
    b.add(tube([(0, -.15, 0), (.04, .7, 0), (-.06, 1.5, .04), (.02, 2.2, 0)], [.24, .16, .14, .12], 10, 9), "trunk", grad=.25)
    for i, (x, y, z, s) in enumerate(((0, 2.95, 0, 2.3), (.75, 2.5, .35, 1.6), (-.7, 2.55, .3, 1.7), (.1, 2.5, -.75, 1.6))):
        bush(b, (s, s * .82, s), (x, y, z), i + 70, 10, 4 if i == 0 else 3, "leaf_dark" if i % 2 else "#8FB05F", .3, flat=.35)
        sprigs(b, (s, s * .82, s), (x, y, z), 13, i + 9, .34, .23)
    for i in range(9):
        a = i * 2.4
        b.put(blob(.13, .17, .12), mix("mustard", "leaf_light", (i % 3) / 2.5), (math.cos(a) * 1.02, 2.12 + .13 * (i % 4), math.sin(a) * 1.0), mat="leaf")
    print("mango", b.tris())
    save("tree_mango", b, sharp=0)


def knobs(size, n, seed, r=.21):
    """Kubah dari gumpalan daun kecil: satu inti, sisanya kenop gembul beda ukuran."""
    rng = np.random.default_rng(seed)
    s = np.asarray(size, float) / 2
    out = [((0, s[1] * .7, 0), s * [.74, .86, .74])]
    for i in range(n):
        ph, th = math.acos(1 - .98 * (i + .5) / n), i * 2.39996 + seed
        d = np.array([math.cos(th) * math.sin(ph), math.cos(ph) * 1.15, math.sin(th) * math.sin(ph)])
        k = r * rng.uniform(.68, 1.4)
        out.append((np.array([0, s[1] * .62, 0]) + d * (s - k * .55) * .86, (k, k * .8, k)))
    return out


def shrubs():
    b = Build("shrub")
    crown(b, (0, -.02, 0), knobs((1.15, .95, 1.05), 11, 1), "leaf", None, "leaf", light="#BCCB74", dark="leaf_deep")
    crown(b, (.52, -.03, .2), knobs((.66, .52, .6), 6, 4, .15), "#93AF5C", None, "leaf", light="#C6D27E", dark="leaf_deep")
    print("shrub", b.tris())
    save("shrub", b, sharp=0)
    b = Build("shrub_flower")
    lobes = knobs((1.1, 1.05, 1.02), 11, 7)
    crown(b, (0, -.02, 0), lobes, "#769B58", None, "leaf", light="#A9C06C", dark="leaf_deep")
    for i in range(8):
        # Bunganya menempel di puncak gumpalan, bukan di bola khayal di luarnya.
        q, k = lobes[i + 1]
        d = q - np.array([0, .25, 0])
        d /= np.linalg.norm(d)
        p = q - np.array([0, .02, 0]) + d * np.array(k) * .84
        c = ["pink", "#E2A0A0", "#D9736B"][i % 3]
        for k in range(5):
            a = k * 1.2566
            u = np.cross(d, [0, 1, .1])
            u /= np.linalg.norm(u)
            w = np.cross(d, u)
            o = u * math.cos(a) + w * math.sin(a)
            b.add(aim(leaf(.12, .1, .35, 3, .03, .05, base=.3, oval=True), p + d * .025, o + d * .45, d), c, "leaf")
        b.put(blob(.05, .05, .05, 1), "mustard", p + d * .05, mat="leaf")
    print("shrub_flower", b.tris())
    save("shrub_flower", b, sharp=0)


def taro():
    b = Build("taro")
    rng = np.random.default_rng(5)
    for i in range(9):
        a, up = i * 2.39996, rng.uniform(.5, 1.15)
        h = rng.uniform(.45, .85)
        top = np.array([math.cos(a) * h * .5, h, math.sin(a) * h * .5])
        b.add(tube([(0, -.05, 0), top * [.4, .6, .4], top], [.028, .016], 5, 5), "#A3B36A", "leaf")
        V, F = leaf(.6, .5, .7, 4, .035, .12, base=.35, oval=True)
        V = V - [0, 0, .12]
        c = np.repeat(mix("leaf_dark", "leaf_light", rng.random())[None], len(V), 0)
        c[1::4] = mix(c[1], "#D5DDA0", .4)
        b.add(aim((V, F), top, [math.cos(a), -.25, math.sin(a)]), c, "leaf")
    print("taro", b.tris())
    save("taro", b, sharp=0)


def reeds():
    b = Build("reeds")
    rng = np.random.default_rng(6)
    for i in range(17):
        a, r = i * 2.39996, .08 * math.sqrt(i)
        d = np.array([math.cos(a) * rng.uniform(.15, .55), 1, math.sin(a) * rng.uniform(.15, .55)])
        b.add(aim(leaf(rng.uniform(.6, 1.25), .075, .55, 2, .03, base=.6), (r * math.cos(a), -.06, r * math.sin(a)), d, (math.cos(a), 0, math.sin(a))),
              mix("leaf_dark", "#BCC878", rng.random()), "leaf", grad=.3)
    for i in range(5):
        a = i * 1.3
        p = np.array([math.cos(a) * .16, 0, math.sin(a) * .16])
        q = p * 2.2 + [0, 1.05 + .1 * (i % 3), 0]
        b.add(tube([p, p * 1.4 + [0, .6, 0], q], [.012, .008], 4, 5), "#B4AC6C", "leaf")
        b.put(blob(.06, .26, .06, 2), "#D8C08C", q, mat="leaf")
    print("reeds", b.tris())
    save("reeds", b, sharp=0)


def rocks():
    for name, spec in (("rock_a", [((0, .12, 0), (1.0, .62, .8)), ((.55, .05, .25), (.55, .36, .5)), ((-.42, .03, .34), (.38, .26, .34))]),
                       ("rock_b", [((0, .1, 0), (.7, .5, .85)), ((-.4, .04, -.2), (.42, .3, .46))])):
        b = Build(name)
        for i, (at, s) in enumerate(spec):
            V, F = ico(3)
            n = sum(np.sin(V @ np.array(q) + i * 2 + len(name)) for q in ((2.1, .7, 1.3), (-1.2, 2.3, .8), (.6, -1.5, 2.6)))
            V = V * (1 + .075 * n)[:, None] * np.array(s) / 2
            moss = smooth((V[:, 1] / s[1] * 2 - .45 + .12 * n) / .4)
            b.add((V + at, F), mix(mix("stone_dark", "#BDB5A6", smooth((V[:, 1] / s[1] + .5))), "#9BAA6B", moss * .6), "ground")
        print(name, b.tris())
        save(name, b, sharp=0)


clay.reset()
JOBS = dict(palm=lambda: (palm("kampung_palm_a", 6.9, 1.25, 11, .3), palm("kampung_palm_b", 5.1, .5, 10, 1.4), palm_far()), banana=banana, bamboo=bamboo,
            shade=shade_tree, mango=fruit_tree, shrubs=shrubs, taro=taro, reeds=reeds, rocks=rocks)
for k, f in JOBS.items():
    if not ONLY or k in ONLY:
        f()
