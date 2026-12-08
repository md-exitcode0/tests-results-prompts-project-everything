// the haze around the finished "150" and the pleated curtains of light standing on it
uniform float uTime, uDigitsH, uDigitsA, uWrite, uBoom;
uniform vec2 uDigitsAt;
layout(binding = 1) uniform sampler2D uNoise;
layout(binding = 2) uniform sampler2D uField;  // r: distance to the strokes
in vec2 vUV;
out vec4 oColor;

float field(vec2 p) {
  vec2 c = clamp(p, vec2(-1.28, -0.69), vec2(1.28, 0.69));
  return texture(uField, vec2((c.x + 1.3) / 2.6, (c.y + 0.7) / 1.4)).r + length(p - c);
}

void main() {
  vec2 px = vec2(vUV.x * 1920.0, (1.0 - vUV.y) * 1080.0);
  vec2 p = (px - uDigitsAt) / uDigitsH;
  p.y = -p.y;
  if (abs(p.x) > 1.5 || p.y < -0.9 || p.y > 0.98) discard;
  float shown = smoothstep(0.45, 1.0, uWrite);

  vec2 w = p;
  w.x += (texture(uNoise, vec2(p.y * 0.9 - uTime * 0.11, p.x * 0.31)).r - 0.5) * 0.085;
  w.y += (texture(uNoise, vec2(p.x * 1.1 + uTime * 0.09, p.y * 0.37)).g - 0.5) * 0.070;
  float d = field(w);

  vec3 green = vec3(0.06, 1.00, 0.48), cyan = vec3(0.10, 0.74, 1.00), violet = vec3(0.58, 0.14, 1.00);
  float shift = 0.5 + 0.5 * sin(uTime * 0.9 + p.x * 2.0);
  vec3 body = mix(green, cyan, smoothstep(-0.35, 0.42, p.y) * (0.6 + 0.4 * shift));
  float patchy = 0.45 + 1.1 * texture(uNoise, vec2(p.x * 0.9 + uTime * 0.05, p.y * 0.9 - uTime * 0.08)).b;
  vec3 col = body * (exp(-d * d / 0.0060) * 0.10 + exp(-d * 8.0) * 0.07) * patchy;

  // curtains: each column hangs from the nearest stroke below it, swaying as it goes up
  float x = p.x + sin(p.y * 8.0 + uTime * 1.7 + p.x * 3.0) * 0.022 + (texture(uNoise, vec2(p.x * 0.8, p.y * 0.8 - uTime * 0.06)).a - 0.5) * 0.05;
  float tall = 0.07 + 0.40 * smoothstep(0.25, 0.75, texture(uNoise, vec2(x * 1.45 + uTime * 0.045, 0.31)).r);
  tall = min(tall, 0.34);
  float hit = -1.0;
  for (int i = 0; i < 26; i++) {
    float h = float(i) / 25.0 * tall;
    if (field(vec2(x, p.y - h)) < 0.026) { hit = h; break; }
  }
  if (hit >= 0.0) {
    float k = hit / tall;
    float a = texture(uNoise, vec2(x * 5.5 + uTime * 0.06, 0.73)).g;
    float b = texture(uNoise, vec2(x * 15.0 - uTime * 0.11, 0.13)).b;
    float pleat = 0.10 + 3.2 * pow(max(a - 0.28, 0.0), 1.6) + 1.6 * max(b - 0.5, 0.0);
    col += mix(mix(green, cyan, smoothstep(0.0, 0.4, k)), violet, smoothstep(0.3, 0.9, k)) * pow(max(1.0 - k, 0.0), 1.4) * pleat * 0.20;
  }
  oColor = vec4(col * shown * uDigitsA * (0.9 + 1.0 * uBoom), 1.0);
}
