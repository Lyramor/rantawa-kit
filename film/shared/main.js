// Pemutar episode: memuat dunia dan tokoh, menjalankan adegan dari scenes.js, lalu
// menggambar satu frame per panggilan render(t). Dipakai semua episode lewat symlink.
import * as THREE from 'three';
import { vnoise, ss } from '/core/lib.js';
import { loadMotions } from './engine/actor.js';
import { makeLook } from './engine/look.js';
import { loadWorld, loadSet } from './engine/world.js';
import { loadNPCs, isTraffic } from './engine/crowd.js';
import { applyCamera, shotAt } from './engine/camera.js';
import { Stage } from './stage.js';
import { SCENES, LINES } from './scenes.js';

const Q = new URLSearchParams(location.search), W = innerWidth, H = innerHeight, D = Math.PI / 180;
const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, W / H, 0.08, 1600);
const look = makeLook(renderer, scene, camera, { width: W, height: H, ssaa: +(Q.get('ssaa') ?? 1.5) });

// `only=kos,warung` memuat sebagian saja, supaya cek satu adegan tidak lama.
const only = Q.get('only')?.split(','), list = SCENES.filter((s) => !only || only.includes(s.id));
const used = new Set(list.map((s) => s.world));
const load = {
  city: () => loadWorld('glb/city/layout.json', 'glb', { skip: isTraffic }), village: () => loadWorld('glb/city/layout_kampung.json'),
  room: () => loadSet('kamar_jaya'), office: () => loadSet('kantor'), mart: () => loadSet('minimarket_interior'),
};
const lib = await loadMotions(), worlds = {};
for (const k of used) {
  const w = worlds[k] = await load[k]();
  scene.add(w.group); w.group.visible = false;
  if (k === 'village') w.ground = w.groundFrom(/terrain|road|bridge/);
}
const cars = await loadNPCs(['motor_a', 'motor_b', 'motor_ojol', 'mobil', 'angkot', 'bajaj'].map((n) => `props/${n}`));
const cats = await loadNPCs(['props/kucing_a', 'props/kucing_b']);

let clock = 0; const cuts = [], speech = [], sounds = [];
const stages = [];
for (const s of list) {
  const peers = Object.fromEntries(stages.map((x) => [x.id, x]));
  const stage = new Stage({ phones: {}, id: s.id, scene: s, peers, lib, where: s.world, world: worlds[s.world], camera, cars, cats, seed: stages.length + 1 });
  const shots = await s.build(stage);
  scene.add(stage.group); stage.group.visible = false; stages.push(stage);
  let u = 0;
  for (const c of shots) { // `on`: potongan ini memakai panggung adegan lain (lawan bicara di telepon) dengan jam yang sama.
    const there = (x) => { const st = x.on ? peers[x.on] : stage; return { ...x, stage: st, scene: st.scene, from: x.start ?? u, dur: c.dur }; };
    cuts.push({ ...there(c), feeds: c.feeds?.map(there), bed: s.id, at: clock + u }); u += c.dur; }
  for (const l of stage.lines ?? []) speech.push({ ...l, at: clock + l.at });
  for (const x of stage.sounds ?? []) sounds.push({ ...x, at: clock + x.at });
  clock += u;
}
const DUR = clock;

const el = (id) => document.getElementById(id), smooth = (x) => ss(Math.max(0, Math.min(1, x)));
function overlay(cut, u) {
  const L = cut.label, box = el('label');
  box.style.display = L ? '' : 'none';
  if (L) {
    box.classList.toggle('top', cut.labelAt === 'top');
    el('name').textContent = L[0]; el('role').textContent = L[1] ?? ''; el('role').style.display = L[1] ? '' : 'none';
    // Masuk dari bawah topengnya, keluar tidak perlu: potongan kamera yang menutup.
    el('name').style.visibility = u > 0.27 ? 'visible' : 'hidden'; el('role').style.visibility = u > 0.46 ? 'visible' : 'hidden';
    el('name').style.transform = `translateY(${(1 - smooth((u - 0.25) / 0.38)) * 108}%)`;
    el('role').style.transform = `translateY(${(smooth((u - 0.42) / 0.36) - 1) * 108}%)`;
  }
  // Kartu bertahan sampai kartu berikutnya, lalu hilang sebentar sesudah suaranya habis.
  const t = cut.at + u, sp = speech.findLast((l) => t >= l.at && t < l.at + LINES[l.id].dur + 0.25);
  const sub = sp && LINES[sp.id].subs.findLast((x) => t - sp.at >= x.at - 0.04), node = el('sub');
  node.style.display = sub ? '' : 'none';
  if (sub) { node.textContent = sub.text.replace(/([^.])\.$/, '$1'); node.dataset.role = LINES[sp.id].role; }
  const w = cut.title ? smooth((u - cut.title) / 0.7) : 0;
  el('title').style.visibility = w > 0 ? 'visible' : 'hidden'; el('title').style.opacity = w; el('title').style.transform = `translateY(${(1 - w) * 3}vh)`;
}

