"""Alat suara bersama episode 3 ke atas: bikin berkas lewat ElevenLabs dan mencampur semuanya.

Tiap episode cukup punya sound.py (daftar berkas) dan audio.py (musik mulai dan berhenti di mana).
Aturan levelnya sama dengan audio.py episode 2, supaya semua episode terdengar satu keluarga.
"""
import json, shutil, subprocess, sys, time, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

FILM, SR = Path(__file__).resolve().parents[1], 48000
filt = lambda x, f, kind: sosfilt(butter(2, f, kind, fs=SR, output="sos"), x, axis=0)
warn = lambda *a: print("PERINGATAN:", *a, flush=True)


def tidy(path):
    """Buang hening di ujung berkas dan turunkan yang puncaknya mentok. Kalau sudah rapi, berkasnya nggak disentuh."""
    x = decode(path)
    if x is None: return warn(f"{path.name} kosong")
    peak = np.abs(x).max(); loud = np.flatnonzero(np.abs(x).max(1) > 0.004 * peak)
    a, b = max(0, loud[0] - SR // 100), min(len(x), loud[-1] + SR // 5)
    if peak <= 0.95 and a < SR // 10 and len(x) - b < SR // 5: return
    y = fades(x[a:b], 0.002, 0.05) * min(1, 0.85 / peak)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-ar", "44100", "-b:a", "192k", str(path)], input=y.astype(np.float32).tobytes(), check=True)


def generate(here, copies, effects, music):
    """Salin yang sudah ada di episode lama, sisanya minta ke ElevenLabs. Berkas yang sudah ada dilewati."""
    sys.path.insert(0, str(FILM.parent / "resource" / "voice"))
    from eleven import call  # baru di sini, karena modul ini butuh kunci dan audio.py nggak perlu itu

    out = here / "sound"; out.mkdir(exist_ok=True)
    quota = lambda: call("/v1/user/subscription")["character_count"]

    def make(job):
        name, path, body = job
        for wait in (5, 15, 40, 90, None):
            try:
                data = call(path, body, raw=True)
                (out / f"{name}.mp3").write_bytes(data); tidy(out / f"{name}.mp3"); print("jadi", name, flush=True); return
            except urllib.error.HTTPError as e:
                if e.code != 429 or wait is None:
                    print("GAGAL", name, e.code, e.read().decode()[:300], flush=True); return
                time.sleep(wait)
            except OSError as e:
                print("GAGAL", name, e, flush=True); return

    before = quota()
    for name, src in copies.items():
        if not (out / f"{name}.mp3").exists(): shutil.copy2(FILM / src, out / f"{name}.mp3")
    jobs = [(k, "/v1/sound-generation?output_format=mp3_44100_128", {"text": t, "duration_seconds": d, "prompt_influence": p}) for k, (t, d, p) in effects.items()]
    jobs += [(k, "/v1/music?output_format=mp3_44100_128", {"prompt": t, "music_length_ms": ms, "force_instrumental": True}) for k, (t, ms) in music.items()]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(make, [j for j in jobs if not (out / f"{j[0]}.mp3").exists()]))
    print("kuota:", before, "->", quota(), "(angkanya baru naik beberapa menit kemudian)")


def decode(path):
    """Isi berkas suara sebagai stereo, atau None kalau nggak ada, rusak, atau kosong."""
    run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(run.stdout, np.float32).reshape(-1, 2).astype(float)
    return x if len(x) and np.abs(x).max() else None


def join(a, b, k):
    """Sambung a ke b dengan silang sepanjang k sampel."""
    w = np.sin(np.linspace(0, np.pi / 2, k))[:, None]
    return np.concatenate([a[:-k], a[-k:] * w[::-1] + b[:k] * w, b[k:]])


def loop(x, n, fade=2.0):
    """Sambung ke dirinya sendiri sampai cukup panjang, sambungannya disilang biar nggak kaget."""
    out = x
    while len(out) < n: out = join(out, x, int(fade * SR))
    return out


