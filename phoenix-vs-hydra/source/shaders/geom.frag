#include "common.glsl"
#include "materials.glsl"

in VS {
  vec3 wpos;
  vec3 nrm;
  vec2 uv;
  vec4 d;
  vec3 lpos;
  vec3 obj;
  flat vec4 p0;
  flat vec4 p1;
  vec4 curClip;
  vec4 prevClip;
} o;

#if defined(SHADOW) || defined(CUBE)
uniform vec4 uLightPos;
#else
layout(location = 0) out vec4 gAlbedo;     // rgb albedo, a ao
layout(location = 1) out vec4 gNormal;     // xyz normal, a roughness
layout(location = 2) out vec4 gEmissive;   // rgb emissive, a metallic
layout(location = 3) out vec2 gVelocity;
#endif

void cutouts(int mat) {
  if (mat == M_FEATHER) {
    float side = abs(o.uv.x - 0.5) * 2.0, v = o.uv.y, seed = o.p0.z;
    // ragged barb tips and splits between barb bundles
    float barb = v * 22.0 - side * 5.0 + seed * 13.0;
    float split = hash11(floor(barb) + seed * 71.0);
    if (side > 0.62 && fract(barb) < 0.12 + split * 0.45 * smoothstep(0.5, 1.0, v) && split > 0.45) discard;
    if (side > 0.93 - 0.2 * hash11(floor(v * 37.0 + seed * 50.0)) * smoothstep(0.3, 1.0, v)) discard;
    if (v > 0.9 && side > (1.0 - v) * 9.0 * (0.5 + hash11(floor(o.uv.x * 11.0) + seed))) discard;
    if (o.p1.b > 0.5) {   // a torn loose feather: bare quill, parted barbs
      float tuft = hash11(floor(v * 13.0 - side * 2.2 + seed * 29.0) + (o.uv.x > 0.5 ? 7.0 : 0.0));
      if (side > 0.10 && (v < 0.16 + 0.1 * hash11(seed) || fract(v * 13.0 - side * 2.2 + seed * 29.0) < tuft * 0.62)) discard;
    }
  } else if (mat == M_CLOTH && o.p0.y > 0.5) {
    float n = noise2(o.uv * vec2(7.0, 15.0) + o.p0.z * 13.0) * 0.65 + noise2(o.uv * vec2(19.0, 41.0) + o.p0.z) * 0.35;
    if (n < 0.18 + 0.38 * o.uv.y) discard;
    float strand = fract(o.uv.x * 17.0 + noise2(vec2(o.uv.y * 9.0, o.p0.z)) * 1.7);
    if (o.uv.y > 0.62 + 0.2 * hash11(floor(o.uv.x * 17.0) + o.p0.z) && strand > 0.34) discard;
  } else if (mat == M_MEMBRANE) {
    if (fbm3(o.lpos * 1.9) < o.p0.y * 0.95) discard;
  } else if (mat == M_LEAF) {
    vec2 q = o.uv - 0.5;
    if (abs(q.x) * 2.0 > sin(PI * clamp(o.uv.y, 0.02, 0.98)) * (0.8 + 0.3 * sin(o.uv.y * 30.0))) discard;
  }
}

#if !defined(SHADOW) && !defined(CUBE)
vec3 bump(vec3 N, vec3 wp, float h, float strength) {
  vec3 dpdx = dFdx(wp), dpdy = dFdy(wp);
  float dhdx = dFdx(h), dhdy = dFdy(h);
  vec3 r1 = cross(dpdy, N), r2 = cross(N, dpdx);
  float det = dot(dpdx, r1);
  vec3 g = sign(det) * (dhdx * r1 + dhdy * r2);
  vec3 n2 = abs(det) * N - strength * g;
  return dot(n2, n2) > 1e-24 ? normalize(n2) : N;
}
#endif

