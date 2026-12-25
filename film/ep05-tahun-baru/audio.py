"""Campur dialog, musik, suasana, dan efek untuk episode 5.

  python audio.py mix.json out.wav     (mix.json = CUTS, SPEECH, SOUNDS dari halaman)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
from soundkit import Mix  # noqa: E402

ROOF = ("roof_night", 0.022)
BED = {"scroll": ("night", 0.015), "missed": ("roof_night", 0.016)}
TRIM = {"firework_burst": 1.1, "firework_launch": 0.8, "firework_far": 0.8, "snore": 0.8, "phone_scroll": 0.6}


def main(src, dst):
    m = Mix(HERE, src, BED, ROOF, TRIM)
    missed = m.scene("missed", m.start("w17", m.total * 0.6) - 1)

    # Malam santai, minggir dulu waktu Ucup ngaku temennya baru satu, lalu balik pas mereka nunggu jam 12.
    who = m.start("w13", m.total * 0.35); wait = m.start("w15", who + 6)
    boom = m.cue(["firework_launch", "firework_burst"], m.start("w16", wait), missed) or min(m.end("w16", wait + 7) + 1, missed - 3)
    m.music("music_roof_night", 0, who, 0.05, 0.5, 0.5)
    back = min(wait - 0.8, m.end("w14", who + 3) + 3)  # salting-nya cukup tiga detik tanpa musik
    m.music("music_roof_night", back, boom, 0.045, 0.8, 0.4)

    # Musik penuh di bawah kembang api, habis sebelum Bu Endang naik. Adegan missed sengaja dibiarkan hampir sunyi.
    m.music("music_fireworks", boom, missed, 0.095, 0.25, 1.8)

    # Tema Ibu dari kalimat pertamanya sampai judul, akor penutupnya jatuh di ujung episode.
    m.music("music_home", m.start("w21", m.scene("mom_call", missed + 12)) - 0.3, m.total - 0.2, 0.055, 0.6, 0.3, ending=True)
    m.write(dst)


main(*sys.argv[1:3])
