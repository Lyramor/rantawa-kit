// phone.js: layar HP yang hidup. Digambar di canvas lalu ditempel ke layar HP 3D,
// jadi ikut miring, kena blur, dan kena cahaya seperti benda lain di adegan.
import * as THREE from 'three';

const W = 600, H = 1272, INK = '#3A302C', CREAM = '#FBF3E2', RED = '#B5483A', FONT = "'Avenir Next', 'Helvetica Neue', sans-serif";
const cl = (x) => Math.max(0, Math.min(1, x)), ease = (x) => { x = cl(x); return x * x * (3 - 2 * x); };
const mm = (s) => `${String(Math.floor(s / 60)).padStart(2, '0')}.${String(Math.floor(s) % 60).padStart(2, '0')}`;

export class PhoneScreen {
  constructor(clock) {
    this.canvas = Object.assign(document.createElement('canvas'), { width: W, height: H });
    this.g = this.canvas.getContext('2d'); this.clock = clock;
    this.tex = new THREE.CanvasTexture(this.canvas); this.tex.flipY = false; this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 8; this.tex.generateMipmaps = true;
    this.tex.minFilter = THREE.LinearMipmapLinearFilter;
  }

  /** Ganti gambar layar di HP yang sudah dipegang tokoh. */
  attach(holder) {
    this.holder = holder;
    holder.traverse((n) => {
      if (!n.isMesh || n.material.name !== 'screen') return;
      n.material = new THREE.MeshStandardMaterial({ name: 'screen', color: '#000000', roughness: 1, emissive: '#ffffff', emissiveMap: this.tex, emissiveIntensity: 0.92 });
    });
    return this;
  }

