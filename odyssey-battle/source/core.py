"""Vector drawing core: geometry accumulation, shapes, easing, noise."""
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

PI = np.pi

# material ids (the style shader gives each a colour per art style)
(SKY, SKIN, SKINF, BRONZE, RED, CLOTH, HAIR, WOOD, STONE, INCISE, WHITE, WATER, WATER2, SAIL, SHIELD, EMBLEM,
 SCALES, ROCK, GOLD, BLOOD, MOON, GROUND, BLADE, GIANT, IRIS, FAR, WOOL, ROPE, TUNIC, BLACK, WOOD2, FOAM) = range(32)
NMAT = 32


def ease(a, b, t):
    u = np.clip((t - a) / (b - a), 0.0, 1.0)
    return float(u * u * (3 - 2 * u))


def lin(a, b, t):
    return float(np.clip((t - a) / (b - a), 0.0, 1.0))


def lerp(a, b, u):
    return a + (b - a) * u


def keys(t, ks):
    """Smoothly interpolated keyframes [(time, value or tuple)]."""
    if t <= ks[0][0]:
        return np.array(ks[0][1], float) if np.ndim(ks[0][1]) else ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b:
            u = ease(a, b, t)
            r = np.array(va, float) * (1 - u) + np.array(vb, float) * u
            return r if r.ndim else float(r)
    return np.array(ks[-1][1], float) if np.ndim(ks[-1][1]) else ks[-1][1]


def h1(i, k=0):
    """Deterministic hash in [0,1)."""
    x = np.sin(i * 127.1 + k * 311.7 + 17.3) * 43758.5453
    return float(x - np.floor(x))


def noise1(x, k=0):
    i = np.floor(x)
    f = x - i
    f = f * f * (3 - 2 * f)
    return h1(i, k) * (1 - f) + h1(i + 1, k) * f


def rot(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]])


def tess(pts):
    tris = tessellate_polygon([[Vector((float(x), float(y), 0.0)) for x, y in pts]])
    return np.array(tris, np.int32).reshape(-1, 3)


def fan(n):
    i = np.arange(1, n - 1, dtype=np.int32)
    return np.stack([np.zeros_like(i), i, i + 1], 1)


def ellipse_pts(c, rx, ry, ang=0.0, n=24, a0=0.0, a1=2 * PI):
    a = np.linspace(a0, a1, n, endpoint=abs(a1 - a0 - 2 * PI) > 1e-6)
    p = np.stack([rx * np.cos(a), ry * np.sin(a)], 1)
    return p @ rot(ang).T + np.asarray(c, float)


def spline(ctrl, n=8, closed=False):
    """Catmull-Rom through control points."""
    p = np.asarray(ctrl, float)
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i:i + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(p[-2:-1])
    return np.vstack(out)


def ribbon(path, widths):
    """Triangles for a stroke of varying width along a polyline."""
    p = np.asarray(path, float)
    n = len(p)
    w = np.broadcast_to(np.asarray(widths, float), (n,)) if np.ndim(widths) < 1 or len(np.atleast_1d(widths)) == n \
        else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(widths)), widths)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1)[:, None], 1e-9)
    nr = np.stack([-d[:, 1], d[:, 0]], 1)
    v = np.empty((2 * n, 2))
    v[0::2] = p + nr * (w / 2)[:, None]
    v[1::2] = p - nr * (w / 2)[:, None]
    i = np.arange(n - 1, dtype=np.int32) * 2
    t = np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i + 1, i + 3, i + 2], 1)])
    return v, t


class Geo:
    """Painter's-order triangle soup. Larger z is farther away."""

    def __init__(self):
        self.items = []
        self.seq = 0
        self.oid = 1

    def next_oid(self, n=1):
        self.oid += n
        return self.oid - n

    def raw(self, verts, tris, data, z, order=0):
        self.seq += 1
        self.items.append((-z, order, self.seq, verts, tris, data, z))

    def add(self, pts, mat, z=0.0, shade=1.0, tris=None, oid=None, order=0):
        pts = np.asarray(pts, float)
        if len(pts) < 3:
            return
        if tris is None:
            tris = tess(pts)
        if oid is None:
            oid = self.next_oid()
        data = np.empty((len(pts), 4), np.float32)
        data[:, 0] = mat
        data[:, 1] = shade
        data[:, 2] = (oid % 251) / 251.0 + 0.002
        data[:, 3] = 0
        self.raw(pts, tris, data, z, order)

    def ellipse(self, c, rx, ry, mat, z=0.0, ang=0.0, n=24, **kw):
        self.add(ellipse_pts(c, rx, ry, ang, n), mat, z, tris=fan(n), **kw)

    def circle(self, c, r, mat, z=0.0, n=24, **kw):
        self.ellipse(c, r, r, mat, z, 0.0, n, **kw)

    def stroke(self, path, widths, mat, z=0.0, **kw):
        v, t = ribbon(path, widths)
        self.add(v, mat, z, tris=t, **kw)

    def rect(self, x0, y0, x1, y1, mat, z=0.0, **kw):
        self.add([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], mat, z, tris=fan(4), **kw)

    def arrays(self):
        if not self.items:
            return None
        self.items.sort(key=lambda it: (it[0], it[1], it[2]))
        vs, ts, ds, off = [], [], [], 0
        for _, _, _, v, t, d, z in self.items:
            n = len(v)
            p = np.empty((n, 3), np.float32)
            p[:, :2] = v
            p[:, 2] = z
            vs.append(p)
            ts.append(t + off)
            ds.append(d)
            off += n
        return np.concatenate(vs), np.concatenate(ds), np.concatenate(ts).astype(np.int32)


# effect sprite types
GLOW, FLAME, SMOKE, SPARK, COOL, SPRAY = range(6)


class FX:
    def __init__(self):
        self.q = []

    def sprite(self, c, w, h, kind, power=1.0, seed=0.0, z=0.0, ang=0.0):
        self.q.append((c[0], c[1], w, h, ang, z, kind, power, seed))

    def arrays(self):
        if not self.q:
            return None
        q = np.array(self.q, float)
        n = len(q)
        corner = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)], float)
        local = corner[None] * q[:, None, 2:4]
        ca, sa = np.cos(q[:, 4])[:, None], np.sin(q[:, 4])[:, None]
        x = local[..., 0] * ca - local[..., 1] * sa + q[:, None, 0]
        y = local[..., 0] * sa + local[..., 1] * ca + q[:, None, 1]
        pos = np.stack([x, y, np.repeat(q[:, 5:6], 4, 1)], 2).reshape(-1, 3).astype(np.float32)
        uv = np.broadcast_to(corner, (n, 4, 2)).reshape(-1, 2).astype(np.float32).copy()
        dat = np.concatenate([np.repeat(q[:, None, 6:9], 4, 1), np.zeros((n, 4, 1))], 2).reshape(-1, 4).astype(np.float32)
        base = (np.arange(n) * 4)[:, None, None]
        tris = (base + np.array([(0, 1, 2), (0, 2, 3)])[None]).reshape(-1, 3).astype(np.int32)
        return pos, uv, dat, tris
