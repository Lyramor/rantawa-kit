// actor.js: satu tokoh. Posenya fungsi murni dari t; lihat README.md.
import * as THREE from 'three';
import { clamp, lerp, ss, seg, hash, vnoise } from '/core/lib.js';
import { loadGLB, loadJSON, spawn, nameOf, v3 } from './assets.js';
import { Rig, Pose, ClipLibrary, X, Y, Z, add, sub, mul, dot, cross, len, norm, mix3, qmul, qinv, qrot, qaxis, qyaw, qslerp, qbetween } from './rig.js';
import { EMOTIONS, blinkAt, dartAt, buildSpeech, mouthAt, beatAt, envAt } from './face.js';
import { buildPath, planWalk, planTurn, wrap } from './gait.js';

const D = Math.PI / 180;
const SIDES = ['L', 'R'];
const pitch = (deg) => qaxis(X, deg * D);

// Watak. head/chest: condong ke depan (derajat); shoulders: naik (+)/jatuh (-);
// tempo: laju klip; amp: besar gestur; gaze: seberapa rajin kepala ikut melirik.
export const PERSONAS = {
  default: { chest: 0, head: 0, shoulders: 0, tempo: 1, amp: 1, blink: 1, nod: 1, gaze: 1 },
  jaya: { chest: 3, head: 1, shoulders: -4, tempo: 0.96, amp: 0.95 },
  endang: { chest: -3, head: -2, shoulders: 1, tempo: 1, amp: 1.1, nod: 1.3 },
  ucup: { chest: -1, head: -2, shoulders: 3, tempo: 1.12, amp: 1.3, nod: 1.5, blink: 1.2 },
  nadia: { chest: -4, head: -1, shoulders: -1, tempo: 1.04, amp: 0.95 },
  wulan: { chest: 1, head: -1, shoulders: 1, tempo: 1.15, amp: 1.05 },
  somad: { chest: -7, head: -3, shoulders: 1, tempo: 0.88, amp: 0.95, nod: 0.8 },
  ibu: { chest: 2, head: 3, shoulders: -3, tempo: 0.85, amp: 0.8, nod: 0.8 },
  bapak: { chest: 5, head: 3, shoulders: -2, tempo: 0.82, amp: 0.6, nod: 0.5, gaze: 0.8 },
  tiara: { chest: 4, head: 6, shoulders: -3, tempo: 1, amp: 0.8, gaze: 0.7, blink: 0.8 },
};

const GESTURAL = /^(talk|idle|listen|sit_talk|sit_listen|sit_laugh|clap|dance|laugh|surprised|shrug|wave|point)/;
const AFTER = { sit_down: 'sit_idle', stand_up: 'idle', drink_sit: 'sit_idle', sit_laugh: 'sit_idle' };
const ONCE = /^(sit_down|stand_up|wave|point|surprised|facepalm|scratch_head|shrug|sigh)$/;

/** Muat pustaka gerak bersama. base = folder yang berisi motion/. */
export async function loadMotions(base = 'glb', file = 'motion/motions') {
  const [gltf, meta] = await Promise.all([loadGLB(`${base}/${file}.glb`), loadJSON(`${base}/${file}.json`)]);
  return gltf ? new ClipLibrary(gltf, meta ?? {}) : null;
}

/** Muat satu tokoh dari GLB. null kalau berkasnya belum ada. */
export async function loadActor(url, lib, opts = {}) {
  const gltf = await loadGLB(url);
  return gltf ? new Actor(spawn(gltf), lib, { id: url.replace(/.*\/|\.glb$/g, ''), ...opts }) : null;
}

const strSeed = (s) => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 9973; return h / 97; };
const insert = (list, e) => { let i = list.length; while (i > 0 && list[i - 1].at > e.at) i--; list.splice(i, 0, e); return e; };
const lastAt = (list, t) => { let i = list.length - 1; while (i > 0 && list[i].at > t) i--; return i; };
/** Jarak root ke depan titik dudukan, dari metadata klip. */
export const seatBack = (seat) => seat?.root_from_mark ?? seat?.back ?? seat?.hip_back ?? 0.17;
const soft = (x, lim) => lim * Math.tanh(x / lim);

export class Actor {
  /**
   * opts: { id, seed, persona: nama|objek, x, z, y, ry, clip, ground: (x,z)=>y,
   *         scale (pengali tambahan), springs: bool, timeline: [{at, clip, fade, offset, speed}] }
   */
  constructor(scene, lib, opts = {}) {
    this.id = opts.id ?? 'actor';
    this.lib = lib;
    this.group = new THREE.Group();
    this.group.name = `actor_${this.id}`;
    const holder = new THREE.Group();
    scene.scale.multiplyScalar(opts.scale ?? 1);
    holder.add(scene);
    this.group.add(holder);
    this.rig = new Rig(holder);
    this.scale = this.rig.scale;
    this.height = 1.6 * this.scale;
    this.seed = opts.seed ?? strSeed(this.id);
    const p = typeof opts.persona === 'object' ? opts.persona : PERSONAS[opts.persona ?? this.id];
    this.persona = { ...PERSONAS.default, ...p };
    this.ground = opts.ground ?? null;
    this.springsOn = opts.springs ?? true;

    this.morphs = [];
    scene.traverse((n) => {
      if (!n.isMesh) return;
      // Bounding sphere mesh ber-tulang mengikuti posisi istirahat; di sini
      // orangnya pindah ke mana-mana, jadi culling diurus per tokoh.
      n.frustumCulled = false;
      if (n.morphTargetDictionary) { n.morphTargetInfluences = n.morphTargetInfluences.slice(); this.morphs.push(n); }
    });

    const n = this.rig.count;
    this.tmp = [new Pose(n), new Pose(n), new Pose(n)];
    this.masks = {
      upper: Uint8Array.from(this.rig.names, (b) => +/^(spine|chest|neck|head|shoulder|upper_arm|forearm|hand|thumb|index|fingers)/.test(b)),
      arms: Uint8Array.from(this.rig.names, (b) => +/^(shoulder|upper_arm|forearm|hand|thumb|index|fingers)/.test(b)),
      arm_L: Uint8Array.from(this.rig.names, (b) => +/^(shoulder|upper_arm|forearm|hand|thumb_.|index_.|fingers_.)_L$/.test(b)),
      arm_R: Uint8Array.from(this.rig.names, (b) => +/^(shoulder|upper_arm|forearm|hand|thumb_.|index_.|fingers_.)_R$/.test(b)),
      head: Uint8Array.from(this.rig.names, (b) => +/^(neck|head)/.test(b)),
    };
    this.sockets = this.#buildSockets();
    this.chains = this.#buildChains();
    this.means = new Map();

    this.clips = [{ at: -Infinity, clip: opts.clip ?? 'idle', fade: 0, offset: undefined, speed: 1 }];
    this.moves = [{ kind: 'stand', at: -Infinity, x: opts.x ?? 0, z: opts.z ?? 0, y: opts.y, ry: opts.ry ?? 0 }];
    this.layers = []; this.looks = []; this.moods = [{ at: -Infinity, name: opts.emotion ?? 'neutral', amount: 1, fade: 0 }];
    this.speeches = []; this.pins = []; this.palms = []; this.props = []; this.cuts = []; this.lifts = []; this.nodList = [];
    this.bodyCache = new Map(); this.fullCache = new Map(); this.springCache = new Map();
    for (const e of opts.timeline ?? []) this.play(e.at, e.clip, e);
  }

  // ================================================================ naskah
  // Semua metode di bawah menambah kejadian ke garis waktu dan mengembalikan
  // detik selesainya, jadi gampang dirangkai: t = a.walk(t, ...); a.sit(t, ...).