def body(x):
    """Lagu tanpa ekor penutupnya yang meredup, supaya nggak ada lubang waktu disambung ke awal lagi."""
    s = np.sqrt((x[:len(x) // SR * SR].reshape(-1, SR * 2) ** 2).mean(1)); return x[:(np.flatnonzero(s > 0.35 * np.median(s))[-1] + 1) * SR]


def fit(x, n, fade=1.5):
    """Pas-kan lagu ke n sampel tapi awal dan penutup aslinya tetap ada, yang dibuang bagian tengah.
    Titik potongnya dicari di tempat yang bunyinya paling mirip, supaya ketukan dan akornya nyambung."""
    k = int(fade * SR)
    while len(x) < n: x = join(body(x), x, k)
    skip = len(x) - n
    if skip < SR // 4: return x[skip:]
    if n < 4 * k: return x[-n:]  # terlalu pendek buat disambung, ambil penutupnya saja
    hop, size = 960, 4096; mono = x.mean(1); idx = np.arange(0, len(mono) - size, hop)
    spec = np.log1p(30 * np.abs(np.fft.rfft(mono[idx[:, None] + np.arange(size)] * np.hanning(size), axis=1))[:, 3:180])
    flux = np.maximum(np.diff(spec, axis=0, prepend=spec[:1]), 0); feat = np.concatenate([spec - spec.mean(1, keepdims=True), 3 * flux], 1)
    w, jump, best = k // hop, skip / hop, (-1e9, n // 2)
    for i in range(int(0.2 * n / hop), int(0.8 * n / hop) - w):
        j = round(i + jump)
        if j + w > len(feat): break
        a, b = feat[i:i + w].ravel(), feat[j:j + w].ravel(); score = a @ b / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)
        if score > best[0]: best = (score, i * hop)
    p = best[1]
    return join(x[:p + k], x[p + skip:], k)


def level(x, rms):
    return x * rms / (np.sqrt((x ** 2).mean()) + 1e-9)


def add(out, x, at, gain=1.0):
    s = max(0, int(at * SR)); n = min(len(x), len(out) - s)
    if n > 0: out[s:s + n] += x[:n] * gain


def fades(x, a, b):
    x = x.copy(); a, b = (min(int(v * SR), len(x)) for v in (a, b))
    if a: x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None]
    if b: x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None]
    return x


def room(x, wet, size=0.35):
    """Gema pendek dari derau yang meluruh. Cukup buat memberi tempat, bukan efek."""
    n = int(size * SR); r = np.random.default_rng(5); ir = r.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR / (size / 5))[:, None]
    ir = filt(ir, 3200, "low"); ir /= np.sqrt((ir ** 2).sum(0)); m = len(x) + n; f = np.fft.rfft(x, m, axis=0) * np.fft.rfft(ir, m, axis=0)
    return np.concatenate([x, np.zeros((n, 2))]) + wet * np.fft.irfft(f, m, axis=0)


