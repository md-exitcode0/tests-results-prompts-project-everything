#include "hydra.h"

// ------------------------------------------------------------------ sculpting
static float snoutLen(int k) { return k == H_GHARIAL ? 8.4f : k == H_ARMORED ? 5.7f : k == H_BLIND ? 5.6f : 6.2f; }
static float snoutWidth(int k, float z) {
  float u = sat((z - 2.0f) / (snoutLen(k) - 2.0f));
  if (k == H_GHARIAL) return lerpf(0.98f, 0.34f, smooth(0.0f, 0.35f, u));
  return lerpf(1.12f, 0.58f, u);
}

static float upperSdf(vec3 p, int k) {
  vec3 q{std::fabs(p.x), p.y, p.z};
  float L = snoutLen(k);
  float d = sdEllipsoid(p - vec3(0, 0.12f, 1.35f), {1.52f, 1.22f, 1.85f});
  vec3 e{p.x * 0.86f, p.y, p.z};
  float r0 = k == H_GHARIAL ? 0.82f : 1.08f, r1 = k == H_GHARIAL ? 0.30f : 0.54f;
  float snout = sdCone(e, {0, 0.16f, 2.3f}, {0, -0.02f, L}, r0, r1);
  if (k == H_GHARIAL) snout = smin(snout, sdEllipsoid(p - vec3(0, 0.10f, L), {0.52f, 0.50f, 0.62f}), 0.25f);
  d = smin(d, snout, 0.75f);
  d = smin(d, sdCone(q, {1.28f, 0.62f, 1.55f}, {0.66f, 0.88f, 3.15f}, 0.42f, 0.24f), 0.22f);        // brow
  d = smin(d, sdEllipsoid(q - vec3(1.12f, -0.18f, 1.15f), {0.62f, 0.74f, 1.15f}), 0.35f);              // cheek
  d = smin(d, sdCone(q, {1.0f, -0.28f, 2.3f}, {snoutWidth(k, L - 0.5f), -0.30f, L - 0.4f}, 0.22f, 0.14f), 0.15f);  // lip
  d = smin(d, sdEllipsoid(q - vec3(0.30f, 0.34f, L - 0.18f), {0.24f, 0.20f, 0.34f}), 0.12f);
  d = smax(d, -sdSphere(q - vec3(0.36f, 0.48f, L + 0.02f), 0.13f), 0.05f);                            // nostril
  {  // knuckled ridge down the middle
    float z = clampf(p.z, 0.8f, L - 0.6f);
    float y = lerpf(1.28f, 0.50f, sat((z - 0.8f) / (L - 1.4f)));
    float bump = 0.07f * std::sin(z * 7.5f);
    d = smin(d, length(vec3(p.x, p.y - y, p.z - z)) - 0.16f - bump, 0.14f);
  }
  d = smax(d, -sdEllipsoid(q - vec3(1.30f, 0.26f, 2.42f), {0.46f, 0.36f, 0.56f}), 0.10f);              // socket
  if (k == H_ARMORED) {
    for (int i = 0; i < 6; i++) {
      float z = 0.1f + i * 0.80f;
      vec3 c = p - vec3(0, 1.28f - i * 0.115f, z);
      c = xform(rotX(-0.22f), c);
      d = smin(d, sdBox(c, {std::max(0.45f, 1.25f - i * 0.16f), 0.17f, 0.42f}, 0.13f), 0.04f);
    }
    for (int i = 0; i < 3; i++) d = smin(d, sdEllipsoid(q - vec3(1.45f - 0.12f * i, -0.15f, 0.7f + i * 0.75f), {0.22f, 0.62f, 0.46f}), 0.05f);
    d = std::min(d, sdCone(p, {0, 0.5f, L - 0.7f}, {0, 1.35f, L - 0.2f}, 0.30f, 0.02f));
  }
  if (k == H_BLIND) d = smin(d, sdEllipsoid(q - vec3(0.85f, 0.7f, 2.2f), {0.7f, 0.45f, 0.9f}), 0.4f);
  d += fbm(p * 2.1f, 3) * 0.075f;
  // the underside of the upper jaw: cut flat, vaulted palate
  float cut = -(p.y - (-0.42f));
  float zone = smooth(0.5f, 1.4f, p.z);
  d = smax(d, lerpf(-10.0f, cut, zone > 0.5f ? 1.0f : 0.0f), 0.07f);
  float palate = sdCone(e, {0, -0.72f, 1.6f}, {0, -0.62f, L - 0.8f}, 0.72f * (k == H_GHARIAL ? 0.6f : 1.0f), 0.24f);
  d = smax(d, -palate, 0.06f);
  if (k == H_SCARRED) d = std::max(d, -sdCone(p, {1.75f, 1.3f, 2.0f}, {0.35f, 0.0f, 4.6f}, 0.16f, 0.10f));
  return d;
}

static float jawSdf(vec3 p, int k) {
  vec3 q{std::fabs(p.x), p.y, p.z};
  float L = snoutLen(k) - 0.35f;
  float w = k == H_GHARIAL ? 0.55f : 1.0f;
  vec3 e{p.x * 0.74f, p.y, p.z};
  float d = sdCone(e, {0, -0.92f, 0.75f}, {0, -0.84f, L}, 0.80f * w, 0.34f * w);
  d = smin(d, sdCone(q, {1.06f * w, -0.66f, 0.75f}, {snoutWidth(k, L - 0.3f) * 0.80f, -0.70f, L - 0.3f}, 0.40f, 0.20f), 0.35f);
  d = smin(d, sdEllipsoid(p - vec3(0, -0.88f, 0.9f), {1.25f, 0.75f, 1.0f}), 0.45f);
  for (int i = 0; i < 4; i++) {
    float z = 1.8f + i * (L - 2.4f) / 4.0f;
    d = smin(d, sdCone(p, {0, -1.35f + 0.07f * i, z}, {0, -1.85f + 0.13f * i, z - 0.5f}, 0.20f, 0.015f), 0.12f);  // chin spines
  }
  d += fbm(p * 2.3f + vec3(3), 3) * 0.065f;
  d = smax(d, p.y + 0.50f, 0.07f);
  float floorCut = sdCone(e, {0, -0.30f, 1.5f}, {0, -0.40f, L - 0.8f}, 0.62f * w, 0.20f * w);
  d = smax(d, -floorCut, 0.06f);
  if (k == H_SCARRED) d = std::max(d, -sdSphere(p - vec3(0.95f, -0.55f, 3.9f), 0.55f));
  return d;
}

static vec4 headMasks(vec3 p, vec3 n, int k, bool upper) {
  float L = snoutLen(k);
  float mouth = 0;
  if (upper) mouth = smooth(-0.15f, -0.75f, n.y) * smooth(0.12f, -0.12f, p.y + 0.30f) * smooth(0.7f, 1.4f, p.z) * smooth(snoutWidth(k, p.z) + 0.02f, snoutWidth(k, p.z) - 0.2f, std::fabs(p.x));
  else mouth = smooth(0.15f, 0.7f, n.y) * smooth(-0.85f, -0.68f, p.y) * smooth(0.7f, 1.4f, p.z) * smooth(L - 0.35f, L - 0.8f, p.z) *
               smooth(snoutWidth(k, p.z) - 0.08f, snoutWidth(k, p.z) - 0.3f, std::fabs(p.x));
  float scar = 0;
  if (k == H_SCARRED && upper) {
    auto line = [&](vec3 a, vec3 b, float w) { return smooth(w, w * 0.35f, sdCone(p, a, b, 0, 0)); };
    scar = line({1.75f, 1.3f, 2.0f}, {0.35f, 0.0f, 4.6f}, 0.42f);
    scar = std::max(scar, line({1.8f, 0.8f, 1.2f}, {1.0f, -0.35f, 3.4f}, 0.30f));
    scar = std::max(scar, line({-0.9f, 1.4f, 1.0f}, {-0.2f, 0.9f, 4.0f}, 0.24f));
  }
  if (k == H_SCARRED && !upper) scar = smooth(0.9f, 0.3f, length(p - vec3(0.95f, -0.55f, 3.9f)) - 0.4f);
  return {-1, scar, mouth, 0};
}

