"""The drone: one continuous camera path (no cuts), defined by anchored waypoints and a smoothed spline.

Waypoints are (t, anchor, position, look, roll, lens): positions are in the anchor's frame (a turtle, the world, a bird, the dragon...),
look=None means "look where you are going", roll is extra roll in degrees on top of the automatic banking.
"""
import math
import os

import numpy as np
from mathutils import Matrix, Vector

import world as W

DUR = W.DUR
FPS = 30
TURTLE = {sp["name"]: sp for sp in W.TURTLES}
_FIELDS = {}


def field(name):
    if name not in _FIELDS:
        d = np.load(os.path.join(W.ASSETS, name + "_dist.npy")).astype(np.float32)
        o = np.load(os.path.join(W.ASSETS, name + "_org.npy"))
        _FIELDS[name] = (d, o)
    return _FIELDS[name]


def lookup(name, q):
    """distance (capped at 60) at a point in a turtle's own frame"""
    d, o = field(name)
    i, j, k = int((q[0] + o[0]) // 2), int((q[1] + o[1]) // 2), int((q[2] + o[2]) // 2)
    if i < 0 or j < 0 or k < 0 or i >= d.shape[0] or j >= d.shape[1] or k >= d.shape[2]:
        return 60.0
    return float(d[i, j, k])


_INV = {}


def inv_of(name, t):
    key = (name, round(t * 120))
    if key not in _INV:
        if len(_INV) > 4000:
            _INV.clear()
        _INV[key] = W.turtle_matrix(TURTLE[name], t).inverted()
    return _INV[key]


def clearance(p, t, grad=False):
    """Distance to the nearest turtle-body voxel (any turtle), and the world-space direction pointing away from it."""
    best, bestg = 60.0, None
    for name in TURTLE:
        sp = TURTLE[name]
        c = Vector(sp["pos"])
        if (Vector(p) - c).length > sp["A"] * 1.9 + 40:
            continue
        Mi = inv_of(name, t)
        q = Mi @ Vector(p)
        dd = lookup(name, q)
        if dd < best:
            best = dd
            if grad and dd < 59:
                g = np.array([lookup(name, q + Vector(e)) - lookup(name, q - Vector(e)) for e in ((2, 0, 0), (0, 2, 0), (0, 0, 2))])
                bestg = np.array(Mi.to_3x3().inverted() @ Vector(g)) if np.linalg.norm(g) > 1e-6 else None
    return (best, bestg) if grad else best




def frame_of(anchor, t):
    """4x4 matrix taking anchor-local offsets to world at time t."""
    if anchor == "W":
        return Matrix.Identity(4)
    if anchor in TURTLE:
        return W.turtle_matrix(TURTLE[anchor], t)
    kind, k = anchor
    if kind == "flock":
        pos, yaw = W.bird_state(k, 0, t)
        return W.xf(pos, (0, 0, yaw))
    if kind == "ship":
        pos, yaw = W.ship_state(k, t)
        return W.xf(pos, (0, 0, yaw))
    if kind == "dragon":   # k = segment index
        p, d = W.dragon_frame(k, t)
        return W.xf(p, (0, -math.asin(max(min(d.z, 1), -1)), math.atan2(d.y, d.x)))
    raise KeyError(anchor)


def to_world(anchor, p, t):
    return np.array(frame_of(anchor, t) @ Vector(p))


class Wp:
    def __init__(self, t, anchor, pos, look=None, roll=0.0, lens=None, look_anchor=None, clear=10.0):
        self.t, self.anchor, self.pos, self.look, self.roll, self.lens, self.clear = t, anchor, pos, look, roll, lens, clear
        self.look_anchor = look_anchor or anchor


def hermite(ts, vs, tq):
    """Cubic Hermite through (ts, vs) with Catmull-Rom tangents (works for non-uniform times and vector values)."""
    ts = np.asarray(ts, float)
    vs = np.asarray(vs, float)
    n = len(ts)
    m = np.zeros_like(vs)
    for i in range(n):
        a, b = max(i - 1, 0), min(i + 1, n - 1)
        m[i] = (vs[b] - vs[a]) / (ts[b] - ts[a])
    idx = np.clip(np.searchsorted(ts, tq, side="right") - 1, 0, n - 2)
    h = ts[idx + 1] - ts[idx]
    u = ((tq - ts[idx]) / h)[:, None]
    u2, u3 = u * u, u * u * u
    h = h[:, None]
    return ((2 * u3 - 3 * u2 + 1) * vs[idx] + (u3 - 2 * u2 + u) * h * m[idx] + (-2 * u3 + 3 * u2) * vs[idx + 1] + (u3 - u2) * h * m[idx + 1])


def gauss(a, sigma_samples):
    if sigma_samples <= 0.01:
        return a
    r = int(sigma_samples * 3)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma_samples) ** 2)
    k /= k.sum()
    pad = np.pad(a, [(r, r)] + [(0, 0)] * (a.ndim - 1), mode="edge")
    return np.stack([np.convolve(pad[:, c], k, "valid") for c in range(a.shape[1])], 1) if a.ndim > 1 else np.convolve(pad, k, "valid")


