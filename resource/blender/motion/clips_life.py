"""Clip kehidupan sehari-hari: mengetik, tidur, ngobrol sambil duduk, salim, dan
gerakan kecil lain yang baru ketahuan kurang waktu adegannya dicoba di set asli.

Dipisah dari clips.py cuma supaya berkasnya tidak kepanjangan. Aturannya sama.
"""
import numpy as np

from clips import (CHANNELS, MAKERS, SIT, STAND, THIGH_L, THIGH_R, beat, between, clip, device, gait, grip, hand, mirror, nudge, pose, scroll,
                   seated, speech)
from solver import Clip, SIDES, SIGN, unit


def foot(pos, fwd, up, pole, toe=None, space="world"):
    """Pose kaki bebas. fwd = arah ujung kaki, up = arah punggung kaki, pole = arah lutut."""
    return {"space": space, "pos": pos, "fwd": fwd, "up": up, "toe": toe or fwd, "pole": pole}


def flip(k):
    """Cermin kiri-kanan buat kunci kaki."""
    space = k["space"][:-1] + {"L": "R", "R": "L"}[k["space"][-1]] if k["space"][-2:] in ("_L", "_R") else k["space"]
    return {**{n: (-v[0], v[1], v[2]) for n, v in k.items() if n != "space"}, "space": space}


# --- mengetik -------------------------------------------------------------

@clip
def typing(m):
    c = seated(m, "typing", 6.0, True, 2, 0.7)
    for k, v in {"hip.pitch": 7, "spine.pitch": 2, "chest.pitch": 3, "head.pitch": 9, "chest.yaw": -1, "head.yaw": -2,
                 "chest.roll": 1.2, "head.roll": -1.5}.items():
        c.add(k, v)
    # Pergelangan melayang tipis di atas papan ketik, jari menggantung ke tuts.
    left = hand("world", (0.112, -0.115, 0.652), (-0.30, -0.93, -0.22), (-0.10, 0.20, -0.97), (0.92, 0.30, -0.25))
    right = mirror(nudge(left, 0.004, -0.004))
    chin = hand("head", (-0.105, -0.205, 1.030), (0.50, -0.10, 0.86), (0.45, 0.80, 0.30), (-0.80, 0.0, -0.75))
    c.hands["L"] = [(0, left), (1.1, nudge(left, -0.010, -0.006)), (2.05, left), (3.9, nudge(left, 0.008, 0.004)), (5.4, left)]
    c.hands["R"] = [(0, right), (0.9, nudge(right, 0.012, -0.008)), (2.0, right), (2.35, right), (2.85, chin), (3.35, chin),
                    (3.85, right), (4.9, nudge(right, 0.004, -0.004)), (5.03, nudge(right, -0.040, -0.012, 0.012)),
                    (5.12, nudge(right, -0.040, -0.014, -0.004)), (5.45, right)]
    c.shape = {"L": [(0, "relax")], "R": [(0, "relax"), (2.35, "relax"), (2.8, "soft"), (3.35, "soft"), (3.8, "relax")]}
    c.drag = {s: c.drag[s] * 0 for s in SIDES}
    # Ketukan tidak rata: dua rentetan, jeda mikir, satu rentetan pendek, lalu Enter.
    rng = np.random.default_rng(7)
    strokes = {"L": [], "R": []}
    for a, b in ((0.12, 2.05), (3.95, 4.75)):
        t = a
        while t < b:
            strokes["L" if rng.random() < 0.5 else "R"].append(t)
            t += rng.uniform(0.09, 0.17) + (0.16 if rng.random() < 0.16 else 0)
    for s in SIDES:
        tap = {"i1": np.zeros(c.count), "f1": np.zeros(c.count)}
        for t in strokes[s]:
            tap["i1" if rng.random() < 0.45 else "f1"] += np.exp(-((c.t - t) / 0.038) ** 2)
        for k, v in tap.items():
            c.ch[f"hand_{s}.{k}_add"] = 17 * np.minimum(v, 1.0)
        c.add(f"ik_{s}.z", -0.004 * np.minimum(tap["i1"] + tap["f1"], 1))
    c.ch["hand_R.f1_add"] = c.ch["hand_R.f1_add"] + 20 * np.exp(-((c.t - 5.12) / 0.05) ** 2)
    # Mikir: badan mundur, mata lari dari layar, baru condong lagi.
    c.key("hip.pitch", [(0, 0), (2.2, 0), (2.9, -8), (3.4, -8), (3.95, 1), (5.0, 1), (5.3, -2), (5.8, 0)])
    c.key("chest.pitch", [(0, 0), (1.0, 1.5), (2.1, 0), (2.9, -3), (3.4, -2), (4.0, 2), (5.1, 2), (5.4, -1), (5.9, 0)])
    c.key("head.pitch", [(0, 0), (0.7, 3), (0.95, 3), (1.15, 0), (2.2, 0), (2.8, -9), (3.35, -7), (3.8, 3), (4.9, 0), (5.12, 4), (5.4, -2), (5.9, 0)])
    c.key("head.yaw", [(0, 0), (2.25, 0), (2.7, 13), (3.3, 11), (3.75, 0), (5.9, 0)])
    c.key("head.roll", [(0, 0), (2.3, 0), (2.9, -5), (3.4, -4), (3.9, 0), (5.9, 0)])
    c.noise("head.yaw", 1.2, 301, 2, 7).noise("head.pitch", 0.7, 302, 3, 8).noise("chest.roll", 0.5, 303)
    c.meta["accents"] = [2.3, 3.45, 5.12]
    c.meta["events"] = {"typing": [[0.1, 2.1], [3.9, 4.8]], "think": [2.7, 3.4], "enter": 5.12}
    c.meta["prop"] = {"table_height": 0.56, "keyboard": [0, -0.225, 0.58]}
    return c


# --- rebah ----------------------------------------------------------------
# Akar clip rebah = mark_lie_bed: titik panggul di permukaan kasur, depan = arah
# kaki. Waktu duduk di pinggir kasur akarnya di lantai, menghadap keluar kasur.
# Angka ini jarak antara keduanya, diambil dari kamar_jaya.
LIE_FROM_SIT = np.array([-0.20, 0.50, 0.34])


def spun(k, back):
    """Putar 90 derajat antara ruang kasur dan ruang duduk, cuma untuk kunci 'world'."""
    if k["space"] != "world":
        return k
    turn = (lambda v: np.array([v[1], -v[0], v[2]], float)) if not back else (lambda v: np.array([-v[1], v[0], v[2]], float))
    out = {n: turn(v) for n, v in k.items() if n not in ("space", "pos")}
    p = np.array(k["pos"], float)
    return {**out, "space": "world", "pos": turn(p - LIE_FROM_SIT) if back else turn(p) + LIE_FROM_SIT}


to_seat = lambda k: spun(k, False)
to_bed = lambda k: spun(k, True)

LIE = pose(hip__z=-0.372, hip__y=0.0, hip__pitch=-87, hip__roll=1.5, spine__pitch=2, chest__pitch=5, chest__roll=-1.0,
           head__pitch=23, head__yaw=-7, head__roll=3, head__steady=0)
LIE_FEET = {"L": foot((0.135, -0.415, 0.080), (0.42, -0.42, 0.80), (0.05, 0.85, 0.45), (0.35, 0, 1)),
            "R": foot((-0.120, -0.300, 0.078), (-0.16, -1, 0.02), (0, 0, 1), (-0.22, 0, 1))}
LIE_HANDS = {"L": hand("chest", (0.128, -0.186, 0.708), (-0.92, -0.26, -0.22), (-0.10, 1, 0.05), (0.9, 0.30, -0.3)),
             "R": hand("world", (-0.335, 0.115, 0.060), (-0.10, -0.98, -0.02), (0.55, 0, -0.80), (-0.8, 0.3, 0.12))}


def bed_meta(c, root):
    c.meta["root"] = root
    # Sumbu glTF, relatif ke akar duduk: tempat akar rebah waktu clip disambung.
    c.meta["bed"] = {"height": 0.34, "lie_root_from_sit_root": [-0.20, 0.34, -0.50], "lie_yaw_from_sit_deg": -90}


def lying(name, dur, breaths, m, base):
    c = Clip(name, dur, True, base)
    c.auto_height = False
    m.breathe(c, breaths, 1.15)
    c.drag = {s: c.drag[s] * 0 for s in SIDES}
    c.contacts = {"L": [], "R": []}
    bed_meta(c, "mark_lie_bed")
    return c


@clip
def lie_idle(m):
    c = lying("lie_idle", 9.0, 2, m, LIE)
    c.feet = {"L": [(0, LIE_FEET["L"])], "R": [(0, LIE_FEET["R"])]}
    # Lutut kanan condong keluar lalu balik, kaki kiri menggoyang ujungnya.
    lean = {**LIE_FEET["R"], "pole": (-0.50, 0, 1)}
    c.feet["R"] = [(0, LIE_FEET["R"]), (2.8, LIE_FEET["R"]), (4.0, lean), (6.6, lean), (7.8, LIE_FEET["R"])]
    wag = {**LIE_FEET["L"], "fwd": (0.56, -0.46, 0.68), "toe": (0.56, -0.46, 0.68)}
    c.feet["L"] = [(0, LIE_FEET["L"]), (4.6, LIE_FEET["L"]), (4.95, wag), (5.3, LIE_FEET["L"]), (5.7, wag), (6.1, LIE_FEET["L"])]
    c.hands = {s: [(0, LIE_HANDS[s])] for s in SIDES}
    c.shape = {"L": [(0, "rest")], "R": [(0, "relax")]}
    c.key("head.yaw", [(0, 0), (1.6, 0), (2.3, 13), (5.0, 12), (5.8, -3), (7.6, 0)])
    c.key("head.pitch", [(0, 0), (1.6, 0), (2.0, 1.5), (2.6, 0), (7.6, 0)])
    c.key("curl_L", [(0, 0), (6.4, 0), (6.6, -11), (6.8, 2), (7.0, -9), (7.2, 0), (8.8, 0)], 0.8)
    c.noise("curl_R", 4, 311)
    c.meta["accents"] = [1.6, 5.2, 7.4]
    c.meta["prop"] = {"pillow_center": [0, 0.87, 0.07]}
    return c


