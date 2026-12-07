"""Synthesise the soundtrack: a small band, a bicycle bell, and a lot of water. No samples.

  uv run --with numpy python audio.py        # out/soundtrack.wav
"""
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import timeline as TL  # noqa: E402

SR = 48000
N = int(TL.DURATION * SR)
rng = np.random.default_rng(17)
dry = np.zeros((N, 2))
send = np.zeros((N, 2))  # goes to the reverb


def tt(d):
    return np.arange(int(d * SR)) / SR


def put(sig, at, gain=1.0, pan=0.0, wet=0.12):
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
    """Smooth FFT band-pass."""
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
def pluck(m, d=0.7, bright=0.6):
    """Karplus-Strong string, for the ukulele."""
    f = hz(m)
    n = max(int(SR / f), 2)
    buf = rng.uniform(-1, 1, n)
    for _ in range(int((1 - bright) * 6)):
        buf = 0.5 * (buf + np.roll(buf, 1))
    out = []
    loss = 0.996 ** (220.0 / f * 1.4)
    total = int(d * SR)
    while sum(map(len, out)) < total:
        out.append(buf)
        buf = loss * (0.5 * buf + 0.25 * np.roll(buf, 1) + 0.25 * np.roll(buf, -1))
    x = np.concatenate(out)[:total]
    return x * env(d, 0.002, None, 0.08)


def marimba(m, d=0.5):
    f = hz(m)
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.17) + 0.35 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t / 0.035)
            + 0.08 * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / 0.012)) * env(d, 0.001, None, 0.05)


def bass(m, d=0.4):
    f = hz(m)
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.09)
            + 0.15 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.05)) * env(d, 0.006, 0.24, 0.06)


def brass(m, d, attack=0.12):
    f = hz(m)
    t = tt(d)
    x = 0
    for det in (-0.07, 0.0, 0.08):
        ph = 2 * np.pi * f * 2 ** (det / 12) * t + 0.25 * np.sin(2 * np.pi * 5.1 * t + det * 40) * np.minimum(t / 0.5, 1)
        bloom = np.minimum(t / (attack * 2.5), 1)
        for k in range(1, 12):
            x = x + np.sin(k * ph) / k * np.exp(-(k - 1) / (1.2 + 4.5 * bloom))
    return x / 5 * env(d, attack, None, min(0.45, d / 2))


def whistle(m, d, bend=0.0):
    t = tt(d)
    f = hz(m) * 2 ** ((bend * np.exp(-t / 0.05)) / 12)
    f = f * (1 + 0.012 * np.sin(2 * np.pi * 5.6 * t) * np.minimum(t / 0.2, 1))
    return (sine(f) + 0.05 * sine(2 * f) + 0.03 * noise(d, 900, 3000)) * env(d, 0.045, None, 0.08)


def kick(d=0.28):
    t = tt(d)
    return sine(46 + 100 * np.exp(-t / 0.025)) * np.exp(-t / 0.09)


def snare(d=0.2):
    t = tt(d)
    return (noise(d, 1200, 9000) * np.exp(-t / 0.045) * 1.4 + np.sin(2 * np.pi * 186 * t) * np.exp(-t / 0.035) * 0.6)


def shaker(d=0.07):
    return noise(d, 5500, 12000) * env(d, 0.012, 0.022)


def wood(f=900, d=0.08):
    t = tt(d)
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.4 * t)) * np.exp(-t / 0.014)


def timpani(m, d=1.4):
    t = tt(d)
    f = hz(m)
    return (sine(f * (1 + 0.35 * np.exp(-t / 0.04))) * np.exp(-t / 0.42) + 0.8 * noise(d, 40, 260) * np.exp(-t / 0.12))


def cymbal(d=1.6, rise=0.005):
    t = tt(d)
    return noise(d, 3500, 14000) * np.minimum(t / rise, 1) ** 2 * np.exp(-np.maximum(t - rise, 0) / 0.42)


# ------------------------------------------------------------ the bicycle and the birds
def strike(f, d=0.6):
    t = tt(d)
    x = 0
    for r, a, dec in ((1.0, 1.0, 0.30), (1.504, 0.35, 0.18), (2.76, 0.55, 0.13), (5.40, 0.22, 0.05)):
        x = x + a * np.sin(2 * np.pi * f * r * t + rng.uniform(0, 6)) * np.exp(-t / dec)
    return x * env(d, 0.001, None, 0.05)


