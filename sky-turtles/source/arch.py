"""Buildings and street furniture, each returned as a small Grid with ground at z=0 (origin at the min corner)."""
import numpy as np

from pal import P
from vox import Grid


def face_slab(g, axis, side, c, a0, a1, z0, z1, mat, depth=1):
    """Paint a thin slab on a wall: axis=0 -> wall plane x=c, axis=1 -> y=c; side 0 = outer face toward -axis."""
    lo = [0, 0, z0]
    hi = [0, 0, z1]
    other = 1 - axis
    lo[other], hi[other] = a0, a1
    if side == 0:
        lo[axis], hi[axis] = c - depth, c
    else:
        lo[axis], hi[axis] = c, c + depth
    g.box(lo, hi, mat)


def window(g, axis, side, c, a, z, w=4, h=4, glow="window", lattice=True, frame=True):
    if frame:
        face_slab(g, axis, side, c, a - 1, a + w + 1, z - 1, z + h + 1, P["wood_dark"], 1)
    face_slab(g, axis, side, c, a, a + w, z, z + h, P[glow], 1)
    if lattice:
        face_slab(g, axis, side, c, a + w // 2, a + w // 2 + 1, z, z + h, P["wood_dark"], 1)
        face_slab(g, axis, side, c, a, a + w, z + h // 2, z + h // 2 + 1, P["wood_dark"], 1)


def roof_hip(g, x0, y0, x1, y1, z0, tiles, rise=1.0, ridge=None, cap=True, upturn=True, rows=2, kmax=None):
    """Stepped hip roof over the rectangle; ridge runs along the longer side."""
    w, d = x1 - x0, y1 - y0
    k = 0
    while True:
        ix = int(k * rise)
        a0, b0, a1, b1 = x0 + ix, y0 + ix, x1 - ix, y1 - ix
        if a1 - a0 < 1 or b1 - b0 < 1:
            break
        g.box((a0, b0, z0 + k), (a1, b1, z0 + k + 1), tiles[(k // rows) % len(tiles)] if k else tiles[1 % len(tiles)])
        k += 1
        if k > 40 or (kmax is not None and k >= kmax):
            break
    if cap and ridge is not None:
        g.box((a0 - 0 if False else x0 + int((k - 1) * rise), y0 + int((k - 1) * rise), z0 + k - 1),
              (x1 - int((k - 1) * rise), y1 - int((k - 1) * rise), z0 + k), ridge)
    if upturn:
        for (cx, cy, sx, sy) in ((x0, y0, -1, -1), (x1, y0, 1, -1), (x0, y1, -1, 1), (x1, y1, 1, 1)):
            g.box((cx + (0 if sx < 0 else -1) + sx * 2, cy + (0 if sy < 0 else -1) + sy * 2, z0 + 1),
                  (cx + (1 if sx < 0 else 0) + sx * 2, cy + (1 if sy < 0 else 0) + sy * 2, z0 + 2), tiles[0])
            g.box((cx + (0 if sx < 0 else -1) + sx, cy + (0 if sy < 0 else -1) + sy, z0 + 1),
                  (cx + (1 if sx < 0 else 0) + sx, cy + (1 if sy < 0 else 0) + sy, z0 + 2), tiles[0])
    return k


def house(rng, w=18, d=14, floors=1, theme=None):
    themes = {
        "gray": (("tile_gray", "tile_gray2"), "plaster"), "blue": (("tile_blue", "tile_blue2"), "plaster"),
        "brown": (("tile_brown", "tile_brown2"), "plaster2"), "thatch": (("thatch", "thatch2"), "plaster2"),
        "teal": (("teal", "teal_dark"), "plaster"),
    }
    theme = theme or rng.choice(list(themes))
    tiles = tuple(P[t] for t in themes[theme][0])
    wallm = P[themes[theme][1]]
    pad = 7
    H = 9 + (9 if floors == 2 else 0) + 18
    g = Grid(w + 2 * pad, d + 2 * pad, H + 8)
    x0, y0, x1, y1 = pad, pad, pad + w, pad + d
    zf, hf = 2, 9
    g.box((x0 - 1, y0 - 1, 0), (x1 + 1, y1 + 1, zf), P["stone"])
    g.box((x0, y0, zf), (x1, y1, zf + hf), wallm)
    # timber frame
    for xs in np.linspace(x0, x1 - 1, max(int(w // 6), 2)).astype(int):
        g.box((xs, y0, zf), (xs + 1, y1, zf + hf), P["wood_dark"]) if False else None
        face_slab(g, 1, 0, y0, xs, xs + 1, zf, zf + hf, P["wood_dark"])
        face_slab(g, 1, 1, y1, xs, xs + 1, zf, zf + hf, P["wood_dark"])
    for ys in np.linspace(y0, y1 - 1, max(int(d // 6), 2)).astype(int):
        face_slab(g, 0, 0, x0, ys, ys + 1, zf, zf + hf, P["wood_dark"])
        face_slab(g, 0, 1, x1, ys, ys + 1, zf, zf + hf, P["wood_dark"])
    # a wooden skirt and a beam under the eaves, on all four sides
    for ax, c0, c1, lo, hi in ((1, y0, y1, x0, x1), (0, x0, x1, y0, y1)):
        for side, c in ((0, c0), (1, c1)):
            face_slab(g, ax, side, c, lo, hi, zf, zf + 2, P["wood"])
            face_slab(g, ax, side, c, lo, hi, zf + hf - 1, zf + hf, P["wood_dark"])
    glow = "window" if rng.random() < 0.7 else "window2"
    # front (y0): door and windows; back and sides: windows
    dx = x0 + int(rng.integers(3, max(w - 8, 4)))
    face_slab(g, 1, 0, y0, dx, dx + 5, zf, zf + 7, P["wood_light"])
    face_slab(g, 1, 0, y0, dx + 2, dx + 3, zf, zf + 7, P["wood_dark"])
    face_slab(g, 1, 0, y0, dx - 1, dx + 6, zf + 7, zf + 8, P["wood_dark"])
    noren = P[rng.choice(["noren_blue", "noren_red", "noren_wh"])]
    if rng.random() < 0.5:
        face_slab(g, 1, 0, y0 - 1, dx + 0, dx + 5, zf + 3, zf + 7, noren, 1)
    for wx in range(x0 + 2, x1 - 5, 7):
        if wx + 5 < dx or wx > dx + 6:
            window(g, 1, 0, y0, wx, zf + 3, 4, 4, glow)
    for wx in range(x0 + 3, x1 - 5, 7):
        window(g, 1, 1, y1, wx, zf + 3, 4, 4, glow)
    for wy in range(y0 + 3, y1 - 4, 6):
        window(g, 0, 0, x0, wy, zf + 3, 3, 4, glow)
        window(g, 0, 1, x1, wy, zf + 3, 3, 4, glow)
    # engawa porch
    if w >= 14:
        g.box((x0 + 1, y0 - 4, zf), (x1 - 1, y0, zf + 1), P["wood_light"])
        for xs in (x0 + 1, x1 - 2):
            g.box((xs, y0 - 4, zf + 1), (xs + 1, y0 - 3, zf + 7), P["wood_dark"])
        g.box((x0 + 1, y0 - 4, zf + 2), (x1 - 1, y0 - 3, zf + 3), P["wood_dark"])
    z = zf + hf
    if floors == 2:
        # skirt roof, then a smaller upper storey with a balcony
        roof_hip(g, x0 - 3, y0 - 3, x1 + 3, y1 + 3, z, tiles, rise=1.0, cap=False, rows=1)
        g.box((x0 - 3, y0 - 3, z + 1), (x1 + 3, y1 + 3, z + 1), 0)
        g.box((x0 + 2, y0 + 2, z), (x1 - 2, y1 - 2, z + 8), wallm)
        for xs in np.linspace(x0 + 2, x1 - 3, 4).astype(int):
            face_slab(g, 1, 0, y0 + 2, xs, xs + 1, z, z + 8, P["wood_dark"])
        for wx in range(x0 + 4, x1 - 7, 6):
            window(g, 1, 0, y0 + 2, wx, z + 2, 4, 4, glow)
        for wy in range(y0 + 5, y1 - 6, 6):
            window(g, 0, 1, x1 - 2, wy, z + 2, 3, 4, glow)
        face_slab(g, 1, 0, y0 + 2, x0 + 2, x1 - 2, z + 7, z + 8, P["wood_dark"])
        z += 8
        # a little lamp on the balcony corner
        g.box((x0 + 2, y0 + 1, z - 7), (x0 + 3, y0 + 2, z - 3), P["wood_dark"])
        k = roof_hip(g, x0, y0, x1, y1, z, tiles, rise=1.0, ridge=P["gold_dark"], rows=1)
    else:
        k = roof_hip(g, x0 - 3, y0 - 3, x1 + 3, y1 + 3, z, tiles, rise=1.0, ridge=P["tile_gray2"], rows=1)
    # a hanging lantern at the door
    lx = dx + 2
    g.box((lx, y0 - 2, zf + 6), (lx + 1, y0 - 1, zf + 7), P["wood_dark"])
    g.box((lx - 1, y0 - 3, zf + 3), (lx + 2, y0 - 1, zf + 6), P["lantern_red"] if rng.random() < 0.6 else P["lantern_wh"])
    # plant pots / barrels
    for _ in range(int(rng.integers(0, 3))):
        px = int(rng.integers(x0, x1 - 1)); py = y0 - int(rng.integers(5, 6))
        if py >= 0:
            g.box((px, py, 0), (px + 2, py + 2, 2), P["wood"])
            g.ball((px + 1, py + 1, 3), 1.8, P[rng.choice(["leaf2", "flower_r", "flower_y", "flower_p"])])
    g.origin = (pad, pad)
    return g


def stall(rng):
    g = Grid(18, 14, 18)
    for x, y in ((1, 1), (15, 1), (1, 11), (15, 11)):
        g.box((x, y, 0), (x + 1, y + 1, 12 if y == 1 else 10), P["wood_dark"])
    cols = [P[c] for c in rng.choice(["awn_r", "awn_y", "awn_g", "awn_b"], 2, replace=False)] + [P["awn_w"]]
    for k in range(16):
        g.box((k + 1, 0, 10 + (0 if k % 2 else 0)), (k + 2, 13, 12), cols[(k // 2) % 2])
    g.box((1, 0, 9), (17, 1, 10), cols[0])
    g.box((2, 3, 0), (16, 8, 4), P["wood"])
    g.box((2, 3, 4), (16, 8, 5), P["wood_light"])
    for i in range(12):
        gx, gy = 3 + i % 6 * 2, 4 + (i // 6) * 2
        g.ball((gx, gy, 6), 1.2, P[rng.choice(["flower_r", "flower_o", "ginkgo", "leaf2", "sakura", "flower_b"])])
    g.box((8, 1, 8), (10, 2, 9), P["lantern_red"])
    return g


def torii(w=22, h=19):
    g = Grid(w + 8, 8, h + 6)
    for x in (3, w - 1):
        g.cyl((x + 1.5, 4), 2.2, 0, h - 1, P["red"], taper=0.85)
        g.box((x - 2, 1, 0), (x + 5, 7, 2), P["black"])
    g.box((1, 2, h - 6), (w + 7 - 1, 6, h - 4), P["red_dark"])  # nuki
    g.box((0, 1, h - 3), (w + 8, 7, h - 1), P["black"])  # kasagi
    g.box((-0 + 1, 1, h - 1), (w + 7, 7, h), P["black"])
    g.box((0, 1, h), (2, 7, h + 2), P["black"]); g.box((w + 6, 1, h), (w + 8, 7, h + 2), P["black"])
    g.box((w // 2 + 1, 3, h - 11), (w // 2 + 7, 5, h - 6), P["gold_dark"])
    return g


def stone_lantern(h=10):
    g = Grid(7, 7, h + 6)
    g.box((1, 1, 0), (6, 6, 1), P["stone_dark"])
    g.box((2, 2, 1), (5, 5, h - 3), P["stone"])
    g.box((1, 1, h - 3), (6, 6, h - 2), P["stone"])
    g.box((2, 2, h - 2), (5, 5, h + 1), P["lantern_gold"])
    g.box((0, 0, h + 1), (7, 7, h + 2), P["stone_dark"])
    g.box((1, 1, h + 2), (6, 6, h + 3), P["stone"])
    g.box((2, 2, h + 3), (5, 5, h + 4), P["stone"])
    g.box((3, 3, h + 4), (4, 4, h + 5), P["stone_dark"])
    return g


def lantern_post(h=16):
    g = Grid(9, 5, h + 4)
    g.box((4, 2, 0), (5, 3, h), P["wood_dark"])
    g.box((1, 2, h - 3), (8, 3, h - 2), P["wood_dark"])
    for x in (1, 7):
        g.box((x - 1, 1, h - 8), (x + 2, 4, h - 3), P["lantern_red"] if x == 1 else P["lantern_gold"])
        g.box((x, 2, h - 3), (x + 1, 3, h - 2), P["wood_dark"])
    return g


def koi_pole(rng, h=38):
    g = Grid(14, 14, h + 8)
    g.box((6, 6, 0), (8, 8, h), P["wood_dark"])
    g.ball((7, 7, h + 1), 2.0, P["gold"])
    cols = ["koi_k", "koi_r", "koi_o", "awn_b", "awn_g"]
    for i, c in enumerate(cols):
        z = h - 3 - i * 6
        for k in range(8):
            r = 2.8 * (1 - k / 10) + 0.5
            g.ball((8 + k + (1 if i % 2 else 0), 7 + (i % 2), z), (1.2, r, r), P[c])
        g.box((8 + 8, 7, z - 1), (8 + 11, 8, z + 2), P[c])
        g.box((10, 7, z + 1), (11, 8, z + 2), P["eye_white"])
    return g


def arch_bridge(L=34, wd=9):
    g = Grid(L + 4, wd + 4, 20)
    for x in range(L):
        u = (x - L / 2) / (L / 2)
        top = 2 + int(round(6 * (1 - u * u)))
        g.box((x + 2, 2, top - 1), (x + 3, 2 + wd, top), P["red_dark"])
        g.box((x + 2, 2, top), (x + 3, 2 + wd, top + 1), P["wood_light"] if x % 3 else P["wood"])
        for y in (2, 2 + wd - 1):
            g.box((x + 2, y, top + 1), (x + 3, y + 1, top + 2), P["red"])
            if x % 5 == 0:
                g.box((x + 2, y, top + 1), (x + 3, y + 1, top + 5), P["red"])
                g.box((x + 2, y, top + 5), (x + 3, y + 1, top + 6), P["gold"])
        g.box((x + 2, 3, 0), (x + 3, 1 + wd, top - 1), 0)
    return g


def bell_tower(rng):
    g = Grid(20, 20, 40)
    for x, y in ((3, 3), (14, 3), (3, 14), (14, 14)):
        g.box((x, y, 0), (x + 3, y + 3, 20), P["red"])
    g.box((2, 2, 0), (17, 17, 2), P["stone"])
    g.box((2, 2, 20), (17, 17, 22), P["red_dark"])
    roof_hip(g, -0, -0, 20, 20, 22, (P["teal"], P["teal_dark"]), rise=1.0, ridge=P["gold"], rows=1)
    g.cyl((9.5, 9.5), 4, 8, 17, P["gold_dark"], taper=0.8)
    g.cyl((9.5, 9.5), 1, 17, 22, P["black"])
    return g


def shrine(rng):
    g = Grid(24, 20, 30)
    g.box((2, 2, 0), (22, 18, 3), P["stone"])
    g.box((5, 5, 3), (19, 15, 14), P["red"])
    g.box((10, 5, 3), (14, 6, 11), P["wood_dark"])
    window(g, 1, 0, 5, 6, 6, 3, 4, "window")
    window(g, 1, 0, 5, 15, 6, 3, 4, "window")
    roof_hip(g, 2, 2, 22, 18, 14, (P["teal"], P["teal_dark"]), rise=1.0, ridge=P["gold"], rows=1)
    for x in (1, 21):  # fox guardians
        g.box((x, -0 + 0, 0), (x + 2, 2, 5), P["stone_dark"]) if False else None
    return g


def pagoda(W=56, tiers=5):
    pad = 22
    H = 14 + tiers * 21 + 52
    g = Grid(W + 2 * pad, W + 2 * pad, H)
    c = (W + 2 * pad) // 2
    # stepped plinth with stairs on +x (the avenue side)
    for k, (hw, z0, z1) in enumerate(((W // 2 + 16, 0, 3), (W // 2 + 11, 3, 6), (W // 2 + 7, 6, 9))):
        g.box((c - hw, c - hw, z0), (c + hw, c + hw, z1), P["stone"] if k % 2 == 0 else P["stone_dark"])
    for s in range(9):
        g.box((c + W // 2 + 7 - 0 + (8 - s) // 2 * 0 + s * 0, c - 8, s // 3 * 0), (c + W // 2 + 17 - s, c + 8, 3 * (3 - s // 3)), P["stone"]) if False else None
    for s in range(3):
        g.box((c + W // 2 + 7 + s * 3, c - 9, 0), (c + W // 2 + 10 + s * 3, c + 9, 9 - 3 * s), P["stone"])
    z = 9
    for t in range(tiers):
        w = W - 7 * t
        hw = w // 2
        hwall = 13
        # lacquer walls with pillars and glowing lattice windows
        g.box((c - hw, c - hw, z), (c + hw, c + hw, z + hwall), P["red"])
        g.box((c - hw - 1, c - hw - 1, z), (c + hw + 1, c + hw + 1, z + 2), P["red_dark"])
        for ax in (0, 1):
            for side in (0, 1):
                cc = (c - hw) if side == 0 else (c + hw)
                lo = c - hw
                n = 3 if w < 46 else 4
                step = (w - 8) // n
                for i in range(n):
                    a = lo + 4 + i * step + step // 2 - 2
                    window(g, ax, side, cc, a, z + 4, 4, 6 if t else 5, "window" if (t + i) % 3 else "window2")
                for pp in range(0, w + 1, max(step, 1)):
                    face_slab(g, ax, side, cc, lo + pp, lo + pp + 1, z, z + hwall, P["red_dark"])
        if t == 0:
            # a grand corridor straight through the ground floor, lit by hanging lanterns
            g.box((c - hw - 1, c - 6, z), (c + hw + 2, c + 6, z + 11), 0)
            g.box((c - hw - 1, c - 6, z), (c + hw + 2, c + 6, z + 1), P["wood_light"])
            g.box((c - hw + 1, c - 6, z + 1), (c + hw, c - 5, z + 11), P["red_dark"]) if False else None
            for xx in range(c - hw + 4, c + hw, 10):
                for yy in (c - 5, c + 4):
                    g.box((xx, yy, z + 7), (xx + 1, yy + 1, z + 10), P["wood_dark"])
                    g.box((xx - 1, yy - 1, z + 4), (xx + 2, yy + 2, z + 7), P["lantern_red"] if (xx // 10) % 2 else P["lantern_gold"])
            for yy in (c - 6, c + 5):   # pillars along the corridor
                for xx in range(c - hw + 2, c + hw, 12):
                    g.box((xx, yy, z + 1), (xx + 2, yy + 1, z + 11), P["red_light"])
            g.box((c - hw - 1, c - 7, z + 11), (c + hw + 2, c + 7, z + 12), P["gold_dark"])
            g.box((c + hw + 1, c - 7, z), (c + hw + 2, c - 6, z + 12), P["gold_dark"]); g.box((c + hw + 1, c + 6, z), (c + hw + 2, c + 7, z + 12), P["gold_dark"])
        # balcony rail
        bw = hw + 4
        g.box((c - bw, c - bw, z), (c + bw, c + bw, z + 1), P["wood_dark"])
        for i in range(-bw, bw + 1, 3):
            for (xx, yy) in ((c + i, c - bw), (c + i, c + bw - 1), (c - bw, c + i), (c + bw - 1, c + i)):
                g.box((xx, yy, z + 1), (xx + 1, yy + 1, z + 3), P["gold_dark"])
        g.box((c - bw, c - bw, z + 3), (c + bw, c - bw + 1, z + 4), P["gold_dark"])
        g.box((c - bw, c + bw - 1, z + 3), (c + bw, c + bw, z + 4), P["gold_dark"])
        g.box((c - bw, c - bw, z + 3), (c - bw + 1, c + bw, z + 4), P["gold_dark"])
        g.box((c + bw - 1, c - bw, z + 3), (c + bw, c + bw, z + 4), P["gold_dark"])
        # the roof: wide, tiled in two tones, upturned corners, gold ridge cap
        zr = z + hwall
        ov = hw + 9
        k = roof_hip(g, c - ov, c - ov, c + ov, c + ov, zr, (P["teal"], P["teal_dark"]), rise=2.0, ridge=P["gold"] if t == tiers - 1 else None, rows=1, upturn=True, kmax=(5 if t < tiers - 1 else None))
        g.box((c - ov + 1, c - ov + 1, zr - 1), (c + ov - 1, c + ov - 1, zr), P["red_dark"])
        # gold corner ornaments + bells
        for sx in (-1, 1):
            for sy in (-1, 1):
                g.ball((c + sx * (ov + 2), c + sy * (ov + 2), zr + 2), 1.6, P["gold"])
                g.box((c + sx * (ov + 2), c + sy * (ov + 2), zr - 4), (c + sx * (ov + 2) + 1, c + sy * (ov + 2) + 1, zr - 1), P["gold_dark"])
                g.ball((c + sx * (ov + 2), c + sy * (ov + 2), zr - 5), 1.4, P["gold"])
        z = zr + k
    # the spire
    g.box((c - 3, c - 3, z), (c + 3, c + 3, z + 4), P["red_dark"])
    g.cyl((c, c), 1.8, z, z + 46, P["gold_dark"])
    for i, zz in enumerate(range(z + 8, z + 38, 4)):
        g.cyl((c, c), 5.0 - i * 0.55, zz, zz + 1.5, P["gold"])
    g.ball((c, c, z + 40), 3.0, P["gold"])
    g.cyl((c, c), 1.0, z + 42, z + 52, P["gold"], taper=0.2)
    g.origin = (c, c)
    g.top = z + 52
    return g


def teahouse(rng):
    g = house(rng, 26, 18, 1, "teal")
    return g


def temple_hall(rng):
    """The main hall: a broad two-tier roof, glowing lattice front, stairs."""
    W, D = 46, 28
    pad = 12
    g = Grid(W + 2 * pad, D + 2 * pad, 56)
    x0, y0, x1, y1 = pad, pad, pad + W, pad + D
    g.box((x0 - 4, y0 - 4, 0), (x1 + 4, y1 + 4, 3), P["stone"])
    g.box((x0 - 2, y0 - 2, 3), (x1 + 2, y1 + 2, 5), P["stone_dark"])
    g.box((x0, y0, 5), (x1, y1, 18), P["red"])
    for i in range(6):
        window(g, 1, 0, y0, x0 + 3 + i * 7, 9, 4, 6, "window" if i % 2 else "window2")
    for xs in range(x0, x1 + 1, 7):
        face_slab(g, 1, 0, y0, xs, xs + 1, 5, 18, P["red_dark"])
    for s in range(3):
        g.box((x0 + W // 2 - 8, y0 - 2 - s * 2, 0), (x0 + W // 2 + 8, y0 - s * 2, 5 - s * 2 if 5 - s * 2 > 0 else 1), P["stone"])
    k = roof_hip(g, x0 - 8, y0 - 8, x1 + 8, y1 + 8, 18, (P["teal"], P["teal_dark"]), rise=1.0, ridge=P["gold"], rows=1)
    g.box((x0 + 6, y0 + 4, 18 + 5), (x1 - 6, y1 - 4, 18 + 14), P["red"]) if False else None
    g.origin = (pad, pad)
    return g


def lighthouse(h=74):
    R0, R1 = 9.0, 5.0
    pad = 6
    g = Grid(2 * 11 + 2 * pad, 2 * 11 + 2 * pad, h + 30)
    c = g.shape[0] / 2
    g.cyl((c, c), R0 + 4, 0, 4, P["stone"])
    for z in range(4, h):
        u = (z - 4) / (h - 4)
        g.cyl((c, c), R0 + (R1 - R0) * u, z, z + 1, P["red"] if (z // 9) % 2 == 0 else P["plaster"])
    for k, z in enumerate((14, 34, 54)):
        window(g, 1, 0, int(c - (R0 + (R1 - R0) * (z / h)) + 1), int(c) - 1, z, 3, 4, "window") if False else None
        g.box((int(c) + 3, int(c - (R0 + (R1 - R0) * (z / h))) - 0, z), (int(c) + 6, int(c - (R0 + (R1 - R0) * (z / h))) + 1, z + 4), P["window"])
    g.cyl((c, c), R1 + 4, h, h + 2, P["black"])
    g.cyl((c, c), R1 + 3.2, h + 2, h + 3, P["gold_dark"])
    g.cyl((c, c), R1 - 0.4, h + 2, h + 11, P["window2"])   # the lamp room: glows
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):
        g.box((int(c + (R1 - 0.2) * np.cos(a)), int(c + (R1 - 0.2) * np.sin(a)), h + 2), (int(c + (R1 - 0.2) * np.cos(a)) + 1, int(c + (R1 - 0.2) * np.sin(a)) + 1, h + 11), P["black"])
    g.cyl((c, c), R1 + 1.5, h + 11, h + 13, P["red_dark"])
    g.cyl((c, c), R1 + 0.5, h + 13, h + 17, P["red"], taper=0.2)
    g.ball((c, c, h + 18), 1.6, P["gold"])
    # a small keeper's house at the foot
    g.origin = (c, c)
    return g


def mini_pagoda():
    return pagoda(W=34, tiers=3)


def tori_gate_small():
    return torii(14, 13)


def dock(L=50, wd=10):
    g = Grid(L + 4, wd + 4, 16)
    g.box((2, 2, 8), (L + 2, wd + 2, 9), P["wood_light"])
    for x in range(2, L + 2, 4):
        g.box((x, 2, 0), (x + 2, 4, 8), P["wood_dark"]); g.box((x, wd, 0), (x + 2, wd + 2, 8), P["wood_dark"])
        g.box((x, 2, 9), (x + 1, 3, 12), P["wood"]); g.box((x, wd + 1, 9), (x + 1, wd + 2, 12), P["wood"])
    g.box((2, 2, 12), (L + 2, 3, 13), P["wood"]); g.box((2, wd + 1, 12), (L + 2, wd + 2, 13), P["wood"])
    g.box((L - 2, 4, 9), (L + 1, 6, 13), P["lantern_gold"])
    return g