@clip
def lie_side(m):
    p = pose(hip__z=-0.350, hip__pitch=-88, hip__roll=-82, spine__pitch=8, chest__pitch=9, spine__roll=6, chest__roll=6,
             head__pitch=6, head__roll=11, head__steady=0, shoulder_L__fwd=12, shoulder_R__fwd=16)
    c = lying("lie_side", 9.0, 2, m, p)
    # Kaki atas dan lengan atas menumpang di guling, kaki bawah lurus santai.
    top = foot((-0.225, -0.290, 0.225), (-0.72, -0.66, -0.12), (-0.62, 0.72, 0.10), (-1, 0.25, 0.25))
    low = foot((-0.035, -0.385, 0.066), (-0.62, -0.78, 0.0), (-0.78, 0.62, 0.0), (-1, 0.1, 0))
    c.feet = {"L": [(0, top), (3.4, top), (4.8, {**top, "pos": (-0.232, -0.262, 0.226)}), (7.2, {**top, "pos": (-0.232, -0.262, 0.226)}), (8.5, top)],
              "R": [(0, low)]}
    hug = hand("world", (-0.285, 0.255, 0.238), (-0.70, -0.42, -0.50), (0.45, 0.10, -0.85), (-0.35, -0.55, 0.75))
    c.hands["L"] = [(0, hug), (3.6, hug), (4.6, nudge(hug, -0.012, 0.022)), (7.4, nudge(hug, -0.012, 0.022)), (8.6, hug)]
    c.hands["R"] = [(0, hand("world", (-0.275, 0.500, 0.060), (-0.55, 0.80, 0.05), (0.15, 0.25, 0.95), (-0.9, -0.5, 0.0)))]
    c.shape = {"L": [(0, "soft"), (3.7, "soft"), (4.2, "grip"), (5.0, "relax"), (7.5, "soft")], "R": [(0, "relax")]}
    # Menggeliat kecil membenamkan muka ke guling, terus tenang lagi.
    c.key("head.pitch", [(0, 0), (3.5, 0), (4.3, 7), (5.2, 5), (7.4, 4), (8.5, 0)])
    c.key("spine.pitch", [(0, 0), (3.5, 0), (4.6, 4), (7.4, 3), (8.6, 0)])
    c.key("hip.roll", [(0, 0), (3.5, 0), (4.7, -3), (7.4, -2.5), (8.7, 0)])
    c.meta["accents"] = [3.9]
    c.meta["prop"] = {"pillow_center": [0, 0.87, 0.07],
                      "bolster": {"center": [-0.285, 0.0, 0.09], "axis": [0, 1, 0], "length": 0.80, "radius": 0.10}}
    return c


def lie_channel(k):
    """Nilai pose rebah dilihat dari akar duduk."""
    v = LIE[k]
    return {"hip.x": LIE["hip.y"] + LIE_FROM_SIT[0], "hip.y": -LIE["hip.x"] + LIE_FROM_SIT[1], "hip.z": v + LIE_FROM_SIT[2],
            "hip.yaw": v - 90}.get(k, v)


def sit_channel(k):
    """Nilai pose duduk dilihat dari akar rebah."""
    p = np.array([SIT["hip.x"], SIT["hip.y"], SIT["hip.z"]]) - LIE_FROM_SIT
    return {"hip.x": -p[1], "hip.y": p[0], "hip.z": p[2], "hip.yaw": SIT["hip.yaw"] + 90}.get(k, SIT[k])


@clip
def lie_down(m):
    c = Clip("lie_down", 3.0, False, SIT)
    c.auto_height = False
    for k in CHANNELS:
        a, b = SIT[k], lie_channel(k)
        if a != b and not k.startswith("foot_") and k not in ("hip.pitch", "head.pitch", "spine.pitch", "chest.pitch"):
            between(c, k, a, b, [(0, 0), (0.35, 0), (1.9, 1), (3.0, 1)])
    # Badan rebah ke belakang sambil berputar; panggul terseret, bukan melayang.
    between(c, "hip.yaw", SIT["hip.yaw"], lie_channel("hip.yaw"), [(0, 0), (0.30, -0.01), (0.95, 0.42), (1.60, 0.97), (1.95, 1), (3.0, 1)])
    between(c, "hip.x", SIT["hip.x"], lie_channel("hip.x"), [(0, 0), (0.40, 0), (1.55, 0.9), (2.2, 1), (3.0, 1)])
    between(c, "hip.y", SIT["hip.y"], lie_channel("hip.y"), [(0, 0), (0.30, 0), (1.35, 0.85), (2.0, 1), (3.0, 1)])
    between(c, "hip.z", SIT["hip.z"], lie_channel("hip.z"), [(0, 0), (0.45, 0), (0.95, 1.25), (1.5, 1.1), (2.05, 1), (3.0, 1)])
    c["head.ref"][:] = c["hip.yaw"] - SIT["hip.yaw"]
    c["hip.pitch"][:] = c.curve([(0, SIT["hip.pitch"]), (0.28, -4), (0.85, -26), (1.35, -58), (1.85, -88.5), (2.1, -86.5), (3.0, LIE["hip.pitch"])])
    c["spine.pitch"][:] = c.curve([(0, SIT["spine.pitch"]), (0.8, 17), (1.4, 18), (1.95, 4), (3.0, LIE["spine.pitch"])])
    c["chest.pitch"][:] = c.curve([(0, SIT["chest.pitch"]), (0.8, 11), (1.4, 16), (2.0, 6), (3.0, LIE["chest.pitch"])])
    c["head.pitch"][:] = c.curve([(0, SIT["head.pitch"]), (0.35, 9), (0.9, 12), (1.5, 30), (1.9, 34), (2.22, 20), (2.45, 23.5), (3.0, LIE["head.pitch"])])
    c.key("head.yaw", [(0, 0), (0.08, 0), (0.42, 24), (0.95, 14), (1.6, 0), (3.0, 0)])
    c.key("chest.roll", [(0, 0), (0.3, 1), (0.95, 9), (1.5, 6), (2.0, 0), (3.0, 0)])
    # Kaki kanan naik duluan karena paling dekat ke ujung kasur, kiri menyusul.
    tuck = foot((0.105, -0.300, 0.330), (0.05, -0.92, 0.30), (0, 0.35, 0.92), (0.10, -0.9, 0.75), space="hips")
    for s, d in (("R", 0.0), ("L", 0.16)):
        k = tuck if s == "L" else flip(tuck)
        end = to_seat(LIE_FEET[s])
        above = {**end, "pos": np.array(end["pos"]) + np.array([0.0, 0.0, 0.075])}
        c.feet[s] = [(0, m.sit_feet[s]), (0.50 + d, m.sit_feet[s]), (1.05 + d, k), (1.62 + d, above), (1.98 + d, end), (3.0, end)]
        c.contacts[s] = [[0, round(0.50 + d, 3)]]
    # Tangan kiri menumpu di kasur, siku menekuk menurunkan badan, lalu ke perut.
    # Telapaknya berporos di tempat mengikuti badan yang berputar.
    prop = hand("world", (0.285, 0.265, 0.385), (0.25, -0.95, -0.05), (0, 0, -1), (0.55, 0.75, 0.1))
    turned = {**prop, "pos": (0.270, 0.300, 0.385), "fingers": (-0.70, -0.70, -0.05), "pole": (0.75, 0.45, 0.1)}
    drift = hand("chest", (0.225, -0.215, 0.760), (-0.50, -0.80, -0.10), (-0.25, 0.80, -0.25), (0.9, 0.3, -0.3))
    c.hands["L"] = [(0, THIGH_L), (0.10, THIGH_L), (0.50, prop), (0.70, prop), (1.08, turned), (1.62, drift), (2.25, LIE_HANDS["L"]), (3.0, LIE_HANDS["L"])]
    reach = hand("chest", (-0.270, -0.235, 0.740), (0.0, -0.85, -0.10), (0.55, 0.2, -0.75), (-0.8, 0.45, -0.3))
    end = to_seat(LIE_HANDS["R"])
    c.hands["R"] = [(0, THIGH_R), (0.45, THIGH_R), (1.05, reach), (1.55, reach), (2.05, end), (3.0, end)]
    c.shape = {"L": [(0, "rest"), (1.3, "rest"), (1.8, "soft"), (2.35, "rest"), (3.0, "rest")],
               "R": [(0, "rest"), (0.6, "rest"), (1.1, "soft"), (2.1, "relax"), (3.0, "relax")]}
    c.drag = {s: 0.25 * np.clip((c.t - 0.5) / 0.4, 0, 1) for s in SIDES}
    bed_meta(c, "sit")
    c.meta["events"] = {"legs_up": 0.55, "head_on_pillow": 2.0}
    return c