// teeth baked into one mesh per jaw
static Mesh teethMesh(int k, bool upper) {
  Mesh m;
  Rng g(uint32_t(k * 2 + (upper ? 1 : 0) + 101));
  float L = snoutLen(k) - (upper ? 0.0f : 0.35f);
  float step = k == H_GHARIAL ? 0.27f : 0.36f;
  auto tooth = [&](vec3 base, vec3 dir, float len, float rad) {
    vec3 d = normalize(dir);
    std::vector<vec3> pts;
    for (int i = 0; i <= 5; i++) {
      float u = i / 5.0f;
      pts.push_back(base + d * (len * u) + vec3(0, 0, -1) * (len * 0.30f * u * u));
    }
    Mesh t;
    buildTube(t, pts, [&](float u) { return rad * std::pow(1 - u, 0.85f) + 0.004f; }, 6, {0, 0, 1}, false, true);
    for (auto& v : t.v) v.uv = {v.uv.x, sat(length(v.p - base) / len)};
    m.append(t);
  };
  int idx = 0;
  for (float z = 2.0f + (upper ? 0.0f : step * 0.5f); z < L - 0.35f; z += step, idx++) {
    for (int s = -1; s <= 1; s += 2) {
      if (k == H_SCARRED && s > 0 && z > 3.5f && z < 4.3f) continue;  // knocked out
      float w = snoutWidth(k, z) * (upper ? 0.90f : 0.74f);
      float len = g.f(0.22f, 0.46f);
      if (idx % 5 == 1) len = g.f(0.55f, 0.75f);
      if (k == H_GHARIAL) len = g.f(0.35f, 0.62f);
      vec3 base(s * w, upper ? -0.36f : -0.56f, z + g.f(-0.05f, 0.05f));
      vec3 dir(s * (k == H_GHARIAL ? 0.35f : 0.08f), upper ? -1.0f : 1.0f, g.f(-0.12f, 0.05f));
      tooth(base, dir, len, 0.055f + len * 0.11f);
    }
  }
  // fangs
  for (int s = -1; s <= 1; s += 2) {
    float z = L - 0.55f;
    tooth({s * snoutWidth(k, z) * 0.62f, upper ? -0.30f : -0.60f, z}, {s * 0.12f, upper ? -1.0f : 1.0f, 0.1f}, upper ? 1.35f : 0.95f, 0.17f);
    tooth({s * snoutWidth(k, z - 1.1f) * 0.88f, upper ? -0.32f : -0.58f, z - 1.1f}, {s * 0.2f, upper ? -1.0f : 1.0f, 0.0f}, upper ? 0.9f : 0.7f, 0.13f);
  }
  return m;
}

static float bodySdf(vec3 p) {
  float d = sdEllipsoid(p - vec3(0, -3.0f, 0), {21, 15, 17});
  d = smin(d, sdEllipsoid(p - vec3(-14, -4, 4), {13, 11, 12}), 5.0f);
  d = smin(d, sdEllipsoid(p - vec3(15, -5, 2), {12, 11, 11}), 5.0f);
  d = smin(d, sdEllipsoid(p - vec3(0, 6, -6), {12, 12, 10}), 5.0f);
  d = smin(d, sdEllipsoid(p - vec3(1, -2, 13), {12, 10, 9}), 4.0f);
  d = smin(d, sdEllipsoid(p - vec3(-4, -6, -18), {11, 9, 12}), 5.0f);
  d = smin(d, sdCone(p, {4, -6, -22}, {20, -7, -40}, 7.0f, 2.0f), 4.0f);   // tail
  // heavy muscle folds
  float folds = std::sin(p.x * 0.62f + 2.5f * vnoise(p * 0.12f)) * std::sin(p.z * 0.55f + 2.0f * vnoise(p * 0.1f + vec3(7)));
  d += folds * 0.55f + fbm(p * 0.22f, 4) * 2.1f + fbm(p * 0.9f, 2) * 0.28f;
  return d;
}

float Hydra::bodySdfScaled(vec3 p) const { return bodySdf(p); }
vec3 Hydra::surfacePoint(vec3 dir) const {
  vec3 o(0, -3, 0);
  dir = normalize(dir);
  float lo = 0, hi = 60;
  for (float r = 40; r > 2; r -= 0.5f)
    if (bodySdf(o + dir * r) < 0) { lo = r; hi = r + 0.5f; break; }
  for (int i = 0; i < 12; i++) {
    float mid = (lo + hi) * 0.5f;
    if (bodySdf(o + dir * mid) < 0) lo = mid;
    else hi = mid;
  }
  return o + dir * lo;
}

