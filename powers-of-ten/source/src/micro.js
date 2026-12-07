// Scale 1 (atom, units: nm) and scale 2 (transistors + copper wiring, units: 100 nm).
// The atoms are a real diamond-cubic silicon lattice, cut into 7 nm fins at 27 nm pitch, the same fins the chip scene draws.
GLSL.atom = GLSL.common + `
const float LA = 0.5431;
vec3 nfcc(vec3 q){
  vec3 s = q*2.0, r = floor(s + 0.5);
  if (mod(r.x + r.y + r.z, 2.0) > 0.5) {
    vec3 d = s - r, a = abs(d);
    if (a.x > a.y && a.x > a.z) r.x += d.x > 0.0 ? 1.0 : -1.0;
    else if (a.y > a.z) r.y += d.y > 0.0 ? 1.0 : -1.0;
    else r.z += d.z > 0.0 ? 1.0 : -1.0;
  }
  return r*0.5;
}
float seg(vec3 p, vec3 b){ return length(p - b*clamp(dot(p, b)/0.1875, 0.0, 1.0)); }
vec2 map(vec3 p){
  float z = p.z - 27.0*floor(p.z/27.0 + 0.5);
  float fin = max(max(abs(z) - 3.5, p.y), -50.0 - p.y);
  float hero = length(p) - 0.13;
  if (fin > 0.4) return fin - 0.2 < hero ? vec2(fin - 0.2, 0.0) : vec2(hero, 3.0);
  vec3 q = p/LA, a = nfcc(q), b = nfcc(q - 0.25) + 0.25, qa = q - a, qb = q - b;
  float at = min(length(qa), length(qb))*LA - 0.062;
  float bd = min(min(seg(qa, vec3(.25,.25,.25)), seg(qa, vec3(.25,-.25,-.25))), min(seg(qa, vec3(-.25,.25,-.25)), seg(qa, vec3(-.25,-.25,.25))));
  bd = min(bd, min(min(seg(qb, vec3(-.25,-.25,-.25)), seg(qb, vec3(-.25,.25,.25))), min(seg(qb, vec3(.25,-.25,.25)), seg(qb, vec3(.25,.25,-.25)))));
  bd = bd*LA - 0.017;
  vec2 r = at < bd ? vec2(at, 1.0) : vec2(bd, 2.0);
  r.x = max(r.x, max(fin - 0.07, 0.19 - length(p)));
  if (hero < r.x) r = vec2(hero, 3.0);
  return r;
}
vec3 nor(vec3 p){ vec2 e = vec2(0.0015, -0.0015);
  return normalize(e.xyy*map(p + e.xyy).x + e.yyx*map(p + e.yyx).x + e.yxy*map(p + e.yxy).x + e.xxx*map(p + e.xxx).x); }
vec3 bg(vec3 rd){
  vec3 c = mix(vec3(0.002,0.004,0.012), vec3(0.008,0.02,0.05), sat(rd.y*0.6 + 0.6));
  vec3 g = rd*14.0, i = floor(g);
  c += vec3(0.05,0.2,0.45)*smoothstep(0.42, 0.1, length(fract(g) - 0.5))*step(0.93, h13(i));
  return c;
}
void main(){
  vec3 ro, rd; camRay(ro, rd);
  vec3 L = normalize(vec3(-0.4, 0.8, 0.35) + vec3(uLJ.x, 0.0, uLJ.y)*0.15);
  vec3 col = bg(rd);
  float t = 0.0, glow = 0.0; vec2 m = vec2(0.0); bool hit = false, march = true;
  if (ro.y > 0.25) { if (rd.y < 0.0) t = (0.25 - ro.y)/rd.y; else march = false; }
  float tmax = t + 90.0;
  if (march) for (int i = 0; i < 190; i++) {
    vec3 p = ro + rd*t; m = map(p);
    if (m.x < max(0.0006, t*pixA()*0.3)) { hit = true; break; }
    float st = m.x*0.9;
    if (m.y > 0.5) glow += exp(-m.x*24.0)*min(st, 0.12)*exp(min(p.y, 0.0)*0.8);
    t += st; if (t > tmax) break;
  }
  vec3 p = ro + rd*t, v = -rd;
  if (hit && m.y > 2.5) {
    vec3 n = normalize(p);
    float sw = fbm3(n*2.6 + vec3(uTime*0.12, 0.0, -uTime*0.08));
    float sw2 = fbm3(n*7.0 + vec3(sw*3.0, uTime*0.2, 0.0));
    col = mix(vec3(0.004,0.018,0.06), vec3(0.03,0.16,0.42), smoothstep(0.45, 0.65, sw2));
    col += vec3(1.0,0.55,0.18)*pow(vn3(n*34.0), 9.0)*5.0*smoothstep(0.5, 0.58, sw);
    col += vec3(0.2,0.55,1.6)*pow(1.0 - sat(dot(n, v)), 2.6)*1.6;
    col += pbr(vec3(0.1,0.2,0.4), 0.0, 0.25, n, v, L, vec3(1.5));
  } else if (hit) {
    vec3 n = nor(p);
    float ao = sat(map(p + n*0.12).x/0.12*0.8 + 0.2);
    float depth = exp(min(p.y, 0.0)*1.3)*0.92 + 0.08;
    vec3 alb = vec3(0.42, 0.48, 0.62);
    float fr = 1.0 - sat(dot(n, v));
    col = pbr(alb, 1.0, 0.26, n, v, L, vec3(3.0));
    col += env(reflect(rd, n))*(alb*0.35 + 0.5*pow(fr, 4.0));
    col += vec3(0.02,0.14,0.35)*fr*fr;
    float lane = floor(p.z/27.0 + 0.5);
    float ch = pow(max(0.0, sin(p.x*1.7 - uTime*5.0 + h11(lane + 3.0)*6.0 + sin(p.z*2.0))), 22.0);
    col += vec3(0.1,0.8,1.4)*ch*(m.y > 1.5 ? 2.2 : 0.5);
    col *= ao*depth;
    col = mix(bg(rd), col, exp(-max(t - uFocus*1.3, 0.0)/(uFocus*3.0 + 4.0)));
  }
  col += vec3(0.03,0.22,0.55)*glow*0.9;
  float hh = length(cross(ro, rd)), along = -dot(ro, rd);
  if (hh > 0.13 && (!hit || t > along)) col += vec3(0.1,0.35,1.0)*exp(-(hh - 0.13)/0.018)*0.5;
  O = vec4(col, 0.0);
}`;

