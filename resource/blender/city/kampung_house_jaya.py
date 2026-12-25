"""Rumah keluarga Jaya: teras, ruang tamu yang bisa dimasuki, dapur tungku.

Lantai rumah y = 0, halaman y = -0,2. Ruang tamu x -4,4..0,9 z -1,0..2,4;
dapur di belakangnya z -4,4..-1,2; sisi kanan kamar yang pintunya tertutup.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kampung_parts  # noqa: E402
from kampung_parts import (Build, beam, bench, blob, clump, clay, curve, door, face_up, frame, hip_roof, lamp, lathe, leaf,  # noqa: E402
                           leaf_ramp, mix, pot, rbox, rgb, rot, sandals, slope, smooth, sub, text, tiles, tube, walls,
                           window, xf)
from kampung_lib import mark, save  # noqa: E402

PI = math.pi
W, H, T = 9.0, 2.78, .16


def shell():
    fl = Build("floor")
    fl.box(9.4, .5, 7.4, (0, -.5, -1), "concrete", r=.05, seg=2)
    tiles(fl, .98, 4.4, -4.42, 2.42, .004, .45)
    tiles(fl, -4.42, .98, -1.05, 2.42, .004, .45)
    tiles(fl, -4.42, .98, -4.42, -1.05, .004, .5, "#B9AFA3", "#AFA598")
    te = Build("terrace")
    te.box(9.4, .5, 2.85, (0, -.5, 3.95), "concrete", r=.05, seg=2)
    tiles(te, -4.6, 4.6, 2.62, 5.3, .004, .45, "#C8785A", "#D08E6B")
    te.box(2.3, .3, .5, (0, -.4, 5.58), "concrete", r=.05, seg=2)
    for x in (-4.4, -1.5, 1.5, 4.4):
        te.box(.24, .3, .24, (x, 0, 5.1), "cream", r=.03, seg=2)
        te.box(.13, 1.94, .13, (x, .2, 5.1), "wood", r=.025, seg=2)
        for s in (-1, 1):
            if abs(x + s * .4) < 4.5:
                te.add(beam((x, 1.75, 5.1), (x + s * .36, 2.12, 5.1), .07), "wood")
    te.add(beam((-4.75, 2.17, 5.1), (4.75, 2.17, 5.1), .14, .1, .02), "wood")
    for a, e in ((-4.4, -1.5), (1.5, 4.4)):
        for y in (.28, .62):
            te.add(beam((a, y, 5.1), (e, y, 5.1), .07, .06, .015), "wood_light")
        n = 9
        for i in range(1, n):
            x = a + (e - a) * i / n
            te.add(beam((x, .3, 5.1), (x, .62, 5.1), .045, .03, .01), "wood_light")
    ws = [
        walls("wall_front", W, H, T, [(-1.3, -.1, 0, 2.02), (-3.75, -2.35, .8, 1.95), (1.95, 3.45, .8, 1.95)], (0, 0, 2.5), 0),
        walls("wall_back", W, H, T, [(-.45, .45, 0, 1.98), (2.1, 3.6, .95, 1.9)], (0, 0, -4.5), PI),
        walls("wall_left", 7.0, H, T, [(1.2, 2.5, .8, 1.9), (-2.4, -1.4, 1.0, 1.85)], (-4.5, 0, -1), -PI / 2),
        walls("wall_right", 7.0, H, T, [(-1.6, -.3, .8, 1.9), (1.2, 2.4, .8, 1.9)], (4.5, 0, -1), PI / 2),
        walls("wall_mid", 5.5, H, .13, [(2.05, 2.95, 0, 2.02)], (-1.75, 0, -1.1), 0, dado=None),
        walls("wall_inner", 6.9, H, .13, [(-2.75, -1.9, 0, 1.98)], (1.0, 0, -1), -PI / 2, dado=None),
    ]
    f, bk, l, r, mid, inner = ws
    f.absorb(door(-1.3, -.1, 2.02, "wood", "teal", 1.75, 2), (0, 0, 2.5))
    f.absorb(window(-3.75, -2.35, .8, 1.95), (0, 0, 2.5))
    f.absorb(window(1.95, 3.45, .8, 1.95, opened=True, glow=True, curtain="peach"), (0, 0, 2.5))
    kampung_parts.LITE = True  # krepyak sisi belakang dibuat polos
    bk.absorb(door(-.45, .45, 1.98, "wood", "wood_light", .0), (0, 0, -4.5), PI)
    bk.absorb(window(2.1, 3.6, .95, 1.9), (0, 0, -4.5), PI)
    kampung_parts.LITE = False
    l.absorb(window(1.2, 2.5, .8, 1.9), (-4.5, 0, -1), -PI / 2)
    l.absorb(window(-2.4, -1.4, 1.0, 1.85, opened=False), (-4.5, 0, -1), -PI / 2)
    r.absorb(window(-1.6, -.3, .8, 1.9, glow=True, curtain="peach"), (4.5, 0, -1), PI / 2)
    r.absorb(window(1.2, 2.4, .8, 1.9, glow=True, curtain="peach"), (4.5, 0, -1), PI / 2)
    inner.absorb(door(-2.75, -1.9, 1.98, "wood", "wood_light"), (1.0, 0, -1), PI / 2 + PI)
    fr = sub()

    frame(fr, 2.05, 2.95, 0, 2.02, "wood", .09, .18, sill=False)
    # Gorden pintu ke dapur, disibak ke satu sisi.
    fr.add(tube([(2.0, 1.95, .1), (3.0, 1.95, .1)], .015, 6), "wood_dark")
    for i in range(6):
        x = 2.09 + i * .055
        fr.add(tube([(x, 1.95, .1), (x + .01, 1.2, .11), (x * .6 + 2.12 * .4, .95, .11), (x, .25, .12)], [.036, .042, .026, .045], 7, 9),
               ["mustard", "#D08E4E"][i % 2], "cloth")
    mid.absorb(fr, (-1.75, 0, -1.1))
    # Tiang sudut menutup sambungan dinding.
    for x in (-4.5, 4.5):
        f.box(.22, H, .22, (x, 0, 2.5), "wood_light", r=.03, seg=2)
        bk.box(.22, H, .22, (x, 0, -4.5), "wood_light", r=.03, seg=2)
    ce = Build("ceiling")
    ce.box(9.1, .05, 7.1, (0, H - .02, -1), "white", r=.01)
    for x in np.arange(-4, 4.6, 1.0):
        ce.box(.05, .025, 7.0, (x, H - .045, -1), "wood_light", r=.008)
    lp = sub()
    lp.absorb(lamp((-1.9, H - .03, .7), .3))
    lp.absorb(lamp((-1.9, H - .03, -2.8), .3))
    ce.absorb(lp)
    ro = Build("roof")
    hip_roof(ro, -5.35, 5.35, -5.35, 3.35, 2.62, 2.35)
    # Plafon tepi, menutup celah antara dinding dan genteng.
    for w, d, x, z in ((10.5, .75, 0, 2.95), (10.5, .75, 0, -4.95), (.75, 7.2, -4.95, -1), (.75, 7.2, 4.95, -1)):
        ro.box(w, .04, d, (x, 2.62, z), "wood_light", r=.01)
    tr = Build("roof_terrace")
    slope(tr, (-5.1, 2.1, 5.75), (5.1, 2.1, 5.75), (5.1, 2.58, 2.56), (-5.1, 2.58, 2.56), "roof", tw=.5, th=.6)
    tr.add(beam((-5.1, 2.03, 5.75), (5.1, 2.03, 5.75), .15, .05, .015), "wood")
    for x in (-5.1, 5.1):
        tr.add(beam((x, 2.06, 5.75), (x, 2.54, 2.56), .06, .16, .015), "wood")
    for x in np.arange(-4.4, 4.5, 1.1):
        tr.add(beam((x, 2.0, 5.6), (x, 2.42, 2.6), .06, .07, .012), "wood")
    for i in range(7):
        q = i / 6
        tr.add(beam((-5.05, 2.05 + .42 * q, 5.55 - 2.75 * q), (5.05, 2.05 + .42 * q, 5.55 - 2.75 * q), .05, .035, .008), "wood_dark")
    tr.absorb(lamp((0, 2.3, 4.0), .06))
    return [fl, te, *ws, ce, ro, tr]


def terrace_stuff():
    b = Build("terrace_props")
    b.absorb(bench(1.7), (-3.05, 0, 3.05))
    b.box(.42, .06, .4, (-3.6, .345, 3.05), "teal", r=.028, seg=2, mat="cloth")
    b.absorb(bench(1.35, False), (3.1, 0, 3.02))
    # Meja kecil, teko dan gelas teh.
    b.put(lathe([(.03, 0), (.2, .0), (.2, .03), (.04, .05), (.035, .5), (.3, .52), (.32, .54), (.3, .56), (0, .56)], 20), "wood_light", (1.95, 0, 3.15))
    b.put(lathe([(.07, 0), (.1, .04), (.1, .11), (.06, .16), (.02, .17), (.02, .2), (0, .2)], 14), "cream", (1.92, .56, 3.12))
    b.add(tube([(2.0, .64, 3.12), (2.06, .66, 3.12), (2.09, .72, 3.12)], [.02, .012], 6, 5), "cream")
    for x, z in ((2.1, 3.28), (1.8, 3.3)):
        b.put(lathe([(.03, 0), (.04, .08), (.034, .08), (.03, .06), (0, .06)], 12), "#B8763E", (x, .56, z))
    for x, z, k, s, c in ((-4.1, 4.65, 1, 1.1, "roof"), (-3.4, 4.72, 0, 1, "cream"), (-2.7, 4.7, 2, .95, "teal"), (-1.95, 4.68, 1, .9, "roof"),
                          (1.95, 4.7, 2, 1.05, "cream"), (2.7, 4.7, 0, 1.05, "roof"), (3.45, 4.72, 1, 1, "mustard"), (4.15, 4.62, 0, 1.2, "roof"),
                          (1.05, 2.9, 2, 1.25, "roof")):
        b.absorb(pot(k, s, c), (x, 0, z), x * 3)
    # Pot gantung.
    for x in (-3.0, 3.0):
        b.put(lathe([(.05, 0), (.13, .05), (.15, .14), (.13, .14), (0, .12)], 14), "#C9A27A", (x, 1.5, 5.0))
        for i in range(3):
            a = i * 2.094
            b.add(tube([(x + .13 * math.cos(a), 1.63, 5.0 + .13 * math.sin(a)), (x, 2.1, 5.0)], .005, 4), "ink")
        for i in range(10):
            a = i * 2.4
            V, F = leaf(.4, .1, 1.5, 4, .025, oval=True, lift=.5)
            b.add(xf((V, F), (x, 1.63, 5.0), a), mix("leaf_dark", "leaf_light", (i % 4) / 3), "leaf")
    sandals(b, (-.95, 0, 3.05), "teal", .2)
    sandals(b, (-.55, 0, 3.02), "red", -.1)
    sandals(b, (-.2, 0, 3.12), "wood", .4)
    b.box(1.0, .025, .5, (-.7, .002, 2.98 - .1), "#A9714C", r=.012, mat="cloth")
    # Sapu lidi dan caping di tembok.
    b.add(tube([(1.42, .45, 2.72), (1.35, 1.35, 2.64)], .018, 6), "bamboo")
    b.put(lathe([(.11, 0), (.09, .2), (.035, .48), (0, .5)], 10), "straw", (1.45, .0, 2.76))
    b.put(lathe([(.25, 0), (.24, .015), (.02, .15), (0, .16)], 20), "straw", (.65, 1.55, 2.62), rx=PI / 2 - .05)
    return b


def cushion(w, h, d, r=.06):
    return rbox(w, h, d, r, 3)


def living():
    b = Build("furniture_living")
    # Sofa menghadap +X (ke TV) menempel dinding kiri.
    s = sub()
    s.box(1.75, .2, .78, (0, .09, 0), "#A5563F", r=.05, seg=2, mat="cloth")
    for x in (-.43, .43):
        s.put(cushion(.83, .15, .66), "#C0694D", (x, .22, .05), mat="cloth")
        s.put(cushion(.83, .46, .18, .07), "#B8614A", (x, .34, -.29), rx=-.14, mat="cloth")
    for x in (-.93, .93):
        s.box(.2, .5, .8, (x, .07, 0), "#A5563F", r=.08, seg=3, mat="cloth")
    s.box(1.9, .6, .16, (0, .07, -.4), "#A5563F", r=.06, seg=2, mat="cloth")
    for x in (-.85, .85):
        for z in (-.33, .33):
            s.put(lathe([(.025, 0), (.035, .1)], 8), "wood_dark", (x, 0, z))
    s.put(cushion(.36, .34, .13, .06), "mustard", (-.6, .4, -.1), rx=-.3, ry=.2, mat="cloth")
    s.put(cushion(.36, .34, .13, .06), "mint", (.62, .4, -.1), rx=-.3, ry=-.25, mat="cloth")
    b.absorb(s, (-3.95, 0, .72), PI / 2)
    # Tikar pandan, meja rendah, toples kerupuk.
    b.box(2.1, .015, 1.9, (-2.35, .006, .72), "#D6B67A", r=.006, mat="cloth")
    for i in range(7):
        b.box(.045, .006, 1.86, (-3.25 + i * .3, .019, .72), ["#B5623F", "#6E8052"][i % 2], r=.002, mat="cloth")
    for z in (-.17, 1.61):
        b.box(2.1, .008, .06, (-2.35, .019, z), "#B5623F", r=.003, mat="cloth")
    b.box(.55, .05, .95, (-2.75, .31, .72), "wood_light", r=.022, seg=2)
    for x in (-2.95, -2.55):
        for z in (.35, 1.09):
            b.box(.055, .31, .055, (x, .015, z), "wood", r=.012)
    b.put(lathe([(.09, 0), (.11, .02), (.11, .17), (.09, .2), (.1, .21), (.1, .24), (.03, .27), (0, .28)], 16), "#E6C98E", (-2.8, .36, .98))
    b.put(lathe([(.035, 0), (.042, .09), (.036, .09), (0, .07)], 12), "cream", (-2.7, .36, .55))
    b.put(lathe([(.11, 0), (.14, .012), (.13, .02), (0, .012)], 16), "blue", (-2.82, .36, .68))
    for i in range(4):
        b.put(blob(.07, .045, .05, 2), "#C98A4B", (-2.84 + .04 * (i % 2), .39 + .02 * (i // 2), .65 + .04 * i))
    # Lemari TV di dinding kamar, TV tabung menghadap -X.
    t = sub()
    t.box(1.5, .46, .42, (0, .06, 0), "wood", r=.025, seg=2)
    for x in (-.49, 0, .49):
        t.box(.44, .36, .03, (x, .11, .2), "wood_light", r=.012)
        t.put(blob(.035, .035, .035, 2), "metal", (x + .15, .3, .225), mat="metal")
    for x in (-.65, .65):
        t.box(.07, .08, .3, (x, 0, 0), "wood_dark", r=.015)
    t.box(.72, .56, .34, (-.18, .53, 0), "#5B5350", r=.05, seg=3)
    t.box(.54, .43, .05, (-.22, .6, .16), "white", r=.045, seg=3, mat="glass_tv")
    for y in (.95, .87):
        t.put(blob(.035, .035, .03, 2), "metal", (.13, y, .17), mat="metal")
    t.box(.05, .16, .01, (.13, .63, .168), "charcoal", r=.004)
    for s_ in (-1, 1):
        t.add(tube([(-.18, 1.08, 0), (-.18 + s_ * .2, 1.42, -.03)], .007, 5), "metal", "metal")
    t.put(lathe([(.05, 0), (.075, .08), (.04, .2), (.05, .24), (.04, .24), (0, .2)], 14), "teal", (.52, .52, 0))
    for i in range(6):
        a = i * 1.05
        t.add(tube([(.52, .73, 0), (.52 + .05 * math.cos(a), .9, .05 * math.sin(a)), (.52 + .11 * math.cos(a), 1.0, .11 * math.sin(a))], .006, 4, 5), "leaf", "leaf")
        t.put(blob(.075, .06, .075, 2), ["pink", "mustard", "cream"][i % 3], (.52 + .11 * math.cos(a), 1.01, .11 * math.sin(a)), mat="leaf")
    b.absorb(t, (.68, 0, -.2), -PI / 2)
    # Bufet rendah di bawah foto keluarga: latar panggilan video Ibu.
    k = sub()
    k.box(1.55, .5, .34, (0, .06, 0), "wood_light", r=.025, seg=2)
    k.box(1.62, .04, .39, (0, .56, 0), "wood", r=.018, seg=2)
    for x in (-.5, 0, .5):
        k.box(.46, .4, .025, (x, .11, .165), mix("wood_light", "cream", .25), r=.012)
        k.put(blob(.035, .035, .035, 2), "metal", (x + .16, .33, .19), mat="metal")
    for x in (-.7, .7):
        k.box(.07, .08, .24, (x, 0, 0), "wood_dark", r=.015)
    k.box(1.2, .008, .24, (0, .6, .02), "white", r=.003, mat="cloth")
    k.absorb(pot(1, .62, "blue"), (-.55, .605, 0))
    # Jam meja, piala kecil Jaya.
    k.put(lathe([(.07, 0), (.075, .02), (.02, .04), (.018, .09), (.055, .14), (.065, .22), (.055, .22), (0, .16)], 14), "mustard", (.6, .605, 0), mat="metal")
    k.box(.2, .2, .07, (.27, .605, 0), "wood", r=.03, seg=2)
    k.put(lathe([(.075, 0), (.075, .012), (0, .014)], 18), "white", (.27, .71, .035), rx=PI / 2)
    b.absorb(k, (-2.35, 0, -.83))
    # Foto keluarga dan jam dinding pada dinding tengah.
    p = Build("wall_mid_photos")
    photo(p, (-2.35, 1.66, -1.0), .8, .56, [("#9DB38C", "cream", .92), ("cream", None, 1.0), ("moss", None, .95), ("mustard", None, .72)])
    photo(p, (-3.2, 1.55, -1.0), .36, .46, [("moss", None, 1.0)])
    photo(p, (-3.2, 1.08, -1.0), .32, .26, [("mustard", None, .8), ("moss", None, .95)])
    photo(p, (-1.52, 1.5, -1.0), .34, .42, [("#9DB38C", "cream", 1.0)])
    p.put(lathe([(.17, 0), (.18, .02), (.17, .04), (.15, .045), (.15, .03), (0, .03)], 24), "wood", (-1.52, 2.12, -1.03), rx=PI / 2)
    p.put(lathe([(.145, 0), (0, .004)], 24), "white", (-1.52, 2.12, -.996), rx=PI / 2)
    p.box(.012, .1, .008, (-1.52, 2.12, -.985), "ink", r=.002)
    p.box(.012, .075, .008, (-1.52, 2.12, -.985), "ink", r=.002, rz=-1.1)
    # Rak sajadah di dekat jendela depan.
    r = sub()
    for x in (-.4, .4):
        r.add(beam((x, 0, -.13), (x, .92, 0), .045), "wood")
        r.add(beam((x, 0, .13), (x, .92, 0), .045), "wood")
    for y, z, c, c2 in ((.9, 0, "teal", "mustard"), (.55, .055, "plum", "cream")):
        for sg in ((1,) if y > .8 else (1, -1)):
            r.add(beam((-.42, y, z * sg), (.42, y, z * sg), .035), "wood_light")
        for sg in (1, -1):
            r.box(.58, .36, .022, (0, y - .34, (z + .028) * sg if y > .8 else .1 * sg), c, r=.01, mat="cloth", rx=-.1 * sg)
            r.box(.42, .02, .026, (0, y - .28, (z + .03) * sg if y > .8 else .1 * sg), c2, r=.006, mat="cloth", rx=-.1 * sg)
        r.add(tube([(-.29, y + .012, 0), (.29, y + .012, 0)], .034, 8), c, "cloth")
    b.absorb(r, (.42, 0, 2.08), PI)
    # Kipas berdiri di pojok sofa.
    f = sub()
    f.put(lathe([(.17, 0), (.18, .02), (.14, .045), (.03, .06), (.02, .1), (.018, .95), (0, .95)], 18), "mint")
    f.put(lathe([(.06, -.08), (.075, -.02), (.06, .06), (0, .07)], 14), "mint", (0, 1.05, -.03), rx=PI / 2)
    for i in range(3):
        a = i * 2.094
        f.put(blob(.13, .19, .02), "blue", (.085 * math.sin(a), 1.05 + .085 * math.cos(a), .06), rz=-a)
    for rr, z in ((.21, .06), (.21, .1), (.12, .115), (.21, .02)):
        a = np.linspace(0, 2 * PI, 25)
        f.add(tube(np.stack([rr * np.cos(a), 1.05 + rr * np.sin(a), np.full(25, z)], 1), .007, 5), "metal", "metal")
    for i in range(10):
        a = i * PI / 5
        f.add(tube([(.03 * math.cos(a), 1.05 + .03 * math.sin(a), .118), (.2 * math.cos(a), 1.05 + .2 * math.sin(a), .1)], .004, 4), "metal", "metal")
    b.absorb(f, (-4.05, 0, -.62), 1.0)
    # Kalender di dinding kamar.
    c = sub()
    c.box(.4, .56, .012, (0, 0, 0), "white", r=.004)
    c.box(.4, .24, .016, (0, .3, 0), "teal", r=.004)
    c.put(blob(.16, .09, .012), "leaf_light", (0, .38, .01))
    for i in range(4):
        for j in range(6):
            c.box(.035, .028, .006, (-.14 + j * .056, .22 - i * .055, .006), "red" if j == 0 else "charcoal", r=.002)
    b.absorb(c, (.92, 1.5, -.75), -PI / 2)
    return b, p


def photo(b, at, w, h, people):
    """Foto berbingkai dengan siluet gembul keluarga: warna bajunya sama dengan tokohnya."""
    x, y, z = at
    b.box(w + .09, h + .09, .035, (x, y - .045, z), "wood", r=.016, seg=2)
    b.box(w, h, .02, (x, y, z + .014), "#C9D8CE", r=.004)
    b.box(w, h * .22, .022, (x, y, z + .0145), "#A9BF8C", r=.004)
    n = len(people)
    for i, (body, veil, s) in enumerate(people):
        px = x + (i - (n - 1) / 2) * w / (n + .35)
        k = h * .34 * s
        b.put(blob(k * 1.0, k * 1.6, .024, 3), body, (px, y + k * .82, z + .027))
        hy = y + k * 1.82
        if veil:
            b.put(blob(k * .98, k * 1.12, .026, 3), veil, (px, hy - k * .04, z + .03))
        else:
            b.put(blob(k * .8, k * .78, .024, 3), "ink", (px, hy + k * .09, z + .029))
        b.put(blob(k * .66, k * .66, .026, 3), "skin_2", (px, hy - k * .04, z + .036))


def kitchen():
    b = Build("furniture_kitchen")
    # Tungku kayu bata berlapis tanah: dua lubang api di depan, dua lubang panci di atas.
    s = sub()
    s.box(1.9, .18, .82, (0, 0, 0), "brick", r=.04, seg=2, grad=.2)
    for x, w in ((-.86, .18), (0, .3), (.86, .18)):
        s.box(w, .36, .8, (x, .16, 0), "#A9745A", r=.04, seg=2)
    s.box(1.9, .36, .2, (0, .16, -.3), "#7C5846", r=.03)
    s.box(1.94, .14, .84, (0, .5, 0), "#B98567", r=.05, seg=3)
    for x in (-.45, .45):
        s.put(lathe([(.2, 0), (.24, 0), (.24, .05), (.2, .05), (.19, .01), (0, .01)], 20), "#6B4B3D", (x, .625, 0))
        for i in range(4):
            s.add(tube([(x - .1 + i * .06, .2 + .03 * (i % 2), .52), (x - .06 + i * .035, .23, -.1)], .03, 7), ["trunk", "wood", "wood_dark"][i % 3])
        for i in range(5):
            s.put(blob(.09, .14 + .05 * (i % 2), .08), "white", (x - .13 + i * .065, .27, .08 - .04 * (i % 2)), mat="glow_fire")
    # Panci dan dandang.
    s.put(lathe([(.17, 0), (.23, .05), (.24, .22), (.26, .23), (.24, .25), (.15, .3), (.03, .33), (.03, .37), (0, .38)], 22), "metal", (-.45, .66, 0), mat="metal")
    s.put(lathe([(.1, 0), (.2, .06), (.29, .15), (.31, .16), (.29, .165), (.18, .08), (0, .04)], 22), "charcoal", (.45, .65, 0), mat="metal")
    for i in range(7):
        s.put(blob(.1, .05, .08, 2), ["leaf", "red", "mustard"][i % 3], (.45 + .1 * math.cos(i * 2.4), .76, .1 * math.sin(i * 2.4)))
    s.add(tube([(.55, .78, .05), (.85, 1.02, .28)], .013, 6), "wood_light")
    b.absorb(s, (-2.85, 0, -3.95))
    # Kayu bakar tersusun di samping tungku.
    for i in range(12):
        r = i // 4
        b.add(tube([(-1.62 + .13 * (i % 4) + .06 * (r % 2), .07 + r * .115, -4.3), (-1.62 + .13 * (i % 4) + .06 * (r % 2), .07 + r * .115, -3.65)], .062, 8),
              mix("trunk", "wood_light", (i * 7 % 5) / 5))
    # Gentong air dan gayung batok.
    b.put(lathe([(.18, 0), (.3, .12), (.35, .32), (.3, .52), (.22, .6), (.25, .64), (.21, .65), (.19, .58), (0, .55)], 24), "#A9674A", (-4.0, 0, -2.0), grad=.15)
    b.put(lathe([(.21, .555), (0, .56)], 20), "blue", (-4.0, 0, -2.0))
    # Rak piring di dinding kiri.
    k = sub()
    for y in (1.02, 1.42):
        k.box(1.2, .035, .26, (0, y, 0), "wood_light", r=.012)
        for i in range(4 if y < 1.1 else 5):
            if y < 1.1:
                k.put(lathe([(.05, 0), (.13, .02), (.135, .03), (.05, .015), (0, .012)], 16), ["cream", "blue", "mint"][i % 3], (-.4 + i * .27, y + .165, -.04), rx=PI / 2 - .2)
            else:
                k.put(lathe([(.035, 0), (.07, .05), (.075, .08), (.066, .08), (0, .02)], 14), ["cream", "teal", "mustard"][i % 3], (-.44 + i * .21, y + .035, 0))
    for x in (-.56, .56):
        k.box(.035, .72, .26, (x, .92, 0), "wood", r=.01)
    b.absorb(k, (-4.28, 0, -3.35 + .1), PI / 2)
    # Meja pendek dengan talenan, sayur, bakul nasi; dingklik.
    b.box(1.1, .05, .62, (.28, .51, -2.6), "wood_light", r=.02, seg=2)
    for x in (-.18, .74):
        for z in (-2.85, -2.35):
            b.box(.06, .51, .06, (x, 0, z), "wood", r=.014)
    b.box(.34, .025, .22, (.05, .56, -2.5), "wood", r=.01)
    for i in range(3):
        b.put(blob(.06, .06, .19), "orange", (-.02 + i * .06, .61, -2.5), ry=.3)
    b.put(lathe([(.12, 0), (.17, .1), (.18, .15), (.165, .15), (.12, .06), (0, .05)], 18), "straw", (.52, .56, -2.62))
    b.put(blob(.3, .16, .3), "white", (.52, .68, -2.62))
    for x, z in ((-.62, -2.55), (-2.4, -2.55)):
        b.box(.36, .05, .24, (x, .2, z), "wood_light", r=.02, seg=2)
        for q in (-.12, .12):
            b.box(.045, .2, .2, (x + q, 0, z), "wood", r=.012)
    # Wajan, irus, bawang tergantung di dinding belakang.
    b.add(tube([(-1.75, 1.75, -4.36), (-.85, 1.75, -4.36)], .016, 6), "wood_dark")
    b.put(lathe([(.02, 0), (.13, .02), (.19, .07), (.18, .075), (0, .02)], 18), "charcoal", (-1.55, 1.5, -4.32), rx=PI / 2, mat="metal")
    b.add(tube([(-1.2, 1.73, -4.34), (-1.2, 1.4, -4.34)], .011, 6), "wood_light")
    b.put(blob(.09, .09, .03), "metal", (-1.2, 1.36, -4.34), mat="metal")
    for i in range(8):
        b.put(blob(.075, .07, .075, 2), "#B56B7A", (-.95 + .035 * (-1) ** i, 1.68 - i * .045, -4.33))
    return b


def marks():
    for a in (("bench_l", -3.4, .34, 3.12, 0), ("bench_r", -2.75, .34, 3.12, 0), ("bench_wood", 3.1, .34, 3.1, 0),
              ("terrace_center", 0, 0, 4.0, 0), ("terrace_step", 0, 0, 5.05, 0), ("door", -.7, 0, 2.9, 0), ("door_inside", -.7, 0, 1.9, PI),
              ("ibu_vc_living", -2.35, 0, -.3, 0), ("ibu_vc_terrace", 1.0, 0, 4.55, PI), ("bapak_vc_terrace", 1.7, 0, 4.45, PI),
              ("sofa_l", -3.9, .36, 1.12, PI / 2), ("sofa_r", -3.9, .36, .3, PI / 2), ("mat_sit", -1.9, .02, .75, -PI / 2),
              ("tv_look", -1.4, 0, -.1, PI / 2), ("prayer", -.6, 0, .6, PI), ("kitchen_stove", -2.85, 0, -3.1, PI), ("kitchen_stool", -2.4, .25, -2.55, PI),
              ("kitchen_table", -.62, .25, -2.55, PI / 2), ("back_door", 0, 0, -3.9, PI)):
        mark(a[0], *a[1:])


clay.reset()
parts = shell() + [terrace_stuff(), *living(), kitchen()]
for p in parts:
    print(p.name, p.tris())
print("TOTAL", sum(p.tris() for p in parts))
marks()
save("house_jaya", *parts)
