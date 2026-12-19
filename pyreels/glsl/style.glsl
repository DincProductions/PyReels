if(u_toon>0.0){
    float shade=clamp(dot(N,L)*.55+.5-shadow*.23,0.,1.);
    float band=.36+.34*smoothstep(.32,.36,shade)+.55*smoothstep(.66,.71,shade);
    vec3 cel=albedo*(band*mix(vec3(.56,.66,.89),vec3(1.,.91,.79),shade)+u_emission)+.20*Lo;
    cel*=mix(.12,1.,smoothstep(.08,.23,ndv));
    color=mix(color,cel,u_toon);
}