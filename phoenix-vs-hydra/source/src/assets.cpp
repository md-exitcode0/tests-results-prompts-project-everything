#include "assets.h"

static float erosion(vec3 p) { return fbm(p * 0.30f, 4) * 0.85f + fbm(p * 1.25f, 3) * 0.20f; }

// ------------------------------------------------------------------ kings
static float kingHeadSdf(vec3 p, bool broken) {
  vec3 q = {std::fabs(p.x), p.y, p.z};
  float d = sdEllipsoid(p, {3.7f, 4.9f, 3.9f});
  d = smin(d, sdEllipsoid(p - vec3(0, -2.3f, 0.7f), {3.0f, 2.8f, 3.1f}), 1.0f);
  d = smin(d, sdEllipsoid(p - vec3(0, 0.2f, -1.3f), {4.6f, 5.0f, 3.7f}), 0.4f);   // hair mass
  d = smin(d, sdCone(q, {2.9f, 1.15f, 2.75f}, {0, 1.5f, 3.7f}, 0.5f, 0.78f), 0.45f);  // brow
  d = smax(d, -sdEllipsoid(q - vec3(1.55f, 0.30f, 3.85f), {1.18f, 0.78f, 1.15f}), 0.32f);
  d = std::min(d, sdEllipsoid(q - vec3(1.55f, 0.25f, 3.02f), {0.82f, 0.55f, 0.62f}));  // eyeball
  d = smin(d, sdCone(q, {0.65f, 0.55f, 3.62f}, {2.35f, 0.55f, 3.35f}, 0.17f, 0.17f), 0.12f);  // lid
  d = smin(d, sdCone(p, {0, 1.1f, 3.8f}, {0, -1.25f, 5.0f}, 0.36f, 0.60f), 0.35f);   // nose
  d = smin(d, sdSphere(q - vec3(0.55f, -1.35f, 4.45f), 0.40f), 0.22f);
  d = smin(d, sdEllipsoid(q - vec3(2.2f, -0.9f, 3.0f), {1.2f, 0.9f, 1.0f}), 0.6f);   // cheek
  d = smin(d, sdCone(q, {0, -2.05f, 4.15f}, {2.8f, -4.1f, 2.9f}, 0.55f, 0.18f), 0.2f);  // moustache
  d = smin(d, sdCone(q, {0, -2.75f, 3.8f}, {1.0f, -2.9f, 3.7f}, 0.30f, 0.28f), 0.15f);  // lip
  float beard = sdEllipsoid(p - vec3(0, -6.0f, 1.55f), {3.15f, 4.6f, 1.85f});
  beard = std::min(beard, sdCone(q, {1.0f, -6, 2.0f}, {0.6f, -11.0f, 1.8f}, 1.2f, 0.25f));
  beard += 0.20f * std::sin(q.x * 6.2f + 0.8f * std::sin(p.y * 1.6f)) + 0.07f * std::sin(q.x * 15.0f - p.y * 3);
  d = smin(d, beard, 0.55f);
  d = smin(d, sdEllipsoid(q - vec3(3.9f, 0, 0.2f), {0.6f, 1.25f, 0.85f}), 0.2f);  // ears
  // crown: band, jewels, spikes (some snapped)
  float band = std::max(sdCylY(p, 4.30f, 2.45f, 3.95f), -sdCylY(p, 3.1f, 2.0f, 4.5f));
  band = std::min(band, sdTorusY(p - vec3(0, 2.5f, 0), 4.35f, 0.24f));
  band = std::min(band, sdTorusY(p - vec3(0, 3.95f, 0), 4.30f, 0.22f));
  d = std::min(d, band);
  for (int k = 0; k < 10; k++) {
    float a = TAU * (k + 0.25f) / 10;
    vec3 dir(std::sin(a), 0, std::cos(a));
    vec3 base = dir * 3.95f + vec3(0, 3.9f, 0);
    float h = (k % 3 == 1 || (broken && k > 4)) ? 0.7f : 3.1f - 0.5f * (k % 2);
    d = std::min(d, sdCone(p, base, base + vec3(0, h, 0) + dir * 0.35f, 0.62f, h > 1 ? 0.05f : 0.45f));
    d = std::min(d, sdSphere(p - (dir * 4.38f + vec3(0, 3.2f, 0)), 0.34f));
  }
  d = std::max(d, -sdSphere(p - vec3(-2.6f, 4.8f, 3.2f), 1.25f));  // chipped crown
  if (broken) {
    float cut = dot(p - vec3(1.2f, 1.0f, 0), normalize(vec3(0.75f, 0.65f, 0.1f))) + fbm(p * 0.6f) * 1.6f;
    d = std::max(d, cut - 1.2f);
  }
  d += erosion(p * 1.7f) * 0.22f;
  d = smax(d, -(std::fabs(fbm(p * 0.45f + vec3(4.1f), 3) + 0.06f) - 0.012f) , 0.05f);  // hairline cracks
  return d;
}

