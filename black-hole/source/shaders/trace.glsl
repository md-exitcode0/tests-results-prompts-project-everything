// Backwards ray tracer around a Schwarzschild black hole (r_s = 1).
// Each pixel's light path is bent by integrating  a = -1.5 h^2 x / |x|^5,
// which reproduces the exact photon orbits in Schwarzschild coordinates.

#define MAXSTEPS 520

vec4 par(int i) { return texelFetch(paramTex, ivec2(i, 0), 0); }

float hash13(vec3 p) {
  uvec3 q = uvec3(ivec3(floor(p * 7.0))) * uvec3(1597334673u, 3812015801u, 2798796415u);
  uint n = (q.x ^ q.y ^ q.z) * 1597334673u;
  return float(n) * (1.0 / 4294967295.0);
}

vec4 hash43(uvec3 p) {
  p = p * 1664525u + 1013904223u;
  p.x += p.y * p.z; p.y += p.z * p.x; p.z += p.x * p.y;
  p ^= p >> 16u;
  p.x += p.y * p.z; p.y += p.z * p.x; p.z += p.x * p.y;
  uint w = p.x * p.y + p.z;
  return vec4(uvec4(p, w) >> 8u) * (1.0 / 16777216.0);
}

float noise3(vec3 x) {
  vec3 i = floor(x);
  vec3 f = x - i;
  f = f * f * (3.0 - 2.0 * f);
  vec3 uvw = (mod(i, 128.0) + f + 0.5) / 129.0;
  return textureLod(noiseTex, uvw, 0.0).r;
}

float fbm4(vec3 p) {
  float a = 0.5, s = 0.0;
  for (int k = 0; k < 4; k++) {
    s += a * noise3(p);
    p = p * 2.17 + vec3(11.7, 3.1, 7.9);
    a *= 0.55;
  }
  return s / 1.0092;
}

vec3 heatRamp(float t) {
  vec3 c = vec3(0.10, 0.006, 0.001);
  c = mix(c, vec3(0.62, 0.085, 0.008), smoothstep(0.14, 0.40, t));
  c = mix(c, vec3(1.00, 0.34, 0.045), smoothstep(0.38, 0.64, t));
  c = mix(c, vec3(1.00, 0.68, 0.30), smoothstep(0.62, 0.90, t));
  c = mix(c, vec3(1.00, 0.93, 0.82), smoothstep(0.88, 1.12, t));
  c = mix(c, vec3(0.78, 0.87, 1.00), smoothstep(1.12, 1.50, t));
  return c;
}

