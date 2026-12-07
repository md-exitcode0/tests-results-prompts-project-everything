// One geometry buffer in, many art styles out.
// gTex: r = material id, g = shade, b = depth (0 near .. 1 far), a = part id

#define SKYM 0
#define SKIN 1
#define SKINF 2
#define BRONZE 3
#define RED 4
#define CLOTH 5
#define HAIR 6
#define WOOD 7
#define STONE 8
#define INCISE 9
#define WHITE 10
#define WATER 11
#define WATER2 12
#define SAIL 13
#define SHIELD 14
#define EMBLEM 15
#define SCALES 16
#define ROCK 17
#define GOLD 18
#define BLOOD 19
#define MOON 20
#define GROUND 21
#define BLADE 22
#define GIANT 23
#define IRIS 24
#define FARM 25
#define WOOL 26
#define ROPE 27
#define TUNIC 28
#define BLACKM 29
#define WOOD2 30
#define FOAM 31

vec4 par(int i) { return texelFetch(parTex, ivec2(i, 0), 0); }
vec4 G; // camera
float T, ASP;
ivec2 SZ;

bool SB; vec4 P3, P5;
void use(bool b) { SB = b; G = par(b ? 10 : 0); P3 = par(b ? 11 : 3); P5 = par(b ? 12 : 5); }
vec4 gb(vec2 uv) {
  ivec2 q = clamp(ivec2(uv * vec2(SZ)), ivec2(0), SZ - 1);
  return SB ? texelFetch(gTex2, q, 0) : texelFetch(gTex, q, 0);
}
vec4 fxs(vec2 uv) { return SB ? textureLod(fxTex2, uv, 0.0) : textureLod(fxTex, uv, 0.0); }
int matAt(vec2 uv) { return int(gb(uv).r + 0.5); }
vec3 pal(int s, int m) { return texelFetch(palTex, ivec2(m, s), 0).rgb; }

float vn(vec2 p) {
  vec2 i = floor(p), f = p - i;
  f = f * f * (3.0 - 2.0 * f);
  return textureLod(noiseTex, (mod(i, 256.0) + f + 0.5) / 257.0, 0.0).r;
}
float fbm(vec2 p) {
  float a = 0.5, s = 0.0;
  for (int k = 0; k < 5; k++) { s += a * vn(p); p = p * 2.07 + vec2(13.1, 7.7); a *= 0.5; }
  return s / 0.97;
}
vec2 h22(vec2 p) {
  vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
  q += dot(q, q.yzx + 33.33);
  return fract((q.xx + q.yz) * q.zy);
}

vec2 toWorld(vec2 uv) {
  vec2 p = vec2((uv.x * 2.0 - 1.0) * ASP, uv.y * 2.0 - 1.0) * G.z * 0.5;
  float c = cos(G.w), s = sin(G.w);
  return vec2(c * p.x - s * p.y, s * p.x + c * p.y) + G.xy;
}
vec2 toUV(vec2 w) {
  vec2 p = w - G.xy;
  float c = cos(G.w), s = sin(G.w);
  p = vec2(c * p.x + s * p.y, -s * p.x + c * p.y) / (G.z * 0.5);
  return vec2(p.x / ASP, p.y) * 0.5 + 0.5;
}

// difference of part between a pixel and its neighbours: x = silhouette, y = inner line
vec2 edges(vec2 uv, float r) {
  vec4 c = gb(uv);
  float sil = 0.0, inner = 0.0;
  vec2 px = r / vec2(SZ);
  for (int k = 0; k < 8; k++) {
    float a = float(k) * 0.785398;
    vec4 n = gb(uv + vec2(cos(a), sin(a)) * px);
    bool cb = c.r < 0.5, nb = n.r < 0.5;
    if (cb != nb) sil += 1.0;
    else if (!cb && abs(c.a - n.a) > 0.002 && abs(c.r - n.r) > -1.0) inner += 1.0;
  }
  return vec2(min(sil / 2.0, 1.0), min(inner / 2.0, 1.0));
}
// lit edge: is the pixel a step towards the light empty or much farther away
float rimAt(vec2 uv, vec2 L, float r) {
  vec4 c = gb(uv);
  if (c.r < 0.5) return 0.0;
  float s = 0.0;
  for (int k = 1; k <= 3; k++) {
    vec4 n = gb(uv + L * r * float(k) / 3.0 / vec2(SZ));
    if (n.r < 0.5 || n.b > c.b + 0.12) s += 0.3334;
  }
  return s;
}

float meander(vec2 p) {
  // Greek key, one cell = 6 x 7 units
  int x = int(floor(mod(p.x, 6.0))), y = int(floor(p.y));
  if (y == 0 || y == 6) return 1.0;
  if (y == 5) return x < 5 ? 1.0 : 0.0;
  if (y == 4) return x == 4 ? 1.0 : 0.0;
  if (y == 3) return (x == 1 || x == 2 || x == 4) ? 1.0 : 0.0;
  if (y == 2) return (x == 1 || x == 4) ? 1.0 : 0.0;
  if (y == 1) return (x >= 1 && x <= 4) ? 1.0 : 0.0;
  return 0.0;
}

