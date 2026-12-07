"""The flying turtle: shell (with its town built on top elsewhere), head, flippers and a kelp tail, each its own grid."""
import numpy as np

from pal import P
from vox import Grid


def voronoi_edge(px, py, seeds):
    """Return (d2 - d1) for 2D points against seeds: small near cell borders."""
    d = np.sqrt((px[..., None] - seeds[:, 0]) ** 2 + (py[..., None] - seeds[:, 1]) ** 2)
    d.sort(-1)
    return d[..., 1] - d[..., 0], d[..., 0]


def voronoi3(pts, seeds):
    d = np.sqrt(((pts[:, None, :] - seeds[None]) ** 2).sum(-1))
    d.sort(-1)
    return d[:, 1] - d[:, 0]


class Shell:
    """Plateau at local z = 0; rim up to +7; belly bowl down to -D. Grid origin at the plateau centre."""

    def __init__(self, A, B, D, zhi, seed=0, rim_lights=True):
        self.A, self.B, self.D = A, B, D
        rng = np.random.default_rng(seed)
        pad = 16
        nx, ny = int(2 * (A + pad)), int(2 * (B + pad))
        self.ox, self.oy, self.oz = nx // 2, ny // 2, D + 14
        nz = self.oz + zhi
        g = Grid(nx, ny, nz)
        g.rng = rng
        self.g = g
        X = (np.arange(nx) + 0.5 - self.ox)[:, None]
        Y = (np.arange(ny) + 0.5 - self.oy)[None, :]
        r = np.sqrt((X / A) ** 2 + (Y / B) ** 2)
        th = np.arctan2(Y / B, X / A)
        self.r, self.th, self.X, self.Y = r, th, X + 0 * Y, Y + 0 * X
        rc = np.clip(r, 0, 1)
        zb = -D * (1 - rc ** 3) ** 0.55
        top = np.where(r < 0.915, 0.0, np.where(r < 1.0, 7.0, -1e9))
        zz = (np.arange(nz) + 0.5 - self.oz)[None, None, :]
        solid = (r < 1.0)[..., None] & (zz > zb[..., None]) & (zz < top[..., None])
        m = g.m
        m[solid] = P["shell_dark"]
        # --- underside: plastron plates in the middle, glowing cracks on the carapace flanks
        seeds = np.stack([rng.uniform(-A, A, 120), rng.uniform(-B, B, 120)], 1)
        seeds = seeds[(seeds[:, 0] / A) ** 2 + (seeds[:, 1] / B) ** 2 < 1.1]
        e1, _ = voronoi_edge(X + 0 * Y, Y + 0 * X, seeds)
        big = np.stack([rng.uniform(-A * 0.7, A * 0.7, 16), rng.uniform(-B * 0.7, B * 0.7, 16)], 1)
        e2, _ = voronoi_edge(X + 0 * Y, Y + 0 * X, big)
        under = np.full(r.shape, P["skin_deep"], np.uint8)
        under = np.where(e1 < 1.7, P["vein"], under)
        under = np.where((e1 >= 1.7) & (e1 < 3.4), P["skin_dark"], under)
        plast = r < 0.60 + 0.04 * np.sin(th * 7)
        pl = np.where(e2 < 1.6, P["belly_dark"], P["belly"])
        under = np.where(plast, pl, under).astype(np.uint8)
        low = solid & (zz < (zb + 3.2)[..., None])
        m[low] = np.broadcast_to(under[..., None], m.shape)[low]
        # --- the wall: banded scutes with dark seams
        sector = np.floor((th + np.pi) / (2 * np.pi) * 44).astype(int)
        frac = ((th + np.pi) / (2 * np.pi) * 44) % 1.0
        wall = np.where(sector % 2 == 0, P["shell_mid"], P["shell_light"]).astype(np.uint8)
        wall = np.where((frac < 0.07) | (frac > 0.93), P["rim"], wall).astype(np.uint8)
        wallz = solid & (r[..., None] > 0.905) & (zz < 0.5) & ~low
        m[wallz] = np.broadcast_to(wall[..., None], m.shape)[wallz]
        # --- rim ring
        rim = solid & (zz > 0.0)
        m[rim] = P["rim"]
        rimtop = solid & (zz > 5.0)
        m[rimtop] = P["rim_wood"]
        # lights on the rim: a glowing stud on the outside of every other scute
        if rim_lights:
            ths = np.linspace(-np.pi, np.pi, 44, endpoint=False) + np.pi / 44
            for a in ths[::1]:
                x = int(self.ox + A * 0.985 * np.cos(a)); y = int(self.oy + B * 0.985 * np.sin(a))
                g.box((x - 1, y - 1, self.oz + 1), (x + 1, y + 1, self.oz + 4), P["amber"])
        self.top_surface = solid.any(2)
        self.zb = zb

    def vines(self, count, rng):
        """Hanging kelp from the lower rim."""
        g = self.g
        for _ in range(count):
            a = rng.uniform(-np.pi, np.pi)
            rr = rng.uniform(0.97, 0.995)
            x = int(self.ox + self.A * rr * np.cos(a)); y = int(self.oy + self.B * rr * np.sin(a))
            zb = -self.D * (1 - rr ** 3) ** 0.55
            ln = int(rng.integers(6, 30))
            z0 = int(self.oz + zb)
            for k in range(ln):
                g.set([[x, y, z0 - k]], P["kelp"] if k % 5 else P["kelp2"], only_air=True)
            g.set([[x, y, z0 - ln]], P["flower_y"] if rng.random() < 0.5 else P["flower_p"], only_air=True)

    def idx(self, x, y, z):
        return np.array([x + self.ox, y + self.oy, z + self.oz])


