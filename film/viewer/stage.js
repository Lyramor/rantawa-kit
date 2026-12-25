// stage.js: panggung polos dan jalan darurat, dipakai kalau layout asli belum ada.
import * as THREE from 'three';
import { mulberry } from '/core/lib.js';

const mat = (name, color, rough = 0.9) => { const m = new THREE.MeshStandardMaterial({ color, roughness: rough }); m.name = name; return m; };
const box = (w, h, d, m, x, y, z) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y + h / 2, z); return o; };

/** Lantai studio besar satu warna. */
export function studio(color = '#D9C7A8') {
  const g = new THREE.Group(), f = new THREE.Mesh(new THREE.CircleGeometry(60, 64).rotateX(-Math.PI / 2), mat('paint_stage', color));
  g.add(f); return g;
}

/** Gang sementara: jalan, deret kotak rumah, gedung jauh, lampu. */
export function tempStreet({ gap = [-6.2, 6.2] } = {}) {
  const g = new THREE.Group(), r = mulberry(5), walls = ['#BFD8C2', '#EFC2A0', '#A9C6D3', '#F3E3C7'], lamps = [];
  g.add(box(140, 0.2, 140, mat('concrete', '#B9AFA3'), 0, -0.22, 0), box(62, 0.02, 3.2, mat('asphalt', '#6F6A6B'), 0, -0.02, 0));
  for (const s of [-1, 1]) for (let x = -29; x < 29; x += 4.4) {
    if (s < 0 && x > gap[0] - 4.4 && x < gap[1]) continue;
    const h = 3 + r() * 3.4, d = 6;
    g.add(box(4.1, h, d, mat('wall', walls[Math.floor(r() * 4)]), x + 2, 0, s * (1.9 + d / 2)), box(4.4, 0.25, d + 0.5, mat('roof', '#C4623F'), x + 2, h, s * (1.9 + d / 2)));
    g.add(box(0.9, 0.9, 0.06, mat('glow_window', '#FFD79A'), x + 1.4, 1.1, s * 1.9), box(0.8, 1.95, 0.06, mat('wood', '#9A6A42'), x + 2.9, 0, s * 1.9));
  }
  for (let x = -24; x <= 24; x += 12) {
    g.add(box(0.1, 4.2, 0.1, mat('metal_pole', '#6F6A6B'), x, 0, 1.75), box(0.5, 0.1, 0.18, mat('glow_lamp', '#FFD9A0'), x, 4.15, 1.5));
    lamps.push({ pos: new THREE.Vector3(x, 4.0, 1.5), color: new THREE.Color('#FFC98A'), power: 9 });
  }
  for (let i = 0; i < 90; i++) {
    const a = r() * 6.28, d = 75 + r() * 180, w = 14 + r() * 16, h = 40 + r() * 120;
    g.add(box(w, h, w * 0.8, mat(i % 3 ? 'glass_tower' : 'wall', i % 3 ? '#8FB0BF' : '#D9CDBB', i % 3 ? 0.2 : 0.8), Math.sin(a) * d, 0, -Math.abs(Math.cos(a) * d) * (r() < 0.75 ? 1 : -1)));
  }
  g.userData.lamps = lamps;
  return g;
}
