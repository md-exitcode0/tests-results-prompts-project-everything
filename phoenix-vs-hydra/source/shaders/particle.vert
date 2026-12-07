#include "common.glsl"
#include "ptypes.glsl"
struct PT { vec4 posSize; vec4 vel; vec4 color; vec4 params; };
layout(std430, binding = 6) readonly buffer PBuf { PT parts[]; };
layout(binding = 4) uniform sampler3D tFog;
uniform vec2 uRange;
uniform float uMaxCoc;
out vec2 vC;
out vec4 vColor;
out vec4 vParams;
out float vDist;
out float vSize;
out float vAspect;

void main() {
  PT P = parts[gl_InstanceID];
  vec2 c = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.0 - 1.0;
  int type = int(P.params.x + 0.5);
  vec3 pos = P.posSize.xyz;
  float size = P.posSize.w;
  vec3 toCam = camPos.xyz - pos;
  float dist = length(toCam);
  vec3 view = toCam / max(dist, 1e-4);
  float depth = max(dot(-toCam, camFwd.xyz), 0.01);
  float pxWorld = 2.0 * depth * camUp.w / screenInfo.y;   // metres covered by one pixel
  vec4 color = P.color;

  // depth of field per sprite: grow and thin out
  float coc = min(abs(1.0 - moonDir.w / depth) * uMaxCoc, uMaxCoc * 1.8);
  float blur = coc * pxWorld;
  float minSize = pxWorld * 0.9;
  float s0 = max(size, 1e-4);
  float s1 = max(size + blur, minSize);
  float thin = s0 / s1;

  vec3 right = camRight.xyz, up = camUp.xyz;
  float halfLen = s1;
  vec3 axis = P.vel.xyz - view * dot(P.vel.xyz, view);
  float al = length(axis);
  float aspect = 1.0;
  if (al > 1e-4) {
    right = axis / al;
    up = normalize(cross(view, right));
    halfLen = s1 + al * 0.5;
    pos -= P.vel.xyz * 0.5;
    aspect = halfLen / s1;
  } else {
    float a = P.params.y;
    vec3 r = camRight.xyz * cos(a) + camUp.xyz * sin(a);
    vec3 u = -camRight.xyz * sin(a) + camUp.xyz * cos(a);
    right = r; up = u;
  }
  // energy: thin sprites spread by blur or stretched by motion
  float energy = thin * (al > 1e-4 ? pow(s1 / halfLen, 0.35) : thin);
  if (type == P_SMOKE || type == P_STEAM || type == P_FIRE) energy = mix(1.0, energy, 0.35);
  color *= clamp(energy, 0.0, 1.0);

  // lit particles
  if (type == P_SMOKE || type == P_STEAM || type == P_DROP || type == P_FOAM || type == P_ASH || type == P_SLIME || type == P_MOTE) {
    vec3 L = ambSky.rgb * 1.8 + moonColor.rgb * (0.45 + 0.9 * pow(max(dot(-view, normalize(moonDir.xyz)), 0.0), 4.0));
    if (counts.w > 0.5) {
      vec3 Lp = phoenixPos.xyz - pos;
      float d = length(Lp);
      L += phoenixCol.rgb * pointAtten(d, phoenixPos.w, phoenixCol.w) * (0.16 + 0.5 * pow(max(dot(-view, Lp / d), 0.0), 3.0));
    }
    for (int i = 0; i < int(counts.x); i++) {
      vec3 Lp = lights[i].posR.xyz - pos;
      float d2 = dot(Lp, Lp), r = lights[i].posR.w;
      if (d2 >= r * r) continue;
      L += lights[i].col.rgb * pointAtten(sqrt(d2), r, max(lights[i].col.w, 1.0)) * 0.12;
    }
    if (moon2Color.w > 0.0) L += vec3(0.2, 0.25, 0.55) * moon2Color.w;
    if (miscA.x > 0.0) L += vec3(2.0, 1.7, 1.2) * miscA.x * exp(-length(pos - novaInfo.xyz) / (novaInfo.w * 1.5 + 40.0));
    color.rgb *= L;
  }

  vec3 wp = pos + right * c.x * halfLen + up * c.y * s1;
  gl_Position = uViewProj * vec4(wp, 1.0);

  // fog between the camera and the sprite
  if (skyHorizon.w > 0.5) {
    color.rgb *= exp(-dist * vec3(0.10, 0.035, 0.05));
  } else if (depth > uRange.x) {
    vec4 cc = uViewProj * vec4(P.posSize.xyz, 1.0);
    vec2 uv = clamp(cc.xy / max(cc.w, 1e-4) * 0.5 + 0.5, vec2(0.0), vec2(1.0));
    float s = log(clamp(depth, uRange.x, uRange.y) / uRange.x) / log(uRange.y / uRange.x);
    vec4 f = textureLod(tFog, vec3(uv, s), 0.0);
    color.rgb = color.rgb * f.a + f.rgb * color.a;
  }
  // avoid huge sprites filling the screen right at the lens
  color *= smoothstep(0.3, 1.6, depth);
  vC = c;
  vColor = color;
  vParams = P.params;
  vDist = dist;
  vSize = size;
  vAspect = aspect;
}
