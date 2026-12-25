"""Susun Jakarta jadi resource/glb/city/layout.json. Jalankan dengan Python biasa.

Sumbu glTF, meter, rotY radian (putar melawan jarum jam dilihat dari atas, sama
dengan three.js). `tag` cuma penanda: main, ground, back, sky, prop, traffic, set.
Semua acaknya pakai seed tetap, jadi hasilnya selalu sama.
"""
import json
import math
import random
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "glb" / "city"
src = (HERE / "jakarta_houses.py").read_text()
WIDTH = {m[0]: float(m[1]) for m in re.findall(r"(\w+)=([\d.]+)", src[src.index("WIDTH = dict("):src.index("def body")])}
PI = math.pi
rng = random.Random(41)
items = []


def put(asset, x, z, rot=0.0, y=0.0, scale=1, tag="main"):
    e = {"asset": asset, "pos": [round(x, 3), round(y, 3), round(z, 3)], "rotY": round(rot, 4), "scale": scale, "tag": tag}
    items.append(e)
    return e


# ---------------------------------------------------------------- gang

put("ground_base", 0, 0, tag="ground")
put("gang_ground", 0, 0, tag="ground")
put("field", 34, 0, tag="ground")
put("kos_endang", 0, -6.6)
put("warung_interior", -3.3, -3.6, y=.02, tag="set")


def row(side, x, names):
    """Deretkan rumah dari kiri ke kanan. None = cabang gang 1,4 m."""
    for n in names:
        if n is None:
            put("gang_branch", x + .7, side * 1.6, 0 if side > 0 else PI, tag="ground")
            x += 1.4
        else:
            w = WIDTH[n]
            depth = 5.6
            put(n, x + w / 2, side * depth, PI if side > 0 else 0)
            x += w
    return x


print("utara kiri selesai di", row(-1, -20, ["house_betawi", "house_narrow", None, "house_rose"]))
print("utara kanan", row(-1, 6.02, ["house_mint", "house_peach", None, "house_unfinished", "musala"]))
print("selatan", row(1, -20, ["house_blue", "house_bengkel", "house_cream", "shop_laundry", None, "house_corner", "house_moss", "house_mustard",
                              None, "house_twin", "house_zinc", "kiosk_pulsa"]))
put("pos_ronda", 26, 5.5, PI)

# ---------------------------------------------------------------- jalan raya

RX = -37
for i in range(-6, 7):
    put("road_crossing" if i == 0 else "road_main", RX, i * 30, tag="ground")
    put("flyover", -60, i * 30, tag="back")
put("halte", -43.05, 13.5, PI / 2)
put("gantry", RX, -48, 0, tag="back")
put("gantry", RX, 52, PI, tag="back")
RW = {"ruko_a": 13.5, "ruko_b": 10, "ruko_c": 6, "minimarket": 12}


def shops(x, rot, z, names, sign):
    for i, n in enumerate(names):
        w = RW[n]
        put(n, x, z + sign * w / 2, rot, tag="main" if i < 2 else "back")
        z += sign * (w + (.05 if i % 3 else .9))


seq = ["ruko_c", "ruko_a", "ruko_b", "ruko_a", "ruko_c", "ruko_b", "ruko_a", "ruko_b", "ruko_a", "ruko_c", "ruko_a", "ruko_b", "ruko_a"]
# Timur menghadap -X, barat menghadap +X. Mulut gang diapit mural dan ruko panjang.
shops(-25, -PI / 2, -1.62, ["ruko_b"] + seq, -1)
shops(-25, -PI / 2, 1.62, ["ruko_a"] + seq[2:] + ["ruko_c"], 1)
put("minimarket", -48.7, 1.0, PI / 2)
shops(-49, PI / 2, -6.4, seq + ["ruko_a"], -1)
shops(-49, PI / 2, 7.3, seq[2:] + ["ruko_a", "ruko_b"], 1)

# ---------------------------------------------------------------- menara
# Beberapa ditaruh tangan supaya bidikan utama punya komposisi, sisanya diacak.

towers = []


def tower(asset, x, z, rot=0.0, s=1.0):
    towers.append((x, z))
    put(asset, x, z, rot, scale=round(s, 3), tag="sky")


