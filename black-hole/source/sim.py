"""Planet orbit and tidal disruption around a black hole.

Units: Schwarzschild radius = 1 (so M = 0.5 with G = c = 1).
Matter follows the Paczynski-Wiita potential, a standard stand-in for
Schwarzschild gravity that keeps the strong orbital precession.
The disk plane is XZ, +Y is up.
"""

import numpy as np

M = 0.5
R_PLANET = 1.15

# Orbit: pericentre distance, binding energy, direction of pericentre, tilt.
R_PERI = 4.3
ENERGY = -0.0035
PERI_ANGLE = np.radians(205.0)
INCLINATION = np.radians(9.0)
T_BEFORE = 52.0          # simulation time from first frame to pericentre
DT = 0.12

# Volume the debris is splatted into.
GRID_L = 20.0
GRID_LY = 3.0
GRID_N = 448
GRID_NY = 48


def accel(p):
    r = np.sqrt(np.einsum("ij,ij->i", p, p))
    r_safe = np.maximum(r, 1.35)
    return p * (-M / (r_safe * (r_safe - 1.0) ** 2))[:, None]


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _orbit_basis():
    # Pericentre lies in the disk plane; the orbit is tilted about that axis.
    e1 = np.array([np.cos(PERI_ANGLE), 0.0, np.sin(PERI_ANGLE)])
    e2 = np.array([-np.sin(PERI_ANGLE), 0.0, np.cos(PERI_ANGLE)])  # prograde
    up = np.array([0.0, 1.0, 0.0])
    e2t = e2 * np.cos(INCLINATION) - up * np.sin(INCLINATION)
    return e1, e2t


def planet_orbit(s_end=260.0):
    """Centre-of-mass path as arrays (s, pos, vel), s = 0 at pericentre."""
    e1, e2 = _orbit_basis()
    L = R_PERI * np.sqrt(2.0 * (ENERGY + M / (R_PERI - 1.0)))
    p0 = (e1 * R_PERI)[None, :]
    v0 = (e2 * L / R_PERI)[None, :]

    def run(p, v, dt, n):
        ps, vs = [p[0].copy()], [v[0].copy()]
        a = accel(p)
        for _ in range(n):
            vh = v + 0.5 * dt * a
            p = p + dt * vh
            a = accel(p)
            v = vh + 0.5 * dt * a
            ps.append(p[0].copy())
            vs.append(v[0].copy())
        return np.array(ps), np.array(vs)

    nb = int(round(T_BEFORE / DT))
    nf = int(round(s_end / DT))
    pb, vb = run(p0, v0, -DT, nb)
    pf, vf = run(p0, v0, DT, nf)
    s = np.concatenate([-DT * np.arange(nb, 0, -1), DT * np.arange(nf + 1)])
    return s, np.concatenate([pb[:0:-1], pf]), np.concatenate([vb[:0:-1], vf])


def _clump_noise(q, rng, waves=14, scale=5.0):
    """Cheap smooth noise: a sum of random plane waves, roughly unit variance."""
    out = np.zeros(len(q), np.float32)
    for i in range(waves):
        k = rng.normal(size=3)
        k *= scale * (0.5 + 1.5 * i / waves) / np.linalg.norm(k)
        out += np.sin(q @ k.astype(np.float32) + rng.uniform(0, 6.283))
    return out / np.sqrt(waves * 0.5)


