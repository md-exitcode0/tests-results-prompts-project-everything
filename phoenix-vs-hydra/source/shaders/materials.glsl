#define M_STONE 0
#define M_NECK 1
#define M_HIDE 2
#define M_HEAD 3
#define M_BONE 4
#define M_EYE 5
#define M_FLESH 6
#define M_METAL 7
#define M_WOOD 8
#define M_CLOTH 9
#define M_MUSHROOM 10
#define M_FEATHER 11
#define M_PHOENIX 12
#define M_GLOW 13
#define M_MEMBRANE 14
#define M_MUD 15
#define M_MOON 16
#define M_DEER 17
#define M_EGG 18
#define M_LEAF 19
#define M_CRITTER 20
#define M_FISH 21

// feather outline half-width along the quill (0..1)
float featherWidth(float v, float seed) {
  float w = sin(PI * pow(clamp(v, 0.0, 1.0), 0.72));
  w = pow(max(w, 0.0), 0.62);
  w *= mix(1.0, 0.55, smoothstep(0.55, 1.0, v));
  return w * smoothstep(-0.05, 0.12, v) + 0.03;
}
// colour of phoenix fire by temperature
vec3 fireRamp(float t) {
  vec3 c = vec3(0.045, 0.002, 0.000);
  c = mix(c, vec3(0.36, 0.016, 0.000), smoothstep(0.00, 0.35, t));
  c = mix(c, vec3(1.15, 0.130, 0.002), smoothstep(0.30, 0.60, t));
  c = mix(c, vec3(2.40, 0.620, 0.018), smoothstep(0.56, 0.86, t));
  c = mix(c, vec3(3.80, 1.850, 0.260), smoothstep(0.84, 1.12, t));
  c = mix(c, vec3(5.50, 4.600, 2.600), smoothstep(1.10, 1.45, t));
  return c;
}
