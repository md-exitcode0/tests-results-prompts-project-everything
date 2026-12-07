"""A small voxel engine: paint materials into a numpy grid, then extract the visible faces as quads."""
import numpy as np


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hexrgb(h):
    h = h.lstrip("#")
    return lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Palette:
    """Material ids -> linear colour, per-voxel jitter, emission strength and how much of it stays on by day."""

    def __init__(self):
        self.names = {"air": 0}
        self.rgb = [np.zeros(3)]
        self.jit = [0.0]
        self.glow = [0.0]
        self.floor = [0.0]

    def add(self, name, colour, jitter=0.05, glow=0.0, floor=0.0):
        self.names[name] = len(self.rgb)
        self.rgb.append(hexrgb(colour) if isinstance(colour, str) else np.asarray(colour, float))
        self.jit.append(jitter)
        self.glow.append(glow)
        self.floor.append(floor)
        return self.names[name]

    def __getitem__(self, name):
        return self.names[name]

    def arrays(self):
        return (np.array(self.rgb, np.float32), np.array(self.jit, np.float32), np.array(self.glow, np.float32),
                np.array(self.floor, np.float32))


def hash3(x, y, z, seed=0):
    h = (x.astype(np.uint32) * np.uint32(73856093)) ^ (y.astype(np.uint32) * np.uint32(19349663)) ^ \
        (z.astype(np.uint32) * np.uint32(83492791)) ^ np.uint32((seed * 2654435761) & 0xFFFFFFFF)
    h ^= h >> np.uint32(13)
    h *= np.uint32(0x5bd1e995)
    h ^= h >> np.uint32(15)
    return (h & np.uint32(0xFFFF)).astype(np.float32) / 32767.5 - 1.0  # [-1, 1]


