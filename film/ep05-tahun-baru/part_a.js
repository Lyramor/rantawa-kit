// part_a.js: paruh pertama episode 5. Kamar jam 8 malam, lalu atap kos sambil nunggu kembang api.
import * as THREE from 'three';
import { PhoneScreen } from './phone.js';
import { GRIPS, hold } from './engine/props.js';
import { D, len, line, eye, sound, barefoot, LINES } from './shared.js';
import { ROOF, NIGHT, nightWith, setRoof, seat, banana, CAM } from './roof.js';

const V = (x) => new THREE.Vector3(...x);
const clayMat = (name, color, o) => { const m = new THREE.MeshStandardMaterial({ color, roughness: 0.85, ...o }); m.name = name; return m; };

/** Di balik pintu kamar aslinya kosong. Ini selasar kosnya: lantai, pagar, dan rumah tetangga di kejauhan. */
function corridor(s) {
  const g = new THREE.Group(), box = (m, w, h, d, x, y, z) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); g.add(b); };
  const tile = clayMat('selasar_tile', '#C9B7A6'), rail = clayMat('selasar_rail', '#3F8F8A'), wall = clayMat('selasar_wall', '#8FB5A4'), far = clayMat('selasar_far', '#3C416F'), lit = clayMat('glow_window_far', '#FFD08A');
  box(tile, 6, 0.1, 1.75, 0.6, -0.05, -2.575); box(rail, 6, 0.05, 0.05, 0.6, 0.95, -3.4); box(rail, 6, 0.04, 0.04, 0.6, 0.12, -3.4);
  for (let i = 0; i < 34; i++) box(rail, 0.022, 0.85, 0.022, -2.3 + i * 0.175, 0.53, -3.4);
  box(wall, 0.12, 2.7, 1.8, 2.2, 1.35, -2.6);
  [[-2.4, 3.4, 9], [-0.4, 2.2, 12], [1.4, 3.9, 14], [3.6, 2.8, 11], [-4.6, 4.4, 15], [6.2, 4.6, 16]].forEach(([x, h, z], i) => {
    box(far, 1.9, h + 3, 1, x, h / 2 - 1.5, -z);
    for (let k = 0; k < 9; k++) if ((k * 7 + i * 3) % 5 < 3) box(lit, 0.22, 0.32, 0.02, x - 0.55 + (k % 3) * 0.55, h - 0.6 - Math.floor(k / 3) * 0.75, -z + 0.51);
  });
  s.group.add(g);
}

/**
 * HP dipegang di atas badan orang yang rebahan, atas layarnya ke arah ubun-ubun. Mulai detik `down`, HP-nya
 * direbahin ke dada. Titiknya diambil dari tulang kepala, soalnya eyePoint menganggap orangnya tegak.
 */
function phoneInBed(a, down) {
  const h = V(a.pointAt(0, 'head')), crown = new THREE.Vector3(0, 0, -1), g = GRIPS.hp, tilt = new THREE.Quaternion().setFromEuler(new THREE.Euler(...g.rot.map((d) => d * D))).invert();
  const pose = (P, face) => { // arah soket tangan supaya layar HP di P menghadap `face`
    const z = face.clone().sub(P).normalize(), y = crown.clone().addScaledVector(z, -z.dot(crown)).normalize().negate(), x = new THREE.Vector3().crossVectors(y, z);
    const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)).multiply(tilt); return { q, T: P.clone().sub(V(g.pos).applyQuaternion(q)) };
  };
  const P = h.clone().add(new THREE.Vector3(-0.1, 0.36, 0.42)), C = h.clone().add(new THREE.Vector3(-0.02, 0.1, 0.36));
  const A = pose(P, h.clone().add(new THREE.Vector3(0, 0.2, -0.1))), B = pose(C, C.clone().add(new THREE.Vector3(0.1, -1, -0.25)));
  const k = (t) => { const x = Math.max(0, Math.min(1, (t - down) / 0.6)); return x * x * (3 - 2 * x); };
  a.pin('hand_R', -2, 1e3, (t) => { const p = A.T.clone().lerp(B.T, k(t)), n = 1 - k(t); return [p.x + n * 0.004 * Math.sin(t * 1.3), p.y + n * 0.005 * Math.sin(t * 0.9 + 1), p.z]; }, { quat: (t) => A.q.clone().slerp(B.q, k(t)) });
  return P.toArray();
}

