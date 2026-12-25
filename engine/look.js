// look.js: cahaya, langit, kabut, dan olah gambar Rantawa. Lihat README.md.
//
// Urutannya: adegan (MSAA) -> AO -> kabut -> DoF -> bloom -> grade.
// Kabut dikerjakan sesudah AO dan memakai kedalaman, supaya gedung jauh larut
// ke langit dan tidak membawa AO gelapnya ke dalam kabut.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { SimplexNoise } from 'three/addons/math/SimplexNoise.js';
import { mulberry, ss, clamp } from '/core/lib.js';
import { MOODS, merge } from './moods.js';

export { MOODS };
const D = Math.PI / 180;
const FAR = 1600;

// ---------------------------------------------------------------- bayangan
//
// Bayangan bawaan three lebarnya sama di mana-mana. Yang bikin terasa "lampu
// studio" itu bayangan tajam di telapak lalu melembut menjauh, jadi cabang PCF
// diganti PCSS: cari penghalang dulu, lebar saring ikut jaraknya.
// shadowRadius dipakai sebagai lebar penumbra uv per satuan kedalaman.
const PCSS = /* glsl */`
  float ign = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) * 6.2831853;
  vec2 tx = 1.0 / shadowMapSize;
  float search = max(abs(shadowRadius) * 0.05, tx.x * 3.0);
  // Sampel di jarak d cuma sah menghalangi kalau bedanya lebih dari d dibagi
  // lebar cahaya. Tanpa syarat ini lengkung badan membayangi dirinya sendiri.
  float cone = 1.0 / max(abs(shadowRadius), 1e-4);
  float zb = 0.0, nb = 0.0;
  for (int i = 0; i < 28; i++) {
    // Sampel dirapatkan ke tengah. Kalau disebar rata, penghalang yang dekat
    // (telapak kaki di lantai) nyaris tidak pernah kena dan orangnya melayang.
    float r = (float(i) + 0.5) / 28.0, a = float(i) * 2.39996 + ign; r *= r;
    float z = unpackRGBAToDepth(texture2D(shadowMap, shadowCoord.xy + vec2(cos(a), sin(a)) * r * search));
    if (z < shadowCoord.z + dot(slope, vec2(cos(a), sin(a))) * r * search - r * search * cone * .5) { zb += z; nb += 1.0; }
  }
  if (nb > 0.5) {
    float pen = clamp((shadowCoord.z - zb / nb) * abs(shadowRadius), tx.x * 2.0, search);
    shadow = 0.0;
    for (int i = 0; i < 36; i++) {
      float r = sqrt((float(i) + 0.5) / 36.0), a = float(i) * 2.39996 + ign;
      shadow += texture2DCompare(shadowMap, shadowCoord.xy + vec2(cos(a), sin(a)) * r * pen, shadowCoord.z + dot(slope, vec2(cos(a), sin(a))) * r * pen - r * pen * cone * .35);
    }
    shadow = mix(1.0, shadow / 36.0, min(1.0, nb / 3.0));
  }
`;
{
  const src = THREE.ShaderChunk.shadowmap_pars_fragment;
  const a = src.indexOf('#if defined( SHADOWMAP_TYPE_PCF )'), b = src.indexOf('#elif defined( SHADOWMAP_TYPE_PCF_SOFT )');
  // Kemiringan bidang penerima, dihitung dari turunan layar. Tanpa ini matahari
  // rendah membuat jalan datar berbintik, karena saringannya lebar.
  const SLOPE = `vec3 sdx = dFdx(shadowCoord.xyz), sdy = dFdy(shadowCoord.xyz); float sdet = sdx.x * sdy.y - sdx.y * sdy.x;
    vec2 slope = abs(sdet) < 1e-14 ? vec2(0.) : vec2(sdy.y * sdx.z - sdx.y * sdy.z, sdx.x * sdy.z - sdy.x * sdx.z) / sdet;
    slope *= min(1., .5 / max(1e-6, abs(shadowRadius) * length(slope)));
    #ifdef SOFT_RECEIVER
      slope = vec2(0.); // badan melengkung dan bersegi; kemiringan per segitiga malah jadi bercak
    #endif
    bool inFrustum`;
  if (a > 0 && b > a && !src.includes('float ign')) THREE.ShaderChunk.shadowmap_pars_fragment = `${src.slice(0, a).replace('bool inFrustum', SLOPE)}#if defined( SHADOWMAP_TYPE_PCF )\n${PCSS}\n${src.slice(b)}`;
}

// ---------------------------------------------------------------- material

const shared = {
  uWet: { value: 0 }, uRimColor: { value: new THREE.Color() }, uRimPower: { value: 0 }, uTime: { value: 0 },
  uBand: { value: 0 }, uSunInv: { value: 1 / 219 }, uHot: { value: 0 }, uGobo: { value: new THREE.Vector4() }, uGoboDir: { value: new THREE.Vector3(0, 1, 0) },
  uFaceColor: { value: new THREE.Color('#FFE2C8') }, uFacePower: { value: 0 }, uFaceFloor: { value: 0.5 },
};

const wrapLight = (wrap, tint, edge) => 'uniform float uBand;\nvec3 gHot = vec3(0.);\n' + THREE.ShaderChunk.lights_physical_pars_fragment.replace(
  'reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );',
  // Cahaya merambat sedikit melewati batas gelap; di kulit warnanya memerah.
  `float wl = dot( geometryNormal, directLight.direction );
   float w1 = saturate( ( wl + ${wrap} ) / ( 1.0 + ${wrap} ) );
   // Terang dan teduh dipisah tegas, sisanya sedikit lengkung supaya tetap 3D.
   w1 = mix( w1, smoothstep( ${edge[0]}, ${edge[1]}, wl ) * ( .8 + .2 * saturate( wl ) ), uBand );
   // Garis panas di tepi badan yang menghadap cahaya. Batasnya sengaja jelas.
   float hf = 1. - saturate( dot( geometryNormal, geometryViewDir ) );
   gHot += directLight.color * smoothstep( .56, .72, hf ) * smoothstep( .02, .3, wl );
   vec3 soft = mix( vec3( w1 ), pow( vec3( w1 ), ${tint} ), 0.8 );
   reflectedLight.directDiffuse += soft * directLight.color * BRDF_Lambert( material.diffuseColor );`,
);

