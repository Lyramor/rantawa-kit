// world.js: tempat. Membaca layout.json, menyebar aset pakai InstancedMesh,
// mencatat titik mark_*, mengumpulkan lampu, dan menyembunyikan dinding yang
// menghalangi kamera. Lihat README.md.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { loadGLB, loadFirst, loadJSON, nameOf } from './assets.js';

const CELL = 36;   // meter; InstancedMesh dipecah per petak supaya bisa di-cull

const urlsFor = (base, asset) => {
  const a = asset.replace(/\.glb$/, '');
  // Layout cuma menulis nama. Folder yang paling mungkin dicoba dulu.
  const order = /interior|^kamar|^kantor/.test(a) ? ['sets', 'city', 'props'] : /^(house|tower|ruko|road|roofs|mid|gang|ground|kampung|kos|field|flyover|gantry|halte|minimarket|shop|kiosk|musala|pos|trees)/.test(a) ? ['city', 'props', 'sets'] : ['props', 'city', 'sets'];
  return a.includes('/') ? [`${base}/${a}.glb`] : order.map((d) => `${base}/${d}/${a}.glb`);
};

const placement = (e) => {
  const p = e.pos ?? [e.x ?? 0, e.y ?? 0, e.z ?? 0], s = e.scale ?? 1, r = e.rot ?? [0, e.rotY ?? 0, 0];
  const S = Array.isArray(s) ? new THREE.Vector3(...s) : new THREE.Vector3(s, s, s);
  return new THREE.Matrix4().compose(new THREE.Vector3(...p), new THREE.Quaternion().setFromEuler(new THREE.Euler(r[0], r[1], r[2], 'YXZ')), S);
};

// Lampu kecil di satu mesh gabungan dipisah lagi: verteks yang berdekatan
// dikumpulkan per petak, lalu tiap gugus jadi satu titik lampu.
function lampClusters(mesh, size = 0.35) {
  const pos = mesh.geometry.attributes.position, cells = new Map(), v = new THREE.Vector3();
  const idx = mesh.geometry.index, n = idx ? idx.count : pos.count;
  for (let k = 0; k < n; k++) {
    v.fromBufferAttribute(pos, idx ? idx.getX(k) : k);
    const key = [v.x, v.y, v.z].map((c) => Math.floor(c / size)).join();
    if (!cells.has(key)) cells.set(key, new THREE.Box3());
    cells.get(key).expandByPoint(v);
  }
  const out = [], seen = new Set();
  for (const key of cells.keys()) {
    if (seen.has(key)) continue;
    const box = new THREE.Box3(), todo = [key]; seen.add(key);
    while (todo.length) {
      const k = todo.pop(); box.union(cells.get(k));
      const [x, y, z] = k.split(',').map(Number);
      for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) {
        const q = `${x + a},${y + b},${z + c}`;
        if (cells.has(q) && !seen.has(q)) { seen.add(q); todo.push(q); }
      }
    }
    out.push(box);
  }
  return out;
}
const LAMP = /^glow_(lamp|warm|bulb|lampu|street|neon|tube|bath|string|sign)/;
// Lampu kendaraan yang diparkir di layout harus padam; yang jalan diurus crowd.js.
const PARKED = /^glow_(headlamp|taillamp|sein)/, offMats = new Map();
const parked = (m) => {
  if (Array.isArray(m)) return m.map(parked);
  if (!PARKED.test(m.name)) return m;
  if (!offMats.has(m)) { const c = m.clone(); c.name = m.name.replace('glow_', 'lens_'); c.emissive.set(0); offMats.set(m, c); }
  return offMats.get(m);
};

// Yang dicari lewat nama (tanah untuk raycast, sawah untuk pencahayaan helai,
// benda bergerak) jangan ikut digabung.
const LOOSE = /terrain|road|ground|bridge|water|rice|reeds|grass|fan_blades|barrier/;

