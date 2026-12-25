"""Rig kendali versi matematika: kanal sederhana masuk, pose 36 tulang keluar.

Semua dihitung per batch frame pakai numpy, tanpa constraint Blender, supaya
hasilnya deterministik dan cepat diulang. Kaki dan tangan diselesaikan dengan IK
dua tulang di sini, lalu langsung jadi rotasi FK biasa.

Kesepakatan sumbu (sama dengan kontrak): kiri karakter = +X, depan = -Y, atas = +Z.
Tanda sudut, semua dalam derajat:
  pitch + = membungkuk ke depan, yaw + = menoleh ke kirinya, roll + = miring ke kirinya.
"""
import numpy as np

FPS = 30
SIDES = ("L", "R")
SIGN = {"L": 1.0, "R": -1.0}

# Titik sentuh telapak pada posisi istirahat. Tumit dan bola kaki jadi poros
# gulungan kaki, jadi dua angka ini yang menentukan kaki kelihatan menapak.
HEEL_Y = 0.050
SOLE_Z = 0.0
LEG_REACH = 0.4250  # sedikit di bawah lurus total supaya lutut tidak mengunci
ARM_REACH = 0.3685

# Lekuk jari: fingers_1, fingers_2, index_1, index_2, thumb_1, thumb_2
SHAPES = {
    "relax": (26, 32, 16, 24, 12, 14),
    "soft": (18, 24, 9, 16, 4, 10),
    "open": (7, 10, 2, 6, -8, 4),
    "fist": (76, 82, 72, 80, 42, 36),
    "point": (76, 82, 3, 5, 44, 36),
    "grip": (62, 60, 56, 55, 40, 28),
    "phone": (6, 34, 4, 30, 34, 12, 30),
    "clasp": (42, 80, 40, 78, 78, 44, 40),
    "salim": (26, 72, 24, 66, 12, 34, 40),   # menggenggam jari orang tua dari bawah
    "offer": (8, 14, 5, 10, 40, 24, 34),     # menadah; jempol dilipat dulu supaya tidak ketabrak
    "given": (10, 16, 9, 16, 26, 14, 26),           # tangan yang disalami, lemas
    "rest": (12, 20, 7, 16, 2, 8),
    "pinch": (52, 58, 46, 44, 36, 26),
}
# Angka ketujuh (tx) opsional: jempol disapukan melintang di depan telapak, ke
# arah ujung jari. Tanpa ini jempol cuma bisa menekuk, tidak bisa sampai ke layar.
SHAPE_KEYS = ("f1", "f2", "i1", "i2", "t1", "t2", "tx")


# --- matriks batch --------------------------------------------------------

def rot(axis, deg):
    a = np.radians(np.asarray(deg, float))
    c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    rows = {
        "x": (o, z, z, z, c, -s, z, s, c),
        "y": (c, z, s, z, o, z, -s, z, c),
        "z": (c, -s, z, s, c, z, z, z, o),
    }[axis]
    return np.stack(rows, -1).reshape(a.shape + (3, 3))


def ypr(pitch, yaw, roll):
    return rot("z", yaw) @ rot("y", roll) @ rot("x", pitch)


def apply(m, v):
    return np.einsum("...ij,...j->...i", m, v)


def T(m):
    return np.swapaxes(m, -1, -2)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def frame(x, y, z):
    return np.stack((x, y, z), -1)


def to_quat(m):
    """Matriks ke kuaternion (w, x, y, z), tahan untuk sudut mendekati 180."""
    t = np.stack((
        1 + m[..., 0, 0] + m[..., 1, 1] + m[..., 2, 2],
        1 + m[..., 0, 0] - m[..., 1, 1] - m[..., 2, 2],
        1 - m[..., 0, 0] + m[..., 1, 1] - m[..., 2, 2],
        1 - m[..., 0, 0] - m[..., 1, 1] + m[..., 2, 2]), -1)
    a, b, c = m[..., 2, 1] - m[..., 1, 2], m[..., 0, 2] - m[..., 2, 0], m[..., 1, 0] - m[..., 0, 1]
    d, e, f = m[..., 0, 1] + m[..., 1, 0], m[..., 0, 2] + m[..., 2, 0], m[..., 1, 2] + m[..., 2, 1]
    options = np.stack((
        np.stack((t[..., 0], a, b, c), -1), np.stack((a, t[..., 1], d, e), -1),
        np.stack((b, d, t[..., 2], f), -1), np.stack((c, e, f, t[..., 3]), -1)), -2)
    best = np.argmax(t, -1)
    return unit(np.take_along_axis(options, best[..., None, None], -2)[..., 0, :])


