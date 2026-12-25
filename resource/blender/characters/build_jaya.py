"""Jaya, 22 tahun, tokoh utama. Hoodie hijau lumut kebesaran, celana krem, ransel oranye.

    Blender -b --factory-startup -P build_jaya.py [-- turn face pose clip]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import body as B
import numpy as np


def backpack(c, color="#B9602F", trim="#8A4526"):
    """Ransel. Semua bagian ikut `chest`, jadi satu benda kaku yang wajar di punggung."""
    t, m, mt = c.top, B.cloth(color), B.cloth(trim)
    f0 = t.f0
    back = t.front(0, .74, back=True)[1]
    y = back + .058
    bag = B.union([B.rbox((0, y, .735), (.112, .060, .150), .050), B.rbox((0, y - .012, .800), (.098, .052, .100), .048)], .04)

    def shell(P):
        seam = B.bump(np.abs(P[:, 1] - y - .022), 0, .004) * .0028
        return bag(P) + seam
    pocket = lambda P: B.smax(B.rbox((0, y + .058, .675), (.078, .030, .070), .026)(P), -(bag(P) + .01), .01)
    out = [B.sdf_piece(shell, (-.15, back - .03, .55), (.15, y + .10, .93), m, .0066, 1300, "chest"),
           B.cull(B.sdf_piece(pocket, (-.11, y + .01, .58), (.11, y + .12, .77), mt, .006, 700, "chest"), bag, .002)]
    zip_ = B.snap_to(pocket, [(x, y + .10, .722 + .006 * np.cos(x * 20)) for x in (-.056, -.03, 0, .03, .056)], .001)
    out.append(B.tube_piece(zip_, .0034, B.cloth("cream"), "chest", 6))
    out.append(B.tube_piece([(-.030, y - .02, .888), (-.026, y - .016, .912), (.026, y - .016, .912), (.030, y - .02, .888)], .008, mt, "chest"))
    for s in (1, -1):
        # Tali: dari atas tas, lewat pundak, turun di dada, balik ke bawah tas.
        pts = [(s * .070, back + .012, .872), (s * .098, .055, .960), (s * .104, .0, .985), (s * .104, -.06, .950), (s * .108, -.13, .860),
               (s * .118, -.14, .770), (s * .150, -.09, .690), (s * .175, -.0, .655), (s * .140, .09, .640), (s * .080, back + .01, .632)]
        q = np.array(pts)
        out.append(B.strap_piece(t.torso_only, q, [.017, .021, .022, .022, .020, .016, .010, .009, .009, .010], mt, .0062, .0052, "chest", n=54))
        # Tas memotong ujung talinya sendiri, jadi tidak ada ujung yang menggantung.
    return out


def build():
    c = B.Character("jaya", scale=1.0, build="medium", skin="skin_2")
    c.add_face(B.Face(jaw=.98, cheek=.86, chin=.010, lid=.15, brow_h=.0145, brow_z=.0700, eye_w=.043, eye_up=.0350, eye_lo=.0305,
                      nose=(.028, .024, .019), mouth_curve=.0055, blush=.40))
    h = B.hoodie(c, "#75805C", trim="#626D4C")
    c.add("outfit", h, B.trousers(c, "#D9C4A0", hem=.050, ease=.014, flare=.004), B.sandals(c, "#7A5236", "ink", "strap"))
    c.add_skin(arm_from=.80, leg_from=.12, foot="shod")
    c.add("hair", B.hair_curly(c, hairline=[(0, 27), (25, 25), (44, 18), (58, 6), (70, -10), (80, -12), (90, 3), (104, 2), (118, -24), (140, -42), (180, -47)], target=8200))
    c.add("prop_backpack", backpack(c))
    return c


if __name__ == "__main__":
    c = build()
    c.finish("characters/jaya")
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["turn", "face", "pose", "clip"]
    B.sheet(c, args)
