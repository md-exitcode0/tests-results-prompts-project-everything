#include "common.glsl"
#include "skylookup.glsl"
#include "waterfn.glsl"

in vec3 vW;
layout(location = 0) out vec4 outColor;
layout(location = 1) out vec2 outVel;

layout(binding = 0) uniform sampler2D tRefl;
layout(binding = 1) uniform sampler2D tOpaque;
layout(binding = 3) uniform sampler2D tOpaqueDepth;

vec2 rippleGrad(vec2 p, float calm, float dist) {
  // small wind ripples, flattened with distance to avoid sparkle noise
  float amp = mix(0.055, 0.0025, calm);
  vec2 g = vec2(0.0);
  float e = 0.08;
  float t = TIME;
  for (int i = 0; i < 3; i++) {
    float s = i == 0 ? 0.23 : i == 1 ? 0.71 : 1.9;
    float a = (i == 0 ? 2.2 : i == 1 ? 0.75 : 0.24) * amp;
    vec2 off = i == 0 ? vec2(t * 0.16, t * 0.11) : i == 1 ? vec2(-t * 0.37, t * 0.21) : vec2(t * 0.62, -t * 0.55);
    vec2 q = p * s + off;
    float n0 = noise2(q);
    g += vec2(noise2(q + vec2(e, 0)) - n0, noise2(q + vec2(0, e)) - n0) / e * a * s * 2.0
         / (1.0 + dist * s * (i == 2 ? 0.025 : 0.006));
  }
  return g;
}

