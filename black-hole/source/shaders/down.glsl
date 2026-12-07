// 13-tap downsample for bloom
vec3 tap(vec2 o) { return textureLod(src, uv + o * uT.xy, 0.0).rgb; }
void main() {
  vec3 a = tap(vec2(-2, 2)), b = tap(vec2(0, 2)), c = tap(vec2(2, 2));
  vec3 d = tap(vec2(-2, 0)), e = tap(vec2(0, 0)), f = tap(vec2(2, 0));
  vec3 g = tap(vec2(-2,-2)), h = tap(vec2(0,-2)), i = tap(vec2(2,-2));
  vec3 j = tap(vec2(-1, 1)), k = tap(vec2(1, 1)), l = tap(vec2(-1,-1)), m = tap(vec2(1,-1));
  vec3 col = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  if (uT.z > 0.5) col = min(col, vec3(40.0)) * smoothstep(0.0, 0.55, dot(col, vec3(0.3, 0.6, 0.1)) + 0.12);
  fragColor = vec4(col, 1.0);
}