// Tiap GLB membawa salinan materialnya sendiri. Yang nama dan isinya sama
// disatukan supaya bisa digabung lintas aset.
const pool = new Map();
const shared = (m) => {
  const k = [m.name, m.color?.getHex(), m.roughness, m.metalness, m.emissive?.getHex(), m.emissiveIntensity, m.map?.uuid, m.emissiveMap?.uuid, m.normalMap?.uuid, m.side, m.transparent, m.opacity, m.vertexColors, m.alphaTest].join();
  if (!pool.has(k)) pool.set(k, m);
  return pool.get(k);
};

// Yang tetap jadi node sendiri: yang perlu disembunyikan, digerakkan, atau
// layarnya diganti. Sisanya digabung per material.
const KEEP = /wall|ceiling|window|blinds|door|_jaya$|^chair_01$|^desk_01$|^desk_12$|^chair_12$|laptop|fan|blanket|curtain|whiteboard|sign|floor/;

function mergeStatic(root, keep) {
  root.updateMatrixWorld(true);
  const inv = root.matrixWorld.clone().invert(), groups = new Map(), gone = [];
  for (const top of [...root.children]) {
    const name = nameOf(top);
    if (keep.test(name) || name.startsWith('mark_')) continue;
    const list = []; let ok = true;
    top.traverse((n) => { if (n !== top && nameOf(n).startsWith('mark_')) ok = false; if (n.isMesh) list.push(n); });
    if (!ok || !list.length) continue;
    for (const n of list) {
      const g = n.geometry, sig = `${n.material.uuid}|${Object.keys(g.attributes).sort().map((k) => `${k}${g.attributes[k].itemSize}${g.attributes[k].array.constructor.name}`)}|${!!g.index}`;
      if (!groups.has(sig)) groups.set(sig, { material: n.material, geos: [] });
      groups.get(sig).geos.push(g.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, n.matrixWorld)));
    }
    gone.push(top);
  }
  for (const g of gone) root.remove(g);
  for (const { material, geos } of groups.values()) { const m = new THREE.Mesh(mergeGeometries(geos), material); m.name = `static_${material.name}`; root.add(m); }
}

export class World {
  constructor(name = 'world') {
    this.group = new THREE.Group(); this.group.name = name;
    this.marks = new Map(); this.lampPoints = []; this.walls = []; this.nodes = new Map(); this.missing = []; this.houses = []; this.fans = []; this.fanOn = true;
    this.box = new THREE.Box3();
  }

  // -------------------------------------------------------------- memuat

  /** Sebar daftar layout [{ asset, pos, rotY, scale }]. */
  async addLayout(list, base = 'glb', { merge = true } = {}) {
    this.entries = [...(this.entries ?? []), ...list]; this.merge = merge; this.bake = new Map();
    const by = new Map();
    for (const e of list) { if (!by.has(e.asset)) by.set(e.asset, []); by.get(e.asset).push(e); }
    await Promise.all([...by].map(async ([asset, items]) => {
      const g = await loadFirst(urlsFor(base, asset));
      if (!g) { this.missing.push(asset); return; }
      this.addAsset(g.scene, asset, items.map(placement));
    }));
    this.#bakeStatics();
    // Urutan unduhan tidak menentu; urutan gambar jangan ikut-ikutan.
    this.group.children.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    return this;
  }