  // ---------------------------------------------------------------- alat gambar
  text(s, x, y, size, { color = INK, weight = 700, align = 'left', alpha = 1 } = {}) {
    const g = this.g; g.save(); g.globalAlpha *= alpha; g.fillStyle = color; g.textAlign = align; g.textBaseline = 'middle'; g.font = `${weight} ${size}px ${FONT}`; g.fillText(s, x, y); g.restore();
  }
  box(x, y, w, h, r, color) { const g = this.g; g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); }
  dot(x, y, r, color) { const g = this.g; g.fillStyle = color; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }
  bar(color) { this.text(this.clock, 64, 46, 27, { color, weight: 700 }); this.box(500, 35, 44, 22, 6, color); }
  /** Gagang telepon. Putar 135 derajat jadi tanda tutup. */
  handset(x, y, s, color, rot = 0) {
    const g = this.g; g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s); g.strokeStyle = color; g.lineWidth = 9; g.lineCap = 'butt'; g.beginPath(); g.arc(12, -12, 27, Math.PI * 0.53, Math.PI * 0.97); g.stroke();
    g.fillStyle = color; for (const [a, b, r] of [[-17, -14, 0.1], [14, 17, 1.47]]) { g.save(); g.translate(a, b); g.rotate(r); g.beginPath(); g.roundRect(-8, -11, 16, 22, 5); g.fill(); g.restore(); } g.restore();
  }
  cover(src, x, y, w, h, r) {
    const g = this.g, k = Math.max(w / src.width, h / src.height), sw = w / k, sh = h / k; g.save(); g.beginPath(); g.roundRect(x, y, w, h, r); g.clip();
    g.drawImage(src, (src.width - sw) / 2, (src.height - sh) / 2, sw, sh, x, y, w, h); g.restore();
  }
  done() { this.tex.needsUpdate = true; }

  // -------------------------------------------------------------------- layar
  /** Harga tiket. u: detik sejak layarnya kelihatan; broke: detik saldonya disorot. */
  ticket(u, broke) {
    const g = this.g; g.fillStyle = '#F4EBDA'; g.fillRect(0, 0, W, H);
    const scroll = -150 * ease((u - 0.25) / 0.8);
    const rows = [['Kereta Malam', '19.40', 'Rp 640.000', 'Sisa 2 kursi'], ['Kereta Pagi', '06.15', 'Rp 585.000', 'Sisa 4 kursi'], ['Bus Malam', '20.00', 'Rp 450.000', 'Sisa 1 kursi'], ['Bus Pagi', '07.30', 'Rp 420.000', 'Sisa 3 kursi'], ['Travel', '21.00', 'Rp 510.000', 'Sisa 2 kursi']];
    rows.forEach(([name, time, price, left], i) => {
      const y = 262 + i * 212 + scroll; this.box(32, y, W - 64, 190, 30, '#FFFBF2');
      this.text(name, 64, y + 46, 34); this.text(time, W - 64, y + 46, 30, { align: 'right', weight: 600, alpha: 0.65 });
      this.text(price, 64, y + 122, 52, { weight: 800, color: '#B5483A' }); this.text(left, W - 64, y + 126, 25, { align: 'right', weight: 600, color: '#B5483A' });
    });
    this.box(0, 0, W, 232, 0, '#4E9A94'); this.bar(CREAM); this.text('Tiket Pulang', 44, 122, 50, { color: CREAM, weight: 800 }); this.text('Jakarta ke rumah, besok', 44, 180, 29, { color: CREAM, weight: 600 });
    const k = ease((u - broke) / 0.3), beat = k * Math.max(0, Math.sin((u - broke) * 9)) * Math.exp(-(u - broke) * 1.2);
    this.box(0, H - 330 - 26 * k, W, 400, 44, INK); this.text('Saldo kamu', 44, H - 268 - 26 * k, 31, { color: CREAM, weight: 600 });
    this.text('Rp 43.500', 44, H - 196 - 26 * k, 66 + 10 * beat, { color: k > 0.5 ? '#FF9C7E' : CREAM, weight: 800 });
    this.box(44, H - 138, W - 88, 84, 42, '#6B5F58'); this.text('Saldo nggak cukup', W / 2, H - 95, 32, { color: '#CFC3B4', align: 'center' });
    this.done();
  }

  /** Story orang yang lagi liburan. u: detik sejak layarnya kelihatan; taps: detik jempolnya geser ke story berikutnya. */
  stories(u, taps) {
    const g = this.g, all = [['Rian', 'Pantai dulu', '#E0914A'], ['Dewi', 'Puncak, 14 derajat', '#5D86B8'], ['Fajar', 'Bakar jagung!', '#B5483A'], ['Sinta', 'Otw kembang api', '#7A5AA0']];
    const poly = (c, ...p) => { g.fillStyle = c; g.beginPath(); p.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.fill(); };
    const wave = (y, amp, c, v, o) => { g.fillStyle = c; g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 20) g.lineTo(x, y + Math.sin(x * 0.014 + u * v + o) * amp); g.lineTo(W, H); g.fill(); };
    const person = (x, y, k, shirt, arm, hair = INK) => { // badan kapsul, kepala bulat, tangan diangkat
      g.save(); g.translate(x, y); g.scale(k, k); g.strokeStyle = shirt; g.lineWidth = 24; g.lineCap = 'round';
      for (const q of [-1, 1]) { g.beginPath(); g.moveTo(q * 38, 34); g.lineTo(q * 84, 34 - arm - 10 * Math.sin(u * 7 + q)); g.stroke(); }
      this.box(-50, 14, 100, 190, 44, shirt); this.dot(0, -46, 62, hair); this.dot(0, -34, 52, '#CF9163'); this.dot(-19, -36, 6, INK); this.dot(19, -36, 6, INK); g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.arc(0, -24, 16, 0.25, Math.PI - 0.25); g.stroke(); g.restore(); };
    const scenes = [
      () => { this.box(0, 0, W, H, 0, '#8CCBDD'); this.dot(450, 450, 88, '#FBE3A0'); wave(610, 10, '#3F9DAF', 1.6, 0); wave(690, 13, '#5DB6BF', 2.1, 2); wave(785, 16, CREAM, 1.7, 4); wave(812, 16, '#EBCB93', 1.7, 4);
        poly('#7A5236', [-10, 960], [70, 960], [150, 470], [118, 462]); for (let i = 0; i < 6; i++) { const a = -2.9 + i * 0.62 + Math.sin(u * 1.8 + i) * 0.04; poly('#4F8A4B', [134, 466], [134 + Math.cos(a) * 110 - Math.sin(a) * 34, 466 + Math.sin(a) * 110 + Math.cos(a) * 34], [134 + Math.cos(a) * 215, 500 + Math.sin(a) * 215]); }
        person(215, 800, 1.05, '#E0694A', 95); person(370, 770, 0.98, '#F2C23A', 95, '#5B4326'); },
      () => { this.box(0, 0, W, H, 0, '#2C3F66'); for (let i = 0; i < 22; i++) this.dot((i * 137) % W, 250 + (i * 89) % 330, 3 + 2 * Math.sin(u * 4 + i), CREAM);
        poly('#4C6491', [-20, 900], [170, 500], [380, 900]); poly('#5F7AA8', [200, 900], [430, 430], [680, 900]); poly(CREAM, [430, 430], [388, 516], [428, 500], [468, 522]); this.box(0, 860, W, 420, 0, '#39543F');
        poly('#E0914A', [240, 1010], [380, 770], [520, 1010]); poly('#7A3F2A', [345, 1010], [380, 850], [416, 1010]); person(150, 800, 1.02, '#B5483A', 60); },
      () => { this.box(0, 0, W, H, 0, '#4A3140'); this.box(0, 880, W, 400, 0, '#6B4A3C'); for (let i = 0; i < 7; i++) { g.strokeStyle = '#2A1E26'; g.lineWidth = 4; this.dot(40 + i * 88, 400 + 26 * Math.sin(i * 1.05), 15, i % 2 ? '#F2C23A' : '#E0694A'); }
        person(120, 720, 0.98, '#4E9A94', 40); person(370, 700, 0.98, '#F2C23A', 40, '#5B4326'); for (let i = 0; i < 5; i++) { const h = 70 + 34 * Math.sin(u * 11 + i * 2); poly(i % 2 ? '#F2A03A' : '#E0603A', [180 + i * 50, 950], [212 + i * 50, 950 - h], [244 + i * 50, 950]); }
        this.box(150, 940, 300, 44, 12, '#2A1E26'); for (let i = 0; i < 3; i++) { this.box(190 + i * 78, 868 + 5 * Math.sin(u * 5 + i), 42, 82, 21, '#F7D25A'); this.box(204 + i * 78, 940, 14, 60, 7, '#7FA65A'); } },
      () => { this.box(0, 0, W, H, 0, '#1E2148'); [[130, 530, '#F2C23A'], [330, 430, '#E0694A'], [490, 560, '#6FC2B8']].forEach(([x, y, c], i) => { const q = (u * 0.75 + i * 0.37) % 1, r = 150 * ease(q * 1.5); g.globalAlpha = 1 - q * q; for (let k = 0; k < 14; k++) this.dot(x + Math.cos(k * 0.449) * r, y + Math.sin(k * 0.449) * r + 30 * q * q, 9 * (1 - q * 0.6), c); g.globalAlpha = 1; });
        for (let i = 0; i < 7; i++) { const h = 180 + (i * 97) % 150; this.box(i * 90 - 10, 960 - h, 82, h, 0, '#343A70'); for (let k = 0; k < 4; k++) this.box(i * 90 + 12 + (k % 2) * 26, 985 - h + (k >> 1) * 48, 14, 22, 0, '#F2D28A'); } this.box(0, 940, W, 400, 0, '#2B2E58'); person(140, 800, 0.95, '#E58AA0', 100, '#5B4326'); person(330, 790, 0.95, '#4E9A94', 100); },
    ];
    const n = taps.filter((x) => u >= x).length, i = n % all.length, last = n ? taps[n - 1] : 0, k = n ? ease((u - last) / 0.22) : 1;
    const page = (m, x) => { g.save(); g.translate(x, 0); g.beginPath(); g.rect(0, 0, W, H); g.clip(); scenes[m](); const [name, cap, c] = all[m];
      this.box(0, 0, W, 212, 0, 'rgba(38,34,31,.55)'); this.dot(82, 148, 42, CREAM); this.dot(82, 148, 36, c); this.text(name[0], 82, 151, 38, { color: CREAM, align: 'center', weight: 800 }); this.text(name, 142, 148, 40, { color: CREAM, weight: 800 });
      g.font = `800 50px ${FONT}`; const w = g.measureText(cap).width + 64; this.box(34, 240, w, 88, 24, CREAM); this.text(cap, 34 + w / 2, 286, 50, { align: 'center', weight: 800 }); /* di atas, soalnya bawahnya ketutup jempol */ g.restore(); };
    if (k < 1) page((i + all.length - 1) % all.length, -W * k); page(i, W * (1 - k));
    for (let m = 0; m < 4; m++) { this.box(28 + m * 138, 82, 126, 9, 4, 'rgba(251,243,226,.4)'); const f = m < i ? 1 : m > i ? 0 : cl((u - last) / 3.5 + 0.12); if (f > 0) this.box(28 + m * 138, 82, 126 * f, 9, 4, CREAM); }
    this.bar(CREAM); this.done();
  }

  /** Panggilan masuk. u: detik sejak bunyi; tap: detik tombol hijaunya dipencet. */
  incoming(u, tap, name = 'Ibu') {
    const g = this.g; g.fillStyle = '#31564F'; g.fillRect(0, 0, W, H); this.bar(CREAM);
    this.text('Panggilan video masuk', W / 2, 178, 32, { color: CREAM, align: 'center', weight: 600, alpha: 0.85 }); this.text(name, W / 2, 258, 84, { color: CREAM, align: 'center', weight: 800 });
    for (let i = 0; i < 3; i++) { const q = (u * 0.8 + i / 3) % 1; g.globalAlpha = (1 - q) * 0.35; this.dot(W / 2, 560, 150 + q * 130, '#BFE3C6'); } g.globalAlpha = 1;
    this.dot(W / 2, 560, 150, '#F3E3C7'); g.save(); g.beginPath(); g.arc(W / 2, 560, 150, 0, 7); g.clip(); // potret kecil Ibu dengan kerudungnya
    this.dot(W / 2, 545, 104, '#FFF8EA'); this.box(W / 2 - 118, 600, 236, 160, 80, '#FFF8EA'); this.dot(W / 2, 548, 74, '#CF9163'); this.dot(W / 2 - 26, 548, 9, INK); this.dot(W / 2 + 26, 548, 9, INK);
    g.strokeStyle = INK; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.arc(W / 2, 566, 20, 0.3, Math.PI - 0.3); g.stroke(); g.restore();
    const shake = Math.sin(u * 34) * 0.16 * (Math.sin(u * 5) > 0 ? 1 : 0), p = ease((u - tap) / 0.14), hop = (1 - Math.abs(Math.sin(u * 4))) * -14 * (1 - p);
    this.dot(150, 1050, 66, '#C9543F'); this.handset(150, 1050, 0.95, CREAM, Math.PI * 0.75); this.dot(450, 1050 + hop, 66 * (1 - 0.16 * p), '#6FAE5C'); this.handset(450, 1050 + hop, 0.95, CREAM, shake);
    this.text('Tolak', 150, 1152, 27, { color: CREAM, align: 'center', weight: 600 }); this.text('Angkat', 450, 1152, 27, { color: CREAM, align: 'center', weight: 600 });
    if (p > 0) { g.globalAlpha = 0.4 * (1 - ease((u - tap) / 0.35)); this.dot(450, 1050, 66 + 90 * p, '#FFFFFF'); g.globalAlpha = 1; }
    this.done();
  }

  /** Telepon suara biasa. u: detik sejak bunyi, atau lama ngobrol kalau live. */
  voice(u, { name = 'Mas Bos', live = false } = {}) {
    const g = this.g; g.fillStyle = '#31564F'; g.fillRect(0, 0, W, H); this.bar(CREAM);
    this.text(live ? mm(Math.max(0, u)) : 'Panggilan masuk', W / 2, 178, 36, { color: CREAM, align: 'center', weight: 600, alpha: 0.85 }); this.text(name, W / 2, 268, 88, { color: CREAM, align: 'center', weight: 800 });
    if (!live) for (let i = 0; i < 3; i++) { const q = (Math.max(0, u) * 0.8 + i / 3) % 1; g.globalAlpha = (1 - q) * 0.35; this.dot(W / 2, 600, 150 + q * 130, '#BFE3C6'); } g.globalAlpha = 1;
    this.dot(W / 2, 600, 150, '#F3E3C7'); g.save(); g.beginPath(); g.arc(W / 2, 600, 150, 0, 7); g.clip(); this.dot(W / 2, 566, 58, '#31564F'); this.box(W / 2 - 100, 640, 200, 200, 90, '#31564F'); g.restore();
    if (live) { this.dot(W / 2, 1050, 70, '#C9543F'); this.handset(W / 2, 1050, 1, CREAM, Math.PI * 0.75); this.done(); return; }
    const shake = Math.sin(u * 34) * 0.16 * (Math.sin(u * 5) > 0 ? 1 : 0), hop = (1 - Math.abs(Math.sin(u * 4))) * -14;
    this.dot(150, 1050, 66, '#C9543F'); this.handset(150, 1050, 0.95, CREAM, Math.PI * 0.75); this.dot(450, 1050 + hop, 66, '#6FAE5C'); this.handset(450, 1050 + hop, 0.95, CREAM, shake); this.done();
  }

  /** Grup kantor yang nggak pernah dibaca. Daftar obrolan, dipencet, lalu digulir naik ke pesan pertama. sec: lama teleponnya. */
  groupChat(u, { sec = 20, tap = 1.15 } = {}) {
    const g = this.g, open = ease((u - tap - 0.12) / 0.26), TEAL = '#4E9A94';
    const head = (title, small) => { this.box(0, 0, W, 268, 0, TEAL); this.box(0, 0, W, 116, 0, '#6FAE5C'); this.bar(CREAM); this.text(`Telepon Mas Bos  ${mm(sec + u)}`, W / 2, 88, 28, { color: CREAM, align: 'center' }); this.text(title, 40, small ? 172 : 192, 54, { color: CREAM, weight: 800 }); if (small) this.text(small, 40, 228, 30, { color: CREAM, weight: 600, alpha: 0.9 }); };
    if (open < 1) {
      g.save(); g.translate(-150 * open, 0); g.fillStyle = '#FBF3E2'; g.fillRect(0, 0, W + 150, H);
      const rows = [['Grup Kantor', 'Dimas: Jaya ke mana ya?', '16.58', '#E0A63A', 47], ['Ucup', 'Dingin nggak di sana?', '12.10', '#4E9A94'], ['Bu Endang', 'Uang kos jangan lupa', '09.30', '#B5483A'], ['Ibu', 'Semangat kerjanya, Nak', '06.20', '#8CA05A'], ['Tiara', 'Oleh-oleh mana?', 'Minggu', '#7A6A9A']];
      rows.forEach(([name, last, time, color, n], i) => {
        const y = 268 + i * 178; if (!i) this.box(0, y, W, 178, 0, u > tap ? '#E9D9B4' : '#FFFBF2');
        this.dot(88, y + 89, 54, color); this.text(name[0], 88, y + 91, 50, { color: CREAM, align: 'center', weight: 800 });
        this.text(name, 164, y + 62, 40, { weight: 800 }); this.text(last, 164, y + 116, 28, { weight: 500, alpha: 0.75 }); this.text(time, W - 30, y + 60, 25, { align: 'right', weight: 600, color: n ? RED : INK });
        if (n) { const k = 1 + 0.12 * Math.max(0, Math.sin(u * 8)); this.dot(W - 62, y + 122, 36 * k, RED); this.text(String(n), W - 62, y + 124, 36, { color: CREAM, align: 'center', weight: 800 }); }
        this.box(164, y + 175, W, 3, 0, '#E9DDC6');
      });
      head('Obrolan'); g.restore();
    }
    if (open > 0) {
      g.save(); g.translate(W * (1 - open), 0); g.fillStyle = '#EADFC9'; g.fillRect(0, 0, W, H);
      const up = ease((u - tap - 0.55) / 0.95), y0 = 300 - 1130 * (1 - up), lit = ease((u - tap - 1.4) / 0.3);
      this.box(60, y0, W - 120, 72, 36, INK); this.text('47 pesan belum dibaca', W / 2, y0 + 38, 34, { color: CREAM, align: 'center', weight: 800 });
      const say = (y, who, lines, time, color, size = 42, big = 0) => { const h = 84 + lines.length * size * 1.28 + 14; this.box(28, y, W - (big ? 56 : 130), h, 28, big ? (lit > 0.5 ? '#FFE9A8' : '#FFFBF2') : '#FFFBF2'); this.text(who, 58, y + 42, 32, { color, weight: 800 }); this.text(time, W - (big ? 58 : 132), y + 42, 26, { align: 'right', weight: 600, alpha: 0.65 }); lines.forEach((l, i) => this.text(l, 58, y + 96 + i * size * 1.28, size, { weight: big ? 800 : 600 })); return y + h + 22; };
      let y = say(y0 + 100, 'Mas Bos', ['Pagi, semua.', 'Hari ini kerja', 'dari rumah, ya.', 'Jangan ke kantor.'], '06.40', RED, 52, 1);
      for (const [who, l, time, c] of [['Dimas', ['Siap, Mas!'], '06.41', TEAL], ['Rini', ['Asyik, masih sarungan'], '06.42', '#7A6A9A'], ['Dimas', ['Sama, belum mandi'], '06.43', TEAL], ['Bayu', ['Mantap'], '06.45', '#8C6A2A'], ['Bayu', ['Rapatnya batal, kan?'], '09.58', '#8C6A2A'], ['Mas Bos', ['Iya, besok aja'], '09.59', RED], ['Rini', ['Laporan aman ya'], '10.12', '#7A6A9A'], ['Bayu', ['Jaya kok diam?'], '15.20', '#8C6A2A'], ['Dimas', ['Jaya ke mana ya?'], '16.58', TEAL]]) y = say(y, who, l, time, c);
      head('Grup Kantor', 'Mas Bos, Dimas, Rini, Bayu, kamu'); g.restore();
    }
    this.done();
  }

  /** Video call. feed dan pip: canvas gambar lawan bicara dan muka sendiri. end: detik sejak ditutup. */
  call(sec, feed, pip, { name = 'Ibu', end = -1, join = 9 } = {}) {
    const g = this.g; g.fillStyle = '#26221F'; g.fillRect(0, 0, W, H);
    if (feed) this.cover(feed, 0, 0, W, H, 0);
    if (join < 0.35) { g.globalAlpha = 1 - join / 0.35; this.box(0, 0, W, H, 0, '#31564F'); g.globalAlpha = 1; }
    if (end >= 0) { g.globalAlpha = 0.86 * ease(end / 0.25); this.box(0, 0, W, H, 0, '#26221F'); g.globalAlpha = 1; }
    const out = end >= 0 ? 1 - ease(end / 0.25) : 1;
    g.globalAlpha = out; this.box(W / 2 - 108, 76, 216, 92, 46, 'rgba(38,34,31,.72)'); this.text(name, W / 2, 106, 32, { color: CREAM, align: 'center', weight: 800 }); this.text(mm(sec), W / 2, 142, 25, { color: CREAM, align: 'center', weight: 600 });
    if (pip) { this.box(W - 206, 202, 176, 264, 32, CREAM); this.cover(pip, W - 200, 208, 164, 252, 27); }
    this.box(70, H - 196, W - 140, 132, 66, 'rgba(38,34,31,.72)'); this.dot(W / 2, H - 130, 52 - (end >= 0 && end < 0.2 ? 8 : 0), '#C9543F'); this.handset(W / 2, H - 130, 0.76, CREAM, Math.PI * 0.75);
    for (const x of [150, W - 150]) this.dot(x, H - 130, 40, 'rgba(251,243,226,.22)');
    g.strokeStyle = CREAM; g.lineWidth = 6; this.box(143, H - 151, 14, 28, 7, CREAM); g.beginPath(); g.arc(150, H - 134, 15, 0.1, Math.PI - 0.1); g.moveTo(150, H - 118); g.lineTo(150, H - 108); g.stroke();
    this.box(W - 172, H - 143, 28, 26, 6, CREAM); g.fillStyle = CREAM; g.beginPath(); g.moveTo(W - 141, H - 130); g.lineTo(W - 127, H - 142); g.lineTo(W - 127, H - 118); g.fill(); g.globalAlpha = 1; this.bar(CREAM);
    if (end >= 0) { const a = ease((end - 0.15) / 0.3); this.text('Panggilan selesai', W / 2, 590, 48, { color: CREAM, align: 'center', weight: 800, alpha: a }); this.text(mm(sec), W / 2, 654, 36, { color: CREAM, align: 'center', weight: 600, alpha: a * 0.8 }); }
    this.done();
  }

  /** Layar kunci. drop: detik kartu notifikasinya turun dari atas. */
  lock(u, drop, { date = 'Senin, 28 Desember', from = 'Grup Kantor', who = '', body = '', count = '' } = {}) {
    const g = this.g; g.fillStyle = '#E9B45C'; g.fillRect(0, 0, W, H); this.dot(W / 2, 1010, 250, '#F6DFA6'); this.box(0, 1010, W, 262, 0, '#4E9A94'); this.box(0, 1120, W, 152, 0, '#3B7B77'); this.bar(INK);
    const [h, m] = this.clock.split('.'); this.text(date, W / 2, 178, 34, { align: 'center', weight: 600 }); this.text(`${h}.${m}`, W / 2, 288, 150, { align: 'center', weight: 800 });
    const k = ease((u - drop) / 0.35), pop = k * Math.exp(-Math.max(0, u - drop - 0.35) * 5) * Math.sin(Math.max(0, u - drop - 0.35) * 18) * 8;
    if (k > 0) {
      const y = 430 - 90 * (1 - k) + pop; g.globalAlpha = k; this.box(28, y, W - 56, 330, 40, '#FFFBF2'); this.dot(92, y + 72, 36, '#4E9A94');
      for (const [x, r] of [[79, 11], [105, 11]]) this.dot(x, y + 64, r, CREAM); this.box(64, y + 78, 56, 18, 9, CREAM);
      this.text(from, 148, y + 58, 43, { weight: 800 }); this.text(count, 148, y + 104, 28, { weight: 600, color: '#B5483A' });
      this.text(who, 60, y + 176, 34, { weight: 800 }); body.split('\n').forEach((x, i) => this.text(x, 60, y + 226 + i * 48, 36, { weight: 600 })); g.globalAlpha = 1;
    }
    this.done();
  }

  /** Alarm bunyi. off: detik tombolnya dipencet, sesudah itu layarnya balik ke layar kunci. */
  alarm(u, off, date = 'Senin') {
    const k = ease((u - off - 0.12) / 0.25);
    if (k >= 1) { this.lock(0, 9); return; }
    const g = this.g, ring = u < off, hit = ease((u - off) / 0.1), beat = ring ? Math.sin(u * 46) * (Math.sin(u * 7) > -0.3 ? 1 : 0) : 0;
    g.fillStyle = '#B5483A'; g.fillRect(0, 0, W, H); this.bar(CREAM);
    if (ring) for (let i = 0; i < 3; i++) { const q = (u * 1.1 + i / 3) % 1; g.globalAlpha = (1 - q) * 0.4; this.dot(W / 2, 330, 120 + q * 170, '#FF9C7E'); } g.globalAlpha = 1;
    this.dot(W / 2, 330, 120, CREAM); g.save(); g.translate(W / 2, 330); g.rotate(beat * 0.16); this.box(-46, -56, 92, 96, 46, INK); this.box(-46, -4, 92, 44, 4, INK); this.box(-64, 34, 128, 18, 9, INK); this.dot(beat * 9, 62, 14, INK); g.restore();
    this.text(this.clock, W / 2, 610, 190, { color: CREAM, align: 'center', weight: 800 }); this.text(date, W / 2, 742, 54, { color: CREAM, align: 'center', weight: 700 });
    const s = 1 - 0.05 * hit; this.box(W / 2 - 230 * s, 960 - 80 * s, 460 * s, 160 * s, 80 * s, hit > 0.5 ? '#E9B45C' : CREAM); this.text('Matikan', W / 2, 963, 54 * s, { align: 'center', weight: 800 });
    if (k > 0) { g.globalAlpha = k; this.box(0, 0, W, H, 0, '#E9B45C'); g.globalAlpha = 1; }
    this.done();
  }
}
