#include "common.glsl"
#include "ptypes.glsl"
in vec2 vC;
in vec4 vColor;
in vec4 vParams;
in float vDist;
in float vSize;
in float vAspect;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tSceneDepth;   // alpha = distance

void main() {
  int type = int(vParams.x + 0.5);
  float seed = vParams.z, age = vParams.w;
  vec2 c = vC;
  float r = length(c);
  float m = 0.0;
  vec3 col = vColor.rgb;
  float a = vColor.a;
  // distance along a stretched capsule
  float along = max(abs(c.x) * vAspect - (vAspect - 1.0), 0.0);
  float cap = length(vec2(along, c.y));

  if (type == P_GLOW) {
    m = exp(-r * r * 4.5) - 0.011;
  } else if (type == P_EMBER) {
    if (vAspect > 1.15) {
      float head = clamp(c.x * 0.5 + 0.5, 0.0, 1.0);
      float taper = mix(0.14, 0.52, pow(head, 0.8)) * (1.0 - smoothstep(0.84, 1.0, abs(c.x)));
      float core = exp(-pow(c.y / max(taper, 0.03), 2.0) * 6.5) * smoothstep(1.0, 0.05, abs(c.x));
      m = core * mix(0.08, 1.0, head * head);
      col *= mix(vec3(1.0, 0.18, 0.02), vec3(1.15, 0.72, 0.22), head * head);
    } else {
      m = exp(-cap * cap * 5.5) - 0.004;
    }
  } else if (type == P_SPARK) {
    float head = clamp(c.x * 0.5 + 0.5, 0.0, 1.0);
    float taper = mix(0.11, 0.42, pow(head, 0.75)) * (1.0 - smoothstep(0.82, 1.0, abs(c.x)));
    float core = exp(-pow(c.y / max(taper, 0.025), 2.0) * 7.5) * smoothstep(1.0, 0.05, abs(c.x));
    float tip = exp(-dot(c - vec2(0.76, 0.0), c - vec2(0.76, 0.0)) * 34.0);
    m = (core * 0.85 + tip * 0.70) * mix(0.05, 1.0, head * head);
    col = mix(col * vec3(1.0, 0.22, 0.03), col * vec3(1.15, 0.92, 0.62), clamp(core * head, 0.0, 1.0));
  } else if (type == P_SMOKE || type == P_STEAM) {
    vec2 q = c * 1.7 + seed * 31.0;
    float n = fbm2(q + fbm2(q * 1.4 + age * 1.3) * 1.2);
    m = smoothstep(1.0, 0.15, r + (n - 0.5) * 1.6) * smoothstep(1.0, 0.72, r);
    float curl = fbm2(c * 4.2 + seed * 7.0 + vec2(n * 2.4, -age * 1.8));
    m *= (0.30 + 1.9 * smoothstep(0.30, 0.74, curl)) * (0.55 + 0.7 * n);
    // fake volume: brighter on the side facing the moon
    col *= 0.75 + 0.5 * clamp(0.5 + (c.y * 0.55 - c.x * 0.35), 0.0, 1.0);
  } else if (type == P_FIRE) {
    vec2 q = c * 2.0 + seed * 17.0;
    q.y -= age * 2.6;
    float n = fbm2(q + vec2(fbm2(q * 1.9), fbm2(q * 1.9 + 5.0)) * 1.4);
    float body = smoothstep(1.0, 0.0, r + (n - 0.5) * 2.0) * smoothstep(1.0, 0.75, r);
    m = body * smoothstep(0.30, 0.75, n + (1.0 - r) * 0.35 - age * 0.25);
    col *= 0.45 + 1.7 * m * (1.0 - r * 0.5);
  } else if (type == P_DROP) {
    float thin = length(vec2(along, c.y * (vAspect > 1.15 ? 1.75 : 1.0)));
    float rim = smoothstep(0.15, 0.80, thin);
    m = smoothstep(1.0, 0.45, thin) * (0.45 + 0.55 * rim);
    m *= vAspect > 1.01 ? mix(0.20, 1.0, c.x * 0.5 + 0.5) : 1.0;
    col *= 0.75 + 2.2 * exp(-dot(c - vec2(0.35, 0.25), c - vec2(0.35, 0.25)) * 16.0);
  } else if (type == P_FOAM) {
    float n = noise2(c * 4.5 + seed * 51.0);
    m = smoothstep(1.0, 0.3, r + (n - 0.5)) * smoothstep(0.25, 0.7, noise2(c * 9.0 + seed * 7.0 + age * 3.0) + 0.2);
  } else if (type == P_BUBBLE) {
    float ring = exp(-pow((r - 0.80) * 9.0, 2.0));
    float hl = exp(-dot(c - vec2(-0.34, 0.42), c - vec2(-0.34, 0.42)) * 30.0);
    m = (ring * (0.55 + 0.45 * c.y) + hl * 1.6 + 0.10) * step(r, 1.0);
  } else if (type == P_ASH) {
    float ang = atan(c.y, c.x);
    float edge = 0.55 + 0.4 * noise2(vec2(ang * 2.2 + seed * 40.0, seed * 9.0));
    m = smoothstep(edge, edge - 0.22, length(c * vec2(1.0, 1.35)));
    col *= 0.7 + 0.6 * noise2(c * 4.0 + seed * 3.0);
  } else if (type == P_FIREFLY) {
    m = exp(-r * r * 55.0) * 1.0 + exp(-r * r * 7.0) * 0.10 - 0.001;
    float wing = exp(-pow((abs(c.x) - 0.17) * 12.0, 2.0) - pow((c.y - 0.06) * 18.0, 2.0));
    m += wing * 0.10 * (0.5 + 0.5 * sin(TIME * 90.0));
    m *= smoothstep(1.0, 0.45, r);
  } else if (type == P_VENOM) {
    float n = noise2(c * 3.0 + seed * 11.0 + vec2(0, -TIME * 5.0));
    // a drop of luminous liquid: heavy round head, thinning tail, one hard highlight
    float X = c.x * vAspect, hx = vAspect - 1.0;
    float d;
    if (X > hx) d = length(vec2(X - hx, c.y));
    else {
      float w = mix(0.08, 1.0, pow(clamp((X + vAspect) / max(hx + vAspect, 0.01), 0.0, 1.0), 1.8));
      d = abs(c.y + (n - 0.5) * 0.35) / max(w, 0.04);
    }
    m = smoothstep(1.0, 0.62, d + (n - 0.5) * 0.45);
    vec2 hl = vec2(X - hx - 0.18, c.y - 0.32);
    col *= 0.10 + 0.70 * max(0.0, 1.0 - d * d) * (0.35 + 1.3 * n) + 3.2 * exp(-dot(hl, hl) * 18.0);
  } else if (type == P_BOLT) {
    m = exp(-c.y * c.y * 38.0) * smoothstep(1.0, 0.9, abs(c.x)) + exp(-cap * cap * 3.0) * 0.16;
  } else if (type == P_SLIME) {
    float thick = 0.35 + 0.65 * smoothstep(0.55, 1.0, abs(c.x));
    m = smoothstep(thick, thick * 0.4, abs(c.y)) * smoothstep(1.0, 0.92, abs(c.x));
    col *= 0.6 + 2.2 * exp(-pow((c.y / thick - 0.45) * 4.0, 2.0));
  } else if (type == P_MOTE) {
    m = exp(-r * r * 5.0) - 0.007;
  } else if (type == P_RING) {
    float n = noise2(vec2(atan(c.y, c.x) * 8.0, seed * 13.0));
    m = exp(-pow((r - 0.86) * 13.0, 2.0)) * (0.5 + n) + exp(-pow((r - 0.80) * 4.0, 2.0)) * 0.18;
    m *= step(r, 1.0);
  }
  m = max(m, 0.0);
  if (m <= 0.0005) discard;
  float scene = texelFetch(tSceneDepth, ivec2(gl_FragCoord.xy), 0).a;
  float soft = clamp((scene - vDist) / (vSize * 0.9 + 0.08) + 0.15, 0.0, 1.0);
  m *= soft;
  outColor = vec4(col * m, clamp(a * m, 0.0, 1.0));
}
