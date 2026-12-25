# Kebutuhan

| Yang dibutuhin | Buat apa | Wajib? |
|---|---|---|
| Mac Apple Silicon, RAM 16 GB | semua ini dibuat dan dites di sini | disarankan |
| Node 20 ke atas | menjalankan render | ya |
| ffmpeg | menggabung gambar dan suara | ya |
| [lemo-opuscar](https://github.com/lemomo-ai/lemo-opuscar) | perekam frame lewat Chrome tanpa jendela, plus three.js dan Python-nya | ya |
| Akun ElevenLabs berbayar | dialog, musik, efek suara | ya, buat episode baru |
| Blender 5.3 | bikin tokoh atau tempat baru | cuma kalau nambah aset |
| Claude Code | menulis adegan dan ngecek gambarnya | disarankan |

Belum dites di Windows atau Linux. Skripnya pakai zsh, dan font judulnya (Avenir Next Condensed) bawaan macOS.

## Cara pasang

```sh
brew install node ffmpeg
git clone https://github.com/lemomo-ai/lemo-opuscar ~/lemo-opuscar
cd ~/lemo-opuscar
sh plugin/skills/lemo-opuscar/scripts/setup.sh deps
```

Terus di folder repo ini:

```sh
cp .env.example .env     # isi ELEVENLABS_API_KEY
./kit doctor             # semua harus "ok"
```

Kalau lemo-opuscar ditaruh di tempat lain, isi `LEMO` di `.env`.

## Soal izin pakai

- Kode lemo-opuscar berlisensi MIT, dan film yang dibuat pakai itu jadi milik pembuatnya. Panduan tulisannya nonkomersial, jadi jangan disalin ke sini. Detailnya di berkas `LICENSE` mereka.
- Hak komersial suara dan musik ikut paket ElevenLabs. Cek paketnya sebelum video dimonetisasi.
- Tokoh, tempat, dan nama merek di sini karangan sendiri. Jangan masukin merek asli.
