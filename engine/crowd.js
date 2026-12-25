// crowd.js: isi jalanan. Orang lewat, orang nongkrong, penjual, kendaraan,
// dan kucing. Semua ber-seed dan fungsi murni dari t; yang di luar kamera
// tidak dihitung. Lihat README.md.
import * as THREE from 'three';
import { hash, mulberry, clamp, ss, vnoise } from '/core/lib.js';
import { Actor, PERSONAS, seatBack } from './actor.js';
import { loadGLB, loadJSON, spawn, nameOf, mapMaterials } from './assets.js';
import { buildPath } from './gait.js';

const mod = (x, n) => ((x % n) + n) % n;
const pick = (arr, r) => arr[Math.min(arr.length - 1, Math.floor(r * arr.length))];

export const isTraffic = (e) => e.tag === 'traffic';

/** Bungkus kendaraan: roda dan setang siap digerakkan. */
export class Vehicle {
  constructor(gltf, { tint, scale = 1 } = {}) {
    this.group = new THREE.Group();
    this.model = gltf.scene.clone(true); this.model.scale.setScalar(scale);
    this.group.add(this.model);
    if (tint) {
      const c = new THREE.Color(tint);
      mapMaterials(this.model, (m) => { if (m.name !== 'paint_body') return m; const k = m.clone(); k.color.copy(c); return k; });
    }
    this.group.updateMatrixWorld(true);
    this.wheels = []; this.marks = {}; this.spin = [];
    this.model.traverse((n) => {
      const name = nameOf(n);
      if (name === 'steer_axis' || (name === 'steer' && !this.steer)) this.steer = name === 'steer_axis' ? n : this.steer ?? n;
      if (/^(kick_?)?stand/.test(name)) this.stand = n;
      if (name.startsWith('mark_')) this.marks[name.slice(5)] = n;
      if (/^wheel/.test(name) && !/^wheel/.test(nameOf(n.parent))) {
        const mesh = n.isMesh ? n : n.getObjectByProperty('isMesh', true);
        if (!mesh) return;
        mesh.geometry.computeBoundingBox();
        const s = mesh.geometry.boundingBox.getSize(new THREE.Vector3()), dims = [s.x, s.y, s.z];
        // As roda = sisi paling tipis; jari-jarinya sisi terlebar.
        const ax = dims.indexOf(Math.min(...dims));
        this.wheels.push({ n, axis: new THREE.Vector3(+(ax === 0), +(ax === 1), +(ax === 2)), r: (Math.max(...dims) / 2) * scale, q: n.quaternion.clone() });
      }
      if (/^(pedals|fan_blades)$/.test(name)) this.spin.push({ n, q: n.quaternion.clone() });
    });
    if (this.steer) this.steerQ = this.steer.quaternion.clone();
    this.length = new THREE.Box3().setFromObject(this.model).getSize(new THREE.Vector3()).z;
    this.twoWheel = this.wheels.length > 0 && this.wheels.every((w) => Math.abs(new THREE.Vector3().setFromMatrixPosition(w.n.matrixWorld).x) < 0.12);
  }

  /** pos di lantai, ry arah, s jarak tempuh (m), turn: laju belok (rad/m). */
  set({ x, y = 0, z, ry, s = 0, turn = 0, v = 0, t = 0, seed = 0, pitch = 0 }) {
    const g = this.group, idle = v < 0.05;
    if (this.stand) this.stand.visible = idle; // standar cuma turun kalau parkir
    g.position.set(x, y, z);
    const q = new THREE.Quaternion();
    // Motor rebah ke dalam belokan; mobil cuma mengayun kecil di suspensi.
    const lean = this.twoWheel ? clamp(-Math.atan((v * v * turn) / 9.8), -0.5, 0.5) : clamp(turn * v * 0.05, -0.05, 0.05);
    const buzz = idle ? Math.sin(t * 60 + seed) * 0.0008 : (vnoise(s * 1.7 + seed) - 0.5) * 0.012;
    g.rotation.set(pitch + buzz * 0.5, ry, lean, 'YXZ'); g.position.y += Math.max(0, buzz) * 0.5;
    for (const w of this.wheels) w.n.quaternion.copy(w.q).multiply(q.setFromAxisAngle(w.axis, mod(s / w.r, Math.PI * 2)));
    for (const p of this.spin) p.n.quaternion.copy(p.q).multiply(q.setFromAxisAngle(new THREE.Vector3(1, 0, 0), mod(s * 1.6, Math.PI * 2)));
    if (this.steer) this.steer.quaternion.copy(this.steerQ).multiply(q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), clamp(turn * 1.1, -0.6, 0.6)));
    g.updateMatrixWorld(true);
    return this;
  }
}

