// rig.js: hitungan kerangka di array biasa, lepas dari Object3D.
//
// Kenapa tidak pakai Bone three langsung: satu frame butuh pose di beberapa
// waktu sekaligus (jejak kaki, rambut yang tertinggal, orang yang dilirik).
// Di array, pose detik berapa pun bisa dihitung tanpa mengacak adegan, dan
// hasilnya cuma tergantung t. Baru di akhir ditulis ke Bone.
import * as THREE from 'three';
import { nameOf } from './assets.js';

// ---------------------------------------------------------------- vektor
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a) => Math.hypot(a[0], a[1], a[2]);
export const norm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const mix3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];

// -------------------------------------------------------------- quaternion
export const qmul = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
export const qinv = (q) => [-q[0], -q[1], -q[2], q[3]];
export const qrot = (q, v) => {
  const tx = 2 * (q[1] * v[2] - q[2] * v[1]), ty = 2 * (q[2] * v[0] - q[0] * v[2]), tz = 2 * (q[0] * v[1] - q[1] * v[0]);
  return [v[0] + q[3] * tx + q[1] * tz - q[2] * ty, v[1] + q[3] * ty + q[2] * tx - q[0] * tz, v[2] + q[3] * tz + q[0] * ty - q[1] * tx];
};
export const qaxis = (ax, a) => { const s = Math.sin(a / 2); return [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(a / 2)]; };
export const qnorm = (q) => { const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l]; };
export function qslerp(a, b, k) {
  let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  const s = d < 0 ? -1 : 1; d *= s;
  let ka = 1 - k, kb = k;
  if (d < 0.9995) { const th = Math.acos(d), sn = Math.sin(th); ka = Math.sin(ka * th) / sn; kb = Math.sin(kb * th) / sn; }
  kb *= s;
  return qnorm([a[0] * ka + b[0] * kb, a[1] * ka + b[1] * kb, a[2] * ka + b[2] * kb, a[3] * ka + b[3] * kb]);
}
/** Putaran terpendek dari arah a ke arah b (keduanya satuan). */
export function qbetween(a, b) {
  const c = cross(a, b), w = 1 + dot(a, b);
  if (w < 1e-6) { const p = Math.abs(a[0]) < 0.9 ? [1, 0, 0] : [0, 1, 0]; const n = norm(cross(a, p)); return [n[0], n[1], n[2], 0]; }
  return qnorm([c[0], c[1], c[2], w]);
}
export const X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1];
export const qyaw = (a) => qaxis(Y, a);

const getQ = (arr, i) => [arr[i * 4], arr[i * 4 + 1], arr[i * 4 + 2], arr[i * 4 + 3]];
const setQ = (arr, i, q) => { arr[i * 4] = q[0]; arr[i * 4 + 1] = q[1]; arr[i * 4 + 2] = q[2]; arr[i * 4 + 3] = q[3]; };
const getP = (arr, i) => [arr[i * 3], arr[i * 3 + 1], arr[i * 3 + 2]];
const setP = (arr, i, p) => { arr[i * 3] = p[0]; arr[i * 3 + 1] = p[1]; arr[i * 3 + 2] = p[2]; };

/** Pose lokal satu kerangka. */
export class Pose {
  constructor(n) { this.q = new Float64Array(n * 4); this.p = new Float64Array(n * 3); }
  copy(o) { this.q.set(o.q); this.p.set(o.p); return this; }
  /** Campur ke arah `o` sebesar w. mask: Uint8Array opsional, tulang yang ikut. */
  blend(o, w, mask) {
    if (w <= 0) return this;
    const n = this.q.length / 4;
    for (let i = 0; i < n; i++) {
      if (mask && !mask[i]) continue;
      const j = i * 4, a = this.q, b = o.q;
      const s = a[j] * b[j] + a[j + 1] * b[j + 1] + a[j + 2] * b[j + 2] + a[j + 3] * b[j + 3] < 0 ? -w : w;
      const k = 1 - w;
      const x = a[j] * k + b[j] * s, y = a[j + 1] * k + b[j + 1] * s, z = a[j + 2] * k + b[j + 2] * s, u = a[j + 3] * k + b[j + 3] * s;
      const l = 1 / Math.hypot(x, y, z, u);
      a[j] = x * l; a[j + 1] = y * l; a[j + 2] = z * l; a[j + 3] = u * l;
      for (let c = i * 3; c < i * 3 + 3; c++) this.p[c] += (o.p[c] - this.p[c]) * w;
    }
    return this;
  }
}

