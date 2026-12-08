layout(binding = 0) uniform sampler2D uSrc;
uniform vec2 uTexel;
uniform int uFirst;
in vec2 vUV;
out vec4 oColor;
vec3 s(float x, float y) {
  vec3 c = texture(uSrc, vUV + uTexel * vec2(x, y)).rgb;
  if (uFirst == 1) c = min(c, vec3(24.0));
  return c;
}
float karis(vec3 c) { return 1.0 / (1.0 + max(c.r, max(c.g, c.b)) * 0.25); }
void main() {
  vec3 a = s(-2, 2), b = s(0, 2), c = s(2, 2), d = s(-2, 0), e = s(0, 0), f = s(2, 0), g = s(-2, -2), h = s(0, -2), i = s(2, -2);
  vec3 j = s(-1, 1), k = s(1, 1), l = s(-1, -1), m = s(1, -1);
  vec3 g0 = (j + k + l + m) * 0.25, g1 = (a + b + d + e) * 0.25, g2 = (b + c + e + f) * 0.25, g3 = (d + e + g + h) * 0.25, g4 = (e + f + h + i) * 0.25;
  vec3 col;
  if (uFirst == 1) {
    float w0 = karis(g0) * 0.5, w1 = karis(g1) * 0.125, w2 = karis(g2) * 0.125, w3 = karis(g3) * 0.125, w4 = karis(g4) * 0.125;
    col = (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3 + g4 * w4) / (w0 + w1 + w2 + w3 + w4);
  } else {
    col = g0 * 0.5 + (g1 + g2 + g3 + g4) * 0.125;
  }
  oColor = vec4(col, 1.0);
}