// variant 0: sword arm raised; 1: broken arm; 2: arms folded
static float kingBodySdf(vec3 p, int variant) {
  vec3 q = {std::fabs(p.x), p.y, p.z};
  vec3 e = {p.x, p.y, p.z / 0.74f};
  float ang = std::atan2(e.z, e.x);
  float t = sat((p.y + 14) / 30.0f);
  float r = lerpf(11.6f, 6.6f, t);
  float folds = (0.62f * std::sin(ang * 17 + 2.2f * vnoise(p * 0.18f)) + 0.28f * std::sin(ang * 31 + p.y * 0.22f)) * smooth(16, 4, p.y);
  float robe = std::max(std::sqrt(e.x * e.x + e.z * e.z) - r - folds, std::max(-15 - p.y, p.y - 17)) * 0.72f;
  float torso = sdEllipsoid(p - vec3(0, 23, 0), {7.9f, 11.2f, 4.9f});
  float d = smin(robe, torso, 2.2f);
  d = smin(d, sdEllipsoid(q - vec3(3.3f, 27, 2.9f), {3.5f, 2.9f, 2.3f}), 0.8f);
  vec3 bq = vec3(p.x, p.y - 15.8f, p.z / 0.72f);
  d = std::min(d, sdTorusY(bq, 7.0f, 0.95f) * 0.72f);
  d = std::min(d, sdBox(p - vec3(0, 15.6f, 5.1f), {1.8f, 1.7f, 0.6f}, 0.3f));
  d = std::min(d, sdBox(p - vec3(0, 7.0f, 6.2f), {1.5f, 8.0f, 0.45f}, 0.25f));  // hanging tabard
  d = smin(d, sdTorusY(p - vec3(0, 32.4f, 0), 3.9f, 1.05f), 0.5f);              // mantle
  d = smin(d, sdCylY(p, 2.3f, 30, 38), 0.8f);                                    // neck
  for (int side = -1; side <= 1; side += 2) {
    vec3 sh(side * 8.4f, 29.4f, 0);
    float pa = sdEllipsoid(p - sh, {4.3f, 3.5f, 4.1f});
    pa = std::min(pa, sdTorusY(p - sh - vec3(0, -1.4f, 0), 3.7f, 0.42f));
    pa = std::min(pa, sdCone(p, sh + vec3(side * 2.0f, 2.0f, 0), sh + vec3(side * 4.2f, 5.2f, 0), 1.0f, 0.1f));
    d = smin(d, pa, 0.7f);
    vec3 elbow, hand;
    bool arm = true, handOn = true;
    if (variant == 0) {
      if (side > 0) { elbow = {14.8f, 24.5f, 3.0f}; hand = {13.0f, 32.5f, 6.2f}; }
      else { elbow = {-11.4f, 19.0f, 2.8f}; hand = {-3.0f, 17.6f, 6.6f}; }
    } else if (variant == 1) {
      if (side > 0) { elbow = {12.5f, 22.0f, 1.0f}; hand = {13.2f, 19.0f, 1.6f}; handOn = false; }
      else { elbow = {-13.0f, 24.0f, 5.0f}; hand = {-9.0f, 28.0f, 12.0f}; }
    } else {
      elbow = {side * 11.6f, 19.5f, 2.2f};
      hand = {side * 2.0f, 21.5f, 7.0f};
    }
    if (arm) {
      float a = sdCone(p, sh + vec3(0, -1, 0), elbow, 2.7f, 2.1f);
      a = smin(a, sdCone(p, elbow, hand, 2.2f, 1.45f), 0.6f);
      a = std::min(a, sdCone(p, lerp(elbow, hand, 0.55f), lerp(elbow, hand, 0.9f), 2.05f, 1.7f));  // bracer
      if (handOn) {
        a = smin(a, sdSphere(p - hand, 1.75f), 0.4f);
        vec3 fd = normalize(cross(hand - elbow, vec3(0, 0, 1)));
        for (int f = 0; f < 4; f++) {
          vec3 base = hand + vec3(0, (f - 1.5f) * 0.72f, 0.9f);
          a = std::min(a, sdCone(p, base - fd * 1.1f, base + fd * 1.0f + vec3(0, 0, 0.45f), 0.40f, 0.36f));
        }
      } else {
        a = std::max(a, dot(p - lerp(elbow, hand, 0.55f), normalize(hand - elbow)) + fbm(p * 0.7f) * 2.0f);
      }
      d = smin(d, a, 0.5f);
    }
  }
  // sun medallion with rays on the breast
  {
    vec3 c = p - vec3(0, 25.6f, 4.9f);
    float rr = std::sqrt(c.x * c.x + c.y * c.y);
    float disc = std::max(rr - 2.0f, std::fabs(c.z) - 0.75f);
    disc = std::max(disc, -std::max(std::fabs(rr - 1.25f) - 0.22f, -(c.z - 0.35f)));
    disc = std::min(disc, sdSphere(c - vec3(0, 0, 0.55f), 0.72f));
    float ang = std::atan2(c.y, c.x);
    float k = std::remainder(ang, TAU / 12);
    float ray = std::max(std::max(std::fabs(k) * rr - 0.34f * sat((4.1f - rr) / 2.0f), std::fabs(c.z + 0.15f) - 0.55f), std::max(1.8f - rr, rr - 4.1f));
    d = std::min(d, std::min(disc, ray));
  }
  // crossed straps, collar chain, tassets and layered shoulder plates
  d = std::min(d, sdCone(q, {6.4f, 31.0f, 3.3f}, {0.9f, 17.4f, 5.4f}, 0.55f, 0.55f));
  for (int k = 0; k < 11; k++) {
    float u = k / 10.0f;
    float x = lerpf(-4.6f, 4.6f, u);
    d = std::min(d, sdSphere(p - vec3(x, 31.2f - 2.3f * std::sin(u * PI), 3.7f + 1.1f * std::sin(u * PI)), 0.62f));
  }
  for (int k = -4; k <= 4; k++) {
    if (k == 0) continue;
    float a = k * 0.34f;
    vec3 top(std::sin(a) * 7.6f, 14.6f, std::cos(a) * 5.6f);
    vec3 bot(std::sin(a) * 9.4f, 8.8f + (std::abs(k) % 2) * 1.5f, std::cos(a) * 7.2f);
    d = std::min(d, sdCone(p, top, bot, 0.95f, 0.72f));
    d = std::min(d, sdSphere(p - bot, 0.95f));
  }
  for (int side = -1; side <= 1; side += 2)
    for (int k = 0; k < 3; k++) {
      vec3 c = p - vec3(side * (9.0f + k * 0.55f), 28.2f - k * 1.55f, 0);
      float lame = std::max(sdEllipsoid(c, {4.5f - k * 0.45f, 1.5f, 4.35f - k * 0.45f}), -c.y - 0.25f);
      d = std::min(d, lame);
    }
  // carved bands
  d += 0.14f * (1 - smooth(0.0f, 0.22f, std::fabs(std::fmod(p.y + 40.0f, 5.2f) - 2.6f))) * smooth(17, 12, p.y);
  d += erosion(p) * 0.55f;
  d = smax(d, -(std::fabs(fbm(p * 0.16f + vec3(2.2f), 4)) - 0.012f), 0.1f);
  // missing chunks
  d = std::max(d, -sdSphere(p - vec3(-7.5f, 3.0f, 6.0f), 3.2f) - fbm(p * 0.8f) * 1.5f);
  if (variant == 1) d = std::max(d, -sdSphere(p - vec3(6.5f, 26.0f, 5.0f), 3.6f) - fbm(p * 0.8f) * 2.0f);
  return d;
}

static Mesh sculptSword() {
  SdfOpts o;
  o.voxel = 0.19f;
  return surfaceNets(
      [](vec3 p) {
        float taper = 1.0f - smooth(55.0f, 70.0f, p.y) * 0.98f;
        float w = (2.7f + 0.35f * smooth(50, 20, p.y)) * taper;
        float ax = std::fabs(p.x);
        float th = 0.62f * (1.0f - 0.72f * sat(ax / std::max(0.2f, w))) * (0.35f + 0.65f * taper);
        float blade = std::max(std::max(ax - w, std::fabs(p.z) - th), std::max(4.0f - p.y, p.y - 70.0f)) * 0.8f;
        float fuller = sdBox(p - vec3(0, 28, p.z > 0 ? 0.75f : -0.75f), {0.55f, 22, 0.42f}, 0.3f);
        blade = std::max(blade, -fuller);
        for (int k = 0; k < 7; k++) {  // battle notches
          float y = 12.0f + k * 7.7f + 2.5f * std::sin(k * 2.7f);
          float side = (k % 2) ? 1.0f : -1.0f;
          blade = std::max(blade, -sdSphere(p - vec3(side * (w + 0.35f), y, 0), 0.75f + 0.35f * (k % 3)));
        }
        float guard = sdBox(p - vec3(0, 3.6f, 0), {6.6f, 0.75f, 1.05f}, 0.45f);
        vec3 qa = {ax, p.y, p.z};
        guard = smin(guard, sdCone(qa, {6.2f, 3.6f, 0}, {7.9f, 5.8f, 0}, 0.8f, 0.35f), 0.3f);
        guard = std::min(guard, sdSphere(p - vec3(0, 3.6f, 0), 1.55f));
        float grip = sdCylY(p, 0.85f, -4.4f, 3.4f) + 0.09f * std::sin(p.y * 9.0f + std::atan2(p.z, p.x) * 2);
        float pommel = sdEllipsoid(p - vec3(0, -5.3f, 0), {1.5f, 1.35f, 1.1f});
        float d = std::min(blade, std::min(guard, std::min(grip, pommel)));
        d += fbm(p * 1.8f, 3) * 0.10f;
        return d;
      },
      {-8.5f, -7, -1.8f}, {8.5f, 70.5f, 1.8f}, o);
}