def bell(at, gain=0.16, pan=-0.25):
    for k in range(2):
        for j in range(6):
            put(strike(2210 * (1.004 if j % 2 else 1.0), 0.55 if (k and j == 5) else 0.16), at + k * 0.19 + j * 0.021,
                gain * (0.55 + 0.45 * (j == 0)), pan, 0.22)


def flap(at, strength, pan=0.0):
    d = 0.30
    t = tt(d)
    shape = np.exp(-((t - 0.11) / 0.058) ** 2)
    put((noise(d, 110, 620) + 0.25 * noise(d, 900, 2600)) * shape, at - 0.11, 0.30 * strength, pan, 0.08)


def bubbles(at, count, spread, gain):
    for _ in range(count):
        d = rng.uniform(0.03, 0.09)
        t = tt(d)
        f = rng.uniform(350, 1500)
        put(sine(f * (1 + 1.1 * t / d)) * np.sin(np.pi * t / d) ** 2, at + rng.uniform(0, spread) ** 1.0, gain * rng.uniform(0.3, 1),
            rng.uniform(-0.8, 0.8), 0.2)


def splash(at, size=1.0, pan=0.0):
    d = 2.2
    t = tt(d)
    body = noise(d, 90, 900) * np.exp(-t / 0.30) * np.minimum(t / 0.006, 1)
    spray = noise(d, 1200, 10000) * (np.exp(-t / 0.42) * np.minimum(t / 0.05, 1))
    rain = noise(d, 2500, 9000) * np.exp(-((t - 0.75) / 0.38) ** 2) * (0.35 + 0.65 * (rng.random(len(t)) > 0.72))
    thump = sine(38 + 55 * np.exp(-t / 0.07)) * np.exp(-t / 0.2)
    put(body * 0.75 + thump * 0.8, at, 0.55 * size, pan, 0.15)
    put(spray * 0.55 + rain * 0.22, at, 0.52 * size, pan * 0.6 + 0.15, 0.2)
    put(np.roll(spray, 3100) * 0.35, at, 0.35 * size, pan * 0.6 - 0.35, 0.2)
    bubbles(at + 0.12, int(50 * size), 1.0, 0.045)


def snap(at):
    d = 0.12
    t = tt(d)
    put(noise(d, 900, 6000) * np.exp(-t / 0.008) + sine(150 + 260 * np.exp(-t / 0.01)) * np.exp(-t / 0.03), at, 0.62, 0.15, 0.1)


def gulp(at, f0=430.0, gain=0.42):
    d = 0.24
    t = tt(d)
    f = f0 * np.exp(-t / 0.11) + 85 + 190 * np.exp(-((t - 0.17) / 0.03) ** 2)
    x = sine(f) + 0.35 * sine(2.02 * f) + 0.2 * noise(d, 200, 900)
    put(x * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7, at, gain, 0.1, 0.1)
    bubbles(at + 0.07, 5, 0.12, 0.05)


def slide(at, d, f0, f1, gain):
    t = tt(d)
    f = f0 * (f1 / f0) ** ((t / d) ** 1.25) * (1 + 0.016 * np.sin(2 * np.pi * 8.5 * t))
    put((sine(f) + 0.12 * sine(3 * f) + 0.06 * noise(d, 600, 3000)) * env(d, 0.03, None, 0.05), at, gain, -0.1, 0.2)


def boing(at):
    d = 0.8
    t = tt(d)
    f = 210 * (1 + 0.55 * np.sin(2 * np.pi * 17 * t) * np.exp(-t / 0.22)) + 60 * np.exp(-t / 0.1)
    put((sine(f) + 0.3 * sine(2 * f)) * np.exp(-t / 0.2) * env(d, 0.004), at, 0.22, 0.45, 0.2)


def scratch(at):
    d = 0.34
    t = tt(d)
    speed = np.interp(t, [0, 0.07, 0.13, 0.19, 0.27, 0.34], [1.3, -1.5, 1.1, -0.8, 0.25, 0.0])
    pos = np.cumsum(speed) / SR
    src = sum(np.sin(2 * np.pi * f * pos + p) for f, p in ((523, 0), (784, 1), (1047, 2), (1568, 3))) / 4
    grit = band(rng.standard_normal(len(t)), 700, 4200)
    grit /= np.abs(grit).max()
    put((src * 0.7 + grit * 0.8) * np.minimum(np.abs(speed), 1) * env(d, 0.004), at, 0.42, 0.0, 0.05)


