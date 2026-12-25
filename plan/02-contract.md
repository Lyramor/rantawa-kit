# Kontrak aset

Semua orang yang mengerjakan aset wajib ikut ini. Kalau ada yang harus berubah,
lapor, jangan diubah diam-diam.

## Gaya

3D halus dan hangat, kayak mainan vinyl dan clay di diorama. Chunky membulat,
sekitar 3 kepala. Permukaan matte lembut, semua tepi dibulatkan (bevel), normal
halus. TANPA garis tepi, tanpa cel shading, tanpa faset low-poly yang kelihatan,
tanpa foto-realisme. Warna hangat dan agak pudar, aksen jenuh cuma di hal penting.
Detail dipahat atau dilukis sederhana, bukan tekstur foto.

Palet: krem #F3E3C7, dinding mint #BFD8C2, dinding peach #EFC2A0, biru pudar
#A9C6D3, genteng #C4623F, beton #B9AFA3, aspal #6F6A6B, kayu #9A6A42, daun
#7FA35B, tinta #3A302C. Hitam murni dan putih murni tidak dipakai.
Kulit: #E3AC7E, #CF9163, #B97A4E, #99603B.

## Satuan dan sumbu

Meter. Blender Z ke atas, depan benda dan karakter = -Y, kiri karakter = +X.
Ekspor glTF jadi Y ke atas, depan = +Z. Origin di lantai tengah. Transform sudah
di-apply. Nama berkas dan node: Inggris, huruf kecil, garis bawah, tanpa titik.

## Kerangka

Satu untuk semua: `resource/blender/lib/skeleton.py`, `build_skeleton()`.
Tinggi 1,60 m, posisi istirahat A-pose. Beda tinggi pakai skala seragam di object
armature (tidak di-apply), jangan geser tulangnya, karena semua animasi dipakai
bersama. Tulang tambahan cuma boleh `spring_*` (rambut, kerudung, tali), jadi
anak dari tulang bersama, dan digerakkan runtime. Maksimal 4 bobot per vertex.

Morph wajah (mesh `face`, nilai 0..1): `blink_L blink_R smile sad angry surprised
brow_up brow_down brow_sad mouth_A mouth_I mouth_U mouth_E mouth_O mouth_M`.
Bola mata ikut tulang `eye_L`, `eye_R`.

## Material

Principled, tanpa node aneh (harus lolos ekspor glTF). Awalan nama dipakai
runtime: `skin`, `hair`, `eye`, `cloth_*`, `leaf_*`, `glass_*`, `metal_*`,
`water_*`, dan `glow_*` (jendela dan lampu; menyala malam, mati siang).
Tekstur maksimal 1024 px, ditanam di GLB.

## Anggaran

Karakter utama 45 ribu segitiga, NPC 25 ribu, bangunan 40 ribu, properti 1-10
ribu, gedung latar 3 ribu. Digabung per material supaya draw call sedikit.

## Keluaran

| Folder | Isi |
|---|---|
| `resource/glb/characters/<id>.glb`, `npc/<id>.glb` | armature + mesh, tanpa animasi |
| `resource/glb/motion/motions.glb` | armature saja + semua clip |
| `resource/glb/motion/motions.json` | `{clip: {dur, loop, speed, contacts...}}` |
| `resource/glb/city/<id>.glb` | bangunan, jalan, gedung latar |
| `resource/glb/props/<id>.glb` | properti, kendaraan, tanaman |
| `resource/glb/sets/<id>.glb` | interior berdiri sendiri |
| `resource/glb/city/layout.json` | `[{asset, pos:[x,y,z], rotY, scale}]` sumbu glTF |

Clip: `idle idle_tired idle_hips walk walk_tired walk_brisk run sit_down sit_idle
stand_up talk_a talk_b talk_big listen wave point phone_look phone_call eat_sit
laugh surprised facepalm scratch_head shrug sigh sweep carry_walk ride_motor
squat_idle cook lean_wall typing lie_down lie_idle lie_side get_up sit_talk
sit_listen sit_laugh sit_phone sit_floor drink_sit walk_phone carry_box wave_big
bow_salim receive_salim pray_hands_greeting run_stop look_around clap dance_small
cry_wipe baby_hold_idle baby_hold_walk sit_video_call umbrella_walk
umbrella_idle`.