// ----------------------------------------------------------- 0 and 1: pottery
vec3 pottery(vec2 uv, bool redFig) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 clay = vec3(0.77, 0.355, 0.135);
  float mott = fbm(w * 0.55 + 4.0);
  clay *= 0.80 + 0.40 * mott;
  clay *= 1.0 - 0.17 * step(0.77, vn(w * 31.0)) - 0.05 * vn(vec2(w.x * 0.7, w.y * 55.0));
  vec3 glaze = vec3(0.036, 0.022, 0.018) + vec3(0.05, 0.028, 0.016) * pow(fbm(w * 0.9 + 21.0), 3.0) * 2.0;
  vec3 cream = vec3(0.90, 0.80, 0.58) * (0.9 + 0.18 * vn(w * 9.0));
  vec3 wine = vec3(0.36, 0.045, 0.035) * (0.85 + 0.3 * vn(w * 7.0));
  vec3 bg = redFig ? glaze : clay;
  vec3 c = bg;
  if (m != SKYM) {
    vec3 body = redFig ? clay : glaze;
    c = body;
    if (m == SKINF || m == WHITE || m == FOAM || m == MOON || m == EMBLEM || m == IRIS) c = cream;
    if (m == RED || m == BLOOD) c = wine;
    if (m == GOLD || m == CLOTH) c = redFig ? wine * 1.25 : wine * 1.05;
    if (m == INCISE) c = redFig ? glaze : clay;
    if (m == HAIR || m == BLACKM) c = glaze;
    if (redFig) {
      if (m == SHIELD || m == WOOD2) c = glaze * 1.6;
      if (m == BRONZE) c = clay * 0.82;
      if (m == BLADE || m == EMBLEM) c = cream;
    }
    if (m == WATER) c = mix(body, bg, 0.14);
    if (m == STONE && !redFig) c = mix(glaze, clay, 0.48);
    if (m == INCISE && g.b > 0.2) c = redFig ? clay : glaze;
    float fade = clamp(g.b * 2.1 - 0.04, 0.0, 0.84);
    if (m == FARM) fade = max(fade, 0.72);
    c = mix(c, bg, fade);
    if (m == SAIL && !redFig) c = cream * 0.92;
    vec2 e = edges(uv, 3.2);
    if (e.y > 0.5 && m != INCISE && g.b < 0.3) c = redFig ? glaze : mix(clay, c, 0.12);
    if (e.x > 0.5 && redFig) c = mix(c, glaze, 0.35);
  }
  // flames are painted on in added red and white
  float fl = f.r + 0.12 * (vn(w * 6.0 + vec2(0.0, -T * 4.0)) - 0.5);
  if (fl > 0.16 && (m == SKYM || g.b > 0.12)) {
    c = redFig ? clay : wine;
    if (fl > 0.55) c = redFig ? cream : clay * 1.12;
    if (fl > 1.05) c = cream;
    if (abs(fl - 0.20) < 0.035 || abs(fl - 0.55) < 0.022) c = redFig ? glaze : cream;
  }
  if (f.g > 0.12) c = mix(c, redFig ? cream * 0.45 : mix(clay, glaze, 0.45), step(0.3, f.g + 0.25 * (fbm(w * 2.0 - T * 0.3) - 0.5)) * 0.42);
  if (f.a > 0.3) c = cream;
  if (f.b > 0.35) c = mix(c, cream, 0.75);

  // painted borders that travel with the scene
  float bh = 0.082;
  float edgeY = min(uv.y, 1.0 - uv.y);
  if (edgeY < bh + 0.018) {
    vec2 q = vec2((uv.x * ASP * G.z * 0.5 + G.x * 0.5 * G.z / G.z) * 2.0, 0.0);
    float unit = bh * 0.76 / 7.0;
    float xx = (uv.x * ASP + G.x * 2.0 / G.z * 0.35) / unit;
    float yy = (edgeY - bh * 0.12) / unit;
    c = redFig ? glaze : clay;
    if (yy >= 0.0 && yy < 7.0 && meander(vec2(xx, yy)) > 0.5) c = redFig ? clay : glaze;
    if (edgeY > bh && edgeY < bh + 0.006) c = redFig ? clay : glaze;
    if (edgeY > bh + 0.010 && edgeY < bh + 0.018) c = wine;
    c *= 0.86 + 0.28 * mott;
  }
  return c * (0.9 + 0.12 * vn(uv * vec2(900.0, 500.0)));
}

// ----------------------------------------------------------- 2: cinematic fire
vec3 cineSky(vec2 uv) {
  vec4 p5 = P5;
  vec2 w = toWorld(uv);
  float h = uv.y - p5.x;
  vec3 top = vec3(0.006, 0.004, 0.018), mid = vec3(0.115, 0.018, 0.030), low = vec3(0.95, 0.235, 0.030);
  vec3 c = mix(low, mid, smoothstep(-0.02, 0.30, h));
  c = mix(c, top, smoothstep(0.22, 0.78, h));
  float d = length((uv - vec2(p5.y, p5.x)) * vec2(ASP * 0.75, 1.6));
  c += vec3(1.5, 0.52, 0.10) * exp(-d * 3.4) * P3.w;
  float s = fbm(vec2(w.x * 0.075 - T * 0.10, w.y * 0.16 - T * 0.07));
  float s2 = fbm(vec2(w.x * 0.19 + 9.0 - T * 0.2, w.y * 0.30 - T * 0.2) + s * 2.0);
  float cloud = smoothstep(0.42, 0.72, s2);
  c = mix(c, vec3(0.020, 0.007, 0.012) + low * 0.20 * smoothstep(0.55, 0.0, h) * (1.0 - s), cloud * 0.80);
  vec2 sc = floor(uv * vec2(420.0, 236.0));
  vec2 hh = h22(sc);
  c += step(0.9955, hh.x) * hh.y * smoothstep(0.35, 0.75, h) * (1.0 - cloud) * 0.9;
  return c;
}

vec3 cinematic(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 c;
  vec3 sky = cineSky(uv);
  if (m == SKYM) c = sky;
  else if (m == MOON) c = vec3(2.6, 1.5, 0.8) * (0.75 + 0.35 * fbm(w * 1.4));
  else {
    vec3 a = pal(2, m);
    float tex = 0.75 + 0.5 * fbm(w * 2.3);
    c = a * 0.20 * tex + a * vec3(0.10, 0.06, 0.09) * smoothstep(0.2, 0.9, uv.y);
    // the whole city is a furnace behind them
    c += a * vec3(0.95, 0.30, 0.07) * exp(-max(w.y, 0.0) * 0.30) * P3.w * 0.42 * (0.65 + 0.7 * fbm(vec2(w.x * 0.35 - T * 0.9, w.y * 0.4 - T * 1.4)));
    // fire bouncing up from below
    c += a * vec3(0.55, 0.16, 0.035) * 0.55 * smoothstep(0.75, 0.0, uv.y) * tex * (0.8 + 0.4 * vn(vec2(T * 7.0, 3.0)));
    vec2 L = normalize(vec2(P3.x, P3.y));
    float rim = rimAt(uv, L, 13.0);
    c += vec3(2.6, 0.85, 0.17) * rim * (0.45 + 1.1 * a) * (1.0 - g.b * 0.65) * (0.55 + 0.45 * P3.w);
    float rim2 = rimAt(uv, -L, 6.0);
    c += vec3(0.07, 0.13, 0.30) * rim2 * (0.6 + a);
    vec2 e = edges(uv, 2.5);
    if (m == INCISE) c = a * 0.10 + vec3(0.24, 0.07, 0.015);
    else if (e.y > 0.5) c *= 0.45;
    if (m == BRONZE || m == GOLD || m == BLADE) {
      float sp = pow(vn(w * 7.0 + 3.0), 3.0);
      c += vec3(1.0, 0.43, 0.09) * sp * 0.85 * (1.0 - g.b);
    }
    if (m == IRIS) c = vec3(3.0, 1.4, 0.2);
    c = mix(c, sky * 0.82 + vec3(0.02, 0.004, 0.0), clamp(g.b * 1.22, 0.0, 0.94));
  }
  float flick = vn(w * 4.5 + vec2(0.0, -T * 6.0));
  float fl = 1.22 * (1.0 - exp(-f.r * (0.72 + 0.56 * flick) * 0.85));
  c += vec3(2.1, 0.46, 0.032) * pow(fl, 1.9) * 1.05 + vec3(2.1, 1.55, 0.55) * pow(max(fl - 0.76, 0.0), 2.0) * 3.0;
  float sm = clamp(f.g * (0.45 + 1.1 * fbm(w * 1.1 - vec2(T * 0.35, T * 0.7))), 0.0, 0.93);
  c = mix(c, vec3(0.032, 0.014, 0.014) + vec3(0.30, 0.07, 0.01) * smoothstep(0.65, 0.0, uv.y), sm);
  c += vec3(3.4, 1.35, 0.25) * f.a + vec3(0.35, 0.75, 1.9) * f.b;
  // ground haze
  c += vec3(0.20, 0.045, 0.008) * fbm(vec2(w.x * 0.45 - T * 0.5, w.y * 1.5)) * smoothstep(1.6, -0.2, w.y);
  return c;
}

