"""Bagian yang dipakai banyak bangunan kampung: jendela, pintu, atap, bangku, pot."""
import math

import bpy
import numpy as np

from kampung_lib import (C, Build, beam, blob, clay, clump, curve, lathe, leaf, leaf_ramp, mix, rbox, rgb, roof, rot,
                         smooth, tube, wall, xf)


# Rumah di baris belakang memakai versi hemat: genteng besar, krepyak polos, tanpa pot.
LITE = False


def sub(name="sub"):
    return Build(name)


def text(b, s, size, at, color, ry=0, depth=.012, mat="clay"):
    """Tulisan timbul. Hurufnya dari kurva font bawaan Blender, dibulatkan sedikit."""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = s, size, "CENTER", "CENTER"
    cu.extrude, cu.bevel_depth, cu.offset, cu.resolution_u = depth, .004, size * .025, 3
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = clay.to_mesh(ob).data
    V = np.array([v.co[:] for v in me.vertices])
    by = {}
    for p in me.polygons:
        by.setdefault(len(p.vertices), []).append(list(p.vertices))
    b.put((V, [np.array(f) for f in by.values()]), color, at, ry, mat=mat, closed=False)
    bpy.data.objects.remove(bpy.context.view_layer.objects.active)


def frame(b, x0, x1, y0, y1, color, w=.09, d=.2, sill=True):
    """Kusen di bidang XY."""
    b.box(w, y1 - y0 + w, d, (x0 - w / 2 + .01, y0 - (w / 2 if sill else 0), 0), color, r=.018, seg=2)
    b.box(w, y1 - y0 + w, d, (x1 + w / 2 - .01, y0 - (w / 2 if sill else 0), 0), color, r=.018, seg=2)
    b.box(x1 - x0 + 2 * w, w, d + .02, ((x0 + x1) / 2, y1 - .01, 0), color, r=.018, seg=2)
    if sill:
        b.box(x1 - x0 + 2 * w + .06, w * .8, d + .1, ((x0 + x1) / 2, y0 - w * .8 + .01, .03), color, r=.02, seg=2)


def window(x0, x1, y0, y1, color="wood", shutter="teal", opened=True, glow=False, curtain="cream", bars=True):
    """Jendela kayu dengan daun krepyak. Muka luar = +Z."""
    b = sub()
    frame(b, x0, x1, y0, y1, color)
    w, h = x1 - x0, y1 - y0
    if glow:
        b.box(w, h, .02, ((x0 + x1) / 2, y0, -.02), "cream", r=0, mat="glow_window")
        b.box(.045, h, .06, ((x0 + x1) / 2, y0, .01), color, r=.012)
        b.box(w, .04, .06, ((x0 + x1) / 2, y0 + h * .66, .01), color, r=.012)
        # Gorden tipis di dalam bingkai supaya kacanya tidak kosong.
        for s in (-1, 1):
            V, F = rbox(w * .27, h * .97, .02, .008)
            b.put((V, F), curtain, ((x0 + x1) / 2 + s * w * .355, y0 + .01, .002), mat="cloth")
    elif bars:
        for i in range(1, 5):
            b.add(tube([(x0 + w * i / 5, y0, 0), (x0 + w * i / 5, y1, 0)], .012, 6), "wood_dark")
        b.box(w, .03, .03, ((x0 + x1) / 2, y0 + h * .5, 0), "wood_dark", r=.008)
    if opened:
        lw = w / 2
        for s, hx in ((-1, x0), (1, x1)):
            leafb = sub()
            shutter_leaf(leafb, lw, h, shutter)
            # Engsel di sisi luar; daunnya terbuka hampir rata ke tembok.
            b.absorb(mirror(leafb) if s < 0 else leafb, (hx, y0, .11), ry=(-.55 if s > 0 else .55))
    return b


def mirror(b):
    m = sub()
    for V, F, c, mt, n in b.parts:
        m.parts.append((V * [-1, 1, 1], [f[:, ::-1] for f in F], c, mt, n))
    return m


