// Image: the sky's color in a direction, for the background and reflections.
vec3 skyBetween(vec3 horizon, vec3 zenith, vec3 ground, vec3 d) {
    vec3 top = mix(horizon,zenith,sqrt(clamp(d.y,0.0,1.0)));
    return mix(top,ground,smoothstep(0.0,0.6,-d.y));
}

// Where a direction is in a panorama. turned holds the cosine and sine of its turn.
vec2 panoramaPlace(vec3 d, vec2 turned, float height) {
    vec2 way = vec2(d.x*turned.x-d.z*turned.y,d.x*turned.y+d.z*turned.x);
    float edge = 0.5/height;
    return vec2(0.5+atan(way.x,-way.y)*0.15915494,clamp(acos(clamp(d.y,-1.0,1.0))*0.31830989,edge,1.0-edge));
}

#ifdef FRAME_SLOT
vec3 sky(vec3 d) { return skyBetween(u.air.horizon.rgb,u.air.zenith.rgb,u.air.ground.rgb,d); }
#endif
