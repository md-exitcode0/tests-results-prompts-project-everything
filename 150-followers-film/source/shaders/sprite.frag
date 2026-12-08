in vec2 vP;
flat in vec3 vCol;
flat in int vShape;
out vec4 oColor;
void main() {
  float r2 = dot(vP, vP);
  float a;
  if (vShape == 0) {
    a = exp(-r2 * 4.2) - 0.015;
  } else if (vShape == 1) {
    a = (1.0 - smoothstep(0.18, 0.48, sqrt(r2))) + 0.30 * (exp(-r2 * 3.5) - 0.03);
  } else {
    vec2 p = abs(vP);
    a = exp(-r2 * 28.0) + 0.55 * (exp(-p.x * 34.0 - p.y * 4.2) + exp(-p.y * 34.0 - p.x * 4.2)) * (1.0 - smoothstep(0.7, 1.0, max(p.x, p.y)));
  }
  a *= 1.0 - smoothstep(0.9, 1.0, max(abs(vP.x), abs(vP.y)));
  oColor = vec4(vCol * max(a, 0.0), 1.0);
}