// Permukaan yang nyaris sejajar cahaya gampang membayangi dirinya sendiri.
// Di situ penghalang yang lebih dekat dari sekian meter diabaikan; batas
// gelapnya sudah dibentuk oleh wrapLight.
const SUN_NEAR = 1, SUN_FAR = 220;
// near: penghalang sedekat ini selalu diabaikan. Dipakai kulit, supaya poni dan
// kerudung tidak mencetak bercak di muka.
const grazing = (meters, near = 0) => THREE.ShaderChunk.lights_fragment_begin.replace(
  'directionalLightShadow.shadowBias,',
  `directionalLightShadow.shadowBias - uSunInv * (${near.toFixed(3)} + ${meters.toFixed(3)} * (1. - smoothstep(.08, .55, dot(geometryNormal, directLight.direction)))),`)
  // Kedalaman lampu sorot tidak lurus; angka ini setara jarak yang sama di sekitar 2 m.
  .replace('vDirectionalShadowCoord[ i ] ) : 1.0;', 'vDirectionalShadowCoord[ i ] ) * goboAt(wPos) : 1.0;')
  .replace('spotLightShadow.shadowBias,', `spotLightShadow.shadowBias - ${(meters * 0.02).toFixed(5)} * (1. - smoothstep(.08, .55, dot(geometryNormal, directLight.direction))),`);

// Seberapa banyak cahaya wajah yang diterima tiap rasa material.
const FACE = { skin: 1, hair: 0.45, soft: 0.38 };

const KIND = {
  skin: { wrap: '0.45', tint: 'vec3(0.88, 1.03, 1.12)', rim: 1.25, hot: 1, edge: ['-.1', '.26'], rough: [0.5, 0.72] },
  hair: { wrap: '0.2', tint: 'vec3(1.0)', rim: 1.0, hot: 0.4, rough: [0.42, 0.75] },
  soft: { wrap: '0.28', tint: 'vec3(1.0)', rim: 1.1, hot: 0.9 },
  leaf: { wrap: '0.5', tint: 'vec3(0.95, 0.8, 1.2)', rim: 0.6 },
  blade: { wrap: '0.5', tint: 'vec3(0.95, 0.8, 1.2)', rim: 0.3 },
  hard: { wrap: '0.12', tint: 'vec3(1.0)', rim: 0.35 },
};
const kindOf = (n) => (/^skin/.test(n) ? 'skin' : /^hair/.test(n) ? 'hair' : /^cloth/.test(n) ? 'soft' : /^blade/.test(n) ? 'blade' : /^(leaf|grass|rice)/.test(n) ? 'leaf' : 'hard');
const tuned = new WeakSet(), blades = new Map();
const bladeOf = (m) => { if (!blades.has(m)) { const c = m.clone(); c.name = `blade_${m.name}`; blades.set(m, c); } return blades.get(m); };

