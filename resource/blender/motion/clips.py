"""Isi gerakannya. Satu fungsi per clip, semua waktu dalam detik.

Aturan main: berat badan pindah dulu, dada menyusul, kepala dan tangan paling
belakang. Kiri dan kanan sengaja tidak pernah persis sama.
"""
import numpy as np

from solver import Clip, SIDES, SIGN, pchip, unit

CHANNELS = [f"{p}.{a}" for p in ("hip", "spine", "chest", "head") for a in ("pitch", "yaw", "roll")]
CHANNELS += ["hip.x", "hip.y", "hip.z", "head.steady", "knee.lift"]
for _s in SIDES:
    CHANNELS += [f"foot_{_s}.{a}" for a in ("x", "y", "lift", "pitch", "yaw", "toe", "flat")]
    CHANNELS += [f"knee_{_s}.out", f"shoulder_{_s}.up", f"shoulder_{_s}.fwd"]
    CHANNELS += [f"arm_{_s}.{a}" for a in ("fwd", "out", "twist", "elbow", "pron", "dev", "flex",
                                          "lag_flex", "lag_dev", "lag_finger")]
    CHANNELS += [f"ik_{_s}.{a}" for a in "xyz"]

SEAT_BACK = 0.17      # pantat mendarat sejauh ini di belakang titik berdiri
SEAT_HIP_Z = -0.070   # sendi paha 8 cm di atas dudukan 0,34 m
WALL_Y = 0.185


def pose(**kw):
    p = {k: 0.0 for k in CHANNELS}
    p["head.steady"] = 0.6
    for s in SIDES:
        p[f"foot_{s}.flat"] = 1.0
        p.update({f"arm_{s}.fwd": 2, f"arm_{s}.out": 17, f"arm_{s}.twist": 22,
                  f"arm_{s}.elbow": 24, f"arm_{s}.pron": 18, f"arm_{s}.flex": 5})
    p.update({k.replace("__", "."): v for k, v in kw.items()})
    return p


# Pose pertama idle, dipakai semua clip berdiri: bertumpu di kaki kanan, kaki
# kiri santai agak ke depan, bahu miring berlawanan dengan panggul.
STAND = pose(
    hip__x=-0.020, hip__y=0.004, hip__roll=3.6, hip__yaw=-3, hip__pitch=1,
    spine__roll=-3.4, spine__yaw=1.5, spine__pitch=1.5, chest__roll=-2.4, chest__yaw=2.5,
    chest__pitch=0.5, head__roll=2.2, head__yaw=3, head__pitch=2,
    foot_R__x=-0.004, foot_R__y=0.008, foot_R__yaw=8, foot_L__x=0.018, foot_L__y=-0.030, foot_L__yaw=17,
    arm_R__fwd=0, arm_R__out=16, arm_R__elbow=21, arm_L__fwd=4, arm_L__out=19, arm_L__elbow=28)

SIT = dict(STAND)
SIT.update({
    "hip.x": -0.004, "hip.y": SEAT_BACK, "hip.z": SEAT_HIP_Z, "hip.pitch": -9, "hip.roll": 0.8, "hip.yaw": -1,
    "spine.pitch": 10, "spine.roll": -0.8, "spine.yaw": 1, "chest.pitch": 5, "chest.roll": -1.2, "chest.yaw": 1,
    "head.pitch": 3, "head.roll": 1.5, "head.yaw": 2,
    "foot_R.pitch": -27, "foot_L.pitch": -20, "knee_L.out": 2, "knee_R.out": 6})


def hand(space, pos, fingers, palm, pole=(0.7, 0.45, -0.5)):
    return {"space": space, "pos": pos, "fingers": fingers, "palm": palm, "pole": pole}


def grip(space, center, thumb, palm, s, pole=(0.7, 0.45, -0.5), at=(0.066, 0.022)):
    """Tangan menggenggam batang: center di sumbu batang, thumb searah batang.

    at = letak sumbu batang dari pergelangan: sepanjang jari, lalu keluar telapak.
    """
    thumb, palm = unit(np.array(thumb, float)), np.array(palm, float)
    palm = unit(palm - thumb * palm.dot(thumb))
    fingers = np.cross(thumb, palm * SIGN[s])
    pos = np.array(center, float) - fingers * at[0] - palm * at[1]
    return hand(space, pos, fingers, palm, pole)


# Letak HP di tangan, dipakai juga oleh GRIPS.hp di engine/props.js. Bagian atas HP
# miring PHONE_TILT dari jari ke arah jempol, jadi jari menyilang di punggungnya dan
# ujungnya nongol di sisi seberang, persis orang memegang HP satu tangan.
PHONE_TILT = 55
PHONE_AT = (0.066, 0.016, 0.021)  # titik punggung HP: sepanjang jari, ke jempol, keluar telapak


def device(space, center, up, face, pole=(-0.85, 0.2, -0.55)):
    """Tangan kanan memegang HP. center titik tengah HP, up atasnya, face arah layar."""
    n, p = unit(np.array(face, float)), np.array(up, float)
    p = unit(p - n * p.dot(n))
    q, a = np.cross(n, p), np.radians(PHONE_TILT)
    fingers, thumb = np.cos(a) * p + np.sin(a) * q, np.sin(a) * p - np.cos(a) * q
    pos = np.array(center, float) - fingers * PHONE_AT[0] - thumb * PHONE_AT[1] - n * (PHONE_AT[2] + 0.007)
    return hand(space, pos, fingers, n, pole)


def spoon(space, tip, along, palm, pole=(-0.9, 0.25, -0.35)):
    """Sendok dijepit tangan kanan. along = arah gagang ke ujung sendok.

    Gagangnya miring 30 derajat dari jari ke arah jempol, seperti pegang pensil.
    """
    d = unit(np.array(along, float))
    n = np.array(palm, float)
    n = unit(n - d * n.dot(d))
    fingers = 0.862 * d - 0.507 * np.cross(-n, d)
    return hand(space, np.array(tip, float) - d * 0.125 - fingers * 0.08 - n * 0.015, fingers, n, pole)


def nudge(h, dx, dy, dz=0.0):
    return {**h, "pos": np.array(h["pos"], float) + np.array([dx, dy, dz])}


def mirror(h):
    m = lambda v: (-v[0], v[1], v[2])
    space = h["space"]
    if space[-2:] in ("_L", "_R"):
        space = space[:-1] + ("R" if space[-1] == "L" else "L")
    return {**{k: m(h[k]) for k in ("pos", "fingers", "palm", "pole")}, "space": space}


# Telapak rebah di paha, dekat lutut.
THIGH_L = hand("thigh_L", (0.122, -0.134, 0.466), (-0.22, 0.10, -1), (0.05, 1, 0.12), (0.9, 0.3, -0.35))
THIGH_R = hand("thigh_R", (-0.128, -0.132, 0.460), (0.32, 0.10, -1), (-0.05, 1, 0.12), (-0.9, 0.35, -0.35))


class Maker:
    """Pegangan bersama: rig buat membaca pose gantung, dan pembuat lapisan dasar."""

    def __init__(self, rig):
        self.rig = rig
        still = Clip("still", 0.2, False, STAND)
        still.shape = {"L": [(0, "relax")], "R": [(0, "relax")]}
        st = rig.solve(still)
        self.hang = {s: rig.read_hand(st, s) for s in SIDES}
        sit = Clip("sit", 0.2, False, SIT)
        sit.auto_height = False
        self.sit_feet = {s: rig.read_foot(rig.solve(sit), s) for s in SIDES}
        self.stand_z = float(st["P"]["hips"][0, 2] - rig.head["hips"][2])

    def standing(self, name, dur, loop, breaths, depth=1.0):
        c = Clip(name, dur, loop, STAND)
        if name in ("idle", "talk_a", "talk_b", "talk_big", "listen"):
            c.squeeze = 1 - 0.42 / dur
        self.breathe(c, breaths, depth)
        return c

    def breathe(self, c, count, depth=1.0):
        """Tarik napas lebih cepat dari buang napas, dan bahu telat sedikit dari dada."""
        period = c.dur / count

        def lung(shift):
            u = ((c.t - shift) % period) / period
            x = np.where(u < 0.42, 0.5 - 0.5 * np.cos(np.pi * u / 0.42),
                         0.5 + 0.5 * np.cos(np.pi * (u - 0.42) / 0.58))
            if not c.loop:
                x = x * np.clip(np.minimum(c.t, c.dur - c.t) / 0.4, 0, 1)
            return x * depth

        b, late = lung(0), lung(0.12 if c.loop else 0.0)
        c.add("chest.pitch", -2.0 * b).add("spine.pitch", 0.7 * b).add("head.pitch", -0.5 * late)
        for s, k in (("L", 1.0), ("R", 0.85)):
            c.add(f"shoulder_{s}.up", 2.6 * k * late).add(f"arm_{s}.out", 1.0 * k * late)
            c.add(f"ik_{s}.z", 0.004 * k * late)
        return c

    def shift(self, c, keys, delay=0.09):
        """Pindah tumpuan: 0 = kanan (pose dasar), 1 = kiri. Dada dan kepala menyusul."""
        w = c.curve(keys)
        c.add("shift", w)
        a, b, d = w, c.late("shift", delay), c.late("shift", delay * 2.2)
        c.add("hip.x", 0.040 * a).add("hip.roll", -6.8 * a).add("hip.yaw", 5 * a).add("hip.y", -0.012 * a)
        c.add("spine.roll", 6.0 * b).add("spine.yaw", -2.4 * b)
        c.add("chest.roll", 4.4 * d).add("chest.yaw", -4 * d).add("head.roll", -3.6 * d)
        c.add("knee_L.out", -3 * a).add("knee_R.out", 4 * a)
        c.add("arm_L.fwd", -3 * d).add("arm_R.fwd", 4 * d).add("arm_R.elbow", 5 * d).add("arm_L.elbow", -4 * d)
        return c

    def one_hand(self, c, s, keys):
        """Jalur tangan sekali jalan: berangkat dari gantung, pulang ke gantung."""
        c.hands[s] = [(0, self.hang[s])] + keys + [(c.dur, self.hang[s])]

    def one_hand_seated(self, c, s, keys):
        """Sama, tapi berangkat dan pulangnya dari paha."""
        rest = THIGH_L if s == "L" else THIGH_R
        c.hands[s] = [(0, rest)] + keys + [(c.dur, rest)]


MAKERS = {}


def clip(fn):
    MAKERS[fn.__name__] = fn
    return fn


# --- diam -----------------------------------------------------------------

@clip
def idle(m):
    c = m.standing("idle", 8, True, 2)
    m.shift(c, [(0, 0), (2.9, 0), (4.0, 1.06), (4.4, 1), (6.7, 1), (7.75, 0)])
    # Lirikan kecil: kepala bergerak cepat lalu diam, bukan mengayun terus.
    c.key("head.yaw", [(0, 0), (1.3, 0), (1.62, -11), (2.6, -10), (3.0, 1), (5.1, 0), (5.5, 9), (6.3, 8), (6.8, 0)])
    c.key("head.pitch", [(0, 0), (1.3, 0), (1.5, 2.5), (1.8, 0), (5.1, 0), (5.4, 3), (6.3, 2), (6.9, 0)])
    for i, s in enumerate(SIDES):
        c.noise(f"arm_{s}.fwd", 1.3, 10 + i).noise(f"arm_{s}.elbow", 1.8, 20 + i).noise(f"curl_{s}", 3.5, 30 + i)
    c.noise("head.roll", 0.8, 3).noise("chest.yaw", 0.6, 5)
    c.meta["accents"] = [1.35, 3.0, 5.15, 6.4]
    return c


