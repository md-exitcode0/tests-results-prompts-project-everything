"""Water that has left the sea: droplets and mist as ballistic particles, plus foam and rings left on it."""
import numpy as np

from common import Rig, norm, smooth

ND, NM = 9000, 640


def icosphere():
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [norm(p) for p in v]
    cache = {}

    def mid(a, b):
        key = (min(a, b), max(a, b))
        if key not in cache:
            cache[key] = len(v)
            v.append(norm(v[a] + v[b]))
        return cache[key]

    out = []
    for a, b, c in f:
        ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
        out += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
    return np.array(v), out


def icosahedron():
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    return np.array([norm(p) for p in v]), f


DROP, DROP_F = icosahedron()


class Fx(Rig):
    def __init__(self):
        super().__init__()
        self.ico, ico_f = icosphere()
        df = [tuple(i + 12 * k for i in f) for k in range(ND) for f in DROP_F]
        n = len(self.ico)
        mf = [tuple(i + n * k for i in f) for k in range(NM) for f in ico_f]
        self.part("f_drops", "drop", df, ND * 12)
        self.part("f_mist", "mist", mf, NM * n)
        self.extra = {"fade": ("FLOAT", {"f_drops": np.zeros(ND * 12), "f_mist": np.zeros(NM * n)})}
        self.events = {}  # shot -> list of particle batches
        self.rings = {}  # shot -> list of (t0, x, y, scale, speed)
        self.wakes = {}  # shot -> list of (t_on, t_off, contact(t) -> (x, y), speed, strength)
        self.rng = np.random.default_rng(29)

    def burst(self, shot, birth, p0, v0, size, life, kind="drop", gravity=9.0, drag=0.5, drift=0.0, grow=0.0, alpha=1.0):
        n = len(birth)
        b = dict(birth=np.asarray(birth, float), p0=np.asarray(p0, float), v0=np.asarray(v0, float),
                 size=np.broadcast_to(size, (n,)).astype(float), life=np.broadcast_to(life, (n,)).astype(float),
                 gravity=gravity, drag=drag, drift=drift, grow=grow, alpha=alpha, kind=kind)
        self.events.setdefault(shot, []).append(b)

    def splash(self, shot, t0, centre, count, radius, up, out, size, mist=0, drift=0.0, mist_size=0.3, spread_t=0.08, axis=None):
        """A crown of spray: `axis` stretches the source along a line (a long body hitting water)."""
        r = self.rng
        for kind, n, sz, u_, o_, life, grav, drag in (("drop", count, size, up, out, 1.5, 9.0, 0.45),
                                                      ("mist", mist, mist_size, up * 0.55, out * 0.8, 1.35, 2.6, 1.7)):
            if not n:
                continue
            a = r.uniform(0, 2 * np.pi, n)
            jets = r.uniform(0, 2 * np.pi, 17)
            height = r.uniform(0.55, 1.25, 17)
            which = r.integers(0, 17, n)
            tight = (r.uniform(0, 1, n) < 0.68) & (kind == "drop")
            a = np.where(tight, jets[which] + r.normal(0, 0.065, n), a)
            rr = radius * np.sqrt(r.uniform(0.05, 1, n))
            p0 = np.asarray(centre, float) + np.stack([rr * np.cos(a), rr * np.sin(a), r.uniform(-0.05, 0.12, n)], -1)
            if axis is not None:
                p0 += np.asarray(axis, float) * r.uniform(-1, 1, n)[:, None]
            power = r.uniform(0.15, 1, n) ** 0.7
            vo = out * 0 + o_ * r.uniform(0.2, 1, n) * (1.25 - power)
            vz = u_ * power * (1.1 - 0.55 * rr / max(radius, 1e-3)) * np.where(tight, height[which], 0.82)
            v0 = np.stack([np.cos(a) * vo + r.normal(0, 0.35, n), np.sin(a) * vo + r.normal(0, 0.35, n), vz], -1)
            big = sz * np.exp(r.normal(0, 0.45, n))
            self.burst(shot, t0 + r.uniform(0, spread_t, n) ** 1.0, p0, v0, big, life * r.uniform(0.6, 1.15, n), kind,
                       grav, drag, drift, grow=1.8 if kind == "mist" else 0.0, alpha=0.8)

    # ------------------------------------------------------------ per frame
    def _simulate(self, shot, t):
        drops = np.zeros((ND, 3)); drops[:, 2] = -50
        ds = np.zeros(ND)
        mist = np.zeros((NM, 3)); mist[:, 2] = -50
        ms = np.zeros(NM)
        fade = np.zeros(NM)
        nd = nm = 0
        for b in self.events.get(shot, []):
            n = len(b["birth"])
            tau = np.clip(t - b["birth"], 0.0, b["life"])
            alive = (t > b["birth"]) & (t - b["birth"] < b["life"])
            k = b["drag"]
            s = (1 - np.exp(-k * tau)) / k if k > 0 else tau
            p = b["p0"] + b["v0"] * s[:, None]
            fall = b["gravity"] / k * (tau - s) if k > 0 else 0.5 * b["gravity"] * tau ** 2
            p[:, 2] -= fall
            p[:, 0] -= b["drift"] * tau
            frac = tau / b["life"]
            under = p[:, 2] < -0.15
            size = b["size"] * (1 + b["grow"] * np.sqrt(frac)) * smooth(0.0, 0.04, tau) * (1 - smooth(0.7, 1.0, frac))
            size = np.where(alive & ~under, size, 0.0)
            if b["kind"] == "drop":
                m = min(n, ND - nd)
                drops[nd:nd + m] = p[:m]
                ds[nd:nd + m] = size[:m]
                nd += m
            else:
                m = min(n, NM - nm)
                mist[nm:nm + m] = p[:m]
                ms[nm:nm + m] = size[:m]
                fade[nm:nm + m] = (b["alpha"] * (1 - frac) ** 1.1 * smooth(0.0, 0.12, tau) * (size > 0))[:m]
                nm += m
        return drops, ds, mist, ms, fade

    def pose(self, shot, t):
        drops, ds, mist, ms, _ = self._simulate(shot, t)
        ahead = self._simulate(shot, t + 0.004)[0]
        vel = (ahead - drops) / 0.004
        speed = np.linalg.norm(vel, axis=1)
        axis = vel / np.maximum(speed, 1e-6)[:, None]
        speed = np.where(speed < 40, speed, 0.0)
        shape = np.broadcast_to(DROP, (len(drops),) + DROP.shape)
        along = np.einsum("nij,nj->ni", shape, axis)
        shape = shape + (0.19 * speed)[:, None, None] * along[:, :, None] * axis[:, None, :]
        shape = shape * (1.0 / np.sqrt(1 + 0.055 * speed))[:, None, None]
        return {"f_drops": (drops[:, None, :] + shape * ds[:, None, None]).reshape(-1, 3),
                "f_mist": (mist[:, None, :] + self.ico[None, :, :] * ms[:, None, None]).reshape(-1, 3)}

    def live(self, shot, t):
        fade = self._simulate(shot, t)[4]
        return {"fade": {"f_drops": np.zeros(ND * 12), "f_mist": np.repeat(fade, len(self.ico))}}

    def sea(self, shot, t):
        """Foam amount and extra height as a function of water position, or None."""
        rings = [r for r in self.rings.get(shot, []) if 0 < t - r[0] < 5]
        wakes = [w for w in self.wakes.get(shot, []) if t > w[0]]
        if not rings and not wakes:
            return None

        def mask(x, y):
            foam = np.zeros_like(x)
            lift = np.zeros_like(x)
            near = (np.abs(x) < 60) & (np.abs(y) < 40)
            xn, yn = x[near], y[near]
            f = np.zeros_like(xn)
            h = np.zeros_like(xn)
            for t0, cx, cy, sc, speed in rings:
                tau = t - t0
                r = np.hypot(xn - (cx - speed * tau), yn - cy)
                R = sc * (0.30 + 2.3 * (1 - np.exp(-tau * 0.85)))
                f += np.exp(-(r / (0.72 * R)) ** 4) * np.exp(-tau / 2.2) * 0.85 * smooth(0, 0.15, tau)
                f += np.exp(-((r - R) / (0.13 * sc + 0.05 * tau)) ** 2) * np.exp(-tau / 1.5)
                h += 0.13 * sc * np.exp(-tau / 1.0) * np.sin((r - R) * 5.5 / sc) * np.exp(-((r - R) / (0.55 * sc)) ** 2) * smooth(0, 0.2, tau)
            for t_on, t_off, contact, speed, power in wakes:
                cx, cy = contact(min(t, t_off))
                head = cx - speed * max(t - t_off, 0.0)
                d = head - xn
                age = np.clip(d / speed + max(t - t_off, 0.0), 0, 6)
                born = t - age
                on = (d > -0.25) & (born > t_on) & (born <= t_off)
                if not on.any():
                    continue
                a = age[on]
                yc = np.array([contact(b)[1] for b in np.linspace(t_on, t_off, 40)])
                yc = np.interp(born[on], np.linspace(t_on, t_off, 40), yc)
                off = np.abs(yn[on] - yc)
                lead = smooth(-0.25, 0.1, d[on])
                core = np.exp(-(off / (0.07 + 0.30 * np.sqrt(a))) ** 2) * np.exp(-a / 1.0)
                arm_at = 0.10 + 1.25 * a ** 0.85
                arm = np.exp(-((off - arm_at) / (0.055 + 0.05 * a)) ** 2) * np.exp(-a / 0.75)
                f[on] += power * (core * 1.1 + arm * 0.65) * lead
                h[on] += power * (0.075 * arm * np.cos((off - arm_at) * 16) - 0.05 * core) * lead
            foam[near] = np.clip(f, 0, 1.3)
            lift[near] = h
            return foam, lift

        return mask
