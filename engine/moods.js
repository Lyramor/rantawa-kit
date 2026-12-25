// moods.js: angka cahaya tiap suasana. look.js yang memakainya.
//
// Warna sRGB. sun: azimuth 0 = datang dari +Z, positif ke arah +X; elevasi
// derajat. haze.start/len: meter mulai pudar dan jarak sampai pudar 63 persen.
// face: cahaya kecil dari kamera khusus kulit, mata, rambut, dan baju.
// glow: pengali benda `glow_*`. lamps: pengali lampu titik di sekitar kamera.

// Warna lampu di sini dibaca three secara linear, jadi krem tipis pun sudah
// memotong biru sepertiga. Bahan dunianya sendiri sudah hangat; lampunya harus
// hampir netral, kalau tidak semua putih jadi cokelat muda.
//
// Acuan terangnya gambar datar bertingkat dua: sisi terang rata, sisi teduh rata,
// batasnya jelas. Jadi matahari tidak terlalu kuat dan teduhnya diisi krem.
// band: setegas apa batas itu (0..1). hot: sinar di tepi badan. gobo: cetakan
// bayangan jendela atau daun. motes: debu melayang.
const day = {
  sun: { az: -38, el: 46, color: '#FFF6E8', power: 3.6, soft: 0.45 },
  hemi: { sky: '#F1F0F0', ground: '#D9CEC4', power: 1.45 },
  fill: { color: '#F3E6D6', power: 0.12 }, env: 0.26, band: 0.88, hot: 0.55, gobo: null, motes: 0,
  sky: { zenith: '#4C9BE0', horizon: '#E4EFF2', ground: '#C9C3B8', glow: '#FFF6DC', glowPower: 0.5, cloud: 0.5, cloudLit: '#FFFDF6', cloudShade: '#CFDCE8', stars: 0 },
  haze: { start: 34, len: 520, max: 0.7, height: 70, sun: 0.35 },
  glow: 0, lamps: 0, wet: 0, rain: 0, rim: { color: '#FFF1DA', power: 0.22 },
  exposure: 1.08, ao: { amt: 0.5, tint: '#5A4034' }, bloom: 0.2,
  grade: { warmth: 0.002, saturation: 1.1, contrast: 1.04, black: '#15100E', white: '#FFFDF7', cream: '#FFFDF8', vignette: 0.16 },
  dof: 0.009,
  // Pengisi muka dari arah kamera; floor = terang minimal yang dikejar.
  face: { color: '#FFE6D0', power: 0.4, floor: 0.3 },
};

const merge = (a, b) => {
  const o = { ...a };
  for (const k in b) o[k] = b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) ? merge(a[k] ?? {}, b[k]) : b[k];
  return o;
};
export { merge };

const room = merge(day, {
  hemi: { sky: '#F6F1EA', ground: '#DDD0C2', power: 1.4 }, env: 0.24, fill: { color: '#F6EBDA', power: 0.15 },
  haze: { max: 0 }, bloom: 0.22, exposure: 1.1, dof: 0.01, motes: 0.55,
  grade: { vignette: 0.18, cream: '#FFFCF4' }, inside: true,
});

// Malamnya condong ke ungu nila, dengan lampu kuning sebagai lawannya.
const nightSky = { zenith: '#1F2350', horizon: '#5E5480', ground: '#3A3048', glow: '#C9B9EA', glowPower: 0.3, cloud: 0.35, cloudLit: '#6C6494', cloudShade: '#35345F', stars: 1 };

