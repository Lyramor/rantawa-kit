"""Nadia, 24 tahun, ceplas-ceplos. Bob belah samping, kacamata bulat, blazer terong.

    Blender -b --factory-startup -P build_nadia.py [-- turn face pose clip]
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras_cast as E
from extras_cast import B


def build():
    c = B.Character("nadia", scale=.97, build=B.Build.preset("petite", hip_w=.134, bust=.010), skin="skin_1")
    # Kelopak setengah turun dan satu alis naik: tatapan "serius lo?".
    E.add_face(c, B.Face(width=.97, jaw=.88, cheek=.92, chin=.012, eye_w=.0420, eye_up=.0355, eye_lo=.0300, eye_tilt=.006, lid=.20,
                         iris=.0300, pupil=.0160, iris_color="#5B3A2C", lash=.0040, wing=.010, brow_h=.0072, brow_z=.0760, brow_arch=.009,
                         brow_tilt=.003, brow_x=(-.036, .044), brow_color="#2C2026", nose=(.021, .019, .015), mouth_w=.031, mouth_z=1.143,
                         mouth_curve=.0020, lip="#A84E5C", lip_h=.0052, blush=.50, ear=.9), skew=.0030, brow_lift=.009)
    jas = B.blazer(c, "#694162", "white")   # [1] dan [2] kaus bawaan, diganti crew_tee
    for p in (jas[0], *jas[3:]):
        p.weight = E.lap_weights(c.b)
    c.add("outfit", jas[:1], jas[3:], E.crew_tee(c), B.trousers(c, "#3D363B", hem=.060, ease=.010, flare=.002), B.shoes(c, "white", "cream", "#D9CDBB"))
    c.add_skin(arm_from=.80)
    c.add("hair", E.hair_bob_side(c, "#33252B"))
    c.add("glasses", E.glasses(c))
    return c


# Pose duduk paling sering dia pakai, dan paling cepat ketahuan kalau keliman kausnya salah.
SEATED = [("sit_idle", 1.0, .34), ("sit_talk", 1.0, .34), ("sit_talk", 3.0, .34), ("typing", 1.0, .34), ("eat_sit", 1.0, .34), ("eat_sit", 2.4, .34),
          ("sit_floor", 1.0, None), ("walk", .15, None), ("idle_hips", 1.7, None)]


if __name__ == "__main__":
    E.run(build(), SEATED)
