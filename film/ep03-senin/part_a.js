// part_a.js: setengah pertama "Senin". Jaya berangkat kerja, padahal semua tanda bilang jangan.
import * as THREE from 'three';
import { LINES, D, len, eye, line, sound, barefoot } from './shared.js';
import { PhoneScreen } from './phone.js';
import { GRIPS } from './engine/props.js';

const V = (...p) => new THREE.Vector3(...p);
const SHUT = { blink_L: 1, blink_R: 1, brow_sad: 0.25 }, HALF = { blink_L: 0.62, blink_R: 0.5, brow_sad: 0.45, sad: 0.25 };
/** Arah HP dari arah atas layarnya dan arah hadap layarnya. Atas layar itu -Y di modelnya. */
const phoneQuat = (top, face) => { const z = V(...face).normalize(), y = V(...top).negate(); y.addScaledVector(z, -z.dot(y)).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(y, z), y, z)); };
/** Letak tangan kanan supaya HP di genggamannya pas di titik dan arah yang diminta. */
const handFor = (pos, q) => { const g = GRIPS.hp, h = q.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...g.rot.map((d) => d * D))).invert()); return { quat: h, pos: V(...pos).sub(V(...g.pos).applyQuaternion(h)).toArray() }; };
const MORNING = { patch: { sun: { az: 32, el: 30, color: '#FFE3B8', power: 4 }, gobo: { kind: 'window', size: 1.15, amt: 0.9, shift: 0.15 }, exposure: 0.95 }, sunCut: { at: [-0.9, 0.35, -0.6], reach: 0.9 } };
// Isian dari arah kamera, biar muka satpam yang ketutup topi tetap kebaca.
const BRIGHT = { fill: { color: '#F6EEE2', power: 0.5, fromCamera: true }, exposure: 1.16 };