/** Pasang rasa clay ke satu material glTF. Aman dipanggil berkali-kali. */
export function tuneMaterial(m) {
  if (tuned.has(m) || !m.isMeshStandardMaterial) return m;
  tuned.add(m);
  const name = m.name || '', kind = kindOf(name), K = KIND[kind];
  if (K.rough) m.roughness = clamp(m.roughness, ...K.rough);
  if (/^eye/.test(name)) m.roughness = Math.min(m.roughness, 0.22);
  if (/^glass/.test(name)) { m.roughness = Math.min(m.roughness, 0.16); m.envMapIntensity = 1.6; m.userData.noCast = m.transparent || /frost|clear|window|louver|blue/.test(name); }
  if (/^water/.test(name)) { m.roughness = 0.12; m.envMapIntensity = 1.5; m.userData.noCast = true; }
  if (/^glow/.test(name)) {
    m.userData.glow = { color: (m.emissive.getHex() ? m.emissive : m.color).clone(), base: m.emissive.getHex() ? clamp(m.emissiveIntensity, 1, 3) : 1.6 };
    m.userData.noCast = m.transparent;
  }
  const face = /^eye/.test(name) ? 0.8 : FACE[kind] ?? 0;
  const water = /^water/.test(name), wettable = kind === 'hard' && !/^(glass|glow|eye|water|paper|screen)/.test(name);
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, shared);
    sh.fragmentShader = (kind === 'hard' ? '' : '#define SOFT_RECEIVER\n') + sh.fragmentShader
      .replace('void main() {', `uniform float uWet, uRimPower, uTime, uFacePower, uFaceFloor, uHot, uSunInv; uniform vec3 uRimColor, uFaceColor, uGoboDir; uniform vec4 uGobo;
        float h21(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
        // Cetakan bayangan di jalur matahari: 1 = kusen jendela, 2 = daun.
        // uGobo: jenis, ukuran (m), pekat, geser.
        float goboAt(vec3 p){
          if (uGobo.x < .5) return 1.;
          vec3 a = normalize(cross(vec3(0., 1., 0.), uGoboDir)), b = cross(uGoboDir, a);
          vec2 q = vec2(dot(p, a), dot(p, b)) / uGobo.y + uGobo.w; float m;
          if (uGobo.x < 1.5) { vec2 f = abs(fract(q * vec2(1., .62)) - .5), bar = abs(fract(q * vec2(2., 1.24)) - .5);
            m = smoothstep(.40, .385, f.x) * smoothstep(.42, .405, f.y) * smoothstep(.035, .055, .5 - bar.x) * smoothstep(.03, .05, .5 - bar.y); }
          else { q += .05 * vec2(sin(uTime * .9), cos(uTime * .7)); m = smoothstep(.43, .5, vn(q) * .62 + vn(q * 2.9 + 7.) * .38); }
          return mix(1., m, uGobo.z * ${kind === 'hard' ? '1.' : '.0'});
        }
        void main() {`)
      .replace('#include <lights_fragment_begin>', grazing(kind === 'hard' ? 0.1 : 0.34, kind === 'skin' ? 0.17 : 0))
      .replace('#include <lights_physical_pars_fragment>', wrapLight(K.wrap, K.tint, K.edge ?? ['-.03', '.12']))
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        vec3 wPos = (vec4(-vViewPosition, 0.) * viewMatrix).xyz + cameraPosition;
        ${kind === 'blade' ? `// Helai tipis diterangi seperti hamparan; arah helainya sendiri bikin petak sawah belang.
          normal = normalize(mix(normal, (viewMatrix * vec4(0., 1., 0., 0.)).xyz, .75));` : ''}
        ${water ? `{ // riak: normal digoyang dua lapis derau yang berlawanan arah
          vec2 q = wPos.xz; float e = .06;
          #define RIP(p) (vn((p)*2.1 + vec2(uTime*.35, uTime*.2)) + .6*vn((p)*4.7 - vec2(uTime*.3, -uTime*.45)))
          vec3 wn = normalize(vec3(RIP(q - vec2(e,0.)) - RIP(q + vec2(e,0.)), 1.6, RIP(q - vec2(0.,e)) - RIP(q + vec2(0.,e))));
          float up = smoothstep(.6, .9, inverseTransformDirection(normal, viewMatrix).y);
          normal = normalize(mix(normal, (viewMatrix * vec4(wn, 0.)).xyz, up * exp(-length(vViewPosition) * .03)));
        }` : ''}
        ${wettable ? `if (uWet > 0.) {
          float up = smoothstep(.7, .95, inverseTransformDirection(normal, viewMatrix).y) * uWet;
          float pud = smoothstep(.42, .62, vn(wPos.xz * .9) * .7 + vn(wPos.xz * 2.7) * .3);
          diffuseColor.rgb *= mix(1., mix(.72, .5, pud), up);
          roughnessFactor = mix(roughnessFactor, mix(.45, .08, pud), up);
        }` : ''}`)
      .replace('#include <opaque_fragment>', `${face ? `{
          // Cahaya muka: menempel ke kamera, dan cuma mengisi yang masih gelap,
          // jadi sisi yang sudah kena matahari tidak ikut pucat.
          float fk = .35 + .65 * saturate(dot(normal, normalize(vec3(-.38, .42, .82))) * .75 + .25);
          float lum = dot(outgoingLight, vec3(.3, .59, .11)) / max(.02, dot(diffuseColor.rgb, vec3(.3, .59, .11)));
          outgoingLight += diffuseColor.rgb * uFaceColor * uFacePower * ${face.toFixed(2)} * fk * (1. - smoothstep(0., uFaceFloor * 2., lum));
        }` : ''}
        {
          float fr = pow(1. - saturate(dot(normal, geometryViewDir)), 3.);
          float sky = .35 + .65 * saturate(inverseTransformDirection(normal, viewMatrix).y * .5 + .5);
          outgoingLight += uRimColor * diffuseColor.rgb * fr * sky * uRimPower * ${K.rim.toFixed(2)};
          ${K.hot ? `outgoingLight += gHot * mix(diffuseColor.rgb, vec3(1., .93, .8), .35) * uHot * ${K.hot.toFixed(2)};` : ''}
        }
        #include <opaque_fragment>`);
  };
  m.customProgramCacheKey = () => `rantawa2_${kind}_${+water}${+wettable}_${face}`;
  m.needsUpdate = true;
  return m;
}

// ------------------------------------------------------------------ langit

const SKY_FN = /* glsl */`
  uniform vec3 zenith, horizon, groundC, glowC, sunDir; uniform float glowPower;
  vec3 skyBase(vec3 d){
    vec3 c = d.y >= 0. ? mix(horizon, zenith, 1. - pow(1. - clamp(d.y, 0., 1.), 2.6)) : mix(horizon, groundC, clamp(-d.y * 5., 0., 1.));
    float s = max(0., dot(d, sunDir));
    return mix(c, glowC, clamp((pow(s, 5.) * .45 * (1. - .6 * abs(d.y)) + pow(s, 40.) * .5) * glowPower, 0., 1.));
  }`;

const skyMaterial = () => new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false, toneMapped: false,
  uniforms: {
    zenith: { value: new THREE.Color() }, horizon: { value: new THREE.Color() }, groundC: { value: new THREE.Color() }, glowC: { value: new THREE.Color() },
    sunDir: { value: new THREE.Vector3(0, 1, 0) }, glowPower: { value: 0 }, cloud: { value: 0 }, lit: { value: new THREE.Color() }, shade: { value: new THREE.Color() }, stars: { value: 0 }, time: { value: 0 },
  },
  vertexShader: 'varying vec3 vD; void main(){ vD = (modelMatrix * vec4(position, 0.)).xyz; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position.z = gl_Position.w * .999999; }',
  fragmentShader: `
    varying vec3 vD; uniform float cloud, stars, time; uniform vec3 lit, shade; ${SKY_FN}
    float h(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
    float n3(vec3 x){ vec3 i = floor(x), f = fract(x); f = f*f*(3.-2.*f);
      return mix(mix(mix(h(i), h(i+vec3(1,0,0)), f.x), mix(h(i+vec3(0,1,0)), h(i+vec3(1,1,0)), f.x), f.y),
                 mix(mix(h(i+vec3(0,0,1)), h(i+vec3(1,0,1)), f.x), mix(h(i+vec3(0,1,1)), h(i+vec3(1,1,1)), f.x), f.y), f.z); }
    float fbm(vec3 p){ float a = .5, s = 0.; for (int i = 0; i < 5; i++) { s += a * n3(p); p = p * 2.07 + 11.3; a *= .5; } return s; }
    // Awan gumpal: tepinya membulat, bukan serabut, biar senada dengan clay.
    float puff(vec3 d){ vec3 q = vec3(d.x, d.y * 2.3, d.z) * 2.6 + vec3(time * .006, 0., time * .003);
      float big = fbm(q), det = fbm(q * 3.1 + 4.); return big + (det - .5) * .22; }
    void main(){
      vec3 d = normalize(vD), c = skyBase(d);
      if (stars > 0. && d.y > 0.) {
        vec3 g = d * 130., id = floor(g); float r = h(id);
        float s = smoothstep(.09, 0., length(fract(g) - .5 - (vec3(h(id + 3.), h(id + 5.), h(id + 7.)) - .5) * .7) - .02) * step(.985, r);
        c += vec3(.9, .92, 1.) * s * (.3 + .7 * h(id + 9.)) * smoothstep(.02, .3, d.y) * stars;
        float m = dot(d, sunDir); c = mix(c, vec3(.98, .95, .84), smoothstep(.99935, .9995, m)); }
      if (cloud > 0. && d.y > -.05) {
        float th = mix(.66, .36, cloud), v = puff(d), a = smoothstep(th, th + .075, v) * smoothstep(-.02, .12, d.y);
        float up = puff(normalize(d + sunDir * .07 + vec3(0., .05, 0.)));
        float light = clamp(.55 + (v - up) * 4.5, 0., 1.);
        c = mix(c, mix(mix(shade, lit, light), horizon, .5 * (1. - smoothstep(.0, .35, d.y))), a * .92);
      }
      gl_FragColor = vec4(c * 1.16, 1.);
    }`,
});