class Grid:
    def __init__(self, nx, ny, nz):
        self.m = np.zeros((nx, ny, nz), np.uint8)
        self.shape = np.array([nx, ny, nz])
        self.rng = np.random.default_rng(1)

    # ------------------------------------------------------------ regions
    def _reg(self, lo, hi):
        lo = np.maximum(np.floor(lo).astype(int), 0)
        hi = np.minimum(np.ceil(hi).astype(int), self.shape)
        if np.any(hi <= lo):
            return None
        sl = tuple(slice(a, b) for a, b in zip(lo, hi))
        ax = np.ogrid[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]
        return sl, [a + 0.5 for a in ax]

    def _put(self, sl, mask, mat, only_air=False, replace=None):
        v = self.m[sl]
        if only_air:
            mask = mask & (v == 0)
        if replace is not None:
            mask = mask & np.isin(v, replace)
        v[mask] = mat

    # ------------------------------------------------------------ primitives (integer voxel coordinates, upper bound exclusive)
    def box(self, lo, hi, mat, **kw):
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        r = self._reg(lo, hi)
        if r is None:
            return
        sl, _ = r
        self._put(sl, np.ones(self.m[sl].shape, bool), mat, **kw)

    def ball(self, c, rad, mat, flat=1.0, fuzz=0.0, **kw):
        """Ellipsoid; `rad` scalar or per-axis; `fuzz` randomly erodes the surface (leaves)."""
        c = np.asarray(c, float)
        rad = np.broadcast_to(np.asarray(rad, float), (3,))
        r = self._reg(c - rad - 1, c + rad + 1)
        if r is None:
            return
        sl, (X, Y, Z) = r
        d = ((X - c[0]) / rad[0]) ** 2 + ((Y - c[1]) / rad[1]) ** 2 + ((Z - c[2]) / rad[2]) ** 2
        mask = d <= 1.0
        if fuzz:
            noise = self.rng.random(mask.shape)
            mask &= noise > fuzz * np.clip((d - 0.55) / 0.45, 0, 1)
        self._put(sl, mask, mat, **kw)

    def cyl(self, c, rad, z0, z1, mat, axis=2, taper=1.0, **kw):
        """Cylinder around the line through c (2-vector in the other two axes) along `axis`."""
        c = np.asarray(c, float)
        o = [a for a in range(3) if a != axis]
        lo, hi = np.zeros(3), np.zeros(3)
        lo[axis], hi[axis] = z0, z1
        lo[o[0]], hi[o[0]] = c[0] - rad - 1, c[0] + rad + 1
        lo[o[1]], hi[o[1]] = c[1] - rad - 1, c[1] + rad + 1
        r = self._reg(lo, hi)
        if r is None:
            return
        sl, co = r
        s = (co[axis] - z0) / max(z1 - z0, 1e-6)
        rr = rad * (1 + (taper - 1) * s)
        d2 = (co[o[0]] - c[0]) ** 2 + (co[o[1]] - c[1]) ** 2
        mask = (d2 <= rr ** 2) & (co[axis] >= z0) & (co[axis] <= z1)
        self._put(sl, mask, mat, **kw)

    def stroke(self, pts, rad, mat, step=0.7, **kw):
        """A thick polyline: balls of radius `rad` (scalar or per-point) strung along it."""
        pts = np.asarray(pts, float)
        rads = np.broadcast_to(np.asarray(rad, float), (len(pts),))
        for a in range(len(pts) - 1):
            n = max(int(np.linalg.norm(pts[a + 1] - pts[a]) / step), 1)
            for k in range(n + 1):
                u = k / n
                self.ball(pts[a] + (pts[a + 1] - pts[a]) * u, rads[a] + (rads[a + 1] - rads[a]) * u, mat, **kw)

    def set(self, xyz, mat, only_air=False):
        xyz = np.asarray(xyz, int).reshape(-1, 3)
        ok = np.all((xyz >= 0) & (xyz < self.shape), 1)
        xyz = xyz[ok]
        if only_air:
            xyz = xyz[self.m[xyz[:, 0], xyz[:, 1], xyz[:, 2]] == 0]
        self.m[xyz[:, 0], xyz[:, 1], xyz[:, 2]] = mat

    def carve(self, lo, hi):
        self.box(lo, hi, 0)

    def stamp(self, other, at, **kw):
        """Copy another grid in (non-air voxels only)."""
        at = np.asarray(at, int)
        lo = np.maximum(at, 0)
        hi = np.minimum(at + other.shape, self.shape)
        if np.any(hi <= lo):
            return
        src = other.m[tuple(slice(a - b, c - b) for a, b, c in zip(lo, at, hi))]
        dst = self.m[tuple(slice(a, b) for a, b in zip(lo, hi))]
        m = src > 0
        if kw.get("only_air"):
            m &= dst == 0
        dst[m] = src[m]

    def count(self):
        return int((self.m > 0).sum())

    # ------------------------------------------------------------ meshing
    def mesh(self, pal, seed=0, origin=(0, 0, 0), skip=(), only=None, exclude=()):
        rgb, jit, glow, floor = pal.arrays()
        solid = self.m > 0
        for s in skip:
            solid &= self.m != s
        P, FC, FG = [], [], []
        pad = np.pad(solid, 1)
        for ax in range(3):
            b, c = (ax + 1) % 3, (ax + 2) % 3
            for sgn in (1, -1):
                sl = [slice(1, -1)] * 3
                sl[ax] = slice(2, None) if sgn > 0 else slice(0, -2)
                nb = pad[tuple(sl)]
                idx = np.nonzero(solid & ~nb)
                if len(idx[0]) == 0:
                    continue
                if only is not None or len(exclude):
                    mm = self.m[idx]
                    sel = np.isin(mm, only) if only is not None else ~np.isin(mm, exclude)
                    idx = tuple(a[sel] for a in idx)
                    if len(idx[0]) == 0:
                        continue
                n = len(idx[0])
                base = np.stack(idx, 1).astype(np.float32)
                base[:, ax] += 1.0 if sgn > 0 else 0.0
                corner = np.zeros((4, 3), np.float32)
                corner[:, b] = (0, 1, 1, 0)
                corner[:, c] = (0, 0, 1, 1)
                if sgn < 0:
                    corner = corner[::-1]
                P.append((base[:, None, :] + corner[None]).astype(np.float32))
                mid = self.m[idx]
                h = hash3(idx[0], idx[1], idx[2], seed + 11)
                shade = 1.0 + jit[mid] * h
                # a hint of ambient occlusion-ish colour variation: sides slightly darker than tops
                FC.append(np.concatenate([rgb[mid] * shade[:, None], floor[mid][:, None]], 1))
                FG.append(glow[mid])
        if not P:
            return dict(P=np.zeros((0, 4, 3), np.float32), fc=np.zeros((0, 4), np.float32), fg=np.zeros(0, np.float32))
        P = np.concatenate(P) - np.asarray(origin, np.float32)
        return dict(P=P.astype(np.float32), fc=np.concatenate(FC).astype(np.float32), fg=np.concatenate(FG).astype(np.float32))


def save(asset, path):
    np.savez(path, **asset)


def load(path):
    z = np.load(path)
    return {k: z[k] for k in z.files}


def mirror_y(a):
    P = a["P"].copy()
    P[..., 1] *= -1
    return dict(a, P=np.ascontiguousarray(P[:, ::-1]))
