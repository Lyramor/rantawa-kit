// camera.js: bahasa kamera Rantawa (disalin dari sample/kit, disetel ke badan 1,60 m).
//
// Intinya: kamera berdiri di antara tokoh setinggi dada,
// sering ada bahu kabur di depan, low angle untuk yang berkuasa, insert di
// lantai, wide dari atas cuma sekali di pembuka, potong tiap 2 sampai 3 detik,
// dan kamera tidak pernah diam mati.
//
// ---------------------------------------------------------------------------
// API
// ---------------------------------------------------------------------------
//   import { cameraAt, applyCamera, checkCuts, cut, SHOT_TYPES } from './camera.js';
//
//   const world = { subjects: { jaya: {x, z, ry}, endang: (t) => ({...}) }, occluders: [...] };
//   const cuts = [
//     cut(0.0, 'wide_high', ['jaya', 'endang']),
//     cut(3.9, 'ots', ['endang', 'jaya'], { side: -1 }),   // bahu Bu Endang, wajah Jaya
//     ...
//   ];
//   const cam = cameraAt(cuts, t, world);   // { position, target, fov, focus, ... }
//   applyCamera(threeCamera, cam);          // isi PerspectiveCamera three.js
//   look.render(t, { focus: cam.focus });   // DoF dari agen cahaya
//
//   checkCuts(cuts, world, { dur }) -> daftar masalah (kamera di dalam badan,
//     tiang menutup wajah, kepala terpotong, tokoh membelakangi, ritme).
//
// Bentuk hasil yang disepakati dengan look.js, JANGAN diubah:
//   position  [x, y, z]  posisi kamera (meter)
//   target    [x, y, z]  titik yang dilihat (pakai camera.lookAt)
//   fov       derajat, VERTIKAL, seperti PerspectiveCamera.fov
//   focus     meter, jarak kamera ke subjek diukur sepanjang arah pandang.
//             Untuk subjek di tengah frame sama saja dengan jarak lurus; untuk
//             subjek di pinggir (OTS) ini yang benar untuk DoF, karena shader
//             DoF memakai kedalaman view-space, bukan jarak lurus.
// Medan tambahan (shot, index, local, yawFix) cuma untuk label dan
// pengecekan; look.js boleh mengabaikannya.
//
// Subjek: { x, z, y = 0 (lantai), ry = 0 (yaw, maju = [sin ry, 0, cos ry],
// sama dengan rotation.y rig), h = 1.6 (tinggi total), drop = 0 (turun karena duduk), r = 0.26 (jari-jari
// badan) }. Boleh juga fungsi (t) => subjek kalau tokohnya berjalan, dan
// fungsi itu boleh mengembalikan null selama tokohnya tidak ada di adegan.
//
// Okluder: silinder tegak { x, z, r, y0 = 0, y1, name } atau kotak
// { box: [x0, z0, x1, z1], y0, y1, name }. Halaman yang membangun dunia yang
// mengisi daftarnya (lihat sample/camera-test/main.js).
//
// Determinisme: tidak ada Math.random dan tidak ada keadaan antar frame.
// Goyang tangan dari vnoise dengan seed per potongan, jadi detik berapa pun
// yang diminta lemo hasilnya sama. Satu-satunya cache adalah hasil
// penghindaran okluder, disimpan per objek potongan. Jebakannya: cache itu
// tidak tahu kalau `world` berubah. Kalau tata letak tokoh atau okluder
// diganti saat halaman berjalan, buat ulang objek potongannya.
// ---------------------------------------------------------------------------

import { vnoise, ss, clamp, lerp } from '/core/lib.js';

const D = Math.PI / 180;
export const ASPECT = 9 / 16;

// ------------------------------------------------------------------ anatomi

// Pecahan dari tinggi total 1,60 m di skeleton.py: mata 1,26, dagu 1,05,
// bahu 0,93, pinggang 0,60, lutut 0,29.
export const ANATOMY = {
  top: 1.0,
  eye: 0.79,
  face: 0.80,
  mouth: 0.71,
  chin: 0.655,
  shoulder: 0.58,
  chest: 0.52,
  waist: 0.37,
  hand: 0.38,
  knee: 0.18,
  feet: 0.03,
};
/** Jari-jari kepala chunky termasuk rambut, pecahan dari tinggi. */
const HEAD_R = 0.18;

/** Rapikan subjek: isi bawaan, dan panggil kalau bentuknya fungsi waktu. */
export function subjectAt(s, t = 0) {
  const v = typeof s === 'function' ? s(t) : s;
  if (!v) throw new Error('camera.js: subjek kosong');
  return {
    name: v.name,
    x: v.x, z: v.z, y: v.y ?? 0,
    ry: v.ry ?? 0,
    h: v.h ?? 1.6,
    r: v.r ?? 0.26,
    // Seberapa jauh badan atas turun karena duduk atau jongkok (meter).
    drop: v.drop ?? 0,
  };
}

const fwdOf = (s) => [Math.sin(s.ry), 0, Math.cos(s.ry)];

/** Titik tubuh dunia: part dari ANATOMY, `fwd` maju ke depan wajah. */
export function bodyPoint(s, part = 'eye', fwd = 0) {
  const f = fwdOf(s);
  const k = ANATOMY[part] ?? part;
  return [s.x + f[0] * fwd, s.y + s.h * k - (s.drop ?? 0) * clamp(k / 0.35), s.z + f[2] * fwd];
}

// ------------------------------------------------------------------ vektor

const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const flat = (a) => [a[0], 0, a[2]];
/** Arah datar dari sudut yaw (konvensi sama dengan rotation.y: atan2(x, z)). */
const dirYaw = (yaw) => [Math.sin(yaw), 0, Math.cos(yaw)];
const yawOf = (v) => Math.atan2(v[0], v[2]);

/** Putar titik p mengelilingi sumbu tegak lewat `pivot` sebesar `a` radian. */
function orbitY(p, pivot, a) {
  const dx = p[0] - pivot[0], dz = p[2] - pivot[2];
  const c = Math.cos(a), s = Math.sin(a);
  return [pivot[0] + dx * c + dz * s, p[1], pivot[2] - dx * s + dz * c];
}

// ------------------------------------------------------------------ lensa

// Focal length dihitung terhadap SISI PANJANG frame 35 mm (36 mm), karena
// frame kita tegak: sisi panjangnya vertikal. Jadi 24 mm di sini terasa sama
// lebarnya dengan kamera HP yang dipegang tegak.
//   24 mm -> 73.7 derajat vertikal, 28 -> 65.5, 35 -> 54.4, 50 -> 39.6
export const lens = (mm) => 2 * Math.atan(18 / mm) / D;
export const lensMM = (fovDeg) => 18 / Math.tan(fovDeg * D / 2);
const tanV = (fov) => Math.tan(fov * D / 2);
const tanH = (fov, aspect = ASPECT) => tanV(fov) * aspect;

