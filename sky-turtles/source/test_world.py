import sys, math, numpy as np
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import scene, world, time, bpy
w0, h0 = 540, 675
st = scene.Studio(w0, h0, 24)
t0 = time.time()
wd = world.World(st); wd.build()
print("built", time.time() - t0, "objects", len(bpy.data.objects))
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
def shot(path, t, cam, tgt, lens=28):
    s = world.sky_state(t)
    st.time_of_day(s["el"], s["az"], s["night"], cam, exposure=0.0)
    st.set_time(int(t * 30))
    wd.pose(t)
    st.camera([(cam, tgt, 0.0)] * 3, lens)
    t1 = time.time(); st.render(path); print(path, time.time() - t1, "el %.1f night %.2f" % (s["el"], s["night"]), flush=True)
shot(S + "wd1.png", 12.0, (900, -900, 380), (0, 0, 20), 26)
shot(S + "wd2.png", 24.0, (-250, -700, 60), (0, 0, 60), 30)
shot(S + "wd3.png", 36.0, (500, -300, 120), (-50, 0, 80), 26)
