"""Kamar kos Jaya: 3 x 3,2 m plus kamar mandi dalam 1,2 x 1,5 m.

    Blender -b --factory-startup -P kamar_jaya.py -- [shot ...|none]

Denah (Blender, meter): x -1,5..1,5, y -1,6..1,6. Jendela di sisi depan (-Y,
wall_s) menghadap gang, pintu ke lorong di belakang (wall_n), kamar mandi nempel
di timur lewat wall_e.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

S = "kamar"
H, BH = 2.6, 2.4
W, D = 1.5, 1.6
c.reset()

# ------------------------------------------------------------ badan ruangan
with group("floor"):
    f = c.box("slab", (2 * W + .2, 2 * D + .2, .1), (0, 0, -.1), None, 0)
    uv_box(f, .8, material=T("room_floor", .6))
with group("bath_floor"):
    uv_box(c.box("slab", (1.3, 1.7, .1), (2.25, .85, -.1), None, 0), .8, material=T("bath_floor", .5))
    c.box("sill", (.1, .7, .02), (1.55, .8, 0), M("ceramic"), .006)
    c.lathe("drain", [(0, .004), (.045, .004), (.05, 0)], (2.0, .28, 0), M("metal_steel"), 16)
    for k in range(3):
        c.box("slot", (.055, .006, .002), (2.0, .265 + k * .015, .004), M("metal_dark"), 0)

two_tone = [(1.05, "paint_mint"), (1.08, "paint_line"), (H, "paint_cream")]
WIN = (-.25, .95, .95, 2.1)  # x0, z0, x1, z1

with group("wall_s"):
    wall((-W - .1, -D, 0), (1, 0), 2 * W + .2, H, .1, (0, -1), [(WIN[0] + W + .1, WIN[1], WIN[2] + W + .1, WIN[3])], two_tone)
    # Kusen, daun jendela, lalu jalusi kaca di atasnya.
    wx, ww = (WIN[0] + WIN[2]) / 2, WIN[2] - WIN[0]
    for x in (WIN[0] + .02, wx, WIN[2] - .02):
        wood_box("jamb", (.05, .13, 1.15), (x, -1.645, .95), .01)
    for z in (.93, 1.62, 2.07):
        wood_box("rail", (ww + .06, .14, .05), (wx, -1.645, z), .012)
    wood_box("sill", (ww + .16, .10, .035), (wx, -1.615, .915), .012)
    for s in (-1, 1):
        x = wx + s * .3
        c.box("pane", (.52, .008, .63), (x, -1.66, .985), M("glass_blue"), 0)
        for z in (.985, 1.59):
            c.box("sash", (.52, .035, .035), (x, -1.655, z), M("paint_teal"), .008)
        for sx in (-1, 1):
            c.box("sash", (.035, .035, .62), (x + sx * .243, -1.655, .99), M("paint_teal"), .008)
        c.box("latch", (.018, .03, .07), (x - s * .243, -1.625, 1.25), M("metal_brass"), .006)
        for k in range(5):
            c.box("louvre", (.53, .075, .008), (x, -1.65, 1.70 + k * .075), M("glass_frost"), 0, rot=(.75, 0, 0))
    # Kertas di tembok kiri jendela.
    art(S, "goals", .25, (-.62, -1.594, 1.55), (0, 0, PI), curl=.02)
    for i, (n, x, z, r) in enumerate((("sticky_a", -.83, 1.22, .06), ("sticky_b", -.72, 1.21, -.05), ("sticky_c", -.61, 1.23, .03))):
        art(S, n, .095, (x, -1.594, z), (0, r, PI), curl=.016)
    c.box("tape", (.07, .003, .025), (-.62, -1.597, 1.715), M("cloth_mustard"), 0)
    # Colokan dekat meja.
    c.box("socket", (.09, .015, .09), (1.12, -1.593, .30), M("white"), .008)

with group("wall_n"):
    wall((-W - .1, D, 0), (1, 0), 2 * W + .2, H, .1, (0, 1), [(.5 + W + .1, 0, 1.3 + W + .1, 1.95)], two_tone)
    for x in (.475, 1.325):
        wood_box("frame", (.055, .13, 2.0), (x, 1.645, 0), .01)
    wood_box("frame", (.905, .13, .055), (.9, 1.645, 1.95), .01)
    # Kalender toko beras, paku, dan sakelar.
    art(S, "calendar", .32, (-.02, 1.592, 1.62), curl=.035)
    c.box("strip", (.33, .012, .02), (-.02, 1.592, 1.835), M("plastic_red"), .004)
    c.tube("nail", [(-.10, 1.592, 1.85), (-.02, 1.59, 1.90), (.06, 1.592, 1.85)], .003, M("ink"), 4, smooth=False)
    c.box("switch", (.08, .014, .11), (.36, 1.593, 1.10), M("white"), .008)
    c.box("rocker", (.035, .012, .055), (.36, 1.585, 1.127), M("cream"), .006)
    art(S, "wifi", .21, (.33, 1.594, 1.42), (0, -.04, 0), curl=.018)

with group("wall_w"):
    wall((-W, -D, 0), (0, 1), 2 * D, H, .1, (-1, 0), (), two_tone)
    # Foto keluarga tepat di atas kasur, poster konser agak ke ujung kaki.
    yaw = PI / 2
    for z in (-1, 1):
        wood_box("frame", (.03, .46, .035), (-1.485, .98, 1.54 + z * .16 - .0175), .008)
    for y in (-1, 1):
        wood_box("frame", (.03, .035, .355), (-1.485, .98 + y * .213, 1.3625), .008)
    art(S, "photo", .40, (-1.489, .98, 1.54), (0, 0, yaw))
    art(S, "poster", .42, (-1.494, .22, 1.62), (0, .025, yaw), curl=.03)
    for dy, dz in ((-.18, .28), (.18, .29)):
        c.box("tape", (.003, .06, .022), (-1.497, .22 + dy, 1.62 + dz), M("cloth_mustard"), 0, rot=(.5, 0, 0))
    # Lampu kelap-kelip digantung sekenanya, biar malam kamarnya hangat.
    pts = [(-1.48, -.45 + t * 2.0 / 24, 2.14 - .13 * abs(math.sin(t / 24 * PI * 2.5)) - .02) for t in range(25)]
    cable(pts, .003, "metal_dark")
    for i in range(1, 25, 2):
        x, y, z = pts[i]
        c.blob("bulb", (.028, .028, .042), (x + .004, y, z - .026), M("glow_string"), 1)

with group("wall_e"):
    wall((W, -D, 0), (0, 1), 2 * D, H, .1, (1, 0), [(.45 + D, 0, 1.15 + D, 1.95)], two_tone)
    for y in (.425, 1.175):
        c.box("frame", (.13, .055, 2.0), (1.545, y, 0), M("paint_teal"), .01)
    c.box("frame", (.13, .805, .055), (1.545, .8, 1.95), M("paint_teal"), .01)
    # Sisi kamar mandi dari dinding yang sama: ubin bawah, cat atas.
    for y0, y1 in ((.1, .3975), (1.2025, 1.6)):
        ob = c.box("tile", (.012, y1 - y0, 1.5), (1.606, (y0 + y1) / 2, 0), None, 0)
        uv_box(ob, .8, material=T("bath_wall", .4))
        c.box("cap", (.022, y1 - y0, .025), (1.611, (y0 + y1) / 2, 1.5), M("ceramic_blue"), .006)
        c.box("paint", (.010, y1 - y0, BH - 1.5), (1.605, (y0 + y1) / 2, 1.5), M("paint_cream"), 0)
    c.box("paint", (.010, .806, BH - 2.004), (1.605, .8, 2.004), M("paint_cream"), 0)
    wood_box("shelf", (.20, .72, .025), (1.40, -1.08, 1.42), .008)
    for y in (-1.36, -.80):
        c.tube("bracket", [(1.49, y, 1.30), (1.49, y, 1.41), (1.33, y, 1.415)], .007, M("metal_dark"), 6, smooth=False)
    # Buku, tanaman kecil, dan celengan ayam.
    for i, (hh, t) in enumerate(((.20, .034), (.17, .03), (.19, .028), (.18, .036), (.21, .026))):
        y = -1.37 + i * .041
        lean = .16 if i == 4 else 0
        col = ("plastic_teal", "plastic_red", "plastic_yellow", "cloth_plum", "cloth_moss")[i]
        c.box("book", (.14, t, hh), (1.405, y + (.012 if lean else 0), 1.445), M(col), .005, 1, rot=(-lean, 0, 0))
        c.box("pages", (.13, t * .7, hh - .012), (1.412, y + (.012 if lean else 0), 1.452), M("paper"), 0, rot=(-lean, 0, 0))
    plant((1.40, -.78, 1.445), .17, .042, "ceramic_blue", 9, 1)
    body = [c.blob("hen", (.10, .14, .11), (1.40, -.99, 1.505), None, 3), c.blob("hen", (.065, .065, .075), (1.40, -1.05, 1.57), None, 3), c.blob("hen", (.05, .06, .08), (1.40, -.925, 1.555), None, 3)]
    fuse(body, "hen", .007, 4, 700, M("terracotta"))
    c.blob("comb", (.015, .04, .03), (1.40, -1.05, 1.61), M("chili"), 2)
    c.lathe("beak", [(.012, 0), (0, .025)], (1.40, -1.082, 1.565), M("plastic_yellow"), 8, (PI / 2, 0, 0))
    for s in (-1, 1):
        c.blob("eye", (.009, .009, .009), (1.40 + s * .029, -1.068, 1.58), M("ink"), 2)

with group("ceiling"):
    c.box("slab", (2 * W + .2, 2 * D + .2, .06), (0, 0, H), M("paint_ceiling"), 0)
    for y in (-1, 1):
        c.box("cove", (2 * W, .04, .04), (0, y * 1.58, H - .04), M("paint_ceiling"), .012)
    for x in (-1, 1):
        c.box("cove", (.04, 2 * D, .04), (x * 1.48, 0, H - .04), M("paint_ceiling"), .012)
with group("lamp", (0.1, .1, H), parent=node("ceiling")):
    c.lathe("rose", [(.05, -.03), (.055, -.005), (.05, 0)], (0, 0, 0), M("white"), 16)
    cable([(0, 0, -.02), (.006, 0, -.12), (0, 0, -.22)], .005)
    c.lathe("shade", [(.03, -.21), (.05, -.225), (.13, -.30), (.17, -.335), (.166, -.342), (.12, -.306), (.045, -.24)], (0, 0, 0), M("plastic_yellow"), 28)
    c.blob("bulb", (.085, .085, .10), (0, 0, -.315), M("glow_lamp"), 3)

# ------------------------------------------------------------ pintu
with group("door", (1.30, 1.615, 0), parent=node("wall_n")):
    # Engsel di x = 1,30, daunnya memanjang ke -X.
    wood_box("leaf", (.79, .04, 1.94), (-.40, .02, .005), .008)
    for z, h in ((.14, .72), (.98, .82)):
        wood_box("panel", (.55, .014, h), (-.40, -.002, z), .006)
    c.lathe("plate", [(0, 0), (.028, 0), (.028, .008), (0, .01)], (-.73, 0, .75), M("metal_brass"), 14, (PI / 2, 0, 0))
    c.tube("handle", [(-.73, 0, .75), (-.73, -.045, .75), (-.62, -.05, .75)], .011, M("metal_brass"), 8)
    c.box("bolt", (.09, .015, .025), (-.72, -.006, 1.10), M("metal_steel"), .004)
    wood_box("hook_rail", (.62, .022, .06), (-.40, -.012, 1.66), .008)
    for i in range(4):
        x = -.64 + i * .16
        c.tube("hook", [(x, -.02, 1.69), (x, -.055, 1.675), (x, -.065, 1.70)], .007, M("metal_brass"), 6)
with group("door_clothes", (0, 0, 0), parent=node("door")):
    garment("shirt", LONG, M("cloth_navy"), (-.55, -.028, 1.685), .05, seed=2, squeeze=.86, thick=.045, trim="cloth_blue", buttons=True, target=1200)
    garment("tee", SHIRT, M("cloth_mustard"), (-.24, -.03, 1.69), -.08, seed=5, squeeze=.84, thick=.045, trim="cloth_brick", target=1100)
    c.tube("strap", [(-.40, -.06, 1.70), (-.43, -.085, 1.52), (-.40, -.10, 1.40), (-.36, -.085, 1.52), (-.395, -.06, 1.70)], .008, M("cloth_brick"), 6)
    c.place(fuse([c.box("tote", (.19, .05, .20), (0, 0, -.2), None, .02, 3)], "tote", .012, 6, 300, M("cloth_brick")), (-.395, -.10, 1.42))

with group("door_bath", (1.60, 1.14, .02), yaw=-.35, parent=node("wall_e")):
    # Pintu PVC kamar mandi, engsel di sisi utara, membuka ke dalam.
    c.box("leaf", (.03, .67, 1.91), (-.02, -.345, 0), M("ceramic_green"), .01, 3)
    for i in range(6):
        c.box("rib", (.036, .075, 1.72), (-.02, -.065 - i * .11, .10), M("plastic_green"), .012)
    for s in (-1, 1):
        c.lathe("knob", [(.012, 0), (.012, .025), (.026, .035), (.022, .055), (0, .06)], (-.02 + s * .012, -.63, .75), M("metal_steel"), 14, (0, s * PI / 2, 0))

# ------------------------------------------------------------ tirai
with group("curtain", (0, .022, 0), parent=node("wall_s")):
    c.tube("rod", [(-.42, -1.545, 2.23), (1.12, -1.545, 2.23)], .011, M("wood_light"), 8)
    for x in (-.43, 1.13):
        c.blob("finial", (.04, .04, .04), (x, -1.545, 2.23), M("wood_light"), 2)
    for x, side in ((-.10, -1), (.80, 1)):
        curtain("drape", .56, 1.36, T("curtain", 1, "cloth_"), (x, -1.545, .865), 6, .024, (.52, .17, side), seed=side)
        c.tube("tie", [(x + side * .28, -1.55, 1.40), (x + side * .20, -1.49, 1.375), (x + side * .11, -1.505, 1.385), (x + side * .10, -1.55, 1.40)], .012, M("cloth_brick"), 6)

# ------------------------------------------------------------ kasur
with group("bed", (-1.0, .58, 0)):
    for sx in (-1, 1):
        for sy in (-1, 0, 1):
            wood_box("leg", (.07, .07, .10), (sx * .42, sy * .87, 0), .012)
        wood_box("side", (.035, 1.90, .09), (sx * .465, 0, .075), .012)
    for sy in (-1, 1):
        wood_box("end", (.93, .035, .09), (0, sy * .935, .075), .012)
    wood_box("deck", (.91, 1.86, .02), (0, 0, .145), 0)
    matt = cushion("mattress", (.93, 1.87, .185), T("sheet", 1, "cloth_"), (0, 0, .158), .055, .007, (.31, .010), .55, 3, 16)
    for z in (.195, .305):
        pts = []
        for cx, cy, a0 in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
            for k in range(5):
                a = (a0 + k / 4) * PI / 2
                pts.append((cx * .416 + .058 * math.cos(a), cy * .888 + .058 * math.sin(a), z))
        pts.append(pts[0])
        c.tube("piping", pts, .006, M("cloth_brick"), 4, smooth=False)
    mattress = bpy.context.scene.objects["mattress"]
    bpy.context.view_layer.update()

    def heap(u, v):
        # Dirapatkan bergelombang dulu supaya jatuhnya berlipat, bukan rata.
        x = -.52 + u * 1.10 + .03 * math.sin(v * 9)
        y = -.94 + v * .86 + .07 * math.sin(u * 5 + .6) * v
        z = .40 + .020 * math.sin(v * 24 + 1.6 * math.sin(u * 5)) + .012 * math.sin(u * 15 + v * 7)
        return (x, y, z)
    drop_cloth("blanket_raw", 1.22, 1.0, 56, heap, [mattress], M("cloth_teal"), 26, .026, 3400, stiff=3)
    blanket_raw = bpy.context.view_layer.objects.active
    blanket_raw["node"] = True
# Selimut node sendiri: perlu disembunyikan waktu Jaya rebahan di atasnya.
blanket_raw.name = "blanket_mesh"
del blanket_raw["node"]
with group("blanket", (-1.0, .58, 0)):
    dup = c._object("blanket_part", (lambda b: (b.from_mesh(blanket_raw.data), b)[1])(bmesh.new()), None)
    dup.data.materials.append(M("cloth_teal"))
    bpy.data.objects.remove(blanket_raw)
with group("pillow", (-.94, 1.29, .343)):
    pillow("p", (.62, .40, .17), M("cloth_cream"), (0, 0, .062), (.10, 0, -.05), 3, 20)
with group("bolster", (-1.33, .78, .343)):
    bolster("g", .82, .098, [M("cloth_blue"), M("cloth_cream"), M("cloth_cream")], (0, 0, .09), (0, 0, PI / 2 + .03), .006)
with group("phone", (-.66, .98, .352), yaw=.5):
    c.box("body", (.075, .15, .011), (0, 0, 0), M("plastic_dark"), .005, 2)
    art(S, "phone", .066, (0, 0, .0118), (-PI / 2, 0, 0), screen=True, height=.135)

# ------------------------------------------------------------ meja lipat
TX, TY = .33, -1.21
with group("table", (TX, TY, 0)):
    wood_box("top", (.92, .50, .028), (0, 0, .532), .013, seg=3, tile="plank", scale=1.1)
    c.box("rim", (.88, .46, .02), (0, 0, .514), M("metal_dark"), .006)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.tube("leg", [(sx * .39, sy * .20, .012), (sx * .39, -sy * .20, .52)], .012, M("metal_steel"), 8)
            c.blob("foot", (.035, .035, .025), (sx * .39, sy * .20, .012), M("plastic_dark"), 2)
        c.blob("pin", (.03, .035, .035), (sx * .39, 0, .266), M("metal_dark"), 2)
    c.tube("bar", [(-.39, .20, .03), (.39, .20, .03)], .009, M("metal_steel"), 6)
with group("laptop", (.32, -1.17, .56), yaw=PI):
    # Laptop menghadap orang yang duduk di sisi +Y, jadi diputar setengah lingkaran.
    c.box("base", (.33, .225, .016), (0, 0, 0), M("plastic_grey"), .007, 3)
    art(S, "keys", .28, (0, .022, .0168), (-PI / 2, 0, 0), height=.105)
    c.box("pad", (.10, .055, .001), (0, -.072, .0162), M("grey"), 0)
with group("laptop_lid", (0, .108, .014), parent=node("laptop")):
    tilt = -.30
    c.box("lid", (.33, .012, .215), (0, 0, 0), M("plastic_grey"), .006, 3, rot=(tilt, 0, 0))
    c.place(c.box("bezel", (.312, .002, .196), (0, -.0065, .009), M("plastic_dark"), 0), rot=(tilt, 0, 0))
    c.place(art(S, "laptop", .292, (0, -.0080, .107), screen=True, height=.180), rot=(tilt, 0, 0))
    c.place(c.box("sticker", (.05, .002, .05), (.06, .0065, .09), M("cloth_orange"), 0), rot=(tilt, 0, 0))
    c.place(c.lathe("sticker", [(0, 0), (.026, 0), (.026, .001), (0, .001)], (-.05, .006, .13), M("cloth_mustard"), 16, (-PI / 2, 0, 0)), rot=(tilt, 0, 0))
with group("desk_clutter", (TX, TY, .56)):
    mug("ceramic_blue", .036, .075, "coffee", (.34, .03, 0), .6)
    # Gelas pulpen, mangkuk bekas mi, dan kabel charger.
    c.lathe("cup", [(0, 0), (.032, 0), (.034, .09), (.030, .09), (.029, .01)], (-.37, -.15, 0), M("plastic_red"), 16)
    for i, m in enumerate(("plastic_blue", "plastic_yellow", "ink", "plastic_green")):
        a = i * 1.6
        c.tube("pen", [(-.37 + math.cos(a) * .008, -.15 + math.sin(a) * .008, .012), (-.37 + math.cos(a) * .036, -.15 + math.sin(a) * .036, .145)], .0045, M(m), 5)
    c.lathe("bowl", [(0, .0), (.035, 0), (.04, .008), (.075, .045), (.082, .062), (.077, .062), (.066, .04), (0, .02)], (-.29, .06, 0), M("ceramic"), 24)
    c.lathe("broth", [(0, .040), (.066, .040)], (-.29, .06, 0), M("sauce_brown"), 18)
    c.tube("fork", [(-.32, .09, .045), (-.25, .02, .075), (-.18, -.03, .088)], .004, M("metal_steel"), 5)
    c.box("note", (.13, .17, .012), (-.18, -.15, 0), M("cloth_brick"), .004, 1, rot=(0, 0, .25))
    c.box("note", (.12, .16, .010), (-.18, -.15, .012), M("paper"), .003, 1, rot=(0, 0, .30))
    cable([(.155, .035, .006), (.24, -.05, .006), (.36, -.12, .006), (.44, -.205, .008), (.475, -.245, -.06), (.56, -.30, -.25), (.75, -.35, -.248)], .0045)
with group("stool", (.32, -.70, 0)):
    stool()
    # Bantal duduk tipis, karena bangku plastik lama-lama keras juga.
with group("power_strip", (.72, -1.42, 0)):
    c.box("bar", (.26, .06, .035), (0, 0, 0), M("white"), .010)
    for i in range(3):
        c.lathe("hole", [(0, .036), (.018, .036)], (-.08 + i * .08, 0, 0), M("plastic_grey"), 12)
    c.box("plug", (.04, .04, .035), (0, 0, .034), M("plastic_dark"), .008)
    c.box("plug", (.045, .045, .04), (.08, 0, .034), M("white"), .008)
    # Kabel kipas menyusur lantai ke colokan di tembok.
    cable([(.60, 1.02, .02), (.52, .86, .006), (.28, .70, .006), (.24, .35, .006), (.36, .05, .006), (.42, -.10, .03), (.41, -.155, .29)], .005)
    cable([(-.13, 0, .018), (-.22, .08, .006), (-.10, .20, .006), (.16, .17, .006), (.34, .02, .006), (.40, -.10, .05), (.40, -.155, .33)], .006, "white")
    cable([(.08, .02, .065), (.06, .14, .03), (-.10, .30, .006), (-.25, .52, .006), (-.60, .62, .006), (-1.12, .80, .006), (-1.16, 1.30, .006), (-1.17, 1.90, .006), (-1.19, 2.20, .02), (-1.218, 2.30, .12), (-1.222, 2.32, .32), (-1.25, 2.33, .362), (-1.33, 2.34, .356)], .004, "white")

# ------------------------------------------------------------ lemari
with group("wardrobe", (-1.235, -1.10, 0), yaw=PI / 2):
    w, d, h = .90, .50, 1.80
    for x in (-1, 1):
        wood_box("side", (.03, d, h - .08), (x * (w / 2 - .015), 0, .07), .008)
        for y in (-1, 1):
            wood_box("foot", (.06, .06, .08), (x * .39, y * .19, 0), .012)
    wood_box("top", (w + .04, d + .03, .035), (0, -.005, h - .03), .012, seg=3)
    wood_box("bottom", (w - .02, d - .01, .03), (0, 0, .07), .006)
    wood_box("back", (w - .02, .015, h - .1), (0, d / 2 - .02, .08), 0)
    wood_box("drawer", (w - .07, .03, .26), (0, -d / 2 + .012, .11), .010, seg=3)
    for x in (-.2, .2):
        c.lathe("knob", [(.007, 0), (.007, .012), (.017, .02), (.014, .032), (0, .035)], (x, -d / 2 - .002, .24), M("metal_brass"), 12, (PI / 2, 0, 0))
    wood_box("inner", (w - .06, .40, .02), (0, 0, .385), 0)
    # Isi lemari yang kelihatan dari celah pintu.
    for i, m in enumerate(("cloth_brick", "cloth_cream", "cloth_moss", "cloth_blue", "cloth_mustard")):
        c.box("folded", (.32, .28, .055), (-.22, -.04 + .01 * (i % 2), .405 + i * .052), M(m), .024, 3, rot=(0, 0, .04 * (-1) ** i))
    c.tube("rail", [(-.42, 0, 1.62), (.42, 0, 1.62)], .010, M("metal_steel"), 6)
    for i, m in enumerate(("cloth_blue", "cloth_brick", "cloth_cream", "cloth_plum")):
        c.box("hung", (.045, .36, .62), (-.36 + i * .085, 0, .94), M(m), .02, 3)
    # Barang di atas lemari: koper dan kardus.
    c.box("case", (.60, .36, .19), (-.08, .02, h + .005), M("cloth_plum"), .035, 3)
    for x in (-.26, .10):
        c.box("belt", (.035, .365, .194), (x, .02, h + .003), M("cloth_mustard"), .035, 3)
    c.tube("casegrip", [(-.14, -.155, h + .10), (-.13, -.185, h + .10), (-.03, -.185, h + .10), (-.02, -.155, h + .10)], .009, M("metal_dark"), 8)
for side in (-1, 1):
    with group(f"wardrobe_door_{'l' if side < 0 else 'r'}", (side * .432, -.252, .385), yaw=-.55 if side < 0 else 0, parent=node("wardrobe")):
        c.box("leaf", (.428, .026, 1.38), (-side * .215, 0, 0), M("paint_teal"), .009, 3)
        for z, hh in ((.06, .58), (.70, .60)):
            c.box("panel", (.31, .012, hh), (-side * .215, -.014, z), M("paint_mint"), .008, 2)
        c.lathe("knob", [(.007, 0), (.007, .012), (.018, .02), (.015, .034), (0, .037)], (-side * .39, -.012, .62), M("metal_brass"), 12, (PI / 2, 0, 0))

# ------------------------------------------------------------ rak dapur mini
with group("rack", (1.31, -1.10, 0), yaw=-PI / 2):
    for x in (-1, 1):
        for y in (-1, 1):
            c.tube("post", [(x * .36, y * .14, 0), (x * .36, y * .14, .92)], .012, M("metal_steel"), 8)
            c.blob("cap", (.032, .032, .02), (x * .36, y * .14, .92), M("plastic_dark"), 2)
    for z in (.10, .40, .70):
        c.box("shelf", (.74, .31, .022), (0, 0, z), M("white"), .008)
    # Bawah: kardus kiriman Ibu. Tengah: mi, telur, minyak. Atas: rice cooker.
    c.box("carton", (.36, .27, .20), (-.14, 0, .122), M("cardboard"), .008)
    c.box("tape", (.07, .272, .202), (-.14, 0, .1215), M("cream"), .008)
    art(S, "box_label", .24, (-.14, -.1385, .222))
    c.box("bin", (.22, .25, .17), (.21, 0, .122), M("plastic_blue"), .025, 3)
    for i in range(4):
        x, y = -.25 + i * .012, .02 - i * .012
        k = i % 3
        pk = cushion("pack", (.13, .10, .032), M(("plastic_yellow", "plastic_red", "plastic_green")[k]), (x, y, .422 + i * .031), .012, .004, None, None, 2, 4)
    for k in range(3):
        pack = cushion("pack", (.12, .03, .145), M(("plastic_yellow", "plastic_red", "plastic_green")[k]), (-.10 + k * .028, -.06 - k * .034, .422), .012, .003, None, None, 2, 4)
        art(S, f"noodle_{k}", .108, (-.10 + k * .028, -.0762 - k * .034, .497), height=.135)
    c.box("tray", (.16, .13, .03), (.10, .02, .422), M("cardboard"), .012)
    for i in range(6):
        c.blob("egg", (.040, .040, .052), (.055 + (i % 3) * .045, -.008 + (i // 3) * .055, .463), M("egg"), 2)
    bottle("tea", .032, .23, (.24, .03, .422), "plastic_yellow")
    bottle("sauce_red", .024, .18, (.31, .0, .422), "plastic_green")
with group("rice_cooker", (1.31, -1.24, .722), yaw=-PI / 2):
    c.lathe("body", [(0, 0), (.105, 0), (.118, .012), (.128, .06), (.128, .155), (.122, .165), (0, .165)], (0, 0, 0), M("ceramic"), 32)
    c.lathe("band", [(.1285, .118), (.131, .124), (.131, .136), (.1285, .142)], (0, 0, 0), M("plastic_red"), 32)
    c.lathe("lid", [(.126, .165), (.124, .185), (.09, .215), (.03, .228), (0, .229)], (0, 0, 0), M("plastic_grey"), 32)
    c.tube("handle", [(-.05, 0, .222), (-.04, 0, .255), (.04, 0, .255), (.05, 0, .222)], .010, M("plastic_dark"), 8)
    label(S, "cooker", .1300, .035, .055, arc=.75, seg=8)
    for s in (-1, 1):
        c.box("ear", (.03, .05, .02), (s * .135, 0, .12), M("plastic_dark"), .008)
with group("rack_top", (1.31, -.92, .722), yaw=-PI / 2):
    mug("ceramic", .036, .07, None, (-.03, -.05, 0), .5)
    mug("ceramic_green", .034, .07, None, (.10, -.06, 0), 2.4)
    for i in range(3):
        c.lathe("plate", [(0, .0), (.05, 0), (.085, .014), (.087, .018), (.05, .006), (0, .006)], (.02, .06, i * .009), M(("ceramic", "ceramic_blue", "ceramic")[i]), 24)
    c.lathe("jar", [(0, 0), (.03, 0), (.032, .08), (.03, .085), (0, .085)], (.13, .05, 0), M("fried_dark"), 16)
    c.lathe("jarlid", [(.034, .085), (.034, .10), (0, .102)], (.13, .05, 0), M("plastic_red"), 16)

# ------------------------------------------------------------ kipas angin
with group("fan", (1.18, -.38, 0), yaw=-1.15):
    c.lathe("base", [(0, 0), (.15, 0), (.158, .012), (.15, .028), (.05, .045), (.024, .07), (.022, .10)], (0, 0, 0), M("plastic_teal"), 32)
    c.tube("pole", [(0, 0, .08), (0, 0, .70)], .015, M("ceramic"), 10)
    c.lathe("collar", [(.022, .42), (.026, .43), (.026, .47), (.022, .48)], (0, 0, 0), M("plastic_teal"), 14)
    for i in range(3):
        c.box("key", (.022, .02, .012), (-.035 + i * .035, -.085, .034), M(("plastic_red", "ceramic", "ceramic")[i]), .004, rot=(.35, 0, 0))
with group("fan_head", (0, 0, .76), parent=node("fan")):
    c.lathe("motor", [(0, -.03), (.055, -.03), (.066, .0), (.060, .07), (.035, .10), (0, .105)], (0, 0, 0), M("plastic_teal"), 20, (-PI / 2, 0, 0))
    c.box("neck", (.04, .05, .09), (0, .02, -.10), M("plastic_teal"), .012)
    for y, rr in ((-.115, .185), (-.03, .185), (-.075, .203)):
        ring = [(math.cos(a) * rr, y, math.sin(a) * rr) for a in (2 * PI * k / 32 for k in range(33))]
        c.tube("ring", ring, .005 if rr > .2 else .003, M("metal_steel"), 4, smooth=False)
    for k in range(20):
        a = 2 * PI * k / 20
        ca, sa = math.cos(a), math.sin(a)
        c.tube("wire", [(ca * .03, -.128, sa * .03), (ca * .15, -.125, sa * .15), (ca * .203, -.075, sa * .203), (ca * .15, -.022, sa * .15), (ca * .05, -.015, sa * .05)], .0019, M("metal_steel"), 4, smooth=False)
    c.lathe("badge", [(0, 0), (.04, 0), (.036, .008), (0, .010)], (0, -.124, 0), M("plastic_yellow"), 20, (PI / 2, 0, 0))
with group("fan_blades", (0, -.075, 0), parent=node("fan_head")):
    # Node sendiri supaya bisa diputar runtime di sumbu depan-belakang.
    c.lathe("hub", [(0, -.02), (.03, -.02), (.034, .0), (.028, .02), (0, .024)], (0, 0, 0), M("plastic_yellow"), 18, (PI / 2, 0, 0))
    for k in range(4):
        def blade(u, v, a0=k * PI / 2):
            r = .025 + u * .145
            a = a0 + (v - .5) * (.45 + .75 * math.sin(u * PI * .62)) + u * .35
            return (math.cos(a) * r, (v - .5) * .045, math.sin(a) * r)
        b = surface("blade", 7, 6, blade, M("plastic_blue"))
        b.modifiers.new("t", "SOLIDIFY").thickness = .004

with group("water_gallon", (1.31, .10, 0)):
    c.lathe("body", [(0, 0), (.12, 0), (.132, .015), (.132, .09), (.124, .10), (.132, .11), (.132, .19), (.124, .20), (.132, .21), (.130, .27), (.10, .315), (.035, .335), (.032, .37), (0, .37)], (0, 0, 0), M("glass_blue"), 28)
    c.lathe("water", [(0, .008), (.118, .008), (.126, .02), (.126, .085), (.118, .1), (.126, .115), (.126, .185), (0, .185)], (0, 0, 0), M("ceramic_blue"), 24)
    c.lathe("pump", [(.04, .36), (.042, .40), (.036, .42), (.036, .455), (.028, .47), (0, .472)], (0, 0, 0), M("plastic_teal"), 18)
    c.tube("spout", [(0, 0, .44), (0, -.09, .45), (0, -.125, .41)], .009, M("metal_steel"), 8)

# ------------------------------------------------------------ lantai
with group("rug", (.16, .42, 0)):
    c.box("rug", (1.10, 1.30, .014), (0, 0, 0), M("cloth_brick"), .006, 2)
    c.box("rug_in", (.98, 1.18, .016), (0, 0, 0), M("cloth_cream"), .006, 2)
    c.box("rug_mid", (.88, 1.08, .018), (0, 0, 0), M("cloth_mustard"), .006, 2)
    for k in range(3):
        # Motif belah ketupat tenun, tiga berderet.
        c.box("motif", (.25, .25, .0195), (0, -.35 + k * .35, 0), M("cloth_brick"), .004, 1, rot=(0, 0, PI / 4))
        c.box("motif", (.14, .14, .021), (0, -.35 + k * .35, 0), M("cloth_cream"), .004, 1, rot=(0, 0, PI / 4))
    for k in range(27):
        for s in (-1, 1):
            x = -.53 + k * .0408
            c.tube("fringe", [(x, s * .645, .008), (x + .006 * math.sin(k * 2.1), s * .69, .004)], .005, M("cloth_cream"), 4, smooth=False)
with group("doormat", (.90, 1.36, 0)):
    c.box("mat", (.56, .34, .018), (0, 0, 0), M("cloth_grey"), .008, 2)
    for i in range(5):
        c.box("stripe", (.50, .028, .021), (0, -.12 + i * .06, 0), M(("cloth_brick", "cloth_mustard", "cloth_teal")[i % 3]), .008, 1)
with group("sandals", (1.06, .96, 0)):
    sandals((0, 0, 0), .35)
with group("backpack", (.20, 1.40, 0), yaw=-.18):
    m = M("cloth_orange")
    # Badan tasnya dilebur dari beberapa gumpalan, atasnya agak merunduk.
    body = [c.box("b", (.32, .18, .34), (0, 0, .01), None, .07, 4), c.blob("b", (.31, .22, .24), (0, -.01, .33), None, 3), c.box("b", (.25, .09, .18), (0, -.105, .045), None, .035, 3)]
    ob = fuse(body, "bag", .012, 7, 2200, m)
    warp(ob, lambda co: Vector((co.x, co.y + .05 * (co.z / .4) ** 2 + wob(co, 8, .012, 4), co.z)))
    zipper = [(math.cos(a) * .125, .27 + .11 * math.sin(a)) for a in (k * PI / 14 for k in range(15))]
    c.tube("zip", on_surface(ob, zipper, .002), .006, M("cloth_brick"), 5, res=2)
    pocket = on_surface(ob, [(-.095 + k * .19 / 8, .20) for k in range(9)], .002)
    c.tube("zip", pocket, .006, M("cloth_brick"), 5, res=2)
    x, y, z = pocket[-1]
    c.tube("pull", [(x, y - .004, z), (x + .004, y - .014, z - .035)], .005, M("metal_brass"), 5, smooth=False)
    c.tube("grab", [(-.05, .03, .43), (-.035, .02, .485), (.035, .02, .485), (.05, .03, .43)], .012, M("cloth_brick"), 8)
    for s in (-1, 1):
        c.tube("strap", [(s * .09, .10, .42), (s * .19, .07, .36), (s * .235, .0, .16), (s * .22, -.03, .035), (s * .16, .03, .02)], .015, M("cloth_brick"), 8)
        c.box("buckle", (.035, .02, .03), (s * .232, -.012, .15), M("metal_dark"), .006)
with group("laundry", (-.30, 1.36, 0)):
    c.lathe("basket", [(0, 0), (.12, 0), (.13, .01), (.155, .24), (.168, .25), (.166, .265), (.148, .262), (.124, .02), (0, .015)], (0, 0, 0), M("plastic_pink"), 26)
    for k in range(3):
        c.lathe("band", [(.139 + k * .008, .06 + k * .06), (.145 + k * .008, .07 + k * .06), (.144 + k * .008, .085 + k * .06)], (0, 0, 0), M("plastic_red"), 26)
    lump = [c.blob("l", (.22, .20, .16), (-.02, .01, .235), None, 3), c.blob("l", (.13, .15, .13), (.06, -.04, .275), None, 3)]
    a = fuse(lump, "wash", .012, 3, 900, M("cloth_cream"))
    warp(a, lambda co: co + Vector((0, 0, .02 * math.sin(co.x * 45 + 3 * math.sin(co.y * 25)))))
    b = c.blob("wash", (.17, .13, .10), (.02, .07, .275), M("cloth_navy"), 3)
    warp(b, lambda co: co + Vector((0, 0, .014 * math.sin(co.y * 60 + 2 * math.sin(co.x * 30)))))
    c.tube("sleeve", [(.08, -.07, .30), (.15, -.10, .28), (.185, -.12, .21), (.19, -.125, .14)], .03, M("cloth_cream"), 10)
with group("trash", (-.72, -.62, 0)):
    c.lathe("bin", [(0, 0), (.075, 0), (.08, .01), (.10, .21), (.107, .215), (.105, .225), (.094, .22), (.075, .015)], (0, 0, 0), M("plastic_green"), 22)
    for x, y, z, s in ((.02, .0, .205, .07), (-.035, .03, .20, .06), (-.02, -.04, .205, .06)):
        warp(c.blob("ball", (s, s, s), (x, y, z), M("paper"), 2), lambda co: co + Vector((wob(co, 60, .008), wob(co, 60, .008, 2), wob(co, 60, .008, 3))))

# ------------------------------------------------------------ kamar mandi
def dado(name, size, at):
    ob = c.box(name, size, at, None, 0)
    uv_box(ob, .8, material=T("bath_wall", .4))


bath = [(BH, "paint_cream")]
with group("bath_wall_n"):
    wall((1.6, 1.6, 0), (1, 0), 1.3, BH, .1, (0, 1), (), bath, trim=0)
    dado("tile", (1.2, .012, 1.5), (2.2, 1.594, 0))
    c.box("cap", (1.2, .022, .025), (2.2, 1.589, 1.5), M("ceramic_blue"), .006)
    c.box("vent", (.26, .02, .16), (2.2, 1.592, 1.95), M("white"), .006)
    for k in range(4):
        c.box("slat", (.22, .02, .012), (2.2, 1.582, 1.975 + k * .032), M("plastic_grey"), .003, 1)
with group("bath_wall_e"):
    wall((2.8, 0, 0), (0, 1), 1.7, BH, .1, (1, 0), (), bath, trim=0)
    dado("tile", (.012, 1.5, 1.5), (2.794, .85, 0))
    c.box("cap", (.022, 1.5, .025), (2.789, .85, 1.5), M("ceramic_blue"), .006)
    # Pipa shower naik dari keran, kepalanya condong ke tengah.
    c.tube("pipe", [(2.775, .42, .55), (2.775, .42, 1.80), (2.74, .42, 1.86), (2.60, .42, 1.86)], .011, M("metal_steel"), 8)
    c.lathe("rose", [(.012, .05), (.02, .035), (.065, .01), (.065, 0), (0, 0)], (2.60, .42, 1.80), M("metal_steel"), 22)
    c.tube("tap", [(2.785, .42, .55), (2.70, .42, .55), (2.67, .42, .51)], .014, M("metal_steel"), 8)
    c.box("lever", (.02, .07, .014), (2.735, .42, .57), M("metal_steel"), .005)
    # Handuk digantung di palang.
    c.tube("bar", [(2.79, .80, 1.32), (2.735, .80, 1.32), (2.735, 1.24, 1.32), (2.79, 1.24, 1.32)], .009, M("metal_steel"), 6, smooth=False)

    def towel(u, v):
        t = v * 2 - 1
        z = 1.335 - abs(t) * (.40 if t < 0 else .30)
        fold = .010 * math.sin(u * 9 + t * 2) * min(1, abs(t) * 3)
        return (2.735 + math.tanh(t * 9) * .017 + fold, .86 + u * .32, z)
    ob = surface("towel", 14, 28, towel, M("cloth_brick"))
    ob.data.materials.append(M("cloth_cream"))
    for p in ob.data.polygons:
        p.material_index = 1 if .985 < p.center.z < 1.03 else 0
    ob.modifiers.new("t", "SOLIDIFY").thickness = .012
with group("bath_wall_s"):
    wall((1.6, .1, 0), (1, 0), 1.3, BH, .1, (0, -1), (), bath, trim=0)
    dado("tile", (1.2, .012, 1.5), (2.2, .106, 0))
    c.box("cap", (1.2, .022, .025), (2.2, .111, 1.5), M("ceramic_blue"), .006)
    # Cermin dilukis, bukan pantulan asli, biar hasilnya sama di semua kamera.
    c.box("mirror_frame", (.34, .022, .46), (2.05, .118, 1.12), M("plastic_pink"), .02, 3)
    c.box("mirror", (.29, .006, .41), (2.05, .130, 1.145), M("paint_blue"), .002, 1)
    for dx, wd, ln in ((-.05, .028, .24), (.01, .012, .20)):
        c.box("glint", (wd, .002, ln), (2.02 + dx, .1335, 1.24), M("ceramic"), 0, rot=(0, .5, 0))
    c.box("shelf", (.38, .11, .018), (2.05, .165, .99), M("ceramic"), .007)
    c.box("lip", (.38, .008, .03), (2.05, .218, .995), M("ceramic_blue"), .003, 1)
    c.box("dish", (.10, .065, .014), (2.17, .165, 1.008), M("plastic_teal"), .006)
    c.box("soap", (.07, .042, .024), (2.17, .165, 1.020), M("plastic_pink"), .011, 3)
    c.lathe("cup", [(0, 0), (.026, 0), (.029, .08), (.026, .08), (.024, .008)], (1.91, .165, 1.008), M("plastic_yellow"), 16)
    for i, m in enumerate(("plastic_red", "plastic_blue")):
        s = i * 2 - 1
        c.tube("brush", [(1.91 - s * .008, .165, 1.02), (1.91 + s * .025, .165, 1.145)], .004, M(m), 6)
        c.box("bristle", (.010, .018, .024), (1.91 + s * .020, .172, 1.12), M("white"), .003, 1)
    c.tube("paste", [(1.99, .165, 1.020), (2.09, .160, 1.020)], .013, M("white"), 8)
    c.lathe("pastecap", [(.012, 0), (.010, .022), (0, .022)], (2.09, .160, 1.02), M("plastic_red"), 10, (0, PI / 2, 0))
with group("bath_ceiling"):
    c.box("slab", (1.3, 1.7, .06), (2.25, .85, BH), M("paint_ceiling"), 0)
    c.lathe("fit", [(.06, -.02), (.065, 0), (0, 0)], (2.2, .85, BH), M("white"), 18)
    c.blob("bulb", (.09, .09, .10), (2.2, .85, BH - .055), M("glow_bath"), 3)

with group("toilet", (2.47, 1.22, 0)):
    # Kloset duduk: badan dilebur, dudukannya 0,34 m.
    parts = [c.lathe("k", [(0, 0), (.115, 0), (.12, .02), (.10, .10), (.12, .20), (.165, .29), (.17, .315), (0, .315)], (0, -.03, 0), None, 30),
             c.box("k", (.22, .24, .30), (0, .16, .0), None, .05, 4)]
    warp(parts[0], lambda co: Vector((co.x, -.03 + (co.y + .03) * 1.24, co.z)))
    fuse(parts, "bowl", .012, 6, 1700, M("ceramic"))
    c.box("tank", (.36, .15, .32), (0, .285, .30), M("ceramic"), .045, 4)
    c.box("tanklid", (.385, .17, .035), (0, .285, .615), M("ceramic"), .015, 3)
    c.lathe("button", [(.025, 0), (.025, .008), (0, .010)], (0, .285, .648), M("metal_steel"), 16)
    lid = c.lathe("seat", [(0, 0), (.17, 0), (.178, .010), (.172, .022), (.12, .027), (0, .028)], (0, 0, 0), M("white"), 34)
    warp(lid, lambda co: Vector((co.x, -.035 + co.y * 1.2, .318 + co.z * .8)))
    # Semprotan jongkok wajib ada.
    c.tube("hose", [(.225, .33, .30), (.25, .24, .12), (.255, .18, .14), (.25, .17, .42)], .008, M("metal_steel"), 6)
    c.box("spray", (.03, .035, .08), (.25, .165, .42), M("white"), .010)
with group("bucket", (2.56, .38, 0)):
    m = M("plastic_blue")
    c.lathe("pail", [(0, 0), (.125, 0), (.132, .012), (.165, .28), (.176, .285), (.176, .305), (.160, .305), (.128, .02), (0, .015)], (0, 0, 0), m, 30)
    c.lathe("rib", [(.158, .205), (.163, .212), (.160, .222)], (0, 0, 0), m, 30)
    water = c.mat("water_bucket", "#A8D3D6", .1, alpha=.75)
    c.lathe("water", [(0, .255), (.156, .255)], (0, 0, 0), water, 26)
    ring = [(math.cos(a) * .178, math.sin(a) * .178 * .35 - .15, .30 - .10 * math.sin(a)) for a in (PI * k / 12 for k in range(13))]
    c.tube("bail", ring, .004, M("metal_steel"), 6)
with group("dipper", (2.54, .40, .235), yaw=2.6):
    m = M("plastic_red")
    c.lathe("cup", [(0, 0), (.055, 0), (.060, .008), (.068, .095), (.072, .10), (.064, .10), (.056, .012), (0, .008)], (0, 0, 0), m, 22)
    c.box("grip", (.026, .17, .016), (0, -.145, .080), m, .007, 2)
with group("bath_bits", (0, 0, 0)):
    # Botol sampo dan deterjen di pojok, tisu di samping kloset.
    bottle("plastic_teal", .032, .19, (1.72, .19, 0), "white", (S, "shampoo"))
    bottle("plastic_yellow", .028, .16, (1.80, .17, 0), "plastic_red")
    c.box("bag", (.12, .045, .16), (1.93, .15, 0), M("plastic_red"), .018, 3)
    art(S, "detergent", .10, (1.93, .1745, .08), (0, 0, PI))
    c.tube("brushstick", [(2.16, 1.50, .02), (2.16, 1.51, .38)], .010, M("plastic_blue"), 8)
    c.lathe("brushpot", [(0, 0), (.05, 0), (.055, .10), (.045, .11), (0, .11)], (2.16, 1.50, 0), M("ceramic"), 18)
    c.box("bathmat", (.44, .30, .016), (1.86, .80, 0), M("cloth_teal"), .007, 2)
    for i in range(4):
        c.box("matline", (.40, .02, .019), (1.86, .70 + i * .065, 0), M("cloth_cream"), .006, 1)

# ------------------------------------------------------------ titik interaksi
E, WST, N = PI / 2, -PI / 2, PI
c.mark("sit_desk", (.32, -.70, .34), 0)
c.mark("typing", (.32, -.70, .34), 0)
c.mark("sit_bed", (-.68, .62, .34), E)
c.mark("lie_bed", (-.92, .42, .345), 0)
c.mark("stand_center", (.20, .30, .02), 0)
c.mark("stand_window", (.20, -.55, 0), 0)
c.mark("stand_door", (.90, 1.15, .02), 0)
c.mark("stand_door_out", (.90, 2.05, 0), 0)
c.mark("stand_wardrobe", (-.62, -1.05, 0), WST)
c.mark("cook_rack", (.82, -.85, 0), E)
c.mark("sit_floor", (.15, .25, .02), 0)
c.mark("bath_stand", (2.05, .62, 0), 0)
c.mark("bath_door", (1.20, .80, 0), E)
c.mark("toilet_sit", (2.47, 1.16, .34), 0)

finish("sets/kamar_jaya", 60000)

# ------------------------------------------------------------ foto uji
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else c.GLB / "sets/preview"
OUT.mkdir(parents=True, exist_ok=True)
warm = [((.1, .1, 2.2), 14, (1, .80, .55), .5)]
day = dict(fill=warm, sun=(50, 0, -18), sun_power=4, amb=.55)
bathlight = dict(fill=[((2.2, .85, 2.25), 10, (1, .93, .82), .4)], amb=.6, sun_power=1.5)
SHOTS = dict(
    rack=lambda: shoot(OUT / "kamar_rack.jpg", (-.1, -.55, 1.15), (1.35, -.95, .85), (), 26, **day),
    corner=lambda: shoot(OUT / "kamar_corner.jpg", (.75, -.35, 1.1), (.1, 1.4, .55), (), 24, **day),
    wardrobe=lambda: shoot(OUT / "kamar_wardrobe.jpg", (.9, -.2, 1.25), (-1.2, -.95, .95), (), 24, **day),
    doorclothes=lambda: shoot(OUT / "kamar_doorclothes.jpg", (.7, .0, 1.45), (.9, 1.6, 1.4), (), 30, **day),
    desk_front=lambda: (person((.32, -.70, .34), 0, "sit"), shoot(OUT / "kamar_desk_front.jpg", (.62, -2.55, 1.25), (.22, -.3, .93), ("wall_s",), 34, **day)),
    desk_ots=lambda: (person((.32, -.70, .34), 0, "sit"), shoot(OUT / "kamar_desk_ots.jpg", (-.42, .75, 1.55), (.42, -1.35, .92), ("wall_n",), 26, **day)),
    from_door=lambda: (person((-.68, .62, .34), E, "sit"), shoot(OUT / "kamar_from_door.jpg", (.95, 2.55, 1.6), (-.35, -.6, .75), ("wall_n", "door", "door_clothes"), 24, **day)),
    bed=lambda: (person((-.92, .42, .345), 0, "lie"), shoot(OUT / "kamar_bed.jpg", (.95, -.75, 1.35), (-1.0, .85, .62), (), 26, **day)),
    top=lambda: (person((.20, .30, .02), 0), shoot(OUT / "kamar_top.jpg", (2.1, -6.4, 9.4), (.42, -.05, .2), ("ceiling", "lamp", "bath_ceiling", "wall_s", "wall_e", "door_bath", "bath_wall_s"), 40, **day)),
    door_wall=lambda: (person((.20, .30, .02), 0), shoot(OUT / "kamar_door_wall.jpg", (.1, -2.7, 1.35), (.35, 1.3, 1.0), ("wall_s", "curtain"), 27, **day)),
    bath=lambda: (person((2.05, .62, 0), 0), shoot(OUT / "kamar_bath.jpg", (3.9, -.9, 1.75), (2.15, .95, .75), ("bath_wall_e", "bath_wall_s", "bath_ceiling"), 28, **bathlight)),
    bath_mirror=lambda: shoot(OUT / "kamar_bath_mirror.jpg", (2.0, 2.6, 1.45), (2.2, .2, .75), ("bath_wall_n",), 28, **bathlight),
)
want = [a for a in shots_wanted() if a in SHOTS or a == "none"] or list(SHOTS)
for k in want:
    if k == "none":
        break
    for o in [o for o in bpy.context.scene.objects if o.get("pv_keep")]:
        bpy.data.objects.remove(o)
    SHOTS[k]()
