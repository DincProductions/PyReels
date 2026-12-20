if (u_surface == 6 || u_surface == 7) {
        vec3 base = vec3(0.24, 0.26, 0.29) * (0.45 + f * 0.95 + patina * 0.14);
        if (u_surface == 7) base = mix(base, albedo, smoothstep(0.24, 0.62, f + patina * 0.06) * 0.74);
        albedo = base;
        rough_mod = mix(rough_mod, 0.22, smoothstep(0.55, 0.78, f));
        bump_h = f * 0.6 + patina * 0.4;
        bump_str = 0.035 * detail_fade;
    } else if (u_surface == 8) {
        vec2 uv = p * vec2(2.1, 5.25);
        uv.x += mod(floor(uv.y), 2.0) * 0.5;
        vec2 ed = abs(fract(uv) - 0.5);
        float mortar = smoothstep(0.43, 0.49, max(ed.x, ed.y)) * (1.0 - smoothstep(0.12, 0.45, fwidth(uv.y)));
        albedo = mix(albedo * (0.76 + 0.34 * grain(floor(uv)) + 0.08 * patina), vec3(0.52, 0.46, 0.40), mortar * 0.58) * (0.66 + 0.58 * f);
        bump_h = (1.0 - mortar) * 0.85 + f * 0.3;
        bump_str = 0.065 * detail_fade;
    } else if (u_surface == 10) {
        albedo *= 0.52 + 0.72 * f + 0.18 * n2(p * vec2(22.0, 1.0));
        albedo += vec3(0.06, 0.11, 0.16) * smoothstep(0.2, 0.7, n2(p * 0.49));
        rough_mod = 0.12;
    } else if (u_surface == 13) {
        vec2 uv = p * vec2(0.75, 0.75);
        vec2 ed = abs(fract(uv) - 0.5);
        float seam = smoothstep(0.465, 0.495, max(ed.x, ed.y)) * (1.0 - smoothstep(0.08, 0.35, fwidth(uv.x)));
        float brush = n2(vec2(p.x * 46.0, p.y * 5.0)) * 0.20;
        float rivet = 1.0 - smoothstep(0.022, 0.040, length(ed - vec2(0.42, 0.42)));
        albedo = albedo * (0.74 + 0.28 * f + brush + 0.14 * rivet) * (1.0 - 0.44 * seam);
        rough_mod = clamp(rough_mod - 0.10 + seam * 0.35, 0.14, 0.86);
        bump_h = (1.0 - seam) * 0.5 + rivet * 0.8 + brush * 0.3;
        bump_str = 0.052 * detail_fade;
    } else if (u_surface == 14) {
        // 2050 Brutalist Concrete Formwork Panels (tie-rod holes + crisp panel joints!)
        vec2 uv = p * vec2(0.65, 1.15);
        vec2 ed = abs(fract(uv) - 0.5);
        float grout = smoothstep(0.47, 0.495, max(ed.x, ed.y)) * (1.0 - smoothstep(0.08, 0.38, fwidth(uv.y)));
        float hole = 1.0 - smoothstep(0.028, 0.046, length(ed - vec2(0.32, 0.30)));
        float damp = 1.0 - 0.32 * (1.0 - smoothstep(0.0, 1.6, w.y));
        albedo = albedo * (0.74 + 0.34 * f + 0.10 * grain(floor(uv)) + 0.08 * patina) * (1.0 - 0.42 * grout) * (1.0 - 0.38 * hole) * damp;
        rough_mod = clamp(rough_mod + 0.08 - 0.20 * (1.0 - damp), 0.26, 0.94);
        bump_h = (1.0 - grout) * 0.70 - hole * 0.45 + f * 0.40;
        bump_str = 0.072 * detail_fade;
    } else if (u_surface == 15) {
        vec2 uv = p * vec2(5.5, 5.5);
        vec2 c = abs(fract(uv) - 0.5);
        float diam = smoothstep(0.14, 0.28, abs(c.x - c.y)) * smoothstep(0.34, 0.18, c.x + c.y);
        float wet = smoothstep(0.48, 0.72, f);
        albedo = albedo * (0.68 + 0.34 * f + 0.18 * diam + 0.08 * patina);
        rough_mod = mix(rough_mod, 0.12, wet * 0.80);
        bump_h = diam * 0.65 + f * 0.25;
        bump_str = 0.055 * detail_fade;
    } else if (u_surface == 16) {
        float s = step(0.5, fract((p.x + p.y) * 1.8));
        vec3 hc = mix(vec3(0.07, 0.08, 0.10), vec3(0.96, 0.72, 0.08), s);
        albedo = hc * (0.76 + 0.34 * f + 0.08 * patina);
        bump_h = f * 0.4;
        bump_str = 0.025 * detail_fade;
    } else if (u_surface == 17) {
        vec2 uv = p * vec2(1.4, 4.8);
        float plank = grain(vec2(floor(uv.y), floor(uv.x * 0.35)));
        float rings = sin((p.x * 16.0 + n2(p * 3.5) * 4.5) + plank * 6.0) * 0.5 + 0.5;
        vec2 ed = abs(fract(vec2(uv.x * 0.35, uv.y)) - 0.5);
        float seam = smoothstep(0.46, 0.495, ed.y) * (1.0 - smoothstep(0.08, 0.35, fwidth(uv.y)));
        albedo = albedo * (0.68 + 0.26 * rings + 0.16 * plank + 0.08 * patina) * (1.0 - 0.40 * seam);
        rough_mod = clamp(rough_mod + 0.06 - 0.14 * rings, 0.28, 0.88);
        bump_h = rings * 0.55 * (1.0 - seam);
        bump_str = 0.055 * detail_fade;
    } else if (u_surface == 18) {
        float rust = smoothstep(0.42, 0.72, f + 0.14 * patina);
        vec3 rcol = vec3(0.48, 0.20, 0.09) * (0.72 + 0.50 * n2(p * 19.0));
        float band = smoothstep(0.46, 0.49, abs(fract(p.y * 1.2) - 0.5));
        albedo = mix(albedo * (0.70 + 0.38 * f), rcol, rust * 0.72) * (1.0 - 0.30 * band);
        rough_mod = mix(0.20, 0.86, rust);
        bump_h = rust * 0.65 + f * 0.45;
        bump_str = 0.075 * detail_fade;
    } else if (u_surface == 19) {
        vec2 uv = p * vec2(1.4, 1.4);
        float chk = mod(floor(uv.x) + floor(uv.y), 2.0);
        vec2 ed = abs(fract(uv) - 0.5);
        float grout = smoothstep(0.46, 0.495, max(ed.x, ed.y)) * (1.0 - smoothstep(0.08, 0.35, fwidth(uv.x)));
        vec3 tc = mix(albedo * 0.76, albedo * 1.14, chk);
        albedo = tc * (0.82 + 0.24 * f + 0.06 * patina) * (1.0 - 0.34 * grout);
        rough_mod = mix(0.18, 0.70, grout);
        bump_h = (1.0 - grout) * 0.6;
        bump_str = 0.04 * detail_fade;
    } else if (u_surface == 20) {
        vec2 uv = p * vec2(0.85, 1.85);
        uv.x += mod(floor(uv.y), 2.0) * 0.48;
        vec2 ed = abs(fract(uv) - 0.5);
        float mortar = smoothstep(0.44, 0.492, max(ed.x, ed.y)) * (1.0 - smoothstep(0.09, 0.42, fwidth(uv.y)));
        float bvar = grain(floor(uv));
        vec3 stone_col = mix(albedo * 0.72, albedo * 1.18, bvar);
        float streak = smoothstep(0.48, 0.78, n2(vec2(p.x * 1.2, p.y * 0.18)));
        stone_col *= (1.0 - 0.26 * streak);
        albedo = mix(stone_col * (0.76 + 0.44 * f + 0.10 * patina), vec3(0.20, 0.20, 0.22), mortar * 0.65);
        rough_mod = clamp(0.72 + 0.18 * mortar - 0.10 * f, 0.52, 0.96);
        bump_h = (1.0 - mortar) * (0.75 + 0.45 * f + 0.25 * bvar);
        bump_str = 0.095 * detail_fade;
    } else if (u_surface == 21) {
        // 2050 Brutalist Ribbed Acoustic Concrete Panels (curved Panopticon walls!)
        vec2 uv = p_cyl * vec2(0.42, 0.72);
        vec2 ed = abs(fract(uv) - 0.5);
        float seam = smoothstep(0.46, 0.495, max(ed.x, ed.y)) * (1.0 - smoothstep(0.08, 0.38, fwidth(uv.y)));
        float fluting = sin(p_cyl.x * 7.5) * 0.5 + 0.5;
        float streak = smoothstep(0.55, 0.82, n2(vec2(p_cyl.x * 0.8, p_cyl.y * 0.16)));
        albedo = albedo * (0.76 + 0.22 * fluting + 0.16 * f) * (1.0 - 0.45 * seam) * (1.0 - 0.24 * streak);
        rough_mod = clamp(0.56 + 0.24 * seam - 0.12 * fluting, 0.28, 0.90);
        bump_h = (1.0 - seam) * (0.60 + 0.32 * fluting + 0.20 * f);
        bump_str = 0.068 * detail_fade;
    } else if (u_surface == 22) {
        // 2050 Dystopian Worn Yard Turf (slightly cooler Vector-style desat green + damp soil!)
        float g1 = n2(w.xz * 0.22);
        float g2 = n2(w.xz * 2.8);
        float blades = n2(w.xz * 26.0);
        float dirt_patch = smoothstep(0.60, 0.82, g1 + 0.15 * g2);
        vec3 grass_c = mix(vec3(0.14, 0.25, 0.13), vec3(0.24, 0.36, 0.18), g2 * 0.6 + blades * 0.4);
        vec3 dirt_c = vec3(0.28, 0.25, 0.20) * (0.78 + 0.40 * g2);
        albedo = mix(grass_c, dirt_c, dirt_patch * 0.55);
        rough_mod = 0.90;
        bump_h = blades * 0.75 + g2 * 0.35;
        bump_str = 0.070 * detail_fade;
    } else if (u_surface == 23 || u_surface == 27) {
        // 2050 WET RAIN-SLICKED OBSIDIAN CONCRETE MIRROR FLOOR (Real Planar Reflection!)
        float wf = n2(w.xz * 0.18) * 0.55 + n2(w.xz * 0.95) * 0.30 + n2(w.xz * 4.5) * 0.15;
        puddle_mask = (u_surface == 27) ? smoothstep(0.26, 0.42, wf) : smoothstep(0.32, 0.45, wf);
        vec2 tile_uv = w.xz * 0.50;
        vec2 ted = abs(fract(tile_uv) - 0.5);
        float tseam = smoothstep(0.475, 0.498, max(ted.x, ted.y)) * (1.0 - smoothstep(0.08, 0.35, fwidth(tile_uv.x)));
        vec3 dry_conc = albedo * (0.64 + 0.44 * f + 0.08 * patina) * (1.0 - 0.35 * tseam);
        vec3 wet_conc = dry_conc * 0.34;
        albedo = mix(dry_conc, wet_conc, puddle_mask);
        rough_mod = mix(0.68, 0.04, puddle_mask);
        bump_h = (f * 0.65 - tseam * 0.4) * (1.0 - puddle_mask * 0.94);
        bump_str = 0.055 * detail_fade;
    } else if (u_surface == 24) {
        float rib = sin(p.x * 28.0) * 0.5 + 0.5;
        float weather = smoothstep(0.46, 0.78, f);
        albedo = mix(albedo * (0.74 + 0.32 * rib), vec3(0.34, 0.28, 0.24), weather * 0.34);
        rough_mod = mix(0.28, 0.76, weather);
        bump_h = rib * 0.85;
        bump_str = 0.08 * detail_fade;
    } else if (u_surface == 25) {
        // 2050 CARBON-HEX TACTICAL ARMOR & TOWER CLADDING!
        vec2 uv = p * vec2(0.85, 0.85);
        vec2 ed = abs(fract(uv) - 0.5);
        float bevel = smoothstep(0.44, 0.49, max(ed.x, ed.y)) * (1.0 - smoothstep(0.08, 0.35, fwidth(uv.x)));
        float hex_g = abs(sin(p.x * 22.0) * sin((p.y + p.x * 0.5) * 22.0));
        albedo = albedo * (0.78 + 0.18 * hex_g + 0.12 * f) * (1.0 - 0.52 * bevel);
        rough_mod = clamp(0.24 + 0.22 * bevel - 0.06 * hex_g, 0.14, 0.68);
        metal_mod = max(metal_mod, 0.72);
        bump_h = (1.0 - bevel) * (0.65 + 0.28 * hex_g);
        bump_str = 0.062 * detail_fade;
    } else if (u_surface == 26) {
        // 2050 CYBERPUNK DATA-CONDUIT WALL WITH GLOWING MICRO-CIRCUIT TRACES!
        vec2 uv = p * vec2(1.2, 1.2);
        vec2 ed = abs(fract(uv) - 0.5);
        float panel = smoothstep(0.46, 0.495, max(ed.x, ed.y));
        float trace = smoothstep(0.94, 0.99, sin(p.y * 8.0) * sin(p.x * 2.5 + floor(p.y * 2.0)));
        albedo = albedo * (0.75 + 0.25 * f) * (1.0 - 0.45 * panel);
        extra_emit = trace * 1.45;
        emit_tint = vec3(0.16, 0.88, 1.0);
        rough_mod = 0.28;
        bump_h = (1.0 - panel) * 0.55;
        bump_str = 0.048 * detail_fade;
    } else if (u_surface == 28) {
        // 2050 HOLOGRAPHIC FROSTED SECURITY GLASS (scanlines + glint!)
        float scan = 0.82 + 0.18 * sin(w.y * 36.0 - u_time * 4.0);
        albedo = albedo * scan;
        rough_mod = 0.08;
        metal_mod = 0.45;
        extra_emit = 0.22 * scan;
        emit_tint = albedo;
    } else if (u_surface == 29) {
        // 2050 PERFORATED SCI-FI CATWALK GRATING!
        vec2 uv = p * vec2(6.5, 6.5);
        vec2 c = abs(fract(uv) - 0.5);
        float bar = smoothstep(0.30, 0.38, max(c.x, c.y));
        albedo = mix(albedo * 0.24, albedo * (0.92 + 0.20 * f), bar);
        rough_mod = mix(0.65, 0.22, bar);
        metal_mod = mix(0.25, 0.86, bar);
        bump_h = bar * 0.85;
        bump_str = 0.070 * detail_fade;
    } else if (u_surface >= 6 && u_surface < 80) {
        albedo *= 0.64 + 0.58 * f + 0.10 * patina;
        bump_h = f * 0.5;
        bump_str = 0.03 * detail_fade;
    }

    
        if (u_surface==81 && u_use_tex==1) {
            float relief=texture(u_tex,v_uv).a;
            bump_h=relief;
            bump_str=.032;
            rough_mod=.80-.17*relief;
            albedo*=1.012+.136*relief;
        }
