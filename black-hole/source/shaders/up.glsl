// tent upsample of the coarser level, added onto this level
void main() {
  vec2 t = uT.xy;
  vec3 s = textureLod(low, uv, 0.0).rgb * 4.0;
  s += (textureLod(low, uv + vec2(t.x, 0), 0.0).rgb + textureLod(low, uv - vec2(t.x, 0), 0.0).rgb
      + textureLod(low, uv + vec2(0, t.y), 0.0).rgb + textureLod(low, uv - vec2(0, t.y), 0.0).rgb) * 2.0;
  s += textureLod(low, uv + t, 0.0).rgb + textureLod(low, uv - t, 0.0).rgb
     + textureLod(low, uv + vec2(t.x, -t.y), 0.0).rgb + textureLod(low, uv + vec2(-t.x, t.y), 0.0).rgb;
  fragColor = vec4(textureLod(src, uv, 0.0).rgb + s / 16.0 * uT.z, 1.0);
}
