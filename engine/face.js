// face.js: emosi, kedip, dan gerak bibir. Semuanya fungsi murni dari waktu.
import { clamp, hash, ss, seg, mulberry } from '/core/lib.js';

export const MOUTH = ['mouth_A', 'mouth_I', 'mouth_U', 'mouth_E', 'mouth_O', 'mouth_M'];

// morph = wajah; head/chest = condong ke depan (derajat, + menunduk);
// shoulders = bahu naik (+) atau jatuh (-); blink = pengali laju kedip.
export const EMOTIONS = {
  neutral: { morph: {} },
  happy: { morph: { smile: 0.85, brow_up: 0.25 }, head: -2, chest: -2 },
  warm: { morph: { smile: 0.5, brow_up: 0.1 } },
  laugh: { morph: { smile: 1, mouth_A: 0.45, blink_L: 0.55, blink_R: 0.55, brow_up: 0.35 }, head: -6, chest: -3 },
  sad: { morph: { sad: 0.85, brow_sad: 0.8, blink_L: 0.15, blink_R: 0.15 }, head: 8, chest: 5, shoulders: -4, blink: 0.8 },
  angry: { morph: { angry: 0.9, brow_down: 0.7 }, head: 4, chest: 4, shoulders: 3, blink: 0.6 },
  annoyed: { morph: { angry: 0.35, brow_down: 0.4, blink_L: 0.25, blink_R: 0.25 }, head: -2 },
  surprised: { morph: { surprised: 0.9, brow_up: 0.9 }, head: -5, chest: -4, shoulders: 4, blink: 0.3 },
  scared: { morph: { surprised: 0.45, brow_sad: 0.8, brow_up: 0.3 }, head: -4, chest: -6, shoulders: 6, blink: 1.8 },
  tired: { morph: { sad: 0.2, brow_sad: 0.3, blink_L: 0.38, blink_R: 0.38 }, head: 6, chest: 5, shoulders: -5, blink: 1.4 },
  worried: { morph: { brow_sad: 0.7, sad: 0.3 }, head: 2, blink: 1.5 },
  shy: { morph: { smile: 0.45, brow_sad: 0.4 }, head: 7, shoulders: 3, blink: 1.6 },
  smug: { morph: { smile: 0.55, brow_down: 0.3, blink_L: 0.25, blink_R: 0.25 }, head: -5, chest: -3 },
  flat: { morph: { blink_L: 0.35, blink_R: 0.35, sad: 0.12 } },
};

// ----------------------------------------------------------------- kedip

/** Tutup mata 0..1. Satu kedip per petak waktu, digeser acak ber-seed. */
export function blinkAt(t, seed, rate = 1) {
  const P = 3.4 / Math.max(0.1, rate);
  let v = 0;
  const one = (u) => (u < 0 ? 0 : u < 0.075 ? ss(u / 0.075) : u < 0.11 ? 1 : 1 - ss((u - 0.11) / 0.15));
  const k0 = Math.floor(t / P);
  for (let k = k0 - 1; k <= k0; k++) {
    const h = hash(seed * 13.7 + k * 1.31), at = (k + 0.1 + 0.7 * h) * P;
    v = Math.max(v, one(t - at));
    if (hash(seed * 5.1 + k * 2.77) < 0.16) v = Math.max(v, one(t - at - 0.33));
  }
  return v;
}

/** Lompatan kecil mata [yaw, pitch] radian. Mata orang tidak pernah terkunci. */
export function dartAt(t, seed, amp = 1) {
  const P = 0.95;
  const fix = (k) => {
    const r = hash(seed * 3.3 + k * 0.917), r2 = hash(seed * 7.9 + k * 1.733);
    // Sesekali melirik lebih jauh, sisanya geser kecil di sekitar titik tatap.
    const big = hash(seed + k * 4.11) < 0.14 ? 2.6 : 1;
    return [(r - 0.5) * 0.11 * big, (r2 - 0.5) * 0.06 * big];
  };
  const k = Math.floor(t / P), at = (k + 0.75 * hash(seed * 1.9 + k * 3.07)) * P;
  const a = fix(k - 1), b = fix(k), w = ss((t - at) / 0.05);
  return [(a[0] + (b[0] - a[0]) * w) * amp, (a[1] + (b[1] - a[1]) * w) * amp];
}

// ----------------------------------------------------------------- bibir

const VOWEL = { a: 'mouth_A', i: 'mouth_I', u: 'mouth_U', e: 'mouth_E', o: 'mouth_O' };

// Ejaan Indonesia hampir sama dengan bunyinya, jadi huruf sudah cukup jadi
// sumber bentuk bibir tanpa kamus fonem.
function unitsFromText(text) {
  const out = [];
  let word = 0, first = true;
  for (const ch of text.toLowerCase()) {
    if (VOWEL[ch]) { out.push({ w: 1, shape: VOWEL[ch], amp: ch === 'a' ? 1 : 0.85, word, first }); first = false; }
    else if ('mbp'.includes(ch)) out.push({ w: 0.55, shape: 'mouth_M', amp: 1, word });
    else if ('fvw'.includes(ch)) out.push({ w: 0.45, shape: 'mouth_U', amp: 0.45, word });
    else if (/[a-z]/.test(ch)) out.push({ w: 0.3, shape: 'mouth_E', amp: 0.2, word });
    else if (/[.!?…]/.test(ch)) { out.push({ w: 2.6, pause: true, word }); word++; first = true; }
    else if (/[,;:-]/.test(ch)) { out.push({ w: 1.5, pause: true, word }); word++; first = true; }
    else if (/\s/.test(ch)) { out.push({ w: 0.2, word }); word++; first = true; }
  }
  while (out.length && (out[out.length - 1].pause || !out[out.length - 1].shape)) out.pop();
  return out;
}

