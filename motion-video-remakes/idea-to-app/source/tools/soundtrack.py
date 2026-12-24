"""Builds audio/soundtrack.wav: voice takes warped to the film's word timing + fully synthesized effects."""
import os, sys, numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt, resample_poly, fftconvolve
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')
SR, DUR = 48000, 7.84; N = int(SR * DUR); rng = np.random.default_rng(7); L = np.zeros(N); R = np.zeros(N); T = np.arange(N) / SR
filt = lambda x, lo, hi, o=2: sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
low = lambda x, f, o=2: sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x); high = lambda x, f, o=2: sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def put(x, t, g=1., pan=0.):
    i = int(t * SR); x = x[:max(0, N - i)] * g; L[i:i + len(x)] += x * np.cos((pan + 1) * np.pi / 4) * 1.414; R[i:i + len(x)] += x * np.sin((pan + 1) * np.pi / 4) * 1.414
db = lambda v: 10 ** (v / 20)

# --- voice: variable-rate WSOLA through (take time -> film time) anchors
A = [[(.0, .115), (.02, .135), (.45, .545), (.48, .58), (.80, .85), (.84, .88)],
     [(0, .915), (.04, .96), (.165, 1.03), (.27, 1.155), (.36, 1.205), (.48, 1.34), (.68, 1.585), (.71, 1.61), (.92, 1.77)],
     [(0, 3.05), (.02, 3.07), (.21, 3.30), (.26, 3.365), (.30, 3.485), (.385, 3.60), (.46, 3.735), (.53, 3.83), (.665, 4.06), (.70, 4.095), (.74, 4.155), (.98, 4.52), (1.2, 4.7)],
     [(0, 5.36), (.135, 5.505), (.185, 5.60), (.29, 5.69), (.34, 5.755), (.42, 5.80), (.60, 6.12), (.76, 6.24)],
     [(.03, 6.17), (.05, 6.19), (.35, 6.63), (.375, 6.69), (.72, 7.05), (.86, 7.08), (.89, 7.095), (.915, 7.125), (.93, 7.195), (.995, 7.315), (1.025, 7.385), (1.25, 7.64), (1.37, 7.76)]]
