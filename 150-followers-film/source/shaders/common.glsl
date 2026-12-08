// shared by the mountain and its props
struct Light { vec4 posR; vec4 color; vec4 dirCos; };  // dirCos.w <= -1: shines every way
layout(std430, binding = 1) readonly buffer Lights { Light lights[]; };
uniform int uNLights;
uniform vec3 uCam, uMoon;
uniform float uTime, uAurora;
layout(binding = 1) uniform sampler2D uNoise;

// light 0 is the campfire: its light is taken away where something stands in the way
vec3 pointLights(vec3 P, vec3 N, float fireShade) {
  vec3 sum = vec3(0);
  for (int i = 0; i < uNLights; i++) {
    vec3 L = lights[i].posR.xyz - P;
    float d2 = dot(L, L), R = lights[i].posR.w;
    if (d2 > R * R) continue;
    float d = sqrt(d2);
    vec3 l = L / max(d, 1e-3);
    float fall = 1.0 - d / R;
    fall = fall * fall / (1.0 + d2 * (i == 0 ? 0.022 : 0.06));  // the campfire reaches further
    float nl = clamp((dot(N, l) + 0.35) / 1.35, 0.0, 1.0);
    float cc = lights[i].dirCos.w;
    if (cc > -1.0) {  // a headlamp: a cone with a faint spill around the wearer
      float spot = smoothstep(cc - 0.10, cc + 0.07, dot(-l, lights[i].dirCos.xyz));
      fall *= max(spot * 2.6, 0.16 * exp(-d2 * 0.12));
    }
    if (i == 0) fall *= fireShade;
    sum += lights[i].color.rgb * (fall * nl);
  }
  return sum;
}
vec3 pointLights(vec3 P, vec3 N) { return pointLights(P, N, 1.0); }

vec3 ambient(vec3 N) {
  float up = N.y * 0.5 + 0.5;
  vec3 a = mix(vec3(0.012, 0.016, 0.034), vec3(0.050, 0.082, 0.175), up);
  float shift = 0.5 + 0.5 * sin(uTime * 0.23 + N.x * 1.7);
  a += mix(vec3(0.010, 0.115, 0.075), vec3(0.060, 0.040, 0.140), shift * shift) * uAurora * up * up;
  a += vec3(0.040, 0.012, 0.075) * uAurora * clamp(-N.z, 0.0, 1.0);
  return a;
}

vec3 haze(vec3 col, vec3 P) {
  vec3 d = P - uCam;
  float dist = length(d);
  float f = 1.0 - exp(-max(dist - 60.0, 0.0) * 0.0021);
  float valley = exp(-max(P.y, 0.0) / 17.0) * (1.0 - exp(-dist * 0.006));
  vec3 fogCol = vec3(0.016, 0.032, 0.070) + vec3(0.004, 0.045, 0.034) * uAurora;
  col = mix(col, fogCol, clamp(f, 0.0, 0.93));
  col = mix(col, fogCol * 1.5 + vec3(0.006, 0.008, 0.016), valley * 0.50);
  // two banks of cloud sliding through the valleys and across the flanks
  float far = smoothstep(30.0, 90.0, dist);
  float w1 = texture(uNoise, P.xz * 0.0052 + vec2(uTime * 0.011, 0.0)).r * 0.7 + texture(uNoise, P.xz * 0.019 - vec2(uTime * 0.022, 0.0)).g * 0.3;
  float bank1 = exp(-pow((P.y - 17.0 - 9.0 * w1) / 5.5, 2.0)) * smoothstep(0.40, 0.62, w1);
  float w2 = texture(uNoise, P.xz * 0.0085 + vec2(uTime * 0.019, 0.37)).g * 0.65 + texture(uNoise, P.xz * 0.031 + vec2(uTime * 0.035, 0.0)).r * 0.35;
  float bank2 = exp(-pow((P.y - 47.0 - 8.0 * w2) / 4.5, 2.0)) * smoothstep(0.50, 0.70, w2);
  vec3 cloud = fogCol * 3.2 + vec3(0.022, 0.032, 0.058);
  col = mix(col, cloud, clamp((bank1 * 0.75 + bank2 * 0.50) * far, 0.0, 0.82));
  return col;
}