export class Rig {
  /** root: Object3D yang berisi armature (scene GLB atau salinannya). */
  constructor(root) {
    this.root = root;
    this.bones = [];
    root.updateMatrixWorld(true);
    root.traverse((n) => { if (n.isBone) this.bones.push(n); });
    const index = new Map(this.bones.map((b, i) => [b, i]));
    this.names = this.bones.map(nameOf);
    this.id = Object.fromEntries(this.names.map((n, i) => [n, i]));
    this.parent = this.bones.map((b) => index.get(b.parent) ?? -1);
    const n = this.count = this.bones.length;
    this.rest = new Pose(n);
    this.bones.forEach((b, i) => { setQ(this.rest.q, i, b.quaternion.toArray()); setP(this.rest.p, i, b.position.toArray()); });
    // Node di atas tulang teratas (object armature) membawa skala badan.
    const top = this.bones[0]?.parent;
    const m = new THREE.Matrix4();
    for (let o = top; o && o !== root; o = o.parent) m.premultiply(o.matrix);
    const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
    m.decompose(p, q, s);
    this.baseP = p.toArray(); this.baseQ = q.toArray(); this.scale = s.y;
    this.wq = new Float64Array(n * 4); this.wp = new Float64Array(n * 3);
    this.pose = new Pose(n).copy(this.rest);
    this.fk();
    this.restWq = this.wq.slice(); this.restWp = this.wp.slice();
  }

  fk(from = 0, pose = this.pose) {
    for (let i = from; i < this.count; i++) {
      const pa = this.parent[i];
      const pq = pa < 0 ? this.baseQ : getQ(this.wq, pa), pp = pa < 0 ? this.baseP : getP(this.wp, pa);
      setQ(this.wq, i, qmul(pq, getQ(pose.q, i)));
      setP(this.wp, i, add(pp, qrot(pq, mul(getP(pose.p, i), this.scale))));
    }
    return this;
  }

  pos(name) { return getP(this.wp, this.id[name]); }
  quat(name) { return getQ(this.wq, this.id[name]); }
  restPos(name) { return getP(this.restWp, this.id[name]); }
  /** Putaran tulang relatif posisi istirahat, di sumbu badan (+Z depan). */
  turnOf(name) { const i = this.id[name]; return qmul(getQ(this.wq, i), qinv(getQ(this.restWq, i))); }

  /** Putar tulang dengan dq di sumbu badan, pusatnya pangkal tulang itu. */
  rotate(name, dq) {
    const i = this.id[name];
    if (i !== undefined) this.setWorldQ(name, qmul(dq, getQ(this.wq, i)));
  }

  setWorldQ(name, q) {
    const i = this.id[name], pa = this.parent[i];
    setQ(this.pose.q, i, qnorm(qmul(qinv(pa < 0 ? this.baseQ : getQ(this.wq, pa)), q)));
    this.fk(i);
  }

  /** Geser tulang (dipakai pinggul) di sumbu badan, meter. */
  shift(name, d) {
    const i = this.id[name], pa = this.parent[i];
    const l = mul(qrot(qinv(pa < 0 ? this.baseQ : getQ(this.wq, pa)), d), 1 / this.scale);
    for (let c = 0; c < 3; c++) this.pose.p[i * 3 + c] += l[c];
    this.fk(i);
  }