// ---------------------------------------------------------------- disk
void diskSample(vec3 p, vec3 rd, float tm, float bright, float Rin, float Rout,
                out vec3 em, out float sig) {
  em = vec3(0.0); sig = 0.0;
  float r = length(p.xz);
  if (r < Rin || r > Rout) return;
  float H = 0.045 + 0.017 * (r - Rin);
  float yy = p.y / H;
  if (abs(yy) > 2.8) return;
  float vert = exp(-yy * yy);
  float phi = atan(p.z, p.x);
  float om = 9.0 * pow(r, -1.5);
  const float T = 3.4;
  float n = 0.0, w2 = 0.0;
  for (int k = 0; k < 2; k++) {
    float ph = fract(tm / T + 0.5 * float(k));
    float w = 1.0 - abs(2.0 * ph - 1.0);
    float a = phi - om * (ph - 0.5) * T - 0.55 * tm;
    vec3 q = vec3(cos(a) * 2.3, sin(a) * 2.3, r * 1.9) + float(k) * vec3(31.0, 17.0, 53.0);
    q.xy += 0.8 * noise3(q * 0.9);
    n += w * (fbm4(q) - 0.5);
    w2 += w * w;
  }
  n = 0.5 + n / sqrt(w2);
  float streak = smoothstep(0.28, 0.80, n);
  float ring = noise3(vec3(r * 4.6, 0.5, 7.5));
  float ring2 = noise3(vec3(r * 13.0, 3.5, 1.5));
  ring = (0.35 + 1.3 * ring * ring) * (0.7 + 0.6 * ring2);
  float edge = smoothstep(Rin, Rin + 0.40, r) * (1.0 - smoothstep(Rout * 0.52, Rout, r + (n - 0.5) * 3.0));
  float fa = phi - 0.9 * tm;
  float fine = noise3(vec3(cos(fa) * 5.0, sin(fa) * 5.0, r * 31.0));
  float dens = vert * edge * (0.035 + 2.1 * streak * streak * streak + 0.35 * streak) * ring * (0.72 + 0.56 * fine);

  vec3 tang = vec3(-p.z, 0.0, p.x) / r;
  float beta = clamp(sqrt(0.5 / max(r - 1.0, 0.3)), 0.0, 0.58);
  float mu = dot(tang, -normalize(rd));
  float delta = sqrt(1.0 - beta * beta) / (1.0 - beta * mu);
  float g = delta * sqrt(max(1.0 - 1.0 / r, 0.05));

  float temp = pow(Rin / r, 0.68);
  float tobs = temp * mix(1.0, g, 0.62) * 1.06 + 0.10 * (streak - 0.5);
  float I = pow(g, 2.3) * (0.30 + 2.8 * temp * temp * temp) * bright;
  // close to the camera, break the smooth streaks into fine threads
  float close = 1.0 - smoothstep(3.0, 13.0, length(p - par(0).xyz));
  if (close > 0.0) {
    float a = phi - om * 0.35 * sin(tm * 0.8) - 0.55 * tm;
    float th = fbm4(vec3(cos(a) * 8.0, sin(a) * 8.0, r * 11.0 + p.y * 9.0));
    dens *= mix(1.0, 0.12 + 2.6 * smoothstep(0.30, 0.72, th) * smoothstep(0.30, 0.72, th) + 0.25, close);
  }
  em = heatRamp(tobs) * I * dens * 3.3;
  sig = dens * 3.4;

  // outburst: a white-hot front running outwards through the disk
  vec4 P9 = par(9);
  if (P9.w > 0.001) {
    float x = (r - P9.z) / (0.35 + 0.07 * (P9.z - Rin));
    float pulse = P9.w * exp(-x * x) * vert * (0.30 + 1.6 * streak);
    em += vec3(0.72, 0.85, 1.0) * pulse * 7.5;
    sig += pulse * 0.6;
  }
}

// ---------------------------------------------------------------- jets
void jetSample(vec3 p, float tm, float power, float len, out vec3 em, out float sig) {
  em = vec3(0.0); sig = 0.0;
  float ay = abs(p.y);
  if (power <= 0.001 || ay > len || ay < 0.85) return;
  float w = 0.17 + 0.075 * ay;
  float q = length(p.xz) / w;
  if (q > 2.8) return;
  float core = exp(-q * q * 2.6);
  float sheath = exp(-(q - 1.15) * (q - 1.15) * 5.5);
  float side = p.y > 0.0 ? 1.0 : -1.0;
  vec3 c = vec3(p.x / w * 1.2 + side * 31.0, ay * 1.25 - tm * 10.0, p.z / w * 1.2);
  float k = 0.68 * noise3(c) + 0.32 * noise3(c * 2.7 + 5.0);
  float helix = 0.5 + 0.5 * sin(2.0 * atan(p.z, p.x) + ay * 2.1 - tm * 15.0 * side);
  float front = 1.0 - smoothstep(len * 0.72, len, ay);
  float dens = (core * 1.25 + sheath * (0.10 + 0.75 * helix * helix)) * (0.12 + 2.6 * k * k * k)
             * front * exp(-ay / 17.0) * smoothstep(0.85, 2.3, ay);
  em = mix(vec3(0.16, 0.34, 1.0), vec3(0.80, 0.90, 1.0), core * core) * dens * power * 1.35;
  sig = dens * 0.10 * power;
}

