"""Distance from the camera to every animated turtle limb (flippers, head, tail), per frame.
   blender -b --factory-startup --python limbcheck.py"""
import sys, os, math
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import numpy as np
import world as W, vox
from world import xf

d = np.load("./out/path.npz")
pos, tt = d["pos"], d["t"]
parts = {}
for sp in W.TURTLES:
    n = sp["asset"]
    for k in ("head", "fl", "fr", "rl", "rr", "tail"):
        p = os.path.join(W.ASSETS, "%s_%s.npz" % (n, k))
        if os.path.exists(p):
            P = vox.load(p)["P"].reshape(-1, 3)
            parts[(sp["name"], k)] = P[::6].astype(float)


def mats(sp, t):
    M = W.turtle_matrix(sp, t)
    S, A, B = sp["S"], sp["A"], sp["B"]
    w = W.TAU * (W.DUR / sp["T"]) / W.DUR
    ph = sp["phase"]
    fl = sp["amp"] * math.sin(w * t + ph)
    sweep = 0.10 * math.sin(w * t + ph - 1.2)
    hp = 0.07 * math.sin(w * t * 0.5 + ph + 1.0)
    hy = 0.14 * math.sin(w * t * 0.5 + ph * 0.5)
    return {
        "head": M @ xf((A - 10 * S, 0, -18 * S), (0, hp, hy)),
        "fl": M @ xf((A * 0.5, B * 0.80, -28 * S), (-fl, -0.18, sweep)),
        "fr": M @ xf((A * 0.5, -B * 0.80, -28 * S), (fl, -0.18, -sweep)),
        "rl": M @ xf((-A * 0.55, B * 0.62, -32 * S), (-fl * 0.7, 0, 0.5 - sweep)),
        "rr": M @ xf((-A * 0.55, -B * 0.62, -32 * S), (fl * 0.7, 0, -0.5 + sweep)),
        "tail": M @ xf((-A + 8, 0, -26 * S), (0, 0.06 * math.sin(w * t * 1.5 + ph), 0.35 * math.sin(w * t * 0.75 + ph))),
    }


def limb_dist(p, t):
    best = (1e9, None)
    for sp in W.TURTLES:
        if np.linalg.norm(np.array(W.turtle_matrix(sp, t).translation) - p) > 450:
            continue
        mm = mats(sp, t)
        for k, M in mm.items():
            P = parts.get((sp["name"], k))
            if P is None:
                continue
            Mn = np.array(M)
            Q = P @ Mn[:3, :3].T + Mn[:3, 3]
            dd = np.linalg.norm(Q - p, axis=1).min()
            if dd < best[0]:
                best = (dd, "%s.%s" % (sp["name"], k))
    return best


if __name__ == "__main__":
    bad = []
    for f in range(0, 1350, 2):
        dd, who = limb_dist(pos[f], tt[f])
        if dd < 14:
            bad.append((f, round(f / 30, 2), round(dd, 1), who))
    print("limb near-misses (<14 units, sampled every 2 frames):", len(bad))
    for b in bad:
        print(b)
