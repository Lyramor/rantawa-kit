"""Anak SD laki-laki, sekitar 9 tahun. Seragam merah putih, dasi, tas biru.

    Blender -b --factory-startup -P build_npc_anak_sd_a.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("npc_anak_sd_a", scale=.72, build=B.Build.preset("petite", belly=.012), skin="skin_2", detail=.48)
    X.add_face(c, B.Face(width=1.03, jaw=.98, cheek=1.14, chin=-.008, eye_w=.047, eye_up=.0420, eye_lo=.0350, eye_tilt=.002, lid=.04, iris=.0345, pupil=.0185,
                      iris_color="#6A3D22", brow_h=.0080, brow_arch=.010, brow_z=.0730, nose=(.0235, .019, .0155), mouth_w=.036, mouth_curve=.0100,
                      lip="#B5604F", blush=.75, ear=1.12))
    c.add("outfit", B.shirt(c, "white", sleeve=.42, hem=.500, target=4600, placket=False), X.tie(c),
          B.shorts(c, "#B0392F", hem=.265, ease=.020, target=2600), B.shoes(c, "ink", "cream", "ink"), X.socks(c))
    c.add_skin(arm_from=.29, leg_from=.33, foot=None)
    c.add("hair", X.hair_mop(c))
    c.add("prop_bag", X.school_bag(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("npc/npc_anak_sd_a")
    X.sheet(c, "npc")
