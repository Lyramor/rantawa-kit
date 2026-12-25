// laptop.js: layar laptop dan chat grup yang hidup. Alat gambarnya numpang PhoneScreen, cuma kanvasnya melebar.
import * as THREE from 'three';
import { PhoneScreen } from './phone.js';

const INK = '#3A302C', CREAM = '#FBF3E2', TEAL = '#4E9A94', AMBER = '#E0A63A', RED = '#C9543F', DARK = '#26221F';
const cl = (x) => Math.max(0, Math.min(1, x)), ease = (x) => { x = cl(x); return x * x * (3 - 2 * x); };
const W = 1600, H = 960, PAD = [92, 62]; // tepi UV layarnya kepotong 5 persen, jadi isinya dimasukin dikit

export class LaptopScreen extends PhoneScreen {
  constructor() { super(''); this.canvas.width = W; this.canvas.height = H; this.holder = null; }

  /** Mulut mikrofon kecil: hijau kalau lagi ngomong, coklat kalau diam. */
  mic(x, y, live, t) {
    this.dot(x, y, 25, live > 0.3 ? TEAL : '#6B5F58');
    for (const k of [-1, 0, 1]) { const h = 8 + live * 16 * Math.abs(Math.sin(t * 9 + k * 1.7)); this.box(x + k * 10 - 3, y - h / 2, 6, h, 3, CREAM); }
  }

  /** Seperti cover(), tapi titik potong atas bawahnya bisa dipilih: 0 nahan bagian atas, 1 bagian bawah. */
  fit(src, x, y, w, h, r, fy = 0.4) {
    const g = this.g, k = Math.max(w / src.width, h / src.height), sw = w / k, sh = h / k; g.save(); g.beginPath(); g.roundRect(x, y, w, h, r); g.clip();
    g.drawImage(src, (src.width - sw) / 2, (src.height - sh) * fy, sw, sh, x, y, w, h); g.restore();
  }

  /** Ruang tunggu: gambar diri sendiri di kiri, tombol gabung di kanan. */
  lobby(t, own, { clock = '08.55' } = {}) {
    const g = this.g; g.fillStyle = '#F4EBDA'; g.fillRect(0, 0, W, H);
    this.box(PAD[0], PAD[1] + 14, 600, H - PAD[1] * 2 - 28, 34, INK); if (own) this.cover(own, PAD[0] + 10, PAD[1] + 24, 580, H - PAD[1] * 2 - 48, 26);
    this.text('Rapat Online', 760, 250, 100, { weight: 800 }); this.text('Mulai jam 09.00', 762, 350, 54, { weight: 600, color: '#6B5F58' });
    this.text(`Sekarang ${clock}`, 762, 425, 54, { weight: 600, color: RED });
    const b = Math.max(0, Math.sin(t * 3)) * 8; this.box(760 - b, 540 - b, 640 + b * 2, 150 + b * 2, 75, TEAL); this.text('Gabung', 1080, 618, 72, { color: CREAM, align: 'center', weight: 800 });
    this.text('Kamera nyala', 762, 790, 44, { weight: 600, color: '#6B5F58' }); this.done();
  }

