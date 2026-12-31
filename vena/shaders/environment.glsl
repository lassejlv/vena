// Image: light that arrives from everywhere. Each area brings its own, and what
// is left over comes from outside: the reflected sky if the game asked for it,
// and otherwise the studio lights below. Needs math, surface, sky and surround.
layout(TEXTURE(MAP_REFLECTION)) uniform sampler2D surroundings;

// Broad reflected studio lights keep curved metal readable without a cubemap.
vec3 reflectedLight(vec3 r, float rough) {
    float a=rough*rough;
    float key=pow(sat(dot(r,normalize(vec3(-0.65,0.64,0.32)))),7.0/(a+0.07));
    float rim=pow(sat(dot(r,normalize(vec3(0.75,0.38,-0.56)))),9.0/(a+0.06));
    float strip=exp(-abs(r.y-0.18)*9.0/(0.18+rough))*smoothstep(0.25,0.86,-r.z);
    return sky(r)+(1.0-a)*(key*vec3(5,4.7,4.25)+rim*vec3(2.4,3.8,5.2)+strip*2.0);
}

vec3 diffuseLight(vec3 n) { return mix(u.air.ground.rgb,u.air.horizon.rgb,0.5+0.5*n.y); }

vec3 studioLight(Surface s) {
    vec3 F = s.f0+(max(vec3(1.0-s.roughness),s.f0)-s.f0)*pow5(1.0-sat(dot(s.normal,s.view)));
    vec3 diffuse = (1.0-F)*(1.0-s.metallic)*s.base*diffuseLight(s.normal);
    vec3 mirror = F*reflectedLight(reflect(-s.view,s.normal),s.roughness)*(1.0-0.5*s.roughness);
    return (diffuse+mirror)*u.air.ground.w;
}

vec3 readSquare(float row, int level, vec3 d) {
    float size = u.picture.around.z;
    vec3 square = squareOf(level,size);
    vec2 at = square.xy+vec2(0,row*size)+1.0+folded(d)*(square.z-2.0);
    return textureLod(surroundings,at/vec2(textureSize(surroundings,0)),0.0).rgb;
}

// Three readings for each row of surroundings.
vec3 reflectedRow(Surface s, float row) {
    // The mirrored part of the light, after Karis: how much, and a share for all colors.
    float nv = sat(dot(s.normal,s.view));
    vec4 r = s.roughness*vec4(-1,-0.0275,-0.572,0.022)+vec4(1,0.0425,1.04,-0.04);
    float edge = min(r.x*r.x,exp2(-9.28*nv))*r.x+r.y;
    vec3 F = s.f0*(-1.04*edge+r.z)+max(1.04*edge+r.w,0.0);
    float rough = s.roughness*ROUGH_STEPS;
    int level = min(int(rough),int(ROUGH_STEPS)-1);
    vec3 d = reflect(-s.view,s.normal);
    vec3 mirror = mix(readSquare(row,level,d),readSquare(row,level+1,d),rough-float(level));
    vec3 matte = readSquare(row,MATTE,s.normal);
    return (1.0-F)*(1.0-s.metallic)*s.base*matte+F*mirror;
}

// How much an area counts at a point. Area.share in look.blood does the same.
float areaShare(int i, vec3 p) {
    vec4 center = u.picture.areas[i].center, box = u.picture.areas[i].box;
    vec3 d = p-center.xyz;
    d.xz = vec2(d.x*center.w-d.z*box.w,d.x*box.w+d.z*center.w);
    vec3 beyond = max(abs(d)-box.xyz,vec3(0))*u.picture.areas[i].fade.xyz;
    return 1.0-smoothstep(0.0,1.0,length(beyond));
}

vec3 environmentLight(Surface s) {
    float rest = 1.0;
    vec3 color = vec3(0);
    for (int i=int(u.picture.around.y)-1;i>=0;i--) {
        float share = rest*areaShare(i,s.position);
        if (share < 0.002) continue;
        color += reflectedRow(s,u.picture.areas[i].fade.w)*(share*u.picture.areas[i].air.w);
        rest -= share;
    }
    if (rest < 0.002) return color;
    if (u.picture.around.x > 0.5) return color+reflectedRow(s,u.picture.around.w)*(rest*u.air.ground.w);
    return color+studioLight(s)*rest;
}

// Light from all sides on something matte that is no Surface, such as smoke.
vec3 matteLight(vec3 n, vec3 place) {
    float rest = 1.0;
    vec3 color = vec3(0);
    for (int i=int(u.picture.around.y)-1;i>=0;i--) {
        float share = rest*areaShare(i,place);
        if (share < 0.002) continue;
        color += readSquare(u.picture.areas[i].fade.w,MATTE,n)*(share*u.picture.areas[i].air.w);
        rest -= share;
    }
    if (rest < 0.002) return color;
    return color+(u.picture.around.x > 0.5 ? readSquare(u.picture.around.w,MATTE,n) : diffuseLight(n))*(rest*u.air.ground.w);
}

// Fog in an area has the color of its horizon.
vec3 fogged(vec3 color, float distance, vec3 place) {
    float fog = u.air.horizon.w*distance;
    float rest = 1.0;
    vec3 air = vec3(0);
    for (int i=int(u.picture.around.y)-1;i>=0;i--) {
        float share = rest*areaShare(i,place);
        air += u.picture.areas[i].air.rgb*(share*u.picture.areas[i].air.w);
        rest -= share;
    }
    return mix(color,air+u.air.horizon.rgb*rest,1.0-exp(-fog*fog));
}