@clip
def idle_tired(m):
    c = m.standing("idle_tired", 8, True, 2, 1.25)
    for k, v in {"spine.pitch": 7, "chest.pitch": 9, "head.pitch": 9, "hip.pitch": -4, "hip.y": -0.012,
                 "head.steady": 0.05}.items():
        c.add(k, v)
    for s in SIDES:
        c.add(f"shoulder_{s}.fwd", 9).add(f"shoulder_{s}.up", -6).add(f"arm_{s}.elbow", -4)
        c.add(f"arm_{s}.fwd", 10).add(f"arm_{s}.pron", 14)
    # Lututnya ikut malas: seluruh badan turun pelan lalu ditopang lagi.
    m.shift(c, [(0, 0), (3.3, 0), (4.9, 0.9), (7.0, 0.85), (7.9, 0)], 0.14)
    c.key("hip.z", [(0, -0.004), (3.2, -0.010), (4.2, -0.016), (5.2, -0.005), (6.8, -0.010)])
    # Ketiduran sedetik, lalu tersentak pelan.
    c.key("head.pitch", [(0, 0), (1.0, 1), (2.5, 9), (2.72, 9.5), (2.95, -3), (3.4, 0), (5.6, 2), (6.6, 5), (7.6, 0)])
    c.key("chest.pitch", [(0, 0), (2.5, 2.5), (2.75, 2.5), (3.05, -1.5), (3.7, 0), (6.4, 1.5)])
    c.key("head.roll", [(0, 0), (2.5, 3), (3.0, -1), (4.5, 0), (6.0, -3)])
    for i, s in enumerate(SIDES):
        c.noise(f"arm_{s}.fwd", 1.2, 40 + i).noise(f"curl_{s}", 3, 50 + i)
    c.shape = {"L": [(0, "soft")], "R": [(0, "relax")]}
    c.meta["accents"] = [2.75, 5.0]
    return c


@clip
def idle_hips(m):
    c = m.standing("idle_hips", 6, True, 2)
    on = hand("hips", (0.228, -0.008, 0.668), (-0.42, -0.82, -0.40), (-1, 0.35, 0.05), (0.92, 0.42, 0.1))
    off = hand("hips", (0.226, 0.004, 0.660), (-0.40, -0.80, -0.46), (-1, 0.35, 0.05), (0.92, 0.34, 0.1))
    c.hands = {"L": [(0, on)], "R": [(0, mirror(off))]}
    c.shape = {"L": [(0, "soft")], "R": [(0, "rest")]}
    c.drag = {s: c.drag[s] * 0.1 for s in SIDES}
    c.add("chest.pitch", -4).add("head.pitch", 3).add("spine.pitch", 1)
    c.key("hip.x", [(0, 0), (2.6, -0.005), (4.4, 0.004)]).key("hip.roll", [(0, 0), (2.6, 1.4), (4.4, -0.8)])
    c.key("spine.roll", [(0.1, 0), (2.7, -1.4), (4.5, 0.8)])
    # Ujung kaki kiri mengetuk tidak sabar; tumitnya tetap di lantai.
    c.key("foot_L.pitch", [(0, 0), (2.55, 0), (2.70, 15), (2.84, 0), (3.02, 0), (3.17, 17), (3.31, 0),
                           (3.49, 0), (3.64, 13), (3.78, 0), (5.9, 0)], 0.6)
    c.key("head.roll", [(0, 0), (1.6, 0), (2.1, -5), (4.2, -4.5), (4.8, 0)])
    c.key("head.yaw", [(0, 0), (1.6, 0), (2.0, -7), (4.2, -6), (4.8, 1), (5.6, 0)])
    c.key("chest.yaw", [(0, 0), (2.2, -2.5), (4.4, -2), (5.0, 0)])
    c.meta["accents"] = [1.7, 4.3]
    return c


# --- berjalan -------------------------------------------------------------

def gait(name, frames, cycles, stride, duty, *, bob=0.0, sway=0.016, list_=3.5, yaw=6, lean=2,
         arm=22, arm_base=2, elbow=26, elbow_swing=14, out=17, twist=10, strike=18, off=-46, lift=0.028,
         narrow=0.018, toe_out=7, slouch=0.0, seed=1, low=0.05, reach=0.46):
    """Mesin langkah. Kaki yang menapak bergerak mundur dengan kecepatan tetap,
    persis lawan dari laju aktor, jadi tidak ada geseran di lantai."""
    dur = frames * cycles / 30
    p0 = pose(**{"head__steady": 0.85, "hip__pitch": lean, "spine__pitch": 1 + slouch * 0.5,
                 "chest__pitch": 1 + slouch * 0.6, "head__pitch": 1 + slouch * 0.5, "head__roll": 0.6})
    c = Clip(name, dur, True, p0)
    c.auto_height = "locomotion"
    cyc = frames / 30
    c.speed = stride / cyc
    phase = c.t / cyc
    tau = 2 * np.pi
    travel = stride * duty
    # Variasi kecil antar siklus: langkah orang tidak pernah kembar.
    vary = Clip("v", dur, True, {}).noise("a", 1, seed, 1, 3).noise("b", 1, seed + 9, 1, 3)
    va, vb = vary["a"], vary["b"]

    for s, offset in (("L", 0.0), ("R", 0.5)):
        g, p = SIGN[s], (phase - offset) % 1.0
        u = np.clip((p - duty) / (1 - duty), 0, 1)
        y0, y1, mm = travel - reach * travel, -reach * travel, stride * (1 - duty)
        swing = ((2*u**3 - 3*u**2 + 1) * y0 + (u**3 - 2*u**2 + u) * mm + (3*u**2 - 2*u**3) * y1 + (u**3 - u**2) * mm)
        c[f"foot_{s}.y"][:] = np.where(p < duty, y1 + stride * p, swing)
        c[f"foot_{s}.lift"][:] = lift * np.sin(np.pi * u ** 0.85) ** 2
        flat_at = 0.11 if strike > 0 else 0.0
        keys = [(0, strike), (flat_at, 0), (duty * 0.50, 0), (duty * 0.76, off * 0.30), (duty, off),
                (duty + (1 - duty) * 0.24, off * 0.92), (duty + (1 - duty) * 0.62, off * 0.12),
                (duty + (1 - duty) * 0.88, strike * 1.12)]
        c[f"foot_{s}.pitch"][:] = pchip(*zip(*keys), p, 1.0)
        c[f"foot_{s}.flat"][:] = pchip([0, duty, duty + (1 - duty) * 0.5, 0.97], [1, 1, 0.25, 1], p, 1.0)
        c[f"foot_{s}.x"][:] = -narrow
        c[f"foot_{s}.air"][:] = p >= duty
        c[f"foot_{s}.yaw"][:] = toe_out + (1.5 if s == "R" else 0)
        c[f"knee_{s}.out"][:] = 2
        # Lengan ayun berlawanan dengan kaki yang sama, siku menyusul telat.
        k = 1.0 if s == "L" else 0.88
        amp = arm * k * (1 + 0.07 * va)
        sw = -np.cos(tau * (p - 0.03))
        c[f"arm_{s}.fwd"][:] = arm_base + amp * sw
        c[f"arm_{s}.elbow"][:] = elbow * (1 if s == "L" else 0.92) + elbow_swing * -np.cos(tau * (p - 0.10)) * k
        c[f"arm_{s}.out"][:] = out + 2.0 * np.cos(tau * (p - 0.2)) + (1 if s == "L" else 0)
        c[f"arm_{s}.twist"][:] = twist + 8 * sw
        c[f"arm_{s}.pron"][:] = 20 - 8 * sw
        c[f"shoulder_{s}.fwd"][:] = 5 * sw * arm / 22 + slouch * 0.9
        c[f"shoulder_{s}.up"][:] = 1.6 * np.cos(2 * tau * (phase - 0.12)) - slouch * 0.5
        # Selang kontak buat runtime, dipotong kalau melewati ujung loop.
        spans = []
        for i in range(-1, cycles + 1):
            a, b = (i + offset) * cyc, (i + offset + duty) * cyc
            a, b = max(a, 0), min(b, dur)
            if b - a > 1e-6:
                spans.append([round(a, 4), round(b, 4)])
        c.contacts[s] = spans

    c.add("hip.x", sway * np.sin(tau * (phase - 0.05)))
    c.add("hip.z", -bob * np.cos(2 * tau * (phase - low)))
    c.add("hip.y", 0.004 * np.sin(2 * tau * (phase - 0.02)))
    c.add("hip.roll", -list_ * np.sin(tau * (phase + 0.02)))
    c.add("hip.yaw", -yaw * np.cos(tau * (phase - 0.02)))
    c.add("hip.pitch", 1.2 * np.cos(2 * tau * (phase - 0.08)))
    c.add("spine.roll", list_ * 0.75 * np.sin(tau * (phase - 0.01)))
    c.add("spine.yaw", yaw * 0.9 * np.cos(tau * (phase - 0.05)))
    c.add("chest.roll", list_ * 0.55 * np.sin(tau * (phase - 0.05)))
    c.add("chest.yaw", yaw * 0.85 * np.cos(tau * (phase - 0.08)))
    c.add("chest.pitch", 1.3 * np.cos(2 * tau * (phase - 0.16)))
    c.add("head.pitch", 1.1 * np.cos(2 * tau * (phase - 0.24)) + 0.8 * vb)
    c.add("head.yaw", 2.2 * va).add("head.roll", 1.0 * np.sin(tau * (phase - 0.16)) + 0.7 * vb)
    c.meta.update(cycle=round(cyc, 4), stride=stride)
    return c


@clip
def walk(m):
    return gait("walk", 29, 2, 0.62, 0.61)


@clip
def walk_tired(m):
    c = gait("walk_tired", 38, 2, 0.47, 0.66, sway=0.022, list_=4.5, yaw=4.5, lean=4, arm=11,
             arm_base=9, elbow=17, elbow_swing=6, strike=9, off=-34, lift=0.021, slouch=9, toe_out=11, seed=4)
    c.add("head.steady", -0.55).add("head.pitch", 4)
    # Kaki kanan diseret sedikit lebih rendah dari yang kiri.
    c["foot_R.lift"][:] *= 0.9
    c.key("head.pitch", [(0, 0), (1.1, 4), (1.9, 1)])
    return c


@clip
def walk_brisk(m):
    return gait("walk_brisk", 22, 2, 0.76, 0.57, sway=0.012, list_=4, yaw=9, lean=6, arm=31,
                arm_base=0, elbow=52, elbow_swing=20, out=15, twist=26, strike=21, off=-52, lift=0.034, seed=7)


