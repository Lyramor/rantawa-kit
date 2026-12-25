"""Musik dan efek suara episode 2 dari ElevenLabs. Yang sudah ada dilewati.

  ./kit sound film/ep02-ngadem
"""
import sys, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "resource" / "voice"))
from eleven import call  # noqa: E402

OUT = HERE / "sound"
SFX = {
    "mart": ("Inside a small convenience store, refrigerator hum and gentle air conditioner, quiet, no speech, no music", 14, 0.4),
    "door_chime": ("Convenience store automatic door chime, two soft electronic notes, close, dry", 1.5, 0.6),
    "fan_creak": ("Old electric desk fan spinning slowly with a small rhythmic creak, close, dry", 6, 0.5),
    "ahem": ("Woman clearing her throat once, short, annoyed, medium distance, dry", 1.2, 0.6),
    "roof": ("Rooftop in a big city late afternoon, soft distant traffic, light wind, few birds, calm, no speech, no music", 16, 0.4),
    "washing": ("Hand washing clothes in a big basin of water, rhythmic swishing and sloshing like gentle waves, slightly distant", 10, 0.5),
    "splash": ("Feet stepping into a bucket of water, one soft splash, close", 1.5, 0.5),
}
MUSIC = {
    "music_roof": ("Laid back instrumental for a slice of life comedy animation, late afternoon on a rooftop. Soft ukulele and slide guitar with a hint of beach mood, light shaker, slow 80 bpm, warm and lazy, happy resolved ending, sparse. No vocals.", 34000),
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
