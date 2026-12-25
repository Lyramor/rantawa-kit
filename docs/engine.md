# engine: mesin gerak dan gambar Rantawa

Semua yang ada di sini fungsi murni dari `t`. Frame boleh dirender dengan urutan
apa pun dan hasilnya sama persis. Jangan pakai `Math.random`, jangan simpan
keadaan antar frame.

| Berkas | Isi |
|---|---|
| `actor.js` | tokoh: klip, jalan, duduk, rebah, tatapan, emosi, bicara, benda |
| `props.js` | cara tiap benda dipegang (`GRIPS`, `hold`, `loadHeld`) |
| `crowd.js` | orang lewat, nongkrong, penjual, kendaraan, hewan |
| `world.js` | kota, kampung, interior, titik `mark_*`, dinding yang bisa dibuka |
| `look.js`, `moods.js` | cahaya, langit, bayangan, AO, kabut, DoF, grade |
| `camera.js` | shot jadi (`shotAt`, `applyCamera`) |
| `set_cameras.json` | kamera interior, disalin dari `SHOTS` di `resource/blender/sets` |
| `rig.js`, `gait.js`, `face.js`, `assets.js` | dipakai dari dalam |

## Menyiapkan halaman

Server lemo cuma melayani folder halamannya, jadi taruh dua symlink:

```sh
cd film/ep06-contoh   # ./kit new sudah bikinin symlink ini
ln -s ../../engine engine
ln -s ../../resource/glb glb
```

## Contoh

```js
import * as THREE from 'three';
import { loadMotions, loadActor } from './engine/actor.js';
import { loadSet } from './engine/world.js';
import { loadHeld } from './engine/props.js';
import { makeLook } from './engine/look.js';
import { shotAt, applyCamera } from './engine/camera.js';

const renderer = new THREE.WebGLRenderer({ canvas, preserveDrawingBuffer: true });
renderer.setSize(innerWidth, innerHeight);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, innerWidth / innerHeight, 0.08, 1600);
const look = makeLook(renderer, scene, camera, { width: innerWidth, height: innerHeight, mood: 'kamar_malam' });

const world = await loadSet('kamar_jaya');
scene.add(world.group); look.lampPoints.push(...world.lampPoints);
look.setKey(world.lampPoints.find((l) => /lamp|warm/.test(l.name)).pos.clone().setY(2)); // lampu plafon

const lib = await loadMotions();
const jaya = await loadActor('glb/characters/jaya.glb', lib, { id: 'jaya' });
scene.add(jaya.group);

// Tiap metode mengembalikan detik selesainya, jadi bisa dirangkai.
const bed = world.mark('sit_bed'), p = jaya.standPointFor(bed);
jaya.stand(0, { x: p.x, z: p.z + 1, y: 0, ry: Math.PI });
let t = jaya.walk(0.5, [[p.x, p.z]], { clip: 'walk_tired', face: p.ry });
t = jaya.sit(t, bed, { floor: 0 });
await loadHeld(jaya, 'hp', { at: t });
jaya.layer(t, 'phone_look', { mask: 'arm_R' }); // cuma lengan, badannya tetap duduk
jaya.look(t, { of: 'hand_R' }, { head: 0.12, chest: 0 });
jaya.feel(t + 0.5, 'warm');
t = jaya.say(t + 1, { text: 'Halo, Bu. Iya, Jaya udah makan kok.', dur: 2.6 });
jaya.feel(t, 'sad', 0.7, 0.8);

window.DUR = 12;
window.render = (t) => {
  const cam = shotAt('medium', ['jaya'], t, { angle: -70 }, { subjects: { jaya: (u) => jaya.subject(u) }, dur: DUR });
  applyCamera(camera, cam); camera.updateMatrixWorld();
  jaya.camera = camera.position.toArray();
  jaya.update(t); world.update(t);
  world.hideWalls(camera, new THREE.Vector3(...jaya.eyePoint(t)), look);
  look.render(t, { focus: cam.focus });
};
window.READY = true;
```

Sudut dalam opsi `ry` memakai radian, 0 menghadap +Z. Semua jarak meter.

