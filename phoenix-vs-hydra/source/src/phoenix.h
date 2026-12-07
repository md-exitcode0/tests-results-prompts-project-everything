// The Phoenix: a jointed skeleton dressed in individual feathers, with a comet tail.
#pragma once
#include "fx.h"

struct PhoenixPose {
  vec3 pos{0, 30, 0};
  vec3 fwd{0, 0, 1};
  float roll = 0;
  float scale = 1;
  float flapRate = 1.05f;   // beats per second
  float flapAmp = 0.62f;    // radians at the shoulder
  float flapBias = 0.10f;   // wings held up(+)/down(-)
  float fold = 0;           // 0 spread .. 1 folded
  float sweep = 0;          // swept back for a dive
  float wrap = 0;           // wings folded forward around the body (before the nova)
  float beak = 0;
  vec3 look{0, 0, 0};
  float lookW = 0;
  float heat = 1;
  float white = 0;
  float dim = 0;
  float intensity = 1;
  float light = 1;          // strength of the light it casts
  float flare = 1;
  float tailFan = 0.55f;
  float embers = 1;
  float fire = 0;           // volumetric flames (0 = off)
  bool visible = true;
  bool gusts = true;
};

struct Phoenix {
  PhoenixPose pose;
  float phase = 0;
  float age = 0;

  void build();
  void reset(const PhoenixPose& p);
  void update(float dt, float t, const PhoenixPose& p, FX& fx);
  void draw(Scene& s, std::vector<PInst>& parts, Env& env, float t, const Camera& cam);

  // violence
  void shedFeathers(vec3 at, int n, float speed, float spread, FX& fx);
  void burst(FX& fx);  // the bird comes apart into feathers and embers

  // points the choreography cares about
  vec3 center() const { return xform(root, {0, 0.2f, 0}); }
  vec3 headPos() const { return xform(root, headLocal); }
  vec3 beakTip() const { return xform(root * headM, {0, -0.28f, 1.8f}); }
  vec3 wingTip(int side) const { return xform(root, {float(side) * J[3].x, J[3].y, J[3].z}); }
  vec3 wrist(int side) const { return xform(root, {float(side) * J[2].x, J[2].y, J[2].z}); }
  vec3 tailBase() const { return xform(root, {0, 0.1f, -3.2f}); }

  void clearFeathers() { loose.clear(); }

 private:
  GpuMesh feather, torso, skull, beakUp, beakLo, eyeBall, talon, neckGpu;
  Mesh neckMesh;
  struct Body { vec3 p, n; float len, wid, heat, seed; };
  std::vector<Body> bodyFeathers, headFeathers;
  static constexpr int NS = 7, NP = 38;
  std::vector<vec3> tail[NS];
  struct Loose { vec3 p, v, axis; float angle, spin, len, seed, age, heat; bool floating; };
  std::vector<Loose> loose;
  std::vector<mat4> prevM;
  size_t pi = 0;
  bool snapPrev = true;

  mat4 root, headM;
  vec3 headLocal;
  vec3 J[4], Nn[3];        // right wing joints and segment normals, body space
  vec3 neckPts[4];
  float foldNow = 0;
  float lastBeat = 0;
  vec3 lastPos;

  void solve();
  void place(Scene& s, GpuMesh* m, const mat4& model, int mat, vec4 params, vec4 tint, int flags);
};
