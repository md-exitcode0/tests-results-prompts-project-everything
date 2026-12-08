layout(binding = 0) uniform sampler2D uScene;   // 2x, sampled between four texels
layout(binding = 1) uniform sampler2D uBloom;
layout(binding = 2) uniform sampler2D uSoft;
layout(binding = 3) uniform sampler2D uDepth;
layout(binding = 4) uniform sampler2D uSmall;   // quarter size copy, for out of focus things
uniform float uExposure, uBlur, uDim, uFocus, uDof;
uniform vec2 uMotion;  // whip pans smear the picture, in uv
uniform int uFrame;
in vec2 vUV;
out vec4 oColor;

vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
float hash(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float distanceAt(vec2 uv) {
  const float zn = 0.8, zf = 5000.0;
  float z = texture(uDepth, uv).r * 2.0 - 1.0;
  return 2.0 * zn * zf / (zf + zn - z * (zf - zn));
}
// depth of field: the lantern plane is sharp, the far mountain and near snow soften
vec3 scene(vec2 uv) {
  vec3 sharp = texture(uScene, uv).rgb;
  if (uDof < 0.01) return sharp;
  float d = distanceAt(uv);
  float coc = d > 3000.0 ? 0.45 : clamp(abs(1.0 - uFocus / d) * 1.25 - 0.16, 0.0, 1.0);
  coc *= uDof;
  if (coc < 0.02) return sharp;
  vec2 r = vec2(7.0 / 1920.0, 7.0 / 1080.0) * coc;
  vec3 sum = texture(uSmall, uv).rgb;
  for (int i = 0; i < 12; i++) {
    float a = float(i) * 2.39996, k = sqrt((float(i) + 0.5) / 12.0);
    sum += texture(uSmall, uv + vec2(cos(a), sin(a)) * r * k).rgb;
  }
  return mix(sharp, sum / 13.0, smoothstep(0.0, 0.45, coc));
}
void main() {
  vec3 col;
  float m = length(uMotion);
  if (m > 0.0008) {
    col = vec3(0);
    float j = hash(gl_FragCoord.xy + float(uFrame));
    for (int i = 0; i < 24; i++) col += texture(uSmall, vUV + uMotion * ((float(i) + j) / 24.0 - 0.5)).rgb;
    col = mix(scene(vUV), col / 24.0, clamp(m * 60.0, 0.0, 1.0));
  } else {
    col = scene(vUV);
  }
  vec3 bloom = texture(uBloom, vUV).rgb;
  col = mix(col + bloom * 0.34, texture(uSoft, vUV).rgb * 1.05, uBlur);
  col *= uExposure * (1.0 - uDim) * 1.12;
  col = aces(col);
  col = pow(col, vec3(1.0 / 2.2));
  // cool shadows, warm light
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col += vec3(-0.006, 0.000, 0.016) * (1.0 - smoothstep(0.0, 0.45, l));
  col = mix(vec3(l), col, 1.07);
  vec2 q = vUV - 0.5;
  col *= 1.0 - dot(q, q) * 0.46;
  // triangular dither against banding in the night sky
  float n = hash(gl_FragCoord.xy + float(uFrame % 64) * 17.31) + hash(gl_FragCoord.yx * 1.37 + float(uFrame % 64) * 7.77) - 1.0;
  oColor = vec4(col + n / 255.0, 1.0);
}
