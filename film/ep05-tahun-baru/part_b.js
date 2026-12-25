// part_b.js: paruh kedua "Tahun Baru". Ketiduran, ketinggalan, ditelepon Ibu, lalu satu kembang api yang telat.
import * as THREE from 'three';
import { ss } from '/core/lib.js';
import { PhoneScreen } from './phone.js';
import { LINES, D, len, eye, line, sound } from './shared.js';
import { NIGHT, ROOF, SKY, setRoof, seat, feetOf } from './roof.js';
import { fireworks, leftoverSmoke } from './fireworks.js';

const CORAL = '#FF6A4E', GOLD = '#FFB54A', TEAL = '#3FE0C4', PINK = '#FF7FB8', BLUE = '#6FA8FF', LIME = '#B9E86A';
const ASLEEP = { blink_L: 1, blink_R: 1, smile: 0.15 }, SNORING = { blink_L: 1, blink_R: 1, mouth_A: 0.75, brow_up: 0.15 }, DROWSY = { blink_L: 0.62, blink_R: 0.62, brow_up: 0.25 };
const YAWN = { blink_L: 0.9, blink_R: 0.9, mouth_A: 1, mouth_O: 0.3, brow_up: 0.5 };
/** Detik kalimat ke-n di dalam satu dialog mulai diucapkan. */
const sentenceAt = (id, n) => LINES[id].subs[n].at;
const up01 = (t, a, b) => ss(Math.max(0, Math.min(1, (t - a) / (b - a))));

/**
 * Kepala terkulai. Tatapan bawaan cuma bisa nunduk dan noleh, sedangkan orang ketiduran kepalanya miring,
 * jadi leher dan kepalanya diputar lagi sesudah posenya jadi. keys: [detik, miring, nunduk] (derajat, miring + = ke kanan layar).
 */
function slump(a, keys, breath = 1.6) {
  const base = a.update.bind(a), q = new THREE.Quaternion(), pw = new THREE.Quaternion(), e = new THREE.Euler();
  a.update = (t) => {
    base(t);
    let k = 0; while (k + 1 < keys.length && keys[k + 1][0] <= t) k++;
    const A = keys[k], B = keys[Math.min(k + 1, keys.length - 1)], w = A === B ? 0 : ss((t - A[0]) / (B[0] - A[0])), roll = A[1] + (B[1] - A[1]) * w, pit = A[2] + (B[2] - A[2]) * w;
    const deep = Math.min(1, (Math.abs(roll) + Math.abs(pit)) / 12); if (deep < 1e-3) return a;
    const yaw = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), a.rootAt(t).yaw);
    a.group.updateWorldMatrix(true, true);
    for (const [bone, share] of [['neck', 0.4], ['head', 0.6]]) {
      const b = a.rig.bones[a.rig.id[bone]]; b.parent.updateWorldMatrix(true, false); b.parent.getWorldQuaternion(pw);
      q.setFromEuler(e.set((pit + breath * deep * Math.sin(t * 1.55 + a.seed)) * share * D, 0, -roll * share * D)); q.premultiply(yaw).multiply(yaw.clone().invert());
      b.quaternion.premultiply(pw.clone().invert().multiply(q).multiply(pw)); b.updateMatrixWorld(true);
    }
    return a;
  };
}

/**
 * Tempelin HP ke kuping. Klip phone_call dibuat buat kepala yang diam, jadi HP-nya ngambang sejengkal dan ketinggalan
 * tiap dia noleh. Di sini letak tangan disimpan relatif ke kepala lalu dirapatkan, jadi HP ikut ke mana pun dia lihat.
 */
