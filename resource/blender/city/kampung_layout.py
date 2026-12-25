"""Susunan kampung: menulis layout_kampung.json, kampung_ground.json, dan kampung_cameras.json."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kampung_land as L  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "glb" / "city"
PI = float(np.pi)
out = []


def add(asset, x, z, ry=0.0, s=1.0, y=None, sink=0.0):
    if y is None:
        y = float(L.bare(x, z)) - sink
    out.append(dict(asset=f"kampung_{asset}", pos=[round(float(x), 3), round(float(y), 3), round(float(z), 3)],
                    rotY=round(float(ry), 3), scale=round(float(s), 3)))


for a in ("terrain", "roads", "water", "rice", "cover", "forest", "backdrop", "powerline"):
    add(a, 0, 0, y=0)
for a, x, z, ry, *_ in L.PLOTS:
    # Bangunan dibuat dengan tanah di -0,2; yang di lereng ikut naik.
    add(a[8:], x, z, ry, y=float(L.bare(x, z)) + .2 if a != "kampung_house_jaya" else 0)
add("saung", *L.SAUNG, PI + .25, y=L.WATER[1] + .22)
add("bridge", L.BRIDGE_X, L.BRIDGE_Z, 0, y=L.DECK)
for i, (x, z) in enumerate(L.POLES):
    add("pole", x, z, PI / 2 * 0)

# Halaman Jaya dan tetangga.
for x in (-2.35, -4.35, -6.35, 2.35, 4.35, 6.35):
    add("fence", x, 11.35, 0)
for z in (10.35, 8.35, 6.35):
    add("fence", 7.4, z, PI / 2)
for x in (15.6, 17.6, 21.6, 23.6):
    add("fence", x, 11.6, .03)
for x in (28.5, 34.5, 36.5):
    add("fence", x, 12.0, .05)
for x in (-19.3, -21.3, -23.3):
    add("fence", x, 9.6, -.03)
add("well", 6.9, -2.2, .4)
add("clothesline", -7.6, 1.6, PI / 2 - .1)
add("coop", -7.2, -3.6, .5)
add("hen", -6.0, -1.6, .8)
add("hen", -3.9, 7.4, -1.1)
add("hen", -3.2, 8.3, 2.2, .9)
add("rooster", 4.6, 7.0, -2.1)
add("hen", 20.2, 7.6, 1.1)
add("haystack", 14.6, float(L.river_z(14.6)) - 6.1, 0, 1.05)
add("haystack", 17.4, float(L.river_z(17.4)) - 6.6, 1, .85)
add("haystack", 25.0, -9.4, 2, .9)
add("scarecrow", 1.6, 25.3, PI + .2, y=L.WATER[1] - .1)
add("scarecrow", -19.5, 31.0, PI - .3, y=L.WATER[2] - .1)
add("scarecrow", 22.5, 36.2, PI + .4, y=L.WATER[3] - .1)
add("clothesline", 23.7, 3.4, PI / 2 + .1)
add("coop", -23.2, -4.2, .2)

add("tree_shade", -14.4, 9.7, .4, .95, sink=.05)
add("tree_shade", 38.5, 9.0, 2.2, .9, sink=.05)
add("tree_shade", 4.2, -13.6, 1.2, .85, sink=.05)
add("tree_mango", 5.6, 8.4, 0, .92)
add("tree_mango", -24.2, 5.2, 2)
add("tree_mango", 24.2, 6.8, 1, .95)
add("tree_mango", 13.2, 1.2, 3, .9)
for x, z, r, s, k in ((-7.9, 5.9, 2.6, 1, "a"), (-9.8, -8.0, .5, 1.05, "a"), (8.8, -6.6, 4.0, 1, "b"), (13.0, -4.4, 1.0, 1.08, "a"),
                      (25.6, 1.2, 5.2, 1, "a"), (-25.6, -7.4, 3.0, 1.1, "a"), (-36.2, 8.6, 3.6, 1, "a"), (-34.6, -8.0, 1.4, 1, "b"),
                      (36.8, -8.6, .2, 1.05, "a"), (20.2, -11.8, 2.2, .95, "b"), (-14.6, -13.0, 4.6, 1, "b"), (4.6, -24.0, 1, 1.1, "a"),
                      (-13.5, -25.6, 2, 1.1, "a"), (18.4, -24.8, 3.4, 1.05, "a"), (34.6, -24.6, 5, 1, "a")):
    # Di belakang rumah cukup versi hemat.
    add(f"palm_{k}" if z > -9 else "palm_far", x, z, r, s, sink=.03)
for x, o, r, s, k in ((-20, -4.6, 1.2, 1, "a"), (-17.4, -5.2, 3.9, .9, "b"), (24.6, -5.0, 5.0, 1.05, "a"), (-6.8, 4.9, .4, 1, "a"),
                      (16.6, 4.7, 2.0, 1, "a"), (19.0, 5.2, 4.4, .9, "b"), (-32, 4.8, 2.7, 1.1, "a")):
    add(f"palm_{k}" if o < 0 else "palm_far", x, float(L.river_z(x)) + o, r, s, sink=.05)
for x, z, r, s in ((-6.6, -7.4, 0, 1.05), (-8.6, -5.9, 2, .9), (5.8, -7.4, 1, 1), (12.2, -7.6, 3, 1), (-11.0, -3.6, 4, 1.05), (-22.2, -9.0, 1, 1),
                   (25.0, -5.4, 2, 1.05), (35.8, -4.6, 0, 1), (-25.4, 1.6, 5, 1), (-13.4, -15.8, 2.6, 1), (3.4, -18.4, .8, 1), 
                   ):
    add("banana", x, z, r, s)
for x, z, r, s in ((-36.0, -2.5, 0, 1), ):
    add("bamboo", x, z, r, s)
for x, o, r, s in ((-26, -5.0, 1, .95), (30.5, -5.2, 2.5, .95), (-13.5, 4.9, 4, .9)):
    add("bamboo", x, float(L.river_z(x)) + o, r, s)

rng = np.random.default_rng(17)
busy = [(e["pos"][0], e["pos"][2]) for e in out if e["asset"].split("_")[1] in ("tree", "palm", "banana", "bamboo", "well", "coop", "clothesline", "haystack")]


def free(x, z, gap):
    if L.in_plot(x, z, .55) or abs(z - float(L.road_z(x))) < 2.5 or abs(z + 9.6 + .8 * np.sin(x / 6)) < 1.7 or bool(L.on_path(x, z, 1.9)):
        return False
    return all((x - a) ** 2 + (z - c) ** 2 > gap ** 2 for a, c in busy)


# Perdu mengisi celah antarrumah dan pinggir halaman, sisanya dibiarkan lapang.
n = 0
for _ in range(3000):
    x, z = rng.uniform(-38, 38), rng.uniform(-25, 11.4)
    yard = min(((x - px) / 5) ** 2 + ((z - pz) / 4.6) ** 2 for px, pz in ((0, 8.2), (-16, 7), (18.5, 7), (31.5, 7.4), (-30, 9), (6.9, -1.5), (-7, -2.6)))
    if yard < 1 or not free(x, z, 1.9):
        continue
    add(["shrub", "shrub_flower", "shrub", "taro"][n % 4], x, z, rng.uniform(0, 6.28), rng.uniform(.7, 1.2), sink=.04)
    busy.append((x, z))
    n += 1
    if n > 54:
        break
for x, z, k in ((-5.2, 6.6, "shrub_flower"), (5.2, 6.0, "shrub_flower"), (-6.6, 10.4, "shrub"), (6.6, 10.5, "shrub_flower"), (-5.3, 3.0, "taro"),
                (5.35, 2.2, "shrub"), (-1.9, 10.6, "shrub_flower"), (2.0, 10.6, "shrub")):
    add(k, x, z, x * 2, .72, sink=.03)
# Tepi sungai: batu, alang-alang, talas.
for i in range(64):
    x = -37 + i * 1.18 + rng.uniform(-.4, .4)
    s = 1 if i % 2 else -1
    if abs(x - L.BRIDGE_X) < 1.9:
        continue
    k = ["rock_a", "reeds", "rock_b", "reeds", "taro"][i % 5]
    o = s * (rng.uniform(2.3, 2.75) if "rock" in k else rng.uniform(3.0, 3.5))
    add(k, x, float(L.river_z(x)) + o, rng.uniform(0, 6.28), rng.uniform(.75, 1.25), sink=.08 if "rock" in k else .03)
for x, o, s in ((-8, .4, 1.1), (-3.5, -1.0, .9), (.2, .9, .7), (7.2, -.6, 1.2), (9.0, 1.0, .8), (15, .2, 1.1), (-15, -.4, 1.2), (23, .5, 1), (-24, .3, 1.1)):
    # Batu di tengah arus: separuhnya di atas air.
    add("rock_a" if s > .85 else "rock_b", x, float(L.river_z(x)) + o, x, s, y=L.RIVER_WATER - .08)
for x, z in ((-8.4, 18.4), (-1.6, 18.2), (4, 17.9), (16, 18.9), (24.6, 19.2), (-17, 17.4), (-27, 17.0)):
    add("taro", x, float(L.road_z(x)) + 3.95, x, .7, sink=.03)

CAMS = dict(
    terrace=dict(eye=[1.2, 1.65, 2.75], target=[-1.3, -.2, 22], fov=54, people=[[-1.0, 0, 4.6]]),
    terrace_front=dict(eye=[1.6, 1.5, 11.0], target=[-.5, 1.35, 0], fov=48, people=[[0, 0, 4.2], [1.2, 0, 4.5]]),
    living=dict(eye=[.45, 1.7, 1.5], target=[-2.6, .85, -.1], fov=68, people=[[-2.2, 0, -.2]]),
    ibu_videocall=dict(eye=[-2.35, 1.45, 1.55], target=[-2.35, 1.35, -1], fov=48, people=[[-2.35, 0, -.3]]),
    kitchen=dict(eye=[.5, 1.7, -1.4], target=[-2.6, .7, -3.8], fov=66, people=[[-2.4, 0, -3.1]]),
    yard_to_fields=dict(eye=[2.8, 2.4, 6.4], target=[-3.0, -1.2, 32], fov=52, people=[[-.6, 10], [-4.9, 17.6]]),
    village_road=dict(eye=[14.5, 1.7, 14.2], target=[-12, 1.2, 12.0], fov=50, people=[[6.5, 13.6], [-1, 13.0]]),
    sawah_path=dict(eye=[-3.4, .7, 18.6], target=[-1.6, -2.0, 40], fov=52, people=[[-4.2, 24.5]]),
    saung=dict(eye=[2.4, .3, 21.6], target=[9.4, -.4, 28.2], fov=50, people=[]),
    bridge=dict(eye=[-3.4, -1.9, 48.6], target=[4.0, -2.9, 56.5], fov=54, people=[[3.0, L.DECK, 54.4]]),
    home_from_path=dict(eye=[-1.5, .2, 33], target=[0, 1.0, 0], fov=46, people=[[-4.4, 21]]),
    living_tv=dict(eye=[-3.3, 1.55, 2.1], target=[.6, .75, -.3], fov=66, people=[]),
    warung=dict(eye=[8.2, 1.6, 16.4], target=[11.3, 1.1, 8.4], fov=52, people=[[12.6, 11.2]]),
    backyard=dict(eye=[12.0, 2.6, 5.0], target=[4.0, .4, -6.5], fov=56, people=[[5.8, -.6]]),
    musala=dict(eye=[-24.5, 1.8, 15.2], target=[-30, 2.2, 2], fov=54, people=[[-28.4, 9.4]]),
    river=dict(eye=[12.5, -1.2, 49.0], target=[-8, -4.2, 53.5], fov=52, people=[[3, L.DECK, 55]]),
    toward_east=dict(eye=[-14, 2.2, 13.2], target=[14, .8, 14.5], fov=54, people=[[-6, 13.4]]),
    wide=dict(eye=[-15, 15, -15], target=[6, -4, 34], fov=56, people=[[-4.9, 17.6]]),
    wide_back=dict(eye=[16, 8.5, 46], target=[-3, .5, -4], fov=52, people=[[-4.4, 21]]),
)

if __name__ == "__main__":
    (OUT / "layout_kampung.json").write_text("[\n" + ",\n".join(json.dumps(e) for e in out) + "\n]\n")
    (OUT / "kampung_cameras.json").write_text(json.dumps(CAMS, indent=1))
    x, z = np.arange(-40, 40.1, 1), np.arange(-26, 66.1, 1)
    H = L.ground(*np.meshgrid(x, z))
    pts = lambda zs, hs, zz: [[round(float(L.path_x(q)), 2), round(float(np.interp(q, zs, hs)), 3), round(float(q), 2)] for q in zz]
    xs = np.arange(-60, 61, 3)
    zz = L.road_z(xs)
    ground = dict(
        note="height[iz][ix], x = x0 + ix*step, z = z0 + iz*step, bilinear. Jalur punya y sendiri yang lebih teliti dari petak tinggi.",
        x0=-40, z0=-26, step=1, nx=len(x), nz=len(z), height=[[round(float(v), 3) for v in r] for r in H],
        paths=dict(sawah=pts(*L.NEAR_PATH, np.arange(15.2, L.BRIDGE_Z - 3.6, 1)),
                   bridge=[[L.BRIDGE_X, round(L.DECK, 3), round(L.BRIDGE_Z + o, 2)] for o in (-3.9, 0, 3.9)],
                   far=pts(*L.FAR_PATH, np.arange(L.BRIDGE_Z + 3.7, 106, 2)),
                   road=[[float(a), round(float(L.ground(a, b)), 3), round(float(b), 2)] for a, b in zip(xs, zz)],
                   yard=[[-.4, 0, 5.2], [-.3, -.1, 5.6], [-.2, round(float(L.ground(-.2, 8)), 3), 8], [0, round(float(L.ground(0, 11.3)), 3), 11.3],
                         [-1, round(float(L.ground(-1, float(L.road_z(-1)))), 3), round(float(L.road_z(-1)), 2)]]))
    (OUT / "kampung_ground.json").write_text(json.dumps(ground))
    from collections import Counter
    print(len(out), Counter(e["asset"] for e in out))