/** Jarak supaya bidang setinggi `frameH` meter pas mengisi tinggi frame. */
const distFor = (frameH, fov) => frameH / (2 * tanV(fov));

/**
 * Cari target supaya titik P jatuh di koordinat layar (sx, sy), -1..1, tanpa
 * roll. Ini yang membuat "mata di sepertiga atas" tepat, bukan kira-kira
 * dengan menurunkan target sekian senti seperti di world.js lama.
 */
export function aim(C, P, sx = 0, sy = 0, fov = 50, aspect = ASPECT) {
  const w = norm(sub(P, C));
  // (a, b, c) = arah P dalam bingkai kamera (kanan, atas, maju). Pitch dicari
  // dulu dari komponen tegak, lalu yaw dari selisih sudut datarnya. Kanan
  // kamera three = -x saat memandang +z, makanya x0 = -a.
  const [a, b, c] = norm([sx * tanH(fov, aspect), sy * tanV(fov), 1]);
  const bc = Math.hypot(b, c);
  const th = Math.asin(clamp(w[1] / bc, -1, 1)) - Math.atan2(b, c);
  const x0 = -a, z0 = -b * Math.sin(th) + c * Math.cos(th);
  const psi = yawOf(w) - Math.atan2(x0, z0);
  const f = [Math.sin(psi) * Math.cos(th), Math.sin(th), Math.cos(psi) * Math.cos(th)];
  return add(C, f);
}

/** Proyeksi titik dunia ke layar: { x, y } -1..1 dan `z` kedalaman (meter). */
export function project(cam, P, aspect = ASPECT) {
  const f = norm(sub(cam.target, cam.position));
  const r = norm(cross(f, [0, 1, 0]));
  const u = cross(r, f);
  const d = sub(P, cam.position);
  const z = dot(d, f);
  return {
    x: dot(d, r) / (z * tanH(cam.fov, aspect)),
    y: dot(d, u) / (z * tanV(cam.fov)),
    z,
  };
}

// ------------------------------------------------------------------ gerak

// Goyang tangan: dua oktaf vnoise per sumbu. Amplitudo bawaan 4 mm dan 0.12
// derajat: cukup untuk terasa dipegang orang, tidak cukup untuk terbaca
// sebagai gempa. Frekuensi di bawah 1 Hz, karena napas dan berat badan
// operator kamera memang selambat itu.
function shakeN(t, seed, k) {
  const o = seed * 37.13 + k * 101.7;
  return (vnoise(t * 0.7 + o) - 0.5) * 1.4 + (vnoise(t * 1.9 + o + 13.1) - 0.5) * 0.6;
}

function handheld(cam, t, seed, amp = 1) {
  const a = 0.004 * amp, rot = 0.12 * D * amp;
  const p = add(cam.position, [shakeN(t, seed, 0) * a, shakeN(t, seed, 1) * a, shakeN(t, seed, 2) * a]);
  // Rotasi lewat menggeser target tegak lurus arah pandang, sebanding jarak.
  const f = sub(cam.target, cam.position);
  const dist = len(f);
  const r = norm(cross(f, [0, 1, 0]));
  const u = norm(cross(r, f));
  const tg = add(add(cam.target, mul(r, shakeN(t, seed, 3) * rot * dist)), mul(u, shakeN(t, seed, 4) * rot * dist));
  return { ...cam, position: p, target: add(tg, sub(p, cam.position)) };
}

// Gerak per potongan, dalam meter per detik supaya potongan panjang tidak
// melaju lebih cepat dari potongan pendek. Kecepatannya kecil: referensi
// mendorong kamera sekitar 5 sampai 10 cm selama 3 detik.
const MOVES = {
  hold: () => [0, 0, 0],
  push: (u, ax, rate) => mul(ax.fwd, rate * u),
  pull: (u, ax, rate) => mul(ax.fwd, -rate * u),
  truck: (u, ax, rate) => mul(ax.right, rate * u),
  rise: (u, ax, rate) => [0, rate * u, 0],
  descend: (u, ax, rate) => [0, -rate * u, 0],
};

function move(cam, kind, u, rate, keepTarget) {
  if (!kind || kind === 'hold') return cam;
  const f = norm(flat(sub(cam.target, cam.position)));
  const right = norm(cross(f, [0, 1, 0]));
  const fwd3 = norm(sub(cam.target, cam.position));
  const fn = MOVES[kind];
  if (!fn) throw new Error(`camera.js: gerak "${kind}" tidak ada. Pilihan: ${Object.keys(MOVES).join(', ')}`);
  const d = fn(u, { fwd: fwd3, right }, rate);
  // Truck menggeser target separuhnya saja: latar bergeser lebih jauh dari
  // subjek, dan itu yang terbaca sebagai paralaks, bukan sekadar geser gambar.
  const kt = keepTarget ?? (kind === 'truck' ? 0.5 : kind === 'push' || kind === 'pull' ? 0 : 0.3);
  return { ...cam, position: add(cam.position, d), target: add(cam.target, mul(d, 1 - kt)) };
}

// ------------------------------------------------------------------ shot

