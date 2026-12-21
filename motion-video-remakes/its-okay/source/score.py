"""Run python score.py OUTPUT.wav. All voices are oscillators and seeded noise."""

import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
STEP = 5625  # 128 bpm, sixteenth
N = 927 * 800
TAU = 2 * np.pi
sin = np.sin
exp = np.exp


def phase(hz):
    return np.cumsum(hz) * TAU / SR


def filt(x, freq, kind="highpass"):
    return signal.sosfilt(signal.butter(2, freq, kind, fs=SR, output="sos"), x, axis=0)


def unit(x):
    return x / max(0.0001, np.sqrt(np.mean(x * x)))


def sound(t, f, voice, turn):
    """Phase distortion, unison stacks and a glottal pulse/formant bank."""
    u = t / t[-1]
    if voice == "square":
        p = phase(f * (1 - 0.23 * exp(-t * 170) + 0.005 * sin(t * 74)))
        return 0.46 * np.tanh(8 * sin(p)) + 0.055 * sin(7 * p)
    if voice == "glass":
        p = phase(f * (1 + 1.7 * exp(-t * 95) - 0.18 * u * u))
        return 0.56 * sin(p + 2.6 * exp(-t * 32) * sin(p * 3.01)) * exp(-u * 1.3)
    if voice == "stack":

        def saw(detune):
            p = phase(f * detune * (1 + 0.16 * exp(-t * 68) - 0.09 * u**6))
            return (p / np.pi) % 2 - 1

        return np.tanh(sum(saw(d) for d in [1, 1.5, 2, 2.52, 3, 4, 5.04]) * 0.76)
    if voice == "jaw":
        p = phase(f * (1 + 0.54 * exp(-u * 8) - 0.46 * u + 0.027 * sin(t * 47)))
        q = (0.5 + 0.5 * np.cos(u * np.pi * (1 + turn % 3))) ** 1.45
        throat = 0
        for h in range(2, 48):
            weight = (
                exp(-(((h * f - 380 - 575 * q) / 190) ** 2))
                + 0.69 * exp(-(((h * f - 2110 + 920 * q) / 255) ** 2))
                + 0.44 * exp(-(((h * f - 2560 - 660 * q) / 420) ** 2))
            )
            throat += sin(h * p + 0.22 * sin(p * 2)) * weight
        return np.tanh(throat * 0.74 + 0.4 * sin(p))
    bend = (1 + 2.5 * exp(-t * 84)) * (1 - 0.68 * u**1.35)
    p = phase(f * bend)
    index = 2 + 10 * (0.5 + 0.5 * sin(7 * u + turn)) ** 2
    return np.tanh(2.5 * sin(3 * p + index * sin(4 * p + 0.9 * sin(9 * p))))