def warp(x, sr, anc):
    src, dst = np.array(anc).T; hop, win, seek = int(.008 * sr), int(.032 * sr), int(.007 * sr); w = np.hanning(win); n = int((dst[-1] - dst[0]) * sr)
    out = np.zeros(n + 2 * win); nrm = out.copy(); x = np.concatenate([np.zeros(win), x, np.zeros(3 * win)]); prev = None
    for o in range(0, n, hop):
        c = int(np.interp(dst[0] + o / sr, dst, src) * sr) + win - win // 2
        if prev is not None:
            ref = x[prev + hop: prev + hop + win]; lo = max(0, c - seek); seg = x[lo: c + seek + win]
            if len(ref) == win and len(seg) > win: cc = np.correlate(seg, ref, 'valid') / np.sqrt(np.convolve(seg ** 2, np.ones(win), 'valid') + 1e-3); c = lo + int(cc.argmax())
        g = x[c:c + win]
        if len(g) < win: break
        out[o:o + win] += g * w; nrm[o:o + win] += w; prev = c
    return (out / np.maximum(nrm, .3))[win // 2:]
vo = np.zeros(N); gains = [1, .95, 1.05, 1.25, 1.1]
for i, a in enumerate(A):
    sr, x = wavfile.read(f'{HERE}/vo_{i}.wav'); y = resample_poly(warp(x / 32768, sr, a), SR, sr); k = int(a[0][1] * SR); y = y[:N - k]; f = 200; y[:f] *= np.linspace(0, 1, f); y[-900:] *= np.linspace(1, 0, 900); vo[k:k + len(y)] += y * gains[i]
vo = high(vo, 95); vo = vo + .35 * high(vo, 3200) + .15 * filt(vo, 140, 260)
env = np.sqrt(low(np.maximum(vo, 0) ** 2 + np.minimum(vo, 0) ** 2, 18, 1).clip(1e-9)); vo = vo * (np.maximum(env, .03) / .2) ** -.42; vo = np.tanh(vo * 1.55) * .62
# fader rides (dB) so consonants and word ends sit where they should
RIDE = [(0, 0), (.88, 0), (.90, -6), (.95, -2), (1.04, -2), (1.06, -13), (1.11, -10), (1.15, 0), (1.19, 0), (1.21, -7), (1.29, -7), (1.34, 0), (3.33, 0), (3.36, -13), (3.47, -11), (3.49, 1), (3.6, 1), (3.62, -4), (3.76, -4), (3.81, 0), (6.14, 0), (6.16, -8), (6.185, -6), (6.2, 0), (7.12, 0), (7.135, -6), (7.185, -6), (7.2, 4), (7.25, 4), (7.31, 8), (7.33, -3), (7.375, -3), (7.39, 4), (7.5, 5), (7.62, 4), (7.7, 2), (7.73, -40), (7.84, -40)]
vo *= db(np.interp(T, *np.array(RIDE).T))
ir = rng.standard_normal(int(.22 * SR)) * np.exp(-np.arange(int(.22 * SR)) / SR * 26); ir = filt(ir, 300, 5000); ir /= np.sqrt((ir ** 2).sum()); room = fftconvolve(vo, ir)[:N]
put(vo + .07 * room, 0)

# --- bed: D drone, high B/E shimmer lines, slow swell into the reveal
fade = np.interp(T, [0, .035, .07, 7.35, 7.7, 7.84], [0, 0, 1, 1, .35, 0])
lvl = np.interp(T, [0, 1.8, 2.2, 2.75, 3.1, 4.0, 4.6, 5.3, 6.4, 7.4, 7.84], [.9, 1, .9, 1, .85, 1, 1, .9, .9, .8, .5])
bed = sum(g * np.sin(2 * np.pi * f * T + p + .5 * np.sin(2 * np.pi * r * T)) for f, g, r, p in [(73.4, .034, .31, 0), (36.7, .017, .2, 1), (110, .010, .4, 2), (146.8, .010, .23, 1), (293.7, .0052, .37, 0), (330, .004, .27, 2)])
bed += low(filt(rng.standard_normal(N), 40, 420), 300) * .035 * (1 + .5 * np.sin(2 * np.pi * 6 * T))
for f, g in [(981, .0075), (987.8, .004), (1318.5, .0052), (659.3, .0045), (1975, .0016), (3136, .0013), (3296, .0009)]: bed += g * np.interp(T, [0, 1.8, 2.3, 2.8, 5, 7.84], [.3, .5, .9, 1.4, 1.2, .8]) * np.sin(2 * np.pi * f * T + .8 * np.sin(2 * np.pi * .7 * T))
put(bed * fade * lvl, 0); w = filt(rng.standard_normal(N), 200, 900) * .004 * fade; L += w; R -= w
# sub rumble that carries the close-up
sub = filt(rng.standard_normal(N), 28, 68, 3); sub /= np.sqrt((sub ** 2).mean()); sub = .6 * sub + .75 * np.sin(2 * np.pi * (38 * T + .9 * np.sin(2 * np.pi * 1.7 * T)))
put(sub * np.interp(T, [0, 4.15, 4.6, 4.9, 5.25, 5.7, 6.3, 6.9, 7.3, 7.7, 7.84], [0, 0, .1, .2, .165, .12, .095, .06, .05, .03, 0]), 0)
# --- drops: pitch falls from f0 to f1
def drop(f0, f1, d, tau): t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t / tau); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (d * .34)) * np.minimum(1, t / .002)
for t, a, b, d, tau, g in [(.055, 260, 62, .11, .018, .42), (.13, 420, 70, .14, .02, .5), (.25, 480, 45, .16, .022, .42), (.53, 210, 36, .1, .02, .22), (.592, 130, 45, .1, .02, .16), (6.195, 540, 58, .2, .022, .62), (7.096, 620, 60, .062, .013, .95)]: put(drop(a, b, d, tau), t, g)
# --- key clicks and the double mouse click
def tick(f, d, lo=2500): n = int(d * SR); e = np.exp(-np.arange(n) / SR / (d * .16)); return (filt(rng.standard_normal(n), lo, 15000) * .8 + .5 * np.sin(2 * np.pi * f * np.arange(n) / SR)) * e
for t, g in [(.995, .10), (1.03, .16), (1.055, .12), (1.11, .22), (1.142, .24), (1.16, .16), (1.208, .16), (1.24, .15), (1.275, .18), (1.36, .18), (1.418, .16), (1.505, .16), (1.555, .24), (1.64, .13), (1.71, .22), (1.79, .26)]: put(tick(rng.uniform(5200, 8200), .035), t, g * .8, rng.uniform(-.25, .25))
for t, g, f in [(2.612, .13, 2400), (2.632, .07, 1300), (2.69, .11, 2700), (2.71, .06, 900)]: put(tick(f, .045, 900), t, g, .12)
# --- air: arrival gust, spin whoosh, tiny sweep on each logo change
def air(t0, t1, pk, g, f0, f1):
    n = int((t1 - t0) * SR); t = np.linspace(0, 1, n); x = rng.standard_normal(n); k = 12; o = np.zeros(n)
    for i in range(k): c = f0 * (f1 / f0) ** (i / (k - 1)); o += filt(x, c * .8, min(c * 1.25, 20000), 1) * np.exp(-((t - i / (k - 1)) / .2) ** 2)
    return o * np.interp(t, [0, pk, 1], [0, 1, 0]) ** 1.6 * g
