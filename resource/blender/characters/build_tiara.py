"""Tiara, 16 tahun, adik Jaya. Kuncir kuda, kaus kuning longgar, celana olahraga.

    Blender -b --factory-startup -P build_tiara.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("tiara", scale=.90, build="petite", skin="skin_2")
    X.add_face(c, B.Face(**X.FAMILY | dict(nose=(.0245, .021, .0165), eye_w=.0445, eye_up=.0365), width=.98, jaw=.93, cheek=.98, chin=.004, lid=.27,
                      eye_tilt=.006, lash=.0034, wing=.009, brow_h=.0080, brow_arch=.008, brow_z=.0640, brow_tilt=.004,
                      mouth_w=.032, mouth_curve=.0015, lip="#B5604F", lip_h=.0042, blush=.50))
    navy = "#3D4760"
    c.add("outfit", B.tee(c, "#DDA63C", hem=.455, sleeve=.52, loose=.020, target=6000)[:1], X.ring_collar(c, "#C98F2C"),
          B.trousers(c, navy, hem=.060, ease=.016, flare=.004, paint=X.side_stripe(navy, "cream")), B.shoes(c, "white", "cream", "#C4623F"))
    c.add("outfit", X.wristband("L", "teal", rad=.0365), X.wristband("L", "red", t=.915, r=.0042, rad=.0365))
    c.add_skin(arm_from=.38)
    c.add("hair", X.hair_teen(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("characters/tiara")
    X.sheet(c, "characters")
