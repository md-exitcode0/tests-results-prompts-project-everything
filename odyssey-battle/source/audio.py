"""Original score and sound effects, synthesised from nothing.  Run inside Blender (for numpy):
   blender -b --factory-startup --python audio.py
"""
import os
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np

import scenes
from core import h1

SR = 48000
DUR = scenes.DUR
N = int(DUR * SR)
rng = np.random.default_rng(11)

bus = {k: np.zeros((N, 2)) for k in ("music", "fx", "send")}


def put(name, sig, t, gain=1.0, pan=0.0, rev=0.18):
    """Add a mono or stereo signal at time t; the film loops, so tails wrap round."""
    sig = np.asarray(sig, float)
    if sig.ndim == 1:
        a = (np.clip(pan, -1, 1) + 1) * np.pi / 4
        sig = np.stack([sig * np.cos(a), sig * np.sin(a)], 1) * 1.414
    i = int(round(t * SR))
    idx = (np.arange(len(sig)) + i) % N
    np.add.at(bus[name], idx, sig * gain)
    if rev:
        np.add.at(bus["send"], idx, sig * gain * rev)


def tvec(d):
    return np.arange(int(d * SR)) / SR


def env(d, a=.01, r=.1, curve=1.0):
    n = int(d * SR)
    e = np.ones(n)
    na, nr = min(int(a * SR), n), min(int(r * SR), n)
    if na:
        e[:na] = np.linspace(0, 1, na) ** curve
    if nr:
        e[n - nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


def points(d, pts):
    """Piecewise linear envelope from (time, value) pairs."""
    x, y = zip(*pts)
    return np.interp(tvec(d), x, y)


def band(sig, lo=20, hi=20000, soft=.3):
    n = len(sig)
    m = 1 << int(np.ceil(np.log2(n + SR // 4)))
    S = np.fft.rfft(sig, m)
    f = np.fft.rfftfreq(m, 1 / SR)
    g = 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(S * g, m)[:n]


def noise(d):
    return rng.standard_normal(int(d * SR))


def norm(s):
    return s / (np.max(np.abs(s)) + 1e-9)


def nb(d, lo, hi):
    return norm(band(noise(d), lo, hi))


def sweep(d, f0, f1, width=.6, shape=None):
    """Noise through a moving band: whooshes."""
    n = int(d * SR)
    out = np.zeros(n)
    hop, win = 1024, 4096
    w = np.hanning(win)
    src = noise(d + win / SR * 2)
    f = np.fft.rfftfreq(win, 1 / SR) + 1
    for i in range(-win // 2, n, hop):
        u = np.clip((i + win / 2) / n, 0, 1)
        fc = f0 * (f1 / f0) ** (shape(u) if shape else u)
        g = np.exp(-(np.log(f / fc) / width) ** 2)
        seg = np.fft.irfft(np.fft.rfft(src[i + win // 2:i + win // 2 + win] * w) * g)
        a, b = max(i, 0), min(i + win, n)
        out[a:b] += seg[a - i:b - i]
    return norm(out)


def midi(m):
    return 440 * 2 ** ((m - 69) / 12)


def phase(freq, d):
    f = np.broadcast_to(np.asarray(freq, float), (int(d * SR),))
    return 2 * np.pi * np.cumsum(f) / SR


def additive(freq, d, harm=14, tilt=1.1, cut=4000, vib=0.0, vibrate=5.2):
    t = tvec(d)
    f = freq * (1 + vib * np.sin(2 * np.pi * vibrate * t + rng.random() * 6) * np.clip(t * 2 - .3, 0, 1))
    p = phase(f, d)
    s = np.zeros(len(t))
    base = float(np.mean(f))
    for k in range(1, harm + 1):
        if base * k > SR * .45:
            break
        s += np.sin(p * k + rng.random() * 6) / k ** tilt / (1 + (base * k / cut) ** 4)
    return s


# ---------------------------------------------------------------- instruments
def lyre(note, d=2.2, bright=.55):
    f = midi(note)
    L = int(SR / f)
    exc = rng.uniform(-1, 1, L)
    exc = exc - exc.mean()
    k = np.ones(int(2 + (1 - bright) * 12))
    exc = np.convolve(exc, k / len(k), "same")
    n = int(d * SR)
    y = np.zeros(n + L + 1)
    y[:L] = exc
    decay = .001 ** (1 / (f * d * 1.15))
    prev_last = 0.0
    for s in range(L, n, L):
        block = y[s - L:s]
        shifted = np.concatenate([[prev_last], block[:-1]])
        prev_last = block[-1]
        y[s:s + L] = decay * (.52 * block + .48 * shifted)
    y = y[:n]
    body = np.sin(2 * np.pi * f * tvec(d)) * np.exp(-tvec(d) * 5)
    return norm(y + body * .25) * env(d, .002, .3)


def pluck(note, t, gain=.22, pan=0.0, d=2.4, rev=.35):
    put("music", lyre(note, d), t, gain, pan, rev)


def drone(notes, d, a=2.0, r=2.0, cut=700):
    s = np.zeros((int(d * SR), 2))
    for n in notes:
        for side in (0, 1):
            for det in (-.07, .06):
                s[:, side] += additive(midi(n + det * (1 if side else -1)), d, 12, 1.15, cut)
    return norm(s) * env(d, a, r)[:, None]


def brass(notes, d, a=.12, r=.4, cut=1900):
    t = tvec(d)
    s = np.zeros((len(t), 2))
    for n in notes:
        for side in (0, 1):
            x = additive(midi(n + (.09 if side else -.08)), d, 22, .95, cut, .006)
            s[:, side] += x
    bright = np.clip(t / (a * 2.5), 0, 1)
    low = np.stack([band(s[:, 0], 30, 600), band(s[:, 1], 30, 600)], 1)
    s = low + (s - low) * bright[:, None]
    return norm(s) * (env(d, a, r) * (1 - .25 * np.clip((t - a) / d, 0, 1)))[:, None]


def choir(notes, d, a=.8, r=1.2):
    s = np.zeros((int(d * SR), 2))
    for n in notes:
        for side in (0, 1):
            for det in (-.13, .02, .12):
                s[:, side] += additive(midi(n + det + (.05 if side else -.05)), d, 30, 1.0, 5200, .011, 4.6 + rng.random())
    for side in (0, 1):
        x = s[:, side]
        s[:, side] = band(x, 600, 950) * 1.0 + band(x, 1000, 1350) * .8 + band(x, 2500, 3200) * .35 + band(x, 150, 420) * .45
        s[:, side] += nb(d, 900, 3500) * np.max(np.abs(s[:, side])) * .025
    return norm(s) * env(d, a, r)[:, None]


def aulos(note, d, a=.07, r=.15, slide=0.0):
    t = tvec(d)
    f = midi(note - slide * np.exp(-t * 14)) * (1 + .009 * np.sin(2 * np.pi * 5.4 * t) * np.clip(t * 3 - .5, 0, 1))
    p = phase(f, d)
    s = np.sin(p) + .34 * np.sin(2 * p) + .42 * np.sin(3 * p) + .12 * np.sin(5 * p)
    s += nb(d, midi(note) * 1.5, midi(note) * 5) * .22
    return norm(s) * env(d, a, r)


def taiko(power=1.0, pitch=58.0, d=.9):
    t = tvec(d)
    f = pitch * (1 + 1.1 * np.exp(-t * 28))
    s = np.sin(phase(f, d)) * np.exp(-t * 6.0)
    s += nb(d, 60, 900) * np.exp(-t * 26) * .55
    s += nb(d, 1500, 6000) * np.exp(-t * 110) * .30
    return np.tanh(s * 1.5) * power


def frame_drum(d=.35):
    t = tvec(d)
    return np.sin(phase(165 * (1 + .4 * np.exp(-t * 40)), d)) * np.exp(-t * 16) * .8 + nb(d, 300, 2500) * np.exp(-t * 30) * .55


def shaker(d=.1):
    t = tvec(d)
    return nb(d, 5000, 12000) * np.exp(-t * 55) * np.clip(t * 200, 0, 1)


def clang(size=1.0):
    d = 1.1
    t = tvec(d)
    base = (430 + 380 * rng.random()) / size
    s = np.zeros(len(t))
    for k, (m, dec) in enumerate(((1, 7), (2.76, 9), (5.40, 13), (8.93, 19), (11.3, 25), (1.51, 11))):
        s += np.sin(2 * np.pi * base * m * (1 + .004 * rng.standard_normal()) * t + rng.random() * 6) * np.exp(-t * dec) / (1 + k * .3)
    s += nb(d, 2500, 11000) * np.exp(-t * 60) * 2.2
    return norm(s)


def thud(d=.45):
    t = tvec(d)
    return norm(np.sin(phase(80 * (1 + .8 * np.exp(-t * 30)), d)) * np.exp(-t * 14) + nb(d, 80, 600) * np.exp(-t * 18) * .8)


def boom(d=3.0, pitch=38.0):
    t = tvec(d)
    s = np.sin(phase(pitch * (1 + 1.3 * np.exp(-t * 9)), d)) * np.exp(-t * 1.7)
    s += nb(d, 25, 220) * np.exp(-t * 2.6) * .8 + nb(d, 300, 3000) * np.exp(-t * 14) * .5
    return np.tanh(norm(s) * 1.8)


def whoosh(d=.7, f0=300, f1=3500, peak=.65):
    t = tvec(d) / d
    e = np.where(t < peak, (t / peak) ** 2.2, np.clip((1 - t) / (1 - peak), 0, 1) ** 1.6)
    return sweep(d, f0, f1, .55) * e


def crowd(d, lo=250, hi=1700, voices=36):
    """A distant roar of men."""
    t = tvec(d)
    s = np.zeros(len(t))
    for i in range(voices):
        f = 95 + 150 * rng.random()
        wob = 1 + .06 * np.sin(2 * np.pi * (.5 + rng.random() * 2) * t + rng.random() * 6)
        p = phase(f * wob, d)
        v = sum(np.sin(p * k) / k ** .7 for k in range(1, 9))
        gate = np.clip(np.sin(2 * np.pi * (.35 + .6 * rng.random()) * t + rng.random() * 6), 0, 1) ** 2
        s += v * gate
    s = band(s, 380, 1000) + band(s, 1100, 1900) * .6
    return norm(s + nb(d, lo, hi) * np.std(s) * 1.4)


def voice(d, f0, f1, rough=.18, formants=((420, 620, 1.0), (850, 1150, .7), (2200, 3000, .18))):
    t = tvec(d)
    jitter = band(noise(d), 8, 45)
    jitter /= np.std(jitter) + 1e-9
    f = f0 * (f1 / f0) ** (t / d) * (1 + rough * .35 * jitter)
    p = phase(np.maximum(f, 20), d)
    s = sum(np.sin(p * k) / k ** .62 for k in range(1, 40))
    s *= 1 + rough * 2 * np.sin(p * .5)
    s += noise(d) * np.std(s) * (rough * 2.2)
    out = sum(band(s, lo, hi) * g for lo, hi, g in formants) + band(s, 40, 200) * .5
    return np.tanh(norm(out) * 2.4)


def bell(note, d=2.6):
    t = tvec(d)
    f = midi(note)
    s = sum(np.sin(2 * np.pi * f * m * t) * np.exp(-t * dec) * g for m, g, dec in ((1, 1, 1.6), (2.0, .45, 2.4), (3.01, .30, 3.5), (4.17, .2, 5), (6.8, .1, 8)))
    return norm(s) * env(d, .002, .4)


def twang():
    s = lyre(38, 1.4, .95) * .9
    s[:int(.2 * SR)] += lyre(50, .2, 1.0) * .6
    t = tvec(1.4)
    s += nb(1.4, 1500, 8000) * np.exp(-t * 45) * .8 + np.sin(phase(73 * (1 + .25 * np.exp(-t * 20) * np.sin(t * 190)), 1.4)) * np.exp(-t * 6) * .6
    return norm(s)


def creak(d, f0=55, f1=130):
    t = tvec(d)
    p = phase(f0 * (f1 / f0) ** (t / d) * (1 + .25 * band(noise(d), 2, 14) / (np.std(band(noise(d), 2, 14)) + 1e-9) * .4), d)
    clicks = np.clip(np.sin(p), 0, 1) ** 28
    s = band(clicks, 350, 2600) + band(clicks, 90, 300) * .5
    return norm(s) * env(d, .08, .12)


def crackle(d, rate=55):
    s = np.zeros(int(d * SR))
    for _ in range(int(d * rate)):
        i = rng.integers(0, len(s) - 600)
        L = int(rng.integers(40, 500))
        s[i:i + L] += rng.standard_normal(L) * np.exp(-np.arange(L) / (L * .22)) * rng.random() ** 3
    return norm(band(s, 900, 9000))


def stereo_noise(d, lo, hi):
    return np.stack([nb(d, lo, hi), nb(d, lo, hi)], 1)


# ---------------------------------------------------------------- helpers tied to the picture
def pan_at(cam, x, z=0.0):
    half = cam[2] * 8 / 9
    s = 20 / (20 + z)
    u = (x - cam[0]) * s / half
    return float(np.clip(u * .75, -.9, .9)), float(np.clip(1.25 - .5 * max(abs(u) - .6, 0), .18, 1.0))


def beats(a, b, bpm, pattern, t0=None):
    step = 60 / bpm / 4
    t0 = a if t0 is None else t0
    i = 0
    while t0 + i * step < b - .01:
        t = t0 + i * step
        if t >= a - .001:
            for hit in pattern.get(i % 16, ()):
                yield t, hit
        i += 1


def drums(a, b, bpm, pattern, gain=1.0, t0=None):
    for t, (kind, v) in beats(a, b, bpm, pattern, t0):
        v *= gain * (.9 + .2 * rng.random())
        if kind == "T":
            put("music", taiko(1.0, 55), t, v * .50, -.08, .16)
        elif kind == "t":
            put("music", taiko(1.0, 86, .5), t, v * .30, .22, .16)
        elif kind == "f":
            put("music", frame_drum(), t, v * .17, -.3, .2)
        elif kind == "s":
            put("music", shaker(), t, v * .065, .4, .1)


WAR = {0: [("T", 1.0)], 3: [("t", .5)], 4: [("f", .8)], 6: [("T", .7)], 8: [("T", .95)], 10: [("t", .7)], 11: [("t", .5)], 12: [("f", 1.0)], 14: [("t", .8)], 15: [("f", .5)]}
for _i in range(16):
    WAR.setdefault(_i, []).append(("s", .5 + .4 * (_i % 4 == 2)))
HEAVY = {0: [("T", 1.1)], 2: [("t", .5)], 3: [("T", .6)], 6: [("T", .9)], 8: [("T", 1.1)], 10: [("f", .8)], 11: [("t", .7)], 12: [("T", .8), ("f", .8)], 13: [("t", .6)], 14: [("t", .8)], 15: [("t", .9)]}
FEAST = {0: [("f", .8)], 3: [("s", .8)], 4: [("f", .4)], 6: [("f", .6)], 8: [("f", .7)], 10: [("s", .8)], 12: [("f", .5)], 14: [("s", 1.0)]}
SEA = {0: [("T", .9)], 6: [("T", .55)], 8: [("t", .55)], 11: [("f", .4)], 12: [("T", .7)]}
for _i in (2, 4, 10, 14):
    SEA.setdefault(_i, []).append(("s", .55))

D = 38  # root: D2


# ================================================================ score
def intro():
    put("music", drone([D - 12, D, D + 7], 9.0, 1.2, 2.5, 520), 0.0, .17, rev=.25)
    seqn = [(0.15, 62), (0.65, 69), (1.15, 67), (1.65, 63), (2.40, 62), (2.90, 66), (3.40, 69), (3.90, 74), (4.65, 72), (5.15, 70), (5.65, 69)]
    for i, (t, n) in enumerate(seqn):
        pluck(n, t, .24, -.25 + .5 * (i % 2), 2.6, .5)
    pluck(50, 0.15, .22, 0, 3.0)
    pluck(50, 2.40, .20, 0, 3.0)
    put("music", choir([62, 69], 5.5, 3.5, 1.4), 1.2, .05, rev=.6)
    put("fx", whoosh(2.6, 120, 2600, .9), 4.2, .13, rev=.35)
    put("fx", boom(2.2, 44), 6.42, .24, rev=.25)


def troy_night():
    put("music", drone([D - 12, D - 5], 9.5, 1.5, 1.0, 340), 7.0, .15)
    for t, n in ((7.3, 62), (7.9, 63), (8.5, 62), (10.0, 57), (11.2, 58), (12.4, 62), (13.4, 66)):
        pluck(n, t, .17, .2, 2.8, .55)
    drums(6.6, 8.9, 100, FEAST, .85)
    put("fx", crowd(2.9, voices=14) * env(2.9, .1, 1.4), 6.4, .045, -.3, .4)
    put("fx", creak(.95, 40, 150), 8.22, .22, 0, .35)
    put("fx", thud(), 9.12, .3, 0, .3)
    put("fx", whoosh(.9, 1400, 350, .4), 8.95, .07)
    for i, ts in enumerate((9.25, 9.85, 10.55, 11.30, 11.85, 12.40, 12.95)):
        put("fx", creak(1.2, 90, 70), ts, .06, -.2, .2)
        put("fx", thud(), ts + 1.45, .38, -.15 + .05 * i, .25)
        put("fx", clang(.8) * env(1.1, .001, .8), ts + 1.52, .045, .1, .35)
    put("music", taiko(1, 50, 1.4), 12.0, .42, 0, .4)
    drums(10.0, 15.0, 100, {0: [("T", .5)], 8: [("T", .32)], 12: [("t", .2)]}, 1.0, 9.6)
    # horn and the charge
    for t, n, d in ((13.95, 50, .5), (14.38, 57, 1.5)):
        put("music", brass([n, n - 12], d, .09, .3, 1400), t, .22, rev=.55)
    put("fx", crowd(4.6) * points(4.6, [(0, 0), (.4, .7), (2.0, .5), (3.3, 1.0), (4.6, 0)]), 14.6, .14, 0, .35)
    for i in range(60):
        t = 15.0 + i * .058 + .03 * rng.random()
        put("fx", thud(.18), t, .05 + .08 * min((t - 15) / 3, 1), rng.uniform(-.7, .7), .1)
    drums(15.0, 18.35, 120, WAR, .85, 15.0)
    put("music", drone([D, D + 7], 3.6, 1.5, .1, 1100), 14.9, .13)
    for i, t in enumerate((16.5, 17.0, 17.5, 17.75, 18.0, 18.12, 18.24)):
        put("music", taiko(1, 70 + i * 4, .4), t, .18 + .035 * i, 0, .2)
    put("fx", whoosh(.55, 400, 5000, .95), 17.86, .2)


def melee():
    for i, (x, z, ph, die, who) in enumerate(scenes.ARRIVE):
        t0 = 18.3
        for n in range(0, 9):
            for cc in (.30, .65):
                ts = t0 + (n + cc - ph) * 2.1
                if ts < t0 + .15 or ts > 32.4 or (die and ts > die - .05) or z > 5.5:
                    continue
                pan, g = pan_at(scenes.troy(ts).cam, x, z)
                put("fx", clang(.75 + .6 * h1(i * 40 + n, 3)) * env(1.1, .001, .7), ts, .085 * g * (1 - z / 12), pan, .3)
                if cc > .5:
                    put("fx", thud(.22), ts + .01, .10 * g, pan, .15)
        if die and die < 32.4:
            pan, g = pan_at(scenes.troy(die).cam, x, z)
            put("fx", clang(.9), die, .12 * g, pan, .3)
            put("fx", voice(.42, 210 - 60 * h1(i, 9), 120, .22), die + .06, .075 * g, pan, .45)
            put("fx", thud(.5), die + .66, .22 * g, pan, .2)
    # the blows that matter
    for t, g, size in ((18.40, .55, 1.0), (20.87, .30, 1.15), (26.45, .30, 1.3)):
        put("fx", clang(size), t, g, .15, .45)
        put("fx", thud(.7), t, g, .1, .3)
    put("fx", boom(3.2, 36), 18.40, .62, 0, .3)
    put("fx", whoosh(1.0, 2500, 200, .1), 18.42, .2)
    put("fx", thud(.8), 19.15, .22, .3, .25)
    put("fx", voice(.5, 190, 105, .25), 19.0, .09, .35, .4)
    for t in (18.12, 20.6, 25.95, 28.95):
        put("fx", whoosh(.32, 500, 4200, .8), t, .13, 0, .2)
    # percussion and low strings drive it on
    drums(19.35, 22.75, 120, WAR, 1.0, 18.4)
    riff = [D, D, D + 1, D, D + 4, D + 1, D, D - 2]
    for bar, a in enumerate(np.arange(18.5, 22.8, .25)):
        put("music", brass([riff[bar % 8]], .23, .012, .09, 900), a, .11 + .04 * (bar % 4 == 0), 0, .2)
    put("fx", crowd(5.0) * env(5.0, .3, .8), 18.4, .085, 0, .35)
    # red turns to fire
    put("fx", whoosh(1.9, 130, 1900, .6), 22.65, .32, 0, .35)
    put("fx", crackle(2.0, 160) * env(2.0, .4, .5), 22.75, .18, .1, .2)
    put("music", choir([50, 57, 62, 63], 2.0, 1.4, .25), 22.4, .15, rev=.5)
    put("fx", boom(3.0, 33), 24.1, .5, -.2, .3)
    theme = [(24.1, [50, 57, 62], 1.05), (25.15, [51, 58, 63], .7), (25.85, [54, 57, 62], .6), (26.45, [55, 62, 67], 1.0), (27.45, [54, 61, 66], .55),
             (28.0, [51, 58, 63], .95), (28.95, [50, 57, 62], .95), (29.9, [46, 53, 58], 1.0), (30.9, [48, 55, 60], .65), (31.55, [50, 57, 62, 66], 1.45)]
    for t, ch, d in theme:
        put("music", brass(ch, d, .06, .22, 2300), t, .20, rev=.42)
        put("music", choir([n + 12 for n in ch], d + .25, .12, .35), t, .09, rev=.5)
        pluck(ch[0] - 12, t, .2, 0, 1.4, .2)
    drums(23.9, 32.2, 124, HEAVY, 1.05, 24.1)
    for bar, a in enumerate(np.arange(24.1, 32.1, .121)):
        put("music", brass([D + (0, 0, 7, 0, 1, 0, 7, 8)[bar % 8]], .11, .008, .05, 800), a, .075, 0, .12)
    put("fx", crowd(9.5, voices=44) * points(9.5, [(0, .3), (2, .9), (5, .7), (6.6, 1.0), (9.5, 0)]), 22.9, .10, 0, .35)
    fire = stereo_noise(11.0, 60, 520) * points(11.0, [(0, 0), (2.5, 1), (9, .9), (11, 0)])[:, None]
    put("fx", fire, 22.6, .075, rev=.1)
    put("fx", np.stack([crackle(11, 70), crackle(11, 70)], 1) * points(11, [(0, 0), (2.5, 1), (9, .9), (11, 0)])[:, None], 22.6, .11, rev=.15)
    for t0, base in ((16.3, 24), (22.3, 34), (24.9, 42)):
        for i in range(9):
            put("fx", whoosh(.4, 3800, 1500, .5), t0 + .5 + i * .17 + .1 * rng.random(), .045, rng.uniform(-.8, .8), .2)
    put("fx", creak(1.5, 28, 60), 28.45, .28, .35, .35)
    for t, g in ((28.9, .30), (29.35, .26), (29.9, .55), (30.2, .30)):
        put("fx", boom(2.4, 31), t, g, .3, .25)
        put("fx", nb(1.4, 90, 1400) * np.exp(-tvec(1.4) * 3.2), t, g * .35, .35, .3)
    for i, t0 in enumerate((16.35, 22.0, 25.9, 30.0)):
        put("fx", whoosh(1.2, 160, 900, .5), t0 + .15, .12, (-.6, .6, -.5, .5)[i], .1)
    put("fx", crowd(2.2, 300, 2200, 50) * env(2.2, .25, .9), 31.45, .15, 0, .45)


def cyclops():
    off = scenes.CAVE_OFF
    # ink swallows the city
    put("fx", whoosh(1.9, 2200, 70, .45), 32.15, .26, .2, .4)
    put("fx", boom(3.5, 29), 32.6, .34, 0, .45)
    put("music", drone([D - 14, D - 13, D - 2], 12.0, 1.0, .8, 300), 32.4, .17, rev=.3)
    for t in (32.9, 33.55, 34.0, 35.3, 40.9):
        put("fx", bell(96 + int(rng.integers(-5, 4)), .5) * env(.5, .001, .35), t, .03, rng.uniform(-.7, .7), .9)
    for t in (32.75, 33.75):
        put("fx", voice(.85, 58, 46, .3, ((90, 320, 1.0), (500, 800, .25))) * env(.85, .35, .4), t, .13, .25, .35)
    # the eye opens
    open_ = 48.78 - off
    put("music", choir([63, 64, 69, 70], 1.9, .04, 1.2), open_, .15, rev=.55)
    put("fx", boom(2.5, 41), open_ + .02, .3, .1, .4)
    pluck(39, 49.45 - off, .3, 0, 2.2, .5)
    # he stands and roars
    put("fx", creak(1.0, 30, 55), 50.0 - off, .15, .3, .35)
    put("fx", voice(1.75, 105, 62, .34) * points(1.75, [(0, 0), (.12, 1), (1.1, .85), (1.75, 0)]), 50.95 - off, .43, .25, .45)
    put("fx", boom(2.0, 34), 51.15 - off, .4, .2, .3)
    for t in (50.75, 51.95):
        put("fx", boom(1.2, 40), t - off, .22, .35, .25)
    put("music", drone([D - 12, D - 11], 2.2, 1.9, .05, 1300), 51.2 - off, .15)
    put("fx", whoosh(.5, 90, 700, .9), 52.82 - off, .33, .1, .2)
    smash = 53.27 - off
    put("fx", boom(3.4, 28), smash, .80, -.35, .35)
    put("fx", nb(1.8, 120, 2600) * np.exp(-tvec(1.8) * 3), smash + .02, .25, -.4, .4)
    for k in range(16):
        put("fx", thud(.2), smash + .35 + rng.random() * .7, .08, rng.uniform(-.8, .3), .35)
    for t in (53.3, 53.36):
        put("fx", voice(.5, 240, 140, .2), t - off + .05, .08, -.5, .4)
    # the stake
    t0 = 54.75 - off
    for i in range(30):
        t = t0 + i * (.46 - i * .0085)
        if t > 57.5 - off:
            break
        put("music", taiko(1, 47, .5), t, .22 + .011 * i, 0, .15)
        put("music", taiko(1, 44, .4), t + .13, .13 + .008 * i, 0, .12)
    rise = brass([38, 44, 51], 2.5, 2.3, .06, 2600)
    put("music", rise, 55.3 - off, .17, rev=.3)
    put("fx", crackle(3.1, 90) * env(3.1, .5, .2), 54.9 - off, .14, -.15, .2)
    put("fx", whoosh(.42, 300, 3800, .97), 57.52 - off, .27, 0, .15)
    hit = 57.92 - off
    put("fx", boom(3.2, 33), hit, .72, 0, .35)
    put("fx", nb(2.2, 2200, 12000) * points(2.2, [(0, 1), (.15, .8), (1.0, .35), (2.2, 0)]), hit + .01, .20, .05, .3)
    scream = voice(1.9, 175, 88, .42, ((500, 780, 1.0), (1000, 1450, .9), (2500, 3400, .35)))
    put("fx", scream * points(1.9, [(0, 0), (.06, 1), (1.1, .8), (1.9, 0)]), hit + .12, .42, .1, .6)
    put("music", choir([62, 63, 68, 69], 1.2, .02, .7), hit, .14, rev=.6)


def sea():
    off = scenes.SEA_OFF
    # light blooms out of the dark
    put("fx", whoosh(1.5, 400, 7000, .75), 43.62, .17, 0, .5)
    for i, n in enumerate((62, 66, 69, 74, 78, 81, 86)):
        pluck(n, 43.85 + i * .085, .16, -.6 + i * .2, 2.4, .6)
    d = 15.6
    swell = points(d, [(0, 0), (1.2, .55), (4, .8), (7, 1.0), (13.5, .95), (14.5, 1.0), (15.6, 0)])
    t = tvec(d)
    waves = stereo_noise(d, 55, 600)
    waves[:, 0] *= swell * (.65 + .35 * np.sin(t * 1.7))
    waves[:, 1] *= swell * (.65 + .35 * np.sin(t * 1.7 + 2.0))
    put("fx", waves, 43.8, .16, rev=.1)
    hiss = stereo_noise(d, 900, 6500)
    hiss *= (swell * (.35 + .65 * np.clip(np.sin(t * 2.3 + .5), 0, 1) ** 3))[:, None]
    put("fx", hiss, 43.8, .045, rev=.15)
    put("fx", stereo_noise(11.5, 3500, 11000) * points(11.5, [(0, 0), (2.0, 1), (10.5, 1), (11.5, 0)])[:, None], 46.3, .026, rev=.05)
    wind = np.stack([sweep(12, 280, 520, .35, lambda u: .5 + .5 * np.sin(u * 23)), sweep(12, 360, 700, .35, lambda u: .5 + .5 * np.sin(u * 17 + 2))], 1)
    put("fx", wind * env(12, 2.0, 1.0)[:, None], 45.8, .075, rev=.2)
    # oars keep time
    for i in range(7):
        t0 = 44.8 + i * 1.745
        put("fx", creak(.35, 70, 110), t0, .09, -.1, .2)
        put("fx", whoosh(.7, 900, 2400, .3), t0 + .55, .055, .1, .2)
    # the siren-pipe theme
    mel = [(44.9, 69, .55), (45.45, 70, .28), (45.73, 69, .28), (46.0, 66, .8), (46.8, 67, .3), (47.1, 69, 1.0), (48.2, 74, .6), (48.8, 72, .3), (49.1, 70, .3),
           (49.4, 69, 1.1), (51.4, 75, .5), (51.9, 74, .25), (52.15, 70, .25), (52.4, 69, .5), (52.9, 70, .3), (53.2, 74, .9), (54.15, 75, .4), (54.55, 78, .75),
           (55.35, 75, .35), (55.7, 74, .35), (56.05, 70, .35), (56.4, 69, 1.4)]
    for i, (t0, n, dur) in enumerate(mel):
        put("music", aulos(n, dur + .05, .045, .1, 1.0 if i % 3 == 0 else 0), t0, .115, .18, .6)
    for t0, ch, dur in ((44.8, [38, 45, 50], 2.9), (47.6, [39, 46, 51], 2.4), (49.9, [43, 50, 55], 2.2), (52.0, [38, 45, 50], 2.0), (53.9, [36, 43, 48], 1.8), (55.6, [39, 46, 51], 2.4)):
        put("music", choir([n + 12 for n in ch], dur + .5, .5, .6), t0, .10, rev=.5)
        put("music", drone(ch, dur + .4, .4, .5, 650), t0, .10)
    drums(45.1, 52.2, 104, SEA, .95, 45.1)
    drums(52.2, 57.8, 124, HEAVY, .9, 52.25)
    # thunder
    for k, bt in enumerate((36.38, 39.62, 41.15, 44.55)):
        t0 = bt + off
        put("fx", nb(.5, 600, 9000) * np.exp(-tvec(.5) * 14), t0, .17, (-.6, .6, -.2, .6)[k], .4)
        roll = nb(3.2, 28, 260) * points(3.2, [(0, 1), (.2, .35), (.45, .9), (.8, .3), (1.1, .65), (3.2, 0)])
        put("fx", roll, t0 + .08, .42, (-.4, .4, -.1, .4)[k], .35)
    # the great wave
    put("fx", whoosh(2.4, 90, 1500, .93), 36.95 + off, .35, .35, .25)
    put("fx", boom(2.6, 34), 39.15 + off, .55, -.1, .3)
    put("fx", nb(2.8, 300, 7000) * np.exp(-tvec(2.8) * 1.7), 39.15 + off, .28, 0, .3)
    # Scylla
    put("fx", voice(1.5, 150, 330, .35, ((700, 1100, 1.0), (1600, 2400, .8))) * env(1.5, .2, .6), 40.55 + off, .17, .55, .6)
    for k, at in enumerate((41.85, 43.0, 43.9, 42.55, 44.7, 45.3)):
        sc = voice(.62, 620 + 90 * k % 400, 330, .30, ((900, 1500, 1.0), (2200, 3800, .8)))
        put("fx", sc * env(.62, .03, .3), at - .42 + off, .12, .45 - .1 * (k % 3), .5)
        put("fx", whoosh(.45, 300, 2600, .85), at - .38 + off, .13, .3, .2)
        put("fx", thud(.4), at + off, .27, .1, .2)
        put("fx", clang(1.5) * env(1.1, .001, .5), at + off + .01, .05, .1, .3)
    for at, who in ((42.55, 1), (43.0, 2)):
        put("fx", voice(.8, 330, 480, .12) * env(.8, .05, .5), at + off + .1, .09, .5, .75)
    put("fx", clang(.85), 43.9 + off, .30, .2, .45)
    put("fx", voice(.8, 500, 210, .45, ((800, 1400, 1.0), (2000, 3500, .7))), 43.93 + off, .2, .45, .5)
    # Charybdis drags everything down
    swirl = sweep(5.0, 160, 1500, .5, lambda u: np.clip(u * .8 + .2 * np.sin(u * u * 90), 0, 1))
    put("fx", swirl * points(5.0, [(0, 0), (1.2, .4), (3.0, .75), (4.0, 1.0), (5.0, 0)]), 44.9 + off, .27, -.3, .3)
    put("fx", nb(4.6, 25, 130) * points(4.6, [(0, 0), (2.6, 1), (3.8, 1), (4.6, 0)]), 45.0 + off, .34, -.2, .1)
    put("fx", whoosh(1.5, 3000, 120, .5), 57.95, .26, 0, .35)
    put("fx", boom(2.5, 30), 58.7, .4, 0, .35)


def ithaca():
    # a feast
    put("music", drone([D, D + 7], 4.2, .8, .6, 520), 58.8, .11)
    tune = [(59.1, 74), (59.34, 72), (59.58, 70), (59.82, 69), (60.06, 70), (60.30, 74), (60.78, 69), (61.02, 67), (61.26, 66), (61.50, 67)]
    for i, (t, n) in enumerate(tune):
        pluck(n, t, .20, -.35 + .12 * (i % 5), 1.4, .35)
    for t in (59.1, 60.06, 61.02):
        pluck(50, t, .2, 0, 1.6, .2)
        pluck(57, t + .48, .13, .1, 1.2, .2)
    drums(59.1, 61.4, 125, FEAST, .95, 59.1)
    put("fx", crowd(4.0, 200, 1500, 12) * points(4.0, [(0, 0), (.8, 1), (2.4, .8), (3.0, .12), (4.0, 0)]), 58.4, .05, .3, .5)
    for t in (59.7, 60.55, 61.15):
        put("fx", bell(100, .4) * env(.4, .001, .3), t, .025, .5, .5)
    # the beggar takes up the bow
    put("fx", creak(.75, 60, 120), 61.55, .2, -.2, .3)
    put("music", drone([D - 12, D - 11], 1.4, 1.2, .05, 900), 61.2, .13)
    put("fx", whoosh(.55, 200, 5200, .85), 62.1, .22, 0, .2)
    put("fx", boom(3.0, 34), 62.56, .62, 0, .35)
    put("fx", clang(1.1), 62.57, .15, .2, .5)
    put("music", brass([50, 57, 62, 66], 1.5, .05, .5, 2600), 62.58, .24, rev=.5)
    put("music", choir([62, 69, 74, 78], 1.9, .08, .8), 62.6, .13, rev=.55)
    put("fx", crowd(1.1, 300, 1900, 20) * env(1.1, .08, .6), 62.85, .08, .45, .45)
    # the draw: everything holds its breath
    put("music", drone([D - 12, D - 5, D], 3.0, .6, .05, 500), 63.2, .14)
    put("fx", creak(2.1, 34, 175), 63.65, .26, -.25, .25)
    for i, t in enumerate((63.5, 64.22, 64.9, 65.48)):
        put("fx", thud(.3), t, .25 + .05 * i, 0, .1)
        put("fx", thud(.3), t + .19, .17 + .035 * i, 0, .1)
    put("music", bell(86, 1.6) * env(1.6, 1.2, .1), 64.45, .07, 0, .5)
    # loose
    put("fx", twang(), 66.10, .62, -.3, .35)
    put("fx", whoosh(1.1, 5200, 900, .2), 66.13, .2, 0, .3)
    put("music", drone([D - 12, D - 5], 6.4, .5, .6, 420), 66.3, .12)
    put("fx", stereo_noise(5.8, 2500, 9000) * env(5.8, .4, .3)[:, None], 66.25, .016, rev=.2)
    scale = [62, 63, 66, 67, 69, 70, 72, 74, 75, 78, 79, 81]
    for i, t in enumerate(scenes.AXIS_T):
        pan = -.45 + .9 * i / 11
        put("music", bell(scale[i] + 12), t, .15 + .006 * i, pan, .55)
        pluck(scale[i], t, .22, pan, 2.0, .45)
        pluck(scale[i] - 12, t, .13, -pan, 1.8, .3)
        put("fx", clang(.55) * env(1.1, .001, .35), t, .075, pan, .35)
        put("fx", whoosh(.3, 700 + i * 130, 3500 + i * 250, .55), t - .14, .09, pan, .15)
        put("music", taiko(1, 52 + i * 1.5, .6), t, .2 + .016 * i, 0, .25)
        put("music", choir([scale[i], scale[i] - 12], .75, .12, .45), t, .035 + .005 * i, pan, .5)
    hit = scenes.AXIS_T[-1] + .5
    put("fx", thud(.8), hit, .55, .5, .4)
    put("fx", creak(.5, 120, 80), hit + .02, .1, .5, .3)
    put("fx", boom(3.4, 32), 72.42, .55, 0, .35)
    put("music", choir([50, 57, 62, 66, 69, 74], 1.85, .12, .55), 72.42, .30, rev=.6)
    put("music", brass([38, 50, 57, 62], 1.6, .08, .45, 2300), 72.42, .18, rev=.45)
    for i, n in enumerate((62, 66, 69, 74, 78, 81)):
        pluck(n, 72.45 + i * .06, .18, -.5 + .2 * i, 2.0, .6)


def reckoning():
    put("fx", whoosh(.65, 700, 8000, .75), 73.45, .25, 0, .2)
    put("fx", clang(.7), 73.95, .28, 0, .4)
    put("fx", boom(2.4, 36), 74.0, .5, 0, .3)
    drums(74.0, 76.95, 132, HEAVY, 1.15, 74.0)
    for bar, a in enumerate(np.arange(74.0, 76.9, .2273)):
        put("music", brass([D + (0, 0, 1, 0, 6, 0, 1, -2)[bar % 8], D - 12], .2, .008, .07, 1500), a, .13, 0, .18)
    for t, n in ((74.0, [62, 63]), (74.9, [68, 69]), (75.9, [70, 74])):
        put("music", choir(n, 1.15, .06, .3), t, .11, rev=.45)
    for i, (x, td, z) in enumerate(scenes.SUITORS_DIE):
        pan, g = pan_at(scenes.slaughter_scene(td).cam, x + 1.2)
        put("fx", twang(), td - .2, .26, -.5, .25)
        put("fx", whoosh(.22, 5000, 1800, .6), td - .19, .13, pan, .1)
        put("fx", thud(.45), td, .42 * g, pan, .25)
        put("fx", voice(.4, 230 - 70 * h1(i, 5), 120, .25), td + .05, .1 * g, pan, .4)
        put("fx", thud(.6), td + .68, .17 * g, pan, .3)
        if i % 2:
            put("fx", bell(92 + i, .6) * env(.6, .001, .4), td + .8, .045, pan, .5)
    put("fx", clang(1.0), 76.14, .22, -.2, .35)
    put("fx", boom(3.6, 30), 76.98, .45, 0, .45)


def homecoming():
    put("music", drone([D - 12, D - 5, D + 4], 5.0, 1.4, 1.5, 560), 77.0, .15, rev=.35)
    put("music", choir([54, 57, 62], 3.4, 1.4, 1.1), 77.5, .09, rev=.55)
    for t, n, g in ((77.35, 62, .2), (77.8, 66, .2), (78.25, 69, .22), (78.7, 74, .24), (79.3, 73, .19), (79.55, 69, .18), (79.85, 66, .2), (80.35, 67, .2)):
        pluck(n, t, g, .15, 2.8, .55)
    for t in (77.35, 78.7, 79.85):
        pluck(50, t, .18, -.15, 3.0, .35)
    put("music", aulos(81, 1.3, .35, .5), 78.75, .045, .3, .8)
    # back into the clay
    put("fx", boom(2.6, 40), 80.02, .38, 0, .35)
    put("fx", whoosh(2.4, 2600, 110, .2), 80.9, .15, 0, .4)
    put("music", choir([50, 57, 62, 66], 4.3, .5, 2.2), 81.0, .13, rev=.6)
    put("music", brass([38, 45, 50], 3.2, .5, 1.8, 1000), 81.2, .10, rev=.45)
    put("music", taiko(1, 48, 1.8), 81.0, .36, 0, .5)
    put("music", taiko(1, 48, 1.8), 83.2, .30, 0, .55)
    for t, n in ((81.0, 62), (81.45, 69), (81.9, 74), (82.35, 72), (82.8, 70), (83.2, 69), (83.75, 66), (84.3, 63), (84.9, 62)):
        pluck(n, t, .22, -.2 + .4 * ((n % 2)), 3.2, .55)
    pluck(50, 83.2, .22, 0, 3.4, .4)
    pluck(38, 84.9, .26, 0, 3.0, .4)
    put("music", drone([D - 12, D, D + 7], 3.6, 1.8, 1.2, 520), 83.6, .15, rev=.25)


def reverb(send):
    L = int(2.6 * SR)
    t = np.arange(L) / SR
    out = np.zeros((N, 2))
    for side in (0, 1):
        ir = rng.standard_normal(L) * np.exp(-t * 2.5)
        ir = band(ir, 120, 5200)
        ir[:int(.018 * SR)] = 0
        for _ in range(9):
            ir[int(rng.uniform(.012, .09) * SR)] += rng.uniform(-3, 3)
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, side] = np.fft.irfft(np.fft.rfft(send[:, side]) * np.fft.rfft(ir, N), N)   # circular: loops cleanly
    return out


def main():
    for part in (intro, troy_night, melee, cyclops, sea, ithaca, reckoning, homecoming):
        part()
        print(part.__name__, "ok", flush=True)
    mix = bus["music"] * 1.0 + bus["fx"] * .92 + reverb(bus["send"]) * .85
    # sub clean-up on the whole loop
    f = np.fft.rfftfreq(N, 1 / SR)
    hp = 1 / (1 + (31 / np.maximum(f, .01)) ** 6)
    hp *= 1 - .36 / (1 + (f / 92) ** 3)                                  # leave room on small speakers
    hp *= 1 + .32 * np.exp(-(np.log(np.maximum(f, 1) / 2600) / .8) ** 2)
    for side in (0, 1):
        mix[:, side] = np.fft.irfft(np.fft.rfft(mix[:, side]) * hp, N)
    # gentle bus compression
    win = int(.12 * SR)
    power = np.mean(mix ** 2, 1)
    power = np.concatenate([power[-win:], power, power[:win]])
    c = np.cumsum(power)
    rms = np.sqrt(np.maximum((c[win:] - c[:-win]) / win, 0))[win // 2:win // 2 + N]
    ref = np.percentile(rms, 72)
    gain = np.minimum(1.0, (ref / (rms + 1e-9)) ** .38)
    mix *= gain[:, None]
    mix /= np.percentile(np.abs(mix), 99.7)
    mix = np.tanh(mix * .80) / np.tanh(.80 * 1.9)
    mix *= .82 / np.max(np.abs(mix))
    pcm = (mix * 32767).astype("<i2")
    path = os.path.join(HERE, "out", "soundtrack.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    sec = SR
    print("rms per 2 s:", " ".join("%d:%.0f" % (i, 20 * np.log10(np.sqrt(np.mean(mix[i * sec:(i + 2) * sec] ** 2)) + 1e-9)) for i in range(0, int(DUR), 2)))
    print("wrote", path)


main()