@clip
def run(m):
    # Waktu menapak dipendekkan sampai 27% siklus: kaki penumpu jadi lebih lurus
    # dan ada empat frame penuh kedua kaki lepas dari tanah.
    c = gait("run", 18, 2, 1.06, 0.27, bob=0.034, sway=0.008, list_=4, yaw=11, lean=7, arm=40, arm_base=-10,
             elbow=88, elbow_swing=-6, out=17, twist=14, strike=6, off=-56, lift=0.066, narrow=0.028,
             toe_out=4, seed=11, low=0.135, reach=0.42)
    c.pendulum = "stance"
    c.add("spine.pitch", 3).add("head.pitch", -3)
    for s in SIDES:
        c.shape[s] = [(0, "grip")]
        # Tumit menyepak ke belakang di awal ayunan.
        p = (c.t / 0.6 - (0 if s == "L" else 0.5)) % 1.0
        c.add(f"foot_{s}.lift", 0.054 * np.exp(-((p - 0.62) / 0.13) ** 2))
    return c


@clip
def carry_walk(m):
    c = gait("carry_walk", 31, 2, 0.50, 0.63, sway=0.018, list_=3.5, yaw=4, lean=-3, arm=0,
             strike=13, off=-38, lift=0.020, seed=15)
    c.add("spine.pitch", -3).add("chest.pitch", -3).add("head.pitch", 5).add("chest.yaw", -c["chest.yaw"] * 0.4)
    # Kardus ditopang dari bawah, menempel di perut, tertinggal sedikit dari langkah.
    left = hand("chest", (0.165, -0.265, 0.735), (-0.35, -0.90, 0.10), (-0.35, 0.10, 0.95), (0.55, 0.6, -0.6))
    c.hands = {"L": [(0, left)], "R": [(0, mirror({**left, "pos": (0.160, -0.262, 0.728)}))]}
    c.shape = {s: [(0, "rest")] for s in SIDES}
    sway = 0.006 * np.cos(4 * np.pi * (c.t / (31 / 30) - 0.18))
    for s in SIDES:
        c.add(f"ik_{s}.z", sway)
        c.drag[s] *= 0.15
    c.meta["prop"] = {"box_center_chest": [0, -0.30, 0.86], "box_size": [0.30, 0.22, 0.22]}
    return c


# --- duduk ----------------------------------------------------------------

def seat_meta(c):
    # Kaki tokohnya pendek, jadi duduknya agak di depan mark supaya paha tidak
    # memotong bibir kursi. root_from_mark = jarak root ke depan dari mark_seat.
    c.meta["seat"] = {"height": 0.34, "hip_back": SEAT_BACK, "root_from_mark": SEAT_BACK + 0.09}


def seated(m, name, dur, loop, breaths, depth=1.0):
    c = Clip(name, dur, loop, SIT)
    c.auto_height = False
    m.breathe(c, breaths, depth)
    c.hands = {"L": [(0, THIGH_L)], "R": [(0, THIGH_R)]}
    c.shape = {s: [(0, "rest")] for s in SIDES}
    c.drag = {s: c.drag[s] * 0.2 for s in SIDES}
    seat_meta(c)
    return c


@clip
def sit_idle(m):
    c = seated(m, "sit_idle", 7, True, 2)
    c.key("hip.x", [(0, 0), (2.4, 0), (3.3, 0.012), (5.6, 0.010), (6.6, 0)])
    c.key("hip.roll", [(0, 0), (2.4, 0), (3.3, 2.0), (5.6, 1.8), (6.6, 0)])
    c.key("spine.roll", [(0, 0), (2.5, 0), (3.45, -2.6), (5.7, -2.3), (6.7, 0)])
    c.key("chest.yaw", [(0, 0), (1.0, 0), (1.6, -3), (2.8, -2), (3.8, 3), (5.4, 2), (6.4, 0)])
    c.key("head.yaw", [(0, 0), (0.8, 0), (1.15, -12), (2.5, -11), (2.9, 2), (4.4, 1), (4.8, 10), (5.6, 9), (6.1, 0)])
    c.key("head.pitch", [(0, 0), (0.8, 0), (1.0, 3), (1.3, 0), (4.4, 0), (4.7, 4), (5.6, 3), (6.2, 0)])
    # Jempol dan jari kiri mengetuk paha dua kali.
    c.key("curl_L", [(0, 0), (3.6, 0), (3.72, -14), (3.84, 2), (3.98, -12), (4.12, 0), (6.9, 0)], 0.6)
    c.noise("head.roll", 1.0, 61)
    c.meta["accents"] = [0.85, 2.6, 4.45, 5.7]
    return c


def between(c, k, a, b, keys):
    """Kanal bergerak dari nilai a ke b mengikuti kunci pecahan 0..1 (boleh lewat)."""
    c[k][:] = a + (b - a) * c.curve(keys)


@clip
def sit_down(m):
    c = Clip("sit_down", 1.7, False, STAND)
    c.auto_height = False
    z0 = m.stand_z
    for k in CHANNELS:
        if SIT[k] != STAND[k] and not k.startswith("hip.") and not k.endswith(".pitch"):
            between(c, k, STAND[k], SIT[k], [(0, 0), (0.15, 0), (1.0, 1), (1.7, 1)])
    for k in ("hip.x", "hip.roll", "hip.yaw"):
        between(c, k, STAND[k], SIT[k], [(0, 0), (0.45, 1), (1.7, 1)])
    # Pantat mundur dulu, baru turun. Mendarat 1,02 dtk, memantul sedikit, diam.
    between(c, "hip.y", STAND["hip.y"], SEAT_BACK, [(0, 0), (0.12, -0.03), (0.60, 0.62), (0.98, 1), (1.7, 1)])
    between(c, "hip.z", z0, SEAT_HIP_Z, [(0, 0), (0.10, 0), (0.55, 0.36), (0.98, 1.05), (1.14, 0.95), (1.32, 1), (1.7, 1)])
    c["hip.pitch"][:] = c.curve([(0, STAND["hip.pitch"]), (0.62, 27), (0.95, 19), (1.42, -11), (1.7, SIT["hip.pitch"])])
    c["spine.pitch"][:] = c.curve([(0, STAND["spine.pitch"]), (0.5, 9), (0.98, 13), (1.45, 8.5), (1.7, SIT["spine.pitch"])])
    c["chest.pitch"][:] = c.curve([(0, STAND["chest.pitch"]), (0.6, 5), (1.03, 11), (1.38, 3.5), (1.7, SIT["chest.pitch"])])
    c["head.pitch"][:] = c.curve([(0, STAND["head.pitch"]), (0.30, 9), (0.75, -3), (1.08, 8), (1.38, 1.5), (1.7, SIT["head.pitch"])])
    c.key("head.yaw", [(0, 0), (0.08, 0), (0.32, 17), (0.55, 14), (0.95, 0), (1.7, 0)])
    c.key("chest.yaw", [(0, 0), (0.12, 0), (0.42, 6), (0.95, 0), (1.7, 0)])
    # Tumit baru terangkat waktu lutut sudah melewati ujung kaki.
    for s in SIDES:
        c[f"foot_{s}.pitch"][:] = c.curve([(0, 0), (0.55, 0), (1.0, SIT[f"foot_{s}.pitch"] * 1.08), (1.3, SIT[f"foot_{s}.pitch"]), (1.7, SIT[f"foot_{s}.pitch"])])
    out = hand("chest", (0.285, -0.10, 0.665), (0.12, -0.55, -0.85), (-0.7, 0.5, -0.5), (0.7, 0.6, -0.3))
    c.hands["L"] = [(0, m.hang["L"]), (0.55, out), (1.12, THIGH_L), (1.7, THIGH_L)]
    c.hands["R"] = [(0, m.hang["R"]), (0.48, mirror(out)), (1.02, THIGH_R), (1.7, THIGH_R)]
    c.shape = {s: [(0, "relax"), (0.5, "soft"), (1.15, "rest"), (1.7, "rest")] for s in SIDES}
    c.drag = {s: 0.7 - 0.5 * np.clip(c.t - 0.4, 0, 1) for s in SIDES}
    seat_meta(c)
    c.meta["events"] = {"seat_contact": 0.96}
    return c


@clip
def stand_up(m):
    c = Clip("stand_up", 1.6, False, SIT)
    c.auto_height = False
    z0 = m.stand_z
    for k in CHANNELS:
        if SIT[k] != STAND[k] and not k.startswith("hip.") and not k.endswith(".pitch"):
            between(c, k, SIT[k], STAND[k], [(0, 0), (0.45, 0), (1.35, 1), (1.6, 1)])
    for k in ("hip.x", "hip.roll", "hip.yaw"):
        between(c, k, SIT[k], STAND[k], [(0, 0), (0.85, 0), (1.45, 1), (1.6, 1)])
    # Badan condong dulu sampai beratnya di atas kaki, baru lutut mendorong naik.
    between(c, "hip.y", SEAT_BACK, STAND["hip.y"], [(0, 0), (0.30, 0.04), (0.62, 0.36), (1.12, 1.05), (1.4, 1), (1.6, 1)])
    between(c, "hip.z", SEAT_HIP_Z, z0, [(0, 0), (0.25, -0.03), (0.48, 0.03), (0.95, 0.78), (1.22, 0.995), (1.45, 1), (1.6, 1)])
    c["hip.pitch"][:] = c.curve([(0, SIT["hip.pitch"]), (0.12, -11), (0.58, 27), (0.90, 17), (1.28, -1.5), (1.6, STAND["hip.pitch"])])
    c["spine.pitch"][:] = c.curve([(0, SIT["spine.pitch"]), (0.45, 13), (0.95, 7), (1.32, 0), (1.6, STAND["spine.pitch"])])
    c["chest.pitch"][:] = c.curve([(0, SIT["chest.pitch"]), (0.5, 9), (1.0, 5), (1.36, -1.5), (1.6, STAND["chest.pitch"])])
    c["head.pitch"][:] = c.curve([(0, SIT["head.pitch"]), (0.22, 8), (0.62, -6), (1.1, 4), (1.6, STAND["head.pitch"])])
    for s in SIDES:
        f = SIT[f"foot_{s}.pitch"]
        c[f"foot_{s}.pitch"][:] = c.curve([(0, f), (0.22, f), (0.62, 0), (1.6, 0)])
    push = {"L": {**THIGH_L, "pole": (0.9, 0.55, 0.0)}, "R": {**THIGH_R, "pole": (-0.9, 0.55, 0.0)}}
    trail = hand("chest", (0.275, -0.05, 0.655), (0.20, -0.35, -0.95), (-0.8, 0.4, -0.4), (0.7, 0.5, -0.4))
    c.hands["L"] = [(0, THIGH_L), (0.55, push["L"]), (1.05, trail), (1.6, m.hang["L"])]
    c.hands["R"] = [(0, THIGH_R), (0.62, push["R"]), (1.12, mirror(trail)), (1.6, m.hang["R"])]
    c.shape = {s: [(0, "rest"), (0.6, "rest"), (1.1, "soft"), (1.6, "relax")] for s in SIDES}
    c.drag = {s: 0.2 + 0.5 * np.clip(c.t - 0.6, 0, 1) for s in SIDES}
    seat_meta(c)
    c.meta["events"] = {"seat_release": 0.50}
    return c


# --- ngobrol --------------------------------------------------------------