def continuous(q):
    """Kuaternion q dan -q itu pose yang sama, tapi interpolasinya tidak."""
    q = q.copy()
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    return q


def partial(m, w):
    """Ambil sebagian dari sebuah rotasi (identitas menuju m)."""
    q = to_quat(m)
    q = np.where(q[..., :1] < 0, -q, q)
    half = np.arccos(np.clip(q[..., 0], -1, 1)) * w
    axis = unit(q[..., 1:])
    x, y, z = np.moveaxis(axis * np.sin(half)[..., None], -1, 0)
    c = np.cos(half)
    return np.stack((
        1 - 2 * (y * y + z * z), 2 * (x * y - c * z), 2 * (x * z + c * y),
        2 * (x * y + c * z), 1 - 2 * (x * x + z * z), 2 * (y * z - c * x),
        2 * (x * z - c * y), 2 * (y * z + c * x), 1 - 2 * (x * x + y * y)),
        -1).reshape(c.shape + (3, 3))


# --- kurva ----------------------------------------------------------------

def pchip(times, values, t, period=None):
    """Kurva monoton lewat semua kunci. values boleh (K,) atau (F, K, D).

    Dipilih karena berhenti lembut di setiap titik balik tanpa kelewatan
    sendiri. Overshoot harus sengaja ditulis sebagai kunci.
    """
    times = np.asarray(times, float)
    v = np.asarray(values, float)
    if v.ndim == 1:
        v = np.broadcast_to(v[None, :, None], (len(t), len(times), 1))
        squeeze = True
    else:
        squeeze = False
    if period:
        times = np.concatenate((times - period, times, times + period))
        v = np.concatenate((v, v, v), 1)
    if len(times) == 1:
        out = v[:, 0]
        return out[:, 0] if squeeze else out
    h = np.diff(times)[None, :, None]
    d = np.diff(v, axis=1) / h
    m = np.zeros_like(v)
    a, b = d[:, :-1], d[:, 1:]
    w1, w2 = 2 * h[:, 1:] + h[:, :-1], h[:, 1:] + 2 * h[:, :-1]
    same = a * b > 1e-14
    safe_a, safe_b = np.where(same, a, 1.0), np.where(same, b, 1.0)
    m[:, 1:-1] = np.where(same, (w1 + w2) / (w1 / safe_a + w2 / safe_b), 0)
    tc = np.clip(t, times[0], times[-1])
    i = np.clip(np.searchsorted(times, tc, "right") - 1, 0, len(times) - 2)
    f = np.arange(len(t))
    hh = (times[i + 1] - times[i])[:, None]
    u = ((tc - times[i]) / hh[:, 0])[:, None]
    out = ((2 * u**3 - 3 * u**2 + 1) * v[f, i] + (u**3 - 2 * u**2 + u) * hh * m[f, i]
           + (3 * u**2 - 2 * u**3) * v[f, i + 1] + (u**3 - u**2) * hh * m[f, i + 1])
    return out[:, 0] if squeeze else out


