#include "common.glsl"
in vec3 vPos;
in vec3 vNormal;
in vec3 vLocal;
flat in float vMat;
flat in float vTint;
out vec4 oColor;
void main() {
  vec3 N = normalize(vNormal);
  if (!gl_FrontFacing) N = -N;
  int m = int(vMat + 0.5);
  vec3 albedo;
  vec3 glow = vec3(0);
  float n = texture(uNoise, vPos.xz * 0.9 + vPos.y * 0.37).g;
  if (m == 0) {  // needles, with snow lying on the upper boughs
    albedo = mix(vec3(0.012, 0.040, 0.034), vec3(0.030, 0.066, 0.046), vTint);
    float snow = smoothstep(0.30, 0.62, N.y + (n - 0.5) * 0.9) * smoothstep(0.2, 1.8, vLocal.y);
    albedo = mix(albedo, vec3(0.50, 0.56, 0.68), snow * 0.62);
  } else if (m == 1) {
    albedo = vec3(0.040, 0.028, 0.022);
  } else if (m == 2) {  // burning wood
    albedo = vec3(0.055, 0.030, 0.018) * (0.5 + n);
    float ember = smoothstep(0.45, 1.5, vLocal.y) * smoothstep(0.45, 0.75, texture(uNoise, vec2(vLocal.y * 0.8 - uTime * 0.05, atan(vLocal.z, vLocal.x) * 0.3 + vTint)).r);
    glow = vec3(3.0, 0.7, 0.08) * ember;
  } else if (m == 3) {
    albedo = vec3(0.085, 0.080, 0.090) * (0.6 + n);
  } else if (m == 4) {  // trousers, boots, packs: silhouettes under their lamps
    albedo = vec3(0.016, 0.017, 0.028);
  } else if (m == 10) {  // shell jackets, a colour each
    int k = int(vTint * 4.999);
    albedo = k == 0 ? vec3(0.200, 0.030, 0.022) : k == 1 ? vec3(0.022, 0.055, 0.170) : k == 2 ? vec3(0.230, 0.085, 0.010) : k == 3 ? vec3(0.012, 0.100, 0.092) : vec3(0.180, 0.120, 0.014);
    albedo *= 0.75 + 0.5 * n;
  } else if (m == 11) {  // the head torch itself
    albedo = vec3(0.1);
    glow = vec3(5.0, 3.6, 1.9);
  } else if (m == 7) {  // cornice snow
    albedo = vec3(0.74, 0.79, 0.88) * (0.85 + 0.25 * n);
  } else if (m == 8) {  // poles
    albedo = vec3(0.09, 0.07, 0.06);
  } else if (m == 9) {  // pennants and prayer flags: blue, white, red, green, yellow
    int k = int(vTint * 5.0);
    albedo = k == 0 ? vec3(0.05, 0.20, 0.75) : k == 1 ? vec3(0.80, 0.82, 0.86) : k == 2 ? vec3(0.80, 0.05, 0.04) : k == 3 ? vec3(0.04, 0.55, 0.20) : vec3(0.95, 0.60, 0.02);
    albedo *= 0.8 + 0.4 * n;
    glow = albedo * 0.10;
  } else {  // tents lit from inside
    albedo = vec3(0.16, 0.06, 0.02);
    float h = clamp(vLocal.y / 1.35, 0.0, 1.0);
    vec3 warm = mix(vec3(2.6, 1.05, 0.22), vec3(2.2, 0.50, 0.10), step(0.5, vTint));
    float cloth = 0.75 + 0.35 * n;
    float seam = 1.0 - 0.6 * smoothstep(0.90, 1.0, h) - 0.5 * (1.0 - smoothstep(0.0, 0.08, abs(abs(vLocal.z) - 0.55)));
    glow = warm * (1.0 - 0.75 * h) * cloth * max(seam, 0.2) * (m == 6 ? 0.22 : 0.75);
  }
  float ndl = max(dot(N, uMoon), 0.0);
  vec3 col = albedo * (vec3(0.34, 0.47, 0.80) * ndl * 0.8 + ambient(N)) + albedo * pointLights(vPos, N) * (m == 4 ? 0.35 : m == 10 ? 0.65 : 1.2) + glow;
  if (m == 3) {  // snow caps on the rocks
    float cap = smoothstep(0.55, 0.85, N.y + (n - 0.5) * 0.7);
    col = mix(col, vec3(0.70, 0.76, 0.86) * (vec3(0.34, 0.47, 0.80) * ndl * 0.9 + ambient(N) + pointLights(vPos, N)), cap * 0.8);
  }
  col += vec3(0.016, 0.030, 0.062) * pow(1.0 - abs(dot(N, normalize(uCam - vPos))), 3.0);
  oColor = vec4(haze(col, vPos), 1.0);
}
