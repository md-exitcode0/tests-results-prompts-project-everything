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
for den, passes, spp in (("OPTIX", "RGB", 16), ("OPTIX", "RGB_ALBEDO_NORMAL", 16), ("OPTIX", "RGB_ALBEDO_NORMAL", 32), ("OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", 16)):
    c.denoiser = den; c.denoising_input_passes = passes; c.samples = spp; c.adaptive_threshold = 0.02
    t1 = time.time(); st.render(S + "b4_%s_%s_%d.png" % (den[:4], passes[:4], spp)); print("BENCH %s %s spp %d  %.2fs" % (den, passes, spp, time.time() - t1), flush=True)