GLSL.chip = GLSL.common + `
// layer: x=y0, y=y1, z=pitch, w=wire width
const vec4 LY[9] = vec4[9](
  vec4(-0.5,0.0,0.27,0.07), vec4(-0.32,0.16,0.54,0.18),
  vec4(0.55,0.75,0.64,0.24), vec4(1.25,1.55,1.08,0.40), vec4(2.4,3.0,2.4,0.9), vec4(5.0,6.4,6.0,2.3),
  vec4(11.0,14.0,15.0,5.5), vec4(26.0,33.0,36.0,14.0), vec4(60.0,75.0,90.0,36.0));
const float OFF[9] = float[9](0.0, 0.27, 0.32, 0.0, 1.2, 0.0, 7.5, 18.0, 45.0);
const int QAX[9] = int[9](2, 0, 0, 2, 0, 2, 0, 2, 0);
bool wireOn(int i, float cell, float s){
  if (i < 2) return true;
  vec4 L = LY[i];
  if (fract(s/(L.z*9.0) + h12(vec2(cell, float(i)*7.13))) < 0.1) return false;
  float ym = 0.5*(L.x + L.y);
  float R = 2.4*L.z*(1.0 - smoothstep(3.0*ym, 10.0*ym, uDist));
  if (R > 0.0) {
    vec2 ax = uBack.xz*(ym/max(uBack.y, 0.1));
    float qq = cell*L.z + OFF[i];
    vec2 pt = QAX[i] == 0 ? vec2(qq, s) : vec2(s, qq);
    if (length(pt - ax) < R) return false;
  }
  return true;
}
float hitLayer(int i, vec3 ro, vec3 rd, float tmax, out vec3 n, out float cellOut){
  vec4 L = LY[i]; int q = QAX[i], s = 2 - q;
  float ty0 = (L.x - ro.y)/rd.y, ty1 = (L.y - ro.y)/rd.y;
  float tn = max(min(ty0, ty1), 0.0), tf = min(max(ty0, ty1), tmax);
  if (tn >= tf) return -1.0;
  float roq = ro[q] - OFF[i], rdq = rd[q];
  float cell = floor((roq + rdq*tn)/L.z + 0.5), st = rdq >= 0.0 ? 1.0 : -1.0;
  for (int k = 0; k < 12; k++) {
    float c = cell*L.z, ta = (c - st*L.w*0.5 - roq)/rdq, tb = (c + st*L.w*0.5 - roq)/rdq;
    if (ta > tf) break;
    float en = max(ta, tn), ex = min(tb, tf);
    if (en < ex && wireOn(i, cell, ro[s] + rd[s]*en)) {
      n = vec3(0.0);
      if (ta > tn) n[q] = -st; else n.y = -sign(rd.y);
      cellOut = cell; return en;
    }
    cell += st;
  }
  return -1.0;
}
float trace(vec3 ro, vec3 rd, out vec3 n, out int id, out float cell){
  float best = 1e5; id = -1; n = vec3(0, 1, 0); cell = 0.0;
  for (int i = 0; i < 9; i++) { vec3 nn; float c; float t = hitLayer(i, ro, rd, best, nn, c); if (t >= 0.0) { best = t; n = nn; id = i; cell = c; } }
  float tp = (-0.5 - ro.y)/rd.y;
  if (tp > 0.0 && tp < best) { best = tp; n = vec3(0, 1, 0); id = 9; }
  return best;
}
float occl(vec3 ro, vec3 rd){ float s = 1.0; for (int i = 0; i < 9; i++) { vec3 n; float c; if (hitLayer(i, ro, rd, 400.0, n, c) >= 0.0) s *= 0.3; } return s; }
void main(){
  vec3 ro, rd; camRay(ro, rd);
  vec3 L = normalize(vec3(0.4, 0.8, 0.3) + vec3(uLJ.x, 0.0, uLJ.y)*0.12);
  vec3 n; int id; float cell;
  float t = trace(ro, rd, n, id, cell);
  vec3 fogC = vec3(0.004, 0.009, 0.022), col = fogC;
  if (id >= 0) {
    vec3 p = ro + rd*t, v = -rd;
    vec4 Ly = LY[min(id, 8)];
    vec3 alb; float rough = 0.34;
    if (id == 0) alb = vec3(0.42, 0.47, 0.60);
    else if (id == 1) alb = vec3(0.92, 0.70, 0.36);
    else if (id == 2) alb = vec3(0.55, 0.56, 0.60);
    else if (id < 7) alb = vec3(0.95, 0.62, 0.45);
    else if (id < 9) alb = vec3(1.0, 0.80, 0.50);
    else { alb = vec3(0.04, 0.06, 0.1); rough = 0.6; }
    int qa = id == 9 ? 0 : QAX[id];
    if (id > 1 && id < 9 && n.y > 0.5) {
      float dq = p[qa] - OFF[id] - cell*Ly.z;
      if (abs(dq) > Ly.w*0.36) n = normalize(n + vec3(qa == 0 ? 1.0 : 0.0, 0.0, qa == 2 ? 1.0 : 0.0)*sign(dq)*0.8);
    }
    rough *= 0.8 + 0.5*vn(p.xz/(max(Ly.z, 0.2)*0.06));
    float ao = 0.35 + 0.65*float(min(id, 9))/9.0;
    float sh = occl(p + n*0.002, L);
    col = pbr(alb, id == 0 ? 0.6 : 1.0, rough, n, v, L, vec3(4.0))*sh;
    col += env(reflect(rd, n))*alb*0.5*ao*(0.4 + 0.6*sat(1.0 - dot(n, v)));
    col += vec3(0.03,0.06,0.12)*alb*ao + vec3(0.02,0.08,0.18)*pow(1.0 - sat(dot(n, v)), 3.0);
    float h = h12(vec2(cell, float(id)*3.7));
    if (id > 1 && id < 9 && h > 0.72) {
      int s = 2 - qa;
      float ph = fract(p[s]/(Ly.z*22.0) - uTime*(0.18 + 0.25*h)*(h > 0.86 ? 1.0 : -1.0) + h*13.0);
      col += (h > 0.86 ? vec3(0.1,0.9,1.6) : vec3(1.6,0.7,0.15))*pow(ph, 28.0)*3.5*step(Ly.w*0.15, 1.0);
    }
    if (id == 1) {
      float fid = floor(p.z/0.27 + 0.5), on = step(0.82, h12(vec2(cell*3.1 + fid, floor(uTime*2.4 + h12(vec2(cell, fid))*9.0))));
      col += vec3(1.6,0.8,0.25)*on*2.5*(0.5 + 0.5*n.y);
    }
    if (id == 0) col += vec3(0.1,0.7,1.3)*pow(max(0.0, sin(p.x*9.0 - uTime*4.0 + h12(vec2(floor(p.z/0.27 + 0.5), 4.0))*6.0)), 20.0)*0.9;
    col = mix(col, fogC, 1.0 - exp(-max(t - uFocus, 0.0)/(uFocus*4.0 + 1.0)));
  }
  O = vec4(col, 0.0);
}`;
