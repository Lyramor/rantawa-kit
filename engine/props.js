// props.js: cara tiap benda dipegang. Angka di sini hasil mencoba langsung di
// tangan Jaya, bukan dari berkas GLB. Lihat README.md.
import * as THREE from 'three';
import { loadGLB } from './assets.js';

// Benda pegangan dimodelkan dengan jari ke -Y dan jempol ke +Z, sedangkan
// soket tangan memakai +Z dan +Y. Putaran -90 di X menyamakan keduanya.
const HAND = [-90, 0, 0];

// HP: miring 55 derajat di telapak, jadi jari menyilang di punggungnya. Angkanya
// pasangan PHONE_AT dan PHONE_TILT di resource/blender/motion/clips.py; ubah berdua.
// Payung: ikut kepalan, tidak ditegakkan paksa. Tegaknya sudah diurus klipnya.
/** bone, pos (m, sumbu soket), rot (derajat). clip: klip yang memang dibuat untuk
 *  benda ini. arm: klip yang lengannya otomatis dipasang, karena tanpa itu bendanya ikut terayun. */
export const GRIPS = {
  hp: { bone: 'hand_R', pos: [-0.007, 0.016, 0.006], rot: [-145, 90, 0], clip: 'phone_look' },
  sendok: { bone: 'hand_R', rot: [-120, 0, 0], clip: 'eat_sit' },
  spatula: { bone: 'hand_R', rot: HAND, clip: 'cook' },
  piring_nasi: { bone: 'hand_L', rot: HAND, level: true },
  mangkok_bakso: { bone: 'hand_L', rot: HAND, level: true },
  gelas_teh: { bone: 'hand_R', rot: HAND, level: true },
  payung: { bone: 'hand_R', rot: HAND, pos: [0.003, 0, -0.006], clip: 'umbrella_walk', arm: 'umbrella_walk' },
  plastik_belanja: { bone: 'hand_R', level: true },
  helm: { bone: 'helmet', cutHair: [0.1, -0.12] }, helm_ojol: { bone: 'helmet', cutHair: [0.1, -0.12] },
  // Dua tangan: benda mengikuti garis antara kedua genggaman.
  sapu: { bone: 'hands', upper: 'hand_R', lower: 'hand_L', grip: [0, 1, 0], clip: 'sweep' },
  paket: { bone: 'hands', mid: true, pos: [0, -0.11, 0.03], clip: 'carry_walk' },
};

/** Taruh benda di tangan tokoh. object: Object3D atau gltf. opts menimpa GRIPS[name]. */
export function hold(actor, object, name, opts = {}) {
  const g = GRIPS[name];
  if (!g && !opts.bone) throw new Error(`Belum ada pegangan untuk "${name}". Yang ada: ${Object.keys(GRIPS).join(', ')}`);
  const { bone, clip, arm, ...o } = { ...g, ...opts };
  if (arm && actor.lib.has(arm)) actor.layer(o.at ?? -100, arm, { mask: 'arm_R', until: o.until ?? Infinity });
  return actor.attach(object.scene ? object.scene.clone(true) : object, bone, o);
}

/** Muat dan langsung pegang. null kalau berkasnya belum ada. */
export async function loadHeld(actor, name, opts, base = 'glb') {
  const g = await loadGLB(`${base}/props/${name}.glb`);
  return g && hold(actor, g, name, opts);
}

/**
 * Minum dari gelas di meja: duduk dulu, lalu panggil ini. Gelasnya berpindah
 * dari meja ke tangan tepat di saat klipnya menggenggam. Mengembalikan detik selesai.
 * place: titik gelas di meja [x, y, z]; bawaannya persis di jangkauan klip.
 */
export async function drink(actor, at, { place, parent, name = 'gelas_teh', base = 'glb' } = {}) {
  const g = await loadGLB(`${base}/props/${name}.glb`), c = actor.lib.get('drink_sit'), { events, prop } = c.meta, tempo = actor.persona.tempo;
  if (!g) return at;
  const r = actor.rootAt(at), [gx, gy, gz] = prop.glass_on_table, k = actor.scale, cs = Math.cos(r.yaw), sn = Math.sin(r.yaw);
  // Angka prop memakai sumbu Blender: -Y ke depan, Z ke atas.
  const spot = place ?? [r.p[0] + (gx * cs - gy * sn) * k, r.p[1] + gz * k, r.p[2] + (-gx * sn - gy * cs) * k];
  const grab = at + events.grab / tempo, drop = at + events.release / tempo, still = g.scene.clone(true);
  still.rotation.x = -Math.PI / 2; still.position.fromArray(spot); (parent ?? actor.group.parent ?? actor.group).add(still);
  actor.cuts.push((t) => { still.visible = t < grab || t >= drop; });
  hold(actor, g, name, { at: grab, until: drop });
  return actor.play(at, 'drink_sit', { offset: 0 });
}