// ------------------------------------------------------------------ temple
static float domeSdf(vec3 p) {
  vec3 c = p - vec3(0, 22, 0);
  float rr = length(c);
  float ang = std::atan2(c.z, c.x);
  float rib = 0.55f * std::pow(std::fabs(std::cos(ang * 6)), 24.0f);
  float coffer = 0.20f * (1 - smooth(0.1f, 0.4f, std::fabs(std::fmod(c.y + 20.0f, 4.0f) - 2.0f)));
  float d = std::max(rr - (18.4f + rib - coffer * 0.5f), 16.7f - rr);
  d = std::max(d, -c.y);
  d = std::max(d, -(std::sqrt(c.x * c.x + c.z * c.z) - 3.2f - fbm(p * 0.6f) * 1.5f) - (c.y > 12 ? 0.0f : 100.0f));  // oculus
  // the great crack
  float a0 = 1.2f + 0.45f * std::sin(c.y * 0.33f) + fbm(p * 0.35f) * 0.55f;
  float da = std::remainder(ang - a0, TAU) * std::sqrt(c.x * c.x + c.z * c.z);
  float width = 0.35f + 2.8f * smooth(5, 17, c.y);
  if (c.y > 3) d = std::max(d, width - std::fabs(da));
  d += fbm(p * 0.9f) * 0.16f;
  return d;
}
static float domeFinial(vec3 p) {
  float d = std::max(sdCylY(p, 3.9f, 39.6f, 41.0f), -sdCylY(p, 2.9f, 39, 42));
  for (int k = 0; k < 6; k++) {
    float a = TAU * k / 6;
    if (k == 2) continue;
    d = std::min(d, sdCone(p, {std::cos(a) * 3.4f, 40.6f, std::sin(a) * 3.4f}, {std::cos(a) * 3.0f, 44.2f, std::sin(a) * 3.0f}, 0.42f, 0.36f));
  }
  d = std::min(d, std::max(sdEllipsoid(p - vec3(0, 43.8f, 0), {3.8f, 2.4f, 3.8f}), 43.8f - p.y));
  return d;
}

static float templeDrumSdf(vec3 p) {
  float ang = std::atan2(p.z, p.x);
  float rad = std::sqrt(p.x * p.x + p.z * p.z);
  float d = std::max(sdCylY(p, 18.3f, 3.5f, 22.0f), -(rad - 16.4f));
  // arched openings
  float sector = std::remainder(ang, TAU / 10);
  vec3 l(sector * 17.4f, p.y, rad - 17.4f);
  float win = std::min(sdBox(l - vec3(0, 9.5f, 0), {2.3f, 4.5f, 3.0f}),
                       std::max(length(vec2(l.x, l.y - 14.0f)) - 2.3f, std::fabs(l.z) - 3.0f));
  d = std::max(d, -win);
  // arch mouldings and pilasters
  float mould = std::max(std::fabs(length(vec2(l.x, l.y - 14.0f)) - 2.75f) - 0.35f, std::max(14.0f - l.y, std::fabs(l.z) - 1.45f));
  d = std::min(d, mould);
  float sector2 = std::remainder(ang - TAU / 20, TAU / 10);
  d = std::min(d, sdBox(vec3(sector2 * 18.4f, p.y - 12.5f, rad - 18.5f), {0.9f, 9.0f, 0.55f}, 0.15f));
  d = std::min(d, sdTorusY(p - vec3(0, 22.0f, 0), 18.5f, 0.95f));
  d = std::min(d, sdTorusY(p - vec3(0, 18.4f, 0), 18.4f, 0.45f));
  d = std::min(d, sdTorusY(p - vec3(0, 4.4f, 0), 18.6f, 0.9f));
  // collapsed section
  d = std::max(d, -sdSphere(p - vec3(-13, 21, 12), 6.5f) - fbm(p * 0.5f) * 3.0f);
  d += erosion(p) * 0.35f;
  return d;
}

// ------------------------------------------------------------------ ruins
static float columnSdf(vec3 p, float H, bool capital, bool broken) {
  float ang = std::atan2(p.z, p.x);
  float taper = lerpf(1.1f, 0.9f, sat(p.y / 26.0f));
  float flute = 0.13f * std::pow(std::fabs(std::sin(ang * 9)), 0.6f);
  float rad = std::sqrt(p.x * p.x + p.z * p.z);
  float d = std::max(rad - (1.65f + flute) * taper, std::max(-8 - p.y, p.y - H)) * 0.85f;
  // drum joints
  float j = std::fabs(std::remainder(p.y, 3.4f));
  d += 0.10f * (1 - smooth(0.02f, 0.14f, j));
  d = std::min(d, sdTorusY(p - vec3(0, 1.6f, 0), 2.0f, 0.42f));
  d = std::min(d, sdBox(p - vec3(0, -1.0f, 0), {2.5f, 2.0f, 2.5f}, 0.2f));
  if (capital) {
    d = std::min(d, sdTorusY(p - vec3(0, H - 1.4f, 0), 1.65f, 0.36f));
    d = std::min(d, sdCone(p, {0, H - 1.2f, 0}, {0, H - 0.2f, 0}, 1.5f, 2.15f));
    d = std::min(d, sdBox(p - vec3(0, H + 0.45f, 0), {2.45f, 0.55f, 2.45f}, 0.12f));
  }
  if (broken) {
    float cut = p.y - (H - 1.5f) + fbm(p * 0.7f) * 3.4f + p.x * 0.45f;
    d = std::max(d, cut);
  }
  d += erosion(p * 1.4f) * 0.20f;
  d = std::max(d, -sdSphere(p - vec3(1.9f, H * 0.42f, 0.5f), 0.9f) - fbm(p * 1.3f) * 0.8f);
  return d;
}

static float archSdf(vec3 p) {
  vec3 q = {std::fabs(p.x), p.y, p.z};
  float pillar = sdBox(q - vec3(9.5f, 5, 0), {2.0f, 13, 2.2f}, 0.15f);
  float ring = std::max(std::fabs(length(vec2(p.x, p.y - 16.0f)) - 9.6f) - 1.8f, std::max(std::fabs(p.z) - 1.9f, 16.0f - p.y));
  float d = std::min(pillar, ring);
  float top = sdBox(p - vec3(-2.5f, 28.4f, 0), {10.5f, 1.2f, 2.3f}, 0.15f);
  d = std::min(d, top);
  d = std::min(d, std::max(sdBox(p - vec3(-6, 25, 0), {5.5f, 3.0f, 1.5f}), -(length(vec2(p.x, p.y - 16.0f)) - 9.6f)));
  d = std::min(d, sdBox(q - vec3(9.5f, 16.0f, 0), {2.6f, 0.55f, 2.7f}, 0.1f));
  d = std::max(d, -sdSphere(p - vec3(7.5f, 27.5f, 0), 4.5f) - fbm(p * 0.45f) * 3.0f);
  float course = std::fabs(std::remainder(p.y, 2.2f));
  d += 0.09f * (1 - smooth(0.02f, 0.12f, course));
  d += erosion(p * 1.2f) * 0.28f;
  return d;
}

static float wallSdf(vec3 p) {
  float d = sdBox(p - vec3(0, 4, 0), {14, 12, 1.4f}, 0.2f);
  d = std::max(d, p.y - 9.0f - fbm(vec3(p.x * 0.17f, 1.3f, 0)) * 11.0f - fbm(p * 0.9f) * 1.6f);
  for (int k = -1; k <= 1; k++) {
    vec3 w = p - vec3(k * 8.0f, 4.6f, 0);
    float win = std::min(sdBox(w, {1.6f, 2.0f, 3}), std::max(length(vec2(w.x, w.y - 2.0f)) - 1.6f, std::fabs(w.z) - 3));
    d = std::max(d, -win);
  }
  float row = std::floor(p.y / 1.5f);
  float along = p.x / 3.0f + hash1(uint32_t(row + 100)) * 0.8f;
  float joint = std::min(std::fabs(std::remainder(p.y, 1.5f)), std::fabs(std::remainder(along, 1.0f)) * 3.0f);
  d += 0.10f * (1 - smooth(0.02f, 0.12f, joint));
  d += erosion(p * 1.2f) * 0.3f;
  return d;
}

