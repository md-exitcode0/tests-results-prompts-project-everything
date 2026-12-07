"""Smaller turtles with their own little biomes."""
import numpy as np

import arch
import nature
from pal import P
from town import Town, fbm
import turtle


class Mini(Town):
    full_water = False

    def __init__(self, shell, kind, seed):
        super().__init__(shell, seed=seed)
        self.kind = kind

    def pond(self, cx, cy, rx, ry, depth=5.0):
        dq = np.sqrt(((self.X - cx) / rx) ** 2 + ((self.Y - cy) / ry) ** 2)
        bank = np.clip((dq - 0.8) / 0.55, 0, 1)
        self.H[:] = self.H * bank + (-depth) * (1 - bank)
        self.L[dq <= 0.82] = 3

    def tree(self, kind, x, y, r=6):
        rng = self.rng
        g = {"sakura": lambda: nature.sakura(rng, int(rng.integers(20, 30))), "maple": lambda: nature.broadleaf(rng, "maple", 22),
             "ginkgo": lambda: nature.broadleaf(rng, "ginkgo", 22), "pine": lambda: nature.pine(rng, int(rng.integers(26, 38))),
             "willow": lambda: nature.willow(rng, 24), "bamboo": lambda: nature.bamboo(rng, 7, 34),
             "lantern": lambda: nature.lantern_tree(rng), "shrub": lambda: nature.shrub(rng, "hydr"),
             "crystal": lambda: nature.crystal_cluster(rng, int(rng.integers(4, 8)), int(rng.integers(18, 34))),
             "mush": lambda: nature.mushroom(rng), "flower": lambda: nature.flower_patch(rng, 5)}[kind]()
        i, j = self.ix(x, y)
        if not self.inner[i, j] or self.L[i, j] == 3 or self.occ[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1].any():
            return False
        self.put(g, x, y, rot=int(rng.integers(0, 4)), flat=False, z=int(round(self.H[i, j])), core=(r, r))
        return True

    def scatter(self, kinds, n, rmax=0.82, r=6, hole=None):
        rng, sh = self.rng, self.sh
        got, tries = 0, 0
        while got < n and tries < n * 40:
            tries += 1
            a = rng.uniform(0, 2 * np.pi); rr = rmax * np.sqrt(rng.random())
            x, y = sh.A * rr * np.cos(a), sh.B * rr * np.sin(a)
            if hole and np.hypot(x - hole[0], y - hole[1]) < hole[2]:
                continue
            if self.tree(kinds[int(rng.integers(0, len(kinds)))], x, y, r):
                got += 1

    def run(self):
        rng, sh, k = self.rng, self.sh, self.kind
        self.H += (fbm(self.H.shape, 24, rng) - 0.5) * 3.0
        self.plan_mini = True
        if k == "garden":
            self.pond(32, 24, 16, 12)
            pg = arch.mini_pagoda(); self.put(pg, -22, -4, flat=True)
            self.L[self.disc(-22, -4, 30) & (self.L != 3)] = 2
            for x in (34, 54):
                self.put(arch.torii(16, 14), x, -26, rot=1, flat=False, z=int(self.H[self.ix(x, -26)]), core=(16, 8))
            self.paint_line([(70, -26), (20, -26), (-8, -6)], 4, 1)
            for p in ((20, -48), (-56, 20), (-50, -40)):
                self.put(arch.house(rng, 14, 11, 1), p[0], p[1], rot=int(rng.integers(0, 4)), flat=True, core=(16, 14))
            self.put(arch.arch_bridge(26, 8), 32, 24, rot=1, z=-3, flat=False)
            self.scatter(["sakura"] * 5 + ["maple", "ginkgo", "shrub", "flower", "flower"], 24, r=8)
        elif k == "light":
            self.put(arch.lighthouse(76), 8, 0, flat=True, core=(26, 26))
            self.put(arch.house(rng, 16, 12, 1, "blue"), -34, 24, rot=1, flat=True, core=(18, 18))
            self.put(arch.house(rng, 14, 11, 1, "brown"), -30, -30, rot=0, flat=True, core=(16, 14))
            self.paint_line([(8, 0), (-20, 10), (-34, 24)], 4, 1)
            self.put(arch.dock(46, 9), 30, -56, rot=0, z=-1, flat=False, core=(48, 12))
            self.scatter(["pine"] * 6 + ["shrub", "flower", "sakura", "bamboo"], 22, r=7)
        elif k == "crystal":
            self.pond(0, 0, 20, 14, 5.0)
            self.put(arch.shrine(rng), -40, 6, flat=True)
            self.scatter(["crystal"] * 6 + ["mush"] * 12 + ["lantern"] * 2, 36, r=6, hole=(0, 0, 25))
        else:  # babies
            if k == "b1":
                self.put(arch.house(rng, 12, 10, 1), -6, -2, rot=0, flat=True, core=(12, 12))
                self.scatter(["sakura", "shrub", "flower"], 5, r=7, hole=(-6, -2, 14))
            elif k == "b2":
                self.tree("sakura", 0, 0, 10)
                self.put(arch.stone_lantern(9), 14, 6, flat=False, z=int(self.H[self.ix(14, 6)]))
                self.scatter(["shrub", "flower", "flower", "rock" if False else "shrub"], 5, r=5, hole=(0, 0, 12))
            else:
                self.put(arch.shrine(rng), 0, 0, flat=True)
                self.scatter(["pine", "shrub", "bamboo", "flower"], 6, r=7, hole=(0, 0, 18))
        self.build_terrain()
        self.commit()


KINDS = {
    "garden": dict(A=104, B=90, D=40, zhi=96, S=0.7), "light": dict(A=96, B=84, D=36, zhi=118, S=0.66), "crystal": dict(A=90, B=78, D=36, zhi=64, S=0.62),
    "b1": dict(A=46, B=40, D=20, zhi=44, S=0.33), "b2": dict(A=44, B=38, D=18, zhi=52, S=0.31), "b3": dict(A=48, B=42, D=20, zhi=60, S=0.34),
}


def make(kind, seed):
    p = KINDS[kind]
    sh = turtle.Shell(p["A"], p["B"], p["D"], p["zhi"], seed=seed)
    sh.vines(int(p["A"] * 0.5), np.random.default_rng(seed))
    Mini(sh, kind, seed).run()
    return sh, p
