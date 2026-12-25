"""Ibu muda menggendong bayi dengan jarik batik. Bayinya ikut tulang dada.

    Blender -b --factory-startup -P build_npc_ibu_gendong.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("npc_ibu_gendong", scale=.95, build="soft", skin="#D39A6C", detail=.55)
    X.add_face(c, B.Face(width=.99, jaw=.96, cheek=1.06, eye_w=.0425, eye_up=.0345, eye_lo=.0305, eye_tilt=.002, lid=.20, iris_color="#4E3123", lash=.0032, wing=.007,
                      brow_h=.0068, brow_arch=.013, brow_z=.0675, nose=(.026, .021, .017), mouth_w=.036, mouth_curve=.0095, lip="#BC5A4C", lip_h=.0048, blush=.65))
    c.add("outfit", B.tee(c, "#D08A72", sleeve=.60, hem=.480, loose=.004, target=4400)[:1], X.ring_collar(c, "#B8735D"))
    low = B.skirt(c, "#4F6472", waist=.60, hem=.100, flare=.050, pleat=.022, target=3000)
    low[0].weight = X.seat_weights(c.b)
    c.add("outfit", low, B.sandals(c, "#A65F43", "#5A4A44", "slide"), X.baby_sling(c, B.batik("#6B4630", "#E2C48E", "#8A5A36", step=.050)))
    c.add_skin(arm_from=.47, leg_from=.17, foot="shod")
    c.add("hair", X.hair_low_bun(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("npc/npc_ibu_gendong")
    X.sheet(c, "npc")
