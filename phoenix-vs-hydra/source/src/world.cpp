#include "world.h"

static const vec3 kCyan(0.04f, 0.72f, 0.88f), kBlue(0.10f, 0.28f, 1.0f), kViolet(0.42f, 0.14f, 1.0f), kTeal(0.04f, 0.85f, 0.52f);

static vec3 side(const Path& p, float s) {
  vec3 t = p.tangent(s);
  return normalize(cross(t, vec3(0, 1, 0)));
}

void Bridge::reset() {
  L.resize(n);
  R.resize(n);
  vec3 d = b - a;
  vec3 w = normalize(cross(d, vec3(0, 1, 0))) * (width * 0.5f);
  float sag = length(d) * 0.055f;
  for (int i = 0; i < n; i++) {
    float u = float(i) / (n - 1);
    vec3 p = a + d * u - vec3(0, sag * 4 * u * (1 - u), 0);
    L[i] = p - w;
    R[i] = p + w;
  }
  Lp = L;
  Rp = R;
  float arc = 0;
  for (int i = 0; i + 1 < n; i++) arc += length(L[i + 1] - L[i]);
  rest = arc / (n - 1) * 1.001f;
  snap = -1;
  gone = false;
}

void World::init() {
  as.build();
  chase = Path({{10, 22, 8}, {46, 13, 30}, {84, 10, 28}, {118, 10, 8}, {134, 10, -26}, {130, 11, -62}, {108, 13, -94}, {72, 15, -112}, {34, 18, -104}, {6, 26, -76}});

  Rng g(1234);
  // ---- colonnade lining the chase
  for (float s = 34; s < chase.total() - 24; s += 9.0f) {
    for (int sd = -1; sd <= 1; sd += 2) {
      if (g.f() < 0.10f) continue;
      vec3 c = chase.at(s + g.f(-2.5f, 2.5f)) + side(chase, s) * (float(sd) * g.f(13.5f, 18.5f));
      Column col;
      col.pos = {c.x, g.f(-1.5f, 0.5f), c.z};
      col.yaw = g.f(0, TAU);
      col.scl = g.f(0.85f, 1.15f);
      float r = g.f();
      col.kind = r < 0.55f ? 0 : r < 0.85f ? 1 : 2;
      col.tilt = g.f() < 0.2f ? g.f(0.05f, 0.2f) : g.f(0, 0.025f);
      col.tiltDir = g.f(0, TAU);
      columns.push_back(col);
    }
  }
  // columns standing in the flight line: the Phoenix weaves, the heads do not
  for (float s : {58.0f, 84.0f, 132.0f, 158.0f, 222.0f, 250.0f}) {
    float sd = std::sin(s * 0.085f) > 0 ? -1.0f : 1.0f;
    vec3 c = chase.at(s) + side(chase, s) * (sd * 5.5f);
    Column col;
    col.pos = {c.x, 0, c.z};
    col.yaw = g.f(0, TAU);
    col.scl = 1.05f;
    col.kind = 0;
    columns.push_back(col);
  }
  // temple peristyle
  for (int i = 0; i < 16; i++) {
    float a = TAU * i / 16 + 0.1f;
    Column col;
    col.pos = templePos + vec3(std::cos(a) * 24.0f, 3.0f, std::sin(a) * 24.0f);
    col.scl = 0.78f;
    col.kind = (i % 5 == 2) ? 2 : (i % 4 == 1 ? 1 : 0);
    col.yaw = a;
    columns.push_back(col);
  }
  // lonely columns about the arena and beyond
  for (int i = 0; i < 70; i++) {
    float a = g.f(0, TAU), r = g.f(62, 250);
    vec3 p(std::cos(a) * r, g.f(-6, 0), std::sin(a) * r - 40);
    if (std::fabs(p.x) < 38 && p.z > -20) continue;
    bool nearPath = false;
    for (float s = 0; s < chase.total(); s += 6)
      if (length(vec3(chase.at(s).x - p.x, 0, chase.at(s).z - p.z)) < 24) nearPath = true;
    if (nearPath) continue;
    Column col;
    col.pos = p;
    col.yaw = g.f(0, TAU);
    col.scl = g.f(0.8f, 1.35f);
    col.kind = g.i(3);
    col.tilt = g.f(0, 0.18f);
    col.tiltDir = g.f(0, TAU);
    columns.push_back(col);
  }

  // ---- rope bridges
  auto addBridge = [&](vec3 a, vec3 b) {
    Bridge br;
    br.a = a;
    br.b = b;
    br.reset();
    bridges.push_back(br);
    for (vec3 e : {a, b}) {  // pylons at both ends
      Column col;
      vec3 out = normalize(e - (a + b) * 0.5f);
      col.pos = {e.x + out.x * 1.8f, 0, e.z + out.z * 1.8f};
      col.scl = 1.15f;
      col.height = (e.y + 1.2f) / (24.0f * 1.15f);
      col.kind = 0;
      columns.push_back(col);
    }
    return int(bridges.size()) - 1;
  };
  auto across = [&](float s, float half, float y) {
    vec3 c = chase.at(s), w = side(chase, s);
    return std::make_pair(vec3(c.x, y, c.z) - w * half, vec3(c.x, y + 1.0f, c.z) + w * half);
  };
  auto A = across(112, 27, 21);
  addBridge(A.first, A.second);                      // 0: the deer flee across it
  auto B = across(194, 24, 20);
  addBridge(B.first, B.second);                      // 1: snaps in the chase
  auto C = across(288, 26, 27);
  addBridge(C.first, C.second);                      // 2
  addBridge({-52, 17, -158}, {26, 19, -178});        // 3: far bridge, with a rider
  addBridge({-104, 15, 6}, {-58, 13, 44});           // 4: left foreground
  addBridge({-60, 24, -104}, {-14, 14, -130});       // 5: to the temple

  // ---- lanterns
  auto lantern = [&](vec3 anchor, int bridge, int node, float len, float size, vec3 color) {
    Lantern l;
    l.anchor = anchor;
    l.bridge = bridge;
    l.node = node;
    l.len = len;
    l.size = size;
    l.color = color;
    lanterns.push_back(l);
  };
  for (int b = 0; b < int(bridges.size()); b++)
    for (int k = 0; k < 4; k++) {
      int node = 5 + k * 8 + g.i(3);
      lantern({}, b, node, g.f(2.2f, 5.0f), g.f(0.8f, 1.15f), (k % 2) ? vec3(0.25f, 0.85f, 1.0f) : vec3(0.30f, 1.0f, 0.75f));
    }
  for (int i = 0; i < 18; i++) {  // from column capitals along the corridor and around the temple
    int c = (i * 7 + 3) % int(columns.size());
    const Column& col = columns[c];
    if (col.kind != 0) continue;
    lantern(col.pos + vec3(3.0f * col.scl, 24.0f * col.scl * col.height, 0), -1, 0, g.f(3, 7), g.f(0.7f, 1.0f), {0.28f, 0.8f, 1.0f});
  }

  // ---- banners rotted to threads
  auto banner = [&](vec3 top, vec3 right, float w, float h, vec3 col, int bridge = -1, int node = 0) {
    Banner b;
    b.top = top;
    b.right = normalize(right);
    b.width = w;
    b.height = h;
    b.color = col;
    b.seed = g.f();
    b.bridge = bridge;
    b.node = node;
    banners.push_back(b);
  };
  vec3 bc[3] = {{0.030f, 0.075f, 0.095f}, {0.055f, 0.030f, 0.080f}, {0.040f, 0.080f, 0.055f}};
  for (int b = 0; b < int(bridges.size()); b++)
    for (int k = 0; k < 3; k++) banner({}, bridges[b].b - bridges[b].a, g.f(2.2f, 3.4f), g.f(6, 11), bc[(b + k) % 3], b, 8 + k * 10);
  for (int k = 0; k < 6; k++) {
    float a = 0.5f + k * 0.55f;
    vec3 dir(std::cos(a), 0, std::sin(a));
    banner(templePos + dir * 19.8f + vec3(0, 22, 0), vec3(-dir.z, 0, dir.x), 3.4f, g.f(12, 18), bc[k % 3]);
  }
  banner(xform(swordKingModel(), {-9, 15, 8}), xformDir(swordKingModel(), {1, 0, 0}), 6, 22, bc[1]);

  // ---- giant glowing mushrooms
  auto cluster = [&](vec3 p, float big, vec3 color, int n) {
    int v = g.i(3);
    mushrooms.push_back({p, big, g.f(0, TAU), v, color});
    for (int i = 0; i < n; i++) {
      float a = g.f(0, TAU), r = g.f(big * 0.9f, big * 2.3f);
      mushrooms.push_back({p + vec3(std::cos(a) * r, -g.f(0, big * 0.4f), std::sin(a) * r), big * g.f(0.16f, 0.5f), g.f(0, TAU), g.f() < 0.7f ? v : g.i(3), color});
    }
  };
  cluster({-40, -0.5f, 22}, 4.2f, kCyan, 6);
  cluster({44, -0.5f, -58}, 5.0f, kViolet, 6);
  cluster({-54, -0.5f, -66}, 3.4f, kTeal, 5);
  cluster({30, -0.5f, 58}, 2.0f, kBlue, 5);
  cluster({-27, -0.5f, 66}, 1.6f, kCyan, 6);
  cluster({-96, -0.5f, 36}, 6.5f, kBlue, 6);
  cluster({-122, -0.5f, -66}, 9.0f, kViolet, 5);
  cluster({108, -0.5f, -178}, 10.0f, kCyan, 5);
  cluster({-26, -0.5f, -206}, 8.0f, kTeal, 5);
  cluster({64, -0.5f, 62}, 3.6f, kViolet, 5);
  cluster({-70, -0.5f, 76}, 4.6f, kTeal, 5);
  cluster({-66, 2.0f, -90}, 2.2f, kCyan, 6);
  for (float s = 40; s < chase.total(); s += 31) {
    vec3 c = chase.at(s) + side(chase, s) * (((int(s) / 31) % 2 ? 1.f : -1.f) * g.f(16, 24));
    vec3 col = (int(s / 31) % 3 == 0) ? kViolet : (int(s / 31) % 3 == 1) ? kCyan : kTeal;
    cluster({c.x, -0.5f, c.z}, g.f(2.0f, 4.4f), col, 4);
  }

  // ---- ravens watching from the statues
  auto raven = [&](vec3 p) {
    Raven r;
    r.perch = p;
    r.yaw = g.f(0, TAU);
    r.phase = g.f(0, 100);
    ravens.push_back(r);
  };
  mat4 sk = swordKingModel(), mk = meltKingModel();
  for (vec3 p : {vec3(-9.0f, 33.4f, 0.5f), vec3(-6.0f, 33.8f, 1.0f), vec3(8.0f, 33.6f, 0), vec3(19.0f, 36.6f, 6.4f), vec3(7.5f, 36.8f, 6.4f), vec3(0, 49.6f, 3.0f)})
    raven(xform(sk, p));
  for (vec3 p : {vec3(-9.6f, 33.2f, 1.0f), vec3(-7.0f, 33.4f, 2.0f), vec3(9.0f, 33.4f, 0.8f), vec3(3.2f, 44.4f, 2.6f), vec3(-3.4f, 44.6f, 1.8f)})
    raven(xform(mk, p));
  raven({49, 9.8f, 42});
  raven({44.5f, 9.2f, 47});
  raven({-6 - 20.0f, 0.4f, 50});

  // ---- deer waiting on the first bridge
  for (int i = 0; i < 12; i++) deer.push_back({0, g.f(9.5f, 12.0f), g.f(-1.1f, 1.1f), g.f(0, 6), i * 0.17f + g.f(0, 0.12f)});

  // ---- fish
  auto school = [&](vec3 c, int n, float r) {
    for (int i = 0; i < n; i++) {
      Fish f;
      f.home = c + vec3(g.f(-r, r), g.f(-0.35f, 0.25f), g.f(-r, r));
      f.p = f.home;
      f.phase = g.f(0, 10);
      f.size = g.f(0.3f, 0.75f);
      fishes.push_back(f);
    }
  };
  school({5, -0.75f, 57}, 26, 5);
  school({-14, -0.7f, 40}, 30, 6);
  school({18, -0.6f, 30}, 30, 7);
  school({-24, -0.6f, -2}, 40, 8);
  school({26, -0.7f, -6}, 40, 8);
  school({0, -0.8f, 14}, 30, 9);

  // ---- fireflies
  for (int i = 0; i < 1100; i++) {
    vec3 c;
    if (i % 2 == 0 && !mushrooms.empty()) {
      const Mushroom& m = mushrooms[g.i(int(mushrooms.size()))];
      c = m.pos + vec3(g.f(-12, 12), g.f(1, 14), g.f(-12, 12));
    } else {
      c = {g.f(-130, 150), g.f(0.8f, 18), g.f(-170, 90)};
    }
    if (std::fabs(c.x) < 14 && c.z > 45 && c.z < 80) c.x += c.x < 0 ? -18 : 18;  // the opening belongs to one firefly
    flies.push_back(c);
  }
  reset(0);
}