def shutter_leaf(b, w, h, color):
    """Satu daun krepyak, engsel di x=0, melebar ke +X."""
    t = .035
    if LITE:
        b.box(w, h, t, (w / 2, 0, 0), color, r=.01)
        return
    b.box(.055, h, t, (.0275, 0, 0), color, r=.01)
    b.box(.055, h, t, (w - .0275, 0, 0), color, r=.01)
    for y in (0, h * .5 - .025, h - .055):
        b.box(w - .06, .055, t, (w / 2, y, 0), color, r=.01)
    n = 4
    for k, (a, e) in enumerate(((.055, h * .5 - .025), (h * .5 + .03, h - .055))):
        for i in range(n):
            y = a + (e - a) * (i + .5) / n
            b.box(w - .1, (e - a) / n * 1.05, .012, (w / 2, y - (e - a) / n * .5, 0), mix(color, "ink", .12), r=.004, rx=.45)


def door(x0, x1, h, color="wood", panel=None, opened=0.0, leafs=1, inner=False):
    """Pintu panel. opened = sudut buka ke dalam (-Z)."""
    b = sub()
    frame(b, x0, x1, 0, h, color, .1, .2, sill=False)
    w = (x1 - x0) / leafs
    for i in range(leafs):
        d = sub()
        panel = panel or color
        d.box(w - .01, h - .02, .045, (w / 2, .01, 0), panel, r=.012, grad=.1)
        for y0, y1 in ((.12, .42), (.5, .93)):
            for z in (.02, -.03):
                d.box(w - .2, h * (y1 - y0), .02, (w / 2, h * y0, z), mix(panel, "cream", .13), r=.009)
        for z in (.05, -.05):
            d.put(blob(.05, .05, .05, 2), "metal", (w - .08, .8, z), mat="metal")
        if i == 0:
            b.absorb(d, (x0, 0, 0), ry=opened)
        else:
            b.absorb(mirror(d), (x1, 0, 0), ry=-opened)
    return b


def cap(b, p, q, color="#B5563A", r=.085):
    """Nok bulat penutup pertemuan dua bidang genteng, tersusun ruas demi ruas."""
    p, q = np.array(p, float), np.array(q, float)
    n = max(2, round(np.linalg.norm(q - p) / .42))
    P = np.array([p + (q - p) * i / (n * 2) for i in range(n * 2 + 1)])
    R = np.where(np.arange(n * 2 + 1) % 2, r * .9, r * 1.12)
    b.add(tube(P, R, 8), color, grad=0)


def slope(b, eL, eR, rR, rL, color="roof", dark="#8E4530", tw=.5, th=.6, **kw):
    if LITE:
        tw, th = tw * 2.4, th * 2.2
    s, sh, under = roof(eL, eR, rR, rL, tw, th, **kw)
    b.add(s, mix(dark, mix(color, "peach", .12), np.clip(sh, 0, 1)), closed=False)
    face_up(b)
    b.add(under, "wood_light", closed=False)
    face_up(b, -1)


def face_up(b, sign=1):
    V, F, c, m, n = b.parts[-1]
    f = F[0]
    k = f.shape[1] - 1
    nr = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, k]] - V[f[:, 0]]) + np.cross(V[f[:, 2]] - V[f[:, 1]], V[f[:, 0]] - V[f[:, 1]])
    if nr[:, 1].sum() * sign < 0:
        b.parts[-1] = (V, [f[:, ::-1]], c, m, n)


def hip_roof(b, x0, x1, z0, z1, y, rise, color="roof", dark="#8E4530", fascia="wood", capc="#B5563A", tw=.5, th=.6):
    d = (z1 - z0) / 2
    zm = (z0 + z1) / 2
    w = x1 - x0
    if w >= z1 - z0:
        a, e = (x0 + d * .95, y + rise, zm), (x1 - d * .95, y + rise, zm)
    else:
        a = e = ((x0 + x1) / 2, y + rise, zm)
    A, B_, C_, D = (x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)
    slope(b, A, B_, e, a, color, dark, tw, th)
    slope(b, C_, D, a, e, color, dark, tw, th)
    slope(b, B_, C_, e, e, color, dark, tw, th)
    slope(b, D, A, a, a, color, dark, tw, th)
    up = np.array([0, .05, 0])
    for p, q in ((A, a), (D, a), (B_, e), (C_, e)):
        cap(b, np.array(p) + up, np.array(q) + up, capc)
    if a != e:
        cap(b, np.array(a) + up, np.array(e) + up, capc, .1)
    b.put(blob(.26, .22, .26), capc, np.array(a) + up * 1.4)
    b.put(blob(.26, .22, .26), capc, np.array(e) + up * 1.4)
    for p, q in ((A, B_), (B_, C_), (C_, D), (D, A)):
        b.add(beam(np.array(p) - [0, .08, 0], np.array(q) - [0, .08, 0], .15, .05, .015), fascia)


