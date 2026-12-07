"""Trees, shrubs, rocks and flowers as small grids (ground at z=0, trunk at the grid centre)."""
import numpy as np

from pal import P
from vox import Grid


def _trunk(g, c, h, r0, r1, rng, lean=0.0):
    pts = []
    n = max(int(h // 4), 2)
    for k in range(n + 1):
        u = k / n
        pts.append((c[0] + lean * u * u * h * 0.3 + rng.normal(0, 0.5) * u, c[1] + rng.normal(0, 0.5) * u, h * u))
    g.stroke(pts, np.linspace(r0, r1, n + 1), P["trunk"], step=0.8)
    return np.array(pts)


def sakura(rng, h=None, tone=None):
    h = h or int(rng.integers(26, 40))
    R = int(h * 0.62)
    S = 2 * R + 14
    g = Grid(S, S, h + R + 6)
    c = (S // 2, S // 2)
    pts = _trunk(g, c, h * 0.66, 2.6, 1.6, rng, lean=rng.uniform(-1, 1))
    cols = [P["sakura"], P["sakura2"], P["sakura3"]] if tone is None else tone
    # a few forks
    tops = [pts[-1]]
    for _ in range(int(rng.integers(2, 4))):
        a = rng.uniform(0, 2 * np.pi)
        b = pts[int(len(pts) * rng.uniform(0.45, 0.75))]
        e = b + np.array([np.cos(a) * R * 0.6, np.sin(a) * R * 0.6, h * 0.22])
        g.stroke([b, (b + e) / 2 + [0, 0, 1.5], e], [1.7, 1.2, 0.9], P["trunk"])
        tops.append(e)
    for t in tops:
        for _ in range(3):
            o = rng.normal(0, R * 0.32, 3) * [1, 1, 0.5]
            r = rng.uniform(0.5, 0.75) * R
            g.ball(t + o + [0, 0, R * 0.3], (r, r, r * 0.8), cols[int(rng.integers(0, len(cols)))], fuzz=0.33)
    # a few darker deep-pink flecks and light ones to give the blossom some structure
    for _ in range(int(R * 5)):
        a = rng.uniform(0, 2 * np.pi); b = rng.uniform(0.2, 1.0)
        pos = tops[0] + [np.cos(a) * R * 0.85 * b, np.sin(a) * R * 0.85 * b, R * 0.3 + rng.normal(0, R * 0.4)]
        g.set(np.round(pos).astype(int), P["sakura_deep"] if rng.random() < 0.5 else P["sakura3"], only_air=False) if g.m[tuple(np.clip(np.round(pos).astype(int), 0, g.shape - 1))] in cols else None
    return g


def broadleaf(rng, kind="maple", h=None):
    h = h or int(rng.integers(24, 36))
    R = int(h * 0.55)
    S = 2 * R + 14
    g = Grid(S, S, h + R + 6)
    c = (S // 2, S // 2)
    pal = {"maple": [P["maple"], P["maple2"], P["maple3"]], "ginkgo": [P["ginkgo"], P["ginkgo2"], P["ginkgo"]],
           "green": [P["leaf"], P["leaf2"], P["leaf3"]]}[kind]
    pts = _trunk(g, c, h * 0.62, 2.4, 1.5, rng, lean=rng.uniform(-1, 1))
    top = pts[-1]
    for _ in range(int(rng.integers(5, 8))):
        o = rng.normal(0, R * 0.38, 3) * [1, 1, 0.55]
        r = rng.uniform(0.45, 0.72) * R
        sq = (1.0, 1.0, 0.8) if kind != "ginkgo" else (0.75, 0.75, 1.15)
        g.ball(top + o + [0, 0, R * 0.35], (r * sq[0], r * sq[1], r * sq[2]), pal[int(rng.integers(0, len(pal)))], fuzz=0.3)
    return g


def pine(rng, h=None, tall=False):
    h = h or int(rng.integers(32, 48) if not tall else rng.integers(46, 64))
    R = int(h * (0.30 if tall else 0.38))
    S = 2 * R + 10
    g = Grid(S, S, h + 6)
    c = S // 2
    g.cyl((c, c), 2.0, 0, h * 0.5, P["trunk"], taper=0.6)
    tiers = int(h // 6)
    cols = [P["pine"], P["pine2"], P["pine3"]]
    for k in range(tiers):
        u = k / max(tiers - 1, 1)
        z = h * 0.18 + u * h * 0.78
        r = R * (1.0 - 0.88 * u) + 1.2
        g.ball((c + rng.normal(0, 0.6), c + rng.normal(0, 0.6), z), (r, r, 2.9), cols[k % 3], fuzz=0.28)
    g.ball((c, c, h * 0.96), (1.8, 1.8, 3.0), P["pine2"])
    return g


def willow(rng, h=None):
    h = h or int(rng.integers(26, 36))
    R = int(h * 0.62)
    S = 2 * R + 14
    g = Grid(S, S, h + 10)
    c = (S // 2, S // 2)
    pts = _trunk(g, c, h * 0.62, 2.8, 1.8, rng, lean=rng.uniform(-1, 1))
    top = pts[-1]
    g.ball(top + [0, 0, 2], (R * 0.78, R * 0.78, R * 0.42), P["willow"], fuzz=0.3)
    for _ in range(int(R * 5)):
        a = rng.uniform(0, 2 * np.pi); rr = R * rng.uniform(0.35, 0.95)
        x, y = c[0] + np.cos(a) * rr, c[1] + np.sin(a) * rr
        z0 = top[2] + 2 - rr * 0.1
        ln = int(rng.uniform(0.35, 0.95) * (z0))
        for k in range(ln):
            g.set([[int(x), int(y), int(z0 - k)]], P["willow"] if k % 7 else P["leaf2"], only_air=True)
    return g


def bamboo(rng, n=9, hmax=44):
    S = 26
    g = Grid(S, S, hmax + 10)
    for _ in range(n):
        x, y = rng.integers(4, S - 4, 2)
        h = int(rng.integers(hmax // 2 + 6, hmax))
        for z in range(h):
            g.set([[x, y, z]], P["bamboo2"] if z % 7 == 0 else P["bamboo"])
            if z % 7 == 0 and z > 6:
                g.set([[x, y, z]], P["bamboo2"])
        for k in range(5):
            zz = h - k * 4
            if zz < 8:
                continue
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (-1, -1)):
                g.set([[x + dx + int(rng.integers(-1, 2)), y + dy, zz - 1]], P["bamboo_leaf"], only_air=True)
                g.set([[x + dx // 2, y + dy // 2, zz]], P["bamboo_leaf"], only_air=True)
    return g


def shrub(rng, kind="hydr"):
    r = int(rng.integers(4, 7))
    g = Grid(2 * r + 6, 2 * r + 6, r + 6)
    c = r + 3
    cols = {"hydr": [P["hydr"], P["hydr2"], P["sakura3"]], "azalea": [P["sakura_deep"], P["sakura2"], P["flower_r"]],
            "green": [P["leaf"], P["leaf2"], P["leaf3"]], "tea": [P["leaf3"], P["leaf"], P["flower_w"]]}[kind]
    g.ball((c, c, r * 0.7 + 1), (r, r, r * 0.75), P["leaf3"], fuzz=0.0)
    for _ in range(int(rng.integers(3, 6))):
        o = rng.normal(0, r * 0.35, 3) * [1, 1, 0.3]
        g.ball(np.array([c, c, r * 0.8 + 1]) + o, rng.uniform(0.5, 0.8) * r, cols[int(rng.integers(0, len(cols)))], fuzz=0.25)
    return g


def rock(rng, size=8, moss=True):
    S = int(size * 2.6) + 6
    g = Grid(S, S, int(size * 1.8) + 6)
    c = S // 2
    for _ in range(int(rng.integers(2, 5))):
        o = rng.normal(0, size * 0.4, 2)
        r = rng.uniform(0.55, 1.0) * size
        g.ball((c + o[0], c + o[1], r * 0.6), (r, r * rng.uniform(0.7, 1.1), r * 0.75), P[rng.choice(["rock", "rock_dark", "rock_light"])])
    if moss:
        top = np.argwhere(g.m > 0)
        zmax = top[:, 2].max()
        sel = top[(top[:, 2] >= zmax - 2) & (rng.random(len(top)) < 0.6)]
        g.m[tuple(sel.T)] = P["rock_moss"]
    return g


def wisteria_arbor(rng, w=28, d=12):
    g = Grid(w + 4, d + 4, 28)
    for x in (2, w + 1):
        for y in (2, d + 1):
            g.box((x, y, 0), (x + 1, y + 1, 14), P["wood"])
    for x in range(2, w + 2, 3):
        g.box((x, 2, 14), (x + 1, d + 2, 15), P["wood_dark"])
    g.box((2, 2, 15), (w + 2, 3, 16), P["wood"]); g.box((2, d + 1, 15), (w + 2, d + 2, 16), P["wood"])
    cols = [P["wisteria"], P["wisteria2"], P["wisteria3"]]
    for _ in range(int(w * d * 0.55)):
        x = int(rng.integers(2, w + 2)); y = int(rng.integers(2, d + 2)); ln = int(rng.integers(3, 12))
        for k in range(ln):
            g.set([[x, y, 14 - k]], cols[int(rng.integers(0, 3)) if k < ln - 2 else 1], only_air=True)
    g.box((2, 2, 16), (w + 2, d + 2, 17), P["leaf"]) if False else None
    return g


def flower_patch(rng, r=6):
    g = Grid(2 * r + 2, 2 * r + 2, 4)
    cols = [P["flower_r"], P["flower_w"], P["flower_y"], P["flower_p"], P["flower_b"], P["flower_o"]]
    base = cols[int(rng.integers(0, 6))]
    for _ in range(int(r * r * 1.4)):
        a = rng.uniform(0, 2 * np.pi); rr = r * np.sqrt(rng.random())
        x, y = r + 1 + np.cos(a) * rr, r + 1 + np.sin(a) * rr
        g.set([[int(x), int(y), 0]], base if rng.random() < 0.7 else cols[int(rng.integers(0, 6))])
        if rng.random() < 0.25:
            g.set([[int(x), int(y), 1]], P["leaf2"])
    return g


def crystal_cluster(rng, n=6, hmax=30):
    S = int(hmax * 1.1) + 10
    g = Grid(S, S, hmax + 8)
    c = S // 2
    g.ball((c, c, 2), (hmax * 0.38, hmax * 0.38, 3.5), P["rock_dark"])
    for k in range(n):
        a = rng.uniform(0, 2 * np.pi)
        d = rng.uniform(0, hmax * 0.22)
        h = rng.uniform(0.45, 1.0) * hmax
        x, y = c + np.cos(a) * d, c + np.sin(a) * d
        g.cyl((x, y), rng.uniform(2.2, 3.6), 2, 2 + h, P["crystal"] if rng.random() < 0.65 else P["crystal2"], taper=0.04)
    return g


def mushroom(rng, size=None, glow=True):
    s = size or int(rng.integers(7, 15))
    g = Grid(s * 2 + 8, s * 2 + 8, s * 2 + 8)
    c = s + 4
    g.cyl((c, c), max(s * 0.14, 1.2), 0, s * 0.9, P["belly"])
    cap = P["mush1"] if glow and rng.random() < 0.6 else (P["mush2"] if glow else P["flower_r"])
    g.ball((c, c, s * 0.9), (s * 0.9, s * 0.9, s * 0.55), cap)
    g.box((0, 0, 0), (g.shape[0], g.shape[1], int(s * 0.9)), 0, replace=[cap]) if False else None
    for _ in range(int(s)):
        a = rng.uniform(0, 2 * np.pi); r = rng.uniform(0, s * 0.7)
        g.set([[int(c + np.cos(a) * r), int(c + np.sin(a) * r), int(s * 0.9 + s * 0.5 * np.sqrt(max(1 - (r / (s * 0.9)) ** 2, 0)))]], P["flower_w"] if not glow else P["eye_glint"])
    return g


def lantern_tree(rng):
    g = broadleaf(rng, "green", h=26)
    for _ in range(26):
        x, y, z = rng.integers(4, g.shape[0] - 4), rng.integers(4, g.shape[1] - 4), rng.integers(18, g.shape[2] - 4)
        if g.m[x, y, z] > 0:
            g.set([[x, y, z]], P["lantern_gold"])
    return g