@clip
def get_up(m):
    c = Clip("get_up", 2.8, False, LIE)
    c.auto_height = False
    end_feet = {s: to_bed(m.sit_feet[s]) for s in SIDES}
    for k in CHANNELS:
        a, b = LIE[k], sit_channel(k)
        if a != b and not k.startswith("foot_") and k not in ("hip.pitch", "head.pitch", "spine.pitch", "chest.pitch"):
            between(c, k, a, b, [(0, 0), (0.7, 0), (2.2, 1), (2.8, 1)])
    # Angkat kepala dulu, dorong siku, kaki yang turun jadi pemberat badan naik.
    between(c, "hip.yaw", LIE["hip.yaw"], sit_channel("hip.yaw"), [(0, 0), (0.55, 0), (1.05, 0.38), (1.65, 0.97), (2.0, 1), (2.8, 1)])
    between(c, "hip.x", LIE["hip.x"], sit_channel("hip.x"), [(0, 0), (0.70, 0.04), (1.75, 0.95), (2.1, 1), (2.8, 1)])
    between(c, "hip.y", LIE["hip.y"], sit_channel("hip.y"), [(0, 0), (0.70, 0), (1.75, 0.95), (2.1, 1), (2.8, 1)])
    between(c, "hip.z", LIE["hip.z"], sit_channel("hip.z"), [(0, 0), (0.9, 0), (1.35, -0.22), (1.95, 1), (2.8, 1)])
    c["head.ref"][:] = c["hip.yaw"] - SIT["hip.yaw"]
    c["hip.pitch"][:] = c.curve([(0, LIE["hip.pitch"]), (0.40, -87), (0.95, -58), (1.45, -22), (1.90, 4), (2.35, -10), (2.8, SIT["hip.pitch"])])
    c["spine.pitch"][:] = c.curve([(0, LIE["spine.pitch"]), (0.35, 6), (0.90, 20), (1.45, 16), (2.0, 9), (2.8, SIT["spine.pitch"])])
    c["chest.pitch"][:] = c.curve([(0, LIE["chest.pitch"]), (0.35, 11), (0.90, 17), (1.45, 13), (2.0, 11), (2.4, 4), (2.8, SIT["chest.pitch"])])
    c["head.pitch"][:] = c.curve([(0, LIE["head.pitch"]), (0.12, 21), (0.50, 28), (1.0, 20), (1.5, 5), (1.95, 12), (2.4, 1), (2.8, SIT["head.pitch"])])
    c.key("head.yaw", [(0, 0), (0.15, 0), (0.55, 11), (1.2, 9), (1.8, 0), (2.8, 0)])
    c.key("chest.roll", [(0, 0), (0.4, 1), (0.95, 9), (1.5, 5), (2.0, 0), (2.8, 0)])
    tuck = foot((0.105, -0.300, 0.330), (0.05, -0.92, 0.30), (0, 0.35, 0.92), (0.10, -0.9, 0.75), space="hips")
    for s, d in (("L", 0.0), ("R", 0.12)):
        k = tuck if s == "L" else flip(tuck)
        end = end_feet[s]
        c.feet[s] = [(0, LIE_FEET[s]), (0.38 + d, LIE_FEET[s]), (1.0 + d, k), (1.62 + d, end), (2.8, end)]
        c.contacts[s] = [[round(1.70 + d, 3), c.dur]]
    prop = hand("world", (0.300, 0.300, 0.385), (-0.55, -0.80, -0.05), (0, 0, -1), (0.55, 0.75, 0.1))
    turned = to_bed({**prop, "fingers": (0.25, -0.95, -0.05)})
    prop = to_bed(prop)
    lift = hand("chest", (0.285, -0.190, 0.740), (0.25, -0.75, -0.40), (-0.2, 0.3, -0.9), (0.8, 0.5, -0.1))
    c.hands["L"] = [(0, LIE_HANDS["L"]), (0.20, LIE_HANDS["L"]), (0.58, lift), (1.12, prop), (1.50, turned), (1.62, turned), (2.15, THIGH_L), (2.8, THIGH_L)]
    reach = hand("chest", (-0.255, -0.270, 0.790), (0.0, -0.90, 0.10), (0.55, 0.2, -0.75), (-0.8, 0.45, -0.3))
    c.hands["R"] = [(0, LIE_HANDS["R"]), (0.30, LIE_HANDS["R"]), (0.95, reach), (1.4, reach), (2.05, THIGH_R), (2.8, THIGH_R)]
    c.shape = {"L": [(0, "rest"), (0.6, "soft"), (1.0, "rest"), (2.8, "rest")], "R": [(0, "relax"), (0.9, "soft"), (2.1, "rest"), (2.8, "rest")]}
    c.drag = {s: 0.25 * np.clip((c.t - 0.3) / 0.4, 0, 1) * np.clip((2.4 - c.t) / 0.4, 0, 1) for s in SIDES}
    bed_meta(c, "mark_lie_bed")
    c.meta["events"] = {"feet_down": 1.75}
    return c


# --- duduk ----------------------------------------------------------------

@clip
def sit_talk(m):
    c = seated(m, "sit_talk", 6.0, True, 2, 0.8)
    c.squeeze = 1 - 0.42 / 6
    speech(c, 321)
    ready = hand("chest", (-0.225, -0.250, 0.790), (0.10, -0.90, 0.22), (0.62, 0.15, 0.75), (-0.75, 0.5, -0.5))
    offer = hand("chest", (-0.275, -0.285, 0.825), (-0.18, -0.92, 0.18), (0.30, -0.05, 0.95), (-0.8, 0.45, -0.4))
    turn = hand("chest", (-0.185, -0.262, 0.810), (0.38, -0.86, 0.25), (0.75, 0.40, 0.45), (-0.8, 0.45, -0.4))
    c.hands["R"] = [(0, THIGH_R), (0.40, THIGH_R), (0.90, ready), (1.40, ready), (1.80, offer), (2.6, offer), (3.05, turn), (3.6, turn),
                    (4.35, THIGH_R)]
    small = hand("chest", (0.235, -0.268, 0.770), (0.10, -0.92, 0.12), (-0.40, 0.0, 0.92), (0.75, 0.5, -0.5))
    c.hands["L"] = [(0, THIGH_L), (2.75, THIGH_L), (3.25, small), (4.15, small), (4.85, THIGH_L)]
    c.shape = {"R": [(0, "rest"), (0.9, "soft"), (1.85, "open"), (2.6, "open"), (3.1, "soft"), (4.3, "rest")],
               "L": [(0, "rest"), (2.8, "rest"), (3.35, "open"), (4.1, "soft"), (4.9, "rest")]}
    c.drag = {s: c.drag[s] * 2.5 for s in SIDES}
    hits = [(1.15, 1), (1.95, 0.9), (3.28, 1)]
    beat(c, "ik_R.z", hits, -0.028)
    beat(c, "ik_L.z", [(3.42, 1), (3.85, 0.7)], -0.026)
    beat(c, "head.pitch", [(t + 0.05, a) for t, a in hits] + [(5.0, 0.8)], 4.0)
    c.key("hip.pitch", [(0, 0), (0.6, 0), (1.3, 5), (3.6, 6), (4.9, 0)])
    c.key("chest.yaw", [(0, 0), (0.5, 0), (1.1, 4), (2.4, 4), (3.2, -4), (4.1, -3), (5.2, 0)])
    c.key("head.roll", [(0, 0), (1.5, 0), (2.0, -5), (2.8, -4), (3.3, 4), (4.3, 3), (5.3, 0)])
    c.meta["accents"] = [1.15, 1.95, 3.28]
    return c


@clip
def sit_listen(m):
    c = seated(m, "sit_listen", 7.0, True, 2, 0.9)
    c.squeeze = 1 - 0.42 / 7
    c.key("hip.pitch", [(0, 0), (0.5, 0), (1.5, 6), (5.4, 6), (6.6, 0)])
    c.key("hip.roll", [(0, 0), (2.9, 0), (3.7, 2), (5.4, 2), (6.4, 0)])
    c.key("spine.roll", [(0, 0), (3.0, 0), (3.85, -2.4), (5.5, -2.2), (6.5, 0)])
    c.key("head.roll", [(0, 0), (0.6, 0), (1.3, 6), (2.9, 5.5), (3.9, -5), (5.6, -4), (6.5, 0)])
    c.key("head.yaw", [(0, 0), (0.6, 0), (1.2, -5), (3.0, -4), (3.9, 3), (5.6, 2), (6.6, 0)])
    c.key("head.pitch", [(0, 0), (1.7, 0), (1.86, -2), (2.06, 9), (2.30, 1), (2.50, 6), (2.80, 0), (4.4, 0), (4.6, -1.5), (4.90, 10),
                         (5.35, 0), (6.8, 0)], 0.9)
    # Tangan bertaut santai di pangkuan.
    over = hand("chest", (0.082, -0.262, 0.705), (-0.88, -0.30, -0.22), (-0.10, 0.80, -0.55), (0.9, 0.3, -0.3))
    under = hand("chest", (-0.095, -0.258, 0.682), (0.80, -0.42, -0.30), (0.10, 0.55, 0.80), (-0.9, 0.3, -0.3))
    c.hands["L"] = [(0, THIGH_L), (0.35, THIGH_L), (1.25, over), (5.5, over), (6.45, THIGH_L)]
    c.hands["R"] = [(0, THIGH_R), (0.25, THIGH_R), (1.05, under), (5.65, under), (6.55, THIGH_R)]
    c.shape = {"L": [(0, "rest"), (0.8, "soft"), (1.4, "relax"), (5.6, "relax"), (6.4, "rest")], "R": [(0, "rest"), (1.1, "relax"), (5.7, "relax"), (6.5, "rest")]}
    c.meta["accents"] = [2.06, 3.3, 4.90]
    return c


@clip
def sit_laugh(m):
    c = seated(m, "sit_laugh", 3.4, False, 1, 0.3)
    c.key("hip.pitch", [(0, 0), (0.18, 3), (0.50, -7), (1.0, -6), (1.5, 13), (2.2, 11), (2.95, 0), (3.4, 0)])
    c.key("spine.pitch", [(0, 0), (0.18, 3), (0.50, -6), (1.0, -5), (1.5, 6), (2.2, 5), (2.9, 0), (3.4, 0)])
    c.key("chest.pitch", [(0, 0), (0.20, 5), (0.54, -9), (1.0, -7), (1.55, 9), (2.2, 8), (2.95, -1), (3.4, 0)])
    c.key("head.pitch", [(0, 0), (0.22, 7), (0.62, -16), (1.05, -13), (1.65, 9), (2.25, 6), (2.8, -4), (3.4, 0)])
    c.key("head.roll", [(0, 0), (0.6, -5), (1.0, -2), (1.7, 6), (2.3, 4), (3.0, 0), (3.4, 0)])
    c.key("chest.yaw", [(0, 0), (0.6, 4), (1.5, -5), (2.2, -4), (3.0, 0), (3.4, 0)])
    power = np.interp(c.t, [0, 0.35, 0.55, 1.6, 2.4, 2.9, 3.4], [0, 0, 1, 0.9, 0.35, 0, 0])
    phase = np.cumsum(np.interp(c.t, [0, 0.4, 1.6, 2.6, 3.4], [5.3, 5.3, 4.8, 3.6, 3.0])) / 30
    shake = -np.cos(2 * np.pi * phase) * power
    c.add("shake", shake).add("chest.pitch", 1.8 * shake)
    late = c.late("shake", 0.05)
    c.add("head.pitch", 1.6 * late)
    for s, k in (("L", 1), ("R", 0.8)):
        c.add(f"shoulder_{s}.up", 5 * k * late + 5 * power)
        c.add(f"ik_{s}.z", 0.004 * late * (s == "L"))
    belly = mirror(hand("chest", (-0.115, -0.226, 0.735), (0.92, -0.15, -0.18), (0.12, 1, 0.05), (-0.9, 0.35, -0.3)))
    high = hand("chest", (-0.320, -0.215, 0.850), (-0.20, -0.75, 0.45), (0.4, 0.1, -0.7), (-0.7, 0.5, -0.5))
    m.one_hand_seated(c, "L", [(0.14, THIGH_L), (0.60, belly), (2.5, belly)])
    # Tepuk paha dua kali waktu badan melipat ke depan.
    m.one_hand_seated(c, "R", [(0.14, THIGH_R), (0.52, high), (1.02, high), (1.36, THIGH_R), (1.46, THIGH_R), (1.66, nudge(high, 0.03, 0.02, -0.03)), (1.90, THIGH_R)])
    c.shape = {"L": [(0, "rest")], "R": [(0, "rest"), (0.5, "open"), (1.05, "open"), (1.36, "rest"), (1.65, "open"), (1.9, "rest"), (3.4, "rest")]}
    c.meta["accents"] = [0.45, 1.4, 2.7]
    c.meta["events"] = {"slap": [1.36, 1.90]}
    return c


