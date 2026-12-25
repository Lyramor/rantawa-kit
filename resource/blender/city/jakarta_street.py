"""Gang, cabang gang, lapangan, jalan raya, halte, ruko, minimarket, jalan layang.

Sumbu Blender per aset. Ruas jalan memanjang di sumbu Y (jadi sumbu Z di glTF)
dan bisa disambung tiap 30 m.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jakarta_kit import *  # noqa: F403
from jakarta_houses import H, body, win
from jakarta_kos import laundry


def gutter(k, x0, x1, y, w=.32):
    """Selokan bertutup pelat beton, sebagian diganti kisi besi, satu dua retak miring."""
    k.span("shade", x0, x1, y - w / 2, y + w / 2, -.12, -.03, 0)
    x = x0
    i = 0
    while x < x1 - .1:
        n = min(k.rng.choice((.8, .95, 1.1)), x1 - x)
        c, tilt = x + n / 2, k.rng.uniform(-.012, .012)
        if i % 7 == 4 and n > .6:
            for q in range(int(n / .07)):
                k.box("metal_dark", (.032, w - .02, .03), (x + .05 + q * .07, y, -.025), .006)
            for s in (-1, 1):
                k.box("metal_dark", (n - .03, .03, .035), (c, y + s * (w / 2 - .02), -.025), .006)
        else:
            k.box(k.rng.choice(("concrete", "concrete_light", "concrete_warm", "concrete")), (n - .025, w - .01, .05), (c, y, -.035 + k.rng.uniform(-.004, .006)), .014, rot=(tilt, tilt * .5, 0))
            for s in (-1, 1):
                k.box("shade", (.1, .035, .003), (c + s * n * .22, y, .017), .001)
        x += n
        i += 1


def flat(k, mat, pts, z, normal=(0, 0, 1)):
    n = len(pts)
    c = (sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, z)
    k.add(mat, [c] + [(p[0], p[1], z) for p in pts], [[0, i + 1, (i + 1) % n + 1] for i in range(n)], [normal] * (n + 1))


def stain(k, mat, x, y, w, d, z=.004, ph=0.0):
    pts = []
    n = 40 if max(w, d) < 5 else 56
    for i in range(n):
        a = 2 * math.pi * i / n
        q = 1 + .05 * math.sin(3 * a + ph) + .035 * math.sin(5 * a + 2 * ph)
        c, s = math.cos(a), math.sin(a)
        m = (abs(c) ** 4 + abs(s) ** 4) ** -.25
        pts.append((x + c * m * q * w / 2, y + s * m * q * d / 2))
    flat(k, mat, pts, z)


def gang_ground(k):
    """Badan gang x -30..28. y Blender = -z glTF, tapi simetris jadi aman."""
    k.span("paving", -30.02, 28, -1.27, 1.27, -.1, 0, .012)
    for s in (-1, 1):
        k.span("concrete_light", -30.02, 28, s * 1.27 - .045, s * 1.27 + .045, -.1, .012, .012)
        gutter(k, -30, 28, s * 1.47, .3)
    # Bekas galian PDAM: tambalan semen panjang dan lingkaran manhole.
    for x, y, w, d, m in ((-22, .4, 2.6, .7, "concrete"), (-11.5, -.5, 1.5, 1.2, "concrete_warm"), (-2.5, .55, 3.4, .55, "concrete"), (8.2, -.2, 1.2, 1.7, "concrete_light"),
                          (14.5, .5, 2.2, .8, "concrete_warm"), (22, -.45, 1.8, .9, "concrete")):
        stain(k, "concrete_dark", x, y, w + .09, d + .09, .003, x)
        stain(k, m, x, y, w, d, .0055, x)
    for x, y in ((-16.5, -.1), (4.6, .2), (19, .1)):
        k.lathe("metal_dark", [(.34, -.02), (.34, .008), (.3, .012), (0, .012)], (x, y, 0), 24)
        k.lathe("concrete_light", [(.42, -.02), (.42, .006), (.34, .009)], (x, y, 0), 24)
        for q in range(4):
            k.box("shade", (.42, .03, .004), (x, y - .18 + q * .12, .011), .001)
    # Polisi tidur dicat selang-seling.
    for x in (-25, 12.4):
        for i in range(8):
            k.extrude("road_yellow" if i % 2 else "asphalt", [(-1.24 + i * .31, -.01), (-1.24 + (i + 1) * .31, -.01), (-1.24 + (i + 1) * .31, .05), (-1.24 + i * .31, .05)], x - .14, x + .14, .02)
    # Lantai di bawah deretan rumah biar celah antar rumah tidak bolong.
    for s in (-1, 1):
        k.span("concrete_warm", -30, 28, min(s * 1.61, s * 11.8), max(s * 1.61, s * 11.8), -.12, -.035, .01)


def gang_branch(k):
    """Cabang gang sempit 1,4 x 12 m, arah -Y ke dalam."""
    k.span("paving", -.7, .7, -12, 0, -.1, .0, .01)
    k.span("shade", -.62, -.44, -12, 0, .0, .004, .001)
    for i in range(14):
        k.box("concrete" if i % 3 else "concrete_light", (.2, .8, .03), (-.53, -.45 - i * .85, -.008), .01)
    stain(k, "concrete", .1, -3.2, .8, 1.6, .004, 1)
    stain(k, "concrete_warm", .15, -8.1, .7, 1.2, .004, 2)
    # Tembok ujung dengan pintu belakang rumah orang.
    k.wall("wall_plaster", -.72, .72, 0, 2.7, -12, .12, [(-.4, .42, 0, 1.95)])
    with k.at(0, -11.88, 0, rz=math.pi):
        door(k, -.01, -.0, 0, .82, 1.95, "trim_teal", "wood", "plank")
        lamp(k, .0, 0, 2.3)
        k.box("roof_rust", (1.2, .5, .03), (0, -.2, 2.52), .01, rot=(.25, 0, 0))
    k.tube("ink", [(-.68, -4.5, 3.0), (0, -4.6, 2.88), (.68, -4.7, 3.0)], .007, 4, True)
    k.tube("ink", [(-.68, -7.5, 3.3), (0, -7.6, 3.18), (.68, -7.7, 3.3)], .007, 4, True)
    with k.at(0, -4.6, 0):
        laundry(k, -.35, 0, 2.93, [("shirt", "cloth_blue"), ("shirt", "cloth_red")], .6)


def field(k):
    """Lapangan ujung gang, x 0..12 lebar, y -9..9. Badminton sore, parkir gerobak malam."""
    k.span("ground", -6, 6, -9, 9, -.12, -.01, .01)
    stain(k, "grass", 0, 0, 10.4, 15.6, -.005, .3)
    stain(k, "dirt", -.6, 0, 8.4, 12.8, 0, 1.2)
    k.span("court", -3.6, 2.4, -6.2, 6.2, -.05, .02, .015)
    p = "road_paint"
    z = .0225
    for x in (-3.3, -2.9, 1.7, 2.1):
        k.quad(p, [(x - .025, -5.9, z), (x + .025, -5.9, z), (x + .025, 5.9, z), (x - .025, 5.9, z)])
    for y in (-5.9, -5.3, -1.8, 1.8, 5.3, 5.9):
        k.quad(p, [(-3.3, y - .025, z), (2.1, y - .025, z), (2.1, y + .025, z), (-3.3, y + .025, z)])
    for a, b in ((-5.9, -1.8), (1.8, 5.9)):
        k.quad(p, [(-.625, a, z), (-.575, a, z), (-.575, b, z), (-.625, b, z)])
    for x in (-3.55, 2.35):
        k.cyl("concrete", .2, .2, (x, 0, 0), 12)
        k.bar("bamboo", (x, 0, 0), (x, 0, 1.6), .035)
    for i in range(6):
        k.bar("cloth_cream", (-3.55, 0, .85 + i * .13), (2.35, 0, .85 + i * .13 - .0), .004)
    for i in range(37):
        x = -3.5 + i * .16
        k.bar("cloth_cream", (x, 0, .85), (x, 0, 1.5), .003)
    k.box("cloth_cream", (5.9, .02, .07), (-.6, 0, 1.47), .006)
    # Tembok pembatas belakang, sebagian dicat merah putih ala 17-an.
    k.span("wall_cream", 5.85, 6.0, -9, 9, 0, 1.9, .03)
    k.span("trim_red", 5.83, 5.86, -9, 9, .0, .55, .008)
    k.span("concrete_light", 5.8, 6.05, -9, 9, 1.9, 1.98, .02)
    for y in (-9, 9):
        s = -1 if y < 0 else 1
        k.span("wall_cream", -6, 6, y - .07, y + .07, 0, 1.6, .03)
        k.span("concrete_light", -6, 6, y - .12, y + .12, 1.6, 1.68, .02)
        k.span("trim_red", -6, 6, min(y - s * .09, y), max(y - s * .09, y), 0, .5, .008)
    # Bangku semen panjang.
    k.span("concrete_light", 4.6, 5.1, -4, 4, .28, .36, .03, 2)
    for y in (-3.4, 0, 3.4):
        k.box("concrete", (.36, .3, .28), (4.85, y, 0), .02)
    for i in range(10):
        a = i * 2.4
        x, y = 5.2 + .35 * math.sin(a * 3), -8 + i * 1.75
        for q in range(4):
            k.ball("leaf_a" if q % 2 else "leaf_b", (.3, .3, .34), (x + .13 * math.cos(q * 1.6), y + .13 * math.sin(q * 1.6), .13), 7)
    k.mark("bench", (4.8, -1, .36), -math.pi / 2)


def road(k, crossing=False, L=30.0):
    """Ruas jalan raya. Lebar x -7..7: trotoar 2 m, aspal 10 m, empat lajur."""
    h = L / 2
    k.span("asphalt", -5.02, 5.02, -h, h, -.3, -.12, 0)
    for s in (-1, 1):
        a, b = sorted((s * 5.2, s * 7.0))
        k.span("concrete_warm", a, b, -h, h, -.3, -.012, 0)
        # Ubin trotoar besar berselang, dengan jalur pemandu kuning.
        n = int(L / .75)
        for i in range(n):
            y = -h + (i + .5) * L / n
            for j, x in enumerate((5.48, 6.72)):
                k.box("concrete_light" if (i + j) % 2 else "concrete", (.52, L / n - .03, .02), (s * x, y, -.018), .005)
            k.box("road_yellow", (.62, L / n - .03, .024), (s * 6.1, y, -.018), .005)
        # Kerb belang.
        m = int(L / 1.0)
        for i in range(m):
            k.box("ink" if i % 2 else "road_paint", (.2, L / m - .015, .19), (s * 5.1, -h + (i + .5) * L / m, -.185), .035)
    z = -.1185
    p = "road_paint"

    def strip(x0, x1, y0, y1, m=p, zz=z):
        k.quad(m, [(x0, y0, zz), (x1, y0, zz), (x1, y1, zz), (x0, y1, zz)])

    if not crossing:
        for x in (-.11, .11):
            strip(x - .05, x + .05, -h, h, "road_yellow")
        for x in (-2.5, 2.5):
            for i in range(int(L / 5)):
                y = -h + .9 + i * 5
                strip(x - .06, x + .06, y, y + 2.6)
    else:
        for i in range(10):
            x = -4.5 + i
            strip(x - .28, x + .28, -1.6, 1.6)
        for s in (-1, 1):
            a, b = sorted((s * 2.6, s * 2.95))
            strip(-4.9 if s > 0 else .2, -.2 if s > 0 else 4.9, a, b)
            for x in (-.11, .11):
                a, b = sorted((s * 3.0, s * h))
                strip(x - .05, x + .05, a, b, "road_yellow")
            for x in (-2.5, 2.5):
                for i in range(2):
                    y = s * (4.4 + i * 5)
                    strip(x - .06, x + .06, min(y, y + s * 2.6), max(y, y + s * 2.6))
            k.box("concrete_light", (1.6, 3.4, .02), (s * 6.1, 0, -.0165), .009)
    for x in (-3.4, 3.7):
        k.lathe("metal_dark", [(.36, -.13), (.36, -.115), (0, -.114)], (x, 6.4 if x < 0 else -8.2, 0), 22)
    stain(k, "asphalt_patch", -3.2, -7.4, 1.6, 3.2, -.1192, .4)
    stain(k, "asphalt_patch", 1.4, 8.6, 1.9, 2.2, -.1192, 2.1)
    k.span("ground", -7.0, 7.0, -h, h, -.36, -.3, 0)


def road_main(k):
    road(k)


def road_crossing(k):
    road(k, True)


def halte(k):
    """Halte Kenari. Punggung di +Y, muka -Y ke arah jalan."""
    k.box("concrete_light", (5.2, 1.7, .1), (0, 0, -.02), .03, seg=2)
    for x in (-2.3, 0, 2.3):
        k.box("metal_blue", (.1, .1, 2.45), (x, .6, .08), .025)
        k.tube("metal_blue", [(x, .6, 2.4), (x, .3, 2.62), (x, -.75, 2.72)], .045, 8, True)
    k.extrude("trim_blue", [(.8, 2.52), (.35, 2.66), (-.95, 2.8), (-.95, 2.88), (.35, 2.76), (.85, 2.6)], -2.6, 2.6, .02)
    sign(k, "sign_halte", 2.2, .55, 0, -1.0, 2.52, frame="metal_white")
    for a, b in ((-2.24, -.06), (.06, 2.24)):
        k.box("glass_clear", (b - a, .02, 1.45), ((a + b) / 2, .62, .6), .005)
        for z in (.58, 2.04):
            k.box("metal_blue", (b - a, .05, .05), ((a + b) / 2, .62, z), .01)
    for i in range(3):
        k.box("trim_mustard", (4.2, .1, .035), (0, .1 + i * .125, .4), .012)
    for x in (-1.7, 0, 1.7):
        k.box("metal_grey", (.06, .3, .34), (x, .22, .08), .015)
    sign(k, "sign_promo", .6, .8, 1.6, .58, 1.0, frame="metal_white")
    # Peta rute bikinan sendiri: garis dan titik.
    k.box("cloth_cream", (.95, .03, .7), (-1.2, .57, 1.1), .01)
    for i, c in enumerate(("trim_red", "trim_teal", "trim_mustard")):
        k.box(c, (.8, .01, .03), (-1.2, .55, 1.24 + i * .19), .003)
        for j in range(5):
            k.box("ink", (.035, .014, .035), (-1.56 + j * .18, .548, 1.238 + i * .19), .003)
    k.box("glow_cool", (3.6, .1, .04), (0, .0, 2.62), .012)
    k.bar("metal_grey", (3.1, -.4, 0), (3.1, -.4, 2.7), .035)
    k.lathe("trim_blue", [(0, 0), (.28, 0), (.28, .04), (0, .04)], (3.1, -.38, 2.5), 20, (math.pi / 2, 0, 0))
    k.box("trim_cream", (.3, .015, .16), (3.1, -.43, 2.43), .008)
    k.mark("sit_a", (-1.2, .15, .435))
    k.mark("sit_b", (.6, .15, .435))


def shop_unit(k, x, w, tex, wall, trim, door_mat, up, inside=None, seed=0):
    """Satu petak ruko: toko di bawah, dua lantai di atas."""
    y = -5
    hw = w / 2
    k.wall(wall, x - hw, x + hw, .1, 3.4, y, .3, [(x - hw + .3, x + hw - .3, .1, 2.7)])
    k.span("shade" if inside else wall, x - hw + .05, x + hw - .05, y + 1.6, y + 1.75, .1, 3.3, .01)
    k.span("tile_white", x - hw + .05, x + hw - .05, y - .1, y + 1.65, .02, .1, .008)
    dw = w - .6
    if inside:
        rolling_door(k, x, .1, dw, 2.6, y + .02, door_mat, .84)
        k.span("wall_cream", x - hw + .1, x + hw - .1, y + 1.55, y + 1.6, .1, 3.0, .003)
        inside(k, x, y, w)
        k.box("glow_cool", (dw * .6, .1, .05), (x, y + .9, 2.7), .015)
    else:
        rolling_door(k, x, .1, dw, 2.6, y + .02, door_mat, 0)
    sign(k, tex, min(w - .3, 3.9), min(w - .3, 3.9) * 192 / 900, x, y - (1.03 if up == "balcony" else .4), 2.68, tilt=.04, frame="trim_brown")
    for f in range(2):
        z = 3.5 + f * 3.0
        if up == "balcony":
            hs = [(x - hw + .35, x - hw + 1.25, z + .1, z + 2.1), (x - .1, x + hw - .45, z + .85, z + 2.1)]
        elif up == "wide":
            hs = [(x - hw + .4, x + hw - .4, z + .8, z + 2.2)]
        else:
            hs = [(x - hw + .4, x - .15, z + .8, z + 2.2), (x + .15, x + hw - .4, z + .8, z + 2.2)]
        k.wall(wall, x - hw, x + hw, z - .1, z + 2.9, y + .02, .24, hs)
        for i, (a, b, c, d) in enumerate(hs):
            if up == "balcony" and i == 0:
                door(k, (a + b) / 2, y + .02, c, b - a, d - c, trim, "trim_cream")
            else:
                win(k, (a + b) / 2, c, b - a, d - c, y + .02, "nako" if (f + seed) % 2 else "slide", "trim_cream", "glow_curtain" if (f + i + seed) % 2 else "glow_curtain_b")
        k.span("concrete_light", x - hw, x + hw, y - (.95 if up == "balcony" else .2), y + .1, z - .14, z + .06, .025, 2)
        if up == "balcony":
            railing(k, x - hw + .1, x + hw - .1, y - .85, z + .06, .85, "metal_" + ("red" if seed % 2 else "teal"), "bars", "metal_grey")
        else:
            ac_unit(k, x + hw - .8, y + .02, z + .2)


def goods(colors, kind="box"):
    def go(k, x, y, w):
        n = int((w - .9) / .24)
        for r in range(4):
            zz = .45 + r * .5
            k.box("wood_light", (w - .8, .3, .035), (x, y + 1.38, zz), .008)
            for i in range(n):
                c = colors[(i * 3 + r) % len(colors)]
                xx = x - (w - .9) / 2 + (i + .5) * .24
                if kind == "box":
                    k.box(c, (.17, .2, .24 + .1 * ((i + r) % 2)), (xx, y + 1.36, zz + .035), .015)
                else:
                    k.cyl(c, .085, .26, (xx, y + 1.36, zz + .035), 10)
        k.box("wood", (w * .4, .5, .8), (x - w * .18, y + .75, .1), .03, seg=2)
        k.box("glass_clear", (w * .36, .4, .22), (x - w * .18, y + .75, .9), .01)
    return go


def ruko_top(k, x0, x1, mat):
    k.span("roof_flat", x0, x1, -5.05, 5, 9.4, 9.55, .03)
    k.span(mat, x0, x1, -5.12, -4.95, 9.5, 10.35, .03, 2)
    k.span("concrete_light", x0 - .05, x1 + .05, -5.2, -4.88, 10.33, 10.44, .025, 2)
    for a in (x0, x1 - .16):
        k.span(mat, a, a + .16, -5, 5, 9.5, 10.2, .03)
    k.span(mat, x0, x1, 4.84, 5, 9.5, 10.2, .03)
    # Isi dak ruko: nat, kondensor AC, pipa, tumpukan papan bekas.
    for i in range(1, 4):
        k.box("concrete_dark", (x1 - x0 - .4, .04, .005), ((x0 + x1) / 2, -5 + i * 2.5, 9.55), .001)
    n = int((x1 - x0) / 3)
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n
        k.box("concrete_dark", (.04, 9.6, .005), (x + 1.2, 0, 9.55), .001)
        k.box("metal_white", (.85, .5, .7), (x, -3.6, 9.65), .06, seg=2)
        k.lathe("metal_dark", [(.26, 0), (.26, .02), (0, .02)], (x, -3.86, 10.0), 14, (math.pi / 2, 0, 0))
        k.tube("plastic_white", [(x + .3, -3.3, 9.8), (x + .3, -1.5, 9.6), (x + .3, 4.6, 9.6)], .04, 6)
    k.box("wood_light", (1.8, .7, .25), (x0 + 1.6, 3.9, 9.55), .03)
    k.box("metal_blue", (.7, .7, .9), (x1 - 1.0, 3.9, 9.55), .05, seg=2)


def ruko_side(k, x, s, h=9.4):
    """Jendela kecil dan pipa di tembok samping. s = -1 kiri, 1 kanan."""
    with k.at(x, 0, 0, rz=s * math.pi / 2):
        for z in (4.4, 7.4):
            for q in (-2.6, 1.4):
                k.box("glow_curtain", (.8, .03, .8), (q, .01, z), .006)
                window(k, q, z, .8, .8, -.085, "nako", back=False)
        ac_unit(k, -.6, 0, 6.6)
        # Bagian bawah yang mepet gang: cat dua warna, pintu samping, tempelan poster.
        k.span("wall_sage", -4.7, 4.95, -.014, .01, 0, 1.0, .004)
        k.span("trim_cream", -4.7, 4.95, -.022, .01, 1.0, 1.06, .006)
        k.box("metal_blue", (.9, .05, 2.0), (2.6, -.02, .02), .012)
        frame(k, "trim_cream", 2.6, .02, .9, 2.0, -.03, .07, .08, False)
        k.ball("metal_mustard", (.06, .06, .06), (2.94, -.07, .8), 8)
        lamp(k, 2.6, -.03, 2.45)
        sign(k, "sign_parkir", .6, .4, 1.6, -.02, 1.35, frame="trim_red", t=.02)
        for q, zz, tex in ((-1.9, 1.3, "sign_promo"), (-1.4, 1.36, "sign_promo")):
            with k.at(q, -.012, zz, ry=.05 * (q + 1.7)):
                k.quad(tex, [(-.2, 0, 0), (.2, 0, 0), (.2, 0, .53), (-.2, 0, .53)])
        k.holes = [(2.1, 3.1, 0, 2.4), (-2.2, -1.1, 1.2, 1.9), (1.2, 2, 1.2, 1.8)]
        patches(k, -4.2, 4.4, 1.1, 3.6, -.01, 6, brick=2)
        pipe(k, [(3.8, -.06, h), (3.8, -.06, .1)], .045)


def ruko_a(k):
    """Tiga petak, 13,5 m."""
    k.span("wall_cream", -6.75, 6.75, -3.3, 5, 0, 3.5, .03)
    k.span("wall_cream", -6.75, 6.75, -4.8, 5, 3.4, 9.5, .03)
    for x in (-6.75, 6.6, -2.32, 2.18):
        k.span("trim_cream", x, x + .15, -5.0, -3.2, .0, 3.45, .02)
    k.span("concrete", -6.76, 6.76, -5.1, -4, -.1, .06, .02)
    shop_unit(k, -4.5, 4.5, "sign_bangunan", "wall_mustard", "trim_red", "metal_grey", "balcony", goods(["trim_red", "plastic_white", "trim_blue", "trim_mustard", "trim_moss"], "cyl"), 0)
    shop_unit(k, 0, 4.5, "sign_warteg", "wall_mint", "trim_teal", "metal_teal", "two", goods(["trim_orange", "wall_mustard", "trim_moss", "trim_brown"], "box"), 1)
    shop_unit(k, 4.5, 4.5, "sign_fotokopi", "wall_blue", "trim_blue", "metal_blue", "wide", None, 2)
    ruko_top(k, -6.75, 6.75, "wall_cream")
    ruko_side(k, -6.75, -1)
    ruko_side(k, 6.75, 1)
    toren(k, -4, 2, 9.55, "plastic_orange", 1.1, .8)
    toren(k, 2.6, 1.4, 9.55, "plastic_blue", 1.1, .8)
    k.span("wall_white", 4, 6.2, -.5, 3.5, 9.5, 11.8, .03)
    k.span("concrete_light", 3.9, 6.3, -.6, 3.6, 11.8, 11.95, .03, 2)
    antenna(k, 5, 1, 11.95, 2.4, .6)


def ruko_b(k):
    """Dua petak lebih tinggi, 10 m, dengan mural di kedua sisi."""
    k.span("wall_peach", -5, 5, -3.3, 5, 0, 3.5, .03)
    k.span("wall_peach", -5, 5, -4.8, 5, 3.4, 9.5, .03)
    for x in (-5, -.075, 4.85):
        k.span("trim_cream", x, x + .15, -5.0, -3.2, 0, 3.45, .02)
    k.span("concrete", -5.01, 5.01, -5.1, -4, -.1, .06, .02)
    shop_unit(k, -2.5, 5, "sign_apotek", "wall_white", "trim_moss", "metal_green", "two", goods(["trim_moss", "plastic_white", "cloth_teal", "cloth_cream"], "box"), 1)
    shop_unit(k, 2.5, 5, "sign_salon", "wall_rose", "trim_plum", "metal_white", "balcony", None, 0)
    ruko_top(k, -5, 5, "wall_peach")
    for s in (-1, 1):
        with k.at(s * 5, 0, 0, rz=s * math.pi / 2):
            k.quad("mural", [(-4.2, -.012, .75), (3.2, -.012, .75), (3.2, -.012, 3.52), (-4.2, -.012, 3.52)])
            for a, b, c, d in ((-4.26, 3.26, .69, .75), (-4.26, 3.26, 3.52, 3.58)):
                k.span("trim_cream", a, b, -.03, .0, c, d, .008)
            for z in (4.6, 7.4):
                for q in (-2.6, 1.4):
                    k.box("glow_curtain_b", (.9, .03, .9), (q, .01, z), .006)
                    window(k, q, z, .9, .9, -.085, "slide", back=False)
            ac_unit(k, -.7, 0, 6.4)
            pipe(k, [(3.9, -.06, 9.4), (3.9, -.06, .1)], .045)
    toren(k, -2, 2, 9.55, "plastic_blue", 1.1, .9)
    corrugated(k, "roof_green", .6, 4.4, (4.4, 12.0), (-1, 11.5))
    for x in (.8, 4.2):
        for y in (-.8, 4.2):
            k.bar("metal_brown", (x, y, 9.5), (x, y, 11.9), .04)
    k.span("wall_cream", .8, 4.2, 2.2, 4.3, 9.5, 11.6, .03)
    laundry(k, 1.2, .2, 11.2, [("towel", "cloth_red"), ("shirt", "cloth_blue"), ("towel", "cloth_cream"), ("shirt", "trim_mustard")], .75)


def ruko_c(k):
    """Kafe sempit empat lantai, 6 m, muka bata."""
    k.span("wall_terracotta", -3, 3, -4.7, 5, 3.4, 12.4, .03)
    k.span("wall_terracotta", -3, 3, -3.2, 5, 0, 3.5, .03)
    y = -5
    k.wall("brick", -3, 3, .1, 3.5, y, .3, [(-2.6, 1.0, .5, 2.7), (1.45, 2.45, .1, 2.35)])
    frame(k, "trim_brown", -.8, .5, 3.6, 2.2, y, .09, .1)
    k.box("glass_clear", (3.6, .02, 2.2), (-.8, y + .1, .5), .004)
    for x in (-2, -.8, .4):
        k.box("trim_brown", (.05, .06, 2.2), (x, y + .1, .5), .01)
    k.span("wall_cream", -2.8, 2.8, -3.35, -3.25, .1, 3.3, .01)
    k.span("wood", -2.85, 2.85, -5, -3.2, .04, .1, .01)
    k.box("wood_dark", (2.6, .5, .9), (-.9, -3.7, .1), .03, seg=2)
    for i in range(3):
        k.tube("ink", [(-1.9 + i * 1.1, -4.4, 3.4), (-1.9 + i * 1.1, -4.4, 2.5)], .01, 5)
        k.lathe("trim_mustard", [(.2, -.12), (.13, 0), (.03, .06), (0, .06)], (-1.9 + i * 1.1, -4.4, 2.45), 14)
        k.ball("glow_warm", (.14, .14, .14), (-1.9 + i * 1.1, -4.4, 2.36), 8)
    door(k, 1.95, y, .1, 1.0, 2.25, "trim_brown", "trim_brown", "glass")
    sign(k, "sign_kopi", 3.9, .83, 0, y - .2, 2.85, frame="trim_mustard")
    for f in range(3):
        z = 3.6 + f * 2.95
        k.wall("brick" if f == 0 else "wall_terracotta", -3, 3, z - .1, z + 2.86, y + .02, .3, [(-2.4, -.3, z + .7, z + 2.2), (.3, 2.4, z + .7, z + 2.2)])
        for s in (-1, 1):
            win(k, s * 1.35, z + .7, 2.1, 1.5, y + .02, "casement", "trim_brown", "glow_curtain" if (f + s) % 2 else "glow_curtain_b")
        k.span("trim_cream", -3.05, 3.05, y - .12, y + .1, z - .1, z + .02, .02)
        for s in (-1, 1):
            k.box("trim_brown", (1.9, .28, .26), (s * 1.35, y - .16, z + .4), .04, seg=2)
            for q in range(7):
                k.ball("leaf_a" if q % 2 else "leaf_b", (.36, .32, .34), (s * 1.35 - .78 + q * .26, y - .16, z + .74 + .04 * (q % 3)), 8)
    k.span("concrete_light", -3.1, 3.1, -5.15, 5.05, 12.36, 12.55, .03, 2)
    k.span("wall_terracotta", -3, 3, -5.1, -4.95, 12.5, 13.3, .03, 2)
    toren(k, 1.2, 1, 12.55, "plastic_orange", 1.1, 1.0)
    with k.at():
        ruko_side(k, -3, -1, 12)
        ruko_side(k, 3, 1, 12)


def minimarket(k):
    """SERBA DEKAT: muka kaca, rak isi, lampu toko. 12 x 9 m, muka y = -5."""
    y = -4.6
    x0, x1 = -6, 6
    k.span("tile_white", x0 + .1, x1 - .1, -4.9, 4, .0, .08, .006)
    k.span("concrete_light", x0, x1, -5.0, -4.6, -.12, .07, .02, 2)
    k.span("wall_white", x0, x1, 3.0, 4, 0, 3.9, .03)
    for a in (x0, x1 - .2):
        k.span("wall_white", a, a + .2, y, 3.2, 0, 3.9, .03)
    k.wall("wall_white", x0, x1, 0, 3.9, y, .2, [(-5.6, 5.6, .08, 3.0)])
    # Kusen dan kaca; pintu geser di tengah kiri.
    for x in (-5.6, -3.4, -1.2, 1.0, 3.3, 5.6):
        k.box("metal_grey", (.08, .1, 2.92), (x, y + .1, .08), .015)
    for z in (.1, 2.32, 2.94):
        k.box("metal_grey", (11.2, .08, .06), (0, y + .1, z), .012)
    k.box("glass_clear", (11.1, .02, 2.86), (0, y + .1, .1), .003)
    k.box("trim_red", (2.1, .012, .1), (-2.3, y + .08, 1.05), .002)
    for x in (-4.5, 2.15, 4.45):
        k.box("trim_red", (2.1, .012, .16), (x, y + .08, .55), .002)
        k.box("trim_mustard", (2.1, .012, .06), (x, y + .08, .46), .002)
    # Fasia besar.
    k.box("trim_cream", (12.3, .35, 1.0), (0, y - .1, 3.0), .06, seg=2)
    sign(k, "sign_minimarket", 6.2, .97 * .98, 0, y - .3, 3.02, frame="trim_red", t=.06)
    for s in (-1, 1):
        k.box("trim_teal", (2.9, .03, .13), (s * 4.68, y - .285, 3.82), .006)
        k.box("trim_mustard", (2.9, .03, .13), (s * 4.68, y - .285, 3.05), .006)
    k.span("concrete_light", x0 - .1, x1 + .1, -4.75, 4.1, 3.85, 4.05, .03, 2)
    k.span("wall_cream", x0 + .2, x1 - .2, -3.4, 3.9, 4.0, 7.0, .03)
    with k.at(0, -3.4, 0):
        for x in (-4.2, -1.4, 1.4, 4.2):
            k.box("glow_curtain", (1.6, .03, 1.2), (x, .01, 5.0), .006)
            window(k, x, 5.0, 1.6, 1.2, -.085, "slide", "trim_teal", back=False)
        for x in (-2.8, 2.8):
            ac_unit(k, x, 0, 4.2)
    gable_roof(k, x0 + .2, x1 - .2, -3.4, 3.9, 6.95, 1.6, "roof_tile_dark", .4, "wall_cream")
    # Rak gondola sejajar muka kaca, makin ke belakang makin tinggi, biar semua kelihatan.
    cols = ["trim_red", "trim_mustard", "plastic_blue", "trim_moss", "cloth_cream", "trim_orange", "cloth_plum", "cloth_teal"]
    for row, (yy, levels, a, b) in enumerate(((-2.9, 3, -.6, 5.2), (-1.1, 4, -5.2, 5.2), (2.7, 5, -5.6, 5.6))):
        k.span("metal_white", a, b, yy - .04, yy + .04, .08, .3 + levels * .38, .012)
        for l in range(levels):
            z = .2 + l * .38
            k.span("metal_white", a, b, yy - .36, yy + .02, z, z + .03, .008)
            n = int((b - a) / .22)
            for i in range(n):
                g = (i // 4 * 5 + l * 3 + row) % 8
                hh = .2 + .08 * ((i // 4 + l) % 2)
                k.box(cols[g], (.17, .2, hh), (a + (i + .5) * (b - a) / n, yy - .2, z + .03), 0)
    # Kasir di kiri, kulkas minuman menyala di kanan belakang.
    k.box("trim_red", (2.0, .7, .82), (-4.35, -2.7, .08), .05, seg=2)
    k.box("wood_light", (2.1, .8, .05), (-4.35, -2.7, .9), .015)
    k.box("ink", (.4, .08, .3), (-4.6, -2.65, 1.02), .02)
    k.box("trim_mustard", (.3, .25, .18), (-3.8, -2.7, .95), .03)
    k.mark("cashier", (-4.35, -2.05, .08))
    k.mark("shop_door", (-2.3, -5.5, 0))
    for i in range(3):
        x = 2.6 + i * 1.05
        k.box("trim_teal", (1.0, .6, 2.1), (x, 2.2, .08), .04, seg=2)
        k.box("glow_cool", (.84, .03, 1.75), (x, 1.9, .3), .01)
        for l in range(4):
            for q in range(6):
                k.cyl(cols[(l + q // 2 + i) % 8], .045, .24, (x - .33 + q * .13, 1.84, .36 + l * .42), 7)
    for yy in (-3.4, -.6, 1.6):
        for x in (-3.6, 0, 3.6):
            k.box("glow_cool", (2.2, .22, .05), (x, yy, 3.42), .015)
    k.span("wall_white", x0 + .1, x1 - .1, -4.5, 3.1, 3.47, 3.55, .01)
    sign(k, "sign_promo", .6, .8, 5.0, y + .06, 1.1, frame="trim_red", t=.02)
    sign(k, "sign_promo", .6, .8, 1.5, y + .06, 1.1, frame="trim_red", t=.02)
    # Tiang papan nama di trotoar toko.
    k.bar("metal_grey", (6.6, -4.4, 0), (6.6, -4.4, 5.6), .07)
    with k.at(6.6, -4.45, 4.0):
        k.box("trim_red", (1.35, .3, 1.98), (0, 0, 0), .06, seg=2)
        for s in (-1, 1):
            V = [(-.6 * s, .157 * -s, .08), (.6 * s, .157 * -s, .08), (.6 * s, .157 * -s, 1.88), (-.6 * s, .157 * -s, 1.88)]
            k.quad("sign_minimarket_pole", V)


def flyover(k, L=30.0):
    """Ruas jalan layang beton sepanjang Y; dek di 8 m, satu pilar T di tengah ruas."""
    h = L / 2
    prof = [(-4.6, 8.9), (-4.6, 9.7), (-4.35, 9.7), (-4.3, 9.0), (4.3, 9.0), (4.35, 9.7), (4.6, 9.7), (4.6, 8.9), (3.2, 8.45), (2.2, 7.5), (-2.2, 7.5), (-3.2, 8.45)]
    with k.at(rz=math.pi / 2):
        k.extrude("concrete", prof, -h, h, 0)
        k.extrude("asphalt", [(-4.3, 8.98), (4.3, 8.98), (4.3, 9.02), (-4.3, 9.02)], -h, h, 0)
        k.extrude("concrete_light", [(-4.7, 9.68), (-4.28, 9.68), (-4.28, 9.82), (-4.7, 9.82)], -h, h, .03)
        k.extrude("concrete_light", [(4.28, 9.68), (4.7, 9.68), (4.7, 9.82), (4.28, 9.82)], -h, h, .03)
    for i in range(6):
        y = -h + 2.5 + i * 5
        k.box("road_paint", (.14, 2.4, .012), (0, y, 9.02), .003)
    # Pilar: kaki persegi membulat melebar ke kepala.
    k.box("concrete", (2.3, 1.9, 5.4), (0, 0, 0), .2, seg=2)
    k.box("concrete_light", (2.9, 2.5, .5), (0, 0, 0), .1, seg=2)
    for q in range(4):
        k.box("concrete", (2.5 + q * .75, 1.95, .55), (0, 0, 5.3 + q * .53), .12, seg=2)
    k.box("concrete_dark", (4.0, 1.7, .16), (0, 0, 7.38), .03)
    # Belang kuning hitam di kaki, dan cat warga di atasnya.
    for i in range(4):
        k.box("road_yellow" if i % 2 == 0 else "ink", (2.36, 1.96, .22), (0, 0, .5 + i * .22), .22, seg=2)
    for s in (-1, 1):
        for y in (-7.5, 7.5):
            k.tube("metal_grey", [(s * 4.45, y, 9.7), (s * 4.45, y, 12.6), (s * 3.9, y, 13.2), (s * 2.6, y, 13.3)], .06, 7, True)
            k.box("metal_white", (.7, .22, .09), (s * 2.4, y, 13.24), .035, seg=2)
            k.box("glow_warm", (.55, .16, .03), (s * 2.4, y, 13.22), .01)
        k.box("concrete_dark", (.05, .06, 1.2), (s * 4.62, 0, 8.5), .01)
    k.box("concrete_dark", (9.0, .08, .04), (0, h - .06, 9.0), .008)


def gantry(k):
    """Rambu besar melintang jalan raya."""
    for x in (-6.6, 6.6):
        k.cyl("metal_grey", .13, 6.6, (x, 0, 0), 12)
        k.box("concrete", (.6, .6, .35), (x, 0, -.05), .05, seg=2)
    for z in (5.6, 6.4):
        k.bar("metal_grey", (-6.6, 0, z), (6.6, 0, z), .06)
    for i in range(11):
        k.bar("metal_grey", (-6 + i * 1.1, 0, 5.6), (-5.4 + i * 1.1, 0, 6.4), .025)
    sign(k, "sign_flyover", 4.2, 4.2 * 220 / 900, -2.6, -.12, 5.5, frame="metal_white")


def ground_base(k):
    """Tanah dasar di bawah semuanya, supaya tidak pernah ada lubang ke langit."""
    k.span("ground", -330, 330, -330, 330, -.6, -.4, 0)


ALL = ["gang_ground", "gang_branch", "field", "road_main", "road_crossing", "halte", "ruko_a", "ruko_b", "ruko_c",
       "minimarket", "flyover", "gantry", "ground_base"]


def build(name):
    k = Kit(name, sum(map(ord, name)))
    globals()[name](k)
    return finish(k)


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ALL
    for n in names:
        clay.reset()
        build(n)