// Tiap shot menerima ctx = { S: [subjek...], o: opts, u: detik sejak potong,
// dur } dan mengembalikan kamera dasar tanpa goyang. Semua angka bawaan
// berasal dari bedah referensi.
//
// opts umum yang dipahami hampir semua shot:
//   mm      focal length (lihat lens())
//   angle   derajat dari arah hadap subjek utama; 0 = tepat di depan wajah,
//           positif = kamera di kiri tokoh (kanan layar). Bawaan 3/4.
//   side    +1 / -1, cara singkat membalik angle
//   dist    jarak horizontal kamera ke subjek (menimpa hitungan framing)
//   height  tinggi kamera dari lantai subjek
//   sx, sy  letak titik acuan di layar (-1..1)
//   move    hold | push | pull | truck | rise | descend
//   rate    kecepatan gerak (m/s)
//   shake   pengali goyang tangan (0 = mati, 1 = bawaan)
//   follow  'pan': kamera diam, cuma menoleh mengikuti tokoh yang berjalan
//           (bawaan: kamera ikut berjalan). panAt 'end' = posisi kamera
//           diambil dari akhir potongan, bukan awal.
//   avoid   false untuk mematikan penghindaran okluder otomatis
//   ignore  nama subjek yang tidak dicek tabrakan (mis. si pemilik POV)
const SHOTS = {
  // Pembuka. Satu kali saja, dari tinggi, lensa lebar, rombongan kecil di
  // bawah tengah frame. Bawaannya turun pelan seperti di naskah EP01.
  wide_high: {
    move: 'descend', rate: 0.12, mm: 24, focusPart: 'chest',
    base({ S, o }) {
      const c = centroid(S);
      const yaw = o.yaw !== undefined ? o.yaw * D : S[0].ry + (o.angle ?? 20) * D * (o.side ?? 1);
      const dist = o.dist ?? 10;
      const C = [c[0] + Math.sin(yaw) * dist, c[1] + (o.height ?? 3.6), c[2] + Math.cos(yaw) * dist];
      const P = [c[0], c[1] + S[0].h * 0.5, c[2]];
      return { position: C, target: aim(C, P, o.sx ?? 0, o.sy ?? -0.28, lens(o.mm ?? 24)), focusPoint: P };
    },
  },

  // Setinggi dada, kurang lebih seluruh badan. Kepalanya besar, jadi di
  // referensi "medium" justru memperlihatkan tokoh dari kepala sampai kaki
  // dengan kepala sekitar seperempat tinggi frame. Kamera sedikit menengadah
  // ke wajah, jadi tokoh terasa sejajar penonton, bukan dilihat dari atas.
  medium: {
    move: 'push', rate: 0.03, mm: 28,
    base({ S, o }) {
      const A = S[0], fov = lens(o.mm ?? 28);
      const yaw = A.ry + (o.angle ?? 28) * D * (o.side ?? 1);
      const dist = o.dist ?? distFor((o.frame ?? 1.3) * A.h, fov);
      const C = add([A.x, A.y + (o.height ?? A.h * ANATOMY.chest - A.drop), A.z], mul(dirYaw(yaw), dist));
      return single(C, A, fov, o, 0.26);
    },
  },

  // Wajah dan bahu, kepala sekitar 40 persen tinggi frame. Lensa 35 mm dari
  // 1.6 m: cukup dekat untuk terasa intim, cukup jauh supaya wajah chibi
  // tidak menggembung.
  close: {
    move: 'push', rate: 0.015, mm: 35,
    base({ S, o }) {
      const A = S[0], fov = lens(o.mm ?? 35);
      const yaw = A.ry + (o.angle ?? 30) * D * (o.side ?? 1);
      const dist = o.dist ?? distFor((o.frame ?? 0.88) * A.h, fov);
      const C = add([A.x, A.y + (o.height ?? A.h * 0.75 - A.drop), A.z], mul(dirYaw(yaw), dist));
      return single(C, A, fov, o, 0.22);
    },
  },

  // Bahu di depan: S[0] dekat kamera, kabur, terpotong di tepi; S[1] tajam.
  // Kamera di belakang kepala S[0] (bukan bahu, karena kepala chibi lebih
  // lebar dari bahunya), setinggi mata. Jarak ke samping dicari sekecil
  // mungkin asal kepala S[0] tidak menutup wajah S[1]: kurang dari itu dia
  // menutupi lawan bicara, lebih dari itu dia hilang dari frame dan shotnya
  // jadi single biasa.
  ots: {
    move: 'truck', rate: 0.02, mm: 40,
    base({ S, o }) {
      const [A, B] = S;
      if (!B) throw new Error('camera.js: ots butuh dua subjek [depan, tajam]');
      const fov = lens(o.mm ?? 40);
      const ax = norm(flat(sub([B.x, 0, B.z], [A.x, 0, A.z])));
      // side +1 = kamera di sisi kanan A (dilihat dari belakang A), jadi A
      // muncul di kiri layar dan B di kanan.
      const right = cross(ax, [0, 1, 0]);
      const side = o.side ?? 1;
      const P = bodyPoint(B, 'eye');
      const sy = o.sy ?? 0.24;
      // Geser ke samping sedikit demi sedikit sampai garis pandang ke mata B
      // lewat di luar kepala A (plus 6 cm). Ambil yang
      // pertama lolos: makin kecil geserannya, makin besar kepala A di tepi.
      const F = bodyPoint(B, 'eye', 0.2);
      let best = null;
      for (let off = 0.2; off <= 1.41; off += 0.04) {
        const C = add(add([A.x, A.y + (o.height ?? A.h * 0.8 - A.drop), A.z], mul(ax, -(o.back ?? 0.5))), mul(right, side * (o.off ?? off)));
        const probe = { position: C, target: aim(C, P, 0, sy, fov), fov };
        const sx = o.sx ?? -Math.sign(project(probe, bodyPoint(A, 'face')).x || side) * 0.25;
        best = { position: C, target: aim(C, P, sx, sy, fov), fov };
        if (o.off !== undefined || segToAxis(C, F, A.x, A.z).d >= A.h * HEAD_R + 0.06) break;
      }
      return { ...best, focusPoint: bodyPoint(B, 'eye', 0.22) };
    },
  },

  // Yang berkuasa: kamera di pinggang, menengadah, lensa lebar. Wajah tinggi
  // di frame, badan membesar ke arah kamera.
  low_hero: {
    move: 'push', rate: 0.025, mm: 24,
    base({ S, o }) {
      const A = S[0], fov = lens(o.mm ?? 24);
      const yaw = A.ry + (o.angle ?? 22) * D * (o.side ?? 1);
      const dist = o.dist ?? 1.45;
      const C = add([A.x, A.y + (o.height ?? A.h * 0.36 - A.drop * 0.6), A.z], mul(dirYaw(yaw), dist));
      return single(C, A, fov, o, 0.36, bodyPoint(A, 'chest', 0.2));
    },
  },

  // Insert di tanah: sepatu, barang jatuh. Dua gaya: 'low' kamera 12 cm dari
  // tanah memandang mendatar, 'top' hampir tegak lurus ke bawah. Jaraknya
  // dekat (kurang dari 1 m), jadi walau lensanya normal fokusnya tipis sekali
  // dan lantai di belakang langsung kabur.
  insert_floor: {
    move: 'truck', rate: 0.015, mm: 30, shake: 0.6,
    base({ S, o }) {
      const A = S[0];
      const fov = lens(o.mm ?? (o.mode === 'top' ? 40 : 30));
      // Dari atas, titiknya digeser ke depan kaki supaya kamera tidak berdiri
      // di dalam badan tokoh (kepala chibi melebar sampai 0.3 m dari sumbu).
      const P = o.point ?? (A ? bodyPoint(A, 'feet', o.mode === 'top' ? 0.28 : 0.08) : [0, 0, 0]);
      const yaw = A ? A.ry + (o.angle ?? 35) * D * (o.side ?? 1) : (o.yaw ?? 0) * D;
      if (o.mode === 'top') {
        // Tegak lurus persis membuat lookAt kehilangan arah atas, jadi kamera
        // dimiringkan sedikit (sekitar 78 derajat ke bawah).
        const C = add(P, add(mul(dirYaw(yaw), o.dist ?? 0.3), [0, o.height ?? 0.95, 0]));
        return { position: C, target: aim(C, P, o.sx ?? 0, o.sy ?? 0.1, fov), fov, focusPoint: P };
      }
      const C = add([P[0], (A ? A.y : P[1]) + (o.height ?? 0.12), P[2]], mul(dirYaw(yaw), o.dist ?? 1.05));
      return { position: C, target: aim(C, P, o.sx ?? 0, o.sy ?? -0.12, fov), fov, focusPoint: P };
    },
  },

  // Dua orang dalam satu frame. Frame tegak sempit, jadi jaraknya dihitung
  // dari lebar, bukan tinggi. Sisi kamera dipilih yang melihat wajah mereka.
  two_shot: {
    move: 'truck', rate: 0.03, mm: 28,
    base({ S, o }) {
      const [A, B] = S;
      if (!B) throw new Error('camera.js: two_shot butuh dua subjek');
      const fov = lens(o.mm ?? 28);
      const M = [(A.x + B.x) / 2, (A.y + B.y) / 2, (A.z + B.z) / 2];
      const ax = flat(sub([B.x, 0, B.z], [A.x, 0, A.z]));
      const sep = len(ax);
      let n = norm(cross([0, 1, 0], ax));
      const faces = add(fwdOf(A), fwdOf(B));
      if (dot(n, faces) < 0) n = mul(n, -1);
      if (o.side) n = mul(n, o.side);
      const yaw = yawOf(n) + (o.angle ?? 12) * D;
      const width = sep + (o.pad ?? 1.1);
      const dist = o.dist ?? Math.max(width / (2 * tanH(fov)), distFor(1.15 * A.h, fov));
      const C = add([M[0], M[1] + (o.height ?? A.h * 0.66 - Math.min(A.drop, B.drop)), M[2]], mul(dirYaw(yaw), dist));
      const P = [M[0], M[1] + A.h * ANATOMY.eye - (A.drop + B.drop) / 2, M[2]];
      return { position: C, target: aim(C, P, o.sx ?? 0, o.sy ?? 0.22, fov), focusPoint: add(P, [0, -0.3, 0]) };
    },
  },

  // Dari mata S[0] ke S[1] (atau ke titik opts.look). Kamera sedikit di depan
  // wajah supaya kepala sendiri tidak ikut terlihat; goyangnya lebih besar
  // karena ini "kepala orang", bukan tripod.
  pov: {
    move: 'hold', mm: 22, shake: 2.5, selfIgnore: true,
    base({ S, o }) {
      const A = S[0], fov = lens(o.mm ?? 22);
      const B = S[1];
      const L = o.look ?? (B ? bodyPoint(B, 'eye') : bodyPoint(A, 'eye', 5));
      const ax = norm(flat(sub(L, [A.x, 0, A.z])));
      const C = add(bodyPoint(A, 'eye'), mul(ax, o.ahead ?? 0.36));
      return { position: C, target: aim(C, L, o.sx ?? 0, o.sy ?? 0.3, fov), focusPoint: L };
    },
  },

  // Penutup: mulai dari jarak sedang setinggi dada, naik dan menengadah ke
  // langit. Ini satu-satunya shot yang geraknya besar, sesuai naskah.
  crane_up: {
    // Penghindaran dimatikan: shot ini berakhir di langit, dan memutarnya
    // demi tiang yang lewat di bawah frame cuma merusak arah naiknya.
    move: 'hold', mm: 26, shake: 0.5, focusPart: 'chest', avoid: false,
    base({ S, o, u, dur }) {
      const c = centroid(S);
      const p = ss(clamp(u / Math.max(0.1, dur - (o.settle ?? 0.6))));
      const yaw = o.yaw !== undefined ? o.yaw * D : S[0].ry + (o.angle ?? 20) * D * (o.side ?? 1);
      const dist = (o.dist ?? 5.5) + p * (o.back ?? 1.5);
      const C = [c[0] + Math.sin(yaw) * dist, c[1] + lerp(o.height ?? 1.2, o.top ?? 5.5, p), c[2] + Math.cos(yaw) * dist];
      const P = [c[0], c[1] + lerp(S[0].h * 0.6, o.sky ?? 12, p), c[2]];
      return { position: C, target: aim(C, P, 0, lerp(o.sy ?? 0.1, 0, p), lens(o.mm ?? 26)), focusPoint: [c[0], c[1] + 1, c[2]] };
    },
  },
};