void World::reset(float t) {
  opt = WorldOptions();
  for (auto& c : columns) c.smashed = false;
  for (auto& b : bridges) b.reset();
  for (auto& l : lanterns) {
    vec3 a = l.anchor;
    if (l.bridge >= 0) a = (bridges[l.bridge].L[l.node] + bridges[l.bridge].R[l.node]) * 0.5f;
    l.p.assign(6, a);
    for (int i = 0; i < 6; i++) l.p[i] = a - vec3(0, l.len * i / 5.0f, 0);
    l.pp = l.p;
  }
  for (auto& b : banners) {
    vec3 top = b.top;
    if (b.bridge >= 0) top = (bridges[b.bridge].L[b.node] + bridges[b.bridge].R[b.node]) * 0.5f - vec3(0, 0.2f, 0);
    const int nx = 5, ny = 14;
    b.p.resize(nx * ny);
    for (int j = 0; j < ny; j++)
      for (int i = 0; i < nx; i++)
        b.p[j * nx + i] = top + b.right * ((float(i) / (nx - 1) - 0.5f) * b.width) - vec3(0, b.height * j / (ny - 1), 0);
    b.pp = b.p;
  }
  bats.clear();
  for (auto& r : ravens) { r.flying = false; r.p = r.perch; r.v = vec3(0); r.look = r.perch + vec3(0, 0, 10); }
  deerStart = -1;
  for (auto& f : fishes) { f.p = f.home; f.v = vec3(0); }
}

