// Default materials. 0 plain PBR, 1 rough relief, 23/27 wet reflecting floors.
if (u_surface == 1) {
    bump_h = f + patina*.31;
    bump_str = .03*detail_fade;
    rough_mod = clamp(rough_mod+.12*(f-.5),.06,.98);
} else if (u_surface == 23 || u_surface == 27) {
    puddle_mask = smoothstep(.36,.59,f);
    rough_mod = mix(rough_mod,.12,puddle_mask);
}