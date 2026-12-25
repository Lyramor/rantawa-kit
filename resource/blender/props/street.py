"""Perabot jalan dan warung Gang Kenari.

Yang digantung (kabel, spanduk, sangkar burung) origin-nya di titik gantungan,
sisanya di lantai tengah.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403

FRONT, BACK = (0, -1, 0), (0, 1, 0)


def concrete():
    return mat("concrete", "concrete", .95)


def wood(k=0):
    return mat(("wood", "wood_light", "wood_dark")[k], ("#9A6A42", "#C08A56", "#74503A")[k], .88)


def cable():
    return mat("cable", "#474042", .85)


def sag(a, b, drop, n=7, wob=0.0, seed=0.0):
    a, b = V(a), V(b)
    return [a.lerp(b, i / (n - 1)) - V((0, 0, drop * 4 * (i / (n - 1)) * (1 - i / (n - 1)))) +
            V((0, wob * math.sin(i * 1.9 + seed), wob * .6 * math.cos(i * 2.7 + seed))) * (0 < i < n - 1) for i in range(n)]


def tiang_listrik():
    C, M, D = concrete(), metal(), dark()
    P = [turn("pole", [(0, 0), (.17, 0), (.165, .3), (.105, 6.2), (.09, 6.24), (0, 6.24)], C, r=.02, seg=20),
         turn("foot", [(0, 0), (.27, 0), (.25, .12), (.17, .15), (0, .15)], C, r=.03, seg=20)]
    for z, w in ((5.75, 1.7), (5.15, 1.4)):
        P.append(box("arm", (w, .09, .10), (0, -.13, z), wood(2), .02, 2))
        P.append(torus("clamp", .125, .018, M, (0, 0, z + .05), seg=16, tube_seg=5))
        for x in (-w * .44, -w * .2, w * .2, w * .44):
            P.append(turn("insulator", [(0, 0), (.025, 0), (.025, .03), (.05, .04), (.03, .07), (.045, .085), (.025, .12), (0, .125)], mat("ceramic", "#E9DCC6", .4), (x, -.13, z + .10), .006, 12))
    for s in (1, -1):
        P.append(limb("brace", [(s * .55, -.13, 5.76), (0, -.12, 5.42)], .016, M, 6, 1))
    # Trafo gembul dan gulungan kabel sisa, ciri tiang di gang.
    P += [turn("trafo", [(0, 0), (.20, 0), (.22, .03), (.22, .50), (.20, .54), (0, .56)], mat("paint_trafo", "#93A3A0", .7), (0, .33, 4.25), .03, 22),
          box("trafo_arm", (.12, .25, .08), (0, .14, 4.45), M, .015, 1)]
    for i in range(6):
        a = i * TAU / 6 + .5
        P.append(box("fin", (.03, .05, .36), (.225 * math.cos(a), .33 + .225 * math.sin(a), 4.34), mat("paint_trafo", "#93A3A0", .7), .01, 1, (0, 0, a + rad(90))))
    for x in (-.09, .09):
        P.append(turn("bushing", [(0, 0), (.03, 0), (.045, .03), (.025, .05), (.04, .07), (.02, .13), (0, .13)], mat("ceramic", "#E9DCC6", .4), (x, .33, 4.80), .005, 10))
        P.append(limb("lead", [(x, .33, 4.92), (x * 1.6, .18, 5.12), (x * 2.4, -.10, 5.27)], .012, cable(), 6, 3))
    for k in range(4):
        P.append(torus("coil", .17 + .014 * k, .014, cable(), (.02 * k - .02, -.16 - .022 * k, 3.75 - .02 * k), (rad(90), rad(6 * k), 0), 20, 5))
    P.append(limb("drop", [(-.28, -.13, 5.76), (-.20, -.17, 5.0), (-.16, -.16, 4.3), (.0, -.17, 3.92)], .012, cable(), 6, 3))
    P += [box("box", (.26, .14, .36), (0, -.17, 1.45), mat("paint_box", "#B5AE9C", .7), .025, 2), box("box_door", (.20, .02, .29), (0, -.242, 1.485), mat("paint_trafo", "#93A3A0", .7), .01, 1),
          limb("conduit", [(0, -.15, 1.80), (0, -.135, 3.6)], .018, D, 7, 1)]
    pole = P[0]
    for x, z, w, h, c in ((.02, 1.12, .17, .13, "cream"), (-.03, .92, .14, .11, "mustard")):  # sisa tempelan iklan
        P.append(panel("poster", pole, (x, -.16, z), FRONT, rrect(w, h, .008, 1), mat(f"paper_{c}", c, .95), lift=.003, sink=.002))
        for k in range(3):
            P.append(panel("ink", pole, (x, -.16, z + h * (.24 - .22 * k)), FRONT, rrect(w * (.7 - .15 * (k == 2)), h * .10, .004, 1), mat("print", "#8A5648", .95), lift=.0045, rings=2, sink=.001))
    node(P, "tiang_listrik")
    for k, x in (("a", -.75), ("b", -.34), ("c", .34), ("d", .75)):
        mark(f"cable_{k}", (x, -.13, 5.96))
    mark("cable_low", (0, -.13, 5.36))


def lampu_jalan():
    m = mat("paint_pole", "#5F7F7A", .6)
    P = [turn("base", [(0, 0), (.15, 0), (.15, .05), (.10, .09), (.085, .34), (.06, .38), (0, .38)], m, r=.015, seg=20),
         limb("pole", [(0, 0, .3), (0, 0, 2.4), (0, 0, 3.55), (0, -.12, 3.98), (0, -.48, 4.14), (0, -.80, 4.12)], [.052, .047, .042, .038, .034, .032], m, 12, 4),
         limb("curl", [(0, 0, 3.25), (0, -.16, 3.45), (0, -.24, 3.72), (0, -.20, 3.98)], .014, m, 7, 4),
         torus("ring", .056, .016, m, (0, 0, 2.4), seg=16, tube_seg=6), torus("ring2", .053, .016, m, (0, 0, 3.2), seg=16, tube_seg=6),
         turn("shade", [(0, .20), (.05, .195), (.075, .13), (.235, .02), (.24, 0), (.225, -.004), (.06, .10), (0, .11)], m, (0, -.86, 3.97), .012, 28)]
    P.append(blob("bulb", (.23, .23, .19), (0, -.86, 3.96), mat("glow_lamp", "#FFE2A6", .4, glow=1.0), 3))
    node(P, "lampu_jalan")
    mark("light", (0, -.86, 3.88))


def kabel_kusut():
    """Bentang 8 m di sumbu X, ujung di (±4, 0, 0). Kusutnya numpuk di tengah."""
    C, G = cable(), mat("cable_grey", "#756C6A", .85)
    P = []
    for i, (y, z, d, r) in enumerate(((0, 0, .42, .022), (.05, .05, .52, .015), (-.06, .03, .62, .017), (.08, -.05, .36, .013), (-.03, -.06, .74, .013), (.02, .08, .58, .018), (-.09, .0, .50, .012), (.06, .02, .82, .011))):
        P.append(limb("cable", sag((-4, y, z), (4, y * -1, z), d, 9, .05, i * 1.3), r, C if i % 3 else G, 6, 3))
    for i in range(6):  # lingkaran-lingkaran kusut
        x = -.9 + i * .36 + .1 * math.sin(i * 5)
        z = -.52 * (1 - (x / 4) ** 2) - .06 * (i % 3)
        n = 12
        P.append(limb("loop", [(x + (.15 + .05 * (i % 3)) * math.cos(TAU * k / n * 1.25 + i) + .012 * k, .05 * math.sin(k * 1.7 + i), z + (.13 + .04 * (i % 2)) * math.sin(TAU * k / n * 1.25 + i)) for k in range(n + 1)], .011 + .003 * (i % 2), C, 6, 3))
    for x in (-2.7, -1.55, 1.3, 2.5):  # pengikat
        z = -.55 * (1 - (x / 4) ** 2)
        P.append(limb("tie", [(x - .035, 0, z), (x + .035, 0, z)], .062, mat("tape", "#A6503F" if x < 0 else "#4E7D90", .7), 10, 1))
    P.append(box("splice", (.24, .10, .13), (1.85, 0, -.58), mat("paint_box", "#B5AE9C", .7), .02, 2))
    for x, L, k in ((-1.9, .45, 1), (.62, .62, -1), (2.95, .34, 1)):  # ujung kabel yang entah punya siapa
        z = -.55 * (1 - (x / 4) ** 2)
        P.append(limb("dangle", [(x, 0, z), (x + .04 * k, .03, z - L * .5), (x - .05 * k, 0, z - L * .85), (x + .03 * k, -.03, z - L)], .010, C, 6, 3))
    # Layangan nyangkut.
    red, cream = mat("kite_red", "red", .9), mat("kite_cream", "cream", .9)
    c = V((-.62, -.09, -.80))
    for a, b, m in (((0, .20), (.16, .03), red), ((.16, .03), (0, -.22), cream), ((0, -.22), (-.16, .03), red), ((-.16, .03), (0, .20), cream)):
        o = plate("kite", [(0, .03), a, b], .006, m, .002)
        P.append(place(o, c, (rad(8), rad(24), 0)))
    P.append(limb("kite_tail", [c + V((-.09, 0, -.19)), c + V((-.05, .02, -.36)), c + V((-.14, 0, -.50)), c + V((-.08, 0, -.66))], .009, red, 5, 3))
    node(P, "kabel_kusut")
    mark("end_a", (-4, 0, 0)); mark("end_b", (4, 0, 0))


def cloth(name, outline, at, material, top, wave=.018, thick=.018, uv=None, seed=0.0, fold=False):
    """Kain digantung: bentuk 2D ditebalkan, dibuat berpetak, lalu diberi lambai."""
    o = plate(name, outline, thick, material, thick * .45)
    m = o.modifiers.new("r", "REMESH")
    m.mode, m.voxel_size = "VOXEL", .014
    s = o.modifiers.new("s", "SMOOTH")
    s.factor, s.iterations = .5, 3
    o = clay.to_mesh(o)
    n = clay.tris([o])
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = min(1, (620 if uv else 520) / n)
    o = clay.to_mesh(o)
    for p in o.data.polygons:
        p.use_smooth = True
        p.material_index = 0
    if uv:
        lay = o.data.uv_layers.new(name="UVMap")
        for lp in o.data.loops:
            c = o.data.vertices[lp.vertex_index].co
            lay.data[lp.index].uv = (c.x / uv, c.z / uv)
    def f(c):
        k = max(0, top - c.z)
        c.y += wave * math.sin(c.x * 17 + seed) * min(1, k * 5) + .022 * math.sin(k * 5 + seed) * k * 2
        c.x += .012 * math.sin(k * 7 + seed) * k
        return c + V(at)
    return bend(o, f)


def shirt(w, h, sleeve=.12):
    return fillet([(-w / 2, -h), (w / 2, -h), (w / 2, -.14), (w / 2 + sleeve, -.20), (w / 2 + sleeve + .035, -.09), (w / 2 - .01, 0), (.07, .015), (0, -.045), (-.07, .015), (-w / 2 + .01, 0),
                   (-w / 2 - sleeve - .035, -.09), (-w / 2 - sleeve, -.20), (-w / 2, -.14)], .025, 2, True)


def jemuran():
    M, rope = mat("paint_pole", "#5F7F7A", .6), mat("rope", "#E8DCC4", .9)
    P = []
    for s in (1, -1):
        P += [limb("post", [(s * 1.42, 0, 0), (s * 1.42, 0, 1.56)], .028, M, 10, 1), limb("top", [(s * 1.42, -.32, 1.54), (s * 1.42, .32, 1.54)], .022, M, 8, 1),
              limb("foot", [(s * 1.42, -.30, .022), (s * 1.42, .30, .022)], .024, M, 8, 1), limb("brace", [(s * 1.42, 0, .45), (s * 1.20, 0, .03)], .016, M, 7, 1)]
    ys = (-.28, 0, .28)
    top = lambda x: 1.545 - .05 * (1 - (x / 1.42) ** 2)  # noqa: E731
    for y in ys:
        P.append(limb("line", [(x, y, top(x)) for x in (-1.42, -.7, 0, .7, 1.42)], .006, rope, 5, 3))
    pin = [mat("pin_red", "red", .7), mat("pin_blue", "#5E97B3", .7), mat("pin_yellow", "mustard", .7)]
    def hang(o, x, y, half, k=0):
        P.append(o)
        for i, dx in enumerate((-half, half)):
            P.append(box("pin", (.018, .035, .065), (x + dx, y, top(x + dx) - .035), pin[(i + k) % 3], .005, 1))
    y0, y1, y2 = ys
    hang(cloth("tee", shirt(.38, .50), (-1.02, y0, top(-1.02)), mat("cloth_mustard", "mustard", .95), 0, seed=.4), -1.02, y0, .13)
    hang(cloth("sarung", rrect(.56, .72, .02, 2), (-.32, y0, top(-.32) - .35), label("sarung", .95), .36, uv=.30, seed=1.2), -.32, y0, .24, 1)
    hang(cloth("kid", shirt(.27, .34, .085), (.33, y0, top(.33)), mat("cloth_teal", "teal", .95), 0, seed=2), .33, y0, .09, 2)
    pants = fillet([(-.15, 0), (.15, 0), (.19, -.62), (.045, -.62), (0, -.24), (-.045, -.62), (-.19, -.62)], .02, 2, True)
    hang(cloth("pants", pants, (.92, y0, top(.92)), mat("cloth_navy", "#56687A", .95), 0, seed=3), .92, y0, .12)
    hang(cloth("towel", rrect(.44, .60, .02, 2), (-.85, y1, top(-.85) - .29), label("handuk", .95), .30, uv=.36, seed=.9), -.85, y1, .19, 2)
    daster = fillet([(-.28, -.80), (.28, -.80), (.19, -.18), (.30, -.24), (.33, -.12), (.17, 0), (.07, .01), (0, -.06), (-.07, .01), (-.17, 0), (-.33, -.12), (-.30, -.24), (-.19, -.18)], .025, 2, True)
    hang(cloth("daster", daster, (.18, y1, top(.18)), label("daster", .95), 0, uv=.42, seed=1.7), .18, y1, .12, 1)
    for i in range(2):  # kaus kaki sepasang, warnanya beda sebelah
        sock = fillet([(-.045, 0), (.045, 0), (.045, -.15), (.10, -.18), (.10, -.235), (-.02, -.235), (-.045, -.19)], .02, 2, True)
        o = cloth("sock", sock, (.72 + i * .20, y1, top(.72)), mat(("cloth_peach", "cloth_cream")[i], ("peach", "cream")[i], .95), 0, wave=.005, seed=i)
        P += [o, box("pin", (.018, .035, .06), (.72 + i * .20, y1, top(.72) - .035), pin[i], .005, 1)]
    hang(cloth("shirt", shirt(.42, .54), (-.30, y2, top(-.30)), mat("cloth_cream", "cream", .95), 0, seed=2.6), -.30, y2, .14)
    hang(cloth("tee2", shirt(.40, .50), (.55, y2, top(.55)), mat("cloth_plum", "plum", .95), 0, seed=3.6), .55, y2, .14, 1)
    ob = node(P, "jemuran")
    bend(ob, lambda c: V((c.x, c.y, max(0, c.z))))


def tong_sampah():
    G, L = mat("paint_bin", "#D9773F", .7), mat("paint_lid", "#B95F30", .7)
    b = turn("bin", [(0, .03), (.17, .03), (.185, .05), (.225, .56), (.24, .57), (.24, .60), (.22, .60), (.21, .56), (0, .50)], G, r=.01, seg=28)
    bag = sculpt("bag", [blob("a", (.40, .40, .16), (0, 0, .60), None), blob("b", (.22, .2, .14), (.06, .05, .67), None), blob("c", (.18, .16, .12), (-.09, -.05, .66), None)], mat("plastic_bag", "#5C5356", .5), .018, 3, 800)
    P = [b, bag, turn("foot", [(0, 0), (.16, 0), (.16, .04), (0, .04)], dark(), r=.008, seg=22)]
    for i in range(6):
        a = rad(-90) + i * TAU / 6 + rad(30)
        P.append(panel("rib", b, (.2 * math.cos(a), .2 * math.sin(a), .30), (math.cos(a), math.sin(a), 0), rrect(.05, .36, .024, 3), L, lift=.010, rings=2))
    # Tutupnya disandarin, soalnya isinya sudah kepenuhan.
    lid = turn("lid", [(0, 0), (.245, 0), (.25, .03), (.22, .06), (.06, .09), (0, .092)], L, r=.015, seg=28)
    knob = torus("knob", .05, .014, dark(), (0, 0, .09), (rad(90), 0, 0), 14, 6)
    P.append(place(clay.join([lid, knob], "lid"), (.345, -.04, .247), (0, rad(76), rad(-8))))
    paper = mat("paper_cream", "cream", .95)
    P += [blob("crumple", (.08, .075, .07), (-.27, -.17, .035), paper, 2), box("carton", (.06, .045, .10), (.075, -.10, .675), mat("carton", "teal", .7), .010, 2, (rad(62), rad(8), rad(34))),
          leaf("peel", (-.05, -.07, .715), (-.6, -.5, .5), .16, .05, mat("fruit_banana", "#E3BE4B", .6), 1.6), leaf("peel", (-.05, -.07, .715), (.1, -.9, .5), .15, .05, mat("fruit_banana", "#E3BE4B", .6), 1.6)]
    node(P, "tong_sampah")


def galon_parts(at=(0, 0, 0)):
    w = mat("glass_galon", "#8FC0D6", .25, alpha=.55)
    x, y, z = at
    prof = [(0, .012), (.10, 0), (.135, .02), (.135, .13), (.128, .145), (.135, .16), (.135, .30), (.128, .312), (.13, .33), (.11, .39), (.048, .425), (.044, .47), (0, .47)]
    return [turn("galon", prof, w, at, .014, 28, n=2), turn("water", [(0, .02), (.122, .02), (.122, .31), (0, .312)], mat("water_galon", "#BFE0E8", .15), at, .012, 24),
            turn("cap", [(0, 0), (.052, 0), (.052, .035), (.044, .045), (0, .045)], mat("cap_blue", "#5E97B3", .6), (x, y, z + .445), .006, 18), band("label", .1375, .175, .285, label("galon", .6), at, .25)]


def galon():
    node(galon_parts(), "galon")


def tabung_gas():
    G, D = mat("paint_gas", "#7FA35B", .5), dark()
    P = [turn("tank", [(0, .05), (.09, .05), (.155, .09), (.165, .14), (.165, .19), (.15, .24), (.08, .285), (0, .29)], G, r=.03, seg=28, n=3),
         turn("foot", [(.12, 0), (.128, 0), (.128, .075), (.115, .075), (.115, 0), (.12, 0)], G, r=.003, seg=24), torus("seam", .1645, .005, G, (0, 0, .165), seg=28, tube_seg=5)]
    P.append(torus("collar", .085, .013, G, (0, 0, .39), seg=24, tube_seg=8, arc=(-60, 240)))
    for a in (-55, 20, 90, 160, 235):
        P.append(limb("strut", [(.085 * math.cos(rad(a)), .085 * math.sin(rad(a)), .26), (.085 * math.cos(rad(a)), .085 * math.sin(rad(a)), .39)], .013, G, 8, 1))
    P += [turn("valve", [(0, 0), (.028, 0), (.028, .02), (.016, .03), (.016, .06), (0, .06)], mat("brass", "#C9A35B", .4, .4), (0, 0, .285), .004, 14), blob("seal", (.045, .045, .03), (0, 0, .352), mat("seal", "red", .6), 2),
          panel("label", P[0], (0, -.165, .165), FRONT, ellipse(.13, .10, 18), label("gas", .7), lift=.004)]
    node(P, "tabung_gas")


def kursi_plastik():
    """Kursi plastik warung, dudukan 0,34 m."""
    R_ = mat("plastic_red", "#C2553F", .5)
    seat = loft("seat", [(0, -.17, .325, .165, .017, 5), (0, -.05, .322, .175, .017, 5), (0, .12, .325, .165, .017, 5), (0, .17, .333, .155, .017, 5)], R_, sub=3, seg=26, cap=.8)
    P = [seat, loft("apron", [(0, -.150, .300, .150, .022, 5), (0, .150, .300, .145, .022, 5)], R_, sub=2, seg=22, cap=.4)]
    for s in (1, -1):
        P.append(limb("leg_f", [(s * .140, -.145, .31), (s * .165, -.175, .012)], [.024, .017], R_, 8, 1, flat=1))
        P.append(limb("leg_b", [(s * .135, .150, .31), (s * .160, .205, .012)], [.024, .017], R_, 8, 1))
        P.append(limb("back_post", [(s * .145, .150, .32), (s * .155, .195, .50), (s * .135, .235, .66)], [.021, .019, .018], R_, 8, 3))
    P.append(limb("back_top", [(-.135, .235, .655), (-.06, .252, .685), (.06, .252, .685), (.135, .235, .655)], [.020, .034, .034, .020], R_, 10, 3, flat=1))
    for x in (-.075, 0, .075):
        P.append(limb("slat", [(x, .160, .335), (x, .218, .50), (x, .250, .67)], [.022, .021, .020], R_, 8, 3, flat=1))
    ob = node(P, "kursi_plastik")
    bend(ob, lambda c: V((c.x, c.y, max(0, c.z))))
    mark("seat", (0, 0, .34))


def meja_warung():
    W = wood()
    P = [box("top", (1.20, .66, .035), (0, 0, .515), wood(1), .012, 2), box("apron", (1.06, .52, .075), (0, 0, .445), W, .012, 1)]
    for x in (-.51, .51):
        for y in (-.24, .24):
            P.append(limb("leg", [(x, y, .50), (x * 1.03, y * 1.04, .0)], [.032, .026], W, 8, 1))
        P.append(box("bar", (.035, .46, .04), (x * 1.01, 0, .13), W, .01, 1))
    P.append(box("bar", (1.0, .035, .04), (0, 0, .135), W, .01, 1))
    # Taplak plastik motif kembang, dari kain daster Bu Endang.
    c = box("cloth", (1.24, .70, .010), (0, 0, .550), mat("oilcloth", "#E9C9A0", .5), .005, 1)
    P.append(c)
    edge = mat("oilcloth_edge", "red", .5)
    for s in (1, -1):
        P.append(box("skirt", (1.24, .010, .085), (0, s * .347, .470), mat("oilcloth", "#E9C9A0", .5), .004, 1)); P.append(box("hem", (1.242, .013, .018), (0, s * .347, .468), edge, .004, 1))
        P.append(box("skirt", (.010, .70, .085), (s * .617, 0, .470), mat("oilcloth", "#E9C9A0", .5), .004, 1)); P.append(box("hem", (.013, .702, .018), (s * .617, 0, .468), edge, .004, 1))
    for i in range(6):
        for j in range(3):
            x, y = -.50 + i * .2 + (.05 if j % 2 else -.05), -.22 + j * .22
            for k in range(4):
                a = k * TAU / 4 + i
                P.append(place(plate("dot", ellipse(.026, .026, 8), .002, edge, .0005), (x + .017 * math.cos(a), y + .017 * math.sin(a), .5605), (rad(-90), 0, 0)))
    ob = node(P, "meja_warung")
    bend(ob, lambda c: V((c.x, c.y, max(0, c.z))))
    mark("top", (0, 0, .561))


def bangku_panjang():
    W = wood()
    P = [box("seat_a", (1.30, .125, .038), (0, -.068, .302), wood(1), .014, 3), box("seat_b", (1.30, .125, .038), (0, .068, .302), wood(1), .014, 3), box("rail", (1.02, .035, .055), (0, 0, .13), W, .012, 1)]
    for x in (-.50, .50):
        P.append(box("cross", (.055, .24, .045), (x, 0, .262), W, .012, 1))
        for y in (-.085, .085):
            P.append(limb("leg", [(x, y, .28), (x * 1.06, y * 1.35, 0)], [.030, .025], W, 8, 1))
        P.append(box("tie", (.04, .20, .04), (x * 1.03, 0, .137), W, .01, 1))
        for y in (-.068, .068):
            P.append(blob("nail", (.016, .016, .006), (x, y, .340), dark(), 1))
    ob = node(P, "bangku_panjang")
    bend(ob, lambda c: V((c.x, c.y, max(0, c.z))))
    for k, x in (("1", -.42), ("2", 0), ("3", .42)):
        mark(f"seat_{k}", (x, 0, .34))


def ember():
    B, Y = mat("plastic_blue", "#6596AE", .5), mat("plastic_pink", "#D98A86", .5)
    P = [turn("bucket", [(0, .008), (.115, 0), (.12, .012), (.155, .235), (.170, .24), (.170, .262), (.155, .265), (.145, .235), (.112, .02), (0, .02)], B, r=.007, seg=30),
         torus("rib", .148, .006, B, (0, 0, .19), seg=30, tube_seg=5),
         turn("water", [(0, 0), (.139, 0), (.139, .004), (0, .005)], mat("water_bucket", "#BFE0E8", .12), (0, 0, .195), .001, 26),
         limb("handle", [(.165, 0, .245), (.165, -.10, .19), (.09, -.185, .135), (0, -.205, .12), (-.09, -.185, .135), (-.165, -.10, .19), (-.165, 0, .245)], .006, metal(), 6, 4),
         limb("grip", [(-.05, -.200, .124), (0, -.206, .12), (.05, -.200, .124)], .013, mat("cap_white", "cream", .6), 8, 2)]
    for s in (1, -1):
        P.append(blob("ear", (.03, .04, .04), (s * .165, 0, .245), B, 2))
    # Gayung, wajib.
    g = [turn("dipper", [(0, .004), (.055, 0), (.066, .09), (.071, .095), (.064, .097), (.055, .01), (0, .012)], Y, r=.004, seg=22), limb("arm", [(.060, 0, .085), (.13, 0, .092), (.20, 0, .080)], [.013, .012, .015], Y, 8, 3)]
    P.append(place(clay.join(g, "dipper"), (-.02, .03, .175), (rad(4), rad(-14), rad(28))))
    node(P, "ember")


def sapu():
    """Sapu ijuk berdiri tegak. Titik pegang dua tangan ada di `mark_grip_*`."""
    I, W = mat("ijuk", "#5A463B", .98), wood(1)
    P = [limb("stick", [(0, 0, .25), (0, 0, 1.16)], .0165, W, 10, 1), limb("cap", [(0, 0, 1.14), (0, 0, 1.175)], .021, mat("plastic_red", "#C2553F", .5), 10, 1),
         loft("head", [(0, 0, .135, .155, .042, 3.5), (0, 0, .20, .12, .040, 3), (0, 0, .255, .045, .030, 2.4), (0, 0, .30, .022, .022, 2)], mat("plastic_red", "#C2553F", .5), axis="Z", seg=26, sub=3, cap=.2)]
    core = loft("bristle", [(0, 0, .015, .185, .036, 4), (0, 0, .08, .170, .040, 4), (0, 0, .15, .145, .036, 4)], I, axis="Z", seg=26, sub=2, cap=.1)
    P.append(core)
    for i in range(30):  # helai pinggir, biar tidak kayak balok
        s, t = (1 if i % 2 else -1), (i // 2) / 14 * 2 - 1
        P.append(limb("straw", [(t * .14, s * .030, .15), (t * .175, s * .040, .07), (t * (.192 + .01 * (i % 3)), s * (.036 + .008 * (i % 3)), .004)], [.010, .012, .004], I, 5, 2))
    ob = node(P, "sapu")
    bend(ob, lambda c: V((c.x, c.y, max(0, c.z))))
    mark("grip_upper", (0, 0, 1.0)); mark("grip_lower", (0, 0, .70))


def sandal_pasang():
    P = []
    for s, yaw, dy in ((1, -.14, 0), (-1, .32, .035)):
        sole = [(-.020, -.13), (.018, -.138), (.052, -.10), (.054, -.04), (.040, .03), (.044, .09), (.026, .128), (-.012, .130), (-.034, .09), (-.032, .02), (-.048, -.05), (-.046, -.10)]
        sole = [(x * s, y) for x, y in sole]
        sole = fillet(sole[::s], .03, 3, True)
        parts = [place(plate("base", sole, .014, mat("rubber_blue", "#5E8CA3", .8), .004), (0, 0, .007), (rad(-90), 0, 0)), place(plate("top", [(x * .97, y * .97) for x, y in sole], .014, mat("rubber_cream", "cream", .85), .005), (0, 0, .020), (rad(-90), 0, 0))]
        st = mat("rubber_blue", "#5E8CA3", .8)
        toe = V((-.006 * s, -.078, .024))
        for e, k in ((V((.052 * s, .025, .024)), 1), (V((-.038 * s, .02, .024)), -1)):
            parts.append(limb("strap", [toe, toe + V((k * s * .022, .025, .038)), e + V((-.004 * k * s, -.02, .036)), e], [.0075, .011, .011, .008], st, 8, 4))
        parts.append(limb("plug", [toe - V((0, 0, .004)), toe + V((0, 0, .012))], .008, st, 8, 1))
        o = clay.join(parts, "sandal")
        bend(o, lambda c: V((c.x, -c.y, c.z)) if False else c)
        P.append(place(o, (s * .072, dy, 0), (0, 0, yaw * s * .6)))
    node(P, "sandal_pasang")


def kandang_burung():
    """Origin di kait atas. Burungnya node `bird` biar bisa goyang sendiri."""
    W, L = wood(2), wood(1)
    z0 = -.60
    P = [torus("hook", .026, .007, metal(), (0, 0, -.026), (rad(90), 0, 0), 16, 6, arc=(-60, 250)), turn("finial", [(0, 0), (.018, 0), (.034, .02), (.014, .045), (0, .05)], W, (0, 0, -.095), .006, 14),
         turn("base", [(0, 0), (.165, 0), (.175, .012), (.175, .035), (0, .035)], W, (0, 0, z0), .008, 28)]
    for z, r in ((z0 + .20, .165), (z0 + .33, .165)):
        P.append(torus("ring", r, .008, W, (0, 0, z), seg=28, tube_seg=6))
    for i in range(20):
        a = i * TAU / 20
        c, s = math.cos(a), math.sin(a)
        P.append(limb("bar", [(.165 * c, .165 * s, z0 + .03), (.165 * c, .165 * s, z0 + .33), (.150 * c, .150 * s, z0 + .41), (.085 * c, .085 * s, z0 + .48), (.014 * c, .014 * s, z0 + .505)], .0042, L, 4, 2, cap=False))
    P += [limb("perch", [(-.16, 0, z0 + .16), (.16, 0, z0 + .16)], .008, L, 7, 1)]
    for s in (1, -1):
        P.append(turn("cup", [(0, 0), (.022, 0), (.028, .035), (.023, .035), (.018, .006), (0, .006)], mat("ceramic", "white", .4), (s * .125, .02, z0 + .16), .003, 12))
    node(P, "kandang_burung")
    y, w, k = mat("feather_yellow", "#E5BE55", .9), mat("feather_wing", "#C48F3C", .9), mat("eye_ink", "ink", .3)
    B = [sculpt("bird", [blob("a", (.075, .095, .080), (0, .008, z0 + .212), None), blob("h", (.062, .060, .060), (0, -.026, z0 + .258), None)], y, .006, 4, 600), limb("tail", [(0, .045, z0 + .20), (0, .105, z0 + .165)], [.014, .010], w, 7, 1, flat=.5),
         limb("beak", [(0, -.052, z0 + .258), (0, -.072, z0 + .253)], [.008, .002], mat("beak", "#D9773F", .6), 7, 1)]
    for s in (1, -1):
        B += [blob("wing", (.018, .068, .046), (s * .036, .018, z0 + .212), w, 2), blob("eye", (.007, .011, .011), (s * .0275, -.040, z0 + .266), k, 1), limb("leg", [(s * .012, 0, z0 + .182), (s * .012, 0, z0 + .166)], .004, mat("beak", "#D9773F", .6), 5, 1)]
    node(B, "bird", (0, 0, z0 + .17))


def rambu_jalan():
    P = [turn("foot", [(0, 0), (.13, 0), (.12, .09), (.05, .12), (0, .12)], concrete(), r=.02, seg=18), limb("pole", [(0, 0, .05), (0, 0, 2.10)], .030, mat("metal_pole", "#A9ABA6", .5, .4), 12, 1)]
    P += [plate("board", rrect(.62, .62, .07, 5), .022, dark(), .006, (0, -.042, 1.80)), sign("face", (0, -.0535, 1.80), FRONT, .59, .59, "rambu", .06, lift=.002)]
    for z in (1.66, 1.94):
        P.append(box("bracket", (.09, .055, .035), (0, -.018, z), metal(), .008, 1))
    for i, z in enumerate((.35, .55, .75)):
        P.append(limb("stripe", [(0, 0, z), (0, 0, z + .10)], .0325, mat("paint_red" if i % 2 == 0 else "paint_cream", "red" if i % 2 == 0 else "cream", .7), 12, 1, cap=False))
    node(P, "rambu_jalan")


def portal_gang():
    """Gapura mulut gang. Lebar bersih 3,7 m, tinggi bersih 2,6 m, orang lewat di sumbu Y."""
    C, M, K = mat("plaster", "cream", .9), mat("paint_moss", "moss", .8), concrete()
    P = []
    for s in (1, -1):
        x = s * 2.05
        P += [box("plinth", (.50, .50, .42), (x, 0, 0), K, .035, 3), box("post", (.36, .36, 2.28), (x, 0, .40), C, .03, 3), box("collar", (.44, .44, .09), (x, 0, 2.62), M, .03, 2),
              box("band", (.375, .375, .16), (x, 0, 1.0), mat("paint_red", "red", .8), .02, 2), box("band2", (.375, .375, .06), (x, 0, 1.21), mat("paint_mustard", "mustard", .8), .015, 2),
              turn("lamp_base", [(0, 0), (.07, 0), (.06, .05), (0, .05)], dark(), (x, 0, 3.12), .01, 14), blob("lamp", (.19, .19, .20), (x, 0, 3.25), mat("glow_lamp", "#FFE2A6", .4, glow=1.0), 2)]
    arch = [(-2.32, 2.70), (2.32, 2.70), (2.32, 3.10)] + [(1.55 * math.cos(rad(a)), 3.10 + .48 * math.sin(rad(a))) for a in range(0, 181, 15)] + [(-2.32, 3.10)]
    P += [plate("board", arch, .16, M, .025), plate("trim", [(x * .972, 2.70 + (z - 2.70) * .90 + .035) for x, z in arch], .185, C, .01)]
    P += [sign("sign", (0, -.094, 3.06), FRONT, 2.72, .51, "gang_kenari", .05, lift=.004), sign("sign_b", (0, .094, 3.06), BACK, 2.72, .51, "gang_kenari", .05, lift=.004)]
    red, cream = mat("flag_red", "#B5483A", .9), mat("flag_cream", "white", .9)
    for i in range(12):  # umbul-umbul kecil
        x = -1.68 + i * 3.36 / 11
        z = 2.60 - .13 * (1 - (x / 1.85) ** 2)
        P.append(plate("flag", [(-.085, 0), (.085, 0), (0, -.17)], .010, red if i % 2 else cream, .003, (x, -.02, z)))
    P.append(limb("string", [(x, -.02, 2.60 - .13 * (1 - (x / 1.85) ** 2)) for x in (-1.85, -.9, 0, .9, 1.85)], .006, mat("rope", "#E8DCC4", .9), 5, 3))
    node(P, "portal_gang")
    # Portal bambu yang diangkat kalau siang; putar node ini untuk menutup.
    b = [limb("pole", [(1.80, -.27, 1.0), (1.80, -.27, 2.55)], .035, mat("paint_cream", "cream", .7), 10, 1), blob("weight", (.16, .14, .20), (1.80, -.27, .84), K, 2)]
    for i in range(4):
        b.append(limb("stripe", [(1.80, -.27, 1.12 + i * .38), (1.80, -.27, 1.29 + i * .38)], .038, mat("paint_red", "red", .8), 10, 1, cap=False))
    b.append(limb("pin", [(1.80, -.30, .98), (1.80, -.12, .98)], .022, metal(), 8, 1))
    node(b, "barrier", (1.80, -.27, .98))


def papan_pengumuman():
    W, L = wood(), wood(1)
    P = [box("board", (1.24, .05, .90), (0, 0, .70), W, .015, 2), sign("face", (0, -.026, 1.15), FRONT, 1.12, .80, "papan", .012, lift=.004)]
    for z in (.70, 1.555):
        P.append(box("frame", (1.30, .085, .06), (0, 0, z - .01), L, .016, 2))
    for x in (-.625, .625):
        P += [box("post", (.075, .085, 1.66), (x, 0, 0), L, .018, 2), box("foot", (.17, .20, .06), (x, 0, 0), concrete(), .02, 2)]
    for s in (1, -1):
        P.append(box("roof", (1.60, .27, .035), (0, s * .115, 1.70), mat("roof_tile", "roof", .85), .014, 2, (rad(-s * 26), 0, 0)))
    P.append(limb("ridge", [(-.80, 0, 1.768), (.80, 0, 1.768)], .030, mat("roof_tile", "roof", .85), 10, 1))
    node(P, "papan_pengumuman")


def spanduk():
    """Origin di tengah tepi atas. Talinya diikat di (±2, 0, 0,05)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    nx, nz, w, h = 40, 8, 3.2, .80
    def pt(i, j):
        u, v = i / nx, j / nz
        x = (u - .5) * w
        s = .07 * (1 - (2 * u - 1) ** 2)
        return V((x * (1 - .012 * math.sin(v * 3)), .030 * math.sin(u * 23) * (.35 + .65 * (1 - v)) + .035 * math.sin(v * 3.1), -h * (1 - v) - s))
    grid = [[bm.verts.new(pt(i, j)) for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (a / nx, b / nz)
    P = [clay._object("cloth", bm, mat("cloth_spanduk", "white", .9, image=image("spanduk")))]
    for s in (1, -1):
        P.append(limb("batten", [(s * w / 2, 0, .03), (s * w / 2, .01, -h - .03)], .016, wood(1), 8, 1))
        for z0, z1 in ((0, .05), (-h, -h - .06)):
            P.append(limb("rope", [(s * w / 2, 0, z0), (s * 1.82, 0, (z0 + z1) / 2 - .02), (s * 2.0, 0, z1)], .008, mat("rope", "#E8DCC4", .9), 6, 2))
    node(P, "spanduk")
    for k, s in (("a", -1), ("b", 1)):
        mark(f"tie_{k}", (s * 2, 0, .05))


def layangan():
    """Origin di titik ikat benang, muka layangan menghadap -Y."""
    cols = [mat("kite_red", "red", .9), mat("kite_cream", "cream", .9), mat("kite_teal", "teal", .9), mat("kite_mustard", "mustard", .9)]
    top, rt, bot, lt, c = (0, .34), (.32, .06), (0, -.42), (-.32, .06), (0, .06)
    P = []
    for (a, b), m in zip(((top, rt), (rt, bot), (bot, lt), (lt, top)), (cols[0], cols[1], cols[2], cols[1])):
        P.append(plate("sail", [c, a, b], .008, m, .003))
    L = wood(1)
    P += [limb("spar", [(0, .010, .35), (0, .010, -.43)], .008, L, 7, 1), limb("bow", [(-.33, .010, .06), (0, .010, .075), (.33, .010, .06)], .007, L, 7, 3)]
    for m, w, h in ((cols[3], .16, .16), (cols[0], .07, .07)):
        P.append(panel("mata", None, (0, -.005 - (.004 if w < .1 else 0), .06), FRONT, ellipse(w, h, 20), m, lift=.003))
    tail = [V((0, 0, -.42)), V((.05, .01, -.62)), V((-.05, 0, -.84)), V((.05, .01, -1.06)), V((-.03, 0, -1.28))]
    P.append(limb("tail", tail, .006, mat("rope", "#E8DCC4", .9), 5, 4))
    for i, p in enumerate(tail[1:]):
        for s in (1, -1):
            P.append(plate("bow", [(0, .008), (s * .075, .035), (s * .075, -.035), (0, -.008)][::s], .010, cols[(i * 2) % 4 if i % 2 else 3], .003, p))
    ob = node(P, "layangan")
    bend(ob, lambda v: v + V((0, .28 * abs(v.x) ** 2, 0)))
    mark("string", (0, -.02, .06))


PROPS = {f.__name__: f for f in (tiang_listrik, lampu_jalan, kabel_kusut, jemuran, tong_sampah, galon, tabung_gas, kursi_plastik, meja_warung, bangku_panjang, ember, sapu,
                                 sandal_pasang, kandang_burung, rambu_jalan, portal_gang, papan_pengumuman, spanduk, layangan)}
if __name__ == "__main__":
    run(PROPS)