  /**
   * Rapatnya. people: [{ feed, name, live, w }] dari kiri ke kanan. live 0..1 lagi ngomong, w lebar petak.
   * join: detik sejak masuk, end: detik sejak keluar (negatif = masih di dalam).
   * share 0..1: layar dibagi, petak orangnya minggir jadi tumpukan kecil di kanan dan slidenya masuk.
   */
  grid(t, people, { clock = '09.00', join = 9, end = -1, share = 0, grow = 0, fresh = 0 } = {}) {
    const g = this.g; g.fillStyle = DARK; g.fillRect(0, 0, W, H);
    const x0 = PAD[0] - 6, x1 = W - x0, y0 = PAD[1] + 60, h = H - y0 - PAD[1] - 100, gap = 18;
    const w = people.map((p, i) => p.w * ease((join - 0.25 - i * 0.28) / 0.35)), sum = w.reduce((a, b) => a + b, 0) || 1, small = 300, smallH = (h - gap * 2) / 3, mix = (a, b) => a + (b - a) * share; let x = x0;
    people.forEach((p, i) => {
      const pw = (w[i] / sum) * (x1 - x0 - gap * 2) ; if (pw < 12) return;
      const bx = mix(x, x1 - small), by = mix(y0, y0 + i * (smallH + gap)), bw = mix(pw, small), bh = mix(h, smallH);
      if (p.live > 0.02) { g.globalAlpha = p.live; this.box(bx - 9, by - 9, bw + 18, bh + 18, 40, AMBER); g.globalAlpha = 1; }
      this.fit(p.feed, bx, by, bw, bh, 32, mix(p.fy, p.tiny ?? p.fy));
      // Di petak kecil papan namanya nutupin muka, jadi pudar begitu layarnya dibagi.
      if (bw > 190 && share < 0.98) { g.globalAlpha = 1 - share; g.font = "800 44px 'Avenir Next', 'Helvetica Neue', sans-serif"; const tw = g.measureText(p.name).width; this.box(bx + 14, by + bh - 82, tw + 96, 66, 33, INK); this.mic(bx + 50, by + bh - 49, p.live, t); this.text(p.name, bx + 88, by + bh - 48, 44, { color: CREAM, weight: 800, alpha: 1 - share }); g.globalAlpha = 1; }
      x += pw + gap;
    });
    if (share > 0.01) this.slide(x0 - (1 - share) * 1250, y0, x1 - x0 - small - gap, h, grow, fresh);
    if (join < 1.1) this.text('Menyambung', W / 2, H / 2, 70, { color: CREAM, align: 'center', weight: 800, alpha: 1 - ease((join - 0.1) / 0.3) });
    this.text('Rapat Online', x0 + 6, PAD[1] + 22, 44, { color: CREAM, weight: 800 }); this.text(clock, x1 - 6, PAD[1] + 22, 44, { color: CREAM, align: 'right', weight: 700 });
    const cy = H - PAD[1] - 38, cx = W / 2, hit = end > -0.3 && end < 0 ? 6 : 0; // tombolnya kepencet dikit sebelum keluar
    for (const dx of [-150, 150]) this.dot(cx + dx, cy, 38, '#5A4E48'); this.box(cx - 164, cy - 18, 28, 36, 14, CREAM); this.box(cx + 130, cy - 14, 28, 28, 6, CREAM); this.box(cx + 162, cy - 9, 9, 18, 3, CREAM);
    this.box(cx - 74 + hit, cy - 38 + hit / 2, 148 - hit * 2, 76 - hit, 38, RED); this.handset(cx, cy, 0.8, CREAM, Math.PI * 0.75);
    if (end >= 0) { g.globalAlpha = ease(end / 0.25); this.box(0, 0, W, H, 0, INK); g.globalAlpha = 1; this.text('Kamu keluar dari rapat', W / 2, H / 2, 82, { color: CREAM, align: 'center', weight: 800, alpha: ease((end - 0.15) / 0.3) }); }
    this.done();
  }

  /** Slide laporan: batang naik satu-satu, angkanya ngitung sampai 12, terus asal kenaikannya nongol. */
  slide(x, y, w, h, grow, fresh) {
    this.box(x, y, w, h, 32, CREAM); this.text('Penjualan', x + 48, y + 80, 84, { weight: 800 });
    this.text(`+${Math.round(12 * ease((grow - 0.25) / 0.75))}%`, x + 40, y + 256, 172, { color: TEAL, weight: 800 }); this.text('bulan ini', x + 50, y + 392, 60, { color: '#6B5F58', weight: 700 });
    // Tingginya jujur: batang terakhir memang 1,12 kali batang sebelumnya.
    const bars = [['Sep', 0.68], ['Okt', 0.73], ['Nov', 0.8], ['Des', 0.8 * 1.12]], base = y + h - 84, tall = h - 150, bw = 98, x2 = x + w - 48 - bars.length * bw - (bars.length - 1) * 20;
    bars.forEach(([month, v], i) => {
      const last = i === 3, bh = tall * v * ease((grow + 0.25 - i * 0.18) / 0.55), bx = x2 + i * (bw + 20); if (bh > 2) this.box(bx, base - bh, bw, bh, 14, last ? TEAL : '#CDBFA8');
      this.text(month, bx + bw / 2, base + 42, 44, { color: last ? INK : '#6B5F58', align: 'center', weight: 800 });
    });
    this.box(x2 - 10, base, w - 38 - (x2 - x), 6, 3, INK);
    const p = ease(fresh / 0.3); if (p > 0) { const s = 0.85 + 0.15 * p, g = this.g; g.globalAlpha = p; this.box(x + 44, y + h - 200, 452 * s, 140 * s, 28, AMBER); g.globalAlpha = 1; this.text('Terbanyak dari', x + 68, y + h - 162, 42, { weight: 700, alpha: p }); this.text('pelanggan baru', x + 68, y + h - 106, 50, { weight: 800, alpha: p }); }
  }
}

