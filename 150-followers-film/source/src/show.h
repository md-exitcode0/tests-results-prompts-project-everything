// The direction: everything on screen at time t, as plain data for the renderer.
#pragma once
#include <map>
#include <set>
#include "core.h"
#include "timeline.h"
#include "world.h"

struct Cam {
  vec3 pos, tgt;
  float fov = 40;
};
struct Light {  // std430. dirCos.w <= -1: shines every way
  vec4 posR, color, dirCos;
};
struct Sprite {  // std430: soft additive dot in 1920x1080 screen space (y down)
  vec4 xyzr;     // x, y, window depth (<0: no depth test), radius px
  vec4 rgbs;     // colour, shape (0 gaussian, 1 core+halo, 2 star)
};
struct RibbonVert {  // std430: one corner of an aurora ribbon, screen space
  vec4 xysu;         // x, y, across -1..1, along
  vec4 rgbk;         // colour, strand seed
};
enum OverKind { OV_DISC, OV_TEXT, OV_SHADE, OV_PILL, OV_LINE, OV_PUFF };
struct Over {  // drawn after tone mapping, so faces and handles keep true colour
  int kind = OV_DISC, tex = 0;
  float x = 0, y = 0;
  float a = 0, b = 0;  // disc: radius, ring px.  text: font px.  shade/pill: half w, half h.  line: end point
  float alpha = 1;
  vec3 ring{1, 1, 1};
  float bright = 1;    // disc: picture brightness.  line: width px
  float gold = 0;      // disc: second ring.  pill: border strength
  float lantern = 0;   // disc: lantern metalwork and glass
  float outline = 1;   // text: dark outline strength (0 on a plate)
  float glow = 0, fire = 0, soft = 0;
  // a thing standing in the world: hidden by what is nearer, blurred, hazed, behind the flames
  float z = 0, blur = 0, haze = 0, behind = 0;
  int vip = 0;  // rank, for the readability check
};
struct Frame {
  float time = 0;
  Cam cam;
  mat4 view, proj, vp, ivp;
  float aurora = 0;
  vec2 digitsAt;
  float digitsH = 100, write = 0, digitsA = 0, boom = 0;
  float fire = 1, fireScale = 1;
  float exposure = 1;
  float blur = 0, dim = 0;
  float focus = 60, dof = 0;
  vec2 motion{0, 0};
  std::vector<Light> lights;
  std::vector<Sprite> sprites;
  std::vector<RibbonVert> ribbons;
  std::vector<Over> over;
  std::vector<Inst> climbers, sitters, staffs;
  std::vector<vec4> shadowers;
  vec4 flame{0, 0, 1, 1};  // the campfire on screen: centre, half size
};

struct TextInfo {
  int index;
  float w, h, pad, base, adv;  // at 128 px
};
struct HeroSlot {
  float x, y, d, font;  // slot 0 is Mikael
};
// the final frame's two rings, shared with prep.py
constexpr float HERO_CX = 960, HERO_CY = 526, RING1_A = 556, RING1_B = 240, RING2_A = 840, RING2_B = 422;

// The strokes of "150", in units of the digit height, y up.
std::vector<std::vector<vec2>> digitStrokes();

struct Show {
  const World* world = nullptr;
  std::map<std::string, TextInfo> text;
  HeroSlot hero[NVIP + 1];
  std::vector<vec3> crowdSlots;  // x, y, diameter in the final frame
  std::set<int> soft;            // ranks whose picture only exists very small
  int crowdFaces = 0;

  void init(const World& w, const std::string& assetDir);
  Frame frame(float t) const;
  std::vector<float> lampTimes() const {  // when each headlamp switches on, for the soundtrack
    std::vector<float> v;
    for (const Climber& c : climbers) v.push_back(c.litAt);
    return v;
  }

 private:
  // names of the inner circle shown beside the featured one: decided per frame, then steadied over time
  static constexpr int SEATS = INNER + 1;
  std::vector<float> neighbourA;                 // [frame * SEATS + rank]
  mutable std::vector<char>* wishes = nullptr;   // set only while settleNames() looks through the film
  void settleNames();

  struct Climber {
    float s0, lateral, speed, litAt, phase, yaw;
    int vip, face;
    vec3 pin;  // VIPs stand still beside their lantern
  };
  struct Lantern {  // a glass on a staff planted in the snow
    vec3 foot, orb;
    float D = 3, w0 = 15, font = 54;
    int group = 0, slot = 0;
  };
  struct DigitPoint {
    vec2 p, n;
    float ug, endDist, s, len, tail;  // global order, distance to an end, arc length, stroke length, 0..1 into a curl
    bool closed;
  };
  std::vector<Climber> climbers;
  Lantern trail[NVIP + 1];  // ranks 7.. on the way up
  Cam stationCam[NGROUPS][2];
  std::vector<std::vector<DigitPoint>> strokePts;

  Lantern plant(const Cam& c, float x, float y, float w, float D, std::vector<vec3>& feet) const;
  vec3 seatGround(int k) const;
  vec3 climberPos(const Climber& c, float t) const;
  Cam creep(int g, float t) const;
  Cam move(int g, float t) const;
  Cam camera(float t) const;
  vec2 digitPoint(float ug) const;
};
