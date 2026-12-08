#include "show.h"
#include <algorithm>
#include <fstream>

// ---------------------------------------------------------------- the digits
std::vector<std::vector<vec2>> digitStrokes() {
  std::vector<std::vector<vec2>> s;
  s.push_back({{-0.93f, 0.27f}, {-0.69f, 0.48f}, {-0.69f, -0.48f}});  // 1
  std::vector<vec2> five = {{0.17f, 0.48f}, {-0.35f, 0.48f}, {-0.40f, 0.05f}};
  // the bowl of the 5
  const vec2 bowl[] = {{-0.40f, 0.05f}, {-0.22f, 0.14f}, {0.00f, 0.14f}, {0.16f, 0.02f}, {0.22f, -0.17f},
                       {0.15f, -0.37f}, {-0.02f, -0.48f}, {-0.22f, -0.48f}, {-0.42f, -0.37f}};
  const int nb = int(sizeof(bowl) / sizeof(bowl[0]));
  for (int i = 0; i + 1 < nb; i++) {
    vec2 p0 = bowl[i ? i - 1 : 0], p1 = bowl[i], p2 = bowl[i + 1], p3 = bowl[i + 2 < nb ? i + 2 : nb - 1];
    for (int k = 1; k <= 6; k++) {
      vec3 q = catmull({p0.x, p0.y, 0}, {p1.x, p1.y, 0}, {p2.x, p2.y, 0}, {p3.x, p3.y, 0}, k / 6.0f);
      five.push_back({q.x, q.y});
    }
  }
  s.push_back(five);
  std::vector<vec2> zero;
  for (int k = 0; k <= 64; k++) {
    float a = PI * 0.5f + TAU * k / 64.0f;
    float c = std::cos(a), sn = std::sin(a);
    // a slightly squarish oval
    float x = std::copysign(std::pow(std::fabs(c), 0.86f), c) * 0.31f;
    float y = std::copysign(std::pow(std::fabs(sn), 0.86f), sn) * 0.48f;
    zero.push_back({0.66f + x, y});
  }
  s.push_back(zero);
  return s;
}

// ---------------------------------------------------------------- camera helpers
namespace {
struct Basis {
  vec3 fwd, right, up;
  float focal;
};
float focalOf(float fov) { return 540.0f / std::tan(fov * PI / 360.0f); }
Basis basisOf(const Cam& c) {
  Basis b;
  b.fwd = normalize(c.tgt - c.pos);
  b.right = normalize(cross(b.fwd, {0, 1, 0}));
  b.up = cross(b.right, b.fwd);
  b.focal = focalOf(c.fov);
  return b;
}
// screen position and distance along the view of a world point
vec3 screenOf(const Cam& c, vec3 p) {
  Basis b = basisOf(c);
  vec3 d = p - c.pos;
  float w = dot(d, b.fwd);
  float k = b.focal / std::max(w, 0.01f);
  return {960 + dot(d, b.right) * k, 540 - dot(d, b.up) * k, w};
}
// the world point behind a pixel at a given distance along the view
vec3 unproject(const Cam& c, float x, float y, float depth) {
  Basis b = basisOf(c);
  return c.pos + (b.fwd + b.right * ((x - 960) / b.focal) + b.up * ((540 - y) / b.focal)) * depth;
}
// a camera standing at pos that sees point p at pixel (x, y)
Cam aimAt(vec3 pos, vec3 p, float x, float y, float fov) {
  vec3 d = p - pos;
  float f = focalOf(fov);
  float az = std::atan2(d.x, d.z), el = std::atan2(d.y, std::hypot(d.x, d.z));
  Cam c{pos, pos + d, fov};
  for (int it = 0; it < 8; it++) {
    c.tgt = pos + vec3(std::sin(az) * std::cos(el), std::sin(el), std::cos(az) * std::cos(el)) * length(d);
    vec3 s = screenOf(c, p);
    az += std::atan((x - s.x) / f);
    el = clampf(el + std::atan((y - s.y) / f), -1.35f, 1.35f);
  }
  c.tgt = pos + vec3(std::sin(az) * std::cos(el), std::sin(el), std::cos(az) * std::cos(el)) * length(d);
  return c;
}
// a camera looking along dir, placed so that p lands on pixel (x, y), w away
Cam seeing(vec3 p, vec3 dir, float x, float y, float w, float fov) {
  Cam c{{0, 0, 0}, normalize(dir) * w, fov};
  Basis b = basisOf(c);
  vec3 pos = p - (b.fwd + b.right * ((x - 960) / b.focal) + b.up * ((540 - y) / b.focal)) * w;
  return {pos, pos + b.fwd * w, fov};
}
bool hidden(vec3 eye, vec3 p) {
  for (int k = 1; k < 28; k++) {
    vec3 q = lerp(eye, p, k / 28.0f);
    if (q.y < heightAt(q.x, q.z) - 0.25f) return true;
  }
  return false;
}
// nothing between the eye and the whole glass: no ridge, boulder or tree
bool clearView(const World& w, vec3 eye, vec3 p, float D) {
  vec3 fwd = normalize(p - eye), right = normalize(cross(fwd, {0, 1, 0})), up = cross(right, fwd);
  const vec2 probe[5] = {{0, 0}, {-0.42f, 0}, {0.42f, 0}, {0, 0.42f}, {0, -0.42f}};
  for (const vec2& o : probe) {
    vec3 q = p + right * (o.x * D) + up * (o.y * D);
    if (hidden(eye, q)) return false;
    vec3 d = q - eye;
    float L = length(d);
    d = d * (1.0f / L);
    auto hits = [&](vec3 c, float r) {
      float t = dot(c - eye, d);
      return t > 0.5f && t < L - 0.5f && length(c - eye - d * t) < r;
    };
    for (const Inst& s : w.stones)
      if (s.posScale.w > 0.7f && hits(s.posScale.xyz(), 0.34f * s.posScale.w)) return false;
    for (const Inst& s : w.trees)
      if (hits(s.posScale.xyz() + vec3(0, 1.2f * s.posScale.w, 0), 0.5f * s.posScale.w)) return false;
  }
  return true;
}
Cam mixCam(const Cam& a, const Cam& b, float u) { return {lerp(a.pos, b.pos, u), lerp(a.tgt, b.tgt, u), lerpf(a.fov, b.fov, u)}; }
vec3 spinY(vec3 p, vec3 pivot, float a) {
  vec3 d = p - pivot;
  float c = std::cos(a), s = std::sin(a);
  return pivot + vec3(d.x * c + d.z * s, d.y, -d.x * s + d.z * c);
}
// travel around an upright axis instead of cutting across it
Cam arcCam(const Cam& a, const Cam& b, vec3 axis, float u) {
  vec3 da = a.pos - axis, db = b.pos - axis;
  float aa = std::atan2(da.x, da.z), ab = std::atan2(db.x, db.z);
  while (ab - aa > PI) ab -= TAU;
  while (aa - ab > PI) ab += TAU;
  float az = lerpf(aa, ab, u), rad = lerpf(std::hypot(da.x, da.z), std::hypot(db.x, db.z), u);
  Cam c = mixCam(a, b, u);
  c.pos = {axis.x + std::sin(az) * rad, c.pos.y, axis.z + std::cos(az) * rad};
  return c;
}

// ---- the thirteen seats around the fire ----
// Index 0 is Mikael; rank 1 sits right beside him and the rest follow round the circle.
// Solved so that all thirteen names fit at once in the view from above.
const vec2 SEAT[INNER + 1] = {{1.86f, 5.17f},    {6.76f, 6.31f},   {12.29f, 4.47f},  {14.14f, 0.62f},  {12.92f, -3.21f},
                              {9.19f, -5.67f},   {3.38f, -7.58f},  {-2.89f, -7.70f}, {-8.23f, -6.35f}, {-12.95f, -3.34f},
                              {-14.01f, 0.72f},  {-13.23f, 4.41f}, {-7.86f, 6.60f}};
constexpr float SEAT_UP = 2.1f;  // the glass above the snow
float seatD(int k) { return k == 0 ? 2.5f : k == 1 ? 2.3f : 1.95f; }

// ---- how each group is staged ----
struct Slot {
  float x, y, w, D, font, maxW;
};
Slot slotFor(int g, int j) {
  int n = GROUPS[g].n;
  if (n == 4) {  // low on the mountain: four staffs along the path at different distances
    const float xs[4] = {372, 764, 1156, 1548}, ws[4] = {15.5f, 19.5f, 16.5f, 20.5f};
    return {xs[j], (j % 2 == g % 2) ? 548.0f : 396.0f, ws[(j + g) % 4], 3.4f, 55, 395};
  }
  if (n == 3) {
    const Slot s[3] = {{400, 520, 17, 3.4f, 60, 520}, {960, 392, 14, 3.4f, 66, 560}, {1520, 530, 18, 3.4f, 60, 520}};
    return s[j];
  }
  return j ? Slot{1360, 505, 14.5f, 3.8f, 72, 690} : Slot{570, 450, 12.5f, 3.8f, 76, 690};
}
float soloFont(int r) { return r == 1 ? 104.0f : r == 2 ? 96.0f : 90.0f; }
const float STATION_S[FIRST_SOLO] = {0.055f, 0.185f, 0.300f, 0.455f, 0.575f, 0.640f};

// camera moves between groups: how long before the beat they start, and how long they take
void moveWindow(int g, float& lead, float& len) {
  lead = 0.20f, len = 0.27f;
  if (g == 7 || g == 9 || g == 11) lead = 0.36f, len = 0.52f;  // push through to the next lantern
  if (g == RING_VIEW) lead = 0.46f, len = 0.62f;               // crane up over the fire
  if (g > RING_VIEW) lead = 0.34f, len = 0.50f;                // round the ring
  if (g == RING_VIEW + 1) lead = 0.30f, len = 0.52f;
}
bool secondOfShot(int g) { return g == 7 || g == 9 || g == 11; }
constexpr float WHIP = 0.85f;  // radians
float heroZoom(float t) { return lerpf(1.36f, 1.0f, easeIO(sat((t - T_HERO - 0.15f) / 1.75f))); }
}  // namespace

vec3 Show::seatGround(int k) const { return {SEAT[k].x, heightAt(SEAT[k].x, SEAT[k].y), SEAT[k].y}; }

// stand a staff on the snow so that its glass lands near pixel (x, y), about w away
Show::Lantern Show::plant(const Cam& c, float x, float y, float w, float D, std::vector<vec3>& feet) const {
  Basis b = basisOf(c);
  vec3 ideal = unproject(c, x, y, w);
  vec3 fh = normalize({b.fwd.x, 0, b.fwd.z}), rh = b.right;
  float k = (540 - y) / b.focal;
  float denom = b.up.y - k * b.fwd.y;
  float best = 1e9f;
  Lantern ln;
  for (float a = -8.0f; a <= 8.01f; a += 0.45f)
    for (float q = -8.0f; q <= 8.01f; q += 0.45f) {
      vec3 p = ideal + rh * a + fh * q;
      p.y = heightAt(p.x, p.z);
      vec3 d = p - c.pos;
      float h = (k * dot(d, b.fwd) - dot(d, b.up)) / denom;  // height that puts the glass on row y
      if (h < D * 0.5f + 0.6f || h > 8.5f) continue;
      vec3 orb = p + vec3(0, h, 0);
      vec3 s = screenOf(c, orb);
      float cost = std::fabs(s.x - x) + 24.0f * std::fabs(s.z - w) + 16.0f * std::max(0.0f, h - 4.5f);
      for (const vec3& o : feet)
        if (std::hypot(o.x - p.x, o.z - p.z) < 3.2f) cost += 300;
      if (cost < best && clearView(*world, c.pos, orb, D)) best = cost, ln.foot = p, ln.orb = orb;
    }
  if (best > 230) {  // no good ground: a taller staff exactly where the eye wants it
    ln.orb = ideal;
    ln.orb.y = std::max(ln.orb.y, heightAt(ln.orb.x, ln.orb.z) + D * 0.5f + 0.8f);
    ln.foot = {ln.orb.x, heightAt(ln.orb.x, ln.orb.z), ln.orb.z};
  }
  ln.D = D;
  ln.w0 = std::max(6.0f, screenOf(c, ln.orb).z);
  feet.push_back(ln.foot);
  return ln;
}

