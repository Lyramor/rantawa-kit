"""Pak Somad, 58 tahun, ketua RT. Peci hitam, kumis putih tebal, batik, perut buncit.

    Blender -b --factory-startup -P build_somad.py [-- turn face pose clip]
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import extras_cast as E
from extras_cast import B

WHITE_HAIR = "#EFE8DC"


def wrinkles(c):
    dark = "#93592F"
    for s in (1, -1):
        for dz, tip in ((.010, .022), (-.003, .004), (-.016, -.014)):
            E.crease(c, [(s * .150, 1.258 + dz), (s * .163, 1.258 + dz + (tip - dz) * .5), (s * .176, 1.258 + tip)], .0020, dark)
        E.crease(c, [(s * .064, 1.216), (s * .092, 1.206), (s * .122, 1.214)], .0024, dark)
        E.crease(c, [(s * .052, 1.200), (s * .082, 1.182), (s * .098, 1.150), (s * .098, 1.118)], .0030, dark)
    E.crease(c, [(-.060, 1.372), (0, 1.377), (.060, 1.372)], .0022, dark)
    E.crease(c, [(-.012, 1.318), (-.009, 1.332), (-.011, 1.344)], .0018, dark)
    E.crease(c, [(.012, 1.318), (.009, 1.332), (.011, 1.344)], .0018, dark)


def build():
    c = B.Character("somad", scale=.96, build=B.Build.preset("belly", belly=.066, chest_w=.156, chest_d=.120, waist_w=.164, arm=.054), skin="skin_3")
    E.add_face(c, B.Face(width=1.02, jaw=1.12, cheek=1.16, chin=.016, eye_w=.0375, eye_up=.0300, eye_lo=.0255, eye_tilt=-.003, lid=.26,
                         iris=.0265, pupil=.0140, iris_color="#4E3222", lash=.0024, brow_h=.0150, brow_z=.0600, brow_arch=.010, brow_tilt=.007,
                         brow_x=(-.040, .050), brow_color=WHITE_HAIR, nose=(.037, .029, .024), nose_z=1.212, mouth_w=.036, mouth_z=1.126,
                         mouth_curve=.0020, lip="#8E5644", blush=.50, ear=1.15, creases=0))
    wrinkles(c)
    E.moustache_thick(c, WHITE_HAIR)
    c.add("outfit", B.shirt(c, "#6B4229", sleeve=.44, buttons="#3E5A73", tag="batik", paint=E.batik_ceplok()),
          B.trousers(c, "#4B4442", hem=.055, ease=.014, flare=.004), B.sandals(c, "#6A4128", "ink", "strap"), E.watch(c))
    c.add_skin(arm_from=.32, leg_from=.12, foot="shod")
    c.add("hair", E.hair_under_peci(c, "#CFC8BE"), E.peci(c))
    return c


if __name__ == "__main__":
    E.run(build())
