// Scale 8-10: the coast and the whole planet. One shader from 2 km up to 35,000 km. Units: km, origin = our street.
// City lights are line families (street grid, avenues, arterials, highways) that filter themselves by pixel footprint,
// so the same ground works at every altitude. Atmosphere is a real single-scattering integral.
GLSL.geo = GLSL.common + `
const float R = 6371.0;
const vec3 SUN = vec3(0.2649, -0.9272, -0.2649);
vec2 sph(vec3 ro, vec3 rd, float h){
  vec3 oc = ro + vec3(0.0, R, 0.0);
  float b = dot(oc, rd), c = dot(ro, ro) + 2.0*R*ro.y - 2.0*R*h - h*h, d = b*b - c;
  if (d < 0.0) return vec2(1e9, -1e9);
  float s = sqrt(d), q = -b + (b < 0.0 ? s : -s);
  float t0 = c/q, t1 = q;
  return vec2(min(t0, t1), max(t0, t1));
}
float vedge(vec2 p){
  vec2 i = floor(p), f = fract(p); float d1 = 8.0, d2 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    vec2 g = vec2(float(x), float(y)); float d = length(g + h22(i + g) - f);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
  }
  return d2 - d1;
}
float gridL(vec2 q, float pitch, float width, float fp){
  vec2 g = abs(fract(q/pitch + 0.5) - 0.5)*pitch;
  vec2 l = 1.0 - smoothstep(width*0.5, width*0.5 + fp, g);
  float sharp = max(l.x, l.y)*width/(width + fp), avg = 2.0*width/pitch;
  return mix(sharp, avg, smoothstep(pitch*0.15, pitch*0.7, fp));
}
float vorL(vec2 p, float scale, float width, float fp){
  float e = vedge(p/scale), w = width/scale, f = fp/scale;
  float sharp = (1.0 - smoothstep(w, w + f*1.5, e))*w/(w + f), avg = w*2.2;
  return mix(sharp, avg, smoothstep(0.15, 0.6, f));
}
float landAt(vec3 n, vec2 q, float r){
  float big = fbm3(n*2.2 + vec3(4.1, 1.3, 7.7)) - 0.5 + (fbm3(n*11.0) - 0.5)*0.3 + (fbm3(n*45.0) - 0.5)*0.05;
  vec3 dn = n - vec3(0.0, 1.0, 0.0); big += 0.26*exp(-dot(dn, dn)*14.0);
  float coast = 10.5 + 7.0*(vn(vec2(q.y*0.07, 3.0)) - 0.5) + 5.0*(fbm(q*0.22) - 0.5) + 1.2*(fbm(q*1.7) - 0.5) - q.x;
  return mix(big, clamp(coast/40.0, -0.3, 0.3), exp(-r*r/(2.0*130.0*130.0)));
}
vec3 stars(vec3 d){
  vec3 c = vec3(0.0);
  for (int k = 0; k < 3; k++) {
    vec3 q = d*(260.0*pow(1.8, float(k))), i = floor(q); float h = h13(i + float(k)*31.0);
    if (h > 0.982) { vec3 o = (vec3(h13(i + 1.1), h13(i + 2.2), h13(i + 3.3)) - 0.5)*0.6; float r = length(fract(q) - 0.5 - o);
      c += mix(vec3(0.7, 0.8, 1.0), vec3(1.0, 0.85, 0.7), h13(i + 5.0))*smoothstep(0.17, 0.0, r)*(0.35 + 3.0*pow(h13(i + 7.0), 6.0)); }
  }
  float band = exp(-pow(dot(d, normalize(vec3(0.5, 0.3, 0.8)))*4.0, 2.0));
  return c + band*vec3(0.012, 0.012, 0.022)*(0.5 + 2.0*fbm3(d*6.0))*smoothstep(0.3, 0.7, fbm3(d*14.0));
}
vec3 atmos(vec3 ro, vec3 rd, float tSurf, out vec3 trans){
  trans = vec3(1.0);
  const float HA = 170.0, HR = 15.0, HM = 3.5, bM = 2.2e-3;
  vec3 bR = vec3(5.8, 13.5, 33.1)*1e-3*0.6;
  vec2 s = sph(ro, rd, HA);
  if (s.y < 0.0) return vec3(0.0);
  float t0 = max(s.x, 0.0), t1 = min(s.y, tSurf), ds = (t1 - t0)/24.0;
  if (t1 <= t0) return vec3(0.0);
  vec3 sum = vec3(0.0), od = vec3(0.0); float mu = dot(rd, SUN);
  float pR = 3.0/(16.0*PI)*(1.0 + mu*mu), g = 0.76, pM = 3.0/(8.0*PI)*((1.0 - g*g)*(1.0 + mu*mu))/((2.0 + g*g)*pow(1.0 + g*g - 2.0*g*mu, 1.5));
  for (int i = 0; i < 24; i++) {
    vec3 p = ro + rd*(t0 + (float(i) + 0.5)*ds), oc = p + vec3(0.0, R, 0.0);
    float alt = length(oc) - R, dR = exp(-alt/HR)*ds, dM = exp(-alt/HM)*ds;
    od += bR*dR + bM*dM;
    float b = dot(oc, SUN), d = b*b - (dot(oc, oc) - R*R);
    if (!(b < 0.0 && d > 0.0)) {
      float s2 = -b + sqrt(max(b*b - (dot(oc, oc) - (R + HA)*(R + HA)), 0.0)), ds2 = s2/6.0, odR = 0.0, odM = 0.0;
      for (int j = 0; j < 6; j++) { float a2 = length(oc + SUN*(float(j) + 0.5)*ds2) - R; odR += exp(-a2/HR)*ds2; odM += exp(-a2/HM)*ds2; }
      sum += exp(-(bR*odR + bM*odM) - od)*(bR*dR*pR + bM*dM*pM);
    }
  }
  trans = exp(-od);
  return sum*vec3(1.0, 0.93, 0.85)*110.0;
}
void main(){
  vec3 ro, rd; camRay(ro, rd);
  vec2 gs = sph(ro, rd, 0.0);
  bool hitG = gs.x > 0.0 && gs.x < gs.y;
  float tS = hitG ? gs.x : 1e9, camAlt = length(ro + vec3(0.0, R, 0.0)) - R;
  vec3 col = vec3(0.0);
  if (hitG) {
    vec3 P = ro + rd*tS, n = normalize(P + vec3(0.0, R, 0.0)), v = -rd;
    vec2 q = P.xz; float r = length(q), fp = tS*pixA()/max(dot(n, v), 0.15);
    float sg = landAt(n, q, r), land = smoothstep(-0.004 - fp*0.0003, 0.004 + fp*0.0003, sg);
    float urban = exp(-r*r/110.0);
    urban = max(urban, 0.55*pow(sat(fbm(q*0.11) - 0.6)*4.0, 2.0)*smoothstep(450.0, 120.0, r));
    float pc = pow(sat((fbm3(n*70.0) - 0.58)*4.0), 2.0)*(0.35 + 0.65*exp(-max(sg, 0.0)*14.0));
    urban = max(urban, pc*smoothstep(150.0, 600.0, r));
    vec2 sq = q - vec2(0.0, -0.01225) - 0.022;
    // bend the highways so they read as roads, not cells
    vec2 wq = q + 7.0*(vec2(fbm(q*0.13), fbm(q*0.13 + 7.3)) - 0.5) + 1.4*(vec2(fbm(q*0.7 + 3.1), fbm(q*0.7 + 11.9)) - 0.5);
    // uneven blocks and avenues, so the grid isn't graph paper
    float blockv = mix(0.1 + 1.8*pow(h12(floor(q/0.44)), 1.4), 0.85, smoothstep(0.08, 0.3, fp));
    float lines = urban*(gridL(sq, 0.044, 0.006, fp)*0.8*blockv*mix(0.25 + 1.5*vn(q*11.0), 1.0, smoothstep(0.03, 0.1, fp)) + gridL(q, 0.44, 0.012, fp)*1.1*(0.15 + 1.5*vn(q*3.0 + 5.0)) + vorL(wq, 1.6, 0.022, fp)*0.9 + 0.07*smoothstep(0.2, 0.01, fp)) + vorL(wq, 13.0, 0.07, fp)*(0.08 + 0.26*urban) + vorL(q, 70.0, 0.6, fp)*0.05*urban;
    vec2 lotq = (q - vec2(0.0, -0.01225))/0.044 + 0.5, lf = abs(fract(lotq) - 0.5);
    float lh = h12(floor(lotq)), lotFine = step(0.25, lh)*(0.35 + 0.65*h12(floor(lotq) + 5.0))*(1.0 - smoothstep(0.31 - fp/0.044, 0.33 + fp/0.044, max(lf.x, lf.y)))*0.08;
    lines += urban*mix(lotFine, 0.012, smoothstep(0.008, 0.04, fp));
    // dark parks and bright centres break up the even fill
    lines *= mix(1.0, 0.4 + 1.15*smoothstep(0.34, 0.66, fbm(q*0.95)), smoothstep(0.003, 0.03, fp)*(1.0 - smoothstep(1.0, 6.0, fp)));
    lines *= 1.0 + 2.2*smoothstep(0.5, 20.0, fp);
    vec3 sod = mix(vec3(1.0, 0.52, 0.18), vec3(0.85, 0.92, 1.0), sat(fbm(q*0.3)*1.2 - 0.5));
    float nl = dot(n, SUN), day = smoothstep(-0.1, 0.25, nl);
    vec3 terr = mix(vec3(0.02, 0.028, 0.024), vec3(0.06, 0.05, 0.036), fbm3(n*25.0));
    vec3 albL = mix(terr, vec3(0.7), smoothstep(0.82, 0.95, abs(n.z)));
    vec3 albO = vec3(0.003, 0.008, 0.02);
    vec3 alb = mix(albO, albL, land);
    vec3 moon = vec3(0.5, 0.58, 0.8)*0.5*sat(dot(n, normalize(vec3(0.4, 0.7, 0.6))) + 0.15);
    vec3 albD = mix(vec3(0.02, 0.07, 0.17), mix(vec3(0.09, 0.085, 0.05), vec3(0.03, 0.09, 0.03), fbm3(n*18.0)), land);
    col = alb*moon*(1.0 - day) + albD*vec3(7.0, 6.5, 6.0)*sat(nl)*day;
    col += vec3(0.06, 0.14, 0.34)*pow(1.0 - sat(dot(n, v)), 3.5)*2.5;
    col += sod*lines*land*(1.0 - day)*0.9*(1.0 - 0.2*smoothstep(0.1, 3.0, fp));
    vec3 h = normalize(v + SUN); col += vec3(1.0, 0.9, 0.8)*pow(sat(dot(n, h)), 400.0)*(1.0 - land)*day*2.0;
    float cd = smoothstep(0.0, 1.0, camAlt/30.0);
    if (camAlt > 8.0) {
      vec2 cs = sph(ro, rd, 8.0);
      if (cs.x > 0.0 && cs.x < tS) {
        vec3 cn = normalize(ro + rd*cs.x + vec3(0.0, R, 0.0)), w = cn*5.0;
        w += 1.4*vec3(fbm3(w*1.1), fbm3(w*1.1 + 7.0), fbm3(w*1.1 + 13.0));
        float cl = smoothstep(0.52, 0.78, fbm3(w*1.7) + (fbm3(cn*60.0) - 0.5)*0.25);
        cl *= mix(0.15, 1.0, smoothstep(30.0, 400.0, length((ro + rd*cs.x).xz)))*cd;
        float cday = smoothstep(-0.1, 0.25, dot(cn, SUN));
        vec3 under = sod*urban*0.1*smoothstep(0.1, 3.0, 8.0/max(1.0, cs.x*0.0 + 1.0));
        vec3 ccol = vec3(0.012, 0.016, 0.026)*(0.4 + 0.6*sat(dot(cn, normalize(vec3(0.4, 0.7, 0.6))) + 0.2)) + vec3(0.9, 0.93, 1.0)*cday*2.2 + under;
        col = mix(col, ccol, cl*0.92);
      }
    }
  } else {
    col = stars(rd);
    vec3 oc0 = ro + vec3(0.0, R, 0.0); float tc0 = -dot(oc0, rd), dmin = length(oc0 + rd*tc0) - R;
    if (tc0 > 0.0 && dmin > 0.0) col += vec3(0.08, 0.55, 0.25)*exp(-pow((dmin - 95.0)/30.0, 2.0))*0.45;
  }
  float mu = dot(rd, SUN);
  if (!hitG) col += vec3(1.0, 0.92, 0.78)*(smoothstep(0.99997, 0.999995, mu)*50.0);
  vec3 tr; vec3 a = atmos(ro, rd, tS, tr);
  col = col*tr + a;
  col += vec3(1.0, 0.8, 0.55)*(pow(max(mu, 0.0), 2200.0)*5.0 + pow(max(mu, 0.0), 220.0)*0.35 + pow(max(mu, 0.0), 24.0)*0.02)*(hitG ? 0.0 : 1.0 + 0.0);
  O = vec4(col, 0.0);
}`;