def gable_roof(b, x0, x1, z0, z1, y, rise, color="roof", dark="#8E4530", fascia="wood", capc="#B5563A", tw=.5, th=.6):
    """Pelana, bubungan sepanjang X."""
    zm = (z0 + z1) / 2
    slope(b, (x0, y, z1), (x1, y, z1), (x1, y + rise, zm), (x0, y + rise, zm), color, dark, tw, th)
    slope(b, (x1, y, z0), (x0, y, z0), (x0, y + rise, zm), (x1, y + rise, zm), color, dark, tw, th)
    cap(b, (x0 - .04, y + rise + .05, zm), (x1 + .04, y + rise + .05, zm), capc, .11)
    for z in (z0, z1):
        b.add(beam((x0, y - .08, z), (x1, y - .08, z), .15, .05, .015), fascia)
        for x in (x0, x1):
            b.add(beam((x, y - .06, z), (x, y + rise - .06, zm), .06, .2, .015), fascia)


def gable_wall(b, x, z0, z1, y, rise, color, th=.14):
    """Segitiga penutup di ujung pelana, bidang tegak lurus X."""
    zm = (z0 + z1) / 2
    V = np.array([[x + s * th / 2, *p] for s in (1, -1) for p in ((y, z0), (y, z1), (y + rise, zm))])
    b.add((V, [np.array([[0, 1, 2], [5, 4, 3]]), np.array([[0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]])]), color)


def tiles(b, x0, x1, z0, z1, y, size=.4, a="tile", c2="#CDA27C", gap=.012, checker=True):
    nx, nz = max(1, round((x1 - x0) / size)), max(1, round((z1 - z0) / size))
    if LITE:
        nx, nz = 1, 1
    dx, dz = (x1 - x0) / nx, (z1 - z0) / nz
    V, F, col = [], [], []
    for i in range(nx):
        for j in range(nz):
            p, q = x0 + i * dx + gap, z0 + j * dz + gap
            k = len(V)
            V += [[p, y, q], [p, y, q + dz - 2 * gap], [p + dx - 2 * gap, y, q + dz - 2 * gap], [p + dx - 2 * gap, y, q]]
            F.append([k, k + 1, k + 2, k + 3])
            t = ((i + j) % 2 if checker else 0) + .18 * math.sin(i * 12.9 + j * 78.2)
            col += [mix(a, c2, np.clip(t, 0, 1))] * 4
    b.add((np.array(V), [np.array(F)]), np.array(col), closed=False)


def bench(w=1.6, bamboo=True):
    """Bangku panjang, dudukan 0,34 m sesuai kontrak."""
    b = sub()
    if LITE:
        return b
    c = "bamboo" if bamboo else "wood_light"
    for x in (-w / 2 + .1, w / 2 - .1):
        for z in (-.18, .18):
            b.add(tube([(x, 0, z), (x, .3, z)], .035, 8), "wood")
        b.add(tube([(x, .13, -.18), (x, .13, .18)], .025, 6), "wood")
        b.add(tube([(x, .3, -.2), (x + .0, .78, -.29)], .032, 8), "wood")
    for i in range(6):
        z = -.2 + i * .082
        b.add(tube([(-w / 2, .305, z), (w / 2, .305, z)], .037, 8), mix(c, "wood_light", .3 * (i % 2)))
    for y in (.5, .62, .74):
        b.add(tube([(-w / 2, y, -.23 - .19 * (y - .3)), (w / 2, y, -.23 - .19 * (y - .3))], .03, 8), c)
    return b


