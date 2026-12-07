// shared frame constants and noise
#define PI 3.14159265358979
#define TAU 6.28318530717959

layout(std140, binding = 0) uniform Frame {
  mat4 uViewProj;
  mat4 uInvViewProj;
  mat4 uPrevViewProj;
  mat4 uShadowMat;
  vec4 camPos;       // xyz, time
  vec4 camRight;     // xyz, tan(fovx/2)
  vec4 camUp;        // xyz, tan(fovy/2)
  vec4 camFwd;       // xyz, aperture
  vec4 moonDir;      // xyz, focus distance
  vec4 moonColor;    // rgb, aurora
  vec4 moon2Dir;     // xyz, clouds
  vec4 moon2Color;   // rgb, lightning
  vec4 skyZenith;    // rgb, ash
  vec4 skyHorizon;   // rgb, underwater
  vec4 ambSky;       // rgb, water on
  vec4 ambGround;    // rgb, water level
  vec4 fogParams;    // density, falloff, anisotropy, base
  vec4 fogColor;     // rgb, calm
  vec4 phoenixPos;   // xyz, radius
  vec4 phoenixCol;   // rgb, soft size
  vec4 lightningDir; // xyz, stars
  vec4 screenInfo;   // width, height, near, far
  vec4 counts;       // lights, gusts, shocks, phoenix on
  vec4 meltInfo;     // xyz, radius
  vec4 novaInfo;     // xyz, radius
  vec4 miscA;        // nova power, boil, gold sky, moon2 on
  vec4 boilPos;      // xyz, under-light strength
  vec4 underPos;     // xyz, 0
  vec4 deepInfo;     // x, z, heading, strength
};

#define TIME camPos.w

struct LightD { vec4 posR; vec4 col; };
layout(std430, binding = 1) readonly buffer LightBuf { LightD lights[]; };
layout(std430, binding = 4) readonly buffer GustBuf { vec4 gustData[]; };   // pairs: pos/radius, amount
layout(std430, binding = 5) readonly buffer ShockBuf { vec4 shockData[]; };

float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float hash13(vec3 p3) { p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
vec3 hash33(vec3 p3) { p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yxz + 33.33); return fract((p3.xxy + p3.yxx) * p3.zyx); }
vec2 hash22(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }

float noise2(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y);
}
float noise3(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash13(i), hash13(i + vec3(1, 0, 0)), f.x), mix(hash13(i + vec3(0, 1, 0)), hash13(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(hash13(i + vec3(0, 0, 1)), hash13(i + vec3(1, 0, 1)), f.x), mix(hash13(i + vec3(0, 1, 1)), hash13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fbm2(vec2 p) {
  float a = 0.5, s = 0.0;
  for (int i = 0; i < 5; i++) { s += a * noise2(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
  return s;
}
float fbm3(vec3 p) {
  float a = 0.5, s = 0.0;
  for (int i = 0; i < 4; i++) { s += a * noise3(p); p = p * 2.03 + vec3(11.7, 3.1, 7.9); a *= 0.5; }
  return s;
}
// voronoi: returns (F1 distance, F2-F1 edge distance, cell hash); also the vector to the nearest site
vec3 voronoi3(vec3 p, out vec3 toSite) {
  vec3 ip = floor(p), fp = fract(p);
  float f1 = 9.0, f2 = 9.0, id = 0.0;
  toSite = vec3(0);
  for (int z = -1; z <= 1; z++)
    for (int y = -1; y <= 1; y++)
      for (int x = -1; x <= 1; x++) {
        vec3 g = vec3(x, y, z);
        vec3 o = hash33(ip + g);
        vec3 r = g + o - fp;
        float d = dot(r, r);
        if (d < f1) { f2 = f1; f1 = d; id = o.x; toSite = r; }
        else if (d < f2) f2 = d;
      }
  return vec3(sqrt(f1), sqrt(f2) - sqrt(f1), id);
}

float hg(float c, float g) { float g2 = g * g; return (1.0 - g2) / (4.0 * PI * pow(1.0 + g2 - 2.0 * g * c, 1.5)); }

float pointAtten(float d, float radius, float soft) {
  float w = clamp(1.0 - pow(d / radius, 4.0), 0.0, 1.0);
  return w * w / (1.0 + (d * d) / (soft * soft * 6.0));
}

// water height from analytic shock rings
float shockHeight(vec2 xz) {
  float h = 0.0;
  for (int i = 0; i < int(counts.z); i++) {
    vec4 s = shockData[i];
    float d = length(xz - s.xy) - s.z;
    float w = 1.5 + s.z * 0.025;
    h += s.w * exp(-d * d / (w * w)) + s.w * 0.35 * sin(d * 1.3) * exp(-max(-d, 0.0) / (w * 4.0)) * step(d, 0.0);
  }
  return h;
}
