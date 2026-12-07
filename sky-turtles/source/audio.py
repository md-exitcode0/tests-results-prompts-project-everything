"""Synthesise the soundtrack from nothing: koto, shakuhachi, taiko, bells, wind and water, all cued to the drone's route.

  uv run --with numpy python audio.py        # out/soundtrack.wav   (needs out/path.npz for the wind: blender -b --python dumppath.py)
"""
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 45.0
N = int(DUR * SR)
rng = np.random.default_rng(23)
dry = np.zeros((N, 2))
send = np.zeros((N, 2))
BPM = 120.0
BEAT = 60.0 / BPM
ROLLS = [(20.45, 21.45), (28.1, 29.1), (34.7, 35.7), (41.3, 42.3)]
GATES = [15.55, 16.05, 16.6, 17.1]


def tt(d):
    return np.arange(int(d * SR)) / SR


def put(sig, at, gain=1.0, pan=0.0, wet=0.2):
    i = int(round(at * SR))
    if i < 0:
        sig, i = sig[-i:], 0
    n = min(len(sig), N - i)
    if n <= 0:
        return
    s = sig[:n] * gain
    st = np.stack([s * np.cos((pan + 1) * np.pi / 4), s * np.sin((pan + 1) * np.pi / 4)], 1) * 1.414
    dry[i:i + n] += st
    send[i:i + n] += st * wet


def env(d, attack=0.005, decay=None, release=0.02):
    t = tt(d)
    e = np.minimum(t / max(attack, 1e-4), 1.0)
    if decay:
        e = e * np.exp(-t / decay)
    return e * np.clip((d - t) / release, 0, 1)


def band(x, lo, hi, soft=0.35):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (np.maximum(lo, 1) / np.maximum(f, 1)) ** (2 / soft)) / (1 + (f / hi) ** (2 / soft))
    return np.fft.irfft(X * g, len(x))


def noise(d, lo, hi, soft=0.35):
    x = band(rng.standard_normal(int(d * SR)), lo, hi, soft)
    return x / (np.abs(x).max() + 1e-9)


def sine(freq, d=None):
    f = np.broadcast_to(freq, (int(d * SR),)) if d is not None else freq
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ------------------------------------------------------------ instruments
def koto(m, d=1.1, bright=0.5):
    """a plucked string, bright attack and a long shimmer"""
    f = hz(m)
    n = max(int(SR / f), 2)
    buf = rng.uniform(-1, 1, n)
    for _ in range(int((1 - bright) * 5)):
        buf = 0.5 * (buf + np.roll(buf, 1))
    out = []
    loss = 0.9975 ** (220.0 / f * 1.2)
    total = int(d * SR)
    while sum(map(len, out)) < total:
        out.append(buf)
        buf = loss * (0.5 * buf + 0.25 * np.roll(buf, 1) + 0.25 * np.roll(buf, -1))
    x = np.concatenate(out)[:total]
    return x * env(d, 0.002, None, 0.12)


def flute(m, d, vib=5.2, breath=0.05, bend=0.0):
    """shakuhachi-ish: a pure tone, slow vibrato, a lot of breath"""
    t = tt(d)
    f = hz(m) * 2 ** (bend * np.exp(-t / 0.12) / 12)
    f = f * (1 + 0.008 * np.sin(2 * np.pi * vib * t) * np.minimum(t / 0.5, 1))
    ph = np.cumsum(f) / SR * 2 * np.pi
    x = np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)
    x = x + breath * 5 * noise(d, hz(m) * 0.8, hz(m) * 6)
    return x * env(d, 0.09, None, min(0.35, d / 2)) * 0.5


def pad(ms, d, bright=0.5):
    t = tt(d)
    x = 0
    for m in ms:
        for det in (-0.09, 0.0, 0.1):
            f = hz(m) * 2 ** (det / 12)
            ph = 2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.23 * t + m)
            for k in range(1, 7):
                x = x + np.sin(k * ph) / k ** (1.4 - bright * 0.4)
    x = x / (len(ms) * 3 * 1.6)
    return x * env(d, min(1.2, d / 3), None, min(1.6, d / 2))