// ------------------------------------------------------------------- hujan

function makeRain() {
  const N = 5200, rnd = mulberry(77), g = new THREE.InstancedBufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0], 3));
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('seed', new THREE.InstancedBufferAttribute(Float32Array.from({ length: N * 4 }, () => rnd()), 4));
  g.instanceCount = N;
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide,
    uniforms: { time: { value: 0 }, amount: { value: 0 }, color: { value: new THREE.Color('#EAF0F2') } },
    vertexShader: `attribute vec4 seed; uniform float time; varying float vA; varying vec2 vQ;
      void main(){
        // Kotak 14 m yang digulung mengikuti kamera, jadi hujannya diam di dunia.
        vec3 B = vec3(14., 10., 14.); float sp = 8.5 + seed.w * 2.5;
        vec3 p = seed.xyz * B; p.y -= time * sp; p.x += time * .6;
        p = mod(p - cameraPosition, B) - B * .5 + cameraPosition;
        vec3 fall = normalize(vec3(.6 / sp, -1., 0.)), view = normalize(p - cameraPosition), side = normalize(cross(fall, view));
        float dist = length(p - cameraPosition);
        vec3 w = p + side * position.x * (.0022 + .0006 * dist) - fall * position.y * (.13 + .09 * seed.w);
        vA = smoothstep(.5, 1.6, dist) * (1. - smoothstep(5., 7., dist)); vQ = position.xy;
        gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.);
      }`,
    fragmentShader: `uniform float amount; uniform vec3 color; varying float vA; varying vec2 vQ;
      void main(){ gl_FragColor = vec4(color, .34 * amount * vA * (1. - vQ.x * vQ.x) * sin(3.1416 * vQ.y)); }`,
  });
  const mesh = new THREE.Mesh(g, m);
  mesh.frustumCulled = false; mesh.renderOrder = 50; mesh.name = 'rain'; mesh.userData.noAO = true;
  return mesh;
}

// Debu yang melayang kena cahaya. Sedikit saja, cuma supaya udaranya terasa ada.
function makeMotes() {
  const N = 260, rnd = mulberry(501), g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(Array.from({ length: N * 3 }, () => rnd()), 3));
  g.setAttribute('seed', new THREE.Float32BufferAttribute(Array.from({ length: N }, () => rnd()), 1));
  const m = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    uniforms: { time: { value: 0 }, amount: { value: 0 }, px: { value: 1 }, color: { value: new THREE.Color() } },
    vertexShader: `attribute float seed; uniform float time, px; varying float vA;
      void main(){
        vec3 B = vec3(5., 3.4, 5.), p = position * B + vec3(sin(time * .31 + seed * 40.) * .18 + time * .05, sin(time * .23 + seed * 90.) * .12 + time * .03, cos(time * .27 + seed * 60.) * .18);
        p = mod(p - cameraPosition, B) - B * .5 + cameraPosition;
        vec4 v = viewMatrix * vec4(p, 1.); float d = -v.z;
        vA = smoothstep(.5, 1., d) * (1. - smoothstep(1.9, 2.4, d)) * (.35 + .65 * sin(time * (.5 + seed) + seed * 70.) * .5 + .3);
        gl_PointSize = px * (5. + 9. * seed * seed) / max(d, .5); gl_Position = projectionMatrix * v;
      }`,
    fragmentShader: `uniform float amount; uniform vec3 color; varying float vA;
      void main(){ float r = length(gl_PointCoord - .5) * 2.; gl_FragColor = vec4(color * 1.2, smoothstep(1., .35, r) * vA * amount); }`,
  });
  const p = new THREE.Points(g, m); p.frustumCulled = false; p.renderOrder = 49; p.name = 'motes'; p.visible = false; p.userData.noAO = true;
  return p;
}

// ------------------------------------------------------------------- pass

const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }';
const quad = (uniforms, fragmentShader) => new FullScreenQuad(new THREE.ShaderMaterial({ uniforms, vertexShader: VS, fragmentShader, depthTest: false, depthWrite: false }));
const U = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, { value: v }]));

