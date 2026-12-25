// Naskah episode. Satu objek per adegan, waktunya dihitung dari nol.
// Semua waktu nempel ke panjang rekaman lewat len(), jadi kalau dialognya diganti gambarnya ikut geser sendiri.
import { D, LINES, eye, len, line, sound } from './helpers.js';
export { LINES };

export const SCENES = [
  {
    id: 'alley', world: 'city', mood: 'pagi', sunCut: { at: [3.6, 0, -0.2], reach: 2.1 }, patch: { sun: { az: 34, el: 32 } },
    async build(s) {
      const j = await s.actor('jaya', { x: 3.1, z: 0.1, ry: 75 * D, emotion: 'happy' }), u = await s.actor('ucup', { x: 4.05, z: 0.0, ry: -80 * D, clip: 'idle_hips', emotion: 'warm' });
      j.show('prop_backpack', false);
      const a = 1.4, b = a + len('l01') + 0.4, end = b + len('l02') + 0.7;
      j.look(-1, u); u.look(-1, j);
      line(s, 'l01', a, j); j.feel(a, 'warm', 1, 0.3);
      line(s, 'l02', b, u); u.feel(b - 0.2, 'laugh', 0.6, 0.3); j.nod(b + 1, { times: 2 });
      sound(s, 'notif', 0.3, 0.3);
      return [
        { dur: a - 0.1, eye: [1.75, 1.2, 1.35], to: [1.85, 1.18, 1.28], target: [3.7, 0.92, -0.05], mm: 27, lead: 'jaya', labelAt: 'top', label: ['Depan kos', '07.30'] },
        { dur: b - a, eye: [4.35, 1.12, 0.95], to: [4.3, 1.12, 0.9], target: eye(j, -0.13), mm: 29, lead: 'jaya' },
        { dur: end - b + 0.1, eye: [2.8, 1.12, 0.95], to: [2.85, 1.12, 0.9], target: eye(u, -0.13), mm: 29, lead: 'ucup' },
        { dur: 2.6, eye: [1.85, 1.15, 1.3], to: [1.5, 1.25, 1.45], target: [3.7, 1.2, -0.05], mm: 24, ease: true, title: 0.5, aperture: 0, lead: 'jaya' },
      ];
    },
  },
];
