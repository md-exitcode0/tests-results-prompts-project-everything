layout(binding = 8) uniform sampler2D tSky;

vec4 skySample(vec3 d) {
  float az = atan(d.z, d.x) / TAU + 0.5;
  float el = asin(clamp(d.y, 0.0, 1.0));
  float v = sqrt(el / (PI * 0.5));
  return textureLod(tSky, vec2(az, clamp(v, 0.002, 0.998)), 0.0);
}

// background: sky texture plus crisp stars and the small second moon
vec3 skyFull(vec3 d) {
  vec4 s = skySample(d);
  vec3 col = s.rgb;
  float clear = 1.0 - s.a;
  if (d.y > 0.0 && lightningDir.w > 0.0) {
    vec3 q = d * 230.0;
    vec3 ip = floor(q);
    vec3 h = hash33(ip);
    if (h.x > 0.965) {
      vec3 off = q - ip - (0.25 + 0.5 * hash33(ip + 19.0));
      float tw = 0.7 + 0.3 * sin(TIME * (1.0 + h.y * 4.0) + h.z * 30.0);
      col += mix(vec3(0.55, 0.75, 1.0), vec3(0.75, 1.0, 0.9), h.z) * exp(-dot(off, off) * 34.0) * pow(h.y, 5.0) * 2.4 * tw * clear * lightningDir.w;
    }
  }
  if (miscA.w > 0.0) {   // second, smaller moon
    vec3 m = normalize(vec3(0.40, 0.46, -0.79));
    float c = dot(d, m);
    float r = 0.019;
    if (c > 0.9) {
      vec3 t = normalize(cross(m, vec3(0, 1, 0))), b = cross(t, m);
      vec2 q = vec2(dot(d, t), dot(d, b)) / r;
      float rr = dot(q, q);
      if (rr < 1.0) {
        vec3 n = vec3(q, sqrt(1.0 - rr));
        float lit = smoothstep(-0.1, 0.6, dot(n, normalize(vec3(0.7, 0.4, 0.55))));
        float tex = 0.7 + 0.5 * fbm2(q * 3.3 + 4.0) - 0.25 * smoothstep(0.45, 0.7, noise2(q * 2.1));
        vec3 mc = vec3(0.30, 0.62, 0.58) * tex * (0.05 + lit);
        col = mix(col, mc * 0.9 + col * 0.3, (1.0 - smoothstep(0.92, 1.0, rr)) * clear * miscA.w);
      }
      col += vec3(0.015, 0.05, 0.048) * exp(-(1.0 - c) * 900.0) * miscA.w;
    }
  }
  return col;
}
