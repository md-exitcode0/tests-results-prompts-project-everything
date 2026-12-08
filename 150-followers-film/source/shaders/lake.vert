uniform mat4 uVP;
uniform vec4 uLake;  // centre x, z, half width, half depth
uniform float uLevel;
out vec3 vPos;
void main() {
  const vec2 q[6] = vec2[6](vec2(-1, -1), vec2(1, 1), vec2(1, -1), vec2(-1, -1), vec2(-1, 1), vec2(1, 1));
  vec2 c = q[gl_VertexID];
  vPos = vec3(uLake.x + c.x * uLake.z * 1.5, uLevel, uLake.y + c.y * uLake.w * 1.5);
  gl_Position = uVP * vec4(vPos, 1.0);
}
