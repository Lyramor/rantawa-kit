// Alat bersama dua bagian naskah episode ini: ngomong, bunyi, dan titik mata.
export const LINES = await (await fetch('voice/lines.json')).json();
export const D = Math.PI / 180, len = (id) => LINES[id].dur;
export const eye = (a, dy = 0) => (t) => { const p = a.eyePoint(t); return [p[0], p[1] + dy, p[2]]; };
/** Ucapkan satu baris. Tanpa tokoh berarti suara dari luar layar. Mengembalikan detik selesai. */
export const line = (s, id, at, actor = null, fx = null) => {
  (s.lines ??= []).push({ id, at, fx });
  const { dur, env, visemes } = LINES[id];
  if (actor) actor.say(at, { dur, env, visemes });
  return at + dur;
};
export const sound = (s, name, at, gain = 1) => (s.sounds ??= []).push({ name, at, gain });
export const barefoot = (a) => a.group.traverse((n) => { if (n.isMesh && /^cloth_(7a5236|ink)$/.test(n.material.name)) n.visible = false; });
