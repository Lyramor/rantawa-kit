"""Klien kecil ElevenLabs. Kuncinya dari ELEVENLABS_API_KEY (lihat .env.example), nggak pernah ditulis ke berkas."""
import json, os, urllib.request, uuid
from pathlib import Path

API, HERE = "https://api.elevenlabs.io", Path(__file__).resolve().parent
VOICES, SAMPLES = HERE / "voices.json", HERE / "samples"


def key():
    k = os.environ.get("ELEVENLABS_API_KEY")
    if not k: raise SystemExit("ELEVENLABS_API_KEY belum ada. Salin .env.example jadi .env, isi kuncinya, lalu jalankan lewat ./kit")
    return k


def call(path, body=None, raw=False):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"xi-api-key": key(), "Content-Type": "application/json"}, method="GET" if body is None else "POST")
    with urllib.request.urlopen(req, timeout=300) as r: data = r.read()
    return data if raw else json.loads(data)


def heard(path):
    """Transkrip balik, buat mastiin kata-katanya kebaca benar."""
    b = uuid.uuid4().hex
    body = b"".join(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("model_id", "scribe_v2"), ("language_code", "id")))
    body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\nContent-Type: audio/mpeg\r\n\r\n'.encode() + Path(path).read_bytes() + f"\r\n--{b}--\r\n".encode()
    r = urllib.request.Request(API + "/v1/speech-to-text", data=body, headers={"xi-api-key": key(), "Content-Type": f"multipart/form-data; boundary={b}"})
    return json.loads(urllib.request.urlopen(r, timeout=120).read())["text"]


def quota():
    s = call("/v1/user/subscription"); return f"{s['character_count']} / {s['character_limit']}"
