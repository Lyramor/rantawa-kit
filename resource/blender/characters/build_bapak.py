"""Bapak Jaya, 55 tahun. Rambut beruban tipis, singlet putih, sarung kotak biru.

    Blender -b --factory-startup -P build_bapak.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("bapak", scale=.98, build="slim", skin="#BD8052")
    X.add_face(c, B.Face(**X.FAMILY | dict(nose=(.030, .026, .020), eye_up=.0315, eye_lo=.0290), width=.97, jaw=.94, cheek=.80, chin=.016, lid=.24,
                      eye_tilt=-.003, brow_h=.0125, brow_arch=.008, brow_z=.0660, brow_tilt=-.003, brow_color="#5F564F",
                      mouth_w=.036, mouth_curve=.0035, lip="#9A5B45", blush=.22, creases=.8))
    X.wrinkles(c, forehead=2, crow=3)
    top = X.singlet_real(c, "white")
    c.add("outfit", top, X.sarong_soft(c, "#7FA6BC", B.checks("#7FA6BC", "#34566F", "#EFE4CC", step=.074)), B.sandals(c, "#6B4A34", "ink", "slide"))
    X.shod_feet(c, .17)
    c.add("hair", X.hair_balding(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("characters/bapak")
    X.sheet(c, "characters")