// ------------------------------------------------------------------ nature
static void mushroomMesh(int v, Mesh& cap, Mesh& stem) {
  std::vector<vec2> top, gill, st;
  const int N = 18;
  for (int i = 0; i <= N; i++) {
    float u = float(i) / N;  // rim -> apex
    float r = 1.0f - u, y;
    if (v == 0) y = 0.55f * std::sqrt(std::max(0.0f, 1 - r * r)) - 0.07f * smooth(0.15f, 0.0f, u);
    else if (v == 1) y = 0.30f * (1 - r * r * r) + 0.12f * std::exp(-u * 14);
    else y = 1.15f * std::pow(u, 0.62f) - 0.02f;
    top.push_back({std::max(0.001f, r), y});
    gill.push_back({0.10f + 0.9f * u, (v == 2 ? 0.55f : v == 1 ? 0.10f : 0.20f) * (1 - u * u) + 0.0f});
  }
  gill.back() = top.front();
  cap = makeLathe(top, 48);
  cap.mask(1, 1.0f);
  Mesh g = makeLathe(gill, 48);
  g.mask(1, 2.0f);
  cap.append(g);
  for (auto& x : cap.v) {  // wavy rim
    float a = std::atan2(x.p.z, x.p.x), r = std::sqrt(x.p.x * x.p.x + x.p.z * x.p.z);
    x.p.y += 0.045f * r * r * r * std::sin(a * 7 + v * 2) + 0.03f * r * vnoise(x.p * 3.0f + vec3(v * 7.0f));
    if (x.d.y > 1.5f) x.d.x = 0.8f;
  }
  for (int i = 0; i <= 14; i++) {
    float u = float(i) / 14;
    float r = lerpf(0.20f, 0.085f, std::pow(u, 0.7f)) + 0.12f * std::exp(-u * 9);
    st.push_back({r, -1.9f + u * 2.05f + (v == 2 ? u * 0.5f : 0)});
  }
  stem = makeLathe(st, 20);
  stem.mask(1, 0.0f);
  for (auto& x : stem.v) {
    float u = sat((x.p.y + 1.9f) / 2.0f);
    x.p.x += std::sin(u * 2.4f + v) * 0.14f * std::sin(u * PI);
    x.p.z += std::cos(u * 3.1f + v * 2) * 0.10f * std::sin(u * PI);
  }
}

static void mangroveMesh(int v, Mesh& wood, Mesh& leaves) {
  Rng g(900 + v);
  float H = g.f(13, 19);
  std::vector<vec3> trunk;
  vec3 lean(g.f(-3, 3), 0, g.f(-3, 3));
  for (int i = 0; i <= 18; i++) {
    float u = float(i) / 18;
    vec3 p = lean * u * u + vec3(std::sin(u * 7 + v) * 1.1f * u, 2.5f + u * H, std::cos(u * 5.5f + v * 2) * 1.0f * u);
    trunk.push_back(p);
  }
  buildTube(wood, trunk, [](float u) { return lerpf(1.15f, 0.28f, u) * (1 + 0.15f * std::sin(u * 41)); }, 12);
  // twisted strands wrapped round the trunk
  for (int s = 0; s < 3; s++) {
    std::vector<vec3> pts;
    for (int i = 0; i <= 18; i++) {
      float u = float(i) / 18, a = u * 8 + s * TAU / 3;
      pts.push_back(trunk[i] + vec3(std::cos(a), 0, std::sin(a)) * lerpf(1.0f, 0.22f, u));
    }
    buildTube(wood, pts, [](float u) { return lerpf(0.36f, 0.08f, u); }, 7);
  }
  // stilt roots arching down into the water
  int roots = 13;
  for (int r = 0; r < roots; r++) {
    float a = TAU * r / roots + g.f(-0.25f, 0.25f), reach = g.f(2.8f, 7.5f), h0 = g.f(2.2f, 6.5f);
    vec3 d(std::cos(a), 0, std::sin(a));
    vec3 p0(d.x * 0.5f, h0, d.z * 0.5f), p3 = d * reach + vec3(0, -2.5f, 0);
    vec3 p1 = d * reach * 0.45f + vec3(g.f(-1, 1), h0 + g.f(0.6f, 2.5f), g.f(-1, 1));
    vec3 p2 = d * reach * 0.95f + vec3(g.f(-1, 1), h0 * 0.55f, g.f(-1, 1));
    std::vector<vec3> pts;
    for (int i = 0; i <= 16; i++) pts.push_back(bezier(p0, p1, p2, p3, i / 16.0f) + noise3(i * 0.4f, r + v * 31) * 0.25f);
    float th = g.f(0.2f, 0.42f);
    buildTube(wood, pts, [th](float u) { return th * lerpf(1.0f, 0.5f, u); }, 7);
    if (g.f() < 0.5f) {
      vec3 s = pts[7];
      std::vector<vec3> sub;
      for (int i = 0; i <= 8; i++) sub.push_back(lerp(s, vec3(s.x * 1.25f + g.f(-1, 1) * 0.1f, -2, s.z * 1.25f), i / 8.0f) + noise3(i * 0.7f, r * 7) * 0.3f);
      buildTube(wood, sub, [th](float u) { return th * 0.45f * (1 - u * 0.5f); }, 5);
    }
  }
  // branches, foliage clumps and hanging moss
  int branches = 9;
  Mesh leaf = makeGrid(1, 2);
  for (int b = 0; b < branches; b++) {
    float u = g.f(0.45f, 1.0f);
    vec3 start = trunk[int(u * 18)];
    float a = g.f(0, TAU), len = g.f(3.5f, 8.5f);
    vec3 d(std::cos(a), g.f(0.05f, 0.7f), std::sin(a));
    std::vector<vec3> pts;
    for (int i = 0; i <= 10; i++) {
      float s = i / 10.0f;
      pts.push_back(start + d * (len * s) + vec3(0, std::sin(s * 3.0f) * 1.1f, 0) + noise3(s * 3, b * 17 + v) * 0.7f * s);
    }
    buildTube(wood, pts, [](float s) { return lerpf(0.30f, 0.05f, s); }, 6);
    for (int tw = 0; tw < 3; tw++) {
      vec3 s0 = pts[4 + tw * 2];
      vec3 e = s0 + g.dir() * g.f(1.0f, 2.5f) + vec3(0, 0.6f, 0);
      buildTube(wood, {s0, (s0 + e) * 0.5f + g.dir() * 0.4f, e}, [](float s) { return lerpf(0.09f, 0.02f, s); }, 4);
      for (int l = 0; l < 34; l++) {
        vec3 c = e + g.ball() * 1.7f;
        mat4 xf = frameZ(c, g.dir() + vec3(0, -0.5f, 0), g.dir()) * scale(vec3(g.f(0.25f, 0.45f), 1, g.f(0.55f, 0.95f)));
        size_t first = leaves.v.size();
        leaves.append(leaf, xf);
        for (size_t k = first; k < leaves.v.size(); k++) {
          leaves.v[k].d = {0.8f, 0.25f, float(l), 0};
          leaves.v[k].uv = leaf.v[k - first].uv;
        }
      }
    }
    // hanging moss curtains
    int strands = 5 + g.i(6);
    for (int s = 0; s < strands; s++) {
      vec3 top = pts[3 + g.i(8)];
      float L = g.f(1.5f, 6.5f), w = g.f(0.10f, 0.28f), ang = g.f(0, TAU);
      Mesh strip = makeGrid(1, 8);
      vec3 side(std::cos(ang), 0, std::sin(ang));
      size_t first = leaves.v.size();
      mat4 xf = basis(side * w, normalize(cross(vec3(0, -1, 0), side)), vec3(0, -L, 0), top);
      leaves.append(strip, xf);
      for (size_t k = first; k < leaves.v.size(); k++) {
        float tz = strip.v[k - first].uv.y;
        leaves.v[k].d = {0.9f, tz * L * 0.28f, float(s + 3), 0};
        leaves.v[k].uv = {strip.v[k - first].uv.x, 0.06f + tz * 0.9f};
        leaves.v[k].p += side * std::sin(tz * 9 + s) * 0.16f;
      }
    }
  }
}

