#version 330 core

    uniform vec4 anchors[8];
    in vec3 v_world_pos;
in vec3 v_norm;
in vec2 v_uv;
in vec4 v_light_pos;

out vec4 f_color;

uniform vec3 u_color;
uniform float u_roughness;
uniform float u_metallic;
uniform float u_emission;
uniform float u_alpha;
uniform int u_use_tex;
uniform sampler2D u_tex;
uniform sampler2D u_shadow_map;
uniform sampler2D u_floor_refl;
uniform int u_surface;
uniform int u_is_refl_pass;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_toon;

uniform vec3 u_cam_pos;
uniform vec3 u_light_dir;
uniform vec3 u_light_color;
uniform vec3 u_sky_ambient;
uniform vec3 u_ground_ambient;
uniform vec3 u_rim_color;
uniform vec3 u_fog_color;
uniform float u_fog_density;

uniform sampler2D lights,wide_map,ibl;
uniform isampler2D clusters;
uniform mat4 wide_vp,u_view;
uniform float split_z,ibl_weight;
vec2 latlong(vec3 d){
    return vec2(.5+atan(d.z,d.x)*.15915494,.5-asin(clamp(d.y,-1.,1.))*.31830989);
}
const float PI = 3.14159265359;

float grain(vec2 uv) {
    vec3 p = fract(vec3(uv.xyx) * 0.1031);
    p += dot(p, p.yzx + 33.33);
    return fract((p.x + p.y) * p.z);
}

float n2(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(grain(i), grain(i + vec2(1, 0)), f.x),
               mix(grain(i + vec2(0, 1)), grain(i + vec2(1, 1)), f.x), f.y);
}

// Cook-Torrance GGX PBR Microfacet Functions
float distributionGGX(vec3 N, vec3 H, float roughness) {
    float a = roughness * roughness;
    float a2 = a * a;
    float ndh = max(dot(N, H), 0.0);
    float ndh2 = ndh * ndh;
    float denom = (ndh2 * (a2 - 1.0) + 1.0);
    return a2 / max(PI * denom * denom, 1e-5);
}

float geometrySchlickGGX(float ndv, float roughness) {
    float r = roughness + 1.0;
    float k = (r * r) / 8.0;
    return ndv / max(ndv * (1.0 - k) + k, 1e-5);
}

float geometrySmith(vec3 N, vec3 V, vec3 L, float roughness) {
    float ndv = max(dot(N, V), 0.0);
    float ndl = max(dot(N, L), 0.0);
    return geometrySchlickGGX(ndv, roughness) * geometrySchlickGGX(ndl, roughness);
}

vec3 fresnelSchlick(float cosTheta, vec3 F0) {
    return F0 + (1.0 - F0) * pow(clamp(1.0 - cosTheta, 0.0, 1.0), 5.0);
}
