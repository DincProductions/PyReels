#version 330 core
in vec2 v_uv;
out vec4 f_color;
uniform vec3 u_sky_top;
uniform vec3 u_sky_horizon;
uniform vec3 u_sun_color;
uniform vec2 u_sun_screen;
uniform float u_stars;
uniform float u_clouds;
uniform float u_time;

float hash21(vec2 p) {
    p = fract(p * vec2(123.34, 456.21));
    p += dot(p, p + 45.32);
    return fract(p.x * p.y);
}

float vnoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash21(i), hash21(i + vec2(1, 0)), f.x),
               mix(hash21(i + vec2(0, 1)), hash21(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 4; ++i) {
        v += a * vnoise(p);
        p *= 2.05;
        a *= 0.5;
    }
    return v;
}

void main() {
    float t = clamp(v_uv.y, 0.0, 1.0);
    vec3 col = mix(u_sky_horizon, u_sky_top, pow(t, 0.62));
    col += u_sky_horizon * 0.16 * exp(-abs(t - 0.16) * 7.0);

    // Sun / Dystopian Sky Glare
    vec2 d = (v_uv - u_sun_screen) * vec2(0.5625, 1.0);
    float dist = length(d);
    col += u_sun_color * (0.48 * exp(-dist * 11.0) + 0.14 * exp(-dist * 3.0));

    // Heavy 2050 Nekki-Vector Dystopian Overcast Storm Clouds
    if (u_clouds > 0.01) {
        vec2 cp = vec2(v_uv.x * 2.6 + u_time * 0.012, pow(max(v_uv.y, 0.05), 0.72) * 3.8);
        float c1 = fbm(cp * 1.45);
        float c2 = fbm(cp * 3.2 - vec2(u_time * 0.018, 0.0));
        float cloud = smoothstep(0.32, 0.76, c1 * 0.72 + c2 * 0.28);
        vec3 c_dark = mix(u_sky_top * 0.52, vec3(0.14, 0.17, 0.22), 0.55);
        vec3 c_lit  = mix(u_sky_horizon * 1.08, u_sun_color * 0.85, 0.28);
        vec3 c_col  = mix(c_dark, c_lit, smoothstep(0.28, 0.86, c2));
        col = mix(col, c_col, cloud * u_clouds * smoothstep(0.06, 0.44, t));
    }

    if (u_stars > 0.01) {
        vec2 g = floor(v_uv * vec2(180.0, 320.0));
        float h = hash21(g);
        if (h > 0.993) {
            float tw = 0.6 + 0.4 * sin(u_time * 3.0 + h * 100.0);
            col += vec3(0.85, 0.92, 1.0) * tw * u_stars * smoothstep(0.25, 0.8, t);
        }
    }
    // Store sky depth = 999.0 in alpha channel for SSAO / DoF!
    f_color = vec4(pow(max(col, vec3(0.0)), vec3(2.2)), 999.0);
}
