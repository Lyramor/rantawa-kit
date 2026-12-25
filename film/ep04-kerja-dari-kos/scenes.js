// scenes.js: naskah episode 4, "Kerja dari Kos". Panjang tiap potongan mengikuti rekaman dialognya.
import * as THREE from 'three';
import { LINES, D, len, eye, line, sound, barefoot } from './shared.js';
import { LaptopScreen, GroupChat, towel } from './laptop.js';
import { EMOTIONS } from './engine/face.js';
export { LINES };

const JAYA = 'jaya_sarung', BOSS = 'bos', SUPERVISOR = 'atasan';

// Condong ke depan dipasang sebagai emosi, soalnya cuma lewat situ pinggang bisa nunduk pelan-pelan.
const leaning = (from, chest, head = 0) => ({ ...EMOTIONS[from], chest, head });
Object.assign(EMOTIONS, { nosy: leaning('happy', 34, -4), nosy_soft: leaning('warm', 30, -2), reach: leaning('shy', 26, 4), slump: leaning('tired', 14, 10), heave: leaning('tired', -9, 2), reading: leaning('neutral', 0, -13) });

// Laptop dan bangkunya ditaruh sendiri: tutupnya harus bisa gerak, bangkunya harus bisa kegeser.
const LX = 0.32, LZ = 1.115, TABLE = 0.56, SEAT = 0.62, BACK = 0.5, WEB = [LX, 0.9, 1.62];
// Pintunya persis di belakang Jaya. Kalau targetnya pintu beneran, lehernya mentok dan matanya malah jatuh ke lensa, jadi dia nengok lewat pundak kiri aja.
const OVER_SHOULDER = [1.6, 1.1, 1.1];
const FRONT = ['wall_s', 'curtain'], STAY = 'desk_clutter';
const webcam = { eye: WEB, target: [LX, 0.91, 0.6], mm: 24, shake: 0, lead: 'jaya', hide: [...FRONT, 'table'], aperture: 0.002 };
// Waktu Bu Endang nyosor, laptopnya ikut ketarik ke arah dia: lensanya geser dikit biar dua-duanya masuk.
const nosyCam = { ...webcam, eye: [0.12, 0.94, 1.86], target: [0.06, 0.96, 0.7], mm: 21 };
const bossCam = { on: 'office', lead: 'boss', eye: [5.5, 1.1, -2.84], target: [4.4, 1.06, -2.9], mm: 25, shake: 0.004 };
const supCam = { on: 'office', lead: 'supervisor', eye: [-0.2, 1.1, 2.52], target: [-0.2, 1.05, 3.6], mm: 25, shake: 0.004 };

/** Laptop hidup di meja Jaya. open(t): 1 kebuka, 0 ketutup. */
async function laptop(s, open = () => 1) {
  for (const n of ['laptop', STAY, 'stool', 'phone']) s.node(n, false);
  const g = await s.prop('props/laptop', [LX, TABLE, LZ], Math.PI), screen = new LaptopScreen().attach(g);
  const lid = g.getObjectByName('lid'), rest = lid.quaternion.clone(), fold = new THREE.Quaternion(), lens = [WEB, nosyCam.eye].map((p) => new THREE.Vector3(...p));
  s.every((t) => {
    lid.quaternion.copy(rest).multiply(fold.setFromAxisAngle(new THREE.Vector3(1, 0, 0), (1 - open(t)) * 104 * D));
    g.visible = !lens.some((p) => s.camera.position.distanceTo(p) < 0.03); // kamera laptop nggak mungkin ngeliat laptopnya sendiri
  });
  return screen;
}
async function stool(s, z = () => SEAT, x = LX) {
  const n = s.world.node('stool').clone(true); s.group.add(n); n.visible = true;
  s.every((t) => { n.position.set(x, 0, z(t)); }); return n;
}
/** Kalau kameranya nempel di kepala, orangnya nggak usah digambar. Dipakai buat gambar layar dari dekat. */
const clearView = (s, a) => s.every(() => { a.group.visible = !atScreen(s.camera.position); });
const atScreen = (c) => c.z > 0.55 && c.z < 1.1 && Math.abs(c.x - LX) < 0.22 && c.y < 1.1;
const smooth = (t, a, d) => { const x = Math.max(0, Math.min(1, (t - a) / d)); return x * x * (3 - 2 * x); };
/** 1 selama [a, b], naik turunnya pelan. */
const during = (t, a, b, d = 0.28) => smooth(t, a - 0.1, d) * (1 - smooth(t, b, d));

/** Pintu kamar kebuka ke arah lorong. Di baliknya dikasih tembok lorong biar nggak langsung langit. */
function corridor(s, open) {
  const door = s.world.node('door'), rest = door.rotation.y, solid = (c, n) => { const m = new THREE.MeshStandardMaterial({ color: c, roughness: 0.9 }); m.name = n; return m; };
  s.every((t) => { door.rotation.y = rest - 98 * D * open(t); });
  const put = (w, h, d, x, y, z, m) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; s.group.add(b); return b; };
  put(4.4, 0.06, 1.34, 0.9, 2.24, -2.37, solid('#F6EEDD', 'paint_ceiling'));
  put(0.8, 0.07, 0.19, 0.9, 1.955, -1.61, solid('#8A5A34', 'wood_frame')); // nutup sisi bawah kusen, aslinya nggak pernah dibikin buat dilihat
  const cream = solid('#EFE3CC', 'paint_hall'), mint = solid('#A9CDBB', 'paint_hall_low');
  put(4.4, 1.5, 0.08, 0.9, 1.85, -3.0, cream); put(4.4, 1.1, 0.1, 0.9, 0.55, -3.0, mint); put(4.4, 0.05, 0.13, 0.9, 1.11, -3.0, solid('#C9835A', 'paint_hall_line')); put(4.4, 0.06, 1.34, 0.9, -0.03, -2.37, solid('#D9C7A6', 'tile_hall'));
}