## Actor

`loadActor(url, lib, opts)`: `{ id, seed, persona, x, z, y, ry, clip, emotion, ground, scale, springs, timeline }`.
`ground: (x, z) => y` membuat telapak ikut kemiringan tanah.

- `play(at, clip, { fade, offset, speed, then })`: klip sekali main balik ke idle sendiri; `then: null` untuk menahan.
  Klip yang sama di dua tokoh mulai di titik berbeda, kecuali `offset` diisi. Pakai `offset: 0` kalau butuh pas
  dengan `events` di `motions.json` (suapan, pantat menyentuh kursi).
- `layer(at, clip, { until, mask, weight })`: menimpa sebagian badan. Mask: `upper`, `arms`, `arm_R`, `arm_L`, `head`.
- `stand(at, { x, z, y, ry })`: pindah seketika (potongan kamera). `turn(at, arah | tokoh)`: putar sambil melangkah.
- `walk(at, titik, { clip, speed, radius, face, through })`: titik `[x, z]`. Tempo langkah mengikuti kecepatan,
  kaki yang menapak dipaku. `face`: arah akhir. `through`: masuk dan keluar tanpa pelan.
  Klip `run` mengerem sendiri di ujung lewat `run_stop` (`brake: false` untuk mematikan).
- `sit(at, mark, { snap, clip, floor })`, `rise(at)`, `standPointFor(mark)`.
- `lie(at, mark, { side, fade })`: rebah. Telentang dan `side: 'L'` (memeluk guling) memakai `lie_idle` dan
  `lie_side`. Kalau sebelumnya duduk di sisi kasur yang pas (`sit_bed` di kamar Jaya), rebahnya lewat `lie_down`
  dan `sit()` berikutnya bangun lewat `get_up`. Dari posisi lain atau `side: 'R'`, posenya dicampur sendiri.
  `fade: 0` langsung rebah. Sembunyikan `blanket` dan `show('prop_backpack', false)`.
- `look(at, target, { head, chest, eyes, dur })`: Actor, Object3D, `[x,y,z]`, fungsi, `'camera'`, `{ of: 'hand_R' }`, atau `null`.
- `feel(at, emosi, kadar, fade)`: neutral happy warm laugh sad angry annoyed surprised scared tired worried shy smug flat.
  Nama yang salah ketik jadi `neutral` dan muncul peringatan di console.
- `say(at, { dur, text, env, visemes, power })`: urutan yang dipakai `visemes` `[[detik, 'A'], ...]` (A I U E O M rest), lalu `env`
  `{ rate, values }` dari audio, lalu tebakan dari ejaan `text`, lalu celoteh acak ber-seed.
- `nod(at, { times, amp, period, shake })`.
- `pin(limb, at, until, target, { fade, quat, weight })`: paku tangan atau kaki. Untuk kaki, target = titik yang diinjak.
- `attach(obj, bone, { pos, rot, at, until, wear, level, cutHair })`: bone `hand_L hand_R head helmet back hips`, atau
  `hands` untuk benda dua tangan. `level`: ikut tangan tapi tetap tegak; `level: 'body'` arahnya dikunci ke badan (koper). Biasanya cukup lewat `hold()`.
- `show(bagian, on, { at, until })`: tampilkan atau lepas node, mis. `prop_backpack`.
- `update(t)`; `subject(t)` untuk kamera; `eyePoint(t)`; `pointAt(t, bone)`.
- `refresh()` kalau target yang diikuti diubah dari luar fungsi `t`.

Tulang `spring_*` disimulasikan ulang dari 1,5 detik sebelumnya di tiap frame, jadi tetap murni. Ongkosnya
sekitar 5 ms per rantai kalau framenya loncat-loncat; NPC di crowd mematikannya.

## Benda

`loadHeld(actor, nama, { at, until })` atau `hold(actor, object, nama)`. Sudah dicoba di tangan Jaya: hp, sendok,
piring_nasi, gelas_teh, sapu, payung, helm, paket, plastik_belanja, spatula. Klip pasangannya ada di `GRIPS[nama].clip`.
Payung mengangkat tangan sendiri. Helm memotong rambut di atas garisnya.

