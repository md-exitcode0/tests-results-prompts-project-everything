"""Lay out a whole town on a turtle's shell: terrain, rivers, streets, houses, groves and props."""
import numpy as np

import arch
import nature
from pal import P
from vox import Grid

WATER_STILL = [P["water"], P["water_deep"], P["water_light"], P["foam"], P["lily"], P["lotus"]]
WATER_FALL = [P["fall1"], P["fall2"], P["fall3"]]


def smooth_noise(shape, scale, rng):
    nx, ny = shape
    gx, gy = int(nx / scale) + 3, int(ny / scale) + 3
    r = rng.random((gx, gy))
    u = np.arange(nx) / scale
    v = np.arange(ny) / scale
    i0, j0 = u.astype(int), v.astype(int)
    fu = u - i0
    fv = v - j0
    fu = fu * fu * (3 - 2 * fu)
    fv = fv * fv * (3 - 2 * fv)
    a = r[i0][:, j0] * (1 - fv) + r[i0][:, j0 + 1] * fv
    b = r[i0 + 1][:, j0] * (1 - fv) + r[i0 + 1][:, j0 + 1] * fv
    return a * (1 - fu[:, None]) + b * fu[:, None]


def fbm(shape, scale, rng, octaves=4):
    out = np.zeros(shape)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * smooth_noise(shape, scale / (2 ** o), rng)
        tot += amp
        amp *= 0.5
    return out / tot


def polyline(pts, step=1.0):
    pts = np.asarray(pts, float)
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        n = max(int(np.linalg.norm(b - a) / step), 1)
        for k in range(n):
            out.append(a + (b - a) * k / n)
    out.append(pts[-1])
    return np.array(out)


def ellipse_pts(c, rx, ry, n=48, a0=0.0, a1=2 * np.pi):
    a = np.linspace(a0, a1, n)
    return np.stack([c[0] + rx * np.cos(a), c[1] + ry * np.sin(a)], 1)


