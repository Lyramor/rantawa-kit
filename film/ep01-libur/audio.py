"""Campur dialog, musik, suasana, dan efek untuk episode 1.

  python audio.py mix.json out.wav     (mix.json = CUTS, SPEECH, SOUNDS dari halaman)
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

HERE, SR = Path(__file__).resolve().parent, 48000
filt = lambda x, f, kind: sosfilt(butter(2, f, kind, fs=SR, output="sos"), x, axis=0)
BED = {"alley": ("alley", 0.05), "plan": ("room_day", 0.022), "nope": ("room_day", 0.022), "warung": ("warung", 0.022),
       "call": ("night", 0.022), "dinner": ("night", 0.022)}


def load(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(HERE / "sound" / f"{name}.mp3"), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)


def level(x, rms):
    return x * rms / (np.sqrt((x ** 2).mean()) + 1e-9)


def add(out, x, at, gain=1.0):
    s = max(0, int(at * SR)); n = min(len(x), len(out) - s)
    if n > 0: out[s:s + n] += x[:n] * gain


def fades(x, a, b):
    x = x.copy(); a, b = int(a * SR), int(b * SR)
    if a: x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None]
    if b: x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None]
    return x


def room(x, wet, size=0.35):
    """Gema pendek dari derau yang meluruh. Cukup buat memberi tempat, bukan efek."""
    n = int(size * SR); r = np.random.default_rng(5); ir = r.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR / (size / 5))[:, None]
    ir = filt(ir, 3200, "low"); ir /= np.sqrt((ir ** 2).sum(0)); m = len(x) + n; f = np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0)
    return np.concatenate([x, np.zeros((n, 2))]) + wet * np.fft.irfft(f, m, axis=0)


def main(src, dst):
    d = json.load(open(src)); cuts = d["cuts"]; total = cuts[-1]["at"] + cuts[-1]["dur"]; N = int(total * SR)
    voice, music, bed = (np.zeros((N, 2)) for _ in range(3))
    span = {}
    for c in cuts:
        a, _ = span.get(c["scene"], (c["at"], 0)); span[c["scene"]] = (a, c["at"] + c["dur"])
    for sc, (a, b) in span.items():
        name, g = BED[sc]; x = load(name); a0 = max(0, a - 0.15); n = int((b + 0.15 - a0) * SR)
        x = np.tile(x, (n // len(x) + 1, 1))[:n]; add(bed, fades(level(x, g), 0.3, 0.3), a0)
    for x in d["sounds"]:
        w = load(x["name"]); add(bed, w / np.abs(w).max() * 0.32, x["at"], x["gain"])
    for l in d["speech"]:
        x = np.repeat(np.fromfile(HERE / "voice" / f"{l['id']}.f32", np.float32).astype(float)[:, None], 2, 1)
        if l.get("fx") == "call": x = 1.1 * filt(filt(x, 260, "high"), 4200, "low")
        elif l.get("fx") == "down": x = 0.85 * room(filt(x, 1900, "low"), 0.5, 0.6)  # teriakan dari lantai bawah
        else: x = room(x, 0.07)
        add(voice, x, l["at"])
    # Musik siang berhenti pas Bu Endang bengong; diamnya bagian dari lucunya.
    day_end = cuts[[c["scene"] for c in cuts].index("call") - 2]["at"] - 0.1
    x = load("music_day")[:int(day_end * SR)]; add(music, fades(level(x, 0.06), 0.05, 0.25), 0)
    ns = next(l["at"] for l in d["speech"] if l["id"] == "v12"); x = load("music_night")[:int((total - ns) * SR)]; add(music, fades(level(x, 0.05), 1.5, 1.6), ns)
    # Musik minggir sedikit setiap ada yang ngomong.
    talk = (np.abs(voice).max(1) > 0.01).astype(float); k = int(0.25 * SR); c = np.cumsum(np.concatenate([np.zeros(k), talk, np.zeros(k)]))
    duck = np.clip((c[2 * k:] - c[:-2 * k])[:N] / k, 0, 1); music *= (1 - 0.55 * duck)[:, None]
    out = voice + music + bed; e = int(1.0 * SR); out[-e:] *= np.linspace(1, 0, e)[:, None]
    out = np.tanh(out * 1.1); out *= 0.9 / np.abs(out).max(); wavfile.write(dst, SR, (out * 32767).astype(np.int16))
    ok = lambda y: round(20 * np.log10(np.sqrt((y[duck > 0.9] ** 2).mean()) + 1e-9), 1)
    print(f"{dst}: {total:.2f} s | saat bicara: dialog {ok(voice)} dB, musik {ok(music)} dB, suasana {ok(bed)} dB")


main(*sys.argv[1:3])