// Kamera bebas: opts.from / opts.to = { pos, target, mm }. Untuk sudut yang
// sudah ditentukan tangan, mis. titik pandang rooftop.
SHOTS.free = {
  move: 'hold', mm: 28, avoid: false,
  base({ S, o, u, dur }) {
    const a = o.from ?? { pos: o.pos, target: o.target }, b = o.to ?? a, p = ss(clamp(u / Math.max(0.1, dur)));
    const mix = (x, y) => x.map((v, i) => lerp(v, y[i], p)), C = mix(a.pos, b.pos ?? a.pos), T = mix(a.target, b.target ?? a.target);
    return { position: C, target: T, fov: lens(lerp(a.mm ?? o.mm ?? 28, b.mm ?? a.mm ?? o.mm ?? 28, p)), focusPoint: S[0] ? bodyPoint(S[0], 'eye', 0.15) : o.focusAt ?? T };
  },
};

export const SHOT_TYPES = Object.keys(SHOTS);

// Framing satu tokoh: mata di `sy`, dan kalau sx tidak diberi, tokoh digeser
// sedikit berlawanan dengan arah pandangnya supaya ada ruang di depan wajah
// (lead room). Tokoh yang menatap ke tepi frame terasa terjepit.
function single(C, A, fov, o, sy, focusPoint) {
  const P = bodyPoint(A, 'eye');
  let sx = o.sx;
  if (sx === undefined) {
    const probe = { position: C, target: aim(C, P, 0, o.sy ?? sy, fov), fov };
    const ahead = project(probe, bodyPoint(A, 'eye', 1.0)).x;
    sx = Math.abs(ahead) < 0.05 ? 0 : -Math.sign(ahead) * (o.lead ?? 0.12);
  }
  return { position: C, target: aim(C, P, sx, o.sy ?? sy, fov), focusPoint: focusPoint ?? bodyPoint(A, 'eye', 0.22) };
}