`drink(actor, at, { place })`: dari duduk, ambil gelas di meja, minum, taruh lagi. Gelasnya diurus sendiri.

## Dunia

- `loadWorld('glb/city/layout.json' | 'glb/city/layout_kampung.json', 'glb', { skip, merge })`. Di kota, aset yang cuma
  satu dua per petak digabung per material (`merge: false` untuk mematikan); `world.entries` menyimpan isi layout.
  Warung sudah ada di layout kota. Kalau mau node-nya lepas: `skip: (e) => e.tag === 'set'` lalu `addSet`.
- `loadSet('kamar_jaya' | 'warung_interior' | 'kantor')`. Kantor digabung per material dan diberi gedung di luar
  jendela. Node yang cocok `keep` tetap terpisah.
- `world.mark(nama, { asset, index, near })`: nama yang sama dipakai banyak aset, jadi persempit di kota dan kampung.
- `world.node(nama)`, `world.floorUnder(mark)`, `world.groundFrom(/terrain|road|bridge/)`, `loadPaths()`.
- `world.hideWalls(camera, focus, look)`: panggil tiap frame. Dinding yang hilang tetap menjatuhkan bayangan.
  Rumah Jaya cuma dibuka kalau kameranya di dalam; dari luar perabotnya tidak digambar.
- `world.update(t)`: kipas.
- Menaruh interior di dunia lain: `world.addSet(url, matrix)`.

Salim: `salim(muda, tua, detik)` dari `props.js`, dipanggil sesudah yang tua berdiri di tempatnya. Fungsi itu yang mengatur jarak,
menyamakan tempo, dan menjaga kedua tangan tetap bertemu. Jangan mainkan `bow_salim` dan `receive_salim` sendiri-sendiri.

## Crowd

```js
const npcs = await loadNPCList();                         // semua di glb/npc/index.json; bisa loadNPCList(['ojol'])
const cars = await loadNPCs(['props/motor_a', 'props/bajaj']);
const c = new Crowd({ lib, npcs, ground, seed: 4 })
  .addWalkers({ lanes: [[[-24, .6], [24, .6]]], count: 8 })
  .addLoiterers({ spots: [{ x: 1, z: 1, ry: 0, talkTo: 1 }, { x: 1, z: 2, ry: 3.1, talkTo: 0 }] })
  .addTraffic({ assets: cars, lane: [[-39, 90], [-39, -90]], count: 8 })
  .addAnimals({ assets: cats, spots: [{ x: 0, z: 2 }] })
  .addVendor({ mark, clip: 'cook' });
scene.add(c.group);
c.update(t, camera);
```

Lalu lintas bawaan kota: muat dunianya dengan `skip: isTraffic`, lalu `c.addLayoutTraffic(world.entries, cars)`.

Warna baju (`tints`), klip jalan, dan klip diam tiap NPC diambil dari `npc/index.json`. `npc_ibu_gendong` selalu memakai klip `baby_hold_*`. `models: ['kantor_pria']` di
`addWalkers`, `addLoiterers`, atau per spot membatasi siapa yang boleh muncul. Helm ojol cuma dipakai waktu naik motor.
Semua model dipakai dulu sebelum ada wajah yang terulang. Pejalan yang lebih jauh dari `c.far` (80 m) tidak digambar.
Node bernama `stand` atau `kickstand` di motor otomatis hilang selama motornya jalan.

Jadwal pejalan digeser otomatis supaya tidak menembus tokoh, kendaraan, dan sesama pejalan (14 detik pertama); yang tidak
kebagian celah tidak muncul. Isi `c.avoid = () => [tokoh...]` kalau tidak lewat `Stage`. Barang parkir tidak ikut dihitung, jadi
di gang pakai lajur z -0,6 sampai 0,6. Periksa hasilnya dengan `node tools/check_overlap.mjs film/<episode>`.

Lajur harus mulai dan berakhir di luar pandangan. Kendaraan sendiri: `new Vehicle(gltf)` lalu
`mountRider(actor, vehicle, { frame, slot })` dan `vehicle.set(frame(t))`.

