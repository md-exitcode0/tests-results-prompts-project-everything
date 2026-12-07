import sys, time, numpy as np
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import vox, turtle
from pal import P
t = time.time()
sh = turtle.Shell(190, 165, 62, 170, seed=3)
sh.vines(150, np.random.default_rng(2))
print("shell", sh.g.count(), time.time() - t)
a = sh.g.mesh(P, origin=(sh.ox, sh.oy, sh.oz)); print("shell quads", len(a["P"]), time.time() - t)
vox.save(a, "out/t_shell.npz")
h, hp = turtle.head_part(1.0); ah = h.mesh(P, origin=hp); vox.save(ah, "out/t_head.npz"); print("head", len(ah["P"]), hp)
f, fp = turtle.flipper_part(1.0, 150, 52, 4); af = f.mesh(P, origin=fp); vox.save(af, "out/t_flip.npz"); print("flip", len(af["P"]), fp)
f, fp = turtle.flipper_part(1.0, 75, 30, 5, False); af = f.mesh(P, origin=fp); vox.save(af, "out/t_flipr.npz"); print("flipr", len(af["P"]), fp)
tl, tp = turtle.tail_part(1.0, 120, 90, 6); at = tl.mesh(P, origin=tp); vox.save(at, "out/t_tail.npz"); print("tail", len(at["P"]), tp)
print("total", time.time() - t)
