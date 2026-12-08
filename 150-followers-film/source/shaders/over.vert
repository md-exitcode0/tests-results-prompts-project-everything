uniform vec4 uRect;  // x0 y0 x1 y1 in pixels, y down
out vec2 vPx;
out vec2 vUV;
void main() {
  const vec2 q[6] = vec2[6](vec2(0, 0), vec2(1, 0), vec2(1, 1), vec2(0, 0), vec2(1, 1), vec2(0, 1));
  vec2 c = q[gl_VertexID];
  vec2 px = mix(uRect.xy, uRect.zw, c);
  vPx = px;
  vUV = c;
  gl_Position = vec4(px.x / 960.0 - 1.0, 1.0 - px.y / 540.0, 0.0, 1.0);
}
