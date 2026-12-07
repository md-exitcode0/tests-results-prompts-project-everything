"""GPU pipeline inside Blender: geometry buffer -> effects -> style -> bloom -> frame."""
import os
from dataclasses import dataclass, field

import numpy as np

import bpy
import gpu
from gpu_extras.batch import batch_for_shader

import core
from core import *  # noqa: F401,F403

HERE = os.path.dirname(os.path.abspath(__file__))
FOCAL = 20.0
NSTYLE = 16


@dataclass
class Frame:
    t: float = 0.0
    geo: core.Geo = field(default_factory=core.Geo)
    fx: core.FX = field(default_factory=core.FX)
    cam: tuple = (0.0, 2.0, 6.0, 0.0)        # centre x, y, visible height, roll
    sa: int = 0
    sb: int = 0
    trans: tuple = (0, 0.0, 0.5, 0.5)        # type, progress, centre uv
    light: tuple = (0.8, 0.5)
    lamp: tuple = (0.5, 0.4)
    sun: tuple = (0.65, None)                # sun x in uv, horizon y in uv (None = world 0)
    glow: float = 0.8
    rain: float = 0.0
    axes: tuple = (0, 0.0, 1.0, 0.0, 0.0)    # on, first x, spacing, passed, ring height
    axis_styles: tuple = (0,) * 12
    bloom: float = 0.10
    exposure: float = 1.0
    flash: float = 0.0
    fade: float = 1.0
    text: list = field(default_factory=list)  # [(name, alpha)]
    other: object = None                     # a second scene, for transitions


def palettes():
    base = {
        SKY: (0, 0, 0), SKIN: (.86, .62, .46), SKINF: (.95, .82, .72), BRONZE: (.78, .55, .22), RED: (.74, .10, .06),
        CLOTH: (.18, .24, .52), HAIR: (.14, .09, .07), WOOD: (.46, .28, .13), STONE: (.46, .40, .34), INCISE: (.1, .06, .05),
        WHITE: (.94, .91, .83), WATER: (.07, .27, .43), WATER2: (.03, .13, .29), SAIL: (.85, .78, .62), SHIELD: (.50, .13, .08),
        EMBLEM: (.92, .84, .62), SCALES: (.16, .42, .35), ROCK: (.30, .26, .25), GOLD: (.93, .70, .20), BLOOD: (.55, .02, .02),
        MOON: (.95, .90, .75), GROUND: (.25, .17, .11), BLADE: (.78, .80, .84), GIANT: (.62, .47, .36), IRIS: (.95, .60, .05),
        FAR: (.22, .17, .18), WOOL: (.86, .80, .68), ROPE: (.62, .48, .26), TUNIC: (.84, .76, .60), BLACK: (.03, .02, .02),
        WOOD2: (.24, .14, .08), FOAM: (.92, .93, .90),
    }
    over = {
        2: {SKIN: (.55, .30, .20), BRONZE: (.95, .55, .18), BLADE: (.75, .80, .95), STONE: (.34, .24, .22), WOOD: (.40, .20, .09),
            GROUND: (.14, .08, .06), FAR: (.18, .09, .09), GIANT: (.55, .32, .24)},
        3: {SKIN: (.88, .70, .54), BRONZE: (.74, .55, .24), RED: (.73, .17, .09), CLOTH: (.10, .20, .38), WOOD: (.55, .36, .19),
            WOOD2: (.30, .19, .12), WATER: (.055, .215, .385), WATER2: (.030, .095, .215), ROCK: (.30, .31, .31), STONE: (.5, .48, .42),
            SCALES: (.17, .42, .36), SHIELD: (.16, .30, .45), SAIL: (.88, .82, .66), FAR: (.26, .34, .43), GIANT: (.72, .52, .40)},
        4: {k: (v,) * 3 for k, v in {SKIN: .62, SKINF: .85, BRONZE: .50, RED: .22, CLOTH: .20, HAIR: .09, WOOD: .30, STONE: .38,
                                    WHITE: .95, WATER: .20, WATER2: .10, SAIL: .78, SHIELD: .30, EMBLEM: .80, SCALES: .28,
                                    ROCK: .23, GOLD: .66, GROUND: .20, BLADE: .80, GIANT: .50, FAR: .14, WOOL: .78, ROPE: .5,
                                    TUNIC: .68, BLACK: .02, WOOD2: .18, FOAM: .9, MOON: .95, BLOOD: .15}.items()},
        7: {SKIN: (.80, .56, .40), BRONZE: (.50, .27, .08), RED: (.58, .045, .04), CLOTH: (.04, .17, .42), HAIR: (.09, .05, .04),
            WOOD: (.36, .17, .07), STONE: (.50, .46, .40), SHIELD: (.05, .30, .30), EMBLEM: (.90, .86, .74), GOLD: (.95, .78, .30),
            GROUND: (.14, .28, .20), TUNIC: (.82, .76, .66), WATER: (.04, .30, .46), FAR: (.35, .20, .24), SKINF: (.94, .80, .70)},
        10: {SKIN: (.88, .58, .45), BRONZE: (.82, .55, .22), RED: (.80, .20, .18), CLOTH: (.22, .36, .66), STONE: (.55, .50, .52),
             WOOD: (.58, .36, .22), GROUND: (.45, .46, .28), FAR: (.42, .42, .56), HAIR: (.25, .17, .15), TUNIC: (.80, .72, .52)},
        12: {SKIN: (.98, .70, .48), BRONZE: (.90, .55, .10), RED: (.85, .08, .15), CLOTH: (.15, .35, .85), HAIR: (.25, .10, .08),
             WOOD: (.55, .28, .08), STONE: (.45, .42, .55), SHIELD: (.20, .60, .35), EMBLEM: (1, .95, .70), GROUND: (.30, .22, .20),
             TUNIC: (.90, .85, .75), INCISE: (.15, .06, .08), BLADE: (.85, .95, 1), FAR: (.30, .15, .35)},
        13: {SKIN: (1.0, .72, .55), BRONZE: (1.0, .74, .05), RED: (.93, .03, .12), CLOTH: (.05, .35, .95), HAIR: (.16, .08, .22),
             WOOD: (.72, .36, .08), STONE: (.62, .58, .78), SHIELD: (.02, .66, .72), EMBLEM: (1, 1, .9), GROUND: (.35, .62, .15),
             TUNIC: (.96, .94, .90), WOOD2: (.38, .16, .12), FAR: (.40, .30, .72), SAIL: (1, .95, .8)},
        14: {SKIN: (.80, .42, .22), BRONZE: (.95, .55, .03), RED: (.80, .015, .03), CLOTH: (.03, .16, .75), HAIR: (.20, .04, .30),
             WOOD: (.40, .16, .02), STONE: (.12, .35, .40), SHIELD: (.02, .52, .22), EMBLEM: (1, .88, .35), GROUND: (.05, .30, .10),
             TUNIC: (.75, .72, .55), INCISE: (.02, .01, .01), BLADE: (.55, .80, .95), FAR: (.25, .06, .35), SKINF: (.9, .65, .5)},
    }
    tab = np.zeros((NSTYLE, NMAT, 4), np.float32)
    for s in range(NSTYLE):
        for m in range(NMAT):
            tab[s, m, :3] = over.get(s, {}).get(m, base.get(m, (.5, .5, .5)))
            tab[s, m, 3] = 1
    return tab