function babble(dur, seed) {
  const rnd = mulberry(Math.floor(seed * 1000) + 11), keys = 'aiueoaae';
  let s = '', n = Math.max(1, Math.round(dur * 5.2));
  while (n > 0) {
    const k = Math.min(n, 1 + Math.floor(rnd() * 4));
    for (let i = 0; i < k; i++) s += 'kmtnbrsl'[Math.floor(rnd() * 8)] + keys[Math.floor(rnd() * 8)];
    n -= k; s += rnd() < 0.18 ? ', ' : ' ';
  }
  return s;
}

/** Ambil nilai amplop suara pada detik lokal u. env: {rate, values}. */
export function envAt(env, u) {
  const x = u * env.rate, i = Math.floor(x);
  if (x < 0 || i >= env.values.length) return 0;
  const a = env.values[i], b = env.values[i + 1] ?? 0;
  return clamp(a + (b - a) * (x - i));
}

/**
 * Siapkan satu kalimat. Sumber bentuk bibir, urut prioritas:
 *   visemes [[detik, 'A'|'I'|'U'|'E'|'O'|'M'|'rest', kuat?]], text, atau celoteh ber-seed.
 * env (amplop suara 0..1) mengatur bukaan dan, kalau ada text, menempatkan
 * suku kata cuma di bagian yang memang ada suaranya.
 */
export function buildSpeech({ at, dur, text, env, visemes, power = 1, seed = 1 }) {
  if (dur === undefined) dur = env ? env.values.length / env.rate : visemes ? visemes[visemes.length - 1][0] + 0.2 : Math.max(0.5, (text || '').length * 0.068);
  const events = [], beats = [];
  if (visemes) {
    visemes.forEach(([t, s, amp = 1], i) => {
      if (s !== 'rest') events.push({ t, d: (visemes[i + 1]?.[0] ?? t + 0.14) - t, shape: `mouth_${s}`, amp });
    });
    let last = -9;
    for (const e of events) if (e.t - last > 0.7 && e.shape !== 'mouth_M') { beats.push({ t: e.t, a: 0.6 + 0.4 * hash(seed + e.t) }); last = e.t; }
  } else {
    const units = unitsFromText(text || babble(dur, seed));
    // Peta kemajuan kalimat ke waktu. Kalau ada amplop, waktu cuma berjalan
    // selama ada suara.
    let timeOf = (p) => p * dur;
    if (env) {
      const cum = [0], n = env.values.length;
      for (let i = 0; i < n; i++) cum.push(cum[i] + (env.values[i] > 0.12 ? 1 : 0.02));
      timeOf = (p) => { const goal = p * cum[n]; let i = 0; while (i < n && cum[i + 1] < goal) i++; return (i + (goal - cum[i]) / Math.max(1e-6, cum[i + 1] - cum[i])) / env.rate; };
    }
    const total = units.reduce((s, u) => s + (env && u.pause ? 0.3 : u.w), 0) || 1;
    let acc = 0, lastBeat = -9;
    for (const u of units) {
      const w = env && u.pause ? 0.3 : u.w, t0 = timeOf(acc / total), t1 = timeOf((acc + w) / total);
      acc += w;
      if (!u.shape) continue;
      const jit = 0.8 + 0.35 * hash(seed * 2.1 + events.length);
      events.push({ t: (t0 + t1) / 2, d: Math.min(0.3, t1 - t0), shape: u.shape, amp: u.amp * (u.shape === 'mouth_M' ? 1 : jit) });
      if (u.first && t0 - lastBeat > 0.55 && hash(seed * 9.7 + u.word) < 0.62) { beats.push({ t: t0, a: 0.5 + 0.7 * hash(seed + u.word * 1.7) }); lastBeat = t0; }
    }
  }
  return { at, dur, end: at + dur, env, events, beats, power };
}

/** Bobot morph mulut + `open` pada detik film t. */
export function mouthAt(speech, t) {
  const u = t - speech.at, out = {};
  if (u < -0.15 || u > speech.dur + 0.2) return null;
  let sum = 0;
  for (const e of speech.events) {
    const half = Math.max(0.075, e.d * 0.95), x = Math.abs(u - e.t) / half;
    if (x >= 1) continue;
    const k = 0.5 + 0.5 * Math.cos(Math.PI * x);
    sum += k; out[e.shape] = (out[e.shape] || 0) + k * e.amp;
  }
  const gate = speech.env ? 0.3 + 0.7 * Math.sqrt(envAt(speech.env, u)) : 1;
  const fade = seg(u, -0.12, 0.02) * (1 - seg(u, speech.dur - 0.02, speech.dur + 0.16));
  const k = (fade * speech.power * 0.9) / Math.max(1, sum);
  let open = 0;
  for (const s in out) { out[s] = clamp(out[s] * k * (s === 'mouth_M' ? 1 : gate)); if (s !== 'mouth_M') open += out[s]; }
  out.open = clamp(open);
  return out;
}

/** Ayunan kepala mengikuti tekanan kalimat: 0..~1. */
export function beatAt(speech, t) {
  const u = t - speech.at;
  let v = 0;
  for (const b of speech.beats) {
    const x = (u - b.t + 0.08) / 0.42;
    if (x > 0 && x < 1) v += b.a * Math.sin(Math.PI * Math.pow(x, 0.7)) ** 2;
  }
  return v;
}
