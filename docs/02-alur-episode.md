# Alur bikin satu episode

Contoh paling enak ditiru: `film/ep02-ngadem/` (dua orang ngobrol) dan `film/ep04-kerja-dari-kos/` (laptop, rapat online).

## 1. Naskah

Tulis ceritanya dulu, sepakati, baru rekam. Ngubah kalimat di kertas gratis, ngubah sesudah animasinya jadi mahal.

- Satu episode 1,5 sampai 2 menit, satu kejadian besar. Reaksi dan jeda dikasih waktu.
- Kalau ceritanya nyambung ke episode berikutnya, tutup di titik yang bikin penasaran. Templatnya sudah ditutup tulisan "Bersambung". Gantinya di `index.html`, elemen `#title`.

## 2. Dialog

```sh
./kit new ep06-tamu
```

Isi `lines.py`. Tiap baris: id, peran, lalu kalimat dengan tag emosi bahasa Inggris di depan.

```python
("l01", "lead", "[whispering, scared] Cup, itu siapa?"),
```

Rekam dengan `./kit voice film/ep06-tamu`. Perintah itu juga bikin `voice/lines.json`: durasi, gerak bibir, dan subtitle. Lihat [03-elevenlabs.md](03-elevenlabs.md).

## 3. Adegan

`scenes.js` isinya daftar adegan. Tiap adegan menyebut tempat, suasana cahaya, siapa yang ada, apa yang mereka lakukan, dan urutan kamera.

```js
{
  id: 'alley', world: 'city', mood: 'pagi',
  async build(s) {
    const j = await s.actor('jaya', { x: 3.1, z: 0.1, ry: 75 * D });
    const a = 1.4, end = a + len('l01') + 0.6;      // waktu nempel ke panjang rekaman
    line(s, 'l01', a, j);                           // ngomong, bibir dan subtitle ikut
    j.feel(a, 'warm');                              // ekspresi
    j.look(a + 1, [2, 1, 3]);                       // mata dan kepala
    return [{ dur: end, eye: [1.75, 1.2, 1.35], target: [3.7, 0.92, 0], mm: 27, lead: 'jaya' }];
  },
}
```

| Isian | Pilihan |
|---|---|
| `world` | `city` (gang), `village` (kampung), `room` (kamar Jaya), `office`, `mart` |
| `mood` | `pagi siang sore malam hujan kamar_siang kamar_malam warung kantor kantor_malam` |
| Ekspresi | `neutral happy warm laugh sad angry annoyed surprised scared tired worried shy smug flat` |
| Potongan kamera | `dur`, `eye` dan `to` (posisi awal dan akhir), `target`, `mm` (lensa), `lead` (yang difokusin), `label` (tulisan jam), `hide` (benda yang ngalangin), `title` (judul penutup) |

Jangan nulis angka detik mati buat hal yang nempel ke dialog. Pakai `len('l01')`, jadi kalau rekamannya diganti semuanya ikut geser.

HP dan layar laptop ada di `film/shared/phone.js` dan `film/ep04-kerja-dari-kos/laptop.js`. Fungsi lengkap tokoh ada di [engine.md](engine.md).

## 4. Musik dan efek

- `sound.py`: daftar bunyi yang disalin dari episode lama (gratis) dan yang dibikin baru.
- `audio.py`: suasana tiap adegan, dan musik mulai atau berhenti di mana. Tempelin ke dialog, misalnya `m.start("l05", 0)`.

```sh
./kit sound film/ep06-tamu
```

## 5. Cek sebelum render

Render penuh makan sekitar 5 menit, jadi cek gambarnya dulu.

```sh
./kit stills film/ep06-tamu            # 3 gambar per potongan kamera
./kit stills film/ep06-tamu alley      # satu adegan aja, lebih cepat
./kit seq film/ep06-tamu alley 0 2 16  # deretan frame, buat ngecek jalan dan tangan
./kit overlap film/ep06-tamu           # orang yang saling tembus
```

Yang dilihat: mata, tangan, kaki waktu jalan, benda yang tembus, subtitle nutupin muka. Daftarnya di [05-aturan.md](05-aturan.md). `overlap` cuma ngukur jarak antar orang, jadi piring atau meja yang tembus badan tetap harus dilihat sendiri.

## 6. Render

```sh
SIZE=540x960 ./kit build film/ep06-tamu /tmp/draf.mp4   # draf cepat
./kit build film/ep06-tamu                              # final ke output/rantawa_6/
```

Di akhir ada hasil cek otomatis. Aman kalau nggak ada `black_start` dan `freeze_start`, dan `I` sekitar -14 sampai -16 LUFS. Habis itu tetap ditonton pakai suara sampai habis.

## 7. Thumbnail

Salin salah satu folder di `film/thumbnail/`, ganti pose dan tulisannya, lalu:

```sh
./kit thumb film/thumbnail/ep06 output/rantawa_6/rantawa_6_thumbnail.png
```
