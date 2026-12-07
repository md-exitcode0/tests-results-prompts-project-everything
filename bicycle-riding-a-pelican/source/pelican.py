"""The pelican: body, S-shaped neck, pouched bill, cartoon eyes, feathered wings and webbed feet.

Body space: +X forward, +Y left, +Z up. A pose is a plain dict (see POSE).
"""
import numpy as np

from common import (Rig, Xf, basis_from_z, bezier, cap, curve, euler, frames, grid_faces, ik2, lerp,
                    loft_faces, norm, rot, smooth, sphere, tube)

WHITE = np.array([0.83, 0.79, 0.74])
CREAM = np.array([0.86, 0.76, 0.56])
BLACK = np.array([0.012, 0.011, 0.013])
GREY = np.array([0.30, 0.29, 0.30])
BILL = np.array([0.93, 0.46, 0.030])
TIP = np.array([0.70, 0.12, 0.015])
POUCH = np.array([0.95, 0.38, 0.040])
SKIN = np.array([0.92, 0.36, 0.060])
FEET = np.array([0.84, 0.25, 0.030])

POSE = dict(
    pos=(0.0, 0.0, 3.0), yaw=0.0, pitch=0.0, roll=0.0,
    phase=0.0, amp=0.55, dih=0.10, sweep=0.0, load=0.0,
    head=(1.22, 0.0, 0.70), head_dir=(1.0, 0.0, -0.10), head_roll=0.0,
    jaw=0.0, bulge_s=0.2, bulge=0.0, swing=0.0, gulp_u=0.5, gulp=0.0,
    look=None, lid=0.30, lid_lo=0.0, tilt=0.0,
    fold=False, pedals=None, flutter=0.0, shut=0.0, shut_r=None,
)

# body profile: x, centre height, half width, half height
BODY = [(-1.06, 0.085, 0.030, 0.025), (-0.96, 0.075, 0.105, 0.080), (-0.80, 0.045, 0.200, 0.160),
        (-0.55, 0.000, 0.315, 0.272), (-0.22, -0.025, 0.415, 0.365), (0.12, -0.020, 0.445, 0.405),
        (0.40, 0.012, 0.405, 0.385), (0.62, 0.060, 0.298, 0.300), (0.77, 0.105, 0.185, 0.205),
        (0.86, 0.130, 0.070, 0.082)]
ROOT = np.array([0.28, 0.29, 0.17])


def body_dims(x):
    x = np.asarray(x, float)
    flat = x.ravel()
    out = np.array([curve([(k[0], k[i]) for k in BODY], flat) for i in (1, 2, 3)])
    return [o.reshape(x.shape) for o in out]


def body_surface(x, psi, lift=0.0):
    """Point on the body at length x, angle psi (0 = left flank, pi/2 = spine)."""
    cz, ry, rz = body_dims(x)
    ry, rz = np.maximum(ry, 0.085), np.maximum(rz, 0.06)
    c, s = np.cos(psi), np.sin(psi)
    cc = np.sign(c) * np.abs(c) ** 0.92
    ss = np.sign(s) * np.abs(s) ** 0.92
    ss = np.where(ss < 0, ss * 1.04, ss)
    return np.stack([x + 0 * psi, cc * (ry + lift), cz + ss * (rz + lift)], -1)


def feather_template(nu=10, nv=5):
    """Unit feather: u along the shaft, v across. Returns u, v (-1..1), half-width factor."""
    u = np.linspace(0, 1, nu)
    v = np.linspace(-1, 1, nv)
    U, V = np.meshgrid(u, v, indexing="ij")
    w = (1 - U ** 5.0) ** 0.55 * (0.30 + 0.70 * smooth(0.0, 0.22, U))
    w = np.maximum(w, 0.04) * np.where(V < 0, 0.72, 1.0)
    return U.ravel(), V.ravel(), w.ravel()


