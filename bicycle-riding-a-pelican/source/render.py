"""Render the film.

  blender -b --factory-startup --python render.py -- stills 0.5,3,5 --width 540 --samples 24
  blender -b --factory-startup --python render.py -- frames 0 810
"""
import argparse
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import timeline as TL  # noqa: E402
from film import Film  # noqa: E402
from ocean import Ocean  # noqa: E402
from studio import Mesh, RigMeshes, Studio  # noqa: E402


class Renderer:
    def __init__(self, width, samples):
        self.studio = Studio(width, width * 5 // 4, samples)
        self.ocean = Ocean()
        self.film = Film(self.ocean)
        n = len(self.ocean.x)
        zero = np.zeros(n, np.float32)
        self.sea = Mesh("sea", self.ocean.faces, n, self.studio.mats.get("water"),
                        {"wco": ("FLOAT_VECTOR", np.zeros((n, 3))), "foam": ("FLOAT", zero), "crest": ("FLOAT", zero)})
        self.studio.water.objects.link(self.sea.ob)
        self.rigs = [RigMeshes(r, self.studio.mats, "rig%d" % i, getattr(r, "extra", None)) for i, r in enumerate(self.film.rigs)]
        for rm in self.rigs:
            for mesh, _ in rm.groups:
                self.studio.cast.objects.link(mesh.ob)

    def frame(self, t, path):
        shot = TL.shot_at(t)[0]
        h = 0.25 / TL.FPS
        film = self.film
        states = [film.state(shot, t + d) for d in (-h, 0.0, h)]
        geo = [film.geometry(shot, t + d, s) for d, s in zip((-h, 0.0, h), states)]
        st = states[1]
        for rm, rig in zip(self.rigs, film.rigs):
            rm.set(geo[0], geo[1], geo[2], h / 1.0)
            if hasattr(rig, "live"):
                for mesh, names in rm.groups:
                    for key, per_part in rig.live(shot, t).items():
                        if key in mesh.me.attributes:
                            mesh.put(key, np.concatenate([per_part[n] for n, _ in names]))
        sea = st["sea"]
        P, V, wco, foam, crest = self.ocean.evaluate(t, sea["scroll"], sea["speed"], sea.get("chop", 1.0), sea.get("foam"))
        self.sea.put("wco", wco)
        self.sea.put("foam", foam)
        self.sea.put("crest", crest)
        self.sea.set(P, V)
        cams = [film.state(shot, t + d)["cam"] for d in (-1.0 / TL.FPS, 0.0, 1.0 / TL.FPS)]
        self.studio.light(**st["light"])
        self.studio.camera(cams, st["lens"], st["focus"], st["fstop"])
        self.studio.render(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["stills", "frames"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    rd = Renderer(a.width, a.samples)
    if a.mode == "stills":
        out = a.out or os.path.join(HERE, "out", "stills")
        os.makedirs(out, exist_ok=True)
        for s in a.args[0].split(","):
            t0 = time.time()
            path = os.path.join(out, "t%06.2f.png" % float(s))
            rd.frame(float(s), path)
            print("STILL", path, "%.1fs" % (time.time() - t0), flush=True)
        return
    out = a.out or os.path.join(HERE, "out", "frames")
    os.makedirs(out, exist_ok=True)
    first, last = int(a.args[0]), int(a.args[1])
    t0, done = time.time(), 0
    for i in range(first, last):
        path = os.path.join(out, "f%04d.png" % i)
        if os.path.exists(path):
            continue
        rd.frame(i / TL.FPS, path + ".tmp.png")
        os.replace(path + ".tmp.png", path)
        done += 1
        if done % 15 == 1:
            print("FRAME %d/%d  %.2fs/frame" % (i, last, (time.time() - t0) / done), flush=True)
    print("DONE %d frames in %.0fs" % (done, time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
