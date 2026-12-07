import sys, math, numpy as np, time
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import scene, world, bpy
st = scene.Studio(1080, 1350, 48)
wd = world.World(st); wd.build()
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
for k, (t, cam, tgt) in enumerate((( 14.0, (110, -230, 120), (0, 0, 80)), (14.04, (112, -232, 122), (0, 0, 80)), (30.0, (-300, -520, 90), (0, 0, 70)))):
    s = world.sky_state(t)
    st.time_of_day(s["el"], s["az"], s["night"], cam)
    st.set_time(int(t * 30)); wd.pose(t); st.camera([(cam, tgt, 0.0)] * 3, 30)
    t1 = time.time(); st.render(S + "bw%d.png" % k); print("FRAME", k, "%.2fs" % (time.time() - t1), flush=True)
