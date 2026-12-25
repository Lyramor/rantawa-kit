"""Minimarket SERBA DEKAT bagian dalam: 4,6 x 3,8 m, muka kaca di -Y (glTF +Z).

    Blender -b --factory-startup -P minimarket_interior.py -- [shot ...|none]

Lemari pendinginnya di dinding belakang karena adegannya memang orang bengong di
depan kulkas. Tiap lemari node sendiri: kamera bisa ditaruh di tempatnya, jadi
kelihatan muka orang dari dalam kulkas. Tengah ruangan sengaja dibiarkan kosong.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

S = "minimarket"
H, W, D = 2.6, 2.3, 1.9
E, WST, N = PI / 2, -PI / 2, PI
c.reset()

# ------------------------------------------------------------ ruangan
two = [(H - .42, "paint_cream"), (H - .36, "plastic_yellow"), (H, "paint_teal")]
with group("floor"):
    uv_box(c.box("slab", (2 * W + .2, 2 * D + .2, .1), (0, 0, -.1), None, 0), 1.0, material=T("shop_floor", .45))
with group("wall_n"):
    wall((-W - .1, D, 0), (1, 0), 2 * W + .2, H, .1, (0, 1), (), two)
    art(S, "promo", .42, (1.42, D - .008, 1.45))
    art(S, "ac_note", .36, (1.94, D - .008, 1.50), curl=.02)
with group("wall_w"):
    wall((-W, -D, 0), (0, 1), 2 * D, H, .1, (-1, 0), (), two)
with group("wall_e"):
    wall((W, -D, 0), (0, 1), 2 * D, H, .1, (1, 0), (), two)
    art(S, "cashier", 1.0, (W - .012, -.35, 1.98), (0, 0, -PI / 2))
    # Rak belakang kasir.
    for z in (1.05, 1.38):
        c.box("shelf", (.20, 1.5, .025), (W - .11, -.35, z), M("white"), .006)
        for i in range(9):
            col = ("plastic_red", "plastic_blue", "plastic_yellow", "plastic_teal", "plastic_pink")[(i * 2 + (z > 1.2)) % 5]
            c.box("pack", (.10, .11, (.15, .19, .13)[i % 3]), (W - .11, -1.0 + i * .163, z + .026), M(col), .012)
with group("wall_s"):
    # Muka kaca dengan pintu geser. Satu node, disembunyikan kalau kamera mundur ke jalan.
    wall((-W - .1, -D, 0), (1, 0), 2 * W + .2, H, .1, (0, -1), [(.25, .30, 2.55, 2.15), (2.85, 0, 4.35, 2.15)], two)
    for x0, x1, z0 in ((-W + .15, .15, .30), (.45, 1.95, 0)):
        mid = (x0 + x1) / 2
        for x in (x0 + .025, mid, x1 - .025):
            c.box("mullion", (.05, .06, 2.15 - z0), (x, -D - .05, z0), M("metal_steel"), .010)
        for z in (z0, 2.10):
            c.box("rail", (x1 - x0, .06, .05), (mid, -D - .05, z), M("metal_steel"), .010)
        c.box("glass", (x1 - x0 - .04, .006, 2.05 - z0), (mid, -D - .05, z0 + .05), M("glass_clear"), 0)
    for x in (1.13, 1.27):
        c.box("push", (.03, .05, .40), (x, -D + .01, .75), M("plastic_red"), .010)
with group("ceiling"):
    c.box("slab", (2 * W + .2, 2 * D + .2, .06), (0, 0, H), M("paint_ceiling"), 0)
    for x in (-1.15, 1.15):
        c.box("case", (.20, 2.4, .05), (x, -.2, H - .05), M("white"), .012)
        c.box("tube", (.12, 2.3, .02), (x, -.2, H - .068), M("glow_tube"), .008)
with group("ac_unit", (-W + .13, -.55, 1.93), yaw=E):
    # Bintang tamunya: tanpa AC ini tidak ada cerita.
    c.box("body", (.92, .24, .29), (0, 0, 0), M("white"), .05, 4)
    c.box("slot", (.80, .02, .05), (0, -.115, .03), M("plastic_dark"), .008)
    c.box("flap", (.80, .10, .012), (0, -.155, .025), M("white"), .005, rot=(.5, 0, 0))
    c.box("led", (.03, .01, .012), (.36, -.121, .13), M("glow_cool"), .003)

# ------------------------------------------------------------ lemari pendingin
KINDS = (("tea", "plastic_yellow"), ("plastic_yellow", "plastic_green"), ("glass_blue", "plastic_blue"), ("chili", "white"), ("leaf_c", "plastic_red"))
CW, CD, CHH = 1.02, .62, 1.96
for u in range(3):
    ux = -1.72 + u * (CW + .01)
    with group(f"chiller_{u + 1}", (ux, D - CD / 2 - .02, 0)):
        for x in (-1, 1):
            c.box("side", (.05, CD, CHH), (x * (CW / 2 - .025), 0, 0), M("plastic_teal"), .016, 2)
        c.box("back", (CW - .06, .03, CHH - .1), (0, CD / 2 - .02, .05), M("white"), .004)
        c.box("bottom", (CW, CD, .20), (0, 0, 0), M("plastic_teal"), .016, 2)
        c.box("top", (CW, CD, .26), (0, 0, CHH - .26), M("plastic_teal"), .016, 2)
        for k in range(4):
            c.box("grill", (.78, .010, .012), (0, -CD / 2 - .001, .05 + k * .028), M("plastic_dark"), .004)
        for x in (-1, 1):
            c.box("light", (.022, .025, 1.42), (x * .445, -.21, .23), M("glow_fridge"), .006)
        for s, z in enumerate((.21, .60, .98, 1.36)):
            c.box("shelf", (CW - .10, CD - .14, .012), (0, .02, z), M("white"), .004)
            if s:
                art(S, "price", CW - .14, (0, -.222, z + .004), height=.032)
            for i in range(8):
                k = (i // 2 + s * 2 + u) % 5
                mt, cap = KINDS[k]
                x, hh, r = -.385 + i * .110, (.26, .23, .28, .22)[(s + i // 2 + u) % 4], .040
                c.lathe("b", [(0, 0), (r * .9, 0), (r, .01), (r, hh * .6), (.016, hh * .84), (.016, hh * .9)], (x, -.12, z + .012), M(mt), 10)
                c.lathe("bc", [(.019, hh * .88), (.019, hh * .98), (0, hh)], (x, -.12, z + .012), M(cap), 7)
                label("warung", f"drink_{k}", r + .0007, z + .012 + hh * .20, hh * .32, (x, -.12, 0), 2.4, 5)
                c.lathe("b", [(0, 0), (r * .95, 0), (r * .95, hh * .6), (.016, hh * .84), (0, hh * .95)], (x, .05, z + .012), M(mt), 7)
    with group(f"chiller_door_{u + 1}", (CW / 2 - .02, -CD / 2 - .02, .22), parent=node(f"chiller_{u + 1}")):
        w = CW - .04
        for z in (0, 1.43):
            c.box("rail", (w, .035, .05), (-w / 2, 0, z), M("white"), .010)
        for x in (-.025, -w + .025):
            c.box("stile", (.05, .035, 1.48), (x, 0, 0), M("white"), .010)
        c.box("glass", (w - .09, .006, 1.39), (-w / 2, 0, .045), M("glass_clear"), 0)
        c.tube("handle", [(-w + .035, -.018, .50), (-w + .035, -.06, .53), (-w + .035, -.06, .92), (-w + .035, -.018, .95)], .012, M("metal_steel"), 8)
with group("cooler_sign", (-1.72 + CW + .01, D - CD - .025, CHH + .02)):
    c.box("board", (3.06, .06, .385), (0, .045, -.005), M("plastic_teal"), .012)
    art(S, "cooler", 3.0, (0, .0125, .19))

# ------------------------------------------------------------ rak camilan
rnd = random.Random(5)
def snack(i, at, yaw=0, w=.135, tilt=0):
    """Bungkus ciki: bantal pipih bergambar di mukanya."""
    h = w * 1.33
    body = c.blob("bag", (w * .98, .062, h * .97), (0, 0, h / 2), M(("plastic_red", "plastic_yellow", "plastic_teal", "cloth_navy", "plastic_green", "terracotta")[i]), 2)
    reg = ATLAS[S][f"snack_{i}"]
    u0, v0, u1, v1 = reg["uv"]
    def fn(u, v):
        a, b = u * 2 - 1, v * 2 - 1
        return (a * w * .5, -.034 * max(0, (1 - a ** 4) * (1 - b ** 4)) ** .5 - .003, h * v)
    face = surface("face", 5, 6, fn, P(S, reg["page"]), lambda u, v: (u0 + (u1 - u0) * u, v0 + (v1 - v0) * v))
    for o in (body, face):
        c.place(o, at, (tilt, 0, yaw))


with group("snack_rack", (-W + .21, -.55, 0), yaw=E):
    L = 2.3
    c.box("base", (L, .40, .12), (0, 0, 0), M("plastic_red"), .012)
    c.box("back", (L, .03, 1.42), (0, .19, .1), M("white"), .008)
    for x in (-1, 1):
        c.box("end", (.03, .40, 1.44), (x * (L / 2 - .015), 0, .1), M("white"), .010)
    for s, z in enumerate((.12, .50, .85, 1.18)):
        c.box("shelf", (L - .04, .36 - .04 * s, .02), (0, .02 * s, z), M("white"), .005)
        for q in range(2):
            art(S, "price", L / 2 - .05, (-L / 4 + q * L / 2, -.181 + .04 * s, z + .008), height=.036)
        for i in range(14):
            snack((i // 3 + s * 2) % 6, (-1.04 + i * .16 + rnd.uniform(-.008, .008), -.09 + .03 * s, z + .022), rnd.uniform(-.10, .10), .142 if s else .152)

# ------------------------------------------------------------ meja kasir
with group("counter", (1.28, -.35, 0)):
    c.box("body", (.48, 1.62, .66), (0, 0, 0), M("paint_cream"), .025, 3)
    c.box("stripe", (.486, 1.626, .07), (0, 0, .40), M("plastic_red"), .008)
    c.box("stripe", (.486, 1.626, .025), (0, 0, .36), M("plastic_yellow"), .006)
    wood_box("top", (.54, 1.68, .04), (0, 0, .66), .014)
    # Permen di toples: godaan terakhir sebelum bayar.
    for i, m in enumerate(("plastic_pink", "plastic_yellow", "plastic_green")):
        y = -.62 + i * .16
        c.lathe("jar", [(0, 0), (.058, 0), (.062, .01), (.062, .12), (.05, .135), (0, .135)], (-.10, y, .70), M(m), 16)
        c.lathe("lid", [(.054, .13), (.056, .16), (0, .165)], (-.10, y, .70), M("plastic_red"), 16)
with group("register", (1.30, .12, .70), yaw=E):
    c.box("drawer", (.36, .34, .09), (0, 0, 0), M("plastic_dark"), .014)
    c.box("neck", (.05, .05, .14), (0, .06, .08), M("plastic_dark"), .008)
    c.box("screen", (.32, .035, .22), (0, .03, .19), M("plastic_dark"), .016, 3, rot=(-.18, 0, 0))
    c.box("display", (.27, .004, .17), (0, .008, .215), M("glow_cool"), .002, rot=(-.18, 0, 0))
    c.box("keys", (.24, .12, .02), (0, -.10, .09), M("plastic_grey"), .008)
with group("water_stack", (1.80, 1.50, 0)):
    # Kardus air mineral ditumpuk, seperti di semua minimarket.
    for z, y in ((0, 0), (.24, .01), (.48, -.012)):
        c.box("carton", (.46, .34, .235), (y, 0, z), M("carton") if "carton" in MATS else M("wood_light"), .012)
        c.box("tape", (.47, .05, .237), (y, 0, z), M("plastic_blue"), .010)
with group("basket_stack", (.62, -1.55, 0)):
    for k in range(4):
        c.box("rim", (.36, .25, .03), (0, 0, .15 + k * .05), M("plastic_red"), .012)
    c.box("tub", (.32, .21, .16), (0, 0, 0), M("plastic_red"), .02, 3)
    c.tube("grip", [(-.17, 0, .32), (-.13, 0, .42), (.13, 0, .42), (.17, 0, .32)], .010, M("plastic_dark"), 6)
with group("door_mat", (1.2, -1.52, 0)):
    c.box("mat", (.92, .46, .014), (0, 0, 0), M("plastic_dark"), .006)

# ------------------------------------------------------------ titik interaksi
c.mark("stand_cooler_a", (-1.18, .52, 0), N)
c.mark("stand_cooler_b", (-.42, .52, 0), N)
c.mark("stand_pay", (.62, -.35, 0), E)
c.mark("cashier", (1.86, -.30, 0), WST)
c.mark("stand_enter", (1.2, -1.45, 0), N)

finish("sets/minimarket_interior", 60000)

OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else c.GLB / "sets/preview"
OUT.mkdir(parents=True, exist_ok=True)
cool = [((-1.15, -.2, 2.45), 22, (.93, .97, 1), .8), ((1.15, -.2, 2.45), 22, (.93, .97, 1), .8), ((-.7, .9, 1.2), 5, (.85, .95, 1), .6)]
day = dict(fill=cool, sun=(58, 0, -22), sun_power=2.2, amb=.7)
two_men = lambda: (person((-1.18, .52, 0), N), person((-.42, .52, 0), N, "stand", "cloth_blue"))
SHOTS = dict(
    wide=lambda: (two_men(), person((1.86, -.3, 0), WST, "stand", "cloth_brick"), shoot(OUT / "minimarket_wide.jpg", (.9, -4.6, 1.5), (-.25, .4, 1.1), ("wall_s",), 26, **day)),
    cooler=lambda: (two_men(), shoot(OUT / "minimarket_cooler.jpg", (-.75, 1.62, 1.1), (-.80, .3, 1.08), ("chiller_1", "chiller_2", "chiller_door_1", "chiller_door_2", "wall_n"), 20, **day)),
    side=lambda: (two_men(), shoot(OUT / "minimarket_side.jpg", (1.1, .15, 1.25), (-1.3, .75, 1.05), (), 26, **day)),
    pay=lambda: (person((1.86, -.3, 0), WST, "stand", "cloth_brick"), shoot(OUT / "minimarket_pay.jpg", (-.7, -.9, 1.35), (1.6, -.3, 1.05), (), 26, **day)),
    top=lambda: (two_men(), shoot(OUT / "minimarket_top.jpg", (1.4, -7.2, 8.0), (0, 0, .4), ("ceiling", "wall_s"), 36, **day)),
)
want = [a for a in shots_wanted() if a in SHOTS or a == "none"] or list(SHOTS)
for k in want:
    if k == "none":
        break
    for o in [o for o in bpy.context.scene.objects if o.get("pv_keep")]:
        bpy.data.objects.remove(o)
    SHOTS[k]()
