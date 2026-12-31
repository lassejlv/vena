#version 450
#include "bindings.glsl"
#define FRAME_SLOT VERTEX_UNIFORM(0)
#include "frame.glsl"
#include "geometry.glsl"

layout(location=0) out vec2 uv;
layout(location=1) out vec2 opacity;
layout(location=2) out vec3 world;
layout(location=3) out vec3 normal;
layout(location=4) out vec4 paint;
layout(location=5) flat out vec4 emission;
#ifdef MAPPED
layout(std430,VERTEX_BUFFER(4)) readonly buffer Tangents { vec4 tangents[]; };
layout(location=6) out vec4 tangent;
layout(location=7) flat out float normalScale;
#endif

void main() {
    Vertex a = v[gl_VertexIndex];
    Instance i = drawnInstance();
    mat4 m = drawnMatrix(i);
    vec4 p = m*vec4(a.posFloat.xyz,1);
    gl_Position = u.view.clip*p;
    uv = a.normalUV.zw;
    opacity = vec2(i.params.y,i.params.w*a.color.a);
    world = p.xyz;
    vec3 x = m[0].xyz, y = m[1].xyz, z = m[2].xyz;
    vec3 n = mat3(cross(y,z),cross(z,x),cross(x,y))*vec3(a.posFloat.w,a.normalUV.xy);
    normal = n*i.params.z*inversesqrt(max(1e-20,dot(n,n)));
    paint = vec4(i.base.rgb*a.color.rgb,i.base.a);
    emission = i.emission;
#ifdef MAPPED
    vec4 t = tangents[gl_VertexIndex];
    vec3 side = mat3(x,y,z)*t.xyz;
    // A mirrored object turns the cross product of normal and tangent around.
    tangent = vec4(side*inversesqrt(max(1e-20,dot(side,side))),t.w*i.params.z);
    normalScale = i.maps.x;
#endif
}