def render():
    rng = np.random.default_rng(785)
    drums = np.zeros((N, 2))
    bus = np.zeros_like(drums)
    duck = np.ones(N)

    def drop(step, x, dest=bus, pan=0):
        a = 2000 + round(step * STEP)
        b = min(N, a + len(x))
        edge = np.minimum(
            1, np.minimum(np.arange(len(x)) / 54, np.arange(len(x))[::-1] / 180)
        )
        dest[a:b] += (x[: b - a] * edge[: b - a])[:, None] * np.sqrt([1 - pan, 1 + pan])

    def clock(steps):
        return np.arange(round(steps * STEP)) / SR

    def fizz(pos, steps, gain, reverse=False):
        t = clock(steps)
        for pan in (-0.92, 0.92):
            y = filt(rng.normal(size=len(t)), [3800, 13800], "bandpass")
            y *= exp(-2.9 * t / t[-1])
            drop(pos, gain * (y[::-1] if reverse else y), pan=pan)

    def synth(pos, length, voice, hz, gain=0.36):
        t = clock(length)
        if voice == "square":
            drop(pos, gain * unit(sound(t, hz, voice, pos)))
            return
        for side in (-1, 1):
            y = sound(t, hz * (1 + side * 0.006), voice, int(pos))
            y = filt(y, 238)
            y += 0.47 * filt(y, 2350)
            drop(pos, unit(y) * gain * 0.66, pan=side * 0.82)

    # Snare shell, split clap and short falling kick. The last snare has no kick.
    for beat in range(32):
        pos = beat * 4
        t = clock(1.32)
        a = 2000 + pos * STEP
        duck[a : a + len(t)] = np.interp(
            t, [0, 0.066, 0.1, 0.146], [0.025, 0.025, 0.63, 1]
        )
        if beat != 31:
            p = phase(49 + 98 * exp(-t * 29) + 1100 * exp(-t * 530))
            kick = np.tanh(2.6 * sin(p)) * np.interp(
                t, [0, 0.07, 0.105, 0.134], [1, 1, 0.74, 0]
            )
            drop(
                pos, 1.05 * kick + 0.44 * rng.normal(size=len(t)) * exp(-t * 400), drums
            )
        if beat % 2:
            drop(pos, 0.97 * sin(phase(141 + 168 * exp(-t * 62))) * exp(-t * 12), drums)
            for side in (-1, 1):
                c = filt(rng.standard_normal(len(t)), [1350, 12300], "bandpass")
                env = (
                    exp(-18 * t)
                    + 0.4 * exp(-abs(t - 0.013) * 231)
                    + 0.37 * exp(-abs(t - 0.029) * 185)
                )
                drop(pos, 0.47 * c * env, drums, side * 0.74)
            fizz(pos + 0.45, 1.72, 0.235)

    # Four pairs of call and answer bars. Bass drops out under the chip notes.
    for j in range(4):
        b = 32 * j
        last = j == 3
        for at, long, hz, fall in [
            (0, 2.17, 48, 0.35),
            (4, 3.13, 48, 0.18 if j % 2 else 0),
            (10, 1.96, 94, 0.53),
            (13, 2.96, 92, 0.4),
            (17, 2.93, 76 if not j % 2 else 81, 0.12),
            (21, 1.24, 76, 0.08),
            (24, 2.23, 78, 0.08),
        ]:
            t = clock(long)
            p = phase(hz * (1 - fall * (t / t[-1]) ** 2))
            drop(b + at, 0.83 * sin(p) + 0.094 * sin(2 * p), bus)
        fizz(b + 0.94, 1.3, 0.36)
        synth(b + 0.88, 1.25, "stack", 145, 0.31)
        synth(b + 2.18, 1.36, "square", 916, 0.34)
        synth(b + 4.5, 2.56, "stack", 169 if j < 2 else 192, 0.34)
        synth(b + 7.03, 0.86, "square", 515, 0.29)
        synth(b + 8.91, 0.93, "jaw", 149, 0.36)
        if j >= 2:
            for i in range(3):
                fizz(b + 9.94 + i * 0.33, 0.29, 0.4)
        else:
            synth(b + 10.16, 0.62, "drop", 243, 0.31)
        fizz(b + 10.84, 1.15, 0.39, True)
        synth(b + 10.91, 1.05, "stack", 143, 0.27)
        synth(b + 12.66, 2.96, "jaw", 121 if j % 2 else 189, 0.385)
        synth(b + 13.18, 1.93, "drop", 317 if j % 2 else 231, 0.18)
        if j % 2:
            synth(b + 15.05, 0.72, "stack", 204, 0.31)
        else:
            synth(b + 16.95, 0.75, "glass", 573, 0.29)
        synth(
            b + (16.86 if j % 2 else 17.78),
            3.09 if j % 2 else 2.16,
            "stack",
            226 if j % 2 else 152,
            0.38,
        )
        fizz(b + 17.81, 2.09, 0.21)
        synth(b + 20.65, 1.31, "stack", 193, 0.34)
        if not j % 2:
            synth(b + 22, 0.83, "glass", 1527, 0.4)
            synth(b + 22.96, 0.94, "stack", 131, 0.29)
            drop(b + 23, 0.74 * sin(TAU * 76 * clock(1)))
            for i in range(4):
                synth(
                    b + 24.86 + i * 0.49,
                    0.35,
                    "drop" if j == 0 else "glass",
                    188 + i * 89,
                    0.29,
                )
                fizz(b + 24.86 + i * 0.49, 0.38, 0.31)
            synth(b + 26.93, 0.92, "jaw", 176, 0.395)
            synth(b + 28.64, 1.29, "stack", 113, 0.345)
            synth(b + 29.94, 2.01, "jaw" if not j else "drop", 181, 0.39)
            drop(b + 30, 0.76 * sin(TAU * (50 if not j else 99) * clock(1.96)))
        else:
            synth(b + 22, 0.86, "square", 1040, 0.28)
            synth(b + 22.91, 0.96, "jaw", 148, 0.38)
            synth(b + 24.88, 1.11, "stack", 240, 0.34)
            if not last:
                synth(b + 26, 0.81, "glass", 1664, 0.41)
                synth(b + 26.85, 1.12, "drop", 374, 0.36)
                drop(b + 28, 0.75 * sin(phase(101 * exp(-clock(2) * 0.92))))
                synth(b + 28.62, 2.91, "jaw", 173, 0.41)
                synth(b + 29.33, 2.55, "drop", 302, 0.23)
            else:
                for i in range(6):
                    synth(b + 26 + 0.32 * i, 0.308, "jaw", 130 + i * 24, 0.33)
                    fizz(b + 26 + 0.32 * i, 0.3, 0.24)
                for i, f in enumerate([875, 984, 1171]):
                    synth(b + 28.92 + i, 1, "stack", f / 4, 0.395)
                synth(128, 0.91, "drop", 154, 0.083)
                synth(129, 2.49, "jaw", 184, 0.41)
                synth(129.76, 1.71, "square", 914, 0.185)

    # Very short asymmetric returns; keep low bass centred and the edits hard.
    for lag in (653, 1097, 1519):
        bus[lag:] += 0.109 * filt(bus[:-lag, ::-1], 600)
    mix = filt(drums + bus * duck[:, None], 27)
    # Bring up the stereo fizz and clap transients without hardening the chip lead.
    air = signal.sosfiltfilt(
        signal.butter(2, 3400, "highpass", fs=SR, output="sos"), mix, axis=0
    )
    mix = np.tanh(1.57 * mix + 1.45 * air)
    mix = signal.sosfiltfilt(signal.butter(10, 14900, fs=SR, output="sos"), mix, axis=0)
    mix *= np.minimum(1, np.arange(N)[::-1, None] / 480)
    # Linked intersample limiter, 1 ms look-ahead and short smoothed release.
    from scipy.ndimage import maximum_filter1d, uniform_filter1d

    mix = np.clip(mix, -1, 1)
    peak = abs(signal.resample_poly(mix, 4, 1, axis=0)).reshape(N, 8).max(axis=1)
    gain = 1 / maximum_filter1d(peak.clip(min=1), 193)
    gain = uniform_filter1d(gain, 143)
    return np.rint(28600 * mix * gain[:, None]).astype(np.int16)


if __name__ == "__main__":
    wavfile.write(sys.argv[1], SR, render())
