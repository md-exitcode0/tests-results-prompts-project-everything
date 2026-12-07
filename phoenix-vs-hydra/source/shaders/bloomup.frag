in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tSrc;
uniform float uWeight;
void main() {
  vec2 t = 1.0 / vec2(textureSize(tSrc, 0));
  vec3 c = vec3(0.0);
  for (int x = -1; x <= 1; x++)
    for (int y = -1; y <= 1; y++)
      c += textureLod(tSrc, vUV + vec2(x, y) * t, 0.0).rgb * (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0);
  outColor = vec4(c / 16.0 * uWeight, 1.0);
}
