// shoot.mjs <folder> [nama...]: potret foto profil dan sampul.
import os from 'node:os'; import fs from 'node:fs';
const { openDemo, closeServer } = await import(`${process.env.LEMO ?? os.homedir() + '/lemo-opuscar'}/core/render/page.mjs`);
const [dir, ...only] = process.argv.slice(2); fs.mkdirSync(dir, { recursive: true });
const JOBS = {
  'profil': { scene: 'face_b', w: 1080, h: 1080, t: 0.9 },
  // Diukur dari aplikasi FB: di HP sampulnya 3:2 dan foto profil menutup x 28-72% mulai y 48%.
  // Di laptop yang kelihatan cuma y 21-79%, jadi tulisannya harus muat di y 21-47%.
  'sampul-facebook': { scene: 'cover_fb', w: 1620, h: 1080, t: 1, css: { '--x': '6.5vw', '--y': '22vh', '--size': '186px' } },
  // Di halaman profil TikTok cuma bagian tengahnya yang kelihatan (1080x1440).
  'sampul-tiktok': { scene: 'cover_tt', w: 1080, h: 1920, t: 1, css: { '--x': '9vw', '--y': '15vh', '--size': '198px' } },
  // Diukur dari aplikasi YouTube: kotak "Semua perangkat" itu x 20-80%, y 35.5-64%. Judul dan muka harus muat di situ.
  'sampul-youtube': { scene: 'cover_yt', w: 2560, h: 1440, t: 1, css: { '--x': '21.5vw', '--y': '39.5vh', '--size': '212px' } },
};
for (const [name, j] of Object.entries(JOBS)) {
  if (only.length && !only.includes(name)) continue;
  const { browser, page } = await openDemo(new URL('.', import.meta.url).pathname.replace(/\/$/, ''), { w: j.w, h: j.h, q: `only=${j.scene}&ssaa=2`, warnings: true });
  await page.evaluate(([t, css]) => { window.render(t); const el = document.getElementById('logo'); if (css) { for (const k in css) el.style.setProperty(k, css[k]); el.style.visibility = 'visible'; } }, [j.t, j.css]);
  await page.screenshot({ path: `${dir}/${name}.png` }); await browser.close(); console.log(name);
}
closeServer(); process.exit(0);