def lap_hand(c, seed):
    """Tangan kiri yang lagi tidak dipakai: rebah serong di paha, jarinya hidup sedikit."""
    c.hands["L"] = [(0, hand("thigh_L", (0.116, -0.136, 0.482), (-0.46, 0.10, -1), (0.02, 1, 0.12), (0.9, 0.3, -0.35)))]
    c.shape["L"] = [(0, "relax")]
    c.noise("curl_L", 4, seed).noise("arm_L.dev", 2, seed + 1)


@clip
def sit_video_call(m):
    """Video call sambil duduk: HP di depan muka, layar ke mata, bukan ke dada."""
    c = seated(m, "sit_video_call", 8.0, True, 2, 0.8)
    speech(c, 351, 0.6)
    c.add("spine.pitch", -3).add("chest.pitch", -3).add("head.pitch", 5).add("head.yaw", 2).add("head.roll", 2)
    hold = device("chest", (0.012, -0.332, 1.010), (0.04, -0.38, 0.92), (-0.06, 0.92, 0.38), (-0.65, 0.1, -0.9))
    c.hands["R"] = [(0, hold)]
    c.shape["R"] = [(0, "phone")]
    c.drag["R"] *= 0
    lap_hand(c, 353)
    c.noise("ik_R.x", 0.004, 355).noise("ik_R.z", 0.004, 356)
    # Lengan yang ngangkat lama-lama turun, lalu dibetulkan.
    c.key("ik_R.z", [(0, 0), (4.6, -0.016), (5.2, 0.004), (5.6, 0), (7.9, 0)])
    c.key("head.pitch", [(0, 0), (0.9, 0), (1.15, 5), (1.45, -1), (1.7, 3), (2.1, 0), (4.0, 0), (4.4, -4), (5.4, -3), (6.2, 2), (7.6, 0)])
    c.key("head.roll", [(0, 0), (2.2, 0), (3.0, 6), (4.6, 5), (5.4, -2), (6.8, -1), (7.8, 0)])
    c.key("chest.pitch", [(0, 0), (2.2, 0), (2.9, 3), (4.4, 2.5), (5.3, -1), (7.6, 0)])
    c.key("hip.roll", [(0, 0), (4.6, 0), (5.4, 1.8), (6.8, 1.4), (7.8, 0)])
    c.key("spine.roll", [(0, 0), (4.7, 0), (5.55, -2.3), (6.9, -1.8), (7.9, 0)])
    c.meta["accents"] = [1.1, 3.0, 5.2]
    c.meta["prop"] = {"bone": "hand_R", "item": "phone"}
    return c


@clip
def sit_phone(m):
    c = seated(m, "sit_phone", 7.0, True, 2, 0.8)
    c.add("hip.pitch", 3).add("spine.pitch", 3).add("chest.pitch", 5).add("head.pitch", 15).add("head.yaw", -4)
    hold = device("chest", (-0.040, -0.350, 0.965), (0.02, -0.34, 0.94), (-0.02, 0.94, 0.34))
    c.hands["R"] = [(0, hold)]
    c.shape["R"] = [(0, "phone")]
    lap_hand(c, 333)
    c.drag["R"] *= 0
    c.noise("ik_R.x", 0.003, 331).noise("ik_R.z", 0.004, 332)
    swipe = [(0.6, 1), (1.05, 1), (1.5, 0.8), (3.1, 1), (4.9, 0.8), (5.3, 1), (6.2, 0.8)]
    scroll(c, swipe)
    # Berhenti di satu kiriman, badan mendekat, dengus geli, lanjut menggulir.
    c.key("chest.pitch", [(0, 0), (1.9, 0), (2.5, 3.5), (3.6, 3), (4.4, 0), (6.8, 0)])
    c.key("head.pitch", [(0, 0), (1.9, 0), (2.4, 3), (3.4, 2), (3.55, -2), (3.72, 1.5), (3.90, -1), (4.2, 0), (6.8, 0)])
    c.key("head.roll", [(0, 0), (1.9, 0), (2.6, 5), (3.9, 4), (4.8, -2), (6.2, 0)])
    c.key("hip.x", [(0, 0), (4.0, 0), (4.8, 0.010), (6.0, 0.008), (6.8, 0)])
    c.key("hip.roll", [(0, 0), (4.0, 0), (4.8, 1.8), (6.0, 1.5), (6.8, 0)])
    c.key("spine.roll", [(0, 0), (4.1, 0), (4.95, -2.3), (6.1, -2), (6.9, 0)])
    c.meta["accents"] = [2.0, 3.55]
    c.meta["prop"] = {"bone": "hand_R", "item": "phone"}
    return c


@clip
def sit_floor(m):
    """Bersila di lantai. Akar = titik pantat di lantai."""
    p = pose(hip__z=-0.378, hip__pitch=-6, spine__pitch=12, chest__pitch=8, head__pitch=2, head__yaw=2, head__roll=1.5,
             hip__roll=0.6, spine__roll=-0.8)
    c = Clip("sit_floor", 7.0, True, p)
    c.auto_height = False
    m.breathe(c, 2, 0.9)
    # Betis menyilang, sisi luar telapak rebah di lantai, lutut jatuh ke samping.
    left = foot((-0.040, -0.185, 0.060), (-0.48, -0.87, -0.05), (0.85, -0.47, 0.22), (1, -0.55, 0.30))
    right = flip(foot((-0.030, -0.285, 0.058), (-0.48, -0.87, -0.05), (0.85, -0.47, 0.22), (1, -0.60, 0.22)))
    c.feet = {"L": [(0, left)], "R": [(0, right)]}
    rest = hand("hips", (0.168, -0.212, 0.598), (-0.50, -0.76, -0.42), (-0.15, 0.35, -0.92), (0.9, 0.35, -0.2))
    lap = hand("hips", (-0.055, -0.185, 0.590), (0.70, -0.60, -0.35), (0.10, 0.35, -0.93), (-0.9, 0.35, -0.3))
    c.hands = {"L": [(0, rest)], "R": [(0, lap)]}
    c.shape = {"L": [(0, "rest")], "R": [(0, "relax")]}
    c.drag = {s: c.drag[s] * 0.1 for s in SIDES}
    sway = c.curve([(0, 0), (2.2, 0), (3.3, 1), (5.2, 0.9), (6.5, 0)])
    c.add("w", sway)
    c.add("hip.roll", 2.0 * sway).add("spine.roll", -2.8 * c.late("w", 0.1)).add("chest.yaw", 3 * c.late("w", 0.15))
    c.key("head.yaw", [(0, 0), (0.9, 0), (1.3, -13), (2.6, -12), (3.1, 3), (4.4, 2), (4.8, 13), (5.7, 12), (6.2, 0)])
    c.key("head.pitch", [(0, 0), (0.9, 0), (1.15, 4), (1.5, 0), (3.4, 6), (4.4, 5), (4.8, -2), (6.2, 0)])
    c.noise("curl_R", 4, 341)
    c.contacts = {"L": [], "R": []}
    c.meta["seat"] = {"height": 0.0, "hip_back": 0.0, "root_from_mark": 0.0}
    c.meta["accents"] = [1.0, 2.8, 4.6]
    return c


@clip
def drink_sit(m):
    c = seated(m, "drink_sit", 4.6, False, 1, 0.4)
    spot = (-0.120, -0.255)
    # Gelas dipegang dari samping; genggaman di sumbu gelas, jempol ke atas.
    take = grip("world", (*spot, 0.625), (0.05, 0.05, 1), (0.92, 0.10, 0), "R", (-0.85, 0.45, -0.3))
    pre = nudge(take, -0.050, 0.012, 0.006)
    up = grip("chest", (-0.085, -0.300, 0.930), (0.05, 0.02, 1), (0.85, 0.35, 0), "R", (-0.85, 0.35, -0.5))
    sip = grip("head", (-0.012, -0.262, 1.105), (0.10, 0.50, 0.86), (0.75, 0.62, 0), "R", (-0.85, 0.10, -0.6))
    tip = grip("head", (-0.010, -0.268, 1.120), (0.10, 0.80, 0.60), (0.75, 0.62, 0), "R", (-0.85, 0.05, -0.6))
    m.one_hand_seated(c, "R", [(0.10, THIGH_R), (0.55, pre), (0.72, take), (0.86, take), (1.35, up), (1.70, sip), (1.95, tip), (2.45, tip),
                               (2.72, sip), (3.10, up), (3.58, take), (3.74, take), (3.90, pre)])
    c.shape["R"] = [(0, "rest"), (0.45, "open"), (0.60, "open"), (0.76, "grip"), (3.70, "grip"), (3.86, "open"), (4.2, "soft"), (4.6, "rest")]
    c.drag = {s: c.drag[s] * 0 for s in SIDES}
    c.key("hip.pitch", [(0, 0), (0.55, 6), (0.9, 6), (1.5, 0), (3.0, 0), (3.6, 6), (4.0, 3), (4.6, 0)])
    c.key("chest.pitch", [(0, 0), (0.55, 4), (1.4, 3), (2.0, -4), (2.5, -4), (3.0, 1), (3.6, 3), (4.6, 0)])
    c.key("chest.yaw", [(0, 0), (0.55, 5), (1.0, 4), (1.7, 0), (3.0, 0), (3.6, 5), (4.6, 0)])
    c.key("head.pitch", [(0, 0), (0.45, 12), (0.9, 9), (1.40, 5), (1.70, 4), (2.05, -9), (2.45, -10), (2.85, 2), (3.4, 11), (3.8, 8), (4.6, 0)])
    c.key("head.yaw", [(0, 0), (0.35, -8), (0.9, -6), (1.5, 0), (3.2, -5), (3.7, -6), (4.6, 0)])
    # Tegukan: dagu dan bahu naik turun tipis.
    gulp = np.interp(c.t, [2.0, 2.1, 2.4, 2.5], [0, 1, 1, 0]) * np.sin(2 * np.pi * 4.2 * (c.t - 2.0))
    c.add("head.pitch", 0.8 * gulp)
    for s in SIDES:
        c.key(f"shoulder_{s}.up", [(0, 0), (2.6, 0), (2.95, 5), (3.25, -3), (3.9, 0), (4.6, 0)])
    c.meta["accents"] = [0.4, 2.9]
    c.meta["events"] = {"grab": 0.76, "sip": [1.9, 2.5], "release": 3.80}
    c.meta["prop"] = {"table_height": 0.56, "bone": "hand_R", "item": "glass", "glass_on_table": [spot[0], spot[1], 0.56], "grip_height": 0.065}
    return c