RATE = 120.0
ROLLS = [(20.45, 21.45, 1), (28.1, 29.1, -1), (34.7, 35.7, 1), (41.3, 42.3, -1)]
_CT = {}


def creature_table(rate=30.0):
    """centres (T, N, 3) and radii (N,) of everything that flies: airships, dragon, cranes."""
    if "c" not in _CT:
        T = int(DUR * rate) + 2
        cs, rs = [], []
        for k in range(len(W.SHIPS)):
            cs.append([np.array(W.ship_state(k, i / rate)[0]) + np.array([0, 0, 18]) for i in range(T)]); rs.append(72.0)
        for i in range(W.N_DRAGON):
            if i == 0:  # the head is 140 units long: a chain of spheres along its axis
                for s, r in ((15.0, 52.0), (58.0, 52.0), (96.0, 40.0)):
                    cs.append([np.array(W.dragon_frame(0, t / rate)[0]) + s * np.array(W.dragon_frame(0, t / rate)[1]) for t in range(T)]); rs.append(r)
            else:
                cs.append([np.array(W.dragon_frame(i, t / rate)[0]) for t in range(T)]); rs.append(26.0)
        for k, f in enumerate(W.FLOCKS):
            for i in range(f[5]):
                cs.append([np.array(W.bird_state(k, i, t / rate)[0]) for t in range(T)]); rs.append(16.0)
        _CT["c"] = np.array(cs).transpose(1, 0, 2)
        _CT["r"] = np.array(rs)
        _CT["rate"] = rate
    return _CT["c"], _CT["r"], _CT["rate"]


def full_clearance(p, t):
    """(distance to the nearest solid thing, direction away from it): turtles' voxels, ships, dragon, cranes."""
    c, g = clearance(p, t, grad=True)
    C, R, rate = creature_table()
    ti = min(int(t * rate), C.shape[0] - 1)
    d = np.linalg.norm(C[ti] - p, axis=1) - R
    j = int(np.argmin(d))
    if d[j] < c:
        c, g = float(d[j]), np.asarray(p, float) - C[ti][j]
    return c, g




def build(wps, smooth_pos=0.10, smooth_look=0.16, bank_gain=0.45, bank_max=22.0, look_ahead=0.55, flat_look=0.55):
    wps = sorted(wps, key=lambda w: w.t)
    ts = [w.t for w in wps]
    P = np.array([to_world(w.anchor, w.pos, w.t) for w in wps])
    tq = np.arange(0, DUR + 1e-9, 1.0 / RATE)
    pos = gauss(hermite(ts, P, tq), smooth_pos * RATE)
    cl = hermite(ts, np.array([[w.clear] for w in wps]), tq)[:, 0]
    for _ in range(4):   # push the path off foliage, roofs and shells
        disp = np.zeros_like(pos)
        for i in range(len(pos)):
            c, g = full_clearance(pos[i], tq[i])
            if c < cl[i] and g is not None and np.linalg.norm(g) > 1e-6:
                disp[i] = g / np.linalg.norm(g) * (cl[i] - c) * 0.9
        if not disp.any():
            break
        pos = pos + gauss(disp, 0.22 * RATE)

    def pos_at(t):
        i = np.clip((np.asarray(t) * RATE).astype(int), 0, len(pos) - 1)
        return pos[i]

    L = []
    for w in wps:
        if w.look is None:
            q = np.array(pos_at(min(w.t + look_ahead, DUR)))
            c0 = np.array(pos_at(w.t))
            q[2] = c0[2] + (q[2] - c0[2]) * flat_look
            L.append(q)
        else:
            L.append(to_world(w.look_anchor, w.look, w.t))
    look = gauss(hermite(ts, np.array(L), tq), smooth_look * RATE)
    # automatic banking from lateral acceleration, then the waypoints' manual roll
    v = np.gradient(pos, 1.0 / RATE, axis=0)
    a = np.gradient(gauss(v, 0.12 * RATE), 1.0 / RATE, axis=0)
    vh = np.maximum(np.hypot(v[:, 0], v[:, 1]), 25.0)
    alat = (v[:, 0] * a[:, 1] - v[:, 1] * a[:, 0]) / vh
    bank = np.clip(np.degrees(np.arctan(bank_gain * alat / 170.0)), -bank_max, bank_max)
    bank = gauss(bank[:, None], 0.18 * RATE)[:, 0]
    manual = hermite(ts, np.array([[w.roll] for w in wps]), tq)[:, 0]
    barrel = np.zeros_like(tq)
    for t0, t1, d in ROLLS:
        u = np.clip((tq - t0) / (t1 - t0), 0, 1)
        barrel += d * 360.0 * np.where(u < 0.5, 4 * u ** 3, 1 - (-2 * u + 2) ** 3 / 2)
    roll = bank + manual + barrel
    lens_w = [(w.t, w.lens) for w in wps if w.lens is not None]
    lens = hermite([t for t, _ in lens_w], np.array([[l] for _, l in lens_w]), tq)[:, 0]
    return dict(t=tq, pos=pos, look=look, roll=roll, lens=lens, speed=np.linalg.norm(v, axis=1))