def pot(kind=0, s=1.0, color="roof"):
    b = sub()
    if LITE:
        return b
    b.put(lathe([(.1, 0), (.135, .02), (.165, .2), (.19, .22), (.19, .27), (.165, .275), (.15, .24), (0, .24)], 16), color)
    b.put(lathe([(.15, .235), (.08, .26), (0, .265)], 12), "wood_dark")
    if kind == 0:
        for i in range(11):
            a, up = i * 2.39996, .5 + .8 * (i % 4) / 4
            V, F = leaf(.42, .1, .8, 4, .025)
            V = V @ rot(0, -up, 0).T @ rot(a).T + [0, .25, 0]
            b.add((V, F), mix("leaf_dark", "leaf_light", (i % 5) / 5), "leaf")
    elif kind == 1:
        sh, lit = clump((.46, .42, .46), 8, 3, 3, .35)
        b.put(sh, leaf_ramp(lit), (0, .42, 0), mat="leaf")
        for i in range(8):
            a = i * 2.4
            b.put(blob(.07, .07, .07, 2), ["pink", "red", "cream"][i % 3], (math.cos(a) * .19, .44 + .04 * (i % 4), math.sin(a) * .19), mat="leaf")
    else:
        for i in range(8):
            a = i * .785
            V, F = leaf(.55, .09, .12, 4, .03, .25)
            V = V @ rot(0, -1.25 - .12 * (i % 2), 0).T @ rot(a).T + [0, .24, 0]
            c = np.repeat(rgb("leaf_dark")[None], len(V), 0)
            c[0::4] = c[2::4] = mix("#D6CF86", "leaf_light", .3)
            b.add((V, F), c, "leaf")
    out = sub()
    return out.absorb(b, s=s)


def lamp(at, drop=.25):
    b = sub()
    x, y, z = at
    b.add(tube([(x, y, z), (x, y - drop, z)], .008, 5), "ink")
    b.put(lathe([(.16, 0), (.15, .03), (.05, .1), (.03, .13), (0, .135)], 24), "teal", (x, y - drop - .1, z))
    b.put(blob(.11, .13, .11), "cream", (x, y - drop - .1, z), mat="glow_lamp")
    return b


def sandals(b, at, color, ry=0):
    for s in (-1, 1):
        V, F = rbox(.085, .025, .22, .012, 2)
        b.put((V, F), color, (at[0] + s * .06, at[1], at[2]), ry + s * .1)
        b.add(xf(tube([(-.035, .02, .02), (0, .055, .045), (.035, .02, .02)], .009, 5, 6), (at[0] + s * .06, at[1], at[2]), ry + s * .1), "ink")


def walls(name, w, h, th, holes, at, ry, out="cream", inn="cream", dado="sage", dado_h=.75):
    """Satu dinding jadi satu node: dua warna luar-dalam plus list bawah."""
    b = Build(name)
    V, F = wall(w, h, th, holes)
    n = len(V) // 2
    c = np.concatenate([np.repeat(rgb(out)[None], n, 0), np.repeat(rgb(inn)[None], n, 0)])
    c = c * (1 - .1 * (1 - smooth(V[:, 1] / 1.0)))[:, None]
    b.add(xf((V, F), at, ry), c)
    if dado:
        V, F = wall(w, dado_h, th + .03, [(a, e, y0, min(y1, dado_h)) for a, e, y0, y1 in holes if y0 < dado_h], cuts=(.2,))
        c = np.concatenate([np.repeat(rgb(dado)[None], len(V) // 2, 0), np.repeat(rgb(dado)[None], len(V) // 2, 0)])
        b.add(xf((V, F), at, ry), c * (1 - .16 * (1 - smooth(V[:, 1] / .5)))[:, None])
        # Lis pemisah, putus di pintu.
        xs = [-w / 2] + sorted(v for a, e, y0, y1 in holes if y0 < dado_h for v in (a, e)) + [w / 2]
        for a, e in zip(xs[::2], xs[1::2]):
            if e - a > .05:
                b.put(rbox(e - a, .05, th + .06, .015), mix(dado, "cream", .55), np.array(at) + rot(ry) @ np.array([(a + e) / 2, dado_h - .02, 0]), ry)
    return b