## Tampilan

`makeLook(renderer, scene, camera, { width, height, mood, ssaa, shadowSize, lamps, grain, hazeLen })`.
Kampung memakai `hazeLen: 2.2`. Suasana: `pagi siang sore malam hujan kamar_siang kamar_malam warung kantor kantor_malam`.
`setMood(nama, tambalan)` menimpa sebagian nilai di `moods.js`. `setKey(posisi)` memindahkan lampu utama ruangan;
`kamar_malam` dan `warung` membutuhkannya. `render(t, { focus, aperture, center })`. Tanpa `focus`, yang tajam
adalah `look.lead` (isi dengan Actor). Kalau `lead` juga kosong, seluruh gambar tajam.

Tiap suasana punya `face: { color, power, floor }`: cahaya kecil dari arah kamera, cuma untuk kulit, mata, rambut, dan
kain. Dia mengisi yang lebih gelap dari `floor` dan tidak menyentuh sisi yang sudah terang.
`look.hazeLen` boleh diganti sebelum `setMood` kalau satu halaman memuat kota dan kampung sekaligus.

Gaya cahayanya bertingkat dua: sisi terang rata, sisi teduh krem rata, batasnya tegas. Di `moods.js`: `band` (setegas
apa batasnya), `hot` (garis panas di tepi badan), `motes` (debu), dan `gobo: { kind: 'window' | 'leaf', size, amt, shift }`
(cetakan bayangan di tembok dan lantai, tidak kena tokoh).

Matahari diatur per potongan kamera, bukan sekali untuk satu tempat. Taruh kira-kira 50 sampai 60 derajat di samping arah
kamera dengan elevasi sekitar 28, supaya muka kebagian terang dan teduh. Kalau terhalang bangunan, isi
`look.sunCut = { at: [x, y, z], reach }`: penghalang yang lebih dari `reach` meter dari titik itu dilewati. Di
`film/ep02-ngadem/scenes.js` cukup tulis `sunCut` dan `patch: { sun: { az, el } }` di potongannya.

Rasa material ditebak dari namanya: `skin hair cloth leaf glass water glow screen`, sisanya benda keras.

## Penampil

`film/viewer` dirender lewat `still.mjs --q '...'`, atau dibuka di browser dengan `play`.

| Parameter | Arti |
|---|---|
| `char` | `jaya`, `jaya,endang`, atau `proxy/nama` untuk path di `glb/` |
| `clip emotion persona hold` | klip, emosi, watak, benda (`hold=hp`) |
| `backpack=0\|1` | ransel. Bawaannya lepas kalau duduk, rebah, naik motor, atau di dalam ruangan |
| `mood` | suasana |
| `set` | `none gang kampung kamar_jaya warung_interior kantor`, atau path aset (`city/kos_endang`) |
| `at` | berdiri di mark, mis. `at=path_start`; mark duduk (`sit_*`, `typing`) langsung duduk. Tanpa `char`, Jaya yang dipasang |
| `pos` | `x,z` (tinggi ikut lantai) atau `x,y,z`, meter. Beberapa tokoh dijajar di sumbu x |
| `ry gap` | arah hadap (derajat), jarak antar tokoh (m) |
| `lie=back\|L\|R` | rebah di mark `at` |
| `demo` | `walk talk sit ride crowd path` (`vehicle`, `speed`, `path`, `from`, `to`) |
| `crowd=N npcs nocars seed` | keramaian |
| `cam` | nama kamera (kota, kampung, interior) atau `x,y,z` dengan `target` dan `mm` |
| `shot subj angle dist height frame side` | shot dari `camera.js` |
| `hide` | node interior yang disembunyikan, dipisah koma |
| `merge=0` | matikan penggabungan aset kota |
| `look=camera focus aperture ssaa dur info play` | lain-lain |

Di gang, sudut shot digeser otomatis kalau ada tembok di antara kamera dan tokoh. Isi `angle` untuk menguncinya.
Contoh film lengkap yang memakai semua ini ada di `film/ep02-ngadem/`.
