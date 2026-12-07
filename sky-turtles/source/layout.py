"""Pure-numpy layout of the cloud sea (shared by the renderer and the path checker)."""
import math
import numpy as np

RADII = (14, 20, 26, 34, 44, 56)
NAMES = ["cloud_%d_%d" % (i, v) for i in range(6) for v in range(2)]


def cloud_layout(seed=5):
    rng = np.random.default_rng(seed)
    out = []

    def spawn(n, rmin, rmax, zlo, zhi, scales):
        for _ in range(n):
            a = rng.uniform(0, 2 * math.pi)
            r = rmin + (rmax - rmin) * math.sqrt(rng.random())
            sc = float(rng.choice(scales))
            idx = int(rng.integers(0, 12))
            rot = int(rng.integers(0, 4)) * math.pi / 2
            out.append((NAMES[idx], (r * math.cos(a), r * math.sin(a), float(rng.uniform(zlo, zhi))), rot, sc, RADII[idx // 2]))

    spawn(700, 250, 1900, -330, -270, [1, 1, 1.5, 2])
    spawn(500, 1700, 5200, -360, -250, [2, 3, 3, 4])
    spawn(500, 4800, 9000, -420, -220, [5, 6, 7])
    spawn(60, 300, 1500, -250, -150, [1, 1.5])
    spawn(40, 400, 2600, 60, 320, [1, 1.5, 2])
    return out