void main() {
  int mat = int(o.p0.x + 0.5);
  cutouts(mat);
#if defined(CUBE)
  gl_FragDepth = clamp(length(o.wpos - uLightPos.xyz) / uLightPos.w, 0.0, 1.0);
#elif defined(SHADOW)
#else
  vec3 N = normalize(o.nrm);
  vec3 V = normalize(camPos.xyz - o.wpos);
  if (!gl_FrontFacing) N = -N;
  vec3 albedo = vec3(0.1), emissive = vec3(0.0);
  float rough = 0.8, metal = 0.0, ao = o.d.x;
  float ash = skyZenith.w;
  float wl = ambGround.w;
  vec3 p = o.lpos;

  if (mat == M_STONE) {
    float n1 = fbm3(p * 0.16 + o.p0.w), n2 = fbm3(p * 1.15);
    albedo = mix(vec3(0.050, 0.064, 0.068), vec3(0.150, 0.158, 0.145), smoothstep(0.25, 0.75, n1));
    albedo *= 0.62 + 0.75 * n2;
    float streak = noise3(vec3(p.x * 0.85, p.y * 0.055, p.z * 0.85)) * 0.7 + noise3(vec3(p.x * 3.0, p.y * 0.2, p.z * 3.0)) * 0.3;
    albedo *= 1.0 - 0.55 * smoothstep(0.52, 0.75, streak);
    vec3 ts;
    vec3 vor = voronoi3(p * 0.30 + (n2 - 0.5) * 0.9, ts);
    float crack = (1.0 - smoothstep(0.0, 0.028, vor.y)) * smoothstep(0.45, 0.6, noise3(p * 0.11));
    float joint = 0.0;
    if (o.p0.z > 0.0) {   // coursed masonry
      float h = o.p0.z;
      float row = floor(p.y / h);
      float along = (abs(o.nrm.x) > abs(o.nrm.z) ? p.z : p.x) / (h * 2.1) + hash11(row) * 0.8;
      joint = max((1.0 - smoothstep(0.0, 0.034, min(fract(p.y / h), 1.0 - fract(p.y / h)))) * 0.8,
                  (1.0 - smoothstep(0.0, 0.026, min(fract(along), 1.0 - fract(along)))) * (1.0 - abs(o.nrm.y)));
      joint *= 0.25 + 0.75 * smoothstep(0.3, 0.62, noise3(p * 0.45 + 17.0));
      albedo *= 0.82 + 0.36 * hash12(vec2(row, floor(along)));
    }
    albedo *= 1.0 - 0.55 * max(crack, joint);
    float mossN = fbm3(p * 0.62 + 5.0);
    float moss = smoothstep(0.55, 0.95, N.y * 0.75 + (mossN - 0.5) * 2.3 + (o.wpos.y - wl < 6.0 ? 0.2 : 0.0));
    albedo = mix(albedo, mix(vec3(0.012, 0.040, 0.020), vec3(0.035, 0.085, 0.035), noise3(p * 6.0)), moss * (0.55 + 0.45 * noise3(p * 3.4)));
    float grain = noise3(p * 7.5);
    albedo *= (0.74 + 0.52 * grain) * (0.86 + 0.28 * noise3(p * 2.3 + 8.0));
    float wet = (1.0 - smoothstep(0.4, 2.2 + n1 * 3.5, o.wpos.y - wl)) * ambSky.w;
    albedo *= 1.0 - 0.55 * wet;
    rough = mix(mix(0.78, 0.96, moss), 0.22, wet * (1.0 - moss * 0.5));
    // tiny bioluminescent lichen
    float lich = smoothstep(0.80, 0.92, noise3(p * 2.6)) * smoothstep(0.58, 0.72, noise3(p * 0.37 + 9.0)) * (1.0 - ash);
    emissive += vec3(0.02, 0.30, 0.28) * lich * (0.5 + 0.5 * sin(TIME * 1.7 + p.x * 3.0)) * 0.55 * (1.0 - smoothstep(3.0, 22.0, o.wpos.y));
    float pit = smoothstep(0.58, 0.84, noise3(p * 0.62 + 31.0) + (noise3(p * 2.9) - 0.5) * 0.34 + (grain - 0.5) * 0.16) * smoothstep(0.4, 0.6, noise3(p * 0.09 + 4.0));
    albedo *= 1.0 - 0.45 * pit;
    ao *= 1.0 - 0.3 * pit;
    float h = n2 * 0.20 + n1 * 0.55 - crack * 0.18 - joint * 0.22 - pit * 0.40 + noise3(p * 4.5) * 0.09 + grain * 0.035 + moss * noise3(p * 9.0) * 0.08;
    N = bump(N, o.wpos, h, 0.85);
    ao *= 1.0 - 0.25 * crack;
    if (ash > 0.0) {
      float scorch = ash * (0.65 + 0.35 * smoothstep(0.3, 0.7, noise3(p * 0.2)));
      albedo = mix(albedo, vec3(0.016, 0.014, 0.013) * (0.5 + n2), scorch);
      float dust = smoothstep(0.35, 0.8, normalize(o.nrm).y + (noise3(p * 0.9) - 0.5) * 0.9) * ash;
      albedo = mix(albedo, vec3(0.23, 0.225, 0.22) * (0.8 + 0.4 * n2), dust);
      rough = mix(rough, 0.95, ash);
      float hot = crack * smoothstep(0.62, 0.8, noise3(p * 0.19 + 3.0)) * ash * (1.0 - dust);
      emissive = vec3(0.9, 0.16, 0.02) * hot * (0.4 + 0.3 * sin(TIME * 2.0 + p.x));
    }
    if (o.p0.y > 0.0) {   // melting under venom
      vec3 d = o.wpos - meltInfo.xyz;
      float f = 1.0 - smoothstep(meltInfo.w * 0.35, meltInfo.w * 1.35, length(d * vec3(1.0, 0.55, 1.0)) - (d.y < 0.0 ? -d.y * 0.4 : 0.0));
      // thin bright rivulets running down black, boiling stone
      float wob = noise3(o.wpos * 1.3 + vec3(0, TIME * 0.7, 0));
      float rn = noise3(vec3(o.wpos.x * 1.25 + wob, o.wpos.y * 0.16 + TIME * 1.1, o.wpos.z * 1.25 - wob));
      float run = 1.0 - smoothstep(0.0, 0.085, abs(rn - 0.52));
      float blister = smoothstep(0.70, 0.84, noise3(o.wpos * 1.7 + vec3(0, TIME * 2.3, 0)));
      float edge = smoothstep(0.02, 0.18, f) * (1.0 - smoothstep(0.18, 0.5, f));
      float m = f * min(1.0, o.p0.y * 2.0);
      albedo = mix(albedo, vec3(0.010, 0.024, 0.006) + albedo * 0.25, m);
      rough = mix(rough, 0.16, m);
      emissive += vec3(0.20, 0.95, 0.04) * (m * (run * 1.25 + blister * 0.9 + 0.015) + edge * min(1.0, o.p0.y * 2.0) * (0.25 + wob * 0.7))
                  * (1.2 - 0.4 * smoothstep(0.7, 1.0, o.p0.y)) * (1.0 - 0.9 * clamp(o.p0.y - 1.0, 0.0, 1.0));
    }
  } else if (mat == M_NECK) {
    float v = o.uv.y, u = o.uv.x;
    float belly = o.d.y;
    vec2 q = vec2(u * 34.0, v / 0.52);
    float row = floor(q.y);
    q.x += 0.5 * mod(row, 2.0);
    vec2 f = fract(q) - vec2(0.5, 0.0);
    float dome = clamp(1.0 - 3.6 * f.x * f.x - 0.35 * (1.0 - f.y) * (1.0 - f.y), 0.0, 1.0);
    float ridge = (1.0 - smoothstep(0.0, 0.12, abs(f.x))) * f.y;
    float h = dome * (0.25 + 0.75 * f.y) + ridge * 0.25;
    float id = hash12(vec2(floor(q.x), row));
    float large = fbm3(o.wpos * 0.12);
    albedo = mix(vec3(0.006, 0.014, 0.010), vec3(0.018, 0.052, 0.030), id * 0.7 + large * 0.7 - 0.2);
    albedo *= 0.35 + 0.8 * smoothstep(0.0, 0.35, h);
    albedo += vec3(0.0, 0.020, 0.016) * smoothstep(0.55, 0.75, large);
    rough = 0.19 + 0.2 * id;
    if (belly > 0.01) {
      float plate = fract(v / 0.85 + 0.06 * sin(u * TAU * 3.0));
      float ph = smoothstep(0.0, 0.12, plate) * (0.6 + 0.4 * plate);
      vec3 pc = mix(vec3(0.050, 0.075, 0.040), vec3(0.110, 0.125, 0.060), noise3(o.wpos * 0.9));
      pc *= 0.35 + 0.65 * ph;
      albedo = mix(albedo, pc, belly);
      h = mix(h, ph * 0.9, belly);
      rough = mix(rough, 0.30, belly);
    }
    float moss = smoothstep(0.62, 0.8, fbm3(o.wpos * 0.45)) * smoothstep(0.1, 0.8, N.y) * (1.0 - o.p0.y);
    albedo = mix(albedo, vec3(0.018, 0.050, 0.018) * (0.5 + noise3(o.wpos * 7.0)), moss * 0.8);
    rough = mix(rough, 0.9, moss);
    N = bump(N, o.wpos, h * 0.16 + noise3(o.wpos * 3.0) * 0.02, 1.0);
    ao *= 0.55 + 0.45 * smoothstep(0.0, 0.5, h);
    // newborn flesh: pale, pink, veined and slick
    if (o.p0.y > 0.0) {
      vec3 ts;
      vec3 vv = voronoi3(o.wpos * 0.9, ts);
      vec3 raw = mix(vec3(0.125, 0.004, 0.012), vec3(0.075, 0.018, 0.045), noise3(o.wpos * 0.6));
      raw = mix(raw, vec3(0.20, 0.075, 0.055), smoothstep(0.62, 0.82, noise3(o.wpos * 1.7)));
      raw *= 1.0 - 0.75 * (1.0 - smoothstep(0.0, 0.12, vv.y));
      albedo = mix(albedo, raw, o.p0.y);
      rough = mix(rough, 0.07, o.p0.y);
      emissive += vec3(0.006, 0.020, 0.003) * o.p0.y * (1.0 - smoothstep(0.0, 0.10, vv.y)) * 3.0;
    }
    // the burning cut: p0.z = arc length of the wound
    if (o.p0.z > 0.0) {
      float dist = o.p0.z - v;
      float heat = exp(-max(dist, 0.0) / (0.35 + 1.1 * noise3(o.wpos * 1.7)));
      albedo *= 1.0 - heat * 0.9;
      emissive += fireRamp(heat * (0.75 + 0.35 * noise3(o.wpos * 3.0 - vec3(0, TIME * 3.0, 0)))) * heat * o.p0.w;
    }
    emissive += vec3(0.0, 0.5, 0.03) * o.p1.a * smoothstep(0.7, 1.0, sin(v * 1.4 - TIME * 14.0)) * (0.3 + belly);
  } else if (mat == M_HIDE) {
    vec3 ts, ts2;
    float warp = noise3(p * 0.8);
    vec3 vor = voronoi3(p * 1.05 + warp * 0.4, ts);
    vec3 vor2 = voronoi3(p * 3.1, ts2);
    float large = fbm3(p * 0.1);
    albedo = mix(vec3(0.006, 0.013, 0.009), vec3(0.020, 0.050, 0.030), vor.z * 0.5 + large - 0.25);
    float edge = smoothstep(0.0, 0.16, vor.y);
    albedo *= 0.3 + 0.8 * edge;
    rough = 0.22 + 0.2 * vor.z;
    float h = edge * (1.0 - vor.x * 0.5) * 0.30 + smoothstep(0.0, 0.2, vor2.y) * 0.05 + large * 0.5;
    float mossN = fbm3(p * 0.33 + 3.0);
    float moss = smoothstep(0.55, 0.85, N.y * 0.65 + (mossN - 0.5) * 2.6);
    vec3 mc = mix(vec3(0.014, 0.042, 0.016), vec3(0.058, 0.098, 0.028), noise3(p * 2.1));
    mc *= 0.55 + 0.9 * noise3(p * 7.0);
    albedo = mix(albedo, mc, moss);
    rough = mix(rough, 0.95, moss);
    h = mix(h, large * 0.5 + noise3(p * 5.0) * 0.12 + noise3(p * 1.5) * 0.2, moss);
    float wet = 1.0 - smoothstep(0.2, 4.0, o.wpos.y - wl);
    rough = mix(rough, 0.08, wet);
    N = bump(N, o.wpos, h, 0.9);
    ao *= 0.5 + 0.5 * mix(edge, 1.0, moss);
  } else if (mat == M_HEAD) {
    vec3 ts, ts2;
    vec3 vor = voronoi3(o.obj * 4.6, ts);
    float edge = smoothstep(0.0, 0.13, vor.y);
    float large = fbm3(o.obj * 1.4 + o.p0.w * 7.0);
    albedo = mix(vec3(0.007, 0.016, 0.011), vec3(0.026, 0.062, 0.036), vor.z * 0.6 + large - 0.3);
    albedo *= o.p1.rgb;
    albedo *= 0.35 + 0.75 * edge;
    rough = 0.20 + 0.22 * vor.z;
    float h = edge * (1.0 - vor.x * 0.4) * 0.022 + large * 0.07;
    float moss = smoothstep(0.62, 0.82, fbm3(o.obj * 2.0 + 11.0)) * smoothstep(0.2, 0.8, N.y) * (1.0 - o.p0.y);
    albedo = mix(albedo, vec3(0.02, 0.05, 0.018) * (0.4 + noise3(o.obj * 19.0)), moss * 0.75);
    rough = mix(rough, 0.9, moss);
    float scar = o.d.y;
    if (scar > 0.01) {
      float s = scar * smoothstep(0.2, 0.55, noise3(o.obj * 7.0) + 0.3);
      albedo = mix(albedo, vec3(0.19, 0.095, 0.085), s);
      rough = mix(rough, 0.35, s);
      h -= scar * 0.03;
    }
    float mouth = o.d.z;
    if (mouth > 0.02) {
      vec3 flesh = vec3(0.075, 0.010, 0.016) * (0.5 + noise3(o.obj * 11.0));
      flesh *= 1.0 - 0.5 * smoothstep(0.4, 0.6, abs(sin(o.obj.z * 17.0 + noise3(o.obj * 3.0) * 2.0)));
      albedo = mix(albedo, flesh, mouth);
      rough = mix(rough, 0.10, mouth);
      emissive += vec3(0.10, 0.85, 0.03) * mouth * o.p0.z * (0.35 + 0.9 * smoothstep(0.35, 0.7, noise3(o.obj * 4.0 + vec3(0, 0, TIME * 5.0))));
      emissive += vec3(0.010, 0.040, 0.006) * mouth;
    }
    emissive += vec3(0.05, 0.40, 0.02) * o.p0.z * (1.0 - mouth) * smoothstep(0.0, -0.6, o.obj.y) * 0.35 * (1.0 - edge);
    if (o.p0.y > 0.0) {
      vec3 raw = mix(vec3(0.130, 0.005, 0.013), vec3(0.080, 0.020, 0.048), noise3(o.obj * 3.0));
      raw = mix(raw, vec3(0.20, 0.080, 0.058), smoothstep(0.62, 0.82, noise3(o.obj * 7.0)));
      vec3 tv;
      vec3 veins = voronoi3(o.obj * 2.2 + noise3(o.obj * 3.0), tv);
      raw *= 1.0 - 0.75 * (1.0 - smoothstep(0.0, 0.10, veins.y));
      albedo = mix(albedo, raw, o.p0.y * (1.0 - mouth));
      rough = mix(rough, 0.07, o.p0.y);
      emissive += vec3(0.006, 0.018, 0.003) * o.p0.y;
    }
    N = bump(N, o.wpos, h, 1.0);
    ao *= 0.6 + 0.4 * edge;
  } else if (mat == M_BONE) {
    float grime = fbm3(p * 4.0);
    albedo = mix(vec3(0.055, 0.060, 0.040), vec3(0.42, 0.40, 0.30), smoothstep(0.05, 0.75, o.uv.y + (grime - 0.5)));
    albedo *= 0.65 + 0.7 * grime;
    albedo *= o.p1.rgb;
    float rings = sin(o.uv.y * 38.0 + noise3(p * 3.0) * 3.0) * (1.0 - o.uv.y);
    N = bump(N, o.wpos, rings * 0.012 + grime * 0.03, 1.0);
    rough = 0.28;
  } else if (mat == M_EYE) {
    vec3 e = normalize(o.obj);
    float lid = o.p0.y;
    float open = (1.0 - lid) * 1.05;
    if (abs(e.y) > open) {
      float sc = 0.80 + 0.35 * noise2(e.xz * 18.0);
      float crease = (1.0 - smoothstep(0.02, 0.14, abs(e.y))) * smoothstep(0.50, 0.95, lid);
      albedo = vec3(0.065, 0.165, 0.048) * sc * mix(1.0, 0.14, crease);
      rough = 0.32;
      emissive = vec3(0.0);
    } else {
      float r = length(e.xy);
      float iris = smoothstep(0.35, 0.55, e.z);
      float fib = 0.65 + 0.7 * noise2(vec2(atan(e.y, e.x) * 11.0, r * 6.0));
      vec3 col = o.p1.rgb * fib * (1.25 - r * 0.8);
      float slitW = o.p0.w > 0.0 ? o.p0.w : 0.11;
      float slit = (1.0 - smoothstep(slitW * 0.7, slitW, abs(e.x) / sqrt(max(0.02, 1.0 - e.y * e.y / 0.5)))) * step(0.4, e.z);
      if (o.p0.z > 0.5) {  // blind: milky cataract
        col = vec3(0.16, 0.22, 0.24) * (0.5 + fbm3(e * 5.0));
        slit = 0.0;
      }
      emissive = col * iris * (1.0 - slit) * o.p1.a;
      emissive += vec3(3.0) * smoothstep(0.985, 0.998, dot(e, normalize(vec3(0.35, 0.45, 0.82)))) * 0.25;
      albedo = mix(vec3(0.03, 0.05, 0.02), vec3(0.01), slit);
      rough = 0.04;
    }
    ao = 1.0;
  } else if (mat == M_FLESH) {
    float rr = length(o.uv - 0.5) * 2.0;
    float fib = noise3(p * vec3(5.0, 5.0, 5.0));
    float rings = 0.5 + 0.5 * sin(rr * 21.0 + fib * 4.0);
    albedo = mix(vec3(0.050, 0.006, 0.012), vec3(0.19, 0.045, 0.045), rings * fib * 1.6);
    albedo = mix(albedo, vec3(0.04, 0.09, 0.02), smoothstep(0.6, 0.8, noise3(p * 2.3 + vec3(0, TIME, 0))));
    rough = 0.09;
    float burn = o.d.y * o.p0.z;
    if (burn > 0.0) {
      float flick = noise3(o.wpos * 2.7 - vec3(0, TIME * 4.0, 0));
      emissive = fireRamp(burn * (0.45 + 0.85 * flick)) * burn * 1.4;
    }
    emissive += vec3(0.09, 0.30, 0.03) * o.p0.w * smoothstep(0.62, 0.85, noise3(p * 3.4 - vec3(0, TIME * 2.2, 0)));
    N = bump(N, o.wpos, fib * 0.12 + rings * 0.04, 1.0);
  } else if (mat == M_METAL) {
    float r = fbm3(p * 1.4 + o.p0.w);
    float r2 = noise3(p * 7.0);
    float rust = smoothstep(0.40, 0.62, r + (r2 - 0.5) * 0.35);
    vec3 iron = vec3(0.085, 0.100, 0.115) * (0.7 + 0.6 * r2);
    vec3 rc = mix(vec3(0.040, 0.018, 0.012), vec3(0.145, 0.062, 0.026), noise3(p * 3.3));
    if (o.p0.y > 0.5) {  // tarnished gold of the crown with verdigris
      iron = vec3(0.30, 0.25, 0.10) * (0.6 + 0.7 * r2);
      rc = mix(vec3(0.020, 0.095, 0.075), vec3(0.06, 0.05, 0.025), noise3(p * 3.0));
    }
    albedo = mix(iron, rc, rust) * o.p1.rgb;
    metal = mix(0.85, 0.15, rust);
    rough = mix(0.28, 0.82, rust);
    N = bump(N, o.wpos, rust * 0.03 + r2 * 0.012 + noise3(p * 23.0) * 0.004, 1.0);
    emissive += vec3(0.55, 0.75, 1.6) * o.p1.a * (0.2 + smoothstep(0.55, 0.9, noise3(p * 5.0 + TIME * 31.0)) * 3.0);
  } else if (mat == M_WOOD) {
    float g = noise3(p * vec3(1.3, 14.0, 14.0)) * 0.6 + noise3(p * vec3(3.0, 40.0, 40.0)) * 0.4;
    albedo = mix(vec3(0.020, 0.016, 0.012), vec3(0.095, 0.070, 0.046), g) * o.p1.rgb;
    float moss = smoothstep(0.6, 0.8, fbm3(o.wpos * 0.9)) * 0.7;
    albedo = mix(albedo, vec3(0.02, 0.05, 0.025), moss);
    rough = 0.72;
    N = bump(N, o.wpos, g * 0.025, 1.0);
    if (ash > 0.0) albedo = mix(albedo, vec3(0.012), ash);
  } else if (mat == M_CLOTH) {
    float w = noise2(o.uv * vec2(90.0, 240.0));
    albedo = o.p1.rgb * (0.55 + 0.7 * w) * (0.5 + 0.8 * fbm2(o.uv * vec2(4.0, 9.0) + o.p0.z));
    float emblem = smoothstep(0.02, 0.0, abs(length((o.uv - vec2(0.5, 0.3)) * vec2(1.0, 2.6)) - 0.28));
    albedo += vec3(0.10, 0.11, 0.08) * emblem * o.p0.y;
    rough = 0.92;
    emissive = o.p1.rgb * o.p1.a;
  } else if (mat == M_MUSHROOM) {
    float part = o.d.y;
    vec3 glow = o.p1.rgb;
    float pulse = 0.8 + 0.2 * sin(TIME * 1.4 + o.p0.y * 9.0);
    vec3 ts;
    if (part > 1.5) {  // gills
      float a = atan(o.obj.z, o.obj.x);
      float g = pow(0.5 + 0.5 * sin(a * 64.0 + noise3(o.obj * 9.0) * 3.0), 3.0);
      float rad = length(o.obj.xz);
      albedo = glow * 0.05;
      emissive = glow * (0.18 + g * 1.2) * (1.15 - rad * 0.65) * pulse;
    } else if (part > 0.5) {  // cap
      vec3 vor = voronoi3(o.obj * 5.5 + o.p0.y * 13.0, ts);
      float spot = (1.0 - smoothstep(0.10, 0.30, vor.x)) * step(0.45, vor.z);
      albedo = mix(vec3(0.012, 0.022, 0.045), glow * 0.14, noise3(o.obj * 3.0));
      float rim = smoothstep(0.72, 1.0, length(o.obj.xz));
      emissive = glow * (spot * 1.6 + rim * 0.75 + 0.04) * pulse;
      rough = 0.3;
      N = bump(N, o.wpos, spot * 0.15 + noise3(o.obj * 14.0) * 0.03, 1.0);
    } else {
      float fib = noise3(o.obj * vec3(22.0, 2.0, 22.0));
      albedo = vec3(0.14, 0.19, 0.20) * (0.5 + fib);
      emissive = glow * 0.07 * (0.4 + fib * fib * 2.0) * pulse;
      rough = 0.6;
    }
    emissive *= (1.0 - ash);
    albedo = mix(albedo, vec3(0.015), ash);
  } else if (mat == M_FEATHER) {
    float v = o.uv.y, side = (o.uv.x - 0.5) * 2.0, seed = o.p0.z, heat = o.p0.w;
    float rachis = exp(-side * side / (0.0045 * (1.2 - v)));
    float barbs = 0.5 + 0.5 * sin((v * 74.0 - abs(side) * 21.0) + noise2(vec2(v * 9.0, seed * 50.0)) * 3.0);
    float flick = noise2(vec2(v * 4.0 - TIME * 3.7 + seed * 33.0, side * 1.7 + seed * 7.0));
    float bands = noise2(vec2(v * 9.0 + seed * 11.0 - TIME * 1.3, abs(side) * 3.0));
    float temp = heat * (0.34 + 0.60 * smoothstep(0.1, 1.0, v)) + (flick - 0.5) * 0.30 + (bands - 0.5) * 0.16;
    temp += smoothstep(0.55, 0.95, abs(side)) * 0.12 * heat;
    temp += rachis * 0.20 * (1.0 - v * 0.5);
    if (o.p1.b > 0.5) temp = temp * 0.55 + smoothstep(0.35, 0.95, abs(side)) * 0.45 * flick + smoothstep(0.78, 1.0, v) * 0.35 + rachis * 0.45;  // burning at the edges
    vec3 c = fireRamp(temp);
    c *= 0.55 + 0.55 * barbs;
    c *= mix(0.22, 1.0, smoothstep(0.02, 0.42, v));       // layered shadow where feathers overlap
    c *= 0.72 + 0.38 * abs(dot(N, V));
    c = mix(c, vec3(7.5, 7.0, 6.2) * (0.85 + 0.3 * barbs), o.p1.r);
    emissive = c * o.p1.a * (1.0 - o.p1.g);
    albedo = vec3(0.05, 0.012, 0.004) * (1.0 - o.p1.g) + vec3(0.012) * o.p1.g;
    rough = 0.45;
    ao = 1.0;
  } else if (mat == M_PHOENIX) {
    float n = fbm3(o.obj * 3.2 + vec3(0.0, -TIME * 0.9, TIME * 1.7));
    float temp = o.p0.w * (0.30 + n * 0.75);
    vec3 c = fireRamp(temp);
    c *= 0.6 + 0.4 * abs(dot(N, V));
    rough = 0.5;
    albedo = vec3(0.08, 0.02, 0.005);
    if (o.p0.y > 1.5) {          // face: a dark mask so the white eyes burn out of it
      vec3 q = vec3(abs(o.obj.x), o.obj.yz);
      float d = length((q - vec3(0.44, 0.09, 0.45)) * vec3(1.0, 1.25, 0.8));
      float streak = exp(-pow((q.y - 0.10 + (0.45 - q.z) * 0.28) * 9.0, 2.0)) * smoothstep(0.6, -0.1, q.z);
      c *= mix(0.06, 1.0, smoothstep(0.10, 0.30, d)) * (1.0 - 0.75 * streak);
      c += vec3(3.0, 1.2, 0.15) * exp(-pow((d - 0.13) * 40.0, 2.0)) * 0.6;
      vec2 sq = vec2(atan(o.obj.y + 0.1, o.obj.x) * 11.0, o.obj.z * 15.0);
      sq.x += 0.5 * mod(floor(sq.y), 2.0);
      vec2 sf = fract(sq) - vec2(0.5, 0.0);
      float quill = clamp(1.0 - 3.2 * sf.x * sf.x - 0.5 * (1.0 - sf.y) * (1.0 - sf.y), 0.0, 1.0);
      c *= 0.40 + 0.85 * quill * (0.55 + 0.45 * sf.y);
    } else if (o.p0.y > 0.5) {   // beak and talons: polished bronze, black at the point
      float tip = smoothstep(1.05, 1.75, o.obj.z);
      float fres = pow(max(0.0, 1.0 - abs(dot(N, V))), 2.5);
      vec3 horn = mix(vec3(0.34, 0.085, 0.004), vec3(0.020, 0.003, 0.001), tip);
      horn *= 0.55 + 0.75 * max(dot(N, normalize(vec3(0.15, 1.0, 0.25))), 0.0);
      horn *= 0.75 + 0.5 * noise3(o.obj * vec3(40.0, 40.0, 9.0));
      float ridge = exp(-pow(o.obj.x * 24.0, 2.0)) * step(0.0, o.obj.y + 0.05);
      float nostril = exp(-dot(vec3(abs(o.obj.x) - 0.10, o.obj.y - 0.08, o.obj.z - 0.92) * 22.0, vec3(abs(o.obj.x) - 0.10, o.obj.y - 0.08, o.obj.z - 0.92) * 22.0));
      c = (horn + vec3(0.9, 0.36, 0.03) * ridge * (1.0 - tip)) * (1.0 - 0.85 * nostril) + vec3(2.4, 0.95, 0.12) * fres * 0.45;
      albedo = vec3(0.004, 0.002, 0.0005);   // its own light sits right behind it
      rough = 0.12;
    }
    c = mix(c, vec3(7.5, 7.0, 6.2), o.p1.r);
    emissive = c * o.p1.a * (1.0 - o.p1.g);
  } else if (mat == M_GLOW) {
    albedo = o.p1.rgb * 0.08;
    float m = 1.0 - o.p0.y * smoothstep(0.3, 0.7, noise3(o.obj * 4.0 + vec3(0, -TIME * 2.0, 0)));
    emissive = o.p1.rgb * o.p1.a * m;
    rough = 0.2;
  } else if (mat == M_MEMBRANE) {
    vec3 ts;
    vec3 warped = p * 1.1 + (vec3(noise3(p * 1.3), noise3(p * 1.3 + 4.0), noise3(p * 1.3 + 9.0)) - 0.5) * 1.5;
    vec3 vor = voronoi3(warped, ts);
    vec3 ts2;
    vec3 vor2 = voronoi3(warped * 3.2, ts2);
    float vein = max(1.0 - smoothstep(0.0, 0.14, vor.y), 0.7 * (1.0 - smoothstep(0.0, 0.07, vor2.y)));
    albedo = mix(vec3(0.115, 0.008, 0.016), vec3(0.070, 0.045, 0.022), smoothstep(0.35, 0.7, noise3(p * 0.8)));
    albedo = mix(albedo, vec3(0.20, 0.10, 0.07), smoothstep(0.66, 0.86, noise3(p * 2.1 + 7.0)));
    albedo = mix(albedo, vec3(0.018, 0.001, 0.012), vein);
    float back = pow(max(0.0, 1.0 - abs(dot(N, V))), 1.5);
    emissive = vec3(0.016, 0.060, 0.008) * back * (1.0 - vein * 0.9);
    float edge = fbm3(o.lpos * 1.9) - o.p0.y * 0.95;
    emissive += vec3(0.18, 0.55, 0.06) * smoothstep(0.07, 0.0, edge) * step(0.01, o.p0.y);
    rough = 0.06;
    N = bump(N, o.wpos, noise3(p * 2.0 + TIME) * 0.28 + noise3(p * 6.0) * 0.08 - vein * 0.09, 1.0);
  } else if (mat == M_MUD) {
    vec3 ts, ts2;
    float warp = fbm3(o.wpos * 0.4);
    vec3 vor = voronoi3(vec3(o.wpos.xz * 0.55, 0.3) + warp * 0.5, ts);
    vec3 vor2 = voronoi3(vec3(o.wpos.xz * 2.4, 1.7), ts2);
    float crack = 1.0 - smoothstep(0.0, 0.07, vor.y);
    float crack2 = (1.0 - smoothstep(0.0, 0.10, vor2.y)) * 0.5;
    float n = fbm3(o.wpos * 1.9);
    albedo = mix(vec3(0.030, 0.024, 0.021), vec3(0.075, 0.062, 0.052), n);
    float dust = smoothstep(0.38, 0.72, fbm3(o.wpos * 0.23) + (n - 0.5) * 0.5);
    albedo = mix(albedo, vec3(0.26, 0.255, 0.25) * (0.75 + 0.5 * noise3(o.wpos * 17.0)), dust * 0.85);
    albedo *= 1.0 - 0.8 * max(crack, crack2) * (1.0 - dust * 0.5);
    float grit = noise3(o.wpos * 31.0), crumbs = fbm3(o.wpos * 7.0);
    albedo *= (0.62 + 0.76 * grit) * (0.75 + 0.5 * crumbs);
    float wet = o.p0.y * (1.0 - smoothstep(0.4, 1.5, length(o.wpos.xz - o.p1.xz) + (n - 0.5) * 1.6 + (crumbs - 0.5) * 1.2));
    albedo = mix(albedo, vec3(0.024, 0.016, 0.010) * (0.6 + 0.8 * crumbs), wet);
    rough = mix(0.96, 0.50, wet);
    float h = (-crack * 0.18 - crack2 * 0.05) * (1.0 - wet) + n * 0.12 + dust * 0.06 + noise3(o.wpos * 11.0) * 0.022 + crumbs * 0.06 + grit * 0.007
              + wet * fbm3(o.wpos * 3.2) * 0.30;
    emissive = vec3(0.8, 0.13, 0.01) * crack * smoothstep(0.66, 0.84, noise3(o.wpos * 0.21 + 7.0)) * o.p0.z
             * (0.35 + 0.25 * sin(TIME * 1.7 + o.wpos.x * 2.0)) * (1.0 - dust) * (1.0 - wet);
    N = bump(N, o.wpos, h, 1.0);
    ao *= 1.0 - 0.4 * crack;
  } else if (mat == M_MOON) {
    vec3 q = normalize(o.obj + o.p1.rgb);   // p1 = piece centre on the unit moon
    vec3 sun = normalize(vec3(0.55, 0.45, 0.70));
    vec3 ts;
    vec3 wob = (vec3(fbm3(q * 3.0), fbm3(q * 3.0 + 7.0), fbm3(q * 3.0 + 13.0)) - 0.5) * 0.5;
    vec3 c1 = voronoi3((q + wob) * 3.2, ts);
    vec3 s1 = ts;
    vec3 c2 = voronoi3((q + wob) * 9.0, ts);
    float crater = smoothstep(0.34, 0.05, c1.x) * step(0.5, c1.z);
    float rim = smoothstep(0.06, 0.0, abs(c1.x - 0.36)) * step(0.5, c1.z);
    float maria = smoothstep(0.45, 0.62, fbm3(q * 2.1 + 3.0));
    float tone = 0.62 + 0.38 * fbm3(q * 11.0) - 0.30 * maria - 0.18 * crater + 0.22 * rim - 0.1 * smoothstep(0.3, 0.05, c2.x);
    float radial = o.d.y;   // 1 on the broken inner faces
    float lit = 0.16 + 0.84 * smoothstep(-0.25, 0.75, dot(N, sun));
    vec3 col = vec3(0.44, 0.56, 0.66) * tone * lit * 0.85;
    vec3 inner = vec3(0.015, 0.045, 0.075) + vec3(0.20, 0.75, 1.05) * smoothstep(0.5, 0.8, fbm3(q * 7.0 + TIME * 0.12)) * 0.75 * o.p0.y;
    col = mix(col, inner, radial);
    emissive = col * o.p0.z;
    albedo = vec3(0.0);
    rough = 1.0;
    ao = 1.0;
  } else if (mat == M_DEER) {
    float fres = pow(max(0.0, 1.0 - abs(dot(N, V))), 1.6);
    float spots = smoothstep(0.66, 0.8, noise3(o.obj * 9.0)) * step(o.d.y, 0.0);
    emissive = o.p1.rgb * (0.22 + fres * 1.3 + spots * 1.2 + o.d.z * 1.5) * o.p1.a;
    albedo = vec3(0.01, 0.03, 0.035);
    rough = 0.5;
  } else if (mat == M_EGG) {
    vec3 ts;
    vec3 q = o.obj * 3.1;
    q += (vec3(noise3(q), noise3(q + 5.0), noise3(q + 9.0)) - 0.5) * 1.1;
    vec3 vor = voronoi3(q, ts);
    float vein = 1.0 - smoothstep(0.0, 0.10, vor.y);
    float core = noise3(o.obj * 2.0 + vec3(0, TIME * 0.35, 0));
    float fres = pow(max(0.0, 1.0 - abs(dot(N, V))), 2.0);
    float pulse = o.p0.y;
    emissive = fireRamp(0.50 + vein * 0.42 + core * 0.20 - fres * 0.15) * (0.45 + 0.55 * pulse + vein * 0.5);
    albedo = vec3(0.16, 0.07, 0.03) * (0.7 + 0.5 * noise3(o.obj * 31.0));
    rough = 0.22;
    N = bump(N, o.wpos, vein * 0.006 + noise3(o.obj * 40.0) * 0.0015, 1.0);
  } else if (mat == M_LEAF) {
    float mid = exp(-pow((o.uv.x - 0.5) * 14.0, 2.0));
    albedo = mix(vec3(0.008, 0.030, 0.018), vec3(0.030, 0.075, 0.032), hash11(o.p0.z + floor(o.d.z))) + mid * 0.015;
    emissive = o.p1.rgb * o.p1.a * (0.3 + mid);
    rough = 0.55;
    albedo = mix(albedo, vec3(0.01), ash);
  } else if (mat == M_CRITTER) {
    albedo = vec3(0.006, 0.008, 0.011) + vec3(0.0, 0.004, 0.008) * noise3(p * 20.0);
    rough = 0.34;
    emissive = vec3(0.35, 0.9, 1.0) * o.d.z * 2.0;
  } else if (mat == M_FISH) {
    float stripe = exp(-pow((o.obj.y - 0.02) * 22.0, 2.0));
    albedo = vec3(0.05, 0.11, 0.12);
    emissive = o.p1.rgb * (stripe * 1.8 + 0.18 + o.d.z * 2.0) * o.p1.a;
    rough = 0.2;
    metal = 0.5;
  }

  gAlbedo = vec4(albedo, ao);
  gNormal = vec4(N, rough);
  gEmissive = vec4(emissive, metal);
  vec2 cur = o.curClip.xy / o.curClip.w, prv = o.prevClip.xy / o.prevClip.w;
  gVelocity = o.prevClip.w > 0.1 ? clamp((cur - prv) * 0.5, vec2(-0.2), vec2(0.2)) : vec2(0.0);
#endif
}
