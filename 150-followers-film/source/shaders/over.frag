layout(binding = 0) uniform sampler2DArray uFaces;
layout(binding = 1) uniform sampler2D uText;  // r fill, g outline, b soft halo
layout(binding = 3) uniform sampler2D uDepth;  // the mountain, so lanterns can stand behind it
uniform float uZ;        // distance along the view; 0: never hidden
uniform float uBlur;     // out of focus, 0..1
uniform float uHaze;     // night air between us and the thing
uniform float uBehind;   // 1: the campfire burns in front of it
uniform vec4 uFlame;     // the fire on screen: centre, half size
uniform int uKind;
uniform float uAlpha, uLayer, uBright, uGold, uLantern, uOutline, uGlow, uFire, uSoft;
uniform vec3 uColor;
uniform vec4 uDisc;  // disc: centre x, y, radius, ring width.  pill: centre, half size.  line: ends
in vec2 vPx;
in vec2 vUV;
out vec4 oColor;

vec4 over(vec4 top, vec4 bottom) { return top + bottom * (1.0 - top.a); }  // premultiplied
float cover(float sd) { return clamp(0.5 - sd, 0.0, 1.0); }
float box(vec2 p, vec2 half_, float r) {
  vec2 q = abs(p) - half_ + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

float distanceAt(vec2 uv) {
  const float zn = 0.8, zf = 5000.0;
  float z = texture(uDepth, uv).r * 2.0 - 1.0;
  return 2.0 * zn * zf / (zf + zn - z * (zf - zn));
}
// how much of this pixel is not covered by snow, rock, figures or flame
float seen() {
  float v = 1.0;
  if (uZ > 0.0) {
    vec2 uv = gl_FragCoord.xy / vec2(1920.0, 1080.0);
    vec2 e = vec2(0.7 / 1920.0, 0.7 / 1080.0) * (1.0 + uBlur * 5.0);
    float sum = 0.0;
    for (int i = 0; i < 4; i++) sum += smoothstep(-0.50, 0.20, distanceAt(uv + e * vec2(i < 2 ? -1.0 : 1.0, i % 2 == 0 ? -1.0 : 1.0)) - uZ);
    v = sum * 0.25;
  }
  if (uBehind > 0.0) {
    vec2 q = (vPx - uFlame.xy) / max(uFlame.zw, vec2(1.0));
    v *= 1.0 - 0.82 * uBehind * (1.0 - smoothstep(0.35, 1.15, length(q)));
  }
  return v;
}

void main() {
  if (uKind == 0) {  // a face behind the glass of a lantern
    vec2 d = vPx - uDisc.xy;
    float r = length(d), R = uDisc.z, ring = uDisc.w;
    float inner = R - ring;
    float soft = 1.0 + uBlur * R * 0.11;  // width of an edge in pixels
    float inFace = clamp((inner - r) / soft + 0.5, 0.0, 1.0);
    float inDisc = clamp((R - r) / soft + 0.5, 0.0, 1.0);
    float lod = max(log2(512.0 / max(2.0 * inner, 1.0)) - 0.3, 0.0) + uBlur * 3.4;

    vec3 face;
    if (uSoft > 0.5) {  // a picture that only exists very small: set it smaller, afloat in warm light
      float pr = inner * 0.74;
      face = textureLod(uFaces, vec3(d / (2.0 * pr) + 0.5, uLayer), lod + 0.3).rgb;
      vec3 glass = mix(vec3(1.0, 0.78, 0.44), vec3(0.36, 0.17, 0.07), smoothstep(pr * 0.9, inner, r));
      face = mix(face, glass, smoothstep(pr * 0.84, pr * 1.04, r));
    } else {
      face = textureLod(uFaces, vec3(d / (2.0 * inner) + 0.5, uLayer), lod).rgb;  // never stretched
    }
    face *= uBright;
    float rim = smoothstep(0.70, 1.0, r / inner);
    face += vec3(0.52, 0.27, 0.06) * rim * rim * uGlow * uLantern;  // lit from inside, breathing with the music
    float below = clamp(d.y / R * 0.5 + 0.5, 0.0, 1.0);
    face = mix(face, face * vec3(1.18, 0.98, 0.80) + vec3(0.09, 0.03, 0.0), below * below * uFire);  // firelight

    // glass: a bright crescent high on the left, a faint answer low on the right
    float ang = atan(-d.y, d.x);
    float arc1 = smoothstep(0.85, 0.15, abs(ang - 2.25));
    float arc2 = smoothstep(0.55, 0.10, abs(ang + 0.75));
    float gloss = arc1 * exp(-pow((r - inner * 0.90) / (inner * 0.028), 2.0)) * 0.62 + arc2 * exp(-pow((r - inner * 0.92) / (inner * 0.020), 2.0)) * 0.30;
    face += vec3(1.0, 0.96, 0.90) * gloss * uLantern * (1.0 - uBlur * 0.7);

    float sheen = 0.72 + 0.42 * clamp(-d.y / R * 0.5 + 0.5, 0.0, 1.0) + 0.30 * pow(max(cos(ang * 2.0 - 0.9), 0.0), 8.0);
    vec3 col = mix(uColor * sheen, face, inFace);
    col = mix(col, col * 0.30, clamp(1.0 - abs(r - inner) / 1.5, 0.0, 1.0));
    vec4 c = vec4(col, 1.0) * inDisc;
    if (uGold > 0.5) {  // second, thinner ring of gold with beads
      float R2 = R + ring * 1.45;
      float a = cover((abs(r - R2) - ring * 0.28) / soft);
      c = over(c, vec4(uColor * a, a));
      float k = floor(ang / 6.2831853 * 28.0 + 0.5) / 28.0 * 6.2831853;
      float bead = cover((length(d - R2 * vec2(cos(k), -sin(k))) - ring * 0.52) / soft);
      c = over(vec4(mix(uColor, vec3(1.0), 0.45) * bead, bead), c);
    }
    if (uLantern > 0.5) {  // the metalwork: cap, hanging loop, base and finial
      float top = -R - ring * 0.9;
      float cap = min(box(d - vec2(0.0, top), vec2(R * 0.27, R * 0.052), R * 0.035), box(d - vec2(0.0, top - R * 0.080), vec2(R * 0.15, R * 0.040), R * 0.030));
      float loop = abs(length(d - vec2(0.0, top - R * 0.17)) - R * 0.085) - R * 0.017;
      float bot = R + ring * 0.9;
      float foot = min(box(d - vec2(0.0, bot), vec2(R * 0.22, R * 0.045), R * 0.030), length(d - vec2(0.0, bot + R * 0.085)) - R * 0.038);
      float m = cover(min(min(cap, loop), foot) / soft);
      float lit = 0.45 + 0.55 * clamp(0.5 - d.x / (R * 0.5), 0.0, 1.0);
      c = over(vec4(mix(uColor * 0.30, uColor * 1.05, lit) * m, m), c);
    }
    float halo = exp(-max(r - R, 0.0) / (R * 0.085 + 2.0)) * (0.30 + 0.26 * uGlow) * (1.0 - inDisc);
    c = over(c, vec4(uColor * halo, halo * 0.55));
    c.rgb = mix(c.rgb, vec3(0.10, 0.145, 0.26) * c.a, uHaze);
    oColor = c * uAlpha * seen();
  } else if (uKind == 2) {  // soft darkening behind things that must be read
    vec2 q = vUV * 2.0 - 1.0;
    float a = (1.0 - smoothstep(0.15, 1.0, length(q))) * uAlpha;
    oColor = vec4(vec3(0.006, 0.010, 0.030) * a, a);
  } else if (uKind == 3) {  // a name tag: dark plate, warm edge
    vec2 p = vPx - uDisc.xy;
    float sd = box(p, uDisc.zw, uDisc.w * 0.62);
    float shadow = (1.0 - smoothstep(-2.0, uDisc.w * 1.0, sd)) * 0.66;
    vec4 c = vec4(0.0, 0.0, 0.0, shadow);
    float plate = cover(sd) * 0.90;
    c = over(vec4(mix(vec3(0.055, 0.060, 0.125), vec3(0.022, 0.026, 0.062), vUV.y) * plate, plate), c);
    float edge = cover(abs(sd + 1.6) - max(1.3, uDisc.w * 0.030)) * uGold;
    c = over(vec4(uColor * edge, edge), c);
    if (uLantern > 0.5) {  // uBright: bead radius, uGlow: spacing, uFire: gap to the plate
      float rr = uDisc.w + uFire, half_ = max(uDisc.z - uDisc.w, 0.0);
      float cx = clamp(p.x, -half_, half_);
      float sdR = length(vec2(p.x - cx, p.y)) - rr;
      float line_ = cover(abs(sdR) - uBright * 0.55);
      c = over(c, vec4(uColor * line_, line_));
      float around = 4.0 * half_ + 6.2831853 * rr;
      float s;
      if (abs(p.x) <= half_) s = p.y < 0.0 ? p.x + half_ : 2.0 * half_ + 3.14159265 * rr + (half_ - p.x);
      else if (p.x > 0.0) s = 2.0 * half_ + (atan(p.y, p.x - half_) + 1.5707963) * rr;
      else s = 4.0 * half_ + 3.14159265 * rr + mod(atan(p.y, p.x + half_) - 1.5707963, 6.2831853) * rr;
      float step_ = around / floor(around / uGlow + 0.5);
      float sb = mod(floor(s / step_ + 0.5) * step_, around);
      vec2 b;
      if (sb < 2.0 * half_) b = vec2(sb - half_, -rr);
      else if (sb < 2.0 * half_ + 3.14159265 * rr) { float a = (sb - 2.0 * half_) / rr - 1.5707963; b = vec2(half_ + rr * cos(a), rr * sin(a)); }
      else if (sb < 4.0 * half_ + 3.14159265 * rr) b = vec2(half_ - (sb - 2.0 * half_ - 3.14159265 * rr), rr);
      else { float a = (sb - 4.0 * half_ - 3.14159265 * rr) / rr + 1.5707963; b = vec2(-half_ + rr * cos(a), rr * sin(a)); }
      float bead = cover(length(p - b) - uBright);
      c = over(vec4(mix(uColor, vec3(1.0), 0.45) * bead, bead), c);
    }
    oColor = c * uAlpha;
  } else if (uKind == 5) {  // a flake or a puff of blown snow, in front of things
    float q = length(vUV * 2.0 - 1.0);
    float a = (1.0 - smoothstep(0.15, 1.0, q)) * uAlpha * seen();
    oColor = vec4(uColor * a, a);
  } else if (uKind == 4) {  // a thread, bright toward its upper end
    vec2 a = uDisc.xy, b = uDisc.zw, ab = b - a;
    float h = clamp(dot(vPx - a, ab) / max(dot(ab, ab), 1e-3), 0.0, 1.0);
    float dist = length(vPx - a - ab * h);
    float core = clamp(uBright * 0.5 - dist + 0.5, 0.0, 1.0);
    float glow = exp(-dist / (uBright * 1.8)) * 0.30 * uGlow;  // threads shine, ropes do not
    oColor = vec4(uColor * (core + glow), core * 0.85) * uAlpha * seen();
  } else {
    vec3 t = texture(uText, vUV, -0.45).rgb;
    float halo = t.b * 0.78 * uOutline;
    vec4 c = vec4(vec3(0.004, 0.006, 0.022) * halo, halo);
    float o = t.g * 0.94 * uOutline;
    c = over(vec4(vec3(0.030, 0.026, 0.070) * o, o), c);
    vec3 fill = uColor == vec3(1.0) ? uColor : mix(uColor, uColor * vec3(1.0, 0.91, 0.78), smoothstep(0.42, 0.74, vUV.y));
    c = over(vec4(fill * t.r, t.r), c);
    oColor = c * uAlpha;
  }
}
