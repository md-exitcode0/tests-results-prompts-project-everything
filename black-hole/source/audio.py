"""Original soundtrack, synthesised from scratch (no samples).

  blender -b --factory-startup --python audio.py
"""

import os
import wave

import numpy as np

SR = 48000
DUR = 15.0
N = int(SR * DUR)
FLARE = 10.2
rng = np.random.default_rng(11)
t = np.arange(N) / SR
HERE = os.path.dirname(os.path.abspath(__file__))


def env(points):
    x, y = zip(*points)
    return np.interp(t, x, y)


def noise(lo, hi, slope=0.0):
    """Band-limited stereo noise, shaped in the frequency domain."""
    out = []
    f = np.fft.rfftfreq(N, 1 / SR)
    gain = 1 / (1 + (lo / np.maximum(f, 1e-3)) ** 4) / (1 + (f / hi) ** 4)
    gain *= (np.maximum(f, 20.0) / 200.0) ** slope
    for _ in range(2):
        s = np.fft.irfft(np.fft.rfft(rng.standard_normal(N)) * gain, N)
        out.append(s / (np.std(s) + 1e-9))
    return np.stack(out, 1)


def mono(x, pan=0.0):
    return np.stack([x * np.sqrt(0.5 * (1 - pan)), x * np.sqrt(0.5 * (1 + pan))], 1) * 1.414


def organ(freq, detune=0.0017, partials=((1, 1.0), (2, 0.55), (3, 0.28), (4, 0.20), (6, 0.10), (8, 0.07))):
    left = np.zeros(N)
    right = np.zeros(N)
    for k, a in partials:
        ph = rng.uniform(0, 6.283, 2)
        left += a * np.sin(2 * np.pi * freq * k * (1 - detune) * t + ph[0])
        right += a * np.sin(2 * np.pi * freq * k * (1 + detune) * t + ph[1])
    return np.stack([left, right], 1) / 2.2


def window(a, b, rise=0.35, fall=0.45):
    return np.clip((t - a) / rise + 0.0, 0, 1) * np.clip((b - t) / fall + 1.0, 0, 1)


mix = np.zeros((N, 2))

# sub drone, present from the first frame
sub = (np.sin(2 * np.pi * 36.71 * t) + 0.6 * np.sin(2 * np.pi * 36.98 * t + 1.0)
       + 0.35 * np.sin(2 * np.pi * 73.42 * t) + 0.12 * np.sin(2 * np.pi * 110.1 * t))
mix += mono(sub * env([(0, 0.0), (0.12, 0.13), (6, 0.17), (10.0, 0.22), (10.12, 0.0), (10.2, 0.24), (13, 0.17), (14.6, 0.2), (14.95, 0.0), (15, 0)]))

# organ chords that climb towards the outburst
chords = [
    (0.0, 3.3, (146.83, 220.00, 293.66, 349.23)),      # Dm
    (3.3, 6.2, (116.54, 233.08, 293.66, 349.23)),      # Bb
    (6.2, 8.4, (98.00, 233.08, 293.66, 392.00)),       # Gm
    (8.4, 9.96, (110.00, 277.18, 329.63, 440.00)),     # A
    (10.2, 14.3, (73.42, 146.83, 293.66, 440.00, 587.33, 698.46)),
]
level = env([(0, 0.030), (3, 0.040), (6, 0.052), (9.9, 0.085), (10.1, 0.0), (10.2, 0.115), (12, 0.075), (14.3, 0.04), (15, 0)])
for a, b, notes in chords:
    w = window(a, b, 0.05 if a == FLARE else 0.4, 0.1 if b > 9.9 and b < 10.0 else 0.5)
    if b < 10.0 and b > 9.9:
        w = np.clip((t - a) / 0.4, 0, 1) * np.clip((b - t) / 0.08 + 1.0, 0, 1)
    if a == FLARE:
        w = np.clip((t - a) / 0.03, 0, 1) * np.clip((b - t) / 1.2 + 1.0, 0, 1)
    for f in notes:
        mix += organ(f) * (w * level)[:, None]

# ticking ostinato, doubling in urgency
pulse = np.zeros((N, 2))
step = 0.0
i = 0
while step < 9.95:
    note = (880.0, 659.26)[i % 2]
    if 3.3 <= step < 6.2:
        note = (932.33, 698.46)[i % 2]
    elif 6.2 <= step < 8.4:
        note = (932.33, 783.99)[i % 2]
    elif step >= 8.4:
        note = (880.0, 1108.73)[i % 2]
    k = int(step * SR)
    m = min(int(0.34 * SR), N - k)
    tt = np.arange(m) / SR
    blip = (np.sin(2 * np.pi * note * tt) + 0.3 * np.sin(4 * np.pi * note * tt)) * np.exp(-tt * 15) * np.minimum(tt / 0.004, 1)
    amp = np.interp(step, [0, 2, 6, 9.9], [0.030, 0.040, 0.060, 0.115])
    pulse[k:k + m] += mono(blip * amp, (-0.35, 0.35)[i % 2])[:]
    step += 0.40 if step < 6.2 else (0.27 if step < 8.4 else 0.15)
    i += 1
