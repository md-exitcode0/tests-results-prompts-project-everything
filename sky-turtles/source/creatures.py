"""Things that fly: cranes, an airship, a dragon, jellyfish, lanterns."""
import numpy as np

from pal import P
from vox import Grid


def crane_body():
    g = Grid(40, 20, 24)
    cy, cz = 10, 12
    g.ball((16, cy, cz), (9, 3.6, 3.4), P["crane"])
    g.stroke([(24, cy, cz + 1), (28, cy, cz + 5), (30, cy, cz + 9), (31, cy, cz + 11)], [2.0, 1.5, 1.3, 1.5], P["crane"])
    g.ball((32, cy, cz + 12), 1.9, P["crane"])
    g.box((32, cy - 1, cz + 15), (34, cy + 1, cz + 16), P["crane_red"])
    g.box((33, cy, cz + 11), (38, cy + 1, cz + 12), P["crane_black"])
    g.stroke([(8, cy, cz - 2), (1, cy, cz - 3)], [2.2, 1.0], P["crane_black"])
    g.box((4, cy, cz - 3), (0, cy + 1, cz - 4), P["crane_leg"]) if False else None
    g.stroke([(10, cy - 1, cz - 3), (2, cy - 1, cz - 5)], 0.6, P["crane_leg"])
    g.stroke([(10, cy + 1, cz - 3), (2, cy + 1, cz - 5)], 0.6, P["crane_leg"])
    return g, np.array([15.0, cy, cz])


def crane_wing():
    """Left wing, root at the grid origin edge, spanning +y."""
    g = Grid(18, 40, 6)
    for y in range(2, 38):
        u = (y - 2) / 36
        chord = 10 * (1 - u * 0.6)
        x0 = 8 - 7 * u ** 1.5
        g.box((x0 - chord / 2, y, 2), (x0 + chord / 2, y + 1, 4), P["crane"])
        if u > 0.5:
            g.box((x0 - chord / 2, y, 2), (x0 - chord / 2 + 3, y + 1, 4), P["crane_black"])
    return g, np.array([8.0, 2.0, 3.0])


def lantern():
    g = Grid(5, 5, 6)
    g.box((1, 1, 0), (4, 4, 5), P["lantern_gold"])
    g.box((2, 2, 5), (3, 3, 6), P["wood_dark"])
    return g


def jelly(rng):
    R = 9
    g = Grid(2 * R + 6, 2 * R + 6, R * 3 + 12)
    c = R + 3
    top = R * 3 + 6
    cols = [P["jelly"], P["jelly2"], P["jelly3"]][int(rng.integers(0, 3))]
    g.ball((c, c, top - R * 0.6), (R, R, R * 0.65), cols)
    g.ball((c, c, top - R * 0.7), (R * 0.6, R * 0.6, R * 0.4), P["spark"])
    for a in np.linspace(0, 2 * np.pi, 9, endpoint=False):
        x, y = c + np.cos(a) * R * 0.75, c + np.sin(a) * R * 0.75
        ln = int(rng.integers(R, R * 2 + 4))
        for k in range(ln):
            g.set([[int(x + np.sin(k / 3.0 + a) * 1.2), int(y), int(top - R * 0.6 - 1 - k)]], cols, only_air=True)
    return g, np.array([c, c, top])