void Hydra::build(Assets* a) {
  as = a;
  SdfOpts o;
  for (int k = 0; k < H_KINDS; k++) {
    for (int lod = 0; lod < 2; lod++) {
      o.voxel = lod ? 0.19f : 0.075f;
      o.aoDist = 0.8f;
      std::string ks = std::to_string(k) + "_" + std::to_string(lod);
      float L = snoutLen(k);
      o.data = [k](vec3 p, vec3 n) { return headMasks(p, n, k, true); };
      skull[k][lod].upload(cachedMesh("hy_skull_v3_" + ks, [&] { return surfaceNets([k](vec3 p) { return upperSdf(p, k); }, {-2.2f, -1.2f, -0.8f}, {2.2f, 2.2f, L + 0.9f}, o); }));
      o.data = [k](vec3 p, vec3 n) { return headMasks(p, n, k, false); };
      jawM[k][lod].upload(cachedMesh("hy_jaw_v3_" + ks, [&] { return surfaceNets([k](vec3 p) { return jawSdf(p, k); }, {-2.0f, -2.2f, -0.4f}, {2.0f, -0.2f, L + 0.4f}, o); }));
    }
    teethUp[k].upload(teethMesh(k, true));
    teethLo[k].upload(teethMesh(k, false));
  }
  eye.upload(makeSphere(1.0f, 16, 20));
  {  // forked tongue
    Mesh m;
    std::vector<vec3> pts = {{0, -0.62f, 1.2f}, {0, -0.55f, 2.6f}, {0, -0.62f, 3.9f}, {0, -0.66f, 4.7f}};
    buildTube(m, pts, [](float u) { return 0.34f - 0.20f * u; }, 10, {0, 1, 0}, true, false);
    for (int s = -1; s <= 1; s += 2) buildTube(m, {{0, -0.66f, 4.7f}, {s * 0.20f, -0.60f, 5.4f}, {s * 0.46f, -0.50f, 6.0f}}, [](float u) { return 0.13f * (1 - u) + 0.005f; }, 7);
    for (auto& v : m.v) v.p.y = -0.62f + (v.p.y + 0.62f) * 0.55f;
    tongue.upload(m);
  }
  {  // great curled horns
    Mesh m;
    for (int s = -1; s <= 1; s += 2) {
      std::vector<vec3> pts;
      for (int i = 0; i <= 22; i++) {
        float u = i / 22.0f;
        pts.push_back(bezier({s * 0.75f, 0.85f, 1.55f}, {s * 2.0f, 2.5f, 0.9f}, {s * 2.9f, 2.0f, -1.9f}, {s * 1.85f, 3.3f, -3.0f}, u));
      }
      Mesh h;
      buildTube(h, pts, [](float u) { return (0.50f * std::pow(1 - u, 0.7f) + 0.015f) * (1.0f + 0.07f * std::sin(u * 70.0f) * (1 - u)); }, 12, {0, 1, 0}, false, true);
      for (auto& v : h.v) v.uv.y = sat(v.uv.y / 6.5f);
      m.append(h);
      for (int j = 0; j < 3; j++) {
        Mesh sp;
        vec3 b(s * (1.15f - j * 0.05f), 0.55f - j * 0.28f, 0.5f - j * 0.15f);
        buildTube(sp, {b, b + vec3(s * 0.75f, 0.28f, -0.65f), b + vec3(s * 1.05f, 0.40f, -1.45f)}, [](float u) { return 0.20f * (1 - u) + 0.01f; }, 8);
        for (auto& v : sp.v) v.uv.y = sat(v.uv.y / 1.8f);
        m.append(sp);
      }
    }
    hornPair.upload(m);
  }
  {
    Mesh m;
    buildTube(m, {{0, 0, 0}, {0, 0.55f, 0.15f}, {0, 1.1f, -0.05f}}, [](float u) { return 0.27f * (1 - u) + 0.008f; }, 9, {0, 0, 1});
    for (auto& v : m.v) v.uv.y = sat(v.uv.y / 1.2f);
    noseHorn.upload(m);
  }
  {  // the crown grown into the skull
    SdfOpts c;
    c.voxel = 0.055f;
    crown.upload(cachedMesh("hy_crown_v2", [&] {
      return surfaceNets(
          [](vec3 p) {
            float rr = std::sqrt(p.x * p.x + p.z * p.z);
            float band = std::max(std::fabs(rr - 1.18f) - 0.11f, std::fabs(p.y - 0.20f) - 0.30f);
            band = std::min(band, sdTorusY(p - vec3(0, -0.08f, 0), 1.20f, 0.09f));
            band = std::min(band, sdTorusY(p - vec3(0, 0.50f, 0), 1.20f, 0.08f));
            float d = band;
            for (int i = 0; i < 9; i++) {
              float a = TAU * i / 9 + 0.35f;
              vec3 dir(std::sin(a), 0, std::cos(a));
              float h = (i == 3 || i == 4) ? 0.55f : (i % 2 ? 1.05f : 1.55f);
              vec3 b = dir * 1.18f + vec3(0, 0.45f, 0);
              d = std::min(d, sdCone(p, b, b + vec3(0, h, 0) + dir * 0.25f, 0.21f, 0.02f));
              d = std::min(d, sdSphere(p - (b + vec3(0, h * 0.45f, 0) + dir * 0.1f), 0.13f));
              d = std::min(d, sdSphere(p - (dir * 1.31f + vec3(0, 0.2f, 0)), 0.15f));
            }
            d += fbm(p * 4.0f, 3) * 0.035f;
            return d;
          },
          {-1.9f, -0.35f, -1.9f}, {1.9f, 2.3f, 1.9f}, c);
    }));
    jewel.upload(makeSphere(0.12f, 8, 10));
  }
  {  // frill: a ragged fan on bony spokes
    Mesh m;
    const int spokes = 11, steps = 8;
    auto pt = [&](float s, float u) {
      float a = lerpf(-2.35f, 2.35f, s);
      float R = (3.9f - 1.1f * std::pow(std::fabs(s - 0.5f) * 2, 2.0f)) * (1.0f - 0.13f * u * std::pow(std::fabs(std::sin(s * (spokes - 1) * PI)), 0.7f));
      float r = lerpf(1.0f, R, u);
      return vec3(std::sin(a) * r, std::cos(a) * r * 0.86f, 0.85f - 1.55f * u + 0.25f * std::sin(s * (spokes - 1) * TAU) * u);
    };
    const int ns = (spokes - 1) * 6;
    for (int j = 0; j <= steps; j++)
      for (int i = 0; i <= ns; i++) m.add(pt(float(i) / ns, float(j) / steps), {0, 0, 1}, {float(i) / ns, float(j) / steps});
    for (int j = 0; j < steps; j++)
      for (int i = 0; i < ns; i++) {
        uint32_t a0 = j * (ns + 1) + i;
        m.quad(a0, a0 + 1, a0 + ns + 2, a0 + ns + 1);
      }
    m.computeNormals();
    for (int k = 0; k < spokes; k++) {
      float s = float(k) / (spokes - 1);
      std::vector<vec3> pts;
      for (int i = 0; i <= 7; i++) pts.push_back(pt(s, i / 7.0f) + vec3(0, 0, 0.04f));
      pts.push_back(pts.back() + normalize(pts.back() - pts[6]) * 0.55f);
      buildTube(m, pts, [](float u) { return 0.13f * (1 - u) + 0.012f; }, 6);
    }
    frill.upload(m);
  }
  {
    Mesh m;
    buildTube(m, {{0, 0, 0}, {0.05f, -0.55f, 0.18f}, {0.0f, -1.2f, 0.12f}, {-0.1f, -1.75f, -0.15f}}, [](float u) { return 0.11f * (1 - u) + 0.012f; }, 7, {0, 0, 1});
    barbel.upload(m);
  }
  {
    Mesh m;
    buildTube(m, {{0, -0.1f, 0}, {0, 0.5f, -0.12f}, {0, 0.95f, -0.45f}, {0, 1.2f, -0.9f}}, [](float u) { return 0.24f * (1 - u) + 0.006f; }, 7, {0, 0, 1});
    for (auto& v : m.v) v.uv.y = sat(v.uv.y / 1.7f);
    for (auto& v : m.v) v.p.x *= 0.45f;
    spine.upload(m);
  }
  barnacle.upload(makeLathe({{0.52f, -0.15f}, {0.46f, 0.10f}, {0.30f, 0.34f}, {0.20f, 0.42f}, {0.13f, 0.34f}, {0.02f, 0.24f}}, 9));
  spearShaft.upload(makeCylinder(0.20f, 0.17f, 7.0f, 7, true));
  {
    Mesh m = makeLathe({{0.18f, 0}, {0.52f, 0.7f}, {0.30f, 1.5f}, {0.005f, 2.6f}}, 6);
    for (auto& v : m.v) v.p.z *= 0.35f;
    m.computeNormals();
    spearTip.upload(m);
  }
  link.upload(makeTorus(0.52f, 0.15f, 14, 7));
  {
    Mesh m;
    buildTube(m, {{0, -0.5f, 0}, {0, 1.2f, -0.2f}, {0, 2.4f, -0.8f}, {0, 3.2f, -1.7f}}, [](float u) { return 0.75f * std::pow(1 - u, 0.9f) + 0.02f; }, 9, {0, 0, 1});
    for (auto& v : m.v) v.uv.y = sat(v.uv.y / 4.2f);
    spike.upload(m);
  }
  {  // torn cross-section of a neck
    Mesh m;
    const int R = 10, S = 36;
    for (int j = 0; j <= R; j++)
      for (int i = 0; i <= S; i++) {
        float r = float(j) / R, a = TAU * i / S;
        vec3 p(std::cos(a) * r, 0, std::sin(a) * r);
        float h = fbm(vec3(p.x * 2.6f, 0.4f, p.z * 2.6f), 4) * 0.42f * (1 - r * 0.2f) + (r > 0.85f ? hash1(i % S) * 0.3f : 0.0f);
        if (r < 0.22f) h += (0.22f - r) * 1.2f;
        m.add({p.x, h, p.z}, {0, 1, 0}, {0.5f + p.x * 0.5f, 0.5f + p.z * 0.5f}, {1, smooth(0.5f, 1.0f, r), 0, 0});
      }
    for (int j = 0; j < R; j++)
      for (int i = 0; i < S; i++) {
        uint32_t a0 = j * (S + 1) + i;
        m.quad(a0, a0 + 1, a0 + S + 2, a0 + S + 1);
      }
    m.computeNormals();
    for (auto& v : m.v)
      if (v.n.y < 0) v.n = -v.n;
    stumpCap.upload(m);
  }
  sac.upload(makeSphere(1.0f, 40, 56));

  // body mound
  {
    SdfOpts b;
    b.voxel = 0.42f;
    b.aoDist = 3.0f;
    body.upload(cachedMesh("hy_body_v3", [&] { return surfaceNets(bodySdf, {-34, -19, -46}, {32, 24, 26}, b); }));
  }
  Rng g(808);
  for (int c = 0; c < 80; c++) {  // barnacles grow in colonies
    vec3 d(g.f(-1, 1), g.f(0.0f, 1.0f), g.f(-1, 1));
    vec3 center = surfacePoint(d);
    int n = 4 + g.i(16);
    for (int i = 0; i < n; i++) {
      vec3 p = surfacePoint(normalize(center - vec3(0, -3, 0)) + g.ball() * 0.09f);
      float e = 0.3f;
      vec3 nr = normalize(vec3(bodySdf(p + vec3(e, 0, 0)) - bodySdf(p - vec3(e, 0, 0)), bodySdf(p + vec3(0, e, 0)) - bodySdf(p - vec3(0, e, 0)),
                               bodySdf(p + vec3(0, 0, e)) - bodySdf(p - vec3(0, 0, e))));
      barnacles.push_back({p, nr, g.f(0.25f, 0.85f), g.f(0, TAU)});
    }
  }
  for (int i = 0; i < 18; i++) {
    vec3 d(g.f(-0.9f, 0.9f), g.f(0.25f, 0.9f), g.f(-0.5f, 0.95f));
    vec3 p = surfacePoint(d);
    spears.push_back({p, normalize(normalize(p - vec3(0, -3, 0)) + g.ball() * 0.65f + vec3(0, 0.35f, 0)), g.f(0.7f, 1.25f), float(i)});
  }
  for (int i = 0; i < 15; i++) {  // spikes down the spine
    float u = i / 14.0f;
    vec3 p = surfacePoint({std::sin(u * 3.0f) * 0.12f, 1.0f - u * 0.7f, 0.25f - u * 1.5f});
    spikes.push_back({p, normalize(vec3(0, 1, -0.35f - u * 0.6f)), 1.35f - std::fabs(u - 0.35f) * 1.2f, g.f(-0.2f, 0.2f)});
  }
  // chains draped over its back, ends trailing into the water
  for (int c = 0; c < 4; c++) {
    std::vector<vec3> path;
    float z = 0.55f - c * 0.42f;
    for (int i = 0; i <= 90; i++) {
      float u = i / 90.0f;
      float a = lerpf(-1.75f, 1.75f, u);
      vec3 d(std::sin(a), std::cos(a), z + 0.35f * std::sin(u * 2.6f + c * 2));
      vec3 p = surfacePoint(d);
      path.push_back(p + normalize(p - vec3(0, -3, 0)) * 0.42f);
    }
    chains.push_back(path);
  }
  reset();
}

int Hydra::addHead(int kind, float size, vec3 root, vec3 home, float seed) {
  Head h;
  h.kind = kind;
  h.size = size;
  h.root = root;
  h.rootDir = normalize(vec3(home.x - root.x, 0, home.z - root.z) * 0.35f + vec3(0, 1, 0));
  h.home = home;
  h.pos = home;
  h.look = home + vec3(0, 0, 30);
  h.seed = seed;
  Rng g(uint32_t(seed * 1000) + 5);
  h.delay = g.f(0.12f, 0.75f);
  h.rate = g.f(0.7f, 1.35f);
  h.fwd = {0, 0, 1};
  h.target = home;
  h.length = length(home - root) * 1.12f;
  heads.push_back(h);
  return int(heads.size()) - 1;
}