def cricket(at, gain=0.045):
    for k in range(3):
        d = 0.045
        t = tt(d)
        put(np.sin(2 * np.pi * 4350 * t) * np.sin(2 * np.pi * 46 * t) ** 2 * np.sin(np.pi * t / d), at + k * 0.062, gain, 0.55, 0.3)


def whale_song(at, d, f0, f1, f2, gain, pan):
    t = tt(d)
    f = np.interp(t, [0, d * 0.45, d * 0.7, d], [f0, f1, f1 * 0.93, f2]) * (1 + 0.018 * np.sin(2 * np.pi * 4.2 * t))
    x = sine(f) + 0.45 * sine(2 * f) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.9 * t)) + 0.2 * sine(3.01 * f)
    put(x * np.sin(np.pi * t / d) ** 0.8, at, gain, pan, 0.9)


def strum(at, notes, gain=0.085, up=False, d=0.55, pan=-0.35):
    seq = notes[::-1] if up else notes
    for k, m in enumerate(seq):
        put(pluck(m, d), at + k * (0.009 if up else 0.014), gain * (0.75 if up else 1.0), pan + 0.06 * k, 0.12)


C, Am, F, G = [67, 72, 76, 79], [69, 72, 76, 81], [65, 69, 72, 77], [62, 67, 71, 79]
ROOT = {id(C): 48, id(Am): 45, id(F): 41, id(G): 43}


# ------------------------------------------------------------ score
def theme():
    """0 - 4.4: bouncy, curious."""
    beat = 0.47
    chords = [C, Am, F, G, C]
    for bar in range(5):
        ch = chords[bar]
        for k in range(2):
            at = 0.05 + (bar * 2 + k) * beat
            if at > 4.3:
                return
            put(bass(ROOT[id(ch)] + (7 if k else 0), 0.34), at, 0.23, 0, 0.05)
            put(kick(), at, 0.20 if bar else 0.12, 0, 0.03)
            strum(at + beat * 0.5, ch, 0.075)
            strum(at + beat * 0.75, ch, 0.05, True, 0.3)
            for s in range(4):
                put(shaker(), at + s * beat / 4, 0.030 if s % 2 else 0.048, 0.4, 0.05)
    mel = [(0.0, 76), (0.5, 79), (1.0, 84), (1.75, 83), (2.0, 81), (2.5, 76), (3.0, 72), (3.5, 76),
           (4.0, 77), (4.5, 81), (5.0, 84), (5.5, 81), (6.0, 79), (6.75, 77), (7.0, 74), (7.5, 79), (8.0, 84), (8.5, 88)]
    for b, m in mel:
        put(marimba(m), 0.05 + b * beat, 0.15, 0.2, 0.18)


def sneaky():
    """4.4 - 7.3: on tiptoe after the fish."""
    beat = 0.30
    walk = [48, 51, 53, 54, 55, 58]
    for k, m in enumerate(walk):
        at = 4.45 + k * beat
        put(bass(m, 0.2), at, 0.26, -0.1, 0.1)
        put(wood(760 if k % 2 else 1020), at + beat / 2, 0.075, 0.45, 0.15)
        put(pluck(m + 24, 0.16, 0.35), at, 0.11, -0.3, 0.15)
    for k, m in enumerate([72, 73, 74, 75, 76, 77, 78]):
        put(marimba(m, 0.2), 5.90 + k * 0.045, 0.07 + k * 0.012, 0.2, 0.15)
    slide(6.02, 0.22, 420, 1150, 0.07)
    # missed
    put(brass(55, 0.22, 0.02), 6.55, 0.13, -0.15, 0.1)
    put(brass(54, 0.55, 0.03) * (1 - 0.3 * np.sin(2 * np.pi * 7 * tt(0.55))), 6.80, 0.12, -0.15, 0.15)


