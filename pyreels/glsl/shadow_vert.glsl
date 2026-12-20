#version 330 core
in vec3 in_pos;
uniform mat4 u_light_vp;
uniform mat4 u_model;
void main() {
    gl_Position = u_light_vp * u_model * vec4(in_pos, 1.0);
}
