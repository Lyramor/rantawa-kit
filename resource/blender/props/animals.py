"""Kucing gang dan ayam kampung. Badannya sculpt, belang dan wajahnya panel."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import *  # noqa: E402,F403


def cat_head(c, fur, inner, look=(0, -1, 0), roll=0.0, sleepy=False, patch=None):
    """Kepala kucing besar dan bulat, menghadap `look`, titik tengah `c`."""
    parts = [blob("h", (.225, .195, .185), (0, 0, 0), None), blob("cheek", (.12, .11, .10), (.052, -.052, -.035), None), blob("cheek", (.12, .11, .10), (-.052, -.052, -.035), None),
             blob("muzzle", (.09, .07, .06), (0, -.088, -.034), None)]
    for s in (1, -1):
        parts.append(limb("ear", [(s * .062, .012, .05), (s * .082, .012, .095), (s * .090, .008, .135)], [.046, .032, .009], None, 10, 3, flat=.75))
    head = sculpt("head", parts, fur, .010, 5, 1500)
    P = [head]
    ink, nose, cream = mat("eye_ink", "ink", .25), mat("cat_nose", "#C97F78", .6), mat("fur_cream", "cream", .95)
    P.append(panel("muzzle_patch", head, (0, -.1, -.036), (0, -1, 0), ellipse(.098, .072, 16), cream, lift=.0025))
    for s in (1, -1):
        P.append(panel("ear_in", head, (s * .080, 0, .096), (s * .12, -1, .05), fillet([(-.021, -.024), (.021, -.024), (s * .005, .030)], .012, 3, True), inner, lift=.003, rings=2))
        if sleepy:
            P.append(seam("lid", head, (s * .052, -.1, .012), (s * .3, -1, 0), [(-.022, .004), (-.012, -.006), (0, -.009), (.012, -.006), (.022, .004)], ink, .0042, step=1, seg=6))
        else:
            e = panel("eye", head, (s * .052, -.1, .014), (s * .3, -1, .05), ellipse(.040, .046, 18), ink, lift=.004)
            P += [e, panel("glint", e, (s * .052, -.1, .014), (s * .3, -1, .05), [(x + .008, y + .011) for x, y in ellipse(.014, .014, 10)], mat("eye_glint", "white", .3, glow=.2), lift=.003, rings=1, sink=.002)]
        for k in (-1, 1):
            P.append(limb("whisker", [(s * .055, -.098, -.032 + k * .007), (s * .10, -.108, -.030 + k * .014), (s * .142, -.100, -.034 + k * .024)], [.0018, .0016, .0010], cream, 4, 2, cap=False))
    t = bvh(P[:2])
    P.append(panel("nose", t, (0, -.13, -.020), (0, -1, .2), fillet([(-.013, .007), (.013, .007), (0, -.010)], .005, 3, True), nose, lift=.006, rings=2))
    P.append(seam("mouth", t, (0, -.13, -.044), (0, -1, 0), [(-.022, .003), (-.013, -.006), (-.004, -.002), (0, .010), (.004, -.002), (.013, -.006), (.022, .003)], ink, .0028, step=1, seg=5))
    if patch:
        for x in (-.030, 0, .030):  # belang dahi
            P.append(panel("brow", t, (x, -.06, .073), (x * 3, -.75, 1), rrect(.013, .046 if x else .060, .006, 3), patch, lift=.0025, rings=2))
        for s in (1, -1):
            for z in (-.002, -.030):
                P.append(panel("cheek_stripe", t, (s * .105, -.03, z), (s, -.35, 0), rrect(.050, .012, .006, 3), patch, lift=.0025, rings=2))
    head = clay.join(P, "head")
    yaw = math.atan2(look[0], -look[1])
    head.data.transform(Matrix.Translation(V(c)) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Rotation(roll, 4, "Y") @ Matrix.Rotation(math.asin(look[2]), 4, "X").inverted())
    return head


def kucing_a():
    """Kucing oren, duduk manis. Ekornya node sendiri biar bisa dikibas."""
    fur, dark_f, cream, pink = mat("fur_orange", "#DB9450", .95), mat("fur_stripe", "#B86F35", .95), mat("fur_cream", "cream", .95), mat("cat_nose", "#C97F78", .6)
    parts = [blob("rump", (.235, .23, .20), (0, .055, .10), None), blob("chest", (.165, .16, .20), (0, -.035, .185), None), blob("neck", (.13, .12, .12), (0, -.045, .255), None)]
    for s in (1, -1):
        parts += [blob("thigh", (.095, .15, .125), (s * .085, .015, .068), None), blob("foot", (.062, .10, .045), (s * .092, -.065, .023), None),
                  limb("leg", [(s * .042, -.075, .18), (s * .042, -.092, .10), (s * .040, -.095, .035)], [.040, .033, .031], None, 10, 3), blob("paw", (.066, .082, .046), (s * .040, -.108, .023), None)]
    body = sculpt("body", parts, fur, .010, 6, 2300)
    bend(body, lambda v: V((v.x, v.y, max(v.z, 0))))
    t = bvh(body)
    P = [body, panel("bib", t, (0, -.1, .195), (0, -1, .1), ellipse(.105, .135, 20), cream, lift=.003)]
    for i, (y, z, w) in enumerate(((.02, .235, .11), (.075, .195, .13), (.125, .145, .13))):  # belang punggung
        P.append(panel("stripe", t, (0, y, z), (0, .7, 1), rrect(w, .020, .010, 4), dark_f, up=(0, -1, 1), lift=.003, rings=4))
        for s in (1, -1):
            P.append(panel("side_stripe", t, (s * .1, y + .01, .13 - i * .012), (s, .3, .25), rrect(.018, .070, .009, 4), dark_f, lift=.003))
    for s in (1, -1):
        P.append(panel("sock", t, (s * .040, -.13, .028), (0, -1, .3), ellipse(.050, .034, 14), cream, lift=.003, rings=2))
    node(P, "body")
    h = cat_head((0, -.065, .355), fur, pink, (0, -1, 0), rad(4), patch=dark_f)
    node(h, "head", (0, -.05, .28))
    tail_pts = [(.03, .14, .04), (.13, .15, .032), (.20, .06, .030), (.19, -.05, .030), (.12, -.115, .034)]
    tl = [limb("tail", tail_pts, [.034, .032, .030, .029, .026], fur, 12, 4), blob("tip", (.062, .058, .058), (.115, -.118, .035), cream, 2)]
    node(tl, "tail", tail_pts[0])


def kucing_b():
    """Kucing abu-putih, rebahan sambil merem. Peliharaan resmi satu gang."""
    fur, dark_f, cream, pink = mat("fur_grey", "#A8A099", .95), mat("fur_stripe", "#7D7570", .95), mat("fur_cream", "cream", .95), mat("cat_nose", "#C97F78", .6)
    parts = [blob("rump", (.21, .20, .175), (.105, .03, .085), None), blob("belly", (.27, .175, .15), (0, .015, .073), None), blob("chest", (.17, .165, .155), (-.11, 0, .078), None),
             blob("thigh", (.13, .095, .12), (.12, -.055, .060), None), blob("neck", (.12, .12, .12), (-.155, -.01, .105), None),
             limb("fl", [(-.13, -.045, .045), (-.17, -.12, .030), (-.175, -.165, .026)], [.036, .029, .028], None, 10, 3), limb("fl2", [(-.08, -.055, .040), (-.095, -.125, .028), (-.10, -.16, .025)], [.036, .028, .027], None, 10, 3),
             blob("hf", (.105, .058, .046), (.075, -.115, .023), None)]
    body = sculpt("body", parts, fur, .010, 6, 2300)
    bend(body, lambda v: V((v.x, v.y, max(v.z, 0))))
    t = bvh(body)
    P = [body, panel("belly_patch", t, (-.005, -.1, .045), (0, -1, .15), ellipse(.12, .055, 18), cream, lift=.003)]
    for i, x in enumerate((-.06, .0, .06, .12)):
        P.append(panel("stripe", t, (x, .02, .16), (0, .15, 1), rrect(.022, .115, .011, 4), dark_f, up=(0, 1, 0), lift=.003, rings=4))
    for x, y in ((-.175, -.18), (-.10, -.175)):
        P.append(panel("sock", t, (x, y, .028), (0, -1, .3), ellipse(.042, .032, 12), cream, lift=.003, rings=2))
    node(P, "body")
    h = cat_head((-.205, -.055, .155), fur, pink, (-.42, -.90, -.10), rad(-13), sleepy=True, patch=dark_f)
    node(h, "head", (-.155, -.01, .13))
    pts = [(.19, .05, .045), (.265, -.02, .032), (.25, -.115, .030), (.17, -.175, .030), (.08, -.185, .030)]
    node([limb("tail", pts, [.032, .031, .030, .029, .026], fur, 12, 4), blob("tip", (.062, .056, .056), (.075, -.185, .030), cream, 2)], "tail", pts[0])


def ayam():
    """Ayam jago kampung, montok, ekornya node sendiri."""
    body_c, wing_c, neck_c = mat("feather_body", "#C27A45", .95), mat("feather_wing", "#7A4B33", .95), mat("feather_neck", "#E2B062", .95)
    red, yel, ink = mat("comb", "#C4483A", .7), mat("beak", "#E2B04A", .6), mat("eye_ink", "ink", .25)
    b = sculpt("b", [blob("a", (.17, .25, .185), (0, .02, .205), None), blob("c", (.135, .13, .16), (0, -.075, .225), None), blob("t", (.10, .12, .10), (0, .13, .245), None)], body_c, .010, 5, 1500)
    neck = loft("neck", [(0, -.065, .235, .080, .072, 2.2), (0, -.095, .305, .056, .052, 2.2), (0, -.105, .375, .045, .045, 2.1), (0, -.108, .405, .043, .046, 2)], neck_c, axis="Z", seg=18, sub=3, cap=1)
    P = [b, neck]
    for i in range(14):  # kerah bulu
        a = i * TAU / 14
        P.append(leaf("hackle", (.045 * math.cos(a), -.098 + .042 * math.sin(a), .325), (math.cos(a) * .8, math.sin(a) * .8 - .1, -1), .125, .042, neck_c, -.15, up=(math.cos(a), math.sin(a), .3), segs=4, fold=-.2))
    beak = limb("beak", [(0, -.142, .403), (0, -.172, .398), (0, -.196, .386)], [.019, .013, .003], yel, 10, 2)
    P.append(beak)
    for i, (y, z, s) in enumerate(((-.142, .455, .034), (-.117, .470, .042), (-.090, .464, .038), (-.068, .447, .028))):
        P.append(blob("comb", (.020, s, s * 1.35), (0, y, z), red, 2))
    for s in (1, -1):
        P.append(blob("wattle", (.016, .026, .046), (s * .013, -.142, .362), red, 2))
        P.append(panel("face", neck, (s * .05, -.118, .402), (s, -.4, 0), ellipse(.048, .042, 14), red, lift=.003, rings=2))
        P.append(blob("eye", (.012, .020, .020), (s * .0445, -.126, .408), ink, 2))
        w = sculpt("wing", [blob("w", (.05, .165, .115), (s * .080, .025, .225), None), blob("w2", (.04, .11, .07), (s * .078, .10, .225), None)], wing_c, .010, 4, 420)
        P.append(w)
        for k in range(4):
            P.append(leaf("flight", (s * .097, .03 + k * .012, .245 - k * .022), (s * .10, 1, -.12), .15 - k * .012, .040, wing_c, .1, up=(s, 0, .25), segs=4, fold=-.2))
        P.append(limb("thigh", [(s * .050, .010, .165), (s * .052, .004, .105)], [.046, .024], body_c, 10, 2))
        P.append(limb("shank", [(s * .052, .004, .115), (s * .052, .010, .012)], .0105, yel, 8, 1))
        for a in (-32, 0, 32):
            P.append(limb("toe", [(s * .052, .008, .014), (s * .052 + .062 * math.sin(rad(a)), .008 - .066 * math.cos(rad(a)), .009)], [.011, .008], yel, 7, 1))
        P.append(limb("spur", [(s * .052, .010, .014), (s * .052, .050, .009)], [.010, .007], yel, 7, 1))
    node(P, "body")
    T = []
    cols = [mat("feather_tail", "#3F6463", .8), mat("feather_tail_b", "#56807A", .8)]
    for i in range(11):  # lengkung ekor
        s = (i % 2) * 2 - 1
        k = i / 10
        pts = [V((s * .012, .165, .265)), V((s * (.02 + .03 * k), .205 + .02 * k, .385 - .05 * k)), V((s * (.03 + .05 * k), .285 + .01 * k, .425 - .10 * k)), V((s * (.035 + .06 * k), .345, .355 - .13 * k)), V((s * (.035 + .06 * k), .355, .27 - .13 * k))]
        T.append(limb("sickle", pts, [.016, .023, .024, .018, .004], cols[i % 2], 7, 3, flat=.35 if False else .8))
    node(T, "tail", (0, .16, .265))


PROPS = {f.__name__: f for f in (kucing_a, kucing_b, ayam)}
if __name__ == "__main__":
    run(PROPS)