void Hydra::reset() {
  heads.clear();
  fallen.clear();
  prevHead.clear();
  bodyScale = 1;
  rise = 1;
  agitation = 0;
  bodyPos = {0, 0, -34};
  visible = true;
  showBody = true;
  // index = kind for the first seven
  addHead(H_CROWNED, 1.62f, {0, 4, -30}, {0, 40, -16}, 0.13f);
  addHead(H_HORNED, 1.34f, {-9, 3, -27}, {-19, 30, -8}, 0.71f);
  addHead(H_SCARRED, 1.30f, {9, 3, -26}, {18, 29, -6}, 0.29f);
  addHead(H_BLIND, 1.20f, {-14, 0, -29}, {-32, 19, -4}, 0.53f);
  addHead(H_ARMORED, 1.38f, {15, 0, -28}, {31, 21, -5}, 0.87f);
  addHead(H_FRILLED, 1.18f, {-5, 3, -23}, {-11, 17, 0}, 0.41f);
  addHead(H_GHARIAL, 1.18f, {6, 1, -22}, {11, 12, 4}, 0.95f);
}

int Hydra::alive() const {
  int n = 0;
  for (const Head& h : heads)
    if (h.cut >= 1 && !h.hidden) n++;
  return n;
}

void Hydra::roar(int i, float t, float dur, float gain, FX& fx) {
  if (i < 0 || i >= int(heads.size())) return;
  Head& h = heads[i];
  h.roarStart = t;
  h.roarDur = dur;
  h.roarGain = gain;
  fx.sound("roar", h.pos, gain, h.size * (0.8f + h.seed * 0.5f) + dur * 10.0f);
}

mat4 Hydra::headMatrix(const Head& h) const {
  vec3 f = normalize(h.fwd);
  vec3 x = cross(vec3(0, 1, 0), f);
  if (length(x) < 1e-3f) x = {1, 0, 0};
  x = normalize(x);
  vec3 y = cross(f, x);
  float s = h.size * h.headScale * (h.grow < 1 ? lerpf(0.30f, 1.0f, easeOut(h.grow)) : 1.0f);
  return basis(x, y, f, h.pos) * rotZ(h.roll) * rotX(-h.jaw * 0.14f) * scale(s) * translate({0, 0, -0.7f});
}

void Hydra::update(float dt, float t, FX& fx, vec3 enemy) {
  time = t;
  if (dt <= 0) return;
  for (size_t i = 0; i < heads.size(); i++) {
    Head& h = heads[i];
    if (h.hidden) continue;
    float s = h.seed;
    if (h.born > -999 && h.grow < 1) h.grow = sat((t - h.born) / h.growDur);
    if (h.parent >= 0 && h.parent < int(heads.size())) h.root = stumpEnd(h.parent);

    // gaze: every head notices at its own pace, and sometimes looks away
    vec3 gaze = enemy;
    float wander = vnoise(vec3(t * 0.28f * h.rate + s * 31, s * 7, 0));
    if (wander > 0.42f) gaze = h.pos + vec3(std::sin(s * 40 + t) * 30, std::sin(t * 0.7f + s * 9) * 12, 25);
    h.look = lerp(h.look, gaze, 1 - std::exp(-dt / h.delay));

    // where it wants to be
    float amp = (1.0f + agitation * 1.6f) * h.size;
    vec3 sway = noise3(t * 0.42f * h.rate * (1 + agitation) + s * 17, uint32_t(i) + 3) * 3.6f * amp +
                noise3(t * 1.15f * h.rate * (1 + agitation) + s * 29, uint32_t(i) + 61) * 1.1f * amp;
    vec3 toward = normalize(h.look - h.home) * (3.0f + 2.0f * agitation);
    vec3 want = h.home + sway + toward * 0.9f;
    if (h.ctrl > 0) want = lerp(want, h.target, std::min(1.0f, h.ctrl));
    bool beheaded = h.cut < 1;
    if (beheaded) {
      float age = t - h.cutTime;
      float thrash = std::exp(-age * 0.55f);
      want = h.home + noise3(t * 4.2f + s * 11, uint32_t(i) + 9) * (13.0f * thrash + 1.2f) + vec3(0, -4.0f * (1 - thrash), 0);
    }
    float w = h.speed > 0 && h.ctrl > 0.5f ? h.speed : (beheaded ? 5.5f : 3.4f * h.rate);
    h.vel += ((want - h.pos) * (w * w) - h.vel * (1.55f * w)) * dt;
    h.pos += h.vel * dt;

    // facing
    vec3 face = h.look - h.pos;
    vec3 aimed = h.aim - h.pos;
    vec3 dir = normalize(face);
    if (h.aimW > 0) dir = normalize(lerp(dir, normalize(aimed), std::min(1.0f, h.aimW)));
    // a neck cannot turn all the way round
    vec3 fromRoot = normalize(vec3(h.pos.x - h.root.x, 0, h.pos.z - h.root.z) + vec3(0, 0, 0.6f));
    if (h.aimW < 0.5f && !h.freeRoot && dot(dir, fromRoot) < -0.2f) dir = normalize(dir + fromRoot * 1.1f);
    float turn = h.aimW > 0.5f ? 14.0f : 4.5f * h.rate;
    h.fwd = normalize(lerp(h.fwd, dir, 1 - std::exp(-turn * dt)));
    h.roll = std::sin(t * 0.7f * h.rate + s * 20) * 0.12f + (h.jaw > 0.5f ? std::sin(t * 31 + s * 5) * 0.025f : 0.0f);

    // jaw
    float jawT = 0.06f + std::max(0.0f, vnoise(vec3(t * 0.9f + s * 50, 1, 0))) * 0.22f;
    float rt = t - h.roarStart;
    if (rt >= 0 && rt < h.roarDur) jawT = std::min(easeOut(rt / 0.22f), 1 - smooth(h.roarDur - 0.35f, h.roarDur, rt) * 0.85f) * (0.92f + 0.08f * std::sin(t * 34 + s * 9));
    if (h.jawCmd >= 0 && h.ctrl > 0) jawT = h.jawCmd;
    float jw = h.speed > 8 ? 34.0f : 17.0f;
    h.jawV += ((jawT - h.jaw) * jw * jw - h.jawV * 1.25f * jw) * dt;
    h.jaw = clampf(h.jaw + h.jawV * dt, -0.04f, 1.15f);
    // blinking
    float bl = vnoise(vec3(t * 1.7f + s * 77, 3, 0));
    h.lid = bl > 0.62f ? sat((bl - 0.62f) * 9) : 0.0f;
    if (h.grow < 0.75f) h.lid = 1;
    else if (h.born > -999 && t - h.born < h.growDur + 0.5f) h.lid = std::max(0.0f, 1 - (t - h.born - h.growDur * 0.76f) * 2.0f);

    h.spark = std::max(0.0f, h.spark - dt * 0.9f);
    h.ctrl = 0;
    h.aimW = 0;
    h.jawCmd = -1;
    h.speed = 0;

    // neck curve
    vec3 root = h.root + vec3(0, -(1 - rise) * 30.0f, 0);
    vec3 joint = h.pos - h.fwd * (0.3f * h.size);
    float len = length(joint - root);
    Neck n;
    n.p0 = root;
    n.p3 = joint;
    vec3 side = normalize(cross(vec3(0, 1, 0), joint - root) + vec3(0.001f));
    float slack = std::max(0.0f, h.length - len);
    float undul = std::sin(t * 1.3f * h.rate + s * 12) * (1.8f + slack * 0.2f);
    if (h.freeRoot) {
      n.p1 = root + vec3(0, len * 0.55f + 6.0f, 0) + side * undul;
      n.p2 = joint - h.fwd * (len * 0.40f) + side * (-undul);
    } else if (h.parent >= 0) {
      vec3 tg = heads[h.parent].neck.tangent(heads[h.parent].cut);
      n.p1 = root + tg * (len * 0.38f) + side * (undul * 0.4f);
      n.p2 = joint - h.fwd * (len * 0.42f) + side * (-undul * 0.5f);
    } else {
      n.p1 = root + h.rootDir * (len * 0.55f + slack * 0.3f) + side * undul - vec3(0, 0, len * 0.10f);
      n.p2 = joint - h.fwd * (len * 0.42f + slack * 0.15f) + vec3(0, len * 0.06f, 0) + side * (-undul * 0.8f);
    }
    h.neck = n;

    // newborns drip, scream and tear free
    if (h.born > -999 && t - h.born < 4.0f && !beheaded) {
      float age = t - h.born;
      if (!h.sacBurst && h.grow > 0.52f) {
        h.sacBurst = true;
        for (int k = 0; k < 90; k++)
          fx.venom(h.pos + fx.rng.ball() * 2.2f, fx.rng.dir() * fx.rng.f(3, 13) + vec3(0, 3, 0), fx.rng.f(0.08f, 0.28f), 1.8f);
        fx.sound("squelch", h.pos, 1.3f, h.seed);
        roar(int(i), t + 0.35f, 1.5f, 0.85f, fx);
        heads[i].roarStart = t + 0.35f;
      }
      if (fx.rng.f() < dt * 20.0f * std::max(0.0f, 1 - age / 4.0f))
        fx.venom(mouth(int(i)) + fx.rng.ball() * 1.6f, vec3(0, -1, 0) + fx.rng.ball() * 4.0f, fx.rng.f(0.04f, 0.22f), 1.3f);
    }
    // stumps spit
    if (beheaded && h.grow >= 1) {
      float age = t - h.cutTime;
      if (age < 2.2f) {
        vec3 end = stumpEnd(int(i));
        vec3 tg = h.neck.tangent(h.cut);
        for (int k = 0; k < int(150 * dt * std::exp(-age * 1.4f) + fx.rng.f()); k++)
          fx.venom(end + fx.rng.ball() * 0.8f, tg * fx.rng.f(4, 16) + fx.rng.ball() * 5, fx.rng.f(0.08f, 0.24f), 1.7f);
        if (fx.rng.f() < dt * 22) fx.smoke(end, tg * fx.rng.f(2, 6) + fx.rng.ball() * 2.5f + vec3(0, 3, 0), fx.rng.f(0.6f, 1.0f), 1.5f, {0.16f, 0.12f, 0.11f}, 0.32f);
        if (fx.rng.f() < dt * 90 * std::exp(-age)) fx.ember(end + fx.rng.ball(), fx.rng.ball() * 4 + vec3(0, 3, 0), fx.rng.f(0.05f, 0.14f), 0.9f, 1.2f);
      }
    }
  }
  // severed pieces: chain physics, then the swamp takes them
  for (auto& f : fallen) {
    int n = int(f.p.size());
    for (int i = 0; i < n; i++) {
      vec3 v = (f.p[i] - f.pp[i]) * 0.995f;
      f.pp[i] = f.p[i];
      float depth = fx.waterLevel - f.p[i].y;
      vec3 acc(0, -26, 0);
      if (depth > 0 && fx.water) {
        v = v * 0.88f;
        acc = {0, -2.2f, 0};
      }
      f.p[i] += v + acc * (dt * dt);
    }
    for (int it = 0; it < 6; it++)
      for (int i = 0; i + 1 < n; i++) {
        vec3 d = f.p[i + 1] - f.p[i];
        float l = length(d), rest = f.r[i];
        vec3 c = d * ((l - rest) / std::max(l, 1e-4f) * 0.5f);
        f.p[i] += c;
        f.p[i + 1] -= c;
      }
    f.angle += f.spin * dt;
    bool nowWet = fx.water && f.p[n - 1].y < fx.waterLevel;
    if (nowWet && !f.wet) {
      f.wet = true;
      fx.splash(f.p[n - 1], 7.0f);
      fx.sound("hiss", f.p[n - 1], 1.6f, 3);
      f.spin *= 0.15f;
    }
    if (f.wet) {
      f.sink += dt;
      for (int i = 0; i < n; i += 2)
        if (fx.rng.f() < dt * 8.0f) {
          vec3 q(f.p[i].x + fx.rng.f(-2, 2), fx.waterLevel + 0.1f, f.p[i].z + fx.rng.f(-2, 2));
          if (i % 4 == 0) fx.steam(q, {0, fx.rng.f(1, 3), 0}, fx.rng.f(0.6f, 1.4f), 1.4f, 0.22f);
          if (fx.ren) fx.ren->addRipple({q.x, q.z}, 1.2f, 0.12f);
          fx.droplet(q, fx.rng.ball() * 2 + vec3(0, 4, 0), 0.08f, 0.9f);
        }
    } else if (fx.rng.f() < dt * 40) {
      fx.venom(f.p[0] + fx.rng.ball(), fx.rng.ball() * 3, fx.rng.f(0.1f, 0.3f), 1.5f);
      fx.smoke(f.p[0], {0, 1, 0}, 1.4f, 1.6f);
    }
  }
}

