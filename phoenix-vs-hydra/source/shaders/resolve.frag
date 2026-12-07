#include "common.glsl"
in vec2 vUV;
layout(location = 0) out vec4 outColor;   // rgb colour, a = distance in metres
layout(location = 1) out vec2 outVel;
layout(binding = 0) uniform sampler2D tColor;
layout(binding = 2) uniform sampler2D tVel;
layout(binding = 3) uniform sampler2D tDepth;
uniform vec2 uSrcTexel;
uniform float uSS;

void main() {
  vec3 c = vec3(0.0);
  float w = 0.0;
  if (uSS > 1.01) {
    // wide tent covering the supersampled footprint; compress highlights while averaging to avoid fireflies
    float r = (uSS - 1.0) * 0.5 + 0.28;
    for (int x = -1; x <= 1; x++)
      for (int y = -1; y <= 1; y++) {
        float wk = (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0);
        vec3 s = textureLod(tColor, vUV + vec2(x, y) * uSrcTexel * r, 0.0).rgb;
        s /= 1.0 + max(s.r, max(s.g, s.b)) * 0.12;
        c += s * wk;
        w += wk;
      }
    c /= w;
    c /= max(1.0 - max(c.r, max(c.g, c.b)) * 0.12, 0.02);
  } else {
    c = textureLod(tColor, vUV, 0.0).rgb;
  }
  float z = 1.0;
  vec2 vel = vec2(0.0);
  for (int i = 0; i < 4; i++) {
    vec2 o = vec2(i & 1, i >> 1) - 0.5;
    vec2 uv = vUV + o * uSrcTexel * (uSS - 1.0 + 0.001);
    float s = textureLod(tDepth, uv, 0.0).r;
    if (s <= z) { z = s; vel = textureLod(tVel, uv, 0.0).rg; }
  }
  vec4 wp = uInvViewProj * vec4(vUV * 2.0 - 1.0, min(z, 0.9999999) * 2.0 - 1.0, 1.0);
  vec3 P = wp.xyz / wp.w;
  float dist = length(P - camPos.xyz);
  if (z >= 1.0) {
    dist = 20000.0;
    vec4 pc = uPrevViewProj * vec4(camPos.xyz + normalize(P - camPos.xyz) * 5000.0, 1.0);
    vec4 cc = uViewProj * vec4(camPos.xyz + normalize(P - camPos.xyz) * 5000.0, 1.0);
    vel = pc.w > 0.0 ? (cc.xy / cc.w - pc.xy / pc.w) * 0.5 : vec2(0.0);
  }
  outColor = vec4(c, min(dist, 30000.0));
  outVel = vel;
}
