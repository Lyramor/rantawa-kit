"""Musik dan efek suara episode 5 dari ElevenLabs. Yang sudah ada dilewati.

  ./kit sound film/ep05-tahun-baru

Jalankan sesudah episode 4, karena bunyi pintu dan langkah kakinya disalin dari sana.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "shared"))
from soundkit import generate  # noqa: E402

COPIES = {
    "night": "ep01-libur/sound/night.mp3",
    "phone_ring": "ep01-libur/sound/phone_ring.mp3",
    "call_end": "ep01-libur/sound/call_end.mp3",
    "door_knock": "ep04-kerja-dari-kos/sound/door_knock.mp3",
    "door_open": "ep04-kerja-dari-kos/sound/door_open.mp3",
    "footsteps_up": "ep04-kerja-dari-kos/sound/footsteps_up.mp3",
}
SFX = {
    "roof_night": ("Rooftop at night in a big city, soft distant traffic hum, very light breeze, calm, no speech, no music, no fireworks", 18, 0.4),
    # Dipicu sekali per usapan, jadi isinya cukup satu usapan.
    "phone_scroll": ("One soft quick airy finger swipe across a smooth surface, a gentle short swish, no click, very close, dry", 0.6, 0.8),
    "firework_launch": ("Firework rocket shooting up into the night sky, long rising whistling whoosh that climbs in pitch for the whole duration, no explosion, outdoors", 1.6, 0.4),
    # Berkas yang dipakai sekarang ditumpuk dari dua hasil: dentum berat dan percikan panjang. Kalau dibuat ulang, hasilnya satu lapis saja.
    "firework_burst": ("Huge single firework shell exploding overhead at night, deep powerful boom immediately at the start followed by long loud sparkling crackle that slowly fades, outdoors, no crowd", 4, 0.4),
    "firework_far": ("Distant fireworks over a city, several soft muffled booms and faint crackle, far away, no crowd, no speech", 5, 0.5),
    "firework_small": ("One single small late firework, short soft whistle then a modest pop and gentle sparkle, medium distance, quiet night, no crowd", 3, 0.6),
    "snore": ("Cute cartoon-like gentle snoring of a sleeping young man, soft breathy inhale and small whistle on the exhale, slow and steady, close, clean", 6, 0.6),
}
MUSIC = {
    "music_roof_night": ("Mellow laid back instrumental for a slice of life animation, two friends on a rooftop at night in the city. Soft nylon guitar, warm slide guitar, brushed shaker, round bass, 78 bpm, cozy and a little wistful, starts immediately, sparse and steady so dialogue sits on top. No vocals.", 64000),
    "music_fireworks": ("Joyful full acoustic instrumental for the big fireworks moment in an animation. Strummed ukuleles and guitars, glockenspiel, warm strings, hand claps and light drums, 104 bpm, full and uplifting from the very first beat, sense of wonder. No vocals.", 24000),
    "music_home": ("Tender instrumental for an animation, a phone call with mother on new year's night, far from home. Solo nylon guitar with soft felt piano, later a quiet warm string pad, slow 70 bpm, gentle and hopeful, grows slightly near the end and resolves on a clear warm final major chord. No vocals.", 60000),
}

generate(HERE, COPIES, SFX, MUSIC)
