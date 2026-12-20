#version 330 core
in vec2 v_uv;
out vec4 f_color;
uniform sampler2D u_tex;
uniform vec2 u_dir;
uniform int u_extract;

void main() {
    vec2 ts = 1.0 / vec2(textureSize(u_tex, 0));
    if (u_extract == 1) {
        vec3 c = texture(u_tex, v_uv).rgb;
        float b = dot(c, vec3(0.2126, 0.7152, 0.0722));
        float soft = smoothstep(0.82, 1.65, b);
        f_color = vec4(c * soft, 1.0);
        return;
    }
    float w[5] = float[](0.227027, 0.1945946, 0.1216216, 0.054054, 0.016216);
    vec3 res = texture(u_tex, v_uv).rgb * w[0];
    for (int i = 1; i < 5; ++i) {
        res += texture(u_tex, v_uv + u_dir * ts * float(i) * 2.1).rgb * w[i];
        res += texture(u_tex, v_uv - u_dir * ts * float(i) * 2.1).rgb * w[i];
    }
    f_color = vec4(res, 1.0);
}
