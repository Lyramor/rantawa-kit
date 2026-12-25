"""Kendaraan Gang Kenari. Depan = -Y, roda `wheel_*` berputar di sumbu X lokalnya,
setang `steer` belok di sumbu Z lokal Blender (Y di glTF).

    Blender -b --factory-startup -P vehicles.py -- [id ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403

FRONT, BACK, LEFT, RIGHT = (0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0)


def lamp(name="glow_headlamp", color="#FFE9B8"):
    return mat(name, color, 0.4, glow=0.6)


def tail():
    return mat("glow_taillamp", "#C94A3C", 0.45, glow=0.35)


def glass():
    return mat("glass_window", "#7C9AA3", 0.22)


def wood_box():
    return mat("wood", "wood", .85)


def side(pts, s):
    """Garis luar (y, z) buat panel yang menghadap kiri (s=1) atau kanan (s=-1)."""
    return [(y * s, z) for y, z in pts][:: s]


def steering(parts, at, tilt, wheel_args):
    """Setang + garpu + roda depan. Kemiringannya disimpan di `steer_axis`."""
    ax = empty("steer_axis", at, (rad(-tilt), 0, 0))
    st = clay.join(parts, "steer")
    attach(st, ax)
    for k, x in (("L", .27), ("R", -.27)):
        attach(mark(f"grip_{k}", (x, -.32, .80)), st)
    if wheel_args:
        wheel(parent=st, **wheel_args)
    return st


def bars(cowl_y, chrome, grip, z0=.79, mirrors=True):
    P = [limb("bar", [(-.33, -.31, .80), (-.20, -.335, .803), (0, cowl_y, z0), (.20, -.335, .803), (.33, -.31, .80)], .013, chrome, 8, 3)]
    for s in (1, -1):
        P.append(limb("grip", [(s * .215, -.332, .803), (s * .27, -.32, .80), (s * .33, -.309, .80)], [.022, .025, .024], grip, 10, 2))
        P.append(limb("lever", [(s * .17, -.37, .80), (s * .24, -.385, .795), (s * .31, -.365, .79)], .008, chrome, 6, 2))
        if mirrors:
            P.append(limb("stem", [(s * .17, -.345, .81), (s * .20, -.36, .90), (s * .235, -.35, .965)], .008, dark(), 6, 3))
            P.append(blob("mirror", (.125, .035, .088), (s * .245, -.35, .995), dark(), 2))
            P.append(panel("mirror_glass", P[-1], (s * .245, -.35, .995), BACK, ellipse(.10, .066, 14), mat("glass_mirror", "#B9CDD2", .15), rings=2))
    return P


def plate_no(tex, at, n):
    return [sign("plate", at, n, .20, .078, tex, .012, lift=.004),
            place(box("plate_back", (.215, .012, .09), (0, 0, -.045), dark(), .006, 1), V(at) - V(n) * .007)]


def kickstand(top, foot, m):
    """Standar samping jadi node sendiri, disembunyikan runtime waktu motornya jalan."""
    node([limb("stand", [top, foot], .011, m, 6, 1)], "kickstand", top)


def scooter(body, accent, seat, plate_tex, livery=False):
    B, A = mat("paint_body", body, .45), mat("paint_accent", accent, .5)
    S, D, M = mat("vinyl_seat", seat, .8), dark(), metal()
    rear = loft("rear", [(0, -.10, .43, .115, .10, 3), (0, .08, .445, .165, .135, 3), (0, .32, .465, .178, .135, 3),
                         (0, .54, .515, .135, .095, 2.6), (0, .70, .56, .07, .05, 2.4)], B, seg=26, sub=4)
    shield = loft("shield", [(0, -.415, .29, .15, .045, 3), (0, -.45, .42, .195, .055, 3), (0, -.445, .56, .185, .06, 3),
                             (0, -.405, .69, .125, .058, 2.8), (0, -.395, .735, .085, .05, 2.6)], B, axis="Z", seg=24, sub=3)
    floor = loft("floor", [(0, -.46, .285, .13, .04, 5), (0, -.36, .285, .185, .045, 5), (0, -.05, .285, .185, .045, 5),
                           (0, .10, .30, .15, .05, 4)], B, sub=2)
    P = [rear, shield, floor,
         box("mat", (.29, .30, .022), (0, -.235, .318), D, .01, 2),
         loft("seat", [(0, -.115, .572, .095, .032, 2.6), (0, .02, .578, .145, .042, 3), (0, .18, .576, .155, .044, 3),
                       (0, .27, .592, .15, .046, 3), (0, .46, .604, .115, .044, 2.8), (0, .55, .606, .075, .032, 2.4)], S, seg=22, sub=3),
         limb("rail", [(.12, .42, .575), (.125, .60, .625), (.07, .71, .645), (-.07, .71, .645), (-.125, .60, .625), (-.12, .42, .575)], .014, M, 8, 4)]
    for i in range(4):
        P.append(box("rib", (.23, .018, .008), (0, -.33 + i * .065, .338), rubber(), .004, 1))
    # Wajah depan: perisai aksen, sein, dan garis samping. Tanpa ini badannya sepi.
    P += [panel("apron", shield, (0, -.45, .50), FRONT, fillet([(-.10, -.15), (.10, -.15), (.135, .07), (.05, .19), (-.05, .19), (-.135, .07)], .05, 4, True), A, lift=.007),
          panel("tail_lamp", rear, (0, .70, .565), BACK, ellipse(.12, .062, 16), tail(), rings=2, lift=.007)]
    for s in (1, -1):
        P.append(panel("sein", shield, (s * .115, -.45, .615), (s * .45, -1, .1), ellipse(.062, .034, 12), mat("glow_sein", "#E58F3A", .4, glow=.3), rings=2, lift=.008))
        P.append(panel("swoosh", rear, (s * .17, 0, 0), (s, 0, 0), side(fillet([(-.03, .40), (.30, .41), (.60, .55), (.42, .53), (.12, .485)], .03, 3, True), s), A, lift=.005))
        P.append(limb("peg", [(s * .12, .30, .335), (s * .20, .30, .335)], .018, D, 8, 1))
    # Mesin CVT di kiri, knalpot di kanan.
    P += [loft("cvt", [(.105, .20, .235, .045, .075, 3), (.115, .36, .225, .05, .075, 3), (.11, .52, .21, .045, .06, 2.6)], M, seg=16),
          blob("cvt_cap", (.03, .11, .11), (.165, .30, .23), D, 2),
          box("block", (.13, .18, .13), (0, .16, .22), D, .03),
          limb("pipe", [(-.05, .10, .22), (-.12, .20, .185), (-.135, .32, .20)], .02, M, 8, 3),
          limb("muffler", [(-.135, .30, .20), (-.14, .42, .22), (-.14, .64, .265)], [.035, .05, .045], D, 14, 3),
          limb("tip", [(-.14, .64, .265), (-.14, .69, .275)], .026, M, 10, 1),
          limb("hugger", [(0, .69, .44), (0, .745, .37), (0, .76, .30)], [.07, .075, .06], D, 12, 3, flat=.3)]
    P += plate_no(plate_tex, (0, .80, .37), BACK)
    P.append(box("plate_arm", (.05, .06, .05), (0, .77, .36), D, .01, 1))
    if livery:
        P.append(sign("logo", (0, -.45, .53), FRONT, .17, .085, "gasin", .012, on=shield, lift=.013))
    root = node(P, "body")
    kickstand((.09, .10, .26), (.17, .14, .02), M)
    cowl = loft("cowl", [(0, -.485, .815, .085, .055, 2.6), (0, -.43, .82, .13, .075, 2.8), (0, -.35, .82, .12, .06, 2.8), (0, -.30, .815, .07, .035, 2.4)], B, seg=22)
    st = [cowl, panel("headlamp", cowl, (0, -.48, .82), FRONT, ellipse(.165, .098, 22), lamp(), lift=.008),
          panel("dash", cowl, (0, -.33, .86), (0, .45, 1), ellipse(.13, .07, 16), D, up=(0, -1, 0), rings=2)]
    st += bars(-.38, M, rubber())
    fy, R = -.64, .21
    arc = [(0, fy - (R + .035) * math.cos(rad(a)), R + (R + .035) * math.sin(rad(a))) for a in (24, 55, 88, 120, 150)]
    st += [limb("fender", arc, [.05, .078, .085, .08, .05], B, 14, 4, flat=.36), limb("neck", [(0, -.44, .47), (0, -.55, .455)], .04, D, 10, 1), limb("collar", [(0, -.405, .75), (0, -.40, .79)], .06, D, 12, 1)]
    for s in (1, -1):
        st.append(limb("fork", [(s * .072, -.545, .47), (s * .075, fy, R)], .019, M, 8, 1))
    if livery:
        # Dudukan HP: ciri paling gampang dikenali dari motor ojol.
        st += [box("holder", (.085, .02, .15), (0, -.355, .862), D, .01, 2, (rad(-28), 0, 0)),
               place(sign("nav", (0, .0115, .077), BACK, .072, .13, "hp", .008), (0, -.355, .862), (rad(-28), 0, 0))]
    steering(st, (0, -.42, .78), 19, dict(name="wheel_front", at=(0, fy, R), R=R, width=.10, hub=A, spokes=5))
    wheel("wheel_rear", (0, .50, .21), .21, .11, A, 5)
    mark("rider", (0, .06, .62)); mark("passenger", (0, .37, .645))
    for k, s in (("L", 1), ("R", -1)):
        mark(f"foot_{k}", (s * .10, -.20, .345)); mark(f"passenger_foot_{k}", (s * .17, .28, .355))
    return root


def motor_a():
    scooter("#5FA39B", "cream", "#8A5A3C", "plate_a")


def motor_ojol():
    scooter("#5F4459", "mustard", "#40393B", "plate_ojol", livery=True)


def motor_b():
    B, A = mat("paint_body", "#A94A3D", .48), mat("paint_accent", "cream", .55)
    S, D, M = mat("vinyl_seat", "#4B4142", .8), dark(), metal()
    fy, ry, R = -.66, .53, .235
    spine = loft("spine", [(0, -.44, .62, .06, .075, 2.6), (0, -.32, .50, .062, .075, 2.6), (0, -.14, .43, .07, .075, 2.8), (0, .02, .45, .10, .085, 3),
                           (0, .22, .49, .13, .085, 3), (0, .48, .525, .11, .065, 2.8), (0, .66, .55, .06, .04, 2.4)], B, seg=22, sub=4)
    P = [spine, loft("seat", [(0, -.07, .575, .10, .035, 3), (0, .08, .578, .135, .042, 3.2), (0, .32, .582, .135, .044, 3.2), (0, .54, .592, .105, .04, 3)], S, seg=20)]
    # Sayap pelindung kaki, ciri bebek lawas.
    for s in (1, -1):
        w = loft("wing", [(s * .10, -.385, .22, .035, .02, 2.6), (s * .135, -.42, .33, .062, .022, 2.8), (s * .13, -.43, .48, .062, .022, 2.8),
                          (s * .09, -.42, .62, .045, .022, 2.6)], A, axis="Z", seg=16, sub=4)
        P += [w, panel("stripe", spine, (s * .12, 0, 0), (s, 0, 0), side(fillet([(.06, .455), (.30, .465), (.56, .55), (.30, .52)], .02, 3, True), s), A, rings=3),
              limb("shock", [(s * .105, .34, .47), (s * .10, ry - .02, .27)], .024, A, 10, 1),
              limb("shock_rod", [(s * .105, .34, .47), (s * .10, ry, R)], .012, M, 8, 1),
              limb("peg", [(s * .05, -.15, .30), (s * .19, -.15, .335)], .013, M, 6, 1), limb("peg_rubber", [(s * .13, -.15, .335), (s * .21, -.15, .338)], .021, rubber(), 8, 1),
              limb("peg2", [(s * .09, .24, .33), (s * .18, .24, .335)], .017, rubber(), 8, 1)]
    P += [loft("engine", [(0, -.30, .27, .07, .065, 3), (0, -.18, .255, .10, .09, 3.5), (0, .02, .26, .105, .095, 3.5), (0, .12, .28, .07, .07, 3)], M, seg=16),
          blob("cover", (.05, .17, .15), (.105, -.05, .26), D, 2), blob("cover2", (.05, .15, .13), (-.105, -.05, .26), D, 2),
          loft("chain", [(.09, .08, .27, .014, .04, 3), (.09, .30, .255, .018, .045, 3), (.09, ry + .02, R, .016, .05, 2.6)], B, seg=12),
          limb("pipe", [(-.04, -.30, .24), (-.09, -.22, .165), (-.12, .05, .15), (-.13, .22, .18)], .018, M, 8, 3),
          limb("muffler", [(-.13, .18, .175), (-.135, .34, .20), (-.14, .72, .25)], [.024, .04, .042], M, 14, 3),
          limb("rail", [(.10, .46, .565), (.10, .64, .60), (.06, .73, .605), (-.06, .73, .605), (-.10, .64, .60), (-.10, .46, .565)], .012, M, 8, 4)]
    arc = [(0, ry - (R + .03) * math.cos(rad(a)), R + (R + .03) * math.sin(rad(a))) for a in (50, 90, 130, 165)]
    P += [limb("fender_r", arc, [.055, .068, .068, .055], B, 12, 4, flat=.36),
          panel("tail_lamp", spine, (0, .68, .555), BACK, ellipse(.10, .06, 14), tail(), rings=2, lift=.01)]
    P += plate_no("plate_b", (0, .83, .42), BACK)
    P.append(limb("plate_arm", [(0, .66, .53), (0, .80, .47), (0, .82, .40)], .012, D, 6, 2))
    node(P, "body")
    kickstand((.08, 0, .20), (.18, .05, .015), M)
    cowl = loft("cowl", [(0, -.50, .80, .085, .08, 2.2), (0, -.43, .81, .11, .09, 2.4), (0, -.34, .81, .09, .06, 2.4), (0, -.30, .805, .05, .03, 2.2)], B, seg=22)
    st = [cowl, panel("headlamp", cowl, (0, -.50, .80), FRONT, ellipse(.145, .145, 22), lamp(), lift=.012),
          panel("dash", cowl, (0, -.34, .86), (0, .4, 1), ellipse(.10, .07, 14), A, up=(0, -1, 0), rings=2)]
    st += [torus("ring", .075, .010, M, (0, -.535, .80), (rad(90), 0, 0), 22, 6)] + bars(-.39, M, rubber())
    arc = [(0, fy - (R + .03) * math.cos(rad(a)), R + (R + .03) * math.sin(rad(a))) for a in (15, 50, 90, 130, 158)]
    st += [limb("fender", arc, [.045, .066, .07, .066, .045], A, 14, 4, flat=.36), limb("neck", [(0, -.42, .74), (0, -.505, .53)], .034, B, 10, 1)]
    for s in (1, -1):
        st.append(limb("fork", [(s * .068, -.51, .56), (s * .07, fy, R)], .022, B, 10, 1))
    # Keranjang depan, dipakai belanja ke pasar.
    wire = mat("metal_wire", "#DAD2C2", .5, .3)
    for z, k in ((.60, .86), (.67, .93), (.75, 1)):
        st.append(limb("basket", [(*p, z) for p in [(x, y - .63) for x, y in rrect(.30 * k, .20 * k, .05, 3)] + [(-.15 * k + .05, -.63 - .10 * k)]], .008, wire, 5, 1, cap=False))
    for x, y in rrect(.30, .20, .05, 2):
        st.append(limb("w", [(x * .86, y * .86 - .63, .60), (x, y - .63, .75)], .005, wire, 4, 1, cap=False))
    st.append(box("basket_floor", (.25, .16, .012), (0, -.63, .593), wire, .005, 1))
    st.append(limb("basket_arm", [(0, -.49, .66), (0, -.56, .60)], .014, M, 6, 1))
    steering(st, (0, -.42, .77), 19, dict(name="wheel_front", at=(0, fy, R), R=R, width=.085, hub=M, spokes=8, rim=.72))
    wheel("wheel_rear", (0, ry, R), R, .09, M, 8, rim=.72)
    mark("rider", (0, .06, .62)); mark("passenger", (0, .36, .63))
    for k, s in (("L", 1), ("R", -1)):
        mark(f"foot_{k}", (s * .16, -.15, .355)); mark(f"passenger_foot_{k}", (s * .16, .24, .352))


def car_wheels(xs, front, rear, R, w, hub):
    for nm, y in (("front", front), ("rear", rear)):
        for k, s in (("L", 1), ("R", -1)):
            wheel(f"wheel_{nm}_{k}", (s * xs, y, R), R, w, hub, 5, disc=True, seg=20)


def arches(skin, xs, ys, R, lip):
    """Rongga roda: panel gelap plus bibir spatbor."""
    P = []
    for y in ys:
        for s in (1, -1):
            half = [((R + .055) * math.cos(rad(a)), (R + .055) * math.sin(rad(a))) for a in range(-32, 213, 14)]
            P.append(panel("arch", skin, (s * xs, y, R), (s, 0, 0), half if s > 0 else [(-a, b) for a, b in half], dark(), lift=.006, rings=3, sink=.01))
            pts = [(s * (R + .07) * math.cos(rad(a)), (R + .07) * math.sin(rad(a))) for a in range(-28, 209, 12)]
            P.append(seam("lip", skin, (s * xs, y, R), (s, 0, 0), pts, lip, .024, seg=5, step=1))
    return P


def mobil():
    B, A, D = mat("paint_body", "#D9A441", .42), mat("paint_accent", "cream", .5), dark()
    low = loft("low", [(0, -1.60, .56, .68, .22, 4), (0, -1.42, .63, .775, .33, 5), (0, -.90, .69, .80, .40, 5), (0, .2, .69, .81, .40, 5),
                       (0, 1.25, .70, .80, .40, 5), (0, 1.60, .67, .74, .34, 4.5)], B, seg=36, sub=3, cap=.35)
    cab = loft("cab", [(0, .30, .92, .77, 1.32, 5), (0, .34, 1.16, .745, 1.20, 5), (0, .40, 1.42, .68, 1.03, 5), (0, .42, 1.55, .63, .93, 5)], B, axis="Z", seg=40, sub=3, cap=.16)
    t = bvh([low, cab])
    G = glass()
    P = [low, cab,
         panel("windshield", t, (0, -.72, 1.29), (0, -1, .5), fillet([(-.57, -.20), (.57, -.20), (.49, .20), (-.49, .20)], .07, 4, True), G, lift=.014, rings=5, sink=.014),
         panel("rear_glass", t, (0, 1.45, 1.29), (0, 1, .3), fillet([(-.52, -.17), (.52, -.17), (.46, .16), (-.46, .16)], .07, 4, True), G, lift=.014, rings=5, sink=.014),
         panel("face", t, (0, -1.6, .60), FRONT, rrect(.62, .13, .06, 4), D, lift=.008),
         loft("bumper", [(-.76, -1.50, .36, .10, .085, 3.5), (0, -1.60, .36, .11, .09, 3.5), (.76, -1.50, .36, .10, .085, 3.5)], A, axis="X", seg=16, sub=6),
         loft("bumper_r", [(-.76, 1.55, .38, .10, .085, 3.5), (0, 1.62, .38, .11, .09, 3.5), (.76, 1.55, .38, .10, .085, 3.5)], A, axis="X", seg=16, sub=6)]
    for i in range(3):
        P.append(box("bar", (.52, .02, .014), (0, -1.725, .565 + i * .032), metal(), .006, 1))
    for s in (1, -1):
        P += [panel("headlamp", t, (s * .53, -1.6, .68), (s * .25, -1, .1), ellipse(.27, .21, 24), lamp(), lift=.016),
              panel("sein", t, (s * .56, -1.6, .53), (s * .25, -1, 0), rrect(.17, .05, .024, 3), mat("glow_sein", "#E58F3A", .4, glow=.3), rings=2, lift=.008),
              panel("tail_lamp", t, (s * .60, 1.6, .80), (s * .3, 1, 0), rrect(.15, .28, .06, 4), tail(), lift=.010),
              panel("win_f", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(-.62, 1.08), (.20, 1.08), (.20, 1.44), (-.30, 1.44)], .07, 4, True), s), G, lift=.006),
              panel("win_r", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(.30, 1.08), (1.02, 1.08), (.98, 1.44), (.30, 1.44)], .07, 4, True), s), G, lift=.006),
              panel("win_q", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(1.12, 1.08), (1.40, 1.08), (1.24, 1.42), (1.08, 1.42)], .05, 4, True), s), G, lift=.006, rings=2),
              panel("strip", t, (s * .8, 0, 0), (s, 0, 0), side(rrect(1.36, .055, .026, 3), s) and [(y * s, z + .60) for y, z in rrect(1.36, .055, .026, 3)][::s], A, lift=.012)]
        for y0, y1 in ((-.64, .25), (.25, 1.0)):
            P.append(seam("door", t, (s * .8, 0, 0), (s, 0, 0), [(s * y, z) for y, z in ((y0, 1.0), (y0, .42), (y1, .42), (y1, 1.04))], mat("seam", "#A87C2C", .8), .006))
            P.append(box("handle", (.03, .15, .032), (s * .815, y1 - .16, .90), A, .012, 2))
        P += [blob("mirror", (.16, .10, .13), (s * .87, -.62, 1.10), B, 3), limb("arm", [(s * .74, -.60, 1.05), (s * .84, -.61, 1.08)], .022, D, 8, 1),
              limb("roof_rail", [(s * .52, -.32, 1.60), (s * .54, -.2, 1.655), (s * .54, 1.0, 1.655), (s * .52, 1.12, 1.60)], .018, D, 8, 1)]
    P += arches(t, .8, (-1.02, 1.06), .30, B)
    P += [sign("plate", (0, -1.712, .37), FRONT, .30, .11, "plate_mobil", .014, lift=.006), sign("plate_r", (0, 1.735, .39), BACK, .30, .11, "plate_mobil", .014, lift=.006)]
    node(P, "body", limit=5700)
    car_wheels(.72, -1.02, 1.06, .30, .20, A)
    mark("rider", (.36, -.05, .62)); mark("passenger", (-.36, -.05, .62))


def angkot():
    B, A, D = mat("paint_body", "#6FA6BC", .5), mat("paint_accent", "cream", .55), dark()
    I = mat("interior", "#D9C6A5", .9)
    body = loft("shell", [(0, -1.56, .64, .62, .30, 4), (0, -1.42, .82, .71, .48, 5), (0, -1.08, 1.06, .745, .72, 6), (0, -.72, 1.11, .75, .78, 6.5),
                          (0, 1.40, 1.11, .75, .78, 6.5), (0, 1.62, 1.10, .72, .75, 6)], B, seg=36, sub=3, cap=.12)
    t = bvh(body)
    body = cut(body, box("cab", (1.28, 1.62, 1.18), (0, .60, .52), I, .06, 2))
    body = cut(body, box("door", (.6, .78, 1.14), (.70, .16, .525), I, .10, 3))
    G = glass()
    P = [body,
         panel("windshield", t, (0, -1.2, 1.36), (0, -1, .35), fillet([(-.60, -.26), (.60, -.26), (.56, .24), (-.56, .24)], .09, 4, True), G, lift=.006),
         panel("rear_glass", t, (0, 1.6, 1.38), BACK, rrect(1.10, .46, .09, 4), G, lift=.006),
         sign("rear_text", (0, 1.6, 1.0), BACK, .98, .17, "angkot_rear", .03, on=t, lift=.006),
         panel("face", t, (0, -1.6, .70), FRONT, rrect(.60, .14, .06, 4), A, lift=.008),
         loft("bumper", [(-.70, -1.46, .37, .09, .085, 3.5), (0, -1.57, .37, .10, .09, 3.5), (.70, -1.46, .37, .09, .085, 3.5)], A, axis="X", seg=16, sub=6),
         loft("bumper_r", [(-.70, 1.55, .38, .09, .08, 3.5), (0, 1.60, .38, .10, .085, 3.5), (.70, 1.55, .38, .09, .08, 3.5)], A, axis="X", seg=16, sub=6),
         # Papan trayek di atas kaca depan.
         box("route_box", (1.06, .11, .22), (0, -.98, 1.80), A, .03, 2, (rad(-8), 0, 0)),
         place(sign("route", (0, -.058, .11), FRONT, .98, .184, "angkot_route", .02), (0, -.98, 1.80), (rad(-8), 0, 0)),
         # Bangku panjang berhadapan, khas angkot.
         box("bench_R", (.34, 1.42, .09), (-.46, .66, .80), mat("vinyl_seat", "#8E4B3F", .8), .035), box("bench_leg_R", (.28, 1.36, .30), (-.48, .66, .515), wood_box(), .02, 1),
         box("bench_L", (.34, .72, .09), (.46, 1.02, .80), mat("vinyl_seat", "#8E4B3F", .8), .035), box("bench_leg_L", (.28, .68, .30), (.48, 1.02, .515), wood_box(), .02, 1), box("floor", (1.24, 1.56, .012), (0, .60, .521), D, .004, 1),
         box("back_R", (.07, 1.42, .32), (-.605, .66, .92), mat("vinyl_seat", "#8E4B3F", .8), .03), box("back_L", (.07, .72, .32), (.605, 1.02, .92), mat("vinyl_seat", "#8E4B3F", .8), .03),
         limb("handrail", [(-.2, -.12, 1.62), (-.2, 1.34, 1.62)], .014, metal(), 8, 1), limb("pole", [(.56, .50, .53), (.56, .50, 1.66)], .017, metal(), 8, 1),
         box("step", (.10, .66, .035), (.765, .16, .455), D, .015, 2)]
    for s in (1, -1):
        P += [panel("headlamp", t, (s * .47, -1.6, .72), (s * .2, -1, .1), ellipse(.21, .21, 24), lamp(), lift=.016),
              panel("sein", t, (s * .50, -1.6, .555), (s * .25, -1, 0), rrect(.15, .05, .024, 3), mat("glow_sein", "#E58F3A", .4, glow=.3), rings=2, lift=.008),
              panel("tail_lamp", t, (s * .58, 1.6, .74), (s * .3, 1, 0), rrect(.13, .25, .05, 4), tail(), lift=.010),
              panel("win_f", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(-1.10, 1.14), (-.36, 1.14), (-.36, 1.62), (-.92, 1.62)], .08, 4, True), s), G, lift=.006),
              panel("win_b", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(.70, 1.14), (1.40, 1.14), (1.40, 1.62), (.70, 1.62)], .08, 4, True), s), G, lift=.006),
              panel("stripe_b", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(.62, .88), (1.50, .88), (1.50, 1.02), (.62, 1.02)], .03, 2, True), s), A, lift=.005),
              panel("stripe_f", t, (s * .8, 0, 0), (s, 0, 0), side(fillet([(-1.20, .88), (-.32, .88), (-.32, 1.02), (-1.20, 1.02)], .03, 2, True), s), A, lift=.005),
              seam("door", t, (s * .8, 0, 0), (s, 0, 0), [(s * y, z) for y, z in ((-.66, .46), (-.29, .46), (-.29, 1.66))], mat("seam", "#4E7D90", .8), .006),
              box("handle", (.03, .14, .032), (s * .752, -.42, .80), D, .012, 2),
              blob("mirror", (.13, .09, .20), (s * .85, -1.10, 1.24), D, 2), limb("arm", [(s * .72, -1.02, 1.22), (s * .83, -1.08, 1.24)], .016, D, 8, 1)]
    P += [panel("win_m", t, (-.8, 0, 0), RIGHT, side(fillet([(-.22, 1.14), (.58, 1.14), (.58, 1.62), (-.22, 1.62)], .08, 4, True), -1), G, lift=.006),
          panel("stripe_m", t, (-.8, 0, 0), RIGHT, side(fillet([(-.24, .88), (.54, .88), (.54, 1.02), (-.24, 1.02)], .03, 2, True), -1), A, lift=.005)]
    P += arches(t, .8, (-.98, 1.0), .28, B)
    P += [sign("plate", (0, -1.672, .38), FRONT, .30, .11, "plate_angkot", .014, lift=.006), sign("plate_r", (0, 1.703, .385), BACK, .30, .11, "plate_angkot", .014, lift=.006)]
    node(P, "body", limit=5700)
    car_wheels(.665, -.98, 1.0, .28, .19, A)
    mark("rider", (-.34, -.45, .72))
    mark("passenger", (-.44, .30, .89), rad(90)); mark("passenger_2", (-.44, .90, .89), rad(90)); mark("door", (1.0, .16, 0), rad(-90))


def bajaj():
    B, A, D = mat("paint_body", "#4F86A6", .5), mat("paint_accent", "cream", .55), dark()
    I, S = mat("interior", "#CDB994", .9), mat("vinyl_seat", "#8E4B3F", .8)
    body = loft("shell", [(0, -1.02, .60, .20, .17, 2.6), (0, -.92, .71, .33, .32, 3), (0, -.66, .91, .49, .62, 3.8), (0, -.35, .95, .56, .69, 4.8),
                          (0, .30, .95, .60, .69, 5.2), (0, .82, .94, .61, .67, 5), (0, 1.02, .88, .55, .57, 4)], B, seg=36, sub=4, cap=.35)
    t = bvh(body)
    body = cut(body, box("cab", (.96, 1.32, 1.0), (0, .20, .46), I, .06, 2))
    body = cut(body, box("open_f", (1.6, .46, .86), (0, -.19, .58), I, .12, 4))
    body = cut(body, box("open_r", (1.6, .54, .84), (0, .40, .60), I, .12, 4))
    G = glass()
    roof = loft("roof", [(0, -.66, 1.50, .43, .085, 3), (0, -.40, 1.565, .555, .11, 3.6), (0, .30, 1.585, .615, .115, 4), (0, .86, 1.55, .61, .13, 4), (0, 1.06, 1.42, .55, .12, 3.4)],
                mat("canvas_roof", "#E6D3AE", .95), seg=26, sub=4)
    P = [body, roof,
         panel("windshield", t, (0, -.75, 1.19), (0, -1, .35), fillet([(-.33, -.21), (.33, -.21), (.37, .20), (-.37, .20)], .08, 4, True), G, lift=.007),
         panel("rear_win", t, (0, 1.0, 1.18), BACK, rrect(.60, .24, .08, 4), G, lift=.007),
         panel("band_f", t, (0, -.95, .90), (0, -1, .25), fillet([(-.21, -.035), (.21, -.035), (.27, .035), (-.27, .035)], .03, 3, True), A, lift=.008),
         box("driver_seat", (.52, .30, .10), (0, .02, .70), S, .04), box("driver_box", (.44, .24, .25), (0, .02, .46), D, .03, 2),
         box("bench", (.90, .36, .11), (0, .66, .69), S, .04), box("bench_box", (.90, .32, .24), (0, .69, .46), wood_box(), .02, 1), box("floor", (.92, 1.26, .012), (0, .20, .461), D, .004, 1), box("bench_back", (.90, .09, .42), (0, .83, .80), S, .04, 2, (rad(8), 0, 0)),
         loft("skirt", [(0, -.42, .30, .42, .06, 4), (0, .2, .30, .54, .07, 5), (0, .92, .33, .54, .07, 4)], D, seg=18),
         limb("rail", [(-.5, .13, 1.06), (.5, .13, 1.06)], .018, metal(), 8, 1),
         limb("muffler", [(-.30, .80, .27), (-.30, 1.10, .27)], .045, metal(), 12, 1)]
    for s in (1, -1):
        P += [panel("tail_lamp", t, (s * .43, 1.0, .74), (s * .3, 1, 0), rrect(.10, .16, .045, 4), tail(), lift=.010),
              panel("sein", t, (s * .25, -.92, .80), (s * .6, -1, .1), ellipse(.075, .075, 14), mat("glow_sein", "#E58F3A", .4, glow=.3), rings=2, lift=.012),
              panel("stripe", t, (s * .6, 0, 0), (s, 0, 0), side(fillet([(-.40, .47), (.70, .47), (.70, .535), (-.40, .535)], .028, 3, True), s), A, lift=.006),
              limb("mirror_arm", [(s * .43, -.66, 1.02), (s * .58, -.74, 1.10)], .013, D, 6, 1), blob("mirror", (.13, .06, .11), (s * .62, -.75, 1.13), D, 2)]
        arc = [(s * .56, .66 - .30 * math.cos(rad(a)), .25 + .29 * math.sin(rad(a))) for a in (0, 35, 90, 145, 180)]
        P.append(limb("fender", arc, [.075, .095, .10, .095, .075], B, 14, 4, flat=.40))
    P += [sign("plate_r", (0, 1.13, .56), BACK, .30, .11, "plate_bajaj", .014, on=t, lift=.012)]
    node(P, "body", limit=5700)
    # Setang di dalam kabin, roda depan ikut belok.
    st = [limb("bar", [(-.24, -.36, .98), (0, -.42, 1.0), (.24, -.36, .98)], .016, metal(), 8, 3), limb("column", [(0, -.42, 1.0), (0, -.62, .55)], .024, D, 8, 1)]
    for s in (1, -1):
        st.append(limb("grip", [(s * .15, -.385, .99), (s * .26, -.355, .98)], .024, rubber(), 10, 1))
    hl = blob("lamp_body", (.22, .16, .22), (0, -1.06, .66), B, 3)
    st += [hl, panel("headlamp", hl, (0, -1.1, .66), FRONT, ellipse(.175, .175, 22), lamp(), lift=.007), limb("fork", [(0, -.62, .56), (0, -.72, .46)], .05, D, 10, 1)]
    for s in (1, -1):
        st.append(limb("fork", [(s * .09, -.70, .46), (s * .085, -.80, .24)], .024, D, 8, 1))
    ax = empty("steer_axis", (0, -.62, .56), (rad(-16), 0, 0))
    stn = clay.join(st, "steer"); attach(stn, ax)
    wheel("wheel_front", (0, -.80, .24), .24, .13, A, 5, parent=stn, disc=True)
    for k, s in (("L", 1), ("R", -1)):
        wheel(f"wheel_rear_{k}", (s * .555, .66, .24), .24, .13, A, 5, disc=True)
        attach(mark(f"grip_{k}", (s * .20, -.37, .985)), stn)
    mark("rider", (0, .02, .80)); mark("passenger", (.22, .62, .80)); mark("passenger_2", (-.22, .62, .80))


def sepeda():
    F, A, D, M = mat("paint_body", "#C76B4A", .5), mat("paint_accent", "cream", .6), dark(), metal()
    fy, ry, R = -.56, .46, .27
    head_t, head_b, bb, seat_top = (0, -.375, .66), (0, -.425, .50), (0, .02, .27), (0, .13, .55)
    P = [limb("down", [head_b, (0, -.20, .33), bb], .026, F, 10, 4), limb("top", [head_t, (0, -.18, .47), (0, .085, .40)], .022, F, 10, 4),
         limb("seat_tube", [bb, seat_top], .024, F, 10, 1), limb("post", [seat_top, (0, .145, .60)], .015, M, 8, 1), limb("head", [head_t, head_b], .032, F, 12, 1),
         loft("saddle", [(0, -.04, .592, .032, .022, 2.4), (0, .05, .592, .055, .026, 2.6), (0, .15, .592, .105, .032, 2.6), (0, .22, .592, .085, .028, 2.4)], mat("vinyl_seat", "#8A5A3C", .8), seg=16),
         loft("chain", [(.055, -.06, .27, .012, .05, 2.4), (.055, .02, .27, .016, .078, 2.4), (.055, .25, .27, .013, .042, 3), (.055, ry, .27, .012, .05, 2.4)], A, seg=12)]
    for s in (1, -1):
        P += [limb("stay", [(s * .03, .03, .27), (s * .065, ry, R)], .014, F, 8, 1), limb("stay2", [(s * .025, .115, .49), (s * .065, ry, R)], .012, F, 8, 1),
              limb("rack_leg", [(s * .07, .56, .605), (s * .07, ry, R)], .009, M, 6, 1), limb("rack", [(s * .06, .20, .60), (s * .075, .30, .612), (s * .075, .64, .612)], .010, M, 6, 1)]
    for y in (.34, .44, .54, .64):
        P.append(limb("rack_bar", [(-.075, y, .612), (.075, y, .612)], .009, M, 6, 1))
    arc = [(0, ry - (R + .028) * math.cos(rad(a)), R + (R + .028) * math.sin(rad(a))) for a in (40, 80, 120, 170)]
    P += [limb("fender_r", arc, .048, A, 12, 4, flat=.3), blob("reflector", (.05, .03, .05), (0, .775, .36), tail(), 2)]
    node(P, "body")
    kickstand((.04, .10, .25), (.16, .16, .012), M)
    st = [limb("bar", [(-.31, -.285, .80), (-.20, -.33, .81), (0, -.375, .765), (.20, -.33, .81), (.31, -.285, .80)], .013, M, 8, 4), limb("stem", [head_t, (0, -.365, .77)], .018, M, 8, 1),
          blob("bell", (.055, .055, .05), (.12, -.355, .825), M, 2)]
    for s in (1, -1):
        st += [limb("grip", [(s * .225, -.325, .808), (s * .27, -.305, .803), (s * .325, -.28, .80)], .023, mat("vinyl_seat", "#8A5A3C", .8), 10, 2),
               limb("fork", [(s * .03, -.435, .48), (s * .055, -.475, .42), (s * .06, fy, R)], .016, F, 8, 3)]
    st.append(limb("crown", [(-.035, -.43, .49), (.035, -.43, .49)], .022, F, 8, 1))
    arc = [(0, fy - (R + .028) * math.cos(rad(a)), R + (R + .028) * math.sin(rad(a))) for a in (30, 70, 110, 145)]
    st.append(limb("fender", arc, .048, A, 12, 4, flat=.3))
    wicker = mat("wicker", "#C79A62", .95)
    bs = loft("basket", [(0, -.56, .605, .105, .075, 4), (0, -.565, .70, .13, .095, 4), (0, -.57, .77, .14, .10, 4)], wicker, axis="Z", seg=20, sub=2, cap=.06)
    st += [bs, panel("inside", bs, (0, -.57, .78), (0, 0, 1), rrect(.24, .165, .05, 3), mat("wicker_dark", "#7E5A36", .95), up=(0, -1, 0), rings=2, lift=.002)]
    st.append(limb("bracket", [(0, -.40, .70), (0, -.48, .69)], .014, M, 6, 1))
    for z, k in ((.63, .85), (.68, .93), (.73, .98), (.78, 1.02)):
        ol = [(x * k, y * k - .567) for x, y in rrect(.28, .20, .06, 3)]
        st.append(limb("weave", [(x, y, z) for x, y in ol + ol[:1]], .010, wicker, 5, 1, cap=False))
    lampb = blob("lamp_body", (.09, .08, .09), (0, -.47, .555), M, 2)
    st += [lampb, panel("headlamp", lampb, (0, -.5, .555), FRONT, ellipse(.066, .066, 12), lamp(), rings=2)]
    steering(st, (0, -.40, .60), 17, dict(name="wheel_front", at=(0, fy, R), R=R, width=.055, hub=A, spokes=8, rim=.82))
    wheel("wheel_rear", (0, ry, R), R, .06, A, 8, rim=.82)
    # Pedal jadi node sendiri, porosnya sama: sumbu X.
    pd = [limb("axle", [(-.075, .02, .27), (.075, .02, .27)], .014, M, 8, 1)]
    for s in (1, -1):
        pd += [limb("crank", [(s * .075, .02, .27), (s * .08, .02 - s * .10, .27 - s * .07)], .012, M, 8, 1), box("pedal", (.09, .07, .025), (s * .125, .02 - s * .10, .2575 - s * .07), D, .01, 1)]
    node(pd, "pedals", (0, .02, .27))
    mark("rider", (0, .10, .62)); mark("passenger", (0, .46, .62))


def cart_wheels(xs, y, R, hub, spokes=8):
    """Gerobak jalan ke samping (-X), jadi as rodanya diputar pakai induk `axle_*`."""
    for k, s in (("front", -1), ("back", 1)):
        ax = empty(f"axle_{k}", (xs, s * y, R), (0, 0, rad(90)))
        w = wheel(f"wheel_{k}", (0, 0, 0), R, .07, hub, spokes, rim=.78)
        w.parent = ax
        w.matrix_parent_inverse.identity()
    bpy.context.view_layer.update()


def cart_body(paint, trim, sign_tex, roof_mat):
    W = mat("wood", "wood", .85)
    P = [box("tray", (1.36, .62, .40), (0, 0, .38), paint, .04, 3), box("counter", (1.46, .70, .045), (0, 0, .775), W, .018, 2),
         box("base", (1.40, .64, .05), (0, 0, .345), W, .018, 2)]
    for x in (-.45, 0, .45):
        for y, r in ((-.316, 0), (.316, 0)):
            P.append(box("inset", (.36, .012, .26), (x, y, .45), trim, .006, 2))
    for x in (-.64, .64):
        for y in (-.28, .28):
            P.append(box("post", (.045, .045, .82), (x, y, .80), W, .012, 1))
    P += [box("roof", (1.60, .86, .05), (0, 0, 1.60), roof_mat, .022, 2), box("board", (1.44, .05, .40), (0, -.36, 1.64), W, .02, 2),
          sign("sign", (0, -.386, 1.84), FRONT, 1.36, .37, sign_tex, .03, lift=.005), sign("sign_b", (0, -.334, 1.84), BACK, 1.36, .37, sign_tex, .03, lift=.003)]
    # Gagang dorong di sisi kanan, dan kaki biar gerobaknya bisa mangkal.
    P.append(limb("handle", [(.62, -.26, .66), (.86, -.26, .74), (.98, -.24, .80), (.98, .24, .80), (.86, .26, .74), (.62, .26, .66)], .02, W, 10, 1))
    for y in (-.24, .24):
        P.append(box("leg", (.05, .05, .36), (.56, y, 0), W, .012, 1))
        P.append(blob("bracket", (.12, .06, .12), (-.22, y * 1.25, .33), W, 2))
    return P


def show_glass(x, w, z0, h):
    """Etalase kaca. Dibuat tembus pandang tipis supaya isinya tetap kelihatan."""
    W, G = mat("wood_light", "#C08A56", .85), mat("glass_case", "#D3E4E0", .15, alpha=.22)
    P = [box("case_top", (w, .54, .035), (x, 0, z0 + h), W, .012, 1), box("shelf", (w - .04, .46, .02), (x, .02, z0 + h * .5), W, .006, 1)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            P.append(box("stick", (.032, .032, h), (x + sx * (w / 2 - .016), sy * .25, z0), W, .008, 1))
    P += [sign_glass((x, -.25, z0 + h / 2), FRONT, w - .05, h, G), sign_glass((x, .25, z0 + h / 2), BACK, w - .05, h, G)]
    for sx in (-1, 1):
        P.append(sign_glass((x + sx * (w / 2 - .016), 0, z0 + h / 2), (sx, 0, 0), .46, h, G))
    return P


def sign_glass(at, n, w, h, G):
    return panel("glass", None, at, n, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], G, lift=0, sink=0)


def bottle(x, y, z, color, cap, h=.17):
    return [turn("bottle", [(0, 0), (.032, 0), (.034, h * .55), (.014, h * .78), (.014, h * .9), (0, h * .9)], mat(f"sauce_{color[1:]}", color, .4), (x, y, z), .012, 14),
            turn("cap", [(0, 0), (.018, 0), (.012, h * .2), (0, h * .2)], mat(f"cap_{cap[1:]}", cap, .6), (x, y, z + h * .87), .004, 10)]


def gerobak_bakso():
    P = cart_body(mat("paint_body", "#5C93A8", .7), mat("paint_accent", "cream", .8), "bakso", mat("paint_roof", "red", .7))
    P += show_glass(-.36, .60, .80, .52)
    noodle, ball, green = mat("noodle", "#EBC765", .8), mat("food_ball", "#A98873", .8), mat("leaf_sawi", "#86A85A", .85)
    for x in (-.52, -.37, -.22):  # mi digulung di rak atas
        for k in range(3):
            P.append(torus("mie", .042 - k * .008, .017, noodle, (x, 0, 1.085 + k * .022), (0, 0, k), 14, 6))
    P.append(box("tray_ball", (.46, .30, .025), (-.36, 0, .80), metal(), .01, 1))
    for i in range(12):
        P.append(blob("ball", (.075, .075, .07), (-.54 + (i % 4) * .12, -.09 + i // 4 * .09, .855), ball, 2))
    for i in range(3):
        P.append(leaf("sawi", (-.50 + i * .13, .17, 1.08), (.2, -.2, 1), .14, .08, green, .6, segs=4))
    # Dandang kuah dengan tutup miring dan sendok sayur.
    M = metal()
    P += [turn("pot", [(0, 0), (.19, 0), (.20, .25), (.215, .26), (.205, .275), (.18, .262), (.175, .22), (0, .22)], M, (.30, .02, .80), .012, 28),
          turn("broth", [(0, 0), (.178, 0), (.178, .012), (0, .02)], mat("broth", "#C9925A", .3), (.30, .02, 1.02), .004, 24),
          turn("lid", [(0, .055), (.10, .045), (.20, .01), (.205, 0), (0, 0)], M, (.32, .17, 1.079), .01, 28, (rad(-6), 0, 0)),
          blob("knob", (.05, .05, .04), (.32, .177, 1.145), dark(), 2),
          limb("ladle", [(.24, -.02, 1.04), (.20, -.06, 1.18), (.17, -.09, 1.30)], .009, M, 6, 2)]
    for a in (0, 180):
        P.append(torus("ear", .035, .010, M, (.30 + .205 * math.cos(rad(a)), .02, 1.0), (rad(90), 0, 0), 12, 5))
    for i in range(4):
        P.append(blob("float", (.07, .07, .06), (.24 + (i % 2) * .11, -.04 + i // 2 * .11, 1.045), ball, 2))
    bowl_m = mat("ceramic", "white", .35)
    for i in range(4):
        P.append(turn("bowl", [(0, 0), (.035, 0), (.04, .01), (.075, .055), (.07, .055), (.03, .012), (0, .012)], bowl_m, (.575, -.12, .80 + i * .022), .004, 20))
    P += bottle(-.02, -.24, .80, "#3F2C26", "#B5483A") + bottle(.06, -.25, .80, "#B5483A", "#E9DDC2") + bottle(.14, -.25, .80, "#E8D9B0", "#7FA35B", .13)
    # Kursi plastik nyantol dan kentongan mangkok.
    P.append(box("towel", (.16, .02, .22), (.86, 0, .60), mat("cloth_towel", "cream", .95), .008, 2, (0, 0, rad(90))))
    node(P, "body", limit=7600)
    cart_wheels(-.22, .37, .30, mat("paint_roof", "red", .7))
    mark("seller", (.25, .62, 0), rad(0)); mark("push", (1.18, 0, 0), rad(-90)); mark("buyer", (0, -.75, 0), rad(180))


def fritter(kind, at, i):
    gold, crisp = mat("food_gold", "#D9973F", .85), mat("food_crisp", "#BD7430", .9)
    if kind == "bakwan":
        o = blob("bakwan", (.10, .09, .045), at, crisp, 2, (0, 0, i * 1.3))
        return [bend(o, lambda c: c + (c - V(at)).normalized() * .009 * math.sin(c.x * 160 + c.y * 130 + i))]
    if kind == "tahu":
        return [box("tahu", (.075, .075, .055), at, gold, .018, 2, (0, 0, i * .7))]
    return [limb("pisang", [V(at) + V((-.05, 0, .02)), V(at) + V((0, .012, .026)), V(at) + V((.05, 0, .02))], [.016, .026, .016], gold, 8, 2)]


def gerobak_gorengan():
    P = cart_body(mat("paint_body", "#D9833F", .7), mat("paint_accent", "cream", .8), "gorengan", mat("paint_roof", "#6E8052", .7))
    P += show_glass(-.32, .68, .80, .50)
    P.append(box("tray", (.62, .42, .03), (-.32, 0, .80), metal(), .01, 1))
    for i in range(12):
        P += fritter("tahu" if i % 4 < 2 else "bakwan", (-.55 + (i % 4) * .15, -.12 + i // 4 * .115, .835), i)
    for i in range(8):
        P += fritter("pisang", (-.54 + (i % 4) * .145, -.08 + i // 4 * .13, 1.06), i)
    M, D = metal(), dark()
    # Kompor dan wajan penuh minyak panas.
    P += [turn("stove", [(0, 0), (.17, 0), (.15, .09), (0, .09)], D, (.32, 0, .80), .015, 20),
          turn("wok", [(0, 0), (.10, .012), (.20, .07), (.245, .13), (.232, .135), (.19, .085), (0, .06)], mat("metal_wok", "#6E6868", .5, .4), (.32, 0, .88), .008, 28),
          turn("oil", [(0, 0), (.205, 0), (.205, .006), (0, .008)], mat("oil", "#E0B04A", .2), (.32, 0, .985), .003, 24),
          limb("strainer", [(.30, .05, 1.0), (.40, .20, 1.14), (.46, .30, 1.26)], .010, M, 6, 2)]
    for a in (0, 180):
        P.append(torus("ear", .035, .010, M, (.32 + .25 * math.cos(rad(a)), 0, 1.02), (0, 0, 0), 12, 5))
    for i in range(6):
        a = i * TAU / 6
        P += fritter(("bakwan", "tahu")[i % 2], (.32 + .12 * math.cos(a), .12 * math.sin(a), .975), i)
    cabe = mat("food_chili", "#7FA35B", .7)
    P.append(turn("cup", [(0, 0), (.05, 0), (.06, .08), (.05, .08), (.042, .02), (0, .02)], mat("ceramic", "white", .35), (.60, -.24, .80), .005, 16))
    for i in range(6):
        a = i * 1.05
        P.append(limb("cabe", [(.60 + .02 * math.cos(a), -.24 + .02 * math.sin(a), .85), (.60 + .045 * math.cos(a), -.24 + .045 * math.sin(a), .925)], [.010, .004], cabe, 6, 1))
    P += bottle(.10, -.26, .80, "#B5483A", "#E9DDC2")
    # Kantong kertas nyantol di tiang.
    for i in range(3):
        P.append(box("bag", (.13, .02, .18), (.655 + i * .022, -.31, .86), mat("paper", "#CBA777", .95), .006, 1, (0, 0, rad(90))))
    node(P, "body", limit=7600)
    cart_wheels(-.22, .37, .30, mat("paint_accent", "cream", .8))
    mark("seller", (.25, .62, 0)); mark("push", (1.18, 0, 0), rad(-90)); mark("buyer", (0, -.75, 0), rad(180))


PROPS = {f.__name__: f for f in (motor_a, motor_b, motor_ojol, mobil, angkot, bajaj, sepeda, gerobak_bakso, gerobak_gorengan)}
if __name__ == "__main__":
    run(PROPS)
