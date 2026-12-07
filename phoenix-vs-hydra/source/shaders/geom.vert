#include "common.glsl"
#include "materials.glsl"

layout(location = 0) in vec3 aP;
layout(location = 1) in vec3 aN;
layout(location = 2) in vec2 aUV;
layout(location = 3) in vec4 aD;

struct Inst { mat4 model; mat4 prev; vec4 p0; vec4 p1; };
layout(std430, binding = 2) readonly buffer InstBuf { Inst inst[]; };
layout(std430, binding = 3) readonly buffer VisBuf { uint vis[]; };

uniform int uBase;
uniform mat4 uPassViewProj;
uniform float uClip;   // 1: discard what lies below the water (reflection pass)

out VS {
  vec3 wpos;
  vec3 nrm;
  vec2 uv;
  vec4 d;
  vec3 lpos;
  vec3 obj;
  flat vec4 p0;
  flat vec4 p1;
  vec4 curClip;
  vec4 prevClip;
} o;

void main() {
  Inst I = inst[vis[uBase + gl_InstanceID]];
  int mat = int(I.p0.x + 0.5);
  vec3 p = aP;
  vec3 n = aN;
  float t = TIME;

  if (mat == M_FEATHER) {
    float v = aUV.y, seed = I.p0.z;
    float side = p.x * 2.0;  // -1..1
    float w = featherWidth(v, seed);
    p.x = side * 0.5 * w;
    float curl = I.p0.y;
    float ruffle = sin(t * 11.0 + seed * 40.0 + v * 6.0) * 0.022 + sin(t * 23.0 + seed * 91.0 + v * 11.0) * 0.009;
    p.y = curl * v * v + ruffle * v + abs(side) * w * 0.035 - side * side * 0.02;
    p.x += sin(t * 7.0 + seed * 17.0 + v * 4.0) * 0.012 * v;
    n = normalize(vec3(-side * 0.18, 1.0, -(2.0 * curl * v)));
  } else if (mat == M_CRITTER && aD.y > 0.0) {
    // flapping wing: rotate about the body axis, more at the tip
    float a = sin(t * I.p0.z + I.p0.y) * 1.05 * (0.4 + 0.6 * aD.y);
    float x = abs(p.x), s = sign(p.x);
    float lag = sin(t * I.p0.z + I.p0.y - aD.y * 1.3) * 0.5;
    a = mix(a, lag, aD.y * 0.6);
    p.x = s * x * cos(a);
    p.y += x * sin(a);
  } else if (mat == M_FISH) {
    p.x += sin(t * 14.0 + I.p0.y + p.z * 5.0) * 0.16 * aD.y;
  } else if (mat == M_DEER && aD.y > 0.0) {
    // galloping legs: pivot at the hip height stored in aD.w
    float legPhase = I.p0.y + (aD.y > 3.5 ? 1.9 : aD.y > 2.5 ? 1.5 : aD.y > 1.5 ? 0.45 : 0.0);
    float a = sin(legPhase) * 0.75;
    float dy = p.y - aD.w;
    float knee = max(0.0, -dy - aD.w * 0.45);
    float k = max(0.0, cos(legPhase)) * 1.1;
    p.z += -dy * sin(a) - knee * sin(k) * 0.9;
    p.y = aD.w + dy * cos(a) + knee * (1.0 - cos(k));
  } else if (mat == M_MEMBRANE) {
    p += n * (noise3(aP * 2.2 + vec3(0, t * 2.4, 0)) - 0.5) * 0.28;
  } else if (mat == M_FLESH && I.p0.y > 0.0) {
    float b = noise3(aP * 1.7 + vec3(t * 3.1, t * 1.7, -t * 2.2));
    p += n * smoothstep(0.35, 1.0, b) * I.p0.y;
  }

  vec3 s = vec3(length(I.model[0].xyz), length(I.model[1].xyz), length(I.model[2].xyz));
  vec4 wp = I.model * vec4(p, 1.0);
  vec4 pwp = I.prev * vec4(p, 1.0);

  if (mat == M_LEAF) {
    float sway = sin(t * 1.3 + wp.x * 0.21 + wp.z * 0.17) * 0.35 + sin(t * 3.1 + wp.x * 0.7) * 0.08;
    wp.x += sway * aD.y; wp.z += sway * 0.6 * aD.y;
    pwp.xz += vec2(sway, sway * 0.6) * aD.y;
    for (int i = 0; i < int(counts.y); i++) {   // wing gusts and shockwaves shake the foliage
      vec4 g = gustData[i * 2];
      vec3 d = wp.xyz - g.xyz;
      float f = exp(-dot(d, d) / (g.w * g.w)) * gustData[i * 2 + 1].x * aD.y;
      wp.xyz += normalize(d + vec3(0.001)) * f * 2.5 * (0.7 + 0.3 * sin(t * 17.0 + wp.x));
    }
  }

  // venom eating the face of a king: soften, sag and hollow out
  if (mat == M_STONE && I.p0.y > 0.0) {
    vec3 d = wp.xyz - meltInfo.xyz;
    float f = 1.0 - smoothstep(meltInfo.w * 0.25, meltInfo.w, length(d * vec3(1.0, 0.8, 1.0)));
    if (f > 0.0) {
      float drip = noise3(vec3(wp.x * 0.55, wp.y * 0.12, wp.z * 0.55));
      float m = min(I.p0.y, 1.0) * f;
      wp.xyz -= normalize(mat3(I.model) * n) * m * meltInfo.w * 0.22 * (0.4 + drip);
      wp.y -= m * m * meltInfo.w * (0.25 + 1.1 * smoothstep(0.45, 0.8, drip));
    }
  }

  o.wpos = wp.xyz;
  o.nrm = normalize(mat3(I.model) * (n / max(s * s, vec3(1e-8))));
  o.uv = aUV;
  o.d = aD;
  o.lpos = aP * s;
  o.obj = aP;
  o.p0 = I.p0;
  o.p1 = I.p1;
  gl_Position = uPassViewProj * wp;
  o.curClip = gl_Position;
  o.prevClip = uPrevViewProj * pwp;
  gl_ClipDistance[0] = uClip > 0.5 ? (wp.y - ambGround.w + 0.05) : 1.0;
}
