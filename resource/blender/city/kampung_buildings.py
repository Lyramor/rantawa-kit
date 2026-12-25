"""Tetangga Jaya: empat rumah, musala, warung, pos ronda, saung.

Rumah tetangga cuma dilihat dari luar, jadi pintunya tertutup dan jendelanya
`glow_window` yang bisa dinyalakan runtime waktu malam. Lantai y = 0, tanah -0,2.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kampung_parts  # noqa: E402
from kampung_parts import (Build, beam, bench, blob, cap, clay, clump, door, face_up, frame, gable_roof, gable_wall,  # noqa: E402
                           hip_roof, lamp, lathe, leaf, leaf_ramp, mix, pot, rbox, rgb, rot, sandals, slope, smooth, sub,
                           text, tiles, tube, wall, walls, window, xf)
from kampung_lib import mark, save  # noqa: E402

PI = math.pi
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def body(b, w, d, h, holes, out, dado, z=0.0):
    """Empat dinding; holes = dict sisi -> daftar lubang."""
    for side, ww, at, ry in (("f", w, (0, 0, z + d / 2), 0), ("b", w, (0, 0, z - d / 2), PI),
                             ("l", d - .16, (-w / 2, 0, z), -PI / 2), ("r", d - .16, (w / 2, 0, z), PI / 2)):
        b.absorb(walls("x", ww, h, .16, holes.get(side, []), at, ry, out, out, dado))


def openings(b, w, d, z, spec, **kw):
    for side, kind, a, e, y0, y1, *o in spec:
        at, ry = dict(f=((0, 0, z + d / 2), 0), b=((0, 0, z - d / 2), PI), l=((-w / 2, 0, z), -PI / 2), r=((w / 2, 0, z), PI / 2))[side]
        if kind == "d":
            b.absorb(door(a, e, y1, o[0], o[1]), at, ry)
        else:
            b.absorb(window(a, e, y0, y1, o[0], o[1], opened=o[2], glow=True, curtain=o[3]), at, ry)


def holes_of(spec):
    out = {}
    for side, kind, a, e, y0, y1, *_ in spec:
        out.setdefault(side, []).append((a, e, y0, y1))
    return out


def corner_posts(b, w, d, h, z, color):
    for x in (-w / 2, w / 2):
        for q in (z - d / 2, z + d / 2):
            b.box(.2, h, .2, (x, 0, q), color, r=.03, seg=2)


def house_a():
    """Pelana peach, teras kecil di depan."""
    b = Build("house_a")
    w, d, h, z = 7.6, 5.6, 2.7, -1.0
    b.box(w + .5, .5, d + .4, (0, -.5, z), "concrete", r=.05, seg=2)
    b.box(4.6, .46, 2.2, (-1.2, -.48, z + d / 2 + 1.0), "concrete", r=.05, seg=2)
    tiles(b, -3.4, 1.0, z + d / 2 + .1, z + d / 2 + 2.0, -.012, .5, "#C98C6A", "#D9B08C")
    sp = [("f", "d", -1.6, -.65, 0, 2.0, "wood", "#A86A45"), ("f", "w", -3.1, -2.1, .85, 1.9, "wood", "moss", True, "cream"),
          ("f", "w", 1.1, 2.7, .85, 1.9, "wood", "moss", True, "cream"), ("l", "w", -.8, .6, .85, 1.9, "wood", "moss", True, "mint"),
          ("r", "w", -1.6, -.4, .85, 1.9, "wood", "moss", True, "mint"), ("b", "w", -2.4, -1.2, .9, 1.9, "wood", "moss", True, "mint"),
          ("b", "d", 1.0, 1.9, 0, 1.95, "wood", "wood_light")]
    body(b, w, d, h, holes_of(sp), "peach", "#C98A6B", z)
    openings(b, w, d, z, sp)
    corner_posts(b, w, d, h, z, "cream")
    for x in (-w / 2, w / 2):
        gable_wall(b, x, z - d / 2, z + d / 2, h - .02, 1.42, "#F0D2B2", .16)
        b.put(lathe([(.24, 0), (.24, .06), (.18, .06), (0, .05)], 18), "wood", (x + (.06 if x > 0 else -.06), h + .55, z), rz=-PI / 2 if x > 0 else PI / 2)
    gable_roof(b, -w / 2 - .6, w / 2 + .6, z - d / 2 - .65, z + d / 2 + .65, h - .12, 1.82)
    slope(b, (-3.8, 2.08, z + d / 2 + 2.35), (1.4, 2.08, z + d / 2 + 2.35), (1.4, 2.5, z + d / 2 + .1), (-3.8, 2.5, z + d / 2 + .1))
    b.add(beam((-3.8, 2.0, z + d / 2 + 2.32), (1.4, 2.0, z + d / 2 + 2.32), .15, .05), "wood")
    for x in (-3.4, -1.2, 1.0):
        b.box(.12, 2.05, .12, (x, -.02, z + d / 2 + 1.95), "wood", r=.025, seg=2)
    b.absorb(bench(1.3), (-2.6, 0, z + d / 2 + .5))
    b.absorb(lamp((-1.1, 2.25, z + d / 2 + 1.0), .05))
    for x, k, c in ((-3.15, 0, "roof"), (.7, 1, "teal"), (.2, 2, "cream")):
        b.absorb(pot(k, 1, c), (x, -.02, z + d / 2 + 1.7), x)
    sandals(b, (-1.1, -.01, z + d / 2 + .3), "red", .2)
    mark("bench", -2.6, .34, z + d / 2 + .56, 0)
    mark("door", -1.1, 0, z + d / 2 + .5, 0)
    return b


def house_b():
    """Limasan mint, serambi menyatu di bawah atap."""
    b = Build("house_b")
    w, d, h, z = 7.2, 5.2, 2.75, -1.1
    b.box(w + .5, .5, d + 2.4, (0, -.5, z + .95), "concrete", r=.05, seg=2)
    f = z + d / 2
    tiles(b, -3.6, 3.6, f + .1, f + 2.0, .004, .5, "#B9C7B4", "#E2D9C2")
    sp = [("f", "d", -.5, .5, 0, 2.02, "wood_light", "cream"), ("f", "w", -2.9, -1.4, .8, 1.95, "wood_light", "mustard", True, "peach"),
          ("f", "w", 1.4, 2.9, .8, 1.95, "wood_light", "mustard", True, "peach"), ("l", "w", -.6, .7, .85, 1.9, "wood_light", "mustard", True, "peach"),
          ("r", "w", -.7, .6, .85, 1.9, "wood_light", "mustard", True, "peach"), ("b", "w", -.7, .7, .9, 1.9, "wood_light", "mustard", True, "peach")]
    body(b, w, d, h, holes_of(sp), "mint", "#8FB39A", z)
    openings(b, w, d, z, sp)
    corner_posts(b, w, d, h, z, "white")
    hip_roof(b, -w / 2 - .6, w / 2 + .6, z - d / 2 - .6, f + 2.35, 2.42, 2.35, "#B06A4A", "#7F4A36", "wood_light", "#9C5B40")
    b.box(w + 1.0, .04, d + 2.7, (0, 2.42, z + .88), "white", r=.01)
    for x in (-3.5, -1.2, 1.2, 3.5):
        b.box(.3, .55, .3, (x, 0, f + 1.9), "#8FB39A", r=.04, seg=2)
        b.box(.15, 1.9, .15, (x, .52, f + 1.9), "white", r=.03, seg=2)
    for a, e in ((-3.4, -1.3), (1.3, 3.4)):
        b.box(e - a, .42, .12, ((a + e) / 2, 0, f + 1.9), "cream", r=.03, seg=2)
        b.box(e - a, .05, .2, ((a + e) / 2, .42, f + 1.9), "wood_light", r=.02, seg=2)
    b.absorb(bench(1.2, False), (2.2, 0, f + .45))
    b.absorb(lamp((0, 2.42, f + 1.1), .12))
    for x, k, c in ((-3.1, 2, "roof"), (-2.4, 1, "cream"), (-1.7, 0, "teal")):
        b.absorb(pot(k, 1, c), (x, 0, f + 1.45), x)
    mark("bench", 2.2, .34, f + .5, 0)
    mark("door", 0, 0, f + .6, 0)
    return b


def planks(b, w, h, at, ry, color, hole=None, n=None):
    """Papan tegak satu-satu, sela tipisnya yang bikin kayu terbaca."""
    n = n or round(w / .26)
    s = sub()
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        tone = mix(color, "wood_dark", .12 + .14 * math.sin(i * 5.3))
        segs = [(0, h)]
        for a, e, y0, y1 in hole or []:
            if a - .02 < x < e + .02:
                segs = [(q0, q1) for q0, q1 in ((0, y0), (y1, h)) if q1 - q0 > .03]
        for q0, q1 in segs:
            s.box(w / n - .012, q1 - q0, .07, (x, q0, 0), tone, r=.012, grad=.12)
    s.box(w, h, .02, (0, 0, -.045), "wood_dark", r=0) if not hole else None
    b.absorb(s, at, ry)


def house_c():
    """Rumah papan berkolong rendah, atap pelana menghadap depan."""
    b = Build("house_c")
    w, d, z, y = 5.6, 6.2, -1.0, .42
    f = z + d / 2
    for x in (-w / 2 + .1, 0, w / 2 - .1):
        for q in (z - d / 2 + .1, z, f - .1, f + 1.5):
            b.put(lathe([(.2, 0), (.2, .12), (.13, .5), (0, .5)], 10), "stone", (x, -.3, q))
            b.box(.16, .7, .16, (x, -.2, q), "wood_dark", r=.02)
    b.box(w + .3, .12, d + 2.1, (0, y - .12, z + .95), "wood", r=.025, seg=2)
    for i in range(24):
        b.box((w + .2) / 24 - .012, .03, 1.95, (-w / 2 - .1 + (i + .5) * (w + .2) / 24, y - .012, f + .95), mix("wood_light", "wood", .3 + .3 * math.sin(i * 3)), r=.008)
    fh = [(-.5, .45, 0, 1.98), (-2.3, -1.2, .8, 1.8), (1.2, 2.3, .8, 1.8)]
    planks(b, w, 2.5, (0, y, f), 0, "wood_light", fh)
    b.box(w, 2.5, .04, (0, y, f - .2), "charcoal", r=0)
    planks(b, w, 2.5, (0, y, z - d / 2), PI, "wood_light")
    planks(b, d, 2.5, (-w / 2, y, z), -PI / 2, "wood_light", [(-.7, .5, .8, 1.8)])
    planks(b, d, 2.5, (w / 2, y, z), PI / 2, "wood_light", [(-.5, .7, .8, 1.8)])
    b.absorb(door(-.5, .45, 1.98, "wood", "#7F9A8A"), (0, y, f))
    for a, e in ((-2.3, -1.2), (1.2, 2.3)):
        b.absorb(window(a, e, .8, 1.8, "wood", "#7F9A8A", glow=True, curtain="mustard"), (0, y, f))
    b.absorb(window(-.7, .5, .8, 1.8, "wood", "#7F9A8A", glow=True, curtain="mustard"), (-w / 2, y, z), -PI / 2)
    b.absorb(window(-.5, .7, .8, 1.8, "wood", "#7F9A8A", glow=True, curtain="mustard"), (w / 2, y, z), PI / 2)
    # Pelana dengan bubungan sepanjang Z: rakit di sumbu X lalu putar.
    r = sub()
    gable_roof(r, -d / 2 - 1.9 - .05, d / 2 + .7, -w / 2 - .75, w / 2 + .75, 2.3, 1.95, "#A8674A", "#74452F", "wood_dark", "#8E5338")
    b.absorb(r, (0, y, z), PI / 2)
    for q in (f, z - d / 2):
        s = sub()
        gable_wall(s, 0, -w / 2, w / 2, 2.48, 1.55, "wood_light", .07)
        b.absorb(s, (0, y, q), PI / 2)
        for i in range(-4, 5):
            t = 1.5 * (1 - abs(i) / 5)
            b.box(.03, t, .02, (i * .52, y + 2.5, q + (.05 if q > z else -.05)), "wood_dark", r=.006)
    for x in (-w / 2 + .1, w / 2 - .1):
        b.box(.13, 2.3, .13, (x, y, f + 1.75), "wood", r=.025, seg=2)
        b.add(beam((x, y + .55, f + .1), (x, y + .55, f + 1.7), .06), "wood")
        for i in range(6):
            b.add(beam((x, y, f + .3 + i * .25), (x, y + .55, f + .3 + i * .25), .035), "wood_light")
    for a, e in ((-w / 2 + .1, -.75), (.75, w / 2 - .1)):
        b.add(beam((a, y + .55, f + 1.75), (e, y + .55, f + 1.75), .06), "wood")
        for i in range(1, 7):
            x = a + (e - a) * i / 7
            b.add(beam((x, y, f + 1.75), (x, y + .55, f + 1.75), .035), "wood_light")
    for i in range(3):
        b.box(1.3, .08, .34, (0, y - .16 - i * .17, f + 2.12 + i * .28), "wood", r=.02, seg=2)
        for s in (-1, 1):
            b.box(.1, max(.05, y - .16 - i * .17 + .3), .24, (s * .5, -.3, f + 2.12 + i * .28), "wood_dark", r=.015)
    b.absorb(bench(1.2), (1.75, y, f + .45))
    b.absorb(pot(1, 1, "roof"), (-2.3, y, f + 1.4))
    b.absorb(pot(2, 1, "cream"), (-1.7, y, f + 1.4))
    b.absorb(lamp((0, y + 2.5, f + .9), .15))
    mark("bench", 1.75, y + .34, f + .5, 0)
    mark("door", 0, y, f + .6, 0)
    return b


def house_d():
    """Biru pudar, denah L: kamar maju ke depan dan garasi motor terbuka."""
    b = Build("house_d")
    w, d, h, z = 7.4, 5.4, 2.7, -1.2
    f = z + d / 2
    b.box(w + .5, .5, d + .4, (0, -.5, z), "concrete", r=.05, seg=2)
    b.box(3.4, .5, 2.2, (2.2, -.5, f + .95), "concrete", r=.05, seg=2)
    b.box(4.2, .44, 2.1, (-1.65, -.48, f + 1.0), "#C9BBA6", r=.04, seg=2)
    sp = [("f", "d", -1.0, -.1, 0, 2.0, "white", "#B5764E"), ("f", "w", -3.1, -1.8, .85, 1.9, "white", "#7E6A5C", False, "cream"),
          ("l", "w", -.8, .6, .85, 1.9, "white", "#7E6A5C", True, "cream"), ("r", "w", -.7, .7, .85, 1.9, "white", "#7E6A5C", True, "cream"),
          ("b", "w", -1, .4, .9, 1.9, "white", "#7E6A5C", True, "cream")]
    body(b, w, d, h, holes_of(sp), "blue", "#7F9FB0", z)
    openings(b, w, d, z, sp)
    corner_posts(b, w, d, h, z, "white")
    s2 = [("f", "w", -.8, .8, .8, 1.95, "white", "#7E6A5C", True, "cream")]
    t = sub()
    body(t, 3.0, 2.0, h, holes_of(s2), "#C7DAE0", "#7F9FB0", 0)
    openings(t, 3.0, 2.0, 0, s2)
    corner_posts(t, 3.0, 2.0, h, 0, "white")
    b.absorb(t, (2.2, 0, f + .95))
    for x in (-w / 2, w / 2):
        gable_wall(b, x, z - d / 2, f, h - .02, 1.4, "#D8E4E4", .16)
    gable_roof(b, -w / 2 - .6, w / 2 + .6, z - d / 2 - .65, f + .65, h - .12, 1.8, "#8C5F52", "#5F3F38", "white", "#7A4F44")
    r = sub()
    gable_roof(r, -1.9, 2.6, -1.5 - .55, 1.5 + .55, h - .1, 1.15, "#8C5F52", "#5F3F38", "white", "#7A4F44")
    gable_wall(r, -1.0, -1.5, 1.5, h, .88, "#D8E4E4", .14)
    b.absorb(r, (2.2, 0, f + .95), PI / 2)
    slope(b, (-3.9, 2.12, f + 2.25), (.45, 2.12, f + 2.25), (.45, 2.5, f + .1), (-3.9, 2.5, f + .1), "#8C5F52", "#5F3F38")
    b.add(beam((-3.9, 2.04, f + 2.22), (.45, 2.04, f + 2.22), .14, .05), "white")
    for x in (-3.55, -1.6):
        b.box(.13, 2.1, .13, (x, -.04, f + 1.9), "white", r=.025, seg=2)
    b.absorb(bench(1.2, False), (-2.6, 0, f + .45))
    b.absorb(lamp((-1.4, 2.3, f + 1.0), .05))
    for x, k, c in ((.45, 0, "teal"), (-3.3, 1, "roof")):
        b.absorb(pot(k, 1, c), (x, -.04, f + 1.55 if x < 0 else f + 1.2), x)
    mark("bench", -2.6, .34, f + .5, 0)
    mark("door", -.55, 0, f + .6, 0)
    return b


def musala():
    """Musala kampung: ruang persegi, serambi, atap tumpang, kubah kecil."""
    b = Build("musala")
    w, d, h, z = 6.4, 5.4, 2.62, -.8
    f = z + d / 2
    b.box(w + .8, .55, d + 2.7, (0, -.5, z + 1.05), "concrete", r=.05, seg=2)
    y = .05
    tiles(b, -3.3, 3.3, f + .1, f + 2.2, y + .004, .45, "#E6DCC6", "#B9CDB9")
    sp = [("f", "d", -.75, .75, 0, 2.1, "#5E8A6C", "#7FA88A"), ("f", "w", -2.6, -1.5, .7, 1.95, "#5E8A6C", "#7FA88A", False, "cream"),
          ("f", "w", 1.5, 2.6, .7, 1.95, "#5E8A6C", "#7FA88A", False, "cream")]
    for s in "lr":
        sp += [(s, "w", -1.8, -.8, .7, 1.95, "#5E8A6C", "#7FA88A", False, "cream"), (s, "w", .7, 1.7, .7, 1.95, "#5E8A6C", "#7FA88A", False, "cream")]
    t = sub()
    ho = holes_of(sp)
    body(t, w, d, h, ho, "white", "#A9C7A6", z)
    for side, kind, a, e, y0, y1, *o in sp:
        at, ry = dict(f=((0, 0, f), 0), l=((-w / 2, 0, z), -PI / 2), r=((w / 2, 0, z), PI / 2))[side]
        if kind == "d":
            t.absorb(door(a, e, y1, o[0], o[1], 0, 2), at, ry)
        else:
            t.absorb(window(a, e, y0, y1, o[0], o[1], opened=False, glow=True, curtain="mint"), at, ry)
            # Lengkung di atas jendela.
            an = np.linspace(0, PI, 13)
            r_ = (e - a) / 2 + .06
            t.add(xf(tube(np.stack([(a + e) / 2 + r_ * np.cos(an), y1 + .02 + .3 * np.sin(an), np.full(13, .1)], 1), .045, 8), at, ry), "#5E8A6C")
    corner_posts(t, w, d, h, z, "#A9C7A6")
    # Relung mihrab di belakang.
    t.box(1.6, 1.9, .9, (0, 0, z - d / 2 - .4), "white", r=.12, seg=3)
    t.put(blob(1.6, .9, 1.0), "#7FA88A", (0, 1.9, z - d / 2 - .4))
    hip_roof(t, -w / 2 - .6, w / 2 + .6, z - d / 2 - .6, f + 2.55, 2.55, 1.6, "#7F9F86", "#4F6E5B", "white", "#6B8B74")
    t.box(w + 1.0, .04, d + 2.95, (0, 2.55, z + .97), "white", r=.01)
    zc = z + .97
    t.box(2.6, .75, 2.6, (0, 3.65, zc), "white", r=.05, seg=2)
    for s in range(4):
        for q in (-.65, 0, .65):
            v = rot(s * PI / 2) @ np.array([q, 0, 1.3])
            t.put(rbox(.32, .3, .05, .02, 2), "white", (v[0], 4.0, zc + v[2]), s * PI / 2, mat="glow_window")
    hip_roof(t, -1.75, 1.75, zc - 1.75, zc + 1.75, 4.36, .85, "#7F9F86", "#4F6E5B", "white", "#6B8B74", .44, .44)
    t.put(lathe([(.62, 0), (.64, .08), (.56, .12), (.66, .3), (.62, .55), (.42, .82), (.18, 1.0), (.05, 1.12), (0, 1.14)], 24), "#8FB8A0", (0, 4.95, zc), mat="metal")
    t.add(tube([(0, 6.05, zc), (0, 6.45, zc)], .025, 6), "mustard", "metal")
    an = np.linspace(.75, 2 * PI - .75, 15)
    t.add(tube(np.stack([.14 * np.sin(an) * 1.0, 6.6 - .14 * np.cos(an), np.full(15, zc)], 1), [.008, .035, .042, .035, .008], 6), "mustard", "metal")
    for x in (-3.3, -1.15, 1.15, 3.3):
        t.box(.3, .5, .3, (x, 0, f + 2.05), "#A9C7A6", r=.04, seg=2)
        t.put(lathe([(.12, 0), (.1, .1), (.1, 1.85), (.15, 2.05), (0, 2.05)], 14), "white", (x, .5, f + 2.05))
    for a, e in ((-3.15, -1.3), (1.3, 3.15)):
        t.box(e - a, .06, .1, ((a + e) / 2, .5, f + 2.05), "#5E8A6C", r=.02, seg=2)
        for i in range(1, 7):
            t.box(.05, .5, .05, (a + (e - a) * i / 7, 0, f + 2.05), "white", r=.012)
    # Beduk di serambi.
    q = sub()
    q.put(lathe([(.3, -.5), (.31, -.47), (.36, -.2), (.38, 0), (.36, .2), (.31, .47), (.3, .5)], 24), "#8A5A3A", rz=PI / 2)
    for s in (-1, 1):
        q.put(lathe([(.315, -.03), (.33, 0), (.315, .03), (0, .035)], 24), "cream", (s * .5, 0, 0), rz=-PI / 2 * s)
        for v in (-.28, .28):
            q.add(beam((s * .3, -.72, v), (s * .3, .1, v * 1.25), .07), "wood_dark")
        q.add(beam((s * .3, -.42, -.3), (s * .3, -.42, .3), .06), "wood_dark")
    t.absorb(q, (2.3, .74, f + .75))
    t.absorb(lamp((0, 2.55, f + 1.1), .15))
    b.absorb(t, (0, y, 0))
    b.box(2.4, .24, .5, (0, -.42, f + 2.65), "concrete", r=.04, seg=2)
    # Tempat wudu di samping kanan.
    b.box(1.0, 1.15, .22, (4.55, -.25, z + .6), "mint", r=.04, seg=2, ry=PI / 2)
    b.box(1.9, 1.15, .22, (4.55, -.25, z - .4), "mint", r=.04, seg=2, ry=PI / 2)
    b.box(.75, .14, 2.9, (4.1, -.24, z - .0), "concrete", r=.03, seg=2)
    for i in range(3):
        v = z - 1.0 + i * .85
        b.add(tube([(4.44, .55, v), (4.3, .55, v), (4.28, .47, v)], .022, 6), "metal", "metal")
        b.put(blob(.06, .06, .06, 2), "teal", (4.38, .59, v))
    # Pengeras suara di tiang.
    b.add(tube([(-4.2, -.3, 1.6), (-4.2, 4.4, 1.6)], .045, 8), "metal", "metal")
    for a in (0, 2.2):
        c = sub()
        c.put(lathe([(.05, 0), (.06, .16), (.1, .3), (.24, .44), (.25, .45), (.23, .44), (.05, .2), (0, .2)], 18), "white", rx=PI / 2, mat="metal")
        b.absorb(c, (-4.2, 4.2 + a * .1, 1.6), a)
    for x, k in ((-3.05, 2), (3.0, 1)):
        b.absorb(pot(k, 1.1, "cream"), (x, y, f + 1.7), x)
    mark("door", 0, y, f + .7, 0)
    mark("serambi_sit", -2.2, y, f + 1.2, 0)
    mark("wudu", 3.95, -.1, z - .15, PI / 2)
    mark("beduk", 1.4, y, f + .75, PI / 2)
    return b


def warung():
    """Warung kampung dari papan, etalase di depan."""
    b = Build("warung")
    w, d, h = 3.8, 2.8, 2.35
    b.box(w + .4, .42, d + .4, (0, -.42, -.2), "concrete", r=.04, seg=2)
    f = -.2 + d / 2
    planks(b, w, 2.8, (0, 0, -.2 - d / 2), PI, "teal")
    planks(b, d, h, (-w / 2, 0, -.2), -PI / 2, "teal")
    planks(b, d, h, (w / 2, 0, -.2), PI / 2, "teal")
    b.box(w - .1, .02, d - .1, (0, h - .02, -.2), "wood", r=0)
    for x in (-w / 2, w / 2):
        b.box(.13, h - .02, .13, (x, 0, f), "wood", r=.025, seg=2)
        b.box(.13, 2.8, .13, (x, 0, -.2 - d / 2), "wood", r=.025, seg=2)
    slope(b, (-w / 2 - .55, 2.12, f + 1.45), (w / 2 + .55, 2.12, f + 1.45), (w / 2 + .55, 2.95, -.2 - d / 2 - .4), (-w / 2 - .55, 2.95, -.2 - d / 2 - .4), "#B97A58", "#7A4C38")
    b.add(beam((-w / 2 - .55, 2.03, f + 1.43), (w / 2 + .55, 2.03, f + 1.43), .16, .05), "wood")
    for x in (-w / 2 - .5, w / 2 + .5):
        b.add(beam((x, 2.05, f + 1.4), (x, 2.88, -1.9), .06, .14), "wood")
    b.box(w, .14, .08, (0, 2.2, f), "teal", r=.02)
    for x in (-w / 2, w / 2):
        V = np.array([[x + s * .035, *p] for s in (1, -1) for p in ((2.3, -1.6), (2.3, f), (2.4, f), (2.86, -1.6))])
        b.add((V, [np.array([[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]])]), "teal")
    for x in (-w / 2 - .35, w / 2 + .35):
        b.add(tube([(x, -.4, f + 1.25), (x, 2.12, f + 1.25)], .05, 8), "bamboo")
    # Etalase: meja kayu 0,75 m dengan toples dan jajanan.
    b.box(w - .2, .72, .5, (0, 0, f - .1), "#D9A25F", r=.03, seg=2, grad=.12)
    b.box(w - .05, .05, .68, (0, .72, f - .06), "wood_light", r=.02, seg=2)
    for i in range(6):
        b.box(.5, .5, .02, (-1.42 + i * .57, .11, f + .155), mix("#D9A25F", "cream", .3), r=.008)
    for i, c in enumerate(["#E6C98E", "#D98A93", "#C98A4B", "mint", "mustard"]):
        x = -1.55 + i * .3
        b.put(lathe([(.1, 0), (.115, .02), (.115, .2), (.09, .23), (0, .23)], 14), mix(c, "white", .25), (x, .77, f - .02))
        b.put(lathe([(.1, 0), (.1, .05), (.03, .07), (0, .07)], 14), ["red", "teal"][i % 2], (x, 1.0, f - .02))
    for i in range(3):
        b.box(.4, .06, .3, (.35 + i * .48, .77, f - .02), "wood", r=.012)
        for k in range(6):
            b.put(blob(.11, .08, .1), [["#C98A4B", "#E0B060"], ["leaf", "leaf_light"], ["orange", "mustard"]][i][k % 2],
                  (.24 + i * .48 + .11 * (k % 3), .86, f - .09 + .13 * (k // 3)))
    # Rak belakang dan renceng jajanan.
    for y in (.95, 1.4, 1.85):
        b.box(w - .3, .035, .32, (0, y, -1.4), "wood_light", r=.01)
        for i in range(14):
            c = ["red", "mustard", "teal", "cream", "leaf", "orange", "blue", "plum"][(i * 3 + int(y * 10)) % 8]
            b.box(.17, .2 + .07 * ((i * 5) % 3), .16, (-1.65 + i * .253, y + .035, -1.38), mix(c, "cream", .15), r=.025, seg=2)
    for i in range(9):
        x = -1.6 + i * .4
        for k in range(5):
            c = ["red", "mustard", "teal", "orange", "plum", "leaf"][(i * 2) % 6]
            b.box(.13, .14, .03, (x, 1.98 - k * .15, f + .08), mix(c, "white", .12 + .14 * (k % 2)), r=.012, rz=.05 * (-1) ** k, mat="cloth")
    b.box(1.7, .4, .05, (0, 2.14, f + 1.5), "cream", r=.03, seg=2)
    text(b, "WARUNG", .27, (0, 2.34, f + 1.535), "red")
    b.absorb(bench(1.5), (-.6, -.2, f + 1.0), PI)
    b.absorb(lamp((0, 2.25, f + .8), .1))
    # Galon, tabung, krat minuman di samping.
    for i in range(2):
        b.box(.42, .26, .32, (1.5, -.2 + i * .27, f + .75), ["red", "teal"][i], r=.03, seg=2)
    for i in range(6):
        b.put(lathe([(.045, 0), (.05, .02), (.05, .15), (.02, .22), (.022, .27), (0, .27)], 10), ["#7F5A3A", "#B7D0B0"][i % 2], (1.37 + .13 * (i % 3), .33, f + .67 + .16 * (i // 3)))
    mark("seller", 0, 0, -.45, 0)
    mark("buyer", .5, -.2, f + .75, PI)
    mark("bench", -.6, .14, f + .95, PI)
    return b


def pos_ronda():
    b = Build("pos_ronda")
    b.box(2.7, .25, 2.4, (0, -.3, 0), "stone", r=.05, seg=2)
    for x in (-1.15, 1.15):
        for z in (-1.0, 1.0):
            b.box(.14, 2.35, .14, (x, -.1, z), "wood", r=.025, seg=2)
    b.box(2.5, .08, 2.2, (0, .28, 0), "wood", r=.02, seg=2)
    for i in range(9):
        b.box(2.42 / 9 - .012, .03, 2.12, (-1.21 + (i + .5) * 2.42 / 9, .345, 0), mix("wood_light", "wood", .25 + .25 * math.sin(i * 4)), r=.008)
    for at, ry, w in (((0, .38, -1.0), PI, 2.2), ((-1.15, .38, 0), -PI / 2, 1.9), ((1.15, .38, 0), PI / 2, 1.9)):
        s = sub()
        for i in range(round(w / .2)):
            s.box(.17, .62, .035, (-w / 2 + .1 + i * w / round(w / .2), 0, 0), mix("mint", "teal", .18 + .1 * (i % 2)), r=.012)
        s.box(w, .06, .1, (0, .62, 0), "wood", r=.018, seg=2)
        b.absorb(s, at, ry)
    hip_roof(b, -1.75, 1.75, -1.6, 1.6, 2.15, 1.0, tw=.4, th=.4)
    b.box(3.0, .04, 2.7, (0, 2.15, 0), "wood_light", r=.01)
    b.absorb(lamp((0, 2.15, .3), .12))
    # Kentongan bambu tergantung di tiang depan.
    b.add(tube([(1.0, 2.1, 1.05), (1.0, 1.75, 1.08)], .008, 5), "ink")
    b.put(lathe([(.07, 0), (.085, .02), (.085, .62), (.07, .64), (0, .64)], 14), "bamboo", (1.0, 1.1, 1.08))
    b.box(.03, .4, .02, (1.0, 1.22, 1.163), "wood_dark", r=.008)
    b.add(tube([(.82, 1.68, 1.05), (.8, 1.3, 1.1)], .014, 6), "wood")
    b.box(1.3, .3, .04, (0, 1.98, 1.63), "cream", r=.03, seg=2)
    text(b, "POS RONDA", .17, (0, 2.13, 1.66), "teal")
    b.box(.9, .12, .32, (0, -.12, 1.32), "wood", r=.03, seg=2)
    b.box(.7, .012, .5, (-.35, .376, -.2), "#D6B67A", r=.005, mat="cloth")
    b.box(.34, .03, .34, (-.35, .39, -.2), "wood", r=.01)
    for i in range(16):
        if (i // 4 + i % 4) % 2:
            b.box(.074, .006, .074, (-.35 - .115 + .077 * (i % 4), .42, -.315 + .077 * (i // 4)), "cream", r=0)
    b.put(lathe([(.05, 0), (.07, .03), (.075, .2), (.05, .25), (.03, .28), (0, .29)], 14), "blue", (.5, .376, -.5))
    mark("sit_l", -.65, .376, .75, 0)
    mark("sit_r", .45, .376, .75, 0)
    mark("guard", 0, -.2, 1.9, 0)
    return b


def thatch(b, x0, x1, z0, z1, y, rise, layers=5):
    """Atap jerami: lapisan gembul bertumpuk, tepinya tidak rata."""
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    for i in range(layers):
        t = i / layers
        w, d = (x1 - x0) * (1 - t * .93), (z1 - z0) * (1 - t * .96)
        n = 44
        a = np.arange(n) * 2 * PI / n
        # Superelips supaya sudutnya membulat.
        q = 5
        r = (np.abs(np.cos(a)) ** q + np.abs(np.sin(a)) ** q) ** (-1 / q)
        ring = []
        for k, (s, h) in enumerate(((.8, .02), (.97, -.05), (1.0, .02), (.92, .14), (.7, .3), (.3, .42), (.0, .46))):
            j = 1 + .022 * np.sin(np.arange(n) * 2.7 + i * 1.7) * (k in (1, 2))
            sag = -.045 * np.abs(np.sin(np.arange(n) * 1.9 + i)) * (k == 1)
            ring.append(np.stack([cx + r * np.cos(a) * w / 2 * s * j, y + rise * t + h * rise * .75 + sag, cz - r * np.sin(a) * d / 2 * s * j], 1))
        V = np.concatenate(ring)
        kk = np.arange(n)
        jj = np.roll(kk, -1)
        F = [np.concatenate([np.stack([kk + m * n, jj + m * n, jj + (m + 1) * n, kk + (m + 1) * n], 1) for m in range(6)])]
        c = np.concatenate([np.repeat(rgb(m)[None], n, 0) for m in ("wood", "#B08A4C", "#C99F58", "straw", "#E2C57C", "straw", "straw")])
        c = c * (1 + .09 * np.sin(np.tile(np.arange(n), 7) * 2.3 + i))[:, None]
        b.add((V, F), c, closed=False)
        P = V[F[0]]
        nr = np.cross(P[:, 1] - P[:, 0], P[:, 3] - P[:, 0])
        if nr[2 * n:3 * n, 1].sum() < 0:
            v, f_, cc, m_, nn = b.parts[-1]
            b.parts[-1] = (v, [f_[0][:, ::-1]], cc, m_, nn)


def saung():
    b = Build("saung")
    for x in (-1.2, 1.2):
        for z in (-1.0, 1.0):
            b.put(lathe([(.17, 0), (.18, .06), (.12, .16), (0, .16)], 10), "stone", (x, -.06, z))
            b.add(tube([(x, 0, z), (x, 1.2, z), (x * .98, 2.25, z * .98)], .06, 9, 9), "bamboo")
            for y in (.5, 1.1, 1.7):
                b.add(tube([(x, y - .02, z), (x, y + .02, z)], .068, 9), "#A98F4E")
    for z in (-1.0, 1.0):
        b.add(tube([(-1.35, .4, z), (1.35, .4, z)], .055, 8), "wood")
        b.add(tube([(-1.4, 2.12, z), (1.4, 2.12, z)], .045, 8), "bamboo")
    for x in (-1.2, 0, 1.2):
        b.add(tube([(x, .33, -1.15), (x, .33, 1.15)], .05, 8), "wood")
        b.add(tube([(x, 2.18, -1.2), (x, 2.18, 1.2)], .035, 8), "bamboo")
    for i in range(24):
        z = -1.12 + i * 2.24 / 23
        b.add(tube([(-1.36, .475, z), (1.36, .475, z)], .049, 7), mix("bamboo", "#DDC88C", .3 + .3 * math.sin(i * 2.7)))
    for y in (.72, .92):
        b.add(tube([(-1.2, y, -1.0), (1.2, y, -1.0)], .028, 7), "bamboo_green")
        for x in (-1.2, 1.2):
            b.add(tube([(x, y, -1.0), (x, y, 1.0)], .028, 7), "bamboo_green")
    thatch(b, -1.95, 1.95, -1.75, 1.75, 2.12, 1.3)
    b.box(1.2, .014, .9, (.35, .52, -.3), "#C98F5A", r=.006, mat="cloth")
    for i in range(4):
        b.box(.05, .006, .88, (-.05 + i * .27, .531, -.3), ["red", "teal"][i % 2], r=.002, mat="cloth")
    # Rantang, kendi, dan caping yang ditinggal di saung.
    for i in range(3):
        b.put(lathe([(.09, 0), (.1, .01), (.1, .075), (.105, .08), (0, .08)], 16), ["cream", "blue", "cream"][i], (.7, .53 + i * .082, -.45))
    b.add(tube([(.6, .56, -.45), (.6, .85, -.45), (.8, .85, -.45), (.8, .56, -.45)], .01, 6, 14), "metal", "metal")
    b.put(lathe([(.06, 0), (.12, .07), (.1, .16), (.035, .22), (.045, .28), (0, .28)], 16), "roof", (.25, .53, -.6))
    b.put(lathe([(.27, 0), (.26, .015), (.02, .17), (0, .18)], 22), "straw", (-.85, .53, -.5))
    b.box(.7, .07, .24, (0, .18, 1.38), "wood_light", r=.02, seg=2)
    for x in (-.25, .25):
        b.box(.08, .22, .18, (x, -.03, 1.38), "wood", r=.015)
    mark("sit_l", -.55, .53, .85, 0)
    mark("sit_r", .5, .53, .85, 0)
    mark("nap", 0, .53, -.2, PI / 2)
    return b


clay.reset()
JOBS = dict(house_a=house_a, house_b=house_b, house_c=house_c, house_d=house_d, musala=musala, warung=warung, pos_ronda=pos_ronda, saung=saung)
for n, fn in JOBS.items():
    if not ONLY or n in ONLY:
        q = fn()
        print(n, q.tris())
        save(n, q)
        if n.startswith("house"):
            kampung_parts.LITE = True
            q = fn()
            kampung_parts.LITE = False
            print(n, "far", q.tris())
            save(n + "_far", q)
