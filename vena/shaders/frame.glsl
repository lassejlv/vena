// Column order and field packing match vena.Uniforms (400 bytes).
struct PointLight { vec4 positionRange; vec4 power; };
layout(std140, set=FRAME_SET, binding=0) uniform Frame {
    mat4 clip, lightClip;
    vec4 eye, sun, sunlight, horizon, zenith, ground, right, up, forward;
    PointLight lights[4];
} u;
vec3 sky(vec3 d) {
    vec3 top = mix(u.horizon.rgb,u.zenith.rgb,sqrt(clamp(d.y,0.0,1.0)));
    return mix(top,u.ground.rgb,smoothstep(0.0,0.6,-d.y));
}
vec3 encodeSRGB(vec3 c) {
    c = max(c,vec3(0));
    return mix(12.92*c,1.055*pow(c,vec3(1.0/2.4))-0.055,greaterThan(c,vec3(0.0031308)));
}
