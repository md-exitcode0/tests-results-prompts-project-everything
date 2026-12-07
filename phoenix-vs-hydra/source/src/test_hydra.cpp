#include "world.h"
#include "phoenix.h"
#include "hydra.h"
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
  static Hydra hy;
  hy.build(&w.as);
  FX fx;
  fx.ren = &r;
  struct V { const char* name; vec3 p, t; float fov; vec3 ph; float sever; int kind; };
  std::vector<V> views = {
      {"wide", {-8, 14, 58}, {0, 18, -18}, 48, {22, 34, 14}, -1, -1},
      {"low", {-14, 3, 26}, {0, 26, -18}, 55, {26, 30, 8}, -1, -1},
      {"side", {58, 22, 6}, {0, 14, -30}, 48, {20, 36, 4}, -1, -1},
      {"back", {-40, 30, -78}, {0, 8, -34}, 45, {18, 30, 6}, -1, -1},
      {"crowned", {9, 33, 10}, {0, 36, -12}, 40, {20, 38, 20}, -1, 0},
      {"stump", {-30, 33, 24}, {-15, 27, -8}, 40, {-34, 40, 20}, 3.0f, 1},
      {"grow", {-30, 33, 24}, {-15, 33, -4}, 40, {-34, 44, 20}, 1.4f, 1},
  };
  // close-up of each head
  for (int k = 0; k < 7; k++) {
    static const char* nm[7] = {"h0", "h1", "h2", "h3", "h4", "h5", "h6"};
    views.push_back({nm[k], {0, 0, 0}, {0, 0, 0}, 34, {0, 0, 0}, -1, k});
  }
  std::string dir = argv[1];
  for (auto& v : views) {
    if (argc > 2 && std::string(argv[2]).find(v.name) == std::string::npos) continue;
    w.reset(0);
    fx.clear();
    hy.reset();
    bool closeup = v.name[0] == 'h' && v.name[1] >= '0';
    r.resetWater({0, -20});
    PhoenixPose p;
    p.pos = v.ph;
    vec3 aimAt = v.ph;
    float t = 0;
    int N = 180;
    if (v.sever > 0) N = 60 + int((v.sever == 3.0f ? 1.0f : 2.4f) * 60);
    vec3 camP = v.p, camT = v.t;
    if (closeup) {
      Head& h = hy.heads[v.kind];
      aimAt = h.home + vec3(v.kind == 3 ? -20.f : 14.f, 2, 24);
      p.pos = h.home + vec3(8, 10, 20);
    }
    p.fwd = normalize(vec3(0, 36, -20) - p.pos);
    ph.reset(p);
    Env e;
    for (int i = 0; i < N; i++) {
      t += 1.0f / 60;
      if (i == 60 && v.sever > 0) {
        hy.sever(1, 0.62f, {-16, 4, 6}, t, fx);
        if (v.sever != 3.0f) hy.regrow(1, 2, t + 0.3f, 8, fx);
      }
      if (v.sever == 3.0f && i == 80) {}
      if (v.kind == 0 && !closeup) hy.roar(0, t, 1, 1, fx);
      if (closeup && i == N - 40) hy.roar(v.kind, t, 2.0f, 1, fx);
      fx.update(1.0f / 60, t);
      ph.update(1.0f / 60, t, p, fx);
      hy.update(1.0f / 60, t, fx, closeup ? aimAt : p.pos);
      w.update(1.0f / 60, t, fx, e, p.pos);
      r.stepWater();
    }
    if (closeup) {
      Head& h = hy.heads[v.kind];
      mat4 m = hy.headMatrix(h);
      camT = xform(m, {0, 0.2f, 2.6f});
      camP = xform(m, {v.kind == 3 ? -9.5f : 9.5f, 2.2f, 11.0f});
      p.pos = xform(m, {v.kind == 3 ? -16.f : 16.f, 9, 16});
      ph.reset(p);
    }
    Scene s;
    std::vector<PInst> parts;
    Camera c;
    c.pos = camP;
    c.target = camT;
    c.fov = v.fov;
    e = Env();
    e.time = t;
    w.draw(s, e, parts, t, c, fx);
    hy.draw(s, parts, e, t, c);
    ph.draw(s, parts, e, t, c);
    if (closeup) e.flares.clear();
    fx.draw(s, parts, e);
    r.render(s, parts, e, c, c);
    glCheck(v.name);
    save(r, dir + "/hy_" + v.name + ".ppm");
    printf("%s done, %zu inst %zu parts\n", v.name, s.inst.size(), parts.size());
    fflush(stdout);
  }
}
