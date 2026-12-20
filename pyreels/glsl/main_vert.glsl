#version 330 core
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform mat4 u_light_vp;

out vec3 v_world_pos;
out vec3 v_norm;
out vec2 v_uv;
out vec4 v_light_pos;

void main() {
    vec4 wp = u_model * vec4(in_pos, 1.0);
    v_world_pos = wp.xyz;
    v_norm = normalize(mat3(transpose(inverse(u_model))) * in_norm);
    v_uv = in_uv;
    v_light_pos = u_light_vp * wp;
    gl_Position = u_proj * u_view * wp;
}
