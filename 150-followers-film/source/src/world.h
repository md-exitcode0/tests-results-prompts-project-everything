// The mountain: terrain, trail, lake, forest, camps. Built once, never moves.
#pragma once
#include "core.h"

struct Vert {
  vec3 p, n;
  float shade;  // terrain: moon visibility. props: material id
};
struct MeshData {
  std::vector<Vert> v;
  std::vector<uint32_t> i;
};
struct Inst {  // std430
  vec4 posScale, rotTint;
};

extern const vec3 MOON_DIR;
constexpr float SUMMIT_Y = 100.0f;
// the frozen lake in the valley below the trailhead
constexpr float LAKE_X = -6.0f, LAKE_Z = 166.0f, LAKE_RX = 84.0f, LAKE_RZ = 46.0f, LAKE_Y = 7.0f;

float heightAt(float x, float z);
vec3 normalAt(float x, float z, float e = 0.4f);

struct World {
  Path trail;  // from the valley (s = 0) to the fire (s = total)
  MeshData terrain, tree, log, stone, climber, sitter, tent, cornice, pole, flag;
  std::vector<Inst> trees, logs, stones, tents, poles, flags;
  std::vector<vec4> trailTex;  // TRAIL_TEX^2: distance, arc length, signed side
  std::vector<float> horizon;  // elevation (tangent) of the skyline seen from the lake, by azimuth
  std::vector<vec4> shadowers;  // x, z, radius, height: things around the fire that throw shadows
  static constexpr int TRAIL_TEX = 1024;
  static constexpr float TRAIL_HALF = 128.0f;
  vec3 fire;
  void build();
};
