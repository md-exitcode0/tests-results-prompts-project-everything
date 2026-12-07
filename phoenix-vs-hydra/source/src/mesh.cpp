#include "mesh.h"
#include <sys/stat.h>

void Mesh::append(const Mesh& m, const mat4& xf) {
  uint32_t base = uint32_t(v.size());
  mat4 inv = inverse(xf);
  // normal matrix = transpose(inverse)
  mat4 nm;
  for (int r = 0; r < 3; r++)
    for (int c = 0; c < 3; c++) nm.at(r, c) = inv.at(c, r);
  float det = dot(cross(xformDir(xf, {1, 0, 0}), xformDir(xf, {0, 1, 0})), xformDir(xf, {0, 0, 1}));
  for (const Vert& x : m.v) {
    Vert y = x;
    y.p = xform(xf, x.p);
    y.n = normalize(xformDir(nm, x.n));
    v.push_back(y);
  }
  for (size_t k = 0; k < m.i.size(); k += 3) {
    if (det >= 0) tri(base + m.i[k], base + m.i[k + 1], base + m.i[k + 2]);
    else tri(base + m.i[k], base + m.i[k + 2], base + m.i[k + 1]);
  }
}
void Mesh::transform(const mat4& xf) {
  Mesh m;
  m.append(*this, xf);
  *this = std::move(m);
}
void Mesh::computeNormals() {
  for (auto& x : v) x.n = {0, 0, 0};
  for (size_t k = 0; k < i.size(); k += 3) {
    vec3 a = v[i[k]].p, b = v[i[k + 1]].p, c = v[i[k + 2]].p;
    vec3 n = cross(b - a, c - a);
    v[i[k]].n += n; v[i[k + 1]].n += n; v[i[k + 2]].n += n;
  }
  for (auto& x : v) x.n = normalize(x.n);
}
void Mesh::bounds(vec3& lo, vec3& hi) const {
  lo = vec3(1e9f); hi = vec3(-1e9f);
  for (auto& x : v) { lo = vmin(lo, x.p); hi = vmax(hi, x.p); }
}

void GpuMesh::upload(const Mesh& m, bool dynamic) {
  if (!vao) {
    glCreateVertexArrays(1, &vao);
    glCreateBuffers(1, &vbo);
    glCreateBuffers(1, &ibo);
    glVertexArrayVertexBuffer(vao, 0, vbo, 0, sizeof(Vert));
    glVertexArrayElementBuffer(vao, ibo);
    const int comps[4] = {3, 3, 2, 4};
    const int offs[4] = {offsetof(Vert, p), offsetof(Vert, n), offsetof(Vert, uv), offsetof(Vert, d)};
    for (int a = 0; a < 4; a++) {
      glEnableVertexArrayAttrib(vao, a);
      glVertexArrayAttribFormat(vao, a, comps[a], GL_FLOAT, GL_FALSE, offs[a]);
      glVertexArrayAttribBinding(vao, a, 0);
    }
  }
  GLenum usage = dynamic ? GL_DYNAMIC_DRAW : GL_STATIC_DRAW;
  size_t vb = m.v.size() * sizeof(Vert), ib = m.i.size() * 4;
  if (!dynamic || vb > vcap) {
    vcap = dynamic ? vb + vb / 2 + 1024 : vb;
    glNamedBufferData(vbo, vcap ? vcap : 4, nullptr, usage);
  }
  if (!dynamic || ib > icap) {
    icap = dynamic ? ib + ib / 2 + 1024 : ib;
    glNamedBufferData(ibo, icap ? icap : 4, nullptr, usage);
  }
  if (vb) glNamedBufferSubData(vbo, 0, vb, m.v.data());
  if (ib) glNamedBufferSubData(ibo, 0, ib, m.i.data());
  count = int(m.i.size());
  if (!m.v.empty()) {
    vec3 lo, hi;
    m.bounds(lo, hi);
    center = (lo + hi) * 0.5f;
    float r2 = 0;
    for (auto& x : m.v) r2 = std::max(r2, dot(x.p - center, x.p - center));
    radius = std::sqrt(r2);
  }
}

// ------------------------------------------------------------------ builders
Mesh makeSphere(float r, int rings, int seg) {
  Mesh m;
  for (int y = 0; y <= rings; y++) {
    float th = PI * y / rings;
    for (int x = 0; x <= seg; x++) {
      float ph = TAU * x / seg;
      vec3 n(std::sin(th) * std::cos(ph), std::cos(th), std::sin(th) * std::sin(ph));
      m.add(n * r, n, {float(x) / seg, float(y) / rings});
    }
  }
  for (int y = 0; y < rings; y++)
    for (int x = 0; x < seg; x++) {
      uint32_t a = y * (seg + 1) + x, b = a + seg + 1;
      m.quad(a, a + 1, b + 1, b);
    }
  return m;
}

