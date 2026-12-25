"""Rapikan dialog: potong hening di ujung, samakan kerasnya, lalu tulis
voice/lines.json berisi durasi, amplop, bentuk bibir, dan potongan subtitle.

  ./kit prep film/ep06-contoh
"""
import json, re, runpy, subprocess, sys
from pathlib import Path
import numpy as np

EP = Path(sys.argv[1]).resolve(); V, SRC = EP / "voice", runpy.run_path(str(EP / "lines.py"))
SR, RATE = 48000, 50
TAKE, GAIN = SRC.get("TAKE", {}), SRC.get("GAIN", {})
out = {}
for id_, _, _ in SRC["LINES"]:
    src = TAKE.get(id_, id_)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(V / f"{src}.mp3"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).copy(); m = json.loads((V / f"{src}.json").read_text())
    n = SR // RATE; rms = np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1))
    loud = np.nonzero(rms > max(0.006, rms.max() * 0.03))[0]
    a, b = max(0, loud[0] - 2) / RATE, min(len(rms), loud[-1] + 4) / RATE
    x = x[int(a * SR):int(b * SR)]; f = int(0.012 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    voiced = rms[rms > rms.max() * 0.15]; x *= 0.11 / np.sqrt((voiced ** 2).mean()) * GAIN.get(id_, 1)
    x = np.tanh(x * 1.1) / 1.1
    x.astype(np.float32).tofile(V / f"{id_}.f32")
    env = rms[int(a * RATE):int(b * RATE)]; env = np.clip(env / (np.percentile(env, 95) + 1e-9), 0, 1)
    # Huruf sesudah tag emosi. Tagnya sendiri ikut di alignment, jadi dilompati.
    al = m["align"]; ch = al["characters"]; t0 = al["character_start_times_seconds"]; t1 = al["character_end_times_seconds"]
    k = ch.index("]") + 1; letters = [(c, s - a, e - a) for c, s, e in zip(ch[k:], t0[k:], t1[k:])]
    vis = []
    for c, s, e in letters:
        c = c.lower(); sh = {"a": "A", "i": "I", "u": "U", "e": "E", "o": "O"}.get(c) or ("M" if c in "mbp" else "")
        if sh: vis.append([round(max(0, s), 3), sh, 1 if sh in "AM" else 0.85])
        elif c in " .,!?" and e - s > 0.12: vis.append([round(max(0, s), 3), "rest"])
    # Subtitle: satu kalimat satu kartu. Yang kepanjangan dibelah di koma atau di
    # tengah, supaya tidak ada kata yatim yang nongol sendirian.
    text = "".join(c for c, _, _ in letters); subs = []
    for sent in re.finditer(r"[^.!?]+[.!?]+", text):
        words = [(w[0], sent.start() + w.start()) for w in re.finditer(r"\S+", sent[0])]
        total, cut = len(" ".join(w for w, _ in words)), []
        if total > 27:
            half = min(range(1, len(words)), key=lambda q: abs(len(" ".join(w for w, _ in words[:q])) - total / 2) - (6 if words[q - 1][0][-1] == "," else 0))
            cut = [words[:half], words[half:]]
        for part in cut or [words]:
            subs.append({"at": round(float(max(0, letters[part[0][1]][1])), 3), "text": " ".join(w for w, _ in part)})
    out[id_] = {"role": m["role"], "text": text.strip(), "dur": round(len(x) / SR, 3), "env": {"rate": RATE, "values": [round(float(v), 2) for v in env]}, "visemes": vis, "subs": subs}
    print(id_, m["role"], out[id_]["dur"], [(s["at"], s["text"]) for s in subs])
(V / "lines.json").write_text(json.dumps(out, ensure_ascii=False))
print("total", sum(l["dur"] for l in out.values()))
