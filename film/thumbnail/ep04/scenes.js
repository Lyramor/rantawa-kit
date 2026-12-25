// Thumbnail episode 4. Atasnya siap rapat, bawahnya siap tidur.
import * as THREE from 'three';
export const LINES = {};

const photo = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });
/** Layar rapat: dua orang kantor yang lagi kaget. Mukanya diambil dari lembar ekspresi, kolom keempat itu "surprised". */
async function meetingScreen(laptop) {
  const c = Object.assign(document.createElement('canvas'), { width: 1280, height: 800 }), g = c.getContext('2d');
  g.fillStyle = '#3A302C'; g.fillRect(0, 0, 1280, 800);
  const faces = await Promise.all(['bos', 'atasan'].map((k) => photo(`glb/characters/preview/${k}_face.jpg`)));
  faces.forEach((img, k) => {
    const w = img.width / 6, row = img.height / 4; g.save(); // muka kaget: kolom ketiga, baris paling bawah g.beginPath(); g.roundRect(28 + k * 622, 28, 602, 610, 26); g.clip();
    g.drawImage(img, w * 2 + 8, row * 3 + 6, w - 16, (w - 16) * 1.013, 28 + k * 622, 28, 602, 610); g.restore();
  });
  [['#FBF3E2', 500], ['#FBF3E2', 640], ['#E2504A', 780]].forEach(([color, x]) => { g.fillStyle = color; g.beginPath(); g.arc(x, 718, 46, 0, 7); g.fill(); });
  const tex = new THREE.CanvasTexture(c); tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  laptop.traverse((n) => { if (n.isMesh && n.material.name === 'screen') n.material = new THREE.MeshStandardMaterial({ name: 'screen', color: '#000000', roughness: 1, emissive: '#ffffff', emissiveMap: tex, emissiveIntensity: 0.92 }); });
}

export const SCENES = [{
    id: 'thumb', world: 'room', mood: 'kamar_siang', patch: { exposure: 0.92, hot: 0.4, fill: { power: 0.7, fromCamera: true } },
    async build(s) {
      const j = await s.actor('jaya_sarung', { as: 'jaya', persona: 'jaya', x: 0.1, z: -0.35, y: 0.02, ry: 0, clip: 'carry_box' });
      for (const n of ['stool', 'laptop', 'desk_clutter', 'phone', 'backpack', 'lamp']) s.node(n, false);
      await s.hold(j, 'laptop', { bone: 'hands', mid: true, pos: [0, 0.022, 0.05] }); await meetingScreen(j.group);
      // Agak dikecilin supaya kerah kemejanya nggak ketutup layar.
      j.props.at(-1).holder.children.forEach((n) => n.scale.multiplyScalar(0.9));
      j.look(-3, 'camera', { head: 0.8, dur: 0 }); j.feel(-3, { surprised: 0.75, sad: 0.5, brow_sad: 0.9, brow_up: 0.6 }, 1, 0);
      return [{ dur: 3, eye: [0.1, 1.55, 1.68], target: [0.1, 1.285, -0.35], mm: 26, shake: 0, lead: 'jaya', hide: ['wall_s', 'curtain', 'table'], aperture: 0.002 }];
    },
}];
