"""The bicycle. It is a character: the headlight is its head, with one big eye and two lids.

Bike space: +X forward, +Z up, origin on the ground midway between the wheels.
"""
import numpy as np

from common import (Rig, Xf, about, basis_from_x, basis_from_z, bezier, cap, grid_faces, lerp, loft_faces, norm,
                    rot, smooth, sphere, torus, torus_faces, tube)

REAR = np.array([-0.43, 0.0, 0.30])
FRONT = np.array([0.46, 0.0, 0.30])
BB = np.array([-0.065, 0.0, 0.275])
SEAT = np.array([-0.185, 0.0, 0.665])
SADDLE = np.array([-0.215, 0.0, 0.745])
HB = np.array([0.310, 0.0, 0.575])
HT = np.array([0.262, 0.0, 0.750])
STEM = np.array([0.238, 0.0, 0.850])
EYE = np.array([0.355, 0.0, 0.995])
AXIS = norm(HT - HB)
GRIP = np.array([0.095, 0.255, 0.925])
BELL = np.array([0.205, 0.165, 0.945])
ROD_MOUNT = np.array([0.225, -0.135, 0.905])
CRANK = 0.115

RED = (0.52, 0.012, 0.010)
CREAM = (0.82, 0.71, 0.49)
TEAL = np.array([0.006, 0.33, 0.36])

EYE_R = 0.108
HEAD_SCALE = 1.34


def polyline(points, n=24, seg=8, r=0.02):
    """Smooth (Catmull-Rom) tube through the given points."""
    P = np.asarray(points, float)
    if len(P) == 2:
        path = P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    else:
        ext = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
        t = np.linspace(0, len(P) - 1, n)
        i = np.minimum(t.astype(int), len(P) - 2)
        u = (t - i)[:, None]
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        path = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return tube(path, r, seg)


class Group:
    """Collects static pieces of one material that move together."""

    def __init__(self):
        self.v, self.f, self.c, self.n = [], [], [], 0

    def add(self, verts, faces, col=(1, 1, 1)):
        verts = np.asarray(verts, float)
        self.f += [tuple(i + self.n for i in f) for f in faces]
        self.v.append(verts)
        c = np.asarray(col, float)
        self.c.append(np.tile(c, (len(verts), 1)) if c.ndim == 1 else c)
        self.n += len(verts)
        return self

    def tube(self, points, r, col=(1, 1, 1), n=24, seg=10):
        return self.add(polyline(points, n, seg, r), loft_faces(n, seg), col)

    def verts(self):
        return np.concatenate(self.v)


