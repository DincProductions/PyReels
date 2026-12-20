float shadow_sample(sampler2D mapTex, vec4 lp, vec3 N, vec3 L) {
    vec3 proj = lp.xyz / lp.w;
    proj = proj * 0.5 + 0.5;
    if (proj.z > 1.0 || proj.x < 0.0 || proj.x > 1.0 || proj.y < 0.0 || proj.y > 1.0)
        return 0.0;
    float bias = max(0.0026 * (1.0 - dot(N, L)), 0.0009);
    float shadow = 0.0;
    vec2 texel = 1.0 / vec2(textureSize(mapTex, 0));
    for (int x = -1; x <= 1; ++x) {
        for (int y = -1; y <= 1; ++y) {
            float pcf = texture(mapTex, proj.xy + vec2(x, y) * texel * 1.45).r;
            shadow += (proj.z - bias > pcf) ? 1.0 : 0.0;
        }
    }
    return shadow / 9.0;
}

float calc_shadow(vec4 lp,vec3 N,vec3 L){
    vec4 w=vec4(v_world_pos,1.);
    float d=-(u_view*w).z;
    float edge=max(abs(lp.x),abs(lp.y))/lp.w;
    float f=max(smoothstep(split_z*.83,split_z,d),smoothstep(.87,1.,edge));
    if(f==0.)return shadow_sample(u_shadow_map,lp,N,L);
    float farShadow=shadow_sample(wide_map,wide_vp*w,N,L);
    if(f==1.)return farShadow;
    return mix(shadow_sample(u_shadow_map,lp,N,L),farShadow,f);
}