GVERT = """
void main() {
  float s = %f / max(%f + pos.z, 2.0);
  vec2 p = pos.xy - uCam.xy;
  float c = cos(uCam.w), sn = sin(uCam.w);
  p = vec2(c * p.x + sn * p.y, -sn * p.x + c * p.y) * s / (uCam.z * 0.5);
  gl_Position = vec4(p.x / uA.x, p.y, 0.0, 1.0);
  v = data; depth = clamp(pos.z / 32.0, -0.25, 1.0);
""" % (FOCAL, FOCAL)

FXFRAG = """
float vn(vec2 p) {
  vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f);
  return textureLod(noiseTex, (mod(i, 256.0) + f + 0.5) / 257.0, 0.0).r;
}
float fbm(vec2 p) { float a = 0.5, s = 0.0; for (int k = 0; k < 4; k++) { s += a * vn(p); p = p * 2.1 + 7.3; a *= 0.5; } return s / 0.94; }
void main() {
  vec4 g = texelFetch(gTex, ivec2(gl_FragCoord.xy * 2.0), 0);
  if (g.r > 0.5 && g.b + 0.012 < depth) discard;
  int kind = int(v.x + 0.5);
  float pw = v.y, seed = v.z, T = uA.y;
  float r = length(uv);
  vec4 o = vec4(0.0);
  if (kind == 0) o.r = pw * max(exp(-r * r * 4.0) - 0.0183, 0.0);
  else if (kind == 1) {
    float h = uv.y * 0.5 + 0.5;
    float n = fbm(vec2(uv.x * 2.2 + seed * 13.0, uv.y * 1.7 - T * 3.6 + seed));
    float n2 = fbm(vec2(uv.x * 4.5 - seed * 7.0, uv.y * 3.2 - T * 6.0));
    float x = uv.x + (n - 0.5) * 0.95 * h + (n2 - 0.5) * 0.35;
    float wid = (1.0 - pow(h, 1.35)) * smoothstep(0.0, 0.22, h) * 1.15 + 0.001;
    float s = 1.0 - abs(x) / wid;
    o.r = pw * smoothstep(-0.05, 0.75, s + (n2 - 0.5) * 0.9 - h * 0.22) * smoothstep(1.0, 0.75, r * 0.8);
  } else if (kind == 2) {
    float n = fbm(uv * 1.9 + seed * 17.0 + vec2(0.0, -T * 0.35));
    o.g = pw * smoothstep(1.0, 0.15, r + (n - 0.5) * 1.1) * (0.35 + n);
  } else if (kind == 3) o.a = pw * smoothstep(1.0, 0.25, r);
  else if (kind == 4) o.b = pw * max(exp(-r * r * 4.0) - 0.0183, 0.0);
  else {
    float n = fbm(uv * 5.0 + seed * 11.0);
    o.b = pw * step(0.62, n + (1.0 - r) * 0.18) * smoothstep(1.0, 0.7, r);
  }
  fragColor = o;
}
"""

