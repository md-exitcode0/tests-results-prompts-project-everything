#!/usr/bin/env node
// Procedural soundtrack: sub drone, evolving pads, rising arpeggio, endless Shepard riser, transition whooshes and booms,
// keyboard clicks synced to the typing on the laptop, rain that muffles indoors and opens up outside. Loops seamlessly.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
await import('./src/timeline.js');
const ROOT = path.dirname(fileURLToPath(import.meta.url)), DUR = globalThis.TL.DUR, SR = 48000, N = DUR * SR;
const L = new Float32Array(N), R = new Float32Array(N), SL = new Float32Array(N), SRr = new Float32Array(N);
let seed = 20240607; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const mtof = m => 440 * 2 ** ((m - 69) / 12), TAU = Math.PI * 2;
const put = (i, l, r, send = 0) => { i = ((Math.floor(i) % N) + N) % N; L[i] += l; R[i] += r; SL[i] += l * send; SRr[i] += r * send; };

// pads
const CH = [[0, [38, 45, 50, 53, 57]], [10, [34, 41, 46, 50, 53]], [20, [41, 48, 53, 57, 60]], [28, [43, 50, 55, 58, 62]], [37, [34, 41, 46, 50, 57]], [43, [36, 43, 48, 55, 62]], [49.5, [38, 45, 50, 57, 62, 66]]];
const env = (k, t) => { const a = CH[k][0], b = k + 1 < CH.length ? CH[k + 1][0] : DUR; let m = 0;
  for (const sh of [-DUR, 0, DUR]) { const u = t + sh; m = Math.max(m, sm(a - 0.9, a + 0.9, u) * (1 - sm(b - 0.9, b + 0.9, u))); } return m; };
const voices = [];
CH.forEach(([, notes], k) => notes.forEach((n, j) => voices.push({ k, f: mtof(n), p1: rnd(), p2: rnd(), a: 0, b: 0, a2: 0, b2: 0, pan: (j % 2 ? 1 : -1) * 0.3 })));
for (let i = 0; i < N; i++) {
  const t = i / SR, cut = 350 + 3600 * sm(0, DUR * 0.92, t) ** 1.4, al = 1 - Math.exp(-TAU * cut / SR);
  let l = 0, r = 0;
  for (const v of voices) {
    const e = env(v.k, t); if (e < 1e-4) continue;
    v.p1 = (v.p1 + v.f * 1.0013 / SR) % 1; v.p2 = (v.p2 + v.f * 0.9988 / SR) % 1;
    const x = (v.p1 * 2 - 1) + (v.p2 * 2 - 1); v.a += al * (x - v.a); v.b += al * (v.a - v.b);
    const s = v.b * e * 0.026; l += s * (1 - v.pan); r += s * (1 + v.pan);
  }
  put(i, l, r, 0.5);
}
// sub drone (integer number of cycles so the loop is seamless)
const f0 = Math.round(36.71 * DUR) / DUR;
for (let i = 0; i < N; i++) { const t = i / SR, g = (0.2 + 0.1 * Math.sin(TAU * t / DUR * 2)) * (0.6 + 0.4 * sm(0, 6, t) * (1 - sm(54, 58, t) * 0.6));
  const s = (Math.sin(TAU * f0 * t) + 0.35 * Math.sin(TAU * f0 * 2 * t + 0.5)) * g; put(i, s, s, 0.05); }
// rising arpeggio
{ const step = 60 / 116 / 4; let k = 0;
  for (let t = 4; t < 55; t += step, k++) {
    let ci = 0; CH.forEach((c, j) => { if (t >= c[0]) ci = j; });
    const notes = CH[ci][1], pat = [0, 2, 4, 2, 3, 1, 4, 3], oct = 12 + 12 * (t > 20) + 12 * (t > 40);
    const f = mtof(notes[pat[k % 8] % notes.length] + oct), amp = 0.085 * sm(4, 18, t) * (1 - sm(52, 56, t)), pan = k % 2 ? 0.5 : -0.5, i0 = t * SR;
    for (let j = 0; j < 0.6 * SR; j++) { const ts = j / SR, e = Math.exp(-ts * 8.5);
      const s = (Math.sin(TAU * f * ts) + 0.4 * Math.sin(TAU * 2 * f * ts) * Math.exp(-ts * 12) + 0.15 * Math.sin(TAU * 3 * f * ts)) * e * amp;
      put(i0 + j, s * (1 - pan), s * (1 + pan), 0.45); }
  } }