def speech(c, seed, amount=1.0):
    """Kepala orang ngomong: aksen kecil tak beraturan, bukan ayunan rata."""
    c.noise("head.pitch", 1.7 * amount, seed, 3, 9).noise("head.yaw", 1.8 * amount, seed + 1, 1, 6)
    c.noise("head.roll", 1.4 * amount, seed + 2, 1, 5).noise("chest.yaw", 0.9 * amount, seed + 3, 1, 4)
    c.noise("chest.pitch", 0.6 * amount, seed + 4, 2, 5)


def beat(c, ch, times, amp, rise=0.10, fall=0.26):
    """Ketukan: turun cepat, balik pelan."""
    keys = [(0, 0)]
    for i, (t, a) in enumerate(times):
        keys += [(max(t - rise, keys[-1][0] + 0.02), 0), (t, amp * a), (t + fall, 0)]
    keys.append((c.dur - 0.01, 0))
    c.key(ch, keys, 0.8)


@clip
def talk_a(m):
    c = m.standing("talk_a", 6, True, 2, 0.8)
    speech(c, 101)
    m.shift(c, [(0, 0), (1.9, 0), (2.9, 0.75), (4.5, 0.7), (5.6, 0)])
    # Tangan kanan terbuka di depan perut, menekan tiap poin, lalu turun lagi.
    ready = hand("chest", (-0.235, -0.215, 0.775), (0.10, -0.90, 0.22), (0.62, 0.15, 0.75), (-0.75, 0.5, -0.5))
    offer = hand("chest", (-0.285, -0.265, 0.810), (-0.18, -0.92, 0.18), (0.30, -0.05, 0.95), (-0.8, 0.45, -0.4))
    turn = hand("chest", (-0.200, -0.235, 0.795), (0.38, -0.86, 0.25), (0.75, 0.40, 0.45), (-0.8, 0.45, -0.4))
    c.hands["R"] = [(0, m.hang["R"]), (0.35, m.hang["R"]), (0.85, ready), (1.45, ready), (1.85, offer), (2.75, offer),
                    (3.2, turn), (3.9, turn), (4.25, offer), (4.6, offer), (5.35, m.hang["R"])]
    c.shape["R"] = [(0, "relax"), (0.5, "relax"), (0.95, "soft"), (1.9, "open"), (2.8, "open"), (3.25, "soft"), (3.9, "soft"),
                    (4.3, "open"), (5.2, "relax")]
    hits = [(1.12, 1), (1.98, 0.8), (3.42, 1.1), (4.36, 0.7)]
    beat(c, "ik_R.z", hits, -0.030)
    beat(c, "ik_R.y", hits, -0.016)
    beat(c, "head.pitch", [(t + 0.05, a) for t, a in hits], 4.0)
    beat(c, "chest.pitch", hits, 1.4)
    c.key("chest.yaw", [(0, 0), (0.5, 0), (1.0, 4), (2.2, 5), (3.3, -1), (4.4, 3), (5.5, 0)])
    c.key("head.roll", [(0, 0), (1.5, 0), (2.0, -5), (2.9, -4), (3.4, 3), (4.4, 2), (5.4, 0)])
    c.key("arm_L.elbow", [(0, 0), (0.7, 0), (1.3, 7), (3.0, 6), (4.0, 11), (5.4, 0)])
    c.meta["accents"] = [t for t, _ in hits]
    return c


@clip
def talk_b(m):
    c = m.standing("talk_b", 6.4, True, 2, 0.8)
    speech(c, 131)
    m.shift(c, [(0, 0), (0.5, 0), (1.5, 0.85), (3.9, 0.8), (5.0, 0.1), (6.2, 0)])
    # Kiri memimpin, kanan menyusul setengah ketukan: "di satu sisi... di sisi lain".
    cup = hand("chest", (0.215, -0.235, 0.755), (-0.12, -0.92, 0.12), (-0.35, -0.02, 0.95), (0.75, 0.5, -0.5))
    wide = hand("chest", (0.310, -0.215, 0.790), (0.35, -0.86, 0.15), (-0.18, -0.12, 0.96), (0.7, 0.55, -0.5))
    near = hand("chest", (0.120, -0.265, 0.800), (-0.58, -0.76, 0.12), (-0.40, 0.60, 0.55), (0.85, 0.35, -0.45))
    c.hands["L"] = [(0, m.hang["L"]), (0.2, m.hang["L"]), (0.75, cup), (1.05, cup), (1.5, wide), (2.3, wide), (2.8, near),
                    (3.9, near), (4.35, wide), (4.8, wide), (5.6, m.hang["L"])]
    c.hands["R"] = [(0, m.hang["R"]), (1.9, m.hang["R"]), (2.45, mirror(cup)), (2.7, mirror(cup)), (3.1, mirror(wide)),
                    (3.8, mirror(wide)), (4.3, mirror(cup)), (4.7, mirror(cup)), (5.45, m.hang["R"])]
    c.shape["L"] = [(0, "relax"), (0.8, "soft"), (1.5, "open"), (2.3, "open"), (2.9, "soft"), (4.0, "soft"), (4.4, "open"), (5.5, "relax")]
    c.shape["R"] = [(0, "relax"), (2.0, "relax"), (3.1, "open"), (3.8, "open"), (4.4, "soft"), (5.4, "relax")]
    beat(c, "ik_L.z", [(0.98, 0.8), (1.66, 1), (3.35, 0.6), (4.45, 0.9)], -0.028)
    beat(c, "ik_R.z", [(3.22, 1), (4.48, 0.7)], -0.028)
    beat(c, "head.pitch", [(1.70, 1), (3.27, 0.9), (4.50, 0.7)], 4.2)
    c.key("chest.yaw", [(0, 0), (0.4, 0), (1.5, 6), (2.3, 5), (3.1, -6), (3.9, -5), (4.6, 1), (5.8, 0)])
    c.key("head.yaw", [(0, 0), (0.5, 0), (1.4, 7), (2.3, 6), (2.9, -9), (3.9, -8), (4.5, 1), (5.8, 0)])
    c.key("head.roll", [(0, 0), (1.6, 4), (2.4, 3), (3.2, -5), (4.0, -4), (4.8, 0)])
    c.meta["accents"] = [1.66, 3.22, 4.46]
    return c


@clip
def talk_big(m):
    c = m.standing("talk_big", 5, True, 2, 1.0)
    speech(c, 151, 1.6)
    m.shift(c, [(0, 0), (0.6, 0), (1.15, 1.1), (2.2, 1.0), (2.9, -0.15), (3.9, 0.1), (4.7, 0)], 0.07)
    load = hand("chest", (0.150, -0.245, 0.815), (-0.55, -0.70, 0.45), (-0.45, 0.62, 0.35), (0.9, 0.3, -0.35))
    burst = hand("chest", (0.405, -0.150, 1.020), (0.55, -0.35, 0.78), (-0.15, -0.82, 0.30), (0.55, 0.45, -0.7))
    high = hand("chest", (0.330, -0.235, 1.075), (0.20, -0.45, 0.90), (-0.35, -0.80, 0.30), (0.75, 0.3, -0.6))
    low = hand("chest", (0.350, -0.205, 0.830), (0.50, -0.80, 0.05), (-0.15, -0.20, 0.95), (0.65, 0.55, -0.5))
    c.hands["L"] = [(0, m.hang["L"]), (0.12, m.hang["L"]), (0.55, load), (0.70, load), (1.05, burst), (1.7, burst), (2.1, low),
                    (2.5, low), (2.85, load), (3.2, high), (3.65, high), (4.45, m.hang["L"])]
    c.hands["R"] = [(0, m.hang["R"]), (0.10, m.hang["R"]), (0.52, mirror(load)), (0.66, mirror(load)), (0.98, mirror(burst)),
                    (1.6, mirror(burst)), (2.15, mirror(load)), (2.55, mirror(high)), (2.95, mirror(high)), (3.35, mirror(low)),
                    (3.8, mirror(low)), (4.6, m.hang["R"])]
    for s in SIDES:
        c.shape[s] = [(0, "relax"), (0.6, "soft"), (1.05, "open"), (1.7, "open"), (2.6, "soft"), (3.2, "open"), (3.7, "open"), (4.5, "relax")]
    beat(c, "ik_L.z", [(1.35, 0.8), (2.25, 1), (3.42, 1)], -0.035)
    beat(c, "ik_R.z", [(1.30, 0.8), (2.72, 1), (3.50, 0.8)], -0.035)
    # Turun mengumpulkan tenaga, lalu badan ikut melonjak.
    c.key("hip.z", [(0, 0), (0.25, 0), (0.62, -0.030), (1.0, 0.0), (1.2, -0.012), (1.5, 0), (2.45, -0.016), (2.75, 0), (4.0, 0)])
    c.key("chest.pitch", [(0, 0), (0.3, 0), (0.64, 9), (1.05, -8), (1.7, -5), (2.4, 5), (2.9, -3), (3.3, 3), (4.4, 0)])
    c.key("spine.pitch", [(0, 0), (0.58, 6), (1.0, -4), (1.7, -2), (2.4, 3), (3.4, 1), (4.4, 0)])
    c.key("head.pitch", [(0, 0), (0.66, 8), (1.12, -10), (1.7, -6), (2.45, 5), (2.9, -4), (3.5, 3), (4.5, 0)])
    c.key("chest.yaw", [(0, 0), (0.6, -5), (1.2, 4), (2.2, 9), (2.8, -9), (3.7, -5), (4.6, 0)])
    c.key("head.yaw", [(0, 0), (0.6, -4), (1.3, 3), (2.2, 12), (2.7, -11), (3.6, -7), (4.5, 0)])
    c.key("head.roll", [(0, 0), (1.2, 5), (2.3, -4), (3.0, 6), (3.8, 3), (4.6, 0)])
    c.meta["accents"] = [1.0, 2.25, 2.7, 3.4]
    return c


@clip
def listen(m):
    c = m.standing("listen", 7, True, 2, 0.9)
    m.shift(c, [(0, 0), (2.6, 0), (3.7, 0.95), (5.7, 0.9), (6.8, 0)], 0.12)
    # Condong sedikit, kepala miring, dan dua kali mengangguk dengan irama beda.
    c.key("hip.pitch", [(0, 0), (1.0, 2.5), (5.5, 2), (6.7, 0)])
    c.key("head.roll", [(0, 0), (0.6, 0), (1.3, 6), (2.9, 5.5), (3.9, -5), (5.6, -4), (6.5, 0)])
    c.key("head.yaw", [(0, 0), (0.6, 0), (1.2, -4), (3.0, -3), (3.9, 4), (5.6, 3), (6.6, 0)])
    c.key("head.pitch", [(0, 0), (1.7, 0), (1.86, -2), (2.06, 9), (2.30, 1), (2.50, 6), (2.80, 0), (4.6, 0), (4.8, -1.5),
                         (5.10, 10), (5.55, 0), (6.8, 0)], 0.9)
    c.key("chest.pitch", [(0, 0), (1.8, 0), (2.12, 1.4), (2.6, 0.6), (4.7, 0), (5.15, 1.6), (5.8, 0)])
    # Tangan kiri naik memegang pergelangan kanan di depan perut lalu lepas lagi.
    hold = hand("chest", (0.070, -0.222, 0.690), (-0.85, -0.28, -0.35), (-0.15, 0.95, -0.15), (0.9, 0.3, -0.3))
    held = hand("chest", (-0.075, -0.232, 0.655), (0.62, -0.25, -0.72), (0.45, 0.80, 0.15), (-0.9, 0.3, -0.3))
    c.hands["L"] = [(0, m.hang["L"]), (0.3, m.hang["L"]), (1.25, hold), (5.6, hold), (6.6, m.hang["L"])]
    c.hands["R"] = [(0, m.hang["R"]), (0.2, m.hang["R"]), (1.05, held), (5.7, held), (6.7, m.hang["R"])]
    c.shape["L"] = [(0, "relax"), (0.8, "soft"), (1.4, "relax"), (5.6, "relax")]
    c.noise("head.yaw", 0.8, 71).noise("curl_R", 2.5, 73)
    c.meta["accents"] = [2.06, 3.3, 5.10]
    return c