// Tatapan ke teman sebelah: kepalanya cuma separuh jalan, sisanya mata, supaya mukanya tetap tiga perempat ke kamera.
const FACE = { head: 0.5, chest: 0.08 };
const cast = async (s, who) => { const a = seat(await s.actor(who, { emotion: 'neutral' }), who); if (who === 'jaya') a.show('prop_backpack', false); return a; };

/** Ucup ngerogoh tas pinggang, terus pisangnya diangkat pelan kayak piala. Mengembalikan titik tas dan titik pamernya. */
async function bringBanana(s, a, reach, lift) {
  const r = a.rootAt(0), f = new THREE.Vector3(Math.sin(r.yaw), 0, Math.cos(r.yaw)), l = new THREE.Vector3(Math.cos(r.yaw), 0, -Math.sin(r.yaw)), up = new THREE.Vector3(0, 1, 0), chest = V(a.pointAt(0, 'chest'));
  const at = (x, y, z) => chest.clone().addScaledVector(l, x).addScaledVector(up, y).addScaledVector(f, z);
  const grip = (thumb, tip) => { const z = tip.normalize(), y = thumb.addScaledVector(z, -thumb.dot(z)).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z)); };
  const mixDir = (x, y, z) => new THREE.Vector3().addScaledVector(l, x).addScaledVector(up, y).addScaledVector(f, z);
  const A = { p: at(0.0, -0.06, 0.27), q: grip(mixDir(0, 1, 0.3), mixDir(-1, -0.1, 0.25)) }, B = { p: at(0.3, 0.13, 0.3), q: grip(mixDir(0.15, 1, 0.1), mixDir(-0.55, 0.1, 0.8)) };
  const k = (t) => { const x = Math.max(0, Math.min(1, (t - lift) / 0.55)); return x * x * (3 - 2 * x); };
  a.layer(reach - 0.1, 'ride_motor', { mask: 'arm_L', fade: 0.3 }); // jarinya sudah mengepal, lengannya tetap diatur paku di bawah
  a.pin('hand_L', reach, 1e3, (t) => { const p = A.p.clone().lerp(B.p, k(t)); return [p.x, p.y + 0.004 * Math.sin(t * 1.7) * k(t), p.z]; }, { fade: 0.4, quat: (t) => A.q.clone().slerp(B.q, k(t)) });
  const b = banana({ length: 0.21 }); hold(a, b, 'pisang', { bone: 'hand_L', pos: [0, 0.045, 0], rot: [0, 90, 0], at: lift });
  s.every((t) => b.scale.setScalar(Math.max(0.3, Math.min(1, 0.3 + (t - lift) / 0.3)))); // ditarik keluar, bukan muncul mendadak
  return { bag: A.p.toArray(), up: B.p.clone().add(new THREE.Vector3(0, 0.1, 0)).toArray() };
}

