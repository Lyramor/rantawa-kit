// Foto profil dan sampul channel. Mesinnya main.js episode 1, jadi mukanya, cahayanya,
// dan warnanya pasti sama dengan yang di video.
import * as THREE from 'three';
const D = Math.PI / 180;
export const LINES = {};
const eye = (a, dx = 0, dy = 0) => (t) => { const p = a.eyePoint(t); return [p[0] + dx, p[1] + dy, p[2]]; };
// Emosi `laugh` bawaan matanya setengah merem. Di foto profil sekecil koin, matanya harus kelihatan.
const GRIN = { smile: 1, mouth_A: 0.5, brow_up: 0.5 };
const SUN = { mood: 'pagi', sunCut: { at: [1, 0, -0.4], reach: 2.1 }, patch: { sun: { az: -34, el: 30 } } };

/** Muka dari dekat dengan latar polos, supaya tetap kebaca waktu dikecilin jadi lingkaran di kolom komentar. */
const face = (id, color, { turn = 0, wave = false, mm = 70, dy = 0.02, dx = 0, mood = GRIN } = {}) => ({
  id, world: 'city', ...SUN,
  async build(s) {
    const cam = [1.0, 1.0, 1.3], at = [2.3, 0.1], yaw = Math.atan2(cam[0] - at[0], cam[2] - at[1]);
    const j = await s.actor('jaya', { x: at[0], z: at[1], ry: yaw + turn * D, emotion: 'happy', clip: 'idle' });
    j.show('prop_backpack', false); j.look(-1, 'camera', { head: 0.75, dur: 0 }); j.feel(-1, mood, 1, 0);
    if (wave) j.layer(0.1, 'wave', { mask: 'arm_R', until: 3, offset: 0.1 });
    s.world.group.children.forEach((n) => { n.visible = false; }); // bayangan gerobak dan payungnya jatuh ke latar polos
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(9, 9), new THREE.MeshStandardMaterial({ color, roughness: 1 }));
    wall.receiveShadow = false; wall.position.set(at[0] + 0.75, 1, at[1] - 0.7); wall.rotation.y = yaw; s.group.add(wall);
    return [{ dur: 2, eye: cam, target: eye(j, dx, dy), mm, shake: 0, lead: 'jaya', aperture: 0 }];
  },
});
/** Jaya di depan kamera sebelah kanan, judulnya di kiri, kucing duduk di kursi Bu Endang. */
const cover = (id, mm, aimY, at, az, cat = { x: -1.12, y: 0.42, z: -1.3, ry: -1.2 }, camY = 0.98) => ({
  id, world: 'city', ...SUN, patch: { sun: { az, el: 30 } },
  async build(s) {
    const j = await s.actor('jaya', { x: at[0], z: at[1], ry: -108 * D, emotion: 'happy', clip: 'idle' });
    j.look(-1, 'camera', { head: 0.7, dur: 0 }); j.feel(-1, GRIN, 1, 0);
    j.layer(0.1, 'wave', { mask: 'arm_R', until: 3, offset: 0.1 });
    const c = await s.crowd(5); c.addAnimals({ assets: s.cats, spots: [cat] });
    return [{ dur: 3, eye: [-3.4, camY, -0.1], target: [2, aimY, -0.1], mm, shake: 0, lead: 'jaya', aperture: 0.004, hide: ['motor_a'] }];
  },
});
export const SCENES = [
  face('face_a', '#2F8F83', { turn: 14, dx: -0.07 }),
  face('face_b', '#F0B23C', { turn: -16, dx: 0.04 }),
  face('face_c', '#E2603C', { turn: 10, wave: true, mm: 52, dx: 0.04 }),
  cover('cover_fb', 34, 1.0, [-1.75, 0.69], -62),
  cover('cover_tt', 28, 1.8, [-1.7, -0.02], -62, { x: -1.15, z: -0.68, ry: -1.4 }),
  cover('cover_yt', 22, 1.55, [-1.75, 0.84], -62, { x: -1.35, z: -0.95, ry: -1.3 }, 1.2),
];
