// Lights: every direct light. The loop reads the whole list. Clusters will pick
// the rows that reach this pixel from DATA_CLUSTERS and DATA_LIGHT_ROWS.
struct Lamp { vec4 place; vec4 power; };    // xyz and range, rgb
layout(std430,FRAGMENT_BUFFER(DATA_LIGHTS)) readonly buffer LightList { Lamp lamps[]; };

vec3 sunLight(Surface s) {
    return shade(s,u.sun.direction.xyz)*u.sun.light.rgb*sunShadow(s.position,s.normal);
}

vec3 lampLight(Surface s, int row) {
    Lamp lamp = lamps[row];
    vec3 delta = lamp.place.xyz-s.position;
    float range = lamp.place.w;
    float d2 = max(0.001,dot(delta,delta));
    float fade = sat(1.0-d2/(range*range));
    vec3 strength = lamp.power.rgb*(fade*fade/(0.12+d2));
    return shade(s,delta*inversesqrt(d2))*strength*lampShadow(row,s.position,s.normal);
}

vec3 directLight(Surface s) {
    vec3 color = sunLight(s);
    int count = int(u.lights.count.x);
    for (int i=0;i<count;i++) color += lampLight(s,i);
    return color;
}
