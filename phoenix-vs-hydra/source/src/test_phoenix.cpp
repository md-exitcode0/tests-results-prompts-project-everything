#include "world.h"
#include "phoenix.h"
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
  static Phoenix ph;
  ph.build();
  FX fx;
  fx.ren = &r;
  struct V { const char* name; vec3 off; vec3 tgtOff; float fov; float vel; float phase; float fire; float beak; };
  std::vector<V> views = {
      {"front", {3, -3, 36}, {0, 0, 0}, 46, 6, 0.9f, 0, 0},
      {"quarter", {30, 12, 24}, {0, -1, -4}, 46, 16, 2.4f, 0, 0},
      {"top", {6, 42, -6}, {0, 0, -6}, 48, 16, 3.9f, 0, 0},
      {"below", {-8, -24, 18}, {0, 0, -3}, 50, 10, 1.6f, 0, 0},
      {"head", {4.6f, 2.8f, 9.5f}, {0, 2.2f, 4.4f}, 30, 6, 0.3f, 0, 0.85f},
      {"side", {40, 2, -4}, {0, 0, -7}, 46, 18, 5.2f, 1, 0},
  };
  std::string dir = argv[1];
  for (auto& v : views) {
    if (argc > 2 && std::string(argv[2]).find(v.name) == std::string::npos) continue;
    w.reset(0);
    fx.clear();
    vec3 start(-10, 24, 0);
    r.resetWater({start.x, start.z});
    PhoenixPose p;
    p.pos = start - vec3(0, 0, v.vel * 3.0f);
    p.fwd = {0, 0, 1};
    p.beak = v.beak;
    p.fire = v.fire;
    ph.reset(p);
    float t = 0;
    Env e;
    int N = 180;
    for (int i = 0; i < N; i++) {
      t += 1.0f / 60;
      p.pos = start - vec3(0, 0, v.vel * (N - 1 - i) / 60.0f);
      if (i == N - 1) ph.phase = v.phase - TAU * p.flapRate / 60;
      if (v.fire > 0 && i == N - 90) r.fluid.reset(p.pos, 44);
      if (v.fire > 0 && i >= N - 90) r.fluid.moveTo(p.pos + vec3(0, 0, -10));
      fx.update(1.0f / 60, t);
      ph.update(1.0f / 60, t, p, fx);
      w.update(1.0f / 60, t, fx, e, p.pos);
      r.stepWater();
      if (v.fire > 0 && i >= N - 90) r.fluid.step(1.0f / 60, t);
    }
    r.fluid.active = v.fire > 0;
    Scene s;
    std::vector<PInst> parts;
    Camera c;
    c.pos = start + v.off;
    c.target = start + v.tgtOff;
    c.fov = v.fov;
    e = Env();
    e.time = t;
    w.draw(s, e, parts, t, c, fx);
    ph.draw(s, parts, e, t, c);
    fx.draw(s, parts, e);
    r.render(s, parts, e, c, c);
    glCheck(v.name);
    save(r, dir + "/ph_" + v.name + ".ppm");
    printf("%s done, %zu inst %zu parts\n", v.name, s.inst.size(), parts.size());
    fflush(stdout);
  }
}
