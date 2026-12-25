// Thumbnail episode 3. Kantornya sama dengan film/ep03-senin: semua kursi kosong, cuma Jaya yang masuk.
const D = Math.PI / 180;
export const LINES = {};
export const SCENES = [{
    id: 'thumb', world: 'office', mood: 'kantor',
    async build(s) {
      const j = await s.actor('jaya_office', { as: 'jaya', persona: 'jaya', x: -0.1, z: 3.2, ry: 0, clip: 'idle' });
      j.play(-1, 'shrug', { fade: 0, offset: 0.9, speed: 0.01 });
      j.look(-3, 'camera', { head: 0.8, dur: 0 }); j.feel(-3, { surprised: 0.5, sad: 0.75, brow_sad: 1, brow_up: 0.4 }, 1, 0); // bingung campur panik, matanya melek
      return [{ dur: 3, eye: [-0.1, 1.95, 4.75], target: [-0.1, 1.06, 1.6], mm: 21, shake: 0, lead: 'jaya', hide: ['wall_s', 'whiteboard'], aperture: 0.002 }];
    },
}];
