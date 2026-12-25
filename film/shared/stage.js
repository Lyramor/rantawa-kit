// stage.js: satu adegan. Waktunya dihitung dari nol, jadi urutan adegan di
// film bisa diubah tanpa menyentuh geraknya.
import * as THREE from 'three';
import { loadActor } from './engine/actor.js';
import { loadHeld } from './engine/props.js';
import { loadGLB } from './engine/assets.js';
import { Crowd, loadNPCs, loadNPCList } from './engine/crowd.js';

const STAND_IN = { ucup: 'jaya', nadia: 'endang', wulan: 'endang', somad: 'jaya', ibu: 'endang', bapak: 'jaya', tiara: 'endang' };

// Selama npc/ masih kosong, jalanan diisi pemeran pengganti.
let npcJob = null;
const RURAL = ['npc_petani', 'npc_anak_sd_a', 'npc_anak_sd_b', 'npc_ibu_gendong', 'npc_kakek'], BOTH = ['npc_bapak', 'npc_nenek', 'npc_ibu_belanja', 'npc_anak_sd_a', 'npc_anak_sd_b'];
const npcList = () => (npcJob ??= (async () => {
  const l = await loadNPCList();
  // Warga kampung ikut dimuat walau belum tercatat di index.json.
  l.push(...await loadNPCs(RURAL.filter((id) => !l.some((n) => n.id === id))));
  return l.length ? l : loadNPCs(['characters/jaya', 'characters/endang']);
})());
/** Petani tidak nyasar ke gang Jakarta, ojol tidak lewat pematang sawah. */
const localsOf = (list, village) => {
  const out = list.filter((n) => BOTH.includes(n.id) || RURAL.includes(n.id) === village);
  return out.length ? out : list;
};

export class Stage {
  constructor(o) {
    Object.assign(this, o);
    this.group = new THREE.Group(); this.cast = {}; this.crowds = []; this.extras = []; this.missing = []; this.nodes = [];
  }

  /** Tokoh bernama. Yang berkasnya belum jadi digantikan dulu supaya blocking tetap bisa dicek. */
  async actor(id, o = {}) {
    const opts = { id, ground: this.world.ground ?? null, ...o };
    let a = await loadActor(`glb/${id.startsWith('npc_') ? 'npc' : 'characters'}/${id}.glb`, this.lib, opts);
    if (!a) { this.missing.push(id); a = await loadActor(`glb/characters/${STAND_IN[id] ?? 'jaya'}.glb`, this.lib, opts); }
    this.cast[o.as ?? id] = a; this.group.add(a.group);
    a.camera = [0, 1, 0]; this.#follow(a);
    return a;
  }
  // actor.camera dibaca saat menatap 'camera'; diisi tiap frame di update().
  #follow(a) { this.extras.push(() => { a.camera = this.camera.position.toArray(); }); }

  hold(a, name, o) { return loadHeld(a, name, o); }

  /** Klip pertama yang ada. */
  clip(...names) { return names.find((n) => this.lib.has(n)) ?? 'idle'; }

  mark(name, o) { const m = this.world.mark(name, o); if (!m) throw new Error(`Tanda "${name}" tidak ada`); return m; }

  async prop(url, pos, ry = 0, scale = 1) {
    const g = await loadGLB(`glb/${url}.glb`), o = g.scene.clone(true);
    o.position.set(...pos); o.rotation.y = ry; o.scale.setScalar(scale); this.group.add(o); return o;
  }

  async crowd(seed = this.seed * 3 + 1) {
    this.npcs ??= await npcList();
    const c = new Crowd({ lib: this.lib, npcs: localsOf(this.npcs, this.where === 'village'), ground: this.world.ground ?? null, seed });
    c.avoid = () => Object.values(this.cast);
    this.group.add(c.group); this.crowds.push(c); return c;
  }

  /** Node dunia yang cuma tampil di sebagian adegan. */
  node(name, on) { const n = this.world.node(name); if (n) this.nodes.push([n, typeof on === 'function' ? on : () => on]); return n; }

  every(fn) { this.extras.push(fn); }

  update(t, camera) {
    for (const f of this.extras) f(t);
    for (const a of Object.values(this.cast)) a.update(t);
    for (const c of this.crowds) c.update(t, camera);
  }
}
