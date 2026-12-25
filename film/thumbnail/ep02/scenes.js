// Thumbnail episode 2. Setting atapnya sama dengan adegan 4 film/ep02-ngadem, cuma posenya dibekuin.
import * as THREE from 'three';
const D = Math.PI / 180, ROOF = 8.6, SEATS = { ucup: [-1.0, -7.3, 14], jaya: [-0.05, -7.3, -14] };
export const LINES = {};
const barefoot = (a) => a.group.traverse((n) => { if (n.isMesh && /^cloth_(7a5236|ink)$/.test(n.material.name)) n.visible = false; });
export const SCENES = [{
    id: 'thumb', world: 'city', mood: 'sore', patch: { sun: { az: 26, el: 24, color: '#FFD2A0', power: 3.7 } },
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
      u.look(-1, 'camera', { head: 0.7, dur: 0 }); u.feel(-1, { smile: 1, mouth_A: 0.55, brow_up: 0.6 }, 1, 0); // melek: kalau merem kelihatannya kayak kefoto pas kedip
      j.look(-1, 'camera', { head: 0.8, dur: 0 }); j.feel(-1, 'surprised', 0.9, 0);
      return [{ dur: 3, eye: [-0.52, 9.75, -4.35], target: [-0.52, 9.84, -7.3], mm: 27, shake: 0, lead: 'jaya', aperture: 0.003 }];
    },
}];
