#version 330 core
in vec2 v_uv;
out vec4 f_color;
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform float u_bloom_str;
uniform float u_vignette;
uniform float u_contrast;
uniform float u_desat;
uniform float u_flash;
uniform float u_letterbox;
uniform float u_blink;
uniform float u_blur;
uniform float u_ssao;
uniform float u_dof_focus;
uniform float u_dof_str;
uniform float u_time;

vec3 aces(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

// 12-Tap Golden-Angle Depth SSAO for Blender Eevee Contact Grounding & Crevice Depth!
float calc_ssao(vec2 uv, float center_d, vec2 texel) {
    if (center_d > 80.0 || u_ssao <= 0.01) return 1.0;
    float occ = 0.0;
    float radius = clamp(18.0 / max(center_d, 1.5), 3.0, 18.0);
    float angle = hash12(uv * 1024.0) * 6.28318;
    for (int i = 0; i < 12; ++i) {
        float fi = (float(i) + 0.5) / 12.0;
        float r = sqrt(fi) * radius;
        float a = angle + float(i) * 2.39996;
        vec2 off = vec2(cos(a), sin(a)) * r * texel;
        float sd = texture(u_scene, clamp(uv + off, 0.002, 0.998)).a;
        float diff = center_d - sd;
        if (diff > 0.035 && diff < 1.85) {
            occ += smoothstep(1.85, 0.05, diff) * (1.0 - fi * 0.45);
        }
    }
    return clamp(1.0 - (occ / 12.0) * 1.15 * u_ssao, 0.58, 1.0);
}

void main() {
    vec2 uv = v_uv;
    vec2 ts = 1.0 / vec2(textureSize(u_scene, 0));
    vec4 center = texture(u_scene, uv);
    vec3 col = center.rgb;
    float depth = center.a;

    // 1. Subtle 35mm Lens Depth-of-Field Bokeh OR Groggy Headache Blur!
    float coc = 0.0;
    if (u_dof_str > 0.01 && depth < 500.0) {
        coc = clamp(abs(depth - u_dof_focus) / max(u_dof_focus * 1.1, 2.5), 0.0, 1.0) * u_dof_str * 4.2;
    }
    if (u_blur > 0.01) {
        coc = max(coc, u_blur * 14.0);
    }
