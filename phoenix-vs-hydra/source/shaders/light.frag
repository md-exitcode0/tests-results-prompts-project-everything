#include "common.glsl"
#include "skylookup.glsl"

in vec2 vUV;
layout(location = 0) out vec4 outColor;

layout(binding = 0) uniform sampler2D tAlbedo;
layout(binding = 1) uniform sampler2D tNormal;
layout(binding = 2) uniform sampler2D tEmissive;
layout(binding = 3) uniform sampler2D tDepth;
layout(binding = 4) uniform sampler2DShadow tShadow;
layout(binding = 5) uniform samplerCubeShadow tCube;
layout(binding = 6) uniform sampler2D tAO;

uniform mat4 uInv;          // inverse view-projection of this pass
uniform vec3 uEye;
uniform float uMirror;      // 1 in the reflection pass
uniform float uHasAO;

vec3 worldAt(vec2 uv, float z) {
  vec4 p = uInv * vec4(uv * 2.0 - 1.0, z * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}

vec3 brdf(vec3 N, vec3 V, vec3 L, vec3 albedo, float rough, float metal) {
  float NL = dot(N, L);
  if (NL <= 0.0) return vec3(0.0);
  vec3 H = normalize(V + L);
  float NV = max(dot(N, V), 1e-3), NH = max(dot(N, H), 0.0), VH = max(dot(V, H), 0.0);
  float a = max(rough * rough, 0.012);
  float a2 = a * a;
  float dd = NH * NH * (a2 - 1.0) + 1.0;
  float D = a2 / (PI * dd * dd);
  float k = a * 0.5;
  float G = (NL / (NL * (1.0 - k) + k)) * (NV / (NV * (1.0 - k) + k));
  vec3 F0 = mix(vec3(0.03), albedo, metal);
  vec3 F = F0 + (1.0 - F0) * pow(1.0 - VH, 5.0);
  vec3 spec = D * G * F / (4.0 * NL * NV + 1e-4);
  vec3 diff = albedo * (1.0 - metal) * (1.0 - F) / PI;
  return (diff + min(spec, vec3(24.0))) * NL * PI;
}

float moonShadow(vec3 p, vec3 N) {
  vec4 s = uShadowMat * vec4(p + N * 0.35, 1.0);
  vec3 q = s.xyz / s.w * 0.5 + 0.5;
  if (q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0 || q.z > 1.0) return 1.0;
  float sum = 0.0;
  vec2 texel = 1.0 / vec2(textureSize(tShadow, 0));
  for (int x = -2; x <= 2; x++)
    for (int y = -2; y <= 2; y++) sum += texture(tShadow, vec3(q.xy + vec2(x, y) * texel * 1.2, q.z - 0.0006));
  return sum / 25.0;
}

const vec3 kDisk[12] = vec3[](vec3(1,1,1), vec3(-1,1,1), vec3(1,-1,1), vec3(-1,-1,1), vec3(1,1,-1), vec3(-1,1,-1),
                              vec3(1,-1,-1), vec3(-1,-1,-1), vec3(1,0,0), vec3(-1,0,0), vec3(0,1,0), vec3(0,0,1));
float phoenixShadow(vec3 p, vec3 N, float jitter) {
  vec3 d = p + N * 0.35 - phoenixPos.xyz;
  float dist = length(d);
  float ref = dist / phoenixPos.w - 0.0018;
  float spread = phoenixCol.w * 0.22 * clamp(dist / 60.0, 0.2, 1.5);
  float s = 0.0;
  for (int i = 0; i < 12; i++) s += texture(tCube, vec4(d + kDisk[i] * spread * (0.4 + 0.6 * jitter), ref));
  return s / 12.0;
}

void main() {
  float z = texture(tDepth, vUV).r;
  vec3 far = worldAt(vUV, 1.0);
  vec3 dir = normalize(far - uEye);
  if (z >= 1.0) {
    vec3 d = dir;
    if (uMirror > 0.5) d.y = abs(d.y);
    outColor = vec4(skyFull(d), 1.0);
    return;
  }
  vec3 P = worldAt(vUV, z);
  vec4 A = texture(tAlbedo, vUV);
  vec4 Nr = texture(tNormal, vUV);
  vec4 E = texture(tEmissive, vUV);
  vec3 albedo = A.rgb;
  float ao = A.a;
  if (uHasAO > 0.5) ao *= texture(tAO, vUV).r;
  vec3 N = normalize(Nr.xyz);
  float rough = Nr.a, metal = E.a;
  vec3 V = normalize(uEye - P);
  float jitter = hash12(gl_FragCoord.xy + fract(TIME) * 91.7);
  float uw = skyHorizon.w;
  float wl = ambGround.w;

  vec3 col = vec3(0.0);
  if (dot(albedo, vec3(1.0)) > 0.0005) {
    // key: the cracked moon, shadowed
    vec3 L = normalize(moonDir.xyz);
    float sh = moonShadow(P, N);
    col += brdf(N, V, L, albedo, rough, metal) * moonColor.rgb * 3.2 * sh;
    // fill: the second moon
    col += brdf(N, V, normalize(moon2Dir.xyz), albedo, max(rough, 0.4), metal) * moon2Color.rgb * 2.6;
    // sky/ground hemisphere
    vec3 amb = mix(ambGround.rgb, ambSky.rgb, N.y * 0.5 + 0.5);
    col += amb * albedo * ao * 2.2;
    // glossy sky reflection on wet things plus a cold rim for readability on small screens
    vec3 R = reflect(-V, N);
    float fres = pow(1.0 - max(dot(N, V), 0.0), 4.0);
    vec3 env = mix(ambGround.rgb, skySample(R).rgb * 1.6 + ambSky.rgb * 0.8, smoothstep(-0.25, 0.35, R.y));
    float gloss = 1.0 - rough;
    col += env * (0.04 + 0.7 * fres) * gloss * gloss * ao * mix(vec3(1.0), albedo * 8.0, metal);
    col += moonColor.rgb * fres * 0.30 * ao * smoothstep(-0.4, 0.6, dot(N, L) + 0.3);
    // lightning
    if (moon2Color.w > 0.0)
      col += vec3(0.28, 0.34, 0.75) * moon2Color.w * (max(dot(N, normalize(lightningDir.xyz)), 0.0) * 0.8 + 0.15) * albedo * 1.4 * ao;
    // the Phoenix: the only warm light
    if (counts.w > 0.5) {
      vec3 Lp = phoenixPos.xyz - P;
      float d = length(Lp);
      Lp /= d;
      float att = pointAtten(d, phoenixPos.w, phoenixCol.w);
      if (att > 0.0001) {
        float psh = phoenixShadow(P, N, jitter);
        vec3 lc = phoenixCol.rgb * att * psh;
        col += brdf(N, V, Lp, albedo, max(rough, 0.16), metal) * lc;
        col += albedo * lc * 0.06 * (0.5 + 0.5 * dot(N, Lp)) * ao;   // soft bounce wrap
        col += lc * fres * 0.06 * gloss * smoothstep(-0.2, 0.7, dot(N, Lp));
      }
    }
    int nl = int(counts.x);
    for (int i = 0; i < nl; i++) {
      vec3 Lp = lights[i].posR.xyz - P;
      float d2 = dot(Lp, Lp), r = lights[i].posR.w;
      if (d2 >= r * r) continue;
      float d = sqrt(d2);
      Lp /= d;
      float att = pointAtten(d, r, lights[i].col.w);
      col += brdf(N, V, Lp, albedo, max(rough, 0.2), metal) * lights[i].col.rgb * att;
      col += albedo * lights[i].col.rgb * att * 0.08 * ao;
    }
    col *= mix(1.0, ao, 0.35);
  }
  col += E.rgb;

  if (uw > 0.5) {
    // underwater: dim with depth, ripple caustics from the surface
    float depth = max(wl - P.y, 0.0);
    vec2 cq = P.xz * 0.34 + (P.y * 0.11);
    float c1 = 1.0 - abs(noise2(cq + vec2(TIME * 0.7, TIME * 0.4)) * 2.0 - 1.0);
    float c2 = 1.0 - abs(noise2(cq * 1.7 - vec2(TIME * 0.5, -TIME * 0.6)) * 2.0 - 1.0);
    float caustic = pow(c1 * c2, 5.0);
    col += albedo * vec3(0.10, 0.55, 0.35) * caustic * max(N.y, 0.0) * 2.2 * exp(-depth * 0.045);
  }
  outColor = vec4(col, 1.0);
}