for a, b, p, g, f0, f1, pan in [(2.05, 2.3, .3, .02, 5000, 1500, 0), (3.02, 3.5, .35, .05, 900, 6000, -.2), (3.88, 4.95, .42, .07, 700, 9000, .15), (5.27, 5.6, .3, .05, 4000, 900, 0), (6.08, 6.4, .3, .05, 900, 5000, -.2), (6.97, 7.3, .35, .05, 5000, 900, .2)]: put(air(a, b, p, g, f0, f1), a, 1, pan)
m = np.stack([L, R], 1); k = int(.028 * SR); m[:k] = 0; m[-int(.04 * SR):] *= np.linspace(1, 0, int(.04 * SR))[:, None]; m = np.tanh(m * 1.12) ; m *= .97 / np.abs(m).max()
wavfile.write(f'{HERE}/soundtrack.wav', SR, (m * 32767).astype(np.int16))
ref = [int(v) for v in "-120 -16 -11 -10 -10 -9 -12 -12 -12 -13 -13 -20 -11 -11 -12 -13 -17 -25 -22 -12 -15 -23 -23 -13 -18 -21 -23 -10 -11 -13 -11 -18 -17 -19 -21 -24 -26 -27 -27 -29 -28 -28 -27 -27 -31 -30 -30 -28 -24 -25 -26 -28 -27 -29 -30 -28 -30 -30 -28 -30 -29 -19 -12 -12 -10 -11 -23 -25 -21 -21 -13 -15 -25 -25 -24 -23 -19 -12 -12 -12 -12 -20 -21 -13 -12 -13 -14 -14 -15 -17 -18 -20 -20 -15 -16 -17 -15 -17 -17 -12 -11 -12 -17 -15 -12 -18 -15 -12 -9 -9 -17 -16 -12 -13 -19 -19 -13 -12 -13 -14 -14 -15 -17 -21 -8 -10 -13 -13 -13 -10 -11 -13 -15 -20 -11 -10 -10 -11 -12 -14 -16 -23 -11 -23 -11 -10 -12 -19 -11 -13 -15 -16 -21 -24 -28 -24 -26".split()]
x = m.mean(1); me = [int(round(20 * np.log10(np.sqrt((x[int(i * .05 * SR):int((i + 1) * .05 * SR)] ** 2).mean()) + 1e-6))) for i in range(len(ref))]
print('loudness diff per 50ms (mine - measured):'); print(' '.join(f'{a - b:+d}' for a, b in zip(me, ref))); print('mean abs', np.mean(np.abs(np.array(me[1:]) - ref[1:])).round(2))
