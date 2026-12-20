// 3. Apply Blender-Style Depth SSAO!
    float ao = calc_ssao(uv, depth, ts);
    col *= ao;

    // 4. Dual-Pass Bloom + Subtle Horizontal Anamorphic Flare
    vec3 bl = texture(u_bloom, uv).rgb;
    vec3 flare = (texture(u_bloom, uv + vec2(0.014, 0.0)).rgb + texture(u_bloom, uv - vec2(0.014, 0.0)).rgb) * 0.20;
    col += (bl + flare * vec3(0.85, 0.92, 1.08)) * u_bloom_str;

    if (u_flash > 0.001) {
        col += vec3(1.0, 0.95, 0.90) * u_flash * 1.1;
    }

    // Filmic ACES Tonemap + sRGB encode
    col = aces(col * 1.06);
    col = pow(col, vec3(1.0 / 2.2));

    // Vector-style crisp contrast & slight cool shadow grade
    col = clamp((col - 0.5) * u_contrast + 0.5, 0.0, 1.0);
    col = mix(col, col * vec3(0.95, 0.98, 1.04), (1.0 - dot(col, vec3(0.33))) * 0.14);

    float luma = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(col, vec3(luma), u_desat);

    // 35mm Cinema Grain
    float gr = (hash12(uv * 1000.0 + fract(u_time * 17.3)) - 0.5) * 0.014;
    col = clamp(col + gr, 0.0, 1.0);

    // Cinematic Vignette
    col *= mix(1.0, clamp(1.0 - r2 * 1.12, 0.30, 1.0), u_vignette);

    // First-Person Eyelid Blink-Open!
    if (u_blink > 0.001) {
        float open_half = max(0.0, (1.0 - u_blink) * 0.60);
        float curve = (uv.x - 0.5) * (uv.x - 0.5) * 0.52;
        float dist_lid = abs(uv.y - 0.5) + curve;
        float lid_mask = smoothstep(open_half + 0.10, open_half - 0.05, dist_lid);
        col = mix(vec3(0.015, 0.010, 0.016), col, lid_mask);
    }

    // Dramatic Letterbox Bars
    if (u_letterbox > 0.001) {
        float bar = 0.085 * u_letterbox;
        if (uv.y < bar || uv.y > 1.0 - bar) {
            col *= 0.04;
        }
    }

    f_color = vec4(col, 1.0);
}
