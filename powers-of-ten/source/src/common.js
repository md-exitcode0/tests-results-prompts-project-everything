// Shared GLSL prelude: noise, camera rays (with lens jitter for real depth of field), PBR helpers.
window.GLSL = {};
GLSL.common = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
out vec4 O;
uniform vec2 uRes, uJit, uLens, uLJ;
uniform vec3 uRo, uRt, uUp, uFw, uTg, uBack;
uniform float uTan, uAper, uFocus, uTime, uDist;
#define PI 3.14159265359
#define TAU 6.28318530718
float sat(float x){ return clamp(x, 0.0, 1.0); }
float h11(float p){ p = fract(p*.1031); p *= p+33.33; p *= p+p; return fract(p); }
float h12(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*.1031); p3 += dot(p3, p3.yzx+33.33); return fract((p3.x+p3.y)*p3.z); }
float h13(vec3 p3){ p3 = fract(p3*.1031); p3 += dot(p3, p3.zyx+31.32); return fract((p3.x+p3.y)*p3.z); }
vec2 h22(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3 += dot(p3, p3.yzx+33.33); return fract((p3.xx+p3.yz)*p3.zy); }
vec3 h32(vec2 p){ vec3 p3 = fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); p3 += dot(p3, p3.yxz+33.33); return fract((p3.xxy+p3.yzz)*p3.zyx); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(h12(i), h12(i+vec2(1,0)), f.x), mix(h12(i+vec2(0,1)), h12(i+vec2(1,1)), f.x), f.y); }
float vn3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
  return mix(mix(mix(h13(i), h13(i+vec3(1,0,0)), f.x), mix(h13(i+vec3(0,1,0)), h13(i+vec3(1,1,0)), f.x), f.y),
             mix(mix(h13(i+vec3(0,0,1)), h13(i+vec3(1,0,1)), f.x), mix(h13(i+vec3(0,1,1)), h13(i+vec3(1,1,1)), f.x), f.y), f.z); }
float fbm(vec2 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a*vn(p); p = mat2(1.6,1.2,-1.2,1.6)*p; a *= 0.5; } return s; }
float fbm3(vec3 p){ float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++){ s += a*vn3(p); p = p*2.03 + vec3(1.7,9.2,3.1); a *= 0.5; } return s; }
float pixA(){ return 2.0*uTan/min(uRes.x, uRes.y); }
void camRay(out vec3 ro, out vec3 rd){
  vec2 p = (2.0*(gl_FragCoord.xy + uJit) - uRes)/min(uRes.x, uRes.y);
  vec3 d = normalize(uFw + uTan*(p.x*uRt + p.y*uUp) + vec3(1e-6, 2e-6, 3e-6));
  vec3 fp = uRo + d*(uFocus/dot(d, uFw));
  ro = uRo + (uRt*uLens.x + uUp*uLens.y)*uAper;
  rd = normalize(fp - ro);
}
vec2 boxI(vec3 ro, vec3 rd, vec3 mn, vec3 mx){
  vec3 inv = 1.0/rd, a = (mn-ro)*inv, b = (mx-ro)*inv, tn = min(a,b), tf = max(a,b);
  return vec2(max(max(tn.x,tn.y),tn.z), min(min(tf.x,tf.y),tf.z));
}
vec3 boxN(vec3 p, vec3 c, vec3 h){ vec3 d = (p-c)/h, a = abs(d);
  return a.x > a.y && a.x > a.z ? vec3(sign(d.x),0,0) : (a.y > a.z ? vec3(0,sign(d.y),0) : vec3(0,0,sign(d.z))); }
vec3 env(vec3 r){
  vec3 c = mix(vec3(0.010,0.012,0.022), vec3(0.05,0.065,0.11), sat(r.y*0.5+0.5));
  c += vec3(3.0,2.7,2.4)*smoothstep(0.90,0.985,dot(r, normalize(vec3(-0.5,0.75,0.35))));
  c += vec3(0.25,0.6,1.6)*smoothstep(0.80,0.97,dot(r, normalize(vec3(0.8,0.3,-0.45))));
  c += vec3(1.3,0.3,0.7)*smoothstep(0.85,0.97,dot(r, normalize(vec3(-0.75,0.1,-0.65))));
  return c;
}
vec3 pbr(vec3 alb, float metal, float rough, vec3 n, vec3 v, vec3 l, vec3 lc){
  vec3 h = normalize(v+l);
  float nl = sat(dot(n,l)), nv = sat(dot(n,v)) + 1e-4, nh = sat(dot(n,h)), vh = sat(dot(v,h));
  vec3 F0 = mix(vec3(0.04), alb, metal);
  vec3 F = F0 + (1.0-F0)*pow(1.0-vh, 5.0);
  float a = rough*rough, a2 = a*a, k = a*0.5;
  float dd = nh*nh*(a2-1.0)+1.0, D = a2/(PI*dd*dd + 1e-5);
  float G = (nl/(nl*(1.0-k)+k))*(nv/(nv*(1.0-k)+k));
  vec3 spec = D*G*F/(4.0*nl*nv + 1e-4);
  return ((1.0-metal)*(1.0-F)*alb/PI + spec)*lc*nl;
}
`;
