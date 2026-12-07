import sys, math, numpy as np, time
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import scene, world, bpy
st = scene.Studio(1080, 1350, 48)
wd = world.World(st); wd.build()
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
t = 14.0; cam = (110, -230, 120); tgt = (0, 0, 80)
s = world.sky_state(t); st.time_of_day(s["el"], s["az"], s["night"], cam); st.set_time(420); wd.pose(t); st.camera([(cam, tgt, 0.0)] * 3, 30)
st.render(S + "warm.png")
c = st.sc.cycles
def run(label, **kw):
    st.sc.cycles.samples = 1
    t1 = time.time(); st.render(S + "b3.png"); print("BENCH %-28s %.2fs" % (label, time.time() - t1), flush=True)
c.samples = 1
run("spp1 default")
st.sc.render.use_motion_blur = False; run("spp1 no motion blur")
c.use_denoising = False; run("spp1 no blur no denoise")
st.sc.render.image_settings.file_format = "JPEG"; run("spp1 jpeg")
st.sc.render.image_settings.file_format = "PNG"
c.use_denoising = True; st.sc.render.use_motion_blur = True
# same pose again (no changes between renders)
run("spp1 repeat")
wd.pose(14.033); run("spp1 after pose change")
st.camera([((115, -231, 121), tgt, 0.0)] * 3, 30); run("spp1 after camera change")