// ------------------------------------------------------------------ life
static Mesh wingedMesh(float span, float chord, bool bat) {
  Mesh m;
  // body
  Mesh b = makeSphere(1.0f, 8, 10);
  b.transform(scale(vec3(chord * 0.22f, chord * 0.2f, chord * 0.55f)));
  m.append(b);
  Mesh h = makeSphere(chord * 0.17f, 6, 8);
  m.append(h, translate({0, chord * 0.1f, chord * 0.58f}));
  if (bat) {
    for (int s = -1; s <= 1; s += 2) m.append(makeCylinder(chord * 0.07f, 0.0f, chord * 0.22f, 5, false), translate({s * chord * 0.09f, chord * 0.2f, chord * 0.6f}));
  } else {
    m.append(makeCylinder(chord * 0.08f, 0.0f, chord * 0.28f, 5, false), translate({0, chord * 0.08f, chord * 0.7f}) * rotX(PI / 2));
    Mesh tail = makeGrid(4, 2);
    for (auto& v : tail.v) v.p = {v.p.x * chord * (0.25f + v.p.z * 0.6f), 0, -chord * 0.4f - v.p.z * chord * 0.7f};
    m.append(tail);
  }
  for (int s = -1; s <= 1; s += 2) {
    const int N = 12;
    uint32_t base = uint32_t(m.v.size());
    for (int i = 0; i <= N; i++) {
      float u = float(i) / N;
      float x = s * u * span * 0.5f;
      float lead = chord * (0.30f + 0.18f * std::sin(u * 2.6f)) * (1 - u * u * 0.6f);
      float trail;
      if (bat) trail = -chord * (0.55f * (1 - u * 0.7f)) - chord * 0.14f * std::fabs(std::sin(u * PI * 3.5f)) * (1 - u);
      else trail = -chord * (0.50f * (1 - u * 0.55f)) - (u > 0.55f ? chord * 0.12f * std::fabs(std::sin(u * PI * 11)) : 0);
      if (i == N) lead = trail + 0.02f;
      m.add({x, 0, lead}, {0, 1, 0}, {u, 0}, {1, u, 0, 0});
      m.add({x, 0, trail}, {0, 1, 0}, {u, 1}, {1, u, 0, 0});
    }
    for (int i = 0; i < N; i++) {
      uint32_t a = base + i * 2;
      if (s > 0) m.quad(a, a + 2, a + 3, a + 1);
      else m.quad(a, a + 1, a + 3, a + 2);
    }
  }
  return m;
}

static Mesh ravenPerchedBody() {
  Mesh m;
  Mesh b = makeSphere(1.0f, 12, 16);
  m.append(b, translate({0, 0.55f, 0}) * rotX(-0.5f) * scale(vec3(0.30f, 0.34f, 0.58f)));
  for (int s = -1; s <= 1; s += 2) {
    m.append(b, translate({s * 0.24f, 0.58f, -0.12f}) * rotX(-0.45f) * scale(vec3(0.07f, 0.24f, 0.60f)));
    buildTube(m, {{s * 0.12f, 0.36f, 0.02f}, {s * 0.13f, 0.16f, 0.07f}, {s * 0.13f, 0.0f, 0.05f}}, [](float) { return 0.035f; }, 5);
    for (int t = -1; t <= 1; t++) buildTube(m, {{s * 0.13f, 0.02f, 0.05f}, {s * 0.13f + t * 0.07f, 0.0f, 0.2f}}, [](float) { return 0.02f; }, 4);
  }
  Mesh tail = makeGrid(5, 3);
  for (auto& v : tail.v) v.p = {v.p.x * (0.18f + v.p.z * 0.3f), 0.38f - v.p.z * 0.28f, -0.4f - v.p.z * 0.55f};
  tail.computeNormals();
  m.append(tail);
  return m;
}
static Mesh ravenHeadMesh() {
  Mesh m;
  m.append(makeSphere(0.185f, 10, 14));
  m.append(makeCylinder(0.085f, 0.005f, 0.30f, 6, false), translate({0, -0.01f, 0.13f}) * rotX(PI / 2));
  for (int s = -1; s <= 1; s += 2) {
    Mesh e = makeSphere(0.028f, 5, 6);
    e.mask(2, 1.0f);
    m.append(e, translate({s * 0.135f, 0.05f, 0.11f}));
  }
  for (int k = 0; k < 5; k++)  // shaggy throat
    m.append(makeCylinder(0.045f, 0.0f, 0.16f, 5, false), translate({(k - 2) * 0.045f, -0.12f, 0.06f}) * rotX(2.5f));
  return m;
}

static Mesh deerMesh() {
  Mesh m;
  const float hip = 1.05f;
  auto tube = [&](std::vector<vec3> p, float r0, float r1, vec4 data, int sides = 8) {
    buildTube(m, p, [=](float u) { return lerpf(r0, r1, u); }, sides, {0, 1, 0}, true, true, data);
  };
  tube({{0, 1.12f, -0.62f}, {0, 1.08f, -0.2f}, {0, 1.14f, 0.25f}, {0, 1.2f, 0.55f}}, 0.26f, 0.27f, {1, 0, 0, 0}, 10);
  tube({{0, 1.22f, 0.48f}, {0, 1.5f, 0.70f}, {0, 1.78f, 0.84f}}, 0.17f, 0.09f, {1, 0, 0, 0});
  tube({{0, 1.80f, 0.80f}, {0, 1.78f, 1.02f}, {0, 1.70f, 1.18f}}, 0.12f, 0.05f, {1, 0, 0, 0});
  for (int s = -1; s <= 1; s += 2) {
    tube({{s * 0.07f, 1.87f, 0.84f}, {s * 0.2f, 1.98f, 0.76f}}, 0.04f, 0.005f, {1, 0, 0, 0}, 5);
    std::vector<vec3> a = {{s * 0.06f, 1.88f, 0.88f}, {s * 0.18f, 2.18f, 0.80f}, {s * 0.34f, 2.38f, 0.66f}, {s * 0.36f, 2.60f, 0.72f}};
    tube(a, 0.028f, 0.008f, {1, 0, 1, 0}, 5);
    tube({a[1], a[1] + vec3(s * 0.04f, 0.22f, 0.22f)}, 0.018f, 0.004f, {1, 0, 1, 0}, 4);
    tube({a[2], a[2] + vec3(s * 0.02f, 0.28f, 0.14f)}, 0.016f, 0.004f, {1, 0, 1, 0}, 4);
    // legs: front pair ids 1,2; back pair 3,4
    float id = s < 0 ? 1.f : 2.f;
    tube({{s * 0.16f, hip + 0.05f, 0.40f}, {s * 0.17f, 0.62f, 0.46f}, {s * 0.17f, 0.30f, 0.43f}, {s * 0.17f, 0.0f, 0.47f}}, 0.09f, 0.032f, {1, id, 0, hip}, 6);
    tube({{s * 0.17f, hip + 0.08f, -0.48f}, {s * 0.18f, 0.66f, -0.36f}, {s * 0.18f, 0.34f, -0.60f}, {s * 0.18f, 0.0f, -0.52f}}, 0.12f, 0.032f, {1, id + 2, 0, hip}, 6);
  }
  tube({{0, 1.18f, -0.64f}, {0, 1.30f, -0.80f}}, 0.07f, 0.015f, {1, 0, 1, 0}, 5);
  return m;
}

