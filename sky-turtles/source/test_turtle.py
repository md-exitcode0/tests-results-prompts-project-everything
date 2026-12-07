import sys, time, numpy as np, math
sys.path.insert(0, "."); sys.dont_write_bytecode = True
import vox, scene, bpy
from mathutils import Matrix
st = scene.Studio(540, 675, 32)
def mk(name, path, mirror=False):
    a = vox.load(path)
    if mirror:
        P = a["P"].copy(); P[..., 1] *= -1; a = dict(a, P=P[:, ::-1])
    me = scene.mesh_from_asset(name, a); me.materials.append(st.vox); return me
def put(me, loc, rot=(0, 0, 0), scale=(1, 1, 1)):
    ob = bpy.data.objects.new(me.name, me); st.sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler = rot; ob.scale = scale; return ob
A, B = 190, 165
put(mk("shell", "out/t_shell.npz"), (0, 0, 0))
put(mk("head", "out/t_head.npz"), (A - 10, 0, -18))
fl, fr = mk("fl", "out/t_flip.npz"), mk("fr", "out/t_flip.npz", True)
put(fl, (A * 0.5, B * 0.78, -28), (0.0, 0.2, 0.0)); put(fr, (A * 0.5, -B * 0.78, -28), (0.0, -0.2, 0.0))
rl, rr = mk("rl", "out/t_flipr.npz"), mk("rr", "out/t_flipr.npz", True)
put(rl, (-A * 0.55, B * 0.62, -32), (0, 0, 0.5)); put(rr, (-A * 0.55, -B * 0.62, -32), (0, 0, -0.5))
put(mk("tail", "out/t_tail.npz"), (-A + 8, 0, -26))
def shot(path, pos, tgt, el, night, az=-60):
    st.time_of_day(el, az, night, pos, exposure=0.0)
    st.camera([(pos, tgt, 0.0)] * 3, 28)
    st.render(path)
S = "/tmp/claude-1000/s/603875874851/scratchpad/"
shot(S + "tt1.png", (520, -520, 190), (0, 0, -20), 28, 0.0)
shot(S + "tt2.png", (120, -380, -150), (0, 0, -30), 4, 0.5, -100)
