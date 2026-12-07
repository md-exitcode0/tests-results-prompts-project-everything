// What the film hands to the renderer every frame.
#pragma once
#include <map>
#include "mesh.h"

enum Material {
  M_STONE = 0, M_NECK, M_HIDE, M_HEAD, M_BONE, M_EYE, M_FLESH, M_METAL, M_WOOD, M_CLOTH, M_MUSHROOM,
  M_FEATHER, M_PHOENIX, M_GLOW, M_MEMBRANE, M_MUD, M_MOON, M_DEER, M_EGG, M_LEAF, M_CRITTER, M_FISH,
};

enum DrawFlags { F_NOSHADOW = 1, F_NOREFLECT = 2, F_NOCUBE = 4, F_TWOSIDED = 8, F_NOCULL = 16 };

// p0 = (material, a, b, c)   p1 = (tint.rgb, d)  -- meaning depends on material
struct Inst {
  mat4 model, prev;
  vec4 p0, p1;
};

struct Batch {
  GpuMesh* mesh = nullptr;
  int flags = 0;
  std::vector<uint32_t> ids;
};

struct Scene {
  std::vector<Inst> inst;
  std::vector<Batch> batches;
  std::map<std::pair<GpuMesh*, int>, int> lookup;
  void clear() {
    inst.clear();
    for (auto& b : batches) b.ids.clear();
  }
  void add(GpuMesh* m, const mat4& model, const mat4& prev, vec4 p0, vec4 p1, int flags = 0) {
    auto key = std::make_pair(m, flags);
    auto it = lookup.find(key);
    int b;
    if (it == lookup.end()) {
      b = int(batches.size());
      batches.push_back({m, flags, {}});
      lookup[key] = b;
    } else b = it->second;
    batches[b].ids.push_back(uint32_t(inst.size()));
    inst.push_back({model, prev, p0, p1});
  }
  void add(GpuMesh* m, const mat4& model, int mat, vec4 params = {0, 0, 0, 0}, vec4 tint = {1, 1, 1, 0}, int flags = 0) {
    add(m, model, model, {float(mat), params.x, params.y, params.z}, tint, flags);
  }
};

struct Light {
  vec3 pos;
  float radius;
  vec3 color;  // already multiplied by intensity
  float soft = 1.0f;  // source size, metres
};

// Billboard particle. type is one of P_*.
enum ParticleType {
  P_GLOW = 0, P_EMBER, P_SMOKE, P_FIRE, P_DROP, P_FOAM, P_BUBBLE, P_ASH, P_SPARK, P_FIREFLY, P_STEAM, P_VENOM,
  P_BOLT, P_SLIME, P_MOTE, P_RING,
};
struct PInst {
  vec4 posSize;     // xyz, radius
  vec4 velStretch;  // world-space axis (velocity * shutter), unused w
  vec4 color;       // rgb, alpha
  vec4 params;      // type, rotation, seed, age 0..1
};

struct Camera {
  vec3 pos{0, 10, 50}, target{0, 10, 0};
  float roll = 0;
  float fov = 40;       // vertical, degrees
  float focus = 50;     // metres
  float aperture = 0;   // 0 = everything sharp
};

struct Flare {
  vec3 pos;
  float intensity = 0;
  vec3 color{1, 0.6f, 0.25f};
  float size = 1;
};

struct Env {
  float time = 0;
  // sky and moons
  vec3 moonDir = normalize(vec3(-0.28f, 0.42f, -0.86f));
  vec3 moonColor{0.13f, 0.25f, 0.40f};
  vec3 moon2Dir = normalize(vec3(0.55f, 0.5f, 0.66f));
  vec3 moon2Color{0.046f, 0.100f, 0.128f};
  vec3 skyZenith{0.0012f, 0.0032f, 0.0095f};
  vec3 skyHorizon{0.0045f, 0.0180f, 0.0235f};
  vec3 ambSky{0.018f, 0.042f, 0.062f};
  vec3 ambGround{0.0025f, 0.0070f, 0.0060f};
  float aurora = 1.0f;
  float clouds = 1.0f;
  float stars = 1.0f;
  float lightning = 0;                       // flash intensity
  vec3 lightningDir = normalize(vec3(0.6f, 0.25f, -0.75f));
  float moon2On = 1.0f;
  float goldSky = 0;                         // the sky itself catching the Phoenix's light
  // fog
  float fogDensity = 0.0055f;
  float fogFalloff = 0.085f;
  float fogBase = 0;
  float fogAniso = 0.45f;
  vec3 fogColor{0.0070f, 0.0235f, 0.0320f};
  // water / world state
  bool water = true;
  float waterLevel = 0;
  float calm = 0;           // 1 = mirror still
  bool underwater = false;
  float ash = 0;            // scorched world
  float boil = 0;
  vec3 boilPos;
  float underLight = 0;     // glow from beneath the water surface
  vec3 underLightPos;
  // the thing under the water in the first shot
  vec4 deep{0, 0, 0, 0};    // x, z, heading, strength
  // phoenix light
  bool phoenixOn = false;
  vec3 phoenixPos;
  vec3 phoenixColor{0, 0, 0};
  float phoenixRadius = 150;
  float phoenixSoft = 6;
  std::vector<Light> lights;
  std::vector<vec4> gusts;   // xyz, radius  (fog pushed away)
  std::vector<float> gustAmt;
  std::vector<vec4> shocks;  // x, z, radius, amplitude (rings on water)
  // melting statue
  vec4 melt{0, 0, 0, 1};     // world centre, radius
  // supernova
  vec3 novaPos;
  float novaRadius = 0;
  float novaPower = 0;
  // camera / grade
  float exposure = 1.25f;
  float saturation = 1.08f;
  float contrast = 1.04f;
  vec3 lift{0.000f, 0.002f, 0.004f};
  vec3 gain{1, 1, 1};
  float bloom = 1.0f;
  float flash = 0;           // additive white
  float fade = 0;            // to black
  float white = 0;           // to white
  float impact = 0;          // impact frame
  vec2 impactCenter{0.5f, 0.5f};
  float chroma = 0.0006f;
  float vignette = 0.32f;
  float zoomBlur = 0;
  float motionBlur = 1.0f;
  float grain = 1.0f;
  std::vector<Flare> flares;
  // ripple wipe used to close the loop: centre uv, radius, enabled
  float gridCenterX = 0, gridCenterZ = 0;
};
