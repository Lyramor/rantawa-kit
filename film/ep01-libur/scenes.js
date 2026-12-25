// scenes.js: naskah episode 1, "Libur". Panjang tiap potongan mengikuti
// rekaman dialognya, jadi kalau suaranya diganti, gambarnya ikut menyesuaikan.

import * as THREE from 'three';
import { PhoneScreen } from './phone.js';
import { GRIPS, drink } from './engine/props.js';

export const LINES = await (await fetch('voice/lines.json')).json();
const D = Math.PI / 180, len = (id) => LINES[id].dur;
const eye = (a, dy = 0) => (t) => { const p = a.eyePoint(t); return [p[0], p[1] + dy, p[2]]; };

/** Ucapkan satu baris. Tanpa tokoh berarti narasi atau suara dari luar layar. Mengembalikan detik selesai. */
const line = (s, id, at, actor = null, fx = null) => {
  (s.lines ??= []).push({ id, at, fx });
  const { dur, env, visemes } = LINES[id];
  if (actor) actor.say(at, { dur, env, visemes });
  return at + dur;
};
/** Bibir pengganti ikut kalimat yang sama, tanpa mencatat suaranya dua kali. */
const mimic = (a, id, at) => { const { dur, env, visemes } = LINES[id]; a.say(at, { dur, env, visemes }); };
const sound = (s, name, at, gain = 1) => (s.sounds ??= []).push({ name, at, gain });

/** Kasih tokoh HP dengan layar hidup. */
const phoneOf = async (s, who, clock, o) => { const h = await s.hold(s.cast[who], 'hp', o); s.phones[who] = h; return new PhoneScreen(clock).attach(h); };

/**
 * Video call yang bener: HP diangkat sejauh lengan, tegak, layarnya ke muka. Klipnya sendiri
 * menaruh HP terlalu dekat buat kepala sebesar ini, jadi tangannya dipaku ke titik di depan muka.
 */
const holdUp = (a, at, { out = 0.56, drop = 0.31, side = 0.02, until = 1e3 } = {}) => {
  const V = (x) => new THREE.Vector3(...x), e = V(a.eyePoint(at)), yaw = a.rootAt(at).yaw, up = new THREE.Vector3(0, 1, 0);
  const f = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw)), right = new THREE.Vector3(-Math.cos(yaw), 0, Math.sin(yaw));
  const P = e.clone().addScaledVector(f, out).addScaledVector(up, -drop).addScaledVector(right, side), z = e.clone().sub(P).normalize();
  const y = up.clone().addScaledVector(z, -z.y).normalize().negate(), x = new THREE.Vector3().crossVectors(y, z); // atas HP = -Y
  const g = GRIPS.hp, q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...g.rot.map((d) => d * D))).invert());
  const T = P.sub(V(g.pos).applyQuaternion(q));
  a.pin('hand_R', at - 1, until, (t) => [T.x + 0.003 * Math.sin(t * 1.3), T.y + 0.005 * Math.sin(t * 0.9 + 1), T.z + 0.003 * Math.sin(t * 1.1 + 2)], { quat: q, fade: until < 1e3 ? 0.7 : 0.25 });
};

/**
 * Pemeran pengganti untuk kamera depan HP. Lengannya pendek, jadi kalau HP sungguhan yang merekam,
 * mukanya habis ketutup tangan sendiri. Yang ini cuma tampil di layar, tangannya di pinggir gambar.
 */
const faceCam = async (s, id, seat, floor) => {
  const a = await s.actor(id, { as: `${id}_cam` }); a.sit(-1, seat, { snap: true, clip: 'sit_idle', floor }); a.look(-1, 'camera', { head: 0.9, chest: 0.05 });
  const e = a.eyePoint(0), w = a.rootAt(0).yaw, f = [Math.sin(w), Math.cos(w)], R = [-Math.cos(w), Math.sin(w)];
  a.pin('hand_R', -1, 1e3, [e[0] + f[0] * 0.4 + R[0] * 0.24, e[1] - 0.36, e[2] + f[1] * 0.4 + R[1] * 0.24]); return a;
};