Mesh makeBox(vec3 h) {
  Mesh m;
  const vec3 N[6] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}};
  for (int f = 0; f < 6; f++) {
    vec3 n = N[f];
    vec3 u = std::fabs(n.y) > 0.5f ? vec3(1, 0, 0) : vec3(0, 1, 0);
    vec3 t = cross(u, n), b = cross(n, t);
    uint32_t base = uint32_t(m.v.size());
    for (int k = 0; k < 4; k++) {
      float su = (k == 1 || k == 2) ? 1.f : -1.f, sv = (k >= 2) ? 1.f : -1.f;
      vec3 p = (n + t * su + b * sv) * h;
      m.add(p, n, {su * 0.5f + 0.5f, sv * 0.5f + 0.5f});
    }
    m.quad(base, base + 1, base + 2, base + 3);
  }
  return m;
}

Mesh makeCylinder(float r0, float r1, float h, int seg, bool caps) {
  Mesh m;
  float slope = (r0 - r1) / h;
  for (int y = 0; y <= 1; y++) {
    float r = y ? r1 : r0;
    for (int x = 0; x <= seg; x++) {
      float a = TAU * x / seg;
      vec3 d(std::cos(a), 0, std::sin(a));
      m.add(d * r + vec3(0, y * h, 0), normalize(d + vec3(0, slope, 0)), {float(x) / seg, y * h});
    }
  }
  for (int x = 0; x < seg; x++) m.quad(x, x + seg + 1, x + seg + 2, x + 1);
  if (caps) {
    for (int y = 0; y <= 1; y++) {
      float r = y ? r1 : r0;
      vec3 n(0, y ? 1.f : -1.f, 0);
      uint32_t c = m.add(vec3(0, y * h, 0), n);
      uint32_t base = uint32_t(m.v.size());
      for (int x = 0; x <= seg; x++) {
        float a = TAU * x / seg;
        m.add(vec3(std::cos(a) * r, y * h, std::sin(a) * r), n);
      }
      for (int x = 0; x < seg; x++) {
        if (y) m.tri(c, base + x + 1, base + x);
        else m.tri(c, base + x, base + x + 1);
      }
    }
  }
  return m;
}

Mesh makeTorus(float R, float r, int seg, int sides) {
  Mesh m;
  for (int i = 0; i <= seg; i++) {
    float a = TAU * i / seg;
    vec3 c(std::cos(a) * R, 0, std::sin(a) * R);
    for (int j = 0; j <= sides; j++) {
      float b = TAU * j / sides;
      vec3 n = vec3(std::cos(a), 0, std::sin(a)) * std::cos(b) + vec3(0, std::sin(b), 0);
      m.add(c + n * r, n, {float(i) / seg, float(j) / sides});
    }
  }
  for (int i = 0; i < seg; i++)
    for (int j = 0; j < sides; j++) {
      uint32_t a = i * (sides + 1) + j, b = a + sides + 1;
      m.quad(a, a + 1, b + 1, b);
    }
  return m;
}

Mesh makeLathe(const std::vector<vec2>& prof, int seg) {
  Mesh m;
  int n = int(prof.size());
  float len = 0;
  for (int k = 0; k < n; k++) {
    if (k) len += length(prof[k] - prof[k - 1]);
    vec2 d = prof[std::min(k + 1, n - 1)] - prof[std::max(k - 1, 0)];
    vec2 nn(d.y, -d.x);
    float l = length(nn);
    nn = l > 0 ? nn * (1 / l) : vec2(1, 0);
    for (int x = 0; x <= seg; x++) {
      float a = TAU * x / seg;
      float c = std::cos(a), s = std::sin(a);
      m.add({prof[k].x * c, prof[k].y, prof[k].x * s}, {nn.x * c, nn.y, nn.x * s}, {float(x) / seg, len});
    }
  }
  for (int k = 0; k + 1 < n; k++)
    for (int x = 0; x < seg; x++) {
      uint32_t a = k * (seg + 1) + x, b = a + seg + 1;
      m.quad(a, b, b + 1, a + 1);
    }
  return m;
}

