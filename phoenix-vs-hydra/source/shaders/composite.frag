#include "common.glsl"
#include "materials.glsl"
in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tColor;
layout(binding = 3) uniform sampler2D tDepth;
layout(binding = 4) uniform sampler3D tFog;
layout(binding = 10) uniform sampler3D tFire;      // r density (smoke), g temperature
uniform vec2 uRange;
uniform vec3 uFireMin;
uniform vec3 uFireSize;
uniform float uFireOn;
uniform float uFireGain;

float henyey(float c) { return hg(c, 0.3); }

void main() {
  vec3 col = texture(tColor, vUV).rgb;
  float z = texture(tDepth, vUV).r;
  vec4 wp = uInvViewProj * vec4(vUV * 2.0 - 1.0, min(z, 0.9999999) * 2.0 - 1.0, 1.0);
  vec3 P = wp.xyz / wp.w;
  vec3 ray = P - camPos.xyz;
  float dist = length(ray);
  vec3 dir = ray / dist;
  if (z >= 1.0) dist = 1e5;
  float viewZ = dist * dot(dir, camFwd.xyz);
  float jit = hash12(gl_FragCoord.xy + fract(TIME * 3.7) * 113.0);

  if (skyHorizon.w > 0.5) {
    // ---- underwater ----
    float wl = ambGround.w;
    float d = min(dist, 220.0);
    float surfT = dir.y > 0.01 ? (wl - camPos.y) / dir.y : 1e5;
    d = min(d, max(surfT, 0.0));
    vec3 sigma = vec3(0.115, 0.038, 0.056);
    vec3 trans = exp(-d * sigma);
    float camDepth = max(wl - camPos.y, 0.0);
    float downness = clamp(0.5 + dir.y * 0.9, 0.0, 1.0);
    vec3 murk = mix(vec3(0.0010, 0.0100, 0.0065), vec3(0.014, 0.125, 0.070), downness * downness) * exp(-camDepth * 0.050);
    murk *= 0.65 + 0.7 * noise3(dir * 5.0 + vec3(0, -TIME * 0.25, TIME * 0.1));
    col = col * trans + murk * (1.0 - trans);
    // light shafts and drifting murk
    float acc = 0.0, glow = 0.0;
    const int N = 40;
    float st = min(d, 70.0) / float(N);
    for (int i = 0; i < N; i++) {
      float t = (float(i) + jit) * st;
      vec3 s = camPos.xyz + dir * t;
      vec2 sq = s.xz + s.y * vec2(-0.28, -0.12) ;
      float a = noise2(sq * 0.22 + vec2(TIME * 0.35, TIME * 0.2));
      float b = noise2(sq * 0.47 - vec2(TIME * 0.27, -TIME * 0.31));
      float shaft = pow(1.0 - abs(a - b), 9.0);
      float depth = max(wl - s.y, 0.0);
      acc += shaft * exp(-depth * 0.085) * exp(-t * 0.05) * st;
      if (counts.w > 0.5) {
        vec3 Lp = phoenixPos.xyz - s;
        float dl = length(Lp);
        float cloud = 0.4 + 1.2 * noise3(s * 0.35 + vec3(0, -TIME * 1.2, 0));
        glow += pointAtten(dl, phoenixPos.w * 0.35, phoenixCol.w * 0.5) * exp(-t * 0.055) * cloud * st;
      }
    }
    col += vec3(0.010, 0.085, 0.055) * acc * 0.11 * moonColor.b * 3.0;
    col += phoenixCol.rgb * vec3(0.9, 0.8, 0.35) * glow * 0.0011;
  } else {
    // ---- volumetric fog from the froxel volume ----
    float far = uRange.y;
    float s = log(clamp(viewZ, uRange.x, far) / uRange.x) / log(far / uRange.x);
    vec2 texel = 1.0 / vec2(textureSize(tFog, 0).xy);
    vec2 j = (vec2(jit, fract(jit * 37.1)) - 0.5) * texel * 0.8;
    float nz = float(textureSize(tFog, 0).z);
    vec4 f = texture(tFog, vec3(vUV + j, s - 0.5 / nz));
    if (viewZ < uRange.x) f = vec4(0, 0, 0, 1);
    col = col * f.a + f.rgb;
    if (z < 1.0 && dist > far && dist < 2500.0) {
      float haze = 1.0 - exp(-(dist - far) * 0.0011 * exp(-max(P.y, 0.0) * 0.006));
      col = mix(col, skyHorizon.rgb * 1.35 + fogColor.rgb * 0.4, haze * 0.85);
    }
  }

  // ---- simulated fire and smoke ----
  if (uFireOn > 0.5) {
    vec3 inv = 1.0 / (dir + vec3(1e-6));
    vec3 t0 = (uFireMin - camPos.xyz) * inv, t1 = (uFireMin + uFireSize - camPos.xyz) * inv;
    vec3 tmin3 = min(t0, t1), tmax3 = max(t0, t1);
    float tn = max(max(tmin3.x, tmin3.y), max(tmin3.z, 0.0));
    float tf = min(min(tmax3.x, tmax3.y), min(tmax3.z, dist));
    if (tf > tn) {
      float voxel = uFireSize.x / float(textureSize(tFire, 0).x);
      float st = max(voxel * 0.85, (tf - tn) / 220.0);
      float T = 1.0;
      vec3 acc = vec3(0.0);
      for (float t = tn + st * jit; t < tf && T > 0.02; t += st) {
        vec3 s = camPos.xyz + dir * t;
        vec3 uvw = (s - uFireMin) / uFireSize;
        vec3 e3 = smoothstep(vec3(0.0), vec3(0.14), uvw) * smoothstep(vec3(0.0), vec3(0.14), 1.0 - uvw);
        vec2 f = textureLod(tFire, uvw, 0.0).rg * (e3.x * e3.y * e3.z);
        if (f.r + f.g < 0.004) continue;
        float smoke = f.r, temp = f.g;
        float ext = smoke * 0.55 / voxel * 0.35;
        vec3 lit = ambSky.rgb * 0.5 + moonColor.rgb * 0.12;
        if (counts.w > 0.5) lit += phoenixCol.rgb * pointAtten(length(phoenixPos.xyz - s), phoenixPos.w, phoenixCol.w) * 0.04;
        vec3 emit = fireRamp(temp * 0.95) * smoothstep(0.06, 0.5, temp) * uFireGain / voxel * 0.30;
        float a = 1.0 - exp(-ext * st);
        acc += T * (lit * 0.16 * a + emit * st);
        T *= 1.0 - a;
      }
      col = col * T + acc;
    }
  }

  // ---- supernova ----
  if (miscA.x > 0.0) {
    vec3 oc = novaInfo.xyz - camPos.xyz;
    float tc = dot(oc, dir);
    float b = length(oc - dir * tc);
    float R = novaInfo.w;
    float power = miscA.x;
    float inside = length(oc) < R ? 1.0 : 0.0;
    if ((tc > 0.0 || inside > 0.5) && R > 0.01) {
      float hit = tc - sqrt(max(R * R - b * b, 0.0));
      float vis = max(inside, smoothstep(-R * 0.05, R * 0.05, dist - hit));
      float ang = atan(dot(cross(oc, dir), camUp.xyz), dot(cross(oc, dir), camRight.xyz));
      float rays = noise2(vec2(ang * 9.0, TIME * 3.0)) * 0.6 + noise2(vec2(ang * 31.0, TIME * 7.0)) * 0.4;
      float core = 1.0 - smoothstep(R * 0.55, R * (0.98 + rays * 0.14), b);
      float surf = fbm3(normalize(camPos.xyz + dir * max(hit, 0.0) - novaInfo.xyz) * 7.0 - TIME * 4.0);
      float shell = exp(-pow((b - R) / (R * 0.06 + 1.0), 2.0));
      vec3 white = vec3(9.0, 8.6, 8.0);
      col = mix(col, white * (0.55 + 0.7 * surf), clamp(max(core, inside) * vis * power, 0.0, 1.0));
      col += vec3(6.0, 3.6, 1.2) * shell * vis * power;
      col += vec3(1.0, 0.72, 0.35) * pow(rays, 3.0) * exp(-max(b - R, 0.0) / (R * 0.9 + 8.0)) * power * 2.4;
    }
    col += vec3(1.0, 0.8, 0.5) * exp(-b / (R * 1.6 + 25.0)) * power * 0.9;
  }
  if (any(isnan(col)) || any(isinf(col))) col = vec3(0.0);
  col = max(col, vec3(0.0));
  outColor = vec4(col, 1.0);
}