/** Orang Indonesia tidak pakai sandal di kamar. */
const barefoot = (a) => a.group.traverse((n) => { if (n.isMesh && /^cloth_(7a5236|ink)$/.test(n.material.name)) n.visible = false; });
const WINDOW = { sunCut: { at: [-0.9, 0.35, -0.6], reach: 0.9 }, patch: { sun: { az: 32, el: 34 }, gobo: { kind: 'window', size: 1.15, amt: 0.9, shift: 0.15 }, exposure: 0.92 } };
// Diputar searah jalan dan digeser ke luar, supaya kaki tidak menabrak kopernya.
const KOPER = { bone: 'hand_R', level: 'body', rot: [0, 90, 0], pos: [-0.09, 0, 0] };

const CALL_CAM = { eye: [0.42, 1.02, 0.56], to: [0.36, 1.02, 0.5], mm: 29, target: [-0.46, 0.9, -0.6] };

/** Kaca luarnya bikin isi gelas jadi abu-abu. Dilepas saja: teh, es, dan sedotannya sudah cukup jadi segelas es teh. */
const clearTea = (s) => s.group.traverse((n) => { if (n.isMesh && n.material.name === 'glass_cup') n.visible = false; });

/** Warna koper dibedakan, supaya tidak kelihatan rombongan satu keluarga. */
const tint = (holder, color) => color && holder.traverse((n) => { if (n.isMesh && n.material.name === 'leather') { n.material = n.material.clone(); n.material.color.set(color); } });
const plateAt = async (s, x, z = -3.08) => { const p = await s.prop('props/piring_nasi', [x, 0.575, z]); p.rotation.x = -Math.PI / 2; return p; }; // modelnya tegak karena dibuat untuk digenggam