  /**
   * IK dua tulang. Arah tekuk mengikuti pose yang sudah ada; `hint` cuma jadi
   * penentu waktu tungkainya nyaris lurus, supaya lutut tidak bolak-balik.
   */
  ik(upper, lower, end, target, hint, endQ) {
    const a = this.pos(upper), b = this.pos(lower), c = this.pos(end);
    const l1 = len(sub(b, a)), l2 = len(sub(c, b));
    const d = sub(target, a), dist = len(d);
    const D = Math.min(Math.max(dist, Math.abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9998);
    const dir = norm(d);
    let pole = add(sub(b, a), mul(hint, 0.06 * l1));
    const old = norm(sub(c, a));
    // Buang komponen sepanjang garis lama dulu, lalu garis baru.
    pole = sub(pole, mul(old, dot(pole, old)));
    pole = norm(sub(pole, mul(dir, dot(pole, dir))));
    const ca = (l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), sa = Math.sqrt(Math.max(0, 1 - ca * ca));
    const knee = add(a, add(mul(dir, l1 * ca), mul(pole, l1 * sa)));
    const goal = add(a, mul(dir, D));
    this.rotate(upper, qbetween(norm(sub(b, a)), norm(sub(knee, a))));
    const b2 = this.pos(lower), c2 = this.pos(end);
    this.rotate(lower, qbetween(norm(sub(c2, b2)), norm(sub(goal, b2))));
    if (endQ) this.setWorldQ(end, endQ);
    return D - dist;
  }

  /** Tulis pose ke Bone three. */
  write() {
    const { q, p } = this.pose;
    for (let i = 0; i < this.count; i++) {
      this.bones[i].quaternion.set(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3]);
      this.bones[i].position.set(p[i * 3], p[i * 3 + 1], p[i * 3 + 2]);
    }
  }
}

// ------------------------------------------------------------------- klip

const FEET = ['L', 'R'];

/** Pustaka gerak dari motions.glb + motions.json. */
export class ClipLibrary {
  constructor(gltf, meta = {}) {
    this.rig = new Rig(gltf.scene);
    this.clips = {};
    for (const c of gltf.animations) this.clips[c.name] = this.#prepare(c, (meta.clips ?? meta)[c.name] ?? {});
  }