class Rig:
    def __init__(self, wps, **kw):
        self.d = build(wps, **kw)
        self.wps = wps

    def at(self, t):
        d = self.d
        i = min(max(t * RATE, 0), len(d["t"]) - 1.001)
        k, f = int(i), i - int(i)
        g = lambda a: a[k] * (1 - f) + a[k + 1] * f
        return g(d["pos"]), g(d["look"]), math.radians(g(d["roll"])), float(g(d["lens"]))

    def cams(self, t, shutter_dt=1.0 / FPS):
        out = []
        for dt in (-shutter_dt, 0.0, shutter_dt):
            p, l, r, _ = self.at(min(max(t + dt, 0), DUR))
            out.append((p, l, r))
        return out, self.at(t)[3]


# ------------------------------------------------------------------ the route
def to_local(anchor, pw, t):
    return np.array(frame_of(anchor, t).inverted() @ Vector(pw))


def orbit(anchor, c, r0, r1, z0, z1, a0, sweep, t0, t1, n, look_dz=6.0, lens=18.0, roll=0.0, prev=None, clear=10.0):
    """A helix around c=(x,y) in the anchor's frame, looking at the axis. a0=None: start on the side the camera arrives from (prev, world)."""
    if a0 is None:
        q = to_local(anchor, prev, t0)
        a0 = math.degrees(math.atan2(q[1] - c[1], q[0] - c[0]))
    out = []
    for k in range(n):
        u = k / (n - 1)
        a = math.radians(a0 + sweep * u)
        r = r0 + (r1 - r0) * u
        z = z0 + (z1 - z0) * u
        out.append(Wp(t0 + (t1 - t0) * u, anchor, (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z), (c[0], c[1], z + look_dz), roll, lens, clear=clear))
    return out