export const SCENES = [
  // 1. Semua pulang, Jaya nonton dari pinggir.
  {
    id: 'alley', world: 'city', mood: 'pagi', sunCut: { at: [1, 0, -0.4], reach: 2.1 }, patch: { sun: { az: -34, el: 30 } },
    async build(s) {
      const a = 0.35 + len('v01') + 0.35, b = a + len('v02') + 0.55, end = b + 0.7 + len('v03') + 0.7;
      const j = await s.actor('jaya', { x: 2.3, z: -0.95, ry: 20 * D, emotion: 'warm', clip: 'idle' });
      j.show('prop_backpack', false);
      const go = async (id, at, from, z, color, clip = 'walk_brisk', speed = 1) => {
        const p = await s.actor(id, { emotion: 'happy' });
        p.walk(at, [[from - 1.2, z], [-14, z]], { clip, speed, through: true, from: [from, z] });
        tint(await s.hold(p, 'koper', KOPER), color); return p;
      };
      const n = await go('nadia', -1, 3.6, 0.05), m = await go('npc_mahasiswa', -1, 4.9, 0.6, '#4E9A94'), w = await go('npc_mahasiswi', -1, 5.7, 0, '#B5483A');
      j.look(-1, n); n.look(-0.5, j, { head: 0.6 }); n.look(1.3, null);
      j.layer(0.5, 'wave', { mask: 'arm_R', until: 2.9, offset: 0.1 }); j.feel(0.4, 'happy');
      line(s, 'v01', 0.35); line(s, 'v02', a + 0.1);
      j.look(1.2, m); j.look(2.4, w); j.look(3.6, [-1, 0.9, 0.3]);
      // HP-nya sudah di tangan waktu kamera pindah ke dia.
      const on = a - 0.02, see = a + 0.1 + LINES.v02.subs[1].at - 0.12, broke = a + 0.1 + LINES.v02.subs[2].at;
      const hp = await phoneOf(s, 'jaya', '07.12', { at: on }); j.play(on, 'phone_look', { fade: 0, offset: 0.4, speed: 0.35 });
      j.look(on, { of: 'hand_R' }, { head: 0.35, chest: 0, dur: 0 }); j.feel(a - 0.1, 'flat', 1, 0.3); j.feel(b - 0.6, 'worried', 0.7, 0.3);
      j.look(b, [-8, 0.9, 0.2], { dur: 0 }); j.play(b, 'idle', { fade: 0 });
      j.feel(b, 'flat', 0.8, 0.2); line(s, 'v03', b + 0.7, j); j.nod(b + 1.2, { times: 2 }); j.feel(b + 1.4, 'smug', 0.7, 0.4);
      const c = await s.crowd(5); c.addAnimals({ assets: s.cats, spots: [{ x: 2.78, z: -0.6, ry: -0.7 }] });
      sound(s, 'meow', end - 0.75, 0.5);
      return [
        { dur: a, eye: [-3.1, 1.0, 0.85], to: [-2.75, 1.0, 0.85], target: [2.3, 0.95, -0.4], mm: 32, lead: 'jaya' },
        { dur: see - a, eye: [1.55, 1.08, 1.05], to: [1.65, 1.08, 0.85], target: eye(j, -0.16), mm: 30, lead: 'jaya', labelAt: 'top', label: ['Jaya', 'Tiga bulan di Jakarta'] },
        { dur: b - see, phone: 'jaya', settle: 1.5, dist: 0.25, lean: [-0.085, 0.05], mm: 33, aperture: 0.0035, push: 0.08, lead: 'jaya', paint: (t) => hp.ticket(t - see, broke - see) },
        { dur: end - b, eye: [0.32, 0.55, 1.0], to: [0.38, 0.55, 0.92], target: [2.0, 0.78, -0.75], mm: 25, lead: 'jaya' },
      ];
    },
  },
  // 2. Rencana libur yang ambisius.
  {
    id: 'plan', world: 'room', mood: 'kamar_siang',
    async build(s) {
      // Ngomong ke diri sendiri sambil menilai kamarnya. Matanya tidak pernah ke kamera.
      const j = await s.actor('jaya', { x: 0.15, z: -0.4, ry: -32 * D, y: 0.02, clip: 'idle_hips', emotion: 'neutral' });
      barefoot(j); j.show('prop_backpack', false); s.node('laptop', false); s.node('desk_clutter', false); s.node('stool', false);
      const go = 0.7, t = line(s, 'v04', go, j), k = (n) => go + LINES.v04.subs[n].at;
      const mess = [-0.95, 0.4, 0.35], wardrobe = [-1.0, 1.05, 1.1], wall = [-1.3, 1.5, 0.75];
      j.look(-1, mess, { head: 0.7 }); j.feel(-1, 'worried', 0.4, 0); j.nod(go, { times: 1 }); j.feel(go, 'happy', 0.8, 0.3); j.look(k(1), wall, { head: 0.6 }); j.feel(k(2), 'smug', 0.8, 0.3);
      j.look(k(3), wardrobe, { head: 0.6 }); j.look(k(3) + 0.95, mess, { head: 0.8 }); j.play(k(3) + 0.6, 'point', { fade: 0.35, then: 'idle_hips' });
      j.look(k(4), wall, { head: 0.6 }); j.feel(t, 'smug', 1, 0.3); j.nod(t + 0.05, { times: 2 });
      return [{ dur: t + 0.8, eye: [0.55, 1.05, 1.55], to: [0.42, 1.05, 1.32], target: [-0.08, 0.93, -0.45], mm: 25, lead: 'jaya', labelAt: 'top', label: ['Jam 7 pagi'], hide: ['wall_s', 'curtain', 'table'], patch: { exposure: 0.94 } }];
    },
  },
  // 3. Kenyataannya.
  {
    id: 'nope', world: 'room', mood: 'kamar_siang',
    async build(s) {
      const j = await s.actor('jaya', { emotion: 'tired' }); barefoot(j); j.show('prop_backpack', false); s.node('blanket', false); s.node('phone', false); // jam di layarnya malam, padahal ini sore
      j.lie(-1, s.mark('lie_bed'), { fade: 0 }); j.feel(-1, 'flat', 1, 0);
      const t = line(s, 'v05', 2.3, j);
      j.feel(t - 0.5, 'tired', 1, 0.4); j.feel(t + 0.05, { blink_L: 1, blink_R: 1, smile: 0.35 }, 1, 0.35);
      const patch = { sun: { az: 32, el: 24, color: '#FFC27C', power: 4.4 }, hemi: { sky: '#DCCFDC', ground: '#CDB2A2', power: 1.2 }, gobo: { kind: 'window', size: 1.15, amt: 0.9, shift: 0.3 }, exposure: 0.95, hot: 0.8 };
      return [
        { dur: 2.2, eye: [0.95, 1.35, 0.75], to: [0.9, 1.33, 0.7], target: [-0.95, 0.5, -0.72], mm: 25, lead: 'jaya', sunCut: WINDOW.sunCut, patch, labelAt: 'top', label: ['Jam 5 sore'] },
        { dur: t + 0.75 - 2.2, eye: [-0.05, 1.25, -0.5], to: [-0.12, 1.2, -0.55], target: [-0.98, 0.55, -1.0], mm: 27, lead: 'jaya', sunCut: WINDOW.sunCut, patch },
      ];
    },
  },
  // 4. Jalan-jalan paling jauh: warung di lantai bawah.
  {
    id: 'warung', world: 'city', mood: 'warung', key: [-3.3, 2.35, -2.9], patch: { sun: { color: '#FFC27C', el: 22 } },
    async build(s) {
      const at = { asset: 'warung_interior' }, sv = s.mark('endang_serve', at);
      const e = await s.actor('endang', { x: sv.pos[0], z: sv.pos[2], y: 0.02, ry: -55 * D, clip: 'idle_hips', emotion: 'neutral' }), j = await s.actor('jaya');
      j.show('prop_backpack', false); j.sit(-1, s.mark('sit_l1', at), { snap: true, clip: 'sit_idle', floor: 0.02 });
      // Sore ini dia cuma nongkrong sama segelas teh. Makannya nanti malam.
      s.node('plate_rames', false); s.node('iced_tea', false);
      const a = 0.4 + len('v06') + 0.3, b = a + len('v07') + 0.4, c = b + 0.15 + len('v08') + 0.25, w = c + 0.9, d = w + len('v09') + 0.35;
      e.look(-1, j); line(s, 'v06', 0.4, e); e.nod(0.5, { times: 1 });
      j.look(-1, e); line(s, 'v07', a, j); j.feel(a, 'smug', 1, 0.2); j.play(a, 'sit_talk', { fade: 0.4 }); j.play(b, 'sit_idle');
      e.feel(a, 'flat', 0.8); line(s, 'v08', b + 0.15, e); e.feel(b, 'annoyed', 0.7);
      j.look(c, [-4.2, 2.1, -1.6], { head: 0.6 }); j.feel(c, 'worried', 0.6, 0.2); line(s, 'v09', w, j); j.look(w + 0.8, e); j.feel(w + 0.9, 'shy', 1, 0.3);
      e.feel(d - 0.2, 'flat', 1, 0.1); e.nod(d + 0.35, { times: 1, shake: true, amp: 9, period: 0.8 });
      await drink(j, d + 0.35); clearTea(s); j.look(d + 0.5, [-4.0, 1.5, -1.0], { head: 0.5 });
      return [
        { dur: a, eye: [-4.35, 1.5, -2.35], to: [-4.28, 1.48, -2.38], target: eye(e, -0.12), mm: 31, lead: 'endang', labelAt: 'top', label: ['Bu Endang', 'Ibu kos'] },
        { dur: b - a, eye: [-4.0, 1.05, -2.45], to: [-4.08, 1.05, -2.5], target: eye(j, -0.12), mm: 29, lead: 'jaya' },
        { dur: c - b, eye: [-4.25, 1.47, -2.4], to: [-4.2, 1.45, -2.42], target: eye(e, -0.1), mm: 34, lead: 'endang' },
        { dur: d - c, eye: [-4.15, 1.05, -2.5], to: [-4.22, 1.05, -2.55], target: eye(j, -0.1), mm: 33, lead: 'jaya' },
        { dur: 1.3, eye: [-4.2, 1.45, -2.42], target: eye(e, -0.1), mm: 34, lead: 'endang' },
        { dur: 2.0, eye: [-4.0, 1.05, -2.45], to: [-4.06, 1.05, -2.48], target: [-5.45, 0.92, -3.08], mm: 28, lead: 'jaya' },
      ];
    },
  },
  // 5. Video call sama Ibu. Dua tempat, satu jam: `mom` cuma panggung, potongannya diatur `call`.
  {
    id: 'mom', world: 'village', mood: 'kamar_malam', key: [-1.9, 2.3, 1.6], patch: { motes: 0.3 },
    async build(s) {
      const i = await s.actor('ibu', { emotion: 'happy' }), m = s.mark('sofa_r'), sofa = { pos: [m.pos[0] + 0.14, m.pos[1] + 0.03, m.pos[2]], ry: m.ry }; // maju dikit, roknya jangan masuk busa
      i.sit(-1, sofa, { snap: true, clip: 'sit_video_call', floor: s.world.floorUnder(sofa) }); holdUp(i, 0);
      s.screen = await phoneOf(s, 'ibu', '20.03'); i.look(-1, { of: 'hand_R' }, { head: 0.3, chest: 0 });
      await faceCam(s, 'ibu', sofa, s.world.floorUnder(sofa));
      return [];
    },
  },
  {
    id: 'call', world: 'room', mood: 'kamar_malam', key: [0.75, 1.95, 0.55],
    async build(s) {
      const j = await s.actor('jaya', { emotion: 'flat' }), i = s.peers.mom.cast.ibu, iCam = s.peers.mom.cast.ibu_cam; await seated(s, j);
      const jCam = await faceCam(s, 'jaya', s.mark('sit_bed'), 0); jCam.show('prop_backpack', false);
      const hp = await phoneOf(s, 'jaya', '20.03'), hers = s.peers.mom.screen;
      const ring = 1.5, tap = 2.75, join = 3.15, q = 3.55; // bunyi, layar kelihatan, diangkat, Ibu ngomong
      const seeIbu = q + LINES.v10.subs[1].at - 0.08, a = q + len('v10') + 0.35, b = a + 0.25 + len('v11') + 0.3, c = b + 0.15, aside = c + LINES.v12.subs[1].at - 0.1;
      const d1 = c + len('v12') + 0.1, d2 = d1 + 0.35 + len('v18') + 0.25, salam = d2 + 0.1 + LINES.v19.subs.at(-1).at - 0.1, d3 = d2 + 0.1 + len('v19') + 0.3, d4 = d3 + 0.15 + len('v20') + 0.3;
      const end = d4 + 1.1, alone = end + 1.35, y = alone + 2.4;
      const HAND = { of: 'hand_R' }, SOFT = { head: 0.3, chest: 0 };
      holdUp(j, 0, { out: 0.52, drop: 0.28, until: alone + 0.9 }); j.play(alone, 'sit_phone', { fade: 0.8 });
      sound(s, 'phone_ring', 0.15, 0.8); j.look(-1, HAND, SOFT); j.feel(0.8, 'happy', 1, 0.4);
      // Ibu natap layar HP-nya, bukan natap penonton.
      line(s, 'v10', q, i, 'call'); mimic(iCam, 'v10', q); iCam.feel(-1, 'happy', 0.8, 0); iCam.feel(q + 1.4, 'warm', 1, 0.5); i.feel(q, 'happy', 0.8, 0.2); i.feel(q + 1.4, 'warm', 1, 0.5);
      line(s, 'v11', a + 0.25, j); mimic(jCam, 'v11', a + 0.25); jCam.feel(-1, 'happy', 0.8, 0); jCam.feel(a, 'worried', 0.7, 0.3); jCam.feel(a + 2.6, 'warm', 0.9, 0.4); j.feel(a, 'worried', 0.7, 0.3); j.look(a + 0.55, [0.6, 0.6, -1.3], { head: 0.45, chest: 0 }); j.look(a + 2.2, HAND, SOFT); j.feel(a + 2.6, 'shy', 0.9, 0.4); // buang muka pas bohong
      line(s, 'v12', c, i, 'call'); mimic(iCam, 'v12', c); iCam.feel(c + 0.2, 'sad', 0.5, 0.4); iCam.feel(aside + 2.1, 'happy', 0.9, 0.5); i.feel(c + 0.2, 'sad', 0.5, 0.4); i.look(aside + 0.3, [-2.75, 0.4, 0.8], { head: 0.55, chest: 0.05 }); i.look(aside + 1.9, HAND, SOFT); i.feel(aside + 2.1, 'warm', 0.9, 0.5);
      // Pamitan dulu yang bener, baru teleponnya ditutup.
      line(s, 'v18', d1 + 0.35, j); mimic(jCam, 'v18', d1 + 0.35); j.feel(d1, 'sad', 0.35, 0.3); j.feel(d1 + 1.0, 'warm', 0.9, 0.5); j.nod(d2 + 0.4, { times: 1 });
      line(s, 'v19', d2 + 0.1, i, 'call'); mimic(iCam, 'v19', d2 + 0.1); for (const x of [i, iCam]) { x.feel(d2, 'happy', 0.8, 0.4); x.nod(salam + 0.35, { times: 1, amp: 9, period: 0.8 }); }
      line(s, 'v20', d3 + 0.15, j); mimic(jCam, 'v20', d3 + 0.15); for (const x of [j, jCam]) { x.feel(d3, 'happy', 0.8, 0.4); x.nod(d3 + 0.95, { times: 1, amp: 9, period: 0.8 }); }
      iCam.nod(d4 + 0.25, { times: 2, amp: 5 });
      sound(s, 'call_end', end + 0.05, 0.5); j.feel(b, 'worried', 0.5, 0.4); j.feel(end + 0.4, 'sad', 0.7, 0.9); j.look(alone + 0.3, [0.3, 0.1, -0.3], { head: 0.6 });
      const t = line(s, 'v13', y, null, 'down');
      j.look(y + 0.25, [0.95, 1.2, -1.6], { head: 0.8, chest: 0.3 }); j.feel(y + 0.15, 'surprised', 1, 0.12); j.feel(y + 1.9, 'warm', 1, 0.4); j.feel(t - 0.7, 'happy', 1, 0.4);
      const herFace = { on: 'mom', selfie: 'ibu_cam', dist: 0.85, mm: 27, lead: 'ibu_cam' }, hisFace = { selfie: 'jaya_cam', dist: 0.85, mm: 27, lead: 'jaya_cam' };
      const talk = (n, t0) => hp.call(n - join, t0[0], t0[1], { join: n - join, end: n - end });
      const inHand = { phone: 'jaya', dist: 0.25, lean: [-0.085, 0.05], mm: 33, aperture: 0.0035, lead: 'jaya', feeds: [herFace, hisFace] }, herPaint = (n, _, f) => hers.call(n - join, f[0], null, { name: 'Jaya', join: 9, end: -1 });
      const sofaCam = { on: 'mom', lead: 'ibu', feeds: [hisFace], paint: herPaint };
      return [
        { dur: ring, ...CALL_CAM, lead: 'jaya', labelAt: 'top', label: ['Jam 8 malam'], paint: (n) => hp.incoming(n, 99) },
        { dur: seeIbu - ring, ...inHand, push: 0.08, paint: (n, _, f) => (n < join ? hp.incoming(n, tap) : talk(n, f)) },
        { dur: a - seeIbu, ...sofaCam, eye: [-2.6, 1.02, 1.4], to: [-2.64, 1.02, 1.35], target: [-3.44, 0.96, 0.32], mm: 34, labelAt: 'top', label: ['Ibu', 'Di kampung'] },
        { dur: b - a, ...CALL_CAM, lead: 'jaya', feeds: [herFace, hisFace], paint: (n, _, f) => talk(n, f) },
        { dur: aside - b, ...inHand, paint: (n, _, f) => talk(n, f) },
        { dur: d1 - aside, ...sofaCam, eye: [-2.52, 1.0, 1.25], to: [-2.62, 1.0, 1.18], target: [-3.44, 0.97, 0.32], mm: 35 },
        { dur: d2 - d1, ...CALL_CAM, lead: 'jaya', feeds: [herFace, hisFace], paint: (n, _, f) => talk(n, f) },
        { dur: salam - d2, ...inHand, paint: (n, _, f) => talk(n, f) },
        { dur: d3 - salam, ...sofaCam, eye: [-2.55, 1.02, 1.3], to: [-2.6, 1.02, 1.25], target: [-3.44, 0.97, 0.32], mm: 34 },
        { dur: d4 - d3, ...CALL_CAM, mm: 32, lead: 'jaya', feeds: [herFace, hisFace], paint: (n, _, f) => talk(n, f) },
        { dur: alone - d4, ...inHand, paint: (n, _, f) => talk(n, f) },
        { dur: y - alone, eye: [1.0, 1.75, 1.9], to: [1.05, 1.78, 2.05], target: [-0.35, 0.75, -0.7], mm: 23, lead: 'jaya', hide: ['wall_s', 'curtain'] },
        { dur: t + 0.35 - y, eye: [0.72, 1.0, 0.0], to: [0.62, 1.0, -0.05], target: eye(j, -0.12), mm: 31, lead: 'jaya' },
      ];
    },
  },
  // 6. Dua piring.
  {
    id: 'dinner', world: 'city', mood: 'kamar_malam', key: [-4.4, 2.3, -2.6], patch: { lamps: 0.35, haze: { start: 22, len: 260, max: 0.8 } },
    async build(s) {
      const at = { asset: 'warung_interior' }, j = await s.actor('jaya'), e = await s.actor('endang');
      j.show('prop_backpack', false); s.node('plate_rames', false); await plateAt(s, -5.04); await plateAt(s, -4.86, -3.92); // tepi meja di x -4,68, jadi piringnya utuh di atas meja
      const sauce = s.world.node('table_set'), set = sauce.clone(true); sauce.updateWorldMatrix(true, false); sauce.matrixWorld.decompose(set.position, set.quaternion, set.scale); set.position.z -= 0.36; s.group.add(set); s.node('table_set', false);
      j.sit(-1, s.mark('sit_l1', at), { snap: true, clip: 'eat_sit', floor: 0.02 }); e.sit(-1, s.mark('sit_r2', at), { snap: true, clip: 'sit_idle', floor: 0.02 });
      await s.hold(j, 'sendok');
      const a = 0.9 + len('v14') + 0.3, b = a + 0.2 + len('v15') + 0.7, c = b + 2.0, d = c + len('v16') + 0.4, f = d + 0.2 + len('v17') + 0.5;
      j.play(-0.9, 'sit_idle', { fade: 0 }); j.look(-1, e); j.feel(-1, 'warm', 1, 0); line(s, 'v14', 0.9, j);
      e.look(-1, [-4.9, 0.6, -3.87], { head: 0.35, chest: 0 }); e.feel(-1, 'neutral', 1, 0); e.look(a - 0.3, j);
      line(s, 'v15', a + 0.2, e); e.feel(a + 0.9, 'warm', 0.8, 0.4); e.look(a + 1.5, [-4.95, 0.78, -3.2], { head: 0.6, chest: 0 }); e.feel(a + 1.7, 'sad', 0.55, 0.6);
      j.feel(b - 0.3, 'sad', 0.35, 0.3); j.play(b - 0.1, 'eat_sit', { offset: 0.5, then: null }); j.look(b + 0.5, [-5.05, 0.62, -3.08], { head: 0.45, chest: 0 }); sound(s, 'spoon', b + 0.2, 0.5);
      j.play(c - 0.4, 'sit_idle', { fade: 0.4 }); j.look(c - 0.3, e); j.feel(c - 0.2, 'warm', 1, 0.3); line(s, 'v16', c, j); j.feel(c + 0.6, 'happy', 1, 0.4);
      e.look(c - 0.1, j); e.feel(d - 0.4, 'happy', 1, 0.5); line(s, 'v17', d + 0.2, e); e.feel(d + 1.6, 'smug', 1, 0.3); e.nod(d + 1.9, { times: 1 });
      j.feel(d + 2.4, 'surprised', 0.8, 0.15); j.feel(f + 0.1, 'laugh', 0.9, 0.4); e.feel(f + 0.4, 'laugh', 0.8, 0.4); j.play(f - 0.1, 'sit_laugh', { fade: 0.4 });
      const jc = { eye: [-4.42, 1.1, -3.3], to: [-4.5, 1.1, -3.29], target: (t) => { const p = j.eyePoint(t); return [p[0], p[1] - 0.14, p[2] - 0.1]; }, mm: 22, lead: 'jaya' }, ec = { eye: [-5.0, 1.12, -2.75], to: [-4.96, 1.1, -2.82], target: eye(e, -0.12), mm: 29, lead: 'endang' };
      return [
        { dur: 0.8, eye: [-5.1, 1.3, -1.0], target: [-4.95, 0.86, -3.2], mm: 26, lead: 'jaya' },
        { dur: a - 0.8, ...jc }, { dur: b - a, ...ec }, { dur: c - 0.15 - b, eye: [-5.1, 1.3, -1.0], to: [-5.1, 1.27, -1.12], target: [-4.95, 0.86, -3.2], mm: 26, lead: 'jaya' },
        { dur: d - c + 0.15, ...jc }, { dur: f - d, ...ec },
        { dur: 4.2, eye: [-4.2, 1.25, -0.5], to: [-3.9, 1.5, 1.0], target: [-4.8, 0.95, -3.0], targetTo: [-4.1, 1.75, -3.0], mm: 24, ease: true, title: 1.0, aperture: 0, lead: 'jaya' },
      ];
    },
  },
];

// ------------------------------------------------------------------ dipakai berulang
async function seated(s, j) {
  s.node('phone', false); barefoot(j); j.show('prop_backpack', false);
  j.sit(-1, s.mark('sit_bed'), { snap: true, clip: 'sit_video_call', floor: 0 });
}