static Mesh fishMesh() {
  Mesh m;
  std::vector<vec3> spine;
  for (int i = 0; i <= 14; i++) spine.push_back({0, 0, 0.46f - 0.86f * i / 14.0f});
  buildTube(m, spine, [](float u) { return 0.006f + 0.085f * std::pow(std::sin(std::min(u * 0.86f + 0.07f, 1.0f) * PI), 0.8f) * (1.0f - 0.45f * u); }, 10, {0, 1, 0}, true, true);
  for (auto& v : m.v) {
    v.p.x *= 0.55f;
    v.d = {1, sat((0.15f - v.p.z) * 1.9f), 0, 0};
  }
  auto fin = [&](vec3 a, vec3 b, vec3 c, float wig) {
    Mesh f;
    uint32_t i0 = f.add(a, {1, 0, 0}, {0, 0}), i1 = f.add(b, {1, 0, 0}, {1, 0}), i2 = f.add(c, {1, 0, 0}, {0, 1});
    f.tri(i0, i1, i2);
    for (auto& v : f.v) v.d = {1, sat((0.15f - v.p.z) * 1.9f) + wig, 0, 0};
    m.append(f);
  };
  fin({0, 0.01f, -0.36f}, {0, 0.20f, -0.62f}, {0, 0.0f, -0.47f}, 0.35f);
  fin({0, -0.01f, -0.36f}, {0, 0.0f, -0.47f}, {0, -0.17f, -0.60f}, 0.35f);
  fin({0, 0.07f, 0.08f}, {0, 0.18f, -0.14f}, {0, 0.05f, -0.16f}, 0.0f);
  fin({0, -0.06f, 0.02f}, {0, -0.13f, -0.14f}, {0, -0.05f, -0.14f}, 0.0f);
  for (int s = -1; s <= 1; s += 2) {
    Mesh e = makeSphere(0.017f, 4, 6);
    e.mask(2, 1.0f);
    m.append(e, translate({s * 0.034f, 0.024f, 0.34f}));
  }
  return m;
}

// ------------------------------------------------------------------ the pelican on a bicycle
static void bicycle(Mesh& frame, Mesh& wheel) {
  wheel.append(makeTorus(0.52f, 0.055f, 28, 8), rotZ(PI / 2));
  wheel.append(makeTorus(0.45f, 0.018f, 28, 6), rotZ(PI / 2));
  for (int k = 0; k < 10; k++) wheel.append(makeCylinder(0.012f, 0.012f, 0.46f, 4, false), rotX(TAU * k / 10));
  wheel.append(makeSphere(0.06f, 6, 8));
  auto rod = [&](vec3 a, vec3 b, float r) { buildTube(frame, {a, b}, [r](float) { return r; }, 6, {0, 1, 0}, true, true); };
  vec3 rear(0, 0.56f, -0.72f), front(0, 0.56f, 0.72f), bb(0, 0.46f, -0.05f), seat(0, 1.08f, -0.30f), head(0, 1.16f, 0.50f);
  rod(rear, bb, 0.035f); rod(bb, seat, 0.04f); rod(rear, seat, 0.03f); rod(bb, head, 0.04f); rod(seat, head, 0.035f);
  rod(head, front, 0.035f); rod(head, head + vec3(0, 0.22f, -0.04f), 0.03f);
  rod(head + vec3(-0.34f, 0.24f, -0.06f), head + vec3(0.34f, 0.24f, -0.06f), 0.028f);
  frame.append(makeBox({0.09f, 0.035f, 0.17f}), translate(seat + vec3(0, 0.05f, 0)));
}
static Mesh pelicanMesh() {
  Mesh m;
  Mesh s = makeSphere(1.0f, 14, 18);
  m.append(s, translate({0, 1.50f, -0.26f}) * rotX(-0.45f) * scale(vec3(0.31f, 0.32f, 0.52f)));
  for (int side = -1; side <= 1; side += 2) {  // wings reaching for the handlebar
    buildTube(m, {{side * 0.27f, 1.62f, -0.14f}, {side * 0.40f, 1.45f, 0.15f}, {side * 0.32f, 1.40f, 0.44f}},
              [](float u) { return lerpf(0.14f, 0.045f, u); }, 8, {0, 1, 0}, true, true);
    Mesh e = makeSphere(0.032f, 5, 6);
    e.mask(2, 1.0f);
    m.append(e, translate({side * 0.115f, 2.37f, 0.26f}));
  }
  buildTube(m, {{0, 1.66f, 0.02f}, {0, 1.84f, 0.22f}, {0, 2.02f, 0.14f}, {0, 2.20f, 0.04f}, {0, 2.33f, 0.14f}},
            [](float u) { return lerpf(0.14f, 0.075f, u); }, 10, {0, 0, 1}, false, false);
  m.append(s, translate({0, 2.33f, 0.18f}) * scale(vec3(0.125f, 0.125f, 0.15f)));
  buildTube(m, {{0, 2.34f, 0.26f}, {0, 2.22f, 0.66f}, {0, 2.08f, 1.04f}, {0, 2.00f, 1.14f}},
            [](float u) { return lerpf(0.075f, 0.02f, u); }, 8, {0, 1, 0}, false, true);
  m.append(s, translate({0, 2.12f, 0.58f}) * rotX(0.36f) * scale(vec3(0.07f, 0.13f, 0.40f)));  // the pouch
  m.append(makeCylinder(0.10f, 0.0f, 0.36f, 7, false), translate({0, 1.34f, -0.70f}) * rotX(-1.9f));
  for (int k = 0; k < 3; k++) m.append(makeCylinder(0.03f, 0.0f, 0.2f, 4, false), translate({(k - 1) * 0.04f, 2.44f, 0.12f}) * rotX(-0.9f));
  return m;
}

