#version 450
// The opaque scene again with one sample per pixel: its depth, and where each
// point was in the last frame.
#include "bindings.glsl"
#define FRAME_SLOT VERTEX_UNIFORM(0)
#include "frame.glsl"
#include "geometry.glsl"
layout(std430,VERTEX_BUFFER(4)) readonly buffer Earlier { mat4 earlier[]; };
layout(location=0) out vec2 uv;
layout(location=1) out vec2 opacity;
layout(location=2) out vec4 now;        // clip space, without the jitter
layout(location=3) out vec4 before;     // the same point in the last frame
layout(location=4) out vec4 still;      // where it would have been had only the camera moved

mat4 earlierMatrix(Instance i, mat4 m) {
    uint first = uint(i.maps.y);
    if (first == 0u) return m;
#ifdef SKINNED
    if (i.params.x > 0.0) {
        Influence j = skin[gl_VertexIndex];
        uvec4 ids = uvec4(j.indices.x & 65535u,j.indices.x >> 16,j.indices.y & 65535u,j.indices.y >> 16) + first;
        return earlier[ids.x]*j.weights.x + earlier[ids.y]*j.weights.y
             + earlier[ids.z]*j.weights.z + earlier[ids.w]*j.weights.w;
    }
#endif
    return earlier[first];
}

void main() {
    Vertex a = v[gl_VertexIndex];
    Instance i = drawnInstance();
    mat4 m = drawnMatrix(i);
    vec4 place = vec4(a.posFloat.xyz,1);
    vec4 p = m*place;
    gl_Position = u.view.clip*p;
    now = gl_Position;
    now.xy -= u.picture.shift.xy*now.w;
    before = u.picture.before*(earlierMatrix(i,m)*place);
    still = u.picture.before*p;
    uv = a.normalUV.zw;
    opacity = vec2(i.params.y,i.params.w*a.color.a);
}