class Pelican(Rig):
    def __init__(self, seed=7):
        super().__init__()
        rng = np.random.default_rng(seed)
        self._body(rng)
        self._neck_head()
        self._bill()
        self._eyes()
        self._wings(rng)
        self._folded(rng)
        self._tail(rng)
        self._legs()

    # ------------------------------------------------------------ building
    def _body(self, rng):
        nr, ns = 64, 48
        x = np.linspace(BODY[0][0], BODY[-1][0], nr)
        psi = np.linspace(0, 2 * np.pi, ns, endpoint=False)
        X, P = np.meshgrid(x, psi, indexing="ij")
        cz, ry, rz = body_dims(X)
        c, s = np.cos(P), np.sin(P)
        self.body_v = np.stack([X, np.sign(c) * np.abs(c) ** 0.92 * ry,
                                cz + np.sign(s) * np.abs(s) ** 0.92 * np.where(s < 0, 1.04, 1.0) * rz], -1).reshape(-1, 3)
        self.part("p_body", "feather", loft_faces(nr, ns), nr * ns, WHITE)

        # small contour feathers lying back over the whole body
        U, V, W = feather_template(7, 3)
        verts, cols, faces = [], [], []
        base = 0
        xs = np.arange(-0.86, 0.66, 0.068)
        for i, x0 in enumerate(xs):
            cz, ry, rz = body_dims(x0)
            n = max(int(np.pi * (ry + rz) / 0.066), 6)
            for j in range(n):
                p0 = (j + 0.5 * (i % 2) + rng.uniform(-0.18, 0.18)) * 2 * np.pi / n
                length = rng.uniform(0.15, 0.21) * (1.0 - 0.25 * smooth(0.35, 0.65, x0))
                width = rng.uniform(0.030, 0.040)
                xx = x0 + rng.uniform(-0.02, 0.02) - U * length
                r = 0.5 * (ry + rz)
                psi = p0 + V * W * width / r
                lift = 0.002 + U ** 1.5 * rng.uniform(0.014, 0.028) - V ** 2 * 0.004
                verts.append(body_surface(xx, psi, lift))
                tone = rng.uniform(0.93, 1.05)
                cols.append(np.tile(WHITE * tone, (len(U), 1)))
                faces += [tuple(k + base for k in f) for f in grid_faces(7, 3, False)]
                base += len(U)
        self.contour_v = np.concatenate(verts)
        self.part("p_contour", "feather", faces, base, np.concatenate(cols))

    def _neck_head(self):
        self.neck_n, self.neck_s = 56, 28
        self.part("p_neck", "feather", loft_faces(self.neck_n, self.neck_s), self.neck_n * self.neck_s, WHITE)
        prof = [(-0.185, 0.000, 0.050, 0.055), (-0.14, 0.008, 0.112, 0.118), (-0.07, 0.016, 0.142, 0.150),
                (0.01, 0.020, 0.150, 0.162), (0.09, 0.012, 0.133, 0.140), (0.155, -0.006, 0.103, 0.100),
                (0.205, -0.022, 0.066, 0.062), (0.235, -0.030, 0.025, 0.025)]
        nr, ns = 34, 36
        a = np.linspace(prof[0][0], prof[-1][0], nr)
        cz, ry, rz = (np.array([curve([(k[0], k[i]) for k in prof], a) for i in (1, 2, 3)]))
        ph = np.linspace(0, 2 * np.pi, ns, endpoint=False)
        self.head_v = np.stack([np.repeat(a[:, None], ns, 1), ry[:, None] * np.cos(ph),
                                cz[:, None] + rz[:, None] * np.sin(ph)], -1).reshape(-1, 3)
        # bare orange skin around the eyes and the base of the bill, cream crown
        col = np.tile(WHITE, (nr * ns, 1))
        p = self.head_v
        d = np.sqrt((p[:, 0] - 0.105) ** 2 * 0.62 + (np.abs(p[:, 1]) - 0.13) ** 2 + (p[:, 2] - 0.052) ** 2)
        face = np.maximum(1 - smooth(0.090, 0.128, d), smooth(0.150, 0.195, p[:, 0]))
        crown = smooth(0.09, 0.17, p[:, 2]) * (1 - smooth(-0.02, 0.07, p[:, 0]))
        col = lerp(col, CREAM, crown[:, None])
        col = lerp(col, SKIN, face[:, None])
        self.part("p_head", "feather", loft_faces(nr, ns), nr * ns, col)

        U, V, W = feather_template(9, 3)
        self.crest_uvw = (U, V, W)
        faces, n = [], 0
        for _ in range(9):
            faces += [tuple(k + n for k in f) for f in grid_faces(9, 3, False)]
            n += len(U)
        self.part("p_crest", "feather", faces, n, CREAM)

    def _bill(self):
        ns, k = 52, 20
        self.bs = np.linspace(0, 1, ns)
        self.bphi = np.linspace(0, 2 * np.pi, k, endpoint=False)
        s = self.bs[:, None] + 0 * self.bphi[None, :]
        top = np.sin(self.bphi)[None, :] + 0 * s
        col = lerp(BILL, TIP, smooth(0.72, 0.97, s)[..., None])
        ridge = np.exp(-(np.cos(self.bphi) / 0.30) ** 2)[None, :] * (top > 0)
        col = lerp(col, np.array([0.95, 0.62, 0.25]), (ridge * (1 - smooth(0.7, 0.95, s)))[..., None] * 0.75)
        col = lerp(col, SKIN, (1 - smooth(0.0, 0.14, s))[..., None])
        self.part("p_bill", "bill", loft_faces(ns, k), ns * k, col.reshape(-1, 3))
        self.ram_n = 40
        for side in ("l", "r"):
            s = np.linspace(0, 1, self.ram_n)
            col = lerp(BILL * 0.92, TIP, smooth(0.80, 0.98, s)[:, None])
            self.part("p_ramus_" + side, "bill", loft_faces(self.ram_n, 8), self.ram_n * 8, np.repeat(col, 8, 0))
        self.ps = np.linspace(-0.19, 0.985, 56)
        self.pth = np.linspace(0, np.pi, 24)
        s = self.ps[:, None] + 0 * self.pth[None, :]
        col = lerp(POUCH, np.array([0.96, 0.55, 0.09]), smooth(0.2, 0.9, s)[..., None])
        veins = 0.5 + 0.5 * np.sin(self.pth[None, :] * 31 + 5 * np.sin(s * 9))
        col = col * (1 - 0.13 * veins ** 6)[..., None]
        col = lerp(col, WHITE * [1.0, 0.86, 0.66], (1 - smooth(-0.15, 0.06, s))[..., None])
        self.part("p_pouch", "pouch", grid_faces(len(self.ps), len(self.pth), False),
                  len(self.ps) * len(self.pth), col.reshape(-1, 3))

    def _eyes(self):
        self.eye_r = 0.083
        self.eye_v = sphere(self.eye_r, 36, 30)
        th = np.arccos(np.clip(self.eye_v[:, 2] / self.eye_r, -1, 1))
        col = np.tile(np.array([0.92, 0.89, 0.80]), (len(th), 1))
        col = lerp(col, np.array([0.30, 0.10, 0.012]), (1 - smooth(0.52, 0.60, th))[:, None])
        col = lerp(col, np.array([0.004, 0.003, 0.003]), (1 - smooth(0.34, 0.42, th))[:, None])
        self.lid_v = cap(self.eye_r * 1.12, np.pi * 0.515, 36, 14)
        th = np.arccos(np.clip(self.lid_v[:, 2] / (self.eye_r * 1.12), -1, 1))
        lidc = lerp(SKIN * 1.02, SKIN * 0.10, smooth(1.43, 1.50, th)[:, None])
        for s in ("l", "r"):
            self.part("p_eye_" + s, "eye", loft_faces(30, 36, False), len(self.eye_v), col)
            self.part("p_lid_" + s, "bill", grid_faces(14, 36), len(self.lid_v), lidc)
            self.part("p_lidlo_" + s, "bill", grid_faces(14, 36), len(self.lid_v), lidc)
            self.part("p_glint_" + s, "glint", loft_faces(6, 8, False), 48, (1, 1, 1))
        self.glint_v = sphere(0.0128, 8, 6)

    def _wings(self, rng):
        """Feathers laid out flat in (span s, backward offset k, height h), bent into 3D each frame."""
        lead = [(-0.3, 0.10), (0.0, 0.13), (0.5, 0.21), (1.05, 0.27), (1.5, 0.215), (1.95, 0.085), (2.4, -0.10)]
        self.lead = lambda s: curve(lead, s)
        S, K, H, B, col, faces = [], [], [], [], [], []
        count = 0

        # the fleshy arm and leading edge
        ns, na = 60, 18
        s = np.linspace(-0.12, 1.86, ns)
        chord = curve([(-0.12, 0.40), (0.3, 0.34), (1.1, 0.25), (1.6, 0.15), (1.86, 0.06)], s)
        thick = curve([(-0.12, 0.080), (0.3, 0.064), (1.1, 0.042), (1.6, 0.024), (1.86, 0.010)], s)
        ph = np.linspace(0, 2 * np.pi, na, endpoint=False)
        c = (1 - np.cos(ph)) / 2
        arm_k = -self.lead(s)[:, None] + chord[:, None] * c[None, :]
        arm_h = thick[:, None] * (np.sin(ph) * (1 - 0.55 * c))[None, :] * np.where(np.sin(ph) < 0, 0.55, 1.0)[None, :]
        S.append(np.repeat(s[:, None], na, 1).ravel())
        K.append(arm_k.ravel())
        H.append(arm_h.ravel())
        B.append(np.zeros(ns * na))
        col.append(np.tile(WHITE, (ns * na, 1)))
        faces += loft_faces(ns, na)
        count += ns * na

        def add(s0, c0, h0, angle, length, width, colour, bend, tipcol=None, nu=12, nv=5, cup=0.22):
            nonlocal count, faces
            U, V, W = feather_template(nu, nv)
            a = np.radians(angle)
            w = W * width
            S.append(s0 + U * length * np.cos(a) - V * w * np.sin(a))
            K.append(-self.lead(s0) + c0 + U * length * np.sin(a) + V * w * np.cos(a))
            rachis = 0.0035 * (1 - np.abs(V)) * (1 - U)
            H.append(h0 - cup * V ** 2 * w * 0.5 + rachis + U * 0.004)
            B.append(bend * U ** 2.2 * length)
            cc = np.tile(colour, (len(U), 1)).astype(float)
            if tipcol is not None:
                cc = lerp(cc, tipcol, smooth(0.45, 0.80, U)[:, None])
            cc = cc * (1 - 0.22 * (np.abs(V) < 0.1) * (colour[0] > 0.1))[:, None]
            faces += [tuple(k + count for k in f) for f in grid_faces(nu, nv, False)]
            col.append(cc)
            count += len(U)

        for i in range(11):  # primaries: long black fingers
            f = i / 10
            add(1.12 + f * 0.69, 0.13 - 0.085 * f, -0.006 - i * 0.0017, lerp(79, 7, f ** 1.15),
                0.70 + 0.30 * np.sin(np.pi * min(f * 0.78 + 0.08, 1)), lerp(0.072, 0.047, f),
                BLACK * rng.uniform(0.8, 1.5), lerp(0.13, 0.30, f), nu=18)
        for i in range(19):  # secondaries
            f = i / 18
            outer = i >= 10
            add(0.0 + f * 1.12, 0.17, -0.012 + i * 0.0009 + (i % 2) * 0.002, lerp(99, 81, f),
                0.54 + 0.075 * np.sin(np.pi * f) + rng.uniform(-0.015, 0.015), 0.063,
                (BLACK * 1.6) if outer else WHITE * rng.uniform(0.90, 0.97), 0.055,
                tipcol=None if outer else GREY * 1.7)
        for i in range(25):  # greater coverts
            f = i / 24
            s0 = -0.03 + f * 1.55
            add(s0, 0.085 - 0.03 * f, 0.021 + i * 0.0004 + (i % 2) * 0.0015,
                curve([(-0.1, 98), (0.9, 82), (1.3, 58), (1.6, 36)], s0), 0.315 - 0.08 * f + rng.uniform(-0.012, 0.012),
                0.048, (BLACK * 1.8) if s0 > 1.30 else WHITE * rng.uniform(0.94, 1.03), 0.03, nu=9)
        for row, (c0, h0, length, width, n) in enumerate(((0.040, 0.037, 0.215, 0.040, 30), (0.004, 0.047, 0.135, 0.033, 34))):
            for i in range(n):
                f = (i + 0.5 * row) / n
                s0 = -0.05 + f * 1.62
                add(s0, c0, h0 + (i % 2) * 0.0016, curve([(-0.1, 97), (0.9, 80), (1.3, 55), (1.7, 30)], s0),
                    length * rng.uniform(0.9, 1.08), width, WHITE * rng.uniform(0.95, 1.05), 0.012, nu=7)
        for i in range(24):  # under-wing coverts
            f = i / 23
            s0 = -0.02 + f * 1.52
            add(s0, 0.07, -0.030 - (i % 2) * 0.0015, curve([(-0.1, 97), (0.9, 82), (1.3, 58), (1.6, 36)], s0),
                0.28 - 0.08 * f, 0.048, WHITE * rng.uniform(0.9, 0.98), 0.03, nu=8)
        for i, (s0, ang, length) in enumerate(((1.08, 46, 0.24), (1.15, 36, 0.27), (1.22, 28, 0.23))):  # alula
            add(s0, -0.012, 0.030 + i * 0.003, ang, length, 0.030, BLACK * 1.5, 0.03, nu=8)

        self.wS, self.wK, self.wH, self.wB = (np.concatenate(a) for a in (S, K, H, B))
        col = np.concatenate(col)
        self.part("p_wing_l", "feather", faces, count, col)
        self.part("p_wing_r", "feather", [f[::-1] for f in faces], count, col)

    def _folded(self, rng):
        verts, col, faces = [], [], []
        count = 0

        def add(x0, p0, length, width, lift, colour, rise, nu=12, nv=5):
            nonlocal count, faces
            U, V, W = feather_template(nu, nv)
            x = x0 - U * length
            cz, ry, rz = body_dims(x)
            r = np.maximum(0.5 * (ry + rz), 0.11)
            psi = p0 + V * W * width / r + U * rise
            v = body_surface(x, psi, lift + 0.016 * U ** 2 - 0.006 * V ** 2)
            v[:, 2] += np.maximum(-0.95 - x, 0) * 0.20
            verts.append(v)
            col.append(np.tile(colour, (len(U), 1)))
            faces += [tuple(k + count for k in f) for f in grid_faces(nu, nv, False)]
            count += len(U)

        for i in range(10):
            add(-0.30 - 0.035 * i + rng.uniform(-0.02, 0.02), 0.78 - 0.088 * i, 0.82 - 0.020 * i, 0.047,
                0.036 + 0.0016 * i, BLACK * rng.uniform(0.9, 1.7), 0.07, nu=16)
        for i in range(10):
            add(-0.06 - 0.028 * i, 0.86 - 0.110 * i, 0.46, 0.056, 0.052 + 0.0014 * i, WHITE * 0.90, 0.05)
        for row, (x0, length, width, lift, n) in enumerate(((0.19, 0.31, 0.048, 0.063, 12), (0.34, 0.22, 0.040, 0.071, 12),
                                                            (0.47, 0.15, 0.034, 0.078, 11))):
            for i in range(n):
                f = i / (n - 1)
                add(x0 - 0.12 * f + rng.uniform(-0.015, 0.015), 0.92 - f * 1.08, length, width, lift + (i % 2) * 0.0018,
                    WHITE * rng.uniform(0.95, 1.05), 0.04, nu=9)
        v = np.concatenate(verts)
        self.fold_l = v
        self.fold_r = v * np.array([1, -1, 1])
        col = np.concatenate(col)
        self.part("p_fold_l", "feather", faces, count, col)
        self.part("p_fold_r", "feather", [f[::-1] for f in faces], count, col)

    def _tail(self, rng):
        U, V, W = feather_template(10, 5)
        self.tail_uvw = (U, V, W)
        self.tail_n = 13
        faces, n, col = [], 0, []
        for i in range(self.tail_n):
            faces += [tuple(k + n for k in f) for f in grid_faces(10, 5, False)]
            n += len(U)
            col.append(np.tile(WHITE * rng.uniform(0.92, 1.02), (len(U), 1)))
        self.part("p_tail", "feather", faces, n, np.concatenate(col))

    def _legs(self):
        self.leg_n = 20
        for s in ("l", "r"):
            self.part("p_leg_" + s, "bill", loft_faces(self.leg_n * 2, 10), self.leg_n * 20, FEET)
        # webbed foot: membrane plus three toes, in foot space (+X towards the toes)
        nt, na = 10, 25
        t = np.linspace(0.04, 1, nt)
        a = np.linspace(-0.55, 0.55, na)
        rim = 0.245 - 0.045 * np.abs(np.sin(a / 0.55 * np.pi)) - 0.03 * (np.abs(a) / 0.55) ** 2
        R = t[:, None] * rim[None, :]
        web = np.stack([R * np.cos(a), R * np.sin(a), -0.012 * t[:, None] + 0 * a], -1).reshape(-1, 3)
        toes = []
        for ang, ln in ((-0.55, 0.21), (0.0, 0.265), (0.55, 0.21)):
            u = np.linspace(0, 1, 10)
            path = np.stack([u * ln * np.cos(ang), u * ln * np.sin(ang), 0.012 * np.sin(u * np.pi) - 0.012 * u], -1)
            toes.append(tube(path, 0.019 * (1 - 0.65 * u), 8))
        self.foot_v = np.concatenate([web] + toes)
        faces = grid_faces(nt, na, False)
        base = len(web)
        for _ in toes:
            faces += [tuple(k + base for k in f) for f in loft_faces(10, 8)]
            base += 80
        for s in ("l", "r"):
            self.part("p_foot_" + s, "bill", faces, len(self.foot_v), FEET)

    # ------------------------------------------------------------ posing
    def wing_frames(self, p):
        sg = np.linspace(-0.3, 3.3, 181)
        ds = sg[1] - sg[0]
        A, ph = p["amp"], p["phase"]
        k = A / 0.55
        th = (p["dih"] + A * np.sin(ph)
              + 0.42 * A * np.sin(ph - 0.85) * smooth(0.30, 0.95, sg)
              + 0.55 * A * np.sin(ph - 1.60) * smooth(1.05, 2.35, sg))
        up = max(np.cos(ph), 0.0) * k
        lam = (0.03 + p["sweep"] * smooth(0.85, 1.45, sg) + 0.16 * p["sweep"] * smooth(0.0, 0.4, sg)
               + 0.42 * up * smooth(1.0, 1.55, sg) - 0.26 * up * smooth(0.25, 0.85, sg) * (1 - smooth(1.0, 1.4, sg)))
        tw = -0.24 * np.cos(ph) * k * smooth(0.45, 2.0, sg)
        d = np.stack([-np.sin(lam), np.cos(lam) * np.cos(th), np.cos(lam) * np.sin(th)], -1)
        integ = np.concatenate([[np.zeros(3)], np.cumsum(0.5 * (d[1:] + d[:-1]) * ds, 0)])
        i0 = int(round(0.3 / ds))
        P = ROOT + integ - integ[i0]
        n0 = np.stack([0 * th, -np.sin(th), np.cos(th)], -1)
        b = norm(np.cross(n0, d))
        n = norm(np.cross(d, b))
        c, s = np.cos(tw)[:, None], np.sin(tw)[:, None]
        b, n = b * c - n * s, n * c + b * s
        load = -np.cos(ph) * k * 0.85 + 0.30 + p["load"]
        return sg, ds, P, b, n, load

    def wing_point(self, frames_, s, k, h):
        sg, ds, P, b, n, _ = frames_
        f = np.clip((np.asarray(s, float) - sg[0]) / ds, 0, len(sg) - 1.001)
        i = f.astype(int)
        w = (f - i)[..., None]
        pp = P[i] * (1 - w) + P[i + 1] * w
        bb = b[i] * (1 - w) + b[i + 1] * w
        nn = n[i] * (1 - w) + n[i + 1] * w
        return pp + bb * np.asarray(k)[..., None] + nn * np.asarray(h)[..., None]

    def head_frame(self, p):
        H = np.asarray(p["head"], float)
        f = norm(p["head_dir"])
        u = np.array([0.0, 0.0, 1.0])
        u = norm(u - f * np.dot(u, f))
        u = rot(f, p["head_roll"]) @ u
        l = np.cross(u, f)
        return H, np.stack([f, l, u], 1)

    @staticmethod
    def bill_line(s):
        c = -0.014 - 0.070 * s - 0.052 * smooth(0.925, 1.0, s)
        w = 0.026 + 0.066 * np.clip(1 - s, 0, 1) ** 0.75
        w = w * (1 - 0.55 * smooth(0.95, 1.0, s))
        h = 0.017 + 0.062 * np.clip(1 - s, 0, 1) ** 1.35
        h = h * (1 - 0.6 * smooth(0.965, 1.0, s))
        return 0.13 + 1.06 * s, c, w, h

    @staticmethod
    def hinge(v, ang, a0=0.085, c0=-0.035):
        """Rotate head-local points about the jaw joint; positive ang lifts the tip."""
        c, s = np.cos(ang), np.sin(ang)
        a, z = v[..., 0] - a0, v[..., 2] - c0
        return np.stack([a0 + a * c - z * s, v[..., 1], c0 + a * s + z * c], -1)

    def xform(self, p):
        return Xf(p["pos"], euler(p["yaw"], p["pitch"], p["roll"]))

    def anchors(self, pose):
        p = dict(POSE, **pose)
        T = self.xform(p)
        H, R = self.head_frame(p)
        head = lambda v: T(H + np.asarray(v) @ R.T)
        a, c, w, _ = self.bill_line(1.0)
        tip = head(self.hinge(np.array([a, 0.0, c]), 0.25 * p["jaw"]))
        mouth = [head((0.17, s * 0.092, -0.035)) for s in (1, -1)]
        return dict(T=T, head=head(np.zeros(3)), tip=tip, mouth=mouth, bill_mid=head((0.75, 0.0, -0.09)),
                    back=T(np.array([-0.12, 0.0, 0.36])), head_R=T.R @ R,
                    eye_l=head((0.10, 0.112, 0.05)), eye_r=head((0.10, -0.112, 0.05)))

    def pose(self, pose):
        p = dict(POSE, **pose)
        T = self.xform(p)
        out = {}
        out["p_body"] = T(self.body_v)
        out["p_contour"] = T(self.contour_v)
        H, R = self.head_frame(p)
        f, l, u = R[:, 0], R[:, 1], R[:, 2]

        # neck
        n0 = np.array([0.52, 0.0, 0.11])
        n3 = H - f * 0.085 - u * 0.012
        n1 = n0 + np.array([0.52, 0.0, -0.035])
        n2 = n3 - f * 0.44 + np.array([0.0, 0.0, -0.075])
        t = np.linspace(0, 1, self.neck_n)
        path = bezier(n0, n1, n2, n3, t)
        r = curve([(0, 0.232), (0.12, 0.188), (0.3, 0.134), (0.6, 0.108), (0.85, 0.112), (1.0, 0.128)], t)
        lump = p["gulp"] * np.exp(-((t - p["gulp_u"]) / 0.115) ** 2)
        _, N, B = frames(path)
        a = np.linspace(0, 2 * np.pi, self.neck_s, endpoint=False)
        ring = N[:, None, :] * (np.cos(a) * 0.94)[None, :, None] + B[:, None, :] * np.sin(a)[None, :, None]
        # swallowed things bulge towards the front and underside of the throat
        low = norm(np.array([0.55, 0.0, -0.85]))
        weight = 0.72 + 0.42 * np.clip(ring @ low, 0, 1)
        v = path[:, None, :] + ring * (r[:, None] + lump[:, None] * weight)[..., None]
        out["p_neck"] = T(v.reshape(-1, 3))

        head = lambda q: T(H + q @ R.T)
        out["p_head"] = head(self.head_v)

        U, V, W = self.crest_uvw
        crest = []
        for i in range(9):
            g = (i - 4) / 4
            length = 0.30 - 0.10 * abs(g) + 0.02 * (i % 2)
            wave = np.sin(p["flutter"] * 23 + i * 1.7 - U * 4.0) * 0.016 * U
            q = np.stack([-0.045 - 0.025 * abs(g) - U * length,
                          g * 0.075 + V * W * 0.013 + U * g * 0.05 + wave,
                          0.158 - 0.045 * g * g + 0.055 * np.sin(U * 2.4) + wave * 0.7 + (i % 2) * 0.006], -1)
            crest.append(q)
        out["p_crest"] = head(np.concatenate(crest))

        # upper bill
        a, c, w, h = self.bill_line(self.bs)
        cph, sph = np.cos(self.bphi), np.sin(self.bphi)
        b = w[:, None] * cph[None, :]
        z = np.where(sph[None, :] >= 0, h[:, None] * np.abs(sph)[None, :] ** 0.9, 0.013 * sph[None, :])
        z = c[:, None] + z + 0.012 * (np.exp(-(cph / 0.25) ** 2) * (sph > 0))[None, :] * (1 - smooth(0.9, 1, self.bs))[:, None]
        q = np.stack([np.repeat(a[:, None], len(self.bphi), 1), b, z], -1).reshape(-1, 3)
        out["p_bill"] = head(self.hinge(q, 0.25 * p["jaw"]))

        # lower mandible and pouch
        def bulge_at(s):
            return p["bulge"] * np.exp(-((s - p["bulge_s"]) / 0.13) ** 2)

        s = np.linspace(0, 1, self.ram_n)
        a, c, w, _ = self.bill_line(s)
        for side, sg in (("l", 1), ("r", -1)):
            path = np.stack([a, sg * w * 0.90 * (1 + 2.0 * bulge_at(s)) * (1 - 0.8 * smooth(0.95, 1, s)), c - 0.017], -1)
            v = tube(path, 0.0165 * (1 - 0.55 * s), 8)
            out["p_ramus_" + side] = head(self.hinge(v, -p["jaw"]))
        s = self.ps
        a, c, w, _ = self.bill_line(np.maximum(s, 0))
        a = 0.13 + 1.06 * s
        depth = (0.020 + 0.178 * np.exp(-((np.maximum(s, 0) - 0.17) / 0.35) ** 2)) * (1 - 0.9 * smooth(0.82, 1.0, s))
        depth = depth * smooth(-0.21, -0.02, s)
        bl = bulge_at(s)
        depth = depth + bl
        th = self.pth
        sn = np.sin(th) ** 0.8
        b = (w * 0.90 * (1 + 2.0 * bl))[:, None] * np.cos(th)[None, :]
        b = b * (1 + 0.22 * np.sin(th)[None, :] * (depth > 0.06)[:, None])
        b = b + p["swing"] * (depth * np.sin(np.clip(s, 0, 1) * np.pi))[:, None] * sn[None, :]
        z = (c - 0.017)[:, None] - depth[:, None] * sn[None, :]
        q = np.stack([np.repeat(a[:, None], len(th), 1), b, z], -1).reshape(-1, 3)
        jaw = -p["jaw"] * smooth(-0.1, 0.12, np.repeat(s, len(th)))
        out["p_pouch"] = head(self.hinge(q, jaw))

        # eyes
        for side, sg in (("l", 1.0), ("r", -1.0)):
            ec = np.array([0.100, sg * 0.108, 0.058])
            base = norm(np.array([0.50, sg * 0.86, 0.05]))
            d = base
            if p["look"] is not None:
                local = (T.inv(np.asarray(p["look"], float)) - H) @ R
                want = norm(local - ec)
                ang = np.arccos(np.clip(np.dot(want, base), -1, 1))
                if ang > 1e-3:
                    axis = np.cross(base, want)
                    d = rot(axis, min(ang, 0.62)) @ base
            M = basis_from_z(d)
            out["p_eye_" + side] = head(ec + self.eye_v @ M.T)
            up = np.array([0.0, 0.0, 1.0])
            up = norm(up - base * np.dot(up, base))
            lat = np.cross(base, up)
            shut = p["shut_r"] if side == "r" and p["shut_r"] is not None else p["shut"]
            for name, L, flip, lo, hi, closed_at in (("p_lid_", p["lid"], 1.0, -1.15, 1.50, 0.43),
                                                     ("p_lidlo_", p["lid_lo"], -1.0, -1.25, 0.55, 0.69)):
                al = lerp(lo, hi, np.clip(lerp(L, closed_at, shut), 0, 1))
                pole = flip * up * np.cos(al) + base * np.sin(al)
                if flip > 0:
                    pole = rot(base, p["tilt"] * sg * (1 - shut)) @ pole
                M = basis_from_z(pole, lat)
                out[name + side] = head(ec + (self.lid_v @ M.T) * (1.0 if flip > 0 else 0.99))
            gd = norm(d + 0.34 * up + 0.22 * np.array([1.0, 0.0, 0.0]))
            hidden_glint = shut > 0.6 or p["lid"] > 0.86
            out["p_glint_" + side] = head(ec + gd * self.eye_r * (0.2 if hidden_glint else 1.005) + self.glint_v)

        # wings
        if p["fold"]:
            n = len(self.wS)
            hidden = np.tile(T(np.array([0.0, 0.0, 0.0])), (n, 1))
            out["p_wing_l"] = hidden
            out["p_wing_r"] = hidden
            out["p_fold_l"] = T(self.fold_l)
            out["p_fold_r"] = T(self.fold_r)
        else:
            fr = self.wing_frames(p)
            v = self.wing_point(fr, self.wS, self.wK, self.wH + self.wB * fr[5])
            out["p_wing_l"] = T(v)
            out["p_wing_r"] = T(v * np.array([1, -1, 1]))
            hidden = np.tile(T(np.zeros(3)), (len(self.fold_l), 1))
            out["p_fold_l"] = hidden
            out["p_fold_r"] = hidden

        # tail fan
        U, V, W = self.tail_uvw
        tail = []
        for i in range(self.tail_n):
            g = (i - (self.tail_n - 1) / 2) / ((self.tail_n - 1) / 2)
            ang = g * 0.52
            length = 0.43 - 0.07 * abs(g)
            lift = 0.012 * np.sin(p["phase"] - 1.0) * U * p["amp"] / 0.55
            q = np.stack([-0.88 - U * length * np.cos(ang) + V * W * 0.052 * np.sin(ang) * 0.3,
                          g * 0.085 + U * length * np.sin(ang) + V * W * 0.052,
                          0.085 - 0.02 * g * g + U * 0.045 - V * V * 0.007 - abs(g) * 0.004 + (i % 2) * 0.004 + lift * 6 * U], -1)
            tail.append(q)
        out["p_tail"] = T(np.concatenate(tail))

        # legs and feet
        for k, (side, sg) in enumerate((("l", 1.0), ("r", -1.0))):
            hip = np.array([-0.36, sg * 0.185, -0.22])
            if p["pedals"] is None:
                ankle = np.array([-0.88, sg * 0.100, -0.215])
                knee = np.array([-0.60, sg * 0.150, -0.315])
                toe = norm((-1.0, sg * 0.05, 0.10))
                foot_up = np.array([0.0, 0.0, 1.0])
                scale = 0.85
            else:
                ankle = T.inv(np.asarray(p["pedals"][k], float) + np.array([-0.03, 0.0, 0.045]))
                hip = np.array([-0.30, sg * 0.30, -0.17])
                knee = ik2(hip, ankle, 0.50, 0.50, T.R.T @ np.array([1.0, sg * 0.35, 0.25]))
                toe = norm(T.R.T @ np.array([1.0, sg * 0.10, -0.06]))
                foot_up = T.R.T @ np.array([0.0, 0.0, 1.0])
                scale = 1.05
            u = np.linspace(0, 1, self.leg_n)[:, None]
            upper = hip + (knee - hip) * u
            lower = knee + (ankle - knee) * u
            v1 = tube(upper, lerp(0.062, 0.036, u[:, 0]), 10)
            v2 = tube(lower, lerp(0.036, 0.026, u[:, 0]) + 0.010 * np.exp(-(u[:, 0] / 0.1) ** 2), 10)
            out["p_leg_" + side] = T(np.concatenate([v1, v2]))
            fy = norm(np.cross(foot_up, toe))
            fz = np.cross(toe, fy)
            M = np.stack([toe, fy, fz], 1)
            out["p_foot_" + side] = T(ankle + (self.foot_v * scale) @ M.T)
        return out
