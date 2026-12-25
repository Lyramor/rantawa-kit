// gait.js: rencana langkah. Jalan dan berputar di tempat menghasilkan daftar
// tapak di koordinat dunia; actor.js tinggal memaku telapak ke sana lewat IK.
//
// Kenapa tidak cukup mencocokkan kecepatan klip: begitu orang mulai jalan,
// berhenti, atau membelok, kecepatannya tidak pernah pas dengan klip, dan
// telapaknya meluncur. Kalau tapaknya direncanakan dulu, badan boleh bergerak
// sesukanya dan kaki tetap diam di tanah.
import { clamp, lerp, ss } from '/core/lib.js';

export const wrap = (a) => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));
const at2 = (p) => (Array.isArray(p) ? (p.length > 2 ? [p[0], p[2]] : [p[0], p[1]]) : [p.x, p.z]);

/** Haluskan sudut polyline lalu cacah tiap `ds` meter. */
export function buildPath(points, { radius = 0.5, ds = 0.05 } = {}) {
  const P = points.map(at2).filter((p, i, a) => !i || Math.hypot(p[0] - a[i - 1][0], p[1] - a[i - 1][1]) > 1e-3);
  if (P.length < 2) P.push([P[0][0], P[0][1] + 1e-3]);
  const fine = [P[0]];
  for (let i = 1; i < P.length - 1; i++) {
    const [a, b, c] = [P[i - 1], P[i], P[i + 1]];
    const la = Math.hypot(b[0] - a[0], b[1] - a[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const r = Math.min(radius, la * 0.48, lc * 0.48);
    const s = [b[0] + (a[0] - b[0]) * (r / la), b[1] + (a[1] - b[1]) * (r / la)];
    const e = [b[0] + (c[0] - b[0]) * (r / lc), b[1] + (c[1] - b[1]) * (r / lc)];
    for (let k = 0; k <= 12; k++) { const u = k / 12, v = 1 - u; fine.push([v * v * s[0] + 2 * u * v * b[0] + u * u * e[0], v * v * s[1] + 2 * u * v * b[1] + u * u * e[1]]); }
  }
  fine.push(P[P.length - 1]);
  const cum = [0];
  for (let i = 1; i < fine.length; i++) cum.push(cum[i - 1] + Math.hypot(fine[i][0] - fine[i - 1][0], fine[i][1] - fine[i - 1][1]));
  const length = cum[cum.length - 1], n = Math.max(2, Math.ceil(length / ds)), pts = [];
  for (let k = 0, j = 0; k <= n; k++) {
    const s = (k / n) * length;
    while (j < cum.length - 2 && cum[j + 1] < s) j++;
    const u = (s - cum[j]) / Math.max(1e-9, cum[j + 1] - cum[j]);
    pts.push([lerp(fine[j][0], fine[j + 1][0], u), lerp(fine[j][1], fine[j + 1][1], u)]);
  }
  // Arah hadap dirata-rata di jendela 0,3 m: badan mulai menoleh sebelum
  // sampai di belokan, bukan sesudahnya.
  const W = Math.max(1, Math.round(0.3 / (length / n))), yaw = [];
  for (let k = 0; k <= n; k++) {
    const a = pts[Math.max(0, k - W)], b = pts[Math.min(n, k + W)];
    const h = Math.atan2(b[0] - a[0], b[1] - a[1]);
    yaw.push(k ? yaw[k - 1] + wrap(h - yaw[k - 1]) : h);
  }
  const pick = (arr, s) => { const x = clamp(s / length) * n, i = Math.min(n - 1, Math.floor(x)); return [arr[i], arr[i + 1], x - i]; };
  return {
    length,
    pos(s) { const [a, b, u] = pick(pts, s); return [lerp(a[0], b[0], u), lerp(a[1], b[1], u)]; },
    yaw(s) { const [a, b, u] = pick(yaw, s); return lerp(a, b, u); },
  };
}

// Jarak yang sudah ditempuh pada tanjakan kecepatan smoothstep (0..1 -> 0..0.5).
const ramp = (x) => x * x * x - (x * x * x * x) / 2;

/**
 * Rencana jalan. start/stance: posisi telapak saat berdiri, sumbu badan.
 *   ground (x, z) => y. scale: skala badan. through: tanpa mulai dan berhenti.
 */
export function planWalk({ at, path, clip, scale, startYaw, endYaw, speed, tempo = 1, easeIn = 0.6, easeOut = 0.6, stance, stanceEnd, phase, land }) {
  const L = path.length, native = clip.speed * scale;
  const v0 = Math.max(0.05, speed ?? native * tempo);
  const dur = Math.max(L / v0 + (easeIn + easeOut) / 2, easeIn + easeOut, easeIn || easeOut ? 0.9 : 0);
  const v = L / (dur - (easeIn + easeOut) / 2);
  const speedAt = (u) => (u < 0 || u > dur ? 0 : v * Math.min(easeIn ? ss(u / easeIn) : 1, easeOut ? ss((dur - u) / easeOut) : 1));
  const dist = (u) => {
    if (u <= 0) return 0;
    if (u >= dur) return L;
    if (u < easeIn) return v * easeIn * ramp(u / easeIn);
    if (u > dur - easeOut) return L - v * easeOut * ramp((dur - u) / easeOut);
    return v * (u - easeIn / 2);
  };
  const y0 = startYaw === undefined ? path.yaw(0) : path.yaw(0) + wrap(startYaw - path.yaw(0));
  const y1 = endYaw === undefined ? path.yaw(L) : path.yaw(L) + wrap(endYaw - path.yaw(L));
  const yaw = (u) => {
    const h = path.yaw(dist(u));
    return h + (y0 - path.yaw(0)) * (1 - ss(u / 0.7)) + (y1 - path.yaw(L)) * ss((u - dur + 0.7) / 0.7);
  };
  const plan = { kind: 'walk', at, dur, end: at + dur, clip, path, speedAt, yaw, pos: (u) => path.pos(dist(u)), v, weight: (u) => (easeIn ? ss(u / 0.32) : 1) * (easeOut ? ss((dur - u) / 0.42) : 1) };
  plan.endYaw = y1;

  // Irama langkah naik lebih lambat dari kecepatan: orang yang melambat
  // memendekkan langkah, bukan bergerak slow motion.
  const cad = Math.pow(v / native, 0.55) / clip.cycle, n = Math.max(2, Math.ceil(dur * 60)), table = [0];
  const rate = (u) => cad * Math.pow(Math.max(0, speedAt(u) / v), 0.45);
  for (let k = 1; k <= n; k++) table.push(table[k - 1] + (rate(((k - 0.5) / n) * dur) * dur) / n);
  const C = clip.contacts;
  let p0 = phase ?? (C ? C.L.b : 0), k = 1;
  const raw = table[n];
  if (C && (easeIn || easeOut)) {
    // Akhir jalan dipaskan ke saat satu telapak mendarat, sesudah dua-duanya
    // sempat melangkah.
    let rb = C.R.b; while (rb < p0 - 1e-6) rb++; while (rb >= p0 + 1) rb--;
    const min = rb + (C.R.a + 1 - C.R.b);
    let best = Infinity;
    for (const s of ['L', 'R']) for (let i = Math.floor(p0) - 1; i < p0 + raw + 4; i++) {
      const c = C[s].a + i;
      if (c >= min - 1e-6 && Math.abs(c - p0 - raw) < Math.abs(best - p0 - raw)) best = c;
    }
    if (Number.isFinite(best) && easeOut) k = (best - p0) / raw;
  }
  // Rem: langkah terakhir harus habis tepat di awal putaran, karena klip
  // run_stop disambung dari situ.
  if (land !== undefined) k = (Math.max(1, Math.round(p0 + raw - land)) + land - p0) / raw;
  const p1 = p0 + raw * k;
  plan.phase = (u) => { const x = clamp(u / dur) * n, i = Math.min(n - 1, Math.floor(x)); return p0 + k * lerp(table[i], table[i + 1], x - i); };
  const timeOf = (p) => {
    const g = clamp((p - p0) / k, 0, raw);
    let lo = 0, hi = n;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (table[m] <= g) lo = m; else hi = m; }
    return ((lo + (g - table[lo]) / Math.max(1e-9, table[hi] - table[lo])) / n) * dur;
  };
  if (!C) { plan.foot = () => null; return plan; }

  const world = (u, b) => { let [x, z] = plan.pos(u); const h = yaw(u), c = Math.cos(h), s = Math.sin(h), over = Math.max(0, u - dur) * v; x += s * over; z += c * over; return { x: x + b[0] * c + b[2] * s, z: z - b[0] * s + b[2] * c, yaw: h }; };
  const plants = {};
  for (const s of ['L', 'R']) {
    const { a, b, mid } = C[s], list = [];
    const m = [mid[0] * scale, 0, mid[2] * scale];
    let first = 0, last = dur;
    for (let i = Math.floor(p0) - 2; i <= p1 + 1; i++) {
      const A = a + i, B = b + i;
      if (easeIn && A < p0 && B > p0 + 1e-6) { first = timeOf(B); continue; }
      if (easeOut && A <= p1 + 1e-6 && B > p1) { last = timeOf(A); continue; }
      if (B <= p0 || A > p1 || (easeIn && A < p0)) continue;
      const tA = A < p0 ? -(p0 - A) / cad : timeOf(A), tB = B > p1 ? dur + (B - p1) / cad : timeOf(B);
      list.push({ a: tA, b: tB, ...world(clamp((tA + tB) / 2, 0, land === undefined ? dur : Infinity), m) });
    }
    if (easeIn) list.unshift({ a: -Infinity, b: first, ...world(0, stance[s]), stand: true });
    if (easeOut) list.push({ a: last, b: Infinity, ...world(dur, stanceEnd?.[s] ?? stance[s]), stand: true });
    // Yaw tapak dibuka gulungannya supaya kaki tidak berputar lewat belakang.
    for (let i = 1; i < list.length; i++) list[i].yaw = list[i - 1].yaw + wrap(list[i].yaw - list[i - 1].yaw);
    plants[s] = list;
  }
  plan.plants = plants;
  // `gait`: seberapa besar tinggi telapak diambil dari klip jalan. Nol di
  // tapak berdiri, supaya awal dan akhir jalan menyambung ke pose diam.
  plan.foot = (s, u) => {
    const list = plants[s];
    let i = 0;
    while (i < list.length && u > list[i].b) i++;
    const cur = list[i];
    if (cur && u >= cur.a) return { x: cur.x, z: cur.z, yaw: cur.yaw, planted: true, gait: cur.stand ? 0 : 1 };
    const prev = list[i - 1];
    if (!prev || !cur) return null;
    const pa = plan.phase(prev.b), pb = plan.phase(cur.a), q = clamp((plan.phase(u) - pa) / Math.max(1e-6, pb - pa));
    const sw = C[s].swing, x = q * (sw.length - 1), j = Math.min(sw.length - 2, Math.floor(x)), w = lerp(sw[j], sw[j + 1], x - j), yw = ss(q);
    return { x: lerp(prev.x, cur.x, w), z: lerp(prev.z, cur.z, w), yaw: lerp(prev.yaw, cur.yaw, yw), planted: false, gait: (prev.stand ? ss(q / 0.3) : 1) * (cur.stand ? ss((1 - q) / 0.35) : 1) };
  };
  return plan;
}

/** Berputar di tempat dengan langkah kecil. */
export function planTurn({ at, pos, from, to, stance, dur, lift = 0.035 }) {
  const d = wrap(to - from), n = Math.max(1, Math.ceil(Math.abs(d) / 1.25));
  dur = dur ?? 0.25 + n * 0.5;
  const lead = d > 0 ? 'L' : 'R';
  const place = (s, h) => { const b = stance[s], c = Math.cos(h), k = Math.sin(h); return [pos[0] + b[0] * c + b[2] * k, pos[1] - b[0] * k + b[2] * c]; };
  return {
    kind: 'turn', at, dur, end: at + dur, endYaw: from + d,
    pos: () => pos, speedAt: () => 0,
    yaw: (u) => from + d * ss(u / dur),
    foot(s, u) {
      const x = clamp(u / dur) * n, j = Math.min(n - 1, Math.floor(x)), f = x - j;
      const q = s === lead ? clamp((f - 0.02) / 0.5) : clamp((f - 0.46) / 0.5), w = ss(q);
      const h0 = from + (d * j) / n, h1 = from + (d * (j + 1)) / n, a = place(s, h0), b = place(s, h1);
      return { x: lerp(a[0], b[0], w), z: lerp(a[1], b[1], w), yaw: lerp(h0, h1, w), lift: lift * Math.sin(Math.PI * q) ** 2, planted: q === 0 || q === 1 };
    },
  };
}
