// still-frame check of the city
#include "world.h"
static void save(Renderer& r, const std::string& path) {
  std::vector<uint8_t> px;
  r.readPixels(px);
  FILE* f = fopen(path.c_str(), "wb");
  fprintf(f, "P6\n%d %d\n255\n", 1920, 1080);
  for (int y = 1079; y >= 0; y--) fwrite(&px[y * 1920 * 3], 1, 1920 * 3, f);
  fclose(f);
}
int main(int argc, char** argv) {
  glInit();
  gShaderDir = "shaders";
  Renderer r;
  r.init({1920, 1080, 1.0f});
  static World w;
  w.init();
  FX fx;
  fx.ren = &r;
  struct V { const char* name; vec3 p, t; float fov; int ash; bool ph; };
  std::vector<V> views = {
      {"open", {0, 2.6f, 72}, {-2.2f, 0.0f, 65.5f}, 36, 0, false},
      {"crane", {10, 26, 96}, {-16, 22, -60}, 46, 0, false},
      {"corridor", {40, 12, 32}, {110, 11, 14}, 55, 0, true},
      {"temple", {-18, 16, -40}, {-84, 26, -118}, 48, 0, false},
      {"face", {-30, 22, -4}, {-68, 28, -30}, 40, 0, true},
      {"sword", {20, 12, -40}, {70, 50, -165}, 50, 0, false},
      {"burnt", {-4, 9, 78}, {-14, 6, 20}, 42, 1, false},
      {"pelican", {-38, 20, -142}, {-41, 18.5f, -161}, 30, 0, false},
      {"king", {8, 8, -60}, {64, 40, -158}, 44, 0, false},
  };
  std::string dir = argv[1];
  for (auto& v : views) {
    if (argc > 2 && std::string(argv[2]).find(v.name) == std::string::npos) continue;
    w.reset(0);
    fx.clear();
    r.resetWater({v.t.x, v.t.z});
    Env e;
    e.ash = v.ash;
    if (std::string(v.name) == "open") e.calm = 1;
    if (v.ph) {
      e.phoenixOn = true;
      e.phoenixPos = lerp(v.p, v.t, 0.45f) + vec3(0, 6, 0);
      e.phoenixColor = vec3(1.0f, 0.46f, 0.12f) * 7.f;
      e.flares.push_back({e.phoenixPos, 1.0f});
    }
    if (v.ash) { e.aurora = 0.25f; e.fogDensity = 0.004f; }
    w.burstBats(0, 220, fx);
    w.startDeer(0.5f);
    float t = 0;
    for (int i = 0; i < 150; i++) {
      t += 1.0f / 60;
      fx.update(1.0f / 60, t);
      w.update(1.0f / 60, t, fx, e, e.phoenixPos);
      r.stepWater();
    }
    Scene s;
    std::vector<PInst> parts;
    Camera c;
    c.pos = v.p;
    c.target = v.t;
    c.fov = v.fov;
    e.time = t;
    w.draw(s, e, parts, t, c, fx);
    fx.draw(s, parts, e);
    r.render(s, parts, e, c, c);
    glCheck(v.name);
    save(r, dir + "/" + v.name + ".ppm");
    printf("%s done, %zu inst %zu parts %zu lights\n", v.name, s.inst.size(), parts.size(), e.lights.size());
    fflush(stdout);
  }
}
