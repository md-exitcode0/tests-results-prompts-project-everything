struct Sprite { vec4 xyzr; vec4 rgbs; };
layout(std430, binding = 0) readonly buffer Sprites { Sprite s[]; };
out vec2 vP;
flat out vec3 vCol;
flat out int vShape;
void main() {
  const vec2 q[6] = vec2[6](vec2(-1, -1), vec2(1, -1), vec2(1, 1), vec2(-1, -1), vec2(1, 1), vec2(-1, 1));
  Sprite S = s[gl_InstanceID];
  vec2 c = q[gl_VertexID];
  float r = S.xyzr.w * (S.rgbs.w > 1.5 ? 2.2 : 1.0);
  vec2 px = S.xyzr.xy + c * r;
  float z = S.xyzr.z < 0.0 ? -1.0 : S.xyzr.z * 2.0 - 1.0;
  gl_Position = vec4(px.x / 960.0 - 1.0, 1.0 - px.y / 540.0, z, 1.0);
  vP = c;
  vCol = S.rgbs.rgb;
  vShape = int(S.rgbs.w + 0.5);
}
