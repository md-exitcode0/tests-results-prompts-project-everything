#include "common.glsl"
#include "waterfn.glsl"
layout(location = 0) in vec3 aP;   // polar grid: x,z unit offsets scaled by radius
out vec3 vW;
void main() {
  vec2 xz = camPos.xz + aP.xz;
  float h = waterHeight(xz);
  float fade = 1.0 - smoothstep(250.0, 600.0, length(aP.xz));
  vW = vec3(xz.x, mix(ambGround.w, h, fade), xz.y);
  gl_Position = uViewProj * vec4(vW, 1.0);
}
