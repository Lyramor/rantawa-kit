// roof.js: atap kos malam hari, dipakai dua bagian episode ini supaya tempat dan cahayanya sama persis.
//
//   ROOF            tinggi lantai atap (y, meter)
//   SEATS           { ucup, jaya }: [x, z, arah hadap derajat]. Ucup di kiri layar, Jaya di kanan
//   LAMP            letak lampu hangat yang menerangi muka mereka
//   NIGHT           sebar di adegan: { id, ...NIGHT, async build(s) {} }. Isinya world, mood, key, patch
//   nightWith(o)    NIGHT dengan tambalan suasana, mis. nightWith({ exposure: 1.1 })
//   setRoof(s)      pasang dua kursi dan untaian lampu. Panggil sekali di awal build
//   seat(a, who, clip)  dudukkan tokoh di kursinya, langsung dari sebelum detik 0
//   feetOf(who)     titik di depan kursi (y = ROOF), buat tatapan ke bawah atau naruh barang
//   SKY             titik tatap ke langit di belakang kamera
//   BEHIND          titik di langit belakang mereka, tempat kembang api yang kelihatan kamera
//   CAM             kamera jadi: two (berdua), wide, high, ucup(a), jaya(a). Sebar lalu timpa: { dur, ...CAM.two }
//   banana(o)       pisang sebiji, modelnya sudah pas buat genggaman. props/pisang.glb itu POHON
import * as THREE from 'three';
import { D, eye } from './shared.js';

export const ROOF = 8.6;
export const SEATS = { ucup: [-1.0, -7.3, 14], jaya: [-0.05, -7.3, -14] };
export const LAMP = [0.85, ROOF + 2.75, -5.75];
export const SKY = [-0.5, 12.5, 4], BEHIND = [-0.5, 24, -60];

// Lampu hangat dari kanan depan lawan cahaya kota biru dari belakang kiri. Isiannya sengaja kecil,
// biar batas terang dan teduh di muka tetap tegas dan langitnya cukup gelap buat kembang api.
const PATCH = {
  sun: { az: 215, el: 34, color: '#8FA4FF', power: 1.5, soft: 0.6 },
  hemi: { sky: '#7F88C8', ground: '#5E5478', power: 0.68 },
  fill: { color: '#B9B4E8', power: 0.35, fromCamera: true },
  key: { color: '#FFC98C', power: 28, soft: 0.14 },
  sky: { zenith: '#10143A', horizon: '#3B3C74', cloud: 0.25, cloudLit: '#454A80', cloudShade: '#20244F' },
  face: { color: '#FFDCC4', power: 0.55, floor: 0.3 },
  exposure: 1.1,
};
const deep = (a, b) => { const o = { ...a }; for (const k in b) o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) ? deep(a[k] ?? {}, b[k]) : b[k]; return o; };
export const nightWith = (o = {}) => ({ world: 'city', mood: 'malam', key: LAMP, patch: deep(PATCH, o) });
export const NIGHT = nightWith();

export const feetOf = (who, ahead = 0.4) => { const [x, z, deg] = SEATS[who]; return [x + Math.sin(deg * D) * ahead, ROOF, z + Math.cos(deg * D) * ahead]; };

const mat = (name, color, o) => { const m = new THREE.MeshStandardMaterial({ color, roughness: 0.8, ...o }); m.name = name; return m; };

/** Untaian lampu dari tiang ke tiang, kendor sedikit di tengah. */
function stringLights(g, a, b, sag, n) {
  const at = (k) => new THREE.Vector3(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k - sag * 4 * k * (1 - k), a[2] + (b[2] - a[2]) * k);
  const wire = mat('string_wire', '#2A2430'), socket = mat('string_socket', '#3A302C'), bulb = mat('glow_bulb_party', '#FFC873');
  g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({ length: 13 }, (_, i) => at(i / 12))), 48, 0.006, 5), wire));
  const ball = new THREE.SphereGeometry(0.034, 14, 10), cap = new THREE.CylinderGeometry(0.014, 0.018, 0.035, 8);
  for (let i = 0; i < n; i++) {
    const p = at((i + 0.5) / n), c = new THREE.Mesh(cap, socket), l = new THREE.Mesh(ball, bulb);
    c.position.set(p.x, p.y - 0.02, p.z); l.position.set(p.x, p.y - 0.062, p.z); l.scale.y = 1.2; g.add(c, l);
  }
}