// ----------------------------------------------------------- 3: woodblock print
vec3 ukiyo(vec2 uv) {
  vec2 wob = (vec2(vn(uv * 180.0), vn(uv * 180.0 + 31.0)) - 0.5) * 0.0016;
  vec4 g = gb(uv + wob);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 paper = vec3(0.855, 0.775, 0.600);
  float fib = vn(uv * vec2(1300.0, 170.0)) * 0.5 + vn(uv * vec2(210.0, 900.0)) * 0.5;
  vec3 c = paper;
  float h = uv.y - P5.x;
  c = mix(c, vec3(0.80, 0.48, 0.36), smoothstep(0.16, 0.0, abs(h - 0.04)) * 0.65);
  c = mix(c, vec3(0.20, 0.30, 0.40), smoothstep(0.26, 0.62, h + 0.07 * fbm(uv * vec2(3.0, 9.0) + T * 0.05)));
  c = mix(c, vec3(0.020, 0.052, 0.135), smoothstep(0.78, 0.99, uv.y + 0.02 * fbm(uv * vec2(9.0, 3.0))));
  // streaked rain and cloud bands
  float cl = fbm(vec2(w.x * 0.10 - T * 0.25, w.y * 0.62));
  if (h > 0.12 && cl > 0.56) c = mix(c, vec3(0.13, 0.16, 0.22), 0.75 * smoothstep(0.56, 0.60, cl));
  if (h > 0.12 && abs(cl - 0.555) < 0.006) c = paper * 0.96;
  vec2 rr = vec2(w.x + w.y * 0.42, w.y) * vec2(9.0, 0.55) + vec2(0.0, T * 9.0);
  c = mix(c, vec3(0.08, 0.10, 0.17), step(0.80, vn(rr)) * 0.28 * P5.w);
  if (m != SKYM) {
    c = pal(3, m);
    if (m == WATER || m == WATER2) {
      float band = fbm(w * vec2(0.8, 2.2) + vec2(T * 0.3, 0.0));
      c = mix(c, c * 1.55 + vec3(0.02, 0.05, 0.06), step(0.54, band) * 0.6);
    }
    if (m == ROCK) c *= 0.7 + 0.6 * step(0.5, fbm(w * 1.4));
    if (m == SAIL) c *= 0.94 + 0.12 * step(0.5, fract(w.x * 1.6));
    if (m == SCALES) {
      vec2 q = w * 7.0; q.x += step(1.0, mod(q.y, 2.0)) * 0.5;
      float d = length(fract(q) - vec2(0.5, 0.15));
      c *= 1.0 - 0.45 * smoothstep(0.07, 0.0, abs(d - 0.48));
    }
    if (g.b > 0.12) c = mix(c, mix(paper, vec3(0.22, 0.31, 0.40), 0.7), clamp(g.b * 1.05, 0.0, 0.88));
    if (m == RED && g.b > 0.9) c = vec3(0.76, 0.16, 0.07) * (0.9 + 0.2 * fbm(w * 1.2));
  }
  vec2 e = edges(uv + wob, 3.4);
  float ink = max(e.x, e.y * 0.85);
  if (ink > 0.4 && m != WATER && m != FOAM) c = mix(c, vec3(0.035, 0.030, 0.050), ink * (1.0 - g.b * 0.75));
  if (ink > 0.4 && (m == WATER || m == FOAM)) c = mix(c, vec3(0.03, 0.09, 0.19), 0.8 * (1.0 - g.b * 0.7));
  if (f.a > 0.22) c = vec3(0.93, 0.89, 0.78);
  if (f.r > 0.25) c = mix(vec3(0.70, 0.12, 0.05), vec3(0.95, 0.55, 0.12), step(0.7, f.r));
  c = mix(c, vec3(0.17, 0.18, 0.23), clamp(f.g, 0.0, 0.7) * step(0.45, fbm(w * 1.6 - T * 0.2) + f.g * 0.3));
  c = mix(c, vec3(0.88, 0.93, 0.95), clamp(f.b * 1.2, 0.0, 1.0));
  c *= 0.87 + 0.19 * fib + 0.07 * vn(w * 1.9);
  return c;
}