for t in [("tower_e", -10, -158, .2, .9), ("tower_monas", 30, -150, 0, .92), ("tower_b", -44, -128, 0, .9), ("tower_d", 6, -205, -.15, 1.25),
          ("tower_c", 58, -118, .3, .85), ("tower_j", -26, -200, .1, 1.05), ("tower_a", 78, -146, -.35, 1.05), ("tower_h", -72, -140, .2, 1.05),
          ("tower_k", 48, -196, .4, 1.15), ("tower_i", 10, -112, .1, .55), ("tower_f", 88, -84, .2, .9), ("tower_g", -96, -96, .4, 1.0),
          ("tower_site", 108, -118, .5, .95), ("tower_d", -110, -168, .3, 1.05),
          # ujung gang ke arah lapangan (+X)
          ("tower_b", 118, -6, 0, .9), ("tower_e", 152, 22, -1.4, 1.0), ("tower_g", 168, -30, 1.2, 1.0), ("tower_h", 126, 46, .3, .85), ("tower_a", 196, 2, 1.5, 1.1),
          # seberang jalan raya (-X)
          ("tower_c", -112, 8, 1.5, 1.0), ("tower_k", -140, -28, .3, 1.05), ("tower_j", -150, 34, 1.6, 1.0), ("tower_f", -104, 52, .2, .9), ("tower_monas", -188, 4, 0, 1.0),
          # selatan
          ("tower_i", -14, 104, PI, .8), ("tower_a", 28, 142, PI, .95), ("tower_h", 22, 190, .2, 1.05), ("tower_e", 70, 118, 2.8, .9), ("tower_b", -24, 168, 0, 1.0)]:
    tower(*t)
kinds = ["tower_a", "tower_b", "tower_c", "tower_d", "tower_e", "tower_f", "tower_g", "tower_h", "tower_i", "tower_j", "tower_k", "tower_site"]
tries = 0
while len(towers) < 74 and tries < 4000:
    tries += 1
    ang = rng.uniform(0, 2 * PI)
    rad = rng.uniform(125, 262)
    x, z = rad * math.cos(ang), rad * math.sin(ang)
    if z > 40 and rng.random() < .5:
        continue
    if -74 < x < -14 or any(math.hypot(x - a, z - b) < 37 for a, b in towers):
        continue
    tower(kinds[tries % len(kinds)], x, z, rng.uniform(-.5, .5) + (0 if z < 0 else PI), rng.uniform(.85, 1.25))
# Ujung jalan raya ditutup gedung supaya aspalnya tidak putus ke langit.
for z, r in ((-212, 0), (212, PI)):
    tower("tower_d", -44, z, r, 1.1)
    tower("tower_i", -80, z * .93, r, 1.1)
    put("mid_office", -40, z * .905, r, scale=1.4, tag="sky")

# ---------------------------------------------------------------- lautan atap

CW, CD = 25.4, 17.6
mids = ["mid_kos", "mid_apartment", "mid_rusun", "mid_office"]
clusters = ["roofs_a", "roofs_c", "roofs_b", "roofs_d"]
n_back = 0


def fill(cx, cz, i, j):
    """Satu petak 24 x 16 m: gugusan atap, kadang gedung sedang atau pohon."""
    global n_back
    d = math.hypot(cx, cz)
    if any(math.hypot(cx - a, cz - b) < 25 for a, b in towers) or d > 175:
        return
    h = (i * 7 + j * 13) % 11
    flip = PI if (i + j) % 2 else 0
    if d > 118 and h % 2:
        return
    if d > 48 and h in (2, 7):
        put(mids[(i * 3 + j) % 4], cx, cz, flip if cz < 0 else flip, tag="back")
        put("trees_far", cx, cz + 8.0, 0, tag="back")
    elif d > 30 and h == 5:
        put("trees_far", cx - 5, cz - 3, .3, tag="back")
        put("trees_far", cx + 5, cz + 3, 2.6, scale=1.2, tag="back")
    else:
        put(clusters[(i + j * 2) % 4], cx, cz, flip, tag="back")
    n_back += 1


for j in range(9):
    for i in range(-1, 7):
        cx = -7 + i * CW + (j % 2) * 3.5
        if cx - 12 < -19.4:
            cx = -7
            if i < 0:
                continue
        fill(cx, -22 - j * CD, i, j)
        fill(cx, 22 + j * CD, i, j + 3)
for j in range(-1, 2):          # timur, di balik tembok lapangan
    for i in range(5):
        fill(53 + i * CW, j * CD - 1, i + 5, j + 5)
for j in range(-9, 10):         # barat, di balik jalan layang
    for i in range(4):
        fill(-79 - i * CW, j * CD, i, j + 9)

