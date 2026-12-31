// Image: the sky's color in a direction, for the background and reflections.
vec3 sky(vec3 d) {
    vec3 top = mix(u.air.horizon.rgb,u.air.zenith.rgb,sqrt(clamp(d.y,0.0,1.0)));
    return mix(top,u.air.ground.rgb,smoothstep(0.0,0.6,-d.y));
}