void World::smashColumn(int i, vec3 dir, float power, FX& fx) {
  if (i < 0 || i >= int(columns.size()) || columns[i].smashed) return;
  Column& c = columns[i];
  c.smashed = true;
  dir = normalize(dir);
  float H = c.kind == 0 ? 24.0f : c.kind == 1 ? 16.0f : 8.0f;
  mat4 base = translate(c.pos) * rotAxis({std::cos(c.tiltDir), 0, std::sin(c.tiltDir)}, c.tilt) * rotY(c.yaw) * scale(vec3(c.scl, c.scl * c.height, c.scl));
  for (size_t k = 0; k < as.columnPieces.mesh.size(); k++) {
    vec3 pc = as.columnPieces.center[k];
    if (pc.y < 1.0f || pc.y > H) continue;
    vec3 wp = xform(base, pc);
    float h = sat(pc.y / 24.0f);
    vec3 v = dir * power * fx.rng.f(0.3f, 1.0f) * (0.35f + h) + fx.rng.ball() * power * 0.35f + vec3(0, fx.rng.f(-1, 4) + h * 3, 0);
    Debris& d = fx.addDebris(as.columnPieces.mesh[k], wp, v, 1.5f * c.scl);
    d.orient = rotY(c.yaw);
    d.scl = {c.scl, c.scl, c.scl};
    d.axis = normalize(cross(vec3(0, 1, 0), dir) + fx.rng.ball() * 0.7f);
    d.spin = fx.rng.f(0.5f, 3.5f);
    d.p0 = {float(M_STONE), 0, 0, 0};
    d.smoke = fx.rng.f() < 0.4f ? 0.8f : 0;
    d.delay = (1 - h) * 0.08f;
  }
  vec3 hit = c.pos + vec3(0, 10 * c.scl, 0);
  fx.dust(hit, 3.2f, 20);
  for (int k = 0; k < 60; k++) {
    Debris& d = fx.addDebris(&as.rock[k % 4], hit + fx.rng.ball() * 3.0f + vec3(0, fx.rng.f(-6, 6), 0),
                             dir * power * fx.rng.f(0.2f, 1.2f) + fx.rng.ball() * 9 + vec3(0, 3, 0), 0.4f);
    float s = fx.rng.f(0.12f, 0.6f);
    d.scl = {s, s, s};
    d.spin = fx.rng.f(-9, 9);
    d.p0 = {float(M_STONE), 0, 0, 0};
  }
  fx.sound("crack", hit, 1.2f, 1);
  fx.sound("rubble", hit, 1.0f, 2);
}

int World::columnNear(vec3 p, float maxDist) const {
  int best = -1;
  float bd = maxDist;
  for (size_t i = 0; i < columns.size(); i++) {
    if (columns[i].smashed) continue;
    float d = length(vec3(columns[i].pos.x - p.x, 0, columns[i].pos.z - p.z));
    if (d < bd) { bd = d; best = int(i); }
  }
  return best;
}

void World::snapBridge(int i, int link, vec3 impulse, FX& fx) {
  Bridge& b = bridges[i];
  if (b.snap >= 0) return;
  b.snap = link;
  for (int k = std::max(1, link - 5); k < std::min(b.n - 1, link + 6); k++) {
    float w = 1.0f - std::fabs(float(k - link)) / 6.0f;
    vec3 kick = impulse * w * (1.0f / 60.0f) + fx.rng.ball() * 0.12f;
    b.Lp[k] -= kick;
    b.Rp[k] -= kick;
  }
  vec3 c = (b.L[link] + b.R[link]) * 0.5f;
  vec3 dir = normalize(b.b - b.a);
  for (int k = 0; k < 34; k++) {
    Debris& d = fx.addDebris(&as.plank, c + dir * fx.rng.f(-6, 6) + fx.rng.ball() * 1.5f,
                             impulse * fx.rng.f(0.3f, 1.1f) + fx.rng.ball() * 10 + vec3(0, fx.rng.f(0, 9), 0), 0.7f);
    d.scl = {fx.rng.f(0.7f, 3.4f), fx.rng.f(0.8f, 1.4f), fx.rng.f(0.6f, 1.2f)};
    d.spin = fx.rng.f(-11, 11);
    d.p0 = {float(M_WOOD), 0, 0, 0};
    d.sink = false;
  }
  fx.dust(c, 2.0f, 8);
  fx.sound("snap", c, 1.3f, 1);
  fx.sound("rubble", c, 0.7f, 1);
}

void World::burstBats(float t, int n, FX& fx) {
  vec3 top = templePos + vec3(0, 42, 0);
  for (int i = 0; i < n; i++) {
    Bat b;
    vec3 d = fx.rng.dir();
    d.y = std::fabs(d.y) * 0.6f + 0.7f;
    b.p = top + fx.rng.ball() * 7.0f;
    b.v = normalize(d) * fx.rng.f(14, 34);
    b.phase = fx.rng.f(0, 6);
    b.scl = fx.rng.f(0.8f, 1.7f);
    b.born = t + fx.rng.f(0, 0.9f) * fx.rng.f();
    bats.push_back(b);
  }
  fx.sound("bats", top, 1.4f, 2);
}

void World::startDeer(float t) { deerStart = t; }

void World::scareRavens(vec3 at, float radius, float t, FX& fx) {
  bool any = false;
  for (auto& r : ravens) {
    if (r.flying || length(r.p - at) > radius) continue;
    r.flying = true;
    r.t0 = t + fx.rng.f(0, 0.25f);
    vec3 away = normalize(r.p - at);
    r.v = away * fx.rng.f(7, 13) + vec3(fx.rng.f(-4, 4), fx.rng.f(5, 10), fx.rng.f(-4, 4));
    any = true;
  }
  if (any) fx.sound("caw", at, 1.0f, 4);
}

void World::scatterFish(vec3 at, float radius) {
  for (auto& f : fishes) {
    vec3 d = f.p - at;
    d.y = 0;
    float l = length(d);
    if (l < radius) f.v += normalize(d + vec3(0.01f, 0, 0)) * (1 - l / radius) * 22.0f;
  }
}

void World::throwDome(vec3 vel, vec3 spinAxis, FX& fx) {
  opt.dome = false;
  (void)vel; (void)spinAxis;
  fx.dust(templePos + vec3(0, 24, 0), 14, 40);
  fx.sound("crack", templePos + vec3(0, 24, 0), 1.5f, 2);
  fx.sound("rubble", templePos + vec3(0, 24, 0), 1.4f, 3);
}

