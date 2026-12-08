struct V { vec4 xysu; vec4 rgbk; };
layout(std430, binding = 0) readonly buffer Ribbons { V v[]; };
uniform float uDepthNdc;
out vec2 vSU;
out vec4 vC;
void main() {
  V a = v[gl_VertexID];
  vSU = a.xysu.zw;
  vC = a.rgbk;
  gl_Position = vec4(a.xysu.x / 960.0 - 1.0, 1.0 - a.xysu.y / 540.0, uDepthNdc, 1.0);
}
