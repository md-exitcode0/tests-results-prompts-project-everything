#include "gl.h"
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <fstream>
#include <sstream>

#define GL_DEF(T, N) T N;
GL_FUNCS(GL_DEF)
#undef GL_DEF

std::string gShaderDir = "shaders";

static void die(const char* msg) {
  fprintf(stderr, "fatal: %s (egl 0x%x)\n", msg, eglGetError());
  exit(1);
}

void glInit() {
  auto queryDevices = (PFNEGLQUERYDEVICESEXTPROC)eglGetProcAddress("eglQueryDevicesEXT");
  auto platformDisplay = (PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
  EGLDeviceEXT dev[8];
  EGLint n = 0;
  if (!queryDevices || !queryDevices(8, dev, &n) || n == 0) die("no EGL devices");
  EGLContext ctx = EGL_NO_CONTEXT;
  EGLDisplay dpy = EGL_NO_DISPLAY;
  for (int i = 0; i < n && ctx == EGL_NO_CONTEXT; i++) {
    dpy = platformDisplay(EGL_PLATFORM_DEVICE_EXT, dev[i], 0);
    EGLint a, b;
    if (!eglInitialize(dpy, &a, &b)) continue;
    eglBindAPI(EGL_OPENGL_API);
    EGLint cfgA[] = {EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_NONE};
    EGLConfig cfg;
    EGLint nc = 0;
    eglChooseConfig(dpy, cfgA, &cfg, 1, &nc);
    EGLint ca[] = {EGL_CONTEXT_MAJOR_VERSION, 4, EGL_CONTEXT_MINOR_VERSION, 6,
                   EGL_CONTEXT_OPENGL_PROFILE_MASK, EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT, EGL_NONE};
    ctx = eglCreateContext(dpy, nc ? cfg : (EGLConfig)0, EGL_NO_CONTEXT, ca);
  }
  if (ctx == EGL_NO_CONTEXT) die("no GL 4.6 context");
  if (!eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx)) die("makeCurrent");
#define GL_LOAD(T, N)                                   \
  N = (T)eglGetProcAddress(#N);                         \
  if (!N) { fprintf(stderr, "missing %s\n", #N); exit(1); }
  GL_FUNCS(GL_LOAD)
#undef GL_LOAD
  fprintf(stderr, "GL: %s | %s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION));
  glPixelStorei(GL_PACK_ALIGNMENT, 1);
  glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
  glEnable(GL_TEXTURE_CUBE_MAP_SEAMLESS);
}

void glCheck(const char* where) {
  GLenum e = glGetError();
  if (e) fprintf(stderr, "GL error 0x%x at %s\n", e, where);
}

GLint Program::u(const char* n) {
  auto it = loc.find(n);
  if (it != loc.end()) return it->second;
  GLint l = glGetUniformLocation(id, n);
  loc[n] = l;
  return l;
}

static std::string readFile(const std::string& path) {
  std::ifstream f(path);
  if (!f) { fprintf(stderr, "cannot open shader %s\n", path.c_str()); exit(1); }
  std::stringstream ss;
  ss << f.rdbuf();
  return ss.str();
}

static std::string preprocess(const std::string& file, int depth = 0) {
  std::string src = readFile(gShaderDir + "/" + file), out;
  std::istringstream in(src);
  std::string line;
  while (std::getline(in, line)) {
    size_t p = line.find("#include \"");
    if (p != std::string::npos && depth < 8) {
      size_t q = line.find('"', p + 10);
      out += preprocess(line.substr(p + 10, q - p - 10), depth + 1);
    } else {
      out += line + "\n";
    }
  }
  return out;
}

static GLuint compile(GLenum type, const std::string& file, const std::string& defines) {
  std::string src = "#version 460 core\n" + defines + preprocess(file);
  const char* s = src.c_str();
  GLuint sh = glCreateShader(type);
  glShaderSource(sh, 1, &s, nullptr);
  glCompileShader(sh);
  GLint ok = 0;
  glGetShaderiv(sh, GL_COMPILE_STATUS, &ok);
  if (!ok) {
    char log[8192];
    glGetShaderInfoLog(sh, sizeof log, nullptr, log);
    fprintf(stderr, "shader %s:\n%s\n", file.c_str(), log);
    // print numbered source around the first error for quick fixing
    int errLine = 0;
    const char* par = strchr(log, '(');
    if (par) errLine = atoi(par + 1);
    std::istringstream in(src);
    std::string line;
    int ln = 0;
    while (std::getline(in, line)) {
      ln++;
      if (std::abs(ln - errLine) <= 3) fprintf(stderr, "%4d| %s\n", ln, line.c_str());
    }
    exit(1);
  }
  return sh;
}

static Program link(std::vector<GLuint> shaders, const std::string& name) {
  Program p;
  p.name = name;
  p.id = glCreateProgram();
  for (GLuint s : shaders) glAttachShader(p.id, s);
  glLinkProgram(p.id);
  GLint ok = 0;
  glGetProgramiv(p.id, GL_LINK_STATUS, &ok);
  if (!ok) {
    char log[8192];
    glGetProgramInfoLog(p.id, sizeof log, nullptr, log);
    fprintf(stderr, "link %s:\n%s\n", name.c_str(), log);
    exit(1);
  }
  for (GLuint s : shaders) glDeleteShader(s);
  return p;
}

Program loadProgram(const std::string& vert, const std::string& frag, const std::string& defines) {
  std::vector<GLuint> s = {compile(GL_VERTEX_SHADER, vert, defines)};
  if (!frag.empty()) s.push_back(compile(GL_FRAGMENT_SHADER, frag, defines));
  return link(s, vert + "+" + frag);
}
Program loadCompute(const std::string& comp, const std::string& defines) {
  return link({compile(GL_COMPUTE_SHADER, comp, defines)}, comp);
}

static void texParams(GLuint id, bool linear, int levels) {
  glTextureParameteri(id, GL_TEXTURE_MIN_FILTER, linear ? (levels > 1 ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR) : GL_NEAREST);
  glTextureParameteri(id, GL_TEXTURE_MAG_FILTER, linear ? GL_LINEAR : GL_NEAREST);
  glTextureParameteri(id, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
  glTextureParameteri(id, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
  glTextureParameteri(id, GL_TEXTURE_WRAP_R, GL_CLAMP_TO_EDGE);
}
Tex tex2D(int w, int h, GLenum fmt, bool linear, int levels) {
  Tex t{0, w, h, 1, fmt};
  glCreateTextures(GL_TEXTURE_2D, 1, &t.id);
  glTextureStorage2D(t.id, levels, fmt, w, h);
  texParams(t.id, linear, levels);
  return t;
}
Tex tex3D(int w, int h, int d, GLenum fmt, bool linear) {
  Tex t{0, w, h, d, fmt};
  glCreateTextures(GL_TEXTURE_3D, 1, &t.id);
  glTextureStorage3D(t.id, 1, fmt, w, h, d);
  texParams(t.id, linear, 1);
  return t;
}
Tex texCube(int size, GLenum fmt) {
  Tex t{0, size, size, 6, fmt};
  glCreateTextures(GL_TEXTURE_CUBE_MAP, 1, &t.id);
  glTextureStorage2D(t.id, 1, fmt, size, size);
  texParams(t.id, true, 1);
  return t;
}
Tex tex2DArray(int w, int h, int layers, GLenum fmt) {
  Tex t{0, w, h, layers, fmt};
  glCreateTextures(GL_TEXTURE_2D_ARRAY, 1, &t.id);
  glTextureStorage3D(t.id, 1, fmt, w, h, layers);
  texParams(t.id, true, 1);
  return t;
}

GLuint makeFBO(const std::vector<Tex>& color, const Tex* depth) {
  GLuint f;
  glCreateFramebuffers(1, &f);
  std::vector<GLenum> bufs;
  for (size_t i = 0; i < color.size(); i++) {
    glNamedFramebufferTexture(f, GL_COLOR_ATTACHMENT0 + GLenum(i), color[i].id, 0);
    bufs.push_back(GL_COLOR_ATTACHMENT0 + GLenum(i));
  }
  if (depth) glNamedFramebufferTexture(f, GL_DEPTH_ATTACHMENT, depth->id, 0);
  if (bufs.empty()) {
    glNamedFramebufferDrawBuffer(f, GL_NONE);
    glNamedFramebufferReadBuffer(f, GL_NONE);
  } else {
    glNamedFramebufferDrawBuffers(f, GLsizei(bufs.size()), bufs.data());
  }
  GLenum st = glCheckNamedFramebufferStatus(f, GL_FRAMEBUFFER);
  if (st != GL_FRAMEBUFFER_COMPLETE) fprintf(stderr, "incomplete fbo 0x%x\n", st);
  return f;
}

void Buffer::upload(const void* data, size_t bytes) {
  if (!id) glCreateBuffers(1, &id);
  if (bytes > cap || bytes < cap / 4) {
    cap = std::max<size_t>(bytes + bytes / 4, 256);
    glNamedBufferData(id, cap, nullptr, GL_DYNAMIC_DRAW);
  }
  if (bytes) glNamedBufferSubData(id, 0, bytes, data);
}
