"""Musik dan efek suara episode 4 dari ElevenLabs. Yang sudah ada dilewati.

  ./kit sound film/ep04-kerja-dari-kos

Jalankan sesudah episode 3, karena bunyi notifikasinya disalin dari sana.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
from soundkit import generate  # noqa: E402

COPIES = {
    "room_day": "ep01-libur/sound/room_day.mp3",
    "cat_meow": "ep01-libur/sound/meow.mp3",
    "call_leave": "ep01-libur/sound/call_end.mp3",
    "notif": "ep03-senin/sound/notif.mp3",
}
SFX = {
    "door_knock": ("Three quick casual knocks on a thin wooden bedroom door, close, dry", 1.3, 0.6),
    "door_open": ("Old wooden bedroom door handle turning and door swinging open with a small creak, close, dry", 1.6, 0.6),
    "call_join": ("Video meeting join sound, two soft rising electronic notes, close, dry", 0.9, 0.6),
    "laptop_close": ("Laptop lid closed quickly, one soft plastic clap, close, dry", 0.7, 0.6),
    "footsteps_up": ("Sandals walking up a concrete staircase getting closer, unhurried steps, indoor, dry, no speech", 3.5, 0.5),
}
MUSIC = {
    "music_lazy": ("Lazy content morning instrumental for a slice of life comedy animation, working from home. Soft ukulele strumming, light shaker, whistling-like recorder, relaxed 92 bpm, starts immediately, steady even volume, sparse. No vocals.", 30000),
    "music_sneaky": ("Light sneaky comedy instrumental for an animation, hiding something during an online meeting. Tiptoeing pizzicato strings, plucked double bass, soft muted ukulele, tiny woodblock, 100 bpm, mischievous but gentle, starts immediately, steady and sparse, finishes with a clear short playful button. No vocals.", 40000),
}

generate(HERE, COPIES, SFX, MUSIC)
