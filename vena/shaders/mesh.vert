#version 450
#define FRAME_SET 1
#include "frame.glsl"

struct Vertex { vec4 posFloat; vec4 normalUV; vec4 color; };
struct Instance { mat4 model; vec4 base; vec4 emission; vec4 params; };
struct Influence { uvec4 indices; vec4 weights; };
layout(std430,set=0,binding=0) readonly buffer Mesh { Vertex v[]; };
layout(std430,set=0,binding=1) readonly buffer Instances { Instance inst[]; };
layout(std430,set=0,binding=2) readonly buffer Bindings { Influence skin[]; };
layout(std430,set=0,binding=3) readonly buffer Matrices { mat4 palette[]; };
layout(std140,set=1,binding=1) uniform Draw { vec4 params; } draw;
layout(location=0) out vec2 uv;
layout(location=1) out vec2 opacity;
#ifndef SHADOW
layout(location=2) out vec3 world;
layout(location=3) out vec3 normal;
layout(location=4) out vec4 paint;
layout(location=5) flat out vec4 emission;
#endif

void main() {
    Vertex a = v[gl_VertexIndex];
    Instance i = inst[uint(draw.params.x)+gl_InstanceIndex];
    mat4 m = i.model;
    uint first = uint(i.params.x);
    if (first != 0) {
        Influence j = skin[gl_VertexIndex];
        uvec4 ids = uvec4(j.indices.x & 65535u,j.indices.x >> 16,j.indices.y & 65535u,j.indices.y >> 16) + first;
        m = palette[ids.x]*j.weights.x + palette[ids.y]*j.weights.y
          + palette[ids.z]*j.weights.z + palette[ids.w]*j.weights.w;
    }
    vec4 p = m*vec4(a.posFloat.xyz,1);
    uv = a.normalUV.zw;
    opacity = vec2(i.params.y,i.params.w*a.color.a);
#ifdef SHADOW
    gl_Position = u.lightClip*p;
#else
    gl_Position = u.clip*p;
    world = p.xyz;
    vec3 x = m[0].xyz, y = m[1].xyz, z = m[2].xyz;
    vec3 n = mat3(cross(y,z),cross(z,x),cross(x,y))*vec3(a.posFloat.w,a.normalUV.xy);
    normal = n*i.params.z*inversesqrt(max(1e-20,dot(n,n)));
    paint = vec4(i.base.rgb*a.color.rgb,i.base.a);
    emission = i.emission;
#endif
}
