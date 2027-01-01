#version 450
// The mesh as a light sees it. MASKED also passes what a cutout needs. PACKED draws
// one of many meshes in the same buffers, see frame/packs.blood.
#include "bindings.glsl"
#ifdef PACKED
layout(std430,VERTEX_BUFFER(0)) readonly buffer Points { vec4 points[]; };
layout(std430,VERTEX_BUFFER(1)) readonly buffer Casters { mat4 casters[]; };
layout(std430,VERTEX_BUFFER(2)) readonly buffer Order { uint order[]; };
#else
#include "geometry.glsl"
#endif
layout(std140,VERTEX_UNIFORM(0)) uniform Light { mat4 clip; } light;
#ifdef MASKED
layout(location=0) out vec2 uv;
layout(location=1) out vec2 opacity;
#endif

void main() {
#ifdef PACKED
    gl_Position = light.clip*(casters[order[gl_InstanceIndex]]*vec4(points[gl_VertexIndex].xyz,1));
#else
    Vertex a = v[gl_VertexIndex];
    Instance i = drawnInstance();
    gl_Position = light.clip*(drawnMatrix(i)*vec4(a.posFloat.xyz,1));
#ifdef MASKED
    uv = a.normalUV.zw;
    opacity = vec2(i.params.y,i.params.w*a.color.a);
#endif
#endif
}