// ----------------------------------------------------------- 4: engraving
vec3 engraving(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 paper = vec3(0.835, 0.755, 0.585) * (0.88 + 0.2 * fbm(uv * vec2(5.0, 3.0)));
  vec3 ink = vec3(0.045, 0.030, 0.022);
  vec2 lc = vec2(P3.z, P5.z);
  float glow = exp(-length((uv - lc) * vec2(ASP, 1.0)) * 2.4);
  float lum;
  if (m == SKYM) lum = 0.075 + 0.55 * glow + 0.12 * fbm(w * 0.5);
  else {
    lum = dot(pal(4, m), vec3(0.333));
    lum *= 0.55 + 0.75 * fbm(w * 1.5 + 11.0);
    vec2 L = normalize((lc - uv) * vec2(ASP, 1.0) + 1e-4);
    if (m == GIANT) lum = lum * 1.22 + 0.05;
    lum += rimAt(uv, L, 30.0) * 0.72 + rimAt(uv, L, 9.0) * 0.45;
    lum = lum * (0.88 + 1.22 * glow) + 0.075;
    lum = mix(lum, 0.30, g.b * 0.7);
  }
  lum += f.r * 1.2 + f.a + f.b * 0.8;
  lum *= 1.0 - 0.55 * f.g;
  float d = clamp(1.0 - lum, 0.0, 1.0);
  vec2 s = gl_FragCoord.xy;
  float wob = (vn(s * 0.018) - 0.5) * 9.0 + (m == SKYM ? fbm(w * 0.6) * 22.0 : 0.0);
  float ang = m == SKYM ? 0.20 : 0.72 + float(m) * 0.47;
  float a1 = abs(fract((s.x * sin(ang) + s.y * cos(ang) + wob) / 11.0) - 0.5) * 2.0;
  float a2 = abs(fract((s.x * sin(ang + 1.35) + s.y * cos(ang + 1.35) + wob) / 11.0) - 0.5) * 2.0;
  float a3 = abs(fract((s.x * sin(ang - 0.7) + s.y * cos(ang - 0.7) - wob) / 8.0) - 0.5) * 2.0;
  float k = smoothstep(-0.16, 0.16, d * 1.25 - a1);
  if (d > 0.46) k = max(k, smoothstep(-0.18, 0.18, (d - 0.46) * 1.9 - a2));
  if (d > 0.72) k = max(k, smoothstep(-0.2, 0.2, (d - 0.72) * 3.1 - a3));
  vec3 c = mix(paper, ink, k);
  vec2 e = edges(uv, 2.4);
  if (max(e.x, e.y) > 0.5) c = mix(c, ink, 0.90);
  if (m == INCISE) c = lum > 0.2 ? paper : ink;
  // hand tinted: firelight warms the plate, the shadows stay cold
  c *= mix(vec3(0.86, 0.95, 1.12), vec3(1.34, 0.93, 0.58), smoothstep(0.03, 0.62, glow));
  if (m == IRIS) c = vec3(0.72, 0.07, 0.03) * (0.8 + 0.5 * vn(w * 9.0));
  if (m == RED || m == BLOOD) c *= vec3(1.15, 0.55, 0.45);
  if (f.r > 0.2) c = mix(c, mix(vec3(0.95, 0.34, 0.05), vec3(1.15, 0.86, 0.36), smoothstep(0.55, 1.5, f.r)), clamp(f.r * 0.95, 0.0, 0.93) * (1.0 - k * 0.38));
  return c;
}

// ----------------------------------------------------------- 5: neon
vec3 neonCol(int m) {
  if (m == RED || m == BLOOD || m == CLOTH) return vec3(3.0, 0.15, 1.1);
  if (m == BRONZE || m == GOLD || m == EMBLEM) return vec3(2.9, 1.7, 0.15);
  if (m == WHITE || m == BLADE || m == FOAM || m == MOON) return vec3(1.8, 2.4, 3.0);
  if (m == STONE || m == ROCK || m == GROUND || m == FARM) return vec3(0.7, 0.2, 2.0);
  return vec3(0.12, 2.2, 2.7);
}
vec3 neon(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec4 f = fxs(uv);
  float h = uv.y - P5.x;
  vec3 c = mix(vec3(0.13, 0.012, 0.16), vec3(0.006, 0.004, 0.035), smoothstep(0.0, 0.6, h));
  vec2 sp = (uv - vec2(0.5, P5.x + 0.24)) * vec2(ASP, 1.0);
  if (length(sp) < 0.23 && (h > 0.2 || fract(h * 34.0) > 0.34 + (0.2 - h) * 2.0))
    c = mix(vec3(1.5, 0.08, 0.5), vec3(1.9, 1.1, 0.1), smoothstep(-0.2, 0.2, sp.y));
  if (h < 0.0) {
    float z = 0.12 / (-h + 0.006);
    float x = (uv.x - 0.5) * ASP * z + G.x * 0.35;
    float lx = smoothstep(0.045 * z, 0.0, abs(fract(x * 2.0) - 0.5) - 0.0);
    float ly = smoothstep(0.10 * z, 0.0, abs(fract(z * 2.2 - T * 0.6) - 0.5));
    c = vec3(0.020, 0.004, 0.045) + vec3(1.2, 0.08, 1.0) * max(lx, ly) * smoothstep(0.0, 0.1, -h);
  }
  if (m != SKYM) {
    vec3 n = neonCol(m);
    c = n * 0.025 + vec3(0.008, 0.004, 0.025);
    vec2 e = edges(uv, 3.4);
    if (e.x > 0.5) c = n * (1.0 - g.b * 0.72);
    else if (e.y > 0.5) c = n * 0.42 * (1.0 - g.b * 0.72);
    if (m == INCISE) c = n * 0.35;
    if (m == IRIS) c = vec3(3.0, 0.3, 0.2);
    c += n * 0.06 * step(0.8, fract(gl_FragCoord.y / 9.0));
  }
  c += vec3(2.4, 0.2, 1.3) * f.r + vec3(0.1, 1.9, 2.6) * (f.a + f.b);
  c = mix(c, vec3(0.05, 0.01, 0.09), f.g * 0.6);
  return c;
}

