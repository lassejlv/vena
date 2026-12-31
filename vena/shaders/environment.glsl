// Image: light that arrives from everywhere. Image-based light replaces the
// two functions in the middle and uses MAP_REFLECTION and MAP_REFLECTION_SCALE.

// Broad reflected studio lights keep curved metal readable without a cubemap.
vec3 reflectedLight(vec3 r, float rough) {
    float a=rough*rough;
    float key=pow(sat(dot(r,normalize(vec3(-0.65,0.64,0.32)))),7.0/(a+0.07));
    float rim=pow(sat(dot(r,normalize(vec3(0.75,0.38,-0.56)))),9.0/(a+0.06));
    float strip=exp(-abs(r.y-0.18)*9.0/(0.18+rough))*smoothstep(0.25,0.86,-r.z);
    return sky(r)+(1.0-a)*(key*vec3(5,4.7,4.25)+rim*vec3(2.4,3.8,5.2)+strip*2.0);
}

vec3 diffuseLight(vec3 n) { return mix(u.air.ground.rgb,u.air.horizon.rgb,0.5+0.5*n.y); }

vec3 environmentLight(Surface s) {
    vec3 F = s.f0+(max(vec3(1.0-s.roughness),s.f0)-s.f0)*pow5(1.0-sat(dot(s.normal,s.view)));
    vec3 diffuse = (1.0-F)*(1.0-s.metallic)*s.base*diffuseLight(s.normal);
    vec3 mirror = F*reflectedLight(reflect(-s.view,s.normal),s.roughness)*(1.0-0.5*s.roughness);
    return (diffuse+mirror)*u.air.ground.w;
}

vec3 fogged(vec3 color, float distance) {
    float fog = u.air.horizon.w*distance;
    return mix(color,u.air.horizon.rgb,1.0-exp(-fog*fog));
}
