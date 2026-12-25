"""Campur dialog, musik, suasana, dan efek untuk episode 4.

  python audio.py mix.json out.wav     (mix.json = CUTS, SPEECH, SOUNDS dari halaman)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
from soundkit import Mix  # noqa: E402

BEDROOM = ("room_day", 0.018)  # semua adegan di kamar siang hari, jadi nama adegannya bebas


def main(src, dst):
    m = Mix(HERE, src, {}, BEDROOM)
    # Pagi santai sampai rapat dibuka, habis itu musik mengendap-endap selama Jaya nutupin sarungnya.
    meeting = m.cue(["call_join"], m.end("x06", 0), m.start("x07", m.total * 0.3)) or m.start("x07", m.total * 0.3) - 0.6
    m.music("music_lazy", 0, meeting, 0.05, 0.3, 0.3)

    # Dua kali berhenti mendadak: Bu Endang nongol di kamera, dan sarungnya ketahuan.
    landlady = m.start("x16", m.total * 0.6) - 0.1; sarong = m.start("x21", m.total * 0.85) - 0.1
    m.music("music_sneaky", meeting + 0.3, landlady, 0.05, 0.3, 0.05)
    m.music("music_sneaky", m.start("x19", landlady + 9) - 0.5, sarong, 0.045, 0.4, 0.05)

    m.music("music_sneaky", m.start("x23", m.total - 12) - 0.8, m.total - 0.2, 0.055, 0.4, 0.3, ending=True)
    m.write(dst)


main(*sys.argv[1:3])
