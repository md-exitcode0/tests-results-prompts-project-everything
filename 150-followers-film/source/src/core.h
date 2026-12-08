// Math, noise, random and easing used everywhere.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <string>
#include <thread>
#include <atomic>
#include <vector>

constexpr float PI = 3.14159265358979f;
constexpr float TAU = 6.28318530717959f;

struct vec2 {
  float x = 0, y = 0;
  vec2() = default;
  vec2(float x, float y) : x(x), y(y) {}
  explicit vec2(float s) : x(s), y(s) {}
};
inline vec2 operator+(vec2 a, vec2 b) { return {a.x + b.x, a.y + b.y}; }
inline vec2 operator-(vec2 a, vec2 b) { return {a.x - b.x, a.y - b.y}; }
inline vec2 operator*(vec2 a, float s) { return {a.x * s, a.y * s}; }
inline vec2 operator*(float s, vec2 a) { return {a.x * s, a.y * s}; }
inline float dot(vec2 a, vec2 b) { return a.x * b.x + a.y * b.y; }
inline float length(vec2 a) { return std::sqrt(dot(a, a)); }

struct vec3 {
  float x = 0, y = 0, z = 0;
  vec3() = default;
  vec3(float x, float y, float z) : x(x), y(y), z(z) {}
  explicit vec3(float s) : x(s), y(s), z(s) {}
  float& operator[](int i) { return (&x)[i]; }
  float operator[](int i) const { return (&x)[i]; }
};
inline vec3 operator+(vec3 a, vec3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline vec3 operator-(vec3 a, vec3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline vec3 operator-(vec3 a) { return {-a.x, -a.y, -a.z}; }
inline vec3 operator*(vec3 a, vec3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline vec3 operator/(vec3 a, vec3 b) { return {a.x / b.x, a.y / b.y, a.z / b.z}; }
inline vec3 operator*(vec3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
inline vec3 operator*(float s, vec3 a) { return {a.x * s, a.y * s, a.z * s}; }
inline vec3 operator/(vec3 a, float s) { return {a.x / s, a.y / s, a.z / s}; }
inline vec3& operator+=(vec3& a, vec3 b) { a = a + b; return a; }
inline vec3& operator-=(vec3& a, vec3 b) { a = a - b; return a; }
inline vec3& operator*=(vec3& a, float s) { a = a * s; return a; }
inline float dot(vec3 a, vec3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline vec3 cross(vec3 a, vec3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float length(vec3 a) { return std::sqrt(dot(a, a)); }
inline vec3 normalize(vec3 a) { float l = length(a); return l > 1e-8f ? a / l : vec3(0, 1, 0); }
inline vec3 vmin(vec3 a, vec3 b) { return {std::min(a.x, b.x), std::min(a.y, b.y), std::min(a.z, b.z)}; }
inline vec3 vmax(vec3 a, vec3 b) { return {std::max(a.x, b.x), std::max(a.y, b.y), std::max(a.z, b.z)}; }
inline vec3 vabs(vec3 a) { return {std::fabs(a.x), std::fabs(a.y), std::fabs(a.z)}; }

struct vec4 {
  float x = 0, y = 0, z = 0, w = 0;
  vec4() = default;
  vec4(float x, float y, float z, float w) : x(x), y(y), z(z), w(w) {}
  vec4(vec3 v, float w) : x(v.x), y(v.y), z(v.z), w(w) {}
  vec3 xyz() const { return {x, y, z}; }
};

inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
inline float sat(float x) { return clampf(x, 0, 1); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline vec3 lerp(vec3 a, vec3 b, float t) { return a + (b - a) * t; }
inline float smooth(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }
inline float fractf(float x) { return x - std::floor(x); }

// ---- easing ----
inline float easeIO(float t) { t = sat(t); return t * t * (3 - 2 * t); }
inline float easeIO5(float t) { t = sat(t); return t * t * t * (t * (t * 6 - 15) + 10); }
inline float easeIn(float t) { t = sat(t); return t * t * t; }
inline float easeOut(float t) { t = sat(t); float u = 1 - t; return 1 - u * u * u; }
inline float easeOutBack(float t) { t = sat(t); float u = t - 1; return 1 + 2.70158f * u * u * u + 1.70158f * u * u; }
inline float pulse(float t, float at, float attack, float release) {
  if (t < at - attack) return 0;
  if (t < at) return easeIO((t - (at - attack)) / attack);
  return std::exp(-(t - at) / release);
}
inline float window(float t, float a, float b, float fade = 0.2f) { return smooth(a, a + fade, t) * (1 - smooth(b - fade, b, t)); }

// ---- random & noise ----
inline uint32_t hashu(uint32_t x) {
  x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x;
}
inline float hash1(uint32_t x) { return (hashu(x) >> 8) * (1.0f / 16777216.0f); }
inline float hash3i(int x, int y, int z) { return hash1(hashu(hashu(uint32_t(x) * 73856093u) ^ (uint32_t(y) * 19349663u)) ^ (uint32_t(z) * 83492791u)); }

struct Rng {
  uint32_t s;
  explicit Rng(uint32_t seed = 1) : s(hashu(seed * 2654435761u + 12345u)) { if (!s) s = 1; }
  float f() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s >> 8) * (1.0f / 16777216.0f); }
  float f(float a, float b) { return a + (b - a) * f(); }
  int i(int n) { return int(f() * n) % n; }
  vec3 dir() {
    float z = f(-1, 1), a = f(0, TAU), r = std::sqrt(std::max(0.0f, 1 - z * z));
    return {r * std::cos(a), z, r * std::sin(a)};
  }
  vec3 ball() { return dir() * std::cbrt(f()); }
};

inline float vnoise(vec3 p) {
  int ix = int(std::floor(p.x)), iy = int(std::floor(p.y)), iz = int(std::floor(p.z));
  float fx = p.x - ix, fy = p.y - iy, fz = p.z - iz;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  auto h = [&](int a, int b, int c) { return hash3i(ix + a, iy + b, iz + c); };
  float x00 = lerpf(h(0, 0, 0), h(1, 0, 0), fx), x10 = lerpf(h(0, 1, 0), h(1, 1, 0), fx);
  float x01 = lerpf(h(0, 0, 1), h(1, 0, 1), fx), x11 = lerpf(h(0, 1, 1), h(1, 1, 1), fx);
  return lerpf(lerpf(x00, x10, fy), lerpf(x01, x11, fy), fz) * 2 - 1;
}
inline float fbm(vec3 p, int oct = 4) {
  float a = 0.5f, s = 0;
  for (int i = 0; i < oct; i++) { s += a * vnoise(p); p = p * 2.03f + vec3(11.7f, 3.1f, 7.9f); a *= 0.5f; }
  return s;
}
inline float noise1(float t, uint32_t seed = 0) { return vnoise({t, seed * 13.37f, seed * 7.1f}); }
inline vec3 noise3(float t, uint32_t seed = 0) {
  return {noise1(t, seed), noise1(t + 31.4f, seed + 101), noise1(t + 71.7f, seed + 211)};
}
// Cheap curl noise for particle turbulence.
inline vec3 curlNoise(vec3 p) {
  const float e = 0.35f;
  auto n = [](vec3 q) { return vec3(vnoise(q), vnoise(q + vec3(31.4f, 17.2f, 5.1f)), vnoise(q + vec3(-7.3f, 43.9f, 23.8f))); };
  vec3 dx = n(p + vec3(e, 0, 0)) - n(p - vec3(e, 0, 0));
  vec3 dy = n(p + vec3(0, e, 0)) - n(p - vec3(0, e, 0));
  vec3 dz = n(p + vec3(0, 0, e)) - n(p - vec3(0, 0, e));
  return vec3(dy.z - dz.y, dz.x - dx.z, dx.y - dy.x) / (2 * e);
}

// ---- matrices (column major, like GL) ----
struct mat4 {
  float m[16];
  mat4() { for (int i = 0; i < 16; i++) m[i] = (i % 5 == 0) ? 1.0f : 0.0f; }
  float& at(int r, int c) { return m[c * 4 + r]; }
  float at(int r, int c) const { return m[c * 4 + r]; }
  vec3 pos() const { return {m[12], m[13], m[14]}; }
  void setPos(vec3 p) { m[12] = p.x; m[13] = p.y; m[14] = p.z; }
};
inline mat4 operator*(const mat4& a, const mat4& b) {
  mat4 r;
  for (int c = 0; c < 4; c++)
    for (int row = 0; row < 4; row++) {
      float s = 0;
      for (int k = 0; k < 4; k++) s += a.m[k * 4 + row] * b.m[c * 4 + k];
      r.m[c * 4 + row] = s;
    }
  return r;
}
inline vec3 xform(const mat4& m, vec3 p) {
  return {m.m[0] * p.x + m.m[4] * p.y + m.m[8] * p.z + m.m[12],
          m.m[1] * p.x + m.m[5] * p.y + m.m[9] * p.z + m.m[13],
          m.m[2] * p.x + m.m[6] * p.y + m.m[10] * p.z + m.m[14]};
}
inline vec3 xformDir(const mat4& m, vec3 p) {
  return {m.m[0] * p.x + m.m[4] * p.y + m.m[8] * p.z,
          m.m[1] * p.x + m.m[5] * p.y + m.m[9] * p.z,
          m.m[2] * p.x + m.m[6] * p.y + m.m[10] * p.z};
}
inline vec4 mul4(const mat4& m, vec4 p) {
  return {m.m[0] * p.x + m.m[4] * p.y + m.m[8] * p.z + m.m[12] * p.w,
          m.m[1] * p.x + m.m[5] * p.y + m.m[9] * p.z + m.m[13] * p.w,
          m.m[2] * p.x + m.m[6] * p.y + m.m[10] * p.z + m.m[14] * p.w,
          m.m[3] * p.x + m.m[7] * p.y + m.m[11] * p.z + m.m[15] * p.w};
}
inline mat4 translate(vec3 t) { mat4 r; r.m[12] = t.x; r.m[13] = t.y; r.m[14] = t.z; return r; }
inline mat4 scale(vec3 s) { mat4 r; r.m[0] = s.x; r.m[5] = s.y; r.m[10] = s.z; return r; }
inline mat4 scale(float s) { return scale(vec3(s)); }
inline mat4 rotX(float a) { mat4 r; float c = std::cos(a), s = std::sin(a); r.at(1, 1) = c; r.at(1, 2) = -s; r.at(2, 1) = s; r.at(2, 2) = c; return r; }
inline mat4 rotY(float a) { mat4 r; float c = std::cos(a), s = std::sin(a); r.at(0, 0) = c; r.at(0, 2) = s; r.at(2, 0) = -s; r.at(2, 2) = c; return r; }
inline mat4 rotZ(float a) { mat4 r; float c = std::cos(a), s = std::sin(a); r.at(0, 0) = c; r.at(0, 1) = -s; r.at(1, 0) = s; r.at(1, 1) = c; return r; }
inline mat4 rotAxis(vec3 axis, float a) {
  vec3 u = normalize(axis);
  float c = std::cos(a), s = std::sin(a), t = 1 - c;
  mat4 r;
  r.at(0, 0) = t * u.x * u.x + c; r.at(0, 1) = t * u.x * u.y - s * u.z; r.at(0, 2) = t * u.x * u.z + s * u.y;
  r.at(1, 0) = t * u.x * u.y + s * u.z; r.at(1, 1) = t * u.y * u.y + c; r.at(1, 2) = t * u.y * u.z - s * u.x;
  r.at(2, 0) = t * u.x * u.z - s * u.y; r.at(2, 1) = t * u.y * u.z + s * u.x; r.at(2, 2) = t * u.z * u.z + c;
  return r;
}
inline vec3 rotate(vec3 v, vec3 axis, float a) { return xformDir(rotAxis(axis, a), v); }
// Basis matrix from columns x,y,z and origin.
inline vec3 anyPerp(vec3 d) {
  vec3 a = std::fabs(d.y) < 0.92f ? vec3(0, 1, 0) : vec3(1, 0, 0);
  return normalize(cross(a, d));
}
inline mat4 basis(vec3 x, vec3 y, vec3 z, vec3 o) {
  mat4 r;
  r.m[0] = x.x; r.m[1] = x.y; r.m[2] = x.z;
  r.m[4] = y.x; r.m[5] = y.y; r.m[6] = y.z;
  r.m[8] = z.x; r.m[9] = z.y; r.m[10] = z.z;
  r.m[12] = o.x; r.m[13] = o.y; r.m[14] = o.z;
  return r;
}
// Frame whose +Z points along fwd.
inline mat4 frameZ(vec3 pos, vec3 fwd, vec3 up = {0, 1, 0}, float roll = 0) {
  vec3 z = normalize(fwd);
  if (std::fabs(dot(z, normalize(up))) > 0.995f) up = vec3(0, 0, std::fabs(z.y) > 0 ? (z.y > 0 ? -1.f : 1.f) : 1.f);
  vec3 x = normalize(cross(up, z));
  vec3 y = cross(z, x);
  if (roll != 0) { x = rotate(x, z, roll); y = rotate(y, z, roll); }
  return basis(x, y, z, pos);
}
inline mat4 perspective(float fovy, float aspect, float zn, float zf) {
  mat4 r;
  float f = 1.0f / std::tan(fovy * 0.5f);
  for (float& v : r.m) v = 0;
  r.at(0, 0) = f / aspect;
  r.at(1, 1) = f;
  r.at(2, 2) = (zf + zn) / (zn - zf);
  r.at(2, 3) = 2 * zf * zn / (zn - zf);
  r.at(3, 2) = -1;
  return r;
}
inline mat4 ortho(float l, float r_, float b, float t, float n, float f) {
  mat4 r;
  r.at(0, 0) = 2 / (r_ - l); r.at(1, 1) = 2 / (t - b); r.at(2, 2) = -2 / (f - n);
  r.at(0, 3) = -(r_ + l) / (r_ - l); r.at(1, 3) = -(t + b) / (t - b); r.at(2, 3) = -(f + n) / (f - n);
  return r;
}
inline mat4 lookAt(vec3 eye, vec3 at, vec3 up = {0, 1, 0}, float roll = 0) {
  vec3 f = normalize(at - eye);
  if (std::fabs(dot(f, up)) > 0.999f) up = {0, 0, -1};
  vec3 s = normalize(cross(f, up));
  vec3 u = cross(s, f);
  if (roll != 0) { s = rotate(s, f, roll); u = rotate(u, f, roll); }
  mat4 r;
  r.at(0, 0) = s.x; r.at(0, 1) = s.y; r.at(0, 2) = s.z; r.at(0, 3) = -dot(s, eye);
  r.at(1, 0) = u.x; r.at(1, 1) = u.y; r.at(1, 2) = u.z; r.at(1, 3) = -dot(u, eye);
  r.at(2, 0) = -f.x; r.at(2, 1) = -f.y; r.at(2, 2) = -f.z; r.at(2, 3) = dot(f, eye);
  return r;
}
inline mat4 inverse(const mat4& a) {
  const float* m = a.m;
  float inv[16];
  inv[0] = m[5] * m[10] * m[15] - m[5] * m[11] * m[14] - m[9] * m[6] * m[15] + m[9] * m[7] * m[14] + m[13] * m[6] * m[11] - m[13] * m[7] * m[10];
  inv[4] = -m[4] * m[10] * m[15] + m[4] * m[11] * m[14] + m[8] * m[6] * m[15] - m[8] * m[7] * m[14] - m[12] * m[6] * m[11] + m[12] * m[7] * m[10];
  inv[8] = m[4] * m[9] * m[15] - m[4] * m[11] * m[13] - m[8] * m[5] * m[15] + m[8] * m[7] * m[13] + m[12] * m[5] * m[11] - m[12] * m[7] * m[9];
  inv[12] = -m[4] * m[9] * m[14] + m[4] * m[10] * m[13] + m[8] * m[5] * m[14] - m[8] * m[6] * m[13] - m[12] * m[5] * m[10] + m[12] * m[6] * m[9];
  inv[1] = -m[1] * m[10] * m[15] + m[1] * m[11] * m[14] + m[9] * m[2] * m[15] - m[9] * m[3] * m[14] - m[13] * m[2] * m[11] + m[13] * m[3] * m[10];
  inv[5] = m[0] * m[10] * m[15] - m[0] * m[11] * m[14] - m[8] * m[2] * m[15] + m[8] * m[3] * m[14] + m[12] * m[2] * m[11] - m[12] * m[3] * m[10];
  inv[9] = -m[0] * m[9] * m[15] + m[0] * m[11] * m[13] + m[8] * m[1] * m[15] - m[8] * m[3] * m[13] - m[12] * m[1] * m[11] + m[12] * m[3] * m[9];
  inv[13] = m[0] * m[9] * m[14] - m[0] * m[10] * m[13] - m[8] * m[1] * m[14] + m[8] * m[2] * m[13] + m[12] * m[1] * m[10] - m[12] * m[2] * m[9];
  inv[2] = m[1] * m[6] * m[15] - m[1] * m[7] * m[14] - m[5] * m[2] * m[15] + m[5] * m[3] * m[14] + m[13] * m[2] * m[7] - m[13] * m[3] * m[6];
  inv[6] = -m[0] * m[6] * m[15] + m[0] * m[7] * m[14] + m[4] * m[2] * m[15] - m[4] * m[3] * m[14] - m[12] * m[2] * m[7] + m[12] * m[3] * m[6];
  inv[10] = m[0] * m[5] * m[15] - m[0] * m[7] * m[13] - m[4] * m[1] * m[15] + m[4] * m[3] * m[13] + m[12] * m[1] * m[7] - m[12] * m[3] * m[5];
  inv[14] = -m[0] * m[5] * m[14] + m[0] * m[6] * m[13] + m[4] * m[1] * m[14] - m[4] * m[2] * m[13] - m[12] * m[1] * m[6] + m[12] * m[2] * m[5];
  inv[3] = -m[1] * m[6] * m[11] + m[1] * m[7] * m[10] + m[5] * m[2] * m[11] - m[5] * m[3] * m[10] - m[9] * m[2] * m[7] + m[9] * m[3] * m[6];
  inv[7] = m[0] * m[6] * m[11] - m[0] * m[7] * m[10] - m[4] * m[2] * m[11] + m[4] * m[3] * m[10] + m[8] * m[2] * m[7] - m[8] * m[3] * m[6];
  inv[11] = -m[0] * m[5] * m[11] + m[0] * m[7] * m[9] + m[4] * m[1] * m[11] - m[4] * m[3] * m[9] - m[8] * m[1] * m[7] + m[8] * m[3] * m[5];
  inv[15] = m[0] * m[5] * m[10] - m[0] * m[6] * m[9] - m[4] * m[1] * m[10] + m[4] * m[2] * m[9] + m[8] * m[1] * m[6] - m[8] * m[2] * m[5];
  float det = m[0] * inv[0] + m[1] * inv[4] + m[2] * inv[8] + m[3] * inv[12];
  mat4 r;
  if (std::fabs(det) < 1e-20f) return r;
  det = 1.0f / det;
  for (int i = 0; i < 16; i++) r.m[i] = inv[i] * det;
  return r;
}

// ---- splines ----
inline vec3 catmull(vec3 p0, vec3 p1, vec3 p2, vec3 p3, float t) {
  float t2 = t * t, t3 = t2 * t;
  return (p1 * 2.0f + (p2 - p0) * t + (p0 * 2.0f - p1 * 5.0f + p2 * 4.0f - p3) * t2 + (p1 * 3.0f - p0 - p2 * 3.0f + p3) * t3) * 0.5f;
}
inline vec3 bezier(vec3 a, vec3 b, vec3 c, vec3 d, float t) {
  float u = 1 - t;
  return a * (u * u * u) + b * (3 * u * u * t) + c * (3 * u * t * t) + d * (t * t * t);
}
// Keyframed vector track with Hermite interpolation (non-uniform times).
struct Key { float t; vec3 v; };
inline vec3 track(float t, const std::vector<Key>& k) {
  if (k.empty()) return {};
  if (t <= k.front().t) return k.front().v;
  if (t >= k.back().t) return k.back().v;
  size_t i = 0;
  while (i + 2 < k.size() && t > k[i + 1].t) i++;
  float h = k[i + 1].t - k[i].t;
  float u = (t - k[i].t) / h;
  auto slope = [&](size_t j) -> vec3 {
    size_t a = j > 0 ? j - 1 : j, b = j + 1 < k.size() ? j + 1 : j;
    return (k[b].v - k[a].v) / std::max(1e-5f, k[b].t - k[a].t);
  };
  vec3 m0 = slope(i) * h, m1 = slope(i + 1) * h;
  float u2 = u * u, u3 = u2 * u;
  return k[i].v * (2 * u3 - 3 * u2 + 1) + m0 * (u3 - 2 * u2 + u) + k[i + 1].v * (-2 * u3 + 3 * u2) + m1 * (u3 - u2);
}
struct Key1 { float t, v; };
inline float track1(float t, const std::vector<Key1>& k) {
  if (t <= k.front().t) return k.front().v;
  if (t >= k.back().t) return k.back().v;
  size_t i = 0;
  while (i + 2 < k.size() && t > k[i + 1].t) i++;
  float u = (t - k[i].t) / (k[i + 1].t - k[i].t);
  return lerpf(k[i].v, k[i + 1].v, easeIO(u));
}
// Uniform Catmull-Rom path sampled by arc length.
struct Path {
  std::vector<vec3> pts;
  std::vector<float> len;   // cumulative length at fine samples
  std::vector<vec3> samp;
  Path() = default;
  explicit Path(std::vector<vec3> p) : pts(std::move(p)) { build(); }
  void build() {
    samp.clear(); len.clear();
    int n = int(pts.size());
    for (int i = 0; i + 1 < n; i++) {
      vec3 p0 = pts[i > 0 ? i - 1 : 0], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2 < n ? i + 2 : n - 1];
      for (int s = 0; s < 32; s++) samp.push_back(catmull(p0, p1, p2, p3, s / 32.0f));
    }
    samp.push_back(pts.back());
    len.resize(samp.size());
    len[0] = 0;
    for (size_t i = 1; i < samp.size(); i++) len[i] = len[i - 1] + length(samp[i] - samp[i - 1]);
  }
  float total() const { return len.empty() ? 0 : len.back(); }
  vec3 at(float s) const {
    if (s <= 0) return samp[0] + normalize(samp[1] - samp[0]) * s;
    if (s >= total()) return samp.back() + normalize(samp.back() - samp[samp.size() - 2]) * (s - total());
    size_t i = std::lower_bound(len.begin(), len.end(), s) - len.begin();
    i = std::max<size_t>(1, i);
    float u = (s - len[i - 1]) / std::max(1e-6f, len[i] - len[i - 1]);
    return lerp(samp[i - 1], samp[i], u);
  }
  vec3 tangent(float s) const { return normalize(at(s + 1.5f) - at(s - 1.5f)); }
};

// ---- parallel for ----
inline void parallelFor(int n, const std::function<void(int)>& fn, int threads = 0) {
  if (threads <= 0) threads = std::max(1u, std::thread::hardware_concurrency() - 2);
  if (n < 2 || threads == 1) { for (int i = 0; i < n; i++) fn(i); return; }
  std::atomic<int> next{0};
  std::vector<std::thread> t;
  for (int k = 0; k < std::min(threads, n); k++)
    t.emplace_back([&] { for (int i; (i = next++) < n;) fn(i); });
  for (auto& th : t) th.join();
}