function phoneToEar(a, at, until, ref, gap = 0.064) {
  const Q = (n) => n.getWorldQuaternion(new THREE.Quaternion()), P = (n) => n.getWorldPosition(new THREE.Vector3());
  a.update(ref); a.group.updateWorldMatrix(true, true);
  const h = a.sockets.head.node, m = a.sockets.hand_R.node, inv = Q(h).invert(), off = P(m).sub(P(h)).applyQuaternion(inv); off.x += gap;
  const bone = a.rig.bones[a.rig.id.head], rel = Q(bone).invert().multiply(Q(m)), arr = (x) => new THREE.Quaternion().fromArray(x);
  a.pin('hand_R', at, until, { of: 'head', pos: off.toArray() }, { fade: 0.5, quat: (t) => arr(a.rootAt(t).q).multiply(arr(a.rig.quat('head'))).multiply(rel) });
}

/** Panggilan suara biasa: nama, jam jalan, tombol tutup. Yang di phone.js semuanya video call. */
class VoiceScreen extends PhoneScreen {
  portrait(y, r) {
    const g = this.g, c = this.canvas.width / 2; this.dot(c, y, r, '#F3E3C7'); g.save(); g.beginPath(); g.arc(c, y, r, 0, 7); g.clip();
    this.dot(c, y - 0.1 * r, 0.69 * r, '#FFF8EA'); this.box(c - 0.79 * r, y + 0.27 * r, 1.58 * r, 1.1 * r, 0.53 * r, '#FFF8EA'); this.dot(c, y - 0.08 * r, 0.49 * r, '#CF9163');
    for (const s of [-1, 1]) this.dot(c + s * 0.17 * r, y - 0.08 * r, 0.06 * r, '#3A302C');
    g.strokeStyle = '#3A302C'; g.lineWidth = 0.04 * r; g.lineCap = 'round'; g.beginPath(); g.arc(c, y + 0.04 * r, 0.14 * r, 0.3, Math.PI - 0.3); g.stroke(); g.restore();
  }
  back(color) { this.g.globalAlpha = 1; this.g.fillStyle = color; this.g.fillRect(0, 0, this.canvas.width, this.canvas.height); this.bar('#FBF3E2'); }
  ring(u, tap) {
    const g = this.g, c = this.canvas.width / 2, p = up01(u, tap, tap + 0.14), t = { color: '#FBF3E2', align: 'center' }; this.back('#2F4A5E');
    this.text('Panggilan masuk', c, 128, 36, { ...t, weight: 600, alpha: 0.85 }); this.text('Ibu', c, 214, 108, { ...t, weight: 800 });
    for (let i = 0; i < 3; i++) { const q = (u * 0.8 + i / 3) % 1; g.globalAlpha = (1 - q) * 0.35; this.dot(c, 410, 115 + q * 100, '#BFE3C6'); } g.globalAlpha = 1; this.portrait(410, 115);
    const hop = -16 * (1 - Math.abs(Math.sin(u * 4))) * (1 - p); this.dot(150, 630, 70, '#C9543F'); this.handset(150, 630, 1, '#FBF3E2', Math.PI * 0.75);
    this.dot(450, 630 + hop, 70 * (1 - 0.16 * p), '#6FAE5C'); this.handset(450, 630 + hop, 1, '#FBF3E2', Math.sin(u * 34) * 0.16 * (Math.sin(u * 5) > 0 ? 1 : 0));
    this.text('Tolak', 150, 728, 32, { ...t, weight: 600 }); this.text('Angkat', 450, 728, 32, { ...t, weight: 600 }); this.done();
  }
  talk(sec, end = -1) {
    const c = this.canvas.width / 2, t = { color: '#FBF3E2', align: 'center' }, off = end >= 0, s = Math.max(0, Math.floor(sec)); this.back(off ? '#26221F' : '#2F4A5E');
    this.text('Ibu', c, 230, 124, { ...t, weight: 800 }); this.text(`${String(Math.floor(s / 60)).padStart(2, '0')}.${String(s % 60).padStart(2, '0')}`, c, 350, 54, { ...t, weight: 600, alpha: 0.9 }); this.portrait(640, 150);
    if (off) this.text('Panggilan selesai', c, 440, 46, { ...t, weight: 800, alpha: up01(end, 0.1, 0.35) });
    this.dot(c, 890, off && end < 0.2 ? 66 : 76, off ? '#6B5F58' : '#C9543F'); this.handset(c, 890, 1.1, '#FBF3E2', Math.PI * 0.75); this.done();
  }
}