mix += pulse

# rumble and rock cracking while the planet comes apart
rumble = noise(25, 130, -0.8)
mix += rumble * env([(0, 0), (2.5, 0.0), (4.5, 0.055), (6.0, 0.12), (7.5, 0.07), (9.9, 0.045), (10.12, 0.0), (15, 0)])[:, None]
crack = np.zeros((N, 2))
for _ in range(240):
    at = float(np.clip(rng.normal(5.6, 1.05), 3.0, 8.6))
    k = int(at * SR)
    m = int(rng.uniform(0.012, 0.09) * SR)
    tt = np.arange(m) / SR
    burst = rng.standard_normal(m) * np.exp(-tt * rng.uniform(60, 220))
    burst = np.convolve(burst, np.ones(int(rng.integers(3, 18))) / 6.0, "same")
    amp = 0.13 * rng.uniform(0.2, 1.0) ** 2 * np.exp(-((at - 5.7) / 1.5) ** 2)
    crack[k:k + m] += mono(burst * amp, rng.uniform(-0.8, 0.8))
mix += crack

# air being siphoned away
hiss = noise(900, 5200, -0.3)
swirl = 0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(env([(0, 0.4), (6, 1.4), (10, 4.0), (15, 4.0)])) / SR)
mix += hiss * (env([(0, 0), (2.4, 0), (5.2, 0.017), (6.4, 0.030), (8.0, 0.010), (15, 0)]) * swirl)[:, None]

# riser into a gap of silence
for lo, hi, a in ((200, 700, 7.2), (600, 2200, 8.2), (1800, 7000, 9.0)):
    g = np.clip((t - a) / (10.08 - a), 0, 1) ** 2.4 * (t < 10.08)
    mix += noise(lo, hi) * (g * 0.080)[:, None]
sweep = np.sin(2 * np.pi * np.cumsum(env([(0, 110), (7.5, 110), (10.08, 880), (15, 880)])) / SR)
mix += mono(sweep * np.clip((t - 7.5) / 2.58, 0, 1) ** 2 * (t < 10.08) * 0.07)

# the outburst
d = np.maximum(t - FLARE, 0.0)
on = (t >= FLARE) * np.minimum(d / 0.004, 1)
freq = 26 + 84 * np.exp(-d * 3.2)
boom = np.sin(2 * np.pi * np.cumsum(freq * (t >= FLARE)) / SR) * np.exp(-d * 1.05) * on
mix += mono(np.tanh(boom * 2.2) * 0.52)
mix += noise(40, 2600, -0.7) * (on * np.exp(-d * 3.8) * 0.23)[:, None]
# jets
mix += noise(260, 3800, -0.45) * (on * np.exp(-d * 0.42) * (0.7 + 0.3 * np.sin(2 * np.pi * 11 * t)) * 0.040)[:, None]

# falling in: everything is sucked upwards, then nothing
pull = np.clip((t - 12.7) / 1.95, 0, 1) ** 3 * np.clip((14.72 - t) / 0.07, 0, 1)
mix += noise(150, 1500, -0.3) * (pull * 0.15)[:, None]
glide = np.sin(2 * np.pi * np.cumsum(env([(0, 300), (12.7, 300), (14.7, 52), (15, 40)])) / SR)
mix += mono(glide * pull * 0.14)


# hall reverb
def reverb(x, seconds=2.8, wet=0.34):
    m = int(seconds * SR)
    tt = np.arange(m) / SR
    out = np.zeros_like(x)
    size = 1
    while size < N + m:
        size *= 2
    for c in range(2):
        ir = rng.standard_normal(m) * np.exp(-tt * 2.5) * np.minimum(tt / 0.015, 1)
        ir = np.convolve(ir, np.ones(6) / 6, "same")
        ir /= np.sqrt(np.sum(ir ** 2))
        out[:, c] = np.fft.irfft(np.fft.rfft(x[:, c], size) * np.fft.rfft(ir, size), size)[:N]
    return x * (1 - wet * 0.35) + out * wet


mix = reverb(mix)
# duck to silence for the beat before the boom and for the black at the end
mix *= env([(0, 0), (0.03, 1), (10.06, 1), (10.11, 0.06), (10.185, 0.06), (10.2, 1),
            (14.70, 1), (14.86, 0.05), (15, 0.0)])[:, None]
mix -= mix.mean(0)
mix = np.tanh(mix * 1.55)
mix *= 0.89 / np.max(np.abs(mix))

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
path = os.path.join(HERE, "out", "soundtrack.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("wrote", path)