export const PART_A = [
  // 1. Alarmnya menang, grup kantornya kalah.
  {
    id: 'wake', world: 'room', mood: 'kamar_siang', ...MORNING,
    async build(s) {
      const j = await s.actor('jaya', { emotion: 'tired' }); barefoot(j); j.show('prop_backpack', false);
      for (const n of ['blanket', 'phone', 'bolster']) s.node(n, false);
      const bed = s.mark('lie_bed'), y = bed.pos[1], spot = [-0.63, y + 0.012, -0.5];
      const insert = 2.1, off = insert + 1.15, face = off + 0.95, a = face + 0.35, ping = a + len('v01') + 0.25, look = ping + 0.75, sit = look + 2.3, b = sit + 0.35, down = b + LINES.v02.subs[1].at - 0.1, put = down + 0.75, end = put + 1.15;
      // HP-nya di kasur sampai dia ngambil, jadi alarmnya bisa dimatiin sambil merem.
      const lying = await s.prop('props/hp', spot), live = new PhoneScreen('06.45').attach(lying); lying.quaternion.copy(phoneQuat([0.12, 0, 1], [0, 1, 0]));
      j.lie(-1, { pos: [-1.05, y, bed.pos[2]], ry: 0 }, { fade: 0 }); j.feel(-1, SHUT, 1, 0);
      j.feel(1.0, { ...SHUT, angry: 0.35 }, 1, 0.3);
      const fz = V(0.25, -0.25, 1).normalize(), fy = V(-1, 0, 0).addScaledVector(fz, fz.x).normalize(), palm = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(V().crossVectors(fy, fz), fy, fz)); // telapak ke bawah, jari ke tombol
      j.pin('hand_L', off - 0.4, look, [spot[0] - 0.03, spot[1] + 0.045, spot[2] - 0.11], { fade: 0.35, quat: palm });
      j.feel(off + 0.3, SHUT, 1, 0.4); j.feel(a - 0.1, HALF, 1, 0.5); line(s, 'v01', a, j); j.feel(a + len('v01') - 0.2, SHUT, 1, 0.4);
      j.feel(ping + 0.2, HALF, 1, 0.2); j.look(ping + 0.25, spot, { head: 0.5, chest: 0 });
      sound(s, 'alarm', 0.1, 0.8); sound(s, 'notif', ping, 0.9);
      // Duduknya ganti pas layar HP lagi disorot.
      j.sit(look, s.mark('sit_bed'), { snap: true, clip: 'sit_phone', floor: 0 }); j.look(look, { of: 'hand_R' }, { head: 0.1, chest: 0, dur: 0 }); j.feel(look, 'tired', 1, 0);
      const held = await s.hold(j, 'hp', { at: look, until: put }); s.phones.jaya = held; const hp = new PhoneScreen('06.46').attach(held);
      const rest = [-0.6, y + 0.014, -0.2], q = phoneQuat([1, 0, 0.25], [0, -1, 0]), h = handFor(rest, q);
      j.pin('hand_R', down, put + 0.65, h.pos, { quat: h.quat, fade: 0.6 }); j.play(down + 0.3, 'sit_idle', { fade: 0.5 });
      const laid = await s.prop('props/hp', rest); laid.quaternion.copy(q); new PhoneScreen('06.46').attach(laid);
      s.every((t) => { lying.visible = t < look; laid.visible = t >= put; if (t < look) lying.position.x = spot[0] + (t < off ? 0.0025 * Math.sin(t * 90) * (Math.sin(t * 7) > -0.3 ? 1 : 0) : 0); });
      line(s, 'v02', b, j); j.look(down, [-0.5, 0.4, -0.2], { head: 0.35, chest: 0.1 }); j.feel(down, 'flat', 1, 0.3); j.look(put + 0.35, [1.2, 0.7, -0.5], { head: 0.7 }); j.feel(put + 0.4, 'tired', 1, 0.4);
      // Sama dengan isi grup di bagian B: jam segini baru lima pesan, dan yang penting malah kepotong.
      const NOTE = { who: 'Mas Bos', body: 'Pagi, semua.\nHari ini...', count: '5 pesan baru' };
      return [
        { dur: insert, eye: [0.75, 1.3, 0.6], to: [0.68, 1.27, 0.52], target: [-0.95, 0.5, -0.75], mm: 26, lead: 'jaya', labelAt: 'top', label: ['Senin', '06.45'], paint: (t) => live.alarm(t, off) },
        { dur: face - insert, eye: [-0.55, 0.8, -0.78], to: [-0.56, 0.77, -0.76], target: [-0.65, 0.36, -0.5], mm: 44, aperture: 0.004, patch: { exposure: 0.8 }, lead: null, focus: spot, paint: (t) => live.alarm(t, off) },
        { dur: look - face, eye: [-0.42, 1.3, -0.5], to: [-0.46, 1.25, -0.54], target: [-1.0, 0.58, -1.02], mm: 28, lead: 'jaya', paint: (t) => live.lock(t, ping, NOTE) },
        { dur: sit - look, phone: 'jaya', settle: 1.0, dist: 0.25, lean: [-0.085, 0.05], mm: 33, aperture: 0.0035, push: 0.08, lead: 'jaya', paint: (t) => hp.lock(t - look, 0.25, NOTE) },
        { dur: end - sit, eye: [0.72, 0.84, -0.1], to: [0.64, 0.83, -0.15], target: [-0.6, 0.84, -0.58], mm: 25, lead: 'jaya', paint: (t) => hp.lock(9, 0, NOTE) },
      ];
    },
  },
  // 2. Tetangga yang tahu diri.
  {
    id: 'alley', world: 'city', mood: 'pagi', sunCut: { at: [3.6, 0, -0.4], reach: 2.1 }, patch: { sun: { az: 34, el: 32 } },
    async build(s) {
      const j = await s.actor('jaya_office', { as: 'jaya', persona: 'jaya', emotion: 'worried', x: 4.75, z: -1.75, ry: 0 }), u = await s.actor('ucup', { emotion: 'warm' }); j.show('prop_backpack', false);
      const C = [3.75, 0, -1.05], ry = 8 * D; await s.prop('props/kursi_plastik', C, ry); u.sit(-1, { pos: [C[0], 0.34, C[2]], ry }, { snap: true, clip: 'sit_idle', floor: 0 });
      const stop = j.walk(-0.75, [[4.7, -0.5], [4.2, 0.1], [3.05, 0.2]], { clip: 'walk', speed: 0.95, from: [4.75, -1.75], radius: 0.4, easeOut: 0.6 });
      const a = 1.5, b = Math.max(stop + 0.25, a + len('v03') + 0.15), c = b + len('v04') + 0.5, d = c + len('v05') + 0.45, go = d + 0.95, run = go + 0.6, end = run + 2.5;
      j.look(-1, [0, 1, 0.2]); u.look(-1, [2, 1.6, 1.4], { head: 0.6 }); u.look(0.6, j, { head: 0.9, chest: 0.2 }); u.feel(0.9, 'smug', 0.7, 0.3); line(s, 'v03', a, u);
      j.look(a + 0.7, u); j.turn(stop, u); j.feel(b - 0.3, 'annoyed', 0.6, 0.2); line(s, 'v04', b, j);
      u.feel(b + 0.7, 'surprised', 0.6, 0.2); u.feel(c - 0.2, 'worried', 0.8, 0.2); line(s, 'v05', c, u);
      j.feel(c + 0.4, 'flat', 1, 0.2); j.feel(d - 0.1, 'smug', 1, 0.2); line(s, 'v06', d, j); j.nod(d + 0.1, { times: 1 });
      j.look(go - 0.1, [-8, 1, 0.2]); j.walk(go, [[1.2, -0.05], [-7, -0.1]], { clip: 'run', brake: false }); u.feel(go + 0.6, 'flat', 1, 0.4);
      return [
        { dur: 2.35, eye: [2.0, 1.1, 0.75], to: [2.02, 1.12, 0.73], target: [4.0, 0.88, -0.7], targetTo: [3.9, 1.3, -0.65], mm: 26, lead: 'ucup', labelAt: 'top', label: ['Depan kos', '07.10'] },
        { dur: b - 0.12 - 2.35, eye: [4.02, 0.98, 0.42], to: [4.0, 0.98, 0.35], target: eye(u, -0.12), mm: 29, lead: 'ucup' },
        { dur: c - 0.15 - b + 0.12, eye: [4.05, 1.08, -0.42], to: [4.0, 1.08, -0.4], target: eye(j, -0.14), mm: 27, lead: 'jaya' },
        { dur: d - 0.12 - c + 0.15, eye: [4.0, 0.98, 0.28], to: [3.98, 0.98, 0.22], target: eye(u, -0.12), mm: 31, lead: 'ucup' },
        { dur: run - d + 0.12, eye: [4.0, 1.08, -0.4], to: [3.95, 1.08, -0.38], target: eye(j, -0.14), mm: 28, lead: 'jaya' },
        { dur: end - run, eye: [0.35, 0.8, 0.95], to: [0.45, 0.8, 0.9], target: [3.2, 0.8, -0.4], mm: 25, lead: 'ucup' },
      ];
    },
  },
  // 3. Satpamnya tahu. Cuma nggak enak ngomongnya.
  {
    id: 'lobby', world: 'office', mood: 'kantor', patch: BRIGHT,
    async build(s) {
      const j = await s.actor('jaya_office', { as: 'jaya', persona: 'jaya', emotion: 'happy', x: -3.5, z: 4.6, ry: Math.PI }), g = await s.actor('npc_satpam', { as: 'guard', x: -2.35, z: 3.45, ry: -100 * D, clip: 'idle', emotion: 'neutral' }); j.show('prop_backpack', false);
      const stop = j.walk(-0.5, [[-3.5, 3.3]], { clip: 'walk', speed: 0.85, easeOut: 0.6 });
      const a = 1.5, b = Math.max(a + len('v07') + 0.45, stop + 0.4), go = b + len('v08') + 0.1, c = go + 1.6, end = c + len('v09') + 0.55;
      sound(s, 'door_glass', 0, 0.8);
      g.look(-1, [-3.6, 1.1, 5]); g.look(0.2, j); g.feel(0.5, 'surprised', 0.9, 0.2); line(s, 'v07', a, g); j.look(a + 0.2, g); j.turn(stop, g);
      j.feel(b - 0.2, 'smug', 1, 0.3); line(s, 'v08', b, j); j.nod(b + 1.4, { times: 2 }); j.feel(b + 1.6, 'happy', 1, 0.3);
      g.feel(b + 0.4, 'worried', 0.6, 0.4);
      j.look(go + 0.1, [-3.4, 1.1, -3]); j.walk(go, [[-4.0, 2.4], [-3.9, -0.8]], { clip: 'walk', speed: 0.95 });
      g.look(go + 0.2, j, { head: 0.9, chest: 0.3 }); g.feel(go + 0.7, 'surprised', 0.45, 0.25); g.feel(c - 0.2, 'flat', 0.7, 0.4); line(s, 'v09', c, g); g.nod(c + 1.6, { times: 1, amp: 6 });
      return [
        { dur: a - 0.1, eye: [-3.75, 1.2, 1.1], to: [-3.72, 1.2, 1.15], target: [-3.45, 1.18, 4.1], mm: 48, lead: 'jaya', labelAt: 'top', label: ['Kantor', '07.55'] },
        { dur: b - 0.15 - a + 0.1, eye: [-3.3, 1.15, 2.4], to: [-3.27, 1.15, 2.45], target: eye(g, -0.1), mm: 28, lead: 'guard' },
        { dur: go - b + 0.15, eye: [-2.3, 1.12, 2.82], to: [-2.35, 1.12, 2.84], target: eye(j, -0.12), mm: 28, lead: 'jaya' },
        { dur: end - go, eye: [-3.05, 1.15, 2.1], to: [-2.93, 1.15, 2.3], target: eye(g, -0.1), mm: 28, lead: 'guard' },
      ];
    },
  },
  // 4. Pagi semua. Semua siapa.
  {
    id: 'empty', world: 'office', mood: 'kantor', patch: BRIGHT,
    async build(s) {
      const j = await s.actor('jaya_office', { as: 'jaya', persona: 'jaya', emotion: 'happy', x: -3.5, z: 3.6, ry: Math.PI }); j.show('prop_backpack', false);
      const stop = j.walk(-0.6, [[-3.45, 1.75]], { clip: 'walk', speed: 0.9, easeOut: 0.6, face: 150 * D });
      const on = 0.95, a = Math.max(stop - 0.1, on + 0.5), hush = a + len('v10') + 0.5, two = hush + 1.7, three = two + 1.5, back = three + 1.5, b = back + 0.7, end = b + len('v11') + 0.9;
      sound(s, 'lights_on', on, 0.8);
      j.look(-1, [0, 1.2, -2]); j.feel(a - 0.2, 'happy', 1, 0.2); j.layer(a - 0.1, 'wave_big', { mask: 'arm_R', until: hush + 0.6 }); j.closePalm('R', a, hush + 0.5); line(s, 'v10', a, j);
      j.look(hush + 0.2, [-3.5, 1, -3], { head: 0.8 }); j.look(two, [3.5, 1.1, -1.5], { head: 0.9 }); j.feel(hush, 'neutral', 1, 0.6);
      j.look(back + 0.25, [0.5, 1.1, -1.5]); j.feel(b - 0.2, 'smug', 1, 0.4); line(s, 'v11', b, j); j.nod(b + len('v11') - 0.3, { times: 2 });
      // Sepinggang aja: dari depan, betis yang lagi ketekuk ke belakang kelihatan kayak kaki patah.
      const enter = { eye: [-3.15, 1.1, -0.75], target: [-3.48, 1.2, 2.4], mm: 52, lead: 'jaya' };
      return [
        { dur: on, ...enter, patch: { exposure: 0.55, glow: 0 }, labelAt: 'top', label: ['Kantor', '08.00'] },
        { dur: a - 0.1 - on, ...enter, labelAt: 'top' },
        { dur: hush - a + 0.1, eye: [-2.7, 1.12, 0.65], to: [-2.75, 1.12, 0.72], target: eye(j, -0.14), mm: 20, lead: 'jaya' },
        { dur: two - hush, eye: [0.9, 2.15, -4.4], to: [0.8, 2.1, -4.2], target: [-2.75, 0.85, 1.2], mm: 24, lead: null, aperture: 0 },
        { dur: three - two, eye: [-4.3, 1.05, -4.3], to: [-4.2, 1.05, -4.3], target: [1, 0.8, -3.2], mm: 24, lead: null, aperture: 0 },
        { dur: back - three, eye: [-3.9, 1.7, 3.6], to: [-3.88, 1.68, 3.5], target: [-2.6, 0.9, -1.5], mm: 22, lead: null, aperture: 0 },
        { dur: end - back, eye: [-2.75, 1.12, 0.75], to: [-2.82, 1.12, 0.85], target: eye(j, -0.12), mm: 29, lead: 'jaya' },
      ];
    },
  },
];