// Tangan yang dituakan dilihat dari soket tangan yang muda: telapak ketemu
// telapak, jarinya rebah melintang 28 derajat. Pasangan clasped() di clips_life.py.
const GIVEN = (() => {
  const a = 28 * Math.PI / 180, x = new THREE.Vector3(-1, 0, 0), z = new THREE.Vector3(0, -Math.cos(a), -Math.sin(a));
  const y = new THREE.Vector3().crossVectors(z, x);
  return { pos: new THREE.Vector3(-0.014, 0.012 + 0.048 * Math.cos(a), 0.048 * Math.sin(a) - 0.008), quat: new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)) };
})();

/**
 * Dua orang salim, dari tangan ketemu sampai lepas. Yang dituakan sudah berdiri di
 * tempatnya; yang muda ditaruh berhadapan pada jarak yang pas buat ukuran badan
 * keduanya. Klip saja tidak cukup: tempo, skala, dan sikap badan tiap tokoh beda,
 * jadi tangan yang dituakan dijahit ke tangan yang muda tiap frame.
 * Mengembalikan detik selesai.
 */
export function salim(young, elder, at) {
  const c = young.lib.get('bow_salim'), { events, pair } = c.meta, r = elder.rootAt(at), k = (young.scale + elder.scale) / 2;
  const cs = Math.cos(r.yaw), sn = Math.sin(r.yaw), x = pair.side * k;
  const stand = (z) => young.place(r.p[0] + cs * x + sn * z, r.p[2] - sn * x + cs * z, r.yaw + Math.PI);
  let z = pair.distance * k;
  stand(z);
  // Tempo tiap tokoh beda; di sini harus satu ketukan.
  young.play(at, 'bow_salim', { offset: 0, speed: 1 / young.persona.tempo });
  const end = elder.play(at, 'receive_salim', { offset: 0, speed: 1 / elder.persona.tempo });
  const held = (t) => {
    const h = young.handAt(t), q = new THREE.Quaternion(...h.quat);
    return { p: new THREE.Vector3(...h.pos).add(GIVEN.pos.clone().multiplyScalar(k).applyQuaternion(q)), q: q.multiply(GIVEN.quat) };
  };
  // Jaraknya sejauh lengan beliau masih sampai: makin renggang makin aman buat dua kepala.
  const at3 = (t, b) => new THREE.Vector3(...elder.pointAt(t, b)), face = new THREE.Vector3(sn, 0, cs);
  const arm = 0.985 * (at3(at, 'upper_arm_R').distanceTo(at3(at, 'forearm_R')) + at3(at, 'forearm_R').distanceTo(wristOf(elder, at)));
  let slack = Infinity;
  for (const e of [events.hands_meet + 0.1, 1.3, ...events.kiss, events.release - 0.1]) {
    const t = at + e, h = held(t), wrist = h.p.sub(new THREE.Vector3(0.028, 0, 0.060).multiplyScalar(elder.scale).applyQuaternion(h.q));
    const d = wrist.sub(at3(t, 'upper_arm_R')), along = d.dot(face), side = d.lengthSq() - along * along;
    slack = Math.min(slack, Math.sqrt(Math.max(0, arm * arm - side)) - along);
  }
  stand(z += slack);
  elder.pin('hand_R', at + events.hands_meet - 0.2, at + events.release + 0.3, (t) => held(t).p.toArray(), { fade: 0.24, quat: (t) => held(t).q });
  return end;
}

const wristOf = (a, t) => { const h = a.handAt(t); return new THREE.Vector3(...h.pos).sub(new THREE.Vector3(0.028, 0, 0.060).multiplyScalar(a.scale).applyQuaternion(new THREE.Quaternion(...h.quat))); };