# --- jalan dan bawa barang ------------------------------------------------

@clip
def walk_phone(m):
    c = gait("walk_phone", 34, 2, 0.50, 0.64, sway=0.018, list_=3.5, yaw=4.5, lean=2, arm=15, arm_base=3, elbow=24, elbow_swing=9,
             strike=12, off=-38, lift=0.024, slouch=4, seed=21)
    c.add("head.pitch", 16).add("head.steady", -0.2).add("head.yaw", -3).add("chest.yaw", -c["chest.yaw"] * 0.4)
    hold = device("chest", (-0.040, -0.345, 0.985), (0.02, -0.45, 0.89), (-0.02, 0.89, 0.45))
    c.hands["R"] = [(0, hold)]
    c.shape["R"] = [(0, "phone")]
    c.drag["R"] *= 0
    c.add("ik_R.z", 0.005 * np.cos(4 * np.pi * (c.t / (34 / 30) - 0.18)))
    scroll(c, [(0.35, 1), (0.75, 1), (1.95, 0.8)])
    # Sesekali cek jalan di depan biar tidak nabrak.
    c.key("head.pitch", [(0, 0), (1.10, 0), (1.32, -17), (1.62, -16), (1.85, 0), (2.2, 0)])
    c.meta["prop"] = {"bone": "hand_R", "item": "phone"}
    return c


@clip
def carry_box(m):
    c = m.standing("carry_box", 6.0, True, 2, 0.9)
    c.add("hip.pitch", -4).add("spine.pitch", -3).add("chest.pitch", -3).add("head.pitch", 5).add("hip.y", -0.010)
    m.shift(c, [(0, 0), (1.6, 0), (2.7, 0.95), (4.2, 0.9), (5.6, 0)], 0.12)
    left = hand("chest", (0.165, -0.265, 0.735), (-0.35, -0.90, 0.10), (-0.35, 0.10, 0.95), (0.55, 0.6, -0.6))
    c.hands = {"L": [(0, left)], "R": [(0, mirror({**left, "pos": (0.160, -0.262, 0.728)}))]}
    c.shape = {s: [(0, "rest")] for s in SIDES}
    c.drag = {s: c.drag[s] * 0 for s in SIDES}
    # Kardusnya melorot pelan, lalu disentak naik pakai lutut.
    sag = [(0, 0), (3.6, -0.012), (3.95, -0.020), (4.18, 0.016), (4.42, -0.004), (4.7, 0), (5.9, 0)]
    for s in SIDES:
        c.key(f"ik_{s}.z", sag)
        c.key(f"shoulder_{s}.up", [(0, 0), (3.8, -3), (4.18, 9), (4.7, 0), (5.9, 0)])
    c.key("hip.z", [(0, 0), (3.6, 0), (3.95, -0.030), (4.18, 0.0), (4.35, -0.008), (4.7, 0), (5.9, 0)])
    c.key("chest.pitch", [(0, 0), (3.6, 0), (3.95, 5), (4.20, -4), (4.7, 0), (5.9, 0)])
    c.key("head.yaw", [(0, 0), (0.8, 0), (1.2, 12), (2.4, 10), (2.9, -4), (3.7, 0), (5.9, 0)])
    c.key("head.pitch", [(0, 0), (3.6, 0), (3.95, 7), (4.3, -2), (4.8, 0), (5.9, 0)])
    c.meta["accents"] = [0.9, 4.1]
    c.meta["events"] = {"heave": 4.15}
    c.meta["prop"] = {"box_center_chest": [0, -0.30, 0.86], "box_size": [0.30, 0.22, 0.22]}
    return c


# --- isyarat --------------------------------------------------------------

@clip
def wave_big(m):
    c = m.standing("wave_big", 3.4, False, 1, 0.5)
    pole = (-0.55, 0.30, -0.45)
    out = hand("chest", (-0.480, -0.085, 1.100), (-0.72, -0.08, 0.70), (0.05, -1, -0.05), pole)
    top = hand("chest", (-0.335, -0.090, 1.270), (0.20, -0.08, 1.0), (0.05, -1, -0.05), pole)
    via = hand("chest", (-0.350, -0.215, 0.860), (-0.25, -0.75, 0.30), (0.55, -0.45, -0.10), (-0.75, 0.45, -0.5))
    swings = [(0.72, top), (1.02, out), (1.32, top), (1.62, out), (1.92, top), (2.22, out), (2.42, nudge(top, -0.05, 0, -0.03))]
    m.one_hand(c, "R", [(0.14, m.hang["R"]), (0.44, via)] + swings + [(2.92, via)])
    c.shape["R"] = [(0, "relax"), (0.40, "soft"), (0.65, "open"), (2.45, "open"), (2.95, "soft"), (3.4, "relax")]
    swing = np.zeros(c.count) + c.curve([(0, 0), (0.45, 0), (0.72, 1), (1.02, -1), (1.32, 1), (1.62, -1), (1.92, 1), (2.22, -1), (2.5, 0), (3.4, 0)])
    c.add("sw", swing)
    # Seluruh badan ikut melambai dan dua kali berjinjit saking semangatnya.
    c.add("hip.x", 0.012 * swing).add("spine.roll", 2.0 * swing).add("chest.roll", 3.0 * c.late("sw", 0.05)).add("head.roll", -3.0 * c.late("sw", 0.1))
    c.key("chest.roll", [(0, 0), (0.15, -2), (0.7, 6), (2.3, 5), (2.95, -0.5), (3.4, 0)])
    c.key("head.pitch", [(0, 0), (0.16, 4), (0.6, -7), (2.3, -5), (2.9, 1), (3.4, 0)])
    for s in SIDES:
        c.key(f"foot_{s}.pitch", [(0, 0), (0.34, 0), (0.66, -24), (0.98, -3), (1.28, -20), (1.60, 0), (3.4, 0)])
    c.key("hip.z", [(0, 0), (0.12, 0), (0.36, -0.030), (0.66, 0), (1.0, -0.014), (1.28, 0), (1.6, -0.010), (2.0, 0), (3.4, 0)])
    c.key("arm_L.out", [(0, 0), (0.35, -3), (0.7, 13), (2.2, 10), (2.9, 0), (3.4, 0)])
    c.key("arm_L.elbow", [(0, 0), (0.7, 14), (2.2, 11), (2.9, 0), (3.4, 0)])
    c.meta["accents"] = [0.3, 2.4]
    return c


@clip
def look_around(m):
    c = m.standing("look_around", 4.6, False, 1, 0.8)
    # Mata dan kepala duluan, dada menyusul, panggul paling akhir.
    look = [(0, 0), (0.15, 0), (0.52, 1), (1.35, 0.93), (1.50, 0.93), (2.10, -1), (3.10, -0.92), (3.25, -0.92), (3.75, 0), (4.6, 0)]
    c.key("head.yaw", [(t, 34 * v) for t, v in look])
    c.key("chest.yaw", [(0, 0), (0.28, 0), (0.80, 14), (1.55, 13), (2.35, -15), (3.35, -14), (4.05, 0), (4.6, 0)])
    c.key("spine.yaw", [(0, 0), (0.34, 0), (0.90, 6), (1.62, 6), (2.45, -7), (3.4, -6), (4.15, 0), (4.6, 0)])
    c.key("hip.yaw", [(0, 0), (0.40, 0), (1.0, 4), (1.7, 4), (2.55, -4), (3.5, -4), (4.25, 0), (4.6, 0)])
    c.key("head.pitch", [(0, 0), (0.15, 0), (0.34, 6), (0.60, -2), (0.95, -7), (1.45, -6), (1.80, 6), (2.15, -1), (2.6, 3), (3.2, 0), (3.5, 5), (3.85, 0), (4.6, 0)])
    c.key("head.roll", [(0, 0), (0.6, 4), (1.5, 3), (2.2, -5), (3.2, -4), (3.9, 0), (4.6, 0)])
    m.shift(c, [(0, 0), (0.5, 0), (1.15, 0.45), (1.8, 0.45), (2.7, 0), (4.6, 0)], 0.1)
    for s, k in (("L", 1), ("R", -1)):
        c.key(f"arm_{s}.fwd", [(0, 0), (0.45, 0), (1.05, -6 * k), (1.75, -5 * k), (2.6, 7 * k), (3.5, 6 * k), (4.3, 0), (4.6, 0)])
        c.key(f"arm_{s}.elbow", [(0, 0), (0.5, 0), (1.1, 6), (2.5, 9), (3.5, 7), (4.3, 0), (4.6, 0)])
    c.meta["accents"] = [0.25, 1.75, 3.4]
    return c


@clip
def clap(m):
    beats, dur = 8, 2.4
    c = m.standing("clap", dur, True, 1, 0.6)
    c.add("spine.pitch", 1).add("head.pitch", -1)
    gap = dur / beats
    left = hand("chest", (0.034, -0.262, 0.815), (-0.12, -0.74, 0.66), (-1, 0.12, 0.10), (0.85, 0.40, -0.45))
    right = hand("chest", (-0.034, -0.255, 0.830), (0.18, -0.80, 0.55), (1, 0.12, -0.10), (-0.85, 0.40, -0.45))
    for s, base, k in (("L", left, 0.75), ("R", right, 1.0)):
        keys = []
        for i in range(beats):
            t, a = 0.12 + i * gap, (1.0, 0.86, 1.05, 0.9, 1.1, 0.84, 1.0, 0.78)[i]
            keys += [(t, base), (t + 0.035, nudge(base, SIGN[s] * 0.004, 0, -0.002)),
                     (t + gap * 0.56, nudge(base, SIGN[s] * 0.088 * k * a, 0.012, -0.018 if s == "L" else 0.022))]
        c.hands[s] = sorted(keys, key=lambda x: x[0])
        c.shape[s] = [(0, "open")]
        c.drag[s] = c.drag[s] * 0.35
    pulse = np.cos(2 * np.pi * (c.t - 0.12) / gap)
    c.add("chest.pitch", 0.9 * pulse).add("head.pitch", 1.3 * np.cos(2 * np.pi * (c.t - 0.18) / gap)).add("hip.z", -0.003 * (1 + pulse))
    for s in SIDES:
        c.add(f"shoulder_{s}.up", 3 + 1.2 * pulse)
    sway = np.sin(2 * np.pi * c.t / dur)
    c.add("hip.x", 0.014 * (1 + sway)).add("spine.roll", 1.6 * sway).add("chest.roll", 1.4 * sway).add("head.roll", 3.0 * np.sin(2 * np.pi * (c.t / dur - 0.06)))
    c.add("hip.roll", -2.4 * (1 + sway)).add("head.yaw", 4 * np.sin(2 * np.pi * (c.t / dur - 0.2)))
    c.meta["accents"] = [0.12]
    c.meta["events"] = {"clap": [round(0.12 + i * gap, 3) for i in range(beats)]}
    return c