// ------------------------------------------------------------------ ground of the burnt world
float groundHeight(float x, float z) {
  float h = 0.42f + fbm(vec3(x * 0.045f, 0.3f, z * 0.045f)) * 1.1f + fbm(vec3(x * 0.3f, 2.0f, z * 0.3f)) * 0.22f +
            fbm(vec3(x * 1.4f, 4.0f, z * 1.4f), 3) * 0.05f;
  // the last still pool, where the film began
  float bx = x / 9.5f, bz = (z - 60.0f) / 12.5f;
  h -= 2.2f * std::exp(-(bx * bx + bz * bz) * (bx * bx + bz * bz) * 1.3f);
  // keep the egg's patch flat
  float e = std::exp(-((x + 12.5f) * (x + 12.5f) + (z - 50.0f) * (z - 50.0f)) / 14.0f);
  h = lerpf(h, 0.35f + fbm(vec3(x * 0.8f, 7.0f, z * 0.8f), 3) * 0.12f, e);
  // heaps where things burned down
  h += std::max(0.0f, fbm(vec3(x * 0.016f, 9.0f, z * 0.016f))) * 6.0f * smooth(50, 110, std::sqrt(x * x + z * z));
  return h;
}
static Mesh groundMesh(float cx, float cz, float half, int n) {
  Mesh m;
  for (int j = 0; j <= n; j++)
    for (int i = 0; i <= n; i++) {
      float x = cx + (float(i) / n * 2 - 1) * half, z = cz + (float(j) / n * 2 - 1) * half;
      float e = std::max(0.02f, half / n * 0.7f);
      float y = groundHeight(x, z);
      vec3 nn(groundHeight(x - e, z) - groundHeight(x + e, z), 2 * e, groundHeight(x, z - e) - groundHeight(x, z + e));
      m.add({x, y, z}, normalize(nn), {x, z});
    }
  for (int j = 0; j < n; j++)
    for (int i = 0; i < n; i++) {
      uint32_t a = j * (n + 1) + i, b = a + n + 1;
      m.quad(a, b, b + 1, a + 1);
    }
  return m;
}

// ------------------------------------------------------------------ build all
static void upload(FracturedModel& fm, const std::vector<Piece>& p) {
  for (auto& pc : p) {
    GpuMesh* g = new GpuMesh();
    g->upload(pc.mesh);
    fm.mesh.push_back(g);
    fm.center.push_back(pc.center);
  }
}

