layout(binding = 0) uniform sampler2D uSrc;
uniform vec2 uTexel;
in vec2 vUV;
out vec4 oColor;
void main() {
  vec3 c = vec3(0);
  for (int y = -1; y <= 1; y++)
    for (int x = -1; x <= 1; x++) {
      float w = (x == 0 ? 2.0 : 1.0) * (y == 0 ? 2.0 : 1.0);
      c += texture(uSrc, vUV + uTexel * vec2(x, y)).rgb * w;
    }
  oColor = vec4(c / 16.0, 0.55);
}
