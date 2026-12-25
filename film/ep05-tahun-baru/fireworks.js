// fireworks.js: kembang api. Semuanya fungsi murni dari t: tiap percikan dihitung ulang dari
// jadwalnya sendiri di shader, jadi frame boleh dirender lompat-lompat dan hasilnya tetap sama.
//
//   const show = fireworks(s, [{ at: 3, pos: [-10, 52, -70], kind: 'peony', color: '#FF7A5C', size: 14 }]);
//
// at = detik MELETUS (bukan meluncur), pos = titik letusan, size = jari-jari mekarnya (m).
import * as THREE from 'three';
import { mulberry, ss } from '/core/lib.js';
import { sound } from './shared.js';

const D = Math.PI / 180, SEG = 9;
const V = (x) => new THREE.Vector3(...x);

/** n: jumlah percikan; k: seberapa cepat ngerem; g: berat jatuhnya; tail: detik panjang ekor; wide: tebal garis. */
const KIND = {
  peony: { n: 130, life: 2.0, k: 2.6, g: 1.0, tail: 0.32, wide: 1 },
  ring: { n: 46, life: 1.8, k: 2.6, g: 0.9, tail: 0.24, wide: 1.25 },
  palm: { n: 22, life: 2.4, k: 1.9, g: 1.7, tail: 0.75, wide: 2.1 },
  willow: { n: 95, life: 3.4, k: 2.3, g: 1.5, tail: 1.1, wide: 0.95 },
  small: { n: 40, life: 1.2, k: 3.2, g: 1.2, tail: 0.22, wide: 1.1 },
};

/** Arah tersebar rata di bola; acak sedikit supaya nggak kelihatan kayak pola matematika. */
function dirs(kind, n, rnd) {
  const tilt = new THREE.Quaternion().setFromEuler(new THREE.Euler(-(18 + rnd() * 26) * D, 0, (rnd() - 0.5) * 60 * D));
  return Array.from({ length: n }, (_, i) => {
    if (kind === 'ring') { const a = (i / n) * Math.PI * 2; return new THREE.Vector3(Math.cos(a), 0, Math.sin(a)).applyQuaternion(tilt); }
    const y = 1 - 2 * (i + 0.5) / n, a = i * 2.39996 + rnd() * 0.35, r = Math.sqrt(1 - y * y);
    const v = new THREE.Vector3(Math.cos(a) * r, y, Math.sin(a) * r);
    if (kind === 'palm') v.y = v.y * 0.6 + 0.35;
    return v.normalize().multiplyScalar(0.9 + 0.16 * rnd());
  });
}

const VERT = /* glsl */`
  attribute vec3 center, dir, colA, colB; attribute vec4 clock, phys; // clock: meletus, umur, ekor, acak. phys: rem, jatuh, tebal, jenis
  uniform float time; varying vec3 vC; varying vec2 vQ; varying float vA;
  vec3 where(float u){
    if (phys.w > .5) { float x = clamp(1. + u / clock.y, 0., 1.), up = 1. - (1. - x) * (1. - x); // roket: dir = titik luncurnya
      return mix(dir, center, up) + vec3(sin(x * 19. + clock.w * 9.) * .12 * (1. - x), 0., 0.); }
    float e = 1. - exp(-phys.x * max(u, 0.)), v = max(u, 0.);
    return center + dir * e - vec3(0., phys.y * (v - e / phys.x), 0.);
  }
  void main(){
    float u = time - clock.x, s = position.y, on = 1.;
    if (phys.w > .5) on = step(-clock.y, u) * (1. - smoothstep(0., .22, u)); else on = step(0., u) * step(u, clock.y);
    float uh = phys.w > .5 ? min(u, 0.) : u, len = clock.z * (phys.w > .5 ? 1. : smoothstep(0., .5, u));
    float ub = phys.w > .5 ? max(uh - s * len, -clock.y) : max(uh - s * len, 0.);
    vec3 p = where(ub), q = where(ub + .02);
    vec3 view = normalize(cameraPosition - p), along = q - p; along = length(along) < 1e-5 ? vec3(0., 1., 0.) : normalize(along);
    vec3 side = normalize(cross(along, view)); float dist = length(cameraPosition - p);
    float age = clamp(u / clock.y, 0., 1.), tw = phys.w > .5 ? 1. : mix(1., .45 + .55 * step(.4, fract(sin(floor(time * 15.) * 12.9 + clock.w * 78.2) * 437.5)), smoothstep(.55, .9, age));
    // Kepalanya bulat gemuk, ekornya meruncing. Tebalnya ikut jarak supaya yang jauh nggak jadi benang.
    float w = phys.z * dist * .0033 * (1. - .8 * s) * (1. - .5 * age) * (phys.w > .5 ? .6 : .55 + .45 * smoothstep(0., .25, u));
    p += side * position.x * w + along * (1. - smoothstep(0., .02, s)) * w;
    vQ = position.xy; vC = mix(colA, colB, phys.w > .5 ? s : smoothstep(.02, .2, age + s * .1));
    vA = on * tw * (phys.w > .5 ? .8 : 1. - smoothstep(.62, 1., age)) * pow(1. - s, 1.35);
    gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
  }`;