def taiko(m=34, d=1.2):
    t = tt(d)
    f = hz(m) * (1 + 0.9 * np.exp(-t / 0.035))
    body = sine(f) * np.exp(-t / 0.22)
    skin = noise(d, 250, 2200) * np.exp(-t / 0.03) * 0.8
    return (body + skin) * env(d, 0.001, None, 0.1)


def rim(d=0.12):
    t = tt(d)
    return (np.sin(2 * np.pi * 1750 * t) + 0.5 * np.sin(2 * np.pi * 2900 * t)) * np.exp(-t / 0.012) * 0.6


def bell(m, d=2.6):
    f = hz(m)
    t = tt(d)
    x = 0
    for r, a, dec in ((1.0, 1.0, 1.4), (2.76, 0.55, 0.8), (5.4, 0.3, 0.45), (8.93, 0.16, 0.25), (1.5, 0.3, 1.0)):
        x = x + a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / dec)
    return x * env(d, 0.001, None, 0.3) * 0.5


def chime(m, d=1.8):
    t = tt(d)
    f = hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t / 0.3) + 0.25 * np.sin(2 * np.pi * f * 5.2 * t) * np.exp(-t / 0.15)) * np.exp(-t / 0.7) * env(d, 0.001, None, 0.2) * 0.5


def whoosh(d, lo=300, hi=7000, peak=0.5, swirl=0.0):
    t = tt(d)
    x = noise(d, lo, hi)
    shape = np.sin(np.pi * np.clip(t / d, 0, 1) ** (0.8 + peak)) ** 2
    return x * shape


def riser(d):
    t = tt(d)
    n = noise(d, 400, 9000)
    f = 300 * 2 ** (t / d * 3.2)
    tone = sine(f) * 0.35
    return (n * 0.7 + tone) * (t / d) ** 2.2 * np.clip((d - t) / 0.01, 0, 1)


def impact(d=1.6):
    t = tt(d)
    return (sine(48 * (1 + 1.2 * np.exp(-t / 0.05))) * np.exp(-t / 0.45) + noise(d, 150, 3000) * np.exp(-t / 0.12) * 0.7)


# ------------------------------------------------------------ music
ROOT = 50  # D3
HIRA = [0, 2, 3, 7, 8]  # hirajoshi: D E F A Bb