function centroid(S) {
  const n = S.length || 1;
  return S.reduce((a, s) => [a[0] + s.x / n, a[1] + s.y / n, a[2] + s.z / n], [0, 0, 0]);
}

// ------------------------------------------------------------------ okluder

/** Jarak terdekat ruas p0-p1 ke garis tegak (x, z) di bidang datar, plus parameter u. */
function segToAxis(p0, p1, x, z) {
  const dx = p1[0] - p0[0], dz = p1[2] - p0[2];
  const L2 = dx * dx + dz * dz || 1e-9;
  const u = clamp(((x - p0[0]) * dx + (z - p0[2]) * dz) / L2);
  return { d: Math.hypot(p0[0] + dx * u - x, p0[2] + dz * u - z), u };
}

/** Ruas p0-p1 menembus kotak? Uji slab 3D sederhana. */
function segHitsBox(p0, p1, o, pad = 0) {
  const lo = [o.box[0] - pad, o.y0 ?? 0, o.box[1] - pad], hi = [o.box[2] + pad, o.y1, o.box[3] + pad];
  let t0 = 0, t1 = 1;
  for (let i = 0; i < 3; i++) {
    const d = p1[i] - p0[i];
    if (Math.abs(d) < 1e-9) { if (p0[i] < lo[i] || p0[i] > hi[i]) return false; continue; }
    let a = (lo[i] - p0[i]) / d, b = (hi[i] - p0[i]) / d;
    if (a > b) [a, b] = [b, a];
    t0 = Math.max(t0, a); t1 = Math.min(t1, b);
    if (t0 > t1) return false;
  }
  return true;
}

function boxDist(p, o) {
  const dx = Math.max(o.box[0] - p[0], 0, p[0] - o.box[2]);
  const dz = Math.max(o.box[1] - p[2], 0, p[2] - o.box[3]);
  const dy = Math.max((o.y0 ?? 0) - p[1], 0, p[1] - o.y1);
  return Math.hypot(dx, dy, dz);
}

/**
 * Cek satu kamera. Mengembalikan daftar masalah { kind, msg, severity }.
 *   inside    kamera di dalam badan tokoh atau benda
 *   block     benda/tokoh lain memotong garis pandang ke wajah subjek
 *   near      benda kurang dari `near` meter di depan lensa (tiang memenuhi frame)
 *   crop      kepala subjek utama terpotong tepi atas, atau mata keluar frame
 *   back      subjek utama membelakangi kamera
 *   compose   OTS: kepala yang di depan tidak di tepi frame
 *   tangent   tiang tegak tepat di belakang kepala
 *   fore      tiang di antara kamera dan subjek, masuk frame
 */
