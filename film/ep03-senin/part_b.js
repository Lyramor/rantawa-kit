// part_b.js: paruh kedua "Senin". Jaya seharian di kantor sendirian, sampai teleponnya bunyi.
import * as THREE from 'three';
import { PhoneScreen } from './phone.js';
import { LINES, D, len, eye, line, sound } from './shared.js';

const INK = '#3A302C', CREAM = '#FBF3E2', TEAL = '#4E9A94', RED = '#B5483A', FONT = "'Avenir Next', 'Helvetica Neue', sans-serif";
const cl = (x) => Math.max(0, Math.min(1, x)), ease = (x) => { x = cl(x); return x * x * (3 - 2 * x); };
const REST = { blink_L: 1, blink_R: 1, smile: 0.7 };

/** Layar yang hidup, ditempel tipis di depan layar cetakan yang memang ada di set. */
const liveScreen = (s, [w, h], matrix, draw) => {
  const c = Object.assign(document.createElement('canvas'), { width: 1024, height: Math.round(1024 * h / w) }), g = c.getContext('2d'), tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ name: 'screen', color: '#000000', roughness: 1, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.92 }));
  m.applyMatrix4(matrix); m.castShadow = false; s.group.add(m);
  const text = (str, x, y, size, color = INK, align = 'left', weight = 800) => { g.fillStyle = color; g.textAlign = align; g.textBaseline = 'middle'; g.font = `${weight} ${size}px ${FONT}`; g.fillText(str, x, y); };
  const box = (x, y, a, b, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, a, b, r); g.fill(); };
  s.every((t) => { draw(t, { g, text, box, W: c.width, H: c.height }); tex.needsUpdate = true; });
  return m;
};
/** Monitor di meja Jaya. */
const deskScreen = (s, draw) => { const n = s.world.node('monitor_jaya'); n.updateWorldMatrix(true, false); return liveScreen(s, [0.474, 0.262], n.matrixWorld.clone().multiply(new THREE.Matrix4().makeTranslation(0, 0.222, 0.0038)), draw); };
const tvScreen = (s, draw) => liveScreen(s, [1.56, 0.8775], new THREE.Matrix4().makeRotationY(-Math.PI / 2).setPosition(6.9415, 1.57, -2.9), draw);

/** Laporan yang lagi diketik. sent: detik tombol kirimnya beres. */
const report = (sent = 1e3) => (t, { g, text, box, W, H }) => {
  box(0, 0, W, H, 0, '#F6EFE2'); box(0, 0, W, 78, 0, TEAL); text('Laporan Mingguan', 40, 41, 40, CREAM);
  [0.92, 0.8, 0.96, 0.7, 0.88, 0.5].forEach((k, i) => box(40, 126 + i * 52, 520 * k * (sent < 1e3 ? 1 : cl((t + 2.2) * 0.55 - i * 0.5)), 20, 10, '#CFC3B4'));
  [0.45, 0.62, 0.55, 0.8, 0.95].forEach((k, i) => { const h = 300 * k * ease((t + 1.5 - i * 0.12) / 0.6); box(620 + i * 74, 430 - h, 52, h, 8, i === 4 ? '#E0A63A' : TEAL); });
  if (Math.sin(t * 9) > 0 && sent === 1e3) box(300, 432, 4, 26, 0, INK);
  if (sent < 1e3) { const p = ease((t - sent + 0.9) / 0.9), done = t > sent; box(180, 200, W - 360, 200, 28, INK); text(done ? 'Terkirim' : 'Mengirim laporan', W / 2, 262, 58, CREAM, 'center'); box(240, 326, W - 480, 28, 14, '#6B5F58'); box(240, 326, Math.max(28, (W - 480) * p), 28, 14, done ? '#8CC47A' : '#E0A63A'); }
};

/** Kantor jam segini terang karena lampu plafonnya, bukan cuma karena jendela. */
const LIT = { glow: 0.95 };
const DARK = { glow: 0, sun: { az: 78, el: 34, power: 0.35 }, hemi: { sky: '#8E9CC0', ground: '#5E5A72', power: 0.62 }, fill: { power: 0 }, face: { power: 0.25, floor: 0.14 }, env: 0.12, hot: 0.2, exposure: 0.8, motes: 0 };
const office = (s, o) => s.actor('jaya_office', { as: 'jaya', persona: 'jaya', ...o });

