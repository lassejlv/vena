// The vertex and instance buffers, shared by every pass that draws meshes.
struct Vertex { vec4 posFloat; vec4 normalUV; vec4 color; };
struct Instance {
    mat4 model;
    vec4 base;      // rgb, roughness
    vec4 emission;  // rgb, metallic
    vec4 params;    // first joint or 0, alpha cutoff, -1 when mirrored, opacity
    vec4 maps;      // x normal scale. Image: y is free for the previous transform
};
struct Influence { uvec4 indices; vec4 weights; };
layout(std430,VERTEX_BUFFER(0)) readonly buffer Mesh { Vertex v[]; };
layout(std430,VERTEX_BUFFER(1)) readonly buffer Instances { Instance inst[]; };
#ifdef SKINNED
layout(std430,VERTEX_BUFFER(2)) readonly buffer Bindings { Influence skin[]; };
layout(std430,VERTEX_BUFFER(3)) readonly buffer Matrices { mat4 palette[]; };
#endif
layout(std140,VERTEX_UNIFORM(1)) uniform Draw { vec4 params; } draw;    // x first instance

Instance drawnInstance() { return inst[uint(draw.params.x)+gl_InstanceIndex]; }

mat4 drawnMatrix(Instance i) {
#ifdef SKINNED
    uint first = uint(i.params.x);
    if (first != 0u) {
        Influence j = skin[gl_VertexIndex];
        uvec4 ids = uvec4(j.indices.x & 65535u,j.indices.x >> 16,j.indices.y & 65535u,j.indices.y >> 16) + first;
        return palette[ids.x]*j.weights.x + palette[ids.y]*j.weights.y
             + palette[ids.z]*j.weights.z + palette[ids.w]*j.weights.w;
    }
#endif
    return i.model;
}