// ---------------------------------------------------------------- setup
// a name goes on or off cleanly: never for a mere flash, never lingering half faded
void Show::settleNames() {
  std::vector<char> want(size_t(FRAMES) * SEATS, 0);
  wishes = &want;
  for (int i = 0; i < FRAMES; i++) frame(float(i) / FPS);
  wishes = nullptr;
  neighbourA.assign(want.size(), 0.0f);
  const int GAP = 15, LEAST = 9, RAMP = 3;
  for (int r = 0; r < SEATS; r++) {
    std::vector<char> on(FRAMES);
    for (int i = 0; i < FRAMES; i++) on[i] = want[size_t(i) * SEATS + r];
    for (int i = 1, last = on[0] ? 0 : -1000; i < FRAMES; i++)  // bridge short drops
      if (on[i]) {
        if (i - last > 1 && i - last <= GAP)
          for (int k = last + 1; k < i; k++) on[k] = 1;
        last = i;
      }
    for (int i = 0; i < FRAMES;) {
      if (!on[i]) {
        i++;
        continue;
      }
      int j = i;
      while (j < FRAMES && on[j]) j++;
      if (j - i >= LEAST)
        for (int k = i; k < j; k++) neighbourA[size_t(k) * SEATS + r] = std::min(1.0f, std::min(k - i + 1, j - k) / float(RAMP));
      i = j;
    }
  }
}

void Show::init(const World& w, const std::string& dir) {
  world = &w;
  {
    std::ifstream f(dir + "/text.idx");
    std::string name;
    float W, H, off, pad, base, adv;
    int i = 0;
    while (f >> name >> W >> H >> off >> pad >> base >> adv) text[name] = {i++, W, H, pad, base, adv};
    if (text.size() < NVIP + 8) { fprintf(stderr, "text.idx missing in %s\n", dir.c_str()); exit(1); }
    std::ifstream l(dir + "/layout.txt");
    int r, n = 0;
    HeroSlot s;
    while (l >> r >> s.x >> s.y >> s.d >> s.font) { hero[r] = s; n++; }
    if (n != NVIP + 1) { fprintf(stderr, "layout.txt must hold %d slots\n", NVIP + 1); exit(1); }
    std::ifstream a(dir + "/avatars.txt");
    int total, size;
    a >> total >> size >> crowdFaces;
    std::ifstream cs(dir + "/crowd.txt");
    vec3 c;
    while (cs >> c.x >> c.y >> c.z) crowdSlots.push_back(c);
    std::ifstream so(dir + "/soft.txt");
    while (so >> r) soft.insert(r);
  }

  const Path& tr = w.trail;
  const float L = tr.total();
  const vec3 fp = w.fire;
  std::vector<vec3> feet;

  // a stretch of trail seen from out over the slope
  auto outlook = [&](float s, float sideways, float dist, float up, float x, float y) {
    vec3 P = tr.at(s);
    vec3 T = tr.tangent(s);
    T.y = 0;
    vec3 side = normalize(cross(normalize(T), {0, 1, 0}));
    vec3 radial = normalize({P.x, 0, P.z});
    if (dot(side, radial) < 0) side = side * -1.0f;
    vec3 pos = P + normalize(side * sideways + radial * (1 - sideways)) * dist + vec3(0, up, 0);
    pos.y = std::max(pos.y, heightAt(pos.x, pos.z) + 2.4f);
    for (int it = 0; it < 40 && hidden(pos, P + vec3(0, 1.4f, 0)); it++) pos.y += 1.0f;
    return aimAt(pos, P + vec3(0, 1.0f, 0), x, y, 46);
  };
  auto trailLantern = [&](int r, int g, int j, const Cam& c, Slot s) {
    Lantern ln = plant(c, s.x, s.y, s.w, s.D, feet);
    ln.group = g, ln.slot = j;
    ln.font = std::min(s.font, s.maxW * 128.0f / text.at("h" + std::to_string(r)).adv);
    trail[r] = ln;
  };
  // a lantern hung exactly in the air where a shot wants it
  auto hang = [&](int r, int g, vec3 orb, float D, float w0) {
    Lantern ln;
    ln.orb = orb;
    ln.orb.y = std::max(ln.orb.y, heightAt(orb.x, orb.z) + D * 0.5f + 0.8f);
    ln.foot = {orb.x, heightAt(orb.x, orb.z), orb.z};
    ln.D = D, ln.w0 = w0, ln.group = g;
    ln.font = std::min(soloFont(r), 820.0f * 128.0f / text.at("h" + std::to_string(r)).adv);
    trail[r] = ln;
    feet.push_back(ln.foot);
  };

  // ---- base camp, switchbacks, ridge: each its own height and angle ----
  for (int g = 0; g < FIRST_SOLO; g++) {
    int n = GROUPS[g].n;
    Cam mid = outlook(STATION_S[g] * L, g >= 4 ? 0.85f : 0.55f, n == 4 ? 21.0f : n == 3 ? 20.0f : 17.5f,
                      g < 2 ? 3.2f : g < 4 ? 9.5f : 4.8f, 960, 800);
    for (int j = 0; j < n; j++) trailLantern(GROUPS[g].rank[j], g, j, mid, slotFor(g, j));
    Cam a = mid, b = mid;
    Basis bs = basisOf(mid);
    float way = g % 2 ? -1.0f : 1.0f;
    if (n == 4) {  // truck past them: near staffs slide faster than far ones
      vec3 mv = bs.right * (1.35f * way) + bs.fwd * 0.8f;
      a.pos = mid.pos - mv, b.pos = mid.pos + mv;
      a.tgt = mid.tgt - bs.right * (1.0f * way), b.tgt = mid.tgt + bs.right * (1.0f * way);
    } else {  // swing round them
      vec3 pivot = unproject(mid, 960, 540, n == 3 ? 16.0f : 13.5f);
      a.pos = spinY(mid.pos, pivot, -0.075f * way), b.pos = spinY(mid.pos, pivot, 0.075f * way);
      a.tgt = spinY(mid.tgt, pivot, -0.075f * way), b.tgt = spinY(mid.tgt, pivot, 0.075f * way);
    }
    stationCam[g][0] = a, stationCam[g][1] = b;
  }

  auto shot = [&](int g, const Cam& mid, vec3 drift) {
    stationCam[g][0] = stationCam[g][1] = mid;
    stationCam[g][0].pos = mid.pos - drift;
    stationCam[g][1].pos = mid.pos + drift;
  };
  auto above = [&](Cam c, float clear, vec3 p, float x, float y) {
    float floor_ = heightAt(c.pos.x, c.pos.z) + clear;
    if (c.pos.y >= floor_) return c;
    c.pos.y = floor_;
    return aimAt(c.pos, p, x, y, c.fov);
  };

  // ---- shot A, ranks 12 and 11: one lantern in focus, the next waiting far off, then through ----
  {
    Cam A1 = outlook(0.700f * L, 0.5f, 18.0f, 4.4f, 900, 800);
    trailLantern(12, 6, 0, A1, {660, 485, 11.5f, 3.6f, 90, 820});
    trailLantern(11, 7, 0, A1, {1430, 420, 22.0f, 3.6f, 90, 820});
    Cam A2 = seeing(trail[11].orb, spinY(basisOf(A1).fwd, {0, 0, 0}, -0.09f), 1265, 465, 11.5f, 46);
    A2 = above(A2, 1.8f, trail[11].orb, 1265, 465);
    trail[11].w0 = screenOf(A2, trail[11].orb).z;
    shot(6, A1, basisOf(A1).fwd * 0.55f + basisOf(A1).right * 0.35f);
    shot(7, A2, basisOf(A2).fwd * 0.55f + basisOf(A2).right * 0.30f);
  }
  // ---- shot B, ranks 10 and 9: from the snow, looking up past them into the aurora ----
  {
    vec3 P = tr.at(0.800f * L);
    vec3 out = normalize({P.x, 0, P.z});
    vec3 base = P - out * 5.0f;
    base.y = heightAt(base.x, base.z) + 1.1f;
    vec3 dir = normalize(out + vec3(0, 0.36f, 0));
    Cam B1{base, base + dir * 12.0f, 50};
    float w = 10.5f;
    hang(10, 8, unproject(B1, 640, 480, w), 3.3f, w);
    hang(9, 9, unproject(B1, 1440, 400, 19.0f), 3.3f, w);
    Cam B2 = seeing(trail[9].orb, spinY(dir, {0, 0, 0}, 0.13f), 1285, 465, w, 50);
    B2 = above(B2, 1.0f, trail[9].orb, 1285, 465);
    trail[9].w0 = screenOf(B2, trail[9].orb).z;
    shot(8, B1, basisOf(B1).right * 0.45f + vec3(0, 0.12f, 0));
    shot(9, B2, basisOf(B2).right * 0.40f + vec3(0, 0.10f, 0));
  }
  // ---- shot C, ranks 8 and 7: crane up the last slope until the fire is there ----
  {
    vec3 P = tr.at(0.885f * L);
    vec3 pos = P + vec3(-1.5f, 0, 14.0f);
    pos.y = heightAt(pos.x, pos.z) + 2.4f;
    Cam C1 = aimAt(pos, fp + vec3(0, 3.0f, 0), 1050, 470, 46);
    for (int it = 0; it < 30 && hidden(C1.pos, fp + vec3(0, 2.0f, 0)); it++) C1 = aimAt(C1.pos + vec3(0, 0.6f, 0), fp + vec3(0, 3.0f, 0), 1050, 470, 46);
    hang(8, 10, unproject(C1, 620, 480, 11.0f), 3.4f, 11.0f);
    Cam C2 = aimAt(fp + vec3(-7.0f, 7.8f, 22.0f), fp + vec3(0, 1.5f, 0), 740, 640, 46);
    hang(7, 11, unproject(C2, 1310, 465, 13.0f), 3.9f, 13.0f);
    shot(10, C1, basisOf(C1).fwd * 0.5f + vec3(0, 0.45f, 0));
    shot(11, C2, basisOf(C2).fwd * 0.4f + vec3(0, 0.40f, 0));
  }
  // ---- the whole ring from above ----
  {
    Cam V{{fp.x, SUMMIT_Y + 21.5f, fp.z + 9.3f}, {0, SUMMIT_Y, -0.5f}, 50};
    shot(RING_VIEW, V, vec3(0, -0.22f, -0.10f));
  }
  // ---- one orbit past each seat, closer to home every time ----
  for (int g = RING_VIEW + 1; g < NGROUPS; g++) {
    int r = GROUPS[g].rank[0];
    vec3 gr = seatGround(r), orb = gr + vec3(0, SEAT_UP, 0);
    Cam mid;
    if (r == 1) {  // the two of them, the fire behind
      vec3 pos(2.3f, gr.y + 2.9f, 16.9f);
      mid = aimAt(pos, orb, 1255, 468, 46);
    } else {
      const float dist[7] = {0, 0, 6.3f, 7.0f, 6.2f, 6.5f, 6.9f};
      const float up[7] = {0, 0, 0.9f, 5.8f, 2.3f, 0.45f, 3.8f};
      const float turn[7] = {0, 0, 0.10f, -0.14f, 0.14f, -0.14f, 0.12f};
      const float px[7] = {0, 0, 1290, 650, 1290, 645, 1295};
      vec3 out = normalize({gr.x - fp.x, 0, gr.z - fp.z});
      vec3 pos = gr + spinY(out, {0, 0, 0}, turn[r]) * dist[r];
      pos.y = std::max(gr.y + up[r], heightAt(pos.x, pos.z) + 0.6f);
      mid = aimAt(pos, orb, px[r], 468, 46);
    }
    Cam a = mid, b = mid;
    float swing = r == 1 ? 0.030f : 0.045f;
    a.pos = spinY(mid.pos, orb, swing), b.pos = spinY(mid.pos, orb, -swing);
    a.tgt = spinY(mid.tgt, orb, swing), b.tgt = spinY(mid.tgt, orb, -swing);
    vec3 push = normalize(orb - mid.pos) * (r == 1 ? 0.75f : 0.30f);
    a.pos = a.pos - push, b.pos = b.pos + push;
    stationCam[g][0] = a, stationCam[g][1] = b;
  }

  // ---- 150 climbers: the VIPs and 117 more, some of them with a (nameless) face ----
  Rng rng(150);
  auto make = [&](float s, float lateral, int vip, int face, vec3 pin, float yaw) {
    Climber c;
    c.s0 = s;
    c.lateral = lateral;
    c.speed = rng.f(0.16f, 0.26f);
    c.litAt = T_CASCADE0 + (T_CASCADE1 - T_CASCADE0) * std::pow(sat(s / L), 0.9f) + rng.f(0, 0.06f);
    c.phase = rng.f(0, TAU);
    c.yaw = yaw;
    c.vip = vip;
    c.face = face;
    c.pin = pin;
    climbers.push_back(c);
  };
  for (int r = 1; r <= NVIP; r++) {
    if (r <= 6) {  // the closest six are already near the top
      float s = L - 4.0f - 2.1f * r;
      vec3 p = tr.at(s) + normalize(cross(tr.tangent(s), {0, 1, 0})) * (r % 2 ? 1.6f : -1.6f);
      make(s, 0, r, -1, p, std::atan2(-tr.tangent(s).x, -tr.tangent(s).z));
      continue;
    }
    // beside the staff, back to the lens, a hand on the wood
    Basis bs = basisOf(stationCam[trail[r].group][0]);
    vec3 pin = trail[r].foot - bs.right * 0.55f + normalize({bs.fwd.x, 0, bs.fwd.z}) * 0.15f;
    float s = 0, best = 1e9f;
    for (float q = 0; q < L; q += 1.0f) {
      float d = length(tr.at(q) - trail[r].foot);
      if (d < best) best = d, s = q;
    }
    make(s, 0, r, -1, pin, std::atan2(-bs.fwd.x, -bs.fwd.z));
  }
  int face = 0;
  for (int i = 0; i < 150 - NVIP; i++) {
    float s = L * (0.006f + 0.955f * (i + rng.f(0.1f, 0.9f)) / float(150 - NVIP));
    int f = -1;
    if (i % 5 == 2 && face < crowdFaces) f = NVIP + 1 + face++;
    make(s, rng.f(-1.1f, 1.1f), 0, f, {0, 0, 0}, 0);
  }

  // ---- the strokes of 150, resampled for the ribbons, with curls at the open ends ----
  std::vector<std::vector<vec2>> strokes = digitStrokes();
  float total = 0;
  std::vector<float> lens;
  for (auto& s : strokes) {
    float l = 0;
    for (size_t i = 1; i < s.size(); i++) l += length(s[i] - s[i - 1]);
    lens.push_back(l);
    total += l;
  }
  // {start curl, its turn, end curl, its turn}
  const float curl[3][4] = {{0.19f, -1, 0.11f, -1}, {0.19f, 1, 0.15f, -1}, {0, 0, 0, 0}};
  float before = 0;
  for (size_t k = 0; k < strokes.size(); k++) {
    const std::vector<vec2>& s = strokes[k];
    int N = std::max(8, int(lens[k] / 0.016f));
    std::vector<DigitPoint> pts;
    size_t seg = 1;
    float run = 0;
    bool closed = length(s.front() - s.back()) < 0.02f;
    for (int i = 0; i <= N; i++) {
      float at = lens[k] * i / N;
      while (seg + 1 < s.size() && run + length(s[seg] - s[seg - 1]) < at) run += length(s[seg] - s[seg - 1]), seg++;
      float l = std::max(1e-5f, length(s[seg] - s[seg - 1]));
      vec2 p = s[seg - 1] + (s[seg] - s[seg - 1]) * sat((at - run) / l);
      pts.push_back({p, {0, 0}, (before + at) / total, closed ? 9.0f : std::min(at, lens[k] - at), at, lens[k], 0, closed});
    }
    if (!closed) {
      for (int end = 0; end < 2; end++) {
        float len = curl[k][end * 2], turn = curl[k][end * 2 + 1];
        DigitPoint base = end ? pts.back() : pts.front();
        vec2 d = end ? pts.back().p - pts[pts.size() - 4].p : pts.front().p - pts[3].p;
        float ang = std::atan2(d.y, d.x);
        vec2 p = base.p;
        std::vector<DigitPoint> tail;
        const int M = 20;
        for (int j = 1; j <= M; j++) {
          float u = float(j) / M;
          float a = ang + turn * u * u * 4.4f;
          p = p + vec2(std::cos(a), std::sin(a)) * (len / M * 1.35f);
          DigitPoint t = base;
          t.p = p, t.tail = u, t.endDist = 0, t.s = end ? lens[k] + len * u : -len * u;
          tail.push_back(t);
        }
        if (end) pts.insert(pts.end(), tail.begin(), tail.end());
        else pts.insert(pts.begin(), tail.rbegin(), tail.rend());
      }
    }
    int M = int(pts.size()) - 1;
    for (int i = 0; i <= M; i++) {
      int hi = std::min(M, i + 3), lo = std::max(0, i - 3);
      if (closed) hi = (i + 3) % M, lo = (i - 3 + M) % M;  // wrap round, so the 0 has no seam
      vec2 d = pts[hi].p - pts[lo].p;
      d = d * (1.0f / std::max(1e-5f, length(d)));
      pts[i].n = {-d.y, d.x};
    }
    strokePts.push_back(pts);
    before += lens[k];
  }
  settleNames();
}