void buildTube(Mesh& m, const std::vector<vec3>& pts, const std::function<float(float)>& radius, int sides,
               vec3 upHint, bool cap0, bool cap1, vec4 data) {
  int n = int(pts.size());
  if (n < 2) return;
  std::vector<vec3> T(n), N(n), B(n);
  for (int k = 0; k < n; k++) T[k] = normalize(pts[std::min(k + 1, n - 1)] - pts[std::max(k - 1, 0)]);
  vec3 up = upHint - T[0] * dot(upHint, T[0]);
  if (length(up) < 1e-3f) up = cross(T[0], vec3(1, 0, 0));
  N[0] = normalize(up);
  for (int k = 1; k < n; k++) {  // parallel transport keeps the frame from twisting
    vec3 p = N[k - 1] - T[k] * dot(N[k - 1], T[k]);
    N[k] = length(p) > 1e-5f ? normalize(p) : N[k - 1];
  }
  for (int k = 0; k < n; k++) B[k] = cross(T[k], N[k]);
  uint32_t base = uint32_t(m.v.size());
  float arc = 0;
  for (int k = 0; k < n; k++) {
    if (k) arc += length(pts[k] - pts[k - 1]);
    float u = float(k) / (n - 1);
    float r = radius(u);
    float dr = (radius(std::min(1.f, u + 0.01f)) - radius(std::max(0.f, u - 0.01f))) / 0.02f;
    float seg = length(pts[std::min(k + 1, n - 1)] - pts[std::max(k - 1, 0)]);
    float slope = seg > 1e-4f ? dr * 2.0f / (n - 1) / seg : 0;
    for (int s = 0; s <= sides; s++) {
      float a = TAU * s / sides;
      vec3 dir = N[k] * std::cos(a) + B[k] * std::sin(a);
      m.add(pts[k] + dir * r, normalize(dir - T[k] * slope), {float(s) / sides, arc}, data);
    }
  }
  for (int k = 0; k + 1 < n; k++)
    for (int s = 0; s < sides; s++) {
      uint32_t a = base + k * (sides + 1) + s, b = a + sides + 1;
      m.quad(a, a + 1, b + 1, b);
    }
  for (int end = 0; end < 2; end++) {
    if ((end == 0 && !cap0) || (end == 1 && !cap1)) continue;
    int k = end ? n - 1 : 0;
    vec3 nn = end ? T[k] : -T[k];
    float r = radius(end ? 1.f : 0.f);
    uint32_t c = m.add(pts[k] + nn * r * 0.35f, nn, {0.5f, 0}, data);
    uint32_t ring = base + k * (sides + 1);
    for (int s = 0; s < sides; s++) {
      if (end) m.tri(c, ring + s, ring + s + 1);
      else m.tri(c, ring + s + 1, ring + s);
    }
  }
}

Mesh makeGrid(int nx, int nz) {
  Mesh m;
  for (int z = 0; z <= nz; z++)
    for (int x = 0; x <= nx; x++) m.add({float(x) / nx - 0.5f, 0, float(z) / nz}, {0, 1, 0}, {float(x) / nx, float(z) / nz});
  for (int z = 0; z < nz; z++)
    for (int x = 0; x < nx; x++) {
      uint32_t a = z * (nx + 1) + x, b = a + nx + 1;
      m.quad(a, b, b + 1, a + 1);
    }
  return m;
}

