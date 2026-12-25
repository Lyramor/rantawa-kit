// Thumbnail episode 5. Kembang apinya digambar diam di sini, soalnya yang dibutuhin cuma satu momen pas mekar penuh.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
const D = Math.PI / 180, ROOF = 8.6, SEATS = { ucup: [-0.87, -7.3, 6], jaya: [-0.17, -7.3, -6] };
export const LINES = {};
const barefoot = (a) => a.group.traverse((n) => { if (n.isMesh && /^cloth_(7a5236|ink)$/.test(n.material.name)) n.visible = false; });
const UP = new THREE.Vector3(0, 1, 0);

/** Satu kembang api bulat: tiap percikan itu ekor lancip plus bola di ujungnya, agak jatuh kena gravitasi. */
function burst(group, [x, y, z], radius, rings) {
  rings.forEach(([color, scale, count, thick], k) => {
    const parts = [], R = radius * scale;
    for (let i = 0; i < count; i++) {
      const h = 1 - (2 * (i + 0.5)) / count, a = i * 2.39996 + k, w = Math.sqrt(1 - h * h), dir = new THREE.Vector3(w * Math.cos(a), h, w * Math.sin(a));
      const far = 0.9 + 0.2 * (Math.sin(i * 12.9 + k * 4) * 0.5 + 0.5);
      const at = (r) => dir.clone().multiplyScalar(R * r * far).add(new THREE.Vector3(0, -R * 0.12 * r * r, 0));
      for (const [r0, r1, t0, t1] of [[0.32, 0.68, 0.1, 0.55], [0.68, 1, 0.55, 1]]) {
        const p = at(r0), q = at(r1), d = q.clone().sub(p), g = new THREE.CylinderGeometry(thick * t1, thick * t0, d.length(), 6);
        g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(UP, d.clone().normalize())); g.translate(...p.add(q).multiplyScalar(0.5).toArray()); parts.push(g);
      }
      const tip = new THREE.SphereGeometry(thick * 1.7, 10, 8); tip.translate(...at(1).toArray()); parts.push(tip);
    }
    const m = new THREE.MeshStandardMaterial({ color: '#000000', emissive: color, emissiveIntensity: 1.5, transparent: true }); m.name = 'glow_firework';
    const mesh = new THREE.Mesh(mergeGeometries(parts), m); mesh.position.set(x, y, z); mesh.renderOrder = 2; mesh.userData.noShadow = true; mesh.userData.noAO = true; group.add(mesh);
  });
}

/** Kepala terkulai: diputar sesudah klipnya jalan. roll miring ke samping, pitch positif nunduk. */
const slump = (a, roll, pitch) => {
  const head = a.rig.bones.find((b) => b.name === 'head'), P = new THREE.Quaternion(), G = new THREE.Quaternion(), R = new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch * D, 0, roll * D, 'ZXY'));
  a.cuts.push(() => {
    a.group.updateWorldMatrix(true, true); head.parent.getWorldQuaternion(P); a.group.getWorldQuaternion(G);
    P.premultiply(G.invert()); head.quaternion.premultiply(R.clone().multiply(P)).premultiply(P.clone().invert());
  });
};

export const SCENES = [{
    id: 'thumb', world: 'city', mood: 'malam', key: [0.15, ROOF + 2.5, -4.7],
    // Cahayanya nyontek film/ep05-tahun-baru/roof.js: lampu hangat dari depan, kota biru dari belakang.
    // Lampunya digeser ke tengah, soalnya kepala Jaya miring dan bayangan hidungnya jatuh pas di mata.
    patch: {
      sun: { az: 215, el: 34, color: '#8FA4FF', power: 1.5, soft: 0.6 }, hemi: { sky: '#7F88C8', ground: '#5E5478', power: 0.9 }, fill: { color: '#FFD9C0', power: 0.6, fromCamera: true },
      key: { color: '#FFC98C', power: 40, soft: 0.14 }, sky: { zenith: '#10143A', horizon: '#3B3C74', cloud: 0.25, cloudLit: '#454A80', cloudShade: '#20244F' }, exposure: 1.12,
    },
    async build(s) {
      const u = await s.actor('ucup'), j = await s.actor('jaya'); j.show('prop_backpack', false); barefoot(j); barefoot(u);
      for (const [k, a] of [['ucup', u], ['jaya', j]]) {
        const [x, z, deg] = SEATS[k], ry = deg * D;
        await s.prop('props/kursi_plastik', [x, ROOF, z], ry);
        a.sit(-1, { pos: [x, ROOF + 0.34, z], ry }, { snap: true, clip: 'sit_idle', floor: ROOF });
      }
      // Tidurnya harus nggak ketuker sama kedip: mulut mangap, kepala jatuh, ditambah zzz di index.html.
      u.feel(-3, { blink_L: 1, blink_R: 1, mouth_O: 0.9, mouth_A: 0.35, sad: 0.3 }, 1, 0); slump(u, 20, -14);
      j.feel(-3, { blink_L: 1, blink_R: 1, mouth_O: 0.55, sad: 0.35, brow_sad: 0.3 }, 1, 0); slump(j, 24, 6);
      // Kotanya kelewat terang buat jadi latar kembang api. Selembar kain malam di balik pagar meredupin gedungnya,
      // sedangkan percikannya digambar sesudah itu jadi tetap nyala.
      const dusk = new THREE.MeshStandardMaterial({ color: '#000000', emissive: '#1B1A4A', emissiveIntensity: 1, transparent: true, opacity: 0.45, depthWrite: false }); dusk.name = 'glow_dusk';
      const veil = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), dusk); veil.position.set(-0.5, 12, -11.5); veil.renderOrder = 1; veil.userData.noShadow = true; veil.userData.noAO = true; s.group.add(veil);
      const Z = -46;
      burst(s.group, [-9.3, 25.5, Z], 9.5, [['#FFB52E', 1, 60, 0.2], ['#FFF0C0', 0.5, 26, 0.16]]);
      burst(s.group, [9, 13.5, Z - 3], 8.5, [['#FF4F6E', 1, 60, 0.2], ['#FFC93C', 0.5, 26, 0.16]]);
      burst(s.group, [-10.5, 9.5, Z + 2], 6.5, [['#4FD8D0', 1, 50, 0.17], ['#FFF0C0', 0.5, 24, 0.14]]);
      burst(s.group, [10.5, 30, Z - 1], 6.5, [['#8FE08A', 1, 50, 0.17], ['#FFF0C0', 0.5, 24, 0.14]]);
      return [{ dur: 3, eye: [-0.52, 9.65, -4.6], target: [-0.52, 9.9, -7.3], mm: 27, shake: 0, lead: 'jaya', aperture: 0.002 }];
    },
}];