const FRAG = 'varying vec3 vC; varying vec2 vQ; varying float vA; void main(){ float e = 1. - vQ.x * vQ.x; if (vA < .004) discard; gl_FragColor = vec4(vC * (.75 + .9 * e * e * (1. - vQ.y)) * smoothstep(0., .45, e) * vA, 1.); }';

function sparkMesh(rows) {
  const g = new THREE.InstancedBufferGeometry(), pos = [], idx = [];
  for (let i = 0; i <= SEG; i++) { const s = i === 0 ? 0 : 0.02 + 0.98 * ((i - 1) / (SEG - 1)); pos.push(-1, s, 0, 1, s, 0); if (i < SEG) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); }
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.instanceCount = rows.length;
  for (const [k, n] of [['center', 3], ['dir', 3], ['colA', 3], ['colB', 3], ['clock', 4], ['phys', 4]]) g.setAttribute(k, new THREE.InstancedBufferAttribute(Float32Array.from(rows.flatMap((r) => r[k])), n));
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { time: { value: 0 } }, vertexShader: VERT, fragmentShader: FRAG });
  return finish(new THREE.Mesh(g, m), 42);
}
// lookReady: look.js nggak usah masang rasa clay ke sini. noAO: kedalamannya memang nggak ditulis.
const finish = (m, order) => { m.frustumCulled = false; m.renderOrder = order; m.userData.noAO = m.userData.lookReady = true; return m; };

const PUFF = /* glsl */`
  attribute vec3 center, tint; attribute vec4 clock; // clock: mulai, umur, ukuran, acak
  uniform float time, amount; uniform vec2 wind; varying vec2 vQ; varying float vA, vS, vL; varying vec3 vT;
  void main(){
    float u = time - clock.x, a = clamp(u / clock.y, 0., 1.), size = clock.z * (.45 + .75 * (1. - exp(-u * .55)));
    vec3 p = center + vec3(wind.x * u, wind.y * u, 0.);
    vec3 r = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]), up = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);
    p += (r * position.x * 1.25 + up * position.y) * size;
    vQ = position.xy; vS = clock.w; vT = tint; vL = exp(-max(u, 0.) * 1.5); vA = amount * step(0., u) * smoothstep(0., .5, u) * (1. - smoothstep(.35, 1., a));
    gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.);
  }`;
const PUFF_FRAG = /* glsl */`
  varying vec2 vQ; varying float vA, vS, vL; varying vec3 vT; uniform float time; uniform vec3 body;
  float h(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
  float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1,0)), f.x), mix(h(i+vec2(0,1)), h(i+vec2(1,1)), f.x), f.y); }
  void main(){
    vec2 q = vQ * 1.6 + vS * 17. + vec2(time * .03, -time * .02); float d = n(q) * .6 + n(q * 2.3 + 4.) * .4;
    float m = smoothstep(.12, .5, d * 1.15 - dot(vQ, vQ) * .85 + .08);
    gl_FragColor = vec4(body + vT * vL * .5, m * vA);
  }`;