def soften(x, loop, sigma):
    """Haluskan akselerasi kurva. Ujung clip sekali-jalan dijaga persis."""
    if sigma <= 0:
        return x
    r = int(np.ceil(sigma * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    pad = [(r, r)] + [(0, 0)] * (x.ndim - 1)
    p = np.pad(x, pad, mode="wrap" if loop else "edge")
    y = sum(k[j] * p[j:j + len(x)] for j in range(2 * r + 1))
    if not loop:
        n = len(x)
        fade = np.clip(1 - np.arange(n) / 10, 0, 1)
        fade = (fade**2 * (3 - 2 * fade)).reshape((-1,) + (1,) * (x.ndim - 1))
        y = y + fade * (x[0] - y[0]) + fade[::-1] * (x[-1] - y[-1])
    return y


class Clip:
    """Satu gerakan: kumpulan kanal per frame plus jalur tangan."""

    def __init__(self, name, dur, loop, pose):
        self.name, self.loop = name, loop
        self.n = int(round(dur * FPS))
        self.dur = self.n / FPS
        # Loop menyimpan n sampel unik; frame terakhir nanti salinan frame pertama.
        self.count = self.n if loop else self.n + 1
        self.t = np.arange(self.count) / FPS
        self.ch = {k: np.full(self.count, float(v)) for k, v in pose.items()}
        self.hands = {"L": None, "R": None}
        # Diisi kalau kakinya tidak menapak biasa (rebah, bersila): kunci pose
        # pergelangan kaki, sama bentuknya dengan jalur tangan.
        self.feet = {"L": None, "R": None}
        self.shape = {"L": [(0, "relax")], "R": [(0, "relax")]}
        self.lag0 = {}  # sisa ayunan tangan dari clip sebelumnya, memudar di awal
        self.drag = {"L": np.ones(self.count), "R": np.ones(self.count)}
        self.speed = 0.0
        self.contacts = {"L": [[0, self.dur]], "R": [[0, self.dur]]}
        self.meta = {}
        self.auto_height = True
        self.pendulum = 0.85
        # < 1 memadatkan kunci ke depan, jadi ekor loop diam persis di pose awal
        # dan crossfade dari/ke idle tidak punya sisa ayunan.
        self.squeeze = 1.0

    def __getitem__(self, k):
        if k not in self.ch:
            self.ch[k] = np.zeros(self.count)
        return self.ch[k]

    def add(self, k, values):
        self.ch[k] = self[k] + values
        return self

    def curve(self, keys, sigma=1.3):
        ts, vs = zip(*keys)
        ts = np.array(ts, float) * self.squeeze
        return soften(pchip(ts, vs, self.t, self.dur if self.loop else None), self.loop, sigma)

    def key(self, k, keys, sigma=1.3, delay=0.0):
        """Tambahkan kurva kunci di atas pose dasar."""
        if delay:
            last = len(keys) - 1
            keys = [(t if (not self.loop and i in (0, last)) else t + delay, v)
                    for i, (t, v) in enumerate(keys)]
            if not self.loop:
                keys = [(min(t, self.dur - 1e-3 * (last - i)), v) for i, (t, v) in enumerate(keys)]
        return self.add(k, self.curve(keys, sigma))

    def late(self, k, seconds):
        """Salinan kanal yang terlambat sedikit; dasar dari overlap."""
        x = self[k]
        if self.loop:
            ext = np.concatenate((x, x, x))
            tt = np.arange(3 * self.count) / FPS
            return np.interp(self.t + self.dur - seconds, tt, ext)
        return np.interp(self.t - seconds, self.t, x)

    def noise(self, k, amp, seed, low=1, high=4):
        """Gerak halus tak beraturan. Harmoniknya bulat jadi loop tetap mulus."""
        rng = np.random.default_rng(seed)
        out = np.zeros(self.count)
        for h in range(low, high + 1):
            out += rng.normal() / h**0.5 * np.sin(2 * np.pi * (h * self.t / self.dur + rng.random()))
        out *= amp / 1.2
        # Nol di awal dan akhir supaya frame pertama tetap pose dasar yang sama.
        if self.loop:
            out -= out[0] * np.cos(np.pi * self.t / self.dur) ** 16
        else:
            out *= np.sin(np.pi * self.t / self.dur) ** 2
        return self.add(k, out)


# --- penyelesai pose ------------------------------------------------------

class Rig:
    def __init__(self, rest):
        """rest: {nama: (induk, matriks 3x3, pangkal, ujung)} dalam ruang armature."""
        self.names = list(rest)
        self.parent = {b: r[0] for b, r in rest.items()}
        self.R = {b: np.array(r[1], float) for b, r in rest.items()}
        self.head = {b: np.array(r[2], float) for b, r in rest.items()}
        self.tail = {b: np.array(r[3], float) for b, r in rest.items()}
        self.len = {b: np.linalg.norm(self.tail[b] - self.head[b]) for b in rest}

    def attach(self, st, bone, p):
        """Titik p (koordinat istirahat) yang menempel ke tulang, per frame."""
        if bone == "world":
            return np.broadcast_to(np.asarray(p, float), (st["F"], 3))
        return st["P"][bone] + apply(st["D"][bone], np.asarray(p, float) - self.head[bone])

    def turn(self, st, bone, v):
        v = np.asarray(v, float)
        return np.broadcast_to(v, (st["F"], 3)) if bone == "world" else apply(st["D"][bone], v)

    def child(self, st, bone, delta):
        p = self.parent[bone]
        st["P"][bone] = self.attach(st, p, self.head[bone])
        st["D"][bone] = st["D"][p] @ delta

    def ankle(self, c, s):
        """Posisi pergelangan kaki dari jejak + gulungan tumit/bola kaki."""
        g, h = c[f"foot_{s}.pitch"], self.head
        yaw = rot("z", SIGN[s] * c[f"foot_{s}.yaw"])
        D = yaw @ rot("x", -g)
        base = h[f"foot_{s}"]
        heel = np.array([base[0], HEEL_Y, SOLE_Z])
        ball = h[f"toe_{s}"]
        # Jejak berputar di bawah pergelangan, lalu kaki digulung pada porosnya.
        place = np.stack((base[0] + SIGN[s] * c[f"foot_{s}.x"], base[1] + c[f"foot_{s}.y"],
                          c[f"foot_{s}.lift"]), -1)
        flat = np.array([base[0], base[1], 0.0])
        about_heel = place + apply(yaw, heel - flat) + apply(D, base - heel)
        about_ball = place + apply(yaw, ball - flat) + apply(D, base - ball)
        pos = np.where((g > 0)[:, None], about_heel, about_ball)
        toe_pitch = np.where(g < 0, g * (1 - c[f"foot_{s}.flat"]), g) + c[f"foot_{s}.toe"]
        return pos, D, yaw @ rot("x", -toe_pitch)

    def two_bone(self, a, target, pole, l1, l2, reach):
        line = target - a
        raw = np.linalg.norm(line, axis=-1, keepdims=True)
        dist = np.clip(raw, 0.06, reach)
        u = line / raw
        end = a + u * dist
        side = unit(pole - u * np.sum(pole * u, -1, keepdims=True))
        ca = np.clip((l1**2 + dist**2 - l2**2) / (2 * l1 * dist), -1, 1)
        mid = a + u * l1 * ca + side * l1 * np.sqrt(1 - ca**2)
        return mid, end, side, u, (raw - dist)[:, 0]

    def track(self, st, c, keys, part, turn):
        """Satu bagian pose kunci (titik atau arah) jadi kurva per frame di dunia."""
        stack = np.stack([turn(st, k[1]["space"], k[1][part]) for k in keys], 1)
        times = [k[0] * c.squeeze for k in keys]
        return soften(pchip(times, stack, c.t, c.dur if c.loop else None), c.loop, 1.0)

    def foot_track(self, st, c, s):
        """Kaki bebas: posisi pergelangan, arah ujung kaki, punggung kaki, dan lutut."""
        keys = c.feet[s]
        pos = self.track(st, c, keys, "pos", self.attach)
        fwd, up, toe, pole = (self.track(st, c, keys, k, self.turn) for k in ("fwd", "up", "toe", "pole"))
        fwd = unit(fwd)
        side = unit(np.cross(-fwd, up))
        toe = unit(toe - side * np.sum(toe * side, -1, keepdims=True))
        return pos, frame(side, -fwd, np.cross(side, -fwd)), frame(side, -toe, np.cross(side, -toe)), pole

    def read_foot(self, st, s, i=0):
        """Pose kaki sekarang di dunia, supaya gerakan bebas bisa berangkat dari pose menapak."""
        D, T_ = st["D"][f"foot_{s}"][i], st["D"][f"toe_{s}"][i]
        return {"space": "world", "pos": st["P"][f"foot_{s}"][i], "fwd": -D[:, 1], "up": D[:, 2],
                "toe": -T_[:, 1], "pole": st["knee_side"][s][i]}

    def body(self, c):
        """Panggul, tulang belakang, kepala, dan kaki."""
        F = c.count
        eye = np.broadcast_to(np.eye(3), (F, 3, 3))
        st = {"F": F, "P": {"root": np.zeros((F, 3))}, "D": {"root": eye}}
        D_hips = ypr(c["hip.pitch"], c["hip.yaw"], c["hip.roll"])
        pos = np.stack((c["hip.x"], c["hip.y"], c["hip.z"]), -1) + self.head["hips"]
        feet = {s: self.ankle(c, s) for s in SIDES}

        # Tinggi panggul mengikuti kaki penumpu, jadi pindah berat badan otomatis
        # membentuk busur, bukan geser datar.
        tops = []
        for s in SIDES:
            hip = pos + apply(D_hips, self.head[f"thigh_{s}"] - self.head["hips"])
            flat = np.linalg.norm((feet[s][0] - hip)[:, :2], axis=-1)
            tops.append(feet[s][0][:, 2] + np.sqrt(np.maximum(LEG_REACH**2 - flat**2, 1e-4)) - hip[:, 2])
        k = 0.0025
        top = -k * np.logaddexp(-tops[0] / k, -tops[1] / k)
        if c.auto_height == "locomotion":
            # Selubung bawah dari jangkauan dua kaki = lintasan bandul terbalik.
            # Dihaluskan setelah diambil minimumnya, jadi lutut tetap aman.
            if c.pendulum == "stance":
                # Lari: kaki yang di udara tidak ikut membatasi tinggi panggul.
                lifted = [np.where(c[f"foot_{s}.air"] > 0.5, 9.0, x) for s, x in zip(SIDES, tops)]
                env = np.minimum(*lifted)
                pos[:, 2] += float(env.min()) - 0.001
                env = None
            else:
                env = np.minimum(*tops)
        if c.auto_height == "locomotion" and env is not None:
            r = 2
            low = np.min([np.roll(env, j) for j in range(-r, r + 1)], 0)
            low = soften(low, True, 1.6)
            low = low - max(0.0, float((low - env).max()))
            pos[:, 2] += c.pendulum * low + (1 - c.pendulum) * low.min() - 0.002
        elif c.auto_height:
            pos[:, 2] += top
        st["P"]["hips"], st["D"]["hips"] = pos, D_hips

        for b in ("spine", "chest"):
            self.child(st, b, ypr(c[f"{b}.pitch"], c[f"{b}.yaw"], c[f"{b}.roll"]))
        # Kepala menstabilkan diri terhadap ayunan badan seperti orang beneran;
        # leher mengambil sebagian supaya sambungannya tidak patah di satu titik.
        steady = c["head.steady"]
        # head.ref: arah hadap yang dianggap lurus, dipakai kalau badan ikut berputar.
        ref = c["head.ref"]
        lean = T(partial(rot("z", -ref) @ st["D"]["chest"], steady))
        want = lean @ ypr(c["head.pitch"], c["head.yaw"], c["head.roll"])
        self.child(st, "neck", partial(want, 0.42))
        self.child(st, "head", eye)
        st["D"]["head"] = st["D"]["chest"] @ want
        for s in SIDES:
            self.child(st, f"eye_{s}", eye)

        st["miss_leg"], st["knee_side"] = {}, {}
        for s in SIDES:
            thigh, shin, foot = f"thigh_{s}", f"shin_{s}", f"foot_{s}"
            hip = self.attach(st, "hips", self.head[thigh])
            ankle, D_foot, D_toe = feet[s]
            free = None
            if c.feet[s]:
                ankle, D_foot, D_toe, free = self.foot_track(st, c, s)
            out = SIGN[s] * (c[f"foot_{s}.yaw"] * 0.8 + c[f"knee_{s}.out"])
            pole = apply(rot("z", out + 0.5 * c["hip.yaw"]), np.array([0, -1.0, 0]))
            pole = pole + np.array([0, 0, 0.25]) * c["knee.lift"][:, None]
            pole = pole if free is None else free
            knee, end, side, _, miss = self.two_bone(hip, ankle, pole, self.len[thigh], self.len[shin], 0.4259)
            st["miss_leg"][s], st["knee_side"][s] = miss, side
            y = unit(knee - hip)
            x = unit(np.cross(y, side))
            st["P"][thigh], st["D"][thigh] = hip, frame(x, y, np.cross(x, y)) @ self.R[thigh].T
            y = unit(end - knee)
            st["P"][shin], st["D"][shin] = knee, frame(x, y, np.cross(x, y)) @ self.R[shin].T
            st["P"][foot], st["D"][foot] = end, D_foot
            st["P"][f"toe_{s}"] = self.attach(st, foot, self.head[f"toe_{s}"])
            st["D"][f"toe_{s}"] = D_toe
        return st

    def shoulder(self, st, c, s, extra=0.0):
        g = SIGN[s]
        self.child(st, f"shoulder_{s}",
                   rot("z", -g * c[f"shoulder_{s}.fwd"]) @ rot("y", -g * (c[f"shoulder_{s}.up"] + extra)))
        st["P"][f"upper_arm_{s}"] = self.attach(st, f"shoulder_{s}", self.head[f"upper_arm_{s}"])

    def arm_fk(self, st, c, s):
        """Lengan menggantung: sudut bahu dan siku terhadap dada."""
        g, a = SIGN[s], f"arm_{s}"
        self.shoulder(st, c, s)
        hang = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, -1.0, 0]]).T
        up = (st["D"]["chest"] @ rot("y", -g * c[f"{a}.out"]) @ rot("x", -c[f"{a}.fwd"])
              @ hang @ rot("y", g * c[f"{a}.twist"]))
        fore = up @ rot("x", c[f"{a}.elbow"])
        hand = (fore @ rot("y", g * c[f"{a}.pron"]) @ rot("x", c[f"{a}.dev"])
                @ rot("z", -g * c[f"{a}.flex"]))
        self.finish_arm(st, c, s, up, fore, hand)

    def finish_arm(self, st, c, s, up, fore, hand):
        """Bagi puntiran ke lengan bawah dan telapak supaya pergelangan tidak melintir."""
        ub, fb, hb = f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"
        q = to_quat(T(fore) @ hand)
        q = np.where(q[:, :1] < 0, -q, q)
        twist = np.unwrap(2 * np.arctan2(q[:, 2], q[:, 0]))
        st.setdefault("twist", {})[s] = np.degrees(twist)
        fore = fore @ rot("y", np.degrees(twist) * 0.6)
        g, a = SIGN[s], f"arm_{s}"
        hand = hand @ rot("x", c[f"{a}.lag_dev"]) @ rot("z", -g * c[f"{a}.lag_flex"])
        st["D"][ub] = up @ self.R[ub].T
        st["P"][fb] = self.attach(st, ub, self.head[fb])
        st["D"][fb] = fore @ self.R[fb].T
        st["P"][hb] = self.attach(st, fb, self.head[hb])
        st["D"][hb] = hand @ self.R[hb].T
        axes = self.R[hb]
        lag = c[f"{a}.lag_finger"]
        for name, first, second in (("fingers", "f1", "f2"), ("index", "i1", "i2")):
            for i, key in ((1, first), (2, second)):
                curl = c[f"hand_{s}.{key}"] + lag * (0.6 if i == 1 else 1.0)
                self.child(st, f"{name}_{i}_{s}", axes @ rot("z", -g * curl) @ axes.T)
        for i, key in ((1, "t1"), (2, "t2")):
            curl = c[f"hand_{s}.{key}"]
            sweep = rot("x", g * c[f"hand_{s}.tx"]) if i == 1 and np.any(c[f"hand_{s}.tx"]) else np.eye(3)
            self.child(st, f"thumb_{i}_{s}",
                       axes @ sweep @ rot("y", g * curl) @ rot("z", -g * curl * 0.35) @ axes.T)

    def read_hand(self, st, s, i=0, space="chest"):
        """Pose tangan sekarang dalam ruang dada, buat titik awal dan akhir IK."""
        g = SIGN[s]
        D = st["D"][space][i]
        up = st["D"][f"upper_arm_{s}"][i] @ self.R[f"upper_arm_{s}"]
        hand = st["D"][f"hand_{s}"][i] @ self.R[f"hand_{s}"]
        pos = D.T @ (st["P"][f"hand_{s}"][i] - st["P"][space][i]) + self.head[space]
        return {"space": space, "pos": pos, "pole": -(D.T @ up[:, 2]),
                "fingers": D.T @ hand[:, 1], "palm": g * (D.T @ hand[:, 0])}

    def arm_ik(self, st, c, s):
        """Pergelangan mengejar rangkaian pose kunci; tiap kunci boleh beda ruang."""
        g = SIGN[s]
        keys = c.hands[s]
        track = lambda part, turn: self.track(st, c, keys, part, turn)
        target = track("pos", self.attach)
        target = target + np.stack((c[f"ik_{s}.x"] * g, c[f"ik_{s}.y"], c[f"ik_{s}.z"]), -1)
        pole = track("pole", self.turn)
        f = unit(track("fingers", self.turn))
        palm = track("palm", self.turn)
        # Bahu ikut naik begitu tangan lewat setinggi dada, ini yang bikin lengan
        # pendek tidak kelihatan copot dari badan.
        local = apply(T(st["D"]["chest"]), target - st["P"]["chest"]) + self.head["chest"]
        w = np.clip((local[:, 2] - 0.88) / 0.36, 0, 1)
        self.shoulder(st, c, s, 20 * w * w * (3 - 2 * w))
        a = st["P"][f"upper_arm_{s}"]
        l1, l2 = self.len[f"upper_arm_{s}"], self.len[f"forearm_{s}"]
        elbow, end, side, u, miss = self.two_bone(a, target, pole, l1, l2, ARM_REACH)
        st.setdefault("miss_arm", {})[s] = miss
        x = unit(np.cross(u, -side))
        y = unit(elbow - a)
        up = frame(x, y, np.cross(x, y))
        y = unit(end - elbow)
        fore = frame(x, y, np.cross(x, y))
        n = unit(palm - f * np.sum(palm * f, -1, keepdims=True)) * g
        self.finish_arm(st, c, s, up, fore, frame(n, f, np.cross(n, f)))

    def solve(self, c):
        for s in SIDES:
            ks = c.shape[s]
            for j, key in enumerate(SHAPE_KEYS):
                lag = 0.035 * (key in ("f1", "i2", "t2")) + 0.07 * (key == "f2")
                ts = [(t + lag if (c.loop or 0 < t < c.dur) else t, (SHAPES[n] + (0,))[j]) for t, n in ks]
                c.ch[f"hand_{s}.{key}"] = (c.curve(ts) + (c.ch.get(f"curl_{s}", 0) if key[0] != "t" else 0)
                                              + c.ch.get(f"hand_{s}.{key}_add", 0))
        st = self._once(c)
        self._drag(c, st)
        return self._once(c)

    def _once(self, c):
        st = self.body(c)
        for s in SIDES:
            (self.arm_ik if c.hands[s] else self.arm_fk)(st, c, s)
        return st

    def _drag(self, c, st):
        """Telapak dan jari ketinggalan sedikit dari lengan yang bergerak."""
        for s in SIDES:
            p = st["P"][f"hand_{s}"]
            if c.loop:
                v = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) * FPS / 2
            else:
                v = np.gradient(p, axis=0) * FPS
            hand = st["D"][f"hand_{s}"] @ self.R[f"hand_{s}"]
            local = apply(T(hand), v)
            local = 0.9 * np.tanh(local / 0.9)
            follow = Clip("tmp", c.dur, c.loop, {})
            w = c.drag[s] * (1 if c.loop else np.clip(np.minimum(c.t, c.dur - c.t) / 0.2, 0, 1))
            for i, name in ((0, "a"), (2, "b")):
                follow.ch[name] = soften(local[:, i], c.loop, 1.5)
            c.ch[f"arm_{s}.lag_flex"] = -SIGN[s] * follow.late("a", 0.06) * 24 * w
            c.ch[f"arm_{s}.lag_dev"] = -follow.late("b", 0.06) * 18 * w
            c.ch[f"arm_{s}.lag_finger"] = -SIGN[s] * follow.late("a", 0.12) * 22 * w
        for k, v in c.lag0.items():
            c.ch[k] = c.ch[k] + v * np.cos(np.pi / 2 * np.clip(c.t / 0.25, 0, 1)) ** 2

    def local_quats(self, st):
        out = {}
        for b in self.names:
            p = self.parent[b]
            Dp = st["D"][p] if p else np.eye(3)
            out[b] = continuous(to_quat(self.R[b].T @ T(np.broadcast_to(Dp, st["D"][b].shape))
                                        @ st["D"][b] @ self.R[b]))
        move = st["P"]["hips"] - self.head["hips"]
        return out, apply(self.R["hips"].T, move)