def route():
    w = []
    A = w.append
    # ---- 0-4.6  dawn: up the long waterfall
    # the front-right flipper beats through x 55..135, y -125..-310, z -90..-23: climb outside its tip, then cross over it
    A(Wp(0.0, "W", (40, -250, -262), (72, -154, -120), 0, 17))
    A(Wp(1.1, "W", (66, -262, -178), (72, -154, -55), 0, 16))
    A(Wp(2.1, "W", (92, -346, -92), (72, -154, -5), 0, 16))
    A(Wp(2.8, "W", (100, -322, -12), (66, -150, 14), 0, 17))
    A(Wp(3.4, "W", (92, -250, 24), (50, -130, 18), 0, 17))
    A(Wp(4.0, "W", (72, -182, 26), (30, -118, 12), 0, 17))
    # ---- 4.6-9.7  river skim, pond, up the cascade
    A(Wp(4.4, "W", (58, -141, 14), None, 0, 17))
    A(Wp(5.0, "W", (38, -121, 13), None, 0, 17))
    A(Wp(5.65, "W", (14, -108, 13), None, 0, 17))
    A(Wp(6.3, "W", (-14, -98, 13), None, 0, 17))
    A(Wp(6.9, "W", (-42, -86, 13), None, 0, 17))
    A(Wp(7.4, "W", (-66, -72, 15), (-118, -67, 60), 0, 17))
    A(Wp(8.2, "W", (-92, -64, 34), (-118, -67, 96), 0, 17))
    A(Wp(9.0, "W", (-112, -60, 100), (-95, -20, 60), 0, 18))
    # ---- 9.0-10.8  over the hall and through the pagoda corridor
    A(Wp(9.7, "W", (-86, -6, 52), (-44, 0, 25), 0, 17, clear=6))
    A(Wp(10.15, "W", (-48, 0, 25), (14, 0, 25), 0, 15, clear=2.5))
    A(Wp(10.75, "W", (12, 0, 25), None, 0, 15, clear=2.5))
    # ---- 10.8-13.9  corkscrew up the pagoda
    w += orbit("W", (-15, 0), 104, 80, 40, 170, -10, 430, 11.1, 13.9, 9, look_dz=6, lens=18)
    # ---- 13.9-15.2  over the spire and dive down the avenue
    A(Wp(14.5, "W", (30, 12, 172), (70, 0, 40), 0, 17))
    A(Wp(15.1, "W", (58, 4, 92), (110, 0, 12), 0, 16))
    # ---- 15.2-17.6  torii gates, plaza
    A(Wp(15.7, "W", (50, 0, 20), None, 0, 15))
    A(Wp(16.15, "W", (80, 0, 7), None, 0, 15, clear=3))
    A(Wp(16.65, "W", (118, -1, 6), None, 0, 15, clear=3))
    A(Wp(17.25, "W", (156, 0, 16), None, 0, 17))
    # ---- 17.6-20.5 over the head, past the eye
    A(Wp(18.1, "W", (205, 8, 58), (300, 47, -2), 0, 18))
    A(Wp(18.9, "W", (270, 78, 36), (300, 47, -2), 0, 17))
    A(Wp(19.5, "W", (318, 92, 10), (300, 47, -2), 0, 15))
    A(Wp(20.2, "W", (372, 40, -14), (420, -60, -40), 0, 16))
    # ---- 20.5-22.4 boost to the lighthouse turtle
    A(Wp(21.0, "W", (392, -105, -25), None, 0, 22))
    A(Wp(21.7, "W", (412, -205, -5), None, 0, 22))
    # ---- 22.4-25.4 orbit the lighthouse (sunset)
    w += orbit("light", (8, 0), 112, 74, 36, 128, None, 330, 22.3, 25.3, 9, look_dz=18, lens=18, prev=(412, -205, -5), clear=14)
    # ---- 25.4-27.8 baby turtle b1
    A(Wp(26.0, "W", (350, -480, 70), (290, -570, -20), 0, 19))
    w += orbit("b1", (0, 0), 92, 78, 44, 26, None, 220, 26.5, 27.8, 6, look_dz=0, lens=18, prev=(350, -480, 70), clear=14)
    # ---- 27.8-29.4 boost along the cloud sea to the crystal turtle
    A(Wp(28.6, "W", (110, -600, -75), None, 0, 22))
    # ---- 29.4-32.4 crystal turtle at night
    w += orbit("crystal", (0, 0), 124, 100, 62, 36, None, 400, 29.5, 32.4, 9, look_dz=0, lens=18, prev=(110, -600, -75), clear=14)
    # ---- 32.4-34.6 b2, the dragon
    A(Wp(33.2, "W", (-250, -520, 10), (-330, -470, -70), 0, 19))
    w += orbit("b2", (0, 0), 92, 78, 40, 28, None, 200, 33.6, 34.6, 5, look_dz=0, lens=18, prev=(-250, -520, 10), clear=14)
    # ---- 34.6-36 boost to the garden turtle
    A(Wp(35.5, "W", (-470, -300, 60), None, 0, 22))
    w += orbit("garden", (0, 0), 134, 108, 80, 50, None, 380, 36.3, 38.7, 8, look_dz=-4, lens=18, prev=(-470, -300, 60), clear=14)
    # ---- 38.7-41  b3
    A(Wp(39.5, "W", (-540, 120, 30), None, 0, 19))
    w += orbit("b3", (0, 0), 112, 98, 54, 40, None, 200, 39.9, 40.8, 5, look_dz=0, lens=18, prev=(-540, 120, 30), clear=14)
    # ---- 41-45 rise and pull back for the whole fleet at dawn
    A(Wp(42.0, "W", (-470, 300, 170), (-300, 100, 0), 0, 20))
    A(Wp(43.6, "W", (-560, 390, 250), (-150, 0, 10), 0, 22))
    A(Wp(45.0, "W", (-640, 470, 290), (-100, 0, 0), 0, 24))
    return w


def check(rig, step=1.0 / 30):
    d = rig.d
    bad = []
    for t in np.arange(0, DUR, step):
        p = rig.at(t)[0]
        c = full_clearance(p, t)[0]
        if c < 2.5:
            bad.append((round(t, 2), round(c, 1), tuple(np.round(p).astype(int))))
    return bad