export async function setRoof(s) {
  for (const k of ['ucup', 'jaya']) { const [x, z, deg] = SEATS[k]; await s.prop('props/kursi_plastik', [x, ROOF, z], deg * D); }
  const g = new THREE.Group(), wood = mat('string_pole', '#7A5236'), L = [-2.75, -8.5], R = [1.75, -8.5], top = ROOF + 2.55;
  for (const [x, z] of [L, R]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.034, 2.6, 10), wood); p.position.set(x, ROOF + 1.3, z); g.add(p); }
  stringLights(g, [L[0], top, L[1]], [R[0], top, R[1]], 0.22, 11);
  s.group.add(g); return g;
}

export function seat(a, who, clip = 'sit_idle') {
  const [x, z, deg] = SEATS[who];
  a.sit(-1, { pos: [x, ROOF + 0.34, z], ry: deg * D }, { snap: true, clip, floor: ROOF });
  return a;
}

export const CAM = {
  two: { eye: [-0.52, 9.6, -4.75], to: [-0.52, 9.6, -4.9], target: [-0.52, 9.5, -7.3], mm: 25, lead: 'jaya' },
  wide: { eye: [1.15, 9.75, -4.3], to: [0.95, 9.7, -4.45], target: [-0.55, 9.6, -7.3], mm: 23, lead: 'jaya' },
  high: { eye: [-0.52, 9.65, -4.6], target: [-0.52, 10.3, -7.3], mm: 22, lead: 'jaya', aperture: 0 },
  ucup: (a) => ({ eye: [-0.62, 9.68, -5.6], to: [-0.64, 9.68, -5.7], target: eye(a, -0.1), mm: 29, lead: 'ucup' }),
  jaya: (a) => ({ eye: [-0.42, 9.65, -5.65], to: [-0.4, 9.65, -5.75], target: eye(a, -0.1), mm: 29, lead: 'jaya' }),
};

/** Satu pisang utuh. Panjangnya sepanjang +Y (tangkai di atas), tengahnya di titik nol, melengkung ke +Z. */
export function banana({ length = 0.17 } = {}) {
  const g = new THREE.Group(), skin = mat('fruit_banana_peel', '#F2C23A', { roughness: 0.62 }), tip = mat('fruit_banana_tip', '#5B4326'), stem = mat('fruit_banana_stem', '#B9A03A');
  const arc = 1.45, R = length / arc, N = 26, S = 10, pos = [], idx = [];
  // Lengkung lingkaran, gemuk di tengah, penampangnya agak bersudut kayak pisang beneran.
  const spot = (k) => { const a = (k - 0.5) * arc; return [Math.sin(a) * R, (1 - Math.cos(a)) * R - 0.012, a]; };
  for (let i = 0; i <= N; i++) {
    const k = i / N, [y, z, a] = spot(k), r = 0.027 * Math.pow(Math.sin(Math.PI * (0.06 + 0.86 * k)), 0.5) * (k > 0.86 ? 1 - (k - 0.86) * 3.6 : 1);
    for (let j = 0; j < S; j++) { const q = j / S * Math.PI * 2, f = r * (1 + 0.05 * Math.cos(q * 5)), c = Math.cos(q) * f, d = Math.sin(q) * f; pos.push(c, y - d * Math.sin(a), z + d * Math.cos(a)); }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < S; j++) { const a = i * S + j, b = i * S + (j + 1) % S; idx.push(a, a + S, b, b, a + S, b + S); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx); geo.computeVertexNormals();
  g.add(new THREE.Mesh(geo, skin));
  const put = (k, h, r0, r1, m, out) => { const [y, z, a] = spot(k), c = new THREE.Mesh(new THREE.CylinderGeometry(r1, r0, h, 9), m); c.rotation.x = a; c.position.set(0, y + Math.cos(a) * out, z + Math.sin(a) * out); g.add(c); };
  put(1, 0.034, 0.0125, 0.008, stem, 0.012); put(1, 0.006, 0.0086, 0.0086, tip, 0.031); put(0, 0.008, 0.009, 0.013, tip, -0.001);
  g.name = 'banana'; return g;
}
