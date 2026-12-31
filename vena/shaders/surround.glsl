// Image: how surroundings are stored. One image holds a row for each of them. A
// row has six squares: the reflection for roughness 0, 1/4, 1/2, 3/4 and 1, and
// then the light that reaches a matte surface. Each square is a whole sphere
// folded into an octahedron, with a border of one pixel for smooth reading.
#define ROUGH_STEPS 4.0
#define MATTE 5

// xy corner in pixels, z width. The first square is `size` wide.
vec3 squareOf(int level, float size) {
    if (level == 0) return vec3(0,0,size);
    if (level == 1) return vec3(size,0,size*0.5);
    int k = level-2;
    float small = size*0.25;
    return vec3(size+float(k&1)*small,size*0.5+float(k>>1)*small,small);
}

vec2 folded(vec3 d) {
    vec2 p = d.xz/(abs(d.x)+abs(d.y)+abs(d.z));
    if (d.y < 0.0) p = (1.0-abs(p.yx))*vec2(p.x<0.0?-1.0:1.0,p.y<0.0?-1.0:1.0);
    return p*0.5+0.5;
}

// The other way round. The border goes on where the fold does.
vec3 unfolded(vec2 t) {
    vec2 p = t*2.0-1.0;
    if (abs(p.x) > 1.0) p = vec2(sign(p.x)*2.0-p.x,-p.y);
    if (abs(p.y) > 1.0) p = vec2(-p.x,sign(p.y)*2.0-p.y);
    vec3 d = vec3(p.x,1.0-abs(p.x)-abs(p.y),p.y);
    if (d.y < 0.0) d.xz = (1.0-abs(d.zx))*vec2(p.x<0.0?-1.0:1.0,p.y<0.0?-1.0:1.0);
    return normalize(d);
}
