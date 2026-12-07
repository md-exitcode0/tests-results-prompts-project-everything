import sys, os
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import numpy as np, math
import world as W, path as PA
wps = PA.route()
rig = PA.Rig(wps)
bad = PA.check(rig)
d = rig.d
tt = np.arange(0, W.DUR, 1 / 30)
sat = {}
for sp in W.TURTLES:
    sat[sp["name"]] = np.array([np.array(W.turtle_matrix(sp, t).translation) for t in tt])
fl = np.array([[np.array(W.bird_state(k, 0, t)[0]) for t in tt] for k in range(3)])
sh = np.array([[np.array(W.ship_state(k, t)[0]) for t in tt] for k in range(2)])
dr = np.array([np.array(W.dragon_frame(0, t)[0]) for t in tt])
i30 = (tt * PA.RATE).astype(int)
os.makedirs("./out", exist_ok=True)
np.savez("./out/path.npz", t=tt, pos=d["pos"][i30], look=d["look"][i30], roll=d["roll"][i30], lens=d["lens"][i30],
         speed=d["speed"][i30], wp=np.array([[w.t] + list(PA.to_world(w.anchor, w.pos, w.t)) for w in wps]),
         names=np.array(list(sat)), sat=np.array([sat[k] for k in sat]), flocks=fl, ships=sh, dragon=dr)
print("waypoints", len(wps), "bad", len(bad))
for b in bad[:40]: print(b)
import layout
cl = layout.cloud_layout(5)
hits = []
for ti in range(0, 1350, 3):
    t = ti / 30.0; p = d["pos"][i30[ti]]
    for nm, cp, rot, sc, R in cl:
        hw, h = 1.6 * R * sc, 1.4 * R * sc
        q = ((p[0] - cp[0]) / hw) ** 2 + ((p[1] - cp[1]) / hw) ** 2 + ((p[2] - cp[2] - 0.45 * h) / (0.6 * h)) ** 2
        if q < 1.0: hits.append((round(t, 2), nm, tuple(np.round(p).astype(int)), tuple(np.round(cp).astype(int)), sc))
print("cloud hits", len(hits))
for h in hits[:20]: print(h)
sp = d["speed"][i30]
print("speed mean %.0f max %.0f" % (sp.mean(), sp.max()))
for t0 in range(0, 45, 3):
    s = sp[t0 * 30:(t0 + 3) * 30]; print("%2d-%2d s  speed %.0f..%.0f" % (t0, t0 + 3, s.min(), s.max()), "roll range %.0f..%.0f" % (d["roll"][i30][t0*30:(t0+3)*30].min(), d["roll"][i30][t0*30:(t0+3)*30].max()))