# ---------------------------------------------------------------- properti
# Jalur jalan kaki |z| < 0,9 harus kosong; semua benda nempel ke tepi.


def prop(asset, x, z, rot=0.0, y=0.0, scale=1, tag="prop"):
    return put(asset, x, z, rot, y, scale, tag)


N, S = -1, 1
prop("portal_gang", -30.6, 0, -PI / 2)
prop("papan_pengumuman", -27.2, -1.38, 0)
prop("rambu_jalan", -30.9, 2.9, -PI / 2)

# Tiang di sisi selatan, tepat di batas antar rumah, lalu kabelnya dibentangkan.
poles = [-29.2, -20.1, -11.4, -2.35, 6.8, 12.1, 18.8, 27.6]
for x in poles:
    prop("tiang_listrik", x, 1.42, 0)
for a, b in zip(poles, poles[1:]):
    prop("kabel_kusut", (a + b) / 2, 1.36, 0, y=5.75, scale=[round((b - a) / 8.04, 3), .8, 1])
for a, b, z0, z1, y in ((-20.1, -13.8, 1.4, -1.9, 5.5), (-2.35, -6.0, 1.4, -1.7, 5.4), (6.8, 6.1, 1.4, -1.7, 5.6), (18.8, 15.9, 1.4, -1.9, 5.3)):
    dx, dz = b - a, z1 - z0
    prop("kabel_kusut", (a + b) / 2, (z0 + z1) / 2, math.atan2(-dz, dx), y=y, scale=[round(math.hypot(dx, dz) / 8.04, 3), .45, 1])

# Utara, dari mulut gang ke ujung.
prop("motor_b", -24.4, -1.28, PI / 2 + .06)
prop("motor_a", -22.4, -1.28, PI / 2 - .05)
prop("tong_sampah", -25.9, -1.34, .1)
prop("pot_a", -20.4, -1.36, .4, scale=.85)
prop("pot_b", -19.6, -1.42, .8)
prop("kandang_burung", -18.0, -2.2, 0, y=2.25)
prop("pot_c", -14.9, -1.4, 0)
prop("kucing_a", -15.6, -2.1, .5, y=.34)
prop("sepeda", -12.9, -1.33, PI / 2)
prop("pot_b", -14.0, -1.42, 1.4)
prop("galon", -11.0, -1.4, .3)
prop("pot_b", -9.25, -1.42, .3)
prop("pot_c", -7.3, -1.42, PI)
prop("sandal_pasang", -8.7, -1.75, .3, y=.1)
# Depan warung dan kos.
prop("bangku_panjang", -5.05, -1.33, 0)
prop("kursi_plastik", -1.12, -1.32, .2)
prop("tabung_gas", -.62, -1.36, .2)
prop("galon", -.28, -1.4, .9)
prop("galon", -.1, -1.75, .2, y=.1)
prop("motor_b", 1.35, -2.42, PI / 2 + .04, y=.1)
prop("pot_a", 3.15, -1.9, 1.1, y=.1, scale=.7)
prop("sandal_pasang", 4.1, -1.8, .2, y=.06)
prop("sandal_pasang", 4.35, -1.78, -.3, y=.06)
prop("sapu", 5.72, -1.78, .2, y=.06)
prop("ember", 5.55, -1.42, .4)
prop("pot_b", 6.3, -1.42, .4)
prop("pot_a", 6.9, -1.38, 2.0, scale=.8)
prop("pot_c", 9.7, -2.0, 0, y=.1)
prop("sandal_pasang", 7.6, -2.55, .2, y=.1)
prop("pot_gantung", 9.0, -1.86, 0, y=2.36)
prop("kucing_b", 12.4, -1.36, .4)
prop("sepeda", 13.9, -1.3, PI / 2 + .05)
prop("pot_b", 15.0, -1.42, 0)
prop("pot_b", 16.8, -1.42, 2)
prop("pot_a", 20.8, -1.38, .7, scale=.8)
prop("sapu", 17.0, -1.75, 0, y=.1)
prop("sandal_pasang", 23.4, -1.45, .1)
prop("sandal_pasang", 23.9, -1.42, -.2)
prop("sandal_pasang", 25.0, -1.45, .4)
prop("semak", 27.95, -2.3, .4)

