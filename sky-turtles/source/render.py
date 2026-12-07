"""Frame renderer.
  blender -b --factory-startup --python render.py -- stills 1.5,12,30 [--width 540 --samples 24 --tag x]
  blender -b --factory-startup --python render.py -- frames 0 1350 [--width 1080 --samples 20 --step 1 --dir out/frames]
Frames that already exist are skipped, so an interrupted render resumes.
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import scene  # noqa: E402
import world  # noqa: E402
import path as PA  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def opts(a):
    o = dict(width=1080, samples=20, step=1, dir=None, tag="s", out=None)
    rest = []
    i = 0
    while i < len(a):
        if a[i].startswith("--"):
            k = a[i][2:]
            o[k] = type(o[k])(a[i + 1]) if o[k] is not None else a[i + 1]
            i += 2
        else:
            rest.append(a[i])
            i += 1
    return o, rest


def exposure_at(t):
    return world.exposure(t)


def setup(o):
    st = scene.Studio(o["width"], int(round(o["width"] * 1.25)), o["samples"])
    wd = world.World(st)
    wd.build()
    # object motion blur is costly and unneeded (only the camera moves fast): keep it for the camera alone
    for ob in bpy.data.objects:
        if ob.type != "CAMERA":
            ob.cycles.use_motion_blur = False
            ob.cycles.use_deform_motion = False
    rig = PA.Rig(PA.route())
    return st, wd, rig


def shot(st, wd, rig, t, frame, path):
    sk = world.sky_state(t)
    cams, lens = rig.cams(t)
    st.time_of_day(sk["el"], sk["az"], sk["night"], cams[1][0], exposure=exposure_at(t), haze=0.0)
    st.set_time(frame)
    wd.pose(t)
    st.camera(cams, lens)
    st.render(path)


def key_camera(st, rig, f0, f1):
    """Keyframe the camera on every frame so Cycles can blur the camera move itself (animation mode)."""
    cam = st.cam
    cam.animation_data_clear()
    last = None
    for f in range(max(f0 - 2, 0), f1 + 3):
        p, l, r, lens = rig.at(min(f / 30.0, world.DUR))
        fw = np.asarray(l) - p
        fw /= np.linalg.norm(fw)
        rt = np.cross(fw, (0, 0, 1))
        rt /= np.linalg.norm(rt)
        u = np.cross(rt, fw)
        rt, u = rt * math.cos(r) + u * math.sin(r), u * math.cos(r) - rt * math.sin(r)
        m = Matrix(np.stack([rt, u, -fw], 1).tolist())
        e = m.to_euler("XYZ", last) if last is not None else m.to_euler("XYZ")
        last = e
        cam.location = tuple(p)
        cam.rotation_euler = e
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    mode, a = a[0], a[1:]
    o, rest = opts(a)
    st, wd, rig = setup(o)
    if mode == "stills":
        d = o["dir"] or os.path.join(HERE, "out", "stills")
        os.makedirs(d, exist_ok=True)
        for t in [float(x) for x in rest[0].split(",")]:
            p = os.path.join(d, "%s_%05.2f.png" % (o["tag"], t))
            t1 = time.time()
            shot(st, wd, rig, t, int(round(t * 30)), p)
            print("still", p, "%.1fs" % (time.time() - t1), flush=True)
        return
    d = o["dir"] or os.path.join(HERE, "out", "frames")
    os.makedirs(d, exist_ok=True)
    a0, a1 = int(rest[0]), int(rest[1])
    todo = [i for i in range(a0, a1) if not os.path.exists(os.path.join(d, "f%04d.png" % i))]
    if not todo:
        print("nothing to do")
        return
    # contiguous runs keep Cycles' scene resident between frames
    runs, cur = [], [todo[0]]
    for i in todo[1:]:
        if i == cur[-1] + 1:
            cur.append(i)
        else:
            runs.append(cur)
            cur = [i]
    runs.append(cur)
    sc = st.sc
    state = {"n": 0, "t0": time.time()}

    def handler(scn, dg=None):
        f = scn.frame_current
        t = f / 30.0
        sk = world.sky_state(t)
        st.time_of_day(sk["el"], sk["az"], sk["night"], rig.at(t)[0], exposure=exposure_at(t), haze=0.0)
        st.set_time(f)
        wd.pose(t)

    bpy.app.handlers.frame_change_pre.append(handler)
    sc.render.use_overwrite = False
    sc.render.image_settings.file_format = "PNG"
    for run in runs:
        key_camera(st, rig, run[0], run[-1])
        sc.frame_start, sc.frame_end = run[0], run[-1]
        sc.render.filepath = os.path.join(d, "f")
        sc.render.use_file_extension = True
        sc.render.image_settings.color_mode = "RGB"
        bpy.ops.render.render(animation=True)
        print("run", run[0], run[-1], "done  avg %.1fs/frame" % ((time.time() - state["t0"]) / max(sum(len(x) for x in runs[:runs.index(run) + 1]), 1)), flush=True)


main()