// ---------------------------------------------------------------- debris
float density(vec3 p, float L, float Ly) {
  vec3 uvw = vec3(p.x / (2.0 * L) + 0.5, p.z / (2.0 * L) + 0.5, p.y / (2.0 * Ly) + 0.5);
  return textureLod(debrisTex, uvw, 0.0).r;
}

void debrisSample(vec3 p, vec3 rd, float tm, float gain, float L, float Ly, float Rin,
                  out vec3 em, out float sig) {
  em = vec3(0.0); sig = 0.0;
  vec3 uvw = vec3(p.x / (2.0 * L) + 0.5, p.z / (2.0 * L) + 0.5, p.y / (2.0 * Ly) + 0.5);
  if (any(lessThan(uvw, vec3(0.0))) || any(greaterThan(uvw, vec3(1.0)))) return;
  // ragged edges: jostle the lookup so the cloud never reads as a smooth blob
  vec3 j = vec3(noise3(p * 2.7), noise3(p * 2.7 + 19.0), noise3(p * 2.7 + 47.0)) - 0.5;
  vec3 q = p + j * vec3(0.34, 0.16, 0.34);
  uvw = vec3(q.x / (2.0 * L) + 0.5, q.z / (2.0 * L) + 0.5, q.y / (2.0 * Ly) + 0.5);
  vec4 d = textureLod(debrisTex, uvw, 0.0);
  float rho = d.r;
  if (rho < 0.003) return;
  float heat = clamp(d.g / rho, 0.0, 1.0);
  float water = clamp(d.b / rho, 0.0, 1.0);

  // filaments drawn out along the orbit
  float r = max(length(p.xz), 1.2);
  float phi = atan(p.z, p.x);
  float om = 9.0 * pow(r, -1.5);
  const float T = 3.0;
  float n = 0.0, w2 = 0.0;
  for (int k = 0; k < 2; k++) {
    float ph = fract(tm / T + 0.5 * float(k) + 0.25);
    float w = 1.0 - abs(2.0 * ph - 1.0);
    float a = phi - om * (ph - 0.5) * T * 0.8 - 0.55 * tm;
    vec3 c = vec3(cos(a) * 3.4, sin(a) * 3.4, r * 3.9 + p.y * 3.0) + float(k) * vec3(13.0, 71.0, 29.0);
    c += 1.3 * (noise3(c * 0.8) - 0.5);
    n += w * (fbm4(c) - 0.5);
    w2 += w * w;
  }
  n = 0.5 + n / sqrt(w2);
  float fil = smoothstep(0.33, 0.74, n);
  float aged = smoothstep(0.22, 0.55, heat);
  rho *= mix(0.30 + 1.45 * fil, 0.10 + 2.6 * fil * fil, aged);
  float soft = rho / (1.0 + 0.45 * rho);

  float temp = clamp(0.40 * heat + 0.92 * pow(Rin / max(r, Rin), 0.95) * smoothstep(0.08, 0.45, heat), 0.0, 1.15);
  vec3 tang = vec3(-p.z, 0.0, p.x) / r;
  float beta = clamp(sqrt(0.5 / max(r - 1.0, 0.3)), 0.0, 0.55);
  float mu = dot(tang, -normalize(rd));
  float g = sqrt(1.0 - beta * beta) / (1.0 - beta * mu) * sqrt(max(1.0 - 1.0 / r, 0.05));

  // one shadow tap towards the hole's glow gives the cold cloud some shape
  float shade = exp(-1.15 * density(q - normalize(q) * 0.38, L, Ly));
  vec3 cold = mix(vec3(0.95, 0.27, 0.07), vec3(0.17, 0.52, 1.00), water) * (0.34 + 1.05 * shade);
  float coldLum = 0.75 + 1.05 * water;
  float hotLum = (0.20 + 2.1 * temp * temp * temp) * pow(g, 1.7);
  float x = smoothstep(0.07 + 0.30 * water, 0.40 + 0.42 * water, heat);
  em = mix(cold * coldLum, heatRamp(temp * mix(1.0, g, 0.45)) * hotLum, x) * soft * 2.25 * gain;
  sig = soft * 1.65;
}

