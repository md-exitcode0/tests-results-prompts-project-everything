// Golden hour sky with ray-marched cumulus, baked once into an equirectangular HDR.
// uT = (v0, v1, sun elevation, unused)

#define PI 3.14159265359

float hash13(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.zyx + 31.32);
    return fract((p.x + p.y) * p.z);
}

float vnoise(vec3 x) {
    vec3 i = floor(x), f = fract(x);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash13(i), hash13(i + vec3(1, 0, 0)), f.x),
                   mix(hash13(i + vec3(0, 1, 0)), hash13(i + vec3(1, 1, 0)), f.x), f.y),
               mix(mix(hash13(i + vec3(0, 0, 1)), hash13(i + vec3(1, 0, 1)), f.x),
                   mix(hash13(i + vec3(0, 1, 1)), hash13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

float fbm(vec3 p, int oct) {
    float a = 0.5, s = 0.0, w = 0.0;
    for (int i = 0; i < oct; i++) {
        s += a * vnoise(p);
        w += a;
        p = p * 2.13 + vec3(1.7, 9.2, 5.1);
        a *= 0.52;
    }
    return s / w;
}

vec3 sunDir() { return vec3(cos(uT.z), 0.0, sin(uT.z)); }

vec3 skyColour(vec3 d) {
    vec3 s = sunDir();
    float sd = max(dot(d, s), 0.0);
    vec2 hd = normalize(d.xy + vec2(1e-5));
    float side = pow(0.5 + 0.5 * hd.x, 2.6);
    float el = max(d.z, 0.0);
    vec3 horizon = mix(vec3(0.66, 0.40, 0.50), vec3(1.55, 0.60, 0.16), side);
    vec3 middle = mix(vec3(0.24, 0.37, 0.72), vec3(0.78, 0.60, 0.50), side);
    vec3 zenith = vec3(0.030, 0.100, 0.340);
    vec3 c = mix(horizon, middle, smoothstep(0.0, 0.17, el));
    c = mix(c, zenith, smoothstep(0.13, 0.80, el));
    // the blue shadow of the earth low on the side facing away from the sun
    c = mix(c, vec3(0.24, 0.27, 0.50), (1.0 - side) * (1.0 - smoothstep(0.0, 0.055, el)) * 0.75);
    c += vec3(1.5, 0.66, 0.20) * pow(sd, 14.0) * 0.85;
    c += vec3(3.6, 1.9, 0.7) * pow(sd, 220.0);
    return c;
}

float shell(vec3 d, float h) {
    float R = 6371.0;
    float b = R * d.z;
    return -b + sqrt(b * b + 2.0 * R * h + h * h);
}

const float H0 = 1.25, H1 = 2.35;

float density(vec3 p, float h, int oct) {
    float weather = fbm(vec3(p.xy * 0.13, 3.7), 4);
    float cover = smoothstep(0.43, 0.70, weather);
    if (cover <= 0.0) return 0.0;
    float base = fbm(p * vec3(0.85, 0.85, 1.15), oct);
    float prof = smoothstep(0.0, 0.10, h) * (1.0 - smoothstep(0.25 + 0.7 * cover, 1.0, h));
    float d = base * prof - (0.62 - 0.24 * cover);
    if (d <= 0.0) return 0.0;
    if (oct > 3) d -= (1.0 - fbm(p * 5.3, 3)) * 0.075 * (1.0 - smoothstep(0.0, 0.2, d));
    return max(d, 0.0) * 14.0;
}

float hg(float c, float g) { return (1.0 - g * g) / (4.0 * PI * pow(1.0 + g * g - 2.0 * g * c, 1.5)); }

void main() {
    float v = mix(uT.x, uT.y, uv.y);
    float phi = (0.5 - uv.x) * 2.0 * PI;
    float th = (v - 0.5) * PI;
    vec3 d = vec3(cos(th) * cos(phi), cos(th) * sin(phi), sin(th));
    vec3 s = sunDir();
    float sd = dot(d, s);

    if (d.z < 0.0) {
        vec3 h = skyColour(vec3(normalize(d.xy), 0.0));
        vec3 c = mix(h * 0.55, vec3(0.012, 0.035, 0.050), smoothstep(0.0, 0.22, -d.z));
        fragColor = vec4(c, 1.0);
        return;
    }

    vec3 col = skyColour(d);
    col += vec3(34.0, 17.0, 6.0) * smoothstep(cos(0.0150), cos(0.0120), sd);

    // high streaks of cirrus
    {
        float t = shell(d, 7.5);
        vec2 q = (d * t).xy;
        q = mat2(0.87, -0.5, 0.5, 0.87) * q;
        float warp = fbm(vec3(q * 0.06, 1.0), 4);
        float n = fbm(vec3(q.x * 0.045 + warp * 2.2, q.y * 0.24 + warp * 3.0, 7.0), 6);
        float a = smoothstep(0.50, 0.78, n) * smoothstep(0.015, 0.12, d.z) * exp(-t / 190.0);
        vec3 tint = mix(vec3(1.05, 0.52, 0.52), vec3(2.6, 1.25, 0.45), pow(max(sd, 0.0), 3.0));
        col = mix(col, tint, a * 0.62);
    }

    float t0 = shell(d, H0), t1 = shell(d, H1);
    t1 = min(t1, t0 + 14.0);
    if (t0 < 110.0) {
        const int N = 110;
        float dt = (t1 - t0) / float(N);
        float t = t0 + dt * hash13(vec3(gl_FragCoord.xy, 5.0 + v * 91.0));
        float trans = 1.0;
        vec3 acc = vec3(0.0);
        float phase = mix(hg(sd, 0.62), hg(sd, -0.25), 0.45) * 4.0 * PI;
        float tw = 0.0, ww = 0.0;
        for (int i = 0; i < N; i++, t += dt) {
            vec3 p = d * t;
            float hh = (length(p + vec3(0, 0, 6371.0)) - 6371.0 - H0) / (H1 - H0);
            if (hh < 0.0 || hh > 1.0) continue;
            float de = density(p, hh, 6);
            if (de <= 0.001) continue;
            float tau = 0.0, step_ = 0.06;
            vec3 q = p;
            for (int j = 0; j < 6; j++) {
                q += s * step_;
                float qh = (length(q + vec3(0, 0, 6371.0)) - 6371.0 - H0) / (H1 - H0);
                if (qh > 1.0) break;
                if (qh >= 0.0) tau += density(q, qh, 4) * step_;
                step_ *= 1.55;
            }
            float direct = exp(-tau * 1.35) + 0.28 * exp(-tau * 0.28);
            vec3 sunC = vec3(2.55, 1.24, 0.56);
            vec3 amb = mix(vec3(0.20, 0.17, 0.31), vec3(0.46, 0.50, 0.74), hh);
            vec3 li = sunC * direct * (0.45 + 0.55 * phase) + amb * 0.78;
            float a = 1.0 - exp(-de * dt * 1.25);
            acc += trans * a * li;
            tw += trans * a * t;
            ww += trans * a;
            trans *= 1.0 - a;
            if (trans < 0.01) break;
        }
        if (ww > 0.0) {
            float dist = tw / ww;
            float haze = 1.0 - exp(-max(dist - 6.0, 0.0) / 48.0);
            vec3 cc = acc / max(1.0 - trans, 1e-4);
            cc = mix(cc, skyColour(d), haze);
            col = col * trans + cc * (1.0 - trans);
        }
    }
    fragColor = vec4(col, 1.0);
}