void Hydra::sever(int i, float u, vec3 blow, float t, FX& fx) {
  if (i < 0 || i >= int(heads.size()) || heads[i].cut < 1) return;
  Head& h = heads[i];
  SeveredPiece f;
  const int N = 12;
  vec3 prevP;
  for (int k = 0; k < N; k++) {
    float v = lerpf(u + 0.01f, 1.0f, float(k) / (N - 1));
    vec3 p = h.neck.at(v);
    f.p.push_back(p);
    vec3 vel = h.vel * v + blow * (0.4f + 0.8f * float(k) / N) + vec3(0, 4.0f, 0);
    f.pp.push_back(p - vel * (1.0f / 60.0f));
  }
  for (int k = 0; k + 1 < N; k++) f.r.push_back(length(f.p[k + 1] - f.p[k]));
  f.r.push_back(1);
  f.kind = h.kind;
  f.size = h.size;
  f.born = t;
  f.axis = fx.rng.dir();
  f.angle = 0;
  f.spin = fx.rng.f(1.5f, 3.2f);
  mat4 m = headMatrix(h);
  f.orient = m;
  f.orient.setPos({0, 0, 0});
  fallen.push_back(f);
  h.cut = u;
  h.cutTime = t;
  vec3 end = h.neck.at(u);
  fx.sparkBurst(end, 260, 38, 0.13f);
  for (int k = 0; k < 150; k++) fx.venom(end + fx.rng.ball(), fx.rng.dir() * fx.rng.f(4, 20) + blow * 0.3f, fx.rng.f(0.12f, 0.46f), 2.0f);
  for (int k = 0; k < 26; k++) fx.firePuff(end + fx.rng.ball() * 1.5f, fx.rng.ball() * 7 + blow * 0.2f, fx.rng.f(0.8f, 2.4f), fx.rng.f(0.25f, 0.7f), 1.0f);
  fx.flash(end, vec3(1.0f, 0.55f, 0.15f) * 22.0f, 45, 0.02f, 0.4f);
  fx.sound("slice", end, 1.5f, 1);
  fx.sound("roar", end, 1.2f, h.size + 14.0f);
}

void Hydra::regrow(int stump, int n, float t, float spread, FX& fx) {
  if (stump < 0 || stump >= int(heads.size())) return;
  Head s = heads[stump];
  vec3 end = s.neck.at(s.cut);
  vec3 tg = s.neck.tangent(s.cut);
  vec3 side = normalize(cross(tg, vec3(0, 0, 1)) + vec3(0.001f));
  if (side.x < 0) side = -side;
  for (int k = 0; k < n; k++) {
    float a = n == 1 ? 0.0f : float(k) / (n - 1) * 2 - 1;
    vec3 home = end + side * (a * spread) + vec3(0, 9.0f + 2.5f * fx.rng.f(), 0) + vec3(0, 0, 6.0f + fx.rng.f(-1, 3));
    int kind = (s.kind + 2 + k * 3 + stump) % H_KINDS;
    if (kind == H_CROWNED) kind = H_HORNED;
    int id = addHead(kind, s.size * (0.80f + 0.08f * k), end, home, fx.rng.f());
    Head& h = heads[id];
    h.parent = stump;
    h.born = t + k * 0.22f;
    h.grow = 0;
    h.pos = end + tg * 1.2f + side * (a * 1.4f);
    h.fwd = normalize(tg + side * a * 0.5f + vec3(0, 0, 0.5f));
    h.length = length(home - end) * 1.1f;
    h.size = std::min(h.size, 1.22f);
  }
  fx.sound("grow", end, 1.5f, 1);
  fx.sound("squelch", end, 1.2f, 0.3f);
}

GpuMesh* Hydra::nextNeck() {
  if (neckUsed >= neckPool.size()) neckPool.push_back(new GpuMesh());
  return neckPool[neckUsed++];
}

void Hydra::buildNeckMesh(Mesh& m, const Neck& n, float u0, float u1, float r0, float r1, vec3 headUp, int rings, int sides, float arc0) const {
  std::vector<vec3> P(rings + 1), T(rings + 1), D(rings + 1);
  for (int i = 0; i <= rings; i++) {
    float u = lerpf(u0, u1, float(i) / rings);
    P[i] = n.at(u);
    T[i] = n.tangent(u);
  }
  // dorsal direction carried backwards from the head so the belly lines up under the chin
  vec3 d = headUp;
  for (int i = rings; i >= 0; i--) {
    d = d - T[i] * dot(d, T[i]);
    float l = length(d);
    d = l > 1e-3f ? d / l : anyPerp(T[i]);
    D[i] = d;
  }
  float arc = arc0;
  uint32_t base = uint32_t(m.v.size());
  for (int i = 0; i <= rings; i++) {
    float f = float(i) / rings;
    float u = lerpf(u0, u1, f);
    if (i) arc += length(P[i] - P[i - 1]);
    float r = lerpf(r0, r1, std::pow(u, 0.75f));
    r *= 1.0f + 0.055f * std::sin(arc * 1.9f) + 0.14f * std::exp(-std::pow((u - 0.97f) * 14.0f, 2.0f));
    vec3 S = cross(T[i], D[i]);
    for (int j = 0; j <= sides; j++) {
      float a = TAU * float(j) / sides;
      vec3 nr = D[i] * std::cos(a) + S * std::sin(a);
      float belly = smooth(-0.45f, -0.82f, std::cos(a));
      float rr = r * (1.0f - 0.08f * belly + 0.05f * std::cos(2 * a));
      m.add(P[i] + nr * rr, nr, {float(j) / sides, arc}, {1, belly, 0, 0});
    }
  }
  for (int i = 0; i < rings; i++)
    for (int j = 0; j < sides; j++) {
      uint32_t a = base + i * (sides + 1) + j, b = a + sides + 1;
      m.quad(a, a + 1, b + 1, b);
    }
}

