"""The sea: a polar grid displaced by Gerstner waves that scroll past the (stationary) flyer."""
import numpy as np

from common import grid_faces, smooth

G = 9.8


class Ocean:
    def __init__(self, nu=720, seed=11):
        rng = np.random.default_rng(seed)
        radii = [0.0, 0.07]
        while radii[-1] < 3200:
            radii.append(radii[-1] + max(0.068, radii[-1] * 0.0235))
        r = np.array(radii)
        a = np.linspace(0, 2 * np.pi, nu, endpoint=False)
        self.nr, self.nu = len(r), nu
        self.x = (r[:, None] * np.cos(a)[None, :]).ravel()
        self.y = (r[:, None] * np.sin(a)[None, :]).ravel()
        spacing = np.maximum(np.gradient(r), r * 2 * np.pi / nu)
        self.spacing = np.repeat(spacing, nu)
        self.faces = grid_faces(self.nr, nu, True)
        n = 58
        lam = np.exp(np.linspace(np.log(0.34), np.log(34.0), n)) * rng.uniform(0.9, 1.1, n)
        spread = np.radians(np.where(lam > 8, 22, 58))
        ang = np.radians(152) + rng.normal(0, 1, n) * spread
        self.k = 2 * np.pi / lam
        self.lam = lam
        self.d = np.stack([np.cos(ang), np.sin(ang)], -1)
        slope = np.where(lam > 12, 0.024, np.where(lam > 2.5, 0.040, 0.044))
        self.amp = slope / self.k * rng.uniform(0.7, 1.3, n)
        self.w = np.sqrt(G * self.k) * 0.82
        self.ph = rng.uniform(0, 2 * np.pi, n)
        # fade out waves the grid cannot resolve at each radius
        ring_spacing = spacing
        self.fade = smooth(2.2, 4.5, lam[None, :] / ring_spacing[:, None]).astype(np.float32)

    def evaluate(self, t, scroll, speed, chop=1.0, mask=None):
        """Positions, velocities and foam/crest attributes on the grid."""
        nr, nu = self.nr, self.nu
        X = self.x.reshape(nr, nu).astype(np.float32)
        Y = self.y.reshape(nr, nu).astype(np.float32)
        px, py = X.copy(), Y.copy()
        z = np.zeros_like(X)
        vx = np.full_like(X, -speed)
        vy = np.zeros_like(X)
        vz = np.zeros_like(X)
        jxx = np.ones_like(X)
        jyy = np.ones_like(X)
        jxy = np.zeros_like(X)
        WX = (X + np.float32(scroll))
        Q = 0.82
        for i in range(len(self.k)):
            valid = self.fade[:, i]
            rows = np.nonzero(valid > 0.002)[0]
            if not len(rows):
                continue
            s = slice(rows[0], rows[-1] + 1)
            A = (self.amp[i] * chop * valid[s])[:, None].astype(np.float32)
            dx, dy = self.d[i].astype(np.float32)
            k = np.float32(self.k[i])
            ph = k * (dx * WX[s] + dy * Y[s]) - np.float32(self.w[i] * t - self.ph[i])
            sn, cs = np.sin(ph), np.cos(ph)
            px[s] += Q * A * dx * cs
            py[s] += Q * A * dy * cs
            z[s] += A * sn
            om = np.float32(self.w[i])
            vx[s] += Q * A * dx * sn * om
            vy[s] += Q * A * dy * sn * om
            vz[s] -= A * cs * om
            q = Q * A * k * sn
            jxx[s] -= q * dx * dx
            jyy[s] -= q * dy * dy
            jxy[s] -= q * dx * dy
        J = jxx * jyy - jxy * jxy
        foam = smooth(0.50, 0.16, J) * 0.75
        crest = smooth(0.02, 0.42, z) * smooth(1.15, 0.55, J)
        wco = np.stack([WX, Y, np.full_like(X, t * 0.42)], -1)
        P = np.stack([px, py, z], -1).reshape(-1, 3)
        V = np.stack([vx, vy, vz], -1).reshape(-1, 3)
        foam = foam.ravel()
        if mask is not None:
            extra, lift = mask(P[:, 0], P[:, 1])
            foam = np.maximum(foam, extra)
            P[:, 2] += lift
        return P, V, wco.reshape(-1, 3), foam.astype(np.float32), crest.ravel().astype(np.float32)

    def height(self, x, y, t, scroll, chop=1.0):
        """Water height under a few points (first order, enough to place contact effects)."""
        x = np.atleast_1d(np.asarray(x, float))
        y = np.atleast_1d(np.asarray(y, float))
        ph = self.k[None, :] * ((x + scroll)[:, None] * self.d[None, :, 0] + y[:, None] * self.d[None, :, 1]) \
            - (self.w * t - self.ph)[None, :]
        return (np.sin(ph) * self.amp[None, :] * chop).sum(1)
