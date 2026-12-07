import sys, math, numpy as np, time
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import scene, world, bpy
st = scene.Studio(1080, 1350, 48)
wd = world.World(st); wd.build()
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
t = 14.0; cam = (110, -230, 120); tgt = (0, 0, 80)
s = world.sky_state(t); st.time_of_day(s["el"], s["az"], s["night"], cam); st.set_time(420); wd.pose(t); st.camera([(cam, tgt, 0.0)] * 3, 30)
st.render(S + "warm.png")
for (w, h, spp, thr) in ((1080, 1350, 48, 0.02), (1080, 1350, 16, 0.02), (1080, 1350, 6, 0.02), (864, 1080, 24, 0.02), (1080, 1350, 24, 0.05)):
    st.sc.render.resolution_x, st.sc.render.resolution_y = w, h
    st.sc.cycles.samples = spp; st.sc.cycles.adaptive_threshold = thr
    t1 = time.time(); st.render(S + "b2_%d_%d.png" % (w, spp)); print("BENCH %dx%d spp %d thr %.2f  %.2fs" % (w, h, spp, thr, time.time() - t1), flush=True)
