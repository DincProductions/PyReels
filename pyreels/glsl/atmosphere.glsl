// Height-Weighted 2050 Dystopian Atmospheric Smog/Fog!
    float dist = length(u_cam_pos - w);
    float h_weight = 0.65 + 0.35 * exp(-max(0.0, w.y) * 0.08);
    float fog = 1.0 - exp(-pow(dist * u_fog_density * h_weight, 1.85));
    vec3 fog_lin = pow(max(u_fog_color, vec3(0.0)), vec3(2.2));
    color = mix(color, fog_lin, clamp(fog, 0.0, 0.80));

    if (any(isnan(color)) || any(isinf(color))) color = ambient + 0.55 * albedo;
    // Output HDR color in RGB + exact linear camera depth in Alpha for SSAO & DoF!
    f_color = vec4(max(color, vec3(0.0)), dist);
}