/**
 * Dudukkan tokoh di kendaraan. frame(t) memberi masukan Vehicle.set, jadi
 * badan bisa dihitung di detik mana pun. Setel lagi vehicle.set(frame(t))
 * sesudah actor.update(t). slot: 'rider' atau 'passenger'.
 */
export function mountRider(actor, vehicle, { at = 0, slot = 'rider', clip, frame } = {}) {
  const inv = new THREE.Matrix4(), local = (n) => { vehicle.group.updateMatrixWorld(true); return new THREE.Matrix4().multiplyMatrices(inv.copy(vehicle.group.matrixWorld).invert(), n.matrixWorld); };
  const m = vehicle.marks[slot]; if (!m) return actor;
  const name = clip ?? (vehicle.twoWheel && slot === 'rider' && actor.lib.has('ride_motor') ? 'ride_motor' : 'sit_idle');
  const seat = actor.lib.get(name).meta.seat ?? { height: 0.34, back: 0.17 };
  const o = new THREE.Vector3().setFromMatrixPosition(local(m)), k = actor.scale;
  const root = new THREE.Vector3(o.x, o.y - seat.height * k, o.z + seatBack(seat) * k), e = new THREE.Euler();
  // Kabin mobil dibuat lebih pendek dari kepala tokoh yang besar. Badannya
  // diturunkan sampai kepala muat; pinggulnya tenggelam di jok, tidak terlihat.
  if (!vehicle.twoWheel) {
    const top = new THREE.Box3().setFromObject(vehicle.model).max.y - vehicle.group.position.y;
    root.y = Math.min(root.y, top - 0.09 - actor.headTop(name));
    // Telapaknya ditaruh di lantai kabin, kalau tidak kakinya menembus ke jalan.
    for (const [s, x] of [['L', 0.1], ['R', -0.1]]) actor.pin(`foot_${s}`, at - 1, Infinity, (t) => { if (frame) vehicle.set(frame(t)); return new THREE.Vector3(root.x + x * k, 0.4, root.z + 0.12).applyMatrix4(vehicle.group.matrixWorld); }, { fade: 0.01 });
  }
  const sync = (t) => { if (frame) vehicle.set(frame(t)); };
  actor.ride(at, (t) => { sync(t); const p = root.clone().applyMatrix4(vehicle.group.matrixWorld); e.setFromRotationMatrix(vehicle.group.matrixWorld, 'YXZ'); return { x: p.x, y: p.y, z: p.z, rx: e.x, ry: e.y, rz: e.z }; }, name);
  actor.springsOn = actor.springsOn && !!frame;
  const pre = slot === 'rider' ? '' : 'passenger_';
  for (const s of ['L', 'R']) {
    const g = vehicle.marks[`${pre}grip_${s}`];
    if (g) actor.pin(`hand_${s}`, at - 1, Infinity, (t) => { sync(t); g.updateWorldMatrix(true, false); return new THREE.Vector3().setFromMatrixPosition(g.matrixWorld); }, { fade: 0.01 });
    const f = vehicle.twoWheel && vehicle.marks[`${pre}foot_${s}`];
    if (f) actor.pin(`foot_${s}`, at - 1, Infinity, (t) => { sync(t); f.updateWorldMatrix(true, false); return new THREE.Vector3().setFromMatrixPosition(f.matrixWorld); }, { fade: 0.01 });
  }
  return actor;
}

// Ganti warna baju sesuai daftar `tints` di npc/index.json. Material hasil
// ganti dipakai bersama oleh semua yang memakai warna itu.
function dress(actor, src, k) {
  src.dressed ??= new Map();
  const tint = src.info.tints[k];
  mapMaterials(actor.group, (m) => {
    if (!tint[m.name]) return m;
    const key = `${k}/${m.name}`;
    if (!src.dressed.has(key)) { const c = m.clone(); c.color.set(tint[m.name]); src.dressed.set(key, c); }
    return src.dressed.get(key);
  });
}