# --- isyarat sekali jalan -------------------------------------------------

@clip
def wave(m):
    c = m.standing("wave", 2.6, False, 1, 0.6)
    up = hand("chest", (-0.385, -0.120, 1.105), (-0.10, -0.12, 1), (0.05, -1, -0.05), (-0.72, 0.35, -0.75))
    tilt_out = hand("chest", (-0.440, -0.118, 1.070), (-0.66, -0.12, 0.85), (0.05, -1, -0.10), (-0.72, 0.35, -0.75))
    tilt_in = hand("chest", (-0.342, -0.130, 1.112), (0.36, -0.12, 1), (0.05, -1, -0.10), (-0.72, 0.35, -0.75))
    via = hand("chest", (-0.330, -0.200, 0.860), (-0.15, -0.75, 0.40), (0.55, -0.45, -0.10), (-0.75, 0.45, -0.5))
    m.one_hand(c, "R", [(0.10, m.hang["R"]), (0.32, via), (0.58, tilt_out), (0.78, tilt_in), (1.00, tilt_out), (1.20, tilt_in),
                        (1.42, tilt_out), (1.62, up), (1.76, up), (2.12, via)])
    c.shape["R"] = [(0, "relax"), (0.35, "soft"), (0.6, "open"), (1.7, "open"), (2.1, "soft"), (2.6, "relax")]
    # Badan condong menjauh dari tangan yang naik.
    c.key("chest.roll", [(0, 0), (0.12, -1.5), (0.55, 5), (1.5, 4), (2.3, -0.5), (2.6, 0)])
    c.key("spine.roll", [(0, 0), (0.45, 3), (1.6, 2.5), (2.2, 0), (2.6, 0)])
    c.key("head.roll", [(0, 0), (0.15, 0), (0.7, -6), (1.6, -5), (2.3, 0), (2.6, 0)])
    c.key("head.pitch", [(0, 0), (0.12, 2), (0.45, -5), (1.0, -3), (2.2, 0), (2.6, 0)])
    c.key("hip.x", [(0, 0), (0.5, 0.008), (1.7, 0.006), (2.4, 0), (2.6, 0)])
    c.key("chest.yaw", [(0, 0), (0.5, 5), (1.6, 4), (2.3, 0), (2.6, 0)])
    c.meta["accents"] = [0.2, 1.7]
    return c


@clip
def point(m):
    c = m.standing("point", 2.2, False, 1, 0.5)
    load = hand("chest", (-0.255, -0.125, 0.820), (0.05, -0.85, 0.40), (0.75, 0.20, -0.30), (-0.8, 0.5, -0.2))
    aim = hand("chest", (-0.245, -0.345, 0.985), (-0.12, -1, 0.10), (0.55, 0.05, -0.85), (-0.75, 0.2, -0.65))
    over = {**aim, "pos": (-0.250, -0.362, 1.005)}
    m.one_hand(c, "R", [(0.08, m.hang["R"]), (0.34, load), (0.56, over), (0.70, aim), (1.00, aim), (1.10, {**aim, "pos": (-0.245, -0.330, 0.975)}),
                        (1.22, over), (1.36, aim), (1.52, aim), (1.92, hand("chest", (-0.29, -0.11, 0.72), (-0.05, -0.5, -0.8), (0.8, 0.1, -0.4), (-0.7, 0.5, -0.5)))])
    c.shape["R"] = [(0, "relax"), (0.30, "fist"), (0.52, "point"), (1.5, "point"), (1.95, "soft"), (2.2, "relax")]
    c.key("chest.yaw", [(0, 0), (0.10, 0), (0.32, -5), (0.60, 9), (1.5, 8), (2.0, 0), (2.2, 0)])
    c.key("spine.yaw", [(0, 0), (0.28, -2), (0.56, 4), (1.5, 3.5), (2.0, 0), (2.2, 0)])
    c.key("hip.y", [(0, 0), (0.3, 0.008), (0.6, -0.014), (1.5, -0.012), (2.0, 0), (2.2, 0)])
    c.key("hip.pitch", [(0, 0), (0.3, -1.5), (0.6, 3), (1.5, 2.5), (2.05, 0), (2.2, 0)])
    # Mata dan kepala menemukan sasaran lebih dulu dari jarinya.
    c.key("head.yaw", [(0, 0), (0.06, 0), (0.28, -9), (1.4, -8), (1.9, 0), (2.2, 0)])
    c.key("head.pitch", [(0, 0), (0.6, 0), (0.72, 4), (0.9, 0), (1.1, -1), (1.25, 4), (1.45, 0), (2.2, 0)])
    c.key("arm_L.fwd", [(0, 0), (0.34, 4), (0.64, -9), (1.5, -7), (2.05, 1), (2.2, 0)])
    c.meta["accents"] = [0.10, 1.24]
    c.meta["events"] = {"point_hit": 0.58}
    return c


@clip
def laugh(m):
    c = m.standing("laugh", 3.2, False, 1, 0.3)
    # Tawa meledak ke belakang, melipat ke depan, lalu reda dengan kekeh yang makin jarang.
    c.key("spine.pitch", [(0, 0), (0.18, 4), (0.48, -7), (0.95, -5), (1.45, 11), (2.1, 9), (2.8, 0), (3.2, 0)])
    c.key("chest.pitch", [(0, 0), (0.20, 6), (0.52, -11), (0.95, -8), (1.5, 12), (2.1, 10), (2.85, -1), (3.2, 0)])
    c.key("head.pitch", [(0, 0), (0.22, 7), (0.60, -15), (1.0, -12), (1.6, 11), (2.15, 8), (2.7, -4), (3.2, 0)])
    c.key("hip.z", [(0, 0), (0.2, -0.012), (0.45, 0), (0.95, 0), (1.45, -0.030), (2.1, -0.024), (2.8, 0), (3.2, 0)])
    c.key("hip.y", [(0, 0), (0.48, -0.016), (0.95, -0.010), (1.45, 0.026), (2.1, 0.022), (2.8, 0), (3.2, 0)])
    c.key("head.roll", [(0, 0), (0.6, 5), (1.0, 2), (1.6, -6), (2.2, -4), (2.9, 0), (3.2, 0)])
    c.key("chest.yaw", [(0, 0), (0.6, -4), (1.5, 6), (2.2, 5), (2.9, 0), (3.2, 0)])
    t = c.t
    power = np.interp(t, [0, 0.35, 0.55, 1.5, 2.3, 2.75, 3.2], [0, 0, 1, 0.9, 0.35, 0, 0])
    phase = np.cumsum(np.interp(t, [0, 0.4, 1.5, 2.5, 3.2], [5.4, 5.4, 4.9, 3.6, 3.0])) / 30
    shake = -np.cos(2 * np.pi * phase) * power
    c.add("chest.pitch", 1.7 * shake).add("shake", shake)
    late = c.late("shake", 0.05)
    c.add("head.pitch", 1.5 * late).add("hip.z", -0.0025 * shake - 0.0025 * power)
    for s, k in (("L", 1), ("R", 0.8)):
        c.add(f"shoulder_{s}.up", 5 * k * late + 5 * power)
        c.add(f"ik_{s}.z", 0.005 * late)
    belly = hand("chest", (-0.115, -0.222, 0.730), (0.92, -0.15, -0.18), (0.12, 1, 0.05), (-0.9, 0.35, -0.3))
    knee = hand("thigh_L", (0.146, -0.122, 0.525), (-0.30, 0.10, -1), (0, 1, 0.1), (0.9, 0.35, -0.2))
    fling = hand("chest", (0.330, -0.170, 0.800), (0.30, -0.80, 0.20), (-0.5, 0.0, 0.6), (0.7, 0.5, -0.5))
    m.one_hand(c, "R", [(0.12, m.hang["R"]), (0.58, belly), (2.35, belly)])
    m.one_hand(c, "L", [(0.15, m.hang["L"]), (0.52, fling), (0.90, fling), (1.42, knee), (2.05, knee), (2.60, hand("chest", (0.29, -0.13, 0.67), (0.1, -0.4, -0.9), (-0.9, 0.2, -0.3), (0.7, 0.5, -0.5)))])
    c.shape = {"R": [(0, "relax"), (0.6, "rest"), (2.4, "rest"), (3.2, "relax")],
               "L": [(0, "relax"), (0.5, "open"), (0.95, "open"), (1.45, "rest"), (2.1, "rest"), (3.2, "relax")]}
    c.drag = {s: c.drag[s] * 0.5 for s in SIDES}
    c.meta["accents"] = [0.45, 1.4, 2.6]
    return c


@clip
def surprised(m):
    c = m.standing("surprised", 1.9, False, 1, 0.3)
    # Tiga frame menciut, meledak, menggantung sambil gemetar tipis, baru kendur.
    up = hand("chest", (0.285, -0.255, 0.985), (0.22, -0.30, 0.92), (-0.22, -0.95, -0.20), (0.75, 0.35, -0.55))
    over = {**up, "pos": (0.320, -0.250, 1.030)}
    squash = hand("chest", (0.235, -0.150, 0.720), (-0.1, -0.85, -0.25), (-0.8, 0.2, -0.3), (0.75, 0.55, -0.2))
    m.one_hand(c, "L", [(0.14, squash), (0.32, over), (0.46, up), (1.02, up), (1.50, hand("chest", (0.285, -0.12, 0.70), (0.05, -0.55, -0.75), (-0.85, 0.2, -0.3), (0.7, 0.5, -0.5)))])
    r = mirror({**up, "pos": (0.265, -0.262, 0.945)})
    m.one_hand(c, "R", [(0.13, mirror(squash)), (0.30, mirror({**over, "pos": (0.30, -0.255, 0.995)})), (0.45, r), (0.96, r),
                        (1.44, hand("chest", (-0.285, -0.12, 0.70), (-0.05, -0.55, -0.75), (0.85, 0.2, -0.3), (-0.7, 0.5, -0.5)))])
    for s in SIDES:
        c.shape[s] = [(0, "relax"), (0.14, "relax"), (0.30, "open"), (1.0, "open"), (1.6, "soft"), (1.9, "relax")]
        c.key(f"shoulder_{s}.up", [(0, 0), (0.13, 2), (0.30, 13), (0.95, 9), (1.5, 0), (1.9, 0)])
    c.key("hip.z", [(0, 0), (0.13, -0.026), (0.30, 0), (0.44, -0.010), (1.0, -0.006), (1.5, 0), (1.9, 0)])
    c.key("hip.y", [(0, 0), (0.13, -0.004), (0.32, 0.030), (0.5, 0.024), (1.0, 0.020), (1.55, 0), (1.9, 0)])
    c.key("hip.pitch", [(0, 0), (0.13, 3), (0.32, -4), (1.0, -3), (1.5, 0), (1.9, 0)])
    c.key("spine.pitch", [(0, 0), (0.14, 4), (0.32, -6), (0.5, -4), (1.0, -3), (1.5, 1), (1.9, 0)])
    c.key("chest.pitch", [(0, 0), (0.15, 5), (0.34, -9), (0.52, -6), (1.0, -4), (1.5, 1.5), (1.9, 0)])
    c.key("head.pitch", [(0, 0), (0.17, 7), (0.38, -9), (0.55, -3), (1.0, -1), (1.45, 2), (1.9, 0)])
    c.key("head.roll", [(0, 0), (0.4, -4), (1.0, -3), (1.5, 0), (1.9, 0)])
    c.meta["accents"] = [0.12, 0.95]
    return c


