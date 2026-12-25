// marks.mjs <episode> <folder> <adegan|all> [pecahan...]: gambar kecil di beberapa titik tiap potongan.
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const { openDemo, closeServer } = await import(`${process.env.LEMO ?? os.homedir() + '/lemo-opuscar'}/core/render/page.mjs`);
const [ep, dir, only = 'all', ...fr] = process.argv.slice(2), at = fr.length ? fr.map(Number) : [0.25, 0.75]; fs.mkdirSync(dir, { recursive: true });
const { browser, page } = await openDemo(path.resolve(ep), { w: 540, h: 960, q: only === 'all' ? '' : `only=${only}`, warnings: true });
const cuts = await page.evaluate(() => window.CUTS);
console.log('durasi', await page.evaluate(() => window.DUR), cuts.map((c) => `${c.scene} ${c.at}+${c.dur.toFixed(2)}`).join(' | '));
for (const [i, c] of cuts.entries()) for (const f of at) {
  await page.evaluate((t) => window.render(t), c.at + c.dur * f);
  await page.screenshot({ path: `${dir}/${c.scene}_${String(i).padStart(2, '0')}_${String(f * 100).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 88 });
}
await browser.close(); closeServer(); process.exit(0);
