#include "common.glsl"
in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tColor;
layout(binding = 2) uniform sampler2D tVel;
uniform float uScale;
void main() {
  vec4 c = textureLod(tColor, vUV, 0.0);
  vec2 res = vec2(textureSize(tColor, 0));
  // dominant velocity in a small neighbourhood so silhouettes smear outwards too
  vec2 v = texture(tVel, vUV).rg;
  float best = length(v);
  for (int i = 0; i < 8; i++) {
    float a = float(i) * 0.785398;
    vec2 o = vec2(cos(a), sin(a)) * 12.0 / res;
    vec2 s = textureLod(tVel, vUV + o, 0.0).rg;
    float d = textureLod(tColor, vUV + o, 0.0).a;
    if (length(s) > best * 1.4 && d < c.a * 1.02) { best = length(s); v = mix(v, s, 0.7); }
  }
  v *= uScale * 0.5;
  float px = length(v * res);
  if (px < 0.8) { outColor = c; return; }
  float maxPx = 55.0;
  if (px > maxPx) v *= maxPx / px;
  float jit = hash12(gl_FragCoord.xy + fract(TIME * 5.3) * 71.0) - 0.5;
  vec3 acc = c.rgb;
  float w = 1.0;
  const int N = 16;
  for (int i = 0; i < N; i++) {
    float t = (float(i) + 0.5 + jit) / float(N) - 0.5;
    vec2 uv = vUV + v * t;
    vec4 s = textureLod(tColor, uv, 0.0);
    float wk = s.a < c.a * 0.95 ? clamp(length(texture(tVel, uv).rg * uScale * 0.5 * res) / max(abs(t) * px * 1.0, 1.0), 0.0, 1.0) : 1.0;
    acc += s.rgb * wk;
    w += wk;
  }
  outColor = vec4(acc / w, c.a);
}