@clip
def facepalm(m):
    c = m.standing("facepalm", 3.0, False, 1, 0.6)
    # Kepala ikut turun menjemput telapak, dan telapaknya nempel di ruang kepala.
    face = hand("head", (-0.080, -0.264, 1.225), (0.40, 0.02, 0.91), (0.10, 1, -0.05), (-0.70, -0.10, -0.85))
    rub = {**face, "pos": (-0.072, -0.268, 1.185), "fingers": (0.44, 0.0, 0.89)}
    via = hand("chest", (-0.250, -0.310, 0.930), (0.20, -0.55, 0.75), (0.45, 0.35, 0.10), (-0.85, 0.2, -0.5))
    m.one_hand(c, "R", [(0.16, m.hang["R"]), (0.50, via), (0.80, face), (1.30, face), (1.62, rub), (1.95, rub), (2.32, via)])
    c.shape["R"] = [(0, "relax"), (0.5, "open"), (0.82, "rest"), (1.95, "rest"), (2.3, "soft"), (3.0, "relax")]
    c.drag["R"] = np.interp(c.t, [0, 0.5, 0.75, 2.0, 2.3], [1, 0.6, 0.0, 0.0, 0.8])
    c.key("head.pitch", [(0, 0), (0.3, -4), (0.76, 22), (0.92, 29), (1.9, 31), (2.5, -2), (3.0, 0)])
    c.key("head.steady", [(0, 0), (0.25, 0), (0.85, -0.45), (1.9, -0.45), (2.5, 0), (3.0, 0)])
    c.key("chest.pitch", [(0, 0), (0.25, -2.5), (0.85, 11), (1.9, 12), (2.5, 0), (3.0, 0)])
    c.key("spine.pitch", [(0, 0), (0.22, -1.5), (0.8, 5), (1.9, 6), (2.45, 0), (3.0, 0)])
    c.key("head.yaw", [(0, 0), (0.8, -4), (1.05, 0), (1.32, -8), (1.60, 3), (1.86, -5), (2.4, 0), (3.0, 0)])
    c.key("shoulder_R.fwd", [(0, 0), (0.75, 16), (1.95, 15), (2.5, 0), (3.0, 0)])
    c.key("chest.yaw", [(0, 0), (0.8, 5), (1.9, 5), (2.5, 0), (3.0, 0)])
    c.key("hip.z", [(0, 0), (0.85, -0.010), (1.9, -0.012), (2.5, 0), (3.0, 0)])
    for s in SIDES:
        c.key(f"shoulder_{s}.up", [(0, 0), (0.3, 3), (1.0, 0), (1.5, 2), (2.1, -4), (2.7, 0), (3.0, 0)])
    c.meta["accents"] = [0.55, 2.1]
    c.meta["events"] = {"face_contact": 0.80}
    return c


@clip
def scratch_head(m):
    c = m.standing("scratch_head", 3.0, False, 1, 0.6)
    a = hand("head", (-0.318, -0.040, 1.250), (0.46, 0.02, 0.88), (0.92, 0.05, -0.38), (-0.85, 0.15, -0.55))
    b = {**a, "pos": (-0.330, -0.036, 1.212), "fingers": (0.55, 0.02, 0.83)}
    via = hand("chest", (-0.375, -0.190, 0.950), (-0.05, -0.45, 0.85), (0.80, -0.20, -0.10), (-0.8, 0.3, -0.5))
    m.one_hand(c, "R", [(0.10, m.hang["R"]), (0.46, via), (0.80, a), (0.97, b), (1.13, a), (1.29, b), (1.45, a), (1.80, a), (1.96, b),
                        (2.10, a), (2.45, via)])
    c.shape["R"] = [(0, "relax"), (0.5, "soft"), (0.8, "relax"), (0.97, "grip"), (1.13, "relax"), (1.29, "grip"), (1.45, "relax"),
                    (1.8, "relax"), (1.96, "grip"), (2.1, "relax"), (3.0, "relax")]
    c.drag["R"] = np.interp(c.t, [0, 0.5, 0.75, 2.1, 2.4], [1, 0.7, 0.1, 0.1, 0.8])
    # Kepala menyodorkan sisi yang gatal.
    c.key("head.roll", [(0, 0), (0.3, 1), (0.85, -15), (2.0, -13), (2.6, 1), (3.0, 0)])
    c.key("head.yaw", [(0, 0), (0.3, 0), (0.8, 8), (1.55, 7), (1.85, 13), (2.2, 10), (2.7, 0), (3.0, 0)])
    c.key("head.pitch", [(0, 0), (0.8, 5), (1.5, 4), (1.85, -5), (2.2, -3), (2.7, 0), (3.0, 0)])
    c.key("chest.roll", [(0, 0), (0.6, 4), (2.1, 3.5), (2.7, 0), (3.0, 0)])
    c.key("spine.roll", [(0, 0), (0.5, 2), (2.1, 2), (2.7, 0), (3.0, 0)])
    c.key("hip.x", [(0, 0), (0.6, 0.006), (2.1, 0.006), (2.7, 0), (3.0, 0)])
    c.key("arm_L.elbow", [(0, 0), (0.8, 6), (2.1, 5), (2.8, 0), (3.0, 0)])
    c.meta["accents"] = [0.5, 1.60, 2.35]
    return c


@clip
def shrug(m):
    c = m.standing("shrug", 2.1, False, 1, 0.3)
    up = hand("chest", (0.335, -0.190, 0.795), (0.58, -0.78, 0.18), (-0.12, -0.20, 0.96), (0.35, 0.65, -0.75))
    over = {**up, "pos": (0.355, -0.190, 0.830)}
    dip = hand("chest", (0.245, -0.130, 0.665), (-0.05, -0.75, -0.55), (-0.85, 0.2, -0.3), (0.7, 0.55, -0.4))
    m.one_hand(c, "L", [(0.20, dip), (0.52, over), (0.68, up), (1.15, up), (1.70, {**m.hang["L"], "pos": m.hang["L"]["pos"] + np.array([0.01, -0.02, -0.004])})])
    m.one_hand(c, "R", [(0.23, mirror(dip)), (0.57, mirror({**over, "pos": (0.345, -0.200, 0.810)})), (0.73, mirror({**up, "pos": (0.325, -0.200, 0.775)})),
                        (1.10, mirror({**up, "pos": (0.325, -0.200, 0.775)})), (1.65, {**m.hang["R"], "pos": m.hang["R"]["pos"] + np.array([-0.01, -0.02, -0.004])})])
    for s, k in (("L", 1.0), ("R", 0.86)):
        c.shape[s] = [(0, "relax"), (0.25, "relax"), (0.55, "open"), (1.12, "open"), (1.7, "soft"), (2.1, "relax")]
        c.key(f"shoulder_{s}.up", [(0, 0), (0.18, -4), (0.50, 21 * k), (0.66, 18 * k), (1.05, 17 * k), (1.40, -4), (1.75, 0), (2.1, 0)])
    c.key("head.roll", [(0, 0), (0.2, 0), (0.60, -10), (1.12, -9), (1.6, 1), (2.1, 0)])
    c.key("head.pitch", [(0, 0), (0.2, 4), (0.55, -3), (1.1, -1), (1.45, 4), (2.1, 0)])
    c.key("chest.pitch", [(0, 0), (0.2, 2.5), (0.55, -3), (1.1, -2), (1.5, 3), (2.1, 0)])
    c.key("hip.z", [(0, 0), (0.2, -0.014), (0.55, 0), (1.05, 0), (1.42, -0.010), (1.85, 0), (2.1, 0)])
    c.key("chest.roll", [(0, 0), (0.6, 2.5), (1.1, 2), (1.6, 0), (2.1, 0)])
    c.meta["accents"] = [0.2, 1.3]
    return c


@clip
def sigh(m):
    c = m.standing("sigh", 3.4, False, 1, 0.0)
    c.key("chest.pitch", [(0, 0), (0.95, -8), (1.12, -8.5), (1.75, 9), (2.1, 10), (3.0, 1), (3.4, 0)])
    c.key("spine.pitch", [(0, 0), (0.9, -3), (1.1, -3), (1.65, 6), (2.1, 7), (2.9, 0), (3.4, 0)])
    c.key("head.pitch", [(0, 0), (1.0, -8), (1.2, -8), (1.95, 13), (2.3, 13), (3.1, 0), (3.4, 0)])
    c.key("head.roll", [(0, 0), (1.1, -1), (2.0, 5), (2.4, 4), (3.1, 0), (3.4, 0)])
    c.key("head.yaw", [(0, 0), (1.2, 0), (2.0, -6), (2.5, -5), (3.1, 0), (3.4, 0)])
    c.key("hip.z", [(0, 0), (0.9, 0), (1.15, 0), (1.75, -0.017), (2.2, -0.015), (3.0, 0), (3.4, 0)])
    c.key("hip.y", [(0, 0), (1.0, -0.005), (1.8, 0.010), (2.3, 0.008), (3.0, 0), (3.4, 0)])
    for s, k, d in (("L", 1.0, 0), ("R", 0.9, 0.05)):
        c.key(f"shoulder_{s}.up", [(0, 0), (0.95 + d, 14 * k), (1.15 + d, 14 * k), (1.62 + d, -7), (2.2, -6), (3.0, 0), (3.4, 0)])
        c.key(f"shoulder_{s}.fwd", [(0, 0), (1.0, -5), (1.2, -5), (1.75, 9), (2.3, 8), (3.0, 0), (3.4, 0)])
        c.key(f"arm_{s}.out", [(0, 0), (1.0, 5), (1.2, 5), (1.78 + d, -1), (2.4, 0), (3.4, 0)])
        c.key(f"arm_{s}.elbow", [(0, 0), (1.0, 7), (1.2, 7), (1.80 + d, -6), (2.4, -4), (3.1, 0), (3.4, 0)])
        c.key(f"arm_{s}.fwd", [(0, 0), (1.1, -4), (1.80 + d, 9), (2.4, 7), (3.1, 0), (3.4, 0)])
    c.meta["accents"] = [1.25, 2.6]
    c.meta["events"] = {"exhale": 1.2}
    return c