/** Gumpalan asap yang hanyut. rows: { center, at, life, size, tint, seed }. */
export function smoke(rows, { amount = 0.3, body = '#6A629C', wind = [0.5, 0.12] } = {}) {
  const g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.instanceCount = rows.length;
  const put = (k, n, f) => g.setAttribute(k, new THREE.InstancedBufferAttribute(Float32Array.from(rows.flatMap(f)), n));
  put('center', 3, (r) => r.center); put('tint', 3, (r) => r.tint ?? [0, 0, 0]); put('clock', 4, (r) => [r.at, r.life, r.size, r.seed]);
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { time: { value: 0 }, amount: { value: amount }, wind: { value: new THREE.Vector2(...wind) }, body: { value: new THREE.Color(body) } }, vertexShader: PUFF, fragmentShader: PUFF_FRAG });
  return finish(new THREE.Mesh(g, m), 40);
}

/** Langit sesudah pesta: asap tipis sisa semuanya, tanpa letusan. */
export function leftoverSmoke(s, { center = [0, 46, -72], spread = [46, 15, 10], count = 13, amount = 0.2, seed = 5, wind = [0.9, 0.1], size = 13 } = {}) {
  const rnd = mulberry(seed), near = (i) => center[i] + (rnd() * 2 - 1) * spread[i];
  const m = smoke(Array.from({ length: count }, () => ({ center: [near(0), near(1), near(2)], at: -14 - rnd() * 6, life: 90, size: size * (0.7 + rnd() * 0.7), seed: rnd() })), { amount, wind });
  s.group.add(m); s.every((t) => { m.material.uniforms.time.value = t; }); return m;
}

/**
 * Pasang satu pertunjukan ke adegan. bursts: { at, pos, kind, color, core, size, power, rise, from, quiet, cue }.
 * focus: titik yang disinari (tempat duduk mereka). light: seberapa kuat pantulannya ke orang dan atap.
 */
