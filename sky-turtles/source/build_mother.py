import sys, time, numpy as np
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import vox, turtle, town, falls
from pal import P
t = time.time()
sh = turtle.Shell(190, 165, 62, 175, seed=3)
sh.vines(150, np.random.default_rng(2))
tw = town.Town(sh, seed=4)
tw.run()
print("town", tw.n_houses, "houses", tw.n_nature, "plants", sh.g.count(), "voxels", time.time() - t, "lip", tw.lip, "cascade", len(tw.cascade))
org = (sh.ox, sh.oy, sh.oz)
a = sh.g.mesh(P, origin=org, exclude=town.WATER_STILL + town.WATER_FALL); vox.save(a, "out/mother.npz"); print("quads", len(a["P"]))
w = sh.g.mesh(P, origin=org, only=town.WATER_STILL); vox.save(w, "out/mother_water.npz"); print("water", len(w["P"]))
f = sh.g.mesh(P, origin=org, only=town.WATER_FALL); vox.save(f, "out/mother_falls.npz"); print("falls", len(f["P"]))
lf = falls.long_fall(9, 330); vox.save(lf.mesh(P, origin=(lf.origin[0], lf.origin[1], lf.shape[2] - 11)), "out/longfall.npz")