/** Dua-duanya di kursi masing-masing, tanpa ransel. */
async function duo(s, clipJ = 'sit_idle') {
  await setRoof(s);
  const u = await s.actor('ucup'), j = await s.actor('jaya'); j.show('prop_backpack', false); seat(u, 'ucup'); seat(j, 'jaya', clipJ); return { u, j };
}
const SPOT = [-0.52, -8.06]; // Bu Endang berdiri di antara dua kursi, mukanya pas di celah kepala mereka
// Noleh ke Bu Endang cukup setengah: dia di belakang, dan kepala segede ini bakal saling nabrak kalau diputar penuh.
const NEAR_HER = [-0.52, 9.75, -7.25];
const LOW = { eye: [-0.52, 9.32, -4.25], target: [-0.52, 11.0, -7.3], mm: 18, lead: 'jaya', aperture: 0.002 };
// Waktu kembang apinya jalan, lampu hangatnya diredupkan dikit supaya warna ledakannya kebaca di badan dan lantai.
const DIM = { ...NIGHT.patch, key: { ...NIGHT.patch.key, power: 24 } };

export const PART_B = [
  // 4. Yang ditunggu tiga jam, dilewatin sambil ngorok.
  {
    id: 'asleep', ...NIGHT,
    async build(s) {
      const { u, j } = await duo(s);
      const a = 1.3, b = a + len('w15') + 0.35, out = b + len('w16') + 0.15, m = out + 1.6, end = m + 8.3;
      u.feel(-1, DROWSY, 1, 0); j.feel(-1, DROWSY, 1, 0); u.look(-1, SKY, { head: 0.5 }); j.look(-1, SKY, { head: 0.45 });
      u.feel(0.35, YAWN, 1, 0.45); u.feel(a - 0.1, DROWSY, 1, 0.3); u.look(a + 0.5, j, { head: 0.75 }); line(s, 'w15', a, u);
      j.nod(a + 1.2, { times: 1, amp: 13, period: 1.5 }); j.look(b - 0.35, feetOf('jaya', 1.6), { head: 0.55 }); line(s, 'w16', b, j); j.feel(b + 1.2, ASLEEP, 1, 0.7);
      u.look(b + 0.4, SKY, { head: 0.5 }); u.feel(b + 1.7, ASLEEP, 1, 0.8); u.feel(out + 0.5, SNORING, 1, 0.8); j.look(out - 0.2, null); u.look(out, null);
      // Jaya terkulai ke arah Ucup, Ucup mendongak. Di letusan paling gede Jaya cuma kedut, terus lanjut tidur.
      const boom = m + 5.1;
      slump(j, [[b + 1.2, 0, 0], [b + 2.3, -5, 14], [b + 2.7, -4, 6], [out + 0.6, -21, 13], [boom + 0.08, -21, 13], [boom + 0.24, -12, 4], [boom + 1.3, -22, 14]]);
      slump(u, [[b + 1.9, 0, 0], [out + 0.7, 13, -13], [boom + 0.35, 13, -13], [boom + 0.8, 16, -16]]);
      sound(s, 'snore', out + 0.6, 0.8); sound(s, 'snore', m + 2.7, 0.5); sound(s, 'snore', m + 6.4, 0.6);
      const z = -72, B = (dt, x, y, kind, color, size, o = {}) => ({ at: m + dt, pos: [x, y, z + (o.dz ?? 0)], kind, color, size: size * 1.25, ...o });
      fireworks(s, [
        B(0.1, -3, 72, 'peony', CORAL, 25, { inner: GOLD, rise: 1.35 }),
        B(0.95, -27, 60, 'ring', TEAL, 19), B(1.35, 24, 64, 'peony', PINK, 20, { launch: false }),
        B(2.15, 4, 80, 'willow', GOLD, 30),
        B(2.9, -26, 82, 'peony', BLUE, 21, { inner: '#FFF0CC' }), B(3.2, 26, 52, 'small', LIME, 10), B(3.45, 17, 48, 'small', CORAL, 9), B(3.8, 28, 80, 'palm', CORAL, 24, { launch: false }),
        B(4.45, -20, 58, 'ring', PINK, 18, { launch: false }),
        B(5.1, 0, 76, 'willow', GOLD, 36, { inner: CORAL, power: 1.2, lit: 1.35 }), B(5.25, -30, 74, 'peony', TEAL, 20, { quiet: true }), B(5.35, 30, 72, 'peony', PINK, 20, { quiet: true }),
        B(5.95, -14, 92, 'peony', CORAL, 20, { launch: false }), B(6.3, 16, 94, 'ring', BLUE, 19, { launch: false }), B(6.6, -25, 54, 'small', LIME, 10), B(6.8, 26, 56, 'small', GOLD, 10), B(7.1, -6, 62, 'palm', GOLD, 26, { launch: false }),
      ], { seed: 41 });
      sound(s, 'firework_far', m + 1.8, 0.4); sound(s, 'firework_far', m + 4.0, 0.4); sound(s, 'firework_far', m + 7.6, 0.5);
      return [
        { dur: a - 0.15, eye: [1.1, 9.72, -4.5], to: [1.0, 9.7, -4.6], target: [-0.52, 9.7, -7.3], mm: 23, lead: 'jaya', labelAt: 'top', label: ['Jam 23.50'] },
        { dur: b - a - 0.1, eye: [-0.60, 9.7, -5.5], to: [-0.62, 9.7, -5.62], target: eye(u, -0.08), mm: 28, lead: 'ucup' },
        { dur: b + 2.3 - b + 0.25, eye: [0.35, 9.62, -5.6], to: [0.31, 9.62, -5.7], target: eye(j, -0.1), mm: 28, lead: 'jaya' },
        { dur: m - 0.75 - b - 2.3, eye: [-0.52, 9.55, -4.95], to: [-0.52, 9.55, -5.05], target: [-0.52, 9.5, -7.3], mm: 24, lead: 'jaya' },
        { dur: 3.4, ...LOW, patch: DIM, to: [-0.52, 9.28, -4.0] },
        { dur: 2.0, patch: DIM, eye: [-0.52, 9.5, -5.35], to: [-0.52, 9.5, -5.5], target: [-0.52, 9.62, -7.3], mm: 24, lead: 'jaya' },
        { dur: end - m - 4.65, ...LOW, patch: DIM, eye: [-0.52, 9.35, -4.1], to: [-0.52, 9.7, -2.6], targetTo: [-0.52, 11.5, -7.3], ease: true },
      ];
    },
  },
  // 5. Kelewatan.
  {
    id: 'missed', ...NIGHT,
    async build(s) {
      const { u, j } = await duo(s), e = await s.actor('endang', { x: -3.4, z: -7.98, ground: () => ROOF, ry: 90 * D, emotion: 'neutral' });
      leftoverSmoke(s);
      const stop = e.walk(-1.2, [[SPOT[0], SPOT[1]]], { clip: 'walk', speed: 1.0, from: [-3.15, -7.98], face: 0 });
      const a = stop + 0.25, b = a + len('w17') + 0.55, wake = b + 0.42, c = b + len('w18') + 0.15, d = c + len('w19') + 0.7, end = d + len('w20') + 2.3;
      sound(s, 'footsteps_up', 0, 0.7); sound(s, 'snore', 0.5, 0.7); sound(s, 'snore', a + 1.2, 0.45);
      slump(j, [[-1, -7, 17], [wake, -7, 17], [wake + 0.16, 3, -5], [wake + 0.5, 0, 0]]); slump(u, [[-1, -9, -13], [wake + 0.12, -9, -13], [wake + 0.28, -3, 6], [wake + 0.62, 0, 0]]);
      u.feel(-1, SNORING, 1, 0); j.feel(-1, ASLEEP, 1, 0);
      e.look(0.3, u, { head: 0.7, chest: 0 }); e.look(a - 0.2, j, { head: 0.7 }); e.feel(a, 'warm', 1, 0.3); line(s, 'w17', a, e); e.nod(a + 0.7, { times: 2, amp: 5, shake: true, period: 0.5 }); e.look(a + 1.9, u, { head: 0.7 });
      // Tarik napas dulu, baru teriak.
      e.feel(b - 0.4, { mouth_O: 0.5, brow_up: 0.8 }, 1, 0.2); e.look(b - 0.35, [-0.52, 9.9, -4], { head: 0.6 }); e.feel(b, 'angry', 0.55, 0.12); line(s, 'w18', b, e); e.feel(b + len('w18') + 0.1, 'flat', 0.7, 0.3);
      for (const [q, dt] of [[j, 0], [u, 0.13]]) { q.feel(wake + dt, 'surprised', 1, 0.08); q.layer(wake + dt, 'surprised', { mask: 'arms', until: wake + dt + 1.3, fade: 0.14, weight: 0.75 }); }
      j.look(wake + 0.3, [1.5, 9.4, -5], { head: 0.7 }); j.look(wake + 1.0, u, { head: 0.5 }); u.look(wake + 0.35, [-3, 9.6, -5], { head: 0.7 }); u.look(wake + 1.1, j, { head: 0.5 }); j.look(wake + 1.9, NEAR_HER, { head: 0.6 }); u.look(wake + 2.1, NEAR_HER, { head: 0.6 });
      u.look(c - 0.45, SKY, { head: 0.9 }); u.feel(c - 0.3, 'scared', 0.9, 0.15); line(s, 'w19', c, u); u.look(c + 0.55, [-4, 14, -2], { head: 0.8 }); j.look(c + 0.1, SKY, { head: 0.8 }); j.feel(c + 0.1, 'worried', 1, 0.3);
      u.look(d - 0.2, NEAR_HER, { head: 0.6 }); j.look(d + 0.1, NEAR_HER, { head: 0.6 }); e.feel(d - 0.3, 'happy', 0.8, 0.4); e.look(d, SKY, { head: 0.5 }); line(s, 'w20', d, e); e.nod(d + 1.3, { times: 2, amp: 6 });
      // Heningnya: lihat langit kosong, terus saling lihat, datar.
      const f = d + len('w20'); u.feel(f - 0.7, 'flat', 1, 0.5); j.feel(f - 0.5, 'flat', 1, 0.5); u.look(f + 0.05, SKY, { head: 0.8 }); j.look(f + 0.2, SKY, { head: 0.8 }); j.look(f + 1.25, u, { head: 0.55 }); u.look(f + 1.4, j, { head: 0.55 }); e.look(f + 0.9, j, { head: 0.5 });
      const three = { eye: [-0.52, 9.55, -4.85], target: [-0.52, 9.58, -7.4], mm: 24, lead: 'jaya' };
      return [
        { dur: a - 0.1, ...LOW, to: [-0.52, 9.34, -4.45], targetTo: [-0.52, 10.6, -7.3], labelAt: 'top', label: ['Jam 00.20'] },
        { dur: b - 0.45 - a + 0.1, eye: [-0.58, 9.8, -5.75], to: [-0.58, 9.8, -5.9], target: eye(e, -0.08), mm: 28, lead: 'endang' },
        { dur: c - 0.3 - b + 0.45, ...three, eye: [-0.52, 9.55, -5.0] },
        { dur: d - 0.15 - c + 0.3, eye: [-0.62, 9.62, -5.65], target: eye(u, -0.08), mm: 27, lead: 'ucup' },
        { dur: len('w20') + 0.15, eye: [-0.46, 9.72, -5.75], to: [-0.47, 9.72, -5.82], target: eye(e, -0.08), mm: 27, lead: 'endang' },
        { dur: end - f, ...three, to: [-0.52, 9.55, -5.0] },
      ];
    },
  },
  // 6. Bohong kecil, lalu janji yang beneran.
  {
    id: 'mom_call', ...NIGHT,
    async build(s) {
      const { u, j } = await duo(s, 'sit_phone'), e = await s.actor('endang', { x: SPOT[0], z: SPOT[1], y: ROOF, ry: 0, clip: 'idle_hips', emotion: 'neutral' });
      leftoverSmoke(s, { amount: 0.16 });
      const h = await s.hold(j, 'hp'); s.phones.jaya = h; const hp = new VoiceScreen('00.24').attach(h);
      const tap = 1.35, on = tap + 0.2, a = 2.7, b = a + len('w21') + 0.8, c = b + len('w22') + 1.25, d = c + len('w23') + 0.6, g = d + len('w24') + 0.45, w = g + len('w25') + 0.35, bye = w + len('w26') + 0.4, close = bye + 0.85, end = close + 0.9;
      sound(s, 'phone_ring', 0.1, 0.8); sound(s, 'call_end', close, 0.5);
      j.play(-1, 'sit_phone', { fade: 0, offset: 0.4, speed: 0.3 }); j.layer(on, 'phone_call', { mask: 'arm_R', until: bye + 0.4, fade: 0.5 }); j.play(on, 'sit_idle', { fade: 0.5 }); j.play(bye - 0.1, 'sit_phone', { fade: 0.5, offset: 0.4, speed: 0.3 });
      phoneToEar(j, on + 0.1, bye + 0.35, on + 1.4);
      j.look(-1, { of: 'hand_R' }, { head: 0.3, chest: 0 }); j.feel(-1, 'surprised', 0.4, 0); j.feel(0.5, 'warm', 1, 0.4); u.look(-1, { of: 'hand_R' }, { head: 0 }); u.look(0.1, j, { head: 0.6 });
      j.look(on - 0.05, [1.9, 9.4, -5.6], { head: 0.6 }); line(s, 'w21', a, null, 'call'); j.feel(a + 0.3, 'happy', 0.8, 0.4); u.look(a + 0.6, [-1.6, 9.6, -4], { head: 0.5 });
      // Pertanyaannya nyampe, senyumnya macet sebentar, baru dia lihat langit.
      const ask = a + sentenceAt('w21', 1); j.feel(ask + 0.9, 'worried', 0.6, 0.35); j.look(ask + 1.3, [-0.95, 9.45, -5.7], { head: 0.5 }); u.look(ask + 1.2, j, { head: 0.7 }); u.feel(ask + 1.2, 'worried', 0.6, 0.3);
      j.look(b - 0.45, [0.5, 14, -1], { head: 0.75 }); j.feel(b - 0.15, 'warm', 0.9, 0.4); line(s, 'w22', b, j); j.feel(b + len('w22') + 0.05, 'sad', 0.4, 0.5);
      u.feel(b + 0.8, 'warm', 1, 0.5); line(s, 'w23', c, null, 'call'); j.look(c + 0.3, [1.1, 8.9, -5.9], { head: 0.45 }); j.feel(c + 0.7, 'sad', 0.6, 0.5); u.look(c + 0.4, [-1.9, 8.8, -5.8], { head: 0.45 });
      j.feel(d - 0.35, 'warm', 1, 0.5); j.look(d - 0.2, [1.9, 9.5, -5.5], { head: 0.6 }); line(s, 'w24', d, j); j.nod(d + 0.1, { times: 1, amp: 7, period: 0.7 }); j.nod(d + 1.7, { times: 1, amp: 6, period: 0.8 }); j.feel(d + 1.6, 'happy', 0.9, 0.5);
      line(s, 'w25', g, null, 'call'); u.look(d + 1.4, j, { head: 0.6 }); u.feel(d + 1.4, 'happy', 0.8, 0.5); j.nod(g + 1.0, { times: 2, amp: 5 }); j.feel(g + 0.6, 'happy', 1, 0.4);
      line(s, 'w26', w, j); j.nod(w + 0.9, { times: 1, amp: 11, period: 1.1 });
      j.look(bye + 0.05, { of: 'hand_R' }, { head: 0.3, chest: 0 }); j.feel(bye + 0.3, 'warm', 1, 0.4);
      // Bu Endang ikut denger. Waktu Jaya bilang "bagus banget", dia sama Ucup lirik-lirikan, tapi nggak ada yang bocorin.
      e.look(-1, j, { head: 0.6 }); e.feel(0.4, 'warm', 0.8, 0.4); e.feel(b + 0.9, 'surprised', 0.4, 0.25); e.look(b + 1.2, u, { head: 0.7 }); u.look(b + 1.35, [-0.6, 9.75, -7.3], { head: 0.35 }); e.feel(b + 2.0, 'warm', 1, 0.4); e.look(c + 0.3, j, { head: 0.6 }); e.feel(d + 1.5, 'happy', 0.9, 0.5);
      const face = { eye: [0.42, 9.6, -5.5], to: [0.37, 9.6, -5.62], target: eye(j, -0.1), mm: 28, lead: 'jaya' };
      const screen = { phone: 'jaya', settle: 0.1, dist: 0.27, lift: 0.022, lean: [-0.03, 0.03], mm: 32, aperture: 0.003, push: 0.05, lead: 'jaya' };
      return [
        { dur: on, ...screen, settle: 0.6, paint: (t) => hp.ring(t, tap) },
        { dur: ask + 0.4 - on, eye: [-0.42, 9.62, -4.75], to: [-0.42, 9.62, -4.88], target: [-0.48, 9.55, -7.3], mm: 25, lead: 'jaya', paint: (t) => hp.talk(t - tap) },
        { dur: b - 0.05 - ask - 0.4, ...face },
        { dur: c - 1.05 - b + 0.05, eye: [0.62, 9.25, -5.7], to: [0.58, 9.25, -5.75], target: eye(j, 0.12), mm: 24, lead: 'jaya' },
        { dur: 1.0, eye: [-0.5, 10.6, -6.2], target: [-0.6, 13.6, -11], targetTo: [-0.5, 13.9, -11], mm: 20, lead: 'jaya', aperture: 0 },
        { dur: d - 0.15 - c + 0.05, eye: [-0.72, 9.62, -5.0], to: [-0.69, 9.62, -5.1], target: [-0.32, 9.55, -7.3], mm: 26, lead: 'jaya' },
        { dur: g + 0.5 - d + 0.15, ...face, eye: [0.38, 9.62, -5.72], to: [0.33, 9.62, -5.85] },
        { dur: w - 0.1 - g - 0.5, eye: [-0.42, 9.62, -4.95], to: [-0.42, 9.62, -5.08], target: [-0.48, 9.55, -7.3], mm: 25, lead: 'ucup' },
        { dur: close - 0.25 - w + 0.1, ...face },
        { dur: end - close + 0.25, ...screen, settle: 0.7, paint: (t) => hp.talk(Math.min(t, close) - tap, t - close) },
      ];
    },
  },
  // 7. Satu yang telat.
  {
    id: 'last_one', ...NIGHT,
    async build(s) {
      const { u, j } = await duo(s), e = await s.actor('endang', { x: SPOT[0], z: SPOT[1], y: ROOF, ry: 0, clip: 'idle_hips', emotion: 'warm' });
      leftoverSmoke(s, { amount: 0.14 });
      const a = 0.9, boom = a + len('w27') + 0.95, b = boom + 2.5, c = b + len('w28') + 0.45, t1 = c + len('w29') + 0.7, P = [1, 62, 62];
      fireworks(s, [{ at: boom, pos: P, from: [6, 14, 58], kind: 'willow', color: GOLD, inner: CORAL, size: 30, rise: 1.9, trail: 3, life: 5.6, power: 1.15, lit: 1.5 }], { seed: 77, ambient: 0.4, light: 0.62 });
      // Pas kameranya di belakang mereka, itu persis tempat Bu Endang berdiri.
      const back = a + len('w27') - 0.1; s.nodes.push([e.group, (t) => t < back || t >= boom + 1.3]);
      u.look(-1, [-1.5, 9.8, -3], { head: 0.5 }); j.look(-1, feetOf('jaya', 1.3), { head: 0.5 }); e.look(-1, [2, 12, 4], { head: 0.4 }); j.feel(-1, 'warm', 0.8, 0); u.feel(-1, 'neutral', 1, 0);
      u.look(a - 0.45, P, { head: 0.9 }); u.feel(a - 0.3, 'surprised', 1, 0.15); line(s, 'w27', a, u); u.layer(a - 0.1, 'point', { mask: 'arm_R', until: a + 1.9, fade: 0.3 });
      j.look(a + 0.6, u, { head: 0.6 }); j.look(a + 1.3, P, { head: 0.9 }); e.look(a + 1.0, P, { head: 0.8 }); j.feel(a + 1.2, 'surprised', 0.5, 0.3);
      for (const [q, dt] of [[u, 0.1], [j, 0.22], [e, 0.3]]) { q.feel(boom + dt, { smile: 0.7, brow_up: 0.7, mouth_O: 0.25 }, 1, 0.35); q.feel(boom + 1.7 + dt, 'happy', 0.9, 0.6); }
      j.look(b - 0.3, u, { head: 0.5 }); j.feel(b - 0.2, 'warm', 1, 0.3); line(s, 'w28', b, j); u.look(b + 0.7, j, { head: 0.8 }); line(s, 'w29', c, u); u.feel(c - 0.2, 'happy', 1, 0.3); u.nod(c + 0.2, { times: 1, amp: 7 }); j.feel(c + 1.1, 'happy', 1, 0.4); j.nod(c + 1.6, { times: 1, amp: 6 });
      u.look(t1 + 0.1, SKY, { head: 0.7 }); j.look(t1 + 0.35, SKY, { head: 0.7 }); e.look(b + 0.3, u, { head: 0.4 }); e.look(t1 + 0.2, SKY, { head: 0.6 });
      const three = { eye: [-0.52, 9.5, -4.85], target: [-0.52, 9.62, -7.4], mm: 24, lead: 'jaya' };
      return [
        { dur: a + len('w27') - 0.1, eye: [-0.62, 9.6, -4.75], to: [-0.62, 9.6, -4.88], target: [-0.55, 9.62, -7.3], mm: 24, lead: 'ucup' },
        { dur: boom + 1.3 - a - len('w27') + 0.1, eye: [-0.52, 9.72, -8.42], target: [-0.45, 12.0, -4.4], mm: 19, lead: 'jaya', aperture: 0 },
        { dur: b - 0.25 - boom - 1.3, ...three, patch: DIM, to: [-0.52, 9.5, -5.15] },
        { dur: c - 0.15 - b + 0.25, eye: [-0.62, 9.62, -5.5], target: eye(j, -0.1), mm: 27, lead: 'jaya' },
        { dur: t1 - c + 0.15, eye: [-0.3, 9.66, -5.5], target: eye(u, -0.1), mm: 27, lead: 'ucup' },
        { dur: 3.8, eye: [-0.52, 9.5, -4.6], to: [-0.52, 9.9, -2.7], target: [-0.52, 10.2, -7.3], targetTo: [-0.52, 11.2, -7.3], mm: 22, ease: true, title: 0.9, aperture: 0, lead: 'jaya' },
      ];
    },
  },
];