  addAsset(scene, asset, mats) {
    scene.updateMatrixWorld(true);
    // Rumah yang punya isi (rumah Jaya) disimpan utuh supaya dindingnya bisa dibuka.
    if (mats.length === 1 && scene.children.some((n) => nameOf(n) === 'ceiling')) { this.#addHouse(scene, asset, mats[0]); return; }
    const meshes = [];
    scene.traverse((n) => {
      if (n.isMesh) meshes.push(n);
      const name = nameOf(n);
      if (name.startsWith('mark_')) mats.forEach((m, i) => this.#addMark(name.slice(5), asset, i, new THREE.Matrix4().multiplyMatrices(m, n.matrixWorld)));
    });
    for (const mesh of meshes) {
      const full = mats.map((m) => new THREE.Matrix4().multiplyMatrices(m, mesh.matrixWorld));
      this.#lamps(mesh, full);
      const loose = this.merge && this.bake && !LOOSE.test(`${asset}/${nameOf(mesh)}`) && !Array.isArray(mesh.material);
      if (mats.length === 1 && loose) { this.#queue(mesh, full); continue; }
      if (mats.length === 1) {
        const o = new THREE.Mesh(mesh.geometry, parked(mesh.material));
        o.name = `${asset}/${nameOf(mesh)}`; full[0].decompose(o.position, o.quaternion, o.scale);
        this.group.add(o); this.nodes.set(o.name, o);
        continue;
      }
      const cells = new Map();
      for (const m of full) { const k = `${Math.floor(m.elements[12] / CELL)},${Math.floor(m.elements[14] / CELL)}`; if (!cells.has(k)) cells.set(k, []); cells.get(k).push(m); }
      for (const [k, ms] of cells) {
        if (ms.length < 3 && loose) { this.#queue(mesh, ms); continue; }
        const o = new THREE.InstancedMesh(mesh.geometry, parked(mesh.material), ms.length);
        ms.forEach((m, i) => o.setMatrixAt(i, m));
        o.name = `${asset}/${nameOf(mesh)}@${k}`; o.computeBoundingSphere(); this.group.add(o);
      }
    }
  }

  // Aset yang cuma ada satu dua per petak lebih murah digabung daripada
  // di-instance: di gang jumlah gambarnya turun dari ribuan ke ratusan.
  #queue(mesh, mats) {
    const m = shared(parked(mesh.material)), g = mesh.geometry;
    for (const M of mats) {
      const x = M.elements[12], z = M.elements[14], size = Math.hypot(x, z) > 110 ? CELL * 4 : CELL;
      const cell = `${size}:${Math.floor(x / size)},${Math.floor(z / size)}`;
      const names = Object.keys(g.attributes).filter((k) => k !== 'uv' || m.map || m.emissiveMap).filter((k) => /^(position|normal|uv|color)$/.test(k)).sort();
      const sig = `${cell}|${m.uuid}|${names.map((k) => { const a = g.attributes[k]; return `${k}${a.itemSize}${a.array.constructor.name}${a.normalized}`; })}|${!!g.index}`;
      if (!this.bake.has(sig)) this.bake.set(sig, { m, cell, list: [] });
      this.bake.get(sig).list.push({ g, names, M });
    }
  }

  #bakeStatics() {
    for (const { m, cell, list } of this.bake.values()) {
      const geos = list.map(({ g, names, M }) => {
        const c = new THREE.BufferGeometry();
        for (const k of names) c.setAttribute(k, g.attributes[k].clone());
        if (g.index) c.setIndex(g.index.clone());
        return c.applyMatrix4(M);
      });
      const o = new THREE.Mesh(geos.length > 1 ? mergeGeometries(geos) : geos[0], m);
      o.name = `static/${m.name}@${cell}#${list.length}`; this.group.add(o);
    }
    this.bake = null;
  }

  /**
   * Interior berdiri sendiri. Node tetap utuh, jadi dinding, laptop, atau
   * kipas bisa diambil lewat world.node('laptop_lid').
   */
  async addSet(url, matrix, { merge = false, keep = KEEP } = {}) {
    const g = await loadGLB(url);
    if (!g) { this.missing.push(url); return this; }
    this.#addRooms(g.scene, url.replace(/.*\/|\.glb$/g, ''), matrix, merge && keep);
    return this;
  }

  #addRooms(scene, asset, matrix, keep) {
    const root = scene.clone(true); root.name = asset;
    if (keep) mergeStatic(root, keep);
    if (matrix) root.applyMatrix4(matrix);
    this.group.add(root); this.group.updateMatrixWorld(true);
    root.traverse((n) => {
      const name = nameOf(n);
      if (name.startsWith('mark_')) this.#addMark(name.slice(5), asset, 0, n.matrixWorld);
      else if (name && !this.nodes.has(name)) this.nodes.set(name, n);
      if (n.isMesh) { this.#lamps(n, [n.matrixWorld]); n.material = parked(n.material); }
      if (/fan_blades$/.test(name)) {
        // Sumbu putar baling-baling = sisi tertipisnya.
        const b = new THREE.Box3(), inv = new THREE.Matrix4().copy(n.matrixWorld).invert();
        n.traverse((c) => { if (c.isMesh) { c.geometry.computeBoundingBox(); b.union(c.geometry.boundingBox.clone().applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, c.matrixWorld))); } });
        const s = b.getSize(new THREE.Vector3()).toArray(), i = s.indexOf(Math.min(...s));
        this.fans.push({ n, q: n.quaternion.clone(), axis: new THREE.Vector3(+(i === 0), +(i === 1), +(i === 2)), speed: /ceiling/.test(name) ? 9 : 21 });
      }
    });
    const wall = /(^|_)(wall|ceiling)(_|$)/, box = new THREE.Box3().setFromObject(root), first = this.walls.length;
    root.traverse((n) => { if (wall.test(nameOf(n)) && !wall.test(nameOf(n.parent))) this.#addWall(n, box); });
    // Hiasan dinding (wall_mid_photos) ikut dindingnya.
    const mine = this.walls.slice(first);
    for (const w of mine) { const host = mine.find((o) => o !== w && w.name.startsWith(`${o.name}_`)); if (host) { host.meshes.push(...w.meshes); this.walls.splice(this.walls.indexOf(w), 1); } }
    if (this.box.isEmpty()) this.box.copy(box);
    return { root, walls: this.walls.slice(first) };
  }

  #addHouse(scene, asset, matrix) {
    const { root, walls } = this.#addRooms(scene, asset, matrix), box = new THREE.Box3();
    for (const w of walls) box.union(w.box);
    const h = { root, box, walls, furniture: root.children.filter((n) => nameOf(n).startsWith('furniture')) };
    // Muka warung sudah ada di bangunan kos; punya set ini jadi dobel.
    if (asset === 'warung_interior') for (const n of root.children) if (/^(front_header|sachet_strings)$/.test(nameOf(n))) n.visible = false;
    for (const w of walls) w.house = h;
    this.houses.push(h);
  }

  #lamps(mesh, mats) {
    for (const m of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
      if (!LAMP.test(m.name)) continue;
      const color = (m.emissive.getHex() ? m.emissive : m.color).clone().lerp(new THREE.Color('#FFC98A'), 0.45);
      for (const b of lampClusters(mesh)) {
        const size = b.getSize(new THREE.Vector3());
        // Yang lebih besar dari satu meter itu jendela, bukan bohlam.
        if (Math.max(size.x, size.y, size.z) > 1.3) continue;
        const c = b.getCenter(new THREE.Vector3()); c.y = b.min.y - 0.12;
        for (const M of mats) {
          const pos = c.clone().applyMatrix4(M), tall = c.y > 3.2;
          this.lampPoints.push({ name: m.name, pos, color, power: m.name === 'glow_string' ? 0.8 : tall ? 22 : 6, range: tall ? 15 : 9 });
        }
      }
    }
  }

