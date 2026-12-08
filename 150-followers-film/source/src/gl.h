// Headless OpenGL 4.6 through EGL, with the entry points loaded by hand (no GLEW/GLAD).
#pragma once
#include <GL/glcorearb.h>
#include <map>
#include "core.h"

#define GL_FUNCS(X)                                                        \
  X(PFNGLCREATESHADERPROC, glCreateShader)                                 \
  X(PFNGLSHADERSOURCEPROC, glShaderSource)                                 \
  X(PFNGLCOMPILESHADERPROC, glCompileShader)                               \
  X(PFNGLGETSHADERIVPROC, glGetShaderiv)                                   \
  X(PFNGLGETSHADERINFOLOGPROC, glGetShaderInfoLog)                         \
  X(PFNGLCREATEPROGRAMPROC, glCreateProgram)                               \
  X(PFNGLATTACHSHADERPROC, glAttachShader)                                 \
  X(PFNGLLINKPROGRAMPROC, glLinkProgram)                                   \
  X(PFNGLGETPROGRAMIVPROC, glGetProgramiv)                                 \
  X(PFNGLGETPROGRAMINFOLOGPROC, glGetProgramInfoLog)                       \
  X(PFNGLUSEPROGRAMPROC, glUseProgram)                                     \
  X(PFNGLDELETESHADERPROC, glDeleteShader)                                 \
  X(PFNGLGETUNIFORMLOCATIONPROC, glGetUniformLocation)                     \
  X(PFNGLUNIFORM1IPROC, glUniform1i)                                       \
  X(PFNGLUNIFORM1FPROC, glUniform1f)                                       \
  X(PFNGLUNIFORM2FPROC, glUniform2f)                                       \
  X(PFNGLUNIFORM3FPROC, glUniform3f)                                       \
  X(PFNGLUNIFORM4FPROC, glUniform4f)                                       \
  X(PFNGLUNIFORM3IPROC, glUniform3i)                                       \
  X(PFNGLUNIFORM4FVPROC, glUniform4fv)                                     \
  X(PFNGLUNIFORMMATRIX4FVPROC, glUniformMatrix4fv)                         \
  X(PFNGLCREATEBUFFERSPROC, glCreateBuffers)                               \
  X(PFNGLNAMEDBUFFERDATAPROC, glNamedBufferData)                           \
  X(PFNGLNAMEDBUFFERSUBDATAPROC, glNamedBufferSubData)                     \
  X(PFNGLGETNAMEDBUFFERSUBDATAPROC, glGetNamedBufferSubData)               \
  X(PFNGLBINDBUFFERPROC, glBindBuffer)                                     \
  X(PFNGLBINDBUFFERBASEPROC, glBindBufferBase)                             \
  X(PFNGLDELETEBUFFERSPROC, glDeleteBuffers)                               \
  X(PFNGLCREATEVERTEXARRAYSPROC, glCreateVertexArrays)                     \
  X(PFNGLBINDVERTEXARRAYPROC, glBindVertexArray)                           \
  X(PFNGLVERTEXARRAYVERTEXBUFFERPROC, glVertexArrayVertexBuffer)           \
  X(PFNGLVERTEXARRAYELEMENTBUFFERPROC, glVertexArrayElementBuffer)         \
  X(PFNGLENABLEVERTEXARRAYATTRIBPROC, glEnableVertexArrayAttrib)           \
  X(PFNGLVERTEXARRAYATTRIBFORMATPROC, glVertexArrayAttribFormat)           \
  X(PFNGLVERTEXARRAYATTRIBBINDINGPROC, glVertexArrayAttribBinding)         \
  X(PFNGLDELETEVERTEXARRAYSPROC, glDeleteVertexArrays)                     \
  X(PFNGLCREATETEXTURESPROC, glCreateTextures)                             \
  X(PFNGLTEXTURESTORAGE2DPROC, glTextureStorage2D)                         \
  X(PFNGLTEXTURESTORAGE3DPROC, glTextureStorage3D)                         \
  X(PFNGLTEXTURESUBIMAGE2DPROC, glTextureSubImage2D)                       \
  X(PFNGLTEXTURESUBIMAGE3DPROC, glTextureSubImage3D)                       \
  X(PFNGLTEXTUREPARAMETERIPROC, glTextureParameteri)                       \
  X(PFNGLTEXTUREPARAMETERFVPROC, glTextureParameterfv)                     \
  X(PFNGLBINDTEXTUREUNITPROC, glBindTextureUnit)                           \
  X(PFNGLGENERATETEXTUREMIPMAPPROC, glGenerateTextureMipmap)               \
  X(PFNGLTEXTUREPARAMETERFPROC, glTextureParameterf)                       \
  X(PFNGLDELETETEXTURESPROC, glDeleteTextures)                             \
  X(PFNGLBINDIMAGETEXTUREPROC, glBindImageTexture)                         \
  X(PFNGLCLEARTEXIMAGEPROC, glClearTexImage)                               \
  X(PFNGLCREATEFRAMEBUFFERSPROC, glCreateFramebuffers)                     \
  X(PFNGLNAMEDFRAMEBUFFERTEXTUREPROC, glNamedFramebufferTexture)           \
  X(PFNGLNAMEDFRAMEBUFFERTEXTURELAYERPROC, glNamedFramebufferTextureLayer) \
  X(PFNGLNAMEDFRAMEBUFFERDRAWBUFFERSPROC, glNamedFramebufferDrawBuffers)   \
  X(PFNGLNAMEDFRAMEBUFFERDRAWBUFFERPROC, glNamedFramebufferDrawBuffer)     \
  X(PFNGLNAMEDFRAMEBUFFERREADBUFFERPROC, glNamedFramebufferReadBuffer)     \
  X(PFNGLCHECKNAMEDFRAMEBUFFERSTATUSPROC, glCheckNamedFramebufferStatus)   \
  X(PFNGLBINDFRAMEBUFFERPROC, glBindFramebuffer)                           \
  X(PFNGLCLEARNAMEDFRAMEBUFFERFVPROC, glClearNamedFramebufferfv)           \
  X(PFNGLBLITNAMEDFRAMEBUFFERPROC, glBlitNamedFramebuffer)                 \
  X(PFNGLDRAWELEMENTSINSTANCEDPROC, glDrawElementsInstanced)               \
  X(PFNGLDRAWARRAYSINSTANCEDPROC, glDrawArraysInstanced)                   \
  X(PFNGLDRAWARRAYSPROC, glDrawArrays)                                     \
  X(PFNGLDISPATCHCOMPUTEPROC, glDispatchCompute)                           \
  X(PFNGLMEMORYBARRIERPROC, glMemoryBarrier)                               \
  X(PFNGLVIEWPORTPROC, glViewport)                                         \
  X(PFNGLENABLEPROC, glEnable)                                             \
  X(PFNGLDISABLEPROC, glDisable)                                           \
  X(PFNGLDEPTHFUNCPROC, glDepthFunc)                                       \
  X(PFNGLDEPTHMASKPROC, glDepthMask)                                       \
  X(PFNGLBLENDFUNCPROC, glBlendFunc)                                       \
  X(PFNGLBLENDFUNCSEPARATEPROC, glBlendFuncSeparate)                       \
  X(PFNGLCULLFACEPROC, glCullFace)                                         \
  X(PFNGLFRONTFACEPROC, glFrontFace)                                       \
  X(PFNGLPOLYGONOFFSETPROC, glPolygonOffset)                               \
  X(PFNGLREADPIXELSPROC, glReadPixels)                                     \
  X(PFNGLPIXELSTOREIPROC, glPixelStorei)                                   \
  X(PFNGLFINISHPROC, glFinish)                                             \
  X(PFNGLGETERRORPROC, glGetError)                                         \
  X(PFNGLGETSTRINGPROC, glGetString)