vec2 Show::digitPoint(float ug) const {
  for (const auto& s : strokePts)
    for (const DigitPoint& p : s)
      if (p.tail == 0 && p.ug >= ug) return p.p;
  return strokePts.back().back().p;
}

vec3 Show::climberPos(const Climber& c, float t) const {
  const Path& tr = world->trail;
  float s = std::min(c.s0 + c.speed * t, tr.total() - 2.2f);
  vec3 p;
  if (c.vip) {
    p = c.pin;
  } else {
    p = tr.at(s);
    p += normalize(cross(tr.tangent(s), {0, 1, 0})) * c.lateral;
  }
  float spread = easeIO5((t - T_HERO) / 1.9f);
  if (spread > 0) {  // at the end they move up and fan out to light the whole face
    uint32_t id = uint32_t(c.phase * 100000.0f);
    float a = hash1(id + 5), b = hash1(id + 9);
    vec3 q = tr.at(tr.total() * (0.50f + 0.48f * hash1(id + 3)));
    q.x += (a - 0.5f) * 150.0f;
    q.z += (b - 0.5f) * 22.0f;
    if (std::hypot(q.x, q.z) < 17.0f) q.z += 18.0f;
    p = lerp(p, q, spread);
  }
  p.y = heightAt(p.x, p.z);
  return p;
}

// ---------------------------------------------------------------- camera
Cam Show::creep(int g, float t) const {
  float u = (t - GROUPS[g].t0) / GROUPS[g].dur;
  return mixCam(stationCam[g][0], stationCam[g][1], clampf(u, -0.22f, 1.15f));
}

// the way into group g
Cam Show::move(int g, float t) const {
  float lead, len;
  moveWindow(g, lead, len);
  float u = (t - (GROUPS[g].t0 - lead)) / len;
  if (u >= 1 || g == 0) return creep(g, t);
  if (isWhip(g)) {  // whip out of the old view, whip into the new one
    float way = (g / 2) % 2 ? 1.0f : -1.0f;
    Cam c = u < 0.5f ? creep(g - 1, t) : creep(g, t);
    float k = u < 0.5f ? 2 * u : 2 - 2 * u;
    float yaw = way * WHIP * k * k * k * (u < 0.5f ? 1.0f : -1.0f);
    c.tgt = spinY(c.tgt, c.pos, yaw);
    return c;
  }
  if (g > RING_VIEW) return arcCam(creep(g - 1, t), creep(g, t), world->fire, easeIO(sat(u)));
  return mixCam(creep(g - 1, t), creep(g, t), easeIO(sat(u)));
}

Cam Show::camera(float t) const {
  const Cam introA{{46, 72, 352}, {0, 50, 0}, 40}, introB{{22, 70, 318}, {0, 53, 0}, 40};
  const Cam climaxA{{0, 90, 214}, {0, 156, 0}, 40}, climaxB{{7, 91, 234}, {0, 162, 0}, 40};
  const Cam heroA{{-12, 92, 292}, {0, 144.0f, 0}, 40}, heroB{{12, 97, 352}, {0, 156.0f, 0}, 40};
  if (t < T_DIVE) return mixCam(introA, introB, t / T_DIVE);
  float d1 = GROUPS[0].t0 + 0.08f;
  if (t < d1) return mixCam(mixCam(introA, introB, t / T_DIVE), creep(0, t), easeIO5((t - T_DIVE) / (d1 - T_DIVE)));
  if (t < T_LIFT - 0.12f) {
    int g = 0;
    while (g + 1 < NGROUPS) {
      float lead, len;
      moveWindow(g + 1, lead, len);
      if (t < GROUPS[g + 1].t0 - lead) break;
      g++;
    }
    return move(g, t);
  }
  Cam climax = mixCam(climaxA, climaxB, sat((t - T_LIFT) / (T_HERO - T_LIFT + 1.0f)));
  if (t < T_HERO) return mixCam(creep(NGROUPS - 1, t), climax, easeIO5((t - (T_LIFT - 0.12f)) / 1.5f));
  Cam hr = mixCam(heroA, heroB, sat((t - T_HERO) / (DUR - T_HERO)));
  return mixCam(climax, hr, easeIO5((t - T_HERO) / 1.3f));
}

// ---------------------------------------------------------------- a frame
namespace {
struct Proj {
  float x, y, z, w;
  bool ok;
};
struct Box2 {
  float x0, y0, x1, y1;
  bool hits(const Box2& o) const { return x0 < o.x1 && o.x0 < x1 && y0 < o.y1 && o.y0 < y1; }
};
// one lantern as it will be drawn this frame
struct Glass {
  int rank = 0;  // 0: Mikael
  vec3 orb, foot;
  float D = 2;
  float name = 0;   // alpha of the name tag (above 0: this is the one we are looking at)
  float sharp = 0;  // 1 while featured, falling to 0 as it becomes scenery
  float born = 1;   // fade in
  float pop = 1;    // swells to full size as it arrives
  float extra = 0;  // name shown although someone else is featured
  float font = 40, tin = 0;
  float w0 = 0;       // on the trail: the distance its name was sized for
  bool seat = false;  // sitting by the fire
  bool ring = false;  // seen with the whole ring, names tucked close
  Proj q{0, 0, 1, 1, false};
  float d = 0;
};
}  // namespace

// a section title is up for the first two seconds of its section
static void captionWindow(int c, float& a0, float& a1) {
  a0 = 1e9f, a1 = 0;
  for (int g = 0; g < NGROUPS; g++)
    if (GROUPS[g].caption == c) a0 = std::min(a0, GROUPS[g].t0 + 0.02f), a1 = std::max(a1, leaveTime(GROUPS[g]) + 0.06f);
  a1 = std::min(a1, a0 + 1.9f);
}