const COMPOSITE = `
  #include <packing>
  varying vec2 vUv; uniform sampler2D tColor, tDepth, tAO;
  uniform float aoAmt, focus, aper, maxCoc, near, far, hStart, hLen, hMax, hHeight, hSun; uniform vec3 aoTint, camPos;
  uniform mat4 projInv, camWorld; ${SKY_FN}
  void main(){
    float d = texture2D(tDepth, vUv).x, z = -perspectiveDepthToViewZ(d, near, far);
    vec4 v = projInv * vec4(vUv * 2. - 1., d * 2. - 1., 1.); vec3 ray = (camWorld * vec4(v.xyz / v.w, 0.)).xyz;
    float dist = length(ray); ray /= dist;
    vec3 c = texture2D(tColor, vUv).rgb;
    bool sky = d >= .99999;
    if (!sky) {
      float ao = mix(1., texture2D(tAO, vUv).r, aoAmt * (1. - smoothstep(35., 90., dist)));
      // Sudut yang gelap condong ke cokelat hangat, bukan abu-abu.
      c *= mix(mix(aoTint * 1.4, vec3(1.), ao), vec3(1.), ao);
      if (hMax > 0.) {
        float y = camPos.y + ray.y * dist, hf = exp(-max(0., min(y, camPos.y) ) / hHeight);
        float f = hMax * (1. - exp(-pow(max(0., dist - hStart) / hLen, 1.15) * mix(.55, 1., hf)));
        vec3 hz = skyBase(normalize(vec3(ray.x, max(ray.y, 0.) * .35 + .01, ray.z)));
        hz = mix(horizon, hz, .5 + .5 * hSun) * 1.16;
        c = mix(c, hz, f);
      }
    }
    gl_FragColor = vec4(min(c, vec3(30.)), clamp(aper * (1. / focus - 1. / (sky ? far : z)), -maxCoc, maxCoc));
  }`;

const GATHER = `
  varying vec2 vUv; uniform sampler2D tIn; uniform vec2 res; uniform float maxCoc;
  void main(){
    vec4 c0 = texture2D(tIn, vUv); float a0 = abs(c0.a);
    // Kalau piksel ini tajam dan sekitarnya tidak ada latar depan kabur, lewati.
    float near = 0.; for (int i = 0; i < 6; i++) { float a = float(i) * 1.0472; near = max(near, -texture2D(tIn, vUv + vec2(cos(a), sin(a)) * maxCoc * .6 / res).a); }
    if (max(a0, near) < .6) { gl_FragColor = vec4(c0.rgb, 1.); return; }
    vec3 acc = c0.rgb / (a0*a0 + 1.); float ws = 1. / (a0*a0 + 1.), R = max(a0, near) + 1.;
    float rot = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) * 6.2831853;
    for (int i = 0; i < 56; i++) {
      float r = R * sqrt((float(i) + .5) / 56.), th = float(i) * 2.39996 + rot;
      vec4 s = texture2D(tIn, vUv + vec2(cos(th), sin(th)) * r / res); float sa = abs(s.a);
      if (s.a > c0.a) sa = min(sa, a0);
      float w = smoothstep(r - 1.5, r + .5, sa) / (sa*sa + 1.);
      acc += s.rgb * w; ws += w;
    }
    gl_FragColor = vec4(acc / ws, 1.);
  }`;

const FINISH = `
  varying vec2 vUv; uniform sampler2D tIn; uniform float exposure, warmth, saturation, contrast, vignette, grain, aspect, seed; uniform vec3 black, white, cream; uniform vec2 texel;
  vec3 neutral(vec3 c){
    const float S = .76, Ds = .15; float x = min(c.r, min(c.g, c.b)), o = x < .08 ? x - 6.25 * x * x : .04; c -= o;
    float p = max(c.r, max(c.g, c.b)); if (p < S) return c;
    float d = 1. - S, np = 1. - d * d / (p + d - S); c *= np / p; return mix(c, vec3(np), 1. - 1. / (Ds * (p - np) + 1.));
  }
  float h12(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
  void main(){
    // Kanvas lebih kecil dari buffer dalam, jadi dirata-rata 4 titik.
    vec3 c = .25 * (texture2D(tIn, vUv + texel * vec2(.25, .25)).rgb + texture2D(tIn, vUv + texel * vec2(-.25, .25)).rgb + texture2D(tIn, vUv + texel * vec2(.25, -.25)).rgb + texture2D(tIn, vUv + texel * vec2(-.25, -.25)).rgb);
    c = neutral(max(c * exposure, 0.));
    c = mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c));
    c = mix(vec3(.5), c, contrast);
    float l = dot(c, vec3(.2126, .7152, .0722)); c = mix(vec3(l), c, saturation);
    c *= vec3(1. + warmth, 1., 1. - warmth * 1.5);
    // Bagian terangnya krem, bukan putih kertas.
    c = mix(c, c * cream, smoothstep(.25, .95, l));
    vec2 d = vUv - .5; d.x *= mix(1., aspect, .5); c *= 1. - vignette * smoothstep(.25, .8, length(d));
    // Hitam dan putih murni tidak dipakai: ujungnya dilandaikan lalu dipetakan.
    c = clamp(c, 0., 1.3); c = c - max(vec3(0.), c - .9) * .5; c = min(c, 1.);
    c = black + c * (white - black);
    c += (h12(gl_FragCoord.xy + seed * 61.7) - .5) * grain;
    gl_FragColor = vec4(c, 1.);
  }`;

// ------------------------------------------------------------------- look

/**
 * makeLook(renderer, scene, camera, { width, height, mood, ssaa, shadowSize, grain, hazeLen })
 * hazeLen: pengali jarak kabut. Kampung memakai 2.2 supaya bukitnya tetap terbaca.
 * Panggil sesudah atau sebelum dunia dimuat; mesh baru disiapkan otomatis.
 */
