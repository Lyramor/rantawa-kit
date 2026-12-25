// assets.js: pemuat GLB dan JSON.
//
// Satu berkas cuma diunduh dan diurai sekali per halaman. Yang butuh salinan
// hidup (karakter) memakai spawn(), yang geometrinya tetap dibagi, jadi 20 NPC
// dari badan yang sama tidak memakan memori 20 kali.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { clone as cloneSkinned } from 'three/addons/utils/SkeletonUtils.js';

const loader = new GLTFLoader();
const cache = new Map();

/** GLB mentah hasil parsing (dibagi). null kalau berkasnya belum ada. */
export function loadGLB(url) {
  if (!cache.has(url)) {
    cache.set(url, fetch(url).then(async (r) => {
      if (!r.ok) return null;
      const buf = await r.arrayBuffer();
      try {
        return await loader.parseAsync(buf, url.replace(/[^/]*$/, ''));
      } catch (e) {
        // Berkas yang sedang ditulis agent lain bisa terbaca setengah jadi.
        console.warn(`GLB rusak atau belum selesai ditulis: ${url} (${e.message})`);
        return null;
      }
    }));
  }
  return cache.get(url);
}

/** Muat dari daftar kandidat, ambil yang pertama ada. */
export async function loadFirst(urls) {
  for (const u of urls) {
    const g = await loadGLB(u);
    if (g) return g;
  }
  return null;
}

export async function loadJSON(url) {
  const r = await fetch(url);
  return r.ok ? r.json() : null;
}

/** Salinan scene yang boleh digerakkan sendiri; geometri dan material dibagi. */
export const spawn = (gltf) => cloneSkinned(gltf.scene);

/** Nama asli dari Blender. GLTFLoader menambahi _1 kalau ada nama kembar. */
export const nameOf = (node) => node.userData?.name || node.name || '';

/** Panggil fn(material, mesh) untuk tiap material di bawah root. */
export function eachMaterial(root, fn) {
  root.traverse((n) => {
    if (!n.isMesh) return;
    for (const m of Array.isArray(n.material) ? n.material : [n.material]) if (m) fn(m, n);
  });
}

/** Ganti material lewat fn(material) => material. Hasil per material di-memo. */
export function mapMaterials(root, fn) {
  const memo = new Map();
  const swap = (m) => { if (!memo.has(m)) memo.set(m, fn(m)); return memo.get(m); };
  root.traverse((n) => {
    if (n.isMesh) n.material = Array.isArray(n.material) ? n.material.map(swap) : swap(n.material);
  });
}

export const v3 = (p) => (p?.isVector3 ? p : Array.isArray(p) ? new THREE.Vector3(...p) : new THREE.Vector3(p.x, p.y ?? 0, p.z));
