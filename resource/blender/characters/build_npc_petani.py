"""Pak tani. Caping bambu, kemeja biru pudar tergulung, handuk leher, celana digulung, nyeker.

    Blender -b --factory-startup -P build_npc_petani.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("npc_petani", scale=.99, build="athletic", skin="#A66D43", detail=.52)
    X.add_face(c, B.Face(width=.98, jaw=1.04, cheek=.88, chin=.012, eye_w=.041, eye_up=.0310, eye_lo=.0280, lid=.20, iris_color="#4A3022",
                      brow_h=.0120, brow_arch=.006, brow_z=.0640, brow_tilt=-.003, brow_color="#2E2622",
                      nose=(.033, .025, .020), mouth_w=.040, mouth_curve=.0115, lip="#8A4E3A", blush=.25, creases=.6))
    X.wrinkles(c, forehead=0, crow=2, bags=False)
    X.mustache(c, "#3A302B", w=.054, r=.0085, z=1.180, droop=.013)
    c.add("outfit", B.shirt(c, "#6F8CA0", sleeve=.60, hem=.470, collar="#5F7B8F", placket=False, open_=.012, target=5000), X.koko_placket(c, "#5F7B8F", "cream", .495, 6, .0030),
          X.rolled_cuffs(c, "#5F7B8F", .60), X.neck_towel(c),
          B.trousers(c, "#85735C", hem=.215, ease=.020, flare=.010, target=3400), X.rolled_hems(c, "#73624D", .215, .030))
    c.add_skin(arm_from=.46, leg_from=.285, foot="bare")
    c.add("hair", X.hair_sides(c, "#33291F"), X.caping(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("npc/npc_petani")
    X.sheet(c, "npc")
