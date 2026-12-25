"""Kos Bu Endang: warung di bawah, dua lantai kamar, rooftop buat jemuran dan curhat.

Tapak x -6..6, y -5..5 (muka -Y). Di glTF pasang di z = -6.6 supaya mukanya pas
di garis gang z = -1.6. Lantai: 0 / 3.0 / 5.8 / 8.6.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jakarta_kit import *  # noqa: F403
import bmesh  # noqa: E402

F1, F2, F3 = 3.0, 5.8, 8.6
SX = 3.6  # sisi kiri ruang tangga


def shell(k):
    m, g = "wall_mint", "wall_cream"
    # Badan belakang yang padat: isinya tidak pernah kelihatan dari gang.
    k.span(m, -6, SX, -3.3, 5, F1, F3 - .1, .03)
    k.span(m, SX - .02, 6, -.7, 5, 0, F3 - .1, .03)
    k.span(g, -6, -.6, -1.08, 5, 0, F1, .03)
    k.span(g, -.62, SX, -3.1, 5, 0, F1, .03)
    # Dinding kanan ruang tangga, berlubang angin supaya tangganya tidak gelap.
    with k.at(6, -5, 0, rz=math.pi / 2):
        k.wall(m, 0, 4.4, 0, F3 - .1, 0, .15, [(2.0, 3.6, .9, 2.3), (2.0, 3.6, 3.9, 5.1), (2.0, 3.6, 6.7, 7.9), (.02, 1.2, F1 + .02, 5.6), (.02, 1.2, F2 + .02, F3 - .12)])
        for z in (.9, 3.9, 6.7):
            roster(k, 2.8, z, 1.6, 1.2 if z > 1 else 1.4, .07, "wall_terracotta")
    # Pelat lantai menjorok sedikit ke gang.
    for z in (F1, F2):
        k.span("concrete_light", -6.06, 6.06, -5.18, -3.2, z - .18, z, .03, 2)
    k.span("concrete_light", -6.06, 6.06, -5.18, -3.75, F3 - .18, F3, .03, 2)
    k.span("roof_flat", -6.02, SX, -3.76, 5.02, F3 - .18, F3, .02)
    k.span("roof_flat", SX - .01, 6.02, -.75, 5.02, F3 - .18, F3, .02)
    # Tiang muka.
    for x, z0, z1 in ((-.62, 0, F1), (3.5, 0, F1), (5.88, 0, F3), (3.5, F1, F3), (-5.88, F2, F3), (-2.75, F2, F3)):
        k.box("trim_cream", (.24, .24, z1 - z0 - .17), (x, -4.88, z0), .035, seg=2)


def warung(k):
    """Muka warung terbuka penuh. Isinya sets/warung_interior (5,2 x 3,7 m), yang
    dipasang lewat layout.json persis di mark_warung_floor; di sini cuma cangkangnya."""
    g = "wall_cream"
    k.wall(g, -6, -.6, 0, F1 - .17, -5, .16, [(-5.72, -.88, 0, 2.5)], .025)
    k.span(g, -6, -5.92, -4.85, -1.0, 0, F1 - .17, .01)
    k.span(g, -.68, -.6, -4.85, -1.0, 0, F1 - .17, .01)
    for a, b in ((-5.98, -5.74), (-.86, -.62)):
        k.span("tile_motif", a, b, -5.03, -4.99, .1, .80, .006)
        k.span("trim_red", a - .01, b + .01, -5.045, -4.99, .80, .85, .01)
        k.span("concrete", a - .02, b + .02, -5.035, -4.98, 0, .1, .01)
    # Pintu gulung sudah digulung ke atas, relnya di kiri kanan.
    for i in range(2):
        k.box("metal_teal", (4.84, .045, .105), (-3.3, -4.9, 2.34 + i * .105), .02)
    k.box("metal_grey", (4.8, .06, .05), (-3.3, -4.9, 2.30), .015)
    k.box("metal_teal", (5.0, .2, .26), (-3.3, -5.06, 2.44), .07, seg=2)
    for x in (-5.7, -.9):
        k.box("metal_grey", (.06, .09, 2.5), (x, -4.98, 0), .012)
    sachets(k)
    k.mark("warung_floor", (-3.3, -3.0, .02))
    k.mark("warung_front", (-3.3, -5.7, 0), math.pi)
    # Tenda bergaris, bibirnya bergelombang.
    a, b = (-5.12, 2.66), (-6.12, 2.3)
    n = 12
    w = 5.5 / n
    for i in range(n):
        xa = -6.0 + i * w
        c = "cloth_orange" if i % 2 == 0 else "cloth_cream"
        k.extrude(c, [(a[0], a[1]), (b[0], b[1]), (b[0], b[1] - .035), (a[0], a[1] - .035)], xa, xa + w, .006)
        with k.at(xa + w / 2, b[0] - .005, b[1] + .01):
            pts = [(-w / 2, 0)] + [(-w / 2 * math.cos(q * math.pi / 12), -.09 - .1 * math.sin(q * math.pi / 12)) for q in range(13)] + [(w / 2, 0)]
            V = [(p[0], y, p[1]) for y in (-.012, .012) for p in pts]
            m = len(pts)
            F = [list(range(m)), [m + i for i in range(m)][::-1]] + [[i, m + i, m + (i + 1) % m, (i + 1) % m] for i in range(m)]
            k.add(c, V, [f[::-1] for f in F])
    for x in (-5.9, -.62):
        k.bar("metal_dark", (x, -5.05, 2.1), (x, -6.05, 2.3), .014)
        k.bar("metal_dark", (x, -5.05, 2.62), (x, -6.08, 2.28), .014)
    k.bar("metal_dark", (-5.95, -6.08, 2.275), (-.55, -6.08, 2.275), .014)
    sign(k, "sign_warung", 3.75, .72, -3.3, -5.27, 2.74, tilt=.08, frame="trim_brown")


def bulb(k, x, y, z):
    k.tube("ink", [(x, y, F1 - .18), (x, y, z + .08)], .008, 5)
    k.cyl("trim_brown", .025, .06, (x, y, z + .03), 8)
    k.ball("glow_warm", (.1, .1, .12), (x, y, z), 10)


def sachets(k):
    """Rencengan kopi dan sampo menggantung dari kusen, wajah semua warung."""
    cols = ["trim_red", "trim_mustard", "cloth_teal", "trim_orange", "cloth_blue", "trim_moss", "cloth_plum"]
    for i in range(10):
        x = -5.5 + (i if i < 5 else i + 10.6) * .235
        n = 5 + (i * 5) % 3
        c = cols[(i * 3) % 7]
        for j in range(n):
            y = -5.16 + .008 * math.sin(i + j)
            k.box(c, (.115, .018, .085), (x + .004 * math.sin(j * 2 + i), y, 2.2 - j * .094), .008, rot=(.12 * math.sin(i * 1.7 + j), 0, .03 * math.sin(j + i)))
            k.box("cloth_cream", (.07, .034, .03), (x, y, 2.225 - j * .094), .005)


def ground_right(k):
    """Teras depan rumah Bu Endang, lalu mulut tangga kos."""
    k.span("tile_check", -.62, SX, -5.02, -3.05, -.02, .1, .02)
    k.span("concrete_light", SX, 6, -5.02, -.65, -.02, .06, .02)
    k.wall("wall_cream", -.6, 3.58, .08, F1 - .17, -3.3, .24, [(-.2, .65, .08, 2.05), (1.25, 2.95, .85, 2.1)])
    door(k, .225, -3.3, .1, .85, 1.95, "wood", "trim_cream", vent=False)
    vent_blocks(k, .225, 2.2, .85, .22, -3.3)
    window(k, 2.1, .85, 1.7, 1.25, -3.3, "casement", "wood", grill="metal_white")
    vent_blocks(k, 2.1, 2.24, 1.7, .2, -3.3)
    k.span("tile_white", -.6, 3.55, -3.345, -3.29, .1, .72, .008)
    k.span("trim_red", -.6, 3.55, -3.36, -3.29, .70, .76, .01)
    # Bangku semen berkeramik di bawah jendela.
    k.span("wall_cream", 1.25, 3.3, -3.75, -3.3, .1, .37, .03, 2)
    k.span("tile_floor", 1.2, 3.35, -3.8, -3.3, .37, .42, .015)
    k.mark("teras_sit", (2.0, -3.55, .42))
    lamp(k, -.42, -3.32, 2.35)
    meter_box(k, 3.3, -3.3, 1.35)
    meter_box(k, 3.02, -3.3, 1.35)
    # Pagar lipat besi mulut tangga, satu daun kebuka.
    for s in range(7):
        x = 3.66 + s * .055
        k.bar("metal_teal", (x, -4.9, .08), (x, -4.9, 2.35), .012)
    for zz in (.15, 1.2, 2.3):
        k.bar("metal_teal", (3.64, -4.9, zz), (4.05, -4.9, zz), .016)
    k.span("metal_teal", 3.62, 5.8, -4.95, -4.85, 2.36, 2.44, .012)
    n = 14
    for i in range(n):
        x = 3.7 + i * (5.75 - 3.7) / (n - 1)
        k.bar("metal_teal", (x, -4.9, 2.42), (x, -4.9, 2.78), .01)
    sign(k, "sign_kos_small", .5, .75, 5.42, -5.03, 1.2, frame="trim_teal")
    k.mark("kos_entrance", (4.75, -5.2, 0), math.pi)


def stairs(k):
    """Tangga U tiap lantai: naik ke belakang di kanan, balik ke depan di kiri."""
    y0, run = -3.72, .27
    for z, H in ((0, 3.0), (F1, 2.8), (F2, 2.8)):
        n = 8
        h = H / (2 * n)
        base = max(z, .04)
        for side in (0, 1):
            x0, x1 = (4.72, 5.82) if side == 0 else (3.64, 4.66)
            zz = z + side * n * h
            poly = []
            for i in range(n):
                yy = y0 + i * run if side == 0 else y0 + (n - i) * run
                s = run if side == 0 else -run
                poly += [(yy, zz + i * h), (yy, zz + (i + 1) * h)]
            end = y0 + n * run if side == 0 else y0
            poly += [(end, zz + n * h), (end, zz + n * h - .2)]
            start = y0 if side == 0 else y0 + n * run
            if z > 0 or side:
                poly += [(start + (run if side == 0 else -run) * .9, zz - .02)]
            else:
                poly = [(y0, base)] + poly[1:] + [(y0 + .8, base)]
            k.extrude("concrete_light", poly, x0, x1, .012)
            for i in range(n):  # list antiselip
                yy = y0 + i * run if side == 0 else y0 + (n - i) * run
                k.box("trim_red", (x1 - x0 - .1, .05, .012), ((x0 + x1) / 2, yy + (.03 if side == 0 else -.03), zz + (i + 1) * h - .004), .004)
        yl = y0 + n * run
        k.span("concrete_light", 3.62, 5.84, yl - .02, -.68, z + n * h - .18, z + n * h, .015)
        # Pegangan tangga di tengah.
        k.tube("metal_teal", [(4.7, y0, z + .8), (4.7, yl, z + n * h + .8), (4.68, y0, z + H + .8)], .025, 6)
        for i in range(0, n + 1, 2):
            yy = y0 + i * run
            k.bar("metal_teal", (4.7, yy, z + i * h), (4.7, yy, z + i * h + .8), .012)
            k.bar("metal_teal", (4.67, yy, z + H - i * h), (4.67, yy, z + H - i * h + .8), .012)


def jaya_room(k):
    """Kamar Jaya: jendela lebar menghadap gang, dalamnya sungguhan berongga."""
    z0, z1 = F1, F2 - .17
    c = "wall_peach"
    # Lubang lebih besar dari kebiasaan supaya orang di jendela terbaca di layar tegak.
    k.wall(c, -6, -2.7, z0, z1, -5.1, .17, [(-5.25, -3.55, z0 + .82, z0 + 2.1)], .025)
    k.span(c, -2.87, -2.7, -4.95, -3.25, z0, z1)
    k.span(c, -6, -5.85, -4.95, -3.25, z0, z1)
    k.quad("wall_cream", [(-5.86, -3.31, z0), (-2.86, -3.31, z0), (-2.86, -3.31, z1), (-5.86, -3.31, z1)])
    x, z, w, h = -4.4, z0 + .82, 1.7, 1.28
    frame(k, "trim_cream", x, z, w, h, -5.1, .09, .1)
    # Dua daun jendela kayu kebuka keluar.
    for s in (-1, 1):
        with k.at(x + s * w / 2, -5.13, z, rz=-s * .75):
            sw = .82
            cx = s * sw / 2
            for e in (-1, 1):
                k.box("wood", (.07, .045, h), (cx + e * (sw / 2 - .035), 0, 0), .012)
            for zz in (0, h * .45, h - .07):
                k.box("wood", (sw, .045, .07), (cx, 0, zz), .012)
            k.box("glass_clear", (sw - .1, .012, h - .1), (cx, 0, .05), .003)
    # Gorden kesibak ke pinggir plus rel.
    k.bar("wood_dark", (x - .95, -4.86, z + h + .06), (x + .95, -4.86, z + h + .06), .016)
    for s in (-1, 1):
        for i in range(4):
            k.box("cloth_teal", (.09, .06, h + .12), (x + s * (.86 - i * .075), -4.86, z - .1), .03, rot=(0, s * -.02 * i, 0))
    # Dinding dalam yang kelihatan: poster, rak kecil, lampu.
    k.box("cloth_orange", (.42, .02, .56), (-4.85, -3.33, z0 + 1.2), .006)
    k.box("cloth_cream", (.26, .025, .2), (-4.85, -3.335, z0 + 1.42), .006)
    k.box("wood", (.8, .2, .04), (-3.75, -3.42, z0 + 1.35), .01)
    for i, c2 in enumerate(("trim_red", "cloth_blue", "trim_mustard", "trim_moss", "cloth_cream")):
        k.box(c2, (.06, .14, .2 + .03 * (i % 3)), (-4.03 + i * .072, -3.42, z0 + 1.39), .008)
    k.lathe("leaf_a", [(0, 0), (.06, 0), (.08, .1), (0, .1)], (-3.5, -3.42, z0 + 1.39), 10)
    k.tube("ink", [(-4.4, -4.1, z1), (-4.4, -4.1, z1 - .3)], .008, 5)
    k.lathe("cloth_cream", [(.17, -.12), (.13, 0), (.03, .05), (0, .05)], (-4.4, -4.1, z1 - .35), 14)
    k.ball("glow_warm", (.12, .12, .12), (-4.4, -4.1, z1 - .42), 10)
    # Atap kecil di atas jendela.
    tile_slope(k, "roof_tile", -5.5, -3.3, (-5.08, z1 - .06), (-5.55, z1 - .3), row=.17)
    k.extrude("wood_dark", [(-5.08, z1 - .12), (-5.52, z1 - .34), (-5.52, z1 - .30), (-5.08, z1 - .06)], -5.5, -3.3, .005)
    # Rak pot di bawah jendela.
    k.box("metal_teal", (1.7, .3, .03), (x, -5.27, z0 + 0.54), .01)
    for i in range(12):
        k.bar("metal_teal", (x - .83 + i * .151, -5.41, z0 + 0.54), (x - .83 + i * .151, -5.41, z0 + 0.74), .008)
    k.bar("metal_teal", (x - .85, -5.41, z0 + 0.74), (x + .85, -5.41, z0 + 0.74), .012)
    for i, (s, col) in enumerate(((.95, "leaf_a"), (1.1, "leaf_b"), (.9, "leaf_a"), (1.0, "leaf_b"))):
        px = x - .6 + i * .4
        k.lathe("trim_orange" if i % 2 else "wall_terracotta", [(0, 0), (.07, 0), (.095, .13), (.105, .13), (.105, .16), (0, .15)], (px, -5.27, z0 + 0.57), 10)
        for q in range(5):
            a = q * 1.26 + i
            k.ball(col, (.13 * s, .13 * s, .15 * s), (px + .07 * math.cos(a), -5.27 + .06 * math.sin(a), z0 + 0.79 + .03 * (q % 2)), 7)
        if i % 2 == 0:
            for q in range(3):
                k.ball("trim_red" if i else "trim_mustard", (.05, .05, .05), (px + .08 * math.cos(q * 2.1), -5.34, z0 + 0.84 + .03 * q), 6)
    k.mark("jaya_window", (-4.4, -4.62, z0))
    k.mark("jaya_window_view", (-4.4, -4.9, z0 + 1.35))


def corridors(k):
    """Selasar lantai dua dan tiga: pintu warna-warni, nako, pagar besi."""
    m = "wall_mint"
    doors2 = [(-1.95, "trim_teal"), (.95, "trim_orange")]
    doors3 = [(-5.35, "trim_red"), (-2.25, "trim_teal"), (.85, "trim_mustard")]
    for z, doors, x0 in ((F1, doors2, -2.7), (F2, doors3, -5.98)):
        holes = []
        for dx, _ in doors:
            holes += [(dx - .42, dx + .42, z, z + 1.95), (dx + .75, dx + 1.95, z + .8, z + 1.95)]
        k.wall(m, x0, SX - .02, z, z + 2.62, -3.55, .26, holes)
        k.span("wall_sage", x0, SX - .02, -3.575, -3.54, z, z + .12, .008)
        for i, (dx, c) in enumerate(doors):
            door(k, dx, -3.55, z, .84, 1.95, c, "trim_cream", "panel" if i % 2 else "plank")
            vent_blocks(k, dx, z + 2.07, .84, .2, -3.55)
            window(k, dx + 1.35, z + .8, 1.2, 1.15, -3.55, "nako", "trim_cream", "glow_curtain" if i % 2 else "glow_curtain_b")
            vent_blocks(k, dx + 1.35, z + 2.07, 1.2, .2, -3.55)
            k.box("cloth_red" if i % 2 else "cloth_blue", (.6, .36, .02), (dx, -3.85, z), .008)
            k.mark(f"door_{2 if z == F1 else 3}{'abc'[i]}", (dx, -4.1, z), 0)
            # Rak sepatu dan ember, tanda ada yang tinggal.
            if i != 1:
                rx = dx + 1.35
                for q in (0, .22):
                    k.box("wood_light", (.7, .22, .025), (rx, -3.7, z + .06 + q), .008)
                for e in (-1, 1):
                    k.box("wood_light", (.025, .22, .42), (rx + e * .34, -3.7, z), .008)
                for q in range(6):
                    k.box(["trim_red", "ink", "cloth_blue", "trim_moss", "plastic_white", "trim_orange"][(q + i) % 6], (.075, .18, .07), (rx - .27 + (q % 3) * .19 + .04 * (q // 3), -3.7, z + .085 + .22 * (q // 3)), .03)
        lx = (doors[0][0] + .55, doors[-1][0] + .55)
        for x in lx:
            k.box("glow_warm", (.1, .08, .16), (x, -3.6, z + 1.95), .03, seg=2)
    railing(k, -2.65, 3.4, -5.0, F1, .92, "metal_teal", "hoop", "wood")
    railing(k, 3.6, 5.78, -5.0, F1, .92, "metal_teal", "hoop", "wood")
    railing(k, -5.8, -2.85, -5.0, F2, .92, "metal_teal", "bars", "wood")
    railing(k, -2.65, 3.4, -5.0, F2, .92, "metal_teal", "bars", "wood")
    railing(k, 3.6, 5.78, -5.0, F2, .92, "metal_teal", "bars", "wood")
    side_railing(k, -4.85, -3.65, -5.94, F2, mat="metal_teal", top="wood")
    sign(k, "sign_kos", 2.0, .84, .5, -5.09, F1 + .04, tilt=.05, frame="trim_teal")
    # Tali jemuran selasar atas plus beberapa baju.
    k.tube("ink", [(-2.6, -4.75, F2 + 2.1), (.4, -4.75, F2 + 2.0), (3.4, -4.75, F2 + 2.1)], .006, 4, True)
    laundry(k, -2.2, -4.75, F2 + 2.05, [("shirt", "cloth_red"), ("towel", "cloth_cream"), ("shirt", "cloth_blue"), ("pants", "trim_blue"), ("shirt", "cloth_orange"), ("towel", "cloth_teal")], .62)
    ac_unit(k, 2.75, -3.55, F2 + 1.98)
    ac_unit(k, -.05, -3.55, F1 + 1.98)
    k.mark("balcony_2", (1.4, -4.55, F1))
    k.mark("balcony_3", (-1.2, -4.55, F2))


TEE = [(.07, -.012), (.16, 0), (.215, -.03), (.35, -.165), (.265, -.265), (.19, -.19), (.20, -.53)]


def tee(k, c, t=.05):
    """Kaus satu potong: lengannya menyambung ke badan. Dulu tiga kotak, jadinya kelihatan copot."""
    pts = TEE + [(-x, z) for x, z in TEE[::-1]] + [(-.035, -.045), (.035, -.045)]
    bm = bmesh.new()
    a, b = ([bm.verts.new((x, y, z)) for x, z in pts] for y in (-t / 2, t / 2))
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new([a[i], b[i], b[j], a[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=.016, segments=1, profile=.5, affect="EDGES")
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    k._bm(c, bm)


def laundry(k, x, y, z, items, step=.6):
    for i, (kind, c) in enumerate(items):
        with k.at(x + i * step, y, z - .01 * (i % 3), rz=k.rng.uniform(-.12, .12), rx=k.rng.uniform(-.05, .05)):
            if kind == "shirt":
                tee(k, c)
            elif kind == "pants":
                k.box(c, (.32, .05, .16), (0, 0, -.18), .024)
                for s in (-1, 1):
                    k.box(c, (.145, .05, .5), (s * .085, 0, -.62), .024)
            else:
                k.box(c, (.46, .035, .62), (0, 0, -.62), .016)
                k.box("trim_red" if c != "cloth_red" else "cloth_cream", (.465, .038, .05), (0, 0, -.55), .012)
            for s in (-1, 1):
                k.box("trim_mustard", (.02, .05, .07), (s * .12, 0, -.03), .006)


def rooftop(k):
    z = F3
    w = "wall_cream"
    # Tembok muka setinggi pinggang.
    k.span(w, -6.02, SX - .02, -5.15, -4.97, z, z + .78, .03, 2)
    k.span(w, SX - .04, 6.02, -5.15, -4.97, z, z + .78, .03, 2)
    k.span("concrete_light", -6.07, 6.07, -5.21, -4.91, z + .78, z + .85, .025, 2)
    # Muka tembok atap dipecah pilaster dan garis cat, kalau polos kelihatan kosong.
    for x in (-5.9, -2.75, .4, 3.5, 5.9):
        k.box("trim_cream", (.26, .06, .78), (x, -5.17, z), .02)
    k.span("trim_teal", -6.03, 6.03, -5.165, -5.14, z + .56, z + .64, .006)
    for x in (-4.33, 1.95):
        roster(k, x, z + .1, 2.4, .4, -5.17, "wall_terracotta", .2)
    for x in (-6.02, 5.84):
        k.span(w, x, x + .18, -5.0, 4.9, z, z + .78, .03, 2)
        k.span("concrete_light", x - .05, x + .23, -4.95, 4.6, z + .78, z + .85, .025, 2)
    # Tembok belakang rendah 0,42 m buat duduk; pagar besi di luarnya biar aman.
    k.span(w, -5.85, 5.85, 4.45, 4.95, z, z + .36, .03, 2)
    k.span("tile_floor", -5.85, 5.85, 4.4, 5.0, z + .36, z + .42, .02)
    with k.at(0, 4.93, 0):
        railing(k, -5.85, 5.85, 0, z + .4, .55, "metal_teal", "bars", "metal_teal")
    for i, x in enumerate((-3.6, -2.7, -1.8, 1.0)):
        k.mark(f"roof_sit_{i + 1}", (x, 4.6, z + .42), 0)
    k.mark("roof_look", (-2.0, 3.6, z), math.pi)
    # Rumah tangga dengan pintu ke atap dan toren di atasnya.
    c = "wall_peach"
    k.wall(c, SX, 6, z, z + 2.3, -3.78, .16, [(3.72, 4.6, z, z + 1.97)])
    k.span(c, SX, SX + .15, -3.64, -.7, z, z + 2.3)
    k.span(c, 5.85, 6, -3.64, -.7, z, z + 2.3)
    with k.at(4.8, -.62, 0, rz=math.pi):
        k.wall(c, -1.2, 1.2, z, z + 2.3, 0, .16, [(-.6, .6, z + 1.0, z + 1.8)])
        window(k, 0, z + 1.0, 1.2, .8, 0, "nako", back=True)
    frame(k, "trim_cream", 4.16, z, .88, 1.97, -3.78, .07, .1, False)
    with k.at(4.6, -3.8, z, rz=-1.1):
        k.box("trim_teal", (.84, .05, 1.93), (-.42, 0, .02), .012)
    lamp(k, 4.95, -3.78, z + 1.85)
    k.span("concrete_light", SX - .15, 6.15, -4.0, -.45, z + 2.28, z + 2.42, .04, 2)
    toren(k, 5.1, -1.6, z + 2.42, "plastic_orange", 1.05, .55)
    toren(k, 4.2, -2.75, z + 2.42, "plastic_blue", .8, .3)
    pipe(k, [(3.95, -.55, z + 2.6), (3.95, -.52, z + .3), (3.95, 1.2, z + .1), (3.95, 4.3, z + .1)], .03)
    antenna(k, 5.75, -3.6, z + 2.42, 1.7, .5)
    # Tiang jemuran T dan tali.
    for x in (-5.2, .6):
        k.bar("metal_brown", (x, 1.2, z), (x, 1.2, z + 1.95), .028)
        k.bar("metal_brown", (x, .45, z + 1.93), (x, 1.95, z + 1.93), .022)
        k.cyl("concrete", .17, .14, (x, 1.2, z), 10)
    for yy in (.5, 1.2, 1.9):
        k.tube("ink", [(-5.2, yy, z + 1.94), (-2.3, yy, z + 1.84), (.6, yy, z + 1.94)], .007, 4, True)
    laundry(k, -4.75, .5, z + 1.88, [("towel", "cloth_orange"), ("shirt", "cloth_cream"), ("shirt", "cloth_teal"), ("pants", "trim_plum")], .7)
    laundry(k, -1.6, 1.9, z + 1.88, [("shirt", "trim_mustard"), ("towel", "cloth_blue"), ("shirt", "cloth_red")], .68)
    # Kanopi seng tempat nyuci, dengan bak dan rak.
    for x in (-5.7, -3.2):
        k.bar("metal_brown", (x, -4.6, z), (x, -4.6, z + 2.3), .03)
        k.bar("metal_brown", (x, -2.4, z), (x, -2.4, z + 2.05), .03)
    corrugated(k, "roof_green", -5.95, -2.95, (-4.85, z + 2.36), (-2.1, z + 2.02))
    k.span("tile_blue", -5.75, -4.3, -4.85, -4.2, z, z + .62, .03)
    k.span("glass_tower", -5.63, -4.95, -4.72, -4.33, z + .585, z + .635, .01)
    k.box("plastic_orange", (.42, .3, .2), (-4.6, -4.5, z + .62), .06, seg=2)
    k.tube("metal_grey", [(-5.3, -4.92, z + .7), (-5.3, -4.92, z + .95), (-5.3, -4.72, z + .95), (-5.3, -4.72, z + .86)], .018, 6)
    # Lampu gantung kecil melintang, buat adegan malam.
    a, b, c2 = Vector((-5.93, 4.5, z + 2.35)), Vector((3.62, -.8, z + 2.2)), Vector((-3.05, -2.3, z + 2.0))
    k.bar("bamboo", (-5.93, 4.5, z), (-5.93, 4.5, z + 2.4), .025)
    k.bar("bamboo", (3.4, 4.5, z), (3.4, 4.5, z + 2.4), .025)
    d = Vector((3.4, 4.5, z + 2.35))
    for p, q in ((a, d), (d, b), (a, c2)):
        pts = []
        for i in range(9):
            t = i / 8
            v = p.lerp(q, t)
            v.z -= .32 * math.sin(math.pi * t)
            pts.append(v[:])
            if 0 < i < 8:
                k.cyl("ink", .016, .04, (v.x, v.y, v.z - .045), 6)
                k.ball("glow_string", (.07, .07, .085), (v.x, v.y, v.z - .08), 7)
        k.tube("ink", pts, .007, 4)
    # Bangku palet dan retakan tambalan lantai.
    for i in range(4):
        k.box("wood_light", (1.5, .1, .035), (-1.6, 2.85 + i * .125, z + .3), .01)
    for x in (-2.2, -1.0):
        k.box("wood_dark", (.09, .5, .3), (x, 3.03, z), .012)
    # Garis nat dak beton dan noda air, biar lantai atap tidak terbaca kosong.
    for y in (-2.6, -.4, 1.9):
        k.box("concrete_dark", (9.4 if y < -.7 else 11.6, .03, .004), (-1.15 if y < -.7 else 0, y, z), .001)
    for x in (-3.9, -1.2, 1.6):
        k.box("concrete_dark", (.03, 9.2, .004), (x, -.2, z), .001)
    k.box("cloth_teal", (1.9, 1.25, .02), (1.75, .55, z), .008)
    k.box("cloth_cream", (1.9, .1, .024), (1.75, .1, z), .008)
    k.box("cloth_cream", (1.9, .1, .024), (1.75, 1.0, z), .008)
    k.box("wood_light", (.55, .4, .3), (3.0, 3.4, z), .03)
    k.box("plastic_blue", (.5, .36, .28), (2.95, 3.95, z), .05, seg=2)
    k.mark("roof_mat", (1.75, .55, z + .02), math.pi)
    for x, y, w2, d2 in ((-3.8, 3.3, 1.2, .8), (1.9, 2.3, .9, 1.3), (.6, -2.6, 1.6, 1.0), (-1.4, -.8, .8, .7)):
        k.box("concrete_warm", (w2, d2, .008), (x, y, z), .003)


def outside(k):
    """Pipa, tambalan, noda di sisi dan belakang."""
    pipe(k, [(-2.62, -5.22, F2 - .1), (-2.62, -5.26, F1 + .1), (-2.62, -5.1, F1 - .3), (-.45, -5.06, F1 - .32), (-.45, -5.06, .1)], .032)
    pipe(k, [(6.05, -4.6, F3), (6.05, -4.6, .1)], .045)
    for x in (-5.2, -.4, 3.1):
        pipe(k, [(x, 5.05, F3 - .1), (x, 5.05, .1)], .045)
    # Dinding belakang dan samping: jendela kecil dan tambalan.
    with k.at(0, 5, 0, rz=math.pi):
        for z in (F1, F2):
            for x in (-4.6, -1.8, 1.2, 4.2):
                k.box("glow_curtain", (.9, .03, .8), (x, .01, z + 1.05), .006)
                window(k, x, z + 1.05, .9, .8, -.085, "nako", back=False)
        patches(k, -5.5, 5.5, .6, 8, -.01, 5)
        for x, z in ((-3.2, F1 + .7), (2.6, F2 + .6)):
            ac_unit(k, x, 0, z)
    with k.at(-6, 0, 0, rz=-math.pi / 2):
        for z in (F1, F2):
            for x in (-3.4, .6):
                k.box("glow_curtain_b", (.7, .03, .7), (x, .01, z + 1.2), .006)
                window(k, x, z + 1.2, .7, .7, -.085, "nako", back=False)
        patches(k, -4.5, 2.8, 3.2, 8, -.01, 6, brick=2)
        ac_unit(k, -1.4, 0, F2 + .9)
        pipe(k, [(-2.2, -.05, F3), (-2.2, -.05, 3)], .035)
    with k.at(6, 0, 0, rz=math.pi / 2):
        patches(k, -.3, 4.5, 3.2, 8, -.01, 5, brick=2)
        for z in (F1, F2):
            k.box("glow_curtain", (.7, .03, .7), (2.4, .01, z + 1.2), .006)
            window(k, 2.4, z + 1.2, .7, .7, -.085, "nako", back=False)
    with k.at():
        patches(k, -2.4, 3.3, F1 - .1, F1, -5.2, 0)
    # Noda di kaki tembok.
    k.span("concrete", -.62, 6.02, -5.05, -4.99, -.02, .1, .015)


def build():
    k = Kit("kos_endang", 5)
    for part in (shell, warung, ground_right, stairs, jaya_room, corridors, rooftop, outside):
        part(k)
        print(part.__name__, k.count())
    return finish(k, check=55000)


if __name__ == "__main__":
    clay.reset()
    build()
