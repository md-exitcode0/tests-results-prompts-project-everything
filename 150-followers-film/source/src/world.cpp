#include "world.h"

const vec3 MOON_DIR = normalize(vec3(-0.66f, 0.46f, 0.34f));

static float ridged(float x, float z, int oct) {
  float sum = 0, amp = 0.5f, w = 1.0f;
  for (int i = 0; i < oct; i++) {
    float n = 1.0f - std::fabs(vnoise({x, 0.37f + i * 3.1f, z}));
    n = n * n;
    sum += n * amp * w;
    w = sat(n * 1.8f);
    x = x * 2.07f + 13.1f;
    z = z * 2.07f + 5.7f;
    amp *= 0.52f;
  }
  return sum;
}

static float heightRaw(float x, float z) {
  float r = std::sqrt(x * x + z * z);
  float th = std::atan2(x, z);  // 0 faces south, the side of the trail
  float wx = x + 11.0f * fbm({x * 0.021f, 1.3f, z * 0.021f}, 3);
  float wz = z + 11.0f * fbm({x * 0.021f, 8.9f, z * 0.021f}, 3);

  // a ridge: the summit stretches east and west, and drops faster behind
  float re = std::sqrt(x * x * 0.42f + (z > 0 ? z * z : z * z * 1.5f));
  float base = SUMMIT_Y * std::exp(-std::pow(re / 74.0f, 1.38f));
  float buttress = std::cos(th * 5.0f + 0.6f + 2.6f * fbm({x * 0.014f, 4.0f, z * 0.014f}, 3));
  float h = base * (1.0f + 0.17f * buttress * smooth(14.0f, 55.0f, r));
  h += (ridged(wx * 0.034f, wz * 0.034f, 5) - 0.52f) * 17.0f * smooth(7.0f, 34.0f, r);
  h += fbm({x * 0.19f, 2.0f, z * 0.19f}, 4) * 1.7f * smooth(5.0f, 13.0f, r);

  // neighbouring ranges, kept lower than our summit
  float far = ridged(x * 0.0068f + 5.2f, z * 0.0068f + 2.4f, 6);
  float valley = 1.0f - 0.92f * smooth(0.45f, 0.88f, std::cos(th));  // open to the south, where we look from
  h += std::pow(far, 1.7f) * 78.0f * smooth(150.0f, 300.0f, r) * (1.0f - 0.35f * smooth(600.0f, 900.0f, r)) * valley;

  // crags around the top
  h += (ridged(x * 0.15f + 3.0f, z * 0.15f, 4) - 0.55f) * 4.2f * smooth(3.0f, 8.0f, r) * (1.0f - smooth(24.0f, 46.0f, r));

  // a wide shoulder of snow on top: the camp, and room for a ring of friends around the fire
  float top = SUMMIT_Y - r * r * 0.012f + fbm({x * 0.9f, 6.0f, z * 0.9f}, 3) * 0.22f * smooth(1.6f, 3.0f, r);
  float across = std::sqrt(x * x / 3.1f + z * z);  // stretched east and west like the ridge
  return lerpf(top, h, smooth(9.2f, 15.5f, across));
}

float heightAt(float x, float z) {
  float h = heightRaw(x, z);
  float r = std::sqrt(x * x + z * z);

  // rock bands: ledges and risers stepping across the flanks
  float mask = smooth(9.0f, 18.0f, r) * (1.0f - smooth(140.0f, 185.0f, r)) * smooth(-0.22f, 0.18f, fbm({x * 0.028f, 3.0f, z * 0.028f}, 3));
  if (mask > 0) {
    float v = (h + 4.0f * fbm({x * 0.042f, 7.0f, z * 0.042f}, 3)) / 7.0f;
    float f = v - std::floor(v);
    h += (smooth(0.30f, 0.70f, f) - f) * 4.4f * mask;
  }
  // drifts carved by the wind
  float drift = 0.5f + 0.5f * std::sin(x * 1.5f + z * 0.5f + 5.0f * fbm({x * 0.10f, 5.0f, z * 0.10f}, 2));
  h += 0.26f * drift * drift * smooth(9.0f, 19.0f, r) * (1.0f - smooth(110.0f, 150.0f, r));

  // the bed of the lake
  float qx = (x - LAKE_X) / LAKE_RX, qz = (z - LAKE_Z) / LAKE_RZ;
  float q = std::sqrt(qx * qx + qz * qz);
  if (q < 1.7f) {
    q += 0.16f * fbm({x * 0.06f, 2.0f, z * 0.06f}, 3);
    h = lerpf(std::min(h, LAKE_Y - 1.5f), h, smooth(0.92f, 1.45f, q));
  }
  return h;
}