  // --------------------------------------------------------------- titik

  #addMark(name, asset, i, m) {
    const e = m.elements, k = { name, asset, index: i, pos: [e[12], e[13], e[14]], ry: Math.atan2(e[8], e[10]) };
    if (!this.marks.has(name)) this.marks.set(name, []);
    this.marks.get(name).push(k);
  }

  /** Titik interaksi { pos, ry }. Nama yang sama dipakai banyak aset: persempit dengan asset dan index (urutan di layout). near: [x,y,z] memilih yang terdekat kalau kembar. */
  mark(name, { asset, index, near } = {}) {
    let l = this.marks.get(name.replace(/^mark_/, '')) ?? [];
    if (asset) l = l.filter((k) => k.asset === asset);
    if (index !== undefined) l = l.filter((k) => k.index === index);
    if (!l.length) throw new Error(`mark "${name}" tidak ada. Yang ada: ${[...this.marks.keys()].join(', ')}`);
    if (near) l = [...l].sort((a, b) => Math.hypot(a.pos[0] - near[0], a.pos[2] - near[2]) - Math.hypot(b.pos[0] - near[0], b.pos[2] - near[2]));
    return l[0];
  }

  /** Tinggi lantai di depan sebuah dudukan (untuk actor.sit, opsi floor). */
  floorUnder(m, ahead = 0.3) {
    this.group.updateMatrixWorld(true);
    const from = new THREE.Vector3(m.pos[0] + Math.sin(m.ry) * ahead, m.pos[1] - 0.12, m.pos[2] + Math.cos(m.ry) * ahead);
    const hit = new THREE.Raycaster(from, new THREE.Vector3(0, -1, 0), 0, 3).intersectObject(this.group, true)[0];
    return hit ? hit.point.y : m.pos[1] - 0.34;
  }

  /** Setel benda yang bergerak sendiri (kipas) ke detik t. */
  update(t) {
    const q = new THREE.Quaternion();
    for (const f of this.fans) f.n.quaternion.copy(f.q).multiply(q.setFromAxisAngle(f.axis, this.fanOn ? (t * f.speed) % (Math.PI * 2) : 0));
    return this;
  }

  node(name) { return this.nodes.get(name); }

  /**
   * Fungsi tinggi tanah dari mesh yang namanya cocok. Hasil sinar disimpan di
   * grid lalu dihaluskan, karena ini dipanggil ribuan kali per frame.
   */
  groundFrom(pattern = /terrain|road|ground|floor/, { step = 0.25, top = 60 } = {}) {
    const objs = this.group.children.filter((o) => pattern.test(o.name)), ray = new THREE.Raycaster(), grid = new Map();
    const down = new THREE.Vector3(0, -1, 0), from = new THREE.Vector3();
    this.group.updateMatrixWorld(true);
    // Lantai rumah dicari dari setinggi lutut; dari atas yang kena malah gentingnya.
    const floors = this.houses.map((h) => { const list = h.root.children.filter((n) => /^(floor|terrace)$/.test(nameOf(n))), b = new THREE.Box3(); for (const n of list) b.expandByObject(n); return { list, b, y: h.box.min.y + 0.55 }; });
    const height = (x, z) => {
      from.set(x, top, z); ray.set(from, down);
      let y = ray.intersectObjects(objs, true)[0]?.point.y ?? 0;
      for (const f of floors) if (x > f.b.min.x && x < f.b.max.x && z > f.b.min.z && z < f.b.max.z) { from.y = f.y; ray.set(from, down); y = Math.max(y, ray.intersectObjects(f.list, true)[0]?.point.y ?? -1e9); }
      return y;
    };
    const at = (i, j) => {
      const k = i * 100003 + j;
      if (!grid.has(k)) grid.set(k, height(i * step, j * step));
      return grid.get(k);
    };
    return (x, z) => {
      const u = x / step, v = z / step, i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j;
      return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g;
    };
  }

  // ------------------------------------------------------------- dinding

  #addWall(node, room) {
    const box = new THREE.Box3().setFromObject(node), s = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
    if (box.isEmpty()) return;
    const mid = room.getCenter(new THREE.Vector3()), name = nameOf(node);
    const n = /ceiling/.test(name) ? new THREE.Vector3(0, -1, 0) : s.x < s.z ? new THREE.Vector3(Math.sign(mid.x - c.x) || 1, 0, 0) : new THREE.Vector3(0, 0, Math.sign(mid.z - c.z) || 1);
    const meshes = [];
    node.traverse((m) => { if (m.isMesh) meshes.push({ m, solid: m.material, ghost: null }); });
    this.walls.push({ name, box, n, c, meshes, hidden: false });
  }

  /**
   * Sembunyikan dinding yang kameranya ada di sisi luar, atau yang memotong
   * garis kamera ke `focus`. Dindingnya tetap membuat bayangan, jadi cahaya
   * ruangan tidak bocor. Fungsi murni dari posisi kamera.
   */
  hideWalls(camera, focus, look) {
    const p = camera.position, dir = new THREE.Vector3(), hit = new THREE.Vector3(), ray = new THREE.Ray();
    let len = 0;
    if (focus) { dir.copy(focus).sub(p); len = dir.length(); ray.set(p, dir.divideScalar(len || 1)); }
    // Rumah di tengah kampung cuma dibuka kalau kameranya di dalam; dari luar
    // dindingnya utuh dan perabotnya tidak perlu digambar.
    for (const h of this.houses) { h.inside = h.box.containsPoint(p); for (const f of h.furniture) f.visible = h.inside; }
    for (const w of this.walls) {
      const out = new THREE.Vector3().subVectors(p, w.c).dot(w.n) < 0.12;
      const between = focus && ray.intersectBox(w.box, hit) && hit.distanceTo(p) < len - 0.15;
      const near = w.box.distanceToPoint(p) < 0.15;
      const hide = w.house && !w.house.inside ? false : !!((out && (!focus || between || near || w.n.y < 0)) || between || near);
      if (hide === w.hidden) continue;
      w.hidden = hide;
      for (const e of w.meshes) {
        if (hide && !e.ghost) {
          const g = (m) => { const c = m.clone(); c.colorWrite = false; c.depthWrite = false; c.transparent = false; c.userData = { ...m.userData }; return c; };
          e.ghost = Array.isArray(e.solid) ? e.solid.map(g) : g(e.solid);
        }
        e.m.material = hide ? e.ghost : e.solid;
        if (look) { if (hide) look.noAO.add(e.m); else look.noAO.delete(e.m); }
      }
    }
    return this;
  }
}