// ----------------------------------------------------------- 6: red noir
vec3 noir(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 white = vec3(0.90, 0.87, 0.80), blk = vec3(0.012, 0.010, 0.012), red = vec3(0.62, 0.012, 0.012);
  float d = length((uv - vec2(P5.y, 0.56)) * vec2(ASP, 1.0));
  vec3 c = d < 0.34 ? white : red;
  vec2 q = mat2(0.866, -0.5, 0.5, 0.866) * gl_FragCoord.xy / 16.0;
  float dots = length(fract(q) - 0.5);
  if (d >= 0.34) c = mix(c, blk, step(dots, clamp((d - 0.34) * 0.75 + 0.30 * smoothstep(0.55, 0.0, uv.y), 0.0, 0.62)));
  if (d < 0.40 && d >= 0.34) c = mix(red, white, step(dots, (0.40 - d) * 9.0));
  if (m != SKYM) {
    c = blk;
    vec2 L = normalize(vec2(P3.x, P3.y));
    float rim = rimAt(uv, L, 11.0) * (1.0 - step(0.25, g.b));
    if (rim > 0.5) c = white;
    vec2 e = edges(uv, 2.6);
    if (e.y > 0.5 && g.b < 0.2) c = vec3(0.36);
    if (m == INCISE) c = white * 0.7;
    if (m == RED || m == BLOOD || m == CLOTH || m == IRIS) c = red * (e.y > 0.5 ? 0.35 : (rim > 0.5 ? 1.7 : 1.05));
    if (m == WHITE || m == BLADE || m == MOON || m == FOAM) c = white;
    if (m == STONE || m == ROCK) c = mix(blk, white * 0.55, step(dots, 0.16) * step(0.5, fbm(w * 1.3)));
    if (g.b > 0.22) c = mix(blk, red * 0.55, clamp(g.b, 0.0, 1.0) * step(dots, 0.45));
    if (g.b > 0.30 && (m == STONE || m == ROCK)) {
      float dk = 0.10 + 0.42 * smoothstep(0.18, 0.75, length((uv - vec2(0.5, 0.45)) * vec2(ASP, 1.0)) * 0.8);
      c = mix(red * 0.80, blk, step(dots, dk));
    }
    if (g.b > 0.28 && m == INCISE) c = blk;
  }
  if (f.r > 0.3) c = f.r > 0.85 ? white : red * 1.2;
  if (f.a > 0.3) c = white;
  if (f.b > 0.3) c = red * 1.3;
  c = mix(c, blk, step(dots, f.g * 0.5));
  return c * (0.9 + 0.14 * vn(uv * vec2(700.0, 400.0)));
}

// ----------------------------------------------------------- 7: tesserae mosaic
vec3 mosaic(vec2 uv) {
  float cell = G.z / 122.0;
  vec2 w = toWorld(uv);
  vec2 p = w / cell;
  p += (vec2(vn(p * 0.09), vn(p * 0.09 + 41.0)) - 0.5) * 2.2;
  vec2 ip = floor(p);
  float d1 = 9.0, d2 = 9.0;
  vec2 best = ip, bp = p;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 q = ip + vec2(i, j);
    vec2 o = q + 0.5 + (h22(q) - 0.5) * 0.55;
    vec2 dd = abs(p - o);
    float d = max(dd.x, dd.y) * 0.72 + (dd.x + dd.y) * 0.28;
    if (d < d1) { d2 = d1; d1 = d; best = q; bp = o; } else if (d < d2) d2 = d;
  }
  vec2 su = toUV(w + (bp - p) * cell);
  vec4 g = gb(su);
  int m = int(g.r + 0.5);
  vec2 r = h22(best + 3.0);
  vec4 f = fxs(su);
  vec3 c;
  if (m == SKYM) {
    c = vec3(0.60, 0.38, 0.075) * (0.62 + 0.65 * r.x);
    c += vec3(1.6, 1.15, 0.45) * pow(max(sin(r.y * 6.283 + T * 1.7 + best.x * 0.12), 0.0), 18.0) * step(0.55, r.x);
    c *= 0.72 + 0.55 * exp(-length((uv - vec2(0.5, 0.55)) * vec2(1.3, 1.5)) * 1.6);
  } else {
    c = pal(7, m) * (0.74 + 0.52 * r.x);
    if (g.b > 0.2) c = mix(c, vec3(0.45, 0.30, 0.10), clamp(g.b * 0.8, 0.0, 0.7));
    vec2 e = edges(su, 5.0);
    if (e.x > 0.5) c *= 0.30;
    else if (e.y > 0.5 && g.b < 0.15) c *= 0.62;
  }
  if (f.r > 0.25) c = mix(vec3(0.75, 0.13, 0.03), vec3(1.7, 1.0, 0.2), clamp(f.r - 0.4, 0.0, 1.0)) * (0.8 + 0.4 * r.y);
  if (f.a > 0.2 || f.b > 0.3) c = vec3(1.4, 1.35, 1.2);
  float grout = smoothstep(0.02, 0.13, d2 - d1);
  vec2 tilt = h22(best + 9.0) - 0.5;
  c *= 0.93 + 0.55 * dot(tilt, p - bp);
  return mix(vec3(0.075, 0.055, 0.040) * (0.7 + 0.6 * vn(w * 30.0)), c, grout);
}

// ----------------------------------------------------------- 8: marble and gilt
vec3 marble(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 sky = mix(vec3(0.16, 0.34, 0.55), vec3(0.008, 0.030, 0.095), smoothstep(0.1, 0.95, uv.y));
  sky += vec3(0.34, 0.37, 0.42) * pow(fbm(w * vec2(0.18, 0.4) + vec2(T * 0.08, 0.0)), 4.0) * 2.2;
  vec3 c = sky;
  if (m != SKYM) {
    float warp = fbm(w * 1.1);
    float vein = pow(1.0 - abs(sin((w.x * 1.7 + w.y * 2.9) + warp * 11.0 + float(m))), 14.0);
    c = vec3(0.70, 0.68, 0.65) * (0.88 + 0.22 * fbm(w * 4.0));
    c = mix(c, vec3(0.22, 0.23, 0.27), vein * 0.65);
    if (m == HAIR || m == STONE || m == ROCK || m == WOOD2) c *= vec3(0.62, 0.64, 0.70);
    float light = rimAt(uv, normalize(vec2(-0.5, 0.8)), 22.0);
    float shade = rimAt(uv, normalize(vec2(0.6, -0.8)), 28.0);
    c *= 0.78;
    c += vec3(0.38, 0.33, 0.26) * light;
    c = mix(c, c * vec3(0.30, 0.38, 0.55), shade * 0.8);
    if (m == BRONZE || m == GOLD || m == RED || m == EMBLEM || m == BLADE) {
      c = vec3(0.80, 0.50, 0.09) * (0.55 + 0.9 * fbm(w * 5.0)) + vec3(1.5, 1.1, 0.5) * (light * 0.7 + pow(vn(w * 8.0 + T * 0.4), 6.0));
      if (m == RED) c *= vec3(0.78, 0.42, 0.35);
    }
    if (m == BLACKM || m == IRIS) c = vec3(0.02);
    vec2 e = edges(uv, 2.4);
    if (e.y > 0.5 || m == INCISE) c *= 0.52;
    c = mix(c, sky * 1.05, clamp(g.b * 1.1, 0.0, 0.9));
  }
  c += vec3(2.0, 0.8, 0.2) * f.r + vec3(1.5) * f.a + vec3(0.6, 0.9, 1.4) * f.b;
  c = mix(c, vec3(0.45, 0.50, 0.58), f.g * 0.5);
  return c;
}

