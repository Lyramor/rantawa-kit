"""Kakek kampung. Peci hitam, janggut putih, baju koko gading, sarung hijau tua.

    Blender -b --factory-startup -P build_npc_kakek.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("npc_kakek", scale=.90, build="slim", skin="#C08657", detail=.62)
    X.add_face(c, B.Face(width=.96, jaw=.90, cheek=.80, chin=.010, eye_w=.040, eye_up=.0290, eye_lo=.0260, eye_tilt=-.006, lid=.30, iris_color="#5E4636",
                      brow_h=.0135, brow_arch=.012, brow_z=.064, brow_tilt=-.007, brow_color="#DDD5C8", lash=.0020,
                      nose=(.032, .027, .021), mouth_w=.034, mouth_curve=.0075, lip="#9C6250", blush=.35, ear=1.12, creases=.8))
    X.wrinkles(c, forehead=0, crow=3)
    X.mustache(c)
    X.beard(c)
    base = "#5C7A5E"
    shirt = B.Top(c, .020, .500, .60, .018, .008, neck=(-.006, c.b.neck + .016, c.b.neck + .020), drape=.0026)
    c.top = shirt
    c.add("outfit", shirt.piece(B.cloth("#EFE6D2"), target=5000), X.stand_collar(c, "#E3D7BC"), X.koko_placket(c, "#E3D7BC", "#9A6A42"),
          X.sarong_soft(c, base, B.checks(base, "#2F4A3C", "#E5CF9A", step=.082), over=False, waist=.60), B.sandals(c, "#5B4030", "ink", "slide"))
    c.add_skin(arm_from=.48, leg_from=.17, foot="shod")
    c.add("hair", X.hair_sides(c, "#DDD5C8"), X.peci(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("npc/npc_kakek")
    X.sheet(c, "npc")