#define GL_DECL(T, N) extern T N;
GL_FUNCS(GL_DECL)
#undef GL_DECL

void glInit();
void glCheck(const char* where);

struct Program {
  GLuint id = 0;
  std::string name;
  std::map<std::string, GLint> loc;
  GLint u(const char* n);
  void use() const { glUseProgram(id); }
  void set(const char* n, int v) { glUniform1i(u(n), v); }
  void set(const char* n, float v) { glUniform1f(u(n), v); }
  void set(const char* n, vec2 v) { glUniform2f(u(n), v.x, v.y); }
  void set(const char* n, vec3 v) { glUniform3f(u(n), v.x, v.y, v.z); }
  void set(const char* n, vec4 v) { glUniform4f(u(n), v.x, v.y, v.z, v.w); }
  void set(const char* n, const mat4& m) { glUniformMatrix4fv(u(n), 1, GL_FALSE, m.m); }
  void setv4(const char* n, const vec4* v, int count) { if (count) glUniform4fv(u(n), count, &v[0].x); }
};

extern std::string gShaderDir;
// Loads "<name>.vert/.frag" (or ".comp") from gShaderDir, resolving #include "file".
Program loadProgram(const std::string& vert, const std::string& frag, const std::string& defines = "");
Program loadCompute(const std::string& comp, const std::string& defines = "");

struct Tex {
  GLuint id = 0;
  int w = 0, h = 0, d = 0;
  GLenum fmt = 0;
  void bind(int unit) const { glBindTextureUnit(unit, id); }
};
Tex tex2D(int w, int h, GLenum fmt, bool linear = true, int levels = 1);
Tex tex3D(int w, int h, int d, GLenum fmt, bool linear = true);
Tex texCube(int size, GLenum fmt);
Tex tex2DArray(int w, int h, int layers, GLenum fmt);
GLuint makeFBO(const std::vector<Tex>& color, const Tex* depth);

struct Buffer {
  GLuint id = 0;
  size_t cap = 0;
  void upload(const void* data, size_t bytes);
  void bindSSBO(int idx) const { glBindBufferBase(GL_SHADER_STORAGE_BUFFER, idx, id); }
};
