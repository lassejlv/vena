// Lights: how much of each light reaches a point.
//
// A shadow map stores depth in steps, so a slope would shade itself. Each read
// compares with the depth that the surface has at that very place of the map,
// which leaves only the steps themselves. Just a surface almost in line with the
// light moves along its normal by what the filter reaches. A depth bias large
// enough for every slope would open gaps at a caster's feet and shift edges.
layout(TEXTURE(MAP_SUN_SHADOW)) uniform sampler2DShadow sunShadowMap;
layout(TEXTURE(MAP_LOCAL_SHADOW)) uniform sampler2DShadow lampShadowMap;

const float FILTER = 1.35;      // texels between two reads
const float STEEP = 3.0;        // the steepest slope that the reads follow
const float LIFT = 0.6;         // texels to move along the normal in any case

// Nine reads that the sampler smooths over four texels each. `slope` is how much
// the depth of the surface changes across the whole map.
float softShadow(sampler2DShadow map, vec3 q, vec2 slope) {
    vec2 inv = FILTER/vec2(textureSize(map,0));
    float value = 0.0;
    for (int j=-1;j<=1;j++) for(int i=-1;i<=1;i++) {
        vec2 step = vec2(i,j)*inv;
        value += textureLod(map,vec3(q.xy+step,q.z+dot(slope,step)),0.0);
    }
    return value/9.0;
}

// Share of a slope that the reads follow, for a normal that is `along` the axis
// of the map and `aside` from it.
float followed(float along, float aside) { return min(1.0,STEEP*max(along,0.0)/max(aside,1e-5)); }
float lift(float share, float aside) { return LIFT+(FILTER+1.0)*1.4*(1.0-share)*aside; }

// One map over Sun.shadow_extent, for games that place it themselves.
float placedSunShadow(vec3 p, vec3 n) {
    vec4 clip = u.shadows.clip[0] * vec4(p+n*0.002,1);
    vec3 q = clip.xyz/clip.w;
    vec2 st = q.xy * vec2(0.5,-0.5) + 0.5;
    if (any(lessThan(st,vec2(0))) || any(greaterThan(st,vec2(1))) || q.z<0.0 || q.z>1.0) return 1.0;
    float inv = 1.35/float(textureSize(sunShadowMap,0).x);
    float bias = 0.00008 + (1.0-sat(dot(n,u.sun.direction.xyz)))*0.00035;
    float value = 0.0;
    for (int j=-1;j<=1;j++) for(int i=-1;i<=1;i++)
        value += texture(sunShadowMap,vec3(st+vec2(i,j)*inv,q.z-bias));
    return mix(1.0,value/9.0,1.0-smoothstep(0.92,1.0,max(abs(q.x),abs(q.y))));
}

float cascadeShadow(int i, vec3 p, vec3 face, float share, float move) {
    mat4 m = u.shadows.clip[i];
    // The rows of the matrix are at right angles, so the normal in the map is
    // its part along each row, divided by the row's own scale.
    vec3 across = vec3(m[0].x,m[1].x,m[2].x), down = vec3(m[0].y,m[1].y,m[2].y), deep = vec3(m[0].z,m[1].z,m[2].z);
    vec3 n = vec3(dot(face,across)/dot(across,across),dot(face,down)/dot(down,down),dot(face,deep)/dot(deep,deep));
    vec3 q = (m*vec4(p+face*(u.shadows.texels[i]*move),1)).xyz;
    return softShadow(sunShadowMap,q,-n.xy/min(n.z,-1e-9)*share);
}

// `face` is the normal of the surface itself, without any map. Something without
// a surface, such as smoke, passes the direction of the sun.
float sunShadow(vec3 p, vec3 face) {
    if (u.shadows.sun.x < 0.5) return 1.0;
    int count = int(u.shadows.sun.y);
    if (count == 0) return placedSunShadow(p,face);
    float away = distance(p,u.shadows.center.xyz);
    int i = 0;
    while (i < count && away >= u.shadows.splits[i]) i++;
    if (i == count) return 1.0;
    float along = dot(face,u.sun.direction.xyz), aside = sqrt(max(0.0,1.0-along*along));
    float share = followed(along,aside), move = lift(share,aside);
    float value = cascadeShadow(i,p,face,share,move);
    // Each cascade blends into the next, and the last one into full light.
    float blend = smoothstep(0.8,1.0,away/u.shadows.splits[i]);
    if (blend <= 0.0) return value;
    return mix(value,i+1 < count ? cascadeShadow(i+1,p,face,share,move) : 1.0,blend);
}

vec3 lampAxes(vec3 v, int axis, float side) {
    return axis == 0 ? vec3(v.z*side,v.y,v.x*side) : axis == 1 ? vec3(v.x*side,v.z,v.y*side) : vec3(-v.x*side,v.y,v.z*side);
}

// Six tiles in a row for each lamp: +x -x +y -y +z -z. The matrices are in
// lamp_face in frame/shadows.blood. `ticket` is the row plus how strong its
// shadow is, or 0.
float lampShadow(vec4 place, float ticket, vec3 p, vec3 face) {
    if (ticket <= 0.0) return 1.0;
    float row = ceil(ticket)-1.0;
    vec3 ray = p-place.xyz, a = abs(ray);
    int axis = a.x >= a.y && a.x >= a.z ? 0 : a.y >= a.z ? 1 : 2;
    float side = ray[axis] < 0.0 ? -1.0 : 1.0;
    // The normal and the ray along the sides of the tile, then along its axis.
    vec3 n = lampAxes(face,axis,side);
    float height = max(-dot(face,ray),1e-5), aside = length(n.xy), share = followed(height/a[axis],aside);
    ray = lampAxes(ray+face*(a[axis]*u.shadows.lamps.y*lift(share,aside)),axis,side);
    float away = max(ray.z,1e-4), near = u.shadows.lamps.w, deep = place.w/(place.w-near);
    vec2 scale = u.shadows.lamps.x*vec2(0.5,-0.5), tiles = vec2(6.0,u.shadows.lamps.z);
    vec2 tile = vec2(float(axis*2)+(side < 0.0 ? 1.0 : 0.0),row);
    vec3 q = vec3((tile+ray.xy/away*scale+0.5)/tiles,deep*(1.0-near/away));
    // One over the depth of a flat surface changes evenly across the tile.
    vec2 slope = deep*near*n.xy/height*tiles/scale*share;
    return mix(1.0,softShadow(lampShadowMap,q,slope),ticket-row);
}
