// one strand of silk light, ragged along its edges
layout(binding = 1) uniform sampler2D uNoise;
uniform float uTime;
in vec2 vSU;
in vec4 vC;
out vec4 oColor;
void main() {
  float s = vSU.x, u = vSU.y;
  s += (texture(uNoise, vec2(u * 7.0 - uTime * 0.31, vC.a * 2.3)).g - 0.5) * 0.75;
  float prof = max(exp(-s * s * 4.8) - 0.012, 0.0) + 0.45 * exp(-pow((s + 0.18) / 0.10, 2.0));
  prof *= 1.0 - smoothstep(0.8, 1.0, abs(vSU.x));
  float silk = texture(uNoise, vec2(u * 2.1 - uTime * 0.23, s * 0.07 + vC.a)).b;
  float flow = texture(uNoise, vec2(u * 0.9 - uTime * 0.17, vC.a * 3.7)).r;
  oColor = vec4(vC.rgb * prof * (0.30 + 1.35 * silk) * (0.30 + 1.4 * flow), 1.0);
}