// ----------------------------------------------------------- 9: gold on black lacquer
vec3 gilt(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec2 q = (uv - vec2(0.5, 0.45)) * vec2(ASP, 1.0);
  float ray = step(0.5, fract(atan(q.y, q.x) * 11.46 + T * 0.12));
  vec3 c = vec3(0.007, 0.006, 0.009) + vec3(0.050, 0.030, 0.006) * ray * smoothstep(0.1, 0.8, length(q));
  c += vec3(0.9, 0.6, 0.15) * smoothstep(0.004, 0.0, abs(fract(length(q) * 7.0) - 0.5) - 0.0) * 0.10;
  if (m != SKYM) {
    float shine = fbm(w * 1.3 + vec2(T * 0.2, 0.0));
    float band = pow(0.5 + 0.5 * sin((w.x + w.y) * 2.1 - T * 2.0 + shine * 3.0), 3.0);
    c = vec3(0.55, 0.33, 0.045) * (0.35 + shine) + vec3(1.2, 0.85, 0.3) * band * 0.55;
    if (m == RED || m == BLOOD || m == CLOTH) c = vec3(0.40, 0.012, 0.016) * (0.6 + shine + band);
    if (m == HAIR || m == WOOD2 || m == STONE || m == ROCK || m == BLACKM) c *= 0.22;
    if (m == SKIN || m == GIANT) c *= vec3(1.08, 1.0, 0.85);
    vec2 e = edges(uv, 2.8);
    if (e.x > 0.5) c = vec3(1.9, 1.35, 0.45);
    if (e.y > 0.5 || m == INCISE) c = vec3(0.012, 0.008, 0.004);
    c *= 1.0 - g.b * 0.8;
    c += vec3(2.6, 2.1, 1.1) * step(0.988, vn(w * 23.0)) * step(0.7, vn(w * 3.0 + T * 3.0));
  }
  c += vec3(2.2, 1.1, 0.2) * f.r + vec3(2.0, 1.7, 0.9) * (f.a + f.b);
  c *= 1.0 - f.g * 0.5;
  return c;
}

// ----------------------------------------------------------- 10: watercolour
vec3 water_(vec2 uv) {
  vec2 d = (vec2(fbm(uv * vec2(28.0, 16.0)), fbm(uv * vec2(28.0, 16.0) + 19.0)) - 0.5) * 0.012;
  vec4 g = gb(uv + d);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv + d * 2.0);
  vec3 paper = vec3(0.925, 0.900, 0.835);
  vec3 c = mix(paper, vec3(0.40, 0.62, 0.76), smoothstep(0.30, 0.9, uv.y + 0.35 * (fbm(uv * 3.0 + 5.0) - 0.5)));
  c = mix(c, vec3(0.93, 0.62, 0.45), smoothstep(0.22, 0.0, abs(uv.y - P5.x - 0.08)) * 0.55 * fbm(uv * 5.0));
  if (m != SKYM) {
    float gran = fbm(w * 3.0 + float(m));
    c = mix(paper, pal(10, m), 0.58 + 0.72 * gran);
    c = mix(c, paper, g.b * 0.7);
  }
  vec2 e = edges(uv + d, 5.0);
  if (max(e.x, e.y) > 0.5) c *= 0.55 + 0.3 * fbm(w * 5.0);
  if (f.r > 0.12) c = mix(c, vec3(0.92, 0.36, 0.08), clamp(f.r, 0.0, 0.85));
  c = mix(c, vec3(0.30, 0.30, 0.36), clamp(f.g, 0.0, 0.65));
  c = mix(c, paper * 1.04, clamp(f.a + f.b, 0.0, 1.0));
  return c * (0.93 + 0.12 * vn(uv * vec2(520.0, 300.0)));
}

// ----------------------------------------------------------- 11: blueprint
vec3 blueprint(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec3 c = vec3(0.012, 0.080, 0.235) * (0.85 + 0.3 * fbm(uv * 6.0));
  vec2 a = abs(fract(w * 2.0) - 0.5), b = abs(fract(w * 0.4) - 0.5);
  c += vec3(0.10, 0.22, 0.40) * (step(0.485, max(a.x, a.y)) * 0.35 + step(0.495, max(b.x, b.y)) * 0.7);
  vec3 line = vec3(0.78, 0.90, 1.0);
  if (m != SKYM) {
    float hatch = step(0.82, fract((gl_FragCoord.x + gl_FragCoord.y * (mod(float(m), 2.0) * 2.0 - 1.0)) / (13.0 + mod(float(m), 5.0) * 3.0)));
    c = mix(c, line, 0.045 + hatch * 0.16 * (1.0 - g.b));
    vec2 e = edges(uv, 2.6);
    if (max(e.x, e.y) > 0.5 || m == INCISE) c = mix(c, line, 0.95 - g.b * 0.6);
  }
  float fr = step(0.12, abs(fract(f.r * 5.0) - 0.5));
  if (f.r > 0.12) c = mix(c, vec3(1.0, 0.62, 0.25), (1.0 - fr) * 0.9);
  c = mix(c, line, clamp(f.a + f.b, 0.0, 1.0));
  vec2 m1 = abs(uv - 0.5) - vec2(0.475, 0.455);
  if (abs(max(m1.x, m1.y)) < 0.0018) c = line;
  return c;
}

