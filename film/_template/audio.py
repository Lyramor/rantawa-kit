"""Campuran suara episode ini. Dipanggil sama ./kit build."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "shared"))
from soundkit import Mix  # noqa: E402

BEDS = {"alley": ("alley", 0.045)}  # suasana per adegan: (berkas di sound/, keras)

m = Mix(HERE, sys.argv[1], BEDS, ("alley", 0.03))
# Musik ditempel ke dialog atau adegan, jangan ke angka detik, biar ikut geser: m.start("l01", cadangan), m.end(...), m.scene(...).
m.music("music_day", 0, m.total - 0.2, 0.05, 0.05, 0.8)
m.write(sys.argv[2])