class Town:
    def __init__(self, shell, seed=1, density=1.0, mountain=True, scale=1.0):
        self.sh = shell
        self.g = shell.g
        self.rng = np.random.default_rng(seed)
        self.dens = density
        nx, ny = self.g.shape[:2]
        self.nx, self.ny = nx, ny
        self.X = (np.arange(nx) + 0.5 - shell.ox)[:, None] + np.zeros((1, ny))
        self.Y = (np.arange(ny) + 0.5 - shell.oy)[None, :] + np.zeros((nx, 1))
        self.r = shell.r
        self.H = np.zeros((nx, ny))
        self.L = np.zeros((nx, ny), np.uint8)  # 0 grass 1 path 2 gravel 3 water 4 rock 5 plaza
        self.occ = np.zeros((nx, ny), bool)
        self.placed = []  # (grid, ix, iy, z_base)
        self.falls_at = []  # rim exits: (x, y, dir)
        self.inner = self.r < 0.885

    # ------------------------------------------------------------ helpers
    def ix(self, x, y):
        return int(round(x + self.sh.ox)), int(round(y + self.sh.oy))

    def disc(self, cx, cy, rad):
        return (self.X - cx) ** 2 + (self.Y - cy) ** 2 <= rad * rad

    def paint_line(self, pts, width, code, soft=False):
        pts = polyline(pts, 0.8)
        for p in pts:
            i, j = self.ix(*p)
            w = int(width / 2) + 1
            x0, x1, y0, y1 = max(i - w, 0), min(i + w + 1, self.nx), max(j - w, 0), min(j + w + 1, self.ny)
            sub = ((self.X[x0:x1, y0:y1] - p[0]) ** 2 + (self.Y[x0:x1, y0:y1] - p[1]) ** 2) <= (width / 2) ** 2
            self.L[x0:x1, y0:y1][sub & self.inner[x0:x1, y0:y1]] = code

    def reserve(self, x0, y0, x1, y1):
        i0, j0 = self.ix(x0, y0)
        i1, j1 = self.ix(x1, y1)
        self.occ[max(i0, 0):i1 + 1, max(j0, 0):j1 + 1] = True

    def free(self, x0, y0, x1, y1, allow_road=False):
        i0, j0 = self.ix(x0, y0)
        i1, j1 = self.ix(x1, y1)
        if i0 < 0 or j0 < 0 or i1 >= self.nx or j1 >= self.ny:
            return False
        sl = (slice(i0, i1 + 1), slice(j0, j1 + 1))
        if not self.inner[sl].all() or self.occ[sl].any():
            return False
        if (self.L[sl] == 3).any() or (self.L[sl] == 4).any():
            return False
        if not allow_road and (self.L[i0 + 2:i1 - 1, j0 + 2:j1 - 1] == 1).any():
            return False
        h = self.H[sl]
        return h.max() - h.min() <= 4.2

    def ground(self, x0, y0, x1, y1):
        i0, j0 = self.ix(x0, y0)
        i1, j1 = self.ix(x1, y1)
        return int(round(float(np.median(self.H[i0:i1 + 1, j0:j1 + 1]))))

    def put(self, g, cx, cy, rot=0, flip=False, z=None, flat=True, core=None):
        m = g.m
        if flip:
            m = m[::-1]
        m = np.rot90(m, rot, axes=(0, 1))
        o = Grid(*m.shape)
        o.m = np.ascontiguousarray(m)
        hx, hy = o.shape[0] // 2, o.shape[1] // 2
        i, j = self.ix(cx, cy)
        zz = self.ground(cx - hx, cy - hy, cx + hx, cy + hy) if z is None else z
        if flat:
            fx0, fx1 = max(i - hx, 0), min(i - hx + o.shape[0], self.nx)
            fy0, fy1 = max(j - hy, 0), min(j - hy + o.shape[1], self.ny)
            foot = (o.m[:, :, :3] > 0).any(2)[fx0 - (i - hx):fx1 - (i - hx), fy0 - (j - hy):fy1 - (j - hy)]
            self.H[fx0:fx1, fy0:fy1] = np.where(foot, zz, self.H[fx0:fx1, fy0:fy1])
            self.L[fx0:fx1, fy0:fy1] = np.where(foot & (self.L[fx0:fx1, fy0:fy1] == 1), 0, self.L[fx0:fx1, fy0:fy1])
        self.placed.append((o, i - hx, j - hy, zz))
        ex, ey = (o.shape[0], o.shape[1]) if core is None else ((core[0], core[1]) if rot % 2 == 0 else (core[1], core[0]))
        self.occ[max(i - ex // 2, 0):i + (ex + 1) // 2, max(j - ey // 2, 0):j + (ey + 1) // 2] = True

    # ------------------------------------------------------------ plan
    def plan(self):
        rng, sh = self.rng, self.sh
        X, Y, H, L = self.X, self.Y, self.H, self.L
        n = fbm(H.shape, 38, rng)
        H += (n - 0.5) * 5.0
        # the pagoda hill
        P0 = (-15, 0)
        d = np.sqrt((X - P0[0]) ** 2 + (Y - P0[1]) ** 2)
        H += 11 * np.clip(1 - np.clip(d - 34, 0, None) / 52, 0, 1) ** 1.5
        # the big mountain with the waterfall (south-west)
        M1 = (-118, -66)
        d1 = np.sqrt((X - M1[0]) ** 2 + (Y - M1[1]) ** 2 * 1.15)
        nz = fbm(H.shape, 16, rng)
        m1 = np.clip(1 - d1 / 64, 0, 1)
        H += 84 * m1 ** 1.15 * (0.78 + 0.5 * nz)
        # shrine hill (north-west)
        M2 = (-112, 88)
        d2 = np.sqrt((X - M2[0]) ** 2 + (Y - M2[1]) ** 2)
        m2 = np.clip(1 - d2 / 44, 0, 1)
        H += 46 * m2 ** 1.1 * (0.85 + 0.3 * nz)
        # terrace the mountains into strata
        for m in (m1, m2):
            sel = m > 0.05
            H[sel] = H[sel] - (H[sel] % 4) * np.clip(m[sel] * 3, 0, 1) * 0.9
        # pond and river
        pond = (-62, -70)
        river = [(-62, -70), (-40, -88), (-8, -100), (28, -113), (50, -128), (68, -146), (74, -160)]
        rl = polyline(river, 1.0)
        for p in rl:
            i, j = self.ix(*p)
            w = 6
            x0, x1, y0, y1 = max(i - w - 6, 0), min(i + w + 7, self.nx), max(j - w - 6, 0), min(j + w + 7, self.ny)
            dd = np.sqrt((X[x0:x1, y0:y1] - p[0]) ** 2 + (Y[x0:x1, y0:y1] - p[1]) ** 2)
            bank = np.clip((dd - 4.5) / 7, 0, 1)
            H[x0:x1, y0:y1] = H[x0:x1, y0:y1] * bank + (-4.0) * (1 - bank)
            L[x0:x1, y0:y1][dd <= 4.6] = 3
        dp = np.sqrt((X - pond[0]) ** 2 + (Y - pond[1]) ** 2)
        bank = np.clip((dp - 20) / 9, 0, 1)
        H[:] = H * bank + (-6.5) * (1 - bank)
        L[dp <= 20.5] = 3
        # a pond in the town centre-north, with a bridge
        pond2 = (45, 62)
        dq = np.sqrt((X - pond2[0]) ** 2 + ((Y - pond2[1]) * 1.4) ** 2)
        bank = np.clip((dq - 15) / 7, 0, 1)
        H[:] = H * bank + (-5.0) * (1 - bank)
        L[dq <= 15.5] = 3
        self.pond2 = pond2
        self.river, self.pond = river, pond
        # keep the river corridor and the cascade mouth clear of trees and houses (the drone flies up it)
        for p in polyline(river, 3.0):
            self.occ |= self.disc(p[0], p[1], 10.0)
        self.occ |= self.disc(pond[0], pond[1], 26.0)
        for p in polyline([(-62, -70), (-84, -69), (-100, -68), (-118, -67)], 3.0):
            self.occ |= self.disc(p[0], p[1], 9.0)
        # rocky ground on steep or high terrain
        gy, gx = np.gradient(H)
        slope = np.hypot(gx, gy)
        L[(slope > 1.7) & (L != 3)] = 4
        L[(H > 52) & (L != 3)] = 4
        self.slope = slope
        # --- streets
        self.streets = []
        def street(pts, w, code=1):
            self.paint_line(pts, w, code)
            self.streets.append((np.asarray(pts, float), w))
        street([(160, 0), (28, 0)], 11)
        ring = ellipse_pts(P0, 74, 66, 64)
        street(ring, 7)
        street([(10, 64), (40, 82), (78, 76), (112, 62), (136, 40)], 6)
        street([(-60, 44), (-88, 58), (-118, 46), (-142, 26)], 6)
        street([(34, -58), (62, -72), (96, -66), (126, -52), (142, -30)], 6)
        street([(-48, -50), (-70, -38), (-96, -24), (-124, -14), (-146, 0)], 6)
        street([(-30, 66), (-52, 100), (-84, 126)], 6)
        street([(30, -60), (22, -88)], 5)
        street([(112, 62), (100, 100), (76, 124)], 5)
        # plaza
        plaza = (120, 0)
        L[self.disc(*plaza, 32) & self.inner & (L != 3)] = 5
        self.plaza = plaza
        self.reserve(plaza[0] - 8, plaza[1] - 8, plaza[0] + 8, plaza[1] + 8)

    # ------------------------------------------------------------ terrain to voxels
    def build_terrain(self):
        g, sh, rng = self.g, self.sh, self.rng
        H, L = self.H, self.L
        ox, oy, oz = sh.ox, sh.oy, sh.oz
        nz = g.shape[2]
        inner = self.inner
        Hr = np.round(H).astype(int)
        top_surf = np.full(H.shape, P["grass"], np.uint8)
        t = fbm(H.shape, 7, rng, 3)
        top_surf = np.where(t > 0.55, P["grass3"], np.where(t < 0.35, P["grass2"], P["grass"])).astype(np.uint8)
        top_surf = np.where(L == 1, np.where(t > 0.5, P["path"], P["cobble"]), top_surf)
        top_surf = np.where(L == 5, np.where(((self.X.astype(int) + self.Y.astype(int)) % 4 == 0) | (t > 0.62), P["cobble2"], P["cobble"]), top_surf)
        top_surf = np.where(L == 4, np.where(t > 0.5, P["rock"], P["rock_dark"]), top_surf)
        top_surf = np.where(L == 2, P["sand"], top_surf).astype(np.uint8)
        body = np.where(Hr > 10, P["rock"], P["soil"]).astype(np.uint8)
        hmax = int(Hr.max()) + 3
        k = np.arange(0, hmax)[None, None, :]
        rel = k + 0.5  # local z of voxel centre
        mask = inner[..., None] & (k < Hr[..., None]) & (Hr[..., None] > 0)
        z0 = oz
        # strata: alternate rock tones on mountains
        strata = np.where(((k // 4) % 2) == 0, P["rock"], P["rock_dark"])
        bm = np.where((Hr[..., None] > 9), strata, body[..., None])
        sub = g.m[:, :, z0:z0 + hmax]
        sub[mask] = np.broadcast_to(bm, mask.shape)[mask]
        topmask = inner[..., None] & (k == (Hr[..., None] - 1)) & (Hr[..., None] > 0)
        topm = np.broadcast_to(top_surf[..., None], mask.shape)
        sub[topmask] = topm[topmask]
        # one layer of soil under grass on the flat shell top (negative H or 0): repaint plateau top
        flat = inner & (Hr <= 0)
        i, j = np.nonzero(flat & (L != 3))
        g.m[i, j, oz - 1] = top_surf[i, j]
        # carve water beds
        wat = inner & (L == 3)
        i, j = np.nonzero(wat)
        for ii, jj in zip(i, j):
            bed = int(round(H[ii, jj]))
            bed = min(bed, -2)
            g.m[ii, jj, oz + bed:oz + 0] = 0
            g.m[ii, jj, oz + bed - 1] = P["sand"]
            g.m[ii, jj, oz + bed:oz - 1] = P["water"] if bed >= -3 else P["water_deep"]
        self.top_h = Hr
        if getattr(self, 'full_water', True):
            self.build_water()

    def build_water(self):
        g, sh, rng = self.g, self.sh, self.rng
        oz = sh.oz
        Hr = self.top_h
        # river notch through the rim, and the lip where the long fall starts
        rl = polyline(self.river, 0.8)
        self.lip = None
        for p in rl:
            i, j = self.ix(*p)
            rr = np.hypot(p[0] / sh.A, p[1] / sh.B)
            if rr < 0.86:
                continue
            for a in range(-6, 7):
                for b in range(-6, 7):
                    if a * a + b * b <= 24 and 0 <= i + a < self.nx and 0 <= j + b < self.ny:
                        rr2 = self.r[i + a, j + b]
                        if rr2 < 1.0:
                            g.m[i + a, j + b, oz - 2:oz + 9] = 0
                            g.m[i + a, j + b, oz - 4:oz - 1] = P["water"] if rr2 < 0.99 else P["foam"]
            if rr <= 1.0:
                self.lip = p.copy()
        # the cascade: from the crest of the big mountain down its pond side
        M1 = np.array([-118.0, -66.0])
        i0, j0 = self.ix(*M1)
        win = self.top_h[i0 - 30:i0 + 30, j0 - 30:j0 + 30]
        ci, cj = np.unravel_index(np.argmax(win), win.shape)
        crest = np.array([ci + i0 - 30 - sh.ox, cj + j0 - 30 - sh.oy], float)
        target = np.array(self.pond, float)
        d = target - crest
        d /= np.linalg.norm(d)
        nrm = np.array([-d[1], d[0]])
        path = crest + d[None, :] * np.arange(0, 70, 0.6)[:, None]
        prev = None
        self.cascade = []
        for p in path:
            i, j = self.ix(*p)
            if not (0 <= i < self.nx and 0 <= j < self.ny):
                continue
            if np.hypot(p[0] - target[0], p[1] - target[1]) < 21:
                break
            h = int(self.top_h[i, j])
            for w in range(-3, 4):
                q = p + nrm * w
                a, b = self.ix(*q)
                hh = int(self.top_h[a, b])
                lo = min(hh, h) - 2
                hi = max(hh, prev if prev is not None else hh)
                for z in range(max(lo, 0), hi + 1):
                    g.m[a, b, oz + z] = P["fall1"] if rng.random() < 0.55 else (P["fall2"] if rng.random() < 0.6 else P["fall3"])
            prev = h
            self.cascade.append(p.copy())
        # foam where it lands
        if self.cascade:
            e = self.cascade[-1]
            i, j = self.ix(*e)
            g.ball((i, j, oz - 2), (7, 7, 3), P["foam"], fuzz=0.3, replace=[P["water"], P["water_deep"], 0])
        # lily pads and a few koi on the town pond
        for _ in range(26):
            a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(0.2, 0.9)
            x, y = self.pond2[0] + 13 * rr * np.cos(a), self.pond2[1] + 9.5 * rr * np.sin(a)
            i, j = self.ix(x, y)
            if g.m[i, j, oz - 2] == P["water"]:
                mat = P["lotus"] if rng.random() < 0.25 else P["lily"]
                g.m[i, j, oz - 2] = mat
                g.m[i + 1, j, oz - 2] = P["lily"]
                g.m[i, j + 1, oz - 2] = P["lily"]
        for _ in range(7):
            a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(0.2, 0.8)
            x, y = self.pond2[0] + 12 * rr * np.cos(a), self.pond2[1] + 8.5 * rr * np.sin(a)
            i, j = self.ix(x, y)
            col = [P["koi_o"], P["koi_w"], P["koi_r"]][int(rng.integers(0, 3))]
            for k in range(3):
                if g.m[i + k, j, oz - 2] == P["water"]:
                    g.m[i + k, j, oz - 2] = col

    # ------------------------------------------------------------ buildings
    def build_pagoda(self):
        pg = arch.pagoda()
        self.put(pg, -15, 0, rot=0, z=int(self.H[self.ix(-15, 0)]) - 1 if False else None, flat=True)
        self.pagoda_top = pg.top
        # the avenue stairs run +x: nothing else needed.  A hall behind it
        hall = arch.temple_hall(self.rng)
        self.reserve(-100, -28, -44, 28)

    def build_avenue(self):
        rng = self.rng
        for x in (52, 78, 104, 130):
            t = arch.torii(24 if x < 100 else 22, 20)
            self.put(t, x, 0, rot=1, z=int(self.H[self.ix(x, 0)]), flat=False)
        for x in range(46, 150, 12):
            for s in (-1, 1):
                self.put(arch.stone_lantern(11), x, s * 9, z=int(self.H[self.ix(x, s * 9)]), flat=False)
        # plaza: stalls in a ring, a bell tower, koi poles
        for k in range(10):
            a = k * 2 * np.pi / 10 + 0.3
            if abs(np.sin(a)) < 0.36:
                continue  # the avenue lane runs straight through the plaza
            cx, cy = self.plaza[0] + 23 * np.cos(a), self.plaza[1] + 23 * np.sin(a)
            self.put(arch.stall(rng), cx, cy, rot=int((np.degrees(a) + 135) // 90) % 4, flat=True)
        self.put(arch.bell_tower(rng), self.plaza[0] - 4, -37, flat=True) if self.inner[self.ix(self.plaza[0] - 4, -37)] else None
        for a in (1.1, 2.3, 4.0, 5.4):
            self.put(arch.koi_pole(rng, 40), self.plaza[0] + 11 * np.cos(a), self.plaza[1] + 11 * np.sin(a), flat=True)
        self.put(arch.bridge if False else arch.arch_bridge(30, 9), 45, 62 - 0, rot=1, z=-1, flat=False) if False else None

    def build_houses(self):
        rng = self.rng
        n_placed = 0
        for pts, w in self.streets:
            pts = polyline(pts, 1.0)
            if len(pts) < 30:
                continue
            seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
            total = seg.sum()
            cum = np.concatenate([[0], np.cumsum(seg)])
            at = lambda s_: pts[min(int(np.searchsorted(cum, s_)), len(pts) - 1)]
            for side in (-1, 1):
                s_ = rng.uniform(3, 9)
                while s_ < total - 8:
                    hw, hd = int(rng.integers(13, 22)), int(rng.integers(11, 16))
                    floors = 2 if rng.random() < 0.38 else 1
                    p, q = at(s_ + hw / 2), at(s_ + hw / 2 + 3)
                    tdir = (q - p) / max(np.linalg.norm(q - p), 1e-6)
                    nrm = np.array([-tdir[1], tdir[0]])
                    face = -side * nrm
                    rot = int(np.round(np.degrees(np.arctan2(face[1], face[0])) / 90 + 1)) % 4
                    c = p + side * nrm * (w / 2 + 6 + hd / 2)
                    ex, ey = (hw, hd) if rot % 2 == 0 else (hd, hw)
                    if self.dens > rng.random() and self.free(c[0] - ex / 2 - 1, c[1] - ey / 2 - 1, c[0] + ex / 2 + 1, c[1] + ey / 2 + 1):
                        g = arch.house(rng, hw, hd, floors)
                        self.put(g, c[0], c[1], rot=rot, flat=True, core=(hw + 2, hd + 6))
                        n_placed += 1
                        # a second row behind, if there is room
                        for row in (1, 2):
                            hw2, hd2 = int(rng.integers(12, 20)), int(rng.integers(11, 15))
                            c2 = c + side * nrm * (row * (hd + 6) + (hd2 - hd) / 2)
                            ex2, ey2 = (hw2, hd2) if rot % 2 == 0 else (hd2, hw2)
                            if rng.random() < 0.8 * self.dens and self.free(c2[0] - ex2 / 2 - 1, c2[1] - ey2 / 2 - 1, c2[0] + ex2 / 2 + 1, c2[1] + ey2 / 2 + 1):
                                self.put(arch.house(rng, hw2, hd2, 2 if rng.random() < 0.4 else 1), c2[0], c2[1], rot=rot, flat=True, core=(hw2 + 2, hd2 + 6))
                                n_placed += 1
                        s_ += hw + rng.uniform(2, 7)
                    else:
                        s_ += 5
        self.n_houses = n_placed

    def fill_houses(self, want=140):
        """Fill free ground near roads with houses turned towards the nearest road, nearest first."""
        rng = self.rng
        ii, jj = np.nonzero((self.L == 1) | (self.L == 5))
        pts = np.stack([ii - self.sh.ox, jj - self.sh.oy], 1)[::3].astype(float)
        n = 40000
        cand = np.stack([rng.uniform(-self.sh.A * 0.88, self.sh.A * 0.88, n), rng.uniform(-self.sh.B * 0.88, self.sh.B * 0.88, n)], 1)
        best, bd = np.zeros(n, int), np.zeros(n)
        for c0 in range(0, n, 2000):
            d = np.sqrt(((cand[c0:c0 + 2000, None, :] - pts[None]) ** 2).sum(-1))
            best[c0:c0 + 2000] = d.argmin(1)
            bd[c0:c0 + 2000] = d.min(1)
        keep = (bd > 8) & (bd < 44)
        order = np.argsort(bd[keep] + rng.uniform(0, 7, keep.sum()))
        cand, best = cand[keep][order], best[keep][order]
        placed = 0
        for c, b in zip(cand, best):
            if placed >= want:
                break
            v = pts[b] - c
            rot = int(np.round(np.degrees(np.arctan2(v[1], v[0])) / 90 + 1)) % 4
            hw, hd = int(rng.integers(12, 19)), int(rng.integers(10, 14))
            ex, ey = (hw, hd) if rot % 2 == 0 else (hd, hw)
            if self.free(c[0] - ex / 2 - 1, c[1] - ey / 2 - 1, c[0] + ex / 2 + 1, c[1] + ey / 2 + 1):
                self.put(arch.house(rng, hw, hd, 2 if rng.random() < 0.38 else 1), c[0], c[1], rot=rot, flat=True, core=(hw + 2, hd + 6))
                placed += 1
        self.n_houses += placed

    # ------------------------------------------------------------ nature
    def build_nature(self):
        rng = self.rng
        lib = {
            "sakura": [nature.sakura(rng) for _ in range(6)],
            "maple": [nature.broadleaf(rng, "maple") for _ in range(4)],
            "ginkgo": [nature.broadleaf(rng, "ginkgo") for _ in range(3)],
            "green": [nature.broadleaf(rng, "green") for _ in range(3)],
            "pine": [nature.pine(rng) for _ in range(4)] + [nature.pine(rng, tall=True) for _ in range(3)],
            "willow": [nature.willow(rng) for _ in range(3)],
            "bamboo": [nature.bamboo(rng) for _ in range(5)],
            "shrub": [nature.shrub(rng, k) for k in ("hydr", "azalea", "green", "tea") for _ in range(2)],
            "flower": [nature.flower_patch(rng) for _ in range(5)],
            "rock": [nature.rock(rng, s) for s in (6, 9, 12) for _ in range(2)],
            "arbor": [nature.wisteria_arbor(rng)],
        }
        P0 = (-15, 0)
        zone_sakura = lambda x, y: (np.hypot(x - P0[0], y - P0[1]) > 48 and np.hypot(x - P0[0], (y - P0[1]) * 1.1) < 105) or np.hypot(x - 45, y - 62) < 34
        zone_bamboo = lambda x, y: 45 < x < 112 and 78 < y < 128
        zone_maple = lambda x, y: -25 < x < 100 and -92 < y < -42
        zone_pine = lambda x, y: x < -95 or (x > 120 and abs(y) > 50)
        zone_ginkgo = lambda x, y: x > 130 or (y > 60 and x < -20)
        zone_willow = lambda x, y: np.min(np.hypot(np.array(self.river)[:, 0] - x, np.array(self.river)[:, 1] - y)) < 22 or np.hypot(x - self.pond[0], y - self.pond[1]) < 34
        counts = 0
        tries = int(16000 * self.dens)
        sh = self.sh
        for _ in range(tries):
            x = rng.uniform(-sh.A * 0.9, sh.A * 0.9)
            y = rng.uniform(-sh.B * 0.9, sh.B * 0.9)
            i, j = self.ix(x, y)
            if not (0 <= i < self.nx and 0 <= j < self.ny) or not self.inner[i, j]:
                continue
            code = self.L[i, j]
            if code in (1, 3, 5) or self.occ[i, j]:
                continue
            if self.H[i, j] > 60:
                continue
            kind = None
            u = rng.random()
            if zone_bamboo(x, y) and u < 0.8:
                kind = "bamboo"
            elif zone_willow(x, y) and u < 0.6:
                kind = "willow"
            elif zone_sakura(x, y) and u < 0.7:
                kind = "sakura"
            elif zone_maple(x, y) and u < 0.7:
                kind = "maple"
            elif zone_pine(x, y) and u < 0.6:
                kind = "pine"
            elif zone_ginkgo(x, y) and u < 0.45:
                kind = "ginkgo"
            elif u < 0.25:
                kind = rng.choice(["green", "sakura", "maple", "ginkgo", "pine"])
            elif u < 0.85:
                kind = rng.choice(["shrub", "flower", "rock", "flower", "shrub"])
            if kind is None:
                continue
            if code == 4 and kind not in ("pine", "rock"):
                continue
            g = lib[kind][int(rng.integers(0, len(lib[kind])))]
            rot = int(rng.integers(0, 4))
            # trees need breathing room; ground details do not
            r = {"sakura": 9, "maple": 7, "ginkgo": 7, "green": 7, "pine": 6, "willow": 9, "bamboo": 6, "shrub": 4, "flower": 3, "rock": 5}[kind]
            if self.occ[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1].any():
                continue
            self.put(g, x, y, rot=rot, flip=bool(rng.integers(0, 2)), flat=False, z=int(self.H[i, j]) - (1 if kind in ("flower",) else 0), core=(r, r))
            counts += 1
        self.n_nature = counts
        # wisteria arbors beside the avenue
        for x, y in ((70, 26), (92, -27), (60, -28)):
            if self.free(x - 15, y - 8, x + 15, y + 8, True):
                self.put(lib["arbor"][0], x, y, rot=0, flat=True)

    # ------------------------------------------------------------ the finishing touches
    def build_extras(self):
        rng = self.rng
        # a red arched bridge over the north pond, torii and shrine on the shrine hill, shrine hall
        i, j = self.ix(*self.pond2)
        self.put(arch.arch_bridge(30, 9), self.pond2[0], self.pond2[1], rot=1, z=-3, flat=False)
        # stone lanterns around the pond
        for a in np.linspace(0, 2 * np.pi, 9, endpoint=False):
            x, y = self.pond2[0] + 21 * np.cos(a), self.pond2[1] + 17 * np.sin(a) * 1.0
            if self.free(x - 3, y - 3, x + 3, y + 3, True):
                self.put(arch.stone_lantern(9), x, y, flat=False, z=int(self.H[self.ix(x, y)]))
        # shrine on top of the north-west hill
        top = int(self.H[self.ix(-112, 88)])
        self.put(arch.shrine(rng), -112, 88, rot=0, z=top, flat=True)
        for s in (-1, 1):
            self.put(arch.torii(16, 14), -112 + s * 0, 88 - 24 + s * 0, rot=1, z=max(top - 18, 2), flat=False) if False else None
        # a tea house by the river bend and the main hall behind the pagoda
        self.put(arch.teahouse(rng), 30, -86, rot=0, flat=True) if self.free(10, -100, 50, -72, True) else None
        self.put(arch.temple_hall(rng), -82, 0, rot=1, flat=True)

    # ------------------------------------------------------------ commit
    def commit(self):
        g, sh = self.g, self.sh
        for o, i, j, z in self.placed:
            at = (i, j, sh.oz + z)
            g.stamp(o, at)
            # footings: carry the lowest layer down to the ground
            foot = o.m[:, :, 0] > 0
            ii, jj = np.nonzero(foot)
            for a, b in zip(ii[::1], jj[::1]):
                x, y = a + i, b + j
                if 0 <= x < self.nx and 0 <= y < self.ny and sh.oz + z - 1 >= 0:
                    col = g.m[x, y, :sh.oz + z]
                    holes = np.nonzero(col == 0)[0]
                    if len(holes) and holes.min() > sh.oz - 12 and z > 0:
                        g.m[x, y, holes.min():sh.oz + z] = P["stone"]

    def run(self):
        self.plan()
        self.build_pagoda()
        self.build_avenue()
        self.build_houses()
        self.fill_houses()
        self.build_extras()
        self.build_nature()
        self.build_terrain()
        self.commit()