// ----------------------------------------------------------- 12: pixel art
vec3 pixelArt(vec2 uv) {
  vec2 res = vec2(224.0, 126.0);
  vec2 ip = floor(uv * res);
  vec2 su = (ip + 0.5) / res;
  vec4 g = gb(su);
  int m = int(g.r + 0.5);
  vec4 f = fxs(su);
  float dith = mod(ip.x + ip.y, 2.0);
  float lv = floor((su.y) * 7.0 + dith * 0.5) / 7.0;
  vec3 c = mix(vec3(0.95, 0.42, 0.18), vec3(0.06, 0.04, 0.20), smoothstep(0.25, 0.9, lv));
  vec2 st = h22(ip);
  if (st.x > 0.992 && su.y > 0.6) c = vec3(1.0, 0.95, 0.8);
  if (m != SKYM) {
    c = pal(12, m);
    if (g.b > 0.2) c = mix(c, vec3(0.28, 0.10, 0.22), clamp(g.b, 0.0, 0.85));
    bool up = matAt(su + vec2(0.0, 1.0) / res) == SKYM;
    bool dn = matAt(su - vec2(0.0, 1.0) / res) == SKYM;
    bool lf = matAt(su - vec2(1.0, 0.0) / res) == SKYM;
    bool rt = matAt(su + vec2(1.0, 0.0) / res) == SKYM;
    if (up) c = c * 1.45 + 0.08;
    else if (dn || lf || rt) c *= 0.35;
  }
  if (f.r > 0.2) c = f.r > 0.9 ? vec3(1.6, 1.4, 0.6) : (f.r > 0.5 ? vec3(1.4, 0.6, 0.05) : vec3(0.75, 0.10, 0.06));
  if (f.a + f.b > 0.25) c = vec3(1.3);
  if (f.g > 0.3 && dith > 0.5) c = vec3(0.2, 0.17, 0.25);
  return c;
}

// ----------------------------------------------------------- 13: pop comic
vec3 pop(vec2 uv) {
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 w = toWorld(uv);
  vec4 f = fxs(uv);
  vec2 q = mat2(0.707, -0.707, 0.707, 0.707) * gl_FragCoord.xy / 22.0;
  float dot_ = length(fract(q) - 0.5);
  vec2 cc = (uv - vec2(0.55, 0.45)) * vec2(ASP, 1.0);
  float burst = step(0.5, fract(atan(cc.y, cc.x) * 4.774 - T * 0.25));
  vec3 c = mix(vec3(1.0, 0.78, 0.03), vec3(0.98, 0.45, 0.02), burst);
  c = mix(c, vec3(0.88, 0.07, 0.20), step(dot_, clamp(length(cc) * 0.55 - 0.1, 0.0, 0.62)));
  if (m != SKYM) {
    c = pal(13, m);
    float sh = rimAt(uv, vec2(0.7, -0.7), 38.0);
    if (sh > 0.4) c = mix(c, c * vec3(0.35, 0.28, 0.62), step(dot_, 0.47));
    float hi = rimAt(uv, vec2(-0.7, 0.7), 12.0);
    if (hi > 0.6) c = mix(c, vec3(1.0), 0.65);
    c = mix(c, vec3(0.35, 0.45, 0.85), clamp(g.b, 0.0, 0.8));
  }
  vec2 e = edges(uv, 5.0);
  if (max(e.x, e.y * (1.0 - step(0.3, g.b))) > 0.5) c = vec3(0.015);
  if (f.r > 0.25) c = f.r > 0.8 ? vec3(1.0, 0.95, 0.2) : vec3(0.98, 0.25, 0.02);
  if (f.a + f.b > 0.25) c = vec3(1.0);
  if (f.g > 0.2) c = mix(c, vec3(0.9), step(dot_, f.g * 0.55));
  return c;
}

// ----------------------------------------------------------- 14: stained glass
vec3 glass(vec2 uv) {
  vec2 w = toWorld(uv);
  vec2 p = w / (G.z / 15.0);
  vec2 ip = floor(p);
  float d1 = 9.0, d2 = 9.0;
  vec2 best = ip;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
    vec2 q = ip + vec2(i, j);
    float d = distance(p, q + 0.5 + (h22(q) - 0.5) * 0.95);
    if (d < d1) { d2 = d1; d1 = d; best = q; } else if (d < d2) d2 = d;
  }
  vec4 g = gb(uv);
  int m = int(g.r + 0.5);
  vec2 r = h22(best + float(m) * 7.0);
  vec4 f = fxs(uv);
  vec3 c;
  if (m == SKYM) c = mix(vec3(0.02, 0.09, 0.42), vec3(0.28, 0.02, 0.30), r.x) * (0.5 + 0.9 * r.y);
  else {
    c = pal(14, m) * (0.62 + 0.8 * r.y);
    c = mix(c, vec3(0.05, 0.08, 0.30), clamp(g.b * 0.9, 0.0, 0.75));
  }
  float light = exp(-length((uv - vec2(0.5, 0.62)) * vec2(1.1, 1.5)) * 1.5);
  c *= 0.45 + 2.1 * light;
  c *= 0.8 + 0.42 * fbm(w * 5.0);
  c += vec3(2.2, 0.9, 0.15) * f.r + vec3(1.6) * (f.a + f.b);
  float lead = smoothstep(0.045, 0.075, d2 - d1);
  if (m != SKYM && g.b < 0.25) lead = mix(1.0, lead, 0.55);
  vec2 e = edges(uv, 6.0);
  lead *= 1.0 - max(e.x, e.y);
  return mix(vec3(0.008), c, lead);
}

vec3 stylize(int s, vec2 uv) {
  if (s == 0) return pottery(uv, false);
  if (s == 1) return pottery(uv, true);
  if (s == 2) return cinematic(uv);
  if (s == 3) return ukiyo(uv);
  if (s == 4) return engraving(uv);
  if (s == 5) return neon(uv);
  if (s == 6) return noir(uv);
  if (s == 7) return mosaic(uv);
  if (s == 8) return marble(uv);
  if (s == 9) return gilt(uv);
  if (s == 10) return water_(uv);
  if (s == 11) return blueprint(uv);
  if (s == 12) return pixelArt(uv);
  if (s == 13) return pop(uv);
  return glass(uv);
}

float axisStyle(int k) {
  vec4 r = par(6 + k / 4);
  return r[k % 4];
}

