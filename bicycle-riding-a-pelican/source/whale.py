"""A humpback whale, built along its own X axis (nose at +X)."""
import numpy as np

from bike import Group
from common import Rig, Xf, curve, euler, grid_faces, lerp, loft_faces, smooth, sphere

PROFILE = [(-4.60, 0.00, 0.10, 0.08), (-4.00, 0.00, 0.20, 0.25), (-3.00, 0.00, 0.40, 0.54), (-1.60, 0.00, 0.83, 0.96),
           (0.00, 0.00, 1.13, 1.20), (1.50, -0.02, 1.15, 1.13), (2.80, -0.05, 0.97, 0.87), (3.70, -0.09, 0.73, 0.57),
           (4.22, -0.12, 0.47, 0.32), (4.48, -0.13, 0.13, 0.11)]
DARK = np.array([0.012, 0.021, 0.034])
PALE = np.array([0.55, 0.58, 0.59])


def dims(x):
    return [curve([(k[0], k[i]) for k in PROFILE], x) for i in (1, 2, 3)]


class Whale(Rig):
    def __init__(self, seed=3):
        super().__init__()
        rng = np.random.default_rng(seed)
        g = Group()
        nr, ns = 150, 128
        x = np.linspace(PROFILE[0][0], PROFILE[-1][0], nr)
        a = np.linspace(0, 2 * np.pi, ns, endpoint=False)
        cz, ry, rz = dims(x)
        X = np.repeat(x[:, None], ns, 1)
        A = np.repeat(a[None, :], nr, 0)
        s = np.sin(A)
        belly = smooth(-0.22, -0.52, s) * smooth(-1.6, 0.2, X)
        groove = smooth(0.80, 0.98, np.abs(np.sin(A * 17.0 + 0.4 * np.sin(X * 1.7)))) * belly * (1 - smooth(3.7, 4.2, X))
        mouth_line = -0.13 - 0.25 * smooth(2.6, 4.4, X) + 0.22 * smooth(3.0, 2.0, X)
        mouth = np.exp(-((s - mouth_line) / 0.030) ** 2) * smooth(1.9, 2.2, X)
        r = 1.0 - 0.032 * groove - 0.030 * mouth
        v = np.stack([X, np.cos(A) * ry[:, None] * r, cz[:, None] + s * rz[:, None] * r * np.where(s < 0, 1.03, 1.0)], -1)
        col = lerp(DARK, PALE, np.clip(belly, 0, 1)[..., None])
        col = lerp(col, np.array([0.10, 0.11, 0.12]), (groove * 0.85)[..., None])
        col = lerp(col, np.array([0.004, 0.006, 0.009]), mouth[..., None])
        g.add(v.reshape(-1, 3), loft_faces(nr, ns), col.reshape(-1, 3))
        # knobs along the head
        for _ in range(46):
            xx = rng.uniform(2.3, 4.25)
            ang = np.pi / 2 + rng.normal(0, 0.42)
            c, ryy, rzz = dims(xx)
            p = np.array([xx, np.cos(ang) * ryy * 0.99, c + np.sin(ang) * rzz * 0.99])
            g.add(sphere(rng.uniform(0.035, 0.070), 12, 8) * (1.2, 1.2, 0.8) + p, loft_faces(8, 12, False), DARK * 1.4)
        # eyes
        for sg in (1, -1):
            xx, ang = 2.35, -0.30
            c, ryy, rzz = dims(xx)
            p = np.array([xx, sg * np.cos(ang) * ryy, c + np.sin(ang) * rzz])
            g.add(sphere(0.135, 20, 14) * (1, 0.55, 1) + p, loft_faces(14, 20, False), (0.70, 0.70, 0.66))
            g.add(sphere(0.082, 16, 12) * (1, 0.55, 1) + p + (0.02, sg * 0.055, -0.005), loft_faces(12, 16, False), (0.003, 0.003, 0.005))
            g.add(sphere(0.022, 8, 6) + p + (0.055, sg * 0.100, 0.030), loft_faces(6, 8, False), (2.0, 2.0, 2.0))
        # long knobbly flippers
        for sg in (1, -1):
            nu, nv = 44, 22
            u = np.linspace(0, 1, nu)
            chord = curve([(0, 0.62), (0.15, 0.74), (0.55, 0.55), (0.85, 0.36), (1, 0.07)], u)
            knob = 1 + 0.10 * np.abs(np.sin(u * 27)) * smooth(0.1, 0.35, u)
            av = np.linspace(0, 2 * np.pi, nv, endpoint=False)
            c = np.cos(av)
            cx = (c[None, :] * chord[:, None] * 0.5) * np.where(c > 0, knob[:, None], 1.0)
            th = np.sin(av)[None, :] * (0.095 * (1 - 0.8 * u))[:, None]
            span = u * 3.15
            root = np.array([1.55, sg * 0.90, -0.55])
            dirv = np.array([-0.36, sg * 0.80, -0.42])
            dirv /= np.linalg.norm(dirv)
            ax = np.array([1.0, 0, 0]) - dirv * dirv[0]
            ax /= np.linalg.norm(ax)
            nz = np.cross(ax, dirv)
            v = root + span[:, None, None] * dirv + cx[..., None] * ax + th[..., None] * nz \
                + (-0.42 * u ** 2)[:, None, None] * np.array([1.0, 0, 0])
            col = lerp(PALE * 1.05, DARK * 2, smooth(0.55, 0.95, np.sin(av) * sg)[None, :, None] * (1 - smooth(0.5, 0.9, u))[:, None, None])
            col = np.broadcast_to(col, v.shape)
            f = loft_faces(nu, nv)
            g.add(v.reshape(-1, 3), f, col.reshape(-1, 3))
        # flukes
        for sg in (1, -1):
            nu, nv = 30, 18
            u = np.linspace(0, 1, nu)
            lead = -4.35 - 1.05 * u ** 1.55
            trail = curve([(0, -5.18), (0.12, -5.52), (0.45, -5.66), (0.8, -5.63), (1, -5.45)], u)
            trail = trail - 0.035 * np.abs(np.sin(u * 31)) * smooth(0.1, 0.3, u)
            av = np.linspace(0, 2 * np.pi, nv, endpoint=False)
            w = (1 - np.cos(av)) / 2
            xx = lead[:, None] + (trail - lead)[:, None] * w[None, :]
            y = sg * np.repeat((u * 1.95)[:, None], nv, 1)
            z = np.sin(av)[None, :] * (0.115 * (1 - 0.85 * u))[:, None] + 0.28 * (u ** 2)[:, None]
            col = lerp(DARK, PALE, (np.sin(av) < -0.3)[None, :, None] * (0.8 * smooth(0.1, 0.6, u))[:, None, None])
            col = np.broadcast_to(col, (nu, nv, 3))
            g.add(np.stack([xx, y, z], -1).reshape(-1, 3), loft_faces(nu, nv), col.reshape(-1, 3))
        # dorsal fin
        nu, nv = 12, 12
        u = np.linspace(0, 1, nu)
        av = np.linspace(0, 2 * np.pi, nv, endpoint=False)
        c = np.cos(av)
        xx = (-2.05 - 0.45 * u)[:, None] + c[None, :] * (0.42 * (1 - u) ** 0.8)[:, None]
        yy = np.sin(av)[None, :] * (0.08 * (1 - u))[:, None]
        zz = np.repeat((0.70 + 0.42 * u)[:, None], nv, 1)
        g.add(np.stack([xx, yy, zz], -1).reshape(-1, 3), loft_faces(nu, nv), DARK)

        self.v = g.verts()
        col = np.concatenate(g.c)
        self.part("w_body", "whale", g.f, g.n, col)
        self.extra = {"rest": ("FLOAT_VECTOR", {"w_body": self.v})}

    def xform(self, p):
        return Xf(p["pos"], euler(p["yaw"], p["pitch"], p["roll"]), p.get("scale", 1.0))

    def pose(self, p=None):
        if p is None:
            return {"w_body": np.tile((0.0, 0.0, -300.0), (len(self.v), 1))}
        v = self.v.copy()
        tail = np.clip(-v[:, 0] / 5.6, 0, 1)
        v[:, 2] += p.get("flex", 0.0) * tail ** 2.2 * 1.6
        return {"w_body": self.xform(p)(v)}