// ---------------------------------------------------------------- planet
vec3 rotY(vec3 v, float c, float s) { return vec3(c * v.x - s * v.z, v.y, s * v.x + c * v.z); }

float terrain(vec3 m) {
  vec3 warp = vec3(fbm4(m * 2.0 + 3.0), fbm4(m * 2.0 + 19.0), fbm4(m * 2.0 + 41.0)) - 0.5;
  return fbm4(m * 1.9 + warp * 2.2 + 8.0) * 0.78 + fbm4(m * 7.0) * 0.22;
}

// World offset from the planet centre into the undeformed sphere. The tide pulls
// the near side (negative along the axis) out into a pointed teardrop.
vec3 toBody(vec3 d, vec3 u, float sa, float sp) {
  float a = dot(d, u);
  vec3 perp = d - u * a;
  float R = max(par(4).w, 0.05);
  float pull = smoothstep(1.06, 2.1, sa);
  float tip = clamp(-a / (R * sa * 1.7), 0.0, 1.0);
  float along = sa * (a < 0.0 ? 1.0 + 0.62 * pull : 1.0 - 0.08 * pull);
  float narrow = 1.0 - 0.66 * pull * tip * tip * (a < 0.0 ? 1.0 : 0.0);
  return u * (a / along) + perp / (sp * narrow * (1.0 + 0.10 * pull));
}

// Returns false where the planet has already been torn open.
bool shadePlanet(vec3 hit, vec3 local, vec3 rd, out vec3 col) {
  vec4 p4 = par(4), p5 = par(5), p6 = par(6);
  vec3 C = p4.xyz, u = p5.xyz;
  float R = p4.w, sa = p5.w, sp = p6.x, dis = p6.y, heat = p6.z;
  float cs = cos(p6.w), sn = sin(p6.w);
  vec3 m = rotY(local / R, cs, sn);

  float hole = fbm4(m * 2.6 + 9.0);
  float thr = mix(0.13, 0.80, dis);
  if (dis > 0.015 && hole < thr) return false;

  vec3 d = hit - C;
  const float e = 0.012;
  float f0 = length(toBody(d, u, sa, sp));
  vec3 n = normalize(vec3(length(toBody(d + vec3(e, 0, 0), u, sa, sp)),
                          length(toBody(d + vec3(0, e, 0), u, sa, sp)),
                          length(toBody(d + vec3(0, 0, e), u, sa, sp))) - f0);

  float h = terrain(m);
  float land = smoothstep(0.505, 0.525, h);
  vec3 ocean = mix(vec3(0.004, 0.022, 0.085), vec3(0.012, 0.115, 0.20), smoothstep(0.42, 0.505, h));
  float v = fbm4(m * 5.5 + 2.0);
  vec3 ground = mix(vec3(0.025, 0.10, 0.022), vec3(0.30, 0.20, 0.085), smoothstep(0.40, 0.62, v));
  ground = mix(ground, vec3(0.20, 0.17, 0.14), smoothstep(0.58, 0.70, h));
  vec3 alb = mix(ocean, ground, land);
  float ice = smoothstep(0.76, 0.88, abs(m.y) + 0.22 * (fbm4(m * 6.0) - 0.5));
  alb = mix(alb, vec3(0.72, 0.78, 0.84), ice);

  vec3 cw = m + 0.55 * (vec3(noise3(m * 3.0), noise3(m * 3.0 + 7.0), noise3(m * 3.0 + 13.0)) - 0.5);
  float cl = smoothstep(0.50, 0.73, fbm4(cw * vec3(3.0, 5.2, 3.0) + 27.0) * 0.8 + fbm4(cw * 11.0) * 0.2);
  alb = mix(alb, vec3(0.82, 0.84, 0.87), cl * 0.93);

  vec3 Ls = normalize(vec3(0.55, 0.50, 0.66));
  vec3 Ld = normalize(-C);
  float ns = dot(n, Ls);
  float day = smoothstep(-0.12, 0.85, ns);
  float nd = max(dot(n, Ld) * 0.85 + 0.15, 0.0);
  vec3 warm = vec3(1.0, 0.46, 0.13) * par(3).w * clamp(150.0 / dot(C, C), 0.25, 3.2);
  col = alb * (vec3(1.0, 0.97, 0.93) * day * 1.55 + warm * nd * nd * 1.6 + vec3(0.012, 0.018, 0.035));

  // sun glint on open water
  vec3 hv = normalize(Ls - normalize(rd));
  col += vec3(1.0, 0.9, 0.75) * pow(max(dot(n, hv), 0.0), 90.0) * (1.0 - land) * (1.0 - cl) * 0.9;

  // city lights on the night side
  float city = smoothstep(0.66, 0.90, noise3(m * 61.0 + noise3(m * 23.0) * 3.0)) * smoothstep(0.50, 0.72, noise3(m * 9.0 + 5.0));
  col += vec3(1.0, 0.62, 0.24) * city * land * (1.0 - ice) * (1.0 - cl * 0.8) * smoothstep(0.12, -0.22, ns) * 1.1;

  float fres = pow(1.0 - clamp(dot(n, -normalize(rd)), 0.0, 1.0), 2.6);
  col += vec3(0.16, 0.42, 1.0) * fres * (0.18 + 0.95 * day);

  // tidal fractures: the crust splits and the mantle glows through
  float rid = 1.0 - abs(noise3(m * 4.3 + 0.9 * noise3(m * 9.0)) * 2.0 - 1.0);
  float rid2 = 1.0 - abs(noise3(m * 10.5 + 31.0) * 2.0 - 1.0);
  float stress = heat * heat;
  float crack = smoothstep(1.0 - 0.135 * stress, 1.0, rid) + 0.6 * smoothstep(1.0 - 0.085 * stress, 1.0, rid2) * stress;
  col = mix(col, col * 0.40, clamp(crack * 2.0 + 0.35 * stress, 0.0, 1.0) * stress);
  col += vec3(1.0, 0.27, 0.025) * crack * stress * 3.4;
  if (dis > 0.015) {
    float lip = 1.0 - smoothstep(thr, thr + 0.075, hole);
    col += vec3(1.0, 0.45, 0.08) * lip * lip * 6.5;
  }
  return true;
}

