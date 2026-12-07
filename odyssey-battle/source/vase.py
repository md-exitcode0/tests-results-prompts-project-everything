"""The bookends: a painted amphora in a dark gallery whose picture is the film itself."""
import numpy as np
import gpu
from gpu_extras.batch import batch_for_shader

import core
import gfx
import scenes

PROFILE = [(0, 0), (.30, 0), (.56, 0), (.585, .06), (.51, .125), (.37, .19), (.315, .28), (.39, .36), (.59, .53), (.83, .77),
           (1.00, 1.05), (1.075, 1.32), (1.095, 1.58), (1.06, 1.85), (.96, 2.08), (.79, 2.26), (.58, 2.385), (.45, 2.47),
           (.385, 2.62), (.378, 2.80), (.405, 2.94), (.50, 3.035), (.60, 3.09), (.615, 3.16), (.555, 3.195), (.465, 3.175),
           (.37, 3.08), (.31, 2.94), (.16, 2.90), (0, 2.90)]
SDF_R, SDF_Y0, SDF_Y1 = 1.6, -0.3, 3.5
LOOP = scenes.DUR


def profile_sdf(nr=320, ny=760):
    poly = core.spline(PROFILE, 8)
    poly[:, 0] = np.maximum(poly[:, 0], 0)
    r = (np.arange(nr) + .5) / nr * SDF_R
    y = SDF_Y0 + (np.arange(ny) + .5) / ny * (SDF_Y1 - SDF_Y0)
    R, Y = np.meshgrid(r, y)
    best = np.full(R.shape, 1e9)
    inside = np.zeros(R.shape, bool)
    closed = np.vstack([poly, poly[:1]])
    for i in range(len(closed) - 1):
        a, b = closed[i], closed[i + 1]
        d = b - a
        L = d @ d
        if i < len(closed) - 2:             # the closing edge runs down the axis: not a surface
            u = np.clip(((R - a[0]) * d[0] + (Y - a[1]) * d[1]) / (L + 1e-12), 0, 1)
            best = np.minimum(best, np.hypot(R - a[0] - u * d[0], Y - a[1] - u * d[1]))
        cross = (a[1] > Y) != (b[1] > Y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xi = a[0] + (Y - a[1]) / (b[1] - a[1]) * d[0]
        inside ^= cross & (-1e-6 + 0 * R + R < xi)
    return np.where(inside, -best, best).astype(np.float32)


FRAG = """
vec4 P0, P1;
#define THETA 1.662
float vn(vec2 p) {
  vec2 i = floor(p), f = p - i; f = f * f * (3.0 - 2.0 * f);
  return textureLod(noiseTex, (mod(i, 256.0) + f + 0.5) / 257.0, 0.0).r;
}
float fbm(vec2 p) { float a = 0.5, s = 0.0; for (int k = 0; k < 5; k++) { s += a * vn(p); p = p * 2.07 + vec2(13.1, 7.7); a *= 0.5; } return s / 0.97; }
vec2 h22(vec2 p) { vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }

float sdProfile(vec2 q) {
  vec2 t = vec2(q.x / 1.6, (q.y + 0.3) / 3.8);
  float d = textureLod(sdfTex, t, 0.0).r;
  float out_ = length(max(vec2(q.x - 1.6, max(q.y - 3.5, -0.3 - q.y)), 0.0));
  return d + out_;
}
float seg(vec3 p, vec3 a, vec3 b) { vec3 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0)); }
float sdHandle(vec3 p) {
  p.x = abs(p.x);
  if (p.x < 0.2 || p.y < 2.0 || p.y > 3.2) return max(max(0.2 - p.x, 2.0 - p.y), p.y - 3.2) + 0.05;
  p.z *= 0.62;
  vec2 a = vec2(0.37, 2.90), b = vec2(1.24, 3.07), c = vec2(0.85, 2.17);
  vec3 prev = vec3(a, 0.0);
  float d = 9.0;
  for (int i = 1; i <= 10; i++) {
    float u = float(i) / 10.0;
    vec3 q = vec3(mix(mix(a, b, u), mix(b, c, u), u), 0.0);
    d = min(d, seg(p, prev, q));
    prev = q;
  }
  return (d - 0.062) * 0.9;
}
vec3 toObj(vec3 p) { float c = cos(P0.w), s = sin(P0.w); return vec3(c * p.x - s * p.z, p.y, s * p.x + c * p.z); }
vec2 map(vec3 p) {
  vec3 o = toObj(p);
  float v = sdProfile(vec2(length(o.xz), o.y));
  vec2 r = vec2(v, 1.0);
  float h = sdHandle(o);
  if (h < r.x) r = vec2(h, 2.0);
  vec2 q = vec2(length(p.xz) - 1.16, abs(p.y + 1.07) - 1.045);
  float ped = min(max(q.x, q.y), 0.0) + length(max(q, 0.0)) - 0.025;
  if (ped < r.x) r = vec2(ped, 3.0);
  return r;
}
vec3 normalAt(vec3 p) {
  vec2 e = vec2(0.004, -0.004);
  return normalize(e.xyy * map(p + e.xyy).x + e.yyx * map(p + e.yyx).x + e.yxy * map(p + e.yxy).x + e.xxx * map(p + e.xxx).x);
}

float meander(vec2 p) {
  int x = int(floor(mod(p.x, 6.0))), y = int(floor(p.y));
  if (y == 0 || y == 6) return 1.0;
  if (y == 5) return x < 5 ? 1.0 : 0.0;
  if (y == 4) return x == 4 ? 1.0 : 0.0;
  if (y == 3) return (x == 1 || x == 2 || x == 4) ? 1.0 : 0.0;
  if (y == 2) return (x == 1 || x == 4) ? 1.0 : 0.0;
  if (y == 1) return (x >= 1 && x <= 4) ? 1.0 : 0.0;
  return 0.0;
}

// the painted decoration; returns colour and how glossy it is
vec4 paint(vec3 o) {
  float th = atan(o.x, o.z), y = o.y, rad = length(o.xz);
  vec3 clay = vec3(0.77, 0.355, 0.135) * (0.80 + 0.40 * fbm(vec2(th * 1.8, y * 2.2) + 4.0));
  clay *= 1.0 - 0.16 * step(0.78, vn(vec2(th * 60.0, y * 55.0)));
  vec3 glaze = vec3(0.034, 0.021, 0.017) + vec3(0.07, 0.035, 0.018) * pow(fbm(vec2(th * 2.0, y * 1.4) + 21.0), 3.0);
  vec3 wine = vec3(0.40, 0.05, 0.035);
  vec3 c = glaze; float gloss = 1.0;
  float u = th / 6.28318;
  if (y > 0.125 && y < 0.150) { c = clay; gloss = 0.3; }
  else if (y > 0.40 && y < 0.82) {
    c = clay; gloss = 0.3;
    float h = (y - 0.42) / 0.36;
    if (y < 0.425 || abs(fract(u * 34.0) - 0.5) < 0.43 * (1.0 - h)) { c = glaze; gloss = 1.0; }
  } else if (y >= 0.82 && y < 0.855) c = wine;
  else if (y >= 0.855 && y < 1.035) {
    c = clay; gloss = 0.3;
    float unit = 0.155 / 7.0;
    float yy = (y - 0.868) / unit;
    if (yy >= 0.0 && yy < 7.0 && meander(vec2(th * 1.0 / unit, yy)) > 0.5) { c = glaze; gloss = 1.0; }
  } else if (y >= 2.065 && y < 2.085) { c = clay; gloss = 0.3; }
  else if (y >= 2.085 && y < 2.10) c = wine;
  else if (y >= 2.11 && y < 2.36) {
    c = clay; gloss = 0.3;
    float f = fract(u * 46.0) - 0.5;
    if (abs(f) < 0.34 && y < 2.325 - f * f * 0.6) { c = mod(floor(u * 46.0), 2.0) < 0.5 ? glaze : wine; gloss = 0.9; }
  } else if (y >= 2.47 && y < 2.88) {
    c = clay; gloss = 0.3;
    vec2 q = vec2((fract(u * 9.0) - 0.5) * 0.265, y - 2.56);
    float a = atan(q.x, q.y), d = length(q);
    if (d < 0.235 + 0.02 * cos(a * 14.0) && d > 0.052 && abs(a) < 1.65 && cos(a * 13.0) > -0.35) { c = glaze; gloss = 1.0; }
    if (d < 0.040) { c = wine; gloss = 0.8; }
    if (abs(length(q - vec2(0.0, -0.015)) - 0.066) < 0.008) c = glaze;
    if (abs(y - 2.49) < 0.007 || abs(y - 2.855) < 0.007) c = glaze;
  } else if (y >= 2.90 && y < 2.92) { c = clay; gloss = 0.3; }
  if (y > 2.92 && rad < 0.45) { c = glaze * 0.35; gloss = 0.15; }
  if (y > 3.172 && rad > 0.47 && rad < 0.58) { c = clay; gloss = 0.3; }
  return vec4(c, gloss);
}

vec3 panel(sampler2D tx, vec2 q, vec2 fw) {
  vec3 s = vec3(0.0);
  for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++)
    s += textureLod(tx, q + (vec2(i, j) - 1.0) / 3.0 * fw, 0.0).rgb;
  return s / 9.0;
}

vec3 backdrop(vec3 ro, vec3 rd, vec2 sp) {
  float time = P1.y;
  vec3 p = ro + rd * ((-4.5 - ro.z) / rd.z);
  vec3 c = vec3(0.010, 0.007, 0.009);
  float w = 1.1 + max(4.6 - p.y, 0.0) * 0.36;
  float cone = exp(-pow(abs(p.x) / w, 4.0)) * smoothstep(-2.5, 4.5, p.y);
  c += vec3(0.085, 0.052, 0.028) * cone * (0.75 + 0.5 * fbm(vec2(p.x * 0.7, p.y * 0.25 - time * 0.05)));
  c += vec3(0.17, 0.075, 0.025) * exp(-length((p.xy - vec2(0.0, 1.7)) * vec2(0.62, 0.55)));
  // a colonnade lost in the dark
  float cx = abs(p.x) - 4.6;
  float col = smoothstep(0.62, 0.56, abs(mod(cx + 1.35, 2.7) - 1.35)) * step(-0.8, cx);
  float flute = 0.6 + 0.4 * abs(sin(mod(cx + 1.35, 2.7) * 17.0));
  c += vec3(0.030, 0.017, 0.012) * col * flute * smoothstep(7.5, 0.5, p.y) * smoothstep(-4.0, 0.0, p.y);
  c *= 0.9 + 0.2 * fbm(p.xy * 1.9);
  return c;
}

float motes(vec2 sp, float layer) {
  float time = P1.y;
  vec2 g = sp * (9.0 + layer * 6.0) * (1.0 + (4.5 - P0.x) * 0.06);
  g += vec2(sin(time * 0.21 + layer * 2.0) * 0.5, -time * (0.16 + 0.07 * layer));
  vec2 i = floor(g), f = fract(g) - 0.5;
  vec2 h = h22(i + layer * 31.0);
  vec2 off = (h - 0.5) * 0.7 + vec2(sin(time * 0.8 + h.x * 20.0), cos(time * 0.6 + h.y * 20.0)) * 0.1;
  float size = 0.018 + 0.035 * h.y * h.y;
  return step(0.72, h.x) * smoothstep(size, 0.0, length(f - off)) * (0.5 + 0.5 * sin(time * 1.7 + h.y * 30.0));
}

void main() {
  P0 = texelFetch(parTex, ivec2(0, 0), 0);
  P1 = texelFetch(parTex, ivec2(1, 0), 0);
  float k = P1.x, ASP = P1.z;
  float hh = P0.x * 0.5;
  vec2 s = uv * 2.0 - 1.0;
  vec3 ro = vec3(0.0, P0.y + P0.z, 11.0);
  vec3 target = vec3(s.x * hh * ASP, P0.y + s.y * hh, 1.08);
  vec3 rd = normalize(target - ro);
  vec3 c = backdrop(ro, rd, s);
  float t = 7.0, id = 0.0;
  for (int i = 0; i < 130; i++) {
    vec3 p = ro + rd * t;
    vec2 m = map(p);
    if (m.x < 0.0007) { id = m.y; break; }
    t += m.x * 0.85;
    if (t > 17.0) break;
  }
  vec2 gx = dFdx(uv), gy = dFdy(uv);
  if (id > 0.5) {
    vec3 p = ro + rd * t;
    vec3 n = normalAt(p);
    vec3 o = toObj(p);
    vec3 L1 = normalize(vec3(-0.62, 0.62, 0.62)), L2 = normalize(vec3(0.92, 0.15, -0.05));
    float k1 = max(dot(n, L1), 0.0), k2 = max(dot(n, L2), 0.0);
    float fres = pow(1.0 - max(dot(n, -rd), 0.0), 3.0);
    vec3 R = reflect(rd, n);
    float az = atan(R.x, R.z), el = asin(clamp(R.y, -1.0, 1.0));
    float box1 = smoothstep(0.16, 0.07, abs(az + 0.95 + 0.1 * el)) * smoothstep(-0.35, -0.1, el) * smoothstep(0.95, 0.6, el);
    float box2 = smoothstep(0.07, 0.02, abs(az - 1.30)) * smoothstep(-0.2, 0.0, el) * smoothstep(0.8, 0.5, el);
    float top = smoothstep(0.72, 0.95, R.y);
    vec3 alb; float gloss; vec3 raw = vec3(0.0); bool painted = false;
    if (id < 2.5) {
      vec4 pt = vec4(vec3(0.034, 0.021, 0.017), 1.0);
      if (id < 1.5) {
        pt = paint(o);
        float th = atan(o.x, o.z);
        float thb = atan(-o.x, -o.z);
        for (int side = 0; side < 2; side++) {
          float a = side == 0 ? th : thb;
          if (abs(a) > 1.45 || length(o.xz) < 0.6) continue;
          vec2 q = vec2(a / THETA + 0.5, o.y - 1.05);
          if (side == 0) q = mix(q, uv, k);
          vec2 over = max(-q, q - 1.0) * vec2(1.78, 1.0);
          float e = max(over.x, over.y);
          if (e <= 0.0) {
            // footprint of one pixel on the painting
            float sc = hh / 0.505;
            vec2 fw = vec2(gx.x, gy.y) * mix(vec2(sc / max(cos(a), 0.3), sc), vec2(1.0), side == 0 ? k : 0.0);
            vec3 tx = side == 0 ? panel(panelA, q, abs(fw) * 2.0) : panel(panelB, q, abs(fw) * 2.0);
            pt = vec4(tx, 0.55);
            if (side == 0) { raw = tx; painted = true; }
          } else if (e < 0.018) pt = vec4(0.77, 0.355, 0.135, 0.3);
          else if (e < 0.034) pt = vec4(0.40, 0.05, 0.035, 0.7);
          else if (e < 0.075 && abs(fract((q.x * 1.78 + q.y) * 22.0) - 0.5) < 0.22 && abs(e - 0.054) < 0.011) pt = vec4(0.77, 0.355, 0.135, 0.3);
        }
      }
      alb = pt.rgb; gloss = pt.a;
    } else {
      float vein = pow(1.0 - abs(fbm(vec2(atan(p.x, p.z) * 1.4 + p.y, p.y * 1.9) * 1.7) - 0.5) * 2.0, 14.0);
      alb = vec3(0.028, 0.025, 0.028) + vec3(0.16, 0.13, 0.10) * vein;
      if (p.y > -0.17 && p.y < -0.11) alb = vec3(0.55, 0.36, 0.10);
      gloss = 0.55;
    }
    vec3 light = vec3(0.30, 0.27, 0.27) + vec3(1.12, 0.97, 0.78) * k1 + vec3(0.16, 0.23, 0.40) * k2;
    vec3 lit = alb * light;
    if (id > 2.5 && n.y > 0.7) {
      float rr = length(p.xz);
      lit = alb * (0.4 + 2.6 * exp(-rr * rr * 0.9)) * vec3(1.2, 1.0, 0.75);
      lit *= 0.25 + 0.75 * smoothstep(0.45, 0.95, rr);
    }
    if (id < 2.5) lit *= 0.62 + 0.38 * smoothstep(-0.1, 0.75, p.y);
    lit += vec3(1.0, 0.93, 0.80) * (box1 * 0.20 + box2 * 0.12 + top * 0.08) * gloss * (0.35 + 0.65 * smoothstep(0.0, 0.5, fres + 0.12));
    lit += vec3(1.0, 0.92, 0.75) * pow(max(dot(R, L1), 0.0), 55.0) * 0.30 * gloss;
    lit += vec3(0.62, 0.27, 0.08) * fres * 0.42 * (0.35 + 0.65 * step(0.0, p.x)) * (0.4 + 0.6 * gloss);
    vec3 hi = max(lit - 0.78, 0.0);
    lit = min(lit, vec3(0.78)) + 0.22 * (1.0 - exp(-hi / 0.30));
    c = painted ? mix(lit, raw, smoothstep(0.0, 1.0, k)) : mix(lit, lit * 0.0, 0.0);
  }
  float beam = exp(-pow(abs(s.x * ASP) / (0.55 + (1.0 - s.y) * 0.30), 4.0));
  float dust = motes(s * vec2(ASP, 1.0), 0.0) + motes(s * vec2(ASP, 1.0), 1.0) * 0.7 + motes(s * vec2(ASP, 1.0), 2.0) * 0.5;
  c += vec3(1.25, 0.85, 0.45) * dust * (0.18 + 0.82 * beam) * 0.75 * (1.0 - k);
  c += vec3(0.020, 0.012, 0.006) * beam * smoothstep(-0.4, 1.0, s.y) * (1.0 - k);
  fragColor = vec4(c, 1.0);
}
"""

VFINAL = """
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void main() {
  vec2 d = uv - 0.5;
  float free_ = 1.0 - uA.y;
  vec3 c = textureLod(hdr, uv, 0.0).rgb + textureLod(bloom, uv, 0.0).rgb * uA.x * free_;
  c *= 1.0 - 0.50 * free_ * smoothstep(0.14, 0.66, dot(d, d));
  c += (h12(gl_FragCoord.xy + uA.z * 71.3) - 0.5) * 0.022 * free_;
  vec4 tx = textureLod(text, uv, 0.0);
  c = mix(c, tx.rgb, clamp(tx.a * uA.w, 0.0, 1.0));
  fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
"""


def hermite(t, t0, t1, p0, v0, p1, v1):
    T = t1 - t0
    u = float(np.clip((t - t0) / T, 0, 1))
    return ((2 * u ** 3 - 3 * u * u + 1) * p0 + (u ** 3 - 2 * u * u + u) * T * v0
            + (-2 * u ** 3 + 3 * u * u) * p1 + (u ** 3 - u * u) * T * v1)


PHI0, SPIN = -.66, .55


def state(t):
    """Camera and vase pose: view height, target height, camera lift, rotation, flatten, title."""
    e = core.ease
    if t < 43:
        phi = hermite(t, 0.0, 2.4, PHI0, SPIN, 0.0, 0.0)
        wide = 4.55 - .55 * e(0.0, 2.4, t)
        z = e(2.15, 6.15, t)
        h = wide * (1.01 / wide) ** z
        ty = core.lerp(1.63, 1.55, z)
        lift = core.lerp(1.15, 0.0, e(1.6, 5.6, t))
        k = e(5.15, 6.45, t)
        text = ("t1", 1.0 - e(3.7, 4.5, t))
    else:
        k = 1.0 - e(80.93, 82.05, t)
        z = e(80.95, 83.7, t)
        h = 1.01 * (4.55 / 1.01) ** z
        ty = core.lerp(1.55, 1.63, z)
        lift = core.lerp(0.0, 1.15, e(81.2, 83.9, t))
        phi = hermite(t, 82.7, LOOP, 0.0, 0.0, PHI0 + core.PI, SPIN)
        if t < 85.45:
            text = ("t2", e(83.0, 83.7, t) * (1.0 - e(85.0, 85.45, t)))
        else:
            text = ("t1", e(85.45, 85.97, t))
    return h, ty, lift, phi, k, text


class Vase:
    def __init__(self, engine):
        self.e = engine
        F2 = "FLOAT_2D"
        self.sv = gfx.make(FRAG, [(F2, "sdfTex"), (F2, "panelA"), (F2, "panelB"), (F2, "noiseTex"), (F2, "parTex")], [])
        self.sf = gfx.make(VFINAL, [(F2, "hdr"), (F2, "bloom"), (F2, "text")], ["uA"])
        tri = {"pos": [(-1, -1), (3, -1), (-1, 3)]}
        self.bv = batch_for_shader(self.sv, "TRIS", tri)
        self.bf = batch_for_shader(self.sf, "TRIS", tri)
        self.sdf = gfx.tex2d(profile_sdf(), "R16F")
        self.pa = gpu.types.GPUOffScreen(engine.w, engine.h, format="RGBA8")
        self.pb = gpu.types.GPUOffScreen(engine.w, engine.h, format="RGBA8")
        self.still = None

    def panels(self, t):
        e = self.e
        if t < 43:
            e.render(scenes.film(t), to_texture=True, target=self.pa)
            if self.still != "intro":
                e.render(scenes.film(LOOP), to_texture=True, target=self.pb)
                self.still = "intro"
        else:
            e.render(scenes.film(t), to_texture=True, target=self.pa)
            e.render(scenes.film(t - LOOP), to_texture=True, target=self.pb)
            self.still = None

    def render(self, t):
        e = self.e
        self.panels(t)
        h, ty, lift, phi, k, (name, alpha) = state(t)
        vt = t if t < 43 else t - LOOP
        par = gfx.tex2d(np.array([[(h, ty, lift, phi), (k, vt, e.w / e.h, 0)]], np.float32))
        with e.styled.bind():
            gpu.state.blend_set("NONE")
            self.sv.bind()
            for n, tx in (("sdfTex", self.sdf), ("panelA", self.pa.texture_color), ("panelB", self.pb.texture_color), ("noiseTex", e.noise), ("parTex", par)):
                self.sv.uniform_sampler(n, tx)
            self.bv.draw(self.sv)
        e.post()
        with e.out.bind():
            self.sf.bind()
            self.sf.uniform_sampler("hdr", e.hdr.texture_color)
            self.sf.uniform_sampler("bloom", e.ups[0].texture_color)
            self.sf.uniform_sampler("text", e.texts.get(name, e.blank))
            self.sf.uniform_float("uA", (.16, k, (vt * 13.7) % 1.0, alpha))
            self.bf.draw(self.sf)
            buf = gpu.state.active_framebuffer_get().read_color(0, 0, e.w, e.h, 4, 0, "UBYTE")
        return np.asarray(buf, np.uint8).reshape(e.h, e.w, 4)[::-1].copy()