def surf():
    """7.3 - 11.4: water-ski."""
    beat = 0.40
    chords = [C, C, F, F, G, G, Am, F, G, G]
    put(cymbal(1.0, 0.75), 6.98, 0.10, 0.2, 0.2)
    for k, ch in enumerate(chords):
        at = 7.72 + (k - 0) * beat
        if at > 11.2:
            break
        put(kick(), at, 0.38, 0, 0.03)
        put(snare(), at + beat / 2, 0.17, 0.05, 0.12)
        for s in range(4):
            put(shaker(), at + s * beat / 4, 0.05, 0.45, 0.04)
        for s, up in ((0, False), (0.5, True), (0.75, True)):
            strum(at + s * beat, ch, 0.085, up, 0.3)
        put(bass(ROOT[id(ch)], 0.2), at, 0.25, 0, 0.04)
        put(bass(ROOT[id(ch)] + 12, 0.17), at + beat / 2, 0.17, 0, 0.04)
    mel = [(0, 84, 0.5), (0.5, 88, 0.5), (1, 91, 1.0), (2, 89, 0.5), (2.5, 88, 0.5), (3, 86, 0.5), (3.5, 84, 0.5),
           (4, 86, 0.75), (4.75, 83, 0.25), (5, 91, 1.0), (6, 93, 0.5), (6.5, 91, 0.5), (7, 88, 0.5), (7.5, 89, 0.5)]
    for b, m, length in mel:
        put(whistle(m - 12, length * beat * 0.95, -1.0), 7.72 + b * beat, 0.085, 0.15, 0.25)
        put(marimba(m, 0.35), 7.72 + b * beat, 0.07, -0.1, 0.2)
    for k, m in enumerate([67, 71, 74, 79, 83, 86, 91]):  # the backflip
        put(marimba(m, 0.35), 10.62 + k * 0.075, 0.11, -0.3 + k * 0.1, 0.25)
    slide(10.60, 0.55, 340, 1250, 0.06)


def leviathan():
    """11.4 - 15.8: something very big."""
    t = tt(1.1)
    put(noise(1.1, 28, 120) * (t / 1.1) ** 2, 10.95, 0.55, 0, 0.1)
    put(cymbal(2.2, 0.9), 10.98, 0.16, 0, 0.3)
    put(timpani(36), TL.BREACH, 0.62, -0.2, 0.35)
    put(cymbal(2.4), TL.BREACH, 0.22, 0.2, 0.35)
    for start, d, notes in ((TL.BREACH, 0.95, (48, 55, 64, 72, 76)), (12.80, 0.75, (53, 60, 65, 69, 77)),
                            (13.52, 0.62, (55, 62, 67, 71, 79)), (TL.WHALE_DOWN, 1.65, (48, 55, 64, 67, 74, 84))):
        for k, m in enumerate(notes):
            put(brass(m, d + 0.2, 0.09), start, 0.052, -0.5 + k * 0.22, 0.45)
        put(bass(notes[0] - 12, d), start, 0.22, 0, 0.1)
    for k in range(10):  # roll into the landing
        put(timpani(43, 0.35), 13.45 + k * 0.064, 0.07 + 0.017 * k, -0.2, 0.3)
    put(timpani(31, 1.7), TL.WHALE_DOWN, 0.75, -0.2, 0.4)
    put(cymbal(2.0), TL.WHALE_DOWN, 0.2, -0.3, 0.35)
    whale_song(12.05, 1.35, 150, 330, 235, 0.085, -0.55)
    whale_song(13.15, 1.05, 270, 190, 120, 0.065, -0.4)
    for k, m in enumerate([72, 76, 79, 84]):
        put(marimba(m + 12, 0.5), 14.95 + k * 0.13, 0.08, 0.3, 0.35)


def the_snack():
    """15.8 - 18.9: scheming."""
    for k in range(5):
        put(wood(1250 if k % 2 == 0 else 930), 15.84 + k * 0.15, 0.085, 0.3 if k % 2 else -0.3, 0.18)
    d = 0.78
    t = tt(d)
    trem = brass(40, d, 0.4) * (0.55 + 0.45 * np.sin(2 * np.pi * (9 + 7 * t / d) * t))
    put(trem * (0.25 + 0.75 * t / d), 15.82, 0.17, 0, 0.2)
    slide(16.47, 0.20, 380, 1500, 0.055)
    put(timpani(41, 0.8), TL.CHOMP, 0.32, 0, 0.2)
    for k, m in enumerate((60, 64, 67)):
        strum(TL.CHOMP + 0.03, [m, m + 12], 0.07)
    boing(TL.CHOMP + 0.05)
    for k, m in enumerate([64, 62, 60, 59, 57, 55, 52, 48]):  # down it goes
        put(marimba(m + 12, 0.22), 17.70 + k * 0.095, 0.085, 0.4 - k * 0.1, 0.2)
    for b, m in ((0.0, 79), (0.12, 84)):
        put(marimba(m, 0.6), 18.55 + b, 0.15, 0.1, 0.3)
    strum(18.68, C, 0.085)


