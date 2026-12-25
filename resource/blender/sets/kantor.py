"""Kantor PT fiktif NUSA KARYA DIGITAL, lantai tinggi, 14 x 10 m, tinggi 3 m.

    Blender -b --factory-startup -P kantor.py -- [shot ...|none]

Denah (Blender, meter): x -7..7, y -5..5. Dinding jendela penuh di belakang
(+Y, wall_n = glTF -Z), arah gedung kota paling padat. Di luar kaca sengaja
kosong, langit dan gedungnya diisi runtime.
Barat daya resepsionis, tengah meja kerja, timur laut ruang rapat, tenggara pantry.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import *  # noqa: E402,F403

S = "kantor"
H, W, D = 3.0, 7.0, 5.0
E, WST, N = PI / 2, -PI / 2, PI
c.reset()

# ------------------------------------------------------------ ruangan
with group("floor"):
    uv_box(c.box("slab", (2 * W + .2, 2 * D + .2, .1), (0, 0, -.1), None, 0), 1.6, material=T("carpet", 1))
    # Pantry dan resepsionis pakai lantai kayu.
    for size, at in (((3.4, 4.8, .008), (5.3, -2.6, 0)), ((3.2, 3.6, .008), (-5.4, -3.2, 0))):
        uv_box(c.box("plank", size, at, None, 0), 1.6, material=T("plank", .7))
with group("wall_n"):
    c.box("sill", (2 * W + .2, .14, .30), (0, D + .05, 0), M("paint_cool"), .012)
    c.box("sillcap", (2 * W, .26, .035), (0, D - .02, .30), M("wood_light"), .012)
    c.box("head", (2 * W + .2, .14, .30), (0, D + .05, H - .30), M("paint_cool"), .012)
    for i in range(8):
        c.box("mullion", (.07, .12, H - .6), (-W + i * 2.0, D + .05, .30), M("metal_dark"), .010)
    c.box("transom", (2 * W, .09, .05), (0, D + .05, 2.12), M("metal_dark"), .008)
with group("window_glass", parent=node("wall_n")):
    c.box("glass", (2 * W, .01, H - .6), (0, D + .06, .30), c.mat("glass_window", "#CFE3E6", .08, alpha=.10), 0)
with group("blinds", parent=node("wall_n")):
    # Tirai gulung diturunkan beda-beda, biar dinding kacanya tidak kaku.
    for i, drop in enumerate((.55, .25, .25, .40, .25, .95, .95)):
        x = -6 + i * 2
        c.tube("roll", [(x - .93, D - .06, 2.72), (x + .93, D - .06, 2.72)], .035, M("cloth_cream"), 10)
        c.box("blind", (1.84, .008, drop), (x, D - .03, 2.72 - drop), M("cloth_cream"), 0)
        c.box("bar", (1.86, .022, .03), (x, D - .03, 2.72 - drop - .02), M("wood_light"), .008)
        cable([(x + .88, D - .07, 2.70), (x + .88, D - .07, 2.2)], .003, "cloth_cream")
cool = [(H, "paint_cool")]
with group("wall_s"):
    # Pintu masuk kaca di x -4,2..-2,8.
    wall((-W - .1, -D, 0), (1, 0), 2 * W + .2, H, .1, (0, -1), [(2.9, 0, 4.3, 2.15)], cool, trim=.08)
    c.box("band", (3.9, .014, H - .09), (.15, -D + .006, .085), M("paint_teal"), .004)
    art(S, "exit", .42, (-3.5, -D + .012, 2.36), (0, 0, N))
    art_disc(S, "clock", .19, (2.55, -D + .040, 2.20), (0, 0, N))
    c.lathe("clockrim", [(0, 0), (.20, 0), (.215, .012), (.21, .045), (.193, .046), (.191, .034), (0, .034)], (2.55, -D, 2.20), M("wood_light"), 36, (-PI / 2, 0, 0))
    # Jarumnya 5 kurang sedikit, jam yang ditunggu semua orang.
    c.box("hour", (.018, .004, .10), (2.55, -D + .043, 2.20), M("ink"), 0, rot=(0, -2.55, 0))
    c.box("minute", (.012, .004, .15), (2.55, -D + .046, 2.20), M("ink"), 0, rot=(0, .35, 0))
    for x in (-4.22, -2.78):
        c.box("jamb", (.07, .14, 2.2), (x, -D - .05, 0), M("metal_dark"), .010)
    c.box("jamb", (1.5, .14, .07), (-3.5, -D - .05, 2.15), M("metal_dark"), .010)
with group("whiteboard", (.10, -D + .018, 0), yaw=N, parent=node("wall_s")):
    c.box("board", (2.36, .025, 1.30), (0, .0, .82), M("metal_steel"), .012)
    art(S, "whiteboard", 2.26, (0, -.0142, 1.47))
    c.box("ledge", (1.5, .07, .02), (0, -.04, .80), M("metal_steel"), .008)
    for i, m in enumerate(("plastic_red", "plastic_blue", "ink", "plastic_green")):
        c.tube("marker", [(-.5 + i * .16, -.045, .829), (-.38 + i * .16, -.045, .829)], .010, M(m), 8)
    c.box("eraser", (.13, .05, .035), (.45, -.042, .82), M("cloth_navy"), .010)
with group("wall_e"):
    wall((W, -D, 0), (0, 1), 2 * D, H, .1, (1, 0), (), cool, trim=.08)
    # Layar rapat menempel di sini, di dalam ruang kaca.
    c.box("tv", (.05, 1.66, .98), (W - .03, 2.9, 1.08), M("plastic_dark"), .018, 3)
    art(S, "meeting", 1.56, (W - .0565, 2.9, 1.57), (0, 0, WST), screen=True)
    art(S, "motto", .62, (W - .012, -4.35, 1.75), (0, 0, WST))
    for z in (-1, 1):
        wood_box("frame", (.03, .70, .04), (W - .012, -4.35, 1.75 + z * .445 - .02), .008)
    for y in (-1, 1):
        wood_box("frame", (.03, .04, .90), (W - .012, -4.35 + y * .33, 1.30), .008)
with group("wall_w"):
    wall((-W, -D, 0), (0, 1), 2 * D, H, .1, (-1, 0), (), cool, trim=.08)
    # Dinding resepsionis berlapis bilah kayu.
    for i in range(24):
        wood_box("slat", (.035, .105, 2.55), (-W + .015, -4.72 + i * .131, .10), .010, seg=1)
    c.box("nameplate", (.03, 2.70, .92), (-W + .045, -3.22, 1.42), M("cream"), .014, 3)


def text3d(body, size, at, yaw, material, depth=.018):
    """Huruf timbul membulat, font sistem dibakar jadi mesh."""
    cu = bpy.data.curves.new("text", "FONT")
    cu.body, cu.size = body, size
    cu.font = bpy.data.fonts.load("/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf", check_existing=True)
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = depth, .004, 0, 2
    ob = bpy.data.objects.new("text", cu)
    bpy.context.scene.collection.objects.link(ob)
    cu.materials.append(M(material))
    ob = c.to_mesh(ob)
    return c.place(c.place(ob, (0, 0, 0), (PI / 2, 0, 0)), at, (0, 0, yaw))


with group("company_sign", (-W + .062, -3.22, 1.88), yaw=E, parent=node("wall_w")):
    text3d("NUSA KARYA", .30, (.33, -.012, .13), 0, "plastic_teal")
    text3d("DIGITAL", .30, (.33, -.012, -.17), 0, "cloth_orange")
    # Lambang: matahari di atas dua gelombang pulau.
    c.lathe("disc", [(0, 0), (.27, 0), (.28, .008), (.27, .022), (0, .022)], (-.92, 0, -.01), M("plastic_teal"), 40, (PI / 2, 0, 0))
    c.lathe("sun", [(0, 0), (.095, 0), (.10, .006), (.095, .014), (0, .014)], (-.92, -.022, .07), M("plastic_yellow"), 28, (PI / 2, 0, 0))
    for k, (m, z, r) in enumerate((("leaf_c", -.055, .016), ("cream", -.115, .014), ("cream", -.165, .012))):
        w = math.sqrt(max(.01, .235 ** 2 - z * z))
        c.tube("wave", [(-.92 - w + 2 * w * t / 12, -.030, z + .022 * math.sin(t / 12 * PI * 3 + k)) for t in range(13)], r, M(m), 8, res=2)

with group("ceiling"):
    c.box("slab", (2 * W + .2, 2 * D + .2, .06), (0, 0, H), M("paint_ceiling"), 0)
    for i in range(1, 12):
        c.box("grid", (.03, 2 * D, .012), (-W + i * 14 / 12, 0, H - .012), M("white"), .003, 1)
    for j in range(1, 9):
        c.box("grid", (2 * W, .03, .012), (0, -D + j * 10 / 9, H - .012), M("white"), .003, 1)
    for x, y in ((-3.5, .56), (2.33, .56), (5.25, -1.67)):
        c.box("ac", (.86, .86, .05), (x, y, H - .05), M("white"), .018, 3)
        c.box("acgrill", (.46, .46, .012), (x, y, H - .058), M("plastic_grey"), .005, 1)
        for a in range(4):
            q = c.box("vent", (.56, .05, .010), (0, .33, 0), M("plastic_dark"), .003, 1)
            c.place(q, (x, y, H - .056), (0, 0, a * PI / 2))
with group("ceiling_lights", parent=node("ceiling")):
    # Panel lampu masuk pas di kotak plafon, satu node jadi gampang dikedipkan.
    for x in (-5.25, -2.92, -.583, 1.75, 5.25):
        for y in (-3.89, -1.67, 1.67, 3.89):
            if x == 5.25 and y == -1.67:
                continue
            c.box("rim", (1.06, .36, .03), (x, y, H - .03), M("white"), 0)
            c.box("panel", (.98, .28, .012), (x, y, H - .038), M("glow_cool"), 0)


# ------------------------------------------------------------ kursi kantor
def build_chair(seat, back):
    c.lathe("hub", [(0, .07), (.034, .07), (.034, .12), (.022, .125), (.022, .25), (0, .25)], (0, 0, 0), M("metal_dark"), 14)
    for k in range(5):
        a = k * 2 * PI / 5 + .3
        ca, sa = math.cos(a), math.sin(a)
        c.tube("spoke", [(0, 0, .095), (ca * .22, sa * .22, .062)], .017, M("plastic_dark"), 4, smooth=False)
        c.blob("castor", (.05, .05, .05), (ca * .225, sa * .225, .027), M("plastic_dark"), 1)
    c.box("plate", (.22, .22, .03), (0, 0, .245), M("plastic_dark"), 0)
    s = cushion("seat", (.43, .41, .075), M(seat), (0, 0, .268), .030, .002, None, None, 2, 4)
    warp(s, lambda co: Vector((co.x, co.y, co.z - .035 * max(0, (-co.y - .10) / .11) ** 2 * .5)))
    b = cushion("back", (.40, .075, .40), M(back), (0, 0, 0), .032, .0, None, None, 2, 7)
    # Sandaran melengkung memeluk punggung.
    warp(b, lambda co: Vector((co.x, co.y - 1.15 * co.x ** 2 + .045 * math.sin(co.z / .40 * PI), co.z)))
    c.place(b, (0, .225, .43), (-.10, 0, 0))
    c.tube("spine", [(0, .08, .25), (0, .24, .27), (0, .285, .40), (0, .275, .58)], .017, M("plastic_dark"), 4, res=3)
    for sx in (-1, 1):
        c.tube("arm", [(sx * .19, .03, .275), (sx * .255, .03, .30), (sx * .255, .03, .45)], .012, M("plastic_dark"), 4, res=3)
        c.box("rest", (.045, .19, .025), (sx * .255, .0, .45), M("plastic_dark"), .009, 1)


chair_src = {}


def chair(name, at, yaw, color="cloth_teal"):
    """Depan kursi = -Y. Kursi sewarna berbagi satu mesh."""
    if color not in chair_src:
        with group(name, at, yaw) as g:
            build_chair(color, color)
        chair_src[color] = g.ob
        return g.ob
    return clone(chair_src[color], name, at, yaw)


# ------------------------------------------------------------ meja kerja
DW, DD, DH = 1.30, .65, .56


def desk_frame(wood="wood_light"):
    """Lokal: orangnya di sisi -Y menghadap +Y, layar di sisi +Y."""
    c.box("top", (DW, DD, .026), (0, 0, DH - .026), M("white"), .010, 3)
    c.box("edge", (DW - .02, .012, .020), (0, -DD / 2 - .002, DH - .023), M(wood), .004, 1)
    for x in (-1, 1):
        c.box("leg", (.045, .50, .025), (x * (DW / 2 - .05), 0, 0), M(wood), .008, 1)
        for y in (-1, 1):
            c.box("leg", (.045, .045, DH - .03), (x * (DW / 2 - .05), y * .23, 0), M(wood), .010, 1)
    c.box("modesty", (DW - .16, .018, .26), (0, .25, .26), M("plastic_grey"), .006, 1)


def drawers(x):
    c.box("pedestal", (.30, .44, .43), (x, .02, .04), M("white"), .014, 2)
    for k in range(3):
        c.box("face", (.27, .012, .118), (x, -.204, .062 + k * .133), M("plastic_grey"), .006, 1)
        c.box("pull", (.09, .014, .012), (x, -.214, .145 + k * .133), M("metal_dark"), .004, 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c.blob("wheel", (.04, .04, .04), (x + sx * .11, .02 + sy * .17, .02), M("plastic_dark"), 1)


def monitor(screen, x=0, y=.16, z=DH, w=.47, yaw=0, crop=None):
    before = set(bpy.context.scene.objects)
    h = w * .58
    c.box("stand", (.19, .13, .012), (0, .02, 0), M("plastic_dark"), .005, 2)
    c.box("neck", (.035, .02, .14), (0, .045, .008), M("plastic_dark"), .008, 1)
    c.box("case", (w, .028, h), (0, .012, .075), M("plastic_dark"), .012, 3)
    art(S, screen, w - .026, (0, -.0032, .075 + h / 2 + .002), screen=True, height=h - .028)
    for o in [o for o in bpy.context.scene.objects if o not in before]:
        c.place(o, (x, y, z), (0, 0, yaw))


def keyboard(x, y, z=DH, yaw=0, name="keys"):
    before = set(bpy.context.scene.objects)
    c.box("kb", (.32, .115, .014), (0, 0, 0), M("plastic_grey" if name == "keys" else "cloth_moss"), .005, 2)
    art(S, name, .305, (0, 0, .0146), (-PI / 2, 0, 0), height=.102)
    m = c.blob("mouse", (.050, .078, .034), (.23, -.005, .012), M("plastic_grey"), 2)
    warp(m, lambda co: Vector((co.x, co.y, max(co.z, .0))))
    for o in [o for o in bpy.context.scene.objects if o not in before]:
        c.place(o, (x, y, z), (0, 0, yaw))


def papers(x, y, z=DH, n=3, yaw=.1):
    for i in range(n):
        c.box("sheet", (.15, .20, .003), (x + .004 * i, y - .003 * i, z + i * .003), M("paper"), 0, rot=(0, 0, yaw + .07 * i))
    art(S, "paper", .15, (x + .004 * (n - 1), y - .003 * (n - 1), z + n * .003 + .0008), (-PI / 2, 0, yaw + .07 * (n - 1)), height=.20)


def headphones(x, y, z=DH):
    c.tube("band", [(x - .075, y, z + .025), (x - .07, y + .09, z + .02), (x + .07, y + .09, z + .02), (x + .075, y, z + .025)], .010, M("plastic_dark"), 8)
    for s in (-1, 1):
        c.blob("ear", (.035, .07, .055), (x + s * .072, y - .01, z + .028), M("plastic_red"), 2)


def stickies(names, x, y, z, yaw=0):
    for i, n in enumerate(names):
        art(S, n, .060, (x + i * .068 * math.cos(yaw), y + i * .068 * math.sin(yaw), z + .004 * (-1) ** i), (0, .06 * (-1) ** i, yaw), curl=.010)


def desk(name, at, yaw, seed):
    """Meja kolega: susunannya diacak tapi selalu sama tiap skrip jalan."""
    rnd = random.Random(seed)
    screens = ("screen_sheet", "screen_chart", "screen_design", "screen_chat")
    with group(name, at, yaw):
        desk_frame()
        drawers(-.42 if seed % 2 else .42)
        monitor(screens[seed % 4], rnd.uniform(-.06, .06), yaw=rnd.uniform(-.08, .08))
        keyboard(rnd.uniform(-.06, .02), -.13, yaw=rnd.uniform(-.05, .05))
        side = -1 if seed % 2 else 1
        mug(("ceramic", "ceramic_blue", "ceramic_green", "plastic_red", "plastic_yellow")[seed % 5], .034, .07, "coffee" if seed % 3 else "tea", (side * .46, -.06, DH), rnd.uniform(0, 6))
        extra = seed % 7
        if extra in (0, 3):
            plant((-side * .50, .16, DH), .15, .038, ("terracotta", "ceramic_blue")[seed % 2], 8, seed, "spike" if extra else "wide")
        if extra in (1, 4, 6):
            papers(-side * .46, .02, n=4, yaw=rnd.uniform(-.2, .2))
        if extra in (2, 5):
            headphones(-side * .46, -.02)
        if extra in (3, 6, 1):
            for i in range(3):
                c.box("folder", (.035, .20, .25 - .02 * i), (side * (.56 - i * .042), .19, DH), M(("plastic_teal", "plastic_yellow", "cloth_brick", "cloth_plum")[(seed + i) % 4]), .005, 1)
        if extra in (4, 5):
            bottle("plastic_teal" if seed % 2 else "plastic_pink", .030, .19, (side * .52, .16, DH), "plastic_dark", neck=.7)
        if extra in (2, 0):
            stickies(("sticky_a", "sticky_c"), -.19, .1445, DH + .115)


ROW = [-3.525 + i * 1.35 for i in range(4)]
PA, PB = 2.60, -.90
n = 0
for i, x in enumerate(ROW):
    n += 1
    desk(f"desk_{n:02d}", (x, PA - .335, 0), 0, n)
    chair(f"chair_{n:02d}", (x + .03 * math.sin(n * 3), PA - .99 - .05 * math.sin(n * 5), 0), N + .22 * math.sin(n * 7))
    if i:
        n += 1
        desk(f"desk_{n:02d}", (x, PA + .335, 0), N, n)
        chair(f"chair_{n:02d}", (x + .03 * math.sin(n * 3), PA + .99, 0), .2 * math.sin(n * 7))
for i, x in enumerate(ROW[1:]):
    for s in (-1, 1):
        n += 1
        desk(f"desk_{n:02d}", (x, PB + s * .335, 0), 0 if s < 0 else N, n)
        chair(f"chair_{n:02d}", (x + .04 * math.sin(n * 3), PB + s * (.99 + .04 * math.sin(n)), 0), (N if s < 0 else 0) + .25 * math.sin(n * 7), "cloth_mustard")

for name, y, x0, x1, m in (("divider_a", PA, -4.18, 1.18, "cloth_moss"), ("divider_b", PB, -2.83, 1.18, "cloth_brick")):
    with group(name, ((x0 + x1) / 2, y, 0)):
        k = round((x1 - x0) / 1.35)
        for i in range(k):
            x = -(k - 1) * .675 + i * 1.35
            cushion("felt", (1.32, .030, .30), M(m), (x, 0, DH - .04), .012, 0, None, None, 2, 3)
            for sx in (-1, 1):
                c.box("clamp", (.04, .05, .06), (x + sx * .5, 0, DH - .06), M("metal_dark"), .008, 1)

# ------------------------------------------------------------ meja Jaya
JX, JY = ROW[0], PA + .335
with group("desk_jaya", (JX, JY, 0), yaw=N):
    desk_frame("wood")
    drawers(-.44)
    art(S, "sticky_b", .075, (-.44, -.2105, .40), (0, .05, 0), curl=.012)
    # Alas meja kain biar beda sendiri dari meja lain.
    c.box("mat", (.66, .28, .005), (.0, -.14, DH), M("cloth_brick"), .002, 1)
    papers(-.46, -.10, n=3, yaw=.18)
    c.lathe("cup", [(0, 0), (.032, 0), (.034, .085), (.030, .085), (.029, .01)], (.55, .10, DH), M("plastic_yellow"), 16)
    for i, m in enumerate(("plastic_blue", "plastic_red", "ink")):
        a = i * 2.1
        c.tube("pen", [(.55, .10, DH + .012), (.55 + math.cos(a) * .028, .10 + math.sin(a) * .028, DH + .135)], .0045, M(m), 5)
    cable([(.16, .20, DH + .005), (.30, .29, DH + .006), (.36, .318, DH - .02), (.36, .30, .12), (.30, .20, .02)], .005)
with group("monitor_jaya", (JX - .02, JY - .15, DH), yaw=N + .05):
    monitor("screen_jaya", 0, 0, 0, .50)
    # Catatan tempel berderet di bibir bawah layar.
    for i, k in enumerate(("sticky_a", "sticky_d", "sticky_c")):
        art(S, k, .056, (-.205 + i * .062, -.0062, .078), (0, .07 * (-1) ** i, 0), curl=.008)
    art(S, "sticky_b", .056, (.262, -.004, .30), (0, -.05, 0), curl=.008)
with group("keyboard_jaya", (JX + .03, JY + .14, DH + .005), yaw=N - .03):
    keyboard(0, 0, 0, 0, "keys_warm")
with group("mug_jaya", (JX - .42, JY + .13, DH), yaw=2.4):
    mug("plastic_yellow", .040, .085, "coffee")
    c.lathe("stripe", [(.0415, .030), (.0422, .034), (.0422, .048), (.0415, .052)], (0, 0, 0), M("cloth_brick"), 18)
with group("photo_jaya", (JX - .40, JY - .13, DH), yaw=N - .35):
    # Bingkai foto keluarga, foto yang sama dengan di kamar kos.
    t = -.20
    c.box("frame", (.205, .016, .16), (0, 0, 0), M("wood"), .006, 1, rot=(t, 0, 0))
    c.place(art(S, "photo", .176, (0, -.0092, .080), height=.132), rot=(t, 0, 0))
    c.box("foot", (.05, .008, .11), (0, .055, .0), M("wood_dark"), .002, 1, rot=(.35, 0, 0))
with group("plant_jaya", (JX + .50, JY - .12, DH)):
    plant((0, 0, 0), .15, .042, "terracotta", 10, 2)
chair("chair_jaya", (JX, JY + .625, 0), 0, "cloth_orange")
with group("jacket_jaya", (JX, JY + .625, 0)):
    # Jaket disampirkan di sandaran; kantornya dingin.
    def drape(u, v):
        t = v * 2 - 1
        x = (u - .5) * .47
        out = .066 + .012 * math.sin(u * 13 + t * 3) * abs(t)
        top = .868
        z = top - max(0, abs(t) - .16) * (.36 if t > 0 else .24)
        return (x * (1 + .05 * abs(t)), .272 - 1.15 * x * x + math.tanh(t * 5) * out, z)
    s = surface("jacket", 14, 18, drape, M("cloth_navy"))
    s.modifiers.new("t", "SOLIDIFY").thickness = .012
    for sx in (-1, 1):
        c.tube("sleeve", [(sx * .20, .28, .82), (sx * .25, .30, .70), (sx * .245, .315, .56), (sx * .235, .31, .46)], .034, M("cloth_navy"), 10)
with group("bin_jaya", (JX - .82, JY + .10, 0)):
    c.lathe("bin", [(0, 0), (.085, 0), (.09, .01), (.112, .25), (.118, .255), (.115, .265), (.104, .26), (.085, .015)], (0, 0, 0), M("metal_dark"), 22)
    for x, y, r in ((.02, .01, .075), (-.035, -.03, .065)):
        warp(c.blob("ball", (r, r, r), (x, y, .245), M("paper"), 2), lambda co: co + Vector((wob(co, 60, .009), wob(co, 60, .009, 2), wob(co, 60, .009, 3))))

# ------------------------------------------------------------ ruang rapat kaca
MX, MY = 3.6, .8
FR = M("metal_dark")
with group("meeting_wall_w"):
    # Pintu geser di y 1,15..2,05.
    for y in (MY, 1.10, 2.10, 3.55, D - .03):
        c.box("post", (.06, .06, H - .02), (MX, y, 0), FR, .010, 1)
    for y0, y1 in ((MY, 1.10), (2.10, 3.55), (3.55, D)):
        c.box("glass", (.012, y1 - y0 - .05, 2.35), (MX, (y0 + y1) / 2, .06), M("glass_clear"), 0)
        c.box("frost", (.014, y1 - y0 - .06, .42), (MX, (y0 + y1) / 2, .70), M("glass_frost"), 0)
        c.box("rail", (.05, y1 - y0, .06), (MX, (y0 + y1) / 2, 0), FR, .008, 1)
    c.box("rail", (.06, D - MY, .08), (MX, (D + MY) / 2, 2.40), FR, .010, 1)
    c.box("over", (.012, D - MY - .1, H - 2.50), (MX, (D + MY) / 2, 2.48), M("glass_clear"), 0)
with group("meeting_door", (MX - .045, 1.15, 0)):
    # Origin di tepi selatan; geser sepanjang +Y (glTF -Z) untuk membuka.
    for y in (.02, .93):
        c.box("stile", (.03, .05, 2.36), (0, y, .02), FR, .008, 1)
    for z in (.02, 2.32):
        c.box("rail", (.03, .92, .06), (0, .475, z), FR, .008, 1)
    c.box("glass", (.010, .88, 2.28), (0, .475, .06), M("glass_clear"), 0)
    art(S, "door_sign", .36, (-.008, .475, 1.42), (0, 0, WST))
    c.tube("handle", [(-.015, .12, .62), (-.05, .12, .64), (-.05, .12, .90), (-.015, .12, .92)], .011, M("metal_steel"), 8)
with group("meeting_wall_s"):
    xs = (MX, 4.75, 5.90, W - .03)
    for x in xs[1:]:
        c.box("post", (.06, .06, H - .02), (x, MY, 0), FR, .010, 1)
    for x0, x1 in zip(xs, xs[1:]):
        c.box("glass", (x1 - x0 - .05, .012, 2.35), ((x0 + x1) / 2, MY, .06), M("glass_clear"), 0)
        c.box("frost", (x1 - x0 - .06, .014, .42), ((x0 + x1) / 2, MY, .70), M("glass_frost"), 0)
        c.box("rail", (x1 - x0, .05, .06), ((x0 + x1) / 2, MY, 0), FR, .008, 1)
    c.box("rail", (W - MX, .06, .08), ((W + MX) / 2, MY, 2.40), FR, .010, 1)
    c.box("over", (W - MX - .1, .012, H - 2.50), ((W + MX) / 2, MY, 2.48), M("glass_clear"), 0)
TX, TY = 5.15, 2.9
with group("meeting_table", (TX, TY, 0)):
    top = c.lathe("top", [(0, DH - .04), (.50, DH - .04), (.525, DH - .028), (.525, DH - .010), (.510, DH), (0, DH)], (0, 0, 0), None, 48)
    warp(top, lambda co: Vector((co.x * .90, co.y + math.copysign(.50, co.y) * min(1, abs(co.y) / .05), co.z)))
    uv_box(top, .9, True, T("plank", .7))
    for y in (-.55, .55):
        c.box("leg", (.40, .07, DH - .04), (0, y, 0), M("wood_light"), .020, 2)
    c.lathe("speaker", [(0, 0), (.075, 0), (.08, .012), (.05, .032), (0, .034)], (0, 0, DH), M("plastic_dark"), 22)
    papers(-.22, -.42, n=3, yaw=1.4)
    papers(.24, .36, n=2, yaw=-1.7)
    mug("ceramic_green", .034, .07, "coffee", (-.30, .22, DH), 1)
    mug("ceramic", .034, .07, "tea", (.31, -.28, DH), 4)
    bottle("glass_blue", .028, .18, (.10, .62, DH), "plastic_blue")
    c.box("laptop", (.21, .30, .014), (.20, -.62, DH), M("plastic_grey"), .006, 2)
mi = 0
for s in (-1, 1):
    for y in (-.66, 0, .66):
        mi += 1
        chair(f"chair_meeting_{mi}", (TX + s * .78, TY + y, 0), (E if s < 0 else WST) + .12 * math.sin(mi * 5), "cloth_blue")

# ------------------------------------------------------------ pantry
with group("pantry_counter", (6.68, -2.75, 0), yaw=WST):
    # Lokal: depan -Y = arah barat ruangan. Lebar 2,6 m.
    c.box("body", (2.60, .52, .56), (0, .03, .05), M("paint_mint"), .012)
    c.box("kick", (2.54, .46, .06), (0, .05, 0), M("metal_dark"), .006, 1)
    wood_box("top", (2.66, .60, .04), (0, 0, .61), .014, seg=3, tile="plank", scale=1.3)
    for k in range(4):
        x = -.96 + k * .64
        c.box("door", (.60, .018, .46), (x, -.236, .10), M("paint_teal"), .008, 1)
        c.box("pull", (.14, .022, .016), (x, -.250, .49), M("metal_brass"), .006, 1)
    c.lathe("sink", [(.0, .646), (.13, .646), (.155, .653), (.150, .656), (.13, .652)], (-.72, 0, 0), M("metal_steel"), 28)
    c.tube("tap", [(-.72, .20, .65), (-.72, .20, .86), (-.72, .14, .92), (-.72, .05, .90), (-.72, .04, .85)], .012, M("metal_steel"), 8)
    c.box("splash", (2.60, .012, .34), (0, .305, .65), M("ceramic_blue"), .004, 1)
    for z in (1.28,):
        wood_box("shelf", (2.10, .22, .03), (-.2, .20, z), .010)
        for x in (-1.05, -.2, .65):
            c.tube("br", [(x, .30, z - .12), (x, .30, z - .01), (x, .12, z - .004)], .008, M("metal_dark"), 6, smooth=False)
    for i in range(7):
        mug(("ceramic", "ceramic_blue", "plastic_yellow", "ceramic_green", "ceramic", "plastic_red", "ceramic_blue")[i], .036, .075, None, (-1.10 + i * .13, .18, 1.31), 4.2 + .3 * math.sin(i))
    for i, m in enumerate(("coffee", "fried", "yolk", "leaf_a")):
        c.lathe("jar", [(0, 0), (.05, 0), (.054, .01), (.054, .11), (.045, .12), (0, .12)], (.02 + i * .14, .19, 1.31), M(m), 18)
        c.lathe("jarlid", [(.050, .118), (.052, .145), (0, .15)], (.02 + i * .14, .19, 1.31), M("wood_light"), 18)
    art(S, "pantry_note", .24, (-.72, .296, 1.09), curl=.018)
    # Mesin kopi.
    c.box("cm", (.30, .30, .37), (.05, .08, .65), M("plastic_dark"), .030, 4)
    c.box("cmhead", (.29, .16, .10), (.05, -.10, .90), M("plastic_dark"), .025, 3)
    c.box("cmtray", (.26, .15, .03), (.05, -.12, .652), M("metal_steel"), .010, 2)
    art(S, "coffee", .20, (.05, -.182, .955))
    for sx in (-1, 1):
        c.tube("nozzle", [(.05 + sx * .025, -.12, .905), (.05 + sx * .025, -.12, .865)], .009, M("metal_steel"), 8)
    c.lathe("beans", [(0, 0), (.09, 0), (.11, .09), (.105, .095), (0, .095)], (.05, .10, 1.02), M("coffee"), 22)
    mug("ceramic", .034, .065, "coffee", (.05, -.12, .682), .8)
    # Toples camilan dan piring gorengan sumbangan.
    for i in range(2):
        c.lathe("snack", [(0, 0), (.06, 0), (.066, .012), (.066, .13), (.055, .145), (0, .145)], (.42 + i * .16, .10, .65), M(("fried", "cloth_mustard")[i]), 22)
        c.lathe("snacklid", [(.060, .143), (.062, .168), (0, .174)], (.42 + i * .16, .10, .65), M(("plastic_red", "plastic_teal")[i]), 22)
    c.lathe("dish", [(0, 0), (.06, 0), (.12, .016), (.122, .021), (.06, .008), (0, .008)], (.52, -.12, .65), M("ceramic"), 26)
    for i in range(7):
        a = i * 2.4
        c.box("bun", (.055, .045, .035), (.52 + .058 * math.cos(a) * (i > 0), -.12 + .058 * math.sin(a) * (i > 0), .660 + .024 * (i == 0)), M(("fried", "fried_dark")[i % 2]), .014, 2, rot=(0, 0, a))
with group("water_dispenser", (6.66, -1.10, 0), yaw=WST):
    c.box("body", (.34, .34, .86), (0, 0, 0), M("white"), .035, 4)
    c.box("niche", (.25, .02, .24), (0, -.165, .50), M("plastic_grey"), .012, 2)
    c.box("tray", (.22, .07, .02), (0, -.185, .50), M("plastic_dark"), .008, 1)
    for s, m in ((-1, "plastic_red"), (1, "plastic_blue")):
        c.box("tap", (.035, .06, .05), (s * .05, -.19, .68), M(m), .010, 2)
    art(S, "dispenser", .17, (0, -.1715, .79))
    c.lathe("collar", [(.12, .85), (.13, .87), (.10, .90), (0, .90)], (0, 0, 0), M("plastic_teal"), 26)
    c.lathe("gallon", [(.04, .89), (.05, .92), (.125, .97), (.132, .99), (.132, 1.06), (.124, 1.07), (.132, 1.08), (.132, 1.16), (.124, 1.17), (.132, 1.18), (.132, 1.24), (.115, 1.26), (0, 1.26)], (0, 0, 0), M("glass_blue"), 28)
    c.lathe("water", [(0, .92), (.046, .925), (.118, .975), (.125, 1.05), (.118, 1.07), (.125, 1.09), (.125, 1.145), (0, 1.145)], (0, 0, 0), M("ceramic_blue"), 24)
with group("office_fridge", (6.64, -4.32, -.03), yaw=WST):
    c.box("body", (.58, .56, 1.42), (0, 0, .03), M("ceramic_green"), .045, 4)
    for z, h in ((.07, .86), (.97, .44)):
        c.box("door", (.56, .05, h), (0, -.295, z), M("ceramic_green"), .022, 3)
        c.tube("handle", [(.21, -.32, z + h * .30), (.21, -.355, z + h * .34), (.21, -.355, z + h * .66), (.21, -.32, z + h * .70)], .011, M("metal_steel"), 8)
    for i, (m, x, z) in enumerate((("plastic_red", -.12, 1.22), ("plastic_yellow", -.03, 1.27), ("plastic_teal", -.15, 1.10))):
        c.lathe("magnet", [(.020, 0), (.018, .008), (0, .010)], (x, -.320, z), M(m), 12, (PI / 2, 0, 0))
    art(S, "sticky_d", .09, (-.12, -.3225, 1.165), curl=.012)
with group("pantry_table", (4.75, -2.55, 0)):
    c.lathe("top", [(0, .525), (.38, .525), (.40, .535), (.40, .548), (.385, .56), (0, .56)], (0, 0, 0), M("white"), 40)
    c.lathe("stem", [(.0, 0), (.20, 0), (.21, .012), (.05, .03), (.032, .06), (.032, .50), (.07, .525)], (0, 0, 0), M("wood_light"), 26)
    plant((.06, .10, .56), .13, .04, "ceramic_blue", 8, 5)
    mug("ceramic_green", .034, .07, "coffee", (-.16, -.10, .56), 2.5)
    c.lathe("cookies", [(0, 0), (.05, 0), (.085, .018), (.08, .022), (0, .008)], (.13, -.17, .56), M("ceramic_blue"), 22)
    for i in range(4):
        c.lathe("cookie", [(0, 0), (.026, 0), (.028, .006), (.022, .012), (0, .013)], (.13 + .03 * math.cos(i * 1.6), -.17 + .03 * math.sin(i * 1.6), .570 + .004 * i), M("fried"), 12)
for i, (x, y, m) in enumerate(((4.12, -2.40, "cloth_mustard"), (5.38, -2.72, "cloth_teal"), (4.80, -3.20, "cloth_brick"))):
    with group(f"pouf_{i + 1}", (x, y, 0)):
        c.lathe("pouf", [(0, 0), (.17, 0), (.195, .02), (.215, .12), (.215, .22), (.20, .30), (.165, .335), (.08, .343), (0, .34)], (0, 0, 0), M(m), 32)
        for z in (.055, .285):
            r = .203
            c.tube("seam", [(r * math.cos(a), r * math.sin(a), z) for a in (2 * PI * k / 24 for k in range(25))], .007, M("cloth_cream"), 5, smooth=False)

# ------------------------------------------------------------ printer dan rak
with group("printer", (2.55, -4.68, -.03), yaw=N):
    c.box("cabinet", (.72, .50, .46), (0, 0, .03), M("white"), .014)
    for s in (-1, 1):
        c.box("door", (.335, .014, .40), (s * .172, -.252, .06), M("wood_light"), .006, 1)
        c.box("pull", (.014, .02, .10), (s * .03, -.264, .22), M("metal_dark"), .005, 1)
    c.box("base", (.54, .42, .20), (0, .0, .49), M("plastic_grey"), .025, 3)
    c.box("slot", (.40, .02, .045), (0, -.206, .60), M("plastic_dark"), .008, 1)
    c.box("scan", (.56, .44, .085), (0, .0, .72), M("plastic_dark"), .022, 3)
    c.box("neck", (.50, .34, .05), (0, .02, .68), M("plastic_grey"), .010, 1)
    c.box("panel", (.20, .09, .02), (.14, -.225, .755), M("plastic_teal"), .008, 1, rot=(.5, 0, 0))
    c.box("outtray", (.34, .16, .012), (0, -.27, .575), M("plastic_dark"), .005, 1, rot=(.12, 0, 0))
    c.box("page", (.21, .15, .004), (.01, -.26, .592), M("paper"), 0, rot=(.12, 0, .06))
    art(S, "printer_note", .17, (-.16, -.2215, .775), (.0, .04, 0), curl=.012)
    for i in range(2):
        c.box("ream", (.21, .15, .045), (-.12 + .01 * i, .06, .805 + i * .046), M(("paper", "ceramic_blue")[i]), .005, 1, rot=(0, 0, .1 * i))
with group("bookshelf", (-6.74, 2.55, -.03), yaw=E):
    # Rak rendah di dinding barat, isinya setengah buku setengah tanaman.
    w, d, h = 2.4, .36, 1.16
    for z in (.05, .41, .77, 1.12):
        wood_box("board", (w, d, .035), (0, 0, z), .010)
    for x in (-1.185, -.40, .40, 1.185):
        wood_box("side", (.035, d - .01, h - .02), (x, 0, .03), .008)
    c.box("back", (w - .02, .012, h - .08), (0, d / 2 - .012, .06), M("paint_mint"), 0)
    rnd = random.Random(12)
    for r, z in enumerate((.086, .446, .806)):
        for b, x0 in enumerate((-1.14, -.355, .445)):
            if (r + b) % 3 == 1:
                continue
            x = x0
            while x < x0 + rnd.uniform(.38, .62):
                t, hh = rnd.uniform(.030, .052), rnd.uniform(.20, .28)
                c.box("book", (t, .22, hh), (x + t / 2, -.03, z), M(rnd.choice(("plastic_teal", "cloth_brick", "cloth_mustard", "cloth_plum", "cloth_navy", "cream", "cloth_moss"))), .005, 1)
                x += t + .003
    plant((0, -.02, .446), .20, .055, "ceramic_blue", 10, 3)
    c.box("crate", (.40, .26, .20), (.80, 0, .086), M("cloth_mustard"), .025, 2)
    c.box("crate", (.40, .26, .20), (-.76, 0, .446), M("cloth_blue"), .025, 2)
    c.lathe("trophy", [(0, 0), (.055, 0), (.055, .03), (.018, .045), (.015, .09), (.06, .13), (.075, .20), (.068, .20), (.05, .14), (0, .12)], (-.10, 0, .806), M("metal_brass"), 24)
    plant((-.95, 0, 1.155), .24, .065, "terracotta", 11, 7)
    plant((.70, .02, 1.155), .20, .055, "ceramic", 10, 9, "spike")
    for i in range(3):
        c.box("stack", (.24 - .02 * i, .17, .035), (.10, 0, 1.155 + i * .036), M(("cloth_brick", "cream", "plastic_teal")[i]), .006, 1, rot=(0, 0, .15 * i))


def big_plant(name, at, seed, h=.62):
    with group(name, at):
        c.lathe("pot", [(0, 0), (.13, 0), (.15, .02), (.18, .28), (.19, .29), (.188, .31), (.165, .305), (.15, .26), (0, .26)], (0, 0, 0), M(("ceramic", "terracotta", "ceramic_blue")[seed % 3]), 30)
        c.lathe("soil", [(0, .27), (.158, .265)], (0, 0, 0), M("soil"), 20)
        for i in range(9):
            a = i * 2.4 + seed
            tall = .30 + .50 * (i / 9)
            x, y = .10 * math.cos(a), .10 * math.sin(a)
            tip = (x * 2.0, y * 2.0, .27 + tall)
            c.tube("stem", [(x * .3, y * .3, .26), (x, y, .27 + tall * .6), tip], .009, M("leaf_b"), 6, res=2)
            leaf(h * (.62 + .1 * (i % 3)), h * .30, ("leaf_a", "leaf_b", "leaf_a", "leaf_c")[i % 4], tip, a, .65, 1.35, 7)


big_plant("plant_big_a", (-6.55, 4.45, 0), 1)
big_plant("plant_big_b", (3.10, 4.50, 0), 3)
big_plant("plant_big_c", (-6.60, -.95, 0), 5)
big_plant("plant_big_d", (3.95, -4.55, 0), 7)

# ------------------------------------------------------------ resepsionis
with group("reception_desk", (-5.55, -3.22, 0), yaw=E):
    # Lokal: tamu di sisi -Y (timur). Bentuknya membulat di kedua ujung.
    b = c.box("body", (1.90, .50, .60), (0, 0, .04), None, .20, 6)
    uv_box(b, .9, material=T("plank", .7))
    c.box("kick", (1.60, .34, .05), (0, 0, 0), M("metal_dark"), .010, 1)
    c.box("top", (2.00, .60, .045), (0, 0, .64), M("ceramic"), .022, 4)
    c.box("stripe", (1.45, .012, .10), (0, -.248, .30), M("plastic_teal"), .005, 1)
    # Bel, buku tamu, bunga, dan tumpukan kartu pengunjung.
    c.lathe("bell", [(.05, .685), (.052, .695), (.045, .715), (.022, .735), (.006, .738), (.006, .750), (0, .752)], (.20, -.12, 0), M("metal_brass"), 22)
    c.box("guest", (.26, .18, .018), (-.15, -.08, .685), M("cloth_brick"), .006, 1)
    c.box("guestp", (.24, .165, .006), (-.15, -.08, .703), M("paper"), .002, 1)
    c.tube("pen", [(-.10, -.12, .714), (.00, -.03, .714)], .005, M("plastic_blue"), 6)
    plant((.72, 0, .685), .20, .055, "ceramic_blue", 11, 4)
    c.box("cards", (.11, .07, .04), (.45, -.10, .685), M("plastic_yellow"), .006, 1)
    monitor("screen_chat", -.62, .10, .685, .40, N)
chair("chair_reception", (-6.25, -3.05, 0), E + .3, "cloth_mustard")
with group("sofa", (-4.95, -.98, 0), yaw=0):
    # Sofa tunggu pendek, membelakangi meja kerja.
    m = M("cloth_blue")
    cushion("base", (1.36, .56, .19), m, (0, 0, .06), .05, .002, None, None, 3, 8)
    for s in (-1, 1):
        cushion("seat", (.56, .47, .12), m, (s * .285, -.03, .225), .048, .005, None, None, 4, 6)
        b = cushion("backc", (.56, .15, .32), m, (0, 0, 0), .06, .004, None, None, 4, 6)
        c.place(b, (s * .285, .205, .30), (-.14, 0, 0))
        cushion("armr", (.13, .56, .38), m, (s * .625, 0, .06), .055, .002, None, None, 4, 5)
        for y in (-1, 1):
            c.lathe("foot", [(0, 0), (.018, 0), (.026, .065), (0, .065)], (s * .55, y * .2, 0), M("wood"), 12)
    p = pillow("throw", (.32, .32, .13), M("cloth_mustard"), (-.36, .05, .50), (1.25, 0, .15), 4, 14)
with group("entrance_doors", (-3.5, -5.05, 0)):
    for s in (-1, 1):
        for x in (s * .03, s * .66):
            c.box("stile", (.05, .035, 2.10), (x, 0, .02), M("metal_dark"), .008, 1)
        for z in (.02, 2.05):
            c.box("rail", (.66, .035, .07), (s * .345, 0, z), M("metal_dark"), .008, 1)
        c.box("glass", (.60, .010, 1.98), (s * .345, 0, .08), M("glass_clear"), 0)
        for yy in (-1, 1):
            c.tube("pull", [(s * .09, yy * .02, .62), (s * .09, yy * .06, .64), (s * .09, yy * .06, .92), (s * .09, yy * .02, .94)], .012, M("metal_steel"), 8)
with group("entrance_mat", (-3.5, -4.40, .0)):
    c.box("mat", (1.20, .60, .020), (0, 0, 0), M("cloth_navy"), .008, 1)
    c.box("matin", (1.06, .46, .023), (0, 0, 0), M("cloth_teal"), .008, 1)
with group("extinguisher", (3.28, -4.84, 0)):
    c.lathe("tank", [(0, 0), (.055, 0), (.062, .012), (.062, .30), (.045, .345), (.02, .36), (0, .36)], (0, 0, 0), M("plastic_red"), 20)
    c.box("valve", (.03, .09, .03), (0, .01, .36), M("plastic_dark"), .008, 1)
    c.tube("hose", [(0, .05, .37), (.06, .085, .30), (.075, .05, .16), (.07, .03, .08)], .010, M("plastic_dark"), 6)

# ------------------------------------------------------------ titik interaksi
c.mark("desk_jaya", (JX, JY + .625, .34), 0)
c.mark("typing_jaya", (JX, JY + .625, .34), 0)
c.mark("stand_desk_jaya", (JX - .95, JY + .62, 0), E)
c.mark("sit_desk_next", (ROW[1], PA + .99, .34), 0)
c.mark("sit_desk_front", (ROW[0], PA - .99, .34), N)
c.mark("sit_desk_b1", (ROW[1], PB + .99, .34), 0)
c.mark("sit_desk_b2", (ROW[2], PB - .99, .34), N)
for i in range(6):
    s, y = (-1, 1)[i // 3], (-.66, 0, .66)[i % 3]
    c.mark(f"meeting_sit_{i + 1}", (TX + s * .78, TY + y, .34), E if s < 0 else WST)
c.mark("meeting_present", (6.45, 1.75, 0), WST)
c.mark("meeting_door", (3.05, 1.60, 0), E)
c.mark("pantry_coffee", (6.05, -2.80, 0), E)
c.mark("pantry_dispenser", (6.10, -1.10, 0), E)
c.mark("pantry_sit_1", (4.12, -2.40, .34), E)
c.mark("pantry_sit_2", (5.38, -2.72, .34), WST)
c.mark("printer", (2.55, -3.98, 0), 0)
c.mark("whiteboard", (-.10, -4.25, 0), 0)
c.mark("whiteboard_present", (.95, -4.35, 0), N)
c.mark("reception_staff", (-6.25, -3.22, 0), E)
c.mark("reception_guest", (-4.75, -3.22, 0), WST)
c.mark("sofa_sit_1", (-5.23, -1.02, .34), 0)
c.mark("sofa_sit_2", (-4.67, -1.02, .34), 0)
c.mark("window_view", (-.70, 4.45, 0), N)
c.mark("entrance", (-3.5, -4.35, 0), N)

finish("sets/kantor", 120000)

OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else c.GLB / "sets/preview"
OUT.mkdir(parents=True, exist_ok=True)
cool_fill = [((-2.5, 2.4, 2.8), 45, (.93, .97, 1), 1.2), ((-1, -1.5, 2.8), 45, (.93, .97, 1), 1.2), ((5.2, -2.5, 2.8), 32, (1, .95, .86), 1), ((5.2, 2.9, 2.8), 26, (.95, .98, 1), 1), ((-5.2, -3.2, 2.8), 28, (1, .96, .9), 1)]
day = dict(fill=cool_fill, sun=(56, 0, 205), sun_power=2.4, amb=.60, sun_color=(1, .93, .82), sky=(.72, .82, .92))
SEAT = (JX, JY + .625, .34)
SHOTS = dict(
    jaya=lambda: (person(SEAT, 0, "sit"), shoot(OUT / "kantor_jaya.jpg", (JX + .75, 1.75, 1.34), (JX - .02, 3.45, .93), ("chair_01", "desk_01"), 30, **day)),
    ots=lambda: (person(SEAT, 0, "sit"), person((ROW[1], PB + .99, .34), 0, "sit", "cloth_plum"), shoot(OUT / "kantor_ots.jpg", (JX - .62, 4.75, 1.52), (JX + .35, 1.9, .82), (), 25, **day)),
    desk=lambda: shoot(OUT / "kantor_desk.jpg", (JX - .30, 4.05, 1.22), (JX, 2.75, .66), ("chair_jaya", "jacket_jaya"), 27, **day),
    entrance=lambda: (person((-4.75, -3.22, 0), WST), shoot(OUT / "kantor_entrance.jpg", (-1.5, -4.4, 1.5), (-6.4, -2.7, 1.25), (), 24, **day)),
    wide=lambda: (person(SEAT, 0, "sit"), person((-.1, -4.0, 0), 0, "stand", "cloth_plum"), shoot(OUT / "kantor_wide.jpg", (3.3, -4.6, 2.2), (-1.6, 2.6, .85), (), 22, **day)),
    meeting=lambda: (person((TX - .78, TY + .66, .34), E, "sit"), person((6.45, 1.75, 0), WST, "stand", "cloth_plum"), shoot(OUT / "kantor_meeting.jpg", (4.05, 4.65, 1.6), (6.0, 2.1, .95), (), 23, **day)),
    pantry=lambda: (person((6.05, -2.80, 0), E), shoot(OUT / "kantor_pantry.jpg", (3.7, -.4, 1.6), (6.2, -3.1, .95), (), 25, **day)),
    board=lambda: (person((.95, -4.35, 0), N, "stand", "cloth_plum"), shoot(OUT / "kantor_board.jpg", (1.0, -1.95, 1.4), (.9, -5, 1.15), ("desk_12", "chair_12"), 24, **day)),
    top=lambda: (person(SEAT, 0, "sit"), shoot(OUT / "kantor_top.jpg", (-1.5, -17, 25), (0, -.2, 0), ("ceiling", "ceiling_lights", "wall_s", "whiteboard"), 35, **day)),
)
want = [a for a in shots_wanted() if a in SHOTS or a == "none"] or list(SHOTS)
for k in want:
    if k == "none":
        break
    for o in [o for o in bpy.context.scene.objects if o.get("pv_keep")]:
        bpy.data.objects.remove(o)
    SHOTS[k]()