@clip
def dance_small(m):
    dur, step = 4.0, 0.5
    p = pose(foot_L__x=0.022, foot_R__x=0.022, foot_L__yaw=15, foot_R__yaw=14, foot_L__y=-0.010, foot_R__y=0.006, head__steady=0.35)
    c = Clip("dance_small", dur, True, p)
    m.breathe(c, 2, 0.4)
    # Satu ketuk satu pantulan; berat pindah tiap dua ketuk, bahu melawan panggul.
    beat_phase = c.t / step
    dip = 0.5 + 0.5 * np.cos(2 * np.pi * beat_phase)
    side = c.curve([(0.0, -1), (0.12, -1.0), (0.50, 0.9), (0.62, 1), (1.0, -0.9), (1.12, -1), (1.5, 0.9), (1.62, 1), (2.0, -0.9), (2.12, -1),
                    (2.5, 0.9), (2.62, 1), (3.0, -0.9), (3.12, -1), (3.5, 0.9), (3.62, 1), (3.98, -0.95)], 2.2)
    c.add("side", side)
    s1, s2, s3 = (c.late("side", x) for x in (0.05, 0.09, 0.15))
    c.add("hip.z", -0.006 - 0.034 * dip).add("hip.x", 0.034 * side).add("hip.roll", -6 * side).add("hip.yaw", 6 * side)
    c.add("spine.roll", 6.5 * s1).add("spine.yaw", -5 * s1).add("chest.roll", 6 * s2).add("chest.yaw", -8 * s2)
    c.add("chest.pitch", 2 + 3.0 * dip).add("head.roll", -7 * s3).add("head.pitch", -4 + 3.5 * np.cos(2 * np.pi * (beat_phase - 0.14)))
    # Kepalan naik turun bergantian di depan dada, naik lebih tinggi di paruh kedua.
    high = c.curve([(0, 0), (1.7, 0), (2.2, 1), (3.6, 1), (3.95, 0.05)])
    for s in SIDES:
        g = SIGN[s]
        pump = g * s1
        c[f"arm_{s}.fwd"][:] = 24 + 17 * pump + 24 * high
        c[f"arm_{s}.elbow"][:] = 92 + 12 * g * s2 + 8 * high
        c[f"arm_{s}.out"][:] = 24 + 4 * dip + 10 * high
        c[f"arm_{s}.twist"][:] = 4 - 6 * pump
        c[f"arm_{s}.pron"][:] = 10
        c.add(f"shoulder_{s}.up", 5 * pump + 4 * high)
        c.shape[s] = [(0, "grip")]
        # Tumit kaki yang bebas terangkat, ujungnya tetap menahan di lantai.
        c[f"foot_{s}.pitch"][:] = -34 * np.clip(-g * side, 0, 1) ** 1.5
        c[f"knee_{s}.out"][:] = 5
    c.meta["accents"] = [2.0]
    c.meta["events"] = {"beat": step}
    return c


@clip
def cry_wipe(m):
    c = m.standing("cry_wipe", 5.0, False, 2, 0.5)
    c.key("spine.pitch", [(0, 0), (0.7, 7), (4.0, 7), (4.8, 0), (5.0, 0)])
    c.key("chest.pitch", [(0, 0), (0.8, 10), (3.9, 9), (4.75, 0), (5.0, 0)])
    c.key("head.pitch", [(0, 0), (0.9, 20), (2.2, 19), (3.3, 15), (3.75, -4), (4.4, 2), (5.0, 0)])
    c.key("head.steady", [(0, 0), (0.8, -0.35), (3.6, -0.35), (4.5, 0), (5.0, 0)])
    c.key("head.yaw", [(0, 0), (0.9, -5), (1.25, 4), (1.55, -6), (1.85, 3), (2.6, -3), (3.0, 7), (3.4, 2), (4.4, 0), (5.0, 0)])
    c.key("hip.z", [(0, 0), (0.9, -0.012), (3.7, -0.012), (4.6, 0), (5.0, 0)])
    for s in SIDES:
        c.key(f"shoulder_{s}.fwd", [(0, 0), (0.8, 10), (3.8, 9), (4.7, 0), (5.0, 0)])
    # Sesenggukan: tiga tarikan patah lalu embusan panjang.
    sob = np.zeros(c.count)
    for t, a in ((0.95, 0.8), (1.22, 1.0), (1.45, 0.7), (2.35, 0.9), (2.58, 1.0), (3.45, 1.3)):
        sob += a * np.where(c.t < t, np.exp(-((c.t - t) / 0.055) ** 2), np.exp(-((c.t - t) / 0.13) ** 2))
    c.add("sob", sob)
    c.add("chest.pitch", -2.6 * sob).add("head.pitch", -2.2 * c.late("sob", 0.05))
    for s in SIDES:
        c.add(f"shoulder_{s}.up", 6 * sob)
    # Punggung tangan mengusap dari pangkal hidung ke luar, kanan dua kali, kiri sekali.
    near = hand("head", (-0.100, -0.272, 1.190), (0.42, 0.12, 0.90), (-0.28, -0.95, 0.10), (-0.75, 0.0, -0.80))
    far = hand("head", (-0.168, -0.242, 1.200), (0.24, 0.16, 0.95), (-0.55, -0.82, 0.10), (-0.80, 0.0, -0.75))
    via = hand("chest", (-0.260, -0.280, 0.880), (-0.05, -0.88, 0.35), (0.40, -0.32, -0.85), (-0.85, 0.25, -0.5))
    m.one_hand(c, "R", [(0.20, m.hang["R"]), (0.60, via), (0.98, near), (1.35, far), (1.62, near), (2.00, far), (2.46, via)])
    m.one_hand(c, "L", [(2.00, m.hang["L"]), (2.40, mirror(via)), (2.78, mirror(near)), (3.22, mirror(far)), (3.70, mirror(via))])
    c.shape = {"R": [(0, "relax"), (0.7, "soft"), (0.98, "relax"), (2.0, "relax"), (2.5, "soft"), (3.4, "relax"), (5.0, "relax")],
               "L": [(0, "relax"), (2.4, "soft"), (2.8, "relax"), (3.2, "relax"), (3.8, "soft"), (5.0, "relax")]}
    c.drag = {"R": np.interp(c.t, [0, 0.6, 0.9, 2.1, 2.4], [1, 0.6, 0, 0, 0.7]), "L": np.interp(c.t, [2.1, 2.45, 2.7, 3.3, 3.6], [1, 0.6, 0, 0, 0.7])}
    c.meta["accents"] = [0.5, 2.3, 3.6]
    c.meta["events"] = {"wipe": [[0.98, 1.35], [1.62, 2.0], [2.78, 3.22]], "sniff": 3.45}
    return c


@clip
def pray_hands_greeting(m):
    c = m.standing("pray_hands_greeting", 3.0, False, 1, 0.5)
    left = hand("chest", (0.027, -0.232, 0.880), (-0.03, -0.30, 0.95), (-1, 0, 0), (0.85, 0.25, -0.55))
    via = hand("chest", (0.205, -0.225, 0.770), (-0.20, -0.75, 0.50), (-0.85, 0.15, 0.10), (0.85, 0.40, -0.45))
    m.one_hand(c, "L", [(0.12, m.hang["L"]), (0.48, via), (0.82, left), (2.05, left), (2.50, via)])
    m.one_hand(c, "R", [(0.10, m.hang["R"]), (0.45, mirror(via)), (0.80, mirror(left)), (2.05, mirror(left)), (2.46, mirror(via))])
    for s in SIDES:
        c.shape[s] = [(0, "relax"), (0.5, "soft"), (0.85, "open"), (2.05, "open"), (2.5, "soft"), (3.0, "relax")]
        c.drag[s] = np.interp(c.t, [0, 0.55, 0.8, 2.05, 2.3], [1, 0.4, 0, 0, 0.7])
    c.key("hip.pitch", [(0, 0), (0.75, -1), (1.30, 9), (1.70, 9), (2.25, 0), (3.0, 0)])
    c.key("spine.pitch", [(0, 0), (0.75, -1), (1.32, 5), (1.72, 5), (2.3, 0), (3.0, 0)])
    c.key("chest.pitch", [(0, 0), (0.7, -2), (1.35, 7), (1.75, 7), (2.35, -0.5), (3.0, 0)])
    c.key("head.pitch", [(0, 0), (0.65, -2), (1.38, 18), (1.80, 18), (2.4, -2), (3.0, 0)])
    c.key("hip.y", [(0, 0), (0.75, 0), (1.32, 0.022), (1.72, 0.022), (2.3, 0), (3.0, 0)])
    c.key("head.yaw", [(0, 0), (0.6, -3), (2.2, -3), (2.8, 0), (3.0, 0)])
    c.meta["accents"] = [0.35, 2.2]
    c.meta["events"] = {"palms_meet": 0.82, "bow": [1.3, 1.75]}
    return c


# --- salim ----------------------------------------------------------------
# Dua clip ini satu adegan: durasinya sama, dijalankan bareng, saling berhadapan
# dengan jarak akar SALIM_GAP. Yang memimpin tangan yang muda: genggamannya dikunci
# ke hidungnya sendiri, lalu tangan yang dituakan dihitung dari situ. Jadi biarpun
# tingginya beda, punggung tangan tetap sampai ke muka. Di runtime, `salim` di
# engine/props.js mengerjakan hal yang sama untuk tokoh yang skalanya beda.
SALIM_GAP = 0.95
SALIM_SIDE = -0.06  # yang muda berdiri sedikit di sisi tangan kanan beliau, seperti orang salaman
SALIM_DUR = 3.6
MEET, KISS, LEAVE, PART = 0.86, 1.55, 2.05, 2.45
NOSE = (0.0, -0.283, 1.210)