// ---------------------------------------------------------------- sky
vec3 sky(vec3 d, float gain) {
  vec3 a = abs(d);
  int face; vec2 uv; float ma;
  if (a.x >= a.y && a.x >= a.z) { face = d.x > 0.0 ? 0 : 1; uv = d.yz; ma = a.x; }
  else if (a.y >= a.z)          { face = d.y > 0.0 ? 2 : 3; uv = d.xz; ma = a.y; }
  else                          { face = d.z > 0.0 ? 4 : 5; uv = d.xy; ma = a.z; }
  uv /= ma;

  vec3 bn = normalize(vec3(-0.38, 0.86, 0.33));
  float lat = dot(d, bn);
  float band = exp(-lat * lat * 15.0);
  vec3 col = vec3(0.0);
  float res[3] = float[3](70.0, 180.0, 430.0);
  for (int l = 0; l < 3; l++) {
    float N = res[l];
    vec2 g = (uv + 1.0) * 0.5 * N;
    vec2 cell = floor(g);
    vec4 h = hash43(uvec3(uint(cell.x), uint(cell.y), uint(face * 17 + l * 101 + 3)));
    float thresh = 0.86 - 0.22 * band * float(l == 2);
    if (h.x > thresh) {
      vec2 sc = cell + 0.18 + 0.64 * h.yz;
      float dist = length(g - sc) / N * 2.0;
      float rad = 0.00085 + 0.00045 * float(l == 0);
      float mag = pow(h.w, 7.0) * (l == 0 ? 7.0 : (l == 1 ? 2.0 : 0.75)) + 0.025;
      vec3 tint = mix(vec3(1.0, 0.72, 0.48), vec3(0.62, 0.76, 1.0), fract(h.x * 57.0));
      tint = mix(tint, vec3(1.0), 0.35);
      col += tint * mag * exp(-dist * dist / (rad * rad));
    }
  }
  float f1 = fbm4(d * 3.1 + 40.0);
  float f2 = fbm4(d * 7.5 + f1 * 3.0);
  float f3 = fbm4(d * 19.0 + f2 * 2.0);
  vec3 neb = mix(vec3(0.020, 0.030, 0.085), vec3(0.085, 0.030, 0.075), smoothstep(0.35, 0.65, f1));
  neb = mix(neb, vec3(0.015, 0.075, 0.090), smoothstep(0.52, 0.72, f2));
  float cloud = band * pow(f2 * 1.55, 4.0) * (0.45 + 1.1 * f3);
  float dust = smoothstep(0.46, 0.66, fbm4(d * 9.0 + 77.0)) * exp(-lat * lat * 90.0);
  col += neb * cloud * 1.7;
  col *= 1.0 - 0.82 * dust;
  col += vec3(0.0016, 0.0022, 0.0050) * (0.3 + f1);
  return col * gain;
}

