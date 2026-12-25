// check_overlap.mjs <episode> [jarak]: cari orang yang saling tembus di seluruh film.
// Mengukur jarak pusat badan tiap pasang orang yang tampil, 5 kali per detik.
import os from 'node:os'; import path from 'node:path';
const { openDemo, closeServer } = await import(`${process.env.LEMO ?? os.homedir() + '/lemo-opuscar'}/core/render/page.mjs`);
const { browser, page } = await openDemo(path.resolve(process.argv[2]), { w: 270, h: 480 });
const hits = await page.evaluate((min) => {
  const out = {}, { worlds, cuts } = window.FILM;
  const parked = (worlds.city?.entries ?? []).filter((e) => /^(motor|sepeda|bangku)/.test(e.asset) && Math.abs(e.pos[2]) < 1.6 && Math.abs(e.pos[0]) < 29);
  for (let t = 0; t < window.DUR; t += 0.2) {
    window.render(t);
    const cut = cuts.findLast((c) => t >= c.at), s = cut.from + t - cut.at, st = cut.stage, list = [];
    for (const [k, a] of Object.entries(st.cast)) if (!k.endsWith('_cam')) list.push([k, a.rootAt(s).p]);
    for (const c of st.crowds) for (const m of c.members) if (m.root.visible && m.actor) list.push([m.actor.id + (m.vehicle ? '(naik)' : ''), m.actor.rootAt(m.at(s)).p]);
    // Barang parkir di gang: kotak setengah panjang 0,5 dan setengah lebar 0,28 m, ditambah badan.
    if (cut.scene.world === 'city') for (const [k, p] of list) for (const e of parked) {
      if (/naik/.test(k) || p[1] > 1) continue;
      const dx = Math.abs(p[0] - e.pos[0]) - 0.5, dz = Math.abs(p[2] - e.pos[2]) - 0.28, d = Math.hypot(Math.max(dx, 0), Math.max(dz, 0)), key = `${cut.scene.id}: ${k} x ${e.asset}`;
      if (d < 0.22 && !(out[key]?.d <= d)) out[key] = { d: +d.toFixed(2), t: +t.toFixed(1) };
    }
    for (let i = 0; i < list.length; i++) for (let j = 0; j < i; j++) {
      const d = Math.hypot(list[i][1][0] - list[j][1][0], list[i][1][2] - list[j][1][2], list[i][1][1] - list[j][1][1]), key = `${cut.scene.id}: ${list[j][0]} x ${list[i][0]}`;
      if (d < min && !(out[key]?.d <= d)) out[key] = { d: +d.toFixed(2), t: +t.toFixed(1) };
    }
  }
  return out;
}, +(process.argv[3] ?? 0.55));
console.log(Object.keys(hits).length ? hits : 'tidak ada yang tembus');
await browser.close(); closeServer(); process.exit(0);
