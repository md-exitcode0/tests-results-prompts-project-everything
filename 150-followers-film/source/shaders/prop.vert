layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in float aShade;
struct Inst { vec4 posScale; vec4 rotTint; };
layout(std430, binding = 0) readonly buffer Insts { Inst inst[]; };
uniform mat4 uVP;
uniform float uTime;
out vec3 vPos;
out vec3 vNormal;
out vec3 vLocal;
flat out float vMat;
flat out float vTint;
void main() {
  Inst I = inst[gl_InstanceID];
  float yaw = I.rotTint.x, lean = I.rotTint.z;
  float c = cos(yaw), s = sin(yaw);
  vec3 X, Y, Z;
  if (lean > 0.0) {  // logs lean in toward the middle of the fire
    vec3 d = vec3(-c, 0.0, -s), up = vec3(0, 1, 0);
    X = cross(up, d);
    Y = up * cos(lean) + d * sin(lean);
    Z = d * cos(lean) - up * sin(lean);
  } else {
    X = vec3(c, 0, -s);
    Y = vec3(0, 1, 0);
    Z = vec3(s, 0, c);
  }
  mat3 R = mat3(X, Y, Z);
  vec3 local = aPos;
  local.y *= 1.0 + I.rotTint.w;  // lantern staffs are drawn out to their own height
  if (int(aShade + 0.5) == 9) {  // flags ripple in the wind, more toward the free end
    float u = aPos.x / 1.35;
    local.z += sin(uTime * 7.5 - u * 6.0 + I.posScale.x * 3.1 + I.posScale.z) * 0.22 * u;
    local.y += sin(uTime * 5.0 - u * 4.0 + I.posScale.x) * 0.07 * u;
  }
  vPos = I.posScale.xyz + R * (local * I.posScale.w);
  vNormal = R * aNormal;
  vLocal = aPos;
  vMat = aShade;
  vTint = I.rotTint.y;
  gl_Position = uVP * vec4(vPos, 1.0);
}