# --- ponsel, makan, kerja -------------------------------------------------

def scroll(c, swipe):
    """Jempol menyapu layar dari bawah ke atas; HP dan jari lain tetap diam."""
    beat(c, "hand_R.tx_add", swipe, 14, 0.12, 0.22)
    beat(c, "hand_R.t2_add", swipe, -8, 0.12, 0.22)


@clip
def phone_look(m):
    c = m.standing("phone_look", 7, True, 2, 0.8)
    m.shift(c, [(0, 0), (3.6, 0), (4.7, 0.9), (6.0, 0.8), (6.9, 0)], 0.12)
    c.add("head.pitch", 17).add("chest.pitch", 4).add("spine.pitch", 3).add("head.yaw", -3)
    hold = device("chest", (-0.040, -0.345, 0.985), (0.02, -0.45, 0.89), (-0.02, 0.89, 0.45))
    c.hands["R"] = [(0, hold)]
    c.shape["R"] = [(0, "phone")]
    c.drag["R"] *= 0.15
    c.noise("ik_R.x", 0.003, 81).noise("ik_R.z", 0.004, 82)
    # Jempol menggulir dengan jeda membaca, bukan metronom.
    swipe = [(0.5, 1), (0.95, 1), (2.6, 0.8), (3.0, 1), (3.35, 1), (5.3, 1), (6.3, 0.7)]
    scroll(c, swipe)
    c.key("head.pitch", [(0, 0), (1.5, 1.5), (3.9, 0), (4.15, -14), (4.95, -13), (5.25, 1), (6.4, 0)])
    c.key("head.yaw", [(0, 0), (3.9, 0), (4.2, 14), (4.95, 13), (5.3, 0)])
    c.key("head.roll", [(0, 0), (1.4, -4), (3.5, -3), (4.6, 0), (6.0, 2)])
    c.meta["accents"] = [4.0, 5.05]
    c.meta["prop"] = {"bone": "hand_R", "item": "phone"}
    return c


@clip
def phone_call(m):
    c = m.standing("phone_call", 7, True, 2, 0.8)
    speech(c, 171, 0.6)
    m.shift(c, [(0, 0), (1.6, 0), (2.7, 1.0), (4.6, 0.9), (5.9, 0)], 0.1)
    ear = device("head", (-0.292, -0.030, 1.180), (0.10, 0.42, 0.90), (0.98, 0.18, -0.05), (-0.80, -0.20, -0.7))
    c.hands["R"] = [(0, ear)]
    c.shape["R"] = [(0, "phone")]
    c.drag["R"] *= 0.0
    c.add("head.roll", -5).add("chest.roll", 1.5)
    c.key("head.pitch", [(0, 0), (1.2, 0), (1.4, 5), (1.65, 0), (3.2, 2), (4.1, 5), (5.2, -2), (6.2, 0)])
    c.key("head.yaw", [(0, 0), (1.5, 2), (2.6, 9), (4.2, 8), (5.0, -6), (6.0, -4), (6.8, 0)])
    c.key("chest.yaw", [(0, 0), (1.6, 0), (2.8, 6), (4.4, 5), (5.4, -2), (6.6, 0)])
    # Tangan kiri ikut menjelaskan walau lawan bicaranya tidak lihat.
    cup = hand("chest", (0.275, -0.225, 0.765), (0.15, -0.92, 0.10), (-0.35, -0.05, 0.92), (0.75, 0.5, -0.5))
    flip = hand("chest", (0.330, -0.195, 0.785), (0.45, -0.82, 0.12), (-0.10, -0.15, 0.95), (0.65, 0.6, -0.5))
    c.hands["L"] = [(0, m.hang["L"]), (2.4, m.hang["L"]), (3.05, cup), (3.4, cup), (3.75, flip), (4.5, flip), (5.4, m.hang["L"])]
    c.shape["L"] = [(0, "relax"), (2.5, "relax"), (3.1, "soft"), (3.8, "open"), (4.5, "open"), (5.4, "relax")]
    beat(c, "ik_L.z", [(3.35, 1), (3.95, 0.8)], -0.024)
    c.meta["accents"] = [1.3, 3.35, 5.0]
    c.meta["prop"] = {"bone": "hand_R", "item": "phone"}
    return c


@clip
def eat_sit(m):
    c = seated(m, "eat_sit", 5, True, 1, 0.7)
    c.add("spine.pitch", 4).add("chest.pitch", 4).add("head.pitch", 5).add("hip.pitch", 5)
    # Kiri menahan mangkuk di meja 0,56 m, kanan menyendok.
    bowl = hand("world", (0.125, -0.125, 0.625), (-0.62, -0.74, -0.10), (-0.60, -0.10, 0.10), (0.9, 0.3, -0.4))
    c.hands["L"] = [(0, bowl)]
    c.shape["L"] = [(0, "relax")]
    dip = spoon("world", (0.00, -0.235, 0.610), (0.74, -0.52, -0.42), (0.20, 0.75, -0.55))
    scoop = spoon("world", (0.02, -0.255, 0.625), (0.76, -0.60, -0.12), (0.10, 0.65, -0.70))
    lift = spoon("head", (-0.050, -0.330, 1.050), (0.92, 0.10, 0.08), (-0.05, 0.70, -0.65), (-0.75, 0.3, -0.75))
    mouth = spoon("head", (0.005, -0.205, 1.140), (0.88, 0.40, 0.16), (-0.10, 0.75, -0.60), (-0.8, 0.15, -0.65))
    c.hands["R"] = [(0, dip), (0.35, dip), (0.70, scoop), (0.95, scoop), (1.45, lift), (1.72, mouth), (1.95, mouth), (2.25, lift),
                    (2.95, dip), (3.5, dip), (3.75, nudge(dip, 0.022, -0.026)), (4.0, dip), (4.25, nudge(dip, 0.015, -0.008)), (4.5, dip)]
    c.shape["R"] = [(0, "pinch")]
    c.drag = {"L": c.drag["L"] * 0, "R": c.drag["R"] * 0.25}
    # Kepala menjemput sendok, lalu mengunyah sambil melirik sekitar.
    c.key("head.pitch", [(0, 0), (0.9, 2), (1.35, -2), (1.72, 7), (1.95, 6), (2.3, -4), (3.0, -5), (3.8, 0), (4.8, 0)])
    c.key("chest.pitch", [(0, 0), (0.7, 1), (1.72, 5), (2.0, 4), (2.6, -1), (4.4, 0)])
    c.key("head.yaw", [(0, 0), (2.1, 0), (2.5, 11), (3.2, 10), (3.6, 0)])
    c.key("head.roll", [(0, 0), (1.7, -3), (2.5, 3), (3.3, 2), (4.0, 0)])
    chew = np.interp(c.t, [2.1, 2.3, 3.9, 4.3], [0, 1, 0.7, 0]) * np.sin(2 * np.pi * 1.6 * (c.t - 2.1))
    c.add("head.pitch", 1.0 * chew)
    c.meta["accents"] = [2.15, 3.3]
    c.meta["events"] = {"scoop": 0.75, "bite": 1.8, "chew": [2.1, 4.2]}
    c.meta["prop"] = {"table_height": 0.56, "bowl": [0.0, -0.235, 0.56], "bone": "hand_R", "item": "spoon"}
    return c


def shaft_hands(m, c, ends, holds, palms, poles):
    """Dua tangan di satu batang yang bergerak. ends(t) memberi titik atas dan bawah."""
    for s in SIDES:
        keys = []
        for t in np.linspace(0, c.dur, 16, endpoint=False):
            top, bottom = ends(t)
            axis = unit(top - bottom)
            keys.append((float(t), grip("world", bottom + (top - bottom) * holds[s], axis, palms[s], s, poles[s])))
        c.hands[s] = keys
        c.shape[s] = [(0, "grip")]
        c.drag[s] = c.drag[s] * 0


@clip
def sweep(m):
    dur = 2.0
    base = dict(STAND)
    base.update({"foot_L.y": -0.075, "foot_L.x": 0.030, "foot_R.y": 0.045, "foot_R.x": 0.022, "foot_R.yaw": 20, "foot_L.yaw": 12,
                 "hip.x": 0.0, "hip.y": 0.012, "hip.roll": 0, "hip.yaw": 0, "hip.pitch": 10, "spine.pitch": 7, "chest.pitch": 6,
                 "spine.roll": 0, "chest.roll": 0, "chest.yaw": 0, "spine.yaw": 0, "head.pitch": 12, "head.yaw": 0,
                 "head.roll": 0, "hip.z": -0.012})
    c = Clip("sweep", dur, True, base)
    m.breathe(c, 1, 0.6)
    # Sapuan kuat ke kiri, balik lebih pelan dengan sapu terangkat.
    stroke = [(0, -1), (0.10, -1), (0.78, 1.0), (0.98, 1.0), (1.85, -1)]
    s = c.curve(stroke, 1.5)
    c.add("s", s)
    c.add("hip.x", 0.022 * s).add("hip.roll", -2.4 * s).add("hip.yaw", 7 * s).add("hip.y", -0.012 * s)
    c.add("spine.yaw", 5 * c.late("s", 0.05)).add("spine.roll", 2.0 * c.late("s", 0.05))
    c.add("chest.yaw", 7 * c.late("s", 0.08)).add("chest.roll", 1.5 * c.late("s", 0.08))
    c.add("head.yaw", 5 * c.late("s", 0.14)).add("head.roll", -2 * c.late("s", 0.14))
    c.add("knee_L.out", 2 * s)
    tip = lambda k, t: float(np.interp(t, np.r_[c.t, c.dur], np.r_[c[k], c[k][0]]))
    c.key("broom_lift", [(0, 0), (0.05, 0), (0.85, 0), (1.3, 0.055), (1.8, 0)])

    def ends(t):
        k = tip("s", t)
        bottom = np.array([0.02 + 0.20 * k, -0.44 - 0.03 * (1 - k * k), 0.01 + tip("broom_lift", t)])
        top = np.array([-0.065 - 0.030 * k, -0.235 - 0.012 * k, 0.985])
        return top, bottom

    shaft_hands(m, c, ends, {"R": 0.84, "L": 0.63}, {"R": (0.35, 0.9, 0), "L": (-0.65, 0.75, 0)},
                {"R": (-0.80, 0.35, -0.65), "L": (0.80, 0.50, -0.5)})
    c.meta["prop"] = {"item": "broom", "bone": "hand_L", "length": 1.0,
                      "path": [[round(float(t), 3)] + [round(float(x), 4) for p in ends(t) for x in p] for t in np.linspace(0, dur, 11)],
                      "path_format": "t, atas xyz, bawah xyz (sumbu Blender, relatif root)"}
    c.meta["accents"] = [0.3]
    return c


