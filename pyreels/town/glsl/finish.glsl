if (u_surface == 80) {
        // Soft warm bounce on the face. Preserve ink blacks and catchlights.
        float wrap = max(0., (dot(N,L)+.45)/1.45);
        color = color*.60 + albedo * vec3(1.,.89,.82) * (.267+.12*wrap+.074*ndv)
                + rim*.16;
    } else if (u_surface == 81) {
        
        float sheen=pow(max(0.,1.-ndv),3.2);
        color=.91*color+.19*albedo + sheen * (.045+albedo*.12);
    } else if (u_surface == 82) {
        color = .83*color+.135*albedo+vec3(.054,.023,.008)*pow(1.-ndv,2.);
    }
if ((u_surface == 23 || u_surface == 27) && u_is_refl_pass == 0 && puddle_mask > 0.02) {
        vec2 ruv = gl_FragCoord.xy / u_resolution;
        ruv += (n2(w.xz * 10.0) - 0.5) * 0.0028;
        vec3 refl_rgb = texture(u_floor_refl, clamp(ruv, 0.002, 0.998)).rgb;
        float water_fres = mix(0.56, 0.94, fresnel);
        color = mix(color, refl_rgb * 0.95, puddle_mask * water_fres);
    }

    
    if (N.y>.76 && w.y<.4) {
        float shade=0.;
        for (int i=0;i<8;i++){
            vec4 anchor=anchors[i];
            if(anchor.w>0.) {
                float above=max(0.,anchor.y-w.y);
                vec2 off=w.xz-anchor.xz;
                float r=anchor.w+.23*above;
                float density=dot(off,off)/(r*r);
                shade+=.59*exp(-density*1.52-5.4*above)+.15*exp(-density*.22-1.2*above);
            }
        }
        color*=1.-min(.78,shade);
    }
