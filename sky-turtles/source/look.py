import sys, math, numpy as np, time
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import scene, world, bpy
st = scene.Studio(540, 675, 24)
wd = world.World(st); wd.build()
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
t = float(sys.argv[sys.argv.index("--") + 1]); cam = (-300, -520, 90); tgt = (0, 0, 70)
variants = {
 "a": dict(vt="AgX", look="None", air=1.0, aer=1.2, alt=3000, sun=1.0, sky=1.0),
 "b": dict(vt="AgX", look="AgX - Punchy", air=1.4, aer=2.2, alt=500, sun=0.8, sky=0.8),
 "c": dict(vt="Khronos PBR Neutral", look="None", air=1.4, aer=2.4, alt=400, sun=0.8, sky=0.8),
 "d": dict(vt="AgX", look="AgX - High Contrast", air=1.6, aer=3.0, alt=200, sun=0.7, sky=0.7),
}
for k, v in variants.items():
    st.sc.view_settings.view_transform = v["vt"]
    try: st.sc.view_settings.look = v["look"]
    except Exception as e: print("look fail", e)
    st.sky.air_density, st.sky.aerosol_density, st.sky.altitude = v["air"], v["aer"], v["alt"]
    s = world.sky_state(t)
    st.time_of_day(s["el"], s["az"], s["night"], cam, exposure=0.0, sun_gain=v["sun"])
    st.bg.inputs["Strength"].default_value = v["sky"]
    st.set_time(int(t * 30)); wd.pose(t); st.camera([(cam, tgt, 0.0)] * 3, 30)
    st.render(S + "look_%s.png" % k)
print("sky", world.sky_state(t))
