in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tSrc;
uniform float uFirst;
vec3 s(vec2 uv) { return textureLod(tSrc, uv, 0.0).rgb; }
float karis(vec3 c) { return 1.0 / (1.0 + dot(c, vec3(0.2126, 0.7152, 0.0722)) * 0.25); }
void main() {
  vec2 t = 1.0 / vec2(textureSize(tSrc, 0));
  vec3 a = s(vUV + t * vec2(-2, 2)), b = s(vUV + t * vec2(0, 2)), c = s(vUV + t * vec2(2, 2));
  vec3 d = s(vUV + t * vec2(-2, 0)), e = s(vUV), f = s(vUV + t * vec2(2, 0));
  vec3 g = s(vUV + t * vec2(-2, -2)), h = s(vUV + t * vec2(0, -2)), i = s(vUV + t * vec2(2, -2));
  vec3 j = s(vUV + t * vec2(-1, 1)), k = s(vUV + t * vec2(1, 1)), l = s(vUV + t * vec2(-1, -1)), m = s(vUV + t * vec2(1, -1));
  vec3 col;
  if (uFirst > 0.5) {
    vec3 g0 = (j + k + l + m) * 0.25, g1 = (a + b + d + e) * 0.25, g2 = (b + c + e + f) * 0.25,
         g3 = (d + e + g + h) * 0.25, g4 = (e + f + h + i) * 0.25;
    float w0 = karis(g0) * 0.5, w1 = karis(g1) * 0.125, w2 = karis(g2) * 0.125, w3 = karis(g3) * 0.125, w4 = karis(g4) * 0.125;
    col = (g0 * w0 + g1 * w1 + g2 * w2 + g3 * w3 + g4 * w4) / (w0 + w1 + w2 + w3 + w4);
    float br = max(col.r, max(col.g, col.b));
    float soft = clamp(br - 0.55 + 0.45, 0.0, 0.9);
    soft = soft * soft / 1.8;
    col *= max(soft, br - 0.55) / max(br, 1e-4);
    col = min(col, vec3(60.0));
  } else {
    col = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  }
  if (any(isnan(col)) || any(isinf(col))) col = vec3(0.0);
  col = max(col, vec3(0.0));
  outColor = vec4(col, 1.0);
}