// the arrow's flight: every axe it threads opens a new world beyond it
vec3 axesColor(vec2 q, int base) {
  vec4 P4 = par(4);
  vec2 w = toWorld(q);
  float u = (w.x - P4.y) / P4.z;
  int k = int(floor(u)) + 1;          // slice 0 lies before the first axe
  int passed = int(floor(P4.w));
  float age = fract(P4.w);
  if (P4.w >= 13.0) { passed = 12; age = 0.999; }
  int s = base;
  if (k >= 1 && k < passed) s = int(axisStyle(min(k, 12) - 1) + 0.5);
  if (passed >= 12 && k >= 12) s = int(axisStyle(11) + 0.5);
  vec2 ring = toUV(vec2(P4.y + P4.z * float(passed - 1), par(9).x));
  float d = length((q - ring) * vec2(ASP, 1.0));
  if (passed >= 1 && k == passed && d < age * 2.4) s = int(axisStyle(passed - 1) + 0.5);
  if (passed >= 12 && P4.w >= 13.0 && k >= 12) s = int(axisStyle(11) + 0.5);
  vec3 col = stylize(s, q);
  int near = int(floor(u + 0.5));
  if (near >= 0 && near < passed && near < 12) {
    float x = (u - float(near)) * P4.z / G.z;
    col = mix(col, vec3(2.4, 1.7, 0.65), exp(-x * x * 260000.0) * 0.95);
    col += vec3(0.7, 0.40, 0.10) * exp(-x * x * 9000.0) * 0.5;
  }
  if (passed >= 1 && P4.w < 13.0 && age < 0.95) {
    col += vec3(3.0, 2.3, 1.2) * exp(-pow((d - age * 0.75) / 0.006, 2.0)) * (1.0 - age) * (1.0 - age);
  }
  return col;
}

vec3 side(bool second, int s, vec2 q) {
  bool dual = par(9).y > 0.5;
  use(second && dual);
  if (!SB && par(4).x > 0.5) return axesColor(q, s);
  return stylize(s, q);
}

void main() {
  use(false);
  vec4 P1 = par(1), P2 = par(2);
  T = P1.x; ASP = P1.y;
  SZ = textureSize(gTex, 0);
  int sa = int(P1.z + 0.5), sb = int(P1.w + 0.5);
  vec3 col;
  float p = P2.y;
  if (p <= 0.0) {
    col = side(false, sa, uv);
  } else if (p >= 1.0) {
    col = side(true, sb, uv);
  } else {
    int type = int(P2.x + 0.5);
    vec2 c = P2.zw;
    vec2 q = (uv - c) * vec2(ASP, 1.0);
    float d = length(q);
    if (type == 1) {            // shockwave
      float R = pow(p, 1.25) * 2.35;
      float x = d - R;
      vec2 dir = q / max(d, 1e-4) / vec2(ASP, 1.0);
      vec2 u2 = uv - dir * 0.045 * exp(-x * x * 280.0) * (1.0 - p);
      col = side(x < 0.0, x < 0.0 ? sb : sa, u2);
      col += vec3(3.2, 2.3, 1.3) * exp(-x * x * 9000.0) * (1.0 - p * 0.7) + vec3(0.9, 0.35, 0.1) * exp(-x * x * 500.0) * (1.0 - p);
    } else if (type == 2) {     // burning through
      float n = fbm(uv * vec2(ASP, 1.0) * 4.2 + 2.0);
      float v = n * 1.05 + d * 0.42;
      float thr = mix(0.18, 1.75, p);
      float x = v - thr;
      col = side(x < 0.0, x < 0.0 ? sb : sa, uv);
      if (x > 0.0) col = mix(col, vec3(0.02, 0.006, 0.002), exp(-x * 24.0) * 0.95);
      col += vec3(3.6, 1.15, 0.12) * exp(-pow(x / 0.017, 2.0)) + vec3(0.9, 0.16, 0.01) * exp(-pow((x + 0.03) / 0.045, 2.0));
    } else if (type == 3) {     // ink flooding the sheet
      float n = fbm(uv * vec2(ASP, 1.0) * 3.4 + 31.0);
      float n2 = fbm(uv * vec2(ASP, 1.0) * 17.0);
      float v = d * 0.62 + n * 0.80 + n2 * 0.18;
      float grow = mix(0.22, 1.95, p);
      float x = v - grow;
      float band = 0.26 * sin(p * 3.14159) + 0.02;
      if (x > 0.0) col = side(false, sa, uv);
      else if (x < -band) col = side(true, sb, uv);
      else col = vec3(0.010, 0.014, 0.035) + 0.03 * n2;
      if (x > 0.0 && x < 0.035) col = mix(col, vec3(0.02, 0.025, 0.05), 0.6 * step(0.52, n2));
    } else if (type == 4) {     // a blade slashes the picture in two
      vec2 nr = normalize(vec2(0.88, 0.47));
      float t0 = dot((uv - 0.5) * vec2(ASP, 1.0), nr);
      float x = t0 - mix(-1.25, 1.25, p);
      col = side(x < 0.0, x < 0.0 ? sb : sa, uv + vec2(-nr.y, nr.x) * 0.025 * exp(-x * x * 90.0));
      col += vec3(2.8, 2.8, 3.0) * exp(-x * x * 14000.0);
    } else if (type == 6) {     // dragged down the whirlpool
      float w = sin(p * 3.14159);
      float fall = exp(-d * 1.35);
      float a = (p < 0.5 ? p : p - 1.0) * 10.5 * fall;
      vec2 qr = vec2(cos(a) * q.x - sin(a) * q.y, sin(a) * q.x + cos(a) * q.y) * (1.0 + 0.55 * w * (1.0 - fall));
      vec2 u2 = c + qr / vec2(ASP, 1.0);
      u2 = abs(mod(u2 + 1.0, 2.0) - 1.0);
      float ang = atan(q.y, q.x);
      float R = smoothstep(0.30, 0.74, p) * 2.6 - 0.14;
      float x = d - R + 0.11 * w * sin(ang * 5.0 + d * 15.0 - p * 22.0);
      col = side(x < 0.0, x < 0.0 ? sb : sa, u2);
      col += vec3(0.85, 0.95, 1.0) * exp(-x * x * 1100.0) * w;
      float arm = pow(max(sin(ang * 4.0 + d * 21.0 - p * 34.0 + 2.0 * fbm(q * 5.0)), 0.0), 14.0);
      col = mix(col, vec3(0.86, 0.90, 0.88), arm * w * 0.55 * smoothstep(1.5, 0.15, d));
      col *= 1.0 - 0.8 * w * exp(-d * d * 55.0);
    } else {                    // iris of light
      float R = pow(p, 1.6) * 2.4;
      float x = d - R + 0.03 * (fbm(uv * 14.0) - 0.5);
      col = side(x < 0.0, x < 0.0 ? sb : sa, uv);
      col += vec3(3.4, 2.2, 0.7) * exp(-pow(x / 0.012, 2.0)) + vec3(1.3, 0.5, 0.08) * exp(-pow(x / 0.07, 2.0));
    }
  }
  fragColor = vec4(max(col, 0.0), 1.0);
}
