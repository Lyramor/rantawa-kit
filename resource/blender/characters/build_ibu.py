"""Ibu Jaya, 50 tahun. Kerudung krem jatuh lembut, gamis hijau sage bordir tipis.

    Blender -b --factory-startup -P build_ibu.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("ibu", scale=.92, build="soft", skin="#D3986B")
    X.add_face(c, B.Face(**X.FAMILY | dict(nose=(.026, .021, .0175), eye_w=.0415, eye_up=.0335), width=.98, jaw=1.00, cheek=1.10, chin=.004, lid=.20,
                      eye_tilt=-.001, lash=.0032, wing=.006, brow_h=.0062, brow_arch=.014, brow_z=.0665, brow_tilt=-.003, brow_color="#4A3A33",
                      mouth_w=.037, mouth_curve=.0085, lip="#B5604F", lip_h=.0048, blush=.70, ear=0, creases=.5, brow_x=(-.037, .036)), brow_travel=.72)
    X.wrinkles(c, crow=2)
    sage, line = "#9FAC93", "#EADFC2"
    gown = B.dress(c, sage, hem=.062, sleeve=.95, flare=.085, collar=False, paint=X.hem_embroidery(sage, line, .062, c.b), target=8200)
    X.heal(gown[0], above=.45)
    gown[0].weight = X.seat_weights(c.b)
    c.add("outfit", gown, X.hijab_soft(c, "#EBD9BC", over=gown), B.sandals(c, "#8A5A3C", "#5A4A44", "slide"))
    c.add_skin(arm_from=.84, leg_from=.14, foot="shod", neck=False)
    return c


if __name__ == "__main__":
    c = build()
    c.finish("characters/ibu")
    X.sheet(c, "characters")
