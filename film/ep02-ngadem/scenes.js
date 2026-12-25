// scenes.js: naskah episode 2, "Ngadem". Panjang tiap potongan mengikuti rekaman dialognya.
import * as THREE from 'three';

export const LINES = await (await fetch('voice/lines.json')).json();
const D = Math.PI / 180, len = (id) => LINES[id].dur;
const eye = (a, dy = 0) => (t) => { const p = a.eyePoint(t); return [p[0], p[1] + dy, p[2]]; };
/** Ucapkan satu baris. Tanpa tokoh berarti suara dari luar layar. Mengembalikan detik selesai. */
const line = (s, id, at, actor = null, fx = null) => {
  (s.lines ??= []).push({ id, at, fx });
  const { dur, env, visemes } = LINES[id];
  if (actor) actor.say(at, { dur, env, visemes });
  return at + dur;
};
const sound = (s, name, at, gain = 1) => (s.sounds ??= []).push({ name, at, gain });
const barefoot = (a) => a.group.traverse((n) => { if (n.isMesh && /^cloth_(7a5236|ink)$/.test(n.material.name)) n.visible = false; });
const BLISS = { blink_L: 1, blink_R: 1, smile: 0.6 }, SHUT = { blink_L: 1, blink_R: 1, smile: 0.3 };
const COOLER = ['chiller_1', 'chiller_2', 'chiller_3', 'cooler_sign', 'wall_n', 'water_stack'];
const COOL = { sun: { az: 150, el: 40, power: 1.2 }, fill: { color: '#DDF0F2', power: 0.5, fromCamera: true }, exposure: 1.02 };
// Atap: kursi dan embernya ditaruh sendiri supaya kakinya pas masuk ember.
const ROOF = 8.6, SEATS = { ucup: [-1.0, -7.3, 14], jaya: [-0.05, -7.3, -14] };

