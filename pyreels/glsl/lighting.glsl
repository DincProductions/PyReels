vec3 N = (bump_str > 0.001) ? apply_bump(N_geom, w, bump_h, bump_str) : N_geom;
    albedo = pow(max(albedo, vec3(0.0)), vec3(2.2));

    vec3 L = normalize(-u_light_dir);
    vec3 V = normalize(u_cam_pos - w);
    float shadow = calc_shadow(v_light_pos, N_geom, L);

    // Primary Sun / Overhead Key Light (Cook-Torrance GGX!)
    vec3 Lo = eval_pbr_light(N, V, L, u_light_color * 2.75 * (1.0 - shadow * 0.78), albedo, rough_mod, metal_mod);

    // Soft opposite sky bounce fill light
    vec3 L_fill = normalize(vec3(-L.x, 0.52, -L.z));
    Lo += eval_pbr_light(N, V, L_fill, u_sky_ambient * 0.95, albedo, max(rough_mod, 0.35), metal_mod * 0.4);

    ivec2 tile=clamp(ivec2(gl_FragCoord.xy/u_resolution*vec2(16.,9.)),ivec2(0),ivec2(15,8));
    int layer=clamp(int(log2(max(.25,-(u_view*vec4(w,1.)).z)*4.)),0,7);
    int cell=tile.x+16*(tile.y+9*layer);
    int count=texelFetch(clusters,ivec2(0,cell),0).r;
    for(int j=1;j<=count;j++){
        int idx=texelFetch(clusters,ivec2(j,cell),0).r;
        vec4 pt=texelFetch(lights,ivec2(idx,0),0);
        vec3 d=pt.xyz-w;
        float r=length(d);
        if(r>=pt.w)continue;
        vec3 c=texelFetch(lights,ivec2(idx,1),0).rgb;
        float falloff=(1.-smoothstep(.8*pt.w,pt.w,r))/(1.+.085*r*r);
        Lo+=eval_pbr_light(N,V,d/max(r,.001),c*2.6*falloff,albedo,rough_mod,metal_mod);
    }
    // Hemisphere IBL Ambient + Metallic Environment Reflection Approximation
    float hemi = N.y * 0.5 + 0.5;
    vec3 amb_sky = pow(max(u_sky_ambient, vec3(0.0)), vec3(2.2));
    vec3 amb_gnd = pow(max(u_ground_ambient, vec3(0.0)), vec3(2.2));
    float floor_ao = 0.82 + 0.18 * smoothstep(0.0, 0.50, max(0.0, w.y));
    vec3 ambient = mix(amb_gnd, amb_sky, hemi) * albedo * (1.0 - metal_mod * 0.45) * 0.86 * floor_ao;

    // Cinematic Fresnel Rim Light + Metallic IBL Sheen
    float ndv = clamp(dot(N, V), 0.0, 1.0);
    float fresnel = pow(1.0 - ndv, 3.6);
    vec3 rim = pow(max(u_rim_color, vec3(0.0)), vec3(2.2)) * fresnel * (0.14 + 0.32 * (1.0 - rough_mod));
    vec3 R = reflect(-V, N);
    vec3 env_refl = mix(amb_gnd, amb_sky, clamp(R.y * 0.5 + 0.5, 0.0, 1.0)) * metal_mod * (1.0 - rough_mod * 0.72) * 0.65;

    vec3 color = ambient + Lo + rim + env_refl + albedo * u_emission * 1.55 + emit_tint * extra_emit;

    if(ibl_weight>0.){
        vec3 irradiance=textureLod(ibl,latlong(N),7.).rgb;
        vec3 specular=textureLod(ibl,latlong(R),rough_mod*7.).rgb;
        color+=ibl_weight*(irradiance*albedo*(1.-metal_mod)*.35 +
                specular*mix(vec3(.04),albedo,metal_mod)*(.5+.5*fresnel));
    }
