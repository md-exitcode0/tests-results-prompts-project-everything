// Scale 3+4: the GPU die floorplan, its package and the whole laptop motherboard. Units: mm, origin = package centre, PCB top y=0.
// Everything is analytic (boxes, cylinders, capsules, DDA grids of SMD parts), so it is exact and cheap.
(function () {
const B = [], add = (c, h, m) => B.push([c, h, m]);
add([0,0.6,0],[22,0.6,22],1); add([0,1.6,0],[8,0.4,10],2);
for (const s of [-1, 1]) { add([0,1.5,s*20.6],[21.5,0.3,0.9],7); add([s*20.6,1.5,0],[0.9,0.3,19.7],7); }
for (const [x,z,hx,hz] of [[-33,-13,6.5,7],[-33,13,6.5,7],[33,-13,6.5,7],[33,13,6.5,7],[-12,-34,7,6.5],[12,-34,7,6.5],[-12,34,7,6.5],[12,34,7,6.5]]) add([x,0.6,z],[hx,0.6,hz],3);
for (let i = 0; i < 6; i++) { const z = -36 + i*12.4; add([-54,3,z],[4.8,3,4.8],4); add([-44,0.5,z],[2.6,0.5,3.2],3); }
add([72,0.7,-14],[19,0.7,19],1); add([72,1.8,-14],[6,0.4,9],12);
add([22,1.6,-47],[16,1.6,3],10); add([50,1.4,37],[9,1.4,3],10); add([96,2,38],[9,2,4],10);
for (const x of [-48, 30, 108]) add([x,-0.5,100],[37,3.2,52],8);
add([-112,0,115],[8,3,40],10); add([172,0,115],[8,3,40],10);
add([-124.5,2,55],[1.5,6,111],7); add([184.5,2,55],[1.5,6,111],7); add([30,2,-55.5],[156,6,1.5],7); add([30,2,165.5],[156,6,1.5],7);
add([-92,1,-46],[28,4,7],11); add([152,1,-46],[28,4,7],11);
const C = [[-30,-46],[-22,-46],[-14,-46],[44,-46],[52,-46],[60,-46],[96,-34],[96,-24],[96,-14],[96,-4]];
const f = v => v.map(x => x.toFixed(3)).join(',');
GLSL.board = GLSL.common + `
const int NB = ${B.length}, NC = ${C.length};
const vec3 BC[NB] = vec3[NB](${B.map(b => 'vec3(' + f(b[0]) + ')').join(',')});
const vec3 BH[NB] = vec3[NB](${B.map(b => 'vec3(' + f(b[1]) + ')').join(',')});
const float BM[NB] = float[NB](${B.map(b => b[2].toFixed(1)).join(',')});
const vec2 CC[NC] = vec2[NC](${C.map(c => 'vec2(' + f(c) + ')').join(',')});
const vec2 PCBX = vec2(-60.0, 118.0), PCBZ = vec2(-52.0, 44.0);
float capI(vec3 ro, vec3 rd, vec3 pa, vec3 pb, float ra, out vec3 n){
  vec3 ba = pb - pa, oa = ro - pa;
  float baba = dot(ba,ba), bard = dot(ba,rd), baoa = dot(ba,oa), rdoa = dot(rd,oa), oaoa = dot(oa,oa);
  float a = baba - bard*bard, b = baba*rdoa - baoa*bard, c = baba*oaoa - baoa*baoa - ra*ra*baba, h = b*b - a*c;
  if (h >= 0.0) {
    float t = (-b - sqrt(h))/a, y = baoa + t*bard;
    if (y > 0.0 && y < baba) { n = normalize((oa + t*rd - ba*y/baba)/ra); return t; }
    vec3 oc = y <= 0.0 ? oa : ro - pb; b = dot(rd, oc); c = dot(oc,oc) - ra*ra; h = b*b - c;
    if (h > 0.0) { float t2 = -b - sqrt(h); n = normalize(oc + t2*rd); return t2; }
  }
  return -1.0;
}
float cylI(vec3 ro, vec3 rd, vec2 c, float r, float hc, out vec3 n){
  vec2 oc = ro.xz - c; float a = dot(rd.xz, rd.xz), b = dot(oc, rd.xz), cc = dot(oc,oc) - r*r, d = b*b - a*cc, tb = 1e9;
  if (d > 0.0) { float t = (-b - sqrt(d))/a, y = ro.y + rd.y*t; if (t > 0.0 && y > 0.0 && y < hc) { tb = t; n = normalize(vec3(oc.x + rd.x*t, 0.0, oc.y + rd.z*t)); } }
  float tt = (hc - ro.y)/rd.y;
  if (tt > 0.0 && tt < tb && length(ro.xz + rd.xz*tt - c) < r) { tb = tt; n = vec3(0,1,0); }
  return tb < 1e8 ? tb : -1.0;
}
bool smdOK(int kind, vec2 cc, vec2 c){
  float h = h12(c + float(kind)*17.0);
  if (kind == 0) return abs(cc.x) < 19.5 && abs(cc.y) < 19.5 && !(abs(cc.x) < 9.8 && abs(cc.y) < 11.8) && h > 0.12;
  if (cc.x < PCBX.x + 2.0 || cc.x > PCBX.y - 2.0 || cc.y < PCBZ.x + 2.0 || cc.y > PCBZ.y - 2.0) return false;
  if (abs(cc.x) < 42.0 && abs(cc.y) < 44.0) return false;
  if (cc.x < -38.0 && cc.y > -44.0 && cc.y < 34.0) return false;
  if (cc.x > 48.0 && cc.x < 104.0 && cc.y > -40.0 && cc.y < 12.0) return false;
  return h > 0.4;
}
float smdI(vec3 ro, vec3 rd, float tmax, int kind, out vec3 n){
  float S = kind == 0 ? 1.5 : 3.2, y0 = kind == 0 ? 1.2 : 0.0, hm = kind == 0 ? 0.5 : 1.2;
  float ta = (y0 + hm - ro.y)/rd.y, tb = (y0 - ro.y)/rd.y;
  float t0 = max(min(ta, tb), 0.0), t1 = min(max(ta, tb), tmax);
  if (t0 >= t1) return -1.0;
  vec2 c = floor((ro.xz + rd.xz*t0)/S), st = sign(rd.xz), td = S/abs(rd.xz), tm = ((c + max(st, 0.0))*S - ro.xz)/rd.xz;
  for (int i = 0; i < 14; i++) {
    vec2 cc = (c + 0.5)*S;
    if (smdOK(kind, cc, c)) {
      float sw = kind == 0 ? (abs(cc.x) > abs(cc.y) ? 1.0 : 0.0) : (h12(c*1.3) > 0.5 ? 1.0 : 0.0);
      vec3 hs = kind == 0 ? vec3(mix(0.5, 0.25, sw), 0.25, mix(0.25, 0.5, sw)) : vec3(mix(1.0, 0.55, sw), 0.45 + 0.7*h12(c + 3.0), mix(0.55, 1.0, sw));
      vec3 ctr = vec3(cc.x, y0, cc.y);
      vec2 h = boxI(ro, rd, ctr - vec3(hs.x, 0.0, hs.z), ctr + vec3(hs.x, 2.0*hs.y, hs.z));
      if (h.x < h.y && h.x > 0.0 && h.x < tmax) { n = boxN(ro + rd*h.x, ctr + vec3(0.0, hs.y, 0.0), hs); return h.x; }
    }
    if (tm.x < tm.y) { if (tm.x > t1) break; c.x += st.x; tm.x += td.x; } else { if (tm.y > t1) break; c.y += st.y; tm.y += td.y; }
  }
  return -1.0;
}
float traceB(vec3 ro, vec3 rd, float tmax, out vec3 n, out float mat){
  float best = tmax; mat = 0.0; n = vec3(0,1,0); vec3 nn;
  for (int i = 0; i < NB; i++) { vec2 h = boxI(ro, rd, BC[i] - BH[i], BC[i] + BH[i]);
    if (h.x < h.y && h.x > 0.0 && h.x < best) { best = h.x; n = boxN(ro + rd*h.x, BC[i], BH[i]); mat = BM[i]; } }
  for (int i = 0; i < NC; i++) { float t = cylI(ro, rd, CC[i], 3.4, 7.0, nn); if (t > 0.0 && t < best) { best = t; n = nn; mat = 13.0; } }
  float t = capI(ro, rd, vec3(60,3.4,-20), vec3(150,3.4,-44), 1.9, nn); if (t > 0.0 && t < best) { best = t; n = nn; mat = 6.0; }
  t = capI(ro, rd, vec3(60,3.4,-8), vec3(138,3.4,-40), 1.9, nn); if (t > 0.0 && t < best) { best = t; n = nn; mat = 6.0; }
  t = smdI(ro, rd, best, 0, nn); if (t > 0.0 && t < best) { best = t; n = nn; mat = 5.0; }
  t = smdI(ro, rd, best, 1, nn); if (t > 0.0 && t < best) { best = t; n = nn; mat = 5.0; }
  for (int k = 0; k < 2; k++) {
    vec2 fc = k == 0 ? vec2(-92.0, -5.0) : vec2(152.0, -5.0);
    float tp = (4.0 - ro.y)/rd.y;
    if (tp > 0.0 && tp < best) { vec2 q = ro.xz + rd.xz*tp - fc; float r = length(q);
      if (r < 7.0) { best = tp; mat = 15.0; n = vec3(0,1,0); }
      else if (r < 28.0) { float a = atan(q.y, q.x) + r*0.05 - uTime*38.0; if (fract(a*33.0/TAU) < 0.5) { best = tp; mat = 14.0; n = normalize(vec3(0.15*sin(a*33.0), 1.0, 0.15*cos(a*33.0))); } }
      else if (r < 32.0) { best = tp; mat = 15.0; n = vec3(0,1,0); } }
  }
  float tg = -ro.y/rd.y;
  if (tg > 0.0 && tg < best) { vec3 q = ro + rd*tg;
    if (q.x > PCBX.x && q.x < PCBX.y && q.z > PCBZ.x && q.z < PCBZ.y) { best = tg; mat = 20.0; n = vec3(0,1,0); } }
  tg = (-4.0 - ro.y)/rd.y;
  if (tg > 0.0 && tg < best) { best = tg; mat = 21.0; n = vec3(0,1,0); }
  return best;
}
float shadowB(vec3 ro, vec3 rd){
  for (int i = 0; i < NB; i++) { vec2 h = boxI(ro, rd, BC[i] - BH[i], BC[i] + BH[i]); if (h.x < h.y && h.x > 0.0) return 0.1; }
  vec3 nn;
  for (int i = 0; i < NC; i++) if (cylI(ro, rd, CC[i], 3.4, 7.0, nn) > 0.0) return 0.1;
  return 1.0;
}
float aoB(vec3 p){
  float ao = 1.0;
  for (int i = 0; i < NB; i++) { if (p.y > BC[i].y + BH[i].y + 0.02) continue;
    float dd = length(max(abs(p - BC[i]) - BH[i], 0.0)); ao = min(ao, mix(0.4, 1.0, smoothstep(0.0, 0.9 + BH[i].y*0.7, dd))); }
  return ao;
}
// the GPU die: floorplan with thin-film colours and lit logic
vec3 dieSurf(vec2 uv, float fp, float ndv, out vec3 em){
  em = vec3(0.0);
  vec2 a = abs(uv);
  float edge = min(8.0 - a.x, 10.0 - a.y), thick = 1.0, br = 0.5;
  if (edge < 0.22) { thick = 0.3; br = 1.3; }
  else if (edge < 1.3) { float s = (8.0 - a.x) < (10.0 - a.y) ? uv.y : uv.x;
    thick = 1.55 + 0.35*h11(floor(s/1.1)); br = 0.35 + 0.5*step(0.5, fract(s/0.16)); }
  else if (a.y < 0.85) { thick = 2.35 + 0.2*h11(floor(uv.x/0.9)); br = 0.3 + 0.35*step(0.5, fract(uv.x/0.05)); }
  else {
    vec2 g = vec2((uv.x + 6.8)/4.5333, (a.y - 0.85)/4.0), id = floor(g), f = fract(g);
    id.y += uv.y < 0.0 ? 10.0 : 0.0;
    vec2 ch = min(f, 1.0 - f)*vec2(4.5333, 4.0);
    if (min(ch.x, ch.y) < 0.09) { thick = 0.5; br = 0.08; }
    else { vec2 g2 = f*vec2(2.0, 4.0), id2 = floor(g2), f2 = fract(g2);
      float sid = h12(id*7.1 + id2*1.9);
      if (f2.y < 0.42) { thick = 2.1 + 0.25*sid; br = 0.35 + 0.4*step(0.5, fract(uv.x/0.03)); }
      else { vec2 lc = floor(uv/0.045); float hb = h12(lc + id*3.0);
        thick = 1.2 + 0.25*hb + 0.3*sid; br = 0.45 + 0.45*hb;
        float ac = pow(vn(vec2(sid*40.0 + id2.x*3.0, uTime*1.6 + sid*9.0)), 4.0);
        em = vec3(1.0, 0.42, 0.08)*ac*(0.4 + 0.9*hb)*2.2*step(0.5, h12(lc*1.7 + 4.0)); } }
  }
  float lodM = 1.0 - smoothstep(0.003, 0.02, fp);
  float m7 = step(abs(fract((uv.x - 1.7045)/0.009 + 0.5) - 0.5)*0.009, 0.0018);
  float m6 = step(abs(fract((uv.y + 2.2982)/0.0036 + 0.5) - 0.5)*0.0036, 0.0007);
  br *= 1.0 + lodM*(m7*0.9 - 0.45) + lodM*(1.0 - smoothstep(0.0008, 0.005, fp))*(m6*0.35 - 0.1);
  em *= 1.0 + lodM*(m7*2.0 - 1.0);
  vec3 irid = 0.5 + 0.5*cos(TAU*(thick*(0.8 + 0.45*(1.0 - ndv)) + vec3(0.0, 0.33, 0.67)));
  return mix(vec3(0.5, 0.52, 0.6), irid, 0.5)*br*0.75;
}
vec3 pcbSurf(vec2 p, out vec3 em){
  em = vec3(0.0);
  vec2 g = p/9.0, id = floor(g), f = fract(g) - 0.5; float r = h12(id), dir = floor(r*4.0);
  float c = dir < 1.0 ? f.y : dir < 2.0 ? f.x : dir < 3.0 ? (f.x + f.y)*0.7071 : (f.x - f.y)*0.7071;
  float d = abs(fract(c*18.0) - 0.5)/18.0*9.0;
  float tr = smoothstep(0.1, 0.07, d)*step(abs(c), 0.3)*step(0.3, h12(id + 5.0));
  vec2 vg = p/1.8, vi = floor(vg); float via = smoothstep(0.3, 0.24, length((fract(vg) - 0.5)*1.8))*step(0.9, h12(vi + 9.0));
  vec3 col = vec3(0.006, 0.011, 0.011) + vec3(0.016, 0.026, 0.022)*tr + vec3(0.8, 0.5, 0.18)*via*0.5;
  if (length(p - vec2(0.0, 0.0)) < 70.0) em = vec3(0.1, 0.7, 1.2)*tr*step(0.93, h12(id + floor(uTime*2.5 + r*7.0)))*1.4;
  return col;
}
void main(){
  vec3 ro, rd; camRay(ro, rd);
  vec3 L = normalize(vec3(-0.45, 0.8, 0.4) + vec3(uLJ.x, 0.0, uLJ.y)*0.14), n, v = -rd, col = vec3(0.002, 0.003, 0.006), em = vec3(0.0);
  float mat, t = traceB(ro, rd, 1e5, n, mat);
  if (mat > 0.5) {
    vec3 p = ro + rd*t; float fp = t*pixA(), ndv = sat(dot(n, v));
    vec3 alb = vec3(0.3); float metal = 0.0, rough = 0.5, ao = 1.0;
    if (mat == 2.0 || mat == 12.0) {
      if (n.y > 0.5) { alb = dieSurf(mat == 2.0 ? p.xz : p.xz*0.3, fp, ndv, em); metal = 0.55; rough = 0.16; }
      else { alb = vec3(0.1, 0.1, 0.13); rough = 0.4; }
      if (mat == 12.0) em *= 0.3;
    } else if (mat == 1.0) { alb = vec3(0.013, 0.05, 0.04); rough = 0.38; alb += 0.03*step(0.5, fract(p.x*1.3))*step(0.5, fract(p.z*1.3)); if (n.y > 0.5) ao = aoB(p); }
    else if (mat == 3.0) { alb = vec3(0.012); rough = 0.42; if (n.y > 0.5) { vec2 q = p.xz*2.2; alb += 0.1*step(0.45, h12(floor(q*vec2(3.0, 1.0))))*step(abs(fract(q.y) - 0.5), 0.15)*step(1.0, mod(floor(q.y), 2.0) + 1.0); } }
    else if (mat == 4.0) { alb = vec3(0.07, 0.07, 0.075); rough = 0.55; }
    else if (mat == 5.0) { alb = n.y > 0.5 ? vec3(0.13, 0.085, 0.05) : vec3(0.7, 0.7, 0.72); metal = n.y > 0.5 ? 0.0 : 1.0; rough = 0.4; }
    else if (mat == 6.0) { alb = vec3(0.95, 0.58, 0.4); metal = 1.0; rough = 0.22; }
    else if (mat == 7.0) { alb = vec3(0.3, 0.31, 0.33); metal = 1.0; rough = 0.42; }
    else if (mat == 8.0) { alb = vec3(0.012, 0.012, 0.014); rough = 0.6; if (n.y > 0.5) alb += 0.05*step(0.5, fract(p.x*0.06))*step(abs(fract(p.z*0.04) - 0.5), 0.3); }
    else if (mat == 10.0) { alb = vec3(0.02); rough = 0.5; if (n.y > 0.5) alb += 0.5*step(0.5, fract(p.x*0.8))*step(abs(fract(p.z*0.5) - 0.5), 0.3)*0.1; }
    else if (mat == 11.0) { float s = fract(p.x*0.7); alb = mix(vec3(0.9, 0.55, 0.38), vec3(0.02), step(0.45, s)); metal = step(s, 0.45); rough = 0.3; }
    else if (mat == 13.0) { alb = n.y > 0.5 ? vec3(0.55, 0.57, 0.6) : vec3(0.02, 0.02, 0.03); metal = n.y > 0.5 ? 1.0 : 0.0; rough = 0.3; }
    else if (mat == 14.0) { alb = vec3(0.025, 0.027, 0.03); rough = 0.35; }
    else if (mat == 15.0) { alb = vec3(0.09, 0.09, 0.1); metal = 1.0; rough = 0.35; }
    else if (mat == 20.0) { alb = pcbSurf(p.xz, em); rough = 0.35; ao = aoB(p); }
    else { alb = vec3(0.08, 0.085, 0.09); metal = 1.0; rough = 0.5; ao = aoB(p); }
    float sh = shadowB(p + n*0.003, L);
    col = pbr(alb, metal, rough, n, v, L, vec3(3.2))*sh*ao;
    vec3 Lf = normalize(vec3(0.7, 0.5, -0.5)); col += pbr(alb, metal, rough, n, v, Lf, vec3(0.5, 0.8, 1.6)*0.45)*ao;
    float F = 0.04 + 0.96*pow(1.0 - ndv, 5.0);
    col += env(reflect(rd, n))*mix(vec3(F), alb, metal)*(mat == 2.0 || mat == 12.0 ? 0.9 : 0.5)*ao;
    col += alb*vec3(0.02, 0.03, 0.05)*ao + em*3.0;
  }
  O = vec4(col, 0.0);
}`;
})();
