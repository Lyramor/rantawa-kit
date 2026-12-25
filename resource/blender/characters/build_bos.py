"""Bos besar kantornya Jaya, 55 tahun. Tenang, rapi, nggak perlu ngomong keras.

    Blender -b --factory-startup -P build_bos.py [-- turn face pose clip]

Rambut abu disisir ke belakang dengan pelipis hampir putih, rahang lebar, kemeja
gading dan dasi biru tua. Sengaja jauh dari bapak (kurus, botak, singlet) dan
npc_bapak (perut maju, kaus).
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_jaya_office as O
import extras_cast as E
import extras_office as F
from extras_cast import B
import numpy as np

SHIRT, TIE = "#EDE3D0", "#34506B"
O.PANTS, O.LEATHER, O.SOLE = "#3E3F4A", "#3E2A24", "#2E2422"


def dress_shirt(c):
    b = c.b
    c.b = O.TuckedBuild(**vars(b))
    out = B.shirt(c, SHIRT, sleeve=.94, ease=.018, hem=.550, collar="#F4ECDC", buttons="#D8CBB2", target=6000)
    c.b = b
    return out


def necktie(c):
    """Dasi rebah di kancing, ujungnya berhenti tepat di atas kepala sabuk."""
    f, m = c.top.f0, B.cloth(TIE)
    z0 = B.rim(f, *c.top.neck)[0][2] - .010
    pts = [c.top.front(0, z) for z in np.linspace(z0, .622, 9)]
    k = B.snap_to(f, [pts[0]], .011)[0]
    clip = [c.top.front(x, .742) for x in (-.021, 0, .021)]
    w = O.at_waist(c.b)
    return [B.strap_piece(f, pts, [.013, .015, .018, .021, .024, .027, .028, .024, .004], m, .0046, .0068, w, n=44),
            B.sdf_piece(B.ell(k, (.0225, .0135, .0185)), k - .04, k + .04, m, .0045, 280, "chest"),
            B.strap_piece(f, clip, .0042, B.cmat("metal_gold", "#D9A441", .35), .0030, .0120, w, n=8)]


def build():
    c = B.Character("bos", scale=1.03, build=B.Build.preset("athletic", chest_w=.152, chest_d=.112, waist_w=.138, waist_d=.108, hip_w=.142, hip_d=.108, belly=.018, neck=.084), skin="#C98F60")
    E.add_face(c, B.Face(width=1.0, jaw=1.10, cheek=.92, chin=.020, eye_w=.0405, eye_up=.0300, eye_lo=.0270, eye_tilt=-.001, lid=.24, iris=.0280, pupil=.0150,
                         iris_color="#5A3A26", lash=.0026, brow_h=.0128, brow_arch=.009, brow_z=.0660, brow_tilt=.001, brow_x=(-.041, .048), brow_color="#6B645F",
                         nose=(.031, .029, .023), nose_z=1.205, mouth_w=.041, mouth_z=1.138, mouth_curve=.0040, lip="#A9644F", lip_h=.0036, blush=.28, ear=1.10), temple=((.124, -.124, 1.262), (.088, .092, .092)), eye_shift=(-.005, .009, 0))
    F.smile_lines(c, crow=2, forehead=1)
    trousers = O.pants(c)
    waist = B.loft(c.b.keys(.016), 2.25)
    s = dress_shirt(c)
    for p in s:
        p.weight = O.at_waist(c.b)
    s[0] = B.cull(s[0], lambda P: np.maximum(waist(P), P[:, 2] - O.WAIST + .010), .004)
    c.add("outfit", s, O.cuffs(c, SHIRT), trousers, O.belt(c, waist), O.loafers(c), necktie(c))
    c.add_skin(arm_from=.80)
    c.add("hair", F.hair_back(c, "#77716D", [(0, 50), (16, 47), (30, 53), (44, 38), (56, 18), (68, -6), (80, -8), (90, 4), (104, 2), (120, -22), (142, -36), (180, -40)],
                              volume=.018, quiff=.014, sweep=-.12, ridges=36, depth=.0042, side_color="#ADA59B"))
    return c


if __name__ == "__main__":
    E.run(build(), O.CLIPS)