Frame Show::frame(float t) const {
  Frame F;
  F.time = t;
  F.cam = camera(t);
  F.view = lookAt(F.cam.pos, F.cam.tgt);
  float fovr = F.cam.fov * PI / 180;
  F.proj = perspective(fovr, 16.0f / 9.0f, 0.8f, 5000.0f);
  F.vp = F.proj * F.view;
  F.ivp = inverse(F.vp);
  const float focal = 540.0f / std::tan(fovr * 0.5f);

  auto project = [&](vec3 p) {
    vec4 c = mul4(F.vp, vec4(p, 1));
    Proj r{0, 0, 1, c.w, c.w > 0.8f};
    if (r.ok) {
      r.x = (c.x / c.w * 0.5f + 0.5f) * 1920.0f;
      r.y = (0.5f - c.y / c.w * 0.5f) * 1080.0f;
      r.z = c.z / c.w * 0.5f + 0.5f;
    }
    return r;
  };
  auto dot2d = [&](float x, float y, float r, vec3 col, float shape = 0, float depth = -1) {
    if (x < -r || x > 1920 + r || y < -r || y > 1080 + r) return;
    F.sprites.push_back({vec4(x, y, depth, r), vec4(col, shape)});
  };
  // a point of light somewhere on the mountain, hidden by terrain in front of it
  auto dotW = [&](vec3 p, float rad, vec3 col, float shape, float minPx) {
    Proj q = project(p);
    if (!q.ok) return;
    float r = rad * focal / q.w;
    if (r < minPx) r = minPx;
    dot2d(q.x, q.y, std::min(r, 420.0f), col, shape, q.z);
  };
  auto textW = [&](const std::string& name, float font) { return text.at(name).adv * font / 128.0f; };
  auto textOv = [&](const std::string& name, float x, float y, float font, float alpha, vec3 col, float outline = 1, int vip = 0) {
    Over o;
    o.kind = OV_TEXT;
    o.tex = text.at(name).index;
    o.x = x, o.y = y, o.a = font, o.alpha = alpha, o.ring = col, o.outline = outline, o.vip = vip;
    return o;
  };
  auto addText = [&](const std::string& name, float x, float y, float font, float alpha, vec3 col, float outline = 1, int vip = 0) {
    if (alpha > 0.004f) F.over.push_back(textOv(name, x, y, font, alpha, col, outline, vip));
  };
  auto addShade = [&](float x, float y, float hw, float hh, float alpha) {
    if (alpha <= 0.004f) return;
    Over o;
    o.kind = OV_SHADE;
    o.x = x, o.y = y, o.a = hw, o.b = hh, o.alpha = alpha;
    F.over.push_back(o);
  };
  auto pillOv = [&](float x, float y, float hw, float hh, float alpha, vec3 edge, float edgeA, int vip = 0) {
    Over o;
    o.kind = OV_PILL;
    o.x = x, o.y = y, o.a = hw, o.b = hh, o.alpha = alpha, o.ring = edge, o.gold = edgeA, o.vip = vip;
    return o;
  };
  auto lineOv = [&](float x0, float y0, float x1, float y1, float width, vec3 col, float alpha, float glow = 1) {
    Over o;
    o.kind = OV_LINE;
    o.x = x0, o.y = y0, o.a = x1, o.b = y1, o.bright = width, o.ring = col, o.alpha = alpha, o.glow = glow;
    return o;
  };
  auto puffOv = [&](float x, float y, float r, vec3 col, float alpha) {
    Over o;
    o.kind = OV_PUFF;
    o.x = x, o.y = y, o.a = r, o.ring = col, o.alpha = alpha;
    return o;
  };
  const float beatPhase = fractf(t / BEAT);
  const float pulse_ = std::exp(-beatPhase * 3.4f);  // everything that glows breathes with the music
  float flick = 1 + 0.17f * noise1(t * 7.0f, 3) + 0.11f * noise1(t * 17.0f, 9);

  auto disc = [&](int layer, float x, float y, float d, vec3 ring, float alpha, int vip) {
    Over o;
    o.kind = OV_DISC;
    o.tex = layer;
    o.x = x;
    o.y = y;
    o.a = d * 0.5f;
    o.b = std::max(2.0f, d * 0.022f);
    o.ring = ring;
    o.alpha = alpha;
    o.lantern = 1;
    o.glow = 0.30f + 0.70f * pulse_;
    o.soft = soft.count(layer) ? 1.0f : 0.0f;
    o.vip = vip;
    return o;
  };
  auto burst = [&](float x, float y, float t0, uint32_t seed, int n, float reach, vec3 col) {
    float age = t - t0;
    if (age < 0 || age > 0.8f) return;
    for (int i = 0; i < n; i++) {
      float a = TAU * (i + hash1(seed * 131 + i)) / n;
      float sp = 0.35f + 0.65f * hash1(seed * 977 + i * 3);
      float r = reach * sp * (1 - std::exp(-age * 7.0f));
      float fade = std::exp(-age * 5.2f);
      for (int k = 0; k < 4; k++) {  // short trail
        float rr = r * (1 - 0.055f * k);
        dot2d(x + std::cos(a) * rr, y + std::sin(a) * rr + 60 * age * age, 5.0f - k * 0.8f, col * (fade * (1 - k * 0.22f)), 1);
      }
    }
  };

  const float toHero = easeIO5((t - T_HERO) / 1.3f);
  const float cardIn = easeIO(sat((t - T_CARD) / 0.60f));
  const float tagOut = 1 - sat((t - T_CARD) / 0.07f);  // names leave at once, never half grey

  int cur = 0;  // the group the camera is looking at
  while (cur + 1 < NGROUPS && t >= GROUPS[cur + 1].t0 - 0.20f) cur++;
  const bool climbing = t >= T_DIVE && t < T_LIFT;
  const bool atFire = t >= GROUPS[RING_VIEW].t0 - 0.30f && t < T_LIFT;

  // ---- mood and lens ----
  F.aurora = track1(t, {{0, 0.62f}, {1.4f, 0.52f}, {2.4f, 0.32f}, {13.0f, 0.36f}, {13.8f, 0.64f}, {15.9f, 0.60f}, {17.0f, 0.40f}, {T_LIFT - 0.3f, 0.50f}, {T_BOOM - 0.4f, 0.34f}, {T_BOOM + 0.2f, 0.36f}, {T_HERO, 0.42f}, {T_HERO + 1.6f, 0.38f}, {T_CARD, 0.36f}, {T_CARD + 1, 0.46f}});
  F.boom = t >= T_BOOM - 0.06f ? pulse(t, T_BOOM, 0.06f, 0.6f) : 0;
  F.exposure = 0.55f + 0.45f * smooth(0, 0.4f, t);
  for (int g = 0; g < NGROUPS; g++) F.exposure += 0.05f * (t >= GROUPS[g].t0 ? std::exp(-(t - GROUPS[g].t0) * 9.0f) : 0);
  F.exposure *= 1 + 0.45f * F.boom;
  F.dim = lerpf(0.30f * smooth(T_HERO + 0.1f, T_HERO + 0.7f, t), 0.40f, cardIn);
  if (climbing && cur > 0) {  // whip pans smear
    float lead, len;
    moveWindow(cur, lead, len);
    float u = (t - (GROUPS[cur].t0 - lead)) / len;
    if (u > 0 && u < 1 && isWhip(cur)) {
      float way = (cur / 2) % 2 ? 1.0f : -1.0f;
      float k = u < 0.5f ? 2 * u : 2 - 2 * u;
      float rate = WHIP * 6 * k * k / len;  // radians per second
      F.motion = {way * rate / FPS * focal / 1920.0f * 0.75f, 0};
    }
  }

  // ---- the campfire (its light must come first: it is the one that throws shadows) ----
  const float fireOff = 1 - 0.9f * cardIn;
  F.fire = flick * fireOff;
  F.fireScale = lerpf(1.0f, 3.5f, toHero) * lerpf(1.0f, 1.5f, smooth(T_LIFT, T_LIFT + 1.2f, t) * (1 - toHero));
  vec3 fp = world->fire;
  const Light omni{vec4(0, 0, 0, 0), vec4(0, 0, 0, 0), vec4(0, -1, 0, -2)};
  auto addLight = [&](vec3 p, float radius, vec3 col) {
    Light l = omni;
    l.posR = vec4(p, radius);
    l.color = vec4(col, 0);
    F.lights.push_back(l);
  };
  addLight(fp + vec3(0.2f * noise1(t * 9, 41), 2.3f + 0.25f * noise1(t * 11, 43), 0.2f * noise1(t * 8, 47)), 42.0f * (1 + 0.4f * toHero), vec3(1.0f, 0.34f, 0.065f) * (3.4f * flick));
  addLight(fp + vec3(1.6f * noise1(t * 5, 51), 1.2f, 1.6f), 14.0f, vec3(1.0f, 0.30f, 0.06f) * (1.1f * (1 + noise1(t * 13, 53))));
  F.shadowers = world->shadowers;
  float fireDepth = 1e9f;
  {
    Proj base = project(fp + vec3(0, 0.2f, 0)), top = project(fp + vec3(0, 3.8f * F.fireScale, 0));
    if (base.ok && top.ok) {
      fireDepth = base.w;
      F.flame = vec4(base.x, (base.y + top.y) * 0.5f, 1.35f * F.fireScale * focal / base.w, std::fabs(base.y - top.y) * 0.60f);
    }
  }
  dotW(fp + vec3(0, 1.4f * F.fireScale, 1.2f), 5.5f * F.fireScale, vec3(0.34f, 0.13f, 0.03f) * (flick * clampf(length(F.cam.pos - fp) / 110.0f, 0.22f, 1.0f)), 0, 30);
  for (int i = 0; i < 280; i++) {  // sparks
    float h1 = hash1(i * 7 + 1), h2 = hash1(i * 7 + 2), h3 = hash1(i * 7 + 3), h4 = hash1(i * 7 + 4);
    float age = fractf(t * (0.30f + 0.40f * h1) + h2);
    vec3 p((h3 - 0.5f) * 1.2f + 2.0f * noise1(age * 4.5f + i, 5) * age, 0.5f + age * (4.0f + 7.0f * h4), (h4 - 0.5f) * 1.1f + 1.8f * noise1(age * 4.0f + i, 8) * age);
    p = fp + p * lerpf(1.0f, F.fireScale, 0.7f);
    float f = std::pow(1 - age, 1.5f);
    dotW(p, 0.052f, vec3(5.5f, 1.9f, 0.38f) * f, 1, 1.1f);
  }
  for (int i = 0; i < 90; i++) {  // slow embers carried away on the wind
    float h1 = hash1(i * 9 + 501), h2 = hash1(i * 9 + 502), h3 = hash1(i * 9 + 503);
    float age = fractf(t * (0.10f + 0.10f * h1) + h2);
    vec3 p(age * (3.0f + 9.0f * h3) + 1.6f * noise1(age * 5 + i, 15), 1.5f + age * (7.0f + 6.0f * h1), (h3 - 0.5f) * 4.0f * age + noise1(age * 4 + i, 18));
    p = fp + p * lerpf(1.0f, F.fireScale, 0.6f);
    float f = std::sin(age * PI) * (0.6f + 0.4f * std::sin(t * 11 + i * 2.2f));
    dotW(p, 0.075f, vec3(3.6f, 1.0f, 0.14f) * f, 1, 1.2f);
  }

  for (const Inst& tn : world->tents) {
    vec3 p = tn.posScale.xyz() + vec3(0, 1.1f, 0);
    float breathe = 1 + 0.10f * noise1(t * 3.0f + tn.rotTint.y * 40, 61);
    addLight(p + vec3(0, 0.6f, 0), 11.0f, vec3(1.0f, 0.46f, 0.12f) * (1.6f * breathe));
    dotW(p + normalize(F.cam.pos - p) * 2.0f, 2.6f, vec3(0.20f, 0.085f, 0.020f) * breathe, 0, 8);
  }

  // ---- weather: snow close to the lens, spindrift off the summit ridge ----
  {
    vec3 fwd = normalize(F.cam.tgt - F.cam.pos);
    vec3 mid = F.cam.pos + fwd * 26.0f;
    float gust = 1.0f + 0.5f * noise1(t * 0.7f, 71);
    auto wrap = [](float v, float c, float size) { return c + (fractf((v - c) / size + 0.5f) - 0.5f) * size; };
    for (int i = 0; i < 1900; i++) {
      vec3 p(hash1(i * 5 + 11) * 48 + t * 2.4f + 1.1f * noise1(t * 0.9f + i, 21), hash1(i * 5 + 12) * 36 - t * (1.1f + hash1(i * 5 + 14)),
             hash1(i * 5 + 13) * 48 + 0.6f * noise1(t * 0.5f + i, 33));
      p = {wrap(p.x, mid.x, 48), wrap(p.y, mid.y, 36), wrap(p.z, mid.z, 48)};
      Proj q = project(p);
      if (!q.ok || q.w < 3) continue;
      float r = clampf(0.05f * focal / q.w, 0.9f, 7.0f);
      float near = smooth(3, 11, q.w) * (1 - smooth(34, 50, q.w));
      float soft_ = q.w < 11 ? 0.45f : 1.0f;
      dot2d(q.x, q.y, r * (q.w < 11 ? 1.8f : 1.0f), vec3(0.32f, 0.40f, 0.58f) * (0.55f * near * soft_ * gust), 0, q.z);
    }
    for (int i = 0; i < 2200; i++) {
      float h1 = hash1(i * 6 + 2001), h2 = hash1(i * 6 + 2002), h3 = hash1(i * 6 + 2003);
      float x = (h1 * 2 - 1) * 56.0f;
      if (std::fabs(x) < 17.0f) continue;
      float age = fractf(t * (0.22f + 0.25f * h3) + h2);
      float crest = SUMMIT_Y * std::exp(-std::pow(std::fabs(x) * 0.648f / 74.0f, 1.38f));
      vec3 p(x + age * (9.0f + 8.0f * h3) * gust, crest + 0.6f + std::sin(age * PI) * 3.0f * h2 - age * 2.6f, (h3 - 0.5f) * 5.0f + age * 4.0f);
      float f = std::sin(age * PI);
      dotW(p, 0.30f + 1.1f * age, vec3(0.10f, 0.14f, 0.23f) * (f * f * 0.55f * gust), 0, 1.4f);
    }
  }

  // ---- the 150 climbers: headlamp cones, ropes, faces ----
  const float lampBoost = toHero;
  const bool seated = t >= GROUPS[10].t0 - 0.40f && t < T_HERO + 0.1f;
  std::vector<std::pair<vec3, int>> faces;
  std::vector<std::pair<float, vec3>> ropeMen;  // arc length, waist
  for (size_t i = 0; i < climbers.size(); i++) {
    const Climber& c = climbers[i];
    if (c.vip && c.vip <= 6 && seated) continue;  // sat down by now
    vec3 p = climberPos(c, t);
    vec3 head = p + vec3(0, 1.30f, 0);
    float lit = smooth(c.litAt, c.litAt + 0.1f, t);
    float s = std::min(c.s0 + c.speed * t, world->trail.total() - 2.2f);
    vec3 dirT = world->trail.tangent(s);
    float bob = c.vip ? 0.0f : 0.04f * std::sin(t * 5.0f + c.phase);
    float face_yaw = c.vip && toHero <= 0 ? c.yaw : std::atan2(-dirT.x, -dirT.z);
    if (climbing && !c.vip && length(head - F.cam.pos) < 7.0f) continue;  // nobody walks into the lens
    F.climbers.push_back({vec4(p + vec3(0, bob, 0), c.vip ? 1.55f : 1.30f), vec4(face_yaw, hash1(uint32_t(i) * 7 + 3), 0, 0)});
    if (!c.vip) ropeMen.push_back({s, p + vec3(0, 0.7f, 0)});
    if (std::hypot(p.x - fp.x, p.z - fp.z) < 17.0f && F.shadowers.size() < 34) F.shadowers.push_back(vec4(p.x, p.z, 0.30f, 1.4f));
    if (lit <= 0) continue;

    // the beam sweeps the snow ahead as the head turns
    float sweep = 0.75f * std::sin(t * 1.9f + c.phase) + 0.25f * std::sin(t * 4.3f + c.phase * 3);
    vec3 ahead = normalize({dirT.x, 0, dirT.z});
    vec3 side = normalize(cross(ahead, {0, 1, 0}));
    vec3 beam = normalize(ahead * std::cos(sweep) + side * std::sin(sweep) + vec3(0, -0.40f, 0));
    float I = lit * (c.vip && t >= ringTime(c.vip) ? 0.45f : 1.0f);
    {
      Light l;
      float R = lerpf(13.0f, 19.0f, lampBoost);
      l.posR = vec4(head + vec3(0, 0.35f, 0), R);
      l.color = vec4(vec3(1.0f, 0.70f, 0.34f) * (lerpf(1.7f, 2.3f, lampBoost) * I), 0);
      l.dirCos = vec4(beam, lampBoost > 0.5f ? -2.0f : 0.84f);
      F.lights.push_back(l);
    }
    float far = length(F.cam.pos - head);
    vec3 front = head + normalize(F.cam.pos - head) * 0.5f;
    float near = smooth(6.0f, 28.0f, far);  // close up the torch is part of the figure, not a ball of light
    dotW(front, 0.16f, vec3(8.0f, 5.6f, 2.8f) * (I * lerpf(0.25f, 1.0f, near)), 1, lerpf(2.0f, 4.4f, lampBoost) * smooth(20, 120, far) + 1.0f);
    dotW(front, 1.2f, vec3(0.19f, 0.115f, 0.042f) * (I * lerpf(0.4f, 1.0f, near)), 0, lerpf(6.0f, 13.0f, lampBoost));
    if (far < 95.0f && lampBoost < 0.5f) {  // haze caught in the beam
      for (int k = 1; k <= 5; k++) {
        float d = 0.75f * k;
        dotW(head + beam * d, 0.16f + 0.16f * d, vec3(0.20f, 0.15f, 0.085f) * (I * (1 - k / 6.0f)), 0, 1.5f);
      }
    }
    float age = t - c.litAt;
    if (age >= 0 && age < 0.4f) dotW(front, 0.9f + age * 3.0f, vec3(1.3f, 0.85f, 0.4f) * std::exp(-age * 11.0f), 2, 9.0f * (1 + age * 2));
    if (c.face >= 0 && lit > 0.5f && toHero < 0.5f) faces.push_back({head + vec3(0, 1.35f, 0), c.face});
  }
  // the friends sitting round the fire, each beside their own staff
  if (seated) {
    for (int k = 0; k <= INNER; k++) {
      vec3 g = seatGround(k);
      vec3 out = normalize({g.x - fp.x, 0, g.z - fp.z});
      vec3 tang(out.z, 0, -out.x);
      vec3 p = g - out * 1.15f + tang * 0.85f;
      p.y = heightAt(p.x, p.z);
      F.sitters.push_back({vec4(p, 1.65f), vec4(std::atan2(out.x, out.z), hash1(k * 31 + 5), 0, 0)});
      if (F.shadowers.size() < 48) F.shadowers.push_back(vec4(p.x, p.z, 0.42f, 1.5f));
    }
  }
  // rope teams
  {
    auto rope = [&](vec3 a, vec3 b) {
      if (toHero > 0.3f || t < T_DIVE) return;
      float len = length(b - a), away = length(F.cam.pos - a);
      if (len > 17.0f || away > 80.0f || away < 8.0f) return;
      float fade = 1 - smooth(55.0f, 78.0f, away), width = clampf(0.05f * focal / away, 1.0f, 2.6f);
      const int n = 7;
      Proj last{0, 0, 1, 1, false};
      for (int i = 0; i <= n; i++) {
        float u = float(i) / n;
        vec3 p = lerp(a, b, u) - vec3(0, std::sin(u * PI) * std::min(0.45f, len * 0.06f), 0);
        p.y = std::max(p.y, heightAt(p.x, p.z) + 0.12f);
        Proj q = project(p);
        if (i && q.ok && last.ok) {
          Over o = lineOv(last.x, last.y, q.x, q.y, width, vec3(0.36f, 0.07f, 0.045f), 0.80f * fade, 0);
          o.z = (q.w + last.w) * 0.5f;
          F.over.push_back(o);
        }
        last = q;
      }
    };
    std::sort(ropeMen.begin(), ropeMen.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
    for (size_t i = 0; i + 1 < ropeMen.size(); i++)
      if (i % 4 != 3 && ropeMen[i + 1].first - ropeMen[i].first < 7.0f) rope(ropeMen[i].second, ropeMen[i + 1].second);
  }
  // the lamps, tents and fire, upside down in the lake
  if (t < GROUPS[0].t0 + 0.3f) {
    auto mirror = [&](vec3 p, vec3 col, float px) {
      vec3 m(p.x, 2 * LAKE_Y - p.y, p.z);
      vec3 d = m - F.cam.pos;
      if (d.y >= -0.1f) return;
      vec3 hit = F.cam.pos + d * ((LAKE_Y - F.cam.pos.y) / d.y);
      if (std::hypot((hit.x - LAKE_X) / LAKE_RX, (hit.z - LAKE_Z) / LAKE_RZ) > 0.86f) return;
      Proj q = project(m);
      if (!q.ok) return;
      // a smeared streak broken by ripples, not a row of dots
      for (int k = 0; k < 18; k++) {
        float y = q.y + (k - 4) * 2.2f;
        float ripple = std::max(0.0f, 0.55f + 0.9f * noise1(y * 0.23f - t * 5.0f, 83));
        dot2d(q.x + 3.5f * noise1(y * 0.11f + t * 2.2f, 81), y, px * 0.95f, col * (0.075f * ripple * (1 - k / 19.0f)), 0);
      }
    };
    for (const Climber& c : climbers)
      if (t > c.litAt) mirror(climberPos(c, t) + vec3(0, 1.1f, 0), vec3(1.3f, 0.82f, 0.35f), 5.0f);
    for (const Inst& tn : world->tents) mirror(tn.posScale.xyz() + vec3(0, 1.0f, 0), vec3(1.1f, 0.45f, 0.10f), 8.0f);
    mirror(fp + vec3(0, 2, 0), vec3(2.4f, 1.1f, 0.3f), 13.0f);
  }

  // ---------------------------------------------------------------- the lanterns
  std::vector<Glass> glasses;
  const Group& ringG = GROUPS[RING_VIEW];
  const float lastIn = GROUPS[NGROUPS - 1].t0;
  auto window = [&](float tin, float tout) { return sat((t - tin) / 0.02f) * (1 - sat((t - tout) / 0.035f)); };
  auto sharpness = [&](float tin, float tout) { return sat((t - tin + 0.10f) / 0.12f) * (1 - sat((t - tout) / 0.10f)); };
  for (int r = 1; r <= NVIP; r++) {
    // on the way up
    if (r > 6 && t < T_LIFT && (r > INNER || t < ringG.t0 - 0.30f)) {
      const Lantern& ln = trail[r];
      const Group& G = GROUPS[ln.group];
      float tin = secondOfShot(ln.group) ? G.t0 + 0.07f : igniteTime(G, ln.slot);
      float born = secondOfShot(ln.group) ? GROUPS[ln.group - 1].t0 + 0.05f : tin;
      if (t >= born) {
        Glass g;
        g.rank = r, g.orb = ln.orb, g.foot = ln.foot, g.D = ln.D, g.font = ln.font, g.tin = tin, g.w0 = ln.w0;
        g.name = window(tin, leaveTime(G)), g.sharp = sharpness(tin, leaveTime(G)), g.born = sat((t - born) / 0.02f), g.pop = sat((t - born) / 0.16f);
        glasses.push_back(g);
      }
    }
    // by the fire
    if (r <= INNER && t < T_LIFT) {
      float born = r > 6 ? ringG.t0 - 0.30f : ringLight(r);
      if (t < born) continue;
      vec3 gr = seatGround(r);
      Glass g;
      g.rank = r, g.foot = gr, g.orb = gr + vec3(0, SEAT_UP, 0), g.D = seatD(r), g.seat = true, g.ring = true;
      float tin = ringLight(r), tout = leaveTime(ringG);
      g.font = r == 1 ? 42.0f : 36.0f;
      if (r <= 6) {
        for (int gi = RING_VIEW + 1; gi < NGROUPS; gi++) {
          if (GROUPS[gi].rank[0] != r || t < GROUPS[gi].t0 - 0.12f) continue;
          tin = GROUPS[gi].t0 + 0.08f, tout = r == 1 ? T_LIFT - 0.12f : leaveTime(GROUPS[gi]);
          g.font = std::min(soloFont(r), 820.0f * 128.0f / text.at("h" + std::to_string(r)).adv);
          g.ring = false;
        }
      }
      if (r == 1) g.D = lerpf(g.D, 2.95f, smooth(lastIn - 0.34f, lastIn + 0.10f, t));
      g.name = window(tin, tout), g.sharp = sharpness(tin, tout), g.born = sat((t - born) / 0.02f), g.pop = sat((t - born) / 0.16f), g.tin = tin;
      glasses.push_back(g);
    }
  }
  // Mikael: a beacon over the summit on the way up, then in his own seat by the fire
  const float ownerIn = smooth(0.9f, 1.25f, t);
  if (ownerIn > 0 && t < T_LIFT) {
    float sit = smooth(ringG.t0 - 0.40f, ringG.t0 - 0.10f, t);
    vec3 gr = seatGround(0);
    Glass g;
    g.rank = 0, g.foot = gr, g.orb = lerp(fp + vec3(0, 5.6f, 0), gr + vec3(0, SEAT_UP, 0), sit), g.D = lerpf(3.2f, seatD(0), sit);
    bool last = t >= lastIn - 0.12f;
    g.ring = !last;
    g.name = last ? window(lastIn + 0.08f, T_LIFT - 0.12f) : window(ringG.t0 + 0.16f, leaveTime(ringG));
    g.sharp = last ? sharpness(lastIn + 0.08f, T_LIFT - 0.12f) : sharpness(ringG.t0 + 0.16f, leaveTime(ringG));
    g.born = ownerIn, g.font = last ? 60.0f : 42.0f, g.tin = ringG.t0, g.seat = sit > 0.5f;
    glasses.push_back(g);
  }
  for (Glass& g : glasses) {
    g.q = project(g.orb);
    g.d = g.q.ok ? g.D * focal / g.q.w : 0;
    if (g.rank == 0 && !atFire) g.d = std::max(g.d, 40.0f);
  }
  for (Glass& g : glasses) g.d *= 0.82f + 0.18f * easeOutBack(g.pop);
  // what the eye is on this frame: nothing else may cover it
  std::vector<Box2> busy;
  std::vector<float> busyW;
  std::vector<int> busyBy;  // rank of the lantern a box belongs to, -1 for anything else
  float focusSum = 0;
  int focusN = 0;
  auto tagBox = [&](const Glass& g, float& hw, float& hh, float& tagY, float& font) {
    std::string name = g.rank ? "h" + std::to_string(g.rank) : "owner";
    font = g.font;
    if (g.w0 > 0) font *= clampf(g.w0 / g.q.w, 0.84f, 1.16f);  // smaller the farther off
    float big = g.name > 0 ? 1.0f : g.sharp;                   // a neighbour's name is smaller
    if (g.extra > 0) font = lerpf(40.0f, font, big);
    hw = textW(name, font) * 0.5f + font * 0.40f;
    hh = font * 0.65f;
    float tuck = g.ring ? 1.0f : g.extra > 0 ? 1 - big : 0.0f;
    tagY = lerpf(g.q.y + g.d * 0.59f + font * 0.80f, g.q.y + g.d * 0.56f + 3 + font * 0.66f, tuck);
  };
  for (const Glass& g : glasses) {
    if (!g.q.ok || g.name <= 0) continue;
    float hw, hh, tagY, font;
    tagBox(g, hw, hh, tagY, font);
    busy.push_back({g.q.x - g.d * 0.60f, g.q.y - g.d * 0.72f, g.q.x + g.d * 0.60f, g.q.y + g.d * 0.62f});
    busyW.push_back(g.q.w);
    busy.push_back({g.q.x - hw - 8, tagY - hh - 8, g.q.x + hw + 8, tagY + hh + 8});
    busyW.push_back(0);  // a name is never covered, whatever stands nearer
    busyBy.push_back(g.rank), busyBy.push_back(g.rank);
    if (g.rank) focusSum += g.q.w, focusN++;
  }
  for (int c = 0; c < 5 && climbing; c++) {  // the section name in the top left corner, while it is up
    float a0, a1;
    captionWindow(c, a0, a1);
    if (t >= a0 && t < a1 + 0.2f) {
      busy.push_back({60, 56, 700, c >= 3 ? 222.0f : 166.0f});
      busyW.push_back(0), busyBy.push_back(-1);
    }
  }
  // by then everyone of the inner circle who is close enough to recognise is named, featured or not
  if (t >= GROUPS[FIRST_SOLO].t0 - 0.05f && t < T_LIFT - 0.1f) {
    std::vector<Glass*> others;
    for (Glass& g : glasses)
      if (g.q.ok && g.rank <= INNER && g.name < 1 && (g.rank || atFire)) others.push_back(&g);
    std::sort(others.begin(), others.end(), [](const Glass* a, const Glass* b) { return a->q.w < b->q.w; });
    std::vector<Box2> taken = busy;
    std::vector<int> takenBy = busyBy;
    const int fi = std::min(FRAMES - 1, std::max(0, int(t * FPS + 0.5f)));
    auto depth = [](const Box2& a, const Box2& b) {  // how far two rectangles run into each other
      return std::max(0.0f, std::min(std::min(a.x1, b.x1) - std::max(a.x0, b.x0), std::min(a.y1, b.y1) - std::max(a.y0, b.y0)));
    };
    for (Glass* g : others) {
      g->extra = 1;
      float hw, hh, tagY, font;
      tagBox(*g, hw, hh, tagY, font);
      float x = g->q.x, y = g->q.y, d = g->d;
      Box2 face{x - d * 0.52f, y - d * 0.62f, x + d * 0.52f, y + d * 0.56f}, tag{x - hw - 4, tagY - hh - 2, x + hw + 4, tagY + hh + 2};
      float half_ = hw - font * 0.40f;
      float room = std::min({face.x0 - 4, 1916 - face.x1, face.y0 - 4, 1076 - face.y1, x - half_ - 60, 1860 - x - half_, tagY - font * 0.42f - 60,
                             1020 - tagY - font * 0.5f});
      float clash = 0;
      for (size_t k = 0; k < taken.size(); k++)
        if (takenBy[k] != g->rank) clash = std::max({clash, depth(face, taken[k]), depth(tag, taken[k])});
      bool wish = d >= 92 && d <= 440 && room >= 4 && clash <= 14 && g->born >= 1;
      if (wishes) (*wishes)[size_t(fi) * SEATS + g->rank] = wish;
      float show = neighbourA.empty() ? float(wish) : neighbourA[size_t(fi) * SEATS + g->rank];
      g->extra = std::max(1e-4f, show);
      if (wish && g->name <= 0) {
        taken.push_back(face), taken.push_back(tag);
        takenBy.push_back(g->rank), takenBy.push_back(g->rank);
        busy.push_back(face), busyW.push_back(g->q.w);
        busy.push_back(tag), busyW.push_back(0);
      }
    }
  }
  if (focusN && climbing) {
    F.focus = focusSum / focusN;
    F.dof = (cur < FIRST_SOLO ? 0.55f : cur == RING_VIEW ? 0.0f : 0.9f) * smooth(GROUPS[0].t0 - 0.2f, GROUPS[0].t0 + 0.2f, t) * (1 - smooth(T_LIFT - 0.15f, T_LIFT, t));
  }
  const float focus = focusN ? focusSum / focusN : 18.0f;

  // far ones first, the featured last of all
  std::vector<const Glass*> order;
  for (const Glass& g : glasses)
    if (g.q.ok && g.q.x > -400 && g.q.x < 2320 && g.q.y > -400 && g.q.y < 1480) order.push_back(&g);
  std::sort(order.begin(), order.end(), [](const Glass* a, const Glass* b) {
    bool fa = a->sharp > 0.5f, fb = b->sharp > 0.5f;
    return fa != fb ? fb : a->q.w > b->q.w;
  });

  std::vector<Over> bodies, spray, tags;
  for (const Glass* gp : order) {
    const Glass& g = *gp;
    const vec3 warm(1.0f, 0.55f, 0.18f);
    bool inner = g.rank <= INNER;
    vec3 ring = inner ? vec3(1.0f, 0.80f, 0.30f) : vec3(1.0f, 0.72f, 0.44f);
    float x = g.q.x, y = g.q.y, d = g.d;
    float alpha = g.born;
    const float extra = g.extra > 1e-3f ? g.extra : 0.0f;
    const float crisp = std::max(g.sharp, extra);
    if (g.name <= 0 && g.sharp < 0.5f) {
      alpha *= lerpf(1.0f, extra, smooth(88.0f, 112.0f, d));
      alpha *= smooth(-4.0f, 22.0f, std::min({x - d * 0.52f, 1920 - x - d * 0.52f, y - d * 0.60f, 1080 - y - d * 0.56f}));
    }
    if (crisp < 0.5f) {  // scenery: steps aside for the one in focus, and fades if it brushes the lens
      alpha *= 1 - smooth(440.0f, 500.0f, d);
      Box2 me{x - d * 0.5f, y - d * 0.5f, x + d * 0.5f, y + d * 0.5f};
      for (size_t k = 0; k < busy.size(); k++)
        if (me.hits(busy[k]) && (g.q.w < busyW[k] || busyW[k] == 0)) alpha *= g.rank ? 0.0f : 0.10f;
      if (g.rank == 0 && !atFire) alpha *= smooth(60.0f, 96.0f, std::min({x - d * 0.5f, 1920 - x - d * 0.5f, y - d * 0.5f, 1080 - y - d * 0.5f}));
    }
    // the light it throws on the snow
    addLight(g.orb - vec3(0, g.D * 0.35f, 0), 4.2f * g.D, warm * (lerpf(1.3f, 2.7f, g.sharp) * g.born * (0.85f + 0.3f * pulse_)));
    // the staff it is planted on (none left standing bare when its glass has stepped aside)
    float top = g.orb.y - g.D * 0.55f - g.foot.y;
    if (top > 0.4f && !(g.rank == 0 && !atFire) && alpha > 0.05f)
      F.staffs.push_back({vec4(g.foot, 1.15f), vec4(0, 0.5f, 0, top / (3.2f * 1.15f) - 1.0f)});
    if (alpha <= 0.004f) continue;
    float blur = (1 - crisp) * std::max(sat(std::fabs(g.q.w - focus) / 9.0f), smooth(100.0f, 150.0f, d) * 0.88f);
    // glow in the cold air, cut off by whatever stands in front
    dot2d(x, y, d * 0.95f, vec3(0.36f, 0.18f, 0.055f) * (alpha * lerpf(0.55f, 1.0f, g.sharp) * (inner ? 1.4f : 1.0f) * (0.8f + 0.35f * pulse_)), 0, g.q.z);
    dotW(g.orb, g.D * 1.7f, vec3(0.085f, 0.044f, 0.016f) * (alpha * (0.8f + 0.3f * pulse_)), 0, 18);
    dot2d(x, y + d * 0.57f, d * 0.11f, vec3(3.2f, 1.6f, 0.4f) * (alpha * flick), 0, g.q.z);

    Over o = disc(g.rank, x, y, d, ring, alpha, g.rank);
    if (g.rank == 0) {
      o.soft = 0;
      o.gold = d > 80 ? 1.0f : 0.0f;
      o.b = std::max(2.5f, d * 0.027f);
    } else {
      o.gold = inner ? 1.0f : 0.0f;
    }
    o.fire = g.seat ? 0.55f + 0.45f * noise1(t * 9.0f + g.rank, 91) : 0.2f;
    o.bright = lerpf(0.80f, 1.0f, crisp);
    o.blur = blur;
    o.haze = (1 - crisp) * smooth(22.0f, 85.0f, g.q.w) * 0.55f;
    o.z = g.q.w - 0.2f;
    o.behind = g.q.w > fireDepth + 1.0f ? 1.0f : 0.0f;
    bodies.push_back(o);

    if (g.sharp > 0.5f && d > 170.0f && g.rank) {  // blown snow between the glass and us
      float f = g.sharp * alpha;
      for (int i = 0; i < 30; i++) {
        uint32_t id = uint32_t(g.rank) * 211 + i;
        float u = fractf(hash1(id) + t * (0.30f + 0.35f * hash1(id + 1))) - 0.5f;
        float v = fractf(hash1(id + 2) + t * (0.10f + 0.12f * hash1(id + 3))) - 0.5f;
        float r = 1.5f + 5.5f * std::pow(hash1(id + 4), 3.0f);
        spray.push_back(puffOv(x + u * d * 1.9f, y + v * d * 1.5f + u * d * 0.25f, r, {0.86f, 0.91f, 1.0f}, 0.62f * f * (1 - std::fabs(u) * 1.7f)));
      }
      for (int i = 0; i < 6; i++) {  // a skein of spindrift across the foot of the lantern
        uint32_t id = uint32_t(g.rank) * 977 + i;
        float u = fractf(hash1(id) + t * (0.42f + 0.2f * hash1(id + 1))) - 0.5f;
        spray.push_back(puffOv(x + u * d * 1.7f, y + d * (0.40f + 0.18f * hash1(id + 2)) - u * d * 0.10f, d * (0.10f + 0.10f * hash1(id + 3)),
                               {0.62f, 0.70f, 0.92f}, 0.20f * f * (1 - std::fabs(u) * 1.8f)));
      }
    }

    if (g.name > 0 || extra > 0) {
      std::string name = g.rank ? "h" + std::to_string(g.rank) : "owner";
      float hw, hh, tagY, font;
      tagBox(g, hw, hh, tagY, font);
      // gone before any letter of it could reach the margin while the camera moves on
      float half_ = textW(name, font) * 0.5f;
      float a = std::max(g.name, extra) * sat(std::min({x - half_ - 60, 1860 - x - half_, tagY - font * 0.42f - 60, 1020 - tagY - font * 0.5f}) / 5.0f);
      // two short cords carry the tag, which hangs level
      for (int side = -1; side <= 1; side += 2)
        tags.push_back(lineOv(x + side * d * 0.10f, y + d * 0.52f, x + side * std::min(hw * 0.55f, d * 0.34f), tagY - hh + 3, std::max(1.3f, d * 0.007f), ring * 0.85f, a));
      tags.push_back(pillOv(x, tagY, hw, hh, a, ring, inner ? 1.0f : 0.65f, g.rank));
      tags.push_back(textOv(name, x, tagY, font, a, g.rank ? vec3(1, 1, 1) : vec3(1.0f, 0.86f, 0.52f), 0, g.rank));
      if (g.rank && g.name > 0) burst(x, y, g.tin + 0.03f, g.rank * 17 + 3, g.ring ? 14 : g.rank == 1 ? 90 : inner ? 54 : 30, d * (g.rank == 1 && !g.ring ? 1.15f : 0.85f), vec3(3.2f, 2.0f, 0.8f));
      if (g.rank == 1 && !g.ring && g.name > 0)
        for (int i = 0; i < 30; i++) {
          float an = TAU * i / 30 + t * 0.7f;
          float rr = d * (0.60f + 0.035f * std::sin(t * 3 + i * 2.1f));
          float tk = std::pow(0.5f + 0.5f * std::sin(t * 5 + i * 1.7f), 3.0f);
          dot2d(x + std::cos(an) * rr, y + std::sin(an) * rr, 8 + 15 * tk, vec3(3.0f, 2.0f, 0.6f) * ((0.25f + tk) * a), 2);
        }
    }
  }

  // the crowd on the path: faces without names, small, behind everyone else
  for (auto& [p, layer] : faces) {
    Proj q = project(p);
    if (!q.ok || t >= T_LIFT + 0.3f) continue;
    float d = std::min(1.7f * focal / q.w, 66.0f);
    if (d < 17.0f) continue;
    Box2 me{q.x - d * 0.55f, q.y - d * 0.55f, q.x + d * 0.55f, q.y + d * 0.55f};
    bool covered = false;
    for (const Box2& b : busy)
      if (me.hits(b)) covered = true;
    float edge = smooth(60.0f, 96.0f, std::min({me.x0, 1920 - me.x1, me.y0, 1080 - me.y1}));
    if (covered || edge <= 0) continue;
    Over o = disc(layer, q.x, q.y, d, {0.85f, 0.62f, 0.38f}, 0.92f * (1 - smooth(T_LIFT, T_LIFT + 0.3f, t)) * edge, 0);
    o.lantern = 0;
    o.b = std::max(1.4f, d * 0.04f);
    o.bright = 0.74f;
    o.z = q.w - 0.3f;
    F.over.push_back(o);
  }
  F.over.insert(F.over.end(), bodies.begin(), bodies.end());
  F.over.insert(F.over.end(), spray.begin(), spray.end());
  F.over.insert(F.over.end(), tags.begin(), tags.end());

  // ---------------------------------------------------------------- the whole company, in two rings
  const vec3 goldC(1.0f, 0.78f, 0.34f);
  if (t >= T_HERO - 0.05f) {
    // it opens close on the two in the middle and draws back until both rings are in
    float zoom = heroZoom(t);
    float appear = smooth(T_HERO + 0.05f, T_HERO + 0.45f, t);
    auto place = [&](float x, float y) { return vec2(HERO_CX + (x - HERO_CX) * zoom, HERO_CY + (y - HERO_CY) * zoom); };
    // where each one goes when the rings fold into the constellation of the end card:
    // equal steps along an oval, from beside Mikael's badge up both sides
    auto starSpot = [&](int r) {
      const float A = 800, B = 442;
      int k = (r - 1) / 2;
      float side = r % 2 ? 1.0f : -1.0f;
      float want = 0.27f + 0.71f * (k / 16.0f), run = 0, total = 0;
      for (int i = 0; i < 90; i++) {
        float th = PI * (i + 0.5f) / 90;
        total += std::hypot(A * std::cos(th), B * std::sin(th));
      }
      float th = PI;
      for (int i = 0; i < 90; i++) {
        float a = PI * (i + 0.5f) / 90;
        float step = std::hypot(A * std::cos(a), B * std::sin(a));
        if (run + step >= want * total) {
          th = PI * (i + (want * total - run) / step) / 90;
          break;
        }
        run += step;
      }
      return vec2(960 + side * A * std::sin(th), 536 + B * std::cos(th));
    };
    // they swing round the number to get there, outward first, and never cross it
    auto around = [&](vec2 from, vec2 to, float k) {
      const vec2 c(960, 536), s(800, 442);
      vec2 a((from.x - c.x) / s.x, (from.y - c.y) / s.y), b((to.x - c.x) / s.x, (to.y - c.y) / s.y);
      float ra = std::max(0.02f, length(a)), rb = length(b);
      float ta = std::atan2(a.y, a.x), turn = std::atan2(b.y, b.x) - ta;
      turn -= TAU * std::floor(turn / TAU + 0.5f);
      float out = easeOut(sat(k * 2.2f));
      float r = lerpf(ra, rb, out), th = ta + turn * k;
      return vec2(c.x + std::cos(th) * r * s.x, c.y + std::sin(th) * r * s.y);
    };
    // thin continuous rings, so the two circles read before any name does
    for (int ringNo = 0; ringNo < 2; ringNo++) {
      float A = ringNo ? RING2_A : RING1_A, B = ringNo ? RING2_B : RING1_B;
      float a = appear * (1 - sat((t - T_CARD) / 0.25f)) * (ringNo ? 0.30f : 0.50f);
      if (a <= 0.004f) continue;
      vec2 last = place(HERO_CX + A, HERO_CY);
      for (int i = 1; i <= 120; i++) {
        float th = TAU * i / 120;
        vec2 p = place(HERO_CX + A * std::cos(th), HERO_CY + B * std::sin(th));
        F.over.push_back(lineOv(last.x, last.y, p.x, p.y, 2.0f, goldC * 0.75f, a, 0.8f));
        last = p;
      }
    }
    // the constellation's threads
    if (cardIn > 0.4f)
      for (int r = 1; r + 2 <= NVIP; r++) {
        vec2 a = starSpot(r), b = starSpot(r + 2);
        F.over.push_back(lineOv(a.x, a.y, b.x, b.y, 1.6f, goldC * 0.7f, 0.34f * smooth(0.4f, 1.0f, cardIn), 0.9f));
      }
    // everyone else is a light: no faces too small to know
    for (size_t i = 0; i < crowdSlots.size(); i++) {
      float at = T_RING + 0.30f + 0.007f * i;
      float u = easeOut(sat((t - at) / 0.35f));
      if (u <= 0) continue;
      const vec3& s = crowdSlots[i];
      vec2 p = place(s.x, s.y);
      float x = p.x + 2.5f * std::sin(t * 1.1f + i), y = p.y + 3.0f * std::sin(t * 1.4f + i * 1.9f);
      // on the card they gather into arcs inside the constellation
      if (cardIn > 0) {
        float side = i % 2 ? 1.0f : -1.0f;
        float th = 0.58f + 2.0f * hash1(uint32_t(i) * 5 + 3);
        float reach = 540.0f + 130.0f * hash1(uint32_t(i) * 5 + 4);
        vec2 q = around({x, y}, vec2(960 + side * reach * std::sin(th), 540 + 380.0f * std::cos(th)), cardIn);
        x = q.x, y = q.y;
      }
      float twinkle = u * (0.75f + 0.25f * std::sin(t * 3.1f + i * 2.7f));
      float rad = s.z * (0.55f + 0.45f * zoom);
      dot2d(x, y, rad * 2.6f, vec3(0.42f, 0.22f, 0.065f) * twinkle, 0);
      dot2d(x, y, rad * 0.75f, vec3(3.4f, 2.1f, 0.85f) * twinkle, 1);
    }
    std::vector<Over> heroTags;
    for (int r = NVIP; r >= 1; r--) {  // rank 1 drawn last, on top
      const HeroSlot& s = hero[r];
      float at = ringTime(r);
      if (t < at) continue;
      float u = sat((t - at) / 0.45f);
      float k = easeOut(u);
      vec2 to = place(s.x, s.y);
      float x = lerpf(HERO_CX, to.x, k), y = lerpf(HERO_CY - 60, to.y, k) - 40 * std::sin(PI * k);
      float d = s.d * zoom * std::max(0.12f, easeOutBack(u));
      float alpha = smooth(0, 0.25f, u);
      vec2 star = starSpot(r);
      if (cardIn > 0) {
        vec2 q = around({x, y}, star, cardIn);
        x = q.x, y = q.y;
      }
      x += 2.0f * std::sin(t * 1.3f + r * 2.3f), y += 2.0f * std::sin(t * 1.7f + r * 1.1f);
      d = lerpf(d, r <= INNER ? 70.0f : 56.0f, cardIn);
      bool inner = r <= INNER;
      vec3 ring = inner ? vec3(1.0f, 0.80f, 0.30f) : vec3(0.92f, 0.70f, 0.50f);
      dot2d(x, y, d * 0.95f, vec3(0.22f, 0.11f, 0.035f) * (alpha * (inner ? 1.6f : 1.0f) * (0.75f + 0.45f * pulse_ + 0.2f * noise1(t * 8 + r, 95))), 0);
      if (t < T_CARD) burst(to.x, to.y, at + 0.34f, r * 29 + 1, inner ? 14 : 7, s.d * 0.85f, vec3(2.4f, 1.6f, 0.7f));
      Over o = disc(r, x, y, d, ring, alpha, r);
      o.gold = inner ? 1.0f : 0.0f;
      o.fire = inner ? 0.45f + 0.45f * noise1(t * 9.0f + r, 91) : 0.1f;
      o.bright = lerpf(1.0f, 0.88f, cardIn);
      F.over.push_back(o);
      std::string name = "h" + std::to_string(r);
      float font = s.font * zoom;
      float hw = textW(name, font) * 0.5f + font * 0.34f, hh = font * 0.64f;
      float tagY = y + d * 0.59f + font * 0.68f;
      // a name appears once the whole of it is inside the picture
      float half_ = textW(name, font) * 0.5f;
      float inside = std::min({x - half_ - 60, 1860 - x - half_, tagY - font * 0.42f - 60, 1020 - tagY - font * 0.5f});
      inside = std::min({inside, x - d * 0.55f, 1920 - x - d * 0.55f, y - d * 0.62f});  // and its face, uncut
      float a = sat((u - 0.70f) / 0.06f) * tagOut * sat(inside / 4.0f);
      if (a > 0.004f) {
        heroTags.push_back(pillOv(x, tagY, hw, hh, a, ring, 1.0f, r));
        heroTags.push_back(textOv(name, x, tagY, font, a, {1, 1, 1}, 0, r));
      }
      if (r == 1 && t < T_CARD) {
        for (int i = 0; i < 20; i++) {
          float an = TAU * i / 20 + t * 0.6f;
          float tk = std::pow(0.5f + 0.5f * std::sin(t * 4 + i * 2.3f), 3.0f);
          dot2d(x + std::cos(an) * d * 0.62f, y + std::sin(an) * d * 0.62f, 6 + 10 * tk, vec3(2.4f, 1.6f, 0.5f) * ((0.2f + tk) * alpha), 2);
        }
      }
    }
    F.over.insert(F.over.end(), heroTags.begin(), heroTags.end());
  }

  // words that must be read sit on a soft pool of dark
  if (cardIn > 0) {
    addShade(960, 548, 640, 130, 0.80f * cardIn);
    addShade(960, 735, 800, 200, 0.62f * cardIn);
    addShade(960, 884, 520, 130, 0.55f * cardIn);
  }

  // ---- Mikael in the middle of the rings, then in his badge on the card ----
  if (t >= T_LIFT) {
    Proj q = project(fp + vec3(0, 5.6f, 0));
    float ox = q.ok ? q.x : 960, oy = q.ok ? q.y : 700, od = q.ok ? std::max(40.0f, 3.2f * focal / q.w) : 40;
    // let go of him as the camera leaves the fire
    Cam left = creep(NGROUPS - 1, T_LIFT);
    vec3 was = screenOf(left, seatGround(0) + vec3(0, SEAT_UP, 0));
    float w = 1 - smooth(T_LIFT - 0.02f, T_LIFT + 0.50f, t);
    ox = lerpf(ox, was.x, w), oy = lerpf(oy, was.y, w), od = lerpf(od, seatD(0) * focalOf(left.fov) / was.z, w);
    float zoom = heroZoom(t);
    float toRing = easeIO(sat((t - T_HERO - 0.05f) / 0.55f));
    ox = lerpf(ox, HERO_CX + (hero[0].x - HERO_CX) * zoom, toRing);
    oy = lerpf(oy, HERO_CY + (hero[0].y - HERO_CY) * zoom, toRing);
    od = lerpf(od, hero[0].d * zoom, toRing);
    // the badge on the card: his picture and his name wearing the same beads
    const float font = 58;
    float hw = textW("owner", font) * 0.5f + font * 0.50f, hh = font * 0.74f;
    const float bd = 112, gap = 34;
    float left0 = 960 - (bd + gap + 2 * hw) * 0.5f;
    float home = easeIO(sat((t - T_CARD) / 0.42f));  // gets there before the words do
    ox = lerpf(ox, left0 + bd * 0.5f, home) - 170 * std::sin(PI * home);  // round them, not through them
    oy = lerpf(oy, 884, home), od = lerpf(od, bd, home);
    dot2d(ox, oy, od * 1.05f, vec3(0.46f, 0.21f, 0.045f) * ((1 - cardIn * 0.5f) * flick), 0);
    Over o = disc(0, ox, oy, od, goldC, 1, 0);
    o.lantern = 0;
    o.soft = 0;
    o.b = std::max(2.5f, od * 0.027f);
    o.gold = od > 80 ? 1.0f : 0.0f;
    o.fire = 0.45f + 0.45f * noise1(t * 9.0f, 97);
    F.over.push_back(o);
    float ringShot = sat((t - T_HERO - 0.55f) / 0.07f) * tagOut;
    if (ringShot > 0) {
      float f = hero[0].font * zoom;
      float tagY = oy + od * 0.5f + f * 0.95f + 6;
      float w2 = textW("owner", f) * 0.5f + f * 0.34f;
      F.over.push_back(pillOv(ox, tagY, w2, f * 0.64f, ringShot, goldC, 1.0f));
      addText("owner", ox, tagY, f, ringShot, {1.0f, 0.86f, 0.52f}, 0);
    }
    float badge = easeOut(sat((t - T_CARD - 0.22f) / 0.3f));
    if (badge > 0) {
      float px = left0 + bd + gap + hw;
      Over p = pillOv(px, 884, hw, hh, badge, goldC, 1.0f);
      p.lantern = 1;
      float R = bd * 0.5f, ringW = std::max(2.5f, bd * 0.027f);
      p.bright = ringW * 0.52f;                 // bead radius, as on the avatar
      p.glow = TAU * (R + ringW * 1.45f) / 28;  // and the same spacing
      p.fire = ringW * 1.45f;
      F.over.push_back(p);
      addText("owner", px, 884, font, badge, {1.0f, 0.88f, 0.55f}, 0);
    }
  }

  // ---- opening line ----
  {
    float a = smooth(0.06f, 0.28f, t) * (1 - smooth(T_DIVE + 0.22f, T_DIVE + 0.45f, t));
    addShade(960, 160, 660, 96, 0.5f * a);
    addText("intro", 960, 160 + 14 * (1 - easeOut(sat((t - 0.06f) / 0.7f))), 86, a, {1.0f, 0.93f, 0.80f});
  }

  // ---- where we are on the climb: always the top left corner ----
  if (climbing) {
    for (int c = 0; c < 5; c++) {
      float a0, a1;
      captionWindow(c, a0, a1);
      if (t < a0 || t >= a1 + 0.2f) continue;
      float a = sat((t - a0) / 0.06f) * (1 - sat((t - a1) / 0.18f));
      std::string name = "c" + std::to_string(c);
      float font = 54, w = textW(name, font), x = 88 + w * 0.5f + 34, y = 106;
      F.over.push_back(pillOv(x, y, w * 0.5f + 34, 42, a, {1.0f, 0.78f, 0.40f}, 1.0f));
      addText(name, x, y, font, a, {1.0f, 0.92f, 0.72f}, 0);
      for (int i = 0; i < 40; i++) dot2d(x + w * 0.5f + 48 + i * 4.5f, y, 3.2f, vec3(1.8f, 1.1f, 0.45f) * (a * 0.8f * (1 - i / 40.0f)), 0);
      if (c >= 3) {
        float iw = textW("inner", 34), ix = 96 + iw * 0.5f;
        addShade(ix, 186, iw * 0.82f, 46, 0.78f * a);
        addText("inner", ix, 186, 34, a, {1.0f, 0.78f, 0.30f}, 0.8f);
      }
    }
  }

  // ---------------------------------------------------------------- 150
  {
    // it forms in the sky, steps aside for the company, and returns as the hero of the end card
    bool card = t >= T_CARD - 0.02f;
    F.digitsAt = card ? vec2(960, 322 + 14 * (1 - easeOut(sat((t - T_CARD) / 0.9f)))) : vec2(960, 478);
    F.digitsH = card ? 326 * (0.94f + 0.06f * easeOut(sat((t - T_CARD) / 0.9f))) : 420 * (1 + 0.06f * sat((t - T_BOOM) / (T_HERO - T_BOOM))) * (1 + 0.05f * F.boom);
    F.write = card ? 1.0f : sat((t - T_PEN0) / (T_PEN1 - T_PEN0));
    F.digitsA = card ? smooth(T_CARD + 0.16f, T_CARD + 0.62f, t)
                     : smooth(T_PEN0 - 0.35f, T_PEN0, t) * (1 - smooth(T_HERO - 0.20f, T_HERO + 0.07f, t));
    auto onSky = [&](vec2 p) { return vec2(F.digitsAt.x + p.x * F.digitsH, F.digitsAt.y - p.y * F.digitsH); };

    // the lanterns rise on either side of the number and pour into it: none ever passes in front
    if (t >= T_LIFT && t < T_HERO) {
      for (size_t i = 0; i < climbers.size(); i++) {
        const Climber& c = climbers[i];
        float h1 = hash1(uint32_t(i) * 11 + 1), h2 = hash1(uint32_t(i) * 11 + 2);
        int r = c.vip;
        float t0 = r ? T_LIFT + (NVIP - r) * 0.006f : T_LIFT + 0.45f * h1;
        float rise = r ? 1.25f : 1.15f + 0.4f * h2;
        float u = sat((t - t0) / rise);
        if (u <= 0) continue;
        vec3 from = !r ? climberPos(c, t) + vec3(0, 1.5f, 0) : r <= INNER ? seatGround(r) + vec3(0, SEAT_UP, 0) : trail[r].orb;
        Proj lamp = project(from);
        vec2 s = lamp.ok ? vec2(clampf(lamp.x, -150, 2070), clampf(lamp.y, 800, 1200)) : vec2(300 + 1320 * h1, 1180);
        float side = r ? (r % 2 ? 1.0f : -1.0f) : (h1 < 0.5f ? -1.0f : 1.0f);
        float up = r ? ((r - 1) / 2) / 16.0f : h2;
        vec2 e(960 + side * (610.0f + 190.0f * std::sin(up * PI) + 40 * (h1 - 0.5f)), 790 - 620 * up);
        auto path = [&](float k) {
          vec3 p = bezier({s.x, s.y, 0}, {lerpf(s.x, e.x, 0.75f), std::max(s.y - 40, 800.0f), 0}, {e.x + side * 40, e.y + 230, 0}, {e.x, e.y, 0}, k);
          return vec2(p.x, p.y);
        };
        float pour = sat((t - t0 - rise * 0.80f) / 0.55f);  // giving itself to the number
        vec2 p = path(easeIO(u));
        float a = smooth(0, 0.08f, u) * (1 - smooth(0.25f, 0.85f, pour));
        for (int m = 1; m < 7 && a > 0; m++) {
          vec2 q = path(easeIO(sat(u - 0.025f * m)));
          dot2d(q.x, q.y, 7.0f - 0.7f * m, vec3(2.4f, 1.3f, 0.45f) * (a * (1 - m / 7.0f) * 0.7f), 0);
        }
        if (pour > 0 && pour < 1) {  // a stream of sparks from the lantern into its stroke
          vec2 to = onSky(digitPoint(r ? (r - 0.5f) / NVIP : fractf(h1 * 7.3f)));
          int n = r ? 11 : 3;
          for (int m = 0; m < n; m++) {
            float v = sat(pour * 1.7f - 0.07f * m);
            if (v <= 0 || v >= 1) continue;
            vec3 b = bezier({p.x, p.y, 0}, {lerpf(p.x, to.x, 0.35f), p.y - 60 - 40 * h2, 0}, {lerpf(p.x, to.x, 0.75f), to.y - 30, 0}, {to.x, to.y, 0}, easeIO(v));
            dot2d(b.x, b.y, 5.5f, vec3(1.6f, 2.4f, 1.3f) * (std::sin(v * PI) * (r ? 1.0f : 0.7f)), 1);
          }
        }
        if (a <= 0.004f) continue;
        if (r) {
          float d = lerpf(r <= INNER ? 104.0f : 80.0f, r <= INNER ? 78.0f : 62.0f, easeIO(u)) * (1 - 0.5f * pour);
          dot2d(p.x, p.y, d * 1.1f, vec3(0.55f, 0.28f, 0.08f) * a, 0);
          F.over.push_back(disc(r, p.x, p.y, d, {1.0f, 0.76f, 0.38f}, a, 0));
        } else {  // a plain paper lantern
          float sz = lerpf(13.0f, 7.0f, u);
          dot2d(p.x, p.y, sz * 3.2f, vec3(0.55f, 0.28f, 0.07f) * a, 0);
          dot2d(p.x, p.y, sz, vec3(4.0f, 2.2f, 0.7f) * a, 1);
        }
      }
    }

    // ribbons of aurora sweep in as one band and curl into the digits; they never stop moving
    if (F.digitsA > 0.002f) {
      const int STRANDS = 17;
      for (int k_ = 0; k_ < STRANDS; k_++) {
        bool veil = k_ < 4, core = k_ == 8 || k_ == 9;
        float h = hash1(k_ * 131 + 7), h2 = hash1(k_ * 131 + 9);
        float off0 = core ? (k_ == 8 ? -0.009f : 0.010f) : veil ? (h - 0.5f) * 0.075f : (h - 0.5f) * 0.115f;
        for (const auto& stroke : strokePts) {
          size_t N = stroke.size();
          std::vector<vec2> pos(N);
          std::vector<float> wid(N);
          std::vector<vec3> col(N);
          for (size_t i = 0; i < N; i++) {
            const DigitPoint& dp = stroke[i];
            float ug = dp.ug;
            float own = dp.len > 0 && !dp.closed ? sat(dp.s / dp.len) : 0.5f;  // timed within each stroke, so no digit lags
            float settle = easeIO5((t - (T_PEN0 - 0.08f + 0.07f * own + 0.010f * k_)) / 0.80f);
            // noise along the stroke; on the closed 0 it must come back to where it began
            auto along = [&](float freq, float speed, uint32_t seed) {
              float v = noise1(dp.s * freq + t * speed, seed);
              if (!dp.closed) return v;
              float w = smooth(dp.len - 0.30f, dp.len, dp.s);
              return lerpf(v, noise1((dp.s - dp.len) * freq + t * speed, seed), w);
            };
            float wob = 0.030f * along(6.0f, 0.85f, 40 + k_) + 0.015f * along(17.0f, -1.6f, 70 + k_);
            float fray = std::exp(-dp.endDist / 0.09f);
            vec2 settled = dp.p + dp.n * (off0 * (1 + 0.9f * fray + 2.2f * dp.tail) + wob * (core ? 0.45f : 1.0f));
            // on the way in the strands travel together as a few broad, parallel waves
            float lane = float(k_ % 3) - 1.0f;
            vec2 flowing(-1.70f + 3.4f * ug + 0.10f * std::sin(t * 1.7f + k_ * 0.12f),
                         0.22f + lane * 0.17f + 0.20f * std::sin(ug * 6.4f + t * 2.4f + lane * 1.3f + k_ * 0.05f) + (k_ - STRANDS / 2) * 0.007f);
            float swirl = settle * (1 - settle) * 4;
            vec2 p = flowing + (settled - flowing) * settle + vec2(std::sin(ug * 5 + k_ * 0.08f), std::cos(ug * 6 + k_ * 0.08f)) * (0.09f * swirl);
            pos[i] = onSky(p);
            float thick = veil ? 0.040f : core ? 0.0135f : 0.0045f + 0.0075f * h2;
            wid[i] = F.digitsH * lerpf(0.020f, thick, settle) * std::max(0.35f, 1 + (0.15f + 0.60f * settle) * along(8.0f, -2.0f, 90 + k_));
            float up = sat(dp.p.y * 1.05f + 0.5f + off0 * 3.0f);
            float shift = 0.5f + 0.5f * std::sin(t * 1.3f + ug * 6 + k_ * 0.4f);
            vec3 c = lerp(vec3(0.05f, 1.0f, 0.42f), vec3(0.10f, 0.76f, 1.0f), sat(up * 1.5f * (0.55f + 0.45f * shift)));
            c = lerp(c, vec3(0.62f, 0.20f, 1.0f), sat((up - 0.70f) * 2.4f + (veil && k_ % 2 ? 0.35f : 0.0f)));
            if (core) c = lerp(c, vec3(0.86f, 1.0f, 0.93f), 0.58f * settle);
            float tip = smooth(0.0f, 0.22f, dp.endDist);  // loose silk thins out at both ends
            float curlFade = 1 - dp.tail * dp.tail;
            wid[i] *= lerpf(0.10f + 0.90f * tip, 1.0f - 0.6f * dp.tail, settle);
            float inten = lerpf(0.13f, veil ? 0.100f : core ? 0.60f : 0.22f + 0.16f * h, settle) * curlFade * lerpf(tip, 1.0f, settle)
                          * (1 + 0.7f * F.boom) * F.digitsA * (card ? 1.55f : 1.45f);
            col[i] = c * inten;
          }
          std::vector<vec2> nrm(N);
          bool closed = stroke.front().closed;
          for (size_t i = 0; i < N; i++) {
            size_t hi = std::min(N - 1, i + 1), lo = i ? i - 1 : 0;
            if (closed && i == 0) lo = N - 2;
            if (closed && i == N - 1) hi = 1;
            vec2 d = pos[hi] - pos[lo];
            float l = std::max(1e-4f, length(d));
            nrm[i] = {-d.y / l, d.x / l};
          }
          for (size_t i = 0; i + 1 < N; i++) {
            auto vert = [&](size_t j, float side) {
              vec2 p = pos[j] + nrm[j] * (wid[j] * side * 1.6f);
              // the glint that runs along a strand repeats every whole turn of the 0
              float u = closed ? 0.5f + 0.25f * std::sin(TAU * stroke[j].s / stroke[j].len) : stroke[j].ug;
              F.ribbons.push_back({vec4(p.x, p.y, side, u), vec4(col[j], k_ * 0.113f)});
            };
            vert(i, -1), vert(i, 1), vert(i + 1, 1);
            vert(i, -1), vert(i + 1, 1), vert(i + 1, -1);
          }
        }
      }
    }
    float fa = smooth(T_BOOM + 0.1f, T_BOOM + 0.3f, t) * (1 - sat((t - T_HERO + 0.05f) / 0.12f));
    float rise = 22 * (1 - easeOut(sat((t - T_BOOM - 0.1f) / 0.4f)));
    addShade(960, 782 + rise, 540, 92, 0.6f * fa);
    addText("followers", 960, 782 + rise, 82, fa, {0.92f, 1.0f, 0.96f});
  }

  // ---- thank you ----
  if (cardIn > 0) {
    for (Sprite& s : F.sprites) {  // a calm backdrop: the mountain's lamps step back
      if (s.xyzr.z < 0) continue;
      float k = 1 - 0.80f * cardIn;
      s.rgbs.x *= k, s.rgbs.y *= k, s.rgbs.z *= k;
    }
    float a = easeOut(sat((t - T_CARD - 0.14f) / 0.3f));
    float rise = 24 * (1 - a);
    addText("followers", 960, 548 + rise * 0.5f, 74, a, {0.80f, 1.0f, 0.90f}, 0.8f);
    float a2 = easeOut(sat((t - T_CARD - 0.28f) / 0.3f)), rise2 = 24 * (1 - a2);
    addText("thanks", 960, 678 + rise2, 158, a2, {1.0f, 0.95f, 0.86f}, 0.40f);
    addText("climb", 960, 777 + rise2, 46, a2, {1.0f, 0.96f, 0.90f}, 0.7f);
    burst(960, 322, T_CARD + 0.45f, 77, 46, 330, vec3(1.6f, 2.2f, 1.4f));
  }
  return F;
}
