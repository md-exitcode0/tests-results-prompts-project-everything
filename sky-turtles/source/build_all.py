"""Build and cache every mesh: uv run --with numpy python build_all.py [only-names]"""
import os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import vox, turtle, town, falls, minis, clouds, creatures, arch
from pal import P
OUT = os.environ.get("SKY_ASSETS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "assets")
os.makedirs(OUT, exist_ok=True)
want = set(sys.argv[1:])
t0 = time.time()
def save(name, a):
    vox.save(a, os.path.join(OUT, name + ".npz")); print("%-18s %9d quads  %.0fs" % (name, len(a["P"]), time.time() - t0), flush=True)

def parts(name, A, B, S, seed, big=False):
    h, hp = turtle.head_part(S, seed); save(name + "_head", h.mesh(P, origin=hp))
    L, ch = (190 * S / 1.3, 64 * S / 1.3) if False else (150 * S, 52 * S)
    f, fp = turtle.flipper_part(S, L, ch, seed + 1); a = f.mesh(P, origin=fp); save(name + "_fl", a); save(name + "_fr", vox.mirror_y(a))
    f, fp = turtle.flipper_part(S, L * 0.5, ch * 0.6, seed + 2, False); a = f.mesh(P, origin=fp); save(name + "_rl", a); save(name + "_rr", vox.mirror_y(a))
    tl, tp = turtle.tail_part(S, 110 * S, int(70 * S + 20), seed + 3); save(name + "_tail", tl.mesh(P, origin=tp))

def body(name, sh):
    from scipy import ndimage
    org = (sh.ox, sh.oy, sh.oz)
    occ = sh.g.m[::2, ::2, ::2] > 0
    np.save(os.path.join(OUT, name + "_dist.npy"), np.minimum(ndimage.distance_transform_edt(~occ) * 2.0, 60).astype(np.float16))
    np.save(os.path.join(OUT, name + "_org.npy"), np.array(org, float))
    save(name, sh.g.mesh(P, origin=org, exclude=town.WATER_STILL + town.WATER_FALL))
    save(name + "_water", sh.g.mesh(P, origin=org, only=town.WATER_STILL))
    save(name + "_falls", sh.g.mesh(P, origin=org, only=town.WATER_FALL))

if not want or "mother" in want:
    sh = turtle.Shell(190, 165, 62, 175, seed=3)
    sh.vines(150, np.random.default_rng(2))
    tw = town.Town(sh, seed=4); tw.run()
    body("mother", sh)
    cz = [[p[0], p[1], float(tw.top_h[tw.ix(*p)])] for p in tw.cascade]
    np.save(os.path.join(OUT, "mother_cascade.npy"), np.array(cz))
    np.save(os.path.join(OUT, "mother_meta.npy"), np.array([sh.ox, sh.oy, sh.oz, tw.lip[0], tw.lip[1]]))
    parts("mother", 190, 165, 1.3, 11)
    lf = falls.long_fall(9, 330); save("longfall", lf.mesh(P, origin=(lf.origin[0], lf.origin[1], lf.shape[2] - 11)))
for i, k in enumerate(minis.KINDS):
    if want and k not in want: continue
    sh, p = minis.make(k, 20 + i)
    body(k, sh)
    parts(k, p["A"], p["B"], p["S"], 40 + i)
    np.save(os.path.join(OUT, k + "_meta.npy"), np.array([sh.ox, sh.oy, sh.oz]))
if not want or "sky" in want:
    rng = np.random.default_rng(9)
    for i, R in enumerate((14, 20, 26, 34, 44, 56)):
        for v in range(2):
            g = clouds.cloud(rng, R)
            save("cloud_%d_%d" % (i, v), g.mesh(P, seed=i * 7 + v, origin=(g.shape[0] / 2, g.shape[1] / 2, 0)))
    g = clouds.mountain(rng, 110, 120)
    save("mountain", g.mesh(P, origin=(g.shape[0] / 2, g.shape[1] / 2, 0)))
    for i in range(3):
        g = clouds.floating_rock(rng, 30 + 12 * i)
        save("float_%d" % i, g.mesh(P, seed=i, origin=(g.shape[0] / 2, g.shape[1] / 2, g.shape[2] / 2)))
    c, cp = creatures.crane_body(); save("crane_body", c.mesh(P, origin=cp))
    w, wp = creatures.crane_wing(); a = w.mesh(P, origin=wp); save("crane_wl", a); save("crane_wr", vox.mirror_y(a))
    save("lantern", creatures.lantern().mesh(P, origin=(2.5, 2.5, 0)))
    for i in range(3):
        j, jp = creatures.jelly(np.random.default_rng(30 + i)); save("jelly_%d" % i, j.mesh(P, origin=jp))
    a, ap = creatures.airship(); save("airship", a.mesh(P, origin=ap))
    for k, (g, pv) in creatures.dragon_parts(np.random.default_rng(5)).items():
        save("dragon_" + k, g.mesh(P, origin=pv))
print("done %.0fs" % (time.time() - t0))