/**
 * Muat dunia dari berkas layout. null kalau layout-nya belum ada.
 * skip(entri): buang sebagian, mis. mobil parkir di jalur yang mau dipakai lalu lintas.
 */
export async function loadWorld(layout = 'glb/city/layout.json', base = 'glb', { skip, merge = !/kampung/.test(layout) } = {}) {
  const list = await loadJSON(layout);
  if (!list) return null;
  const items = Array.isArray(list) ? list : list.items ?? list.objects ?? [];
  const w = new World(layout); await w.addLayout(skip ? items.filter((e) => !skip(e)) : items, base, { merge });
  w.entries = items; // lengkap, termasuk yang dilewati, untuk addLayoutTraffic
  return w;
}

/** Muat satu set interior. */
export async function loadSet(name, base = 'glb', { merge = name === 'kantor', keep } = {}) {
  const w = await new World(name).addSet(`${base}/sets/${name}.glb`, undefined, { merge, keep });
  if (w.missing.length) return null;
  if (name === 'kantor') await officeView(w, base);
  return w;
}

// Pemandangan di luar jendela kantor: gedung Jakarta dilihat dari lantai 18.
async function officeView(w, base) {
  const y = -58, z = w.box.min.z, at = (asset, x, d, rotY = 0) => ({ asset, pos: [x, y, z - d], rotY });
  const { marks, lampPoints, box } = w; w.marks = new Map(); w.lampPoints = [];
  await w.addLayout([
    at('tower_a', -46, 70), at('tower_c', -14, 110, 0.4), at('tower_e', 20, 84), at('tower_g', 58, 96, 0.3), at('tower_b', -88, 130), at('tower_h', 4, 190), at('tower_j', -48, 210, 0.2),
    at('tower_k', 44, 230), at('tower_d', 98, 180), at('tower_monas', -20, 330), at('tower_f', -120, 250), at('mid_office', -26, 46), at('mid_apartment', 30, 40), at('mid_rusun', 2, 62), at('mid_office', 74, 58), at('mid_kos', -58, 40),
  ], base);
  Object.assign(w, { marks, lampPoints, box }); w.missing = [];
}


/**
 * Garis jalan setapak kampung: { sawah: [[x, z], ...], ... } siap untuk
 * actor.walk() atau crowd.addWalkers(). Tinggi tanahnya dari groundFrom().
 */
export async function loadPaths(url = 'glb/city/kampung_ground.json') {
  const j = await loadJSON(url);
  return Object.fromEntries(Object.entries(j?.paths ?? {}).map(([k, l]) => [k, l.map((p) => [p[0], p[p.length - 1]])]));
}
