"""Barang pegangan. Origin = titik genggam, dan tulang tangan menunjuk -Z.

Jadi waktu lengan menggantung, tas dan koper tegak lurus begitu saja. Waktu lengan
bawah terangkat ke depan, muka -Y barang yang jadi menghadap ke atas; karena itu
piring, mangkok, gelas, dan payung "atas"-nya diarahkan ke -Y lewat `hold`. Untuk
menaruhnya di meja, pakai `rest` di index.json.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403

FRONT, BACK, UP = (0, -1, 0), (0, 1, 0), (0, 0, 1)


def hold(parts, name, shift=(0, 0, 0)):
    """Benda dimodelkan tegak (Z atas), lalu direbahkan supaya atasnya jadi -Y."""
    ob = node(parts, name)
    ob.data.transform(Matrix.Rotation(rad(90), 4, "X") @ Matrix.Translation(V(shift)))
    return ob


def flip(ob):
    """Bagian atas benda ke ujung jari (-Z), mukanya tetap -Y."""
    ob.data.transform(Matrix.Rotation(rad(180), 4, "Y"))
    return ob


def ceramic():
    return mat("ceramic", "white", .35)


def hp():
    """Layar node `screen`, UV penuh 0..1, jadi runtime bisa ganti gambarnya.

    Digambar dulu 9,8 x 19 cm lalu dikecilkan: segede itu tangan chunky ini tidak
    sampai melingkarinya, jadi kelihatan ditempel, bukan dipegang.
    """
    case = plate("case", rrect(.098, .192, .020, 5), .017, mat("phone_case", "#C0573F", .6), .005, (0, -.0085, 0))
    P = [case, plate("bezel", rrect(.090, .184, .016, 5), .003, mat("phone_glass", "#2F2A2C", .25), .0012, (0, -.0178, 0)),
         plate("bump", rrect(.036, .046, .012, 4), .006, mat("phone_glass", "#2F2A2C", .25), .002, (.022, .0025, .066))]
    for z in (.056, .076):
        P.append(turn("lens", [(0, 0), (.010, 0), (.0095, .003), (0, .003)], metal(), (.022, .0045, z), .001, 16, (rad(-90), 0, 0)))
    P.append(box("button", (.003, .006, .030), (.0495, -.0085, .030), mat("phone_glass", "#2F2A2C", .25), .001, 1))
    small = Matrix.Scale(.86, 4)
    flip(node(P, "body")).data.transform(small)
    # UV dihitung sebelum dibalik, jadi gambar tetap tegak terhadap ponselnya.
    flip(node([panel("screen", None, (0, -.0194, 0), FRONT, rrect(.083, .176, .012, 5), screen("hp"), lift=.0006, sink=.0004)], "screen")).data.transform(small)


def plate_dish(r):
    return turn("dish", [(0, 0), (r * .55, 0), (r * .62, .006), (r * .97, .022), (r, .026), (r * .96, .028), (r * .62, .013), (0, .011)], ceramic(), r=.004, seg=32)


def piring_nasi():
    d = plate_dish(.135)
    P = [d, torus("rim", .124, .0022, mat("ceramic_line", "#5E8CA3", .4), (0, 0, .0262), seg=32, tube_seg=4)]
    rice = mat("rice", "#F6EEDC", .95)
    m = sculpt("rice", [blob("a", (.115, .105, .085), (-.025, .012, .030), None), blob("b", (.07, .07, .04), (.018, -.012, .024), None), blob("c", (.06, .06, .045), (-.05, -.025, .024), None)], rice, .006, 4, 700)
    P.append(m)
    t = bvh(m)
    for i in range(75):  # butir-butir nasi, posisinya acak tapi benihnya tetap
        n = V((random.gauss(0, 1), random.gauss(0, 1), abs(random.gauss(0, 1)) + .15)).normalized()
        q, _ = hit(t, V((-.025, .008, .026)), n)
        a, b = random.uniform(0, 6), random.uniform(-.5, .5)
        d = V((math.cos(a), math.sin(a), b)) * .0045
        P.append(limb("grain", [q - d, q + d], .0032, rice, 5, 1))
    # Telur ceplok, tempe orek, timun, sambal: menu wajib tanggal tua.
    wh = sculpt("egg", [blob("e", (.088, .080, .014), (.045, .042, .032), None), blob("e", (.05, .05, .012), (.075, .022, .029), None), blob("e", (.05, .045, .012), (.022, .062, .036), None)], mat("egg_white", "#FBF4E4", .5), .005, 3, 420)
    P += [wh, blob("yolk", (.036, .036, .022), (.048, .042, .041), mat("egg_yolk", "#EBA93C", .35), 2)]
    for i, (x, y, r) in enumerate(((.050, -.050, .3), (.076, -.030, .9), (.028, -.068, -.2))):
        P.append(box("tempe", (.036, .024, .012), (x, y, .016 + .006 * (i == 1)), mat("food_crisp", "#BD7430", .9), .004, 2, (rad(10 * i), 0, r)))
    cu, cp = mat("leaf_cucumber", "#7FA35B", .7), mat("cucumber", "#D5E2B4", .7)
    for i in range(3):
        o = [turn("skin", [(0, 0), (.0175, 0), (.0175, .005), (0, .005)], cu, r=.001, seg=16), turn("flesh", [(0, 0), (.0145, 0), (.0145, .0063), (0, .0063)], cp, r=.001, seg=16)]
        P.append(place(clay.join(o, "cucumber"), (-.085 + .012 * i, -.052 - .015 * i, .018 + .003 * i), (rad(20), rad(-18), 0)))
    P.append(blob("sambal", (.038, .032, .020), (-.012, -.066, .020), mat("sambal", "#A93C2B", .45), 2))
    hold(P, "piring_nasi", (0, -.05, .012))


def sendok():
    """Sendok makan, cekungannya menghadap -Y, ujungnya ke -Z."""
    M = metal("metal_spoon", "#C4C2BA", .3)
    bm = bmesh.new()
    rings = []
    for k in range(7):  # cekungan telur: setengah elipsoid yang ditebalkan
        s = k / 6
        rings.append([bm.verts.new((.0235 * s * math.cos(TAU * i / 20) * (1 - .10 * math.sin(TAU * i / 20) * -1), -.108 + .034 * s * math.sin(TAU * i / 20), -.0105 * (1 - s * s))) for i in range(20)] if k else [bm.verts.new((0, -.108, -.0105))])
    for a, b in zip(rings, rings[1:]):
        for i in range(20):
            q = list(dict.fromkeys((a[i % len(a)], a[(i + 1) % len(a)], b[(i + 1) % 20], b[i])))
            bm.faces.new(q)
    bowl = finish("bowl", bm, M, 0)
    so = bowl.modifiers.new("s", "SOLIDIFY")
    so.thickness, so.offset = .0028, 0
    P = [clay.to_mesh(bowl), limb("neck", [(0, -.076, -.0005), (0, -.055, .0045), (0, -.02, .006), (0, .035, .003), (0, .066, .0)], [.0042, .0036, .0042, .0062, .0072], M, 10, 4, flat=.45)]
    hold(P, "sendok")


def mangkok_bakso():
    b = turn("bowl", [(0, 0), (.044, 0), (.044, .010), (.060, .016), (.096, .062), (.102, .082), (.097, .083), (.088, .062), (.05, .022), (0, .020)], ceramic(), r=.004, seg=32)
    P = [b, torus("line", .0985, .0028, mat("ceramic_line", "#B5483A", .4), (0, 0, .071), seg=32, tube_seg=5),
         turn("soup", [(0, 0), (.091, 0), (.091, .002), (0, .003)], mat("broth", "#C9925A", .2), (0, 0, .064), .0005, 28)]
    ball, no, gr = mat("food_ball", "#A98873", .75), mat("noodle", "#EBC765", .7), mat("leaf_celery", "#86A85A", .8)
    for x, y, d in ((-.030, -.020, .044), (.024, -.036, .040), (.040, .012, .042), (-.008, .012, .056)):
        P.append(blob("ball", (d, d, d * .92), (x, y, .072), ball, 2))
    for i in range(7):
        a = 1.7 + i * .30
        P.append(limb("mie", [(.075 * math.cos(a), .075 * math.sin(a), .066), (.055 * math.cos(a + .5), .055 * math.sin(a + .5), .076 + .002 * (i % 3)), (.040 * math.cos(a + 1.1), .050 * math.sin(a + 1.1), .066)], .0034, no, 6, 3))
    for i in range(7):
        a = i * 2.4
        P.append(leaf("celery", (.05 * math.cos(a) * (i % 3) / 2, .05 * math.sin(a) * (i % 3) / 2 - .01, .078 + .012 * (i % 3 == 0)), (math.cos(a * 2), math.sin(a * 2), .3), .022, .014, gr, .4, segs=3))
    P.append(blob("fried", (.016, .012, .006), (.005, -.055, .070), mat("food_crisp", "#BD7430", .9), 1))
    hold(P, "mangkok_bakso", (0, -.05, 0))


def gelas_teh():
    """Es teh gelas besar bergagang. Digenggam di badan gelasnya."""
    g = mat("glass_cup", "#DCEBE6", .1, alpha=.32)
    P = [turn("glass", [(0, 0), (.034, 0), (.037, .006), (.042, .118), (.0405, .1195), (.039, .117), (.034, .010), (0, .009)], g, r=.002, seg=28),
         turn("tea", [(0, .010), (.0335, .010), (.0378, .098), (0, .099)], mat("tea", "#B8672F", .2), r=.002, seg=24)]
    ice = mat("glass_ice", "#F0F2E8", .15, alpha=.7)
    for i, (x, y) in enumerate(((-.012, -.010), (.014, .004), (-.006, .016))):
        P.append(box("ice", (.020, .020, .020), (x, y, .088 + .004 * i), ice, .004, 2, (.4 * i, .3, i)))
    P += [limb("handle", [(.040, 0, .095), (.066, 0, .092), (.071, 0, .060), (.060, 0, .028), (.038, 0, .024)], .0062, g, 10, 4), limb("straw", [(-.012, .012, .014), (.012, -.016, .160)], .0042, mat("straw", "red", .5), 8, 1)]
    hold(P, "gelas_teh", (0, 0, -.058))


def plastik_belanja():
    m = mat("plastic_white", "white", .5)
    P = []
    b = sculpt("bag", [box("a", (.235, .125, .235), (0, 0, -.365), None, .045, 3), blob("b", (.25, .15, .17), (0, 0, -.300), None), blob("c", (.15, .14, .12), (.045, -.012, -.325), None), blob("d", (.12, .13, .10), (-.06, .0, -.315), None)], m, .010, 5, 1500)
    P.append(b)
    for s in (1, -1):  # telinga kresek ketemu di genggaman
        P.append(limb("ear", [(s * .092, 0, -.165), (s * .082, 0, -.115), (s * .045, 0, -.045), (0, 0, -.002)], [.034, .026, .014, .011], m, 12, 4, flat=.55))
    P.append(sign("logo", (0, -.08, -.255), FRONT, .135, .135, "serba_dekat", .016, on=b, lift=.003, rings=5))
    g1, g2 = mat("leaf_mid", "#7FA35B", .8), mat("leaf_dark", "#5F8549", .8)
    for i in range(7):  # kangkung nongol
        a = i * 2.4
        P.append(limb("stem", [(-.03 + .012 * math.cos(a), .012 * math.sin(a), -.19), (-.035 + .03 * math.cos(a), .02 * math.sin(a), -.115 + .012 * (i % 3))], .0035, g1, 5, 1))
        P.append(leaf("kangkung", (-.035 + .03 * math.cos(a), .02 * math.sin(a), -.118 + .012 * (i % 3)), (math.cos(a) * .7, math.sin(a) * .7, 1), .070, .030, (g1, g2)[i % 2], .8, segs=4))
    P += [limb("bottle", [(.055, .012, -.22), (.058, .012, -.135)], .021, mat("sauce_bottle", "#B5483A", .45), 12, 1), limb("cap", [(.058, .012, -.130), (.0585, .012, -.108)], .012, mat("cap_white", "cream", .6), 10, 1),
          limb("snack", [(.012, .02, -.21), (.014, .025, -.135)], .026, mat("snack", "mustard", .6), 10, 1, flat=.4)]
    node(P, "plastik_belanja")


def payung():
    """Batangnya searah -Y: begitu lengan bawah terangkat ke depan, payungnya tegak.

    Batangnya sengaja panjang. Kepala tokohnya besar, jadi dengan payung ukuran biasa
    kepalannya terpaksa naik ke samping pipi supaya kanopi lewat di atas rambut.
    """
    R_, C, M, W = mat("cloth_umbrella", "#B5483A", .8), mat("cloth_umbrella_b", "cream", .8), metal(), mat("wood_light", "#C08A56", .7)
    n, r, z = 8, .62, .87
    P = [limb("shaft", [(0, 0, -.03), (0, 0, z + .185)], .0085, M, 8, 1), limb("grip", [(0, 0, .055), (0, 0, -.055), (0, -.012, -.092), (0, -.040, -.108), (0, -.066, -.092), (0, -.070, -.066)], .0115, W, 12, 4), limb("tip", [(0, 0, z + .17), (0, 0, z + .225)], [.012, .005], W, 8, 1)]
    prof = lambda t: (r * math.sin(t * rad(74)) / math.sin(rad(74)), z + .175 * (math.cos(t * rad(74)) - math.cos(rad(74))) / (1 - math.cos(rad(74))))  # noqa: E731
    for g in range(n):
        for s_in in (0, 1):  # dua lapis tipis supaya dari bawah pun ada warnanya
            bm = bmesh.new()
            grid = []
            for i in range(6):
                q, h = prof(i / 5)
                row = []
                for j in range(6):
                    a = TAU * (g + j / 5) / n
                    puff = math.sin(math.pi * j / 5) * i / 5
                    qq = q * (1 - .055 * puff) - .003 * s_in
                    row.append(bm.verts.new((qq * math.cos(a), qq * math.sin(a), h + .022 * puff - .005 * s_in)))
                grid.append(row)
            for a, b in zip(grid, grid[1:]):
                for j in range(5):
                    f = bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
                    if s_in:
                        f.normal_flip()
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
            P.append(clay._object("gore", bm, C if g % 2 else R_))
    for g in range(n):
        a = TAU * g / n
        o = V((math.cos(a), math.sin(a), 0))
        P += [limb("rib", [o * prof(t)[0] + V((0, 0, prof(t)[1] - .008)) for t in (0, .33, .66, 1)], .0032, M, 5, 1), limb("stay", [V((0, 0, z - .10)) + o * .012, o * r * .52 + V((0, 0, prof(.52)[1] - .010))], .0030, M, 5, 1),
              blob("bead", (.014, .014, .014), o * (r + .002) + V((0, 0, z - .003)), W, 1)]
    P.append(limb("runner", [(0, 0, z - .125), (0, 0, z - .085)], .016, W, 10, 1))
    hold(P, "payung")


def paket():
    """Kardus KILATKU, dibawa dua tangan. Origin di tengah alasnya."""
    P = [box("box", (.30, .22, .19), (0, 0, 0), mat("cardboard", "#C79A66", .95), .010, 2)]
    T = mat("tape", "#E7C98F", .5)
    P += [box("tape", (.302, .042, .1915), (0, 0, -.0005), T, .008, 1), sign("label", (.055, -.111, .10), FRONT, .145, .10, "paket_label", .006), sign("logo", (.078, .068, .1905), UP, .085, .060, "kilatku", .008, up=(0, 1, 0), lift=.001)]
    ink = mat("print", "#8A5648", .9)
    for x in (-.105, -.075):  # tanda jangan dibalik
        P.append(plate("arrow", [(-.004, 0), (.004, 0), (.004, .028), (.011, .028), (0, .043), (-.011, .028), (-.004, .028)], .002, ink, .0004, (x, -.1108, .055)))
    node(P, "paket")


def helmet(shell_c, trim_c, livery):
    """Helm separuh muka buat kepala selebar 0,50 m. Origin di tengah kepala."""
    S, T = mat("paint_helmet", shell_c, .4), mat("rubber_trim", trim_c, .8)
    outer = blob("shell", (.612, .600, .600), (0, .012, .022), S, 4)
    outer = cut(outer, blob("in", (.545, .535, .545), (0, .012, .015), mat("helmet_foam", "#51494A", .95), 3))
    # Potongan bawah miring naik ke depan, muka terbuka lebar.
    cutter = box("c", (1.2, 1.2, .6), (0, 0, -.6), T, 0)
    bend(cutter, lambda c: V((c.x, c.y, c.z - .115 - .10 * c.y)))
    outer = cut(outer, cutter)
    outer = cut(outer, box("face", (.480, .5, .56), (0, -.33, -.46), T, .10, 4))
    t = bvh(outer)
    P = [outer]
    # Karet pinggiran di bukaan muka.
    pts = [(-.243, -.135), (-.240, -.02), (-.215, .055), (-.12, .092), (0, .097), (.12, .092), (.215, .055), (.240, -.02), (.243, -.135)]
    P.append(limb("trim", [hit(t, V((x * 1.02, -.12, z + .004)), V((x * 1.6, -1, .06)).normalized())[0] for x, z in pts], .0125, T, 8, 3))
    for s in (1, -1):
        P += [panel("pivot", t, (s * .3, -.03, .055), (s, -.1, 0), ellipse(.060, .060, 18), T, lift=.012, rings=2), limb("strap", [(s * .262, -.02, -.10), (s * .235, -.05, -.20), (s * .12, -.085, -.272), (0, -.095, -.285)], .0095, T, 7, 3, flat=.5)]
    # Kaca digeser ke atas, jadi muka karakternya tidak ketutup.
    bm = bmesh.new()
    rows = []
    for i in range(6):
        el = rad(26 + 38 * i / 5)
        rows.append([bm.verts.new((.322 * math.cos(el) * math.sin(az), .012 - .317 * math.cos(el) * math.cos(az), .022 + .317 * math.sin(el))) for az in (rad(-80 + 160 * j / 16) for j in range(17))])
    for a, b in zip(rows, rows[1:]):
        for j in range(16):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    vis = clay._object("visor", bm, mat("glass_visor", "#8FA9AE", .12, alpha=.5))
    P.append(vis)
    edge = [V((.322 * math.cos(rad(26)) * math.sin(rad(a)), .012 - .317 * math.cos(rad(26)) * math.cos(rad(a)), .022 + .317 * math.sin(rad(26)))) for a in range(-80, 81, 16)]
    P.append(limb("visor_edge", edge, .0055, T, 6, 2))
    for s in (1, -1):
        P.append(limb("visor_arm", [edge[-1 if s > 0 else 0], V((s * .318, -.045, .06))], .014, T, 7, 1, flat=.5))
    if livery:
        P.append(panel("stripe", t, (0, .05, .35), (0, .1, 1), rrect(.085, .40, .03, 4), mat("paint_cream", "cream", .5), up=(0, -1, 0), lift=.004, rings=6))
        for s in (1, -1):
            P.append(sign("logo", (s * .3, .115, .065), (s, .35, .1), .175, .085, "gasin", .012, on=t, lift=.004))
        P.append(sign("logo_b", (0, .3, .10), BACK, .24, .115, "gasin", .014, on=t, lift=.004, rings=4))
    else:
        for x in (-.052, .052):
            P.append(panel("stripe", t, (x, .05, .35), (x * .6, .1, 1), rrect(.030, .44, .014, 4), mat("paint_cream", "cream", .5), up=(0, -1, 0), lift=.004, rings=6))
    return P


def helm():
    node(helmet("#4E7F8C", "#453D3E", False), "helm")


def helm_ojol():
    node(helmet("#E0A63A", "#55394F", True), "helm_ojol")


def tas_kurir():
    """Tas boks KILATKU. Digantung di gagang atas; sisi tali (-Y) menempel punggung."""
    O, C, D = mat("cloth_courier", "orange", .85), mat("cloth_courier_b", "cream", .85), dark()
    P = [box("bag", (.40, .29, .39), (0, .02, -.445), O, .035, 3), box("lid", (.412, .302, .072), (0, .02, -.122), C, .028, 3)]
    z = -.10
    P += [limb("zip", [(x, y + .02, z - .026) for x, y in fillet([(-.199, -.144), (.199, -.144), (.199, .144), (-.199, .144)], .035, 3, True) + [(-.199, -.10)]], .0055, D, 6, 1),
          limb("handle", [(-.075, .02, -.055), (-.065, .02, -.012), (0, .02, 0), (.065, .02, -.012), (.075, .02, -.055)], [.013, .014, .017, .014, .013], D, 10, 4, flat=1)]
    P += [sign("logo", (0, .165, -.285), BACK, .245, .245, "kilatku", .03, lift=.004), box("strip", (.406, .296, .026), (0, .02, -.422), mat("reflective", "#E9E3CF", .3), .006, 1)]
    for s in (1, -1):
        P += [sign("logo_s", (s * .20, .02, -.285), (s, 0, 0), .19, .19, "kilatku", .025, lift=.003),
              limb("strap", [(s * .095, -.128, -.135), (s * .105, -.185, -.165), (s * .110, -.205, -.26), (s * .115, -.175, -.36), (s * .120, -.128, -.405)], .021, D, 8, 4, flat=.4),
              box("buckle", (.038, .016, .03), (s * .1145, -.187, -.345), C, .005, 1)]
    ob = node(P, "tas_kurir")
    ob.data.transform(Matrix.Translation((0, -.02, 0)))


def buku_utang():
    """Terbuka. Isi menghadap -Y, sampulnya ke +Y, bagian atas ke ujung jari."""
    w, h, ang = .150, .205, rad(13)
    P = []
    def sheet(name, m, off, y0, side_, flip_u=False, nseg=8, scale=1.0, curve=.012):
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new("UVMap")
        cols = []
        for i in range(nseg + 1):
            t = i / nseg
            x = t * w * scale
            y = -x * math.sin(ang) - curve * math.sin(math.pi * min(1, t * 1.25)) * (1 if t * 1.25 < 1 else 0) + y0
            cols.append([(bm.verts.new((side_ * x * math.cos(ang), y, zz * scale)), t, k) for k, zz in ((0, -h / 2), (1, h / 2))])
        for a, b in zip(cols, cols[1:]):
            f = bm.faces.new((a[0][0], b[0][0], b[1][0], a[1][0]))
            for lp in f.loops:
                _, t, k = next(c for c in (*a, *b) if c[0] is lp.vert or c[0] == lp.vert)
                u = .5 + side_ * t * .5
                lp[uvl].uv = (1 - u if flip_u else u, k)
        bm.normal_update()
        want = 1 if flip_u else -1
        if sum(f.normal.y for f in bm.faces) * want < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        ob = clay._object(name, bm, m)
        if off:
            so = ob.modifiers.new("s", "SOLIDIFY")
            so.thickness, so.offset = off, -1
            ob = clay.to_mesh(ob)
        return ob
    for s in (1, -1):
        P += [sheet("cover", label("buku_sampul", .8), .005, .0, s, True, curve=0), sheet("block", mat("paper", "#EADBBD", .95), .009, -.0095, s, scale=.955), sheet("page", label("buku_isi", .95), 0, -.0102, s, scale=.95)]
    P.append(limb("spine", [(0, 0, -h / 2), (0, 0, h / 2)], .006, mat("book_spine", "#8E382D", .8), 8, 1))
    P.append(limb("ribbon", [(0, -.004, 0), (.0, -.004, -h * .47), (.010, -.006, -h * .60), (.004, -.004, -h * .70)], .0035, mat("ribbon", "mustard", .8), 6, 3, flat=.4))
    flip(node(P, "buku_utang"))


def wajan():
    """Wajan bergagang, digenggam di gagangnya, badan wajan menjauh ke -Z."""
    I, W, y = mat("metal_wok", "#5E5759", .5, .35), mat("wood", "wood", .85), -.285
    P = [turn("pan", [(0, 0), (.055, 0), (.115, .018), (.158, .058), (.164, .060), (.162, .066), (.152, .062), (.110, .026), (.05, .009), (0, .008)], I, (0, y, -.030), .006, 36),
         limb("neck", [(0, y + .155, .024), (0, y + .195, .024), (0, -.055, .006)], [.013, .011, .012], I, 10, 3), limb("handle", [(0, -.065, .005), (0, 0, 0), (0, .075, -.004)], [.0165, .020, .0185], W, 12, 3), torus("eye", .010, .0035, metal(), (0, .102, -.006), (0, 0, 0), 12, 5)]
    for a in (rad(80), rad(100)):
        P.append(blob("rivet", (.012, .012, .008), (.150 * math.cos(a), y + .150 * math.sin(a), .031), metal(), 1))
    hold(P, "wajan")


def spatula():
    M, W = metal(), mat("wood", "wood", .85)
    head = [(-.034, 0), (.034, 0), (.041, .072), (.030, .088), (-.030, .088), (-.041, .072)]
    b = plate("blade", fillet(head, .012, 3, True), .0045, M, .0015)
    for x in (-.018, 0, .018):
        b = cut(b, box("slot", (.0075, .05, .044), (x, 0, .020), M, .0035, 2))
    place(b, rot=(rad(90), 0, 0))  # bilah rebah, ujungnya ke -Y
    b = place(b, (0, -.180, -.022), (rad(-9), 0, 0))
    P = [b, limb("neck", [(0, -.205, -.020), (0, -.178, -.013), (0, -.14, .002), (0, -.05, .002)], [.0060, .0065, .0055, .0060], M, 9, 3), limb("handle", [(0, -.058, .002), (0, 0, 0), (0, .068, 0)], [.0115, .0155, .0135], W, 12, 3), torus("eye", .008, .003, M, (0, .088, 0), (0, 0, 0), 12, 5)]
    hold(P, "spatula")


def gitar():
    """Digenggam di leher; badan gitarnya menggantung ke bawah."""
    B, F, D = mat("wood_guitar", "#B9743C", .4), mat("wood_top", "#DDAA66", .45), mat("wood_dark", "#5F4030", .6)
    zc = -.44
    half = [(.0, -.215), (.095, -.205), (.158, -.135), (.155, -.055), (.108, .015), (.112, .075), (.118, .125), (.080, .180), (.0, .198)]
    out = catmull([(-x, z, 0) for x, z in half[::-1]][:-1] + [(x, z, 0) for x, z in half], 4)
    out = [(x, z) for x, z, _ in out][:-1]
    P = [plate("body", out, .098, B, .016, (0, 0, zc), res=2), plate("top", [(x * .955, z * .957) for x, z in out], .012, F, .003, (0, -.046, zc)),
         plate("hole", ellipse(.092, .092, 24), .003, mat("dark", "#51494A", .8), .001, (0, -.0525, zc + .055)), torus("rosette", .051, .0035, D, (0, -.0523, zc + .055), (rad(90), 0, 0), 28, 5),
         box("bridge", (.105, .012, .022), (0, -.056, zc - .105), D, .004, 2), box("neck", (.050, .026, .47), (0, -.022, -.245), B, .010, 3), box("fret", (.052, .008, .52), (0, -.039, -.290), D, .003, 1)]
    for i in range(10):
        P.append(box("bar", (.050, .003, .004), (0, -.0436, .205 - i * .040 + i * i * .0008), metal(), .001, 1))
    for z in (.085, .012, -.055):
        P.append(blob("dot", (.010, .004, .010), (0, -.0432, z), mat("inlay", "cream", .5), 1))
    P.append(plate("head", fillet([(-.026, 0), (.026, 0), (.040, .035), (.036, .125), (-.036, .125), (-.040, .035)], .015, 3, True), .022, B, .005, (0, -.020, .222)))
    for i in range(3):
        for s in (1, -1):
            z = .258 + i * .032
            P += [limb("peg", [(s * .034, -.020, z), (s * .055, -.020, z)], .004, metal(), 6, 1), blob("knob", (.018, .012, .016), (s * .061, -.020, z), mat("inlay", "cream", .5), 1)]
    for i in range(6):
        x = -.0175 + i * .007
        P.append(limb("string", [(x * 1.35, -.066, zc - .094), (x, -.047, .222), (x * 1.6, -.034, .258 + .032 * min(i, 5 - i))], .0011, mat("metal_string", "#D8D2C2", .35, .5), 3, 1, cap=False))
    ob = node(P, "gitar")
    ob.data.transform(Matrix.Translation((0, .022, 0)))


def koper():
    """Koper kulit tua Bapak, bersabuk dua. Origin di gagang atas."""
    L, D, B = mat("leather", "#A56B42", .75), mat("leather_dark", "#6E4730", .75), mat("brass", "#C9A35B", .4, .4)
    P = [box("case", (.50, .185, .36), (0, 0, -.420), L, .040, 4), limb("seam", [(x, 0, z - .24) for x, z in rrect(.502, .362, .045, 5) + [(-.206, -.181)]], .0060, D, 6, 1)]
    for sx in (1, -1):
        P += [box("belt", (.042, .198, .374), (sx * .135, 0, -.427), D, .012, 2), box("buckle", (.056, .012, .044), (sx * .135, -.100, -.215), B, .006, 2), box("pin", (.030, .016, .020), (sx * .135, -.101, -.203), D, .004, 1)]
        for sy in (1, -1):
            for z in (-.4245, -.1165):
                P.append(box("corner", (.080, .056, .061), (sx * .2145, sy * .0690, z), D, .026, 3))
        P.append(torus("ring", .015, .0048, B, (sx * .072, 0, -.050), (rad(90), 0, 0), 14, 6))
    P.append(limb("handle", [(-.072, 0, -.036), (-.056, 0, -.006), (0, 0, 0), (.056, 0, -.006), (.072, 0, -.036)], [.0105, .014, .0165, .014, .0105], D, 12, 4))
    # Tempelan kenangan, tanpa tulisan.
    P += [sign_flat("sticker", (-.02, -.0935, -.30), ellipse(.085, .085, 22), "teal"), sign_flat("sticker2", (-.02, -.0955, -.31), fillet([(-.033, -.018), (.033, -.018), (.012, .024), (0, .008), (-.012, .018)], .003, 2, True), "cream"),
          sign_flat("sticker3", (.045, -.0935, -.20), rrect(.075, .045, .008, 3), "mustard")]
    node(P, "koper")


def sign_flat(name, at, outline, color):
    return panel(name, None, at, FRONT, outline, mat(f"sticker_{color}", color, .7), lift=.001, sink=.001)


def laptop():
    """Terbuka di meja, layarnya node `screen`. Origin di tengah alas."""
    G, D = mat("metal_laptop", "#A9ABA8", .45, .4), dark()
    P = [box("base", (.350, .240, .017), (0, 0, .003), G, .007, 3), box("well", (.300, .102, .002), (0, .042, .0190), mat("laptop_well", "#8E908E", .7), .0008, 1), box("pad", (.105, .064, .0012), (0, -.068, .0197), mat("laptop_well", "#8E908E", .7), .0005, 1)]
    for r in range(4):
        n = (12, 12, 11, 10)[r]
        for i in range(n):
            P.append(box("key", (.0200, .0185, .0045), ((i - (n - 1) / 2) * .0238, .078 - r * .0225, .0205), D, .0018, 1))
    P.append(box("space", (.115, .0165, .0045), (0, -.0105, .0200), D, .0018, 1))
    for x in (-.14, .14):
        for y in (-.09, .09):
            P.append(blob("foot", (.018, .018, .008), (x, y, .004), D, 1))
    P.append(limb("hinge", [(-.11, .119, .020), (.11, .119, .020)], .008, D, 8, 1))
    node(P, "body")
    lid = [plate("lid", rrect(.350, .236, .012, 4), .009, G, .003, (0, 0, .118)), plate("bezel", rrect(.340, .226, .009, 4), .002, D, .0008, (0, -.0045, .118)), blob("cam", (.005, .002, .005), (0, -.0062, .225), mat("phone_glass", "#2F2A2C", .25), 1)]
    for o in lid:
        place(o, (0, .119, .020), (rad(-17), 0, 0))
    st = [box("mark", (.040, .002, .040), (0, .0045, .10), mat("sticker_mustard", "mustard", .7), .0008, 1), plate("st2", ellipse(.045, .045, 20), .002, mat("sticker_teal", "teal", .7), .0005, (.085, .0050, .075))]
    for o in st:
        lid.append(place(o, (0, .119, .020), (rad(-17), 0, 0)))
    node(lid, "lid", (0, .119, .020))
    sc = panel("screen", None, (0, -.0056, .117), FRONT, rrect(.322, .201, .004, 2), screen("laptop"), lift=.0008, sink=.0005)
    place(sc, (0, .119, .020), (rad(-17), 0, 0))
    node([sc], "screen", (0, .119, .020), bpy.data.objects["lid"])


PROPS = {f.__name__: f for f in (hp, piring_nasi, sendok, mangkok_bakso, gelas_teh, plastik_belanja, payung, paket, helm, helm_ojol, tas_kurir, buku_utang, wajan, spatula, gitar, koper, laptop)}
if __name__ == "__main__":
    run(PROPS)