// shepard riser: 16 octaves per loop so it wraps cleanly
{ const ph = new Float32Array(8);
  for (let i = 0; i < N; i++) { const t = i / SR; let s = 0;
    for (let k = 0; k < 8; k++) { const pos = (k + 16 * t / DUR) % 8, f = 55 * 2 ** pos, a = Math.exp(-0.5 * ((pos - 4) / 1.5) ** 2);
      ph[k] = (ph[k] + f / SR) % 1; s += Math.sin(TAU * ph[k]) * a; }
    s *= 0.03 * (0.4 + 0.6 * sm(0, 40, t)) * (1 - 0.5 * sm(54, 58, t)); put(i, s, s * 0.97, 0.3); } }
// whooshes + booms at the big reveals
const whoosh = (te, dur, amp) => { let lo = 0, bd = 0;
  for (let j = 0; j < dur * SR; j++) { const p = j / (dur * SR), c = 220 * 2 ** (5 * p), f = 2 * Math.sin(Math.PI * c / SR), e = Math.sin(Math.PI * p) ** 2;
    const nz = rnd() * 2 - 1, hi = nz - lo - 0.25 * bd; bd += f * hi; lo += f * bd; const s = bd * e * amp, pan = Math.sin(p * 3 + te);
    put(te * SR + j, s * (1 - pan * 0.5), s * (1 + pan * 0.5), 0.35); } };
[[6.4, 2.2, 0.07], [9.9, 2.0, 0.07], [16.3, 2.6, 0.09], [19.6, 2.4, 0.1], [25.4, 2.6, 0.08], [36.7, 2.4, 0.07], [41.8, 2.6, 0.09], [49.3, 3.0, 0.11], [52.2, 3.4, 0.12]].forEach(a => whoosh(...a));
[[20.2, 0.5], [28.2, 0.4], [40.1, 0.45], [46.6, 0.5], [52.6, 0.6]].forEach(([te, a]) => { for (let j = 0; j < 3 * SR; j++) { const ts = j / SR;
  const s = Math.sin(TAU * (28 + 40 * Math.exp(-ts * 3)) * ts) * Math.exp(-ts * 1.5) * a + (ts < 0.04 ? (rnd() * 2 - 1) * (1 - ts / 0.04) * 0.12 : 0); put(te * SR + j, s, s, 0.2); } });
// rain
{ let y1 = 0, y2 = 0, lp = 0, lp2 = 0;
  for (let i = 0; i < N; i++) { const t = i / SR;
    const amp = (0.03 * sm(27, 31, t) + 0.035 * sm(38.5, 41, t)) * (1 - sm(47, 51, t)), out = sm(38.5, 41, t);
    if (amp < 1e-5) continue;
    const a = 0.1 + 0.6 * out; const n1 = rnd() * 2 - 1, n2 = rnd() * 2 - 1;
    lp += 0.35 * (n1 - lp); lp2 += 0.35 * (n2 - lp2); y1 += a * ((n1 - lp) - y1); y2 += a * ((n2 - lp2) - y2);
    put(i, y1 * amp * 4, y2 * amp * 4, 0.15);
    if (rnd() < 0.0006 + 0.001 * out) { const g = rnd() * 0.06 * (0.3 + out); for (let j = 0; j < 90; j++) put(i + j, g * Math.sin(j * 0.5) * (1 - j / 90), g * Math.sin(j * 0.5) * (1 - j / 90), 0.2); } } }