def deg(i, root=ROOT):
    """i-th note of the scale going up through the octaves"""
    return root + 12 * (i // 5) + HIRA[i % 5]


CHORDS = [  # (start, root midi, voicing): everything stays inside D E F A Bb
    (0.0, 50, (0, 7, 12, 15)), (6.0, 50, (0, 7, 12, 17)), (12.0, 46, (0, 7, 12, 16)), (18.0, 50, (0, 7, 12, 15)),
    (24.0, 46, (0, 7, 12, 16)), (30.0, 50, (0, 7, 12, 15)), (36.0, 43, (0, 7, 12, 15)), (40.0, 50, (0, 7, 12, 17)),
    (43.0, 50, (0, 7, 12, 14, 19)),
]


def harmony():
    for k, (t0, root, voic) in enumerate(CHORDS):
        t1 = CHORDS[k + 1][0] if k + 1 < len(CHORDS) else DUR
        d = t1 - t0 + 1.4
        ms = [root + v for v in voic]
        lvl = 0.5 if t0 < 9 else 0.72
        put(pad(ms, d), t0 - 0.2, 0.30 * lvl, 0.0, 0.7)
        put(sine(hz(root - 12), d) * env(d, 0.6, None, 1.2) * 0.4, t0 - 0.1, 0.22 * lvl, 0.0, 0.1)


def koto_line():
    """an eighth-note arpeggio that rises with the film and thins out when the camera is spinning"""
    step = BEAT / 2
    t = 0.6
    i = 3
    rr = np.random.default_rng(5)
    pattern = [0, 2, 4, 2, 5, 4, 2, 0]
    k = 0
    while t < DUR - 1.0:
        sec = t
        lvl = 0.3 if sec < 9 else (0.55 if sec < 38 else 0.5)
        base = 5 if sec < 20 else (3 if sec < 29 else (7 if sec < 38 else 5))
        j = base + pattern[k % 8] + (5 if (k // 8) % 4 == 3 else 0)
        m = deg(j, ROOT + 12)
        vel = (1.0 if k % 4 == 0 else 0.62) * (0.8 + 0.2 * rr.random())
        put(koto(m, 1.2), t, 0.17 * lvl * vel, -0.35 + 0.7 * ((k % 2)), 0.45)
        if sec > 9 and k % 8 == 6:
            put(koto(deg(j + 5, ROOT + 12), 1.0), t + step * 0.5, 0.1 * lvl, 0.4, 0.5)
        t += step
        k += 1


def melody():
    """shakuhachi: a slow tune over the town, then the big return at dawn"""
    notes = [(9.0, 74, 1.9), (11.0, 70, 1.0), (12.0, 77, 2.8), (15.0, 76, 0.9), (16.0, 74, 1.7),
             (22.5, 81, 2.4), (25.0, 77, 1.2), (26.4, 76, 2.2), (29.2, 74, 1.8), (31.2, 70, 2.6),
             (34.0, 69, 1.6), (36.0, 70, 1.8), (38.2, 74, 2.0), (40.4, 77, 1.5), (42.0, 81, 1.7), (43.8, 86, 1.2)]
    for t0, m, d in notes:
        put(flute(m, d, bend=-1.2), t0, 0.33, 0.1, 0.8)
        if t0 > 40:
            put(flute(m - 12, d, bend=-1.0), t0 + 0.03, 0.22, -0.2, 0.8)


def drums():
    # town run: taiko every bar, then a driving pattern through the plaza
    for bar in range(int(9.0 / (4 * BEAT)), int(DUR / (4 * BEAT))):
        t0 = bar * 4 * BEAT
        if t0 < 9.0 or t0 >= DUR - 0.5:
            continue
        big = 10.0 <= t0 < 20.5 or t0 >= 38.0
        put(taiko(34 if bar % 2 == 0 else 38, 1.3), t0, 0.62 if big else 0.4, -0.05, 0.4)
        if big:
            put(taiko(41, 0.7), t0 + 2 * BEAT, 0.42, 0.1, 0.3)
            put(taiko(46, 0.5), t0 + 3 * BEAT + BEAT / 2, 0.32, -0.15, 0.3)
        for e in range(8):
            if 12 <= t0 < 41:
                put(rim(0.1), t0 + e * BEAT / 2 + BEAT / 4 * (e % 2) * 0, 0.1 + 0.06 * (e % 2 == 0), 0.3 - 0.6 * (e % 2), 0.2)


def bells_and_chimes():
    for t in (6.0, 8.0):
        put(bell(deg(10, ROOT), 3.0), t, 0.18, 0.2, 0.9)
    # the corridor and the spire
    put(bell(deg(12, ROOT), 3.4), 10.2, 0.22, -0.1, 1.0)
    put(bell(deg(15, ROOT), 3.4), 13.8, 0.24, 0.1, 1.0)
    # sunset tolling
    for k, t in enumerate((22.4, 24.0, 25.6)):
        put(bell(deg(8 - k, ROOT), 3.2), t, 0.22, 0.0, 1.0)
    # night: sparse chimes, getting busier, then rushing at the dawn
    t = 29.0
    r2 = np.random.default_rng(8)
    while t < 44.6:
        gap = 0.9 - 0.55 * min((t - 29.0) / 12.0, 1.0) if t < 41 else 0.2
        put(chime(deg(int(r2.integers(8, 15)), ROOT), 1.8), t, 0.12 + 0.08 * (t > 41), float(r2.uniform(-0.7, 0.7)), 0.8)
        t += gap * (0.6 + 0.8 * r2.random())


def moves():
    # sunrise swell
    put(riser(2.4), 0.0, 0.0)
    put(whoosh(2.6, 200, 3000, 0.4), 0.2, 0.12, 0.0, 0.6)
    put(bell(deg(10, ROOT), 4.0), 1.3, 0.26, 0.0, 1.0)
    # barrel rolls: riser into the roll, hit as it ends
    for a, b in ROLLS:
        put(riser(b - a + 0.25), a - 0.25, 0.30, 0.0, 0.5)
        put(impact(1.8), b, 0.55, 0.0, 0.5)
        put(whoosh(b - a + 0.6, 400, 9000, 0.4), a - 0.3, 0.25, 0.3 * (1 if a % 2 else -1), 0.3)
    # torii gates and the pagoda
    for k, g in enumerate(GATES):
        put(whoosh(0.35, 800, 6500, 0.5), g - 0.15, 0.3, -0.4 + 0.27 * k, 0.4)
        put(wood_clack(), g, 0.18, -0.4 + 0.27 * k, 0.3)
    put(whoosh(1.0, 120, 2500, 0.3), 10.0, 0.30, 0.0, 0.7)     # corridor
    put(impact(2.2), 13.9, 0.30, 0.0, 0.7)                       # spire
    put(impact(2.2), 19.4, 0.34, 0.0, 0.7)                       # the eye
    put(impact(2.6), 44.9, 0.0, 0.0, 0.0)


def wood_clack():
    t = tt(0.1)
    return (np.sin(2 * np.pi * 420 * t) + 0.4 * np.sin(2 * np.pi * 980 * t)) * np.exp(-t / 0.02)


def waterfall():
    d = 11.5
    t = tt(d)
    n = noise(d, 350, 7000) * 0.9 + noise(d, 90, 400) * 0.6
    f = np.clip((d - t) / 2.5, 0, 1) * np.minimum(t / 0.4, 1)
    put(n * f, 0.0, 0.13, 0.0, 0.2)
    # the cascade up the mountain
    d2 = 3.6
    t2 = tt(d2)
    put(noise(d2, 500, 9000) * np.sin(np.pi * t2 / d2) ** 1.5, 6.6, 0.10, -0.2, 0.2)


def wind():
    """the drone: filtered noise whose pitch and loudness follow the camera's speed"""
    p = os.path.join(HERE, "out", "path.npz")
    if not os.path.exists(p):
        print("no out/path.npz, skipping wind")
        return
    sp = np.load(p)["speed"]
    sp = np.convolve(sp, np.ones(9) / 9, "same")
    amp = np.clip((sp - 40) / 260, 0, 1) ** 1.3
    x = np.interp(np.arange(N) / SR, np.arange(len(sp)) / 30.0, amp)
    lo = noise(DUR, 120, 1200)
    hi = noise(DUR, 1800, 9000)
    sig = lo * x * 0.8 + hi * x ** 2 * 0.7
    put(sig, 0.0, 0.34, 0.0, 0.15)


def reverb(x, d=2.4):
    n = int(d * SR)
    t = np.arange(n) / SR
    out = np.zeros_like(x)
    for c in range(2):
        ir = band(rng.standard_normal(n), 160, 7000) * np.exp(-t / 0.62) * np.minimum(t / 0.015, 1)
        ir /= np.sqrt((ir ** 2).sum())
        size = len(x) + n
        out[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], size) * np.fft.rfft(ir, size), size)[:len(x)]
    return out


def main():
    harmony()
    koto_line()
    melody()
    drums()
    bells_and_chimes()
    moves()
    waterfall()
    wind()
    wet = reverb(send)
    t = np.arange(N) / SR
    mix = dry + wet * 0.9
    for c in range(2):
        mix[:, c] = band(mix[:, c], 30, 16500, 0.4)
    mix /= np.percentile(np.abs(mix), 99.6)
    mix = np.tanh(mix * 0.78)
    mix *= 0.9 / np.abs(mix).max()
    fade = np.minimum(t / 0.05, 1) * np.clip((DUR - t) / 0.6, 0, 1)
    mix *= fade[:, None]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with wave.open(os.path.join(HERE, "out", "soundtrack.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print("wrote out/soundtrack.wav, rms %.3f" % float(np.sqrt((mix ** 2).mean())))


main()