def cracks(g, base, seeds, width=1.5, mat_edge=None, only=None):
    """Colour a part's surface: `base` material with glowing crack lines at Voronoi cell borders (3D)."""
    idx = np.argwhere(g.m > 0)
    e = voronoi3(idx + 0.5, seeds)
    sel = e < width
    g.m[tuple(idx[sel].T)] = mat_edge if mat_edge is not None else P["vein"]


def head_part(S=1.0, seed=1):
    """Head in its own frame: neck pivot at the origin of the grid's left edge; +x forward."""
    rng = np.random.default_rng(seed)
    s = S
    nx, ny, nz = int(150 * s) + 8, int(100 * s) + 8, int(96 * s) + 8
    g = Grid(nx, ny, nz)
    g.rng = rng
    cy, cz = ny / 2, nz / 2 - 2 * s
    # neck (a thick curve from the shell up and out), head, snout, brow
    g.stroke([(4, cy, cz - 6 * s), (30 * s, cy, cz - 4 * s), (58 * s, cy, cz + 2 * s)], [26 * s, 24 * s, 24 * s], P["skin"])
    g.ball((84 * s, cy, cz + 4 * s), (46 * s, 40 * s, 36 * s), P["skin"])
    g.ball((120 * s, cy, cz - 2 * s), (26 * s, 28 * s, 22 * s), P["skin"])  # snout
    g.ball((126 * s, cy, cz - 12 * s), (22 * s, 25 * s, 9 * s), P["beak"])  # lower jaw/beak
    g.box((100 * s, cy - 24 * s, cz - 9 * s), (146 * s, cy + 24 * s, cz - 7 * s), 0)  # a mouth line
    g.ball((84 * s, cy, cz + 8 * s), (32 * s, 30 * s, 22 * s), P["skin_light"], only_air=False, replace=[P["skin"]])
    for sg in (-1, 1):
        ey = cy + sg * 30 * s
        g.ball((98 * s, ey, cz + 10 * s), 12.5 * s, P["eye_white"])
        g.ball((103 * s, cy + sg * 36 * s, cz + 10 * s), 7.0 * s, P["pupil"])
        g.ball((106 * s, cy + sg * 34 * s, cz + 14.5 * s), 2.6 * s, P["eye_glint"])
        g.ball((94 * s, ey, cz + 22 * s), (15 * s, 11 * s, 5 * s), P["skin_dark"])  # brow
        g.ball((138 * s, cy + sg * 8 * s, cz + 6 * s), 2.2 * s, P["skin_deep"])  # nostril
    g.m[:, :, :] = np.where(g.m == P["skin_light"], g.m, g.m)
    seeds = np.stack([rng.uniform(0, nx, 26), rng.uniform(0, ny, 26), rng.uniform(0, nz, 26)], 1)
    idx = np.argwhere(np.isin(g.m, [P["skin"], P["skin_light"]]))
    e = voronoi3(idx + 0.5, seeds)
    g.m[tuple(idx[e < 1.6 * max(s, 0.6)].T)] = P["vein"]
    return g, np.array([4, cy, cz - 6 * s])


