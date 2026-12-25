# Aturan visual dan cerita

Isinya dari catatan revisi episode 1 sampai 5. Hampir semuanya pernah salah dulu.

## Badan dan gerak

- **Kaki patah.** Klip `walk_brisk` dilihat dari depan bikin betis ngilang di balik lutut. Pakai `walk` (sekitar 0,9 m/detik). Kalau tokohnya jalan ke arah kamera, bidik sepinggang.
- **Tangan melambai.** Panggil `actor.closePalm('R', mulai, selesai)` barengan sama `wave` atau `wave_big`. Tanpa itu telunjuknya mekar sendiri dan kelihatan cuma dua jari.
- Tangan yang megang HP, gelas, atau salim dicek dari dekat.
- Dua orang jalan bareng: langkah dan waktu berhentinya dibedain dikit.
- Adegan yang dibuka sambil jalan: mulai jalannya sebelum detik 0, dan kasih `x`, `z`, `ry` awal.
- Nggak ada yang tembus: badan, meja, piring, lantai.

## Mata dan kamera

- Tokoh nggak pernah lihat atau ngomong ke kamera. Kalau sendirian, dia ngomong ke diri sendiri sambil lihat sesuatu di tempat itu.
- Muka yang lagi ngomong kelihatan tiga perempat, bukan belakang kepala.
- Ganti kamera tiap 2 sampai 5 detik. Kamera jangan masuk tembok.
- Subtitle di bawah, label jam di atas. Muka jangan ketutupan.

## Cahaya

Dua tingkat: sisi terang rata, sisi teduh rata, batasnya tegas. Jangan ganti gaya di tengah serial. Matahari diatur per potongan kamera lewat `patch: { sun: { az, el } }`.

## Cerita

- Bahasa Indonesia sehari-hari, penonton 15 tahun ke atas.
- Orang kenal ada sebabnya. Yang belum dikenalin jangan tiba-tiba akrab atau nongol di belakang.
- Pertanyaan dan reaksi harus masuk akal di situasinya.
- Adegan kerja ada kerjaannya beneran dulu, baru lucunya masuk.
- Waktu antar adegan nyambung. Jangan habis makan diajak makan lagi.
- Telepon ditutup pakai pamitan.
- Baju sesuai tempat.
- Layar HP dan laptop yang kelihatan harus gerak dan kebaca.

## Thumbnail

Mata tokoh melek, kecuali ceritanya memang soal tidur. Tulisannya pendek, tiga sampai empat kata.
