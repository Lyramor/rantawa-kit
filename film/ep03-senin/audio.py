"""Campur dialog, musik, suasana, dan efek untuk episode 3.

  python audio.py mix.json out.wav     (mix.json = CUTS, SPEECH, SOUNDS dari halaman)
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
from soundkit import Mix  # noqa: E402

OFFICE = ("office_air", 0.012)
BED = {"wake": ("room_day", 0.018), "alley": ("alley", 0.045), "pantry": ("office_air", 0.02), "dark": ("office_air", 0.009)}


def main(src, dst):
    m = Mix(HERE, src, BED, OFFICE)
    # Pagi yang sibuk mulai begitu Jaya buka mulut, dan mati mendadak pas sapaannya nggak ada yang jawab.
    hello = m.end("v10", m.total * 0.4)
    m.music("music_busy", m.start("v01", 0) - 0.2, hello, 0.055, 0.4, 0.1)

    # Tema kantor kosong. Musiknya ikut mati bareng lampu, lalu berhenti total waktu Jaya dikasih tahu soal grup.
    # Ruangannya masih gelap di awal adegan empty, jadi temanya nggak boleh masuk sebelum lampunya nyala.
    told = m.start("v20", m.total * 0.8) - 0.1; empty = m.scene("empty", hello)
    alone = max(m.start("v11", hello + 1.5) - 0.3, (m.cue(["lights_on"], empty, told) or empty) + 0.4)
    off = m.cue(["lights_off"], alone, told); on = m.cue(["lights_on"], off or told, told)
    if off and on:
        m.music("music_alone", alone, off, 0.045, 0.3, 0.05); m.music("music_alone", on + 0.3, told, 0.045, 0.3, 0.06)
    else: m.music("music_alone", alone, told, 0.045, 0.3, 0.06)

    m.music("music_wry", m.scene("leave", m.start("v22", m.total - 10) - 0.5), m.total - 0.2, 0.055, 0.2, 0.3, ending=True)
    m.write(dst)


main(*sys.argv[1:3])
