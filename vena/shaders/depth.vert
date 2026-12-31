#version 450
// The mesh as a light sees it. MASKED also passes what a cutout needs.
#include "bindings.glsl"
#include "geometry.glsl"
layout(std140,VERTEX_UNIFORM(0)) uniform Light { mat4 clip; } light;
#ifdef MASKED
layout(location=0) out vec2 uv;
layout(location=1) out vec2 opacity;
#endif

void main() {
    Vertex a = v[gl_VertexIndex];
    Instance i = drawnInstance();
    gl_Position = light.clip*(drawnMatrix(i)*vec4(a.posFloat.xyz,1));
#ifdef MASKED
    uv = a.normalUV.zw;
    opacity = vec2(i.params.y,i.params.w*a.color.a);
#endif
}
