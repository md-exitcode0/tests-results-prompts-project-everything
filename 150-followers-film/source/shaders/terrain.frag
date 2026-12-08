#include "common.glsl"
#include "aurora.glsl"
layout(binding = 0) uniform sampler2D uTrail;  // distance, arc length, side
uniform vec4 uShadowers[48];  // x, z, radius, height
uniform int uNShadowers;
uniform vec2 uFirePos;
in vec3 vPos;
in vec3 vNormal;
in float vShade;
out vec4 oColor;

float nz(vec2 p) { return texture(uNoise, p).r; }
// triplanar so cliffs do not smear
float tri(vec3 p, vec3 w) { return texture(uNoise, p.zy).g * w.x + texture(uNoise, p.xz).g * w.y + texture(uNoise, p.xy).g * w.z; }

// long shadows thrown outward from the campfire
float fireShadow(vec3 P) {
  vec2 to = P.xz - uFirePos;
  float dp = length(to);
  if (dp > 30.0 || dp < 0.5) return 1.0;
  vec2 dir = to / dp;
  float lit = 1.0;
  for (int i = 0; i < uNShadowers; i++) {
    vec2 o = uShadowers[i].xy - uFirePos;
    float along = dot(o, dir);
    if (along <= 0.3 || along >= dp) continue;
    float behind = dp - along, reach = uShadowers[i].w * 9.0;
    if (behind > reach) continue;
    float perp = abs(o.x * dir.y - o.y * dir.x);
    float width = uShadowers[i].z * (1.0 + behind / along * 0.8);
    lit *= 1.0 - 0.88 * (1.0 - smoothstep(width * 0.6, width * 1.25, perp)) * (1.0 - smoothstep(reach * 0.55, reach, behind));
  }
  return lit;
}

void main() {
  vec3 N = normalize(vNormal);
  vec3 w = abs(N);
  w = w * w * w;
  w /= w.x + w.y + w.z;
  float dist = length(vPos - uCam);

  // rock relief from the gradient of tiled noise
  float lod = clamp(1.0 - dist / 520.0, 0.15, 1.0);
  vec3 q = vPos * 0.055;
  const float e = 0.006;
  float h0 = tri(q, w);
  vec3 g = vec3(tri(q + vec3(e, 0, 0), w) - h0, tri(q + vec3(0, e, 0), w) - h0, tri(q + vec3(0, 0, e), w) - h0) / e;
  vec3 q2 = vPos * 0.31;
  float h1 = tri(q2, w);
  vec3 g2 = vec3(tri(q2 + vec3(e, 0, 0), w) - h1, tri(q2 + vec3(0, e, 0), w) - h1, tri(q2 + vec3(0, 0, e), w) - h1) / e;

  float n1 = nz(vPos.xz * 0.013), n2 = nz(vPos.xz * 0.09);
  float snow = smoothstep(0.58, 0.80, N.y + (h0 - 0.5) * 0.55 + (n2 - 0.5) * 0.25 - 0.02);
  snow *= smoothstep(17.0, 36.0, vPos.y + (n1 - 0.5) * 34.0);
  snow = max(snow, smoothstep(96.0, 99.0, vPos.y) * 0.9);

  N = normalize(N - (g * 0.095 + g2 * 0.032) * lod * mix(1.0, 0.30, snow));

  float strata = nz(vec2(vPos.y * 0.043 + h0 * 0.07, vPos.x * 0.0015));
  vec3 rock = mix(vec3(0.040, 0.043, 0.062), vec3(0.165, 0.140, 0.130), smoothstep(0.30, 0.72, strata));
  // bedding planes: thin pale and dark seams running through the cliffs
  float bed = vPos.y * 0.62 + (n1 - 0.5) * 9.0 + (h0 - 0.5) * 1.6;
  float seam = smoothstep(0.62, 0.95, texture(uNoise, vec2(bed * 0.055, 0.5)).a);
  rock = mix(rock, vec3(0.23, 0.19, 0.17), seam * 0.65);
  rock *= 1.0 - 0.45 * smoothstep(0.64, 0.90, texture(uNoise, vec2(bed * 0.083 + 0.2, 0.2)).b);
  rock *= 0.65 + h1 * 0.7;
  vec3 soil = vec3(0.030, 0.040, 0.034) * (0.6 + n2);
  rock = mix(soil, rock, smoothstep(14.0, 38.0, vPos.y));
  vec3 snowCol = vec3(0.74, 0.79, 0.88) * (0.88 + 0.2 * h1);
  vec3 albedo = mix(rock, snowCol, snow);

  // the trodden path and the bootprints on it
  vec2 tuv = (vPos.xz + 128.0) / 256.0;
  bool inMap = all(greaterThan(tuv, vec2(0))) && all(lessThan(tuv, vec2(1)));
  vec3 tr = inMap ? texture(uTrail, tuv).rgb : vec3(16.0, 0.0, 0.0);
  float td = tr.r;
  float path = 1.0 - smoothstep(0.55, 1.45, td);
  albedo = mix(albedo, vec3(0.62, 0.60, 0.64), path * 0.60);
  float print = 0.0;
  if (td < 1.1 && dist < 110.0) {
    float s = tr.g / 0.58;
    float side = mod(floor(s), 2.0) * 2.0 - 1.0;
    vec2 q = vec2((fract(s) - 0.5) * 0.58 / 0.19, (tr.b - side * 0.27) / 0.125);
    print = (1.0 - smoothstep(0.65, 1.15, length(q))) * (1.0 - smoothstep(60.0, 110.0, dist));
  }
  albedo *= 1.0 - 0.58 * print;

  float ndl = max(dot(N, uMoon), 0.0);
  vec3 col = albedo * (vec3(0.34, 0.47, 0.80) * ndl * vShade * 0.92 + ambient(N));
  col += albedo * pointLights(vPos, N, fireShadow(vPos));
  // a thread of warm light along the way up
  col += vec3(0.150, 0.072, 0.020) * exp(-td * td * 2.4) * (0.55 + 0.45 * sin(uTime * 2.0 - length(vPos.xz) * 0.35));

  // frost glints
  vec3 V = normalize(uCam - vPos);
  // the aurora, mirrored faintly in the glaze on the snow
  if (snow > 0.05) {
    vec3 Rf = reflect(-V, N);
    float fr = 0.05 + 0.95 * pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 3.0);
    col += aurora(normalize(vec3(Rf.x, max(Rf.y, 0.04), Rf.z))) * uAurora * snow * fr * 0.55;
  }
  vec3 cell = floor(vPos * 5.0);
  float r = fract(sin(dot(cell, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
  float glint = step(0.994, r) * snow * pow(0.5 + 0.5 * sin(r * 400.0 + dot(V, vec3(31.0, 17.0, 23.0))), 12.0);
  col += vec3(0.7, 0.8, 1.0) * glint * 0.8 * (0.25 + ndl * vShade) * (1.0 - smoothstep(30.0, 90.0, dist));

  // rim of moonlight on the ridges
  col += vec3(0.020, 0.036, 0.080) * pow(1.0 - max(dot(N, V), 0.0), 4.0) * (0.4 + snow);

  oColor = vec4(haze(col, vPos), 1.0);
}