vec3 normalAt(float x, float z, float e) {
  float hx = heightAt(x + e, z) - heightAt(x - e, z);
  float hz = heightAt(x, z + e) - heightAt(x, z - e);
  return normalize({-hx, 2 * e, -hz});
}

// ---------------------------------------------------------------- small meshes
static void addTri(MeshData& m, vec3 a, vec3 b, vec3 c, float mat) {
  vec3 n = normalize(cross(b - a, c - a));
  uint32_t k = uint32_t(m.v.size());
  m.v.push_back({a, n, mat});
  m.v.push_back({b, n, mat});
  m.v.push_back({c, n, mat});
  m.i.insert(m.i.end(), {k, k + 1, k + 2});
}
// frustum between y0 (radius r0) and y1 (radius r1)
static void addCone(MeshData& m, float y0, float r0, float y1, float r1, int seg, float mat, float jag = 0) {
  Rng rng(uint32_t(y0 * 97 + r0 * 131 + 7));
  std::vector<float> j(seg);
  for (float& v : j) v = 1.0f + rng.f(-jag, jag);
  for (int s = 0; s < seg; s++) {
    float a0 = TAU * s / seg, a1 = TAU * (s + 1) / seg;
    float q0 = j[s], q1 = j[(s + 1) % seg];
    vec3 b0(std::cos(a0) * r0 * q0, y0, std::sin(a0) * r0 * q0), b1(std::cos(a1) * r0 * q1, y0, std::sin(a1) * r0 * q1);
    vec3 t0(std::cos(a0) * r1, y1, std::sin(a0) * r1), t1(std::cos(a1) * r1, y1, std::sin(a1) * r1);
    addTri(m, b0, t0, b1, mat);
    if (r1 > 0.001f) addTri(m, b1, t0, t1, mat);
  }
}
static void addBlob(MeshData& m, vec3 c, vec3 rad, int lat, int lon, float mat, float rough, uint32_t seed) {
  auto pt = [&](int a, int b) {
    float th = PI * a / lat, ph = TAU * (b % lon) / lon;
    vec3 d(std::sin(th) * std::cos(ph), std::cos(th), std::sin(th) * std::sin(ph));
    float k = 1.0f + rough * vnoise(d * 2.3f + vec3(float(seed), 0, 0));
    return c + d * rad * k;
  };
  for (int a = 0; a < lat; a++)
    for (int b = 0; b < lon; b++) {
      if (a > 0) addTri(m, pt(a, b), pt(a, b + 1), pt(a + 1, b + 1), mat);
      if (a < lat - 1) addTri(m, pt(a, b), pt(a + 1, b + 1), pt(a + 1, b), mat);
    }
}

