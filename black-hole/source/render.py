"""Render the film inside Blender.

  blender -b --factory-startup --python render.py -- stills 0 3 6 --width 960
  blender -b --factory-startup --python render.py -- video --fps 30
"""

import argparse
import os
import pickle
import subprocess
import sys
import time

import numpy as np

import bpy  # noqa: F401  (must run inside Blender)
import gpu
from gpu_extras.batch import batch_for_shader

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim  # noqa: E402

DURATION = 15.0
R_IN, R_OUT = 2.65, 11.5


# ------------------------------------------------------------ timeline
def curve(keys, t):
    """Monotone cubic through (time, value) keys, so nothing overshoots."""
    x = np.array([k[0] for k in keys], float)
    y = np.array([k[1] for k in keys], float)
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    t = float(np.clip(t, x[0], x[-1]))
    i = min(max(np.searchsorted(x, t, side="right") - 1, 0), len(x) - 2)
    u = (t - x[i]) / h[i]
    u2, u3 = u * u, u * u * u
    return float((2 * u3 - 3 * u2 + 1) * y[i] + (u3 - 2 * u2 + u) * h[i] * m[i]
                 + (-2 * u3 + 3 * u2) * y[i + 1] + (u3 - u2) * h[i] * m[i + 1])


SIM_TIME = [(0, -40), (2.4, -24), (4.2, -13), (5.8, -4), (7.2, 8), (8.8, 29), (10.4, 56), (12.0, 90), (15, 150)]
#            time  azimuth elev  dist  fov  target(x, y, z)    roll
CAMERA = [
    (0.0,   -4.0,   6.5, 24.5, 62, (1.2, -0.2, 0.0),  -7.0),
    (2.8,    3.0,  15.0, 22.0, 58, (0.1, -0.4, 0.0),  -6.0),
    (4.5,    7.0,  23.0, 21.0, 58, (-1.0, -0.6, 0.0), -5.0),
    (6.2,   12.0,  22.0, 21.5, 59, (-1.0, -0.6, 0.0), -3.0),
    (8.4,   22.0,  33.0, 26.5, 60, (-0.5, -0.8, 0.0),  2.0),
    (10.2,  36.0,  22.0, 25.0, 59, (0.0, -0.3, 0.0),   6.0),
    (11.6,  48.0,  13.0, 31.0, 64, (0.0, 0.0, 0.0),    9.0),
    (12.8,  58.0,  11.0, 24.0, 64, (0.0, 0.0, 0.0),    2.0),
    (13.8,  67.0,   8.0, 11.0, 70, (0.0, 0.0, 0.0),  -12.0),
    (15.0,  78.0,   4.5, 2.35, 86, (0.0, 0.0, 0.0),  -34.0),
]
DISK_BRIGHT = [(0, 1.10), (2.5, 0.92), (5.0, 0.68), (7.4, 0.66), (9.2, 0.90), (10.1, 1.00), (10.35, 2.60), (11.4, 1.85), (13, 1.55), (15, 1.50)]
DEBRIS_GAIN = [(0, 2.1), (7.5, 1.9), (9.5, 1.45), (11, 1.15), (15, 0.95)]
EXPOSURE = [(0, 0.95), (6.0, 0.92), (9.6, 0.84), (10.1, 0.84), (10.3, 1.50), (10.8, 0.86), (11.4, 0.80), (13.4, 0.80), (15, 0.90)]
BLOOM = [(0, 0.080), (8.5, 0.075), (10.1, 0.080), (10.3, 0.190), (10.9, 0.100), (11.8, 0.075), (15, 0.070)]
FADE = [(0, 1.0), (14.35, 1.0), (14.85, 0.0), (15, 0.0)]
FLARE_AT = 10.15
JET_POWER = [(0, 0), (10.15, 0), (10.35, 2.1), (11.0, 1.35), (12.6, 1.05), (13.6, 0.7), (15, 0.5)]


def jet_length(t):
    return 36.0 * float(sim.smooth(0.0, 1.0, np.clip((t - FLARE_AT) / 1.9, 0, 1) ** 0.62))


def flare_amp(t):
    return float(sim.smooth(FLARE_AT - 0.08, FLARE_AT + 0.08, t) * (1.0 - sim.smooth(FLARE_AT + 0.35, FLARE_AT + 1.5, t)))


