"""Musik dan efek suara episode 1 dari ElevenLabs. Yang sudah ada dilewati.

  ./kit sound film/ep01-libur
"""
import sys, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "resource" / "voice"))
from eleven import call  # noqa: E402

OUT = HERE / "sound"
SFX = {
    "alley": ("Quiet residential alley in the morning, soft footsteps on paving, sparrows, distant city hum, no speech, no music", 14, 0.4),
    "meow": ("One short curious cat meow, close, dry, no background", 1.2, 0.6),
    "room_day": ("Small quiet bedroom, gentle electric fan hum, faint birds outside, no speech", 12, 0.4),
    "warung": ("Small food stall ambience, soft frying sizzle in the back, occasional plate clink, no speech, no music", 14, 0.4),
    "phone_ring": ("Smartphone vibrating and soft marimba ringtone, two rings, close, dry", 2.2, 0.5),
    "call_end": ("Short soft phone call end tone, two gentle beeps", 0.8, 0.6),
    "night": ("Tropical night in a quiet neighborhood, soft crickets, very calm, no speech, no music", 20, 0.4),
    "spoon": ("Metal spoon scraping and tapping on a ceramic plate while eating, close, gentle", 4, 0.5),
}
MUSIC = {
    "music_day": ("Light playful instrumental for a slice of life comedy animation. Fingerpicked ukulele, soft pizzicato, small shaker, relaxed 96 bpm, warm and slightly lazy, sparse so dialogue sits on top. No vocals.", 40000),
    "music_night": ("Tender quiet instrumental for a slice of life animation about being far from home. Solo nylon guitar with soft felt piano, slow 70 bpm, gentle and hopeful, warm major ending, very sparse. No vocals.", 48000),
}


def make(job):
    name, path, body = job
    dst = OUT / f"{name}.mp3"
    if dst.exists():
        return
    try:
        dst.write_bytes(call(path, body, raw=True)); print("jadi", name, flush=True)
    except urllib.error.HTTPError as e:
        print("GAGAL", name, e.code, e.read().decode()[:300], flush=True)


jobs = [(k, "/v1/sound-generation?output_format=mp3_44100_128", {"text": t, "duration_seconds": d, "prompt_influence": p}) for k, (t, d, p) in SFX.items()]
jobs += [(k, "/v1/music?output_format=mp3_44100_128", {"prompt": t, "music_length_ms": ms, "force_instrumental": True}) for k, (t, ms) in MUSIC.items()]
with ThreadPoolExecutor(3) as pool:
    list(pool.map(make, jobs))
sub = call("/v1/user/subscription")
print("kuota:", sub["character_count"], "/", sub["character_limit"])