class Mix:
    """Satu campuran. audio.py tiap episode memakai start(), end(), scene(), dan cue() sebagai patokan musik,
    jadi waktunya ikut geser sendiri kalau adegannya berubah."""

    def __init__(self, here, src, beds, other_bed, trims=None):
        self.here, self.trims, self.cache = here, trims or {}, {}
        d = json.load(open(src)); self.cuts = d["cuts"]; self.speech = d["speech"]; self.sounds = d["sounds"]
        self.total = self.cuts[-1]["at"] + self.cuts[-1]["dur"]; self.N = int(self.total * SR)
        self.voice, self.score, self.bed = (np.zeros((self.N, 2)) for _ in range(3))
        self.talk = {}; self.cues = []
        self._speech(); self._beds(beds, other_bed); self._effects()

    def load(self, name):
        """Isi berkas suara, atau None kalau berkasnya belum ada atau rusak."""
        if name not in self.cache:
            x = decode(self.here / "sound" / f"{name}.mp3")
            if x is None: warn(f"suara '{name}' nggak ada atau kosong, dilewati")
            self.cache[name] = x
        return self.cache[name]

    def _speech(self):
        for l in self.speech:
            path = self.here / "voice" / f"{l['id']}.f32"
            if not path.exists(): warn(f"dialog '{l['id']}' nggak ada, dilewati"); continue
            x = np.repeat(np.fromfile(path, np.float32).astype(float)[:, None], 2, 1)
            self.talk[l["id"]] = (l["at"], l["at"] + len(x) / SR)
            if l.get("fx") == "call": x = 1.1 * filt(filt(x, 260, "high"), 4200, "low")
            elif l.get("fx") == "down": x = 0.85 * room(filt(x, 1900, "low"), 0.5, 0.6)  # teriakan dari lantai bawah
            else: x = room(x, 0.07)
            add(self.voice, x, l["at"])

    def _beds(self, beds, other_bed):
        # Adegan yang balik lagi di belakang dihitung terpisah, jadi suasananya nggak nyelonong ke adegan di antaranya.
        runs = []
        for c in self.cuts:
            if runs and runs[-1][0] == c["scene"]: runs[-1][2] = c["at"] + c["dur"]
            else: runs.append([c["scene"], c["at"], c["at"] + c["dur"]])
        self.runs = runs
        for scene, a, b in runs:
            name, gain = beds.get(scene, other_bed); x = self.load(name)
            if x is None: continue
            a0 = max(0, a - 0.15); n = int((b + 0.15 - a0) * SR)
            add(self.bed, fades(level(loop(x, n, 1.0)[:n], gain), 0.3, 0.3), a0)

    def _effects(self):
        for s in self.sounds:
            x = self.load(s["name"])
            if x is None: continue
            # Hening di depan berkas dibuang, supaya ketukan pintunya pas dengan gambarnya.
            peak = np.abs(x).max(); first = np.argmax(np.abs(x).max(1) > 0.03 * peak)
            x = fades(x[max(0, first - SR // 100):], 0.003, 0.03)
            add(self.bed, x / peak * 0.32, s["at"], s.get("gain", 1) * self.trims.get(s["name"], 1))

    def _anchor(self, what, value, fallback):
        if value is None: warn(f"patokan musik '{what}' nggak ketemu, pakai {fallback:.2f} s"); return fallback
        return value

    def start(self, line, fallback): return self._anchor(line, self.talk.get(line, (None,))[0], fallback)
    def end(self, line, fallback): return self._anchor(line, self.talk.get(line, (None, None))[1], fallback)
    def scene(self, name, fallback): return self._anchor(name, next((a for s, a, _ in self.runs if s == name), None), fallback)

    def cue(self, names, a, b):
        """Detik efek pertama dari names di antara a dan b, atau None."""
        return min((s["at"] for s in self.sounds if s["name"] in names and a <= s["at"] <= b), default=None)

    def music(self, name, a, b, rms, fade_in=0.05, fade_out=0.12, ending=False):
        """Musik dari a sampai b. ending=True berarti penutup lagunya jatuh persis di b."""
        a, b = max(0, a), min(self.total, b); x = self.load(name); n = int((b - a) * SR)
        if x is None: return
        if n < SR // 2: warn(f"ruang buat '{name}' cuma {b - a:.2f} s, dilewati"); return
        amp = np.abs(x).max(1) / np.abs(x).max()
        # Buat penutup, ekor yang sudah nyaris hilang ikut dibuang, supaya akor terakhirnya terdengar di judul dan bukan jauh sebelumnya.
        x = x[np.argmax(amp > 0.01):np.flatnonzero(amp > (0.05 if ending else 0.01))[-1] + 1]
        x = fit(x, n) if ending else (x if len(x) >= n else loop(body(x), n))[:n]
        add(self.score, fades(level(x, rms), fade_in, fade_out), a); self.cues.append((name, a, b))

    def write(self, dst):
        # Musik minggir sedikit setiap ada yang ngomong.
        talk = (np.abs(self.voice).max(1) > 0.01).astype(float); k = int(0.25 * SR); c = np.cumsum(np.concatenate([np.zeros(k), talk, np.zeros(k)]))
        duck = np.clip((c[2 * k:] - c[:-2 * k])[:self.N] / k, 0, 1); self.score *= (1 - 0.55 * duck)[:, None]
        out = self.voice + self.score + self.bed; e = min(SR, self.N); out[-e:] *= np.linspace(1, 0, e)[:, None]
        out = np.tanh(out * 1.1); out *= 0.9 / (np.abs(out).max() + 1e-9); wavfile.write(dst, SR, (out * 32767).astype(np.int16))
        on = duck > 0.9; ok = lambda y: round(20 * np.log10(np.sqrt((y[on] ** 2).mean()) + 1e-9), 1) if on.any() else "-"
        print(f"{dst}: {self.total:.2f} s | saat bicara: dialog {ok(self.voice)} dB, musik {ok(self.score)} dB, suasana {ok(self.bed)} dB")
        for name, a, b in self.cues: print(f"  musik {name}: {a:.2f} sampai {b:.2f} s")
