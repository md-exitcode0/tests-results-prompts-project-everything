#include "common.glsl"
in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tColor;
uniform float uMaxCoc;   // pixels of blur for something infinitely far behind the focus plane

float cocAt(float d) { return min(abs(1.0 - moonDir.w / max(d, 0.05)) * uMaxCoc, uMaxCoc * 1.8); }

void main() {
  vec2 texel = 1.0 / vec2(textureSize(tColor, 0));
  vec4 c = textureLod(tColor, vUV, 0.0);
  float centerSize = cocAt(c.a);
  vec3 color = c.rgb;
  float tot = 1.0;
  float maxR = min(uMaxCoc * 1.8, 38.0);
  float radius = 0.6;
  float ang = hash12(gl_FragCoord.xy) * TAU;
  float step_ = max(0.55, maxR * maxR / 220.0);
  for (; radius < maxR; ang += 2.39996323) {
    vec2 tc = vUV + vec2(cos(ang), sin(ang)) * texel * radius;
    vec4 s = textureLod(tColor, tc, 0.0);
    float sz = cocAt(s.a);
    if (s.a > c.a) sz = clamp(sz, 0.0, centerSize * 2.0);
    float m = smoothstep(radius - 0.8, radius + 0.8, sz);
    color += mix(color / tot, s.rgb, m);
    tot += 1.0;
    radius += step_ / radius;
  }
  outColor = vec4(color / tot, c.a);
}
