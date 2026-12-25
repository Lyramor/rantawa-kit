// cuts.mjs <episode> <folder>: daftar potongan (untuk audio.py) dan satu gambar per potongan.
import fs from 'node:fs';
import os from 'node:os'; import path from 'node:path';
const { openDemo, closeServer } = await import(`${process.env.LEMO ?? os.homedir() + '/lemo-opuscar'}/core/render/page.mjs`);
const [ep, dir] = process.argv.slice(2), { browser, page } = await openDemo(path.resolve(ep), { w: 1080, h: 1920 });
const cuts = await page.evaluate(() => window.CUTS);
fs.writeFileSync(`${dir}/mix.json`, JSON.stringify({ cuts, speech: await page.evaluate(() => window.SPEECH), sounds: await page.evaluate(() => window.SOUNDS) }));
for (const [i, c] of cuts.entries()) {
  await page.evaluate((t) => window.render(t), c.at + c.dur * 0.7);
  await page.screenshot({ path: `${dir}/cut_${String(i).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 92 });
}
await browser.close(); closeServer(); process.exit(0);