export const MOODS = {
  // Pagi: matahari rendah, bayangan panjang.
  pagi: merge(day, {
    sun: { az: 58, el: 27, color: '#FFEDD2', power: 3.9 }, hemi: { sky: '#ECE9EA', ground: '#D8C9BA', power: 1.4 },
    sky: { zenith: '#62ABE2', horizon: '#F3EEDF', glow: '#FFEBC4', glowPower: 0.8, cloud: 0.38, cloudLit: '#FFFAEE', cloudShade: '#D3DAE4' },
    haze: { start: 26, len: 420, max: 0.76, height: 45, sun: 0.7 }, hot: 0.7, motes: 0.2,
  }),
  siang: day,
  // Sore: emasnya di sisi yang kena matahari, teduhnya ungu muda.
  sore: merge(day, {
    exposure: 1.06, sun: { az: -58, el: 22, color: '#FFC27C', power: 4.2, soft: 0.6 },
    hemi: { sky: '#D8CCE2', ground: '#CDB2A2', power: 1.3 }, fill: { color: '#D5C4E0', power: 0.25 },
    sky: { zenith: '#7C93C6', horizon: '#FFD6A2', ground: '#B9A596', glow: '#FFC27A', glowPower: 0.9, cloud: 0.5, cloudLit: '#FFDDB0', cloudShade: '#BBA2BC' },
    haze: { start: 30, len: 380, max: 0.8, height: 55, sun: 0.8 },
    glow: 0.35, lamps: 0.22, hot: 0.9, bloom: 0.26, motes: 0.35, grade: { cream: '#FFF8E8', vignette: 0.2 },
  }),
  malam: merge(day, {
    sun: { az: 40, el: 48, color: '#C6BCEC', power: 1.3, soft: 0.8 },
    hemi: { sky: '#9A94BE', ground: '#8E7674', power: 0.9 }, fill: { color: '#FFD9A8', power: 1.05, fromCamera: true }, env: 0.3,
    sky: nightSky, haze: { start: 22, len: 260, max: 0.8, height: 70, sun: 0.15 },
    glow: 1, lamps: 1, hot: 0.9, rim: { color: '#FFD9A6', power: 0.4 }, face: { color: '#FFDCC4', power: 0.65, floor: 0.32 }, exposure: 1.22, bloom: 0.42, motes: 0.25,
    ao: { amt: 0.45, tint: '#3A2744' },
    grade: { warmth: 0.01, saturation: 1.0, contrast: 1.0, black: '#17122A', white: '#FFF4E0', vignette: 0.26 },
  }),
  hujan: merge(day, {
    sun: { az: -30, el: 58, color: '#E6E8EE', power: 1.0, soft: 2.5 }, band: 0.7, hot: 0.8,
    hemi: { sky: '#CDD2E0', ground: '#A9A3A8', power: 1.4 }, fill: { color: '#C9CEDC', power: 0.2 }, env: 0.55,
    sky: { zenith: '#8B93A8', horizon: '#C9CCD8', ground: '#A4A4AA', glow: '#DEE0E8', glowPower: 0.2, cloud: 0.85, cloudLit: '#CACCD6', cloudShade: '#8990A2' },
    haze: { start: 8, len: 105, max: 0.92, height: 90, sun: 0.1 },
    face: { power: 0.75, floor: 0.45 }, glow: 0.8, lamps: 0.7, wet: 1, rain: 1, rim: { color: '#E6E8F2', power: 0.35 }, bloom: 0.26,
    grade: { warmth: -0.004, saturation: 0.98, contrast: 1.0, cream: '#FFFFFF', vignette: 0.2 },
  }),

  kamar_siang: merge(room, { sun: { az: 14, el: 33, power: 4.4 } }),
  kamar_malam: merge(room, {
    sun: { az: 12, el: 40, color: '#A49CE0', power: 0.4, soft: 1 },
    hemi: { sky: '#D8C6C0', ground: '#A98E84', power: 0.85 }, env: 0.14, fill: { color: '#FFE2BE', power: 0.25, fromCamera: true },
    sky: nightSky, face: { color: '#FFE8D8', power: 0.7, floor: 0.36 }, glow: 1, lamps: 0, key: { color: '#FFDCA6', power: 6.4, soft: 0.14 }, bloom: 0.36, exposure: 1.1, hot: 0.5,
    rim: { color: '#FFD9AE', power: 0.25 }, grade: { saturation: 1.02, contrast: 1.03, black: '#19111A', vignette: 0.28 },
  }),
  warung: merge(room, {
    sun: { az: 6, el: 30, color: '#FFE9C4', power: 3.2 }, glow: 0.6, key: { color: '#FFE6BC', power: 4.2, soft: 0.14 },
  }),
  kantor: merge(room, {
    sun: { az: -26, el: 32, color: '#FFF1D4', power: 3.8 }, hemi: { sky: '#F1EFEA', ground: '#D6CCC0', power: 1.35 },
    fill: { color: '#EEF0F0', power: 0.2 }, face: { power: 0.5, floor: 0.36 }, glow: 0.5, haze: { start: 40, len: 330, max: 0.8 }, motes: 0.3,
    grade: { cream: '#FFFDF6', vignette: 0.14 },
  }),
  // Lembur: lampu plafon menyala, kota di luar sudah gelap.
  kantor_malam: merge(room, {
    sun: { az: 160, el: 52, color: '#FFF1DC', power: 0.9, soft: 2 }, hemi: { sky: '#EFE6DA', ground: '#B8A498', power: 1.2 }, env: 0.18,
    fill: { color: '#F2E6DC', power: 0.45, fromCamera: true }, face: { power: 0.9, floor: 0.45 }, haze: { start: 30, len: 280, max: 0.8 },
    sky: nightSky, glow: 1, bloom: 0.3, exposure: 1.08, motes: 0.2, grade: { black: '#17122A', vignette: 0.24 },
  }),
};
// Nama Inggris untuk yang terbiasa; isinya objek yang sama.
Object.assign(MOODS, { morning: MOODS.pagi, noon: MOODS.siang, dusk: MOODS.sore, night: MOODS.malam, rain: MOODS.hujan, room_day: MOODS.kamar_siang, room_night: MOODS.kamar_malam, office: MOODS.kantor, office_night: MOODS.kantor_malam });