void World::update(float dt, float t, FX& fx, const Env& env, vec3 interest) {
  if (dt <= 0) return;
  vec3 wind(2.0f, 0, 0.9f);
  auto force = [&](vec3 p) {
    vec3 f = wind * (0.6f + 0.8f * vnoise(p * 0.07f + vec3(t * 0.9f, 0, 0)));
    for (size_t i = 0; i < env.gusts.size(); i++) {
      vec4 g = env.gusts[i];
      vec3 d = p - g.xyz();
      float q = dot(d, d) / (g.w * g.w * 2.2f);
      if (q < 3) f += normalize(d) * (std::exp(-q) * env.gustAmt[i] * 55.0f);
    }
    return f;
  };
  // bridges
  vec3 gv(0, -9.8f, 0);
  for (auto& b : bridges) {
    for (std::vector<vec3>* pair : {&b.L, &b.R}) {
      std::vector<vec3>& p = *pair;
      std::vector<vec3>& pp = pair == &b.L ? b.Lp : b.Rp;
      for (int i = 1; i < b.n - 1; i++) {
        vec3 v = (p[i] - pp[i]) * 0.992f;
        pp[i] = p[i];
        p[i] += v + (gv + force(p[i]) * 0.5f) * (dt * dt);
      }
    }
    for (int it = 0; it < 18; it++) {
      for (std::vector<vec3>* pair : {&b.L, &b.R}) {
        std::vector<vec3>& p = *pair;
        for (int i = 0; i + 1 < b.n; i++) {
          if (i == b.snap) continue;
          vec3 d = p[i + 1] - p[i];
          float l = length(d);
          if (l < 1e-5f) continue;
          vec3 c = d * ((l - b.rest) / l);
          float wa = i == 0 ? 0.f : 1.f, wb = i + 1 == b.n - 1 ? 0.f : 1.f;
          if (wa + wb == 0) continue;
          p[i] += c * (wa / (wa + wb));
          p[i + 1] -= c * (wb / (wa + wb));
        }
      }
      for (int i = 1; i < b.n - 1; i++) {
        vec3 d = b.R[i] - b.L[i];
        float l = length(d);
        vec3 c = d * ((l - b.width) / std::max(l, 1e-4f) * 0.5f);
        b.L[i] += c;
        b.R[i] -= c;
      }
    }
  }
  // lanterns
  for (auto& l : lanterns) {
    vec3 a = l.anchor;
    if (l.bridge >= 0) a = (bridges[l.bridge].L[l.node] + bridges[l.bridge].R[l.node]) * 0.5f;
    int n = int(l.p.size());
    for (int i = 1; i < n; i++) {
      vec3 v = (l.p[i] - l.pp[i]) * 0.995f;
      l.pp[i] = l.p[i];
      l.p[i] += v + (gv * (i == n - 1 ? 1.4f : 1.0f) + force(l.p[i]) * (i == n - 1 ? 0.45f : 0.2f)) * (dt * dt);
    }
    l.p[0] = a;
    float seg = l.len / (n - 1);
    for (int it = 0; it < 8; it++) {
      for (int i = 0; i + 1 < n; i++) {
        vec3 d = l.p[i + 1] - l.p[i];
        float len = length(d);
        vec3 c = d * ((len - seg) / std::max(len, 1e-4f));
        if (i == 0) l.p[i + 1] -= c;
        else { l.p[i] += c * 0.5f; l.p[i + 1] -= c * 0.5f; }
      }
    }
  }
  // banners
  for (auto& b : banners) {
    const int nx = 5, ny = 14;
    vec3 top = b.top;
    if (b.bridge >= 0) top = (bridges[b.bridge].L[b.node] + bridges[b.bridge].R[b.node]) * 0.5f - vec3(0, 0.2f, 0);
    vec3 nrm = normalize(cross(b.right, vec3(0, 1, 0)));
    for (int j = 1; j < ny; j++)
      for (int i = 0; i < nx; i++) {
        int k = j * nx + i;
        vec3 v = (b.p[k] - b.pp[k]) * 0.985f;
        b.pp[k] = b.p[k];
        float flap = vnoise(vec3(b.p[k].y * 0.35f - t * 2.6f, i * 0.5f, b.seed * 17));
        b.p[k] += v + (gv * 0.8f + nrm * flap * 14.0f + force(b.p[k]) * 0.9f) * (dt * dt);
      }
    for (int i = 0; i < nx; i++) b.p[i] = top + b.right * ((float(i) / (nx - 1) - 0.5f) * b.width);
    float dx = b.width / (nx - 1), dy = b.height / (ny - 1);
    for (int it = 0; it < 8; it++) {
      for (int j = 0; j < ny; j++)
        for (int i = 0; i < nx; i++) {
          int k = j * nx + i;
          auto link = [&](int o, float rest) {
            vec3 d = b.p[o] - b.p[k];
            float l = length(d);
            vec3 c = d * ((l - rest) / std::max(l, 1e-4f));
            bool fa = k < nx, fb = o < nx;
            if (fa && fb) return;
            b.p[k] += c * (fa ? 0.f : fb ? 1.f : 0.5f);
            b.p[o] -= c * (fb ? 0.f : fa ? 1.f : 0.5f);
          };
          if (i + 1 < nx) link(k + 1, dx);
          if (j + 1 < ny) link(k + nx, dy);
        }
    }
  }
  // bats
  vec3 top = templePos + vec3(0, 42, 0);
  for (auto& b : bats) {
    if (t < b.born) continue;
    float age = t - b.born;
    vec3 noise = curlNoise(b.p * 0.05f + vec3(b.phase, t * 0.5f, 0)) * 34.0f;
    vec3 swirl = normalize(cross(vec3(0, 1, 0), b.p - top)) * 11.0f * std::exp(-age * 0.5f);
    b.v += (noise + swirl + vec3(0, 3.0f * std::exp(-age), 0)) * dt;
    float sp = length(b.v);
    b.v = b.v * (clampf(sp, 13, 30) / std::max(sp, 0.01f));
    if (b.p.y < 12) b.v.y += 30 * dt;
    b.p += b.v * dt;
  }
  // ravens
  for (auto& r : ravens) {
    if (r.flying) {
      if (t < r.t0) continue;
      r.v += (curlNoise(r.p * 0.08f + vec3(r.phase)) * 14.0f + vec3(0, 2.0f, 0)) * dt;
      r.v = r.v * std::exp(-0.05f * dt);
      r.p += r.v * dt;
    } else {
      r.look = lerp(r.look, interest, 1 - std::exp(-2.2f * dt));
      if (fx.shockAt(r.p) > 0.25f) scareRavens(r.p, 4, t, fx);
    }
  }
  // fish
  for (auto& f : fishes) {
    vec3 home = f.home + vec3(std::sin(t * 0.5f + f.phase) * 1.6f, 0, std::cos(t * 0.4f + f.phase * 1.3f) * 1.6f);
    f.v += (home - f.p) * (0.35f * dt);
    f.v = f.v * std::exp(-1.6f * dt);
    f.p += (f.v + vec3(std::cos(t * 0.5f + f.phase), 0, -std::sin(t * 0.4f + f.phase)) * 0.7f) * dt;
    f.p.y = f.home.y;
    float sh = fx.shockAt(f.p);
    if (sh > 0.2f) f.v += normalize(f.p - vec3(fx.shocks.back().center.x, f.p.y, fx.shocks.back().center.z)) * sh * 40.0f * dt;
  }
}

