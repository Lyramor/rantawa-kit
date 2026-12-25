"""Rumah-rumah Gang Kenari, musala, pos ronda, dan kios.

Tapak semua rumah 8 m ke belakang (y -4..4), muka di y = -4 yang jatuh persis di
garis gang. Yang punya teras, dinding rumahnya mundur dan pagarnya yang di garis.
Lebar tiap rumah ada di WIDTH; jakarta_layout.py memakainya buat menderet.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from jakarta_kit import *  # noqa: F403
from jakarta_kos import bulb, laundry

WIDTH = dict(house_mint=5.0, house_peach=4.2, house_bengkel=3.6, house_blue=5.0, house_betawi=6.0,
             house_narrow=3.2, house_cream=4.6, house_unfinished=4.4, house_rose=3.4, house_corner=5.0,
             house_moss=4.1, house_twin=6.0, house_zinc=3.7, house_mustard=4.6, shop_laundry=3.0,
             musala=6.6, kiosk_pulsa=2.0, pos_ronda=2.6)


def body(k, w, y0, z0, z1, mat, holes=(), t=.24, base="concrete", side=None, y1=4.0):
    """Dinding muka berlubang di y0 plus badan padat di belakangnya."""
    k.wall(mat, -w / 2, w / 2, z0, z1, y0, t, holes, .025)
    k.span(side or mat, -w / 2 + .012, w / 2 - .012, y0 + t - .03, y1, z0, z1, .025)
    if z0 < .4:
        k.holes = holes
    if base and z0 < .3:
        skirt(k, base, -w / 2 - .015, w / 2 + .015, y0 - .03, y0 + .05, 0, z0 + .22, .012)


def skirt(k, mat, x0, x1, y0, y1, z0, z1, r=.006):
    """Lapisan keramik atau plin yang otomatis bolong di pintu dan jendela."""
    m = .035
    hs = [(max(a - m, x0), min(b + m, x1), c - (m if c > .4 else 9), d + m) for a, b, c, d in k.holes if c - m < z1]
    k.wall(mat, x0, x1, z0, z1, y0, y1 - y0, hs, r)


def win(k, x, z, w, h, y, *a, **kw):
    window(k, x, z, w, h, y, *a, **kw)


def H(x, z, w, h):
    return (x - w / 2, x + w / 2, z, z + h)


def step(k, x0, x1, y0, y1, mat="tile_floor", h=.1):
    k.span("concrete_light", x0, x1, y0, y1, -.03, h - .012, .02)
    k.span(mat, x0 + .02, x1 - .02, y0 + .02, y1, h - .02, h, .006)


def house_mint(k, w):
    y = -2.7
    body(k, w, y, .1, 2.75, "wall_mint", [H(-.95, .1, .88, 1.95), H(.95, .8, 1.7, 1.2)])
    step(k, -w / 2, w / 2, -4, y)
    door(k, -.95, y, .1, .88, mat="trim_teal", vent=True)
    win(k, .95, .8, 1.7, 1.2, y, "shutter", "trim_cream", grill="metal_white")
    vent_blocks(k, .95, 2.18, 1.7, .22, y)
    skirt(k, "tile_green", -w / 2 + .02, w / 2 - .02, y - .02, y + .02, .1, .78, .006)
    skirt(k, "trim_cream", -w / 2, w / 2, y - .035, y + .02, .76, .82, .01)
    for x in (-2.32, 2.32, .05):
        k.box("trim_cream", (.18, .18, 2.45), (x, -3.75, .1), .03, seg=2)
    fence(k, -w / 2 + .1, w / 2 - .1, -3.92, 1.0, "metal_green", "wall_cream", gate=(-1.5, -.35))
    gable_roof(k, -w / 2, w / 2, y, 4, 2.75, 1.45, "roof_tile", .28, "wall_mint", side=.08)
    canopy(k, -w / 2 - .02, w / 2 + .02, y + .02, 2.66, 1.42, .22, "roof_zinc", brace=False)
    k.box("trim_cream", (w, .1, .14), (0, -3.75, 2.38), .02)
    lamp(k, -.25, y, 2.05)
    meter_box(k, 2.2, y, 1.35)
    antenna(k, 1.6, 1.2, 3.9, 1.5, .4)
    k.box("concrete_light", (1.1, .38, .32), (1.55, -3.0, .1), .03, seg=2)
    k.mark("sit_a", (1.55, -3.05, .42))
    patches(k, -2.3, 2.3, 2.2, 2.7, y, 1, brick=0)


def house_peach(k, w):
    y = -3.85
    body(k, w, y, .1, 2.8, "wall_peach", [H(-1.2, .1, .85, 1.95), H(.7, .75, 1.7, 1.25)])
    skirt(k, "tile_blue", -w / 2 + .02, w / 2 - .02, y - .02, y + .02, .1, .95, .006)
    k.span("concrete_light", -w / 2, w / 2, -4.35, y + .1, 2.72, 2.88, .03, 2)
    door(k, -1.2, y, .1, .85, mat="trim_moss", vent=True)
    win(k, .7, .75, 1.7, 1.25, y, "casement", "trim_cream", grill="metal_white")
    vent_blocks(k, .7, 2.15, 1.7, .2, y)
    canopy(k, -1.85, -.55, y, 2.62, .6, .16, "roof_blue")
    # Lantai atas mundur jadi balkon.
    y2 = -2.9
    body(k, w, y2, 2.86, 5.4, "wall_cream", [H(-1.1, 2.88, .85, 1.95), H(.75, 3.65, 1.5, 1.15)], base=None)
    door(k, -1.1, y2, 2.88, .85, mat="wood", kind="plank", vent=True)
    win(k, .75, 3.65, 1.5, 1.15, y2, "nako", "wood")
    railing(k, -w / 2 + .05, w / 2 - .05, -4.25, 2.88, .88, "metal_red", "hoop", "wood")
    for x in (-w / 2 + .07, w / 2 - .07):
        side_railing(k, -4.2, y2, x, 2.88, h=.88, mat="metal_red", top="wood")
    for x in (-1.95, 1.95):
        k.box("wood", (.12, .12, 2.35), (x, -4.15, 2.88), .02)
    # Atap miring seng dengan listplang kayu.
    corrugated(k, "roof_rust", -w / 2 - .15, w / 2 + .15, (4.1, 6.35), (-4.5, 5.2))
    k.extrude("wall_cream", [(y2 + .02, 5.38), (3.98, 5.38), (3.98, 6.28), (y2 + .02, 5.38)][:3], -w / 2 + .02, w / 2 - .02, .01)
    k.box("wood_dark", (w + .3, .04, .16), (0, -4.46, 5.05), .01)
    k.tube("ink", [(-1.9, -4.1, 4.95), (0, -4.1, 4.88), (1.9, -4.1, 4.95)], .006, 4, True)
    laundry(k, -1.5, -4.1, 4.92, [("shirt", "cloth_blue"), ("towel", "trim_mustard"), ("pants", "trim_plum"), ("shirt", "cloth_cream")], .8)
    ac_unit(k, 1.55, y2, 4.9 - .15)
    pipe(k, [(1.98, -4.0, 5.2), (1.98, y - .06, 2.6), (1.98, y - .06, .05)])
    lamp(k, -.55, y, 2.25)
    meter_box(k, -.42, y, 1.25)
    patches(k, -1.9, 1.9, 1.3, 2.6, y, 2)
    k.mark("balcony", (-.2, -3.6, 2.88))


def house_bengkel(k, w):
    y = -3.8
    body(k, w, y, .06, 2.95, "wall_plaster", [H(-.35, .06, 2.4, 2.2), H(1.42, .06, .5, 1.95)], t=.3)
    # Pintu gulung kebuka separuh; di dalamnya kelihatan ban dan rak oli.
    rolling_door(k, -.35, .06, 2.4, 2.2, y, "metal_blue", .72)
    k.span("shade", -1.6, .9, y + .32, y + .36, .06, 2.3, .003)
    door(k, 1.42, y, .06, .5, 1.95, "metal_teal", "trim_blue", "plank")
    for i in range(3):
        k.lathe("ink", [(.13, 0), (.27, .0), (.29, .05), (.27, .1), (.13, .1), (.13, 0)], (-1.15 + i * .03, -3.6 - .02 * i, .08 + i * .11), 16)
    k.box("wood", (.9, .16, .03), (.2, -3.55, 1.3), .006)
    for i, c in enumerate(("trim_red", "trim_mustard", "plastic_blue", "trim_moss", "trim_red")):
        k.box(c, (.1, .1, .2), (-.12 + i * .16, -3.55, 1.33), .02)
    k.box("trim_red", (.7, .3, .55), (.3, -3.62, .06), .04, seg=2)
    for i in range(3):
        k.box("metal_grey", (.62, .02, .13), (.3, -3.78, .12 + i * .16), .01)
    for x, z, ww, h in ((-1.45, 2.45, .5, .4), (1.4, 2.3, .5, .5), (-.1, 2.55, .8, .25)):
        blotch(k, "brick", x, y - .009, z, ww, h)
    sign(k, "sign_bengkel", 2.3, .69, -.3, y - .1, 2.62, tilt=.08, frame="wood")
    k.span("brick", -w / 2 + .01, w / 2 - .01, y + .02, 3.98, 2.94, 3.3, .015)
    corrugated(k, "roof_rust", -w / 2 - .12, w / 2 + .12, (4.15, 3.95), (-4.35, 3.22))
    corrugated(k, "roof_zinc", -1.0, .3, (1.2, 3.74), (-1.4, 3.51))
    k.extrude("brick", [(y + .1, 3.28), (3.98, 3.28), (3.98, 3.88)], -w / 2 + .02, w / 2 - .02, .01)
    for x, yy in ((-1.2, -2), (.9, .4), (.2, 2.5)):
        k.box("brick", (.22, .11, .07), (x, yy, 3.5 + (yy + 4.35) * .086), .01)
    lamp(k, .98, y, 2.25)
    meter_box(k, -1.68, y, 1.5)
    pipe(k, [(1.75, y - .05, 3.1), (1.75, y - .05, .05)])


def house_blue(k, w):
    y = -3.1
    body(k, w, y, .1, 2.8, "wall_white", [H(-1.55, .1, .95, 2.0), H(.9, .55, 2.0, 1.6)])
    step(k, -w / 2, w / 2, -4, y, "tile_white")
    door(k, -1.55, y, .1, .95, 2.0, "wood_dark", "trim_brown", "plank")
    win(k, .9, .55, 2.0, 1.6, y, "slide", "trim_brown")
    # Bilah kayu vertikal di samping jendela, gaya minimalis kampung.
    for i in range(6):
        k.box("wood", (.06, .07, 2.5), (-.72 + i * .11, y - .04, .2), .012)
    k.span("concrete_light", -w / 2, w / 2, -4.1, y + .1, 2.7, 2.86, .03, 2)
    # Kotak lantai atas menggantung.
    y2 = -3.95
    body(k, w, y2, 2.82, 5.6, "wall_blue", [H(-1.35, 3.6, 1.3, 1.35), H(1.15, 3.0, 1.7, 2.0)], base=None)
    win(k, -1.35, 3.6, 1.3, 1.35, y2, "slide", "trim_brown")
    win(k, 1.15, 3.0, 1.7, 2.0, y2, "slide", "trim_brown", "glow_curtain_b")
    railing(k, .2, 2.1, y2 - .42, 2.94, .85, "metal_dark", "bars", "metal_dark")
    k.box("concrete_light", (2.1, .5, .12), (1.15, y2 - .22, 2.82), .025, seg=2)
    k.span("trim_cream", -w / 2 - .08, w / 2 + .08, y2 - .14, 4.05, 5.55, 5.72, .035, 2)
    k.span("wall_blue", -w / 2, w / 2, y2 - .05, y2 + .12, 5.7, 6.2, .03, 2)
    k.span("trim_cream", -w / 2 - .04, w / 2 + .04, y2 - .1, y2 + .17, 6.18, 6.26, .02)
    for i in range(3):
        k.box("concrete_light", (1.4, .16, .06), (-1.35, y2 - .1, 5.1 + i * .13), .015)
    toren(k, 1.4, 1.5, 5.72, "plastic_blue", .95, .5)
    k.span("wall_white", -2.3, -.6, 1.2, 3.6, 5.7, 7.5, .03)
    k.span("concrete_light", -2.4, -.5, 1.1, 3.7, 7.5, 7.62, .03, 2)
    # Pagar geser setinggi dada.
    k.box("wall_white", (.3, .3, 1.45), (-w / 2 + .15, -3.86, 0), .03, seg=2)
    k.box("wall_white", (.3, .3, 1.45), (w / 2 - .15, -3.86, 0), .03, seg=2)
    k.box("metal_dark", (w - .6, .05, .06), (0, -3.88, .1), .012)
    k.box("metal_dark", (w - .6, .05, .06), (0, -3.88, 1.3), .012)
    for i in range(8):
        k.box("wood_light", (w - .66, .035, .1), (0, -3.88, .19 + i * .138), .015)
    k.box("glow_warm", (.14, .14, .18), (-w / 2 + .15, -3.86, 1.46), .03, seg=2)
    k.box("glow_warm", (.14, .14, .18), (w / 2 - .15, -3.86, 1.46), .03, seg=2)
    ac_unit(k, -2.0, y2, 2.95)
    k.mark("balcony", (1.15, -4.1, 2.94))


def house_betawi(k, w):
    """Rumah tua beratap limasan dengan gigi balang, yang paling lama di gang ini."""
    y = -2.3
    z = .34
    body(k, w, y, z, 2.95, "wall_cream", [H(0, z, 1.25, 1.98), H(-1.9, z + .62, 1.15, 1.3), H(1.9, z + .62, 1.15, 1.3)], base=None)
    k.span("concrete_light", -w / 2, w / 2, -3.92, y + .1, -.03, z - .02, .03, 2)
    k.span("tile_motif", -w / 2 + .05, w / 2 - .05, -3.87, y, z - .03, z, .006)
    k.box("concrete_light", (1.5, .3, .17), (0, -3.98, 0), .025)
    for s in (-1, 1):
        with k.at(s * .31, y, 0):
            k.box("trim_moss", (.6, .05, 1.95), (0, .09, z), .012)
            for i in range(9):
                k.box("trim_moss", (.44, .03, .075), (0, .06, z + .95 + i * .1), .006, rot=(.5, 0, 0))
            k.box("trim_moss", (.42, .035, .6), (0, .06, z + .15), .015)
    frame(k, "trim_cream", 0, z, 1.25, 1.98, y, .09, .1, False)
    for x in (-1.9, 1.9):
        win(k, x, z + .62, 1.15, 1.3, y, "shutter", "trim_moss")
        vent_blocks(k, x, z + 2.02, 1.15, .22, y)
    vent_blocks(k, 0, z + 2.1, 1.25, .22, y)
    for x in (-2.8, -1.0, 1.0, 2.8):
        k.box("concrete_light", (.26, .26, .2), (x, -3.7, z - .02), .03, seg=2)
        k.box("wood", (.14, .14, 2.3), (x, -3.7, z + .1), .025, seg=2)
        for s in (-1, 1):
            if abs(x + s * .4) < 2.9:
                k.bar("wood", (x, -3.7, 2.3), (x + s * .35, -3.7, 2.62), .03)
    k.box("wood", (w, .14, .14), (0, -3.7, 2.62), .02)
    # Pagar kayu teras (langkan).
    for a, b in ((-2.75, -1.05), (1.05, 2.75)):
        k.box("trim_moss", (b - a, .07, .06), ((a + b) / 2, -3.7, z + .52), .015)
        k.box("trim_moss", (b - a, .05, .05), ((a + b) / 2, -3.7, z + .1), .015)
        n = 9
        for i in range(n):
            x = a + (i + .5) * (b - a) / n
            k.lathe("trim_moss", [(.022, 0), (.022, .08), (.042, .17), (.02, .27), (.035, .36), (.022, .42)], (x, -3.7, z + .12), 7)
    hip_roof(k, -w / 2 + .1, w / 2 - .1, -3.7, 3.8, 2.82, 1.9, "roof_tile_old", .22)
    # Gigi balang: deretan segitiga di lisplang.
    ye = -3.7 - .24
    k.box("trim_cream", (w + .28, .05, .13), (0, ye, 2.72), .012)
    n = 22
    for i in range(n):
        x = -(w + .24) / 2 + (i + .5) * (w + .24) / n
        q = (w + .24) / n / 2
        V = [(x - q, yy, 2.73) for yy in (ye - .015, ye + .015)] + [(x + q, yy, 2.73) for yy in (ye - .015, ye + .015)] + [(x, yy, 2.55) for yy in (ye - .015, ye + .015)]
        k.add("trim_mustard" if i % 2 else "trim_moss", V, [[0, 4, 2], [1, 3, 5], [0, 1, 5, 4], [2, 4, 5, 3]])
    bulb(k, 0, -3.1, 2.35)
    k.box("wood", (1.5, .42, .06), (-1.95, -2.62, z + .28), .02)
    for x in (-2.55, -1.35):
        k.box("wood", (.07, .38, .28), (x, -2.62, z), .015)
    k.mark("sit_a", (-2.1, -2.7, z + .34))
    k.mark("sit_b", (-1.6, -2.7, z + .34))


def house_narrow(k, w):
    y = -3.85
    body(k, w, y, .06, 2.7, "wall_mustard", [H(-.85, .06, .85, 1.95), H(.62, .85, 1.1, 1.1)])
    door(k, -.85, y, .06, mat="trim_blue", vent=True)
    win(k, .62, .85, 1.1, 1.1, y, "nako", "trim_cream", grill="metal_dark")
    vent_blocks(k, .62, 2.13, 1.1, .2, y)
    skirt(k, "tile_white", -w / 2 + .02, w / 2 - .02, y - .02, y + .02, .06, .8, .006)
    k.span("wood_dark", -w / 2 - .02, w / 2 + .02, y - .42, y + .1, 2.66, 2.8, .02)
    # Tambahan papan kayu di atas; agak miring karena dibangun sendiri.
    with k.at(0, 0, 2.78, ry=.012):
        y2 = y - .34
        k.wall("wood_light", -w / 2, w / 2, 0, 2.3, y2, .2, [H(-.55, .75, 1.15, 1.05), H(.95, .75, .7, 1.05)])
        k.span("wood_light", -w / 2 + .01, w / 2 - .01, y2 + .17, 3.9, 0, 2.3)
        for i in range(12):
            z = .02 + i * .19
            for a, b in ((-w / 2 - .005, -1.18), (.08, .55), (1.34, w / 2 + .005)) if .62 < z < 1.85 else ((-w / 2 - .005, w / 2 + .005),):
                k.box("wood_light" if i % 3 else "wood", (b - a, .035, .175), ((a + b) / 2, y2 - .012, z), .014)
        win(k, -.55, .75, 1.15, 1.05, y2 - .02, "shutter", "trim_teal", depth=.12)
        win(k, .95, .75, .7, 1.05, y2 - .02, "slide", "trim_teal", "glow_curtain_b", depth=.12)
        corrugated(k, "roof_zinc", -w / 2 - .15, w / 2 + .15, (3.95, 3.15), (y2 - .45, 2.28))
        k.extrude("wood_light", [(y2 + .05, 2.28), (3.88, 2.28), (3.88, 3.05)], -w / 2 + .03, w / 2 - .03, .01)
        k.box("metal_teal", (1.3, .28, .03), (-.55, y2 - .2, .5), .01)
        for i in range(4):
            x = -1.05 + i * .33
            k.lathe("trim_orange" if i % 2 else "plastic_white", [(0, 0), (.07, 0), (.1, .15), (0, .14)], (x, y2 - .2, .53), 9)
            k.ball("leaf_a" if i % 2 else "leaf_b", (.24, .2, .24), (x, y2 - .2, .78), 8)
            k.ball("leaf_b", (.15, .15, .15), (x + .09, y2 - .24, .72), 7)
    canopy(k, -w / 2 + .05, .1, y - .0, 2.55, .8, .2, "roof_green")
    for x in (-w / 2 + .1, w / 2 - .1):
        k.bar("wood_dark", (x, y, 2.2), (x, y - .4, 2.66), .035)
    meter_box(k, -.18, y, 1.3)
    lamp(k, 1.35, y, 2.35)
    pipe(k, [(1.5, y - .38, 2.9), (1.5, y - .05, 2.55), (1.5, y - .05, .05)])


def house_cream(k, w):
    y = -3.7
    body(k, w, y, .06, 2.9, "wall_cream", [H(-.75, .06, 2.4, 2.2), H(1.55, .06, .85, 1.95)], t=.28)
    rolling_door(k, -.75, .06, 2.4, 2.2, y, "metal_green", 0)
    door(k, 1.55, y, .06, mat="wood", vent=True)
    k.span("concrete_light", -w / 2, w / 2, -4.2, y + .1, 2.82, 2.98, .03, 2)
    y2 = -3.1
    body(k, w, y2, 2.95, 5.6, "wall_rose", [H(1.35, 2.97, .85, 1.95), H(-.75, 3.7, 1.9, 1.15)], base=None)
    door(k, 1.35, y2, 2.97, mat="trim_cream", trim="wood", vent=True)
    win(k, -.75, 3.7, 1.9, 1.15, y2, "casement", "trim_cream")
    vent_blocks(k, -.75, 5.0, 1.9, .2, y2)
    # Pagar beton bolong dengan roster.
    k.span("wall_cream", -w / 2 + .02, w / 2 - .02, -4.16, -4.04, 2.97, 3.12, .02)
    roster(k, 0, 3.12, w - .3, .56, -4.1, "wall_cream", .28)
    k.span("wall_cream", -w / 2 + .02, w / 2 - .02, -4.17, -4.03, 3.68, 3.8, .025, 2)
    for x in (-w / 2 + .1, w / 2 - .1):
        k.box("wall_cream", (.2, .2, 2.6), (x, -4.1, 2.97), .03, seg=2)
    gable_roof(k, -w / 2, w / 2, -4.1, 4, 5.55, 1.5, "roof_tile", .25, "wall_rose", side=.06)
    k.tube("ink", [(-2.1, -3.85, 5.3), (0, -3.85, 5.22), (2.1, -3.85, 5.3)], .006, 4, True)
    laundry(k, -1.75, -3.85, 5.27, [("towel", "cloth_red"), ("shirt", "trim_moss"), ("shirt", "cloth_cream"), ("towel", "cloth_blue"), ("pants", "cloth_orange")], .72)
    sign(k, "sign_parkir", .62, .41, -.75, y - .0, 1.15, frame="trim_red", t=.02)
    lamp(k, .82, y, 2.35)
    meter_box(k, .84, y, 1.35)
    patches(k, -2.2, 2.2, 2.4, 2.8, y, 2)
    ac_unit(k, .6, y2, 4.95 - .55)
    k.mark("balcony", (.2, -3.6, 2.98))


def house_unfinished(k, w):
    """Lantai dua belum jadi, besi tulangannya sudah lima tahun nunggu rezeki."""
    y = -3.6
    body(k, w, y, .1, 2.85, "wall_mustard", [H(-1.35, .1, .88, 1.95), H(.75, .7, 1.9, 1.35)])
    step(k, -w / 2, w / 2, -4, y, "tile_check")
    door(k, -1.35, y, .1, .88, mat="trim_red", vent=True)
    win(k, .75, .7, 1.9, 1.35, y, "casement", "wood", grill="metal_dark")
    vent_blocks(k, .75, 2.2, 1.9, .2, y)
    skirt(k, "tile_motif", -.75, w / 2 - .03, y - .02, y + .02, .1, .62, .006)
    k.span("concrete", -w / 2 - .02, w / 2 + .02, -4.0, 4.02, 2.8, 2.98, .03, 2)
    z = 2.98
    # Setengah dinding bata di lantai atas.
    k.wall("brick", -w / 2 + .05, w / 2 - .05, z, z + 1.0, -3.55, .14, [H(1.1, z + .5, 1.1, .6)], .012)
    k.span("brick", -w / 2 + .05, -w / 2 + .19, -3.4, 1.0, z, z + 1.25, .012)
    k.span("brick", w / 2 - .19, w / 2 - .05, -3.4, -.4, z, z + .75, .012)
    for x in (-1.95, .0, 1.95):
        for yy in (-3.45, .2, 3.7):
            h = 1.75 + .25 * math.sin(x * 3 + yy)
            k.box("concrete", (.24, .24, h), (x, yy, z), .02)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.tube("roof_rust", [(x + sx * .07, yy + sy * .07, z + h - .05), (x + sx * .08, yy + sy * .07, z + h + .35), (x + sx * .13 + .03, yy + sy * .1, z + h + .68)], .011, 4)
    k.tube("ink", [(-1.95, -3.45, z + 1.6), (0, -3.45, z + 1.5), (1.95, -3.45, z + 1.6)], .006, 4, True)
    laundry(k, -1.45, -3.45, z + 1.57, [("shirt", "cloth_teal"), ("shirt", "cloth_red"), ("towel", "cloth_cream"), ("shirt", "trim_blue")], .82)
    corrugated(k, "roof_zinc", -1.9, 1.9, (3.9, z + 2.2), (.4, z + 1.85))
    for i in range(9):
        k.box("brick", (.22, .11, .075), (-.9 + (i % 4) * .24 + .1 * (i // 4), -1.6, z + (i // 4) * .078), .01)
    k.box("concrete_warm", (.6, .38, .16), (.7, -1.7, z), .06, seg=2)
    k.box("concrete_warm", (.58, .36, .16), (.74, -1.68, z + .15), .06, seg=2)
    toren(k, 1.2, 1.9, z, "plastic_orange", .85, 0)
    fence(k, -w / 2 + .1, w / 2 - .1, -3.93, .95, "metal_brown", "wall_mustard", gate=(-1.85, -.8))
    canopy(k, -2.0, -.7, y, 2.62, .5, .14, "roof_green", brace=False)
    lamp(k, -.55, y, 2.3)
    meter_box(k, -.52, y, 1.4)
    sign(k, "sign_dijual", .7, .47, 1.35, -3.62, z + .1, tilt=.03, frame="wood", t=.03)
    patches(k, -1, 2.1, 2.3, 2.75, y, 2)


def house_rose(k, w):
    y = -3.0
    body(k, w, y, .1, 2.65, "wall_rose", [H(-.95, .1, .85, 1.95), H(.65, .75, 1.4, 1.25)])
    step(k, -w / 2, w / 2, -4, y, "tile_check")
    skirt(k, "tile_motif", -w / 2 + .02, w / 2 - .02, y - .02, y + .02, .1, .72, .006)
    door(k, -.95, y, .1, mat="wood_dark", vent=True)
    win(k, .65, .75, 1.4, 1.25, y, "nako", "trim_cream", grill="metal_white")
    vent_blocks(k, .65, 2.17, 1.4, .2, y)
    fence(k, -w / 2 + .1, w / 2 - .1, -3.92, 1.0, "metal_mustard", "wall_rose", gate=(-1.45, -.45))
    # Atap pelana menghadap gang, segitiga muka diberi lubang angin bulat.
    with k.at(0, .4, 0, rz=math.pi / 2):
        gable_roof(k, -3.4, 3.6, -w / 2, w / 2, 2.6, 1.15, "roof_tile_dark", .16, "wall_rose", side=.3)
    k.lathe("trim_cream", [(.0, 0), (.2, 0), (.2, .04), (0, .04)], (0, y - .0, 3.08), 16, (math.pi / 2, 0, 0))
    k.lathe("shade", [(.0, 0), (.14, 0), (.14, .05), (0, .05)], (0, y - .005, 3.08), 16, (math.pi / 2, 0, 0))
    canopy(k, -w / 2, w / 2, y - .02, 2.56, 1.0, .2, "roof_rust")
    lamp(k, -.33, y, 2.0)
    meter_box(k, 1.5, y, 1.35)
    k.box("trim_cream", (1.0, .36, .3), (.8, -3.28, .1), .03, seg=2)
    k.mark("sit_a", (.8, -3.33, .4))


def house_corner(k, w):
    y = -3.8
    body(k, w, y, .06, 2.8, "wall_sage", [H(-1.65, .06, .88, 1.95), H(.75, .8, 1.5, 1.2)])
    door(k, -1.65, y, .06, .88, mat="trim_orange", trim="trim_cream", vent=True)
    win(k, .75, .8, 1.5, 1.2, y, "shutter", "trim_cream")
    skirt(k, "tile_floor", -w / 2 + .02, w / 2 - .02, y - .02, y + .02, .06, .62, .006)
    k.span("concrete_light", -w / 2 - .02, w / 2 + .02, -4.15, y + .1, 2.72, 2.9, .03, 2)
    y2 = -3.8
    body(k, w, y2, 2.86, 5.45, "wall_white", [H(-1.5, 3.6, 1.2, 1.2), H(.9, 2.9, 1.5, 1.95)], base=None)
    win(k, -1.5, 3.6, 1.2, 1.2, y2, "casement", "trim_brown", grill="metal_dark")
    win(k, .9, 2.9, 1.5, 1.95, y2, "slide", "trim_brown")
    k.box("concrete_light", (2.2, .55, .12), (.9, -4.1, 2.82), .03, seg=2)
    railing(k, -.15, 1.95, -4.32, 2.92, .82, "metal_white", "hoop", "wood")
    for x in (-.12, 1.92):
        side_railing(k, -4.3, -3.85, x, 2.92, h=.82, mat="metal_white", top="wood")
    hip_roof(k, -w / 2, w / 2, -3.8, 4, 5.5, 1.5, "roof_tile", .3)
    canopy(k, -2.3, -1.0, y, 2.6, .55, .15, "roof_blue")
    lamp(k, -1.0, y, 2.15)
    meter_box(k, -.95, y, 1.25)
    ac_unit(k, -.4, y2, 4.75)
    pipe(k, [(-2.4, y - .06, 5.3), (-2.4, y - .06, .05)])
    patches(k, -2.2, 2.2, 2.1, 2.7, y, 2)
    k.mark("balcony", (.9, -4.0, 2.94))


def house_moss(k, w):
    y = -2.9
    body(k, w, y, .1, 2.7, "wall_white", [H(1.15, .1, .85, 1.95), H(-.75, .7, 1.7, 1.3)])
    step(k, -w / 2, w / 2, -4, y)
    skirt(k, "tile_green", -w / 2 + .02, w / 2 - .02, y - .02, y + .02, .1, 1.0, .006)
    door(k, 1.15, y, .1, mat="trim_mustard", kind="glass", vent=True)
    win(k, -.75, .7, 1.7, 1.3, y, "slide", "trim_moss", grill="metal_green")
    k.span("concrete_light", -w / 2 - .05, w / 2 + .05, -4.0, 4.05, 2.66, 2.84, .035, 2)
    for x in (-w / 2 + .15, w / 2 - .15):
        k.lathe("wall_white", [(.14, 0), (.14, .08), (.09, .12), (.085, 1.9), (.13, 2.0), (.13, 2.1)], (x, -3.7, .55), 12)
        k.box("wall_white", (.3, .3, .5), (x, -3.7, .06), .03, seg=2)
    k.span("wall_white", -w / 2, w / 2, -3.92, -3.8, 2.82, 3.35, .03, 2)
    k.span("trim_moss", -w / 2 - .03, w / 2 + .03, -3.96, -3.76, 3.33, 3.42, .02)
    # Dak atas jadi kebun pot dan kandang jemuran.
    for i in range(6):
        x = -1.65 + i * .66
        k.box("trim_orange" if i % 2 else "plastic_white", (.42, .26, .24), (x, -3.55, 2.84), .04, seg=2)
        for q in range(4):
            k.ball("leaf_a" if (q + i) % 2 else "leaf_b", (.26, .24, .3), (x - .12 + q * .08, -3.55 + .05 * (-1) ** q, 3.2 + .06 * (q % 3)), 8)
    k.span("wall_white", -1.9, .1, .4, 3.7, 2.82, 4.9, .03)
    corrugated(k, "roof_green", -2.05, .3, (3.95, 5.35), (-.1, 4.92))
    toren(k, 1.2, 2.4, 2.84, "plastic_blue", .85, .9)
    antenna(k, 1.8, .2, 2.84, 2.2, 1.0)
    fence(k, -w / 2 + .1, w / 2 - .1, -3.92, 1.0, "metal_green", "wall_white", gate=(.65, 1.7))
    lamp(k, .5, y, 2.2)
    meter_box(k, .45, y, 1.35)
    k.box("concrete_light", (1.2, .36, .3), (-.8, -3.2, .1), .03, seg=2)
    k.mark("sit_a", (-.8, -3.25, .4))


def house_twin(k, w):
    """Rumah petak, dua pintu kembar beda selera cat."""
    y = -3.4
    k.holes = [H(s * 2.3, .1, .85, 1.95) for s in (-1, 1)] + [H(s * .95, .8, 1.2, 1.15) for s in (-1, 1)]
    k.wall("wall_peach", -w / 2, 0, .1, 2.8, y, .24, [H(-2.3, .1, .85, 1.95), H(-.95, .8, 1.2, 1.15)])
    k.wall("wall_blue", 0, w / 2, .1, 2.8, y, .24, [H(2.3, .1, .85, 1.95), H(.95, .8, 1.2, 1.15)])
    k.span("wall_peach", -w / 2 + .01, 0, y + .2, 4, .1, 2.8)
    k.span("wall_blue", 0, w / 2 - .01, y + .2, 4, .1, 2.8)
    step(k, -w / 2, -.02, -4, y, "tile_floor")
    step(k, .02, w / 2, -4, y, "tile_white")
    for s, c, cu, tr in ((-1, "trim_teal", "glow_curtain", "trim_cream"), (1, "trim_red", "glow_curtain_b", "wood")):
        door(k, s * 2.3, y, .1, mat=c, trim=tr, vent=True, kind="plank" if s > 0 else "panel")
        win(k, s * .95, .8, 1.2, 1.15, y, "nako" if s < 0 else "casement", tr, cu, grill="metal_dark" if s > 0 else None)
        vent_blocks(k, s * .95, 2.13, 1.2, .2, y)
        lamp(k, s * 1.72, y, 2.25)
        meter_box(k, s * .22, y, 1.4)
    k.box("trim_cream", (.12, .62, 1.0), (0, -3.68, .06), .03, seg=2)
    skirt(k, "tile_blue", .03, w / 2 - .02, y - .02, y + .02, .1, .7, .006)
    gable_roof(k, -w / 2, w / 2, y, 4, 2.75, 1.5, "roof_tile_old", .3, "wall_peach", side=.06)
    canopy(k, -w / 2 + .05, -.1, y, 2.62, .62, .16, "roof_blue")
    canopy(k, .1, w / 2 - .05, y, 2.62, .62, .16, "roof_rust")
    antenna(k, -1.4, 1.5, 3.9, 1.7, .2)
    patches(k, -2.8, -.3, 2.2, 2.6, y, 2)
    k.tube("ink", [(.3, -3.92, 2.3), (1.6, -3.92, 2.24), (2.85, -3.92, 2.3)], .006, 4, True)
    laundry(k, .65, -3.92, 2.27, [("shirt", "cloth_orange"), ("pants", "cloth_blue")], .7)


def house_zinc(k, w):
    y = -3.85
    body(k, w, y, .06, 2.6, "wall_plaster", [H(-1.0, .06, .85, 1.95), H(.6, .85, 1.3, 1.1)])
    door(k, -1.0, y, .06, mat="trim_moss", kind="plank", vent=True)
    win(k, .6, .85, 1.3, 1.1, y, "casement", "trim_blue", grill="metal_dark")
    skirt(k, "wall_sage", -w / 2 + .01, w / 2 - .01, y - .012, y + .02, .1, 1.0, .006)
    for x, z, ww, h in ((1.45, 1.6, .5, .6), (-1.55, 1.5, .35, .5), (-.25, 2.2, .5, .3)):
        blotch(k, "brick", x, y - .014, z, ww, h)
    # Dinding seng dan papan di atas, jendela kecil.
    y2 = y - .1
    k.span("wood_dark", -w / 2 - .02, w / 2 + .02, y2 - .1, y + .1, 2.56, 2.68, .02)
    k.wall("roof_blue", -w / 2, w / 2, 2.66, 4.5, y2, .16, [H(-.2, 3.2, 1.3, .85)])
    n = 30
    for i in range(n):
        x = -w / 2 + (i + .5) * w / n
        if not -.95 < x < .55:
            k.box("roof_blue", (.06, .04, 1.8), (x, y2 - .005, 2.68), .018)
    k.span("wall_plaster", -w / 2 + .01, w / 2 - .01, y2 + .14, 3.9, 2.6, 4.5)
    win(k, -.2, 3.2, 1.3, .85, y2, "slide", "wood", depth=.1)
    corrugated(k, "roof_zinc", -w / 2 - .15, w / 2 + .15, (4.1, 5.35), (y2 - .4, 4.48))
    k.extrude("wall_plaster", [(y2 + .1, 4.48), (3.88, 4.48), (3.88, 5.26)], -w / 2 + .03, w / 2 - .03, .01)
    corrugated(k, "roof_rust", -.4, 1.2, (2.6, 5.1), (.2, 4.84))
    for x, yy in ((-1.3, -2.4), (1.4, 1.0), (-.6, 3.0)):
        k.lathe("ink", [(.13, 0), (.27, 0), (.29, .05), (.27, .1), (.13, .1), (.13, 0)], (x, yy, 4.62 + (yy + 4.3) * .104), 14)
    canopy(k, -w / 2 + .05, w / 2 - .05, y, 2.46, .75, .18, "roof_green")
    lamp(k, -.35, y, 2.0)
    meter_box(k, 1.62, y, 1.25)
    pipe(k, [(-1.72, y - .16, 4.3), (-1.72, y - .16, 2.8), (-1.72, y - .05, 2.4), (-1.72, y - .05, .05)])


def house_mustard(k, w):
    y = -3.2
    body(k, w, y, .1, 2.8, "wall_terracotta", [H(1.4, .1, .88, 1.95), H(-.75, .7, 2.0, 1.35)])
    step(k, -w / 2, w / 2, -4, y, "tile_motif")
    door(k, 1.4, y, .1, .88, mat="wood_dark", vent=True)
    win(k, -.75, .7, 2.0, 1.35, y, "shutter", "wood_light")
    vent_blocks(k, -.75, 2.22, 2.0, .2, y)
    k.span("concrete_light", -w / 2 - .02, w / 2 + .02, -4.1, y + .1, 2.72, 2.9, .03, 2)
    y2 = -3.3
    body(k, w, y2, 2.86, 5.3, "wall_mustard", [H(-1.35, 2.9, .85, 1.95), H(.8, 3.6, 1.7, 1.2)], base=None)
    door(k, -1.35, y2, 2.9, mat="trim_teal", vent=True)
    win(k, .8, 3.6, 1.7, 1.2, y2, "casement", "trim_cream", "glow_curtain_b")
    railing(k, -w / 2 + .05, w / 2 - .05, -4.02, 2.9, .85, "metal_brown", "bars", "wood_light")
    for x in (-w / 2 + .07, w / 2 - .07):
        side_railing(k, -4.0, y2, x, 2.9, h=.85, mat="metal_brown", top="wood_light")
        k.box("trim_cream", (.2, .2, 2.62), (x * .97, -3.85, .1), .03, seg=2)
    with k.at(0, .2, 0, rz=math.pi / 2):
        gable_roof(k, -3.5, 3.8, -w / 2, w / 2, 5.25, 1.4, "roof_tile", .2, "wall_mustard", side=.5)
    k.lathe("trim_cream", [(0, 0), (.24, 0), (.24, .05), (0, .05)], (0, y2 + .0, 5.8), 18, (math.pi / 2, 0, 0))
    k.lathe("shade", [(0, 0), (.17, 0), (.17, .06), (0, .06)], (0, y2, 5.8), 18, (math.pi / 2, 0, 0))
    bulb(k, .3, -3.6, 2.35)
    meter_box(k, .62, y, 1.4)
    k.box("concrete_light", (1.4, .38, .3), (-.9, -3.5, .1), .03, seg=2)
    k.mark("sit_a", (-.9, -3.55, .4))
    k.mark("balcony", (-.1, -3.65, 2.92))
    ac_unit(k, -.47, y2, 4.5)


def shop_laundry(k, w):
    y = -3.8
    body(k, w, y, .06, 2.9, "wall_blue", [H(-.35, .06, 2.0, 2.15)], t=1.3)
    rolling_door(k, -.35, .06, 2.0, 2.15, y, "metal_white", .86)
    # Dalamnya sedalam 1,3 m: dua mesin cuci, rak lipatan, meja timbang.
    k.span("wall_white", -1.35, .66, -2.53, -2.49, .06, 2.4, .003)
    k.span("tile_white", -1.35, .65, y, -2.5, .04, .07, .004)
    for x in (-.98, -.32):
        k.box("metal_white", (.6, .55, .85), (x, -2.85, .07), .05, seg=2)
        k.lathe("metal_grey", [(.2, 0), (.2, .03), (.16, .045), (.16, .02), (0, .02)], (x, -3.13, .5), 16, (math.pi / 2, 0, 0))
        k.lathe("glass_dark", [(.155, 0), (.12, .03), (0, .045)], (x, -3.14, .5), 14, (math.pi / 2, 0, 0))
        k.box("plastic_blue", (.2, .02, .06), (x - .12, -3.13, .8), .01)
    for z in (1.15, 1.55):
        k.box("wood_light", (1.95, .32, .035), (-.35, -2.7, z), .008)
        for i in range(6):
            c = ["cloth_red", "cloth_blue", "cloth_cream", "cloth_teal", "trim_mustard", "cloth_plum"][(i + int(z * 7)) % 6]
            for q in range(3):
                k.box(c if q % 2 == 0 else "cloth_cream", (.25, .24, .065), (-1.15 + i * .32, -2.72, z + .036 + q * .066), .025)
    k.box("wood_light", (.72, .42, .74), (.22, -3.5, .06), .03, seg=2)
    k.box("metal_grey", (.3, .26, .1), (.22, -3.5, .8), .02)
    k.box("cloth_teal", (.32, .26, .2), (.22, -3.5, .9), .08, seg=2)
    k.box("glow_cool", (1.1, .1, .05), (-.35, -3.2, 2.32), .015)
    sign(k, "sign_laundry", 2.5, 1.0 * .95, 0, y - .12, 2.42, tilt=.1, frame="trim_blue")
    k.span("concrete_light", -w / 2 - .02, w / 2 + .02, y - .1, 4, 2.88, 3.05, .03, 2)
    k.span("wall_blue", -w / 2, w / 2, y - .05, y + .1, 3.0, 3.5, .025, 2)
    k.span("wall_cream", -1.3, 1.3, -1.0, 3.9, 3.0, 5.2, .03)
    with k.at(0, -1.0, 0):
        k.box("glow_curtain", (1.1, .03, .9), (0, .01, 3.8), .006)
        window(k, 0, 3.8, 1.1, .9, -.085, "nako", back=False)
    corrugated(k, "roof_blue", -1.5, 1.5, (4.1, 5.6), (-1.5, 5.12))
    k.tube("ink", [(-1.4, -3.5, 4.6), (0, -3.5, 4.52), (1.4, -3.5, 4.6)], .006, 4, True)
    for x in (-1.4, 1.4):
        k.bar("metal_brown", (x, -3.5, 3.05), (x, -3.5, 4.65), .025)
    laundry(k, -1.05, -3.5, 4.57, [("towel", "cloth_cream"), ("towel", "cloth_blue"), ("towel", "cloth_cream")], .85)
    lamp(k, .98, y, 2.0)
    sign(k, "sign_promo", .36, .48, 1.08, y - .01, 1.0, frame="trim_red", t=.02)
    k.mark("counter", (.22, y - .45, 0), math.pi)


def musala(k, w):
    z = .34
    y = -2.3
    k.span("concrete_light", -w / 2, w / 2, -4, 4, -.03, z - .02, .03, 2)
    k.box("concrete_light", (2.0, .35, .17), (0, -4.08, 0), .025)
    k.span("tile_white", -w / 2 + .04, w / 2 - .04, -3.96, y, z - .03, z, .006)
    holes = [H(0, z, 1.5, 2.1), H(-2.15, z + .5, 1.2, 1.5), H(2.15, z + .5, 1.2, 1.5)]
    k.wall("wall_white", -w / 2 + .1, w / 2 - .1, z, 3.3, y, .24, holes)
    k.holes = holes
    k.span("wall_white", -w / 2 + .11, w / 2 - .11, y + .2, 3.9, z, 3.3)
    skirt(k, "tile_green", -w / 2 + .12, w / 2 - .12, y - .02, y + .02, z, z + .48, .006)

    def arch(x0, x1, ztop, rise, yy, t=.12, n=10):
        """Isian lengkung antar tiang serambi."""
        V, F = [], []
        for i in range(n + 1):
            u = -1 + 2 * i / n
            x = (x0 + x1) / 2 + u * (x1 - x0) / 2
            zb = ztop - .05 - rise * (1 - math.sqrt(max(0, 1 - u * u)))
            V += [(x, yy, zb), (x, yy, ztop), (x, yy + t, zb), (x, yy + t, ztop)]
        for i in range(n):
            a, b = 4 * i, 4 * i + 4
            F += [[a, b, b + 1, a + 1], [a + 2, a + 3, b + 3, b + 2]]
        k.add("wall_white", V, F)
        V2 = [v for i in range(n + 1) for v in (V[4 * i], V[4 * i + 2])]
        k.add("trim_mustard", V2, [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n)])

    for s in (-1, 1):
        k.box("trim_moss", (.73, .05, 2.08), (s * .375, y + .09, z), .012)
        for i in range(2):
            k.box("trim_mustard", (.4, .03, .7), (s * .375, y + .06, z + .2 + i * .9), .015)
            k.box("trim_moss", (.32, .035, .62), (s * .375, y + .05, z + .24 + i * .9), .015)
    frame(k, "trim_cream", 0, z, 1.5, 2.1, y, .1, .1, False)
    for x in (-2.15, 2.15):
        win(k, x, z + .5, 1.2, 1.5, y, "slide", "trim_moss", "glow_curtain")
        # Kisi bintang di jendela.
        for a in range(4):
            q = a * math.pi / 4
            k.bar("trim_mustard", (x - .42 * math.cos(q), y + .03, z + 1.25 - .42 * math.sin(q)), (x + .42 * math.cos(q), y + .03, z + 1.25 + .42 * math.sin(q)), .014)
    for x0, x1 in ((-2.95, -1.15), (-.95, .95), (1.15, 2.95)):
        arch(x0, x1, z + 2.24, .5, -3.81)
    for x in (-3.05, -1.05, 1.05, 3.05):
        k.lathe("wall_white", [(.17, 0), (.17, .15), (.11, .2), (.1, 2.05), (.15, 2.15), (.15, 2.25)], (x, -3.75, z), 14)
        k.lathe("trim_moss", [(.112, .5), (.118, .52), (.118, .6), (.112, .62)], (x, -3.75, z), 14)
    k.span("wall_white", -w / 2 + .08, w / 2 - .08, -3.88, -3.62, z + 2.22, z + 2.62, .03, 2)
    k.span("concrete_light", -w / 2 - .1, w / 2 + .1, -4.08, 4.05, 3.24, 3.42, .035, 2)
    k.span("wall_white", -w / 2 + .15, w / 2 - .15, -3.7, -3.55, z + 2.6, 3.26, .02)
    k.span("trim_moss", -w / 2 - .05, w / 2 + .05, -4.03, -3.9, 3.42, 3.62, .02)
    for i in range(15):
        k.box("trim_mustard", (.2, .1, .2), (-w / 2 + .3 + i * (w - .6) / 14, -3.96, 3.6), .035, rot=(0, math.pi / 4, 0))
    # Atap tumpang dua tingkat, dengan mustaka kecil di pucuk.
    hip_roof(k, -2.5, 2.5, -2.1, 2.9, 3.5, 1.0, "roof_tile_old", .3)
    k.span("wall_white", -1.05, 1.05, -.65, 1.45, 4.2, 4.95, .03)
    for x in (-.6, 0, .6):
        k.box("glow_curtain", (.35, .03, .32), (x, -.66, 4.45), .01)
    hip_roof(k, -1.0, 1.0, -.6, 1.4, 4.95, 1.05, "roof_tile_old", .3)
    k.lathe("tower_gold", [(0, 0), (.16, 0), (.2, .1), (.17, .24), (.06, .36), (.04, .5), (.08, .56), (.04, .64), (.012, .8), (0, .82)], (0, .4, 5.95), 14)
    # Pelantang suara di tiang.
    k.bar("metal_grey", (2.7, -2.6, 3.4), (2.7, -2.6, 5.4), .035)
    for rz in (0, 1.6):
        with k.at(2.7, -2.6, 5.1 + .22 * bool(rz), rz=rz):
            k.lathe("metal_white", [(.02, .0), (.05, .1), (.1, .24), (.21, .36), (.2, .37), (.05, .2)], (0, -.05, 0), 12, (math.pi / 2, 0, 0))
    sign(k, "sign_musala", 2.5, .62, 0, -4.12, 2.78, frame="trim_mustard")
    # Tempat wudu di samping.
    for i in range(3):
        k.tube("metal_grey", [(-3.12, -3.1 + i * .35, z + .75), (-3.0, -3.1 + i * .35, z + .75), (-3.0, -3.1 + i * .35, z + .68)], .016, 5)
    lamp(k, -.95, y, 2.55)
    lamp(k, .95, y, 2.55)
    k.mark("front", (0, -3.1, z))


def kiosk_pulsa(k, w):
    """Kios pulsa selebar gerobak, kotak kayu dengan jendela etalase."""
    y = -3.7
    k.span("concrete_light", -w / 2, w / 2, -3.9, -1.9, -.03, .1, .025)
    k.wall("trim_orange", -.95, .95, .1, 2.35, y, .1, [(-.75, .75, .95, 2.0)])
    k.span("trim_orange", -.95, -.86, y + .08, -2.0, .1, 2.35)
    k.span("trim_orange", .86, .95, y + .08, -2.0, .1, 2.35)
    k.span("trim_orange", -.95, .95, -2.1, -2.0, .1, 2.35)
    k.span("cloth_cream", -.86, .86, -2.13, -2.1, .1, 2.3, .003)
    k.box("trim_cream", (1.96, .02, .22), (0, y - .012, .55), .006)
    k.box("wood_light", (1.7, .5, .05), (0, y - .02, .92), .015)
    for i in range(3):
        k.box("wood_light", (1.6, .2, .03), (0, -2.24, 1.1 + i * .36), .006)
        for j in range(9):
            c = ["trim_red", "plastic_blue", "trim_mustard", "trim_moss", "cloth_plum"][(i * 2 + j) % 5]
            k.box(c, (.12, .05, .19), (-.66 + j * .165, -2.24, 1.13 + i * .36), .012)
    # Kotak kaca aksesoris HP di meja.
    k.box("glass_clear", (1.0, .3, .2), (-.2, y, .97), .01)
    for i in range(5):
        k.box(["ink", "trim_blue", "cloth_red"][i % 3], (.09, .15, .02), (-.58 + i * .19, y, .985), .008)
    k.box("glow_cool", (.8, .08, .05), (0, -3.2, 2.24), .015)
    k.box("trim_red", (2.2, .06, .05), (0, y - .62, 2.02), .012)
    with k.at():
        for i in range(8):
            c = "cloth_red" if i % 2 else "cloth_cream"
            xa = -1.08 + i * .27
            k.extrude(c, [(y + .05, 2.36), (y - .62, 2.06), (y - .62, 2.03), (y + .05, 2.33)], xa, xa + .27, .006)
    k.span("roof_zinc", -1.05, 1.05, y - .05, -1.9, 2.34, 2.42, .02)
    sign(k, "sign_pulsa", 1.5, .75, 0, y + .15, 2.42, tilt=.06, frame="trim_red", back=True)
    k.span("wall_plaster", -w / 2, w / 2, -1.8, -1.6, 0, 2.2, .03)
    k.span("concrete_light", -w / 2 - .02, w / 2 + .02, -1.86, -1.54, 2.2, 2.28, .02)
    k.mark("counter", (0, y - .55, 0), math.pi)


def pos_ronda(k, w):
    """Balai jaga malam: panggung kayu, dinding setengah, kentongan."""
    y0, y1 = -3.9, -1.7
    k.span("concrete_light", -w / 2, w / 2, y0, y1, -.03, .12, .03, 2)
    k.span("wood_light", -w / 2 + .1, w / 2 - .1, y0 + .55, y1 - .05, .36, .42, .02)
    for i in range(9):
        k.box("wood" if i % 3 == 0 else "wood_light", (.262, 1.6, .02), (-w / 2 + .235 + i * .266, (y0 + .55 + y1 - .05) / 2, .412), .008)
    k.span("wood_dark", -w / 2 + .12, w / 2 - .12, y0 + .6, y1 - .08, .1, .36, .015)
    for x in (-w / 2 + .12, w / 2 - .12):
        for yy in (y0 + .12, y1 - .12):
            k.box("trim_moss", (.13, .13, 2.2), (x, yy, .1), .025, seg=2)
    k.span("trim_moss", -w / 2 + .1, w / 2 - .1, y1 - .14, y1 - .08, .42, 1.25, .015)
    for i in range(14):
        k.box("wall_cream", (.13, .03, .75), (-w / 2 + .28 + i * .157, y1 - .15, .46), .012)
    for s in (-1, 1):
        k.span("wall_cream", s * (w / 2 - .12) - .03, s * (w / 2 - .12) + .03, y0 + .9, y1 - .14, .42, 1.0, .015)
        k.span("trim_moss", s * (w / 2 - .12) - .05, s * (w / 2 - .12) + .05, y0 + .85, y1 - .1, 1.0, 1.07, .015)
    k.span("trim_moss", -w / 2 + .1, w / 2 - .1, y1 - .17, y1 - .07, 1.25, 1.32, .015)
    gable_roof(k, -w / 2, w / 2, y0 + .1, y1 - .1, 2.28, .75, "roof_tile", .32, "wood_light", side=.18)
    sign(k, "sign_ronda", 1.7, .51, 0, y0 - .02, 2.02 - .0, tilt=.05, frame="trim_mustard")
    # Kentongan digantung di tiang depan.
    k.tube("ink", [(-w / 2 + .32, y0 + .12, 2.2), (-w / 2 + .32, y0 + .12, 1.9)], .008, 4)
    k.lathe("wood", [(0, 0), (.08, .02), (.095, .1), (.095, .6), (.07, .68), (0, .7)], (-w / 2 + .32, y0 + .12, 1.2), 12)
    k.box("shade", (.035, .03, .42), (-w / 2 + .32, y0 + .03, 1.34), .008)
    bulb(k, .2, -2.8, 2.0)
    # Papan catur dan termos, bekas begadang.
    k.box("wood_dark", (.42, .42, .03), (.25, -2.55, .43), .01)
    for i in range(16):
        if (i + i // 4) % 2:
            k.box("cloth_cream", (.09, .09, .005), (.25 - .15 + (i % 4) * .1, -2.55 - .15 + (i // 4) * .1, .46), .001)
    k.lathe("trim_red", [(0, 0), (.06, 0), (.065, .2), (.045, .24), (.045, .3), (0, .3)], (.75, -2.15, .43), 12)
    k.mark("sit_a", (-.55, -3.25, .42))
    k.mark("sit_b", (.75, -3.25, .42))


ALL = [n for n in WIDTH]


def build(name):
    k = Kit(name, sum(map(ord, name)))
    globals()[name](k, WIDTH[name])
    return finish(k)


if __name__ == "__main__":
    names = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else ALL
    for n in names:
        clay.reset()
        build(n)
