"""Mbak Wulan, 29 tahun, kurir KILATKU. Kerudung olahraga, jaket oranye-krem, tas boks lepasan.

    Blender -b --factory-startup -P build_wulan.py [-- turn face pose clip]
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras_cast as E
from extras_cast import B
import numpy as np

HIJAB = "#B58A8E"      # dusty rose, hangat dan beda dari jaket, celana, dan kulit


def build():
    c = B.Character("wulan", scale=.98, build="athletic", skin="#C4875A")
    # Rahang tegas, alis lurus naik ke luar, mata terang: orang yang sudah hafal jalan tikus.
    E.add_face(c, B.Face(width=.98, jaw=.92, cheek=.84, chin=.014, eye_w=.0455, eye_up=.0370, eye_lo=.0300, eye_tilt=.0075, lid=.06,
                         iris=.0305, pupil=.0160, iris_color="#8A5228", lash=.0036, wing=.009, brow_h=.0088, brow_z=.0625, brow_arch=.006,
                         brow_tilt=.006, brow_x=(-.038, .044), nose=(.024, .022, .017), mouth_w=.038, mouth_z=1.145, mouth_curve=.0085,
                         lip="#A9554A", lip_h=.0044, blush=.55, ear=0), skew=.0015, jaw_amt=.45)
    chevron = lambda x, z, y: (.812 + .30 * x - z) * .95
    jk = B.jacket(c, "orange", "cream", gap=0, ease=.028, trim="cream", panels=[("cream", chevron)])
    # Kain oranye di balik panel krem dibuang; kalau tidak, dia menyembul waktu lengan turun.
    edge = c.top.wide + .025
    under = lambda P: np.maximum.reduce([chevron(np.abs(P[:, 0]), P[:, 2], 0) + .018, np.abs(P[:, 0]) - edge, P[:, 2] - .975])
    jk[0] = B.cull(jk[0], under, .0)
    olive = B.cloth("#77704F")
    E.flat_nape(c)
    hijab = E.hijab_sport_drape(c, HIJAB, jk)
    c.add("outfit", jk, E.badge(c, (.058, -.15, .752)),
          B.trousers(c, "#77704F", hem=.062, ease=.018, flare=.000, stack=.0042), E.cargo_pockets(c, olive), B.shoes(c, "#7E8C8E", "cream", "orange"))
    c.add_skin(arm_from=.80, neck=False)
    c.add("hair", hijab)
    c.add("prop_courier_bag", E.courier_bag(c))
    return c


if __name__ == "__main__":
    E.run(build())
