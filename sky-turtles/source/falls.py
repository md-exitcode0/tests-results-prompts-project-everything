"""Long hanging waterfalls (animated by shader) and rising mist."""
import numpy as np

from pal import P
from vox import Grid


def long_fall(width=9, length=320, seed=0):
    rng = np.random.default_rng(seed)
    g = Grid(width + 14, 14, length + 12)
    cx, cy = g.shape[0] // 2, g.shape[1] // 2
    for z in range(length):
        u = z / length
        w = width * (1 + 0.35 * u) / 2 + rng.normal(0, 0.45)
        th = 2.5 + 2.5 * u
        for x in range(int(cx - w - 2), int(cx + w + 3)):
            if abs(x + 0.5 - cx) <= w:
                for y in range(int(cy - th), int(cy + th) + 1):
                    if abs(y + 0.5 - cy) <= th:
                        g.m[x, y, length + 11 - z] = P["fall1"] if rng.random() < 0.5 else P["fall2"]
    g.ball((cx, cy, 12), (width * 0.9, 7, 6), P["foam"], fuzz=0.5)
    g.origin = (cx, cy)
    return g