void World::drawMoon(Scene& s, Env& env, float t) {
  if (!opt.moonVisible) return;
  vec3 c = moonCenter(env);
  float R = 190 * opt.moonScale;
  mat4 face = frameZ({0, 0, 0}, -normalize(env.moonDir));
  float st = opt.moonShatter >= 0 ? std::max(0.0f, t - opt.moonShatter) : 0.0f;
  vec3 wound = normalize(vec3(0.42f, 0.28f, 0.45f));
  for (size_t k = 0; k < as.moon.mesh.size(); k++) {
    vec3 pc = as.moon.center[k];
    float w = std::pow(std::max(0.0f, dot(normalize(pc + vec3(0.001f)), wound)), 3.0f);
    float gap = 0.018f + 0.16f * w + 0.006f * std::sin(t * 0.3f + k);
    vec3 off = pc * (1 + gap);
    mat4 rot;
    if (st > 0) {
      Rng g(uint32_t(k) + 91);
      vec3 vel = normalize(pc + g.ball() * 0.35f) * g.f(0.40f, 1.35f);
      float travel = (1 - std::exp(-st * 2.4f)) / 2.4f * 1.35f + st * 0.34f;
      off += vel * travel;
      rot = rotAxis(g.dir(), st * g.f(0.1f, 0.8f));
    } else {
      rot = rotAxis(pc + vec3(0.1f), w * 0.05f);
    }
    mat4 m = translate(c) * face * translate(off * R) * rot * scale(R);
    s.add(&as.moon.mesh[k][0], m, m, {float(M_MOON), 1.0f + st * 2.5f * std::exp(-st), 1.0f, 0}, {pc, 0}, F_NOSHADOW);
  }
  // ring of debris
  Rng g(333);
  mat4 tilt = face * rotZ(0.42f) * rotX(1.32f);
  for (int i = 0; i < 900; i++) {
    float a = g.f(0, TAU) + t * 0.006f, rr = g.f(1.45f, 2.15f) + (g.f() < 0.1f ? g.f(-0.2f, 0.5f) : 0);
    float sz = std::pow(g.f(), 4.0f) * 0.055f + 0.004f;
    vec3 p(std::cos(a) * rr, g.f(-0.035f, 0.035f), std::sin(a) * rr);
    if (st > 0) {
      vec3 vel = normalize(p + g.ball() * 0.6f) * g.f(0.1f, 1.4f);
      p += vel * (st * 0.55f) * smooth(0.0f, 0.5f, st);
    }
    vec3 wp = c + xform(tilt, p * R);
    mat4 m = translate(wp) * rotAxis(g.dir(), t * g.f(-0.3f, 0.3f) + g.f(0, 6)) * scale(sz * R);
    s.add(&as.moonRock, m, m, {float(M_MOON), 0.0f, 0.55f, 0}, {p * 0.4f, 0}, F_NOSHADOW);
  }
}