def camera(t):
    az = np.radians(curve([(k[0], k[1]) for k in CAMERA], t))
    el = np.radians(curve([(k[0], k[2]) for k in CAMERA], t))
    dist = curve([(k[0], k[3]) for k in CAMERA], t)
    fov = np.radians(curve([(k[0], k[4]) for k in CAMERA], t))
    tgt = np.array([curve([(k[0], k[5][i]) for k in CAMERA], t) for i in range(3)])
    roll = np.radians(curve([(k[0], k[6]) for k in CAMERA], t))
    pos = dist * np.array([np.cos(el) * np.sin(az), np.sin(el), np.cos(el) * np.cos(az)])
    # shake while the planet breaks up and again at the flare
    amp = 0.045 * np.exp(-((t - 5.9) / 0.8) ** 2) + 0.13 * np.exp(-((t - 10.45) / 0.30) ** 2)
    if amp > 1e-3:
        pos = pos + amp * np.array([np.sin(t * 61.0), np.sin(t * 47.0 + 1.3), np.sin(t * 53.0 + 2.1)])
    tgt = tgt * min(1.0, dist / 15.0)
    f = tgt - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, [0.0, 1.0, 0.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    r2 = r * np.cos(roll) + u * np.sin(roll)
    u2 = u * np.cos(roll) - r * np.sin(roll)
    return pos, r2, u2, f, np.tan(fov / 2)


# ------------------------------------------------------------ gpu helpers
def read(path):
    with open(os.path.join(HERE, "shaders", path)) as fh:
        return fh.read()


def make_shader(frag, samplers, constant):
    info = gpu.types.GPUShaderCreateInfo()
    iface = gpu.types.GPUStageInterfaceInfo("io")
    iface.smooth("VEC2", "uv")
    info.vertex_in(0, "VEC2", "pos")
    info.vertex_out(iface)
    for slot, (kind, name) in enumerate(samplers):
        info.sampler(slot, kind, name)
    info.push_constant("VEC4", constant)
    info.fragment_out(0, "VEC4", "fragColor")
    info.vertex_source("void main(){ gl_Position = vec4(pos, 0.0, 1.0); uv = pos * 0.5 + 0.5; }")
    info.fragment_source(frag)
    return gpu.shader.create_from_info(info)


def tex3d(arr, fmt):
    d, h, w = arr.shape[:3]
    flat = np.ascontiguousarray(arr, np.float32).ravel()
    return gpu.types.GPUTexture((w, h, d), format=fmt, data=gpu.types.Buffer("FLOAT", flat.size, flat))


class Renderer:
    def __init__(self, width, height, samples, particles):
        gpu.init()
        self.w, self.h, self.samples = width, height, samples
        f2, f3 = "FLOAT_2D", "FLOAT_3D"
        self.trace = make_shader(read("trace.glsl"), [(f2, "paramTex"), (f3, "noiseTex"), (f3, "debrisTex"), (f3, "occTex")], "uJ")
        self.down = make_shader(read("down.glsl"), [(f2, "src")], "uT")
        self.up = make_shader(read("up.glsl"), [(f2, "src"), (f2, "low")], "uT")
        self.final = make_shader(read("final.glsl"), [(f2, "hdr"), (f2, "bloom"), (f2, "wide")], "uA")
        tri = {"pos": [(-1, -1), (3, -1), (-1, 3)]}
        self.batches = {s: batch_for_shader(s, "TRIS", tri) for s in (self.trace, self.down, self.up, self.final)}

        rng = np.random.default_rng(3)
        n = rng.random((128, 128, 128)).astype(np.float32)
        self.noise = tex3d(np.pad(n, ((0, 1),) * 3, mode="wrap"), "R16F")

        self.hdr = gpu.types.GPUOffScreen(width, height, format="RGBA16F")
        self.downs, self.ups = [], []
        w, h = width, height
        for _ in range(7):
            w, h = max(w // 2, 2), max(h // 2, 2)
            self.downs.append(gpu.types.GPUOffScreen(w, h, format="RGBA16F"))
            self.ups.append(gpu.types.GPUOffScreen(w, h, format="RGBA16F"))
        self.out = gpu.types.GPUOffScreen(width, height, format="RGBA8")

        self.sim = sim.Disruption(n=particles)

    def pass_(self, shader, target, textures, constant, vec):
        with target.bind():
            gpu.state.blend_set("NONE")
            shader.bind()
            for name, tex in textures.items():
                shader.uniform_sampler(name, tex)
            shader.uniform_float(constant, vec)
            self.batches[shader].draw(shader)

    def params(self, t, st):
        pos, r, u, f, tanf = camera(t)
        planet_r = st["radius"] if st["radius"] > 0.12 else 0.0
        rows = [
            (*pos, tanf),
            (*r, self.h / self.w),
            (*u, t + 3.0),
            (*f, curve(DISK_BRIGHT, t)),
            (*st["c"], planet_r),
            (*st["axis"], st["sa"]),
            (st["sp"], st["dissolve"], st["heat"], self.sim.spin(st["s"]) + 0.35),
            (self.w, self.h, curve(DEBRIS_GAIN, t), 1.0),
            (R_IN, R_OUT, sim.GRID_L, sim.GRID_LY),
            (curve(JET_POWER, t), jet_length(t), R_IN + max(t - FLARE_AT, 0.0) * 8.5, flare_amp(t)),
        ]
        flat = np.array(rows, np.float32).ravel()
        return gpu.types.GPUTexture((len(rows), 1), format="RGBA32F", data=gpu.types.Buffer("FLOAT", flat.size, flat))

    def frame(self, t, fps):
        s = curve(SIM_TIME, t)
        self.sim.advance(s)
        vol, occ = self.sim.splat()
        vtex = tex3d(vol, "RGBA16F")
        otex = tex3d(occ, "R16F")

        with self.hdr.bind():
            gpu.state.active_framebuffer_get().clear(color=(0.0, 0.0, 0.0, 0.0))
        n = self.samples
        for k in range(n):
            # sub-pixel position plus a 180 degree shutter for motion blur
            jx = ((k + 0.5) * 0.7548776662) % 1.0 - 0.5
            jy = ((k + 0.5) * 0.5698402910) % 1.0 - 0.5
            tk = t + ((k + 0.5) / n - 0.5) * 0.5 / fps
            sk = curve(SIM_TIME, tk)
            st = self.sim.planet_state(sk)
            st["s"] = sk
            ptex = self.params(tk, st)
            with self.hdr.bind():
                gpu.state.blend_set("ADDITIVE_PREMULT")
                sh = self.trace
                sh.bind()
                sh.uniform_sampler("paramTex", ptex)
                sh.uniform_sampler("noiseTex", self.noise)
                sh.uniform_sampler("debrisTex", vtex)
                sh.uniform_sampler("occTex", otex)
                sh.uniform_float("uJ", (jx, jy, 1.0 / n, float(k + 1)))
                self.batches[sh].draw(sh)
                gpu.state.blend_set("NONE")
                # keep each submission short so the desktop stays responsive
                gpu.state.active_framebuffer_get().read_color(0, 0, 1, 1, 4, 0, "FLOAT")

        src = self.hdr
        for i, d in enumerate(self.downs):
            self.pass_(self.down, d, {"src": src.texture_color}, "uT",
                       (1.0 / src.width, 1.0 / src.height, 1.0 if i == 0 else 0.0, 0.0))
            src = d
        low = self.downs[-1]
        for i in range(len(self.downs) - 2, -1, -1):
            self.pass_(self.up, self.ups[i], {"src": self.downs[i].texture_color, "low": low.texture_color}, "uT",
                       (1.0 / low.width, 1.0 / low.height, 0.86, 0.0))
            low = self.ups[i]

        with self.out.bind():
            gpu.state.blend_set("NONE")
            sh = self.final
            sh.bind()
            sh.uniform_sampler("hdr", self.hdr.texture_color)
            sh.uniform_sampler("bloom", self.ups[0].texture_color)
            sh.uniform_sampler("wide", self.downs[2].texture_color)
            sh.uniform_float("uA", (curve(EXPOSURE, t), curve(FADE, t), curve(BLOOM, t), (t * 7.31) % 1.0))
            self.batches[sh].draw(sh)
            buf = gpu.state.active_framebuffer_get().read_color(0, 0, self.w, self.h, 4, 0, "UBYTE")
        img = np.asarray(buf, np.uint8).reshape(self.h, self.w, 4)
        return img[::-1].copy()


def ffmpeg_pipe(args, w, h):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba",
                             "-s", f"{w}x{h}", *args], stdin=subprocess.PIPE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["stills", "video"])
    ap.add_argument("times", nargs="*", type=float)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=0)
    ap.add_argument("--samples", type=int, default=4)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--particles", type=int, default=1_200_000)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=DURATION)
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    ap.add_argument("--name", default="blackhole_silent.mp4")
    ap.add_argument("--load-state", help="resume the particle sim saved by an earlier chunk")
    ap.add_argument("--save-state", help="save the particle sim for the next chunk")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
    h = a.height or a.width * 9 // 16
    os.makedirs(a.out, exist_ok=True)

    t0 = time.time()
    rd = Renderer(a.width, h, a.samples, a.particles)
    print(f"ready in {time.time() - t0:.1f}s, {rd.sim.n} particles", flush=True)

    if a.mode == "stills":
        for t in sorted(a.times):
            t1 = time.time()
            img = rd.frame(t, a.fps)
            path = os.path.join(a.out, f"still_{t:05.2f}.png")
            p = ffmpeg_pipe(["-i", "-", "-frames:v", "1", path], a.width, h)
            p.communicate(img.tobytes())
            st = rd.sim.planet_state(curve(SIM_TIME, t))
            print(f"t={t:5.2f} sim={curve(SIM_TIME, t):7.1f} r={st['r']:5.1f} torn={st['dissolve']:.2f} "
                  f"swallowed={rd.sim.swallowed} -> {path} ({time.time() - t1:.1f}s)", flush=True)
        return

    if a.load_state:
        with open(a.load_state, "rb") as fh:
            rd.sim.__dict__.update(pickle.load(fh))  # written by this script
    silent = os.path.join(a.out, a.name)
    p = ffmpeg_pipe(["-r", str(a.fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                     "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-maxrate", "28M", "-bufsize", "56M",
                     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                     "-movflags", "+faststart", silent], a.width, h)
    first, last = int(round(a.start * a.fps)), int(round(a.end * a.fps))
    for i in range(first, last):
        img = rd.frame(i / a.fps, a.fps)
        p.stdin.write(img.tobytes())
        if (i - first) % 30 == 0:
            done = i - first + 1
            print(f"frame {i}/{last}  {(time.time() - t0) / done:.2f}s/frame", flush=True)
    p.stdin.close()
    p.wait()
    if a.save_state:
        with open(a.save_state, "wb") as fh:
            pickle.dump(rd.sim.__dict__, fh, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"wrote {silent} in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
