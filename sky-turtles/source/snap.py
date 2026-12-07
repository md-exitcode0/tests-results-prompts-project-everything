"""Quick stills from arbitrary cameras:  blender -b --factory-startup --python snap.py -- T WIDTH SPP name:px,py,pz:tx,ty,tz:lens ..."""
import sys, os
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import scene, world
a = sys.argv[sys.argv.index("--") + 1:]
t, width, spp = float(a[0]), int(a[1]), int(a[2])
st = scene.Studio(width, int(width * 1.25), spp)
wd = world.World(st); wd.build()
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
sk = world.sky_state(t)
for spec in a[3:]:
    f = spec.split(":")
    name, p, q, lens = f[:4]
    if len(f) > 4:
        t = float(f[4]); sk = world.sky_state(t)
    p = tuple(float(v) for v in p.split(",")); q = tuple(float(v) for v in q.split(","))
    st.time_of_day(sk["el"], sk["az"], sk["night"], p, exposure=world.exposure(t))
    st.set_time(int(t * 30)); wd.pose(t); st.camera([(p, q, 0.0)] * 3, float(lens))
    st.render(S + name + ".png"); print("saved", name, flush=True)
