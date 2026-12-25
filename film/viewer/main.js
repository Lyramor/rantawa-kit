// Penampil: satu halaman untuk menilai tokoh, klip, emosi, tempat, dan kamera.
// Daftar parameternya ada di engine/README.md bagian "Penampil".
import * as THREE from 'three';
import { loadMotions, loadActor, PERSONAS } from './engine/actor.js';
import { makeLook } from './engine/look.js';
import { loadWorld, loadSet, loadPaths, World } from './engine/world.js';
import { Crowd, isTraffic, Vehicle, mountRider, loadNPCs, loadNPCList } from './engine/crowd.js';
import { loadHeld } from './engine/props.js';
import { loadJSON, loadGLB } from './engine/assets.js';
import { shotAt, applyCamera } from './engine/camera.js';
import { studio, tempStreet } from './stage.js';

const Q = new URLSearchParams(location.search), q = (k, d) => Q.get(k) ?? d, num = (k, d) => (Q.has(k) ? +Q.get(k) : d);
const vec = (k) => (Q.has(k) ? Q.get(k).split(',').map(Number) : null);
// Dua angka dibaca x,z; tinggi ikut lantai. Tiga angka x,y,z.
const place = (k) => { const v = vec(k); return v?.some((n) => !Number.isFinite(n)) ? null : v?.length === 2 ? [v[0], NaN, v[1]] : v; };
const D = Math.PI / 180, W = innerWidth, H = innerHeight;

const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H);
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(40, W / H, 0.08, 1600);
const setName = q('set', 'none'), indoor = /kamar|warung_int|kantor/.test(setName);
const look = makeLook(renderer, scene, camera, { width: W, height: H, ssaa: num('ssaa', 1.5), hazeLen: setName === 'kampung' ? 2.2 : 1, mood: q('mood', { kamar_jaya: 'kamar_siang', warung_interior: 'warung', kantor: 'kantor' }[setName] ?? 'siang') });

// ------------------------------------------------------------------ tempat
let world = null, ground = null, note = [];
if (setName === 'gang' || setName === 'kampung') {
  world = await loadWorld(setName === 'gang' ? 'glb/city/layout.json' : 'glb/city/layout_kampung.json', 'glb', { skip: Q.has('crowd') && !Q.has('nocars') ? isTraffic : null, ...(Q.has('merge') && { merge: q('merge') !== '0' }) });
  if (!world && setName === 'gang') {
    note.push('layout.json belum ada, pakai jalan sementara');
    world = new World('temp'); await world.addLayout([{ asset: 'city/kos_endang', pos: [0, 0, -6.6] }]);
    const s = tempStreet(); world.group.add(s); world.lampPoints.push(...s.userData.lamps);
  }
  if (!world) {
    note.push('layout_kampung.json belum ada, cuma lahan dan rumah');
    world = await new World('temp').addLayout(['terrain', 'roads', 'water', 'rice', 'backdrop', 'forest', 'cover', 'house_jaya'].map((a) => ({ asset: `city/kampung_${a}`, pos: [0, 0, 0] })));
  }
  if (setName === 'kampung') ground = world.groundFrom(/terrain|road|bridge/);
} else if (indoor) world = await loadSet(setName);
else if (setName !== 'none') world = await new World(setName).addLayout([{ asset: setName, pos: [0, 0, 0] }]);
if (world) { scene.add(world.group); look.lampPoints.push(...world.lampPoints); if (world.missing.length) note.push(`belum ada: ${world.missing.join(', ')}`); }
if (setName === 'none' || (!indoor && !/gang|kampung/.test(setName))) scene.add(studio());
if (indoor) {
  const l = world?.lampPoints.find((p) => /lamp|warm/.test(p.name)) ?? world?.lampPoints[0];
  if (l) look.setKey(l.pos.clone().add(new THREE.Vector3(0, -0.22, 0)));
}

