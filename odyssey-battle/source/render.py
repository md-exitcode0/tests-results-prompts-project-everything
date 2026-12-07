"""Render the film.

  blender -b --factory-startup --python render.py -- stills 7.5,10,13.5 sheet.png
  blender -b --factory-startup --python render.py -- frames 0 600 out/part00.mp4
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np

import gfx
import scenes

FPS = 30
FFMPEG = os.path.expanduser("~/.local/bin/ffmpeg")


def engine(w, h):
    e = gfx.Engine(w, h)
    tdir = os.path.join(HERE, "out", "titles")
    if os.path.isdir(tdir):
        for n in sorted(os.listdir(tdir)):
            if n.endswith(".png"):
                e.load_text(n[:-4], os.path.join(tdir, n))
    return e


def make_renderer(e):
    try:
        import vase
    except ImportError:
        return lambda t: e.render(scenes.film(t))
    v = vase.Vase(e)

    def go(t):
        if t < scenes.INTRO_END or t >= scenes.OUTRO_START:
            return v.render(t)
        return e.render(scenes.film(t))
    return go


def save_png(path, rgba):
    h, w = rgba.shape[:2]
    subprocess.run([FFMPEG, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "%dx%d" % (w, h), "-i", "-",
                    "-frames:v", "1", path], input=np.ascontiguousarray(rgba).tobytes(), check=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    mode = args[0]
    if mode == "stills":
        times = [float(x) for x in args[1].split(",")]
        out = args[2]
        cols = int(args[3]) if len(args) > 3 else 3
        full = cols == 1 and len(times) == 1
        e = engine(1920, 1080)
        go = make_renderer(e)
        tiles = []
        for t in times:
            t0 = time.time()
            img = go(t)
            print("t=%.2f %.2fs" % (t, time.time() - t0), flush=True)
            if not full:
                k = 3
                img = img[:1080 // k * k, :1920 // k * k].reshape(1080 // k, k, 1920 // k, k, 4).mean((1, 3)).astype(np.uint8)
                img = np.pad(img, ((3, 3), (3, 3), (0, 0)), constant_values=128)
            tiles.append(img)
        if full:
            save_png(out, tiles[0])
            return
        while len(tiles) % cols:
            tiles.append(np.zeros_like(tiles[0]))
        sheet = np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])
        save_png(out, sheet)
    else:
        a, b, out = int(args[1]), int(args[2]), args[3]
        e = engine(1920, 1080)
        go = make_renderer(e)
        proc = subprocess.Popen([FFMPEG, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "1920x1080", "-r", str(FPS), "-i", "-",
                                 "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "16M", "-bufsize", "32M", "-pix_fmt", "yuv420p",
                                 "-profile:v", "high", "-g", "60", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out],
                                stdin=subprocess.PIPE)
        t0 = time.time()
        for i in range(a, b):
            proc.stdin.write(go(i / FPS).tobytes())
            if (i - a) % 60 == 59:
                print("frame %d  %.2f s/frame" % (i + 1, (time.time() - t0) / (i - a + 1)), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("ffmpeg failed")
        print("wrote", out, "in %.0f s" % (time.time() - t0))


main()
