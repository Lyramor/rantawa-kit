"""Bagian bersama buat orang kantornya Jaya: rambut disisir ke belakang dan garis umur.

Dipisah supaya berkas extras lain, yang juga dipakai tokoh lama, nggak ikut berubah.
"""
import extras_family as X
from extras_cast import B
import numpy as np


def hair_back(c, color, hairline, volume=.016, quiff=0.0, sweep=0.0, ridges=15, depth=.0030, side_color=None, target=7600):
    """Rambut disisir ke belakang: satu massa halus dengan alur sisir yang dangkal.
    Helai satu-satu dicoba duluan dan jadinya malah kayak kepang rapat.

    quiff = tinggi jambul depan, sweep = miringnya sisiran (radian). side_color buat
    yang pelipisnya sudah beruban."""
    def extra(az, el, q):
        r = np.linalg.norm(q, axis=1)
        lat = np.arcsin(np.clip(q[:, 0] / r, -1, 1))            # kiri-kanan
        th = np.arctan2(q[:, 2], -q[:, 1])                      # 0 muka, pi belakang
        th = np.where(th < -np.pi / 2, th + 2 * np.pi, th)      # tengkuk lanjut dari pi, jangan loncat ke minus
        top = B.smooth(1.15, .55, np.abs(lat)) * B.smooth(.12, .55, th)
        t = volume * B.smooth(1.25, .70, np.abs(lat)) * B.smooth(-.2, .6, th)
        # Jambulnya mundur sedikit dari garis rambut dan condong ke satu sisi.
        t = t + quiff * np.exp(-((th - 1.12) / .42) ** 2) * np.exp(-((lat - .16 * np.sign(sweep)) / .52) ** 2)
        a = lat + sweep * (th - .7) + .05 * np.sin(3 * th + 4 * lat)
        comb = np.cos(ridges * a + 1.1 * np.sin(2.3 * a + 1)) * (.62 + .38 * np.cos(ridges * .43 * a + 2))
        side = np.cos(np.radians(el) * 21 + .55 * np.radians(az) + .4 * np.sin(np.radians(az) * 5))
        return t + depth * (comb * top + .55 * side * (1 - top))
    cap = B.scalp_cap(c, hairline, .011, 4, extra)
    out = B.hair_piece(c, cap, [], color, voxel=.0052, target=target)
    if side_color:
        def temple(P):
            q = P - B.SCALP_O
            az = np.degrees(np.arctan2(np.abs(q[:, 0]), -q[:, 1]))
            el = np.degrees(np.arctan2(q[:, 2], np.hypot(q[:, 0], q[:, 1])))
            # Batas atasnya miring turun ngikutin arah sisir, nyambung di tengkuk.
            edge = np.radians(-4 + 30 * B.smooth(180, 50, az) + 1.6 * np.sin(np.radians(180 - az) * 9) - el) * .24
            return B.smax(cap(P) - .0042, -edge, .006)
        out += B.hair_piece(c, temple, [], side_color, voxel=.0052, target=2600)
    return out


def smile_lines(c, crow=2, forehead=1, r=.0019):
    X.wrinkles(c, forehead=forehead, crow=crow, bags=True, laugh=True, r=r)
