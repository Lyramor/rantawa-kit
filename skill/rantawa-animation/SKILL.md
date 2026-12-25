---
name: rantawa-animation
description: Bikin animasi 3D pendek vertikal gaya Rantawa dari naskah sampai video jadi, pakai rantawa-kit (three.js, aset Blender, suara ElevenLabs). Dipakai saat user minta episode baru, cerita bersambung, thumbnail episode, tokoh atau suara tokoh baru, revisi adegan, atau render ulang; juga saat bilang "bikin animasi kayak Rantawa", "lanjut ep berikutnya", "kakinya patah", "tangannya aneh", atau "ganti dialognya". Bukan untuk ngedit video rekaman.
---

# Animasi Rantawa

Repo-nya `rantawa-kit`: folder dua tingkat di atas berkas ini. Cari jalurnya dengan `cd "$(dirname "$(readlink -f <jalur SKILL.md ini>)")/../.."`, lalu jalankan semua perintah `./kit` dari situ.

## Baca dulu

- Selalu: `docs/02-alur-episode.md` dan `docs/05-aturan.md`.
- Nulis adegan: `docs/engine.md` dan `film/ep02-ngadem/scenes.js`. Tirukan cara nulisnya.
- Suara: `docs/03-elevenlabs.md`. Aset baru: `docs/04-aset.md` dan `plan/02-contract.md`.
- Cerita: `plan/01-world.md` dan `plan/04-episode-2-5.md`, biar tokoh dan kejadian lamanya nyambung.

## Urutan kerja

1. `./kit doctor`. Kalau ada yang BELUM, bilang ke user cara pasangnya.
2. Tulis naskah: adegan, jam, dialog. Tunjukin ke user dan tunggu oke sebelum ngerekam, karena rekaman makan kuota.
3. `./kit new ep<NN>-<slug>`, isi `lines.py`, lalu `./kit voice`. Cocokin transkrip yang dicetak dengan naskah. Baris yang salah direkam ulang dan dipilih lewat `TAKE`.
4. Tulis `scenes.js`. Semua waktu yang nempel ke dialog dihitung dari `len()`.
5. `./kit stills`, lalu BUKA `out/stills.jpg` dan lihat tiap gambarnya. Buat jalan, lambaian, dan benda di tangan pakai `./kit seq` minimal 8 frame per detik. Perbaiki sampai bersih.
6. `./kit overlap` harus bilang "tidak ada yang tembus".
7. Isi `sound.py` dan `audio.py`, lalu `./kit sound`.
8. `./kit build` di latar belakang (sekitar 5 menit). Lihat lembar kontaknya dan baca hasil cek di akhir.
9. Bikin thumbnail dari salinan `film/thumbnail/ep<NN>`.

## Aturan

- Suara tokoh dipilih user. Bikin tiga kandidat, biar user yang dengerin.
- Kunci ElevenLabs cuma lewat `.env`. Jangan dicetak, ditulis ke berkas lain, atau di-commit.
- `engine/`, `film/shared/`, `resource/glb/`, dan klip gerak dipakai semua episode. Boleh nambah, jangan ubah kelakuan yang lama.
- Model diubah lewat skrip di `resource/blender/`, dijalankan headless. Jangan nyentuh Blender yang lagi dibuka user.
- Jangan upload ke mana pun sebelum user bilang oke.
- Satu episode satu video di `output/rantawa_<N>/`. Revisi menimpa yang lama.
- Pengenal kode bahasa Inggris, dialog dan komentar bahasa Indonesia santai. Nggak pakai em dash dan nggak pakai gradasi di tulisan layar.
- Waktu nyerahin hasil, bilang jujur apa yang belum bisa dicek. Agent nggak bisa dengerin suara atau nonton gerakan utuh, jadi user yang nonton terakhir.

## Kalau ada yang aneh

| Gejala | Obatnya |
|---|---|
| Betis ngilang waktu jalan | ganti ke klip `walk`, atau bidik sepinggang |
| Tangan melambai kayak dua jari | `actor.closePalm('R', a, b)` |
| Gambar isinya warna polos | kamera masuk tembok, geser `eye` atau pakai `hide` |
| Tokoh muter dari posisi diam | mulai `walk` sebelum detik 0, kasih `x z ry` awal |
| Mata nembus ke kamera | arahkan `look` ke benda, atau geser kameranya |
| Halaman galat waktu dibuka | `voice/lines.json` belum ada, jalankan `./kit voice` atau `./kit prep` |
| Dialog lama masih kepakai | hapus mp3 dan json baris itu, lalu rekam lagi |
| Galat 429 | kebanyakan permintaan barengan, tunggu sebentar |
