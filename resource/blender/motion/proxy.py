"""Badan boneka bulat buat pratinjau dan cek tembus. Bukan aset jadi."""
import numpy as np

SKIN, CLOTH, PANTS, SHOE, HAIR, EYE, PROP = range(7)
COLORS = [(0.89, 0.67, 0.49), (0.50, 0.60, 0.40), (0.85, 0.76, 0.60), (0.45, 0.33, 0.26), (0.20, 0.15, 0.13),
          (0.12, 0.09, 0.08), (0.62, 0.70, 0.76)]
COLORS_R = {CLOTH: (0.66, 0.42, 0.34)}  # sisi kanan beda warna supaya silang tangan terbaca

# Elipsoid tubuh untuk cek tembus: tulang, pusat, jari-jari
SOLIDS = {
    "head": ("head", (0, 0.0, 1.30), (0.225, 0.215, 0.255)),
    "chest": ("chest", (0, 0.005, 0.865), (0.150, 0.125, 0.125)),
    "belly": ("spine", (0, -0.010, 0.70), (0.165, 0.150, 0.130)),
    "pelvis": ("hips", (0, 0.010, 0.565), (0.170, 0.140, 0.115)),
}
STOUT = {"belly": ("spine", (0, -0.030, 0.70), (0.200, 0.185, 0.150))}


def ellipsoid(center, radii, seg=16, rings=10):
    v = []
    for i in range(rings + 1):
        a = np.pi * i / rings
        for j in range(seg):
            b = 2 * np.pi * j / seg
            v.append((np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)))
    f = [(i * seg + j, (i + 1) * seg + j, (i + 1) * seg + (j + 1) % seg, i * seg + (j + 1) % seg)
         for i in range(rings) for j in range(seg)]
    return np.array(v) * radii + center, f


def capsule(a, b, ra, rb, flat=1.0, wide=(1, 0, 0)):
    """Kapsul dari a ke b; flat menipiskan arah tegak lurus wide (buat jari dan telapak)."""
    a, b = np.array(a, float), np.array(b, float)
    y = (b - a) / np.linalg.norm(b - a)
    x = np.array(wide, float)
    x -= y * x.dot(y)
    if np.linalg.norm(x) < 1e-3:
        x = np.cross(y, (0, 0, 1.0))
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    prof = [(np.sin(t), -np.cos(t), 0) for t in np.linspace(0, np.pi / 2, 5)] + [(np.sin(t), -np.cos(t), 1) for t in np.linspace(np.pi / 2, np.pi, 5)]
    seg, v = 12, []
    for s, c, end in prof:
        o, r = (b, rb) if end else (a, ra)
        for j in range(seg):
            q = 2 * np.pi * j / seg
            v.append(o + y * c * r * min(1, flat * 1.4) + (x * np.cos(q) + z * np.sin(q) * flat) * s * r)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)
         for i in range(len(prof) - 1) for j in range(seg)]
    return np.array(v), f


