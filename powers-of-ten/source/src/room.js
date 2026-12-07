// Scale 5: the 3am bedroom. Laptop (keys fly in and click shut over the motherboard), desk props, bed, shelf,
// window with real refracting rain drops. SDF raymarched, units: metres.
GLSL.room = GLSL.common + `
uniform float uAsm;
uniform sampler2D uScr;
uniform sampler2D uKeys;
const float ZW = 1.675;
float sdBox(vec3 p, vec3 b){ vec3 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0); }
float rbox(vec3 p, vec3 b, float r){ return sdBox(p, b - r) - r; }
float cylY(vec3 p, float r, float h){ vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h); return min(max(d.x, d.y), 0.0) + length(max(d, 0.0)); }
float capsule(vec3 p, vec3 a, vec3 b, float r){ vec3 pa = p - a, ba = b - a; return length(pa - ba*clamp(dot(pa, ba)/dot(ba, ba), 0.0, 1.0)) - r; }
float torusY(vec3 p, float R, float r){ return length(vec2(length(p.xz) - R, p.y)) - r; }
vec2 M(vec2 a, float d, float m){ return d < a.x ? vec2(d, m) : a; }
vec3 lidSpace(vec3 p){ vec3 q = p - vec3(0.0, 0.766, -0.11); return vec3(q.x, q.y*0.96593 - q.z*0.25882, q.y*0.25882 + q.z*0.96593); }
vec3 lidDir(vec3 d){ return vec3(d.x, d.y*0.96593 - d.z*0.25882, d.y*0.25882 + d.z*0.96593); }
vec3 scr(vec2 l, float lod){
  vec2 uv = vec2((l.x + 0.149)/0.298, (l.y - 0.012)/0.192);
  return pow(textureLod(uScr, vec2(uv.x, 1.0 - uv.y), lod).rgb, vec3(2.2));
}
vec2 deskGroup(vec3 p, vec2 r){
  r = M(r, rbox(p - vec3(0.0, 0.73, -0.05), vec3(0.72, 0.02, 0.37), 0.006), 5.0);
  vec3 q = p; q.x = abs(q.x) - 0.66; q.z = abs(q.z + 0.05) - 0.31;
  r = M(r, sdBox(q - vec3(0.0, 0.355, 0.0), vec3(0.018, 0.355, 0.018)), 6.0);
  float base = max(rbox(p - vec3(0.0, 0.758, 0.0), vec3(0.157, 0.008, 0.112), 0.004), -sdBox(p - vec3(0.0, 0.771, 0.0), vec3(0.1515, 0.019, 0.1065)));
  r = M(r, base, 7.0);
  r = M(r, capsule(p, vec3(-0.11, 0.765, -0.111), vec3(0.11, 0.765, -0.111), 0.0045), 7.0);
  r = M(r, rbox(lidSpace(p) - vec3(0.0, 0.108, -0.002), vec3(0.157, 0.108, 0.0032), 0.003), 8.0);
  vec3 mq = p - vec3(0.275, 0.7975, 0.02);
  float mug = max(cylY(mq, 0.041, 0.0475) - 0.002, -cylY(mq - vec3(0.0, 0.012, 0.0), 0.036, 0.05));
  float handle = max(torusY((mq - vec3(0.047, 0.0, 0.0)).xzy, 0.024, 0.006), 0.041 - length(mq.xz));
  r = M(r, min(mug, handle), 9.0);
  r = M(r, cylY(mq - vec3(0.0, 0.03, 0.0), 0.036, 0.002), 10.0);
  r = M(r, cylY(p - vec3(-0.5, 0.758, -0.22), 0.07, 0.008), 11.0);
  r = M(r, capsule(p, vec3(-0.5, 0.76, -0.22), vec3(-0.58, 1.02, -0.27), 0.008), 11.0);
  r = M(r, capsule(p, vec3(-0.58, 1.02, -0.27), vec3(-0.44, 1.16, -0.19), 0.008), 11.0);
  vec3 hq = p - vec3(-0.415, 1.14, -0.175); hq.xy = mat2(0.906, -0.423, 0.423, 0.906)*hq.xy;
  float shade = max(cylY(hq, 0.062 - hq.y*0.35, 0.045), -cylY(hq + vec3(0.0, 0.012, 0.0), 0.052 - hq.y*0.35, 0.045));
  r = M(r, shade*0.8, 11.0);
  r = M(r, length(hq + vec3(0.0, 0.012, 0.0)) - 0.022, 12.0);
  r = M(r, rbox(p - vec3(0.45, 0.792, -0.22), vec3(0.085, 0.042, 0.032), 0.008), 13.0);
  vec3 nq = p - vec3(-0.32, 0.756, 0.1); nq.xz = mat2(0.955, 0.296, -0.296, 0.955)*nq.xz;
  r = M(r, rbox(nq, vec3(0.09, 0.007, 0.12), 0.003), 14.0);
  r = M(r, capsule(nq, vec3(0.04, 0.013, -0.08), vec3(0.01, 0.013, 0.07), 0.005), 15.0);
  r = M(r, rbox(p - vec3(0.34, 0.754, 0.17), vec3(0.037, 0.0045, 0.075), 0.004), 16.0);
  vec3 hp = p - vec3(-0.27, 0.758, -0.24);
  r = M(r, max(torusY(hp, 0.085, 0.01), hp.z), 17.0);
  r = M(r, rbox(vec3(abs(hp.x) - 0.085, hp.y - 0.018, hp.z - 0.01), vec3(0.02, 0.026, 0.038), 0.014), 17.0);
  vec3 pq = p - vec3(0.6, 0.805, -0.26);
  r = M(r, cylY(pq, 0.055 + pq.y*0.15, 0.055) - 0.004, 18.0);
  vec3 lq = pq - vec3(0.0, 0.14, 0.0);
  float a = atan(lq.z, lq.x), sec = floor(a/0.8976 + 0.5), aa = a - sec*0.8976, rr = length(lq.xz);
  vec3 lf = vec3(cos(aa)*rr - 0.07, lq.y - 0.03*h11(sec + 9.0) + rr*rr*5.0 - 0.02, sin(aa)*rr);
  r = M(r, max((length(lf/vec3(0.075, 0.008, 0.028)) - 1.0)*0.008, rr - 0.17)*0.7, 19.0);
  return r;
}
vec2 map(vec3 p){
  vec2 r = vec2(p.y, 1.0);
  r = M(r, p.z + 2.6, 2.0); r = M(r, p.x + 2.0, 2.0); r = M(r, 2.2 - p.x, 2.0); r = M(r, 2.7 - p.y, 3.0);
  r = M(r, max(abs(p.z - ZW) - 0.075, -sdBox(p - vec3(0.0, 1.5, ZW), vec3(0.8, 0.65, 0.3))), 2.0);
  vec3 w = p - vec3(0.0, 1.5, 1.62);
  float fr = max(sdBox(w, vec3(0.82, 0.67, 0.025)), -sdBox(w, vec3(0.765, 0.615, 0.1)));
  fr = min(fr, sdBox(w - vec3(0.0, 0.3, 0.0), vec3(0.8, 0.016, 0.018)));
  fr = min(fr, sdBox(w - vec3(0.47, 0.0, 0.0), vec3(0.016, 0.65, 0.018)));
  r = M(r, fr, 4.0);
  vec3 bw = p - vec3(-0.95, 1.55, -2.585);
  float bf = max(sdBox(bw, vec3(0.67, 0.67, 0.02)), -sdBox(bw, vec3(0.6, 0.6, 0.1)));
  bf = min(bf, min(sdBox(bw, vec3(0.6, 0.012, 0.012)), sdBox(bw, vec3(0.012, 0.6, 0.012))));
  r = M(r, bf, 4.0);
  r = M(r, sdBox(p - vec3(-0.95, 0.89, -2.52), vec3(0.72, 0.018, 0.09)), 4.0);
  vec3 c = vec3(abs(p.x) - 1.12, p.y - 1.45, p.z - 1.5);
  r = M(r, sdBox(c - vec3(0.0, 0.0, sin(p.x*38.0)*0.025), vec3(0.22, 0.95, 0.012))*0.6, 27.0);
  float bd = sdBox(p - vec3(0.0, 0.67, -0.05), vec3(0.76, 0.67, 0.45));
  if (bd < 0.06) r = deskGroup(p, r); else r = M(r, bd, 0.0);
  vec3 b = p - vec3(-1.2, 0.0, -2.0);
  float bb = sdBox(b - vec3(0.0, 0.45, 0.0), vec3(0.9, 0.5, 0.65));
  if (bb < 0.06) {
    r = M(r, rbox(b - vec3(0.0, 0.2, 0.0), vec3(0.82, 0.14, 0.56), 0.02), 21.0);
    float wr = 0.018*sin(b.x*11.0 + 2.0*sin(b.z*7.0))*sin(b.z*9.0 + b.x*3.0) + 0.012*vn(b.xz*9.0);
    r = M(r, (rbox(b - vec3(0.12, 0.39, 0.03), vec3(0.7, 0.075, 0.57), 0.07) - wr)*0.7, 22.0);
    r = M(r, rbox(b - vec3(-0.6, 0.49, -0.08), vec3(0.19, 0.065, 0.33), 0.06), 23.0);
    r = M(r, rbox(b - vec3(-0.84, 0.55, 0.0), vec3(0.035, 0.45, 0.58), 0.01), 21.0);
  } else r = M(r, bb, 0.0);
  vec3 s = p - vec3(1.15, 1.55, -2.47);
  float sb = sdBox(s, vec3(0.75, 0.55, 0.16));
  if (sb < 0.06) {
    float sid = clamp(floor(s.y/0.5 + 0.5), -1.0, 1.0), sy = s.y - 0.5*sid;
    r = M(r, max(sdBox(vec3(s.x, sy + 0.16, s.z), vec3(0.72, 0.016, 0.13)), sdBox(s, vec3(0.74, 0.56, 0.15))), 24.0);
    float cell = floor(s.x/0.055), hh = h12(vec2(cell, sid*7.0)), bx = s.x - (cell + 0.5)*0.055, bh = 0.09 + 0.07*hh;
    float bk = sdBox(vec3(bx, sy + 0.144 - bh, s.z), vec3(0.022 - 0.006*h11(hh*31.0), bh, 0.09));
    bk = max(bk, abs(s.x) - 0.68); if (hh > 0.82) bk = 0.02;
    r = M(r, min(bk, 0.02), 25.0);
  } else r = M(r, sb, 0.0);
  vec3 ch = p - vec3(1.05, 0.0, 0.25);
  float cb = sdBox(ch - vec3(0.0, 0.6, 0.0), vec3(0.36, 0.62, 0.36));
  if (cb < 0.06) {
    r = M(r, rbox(ch - vec3(0.0, 0.47, 0.0), vec3(0.23, 0.045, 0.23), 0.03), 20.0);
    r = M(r, rbox(ch - vec3(0.2, 0.86, 0.0), vec3(0.04, 0.3, 0.2), 0.035), 20.0);
    r = M(r, cylY(ch - vec3(0.0, 0.23, 0.0), 0.025, 0.23), 6.0);
    r = M(r, torusY(ch - vec3(0.0, 0.04, 0.0), 0.22, 0.02), 6.0);
  } else r = M(r, cb, 0.0);
  float sx = clamp(floor(p.x/0.16 + 0.5), -11.0, 12.0)*0.16;
  r = M(r, length(p - vec3(sx, 2.32 - 0.09*abs(sin(sx*3.3)), -2.57)) - 0.012, 26.0);
  return r;
}
vec3 nor(vec3 p){ vec2 e = vec2(0.0006, -0.0006);
  return normalize(e.xyy*map(p + e.xyy).x + e.yyx*map(p + e.yyx).x + e.yxy*map(p + e.yxy).x + e.xxx*map(p + e.xxx).x); }
float shadow(vec3 ro, vec3 rd, float maxd, float k){
  float res = 1.0, t = 0.004;
  for (int i = 0; i < 36; i++) { float h = map(ro + rd*t).x; res = min(res, k*h/t); t += clamp(h, 0.004, 0.12); if (res < 0.003 || t > maxd) break; }
  return sat(res);
}
float occ(vec3 p, vec3 n){ float o = 0.0, s = 1.0; for (int i = 1; i <= 5; i++) { float h = 0.03*float(i); o += (h - map(p + n*h).x)*s; s *= 0.72; } return sat(1.0 - 2.6*o); }
float segLine(vec2 p, vec2 a, vec2 b){ vec2 pa = p - a, ba = b - a; return length(pa - ba*clamp(dot(pa, ba)/dot(ba, ba), 0.0, 1.0)); }
float digit(vec2 p, int mk){
  float d = 9.0;
  if ((mk & 1) != 0) d = min(d, segLine(p, vec2(0.2, 1.85), vec2(0.8, 1.85)));
  if ((mk & 2) != 0) d = min(d, segLine(p, vec2(0.85, 1.8), vec2(0.85, 1.1)));
  if ((mk & 4) != 0) d = min(d, segLine(p, vec2(0.85, 0.9), vec2(0.85, 0.2)));
  if ((mk & 8) != 0) d = min(d, segLine(p, vec2(0.2, 0.15), vec2(0.8, 0.15)));
  if ((mk & 16) != 0) d = min(d, segLine(p, vec2(0.15, 0.9), vec2(0.15, 0.2)));
  if ((mk & 32) != 0) d = min(d, segLine(p, vec2(0.15, 1.8), vec2(0.15, 1.1)));
  if ((mk & 64) != 0) d = min(d, segLine(p, vec2(0.2, 1.0), vec2(0.8, 1.0)));
  return smoothstep(0.12, 0.07, d);
}
// rain on glass: xy = surface slope (for refraction), z = coverage
vec3 drops(vec2 g, float t){
  vec3 res = vec3(0.0);
  for (int k = 0; k < 2; k++) {
    float sc = k == 0 ? 26.0 : 55.0; vec2 u = g*sc + float(k)*17.3, i = floor(u), f = fract(u) - 0.5; vec3 h = h32(i);
    vec2 c = (h.xy - 0.5)*0.5, d = f - c; float rad = 0.1 + 0.2*h11(h.z*71.0); d.y *= 0.85;
    if (length(d) < rad && h.z < (k == 0 ? 0.07 : 0.16)) res = vec3(d/rad, 1.0);
  }
  float col = floor(g.x/0.09), hh = h11(col*13.7);
  float fall = fract(g.y*0.55 + t*(0.12 + 0.2*hh) + hh*7.0);
  float dx = g.x - (col + 0.5)*0.09 - 0.018*sin(g.y*23.0 + hh*30.0), dy = (fall - 0.5)/0.55;
  if (hh > 0.6) { if (length(vec2(dx, dy*0.7)) < 0.014) res = vec3(vec2(dx, dy*0.7)/0.014, 1.0); else if (dy > 0.0 && abs(dx) < 0.004) res = vec3(dx/0.004*0.6, 0.0, 0.5); }
  return res;
}
// one layer of towers with lit window grids, edges pre-softened because it sits far behind the focal plane
vec3 towers(vec2 u, vec3 c, float w, float base, float vary, vec2 cell, float seed, float gain, vec3 body){
  float x = u.x/w + seed, bid = floor(x), fx = fract(x), top = base + vary*h11(bid*3.1 + seed*5.0);
  float cov = smoothstep(top + 0.005, top - 0.005, u.y)*smoothstep(0.0, 0.05, fx)*smoothstep(1.0, 0.95, fx);
  if (cov <= 0.0) return c;
  vec2 g = u/cell + seed*7.0, i = floor(g), f = abs(fract(g) - 0.5);
  float row = step(0.8, h12(vec2(i.y, bid))), on = step(0.84 - 0.35*row, h12(i + bid*17.0));
  vec3 wc = mix(vec3(1.0, 0.6, 0.28), vec3(0.6, 0.8, 1.0), step(0.65, h11(bid + seed*9.0)));
  float r = smoothstep(0.42, 0.16, f.x)*smoothstep(0.38, 0.12, f.y);
  return mix(c, body + wc*on*r*gain*(0.2 + 0.8*h12(i + 3.0)), cov);
}
vec3 outside(vec2 u){
  vec3 c = mix(vec3(0.12, 0.04, 0.11), vec3(0.008, 0.012, 0.034), smoothstep(-0.2, 0.5, u.y));
  c += vec3(0.035, 0.025, 0.055)*fbm(u*vec2(3.0, 6.0))*smoothstep(-0.1, 0.5, u.y);
  c = towers(u, c, 0.12, -0.02, 0.4, vec2(0.017, 0.02), 0.3, 0.35, vec3(0.03, 0.018, 0.048));
  c = towers(u, c, 0.27, -0.28, 0.42, vec2(0.036, 0.034), 2.6, 0.8, vec3(0.006, 0.007, 0.016));
  for (int k = 0; k < 3; k++) {
    vec2 sp = k == 0 ? vec2(-0.27, -0.07) : (k == 1 ? vec2(0.17, -0.15) : vec2(0.41, 0.0));
    vec3 nc = k == 0 ? vec3(1.0, 0.1, 0.5) : (k == 1 ? vec3(0.08, 0.7, 1.0) : vec3(1.0, 0.4, 0.08));
    float hh = k == 2 ? 0.07 : 0.138;
    vec2 d = u - sp, o = max(abs(d) - vec2(0.022, hh), 0.0);
    c += nc*0.16*exp(-length(o)*34.0);
    if (o.x + o.y == 0.0) {
      float ch = floor(d.y/0.046);
      c += nc*1.9*digit(vec2(d.x/0.028 + 0.5, fract(d.y/0.046)*2.6 - 0.3), int(h11(ch + float(k)*13.0)*127.0) | 9);
    }
  }
  float low = smoothstep(-0.16, -0.34, u.y);
  c += vec3(0.1, 0.035, 0.07)*low;
  for (int k = 0; k < 2; k++) {
    vec2 g = u*(k == 0 ? vec2(13.0, 19.0) : vec2(24.0, 34.0)) + float(k)*3.7, i = floor(g), f = fract(g) - 0.5; vec3 h = h32(i);
    if (h.z > 0.62) { vec3 lc = h.x < 0.45 ? vec3(1.0, 0.55, 0.2) : (h.x < 0.65 ? vec3(1.0, 0.1, 0.06) : (h.x < 0.87 ? vec3(0.8, 0.88, 1.0) : vec3(1.0, 0.2, 0.6)));
      float r = 0.1 + 0.2*h.y;
      c += lc*smoothstep(r + 0.08, r - 0.06, length(f - (h.xy - 0.5)*0.35))*(0.15 + 1.1*h.y*h.y)*low; }
  }
  return c;
}
float asmA(vec2 c){
  vec2 id = floor((c + vec2(0.1515, 0.1065))/vec2(0.0303, 0.0355)), cc = (id + 0.5)*vec2(0.0303, 0.0355) - vec2(0.1515, 0.1065);
  float edge = max(abs(cc.x)/0.1515, abs(cc.y)/0.1065);
  return sat((uAsm*1.28 - ((1.0 - edge)*0.62 + h12(id)*0.16))/0.45);
}
float deckGrid(vec3 ro, vec3 rd, int kind, out vec3 n, out float a, out vec2 cc){
  vec2 org = kind == 0 ? vec2(-0.1515, -0.1065) : vec2(-0.1365, -0.093), sz = kind == 0 ? vec2(0.0303, 0.0355) : vec2(0.0195, 0.0195);
  vec2 cnt = kind == 0 ? vec2(10.0, 6.0) : vec2(14.0, 6.0);
  float ylo = kind == 0 ? 0.7646 : 0.766, yhi = kind == 0 ? 0.7662 : 0.7676;
  vec2 h = boxI(ro, rd, vec3(org.x, ylo, org.y), vec3(org.x + cnt.x*sz.x, yhi + 0.085, org.y + cnt.y*sz.y));
  if (h.x >= h.y || h.y < 0.0) return -1.0;
  float t0 = max(h.x, 0.0);
  vec2 c = clamp(floor((ro.xz + rd.xz*(t0 + 1e-5) - org)/sz), vec2(0.0), cnt - 1.0), st = sign(rd.xz), td = sz/abs(rd.xz);
  vec2 tm = ((c + max(st, 0.0))*sz + org - ro.xz)/rd.xz;
  for (int i = 0; i < 24; i++) {
    cc = (c + 0.5)*sz + org; a = asmA(cc);
    if (a > 0.0) {
      float lift = pow(1.0 - a, 3.0)*0.06, gap = kind == 0 ? (1.0 - a)*0.0015 : 0.0013;
      vec3 mn = vec3(cc.x - sz.x*0.5 + gap, ylo + lift, cc.y - sz.y*0.5 + gap), mx = vec3(cc.x + sz.x*0.5 - gap, yhi + lift, cc.y + sz.y*0.5 - gap);
      vec2 b = boxI(ro, rd, mn, mx);
      if (b.x < b.y && b.x > 0.0) { n = boxN(ro + rd*b.x, (mn + mx)*0.5, (mx - mn)*0.5); return b.x; }
    }
    if (tm.x < tm.y) { c.x += st.x; if (tm.x > h.y) break; tm.x += td.x; } else { c.y += st.y; if (tm.y > h.y) break; tm.y += td.y; }
    if (c.x < 0.0 || c.y < 0.0 || c.x >= cnt.x || c.y >= cnt.y) break;
  }
  return -1.0;
}
vec3 lightAt(vec3 p, vec3 n, vec3 v, vec3 alb, float metal, float rough, float ao){
  vec3 col = vec3(0.0);
  vec3 S = vec3(0.0, 0.87, -0.125), d = S - p; float r2 = dot(d, d); vec3 l = d*inversesqrt(r2);
  float em = sat(dot(-l, vec3(0.0, 0.259, 0.966))*0.9 + 0.1);
  float sh = (r2 > 0.03 && dot(n, l) > 0.0) ? shadow(p + n*0.003, l, sqrt(r2) - 0.05, 12.0) : 1.0;
  col += pbr(alb, metal, rough, n, v, l, vec3(0.42, 0.52, 0.85)*0.6*em/(r2 + 0.02))*sh;
  vec3 LP = vec3(-0.40, 1.10, -0.165); d = LP - p; r2 = dot(d, d); l = d*inversesqrt(r2);
  float spot = smoothstep(0.2, 0.85, dot(-l, normalize(vec3(0.45, -1.0, 0.25)))) + 0.05;
  sh = dot(n, l) > 0.0 ? shadow(p + n*0.003, l, sqrt(r2) - 0.04, 10.0) : 1.0;
  col += pbr(alb, metal, rough, n, v, l, vec3(1.0, 0.55, 0.22)*1.2*spot/(r2 + 0.03))*sh;
  vec3 BW = vec3(-0.95 + uLJ.x*0.4, 1.55 + uLJ.y*0.3, -2.45); d = BW - p; r2 = dot(d, d); l = d*inversesqrt(r2);
  vec3 wc = mix(vec3(1.0, 0.2, 0.6), vec3(0.2, 0.6, 1.0), 0.5 + 0.5*sin(uTime*0.35 + p.x));
  col += pbr(alb, metal, rough, n, v, l, wc*0.55*(0.6 + 0.4*vn(vec2(p.x*7.0, p.y*2.0 + uTime*1.7)))/(r2 + 0.5));
  float pat = 0.65 + 0.35*vn(vec2(p.x*18.0 + p.y*3.0, p.y*5.0 + uTime*1.9));
  col += pbr(alb, metal, rough, n, v, normalize(vec3(0.15, 0.2, 1.0)), vec3(0.9, 0.25, 0.55)*0.1*pat);
  col += alb*vec3(1.0, 0.55, 0.25)*0.09*exp(-abs(p.z + 2.55)*2.5)*smoothstep(1.4, 2.4, p.y);
  return col*ao + alb*vec3(0.010, 0.014, 0.028)*ao;
}
vec3 roomEnv(vec3 r){
  vec3 c = vec3(0.004, 0.005, 0.01);
  c += vec3(1.0, 0.3, 0.6)*smoothstep(0.75, 0.95, dot(r, normalize(vec3(-0.35, 0.15, -1.0))))*0.45;
  c += vec3(0.2, 0.5, 1.0)*smoothstep(0.7, 0.95, dot(r, normalize(vec3(0.3, 0.1, 1.0))))*0.18;
  c += vec3(1.0, 0.55, 0.25)*smoothstep(0.85, 0.98, dot(r, normalize(vec3(-0.5, 0.6, -0.2))))*0.4;
  return c;
}
vec3 poster(vec2 u){
  vec3 c = mix(vec3(0.05, 0.02, 0.12), vec3(0.95, 0.35, 0.35), smoothstep(0.1, 0.9, u.y));
  c = mix(c, vec3(1.0, 0.75, 0.25), smoothstep(0.21, 0.2, length(u - vec2(0.5, 0.58)))*step(0.0, sin(u.y*70.0) + 0.5));
  if (u.y < 0.3) c = mix(vec3(0.02, 0.0, 0.08), vec3(0.9, 0.2, 0.8)*0.6, step(abs(fract(u.x*12.0 - 6.0) - 0.5)*(0.2 + u.y), 0.04) + step(abs(fract(u.y*14.0) - 0.5), 0.05));
  return c*0.5;
}
void main(){
  vec3 ro, rd; camRay(ro, rd);
  vec3 glint = vec3(0.0);
  if (ro.z > ZW && rd.z < 0.0) {
    vec3 g = ro + rd*((ZW - ro.z)/rd.z);
    if (abs(g.x) < 0.8 && abs(g.y - 1.5) < 0.65) {
      vec3 dr = drops(g.xy, uTime);
      rd = normalize(rd + vec3(-dr.xy*0.16*dr.z, 0.0));
      float hh = h12(floor(g.xy*40.0));
      glint = (hh < 0.5 ? vec3(1.0, 0.3, 0.6) : vec3(0.3, 0.7, 1.0))*pow(sat(length(dr.xy)), 6.0)*dr.z*0.06*step(0.0, -dr.y);
      ro = g + rd*0.001;
    } else { O = vec4(0.004, 0.004, 0.006, 0.0); return; }
  }
  float t = 0.001, tS = 1e9, mat = 0.0; bool hit = false;
  for (int i = 0; i < 170; i++) {
    vec2 m = map(ro + rd*t);
    if (m.x < max(0.00012, t*pixA()*0.35)) { hit = true; mat = m.y; tS = t; break; }
    t += m.x; if (t > 12.0) break;
  }
  vec3 nD0, nD1; float aD0 = 0.0, aD1 = 0.0; vec2 cD0 = vec2(0.0), cD1 = vec2(0.0);
  float tD0 = deckGrid(ro, rd, 0, nD0, aD0, cD0), tD1 = deckGrid(ro, rd, 1, nD1, aD1, cD1);
  float tH = tS; int src = 0; vec3 n = vec3(0.0, 1.0, 0.0); vec2 cc = vec2(0.0); float ar = 1.0;
  if (tD0 > 0.0 && tD0 < tH) { tH = tD0; src = 1; n = nD0; cc = cD0; ar = aD0; }
  if (tD1 > 0.0 && tD1 < tH) { tH = tD1; src = 2; n = nD1; cc = cD1; ar = aD1; }
  float mask = 0.0;
  if (uAsm < 0.999 && rd.y < 0.0) {
    float tp = (0.766 - ro.y)/rd.y; vec3 q = ro + rd*tp;
    if (tp > 0.0 && abs(q.x) < 0.1515 && abs(q.z) < 0.1065 && tp < tH) mask = 1.0;
  }
  vec3 col = vec3(0.0), em = vec3(0.0);
  if (mask < 0.5 && (hit || src > 0)) {
    vec3 p = ro + rd*tH, v = -rd; float fp = tH*pixA();
    vec3 alb = vec3(0.3); float metal = 0.0, rough = 0.5, gloss = 0.0;
    if (src == 0) n = nor(p);
    if (src == 1) { alb = vec3(0.10, 0.105, 0.115); metal = 1.0; rough = 0.38;
      if (n.y > 0.5 && abs(p.x) < 0.065 && p.z > 0.036 && p.z < 0.099) { alb = vec3(0.04, 0.042, 0.048); rough = 0.52; }
      vec2 lc = abs(p.xz - cc)/vec2(0.01515, 0.01775); em = vec3(0.1, 0.5, 1.2)*(1.0 - ar)*smoothstep(0.8, 1.0, max(lc.x, lc.y))*3.0; }
    else if (src == 2) { alb = vec3(0.02); rough = 0.45; float gl = 0.0;
      if (n.y > 0.5) gl = textureLod(uKeys, (p.xz - vec2(-0.1365, -0.093))/(vec2(14.0, 6.0)*0.0195), max(log2(fp/0.0195*64.0) - 0.3, 0.0)).r;
      em = vec3(0.7, 0.85, 1.0)*gl*0.55*ar; }
    else if (mat == 1.0) { vec2 q = p.xz; float row = floor(q.y/0.14);
      alb = mix(vec3(0.07, 0.04, 0.025), vec3(0.2, 0.12, 0.07), h12(vec2(row, floor((q.x + h11(row)*0.9)/1.2))))*(0.75 + 0.5*fbm(vec2(q.x*3.0, q.y*40.0)));
      alb *= smoothstep(0.0, 0.04, fract(q.y/0.14)); rough = 0.3;
      float rug = smoothstep(0.55, 0.5, length((q - vec2(0.0, 0.2))*vec2(1.0, 1.3))); alb = mix(alb, vec3(0.16, 0.04, 0.05)*(0.8 + 0.4*fbm(q*50.0)), rug); if (rug > 0.5) rough = 0.9; }
    else if (mat == 2.0) { alb = vec3(0.21, 0.22, 0.26)*(0.85 + 0.3*fbm(p.xy*9.0 + p.z*5.0)); rough = 0.8;
      if (p.z < -2.59) { vec2 u = vec2(p.x + 0.95, p.y - 1.55);
        if (abs(u.x) < 0.6 && abs(u.y) < 0.6) { vec3 dr = drops(u*0.9 + 3.0, uTime);
          vec3 ov = outside(u + dr.xy*0.05*dr.z + vec2(0.0, 0.1)); em = ov*1.3 + glint*0.0 + vec3(0.9, 0.4, 0.8)*pow(sat(length(dr.xy)), 3.0)*dr.z*0.12; alb = vec3(0.0); }
        vec2 pu = (p.xy - vec2(0.05, 1.45))/vec2(0.22, 0.31);
        if (abs(pu.x) < 1.0 && abs(pu.y) < 1.0) { alb = poster(pu*0.5 + 0.5); if (max(abs(pu.x), abs(pu.y)) > 0.94) alb = vec3(0.03); } } }
    else if (mat == 3.0) { alb = vec3(0.12); rough = 0.9; }
    else if (mat == 4.0) { alb = vec3(0.07, 0.07, 0.08); rough = 0.4; }
    else if (mat == 5.0) { float gr = sin((p.z + 0.4*fbm(vec2(p.x*2.0, p.z*10.0)))*140.0)*0.5 + 0.5;
      alb = mix(vec3(0.07, 0.035, 0.016), vec3(0.2, 0.1, 0.045), gr*0.7 + 0.3*fbm(vec2(p.x*6.0, p.z*80.0))); rough = 0.2; gloss = 1.0; }
    else if (mat == 6.0) { alb = vec3(0.3, 0.31, 0.33); metal = 1.0; rough = 0.4; }
    else if (mat == 7.0) { alb = vec3(0.2, 0.21, 0.23); metal = 1.0; rough = 0.36; gloss = 0.5; }
    else if (mat == 8.0) { vec3 l = lidSpace(p); alb = vec3(0.2, 0.21, 0.23); metal = 1.0; rough = 0.36;
      if (dot(n, vec3(0.0, 0.2588, 0.9659)) > 0.9) { alb = vec3(0.004); metal = 0.0; rough = 0.1; gloss = 0.5;
        if (abs(l.x) < 0.149 && abs(l.y - 0.108) < 0.096) { em = scr(l.xy, max(log2(fp/0.298*1536.0), 0.0) - 0.4)*1.7; alb = vec3(0.0); } } }
    else if (mat == 9.0) { alb = vec3(0.6, 0.57, 0.52); rough = 0.12; gloss = 1.0; }
    else if (mat == 10.0) { alb = vec3(0.03, 0.012, 0.005); rough = 0.04; gloss = 1.0; }
    else if (mat == 11.0) { alb = vec3(0.04, 0.12, 0.1); metal = 0.5; rough = 0.3; }
    else if (mat == 12.0) { em = vec3(10.0, 5.5, 2.2); alb = vec3(0.0); }
    else if (mat == 13.0) { alb = vec3(0.01); rough = 0.3;
      if (n.z > 0.5) { vec2 u = p.xy - vec2(0.45, 0.792); float d = 0.0;
        d += digit(vec2((u.x + 0.058)/0.028, (u.y + 0.022)/0.022), 79); d += digit(vec2((u.x + 0.018)/0.028 + 0.0, (u.y + 0.022)/0.022), 63) * step(0.0, u.x + 0.018 - 0.0);
        d += digit(vec2((u.x - 0.022)/0.028, (u.y + 0.022)/0.022), 7);
        d += step(length(vec2(u.x + 0.021, abs(u.y) - 0.009)), 0.0025);
        em = vec3(1.0, 0.12, 0.05)*sat(d)*2.2; } }
    else if (mat == 14.0) { alb = vec3(0.5, 0.47, 0.4)*(0.8 + 0.2*step(0.5, fract(p.z*60.0))); rough = 0.8; }
    else if (mat == 15.0) { alb = vec3(0.02); metal = 1.0; rough = 0.3; }
    else if (mat == 16.0) { alb = vec3(0.005); rough = 0.05; gloss = 1.0; }
    else if (mat == 17.0) { alb = vec3(0.025); rough = 0.55; }
    else if (mat == 18.0) { alb = vec3(0.35, 0.12, 0.05)*(0.8 + 0.4*fbm(p.xy*40.0)); rough = 0.8; }
    else if (mat == 19.0) { alb = vec3(0.03, 0.14, 0.04)*(0.7 + 0.6*vn(p.xz*60.0)); rough = 0.4; }
    else if (mat == 20.0) { alb = vec3(0.03, 0.035, 0.05)*(0.8 + 0.4*fbm(p.xz*30.0)); rough = 0.9; }
    else if (mat == 21.0) { alb = vec3(0.12, 0.08, 0.05); rough = 0.5; }
    else if (mat == 22.0) { alb = vec3(0.07, 0.09, 0.17)*(0.7 + 0.5*fbm(p.xz*25.0)); rough = 0.95; }
    else if (mat == 23.0) { alb = vec3(0.42); rough = 0.95; }
    else if (mat == 24.0) { alb = vec3(0.14, 0.08, 0.045); rough = 0.4; }
    else if (mat == 25.0) { float hb = h12(vec2(floor(p.x/0.055), floor(p.y/0.5))); alb = 0.25*(0.5 + 0.5*cos(TAU*(hb + vec3(0.0, 0.33, 0.67)))); rough = 0.6; }
    else if (mat == 26.0) { em = vec3(7.0, 3.5, 1.4); alb = vec3(0.0); }
    else if (mat == 27.0) { alb = vec3(0.05, 0.03, 0.07)*(0.7 + 0.6*vn(vec2(p.x*60.0, p.y))); rough = 0.95; }
    float ao = occ(p, n);
    col = lightAt(p, n, v, alb, metal, rough, ao);
    float F = 0.04 + 0.96*pow(1.0 - sat(dot(n, v)), 5.0);
    vec3 rr = reflect(rd, n);
    col += roomEnv(rr)*mix(vec3(F), alb, metal)*ao*(rough < 0.45 ? 1.0 : 0.3);
    if (gloss > 0.0) {
      vec3 lo = lidSpace(p), ld = lidDir(rr);
      if (ld.z < -0.0001 && lo.z > 0.001) { float ts = (0.0012 - lo.z)/ld.z; vec3 h = lo + ld*ts;
        if (abs(h.x) < 0.149 && abs(h.y - 0.108) < 0.096) col += scr(h.xy, 2.5)*1.7*F*gloss*(1.0 - rough)*1.6; }
    }
    col += em;
  } else if (mask < 0.5) col = vec3(0.005, 0.006, 0.01);
  float tc = hit || src > 0 ? tH : 12.0;
  vec3 sc = vec3(0.275, 0.90, 0.02); vec2 hs = boxI(ro, rd, sc - vec3(0.055, 0.08, 0.055), sc + vec3(0.055, 0.08, 0.055));
  if (mask < 0.5 && hs.x < hs.y && hs.y > 0.0) { float t0 = max(hs.x, 0.0), t1 = min(hs.y, tc);
    if (t1 > t0) { float acc = 0.0, dt = (t1 - t0)/18.0;
      for (int i = 0; i < 18; i++) { vec3 q = ro + rd*(t0 + (float(i) + 0.5)*dt); float y01 = (q.y - 0.83)/0.14;
        vec2 off = 0.014*vec2(sin(q.y*45.0 - uTime*2.0), cos(q.y*33.0 - uTime*1.7))*y01*2.0;
        acc += smoothstep(0.03, 0.0, length(q.xz - sc.xz - off))*smoothstep(0.0, 0.15, y01)*smoothstep(1.0, 0.2, y01)*smoothstep(0.35, 0.75, vn3(q*52.0 - vec3(0.0, uTime*2.4, 0.0)))*dt; }
      col += vec3(0.9, 0.7, 0.55)*acc*26.0; } }
  O = vec4(col + glint, mask);
}`;
