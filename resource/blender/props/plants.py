"""Tanaman: pot di gang, semak, dan pohon kampung.

Tajuk pohon = gumpalan clay hasil sculpt, lalu ditaburi daun tebal di permukaannya
supaya siluetnya terbaca pohon, bukan balon hijau.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403

R = random


def green(k=0):
    return mat(("leaf_mid", "leaf_dark", "leaf_light")[k], ("#7FA35B", "#5F8549", "#9DBB6A")[k], .8)


def shade():
    """Dasar tajuk, sedikit lebih gelap dari daunnya biar tidak kelihatan bolong."""
    return mat("leaf_shade", "#6E9450", .9)


def soil():
    return mat("soil", "#6B4E3B", .95)


def bark(color="#8A6748"):
    return mat("bark", color, .95)


def terracotta(R0, h, color="#C4704A", at=(0, 0, 0), name="clay_pot"):
    m = mat(name, color, .85)
    x, y, z = at
    return [turn("pot", [(0, 0), (R0 * .68, 0), (R0 * .92, h * .78), (R0 * 1.06, h * .78), (R0 * 1.08, h), (R0 * .92, h), (R0 * .88, h * .86), (0, h * .86)], m, at, R0 * .05, 26),
            turn("soil", [(0, 0), (R0 * .89, 0), (R0 * .6, h * .05), (0, h * .07)], soil(), (x, y, z + h * .85), .004, 18),
            turn("saucer", [(0, 0), (R0 * .9, 0), (R0 * 1.0, h * .09), (R0 * .9, h * .09), (R0 * .8, h * .04), (0, h * .04)], m, at, .004, 22)]


def stems(n, spread, z0, h, length, width, mats, droop=1.0, base=.03, segs=5, fold=.2, stem=.006):
    """Daun bertangkai yang menyebar dari tengah pot, putarannya sudut emas."""
    P = []
    for i in range(n):
        a, t = i * 2.4, (i + .5) / n
        out = V((math.cos(a), math.sin(a), 0))
        hh = h * (1.05 - .55 * t) * R.uniform(.92, 1.08)
        r = spread * (.25 + .75 * t)
        tip = V((0, 0, z0 + hh)) + out * r
        P.append(limb("stem", [V((0, 0, z0)) + out * base * t, V((0, 0, z0 + hh * .6)) + out * r * .4, tip], [stem, stem * .8], green(2), 5, 3, cap=False))
        P.append(leaf("leaf", tip, out + V((0, 0, .55 - .5 * t)), length * R.uniform(.85, 1.1), width, mats[i % len(mats)], droop, segs=segs, fold=fold))
    return P


def pot_a():
    """Pot terakota dengan daun besar kayak keladi."""
    P = terracotta(.17, .27)
    P += stems(13, .24, .23, .46, .30, .20, [green(0), green(1), green(0)], 1.1)
    # Tulang daun muda biar daunnya tidak polos.
    P += stems(3, .05, .23, .60, .20, .10, [green(2)], .3)
    node(P, "pot_a")


def pot_b():
    """Lidah mertua di ember cat bekas. Potnya bukan pot, namanya juga gang."""
    m = mat("paint_can", "#A9C6D3", .6)
    P = [turn("can", [(0, 0), (.15, 0), (.155, .015), (.155, .25), (.163, .262), (.155, .275), (.145, .272), (.143, .235), (0, .235)], m, (0, 0, 0), .006, 28),
         turn("soil", [(0, 0), (.144, 0), (.10, .01), (0, .015)], soil(), (0, 0, .234), .004, 18),
         limb("handle", [(.158, 0, .235), (.17, -.09, .15), (.10, -.16, .07), (0, -.185, .045), (-.10, -.16, .07), (-.17, -.09, .15), (-.158, 0, .235)], .005, metal(), 6, 3)]
    can = P[0]
    for i, (x, z, w) in enumerate(((-.05, .225, .05), (.015, .20, .045), (.07, .23, .04))):  # cat meleber
        P.append(panel("drip", can, (x, -.155, z), (x * 4, -1, 0), rrect(w, .09 - i * .014, .02, 3), mat("paint_drip", "cream", .5), lift=.004, rings=2))
    edge = mat("leaf_edge", "#CDD08A", .8)
    for i in range(11):
        a, r = i * 2.4, .025 + .008 * i
        lean = .10 + .02 * i
        h = (.52, .44, .60, .40, .50, .36, .46, .32, .42, .30, .38)[i]
        base, d = V((r * math.cos(a), r * math.sin(a), .24)), V((math.cos(a) * lean, math.sin(a) * lean, 1)).normalized()
        for w, m2, off in ((.075, edge, 0), (.052, green(1 if i % 2 else 0), 1)):
            o = plate("blade", fillet([(-w * .32, 0), (w * .32, 0), (w * .5, h * .5), (w * .12, h * (1 if not off else .95)), (-w * .12, h * (1 if not off else .95)), (-w * .5, h * .5)], .05, 2, True),
                      .012 + off * .006, m2, .004)
            tw = a * 1.7
            bend(o, lambda c: V((c.x * math.cos(tw + c.z * 1.4) - c.y * math.sin(tw + c.z * 1.4), c.x * math.sin(tw + c.z * 1.4) + c.y * math.cos(tw + c.z * 1.4), c.z)))
            q = V((0, 0, 1)).rotation_difference(d)
            bend(o, lambda c: q @ c + base)
            P.append(o)
    node(P, "pot_b")


def chili(at, h, n, fruit):
    x, y, z = at
    P = [limb("stalk", [(x, y, z), (x + .01, y, z + h * .5), (x, y + .01, z + h)], [.010, .006], green(1), 6, 2)]
    for i in range(n):
        a, t = i * 2.4, .35 + .65 * i / n
        b = V((x, y, z + h * t))
        d = V((math.cos(a), math.sin(a), .5))
        P.append(leaf("leaf", b, d, .13 * (1.15 - t * .4), .07, green(i % 2), .9, segs=4))
        if i % 3 == 0:
            p = b + d.normalized() * .035
            P.append(limb("chili", [p, p + V((0, 0, -.025)), p + V((.004, 0, -.055))], [.009, .009, .003], fruit, 7, 2))
    return P


def pot_c():
    """Tiga pot kecil berjejer di papan: cabai, kembang, sama kaktus."""
    W = mat("wood", "wood", .9)
    P = [box("plank", (.66, .20, .03), (0, 0, .10), W, .010, 2)]
    for x in (-.24, .24):
        P.append(box("brick", (.09, .19, .10), (x, 0, 0), mat("brick", "#B8674A", .95), .012, 2))
    z = .13
    for x, c in ((-.21, "#C4704A"), (0, "#E0A63A"), (.21, "#4E9A94")):
        P += terracotta(.078, .13, c, (x, 0, z), f"clay_pot_{c[1:]}")
    P += chili((-.21, 0, z + .11), .30, 12, mat("fruit_red", "red", .5))
    for i in range(9):  # kembang tapak dara
        a, r = i * 2.4, .015 + .01 * i
        tip = V((r * math.cos(a), r * math.sin(a), z + .27 - r * .6))
        P.append(limb("stalk", [(0, 0, z + .11), tip], .004, green(1), 5, 1, cap=False))
        P.append(leaf("leaf", tip - V((0, 0, .06)), (math.cos(a + 1), math.sin(a + 1), .2), .09, .05, green(i % 2), .7, segs=4))
        if i % 2 == 0:
            for k in range(5):
                b = k * TAU / 5
                P.append(blob("petal", (.030, .030, .012), tip + V((.018 * math.cos(b), .018 * math.sin(b), 0)), mat("petal", "#E39AA0", .8), 1))
            P.append(blob("core", (.016, .016, .018), tip + V((0, 0, .004)), mat("petal_core", "mustard", .8), 1))
    cac = mat("leaf_cactus", "#6F9A66", .85)
    b = loft("cactus", [(.21, 0, z + .10, .045, .045, 2), (.21, 0, z + .19, .055, .055, 2), (.21, 0, z + .28, .042, .042, 2)], cac, axis="Z", seg=16, sub=3, cap=1)
    P += [b, blob("arm", (.035, .035, .07), (.262, 0, z + .24), cac, 2), blob("bloom", (.035, .035, .025), (.21, 0, z + .325), mat("petal", "#E39AA0", .8), 2)]
    for i in range(14):
        P.append(blob("spine", (.008, .008, .008), hit(bvh(b), V((.21 + .05 * math.cos(i * 2.4), .05 * math.sin(i * 2.4), z + .15 + i * .010)), V((math.cos(i * 2.4), math.sin(i * 2.4), 0)))[0], mat("petal_core", "mustard"), 1))
    node(P, "pot_c")


def pot_gantung():
    """Origin di cantelan atas, jadi tinggal ditempel ke plafon atau kawat."""
    m = mat("clay_pot", "#F0D9B5", .85)
    z = -.52
    P = [torus("hook", .022, .005, metal(), (0, 0, -.022), (rad(90), 0, 0), 16, 6),
         turn("pot", [(0, 0), (.07, .005), (.125, .06), (.14, .14), (.148, .15), (.14, .165), (.12, .15), (0, .14)], m, (0, 0, z), .012, 26),
         turn("soil", [(0, 0), (.12, 0), (.07, .02), (0, .025)], soil(), (0, 0, z + .145), .004, 16),
         turn("belt", [(.1362, .083), (.1435, .09), (.1455, .115), (.14, .122), (.13, .10)], mat("paint_band", "roof", .8), (0, 0, z), .003, 26)]
    for i in range(3):
        a = i * TAU / 3 + .5
        P.append(limb("rope", [(.140 * math.cos(a), .140 * math.sin(a), z + .15), (0, 0, -.045)], .005, mat("rope", "#C9AE84", .95), 6, 1))
    # Sirih gading menjuntai, tiap sulur beda panjang.
    for i in range(9):
        a = i * TAU / 9 + .2 * (i % 2)
        L = (.42, .22, .52, .30, .60, .26, .46, .34, .20)[i]
        o = V((math.cos(a), math.sin(a), 0))
        pts = [V((0, 0, z + .16)) + o * .06, V((0, 0, z + .195)) + o * .145, V((0, 0, z + .10)) + o * .19, V((0, 0, z + .16 - L * .6)) + o * .18, V((0, 0, z + .16 - L)) + o * (.20 + .02 * (i % 3))]
        P.append(limb("vine", pts, .005, green(1), 5, 3, cap=False))
        line = catmull([tuple(p) for p in pts], 8)
        n = max(4, int(L / .05))
        for k in range(n):
            p = V(line[int((k + .6) / n * (len(line) - 1))])
            s = 1 if k % 2 else -1
            d = o * .8 + o.cross(V((0, 0, 1))) * s * .9 + V((0, 0, .1))
            P.append(leaf("leaf", p, d, .105 - .03 * k / n, .078 - .02 * k / n, green((k + i) % 3), .9, segs=4))
    for i in range(8):
        a = i * 2.4
        P.append(leaf("leaf", (0, 0, z + .16), (math.cos(a), math.sin(a), 1.3), .15, .09, green(i % 3), 1.0, segs=4))
    node(P, "pot_gantung")


def canopy(clumps, material, tris, voxel, name="crown"):
    return sculpt(name, [blob("c", s, p, None, 3) for p, s in clumps], material, voxel, 5, tris)


def sprinkle(ob, n, length, width, mats, droop=.8, segs=3, below=-.35, out=.35):
    """Tabur daun di permukaan tajuk: rata, tapi tetap sama tiap kali dijalankan."""
    me, P = ob.data, []
    polys = [p for p in me.polygons if p.normal.z > below]
    areas = [p.area for p in polys]
    for p in R.choices(polys, areas, k=n):
        nor = p.normal
        t = nor.cross(V((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1)))).normalized()
        P.append(leaf("leaf", p.center - nor * .02, t + nor * (out + .5 * max(0, nor.z)) + V((0, 0, -.15 * (nor.z < .5))), length * R.uniform(.8, 1.2), width * R.uniform(.85, 1.1),
                      R.choice(mats), droop, up=nor, segs=segs, fold=.22))
    return P


def pohon_mangga():
    B = bark()
    trunk = limb("trunk", [(0, 0, -.02), (.03, .02, .25), (.08, 0, .8), (.02, .02, 1.35), (.0, 0, 1.75)], [.30, .20, .155, .15, .16], B, 14, 4)
    P = [trunk]
    for i in range(5):  # akar menonjol
        a = i * TAU / 5 + .3
        P.append(limb("root", [(.12 * math.cos(a), .12 * math.sin(a), .20), (.27 * math.cos(a), .27 * math.sin(a), .05), (.42 * math.cos(a), .42 * math.sin(a), -.02)], [.08, .06, .03], B, 8, 2))
    tips = [(-1.0, -.25, 2.6), (1.0, -.15, 2.7), (.1, .95, 2.7), (-.1, -.85, 2.75), (.2, .1, 3.2)]
    for t in tips:
        t = V(t)
        P.append(limb("branch", [(0, 0, 1.45), V((t.x * .35, t.y * .35, 1.95)), t], [.12, .085, .04], B, 9, 3))
    P.append(limb("cut_branch", [(.08, -.05, 1.0), (.26, -.14, 1.18)], [.06, .05], B, 8, 1))
    P.append(blob("cut_face", (.085, .02, .085), (.27, -.145, 1.195), mat("wood_light", "#D2A878", .9), 1, (0, 0, rad(60))))
    crown = canopy([((-1.05, -.2, 2.65), (1.5, 1.45, 1.05)), ((1.05, -.1, 2.7), (1.55, 1.4, 1.1)), ((.1, .95, 2.75), (1.6, 1.35, 1.1)), ((-.05, -.90, 2.72), (1.5, 1.3, 1.05)),
                    ((.0, .0, 3.35), (1.9, 1.8, 1.25)), ((.65, .5, 3.25), (1.1, 1.1, .9)), ((-.7, .4, 3.2), (1.2, 1.2, .9)), ((0, 0, 2.75), (1.9, 1.9, .9))], shade(), 1500, .08)
    P += [crown] + sprinkle(crown, 620, .34, .14, [green(0), green(0), green(2), green(1)], .7)
    fr = [mat("fruit_green", "#A9B65A", .6), mat("fruit_ripe", "#E0A344", .6)]
    t = bvh(crown)
    for i in range(13):
        a = i * 2.4
        q, _ = hit(t, V((1.15 * math.cos(a) * (.75 + .25 * (i % 2)), 1.15 * math.sin(a), 2.45)), V((math.cos(a), math.sin(a), -.35)).normalized())
        p = q + V((0, 0, -.16))
        P += [limb("twig", [q + V((0, 0, .06)), p + V((0, 0, .05))], .008, B, 5, 1, cap=False),
              blob("mango", (.105, .095, .145), p, fr[i % 3 == 0], 2, (rad(12), rad(10 * (i % 3)), 0))]
    ground(node(P, "pohon_mangga"))


def pohon_ketapang():
    """Ketapang: dahannya bertingkat kayak payung susun, daunnya lebar."""
    B = bark("#83705C")
    P = [limb("trunk", [(0, 0, -.02), (.02, .01, .3), (-.03, 0, 1.6), (.03, .02, 3.0), (0, 0, 4.5)], [.27, .17, .14, .10, .05], B, 13, 4)]
    for i in range(4):
        a = i * TAU / 4 + .5
        P.append(limb("root", [(.1 * math.cos(a), .1 * math.sin(a), .22), (.24 * math.cos(a), .24 * math.sin(a), .05), (.38 * math.cos(a), .38 * math.sin(a), -.02)], [.07, .055, .03], B, 7, 2))
    red = mat("leaf_red", "#C4623F", .8)
    for tier, (z, r, n) in enumerate(((2.05, 1.62, 6), (2.95, 1.38, 6), (3.75, 1.02, 5), (4.45, .60, 4))):
        clumps = [((0, 0, z + .12), (r * .9, r * .9, .30))]
        for i in range(n):
            a = i * TAU / n + tier * .6
            o = V((math.cos(a), math.sin(a), 0))
            P.append(limb("branch", [(0, 0, z - .16), V((0, 0, z - .03)) + o * r * .45, V((0, 0, z + .06)) + o * r * .85], [.055, .04, .02], B, 7, 2))
            clumps.append((V((0, 0, z + .12)) + o * r * .62, (r * .95, r * .95, .34)))
        c = canopy(clumps, shade(), 520, .07, f"tier{tier}")
        P.append(c)
        k = (150, 125, 90, 50)[tier]
        P += sprinkle(c, k, .34, .19, [green(0), green(0), green(2), green(1)] * 3 + [red], .6, 3, -.2, .55)
        for i in range(n * 3):  # pinggiran daun, bikin tepi payungnya jelas
            a = i * TAU / n / 3 + .1
            o = V((math.cos(a), math.sin(a), 0))
            q, _ = hit(bvh(c), V((0, 0, z + .13)) + o * r * .8, o)
            P.append(leaf("leaf", q - o * .05, o + V((0, 0, .15)), .36, .20, green(i % 3), .7, segs=3))
    ground(node(P, "pohon_ketapang"))


def semak():
    c = canopy([((0, 0, .26), (.70, .58, .52)), ((-.30, -.04, .19), (.46, .44, .38)), ((.32, .02, .20), (.48, .44, .40)), ((.08, -.18, .20), (.50, .36, .38))], shade(), 800, .035)
    bend(c, lambda v: V((v.x, v.y, max(v.z, 0))))
    P = [c] + sprinkle(c, 330, .15, .075, [green(0), green(0), green(2), green(1)], .6, 3, -.7, .5)
    t = bvh(c)
    pink, core = mat("petal", "#E07F6E", .8), mat("petal_core", "mustard", .8)
    for i in range(9):  # kembang sepatu
        a = i * 2.4
        n = V((math.cos(a), math.sin(a) - .3, .55 + .25 * (i % 3))).normalized()
        q, _ = hit(t, V((.12 * math.cos(a), .08 * math.sin(a), .24)), n)
        u, v, _ = basis(n)
        q = q + n * .045
        for k in range(5):
            b = k * TAU / 5
            d = u * math.cos(b) + v * math.sin(b)
            P.append(leaf("petal", q, d + n * .55, .062, .05, pink, 0, up=n, segs=3, fold=-.15))
        P.append(limb("pistil", [q, q + n * .055], [.005, .008], core, 5, 1))
    ground(node(P, "semak"))


def pisang():
    stalk = mat("banana_stem", "#A9A86A", .85)
    P = [limb("stem", [(0, 0, -.02), (.02, 0, .5), (0, .01, 1.2), (.0, 0, 1.75)], [.17, .135, .115, .08], stalk, 14, 4)]
    sheath = mat("banana_sheath", "#8C7A4E", .9)
    for i in range(4):  # pelepah kering membungkus batang
        a = i * 1.9
        o = V((math.cos(a), math.sin(a), 0))
        P.append(limb("sheath", [o * .10 + V((0, 0, .04 + .22 * i)), o * .115 + V((0, 0, .32 + .24 * i)), o * .15 + V((0, 0, .56 + .24 * i))], [.055, .05, .012], sheath, 8, 3, flat=.5))
    for i in range(8):
        a = i * 2.4 + .3
        o = V((math.cos(a), math.sin(a), 0))
        up = 1.9 - .19 * i
        s = V((0, 0, 1.68)) + o * .05
        L = 1.35 - .04 * i
        # Helai lebar dari potongan-potongan sobek, ciri paling khas daun pisang.
        d, p, side = (o + V((0, 0, up))).normalized(), s.copy(), o.cross(V((0, 0, 1)))
        path = [p.copy()]
        for k in range(11):
            d = (d - V((0, 0, 1)) * (.145 + .02 * (i % 3))).normalized()
            p = p + d * L / 10
            path.append(p.copy())
        P.append(limb("rib", path[:-1], [.026, .020, .016, .012, .006], green(2), 6, 1) if False else limb("rib", path[::2], [.026, .021, .016, .012, .008, .004], green(2), 6, 2))
        g = green(i % 2)
        bm = bmesh.new()
        for sgn in (1, -1):
            cuts = {4 + i % 3, 7 + (i + 1) % 2} if sgn > 0 else {5 + i % 2, 8}
            prev = None
            for k in range(2, 12):
                t = (k - 2) / 9
                w = .21 * math.sin(math.pi * min(1, t * .90 + .10)) ** .6 if k < 11 else .01
                c = path[k]
                dd = (path[min(k + 1, 11)] - path[k - 1]).normalized()
                nn = side.cross(dd).normalized()
                e1 = c + side * sgn * w * .55 + nn * w * .16
                e2 = c + side * sgn * w * .98 + nn * w * -.02
                row = [bm.verts.new(q) for q in (c, e1, e2)]
                if prev:
                    for j in (0, 1):
                        bm.faces.new((prev[j], prev[j + 1], row[j + 1], row[j]))
                if k in cuts:  # sobek: baris baru sedikit mundur dan turun
                    row = [bm.verts.new(q) for q in (c, e1 + dd * .02 - nn * .02, e2 + dd * .055 - nn * .05)]
                prev = row
        P.append(clay._object("blade", bm, g))
    # Tandan pisang dan jantungnya.
    ban = mat("fruit_banana", "#E3BE4B", .6)
    st = [V((0, -.05, 1.68)), V((-.06, -.24, 1.78)), V((-.10, -.36, 1.58)), V((-.10, -.38, 1.12)), V((-.10, -.38, .88))]
    P.append(limb("stalk", st, [.035, .03, .024, .018, .014], stalk, 8, 4))
    for ring in range(4):
        for k in range(8):
            a = k * TAU / 8 + ring * .4
            o = V((math.cos(a), math.sin(a), 0))
            b = V((-.10, -.38, 1.50 - ring * .115))
            r = 1 - ring * .12
            P.append(limb("banana", [b + o * .02, b + o * .085 * r + V((0, 0, .015)), b + o * .125 * r + V((0, 0, .085 * r))], [.014, .025, .010], ban, 6, 2))
    P.append(loft("heart", [(-.10, -.38, .72, .012, .012, 2), (-.10, -.38, .79, .055, .055, 2), (-.10, -.38, .88, .04, .04, 2)], mat("banana_heart", "#8A4757", .7), axis="Z", seg=14, sub=3))
    # Anakan kecil di kaki pohon.
    P.append(limb("sucker", [(.26, .10, -.02), (.28, .11, .30)], [.055, .03], stalk, 9, 2))
    for i in range(4):
        a = i * 1.7
        P.append(leaf("young", (.28, .11, .28), (math.cos(a) * .45, math.sin(a) * .45, 1), .42, .13, green(i % 3), .9, segs=5))
    ground(node(P, "pisang"))


def ground(ob):
    """Pangkal batang dipotong di lantai, jangan sampai tembus ke bawah."""
    return bend(ob, lambda v: V((v.x, v.y, max(v.z, 0))))


PROPS = {f.__name__: f for f in (pot_a, pot_b, pot_c, pot_gantung, pohon_mangga, pohon_ketapang, semak, pisang)}
if __name__ == "__main__":
    run(PROPS)