def box(center, size):
    c, h = np.array(center, float), np.array(size, float) / 2
    v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h + c
    return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def parts(H):
    """[(tulang, verteks istirahat, sisi, warna)]"""
    out = []
    add = lambda bone, mesh, mat: out.append((bone, mesh[0], mesh[1], mat))
    for name, mat in (("pelvis", PANTS), ("belly", CLOTH), ("chest", CLOTH)):
        bone, c, r = SOLIDS[name]
        add(bone, ellipsoid(c, r), mat)
    add("neck", capsule((0, 0, 0.95), (0, 0, 1.06), 0.06, 0.06), SKIN)
    add("head", ellipsoid((0, 0, 1.30), (0.225, 0.215, 0.255), 24, 16), SKIN)
    add("head", ellipsoid((0, 0.035, 1.355), (0.238, 0.212, 0.235), 24, 16), HAIR)
    add("head", ellipsoid((0, -0.205, 1.215), (0.026, 0.026, 0.022)), SKIN)
    add("head", ellipsoid((0, -0.168, 1.150), (0.040, 0.016, 0.010)), EYE)
    for s, g in (("L", 1), ("R", -1)):
        add(f"eye_{s}", ellipsoid((g * 0.085, -0.195, 1.265), (0.024, 0.016, 0.032)), EYE)
        add("head", ellipsoid((g * 0.225, 0.0, 1.245), (0.022, 0.035, 0.045)), SKIN)
        h = lambda b: H[f"{b}_{s}"]
        cloth = CLOTH if g > 0 else 10 + CLOTH
        add(f"shoulder_{s}", capsule(h("shoulder") + [g * 0.05, 0, 0], h("upper_arm"), 0.065, 0.062), cloth)
        add(f"upper_arm_{s}", capsule(h("upper_arm"), h("forearm"), 0.058, 0.048), cloth)
        add(f"forearm_{s}", capsule(h("forearm"), h("hand"), 0.048, 0.036), SKIN)
        palm = np.array([-g * 0.76, 0, -0.65])
        across = (0, 1, 0)
        add(f"hand_{s}", capsule(h("hand"), (h("index_1") + h("fingers_1")) / 2, 0.034, 0.040, 0.62, across), SKIN)
        add(f"thumb_1_{s}", capsule(h("thumb_1"), h("thumb_2"), 0.016, 0.014), SKIN)
        add(f"thumb_2_{s}", capsule(h("thumb_2"), h("thumb_2") + [g * 0.008, -0.013, -0.026], 0.014, 0.012), SKIN)
        for f, w in (("index", 0.013), ("fingers", 0.026)):
            a, b = h(f"{f}_1"), h(f"{f}_2")
            tip = b + (b - a) * 0.9
            add(f"{f}_1_{s}", capsule(a, b, w, w, 0.013 / w, across), SKIN)
            add(f"{f}_2_{s}", capsule(b, tip, w, w * 0.9, 0.012 / w, across), SKIN)
        add(f"thigh_{s}", capsule(h("thigh"), h("shin"), 0.082, 0.062), PANTS)
        add(f"shin_{s}", capsule(h("shin"), h("foot"), 0.060, 0.046), PANTS)
        add(f"foot_{s}", capsule(h("foot") + [0, 0.005, -0.037], h("toe") + [0, 0.0, 0.002], 0.038, 0.032, 1.0, (1, 0, 0)), SHOE)
        add(f"foot_{s}", ellipsoid(h("foot") + [0, -0.045, -0.040], (0.050, 0.085, 0.035)), SHOE)
        add(f"toe_{s}", ellipsoid(h("toe") + [0, -0.030, -0.001], (0.047, 0.050, 0.029)), SHOE)
    return out