DOWN = """
vec3 tap(vec2 o) { return textureLod(src, uv + o * uT.xy, 0.0).rgb; }
void main() {
  vec3 e = tap(vec2(0, 0));
  vec3 col = e * 0.125 + (tap(vec2(-2, 2)) + tap(vec2(2, 2)) + tap(vec2(-2, -2)) + tap(vec2(2, -2))) * 0.03125
    + (tap(vec2(0, 2)) + tap(vec2(-2, 0)) + tap(vec2(2, 0)) + tap(vec2(0, -2))) * 0.0625
    + (tap(vec2(-1, 1)) + tap(vec2(1, 1)) + tap(vec2(-1, -1)) + tap(vec2(1, -1))) * 0.125;
  if (uT.z > 0.5) col = max(col - 0.78, 0.0) * 1.35;
  fragColor = vec4(min(col, vec3(20.0)), 1.0);
}
"""
UP = """
void main() {
  vec2 t = uT.xy;
  vec3 s = textureLod(low, uv, 0.0).rgb * 4.0;
  s += (textureLod(low, uv + vec2(t.x, 0), 0.0).rgb + textureLod(low, uv - vec2(t.x, 0), 0.0).rgb
      + textureLod(low, uv + vec2(0, t.y), 0.0).rgb + textureLod(low, uv - vec2(0, t.y), 0.0).rgb) * 2.0;
  s += textureLod(low, uv + t, 0.0).rgb + textureLod(low, uv - t, 0.0).rgb
     + textureLod(low, uv + vec2(t.x, -t.y), 0.0).rgb + textureLod(low, uv + vec2(-t.x, t.y), 0.0).rgb;
  fragColor = vec4(textureLod(src, uv, 0.0).rgb + s / 16.0 * uT.z, 1.0);
}
"""
HALVE = """
void main() {
  vec2 t = uT.xy;
  fragColor = 0.25 * (textureLod(src, uv + t * vec2(-0.5, -0.5), 0.0) + textureLod(src, uv + t * vec2(0.5, -0.5), 0.0)
                    + textureLod(src, uv + t * vec2(-0.5, 0.5), 0.0) + textureLod(src, uv + t * vec2(0.5, 0.5), 0.0));
}
"""
FINAL = """
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
  vec2 d = uv - 0.5;
  float rr = dot(d, d);
  vec3 c = textureLod(hdr, uv, 0.0).rgb + textureLod(bloom, uv, 0.0).rgb * uA.x;
  c *= uA.y * (1.0 - 0.55 * smoothstep(0.12, 0.62, rr));
  vec3 hi = max(c - 0.78, 0.0);
  c = min(c, vec3(0.78)) + 0.22 * (1.0 - exp(-hi / 0.30));
  c += uA.z * vec3(1.0, 0.96, 0.9);
  c += (h12(gl_FragCoord.xy + uB.y * 71.3) - 0.5) * 0.022;
  vec4 tx = textureLod(text, uv, 0.0);
  c = mix(c, tx.rgb, clamp(tx.a * uB.x, 0.0, 1.0));
  c *= uA.w;
  fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""


def make(frag, samplers, constants, vert=None, vins=None, outs=None):
    info = gpu.types.GPUShaderCreateInfo()
    iface = gpu.types.GPUStageInterfaceInfo("io%d" % (abs(hash(frag)) % 100000))
    for kind, name in outs or [("VEC2", "uv")]:
        iface.smooth(kind, name)
    for i, (kind, name) in enumerate(vins or [("VEC2", "pos")]):
        info.vertex_in(i, kind, name)
    info.vertex_out(iface)
    for slot, (kind, name) in enumerate(samplers):
        info.sampler(slot, kind, name)
    for c in constants:
        info.push_constant("VEC4", c)
    info.fragment_out(0, "VEC4", "fragColor")
    info.vertex_source(vert or "void main(){ gl_Position = vec4(pos, 0.0, 1.0); uv = pos * 0.5 + 0.5; }")
    info.fragment_source(frag)
    return gpu.shader.create_from_info(info)


def tex2d(arr, fmt="RGBA32F"):
    h, w = arr.shape[:2]
    flat = np.ascontiguousarray(arr, np.float32).ravel()
    return gpu.types.GPUTexture((w, h), format=fmt, data=gpu.types.Buffer("FLOAT", flat.size, flat))


class Engine:
    def __init__(self, w=1920, h=1080):
        gpu.init()
        self.w, self.h = w, h
        F2 = "FLOAT_2D"
        self.sg = make("void main(){ fragColor = vec4(v.x, v.y, depth, v.z); }", [], ["uCam", "uA"], GVERT + "}",
                       [("VEC3", "pos"), ("VEC4", "data")], [("VEC4", "v"), ("FLOAT", "depth")])
        self.sfx = make(FXFRAG, [(F2, "gTex"), (F2, "noiseTex")], ["uCam", "uA"], GVERT.replace("v = data", "v = data; uv = corner") + "}",
                        [("VEC3", "pos"), ("VEC2", "corner"), ("VEC4", "data")], [("VEC2", "uv"), ("VEC4", "v"), ("FLOAT", "depth")])
        with open(os.path.join(HERE, "shaders", "style.glsl")) as fh:
            self.ss = make(fh.read(), [(F2, "gTex"), (F2, "fxTex"), (F2, "gTex2"), (F2, "fxTex2"), (F2, "palTex"), (F2, "noiseTex"), (F2, "parTex")], [])
        self.sh = make(HALVE, [(F2, "src")], ["uT"])
        self.sd = make(DOWN, [(F2, "src")], ["uT"])
        self.su = make(UP, [(F2, "src"), (F2, "low")], ["uT"])
        self.sf = make(FINAL, [(F2, "hdr"), (F2, "bloom"), (F2, "text")], ["uA", "uB"])
        tri = {"pos": [(-1, -1), (3, -1), (-1, 3)]}
        self.full = {s: batch_for_shader(s, "TRIS", tri) for s in (self.ss, self.sh, self.sd, self.su, self.sf)}
        rng = np.random.default_rng(5)
        n = np.pad(rng.random((256, 256)).astype(np.float32), ((0, 1), (0, 1)), mode="wrap")
        self.noise = tex2d(n[..., None][..., 0], "R16F") if False else tex2d(n, "R16F")
        self.pal = tex2d(palettes())
        off = gpu.types.GPUOffScreen
        self.g = off(w * 2, h * 2, format="RGBA16F")
        self.fxo = off(w, h, format="RGBA16F")
        self.styled = off(w * 2, h * 2, format="RGBA16F")
        self.g2 = off(w * 2, h * 2, format="RGBA16F")
        self.fxo2 = off(w, h, format="RGBA16F")
        self.hdr = off(w, h, format="RGBA16F")
        self.downs, self.ups = [], []
        a, b = w, h
        for _ in range(6):
            a, b = a // 2, b // 2
            self.downs.append(off(a, b, format="RGBA16F"))
            self.ups.append(off(a, b, format="RGBA16F"))
        self.out = off(w, h, format="RGBA8")
        self.blank = tex2d(np.zeros((2, 2, 4), np.float32))
        self.texts = {}

    def load_text(self, name, path):
        img = bpy.data.images.load(path)
        w, h = img.size
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
        self.texts[name] = tex2d(px.reshape(h, w, 4), "RGBA8" if False else "RGBA16F")
        bpy.data.images.remove(img)

    def _quad(self, shader, target, textures, consts=()):
        with target.bind():
            gpu.state.blend_set("NONE")
            shader.bind()
            for k, v in textures.items():
                shader.uniform_sampler(k, v)
            for k, v in consts:
                shader.uniform_float(k, v)
            self.full[shader].draw(shader)

    def gbuffer(self, f, target, aspect):
        with target.bind():
            fb = gpu.state.active_framebuffer_get()
            gpu.state.blend_set("NONE")
            fb.clear(color=(0.0, 0.0, 1.0, 0.0))
            arr = f.geo.arrays()
            if arr is not None:
                pos, data, tris = arr
                batch = batch_for_shader(self.sg, "TRIS", {"pos": pos, "data": data}, indices=tris)
                self.sg.bind()
                self.sg.uniform_float("uCam", f.cam)
                self.sg.uniform_float("uA", (aspect, f.t, 0, 0))
                batch.draw(self.sg)

    def post(self):
        """Supersampled styled image -> frame sized HDR plus its bloom pyramid."""
        self._quad(self.sh, self.hdr, {"src": self.styled.texture_color}, [("uT", (0.5 / self.w, 0.5 / self.h, 0, 0))])
        src = self.hdr
        for i, d in enumerate(self.downs):
            self._quad(self.sd, d, {"src": src.texture_color}, [("uT", (1 / src.width, 1 / src.height, 1.0 if i == 0 else 0.0, 0))])
            src = d
        low = self.downs[-1]
        for i in range(len(self.downs) - 2, -1, -1):
            self._quad(self.su, self.ups[i], {"src": self.downs[i].texture_color, "low": low.texture_color},
                       [("uT", (1 / low.width, 1 / low.height, 0.85, 0))])
            low = self.ups[i]

    def layers(self, f, gbuf, fxbuf, aspect):
        self.gbuffer(f, gbuf, aspect)
        with fxbuf.bind():
            fb = gpu.state.active_framebuffer_get()
            fb.clear(color=(0.0, 0.0, 0.0, 0.0))
            arr = f.fx.arrays()
            if arr is not None:
                pos, uv, data, tris = arr
                batch = batch_for_shader(self.sfx, "TRIS", {"pos": pos, "corner": uv, "data": data}, indices=tris)
                gpu.state.blend_set("ADDITIVE_PREMULT")
                self.sfx.bind()
                self.sfx.uniform_sampler("gTex", gbuf.texture_color)
                self.sfx.uniform_sampler("noiseTex", self.noise)
                self.sfx.uniform_float("uCam", f.cam)
                self.sfx.uniform_float("uA", (aspect, f.t, 0, 0))
                batch.draw(self.sfx)
                gpu.state.blend_set("NONE")

    def render(self, f, to_texture=False, target=None):
        """Render a frame; returns an RGBA8 array (top row first)."""
        aspect = self.w / self.h
        self.layers(f, self.g, self.fxo, aspect)
        o = f.other
        if o is not None:
            self.layers(o, self.g2, self.fxo2, aspect)

        def light_rows(q):
            cy, ch = q.cam[1], q.cam[2]
            horizon = q.sun[1] if q.sun[1] is not None else 0.5 - cy / ch
            return (q.light[0], q.light[1], q.lamp[0], q.glow), (horizon, q.sun[0], q.lamp[1], q.rain)
        l3, l5 = light_rows(f)
        o3, o5 = light_rows(o or f)
        st = list(f.axis_styles) + [0] * (12 - len(f.axis_styles))
        rows = [
            f.cam, (f.t, aspect, f.sa, f.sb), f.trans,
            l3, f.axes[:4], l5,
            st[0:4], st[4:8], st[8:12], (f.axes[4], 1.0 if o is not None else 0.0, 0, 0),
            (o or f).cam, o3, o5,
        ]
        par = tex2d(np.array([rows], np.float32))
        self._quad(self.ss, self.styled, {"gTex": self.g.texture_color, "fxTex": self.fxo.texture_color,
                                         "gTex2": (self.g2 if o is not None else self.g).texture_color,
                                         "fxTex2": (self.fxo2 if o is not None else self.fxo).texture_color,
                                         "palTex": self.pal, "noiseTex": self.noise, "parTex": par})
        self.post()
        name, alpha = f.text[0] if f.text else (None, 0.0)
        with (target or self.out).bind():
            sh = self.sf
            sh.bind()
            sh.uniform_sampler("hdr", self.hdr.texture_color)
            sh.uniform_sampler("bloom", self.ups[0].texture_color)
            sh.uniform_sampler("text", self.texts.get(name, self.blank))
            sh.uniform_float("uA", (f.bloom, f.exposure, f.flash, f.fade))
            sh.uniform_float("uB", (alpha, (f.t * 13.7) % 1.0, 0, 0))
            self.full[sh].draw(sh)
            if to_texture:
                return None
            buf = gpu.state.active_framebuffer_get().read_color(0, 0, self.w, self.h, 4, 0, "UBYTE")
        return np.asarray(buf, np.uint8).reshape(self.h, self.w, 4)[::-1].copy()
