"""Render a saved asset: blender -b --python test_view.py -- asset.npz out.png cx cy cz  px py pz  elevation"""
import sys, numpy as np
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import vox, scene, bpy
a = sys.argv[sys.argv.index("--") + 1:]
asset, out = a[0], a[1]
v = [float(x) for x in a[2:8]]
el = float(a[8]) if len(a) > 8 else 30
night = float(a[9]) if len(a) > 9 else 0.0
w = int(a[10]) if len(a) > 10 else 1080
st = scene.Studio(w, int(w * 0.5), 40)
for part in asset.split(","):
    path, _, mat = part.partition(":")
    me = scene.mesh_from_asset("x" + mat, vox.load(path)); me.materials.append({"": st.vox, "water": st.water, "falls": st.falls}[mat])
    ob = bpy.data.objects.new("x" + mat, me); st.sc.collection.objects.link(ob)
st.set_time(12)
st.time_of_day(el, -60, night, (0, 0, 0))
st.camera([((v[3], v[4], v[5]), (v[0], v[1], v[2]), 0.0)] * 3, 32)
st.render(out)
