"""Uji motions.glb dari berkas jadinya, bukan dari angka di memori pembuatnya.

    Blender -b --factory-startup -P check_motions.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from library import ORDER  # noqa: E402
from glb_motion import MotionFile  # noqa: E402
from proxy import SOLIDS, STOUT  # noqa: E402

# MOTION_OUT buat mencoba di folder lain dulu sebelum menimpa yang dipakai runtime.
OUT = os.environ.get("MOTION_OUT") or os.path.abspath(os.path.join(HERE, "..", "..", "glb", "motion"))
ONE_SHOT_IDLE = ("wave point laugh surprised facepalm scratch_head shrug sigh wave_big look_around cry_wipe pray_hands_greeting "
                 "bow_salim receive_salim").split()
FROM_IDLE = ONE_SHOT_IDLE + "sit_down talk_a talk_b talk_big listen".split()
# Telapak kaki yang memang tidak di lantai
OFF_FLOOR = {"ride_motor": "LR", "lean_wall": "R", "lie_idle": "LR", "lie_side": "LR", "lie_down": "LR", "get_up": "LR", "sit_floor": "LR"}
# Tinggi permukaan yang ditiduri atau diduduki, dilihat dari akar clip
BED = {"lie_idle": 0.0, "lie_side": 0.0, "get_up": 0.0, "sit_floor": 0.0}
FROM_SIT = "sit_laugh drink_sit".split()
LOOP_SIT = "sit_talk sit_listen".split()


def angle(m):
    return np.degrees(np.arccos(np.clip((np.trace(m, axis1=-2, axis2=-1) - 1) / 2, -1, 1)))


def rel(D, a, b):
    return np.swapaxes(D[a], -1, -2) @ D[b]


def main():
    mf = MotionFile(os.path.join(OUT, "motions.glb"))
    table = json.load(open(os.path.join(OUT, "motions.json")))
    fails, rows = [], []

    def need(ok, text):
        if not ok:
            fails.append(text)

    need(sorted(mf.clips) == sorted(ORDER), f"daftar clip beda: {set(ORDER) ^ set(mf.clips)}")
    need(sorted(table) == sorted(ORDER), "motions.json tidak lengkap")
    need(not mf.doc.get("meshes"), "ada mesh di motions.glb")
    data = {}
    for name in ORDER:
        info = table[name]
        time, D, P, H = data[name] = mf.load(name)
        n = len(time)
        need(abs(time[-1] - info["dur"]) < 1e-3, f"{name}: durasi {time[-1]:.3f} vs {info['dur']}")
        at = lambda bone, p: P[bone] + np.einsum("fij,j->fi", D[bone], np.array(p, float) - H[bone])

        # Kuaternion mentah: tidak boleh ada lompatan tanda
        flips, spin = 0, 0.0
        for bone, path, t, v in mf.tracks(name):
            need(abs(t[0]) < 1e-6, f"{name}: track mulai di {t[0]:.3f}")
            if path == "rotation":
                dots = np.sum(v[1:] * v[:-1], 1)
                flips += int((dots < 0).sum())
                spin = max(spin, np.degrees(2 * np.arccos(np.clip(np.abs(dots), 0, 1)).max()))
        need(flips == 0, f"{name}: {flips} kuaternion berbalik tanda")
        need(spin < 42, f"{name}: putaran {spin:.0f} derajat per frame")

        # Sambungan loop: posisi dan percepatan di jahitan dibanding di tengah clip
        pts = np.stack([P[b] for b in P] + [at(f"{b}_{s}", H[f"{b}_{s}"] + np.array([0, 0, -0.03])) for b in ("fingers_2", "index_2", "hand") for s in "LR"], 1)
        seam_p = seam_v = 0.0
        if info["loop"]:
            seam_p = np.linalg.norm(pts[-1] - pts[0], axis=-1).max() * 1000
            v0, v1 = pts[1] - pts[0], pts[-1] - pts[-2]
            jump = np.linalg.norm(v0 - v1, axis=-1)
            inner = np.linalg.norm(pts[2:] - 2 * pts[1:-1] + pts[:-2], axis=-1).max(0)
            seam_v = float((jump / np.maximum(inner, 5e-4)).max())
            need(seam_p < 0.05, f"{name}: celah loop {seam_p:.3f} mm")
            need(seam_v < 1.05, f"{name}: patahan kecepatan loop {seam_v:.2f}x")

        # Geseran kaki: dunia = lokal + laju aktor ke depan (-Y)
        slide = drift = 0.0
        travel = np.stack((np.zeros(n), -info["speed"] * time, np.zeros(n)), 1)
        if "travel" in info:
            table_ = np.array(info["travel"])
            travel[:, 1] = -np.interp(time, table_[:, 0], table_[:, 1])
        low = 9.0
        for s in "LR":
            x = H[f"foot_{s}"][0]
            heel, ball, tip = at(f"foot_{s}", (x, 0.050, 0)), P[f"toe_{s}"], at(f"toe_{s}", (x, -0.165, 0.004))
            sole = at(f"foot_{s}", (x, -0.085, 0))
            if s not in OFF_FLOOR.get(name, ""):
                low = min(low, heel[:, 2].min(), tip[:, 2].min(), at(f"toe_{s}", (x, -0.085, 0))[:, 2].min(), sole[:, 2].min())
            up = np.degrees(np.arcsin(np.clip(np.einsum("fij,j->fi", D[f"foot_{s}"], np.array([0, -1.0, 0]))[:, 2], -1, 1)))
            for a, b in info["contacts"][s]:
                i, j = int(np.ceil(a * 30 - 1e-6)), int(np.floor(b * 30 + 1e-6))
                use_heel = up > 0.01
                w = np.where(use_heel[:, None], heel, ball) + travel
                for k in range(i, j):
                    if use_heel[k] == use_heel[k + 1]:
                        slide = max(slide, np.linalg.norm((w[k + 1] - w[k])[:2]))
                for flag in (True, False):
                    run = [k for k in range(i, j + 1) if use_heel[k] == flag]
                    if len(run) > 1:
                        g = (heel if flag else ball) + travel
                        drift = max(drift, np.linalg.norm(np.ptp(g[run][:, :2], axis=0)))
        need(slide < 0.001, f"{name}: kaki geser {slide * 1000:.2f} mm per frame")
        need(low > -0.004, f"{name}: tembus lantai {low * 1000:.1f} mm")

        if name in BED:
            # Badan, lutut, dan kaki tidak boleh tenggelam di kasur atau lantai.
            def under(bone, c, r):
                return (at(bone, c)[:, 2] - np.sqrt(np.sum((D[bone][:, 2, :] * np.array(r)) ** 2, 1))).min()
            sink = min(under(*SOLIDS["pelvis"]), under(*SOLIDS["chest"]))
            for s in "LR" if name != "get_up" else "":
                sink = min(sink, (P[f"shin_{s}"][:, 2] - 0.055).min(), (P[f"foot_{s}"][:, 2] - 0.045).min(), (P[f"toe_{s}"][:, 2] - 0.02).min(),
                           (P[f"hand_{s}"][:, 2] - 0.022).min(), (P[f"forearm_{s}"][:, 2] - 0.04).min())
            low = sink - BED[name]
            need(low > -0.03, f"{name}: tenggelam {low * 1000:.0f} mm")

        # Batas sendi
        knee = max(angle(rel(D, f"thigh_{s}", f"shin_{s}")).max() for s in "LR")
        elbow = max(angle(rel(D, f"upper_arm_{s}", f"forearm_{s}")).max() for s in "LR")
        wrist = max(angle(rel(D, f"forearm_{s}", f"hand_{s}")).max() for s in "LR")
        neck = angle(rel(D, "chest", "head")).max()
        ankle = max(angle(rel(D, f"shin_{s}", f"foot_{s}")).max() for s in "LR")
        need(knee < 145, f"{name}: lutut {knee:.0f}")
        need(elbow < 150, f"{name}: siku {elbow:.0f}")
        need(wrist < 100, f"{name}: pergelangan {wrist:.0f}")
        need(neck < 45, f"{name}: leher {neck:.0f}")
        need(ankle < 62, f"{name}: mata kaki {ankle:.0f}")

        # Titik lengan terhadap badan. Angka = jarak ke permukaan (perkiraan), cm.
        def gap(solid):
            worst = 9.0
            bone, c, r = solid
            for s in "LR":
                for b, p in ((f"forearm_{s}", (H[f"forearm_{s}"] + H[f"hand_{s}"]) / 2), (f"hand_{s}", H[f"hand_{s}"]),
                             (f"hand_{s}", (H[f"index_1_{s}"] + H[f"fingers_1_{s}"]) / 2),
                             (f"fingers_2_{s}", H[f"fingers_2_{s}"] + np.array([0.016 * (1 if s == 'L' else -1), 0, -0.022]))):
                    q = np.einsum("fji,fj->fi", D[bone], at(b, p) - P[bone]) + H[bone] - np.array(c)
                    k = np.linalg.norm(q / np.array(r), axis=-1)
                    worst = min(worst, float((np.linalg.norm(q, axis=-1) * (1 - 1 / np.maximum(k, 1e-6))).min()))
            return worst * 100

        gaps = {k: gap(v) for k, v in SOLIDS.items()}
        stout = gap(STOUT["belly"])
        for k, g in gaps.items():
            need(g > 0.0, f"{name}: tangan masuk {k} {-g:.1f} cm")
        low = 0.0 if low > 8 else low
        rows.append((name, time[-1], info["loop"], seam_p, seam_v, slide * 1000, drift * 1000, low * 1000, spin, knee, elbow, wrist, neck, *gaps.values(), stout))

    def same(a, i, b, j, tol=0.0005, deg=0.3):
        pa, pb = data[a][2], data[b][2]
        worst = max(np.linalg.norm(pa[k][i] - pb[k][j]) for k in pa)
        turn = max(angle(np.swapaxes(data[a][1][k][i], -1, -2) @ data[b][1][k][j]) for k in pa)
        need(worst < tol and turn < deg, f"sambungan {a}[{i}] ke {b}[{j}]: {worst * 1000:.2f} mm, {turn:.2f} derajat")
        return worst * 1000, turn

    def across(a, i, b, j):
        """Sambungan yang akarnya pindah: samakan dulu ke ruang rebah."""
        o, turn = np.array([-0.20, 0.50, 0.34]), np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1]])
        worst = max(np.linalg.norm(turn @ (data[a][2][k][i] - o) - data[b][2][k][j]) for k in data[a][2] if k not in ("root", "rig"))
        deg = max(angle((turn @ data[a][1][k][i]).T @ data[b][1][k][j]) for k in data[a][1] if k not in ("root", "rig") and not k.startswith("eye"))
        need(worst < 0.0005 and deg < 0.3, f"sambungan {a} ke {b}: {worst * 1000:.2f} mm, {deg:.2f} derajat")
        return worst * 1000, deg

    joins = [across("lie_down", -1, "lie_idle", 0), across("sit_idle", 0, "get_up", -1), same("lie_down", 0, "sit_idle", 0), same("get_up", 0, "lie_idle", 0),
             same("run_stop", 0, "run", 0, 0.002, 1.0), same("run_stop", -1, "idle", 0)]
    joins += [same(k, 0, "sit_idle", 0) for k in FROM_SIT] + [same(k, -1, "sit_idle", 0) for k in FROM_SIT]
    joins += [same(k, 0, "sit_idle", 0, 0.0015, 1.0) for k in LOOP_SIT]
    joins += [same("sit_down", -1, "sit_idle", 0), same("stand_up", 0, "sit_idle", 0), same("stand_up", -1, "idle", 0)]
    joins += [same(k, 0, "idle", 0, *((0.0015, 1.0) if k.startswith(("talk", "listen")) else ())) for k in FROM_IDLE] + [same(k, -1, "idle", 0) for k in ONE_SHOT_IDLE]
    print("clip          dur  loop seam_mm seam_v slide_mm drift_mm floor_mm spin knee elbow wrist neck | jarak cm head chest belly pelvis stout")
    for r in rows:
        print(f"{r[0]:13s} {r[1]:4.2f} {'ya ' if r[2] else '-  '} {r[3]:6.3f} {r[4]:5.2f} {r[5]:7.3f} {r[6]:7.3f} {r[7]:7.1f}  {r[8]:4.0f} {r[9]:4.0f} {r[10]:4.0f} {r[11]:4.0f} {r[12]:4.0f}  | "
              + " ".join(f"{x:5.1f}" for x in r[13:]))
    print(f"sambungan antar clip, terburuk: {max(j[0] for j in joins):.3f} mm, {max(j[1] for j in joins):.3f} derajat")
    print("LULUS semua" if not fails else "GAGAL:\n  " + "\n  ".join(fails))


main()