def clasped(space, contact, fingers, back):
    """Sepasang tangan salim: (yang muda, yang dituakan), sama-sama di ruang yang muda.

    contact titik di punggung tangan yang dituakan, fingers arah jarinya, back arah
    punggungnya. Jari yang dituakan rebah melintang di telapak yang muda; jari yang
    muda melingkar dari bawah, jempolnya menutup dari atas.
    """
    f = unit(np.array(fingers, float))
    n = np.array(back, float)
    n = -unit(n - f * n.dot(f))
    old = np.array(contact, float) - f * 0.050 + n * 0.024
    u = np.cross(f, n)
    # Melintang serong, bukan siku-siku, supaya pergelangan yang muda tetap lurus.
    a = np.radians(28)
    fy = -u * np.cos(a) - f * np.sin(a)
    uy = np.cross(fy, -n)
    young = old + f * 0.108 + n * 0.020 - fy * 0.052 - uy * 0.012 + n * 0.022
    return (hand(space, young, fy, -n, (-0.75, 0.30, -0.75)), hand(space, old, f, n, (-0.80, 0.45, -0.45)))


# Waktu bersentuhan pertama masih setinggi perut, lalu diangkat ke muka.
LOW = clasped("world", (0.000, -0.455, 0.850), (0.05, 0.96, -0.12), (0.0, 0.12, 1))
HIGH = clasped("head", NOSE, (0.0, 0.38, -0.92), (0.0, 0.92, 0.38))


def salim_meta(c, role):
    c.meta["pair"] = {"with": "receive_salim" if role == "young" else "bow_salim", "distance": SALIM_GAP, "side": SALIM_SIDE, "facing": "berhadapan",
                      "contact": [MEET, PART], "hand": "hand_R", "helper": "engine/props.js salim()"}
    c.meta["events"] = {"hands_meet": MEET, "kiss": [KISS, LEAVE], "release": PART}


@clip
def bow_salim(m):
    c = m.standing("bow_salim", SALIM_DUR, False, 1, 0.5)
    young = [(MEET, LOW[0]), (1.02, LOW[0]), (KISS, HIGH[0]), (LEAVE, HIGH[0]), (PART, LOW[0])]
    via = hand("chest", (-0.230, -0.270, 0.760), (0.45, -0.85, 0.05), (0.2, 0.0, 0.95), (-0.8, 0.5, -0.4))
    m.one_hand(c, "R", [(0.10, m.hang["R"]), (0.50, via)] + young + [(2.95, via)])
    thigh = hand("thigh_L", (0.140, -0.118, 0.505), (-0.12, 0.05, -1), (-0.10, 1, 0.1), (0.9, 0.45, -0.1))
    m.one_hand(c, "L", [(0.80, m.hang["L"]), (1.45, thigh), (2.10, thigh)])
    c.shape = {"R": [(0, "relax"), (0.5, "offer"), (0.90, "offer"), (1.12, "salim"), (2.22, "salim"), (2.42, "offer"), (2.7, "offer"), (3.6, "relax")],
               "L": [(0, "relax"), (1.4, "rest"), (2.2, "rest"), (3.6, "relax")]}
    c.drag = {"R": np.interp(c.t, [0, 0.5, 0.8, 2.5, 2.9], [1, 0.5, 0, 0, 0.7]), "L": 0.5 * np.ones(c.count)}
    # Membungkuk dari panggul, pantat mundur supaya beratnya tetap di atas kaki.
    bow = [(0, 0), (0.12, -0.03), (MEET, 0.30), (1.06, 0.36), (KISS, 1.0), (LEAVE, 1.0), (2.50, 0.34), (3.10, -0.03), (3.6, 0)]
    w = c.curve(bow)
    c.add("hip.pitch", 14 * w).add("spine.pitch", 8 * w).add("chest.pitch", 7 * w).add("hip.y", 0.060 * w).add("hip.z", -0.018 * np.clip(w, 0, 1))
    c.add("head.steady", -0.6 * np.clip(w, 0, 1)).add("head.pitch", -4 * w)
    c.key("head.pitch", [(0, 0), (0.4, -4), (1.0, -8), (1.5, 0), (2.1, 0), (2.7, -8), (3.2, 0), (3.6, 0)])
    c.add("chest.yaw", 8 * np.clip(2.6 * w, 0, 1)).add("head.yaw", -8 * np.clip(2.6 * w, 0, 1))
    c.key("shoulder_R.fwd", [(0, 0), (0.9, 12), (2.4, 12), (3.1, 0), (3.6, 0)])
    c.meta["accents"] = [0.3, 2.6]
    salim_meta(c, "young")
    return c


@clip
def receive_salim(m):
    c = m.standing("receive_salim", SALIM_DUR, False, 1, 0.5)
    # Selama digenggam, tangannya dibawa yang muda: jalurnya diambil dari hasil
    # hitungan bow_salim, tiap 0,1 detik, lalu diputar ke ruang yang dituakan.
    st = m.rig.solve(MAKERS["bow_salim"](m))
    flip_ = np.array([-1.0, -1.0, 1.0])
    keys = []
    for t in np.arange(MEET, PART + 0.01, 0.0994):
        i = int(round(t * 30))
        D = st["D"]["hand_R"][i] @ m.rig.R["hand_R"]
        f, n = D[:, 1], -D[:, 0]
        u, a = np.cross(n, f), np.radians(28)
        # Kebalikan dari clasped(): dari tangan yang muda ke tangan yang dituakan.
        fo = u * np.cos(a) - f * np.sin(a)
        pos = st["P"]["hand_R"][i] - fo * 0.108 + n * 0.042 + f * 0.052 - u * 0.012
        keys.append((float(t), hand("world", pos * flip_ + np.array([SALIM_SIDE, -SALIM_GAP, 0]), fo * flip_, -n * flip_, (-0.80, 0.45, -0.45))))
    via = hand("chest", (-0.250, -0.260, 0.780), (0.10, -0.85, 0.05), (0.35, 0.1, -0.90), (-0.8, 0.5, -0.4))
    m.one_hand(c, "R", [(0.12, m.hang["R"]), (0.50, via)] + keys + [(2.95, via)])
    # Tangan kiri dibiarkan santai: dengan lengan sependek ini, mengelus kepala
    # yang muda malah kelihatan melayang di antara dua wajah.
    c.shape = {"R": [(0, "relax"), (0.6, "soft"), (0.86, "given"), (2.4, "given"), (2.9, "soft"), (3.6, "relax")],
               "L": [(0, "relax"), (3.6, "relax")]}
    c.drag = {"R": np.interp(c.t, [0, 0.5, 0.8, 2.5, 2.9], [1, 0.5, 0, 0, 0.7]), "L": np.ones(c.count)}
    # Waktu yang muda menunduk, badan ditarik mundur sedikit supaya kepala tidak beradu.
    c.key("hip.y", [(0, 0), (0.8, -0.008), (1.5, 0.050), (2.1, 0.050), (2.7, 0), (3.6, 0)])
    c.key("hip.pitch", [(0, 0), (0.8, 2), (1.5, -4), (2.1, -4), (2.6, 2), (3.1, 0), (3.6, 0)])
    c.key("chest.pitch", [(0, 0), (0.8, 2), (1.55, -5), (2.1, -5), (2.6, 2), (3.1, 0), (3.6, 0)])
    # Bahu kanan maju bareng, lumayan menambah jangkauan lengan yang pendek.
    c.key("chest.yaw", [(0, 0), (0.8, 13), (1.28, 27), (1.6, 28), (2.1, 28), (2.4, 24), (2.7, 9), (3.2, 0), (3.6, 0)])
    c.key("spine.yaw", [(0, 0), (0.8, 4), (1.5, 6), (2.1, 6), (2.5, 4), (3.2, 0), (3.6, 0)])
    c.key("head.yaw", [(0, 0), (0.8, -8), (1.5, -18), (2.1, -18), (2.5, -10), (3.2, 0), (3.6, 0)])
    c.key("shoulder_R.fwd", [(0, 0), (0.85, 16), (1.28, 27), (2.1, 28), (2.4, 24), (3.1, 0), (3.6, 0)])
    c.key("head.pitch", [(0, 0), (0.5, 4), (1.1, 6), (1.6, 3), (1.95, 2), (2.12, 6), (2.6, 4), (3.2, 0), (3.6, 0)])
    c.key("head.roll", [(0, 0), (1.2, 0), (1.7, 5), (2.3, 4), (3.1, 0), (3.6, 0)])
    c.meta["accents"] = [0.4, 1.7, 2.7]
    salim_meta(c, "elder")
    return c


# --- berhenti dari lari ---------------------------------------------------

