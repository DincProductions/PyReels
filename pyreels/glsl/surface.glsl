// Screen-space procedural bump mapping (dFdx/dFdy surface gradients!)
vec3 apply_bump(vec3 N, vec3 pos, float h, float strength) {
    vec3 dpdx = dFdx(pos);
    vec3 dpdy = dFdy(pos);
    float dhdx = dFdx(h);
    float dhdy = dFdy(h);
    vec3 r1 = cross(dpdy, N);
    vec3 r2 = cross(N, dpdx);
    float det = dot(dpdx, r1);
    if (abs(det) < 1e-7) return N;
    vec3 surf_grad = sign(det) * (dhdx * r1 + dhdy * r2) / max(abs(det), 1e-5);
    float gl = length(surf_grad);
    if (gl > 3.2) surf_grad *= (3.2 / gl);
    return normalize(N - surf_grad * strength);
}

void main() {
    if (u_is_refl_pass == 1 && v_world_pos.y < -0.02) discard;

    // Fast path for translucent volumetric light beams, scan cones & holographic fields!
    if (u_alpha < 0.99) {
        vec3 Nv = normalize(v_norm);
        vec3 Vv = normalize(u_cam_pos - v_world_pos);
        // Smooth radial fresnel falloff so volumetric cones dissolve softly like Blender fog shafts!
        float edge = pow(abs(dot(Nv, Vv)), 2.5);
        float scan = 0.88 + 0.12 * sin(v_world_pos.y * 16.0 - u_time * 5.0);
        vec3 vol_col = pow(max(u_color, vec3(0.0)), vec3(2.2)) * (0.95 + u_emission * 1.15) * scan;
        f_color = vec4(vol_col, clamp(u_alpha * edge, 0.0, 0.85));
        return;
    }

    vec3 albedo = u_color;
    if (u_use_tex == 1) {
        vec4 t = texture(u_tex, v_uv);
        albedo *= t.rgb;
    }

    vec3 N_geom = normalize(v_norm);
    float rough_mod = clamp(u_roughness, 0.06, 0.98);
    float metal_mod = clamp(u_metallic, 0.0, 1.0);
    float extra_emit = 0.0;
    vec3 emit_tint = vec3(1.0);
    float bump_h = 0.0;
    float bump_str = 0.0;
    float puddle_mask = 0.0;

    vec3 w = v_world_pos;
    vec2 p = abs(N_geom.y) > 0.64 ? w.xz : (abs(N_geom.x) > 0.63 ? w.zy : w.xy);
    float cyl_ang = atan(w.z, w.x);
    vec2 p_cyl = vec2(cyl_ang * 18.0, w.y);

    float f = n2(p * 0.93) * 0.44 + n2(p * 3.2) * 0.28 + n2(p * 14.0) * 0.18 + n2(p * 49.0) * 0.10;
    float footprint = max(length(dFdx(p)), length(dFdy(p)));
    float detail_fade = 1.0 - smoothstep(0.012, 0.080, footprint);
    float patina = (n2(p * 32.0) - 0.5) * detail_fade;
