"""Rekam dialog satu episode, lengkap dengan waktu tiap huruf (buat bibir dan subtitle).

  ./kit voice film/ep06-contoh            -> semua baris yang belum ada
  ./kit voice film/ep06-contoh l05 l09    -> tiga take tambahan (_t2 sampai _t4) buat baris itu

Take yang dipakai ditulis di TAKE dalam lines.py. Kalau kalimatnya diganti, hapus dulu mp3 lamanya.
"""
import base64, json, re, runpy, sys, time, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "resource" / "voice"))
from eleven import VOICES, call, heard, quota  # noqa: E402

EP = Path(sys.argv[1]).resolve(); OUT = EP / "voice"; OUT.mkdir(exist_ok=True)
LINES, voices = runpy.run_path(str(EP / "lines.py"))["LINES"], json.loads(VOICES.read_text())


def record(job):
    (id_, role, text), take = job
    name = id_ if take == 1 else f"{id_}_t{take}"
    mp3, meta = OUT / f"{name}.mp3", OUT / f"{name}.json"
    if mp3.exists(): return
    body = {"text": text, "model_id": "eleven_v4", "language_code": "id", "seed": 100 + take, "voice_settings": {"stability": 0.4, "similarity_boost": 0.8}}
    for wait in (5, 15, 40, None):
        try: r = call(f"/v1/text-to-speech/{voices[role]['voice_id']}/with-timestamps?output_format=mp3_44100_128", body); break
        except urllib.error.HTTPError as e:  # 429 artinya kebanyakan barengan, tunggu sebentar
            if e.code != 429 or wait is None: print("GAGAL", name, e.code, e.read().decode()[:300], flush=True); return
            time.sleep(wait)
    mp3.write_bytes(base64.b64decode(r["audio_base64"]))
    meta.write_text(json.dumps({"role": role, "text": re.sub(r"\[.*?\]\s*", "", text), "align": r["alignment"]}, ensure_ascii=False))
    print(name, role, "|", heard(mp3), flush=True)


for id_, role, text in LINES:
    if role not in voices: raise SystemExit(f"{id_}: peran '{role}' belum punya suara, lihat ./kit cast")
    if not text.startswith("["): raise SystemExit(f"{id_}: kasih tag emosi di depan, misalnya [calm]")
again = sys.argv[2:]
jobs = [(l, k) for l in LINES if not again or l[0] in again for k in ((2, 3, 4) if again else (1,))]
with ThreadPoolExecutor(3) as pool: list(pool.map(record, jobs))
print("kuota karakter:", quota())