const at = (v, u) => (typeof v === 'function' ? v(u) : v), mix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k);
/** Waktu layarnya disorot, HP digeser sedikit di genggaman supaya jempolnya tidak menutupi isinya. */
function gripFor(stage, who, on) { stage.phones[who]?.children[0].position.set(on ? 0.006 : 0, on ? -0.034 : 0, on ? 0.007 : 0); }

/** Kamera yang menempel ke HP: `phone` menatap layarnya, `selfie` jadi kamera depannya. Dihitung sekali
 *  di awal potongan, jadi yang bergerak tangannya, bukan seluruh dunia. */
function rigToPhone(cut) {
  if (cut.rig) return cut.rig;
  const { stage } = cut, who = cut.phone ?? cut.selfie, a = stage.cast[who], h = stage.phones[who];
  if (cut.selfie) {
    const e = new THREE.Vector3(...a.eyePoint(cut.from + 0.1)), w = a.rootAt(cut.from).yaw, k = cut.dist ?? 0.8;
    return (cut.rig = { eye: e.clone().add(new THREE.Vector3(Math.sin(w) * k, -0.1, Math.cos(w) * k)), target: e.clone().add(new THREE.Vector3(0, cut.lift ?? -0.07, 0)), up: new THREE.Vector3(0, 1, 0) });
  }
  gripFor(stage, who, true);
  stage.update(cut.from + (cut.settle ?? 0.1), camera); h.updateWorldMatrix(true, true);
  const p = h.getWorldPosition(new THREE.Vector3()), q = h.getWorldQuaternion(new THREE.Quaternion());
  if (cut.phone) {
    const n = new THREE.Vector3(0, 0, 1).applyQuaternion(q), up = new THREE.Vector3(0, -1, 0).applyQuaternion(q), side = new THREE.Vector3().crossVectors(up, n), [sx = 0, sy = 0] = cut.lean ?? [];
    return (cut.rig = { eye: p.clone().addScaledVector(n, cut.dist ?? 0.3).addScaledVector(side, sx).addScaledVector(up, sy), target: p.clone().addScaledVector(up, cut.lift ?? 0), up: up.lerp(new THREE.Vector3(0, 1, 0), cut.level ?? 0.3).normalize() });
  }
}

function aim(cut, u, t) {
  if (cut.phone || cut.selfie) {
    const g = rigToPhone(cut), n = (s) => (vnoise(u * 0.8 + s) - 0.5) * (cut.phone ? 0.006 : 0.012), push = cut.push ? 1 - cut.push * smooth(u / cut.dur) : 1;
    applyCamera(camera, { position: g.eye.toArray(), target: g.target.toArray(), fov: 2 * Math.atan(18 / (cut.mm ?? 28)) / D });
    camera.up.copy(g.up); camera.position.copy(g.target).add(g.eye.clone().sub(g.target).multiplyScalar(push)).add(new THREE.Vector3(n(3), n(17), n(31))); camera.lookAt(g.target);
    return camera.position.distanceTo(g.target);
  }
  if (cut.shot) {
    const subjects = Object.fromEntries(Object.entries(cut.stage.cast).map(([k, a]) => [k, (x) => a.subject(x)]));
    const c = shotAt(cut.shot, cut.subj, cut.from + u, { shake: 0.6, avoid: false, ...cut.opts }, { subjects, dur: cut.dur });
    applyCamera(camera, c); return cut.focus ? camera.position.distanceTo(new THREE.Vector3(...at(cut.focus, t))) : c.focus;
  }
  const k = cut.ease ? smooth(u / cut.dur) : u / cut.dur;
  let eye = at(cut.eye, t), tgt = at(cut.target, t);
  if (cut.to) eye = mix(eye, cut.to, k);
  if (cut.targetTo) tgt = mix(tgt, cut.targetTo, k);
  // Goyang tangan tipis: kamera yang diam sempurna terasa seperti CCTV.
  const h = (cut.shake ?? 0.012), n = (s) => (vnoise(u * 0.7 + s) - 0.5) * 2 * h;
  applyCamera(camera, { position: [eye[0] + n(3), eye[1] + n(17), eye[2] + n(31)], target: [tgt[0] + n(47), tgt[1] + n(59), tgt[2] + n(71)], fov: cut.fov ?? 2 * Math.atan(18 / (cut.mm ?? 28)) / D });
  const f = cut.focus && at(cut.focus, t);
  return f ? camera.position.distanceTo(new THREE.Vector3(...f)) : undefined;
}