void World::draw(Scene& s, Env& env, std::vector<PInst>& parts, float t, const Camera& cam, FX& fx) {
  bool ash = env.ash > 0.5f;
  // kings
  {
    mat4 sk = swordKingModel();
    s.add(&as.bodyRaised, sk, M_STONE, {0, 3.6f, 0, 0});
    s.add(&as.kingHead, sk * translate({0, 40.2f, 0}), M_STONE, {0, 2.9f, 0, 0});
    if (opt.swordInHand && !ash) s.add(&as.sword, swordRest(), M_METAL);
    mat4 mk = meltKingModel();
    s.add(&as.bodyCalm, mk, M_STONE, {0, 3.4f, 0, 0});
    env.melt = {meltFace(), 7.6f};
    s.add(&as.kingHead, mk * translate({0, 40.2f, 0}), M_STONE, {opt.melt + (opt.melt >= 0.9f ? opt.meltCool + 1.0f - opt.melt : 0.0f), 2.7f, 0, 0});
    mat4 f1 = translate({-168, -6, -232}) * rotY(0.55f) * rotZ(0.17f) * scale(1.75f);
    s.add(&as.bodyBroken, f1, M_STONE, {0, 5.2f, 0, 0});
    mat4 f2 = translate({182, -12, -118}) * rotY(-1.1f) * rotZ(-0.09f) * scale(1.45f);
    s.add(&as.bodyCalm, f2, M_STONE, {0, 4.4f, 0, 0});
    s.add(&as.kingHeadBroken, f2 * translate({0, 40.2f, 0}), M_STONE, {0, 3.6f, 0, 0});
    mat4 fallen = translate({47, 1.4f, 45}) * rotY(-2.35f) * rotZ(1.18f) * rotX(-0.35f) * scale(1.35f);
    s.add(&as.kingHeadBroken, fallen, M_STONE);
    mat4 fallen2 = translate({-112, 0.5f, -150}) * rotY(0.7f) * rotZ(-1.45f) * scale(2.2f);
    s.add(&as.kingHead, fallen2, M_STONE);
  }
  // temple
  mat4 tm = translate(templePos);
  s.add(&as.templeBase, tm, M_STONE, {0, 1.4f, 0, 0});
  s.add(&as.templeDrum, tm, M_STONE, {0, 1.6f, 0, 0});
  if (opt.dome && !ash)
    for (size_t k = 0; k < as.dome.mesh.size(); k++) {
      vec3 c = as.dome.center[k];
      if (k == 17 || k == 29 || k == 30) continue;  // holes punched long ago
      s.add(as.dome.mesh[k], tm * translate(c), M_STONE, {0, 0, 0, 3});
    }
  // columns
  for (const Column& c : columns) {
    if (c.smashed) {
      mat4 m = translate(c.pos) * rotY(c.yaw) * scale(vec3(c.scl, c.scl * c.height * 0.55f, c.scl));
      s.add(&as.columnStump, m, M_STONE);
      continue;
    }
    int kind = c.kind;
    if (ash) {
      uint32_t h = uint32_t(std::fabs(c.pos.x * 13 + c.pos.z * 7));
      kind = std::max(kind, hash1(h) < 0.35f ? 0 : hash1(h) < 0.7f ? 1 : 2);
    }
    GpuMesh* m = kind == 0 ? &as.column : kind == 1 ? &as.columnBroken : &as.columnStump;
    mat4 x = translate(c.pos) * rotAxis({std::cos(c.tiltDir), 0, std::sin(c.tiltDir)}, c.tilt) * rotY(c.yaw) *
             scale(vec3(c.scl, c.scl * c.height, c.scl));
    s.add(m, x, M_STONE);
  }
  // arches and walls
  auto placeArch = [&](float sarc, float sc, float y) {
    vec3 c = chase.at(sarc);
    vec3 tg = chase.tangent(sarc);
    mat4 m = translate({c.x, y, c.z}) * rotY(std::atan2(tg.x, tg.z)) * scale(sc);
    s.add(&as.arch, m, M_STONE, {0, 0, 0, 0});
  };
  placeArch(66, 1.5f, -4.0f);
  placeArch(238, 1.6f, -3.0f);
  s.add(&as.arch, translate({-44, -6, -86}) * rotY(0.8f) * scale(1.4f), M_STONE);
  s.add(&as.arch, translate({38, -9, -196}) * rotY(-0.2f) * scale(2.3f), M_STONE);
  {
    struct W { vec3 p; float yaw, sc; };
    for (const W& w : {W{{-46, -1, -176}, 0.2f, 1.6f}, W{{116, -2, 52}, -0.9f, 1.2f}, W{{-132, -3, -10}, 1.5f, 1.8f}, W{{164, -2, -40}, 1.6f, 1.3f},
                      W{{-98, -4, 66}, 0.6f, 1.1f}, W{{96, -4, -208}, -0.3f, 2.0f}, W{{20, -7, -232}, 0.05f, 1.7f}, W{{84, -3, 74}, 0.35f, 1.0f}})
      s.add(&as.wall, translate(w.p) * rotY(w.yaw) * scale(w.sc), M_STONE, {0, 1.5f * w.sc, 0, 0});
  }
  // rubble at the waterline
  {
    Rng g(55);
    for (int i = 0; i < 520; i++) {
      vec3 p;
      if (i % 3 == 0) {
        float sarc = g.f(30, chase.total());
        p = chase.at(sarc) + side(chase, sarc) * g.f(-24, 24);
      } else if (i % 3 == 1) {
        float a = g.f(0, TAU), r = g.f(22, 36);
        p = templePos + vec3(std::cos(a) * r, 0, std::sin(a) * r);
      } else {
        float a = g.f(0, TAU), r = g.f(48, 220);
        p = {std::cos(a) * r, 0, std::sin(a) * r - 30};
      }
      float sc = g.f(0.4f, 1.4f) * (g.f() < 0.07f ? 3.2f : 1.0f);
      p.y = ash ? groundHeight(p.x, p.z) + 0.1f : g.f(-0.4f, 0.2f) * sc;
      if (std::fabs(p.x) < 15 && p.z > 40 && p.z < 82) continue;
      s.add(&as.rock[i % 4], translate(p) * rotAxis(g.dir(), g.f(0, 6)) * scale(sc), M_STONE);
    }
  }
  // distant silhouettes
  {
    Rng g(909);
    for (int i = 0; i < 74; i++) {
      float a = TAU * i / 74 + g.f(-0.03f, 0.03f), r = g.f(330, 880);
      vec3 p(std::cos(a) * r, g.f(-22, -4), std::sin(a) * r);
      int k = g.i(3);
      float sc = g.f(0.6f, 1.5f);
      if (ash && g.f() < 0.4f) p.y -= 24;
      s.add(&as.farTower[k], translate(p) * rotY(g.f(0, TAU)) * scale(sc), M_STONE, {0, 0, 0, 0}, {1, 1, 1, 0}, F_NOSHADOW);
    }
    s.add(&as.farRidge, mat4(), M_STONE, {0, 0, 0, 0}, {1, 1, 1, 0}, F_NOSHADOW | F_NOCULL);
  }
  // mangroves
  {
    Rng g(4242);
    int placed = 0;
    for (int i = 0; i < 900 && placed < 96; i++) {
      float a = g.f(0, TAU), r = g.f(52, 230);
      vec3 p(std::cos(a) * r, g.f(-1.0f, 0), std::sin(a) * r - 20);
      bool bad = (std::fabs(p.x) < 30 && p.z > -10) || length(p - templePos) < 42 || length(p - swordKingPos) < 34 ||
                 length(p - meltKingPos) < 30 || (p.x < -40 && p.x > -90 && p.z > -50 && p.z < -5);
      for (float sarc = 0; !bad && sarc < chase.total(); sarc += 10)
        if (length(vec3(chase.at(sarc).x - p.x, 0, chase.at(sarc).z - p.z)) < 25) bad = true;
      if (bad) continue;
      placed++;
      int k = g.i(3);
      float sc = g.f(0.75f, 1.5f), yaw = g.f(0, TAU);
      if (ash) p.y = groundHeight(p.x, p.z) - 0.8f;
      mat4 m = translate(p) * rotY(yaw) * scale(sc);
      s.add(&as.mangrove[k], m, M_WOOD, {0, 0, 0, 0}, {0.75f, 0.85f, 0.85f, 0});
      if (!ash) s.add(&as.mangroveLeaves[k], m, M_LEAF, {0, float(i % 7), 0, 0}, {0.03f, 0.25f, 0.2f, (i % 9 == 0) ? 0.22f : 0.0f}, F_TWOSIDED);
    }
  }
  s.add(&as.mangrove[1], translate({-20, -1.0f, 74}) * rotY(2.0f) * scale(0.7f), M_WOOD);
  if (!ash) s.add(&as.mangroveLeaves[1], translate({-20, -1.0f, 74}) * rotY(2.0f) * scale(0.7f), M_LEAF, {0, 1, 0, 0}, {0, 0, 0, 0}, F_TWOSIDED);

  drawMoon(s, env, t);
  if (ash) {
    drawBurnt(s, env, parts, t, cam);
    return;
  }

  // mushrooms + their light and spores
  std::vector<std::pair<float, Light>> cand;
  int mi = 0;
  for (const Mushroom& m : mushrooms) {
    mi++;
    float gy = m.pos.y + 1.9f * m.size;
    mat4 x = translate({m.pos.x, gy, m.pos.z}) * rotY(m.yaw) * scale(m.size);
    float shk = fx.shockAt(m.pos);
    if (shk > 0.02f) x = translate({m.pos.x, m.pos.y, m.pos.z}) * rotAxis({std::cos(m.yaw), 0, std::sin(m.yaw)}, std::sin(t * 23) * shk * 0.12f) *
                         translate({0, 1.9f * m.size, 0}) * rotY(m.yaw) * scale(m.size);
    vec3 col = m.color;
    s.add(&as.mushStem[m.variant], x, M_MUSHROOM, {float(mi % 13) / 13.0f, 0, 0, 0}, {col, 0});
    s.add(&as.mushCap[m.variant], x, M_MUSHROOM, {float(mi % 13) / 13.0f, 0, 0, 0}, {col, 0}, F_TWOSIDED);
    if (m.size > 1.4f) {
      vec3 lp(m.pos.x, gy - m.size * 0.2f, m.pos.z);
      float d = length(lp - cam.pos);
      cand.push_back({d / (m.size * 6), {lp, m.size * 7.0f, col * (0.28f * m.size), m.size * 0.5f}});
      if (d < 140) {
        Rng g(uint32_t(mi) * 31);
        for (int k = 0; k < 16; k++) {
          float ph = fractf(g.f() + t * g.f(0.03f, 0.09f));
          vec3 sp = lp + vec3(g.f(-1, 1), 0, g.f(-1, 1)) * m.size + vec3(std::sin(t + k) * 0.6f, -ph * m.size * 0.4f + ph * ph * 7.0f, std::cos(t * 0.7f + k) * 0.6f);
          float a = std::sin(ph * PI);
          parts.push_back({{sp, 0.07f + g.f(0, 0.06f)}, {0, 0, 0, 0}, {col * (1.6f * a), 0}, {float(P_GLOW), 0, g.f(), 0}});
        }
      }
    }
  }
  if (opt.props) {
    // bridges
    ropeMesh = Mesh();
    for (auto& b : bridges) {
      if (b.gone) continue;
      for (std::vector<vec3>* p : {&b.L, &b.R}) {
        std::vector<vec3> rail;
        for (int i = 0; i < b.n; i++) rail.push_back((*p)[i] + vec3(0, 1.55f - (i % 4 == 0 ? 0 : 0.18f), 0));
        auto segment = [&](int i0, int i1) {
          if (i1 - i0 < 1) return;
          std::vector<vec3> a((*p).begin() + i0, (*p).begin() + i1 + 1), r(rail.begin() + i0, rail.begin() + i1 + 1);
          buildTube(ropeMesh, a, [](float) { return 0.16f; }, 5);
          buildTube(ropeMesh, r, [](float) { return 0.10f; }, 5);
        };
        if (b.snap >= 0) { segment(0, b.snap); segment(b.snap + 1, b.n - 1); }
        else segment(0, b.n - 1);
        for (int i = 0; i < b.n; i += 3) buildTube(ropeMesh, {(*p)[i], rail[i]}, [](float) { return 0.05f; }, 4);
      }
      for (int i = 0; i + 1 < b.n; i++) {
        if (i == b.snap) continue;
        for (int half = 0; half < 2; half++) {
          float u = (half + 0.5f) / 2.0f;
          vec3 l = lerp(b.L[i], b.L[i + 1], u), r = lerp(b.R[i], b.R[i + 1], u);
          vec3 x = r - l, fwd = b.L[i + 1] - b.L[i];
          vec3 up = normalize(cross(fwd, x));
          vec3 z = normalize(cross(x, up));
          float jit = hash1(i * 31 + half);
          if (jit < 0.06f) continue;  // missing planks
          mat4 m = basis(normalize(x) * (length(x) * (1.02f + jit * 0.1f)), up, z * (length(fwd) * 0.74f), (l + r) * 0.5f);
          s.add(&as.plank, m, M_WOOD);
        }
      }
    }
    // lanterns
    for (auto& l : lanterns) {
      buildTube(ropeMesh, l.p, [](float) { return 0.055f; }, 4);
      vec3 end = l.p.back();
      vec3 down = normalize(end - l.p[l.p.size() - 2]);
      vec3 x = normalize(cross(vec3(0, 0, 1), -down));
      vec3 z = cross(x, -down);
      mat4 m = basis(x * l.size, -down * l.size, z * l.size, end + down * (0.9f * l.size));
      s.add(&as.lanternFrame, m, M_METAL);
      float flick = 0.78f + 0.22f * vnoise(vec3(t * 6.0f, end.x, end.z));
      vec3 gp = xform(m, {0, 0, 0});
      s.add(&as.lanternGlass, m, M_GLOW, {0.5f, 0, 0, 0}, {l.color, 2.2f * flick}, F_NOCUBE | F_NOSHADOW);
      float d = length(gp - cam.pos);
      cand.push_back({d / 70.0f, {gp, 17.0f, l.color * (0.75f * flick), 0.8f}});
      if (d < 220) parts.push_back({{gp, 1.1f * l.size}, {0, 0, 0, 0}, {l.color * (0.22f * flick), 0}, {float(P_GLOW), 0, 0.3f, 0}});
    }
    ropeGpu.upload(ropeMesh, true);
    s.add(&ropeGpu, mat4(), mat4(), {float(M_WOOD), 0, 0, 0}, {1.3f, 1.2f, 1.0f, 0}, F_NOCULL);
    // banners
    bannerMesh = Mesh();
    Mesh dyn;
    for (auto& b : banners) {
      const int nx = 5, ny = 14;
      Mesh m;
      for (int j = 0; j < ny; j++)
        for (int i = 0; i < nx; i++) m.add(b.p[j * nx + i], {0, 0, 1}, {float(i) / (nx - 1), float(j) / (ny - 1)});
      for (int j = 0; j + 1 < ny; j++)
        for (int i = 0; i + 1 < nx; i++) m.quad(j * nx + i, (j + 1) * nx + i, (j + 1) * nx + i + 1, j * nx + i + 1);
      m.computeNormals();
      for (auto& v : m.v) v.d = {1, b.color.x, b.color.y, b.color.z};
      dyn.append(m);
      buildTube(dyn, {b.p[0] + vec3(0, 0.15f, 0), b.p[nx - 1] + vec3(0, 0.15f, 0)}, [](float) { return 0.14f; }, 5);
    }
    bannerGpu.upload(dyn, true);
    s.add(&bannerGpu, mat4(), mat4(), {float(M_CLOTH), 1.0f, 0.37f, 0}, {0.05f, 0.085f, 0.11f, 0}, F_TWOSIDED | F_NOCULL);
  }

  if (opt.life) {
    // bats
    for (const Bat& b : bats) {
      if (t < b.born) continue;
      mat4 m = frameZ(b.p, b.v) * scale(b.scl);
      mat4 pm = frameZ(b.p - b.v * (1.0f / 60), b.v) * scale(b.scl);
      s.add(&as.bat, m, pm, {float(M_CRITTER), b.phase, 21.0f, 0}, {1, 1, 1, 0}, F_TWOSIDED | F_NOCUBE);
    }
    // ravens
    for (const Raven& r : ravens) {
      if (r.flying && t >= r.t0) {
        mat4 m = frameZ(r.p, r.v) * scale(1.15f);
        s.add(&as.ravenFly, m, frameZ(r.p - r.v * (1.0f / 60), r.v) * scale(1.15f), {float(M_CRITTER), r.phase, 13.0f, 0}, {1, 1, 1, 0}, F_TWOSIDED);
        continue;
      }
      vec3 toL = r.look - r.perch;
      float yaw = std::atan2(toL.x, toL.z);
      float body = r.yaw + std::sin(t * 0.17f + r.phase) * 0.2f;
      body = body + std::remainder(yaw - body, TAU) * 0.55f;
      mat4 m = translate(r.perch) * rotY(body) * scale(1.45f);
      s.add(&as.ravenBody, m, M_CRITTER);
      float head = std::remainder(yaw - body, TAU);
      float jerk = std::floor(vnoise(vec3(t * 1.3f + r.phase, 0, 0)) * 3) * 0.14f;
      float pitch = clampf(-std::atan2(toL.y, length(vec3(toL.x, 0, toL.z))), -0.6f, 0.6f);
      mat4 hm = m * translate({0, 0.98f, 0.30f}) * rotY(clampf(head + jerk, -1.4f, 1.4f)) * rotX(pitch) * rotZ(jerk * 0.7f);
      s.add(&as.ravenHead, hm, M_CRITTER);
    }
    // the deer herd on the first bridge
    {
      const Bridge& b = bridges[0];
      float total = length(b.b - b.a);
      for (size_t i = 0; i < deer.size(); i++) {
        const Deer& d = deer[i];
        float run = deerStart >= 0 ? std::max(0.0f, t - deerStart - d.delay) : 0.0f;
        bool running = run > 0;
        float dist = 3.0f + (i % 6) * 1.7f + (i / 6) * 0.8f + run * d.speed;
        float u = dist / total;
        if (u > 1.25f) continue;
        float fi = clampf(u, 0, 1) * (b.n - 1);
        int k = std::min(b.n - 2, int(fi));
        float fr = fi - k;
        vec3 l = lerp(b.L[k], b.L[k + 1], fr), r = lerp(b.R[k], b.R[k + 1], fr);
        vec3 p = lerp(l, r, 0.5f + d.lane * 0.28f);
        vec3 fwd = normalize(b.b - b.a);
        if (u > 1) p += fwd * ((u - 1) * total) + vec3(0, std::sin(sat((u - 1) * 4) * PI) * 3, 0);
        float ph = running ? run * 15.0f + d.phase : d.phase;
        float bob = running ? std::fabs(std::sin(ph * 0.5f)) * 0.8f : 0;
        float yaw = std::atan2(fwd.x, fwd.z) + (running ? 0 : std::sin(i * 2.3f + t * 0.3f) * 0.8f);
        mat4 m = translate(p + vec3(0, 0.12f + bob, 0)) * rotY(yaw) * rotX(running ? std::sin(ph) * 0.13f : 0) * scale(1.55f);
        s.add(&as.deer, m, M_DEER, {running ? ph : 0.02f * d.phase, 0, 0, 0}, {0.14f, 0.85f, 1.0f, 1.25f});
        if (i % 3 == 0) cand.push_back({length(p - cam.pos) / 60.0f, {p + vec3(0, 1.6f, 0), 10, {0.05f, 0.35f, 0.45f}, 0.6f}});
        if (running && (int(t * 60) + int(i)) % 4 == 0)
          parts.push_back({{p + vec3(0, 1.2f, 0), 0.5f}, {0, 0, 0, 0}, {0.05f, 0.3f, 0.4f, 0}, {float(P_GLOW), 0, 0.5f, 0}});
      }
    }
    // fish: shy glimmers under the surface
    for (const Fish& f : fishes) {
      vec3 v = f.v + vec3(std::cos(t * 0.5f + f.phase), 0, -std::sin(t * 0.4f + f.phase)) * 0.7f;
      float sp = length(v);
      if (sp < 0.01f) continue;
      mat4 m = frameZ(f.p, v) * scale(f.size * 1.25f);
      s.add(&as.fish, m, M_FISH, {f.phase, 0, 0, 0}, {0.07f, 0.40f, 0.46f, 0.20f + std::min(0.9f, sp * 0.07f)}, F_NOSHADOW | F_NOREFLECT | F_TWOSIDED);
    }
    // the pelican, pedalling back and forth along the top of the great far arch
    {
      mat4 am = translate({38, -9, -196}) * rotY(-0.2f) * scale(2.3f);
      float phase = t * 0.10f - 0.55f;
      float lx = -4.6f + 6.0f * std::sin(phase);
      vec3 pp = xform(am, {lx, 29.75f, 0});
      vec3 fwd = xformDir(am, {std::cos(phase) >= 0 ? 1.0f : -1.0f, 0, 0});
      float sc = 3.4f;
      mat4 m = frameZ(pp, normalize(fwd)) * scale(sc);
      s.add(&as.bikeFrame, m, M_METAL, {0, 0, 0, 0}, {3.0f, 1.2f, 1.2f, 0});
      float spin = t * 5.0f;
      for (float z : {-0.72f, 0.72f}) s.add(&as.bikeWheel, m * translate({0, 0.56f, z}) * rotX(spin), M_BONE, {0, 0, 0, 0}, {1.5f, 1.9f, 2.2f, 0});
      mat4 body = m * translate({0, std::fabs(std::sin(spin * 0.5f)) * 0.04f, 0});
      s.add(&as.pelican, body, M_BONE, {0, 0, 0, 0}, {3.2f, 3.3f, 3.4f, 0});
      for (int sd = -1; sd <= 1; sd += 2) {  // pedalling legs
        float a = spin * 0.55f + (sd > 0 ? PI : 0);
        vec3 pedal(sd * 0.17f, 0.46f + std::sin(a) * 0.22f, -0.05f + std::cos(a) * 0.22f);
        vec3 hip(sd * 0.17f, 1.30f, -0.30f);
        vec3 knee = (hip + pedal) * 0.5f + vec3(0, 0.12f, 0.28f);
        for (auto& seg : {std::make_pair(hip, knee), std::make_pair(knee, pedal)}) {
          vec3 d = seg.second - seg.first;
          mat4 lm = body * frameZ(seg.first, d) * rotX(PI / 2) * scale(vec3(0.055f, length(d), 0.055f));
          s.add(&as.limb, lm, M_BONE, {0, 0, 0, 0}, {2.4f, 1.1f, 0.5f, 0});
        }
      }
      vec3 lampP = xform(m, {0, 1.55f, 0.78f});
      s.add(&as.unitSphere, translate(lampP) * scale(0.12f), M_GLOW, {0, 0, 0, 0}, {0.4f, 0.95f, 1.0f, 4.0f}, F_NOSHADOW);
      cand.push_back({0.1f, {lampP + vec3(0, 0.8f, 0.2f), 7.0f, {0.25f, 0.75f, 0.9f}, 0.5f}});
      parts.push_back({{lampP, 0.8f}, {0, 0, 0, 0}, {0.10f, 0.35f, 0.40f, 0}, {float(P_GLOW), 0, 0.1f, 0}});
    }
  }
  // fireflies
  for (size_t i = 0; i < flies.size(); i++) {
    vec3 c = flies[i];
    float d = length(c - cam.pos);
    if (d > 240) continue;
    vec3 p = c + noise3(t * 0.22f + i * 7.1f, uint32_t(i)) * 4.5f + noise3(t * 0.9f + i, uint32_t(i) + 5) * 0.7f;
    float blink = std::pow(0.5f + 0.5f * std::sin(t * (1.3f + hash1(uint32_t(i)) * 1.6f) + float(i)), 3.0f);
    float push = fx.shockAt(p);
    p.y += push * 6;
    parts.push_back({{p, 0.22f}, {0, 0, 0, 0}, {vec3(0.42f, 1.0f, 0.55f) * (0.4f + 3.4f * blink), 0}, {float(P_FIREFLY), 0, hash1(uint32_t(i)), 0}});
  }
  std::sort(cand.begin(), cand.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
  for (size_t i = 0; i < cand.size() && i < 70; i++) env.lights.push_back(cand[i].second);
}

// the same city after the Phoenix has burned it dry
void World::drawBurnt(Scene& s, Env& env, std::vector<PInst>& parts, float t, const Camera& cam) {
  s.add(&as.ground, mat4(), mat4(), {float(M_MUD), 0, 1.0f, 0}, {0, 0, 0, 0}, F_NOCULL);
  s.add(&as.groundNear, mat4(), mat4(), {float(M_MUD), 1.0f, 1.0f, 0}, {-12.3f, 0, 49.8f, 0}, F_NOCULL);
  // fallen dome pieces and the sword driven into the dry ground
  Rng g(606);
  for (size_t k = 0; k < as.dome.mesh.size(); k += 2) {
    float a = g.f(0, TAU), r = g.f(8, 62);
    vec3 p = templePos + vec3(std::cos(a) * r + 30, 0, std::sin(a) * r + 30);
    p.y = groundHeight(p.x, p.z) + 0.8f;
    s.add(as.dome.mesh[k], translate(p) * rotAxis(g.dir(), g.f(0.4f, 2.8f)), M_STONE);
  }
  s.add(&as.sword, translate({26, 30, -58}) * rotY(0.4f) * rotZ(PI - 0.35f) * scale(1.1f), M_METAL);
  for (const Mushroom& m : mushrooms) {
    if (m.size < 1.2f) continue;
    float y = groundHeight(m.pos.x, m.pos.z);
    mat4 x = translate({m.pos.x, y + 1.1f * m.size, m.pos.z}) * rotZ(0.25f) * scale(m.size * 0.62f);
    s.add(&as.mushStem[m.variant], x, M_WOOD, {0, 0, 0, 0}, {0.3f, 0.3f, 0.3f, 0});
  }
  // thin smoke rising from heaps
  for (int c = 0; c < 26; c++) {
    float a = g.f(0, TAU), r = g.f(26, 190);
    vec3 base(std::cos(a) * r - 10, 0, std::sin(a) * r - 40);
    base.y = groundHeight(base.x, base.z);
    for (int k = 0; k < 14; k++) {
      float ph = fractf(k / 14.0f + t * 0.045f + c * 0.31f);
      vec3 p = base + vec3(std::sin(ph * 5 + c) * ph * 6 + ph * ph * 12, ph * 40, std::cos(ph * 4 + c * 2) * ph * 4);
      float al = std::sin(ph * PI) * 0.20f;
      parts.push_back({{p, 1.2f + ph * 8}, {0, 0, 0, 0}, {vec3(0.55f, 0.55f, 0.57f) * al, al}, {float(P_SMOKE), ph * 2 + c, g.f(), ph}});
    }
    if (c % 3 == 0) env.lights.push_back({base + vec3(0, 1.2f, 0), 9, vec3(0.9f, 0.2f, 0.03f) * (0.5f + 0.2f * std::sin(t * 3 + c)), 0.6f});
  }
  (void)cam;
}