export function checkCamera(cam, S, occluders = [], opt = {}) {
  const out = [];
  const C = cam.position;
  const ignore = new Set(opt.ignore || []);
  const near = opt.near ?? 0.9;
  const fwd = norm(sub(cam.target, C));
  const hHalf = Math.atan(tanH(cam.fov)) + 6 * D;

  // Tabrakan dengan badan tokoh. Silinder r + 10 cm, sampai 10 cm di atas kepala.
  for (const s of S.concat(opt.others || [])) {
    if (ignore.has(s.name)) continue;
    // Jarak aman 0.25 m dari badan, bukan cuma jari-jari: tangan yang
    // menunjuk atau bersedekap menjulur sampai 0.55 m dari sumbu.
    const d = Math.hypot(C[0] - s.x, C[2] - s.z);
    if (d < s.r + 0.25 && C[1] < s.y + s.h + 0.1) out.push({ kind: 'inside', severity: 2, msg: `kamera di dalam badan ${s.name || 'tokoh'} (${d.toFixed(2)} m dari sumbu)` });
  }

  // Wajah yang harus terlihat: subjek utama, atau semua subjek untuk shot
  // kelompok. OTS cuma wajah yang tajam (S[1]).
  const faces = opt.faces ?? [S[0]];
  for (const o of occluders) {
    if (o.box) {
      if (boxDist(C, o) < 0.05) out.push({ kind: 'inside', severity: 2, msg: `kamera di dalam ${o.name || 'benda'}` });
      else {
        const dd = boxDist(C, o);
        const cx = (o.box[0] + o.box[2]) / 2, cz = (o.box[1] + o.box[3]) / 2;
        const ang = Math.acos(clamp(dot(norm(flat(sub([cx, 0, cz], C))), norm(flat(fwd))), -1, 1));
        if (dd < near * 0.8 && ang < hHalf) out.push({ kind: 'near', severity: 1, msg: `${o.name || 'benda'} ${dd.toFixed(2)} m di depan lensa` });
      }
      for (const s of faces) {
        if (segHitsBox(C, bodyPoint(s, 'eye', 0.2), o, 0.02)) out.push({ kind: 'block', severity: 2, msg: `${o.name || 'benda'} menutup wajah ${s.name || 'tokoh'}` });
      }
      continue;
    }
    // Silinder tegak (tiang, batang pohon).
    const dAx = Math.hypot(C[0] - o.x, C[2] - o.z);
    const inSpan = C[1] >= (o.y0 ?? 0) - 0.1 && C[1] <= o.y1 + 0.1;
    if (inSpan && dAx < o.r + 0.12) out.push({ kind: 'inside', severity: 2, msg: `kamera di dalam ${o.name || 'tiang'}` });
    else {
      const ang = Math.acos(clamp(dot(norm(flat(sub([o.x, 0, o.z], C))), norm(flat(fwd))), -1, 1));
      if (dAx < near && ang < hHalf) out.push({ kind: 'near', severity: 1, msg: `${o.name || 'tiang'} ${dAx.toFixed(2)} m di depan lensa` });
    }
    for (const s of faces) {
      const F = bodyPoint(s, 'eye', 0.2);
      const { d, u } = segToAxis(C, F, o.x, o.z);
      const yAt = lerp(C[1], F[1], u);
      if (d < o.r + 0.06 && u > 0.02 && u < 0.98 && yAt >= (o.y0 ?? 0) && yAt <= o.y1) {
        out.push({ kind: 'block', severity: 2, msg: `${o.name || 'tiang'} menutup wajah ${s.name || 'tokoh'}` });
      }
    }
  }

  // Shot lebar (pembuka, crane) tidak dicek kerapiannya: tokohnya kecil, dan
  // tiang atau gerobak di depan justru bagian dari memperlihatkan tempat.
  const clutter = !opt.skipClutter;

  // Tiang yang tumbuh dari kepala: silinder di belakang wajah yang di layar
  // lewat di dalam atau tepat di atas kepala. Tidak menutup apa-apa, tapi
  // garis tegak yang menembus kepala langsung menarik mata penonton ke sana.
  // Dicek di beberapa ketinggian, karena kamera yang menengadah membuat garis
  // tegak miring ke tengah: di tinggi mata tiangnya jauh dari kepala, di atas
  // kepala tiangnya pas di ubun-ubun.
  for (const s of clutter ? faces : []) {
    const hc = bodyPoint(s, 'face');
    const ph = project(cam, hc);
    if (ph.z <= 0) continue;
    const rx = s.h * HEAD_R / (ph.z * tanH(cam.fov)), ry = s.h * HEAD_R / (ph.z * tanV(cam.fov));
    for (const o of occluders) {
      if (o.box) {
        // Benda kecil (balon, lampu, papan) di belakang kepala juga terbaca
        // sebagai topi. Yang dicek cuma pusatnya.
        const sz = Math.max(o.box[2] - o.box[0], o.box[3] - o.box[1], o.y1 - (o.y0 ?? 0));
        if (sz > 1.0) continue;
        const po = project(cam, [(o.box[0] + o.box[2]) / 2, ((o.y0 ?? 0) + o.y1) / 2, (o.box[1] + o.box[3]) / 2]);
        if (po.z > ph.z + 0.3 && po.z < ph.z + 6 && Math.abs(po.x - ph.x) < rx + 0.04 && po.y > ph.y + ry * 0.5 && po.y < ph.y + ry * 2.4) {
          out.push({ kind: 'tangent', severity: 1, msg: `${o.name || 'benda'} menempel di kepala ${s.name || 'tokoh'}` });
        }
        continue;
      }
      for (let k = -2; k <= 6; k++) {
        const y = hc[1] + k * 0.15;
        if (y < (o.y0 ?? 0) || y > o.y1) continue;
        const po = project(cam, [o.x, y, o.z]);
        if (po.z <= ph.z + 0.3 || po.z > ph.z + 30) continue;
        if (Math.abs(po.x - ph.x) < rx * 1.15 + 0.04 && po.y > ph.y - ry && po.y < ph.y + ry * 2.2) {
          out.push({ kind: 'tangent', severity: 1, msg: `${o.name || 'tiang'} tegak di belakang kepala ${s.name || 'tokoh'}` });
          break;
        }
      }
    }
  }

  // Tiang di depan subjek yang masuk frame. Tidak menutup wajah, tapi garis
  // tegak tebal di latar depan memotong frame jadi dua; ini keluhan utama
  // soal kamera lama. Cuma dicatat ringan, solver yang memutuskan.
  if (clutter && faces[0]) {
    const pf = project(cam, bodyPoint(faces[0], 'eye', 0.2));
    for (const o of occluders) {
      if (o.box) {
        // Benda besar (meja, gerobak, pot) di depan subjek yang mengisi lebih
        // dari seperlima lebar frame.
        const c = [(o.box[0] + o.box[2]) / 2, ((o.y0 ?? 0) + o.y1) / 2, (o.box[1] + o.box[3]) / 2];
        const pc = project(cam, c);
        if (pc.z < 0.2 || pc.z > pf.z - 0.3 || Math.abs(pc.x) > 1 || Math.abs(pc.y) > 1) continue;
        const w = Math.max(o.box[2] - o.box[0], o.box[3] - o.box[1], o.y1 - (o.y0 ?? 0));
        if (w / (pc.z * tanH(cam.fov)) > 0.4) out.push({ kind: 'fore', severity: 1, msg: `${o.name || 'benda'} besar di latar depan` });
        continue;
      }
      const po = project(cam, [o.x, Math.min(o.y1, cam.position[1]), o.z]);
      if (po.z > 0.2 && po.z < pf.z && Math.abs(po.x) < 1.0) out.push({ kind: 'fore', severity: 1, msg: `${o.name || 'tiang'} di latar depan` });
    }
  }

  // Tokoh lain yang berdiri di antara kamera dan wajah. Kepala chibi lebar
  // (0.29 m), jadi dipakai jari-jari kepala, bukan badan.
  for (const s of faces) {
    const F = bodyPoint(s, 'eye', 0.2);
    for (const q of S.concat(opt.others || [])) {
      if (q === s || q.name === s.name) continue;
      const { d, u } = segToAxis(C, F, q.x, q.z);
      const yAt = lerp(C[1], F[1], u);
      // Di bawah bahu dihitung selebar badan plus tangan (0.5 m), di atasnya
      // selebar kepala (0.29 m).
      const rr = yAt < q.y + q.h * 0.7 ? 0.5 : q.h * HEAD_R;
      if (u > 0.02 && u < 0.98 && d < rr && yAt < q.y + q.h) out.push({ kind: 'block', severity: 2, msg: `${q.name || 'tokoh'} menutup wajah ${s.name || 'tokoh'}` });
    }
  }

  // Framing subjek utama.
  if (!opt.skipFrame) {
    for (const s of faces) {
      const e = project(cam, bodyPoint(s, 'eye', 0.2));
      const top = project(cam, bodyPoint(s, 'top'));
      if (e.z <= 0 || Math.abs(e.x) > 0.95 || Math.abs(e.y) > 0.95) out.push({ kind: 'crop', severity: 2, msg: `mata ${s.name || 'tokoh'} di luar frame` });
      else if (top.y > 1.0 && !opt.allowCrop) out.push({ kind: 'crop', severity: 1, msg: `kepala ${s.name || 'tokoh'} terpotong atas (${top.y.toFixed(2)})` });
    }
    // OTS: kepala yang di depan harus kelihatan di tepi, bukan hilang dan
    // bukan di tengah menutupi lawan bicaranya.
    // Yang diukur tepi dalam kepala A (pusat dikurangi jari-jari sudutnya),
    // karena dari 0.5 m kepala chibi bisa selebar separuh frame walau
    // pusatnya sudah di luar layar.
    if (opt.fg) {
      const hc = bodyPoint(opt.fg, 'face');
      const pc = project(cam, hc);
      const th = Math.atan(Math.abs(pc.x) * tanH(cam.fov));
      const dist = len(sub(hc, cam.position));
      const inner = Math.tan(th - Math.asin(Math.min(1, (opt.fg.h * HEAD_R) / dist))) / tanH(cam.fov);
      if (inner < -0.1 || inner > 0.8) out.push({ kind: 'compose', severity: 1, msg: `kepala ${opt.fg.name || 'depan'} tidak di tepi frame (tepi dalam ${inner.toFixed(2)})` });
    }
    for (const s of faces) {
      const toCam = norm(flat(sub(C, [s.x, 0, s.z])));
      const facing = Math.acos(clamp(dot(toCam, fwdOf(s)), -1, 1)) / D;
      if (facing > (opt.maxTurn ?? 100) && !opt.allowBack) out.push({ kind: 'back', severity: 1, msg: `${s.name || 'tokoh'} membelakangi kamera (${facing.toFixed(0)} derajat)` });
    }
  }
  return out;
}