// ------------------------------------------------------------------ tokoh
const lib = await loadMotions(), demo = q('demo', '');
const id = q('char', setName === 'none' || Q.has('at') || Q.has('pos') ? 'jaya' : ''), ids = id ? id.split(',') : [];
const actors = [], at = q('at'), mark = at && world ? world.mark(at) : null;
if (at && world && !mark) note.push(`tanda ${at} tidak ada`);
if (mark) { mark.floor = /sit|typing/.test(at) ? world.floorUnder(mark) : mark.pos[1]; if (/sit|typing/.test(at)) mark.seat = true; }
// Tanda duduk tanpa klip berarti langsung duduk, bukan berdiri menembus kasur.
const clip0 = q('clip', !mark?.seat || demo || Q.has('lie') ? 'idle' : /typing/.test(at) && lib?.has('typing') ? 'typing' : 'sit_idle');
for (const [i, name] of ids.entries()) {
  const a = lib && (await loadActor(name.includes('/') ? `glb/${name}.glb` : `glb/characters/${name}.glb`, lib, { id: name.replace(/.*\//, ''), persona: q('persona', PERSONAS[name] ? name : 'default'), ground, clip: clip0, emotion: q('emotion', 'neutral') }))
    || lib && (await loadActor(`glb/npc/npc_${name.replace(/^npc_/, '')}.glb`, lib, { ground, clip: clip0, emotion: q('emotion', 'neutral') }));
  if (!a) { note.push(`tokoh ${name} belum ada`); continue; }
  const base = place('pos') ?? mark?.pos ?? [0, 0, 0], x = base[0] + (i - (ids.length - 1) / 2) * num('gap', 0.9);
  a.stand(-1e6, { x, z: base[2], y: ground ? undefined : Number.isNaN(base[1]) ? 0 : place('pos') ? base[1] : mark?.floor ?? base[1], ry: num('ry', (mark?.ry ?? 0) / D) * D });
  if (/^(sit|eat_sit|drink_sit|typing)/.test(clip0) && mark) a.sit(-1e5, mark, { snap: true, clip: clip0, floor: mark.floor });
  if (Q.has('backpack') ? q('backpack') === '0' : indoor || Q.has('lie') || /^(sit|eat_sit|typing|lie|get_up|ride)/.test(q('clip', '')) || /sit|typing|lie/.test(at ?? '') || demo === 'sit') for (const n of ['prop_backpack', 'prop_courier_bag']) a.show(n, false);
  if (Q.has('lie') && mark) a.lie(-1e5, mark, { fade: 0, side: q('lie') === 'back' ? null : q('lie') });
  scene.add(a.group); actors.push(a);
}
const lead = actors[0];
look.lead = lead ?? null; // tanpa tokoh: tajam semua
if (lead) for (const h of q('hold', '').split(',').filter(Boolean)) {
  const held = await loadHeld(lead, h);
  if (!held) note.push(`benda ${h} belum ada`); else if (h === 'hp' && q('clip') === 'phone_look') lead.look(-1e6, { of: 'hand_R' }, { head: 0.12, chest: 0 });
}

// ------------------------------------------------------------------- adegan
const extras = [], crowds = [];
if (lead && demo === 'walk') {
  // Mulai, belok, berhenti, putar balik, balik lagi.
  const clip = Q.has('clip') ? q('clip') : 'walk'; lead.clips[0].clip = 'idle';
  let t = lead.walk(0.8, [[1.6, 1.2], [1.6, 3.4], [0, 4.4]], { clip, face: 0, speed: num('speed', undefined) });
  t = lead.play(t + 0.3, lib.has('wave') ? 'wave' : 'talk_a');
  lead.walk(t, [[-1.5, 2.4], [0, 0.4]], { clip });
}
if (lead && demo === 'talk') {
  const other = actors[1];
  lead.play(0.2, 'talk_a'); lead.say(0.3, { text: 'Bang, kosannya masih ada yang kosong nggak? Saya baru dateng dari kampung, bawa barangnya cuma segini.', dur: 5.4 });
  lead.feel(0.2, 'warm'); lead.feel(3.4, 'worried'); lead.look(0, other ?? 'camera');
  if (other) { other.look(0.2, lead); other.play(0, 'listen'); other.nod(3.2); other.play(5.4, 'talk_b'); other.say(5.6, { text: 'Ada, tapi bayar dulu tiga bulan ya!', dur: 2.2 }); other.feel(5.4, 'smug'); other.turn(0.0, lead); lead.turn(0.0, other); lead.feel(6.2, 'surprised'); }
}
if (lead && demo === 'sit') {
  const m = mark ?? { pos: [0, 0.34, 0], ry: 0 };
  if (!mark) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.34, 0.4), new THREE.MeshStandardMaterial({ color: '#9A6A42', roughness: 0.8 })); s.position.set(m.pos[0], 0.17, m.pos[2] - 0.03); scene.add(s); }
  lead.clips[0].clip = 'idle';
  const p = lead.standPointFor(m); lead.stand(-1e6, { x: p.x + Math.sin(m.ry), z: p.z + Math.cos(m.ry), ry: m.ry + Math.PI });
  let t = lead.walk(0.3, [[p.x, p.z]], { face: p.ry }); t = lead.sit(t + 0.1, m, { floor: m.floor }); lead.rise(t + 2.5);
}
if (lead && demo === 'path') {
  const pts = (await loadPaths())[q('path', 'sawah')], cut = pts.slice(num('from', 0), num('to', pts.length));
  lead.clips[0].clip = 'idle'; lead.stand(-1e6, { x: cut[0][0], z: cut[0][1], ry: Math.atan2(cut[1][0] - cut[0][0], cut[1][1] - cut[0][1]) });
  lead.walk(0.5, cut.slice(1), { clip: Q.has('clip') ? q('clip') : 'walk' });
}
if (lead && demo === 'ride') {
  const g = await loadGLB(`glb/props/${q('vehicle', 'motor_a')}.glb`), v = new Vehicle(g), R = 6, sp = 4;
  const frame = (t) => ({ x: Math.cos(t * sp / R) * R - R, z: Math.sin(t * sp / R) * R, ry: -t * sp / R, s: t * sp, turn: -1 / R, v: sp, t });
  mountRider(lead, v, { frame, at: -1e6 }); scene.add(v.group); extras.push((t) => v.set(frame(t)));
}
if (Q.has('crowd') || demo === 'crowd') {
  const npcs = await loadNPCList(Q.has('npcs') ? q('npcs').split(',') : undefined), n = num('crowd', 8) || 8;
  if (npcs.length) {
    const c = new Crowd({ lib, npcs, ground, seed: num('seed', 4) });
    c.addWalkers({ lanes: [[[-24, 0.6], [24, 0.6]], [[-24, -0.6], [24, -0.6]]], count: n });
    c.addLoiterers({ spots: [{ x: 1.6, z: 1.2, ry: -90 * D, talkTo: 1 }, { x: 0.7, z: 1.2, ry: 90 * D, talkTo: 0 }] });
    if (setName === 'gang') {
      const cars = await loadNPCs(Q.has('nocars') ? [] : ['props/motor_a', 'props/motor_b', 'props/motor_ojol', 'props/mobil', 'props/angkot', 'props/bajaj']);
      if (cars.length) c.addLayoutTraffic(world.entries, cars);
      const cats = await loadNPCs(['props/kucing_a', 'props/kucing_b']);
      if (cats.length) c.addAnimals({ assets: cats, spots: [{ x: -2, y: 0, z: 1.3, ry: 2.6 }, { x: 8, y: 0, z: -1.2, ry: 0.4 }] });
    }
    scene.add(c.group); crowds.push(c);
  }
}
if (q('look') === 'camera' && lead) for (const a of actors) a.look(-1, 'camera');

// ------------------------------------------------------------------ kamera
const presets = Q.has('cam') && !vec('cam')?.every(Number.isFinite) ? indoor ? (await loadJSON('engine/set_cameras.json'))[setName] : await loadJSON(`glb/city/${setName === 'kampung' ? 'kampung' : 'jakarta'}_cameras.json`) : null, C = new THREE.Vector3();
const defaults = { gang: [[-9, 1.5, 1.1], [3, 2.2, -1.6]], kampung: [[1.5, 3.4, 12], [-1, 1.4, 0]], kamar_jaya: [[2.6, 2.6, 3.4], [-0.2, 0.7, -0.2]], warung_interior: [[3, 2.4, 4], [0, 0.8, 0]], kantor: [[6, 3.4, 7], [0, 0.8, 0]] };
for (const n of presets?.[q('cam')]?.hide ?? []) if (world.node(n)) world.node(n).visible = false;
for (const n of q('hide', '').split(',').filter(Boolean)) if (world?.node(n)) world.node(n).visible = false;
const presetTarget = presets?.[q('cam', '')] ? new THREE.Vector3(...presets[q('cam')].target) : null;
// Di gang yang sempit kamera shot gampang mendarat di dalam tembok. Dicari
// sudut terdekat yang garis pandangnya bersih, sekali saja di awal.
let clearAngle = null;
function findAngle(make) {
  if (!world || indoor || Q.has('angle')) return null;
  const ray = new THREE.Raycaster(), a = new THREE.Vector3(), b = new THREE.Vector3(), tries = [undefined];
  for (let d = 20; d <= 180; d += 20) tries.push(28 + d, 28 - d);
  for (const angle of tries) {
    const cam = make(angle); a.fromArray(cam.position);
    const open = actors.every((p) => { b.fromArray(p.eyePoint(0)); ray.set(b, a.clone().sub(b).normalize()); ray.far = a.distanceTo(b) + 0.25; return !ray.intersectObject(world.group, true).length; });
    if (open) return { angle };
  }
  return null;
}
function aimCamera(t) {
  const p = presets?.[q('cam', '')];
  if (p) { applyCamera(camera, { position: p.eye, target: p.target, fov: p.fov ?? 2 * Math.atan(18 / p.lens) / D }); return num('focus', undefined); }
  const pos = vec('cam'), tgt = vec('target');
  if (pos || !lead) {
    const [a, b] = pos ? [pos, tgt ?? [0, 1, 0]] : defaults[setName] ?? [[2.4, 1.9, 3.6], [0, 0.7, 0]], m = num('move', 0) * t;
    const e = [a[0] + m, a[1], a[2]];
    applyCamera(camera, { position: e, target: b, fov: 2 * Math.atan(18 / num('mm', 28)) / D });
    return num('focus', undefined);
  }
  const subjects = Object.fromEntries(actors.map((a) => [a.id, (u) => a.subject(u)])), shot = q('shot', actors.length > 1 ? 'two_shot' : 'medium');
  const opts = { shake: 0, avoid: false, angle: num('angle', undefined), dist: num('dist', undefined), height: num('height', undefined), mm: num('mm', undefined), frame: num('frame', undefined), side: num('side', undefined) };
  for (const k in opts) if (opts[k] === undefined) delete opts[k];
  const make = (angle) => shotAt(shot, q('subj', actors.map((a) => a.id).join()).split(','), t, angle === undefined ? opts : { ...opts, angle }, { subjects, dur: 10 });
  clearAngle ??= findAngle(make) ?? {};
  const cam = make(clearAngle.angle);
  applyCamera(camera, cam);
  return cam.focus;
}

function draw(t) {
  const focus = aimCamera(t);
  camera.updateMatrixWorld();
  for (const a of actors) { a.camera = camera.position.toArray(); a.update(t); }
  for (const f of extras) f(t);
  for (const c of crowds) c.update(t, camera);
  world?.update(t);
  if (world?.walls.length) world.hideWalls(camera, lead && !presetTarget ? C.fromArray(lead.eyePoint(t)) : presetTarget, look);
  look.render(t, { focus, aperture: num('aperture', undefined), center: indoor ? world.box.getCenter(new THREE.Vector3()) : undefined });
}

window.VIEW = { THREE, renderer, scene, camera, look, world, lib, actors, crowds, note, draw };
window.DUR = num('dur', 12);
window.render = draw;
draw(0);
if (Q.has('info') || note.length) { const el = document.getElementById('info'); el.hidden = false; el.textContent = [Q.toString().replaceAll('&', '  '), ...note].join('\n'); }
window.READY = true;
if (Q.has('play')) { const t0 = performance.now(); (function loop() { draw(((performance.now() - t0) / 1000) % window.DUR); requestAnimationFrame(loop); })(); }
