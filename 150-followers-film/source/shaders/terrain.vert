layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in float aShade;
uniform mat4 uVP;
out vec3 vPos;
out vec3 vNormal;
out float vShade;
void main() {
  vPos = aPos;
  vNormal = aNormal;
  vShade = aShade;
  gl_Position = uVP * vec4(aPos, 1.0);
}