def stall():
    """18.9 - 22.7: silence, and then gravity."""
    scratch(TL.STOP - 0.03)
    cricket(19.62)
    cricket(20.02, 0.05)
    put(marimba(96, 0.25), 20.13, 0.075, 0.1, 0.35)  # one eye opens
    put(wood(620), 20.56, 0.09, -0.2, 0.25)  # the bicycle turns to us
    cricket(20.85, 0.04)
    put(marimba(98, 0.18), 21.06, 0.09, -0.2, 0.3)
    slide(TL.DROP, TL.SPLASH - TL.DROP - 0.02, 1750, 300, 0.17)


def lounge():
    """22.7 - 27: that is how it started."""
    beat = 0.55
    chords = [([60, 64, 69, 74], 48), ([57, 60, 64, 67], 45), ([60, 65, 69, 76], 41), ([59, 62, 65, 69], 43)]
    for k, (ch, root) in enumerate(chords):
        at = 22.85 + k * beat * 1.5
        if at > 26.0:
            break
        strum(at, ch, 0.095, d=1.0)
        strum(at + beat * 0.62, ch, 0.05, True, 0.4)
        strum(at + beat * 1.0, ch, 0.065, d=0.5)
        put(bass(root, 0.5), at, 0.22, 0, 0.1)
        put(bass(root + 7, 0.3), at + beat * 1.0, 0.16, 0, 0.1)
    for s in range(int((26.1 - 22.85) / (beat / 4))):
        put(shaker(0.09), 22.85 + s * beat / 4, 0.016 if s % 4 != 2 else 0.034, 0.4, 0.15)
    for at, m, d in ((22.88, 76, 0.38), (23.28, 79, 0.2), (23.50, 81, 0.62), (24.18, 79, 0.2), (24.40, 76, 0.45),
                     (24.90, 74, 0.2), (25.12, 76, 0.55)):
        put(whistle(m, d, -1.5), at, 0.105, 0.15, 0.35)
    strum(26.28, [60, 64, 69, 74, 79], 0.12, d=0.72)
    put(bass(36, 0.7), 26.28, 0.24, 0, 0.15)
    put(marimba(96, 0.5), 26.30, 0.10, 0.35, 0.45)  # the wink
    put(strike(3140, 0.6), 26.34, 0.045, 0.35, 0.45)


def sea():
    t = tt(TL.DURATION)
    key = [0, 4.4, 7.3, 8.4, 10.7, 11.5, 15.8, 18.9, 19.35, 21.25, 22.0, 22.7, 23.0, 27]
    swell = np.interp(t, key, [0.050, 0.045, 0.055, 0.085, 0.080, 0.060, 0.048, 0.048, 0.020, 0.018, 0.020, 0.050, 0.050, 0.050])
    wind = np.interp(t, key, [0.040, 0.034, 0.055, 0.110, 0.095, 0.048, 0.038, 0.038, 0.002, 0.004, 0.075, 0.006, 0.006, 0.006])
    for side, pan in ((0, -0.8), (1, 0.8)):
        lfo = 0.72 + 0.28 * np.sin(2 * np.pi * (0.23 + 0.05 * side) * t + side * 2)
        put(noise(TL.DURATION, 70, 700, 0.6) * swell * lfo * 2.2, 0, 0.8, pan, 0.02)
        put(noise(TL.DURATION, 350, 1500, 0.5) * wind * (0.75 + 0.25 * np.sin(2 * np.pi * 0.71 * t + side * 4)) * 1.8, 0, 0.75, pan, 0.02)
        hiss = np.interp(t, [8.2, 8.4, 10.55, 10.75], [0, 1, 1, 0])
        wob = 0.65 + 0.35 * np.abs(np.sin(2 * np.pi * 0.86 * t + side))
        put(noise(TL.DURATION, 1800, 8500) * hiss * wob, 0, 0.17, pan * 0.5 - 0.35, 0.05)
        laps = np.interp(t, [22.7, 23.0, 27], [0, 1, 1]) * np.abs(np.sin(2 * np.pi * 1.46 * t + side * 1.3)) ** 6
        put(noise(TL.DURATION, 600, 4200) * laps, 0, 0.045, pan * 0.6, 0.1)