// ---------------------------------------------------------------- trace
void main() {
  vec4 P0 = par(0), P1 = par(1), P2 = par(2), P3 = par(3);
  vec4 P4 = par(4), P5 = par(5), P6 = par(6), P7 = par(7), P8 = par(8), P9 = par(9);
  float W = P7.x, H = P7.y;
  vec2 px = gl_FragCoord.xy + uJ.xy;
  vec2 ndc = vec2(px.x / W * 2.0 - 1.0, (px.y / H * 2.0 - 1.0) * (H / W));
  vec3 p = P0.xyz;
  vec3 v = normalize(P3.xyz + (P1.xyz * ndc.x + P2.xyz * ndc.y) * P0.w);

  vec3 hv = cross(p, v);
  float h2 = dot(hv, hv);
  float tm = P2.w, bright = P3.w;
  float Rin = P8.x, Rout = P8.y, L = P8.z, Ly = P8.w;
  vec3 C = P4.xyz, u = P5.xyz;
  float PR = P4.w, sa = P5.w, sp = P6.x;
  bool planetOn = PR > 0.02;

  vec3 col = vec3(0.0);
  float trans = 1.0;
  float haloD = 1e5, haloT = 0.0;
  vec3 haloP = vec3(0.0);
  float Resc = max(46.0, length(P0.xyz) + 6.0);
  float jit = hash13(vec3(gl_FragCoord.xy, uJ.w * 13.0));
  bool escaped = false;
  vec3 acc = -1.5 * h2 * p / pow(dot(p, p), 2.5);

  for (int i = 0; i < MAXSTEPS; i++) {
    float r = length(p);
    if (r < 1.015) { break; }
    if (r > Resc && dot(p, v) > 0.0) { escaped = true; break; }

    float dt = clamp(0.085 * (r - 0.72), 0.022, 2.4);
    float rxz = length(p.xz);
    float ay = abs(p.y);
    if (rxz < Rout + 1.2) dt = min(dt, max(0.050 + 0.0042 * rxz, ay * 0.38));
    else if (rxz < Rout + 4.0) dt = min(dt, max(rxz - Rout - 1.0, 0.25));
    if (rxz < L && ay < Ly + 0.5) {
      vec3 uvw = vec3(p.x / (2.0 * L) + 0.5, p.z / (2.0 * L) + 0.5, p.y / (2.0 * Ly) + 0.5);
      float oc = textureLod(occTex, uvw, 0.0).r;
      dt = min(dt, oc > 0.01 ? 0.115 : 0.55);
    }
    if (P9.x > 0.001 && ay < P9.y + 1.0 && ay > 0.4) dt = min(dt, max(0.17, (rxz - 0.5 - 0.22 * ay) * 0.5));
    if (planetOn) {
      float dp = length(p - C) - PR * sa * 1.75;
      if (dp < 3.0) dt = min(dt, max(0.09, dp * 0.55));
    }
    if (i == 0) dt *= 0.2 + 0.8 * jit;
    else dt *= 0.88 + 0.24 * fract(jit + float(i) * 0.6180339);

    vec3 vh = v + 0.5 * dt * acc;
    vec3 pn = p + dt * vh;
    float rn2 = dot(pn, pn);
    vec3 an = -1.5 * h2 * pn / (rn2 * rn2 * sqrt(rn2));
    vec3 vn = vh + 0.5 * dt * an;

    vec3 seg = pn - p;
    float seglen = length(seg);
    float sHit = 2.0;
    vec3 la = vec3(0.0), lb = vec3(0.0);
    if (planetOn && length(p - C) < PR * sa * 2.2 + seglen) {
      la = toBody(p - C, u, sa, sp);
      lb = toBody(pn - C, u, sa, sp);
      vec3 e = lb - la;
      float A = dot(e, e), B = dot(la, e), Cc = dot(la, la) - PR * PR;
      float s = clamp(-B / A, 0.0, 1.0);
      float dmin = length(la + s * e);
      if (dmin < haloD) { haloD = dmin; haloT = trans; haloP = p + seg * s; }
      float disc = B * B - A * Cc;
      if (disc > 0.0) {
        float s0 = (-B - sqrt(disc)) / A;
        float s1 = (-B + sqrt(disc)) / A;
        if (s0 >= 0.0 && s0 <= 1.0) sHit = s0;
        else if (s1 >= 0.0 && s1 <= 1.0 && P6.y > 0.015) sHit = s1;   // inner far wall
      }
    }

    float used = min(sHit, 1.0);
    vec3 mp = p + seg * used * 0.5;
    float ml = seglen * used;
    vec3 e1, e2; float s1, s2;
    diskSample(mp, vh, tm, bright, Rin, Rout, e1, s1);
    debrisSample(mp, vh, tm, P7.z, L, Ly, Rin, e2, s2);
    float near = smoothstep(1.0, 7.5, length(mp - P0.xyz));
    if (planetOn) {
      // thin the gas hugging the surface so the planet stays crisp beneath it
      float dl = length(toBody(mp - C, u, sa, sp)) / PR;
      near *= mix(1.0, 0.16 + 0.84 * smoothstep(1.02, 1.75, dl), smoothstep(0.35, 0.8, PR));
    }
    e2 *= near; s2 *= near;
    vec3 e3; float s3;
    jetSample(mp, tm, P9.x, P9.y, e3, s3);
    float sig = s1 + s2 + s3;
    if (sig > 1e-5) {
      float tr = exp(-sig * ml);
      col += trans * (e1 + e2 + e3) * (1.0 - tr) / sig;
      trans *= tr;
    }

    if (sHit <= 1.0) {
      vec3 hit = p + seg * sHit;
      vec3 local = la + (lb - la) * sHit;
      vec3 pc;
      if (shadePlanet(hit, local, vh, pc)) {
        col += trans * pc;
        trans = 0.0;
      }
    }

    p = pn; v = vn; acc = an;
    if (trans < 0.004) break;
  }

  if (escaped) col += trans * sky(normalize(v), P7.w);

  // thin blue atmosphere just outside the limb
  if (planetOn && haloD > PR && haloD < PR * 1.30) {
    float x = (haloD / PR - 1.0);
    vec3 n = normalize(haloP - C);
    float lit = smoothstep(-0.45, 0.7, dot(n, normalize(vec3(0.55, 0.50, 0.66))));
    float fade = (1.0 - P6.y) * (1.0 - P6.y);
    col += haloT * vec3(0.12, 0.40, 1.0) * exp(-x * 17.0) * (0.10 + 1.0 * lit) * fade;
  }

  fragColor = vec4(col * uJ.z, uJ.z);
}