void Hydra::drawHead(Scene& s, std::vector<PInst>& parts, const Head& h, int idx, const mat4& m, const mat4& pm, float t, bool lod, float raw) {
  int k = h.kind, L = lod ? 1 : 0;
  static const vec3 tints[H_KINDS] = {{0.85f, 0.9f, 0.9f}, {1.25f, 1.05f, 0.75f}, {1.1f, 0.85f, 0.85f}, {2.1f, 2.0f, 2.2f},
                                      {0.7f, 0.8f, 0.95f}, {0.8f, 1.35f, 0.85f}, {1.0f, 1.25f, 1.15f}};
  vec3 tint = tints[k];
  vec4 p0(float(M_HEAD), raw, h.venom, h.seed);
  mat4 jawX = translate({0, -0.45f, 0.9f}) * rotX(h.jaw * 0.80f) * translate({0, 0.45f, -0.9f});
  s.add(&skull[k][L], m, pm, p0, {tint, 0});
  s.add(&jawM[k][L], m * jawX, pm * jawX, p0, {tint, 0});
  s.add(&teethUp[k], m, pm, {float(M_BONE), 0, 0, 0}, {1.05f, 1.05f, 0.95f, 0}, F_NOCUBE);
  s.add(&teethLo[k], m * jawX, pm * jawX, {float(M_BONE), 0, 0, 0}, {1.0f, 1.0f, 0.9f, 0}, F_NOCUBE);
  // tongue flicks
  float flick = std::max(0.0f, std::sin(t * 2.3f * h.rate + h.seed * 30) - 0.55f) * 2.2f;
  mat4 tm = jawX * translate({0, -0.62f, 1.2f}) * rotY(std::sin(t * 19 + h.seed * 9) * 0.10f * flick) * rotX(std::sin(t * 23) * 0.08f * flick) *
            scale(vec3(1, 1, 0.82f + 0.35f * flick + (h.jaw > 0.6f ? 0.1f : 0.0f))) * translate({0, 0.62f, -1.2f});
  s.add(&tongue, m * tm, pm * tm, {float(M_FLESH), 0.03f, 0, h.venom * 0.5f}, {1, 1, 1, 0}, F_NOCUBE);
  // eyes
  float eyeLit = 2.4f + h.venom * 2.0f;
  static const vec3 iris[H_KINDS] = {{0.55f, 1.0f, 0.05f}, {0.75f, 0.95f, 0.04f}, {0.30f, 1.0f, 0.10f}, {0.6f, 0.8f, 0.85f},
                                     {0.10f, 0.95f, 0.55f}, {0.9f, 1.0f, 0.02f}, {0.25f, 0.85f, 0.35f}};
  for (int sd = -1; sd <= 1; sd += 2) {
    vec3 ep(sd * 1.12f, 0.27f, 2.42f);
    mat4 em = frameZ(ep, {float(sd), 0.06f, 0.52f}) * scale(vec3(0.34f, 0.31f, 0.31f));
    float lid = h.lid, blind = k == H_BLIND ? 1.0f : 0.0f;
    if (k == H_SCARRED && sd > 0) lid = 0.86f;
    s.add(&eye, m * em, pm * em, {float(M_EYE), lid, blind, 0.10f}, {iris[k], blind > 0 ? 0.9f : eyeLit}, F_NOCUBE);
    if (lid < 0.5f && !lod && blind == 0) {
      vec3 wp = xform(m, ep + vec3(sd * 0.36f, 0, 0.1f));
      parts.push_back({{wp, 0.8f * h.size}, {0, 0, 0, 0}, {iris[k] * (0.13f * (1 - lid)), 0}, {float(P_GLOW), 0, h.seed, 0}});
    }
  }
  vec3 horn(0.55f, 0.55f, 0.46f);
  if (k == H_HORNED) {
    s.add(&hornPair, m, pm, {float(M_BONE), 0, 0, 0}, {horn, 0});
    mat4 nm = translate({0, 0.55f, 5.1f}) * rotX(0.35f);
    s.add(&noseHorn, m * nm, pm * nm, {float(M_BONE), 0, 0, 0}, {horn, 0});
  } else {
    // smaller brow spikes on the others
    for (int sd = -1; sd <= 1; sd += 2)
      for (int j = 0; j < 3; j++) {
        mat4 nm = translate({sd * (0.95f - j * 0.12f), 0.92f - j * 0.06f, 2.3f - j * 0.8f}) * rotZ(-sd * 0.55f) * rotX(-0.9f) * scale(0.55f + 0.12f * j);
        s.add(&noseHorn, m * nm, pm * nm, {float(M_BONE), 0, 0, 0}, {horn * 0.8f, 0});
      }
  }
  if (k == H_CROWNED) {
    mat4 cm = translate({0, 1.18f, 1.15f}) * rotX(-0.16f) * rotZ(0.06f) * scale(1.06f);
    s.add(&crown, m * cm, pm * cm, {float(M_METAL), 1.0f, 0, 0.7f}, {1.15f, 1.05f, 0.9f, h.spark});
    for (int j = 0; j < 9; j++) {
      float a = TAU * j / 9 + 0.35f;
      mat4 jm = cm * translate({std::sin(a) * 1.33f, 0.2f, std::cos(a) * 1.33f});
      s.add(&jewel, m * jm, m * jm, {float(M_GLOW), 0, 0, 0}, {0.2f, 1.0f, 0.45f, 2.2f + h.spark * 8}, F_NOCUBE);
    }
    for (int j = 0; j < 12; j++) {  // scales climbing over the metal
      float a = TAU * j / 12;
      mat4 jm = translate({std::sin(a) * 1.25f, 1.05f, 1.15f + std::cos(a) * 1.25f}) * rotY(a) * rotX(0.35f) * scale(0.42f);
      s.add(&barnacle, m * jm, pm * jm, p0, {tint, 0});
    }
  }
  if (k == H_FRILLED) {
    float open = sat(0.35f + h.jaw * 0.9f + h.venom * 0.3f);
    float flutter = 1.0f + std::sin(t * 37 + h.seed) * 0.02f * h.jaw;
    mat4 fm = translate({0, -0.1f, 0.6f}) * scale(vec3((0.45f + 0.65f * open) * flutter, (0.45f + 0.65f * open) * flutter, 1.5f - open * 0.6f)) * translate({0, 0, -0.6f});
    s.add(&frill, m * fm, pm * fm, p0, {tint * vec3(1.2f, 1.1f, 0.8f), 0}, F_TWOSIDED);
  }
  if (k == H_BLIND) {
    for (int j = 0; j < 12; j++) {
      int sd = j % 2 ? 1 : -1;
      float z = 2.2f + (j / 2) * 0.62f;
      bool low = j % 4 < 2;
      mat4 bm = (low ? jawX : mat4()) * translate({sd * snoutWidth(k, z) * 0.9f, low ? -0.9f : -0.30f, z}) *
                rotZ(sd * (0.5f + 0.2f * std::sin(t * 2.1f + j))) * rotX(std::sin(t * 1.7f + j * 2) * 0.25f) * scale(0.65f + 0.45f * hash1(j));
      s.add(&barbel, m * bm, pm * bm, p0, {tint, 0}, F_NOCUBE);
    }
  }
  // throat glow shows in the open mouth
  if (h.venom > 0.05f) {
    vec3 gp = xform(m, {0, -0.65f, 2.0f});
    parts.push_back({{gp, 2.4f * h.size * h.venom}, {0, 0, 0, 0}, {vec3(0.18f, 0.95f, 0.03f) * (0.9f * h.venom), 0}, {float(P_GLOW), 0, h.seed, 0}});
  }
  (void)idx;
}