  #dirty() { this.bodyCache.clear(); this.fullCache.clear(); this.springCache.clear(); }
  /** Buang cache. Perlu kalau target yang diikuti bergerak di luar fungsi t (mis. kendaraan). */
  refresh() { this.#dirty(); return this; }
  #loop(clip) { return this.lib.get(clip).loop && !ONCE.test(clip); }

  /** Mainkan klip mulai `at`. Klip sekali jalan otomatis kembali ke klip berulang. */
  play(at, clip, { fade = 0.35, offset, speed = 1, then } = {}) {
    const c = this.lib.get(clip);
    const prev = this.clips[lastAt(this.clips, at)];
    const loops = this.#loop(clip);
    insert(this.clips, { at, clip, fade, offset, speed });
    let end = at;
    if (!loops) {
      end = at + (c.dur - (offset ?? 0)) / (speed * this.persona.tempo);
      const back = then ?? AFTER[clip] ?? (this.#loop(prev.clip) ? prev.clip : 'idle');
      const f = Math.min(0.4, c.dur * 0.35);
      if (then !== null && this.lib.has(back)) insert(this.clips, { at: end - f, clip: back, fade: f, offset: AFTER[clip] ? 0 : undefined, speed: 1, auto: true });
    }
    this.#dirty();
    return end;
  }

  /** Klip cuma untuk sebagian badan (upper, arms, arm_L, arm_R, head), mis. main HP sambil jalan. */
  layer(at, clip, { until = Infinity, mask = 'upper', fade = 0.35, speed = 1, offset = 0, weight = 1 } = {}) {
    insert(this.layers, { at, clip: this.lib.get(clip), until, mask: this.masks[mask], fade, speed, offset, weight });
    this.#dirty(); return until;
  }

  /** Pindah seketika (untuk potongan kamera). */
  stand(at, { x, z, y, ry = 0 }) { insert(this.moves, { kind: 'stand', at, x, z, y, ry }); this.#dirty(); return at; }

  /** Berputar di tempat ke arah ry (radian), atau menghadap titik/tokoh. */
  turn(at, to, { dur } = {}) {
    const r = this.rootAt(at);
    let ry = to;
    if (typeof to !== 'number') { const p = this.#point(to, at); ry = Math.atan2(p[0] - r.p[0], p[2] - r.p[2]); }
    if (Math.abs(wrap(ry - r.yaw)) < 0.05) return at;
    const m = planTurn({ at, pos: [r.p[0], r.p[2]], from: r.yaw, to: ry, stance: this.#stance(at), dur });
    insert(this.moves, m); this.#dirty();
    return m.end;
  }

  /**
   * Jalan menyusuri titik-titik dari posisi sekarang.
   *   clip, speed (m/s), radius (belokan), face: arah hadap akhir (radian)
   *   through: true untuk yang masuk dan keluar layar sambil tetap berjalan
   */
  walk(at, points, { clip = 'walk', speed, radius, face, through = false, easeIn, easeOut, from, phase, brake = clip === 'run' && !through && this.lib.has('run_stop') } = {}) {
    const pts = Array.isArray(points[0]) || typeof points[0] === 'object' ? points : [points];
    const c = this.lib.get(clip);
    if (from || through) { const f = from ?? pts[0], q = v3(Array.isArray(f) && f.length === 2 ? [f[0], 0, f[1]] : f), b = buildPath(pts, { radius }); this.stand(at, { x: q.x, z: q.z, ry: b.yaw(0) }); }
    let r = this.rootAt(at);
    const path = buildPath([[r.p[0], r.p[2]], ...pts], { radius });
    if (!through && Math.abs(wrap(path.yaw(0) - r.yaw)) > 60 * D) { at = this.turn(at, path.yaw(0)); r = this.rootAt(at); }
    const spin = face !== undefined && Math.abs(wrap(face - path.yaw(path.length))) > 60 * D;
    const table = brake && this.lib.get('run_stop').meta.travel, slide = table ? table.at(-1)[1] * this.scale : 0;
    if (table && path.length > slide + 0.8) return this.#runStop(at, path, c, table, slide, { speed, r, easeIn, spin, face });
    const guess = at + path.length / (speed ?? c.speed * this.scale) + 1;
    const m = planWalk({
      at, path, clip: c, scale: this.scale, startYaw: r.yaw, endYaw: spin ? undefined : face, speed, tempo: this.persona.tempo,
      easeIn: through ? 0 : easeIn, easeOut: through ? 0 : easeOut, stance: this.#stance(at), stanceEnd: this.#stance(guess), phase: phase ?? (through ? hash(this.seed) : undefined),
    });
    insert(this.moves, m); this.#dirty();
    return spin ? this.turn(m.end, face) : m.end;
  }

  // Lari lalu mengerem: larinya dipotong sepanjang jarak rem, sisanya memakai
  // tabel `travel` klip run_stop supaya telapak tidak meluncur.
  #runStop(at, path, c, table, slide, { speed, r, easeIn, spin, face }) {
    const cut = { ...path, length: path.length - slide }, tempo = this.persona.tempo;
    const m = planWalk({ at, path: cut, clip: c, scale: this.scale, startYaw: r.yaw, speed, tempo, easeIn, easeOut: 0, stance: this.#stance(at), land: 0 });
    insert(this.moves, m);
    const [x, z] = m.pos(m.dur), ry = m.yaw(m.dur), end = this.play(m.end, 'run_stop', { fade: 0, offset: 0 });
    insert(this.moves, { kind: 'travel', at: m.end, x, z, ry, table, k: this.scale, tempo });
    insert(this.moves, { kind: 'stand', at: end, x: x + Math.sin(ry) * slide, z: z + Math.cos(ry) * slide, ry });
    this.#dirty();
    return face !== undefined && Math.abs(wrap(face - ry)) > 0.05 ? this.turn(end, face) : end;
  }

  /** Titik berdiri di depan `mark` supaya sit_down mendarat tepat di atasnya. */
  standPointFor(mark, clip = 'sit_idle') {
    const c = this.lib.get(clip), m = this.#mark(mark), s = this.scale, o = c.meta.seat ? [0, 0, -seatBack(c.meta.seat)] : c.hips0;
    const cs = Math.cos(m.ry), sn = Math.sin(m.ry), x = o[0] * s, z = o[2] * s;
    return { x: m.pos[0] - (x * cs + z * sn), z: m.pos[2] - (-x * sn + z * cs), ry: m.ry };
  }

  /**
   * Duduk di mark. snap: langsung duduk tanpa gerakan (awal adegan).
   * Tinggi pinggul disetel supaya pantat pas di dudukan, telapak tetap di lantai.
   */
  sit(at, mark, { snap = false, clip = 'sit_idle', down = 'sit_down', floor } = {}) {
    const m = this.#mark(mark), p = this.standPointFor(m, clip), bed = !snap && this.#bedJoin(at, p);
    if (bed) {
      // Klip get_up berakhir persis di pose duduk, cuma beda pusat. Pindah
      // pusat dan klipnya di detik yang sama, tanpa fade.
      const end = this.play(at, 'get_up', { fade: 0.4, offset: 0, then: null }), y = floor ?? m.pos[1] - 0.34 * this.scale;
      insert(this.moves, { kind: 'stand', at: end, x: p.x, z: p.z, y, ry: p.ry, settle: 0, prev: null });
      insert(this.clips, { at: end, clip, fade: 0, offset: 0, speed: 1 });
      this.#keepHead('get_up', end); return end;
    }
    // Dari rebah: badan ditegakkan dulu ke posisi duduk, tanpa klip sit_down.
    const up = !snap && !!this.rootAt(at).move.lie, slow = up ? 1.3 : 0.6;
    const y = floor ?? this.ground?.(p.x, p.z) ?? (up ? m.pos[1] - 0.34 * this.scale : this.rootAt(at).p[1]);
    insert(this.moves, { kind: 'stand', at, x: p.x, z: p.z, y, ry: p.ry, settle: snap ? 0 : up ? slow : 0.5, prev: snap ? null : this.rootAt(at) });
    // Tinggi dudukan yang dipakai saat klip duduk dibuat.
    const lift = m.pos[1] - y - (this.lib.get(clip).meta.seat?.height ?? 0.34) * this.scale;
    if (snap || up || !this.lib.has(down)) { insert(this.lifts, { at, to: lift, fade: snap ? 0 : slow }); this.play(at, clip, { fade: snap ? 0 : slow, offset: 0 }); return at + (up ? slow : 0); }
    const end = this.play(at, down, { fade: 0.2 });
    insert(this.lifts, { at, to: lift, fade: end - at }); this.#dirty();
    return end;
  }

  /** Berdiri dari duduk. */
  rise(at, clip = 'stand_up') {
    const end = this.play(at, clip, { fade: 0.2 });
    insert(this.lifts, { at, to: 0, fade: end - at }); this.#dirty();
    return end;
  }

  /** Ikut benda bergerak (motor, mobil). fn(t) => {x, y, z, ry, rx?, rz?}. */
  ride(at, fn, clip = 'ride_motor') { insert(this.moves, { kind: 'ride', at, fn }); if (clip) this.play(at, clip, { fade: 0 }); this.#dirty(); return at; }

  /**
   * Berbaring di mark (pinggul di permukaan kasur, +Z ke arah kaki).
   *   side: null telentang | 'L' | 'R' miring ke sisi itu (pose memeluk guling)
   *   fade: detik rebah dari posisi sebelumnya; 0 = sudah berbaring.
   * Bangun lagi dengan sit() atau stand().
   */
  lie(at, mark, { side = null, fade = 1.1, clip } = {}) {
    // Klip rebah yang asli dipakai kalau ada; pusatnya di mark, badannya sudah
    // tidur di dalam klip. Sisi R tidak punya klip, jadi tetap diracik di bawah.
    clip ??= side === 'R' ? 'idle' : side ? 'lie_side' : 'lie_idle';
    if (/^lie_/.test(clip) && this.lib.has(clip)) {
      const m = this.#mark(mark), set = (t) => insert(this.moves, { kind: 'ride', bed: true, at: t, fn: () => ({ x: m.pos[0], y: m.pos[1], z: m.pos[2], ry: m.ry }) });
      const now = fade > 0 ? this.rootAt(at) : null;
      if (now?.move.bed) { this.play(at, clip, { fade, offset: 0 }); return at + fade; }
      if (!now) { set(at); insert(this.lifts, { at, to: 0, fade: 0 }); this.play(at, clip, { fade: 0, offset: 0 }); return at; }
      if (this.lib.has('lie_down') && this.#bedFits(m, now.p, now.yaw)) {
        const end = this.play(at, 'lie_down', { fade: 0.25, offset: 0, then: null });
        set(end); insert(this.lifts, { at: end, to: 0, fade: 0 });
        insert(this.clips, { at: end, clip: 'lie_idle', fade: 0, offset: 0, speed: 1 });
        this.#keepHead('lie_down', end);
        if (clip !== 'lie_idle') insert(this.clips, { at: end + 0.2, clip, fade: 1.2, offset: 0, speed: 1 });
        this.#dirty(); return end;
      }
      clip = 'idle';
    } else if (/^lie_/.test(clip)) clip = 'idle';
    const k = this.scale, from = fade > 0 ? this.rootAt(at) : null;
    const spin = side ? qyaw((side === 'L' ? -90 : 90) * D) : [0, 0, 0, 1];
    const q = qmul(qmul(qyaw(mark.ry ?? 0), qaxis(X, -90 * D)), spin);
    const hip = this.rig.restPos('hips'), pos = mark.pos ?? v3(mark).toArray();
    const p = sub(add(pos, [0, (side ? 0.16 : 0.12) * k, 0]), qrot(q, hip));
    insert(this.moves, { kind: 'ride', lie: { side, fade, prev: from?.move.lie ?? null }, at, fn: (t) => {
      const w = from ? ss((t - at) / fade) : 1;
      const Q = from ? qslerp(from.q, q, w) : q, P = from ? mix3(from.p, p, w) : p;
      return { x: P[0], y: P[1], z: P[2], q: Q, ry: mark.ry ?? 0 };
    } });
    insert(this.lifts, { at, to: 0, fade: from ? fade : 0 });
    this.play(at, clip, { fade: from ? fade : 0 }); this.#dirty();
    return at + (from ? fade : 0);
  }

  // Kepala di akhir klip pindah kasur masih menoleh, sedangkan klip berikutnya
  // mulai lurus. Tolehannya ditahan sebentar lalu dilepas pelan.
  #keepHead(clip, end) {
    const dur = this.lib.get(clip).dur;
    this.layer(end - 0.8, clip, { mask: 'head', until: end + 0.7, fade: 0.7, offset: dur - 0.8 * this.persona.tempo });
  }

  // lie_down dan get_up dibuat untuk satu susunan: duduk di sisi kasur, kepala
  // ke kiri. Dipakai cuma kalau letak dudukannya memang begitu.
  #bedFits(m, p, yaw) {
    const b = this.lib.get('lie_down').meta.bed;
    if (!b) return false;
    const [x, , z] = mul(b.lie_root_from_sit_root, this.scale), c = Math.cos(yaw), s = Math.sin(yaw);
    return Math.hypot(p[0] + c * x + s * z - m.pos[0], p[2] - s * x + c * z - m.pos[2]) < 0.05 && Math.abs(wrap(yaw + b.lie_yaw_from_sit_deg * D - m.ry)) < 0.1;
  }

  #bedJoin(at, p) {
    const r = this.rootAt(at);
    return r.move.bed && this.lib.has('get_up') && this.#bedFits({ pos: r.p, ry: r.yaw }, [p.x, 0, p.z], p.ry);
  }

  // Dari pose berdiri santai ke pose rebah: leher ditopang bantal, lutut
  // menekuk, tangan di perut atau memeluk guling.
  #lying({ move, u }) {
    const w = move.lie ? (move.lie.fade > 0 ? ss(u / move.lie.fade) : 1) : 0;
    if (move.lie?.prev && w < 1) this.#rest(move.lie.prev.side, 1 - w);
    if (w > 0) this.#rest(move.lie.side, w);
    // Bangun: pose rebahnya dilepas pelan selama badan ditegakkan.
    const old = move.kind === 'stand' && move.prev?.move.lie;
    if (old && u < move.settle) this.#rest(old.side, 1 - ss(u / move.settle));
  }

  #rest(side, w) {
    const r = this.rig, k = r.scale, before = new Pose(r.count).copy(r.pose);
    const bend = (bone, deg) => r.rotate(bone, qaxis(X, deg * D));
    const hand = (s, goal) => r.ik(`upper_arm_${s}`, `forearm_${s}`, `hand_${s}`, mul(goal, k), norm([s === 'L' ? 1 : -1, -0.3, -0.2]), r.quat(`hand_${s}`));
    if (side) {
      bend('chest', 8); bend('neck', 6); bend('head', 8);
      for (const s of SIDES) { const top = s !== side, a = top ? 62 : 38; bend(`thigh_${s}`, -a); bend(`shin_${s}`, top ? 78 : 52); bend(`foot_${s}`, 22); }
      hand(side, [side === 'L' ? 0.1 : -0.1, 0.84, 0.34]); hand(side === 'L' ? 'R' : 'L', [side === 'L' ? -0.02 : 0.02, 0.72, 0.36]);
    } else {
      bend('neck', 10); bend('head', 12);
      bend('thigh_R', -34); bend('shin_R', 62); bend('foot_R', 6); bend('thigh_L', 5); bend('foot_L', 28);
      hand('L', [0.07, 0.74, 0.17]);
      r.rotate('upper_arm_R', qaxis(Z, -14 * D));
    }
    // Dicampur di tingkat pose; IK yang diberi bobot kecil bikin siku menyentak.
    if (w < 1) { const full = new Pose(r.count).copy(r.pose); r.pose.copy(before).blend(full, w); r.fk(); }
  }

  /**
   * Tatap sesuatu: Actor, Object3D, [x,y,z], fn(t), 'camera' (isi actor.camera), atau null untuk lepas.
   * head/chest: porsi kepala dan dada. dart: besar lompatan mata.
   */
  look(at, target, { head = 0.8, chest = 0.18, dart = 1, dur, eyes } = {}) {
    // Mata tokoh ini cembungnya landai, jadi iris yang di tengah sudah terbaca
    // menatap penonton dari sudut mana pun. Diputar penuh malah kelihatan meleset.
    insert(this.looks, { at, target, head, chest, dart, dur, eyes: eyes ?? (target === 'camera' ? 0.3 : 0.85) }); this.#dirty(); return at;
  }

  /** Emosi: nama dari EMOTIONS atau objek morph sendiri. */
  feel(at, name, amount = 1, fade = 0.35) {
    if (typeof name === 'string' && !EMOTIONS[name]) { console.warn(`Emosi "${name}" tidak ada, pakai neutral. Pilihan: ${Object.keys(EMOTIONS).join(', ')}`); name = 'neutral'; }
    insert(this.moods, { at, name, amount, fade }); this.#dirty(); return at;
  }

  /** Bicara: { dur, text, env: {rate, values}, visemes, power }. Lihat face.js. */
  say(at, o = {}) { const s = insert(this.speeches, buildSpeech({ at, seed: this.seed + at, ...o })); this.#dirty(); return s.end; }

  /** Anggukan (n kali), atau gelengan kalau shake. */
  nod(at, { times = 2, amp = 7, period = 0.42, shake = false } = {}) { this.nodList.push({ at, times, amp, period, shake }); this.#dirty(); return at + times * period; }

  /**
   * Paku tangan/kaki ke titik dunia selama [at, until].
   *   limb: 'hand_L' | 'hand_R' | 'foot_L' | 'foot_R'
   *   target: [x,y,z] | Vector3 | Object3D | fn(t) => titik | { of: 'hand_R', pos: [x,y,z] } (relatif soket badan).
   *           Untuk kaki: titik di permukaan yang diinjak bola kaki.
   *   quat: arah soket genggam di dunia (Quaternion | fn(t)), opsional
   */
  pin(limb, at, until, target, { fade = 0.25, quat, weight = 1 } = {}) { this.pins.push({ limb, at, until, target, fade, quat, weight }); this.#dirty(); return until; }

  /**
   * Rapatkan telunjuk ke tiga jari lainnya selama [at, until]. Modelnya punya
   * telunjuk terpisah dan tiga jari yang nempel, jadi telapak yang dibuka
   * lebar (melambai) kelihatan kayak cuma dua jari kalau nggak dirapatkan.
   */
  closePalm(side, at, until, { fade = 0.25, weight = 1 } = {}) { this.palms.push({ side, at, until, fade, weight }); this.#dirty(); return until; }

  // ================================================================ benda

  /**
   * Pasang benda. bone: hand_L, hand_R (soket genggam: +Y ke jempol, +Z ke ujung
   * jari), head, back, hips. Benda pegangan memakai meter dunia.
   * wear: benda dimodelkan di badan tokoh (ransel, tas) dan ikut skala badan.
   */
  attach(object, bone = 'hand_R', { pos = [0, 0, 0], rot = [0, 0, 0], at = -Infinity, until = Infinity, wear = false, scale = 1, upper = 'hand_L', lower = 'hand_R', grip = [0, 1, 0], mid = false, level = false, cutHair = null } = {}) {
    const holder = new THREE.Group();
    let drive = null;
    holder.add(object);
    if (bone === 'hands') {
      // Letaknya dihitung dari pose, sesudah tangan jadi. grip: titik di benda
      // yang ada di genggaman atas; batangnya +Y. mid: tepat di tengah dua tangan.
      const off = new THREE.Vector3(...pos), g = new THREE.Vector3(...grip), r0 = new THREE.Euler(rot[0] * D, rot[1] * D, rot[2] * D);
      drive = () => {
        const a = this.#handPoint(upper), b = this.#handPoint(lower);
        if (mid) { holder.position.copy(a).lerp(b, 0.5).add(off); holder.rotation.copy(r0); return; }
        const y = a.clone().sub(b).normalize(), z = new THREE.Vector3(0, 0, 1).addScaledVector(y, -y.z).normalize();
        holder.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z));
        holder.position.copy(a).sub(g.clone().applyQuaternion(holder.quaternion)).add(off);
      };
      holder.scale.setScalar(scale); this.group.add(holder);
    } else if (wear) {
      const b = { back: 'chest' }[bone] ?? bone, i = this.rig.id[b];
      const rq = qinv(Array.from(this.rig.restWq.slice(i * 4, i * 4 + 4)));
      holder.quaternion.fromArray(rq);
      holder.position.fromArray(mul(qrot(rq, mul(this.rig.restPos(b), -1)), 1 / this.scale));
      this.rig.bones[i].add(holder);
    } else {
      const s = this.sockets[bone];
      if (!s) throw new Error(`Soket "${bone}" tidak ada. Pilihan: ${Object.keys(this.sockets).join(', ')}`);
      holder.position.fromArray(pos); holder.rotation.set(rot[0] * D, rot[1] * D, rot[2] * D); holder.scale.setScalar(scale);
      s.node.add(holder);
      if (level) {
        // Gelas, piring, dan payung ikut tangan tapi tetap tegak.
        const r0 = holder.quaternion.clone(), off = new THREE.Vector3(...pos), up = new THREE.Vector3(0, 1, 0), yaw = new THREE.Quaternion();
        this.group.add(holder);
        // level: 'body' untuk koper: arahnya ikut badan, bukan ikut goyangan tangan.
        drive = () => {
          const f = level === 'body' ? [0, 0, 1] : qrot(qmul(this.rig.quat(s.bone), s.q), [0, 0, 1]);
          yaw.setFromAxisAngle(up, Math.atan2(f[0], f[2] + 0.35));
          holder.quaternion.copy(yaw).multiply(r0);
          holder.position.copy(off).applyQuaternion(yaw).add(this.#handPoint(bone));
        };
      }
      if (cutHair) this.#cutHair(s.node, cutHair, at, until);
    }
    this.props.push({ holder, at, until, drive });
    return holder;
  }

  // Rambut di atas garis helm dibuang dengan bidang potong yang ikut kepala.
  // cutHair: [tinggi di dahi, tinggi di tengkuk] dari pusat kepala, meter.
  #cutHair(node, [front, back], at, until) {
    const plane = new THREE.Plane(), local = new THREE.Plane().setFromCoplanarPoints(new THREE.Vector3(0.3, (front + back) / 2, 0), new THREE.Vector3(0, back, -0.3), new THREE.Vector3(0, front, 0.3));
    if (local.normal.y > 0) local.negate();
    const far = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e6);
    this.group.traverse((n) => {
      if (!n.isMesh || Array.isArray(n.material) || !/^hair_(?!brow)/.test(n.material.name)) return;
      n.material = n.material.clone(); n.material.clippingPlanes = [plane]; n.material.clipShadows = true; n.userData.noAO = true;
    });
    this.cuts.push((t) => { if (t < at || t >= until) { plane.copy(far); return; } node.updateWorldMatrix(true, false); plane.copy(local).applyMatrix4(node.matrixWorld); });
  }

  /** Tampilkan atau lepas bagian baju/bawaan, mis. show('prop_backpack', false). Selalu berlaku di rentang [at, until). */
  show(part, on, { at = -Infinity, until = Infinity } = {}) {
    const list = []; this.group.traverse((n) => { if (nameOf(n).startsWith(part)) list.push(n); });
    if (list.length) this.cuts.push((t) => { const v = t >= at && t < until ? on : !on; for (const n of list) n.visible = v; });
    return list.length > 0;
  }

  #handPoint(key) { const so = this.sockets[key]; return new THREE.Vector3(...add(this.rig.pos(so.bone), qrot(this.rig.quat(so.bone), so.off))); }

  #buildSockets() {
    const r = this.rig, out = {};
    const make = (key, bone, pos, q) => {
      if (r.id[bone] === undefined) return;
      const wq = r.quat(bone), node = new THREE.Object3D();
      const lp = mul(qrot(qinv(wq), sub(pos, r.pos(bone))), 1 / r.scale), lq = qmul(qinv(wq), q);
      node.name = `socket_${key}`; node.position.fromArray(lp); node.quaternion.fromArray(lq); node.scale.setScalar(1 / r.scale);
      r.bones[r.id[bone]].add(node);
      out[key] = { node, bone, off: qrot(qinv(wq), sub(pos, r.pos(bone))), q: lq };
    };
    for (const s of SIDES) {
      if (r.id[`hand_${s}`] === undefined) continue;
      const dir = norm(sub(r.pos(`fingers_1_${s}`), r.pos(`hand_${s}`)));
      const up = norm(sub(Z, mul(dir, dir[2]))), side = cross(up, dir);
      const palm = mul(side, Math.sign(-side[0] * r.pos(`hand_${s}`)[0]) || 1);
      const m = new THREE.Matrix4().makeBasis(new THREE.Vector3(...side), new THREE.Vector3(...up), new THREE.Vector3(...dir));
      make(`hand_${s}`, `hand_${s}`, add(r.pos(`fingers_1_${s}`), mul(palm, 0.028 * r.scale)), new THREE.Quaternion().setFromRotationMatrix(m).toArray());
    }
    make('head', 'head', add(r.pos('head'), [0, 0.52 * r.scale, 0]), [0, 0, 0, 1]);
    // Pusat kepala: helm dimodelkan mengelilinginya.
    make('helmet', 'head', add(r.pos('head'), [0, 0.26 * r.scale, 0]), [0, 0, 0, 1]);
    make('back', 'chest', add(r.pos('chest'), [0, 0.08 * r.scale, -0.15 * r.scale]), [0, 0, 0, 1]);
    make('hips', 'hips', r.pos('hips'), [0, 0, 0, 1]);
    return out;
  }

  #buildChains() {
    const r = this.rig, chains = [];
    r.names.forEach((n, i) => {
      if (!n.startsWith('spring_') || r.names[r.parent[i]]?.startsWith('spring_')) return;
      // Cabang dibaca sebagai rantai terpisah yang berbagi pangkal.
      const walk = (j, list) => {
        const kids = r.parent.map((p, k) => (p === j && r.names[k].startsWith('spring_') ? k : -1)).filter((k) => k >= 0);
        if (!kids.length) chains.push(list);
        kids.forEach((k, c) => walk(k, c ? [k] : [...list, k]));
      };
      walk(i, [i]);
    });
    return chains.map((ids) => {
      const lens = ids.map((id, k) => (k + 1 < ids.length ? len(mul([r.rest.p[ids[k + 1] * 3], r.rest.p[ids[k + 1] * 3 + 1], r.rest.p[ids[k + 1] * 3 + 2]], r.scale)) : 0));
      lens[lens.length - 1] = lens.length > 1 ? lens[lens.length - 2] : 0.12 * r.scale;
      const cloth = /hijab|kerudung|veil|scarf|skirt|cloth/.test(r.names[ids[0]]);
      // Kerudung lebih berat dan cepat tenang dibanding rambut.
      // Rambut bob menempel di pipi; ayunannya kecil saja supaya tidak masuk ke wajah.
      const bob = /hair_(L|R|B)/.test(r.names[ids[0]]);
      return { ids, lens, w: cloth ? 13 : bob ? 20 : 15, z: cloth ? 0.55 : bob ? 0.6 : 0.36, max: (cloth ? 26 : bob ? 9 : 40) * D };
    });
  }

  // ================================================================ hitung

  #point(target, t) {
    if (target === 'camera') target = this.camera;
    if (typeof target === 'function') target = target(t);
    if (target instanceof Actor) return target.eyePoint(t);
    if (target?.isObject3D) { target.updateWorldMatrix(true, false); const e = target.matrixWorld.elements; return [e[12], e[13], e[14]]; }
    if (target?.of) {
      // Dibaca dari pose sebelum gerakan melirik, jadi tidak saling menunggu.
      const b = this.body(t), so = this.sockets[target.of], i = this.rig.id[so.bone];
      return add(b.root.p, qrot(b.root.q, [b.wp[i * 3], b.wp[i * 3 + 1], b.wp[i * 3 + 2]]));
    }
    if (target?.pos) return target.pos;
    const v = v3(target); return [v.x, v.y, v.z];
  }

  #mark(m) {
    if (m.isObject3D) { m.updateWorldMatrix(true, false); const e = m.matrixWorld.elements; return { pos: [e[12], e[13], e[14]], ry: Math.atan2(e[8], e[10]) }; }
    return { pos: m.pos ?? [m.x, m.y ?? 0.34, m.z], ry: m.ry ?? 0 };
  }

