#include "common.glsl"
#include "aurora.glsl"
layout(binding = 3) uniform sampler2D uHorizon;
uniform vec4 uLake;
in vec3 vPos;
out vec4 oColor;
void main() {
  vec3 V = normalize(vPos - uCam);
  float dist = length(vPos - uCam);
  // old ice: broad swells, fine grain
  float n1 = texture(uNoise, vPos.xz * 0.011).r - 0.5, n2 = texture(uNoise, vPos.xz * 0.012 + 0.37).g - 0.5;
  float f1 = texture(uNoise, vPos.xz * 0.12).b - 0.5, f2 = texture(uNoise, vPos.xz * 0.12 + 0.61).a - 0.5;
  vec3 N = normalize(vec3(n1 * 0.045 + f1 * 0.018, 1.0, n2 * 0.045 + f2 * 0.018));
  vec3 R = reflect(V, N);
  R.y = abs(R.y);
  float az = atan(R.x, R.z);
  float sky = R.y / max(length(R.xz), 1e-3);
  float skyline = texture(uHorizon, vec2(az / 6.2831853 + 0.5, 0.5)).r;

  vec3 refl = mix(vec3(0.030, 0.062, 0.128), vec3(0.006, 0.012, 0.045), smoothstep(0.0, 0.35, R.y));
  refl += aurora(R) * uAurora * 1.9;
  // the mountain, upside down
  float streak = texture(uNoise, vec2(az * 2.4, sky * 0.9)).g;
  float snowy = smoothstep(0.46, 0.66, streak + (sky / max(skyline, 0.01)) * 0.18);
  vec3 rock = mix(vec3(0.010, 0.016, 0.036), vec3(0.085, 0.125, 0.235), snowy);
  refl = mix(refl, rock, smoothstep(0.012, -0.006, sky - skyline));

  float fres = mix(0.50, 1.0, pow(1.0 - clamp(-V.y, 0.0, 1.0), 3.0));
  vec3 col = vec3(0.006, 0.020, 0.032) + refl * fres;

  // cracks in the ice and wind-blown snow lying on it
  float c1 = abs(texture(uNoise, vPos.xz * 0.021 + vec2(f1, f2) * 0.05).r - 0.5);
  float c2 = abs(texture(uNoise, vPos.xz * 0.052 + 0.5).g - 0.5);
  float crack = max(1.0 - smoothstep(0.0, 0.008, c1), (1.0 - smoothstep(0.0, 0.006, c2)) * 0.5);
  col += vec3(0.10, 0.19, 0.26) * crack * (1.0 - smoothstep(120.0, 320.0, dist));
  vec2 q = (vPos.xz - uLake.xy) / uLake.zw;
  float shore = smoothstep(0.66, 1.08, length(q) + (texture(uNoise, vPos.xz * 0.03).r - 0.5) * 0.7);
  float patches = smoothstep(0.60, 0.74, texture(uNoise, vPos.xz * vec2(0.014, 0.045)).b);
  vec3 snow = vec3(0.70, 0.76, 0.86) * (vec3(0.30, 0.42, 0.72) * 0.35 + ambient(vec3(0, 1, 0)));
  col = mix(col, snow, clamp(max(shore, patches * 0.45), 0.0, 1.0));
  col += pointLights(vPos, N) * 0.05;
  oColor = vec4(haze(col, vPos), 1.0);
}