void Hydra::draw(Scene& s, std::vector<PInst>& parts, Env& env, float t, const Camera& cam) {
  neckUsed = 0;
  if (!visible) return;
  if (prevHead.size() < heads.size()) prevHead.resize(heads.size());
  // ---- body
  if (showBody && rise > 0.02f) {
    float breath = 1.0f + std::sin(t * 1.35f) * 0.016f;
    vec3 bp = bodyPos + vec3(0, -(1 - rise) * 30.0f * bodyScale, 0);
    mat4 bm = translate(bp) * scale(vec3(bodyScale, bodyScale * breath, bodyScale));
    s.add(&body, bm, M_HIDE);
    for (const Deco& d : barnacles) {
      mat4 m = bm * translate(d.p) * frameZ({0, 0, 0}, d.n) * rotX(PI / 2) * rotY(d.a) * scale(d.s);
      s.add(&barnacle, m, M_BONE, {0, 0, 0, 0}, {0.75f, 0.85f, 0.75f, 0}, F_NOCUBE);
    }
    for (const Deco& d : spikes) {
      mat4 m = bm * translate(d.p) * frameZ({0, 0, 0}, d.n) * rotX(PI / 2) * rotY(d.a) * scale(d.s);
      s.add(&spike, m, M_BONE, {0, 0, 0, 0}, {0.40f, 0.48f, 0.40f, 0});
    }
    for (const Deco& d : spears) {
      float jig = std::sin(t * 7 + d.a) * 0.015f * (1 + agitation * 4);
      mat4 m = bm * translate(d.p - d.n * 1.2f) * frameZ({0, 0, 0}, d.n) * rotX(PI / 2 + jig) * scale(d.s);
      s.add(&spearShaft, m, M_WOOD, {0, 0, 0, 0}, {1.6f, 1.2f, 0.9f, 0});
      if (int(d.a) % 3 != 0) s.add(&spearTip, m * translate({0, 6.8f, 0}), M_METAL);  // some are snapped
      else s.add(&spearTip, bm * translate(d.p + vec3(0.8f, 0.3f, 0)) * frameZ({0, 0, 0}, d.n) * rotZ(1.3f) * scale(d.s), M_METAL);
    }
    for (const auto& c : chains) {
      float acc = 0;
      int li = 0;
      for (size_t i = 1; i < c.size(); i++) {
        vec3 a = c[i - 1], b = c[i];
        vec3 d = b - a;
        float l = length(d);
        while (acc < l) {
          vec3 p = a + d * (acc / l);
          p.y += std::sin(t * 1.35f + li * 0.2f) * 0.06f;
          mat4 m = bm * translate(p) * frameZ({0, 0, 0}, d) * rotZ(li % 2 ? PI / 2 : 0.15f) * scale(vec3(0.95f, 0.95f, 1.45f));
          s.add(&link, m, M_METAL, {0, 0, 0, float(li % 7)}, {1, 1, 1, 0}, F_NOCUBE);
          acc += 1.12f;
          li++;
        }
        acc -= l;
      }
    }
    // water breaking around the flanks
    if (env.water) {
      Rng g(uint32_t(t * 30) + 3);
      for (int i = 0; i < 26; i++) {
        float a = g.f(0, TAU);
        vec3 p = bp + vec3(std::cos(a) * 24 * bodyScale, 0, std::sin(a) * 19 * bodyScale);
        p.y = env.waterLevel + 0.2f;
        parts.push_back({{p, g.f(0.6f, 1.6f)}, {0, 0, 0, 0}, {0.012f, 0.035f, 0.040f, 0.10f}, {float(P_SMOKE), g.f(0, 6), g.f(), 0.4f}});
      }
    }
  }

  // ---- necks and heads
  for (size_t i = 0; i < heads.size(); i++) {
    Head& h = heads[i];
    if (h.hidden) continue;
    if (rise <= 0.02f) continue;
    bool headless = h.cut < 1;
    float dist = length(h.pos - cam.pos);
    bool lod = dist > 150.0f || (heads.size() > 30 && dist > 70.0f);
    float gs = h.grow < 1 ? lerpf(0.30f, 1.0f, easeOut(h.grow)) : 1.0f;
    float size = h.size * gs;
    float r0 = (h.parent >= 0 ? 1.45f : 2.35f) * h.size * (h.grow < 1 ? lerpf(0.5f, 1.0f, h.grow) : 1.0f);
    float r1 = 0.96f * size;
    float raw = 0;
    if (h.born > -999) raw = sat(1.0f - (t - h.born - h.growDur) / 5.0f);
    vec3 up(0, 1, 0);
    mat4 hm = headMatrix(h);
    up = normalize(xformDir(hm, {0, 1, 0}));
    int rings = lod ? 22 : 52, sides = lod ? 9 : 22;
    Mesh nm;
    float u1 = headless ? h.cut : 1.0f;
    buildNeckMesh(nm, h.neck, 0.0f, u1, r0, r1, up, std::max(6, int(rings * u1)), sides, 0);
    GpuMesh* gm = nextNeck();
    gm->upload(nm, true);
    float arcLen = nm.v.back().uv.y;
    float woundHeat = headless ? std::max(0.12f, std::exp(-(t - h.cutTime) * 0.45f)) * 1.5f : 0;
    s.add(gm, mat4(), mat4(), {float(M_NECK), raw, headless ? arcLen : 0.0f, woundHeat}, {1, 1, 1, h.venom}, F_NOCULL);
    // dorsal spines and a few barnacles up the neck
    {
      float step = lod ? 2.6f : 1.35f;
      float acc = step;
      vec3 d = up;
      vec3 prev = h.neck.at(u1);
      float run = 0;
      for (int k = 40; k >= 3; k--) {
        float u = u1 * k / 40.0f;
        vec3 p = h.neck.at(u);
        vec3 tg = h.neck.tangent(u);
        d = d - tg * dot(d, tg);
        d = normalize(d + vec3(1e-4f));
        run += length(p - prev);
        prev = p;
        if (run < acc) continue;
        acc += step;
        float r = lerpf(r0, r1, std::pow(u, 0.75f));
        float sz = (0.45f + 0.75f * std::sin(u * PI)) * h.size * (h.grow < 1 ? h.grow : 1.0f);
        if (headless && u > h.cut - 0.05f) continue;
        mat4 m = basis(cross(d, tg), d, tg, p + d * (r * 0.92f)) * scale(sz);
        s.add(&spine, m, M_BONE, {0, 0, 0, 0}, {0.32f, 0.45f + raw, 0.36f, 0}, F_NOCUBE);
        if (!lod && h.parent < 0 && k % 5 == 0 && u < 0.6f) {
          vec3 side = cross(d, tg) * (k % 2 ? 1.0f : -1.0f);
          mat4 bm = translate(p + side * (r * 0.95f)) * frameZ({0, 0, 0}, side) * rotX(PI / 2) * scale(0.55f * hash1(k + int(i) * 17) + 0.2f);
          s.add(&barnacle, bm, M_BONE, {0, 0, 0, 0}, {0.65f, 0.75f, 0.65f, 0}, F_NOCUBE);
        }
      }
    }
    // old chains wound about two of the great necks
    if (!lod && h.parent < 0 && (i == 1 || i == 4) && !headless) {
      int li = 0;
      vec3 prev;
      for (int k = 0; k < 66; k++) {
        float u = 0.32f + 0.16f * k / 66.0f;
        vec3 c = h.neck.at(u), tg = h.neck.tangent(u);
        vec3 a = anyPerp(tg), b = cross(tg, a);
        float r = lerpf(r0, r1, std::pow(u, 0.75f)) * 1.07f;
        float th = k * 0.30f;
        vec3 p = c + a * (std::cos(th) * r) + b * (std::sin(th) * r);
        if (k) {
          mat4 m = translate((p + prev) * 0.5f) * frameZ({0, 0, 0}, p - prev) * rotZ(li % 2 ? PI / 2 : 0.2f) * scale(vec3(0.72f, 0.72f, 1.1f));
          s.add(&link, m, M_METAL, {0, 0, 0, float(li % 5)}, {1, 1, 1, 0}, F_NOCUBE);
          li++;
        }
        prev = p;
      }
    }
    if (headless) {
      vec3 end = h.neck.at(h.cut), tg = h.neck.tangent(h.cut);
      float r = lerpf(r0, r1, std::pow(h.cut, 0.75f));
      bool branched = false;
      float youngest = -1000;
      for (const Head& c : heads)
        if (c.parent == int(i)) { branched = true; youngest = std::max(youngest, c.born); }
      float age = t - h.cutTime;
      float swell = branched ? 1.0f + 0.30f * smooth(0, 1.2f, t - youngest + 1.0f) : 1.0f + 0.18f * smooth(0.5f, 2.0f, age);
      float bubble = 0.10f + 0.42f * smooth(0.4f, 1.6f, age) * (branched ? sat(1.0f - (t - youngest - 2.0f) / 3.0f) : 1.0f);
      mat4 cm = translate(end - tg * 0.25f) * frameZ({0, 0, 0}, tg) * rotX(PI / 2) * scale(r * 1.02f * swell);
      s.add(&stumpCap, cm, M_FLESH, {bubble, std::max(0.0f, 1.0f - age * 0.55f), 0.55f, 0}, {1, 1, 1, 0}, F_TWOSIDED);
      // lumps of new flesh boiling out of the wound
      if (age > 0.5f) {
        float g = smooth(0.5f, 1.8f, age);
        for (int k = 0; k < 14; k++) {
          float a = TAU * k / 14 + hash1(k) * 2, rr = r * (0.25f + 0.65f * hash1(k + 31));
          vec3 ax = anyPerp(tg), ay = cross(tg, ax);
          vec3 p = end + (ax * std::cos(a) + ay * std::sin(a)) * rr + tg * (0.15f + 0.5f * hash1(k + 7) * g);
          float sz = (0.30f + 0.55f * hash1(k + 13)) * g * (1.0f + 0.18f * std::sin(t * 11 + k * 2.3f)) * h.size;
          s.add(&sac, translate(p) * scale(sz), M_FLESH, {0.28f, 0, 0, 0.35f}, {1, 1, 1, 0}, F_NOCUBE);
        }
      }
    } else {
      mat4 pm = prevHead[i].m[15] != 0 && length(prevHead[i].pos() - hm.pos()) < 8.0f ? prevHead[i] : hm;
      prevHead[i] = hm;
      bool inSac = h.born > -999 && h.grow < 0.9f;
      drawHead(s, parts, h, int(i), hm, pm, t, lod, raw);
      if (inSac && t >= h.born - 0.2f) {
        float dissolve = smooth(0.32f, 0.85f, h.grow);
        vec3 c = xform(hm, {0, -0.1f, 2.4f});
        float throb = 1.0f + 0.07f * std::sin(t * 13 + h.seed * 20);
        mat4 sm = translate(c) * frameZ({0, 0, 0}, h.fwd) * scale(vec3(2.0f, 1.9f, 3.7f) * (size * (1.0f + 0.15f * h.grow) * throb));
        s.add(&sac, sm, M_MEMBRANE, {dissolve, 0, 0, 0}, {1, 1, 1, 0}, F_TWOSIDED | F_NOCUBE | F_NOSHADOW);
        mat4 base = translate(c) * frameZ({0, 0, 0}, h.fwd);
        for (int k = 0; k < 9; k++) {
          int key = int(i) * 31 + k;
          vec3 off((hash1(key) - 0.5f) * 3.0f, (hash1(key + 1) - 0.5f) * 2.8f, (hash1(key + 2) - 0.5f) * 5.6f);
          float rr = (0.7f + 1.0f * hash1(key + 3)) * (1.0f + 0.16f * std::sin(t * 9 + k * 2.1f + h.seed * 7));
          mat4 lm = base * translate(off * (size * (0.85f + 0.5f * h.grow))) * scale(rr * size);
          s.add(&sac, lm, M_MEMBRANE, {sat(dissolve * (0.7f + hash1(key + 4))), 0, 0, 0}, {1, 1, 1, 0}, F_TWOSIDED | F_NOCUBE | F_NOSHADOW);
        }
      }
      // slime strings between the newborn and its stump
      if (h.born > -999 && h.parent >= 0 && t - h.born > 0.6f && t - h.born < 4.5f) {
        vec3 a0 = stumpEnd(h.parent);
        for (int k = 0; k < 5; k++) {
          float life = 1.2f + 3.0f * hash1(int(i) * 13 + k);
          float age = t - h.born - 0.6f;
          if (age > life) continue;
          vec3 b = xform(hm, {(k - 2) * 0.55f, -0.9f, 1.0f + k * 0.5f});
          vec3 a = a0 + vec3((k - 2) * 0.7f, 0, 0);
          vec3 prev = a;
          for (int j = 1; j <= 14; j++) {
            float u = j / 14.0f;
            vec3 p = lerp(a, b, u) + vec3(0, -(2.0f + age * 2.2f) * 4 * u * (1 - u) * (0.6f + hash1(k)), 0);
            float w = 0.10f * (1 - age / life) * (0.4f + std::fabs(u - 0.5f) * 1.6f);
            parts.push_back({{(p + prev) * 0.5f, w}, {(p - prev) * 0.62f, 0}, {0.10f, 0.22f, 0.07f, 0.55f}, {float(P_SLIME), 0, hash1(k * 31 + j), 0.3f}});
            prev = p;
          }
        }
      }
    }
    if (h.venom > 0.1f) env.lights.push_back({xform(hm, {0, -0.6f, 4.6f}), 30.0f, vec3(0.12f, 0.9f, 0.03f) * (5.0f * h.venom), 1.5f});
  }

  // ---- severed necks and heads
  for (const SeveredPiece& f : fallen) {
    int n = int(f.p.size());
    if (f.p[n - 1].y < env.waterLevel - 14.0f) continue;
    Mesh nm;
    const float r0 = 1.5f * f.size, r1 = 0.96f * f.size;
    std::vector<vec3> pts = f.p;
    buildTube(nm, pts, [&](float u) { return lerpf(r0, r1, u); }, 16, {0, 1, 0}, false, false, {1, 0, 0, 0});
    GpuMesh* gm = nextNeck();
    gm->upload(nm, true);
    s.add(gm, mat4(), mat4(), {float(M_NECK), 0, 0, 0}, {1, 1, 1, 0}, F_NOCULL);
    vec3 tg = normalize(f.p[0] - f.p[1]);
    mat4 cm = translate(f.p[0]) * frameZ({0, 0, 0}, tg) * rotX(PI / 2) * scale(r0);
    float age = t - f.born;
    s.add(&stumpCap, cm, M_FLESH, {0.12f, f.wet ? 0.25f * std::exp(-f.sink) : 1.0f, 0.3f, 0}, {1, 1, 1, 0}, F_TWOSIDED);
    Head h;
    h.kind = f.kind;
    h.size = f.size;
    h.jaw = 0.55f * std::exp(-age * 0.6f) + 0.18f + 0.25f * std::max(0.0f, std::sin(age * 13)) * std::exp(-age);
    h.lid = smooth(0.8f, 2.4f, age);
    h.seed = 0.5f;
    mat4 hm = translate(f.p[n - 1]) * rotAxis(f.axis, f.angle) * f.orient * translate({0, 0, -0.2f});
    drawHead(s, parts, h, -1, hm, hm, t, false, 0);
  }
}