def airship():
    L, W, H = 80, 26, 90
    g = Grid(L + 20, W + 20, H)
    cy = (W + 20) // 2
    # hull: a carved wooden boat
    for x in range(L):
        u = (x - L / 2) / (L / 2)
        w = 10 * (1 - u ** 2) ** 0.6 + 1
        zb = 14 + 6 * u * u * 1.2
        for z in range(int(zb) - 7, int(zb) + 1):
            ww = w * (1 - 0.12 * (zb - z))
            g.box((x + 10, cy - ww, z), (x + 11, cy + ww, z + 1), P["wood"] if z > zb - 2 else P["wood_dark"])
    g.box((10, cy - 1, 15), (L + 10, cy + 1, 16), P["red_dark"])
    # deckhouse
    g.box((34, cy - 6, 15), (56, cy + 6, 24), P["plaster"])
    for k in range(4):
        g.box((36 + k * 5, cy - 7, 17), (39 + k * 5, cy - 6, 21), P["window"])
        g.box((36 + k * 5, cy + 6, 17), (39 + k * 5, cy + 7, 21), P["window"])
    g.box((32, cy - 8, 24), (58, cy + 8, 25), P["tile_brown"])
    g.box((36, cy - 5, 25), (54, cy + 5, 26), P["tile_brown2"])
    # masts and battened sails
    for xm, hs in ((26, 36), (66, 28)):
        g.box((xm, cy, 15), (xm + 1, cy + 1, 15 + hs + 6), P["wood_dark"])
        for k in range(hs // 5):
            z = 18 + k * 5
            wd = 11 - k * 0.9
            g.box((xm + 1, cy - wd, z), (xm + 2, cy + wd, z + 4), P["sail"] if k % 3 else P["sail_red"])
            g.box((xm + 1, cy - wd - 1, z + 4), (xm + 3, cy + wd + 1, z + 5), P["wood_dark"])
    # the balloon above the middle
    g.ball((46, cy, H - 22), (26, 11, 14), P["balloon"])
    for k in range(-24, 25, 6):
        g.box((46 + k, cy - 10, H - 24), (46 + k + 2, cy + 10, H - 6), P["balloon2"]) if abs(k) < 22 and False else None
    for a in np.linspace(0, 2 * np.pi, 10, endpoint=False):
        x = 46 + np.cos(a) * 24; y = cy + np.sin(a) * 10
        g.ball((x, y, H - 22), (2.2, 2.2, 13 * np.sqrt(max(1 - ((x - 46) / 26) ** 2, 0)) + 2), P["balloon2"] if int(a * 5) % 2 else P["balloon3"], only_air=False, replace=[P["balloon"]])
    for xx, yy in ((34, -7), (58, -7), (34, 7), (58, 7)):
        g.stroke([(xx, cy + yy, 24), (46 + (xx - 46) * 0.7, cy + yy * 0.8, H - 30)], 0.45, P["black"], step=2.0)
    # stern lanterns and a tail fin
    g.box((8, cy - 1, 22), (10, cy + 1, 24), P["lantern_red"]); g.box((L + 8, cy - 1, 22), (L + 10, cy + 1, 24), P["lantern_red"])
    g.box((4, cy, 14), (12, cy + 1, 28), P["red"])
    g.ball((46, cy, H - 8), 2.0, P["gold"])
    return g, np.array([46.0, cy, 20.0])


def dragon_parts(rng):
    out = {}
    h = Grid(46, 30, 30)
    cy, cz = 15, 14
    h.ball((20, cy, cz), (11, 7, 6.5), P["dragon"])
    h.ball((30, cy, cz - 2), (8, 5, 4), P["dragon"])
    h.box((36, cy - 3, cz - 4), (40, cy + 3, cz - 2), P["dragon_belly"])
    for s in (-1, 1):
        h.ball((24, cy + s * 6, cz + 3), 2.2, P["eye_white"]); h.ball((25.5, cy + s * 6.5, cz + 3.5), 1.2, P["pupil"])
        h.stroke([(18, cy + s * 3, cz + 5), (10, cy + s * 5, cz + 12), (4, cy + s * 5, cz + 15)], [1.7, 1.3, 0.8], P["dragon2"])
        h.stroke([(34, cy + s * 3, cz - 1), (38, cy + s * 11, cz + 2), (36, cy + s * 16, cz - 2)], 0.7, P["dragon_mane"])
    for k in range(5):
        h.ball((20 - k * 4, cy, cz + 7 - k * 0.2), (3, 1.6, 4), P["dragon_mane"])
    h.ball((27, cy, cz + 6), 1.8, P["dragon_glow"])
    out["head"] = (h, np.array([8.0, cy, cz]))
    b = Grid(14, 20, 20)
    b.ball((7, 10, 8), (6.2, 6.0, 6.0), P["dragon"])
    b.box((3, 7, 2), (11, 13, 4), P["dragon_belly"])
    b.ball((7, 10, 14), (4.2, 1.6, 5.0), P["dragon_mane"])
    b.box((6, 10, 15), (8, 11, 17), P["dragon_glow"])
    out["body"] = (b, np.array([7.0, 10.0, 8.0]))
    t = Grid(14, 20, 20)
    t.ball((7, 10, 8), (5.0, 3.6, 3.6), P["dragon"])
    t.ball((7, 10, 12), (3, 1.3, 3.5), P["dragon_mane"])
    out["tail"] = (t, np.array([7.0, 10.0, 8.0]))
    return out
