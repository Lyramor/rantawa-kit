"""Anak SD perempuan, sekitar 8 tahun. Seragam merah putih, dua kepang berpita, tas kuning.

    Blender -b --factory-startup -P build_npc_anak_sd_b.py [-- turn face clip quick]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[0] / "lib")]
import body as B
import extras_family as X


def build():
    c = B.Character("npc_anak_sd_b", scale=.70, build="petite", skin="#C98A5B", detail=.42)
    X.add_face(c, B.Face(width=1.02, jaw=.93, cheek=1.12, chin=-.006, eye_w=.0475, eye_up=.0430, eye_lo=.0350, eye_tilt=.004, lid=.05, iris=.0350, pupil=.0185,
                      iris_color="#54301F", lash=.0036, wing=.010, brow_h=.0058, brow_arch=.013, brow_z=.0720, nose=(.0220, .018, .0145), mouth_w=.031,
                      mouth_curve=.0110, lip="#C0604F", lip_h=.0042, blush=.85))
    c.add("outfit", B.shirt(c, "white", sleeve=.42, hem=.500, target=4400, placket=False), X.tie(c, z1=.735))
    low = B.skirt(c, "#B0392F", waist=.60, hem=.235, flare=.055, pleat=.030, n_pleat=14, target=3400)
    low[0].weight = X.seat_weights(c.b)
    c.add("outfit", low, B.shoes(c, "ink", "cream", "ink"), X.socks(c, .175))
    c.add_skin(arm_from=.29, leg_from=.31, foot=None)
    c.add("hair", X.hair_braids(c, target=6800))
    c.add("prop_bag", X.school_bag(c, "#E0A63A", "#C4623F"))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("npc/npc_anak_sd_b")
    X.sheet(c, "npc")