class Disruption:
    def __init__(self, n=1_200_000, seed=7):
        rng = np.random.default_rng(seed)
        self.rng = rng
        self.s_tab, self.p_tab, self.v_tab = planet_orbit()

        # Sample the planet, with clumps so the stream breaks into filaments.
        m = int(n * 2.4)
        d = rng.normal(size=(m, 3)).astype(np.float32)
        d /= np.linalg.norm(d, axis=1)[:, None]
        rad = rng.uniform(size=m).astype(np.float32) ** (1.0 / 3.0)
        shell = rng.uniform(size=m) < 0.22
        rad[shell] = rng.uniform(0.9, 1.04, shell.sum()).astype(np.float32)
        q = d * rad[:, None]
        w = np.exp(1.05 * _clump_noise(q, rng) + 0.85 * _clump_noise(q, rng, scale=13.0))
        keep = rng.uniform(size=m) < w / np.quantile(w, 0.9)
        idx = np.flatnonzero(keep)[:n]
        q = q[idx]
        n = len(q)
        self.n = n
        self.q = q * R_PLANET
        qn = np.linalg.norm(q, axis=1)
        self.kind = (qn > 0.9).astype(np.float32)      # 1 = ocean and air, 0 = rock
        self.qn = qn

        # Release order: outer layers and the two tidal poles go first.
        r0 = self._planet_r_at(-12.0)
        axis = self._planet_p_at(-12.0) / r0
        along = np.abs(q @ axis.astype(np.float32)) / np.maximum(qn, 1e-4)
        score = (1.0 - np.minimum(qn, 1.0)) * 0.85 + 0.30 * (1.0 - along)
        score += 0.16 * _clump_noise(q, rng, scale=3.0) * 0.5 + rng.uniform(-0.04, 0.04, n)
        order = np.argsort(score, kind="stable")
        rank = np.empty(n, np.float32)
        rank[order] = (np.arange(n, dtype=np.float32) + 0.5) / n
        self.score = rank

        ns = int(n * 0.24)
        self.n_core = n
        u01 = np.sort(rng.uniform(size=ns))
        self.s_rel = (-37.0 + 36.0 * u01 ** 0.72).astype(np.float32)
        water = (self.s_rel + rng.normal(0.0, 4.0, ns) < -16.0).astype(np.float32)
        self.kind = np.concatenate([self.kind, water])
        n = n + ns
        self.n = n

        self.free = np.zeros(n, bool)
        self.dead = np.zeros(n, bool)
        self.pos = np.zeros((n, 3), np.float32)
        self.vel = np.zeros((n, 3), np.float32)
        self.heat = np.zeros(n, np.float32)
        self.age = np.zeros(n, np.float32)
        self.swallowed = 0
        self.n_siphoned = 0
        self.s = float(self.s_tab[0])
        self.f_max = 0.0

    # ---- planet state -------------------------------------------------
    def _planet_p_at(self, s):
        return np.array([np.interp(s, self.s_tab, self.p_tab[:, i]) for i in range(3)])

    def _planet_v_at(self, s):
        return np.array([np.interp(s, self.s_tab, self.v_tab[:, i]) for i in range(3)])

    def _planet_r_at(self, s):
        return float(np.linalg.norm(self._planet_p_at(s)))

    def released_fraction(self, s):
        """How much of the planet has been torn off by time s (never decreases)."""
        return float(0.13 * smooth(-30.0, -8.0, s) + 0.87 * smooth(-16.0, 2.0, s))

    def planet_state(self, s):
        c = self._planet_p_at(s)
        r = np.linalg.norm(c)
        f = self.released_fraction(s)
        # Tidal stretch grows as the inverse cube of distance.
        sa = 1.0 + min(0.82, 1.9 * (6.0 / r) ** 3 * 0.30) + 0.45 * f
        sp = sa ** -0.42
        radius = R_PLANET * max(1.0 - f, 0.0) ** 0.40
        heat = float(np.clip(0.78 * smooth(10.5, 4.4, r) + 0.45 * f, 0.0, 1.0))
        return dict(c=c, axis=c / r, sa=sa, sp=sp, radius=radius, dissolve=f, heat=heat, r=r)

    def spin(self, s):
        return 0.045 * s

    def _attached(self, s, sel):
        st = self.planet_state(s)
        a = self.spin(s)
        ca, sn = np.cos(a), np.sin(a)
        q = self.q[sel]
        qr = np.stack([ca * q[:, 0] + sn * q[:, 2], q[:, 1], -sn * q[:, 0] + ca * q[:, 2]], 1)
        u = st["axis"].astype(np.float32)
        al = qr @ u
        perp = qr - al[:, None] * u
        off = al[:, None] * u * np.float32(st["sa"]) + perp * np.float32(st["sp"])
        return off.astype(np.float32), st

    # ---- stepping -----------------------------------------------------
    def advance(self, s_target):
        while self.s < s_target - 1e-6:
            dt = min(DT, s_target - self.s)
            self._step(dt)

    def _siphon(self, s):
        k = int(np.searchsorted(self.s_rel, s, side="right"))
        new = np.arange(self.n_siphoned, k)
        if not len(new):
            return
        self.n_siphoned = k
        m = len(new)
        rng = self.rng
        st = self.planet_state(s)
        c, u = st["c"], st["axis"]
        reach = max(st["radius"], 0.55) * st["sa"] * 1.42
        blob = rng.normal(0.0, 0.062, (m, 3))
        p = c - u * reach + blob
        v = np.tile(self._planet_v_at(s), (m, 1))
        r = np.linalg.norm(p, axis=1)
        er = p / r[:, None]
        vr = np.einsum("ij,ij->i", v, er)
        vt = v - vr[:, None] * er
        L = r * np.linalg.norm(vt, axis=1)
        # angular momentum just around the marginally bound value of 2, so the gas
        # winds several times round the hole before it drops in
        target = rng.normal(2.040, 0.042, m)
        vt *= (target / L)[:, None]
        vr = vr - 0.090 + rng.normal(0.0, 0.0035, m)
        idx = self.n_core + new
        self.pos[idx] = p
        self.vel[idx] = vr[:, None] * er + vt
        self.vel[idx, 1] += rng.normal(0.0, 0.0012, m)
        self.free[idx] = True
        self.heat[idx] = 0.07 + 0.17 * (1.0 - self.kind[idx])

    def _step(self, dt):
        s = self.s + dt
        f = self.released_fraction(s)
        if f > self.f_max:
            new = np.flatnonzero((~self.free[:self.n_core]) & (self.score <= f))
            self.f_max = f
            if len(new):
                off, st = self._attached(s, new)
                c = st["c"].astype(np.float32)
                v = self._planet_v_at(s).astype(np.float32)
                u = st["axis"].astype(np.float32)
                al = off @ u
                self.pos[new] = c + off
                kick = self.rng.normal(0.0, 0.0030, (len(new), 3)).astype(np.float32)
                kick[:, 1] *= 0.6
                self.vel[new] = v + kick + (al * 0.0150)[:, None] * u
                self.free[new] = True
                self.heat[new] = 0.03 + 0.12 * (1.0 - self.kind[new])
        self.s = s
        self._siphon(s)

        i = np.flatnonzero(self.free & ~self.dead)
        if not len(i):
            return
        p = self.pos[i]
        v = self.vel[i]
        v += np.float32(0.5 * dt) * accel(p).astype(np.float32)
        p += np.float32(dt) * v
        v += np.float32(0.5 * dt) * accel(p).astype(np.float32)

        age = self.age[i] + np.float32(dt)
        r = np.linalg.norm(p, axis=1)

        # Stream self-collisions are not simulated; this drag stands in for them,
        # circularising old debris into the disk.
        settle = np.clip((age - 18.0) / 42.0, 0.0, 1.0) * (r < 14.0) * (i < self.n_core)
        if settle.any():
            rxz = np.maximum(np.hypot(p[:, 0], p[:, 2]), 1e-3)
            er = np.stack([p[:, 0] / rxz, p[:, 2] / rxz], 1)
            et = np.stack([-er[:, 1], er[:, 0]], 1)
            vr = v[:, 0] * er[:, 0] + v[:, 2] * er[:, 1]
            vt = v[:, 0] * et[:, 0] + v[:, 2] * et[:, 1]
            vc = np.sqrt(M * rxz) / np.maximum(rxz - 1.0, 0.8)
            vr -= vr * settle * np.float32(0.020 * dt)
            vt += (vc - vt) * settle * np.float32(0.016 * dt)
            vr -= settle * np.float32(0.00135 * dt)          # slow inward drift
            v[:, 0] = vr * er[:, 0] + vt * et[:, 0]
            v[:, 2] = vr * er[:, 1] + vt * et[:, 1]
            v[:, 1] -= (0.060 * v[:, 1] + 0.0075 * p[:, 1]) * settle * np.float32(dt)

        hot = np.clip((8.0 - r) / 4.5, 0.0, 1.0)
        rate = (0.022 * hot * hot + 0.0035 * settle) * (1.0 - 0.62 * self.kind[i])
        self.heat[i] = np.clip(self.heat[i] + np.float32(dt) * rate, 0.0, 0.92)
        self.pos[i] = p
        self.vel[i] = v
        self.age[i] = age

        gone = (r < 1.75) | (r > 70.0)
        if gone.any():
            self.dead[i[gone]] = True
            self.swallowed += int((r < 1.75).sum())

    # ---- volume -------------------------------------------------------
    def splat(self):
        """Debris as (density, density*heat, density*water) grid, shape [y, z, x, 4]."""
        n, ny = GRID_N, GRID_NY
        out = np.zeros((ny, n, n, 4), np.float32)
        occ = np.zeros((ny // 4, n // 8, n // 8), np.float32)
        i = np.flatnonzero(self.free & ~self.dead)
        if not len(i):
            return out, occ
        p = self.pos[i]
        x = (p[:, 0] / (2 * GRID_L) + 0.5) * n - 0.5
        z = (p[:, 2] / (2 * GRID_L) + 0.5) * n - 0.5
        y = (p[:, 1] / (2 * GRID_LY) + 0.5) * ny - 0.5
        inside = (x >= 0) & (x < n - 1) & (z >= 0) & (z < n - 1) & (y >= 0) & (y < ny - 1)
        i, x, y, z = i[inside], x[inside], y[inside], z[inside]
        ix, iy, iz = x.astype(np.int64), y.astype(np.int64), z.astype(np.int64)
        fx, fy, fz = x - ix, y - iy, z - iz
        base = (iy * n + iz) * n + ix
        offs, wts = [], []
        for dy, wy in ((0, 1 - fy), (1, fy)):
            for dz, wz in ((0, 1 - fz), (1, fz)):
                for dx, wx in ((0, 1 - fx), (1, fx)):
                    offs.append(base + (dy * n + dz) * n + dx)
                    wts.append(wy * wz * wx)
        flat = np.concatenate(offs)
        w = np.concatenate(wts).astype(np.float32)
        size = ny * n * n
        scale = 1.0 / 27.0 * (900_000 / self.n_core)
        mass = 1.0 - 0.78 * smooth(55.0, 150.0, self.age[i]).astype(np.float32)
        mass = np.where(i >= self.n_core, 1.45 * mass, mass).astype(np.float32)
        w = w * np.tile(mass, 8)
        for ch, attr in enumerate((None, self.heat, self.kind)):
            ww = w if attr is None else w * np.tile(attr[i], 8)
            out[..., ch] = (np.bincount(flat, ww, size) * scale).reshape(ny, n, n)
        # Light blur in the plane to take the grain out of thin streams.
        for ax in (1, 2):
            out = 0.5 * out + 0.25 * (np.roll(out, 1, ax) + np.roll(out, -1, ax))
        # Coarse occupancy so rays can stride over empty space.
        cell = out[..., 0].reshape(ny // 4, 4, n // 8, 8, n // 8, 8).max(axis=(1, 3, 5))
        occ = (cell > 0.01).astype(np.float32)
        for ax in (0, 1, 2):
            occ = np.maximum(occ, np.maximum(np.roll(occ, 1, ax), np.roll(occ, -1, ax)))
        return out, occ