// ------------------------------------------------------------------ surface nets
Mesh surfaceNets(const SdfFn& f, vec3 lo, vec3 hi, const SdfOpts& o) {
  float vx = o.voxel;
  lo -= vec3(vx * 2);
  hi += vec3(vx * 2);
  int nx = int(std::ceil((hi.x - lo.x) / vx)) + 1;
  int ny = int(std::ceil((hi.y - lo.y) / vx)) + 1;
  int nz = int(std::ceil((hi.z - lo.z) / vx)) + 1;
  std::vector<float> g(size_t(nx) * ny * nz);
  auto idx = [&](int x, int y, int z) { return (size_t(z) * ny + y) * nx + x; };
  auto P = [&](int x, int y, int z) { return lo + vec3(x * vx, y * vx, z * vx); };
  const int B = 4;
  int bx = (nx + B - 1) / B, by = (ny + B - 1) / B, bz = (nz + B - 1) / B;
  float skip = vx * B * 0.87f * o.safety;
  parallelFor(bz, [&](int k) {
    for (int j = 0; j < by; j++)
      for (int i = 0; i < bx; i++) {
        vec3 c = P(i * B, j * B, k * B) + vec3((B - 1) * vx * 0.5f);
        float dc = f(c);
        bool far = std::fabs(dc) > skip;
        for (int z = k * B; z < std::min(nz, (k + 1) * B); z++)
          for (int y = j * B; y < std::min(ny, (j + 1) * B); y++)
            for (int x = i * B; x < std::min(nx, (i + 1) * B); x++) g[idx(x, y, z)] = far ? dc : f(P(x, y, z));
      }
  });

  Mesh m;
  std::vector<int> cell(size_t(nx) * ny * nz, -1);
  static const int E[12][2] = {{0, 1}, {2, 3}, {4, 5}, {6, 7}, {0, 2}, {1, 3}, {4, 6}, {5, 7}, {0, 4}, {1, 5}, {2, 6}, {3, 7}};
  for (int z = 0; z + 1 < nz; z++)
    for (int y = 0; y + 1 < ny; y++)
      for (int x = 0; x + 1 < nx; x++) {
        float d[8];
        int mask = 0;
        for (int c = 0; c < 8; c++) {
          d[c] = g[idx(x + (c & 1), y + ((c >> 1) & 1), z + ((c >> 2) & 1))];
          if (d[c] < 0) mask |= 1 << c;
        }
        if (mask == 0 || mask == 255) continue;
        vec3 sum;
        int cnt = 0;
        for (auto& e : E) {
          int a = e[0], b = e[1];
          if ((d[a] < 0) == (d[b] < 0)) continue;
          float t = d[a] / (d[a] - d[b]);
          vec3 pa(float(a & 1), float((a >> 1) & 1), float((a >> 2) & 1));
          vec3 pb(float(b & 1), float((b >> 1) & 1), float((b >> 2) & 1));
          sum += lerp(pa, pb, t);
          cnt++;
        }
        vec3 p = P(x, y, z) + sum * (vx / cnt);
        cell[idx(x, y, z)] = int(m.add(p, {0, 1, 0}));
      }
  auto emit = [&](int a, int b, int c, int d, bool flip) {
    if (a < 0 || b < 0 || c < 0 || d < 0) return;
    if (flip) m.quad(a, d, c, b);
    else m.quad(a, b, c, d);
  };
  for (int z = 1; z + 1 < nz; z++)
    for (int y = 1; y + 1 < ny; y++)
      for (int x = 1; x + 1 < nx; x++) {
        float d0 = g[idx(x, y, z)];
        bool in = d0 < 0;
        if (x + 1 < nx && (g[idx(x + 1, y, z)] < 0) != in)
          emit(cell[idx(x, y - 1, z - 1)], cell[idx(x, y, z - 1)], cell[idx(x, y, z)], cell[idx(x, y - 1, z)], !in);
        if (y + 1 < ny && (g[idx(x, y + 1, z)] < 0) != in)
          emit(cell[idx(x - 1, y, z - 1)], cell[idx(x - 1, y, z)], cell[idx(x, y, z)], cell[idx(x, y, z - 1)], !in);
        if (z + 1 < nz && (g[idx(x, y, z + 1)] < 0) != in)
          emit(cell[idx(x - 1, y - 1, z)], cell[idx(x, y - 1, z)], cell[idx(x, y, z)], cell[idx(x - 1, y, z)], !in);
      }

  // normals from the field gradient, ambient occlusion from the field itself
  float ao = o.aoDist > 0 ? o.aoDist : vx * 4;
  parallelFor(int(m.v.size()), [&](int k) {
    Vert& v = m.v[k];
    float e = vx * 0.5f;
    vec3 p = v.p;
    vec3 n(f(p + vec3(e, 0, 0)) - f(p - vec3(e, 0, 0)), f(p + vec3(0, e, 0)) - f(p - vec3(0, e, 0)),
           f(p + vec3(0, 0, e)) - f(p - vec3(0, 0, e)));
    v.n = normalize(n);
    float occ = 0, w = 0.5f;
    for (int s = 1; s <= 5; s++) {
      float h = ao * s / 5.0f;
      float dist = f(p + v.n * h);
      occ += w * sat((h - dist) / h);
      w *= 0.75f;
    }
    v.d = {sat(1 - occ * 0.8f), 0, 0, 0};
    if (o.data) {
      vec4 d = o.data(p, v.n);
      if (d.x >= 0) v.d.x = d.x * v.d.x;
      v.d.y = d.y; v.d.z = d.z; v.d.w = d.w;
    }
    v.uv = {0, 0};
  });
  return m;
}