// ------------------------------------------------------------------ potongan

/** Penulis potongan yang ringkas: cut(3.9, 'ots', ['endang', 'jaya'], { side: -1 }). */
export const cut = (at, shot, subjects = [], opts = {}) => ({ at, shot, subjects, opts });

/** Indeks potongan yang berlaku pada detik t. Potong keras: tidak ada blend. */
export function cutIndex(cuts, t) {
  let i = 0;
  for (let k = 0; k < cuts.length; k++) if (t >= cuts[k].at) i = k; else break;
  return i;
}

function resolveSubjects(c, world, t) {
  return (c.subjects || []).map((s) => {
    if (typeof s === 'string') {
      const v = world.subjects?.[s];
      if (!v) throw new Error(`camera.js: subjek "${s}" tidak ada di world.subjects`);
      return { ...subjectAt(v, t), name: s };
    }
    return subjectAt(s, t);
  });
}

function faceListFor(type, S) {
  if (type === 'ots' || type === 'pov') return S.slice(1, 2);
  if (type === 'two_shot' || type === 'wide_high') return S;
  if (type === 'insert_floor' || type === 'free') return [];
  return S.slice(0, 1);
}

/**
 * Kamera dasar (tanpa goyang) untuk satu potongan pada detik lokal u, sudah
 * diputar `yaw` radian mengelilingi titik fokus kalau penghindaran okluder
 * memintanya.
 *
 * opts.follow = 'pan': posisi kamera dikunci di posisi awal potongan, dan
 * kamera cuma menoleh mengikuti tokoh yang berjalan. Tanpa ini kamera ikut
 * berjalan di samping tokoh (tracking), yang di gang sempit berarti ikut
 * menabrak tiang dan papan yang dilewati tokohnya.
 */
function baseCam(c, world, t, u, dur, yaw = 0) {
  const def = SHOTS[c.shot];
  if (!def) throw new Error(`camera.js: shot "${c.shot}" tidak ada. Pilihan: ${SHOT_TYPES.join(', ')}`);
  const o = c.opts || {};
  const S = resolveSubjects(c, world, t);
  const spin = (cam) => (yaw ? { ...cam, position: orbitY(cam.position, cam.focusPoint, yaw), target: orbitY(cam.target, cam.focusPoint, yaw) } : cam);
  let cam;
  if (o.follow === 'pan') {
    // panAt 'end': posisi dihitung dari keadaan di akhir potongan, jadi
    // tokoh berjalan masuk ke framing yang sudah jadi dan berhenti di sana.
    const t0 = o.panAt === 'end' ? t - u + dur : t - u;
    const cam0 = spin(def.base({ S: resolveSubjects(c, world, t0), o, u: t0 - (t - u), dur }));
    const fov0 = cam0.fov ?? lens(o.mm ?? def.mm ?? 35);
    const loc = project({ ...cam0, fov: fov0 }, cam0.focusPoint);
    const now = def.base({ S, o, u, dur });
    cam = { ...cam0, fov: fov0, target: aim(cam0.position, now.focusPoint, loc.x, loc.y, fov0), focusPoint: now.focusPoint };
  } else {
    // Arah hadap tokoh dikunci di awal potongan. Posisinya boleh ikut (tokoh
    // berjalan, kamera ikut), tapi kalau tokoh berbalik di tengah potongan
    // kamera jangan ikut berputar mengelilinginya: yang terlihat harusnya
    // tokoh yang menoleh, bukan dunia yang berputar.
    const S0 = resolveSubjects(c, world, t - u);
    const Sp = S.map((s, i) => ({ ...s, ry: S0[i] ? S0[i].ry : s.ry }));
    cam = spin(def.base({ S: Sp, o, u, dur }));
  }
  cam.fov = cam.fov ?? lens(o.mm ?? def.mm ?? 35);
  cam = move(cam, o.move ?? def.move, u, o.rate ?? def.rate ?? 0.03, o.keepTarget);
  return { cam, S, def };
}

// Penghindaran okluder: kalau di awal, tengah, atau akhir potongan ada tiang
// menutup wajah atau kamera menabrak sesuatu, seluruh potongan diputar
// mengelilingi titik fokus beberapa derajat, kiri-kanan bergantian, sampai
// bersih. Hasilnya disimpan per objek potongan supaya tidak dihitung ulang
// tiap frame; karena isinya fungsi murni dari potongan itu, determinisme tetap.
const SOLVED = new WeakMap();
const TRY_DEG = [0, 6, -6, 12, -12, 18, -18, 26, -26, 35, -35, 45, -45];

function issuesFor(c, world, t, u, dur, extraYaw = 0) {
  const { cam: cc, S, def } = baseCam(c, world, t, u, dur, extraYaw);
  const o = c.opts || {};
  const ignore = [...(o.ignore || [])];
  if (def.selfIgnore && S[0]) ignore.push(S[0].name);
  // Subjek lain di dunia ikut dicek sebagai penghalang. Fungsi subjek boleh
  // mengembalikan null kalau tokohnya sedang tidak ada (sudah pergi naik bus).
  const others = Object.keys(world.subjects || {})
    .filter((n) => !S.some((s) => s.name === n))
    .map((n) => {
      const v = world.subjects[n];
      const r = typeof v === 'function' ? v(t) : v;
      return r ? { ...subjectAt(r, t), name: n } : null;
    })
    .filter(Boolean);
  return checkCamera(cc, S, world.occluders || [], {
    ignore,
    others,
    faces: o.faces ? S.filter((s) => o.faces.includes(s.name)) : faceListFor(c.shot, S),
    allowCrop: o.allowCrop ?? (c.shot === 'close' || c.shot === 'ots' || c.shot === 'low_hero'),
    allowBack: o.allowBack ?? c.shot === 'insert_floor',
    // Shot satu tokoh harus memperlihatkan wajah: lewat 75 derajat yang
    // terlihat tinggal pipi dan telinga.
    maxTurn: o.maxTurn ?? (['medium', 'close', 'low_hero'].includes(c.shot) ? 75 : c.shot === 'two_shot' ? 95 : 100),
    fg: c.shot === 'ots' ? S[0] : null,
    skipFrame: c.shot === 'insert_floor' || c.shot === 'crane_up' || c.shot === 'free',
    skipClutter: c.shot === 'free' || c.shot === 'wide_high' || c.shot === 'crane_up',
  });
}

