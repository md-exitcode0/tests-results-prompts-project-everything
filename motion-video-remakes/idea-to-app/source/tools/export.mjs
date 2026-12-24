// node tools/export.mjs [out.mp4] [workers] [samples] -> renders every frame, 1080p60 H.264 + AAC
import { open } from './cdp.mjs'; import { spawn, spawnSync } from 'child_process'; import { mkdtempSync, rmSync, writeFileSync } from 'fs'; import { tmpdir } from 'os'; import { join } from 'path';
const [out = 'idea-to-app.mp4', W = 4, S = 8] = process.argv.slice(2), N = 470, dir = mkdtempSync(join(tmpdir(), 'export-')), per = Math.ceil(N / W), parts = [], t0 = Date.now();
await Promise.all(Array.from({ length: +W }, async (_, w) => {
  const a = w * per, b = Math.min(N, a + per), f = join(dir, `p${w}.mp4`); parts[w] = f; const p = await open();
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', '60', '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '13', '-threads', '4', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', f], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let k = a; k < b; k++) { const d = await p.ev(`(async()=>{film.render(${k}/60+.008,${S});const b=await new Promise(r=>film.canvas.toBlob(r,'image/jpeg',.97)),u=new Uint8Array(await b.arrayBuffer());let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(0,u.subarray(i,i+32768));return btoa(s)})()`); if (!ff.stdin.write(Buffer.from(d, 'base64'))) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); const c = await new Promise(r => ff.on('close', r)); if (p.logs.length) console.log(p.logs.slice(0, 5).join('\n')); await p.close(); if (c) throw new Error('ffmpeg failed on part ' + w);
}));
writeFileSync(join(dir, 'l.txt'), parts.map(f => `file '${f}'`).join('\n'));
const r = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', join(dir, 'l.txt'), '-i', new URL('../audio/soundtrack.wav', import.meta.url).pathname, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out], { stdio: 'inherit' });
rmSync(dir, { recursive: true, force: true }); console.log(r.status ? 'mux failed' : `wrote ${out} in ${((Date.now() - t0) / 1000).toFixed(1)}s`); process.exit(r.status);