# Selatan.
prop("pot_a", -27.6, 1.38, 0, scale=.85)
prop("motor_ojol", -25.8, 1.28, -PI / 2)
prop("kursi_plastik", -24.3, 1.32, PI + .3)
prop("pot_b", -23.0, 1.42, 1)
prop("pot_c", -22.0, 1.42, 0)
prop("tong_sampah", -20.6, 1.34, PI)
prop("pot_b", -15.4, 1.4, .8)
prop("motor_a", -13.6, 1.27, -PI / 2 + .05)
prop("ember", -12.1, 1.42, .4)
prop("pot_b", -10.9, 1.42, .4)
prop("pot_a", -8.9, 1.4, .1, scale=.8)
prop("bangku_panjang", -5.35, 1.36, PI)
prop("ember", -6.55, 1.4, 1)
prop("ayam", -2.9, 2.6, .8)
prop("pot_b", -3.2, 3.4, .8)
prop("motor_b", .6, 1.27, -PI / 2 - .04)
prop("pot_a", 2.2, 1.4, .1, scale=.8)
prop("pot_c", -1.2, 1.44, PI)
prop("pot_b", 3.4, 1.9, .1, y=.1)
prop("kucing_a", 4.9, 2.36, PI, y=.4)
prop("sandal_pasang", 3.7, 2.3, PI, y=.1)
prop("pot_a", 7.4, 1.95, .5, y=.1, scale=.8)
prop("sepeda", 10.4, 1.32, PI / 2)
prop("galon", 11.72, 1.42, 0)
prop("tabung_gas", 13.1, 1.85, 0, y=.1)
prop("pot_b", 14.5, 1.85, 0, y=.1)
prop("pot_c", 16.9, 1.8, PI, y=.1)
prop("kandang_burung", 15.7, 1.72, 0, y=2.3)
prop("motor_a", 20.3, 1.27, PI / 2)
prop("tong_sampah", 22.0, 1.36, PI)
prop("kursi_plastik", 24.3, 1.28, PI - .4)
prop("pot_a", 27.75, 2.3, 0, scale=.9)

# Cabang gang: kelihatan sekilas, tapi harus ada isinya.
for bx, s in ((-10.1, N), (15.92, N), (-3.1, S), (12.1, S)):
    prop("pot_b", bx + .45, s * 3.1, .4)
    prop("ember", bx + .42, s * 5.4, 1)
    prop("pot_c", bx + .5, s * 7.6, PI / 2)
    prop("tong_sampah", bx + .32, s * 11.6, PI / 2, scale=.8)

# Rooftop dan balkon kos.
R = 8.6
prop("kursi_plastik", .9, -7.4, .5, y=R)
prop("kursi_plastik", 1.75, -7.15, -.6, y=R)
prop("pot_a", 3.0, -10.6, .3, y=R, scale=.9)
prop("pot_b", -5.4, -9.5, .3, y=R)
prop("pot_b", -5.45, -8.9, 1.3, y=R)
prop("pot_a", -5.3, -10.4, 1.3, y=R, scale=.8)
prop("pot_c", 2.6, -2.2, 0, y=R)
prop("galon", 1.4, -2.1, 0, y=R)
prop("ember", -3.9, -2.6, 0, y=R)
prop("kucing_b", -.6, -10.95, .3, y=R + .42)
prop("kandang_burung", 2.0, -1.95, 0, y=5.8 + 2.35)
prop("pot_gantung", -4.4, -1.95, 0, y=8.38)
prop("pot_b", 3.1, -1.95, .3, y=3.0)
prop("sapu", 3.42, -2.85, 0, y=5.8)
prop("galon", -1.3, -2.95, 0, y=3.0)
prop("sandal_pasang", -1.75, -2.45, .2, y=3.0)
prop("sandal_pasang", 1.1, -2.45, -.2, y=3.0)
prop("sandal_pasang", -2.4, -2.45, .1, y=5.8)

# Lapangan ujung gang.
prop("pohon_mangga", 30.2, -6.6, .4, scale=1.15)
prop("pohon_ketapang", 37.7, 7.0, 1.0, scale=1.15)
prop("pohon_ketapang", 38.0, -6.9, 2.0)
prop("pisang", 30.0, 7.3, .5)
prop("gerobak_bakso", 29.2, 3.6, -PI / 2 - .25, scale=1)
prop("kursi_plastik", 30.0, 5.0, -1.8)
prop("ayam", 31.6, 5.9, 1.9)
prop("ayam", 32.4, 6.6, -.6, scale=.92)
prop("lampu_jalan", 29.1, -3.2, PI / 2)
prop("tong_sampah", 38.9, 3.0, -PI / 2)
prop("semak", 39.0, -2.6, -PI / 2)
prop("semak", 39.0, 4.6, 1.4)
prop("layangan", 37.6, 5.5, .6, y=4.7)

