"""Atasan langsungnya Jaya, 32 tahun. Ramah, santai, tipe yang dipanggil "Mas".

    Blender -b --factory-startup -P build_atasan.py [-- turn face pose clip]

Jambul tebal, bekas cukuran tipis, kemeja hijau lembut yang lengannya digulung,
celana chino, sepatu putih. Nggak pakai kacamata atau dasi supaya nggak ketuker
sama npc_kantor_pria.
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_jaya_office as O
import extras_cast as E
import extras_family as X
import extras_npc as N
import extras_office as F
from extras_cast import B

SHIRT, ROLL, HAIR = "#8FAF93", "#7E9E83", "#2B201B"


def build():
    c = B.Character("atasan", scale=1.04, build=B.Build.preset("medium", chest_w=.140, waist_w=.120, waist_d=.092, hip_w=.136, hip_d=.102, neck=.076), skin="#DDA878")
    E.add_face(c, B.Face(width=.985, jaw=.95, cheek=.92, chin=.034, eye_w=.0435, eye_up=.0345, eye_lo=.0285, eye_tilt=.002, lid=.12, iris=.0300, pupil=.0158,
                         iris_color="#6B4023", lash=.0030, brow_h=.0125, brow_arch=.012, brow_z=.0720, brow_tilt=.001, brow_x=(-.040, .046), brow_color=HAIR,
                         nose=(.027, .027, .020), nose_z=1.206, mouth_w=.044, mouth_z=1.144, mouth_curve=.0105, lip="#B0654F", lip_h=.0040, blush=.55, ear=1.0), temple=((.124, -.124, 1.262), (.088, .092, .092)), eye_shift=(-.005, .009, 0))
    N.stubble(c, .60)
    c.add("outfit", B.shirt(c, SHIRT, sleeve=.56, ease=.020, hem=.500, open_=.018, buttons="#EFE6D2", target=6000), X.rolled_cuffs(c, ROLL, .56),
          B.trousers(c, "#C4A67C", hem=.058, ease=.014, flare=.003), B.shoes(c, "#F0E6D6", "#D9C4A0", "#F0E6D6"), E.watch(c))
    c.add("outfit", N.slab(c.top.f0, (.074, .790), .052, .056, B.cloth(ROLL), .0050))
    c.add_skin(arm_from=.44, foot=None)
    c.add("hair", F.hair_back(c, HAIR, [(0, 40), (22, 40), (40, 33), (54, 16), (68, -6), (80, -8), (90, 4), (104, 2), (120, -22), (142, -36), (180, -40)],
                              volume=.018, quiff=.058, sweep=.42, ridges=25, depth=.0062))
    return c


if __name__ == "__main__":
    E.run(build(), O.CLIPS)