@clip
def run_stop(m):
    ref = MAKERS["run"](m)
    st = m.rig.solve(ref)
    z0 = float(st["P"]["hips"][0, 2] - m.rig.head["hips"][2])
    start = {k: float(v[0]) for k, v in ref.ch.items() if "lag_" not in k and not k.startswith("hand_")}
    c = Clip("run_stop", 1.7, False, {**STAND, **{k: 0.0 for k in start if k not in STAND}})
    c.auto_height = False
    c.speed = 0.0
    c.lag0 = {k: float(v[0]) for k, v in ref.ch.items() if "lag_" in k}
    # Laju badan: masih penuh sebentar, lalu direm sampai diam di 1,02 dtk.
    v = ref.speed * np.interp(c.t, [0, 0.17, 0.45, 0.80, 1.02], [1, 1, 0.52, 0.10, 0])
    dist = np.concatenate(([0], np.cumsum((v[1:] + v[:-1]) / 2) / 30))
    total = float(dist[-1])
    at = lambda t: float(np.interp(t, c.t, dist))
    for k in CHANNELS:
        if k.startswith("foot_") or k == "hip.z":
            continue
        between(c, k, start.get(k, 0.0), STAND[k], [(0, 0), (0.05, 0.02), (0.75, 1), (1.7, 1)])
    # Jejak di dunia; lokalnya tinggal dikurangi jarak yang sudah ditempuh.
    plant = {"L": (0.52, total - STAND["foot_L.y"]), "R": (0.30, at(0.30) + 0.165)}
    duty = 0.27 * 0.6

    def path(s, keys):
        f = c.curve(keys, 0.0)
        c[f"foot_{s}.y"][:] = dist - f

    fl0, fr0 = -start["foot_L.y"], -start["foot_R.y"]
    fr1, fr2 = plant["R"][1], total - STAND["foot_R.y"]
    path("L", [(0, fl0), (duty, fl0), (0.52, plant["L"][1]), (1.7, plant["L"][1])])
    path("R", [(0, fr0), (0.30, fr1), (0.72, fr1), (0.98, fr2), (1.7, fr2)])
    bump = lambda a, b, h: h * np.sin(np.pi * np.clip((c.t - a) / (b - a), 0, 1)) ** 2
    c["foot_L.lift"][:] = bump(duty, 0.52, 0.085)
    lift_r = start["foot_R.lift"]
    c["foot_R.lift"][:] = lift_r * np.cos(np.pi / 2 * np.clip(c.t / 0.30, 0, 1)) ** 2 + bump(0.72, 0.98, 0.035)
    c["foot_L.pitch"][:] = c.curve([(0, start["foot_L.pitch"]), (0.05, 0), (0.09, 0), (duty, -48), (0.30, -36), (0.45, 14), (0.52, 20), (0.60, 0), (1.7, 0)], 0.5)
    c["foot_R.pitch"][:] = c.curve([(0, start["foot_R.pitch"]), (0.20, 14), (0.30, 24), (0.42, 0), (0.55, 0), (0.72, -20), (0.85, -14), (0.98, 0), (1.7, 0)], 0.5)
    for s in SIDES:
        between(c, f"foot_{s}.x", start[f"foot_{s}.x"], STAND[f"foot_{s}.x"], [(0, 0), (duty if s == "L" else 0.72, 0), (0.52 if s == "L" else 0.98, 1), (1.7, 1)])
        between(c, f"foot_{s}.yaw", start[f"foot_{s}.yaw"], STAND[f"foot_{s}.yaw"], [(0, 0), (duty if s == "L" else 0.72, 0), (0.52 if s == "L" else 0.98, 1), (1.7, 1)])
        c[f"foot_{s}.flat"][:] = c.curve([(0, start[f"foot_{s}.flat"]), (0.20, 1), (1.7, 1)])
    # Panggul turun menyerap laju, lalu berdiri sambil kelebihan sedikit.
    c["hip.z"][:] = c.curve([(0, z0), (0.10, z0 - 0.012), (0.24, z0 + 0.004), (0.44, m.stand_z - 0.075), (0.62, m.stand_z - 0.080), (0.98, m.stand_z - 0.012),
                             (1.14, m.stand_z - 0.002), (1.34, m.stand_z - 0.008), (1.7, m.stand_z)])
    c.key("hip.y", [(0, 0), (0.15, 0), (0.42, 0.050), (0.70, 0.030), (0.98, -0.022), (1.35, 0.004), (1.7, 0)])
    c.key("hip.pitch", [(0, 0), (0.12, 0), (0.42, -13), (0.66, -6), (0.98, 7), (1.35, -1), (1.7, 0)])
    c.key("spine.pitch", [(0, 0), (0.15, 0), (0.46, -4), (0.75, 4), (1.02, 7), (1.4, -1), (1.7, 0)])
    c.key("chest.pitch", [(0, 0), (0.18, 0), (0.50, 4), (0.80, 8), (1.06, 6), (1.42, -2), (1.7, 0)])
    c.key("head.pitch", [(0, 0), (0.45, 8), (0.80, 2), (1.05, -6), (1.4, 2), (1.7, 0)])
    # Lengan melebar cari imbang.
    for s, d in (("L", 0.0), ("R", 0.05)):
        c.key(f"arm_{s}.out", [(0, 0), (0.15, 0), (0.48 + d, 30), (0.80 + d, 22), (1.15 + d, -1), (1.7, 0)])
        c.key(f"arm_{s}.fwd", [(0, 0), (0.30, 6), (0.62 + d, 22), (0.98 + d, 20), (1.30 + d, -5), (1.7, 0)])
        c.key(f"arm_{s}.elbow", [(0, 0), (0.6, 14), (1.0, 6), (1.35, -4), (1.7, 0)])
        c.shape[s] = [(0, "grip"), (0.2, "grip"), (0.5, "open"), (0.95, "soft"), (1.7, "relax")]
    c.contacts = {"L": [[0, round(duty, 4)], [0.5334, c.dur]], "R": [[0.3, 0.7], [1.0, c.dur]]}
    # Runtime harus memajukan akar sesuai tabel ini, bukan pakai speed tetap.
    c.meta["travel"] = [[round(float(t), 4), round(float(x), 5)] for t, x in zip(c.t, dist)]
    c.meta["cycle"] = round(c.dur, 4)
    c.meta["events"] = {"brake": 0.30, "stopped": 1.0}
    c.meta["accents"] = [0.3, 1.0]
    return c


# --- menggendong bayi -----------------------------------------------------
# Bayi di jarik npc_ibu_gendong ikut tulang dada: kepalanya di sisi kanan ibu,
# pantatnya lebih rendah di sisi kiri. Jadi kanan menyangga dari bawah, kiri
# yang menepuk, dan semua posisi tangan ditulis di ruang dada.
BABY_UNDER = hand("chest", (-0.104, -0.196, 0.650), (0.90, -0.15, -0.40), (0.41, 0.05, 0.91), (-0.80, 0.45, -0.40))
BABY_PAT = hand("chest", (0.140, -0.302, 0.735), (-0.93, -0.25, -0.12), (-0.33, 0.93, 0.05), (1.0, -0.30, 0.0))


def cradle(c, pats, lift):
    c.hands = {"R": [(0, BABY_UNDER)], "L": [(0, BABY_PAT)]}
    c.shape = {"R": [(0, "rest")], "L": [(0, "rest")]}
    c.drag = {s: c.drag[s] * 0 for s in SIDES}
    # Tepukan: tangan menjauh pelan, lalu jatuh lembut dan diam sebentar.
    keys = [(0, 0)]
    for t in pats:
        keys += [(t - 0.30, 0), (t - 0.13, 1), (t, 0)]
    away = c.curve(keys + [(c.dur - 0.01, 0)], 0.8)
    c.add("ik_L.y", -lift * away).add("ik_L.z", 0.25 * lift * away)
    c.meta["accents"] = [round(t, 3) for t in pats]
    c.meta["prop"] = {"item": "baby_sling", "bone": "chest", "support": "hand_R", "pat": "hand_L"}


@clip
def baby_hold_idle(m):
    c = m.standing("baby_hold_idle", 8.0, True, 2, 0.6)
    # Badan sedikit condong ke belakang mengimbangi berat bayi.
    c.add("hip.pitch", -2).add("spine.pitch", -2.5).add("chest.pitch", -1.5).add("head.pitch", 4).add("hip.y", -0.008)
    m.shift(c, [(0, 0), (0.4, 0), (2.2, 1), (3.6, 1), (5.6, 0.05), (7.9, 0)], 0.14)
    c.key("hip.z", [(0, 0), (1.3, -0.006), (2.4, 0), (4.6, -0.006), (5.8, 0), (7.9, 0)])
    # Menengok ke wajah bayi, senyum sebentar, lalu lihat sekitar lagi.
    c.key("head.pitch", [(0, 0), (1.4, 0), (2.1, 17), (4.4, 18), (5.2, 0), (7.9, 0)])
    c.key("head.yaw", [(0, 0), (1.3, 0), (2.0, -15), (4.4, -14), (5.2, 3), (6.6, 5), (7.8, 0)])
    c.key("head.roll", [(0, 0), (1.6, 0), (2.5, 6), (4.3, 6), (5.3, 0), (7.9, 0)])
    cradle(c, [0.75, 1.50, 2.25, 3.00, 3.75, 5.60, 6.35, 7.10], 0.026)
    c.meta["events"] = {"look_baby": [2.1, 4.4]}
    return c


@clip
def baby_hold_walk(m):
    # Langkah kakinya sama persis dengan `walk`, cuma badan atasnya lebih tenang.
    c = gait("baby_hold_walk", 29, 2, 0.62, 0.61, yaw=4, list_=3, lean=0, arm=0, seed=31)
    c.add("spine.pitch", -2.5).add("chest.pitch", -1.5).add("head.pitch", 4).add("chest.yaw", -c["chest.yaw"] * 0.4)
    c.key("head.pitch", [(0, 0), (0.45, 0), (0.85, 9), (1.25, 9), (1.65, 0), (1.9, 0)])
    c.key("head.yaw", [(0, 0), (0.45, 0), (0.85, -7), (1.25, -7), (1.65, 0), (1.9, 0)])
    cradle(c, [0.55, 1.52], 0.020)
    return c


# --- payung ---------------------------------------------------------------

# Batang payung di dalam kepalan. Pasangannya GRIPS.payung di engine/props.js.
SHAFT = (0.054, 0.031)


def umbrella(c, seed):
    """Tangan kanan di depan bahu, siku nempel badan, batang rebah sedikit ke pundak."""
    c.hands["R"] = [(0, grip("chest", (-0.285, -0.262, 0.915), (0.02, 0.25, 1), (0.80, 0.60, 0), "R", (-0.45, 0.45, -0.9), SHAFT))]
    c.shape["R"] = [(0, "clasp")]
    c.drag["R"] *= 0
    # Payung ketiup dikit-dikit; tangannya yang mengimbangi, bukan payungnya yang goyang sendiri.
    c.noise("ik_R.x", 0.004, seed).noise("ik_R.y", 0.005, seed + 1)
    c.meta["prop"] = {"bone": "hand_R", "item": "umbrella"}


@clip
def umbrella_walk(m):
    """Langkah kaki sama dengan walk_brisk, jadi bisa juga dipakai sebagai layer arm_R di atasnya."""
    c = gait("umbrella_walk", 22, 2, 0.76, 0.57, sway=0.012, list_=4, yaw=9, lean=6, arm=31,
             arm_base=0, elbow=52, elbow_swing=20, out=15, twist=26, strike=21, off=-52, lift=0.034, seed=7)
    c.add("chest.yaw", -c["chest.yaw"] * 0.6).add("head.pitch", 3)
    umbrella(c, 411)
    # Naik turun langkah diredam lengan, supaya kanopinya tidak mengangguk.
    c.add("ik_R.z", 0.006 * np.cos(4 * np.pi * (c.t / (22 / 30) - 0.18)))
    return c


@clip
def umbrella_idle(m):
    c = m.standing("umbrella_idle", 7, True, 2, 0.8)
    m.shift(c, [(0, 0), (2.4, 0), (3.6, 0.95), (5.4, 0.9), (6.7, 0)], 0.12)
    umbrella(c, 421)
    c.key("head.yaw", [(0, 0), (0.8, 0), (1.3, 13), (2.6, 11), (3.2, 0), (4.4, -10), (5.4, -9), (6.2, 0)])
    c.key("head.pitch", [(0, 0), (0.8, 0), (1.3, -9), (2.4, -8), (3.2, 2), (5.4, 3), (6.4, 0)])
    c.meta["accents"] = [1.2, 4.3]
    return c
