# Bikin tokoh, tempat, dan gerakan

Semua model dibuat lewat skrip Python di Blender, tanpa buka jendelanya. Kalau mau ngubah model, ubah skripnya lalu ekspor ulang. Jangan ngedit `.glb`.

```sh
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
$BLENDER -b --factory-startup -P resource/blender/characters/build_jaya.py
```

Aturan lengkapnya (ukuran, tulang, nama material, batas segitiga) ada di [plan/02-contract.md](../plan/02-contract.md). Yang paling sering kepakai:

- Badan setinggi 1,60 m, sekitar tiga kepala, bentuk membulat, tanpa garis tepi.
- Semua tokoh pakai satu kerangka (`resource/blender/lib/skeleton.py`), jadi satu gerakan jalan di semua orang. Tinggi diatur pakai skala, tulangnya jangan digeser.
- Nama material nentuin rasanya di layar: `skin`, `hair`, `cloth_*`, `glass_*`, `glow_*`.
- Titik duduk dan berdiri ditandai `mark_<nama>` di dalam model tempatnya.

## Tokoh baru

1. Salin `build_*.py` yang badannya paling mirip.
2. Ganti rambut, baju, warna, dan benda bawaannya. Alat bentuknya di `lib/body.py` dan `lib/clay.py`.
3. Ekspor. Hasilnya ke `resource/glb/characters/<id>.glb`, gambar cek ke `preview/`.
4. Lihat dari depan, samping, dan belakang. Coba juga bergerak lewat `film/viewer`.
5. Kalau bakal ngomong, bikin suaranya (lihat [03-elevenlabs.md](03-elevenlabs.md)).

Ganti baju saja? Contohnya `build_jaya_office.py` dan `build_jaya_sarung.py`.

## Tempat baru

Contohnya `resource/blender/sets/kamar_jaya.py` dan `minimarket_interior.py`. Tiap dinding jadi node sendiri (`wall_n`, `wall_s`, ...) biar bisa disembunyiin waktu kameranya butuh mundur. Daftarin tempatnya di `load` dalam `film/shared/main.js`.

## Gerakan baru

Klip ditulis di `resource/blender/motion/clips.py` dan `clips_life.py`, dibangun lewat `build_motions.py`. Karena dipakai semua episode, tambah klip baru, jangan ubah yang lama. Coba dulu ke folder lain pakai `MOTION_OUT=...`.

## Yang sudah ada

- Tokoh: jaya, jaya_office, jaya_sarung, endang, ucup, ibu, bapak, nadia, wulan, somad, tiara, bos, atasan. Gambarnya di `resource/glb/characters/preview/`.
- Figuran: 17 orang di `resource/glb/npc/` (satpam, kasir, ojol, tukang bakso, anak SD, dan lainnya).
- Tempat: gang dan kota Jakarta, kampung, kamar Jaya, warung, kantor, minimarket.
- Gerakan: 55 klip, nama dan panjangnya di `resource/glb/motion/motions.json`.