export function fireworks(s, bursts, { seed = 31, focus = [-0.5, 9.2, -7.2], light = 1, ambient = 0.5, puffs = 0.15, cues = true } = {}) {
  const rnd = mulberry(seed), rows = [], clouds = [];
  const list = bursts.map((b, i) => {
    const kind = b.kind ?? 'peony', K = { ...KIND[kind], ...(b.life ? { life: b.life } : null) }, size = b.size ?? 12, rise = b.rise ?? 1.1, pos = V(b.pos);
    const col = new THREE.Color(b.color ?? '#FFB45C'), core = new THREE.Color(b.core ?? '#FFF0CC'), hot = b.power ?? 1;
    const from = b.from ? V(b.from) : pos.clone().add(new THREE.Vector3((rnd() - 0.5) * 7, -pos.y + 6, 0));
    const add = (n, r, life, cA, cB, wide, tail) => dirs(kind, n, rnd).forEach((d) => {
      const lv = life * (0.82 + 0.18 * rnd()); rows.push({ center: b.pos, dir: d.multiplyScalar(r).toArray(), colA: cA.clone().multiplyScalar(1.5 * hot).toArray(), colB: cB.clone().multiplyScalar(1.9 * hot).toArray(), clock: [b.at, lv, tail, rnd()], phys: [K.k, K.g * size * 0.11, wide, 0] });
    });
    add(K.n, size, K.life, core, col, K.wide, K.tail);
    if (b.inner) add(Math.round(K.n * 0.4), size * 0.5, K.life * 0.8, core, new THREE.Color(b.inner), K.wide, K.tail * 0.8);
    rows.push({ center: b.pos, dir: from.toArray(), colA: core.clone().multiplyScalar(1.6).toArray(), colB: col.clone().multiplyScalar(1.4).toArray(), clock: [b.at, rise, 0.42, rnd()], phys: [1, 0, b.trail ?? (kind === 'small' ? 1.1 : 1.7), 1] });
    // Kilat putih sesaat di titik letusan, terus asapnya ketinggalan.
    for (let k = 0; k < (kind === 'small' ? 1 : 3); k++) clouds.push({ center: [pos.x + (rnd() - 0.5) * size * 0.8, pos.y + (rnd() - 0.6) * size * 0.6, pos.z - 1], at: b.at + 0.1, life: 9, size: size * (0.5 + rnd() * 0.35), tint: col.clone().multiplyScalar(0.8).toArray(), seed: rnd() });
    if (cues && !b.quiet) { if (b.launch ?? kind !== 'small') sound(s, 'firework_launch', Math.max(0, b.at - rise), 0.45 * (b.gain ?? 1)); sound(s, b.cue ?? (kind === 'small' ? 'firework_small' : 'firework_burst'), b.at, (kind === 'small' ? 0.5 : 0.8) * (b.gain ?? 1)); }
    return { at: b.at, dir: pos.clone().sub(V(focus)).normalize(), col, life: K.life, hot: hot * (b.lit ?? (kind === 'small' ? 0.3 : 1)), lamp: i % 2 };
  });
  const sparks = sparkMesh(rows), air = puffs > 0 && clouds.length ? smoke(clouds, { amount: puffs }) : null, group = new THREE.Group();
  group.add(sparks); if (air) group.add(air);
  // Dua lampu bergantian, jadi letusan baru nggak menyeret bayangan letusan sebelumnya.
  const lamps = [0, 1].map(() => {
    const l = new THREE.DirectionalLight('#fff', 0), c = l.shadow.camera; l.castShadow = true; l.shadow.mapSize.set(1024, 1024); l.shadow.bias = -0.0002; l.shadow.normalBias = 0.03; l.shadow.radius = 1.6;
    c.left = c.bottom = -5; c.right = c.top = 5; c.near = 1; c.far = 220; l.target.position.set(...focus); group.add(l, l.target); return l;
  });
  const wash = new THREE.HemisphereLight('#fff', '#fff', 0); group.add(wash); s.group.add(group);
  const glow = (b, t) => { const u = t - b.at; return u < 0 ? 0 : ss(Math.min(1, u / 0.07)) * (0.45 * Math.exp(-u * 7) + 0.75 * Math.exp(-(u * 2.3) / b.life)) * (1 - ss(Math.max(0, Math.min(1, (u / b.life - 0.55) / 0.55)))); };
  const cs = new THREE.Color(), dv = new THREE.Vector3();
  const update = (t) => {
    sparks.material.uniforms.time.value = t; if (air) air.material.uniforms.time.value = t;
    const all = new THREE.Color(0, 0, 0); let total = 0;
    lamps.forEach((l, k) => {
      cs.setRGB(0, 0, 0); dv.set(0, 0, 0); let sum = 0;
      for (const b of list) if (b.lamp === k) { const w = glow(b, t) * b.hot; if (w > 0) { cs.r += b.col.r * w; cs.g += b.col.g * w; cs.b += b.col.b * w; dv.addScaledVector(b.dir, w); sum += w; } }
      if (sum < 1e-4) { l.intensity = 0; l.position.set(focus[0], focus[1] + 100, focus[2] + 1); return; }
      l.color.copy(cs).multiplyScalar(1 / sum); l.intensity = 5.6 * light * Math.min(1, sum); dv.normalize(); dv.y = Math.max(dv.y, 0.35); dv.normalize();
      l.position.set(...focus).addScaledVector(dv, 100); l.target.updateMatrixWorld(); all.r += cs.r; all.g += cs.g; all.b += cs.b; total += sum;
    });
    wash.intensity = ambient * light * Math.min(1, total); if (total > 1e-4) wash.color.copy(all).multiplyScalar(1 / total); wash.groundColor.copy(wash.color);
  };
  s.every(update);
  return { group, update, list };
}