  /** Telapak (pangkal jari) di sumbu badan untuk klip dasar yang jalan pada t. */
  #stance(t) {
    this.#base(t, true);
    this.rig.fk();
    return Object.fromEntries(SIDES.map((s) => [s, this.rig.pos(`toe_${s}`)]));
  }

  /** Posisi dan arah badan pada t: { p, yaw, q, move, u }. */
  rootAt(t) {
    const m = this.moves[lastAt(this.moves, t)], u = Math.min(t - m.at, m.dur ?? Infinity);
    if (m.kind === 'ride') {
      const r = m.fn(t), e = new THREE.Euler(r.rx ?? 0, r.ry ?? 0, r.rz ?? 0, 'YXZ');
      return { p: [r.x, r.y ?? 0, r.z], yaw: r.ry ?? 0, q: r.q ?? new THREE.Quaternion().setFromEuler(e).toArray(), move: m, u };
    }
    let x, z, yaw, y = m.y, up = null;
    if (m.kind === 'stand') {
      ({ x, z, ry: yaw } = m);
      if (m.prev && u < m.settle) { const k = ss(u / m.settle); x = lerp(m.prev.p[0], x, k); z = lerp(m.prev.p[2], z, k); yaw = m.prev.yaw + wrap(yaw - m.prev.yaw) * k; if (m.prev.move.lie) up = { k, prev: m.prev }; }
    } else if (m.kind === 'travel') {
      const v = u * m.tempo, i = Math.min(m.table.length - 2, Math.max(0, m.table.findIndex((e) => e[0] > v) - 1)), [a, b] = v >= m.table.at(-1)[0] ? [m.table.at(-1), m.table.at(-1)] : [m.table[i], m.table[i + 1]];
      const d = (a === b ? a[1] : lerp(a[1], b[1], (v - a[0]) / (b[0] - a[0]))) * m.k;
      yaw = m.ry; x = m.x + Math.sin(yaw) * d; z = m.z + Math.cos(yaw) * d;
    } else { [x, z] = m.pos(u); yaw = m.yaw(u); }
    if (y === undefined) {
      const g = this.ground, a = 0.12;
      y = g ? (g(x, z) + g(x + Math.sin(yaw) * a, z + Math.cos(yaw) * a) + g(x - Math.sin(yaw) * a, z - Math.cos(yaw) * a)) / 3 : 0;
    }
    if (up) return { p: [x, lerp(up.prev.p[1], y, up.k), z], yaw, q: qslerp(up.prev.q, qyaw(yaw), up.k), move: m, u };
    return { p: [x, y, z], yaw, q: qyaw(yaw), move: m, u };
  }

  #mean(clip) {
    if (!this.means.has(clip)) {
      const acc = new Pose(this.rig.count), one = new Pose(this.rig.count);
      this.lib.sample(clip, 0, acc, this.rig);
      for (let k = 1; k < 16; k++) acc.blend(this.lib.sample(clip, (k / 16) * clip.dur, one, this.rig), 1 / (k + 1));
      this.means.set(clip, acc);
    }
    return this.means.get(clip);
  }

  #sampleEntry(e, i, t, out) {
    const c = this.lib.get(e.clip), tempo = this.persona.tempo;
    // Fase awal diacak ber-seed supaya dua orang idle tidak bergerak kembar.
    const off = e.offset ?? (i === 0 && c.loop ? hash(this.seed * 3.7) * c.dur : 0);
    const u = (e.at === -Infinity ? t : t - e.at) * e.speed * tempo + off;
    this.lib.sample(c, u, out, this.rig);
    const amp = this.persona.amp;
    if (amp !== 1 && GESTURAL.test(e.clip)) {
      // Besar gestur = jarak dari pose rata-rata klipnya sendiri.
      const m = this.#mean(c), q = out.q;
      for (let b = 0; b < this.rig.count; b++) {
        if (!this.masks.upper[b]) continue;
        const a = [m.q[b * 4], m.q[b * 4 + 1], m.q[b * 4 + 2], m.q[b * 4 + 3]];
        const r = qslerp(a, [q[b * 4], q[b * 4 + 1], q[b * 4 + 2], q[b * 4 + 3]], amp);
        for (let k = 0; k < 4; k++) q[b * 4 + k] = r[k];
      }
    }
    return c;
  }

  // Tumpukan klip dilipat dari yang terakhir penuh. Fade yang terpotong fade
  // berikutnya tetap mulus, karena yang lama terus ikut dihitung.
  #base(t, settled = false) {
    const L = this.clips, pose = this.rig.pose, [a] = this.tmp;
    let j = lastAt(L, t), i = j;
    const w = (e) => (e.fade > 0 && !settled ? ss((t - e.at) / e.fade) : 1);
    while (i > 0 && w(L[i]) < 1) i--;
    let c = this.#sampleEntry(L[i], i, t, pose), step = null;
    for (let k = i + 1; k <= j; k++) {
      const k1 = w(L[k]), cn = this.#sampleEntry(L[k], k, t, a);
      if (k === j && c.grounded && cn.grounded && k1 < 1) step = { from: new Pose(this.rig.count).copy(pose), to: new Pose(this.rig.count).copy(a), u: seg(t, L[k].at, L[k].at + L[k].fade) };
      pose.blend(a, k1); c = cn;
    }
    return { clip: c, step };
  }

  // Dua klip berdiri jarang punya posisi telapak yang sama persis. Daripada
  // telapaknya meluncur, tiap kaki melangkah kecil bergantian.
  #restep(step) {
    const r = this.rig, keep = new Pose(r.count).copy(r.pose), res = {};
    r.fk(0, step.from); const A = SIDES.map((s) => r.pos(`toe_${s}`));
    r.fk(0, step.to); const B = SIDES.map((s) => r.pos(`toe_${s}`));
    r.pose.copy(keep); r.fk();
    SIDES.forEach((s, i) => {
      const d = Math.hypot(B[i][0] - A[i][0], B[i][2] - A[i][2]);
      const q = seg(step.u, i ? 0.42 : 0, i ? 1 : 0.58), p = mix3(A[i], B[i], ss(q));
      p[1] += Math.min(0.03, d * 0.5) * Math.sin(Math.PI * q) ** 2;
      res[s] = p;
    });
    return res;
  }

  #liftAt(t) {
    let v = 0;
    for (const l of this.lifts) if (t >= l.at) v = lerp(v, l.to, l.fade > 0 ? ss((t - l.at) / l.fade) : 1);
    return v;
  }

  #snap(root, extra) { const r = this.rig; return { ...extra, root, pose: new Pose(r.count).copy(r.pose), wq: r.wq.slice(), wp: r.wp.slice() }; }
  #load(s) { const r = this.rig; r.pose.copy(s.pose); r.wq.set(s.wq); r.wp.set(s.wp); return s; }
  #memo(cache, t, size, make) {
    let v = cache.get(t);
    if (!v) { v = make(); cache.set(t, v); if (cache.size > size) cache.delete(cache.keys().next().value); }
    return v;
  }

  /** Badan tanpa lirikan dan lapisan wajah: klip + jalan + kaki. */
  body(t) { return this.#memo(this.bodyCache, t, 8, () => this.#solveBody(t)); }

  #solveBody(t) {
    const r = this.rig, root = this.rootAt(t), { move, u } = root;
    const { step } = this.#base(t);
    let gaitY = null, moving = 0;
    if (move.kind === 'walk' && t < move.end) {
      const [, , w] = this.tmp;
      this.lib.sample(move.clip, move.phase(u) * move.clip.cycle, w, r);
      moving = move.weight(u);
      r.fk(0, w);
      gaitY = Object.fromEntries(SIDES.map((s) => [s, r.pos(`toe_${s}`)[1]]));
      r.pose.blend(w, moving);
    }
    for (const l of this.layers) {
      if (t <= l.at || t >= l.until) continue;
      const w = l.weight * Math.min(ss((t - l.at) / l.fade), ss((l.until - t) / l.fade));
      this.lib.sample(l.clip, (t - l.at) * l.speed * this.persona.tempo + l.offset, this.tmp[0], r);
      r.pose.blend(this.tmp[0], w, l.mask);
    }
    r.fk();
    const rising = root.move.prev?.move?.lie && root.u < root.move.settle;
    const re = step && !moving && !rising ? this.#restep(step) : null;
    const lift = this.#liftAt(t);
    this.#lying(root);
    if (root.move.kind === 'ride') {
      const L = root.move.lie;
      if (L?.fade && !L.prev && root.u < L.fade) {
        // Lepas dari pijakan pelan-pelan, bukan sekali jatuh di frame pertama.
        const free = new Pose(r.count).copy(r.pose);
        this.#feet(t, root, { gaitY, re: null, lift: 0 });
        r.pose.blend(free, ss(root.u / L.fade)); r.fk();
      }
      if (lift) r.shift('hips', [0, lift, 0]);
      for (const s of SIDES) { const a = r.pos(`foot_${s}`), k = this.#footPin(s, t, root, a); if (k !== a) r.ik(`thigh_${s}`, `shin_${s}`, `foot_${s}`, k, Z, r.quat(`foot_${s}`)); }
    }
    else this.#feet(t, root, { gaitY, re, lift });
    return this.#snap(root, { moving });
  }

  // Titik tujuan paku kaki = permukaan yang diinjak bola kaki.
  #footPin(s, t, root, ank) {
    const r = this.rig;
    for (const pin of this.pins) {
      if (pin.limb !== `foot_${s}` || t <= pin.at || t >= pin.until) continue;
      const w = pin.weight * Math.min(ss((t - pin.at) / pin.fade), ss((pin.until - t) / pin.fade));
      const heel = sub(r.pos(`foot_${s}`), r.pos(`toe_${s}`)), goal = qrot(qinv(root.q), sub(this.#point(pin.target, t), root.p));
      ank = mix3(ank, add(add(goal, [0, r.restPos(`toe_${s}`)[1], 0]), heel), w);
    }
    return ank;
  }

  #feet(t, root, { gaitY, re, lift }) {
    const r = this.rig, { move, u, yaw, p } = root, g = this.ground;
    const active = (move.kind === 'walk' || move.kind === 'turn') && t < move.end;
    const inv = qinv(root.q), rest = r.restPos('toe_L')[1], goals = [];
    for (const s of SIDES) {
      const ball = r.pos(`toe_${s}`), ankle = r.pos(`foot_${s}`);
      let q = r.quat(`foot_${s}`), goal = ball.slice(), dyaw = 0;
      const f = active ? move.foot(s, u) : null;
      if (f) {
        const l = qrot(inv, [f.x - p[0], 0, f.z - p[2]]);
        goal = [l[0], lerp(ball[1], gaitY ? gaitY[s] : ball[1], f.gait ?? 0) + (f.lift ?? 0), l[2]];
        dyaw = f.yaw - yaw;
      } else if (re) goal = re[s];
      const wpos = add(p, qrot(root.q, goal));
      let tilt = null;
      if (g) {
        const h = g(wpos[0], wpos[2]);
        goal[1] += h - p[1];
        // Miringkan telapak ikut tanah, makin kecil waktu kakinya terangkat.
        const e = 0.06, nx = -(g(wpos[0] + e, wpos[2]) - g(wpos[0] - e, wpos[2])) / (2 * e), nz = -(g(wpos[0], wpos[2] + e) - g(wpos[0], wpos[2] - e)) / (2 * e);
        const k = 1 - ss((goal[1] - (h - p[1]) - rest) / 0.06);
        if (k > 0 && Math.abs(nx) + Math.abs(nz) > 1e-4) tilt = qbetween(Y, norm(qrot(inv, norm([soft(nx, 0.7) * k, 1, soft(nz, 0.7) * k]))));
      }
      let turn = qyaw(dyaw);
      if (tilt) turn = qmul(tilt, turn);
      q = qmul(turn, q);
      let ank = add(goal, qrot(turn, sub(ankle, ball)));
      ank = this.#footPin(s, t, root, ank);
      goals.push({ s, ank, q });
    }
    if (lift) r.shift('hips', [0, lift, 0]);
    // Pinggul turun secukupnya kalau ada kaki yang tidak sampai; tanpa ini
    // telapak terseret di ujung langkah panjang. Batasnya landai: lutut yang
    // dipaksa lurus penuh akan menyentak begitu ditekuk lagi.
    const K = 0.004 * this.scale;
    let over = 1;
    for (const { s, ank } of goals) {
      const h = r.pos(`thigh_${s}`), L = (len(sub(r.pos(`shin_${s}`), h)) + len(sub(r.pos(`foot_${s}`), r.pos(`shin_${s}`)))) * 0.99;
      const flat = Math.hypot(ank[0] - h[0], ank[2] - h[2]);
      over += Math.exp(Math.min(60, (h[1] - ank[1] - Math.sqrt(Math.max(1e-6, L * L - flat * flat))) / K));
    }
    const drop = K * Math.log(over);
    if (drop < 0.4) r.shift('hips', [0, -drop, 0]);
    for (const { s, ank, q } of goals) r.ik(`thigh_${s}`, `shin_${s}`, `foot_${s}`, ank, Z, q);
  }

  mood(t) {
    const out = { morph: {}, head: 0, chest: 0, shoulders: 0, blink: 1 };
    for (const m of this.moods) {
      if (t < m.at) break;
      const w = m.fade > 0 ? ss((t - m.at) / m.fade) : 1, e = typeof m.name === 'object' ? { morph: m.name } : EMOTIONS[m.name] ?? EMOTIONS.neutral;
      for (const k in out.morph) out.morph[k] *= 1 - w;
      for (const k in e.morph) out.morph[k] = (out.morph[k] ?? 0) + e.morph[k] * m.amount * w;
      for (const k of ['head', 'chest', 'shoulders']) out[k] = lerp(out[k], (e[k] ?? 0) * m.amount, w);
      out.blink = lerp(out.blink, e.blink ?? 1, w);
    }
    return out;
  }

  // Arah tatap di sumbu badan: { yaw, pitch, w } untuk satu entri look.
  #gaze(e, t, root, from, lag) {
    if (!e || e.target == null) return { yaw: 0, pitch: 0, w: 0 };
    const p = this.#point(e.target, t - lag), d = qrot(qinv(root.q), sub(p, add(root.p, qrot(root.q, from))));
    const yaw = Math.atan2(d[0], d[2]), pit = Math.atan2(d[1], Math.hypot(d[0], d[2]));
    // Target di belakang punggung dilepas pelan, supaya kepala tidak berputar
    // mendadak waktu sudutnya lompat dari +180 ke -180.
    return { yaw, pitch: pit, w: 1 - ss((Math.abs(yaw) - 115 * D) / (45 * D)) };
  }

  #gazeAt(t, root, from, part) {
    const L = this.looks;
    let j = -1; while (j + 1 < L.length && L[j + 1].at <= t) j++;
    let out = { yaw: 0, pitch: 0, w: 0, share: 0, dart: 1 };
    const lag = part === 'eyes' ? 0.04 : part === 'head' ? 0.12 : 0.2;
    const parts = [];
    for (let k = j; k >= 0; k--) {
      const e = L[k], g = this.#gaze(e, t, root, from, lag), prev = k > 0 ? this.#gaze(L[k - 1], t, root, from, lag) : { yaw: 0, pitch: 0, w: 0 };
      // Makin jauh lirikannya makin lama kepala sampai. Mata selalu duluan.
      const ang = Math.hypot(g.yaw * g.w - prev.yaw * prev.w, g.pitch * g.w - prev.pitch * prev.w);
      const dH = e.dur ?? 0.32 + Math.min(1.6, ang) * 0.3;
      const [d0, d1] = part === 'eyes' ? [0, 0.07 + ang * 0.03] : part === 'head' ? [0.05, dH] : [0.12, dH * 1.5];
      const x = clamp((t - e.at - d0) / d1), w = x * x * x * (x * (6 * x - 15) + 10);
      parts.push([g, w, e]);
      if (w >= 1) break;
    }
    for (const [g, w, e] of parts.reverse()) {
      const share = part === 'eyes' ? e.eyes : part === 'head' ? e.head : e.chest;
      out = { yaw: lerp(out.yaw, g.yaw * g.w, w), pitch: lerp(out.pitch, g.pitch * g.w, w), w: lerp(out.w, g.w, w), share: lerp(out.share, share, w), dart: lerp(out.dart, e.dart, w) };
    }
    return out;
  }

  /** Pose lengkap (tanpa rambut dan wajah) pada t. */
  solve(t) { return this.#memo(this.fullCache, t, 160, () => this.#solveFull(t)); }

  #solveFull(t) {
    const b = this.#load(this.body(t)), r = this.rig, P = this.persona, root = b.root, m = this.mood(t), S = this.seed;
    const n = (k, f) => (vnoise(t * f + S * 7.3 + k * 31.7) - 0.5) * 2;

    // Watak + emosi + napas + goyang pelan supaya loop klip tidak kebaca.
    const calm = 1 - 0.6 * b.moving;
    const br = Math.sin((t / (3.6 / P.tempo) + S) * Math.PI * 2);
    const speech = this.speeches.filter((s) => t > s.at - 0.3 && t < s.end + 0.6);
    const talk = speech.reduce((v, s) => Math.max(v, seg(t, s.at - 0.2, s.at + 0.2) * (1 - seg(t, s.end, s.end + 0.5))), 0);
    let lean = 0, bank = 0;
    if (root.move.kind === 'walk' && t < root.move.end) {
      const mv = root.move, h = 0.08, u = root.u;
      lean = clamp((mv.speedAt(u + h) - mv.speedAt(u - h)) / (2 * h), -2, 2) * 1.6;
      bank = clamp(((mv.yaw(u + h) - mv.yaw(u - h)) / (2 * h)) * mv.speedAt(u), -1.5, 1.5) * -2.2;
    }
    // Di klip kasur badan menghadap ke mana saja terhadap pusatnya, jadi
    // condongnya diukur dari pinggul.
    const h = root.move.bed ? r.turnOf('hips') : null, lean3 = (q) => (h ? qmul(qmul(h, q), qinv(h)) : q);
    r.rotate('spine', lean3(qmul(pitch((P.chest + m.chest) * 0.5 + lean + br * 0.35 + n(1, 0.23) * 0.7 * calm), qaxis(Z, (bank + n(2, 0.19) * 0.7 * calm) * D))));
    r.rotate('chest', lean3(pitch((P.chest + m.chest) * 0.5 - br * 0.9)));
    for (const s of SIDES) {
      const sg = s === 'L' ? 1 : -1, up = P.shoulders + m.shoulders + br * 0.9;
      if (r.id[`shoulder_${s}`] === undefined) continue;
      r.rotate(`shoulder_${s}`, lean3(qaxis(Z, sg * up * D)));
      // Lengannya dikembalikan, kalau tidak tangan ikut menjauh dari badan.
      r.rotate(`upper_arm_${s}`, lean3(qaxis(Z, -sg * up * 0.8 * D)));
    }

    // Kepala saat bicara: angguk di tekanan kata, miring pelan antar kalimat.
    let nodP = 0, nodY = 0;
    for (const s of speech) nodP += beatAt(s, t) * 4.2 * P.nod;
    for (const e of this.nodList) {
      const x = (t - e.at) / (e.times * e.period);
      if (x > 0 && x < 1) { const v = Math.sin(x * e.times * Math.PI * 2) * Math.sin(Math.PI * x) * e.amp; if (e.shake) nodY += v * 1.3; else nodP += Math.sin(x * e.times * Math.PI) ** 2 * Math.sin(Math.PI * x) ** 0.5 * e.amp; }
    }
    const tiltZ = n(3, 0.31) * (0.8 + 2.2 * talk) + n(4, 0.7) * 1.2 * talk;
    r.rotate('neck', lean3(pitch((P.head + m.head) * 0.4 + nodP * 0.3 - (P.chest + m.chest) * 0.3)));
    r.rotate('head', lean3(qmul(qaxis(Y, (nodY + n(5, 0.27) * 1.6 * (1 + talk)) * D), qmul(qaxis(Z, tiltZ * D), pitch((P.head + m.head) * 0.6 + nodP * 0.7 + n(6, 0.37) * 0.8 - (P.chest + m.chest) * 0.4)))));

    // Tatapan: dada sedikit, kepala sebagian besar, mata menutup sisanya.
    const fwd = (name) => { const f = qrot(r.turnOf(name), Z); return [Math.atan2(f[0], f[2]), Math.atan2(f[1], Math.hypot(f[0], f[2]))]; };
    let eyes = null;
    if (this.looks.length) {
      const from = r.pos('head'); from[1] += 0.22 * this.scale;
      const gc = this.#gazeAt(t, root, from, 'chest'), gh = this.#gazeAt(t, root, from, 'head');
      eyes = this.#gazeAt(t, root, from, 'eyes');
      if (gc.w > 0) {
        const y = soft(gc.yaw * gc.share * P.gaze, 24 * D);
        r.rotate('spine', qyaw(y * 0.5)); r.rotate('chest', qyaw(y * 0.5));
      }
      if (gh.w > 0) {
        const [y0, p0] = fwd('head');
        const dy = soft((gh.yaw - y0 * gh.w) * gh.share * P.gaze, 62 * D), dp = soft((gh.pitch - p0 * gh.w) * gh.share * P.gaze, 30 * D);
        const right = [Math.cos(y0 + dy), 0, -Math.sin(y0 + dy)];
        r.rotate('neck', qmul(qaxis(right, -dp * 0.3), qyaw(dy * 0.35)));
        r.rotate('head', qmul(qaxis(right, -dp * 0.7), qyaw(dy * 0.65)));
      }
    }
    this.#brace(t);
    this.#hands(t, root);

    // Mata terakhir, sesudah kepala final.
    let ey = 0, ep = 0;
    const dart = dartAt(t, S, eyes?.dart ?? 1);
    if (eyes) { const [y0, p0] = fwd('head'); ey = (eyes.yaw - y0 * eyes.w) * eyes.share; ep = (eyes.pitch - p0 * eyes.w) * eyes.share; }
    ey = soft(ey + dart[0], 26 * D); ep = soft(ep + dart[1], 15 * D);
    const hq = r.turnOf('head'), ux = qrot(hq, X), uy = qrot(hq, Y);
    for (const s of SIDES) if (r.id[`eye_${s}`] !== undefined) r.rotate(`eye_${s}`, qmul(qaxis(uy, ey), qaxis(ux, -ep)));
    return this.#snap(root, { mood: m, speech, talk, moving: b.moving });
  }

  // Tangan kiri yang menopang badan waktu rebah dan bangun: di klipnya masih
  // melayang belasan senti, jadi ditekan sampai telapaknya di kasur.
  #brace(t) {
    const e = this.clips[lastAt(this.clips, t)], win = { lie_down: [0.15, 0.5, 1.1, 1.4], get_up: [0.8, 1.05, 1.75, 2.1] }[e.clip];
    if (!win) return;
    const r = this.rig, u = (t - e.at) * e.speed * this.persona.tempo + (e.offset ?? 0), w = ss(seg(u, win[0], win[1])) * (1 - ss(seg(u, win[2], win[3])));
    if (w <= 0) return;
    const top = e.clip === 'lie_down' ? this.lib.get(e.clip).meta.bed.height : 0, p = r.pos('hand_L');
    p[1] = lerp(p[1], Math.min(p[1], (top + 0.05) * this.scale), w);
    r.ik('upper_arm_L', 'forearm_L', 'hand_L', p, [1, -0.2, -0.4], r.quat('hand_L'));
  }

  #hands(t, root) {
    const r = this.rig, inv = qinv(root.q);
    for (const pin of this.pins) {
      if (!pin.limb.startsWith('hand') || t <= pin.at || t >= pin.until) continue;
      const w = pin.weight * Math.min(ss((t - pin.at) / pin.fade), ss((pin.until - t) / pin.fade));
      const s = pin.limb.slice(-1), so = this.sockets[pin.limb], wq = r.quat(pin.limb);
      let goal, q = wq;
      if (pin.target?.of) {
        const o = this.sockets[pin.target.of], bq = r.quat(o.bone);
        goal = add(add(r.pos(o.bone), qrot(bq, o.off)), qrot(qmul(bq, o.q), pin.target.pos ?? [0, 0, 0]));
      } else goal = qrot(inv, sub(this.#point(pin.target, t), root.p));
      if (pin.quat) { const Q = typeof pin.quat === 'function' ? pin.quat(t) : pin.quat; q = qslerp(wq, qmul(qmul(inv, [Q.x, Q.y, Q.z, Q.w]), qinv(so.q)), w); }
      const wrist = sub(goal, qrot(q, so.off));
      // Siku jatuh ke bawah, sedikit ke luar dan ke belakang.
      r.ik(`upper_arm_${s}`, `forearm_${s}`, `hand_${s}`, mix3(r.pos(pin.limb), wrist, w), norm([s === 'L' ? 0.5 : -0.5, -0.8, -0.4]), q);
    }
    for (const { side, at, until, fade, weight } of this.palms) {
      if (t <= at || t >= until) continue;
      const w = weight * Math.min(ss((t - at) / fade), ss((until - t) / fade));
      const a = norm(sub(r.pos(`index_2_${side}`), r.pos(`index_1_${side}`))), f = norm(sub(r.pos(`fingers_2_${side}`), r.pos(`fingers_1_${side}`)));
      // Sejajar aja masih nyisa celah, jadi dicondongkan sedikit ke jari sebelahnya.
      const to = sub(r.pos(`fingers_1_${side}`), r.pos(`index_1_${side}`)), b = norm(add(f, mul(norm(sub(to, mul(f, dot(to, f)))), 0.26)));
      r.rotate(`index_1_${side}`, qslerp([0, 0, 0, 1], qbetween(a, b), w));
    }
  }

  // ---------------------------------------------------------------- pegas
  //
  // Rambut dan kerudung butuh masa lalu. Supaya tetap fungsi murni dari t,
  // simulasinya selalu diulang dari 1,5 detik sebelumnya di grid 60 Hz yang
  // absolut. Redamannya cukup besar, jadi sisa keadaan awal sudah di bawah
  // seperseribu waktu sampai di t.
  #springs(t) {
    if (!this.chains.length || !this.springsOn) return null;
    const H = 1 / 60, W = 90, r = this.rig, g1 = Math.floor(t / H + 1e-6), frac = t / H - g1;
    const heads = [...new Set(this.chains.map((c) => r.parent[c.ids[0]]))];
    const at = (g) => this.#memo(this.springCache, g, 400, () => {
      const s = this.solve(g * H), o = {};
      for (const h of heads) {
        const q = [s.wq[h * 4], s.wq[h * 4 + 1], s.wq[h * 4 + 2], s.wq[h * 4 + 3]];
        o[h] = { q: qmul(s.root.q, q), p: add(s.root.p, qrot(s.root.q, [s.wp[h * 3], s.wp[h * 3 + 1], s.wp[h * 3 + 2]])) };
      }
      return o;
    });
    // Lompatan tempat (potongan kamera) tidak boleh menyentak rambut.
    let g0 = g1 - W;
    for (let g = g1 + 1; g > g1 - W; g--) if (len(sub(at(g)[heads[0]].p, at(g - 1)[heads[0]].p)) > 0.35) { g0 = Math.min(g, g1); break; }
    return this.chains.map((c) => {
      const h = r.parent[c.ids[0]];
      const restTips = (f) => {
        let q = f.q, p = f.p; const tips = [];
        c.ids.forEach((id, k) => {
          p = add(p, qrot(q, mul([r.rest.p[id * 3], r.rest.p[id * 3 + 1], r.rest.p[id * 3 + 2]], this.scale)));
          q = qmul(q, [r.rest.q[id * 4], r.rest.q[id * 4 + 1], r.rest.q[id * 4 + 2], r.rest.q[id * 4 + 3]]);
          tips.push({ head: p, tip: add(p, qrot(q, [0, c.lens[k], 0])) });
        });
        return tips;
      };
      let x = restTips(at(g0)[h]).map((o) => o.tip), v = x.map(() => [0, 0, 0]), px = x;
      for (let g = g0 + 1; g <= g1 + 1; g++) {
        const R = restTips(at(g)[h]); px = x; const nx = [];
        R.forEach((o, k) => {
          const w = c.w * (1 - 0.18 * k), up = k ? sub(nx[k - 1], R[k - 1].tip) : [0, 0, 0];
          const goal = add(o.tip, mul(up, 0.85)), base = add(o.head, up);
          let vel = add(v[k], mul(sub(mul(sub(goal, x[k]), w * w), mul(v[k], 2 * c.z * w)), H));
          let p = add(x[k], mul(vel, H));
          // Panjang tulang tetap dan sudut ayun dibatasi.
          const want = norm(sub(goal, base)); let d = norm(sub(p, base));
          const a = Math.acos(clamp(dot(want, d), -1, 1));
          if (a > c.max) d = qrot(qaxis(norm(cross(want, d)), c.max), want);
          p = add(base, mul(d, c.lens[k]));
          nx.push(p); v[k] = mul(sub(p, x[k]), 1 / H);
        });
        x = nx;
      }
      return { c, tips: x.map((p, k) => mix3(px[k], p, frac)), h };
    });
  }

  #applySprings(res, root) {
    const r = this.rig;
    for (const { c, tips } of res) c.ids.forEach((id, k) => {
      const name = r.names[id], tip = qrot(qinv(root.q), sub(tips[k], root.p)), q = r.quat(name);
      r.rotate(name, qbetween(norm(qrot(q, Y)), norm(sub(tip, r.pos(name)))));
    });
  }

  // ================================================================ keluaran

  /** Setel tokoh ke detik t. */
  update(t) {
    const s = this.solve(t), sp = this.#springs(t);
    this.#load(s);
    if (sp) this.#applySprings(sp, s.root);
    this.rig.write();
    this.group.position.fromArray(s.root.p);
    this.group.quaternion.fromArray(s.root.q);
    for (const p of this.props) { p.holder.visible = t >= p.at && t < p.until; if (p.holder.visible) p.drive?.(); }
    for (const f of this.cuts) f(t);
    this.#face(t, s);
    return this;
  }

  /** Nilai morph wajah pada t, tanpa menyentuh adegan. */
  faceAt(t, s = this.solve(t)) {
    const m = { ...s.mood.morph };
    const b = blinkAt(t, this.seed, this.persona.blink * s.mood.blink);
    let bl = b;
    // Orang hampir selalu berkedip waktu memindahkan pandangan jauh.
    for (const l of this.looks) { const x = (t - l.at + 0.02) / 0.22; if (x > 0 && x < 1 && hash(l.at * 3.1 + this.seed) < 0.6) bl = Math.max(bl, Math.sin(Math.PI * x)); }
    for (const e of ['blink_L', 'blink_R']) m[e] = 1 - (1 - (m[e] ?? 0)) * (1 - bl);
    for (const sp of s.speech) {
      const o = mouthAt(sp, t);
      if (!o) continue;
      for (const k in o) if (k !== 'open') m[k] = clamp((m[k] ?? 0) + o[k]);
      for (const k of ['smile', 'sad', 'angry', 'surprised']) if (m[k]) m[k] *= 1 - 0.45 * o.open;
      m.brow_up = clamp((m.brow_up ?? 0) + 0.28 * beatAt(sp, t) * this.persona.nod);
    }
    return m;
  }

  #face(t, s) {
    if (!this.morphs.length) return;
    const m = this.faceAt(t, s);
    for (const mesh of this.morphs) for (const k in mesh.morphTargetDictionary) mesh.morphTargetInfluences[mesh.morphTargetDictionary[k]] = m[k] ?? 0;
  }

  /** Titik di dunia untuk tulang atau soket pada t. */
  pointAt(t, bone, off = [0, 0, 0]) {
    const s = this.#load(this.solve(t)), so = this.sockets[bone], r = this.rig;
    const p = so && bone.startsWith('hand') ? add(r.pos(so.bone), qrot(r.quat(so.bone), so.off)) : r.pos(bone);
    return add(s.root.p, qrot(s.root.q, add(p, off)));
  }

  /** Pindahkan titik awal tokoh. Dipanggil waktu menyusun adegan, bukan di tengah gerak. */
  place(x, z, ry) { Object.assign(this.moves[0], { x, z, ry }); this.#dirty(); }

  /** Letak dan putaran soket tangan di dunia, buat menjahit tangan orang lain ke situ (lihat salim di props.js). */
  handAt(t, bone = 'hand_R') {
    const s = this.#load(this.solve(t)), so = this.sockets[bone], q = this.rig.quat(so.bone);
    return { pos: add(s.root.p, qrot(s.root.q, add(this.rig.pos(so.bone), qrot(q, so.off)))), quat: qmul(s.root.q, qmul(q, so.q)) };
  }

  /** Tinggi puncak kepala di atas akar untuk sebuah klip (dipakai mountRider). */
  headTop(clip) {
    const r = this.rig; this.lib.sample(this.lib.get(clip), 0, r.pose, r); r.fk();
    return r.pos('head')[1] + 0.56 * r.scale;
  }

  /** Titik di antara dua mata. Memakai body() supaya dua orang boleh saling tatap. */
  eyePoint(t) {
    const b = this.body(t), i = this.rig.id.head, h = 0.22 * this.scale;
    return add(b.root.p, qrot(b.root.q, [b.wp[i * 3], b.wp[i * 3 + 1] + h, b.wp[i * 3 + 2] + 0.15 * this.scale]));
  }

  /** Subjek untuk camera.js. */
  subject(t) {
    const b = this.body(t), i = this.rig.id.head, headY = b.wp[i * 3 + 1];
    const o = qrot(b.root.q, [b.wp[i * 3], 0, b.wp[i * 3 + 2]]);
    return { name: this.id, x: b.root.p[0] + o[0], y: b.root.p[1], z: b.root.p[2] + o[2], ry: b.root.yaw, h: this.height, r: 0.26 * this.scale, drop: Math.max(0, this.rig.restPos('head')[1] - headY) };
  }
}

export { envAt, nameOf };