export function makeLook(renderer, scene, camera, opt = {}) {
  const W = opt.width ?? renderer.domElement.width, H = opt.height ?? renderer.domElement.height;
  const S = opt.ssaa ?? 1.5, w = Math.round(W * S), h = Math.round(H * S);
  const shadowSize = opt.shadowSize ?? 4096;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.localClippingEnabled = true; // rambut di bawah helm dipotong bidang
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.info.autoReset = false;
  camera.near = opt.near ?? 0.08; camera.far = FAR; camera.updateProjectionMatrix();
  scene.fog = null; scene.background = null;

  const rig = new THREE.Group(); rig.name = 'look';
  const sun = new THREE.DirectionalLight(); sun.castShadow = true;
  sun.shadow.mapSize.set(shadowSize, shadowSize);
  sun.shadow.bias = -0.0002; sun.shadow.normalBias = 0.022;
  const hemi = new THREE.HemisphereLight(), fill = new THREE.DirectionalLight();
  // Lampu ruangan: spot lebar dari langit-langit, satu-satunya lampu selain
  // matahari yang membuat bayangan.
  const key = new THREE.SpotLight('#fff', 0, 14, 80 * D, 1, 1.4);
  key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.02; key.shadow.camera.near = 0.08;
  key.visible = false;
  // Lampu gang menyorot ke bawah saja. Lampu titik tanpa bayangan akan
  // menembus atap dan menerangi genteng dari dalam.
  const lamps = Array.from({ length: opt.lamps ?? 6 }, () => { const l = new THREE.SpotLight('#FFC98A', 0, 9, 80 * D, 0.85, 1.5); l.visible = false; return l; });
  rig.add(sun, sun.target, hemi, fill, fill.target, key, key.target, ...lamps, ...lamps.map((l) => l.target));
  scene.add(rig);

  const dome = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 32), skyMaterial());
  dome.name = 'sky'; dome.frustumCulled = false; dome.renderOrder = -1000; dome.userData.noAO = true;
  dome.castShadow = dome.receiveShadow = false; dome.userData.lookReady = true;
  rig.add(dome);
  const rain = makeRain(); rain.visible = false; rain.userData.lookReady = true; rig.add(rain);
  const motes = makeMotes(); motes.userData.lookReady = true; rig.add(motes);

  // --- target ---
  const half = { type: THREE.HalfFloatType };
  const rt = new THREE.WebGLRenderTarget(w, h, { ...half, samples: 4, depthTexture: new THREE.DepthTexture(w, h, THREE.FloatType) });
  const rtA = new THREE.WebGLRenderTarget(w, h, half), rtB = new THREE.WebGLRenderTarget(w, h, half);
  const aoW = Math.round(w * 0.6), aoH = Math.round(h * 0.6);
  const ao = new GTAOPass(scene, camera, aoW, aoH);
  ao.output = GTAOPass.OUTPUT.Off;
  ao.updateGtaoMaterial({ radius: 0.5, distanceExponent: 1.3, thickness: 1, scale: 1.35, distanceFallOff: 0.7, samples: 16 });
  ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 7, rings: 2, samples: 16 });
  {
    // Tekstur derau bawaan GTAOPass diisi Math.random; diganti ber-seed supaya
    // render ulang identik.
    const sx = new SimplexNoise({ random: mulberry(20261225) }), t = ao.pdNoiseTexture, n = t.image.width, d = t.image.data;
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) for (let c = 0; c < 4; c++) d[(i * n + j) * 4 + c] = (sx.noise(i + (c & 1) * n, j + (c >> 1) * n) * 0.5 + 0.5) * 255;
    t.needsUpdate = true;
  }
  const bloom = new UnrealBloomPass(new THREE.Vector2(w / 2, h / 2), 0.2, 0.55, 1.0);
  const skyU = dome.material.uniforms;
  const comp = quad({ ...U({ tColor: rt.texture, tDepth: rt.depthTexture, tAO: ao.gtaoMap, aoAmt: 0, focus: 3, aper: 0, maxCoc: 14, near: 0.1, far: FAR, hStart: 0, hLen: 1, hMax: 0, hHeight: 50, hSun: 0, aoTint: new THREE.Color(), camPos: camera.position, projInv: camera.projectionMatrixInverse, camWorld: camera.matrixWorld }), zenith: skyU.zenith, horizon: skyU.horizon, groundC: skyU.groundC, glowC: skyU.glowC, sunDir: skyU.sunDir, glowPower: skyU.glowPower }, COMPOSITE);
  const gather = quad(U({ tIn: rtA.texture, res: new THREE.Vector2(w, h), maxCoc: 14 }), GATHER);
  const finish = quad(U({ tIn: rtB.texture, exposure: 1, warmth: 0, saturation: 1, contrast: 1, vignette: 0, grain: opt.grain ?? 0.012, aspect: W / H, seed: 0, black: new THREE.Vector3(), white: new THREE.Vector3(1, 1, 1), cream: new THREE.Vector3(1, 1, 1), texel: new THREE.Vector2(1 / W, 1 / H) }), FINISH);
  const srgb = (hex) => { const n = parseInt(hex.slice(1), 16); return [(n >> 16) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255]; };

  const pmrem = new THREE.PMREMGenerator(renderer), envs = new Map();
  const skyScene = new THREE.Scene(), skyCopy = new THREE.Mesh(dome.geometry, dome.material);
  skyScene.add(skyCopy);

  let M = null, moodKey = '';
  const glowMats = new Set(), hidden = [];
  const sunDir = new THREE.Vector3();

  const look = {
    sun, hemi, fill, key, lamps, rig, focus: opt.focus ?? 3,
    /** Titik lampu yang boleh menyala malam: { pos: Vector3, color?, power?, range? }. world.js yang mengisi. */
    /** Pengali jarak kabut. Diubah sebelum setMood, mis. 2.2 untuk kampung. */
    hazeLen: opt.hazeLen ?? 1,
    lampPoints: [],
    /** { at: [x, y, z], reach } atau null. Lihat fitSun. */
    sunCut: null,
    get mood() { return M; },

    /** Ganti suasana: nama dari MOODS, plus timpaan sebagian. */
    setMood(name, patch) {
      const k = typeof name === 'string' ? name + (patch ? JSON.stringify(patch) : '') : JSON.stringify(name) + JSON.stringify(patch ?? 0);
      // hazeLen ikut dihitung: kota dan kampung bisa memakai suasana yang sama
      // dengan jarak kabut yang beda.
      if (`${k}|${look.hazeLen}` === moodKey) return look;
      moodKey = `${k}|${look.hazeLen}`;
      const base = typeof name === 'string' ? MOODS[name] : merge(MOODS.siang, name);
      if (!base) throw new Error(`Suasana "${name}" tidak ada. Pilihan: ${Object.keys(MOODS).join(', ')}`);
      M = patch ? merge(base, patch) : base;
      sun.color.set(M.sun.color); sun.intensity = M.sun.power;
      const a = M.sun.az * D, e = M.sun.el * D;
      sunDir.set(Math.sin(a) * Math.cos(e), Math.sin(e), Math.cos(a) * Math.cos(e));
      hemi.color.set(M.hemi.sky); hemi.groundColor.set(M.hemi.ground); hemi.intensity = M.hemi.power;
      fill.color.set(M.fill.color); fill.intensity = M.fill.power;
      key.visible = key.castShadow = !!M.key;
      if (M.key) { key.color.set(M.key.color); key.intensity = M.key.power; key.shadow.radius = M.key.soft * 0.35; }
      const s = M.sky;
      skyU.zenith.value.set(s.zenith); skyU.horizon.value.set(s.horizon); skyU.groundC.value.set(s.ground); skyU.glowC.value.set(s.glow);
      skyU.glowPower.value = s.glowPower; skyU.cloud.value = s.cloud; skyU.lit.value.set(s.cloudLit); skyU.shade.value.set(s.cloudShade); skyU.stars.value = s.stars;
      skyU.sunDir.value.copy(sunDir); skyU.time.value = 0;
      if (!envs.has(k)) { const old = renderer.getRenderTarget(); envs.set(k, pmrem.fromScene(skyScene, 0.02, 0.1, 100).texture); renderer.setRenderTarget(old); }
      scene.environment = envs.get(k); scene.environmentIntensity = M.env;
      shared.uWet.value = M.wet; shared.uRimColor.value.set(M.rim.color); shared.uRimPower.value = M.rim.power;
      shared.uFaceColor.value.set(M.face.color); shared.uFacePower.value = M.face.power; shared.uFaceFloor.value = M.face.floor;
      shared.uBand.value = M.band; shared.uHot.value = M.hot; shared.uGoboDir.value.copy(sunDir);
      const gb = M.gobo; shared.uGobo.value.set(gb ? { window: 1, leaf: 2 }[gb.kind] : 0, gb?.size ?? 1, gb?.amt ?? 1, gb?.shift ?? 0);
      motes.visible = M.motes > 0; motes.material.uniforms.amount.value = M.motes; motes.material.uniforms.color.value.set(M.moteColor ?? '#FFE9B8');
      rain.visible = M.rain > 0; rain.material.uniforms.amount.value = M.rain;
      const u = comp.material.uniforms, f = finish.material.uniforms, g = M.grade;
      u.aoTint.value.set(M.ao.tint); u.hStart.value = M.haze.start; u.hLen.value = M.haze.len * look.hazeLen; u.hMax.value = M.haze.max; u.hHeight.value = M.haze.height; u.hSun.value = M.haze.sun;
      bloom.strength = M.bloom;
      f.exposure.value = M.exposure; f.warmth.value = g.warmth; f.saturation.value = g.saturation; f.contrast.value = g.contrast; f.vignette.value = g.vignette;
      f.black.value.fromArray(srgb(g.black)); f.white.value.fromArray(srgb(g.white)); f.cream.value.fromArray(srgb(g.cream ?? '#FFFFFF'));
      for (const m of glowMats) glowSet(m);
      return look;
    },

    /** Siapkan mesh baru: rasa material, bayangan, daftar benda menyala. */
    prepare(root = scene) {
      root.traverse((n) => {
        if (n.userData.noAO) look.noAO.add(n);
        if (!n.isMesh || n.userData.lookReady) return;
        n.userData.lookReady = true;
        if (/rice|reeds|grass/.test(`${n.name} ${n.parent?.name}`) && /^leaf/.test(n.material.name)) n.material = bladeOf(n.material);
        const mats = Array.isArray(n.material) ? n.material : [n.material];
        for (const m of mats) { tuneMaterial(m); if (m.userData.glow && !glowMats.has(m)) { glowMats.add(m); if (M) glowSet(m); } }
        n.castShadow = !n.userData.noShadow && !mats.every((m) => m.userData.noCast || m.isShaderMaterial);
        n.receiveShadow = true;
        if (mats.every((m) => m.transparent)) look.noAO.add(n);
      });
      return look;
    },
    /** Tokoh yang jadi fokus kalau render() tidak diberi focus. */
    lead: null,
    noAO: new Set([dome, rain, motes]),

    /** Letak lampu ruangan (dunia). target bawaan tepat di bawahnya. */
    setKey(pos, target) { key.position.copy(pos); key.target.position.copy(target ?? pos).y -= target ? 0 : 2; key.target.updateMatrixWorld(); return look; },
    setFocus(m) { if (m > 0) look.focus = m; return look; },

    /**
     * Gambar detik t. o: { focus (m), aperture (m, 0 = tajam semua), mood, center (Vector3, pusat bayangan) }
     * Tanpa focus: ikut look.lead (Actor), dan kalau itu pun kosong semuanya tajam.
     */
    render(t, o = {}) {
      if (o.mood) look.setMood(o.mood);
      if (!M) look.setMood('siang');
      look.prepare();
      camera.updateMatrixWorld();
      let focus = o.focus, aperture = o.aperture ?? M.dof;
      if (!(focus > 0) && look.lead) focus = camera.position.distanceTo(c.fromArray(look.lead.eyePoint(t)));
      if (!(focus > 0)) { focus = opt.focus ?? 8; aperture = o.aperture ?? 0; }
      look.setFocus(focus);
      shared.uTime.value = t; skyU.time.value = t; rain.material.uniforms.time.value = t; motes.material.uniforms.time.value = t; motes.material.uniforms.px.value = h / 1920;
      dome.position.copy(camera.position); dome.scale.setScalar(20); dome.updateMatrixWorld();
      fitSun(o.center); placeLamps();
      renderer.info.reset();

      renderer.setRenderTarget(rt); renderer.setClearColor(0, 1); renderer.clear(); renderer.render(scene, camera);
      const u = comp.material.uniforms;
      if (M.ao.amt > 0) {
        hidden.length = 0;
        for (const n of look.noAO) if (n.visible) { n.visible = false; hidden.push(n); }
        const auto = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false;
        ao.render(renderer, null, null);
        renderer.shadowMap.autoUpdate = auto;
        for (const n of hidden) n.visible = true;
      }
      const fpx = (h / 2) / Math.tan((camera.fov * D) / 2), max = (o.maxBlur ?? 9) * S;
      u.aoAmt.value = M.ao.amt; u.focus.value = look.focus; u.aper.value = aperture * fpx; u.maxCoc.value = max; u.near.value = camera.near; u.far.value = camera.far;
      gather.material.uniforms.maxCoc.value = max;
      renderer.setRenderTarget(rtA); comp.render(renderer);
      renderer.setRenderTarget(rtB); gather.render(renderer);
      if (bloom.strength > 0) bloom.render(renderer, null, rtB, 0, false);
      finish.material.uniforms.seed.value = Math.round(t * 24) % 997;
      renderer.setRenderTarget(null); finish.render(renderer);
      return look;
    },
    /** Keburaman maksimum latar tetap ringan; debug AO lewat look.aoTexture. */
    aoTexture: ao.gtaoMap,
  };

  function glowSet(m) { const g = m.userData.glow, k = M.glow; m.emissive.copy(g.color); m.emissiveIntensity = g.base * (/fire|flame/.test(m.name) ? Math.max(k, 0.9) : k) * (m.userData.glowGain ?? 1); }

  // Kotak bayangan ikut kamera dan jarak fokus: close-up tajam, wide tetap
  // tertutup. Pusatnya dikunci ke texel supaya tepinya tidak bergetar.
  const fwd = new THREE.Vector3(), fv = new THREE.Vector3(), c = new THREE.Vector3(), m4 = new THREE.Matrix4(), inv = new THREE.Matrix4(), O = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  function fitSun(center) {
    camera.getWorldDirection(fwd);
    const reach = clamp(look.focus, 1.5, 60);
    if (center) c.copy(center); else c.copy(camera.position).addScaledVector(fwd, reach);
    // Lebar kotak bertingkat, bukan mulus, supaya texel tidak berubah tiap frame.
    const box = M.inside ? 7 : [6, 9, 14, 22, 34, 52, 75].find((b) => b >= reach * 1.05 + 4.5) ?? 75;
    m4.lookAt(sunDir, O, UP); inv.copy(m4).invert();
    const texel = (box * 2) / shadowSize;
    c.applyMatrix4(inv); c.x = Math.round(c.x / texel) * texel; c.y = Math.round(c.y / texel) * texel; c.applyMatrix4(m4);
    sun.target.position.copy(c); sun.position.copy(c).addScaledVector(sunDir, 110);
    const sc = sun.shadow.camera, near = SUN_NEAR, far = SUN_FAR;
    // Kedalaman peta bayangan itu 0..1, jadi meter dibagi panjang kotaknya.
    sc.left = sc.bottom = -box; sc.right = sc.top = box; // Gang diapit rumah tiga lantai, jadi matahari yang jujur tidak pernah sampai
    // ke orangnya. Penghalang yang lebih dari `reach` meter dari titik jangkar
    // dilewati, sama seperti kru film menyingkirkan tembok.
    const cut = look.sunCut;
    sc.near = cut ? Math.max(near, 110 + (c.x - cut.at[0]) * sunDir.x + (c.y - cut.at[1]) * sunDir.y + (c.z - cut.at[2]) * sunDir.z - cut.reach) : near; sc.far = far; shared.uSunInv.value = 1 / (far - sc.near); sc.updateProjectionMatrix();
    sun.shadow.normalBias = 0.02 + texel * 1.2;
    sun.shadow.radius = ((far - sc.near) * Math.tan(M.sun.soft * D)) / box;
    sun.target.updateMatrixWorld();
    // Malam hari isi cahayanya datang dari arah kamera, kalau tidak wajah
    // tokoh yang membelakangi lampu hilang sama sekali.
    if (M.fill.fromCamera) fv.set(-fwd.x, 0.45, -fwd.z); else fv.set(-sunDir.x, 0.35, -sunDir.z);
    fill.target.position.copy(c); fill.position.copy(c).addScaledVector(fv, 20); fill.target.updateMatrixWorld();
  }

  // Lampu jalan ada puluhan, lampu titik cuma beberapa. Yang dipakai yang
  // terdekat dari titik fokus, dan kekuatannya nol tepat sebelum gilirannya
  // diambil lampu lain, jadi tidak ada yang tiba-tiba nyala atau padam.
  function placeLamps() {
    const on = M.lamps > 0 && look.lampPoints.length > 0;
    if (!on) { for (const l of lamps) l.visible = false; return; }
    c.copy(camera.position).addScaledVector(fwd, Math.min(look.focus, 10));
    const near = look.lampPoints.map((p) => ({ p, d: p.pos.distanceTo(c) })).sort((a, b) => a.d - b.d);
    const edge = Math.min(26, near[lamps.length]?.d ?? 26);
    lamps.forEach((l, i) => {
      const n = near[i];
      l.visible = true;
      if (!n) { l.intensity = 0; return; }
      l.position.copy(n.p.pos); l.target.position.copy(n.p.pos).y -= 1; l.target.updateMatrixWorld(); l.color.set(n.p.color ?? '#FFC98A'); l.distance = n.p.range ?? 9;
      l.intensity = (n.p.power ?? 7) * 1.7 * M.lamps * ss((edge - n.d) / (edge * 0.35));
    });
  }

  look.setMood(opt.mood ?? 'siang');
  return look;
}