Clip yang butuh perlakuan khusus, angkanya ada di `motions.json`:
- Kasur: `lie_down` memakai akar duduk (sambung dari `sit_idle`), sedangkan
  `lie_idle lie_side get_up` memakai akar `mark_lie_bed`. Pindah akar tepat di
  akhir `lie_down` dan akhir `get_up`, tanpa crossfade, karena posenya sudah sama
  di dunia. Selisih akarnya di `bed`.
- `run_stop`: majukan akar sesuai tabel `travel` (detik, meter), bukan `speed`.
- `bow_salim` dan `receive_salim`: jangan dimainkan sendiri-sendiri, panggil
  `salim(young, elder, at)` dari `engine/props.js`. Tempo dan ukuran badan tiap
  tokoh beda, jadi tangannya harus dijahit di runtime.

## Denah (sumbu glTF, meter)

- Gang Kenari memanjang di sumbu X, x = -30 (mulut) sampai +30 (ujung), badan
  jalan z -1,6..1,6, selokan bertutup di kedua sisi. Lantai gang y = 0.
- Sisi utara: rumah di z < -1,6 menghadap +Z. Sisi selatan: z > 1,6 menghadap -Z.
- Kos + warung: x -6..6, muka di z = -1,6, dalam 10 m, tiga lantai + rooftop.
- Pos ronda x = 26 sisi selatan. Lapangan kecil dan pohon di x 28..40.
- Jalan raya memanjang di sumbu Z, x -44..-30, ada trotoar, halte, ruko,
  minimarket "SERBA DEKAT". Jalan layang beton di x sekitar -60.
- Gedung kota mengelilingi pada jarak 70-260 m, paling padat ke arah -Z supaya
  kelihatan di belakang atap kos.

Set terpisah (origin sendiri, lantai y = 0):
- `sets/kamar_jaya.glb`: 3 x 3,2 m + kamar mandi 1,2 x 1,5 m. Tiap dinding node
  sendiri (`wall_n wall_s wall_e wall_w ceiling`) supaya bisa disembunyikan
  waktu kamera butuh mundur.
- `sets/warung_interior.glb`, `sets/kantor.glb`: aturan dinding yang sama.
- `city/kampung_*.glb` + `city/layout_kampung.json`: dunia kampung, area main
  sekitar 60 x 60 m, rumah Jaya di (0,0,0) menghadap +Z, latar sampai 300 m.

Tempat duduk dan titik interaksi ditandai empty bernama `mark_<nama>` (origin =
posisi telapak/pantat, +Z glTF = arah hadap). Dudukan kursi 0,34 m, meja 0,56 m,
gagang pintu 0,75 m, pintu 1,95 m: disesuaikan badan chunky 1,60 m.

## Pustaka bersama

`resource/blender/lib/clay.py`: palet, material, bentuk membulat, ekspor, dan
render pratinjau. Pakai ini supaya semua aset satu gaya. Butuh fungsi baru? Taruh
di skripmu sendiri, jangan ubah berkas itu.

## Cara kerja

- Pakai Blender headless: `/Applications/Blender.app/Contents/MacOS/Blender -b
  --factory-startup -P skrip.py`. JANGAN sentuh Blender yang terbuka lewat MCP.
  RAM cuma 16 GB dan dipakai beberapa agent: satu proses berat per agent, tutup
  setelah selesai.
- Blender 5.3: `action.fcurves` lama sudah tidak ada, action pakai slot dan
  channelbag (`bpy_extras.anim_utils`).
- Aset selalu dari skrip yang bisa dijalankan ulang, bukan diedit tangan.
- Nilai hasil dari gambar ukuran penuh, bukan thumbnail. Lihat dari depan,
  samping, dan belakang. Perbaiki yang jelek sebelum lapor.
- Runtime harus deterministik: tanpa Math.random atau keadaan antar frame.
- Pengenal Inggris, komentar Indonesia santai yang menjelaskan kenapa.
- Cuma ubah berkas milikmu sendiri. Jangan commit, jangan unggah apa pun.
- Gambar pratinjau JANGAN dihapus; pemilik mau melihat semuanya. Kalau merevisi
  aset, simpan pratinjau lama dulu di folder lain.
