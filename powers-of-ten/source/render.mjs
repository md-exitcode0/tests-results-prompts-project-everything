#!/usr/bin/env node
// Offline renderer: drives headless Chrome (GPU, WebGL2) frame by frame over the DevTools protocol, then encodes with ffmpeg.
//   node render.mjs --stills 0,12,30 --spp 4 --w 540 --h 675      quick still frames -> out/stills/
//   node render.mjs                                               full video -> out/powers-of-ten.mp4 (resumable)
// options: --w 1080 --h 1350 --fps 60 --spp 16 --from N --to N --hud 0 --crf 17 --png
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf('--' + k); if (i < 0) return d; const v = argv[i + 1]; return v && !v.startsWith('--') ? v : true; };
const W = +arg('w', 1080), H = +arg('h', 1350), FPS = +arg('fps', 60), SPP = +arg('spp', 16), CRF = +arg('crf', 17);
const STILLS = arg('stills', null), HUD = arg('hud', '1'), PNG = !!arg('png', false);
await import('./src/timeline.js');
const DUR = globalThis.TL.DUR, TOTAL = Math.round(DUR * FPS);
const FROM = +arg('from', 0), TO = +arg('to', TOTAL - 1);
const OUT = path.join(ROOT, 'out'); fs.mkdirSync(OUT, { recursive: true });
const profile = path.join(OUT, '.chrome-profile'); fs.mkdirSync(profile, { recursive: true });

const chrome = spawn(process.env.CHROME || 'google-chrome', [
  '--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--use-angle=vulkan', '--enable-features=Vulkan',
  '--ignore-gpu-blocklist', '--enable-gpu', '--allow-file-access-from-files', '--no-first-run', '--no-default-browser-check',
  '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-gpu-watchdog', `--window-size=${W},${H}`, 'about:blank',
], { stdio: ['ignore', 'ignore', 'pipe'] });
const wsUrl = await new Promise((res, rej) => {
  let buf = ''; chrome.stderr.on('data', d => { buf += d; const m = buf.match(/DevTools listening on (ws:\/\/\S+)/); if (m) res(m[1]); });
  chrome.on('exit', c => rej(new Error('chrome exited ' + c))); setTimeout(() => rej(new Error('chrome start timeout')), 30000);
});
const ws = new WebSocket(wsUrl); await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
let nid = 0; const pend = new Map(), handlers = [];
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id) { const p = pend.get(m.id); if (p) { pend.delete(m.id); m.error ? p.rej(new Error(JSON.stringify(m.error))) : p.res(m.result); } } else handlers.forEach(h => h(m));
};
const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const id = ++nid; pend.set(id, { res, rej }); ws.send(JSON.stringify({ id, method, params, sessionId })); });
const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
const S = (m, p) => send(m, p, sessionId);
handlers.push(m => {
  if (m.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(m.params.type)) console.log('[page]', m.params.args.map(a => a.value ?? a.description).join(' '));
  if (m.method === 'Runtime.exceptionThrown') console.log('[page exception]', m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
});
await S('Runtime.enable'); await S('Page.enable');
await S('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
const ev = async expr => {
  const r = await S('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};
const done = code => { try { chrome.kill(); } catch {} process.exit(code); };

await S('Page.navigate', { url: pathToFileURL(path.join(ROOT, 'index.html')).href + `?render=1&w=${W}&h=${H}&hud=${HUD}` });
for (let i = 0; ; i++) {
  const st = await ev('window.__error || (window.__ready ? "ok" : "")').catch(() => '');
  if (st === 'ok') break;
  if (st) { console.error('page failed to start:\n' + st); done(1); }
  if (i > 240) { console.error('timed out waiting for shaders to compile'); done(1); }
  await new Promise(r => setTimeout(r, 500));
}
console.log(`GPU: ${await ev(`(()=>{const g=document.createElement('canvas').getContext('webgl2');return g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL)})()`)}`);
const grab = async (t, type) => Buffer.from((await ev(`__frame(${t},${SPP},${FPS},'${type}')`)).split(',')[1], 'base64');

if (STILLS) {
  const dir = path.join(OUT, 'stills'); fs.mkdirSync(dir, { recursive: true });
  for (const t of String(STILLS).split(',').map(Number)) {
    const t0 = Date.now(), buf = await grab(t, 'image/png');
    fs.writeFileSync(path.join(dir, `s_${t.toFixed(2).padStart(6, '0')}.png`), buf);
    console.log(`t=${t}s  ${Date.now() - t0} ms  (${SPP} spp, ${W}x${H})`);
  }
  done(0);
}

const ext = PNG ? 'png' : 'jpg', fdir = path.join(OUT, `frames-${W}x${H}-${FPS}fps-${SPP}spp`); fs.mkdirSync(fdir, { recursive: true });
const t00 = Date.now(); let rendered = 0;
for (let i = FROM; i <= TO; i++) {
  const f = path.join(fdir, `f${String(i).padStart(5, '0')}.${ext}`);
  if (fs.existsSync(f)) continue;
  const buf = await grab(i / FPS, PNG ? 'image/png' : 'image/jpeg');
  fs.writeFileSync(f + '.tmp', buf); fs.renameSync(f + '.tmp', f); rendered++;
  if (rendered % 30 === 0) {
    const per = (Date.now() - t00) / rendered / 1000, left = (TO - i) * per;
    console.log(`frame ${i}/${TOTAL - 1}  ${per.toFixed(2)} s/frame  eta ${Math.floor(left / 60)}m${String(Math.round(left % 60)).padStart(2, '0')}s`);
  }
}
if (FROM === 0 && TO === TOTAL - 1) {
  const wav = path.join(OUT, 'soundtrack.wav');
  if (!fs.existsSync(wav)) spawnSync('node', [path.join(ROOT, 'audio.mjs')], { stdio: 'inherit' });
  const mp4 = path.join(OUT, 'powers-of-ten.mp4');
  const r = spawnSync(process.env.FFMPEG || 'ffmpeg', ['-y', '-framerate', String(FPS), '-i', path.join(fdir, `f%05d.${ext}`), '-i', wav,
    '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', String(CRF),
    '-maxrate', '24M', '-bufsize', '48M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-c:a', 'aac', '-b:a', '320k', '-shortest', '-movflags', '+faststart', mp4], { stdio: 'inherit' });
  console.log(r.status === 0 ? `done: ${mp4}` : 'ffmpeg failed');
}
done(0);