// Dari arah pintu, mukanya membelakangi jendela. Dikasih pantulan dikit biar nggak kusam.
const DOORSIDE = { fill: { color: '#F6EBDA', power: 0.6, fromCamera: true } };

export const SCENES = [
  // Panggung bos dan atasan. Cuma muncul di layar laptop, jamnya ikut adegan 'meeting'.
  {
    id: 'office', world: 'office', mood: 'kantor',
    async build(s) {
      const b = await s.actor(BOSS, { as: 'boss', emotion: 'flat' }), a = await s.actor(SUPERVISOR, { as: 'supervisor', emotion: 'neutral' });
      b.sit(-1, s.mark('mark_meeting_sit_2'.slice(5)), { snap: true, clip: 'sit_idle', floor: 0 });
      a.sit(-1, { pos: [-0.2, 0.34, 3.72], ry: Math.PI }, { snap: true, clip: 'sit_listen', floor: 0 });
      b.look(-1, [5.42, 1.02, -2.86], { head: 0.7, chest: 0 }); a.look(-1, [-0.2, 1.0, 2.62], { head: 0.7, chest: 0 });
      return [];
    },
  },
  // 1. Pagi yang nggak perlu lari.
  {
    id: 'chat', world: 'room', mood: 'kamar_siang', patch: { exposure: 0.98, sun: { az: 34, el: 30, power: 3.6 } }, sunCut: { at: [-0.6, 1.0, -0.6], reach: 0.9 },
    async build(s) {
      const j = await s.actor(JAYA, { as: 'jaya', persona: 'jaya', emotion: 'neutral' }); barefoot(j);
      for (const n of ['laptop', STAY, 'phone', 'blanket']) s.node(n, false);
      corridor(s, () => 0); // pintunya node bersama, jadi tiap adegan kamar harus nyebutin posisinya
      j.sit(-1, s.mark('sit_bed'), { snap: true, clip: 'sit_phone', floor: 0 });
      const h = await s.hold(j, 'hp'); s.phones.jaya = h; const hp = new GroupChat('07.45').attach(h);
      const see = 2.1, read = see + 1.0, a = read + 2.5, b = a + LINES.x01.subs[1].at + 0.05, c = a + len('x01') + 0.45, end = c + len('x02') + 1.1;
      sound(s, 'notif', 0.5, 0.8); sound(s, 'notif', see + 0.55, 0.5);
      j.look(-1, [0.9, 1.3, 0.4], { head: 0.5 }); j.look(0.75, { of: 'hand_R' }, { head: 0.18, chest: 0 }); j.feel(0.8, 'reading', 1, 0.4);
      line(s, 'x01', a, j); j.look(b - 0.35, [0.8, 1.25, 0.1], { head: 0.6 }); j.feel(b - 0.1, 'smug', 1, 0.3); j.nod(b + 0.3, { times: 2, amp: 5 });
      j.look(c - 0.35, [1.2, 1.45, 0.9], { head: 0.7 }); j.feel(c - 0.2, 'happy', 1, 0.35); line(s, 'x02', c, j); j.feel(c + len('x02') + 0.1, { blink_L: 1, blink_R: 1, smile: 0.8 }, 1, 0.35);
      const T = (n) => ({ arrive: see + 0.55, reads: [read + 0.5, read + 1.5], typing: 99, now: n });
      return [
        { dur: see, eye: [0.62, 1.12, -0.1], to: [0.54, 1.11, -0.15], target: eye(j, 0.0), mm: 36, lead: 'jaya', labelAt: 'top', label: ['07.45'], paint: (n) => hp.chat(n, T(n)) },
        { dur: b - see, phone: 'jaya', settle: 1.0, dist: 0.25, lean: [-0.085, 0.05], mm: 33, aperture: 0.0035, push: 0.08, lead: 'jaya', paint: (n) => hp.chat(n, T(n)) },
        { dur: end - b, eye: [0.5, 1.0, -0.3], to: [0.45, 1.0, -0.34], target: (t) => { const p = j.eyePoint(t); return [p[0], p[1] - 0.085, p[2] + 0.06]; }, mm: 35, lead: 'jaya', paint: (n) => hp.chat(n, T(n)) },
      ];
    },
  },
  // 2. Atasnya siap rapat.
  {
    id: 'prep', world: 'room', mood: 'kamar_siang', patch: { exposure: 1.0 },
    async build(s) {
      const j = await s.actor(JAYA, { as: 'jaya', persona: 'jaya', x: LX, z: 0.8, y: 0, ry: 0, clip: 'idle' }), u = await s.actor('ucup', { x: 0.84, z: -1.95, y: 0, ry: -8 * D, clip: 'idle', emotion: 'neutral' }); barefoot(j); barefoot(u);
      const screen = await laptop(s); await stool(s, () => 0.72, -0.24); clearView(s, j);
      const knock = 6.3, a = knock + 0.55, b = a + len('x03') + 0.25, opened = b + len('x04') + 0.15, c = opened + 1.75, d = c + len('x05') + 0.55, end = d + len('x06') + 2.5;
      const open = (t) => smooth(t, opened - 0.25, 0.75); corridor(s, open);
      const dip = s.world.node('dipper').clone(true); dip.position.set(0, 0, 0); u.attach(dip, 'hand_R', { rot: [0, 0, 0] });
      u.attach(towel(), 'hand_L', { level: true, pos: [0, -0.01, 0] });
      // Ngaca di kamera sendiri: rapihin kerah kanan kiri, nyengir, serius lagi.
      j.look(-1, [LX, 0.78, 1.24], { head: 0.32, chest: 0.05 }); j.feel(-1, 'neutral', 1, 0); j.feel(1.2, 'flat', 0.7, 0.3); j.feel(3.0, 'happy', 1, 0.25); j.feel(4.3, 'neutral', 1, 0.2); j.nod(4.6, { times: 1, amp: 6 });
      const p = j.pointAt(0.4, 'neck'), collar = (sd) => (t) => [p[0] + sd * (0.09 + 0.01 * Math.sin(t * 7)), p[1] - 0.05 + 0.012 * Math.sin(t * 7), p[2] + 0.15];
      const grab = (sd) => { const z = new THREE.Vector3(-sd * 0.5, 0.86, -0.1).normalize(), y = new THREE.Vector3(sd * 0.86, 0.5, 0); y.addScaledVector(z, -y.dot(z)).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z)); };
      j.pin('hand_L', 0.5, 2.7, collar(1), { fade: 0.4, quat: grab(1) }); j.pin('hand_R', 0.7, 2.9, collar(-1), { fade: 0.4, quat: grab(-1) });
      sound(s, 'door_knock', knock, 0.9); line(s, 'x03', a, null, 'down');
      j.feel(knock + 0.1, 'surprised', 0.7, 0.12); j.look(knock + 0.2, OVER_SHOULDER, { head: 0.8, chest: 0.3 }); j.feel(b - 0.2, 'annoyed', 0.9, 0.2); line(s, 'x04', b, j);
      j.turn(opened - 0.1, 162 * D); j.look(opened + 0.5, u); sound(s, 'door_open', opened - 0.25, 0.8);
      u.look(-1, j); u.look(opened + 0.85, [LX, 0.42, 0.75], { head: 0.75 }); u.feel(opened + 1.0, 'surprised', 0.55, 0.2); u.feel(c - 0.2, 'smug', 1, 0.3); line(s, 'x05', c, u); u.look(c + 0.75, j);
      j.look(c + 0.6, [LX, 0.3, 0.2], { head: 0.7 }); j.look(d - 0.25, u); j.feel(c + 0.7, 'flat', 1, 0.2); j.feel(d - 0.2, 'smug', 1, 0.25); j.play(d - 0.35, 'idle_hips', { fade: 0.35 }); line(s, 'x06', d, j); j.nod(d + len('x06') + 0.05, { times: 2, amp: 6 });
      u.feel(d + 1.2, 'flat', 1, 0.3); u.nod(d + len('x06') + 0.85, { times: 1, shake: true, amp: 8, period: 0.8 }); u.feel(d + len('x06') + 1.0, 'laugh', 0.7, 0.4);
      const own = { ...webcam, target: [LX, 1.17, 0.5] }, side = { eye: [0.95, 1.34, 1.85], target: [0.27, 1.31, 0.78], mm: 33, lead: 'jaya', hide: FRONT };
      return [
        { dur: 2.0, ...side, to: [0.88, 1.33, 1.8], labelAt: 'top', label: ['08.55'] },
        { dur: 2.9, eye: [0.29, 1.0, 0.7], to: [0.29, 0.98, 0.76], target: [LX, 0.71, 1.24], mm: 27, lead: null, aperture: 0, feeds: [own], paint: (n, _, f) => screen.lobby(n, f[0]) },
        { dur: opened - 0.15 - 4.9, eye: [0.78, 1.33, 1.95], to: [0.74, 1.33, 1.9], target: [0.31, 1.3, 0.78], mm: 34, lead: 'jaya', hide: FRONT },
        { dur: 1.6, eye: [-0.14, 1.22, 0.05], to: [-0.1, 1.22, -0.04], target: [0.84, 0.98, -1.95], mm: 27, wallFocus: [0.84, 1, -1.2], patch: DOORSIDE, lead: 'ucup' },
        { dur: c + 0.7 - opened - 1.45, eye: [-0.15, 1.15, -1.35], to: [-0.12, 1.12, -1.25], target: [0.3, 0.68, 0.8], mm: 23, lead: 'jaya', ease: true, patch: DOORSIDE },
        { dur: d - 0.15 - c - 0.7, eye: [0.15, 1.24, -0.68], to: [0.17, 1.24, -0.75], target: eye(u, -0.1), mm: 28, wallFocus: [0.84, 1, -1.2], patch: DOORSIDE, lead: 'ucup' },
        { dur: len('x06') + 0.75, eye: [-0.12, 1.0, -0.85], to: [-0.1, 1.0, -0.72], target: [0.3, 0.78, 0.8], mm: 25, lead: 'jaya', patch: DOORSIDE },
        { dur: end - d - len('x06') - 0.6, eye: [0.1, 1.25, -0.42], to: [0.13, 1.25, -0.5], target: eye(u, -0.14), mm: 27, wallFocus: [0.84, 1, -1.2], patch: DOORSIDE, lead: 'ucup' },
      ];
    },
  },
  // 3. Rapatnya.
  {
    id: 'meeting', world: 'room', mood: 'kamar_siang', patch: { exposure: 0.98, sun: { power: 3.4 } },
    async build(s) {
      const j = await s.actor(JAYA, { as: 'jaya', persona: 'jaya' }), e = await s.actor('endang', { x: 0.9, z: -2.3, y: 0, ry: 0, clip: 'idle_hips' }); barefoot(j); barefoot(e);
      const boss = s.peers.office.cast.boss, sup = s.peers.office.cast.supervisor;
      // ---- waktu
      const t07 = 2.7, t08 = t07 + len('x07') + 0.4, t09 = t08 + len('x08') + 0.4, t10 = t09 + len('x09') + 0.45, cat = t10 + 1.55, stare = cat + 1.9;
      const t11 = stare + 0.9, t12 = t11 + len('x11') + 0.5, t26 = t12 + len('x12') + 0.5, t27 = t26 + len('x26') + 0.35, t28 = t27 + len('x27') + 0.2, t29 = t28 + len('x28') + 0.35, t30 = t29 + len('x29') + 0.3;
      const t13 = t30 + len('x30') + 0.06, t14 = t13 + len('x13') + 0.6, t15 = t14 + len('x14') + 0.45;
      const enter = t15 + len('x15') + 0.5, t16 = enter + 3.3, t17 = t16 + len('x16') + 1.7, t18 = t17 + len('x17') + 0.4, leave = t18 + len('x18') + 0.15;
      const t19 = leave + 3.1, t20 = t19 + len('x19') + 0.35, up = t20 + LINES.x20.subs[0].at - 0.25, t21 = t20 + len('x20') + 1.0, realize = t21 + LINES.x21.subs[1].at + 0.5, down = t21 + len('x21') + 1.5, t22 = down + 2.3, out = t22 + len('x22') + 0.75, shut = out + 1.5, end = shut + 2.1;

      const open = (t) => 1 - smooth(t, shut, 0.6), screen = await laptop(s, open), slide = (t) => SEAT + (BACK - SEAT) * smooth(t, up, 0.3);
      await stool(s, slide); clearView(s, j); clearView(s, e);
      const seat = (z) => ({ pos: [LX, 0.34, z], ry: 0 }), SCREEN = [LX, 0.72, 1.26];
      corridor(s, (t) => smooth(t, enter, 0.7) * (1 - smooth(t, leave + 2.75, 0.45)));

      // ---- Jaya
      j.sit(-1, seat(SEAT), { snap: true, clip: 'sit_idle', floor: 0 }); j.look(-1, SCREEN, { head: 0.34, chest: 0 }); j.feel(-1, 'warm', 0.6, 0);
      sound(s, 'call_join', 0.55, 0.8);
      line(s, 'x07', t07, boss, 'call'); line(s, 'x08', t08, j); j.nod(t08 + 0.1, { times: 1, amp: 8 }); line(s, 'x09', t09, boss, 'call'); boss.nod(t09 + 0.3, { times: 1, amp: 5 });
      line(s, 'x10', t10, j); j.feel(t10 - 0.1, 'neutral', 1, 0.2);
      // ---- kucing: naik dari sisi kasur, berhenti di depan kamera, natap bos, terus cabut
      const k = await s.prop('props/kucing_a', [0, -5, 0]), head = k.getObjectByName('head'), tail = k.getObjectByName('tail'), hq = head.quaternion.clone(), tq = tail.quaternion.clone(), E = new THREE.Euler(), Q = new THREE.Quaternion();
      const stops = [[cat, -0.46, 0], [cat + 0.6, 0.0, TABLE], [cat + 1.05, 0.14, TABLE + 0.032], [cat + 1.55, 0.3, TABLE + 0.032], [t12 - 0.2, 0.3, TABLE + 0.032], [t12 + 0.35, 0.47, TABLE + 0.032], [t12 + 0.85, 0.66, TABLE], [t12 + 1.4, 1.0, 0.0]]; // dari kiri, soalnya ekornya nekuk ke kanan badan dan kalau dibalik bakal nembus layar
      s.every((t) => {
        // Waktu layarnya disorot dari dekat, kucingnya persis di depan lensa, jadi disingkirin. Di petak Jaya dia tetap ada.
        k.visible = t > cat - 0.05 && t < t12 + 1.45 && !atScreen(s.camera.position); let i = stops.findIndex((x) => t < x[0]); if (i < 1) i = i < 0 ? stops.length - 1 : 1;
        const [t0, x0, y0] = stops[i - 1], [t1, x1, y1] = stops[i], still = Math.abs(x1 - x0) < 0.01, u = still ? 0 : smooth(t, t1 - 0.42, 0.42), hop = still ? 0 : Math.sin(Math.PI * u);
        k.position.set(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + hop * (0.05 + Math.abs(y1 - y0) * 0.25), 1.08);
        const face = smooth(t, cat + 1.45, 0.4) * (1 - smooth(t, t12 - 0.5, 0.4)); k.rotation.set(0, (78 - 78 * face) * D, 0); k.rotateX(-hop * 0.16 * Math.sign(0.5 - u));
        k.scale.set(1 - hop * 0.03, 1 + hop * 0.05, 1 - hop * 0.03);
        head.quaternion.copy(hq).multiply(Q.setFromEuler(E.set(0.05 * Math.sin(t * 1.7), 0.12 * Math.sin(t * 0.9) * face, face * 0.24 * smooth(t, stare + 0.6, 0.5), 'YXZ'))); tail.quaternion.copy(tq).multiply(Q.setFromEuler(E.set(0, 0.25 * Math.sin(t * 3.1), 0)));
      });
      const catAt = (t) => [k.position.x, 0.95, 1.08];
      sound(s, 'cat_meow', stare + 0.35, 0.8);
      j.look(cat + 0.5, catAt, { head: 0.7, chest: 0 }); j.feel(cat + 0.6, 'surprised', 0.8, 0.15); j.feel(stare + 0.2, 'scared', 0.8, 0.3);
      sup.feel(cat + 1.7, 'surprised', 0.5, 0.2); boss.feel(cat + 1.9, 'surprised', 0.35, 0.3); line(s, 'x11', t11, sup, 'call'); sup.feel(t11 + 0.5, 'worried', 0.6, 0.3);
      j.look(t12 - 0.3, SCREEN, { head: 0.34, chest: 0 }); j.look(t12 + 0.45, catAt, { head: 0.6, chest: 0 }); j.look(t12 + 1.15, SCREEN, { head: 0.34, chest: 0 }); line(s, 'x12', t12, j); j.feel(t12 + 1.2, 'shy', 1, 0.3); j.nod(t12 + 2.0, { times: 2, amp: 5 });
      boss.feel(t12 + 1.5, 'flat', 1, 0.3); sup.feel(t12 + 1.5, 'flat', 1, 0.3); line(s, 'x26', t26, boss, 'call'); boss.nod(t26 + 0.3, { times: 1, amp: 5, period: 0.8 });
      // ---- laporannya: sekali ini dia beneran siap, makanya kendalanya kudu dipotong
      j.feel(t26 + 0.9, 'neutral', 1, 0.3); j.feel(t27 - 0.1, 'smug', 0.9, 0.3); line(s, 'x27', t27, j); j.nod(t27 + 1.7, { times: 1, amp: 6 }); line(s, 'x28', t28, j);
      boss.feel(t27 + 1.8, 'warm', 0.8, 0.4); sup.feel(t27 + 1.7, 'happy', 0.6, 0.4); sup.nod(t28 + 0.5, { times: 2, amp: 7 }); boss.nod(t28 + 0.9, { times: 2, amp: 7 });
      line(s, 'x29', t29, boss, 'call'); boss.nod(t29 + 0.4, { times: 1, amp: 7 }); sup.nod(t29 + 0.6, { times: 1, amp: 6 }); j.feel(t29 + 0.5, 'happy', 0.8, 0.3);
      line(s, 'x30', t30, j); j.feel(t30 - 0.1, 'neutral', 1, 0.3);
      // ---- teriakan dari bawah
      line(s, 'x13', t13, null, 'down'); j.feel(t13 + 0.12, 'scared', 1, 0.12); j.look(t13 + 0.5, OVER_SHOULDER, { head: 0.8, chest: 0.25 }); j.look(t13 + 1.75, SCREEN, { head: 0.34, chest: 0 }); j.feel(t13 + 1.8, 'shy', 0.8, 0.3);
      for (const q of [boss, sup]) q.feel(t13 + 0.35, 'surprised', 0.7, 0.2); line(s, 'x14', t14, boss, 'call'); boss.feel(t14, 'worried', 0.5, 0.3); sup.feel(t14, 'worried', 0.4, 0.3);
      line(s, 'x15', t15, j); j.look(t15 + 0.3, [0.75, 0.9, 1.3], { head: 0.4, chest: 0 }); j.look(t15 + 1.0, SCREEN, { head: 0.34, chest: 0 }); j.feel(t15 + 1.1, 'smug', 0.9, 0.3); j.nod(t15 + 1.6, { times: 2, amp: 5 });
      boss.feel(t15 + 1.5, 'neutral', 1, 0.4);
      // ---- bagian operasionalnya datang sendiri
      sound(s, 'footsteps_up', enter - 1.5, 0.6); sound(s, 'door_open', enter, 0.7);
      const spot = [-0.36, 1.0], tIn = e.walk(enter + 0.25, [[0.86, -1.1], [0.1, -0.3], [-0.3, 0.3], spot], { clip: 'walk_brisk', speed: 1.25, face: 62 * D, easeIn: 0.3, easeOut: 0.6 });
      e.look(-1, j); e.feel(-1, 'annoyed', 0.7, 0); e.look(t16 - 1.2, SCREEN, { head: 0.8 }); e.feel(t16 - 1.1, 'surprised', 0.5, 0.2);
      e.feel(t16 - 0.35, 'nosy', 1, 0.6); line(s, 'x16', t16, e); e.look(t16 + 0.5, [LX, 0.86, 1.5], { head: 0.8, chest: 0.3 });
      j.feel(enter + 0.5, 'scared', 0.9, 0.2); j.look(enter + 0.6, OVER_SHOULDER, { head: 0.8, chest: 0.2 }); j.look(t16 - 1.0, e, { head: 0.8, chest: 0.2 }); j.look(t16 + 0.9, SCREEN, { head: 0.6, chest: 0 }); j.look(t16 + 2.4, e, { head: 0.6, chest: 0 }); j.feel(t16 + 1.9, 'surprised', 1, 0.15); j.feel(t16 + 3.9, 'sad', 1, 0.2); j.look(t16 + 4.2, [LX, 0.6, 1.05], { head: 0.25, chest: 0 });
      for (const [q, dt] of [[boss, 0], [sup, 0.25]]) { q.feel(t16 + 0.2 + dt, 'surprised', 0.8, 0.15); q.feel(t16 + 2.6 + dt, 'worried', 0.7, 0.3); }
      sup.look(t16 + len('x16') + 0.5, [-0.7, 1.1, 2.7], { head: 0.6, chest: 0 }); sup.look(t17 + 0.8, [-0.2, 1.0, 2.62], { head: 0.7, chest: 0 }); boss.feel(t17 - 0.6, 'shy', 0.9, 0.3);
      line(s, 'x17', t17, boss, 'call'); e.feel(t18 - 0.2, 'nosy_soft', 1, 0.3); e.look(t18 - 0.3, [LX, 0.78, 1.38], { head: 0.8, chest: 0.3 }); line(s, 'x18', t18, e); e.nod(t18 + 0.3, { times: 2, amp: 7 }); e.nod(t18 + 1.9, { times: 1, amp: 9 }); boss.nod(t18 + 2.0, { times: 1, amp: 8, period: 0.7 });
      e.feel(leave - 0.1, 'happy', 0.8, 0.5); e.walk(leave - 0.25, [[-0.15, 0.1], [0.4, -0.65], [0.86, -1.2], [0.9, -2.3]], { clip: 'walk_brisk', speed: 1.55, easeIn: 0.25 }); e.look(leave, null);
      j.look(leave + 0.5, SCREEN, { head: 0.34, chest: 0 }); j.feel(leave + 0.3, 'shy', 0.9, 0.4); j.feel(leave + 1.6, 'worried', 0.9, 0.3); // nggak berani nengok, pura-pura nggak ada apa-apa
      // ---- vonis, berdiri, sarung
      boss.feel(t19 - 0.3, 'flat', 0.8, 0.3); line(s, 'x19', t19, boss, 'call'); boss.nod(t19 + 2.4, { times: 1, amp: 6 }); sup.look(t19, [-0.2, 1.0, 2.62], { head: 0.7, chest: 0 });
      line(s, 'x20', t20, j); j.feel(up - 0.15, 'neutral', 1, 0.12);
      j.moves.push({ kind: 'stand', at: up, x: LX, z: 0.79, y: 0, ry: 0, settle: 0.45, prev: j.rootAt(up) }); j.lifts.push({ at: up, to: 0, fade: 0.45 }); j.play(up, 'stand_up', { fade: 0.12, speed: 1.9, then: 'idle' });
      j.look(up + 0.1, [LX, 0.8, 1.3], { head: 0.7, chest: 0 });
      sup.look(t21 - 0.6, [-0.2, 0.72, 2.62], { head: 0.8, chest: 0 }); sup.feel(t21 - 0.5, 'worried', 0.8, 0.3); line(s, 'x21', t21, sup, 'call'); sup.look(t21 + 1.7, [-0.2, 1.0, 2.62], { head: 0.7, chest: 0 }); sup.look(t21 + 2.4, [-0.2, 0.7, 2.62], { head: 0.8, chest: 0 }); boss.look(t21 + 2.8, [5.42, 0.72, -2.86], { head: 0.8, chest: 0 }); boss.feel(t21 + 2.9, 'surprised', 0.6, 0.3);
      j.feel(realize - 0.1, 'flat', 1, 0.15); j.look(realize, [LX, 0.3, 1.0], { head: 1, chest: 0.1 }); j.look(realize + 1.15, [LX, 0.78, 1.3], { head: 0.7, chest: 0 }); j.feel(realize + 1.2, 'shy', 1, 0.4);
      const seated = j.sit(down, seat(BACK), { floor: 0 }); j.look(seated, SCREEN, { head: 0.34, chest: 0 });
      boss.look(t22 - 0.3, [5.42, 1.02, -2.86], { head: 0.7, chest: 0 }); sup.look(t22 - 0.3, [-0.2, 1.0, 2.62], { head: 0.7, chest: 0 }); boss.feel(t22, 'flat', 1, 0.3);
      line(s, 'x22', t22, j); j.nod(t22 + 1.3, { times: 1, amp: 13, period: 0.9 }); boss.nod(t22 + 1.9, { times: 1, amp: 7, period: 0.8 });
      sound(s, 'call_leave', out, 0.8); j.feel(out + 0.3, 'reach', 1, 0.6);
      j.pin('hand_R', out + 1.0, shut + 1.15, (t) => { const a = 104 * D * open(t) + 4 * D; return [LX - 0.02, TABLE + 0.04 + 0.22 * Math.sin(a), 1.235 - 0.215 * Math.cos(a)]; }, { fade: 0.4 });
      sound(s, 'laptop_close', shut + 0.5, 0.9); j.look(shut + 0.7, [LX, 0.5, 1.1], { head: 0.8, chest: 0 }); j.feel(shut + 0.8, 'slump', 1, 0.6);

      // ---- isi layar
      const talk = { boss: ['x07', 'x09', 'x26', 'x29', 'x14', 'x17', 'x19'], sup: ['x11', 'x21'], me: ['x08', 'x10', 'x12', 'x27', 'x28', 'x30', 'x15', 'x16', 'x18', 'x20', 'x22'] }, when = { x07: t07, x08: t08, x09: t09, x10: t10, x11: t11, x12: t12, x26: t26, x27: t27, x28: t28, x29: t29, x30: t30, x14: t14, x15: t15, x16: t16, x17: t17, x18: t18, x19: t19, x20: t20, x21: t21, x22: t22 };
      const live = (who, t) => Math.max(...talk[who].map((id) => during(t, when[id], when[id] + len(id))));
      const big = (t) => Math.max(during(t, cat + 1.2, t11 - 0.1), during(t, t16 - 0.4, t17 - 0.5)), stood = (t) => smooth(t, up, 0.3) * (1 - smooth(t, down + 0.3, 0.9));
      const share = (t) => smooth(t, t27 + 0.6, 0.45) * (1 - smooth(t, t28 + len('x28'), 0.35));
      const paint = (t, _, f) => {
        const B = big(t), P = (k0, name, feed, fy, tiny) => { const v = live(k0, t); return { feed, name, live: v, fy, tiny, w: 1 - (k0 === 'me' ? 0.2 * stood(t) : 0) + 0.55 * (k0 === 'me' ? Math.max(B, v * (1 - stood(t))) : v * (1 - B)) }; };
        screen.grid(t, [P('boss', 'Pak Bos', f[0], 0.3, 0.4), P('sup', 'Atasan', f[1], 0.12, 0.5), P('me', 'Jaya', f[2], 0.2 + 0.8 * stood(t), 0.4)], { share: share(t), grow: t - t27 - 1.0, fresh: t - t28 - 0.85, clock: t < t26 ? '09.00' : t < t13 ? '09.02' : t < t19 ? '09.04' : '09.07', join: t - 0.5, end: t - out });
      };
      const call = { feeds: [bossCam, supCam, webcam], paint, aperture: 0, lead: null, wallFocus: [LX, 0.72, 1.2] };
      // Kamera tegak lurus layar. wide: lebar yang kelihatan (meter), dx: geser ke petak yang ngomong (kiri layar = +x).
      const shot = (wide, dx = 0, push = 0.94) => { const c = [LX + dx, 0.715, 1.262], d = (wide / 2) / (0.5625 * 18 / 35), at = (k) => [c[0] - dx * 0.35, c[1] + d * k * 0.38, c[2] - d * k * 0.925]; return { ...call, eye: at(1), to: at(push), target: [c[0], c[1] - (wide < 0.25 ? 0.2 : 0.13) * wide, c[2]], mm: 35 }; };
      const near = shot(0.305), onBoss = shot(0.19, 0.058), onSup = shot(0.2, 0), onMe = shot(0.2, -0.055);
      const front = { eye: [0.62, 1.14, 2.0], to: [0.59, 1.13, 1.93], target: [0.31, 0.96, 0.6], mm: 29, lead: 'jaya', hide: FRONT }, close = { eye: [0.72, 1.1, 1.8], to: [0.69, 1.09, 1.73], target: [0.3, 1.03, 0.7], mm: 33, lead: 'jaya', hide: FRONT };
      const fromLeft = { ...front, eye: [0.02, 1.14, 2.0], to: [0.04, 1.13, 1.93], target: [0.38, 0.96, 0.6] }, onSlide = shot(0.3, 0, 0.97);
      const over = { ...call, eye: [1.02, 1.3, 0.3], to: [0.98, 1.27, 0.36], target: [0.42, 0.84, 1.1], mm: 31, lead: 'jaya' };
      const two = { eye: [0.42, 1.1, 2.1], to: [0.38, 1.1, 2.0], target: [-0.08, 0.95, 0.7], mm: 24, lead: 'endang', hide: FRONT };
      const toDoor = { eye: [0.94, 1.25, 2.1], to: [0.93, 1.24, 2.02], target: [0.53, 0.97, 0.3], mm: 24 }; // pintunya kelihatan di belakang pundak kanan
      const nosyFeeds = [bossCam, supCam, nosyCam];
      const cuts = [
        [0, { ...over, labelAt: 'top', label: ['09.00'] }], [1.75, near], [t07 + 0.55, onBoss], [t08 - 0.15, close], [t09 - 0.15, onBoss], [t10 - 0.15, front],
        [stare - 0.35, onMe], [t11 + 0.15, near], [t12 - 0.15, fromLeft], [t12 + len('x12') + 0.15, onBoss], [t27 - 0.2, close], [t27 + 1.15, onSlide], [t29 + 0.05, onBoss], [t30 - 0.15, fromLeft], [t13 - 0.03, close], [t14 - 0.2, onBoss], [t15 - 0.15, close], [enter - 0.15, { ...front, ...toDoor }],
        [t16 - 0.9, two], [t16 + LINES.x16.subs[1].at - 0.1, { ...near, feeds: nosyFeeds }], [t16 + LINES.x16.subs[2].at - 0.1, two], [t16 + len('x16') + 0.2, { ...near, feeds: nosyFeeds }], [t17 - 0.1, { ...onBoss, feeds: nosyFeeds }], [t18 - 0.15, two], [leave + 1.05, { ...front, ...toDoor }],
        [t19 - 0.2, onBoss], [t20 - 0.1, { ...front, eye: [0.75, 1.1, 2.35], to: [0.75, 1.1, 2.3], target: [0.33, 1.02, 0.7] }], [t21 - 0.5, onMe], [t21 + 1.2, onSup], [realize + 0.1, { eye: [0.72, 1.0, 2.35], to: [0.7, 1.0, 2.28], target: [0.33, 0.86, 0.7], mm: 27, lead: 'jaya', hide: FRONT }], [down - 0.45, near], [t22 - 0.3, close], [t22 + len('x22') + 0.15, near], [out + 0.75, { ...front, eye: [0.85, 1.12, 1.95], to: [0.8, 1.1, 1.9] }], [end],
      ];
      return cuts.slice(0, -1).map(([at, c], i) => ({ ...c, dur: cuts[i + 1][0] - at }));
    },
  },
  // 4. Laporan ke tetangga.
  {
    id: 'after', world: 'room', mood: 'kamar_siang', patch: { exposure: 1.0 },
    async build(s) {
      const j = await s.actor(JAYA, { as: 'jaya', persona: 'jaya' }), u = await s.actor('ucup', { x: 0.84, z: -1.95, y: 0, ry: -8 * D, clip: 'idle', emotion: 'neutral' }); barefoot(j); barefoot(u);
      await laptop(s, () => 0); await stool(s, () => 0.5); corridor(s, () => 1); u.attach(towel(), 'hand_L', { level: true, pos: [0, -0.01, 0] });
      j.sit(-1, { pos: [LX, 0.34, 0.5], ry: 158 * D }, { snap: true, clip: 'sit_idle', floor: 0 }); j.feel(-1, 'slump', 1, 0); j.look(-1, [0.35, 0.1, -0.5], { head: 0.22, chest: 0 });
      const a = 1.5, b = a + len('x23') + 0.6, c = b + len('x24') + 0.75, end = c + len('x25') + 1.9;
      u.look(-1, j); line(s, 'x23', a, u); u.feel(a, 'happy', 0.6, 0.3); j.look(a + 0.6, u, { head: 0.6, chest: 0 }); line(s, 'x24', b, j); j.feel(b + 1.1, 'flat', 1, 0.3); u.feel(b + 2.0, 'surprised', 0.6, 0.2);
      line(s, 'x25', c, null, 'down'); for (const q of [j, u]) q.feel(c + 0.12, 'surprised', 0.9, 0.12); j.look(c + 0.5, [0.9, 0.3, -1.7], { head: 0.6 }); u.look(c + 0.45, [1.9, 0.3, -2.4], { head: 0.7 }); u.look(c + 1.2, j); u.feel(c + 1.2, 'smug', 1, 0.3); j.feel(c + 1.15, { blink_L: 1, blink_R: 1, sad: 0.4 }, 1, 0.3);
      return [
        { dur: a - 0.25, eye: [0.86, 1.1, -1.12], to: [0.83, 1.1, -1.05], target: [0.33, 0.98, 0.45], mm: 25, lead: 'jaya', labelAt: 'top', label: ['10.30'], patch: DOORSIDE },
        { dur: b - 0.15 - a + 0.25, eye: [0.17, 1.24, -0.70], to: [0.19, 1.24, -0.76], target: eye(u, -0.12), mm: 28, wallFocus: [0.84, 1, -1.2], patch: DOORSIDE, lead: 'ucup' },
        { dur: c + 1.55 - b + 0.15, eye: [-0.02, 1.1, -0.88], to: [0.0, 1.1, -0.78], target: [0.33, 0.98, 0.45], mm: 28, lead: 'jaya', patch: DOORSIDE },
        { dur: end - c - 1.55, eye: [0.18, 1.24, -0.74], to: [0.20, 1.24, -0.82], target: eye(u, -0.12), mm: 28, wallFocus: [0.84, 1, -1.2], patch: DOORSIDE, lead: 'ucup' },
      ];
    },
  },
  // 5. Bagian angkat-angkat.
  {
    id: 'gallon', world: 'city', mood: 'pagi', patch: { sun: { az: 34, el: 32 } }, sunCut: { at: [4, 0, -0.4], reach: 2.1 },
    async build(s) {
      const j = await s.actor(JAYA, { as: 'jaya', persona: 'jaya', emotion: 'heave', ry: Math.PI / 2 });
      j.walk(-3, [[8.5, 0.1]], { from: [2.2, 0.1], clip: 'carry_walk', speed: 0.42, through: true });
      // Galonnya dipeluk di depan perut: dua telapak nahan dari samping bawah, badannya agak rebah ke belakang.
      const g = await s.prop('props/galon', [0, 0, 0]), F = new THREE.Vector3(1, 0, 0), S = new THREE.Vector3(0, 0, 1), U = new THREE.Vector3(0, 1, 0); g.rotation.set(0, Math.PI / 2, 0);
      const at = (t) => { const p = j.rootAt(t).p; return new THREE.Vector3(p[0] + 0.275, 0.475 + 0.008 * Math.sin(t * 6.1), p[2] + 0.006 * Math.sin(t * 3.05)); };
      s.every((t) => { g.position.copy(at(t)); });
      for (const [limb, sd] of [['hand_R', 1], ['hand_L', -1]]) { // jalan ke +X, jadi kanannya di +Z
        const z = F.clone().multiplyScalar(0.86).addScaledVector(S, -sd * 0.34).addScaledVector(U, -0.38).normalize(), y = U.clone().addScaledVector(z, -U.dot(z)).normalize();
        const q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(new THREE.Vector3().crossVectors(y, z), y, z));
        j.pin(limb, -5, 1e3, (t) => at(t).addScaledVector(S, sd * 0.142).addScaledVector(F, 0.0).addScaledVector(U, 0.13), { quat: q });
      }
      j.look(-1, [20, 1.0, 0.1]);
      const X = (t) => j.rootAt(t).p[0];
      return [{ dur: 5.6, eye: (t) => [X(t) + 2.0 - 0.03 * t, 0.98, 0.86], target: (t) => [X(t) + 0.03, 1.05, 0.06], mm: 26, lead: 'jaya', focus: eye(j), title: 1.5, aperture: 0 }];
    },
  },
];
