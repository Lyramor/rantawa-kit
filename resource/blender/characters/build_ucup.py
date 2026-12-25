"""Ucup, 23 tahun, tetangga kamar yang heboh. Kemeja pantai toska, celana pendek, tas selempang.

    Blender -b --factory-startup -P build_ucup.py [-- turn face pose clip]
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras_cast as E
from extras_cast import B


def build():
    c = B.Character("ucup", scale=1.06, build=B.Build.preset("slim", chest_w=.118, waist_w=.102, hip_w=.120, arm=.037, forearm=.034), skin="skin_3")
    # Muka panjang dan sempit, mata melek, alis tinggi, senyum miring: kayak selalu
    # baru nemu ide buruk.
    E.add_face(c, B.Face(width=.965, jaw=.83, cheek=.82, chin=.052, eye_w=.0425, eye_up=.0385, eye_lo=.0320, eye_tilt=.001, lid=.06,
                         iris=.0295, pupil=.0155, iris_color="#6A3B20", lash=.0026, brow_h=.0088, brow_z=.0790, brow_arch=.017, brow_x=(-.036, .040),
                         nose=(.027, .030, .021), nose_z=1.200, mouth_w=.047, mouth_z=1.116, mouth_curve=.0135, lip="#8E4F3C", lip_h=.0032,
                         blush=.30, ear=1.25), skew=.0035, brow_lift=.006,
               eye_shift=(-.006, .010, 0), temple=((.128, -.128, 1.262), (.088, .092, .092)))
    E.moustache_thin(c, "#2A211E", half=.047, z=1.157, drop=.012, r=.0042)
    shirt = E.loose_hem(c, lambda: B.shirt(c, "teal", sleeve=.46, open_=.022, hem=.462, collar="#418A84", paint=B.flower_print("teal", "cream", "mustard", "#7FB58A", spacing=.100, size=1.25, seed=4)))
    c.add("outfit", shirt, E.shorts_seat(c, "#E9D8B8"), B.sandals(c, "#3F6E96", "cream", "thong"), E.sling_bag(c))
    c.add_skin(arm_from=.34, leg_from=.355, foot="shod")
    c.add("hair", E.hair_spiky(c, "#382C26"))
    return c


if __name__ == "__main__":
    E.run(build())