/** Chat grup kantor. Kalimat pentingnya disorot dua kali, soalnya dia beneran baca dua kali. */
export class GroupChat extends PhoneScreen {
  chat(t, { arrive = 0.7, reads = [], typing = 9 }) {
    const g = this.g; g.fillStyle = '#EFE4CF'; g.fillRect(0, 0, 600, 1272);
    const k = ease((t - arrive) / 0.35), up = -150 * ease((t - arrive) / 0.4), old = [['Pak Bos', 'Laporan ditunggu.', TEAL], ['Jaya', 'Siap, Pak.', null]];
    let y = 400 + up;
    for (const [who, msg, c] of old) { const me = !c; this.box(me ? 250 : 28, y, 322, 128, 28, me ? '#CFE3C4' : '#FFFBF2'); if (c) this.text(who, 54, y + 38, 27, { color: c, weight: 800 }); this.text(msg, me ? 278 : 54, y + (me ? 64 : 88), 29, { weight: 600 }); y += 152; }
    if (k > 0) {
      const bx = 28 - 40 * (1 - k); g.globalAlpha = k; this.box(bx, y, 544, 400, 32, '#FFFBF2'); this.text('Atasan', bx + 32, y + 50, 32, { color: '#B5483A', weight: 800 });
      const rows = ['Hari ini kerja', 'dari RUMAH, ya.', 'Rapat online jam 9,', 'kamera nyala.'];
      rows.forEach((r, i) => {
        const ry = y + 122 + i * 68;
        for (const at of reads) { const p = ease((t - at - i * 0.24) / 0.24); if (p > 0 && i < 2) this.box(bx + 24, ry - 31, 492 * p, 62, 10, at === reads[0] ? '#F6D98C' : '#F0B850'); }
        this.text(r, bx + 34, ry, 48, { weight: 800 });
      });
      g.globalAlpha = 1;
    }
    if (t > typing) { this.box(28, y + 424, 170, 76, 38, '#FFFBF2'); for (let i = 0; i < 3; i++) this.dot(76 + i * 38, y + 462 - 8 * Math.max(0, Math.sin(t * 8 - i * 0.9)), 9, '#8C7F76'); }
    this.box(0, 0, 600, 186, 0, TEAL); this.bar(CREAM); this.dot(80, 126, 40, CREAM); this.box(60, 104, 40, 46, 5, TEAL); for (const [a, b] of [[67, 112], [83, 112], [67, 130], [83, 130]]) this.box(a, b, 9, 10, 1, CREAM);
    this.text('Grup Kantor', 140, 112, 42, { color: CREAM, weight: 800 }); this.text('12 orang', 140, 154, 26, { color: CREAM, weight: 600 });
    this.box(24, 1172, 552, 72, 36, '#FFFBF2'); this.text('Tulis pesan', 60, 1208, 30, { weight: 600, color: '#8C7F76' }); this.done();
  }
}

/** Handuk dilipat, dipegang dari tengahnya. Dua lembar tipis yang ujungnya nggak rata. */
export function towel() {
  const out = new THREE.Group(), mat = (n, c) => { const m = new THREE.MeshStandardMaterial({ color: c, roughness: 0.95 }); m.name = n; return m; };
  const base = mat('cloth_towel', '#E9A48E'), band = mat('cloth_towel_band', '#FBF3E2');
  const sheet = (len, z, w) => {
    const S = new THREE.Shape(), r = 0.012, d = 0.018; S.moveTo(-w / 2, 0); S.lineTo(w / 2, 0); S.lineTo(w / 2 + 0.006, -len + r); S.quadraticCurveTo(w / 2, -len, w / 2 - r, -len); S.lineTo(-w / 2 + r, -len); S.quadraticCurveTo(-w / 2, -len, -w / 2 - 0.004, -len + r); S.closePath();
    const m = new THREE.Mesh(new THREE.ExtrudeGeometry(S, { depth: d, bevelSize: 0.006, bevelThickness: 0.006, bevelSegments: 3 }), base); m.position.z = z; out.add(m);
    for (const k of [0.045, 0.075]) { const b = new THREE.Mesh(new THREE.BoxGeometry(w + 0.02, 0.014, d + 0.016), band); b.position.set(0, -len + k, z + d / 2); out.add(b); }
  };
  sheet(0.34, 0.004, 0.15); sheet(0.29, -0.026, 0.145);
  const fold = new THREE.Mesh(new THREE.CapsuleGeometry(0.026, 0.12, 4, 12), base); fold.rotation.z = Math.PI / 2; out.add(fold);
  out.traverse((n) => { if (n.isMesh) n.castShadow = n.receiveShadow = true; }); return out;
}