void main() {
  vec3 P = vW;
  vec3 toCam = camPos.xyz - P;
  float dist = length(toCam);
  vec3 V = toCam / dist;
  float calm = fogColor.w;
  float wl = ambGround.w;
  float e = max(0.25, dist * 0.0025);
  float h0 = waterHeight(P.xz);
  vec2 g = vec2(waterHeight(P.xz + vec2(e, 0)) - h0, waterHeight(P.xz + vec2(0, e)) - h0) / e;
  g += rippleGrad(P.xz, calm, dist);
  vec3 N = normalize(vec3(-g.x, 1.0, -g.y));

  vec2 suv = gl_FragCoord.xy / screenInfo.xy;
  vec4 clipPrev = uPrevViewProj * vec4(P, 1.0);
  vec4 clipCur = uViewProj * vec4(P, 1.0);
  outVel = clipPrev.w > 0.1 ? clamp((clipCur.xy / clipCur.w - clipPrev.xy / clipPrev.w) * 0.5, vec2(-0.2), vec2(0.2)) : vec2(0.0);

  if (camPos.y < wl) {   // seen from below: Snell's window
    vec3 d = -V;
    vec3 Nd = -N;
    float c = abs(dot(d, N));
    float window = smoothstep(0.60, 0.70, c);
    vec3 rd = refract(d, Nd, 1.333);
    vec3 above = skyFull(normalize(vec3(rd.x, abs(rd.y) + 0.05, rd.z))) * 2.2 + moonColor.rgb * 0.35;
    above += moonColor.rgb * pow(max(dot(normalize(rd + vec3(0, 1e-3, 0)), normalize(moonDir.xyz)), 0.0), 40.0) * 7.0;
    vec3 below = vec3(0.001, 0.014, 0.010);
    vec3 col = mix(below, above, window);
    col += vec3(0.05, 0.22, 0.14) * smoothstep(0.08, 0.0, abs(c - 0.65)) * 0.8;
    if (counts.w > 0.5) {
      vec3 Lp = phoenixPos.xyz - P;
      float dl = length(Lp);
      col += phoenixCol.rgb * pointAtten(dl, phoenixPos.w, phoenixCol.w) * 0.035 * (0.4 + 3.0 * pow(max(dot(Lp / dl, d), 0.0), 12.0));
    }
    outColor = vec4(col, 1.0);
    return;
  }

  float NV = clamp(dot(N, V), 0.0, 1.0);
  float F = mix(0.16, 1.0, pow(1.0 - NV, 4.0));
  vec3 R = reflect(-V, N);
  if (R.y < 0.02) R.y = 0.02 + abs(R.y) * 0.3;
  float L = clamp(dist * 0.6, 6.0, 60.0);
  vec3 q = P + R * L;
  q.y = 2.0 * wl - q.y;
  vec4 cq = uViewProj * vec4(q, 1.0);
  vec2 ruv = cq.w > 0.0 ? cq.xy / cq.w * 0.5 + 0.5 : suv;
  ruv = clamp(ruv, vec2(0.002), vec2(0.998));
  vec3 refl = textureLod(tRefl, ruv, 0.0).rgb;

  // what is under the surface
  vec2 duv = clamp(suv + g * 0.03, vec2(0.001), vec2(0.999));
  float zb = textureLod(tOpaqueDepth, duv, 0.0).r;
  vec4 wb = uInvViewProj * vec4(duv * 2.0 - 1.0, zb * 2.0 - 1.0, 1.0);
  vec3 Q = wb.xyz / wb.w;
  float thick = zb >= 1.0 ? 1000.0 : max(length(Q - camPos.xyz) - dist, 0.0);
  if (Q.y > wl + 0.2) { thick = 1000.0; }
  vec3 trans = exp(-thick * vec3(0.75, 0.36, 0.45));
  vec3 murk = vec3(0.0008, 0.0052, 0.0044);
  if (counts.w > 0.5) {
    vec3 Lp = phoenixPos.xyz - P;
    float dl = length(Lp);
    murk += phoenixCol.rgb * pointAtten(dl, phoenixPos.w, phoenixCol.w) * vec3(0.0020, 0.0018, 0.0006);
  }
  vec3 under = mix(murk, textureLod(tOpaque, duv, 0.0).rgb, trans * (zb >= 1.0 ? 0.0 : 1.0));

  // the thing moving beneath the first shot
  if (deepInfo.w > 0.0) {
    vec3 T = refract(-V, N, 0.75);
    vec2 hitXZ = P.xz + T.xz / max(-T.y, 0.15) * 2.4;
    vec2 d = hitXZ - deepInfo.xy;
    float ca = cos(deepInfo.z), sa = sin(deepInfo.z);
    vec2 loc = vec2(d.x * ca + d.y * sa, -d.x * sa + d.y * ca);   // x = along the body, head at +x
    float along = loc.x;
    float bend = sin(along * 0.34 + TIME * 1.1) * 1.25 * smoothstep(1.0, -6.0, along);
    float side = loc.y - bend;
    float width = along > 0.0 ? 1.75 * sqrt(max(0.0, 1.0 - pow(along / 4.2, 2.0))) * (1.0 - 0.25 * smoothstep(1.0, 3.0, along))
                              : mix(1.35, 3.0, smoothstep(-2.0, -12.0, along)) * smoothstep(-42.0, -20.0, along);
    float body = 1.0 - smoothstep(width * 0.72, width * 1.25, abs(side) + (noise2(loc * 3.0) - 0.5) * 0.3);
    if (width <= 0.0) body = 0.0;
    vec2 sq = vec2(along * 1.9, side * 2.6);
    sq.x += 0.5 * mod(floor(sq.y), 2.0);
    sq += (vec2(noise2(loc * 2.3), noise2(loc * 2.3 + 7.0)) - 0.5) * 0.55;
    vec2 f = fract(sq) - 0.5;
    float scale = smoothstep(0.55, 0.05, length(f)) * smoothstep(0.35, 0.75, noise2(loc * 0.9 + 3.0));
    float ridge = exp(-side * side * 6.0) * smoothstep(0.35, 0.65, noise2(vec2(along * 2.2, 1.0))) * smoothstep(1.5, -1.0, along);
    float lightAcross = clamp(0.5 - side / max(width, 0.1) * 0.7, 0.0, 1.0);
    float rim = smoothstep(width * 0.35, width * 0.95, abs(side));
    vec3 bc = vec3(0.0002, 0.0009, 0.0007) + vec3(0.004, 0.030, 0.020) * (rim * lightAcross + scale * 0.35) + vec3(0.004, 0.026, 0.018) * ridge;
    // the water around it glows faintly, so the shape reads as a shadow
    float halo = exp(-pow(max(abs(side) - width, 0.0) * 0.55, 2.0)) * smoothstep(-40.0, -14.0, along) * smoothstep(6.5, 2.0, along);
    under += vec3(0.0018, 0.0150, 0.0125) * halo * (1.0 - body) * deepInfo.w;
    under = mix(under, bc, body * deepInfo.w);
    // two eyes that open as it passes
    for (int s = -1; s <= 1; s += 2) {
      vec2 ep = loc - vec2(2.1, float(s) * 0.82);
      float eye = exp(-dot(ep * vec2(3.0, 6.0), ep * vec2(3.0, 6.0)));
      float slit = 1.0 - exp(-pow(ep.y * 30.0, 2.0)) * 0.85;
      under += vec3(0.10, 0.75, 0.22) * eye * slit * deepInfo.w * 0.9;
      under += vec3(0.004, 0.03, 0.012) * exp(-dot(ep, ep) * 1.4) * deepInfo.w;
    }
    // pressure wave on the surface above the head
    F *= 1.0 - body * 0.25 * deepInfo.w;
  }

  vec3 col = mix(under, refl, F);

  // glints
  vec3 Lm = normalize(moonDir.xyz);
  vec3 H = normalize(V + Lm);
  float spec = pow(max(dot(N, H), 0.0), mix(700.0, 3000.0, calm));
  col += moonColor.rgb * spec * 7.0 * (1.0 - calm) * (1.0 - calm);
  if (counts.w > 0.5) {
    vec3 Lp = phoenixPos.xyz - P;
    float dl = length(Lp);
    Lp /= dl;
    vec3 Hp = normalize(V + Lp);
    float NH = max(dot(N, Hp), 0.0);
    float a2 = 0.0042;
    float dd = NH * NH * (a2 - 1.0) + 1.0;
    float D = a2 / (PI * dd * dd);
    col += phoenixCol.rgb * pointAtten(dl, phoenixPos.w * 1.6, phoenixCol.w * 2.0) * D * 0.040 * (0.2 + 0.8 * pow(1.0 - NV, 2.0));
  }
  for (int i = 0; i < int(counts.x); i++) {
    vec3 Lp = lights[i].posR.xyz - P;
    float d2 = dot(Lp, Lp), r = lights[i].posR.w;
    if (d2 >= r * r) continue;
    float d = sqrt(d2);
    Lp /= d;
    float s = pow(max(dot(N, normalize(V + Lp)), 0.0), 260.0);
    col += lights[i].col.rgb * pointAtten(d, r, lights[i].col.w) * s * 1.6;
  }

  // boiling froth and light welling up from below
  if (miscA.y > 0.0) {
    float d = length(P.xz - boilPos.xz);
    float f = exp(-d * d / (60.0 + 300.0 * miscA.y)) * miscA.y;
    float froth = smoothstep(0.55, 0.85, noise3(vec3(P.xz * 2.6, TIME * 6.0))) + smoothstep(0.7, 0.9, noise3(vec3(P.xz * 7.0, TIME * 9.0)));
    col = mix(col, col + vec3(0.30, 0.22, 0.10) * (0.1 + boilPos.w), froth * f * 0.7);
  }
  if (boilPos.w > 0.0) {
    float d = length(P.xz - underPos.xz);
    float spread = 25.0 + boilPos.w * 90.0;
    float f = exp(-d * d / spread);
    float veins = 0.35 + 1.3 * pow(noise3(vec3(P.xz * 0.45 + g * 3.0, TIME * 1.6)), 3.0);
    col += vec3(1.5, 0.42, 0.03) * f * veins * boilPos.w * (0.25 + NV);
  }

  // ash settling / scum: faint duckweed patches
  float scum = smoothstep(0.62, 0.78, fbm2(P.xz * 0.11 + 3.0)) * (1.0 - calm);
  if (scum > 0.0 && dist < 400.0) {
    float weed = smoothstep(0.35, 0.6, noise2(P.xz * 3.3)) * scum;
    col = mix(col, col * 0.45 + vec3(0.004, 0.016, 0.007) * (1.0 + noise2(P.xz * 13.0)), weed * 0.6);
  }
  outColor = vec4(col, 1.0);
}
