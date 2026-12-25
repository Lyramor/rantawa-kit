# Suara pakai ElevenLabs

Semua suara di sini dari ElevenLabs: tokoh, musik, dan efek. Kode penghubungnya cuma satu berkas, `resource/voice/eleven.py`.

## Kunci API

1. Bikin kunci di elevenlabs.io, menu API Keys. Kasih izin Text to Speech, Voices, Sound Effects, Music, Speech to Text, dan User (buat baca kuota).
2. Taruh di `.env`: `ELEVENLABS_API_KEY=...`

`.env` nggak ikut ke git. Jangan pernah nempel kuncinya di chat, naskah, atau kode. Kalau telanjur, hapus kuncinya di situs ElevenLabs dan bikin baru.

## Yang dipakai

| Buat | Alamat API | Model |
|---|---|---|
| Merancang suara tokoh | `/v1/text-to-voice/design` | `eleven_ttv_v4` |
| Memasang suara pilihan | `/v1/text-to-voice` | |
| Dialog plus waktu tiap huruf | `/v1/text-to-speech/<voice_id>/with-timestamps` | `eleven_v4` |
| Efek suara | `/v1/sound-generation` | |
| Musik | `/v1/music` | |
| Cek ulang kata-katanya | `/v1/speech-to-text` | `scribe_v2` |

## Bikin suara tokoh baru

Suaranya dirancang dari deskripsi, bukan ambil dari pustaka umum, jadi nggak kepakai channel lain.

1. Tambah tokohnya di `CAST` dalam `resource/voice/cast.py`:
   - `desc`: bahasa Inggris. Sebut umur, asal logat, warna suara, tempo, watak. Tulis "native Bahasa Indonesia speaker", kalau nggak logatnya jadi bule.
   - `text`: contoh omongan bahasa Indonesia, 100 sampai 1000 karakter, dengan gaya tokohnya.
2. `./kit cast nadia` bikin tiga kandidat di `resource/voice/samples/`.
3. Dengerin tiga-tiganya, lalu `./kit pick nadia 2`. Id suaranya masuk `resource/voice/voices.json`.

Id suara di `voices.json` nempel ke akun yang membuatnya. Kalau pakai akun lain, ulangi langkah di atas pakai deskripsi yang sama. Hasilnya mirip, tapi nggak persis sama.

| Peran | Tokoh |
|---|---|
| `lead` | Jaya |
| `mother` | Ibu |
| `landlady` | Bu Endang |
| `ucup` | Ucup |
| `boss` | Pak Bos |
| `supervisor` | atasan Jaya |
| `guard` | satpam |

Nadia, Mbak Wulan, Pak Somad, Bapak, dan Tiara sudah ada modelnya tapi belum punya suara.

## Rekam dialog

```sh
./kit voice film/ep06-tamu            # semua baris yang belum ada
./kit voice film/ep06-tamu l05 l09    # tiga take tambahan buat dua baris itu
```

- Emosi diatur lewat tag di depan kalimat: `[whispering, scared]`, `[shouting from downstairs]`, `[flat, defeated]`. Tanda baca juga ngaruh: `...` bikin ragu, `!` bikin kenceng.
- Setelan yang dipakai: `stability` 0.4, `similarity_boost` 0.8, `language_code` `id`.
- Sesudah direkam, tiap baris ditranskrip balik dan dicetak. Cocokin sama naskahnya. Ini nangkep kata yang salah baca, tapi nggak bisa nilai lucu atau enggaknya, jadi tetap didengerin.
- Pilih take lewat `TAKE = {"l05": "l05_t3"}` di `lines.py`, lalu `./kit prep film/ep06-tamu`.
- Kalau kalimatnya diganti, hapus dulu `voice/l05.mp3` dan `voice/l05.json`. Berkas yang sudah ada selalu dilewati.
- Tulis angka pakai huruf ("empat puluh ribu") biar bacanya bener.

## Musik dan efek

Deskripsinya bahasa Inggris dan spesifik: benda, jarak, panjang, dan yang nggak boleh ada.

- Efek: `"Three quick casual knocks on a thin wooden bedroom door, close, dry"`
- Musik: sebut alat musik, tempo, suasana, `starts immediately`, `sparse`, dan `No vocals`.

Sebelum bikin baru, cek folder `sound/` episode lama. Menyalin lewat `COPIES` di `sound.py` nggak makan kuota.

## Kuota

Dialog, musik, dan efek motong kuota yang sama. Lima episode pertama plus semua percobaan suaranya habis sekitar 15 ribu dari 131 ribu karakter sebulan (paket Creator, Desember 2026). Angka kuota di API telat beberapa menit.

Kalau muncul galat 429 artinya terlalu banyak yang jalan barengan. Skripnya nunggu sendiri lalu nyoba lagi.