// keys while the prompt types, chimes as the checklist fills
for (let t = 27.4; t < 30.4; t += 1 / 34 + (rnd() - 0.5) * 0.012) { const g = 0.05 + rnd() * 0.04, i0 = t * SR;
  for (let j = 0; j < 400; j++) { const e = Math.exp(-j / 70); put(i0 + j, (rnd() * 2 - 1) * g * e + Math.sin(j * 0.13) * g * 0.6 * e, (rnd() * 2 - 1) * g * e + Math.sin(j * 0.13) * g * 0.6 * e, 0.1); } }
[74, 77, 81, 84, 86, 89].forEach((m, i) => { const te = 31.0 + i * 0.55, f = mtof(m);
  for (let j = 0; j < 1.6 * SR; j++) { const ts = j / SR, s = (Math.sin(TAU * f * ts) + 0.3 * Math.sin(TAU * f * 2.01 * ts)) * Math.exp(-ts * 3.2) * 0.05; put(te * SR + j, s, s, 0.55); } });
// shimmer swell into the Earth shot
for (const [m, a] of [[86, 1], [93, 0.8], [90, 0.6], [98, 0.4]]) { const f = mtof(m);
  for (let i = 51 * SR; i < N; i++) { const t = i / SR, s = Math.sin(TAU * f * t) * 0.012 * a * sm(51, 55.5, t) * (1 - sm(56, 58, t)) * (0.7 + 0.3 * Math.sin(t * 5 + m)); put(i, s, s, 0.6); } }

// reverb (circular, so tails wrap around the loop)
function reverb(src, off) {
  const cd = [1557, 1617, 1491, 1422, 1277, 1356].map(d => Math.round(d * 48 / 44.1) + off), ad = [556, 441, 341, 225].map(d => d + off);
  const cb = cd.map(d => new Float32Array(d)), ab = ad.map(d => new Float32Array(d)), ci = cd.map(() => 0), ai = ad.map(() => 0), cs = cd.map(() => 0);
  const out = new Float32Array(N);
  for (let i = 0; i < 2 * N; i++) {
    const x = src[i % N] * 0.03; let y = 0;
    for (let k = 0; k < cd.length; k++) { const v = cb[k][ci[k]]; cs[k] = v * 0.72 + cs[k] * 0.28; cb[k][ci[k]] = x + cs[k] * 0.88; ci[k] = (ci[k] + 1) % cd[k]; y += v; }
    for (let k = 0; k < ad.length; k++) { const v = ab[k][ai[k]]; ab[k][ai[k]] = y + v * 0.5; ai[k] = (ai[k] + 1) % ad[k]; y = v - y * 0.5; }
    if (i >= N) out[i - N] = y;
  }
  return out;
}
const wl = reverb(SL, 0), wr = reverb(SRr, 23);
let peak = 0; const oL = new Float32Array(N), oR = new Float32Array(N);
for (let i = 0; i < N; i++) { oL[i] = L[i] + wl[i] * 5.5; oR[i] = R[i] + wr[i] * 5.5; peak = Math.max(peak, Math.abs(oL[i]), Math.abs(oR[i])); }
const g = 0.9 / peak, buf = Buffer.alloc(44 + N * 4);
buf.write('RIFF', 0); buf.writeUInt32LE(36 + N * 4, 4); buf.write('WAVEfmt ', 8); buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22);
buf.writeUInt32LE(SR, 24); buf.writeUInt32LE(SR * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(N * 4, 40);
const sat = x => Math.tanh(x * 1.25) / Math.tanh(1.25);
for (let i = 0; i < N; i++) {
  buf.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(sat(oL[i] * g) * 32767 + (rnd() - rnd())))), 44 + i * 4);
  buf.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(sat(oR[i] * g) * 32767 + (rnd() - rnd())))), 46 + i * 4);
}
fs.mkdirSync(path.join(ROOT, 'out'), { recursive: true });
fs.writeFileSync(path.join(ROOT, 'out', 'soundtrack.wav'), buf);
console.log(`soundtrack.wav written (${DUR}s, peak ${peak.toFixed(3)})`);