export const SCENES = [
  // 1. Kipasnya nyala, tapi nggak nolong.
  {
    id: 'hot', world: 'room', mood: 'kamar_siang', patch: { exposure: 1.0 },
    async build(s) {
      const j = await s.actor('jaya', { emotion: 'tired' }); barefoot(j); j.show('prop_backpack', false);
      for (const n of ['stool', 'laptop', 'desk_clutter', 'phone']) s.node(n, false);
      j.sit(-1, { pos: [0.12, 0.03, -0.35], ry: 25 * D }, { snap: true, clip: 'sit_floor', floor: 0.02 });
      j.feel(-1, 'tired', 1, 0); j.look(-1, [0.6, 0.5, 1.2], { head: 0.6 });
      const t = line(s, 'u01', 1.5, j); j.feel(1.4, 'sad', 0.6, 0.3); j.look(1.5, [0.3, 2.2, 0.9], { head: 0.8 });
      const p = t + 0.75, q = p + len('u14') + 0.75, r = q + len('u15') + 0.7;
      j.look(t + 0.3, [1.18, 0.8, 0.38], { head: 0.8 }); j.feel(p - 0.2, 'annoyed', 0.9, 0.3); line(s, 'u14', p, j); // kipasnya disalahin
      j.feel(q - 0.35, 'smug', 1, 0.3); j.look(q - 0.4, [1.7, 1.25, 0.35], { head: 0.6 }); line(s, 'u15', q, j);
      sound(s, 'fan_creak', 0, 0.7);
      return [
        { dur: 1.35, eye: [0.75, 0.95, 1.25], to: [0.68, 0.95, 1.15], target: [0.1, 0.62, -0.35], mm: 24, lead: 'jaya', labelAt: 'top', label: ['Jam 1 siang'], hide: ['wall_s', 'curtain', 'table'] },
        { dur: t + 0.3 - 1.35, eye: [0.62, 0.9, 0.62], to: [0.55, 0.88, 0.52], target: eye(j, -0.1), mm: 29, lead: 'jaya', hide: ['wall_s', 'curtain', 'table'] },
        { dur: q - 0.4 - t - 0.3, eye: [0.75, 0.95, 2.05], to: [0.73, 0.94, 1.93], target: [0.62, 0.72, -0.1], mm: 24, lead: 'jaya', hide: ['wall_s', 'curtain', 'table'] },
        { dur: r - q + 0.4, eye: [0.82, 0.92, 0.62], to: [0.79, 0.9, 0.55], target: eye(j, -0.1), mm: 25, lead: 'jaya', hide: ['wall_s', 'curtain', 'table'] },
      ];
    },
  },
  // 2. Dua orang asing, satu kulkas.
  {
    id: 'mart', world: 'mart', mood: 'kantor', patch: COOL,
    async build(s) {
      const A = s.mark('stand_cooler_a').pos, B = s.mark('stand_cooler_b').pos, K = s.mark('cashier');
      const j = await s.actor('jaya', { x: A[0], z: A[2], ry: Math.PI, clip: 'idle' }), u = await s.actor('ucup', { x: B[0] + 0.08, z: B[2], ry: Math.PI, clip: 'idle_hips' });
      const k = await s.actor('npc_kasir', { as: 'cashier', x: K.pos[0], z: K.pos[2], ry: -90 * D, clip: 'idle_hips', emotion: 'flat' });
      j.show('prop_backpack', false);
      const wide = 2.3, a = wide + 0.7, b = a + len('u02') + 0.35, c = b + len('u03') + 0.45, d = c + len('u04') + 0.9, e = d + len('u05') + 0.9, f = e + 1.7,
        g = f + 1.75, h = g + len('u16') + 0.75, i = h + len('u17') + 0.4, l = i + len('u18') + 0.55, end = l + len('u19') + 1.2;
      const ahead = (x) => [x, 0.95, -1.7];
      sound(s, 'door_chime', 0.05, 0.5);
      for (const [q, x] of [[j, A[0]], [u, B[0]]]) { q.look(-1, ahead(x)); q.feel(-1, BLISS, 1, 0); }
      u.look(a - 0.45, j, { head: 0.8 }); u.feel(a - 0.5, 'smug', 0.7, 0.2); line(s, 'u02', a, u);
      j.feel(a + 0.5, 'surprised', 0.5, 0.15); j.look(b - 0.35, u, { head: 0.8 }); j.feel(b - 0.2, 'flat', 1, 0.2); line(s, 'u03', b, j);
      j.look(c - 0.2, ahead(A[0])); u.look(c + 0.1, ahead(B[0])); u.feel(c, 'smug', 1, 0.3); line(s, 'u04', c, u); u.feel(c + len('u04'), BLISS, 1, 0.4);
      j.look(c + len('u04') - 0.3, u, { head: 0.7 }); j.feel(c + 0.6, 'flat', 1, 0.3); j.look(d - 0.25, ahead(A[0])); line(s, 'u05', d, j); j.feel(d + len('u05'), BLISS, 1, 0.5);
      sound(s, 'ahem', e + 0.35, 0.8); k.look(-1, [A[0] + 0.4, 1, A[2]]); k.feel(e - 0.2, 'annoyed', 1, 0.3); k.nod(e + 0.4, { times: 1, amp: 5 });
      for (const q of [j, u]) { q.feel(f + 0.1, 'surprised', 0.7, 0.12); q.look(f + 0.15, k, { head: 0.9, chest: 0.2 }); q.feel(f + 0.8, 'shy', 1, 0.3); }
      // Balik badan, bisik-bisik sambil pura-pura milih. Di sini belanjaannya kebeli.
      for (const [q, x] of [[j, A[0]], [u, B[0]]]) q.look(g - 0.4, ahead(x));
      u.feel(g - 0.2, 'worried', 0.7, 0.2); line(s, 'u16', g, u); j.nod(g + len('u16') + 0.1, { times: 1, amp: 6 });
      u.look(h - 0.3, j, { head: 0.7 }); u.feel(h - 0.2, 'neutral', 1, 0.3); line(s, 'u17', h, u);
      j.feel(i - 0.2, 'shy', 1, 0.2); line(s, 'u18', i, j); j.look(i + 1.6, u, { head: 0.6 });
      u.feel(l - 0.3, 'surprised', 0.8, 0.15); line(s, 'u19', l, u); u.feel(l + 1.7, 'smug', 1, 0.3); u.look(l + 2.0, ahead(B[0])); u.look(l + 3.3, j, { head: 0.7 });
      j.feel(l + 0.7, 'flat', 1, 0.2); j.feel(l + len('u19') + 0.1, 'happy', 0.8, 0.3); j.nod(l + len('u19') + 0.2, { times: 2, amp: 6 });
      const fromCooler = { hide: COOLER, lead: 'jaya', focus: [(A[0] + B[0]) / 2, 1, A[2]] };
      return [
        { dur: wide, eye: [0.55, 1.25, 1.75], to: [0.35, 1.22, 1.35], target: [-0.7, 0.98, -0.8], mm: 26, lead: 'jaya', hide: ['wall_s', 'basket_stack'], labelAt: 'top', label: ['Serba Dekat', 'Cuma lihat-lihat'] },
        { dur: b - 0.15 - wide, ...fromCooler, eye: [-0.78, 1.02, -2.75], to: [-0.78, 1.02, -2.68], target: [-0.78, 0.98, A[2]], mm: 25 },
        { dur: c - b + 0.05, ...fromCooler, eye: [-0.9, 1.05, -1.95], target: eye(j, -0.12), mm: 27 },
        { dur: d - 0.45 - c + 0.1, ...fromCooler, lead: 'ucup', eye: [-0.68, 1.08, -1.95], target: eye(u, -0.12), mm: 27 },
        { dur: e - d + 0.35, ...fromCooler, eye: [-0.78, 1.02, -2.68], to: [-0.78, 1.02, -2.58], target: [-0.78, 0.98, A[2]], mm: 25 },
        { dur: f - e, eye: [0.5, 1.15, 0.2], to: [0.62, 1.13, 0.22], target: eye(k, -0.12), mm: 29, lead: 'cashier' },
        { dur: i - 0.15 - f, ...fromCooler, eye: [-0.78, 1.02, -2.62], to: [-0.78, 1.02, -2.5], target: [-0.78, 0.98, A[2]], mm: 25 },
        { dur: l - 0.2 - i + 0.15, ...fromCooler, eye: [-0.9, 1.05, -1.95], target: eye(j, -0.12), mm: 27 },
        { dur: 2.05, ...fromCooler, lead: 'ucup', eye: [-0.68, 1.08, -1.95], target: eye(u, -0.12), mm: 27 },
        { dur: end - l - 1.85, ...fromCooler, eye: [-0.78, 1.02, -2.6], to: [-0.78, 1.02, -2.5], target: [-0.78, 0.98, A[2]], mm: 25 },
      ];
    },
  },
  // 3. Pulangnya searah. Terus searah. Kok searah.
  {
    id: 'alley', world: 'city', mood: 'siang', sunCut: { at: [3, 0, -0.4], reach: 2.1 }, patch: { sun: { az: 34, el: 34 } },
    async build(s) {
      const GX = 4.75, face = { emotion: 'neutral', ry: Math.PI / 2 }, j = await s.actor('jaya', { ...face, z: 0.42 }), u = await s.actor('ucup', { ...face, z: -0.42 }); j.show('prop_backpack', false);
      // Mulainya jauh sebelum adegan dibuka, jadi pas gambarnya muncul mereka udah jalan. Irama kaki dan
      // waktu berhentinya sengaja beda: kalau sama persis, dua-duanya kelihatan kesandung bareng.
      const go = (a, z, x, t0, sp, until) => a.walk(t0, [[GX + x, z]], { clip: 'walk', speed: sp, from: [GX + x - sp * (until - t0 - 0.9), z], easeIn: 0.6, easeOut: 1.2 });
      const tu = go(u, -0.42, 0.2, -2.0, 0.86, 7.5), tj = go(j, 0.42, -0.5, -2.35, 0.84, 8.2), stop = tj;
      await s.hold(u, 'plastik_belanja');
      j.look(-1, [20, 1, 0.3]); u.look(-1, [20, 1, -0.4]);
      j.look(0.9, u, { head: 0.6, chest: 0 }); j.look(1.6, [20, 1, 0.3]); u.look(1.5, j, { head: 0.6, chest: 0 }); u.look(2.1, [20, 1, -0.4]); j.feel(1.5, 'worried', 0.6, 0.3); u.feel(2.0, 'worried', 0.6, 0.3);
      const v = 2.6, w = v + len('u20') + 0.35; // sambil jalan, saling curiga
      j.look(v - 0.25, u, { head: 0.7, chest: 0 }); j.feel(v - 0.2, 'annoyed', 0.7, 0.2); line(s, 'u20', v, j);
      u.look(w - 0.3, j, { head: 0.7, chest: 0 }); u.feel(w - 0.25, 'surprised', 0.9, 0.2); line(s, 'u21', w, u);
      j.look(w + len('u21') + 0.1, [20, 1, 0.3]); u.look(w + len('u21') + 0.25, [20, 1, -0.4]);
      const a = stop + 0.55, b = a + len('u06') + 0.35, c = b + len('u07') + 0.3, d = c + len('u08') + 0.55, g = d + len('u09') + 1.25, h = g + len('u22') + 0.35, end = h + len('u23') + 1.0;
      j.turn(stop + 0.02, u); u.turn(tu + 0.15, j); j.look(stop - 0.1, u); u.look(tu, j);
      j.feel(stop, 'surprised', 0.7, 0.2); line(s, 'u06', a, j);
      u.feel(b - 0.2, 'smug', 0.8, 0.3); line(s, 'u07', b, u); u.nod(b + 0.2, { times: 1 });
      j.feel(c - 0.2, 'surprised', 1, 0.15); line(s, 'u08', c, j);
      u.feel(c + 0.5, 'surprised', 0.8, 0.2); line(s, 'u09', d, u); u.feel(d + 0.4, 'laugh', 0.8, 0.4); u.nod(d + 1.9, { times: 2 }); // tangan kanannya megang belanjaan, jadi nggak usah nunjuk
      j.feel(d + 1.6, 'shy', 1, 0.4); j.look(d + len('u09') + 0.1, [GX + 1.2, 0.5, 0.9], { head: 0.5 }); j.nod(d + len('u09') + 0.2, { times: 1, amp: 6 });// ketahuan, buang muka
      j.look(g + 0.25, u); j.feel(g + 0.1, 'happy', 0.9, 0.4); line(s, 'u22', g, j); u.feel(g - 0.4, 'happy', 0.8, 0.4);
      line(s, 'u23', h, u); u.nod(h + 0.9, { times: 1 }); j.nod(h + len('u23') + 0.1, { times: 1 });
      const mid = (t) => (j.rootAt(t).p[0] + u.rootAt(t).p[0]) / 2;
      return [
        // Kameranya mundur bareng mereka, jaraknya cuma merapat pelan.
        { dur: stop - 0.1, eye: (t) => [mid(t) + 2.75 - 0.06 * t, 1.05, 0.0], target: (t) => [mid(t), 0.86, -0.12], mm: 25, lead: 'jaya', focus: eye(j) },
        { dur: b - 0.1 - stop + 0.1, eye: [GX + 0.95, 1.1, 0.62], to: [GX + 0.9, 1.1, 0.6], target: eye(j, -0.12), mm: 27, lead: 'jaya' },
        { dur: c - b + 0.05, eye: [GX + 0.3, 1.15, 1.1], to: [GX + 0.3, 1.15, 1.03], target: eye(u, -0.12), mm: 27, lead: 'ucup', labelAt: 'top', label: ['Ucup', 'Kamar tujuh'] },
        { dur: d - c - 0.1, eye: [GX + 0.85, 1.08, 0.58], target: eye(j, -0.1), mm: 31, lead: 'jaya' },
        { dur: len('u09') - 0.4, eye: [GX + 0.25, 1.13, 1.0], to: [GX + 0.25, 1.13, 0.9], target: eye(u, -0.1), mm: 29, lead: 'ucup' },
        { dur: h - 0.15 - d - len('u09') + 0.5, eye: [GX + 0.78, 1.1, 0.12], to: [GX + 0.74, 1.1, 0.13], target: eye(j, -0.12), mm: 28, lead: 'jaya' },
        { dur: end - h + 0.15, eye: [GX + 0.3, 1.15, 1.1], to: [GX + 0.3, 1.15, 1.02], target: eye(u, -0.12), mm: 27, lead: 'ucup' },
      ];
    },
  },
  // 4. Pantai versi atap kos.
  {
    id: 'roof', world: 'city', mood: 'sore', patch: { sun: { az: 26, el: 24, color: '#FFD2A0', power: 3.7 } },
    async build(s) {
      const u = await s.actor('ucup', { emotion: 'happy' }), j = await s.actor('jaya', { emotion: 'neutral' }); j.show('prop_backpack', false); barefoot(j); barefoot(u);
      const water = new THREE.MeshStandardMaterial({ color: '#8CC4CC', roughness: 0.15 }); water.name = 'pool';
      for (const [k, a] of [['ucup', u], ['jaya', j]]) {
        const [x, z, deg] = SEATS[k], ry = deg * D, f = [Math.sin(ry), Math.cos(ry)];
        await s.prop('props/kursi_plastik', [x, ROOF, z], ry);
        const px = x + f[0] * 0.44, pz = z + f[1] * 0.44; const pail = await s.prop('props/ember', [px, ROOF, pz], ry + 1.2);
        pail.traverse((n) => { if (n.isMesh && /pink|water/.test(n.material.name)) n.visible = false; }); // gayungnya dikeluarin, kakinya yang masuk
        const w = new THREE.Mesh(new THREE.CircleGeometry(0.145, 28), water); w.rotation.x = -Math.PI / 2; w.position.set(px, ROOF + 0.19, pz); s.group.add(w);
        a.sit(-1, { pos: [x, ROOF + 0.34, z], ry }, { snap: true, clip: 'sit_idle', floor: ROOF + 0.04 });
        const side = [f[1] * 0.06, -f[0] * 0.06]; // kaki kiri tokoh ada di +X lokal
        a.pin('foot_L', -2, 1e3, [px + side[0], ROOF + 0.045, pz + side[1]]); a.pin('foot_R', -2, 1e3, [px - side[0], ROOF + 0.045, pz - side[1]]);
      }
      const m = 1.7, n = m + len('u24') + 0.4, a = n + len('u25') + 0.9, b = a + len('u10') + 1.5, c = b + len('u11') + 0.8, d = c + len('u12') + 1.1, e = d + len('u13') + 0.25, o = e + 1.45, y = o + len('u26') + 0.2, t1 = y + len('u27') + 0.45;
      const sky = [-0.5, 10.4, 6];
      sound(s, 'splash', 0.1, 0.5); sound(s, 'washing', a + len('u10') + 0.1, 0.55);
      j.look(-1, [-0.15, 8.8, -6.8], { head: 0.6 }); j.feel(-1, 'worried', 0.5, 0); j.look(m - 0.3, u); u.look(-1, [-0.8, 9.6, 2]); j.feel(m - 0.3, 'flat', 1, 0.3); line(s, 'u24', m, j);
      u.look(n - 0.25, j); u.feel(n - 0.2, 'smug', 1, 0.3); line(s, 'u25', n, u); j.look(n + 0.3, [-0.15, 8.8, -6.8], { head: 0.6 }); j.look(n + 1.7, u); j.feel(n + 2.6, 'neutral', 1, 0.4);
      line(s, 'u10', a, u);
      u.look(a + 0.9, sky); u.feel(a + 1.0, SHUT, 1, 0.4); const shut = a + len('u10') + 0.15; j.look(shut, sky); j.feel(shut, SHUT, 1, 0.4);
      j.feel(b - 0.3, BLISS, 1, 0.4); line(s, 'u11', b, j); line(s, 'u12', c, u); // tetap merem, datar
      j.feel(c + len('u12') + 0.15, 'flat', 1, 0.15); j.look(c + len('u12') + 0.35, u);
      line(s, 'u13', d, null, 'down');
      for (const q of [u, j]) { q.feel(d + 0.35, 'surprised', 1, 0.12); q.look(e + 0.15, (t) => { const p = q.rootAt(t); return [p.p[0] + Math.sin(p.yaw) * 0.45, ROOF + 0.15, p.p[2] + Math.cos(p.yaw) * 0.45]; }, { head: 0.7 }); }
      u.look(e + 0.95, j); j.look(e + 1.0, u); u.feel(e + 1.0, 'shy', 1, 0.3); j.feel(e + 1.1, 'worried', 1, 0.3);
      line(s, 'u26', o, u); j.feel(y - 0.2, 'annoyed', 0.8, 0.15); line(s, 'u27', y, j); u.feel(y + 0.6, 'smug', 0.8, 0.3); u.feel(t1 + 0.3, 'laugh', 1, 0.4); j.feel(t1 + 0.6, 'laugh', 0.9, 0.4); u.play(t1 + 0.2, 'sit_laugh', { fade: 0.4 }); j.play(t1 + 0.5, 'sit_laugh', { fade: 0.4 });
      const two = { eye: [-0.52, 9.6, -4.75], target: [-0.52, 9.5, -7.3], mm: 25, lead: 'jaya' };
      return [
        { dur: n - 0.15, eye: [1.15, 9.7, -4.6], to: [0.95, 9.65, -4.7], target: [-0.55, 9.35, -7.2], mm: 24, lead: 'jaya', labelAt: 'top', label: ['Jam 5 sore'] },
        { dur: a - 0.2 - n + 0.15, eye: [-0.75, 9.72, -5.65], to: [-0.77, 9.72, -5.73], target: eye(u, -0.1), mm: 29, lead: 'ucup' },
        { dur: b - 0.4 - a + 0.2, ...two, to: [-0.52, 9.6, -4.9] },
        { dur: c - 0.35 - b + 0.4, eye: [-0.40, 9.65, -5.7], to: [-0.38, 9.65, -5.78], target: eye(j, -0.1), mm: 30, lead: 'jaya' },
        { dur: d - c + 0.35, ...two, eye: [-0.52, 9.6, -4.9], to: [-0.52, 9.6, -4.98] },
        { dur: e + 0.1 - d, eye: [-1.50, 9.75, -5.6], target: [-0.50, 9.55, -7.2], mm: 27, lead: 'ucup' },
        { dur: t1 - e - 0.1, ...two, eye: [-0.52, 9.6, -5.0], to: [-0.52, 9.6, -5.15] },
        { dur: 4.2, ...two, eye: [-0.52, 9.65, -4.7], to: [-0.52, 10.1, -2.9], targetTo: [-0.52, 10.5, -7.3], ease: true, title: 0.9, aperture: 0 },
      ];
    },
  },
];