export class Crowd {
  /** lib: ClipLibrary. npcs: [{ url, id }] hasil loadNPCs(). ground: (x, z) => y. */
  constructor({ lib, npcs = [], ground = null, seed = 1, name = 'crowd' } = {}) {
    Object.assign(this, { lib, npcs, ground, seed });
    this.group = new THREE.Group(); this.group.name = name;
    this.members = []; this.count = { drawn: 0, total: 0 };
    this.avoid = null; this.uses = new Map(); this.last = null; this.far = 80; // lebih jauh dari ini orang tidak digambar
    this.rnd = mulberry(Math.floor(seed * 7919) + 3);
  }

  #actor(opts = {}) {
    const i = this.members.length, r = this.rnd;
    const list = opts.models ? this.npcs.filter((n) => opts.models.includes(n.id.replace(/^npc_/, ''))) : this.npcs;
    const pool = list.length ? list : this.npcs;
    if (!pool.length) return null;
    // Warna baju boleh beda, wajahnya tetap sama. Jadi semua model dipakai
    // dulu sebelum ada yang muncul dua kali, dan tidak pernah beruntun.
    const uses = (n) => this.uses.get(n.id) ?? 0, least = Math.min(...pool.filter((n) => n !== this.last || pool.length === 1).map(uses));
    const src = pick(pool.filter((n) => uses(n) === least && (n !== this.last || pool.length === 1)), r());
    this.uses.set(src.id, least + 1); this.last = src;
    // Badan yang sama dibedakan lewat tinggi, watak, dan irama.
    const persona = { ...PERSONAS.default, chest: -3 + r() * 8, head: -2 + r() * 6, shoulders: -4 + r() * 6, tempo: 0.9 + r() * 0.22, amp: 0.7 + r() * 0.5 };
    const a = new Actor(spawn(src.gltf), this.lib, { id: `${src.id}_${i}`, seed: this.seed * 13.1 + i * 2.37, persona, scale: opts.scale ?? 0.96 + r() * 0.08, ground: this.ground, springs: false, ...opts });
    // Langkah lebar menembus rok, jadi yang memakai rok jalan biasa saja.
    a.info = { ...src.info };
    if (a.info.walk_clip === 'walk_brisk' && (src.info.gender === 'f' || /nenek|ibu/.test(src.id))) a.info.walk_clip = 'walk';
    // Tangannya menahan gendongan, jadi klip lain apa pun akan menembus bayinya.
    if (/ibu_gendong/.test(src.id) && this.lib.has('baby_hold_walk')) Object.assign(a.info, { walk_clip: 'baby_hold_walk', idle_clips: ['baby_hold_idle'], handsFull: true });
    const tint = r(), n = (a.info.tints?.length ?? 0) + 1, k = Math.floor(tint * n) - 1;
    if (k >= 0) dress(a, src, k);
    if (!opts.riding) a.show('prop_helmet', false);
    return a;
  }

  #add(member) { this.members.push(member); this.group.add(member.root); this.count.total++; return member; }

  /**
   * Pejalan kaki yang masuk dan keluar lintasan berulang-ulang. Mulai dan
   * akhir lintasan sebaiknya di luar pandangan kamera.
   *   lanes: [[ [x,z], ... ], ...]; spread: jarak menepi ke kiri jalan (m)
   */
  addWalkers({ lanes, count = 6, spread = 0.35, clips, models, gap = 4, speed } = {}) {
    const r = this.rnd;
    for (let i = 0; i < count; i++) {
      let lane = lanes[i % lanes.length]; if (r() < 0.5) lane = [...lane].reverse();
      // Geser ke kiri arah jalannya, jadi yang berpapasan tidak saling tembus.
      const off = (0.6 + 0.4 * r()) * spread, a = this.#actor({ models });
      if (!a) return this;
      const pts = lane.map((p, k) => { const q = lane[Math.min(lane.length - 1, k + 1)], o = lane[Math.max(0, k - 1)], d = Math.atan2(q[0] - o[0], q[1] - o[1]); return [p[0] + Math.cos(d) * off, p[1] - Math.sin(d) * off]; });
      const have = ((!a.info.handsFull && clips) || (a.info.walk_clip ? [a.info.walk_clip] : ['walk', 'walk', 'walk_brisk', 'walk_tired'])).filter((c) => this.lib.has(c)), end = a.walk(0, pts, { clip: pick(have, r()), through: true, speed });
      if (this.lib.has('phone_look') && r() < 0.25 && !a.info.handsFull) a.layer(-1, 'phone_look', { mask: 'arm_R' });
      const period = end + gap * (0.5 + r()), phase = ((i + r() * 0.6) / count) * period;
      const m = { root: a.group, actor: a, radius: 1.4, phase, period, at: (t) => { const u = mod(t + m.phase, period); return u < end ? u : null; } };
      this.#add(m);
    }
    return this;
  }

  /**
   * Orang diam di tempat. spots: [{ pos|x,z, ry, clips?, sit?: mark, talkTo?: indeks }]
   * talkTo membuat dua orang saling lihat dan bergantian bicara.
   */
  addLoiterers({ spots, models, dur = 180 } = {}) {
    const r = this.rnd, made = [];
    for (const s of spots) {
      const [x, , z] = s.pos ? (s.pos.length > 2 ? s.pos : [s.pos[0], 0, s.pos[1]]) : [s.x, 0, s.z];
      const a = this.#actor({ x, z, y: s.y, ry: s.ry ?? 0, models: s.models ?? models });
      if (!a) break;
      const own = a.info.idle_clips?.filter((c) => !/sit|squat|cook|lean/.test(c));
      const clips = (a.info.handsFull ? own : s.clips ?? (s.sit ? ['sit_idle'] : own ?? ['idle', 'idle_hips', 'listen', 'phone_look', 'idle_tired'])).filter((c) => this.lib.has(c));
      a.clips[0].clip = clips[0];
      if (s.sit) a.sit(-1, s.sit, { snap: true, clip: clips[0] });
      for (let t = 4 + r() * 6; t < dur && clips.length > 1; t += 7 + r() * 9) a.play(t, pick(clips, r()), { fade: 0.6 });
      made.push(a);
      this.#add({ root: a.group, actor: a, radius: 1.4, at: (t) => t });
    }
    spots.forEach((s, i) => {
      if (s.talkTo === undefined || !made[i] || !made[s.talkTo]) return;
      const a = made[i], b = made[s.talkTo], first = i < s.talkTo;
      a.look(-1, b);
      for (let t = first ? 0.5 : 3.6; t < dur; t += 6.2) {
        a.say(t, { dur: 2.4 + hash(t + i) * 0.5 });
        const c = pick(['talk_a', 'talk_b', 'talk_big'].filter((n) => this.lib.has(n)), hash(t * 1.7 + i));
        if (c && !a.info.handsFull) { a.play(t - 0.2, c, { fade: 0.4 }); a.play(t + 2.8, this.lib.has('listen') ? 'listen' : 'idle', { fade: 0.5 }); }
      }
    });
    return this;
  }

  /** Penjual: berdiri di mark dan memainkan klip kerja. cart: Object3D opsional. */
  addVendor({ mark, clip = 'cook', models, cart, cartPos, cartRy = 0 }) {
    const a = this.#actor({ x: mark.pos[0], y: mark.pos[1], z: mark.pos[2], ry: mark.ry, clip: this.lib.has(clip) ? clip : 'idle', models });
    if (a) this.#add({ root: a.group, actor: a, radius: 1.4, at: (t) => t });
    if (cart) { cart.position.fromArray(cartPos ?? mark.pos); cart.rotation.y = cartRy; this.group.add(cart); }
    return this;
  }

  /**
   * Lalu lintas. assets: [{ id, gltf }] dari loadNPCs(['props/motor_a', ...]); lane: titik-titik; count, speed (m/s).
   * Yang satu jalur punya kecepatan sama, jadi tidak pernah saling tembus.
   */
  addTraffic({ assets, lane, count = 5, speed = 7, tints = [null, '#A9C6D3', '#C4623F', '#E0A63A', '#6E8052', '#F3E3C7'], riders = true, spread = 0.25, y = 0, items } = {}) {
    const path = buildPath(lane, { radius: 4, ds: 0.4 }), r = this.rnd;
    if (items) count = items.length;
    for (let i = 0; i < count && assets.length; i++) {
      const it = items?.[i], src = (it && assets.find((a) => a.id === it.asset)) ?? pick(assets, r()), v = new Vehicle(src.gltf, { tint: pick(tints, r()) }), seed = r() * 100, side = it ? it.side : (r() - 0.5) * 2 * spread;
      const start = it ? it.s : ((i + r() * 0.35) / count) * path.length, root = new THREE.Group();
      root.add(v.group);
      const frame = (t) => {
        const s = mod(start + speed * t, path.length), [x, z] = path.pos(s), ry = path.yaw(s);
        const turn = (path.yaw(s + 1) - path.yaw(s - 1)) / 2, w = side + Math.sin(t * 0.4 + seed) * 0.08;
        const X = x + Math.cos(ry) * w, Z = z - Math.sin(ry) * w;
        return { x: X, z: Z, y: this.ground?.(X, Z) ?? y, ry, s: speed * t, turn, v: speed, t, seed };
      };
      let actor = null;
      if (riders && v.marks.rider) {
        const ojol = this.npcs.filter((n) => /ojol/.test(n.id)).map((n) => n.id.replace(/^npc_/, ''));
        actor = this.#actor({ ground: null, riding: true, models: /ojol/.test(src.id) && ojol.length ? ojol : undefined });
        if (actor) { mountRider(actor, v, { frame }); root.add(actor.group); }
      }
      this.#add({ root, vehicle: v, frame, actor, radius: Math.max(2, v.length), at: (t) => t, center: v.group.position });
    }
    return this;
  }

  /**
   * Jalankan kendaraan ber-tag `traffic` di layout. Di t = 0 posisinya sama
   * dengan layout. Muat dunianya dengan skip: isTraffic supaya tidak dobel.
   */
  addLayoutTraffic(entries, assets, { reach = 90, speed = 7, ...rest } = {}) {
    const list = entries.filter(isTraffic);
    for (const dir of [1, -1]) {
      const mine = list.filter((e) => Math.sign(Math.cos(e.rotY ?? 0)) === dir);
      if (!mine.length) continue;
      const x = mine.reduce((a, e) => a + e.pos[0], 0) / mine.length;
      this.addTraffic({ ...rest, assets, speed, y: mine[0].pos[1], lane: [[x, -reach * dir], [x, reach * dir]], items: mine.map((e) => ({ asset: e.asset, s: e.pos[2] * dir + reach, side: (e.pos[0] - x) * dir })) });
    }
    return this;
  }

  /** Kucing dan ayam: napas, kibas ekor, sesekali menoleh. spots: [{ x, y, z, ry }]. */
  addAnimals({ assets, spots }) {
    spots.forEach((s, i) => {
      const g = assets[i % assets.length].gltf.scene.clone(true), seed = this.seed * 3.1 + i * 7.7, parts = {}, rest = new Map();
      g.traverse((n) => { const k = nameOf(n); if (/^(head|tail|body)$/.test(k)) { parts[k] = n; rest.set(n, n.quaternion.clone()); } });
      g.position.set(s.x, s.y ?? this.ground?.(s.x, s.z) ?? 0, s.z); g.rotation.y = s.ry ?? hash(seed) * 6.28;
      const q = new THREE.Quaternion(), e = new THREE.Euler(), turn = (n, x, y, z) => n && n.quaternion.copy(rest.get(n)).multiply(q.setFromEuler(e.set(x, y, z)));
      this.#add({
        root: g, radius: 0.6, at: (t) => t, pose: (t) => {
          const b = Math.sin(t * 2.1 + seed); g.scale.set(1 + b * 0.006, 1 - b * 0.004, 1 + b * 0.006);
          const P = 3.3, k = Math.floor(t / P), w = ss((t / P - k) / 0.16), at = (j) => (hash(seed + j * 1.91) - 0.5) * 1.1;
          turn(parts.head, (vnoise(t * 0.5 + seed) - 0.5) * 0.2, at(k - 1) + (at(k) - at(k - 1)) * w, 0);
          turn(parts.tail, 0, Math.sin(t * 1.3 + seed) * 0.22 * (0.4 + vnoise(t * 0.4 + seed)), 0);
        },
      });
    });
    return this;
  }

  // Pejalan yang jadwalnya bikin tabrakan digeser waktunya, bukan jalurnya.
  // Dicek sekali di awal untuk `span` detik pertama, jadi hasilnya tetap murni
  // dari t. Yang tidak kebagian celah lebih baik tidak muncul daripada menembus.
  #settle(span = 14, step = 0.2) {
    this.settled = true;
    const n = Math.ceil(span / step) + 1, busy = [];
    const track = (at, r) => { const p = []; for (let i = 0; i < n; i++) p.push(at(i * step)); busy.push({ p, r }); };
    const spot = (a, u) => { if (u === null) return null; const p = a.rootAt(u).p; return [p[0], p[2]]; };
    for (const a of this.avoid?.() ?? []) track((t) => spot(a, t), 0.62);
    for (const m of this.members) if (!m.period) {
      if (m.vehicle) track((t) => { const f = m.frame(t); return [f.x, f.z]; }, Math.min(1.5, m.vehicle.length / 2) + 0.3);
      else track((t) => (m.actor ? spot(m.actor, t) : [m.root.position.x, m.root.position.z]), m.actor ? 0.6 : 0.4);
    }
    for (const m of this.members) {
      if (!m.period) continue;
      const base = m.phase, clear = () => { for (let i = 0; i < n; i++) { const a = spot(m.actor, m.at(i * step)); if (a) for (const b of busy) { const q = b.p[i]; if (q && Math.hypot(a[0] - q[0], a[1] - q[1]) < b.r) return false; } } return true; };
      let ok = false;
      for (let k = 0; k < 40 && !ok; k++) { m.phase = base + (m.period * (k % 2 ? -1 : 1) * Math.ceil(k / 2)) / 40; ok = clear(); }
      if (!ok) { m.at = () => null; continue; }
      track((t) => spot(m.actor, m.at(t)), 0.6);
    }
  }

  /** Setel semua ke detik t. camera: untuk membuang yang di luar pandangan. */
  update(t, camera) {
    if (!this.settled) this.#settle();
    let fr = null;
    if (camera) { camera.updateMatrixWorld(); fr = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse)); }
    const s = new THREE.Sphere();
    this.count.drawn = 0;
    for (const m of this.members) {
      const u = m.at(t);
      if (u === null) { m.root.visible = false; continue; }
      if (m.vehicle) m.vehicle.set(m.frame(t));
      const c = m.center ?? (m.actor ? s.center.fromArray(m.actor.rootAt(u).p) : m.root.position);
      s.center.copy(c); s.center.y += 0.7;
      // Kelonggaran 3 m: orang di luar frame masih boleh menjatuhkan bayangan
      // ke dalamnya.
      s.radius = m.radius + 3;
      const on = (!fr || fr.intersectsSphere(s)) && !(camera && m.actor && !m.vehicle && camera.position.distanceTo(s.center) > this.far);
      m.root.visible = on;
      if (!on) continue;
      this.count.drawn++;
      if (m.actor) m.actor.update(u);
      if (m.vehicle) m.vehicle.set(m.frame(t));
      m.pose?.(t);
    }
    return this;
  }
}