def props(clip, meta, i, t, D, P, H):
    """Benda bantu supaya kelihatan kontaknya masuk akal."""
    out = []
    at = lambda bone, p: P[bone][i] + D[bone][i] @ (np.array(p, float) - H[bone])
    if clip in ("lie_down", "lie_idle", "lie_side", "get_up"):
        # Kasur setinggi 0,34 m plus bantal, dilihat dari akar masing-masing clip.
        def bed(c, size):
            v, f = box(c, size)
            if meta["root"] == "sit":
                v = np.stack((v[:, 1] - 0.20, -v[:, 0] + 0.50, v[:, 2] + 0.34), 1)
            return v, f
        out += [bed((-0.08, 0.13, -0.10), (0.96, 1.90, 0.20)), bed((0, 0.87, 0.055), (0.60, 0.40, 0.11))]
        if clip == "lie_side":
            b = meta["prop"]["bolster"]
            out.append(capsule(np.array(b["center"]) + [0, -0.30, 0], np.array(b["center"]) + [0, 0.30, 0], b["radius"] - 0.01, b["radius"] - 0.01))
    if clip in ("typing", "drink_sit"):
        out.append(box((0, -0.36, 0.545), (0.7, 0.60 if clip == "typing" else 0.46, 0.03)))
    if clip == "typing":
        out += [box((0, -0.225, 0.572), (0.34, 0.20, 0.018)), box((0, -0.35, 0.67), (0.34, 0.015, 0.21))]
    if clip == "drink_sit":
        a, b = meta["events"]["grab"], meta["events"]["release"]
        x, y, z = meta["prop"]["glass_on_table"]
        if a <= t <= b:
            c = at("hand_R", H["hand_R"] + 0.066 * np.array([-0.65, 0, -0.76]) + 0.022 * np.array([0.76, 0, -0.65]))
            d = D["hand_R"][i] @ np.array([0, -1.0, 0])
        else:
            c, d = np.array([x, y, z + 0.065]), np.array([0, 0, 1.0])
        out.append(capsule(c - d * 0.045, c + d * 0.045, 0.028, 0.034))
    if clip in ("sit_down", "sit_idle", "stand_up", "eat_sit", "sit_talk", "sit_listen", "sit_laugh", "sit_phone", "typing", "drink_sit"):
        out.append(box((0, 0.17 + 0.03, 0.325), (0.36, 0.30, 0.03)))
        out += [box((x, y, 0.155), (0.03, 0.03, 0.31)) for x in (-0.16, 0.16) for y in (0.08, 0.33)]
    if clip == "eat_sit":
        out.append(box((0, -0.36, 0.545), (0.7, 0.46, 0.03)))
        out.append(ellipsoid((0, -0.235, 0.60), (0.075, 0.075, 0.04)))
    if clip in ("phone_look", "phone_call", "sit_phone", "walk_phone"):
        a, b = at("hand_R", H["hand_R"] + [0.0, -0.01, -0.03]), at("hand_R", H["hand_R"] + [-0.055, -0.01, -0.085])
        n = D["hand_R"][i] @ np.array([0.76, 0, -0.65]) * 0.026
        out.append(capsule(a + n, b + n, 0.030, 0.030, 0.2, D["hand_R"][i] @ np.array([0, 1.0, 0])))
    if clip == "eat_sit":
        a = at("hand_R", H["hand_R"] + 0.08 * np.array([-0.65, 0, -0.76]) + 0.015 * np.array([0.76, 0, -0.65]))
        d = D["hand_R"][i] @ (0.862 * np.array([-0.65, 0, -0.76]) + 0.507 * np.array([0, -1.0, 0]))
        out.append(capsule(a - d * 0.05, a + d * 0.105, 0.006, 0.006))
        out.append(ellipsoid(a + d * 0.125, (0.018, 0.018, 0.012)))
    if clip == "sweep":
        rows = np.array(meta["prop"]["path"])
        row = [np.interp(t, rows[:, 0], rows[:, k]) for k in range(1, 7)]
        out.append(capsule(row[:3], row[3:], 0.013, 0.013))
        out.append(box(np.array(row[3:]) + [0, 0, 0.03], (0.20, 0.06, 0.06)))
    if clip in ("carry_walk", "carry_box"):
        out.append(box((at("hand_L", (0.45, -0.0, 0.60)) + at("hand_R", (-0.45, 0.0, 0.60))) / 2 + [0, 0.0, 0.14], (0.32, 0.22, 0.22)))
    if clip == "ride_motor":
        out += [box((0, 0.10, 0.59), (0.22, 0.42, 0.06)), capsule((-0.34, -0.38, 0.80), (0.34, -0.38, 0.80), 0.016, 0.016),
                box((0, -0.17, 0.285), (0.36, 0.26, 0.03)), box((0, -0.42, 0.55), (0.28, 0.06, 0.45))]
    if clip == "cook":
        out += [box((0, -0.45, 0.30), (0.7, 0.42, 0.60)), ellipsoid((0.02, -0.40, 0.64), (0.15, 0.13, 0.04))]
    if clip == "lean_wall":
        out.append(box((0, meta["wall_back"] + 0.01, 0.75), (0.7, 0.02, 1.5)))
    return out