void Hydra::drawSprout(Scene& s, std::vector<PInst>& parts, vec3 base, float emerge, vec3 lookTo, float lid, float tilt, float t) {
  if (emerge <= 0.001f) return;
  const float sc = 0.085f;                         // built at head scale, then shrunk
  float rise = easeOutBack(sat(emerge));
  vec3 local = vec3(0, lerpf(-6.0f, 7.4f, rise), 0.6f + 1.2f * sat(emerge));
  local.x += std::sin(t * 2.1f) * 0.25f * sat(emerge);
  local.y += std::sin(t * 3.3f) * 0.18f * sat(emerge);
  mat4 place = translate(base) * scale(sc);
  vec3 target = (lookTo - base) / sc;
  vec3 dir = normalize(target - local);
  dir = normalize(lerp(vec3(0, 0.25f, 1), dir, smooth(0.6f, 1.0f, emerge)));
  vec3 joint = local - dir * 0.2f;
  Neck n;
  n.p0 = {0, -9.0f, -1.5f};
  n.p1 = {0.4f, -1.0f, -2.4f};
  n.p2 = joint - dir * 3.0f + vec3(0, -1.2f, 0);
  n.p3 = joint;
  Mesh nm;
  buildNeckMesh(nm, n, 0.0f, 1.0f, 1.55f, 1.05f, vec3(0, 1, 0), 40, 20, 0);
  GpuMesh* gm = nextNeck();
  gm->upload(nm, true);
  const vec3 tint(2.4f, 4.4f, 1.5f);
  vec4 p0(float(M_HEAD), 0.06f, 0.0f, 0.37f);
  s.add(gm, place, place, p0, {tint, 0}, F_NOCULL);
  vec3 x = normalize(cross(vec3(0, 1, 0), dir));
  vec3 y = cross(dir, x);
  mat4 m = place * basis(x, y, dir, local) * rotZ(tilt) * scale(vec3(1.18f, 1.2f, 0.66f)) * translate({0, 0, -0.9f});
  float jaw = 0.04f + 0.05f * std::max(0.0f, std::sin(t * 1.9f));
  mat4 jawX = translate({0, -0.45f, 0.9f}) * rotX(jaw * 0.80f) * translate({0, 0.45f, -0.9f});
  s.add(&skull[H_HORNED][0], m, m, p0, {tint, 0});
  s.add(&jawM[H_HORNED][0], m * jawX, m * jawX, p0, {tint, 0});
  for (int sd = -1; sd <= 1; sd += 2) {            // enormous new eyes
    vec3 ep(sd * 1.10f, 0.46f, 2.55f);
    mat4 em = translate(ep) * frameZ({0, 0, 0}, {float(sd) * 0.7f, 0.12f, 0.78f}) * scale(vec3(0.66f, 0.68f, 0.88f));
    s.add(&eye, m * em, m * em, {float(M_EYE), lid, 0.0f, 0.30f}, {0.85f, 1.0f, 0.12f, 1.5f}, F_NOCUBE);
    mat4 nub = translate({sd * 0.7f, 1.25f, 0.9f}) * rotZ(-sd * 0.5f) * rotX(-0.8f) * scale(0.5f);
    s.add(&noseHorn, m * nub, m * nub, {float(M_BONE), 0, 0, 0}, {0.7f, 0.7f, 0.55f, 0});
    if (lid < 0.4f) {
      vec3 wp = xform(m, ep + vec3(sd * 0.55f, 0.28f, 0.75f));
      parts.push_back({{wp, 0.018f}, {0, 0, 0, 0}, {3.0f, 2.2f, 1.2f, 0}, {float(P_GLOW), 0, 0.3f, 0}});   // the egg in its eye
    }
  }
  // mud thrown up around the neck
  Rng g(91);
  for (int i = 0; i < 26; i++) {
    float a = g.f(0, TAU), r = g.f(0.12f, 0.36f), q = g.f();
    float lift = sat(emerge * 2.2f - q * 0.6f);
    vec3 p = base + vec3(std::cos(a) * r * (0.8f + 0.5f * lift), 0.015f + 0.05f * lift * (1 - q), std::sin(a) * r * (0.8f + 0.5f * lift));
    mat4 bm = translate(p) * rotY(a) * rotX(q * 2) * scale(g.f(0.04f, 0.11f));
    s.add(&barnacle, bm, M_MUD, {0, 0, 0, 0}, {0.8f, 0.75f, 0.7f, 0}, F_NOCUBE);
  }
}