/** Muat NPC yang berkasnya ada. ids: nama berkas di glb/npc/. */
export async function loadNPCs(ids, base = 'glb') {
  const list = await Promise.all(ids.map(async (id) => ({ id: id.replace(/.*\//, ''), gltf: await loadGLB(`${base}/${id.includes('/') ? id : `npc/${id}`}.glb`) })));
  return list.filter((n) => n.gltf);
}

/**
 * Semua NPC yang terdaftar di npc/index.json, atau `ids` saja kalau diisi.
 * Isi daftarnya (tints, walk) ikut terbawa di `info` dan dipakai Crowd.
 */
export async function loadNPCList(ids, base = 'glb') {
  const j = await loadJSON(`${base}/npc/index.json`);
  if (!j) return ids ? loadNPCs(ids, base) : [];
  const src = j.npcs ?? j.items ?? j, rows = Array.isArray(src) ? src : Object.entries(src).map(([id, v]) => ({ id, ...v }));
  const pickId = (r) => (typeof r === 'string' ? r : r.id ?? r.name ?? r.file).replace(/.*\//, '').replace(/\.glb$/, '');
  const want = rows.filter((r) => { const id = pickId(r); return !ids || ids.includes(id) || ids.includes(id.replace(/^npc_/, '')); });
  const list = await Promise.all(want.map(async (r) => ({ id: pickId(r), info: typeof r === 'string' ? {} : r, gltf: await loadGLB(`${base}/npc/${pickId(r)}.glb`) })));
  return list.filter((n) => n.gltf);
}