export const PART_A = [
  // 1. Semua orang jalan-jalan, Jaya jalan-jalannya pakai jempol.
  {
    id: 'scroll', world: 'room', mood: 'kamar_malam', key: [0.6, 2.05, -0.55], patch: { exposure: 1.16, hemi: { power: 0.62 }, key: { power: 8 } },
    async build(s) {
      const j = await s.actor('jaya', { emotion: 'flat' }), u = await s.actor('ucup', { emotion: 'happy' });
      j.show('prop_backpack', false); barefoot(j); s.node('blanket', false); s.node('phone', false); corridor(s);
      j.lie(-1, s.mark('lie_bed'), { fade: 0 });
      const open = 2.1, w1 = open + 2.9, knock = w1 + len('w01') + 0.15, w2 = knock + 0.75, pop = w2 + LINES.w02.subs[1].at - 0.2, w3 = w2 + len('w02') + 0.3, end = w3 + len('w03') + 0.7;
      const at = phoneInBed(j, knock + 0.35), h = await s.hold(j, 'hp'); s.phones.jaya = h; const hp = new PhoneScreen('20.04').attach(h);
      j.layer(-2, 'phone_look', { mask: 'arm_R' });
      const taps = [0.75, 1.55, open + 0.75, open + 1.5, open + 2.25, w1 + 0.9, w1 + 1.9, w1 + 3.0]; for (const x of taps) sound(s, 'phone_scroll', x, 0.5);
      j.look(-1, at, { head: 0.35, chest: 0 }); j.feel(-1, 'flat', 1, 0); j.feel(w1 - 0.2, 'sad', 0.5, 0.4); line(s, 'w01', w1, j); j.feel(w1 + 2.0, 'tired', 0.9, 0.3);
      // Pintunya baru kebuka sesudah "Jay!", jadi panggilan pertamanya beneran dari balik pintu.
      sound(s, 'door_knock', knock, 0.9); sound(s, 'door_open', pop - 0.1, 0.8);
      j.feel(knock + 0.15, 'surprised', 0.6, 0.15); j.look(knock + 0.2, [0.9, 1.3, -1.6], { head: 0.7, chest: 0 });
      const door = s.world.node('door'), ease = (x) => { x = Math.max(0, Math.min(1, x)); return 1 - (1 - x) ** 3; };
      s.every((t) => { door.rotation.y = -100 * D * ease((t - pop) / 0.55); });
      u.stand(-1, { x: 0.95, z: -2.75, y: 0, ry: 0 }); u.walk(pop + 0.1, [[0.9, -1.9]], { speed: 1.1, face: -20 * D });
      line(s, 'w02', w2, u); u.look(-1, j); u.feel(pop, 'happy', 1, 0.2); u.feel(w2 + LINES.w02.subs[2].at + 0.6, 'smug', 1, 0.3); u.nod(w2 + LINES.w02.subs[2].at, { times: 1 });
      j.feel(w3 - 0.3, 'smug', 0.9, 0.3); line(s, 'w03', w3, j); j.feel(w3 + 0.9, 'happy', 1, 0.3);
      const hide = ['wall_s', 'curtain', 'table'];
      return [
        { dur: open, eye: [0.75, 1.5, 0.75], to: [0.7, 1.48, 0.68], target: [-0.9, 0.62, -0.75], mm: 25, lead: 'jaya', labelAt: 'top', label: ['Jam 8 malam', '31 Desember'], paint: (t) => hp.stories(t, taps), hide },
        { dur: w1 - open, phone: 'jaya', settle: 1.5, dist: 0.25, lean: [-0.06, 0.04], mm: 33, aperture: 0.0035, push: 0.06, level: 0, lead: 'jaya', paint: (t) => hp.stories(t, taps) },
        { dur: knock + 0.75 - w1, eye: [-0.55, 1.6, 0.1], to: [-0.6, 1.55, 0.02], target: [-0.93, 0.68, -0.98], mm: 27, lead: 'jaya', paint: (t) => hp.stories(t, taps), hide },
        { dur: w3 - 0.15 - knock - 0.75, eye: [0.25, 1.25, 0.35], to: [0.3, 1.24, 0.2], target: [0.82, 1.0, -1.7], wallFocus: [0.8, 1, -1.2], mm: 28, lead: 'ucup', hide },
        { dur: end - w3 + 0.15, eye: [-0.3, 1.45, -0.1], to: [-0.34, 1.42, -0.16], target: [-0.93, 0.7, -1.0], mm: 27, lead: 'jaya', paint: (t) => hp.stories(t, taps), hide },
      ];
    },
  },
  // 2. Atap, tiga jam kepagian. Bekalnya satu.
  {
    id: 'roof_wait', ...NIGHT,
    async build(s) {
      await setRoof(s); const u = await cast(s, 'ucup'), j = await cast(s, 'jaya');
      const a = 1.0, b = a + LINES.w04.subs[1].at - 0.12, bag = a + len('w04') + 0.3, c = bag + 0.55, d = c + len('w05') + 0.7, e = d + len('w06') + 0.4, end = e + len('w07') + 1.9;
      const T = (k) => c + LINES.w05.subs[k].at;
      j.look(-1, [0.6, 12, -2], { head: 0.7 }); u.look(-1, [-2.2, 12.2, -2], { head: 0.7 }); j.feel(-1, 'flat', 0.8, 0); u.feel(-1, 'happy', 0.8, 0);
      j.feel(a - 0.2, 'annoyed', 0.7, 0.3); line(s, 'w04', a, j); j.look(b - 0.15, u, FACE); j.look(bag + 0.2, { of: 'hand_L' }, FACE); u.look(b + 0.3, j, FACE); u.feel(b + 0.6, 'smug', 0.9, 0.3);
      // Bekalnya keluar dari tas pinggang. Pisangnya baru nongol waktu tangannya nutupin tas.
      const show = await bringBanana(s, u, bag, c + 0.05);
      u.look(bag - 0.1, show.bag, { head: 0.55, chest: 0.05 }); u.look(T(0) + 0.25, j, FACE); u.feel(T(0), 'happy', 1, 0.2); u.look(T(1) - 0.05, show.up, { head: 0.35, chest: 0 }); u.look(T(1) + 0.75, j, FACE); u.feel(T(2) - 0.25, 'smug', 1, 0.25);
      line(s, 'w05', c, u); u.nod(T(2) + 0.02, { times: 1, amp: 6 });
      j.look(c + 0.1, show.up, FACE); j.feel(c, 'neutral', 1, 0.3); j.feel(T(1) + 0.3, 'flat', 1, 0.3); j.look(d - 0.25, u, FACE); line(s, 'w06', d, j);
      u.look(e - 0.2, show.up, { head: 0.4, chest: 0 }); line(s, 'w07', e, u); u.nod(e + 0.3, { times: 1, amp: 7 }); u.look(e + 0.95, j, FACE); u.feel(e + 0.8, 'happy', 1, 0.3);
      j.feel(e + 0.75, 'smug', 0.7, 0.25); j.feel(e + 1.2, 'laugh', 0.75, 0.35); j.nod(e + 1.0, { times: 1, amp: 6 });
      return [
        { dur: b - 0.1, ...CAM.wide, labelAt: 'top', label: ['Jam 9 malam'] },
        { dur: bag + 0.05 - b + 0.1, ...CAM.jaya(j) },
        { dur: T(1) - 0.1 - bag - 0.05, ...CAM.ucup(u) },
        { dur: d - 0.15 - T(1) + 0.1, eye: [-0.3, 9.52, -5.8], to: [-0.34, 9.53, -5.92], target: (t) => { const p = show.up, q = u.eyePoint(t); return [p[0] * 0.32 + q[0] * 0.68, p[1] * 0.3 + q[1] * 0.7 - 0.05, p[2]]; }, mm: 31, lead: 'ucup' },
        { dur: e - 0.1 - d + 0.15, ...CAM.jaya(j), eye: [-0.45, 9.66, -5.9], to: [-0.45, 9.66, -5.96] },
        { dur: end - e + 0.1, ...CAM.two },
      ];
    },
  },
  // 3. Obrolan yang nggak direncanain. Yang ngaku duluan yang paling malu.
  {
    id: 'resolution', ...NIGHT,
    async build(s) {
      await setRoof(s); const u = await cast(s, 'ucup'), j = await cast(s, 'jaya');
      const a = 1.1, b = a + len('w08') + 0.45, c = b + len('w09') + 0.75, d = c + len('w10') + 0.75, e = d + len('w11') + 0.95, f = e + len('w12') + 0.65, g = f + len('w13') + 0.75, h = g + len('w14') + 0.25, k = h + 2.0, end = k + 4.0;
      const ahead = [-1.4, 11.2, -1], far = [-1.0, 10.5, -2], lap = (x) => [x, ROOF + 0.35, -6.8];
      // Nanyanya sambil lihat langit, biar kedengeran nggak penting.
      u.look(-1, ahead, { head: 0.6 }); j.look(-1, far, { head: 0.6 }); u.feel(-1, 'warm', 0.7, 0); j.feel(-1, 'neutral', 1, 0);
      line(s, 'w08', a, u); u.look(a + 0.9, j, FACE); j.look(a + 1.1, u, FACE);
      j.look(b - 0.3, [-1.2, 10.9, -4], { head: 0.6 }); j.feel(b - 0.2, 'neutral', 1, 0.2); line(s, 'w09', b, j); for (const i of [0, 1, 2]) j.nod(b + LINES.w09.subs[i].at + 0.1, { times: 1, amp: 5 });
      j.look(b + LINES.w09.subs[2].at + 0.5, u, FACE); j.feel(b + LINES.w09.subs[2].at + 0.2, 'worried', 0.7, 0.3); u.feel(b + 1.2, 'happy', 0.7, 0.4);
      u.feel(c - 0.5, 'warm', 0.6, 0.5); u.look(c - 0.45, ahead, { head: 0.55 }); line(s, 'w10', c, u); u.look(c + 1.5, lap(-0.95), { head: 0.45 }); u.feel(c + 1.5, 'shy', 0.7, 0.5);
      j.feel(c + 0.4, 'warm', 0.7, 0.5); j.feel(d - 0.3, 'neutral', 0.6, 0.3); line(s, 'w11', d, j); j.nod(d + 0.3, { times: 1, amp: 5 });
      u.look(d + 0.5, j, FACE); u.look(e - 0.35, lap(-0.9), { head: 0.55 }); u.feel(e - 0.6, 'worried', 0.45, 0.4); line(s, 'w12', e, u); u.feel(e + 0.5, 'shy', 0.9, 0.5);
      j.feel(f - 0.25, 'surprised', 0.35, 0.25); line(s, 'w13', f, j);
      // Lirik dulu, tarik napas, baru diucapin sambil buang muka.
      u.look(g - 0.35, j, { ...FACE, head: 0.45 }); u.feel(g - 0.1, 'shy', 1, 0.4); line(s, 'w14', g, u); u.look(g + 1.3, [-2.6, 9.9, -4.6], { head: 0.7 });
      j.feel(g + 0.95, 'surprised', 0.6, 0.2); j.feel(h + 0.55, 'warm', 1, 0.6); j.look(h + 1.0, [1.1, 9.0, -5.2], { head: 0.5 }); j.feel(h + 1.05, 'shy', 1, 0.5);
      // Dua-duanya salting: buang muka, nggak sengaja lirik barengan, buang muka lagi.
      j.look(k + 0.15, [1.3, 9.2, -4.9], { head: 0.6 }); u.look(k + 1.25, j, { ...FACE, head: 0.4 }); j.look(k + 1.4, u, { ...FACE, head: 0.4 });
      u.look(k + 1.95, [-2.4, 10.8, -4.4], { head: 0.7 }); j.look(k + 2.05, [1.2, 9.4, -4.6], { head: 0.6 }); for (const q of [u, j]) q.feel(k + 2.1, { smile: 0.8, brow_sad: 0.3, brow_up: 0.15 }, 1, 0.5);
      return [
        { dur: b - 0.2, ...CAM.two, eye: [-0.52, 9.62, -5.15], to: [-0.52, 9.62, -5.3], labelAt: 'top', label: ['Jam 10 malam'] },
        { dur: c - 0.3 - b + 0.2, ...CAM.jaya(j) },
        { dur: d - 0.2 - c + 0.3, ...CAM.ucup(u) },
        { dur: d + len('w11') + 0.2 - d + 0.2, ...CAM.jaya(j), eye: [-0.45, 9.66, -5.85], to: [-0.45, 9.66, -5.92] },
        { dur: f - 0.12 - d - len('w11') - 0.2, ...CAM.ucup(u), eye: [-0.72, 9.6, -5.95], to: [-0.74, 9.6, -6.05] },
        { dur: g - 0.4 - f + 0.12, ...CAM.jaya(j), eye: [-0.42, 9.64, -5.98], to: [-0.42, 9.64, -6.02] },
        { dur: h - g + 0.4, ...CAM.ucup(u), eye: [-0.72, 9.6, -6.05], to: [-0.74, 9.6, -6.18] },
        { dur: k - h, ...CAM.jaya(j), eye: [-0.36, 9.62, -6.05], to: [-0.36, 9.62, -6.15] },
        { dur: end - k, ...CAM.two, eye: [-0.52, 9.6, -5.0], to: [-0.52, 9.6, -5.25] },
      ];
    },
  },
];
