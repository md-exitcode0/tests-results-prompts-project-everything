in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tOld;
layout(binding = 1) uniform sampler2D tNew;
uniform vec2 uCenter;
uniform float uRadius, uAmount, uAspect;
// A ripple spreads over the water; inside it the world has started again.
void main() {
  vec2 d = (vUV - uCenter) * vec2(uAspect, 1.4);
  float r = length(d);
  vec2 dw = (vUV - uCenter) * vec2(uAspect, 1.85);
  float rw = length(dw);
  float dr = rw - uRadius;
  float env = exp(-pow(dr * 8.0, 2.0)) * smoothstep(0.24, 0.0, dr);
  float wave = sin(dr * 115.0) * env;
  float crest = pow(max(wave, 0.0), 5.0);
  float trough = pow(max(-wave, 0.0), 2.5);
  vec2 dir = rw > 1e-4 ? dw / rw / vec2(uAspect, 1.85) : vec2(0.0);
  float live = clamp(1.0 - uAmount * uAmount, 0.0, 1.0) * clamp(uRadius * 6.0, 0.0, 1.0);
  vec2 off = dir * wave * 0.032 * live;
  vec3 a = texture(tOld, vUV + off).rgb;
  vec3 b = texture(tNew, vUV + off).rgb;
  float m = 1.0 - smoothstep(uRadius - 0.025, uRadius + 0.015, rw);
  m = max(m, uAmount);
  vec3 c = mix(a, b, m);
  c *= 1.0 - trough * 0.42 * live;
  c += vec3(0.24, 0.44, 0.50) * crest * 0.24 * live;
  outColor = vec4(c, 1.0);
}