  #prepare(clip, meta) {
    let t0 = Infinity, t1 = 0;
    for (const tr of clip.tracks) { t0 = Math.min(t0, tr.times[0]); t1 = Math.max(t1, tr.times[tr.times.length - 1]); }
    const tracks = [];
    for (const tr of clip.tracks) {
      const dotAt = tr.name.lastIndexOf('.'), prop = tr.name.slice(dotAt + 1), node = tr.name.slice(0, dotAt);
      const bone = this.rig.bones.find((b) => b.name === node);
      if (!bone || prop === 'scale') continue;
      tracks.push({ bone: nameOf(bone), q: prop === 'quaternion', it: tr.createInterpolant() });
    }
    const c = {
      name: clip.name, tracks, t0,
      dur: Math.max(1e-3, t1 - t0),
      loop: meta.loop ?? /idle|walk|run|talk|listen|ride|sit_idle|sweep|cook|lean|phone|eat/.test(clip.name),
      speed: meta.speed || 0,
      // Satu klip jalan bisa berisi beberapa siklus langkah.
      cycle: meta.cycle || Math.max(1e-3, t1 - t0),
      meta,
    };
    this.#analyse(c);
    return c;
  }

  get(name) {
    const c = this.clips[name];
    if (!c) throw new Error(`Klip "${name}" tidak ada. Yang ada: ${Object.keys(this.clips).join(', ')}`);
    return c;
  }
  has(name) { return !!this.clips[name]; }

  /** Pose klip pada detik `u` (sudah digulung atau dijepit) ke `out`. */
  sample(clip, u, out, rig = this.rig) {
    out.copy(rig.rest);
    const t = clip.t0 + (clip.loop ? ((u % clip.dur) + clip.dur) % clip.dur : Math.min(Math.max(u, 0), clip.dur));
    for (const tr of clip.tracks) {
      const i = rig.id[tr.bone];
      if (i === undefined) continue;
      const v = tr.it.evaluate(t);
      if (tr.q) { const l = 1 / Math.hypot(v[0], v[1], v[2], v[3]); for (let c = 0; c < 4; c++) out.q[i * 4 + c] = v[c] * l; }
      // Cuma root dan hips yang boleh bergeser; panjang tulang lain milik kerangka.
      else if (tr.bone === 'hips' || tr.bone === 'root') for (let c = 0; c < 3; c++) out.p[i * 3 + c] = v[c];
    }
    return out;
  }

  // Cari kapan tiap telapak menapak, langsung dari geraknya. Lebih bisa
  // dipercaya daripada angka tulisan tangan, dan tetap jalan kalau klip diubah.
  #analyse(c) {
    const loco = c.speed > 0 || /walk|run/.test(c.name);
    if (!loco) c.cycle = c.dur;
    const N = 120, rig = this.rig, ball = { L: [], R: [] }, hips = [], rest = {};
    for (const s of FEET) rest[s] = rig.restPos(`toe_${s}`)[1];
    for (let k = 0; k < N; k++) {
      this.sample(c, (k / N) * c.cycle, rig.pose); rig.fk();
      for (const s of FEET) ball[s].push(rig.pos(`toe_${s}`));
      hips.push(rig.pos('hips'));
    }
    const low = Math.min(...FEET.map((s) => Math.min(...ball[s].map((p) => p[1]))));
    c.hips0 = hips[0]; c.hipsEnd = hips[N - 1];
    // Klip diam: kedua telapak rendah dan nyaris tidak bergeser.
    c.grounded = FEET.every((s) => ball[s].every((p) => p[1] < rest[s] + 0.03 && len(sub(p, ball[s][0])) < 0.03));
    if (!loco) return;
    const dt = c.cycle / N;
    const vel = (s, k) => (ball[s][(k + 1) % N][2] - ball[s][(k + N - 1) % N][2]) / (2 * dt);
    if (!(c.speed > 0)) {
      const vs = [];
      for (const s of FEET) for (let k = 0; k < N; k++) if (ball[s][k][1] < low + 0.012) vs.push(-vel(s, k));
      vs.sort((a, b) => a - b);
      c.speed = vs[vs.length >> 1] || 0;
    }
    if (!(c.speed > 0.05)) return;
    c.contacts = {};
    for (const s of FEET) {
      const on = ball[s].map((p, k) => p[1] < low + 0.02 && Math.abs(vel(s, k) + c.speed) < c.speed * 0.5);
      // Lubang satu-dua sampel di tengah tapak cuma derau.
      for (let k = 0; k < N; k++) if (!on[k] && on[(k + N - 1) % N] && (on[(k + 1) % N] || on[(k + 2) % N])) on[k] = true;
      let best = [0, 0];
      for (let k = 0; k < N; k++) {
        if (!on[k] || on[(k + N - 1) % N]) continue;
        let n = 0; while (n < N && on[(k + n) % N]) n++;
        if (n > best[1]) best = [k, n];
      }
      if (best[1] < 6) { c.contacts = null; break; }
      const a = best[0] / N, b = a + (best[1] - 1) / N, mid = ((a + b) / 2) * N;
      const at = (k) => ball[s][((Math.round(k) % N) + N) % N];
      // Kemajuan ayunan 0..1 diukur terhadap tanah, supaya ayunan kaki tetap
      // berbentuk seperti di klip walau jaraknya disetel ulang.
      const n0 = Math.round(b * N), n1 = Math.round((a + 1) * N), prog = [];
      for (let k = n0; k <= n1; k++) prog.push(at(k)[2] + c.speed * dt * (k - n0) - at(n0)[2]);
      const total = prog[prog.length - 1] || 1;
      c.contacts[s] = { a, b, mid: at(mid), swing: prog.map((v) => v / total) };
    }
  }
}
