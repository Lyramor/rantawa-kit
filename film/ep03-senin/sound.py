"""Musik dan efek suara episode 3 dari ElevenLabs. Yang sudah ada dilewati.

  ./kit sound film/ep03-senin
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
from soundkit import generate  # noqa: E402

COPIES = {
    "room_day": "ep01-libur/sound/room_day.mp3",
    "alley": "ep01-libur/sound/alley.mp3",
    "phone_ring": "ep01-libur/sound/phone_ring.mp3",
    "call_end": "ep01-libur/sound/call_end.mp3",
}
SFX = {
    "office_air": ("Empty office room tone, very quiet steady air conditioning, no people, no speech, no music", 16, 0.4),
    # Di gambar alarmnya dimatikan 3,15 detik sesudah bunyi. Berkas sekarang dipotong pas di situ, di tengah bip ketiga; kalau dibuat ulang, potong lagi.
    "alarm": ("Smartphone alarm ringtone, repeating pattern of four quick bright electronic beeps then a short pause, close, dry", 3, 0.6),
    "notif": ("Bright cheerful smartphone message notification, two quick high marimba notes, close, dry", 0.8, 0.7),
    "lights_on": ("Light switch relay click followed by fluorescent tubes flickering on with two quick tink sounds, then soft hum, close, dry", 1.4, 0.7),
    "lights_off": ("Office lights shutting off by themselves, one heavy relay clunk, then nothing, dry", 0.9, 0.6),
    "door_glass": ("Office glass door pushed open and swinging shut softly, light metal handle, close, dry", 2, 0.5),
    "typing": ("Typing on an office laptop keyboard, steady confident typing, close, dry, no speech", 5, 0.5),
}
MUSIC = {
    "music_busy": ("Bouncy busy morning instrumental for a slice of life comedy animation, late for work. Brisk fingerpicked ukulele, pizzicato bass, shaker and light hand percussion, 124 bpm, cheerful and slightly hurried, starts immediately, sparse so dialogue sits on top. No vocals.", 36000),
    "music_alone": ("Sparse, lonely but funny instrumental for a comedy animation, one man alone in an empty office. Plucked double bass and pizzicato notes from the very first second, a shy bassoon and muted ukulele answer each other, deadpan slow walk, 88 bpm, steady even volume from start to finish, no intro, no pauses. No vocals.", 56000),
    "music_wry": ("Short wry closing instrumental for a comedy animation. Relaxed ukulele and pizzicato double bass, a small shrugging clarinet phrase, 92 bpm, warm, starts immediately and finishes with a clear playful final two-note button. No vocals.", 16000),
}

generate(HERE, COPIES, SFX, MUSIC)