class Bicycle(Rig):
    def __init__(self):
        super().__init__()
        self.rigid = {}  # name -> (follower, vertices)
        g = {}

        def group(name, follow, mat):
            g[name] = (Group(), follow, mat)
            return g[name][0]

        # ---- frame
        fr = group("b_frame", "body", "paint")
        fr.tube([HB + (HT - HB) * 0.2, BB], 0.027, RED)
        fr.tube([HT - AXIS * 0.025, (0.07, 0, 0.675), SEAT], 0.023, RED)
        fr.tube([BB, SEAT + (SEAT - BB) * 0.05], 0.025, RED)
        for s in (1, -1):
            fr.tube([BB + (0, s * 0.028, 0), REAR + (0, s * 0.048, 0)], 0.015, RED)
            fr.tube([SEAT + (0, s * 0.018, -0.02), REAR + (0, s * 0.048, 0)], 0.013, RED)
        fr.tube([HB - AXIS * 0.015, HT + AXIS * 0.015], 0.037, RED)
        for hub, a0, a1 in ((REAR, 15, 172),):
            self._fender(fr, hub, a0, a1)
        chrome = group("b_chrome", "body", "chrome")
        chrome.tube([SEAT, SADDLE + (0, 0, -0.025)], 0.014)
        chrome.tube([BB + (0, -0.082, 0), BB + (0, 0.082, 0)], 0.020)
        chrome.add(torus(0.074, 0.0085, 40, 8) + BB + (0, -0.052, 0), torus_faces(40, 8))
        for a in np.linspace(0, 2 * np.pi, 6)[:-1]:
            chrome.tube([BB + (0, -0.052, 0), BB + (0.072 * np.cos(a), -0.052, 0.072 * np.sin(a))], 0.006, n=4, seg=6)
        chrome.add(torus(0.032, 0.008, 24, 8) + REAR + (0, -0.052, 0), torus_faces(24, 8))
        dark = group("b_chain", "body", "chain")
        pts = [BB + (0.0, -0.052, 0.076), REAR + (0.0, -0.052, 0.034), REAR + (-0.034, -0.052, 0.0),
               REAR + (0.0, -0.052, -0.034), BB + (0.0, -0.052, -0.076), BB + (0.076, -0.052, 0.0), BB + (0.0, -0.052, 0.076)]
        dark.tube(pts, 0.0065, n=80, seg=6)

        # saddle
        sd = group("b_saddle", "body", "leather")
        n, m = 24, 20
        u = np.linspace(0, 1, n)
        w = np.interp(u, [0, 0.12, 0.45, 0.72, 1], [0.055, 0.100, 0.062, 0.030, 0.018])
        h = np.interp(u, [0, 0.12, 0.5, 1], [0.020, 0.036, 0.026, 0.016])
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        v = np.stack([np.repeat((-0.325 + 0.23 * u)[:, None], m, 1), w[:, None] * np.cos(a),
                      0.750 + 0.012 * (1 - np.sin(u * np.pi))[:, None] + h[:, None] * np.where(np.sin(a) > 0, np.sin(a), 0.5 * np.sin(a))], -1)
        sd.add(v.reshape(-1, 3), loft_faces(n, m))

        # ---- front end (steers)
        ff = group("b_fork", "front", "paint")
        for s in (1, -1):
            ff.tube([HB + (0, s * 0.050, -0.008), HB + (0.050, s * 0.052, -0.13), FRONT + (0, s * 0.050, 0)], 0.016, RED)
        ff.tube([HB + (0, -0.055, -0.008), HB + (0, 0.055, -0.008)], 0.019, RED, n=8)
        self._fender(ff, FRONT, 38, 158)
        fc = group("b_fchrome", "front", "chrome")
        fc.tube([HT, STEM], 0.016)
        bar = [(0.095, 0.255, 0.925), (0.170, 0.235, 0.938), (0.245, 0.145, 0.905), (0.250, 0.060, 0.860),
               (0.246, 0.0, 0.852), (0.250, -0.060, 0.860), (0.245, -0.145, 0.905), (0.170, -0.235, 0.938),
               (0.095, -0.255, 0.925)]
        fc.tube(bar, 0.0135, n=70)
        gr = group("b_grips", "front", "leather")
        for s in (1, -1):
            gr.tube([(0.055, s * 0.258, 0.918), (0.150, s * 0.243, 0.936)], 0.023)
        brass = group("b_bell", "bell", "brass")
        d = sphere(0.043, 24, 20)
        d = d * np.where(d[:, 2:3] < 0, np.array([1.0, 1.0, 0.12]), 1.0)
        brass.add(d, loft_faces(20, 24, False))
        brass.add(sphere(0.011, 10, 8) + (0, 0, 0.047), loft_faces(8, 10, False))

        # headlight: chrome bullet, eyeball, lids
        hl = group("b_lamp", "head", "chrome")
        n, m = 22, 36
        x = np.linspace(-0.155, 0.008, n)
        r = np.interp(x, [-0.155, -0.135, -0.09, -0.035, 0.008], [0.012, 0.055, 0.092, 0.110, 0.114])
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        v = np.stack([np.repeat(x[:, None], m, 1), r[:, None] * np.cos(a), r[:, None] * np.sin(a)], -1)
        hl.add(v.reshape(-1, 3), loft_faces(n, m, True))
        hl.add(torus(0.113, 0.010, 40, 8)[:, [1, 0, 2]] + (0.008, 0, 0), torus_faces(40, 8))

        for name, (grp, follow, mat) in g.items():
            self.rigid[name] = (follow, grp.verts())
            self.part(name, mat, grp.f, grp.n, np.concatenate(grp.c))

        self.part("b_neck", "chrome", loft_faces(16, 10), 160)

        # eyeball: pole +Z locally, aimed each frame
        self.eye_v = sphere(EYE_R * 0.93, 40, 36)
        th = np.arccos(np.clip(self.eye_v[:, 2] / (EYE_R * 0.93), -1, 1))
        col = np.tile((0.90, 0.88, 0.80), (len(th), 1))
        col = lerp(col, np.array([0.02, 0.19, 0.30]), (1 - smooth(0.60, 0.66, th))[:, None])
        col = lerp(col, np.array([0.05, 0.50, 0.62]), (1 - smooth(0.42, 0.58, th))[:, None])
        col = lerp(col, np.array([0.003, 0.003, 0.004]), (1 - smooth(0.32, 0.38, th))[:, None])
        self.part("b_eye", "bikeeye", loft_faces(36, 40, False), len(th), col)
        self.lid_v = cap(EYE_R * 1.07, np.pi * 0.52, 40, 16)
        th = np.arccos(np.clip(self.lid_v[:, 2] / (EYE_R * 1.07), -1, 1))
        lidc = lerp(np.array(RED), np.array([0.004, 0.001, 0.001]), smooth(1.35, 1.41, th)[:, None])
        self.part("b_lid", "paint", grid_faces(16, 40), len(th), lidc)
        self.part("b_lidlo", "paint", grid_faces(16, 40), len(th), lidc)
        self.glint_v = np.concatenate([sphere(0.017, 8, 6), sphere(0.008, 8, 6) + (0.036, 0.0, -0.002)])
        self.part("b_glint", "glint", loft_faces(6, 8, False) + [tuple(i + 48 for i in f) for f in loft_faces(6, 8, False)], 96)

        # wheels, cranks, pedals
        self._wheel()
        self.crank_v = polyline([(0, 0, 0), (CRANK, 0, 0)], 6, 8, 0.012)
        n = 8
        box = np.array([[x, y, z] for x in (-0.038, 0.038) for y in (-0.042, 0.042) for z in (-0.013, 0.013)], float)
        bf = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        self.box_v = box
        for s in ("l", "r"):
            self.part("b_crank_" + s, "chrome", loft_faces(6, 8), len(self.crank_v))
            self.part("b_pedal_" + s, "chain", bf, 8)

        # scarf: a knot and two streaming tails
        self.knot_v = torus(0.050, 0.025, 28, 10)[:, [0, 2, 1]]
        self.part("b_knot", "cloth", torus_faces(28, 10), len(self.knot_v), TEAL)
        self.sn, self.sm = 48, 7
        u = np.linspace(0, 1, self.sn)
        stripe = np.where((np.sin(u * np.pi * 11) > 0.62)[:, None], np.array(CREAM), TEAL)
        col = np.repeat(stripe, self.sm, 0)
        for i in range(2):
            self.part("b_scarf%d" % i, "cloth", grid_faces(self.sn, self.sm, False), self.sn * self.sm, col)

    def _fender(self, grp, hub, a0, a1):
        n, m = 40, 9
        a = np.radians(np.linspace(a0, a1, n))
        c = np.linspace(-1, 1, m)
        r = 0.335 - 0.024 * c ** 2
        v = np.stack([hub[0] + np.cos(a)[:, None] * r[None, :], np.repeat((0.052 * c)[None, :], n, 0),
                      hub[2] + np.sin(a)[:, None] * r[None, :]], -1)
        grp.add(v.reshape(-1, 3), grid_faces(n, m, False), RED)

    def _wheel(self):
        parts = {"tire": ("tire", Group()), "wall": ("cream", Group()), "spoke": ("chrome", Group())}
        parts["tire"][1].add(torus(0.262, 0.040, 72, 16), torus_faces(72, 16), (0.010, 0.010, 0.011))
        parts["wall"][1].add(torus(0.240, 0.014, 72, 12, ry=0.034), torus_faces(72, 12), CREAM)
        sp = parts["spoke"][1]
        sp.add(torus(0.219, 0.011, 72, 8), torus_faces(72, 8))
        for i in range(18):
            a = i / 18 * 2 * np.pi
            y = 0.030 if i % 2 else -0.030
            b = a + (0.34 if i % 4 < 2 else -0.34)
            sp.tube([(0.022 * np.cos(b), y, 0.022 * np.sin(b)), (0.216 * np.cos(a), 0, 0.216 * np.sin(a))], 0.0042, n=3, seg=5)
        sp.tube([(0, -0.062, 0), (0, 0.062, 0)], 0.024, n=4, seg=12)
        # a reflector, so the spin can be read
        sp.add(sphere(0.017, 10, 8) * (1.9, 0.5, 0.7) + (0.0, 0, 0.165), loft_faces(8, 10, False))
        self.wheel_v = {}
        for key, (mat, grp) in parts.items():
            self.wheel_v[key] = grp.verts()
            for w in ("r", "f"):
                self.part("b_%s_%s" % (key, w), mat, grp.f, grp.n, np.concatenate(grp.c))

    # ------------------------------------------------------------ posing
    DEFAULT = dict(xf=None, steer=0.0, wheel=0.0, crank=0.0, look=None, gaze=(1.0, 0.0, 0.0), lid=0.15, lid_lo=0.0,
                   tilt=0.0, shut=0.0, crane=(0.0, 0.0, 0.0), peek=None, peek_w=0.0, ring=0.0, wind=(-1.0, 0.0, 0.05), flap=1.0, time=0.0)

    def front_xf(self, p):
        return p["xf"] @ about(HB, rot(AXIS, p["steer"]))

    def head_xf(self, p):
        """The lamp turns on its stalk to look at things."""
        F = self.front_xf(p)
        at = EYE + np.asarray(p["crane"], float)
        if p["look"] is not None:
            d = norm(F.inv(np.asarray(p["look"], float)) - at)
        else:
            d = norm(p["gaze"])
        yaw = np.clip(np.arctan2(d[1], d[0]), -2.2, 2.2)
        pitch = np.clip(np.arcsin(d[2]), -0.7, 0.8)
        R = rot((0, 0, 1), yaw) @ rot((0, 1, 0), -pitch)
        return F @ Xf(at, R, HEAD_SCALE)

    def anchors(self, pose):
        p = dict(self.DEFAULT, **pose)
        B, F = p["xf"], self.front_xf(p)
        pedals = []
        for k, s in enumerate((1, -1)):
            a = p["crank"] + k * np.pi
            pedals.append(B(BB + (CRANK * np.cos(a), s * 0.135, -CRANK * np.sin(a))))
        return dict(grips=[F(GRIP * (1, s, 1)) for s in (1, -1)], rod=F(ROD_MOUNT), saddle=B(SADDLE), pedals=pedals,
                    eye=self.head_xf(p).t, bell=F(BELL), bb=B(BB), front=F(FRONT), rear=B(REAR))

    def pose(self, pose):
        p = dict(self.DEFAULT, **pose)
        B, F, H = p["xf"], self.front_xf(p), self.head_xf(p)
        wig = np.sin(p["time"] * 95) * p["ring"]
        bell = F @ Xf(BELL, rot((1, 0, 0), wig * 0.28), 1.0 + 0.12 * abs(wig))
        follow = {"body": B, "front": F, "head": H, "bell": bell}
        out = {name: follow[f](v) for name, (f, v) in self.rigid.items()}

        stalk = np.linspace(0, 1, 16)[:, None]
        top = F.inv(H(np.array([-0.062, 0.0, -0.040])))
        bow = np.array([-0.06, 0.0, 0.02]) * np.linalg.norm(p["crane"]) * 4.0
        out["b_neck"] = F(tube(STEM + (top - STEM) * stalk + bow * np.sin(stalk * np.pi), 0.0145, 10))

        # eye
        iris = np.array([1.0, 0.0, 0.0])
        if p["peek"] is not None and p["peek_w"] > 0:
            # a side-eye: the iris slides sideways towards the target, staying under the lid
            side = np.sign(H.inv(np.asarray(p["peek"], float))[1]) or 1.0
            a = 0.62 * p["peek_w"]
            iris = norm((np.cos(a), side * np.sin(a), -0.13 * p["peek_w"]))
        out["b_eye"] = H(self.eye_v @ basis_from_z(iris, (0, 1, 0)).T + (0.012, 0, 0))
        base = np.array([1.0, 0.0, 0.0])
        up = np.array([0.0, 0.0, 1.0])
        c = np.array([0.012, 0.0, 0.0])
        shut = p["shut"]
        for name, L, flip, lo, hi, closed_at in (("b_lid", p["lid"], 1.0, -1.25, 1.55, 0.43),
                                                 ("b_lidlo", p["lid_lo"], -1.0, -1.35, 0.50, 0.72)):
            al = lerp(lo, hi, np.clip(lerp(L, closed_at, shut), 0, 1))
            pole = flip * up * np.cos(al) + base * np.sin(al)
            if flip > 0:
                pole = rot(base, p["tilt"]) @ pole
            out[name] = H((self.lid_v @ basis_from_z(pole, (0, 1, 0)).T) * (1.0 if flip > 0 else 0.99) + c)
        gd = norm((1.0, 0.30, 0.36))
        hidden_glint = shut > 0.6 or p["lid"] > 0.85
        out["b_glint"] = H(c + gd * EYE_R * (0.2 if hidden_glint else 0.925) + self.glint_v)

        # wheels
        for w, hub, xf in (("r", REAR, B), ("f", FRONT, F)):
            R = rot((0, 1, 0), p["wheel"])
            for key, v in self.wheel_v.items():
                out["b_%s_%s" % (key, w)] = xf(v @ R.T + hub)
        for k, (side, s) in enumerate((("l", 1), ("r", -1))):
            a = p["crank"] + k * np.pi
            R = rot((0, 1, 0), a)
            root = BB + (0, s * 0.088, 0)
            out["b_crank_" + side] = B(self.crank_v @ R.T + root)
            end = root + R @ np.array([CRANK, 0, 0])
            out["b_pedal_" + side] = B(self.box_v + end + (0, s * 0.047, 0))

        # scarf streams in whatever direction the air is going (world space)
        knot = HT + AXIS * 0.012
        out["b_knot"] = F(self.knot_v @ basis_from_z(AXIS).T + knot)
        origin = F(knot + (-0.055, 0.0, 0.0))
        wind = norm(p["wind"])
        side = norm(np.cross(wind, (0, 0, 1) if abs(wind[2]) < 0.9 else (1, 0, 0)))
        lift = np.cross(side, wind)
        u = np.linspace(0, 1, self.sn)
        v = np.linspace(-1, 1, self.sm)
        for i, (length, ph, spread) in enumerate(((0.72, 0.0, 0.17), (0.56, 2.2, -0.14))):
            t = p["time"]
            amp = 0.085 * p["flap"]
            wa = amp * u ** 0.9 * np.sin(2 * np.pi * (1.35 * u - 3.1 * t) + ph)
            wb = amp * 0.9 * u * np.sin(2 * np.pi * (1.1 * u - 2.4 * t) + ph * 1.7 + 1.0)
            path = origin + wind * (u * length)[:, None] + lift * (wa + u * 0.05 * (1 - 2 * i) + 0.10 * np.sin(u * 2.6))[:, None] \
                + side * (wb + u * spread)[:, None]
            tw = 0.9 * np.sin(2 * np.pi * (0.8 * u - 1.7 * t) + ph) * u * p["flap"] + (0.5 if i else -0.5)
            across = lift * np.cos(tw)[:, None] + side * np.sin(tw)[:, None]
            width = 0.046 * (1 - 0.15 * u) * (0.5 + 0.5 * smooth(0.0, 0.12, u))
            fray = 1 + 0.0 * u
            out["b_scarf%d" % i] = (path[:, None, :] + across[:, None, :] * (width * fray)[:, None, None] * v[None, :, None]).reshape(-1, 3)
        return out