export const PART_B = [
  // Jam 10. Rapatnya lengkap, pesertanya yang nggak ada.
  {
    id: 'meeting', world: 'office', mood: 'kantor', patch: { ...LIT, sun: { az: 205, el: 30 } },
    async build(s) {
      const P = s.mark('meeting_present').pos, j = await office(s, { x: P[0] - 0.05, z: P[2], ry: -100 * D, clip: 'talk_a', emotion: 'neutral' });
      const a = 1.5, b = a + len('v12') + 0.45, c = b + 1.75, d = c + 0.75, end = d + len('v13') + 0.95;
      const chairs = [[5.93, 0.75, -2.24], [4.37, 0.75, -3.56], [4.37, 0.75, -2.24]];
      tvScreen(s, (t, { text, box, W, H }) => {
        box(0, 0, W, H, 0, '#F6EFE2'); box(0, 0, 26, H, 0, TEAL);
        text('RAPAT MINGGUAN', 80, 100, 74, TEAL); text('Tim paling rajin', 80, 176, 38, INK, 'left', 600);
        [0.35, 0.5, 0.62, 0.8, 1].forEach((k, i) => { const h = 290 * k * ease((t + 0.6 - i * 0.16) / 0.5); box(90 + i * 170, 530 - h, 120, h, 12, i === 4 ? '#E0A63A' : TEAL); });
      });
      j.look(-1, chairs[1], { head: 0.6 }); j.feel(-1, 'smug', 0.6, 0); j.feel(a - 0.2, 'neutral', 1, 0.2); line(s, 'v12', a, j); j.play(a + 0.7, 'idle', { fade: 0.5 });
      j.look(b, chairs[0]); j.look(b + 0.6, chairs[1]); j.look(b + 1.2, chairs[2]); j.feel(b + 0.2, 'flat', 1, 0.3);
      j.look(c - 0.1, [4.5, 0.8, -3.3], { head: 0.6 }); j.nod(c + 0.1, { times: 1, amp: 7 }); j.feel(d - 0.3, 'smug', 1, 0.3); line(s, 'v13', d, j); j.look(d + 1.1, [5.0, 0.6, -3.0], { head: 0.6 });
      return [
        { dur: b, eye: [3.95, 1.3, -4.5], to: [4.05, 1.27, -4.35], target: [6.35, 1.05, -2.55], mm: 23, lead: 'jaya', patch: { ...LIT, sun: { az: 205, el: 30, power: 3 }, exposure: 0.94 }, labelAt: 'top', label: ['Ruang rapat', '10.00'] },
        { dur: c - b, eye: [5.88, 1.5, -1.15], to: [5.8, 1.46, -1.27], target: [5.08, 0.6, -3.0], mm: 21, lead: null, focus: [4.8, 0.7, -3] },
        { dur: end - c, eye: [5.12, 1.12, -2.3], to: [5.18, 1.12, -2.27], target: (t) => { const p = j.eyePoint(t); return [p[0], p[1] - 0.14, p[2] - 0.06]; }, mm: 27, lead: 'jaya', sunCut: { reach: 1.2 }, patch: { ...LIT, sun: { az: -38, el: 30, power: 3.2 }, exposure: 0.98 } },
      ];
    },
  },
  // Jam 12. AC sekantor buat satu orang.
  {
    id: 'pantry', world: 'office', mood: 'kantor', patch: { ...LIT, sun: { az: -32, el: 30 } }, sunCut: { reach: 1.3 },
    async build(s) {
      const j = await office(s, { x: 5.12, z: 1.85, ry: -80 * D, clip: 'idle', emotion: 'happy' }), up = [4.7, 2.9, 1.75];
      const a = 1.4, k = a + LINES.v14.subs[1].at, end = a + len('v14') + 0.9;
      // Pita kertas di kisi AC, biar kelihatan anginnya kenceng.
      const paper = new THREE.MeshStandardMaterial({ name: 'cloth_ribbon', color: '#E2694A', roughness: 0.8, side: THREE.DoubleSide });
      const strips = [-0.24, -0.08, 0.08, 0.24].map((z, i) => { const g = new THREE.PlaneGeometry(0.05, 0.42, 1, 12); g.translate(0, -0.21, 0); g.rotateY(Math.PI / 2); const m = new THREE.Mesh(g, paper); m.position.set(4.93, 2.885, 1.67 + z); s.group.add(m); return { m, base: g.attributes.position.array.slice(), i }; });
      s.every((t) => { for (const { m, base, i } of strips) { const p = m.geometry.attributes.position; for (let n = 0; n < p.count; n++) { const d = -base[n * 3 + 1] / 0.42; p.setX(n, base[n * 3] - 0.22 * d * d - 0.05 * d * Math.sin(t * 11 + i * 1.7 - d * 5)); p.setY(n, base[n * 3 + 1] * (1 - 0.16 * d)); } p.needsUpdate = true; m.geometry.computeVertexNormals(); } });
      j.look(-1, up, { head: 0.7 }); j.feel(-1, REST, 1, 0); line(s, 'v14', a, j);
      j.feel(k - 0.35, 'smug', 1, 0.3); j.look(k - 0.4, [3.7, 0.95, 2.3], { head: 0.6 }); j.feel(end - 0.7, REST, 1, 0.35); j.look(end - 0.7, up, { head: 0.6 });
      return [
        { dur: k - 0.45, eye: [2.55, 0.72, 1.05], to: [2.72, 0.72, 1.1], target: [5.05, 1.68, 1.75], mm: 23, lead: 'jaya', labelAt: 'top', label: ['Dapur', '12.00'] },
        { dur: end - k + 0.45, eye: [4.02, 1.0, 1.4], to: [4.1, 1.0, 1.44], target: (t) => { const p = j.eyePoint(t); return [p[0], p[1] - 0.12, p[2] - 0.05]; }, mm: 27, lead: 'jaya' },
      ];
    },
  },
  // Jam 3. Lampunya ngira kantor udah kosong.
  {
    id: 'dark', world: 'office', mood: 'kantor', patch: { ...LIT, sun: { az: 78, el: 34, power: 3.4 }, exposure: 1.0 }, sunCut: { reach: 1 },
    async build(s) {
      const j = await office(s), KEYS = [-3.53, 0.98, -2.9], UP = [-2.9, 2.9, -1.7];
      j.sit(-1, s.mark('typing_jaya'), { snap: true, clip: 'typing', floor: 0 }); j.look(-1, KEYS, { head: 0.6, chest: 0.05 }); j.feel(-1, 'neutral', 1, 0);
      deskScreen(s, report());
      const off = 2.7, near = off + 1.0, wave = near + 0.95, on = wave + 1.45, v = on + 0.75, end = v + len('v15') + 0.85;
      sound(s, 'typing', 0, 0.6); sound(s, 'lights_off', off, 0.9); sound(s, 'lights_on', on, 0.9);
      j.play(off + 0.1, 'sit_idle', { fade: 0.25 }); j.feel(off + 0.15, 'surprised', 0.8, 0.15); j.look(off + 0.35, UP, { head: 0.8 }); j.look(near + 0.1, [-4.6, 1.4, -2.2], { head: 0.8 }); j.look(near + 0.55, UP, { head: 0.8 });
      j.feel(near + 0.5, 'annoyed', 0.8, 0.3);
      j.layer(wave, 'wave_big', { mask: 'arm_R', until: on + 0.55, offset: 0.35, speed: 1.15 }); // satu tangan tinggi-tinggi; dua tangan malah mentok di pipi
      j.closePalm('R', wave + 0.1, on + 0.5);
      j.feel(on + 0.15, 'surprised', 0.5, 0.1); j.feel(v - 0.25, 'annoyed', 1, 0.2); j.look(v - 0.2, UP, { head: 0.8 }); line(s, 'v15', v, j); j.look(v + len('v15') + 0.25, KEYS, { head: 0.6 }); j.feel(v + len('v15') + 0.2, 'flat', 1, 0.3);
      const front = { eye: [-2.78, 1.3, -1.8], target: [-3.5, 1.0, -3.45], mm: 28, hide: ['chair_01', 'desk_01'], lead: 'jaya' }, wide = { eye: [1.2, 1.9, 1.2], target: [-2.6, 1.15, -3.0], mm: 23, lead: 'jaya', aperture: 0 };
      const dark = { patch: DARK };
      return [
        { dur: 1.6, ...front, labelAt: 'top', label: ['Meja Jaya', '15.00'] },
        { dur: off - 1.6, ...wide },
        { dur: near - off, ...wide, ...dark },
        { dur: on - near, ...front, ...dark },
        { dur: 0.09, ...front }, { dur: 0.09, ...front, ...dark },
        { dur: end - on - 0.18, ...front },
      ];
    },
  },
  // Jam 5. Laporannya beres, terus teleponnya bunyi.
  {
    id: 'call', world: 'office', mood: 'kantor', patch: { ...LIT, sun: { az: 78, el: 26, color: '#FFD9A0', power: 4 } }, sunCut: { reach: 1 },
    async build(s) {
      const j = await office(s), DOWN = { of: 'hand_R' };
      j.sit(-1, s.mark('typing_jaya'), { snap: true, clip: 'sit_idle', floor: 0 });
      const sent = 0.95, ring = 2.1, pick = ring + 1.35, a = pick + 0.4, b = a + len('v16') + 0.2, c = b + len('v17') + 0.3, d = c + len('v18') + 0.25, e = d + len('v19') + 0.3, f = e + len('v20') + 0.25, g = f + 4.5, h = g - 0.75, bye = h + len('v21'), end = bye + 1.2;
      deskScreen(s, report(sent));
      j.look(-1, [-3.55, 0.8, -2.8], { head: 0.6 }); j.feel(-1, 'neutral', 1, 0); j.feel(sent, 'happy', 1, 0.3); j.nod(sent + 0.3, { times: 2, amp: 6 }); j.look(ring + 0.2, [-3.1, 0.56, -3.1], { head: 0.6 });
      sound(s, 'notif', sent, 0.5); sound(s, 'phone_ring', ring, 0.9);
      const flat = await s.prop('props/hp', [-3.15, 0.575, -3.13], 0); const lying = new PhoneScreen('17.00').attach(flat); flat.rotation.set(-Math.PI / 2, 0, 0.2);
      s.every((t) => { flat.visible = t < pick; lying.voice(t - ring, { name: 'Mas Bos' }); });
      const held = await s.hold(j, 'hp', { at: pick }); s.phones.jaya = held; const hp = new PhoneScreen('17.01').attach(held);
      s.every((t) => { if (t < f) hp.voice(t - pick, { name: 'Mas Bos', live: true }); });
      // Tiap layer ditumpuk sebentar, kalau nggak tangannya sempat jatuh dulu ke meja di antara dua pose.
      const EAR = { mask: 'arm_R', fade: 0.02 }, back = g - 0.12;
      j.layer(pick - 0.05, 'phone_call', { ...EAR, until: f }); j.layer(f - 0.55, 'phone_look', { mask: 'arm_R', until: g + 0.4, fade: 0.35, offset: 0.4, speed: 0.3 });
      j.layer(back, 'phone_call', { ...EAR, until: bye + 0.8 }); j.layer(bye + 0.2, 'phone_look', { mask: 'arm_R', fade: 0.55 });
      const h0 = j.handAt(f + 1.6); // HP-nya ditahan di situ selama layarnya dibaca, biar gambarnya nggak hanyut
      j.pin('hand_R', f - 0.03, g + 0.01, (t) => [h0.pos[0] + 0.002 * Math.sin(t * 1.3), h0.pos[1] + 0.002 * Math.sin(t * 0.9), h0.pos[2]], { quat: new THREE.Quaternion(...h0.quat), fade: 0.03 });
      j.look(pick - 0.06, [-3.55, 0.98, -2.1], { head: 0.4, dur: 0 }); j.feel(pick, 'neutral', 1, 0); line(s, 'v16', a, null, 'call'); j.feel(a + 0.9, 'happy', 1, 0.3);
      j.feel(b, 'smug', 0.9, 0.3); line(s, 'v17', b, j); line(s, 'v18', c, null, 'call'); j.feel(c + 0.4, 'neutral', 1, 0.3); j.feel(c + 1.7, 'surprised', 0.8, 0.25); // baru denger kata WFH
      j.feel(d - 0.05, 'worried', 0.8, 0.3); line(s, 'v19', d, j); j.look(d + LINES.v19.subs[1].at, [-3.75, 1.0, 0.0], { head: 0.6 }); j.look(e + 0.3, [-3.55, 0.98, -2.1], { head: 0.4 });
      line(s, 'v20', e, null, 'call'); j.feel(e + 0.9, 'flat', 1, 0.3); j.feel(e + 1.9, 'worried', 0.9, 0.4); j.look(f - 0.35, DOWN, { head: 0.35, chest: 0 }); j.feel(f, 'surprised', 1, 0.2);
      j.look(back, [-3.2, 0.7, -2.4], { head: 0.4, dur: 0 }); line(s, 'v21', h, j); j.feel(h + 2.0, 'shy', 1, 0.5); j.nod(h + LINES.v21.subs[1].at, { times: 1, amp: 7 }); j.nod(h + LINES.v21.subs[2].at, { times: 1, amp: 11, period: 0.8 });
      sound(s, 'call_end', bye + 0.4, 0.5); j.look(bye + 0.4, DOWN, { head: 0.35, chest: 0 }); j.feel(bye + 0.7, 'flat', 1, 0.4);
      const front = { eye: [-2.78, 1.24, -1.9], to: [-2.82, 1.22, -2.0], target: eye(j, -0.14), mm: 30, hide: ['chair_01', 'desk_01'], lead: 'jaya' };
      return [
        { dur: 1.4, eye: [-4.12, 1.14, -3.24], to: [-4.06, 1.13, -3.2], target: [-3.52, 0.86, -2.78], mm: 25, labelAt: 'top', label: ['Meja Jaya', '17.00'], focus: [-3.6, 0.78, -2.8], aperture: 0.006 },
        { dur: ring - 1.4, ...front },
        { dur: pick - ring, eye: [-3.17, 1.0, -3.42], to: [-3.17, 0.97, -3.38], target: [-3.15, 0.57, -3.12], mm: 38, patch: { ...LIT, sun: { az: 78, el: 26, color: '#FFD9A0', power: 2.6 }, exposure: 0.88 }, focus: [-3.15, 0.57, -3.13] },
        { dur: b - 0.05 - pick, ...front },
        { dur: c - b - 0.05, ...front, eye: [-2.95, 1.12, -2.3], to: [-2.97, 1.12, -2.33], mm: 29 },
        { dur: e - 0.1 - c + 0.1, ...front, eye: [-4.38, 1.1, -2.3], to: [-4.3, 1.1, -2.36], mm: 25, hide: [], patch: { ...LIT, sun: { az: -20, el: 26, color: '#FFD9A0', power: 4 } } }, // mejanya kosong semua di belakang dia
        { dur: f - e + 0.1, ...front, mm: 34 },
        { dur: g - f, phone: 'jaya', settle: 1.6, dist: 0.26, lean: [-0.085, 0.05], mm: 33, aperture: 0.0022, push: 0.08, lead: 'jaya', paint: (t) => hp.groupChat(t - f) },
        { dur: end - g, ...front },
      ];
    },
  },
  // 17.20. Pelajaran hari ini: baca grup.
  {
    id: 'leave', world: 'office', mood: 'kantor', patch: { ...LIT, sun: { az: 130, el: 26, color: '#FFC88A', power: 4 } }, sunCut: { at: [-3.2, 0, 3.8], reach: 1.6 },
    async build(s) {
      const j = await office(s, { x: -3.75, z: 0.5, ry: 0, emotion: 'tired' }), g = await s.actor('npc_satpam', { as: 'guard', x: -2.75, z: 4.3, ry: -145 * D, clip: 'idle_hips', emotion: 'neutral' });
      const stop = j.walk(-2.3, [[-3.65, 3.25]], { clip: 'walk_tired', speed: 0.8, from: [-3.75, 0.4], easeIn: 0.5, easeOut: 1.0 });
      const a = Math.max(0.6, stop - LINES.v22.subs[0].at - 0.5), b = a + len('v22') + 0.55, end = b + len('v23') + 0.5;
      g.look(-1, j); j.look(-1, [-3.6, 0.5, 5]); line(s, 'v22', a, g); g.feel(a + 0.6, 'smug', 0.8, 0.4); j.look(a + 1.2, g); j.turn(stop + 0.1, 35 * D);
      j.feel(b - 0.2, 'flat', 1, 0.3); line(s, 'v23', b, j); j.feel(b + 1.3, 'shy', 1, 0.4); g.feel(b + 1.8, 'laugh', 0.8, 0.4); g.nod(end - 0.4, { times: 2 });
      j.look(end + 0.3, g); j.nod(end + 0.7, { times: 1, amp: 11, period: 0.9 }); j.feel(end + 0.6, 'happy', 0.8, 0.4); g.nod(end + 1.4, { times: 1, amp: 9, period: 0.9 }); g.play(end + 1.9, 'laugh', { fade: 0.4, then: 'idle_hips' });
      return [
        { dur: b - 0.2, eye: [-2.72, 1.12, 1.5], to: [-2.75, 1.12, 1.7], target: [-3.22, 0.98, 4.1], mm: 24, lead: 'guard', labelAt: 'top', label: ['Pintu kantor', '17.20'] },
        { dur: end - b + 0.2, eye: [-3.35, 1.1, 4.45], to: [-3.37, 1.1, 4.37], target: eye(j, -0.12), mm: 27, lead: 'jaya' },
        { dur: 3.8, eye: [-0.9, 1.15, 2.4], to: [-0.6, 1.3, 1.9], target: [-3.2, 0.95, 3.9], targetTo: [-3.2, 1.7, 3.9], mm: 24, ease: true, title: 0.9, aperture: 0, lead: 'jaya', hide: ['ceiling_lights'] },
      ];
    },
  },
];
