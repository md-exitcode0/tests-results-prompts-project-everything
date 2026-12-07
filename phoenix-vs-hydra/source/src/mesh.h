// Procedural geometry: builders, SDF sculpting + surface nets, Voronoi fracture.
#pragma once
#include "core.h"
#include "gl.h"

// d.x = baked ambient occlusion, d.y..w = per-material masks
struct Vert {
  vec3 p, n;
  vec2 uv;
  vec4 d{1, 0, 0, 0};
};

struct Mesh {
  std::vector<Vert> v;
  std::vector<uint32_t> i;
  uint32_t add(const Vert& x) { v.push_back(x); return uint32_t(v.size() - 1); }
  uint32_t add(vec3 p, vec3 n, vec2 uv = {}, vec4 d = {1, 0, 0, 0}) { return add(Vert{p, n, uv, d}); }
  void tri(uint32_t a, uint32_t b, uint32_t c) { i.push_back(a); i.push_back(b); i.push_back(c); }
  void quad(uint32_t a, uint32_t b, uint32_t c, uint32_t d) { tri(a, b, c); tri(a, c, d); }
  void append(const Mesh& m, const mat4& xf);
  void append(const Mesh& m) { append(m, mat4()); }
  void transform(const mat4& xf);
  void computeNormals();
  void setData(vec4 d) { for (auto& x : v) x.d = d; }
  void mask(int channel, float value) { for (auto& x : v) (&x.d.x)[channel] = value; }
  void bounds(vec3& lo, vec3& hi) const;
};

struct GpuMesh {
  GLuint vao = 0, vbo = 0, ibo = 0;
  size_t vcap = 0, icap = 0;
  int count = 0;
  vec3 center;
  float radius = 0;
  void upload(const Mesh& m, bool dynamic = false);
};

// ---- builders (all centred on origin unless noted) ----
Mesh makeSphere(float r, int rings = 16, int seg = 24);
Mesh makeBox(vec3 half);
Mesh makeCylinder(float r0, float r1, float h, int seg = 12, bool caps = true); // along +Y from 0 to h
Mesh makeTorus(float R, float r, int seg = 16, int sides = 8);
Mesh makeLathe(const std::vector<vec2>& profile /*radius,y*/, int seg);
// Tube through points; radius(u) with u in 0..1. uv.x = angle 0..1, uv.y = arc length.
void buildTube(Mesh& m, const std::vector<vec3>& pts, const std::function<float(float)>& radius, int sides,
               vec3 upHint = {0, 1, 0}, bool cap0 = false, bool cap1 = true, vec4 data = {1, 0, 0, 0});
Mesh makeGrid(int nx, int nz);  // unit grid x in [-0.5,0.5], z in [0,1], y=0

// ---- signed distance helpers ----
inline float sdSphere(vec3 p, float r) { return length(p) - r; }
inline float sdEllipsoid(vec3 p, vec3 r) {
  float k0 = length(p / r), k1 = length(p / (r * r));
  return k1 > 1e-8f ? k0 * (k0 - 1.0f) / k1 : -std::min(r.x, std::min(r.y, r.z));
}
inline float sdBox(vec3 p, vec3 b, float round = 0) {
  vec3 q = vabs(p) - b + vec3(round);
  return length(vmax(q, vec3(0))) + std::min(std::max(q.x, std::max(q.y, q.z)), 0.0f) - round;
}
// capsule from a to b with radius ra at a and rb at b
inline float sdCone(vec3 p, vec3 a, vec3 b, float ra, float rb) {
  vec3 ab = b - a, ap = p - a;
  float t = sat(dot(ap, ab) / std::max(1e-6f, dot(ab, ab)));
  return length(ap - ab * t) - lerpf(ra, rb, t);
}
inline float sdCylY(vec3 p, float r, float h0, float h1) {
  float d = std::sqrt(p.x * p.x + p.z * p.z) - r;
  float dy = std::max(h0 - p.y, p.y - h1);
  return std::min(std::max(d, dy), 0.0f) + length(vec2(std::max(d, 0.0f), std::max(dy, 0.0f)));
}
inline float sdTorusY(vec3 p, float R, float r) {
  vec2 q(std::sqrt(p.x * p.x + p.z * p.z) - R, p.y);
  return length(q) - r;
}
inline float smin(float a, float b, float k) {
  float h = sat(0.5f + 0.5f * (b - a) / k);
  return lerpf(b, a, h) - k * h * (1 - h);
}
inline float smax(float a, float b, float k) { return -smin(-a, -b, k); }

struct SdfOpts {
  float voxel = 0.5f;
  float aoDist = 0;     // 0 => 4 voxels
  float safety = 1.6f;  // narrow-band skip factor (raise for strongly displaced fields)
  std::function<vec4(vec3, vec3)> data;  // (pos, normal) -> masks; x overrides AO if >=0
};
using SdfFn = std::function<float(vec3)>;
Mesh surfaceNets(const SdfFn& f, vec3 lo, vec3 hi, const SdfOpts& o);

struct Piece {
  Mesh mesh;     // centred on its own centroid
  vec3 center;   // centroid in object space
};
std::vector<Piece> fracture(const SdfFn& f, vec3 lo, vec3 hi, const std::vector<vec3>& seeds, const SdfOpts& o,
                            float jagged);

// ---- cache (meshes are expensive to sculpt, so keep them on disk between runs) ----
extern std::string gCacheDir;
Mesh cachedMesh(const std::string& key, const std::function<Mesh()>& build);
std::vector<Piece> cachedPieces(const std::string& key, const std::function<std::vector<Piece>()>& build);
