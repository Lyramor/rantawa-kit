// shoot.mjs <folder thumbnail> <keluaran.png>: potret thumbnail 1080x1920.
import os from 'node:os'; import path from 'node:path';
const { openDemo, closeServer } = await import(`${process.env.LEMO ?? os.homedir() + '/lemo-opuscar'}/core/render/page.mjs`);
const { browser, page } = await openDemo(path.resolve(process.argv[2]), { w: 1080, h: 1920, q: 'ssaa=2', warnings: true });
await page.evaluate(() => window.render(1)); await page.screenshot({ path: process.argv[3] });
await browser.close(); closeServer(); process.exit(0);
