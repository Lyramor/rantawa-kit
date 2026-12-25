"""Rancang suara tokoh dari deskripsi (Voice Design), lalu pasang yang dipilih.

  ./kit cast               -> daftar peran dan suaranya
  ./kit cast nadia         -> bikin 3 kandidat, simpan di resource/voice/samples/nadia_cand1..3.mp3
  ./kit pick nadia 2       -> jadikan kandidat 2 suara tetap Nadia, id-nya masuk voices.json

Dengerin dulu, baru pilih. Kandidat yang nggak dipasang cuma ada sebentar di
ElevenLabs, jadi jangan kelamaan antara cast dan pick.
"""
import base64, json, sys
from eleven import SAMPLES, VOICES, call

STATE = SAMPLES / "candidates.json"
# Deskripsi pakai bahasa Inggris, teksnya Indonesia. Teks contoh harus 100 sampai
# 1000 karakter, dan enaknya ditulis persis kayak cara tokohnya ngomong.
CAST = {
    "lead": dict(
        desc="Young Indonesian man, 22 years old, native Bahasa Indonesia speaker with a casual Jakarta accent. Friendly, a bit tired, self-deprecating humor, warm mid-low voice, natural conversational pace.",
        text="Jadi gini, gue udah setahun kerja di Jakarta. Gajinya sih lumayan, tapi tiap tanggal dua puluh dompet gue udah mulai sepi. Untung ada warung di bawah kos, bisa ngutang dulu. Ya udah, dijalanin aja."),
    "mother": dict(
        desc="Indonesian woman in her early fifties from a small town, native Bahasa Indonesia speaker. Warm, gentle, motherly, slightly worried, soft rounded voice, speaks a little slower.",
        text="Nak, kamu di sana sehat, kan? Jangan lupa makan, jangan tidur malem-malem terus. Ibu di sini baik-baik aja, Bapak juga. Kalau ada apa-apa, telepon Ibu, ya. Ibu selalu doain kamu."),
    "landlady": dict(
        desc="Indonesian woman in her mid fifties, owner of a small food stall in Jakarta, native speaker with a Betawi flavored accent. Loud, sassy, fast talking, slightly raspy, lower pitched, funny but kind.",
        text="Eh, yang di kamar tiga! Uang kos bulan ini kapan dibayar? Jangan bilang nanti mulu, nanti itu kapan? Udah, sini makan dulu, nasinya masih anget. Tapi telornya dicatet, ya!"),
    "ucup": dict(
        desc="Young Indonesian man, 23 years old, native Bahasa Indonesia speaker with a casual Jakarta accent. Energetic, goofy, cheeky, slightly nasal bright tenor voice, talks fast, always sounds like he is about to laugh. Clearly higher and livelier than a calm mid-low voice.",
        text="Lama banget milihnya, Bang. Gua sih nggak milih, gua ngadem. Oh, jadi alarm lu yang bunyi terus tiap pagi! Udah, tutup mata, anggep aja lagi di pantai. Itu? Itu Bu Endang lagi nyuci."),
    "boss": dict(
        desc="Indonesian man in his mid forties, office manager in Jakarta, native Bahasa Indonesia speaker. Calm, polite, deep smooth baritone, dry humor, speaks clearly and unhurried, sounds like he is on a phone call.",
        text="Jaya, makasih ya laporannya. Eh, itu kamu di mana? Lho, hari ini kan kerja dari rumah. Udah saya tulis di grup. Ya udah, besok kamu ke kantor aja, ya."),
    "guard": dict(
        desc="Indonesian man in his fifties, friendly building security guard in Jakarta, native Bahasa Indonesia speaker with a light Javanese accent. Warm, slow, slightly husky older voice, polite and relaxed.",
        text="Sore, Mas. Baru pulang? Sendirian aja dari pagi, ya. Besok masuk lagi, Mas? Hati-hati di jalan, jangan lupa kartunya dibawa. Saya di sini terus kok, sampai malam."),
}


def main(cmd, role=None, n=None):
    voices = json.loads(VOICES.read_text()) if VOICES.exists() else {}
    if not role:
        for r in sorted({*CAST, *voices}): print(f"{r:12} {'terpasang' if r in voices else 'belum ada suara'}")
        return
    ids = json.loads(STATE.read_text()) if STATE.exists() else {}
    if cmd == "cast":
        if role not in CAST: raise SystemExit(f"'{role}' belum ada di CAST. Tambah desc dan text-nya dulu di {__file__}")
        s = CAST[role]; SAMPLES.mkdir(exist_ok=True)
        got = call("/v1/text-to-voice/design", {"voice_description": s["desc"], "model_id": "eleven_ttv_v4", "text": s["text"], "seed": 7})["previews"]
        for i, p in enumerate(got, 1):
            f = SAMPLES / f"{role}_cand{i}.mp3"; f.write_bytes(base64.b64decode(p["audio_base_64"])); print(f)
        ids[role] = [p["generated_voice_id"] for p in got]; STATE.write_text(json.dumps(ids, indent=2))
    else:
        if role not in ids: raise SystemExit(f"Belum ada kandidat baru buat '{role}'. Jalankan ./kit cast {role} dulu")
        v = call("/v1/text-to-voice", {"voice_name": f"Rantawa - {role}", "voice_description": CAST[role]["desc"][:500], "generated_voice_id": ids[role][int(n) - 1]})
        voices[role] = {"voice_id": v["voice_id"], "candidates": ids[role], "picked": int(n)}; VOICES.write_text(json.dumps(voices, indent=2)); print(role, "pakai kandidat", n)


if __name__ == "__main__": main(*sys.argv[1:4])
