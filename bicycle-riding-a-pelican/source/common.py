"""Maths and mesh helpers shared by every part of the film (numpy only)."""
import numpy as np

UP = np.array([0.0, 0.0, 1.0])


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def norm(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def curve(keys, t):
    """Monotone cubic through (time, value) keys; values may be tuples."""
    x = np.array([k[0] for k in keys], float)
    y = np.array([k[1] for k in keys], float)
    if y.ndim == 2:
        return np.array([curve([(a, b[i]) for a, b in zip(x, y)], t) for i in range(y.shape[1])])
    if len(x) == 1:
        return float(y[0])
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    tt = np.clip(t, x[0], x[-1])
    i = np.clip(np.searchsorted(x, tt, side="right") - 1, 0, len(x) - 2)
    u = (tt - x[i]) / h[i]
    u2, u3 = u * u, u * u * u
    r = ((2 * u3 - 3 * u2 + 1) * y[i] + (u3 - 2 * u2 + u) * h[i] * m[i]
         + (-2 * u3 + 3 * u2) * y[i + 1] + (u3 - u2) * h[i] * m[i + 1])
    return float(r) if np.ndim(r) == 0 else r


def rot(axis, a):
    """3x3 rotation of angle a about axis."""
    x, y, z = norm(axis)
    c, s = np.cos(a), np.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def euler(yaw=0.0, pitch=0.0, roll=0.0):
    """Heading about Z, nose-up pitch, roll about the forward (X) axis."""
    return rot((0, 0, 1), yaw) @ rot((0, 1, 0), -pitch) @ rot((1, 0, 0), roll)


class Xf:
    """Rigid transform p -> R p + t."""

    def __init__(self, t=(0, 0, 0), R=None, s=1.0):
        self.t = np.asarray(t, float)
        self.R = np.eye(3) if R is None else R
        self.s = s

    def __call__(self, P):
        return (np.asarray(P) * self.s) @ self.R.T + self.t

    def vec(self, v):
        return np.asarray(v) @ self.R.T

    def inv(self, P):
        return ((np.asarray(P) - self.t) @ self.R) / self.s

    def __matmul__(self, o):
        return Xf(self(o.t), self.R @ o.R, self.s * o.s)


def about(pivot, R):
    pivot = np.asarray(pivot, float)
    return Xf(pivot - R @ pivot, R)


def bezier(p0, p1, p2, p3, u):
    u = np.asarray(u, float)[..., None]
    v = 1 - u
    return v ** 3 * np.asarray(p0) + 3 * v * v * u * np.asarray(p1) + 3 * v * u * u * np.asarray(p2) + u ** 3 * np.asarray(p3)


def grid_faces(nr, ns, wrap=True):
    F = []
    for i in range(nr - 1):
        for j in range(ns if wrap else ns - 1):
            k = (j + 1) % ns
            F.append((i * ns + j, i * ns + k, (i + 1) * ns + k, (i + 1) * ns + j))
    return F


def loft_faces(nr, ns, caps=True):
    F = grid_faces(nr, ns, True)
    if caps:
        F.append(tuple(range(ns))[::-1])
        F.append(tuple((nr - 1) * ns + j for j in range(ns)))
    return F


def frames(path):
    """Parallel-transport frames along a polyline: tangents and two normals."""
    path = np.asarray(path, float)
    T = norm(np.gradient(path, axis=0))
    ref = np.array([0.0, 1.0, 0.0]) if abs(T[0][1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    n = norm(ref - T[0] * np.dot(ref, T[0]))
    N = []
    for i in range(len(path)):
        n = norm(n - T[i] * np.dot(n, T[i]))
        N.append(n)
    N = np.array(N)
    return T, N, np.cross(T, N)


def tube(path, radius, seg=8):
    path = np.asarray(path, float)
    _, N, B = frames(path)
    r = np.broadcast_to(np.asarray(radius, float), (len(path),))
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    ring = N[:, None, :] * np.cos(a)[None, :, None] + B[:, None, :] * np.sin(a)[None, :, None]
    return (path[:, None, :] + ring * r[:, None, None]).reshape(-1, 3)


def torus(R, r, nu=48, nv=10, ry=None):
    """Ring in the XZ plane (axle along Y)."""
    u = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    v = np.linspace(0, 2 * np.pi, nv, endpoint=False)
    U, V = np.meshgrid(u, v, indexing="ij")
    rr = R + r * np.cos(V)
    return np.stack([rr * np.cos(U), (ry or r) * np.sin(V), rr * np.sin(U)], -1).reshape(-1, 3)


def torus_faces(nu=48, nv=10):
    F = []
    for i in range(nu):
        k = (i + 1) % nu
        for j in range(nv):
            m = (j + 1) % nv
            F.append((i * nv + j, k * nv + j, k * nv + m, i * nv + m))
    return F


def sphere(r=1.0, nu=24, nv=16):
    """Pole along +Z. Rows run pole to pole."""
    th = np.linspace(0.0015, np.pi - 0.0015, nv)
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    T, P = np.meshgrid(th, ph, indexing="ij")
    return np.stack([np.sin(T) * np.cos(P), np.sin(T) * np.sin(P), np.cos(T)], -1).reshape(-1, 3) * r


def cap(r, angle, nu=24, nv=10):
    """Spherical cap around +Z reaching `angle` from the pole."""
    th = np.linspace(0.002, angle, nv)
    ph = np.linspace(0, 2 * np.pi, nu, endpoint=False)
    T, P = np.meshgrid(th, ph, indexing="ij")
    return np.stack([np.sin(T) * np.cos(P), np.sin(T) * np.sin(P), np.cos(T)], -1).reshape(-1, 3) * r


def basis_from_z(z, x_hint=(1, 0, 0)):
    z = norm(z)
    x = np.asarray(x_hint, float)
    x = x - z * np.dot(x, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([0.0, 1.0, 0.0]) - z * z[1]
    x = norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def basis_from_x(x, up=UP):
    x = norm(x)
    y = np.cross(up, x)
    if np.linalg.norm(y) < 1e-6:
        y = np.cross((0, 1, 0), x)
    y = norm(y)
    return np.stack([x, y, np.cross(x, y)], 1)


def ik2(a, b, l1, l2, pole):
    """Knee position for a two-bone chain from a to b, bending towards pole."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = min(max(np.linalg.norm(d), abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    d = norm(d)
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = np.sqrt(max(l1 * l1 - x * x, 0.0))
    p = np.asarray(pole, float)
    p = norm(p - d * np.dot(p, d))
    return a + d * x + p * h


class Rig:
    """A bag of named parts with fixed topology; subclasses compute their vertices."""

    def __init__(self):
        self.parts = []  # (name, material, faces, nverts, colours)

    def part(self, name, mat, faces, nverts, col=(1, 1, 1)):
        col = np.asarray(col, np.float32)
        if col.ndim == 1:
            col = np.tile(col, (nverts, 1))
        assert len(col) == nverts, (name, len(col), nverts)
        self.parts.append((name, mat, faces, nverts, col))