function solveYaw(c, world, at, dur) {
  if (SOLVED.has(c)) return SOLVED.get(c);
  let best = 0;
  if (((c.opts || {}).avoid ?? SHOTS[c.shot]?.avoid) !== false) {
    const samples = [0, dur * 0.5, Math.max(0, dur - 0.05)];
    // Bobot: menabrak atau menutup wajah paling berat, tiang di belakang
    // kepala paling ringan (masih lebih baik daripada shot yang berputar jauh
    // dari rencana). Sedikit penalti per derajat supaya putaran kecil menang.
    const W = { inside: 10, block: 10, near: 4, compose: 4, back: 3, tangent: 2, fore: 1.5 };
    const bad = (yaw) => samples.reduce((n, u) => n + issuesFor(c, world, at + u, u, dur, yaw)
      .reduce((m, p) => m + (W[p.kind] || 0), 0), 0) + Math.abs(yaw) / D * 0.02;
    let bestN = Infinity;
    for (const deg of TRY_DEG) {
      const n = bad(deg * D);
      if (n < bestN) { bestN = n; best = deg * D; }
      if (n < 1) break;
    }
  }
  SOLVED.set(c, best);
  return best;
}

function cutSpan(cuts, i, dur) {
  const at = cuts[i].at;
  const end = i + 1 < cuts.length ? cuts[i + 1].at : (dur ?? at + 3);
  return { at, len: Math.max(0.01, end - at) };
}

/**
 * Fungsi utama: kamera pada detik t untuk daftar potongan.
 *
 * @param {Array} cuts [{ at, shot, subjects, opts }], urut naik menurut `at`.
 * @param {number} t detik film.
 * @param {object} world { subjects, occluders, dur }.
 * @returns {{position:number[], target:number[], fov:number, focus:number,
 *   shot:string, index:number, local:number, yawFix:number}}
 */
export function cameraAt(cuts, t, world = {}) {
  const i = cutIndex(cuts, t);
  const c = cuts[i];
  const { at, len: dur } = cutSpan(cuts, i, world.dur);
  const u = Math.max(0, t - at);
  const yawFix = solveYaw(c, world, at, dur);
  const { cam, def } = baseCam(c, world, t, u, dur, yawFix);
  let out = cam;
  const o = c.opts || {};
  const amp = o.shake ?? def.shake ?? 1;
  // Seed dari indeks potongan dan waktunya: dua potongan dengan shot sama
  // tidak goyang dengan pola yang sama.
  if (amp > 0) out = handheld(out, t, (o.seed ?? i * 7 + 3) + at * 0.13, amp);
  const fwd = norm(sub(out.target, out.position));
  const focus = Math.max(0.05, dot(sub(cam.focusPoint, out.position), fwd));
  return {
    position: out.position,
    target: out.target,
    fov: out.fov,
    focus,
    shot: c.shot,
    index: i,
    local: u,
    yawFix: yawFix / D,
  };
}

/** Satu shot lepas, tanpa daftar potongan. Berguna untuk halaman uji. */
export function shotAt(shot, subjects, t, opts = {}, world = {}) {
  const c = cut(0, shot, subjects, opts);
  return cameraAt([c], t, { ...world, dur: opts.dur ?? world.dur ?? 3 });
}

/** Pasang hasil cameraAt ke THREE.PerspectiveCamera. */
export function applyCamera(camera, cam) {
  camera.position.set(cam.position[0], cam.position[1], cam.position[2]);
  camera.up.set(0, 1, 0);
  if (camera.fov !== cam.fov) {
    camera.fov = cam.fov;
    camera.updateProjectionMatrix();
  }
  camera.lookAt(cam.target[0], cam.target[1], cam.target[2]);
  return camera;
}

/**
 * Periksa semua potongan: tabrakan dan framing di awal, tengah, dan akhir
 * tiap potongan (sesudah penghindaran otomatis), plus ritme.
 *   rhythm  potongan lebih pendek dari 1.2 s atau lebih panjang dari 4.5 s
 *   jump    dua potongan berurutan dengan shot dan subjek utama yang sama
 * Mengembalikan [{ index, at, shot, t, kind, severity, msg }].
 */
export function checkCuts(cuts, world = {}, opt = {}) {
  const dur = opt.dur ?? world.dur;
  const out = [];
  const minLen = opt.minLen ?? 1.2, maxLen = opt.maxLen ?? 4.5;
  for (let i = 0; i < cuts.length; i++) {
    const c = cuts[i];
    const { at, len: L } = cutSpan(cuts, i, dur);
    const yaw = solveYaw(c, world, at, L);
    const seen = new Set();
    for (const u of [0, L * 0.5, Math.max(0, L - 0.05)]) {
      for (const p of issuesFor(c, world, at + u, u, L, yaw)) {
        if (seen.has(p.msg)) continue;
        seen.add(p.msg);
        out.push({ index: i, at, shot: c.shot, t: +(at + u).toFixed(2), ...p });
      }
    }
    if (!(c.opts || {}).long && (L < minLen || L > maxLen)) {
      out.push({ index: i, at, shot: c.shot, t: at, kind: 'rhythm', severity: 0, msg: `panjang potongan ${L.toFixed(1)} s` });
    }
    const prev = cuts[i - 1];
    if (prev && prev.shot === c.shot && String(prev.subjects?.[0]) === String(c.subjects?.[0])) {
      out.push({ index: i, at, shot: c.shot, t: at, kind: 'jump', severity: 1, msg: `sama dengan potongan sebelumnya (${c.shot} ${c.subjects?.[0]}): jump cut` });
    }
  }
  return out;
}

/** Ringkasan ritme: jumlah potongan dan rata-rata panjangnya. */
export function cutStats(cuts, dur) {
  const lens = cuts.map((c, i) => cutSpan(cuts, i, dur).len);
  const avg = lens.reduce((a, b) => a + b, 0) / (lens.length || 1);
  return { count: cuts.length, avg, min: Math.min(...lens), max: Math.max(...lens) };
}
