layout(binding = 9) uniform sampler2D tWave;
uniform vec4 uWaveRect;   // centre x, centre z, size, 1/size

float simHeight(vec2 xz) {
  vec2 uv = (xz - uWaveRect.xy) * uWaveRect.w + 0.5;
  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) return 0.0;
  return textureLod(tWave, uv, 0.0).r;
}
float boilHeight(vec2 xz) {
  if (miscA.y <= 0.0) return 0.0;
  float d = length(xz - boilPos.xz);
  float f = exp(-d * d / (90.0 + 400.0 * miscA.y));
  float n = noise3(vec3(xz * 0.9, TIME * 5.0));
  float n2 = noise3(vec3(xz * 2.1 + 7.0, TIME * 8.0));
  return f * miscA.y * (pow(n, 3.0) * 2.2 + pow(n2, 4.0) * 0.9 + exp(-d * d / 60.0) * 1.4 * miscA.y);
}
float waterHeight(vec2 xz) {
  return ambGround.w + simHeight(xz) + shockHeight(xz) + boilHeight(xz);
}
