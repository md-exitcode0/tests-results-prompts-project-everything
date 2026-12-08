uniform mat4 uIVP;
uniform vec3 uCam, uMoon;
uniform float uTime, uAurora, uDigitsH, uDigitsA;
uniform vec2 uDigitsAt;
layout(binding = 1) uniform sampler2D uNoise;
in vec2 vUV;
out vec4 oColor;

float hash(vec3 p) {
  p = fract(p * 0.3183099 + vec3(0.1, 0.17, 0.13));
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
vec3 stars(vec3 d, float scale, float density) {
  vec3 p = d * scale;
  vec3 c = floor(p);
  float h = hash(c);
  if (h < 1.0 - density) return vec3(0);
  vec3 o = vec3(hash(c + 7.1), hash(c + 13.7), hash(c + 29.3)) * 0.6 + 0.2;
  float r = length(p - c - o);
  float b = (h - (1.0 - density)) / density;
  float tw = 0.62 + 0.38 * sin(uTime * (2.0 + 6.0 * b) + h * 300.0) * (0.6 + 0.4 * sin(uTime * 1.3 + h * 77.0));
  vec3 tint = mix(vec3(0.7, 0.8, 1.0), vec3(1.0, 0.86, 0.68), hash(c + 3.3));
  return tint * exp(-r * r * 38.0) * (0.15 + 1.6 * b * b * b) * tw;
}

#include "aurora.glsl"

// the moon, high over the western ranges, with its halo
vec3 moon(vec3 rd) {
  vec3 m = normalize(vec3(-0.356, 0.157, -0.92));  // far enough in that the halo is never cut
  float a = acos(clamp(dot(rd, m), -1.0, 1.0));
  const float R = 0.0165;
  vec3 col = vec3(0.30, 0.40, 0.62) * exp(-a * 26.0) * 0.55 + vec3(0.16, 0.22, 0.38) * exp(-a * 8.0) * 0.30;
  float ring = exp(-pow((a - 0.108) / 0.0060, 2.0));
  col += mix(vec3(0.10, 0.07, 0.06), vec3(0.05, 0.08, 0.14), smoothstep(0.104, 0.114, a)) * ring * 0.75;
  if (a < R * 1.1) {
    vec3 x = normalize(cross(vec3(0, 1, 0), m)), y = cross(m, x);
    vec2 uv = vec2(dot(rd, x), dot(rd, y)) / R;
    float r = length(uv);
    float seas = texture(uNoise, uv * 0.16 + 0.31).r;
    float pits = texture(uNoise, uv * 0.55 + 0.11).g;
    vec3 face = vec3(1.9, 1.95, 2.05) * (0.60 + 0.65 * smoothstep(0.32, 0.62, seas)) * (0.85 + 0.3 * pits);
    face *= 0.72 + 0.28 * sqrt(max(0.0, 1.0 - r * r));
    col = mix(col, face, 1.0 - smoothstep(0.93, 1.03, r));
  }
  return col;
}

void main() {
  vec4 far = uIVP * vec4(vUV * 2.0 - 1.0, 1.0, 1.0);
  vec3 rd = normalize(far.xyz / far.w - uCam);
  float up = max(rd.y, 0.0);

  vec3 col = mix(vec3(0.030, 0.062, 0.128), vec3(0.008, 0.016, 0.052), smoothstep(0.0, 0.30, up));
  col = mix(col, vec3(0.002, 0.004, 0.017), smoothstep(0.25, 0.9, up));
  col += vec3(0.004, 0.040, 0.030) * uAurora * exp(-up * 7.0);

  // the milky way
  vec3 axis = normalize(vec3(0.62, 0.55, 0.56));
  float band = exp(-pow(dot(rd, axis) * 4.4, 2.0));
  vec2 muv = vec2(atan(rd.z, rd.x), rd.y);
  float clouds = texture(uNoise, muv * vec2(0.55, 1.3)).r * texture(uNoise, muv * vec2(1.7, 3.1)).g;
  col += vec3(0.060, 0.062, 0.095) * band * smoothstep(0.10, 0.55, clouds) * smoothstep(0.0, 0.2, up);

  // keep the sky quiet right behind the digits
  vec2 px = vec2(vUV.x * 1920.0, (1.0 - vUV.y) * 1080.0);
  vec2 dq = (px - uDigitsAt) / (vec2(1.35, 0.82) * uDigitsH);
  float hush = 1.0 - 0.80 * uDigitsA * exp(-dot(dq, dq) * 1.7);

  float starFade = smoothstep(-0.01, 0.10, rd.y);
  col += (stars(rd, 260.0, 0.045) + stars(rd, 120.0, 0.030) * 1.7 + stars(rd, 520.0, 0.10) * 0.35 * (1.0 + band * 2.0)) * starFade * 0.8 * (0.5 + 0.5 * hush);
  col += aurora(rd) * uAurora * hush;
  col += moon(rd);

  oColor = vec4(col, 1.0);
}