def flipper_part(S, L, chord, seed, front=True):
    """A paddle running along +y from the shoulder at the grid's (4, 4, mid) corner."""
    rng = np.random.default_rng(seed)
    nx, ny, nz = int(chord * 1.6) + 10, int(L) + 10, int(18 * S) + 10
    g = Grid(nx, ny, nz)
    cz = nz / 2
    Y = (np.arange(ny) + 0.5)[None, :, None]
    X = (np.arange(nx) + 0.5)[:, None, None]
    Z = (np.arange(nz) + 0.5)[None, None, :]
    u = np.clip((Y - 4) / L, 0, 1)
    xc = chord * 0.75 - (chord * 1.05) * u ** 1.6  # sweep back
    ch = chord * (1 - u) ** 0.75 + 7 * S
    th = (13 * S) * (1 - u) ** 0.9 + 3.2
    zc = cz + 4 * S * (u ** 2) - 3 * S * np.sin(u * 3)
    q = (X - xc) / np.maximum(ch / 2, 1e-3)
    wing = (np.abs(q) <= 1) & (np.abs(Z - zc) <= th / 2 * np.clip(1 - q ** 2, 0, 1) ** 0.35) & (Y > 3) & (Y < 4 + L)
    g.m[wing] = P["skin"]
    seeds = np.stack([rng.uniform(0, nx, 14), rng.uniform(0, ny, 14), rng.uniform(0, nz, 14)], 1)
    idx = np.argwhere(g.m > 0)
    e = voronoi3(idx + 0.5, seeds)
    g.m[tuple(idx[e < 1.7].T)] = P["vein"]
    # light underside to give the paddle two tones
    below = np.zeros_like(wing)
    below[:, :, :] = (Z < zc - th * 0.1)
    sel = wing & below & (g.m == P["skin"])
    g.m[sel] = P["skin_light"]
    # claws
    for k in range(3 if front else 2):
        pos = np.array([xc.flat[0] * 0 + chord * 0.75 - chord * 1.05 * 1.0 ** 1.6 + 6, 4 + L - 2 - 3 * k, cz])
        g.ball(pos + np.array([-2 * k, 0, 0]), 3.0 * S, P["belly"], only_air=True)
    return g, np.array([chord * 0.75, 4.0, cz])


def tail_part(S, length, strands, seed):
    rng = np.random.default_rng(seed)
    n = int(length) + 20
    ny = int(60 * S) + 20
    g = Grid(n, ny, int(40 * S) + 20)
    cy, cz = ny / 2, g.shape[2] / 2
    for _ in range(strands):
        ang = rng.uniform(-1, 1)
        ln = length * rng.uniform(0.5, 1.0)
        yoff = rng.uniform(-18, 18) * S
        zoff = rng.uniform(-8, 8) * S
        k = np.arange(int(ln))
        # a graceful S wave that fans out
        wave = np.sin(k / (22.0 + 8 * rng.random()) + rng.uniform(0, 6)) * (2 + k * 0.05)
        pos = np.stack([n - 10 - k, cy + yoff + wave + ang * k * 0.12, cz + zoff - k * 0.04], 1).astype(int)
        mat = np.where((k // 8) % 3 == 0, P["kelp2"], P["kelp"])
        mat = np.where(k < ln * 0.18, P["kelp_dark"], mat)
        g.set(pos, 0)  # keep shape
        for i, p in enumerate(pos):
            g.m[p[0], p[1], p[2]] = mat[i]
        g.set(pos[-1:] + [0, 0, 1], P["flower_y"] if rng.random() < 0.5 else P["flower_p"])
    # a woven base where the strands join
    g.ball((n - 10, cy, cz), (9 * S, 14 * S, 8 * S), P["kelp_dark"])
    return g, np.array([n - 10, cy, cz])


def build_turtle(A, B, D, zhi, S, seed):
    sh = Shell(A, B, D, zhi, seed)
    return sh
