uniform mat4 uVP;
uniform vec3 uCam, uBase;
uniform float uScale, uTime;
out vec2 vUV;
flat out int vLayer;
void main() {
  const vec2 q[6] = vec2[6](vec2(-1, 0), vec2(1, 0), vec2(1, 1), vec2(-1, 0), vec2(1, 1), vec2(-1, 1));
  const float W[9] = float[9](1.55, 1.30, 0.85, 0.85, 0.75, 0.55, 0.55, 0.45, 2.10);
  const float H[9] = float[9](4.90, 3.80, 3.00, 3.10, 2.60, 3.60, 2.20, 4.20, 2.20);
  const float O[9] = float[9](0.0, 0.0, -0.72, 0.68, 0.12, -0.35, 1.05, 0.30, 0.0);
  vec2 c = q[gl_VertexID];
  int i = gl_InstanceID;
  vLayer = i;
  vec3 toCam = normalize(vec3(uCam.x - uBase.x, 0.0, uCam.z - uBase.z));
  vec3 right = normalize(cross(vec3(0, 1, 0), toCam));
  float lick = 1.0 + 0.16 * sin(uTime * (7.0 + float(i)) + float(i) * 2.4) + 0.09 * sin(uTime * 17.0 + float(i) * 5.1);
  float sway = 0.14 * sin(uTime * 3.3 + float(i) * 1.7) * c.y * c.y;
  float w = W[i] * uScale, h = H[i] * uScale * lick;
  vec3 p = uBase + toCam * (1.0 + 0.05 * float(i)) * uScale + right * (c.x * w + (O[i] + sway) * uScale) + vec3(0, c.y * h + 0.05, 0);
  vUV = c;
  gl_Position = uVP * vec4(p, 1.0);
}