std::vector<Piece> fracture(const SdfFn& f, vec3 lo, vec3 hi, const std::vector<vec3>& seeds, const SdfOpts& o,
                            float jagged) {
  std::vector<Piece> out;
  for (size_t s = 0; s < seeds.size(); s++) {
    auto cellF = [&](vec3 p) {
      vec3 q = p + vec3(vnoise(p * (0.7f / jagged)), vnoise(p * (0.7f / jagged) + vec3(9.1f)),
                        vnoise(p * (0.7f / jagged) + vec3(23.7f))) * (jagged * 0.6f);
      float d = -1e9f;
      for (size_t j = 0; j < seeds.size(); j++) {
        if (j == s) continue;
        vec3 mid = (seeds[s] + seeds[j]) * 0.5f;
        d = std::max(d, dot(q - mid, normalize(seeds[j] - seeds[s])) + o.voxel * 0.15f);
      }
      return std::max(f(p), d);
    };
    // find the occupied box on a coarse grid
    vec3 a(1e9f), b(-1e9f);
    const int N = 24;
    vec3 step = (hi - lo) / float(N);
    float reach = length(step) * 0.6f;
    for (int z = 0; z <= N; z++)
      for (int y = 0; y <= N; y++)
        for (int x = 0; x <= N; x++) {
          vec3 p = lo + step * vec3(float(x), float(y), float(z));
          if (cellF(p) < reach) { a = vmin(a, p); b = vmax(b, p); }
        }
    if (a.x > b.x) continue;
    Mesh m = surfaceNets(cellF, a - step, b + step, o);
    if (m.v.size() < 12) continue;
    vec3 c;
    for (auto& v : m.v) c += v.p;
    c = c / float(m.v.size());
    for (auto& v : m.v) v.p -= c;
    out.push_back({std::move(m), c});
  }
  return out;
}

// ------------------------------------------------------------------ cache
std::string gCacheDir = "cache";

static bool readMesh(FILE* f, Mesh& m) {
  uint64_t nv, ni;
  if (fread(&nv, 8, 1, f) != 1 || fread(&ni, 8, 1, f) != 1) return false;
  m.v.resize(nv);
  m.i.resize(ni);
  return fread(m.v.data(), sizeof(Vert), nv, f) == nv && fread(m.i.data(), 4, ni, f) == ni;
}
static void writeMesh(FILE* f, const Mesh& m) {
  uint64_t nv = m.v.size(), ni = m.i.size();
  fwrite(&nv, 8, 1, f);
  fwrite(&ni, 8, 1, f);
  fwrite(m.v.data(), sizeof(Vert), nv, f);
  fwrite(m.i.data(), 4, ni, f);
}
Mesh cachedMesh(const std::string& key, const std::function<Mesh()>& build) {
  mkdir(gCacheDir.c_str(), 0755);
  std::string path = gCacheDir + "/" + key + ".mesh";
  Mesh m;
  if (FILE* f = fopen(path.c_str(), "rb")) {
    bool ok = readMesh(f, m);
    fclose(f);
    if (ok) return m;
  }
  fprintf(stderr, "sculpting %s...\n", key.c_str());
  m = build();
  std::string tmp = path + ".tmp";
  if (FILE* f = fopen(tmp.c_str(), "wb")) {
    writeMesh(f, m);
    fclose(f);
    rename(tmp.c_str(), path.c_str());
  }
  return m;
}
std::vector<Piece> cachedPieces(const std::string& key, const std::function<std::vector<Piece>()>& build) {
  mkdir(gCacheDir.c_str(), 0755);
  std::string path = gCacheDir + "/" + key + ".pieces";
  std::vector<Piece> p;
  if (FILE* f = fopen(path.c_str(), "rb")) {
    uint64_t n = 0;
    bool ok = fread(&n, 8, 1, f) == 1;
    for (uint64_t k = 0; ok && k < n; k++) {
      Piece pc;
      ok = fread(&pc.center, sizeof(vec3), 1, f) == 1 && readMesh(f, pc.mesh);
      p.push_back(std::move(pc));
    }
    fclose(f);
    if (ok && n) return p;
    p.clear();
  }
  fprintf(stderr, "fracturing %s...\n", key.c_str());
  p = build();
  std::string tmp = path + ".tmp";
  if (FILE* f = fopen(tmp.c_str(), "wb")) {
    uint64_t n = p.size();
    fwrite(&n, 8, 1, f);
    for (auto& pc : p) {
      fwrite(&pc.center, sizeof(vec3), 1, f);
      writeMesh(f, pc.mesh);
    }
    fclose(f);
    rename(tmp.c_str(), path.c_str());
  }
  return p;
}
