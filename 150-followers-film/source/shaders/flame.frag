uniform float uTime, uFlick;
layout(binding = 1) uniform sampler2D uNoise;
in vec2 vUV;
flat in int vLayer;
out vec4 oColor;
void main() {
  float s = float(vLayer) * 0.37;
  vec2 uv = vUV;
  float n1 = texture(uNoise, vec2(uv.x * 0.30 + s, uv.y * 0.42 - uTime * 0.85 - s)).r - 0.5;
  float n2 = texture(uNoise, vec2(uv.x * 0.75 - s, uv.y * 0.95 - uTime * 1.60)).g - 0.5;
  float x = uv.x + n1 * 0.95 * uv.y + n2 * 0.45 * uv.y;
  float y = uv.y - n1 * 0.55 - n2 * 0.30;
  float width = (1.0 - smoothstep(0.05, 0.98, y)) * smoothstep(-0.05, 0.22, y + 0.06) * 0.92;
  float body = smoothstep(width, width * 0.15, abs(x));
  body *= smoothstep(0.0, 0.07, uv.y) * (1.0 - smoothstep(0.72, 0.98, uv.y)) * (1.0 - smoothstep(0.80, 1.0, abs(uv.x)));
  float heat = body * (1.0 - clamp(y, 0.0, 1.0) * 0.75);
  vec3 col = mix(vec3(0.75, 0.07, 0.01), vec3(2.6, 0.78, 0.06), smoothstep(0.08, 0.55, heat));
  col = mix(col, vec3(4.6, 2.9, 0.85), smoothstep(0.55, 0.95, heat));
  float n3 = texture(uNoise, vec2(uv.x * 1.9 + s, uv.y * 2.3 - uTime * 2.7)).b;
  oColor = vec4(col * body * uFlick * (vLayer == 8 ? 0.11 : 0.31) * (0.55 + 0.95 * n3), 1.0);
}
