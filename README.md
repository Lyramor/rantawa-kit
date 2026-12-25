# Rantawa Kit

Paket buat bikin animasi 3D pendek (vertikal 1080x1920) kayak serial **Rantawa**, dari naskah sampai video jadi. Semuanya kode: tokoh dan tempat dibuat lewat skrip Blender, adegan digerakkan pakai three.js, suara dari ElevenLabs. Yang ngerjain bisa Claude lewat skill yang ada di repo ini, bisa juga lu sendiri.

Lihat hasilnya dulu: [docs/06-hasil.md](docs/06-hasil.md)

## Mulai

```sh
./kit doctor                 # cek yang belum terpasang (cara pasangnya di docs/01-kebutuhan.md)
./kit new ep06-tamu          # episode baru dari templat
# tulis dialog di film/ep06-tamu/lines.py
./kit voice film/ep06-tamu   # rekam dialog
# tulis adegan di film/ep06-tamu/scenes.js
./kit stills film/ep06-tamu  # lihat gambarnya di film/ep06-tamu/out/stills.jpg
./kit build film/ep06-tamu   # jadi output/rantawa_6/rantawa_6.mp4
```

Mau lihat tanpa ngerekam apa-apa? `./kit build film/_template` langsung jadi video 12 detik.

## Isi repo

| Folder | Isinya |
|---|---|
| `kit` | satu perintah buat semua langkah, ketik `./kit` buat daftarnya |
| `film/` | episode 1 sampai 5, thumbnail, gambar akun, dan `_template` |
| `film/shared/` | kode yang dipakai semua episode |
| `engine/` | mesin: tokoh, jalan, tatapan, ekspresi, kamera, cahaya, keramaian |
| `resource/glb/` | bahan jadi: 13 model tokoh, 17 figuran, 55 gerakan, kota, kampung, interior, benda |
| `resource/blender/` | skrip yang bikin semua bahan itu |
| `resource/voice/` | suara tokoh dan skrip ElevenLabs |
| `tools/` | isi perintah `kit` |
| `plan/` | dunia, aturan aset, naskah episode 1 sampai 5 |
| `docs/` | cara-caranya |
| `skill/` | skill Claude Code-nya |
| `output/` | video jadi, nggak ikut ke git karena besar |

## Dokumentasi

1. [Kebutuhan dan cara pasang](docs/01-kebutuhan.md)
2. [Alur bikin satu episode](docs/02-alur-episode.md)
3. [Suara pakai ElevenLabs](docs/03-elevenlabs.md)
4. [Bikin tokoh, tempat, dan gerakan](docs/04-aset.md)
5. [Aturan visual dan cerita](docs/05-aturan.md)
6. [Hasil](docs/06-hasil.md)
7. [Daftar fungsi mesin](docs/engine.md)

## Pasang skill-nya

```sh
ln -s "$PWD/skill/rantawa-animation" ~/.claude/skills/rantawa-animation
```

Habis itu di Claude Code tinggal bilang "bikin episode baru Rantawa" atau ketik `/rantawa-animation`.