@clip
def cook(m):
    base = dict(STAND)
    base.update({"foot_L.yaw": 12, "hip.pitch": 6, "spine.pitch": 5, "chest.pitch": 5, "head.pitch": 14, "head.yaw": -3,
                 "hip.y": 0.020})
    c = Clip("cook", 4, True, base)
    m.breathe(c, 1, 0.8)
    t = c.t
    # Tiga putaran mengaduk, lalu satu sentakan wajan.
    turns = 3
    pace = np.clip(np.minimum(t / 0.4, (2.75 - t) / 0.4), 0, 1)
    pace = np.cumsum(pace * pace * (3 - 2 * pace))
    angle = 2 * np.pi * turns * (pace - pace[0]) / (pace[-1] - pace[0])
    c.add("ik_R.x", -0.034 * np.sin(angle)).add("ik_R.y", 0.028 * (1 - np.cos(angle)) - 0.028)
    c.add("ik_R.z", 0.006 * np.sin(angle * 2))
    spat = hand("world", (-0.150, -0.235, 0.755), (0.32, -0.82, -0.45), (0.80, 0.35, -0.35), (-0.9, 0.3, -0.25))
    away = {**spat, "pos": (-0.175, -0.215, 0.790)}
    pan = grip("world", (0.165, -0.270, 0.655), (0.10, -1, 0.10), (-1, 0, -0.35), "L", (0.85, 0.45, -0.1))
    shift = lambda y, z: {**pan, "pos": pan["pos"] + np.array([0, y, z])}
    c.hands["R"] = [(0, spat), (2.65, spat), (2.95, away), (3.55, away), (3.95, spat)]
    c.hands["L"] = [(0, pan), (2.72, pan), (2.92, shift(0.018, -0.006)), (3.08, shift(-0.026, 0.020)), (3.26, shift(0.030, 0.030)), (3.48, shift(-0.004, -0.006)), (3.72, pan)]
    c.shape = {"R": [(0, "grip")], "L": [(0, "grip")]}
    c.drag = {"L": c.drag["L"] * 0, "R": c.drag["R"] * 0.3}
    c.add("chest.yaw", 1.5 * np.sin(angle + 0.6)).add("chest.roll", -0.9 * np.sin(angle)).add("shoulder_R.fwd", 2.5 * np.cos(angle))
    c.add("hip.x", 0.003 * np.sin(angle - 0.4))
    c.key("hip.y", [(0, 0), (2.7, 0), (2.9, 0.006), (3.1, -0.010), (3.3, 0.008), (3.7, 0)])
    c.key("chest.pitch", [(0, 0), (2.75, 0), (2.95, 2.5), (3.15, -2.5), (3.35, 1), (3.75, 0)])
    c.key("head.pitch", [(0, 0), (2.8, 0), (3.0, 2), (3.2, -7), (3.5, 2), (3.85, 0)])
    c.key("head.roll", [(0, 0), (1.2, -4), (2.4, -3), (3.2, 3), (3.8, 0)])
    m.shift(c, [(0, 0), (0.9, 0.35), (2.2, 0.3), (3.1, 0.6), (3.9, 0)])
    c.meta["accents"] = [2.75, 3.5]
    c.meta["prop"] = {"stove_top": 0.60, "wok_center": [0.02, -0.40, 0.62], "hand_L": "wok handle", "hand_R": "spatula"}
    return c


# --- posisi lain ----------------------------------------------------------

@clip
def ride_motor(m):
    p = pose(hip__y=0.0, hip__z=0.205, hip__pitch=9, spine__pitch=11, chest__pitch=8, head__pitch=-1, head__steady=0.9)
    for s in SIDES:
        p.update({f"foot_{s}.y": -0.215, f"foot_{s}.lift": 0.345, f"foot_{s}.x": 0.012, f"foot_{s}.yaw": 9, f"knee_{s}.out": 7})
    c = Clip("ride_motor", 6, True, p)
    c.auto_height = False
    m.breathe(c, 2, 0.6)
    for s in SIDES:
        g = SIGN[s]
        c.hands[s] = [(0, grip("world", (g * 0.27, -0.38, 0.80), (-g, 0.10, 0), (0, 0.45, -0.9), s, (g * 0.75, 0.45, -0.75)))]
        c.shape[s] = [(0, "grip")]
        c.drag[s] *= 0
    # Condong dua kali seperti menghindari lubang, kepala tetap tegak ke cakrawala.
    lean = c.curve([(0, 0), (1.2, 0), (2.0, 1), (2.8, 0.1), (3.5, -0.75), (4.3, 0), (5.9, 0)], 2)
    c.add("lean", lean)
    c.add("hip.roll", 2.5 * lean).add("hip.x", 0.004 * lean).add("spine.roll", 3.5 * c.late("lean", 0.06)).add("chest.roll", 3 * c.late("lean", 0.1))
    c.add("spine.yaw", 2 * lean).add("head.yaw", 5 * c.curve([(0, 0), (0.9, 0), (1.6, 1), (2.6, 0.1), (3.1, -0.8), (4.1, 0), (5.9, 0)]))
    c.add("knee_L.out", 3 * lean).add("knee_R.out", -3 * lean)
    # Getaran jalan: tak beraturan, teredam dari panggul ke kepala.
    c.noise("hip.z", 0.0022, 201, 8, 26).noise("chest.pitch", 0.55, 203, 6, 20).noise("head.pitch", 0.7, 205, 4, 14)
    bump = c.curve([(0, 0), (4.55, 0), (4.65, 1), (4.80, -0.7), (4.98, 0.2), (5.2, 0), (5.9, 0)], 0.7)
    c.add("hip.z", 0.011 * bump).add("bump", bump)
    c.add("chest.pitch", 3.0 * c.late("bump", 0.07)).add("head.pitch", 4.5 * c.late("bump", 0.13))
    c.contacts = {"L": [[0, c.dur]], "R": [[0, c.dur]]}
    c.meta["seat"] = {"height": 0.62, "back": 0.0}
    c.meta["foot_rest_height"] = 0.345
    c.meta["grips"] = {"L": [0.27, -0.38, 0.80], "R": [-0.27, -0.38, 0.80]}
    c.meta["accents"] = [1.0, 2.9, 4.62]
    c.meta["events"] = {"bump": 4.62}
    return c


@clip
def squat_idle(m):
    p = pose(hip__y=0.125, hip__z=-0.292, hip__pitch=14, spine__pitch=17, chest__pitch=13, head__pitch=2, head__steady=0.85,
             hip__x=-0.004, hip__roll=1, spine__roll=-1, head__yaw=3, head__roll=2)
    p.update({"foot_L.x": 0.048, "foot_R.x": 0.040, "foot_L.y": -0.030, "foot_R.y": 0.0, "foot_L.yaw": 24, "foot_R.yaw": 19,
              "knee_L.out": 6, "knee_R.out": 4})
    c = Clip("squat_idle", 7, True, p)
    c.auto_height = False
    m.breathe(c, 2, 0.9)
    # Lengan bawah bertumpu di lutut, telapak menjuntai bebas.
    left = hand("shin_L", (0.030, -0.128, 0.352), (-0.42, -0.62, -0.66), (-0.35, 0.65, -0.55), (0.9, 0.35, 0.0))
    right = mirror(hand("shin_L", (0.020, -0.132, 0.345), (-0.52, -0.42, -0.74), (-0.35, 0.75, -0.40), (0.9, 0.35, 0.0)))
    c.hands = {"L": [(0, left)], "R": [(0, right)]}
    c.shape = {"L": [(0, "soft")], "R": [(0, "relax")]}
    w = c.curve([(0, 0), (2.2, 0), (3.3, 1), (5.3, 0.9), (6.4, 0)])
    c.add("w", w)
    c.add("hip.x", 0.018 * w).add("hip.roll", -2.6 * w).add("spine.roll", 2.8 * c.late("w", 0.1)).add("hip.z", 0.006 * np.sin(np.pi * w))
    c.add("knee_L.out", 3 * w).add("knee_R.out", 2 * w)
    c.key("head.yaw", [(0, 0), (0.9, 0), (1.3, -16), (2.6, -14), (3.1, 6), (4.6, 5), (5.0, 15), (5.9, 13), (6.4, 0)])
    c.key("head.pitch", [(0, 0), (0.9, 0), (1.15, 4), (1.5, 0), (3.6, 7), (4.6, 6), (5.0, -2), (6.3, 0)])
    c.noise("ik_L.x", 0.003, 91).noise("ik_R.y", 0.003, 92).noise("curl_L", 5, 93).noise("curl_R", 6, 94)
    c.key("curl_R", [(0, 0), (3.5, 0), (3.7, 16), (3.95, -4), (4.2, 14), (4.5, 0), (6.8, 0)], 0.8)
    c.meta["accents"] = [1.0, 2.75, 4.75, 6.1]
    return c


@clip
def lean_wall(m):
    p = pose(hip__x=0.006, hip__y=0.052, hip__pitch=-5, hip__roll=-3.5, hip__yaw=-2, spine__pitch=9, spine__roll=3, chest__pitch=8,
             chest__roll=1.5, chest__yaw=2, head__pitch=5, head__yaw=8, head__roll=-2, head__steady=0.75)
    # Kiri menopang di depan, telapak kanan menempel ke tembok.
    p.update({"foot_L.y": -0.120, "foot_L.x": -0.012, "foot_L.yaw": 12, "foot_R.y": 0.240, "foot_R.lift": 0.075, "foot_R.pitch": -86,
              "foot_R.flat": 0.0, "foot_R.yaw": 4, "foot_R.x": -0.006, "knee_R.out": 6})
    c = Clip("lean_wall", 7, True, p)
    m.breathe(c, 2)
    # Bersedekap rendah: tangan kiri di bawah, kanan menumpuk di atasnya.
    c.hands["L"] = [(0, hand("chest", (-0.020, -0.232, 0.765), (-0.96, 0.05, 0.12), (0.10, 1, 0.05), (0.9, 0.25, -0.35)))]
    c.hands["R"] = [(0, hand("chest", (0.035, -0.275, 0.800), (0.95, 0.12, -0.05), (-0.05, 0.95, -0.25), (-0.9, 0.25, -0.35)))]
    c.shape = {"L": [(0, "rest")], "R": [(0, "soft")]}
    c.drag = {s: c.drag[s] * 0 for s in SIDES}
    c.key("head.yaw", [(0, 0), (1.2, 0), (1.65, -20), (3.4, -18), (3.9, 2), (5.6, 0)])
    c.key("head.pitch", [(0, 0), (1.2, 0), (1.5, 4), (1.9, -2), (3.4, -1), (4.4, 5), (5.4, 6), (6.3, 0)])
    c.key("head.roll", [(0, 0), (1.8, 4), (3.4, 3), (4.4, -2), (6.0, 0)])
    c.key("hip.x", [(0, 0), (2.6, 0), (3.6, 0.006), (5.6, 0.005), (6.6, 0)])
    c.key("hip.roll", [(0, 0), (2.6, 0), (3.6, -1.4), (5.6, -1.2), (6.6, 0)])
    c.key("chest.yaw", [(0, 0), (1.5, 0), (2.1, -3), (3.5, -2.5), (4.4, 0)])
    # Jari kanan mengetuk lengan.
    c.key("curl_R", [(0, 0), (4.6, 0), (4.72, -13), (4.86, 2), (5.0, -12), (5.14, 2), (5.28, -9), (5.45, 0), (6.9, 0)], 0.6)
    c.meta["wall_back"] = WALL_Y
    c.meta["accents"] = [1.3, 3.5, 5.6]
    return c
