// seq.mjs <episode> <awalan> <adegan> <mulai> <selesai> <jumlah>: deretan frame kecil buat ngecek gerak.
import os from 'node:os'; import path from 'node:path';
const { openDemo, closeServer } = await import(`${process.env.LEMO ?? os.homedir() + '/lemo-opuscar'}/core/render/page.mjs`);
const [ep, out, only, a, b, n] = process.argv.slice(2), size = process.env.BIG ? { w: 1080, h: 1920 } : { w: 270, h: 480 };
const { browser, page } = await openDemo(path.resolve(ep), { ...size, q: `only=${only}`, warnings: true });
for (let i = 0; i < +n; i++) {
  await page.evaluate((t) => window.render(t), +a + ((b - a) * i) / Math.max(1, n - 1));
  await page.screenshot({ path: `${out}_${String(i).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 88 });
}
await browser.close(); closeServer(); process.exit(0);