# Jalan raya: trotoar dan lalu lintas. Kiri jalan, jadi lajur timur menuju +Z.
for i, z in enumerate((-66, -44, -22, -7.6, 21, 43, 65)):
    prop("lampu_jalan", -31.6, z, -PI / 2, scale=1.25)
    # Sisi barat digeser supaya tidak menutupi papan SERBA DEKAT.
    prop("lampu_jalan", -42.4, z + (17.2 if z == -7.6 else 15.4 if z == -22 else 9), PI / 2, scale=1.25)
for z in (-34, -18.5, 17.5, 33, 50):
    prop("pohon_ketapang", -31.2, z, z, scale=.8)
    prop("pohon_ketapang", -42.9, z - 4.4 if z != 17.5 else 18.4, z * 2, scale=.8)
prop("gerobak_gorengan", -31.4, 7.4, -PI / 2)
prop("bangku_panjang", -30.7, 9.6, -PI / 2)
prop("gerobak_bakso", -42.6, -9.0, PI / 2)
prop("motor_ojol", -31.9, 4.3, -PI / 2 + .4)
prop("motor_ojol", -31.9, 5.55, -PI / 2 + .35)
prop("motor_a", -43.0, 4.6, PI / 2 + .3)
prop("motor_b", -43.0, 5.6, PI / 2 + .35)
prop("tong_sampah", -43.3, -4.2, PI / 2)
prop("rambu_jalan", -31.4, -4.2, PI)
prop("semak", -43.4, 22, PI / 2)
Y = -.12
for a, lane, z in (("mobil", 1.3, -24), ("angkot", 3.75, 12.5), ("motor_a", 2.6, -4.4), ("mobil", 1.3, 24), ("bajaj", 3.7, -19), ("mobil", 3.7, -33), ("motor_ojol", 2.4, 18), ("mobil", 1.3, -52), ("angkot", 3.7, 41)):
    prop(a, RX + lane, z, 0, y=Y, tag="traffic")
for a, lane, z in (("bajaj", -3.75, 8.4), ("mobil", -1.3, 6.4), ("motor_ojol", -2.6, 3.4), ("angkot", -3.7, -14), ("mobil", -1.3, -25), ("motor_b", -2.5, 21), ("mobil", -3.7, 34), ("mobil", -1.3, 47), ("bajaj", -1.3, -40)):
    prop(a, RX + lane, z, PI, y=Y, tag="traffic")

CAMERAS = {
    "alley_mouth": {"eye": [-27.5, 1.35, .35], "target": [-2, 1.9, -.5], "lens": 28},
    "alley_mid": {"eye": [-10.5, 1.3, .7], "target": [6, 2.6, -1.2], "lens": 26},
    "alley_east": {"eye": [8.5, 1.4, .5], "target": [-14, 2.3, -.7], "lens": 28},
    "kos_front": {"eye": [-6.6, 1.35, 1.1], "target": [1.2, 4.1, -3.2], "lens": 18},
    "warung": {"eye": [-3.2, 1.35, 1.35], "target": [-3.2, 1.5, -3.6], "lens": 20},
    "rooftop": {"eye": [1.0, 10.15, -3.2], "target": [-2.2, 11.6, -30], "lens": 26},
    "balcony": {"eye": [2.6, 4.45, -1.95], "target": [-14, 2.6, 3.0], "lens": 24},
    "road": {"eye": [-33.2, 1.7, -14], "target": [-41, 3.6, 8], "lens": 24},
    "minimarket": {"eye": [-32.4, 1.6, 1.6], "target": [-48, 2.6, .6], "lens": 26},
    "field": {"eye": [28.6, 1.7, -7.6], "target": [37, 2.9, 4.5], "lens": 24},
    "wide": {"eye": [-34, 30, 40], "target": [4, 8, -28], "lens": 26},
}
(OUT / "layout.json").write_text("[\n" + ",\n".join(json.dumps(e) for e in items) + "\n]\n")
(OUT / "jakarta_cameras.json").write_text(json.dumps(CAMERAS, indent=1))
count = {}
for e in items:
    count[e["tag"]] = count.get(e["tag"], 0) + 1
print(len(items), "benda", count, "menara", len(towers))
