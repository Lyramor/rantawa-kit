"""Musik dan efek suara episode ini. Berkas yang sudah ada dilewati.

  ./kit sound film/_template
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[0] / "shared"))
from soundkit import generate  # noqa: E402

# Yang sudah pernah dibikin tinggal disalin, gratis.
COPIES = {"alley": "ep01-libur/sound/alley.mp3", "notif": "ep03-senin/sound/notif.mp3", "music_day": "ep01-libur/sound/music_day.mp3"}
# Efek: (deskripsi Inggris, detik, seberapa nurut ke deskripsinya 0..1)
SFX = {
    # "door_knock": ("Three quick casual knocks on a thin wooden bedroom door, close, dry", 1.3, 0.6),
}
# Musik: (deskripsi Inggris, milidetik)
MUSIC = {
    # "music_roof": ("Laid back ukulele instrumental, slow 80 bpm, warm and lazy, sparse. No vocals.", 34000),
}

generate(HERE, COPIES, SFX, MUSIC)