void Assets::build() {
  auto sculpt = [](const char* key, const SdfFn& f, vec3 lo, vec3 hi, float voxel, float ao = 0) {
    return cachedMesh(key, [&] {
      SdfOpts o;
      o.voxel = voxel;
      o.aoDist = ao;
      return surfaceNets(f, lo, hi, o);
    });
  };
  bodyRaised.upload(sculpt("king_raised_v2", [](vec3 p) { return kingBodySdf(p, 0); }, {-19, -16, -11}, {19, 39, 13}, 0.40f, 3.0f));
  bodyBroken.upload(sculpt("king_broken_v2", [](vec3 p) { return kingBodySdf(p, 1); }, {-18, -16, -11}, {18, 39, 15}, 0.45f, 3.0f));
  bodyCalm.upload(sculpt("king_calm_v2", [](vec3 p) { return kingBodySdf(p, 2); }, {-17, -16, -11}, {17, 39, 12}, 0.42f, 3.0f));
  kingHead.upload(sculpt("king_head_v1", [](vec3 p) { return kingHeadSdf(p, false); }, {-6, -12, -6.5f}, {6, 8.5f, 6.5f}, 0.13f, 1.2f));
  kingHeadBroken.upload(sculpt("king_head_b_v1", [](vec3 p) { return kingHeadSdf(p, true); }, {-6, -12, -6.5f}, {6, 8.5f, 6.5f}, 0.16f, 1.2f));
  sword.upload(cachedMesh("sword_v1", sculptSword));

  templeBase.upload(sculpt(
      "temple_base_v1",
      [](vec3 p) {
        float d = std::min(sdCylY(p, 31, -9, 1.0f), std::min(sdCylY(p, 28.5f, 1.0f, 2.4f), sdCylY(p, 26, 2.4f, 3.8f)));
        float ang = std::atan2(p.z, p.x);
        d = std::max(d, -sdBox(vec3(std::remainder(ang, TAU / 36) * 30.0f, p.y + 3.0f, std::sqrt(p.x * p.x + p.z * p.z) - 31.0f), {1.4f, 2.6f, 0.9f}, 0.4f));
        d = std::max(d, -sdSphere(p - vec3(24, 2, 18), 7.0f) - fbm(p * 0.4f) * 3.0f);
        return d + erosion(p * 1.2f) * 0.3f;
      },
      {-32, -9, -32}, {32, 5, 32}, 0.45f));
  templeDrum.upload(sculpt("temple_drum_v1", templeDrumSdf, {-20, 3, -20}, {20, 23.5f, 20}, 0.30f, 2.0f));
  {
    auto pieces = cachedPieces("dome_v1", [] {
      std::vector<vec3> seeds;
      Rng g(41);
      for (int ring = 0; ring < 4; ring++) {
        int n = ring == 0 ? 14 : ring == 1 ? 12 : ring == 2 ? 9 : 5;
        float el = 0.16f + ring * 0.36f;
        for (int i = 0; i < n; i++) {
          float a = TAU * (i + g.f(-0.25f, 0.25f)) / n + ring * 0.37f, e = el + g.f(-0.09f, 0.09f);
          seeds.push_back(vec3(std::cos(a) * std::cos(e), std::sin(e), std::sin(a) * std::cos(e)) * 17.6f + vec3(0, 22, 0));
        }
      }
      seeds.push_back({0, 43, 0});
      SdfOpts o;
      o.voxel = 0.30f;
      o.aoDist = 2.0f;
      return fracture([](vec3 p) { return std::min(domeSdf(p), domeFinial(p)); }, {-19.5f, 21.5f, -19.5f}, {19.5f, 46.5f, 19.5f}, seeds, o, 1.1f);
    });
    ::upload(dome, pieces);
  }

  column.upload(sculpt("column_v1", [](vec3 p) { return columnSdf(p, 24, true, false); }, {-2.8f, -8, -2.8f}, {2.8f, 25.5f, 2.8f}, 0.14f, 0.9f));
  columnBroken.upload(sculpt("column_broken_v1", [](vec3 p) { return columnSdf(p, 17, false, true); }, {-2.8f, -8, -2.8f}, {2.8f, 20, 2.8f}, 0.14f, 0.9f));
  columnStump.upload(sculpt("column_stump_v1", [](vec3 p) { return columnSdf(p, 8, false, true); }, {-2.8f, -8, -2.8f}, {2.8f, 11, 2.8f}, 0.14f, 0.9f));
  {
    auto pieces = cachedPieces("column_pieces_v1", [] {
      std::vector<vec3> seeds;
      Rng g(77);
      for (int i = 0; i < 16; i++) seeds.push_back({g.f(-1.3f, 1.3f), 0.5f + i * 1.55f + g.f(-0.5f, 0.5f), g.f(-1.3f, 1.3f)});
      seeds.push_back({0, -5, 0});
      SdfOpts o;
      o.voxel = 0.2f;
      o.aoDist = 0.9f;
      return fracture([](vec3 p) { return columnSdf(p, 24, true, false); }, {-2.8f, -8, -2.8f}, {2.8f, 25.5f, 2.8f}, seeds, o, 0.55f);
    });
    ::upload(columnPieces, pieces);
  }
  arch.upload(sculpt("arch_v1", archSdf, {-13, -8, -3}, {13, 30, 3}, 0.22f, 1.5f));
  wall.upload(sculpt("wall_v1", wallSdf, {-15, -8, -2}, {15, 17, 2}, 0.20f, 1.2f));
  for (int k = 0; k < 4; k++)
    rock[k].upload(sculpt(("rock_v1_" + std::to_string(k)).c_str(),
                          [k](vec3 p) {
                            vec3 q = p + vec3(k * 11.0f);
                            float d = sdBox(p, {0.75f + 0.12f * k, 0.55f, 0.7f}, 0.28f);
                            d += fbm(q * 1.6f) * 0.45f + fbm(q * 5.0f, 3) * 0.08f;
                            d = std::max(d, dot(p, normalize(vec3(1, 0.6f - 0.3f * k, 0.4f))) - 0.65f);
                            return d;
                          },
                          {-1.6f, -1.2f, -1.4f}, {1.6f, 1.2f, 1.4f}, 0.075f));

  for (int v = 0; v < 3; v++) {
    Mesh cap, stem;
    mushroomMesh(v, cap, stem);
    mushCap[v].upload(cap);
    mushStem[v].upload(stem);
    Mesh wood, leaves;
    mangroveMesh(v, wood, leaves);
    mangrove[v].upload(wood);
    mangroveLeaves[v].upload(leaves);
  }

  plank.upload(makeBox({0.5f, 0.07f, 0.28f}));
  {
    Mesh f;
    f.append(makeCylinder(0.62f, 0.12f, 0.45f, 10), translate({0, 0.55f, 0}));
    f.append(makeTorus(0.52f, 0.06f, 20, 6), translate({0, 0.55f, 0}));
    f.append(makeTorus(0.46f, 0.07f, 20, 6), translate({0, -0.55f, 0}));
    f.append(makeCylinder(0.10f, 0.42f, 0.3f, 10), translate({0, -0.86f, 0}));
    for (int k = 0; k < 6; k++) {
      float a = TAU * k / 6;
      buildTube(f, {{std::cos(a) * 0.46f, -0.55f, std::sin(a) * 0.46f}, {std::cos(a) * 0.60f, 0, std::sin(a) * 0.60f},
                    {std::cos(a) * 0.50f, 0.55f, std::sin(a) * 0.50f}},
                [](float) { return 0.045f; }, 5);
    }
    f.append(makeTorus(0.16f, 0.035f, 12, 6), translate({0, 1.1f, 0}) * rotX(PI / 2));
    lanternFrame.upload(f);
    Mesh gl = makeSphere(0.4f, 10, 14);
    gl.transform(scale(vec3(1, 1.2f, 1)));
    lanternGlass.upload(gl);
  }
  unitSphere.upload(makeSphere(1.0f, 24, 36));
  unitCyl.upload(makeCylinder(1, 1, 1, 10, true));
  unitBox.upload(makeBox({1, 1, 1}));

  // distant silhouettes
  farTower[0].upload(sculpt("far_tower_v1", [](vec3 p) {
    float d = sdCylY(p, 9.0f - p.y * 0.04f, -10, 78);
    d = std::min(d, sdCylY(p, 12, 52, 56));
    d = std::min(d, sdCylY(p, 12, 74, 77));
    for (int k = 0; k < 5; k++) d = std::max(d, -sdBox(p - vec3(0, 14.0f + k * 12, 0), {2.0f, 4.0f, 20}, 1.5f));
    d = std::max(d, p.y - 72 - fbm(p * 0.09f) * 22 - p.x * 0.7f);
    return d + fbm(p * 0.14f) * 2.2f;
  }, {-14, -10, -14}, {14, 90, 14}, 0.9f));
  farTower[1].upload(sculpt("far_arches_v1", [](vec3 p) {
    float d = sdBox(p - vec3(0, 14, 0), {52, 26, 5}, 1.0f);
    for (int k = -3; k <= 3; k++) {
      vec3 w = p - vec3(k * 14.5f, 10, 0);
      d = std::max(d, -std::min(sdBox(w - vec3(0, -8, 0), {5, 14, 12}), std::max(length(vec2(w.x, w.y - 6)) - 5.0f, std::fabs(w.z) - 12)));
    }
    d = std::max(d, p.y - 31 - fbm(vec3(p.x * 0.05f, 0, 0)) * 30);
    return d + fbm(p * 0.16f) * 2.0f;
  }, {-55, -12, -7}, {55, 48, 7}, 0.8f));
  farTower[2].upload(sculpt("far_obelisk_v1", [](vec3 p) {
    float w = 6.5f - p.y * 0.055f;
    float d = sdBox(p - vec3(0, 40, 0), {w, 52, w}, 0.5f);
    d = std::max(d, p.y - 84 + (std::fabs(p.x) + std::fabs(p.z)) * 2.0f);
    d = std::min(d, sdBox(p - vec3(0, -2, 0), {13, 9, 13}, 1.0f));
    return d + fbm(p * 0.2f) * 1.4f;
  }, {-15, -12, -15}, {15, 92, 15}, 0.7f));
  {
    Mesh m;
    const int N = 1400;
    for (int layer = 0; layer < 2; layer++) {
      float R = layer ? 2100.0f : 1500.0f;
      uint32_t base = uint32_t(m.v.size());
      for (int i = 0; i <= N; i++) {
        float a = TAU * i / N;
        vec3 d(std::cos(a), 0, std::sin(a));
        float h = (layer ? 120.0f : 52.0f) * (0.45f + std::fabs(fbm(d * (layer ? 5.0f : 9.0f), 5)) * 1.9f) +
                  (layer ? 0 : 14.0f * std::max(0.0f, fbm(d * 70.0f, 3)) * 2);
        m.add(d * R + vec3(0, -30, 0), -d);
        m.add(d * R + vec3(0, h, 0), -d);
      }
      for (int i = 0; i < N; i++) {
        uint32_t a = base + i * 2;
        m.quad(a, a + 2, a + 3, a + 1);
      }
    }
    farRidge.upload(m);
  }

  {
    auto pieces = cachedPieces("moon_v2", [] {
      std::vector<vec3> seeds;
      Rng g(5);
      // a few big slabs on one side, splinters round the wound
      for (int i = 0; i < 6; i++) {
        float a = TAU * i / 6;
        seeds.push_back(vec3(std::cos(a) * 0.65f - 0.3f, std::sin(a) * 0.65f, g.f(-0.2f, 0.5f)));
      }
      seeds.push_back({-0.25f, 0.05f, 0.55f});
      for (int i = 0; i < 17; i++) seeds.push_back(vec3(0.42f, 0.28f, 0.45f) + g.ball() * 0.55f);
      for (int i = 0; i < 4; i++) seeds.push_back(g.dir() * 0.7f + vec3(0, 0, -0.3f));
      SdfOpts o;
      o.voxel = 0.022f;
      o.aoDist = 0.1f;
      o.data = [](vec3 p, vec3) { return vec4(-1, length(p) < 0.975f ? 1.0f : 0.0f, 0, 0); };
      return fracture([](vec3 p) { return sdSphere(p, 1.0f) + fbm(p * 5.0f) * 0.025f; }, vec3(-1.05f), vec3(1.05f), seeds, o, 0.12f);
    });
    ::upload(moon, pieces);
  }
  moonRock.upload(sculpt("moonrock_v1", [](vec3 p) { return sdSphere(p, 0.8f) + fbm(p * 2.4f) * 0.55f; }, vec3(-1.3f), vec3(1.3f), 0.16f));

  bat.upload(wingedMesh(2.4f, 0.75f, true));
  ravenFly.upload(wingedMesh(2.9f, 1.0f, false));
  ravenBody.upload(ravenPerchedBody());
  ravenHead.upload(ravenHeadMesh());
  deer.upload(deerMesh());
  fish.upload(fishMesh());
  {
    Mesh fr, wh;
    bicycle(fr, wh);
    bikeFrame.upload(fr);
    bikeWheel.upload(wh);
    pelican.upload(pelicanMesh());
    limb.upload(makeCylinder(1, 0.8f, 1, 6, true));
  }
  ground.upload(cachedMesh("ground_far_v2", [] { return groundMesh(0, 0, 700, 640); }));
  groundNear.upload(cachedMesh("ground_near_v2", [] {
    Mesh m = groundMesh(-7, 56, 16, 640);
    for (auto& v : m.v) v.p.y += 0.012f;
    return m;
  }));
}
