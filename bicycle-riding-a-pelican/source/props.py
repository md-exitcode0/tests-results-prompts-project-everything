"""Things on strings: the fishing rod, the fish, the oil can and the reins."""
import numpy as np

from bike import Group, polyline
from common import Rig, Xf, basis_from_x, bezier, curve, grid_faces, lerp, loft_faces, norm, rot, smooth, sphere, tube


class Props(Rig):
    def __init__(self):
        super().__init__()
        u = np.linspace(0, 1, 60)
        col = lerp(np.array([0.30, 0.15, 0.040]), np.array([0.46, 0.27, 0.075]), u[:, None])
        col[(np.arange(60) % 9) == 4] *= 0.35
        self.part("r_rod", "wood", loft_faces(60, 10), 600, np.repeat(col, 10, 0))
        self.part("r_line", "line", loft_faces(30, 5), 150)
        self.part("r_rein_l", "leather", loft_faces(40, 8), 320)
        self.part("r_rein_r", "leather", loft_faces(40, 8), 320)
        self._fish()
        self._can()

    def _fish(self):
        n, m = 34, 22
        x = np.linspace(-0.165, 0.178, n)
        rz = curve([(-0.165, 0.014), (-0.125, 0.027), (-0.05, 0.064), (0.04, 0.077), (0.115, 0.062), (0.158, 0.036), (0.178, 0.008)], x)
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        v = np.stack([np.repeat(x[:, None], m, 1), 0.50 * rz[:, None] * np.cos(a), rz[:, None] * np.sin(a)], -1).reshape(-1, 3)
        s = np.sin(np.tile(a, n))[:, None]
        col = lerp(np.array([0.56, 0.66, 0.73]), np.array([0.015, 0.105, 0.26]), smooth(0.15, 0.75, s))
        col = lerp(col, np.array([0.86, 0.84, 0.76]), smooth(0.30, 0.85, -s))
        col = lerp(col, col * 0.45, ((np.sin(v[:, 0] * 160) > 0.7) & (s[:, 0] > 0.2))[:, None] * 1.0)
        g = Group().add(v, loft_faces(n, m), col)

        def fin(root_a, root_b, tip_a, tip_b, colour):
            u = np.linspace(0, 1, 6)[:, None, None]
            w = np.linspace(0, 1, 7)[None, :, None]
            lo = np.asarray(root_a) + (np.asarray(root_b) - root_a) * w
            hi = np.asarray(tip_a) + (np.asarray(tip_b) - tip_a) * w
            hi = hi - np.array([0.0, 0, 0])
            pts = lo + (hi - lo) * u
            g.add(pts.reshape(-1, 3), grid_faces(6, 7, False), colour)

        yellow = (0.85, 0.50, 0.040)
        fin((-0.155, 0, 0.012), (-0.155, 0, -0.012), (-0.285, 0, 0.092), (-0.285, 0, -0.092), yellow)
        fin((0.045, 0, 0.072), (-0.075, 0, 0.052), (-0.025, 0, 0.130), (-0.105, 0, 0.085), yellow)
        for sg in (1, -1):
            fin((0.062, sg * 0.036, -0.018), (0.030, sg * 0.036, -0.030), (0.000, sg * 0.092, -0.035), (-0.020, sg * 0.068, -0.075), yellow)
            g.add(sphere(0.031, 18, 14) + (0.105, sg * 0.024, 0.020), loft_faces(14, 18, False), (0.95, 0.94, 0.88))
            g.add(sphere(0.0145, 12, 10) + (0.116, sg * 0.0520, 0.022), loft_faces(10, 12, False), (0.004, 0.004, 0.006))
        g.add(sphere(0.017, 12, 10) * (0.7, 1.2, 1.0) + (0.170, 0, -0.012), loft_faces(10, 12, False), (0.16, 0.03, 0.03))
        self.fish_v = g.verts()
        self.part("r_fish", "fish", g.f, g.n, np.concatenate(g.c))

    def _can(self):
        g = Group()
        n, m = 14, 28
        z = np.array([-0.135, -0.135, -0.122, -0.010, 0.005, 0.012, 0.030, 0.055, 0.070, 0.078, 0.092, 0.100, 0.104, 0.106])
        r = np.array([0.001, 0.092, 0.102, 0.102, 0.108, 0.094, 0.082, 0.040, 0.027, 0.036, 0.036, 0.026, 0.012, 0.001])
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        v = np.stack([r[:, None] * np.cos(a), r[:, None] * np.sin(a), np.repeat(z[:, None], m, 1)], -1)
        g.add(v.reshape(-1, 3), loft_faces(n, m))
        g.tube([(0.06, 0, 0.040), (0.16, 0, 0.095), (0.245, 0, 0.150)], 0.0125, n=16, seg=8)
        g.tube([(-0.085, 0, 0.020), (-0.165, 0, 0.030), (-0.172, 0, -0.060), (-0.100, 0, -0.095)], 0.0135, n=24, seg=8)
        g.tube([(-0.036, 0, 0.098), (0, 0, 0.150), (0.036, 0, 0.098)], 0.007, n=16, seg=6)
        self.can_v = g.verts()
        self.part("r_can", "can", g.f, g.n)

        word = Group()

        def stroke(points, face):
            P = np.array([(x, face * (np.sqrt(0.1035 ** 2 - x * x) + 0.001), z) for x, z in points])
            if len(P) == 2:
                P = P[0] + (P[1] - P[0]) * np.linspace(0, 1, 8)[:, None]
            word.add(tube(P, 0.0068, 8), loft_faces(len(P), 8))

        for face in (1, -1):
            sx = -face  # screen-right in can space
            ring = np.linspace(0, 2 * np.pi, 25)
            stroke([(sx * (-0.047 + 0.0185 * np.cos(a)), -0.062 + 0.029 * np.sin(a)) for a in ring], face)
            stroke([(sx * -0.002, -0.091), (sx * -0.002, -0.033)], face)
            stroke([(sx * 0.028, -0.033), (sx * 0.028, -0.091)], face)
            stroke([(sx * 0.028, -0.091), (sx * 0.060, -0.091)], face)
        self.word_v = word.verts()
        self.part("r_word", "chain", word.f, word.n)

    def pose(self, rod=None, reins=None, fish=None, can=None, hide=(0.0, 0.0, -30.0)):
        """rod = (base, bend point, tip, line end or None); fish = (centre, nose dir, wiggle phase, scale)."""
        out = {}
        hide = np.asarray(hide, float)
        gone = lambda n: np.tile(hide, (n, 1))
        if rod is None:
            out["r_rod"] = gone(600)
            out["r_line"] = gone(150)
        else:
            base, bend, tip, end = (None if p is None else np.asarray(p, float) for p in rod)
            c1 = base + (bend - base) * 0.75
            c2 = tip + (bend - tip) * 0.75
            u = np.linspace(0, 1, 60)
            out["r_rod"] = tube(bezier(base, c1, c2, tip, u), lerp(0.0165, 0.0065, u), 10)
            if end is None:  # snapped line whipping back
                end = tip + np.array([-0.18, 0.05, -0.12])
            mid = (tip + end) / 2 + np.array([-0.045, 0.0, 0.0])
            u = np.linspace(0, 1, 30)[:, None]
            path = (1 - u) ** 2 * tip + 2 * u * (1 - u) * mid + u * u * end
            out["r_line"] = tube(path, 0.0030, 5)
        for i, side in enumerate(("l", "r")):
            if reins is None:
                out["r_rein_" + side] = gone(320)
            else:
                a, b, sag = reins[i]
                a, b = np.asarray(a, float), np.asarray(b, float)
                u = np.linspace(0, 1, 40)[:, None]
                path = a + (b - a) * u
                bow = np.sin(u[:, 0] * np.pi)
                path[:, 2] -= sag * bow
                path[:, 1] += (1 if i == 0 else -1) * 0.13 * bow
                out["r_rein_" + side] = tube(path, 0.0085, 8)
        if fish is None:
            out["r_fish"] = gone(len(self.fish_v))
        else:
            centre, nose, wig, scale = fish
            v = self.fish_v.copy()
            back = np.clip(0.06 - v[:, 0], 0, None)
            v[:, 1] += np.sin(wig + v[:, 0] * 15) * back * 0.34
            M = basis_from_x(nose, up=(-1.0, 0.35, 0.0) if abs(norm(nose)[2]) > 0.7 else (0, 0, 1))
            # keep the fish's flank towards the viewer: local Z is its dorsal side
            out["r_fish"] = np.asarray(centre) + (v * scale) @ M.T
        if can is None:
            out["r_can"] = gone(len(self.can_v))
            out["r_word"] = gone(len(self.word_v))
        else:
            centre, R, scale = can
            out["r_can"] = np.asarray(centre) + (self.can_v * scale) @ R.T
            out["r_word"] = np.asarray(centre) + (self.word_v * scale) @ R.T
        return out
