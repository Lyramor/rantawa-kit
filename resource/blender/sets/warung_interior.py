"""Warung Bu Endang bagian dalam: 5 x 3,5 m, muka terbuka di -Y (glTF +Z).

    Blender -b --factory-startup -P warung_interior.py -- [shot ...|none]

Denah (Blender, meter): x -2,5..2,5, y -1,75 (jalan)..1,75 (belakang), tinggi 2,7.
Kiri tempat makan, kanan etalase dan dapur. Etalasenya sengaja cuma setinggi dada
supaya muka Bu Endang tetap kelihatan dari jalan.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

S = "warung"
H, W, D = 2.7, 2.5, 1.75
CH = .62  # tinggi meja saji
c.reset()

# ------------------------------------------------------------ ruangan
with group("floor"):
    uv_box(c.box("slab", (2 * W + .2, 2 * D + .1, .1), (0, .05, -.1), None, 0), .8, material=T("tegel", .65))
two = [(1.0, "paint_blue"), (1.035, "terracotta"), (H, "paint_cream")]
with group("wall_n"):
    wall((-W - .1, D, 0), (1, 0), 2 * W + .2, H, .1, (0, 1), (), two)
    # Papan menu besar di ujung meja makan.
    art(S, "menu", 1.24, (-1.72, 1.722, 1.72))
    for z in (-1, 1):
        wood_box("frame", (1.34, .035, .05), (-1.72, 1.728, 1.72 + z * .482 - .025), .012)
    for x in (-1, 1):
        wood_box("frame", (.05, .035, 1.0), (-1.72 + x * .645, 1.728, 1.22), .012)
    # Ubin dapur, dari kompor sampai cucian piring.
    uv_box(c.box("tile", (2.38, .012, .70), (1.31, 1.744, .50), None, 0), .8, material=T("bath_wall", .4))
    c.box("cap", (2.38, .022, .025), (1.31, 1.739, 1.20), M("ceramic_blue"), .006)
    c.lathe("clockrim", [(.0, 0), (.155, 0), (.165, .012), (.160, .032), (.145, .034), (.143, .022), (0, .022)], (.42, 1.748, 1.98), M("plastic_red"), 32, (PI / 2, 0, 0))
    art_disc(S, "clock", .143, (.42, 1.7245, 1.98))
    # Jarum jam: 10 lewat 10 menit, posisi yang paling enak dilihat.
    c.box("hour", (.014, .003, .075), (.42, 1.7225, 1.98), M("ink"), 0, rot=(0, -.96, 0))
    c.box("minute", (.009, .003, .108), (.42, 1.7205, 1.98), M("ink"), 0, rot=(0, 1.05, 0))
    c.lathe("pin", [(.010, 0), (0, .006)], (.42, 1.722, 1.98), M("plastic_red"), 10, (PI / 2, 0, 0))
with group("wall_w"):
    wall((-W, -D, 0), (0, 1), 2 * D, H, .1, (-1, 0), (), two)
    y90 = PI / 2
    art(S, "notice", .56, (-2.492, -.95, 1.62), (0, 0, y90), curl=.02)
    art(S, "calendar", .32, (-2.490, -.28, 1.60), (0, 0, y90), curl=.03)
    c.box("strip", (.012, .33, .02), (-2.492, -.28, 1.815), M("plastic_red"), .004)
    art(S, "wall_photo", .26, (-2.484, .25, 1.66), (0, 0, y90))
    for z in (-1, 1):
        wood_box("frame", (.028, .32, .03), (-2.486, .25, 1.66 + z * .168 - .015), .008)
    for y in (-1, 1):
        wood_box("frame", (.028, .03, .33), (-2.486, .25 + y * .145, 1.495), .008)
    wood_box("tvshelf", (.36, .50, .03), (-2.31, .98, 1.62), .010)
    for y in (.78, 1.18):
        c.tube("bracket", [(-2.49, y, 1.42), (-2.18, y, 1.615)], .010, M("metal_dark"), 6)
with group("wall_e"):
    wall((W, -D, 0), (0, 1), 2 * D, H, .1, (1, 0), (), two)
    # Rak bumbu di dinding dapur.
    for z in (1.30, 1.62):
        wood_box("shelf", (.18, 1.10, .025), (2.40, .30, z), .009)
        for y in (-.18, .78):
            c.tube("br", [(2.49, y, z - .11), (2.49, y, z - .01), (2.34, y, z - .004)], .007, M("metal_dark"), 6, smooth=False)
    rnd = random.Random(3)
    fills = ("chili", "yolk", "coffee", "rice", "fried_dark", "leaf_b", "sauce_red", "tea")
    for r, z in enumerate((1.325, 1.645)):
        for i in range(8):
            y = -.16 + i * .13
            rr, hh = rnd.uniform(.034, .046), rnd.uniform(.10, .15)
            c.lathe("jar", [(0, 0), (rr * .95, 0), (rr, .008), (rr, hh * .8), (rr * .85, hh * .86), (0, hh * .86)], (2.40, y, z), M(fills[(i * 3 + r) % 8]), 14)
            c.lathe("lid", [(rr * .92, hh * .84), (rr * .94, hh), (rr * .8, hh * 1.03), (0, hh * 1.03)], (2.40, y, z), M(("plastic_red", "plastic_blue", "plastic_yellow")[(i + r) % 3]), 14)
    # Serbet dan sutil digantung di bawah rak.
    curtain("rag", .22, .34, M("cloth_brick"), (2.455, -.05, .90), 2, .012, nv=8)
with group("ceiling"):
    c.box("slab", (2 * W + .2, 2 * D + .1, .06), (0, .05, H), M("paint_ceiling"), 0)
    for x in (-1.25, 1.25):
        wood_box("beam", (.09, 2 * D, .10), (x, 0, H - .10), .015)
with group("front_header"):
    # Balok muka dan gulungan rolling door. Node sendiri, bisa disembunyikan.
    c.box("beam", (2 * W + .2, .12, .28), (0, -1.75, H - .28), M("paint_cream"), .015)
    c.box("drum", (2 * W - .04, .16, .17), (0, -1.62, H - .20), M("metal_steel"), .06, 4)
    c.box("lip", (2 * W - .06, .03, .05), (0, -1.70, H - .33), M("metal_dark"), .008)
    for x in (-1, 1):
        c.box("rail", (.05, .07, H - .28), (x * 2.47, -1.72, 0), M("metal_steel"), .008)

# ------------------------------------------------------------ meja makan
TX, TY = -1.68, -.10
TW, TL = .55, 2.20


def oilcloth(w, l, over, z):
    """Taplak plastik: rata di atas, jatuh bergelombang di pinggir."""
    def fn(u, v):
        a, b = (u - .5) * (w + 2 * over), (v - .5) * (l + 2 * over)
        ex, ey = max(0, abs(a) - w / 2), max(0, abs(b) - l / 2)
        drop = max(ex, ey)
        wave = .010 * math.sin((a if ey > ex else b) * 26) * min(1, drop / .04)
        x = math.copysign(min(abs(a), w / 2) + (.006 + wave if ex > 0 else 0), a)
        y = math.copysign(min(abs(b), l / 2) + (.006 + wave if ey > 0 else 0), b)
        return (x, y, z - drop)
    ob = surface("cloth", 18, 64, fn, T("oilcloth", .5, "cloth_"), lambda u, v: (u * (w + 2 * over) / .5, v * (l + 2 * over) / .5))
    return ob


with group("dining_table", (TX, TY, 0)):
    wood_box("top", (TW, TL, .03), (0, 0, .526), .012, seg=3)
    for sx in (-1, 1):
        wood_box("apron", (.025, TL - .2, .07), (sx * (TW / 2 - .05), 0, .456), .006)
        for sy in (-1, 1):
            wood_box("leg", (.06, .06, .53), (sx * (TW / 2 - .06), sy * (TL / 2 - .10), 0), .014)
    for sy in (-1, 1):
        wood_box("bar", (TW - .14, .035, .05), (0, sy * (TL / 2 - .10), .14), .008)
    oilcloth(TW + .02, TL + .02, .085, .560)
for name, x in (("bench_l", -2.23), ("bench_r", -1.13)):
    with group(name, (x, TY, 0)):
        wood_box("seat", (.27, 2.0, .04), (0, 0, .30), .015, seg=3)
        for sy in (-1, 1):
            for sx in (-1, 1):
                wood_box("leg", (.045, .05, .30), (sx * .095, sy * .82, 0), .010)
            wood_box("bar", (.15, .03, .04), (0, sy * .82, .10), .006)
        wood_box("rail", (.03, 1.64, .04), (0, 0, .11), .006)


def rice_plate(at, yaw=0):
    """Nasi rames: nasi, telur balado, orek, sayur, kerupuk."""
    parts = [c.lathe("plate", [(0, 0), (.055, 0), (.06, .006), (.115, .020), (.118, .025), (.108, .023), (.058, .010), (0, .010)], (0, 0, 0), M("ceramic"), 30),
             c.lathe("ring", [(.098, .0196), (.106, .0232), (.108, .0242)], (0, 0, 0), M("ceramic_blue"), 30)]
    parts.append(warp(c.blob("rice", (.105, .10, .075), (-.02, .012, .030), M("rice"), 3), lambda co: co + Vector((wob(co, 70, .005), wob(co, 70, .005, 1), wob(co, 70, .006, 2)))))
    parts.append(c.blob("egg", (.045, .045, .058), (.052, .022, .040), M("sauce_red"), 2))
    for i in range(7):
        a = i * 1.1
        parts.append(c.box("orek", (.028, .010, .010), (.045 + .022 * math.cos(a), -.042 + .016 * math.sin(a), .014 + i * .003), M(("fried", "fried_dark")[i % 2]), .003, 1, rot=(0, 0, a)))
    for i in range(6):
        parts.append(c.blob("veg", (.030, .022, .014), (-.045 + .018 * math.cos(i * 1.3), -.055 + .014 * math.sin(i * 1.3), .018 + i * .003), M(("leaf_b", "leaf_a", "leaf_c")[i % 3]), 1, rot=(.3 * i, .2, i)))
    for o in parts:
        c.place(o, at, (0, 0, yaw))


def cracker(at, r=.05, rot=(0, 0, 0)):
    """Kerupuk putih keriting."""
    def fn(u, v):
        a, q = u * 2 * PI, v
        rr = r * q * (1 + .06 * math.sin(a * 5))
        return (rr * math.cos(a), rr * math.sin(a), .05 * r + r * .12 * q * math.sin(a * 3 + q * 2))
    ob = surface("cracker", 18, 2, fn, M("egg"), close_u=True)
    return c.place(weld(ob, .0004), at, rot)


def glass_drink(at, liquid="tea", ice=True, straw=True):
    c.lathe("glass", [(0, 0), (.028, 0), (.036, .11), (.034, .11), (.0265, .006), (0, .006)], at, M("glass_clear"), 18)
    c.lathe("tea", [(0, .001), (.0287, .001), (.0350, .088), (0, .088)], at, M(liquid), 18)
    if ice:
        for i in range(3):
            c.box("ice", (.018, .018, .018), (at[0] + .012 * math.cos(i * 2.1), at[1] + .012 * math.sin(i * 2.1), at[2] + .080), M("glass_frost"), .005, 1, rot=(.4, .3, i))
    if straw:
        c.tube("straw", [(at[0] - .012, at[1], at[2] + .012), (at[0] + .020, at[1] + .012, at[2] + .155)], .004, M("plastic_red"), 6)


with group("plate_rames", (TX + .13, TY - .42, .561), yaw=PI / 2):
    rice_plate((0, 0, 0))
    c.tube("spoon", [(.145, -.07, .006), (.145, .05, .010)], .005, M("metal_steel"), 6)
    c.blob("spoonhead", (.028, .045, .010), (.145, .068, .010), M("metal_steel"), 2)
with group("iced_tea", (TX + .10, TY - .16, .561)):
    glass_drink((0, 0, 0))
with group("table_set", (TX, TY + .42, .561)):
    # Kecap, sambal, tisu, tempat sendok, kaleng kerupuk.
    bottle("sauce_brown", .027, .19, (-.10, .02, 0), "plastic_red", (S, "kecap"))
    bottle("sauce_red", .025, .17, (-.035, .055, 0), "plastic_green", (S, "sambal"))
    c.box("tissue", (.12, .12, .085), (.09, .0, 0), M("plastic_pink"), .014, 3)
    warp(c.blob("sheet", (.07, .03, .08), (.09, 0, .098), M("paper"), 2), lambda co: co + Vector((wob(co, 40, .012), wob(co, 40, .010, 1), 0)))
    c.lathe("cutlery", [(0, 0), (.04, 0), (.044, .10), (.040, .10), (.037, .008)], (-.06, .20, 0), M("plastic_blue"), 18)
    for i in range(7):
        a = i * .9
        x, y = -.06 + .022 * math.cos(a), .20 + .022 * math.sin(a)
        c.tube("handle", [(x, y, .02), (x + .012 * math.cos(a), y + .012 * math.sin(a), .165)], .0045, M("metal_steel"), 5)
        c.blob("tip", (.024, .010, .034), (x + .013 * math.cos(a), y + .013 * math.sin(a), .178), M("metal_steel"), 1, rot=(0, 0, a))
    c.lathe("picks", [(0, 0), (.02, 0), (.02, .05), (0, .05)], (.06, .20, 0), M("plastic_yellow"), 14)
    c.lathe("salt", [(0, 0), (.02, 0), (.018, .05), (.012, .06), (0, .062)], (.12, .17, 0), M("ceramic"), 14)
with group("tea_far", (TX - .13, TY + .10, .561)):
    glass_drink((0, 0, 0), "coffee", False, False)
    c.lathe("saucer", [(0, -.001), (.04, 0), (.055, .008), (.04, .004)], (0, 0, 0), M("ceramic_green"), 20)


def cracker_tin(at, color="plastic_red", yaw=0):
    """Blek kerupuk: kaleng kotak dengan jendela kaca di depannya."""
    before = set(bpy.context.scene.objects)
    s, h = .26, .32
    c.box("tin", (s, s, h), (0, 0, 0), M(color), .018, 3)
    c.box("window", (s * .74, .006, h * .50), (0, -s / 2 - .001, h * .36), M("fried_dark"), .010, 2)
    for i in range(7):
        cracker((-.065 + (i % 4) * .043, -s / 2 - .011, h * .46 + (i // 4) * .062), .027, (PI / 2, 0, i))
    art(S, "cracker", s * .72, (0, -s / 2 - .0015, h * .19), height=.075)
    c.lathe("lid", [(0, h - .002), (.10, h - .002), (.104, h + .018), (.09, h + .028), (0, h + .032)], (0, 0, 0), M("metal_steel"), 26)
    c.lathe("knob", [(.012, h + .03), (.02, h + .05), (0, h + .056)], (0, 0, 0), M("plastic_dark"), 12)
    for o in [o for o in bpy.context.scene.objects if o not in before]:
        c.place(o, at, (0, 0, yaw))


# ------------------------------------------------------------ meja saji
with group("counter_front", (1.08, -1.02, 0)):
    wood_box("top", (2.80, .50, .035), (0, 0, CH - .035), .014, seg=3, tile="plank", scale=1.2)
    c.box("front", (2.70, .03, CH - .06), (0, -.205, .025), M("paint_teal"), .008)
    for x in (-1, 1):
        c.box("side", (.03, .40, CH - .06), (x * 1.335, 0, .025), M("paint_teal"), .008)
    art(S, "banner", 2.36, (0, -.2215, .325))
    c.box("kick", (2.66, .02, .05), (0, -.205, 0), M("wood_dark"), .004)
    wood_box("shelf", (2.62, .34, .025), (0, .02, .24), .006)
    # Isi kolong, kelihatan dari sisi dapur.
    for i, m in enumerate(("cardboard", "plastic_blue", "plastic_red", "cardboard")):
        c.box("stock", (.34, .26, .20 - .03 * (i % 2)), (-.95 + i * .6, .04, .265), M(m), .018, 2)
with group("counter_side", (-.10, -.12, 0)):
    wood_box("top", (.44, 1.30, .035), (0, 0, CH - .035), .014, seg=3, tile="plank", scale=1.2)
    c.box("front", (.03, 1.24, CH - .06), (-.185, 0, .025), M("paint_teal"), .008)
    c.box("end", (.36, .03, CH - .06), (0, .605, .025), M("paint_teal"), .008)
    for k in range(4):
        c.box("panel", (.012, .24, .36), (-.203, -.45 + k * .30, .12), M("paint_mint"), .008, 1)
    wood_box("shelf", (.32, 1.20, .025), (.02, 0, .28), .006)
    c.box("kick", (.02, 1.22, .05), (-.185, 0, 0), M("wood_dark"), .004)


# ------------------------------------------------------------ etalase
def tray(x, y, z, w, d, rim="metal_steel"):
    c.box("tray", (w, d, .012), (x, y, z), M(rim), .005, 1)
    for s in (-1, 1):
        c.box("rim", (w, .008, .035), (x, y + s * (d / 2 - .004), z), M(rim), .003, 1)
        c.box("rim", (.008, d, .035), (x + s * (w / 2 - .004), y, z), M(rim), .003, 1)


def pile(x, y, z, w, d, n, make, seed):
    """Lauk ditata berbaris agak miring-miring, bukan disebar acak: baki warung
    selalu kelihatan penuh, dan tidak ada yang nyelonong keluar baki."""
    rnd = random.Random(seed)
    cols = max(2, round(math.sqrt(n * 1.5)))
    rows = math.ceil(n / cols)
    c.box("leafliner", (w - .03, d - .03, .004), (x, y, z + .012), M("leaf_b"), 0)
    for i in range(n):
        u = ((i % cols) + .5) / cols - .5
        v = ((i // cols) + .5) / rows - .5
        make(i, (x + u * (w - .06) + rnd.uniform(-.008, .008), y + v * (d - .05) + rnd.uniform(-.008, .008), z + .026 + .006 * (i % 2)), rnd.uniform(-.35, .35) + (PI / 2 if make is fish else .5))


def tempe(i, at, a):
    c.box("tempe", (.062, .042, .013), at, M(("fried", "fried_dark")[i % 3 == 0]), .005, 1, rot=(.25 * math.sin(a), .2 * math.cos(a), a))


def bakwan(i, at, a):
    b = c.blob("bakwan", (.066, .058, .028), at, M("fried"), 2)
    warp(b, lambda co: co + Vector((wob(co, 55, .012, i), wob(co, 55, .012, i + 1), wob(co, 60, .009, i + 2))))
    c.blob("carrot", (.012, .012, .010), (at[0] + .012, at[1], at[2] + .012), M("plastic_yellow"), 1)
    c.blob("chive", (.012, .010, .010), (at[0] - .014, at[1] + .008, at[2] + .012), M("leaf_a"), 1)


def tofu(i, at, a):
    c.box("tofu", (.046, .046, .034), (at[0], at[1], at[2] - .004), M("fried"), .009, 2, rot=(.12, .1, a))


def banana(i, at, a):
    pts = [(-.045, .010, 0), (-.02, -.005, .004), (.02, -.005, .004), (.045, .010, 0)]
    c.place(c.tube("banana", pts, .017, M("fried"), 8, res=2), at, (0, 0, a))


def egg(i, at, a):
    c.blob("egg", (.046, .046, .056), (at[0], at[1], at[2] + .008), M("sauce_red"), 2, rot=(1.2, 0, a))


def chicken(i, at, a):
    body = c.blob("chicken", (.085, .055, .042), at, M("fried_dark"), 2, rot=(0, .1, a))
    warp(body, lambda co: co + Vector((0, 0, wob(co, 50, .010, i))))
    dx, dy = math.cos(a), math.sin(a)
    c.tube("bone", [(at[0] + dx * .03, at[1] + dy * .03, at[2]), (at[0] + dx * .068, at[1] + dy * .068, at[2] + .006)], .0075, M("egg"), 6)


def greens(i, at, a):
    c.blob("green", (.058, .036, .016), at, M(("leaf_b", "leaf_a", "leaf_b", "chili", "leaf_c")[i % 5]) if i % 5 != 3 else M("chili"), 1, rot=(.5 * math.sin(a), .4, a))


def fish(i, at, a):
    b = c.blob("fish", (.11, .042, .026), at, M("fried_dark"), 2, rot=(0, 0, a))
    dx, dy = math.cos(a), math.sin(a)
    c.box("tail", (.028, .036, .006), (at[0] - dx * .058, at[1] - dy * .058, at[2]), M("fried_dark"), .002, 1, rot=(0, 0, a))


with group("food_case", (1.52, -1.03, CH)):
    w, d, h = 1.62, .36, .42
    c.box("base", (w, d, .025), (0, 0, 0), M("wood_light"), .006)
    c.box("top", (w + .02, d + .02, .022), (0, 0, h - .022), M("wood_light"), .008)
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            c.box("post", (.026, .026, h - .04), (sx * (w / 2 - .013), sy * (d / 2 - .013), .02), M("wood_light"), .005)
    c.box("glass", (w - .05, .005, h - .05), (0, -d / 2 + .008, .025), M("glass_clear"), 0)
    for sx in (-1, 1):
        c.box("glass", (.005, d - .05, h - .05), (sx * (w / 2 - .008), 0, .025), M("glass_clear"), 0)
    c.box("glass_shelf", (w - .06, d - .09, .007), (0, .015, .215), M("glass_blue"), 0)
    menu_low = ((tempe, 24, 4, "metal_steel"), (egg, 15, 1, "metal_steel"), (chicken, 9, 2, "metal_steel"), (greens, 34, 3, "metal_steel"))
    menu_up = ((bakwan, 13, None, "ceramic"), (fish, 6, None, "ceramic"), (tofu, 20, None, "ceramic"), (banana, 12, None, "ceramic"))
    for j, (row, z) in enumerate(((menu_low, .025), (menu_up, .222))):
        for i, (fn, n, tag, rim) in enumerate(row):
            x = -.585 + i * .39
            tray(x, .02, z, .35, .25, rim)
            if fn in (egg, greens):
                c.box("sauce", (.33, .23, .012), (x, .02, z + .008), M("sauce_red" if fn is egg else "leaf_a"), .004, 1)
            pile(x, .02, z, .35, .25, n, fn, j * 10 + i)
            if tag is not None:
                art(S, f"tag_{tag}", .095, (x, -d / 2 + .001, .052))
                # Punggung karton, supaya tulisannya tidak kebaca terbalik dari dapur.
                c.box("tagback", (.095, .002, .051), (x, -d / 2 + .003, .0265), M("cardboard"), 0)
    c.box("neon", (w - .2, .02, .018), (0, -.12, h - .042), M("glow_case"), .006, 1)

with group("snack_tray", (.47, -1.05, CH)):
    # Tampah gorengan, alasnya kertas nasi.
    c.lathe("tampah", [(0, 0), (.17, 0), (.185, .012), (.195, .038), (.20, .040), (.198, .046), (.188, .044), (.176, .014), (0, .008)], (0, 0, 0), M("wood_light"), 34)
    c.lathe("paper", [(0, .0095), (.165, .0095)], (0, 0, 0), M("paper"), 24)
    rnd = random.Random(5)
    for i in range(20):
        a, r = i * 2.4, .135 * math.sqrt((i % 14) / 14)
        at = (r * math.cos(a), r * math.sin(a), .024 + (.026 if i >= 14 else 0))
        (bakwan if math.cos(a) > .2 else banana if math.sin(a) > 0 else tofu)(i, at, a)
    for i in range(5):
        c.tube("chili", [(-.03 + i * .014, -.02, .072), (-.02 + i * .016, .012, .082), (-.022 + i * .018, .04, .074)], .006, M("leaf_a" if i % 2 else "leaf_b"), 6, res=2)
    art(S, "tag_0", .11, (.02, -.215, .04), (-.25, 0, 0))
    c.box("tagback", (.11, .002, .059), (.02, -.2125, .0112), M("cardboard"), 0, rot=(-.25, 0, 0))
with group("cracker_tin_a", (-.13, -1.02, CH), yaw=.12):
    cracker_tin((0, 0, 0))
with group("cracker_tin_b", (-.12, -.68, CH), yaw=-PI / 2):
    cracker_tin((0, 0, 0), "plastic_blue")
with group("candy_jars", (.09, -.88, CH)):
    for j, x in enumerate((0, .115)):
        c.lathe("jar", [(0, 0), (.045, 0), (.05, .01), (.05, .11), (.040, .128), (0, .128)], (x, 0, 0), M("glass_clear"), 18)
        for i in range(16):
            a = i * 2.4
            c.blob("candy", (.024, .020, .018), (x + .028 * math.cos(a) * ((i % 4) / 3), .028 * math.sin(a) * ((i % 4) / 3), .014 + (i // 4) * .020), M(("plastic_red", "plastic_yellow", "plastic_green", "plastic_pink", "plastic_blue")[(i + j) % 5]), 1)
        c.lathe("lid", [(.044, .126), (.046, .148), (0, .152)], (x, 0, 0), M(("plastic_red", "plastic_yellow")[j]), 18)

# ------------------------------------------------------------ nasi dan piring
with group("rice_station", (-.08, -.12, CH)):
    c.lathe("bakul", [(0, 0), (.13, 0), (.14, .012), (.165, .15), (.172, .155), (.170, .170), (.155, .168), (.135, .02), (0, .02)], (0, -.18, 0), M("wood_light"), 32)
    for z in (.05, .10):
        c.lathe("weave", [(.1475 + (z - .05) * .18, z), (.1545 + (z - .05) * .18, z + .006), (.150 + (z - .05) * .18, z + .013)], (0, -.18, 0), M("wood"), 32)
    warp(c.blob("rice", (.30, .30, .16), (0, -.18, .145), M("rice"), 3), lambda co: co + Vector((0, 0, wob(co, 45, .012) + wob(co, 120, .004, 2))))
    c.tube("scoop", [(.03, -.16, .20), (.09, -.10, .27)], .009, M("plastic_red"), 8)
    c.blob("scoophead", (.065, .05, .018), (.02, -.17, .205), M("plastic_red"), 2, rot=(0, -.5, .7))
    for i in range(9):
        c.lathe("plate", [(0, 0), (.055, 0), (.108, .014), (.110, .018), (.055, .006)], (.02 + .003 * math.sin(i * 2), .20 + .003 * math.cos(i * 3), i * .008), M(("ceramic", "ceramic", "ceramic_blue")[i % 3]), 22)
    for i in range(3):
        c.lathe("glass", [(0, 0), (.028, 0), (.035, .10), (.033, .10), (.027, .006)], (-.12, .36, i * .035), M("glass_blue"), 12)
        c.lathe("glass", [(0, 0), (.028, 0), (.035, .10), (.033, .10), (.027, .006)], (-.03, .39, i * .035), M("glass_blue"), 12)

# ------------------------------------------------------------ dapur
with group("stove_bench", (.75, 1.46, 0)):
    c.box("top", (1.20, .54, .05), (0, 0, .45), M("ceramic"), .012)
    for x in (-1, 1):
        c.box("leg", (.08, .50, .45), (x * .55, 0, 0), M("paint_cream"), .010)
    wood_box("shelf", (1.02, .44, .025), (0, .02, .16), .006)
    # Kompor dua tungku.
    c.box("stove", (.74, .40, .085), (.06, 0, .50), M("metal_steel"), .018, 3)
    c.box("face", (.70, .012, .055), (.06, -.199, .512), M("plastic_dark"), .006, 1)
    for x in (-.12, .24):
        c.lathe("burner", [(.075, .585), (.08, .592), (.05, .60), (.048, .588)], (x, 0, 0), M("metal_dark"), 22)
        c.lathe("flame", [(.052, .600), (.062, .612), (.050, .628), (.046, .612)], (x, 0, 0), M("glow_flame"), 18)
        for k in range(4):
            a = k * PI / 2 + PI / 4
            c.box("grate", (.09, .012, .012), (x + .095 * math.cos(a), .095 * math.sin(a), .630), M("metal_dark"), .004, 1, rot=(0, 0, a))
            c.box("grate", (.012, .012, .05), (x + .13 * math.cos(a), .13 * math.sin(a), .585), M("metal_dark"), .003, 1, rot=(0, 0, a))
        c.lathe("dial", [(.026, 0), (.024, .018), (0, .020)], (x, -.205, .54), M("plastic_red"), 14, (PI / 2, 0, 0))
    # Tabung gas hijau di kolong, tanpa merek.
    c.lathe("gas", [(0, .02), (.10, .02), (.125, .05), (.135, .14), (.120, .22), (.07, .265), (.035, .275), (0, .275)], (-.30, -.10, 0), M("plastic_green"), 26)
    ob = [(math.cos(a) * .065 - .30, math.sin(a) * .065 - .10, .315) for a in (2 * PI * k / 14 for k in range(15))]
    c.tube("gascollar", ob, .010, M("plastic_green"), 6, smooth=False)
    cable([(-.30, -.10, .29), (-.44, -.16, .30), (-.46, .10, .46), (-.34, .16, .54)], .010, "plastic_yellow")
with group("wok", (.63, 1.46, .632)):
    c.lathe("wok", [(0, 0), (.06, .003), (.13, .032), (.182, .085), (.188, .087), (.186, .094), (.176, .090), (.125, .040), (.055, .010), (0, .008)], (0, 0, 0), M("metal_dark"), 34)
    for s in (-1, 1):
        c.tube("ear", [(s * .178, -.04, .082), (s * .225, -.03, .098), (s * .225, .03, .098), (s * .178, .04, .082)], .010, M("metal_dark"), 8)
    c.lathe("oil", [(0, .045), (.128, .045)], (0, 0, 0), M("yolk"), 26)
    for i in range(12):
        a = i * 2.4
        r = .10 * math.sqrt((i + .5) / 12)
        greens(i, (r * math.cos(a), r * math.sin(a), .055 + .004 * (i % 3)), a)
    for i in range(6):
        c.blob("shallot", (.026, .022, .016), (.06 * math.cos(i * 1.9), .06 * math.sin(i * 1.9), .066), M(("cloth_plum", "yolk")[i % 2]), 1)
with group("spatula", (.70, 1.36, .70)):
    c.tube("stick", [(.02, .06, 0), (.11, -.14, .17)], .008, M("wood"), 8)
    c.blob("blade", (.07, .05, .012), (.008, .085, -.012), M("metal_steel"), 2, rot=(.5, 0, -.4))
with group("pot", (.99, 1.46, .642)):
    c.lathe("pot", [(0, 0), (.115, 0), (.125, .012), (.125, .17), (.132, .175), (.128, .182), (0, .182)], (0, 0, 0), M("metal_steel"), 32)
    c.lathe("lid", [(.13, .182), (.12, .20), (.05, .225), (0, .228)], (0, 0, 0), M("metal_steel"), 32)
    c.lathe("knob", [(.010, .225), (.022, .245), (0, .252)], (0, 0, 0), M("plastic_dark"), 14)
    for s in (-1, 1):
        c.tube("ear", [(s * .122, -.035, .135), (s * .160, -.025, .14), (s * .160, .025, .14), (s * .122, .035, .135)], .009, M("plastic_dark"), 8)
with group("sink_bench", (1.92, 1.46, 0)):
    c.box("top_l", (.30, .54, .05), (-.40, 0, .45), M("ceramic"), .010)
    c.box("top_r", (.30, .54, .05), (.40, 0, .45), M("ceramic"), .010)
    for y in (-1, 1):
        c.box("lip", (.54, .09, .05), (0, y * .225, .45), M("ceramic"), .010)
    for x in (-1, 0, 1):
        c.box("leg", (.07, .50, .45), (x * .50, 0, 0), M("paint_cream"), .010)
    c.box("basin", (.50, .36, .02), (0, 0, .30), M("metal_steel"), .006)
    for s in (-1, 1):
        c.box("basinw", (.50, .012, .18), (0, s * .178, .31), M("metal_steel"), 0)
        c.box("basinw", (.012, .36, .18), (s * .246, 0, .31), M("metal_steel"), 0)
    c.tube("tap", [(0, .24, .50), (0, .24, .72), (0, .18, .78), (0, .08, .76), (0, .07, .70)], .013, M("metal_steel"), 8)
    c.box("tapkey", (.06, .016, .016), (0, .24, .70), M("plastic_blue"), .005)
    # Rak pengering piring.
    for s in (-1, 1):
        c.tube("rack", [(.28, s * .13, .515), (.52, s * .13, .515)], .006, M("plastic_blue"), 6)
        c.tube("rack", [(.28, s * .13, .60), (.52, s * .13, .60)], .006, M("plastic_blue"), 6)
        for k in range(3):
            c.tube("rack", [(.29 + k * .11, s * .13, .50), (.29 + k * .11, s * .13, .60)], .006, M("plastic_blue"), 6)
    for k in range(5):
        c.lathe("drying", [(0, 0), (.055, .002), (.10, .012), (.098, .016), (0, .006)], (.305 + k * .042, 0, .605), M(("ceramic", "ceramic_green", "ceramic_blue")[k % 3]), 20, (0, PI / 2 - .15, 0))
    c.box("sponge", (.08, .05, .028), (-.36, -.12, .50), M("plastic_yellow"), .008, 2)
    bottle("plastic_green", .028, .17, (-.44, .10, .50), "white")
    c.lathe("basin2", [(0, 0), (.10, 0), (.14, .09), (.147, .095), (.134, .09), (.095, .01), (0, .01)], (-.18, -.05, .05), M("plastic_red"), 24)
with group("rice_sack", (2.22, .62, 0), yaw=-.35):
    b = cushion("sack", (.38, .24, .56), M("cloth_cream"), (0, 0, 0), .075, .015, None, None, 4, 8)
    warp(b, lambda co: Vector((co.x * (1 + .06 * math.sin(co.z * 6)), co.y * (1 + .16 * math.sin(co.z / .56 * PI)), co.z + .012 * math.sin(co.x * 30) * (co.z > .4))))
    pts = on_surface(b, [(-.13, .10), (.13, .46)], .002)
    y = min(p[1] for p in pts) - .012
    art(S, "rice_sack", .29, (0, y, .27), (.0, 0, 0))
    c.tube("stitch", [(-.17, 0, .555), (-.06, 0, .572), (.06, 0, .568), (.17, 0, .556)], .010, M("cloth_brick"), 6)
with group("egg_crate", (2.24, .20, 0)):
    for k in range(4):
        c.box("crate", (.30, .30, .030), (0, 0, k * .062), M(("cloth_grey", "cardboard")[k % 2]), .008)
        if k == 3:
            for i in range(25):
                c.blob("egg", (.044, .044, .054), (-.11 + (i % 5) * .055, -.11 + (i // 5) * .055, k * .062 + .042), M("fried" if i % 4 else "egg"), 1)
        else:
            for i in range(5):
                for s in (-1, 1):
                    c.blob("eggside", (.042, .042, .05), (-.11 + i * .055, s * .115, k * .062 + .042), M("fried"), 1)
with group("water_drum", (2.24, -.32, 0)):
    c.lathe("drum", [(0, 0), (.16, 0), (.17, .012), (.185, .20), (.18, .40), (.19, .41), (.19, .43), (0, .43)], (0, 0, 0), M("plastic_blue"), 30)
    c.lathe("lid", [(.196, .425), (.196, .445), (.05, .46), (0, .46)], (0, 0, 0), M("plastic_teal"), 30)

# ------------------------------------------------------------ kulkas minuman
with group("drink_fridge", (-.62, 1.42, 0)):
    w, d, h = .64, .60, 1.66
    for x in (-1, 1):
        c.box("side", (.05, d, h), (x * (w / 2 - .025), 0, .03), M("plastic_teal"), .018, 3)
        for y in (-1, 1):
            c.box("foot", (.05, .05, .04), (x * .26, y * .24, 0), M("plastic_dark"), .008, 1)
    c.box("back", (w - .04, .04, h - .02), (0, d / 2 - .025, .04), M("white"), .006)
    c.box("bottom", (w, d, .22), (0, 0, .03), M("plastic_teal"), .018, 3)
    c.box("top", (w, d, .26), (0, 0, h - .23), M("plastic_teal"), .022, 3)
    art(S, "fridge", .56, (0, -d / 2 - .0015, h - .10))
    for k in range(5):
        c.box("grill", (.44, .010, .012), (0, -d / 2 - .001, .09 + k * .028), M("plastic_dark"), .004, 1)
    c.box("light", (.03, .03, 1.05), (-.24, -.18, .30), M("glow_fridge"), .008, 1)
    kinds = (("tea", "plastic_yellow"), ("plastic_yellow", "plastic_green"), ("glass_blue", "plastic_blue"), ("chili", "white"), ("leaf_c", "plastic_red"))
    for s, z in enumerate((.25, .59, .93)):
        c.box("shelf", (w - .10, d - .10, .012), (0, .01, z + .002), M("white"), .004, 1)
        for i in range(5):
            m, cap = kinds[(i + s * 2) % 5]
            k = (i + s * 2) % 5
            x = -.196 + i * .098
            hh = (.25, .22, .27)[(i + s) % 3]
            c.lathe("b", [(0, 0), (.034, 0), (.038, .01), (.038, hh * .6), (.015, hh * .84), (.015, hh * .9)], (x, -.12, z + .014), M(m), 12)
            c.lathe("bc", [(.018, hh * .88), (.018, hh * .98), (0, hh)], (x, -.12, z + .014), M(cap), 8)
            label(S, f"drink_{k}", .0386, z + .014 + hh * .20, hh * .32, (x, -.12, 0), 2.6, 7)
            # Baris belakang cukup siluetnya, tidak pernah dilihat dekat.
            c.lathe("b", [(0, 0), (.036, 0), (.036, hh * .6), (.015, hh * .84), (0, hh * .95)], (x, .03, z + .014), M(m), 8)
with group("fridge_door", (.31, -.305, .26), parent=node("drink_fridge")):
    # Engsel di kanan (+X), daunnya ke -X.
    for z in (0, 1.13):
        c.box("rail", (.62, .035, .05), (-.31, 0, z), M("white"), .010)
    for x in (-.025, -.595):
        c.box("stile", (.05, .035, 1.18), (x, 0, 0), M("white"), .010)
    c.box("glass", (.53, .006, 1.09), (-.31, 0, .045), M("glass_blue"), 0)
    c.tube("handle", [(-.585, -.018, .44), (-.585, -.055, .46), (-.585, -.055, .74), (-.585, -.018, .76)], .011, M("metal_steel"), 8)

# ------------------------------------------------------------ yang digantung
with group("hanging_post", (-.27, -1.20, 0)):
    wood_box("post", (.06, .06, H - CH), (0, 0, CH), .012)
    wood_box("rod", (2.76, .04, .04), (1.36, 0, 2.23), .010)
    wood_box("post2", (.06, .06, H - CH), (2.70, 0, CH), .012)
with group("debt_book", (-.27, -1.245, 1.33), yaw=-.06):
    # Origin di pakunya, jadi bukunya bisa diayun runtime.
    c.tube("nail", [(0, .03, 0), (0, -.012, .004)], .006, M("metal_steel"), 6)
    cable([(0, -.008, .0), (-.055, -.006, -.075), (0, -.006, -.082), (.055, -.006, -.075), (0, -.008, 0)], .003, "cloth_brick")
    c.box("cover", (.19, .028, .265), (0, .004, -.345), M("cloth_navy"), .006)
    c.box("pages", (.180, .020, .255), (.007, .004, -.340), M("paper"), .002, 1)
    art(S, "debt_book", .182, (0, -.0108, -.2125))
    cable([(.055, -.006, -.080), (.115, -.012, -.17), (.125, -.012, -.27)], .0025, "cloth_brick")
    c.tube("pen", [(.125, -.012, -.265), (.128, -.012, -.375)], .006, M("plastic_blue"), 6)
with group("sachet_strings", (0, -1.20, 2.23)):
    for s in range(5):
        x = 1.70 + s * .135
        n = 5 + (s % 2)
        for k in range(n):
            z = -.075 - k * .122
            tilt = .05 * math.sin(k * 2 + s)
            for f, yy in ((0, -.003), (PI, .003)):
                q = art(S, f"sachet_{(s * 2 + k // 3) % 6}", .088, (0, 0, 0), curl=0, height=.118)
                warp(q, lambda co: Vector((co.x, co.y - .010 * math.cos(co.x / .088 * PI) * math.cos(co.z / .118 * PI), co.z)))
                c.place(q, (x, yy - .024, z), (0, tilt * (1 if f == 0 else -1), f))
with group("bananas", (.98, -1.20, 2.21)):
    cable([(0, 0, .02), (0, 0, -.10)], .006, "wood_light")
    c.tube("stem", [(0, 0, -.06), (.01, 0, -.16)], .018, M("leaf_b"), 8)
    for r in range(3):
        for i in range(7):
            a = i * 2 * PI / 7 + r * .45
            ca, sa = math.cos(a), math.sin(a)
            z = -.085 - r * .055
            c.tube("finger", [(ca * .012, sa * .012, z - .01), (ca * .055, sa * .055, z - .05), (ca * .098, sa * .098, z - .035), (ca * .118, sa * .118, z + .025)], .0165, M("plastic_yellow"), 8, res=2)
            c.blob("tip", (.014, .014, .014), (ca * .119, sa * .119, z + .031), M("wood_dark"), 1)
with group("cracker_bags", (.10, -1.20, 2.21)):
    # Kerupuk plastikan digantung berjajar.
    for i, (m, x) in enumerate((("egg", 0), ("plastic_pink", .20), ("fried", .40))):
        cable([(x, 0, .02), (x, 0, -.06)], .004, "cloth_brick")
        for k in range(5):
            cracker((x + .035 * math.sin(k * 2.2), .012 * math.cos(k * 3), -.12 - k * .032), .046, (1.2 + k * .3, .4 * k, k))
        b = pillow("bag", (.15, .24, .08), M("glass_frost"), (x, 0, -.18), (PI / 2, 0, 0), i, 10)
        c.tube("tie", [(x - .02, 0, -.062), (x + .02, 0, -.062)], .008, M(m), 6)

with group("ceiling_fan", (-1.62, -.10, 2.7)):
    c.lathe("cap", [(.05, -.03), (.055, 0), (0, 0)], (0, 0, 0), M("ceramic"), 18)
    c.tube("rod", [(0, 0, -.02), (0, 0, -.26)], .012, M("ceramic"), 8)
    c.lathe("motor", [(0, -.36), (.06, -.355), (.095, -.33), (.10, -.29), (.07, -.255), (0, -.25)], (0, 0, 0), M("ceramic"), 26)
with group("ceiling_fan_blades", (0, 0, -.31), parent=node("ceiling_fan")):
    for k in range(3):
        a = k * 2 * PI / 3
        for size, r, z, m in (((.44, .125, .010), .36, 0, "wood_light"), ((.12, .05, .012), .115, -.004, "metal_brass")):
            b = c.box("blade", size, (r, 0, z), M(m), .004, 1, rot=(.18, 0, 0))
            c.place(b, (0, 0, 0), (0, 0, a))
for i, (x, y) in enumerate(((1.35, -.35), (-1.0, -1.05))):
    with group(f"lamp_{'ab'[i]}", (x, y, H - .10)):
        cable([(0, 0, .10), (.004, 0, -.15), (0, 0, -.34)], .005)
        c.lathe("shade", [(.025, -.32), (.04, -.345), (.12, -.40), (.17, -.425), (.166, -.432), (.11, -.408), (.035, -.36)], (0, 0, 0), M("plastic_teal"), 30)
        c.blob("bulb", (.08, .08, .10), (0, 0, -.41), M("glow_lamp"), 3)
with group("tv", (-2.29, .98, 1.65), yaw=1.05, parent=node("wall_w")):
    c.box("body", (.40, .28, .31), (0, .02, 0), M("plastic_dark"), .035, 4)
    c.box("bezel", (.30, .02, .23), (-.035, -.122, .045), M("ink"), .015, 3)
    art(S, "tv", .27, (-.035, -.1335, .16), screen=True, height=.19)
    for k in range(2):
        c.lathe("knob", [(.017, 0), (.015, .014), (0, .016)], (.155, -.118, .22 - k * .055), M("metal_steel"), 12, (PI / 2, 0, 0))
    for k in range(4):
        c.box("speaker", (.045, .004, .006), (.155, -.121, .06 + k * .018), M("metal_dark"), 0)
    for s in (-1, 1):
        c.tube("antenna", [(0, .05, .30), (s * .14, .05, .50)], .004, M("metal_steel"), 5)
with group("cat", (-.72, .72, 0), yaw=.5):
    # Kucing oranye tidur melingkar di depan kulkas. Setiap warung punya satu.
    m = c.mat("fur_orange", "#DB9450", 1)
    ring = [(math.cos(a) * .085, math.sin(a) * .07, .055) for a in (k * .42 + .3 for k in range(13))]
    parts = [c.tube("b", ring, .058, None, 12), c.blob("h", (.115, .105, .095), (.082, -.055, .068), None, 3)]
    for s in (-1, 1):
        parts.append(c.lathe("ear", [(.022, 0), (0, .034)], (.085 + s * .034, -.045, .105), None, 10, (.0, s * .35, 0)))
    fuse(parts, "body", .009, 4, 1500, m)
    c.tube("tail", [(-.09, .05, .035), (-.145, -.02, .03), (-.10, -.10, .028), (-.01, -.135, .028), (.05, -.125, .03)], .021, m, 10)
    white = M("egg")
    c.blob("muzzle", (.05, .03, .035), (.082, -.100, .056), white, 2)
    c.blob("nose", (.011, .008, .008), (.082, -.115, .064), M("plastic_pink"), 1)
    for s in (-1, 1):
        c.tube("eye", [(.082 + s * .036, -.098, .080), (.082 + s * .026, -.106, .075), (.082 + s * .015, -.107, .080)], .0028, M("ink"), 4, res=2)
        for k in range(2):
            c.tube("stripe", [(-.05 + k * .05, s * .02 + .03, .112), (-.045 + k * .05, s * .02 + .045, .112)], .007, M("fried_dark"), 5)
with group("broom", (2.43, .97, 0)):
    c.tube("stick", [(-.05, 0, .22), (.045, 0, 1.12)], .011, M("wood"), 8)
    b = c.lathe("brush", [(0, 0), (.075, .01), (.06, .16), (.025, .26), (0, .27)], (0, 0, 0), M("fried_dark"), 16)
    warp(b, lambda co: Vector((co.x * .55 - .055 + co.z * .05, co.y * 1.7, co.z)))
with group("trash_bin", (.32, .22, 0)):
    c.lathe("bin", [(0, 0), (.09, 0), (.10, .012), (.12, .24), (.128, .245), (.124, .257), (.112, .25), (.09, .015)], (0, 0, 0), M("plastic_dark"), 22)

# ------------------------------------------------------------ titik interaksi
E, WST, N = PI / 2, -PI / 2, PI
for i, y in enumerate((-.52, .32)):
    c.mark(f"sit_l{i + 1}", (-2.23, y, .34), E)
    c.mark(f"sit_r{i + 1}", (-1.13, y, .34), WST)
c.mark("eat_r1", (-1.55, -.52, .56), WST)
c.mark("stand_order", (.35, -1.62, 0), N)
c.mark("stand_case", (1.50, -1.62, 0), N)
c.mark("stand_enter", (-.65, -1.45, 0), N)
c.mark("stand_side", (-.65, -.10, 0), E)
c.mark("stand_fridge", (-.62, .78, 0), N)
c.mark("endang_serve", (.45, -.46, 0), 0)
c.mark("endang_case", (1.50, -.52, 0), 0)
c.mark("endang_side", (.45, -.05, 0), WST)
c.mark("endang_cook", (.65, .92, 0), N)
c.mark("endang_wash", (1.92, .92, 0), N)

finish("sets/warung_interior", 60000)

OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else c.GLB / "sets/preview"
OUT.mkdir(parents=True, exist_ok=True)
warm = [((1.35, -.35, 2.1), 16, (1, .82, .58), .4), ((-1.0, -.9, 2.1), 14, (1, .82, .58), .4), ((1.0, .6, 2.4), 12, (1, .9, .75), .6)]
day = dict(fill=warm, sun=(58, 0, -22), sun_power=3.2, amb=.6)
SHOTS = dict(
    sachets=lambda: shoot(OUT / "warung_sachets.jpg", (1.2, -3.0, 1.55), (1.85, -1.1, 1.62), (), 30, **day),
    street=lambda: (person((.45, -.46, 0), 0, "stand", "cloth_brick"), person((-1.13, -.52, .34), WST, "sit"), shoot(OUT / "warung_street.jpg", (.1, -5.6, 1.45), (.0, 0, 1.18), (), 27, **day)),
    order=lambda: (person((.45, -.46, 0), 0, "stand", "cloth_brick"), person((.35, -1.66, 0), N), shoot(OUT / "warung_order.jpg", (-.75, -3.1, 1.6), (.55, -.55, 1.05), (), 30, **day)),
    eat=lambda: (person((-1.13, -.52, .34), WST, "sit"), person((-2.23, .32, .34), E, "sit", "cloth_blue"), shoot(OUT / "warung_eat.jpg", (-3.35, -1.35, 1.25), (-1.2, -.35, .85), ("wall_w",), 27, **day)),
    endang=lambda: (person((.65, .92, 0), N, "stand", "cloth_brick"), shoot(OUT / "warung_cook.jpg", (2.2, -.75, 1.55), (.62, 1.4, .92), ("lamp_a",), 25, **day)),
    from_kitchen=lambda: (person((.35, -1.66, 0), N), shoot(OUT / "warung_from_kitchen.jpg", (1.25, 1.1, 1.55), (.2, -1.5, .92), (), 24, **day)),
    top=lambda: (person((.45, -.46, 0), 0, "stand", "cloth_brick"), person((-1.13, -.52, .34), WST, "sit"), shoot(OUT / "warung_top.jpg", (1.6, -8.2, 9.4), (.0, -.1, .2), ("ceiling", "front_header", "ceiling_fan", "ceiling_fan_blades", "lamp_a", "lamp_b"), 36, **day)),
    case=lambda: shoot(OUT / "warung_case.jpg", (.95, -2.35, 1.35), (1.05, -1.0, .80), (), 28, **day),
    table=lambda: shoot(OUT / "warung_table.jpg", (-1.0, -1.45, 1.15), (-1.72, .3, .62), (), 26, **day),
)
want = [a for a in shots_wanted() if a in SHOTS or a == "none"] or list(SHOTS)
for k in want:
    if k == "none":
        break
    for o in [o for o in bpy.context.scene.objects if o.get("pv_keep")]:
        bpy.data.objects.remove(o)
    SHOTS[k]()
