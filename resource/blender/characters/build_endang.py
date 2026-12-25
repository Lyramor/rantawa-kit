"""Bu Endang, 54 tahun, pemilik kos dan warung. Daster merah bata motif daun, celemek kunyit.

    Blender -b --factory-startup -P build_endang.py [-- turn face pose clip]
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import body as B
import numpy as np


def bangles(c):
    """Gelang emas di dua pergelangan dan anting kecil."""
    gold = B.cmat("metal_gold", "#D9A441", .35)
    out = []
    for t, r in ((.930, .0052), (.968, .0040)):
        ctr = B.on_arm(t)
        u = np.array([B.ARM[2], 0, -B.ARM[0]])
        a = np.arange(16) * 2 * np.pi / 16
        rad = .0475
        p = B.tube_piece([ctr + rad * (math.cos(x) * u + math.sin(x) * np.array([0, 1, 0])) for x in a], r, gold, "forearm_L", 8, closed=True)
        q = p.mirrored()
        q.weight = "forearm_R"
        out += [p, q]
    for s in (1, -1):
        out.append(B.ball_piece((s * .236, -.006, 1.165), (.017, .017, .017), gold, "head", 1))
    return out


def build():
    c = B.Character("endang", scale=.94, build="stout", skin="skin_2")
    c.add_face(B.Face(width=1.0, jaw=1.09, cheek=1.12, chin=.004, eye_w=.041, eye_up=.0335, eye_lo=.0300, eye_tilt=.002, lid=.18, mouth_curve=.0065,
                      iris=.0285, pupil=.0150, iris_color="#6B3D22", lash=.0034, wing=.008, brow_h=.0066, brow_arch=.017, brow_z=.067,
                      brow_tilt=.0, mouth_w=.036, lip="#B4443F", lip_h=.0052, blush=.75, nose=(.029, .022, .0185), creases=.8))
    c.add("outfit", B.dress(c, "red", hem=.205, paint=B.leaf_print("red", "#EBC79A", "#C98B4E")), B.apron(c, "mustard", trim="#B97F28"),
          B.sandals(c, "#4E9A94", "#5A4A44", "slide"))
    c.add_skin(arm_from=.24, leg_from=.275, foot="shod")
    c.add("hair", B.hair_bun(c, tie="mustard"))
    c.add("outfit", bangles(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("characters/endang")
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["turn", "face", "pose", "clip"]
    B.sheet(c, args)
