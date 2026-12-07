"""Chunky voxel clouds with flat bellies, plus a distant mountain and floating rocks."""
import numpy as np

from pal import P
from vox import Grid


def cloud(rng, R):
    S = int(R * 3.0) + 12
    g = Grid(S, S, int(R * 1.6) + 10)
    c = S / 2
    n = int(rng.integers(5, 10))
    for _ in range(n):
        o = rng.normal(0, R * 0.55, 2)
        r = rng.uniform(0.45, 0.85) * R
        z = r * 0.55 + rng.uniform(0, R * 0.35)
        g.ball((c + o[0], c + o[1], z + 3), (r * 1.15, r * 1.0, r * 0.75), P["cloud"])
    # flat belly: shave below a plane, tint the underside
    base = 4
    g.m[:, :, :base] = 0
    low = g.m[:, :, base:base + 3]
    low[(low > 0)] = P["cloud3"]
    mid = g.m[:, :, base + 3:base + 6]
    mid[(mid > 0) & (rng.random(mid.shape) < 0.5)] = P["cloud2"]
    return g


def mountain(rng, R=100, Hh=110):
    g = Grid(2 * R + 8, 2 * R + 8, Hh + 8)
    X = (np.arange(g.shape[0]) + 0.5 - g.shape[0] / 2)[:, None]
    Y = (np.arange(g.shape[1]) + 0.5 - g.shape[1] / 2)[None, :]
    r = np.hypot(X, Y)
    n = np.zeros(r.shape)
    for k, sc in enumerate((18, 9, 4)):
        gx = int(r.shape[0] / sc) + 3
        a = rng.random((gx, gx))
        u = np.arange(r.shape[0]) / sc
        i0 = u.astype(int); f = u - i0
        n += (a[i0][:, i0] * (1 - f)[None, :] + a[i0][:, i0 + 1] * f[None, :]) * (1 - f)[:, None] * 0 + 0
    h = Hh * np.clip(1 - r / R, 0, 1) ** 1.35 * (0.9 + 0.2 * np.sin(np.arctan2(Y, X) * 7 + r * 0.08))
    z = np.arange(g.shape[2])[None, None, :]
    mask = z < h[..., None]
    g.m[mask] = P["mount"]
    top = mask & (z >= (h[..., None] - 2.5))
    g.m[top & (z > Hh * 0.62)] = P["mount_snow"]
    dark = mask & (((z // 6) % 2) == 0) & (z <= Hh * 0.62)
    g.m[dark] = P["mount_dark"]
    return g


def floating_rock(rng, R=40):
    S = int(R * 2.4) + 10
    g = Grid(S, S, int(R * 1.6) + 30)
    c = S / 2
    zc = R * 1.0 + 10
    X = (np.arange(S) + 0.5 - c)[:, None, None]
    Y = (np.arange(S) + 0.5 - c)[None, :, None]
    Z = (np.arange(g.shape[2]) + 0.5 - zc)[None, None, :]
    r = np.sqrt(X ** 2 + Y ** 2) / R
    prof = np.clip(1 - r ** 2, 0, 1)
    under = -R * 0.9 * (1 - r) ** 1.2 * (0.8 + 0.4 * np.sin(np.arctan2(Y, X) * 5))
    mask = (r < 1) & (Z > under) & (Z < 4)
    g.m[mask] = P["rock"]
    top = mask & (Z > 1.5)
    g.m[top] = P["grass"]
    g.m[mask & (Z <= 1.5) & (Z > -2)] = P["soil"]
    return g
