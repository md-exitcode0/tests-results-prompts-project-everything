#include "common.glsl"
in vec2 vUV;
layout(location = 0) out float outAO;
layout(binding = 1) uniform sampler2D tNormal;
layout(binding = 3) uniform sampler2D tDepth;

vec3 worldAt(vec2 uv) {
  float z = textureLod(tDepth, uv, 0.0).r;
  vec4 p = uInvViewProj * vec4(uv * 2.0 - 1.0, z * 2.0 - 1.0, 1.0);
  return p.xyz / p.w;
}

void main() {
  float z = texture(tDepth, vUV).r;
  if (z >= 1.0) { outAO = 1.0; return; }
  vec3 P = worldAt(vUV);
  vec3 N = normalize(texture(tNormal, vUV).xyz);
  float dist = length(P - camPos.xyz);
  if (dist > 700.0) { outAO = 1.0; return; }
  float radius = clamp(dist * 0.045, 0.25, 4.5);
  float screenR = radius / (dist * camUp.w * 2.0);
  float aspect = screenInfo.x / screenInfo.y;
  float a0 = hash12(gl_FragCoord.xy) * TAU;
  float occ = 0.0;
  const int S = 16;
  for (int i = 0; i < S; i++) {
    float f = (float(i) + 0.5) / float(S);
    float a = a0 + float(i) * 2.39996;
    vec2 off = vec2(cos(a) / aspect, sin(a)) * screenR * sqrt(f);
    vec3 Q = worldAt(clamp(vUV + off, vec2(0.001), vec2(0.999)));
    vec3 d = Q - P;
    float l = length(d);
    float nd = dot(N, d) / max(l, 1e-4);
    occ += max(nd - 0.08, 0.0) * (1.0 - smoothstep(radius * 0.8, radius * 2.0, l));
  }
  outAO = clamp(1.0 - occ / float(S) * 2.4, 0.0, 1.0);
}
