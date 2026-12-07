// Scale 6-7: the apartment facade (our lit window is the portal back into the room) and the rainy neon city.
// Buildings sit on a 44 m lot grid walked with a 2D DDA; wet streets trace real mirror reflections. Units: metres.
GLSL.city = GLSL.common + `
uniform float uPortal;
const float S = 44.0, GY = -28.0;
const vec2 GO = vec2(0.0, -12.25);
vec4 bld(vec2 c){
  float s = h12(c*1.37 + 11.0);
  if (c.x == 0.0 && c.y == 0.0) return vec4(14.0, 14.0, 44.0, 0.37);
  float H = (11.0 + 40.0*s*s)*mix(1.5, 0.55, smoothstep(0.0, 28.0, length(c)));
  if (h12(c*5.7 + 1.0) > 0.93) H = 1.5;
  if (h12(c*2.11 + 3.0) > 0.9 && length(c) > 3.0) H = 70.0 + 80.0*h12(c + 9.0);
  if (abs(c.x) <= 1.0 && c.y >= 1.0 && c.y <= 7.0) H = 8.0 + 14.0*s;
  return vec4(9.0 + 5.0*h12(c + 1.0), 9.0 + 5.0*h12(c + 2.0), H, s);
}
float trace(vec3 ro, vec3 rd, float tmax, int steps, out vec3 n, out vec2 cell, out float part){
  float tTop = 0.0, maxY = GY + 190.0;
  if (ro.y > maxY) { if (rd.y >= 0.0) return -1.0; tTop = (maxY - ro.y)/rd.y; }
  vec2 o = ro.xz - GO, c = floor((o + rd.xz*tTop)/S + 0.5), st = sign(rd.xz), td = S/abs(rd.xz), tm = ((c + 0.5*st)*S - o)/rd.xz;
  for (int i = 0; i < 96; i++) {
    if (i >= steps) break;
    vec4 b = bld(c); vec2 ctr = GO + c*S;
    vec3 mn = vec3(ctr.x - b.x, GY, ctr.y - b.y), mx = vec3(ctr.x + b.x, GY + b.z, ctr.y + b.y);
    vec2 h = boxI(ro, rd, mn, mx); float best = 1e9; part = 0.0;
    if (h.x < h.y && h.x > 0.0) { best = h.x; n = boxN(ro + rd*h.x, (mn + mx)*0.5, (mx - mn)*0.5); }
    if (b.w > 0.45 && !(c.x == 0.0 && c.y == 0.0)) {
      vec3 mn2 = vec3(ctr.x - b.x*0.62, GY + b.z, ctr.y - b.y*0.62), mx2 = vec3(ctr.x + b.x*0.62, GY + b.z*1.2, ctr.y + b.y*0.62);
      vec2 h2 = boxI(ro, rd, mn2, mx2);
      if (h2.x < h2.y && h2.x > 0.0 && h2.x < best) { best = h2.x; n = boxN(ro + rd*h2.x, (mn2 + mx2)*0.5, (mx2 - mn2)*0.5); part = 1.0; }
    }
    if (best < 1e8) { cell = c; return best; }
    float tn = min(tm.x, tm.y);
    if (tn > tmax) break;
    if (rd.y > 0.0 && ro.y + rd.y*tn > maxY) break;
    if (tm.x < tm.y) { c.x += st.x; tm.x += td.x; } else { c.y += st.y; tm.y += td.y; }
  }
  return -1.0;
}
float glyph(vec2 u, float seed){
  vec2 g = u*5.0, i = floor(g), f = fract(g) - 0.5;
  if (i.x < 0.5 || i.x > 3.5 || i.y < 0.5 || i.y > 3.5) return 0.0;
  float s = 0.0;
  if (h12(i + seed*13.0) > 0.45) s = max(s, step(abs(f.y), 0.17));
  if (h12(i*1.7 + seed*29.0) > 0.55) s = max(s, step(abs(f.x), 0.17));
  return s;
}
vec3 neonCol(float h){ return h < 0.3 ? vec3(1.0, 0.12, 0.5) : (h < 0.55 ? vec3(0.1, 0.8, 1.0) : (h < 0.8 ? vec3(1.0, 0.55, 0.12) : vec3(0.7, 0.25, 1.0))); }
vec3 skyc(vec3 rd){
  float k = sat(rd.y*1.6);
  vec3 c = mix(vec3(0.10, 0.05, 0.09), vec3(0.008, 0.012, 0.03), k);
  return c + vec3(0.07, 0.03, 0.05)*smoothstep(0.4, 0.8, fbm(rd.xz/(abs(rd.y) + 0.25)*1.6 + uTime*0.01))*(1.0 - 0.6*k);
}
vec3 glowAcc(vec3 ro, vec3 rd, float tHit, vec3 P, vec3 colr, float size){
  float tc = clamp(dot(P - ro, rd), 0.0, tHit), d = length(ro + rd*tc - P), r = max(size, tc*pixA()*1.3);
  return colr*(exp(-d*d/(r*r))*(size*size)/(r*r) + 0.02*exp(-d/(size*7.0))*size/r);
}
// facade of cell c, hit at p with normal n. returns colour; mask = portal opening
vec3 facade(vec3 p, vec3 n, vec2 c, float part, vec3 rd, float t, out float mask, out vec3 em){
  mask = 0.0; em = vec3(0.0);
  vec4 b = bld(c); float seed = b.w, fp = t*pixA();
  if (n.y > 0.5) {
    vec3 col = vec3(0.012, 0.013, 0.017)*(0.6 + 0.8*h12(floor(p.xz*0.4)));
    vec2 q = p.xz*0.5; vec2 ac = floor(q);
    if (h12(ac + seed*7.0) > 0.78) col += vec3(0.03)*smoothstep(0.1, 0.0, max(abs(fract(q.x) - 0.5), abs(fract(q.y) - 0.5)) - 0.3);
    if (b.z > 60.0) em += vec3(2.5, 0.1, 0.05)*pow(0.5 + 0.5*sin(uTime*2.4 + seed*20.0), 6.0)*smoothstep(1.5, 0.0, length(p.xz - GO - c*S));
    return col + vec3(0.06, 0.02, 0.08)*0.2;
  }
  bool xf = abs(n.x) > 0.5;
  float a = xf ? p.z : p.x, y = p.y;
  vec2 bay = vec2((a + 1.7 + seed*0.9)/3.4, (y + 0.2)/3.4); vec2 id = floor(bay), f = fract(bay)*3.4;
  bool ours = c.x == 0.0 && c.y == 0.0 && n.z > 0.5 && id.x == 0.0 && id.y == 0.0 && part < 0.5;
  vec3 h = h32(vec2(id.x*17.0 + id.y*3.0 + dot(c, vec2(131.0, 57.0)), id.y*7.0 + n.x*5.0 + n.z*11.0));
  vec3 wall = vec3(0.045, 0.047, 0.055)*(0.55 + 0.9*seed)*(0.8 + 0.4*fbm(vec2(a, y)*0.9));
  wall *= 1.0 - 0.5*smoothstep(0.0, 0.12, abs(fract(bay.y) - 0.0)*0.0 + (1.0 - fract(bay.y)))*0.0;
  wall *= 0.7 + 0.3*smoothstep(0.0, 0.25, f.y);
  float strk = smoothstep(0.55, 0.9, vn(vec2(a*2.5, y*0.08)))*0.5; wall *= 1.0 - strk*0.5;
  bool inWin = f.x > 0.9 && f.x < 2.5 && f.y > 1.05 && f.y < 2.35 && y > GY + 4.5;
  bool inFrame = f.x > 0.82 && f.x < 2.58 && f.y > 0.97 && f.y < 2.43 && y > GY + 4.5;
  vec3 col = wall;
  if (inFrame && !inWin) col = vec3(0.1, 0.1, 0.12);
  if (ours && inWin) { mask = uPortal; col = vec3(0.1, 0.06, 0.04)*(1.0 - uPortal); }
  else if (inWin) {
    float litP = 0.12 + 0.3*h11(seed*9.0 + c.x);
    if (h.x < litP) {
      vec3 lc = h.z < 0.5 ? vec3(1.0, 0.55, 0.24) : (h.z < 0.72 ? vec3(1.0, 0.82, 0.6) : (h.z < 0.9 ? vec3(0.5, 0.72, 1.0) : vec3(0.9, 0.25, 0.8)));
      vec3 tan = xf ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
      vec3 dir = vec3(dot(rd, tan), rd.y, dot(rd, -n));
      vec3 o = vec3(f.x - 0.9, f.y - 1.05, 0.0), sz = vec3(1.6, 1.3, 3.2);
      vec3 tb = mix(-o/dir, (sz - o)/dir, step(0.0, dir));
      float tt = min(min(tb.x, tb.y), tb.z); vec3 q = o + dir*tt;
      float lit = tb.z <= min(tb.x, tb.y) ? 0.75 : (tb.y <= tb.x ? (dir.y > 0.0 ? 1.0 : 0.25) : 0.55);
      if (tb.z <= min(tb.x, tb.y) && h12(floor(q.xy*3.0) + h.xy*40.0) > 0.7) lit *= 0.3;
      float blind = h.y > 0.62 ? step(0.5, fract(f.y*5.0))*0.5 + 0.35 : 1.0;
      col = lc*lit*blind*(0.5 + 0.4*h.y)*(1.0 + 0.15*sin(uTime*5.0 + h.x*90.0)*step(0.88, h.z));
      em = col*0.0;
    } else col = vec3(0.012, 0.015, 0.022) + vec3(0.05, 0.02, 0.06)*pow(1.0 - sat(abs(dot(n, rd))), 3.0);
  }
  float sh = h12(c*3.3 + n.xz*7.0 + 1.0);
  bool has = sh > 0.62 || (c.x == 0.0 && c.y == 0.0 && n.z > 0.5);
  float sx = (c.x == 0.0 && c.y == 0.0 && n.z > 0.5) ? 4.4 : (xf ? GO.y : GO.x) + (xf ? c.y : c.x)*S + (sh - 0.62)*28.0 - 8.0;
  if (has && part < 0.5) {
    float y0 = (c.x == 0.0 && c.y == 0.0) ? -12.0 : GY + 4.5, len = (c.x == 0.0 && c.y == 0.0) ? 18.0 : 7.0 + 10.0*h12(c + 4.0);
    vec2 su = vec2((a - sx)/1.6 + 0.5, (y - y0)/len);
    if (su.x > -0.05 && su.x < 1.05 && su.y > -0.01 && su.y < 1.0) {
      vec3 nc = neonCol(h12(c + n.xz + 2.0));
      float inside = step(0.0, su.x)*step(su.x, 1.0), cellN = len/1.7;
      vec2 gu = vec2(su.x, fract(su.y*cellN)); float gi = floor(su.y*cellN);
      float gl = glyph(gu, h12(vec2(gi, sh*50.0))), border = 1.0 - step(0.06, min(min(su.x, 1.0 - su.x), 0.5)) ;
      float fl = 0.88 + 0.12*sin(uTime*13.0 + sh*80.0)*step(0.7, h11(sh*3.0));
      em += nc*(gl*3.2 + border*0.0 + 0.16)*inside*fl; col = mix(col, vec3(0.02), inside*0.8);
    }
    col += neonCol(h12(c + n.xz + 2.0))*0.02*exp(-abs(a - sx)*0.6)*exp(-abs(y - (y0 + len*0.5))*0.12)*10.0*wall*8.0;
  }
  if (y < GY + 4.5) {
    float seg = floor(a/6.0), hs = h11(seg*7.7 + seed*50.0);
    vec3 sc = neonCol(hs)*mix(0.15, 0.6, hs);
    float glass = step(0.1, fract(a/6.0))*step(fract(a/6.0), 0.9)*step(GY + 0.6, y)*step(y, GY + 3.6);
    col = mix(col, vec3(0.01), glass); em += sc*glass*(0.7 + 0.5*h12(vec2(seg, floor(y*2.0))))*3.0;
  }
  return col;
}
vec3 groundCol(vec3 p, vec3 rd, float t, out vec3 em){
  em = vec3(0.0);
  vec2 q = p.xz - GO, c = floor(q/S + 0.5), l = q - c*S;
  float fp = t*pixA(), street = smoothstep(14.0 - fp, 14.0 + fp, max(abs(l.x), abs(l.y))), side = smoothstep(16.5 - fp, 16.5 + fp, max(abs(l.x), abs(l.y)));
  vec3 asph = vec3(0.012, 0.012, 0.015)*(0.7 + 0.6*fbm(p.xz*0.7));
  vec3 col = mix(vec3(0.03, 0.03, 0.035)*(0.7 + 0.5*vn(p.xz*2.0)), asph, side);
  float ln = (1.0 - smoothstep(0.1 + fp, 0.2 + fp, abs(abs(max(abs(l.x), abs(l.y))) - 22.0)))*step(0.5, fract(max(abs(l.x), abs(l.y)) == abs(l.x) ? p.z*0.16 : p.x*0.16))*side;
  col += vec3(0.25, 0.22, 0.12)*0.25*ln;
  for (int k = 0; k < 2; k++) {
    vec2 lamp = k == 0 ? vec2(floor(p.x/22.0 + 0.5)*22.0, GO.y + c.y*S + 15.2) : vec2(GO.x + c.x*S + 15.2, floor(p.z/22.0 + 0.5)*22.0);
    float d2 = dot(p.xz - lamp, p.xz - lamp);
    em += vec3(1.0, 0.55, 0.2)*5.0/(1.0 + d2/9.0)*0.1*side;
  }
  for (int k = 0; k < 2; k++) {
    float lane = k == 0 ? 1.0 : -1.0;
    float cx = floor(p.x/S + 0.5), cz = floor((p.z - GO.y)/S + 0.5);
    float h0 = h12(vec2(cx, cz + float(k)*9.0)), ph = fract(uTime*0.035*(0.8 + 0.4*h0) + h0)*S - S*0.5;
    vec2 car = vec2(cx*S + ph*lane, GO.y + cz*S + 22.0 + lane*3.2);
    float d2 = dot(p.xz - car - vec2(3.0*lane, 0.0), p.xz - car - vec2(3.0*lane, 0.0));
    em += (lane > 0.0 ? vec3(1.0, 0.95, 0.85) : vec3(1.0, 0.1, 0.05))*3.0*0.1/(1.0 + d2/9.0)*(1.0 - side);
  }
  col *= 1.0 + 0.0*street;
  return col;
}
void main(){
  vec3 ro, rd; camRay(ro, rd);
  if (ro.z < 1.76 && ro.x > -14.0 && ro.x < 14.0 && ro.y > -28.0 && ro.y < 16.0 && ro.z > -26.0) { O = vec4(0.0, 0.0, 0.0, 1.0); return; }
  vec3 n = vec3(0.0, 1.0, 0.0), em = vec3(0.0), col; vec2 cell = vec2(0.0); float part = 0.0, mask = 0.0, tmaxv = 6000.0;
  float t = trace(ro, rd, tmaxv, 90, n, cell, part), tg = rd.y < 0.0 ? (GY - ro.y)/rd.y : 1e9;
  bool hitB = t > 0.0 && t < tg, hitG = !hitB && tg < 1e8 && tg < 7000.0;
  float tEnd = hitB ? t : (hitG ? tg : 5000.0);
  if (hitB) {
    vec3 p = ro + rd*t; col = facade(p, n, cell, part, rd, t, mask, em);
    vec3 wet = n.y > 0.5 ? vec3(0.0) : vec3(1.0);
    float F = 0.04 + 0.96*pow(1.0 - sat(dot(n, -rd)), 5.0);
    col += skyc(reflect(rd, n))*F*0.6*wet;
  } else if (hitG) {
    vec3 p = ro + rd*tg; col = groundCol(p, rd, tg, em);
    float wetm = mix(0.25, 1.0, smoothstep(0.35, 0.65, fbm(p.xz*0.12)));
    vec3 nn = normalize(vec3((vn(p.xz*3.0) - 0.5)*0.05*(1.0 - wetm), 1.0, (vn(p.xz*3.0 + 9.0) - 0.5)*0.05*(1.0 - wetm)));
    vec3 rr = reflect(rd, nn); float F = 0.02 + 0.98*pow(1.0 - sat(dot(nn, -rd)), 5.0);
    vec3 n2; vec2 c2; float p2, m2; vec3 em2;
    vec3 refl = skyc(rr);
    float t2 = trace(p + vec3(0.0, 0.05, 0.0), rr, 1500.0, 40, n2, c2, p2);
    if (t2 > 0.0) { vec3 q2 = p + rr*t2; vec3 f2 = facade(q2, n2, c2, p2, rr, tg + t2, m2, em2); refl = f2 + em2; refl = mix(refl, skyc(rr)*0.4 + vec3(0.04, 0.02, 0.06), 1.0 - exp(-t2*0.0016)); }
    col = col*(1.0 - F*wetm*0.9) + refl*F*wetm*(0.35 + 0.65*sat(dot(nn, -rd)*0.0 + 1.0));
    col *= 0.8;
  } else col = skyc(rd);
  col += em;
  vec3 gl = vec3(0.0);
  if (!hitG || tg > 1.0) {
    vec2 o = ro.xz - GO; int ng = 0;
    for (int k = 0; k < 3; k++) {
      vec2 cc = floor((o + rd.xz*(tEnd*(0.15 + 0.35*float(k))))/S + 0.5);
      float hh = h12(cc + float(k)*3.0), ph = fract(uTime*0.035 + hh)*S - S*0.5;
      vec3 P1 = vec3(GO.x + cc.x*S + ph, GY + 0.8, GO.y + cc.y*S + 25.2), P2 = vec3(GO.x + cc.x*S - ph, GY + 0.8, GO.y + cc.y*S + 18.8);
      gl += glowAcc(ro, rd, tEnd, P1, vec3(1.0, 0.95, 0.85)*3.0, 0.55) + glowAcc(ro, rd, tEnd, P2, vec3(1.0, 0.12, 0.05)*3.0, 0.5);
      vec3 P3 = vec3(GO.x + cc.x*S + 15.2, GY + 7.0, GO.y + cc.y*S + 15.2);
      gl += glowAcc(ro, rd, tEnd, P3, vec3(1.0, 0.55, 0.2)*4.0, 0.6);
    }
  }
  float dens = 0.0042, b = 1.0/55.0, yy = ro.y - GY;
  float fogI = dens*exp(-max(yy, 0.0)*b)*(1.0 - exp(-rd.y*tEnd*b))/max(abs(rd.y)*b, 1e-4);
  if (abs(rd.y) < 1e-3) fogI = dens*exp(-max(yy, 0.0)*b)*tEnd;
  float fog = 1.0 - exp(-clamp(fogI, 0.0, 6.0));
  vec3 fogC = mix(vec3(0.03, 0.02, 0.06), vec3(0.20, 0.085, 0.10), exp(-max(ro.y + rd.y*tEnd*0.5 - GY, 0.0)/40.0)) + vec3(0.0, 0.05, 0.08)*vn(vec2(rd.x + ro.x*0.01, rd.z)*6.0)*0.4;
  col = mix(col, fogC, fog) + gl*(1.0 - 0.6*fog);
  O = vec4(col, mask);
}`;
