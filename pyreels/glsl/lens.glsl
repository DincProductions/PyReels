if (coc > 0.35) {
        vec3 acc=col;
        float count=1.;
        for (int i=0; i<24; ++i) {
            float th=2.39996323*float(i);
            vec2 delta=vec2(cos(th),sin(th))*sqrt((float(i)+.5)/24.)*coc*ts;
            vec4 sampleColor=texture(u_scene,clamp(uv+delta,.001,.999));
            float weight = (u_blur>.01) ? 1. : smoothstep(-.45,-.08,sampleColor.a-depth);
            acc+=sampleColor.rgb*weight;
            count+=weight;
        }
        col=acc/count;
    }
    vec2 cvec=uv-.5;
    float r2=dot(cvec,cvec);
