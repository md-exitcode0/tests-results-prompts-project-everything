#include "common.glsl"
in vec2 vUV;
layout(location = 0) out vec4 outColor;
layout(binding = 0) uniform sampler2D tColor;   // rgb hdr, a distance
layout(binding = 1) uniform sampler2D tBloom;

uniform float uExposure, uSaturation, uContrast, uBloom, uFlash, uFade, uWhite, uImpact, uChroma, uVignette, uZoom, uGrain;
uniform vec3 uLift, uGain;
uniform vec2 uImpactCenter;
uniform int uFlares;
uniform vec4 uFlarePos[6];   // screen uv, intensity, distance
uniform vec4 uFlareCol[6];   // rgb, size

vec3 aces(vec3 x) {
  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

vec3 sampleScene(vec2 uv) { return textureLod(tColor, uv, 0.0).rgb; }

void main() {
  float aspect = screenInfo.x / screenInfo.y;
  vec2 uv = vUV;
  vec2 fromC = uv - 0.5;
  vec3 col;
  float ca = uChroma * (1.0 + uImpact * 6.0);
  vec2 off = fromC * dot(fromC, fromC) * ca * 8.0;
  if (uZoom > 0.001) {
    vec3 acc = vec3(0.0);
    float jit = hash12(gl_FragCoord.xy + TIME * 61.0);
    for (int i = 0; i < 16; i++) {
      float t = (float(i) + jit) / 16.0;
      vec2 u = uv - (uv - uImpactCenter) * uZoom * t;
      acc += vec3(sampleScene(u + off).r, sampleScene(u).g, sampleScene(u - off).b);
    }
    col = acc / 16.0;
  } else {
    col = vec3(sampleScene(uv + off).r, sampleScene(uv).g, sampleScene(uv - off).b);
  }
  vec3 bloom = textureLod(tBloom, uv, 0.0).rgb;
  col += bloom * 0.085 * uBloom;

  // lens flare, occlusion tested against the depth stored in alpha
  for (int i = 0; i < uFlares; i++) {
    vec2 sp = uFlarePos[i].xy;
    float inten = uFlarePos[i].z, fd = uFlarePos[i].w;
    float vis = 0.0;
    for (int k = 0; k < 12; k++) {
      float a = float(k) * 2.39996, rr = sqrt((float(k) + 0.5) / 12.0) * 0.028 * uFlareCol[i].w;
      vec2 p = sp + vec2(cos(a) / aspect, sin(a)) * rr;
      if (p.x < 0.0 || p.x > 1.0 || p.y < 0.0 || p.y > 1.0) { vis += 0.4; continue; }
      vis += textureLod(tColor, p, 0.0).a > fd * 0.9 ? 1.0 : 0.0;
    }
    vis /= 12.0;
    float edge = 1.0 - smoothstep(0.5, 0.85, max(abs(sp.x - 0.5), abs(sp.y - 0.5)));
    float I = inten * vis * edge;
    if (I <= 0.001) continue;
    vec3 fc = uFlareCol[i].rgb;
    vec2 d = (uv - sp) * vec2(aspect, 1.0);
    float r = length(d);
    float ang = atan(d.y, d.x);
    // glare, starburst, anamorphic streak
    col += fc * I * 0.055 / (1.0 + r * r * 260.0);
    float star = pow(abs(sin(ang * 4.0 + 0.4)), 60.0) * 0.5 + pow(abs(sin(ang * 11.0 + noise2(vec2(ang * 3.0, 1.0)))), 24.0) * 0.18;
    col += fc * I * star * exp(-r * 7.5) * 0.16;
    col += mix(fc, vec3(0.35, 0.55, 1.0), smoothstep(0.1, 0.9, abs(d.x))) * I * exp(-abs(d.y) * 190.0) * exp(-abs(d.x) * 2.6) * 0.20;
    // halo ring and ghosts along the axis through the centre
    float ring = exp(-pow((r - 0.26 * uFlareCol[i].w) * 55.0, 2.0));
    col += vec3(0.5 + 0.5 * sin(r * 90.0), 0.5 + 0.5 * sin(r * 90.0 + 2.1), 0.5 + 0.5 * sin(r * 90.0 + 4.2)) * fc * ring * I * 0.018;
    vec2 axis = vec2(0.5) - sp;
    float gp[5] = float[](0.55, 0.9, 1.3, 1.75, 2.15);
    float gs[5] = float[](0.025, 0.055, 0.018, 0.09, 0.04);
    for (int g = 0; g < 5; g++) {
      vec2 c = sp + axis * gp[g];
      vec2 q = (uv - c) * vec2(aspect, 1.0);
      float hexr = max(abs(q.x) * 0.866 + abs(q.y) * 0.5, abs(q.y));
      float disc = smoothstep(gs[g], gs[g] * 0.75, hexr);
      float rim = smoothstep(gs[g] * 0.55, gs[g] * 0.95, hexr);
      vec3 gc = mix(fc, vec3(0.25, 0.7, 0.8), float(g) / 5.0);
      col += gc * disc * (0.25 + rim) * I * 0.012;
    }
  }

  col *= uExposure;
  col = aces(col);
  col = pow(col, vec3(1.0 / 2.2));
  // grade
  float l = dot(col, vec3(0.2126, 0.7152, 0.0722));
  col = mix(vec3(l), col, uSaturation);
  col = (col - 0.45) * uContrast + 0.45;
  col = col * uGain + uLift * (1.0 - col);
  float vig = 1.0 - uVignette * smoothstep(0.32, 1.05, length(fromC * vec2(1.15, 1.0)) * 1.25);
  col *= vig;

  if (uImpact > 0.001) {
    // impact frame: hard two-tone with streaks flying out of the hit
    vec2 d = (vUV - uImpactCenter) * vec2(aspect, 1.0);
    float ang = atan(d.y, d.x), r = length(d);
    float lum = dot(col, vec3(0.3, 0.6, 0.1));
    float hot = lum + 0.55 * exp(-r * 5.5);
    vec3 ink = mix(vec3(0.040, 0.018, 0.075), vec3(0.88, 0.34, 0.06), smoothstep(0.26, 0.40, hot));
    ink = mix(ink, vec3(1.0, 0.95, 0.84), smoothstep(0.62, 0.80, hot));
    float n = noise2(vec2(ang * 74.0, floor(TIME * 30.0)));
    float lines = smoothstep(0.74, 0.86, n) * smoothstep(0.20, 0.80, r + 0.25 * noise2(vec2(ang * 19.0, 3.0)));
    ink = mix(ink, hot > 0.5 ? vec3(0.05, 0.02, 0.07) : vec3(1.0, 0.90, 0.72), lines);
    col = mix(col, ink, clamp(uImpact * 0.92, 0.0, 1.0));
  }
  col = mix(col, vec3(1.0, 0.985, 0.96), clamp(uFlash, 0.0, 1.0));
  col = mix(col, vec3(1.0), clamp(uWhite, 0.0, 1.0));
  col *= 1.0 - clamp(uFade, 0.0, 1.0);

  // grain (luminance weighted) and dither
  float n = hash12(gl_FragCoord.xy + fract(TIME * 13.1) * 517.0) + hash12(gl_FragCoord.xy * 1.37 + fract(TIME * 7.7) * 211.0) - 1.0;
  float lum = dot(col, vec3(0.333));
  col += n * (0.007 * (1.0 - lum) * uGrain * (1.0 - clamp(uFade + uWhite, 0.0, 1.0)) + 0.8 / 255.0 * (1.0 - clamp(uWhite, 0.0, 1.0)));
  outColor = vec4(clamp(col, 0.0, 1.0), 1.0);
}