const lead0 = (cut) => cut.stage.cast[cut.lead ?? cut.subj?.[0]] ?? null;
const headOf = (a) => { const out = []; a.group.traverse((n) => { if (/^(face|hair|eyes)$/.test(n.name)) out.push(n); }); return out; };
let shown = null, moodKey = '';
/** Gambar satu sudut pandang ke canvas utama. key membedakan suasana antar sudut pandang. */
function draw(cut, u, key, t) {
  const s = cut.from + u, stage = cut.stage, w = stage.world;
  if (shown !== stage) {
    for (const x of stages) x.group.visible = x === stage;
    for (const x of Object.values(worlds)) x.group.visible = x === w;
    shown = stage;
  }
  if (key !== moodKey) {
    look.hazeLen = cut.scene.world === 'village' ? 2.2 : 1;
    look.lampPoints.length = 0; look.lampPoints.push(...w.lampPoints);
    look.setMood(cut.mood ?? cut.scene.mood, { ...cut.scene.patch, ...cut.patch });
    const sc = cut.sunCut ?? cut.scene.sunCut;
    look.sunCut = sc ? { at: sc.at ?? lead0(cut)?.rootAt(cut.from).p ?? at(cut.target, cut.from), reach: sc.reach } : null;
    if (cut.scene.key) look.setKey(new THREE.Vector3(...cut.scene.key));
    moodKey = key;
  }
  const lead = stage.cast[cut.lead ?? cut.subj?.[0]] ?? null;
  look.lead = lead;
  // Dipulihkan dulu semua, supaya yang disembunyikan adegan lain tidak terbawa.
  for (const x of stages) for (const [n] of x.nodes) n.visible = true;
  for (const [n, on] of stage.nodes) n.visible = on(s);
  const hidden = (cut.hide ?? []).map((n) => w.node(n)).filter(Boolean), was = hidden.map((n) => n.visible);
  hidden.forEach((n) => { n.visible = false; });
  for (const k in stage.phones) gripFor(stage, k, cut.phone === k);
  const focus = aim(cut, u, s);
  camera.updateMatrixWorld();
  stage.update(s, camera);
  // Pemeran pengganti kamera depan bergantian dengan yang asli.
  for (const [k, a] of Object.entries(stage.cast)) if (stage.cast[`${k}_cam`]) { a.group.visible = !cut.selfie; stage.cast[`${k}_cam`].group.visible = !!cut.selfie; }
  // Kepalanya sebesar itu, jadi kamera yang menatap layar pasti ada di dalamnya.
  const inside = cut.phone ? headOf(stage.cast[cut.phone]) : [];
  inside.forEach((n) => { n.visible = false; });
  w.update(t);
  if (w.walls.length) w.hideWalls(camera, new THREE.Vector3(...(at(cut.wallFocus ?? cut.target, s) ?? lead?.eyePoint(s) ?? [0, 1, 0])), look);
  const indoor = /room|office|mart/.test(cut.scene.world);
  // Fokus menghitung titik lead pada waktu adegan, bukan waktu film.
  look.render(s, { focus: focus ?? (lead ? camera.position.distanceTo(new THREE.Vector3(...lead.eyePoint(s))) : undefined), aperture: cut.aperture, center: indoor ? w.box.getCenter(new THREE.Vector3()) : undefined });
  hidden.forEach((n, k) => { n.visible = was[k]; }); inside.forEach((n) => { n.visible = true; });
}

const grab = [0, 1, 2].map(() => Object.assign(document.createElement('canvas'), { width: 540, height: 960 }));
window.render = (time) => {
  const t = Math.max(0, Math.min(DUR - 1e-4, time));
  const i = cuts.findIndex((c, k) => t >= c.at && (k === cuts.length - 1 || t < cuts[k + 1].at)), cut = cuts[i], u = t - cut.at;
  // Muka di layar HP itu adegan sungguhan: digambar dulu, disalin, baru dipakai sebagai layar.
  (cut.feeds ?? []).forEach((f, k) => { draw(f, u, `${i}:${k}`, t); grab[k].getContext('2d').drawImage(renderer.domElement, 0, 0, 540, 960); });
  cut.paint?.(cut.from + u, u, grab);
  draw(cut, u, `${i}`, t);
  overlay(cut, u);
};
window.DUR = DUR;
window.CUTS = cuts.map((c) => ({ scene: c.bed, at: +c.at.toFixed(3), dur: c.dur, label: c.label?.[0] }));
window.SPEECH = speech; window.SOUNDS = sounds;
window.TEXTS = (t) => { const c = cuts.findLast((x) => t >= x.at); return c?.label ? [c.label[0], c.label[1]].filter(Boolean) : []; };
window.MISSING = [...new Set(stages.flatMap((s) => s.missing))];
window.FILM = { THREE, scene, camera, look, worlds, stages, cuts, lib };
if (window.MISSING.length) console.warn('Pemeran pengganti dipakai untuk:', window.MISSING.join(', '));
window.render(0);
window.READY = true;
if (Q.has('play')) { const t0 = performance.now(); (function loop() { window.render(((performance.now() - t0) / 1000) % DUR); requestAnimationFrame(loop); })(); }
