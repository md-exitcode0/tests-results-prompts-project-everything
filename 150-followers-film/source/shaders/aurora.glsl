// layered curtains: a bright lower hem that folds along the horizon, rays standing on it.
// Needs uNoise and uTime. Colour drifts from green toward violet and back.
vec3 aurora(vec3 rd) {
  if (rd.y < 0.0) return vec3(0);
  float az = atan(rd.x, -rd.z);
  float el = rd.y / max(length(rd.xz), 1e-3);
  vec3 sum = vec3(0);
  for (int c = 0; c < 4; c++) {
    float fc = float(c);
    float fold = texture(uNoise, vec2(az * 0.17 + fc * 0.31 + uTime * 0.0065, fc * 0.23 + uTime * 0.004)).r - 0.5;
    float fold2 = texture(uNoise, vec2(az * 0.47 - uTime * 0.012, fc * 0.61)).g - 0.5;
    // each curtain runs at its own height and slant, so they cross instead of stacking
    float lift = c == 0 ? 0.085 : c == 1 ? 0.23 : c == 2 ? 0.40 : 0.15;
    float slant = c == 0 ? 0.03 : c == 1 ? -0.17 : c == 2 ? 0.21 : -0.06;
    float base = lift + slant * az + fold * 0.52 + fold2 * 0.13;
    float d = el - base;
    if (d < -0.05) continue;
    float hem = smoothstep(-0.016, 0.012, d);
    float tall = 0.070 + 0.13 * texture(uNoise, vec2(az * 0.9 + fc, uTime * 0.014)).g;
    float body = exp(-max(d, 0.0) / tall) + 0.9 * exp(-pow(d / 0.014, 2.0));
    float x = az + fold * 0.55 + d * 0.06 * (fc - 1.5);
    float r1 = texture(uNoise, vec2(x * 1.10 + uTime * 0.014, fc * 0.17)).b;
    float r2 = texture(uNoise, vec2(x * 3.30 - uTime * 0.025, fc * 0.41)).a;
    float r3 = texture(uNoise, vec2(x * 8.50 + uTime * 0.040, fc * 0.73)).b;
    float rays = 0.16 + 2.4 * pow(max(r1 - 0.22, 0.0), 2.0) + 0.9 * max(r2 - 0.42, 0.0) + 0.7 * max(r3 - 0.50, 0.0);
    float where = smoothstep(0.32, 0.66, texture(uNoise, vec2(az * 0.33 + fc * 0.37 - uTime * 0.006, 0.21 + fc * 0.29)).r) * 0.9 + 0.1;
    float shift = 0.5 + 0.5 * sin(uTime * 0.23 + az * 1.7 + fc * 1.9);
    vec3 low = mix(vec3(0.05, 1.00, 0.45), vec3(0.10, 0.70, 0.95), shift * shift * 0.8);
    vec3 col = mix(low, vec3(0.06, 0.50, 0.78), smoothstep(0.0, 0.09, d));
    col = mix(col, mix(vec3(0.45, 0.11, 0.80), vec3(0.80, 0.10, 0.55), shift), smoothstep(0.045, 0.21, d));
    sum += col * hem * body * rays * where * (c == 3 ? 0.55 : 1.0 - 0.13 * fc);
  }
  return sum * smoothstep(0.0, 0.07, rd.y) * 0.40;
}
