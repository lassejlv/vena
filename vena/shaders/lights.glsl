// Lights: every direct light. The view is split into cells, and each cell lists
// the lamps that reach it: see frame/lamps.blood. A lamp adds exactly nothing
// beyond its range, so the result equals a loop over the whole list.
struct Lamp { vec4 place; vec4 power; };    // xyz and range, rgb and shadow ticket
layout(std430,FRAGMENT_BUFFER(DATA_LIGHTS)) readonly buffer LightList { Lamp lamps[]; };
layout(std430,FRAGMENT_BUFFER(DATA_CLUSTERS)) readonly buffer CellList { uvec2 cells[]; };
layout(std430,FRAGMENT_BUFFER(DATA_LIGHT_ROWS)) readonly buffer CellRows { uint cellRows[]; };

vec3 sunLight(Surface s) {
    vec3 color = shade(s,u.sun.direction.xyz)*u.sun.light.rgb;
    if (dot(s.normal,u.sun.direction.xyz) <= 0.0) return color;
    return color*sunShadow(s.position,u.shadows.sun.y > 0.5 ? s.face : s.normal);
}

vec3 lampLight(Surface s, int row) {
    Lamp lamp = lamps[row];
    vec3 delta = lamp.place.xyz-s.position;
    float range = lamp.place.w;
    float d2 = max(0.001,dot(delta,delta));
    float fade = sat(1.0-d2/(range*range));
    if (fade <= 0.0) return vec3(0);
    vec3 strength = lamp.power.rgb*(fade*fade/(0.12+d2));
    vec3 l = delta*inversesqrt(d2);
    vec3 color = shade(s,l)*strength;
    return dot(s.normal,l) > 0.0 ? color*lampShadow(lamp.place,lamp.power.w,s.position,s.face) : color;
}

// Works for any point in view, so particles can use it too.
uvec2 lampCell(vec3 p) {
    vec3 ray = p-u.view.eye.xyz;
    float depth = max(dot(ray,u.view.forward.xyz),1e-4);
    vec2 st = vec2(dot(ray,u.lights.across.xyz),dot(ray,u.lights.upward.xyz));
    if (u.view.forward.w <= 0.0) st /= depth;
    vec3 at = vec3((st*0.5+0.5)*u.lights.grid.xy,log2(depth)*u.lights.across.w+u.lights.upward.w);
    ivec3 size = ivec3(u.lights.grid.xyz), c = clamp(ivec3(floor(at)),ivec3(0),size-1);
    return cells[c.x+size.x*(c.y+size.y*c.z)];
}

vec3 directLight(Surface s) {
    vec3 color = sunLight(s);
    bool split = u.lights.grid.w > 0.5;
    uvec2 cell = split ? lampCell(s.position) : uvec2(0u,uint(u.lights.count.x));
    for (uint i=0u;i<cell.y;i++) color += lampLight(s,int(split ? cellRows[cell.x+i] : i));
    return color;
}
