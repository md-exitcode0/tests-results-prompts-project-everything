// exposure, bloom, anamorphic streak, filmic curve, vignette, dither
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
vec3 aces(vec3 x) {
  mat3 mi = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
  mat3 mo = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);
  vec3 v = mi * x;
  vec3 a = v * (v + 0.0245786) - 0.000090537;
  vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081;
  return clamp(mo * (a / b), 0.0, 1.0);
}
vec3 srgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
void main() {
  vec2 d = uv - 0.5;
  float rr = dot(d, d);
  vec2 ca = d * rr * 0.0065;
  vec3 col = vec3(textureLod(hdr, uv - ca, 0.0).r, textureLod(hdr, uv, 0.0).g, textureLod(hdr, uv + ca, 0.0).b);
  vec3 bl = vec3(textureLod(bloom, uv - ca * 2.0, 0.0).r, textureLod(bloom, uv, 0.0).g, textureLod(bloom, uv + ca * 2.0, 0.0).b);
  col += bl * uA.z;
  vec3 streak = vec3(0.0);
  for (int i = -24; i <= 24; i++) {
    float x = float(i) / 24.0;
    streak += max(textureLod(wide, uv + vec2(x * 0.23, 0.0), 0.0).rgb - 0.9, 0.0) * exp(-x * x * 4.0);
  }
  col += streak * vec3(0.30, 0.48, 1.0) * 0.0038;
  col *= uA.x * (1.0 - 0.62 * smoothstep(0.08, 0.62, rr));
  col = aces(col);
  col = srgb(col) * uA.y;
  col += (h12(gl_FragCoord.xy + uA.w * 61.7) + h12(gl_FragCoord.yx * 1.7 + uA.w * 13.1) - 1.0) / 255.0;
  fragColor = vec4(col, 1.0);
}