def creatures():
    # wing beats follow the same phases as the picture
    for start, end, freq, phase0, strength in ((0.0, 2.3, 1.5, -1.75, 1.0), (2.3, 4.4, 1.5, -1.75, 0.30), (4.4, 7.3, 1.55, 0, 0.8),
                                               (7.3, 8.3, 1.75, 0, 0.4), (8.3, 11.4, 1.75, 0, 0.75), (11.4, 15.8, 1.85, 0, 0.95),
                                               (15.8, 18.9, 1.5, 0, 0.55), (18.9, 19.05, 1.5, 0, 0.7)):
        for k in range(60):
            at = (np.pi - phase0 + 2 * np.pi * k) / (2 * np.pi * freq)
            if start <= at < end:
                flap(at, strength * rng.uniform(0.85, 1.1), rng.uniform(-0.15, 0.15))
    for k in range(3):
        flap(TL.STOP + 0.10 + k * 0.035, 0.45)  # wings tucked away
    for k in range(5):
        flap(21.52 + k * 0.115, 0.85 + 0.05 * k)  # frantic
    for b in TL.BELLS:
        bell(b, 0.125 if b != TL.BELLS[-1] else 0.16)
    # the fish protests
    for at in (1.65, 5.35, 15.98):
        slide(at, 0.09, 1250, 1900, 0.028)
        slide(at + 0.11, 0.09, 1400, 2100, 0.024)
    snap(TL.LUNGE_MISS + 0.14)
    snap(TL.CHOMP + 0.02)
    gulp(TL.GULP[0], 330, 0.20)
    gulp(17.86, 520, 0.32)
    gulp(18.34, 260, 0.23)
    # water
    splash(TL.SKIM_TOUCH, 0.42, -0.45)
    splash(TL.SKIM_LEAVE - 0.12, 0.35, -0.45)
    put(kick(0.2), 11.2, 0.28, -0.2, 0.1)
    splash(TL.BREACH - 0.02, 0.85, -0.45)
    splash(TL.WHALE_DOWN - 0.06, 1.25, -0.4)
    splash(TL.SPLASH - 0.01, 1.35, 0.05)
    splash(TL.SPLASH + 0.15, 0.55, -0.35)
    # pedalling
    for k in range(int((27 - 22.9) / 0.34)):
        put(wood(2600, 0.03), 22.9 + k * 0.34, 0.022, -0.2, 0.15)
        put(wood(3300, 0.03), 22.9 + k * 0.34 + 0.11, 0.014, -0.2, 0.15)


def reverb(x, d=1.8):
    n = int(d * SR)
    t = np.arange(n) / SR
    out = np.zeros_like(x)
    for c in range(2):
        ir = band(rng.standard_normal(n), 180, 6500) * np.exp(-t / 0.42) * np.minimum(t / 0.012, 1)
        ir /= np.sqrt((ir ** 2).sum())
        size = len(x) + n
        out[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], size) * np.fft.rfft(ir, size), size)[:len(x)]
    return out


def main():
    theme()
    sneaky()
    surf()
    leviathan()
    the_snack()
    stall()
    lounge()
    sea()
    creatures()
    wet = reverb(send)
    # the cartoon silence has to be silent: cut tails when the record stops
    t = np.arange(N) / SR
    wet *= (1 - 0.9 * np.clip((t - TL.STOP) / 0.04, 0, 1) * np.clip((19.45 - t) / 0.05, 0, 1))[:, None]
    mix = dry + wet * 0.85
    for c in range(2):
        mix[:, c] = band(mix[:, c], 28, 17000, 0.4)
    mix /= np.percentile(np.abs(mix), 99.7)
    mix = np.tanh(mix * 0.72)
    mix *= 0.89 / np.abs(mix).max()
    fade = np.minimum(t / 0.012, 1) * np.clip((TL.DURATION - t) / 0.06, 0, 1)
    mix *= fade[:, None]
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    with wave.open(os.path.join(HERE, "out", "soundtrack.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print("wrote out/soundtrack.wav, rms", float(np.sqrt((mix ** 2).mean())))


main()