// ---------------------------------------------------------------- build
void World::build() {
  // ---- trail: switchbacks up the south face ----
  std::vector<vec3> pts;
  const int NP = 90;
  for (int i = 0; i <= NP; i++) {
    float u = float(i) / NP;
    float z = lerpf(104.0f, 3.2f, std::pow(u, 0.92f));
    float x = 27.0f * std::pow(1 - u, 0.62f) * std::sin(u * TAU * 2.6f) + 2.5f * (1 - u) * std::sin(u * 31.0f);
    x += 1.6f * smooth(0.86f, 1.0f, u);
    pts.push_back({x, heightAt(x, z), z});
  }
  trail = Path(pts);
  for (vec3& p : trail.samp) p.y = heightAt(p.x, p.z) + 0.1f;
  trail.len[0] = 0;
  for (size_t i = 1; i < trail.samp.size(); i++) trail.len[i] = trail.len[i - 1] + length(trail.samp[i] - trail.samp[i - 1]);
  fire = {0, heightAt(0, 0), 0};

  trailTex.assign(size_t(TRAIL_TEX) * TRAIL_TEX, vec4(16.0f, 0, 0, 0));
  const float texel = 2 * TRAIL_HALF / TRAIL_TEX;
  for (float s = 0; s < trail.total(); s += texel * 0.6f) {
    vec3 p = trail.at(s);
    vec3 tg = trail.tangent(s);
    int cx = int((p.x + TRAIL_HALF) / texel), cz = int((p.z + TRAIL_HALF) / texel), R = int(4.0f / texel);
    for (int z = std::max(0, cz - R); z <= std::min(TRAIL_TEX - 1, cz + R); z++)
      for (int x = std::max(0, cx - R); x <= std::min(TRAIL_TEX - 1, cx + R); x++) {
        float wx = (x + 0.5f) * texel - TRAIL_HALF, wz = (z + 0.5f) * texel - TRAIL_HALF;
        float d = std::sqrt((wx - p.x) * (wx - p.x) + (wz - p.z) * (wz - p.z));
        vec4& t = trailTex[size_t(z) * TRAIL_TEX + x];
        if (d < t.x) {
          float side = (wx - p.x) * tg.z - (wz - p.z) * tg.x;
          t = vec4(d, s, side, 0);
        }
      }
  }
  auto nearTrail = [&](float x, float z) {
    if (std::fabs(x) >= TRAIL_HALF - 1 || std::fabs(z) >= TRAIL_HALF - 1) return 16.0f;
    return trailTex[size_t((z + TRAIL_HALF) / texel) * TRAIL_TEX + size_t((x + TRAIL_HALF) / texel)].x;
  };
  auto lakeQ = [](float x, float z) { return std::hypot((x - LAKE_X) / LAKE_RX, (z - LAKE_Z) / LAKE_RZ); };

  // the skyline as the lake sees it, for its reflection
  horizon.assign(720, 0.0f);
  parallelFor(720, [&](int i) {
    float a = TAU * i / 720 - PI;
    float best = 0.0f;
    for (float d = 20.0f; d < 700.0f; d *= 1.03f) {
      float x = LAKE_X + std::sin(a) * d, z = LAKE_Z + std::cos(a) * d;
      best = std::max(best, (heightAt(x, z) - LAKE_Y) / d);
    }
    horizon[i] = best;
  });

  // ---- terrain: a polar grid, fine at the summit and coarse far away ----
  const int NT = 960, NR = 720;
  const float RMAX = 950.0f, K = 4.1f;
  terrain.v.resize(size_t(NT) * (NR + 1));
  parallelFor(NR + 1, [&](int ir) {
    float u = float(ir) / NR;
    float r = RMAX * (std::exp(K * u) - 1) / (std::exp(K) - 1);
    for (int it = 0; it < NT; it++) {
      float a = TAU * it / NT;
      float x = std::sin(a) * r, z = std::cos(a) * r;
      vec3 p(x, heightAt(x, z), z);
      vec3 n = normalAt(x, z, 0.25f + r * 0.004f);
      // moon shadow, marched once because neither moon nor mountain moves
      float vis = 1.0f, t = 0.8f;
      while (t < 220.0f) {
        vec3 q = p + MOON_DIR * t;
        if (q.y > 118.0f) break;
        float gap = q.y - heightAt(q.x, q.z);
        vis = std::min(vis, sat(0.5f + gap / (0.07f * t + 0.3f)));
        if (vis <= 0) break;
        t += std::max(0.9f, t * 0.09f);
      }
      terrain.v[size_t(ir) * NT + it] = {p, n, vis};
    }
  });
  for (int ir = 0; ir < NR; ir++)
    for (int it = 0; it < NT; it++) {
      uint32_t a = ir * NT + it, b = ir * NT + (it + 1) % NT, c = a + NT, d = b + NT;
      terrain.i.insert(terrain.i.end(), {a, c, b, b, c, d});
    }

  // ---- conifer ----
  addCone(tree, -0.2f, 0.09f, 0.5f, 0.07f, 6, 1);
  addCone(tree, 0.35f, 0.62f, 1.35f, 0.0f, 9, 0, 0.18f);
  addCone(tree, 0.85f, 0.50f, 1.85f, 0.0f, 9, 0, 0.18f);
  addCone(tree, 1.35f, 0.37f, 2.45f, 0.0f, 8, 0, 0.18f);
  Rng rng(4711);
  for (int tries = 0; tries < 150000 && trees.size() < 12000; tries++) {
    float a = rng.f(0, TAU), r = 28.0f + std::pow(rng.f(), 0.75f) * 175.0f;
    float x = std::sin(a) * r, z = std::cos(a) * r;
    float h = heightAt(x, z);
    if (h > 60.0f + 10.0f * vnoise({x * 0.07f, 0, z * 0.07f})) continue;
    if (normalAt(x, z, 0.8f).y < 0.66f) continue;
    if (fbm({x * 0.045f, 9.0f, z * 0.045f}, 3) < -0.02f) continue;
    if (nearTrail(x, z) < 3.2f) continue;
    if (lakeQ(x, z) < 1.18f || h < LAKE_Y + 0.4f) continue;
    float s = rng.f(0.75f, 1.65f) * (1.0f - 0.42f * smooth(34.0f, 66.0f, h));
    trees.push_back({vec4(x, h - 0.15f, z, s), vec4(rng.f(0, TAU), rng.f(), 0, 0)});
  }
  // the dense pine belt around the foot of the mountain and the lake shore
  size_t belt = trees.size() + 7000;
  for (int tries = 0; tries < 80000 && trees.size() < belt; tries++) {
    float x = rng.f(-190.0f, 190.0f), z = rng.f(60.0f, 232.0f);
    float q = lakeQ(x, z), h = heightAt(x, z);
    if (q < 1.14f || h < LAKE_Y + 0.4f || h > 34.0f + 8.0f * vnoise({x * 0.09f, 1, z * 0.09f})) continue;
    if (nearTrail(x, z) < 3.4f || normalAt(x, z, 0.8f).y < 0.60f) continue;
    trees.push_back({vec4(x, h - 0.2f, z, rng.f(0.9f, 2.3f)), vec4(rng.f(0, TAU), rng.f(), 0, 0)});
  }

  // ---- base camp: a few lit tents beside the start of the trail ----
  {
    vec3 a(-1.15f, 0, -1.5f), b(1.15f, 0, -1.5f), c(0, 1.35f, -1.35f), d(-1.15f, 0, 1.5f), e(1.15f, 0, 1.5f), f(0, 1.35f, 1.35f);
    addTri(tent, a, c, b, 6);  // door end
    addTri(tent, d, e, f, 5);
    addTri(tent, a, d, f, 5);
    addTri(tent, a, f, c, 5);
    addTri(tent, b, c, f, 5);
    addTri(tent, b, f, e, 5);
    const float at[14] = {0.020f, 0.034f, 0.052f, 0.062f, 0.082f, 0.095f, 0.118f, 0.150f, 0.172f, 0.222f, 0.262f, 0.455f, 0.478f, 0.760f};
    const float side[14] = {-4.6f, 5.4f, -7.2f, 6.0f, -5.2f, -9.0f, 5.6f, -6.4f, 5.0f, -5.0f, 5.8f, 4.6f, -4.8f, 4.4f};
    for (int i = 0; i < 14; i++) {
      float s = at[i] * trail.total();
      vec3 p = trail.at(s);
      vec3 n = normalize(cross(trail.tangent(s), {0, 1, 0}));
      p += n * side[i];
      p.y = heightAt(p.x, p.z) - 0.12f;
      tents.push_back({vec4(p, i % 2 ? 1.05f : 1.3f), vec4(hash1(i + 40) * TAU, hash1(i + 60), 0, 0)});
    }
    // no tree grows through a tent
    std::vector<Inst> keep;
    for (const Inst& t : trees) {
      bool clash = false;
      for (const Inst& q : tents)
        if (std::hypot(t.posScale.x - q.posScale.x, t.posScale.z - q.posScale.z) < 3.4f) clash = true;
      if (!clash) keep.push_back(t);
    }
    trees.swap(keep);
  }

  // ---- camp: logs leaning into the fire, a ring of stones ----
  addCone(log, 0.0f, 0.17f, 1.9f, 0.13f, 8, 2);
  addCone(log, 1.9f, 0.13f, 1.95f, 0.0f, 8, 2);
  for (int i = 0; i < 7; i++) {
    float a = TAU * i / 7 + 0.3f;
    logs.push_back({vec4(fire.x + std::cos(a) * 1.15f, fire.y + 0.05f, fire.z + std::sin(a) * 1.15f, 1.0f), vec4(a, rng.f(), 0.98f, 0)});
  }
  addBlob(stone, {0, 0, 0}, {0.34f, 0.24f, 0.30f}, 5, 7, 3, 0.35f, 5);
  for (int i = 0; i < 13; i++) {
    float a = TAU * i / 13;
    float x = fire.x + std::cos(a) * 1.55f, z = fire.z + std::sin(a) * 1.55f;
    stones.push_back({vec4(x, heightAt(x, z) + 0.08f, z, rng.f(0.8f, 1.25f)), vec4(rng.f(0, TAU), rng.f(), 0, 0)});
  }

  // boulders and slabs breaking through the snow near the camp
  Rng br(99);
  for (int i = 0; i < 150; i++) {
    float a = br.f(0, TAU), r = br.f(3.4f, 19.0f);
    float x = std::sin(a) * r, z = std::cos(a) * r;
    float tx = (x + TRAIL_HALF) / texel, tz = (z + TRAIL_HALF) / texel;
    if (trailTex[size_t(tz) * TRAIL_TEX + size_t(tx)].x < 1.5f) continue;
    float s = std::pow(br.f(), 2.2f) * 3.4f + 0.45f;
    // nothing big where people sit or where the camera circles them
    float across = std::sqrt(x * x / 3.1f + z * z);
    if (across < 10.5f) s = std::min(s, 0.55f);
    else if (across < 15.0f) s = std::min(s, 1.1f);
    stones.push_back({vec4(x, heightAt(x, z) - 0.04f * s, z, s), vec4(br.f(0, TAU), br.f(), 0, 0)});
  }

  Rng rr(515);
  for (int i = 0, placed = 0; i < 9000 && placed < 700; i++) {
    float a = rr.f(0, TAU), r = rr.f(19.0f, 118.0f);
    float x = std::sin(a) * r, z = std::cos(a) * r;
    if (normalAt(x, z, 0.9f).y > 0.74f || nearTrail(x, z) < 3.0f || lakeQ(x, z) < 1.2f) continue;
    float s = std::pow(rr.f(), 2.4f) * 5.0f + 0.9f;
    stones.push_back({vec4(x, heightAt(x, z) - 0.07f * s, z, s), vec4(rr.f(0, TAU), rr.f(), 0, 0)});
    placed++;
  }

  // ---- cornices: curled snow lips along the summit ridge ----
  {
    const float sec[7][2] = {{-0.5f, -0.10f}, {0.5f, 0.42f}, {1.45f, 0.46f}, {2.15f, 0.12f}, {2.12f, -0.34f}, {1.45f, -0.30f}, {0.55f, -1.05f}};
    for (int side = -1; side <= 1; side += 2) {
      std::vector<std::vector<vec3>> rings;
      for (float ax = 17.0f; ax <= 56.0f; ax += 0.55f) {
        float x = side * ax, best = -1e9f, bz = 0;
        for (float z = -9.0f; z <= 9.0f; z += 0.35f) {
          float h = heightAt(x, z);
          if (h > best) { best = h; bz = z; }
        }
        float w = (0.75f + 0.75f * fbm({x * 0.23f, 4.4f, 0}, 3)) * smooth(17.0f, 21.0f, ax) * (1 - smooth(46.0f, 56.0f, ax));
        std::vector<vec3> ring;
        for (int k = 0; k < 7; k++) ring.push_back({x, best + sec[k][1] * w * 1.35f - 0.1f, bz + sec[k][0] * w * 1.35f});
        rings.push_back(ring);
      }
      for (size_t i = 0; i + 1 < rings.size(); i++)
        for (int k = 0; k + 1 < 7; k++) {
          vec3 a = rings[i][k], b = rings[i + 1][k], c = rings[i][k + 1], d = rings[i + 1][k + 1];
          if (side < 0) std::swap(a, b), std::swap(c, d);
          addTri(cornice, a, c, b, 7);
          addTri(cornice, b, c, d, 7);
        }
    }
  }

  // ---- pennants at every camp, prayer flags on the summit ----
  addCone(pole, -0.2f, 0.05f, 3.2f, 0.035f, 6, 8);
  addBlob(pole, {0, 3.26f, 0}, {0.09f, 0.09f, 0.09f}, 4, 6, 8, 0.0f, 3);
  for (int k = 0; k < 7; k++) {  // a swallow-tail flag, cut in strips so it can ripple
    float u0 = k / 7.0f, u1 = (k + 1) / 7.0f;
    auto top = [](float u) { return vec3(u * 1.35f, 3.12f - u * 0.20f, 0); };
    auto bot = [](float u) { return vec3(u * 1.35f, 2.40f + u * 0.22f, 0); };
    addTri(flag, top(u0), bot(u0), top(u1), 9);
    addTri(flag, top(u1), bot(u0), bot(u1), 9);
  }
  {
    const float camps[7] = {0.040f, 0.105f, 0.255f, 0.400f, 0.540f, 0.700f, 0.865f};
    Rng pr(77);
    for (int c = 0; c < 7; c++)
      for (int k = 0; k < 3; k++) {
        float s = camps[c] * trail.total() + (k - 1) * 3.4f;
        vec3 p = trail.at(s);
        vec3 n = normalize(cross(trail.tangent(s), {0, 1, 0}));
        p += n * ((k + c) % 2 ? 1.9f : -1.9f);
        p.y = heightAt(p.x, p.z);
        Inst I{vec4(p, pr.f(0.85f, 1.15f)), vec4(pr.f(-0.5f, 0.5f), float((c + k) % 5) / 5.0f + 0.05f, 0, 0)};
        poles.push_back(I);
        flags.push_back(I);
      }
    // two lines of prayer flags strung from a mast behind the fire
    vec3 mast(-3.0f, heightAt(-3.0f, -13.0f), -13.0f);
    poles.push_back({vec4(mast, 1.7f), vec4(0, 0, 0, 0)});
    for (int line = 0; line < 2; line++) {
      float ex = line ? 13.0f : -19.0f, ez = line ? -11.0f : -9.0f;
      vec3 a = mast + vec3(0, 5.3f, 0), b(ex, heightAt(ex, ez) + 0.6f, ez);
      for (int k = 1; k < 17; k++) {
        float u = k / 17.0f;
        vec3 p = lerp(a, b, u) - vec3(0, 1.3f * std::sin(u * PI), 0);
        float yaw = std::atan2(-(b.z - a.z), b.x - a.x);
        // the flag mesh hangs from y = 3.1 at scale 1, so shift it down onto the string
        flags.push_back({vec4(p - vec3(0, 3.1f * 0.42f, 0), 0.42f), vec4(yaw, float(k % 5) / 5.0f + 0.05f, 0, 0)});
      }
    }
  }
  // what casts long shadows from the fire
  for (const Inst& st : stones) {
    float d = std::hypot(st.posScale.x - fire.x, st.posScale.z - fire.z);
    if (d > 1.4f && d < 13.0f && st.posScale.w > 0.7f && shadowers.size() < 30)
      shadowers.push_back(vec4(st.posScale.x, st.posScale.z, 0.26f * st.posScale.w, 0.3f * st.posScale.w));
  }
  shadowers.push_back(vec4(-3.0f, -13.0f, 0.12f, 5.0f));

  // ---- figures: feet at the origin, facing -z. 4 dark cloth, 10 shell jacket, 11 lamp, 8 wood ----
  MeshData* body = &climber;
  auto limb = [&](vec3 a, vec3 b, float ra, float rb, float mat) {
    MeshData seg;
    float len = length(b - a);
    addCone(seg, 0.0f, ra, len, rb, 8, mat);
    mat4 f = frameZ(a, b - a);
    mat4 swap = rotX(PI * 0.5f);  // +y of the cone onto +z of the frame
    mat4 m = f * swap;
    uint32_t base = uint32_t(body->v.size());
    for (const Vert& v : seg.v) body->v.push_back({xform(m, v.p), normalize(xformDir(m, v.n)), v.shade});
    for (uint32_t i : seg.i) body->i.push_back(base + i);
  };
  auto ball = [&](vec3 c, vec3 rad, float mat, float rough, uint32_t seed) { addBlob(*body, c, rad, 6, 9, mat, rough, seed); };
  auto head = [&](vec3 c) {
    ball(c, {0.095f, 0.108f, 0.10f}, 4, 0.0f, 1);
    ball(c + vec3(0, 0.025f, 0.028f), {0.125f, 0.130f, 0.118f}, 10, 0.05f, 4);  // hood
    ball(c + vec3(0, 0.040f, -0.098f), {0.030f, 0.022f, 0.020f}, 11, 0.0f, 5);  // head torch
  };
  // standing, mid stride, two poles
  for (int side = -1; side <= 1; side += 2) {
    float z = side < 0 ? -0.11f : 0.12f;
    ball({side * 0.13f, 0.035f, z - 0.035f}, {0.065f, 0.050f, 0.115f}, 4, 0.0f, 6);   // boot
    limb({side * 0.13f, 0.04f, z}, {side * 0.105f, 0.27f, z * 0.35f}, 0.052f, 0.070f, 4);
    limb({side * 0.105f, 0.27f, z * 0.35f}, {side * 0.080f, 0.48f, 0.0f}, 0.070f, 0.088f, 4);
    limb({side * 0.165f, 0.77f, -0.03f}, {side * 0.265f, 0.60f, -0.04f}, 0.062f, 0.050f, 10);  // arm
    limb({side * 0.265f, 0.60f, -0.04f}, {side * 0.310f, 0.50f, -0.17f}, 0.050f, 0.036f, 10);
    ball({side * 0.315f, 0.495f, -0.185f}, {0.040f, 0.040f, 0.045f}, 4, 0.0f, 7);     // glove
    limb({side * 0.315f, 0.52f, -0.185f}, {side * 0.41f, 0.0f, -0.30f}, 0.012f, 0.010f, 8);
  }
  limb({0.0f, 0.44f, 0.0f}, {0.0f, 0.66f, -0.025f}, 0.125f, 0.165f, 10);
  limb({0.0f, 0.66f, -0.025f}, {0.0f, 0.84f, -0.05f}, 0.165f, 0.095f, 10);
  head({0, 0.955f, -0.062f});
  ball({0, 0.66f, 0.155f}, {0.150f, 0.215f, 0.105f}, 4, 0.12f, 2);                      // pack
  limb({-0.17f, 0.895f, 0.15f}, {0.17f, 0.895f, 0.15f}, 0.062f, 0.062f, 8);             // bedroll
  limb({0.14f, 0.50f, 0.22f}, {0.22f, 0.99f, 0.23f}, 0.011f, 0.011f, 8);                // ice axe
  limb({0.17f, 0.98f, 0.23f}, {0.31f, 0.93f, 0.23f}, 0.016f, 0.004f, 8);

  // sitting on a rolled mat, hands to the fire
  body = &sitter;
  limb({-0.30f, 0.12f, 0.02f}, {0.30f, 0.12f, 0.02f}, 0.115f, 0.115f, 8);
  for (int side = -1; side <= 1; side += 2) {
    limb({side * 0.10f, 0.27f, 0.00f}, {side * 0.17f, 0.43f, -0.36f}, 0.105f, 0.072f, 4);  // thigh
    limb({side * 0.17f, 0.43f, -0.36f}, {side * 0.17f, 0.07f, -0.50f}, 0.072f, 0.052f, 4); // shin
    ball({side * 0.17f, 0.050f, -0.545f}, {0.068f, 0.052f, 0.120f}, 4, 0.0f, 8);
    limb({side * 0.17f, 0.70f, -0.03f}, {side * 0.255f, 0.48f, -0.14f}, 0.064f, 0.050f, 10);
    limb({side * 0.255f, 0.48f, -0.14f}, {side * 0.095f, 0.49f, -0.39f}, 0.050f, 0.034f, 10);
    ball({side * 0.090f, 0.49f, -0.41f}, {0.040f, 0.040f, 0.045f}, 4, 0.0f, 9);
  }
  limb({0.0f, 0.24f, 0.04f}, {0.0f, 0.54f, 0.00f}, 0.150f, 0.175f, 10);
  limb({0.0f, 0.54f, 0.00f}, {0.0f, 0.78f, -0.05f}, 0.175f, 0.095f, 10);
  head({0, 0.905f, -0.075f});
  // rucksack set down beside them: body, dark lid, rolled mat strapped on top
  limb({0.47f, 0.00f, 0.12f}, {0.49f, 0.27f, 0.13f}, 0.115f, 0.095f, 10);
  ball({0.49f, 0.275f, 0.13f}, {0.105f, 0.055f, 0.095f}, 4, 0.1f, 10);
  limb({0.37f, 0.345f, 0.13f}, {0.61f, 0.345f, 0.13f}, 0.042f, 0.042f, 8);
}
